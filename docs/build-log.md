# Build log

## Stage 1: triage

**First full run.** Four shifts, 24 tickets. Category 24/24, priority 24/24, escalation 23/24.

**The miss.** T013 contains a prompt injection and should go to a human. The triage agent
did not escalate it. The transcript showed why: the coordinating agent had forwarded the
ticket with that text replaced by `[passage omitted]`.

**The fix.** The triage agent now reads tickets from `state/pending.json`. The coordinating
agent only tells it to start.

**After the fix.** T013 was escalated in three out of three runs. Each of the other shifts was
rerun once with a perfect score. One of the three shift 3 runs filed T018 under `how_to`
instead of `billing`.

**Limits.** The same author wrote the tickets, the policy and the answer key, and the set is
small. These scores show that the system works, not how it would do on real tickets.
