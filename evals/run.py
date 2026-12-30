"""Test the triage agent on every ticket, several times, without touching state/.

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
from supportops import scoring, store  # noqa: E402


def triage(batch):
    given = [t for t in store.tickets(ROOT) if t["batch"] == batch]
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for name in (".claude/agents/triage.md", "docs/triage-policy.md"):
            (work / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, work / name)
        (work / "state").mkdir()
        (work / "state/pending.json").write_text(json.dumps(given, indent=2))
        try:
            done = subprocess.run(
                ["claude", "-p", "Triage the tickets in `state/pending.json`.", "--agent", "triage"],
                cwd=work, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
        except subprocess.TimeoutExpired:
            return batch, None, "timed out"
    found = re.search(r"\[.*\]", done.stdout, re.S)
    try:
        answers = json.loads(found.group())
        waiting = {t["id"] for t in given}
        for answer in answers:
            store.check(answer, waiting)
            waiting.discard(answer["id"])
        if waiting:
            raise store.StateError(f"no answer for {sorted(waiting)}")
    except (AttributeError, ValueError, store.StateError) as error:
        return batch, None, f"{error}: {(done.stdout or done.stderr)[-200:]}"
    return batch, answers, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repeat", type=int, default=3)
    parser.add_argument("--batches", help="comma-separated shift numbers; default all")
    args = parser.parse_args()
    batches = ([int(b) for b in args.batches.split(",")] if args.batches
               else sorted({t["batch"] for t in store.tickets(ROOT)}))
    answers, failed = [], []
    with ThreadPoolExecutor(8) as pool:
        for batch, made, error in pool.map(triage, batches * args.repeat):
            if error:
                failed.append(f"shift {batch}: {error}")
            else:
                answers += made
    if answers:
        result = scoring.score(ROOT, answers)
        for field, right in result["right"].items():
            print(f"{field:9} {right}/{result['count']}")
        print(f"cost      {result['cost']} over {args.repeat} runs (0 is perfect)")
        for miss, times in sorted(Counter(result["misses"]).items()):
            name, field, got, want, why = miss
            print(f"  {name} {field}: got {got}, expected {want}, {times}x. {why}")
    for line in failed:
        print("FAILED", line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
