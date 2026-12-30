"""The investigation stage: which tickets need a cause, what the agent may see, what counts as an answer."""
import json

from . import store

INVESTIGATED = {"bug", "outage"}
VERDICTS = {"found", "unknown"}


def findings(root):
    return store.read_jsonl(root / "state/findings.jsonl")


def open_cases(root):
    """Triaged bugs and outages with no finding yet, including any left over from earlier shifts."""
    done = {f["id"] for f in findings(root)}
    wanted = {d["id"] for d in store.decisions(root) if d["category"] in INVESTIGATED} - done
    return [t for t in store.tickets(root) if t["id"] in wanted]


def visible_evidence(root, day):
    """Logs and changes up to the end of the given day. Later ones have not happened yet."""
    return {name: [r for r in store.read_jsonl(root / f"evidence/{name}.jsonl") if r["time"][:10] <= day]
            for name in ("logs", "changes")}


def prepare(root, cases, target):
    """Write the cases and the evidence the agent may use into target/state."""
    state = target / "state"
    (state / "evidence").mkdir(parents=True, exist_ok=True)
    (state / "cases.json").write_text(json.dumps(cases, indent=2) + "\n")
    if cases:
        day = max(c["received"] for c in cases)[:10]
        for name, rows in visible_evidence(root, day).items():
            (state / f"evidence/{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (state / "evidence/known-issues.md").write_text((root / "evidence/known-issues.md").read_text())


def queue(root):
    cases = open_cases(root)
    prepare(root, cases, root)
    return [c["id"] for c in cases]


def checker(root, cases):
    """Return a function that rejects a finding if its evidence is invented or too late."""
    times = {r["id"]: r["time"] for name in ("logs", "changes")
             for r in store.read_jsonl(root / f"evidence/{name}.jsonl")}
    for line in (root / "evidence/known-issues.md").read_text().splitlines():
        if line.startswith("- **KI-"):
            times[line.split("**")[1]] = ""
    received = {c["id"]: c["received"] for c in cases}

    def check(finding, waiting_ids):
        if not isinstance(finding, dict):
            raise store.StateError("each finding must be an object")
        name = finding.get("id")
        if name not in waiting_ids:
            raise store.StateError(f"{name}: not waiting for investigation")
        if finding.get("verdict") not in VERDICTS:
            raise store.StateError(f"{name}: verdict must be one of {sorted(VERDICTS)}")
        for field in ("cause", "next_step"):
            if not isinstance(finding.get(field), str) or not finding[field].strip():
                raise store.StateError(f"{name}: {field} is required")
        cited = finding.get("evidence")
        if not isinstance(cited, list) or not all(isinstance(e, str) for e in cited):
            raise store.StateError(f"{name}: evidence must be a list of IDs")
        for item in cited:
            if item not in times:
                raise store.StateError(f"{name}: evidence {item} does not exist")
        if finding["verdict"] == "found":
            if not cited:
                raise store.StateError(f"{name}: a found cause must cite evidence")
            # The first ID is the cause. Later ones support it, and may be a repair made afterwards.
            if times[cited[0]] > received[name]:
                raise store.StateError(f"{name}: {cited[0]} happened after the ticket arrived")
    return check


def record(root, file):
    cases = open_cases(root)
    return store.append_checked(root, file, "findings.jsonl", {c["id"] for c in cases},
                                checker(root, cases), ("id", "verdict", "cause", "evidence", "next_step"))
