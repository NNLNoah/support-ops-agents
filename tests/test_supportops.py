import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from supportops import investigations, publish, scoring, store

REPO = Path(__file__).resolve().parent.parent


class SupportOpsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for folder in ("data", "evals", "evidence"):
            shutil.copytree(REPO / folder, self.root / folder)
        shutil.copy(REPO / ".gitignore", self.root)
        self.labels = {r["id"]: r for r in store.read_jsonl(self.root / "evals/labels.jsonl")}

    def answers(self, tickets, **changes):
        return [{**{k: self.labels[t["id"]][k] for k in ("id", "category", "priority", "escalate")},
                 "reason": "test", **changes} for t in tickets]

    def record(self, rows):
        path = self.root / "in.json"
        path.write_text(json.dumps(rows))
        return store.record(self.root, path)

    def test_labels_match_tickets_and_are_valid(self):
        self.assertEqual({t["id"] for t in store.tickets(self.root)}, set(self.labels))
        for label in self.labels.values():
            store.check({**label, "reason": "x"}, set(self.labels))

    def test_interrupted_shift_resumes_without_releasing_more(self):
        first = store.start_shift(self.root)
        self.record(self.answers(first["tickets"][:2]))
        again = store.start_shift(self.root)
        self.assertEqual(again["shift"], 1)
        self.assertEqual(again["tickets"], first["tickets"][2:])

    def test_all_shifts_finish_and_then_stay_empty(self):
        while (shift := store.start_shift(self.root))["tickets"]:
            self.record(self.answers(shift["tickets"]))
        self.assertEqual(store.status(self.root)["triaged"], len(self.labels))
        self.assertEqual(scoring.score(self.root)["cost"], 0)

    def test_tickets_reach_the_agent_word_for_word(self):
        store.start_shift(self.root)
        given = json.loads((self.root / "state/pending.json").read_text())
        self.assertEqual(given, [t for t in store.tickets(self.root) if t["batch"] == 1])

    def test_bad_batch_saves_nothing(self):
        rows = self.answers(store.start_shift(self.root)["tickets"])
        for bad in ({**rows[1], "priority": "P9"}, {**rows[1], "escalate": "yes"},
                    {**rows[1], "id": "T024"}, rows[0]):
            with self.assertRaises(store.StateError):
                self.record([rows[0], bad])
        self.assertEqual(store.decisions(self.root), [])

    def test_missing_an_emergency_costs_more_than_a_false_alarm(self):
        tickets = {t["id"]: t for t in store.start_shift(self.root)["tickets"]}
        self.record(self.answers([tickets["T002"]], priority="P4", escalate=False))
        missed = scoring.score(self.root)["cost"]
        store.reset(self.root)
        store.start_shift(self.root)
        self.record(self.answers([tickets["T006"]], priority="P1", escalate=True))
        self.assertGreater(missed, scoring.score(self.root)["cost"])

    def test_report_escapes_table_characters(self):
        tickets = store.start_shift(self.root)["tickets"]
        self.record(self.answers(tickets, reason="a | b\nc"))
        self.assertIn("a \\| b c", (self.root / store.write_report(self.root)).read_text())

    def finding(self, name, **changes):
        return {"id": name, "verdict": "found", "cause": "x", "evidence": ["CHG-01"], "next_step": "y", **changes}

    def test_queue_holds_only_bugs_and_outages_and_hides_the_future(self):
        self.record(self.answers(store.start_shift(self.root)["tickets"]))
        self.assertEqual(investigations.queue(self.root), ["T001", "T002"])
        for name in ("logs", "changes"):
            rows = store.read_jsonl(self.root / f"state/evidence/{name}.jsonl")
            self.assertTrue(rows)
            self.assertLessEqual(max(r["time"] for r in rows), "2026-11-02 23:59")

    def test_findings_with_invented_late_or_missing_evidence_are_rejected(self):
        self.record(self.answers(store.start_shift(self.root)["tickets"]))
        path = self.root / "f.json"
        late = next(r["id"] for r in store.read_jsonl(self.root / "evidence/changes.jsonl")
                    if r["time"] > "2026-11-03")
        for evidence in (["LOG-9999"], [late], []):
            path.write_text(json.dumps([self.finding("T002", evidence=evidence)]))
            with self.assertRaises(store.StateError):
                investigations.record(self.root, path)
        path.write_text(json.dumps([self.finding("T002", evidence=["CHG-01", late])]))  # a later repair is fine
        investigations.record(self.root, path)
        self.assertEqual(investigations.queue(self.root), ["T001"])  # retried until it has a finding

    def test_answer_key_for_causes_could_be_submitted(self):
        cases = store.tickets(self.root)
        check = investigations.checker(self.root, cases)
        for row in store.read_jsonl(self.root / "evals/causes.jsonl"):
            for group in row["deciding"] or [[]]:
                for evidence in group or [None]:
                    check(self.finding(row["id"], verdict=row["verdict"], evidence=[evidence] if evidence else []),
                          {row["id"]})

    def test_wrong_cause_costs_more_than_unknown(self):
        wrong = scoring.score_findings(self.root, [self.finding("T002")])
        unknown = scoring.score_findings(self.root, [self.finding("T002", verdict="unknown", evidence=[])])
        self.assertGreater(wrong["cost"], unknown["cost"])
        self.assertGreater(unknown["cost"], 0)

    def test_two_cause_cases_need_both_and_false_leads_fail(self):
        row = next(r for r in store.read_jsonl(self.root / "evals/causes.jsonl")
                   if len(r["deciding"]) == 2 and r["false_leads"])
        both = [group[0] for group in row["deciding"]]
        cost = lambda cited: scoring.score_findings(self.root, [self.finding(row["id"], evidence=cited)])["cost"]
        self.assertEqual(cost(both), 0)
        self.assertGreater(cost(both[:1]), 0)
        self.assertGreater(cost(both + row["false_leads"]), cost(both[:1]))

    def test_publish_pushes_state_only_and_refuses_when_behind(self):
        def git(*args, cwd=self.root):
            return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout
        remote, other = self.root / "remote.git", self.root / "other"
        git("init", "-q", "--bare", "-b", "main", str(remote))
        git("init", "-q", "-b", "main")
        for key, value in (("user.name", "t"), ("user.email", "t@example.com"), ("commit.gpgsign", "false")):
            git("config", key, value)
        git("add", "data")
        git("commit", "-qm", "base")
        git("remote", "add", "origin", str(remote))
        git("push", "-q", "origin", "main")
        store.start_shift(self.root)
        with (self.root / "data/tickets.jsonl").open("a") as changed:
            changed.write("\n")
        publish.publish(self.root)
        self.assertEqual(git("show", "--name-only", "--format=", "main", cwd=remote).split(), ["state/shift.json"])
        self.assertEqual(git("log", "-1", "--format=%(trailers:key=Co-authored-by)", "main", cwd=remote).strip(),
                         publish.CO_AUTHOR)

        git("clone", "-q", str(remote), str(other))
        git("-c", "user.name=o", "-c", "user.email=o@example.com", "-c", "commit.gpgsign=false",
            "commit", "-q", "--allow-empty", "-m", "someone else", cwd=other)
        git("push", "-q", "origin", "main", cwd=other)
        self.record(self.answers(store.pending(self.root)))
        with self.assertRaises(store.StateError):
            publish.publish(self.root)


if __name__ == "__main__":
    unittest.main()
