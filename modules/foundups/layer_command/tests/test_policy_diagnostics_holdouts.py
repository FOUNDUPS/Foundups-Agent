"""Independent offline artifact/schedule controls; no model or provider entry."""
import contextlib
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import policy_diagnostics as diagnostic


class PolicyDiagnosticHoldouts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="lc-independent-diagnostic-")
        self.root = Path(self.temp.name)
        self.initial = copy.deepcopy(diagnostic.lab.INITIAL)

    def tearDown(self):
        self.temp.cleanup()

    def read_event(self, path):
        with contextlib.closing(sqlite3.connect(
                (path / "pattern_memory.db").as_uri() + "?mode=ro", uri=True)) as connection:
            events = connection.execute(
                "SELECT event_type, description FROM learning_events").fetchall()
            self.assertEqual(len(events), 1)
            self.assertEqual(events[0][0], "research_observation")
            for table in ("skill_outcomes", "skill_variations"):
                self.assertEqual(connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0], 0)
        return json.loads(events[0][1])

    def test_saved_replays_bind_the_exact_actor_reference_side_and_source(self):
        native = copy.deepcopy(self.initial)
        native["style"] = "aggressive"
        native["parameters"].update(aggression=.75, objective_weight=.55,
                                    repair_threshold=.3, scout_bias=.2)
        policies = [dict(id="first", policy=self.initial), dict(id="second", policy=native)]
        output = self.root / "binding"
        report = diagnostic.run(output, policies, [91071], config={"horizon": 2})
        self.assertEqual(report["status"], "complete")
        self.assertEqual(report["matches_completed"], 16)
        contract = json.loads((output / "contract.json").read_text())
        self.assertEqual(contract, json.loads((output / "source-snapshot" / "contract.json").read_text()))
        self.assertEqual(report["contract_digest"], diagnostic.lab.digest(contract))
        for name, expected in contract["source_hashes"].items():
            self.assertEqual(hashlib.sha256((output / "source-snapshot" / name).read_bytes()).hexdigest(), expected)
        comparisons = {row["policy_id"]: row for row in report["comparisons"]}
        for row in policies:
            contexts = set()
            for reference in contract["references"]:
                for side in contract["sides"]:
                    context = (91071, reference["id"], side)
                    contexts.add(context)
                    replay = json.loads((output / "replays" /
                        f"{row['id']}-{reference['id']}-91071-{side}.json").read_text())
                    self.assertTrue(diagnostic.lab.verify_replay(replay))
                    self.assertEqual(replay["seed"], 91071)
                    self.assertEqual(replay["config"], contract["config"])
                    self.assertEqual(replay["policies"][side], row["policy"])
                    self.assertEqual(replay["policies"]["B" if side == "A" else "A"], reference["policy"])
            actual = {(r["seed"], r["opponent"], r["side"]) for r in comparisons[row["id"]]["contexts"]}
            self.assertEqual(actual, contexts)
        event = self.read_event(output)
        self.assertEqual(event["contract_digest"], report["contract_digest"])
        self.assertEqual(event["matches_completed"], 16)
        self.assertEqual(event["provider_calls"], 0)
        self.assertFalse(event["global_equivalence_claim"])
        self.assertFalse(event["policy_selected"])

    def test_candidate_order_does_not_change_its_suite_digest(self):
        changed = copy.deepcopy(self.initial)
        changed["parameters"]["scout_bias"] = 1.
        probes = [dict(id="baseline", policy=self.initial), dict(id="changed", policy=changed)]
        a = diagnostic.run(self.root / "forward", probes, [91072], config={"horizon": 1})
        b = diagnostic.run(self.root / "reverse", list(reversed(probes)), [91072], config={"horizon": 1})
        keyed = lambda report: {r["id"]: r["suite_trajectory_digest"] for r in report["policies"]}
        self.assertEqual(keyed(a), keyed(b))
        self.assertNotEqual(a["contract_digest"], b["contract_digest"])
        self.assertEqual(a["comparisons"][1]["baseline_id"], "baseline")
        self.assertEqual(b["comparisons"][1]["baseline_id"], "changed")
        self.assertEqual(a["comparisons"][1]["changed_match_count"], 8)
        self.assertEqual(b["comparisons"][1]["changed_match_count"], 8)

    def test_late_timeout_keeps_only_verified_prefix_without_groups(self):
        output = self.root / "interrupted"
        original = diagnostic.lab.play
        attempted = 0

        def interrupt_after_three(*args, **kwargs):
            nonlocal attempted
            attempted += 1
            if attempted == 4:
                raise TimeoutError("independent injected late timeout")
            return original(*args, **kwargs)

        with patch.object(diagnostic.lab, "play", side_effect=interrupt_after_three):
            report = diagnostic.run(output, [self.initial], [91073], config={"horizon": 1})
        self.assertEqual(attempted, 4)
        self.assertEqual(report["status"], "incomplete")
        self.assertEqual(report["matches_completed"], 3)
        self.assertEqual(report["policies"], [])
        self.assertEqual(report["groups"], [])
        self.assertFalse(report["policy_selected"])
        files = list((output / "replays").glob("*.json"))
        self.assertEqual(len(files), 3)
        self.assertTrue(all(diagnostic.lab.verify_replay(json.loads(path.read_text())) for path in files))
        event = self.read_event(output)
        self.assertEqual(event["status"], "incomplete")
        self.assertEqual(event["matches_completed"], 3)
        self.assertEqual(event["tested_groups"], 0)


if __name__ == "__main__":
    unittest.main()
