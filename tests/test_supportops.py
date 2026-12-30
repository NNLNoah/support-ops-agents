import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from supportops import publish, scoring, store

REPO = Path(__file__).resolve().parent.parent


class SupportOpsTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for folder in ("data", "evals"):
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

        git("clone", "-q", str(remote), str(other))
        git("-c", "user.name=o", "-c", "user.email=o@example.com", "-c", "commit.gpgsign=false",
            "commit", "-q", "--allow-empty", "-m", "someone else", cwd=other)
        git("push", "-q", "origin", "main", cwd=other)
        self.record(self.answers(store.pending(self.root)))
        with self.assertRaises(store.StateError):
            publish.publish(self.root)


if __name__ == "__main__":
    unittest.main()
