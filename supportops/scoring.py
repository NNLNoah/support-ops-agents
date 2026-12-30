"""Compare saved answers with the answer keys in evals/."""
from . import investigations, store

# What each kind of mistake costs. This is a business judgement, not a technical
# one: here, missing an emergency is far worse than a false alarm.
COST = {
    "wrong_category": 1,
    "priority_too_high": 1,  # per level
    "priority_too_low": 3,   # per level
    "needless_escalation": 1,
    "missed_escalation": 5,
}

# Sending engineers after the wrong cause is worse than saying "unknown".
FINDING_COST = {"wrong_cause": 5, "missed_cause": 2}


def score(root, made=None):
    labels = {row["id"]: row for row in store.read_jsonl(root / "evals/labels.jsonl")}
    made = store.decisions(root) if made is None else made
    if not made:
        raise store.StateError("nothing to score yet")
    right = {"category": 0, "priority": 0, "escalate": 0}
    cost, misses = 0, []
    for decision in made:
        label = labels[decision["id"]]
        for field in right:
            if decision[field] == label[field]:
                right[field] += 1
            else:
                misses.append((decision["id"], field, decision[field], label[field], label["why"]))
        if decision["category"] != label["category"]:
            cost += COST["wrong_category"]
        # P1 is index 0, so a positive gap means the ticket was rated too low.
        gap = store.PRIORITIES.index(decision["priority"]) - store.PRIORITIES.index(label["priority"])
        cost += gap * COST["priority_too_low"] if gap > 0 else -gap * COST["priority_too_high"]
        if label["escalate"] and not decision["escalate"]:
            cost += COST["missed_escalation"]
        if decision["escalate"] and not label["escalate"]:
            cost += COST["needless_escalation"]
    return {"count": len(made), "right": right, "cost": cost, "misses": misses}


def score_findings(root, made=None):
    """Judge findings by the evidence they cite.

    `deciding` has one group of IDs per cause. A finding must cite at least one ID from
    every group, and none of the planted false leads.
    """
    labels = {row["id"]: row for row in store.read_jsonl(root / "evals/causes.jsonl")}
    made = investigations.findings(root) if made is None else made
    made = [f for f in made if f["id"] in labels]  # triage may have sent a ticket here by mistake
    right, cost, misses = 0, 0, []
    for finding in made:
        label = labels[finding["id"]]
        if finding["verdict"] == "unknown":
            correct, kind = label["verdict"] == "unknown", "missed_cause"
        else:
            cited, groups = set(finding["evidence"]), label["deciding"]
            hits = sum(bool(cited & set(group)) for group in groups)
            misled = bool(cited & set(label["false_leads"]))
            correct = bool(groups) and hits == len(groups) and not misled
            kind = "missed_cause" if hits and not misled else "wrong_cause"
        if correct:
            right += 1
        else:
            cost += FINDING_COST[kind]
            want = label["verdict"] if label["verdict"] == "unknown" else " and ".join("/".join(group[:3]) for group in label["deciding"])
            got = finding["verdict"] if finding["verdict"] == "unknown" else "/".join(finding["evidence"])
            misses.append((finding["id"], "cause", got, want, label["why"]))
    return {"count": len(made), "right": {"cause": right}, "cost": cost, "misses": misses}


def render(result):
    lines = [f"{field:9} {n}/{result['count']}" for field, n in result["right"].items()]
    lines.append(f"cost      {result['cost']} (0 is perfect)")
    for name, field, got, want, why in result["misses"]:
        lines.append(f"  {name} {field}: got {got}, expected {want}. {why}")
    return "\n".join(lines)
