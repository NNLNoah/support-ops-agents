"""Tickets, shift progress and saved decisions, all kept as files in the repo.

Each scheduled run starts in a fresh container, so anything the next run needs
must be in these files.
"""
import json
from pathlib import Path

CATEGORIES = {"outage", "security", "account", "billing", "bug", "feature_request", "how_to"}
PRIORITIES = ("P1", "P2", "P3", "P4")


class StateError(Exception):
    """A request that would leave the state wrong."""


def read_jsonl(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def tickets(root):
    return read_jsonl(root / "data/tickets.jsonl")


def decisions(root):
    return read_jsonl(root / "state/triage.jsonl")


def current_shift(root):
    path = root / "state/shift.json"
    return json.loads(path.read_text())["shift"] if path.exists() else 0


def pending(root):
    done = {d["id"] for d in decisions(root)}
    shift = current_shift(root)
    return [t for t in tickets(root) if t["batch"] <= shift and t["id"] not in done]


def start_shift(root):
    """Return tickets to triage, releasing the next batch only when none are waiting.

    If an earlier run died halfway, this returns its unfinished tickets.
    """
    waiting = pending(root)
    if not waiting:
        shift = current_shift(root)
        if any(t["batch"] > shift for t in tickets(root)):
            (root / "state").mkdir(exist_ok=True)
            (root / "state/shift.json").write_text(json.dumps({"shift": shift + 1}) + "\n")
            waiting = pending(root)
    # The triage agent reads this file itself. Passing ticket text through the
    # coordinating agent once lost a passage, and with it the reason to escalate.
    (root / "state").mkdir(exist_ok=True)
    (root / "state/pending.json").write_text(json.dumps(waiting, indent=2) + "\n")
    return {"shift": current_shift(root), "tickets": waiting}


def check(decision, waiting_ids):
    if not isinstance(decision, dict):
        raise StateError("each decision must be an object")
    name = decision.get("id")
    if name not in waiting_ids:
        raise StateError(f"{name}: not waiting for triage")
    if decision.get("category") not in CATEGORIES:
        raise StateError(f"{name}: category must be one of {sorted(CATEGORIES)}")
    if decision.get("priority") not in PRIORITIES:
        raise StateError(f"{name}: priority must be one of {list(PRIORITIES)}")
    if not isinstance(decision.get("escalate"), bool):
        raise StateError(f"{name}: escalate must be true or false")
    if not isinstance(decision.get("reason"), str) or not decision["reason"].strip():
        raise StateError(f"{name}: reason is required")


def record(root, file):
    return append_checked(root, file, "triage.jsonl", {t["id"] for t in pending(root)}, check,
                          ("id", "category", "priority", "escalate", "reason"))


def append_checked(root, file, target, waiting_ids, check_one, fields):
    """Save an agent's answers, or save none of them if any is invalid."""
    try:
        batch = json.loads(Path(file).read_text())
    except ValueError as error:
        raise StateError(f"not valid JSON: {error}") from error
    if not isinstance(batch, list) or not batch:
        raise StateError("expected a non-empty JSON array")
    waiting_ids = set(waiting_ids)
    for decision in batch:
        check_one(decision, waiting_ids)
        waiting_ids.discard(decision["id"])  # also catches the same id twice
    shift = current_shift(root)
    with (root / "state" / target).open("a") as out:
        for decision in batch:
            out.write(json.dumps({"shift": shift, **{f: decision[f] for f in fields}}) + "\n")
    return len(batch)


def write_report(root):
    shift = current_shift(root)
    if not shift:
        raise StateError("no shift has started")
    by_id = {t["id"]: t for t in tickets(root)}
    rows = sorted((d for d in decisions(root) if d["shift"] == shift),
                  key=lambda d: (d["priority"], d["id"]))
    waiting = pending(root)
    lines = [f"# Shift {shift}", "",
             f"{len(rows)} triaged, {sum(d['escalate'] for d in rows)} need a human, "
             f"{len(waiting)} still waiting.", "",
             "| Ticket | Priority | Category | Human? | Subject | Reason |",
             "|---|---|---|---|---|---|"]
    for d in rows:
        cells = [d["id"], d["priority"], d["category"], "yes" if d["escalate"] else "",
                 by_id[d["id"]]["subject"], d["reason"]]
        lines.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |")
    found = [f for f in read_jsonl(root / "state/findings.jsonl") if f["shift"] == shift]
    if found:
        lines += ["", "## Investigations", "",
                  "| Ticket | Cause | Evidence | Next step |", "|---|---|---|---|"]
        for f in found:
            cause = f["cause"] if f["verdict"] == "found" else f"Unknown. {f['cause']}"
            cells = [f["id"], cause, ", ".join(f["evidence"]), f["next_step"]]
            lines.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |")
    path = root / f"state/reports/shift-{shift:02}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return path.relative_to(root)


def status(root):
    everything = tickets(root)
    return {"shift": current_shift(root),
            "last_shift": max(t["batch"] for t in everything),
            "triaged": len(decisions(root)),
            "waiting": len(pending(root)),
            "total": len(everything)}


def reset(root):
    for path in [root / "state/shift.json", root / "state/triage.jsonl", root / "state/incoming.json",
                 root / "state/pending.json", root / "state/findings.jsonl",
                 root / "state/findings-incoming.json", root / "state/cases.json",
                 *(root / "state/evidence").glob("*"),
                 *(root / "state/reports").glob("shift-*.md")]:
        path.unlink(missing_ok=True)
