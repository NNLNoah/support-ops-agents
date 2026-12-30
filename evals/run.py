"""Test one agent on every ticket it handles, several times, without touching state/.

Each run happens in a temporary folder that holds only the agent's prompt, the policy
and one batch of tickets, so the answer key is out of reach.
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from supportops import investigations, scoring, store  # noqa: E402


def ask(agent, batch, model=None):
    """Run one agent on one shift's tickets. Returns (answers, error)."""
    given = [t for t in store.tickets(ROOT) if t["batch"] == batch]
    if agent == "investigator":
        causes = {row["id"] for row in store.read_jsonl(ROOT / "evals/causes.jsonl")}
        given = [t for t in given if t["id"] in causes]
        prompt = "Investigate the cases in `state/cases.json`."
        check = investigations.checker(ROOT, given)
    else:
        prompt = "Triage the tickets in `state/pending.json`."
        check = store.check
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for name in (f".claude/agents/{agent}.md", "docs/triage-policy.md"):
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, work / name)
        if agent == "investigator":
            investigations.prepare(ROOT, given, work)
        else:
            (work / "state").mkdir()
            (work / "state/pending.json").write_text(json.dumps(given, indent=2))
        try:
            done = subprocess.run(["claude", "-p", prompt, "--agent", agent,
                                   *(["--model", model] if model else [])], cwd=work,
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=240)
        except subprocess.TimeoutExpired:
            return None, f"shift {batch}: timed out"
    found = re.search(r"\[\s*\{.*\}\s*\]", done.stdout, re.S)
    try:
        answers = json.loads(found.group())
        waiting = {t["id"] for t in given}
        for answer in answers:
            check(answer, waiting)
            waiting.discard(answer["id"])
        if waiting:
            raise store.StateError(f"no answer for {sorted(waiting)}")
    except (AttributeError, ValueError, store.StateError) as error:
        return None, f"shift {batch}: {error}: {(done.stdout or done.stderr)[-200:]}"
    return answers, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--agent", choices=["triage", "investigator"], default="triage")
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--batches", help="comma-separated shift numbers; default all")
    parser.add_argument("--model", help="override the agent's model, for example haiku")
    parser.add_argument("--verbose", action="store_true", help="also print every answer")
    args = parser.parse_args()
    batches = ([int(b) for b in args.batches.split(",")] if args.batches
               else sorted({t["batch"] for t in store.tickets(ROOT)}))
    answers, failed = [], []
    with ThreadPoolExecutor(8) as pool:
        for made, error in pool.map(lambda b: ask(args.agent, b, args.model), batches * args.repeat):
            if error:
                failed.append(error)
            else:
                answers += made
    if answers:
        result = (scoring.score if args.agent == "triage" else scoring.score_findings)(ROOT, answers)
        for field, right in result["right"].items():
            print(f"{field:9} {right}/{result['count']}")
        print(f"cost      {result['cost']} over {args.repeat} runs (0 is perfect)")
        for miss, times in sorted(Counter(result["misses"]).items()):
            name, field, got, want, why = miss
            print(f"  {name} {field}: got {got}, expected {want}, {times}x. {why}")
        if args.verbose:
            print(json.dumps(sorted(answers, key=lambda a: a["id"]), indent=1))
    for line in failed:
        print("FAILED", line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
