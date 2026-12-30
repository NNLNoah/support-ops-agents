# Support ops agents

A team of Claude agents that works a support queue on a daily schedule. The customer,
Parcelwing, is fictional, and so are its tickets.

## How a shift works

1. Plain code releases the next batch of tickets and writes them to a file.
2. The triage agent reads the tickets and the customer's policy. It sets a category and
   priority, and decides whether a human is needed.
3. Plain code checks the answers. If any is invalid, none are saved.
4. The investigator agent takes the bugs and outages and searches logs, changes and known
   issues for the cause. It must cite its evidence, or answer "unknown".
5. Plain code rejects any finding whose evidence doesn't exist, or whose cause came after the
   ticket.
6. Plain code writes a report, commits `state/` and pushes it to `main`.

Each scheduled run starts from a fresh copy of the repo, so `state/` is the team's only memory.

## Where things are

| Path | What it holds |
|---|---|
| `.claude/skills/run-shift/` | The steps the coordinating agent follows |
| `.claude/agents/` | The prompts for the triage and investigator agents |
| `docs/triage-policy.md` | The customer's rules |
| `supportops/` | State, validation, reports, publishing and scoring |
| `evidence/` | Parcelwing's logs, changes and known issues |
| `evals/*.jsonl` | The answer keys, which agents must not read |
| `evals/run.py` | Tests one agent on every ticket it handles |
| `docs/build-log.md` | Results, failures and what changed |

## Commands

```bash
python3 -m unittest             # test the code
python3 -m supportops status    # see progress
python3 -m supportops score     # compare decisions with the answer key
python3 -m supportops reset     # clear state and start again
```

To test a change to the prompt or policy, run `python3 evals/run.py`. It triages every ticket
three times without touching `state/`, and it uses your Claude plan. Add `--agent investigator`
to test the investigator instead, and `--model haiku` to compare models. Add `--batches 5,6` or
`--repeat 1` for a smaller run.

To run a shift, open Claude Code in this folder and type `/run-shift`. It pushes to `main`.

## Roadmap

1. **Triage and scoring** (built)
2. **Daily schedule** (built), with 96 tickets in 16 shifts
3. **Investigator agent** (built)
4. **Reply writer and reviewer**: one drafts, the other can reject
5. **Case study**: a results page and a short write-up for interviews
