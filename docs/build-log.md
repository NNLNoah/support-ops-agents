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

## Stage 3: investigator

**Design.** Bugs and outages go to a second agent, which searches about 1,060 log lines, 26
changes and 7 known issues. Four of the 28 cases have no findable cause, and several have false
leads: an issue that was already fixed, a release to another cluster, a change made after the ticket.

**Guardrails in plain code.** Agents only see evidence up to the day of the shift. A finding is
rejected if it cites an ID that doesn't exist, or if the cause came after the ticket arrived.

**A rule that was too strict.** At first all cited evidence had to come before the ticket.
That rejected a correct answer for T019, which also cited the later repair. Now only the first
ID, the cause, has to come first.

**Result.** 28 cases, two runs each: 56/56, including all four unknowns in both runs. A two-shift
rehearsal of the full flow, against a throwaway repo, also scored perfectly.

**Limits.** The logs are cleaner than real ones: each cause is stated in one place, in plain
words, and the causes were written along with the tickets. A perfect score means the eval can't
show improvement. Harder evidence would be missing logs, vague messages and two causes at once.
Scoring checks which evidence is cited, not whether the explanation or next step is good.

## Stage 3b: messier evidence

**What changed.** Added 24 tickets (T073 to T096), 20 of them to investigate. Logs are terse
codes, some are missing, several changes fit the same time, and three problems have two causes.
Scoring now needs every cause, and citing a planted false lead counts as wrong.

| Messy cases | First prompt | After one added sentence |
|---|---|---|
| Sonnet | 59/60 | 59/60 |
| Haiku | 32/40 | 59/60 |

**Why Haiku failed at first.** In seven of its eight misses it had the right cause, but also
listed changes it had ruled out. The prompt never said what the evidence list was for. It now
says that an engineer will read the list as "these are to blame".

**Mistakes in the answer key.** Citing the Austrian translations for T085 was reasonable, so
they are no longer a false lead. This explains two of Haiku's eight early misses and Sonnet's
only one. T077 and T080 were labelled `bug`, but the policy makes them `account` and `billing`.

**A gap in the design.** Only `bug` and `outage` tickets are investigated. T077 and T080 are
technical faults in other categories, so no shift will look for their cause. Not fixed yet.

**Weak spot.** In one of three runs, Sonnet blamed the storage clean-up for T089, although the
file had been used that day and the rule only covers files unused for 90 days.

**Limits.** The prompt was changed and tested on the same cases, so the "after" numbers are
probably optimistic. New cases, written before looking at any results, would be a fairer test.
