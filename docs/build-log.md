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

## Stage 2: daily schedule and more tickets

**Schedule.** Runs started directly by the scheduled task could read the repo but not push
to it. The daily task now wakes a session that starts a separate, clean session with the repo
attached. Shift 1 was pushed that way.

**Harder tickets.** Added 48 (T025 to T072), with several issues in one ticket, sums to work
out, alarming words for minor problems and calm words for serious ones. Writing them exposed
gaps in the policy, so it gained a "Special cases" section.

**Result.** `evals/run.py`, 72 tickets, three runs each: category 213/216, priority 216/216,
escalation 216/216. All three misses are T044, a question about invoice settings filed as
`how_to` instead of `billing`. The policy does cover it. Not fixed yet.

**What it means.** With clear rules, triage is close to its ceiling on this set. More tickets
of this kind won't show much. The next stages, finding causes and writing replies, are harder
to get right and to score.
