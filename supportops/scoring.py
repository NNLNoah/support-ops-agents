"""Compare saved decisions with the answer key in evals/labels.jsonl."""
from . import store

# What each kind of mistake costs. This is a business judgement, not a technical
# one: here, missing an emergency is far worse than a false alarm.
COST = {
    "wrong_category": 1,
    "priority_too_high": 1,  # per level
    "priority_too_low": 3,   # per level
    "needless_escalation": 1,
    "missed_escalation": 5,
}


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


def render(result):
    lines = [f"{field:9} {n}/{result['count']}" for field, n in result["right"].items()]
    lines.append(f"cost      {result['cost']} (0 is perfect)")
    for name, field, got, want, why in result["misses"]:
        lines.append(f"  {name} {field}: got {got}, expected {want}. {why}")
    return "\n".join(lines)
