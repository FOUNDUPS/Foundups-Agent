"""Policy search contracts independent of paid providers."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from modules.foundups.layer_command.src import experiment as lab


class PolicyContractTests(unittest.TestCase):
    def test_exact_schema_and_numeric_types(self):
        for value in (True, False, "0.5", float("nan"), float("inf"), -0.01, 1.01, None):
            policy = copy.deepcopy(lab.INITIAL)
            policy["parameters"]["aggression"] = value
            with self.assertRaises(ValueError):
                lab.validate_policy(policy)
        for extra in ("rules", "code", "budget", "objective"):
            policy = copy.deepcopy(lab.INITIAL)
            policy[extra] = {}
            with self.assertRaises(ValueError):
                lab.validate_policy(policy)

    def test_proposals_are_data_only_strict_json(self):
        value = {"policy": lab.INITIAL, "reflection": "Test objective pressure."}
        self.assertEqual(lab.validate_proposal(json.dumps(value)), value)
        for text in ("```json\n" + json.dumps(value) + "\n```", '{"x":NaN}',
                     '{"policy":{},"policy":{},"reflection":"x"}',
                     json.dumps(dict(value, command="anything"))):
            with self.assertRaises(ValueError):
                lab.validate_proposal(text)

    def test_policy_validation_returns_detached_value(self):
        policy = lab.validate_policy(lab.INITIAL)
        policy["parameters"]["aggression"] = 0
        self.assertNotEqual(policy, lab.INITIAL)

    def test_splits_disjoint_and_frozen(self):
        groups = [set(lab.TRAIN_SEEDS), *map(set, lab.VALIDATION_SEEDS), set(lab.FINAL_SEEDS)]
        for i, a in enumerate(groups):
            for b in groups[i + 1:]:
                self.assertFalse(a & b)
        contract = lab.frozen_contract(lab.arena.validate_config())
        lab.assert_frozen(contract)
        changed = copy.deepcopy(contract)
        changed["fitness"] = "survive"
        with self.assertRaises(RuntimeError):
            lab.assert_frozen(changed)

    def test_pairing_rejects_different_or_duplicate_schedules(self):
        row = {"seed": 1, "opponent": "objective", "side": "A", "fitness": 0.5}
        control = {"rows": [row]}
        candidate = {"rows": [dict(row, fitness=1)]}
        self.assertEqual(lab.paired_gain(control, candidate), 0.5)
        self.assertEqual(lab.paired_gain(control, control), 0)
        for rows in ([], [row, row], [dict(row, side="B")]):
            with self.assertRaises(ValueError):
                lab.paired_gain(control, {"rows": rows})

    def test_prompt_omits_test_splits_and_private_state(self):
        summary = {"matches": 16, "fitness": 0.5, "draw_rate": 0.2,
                   "average_turns": 40, "private": "must-not-send"}
        prompt = lab.proposal_prompt(lab.INITIAL, summary, [])
        self.assertNotIn("must-not-send", prompt)
        for seed in (*lab.FINAL_SEEDS, *sum(lab.VALIDATION_SEEDS, ())):
            self.assertNotIn(str(seed), prompt)

    def test_valid_reflections_cannot_overflow_followup_prompts(self):
        summary = {"matches": 16, "fitness": 0.5, "draw_rate": 0.2, "average_turns": 40}
        for character in ("学", "\x00", '"', "\\"):
            history = [{"generation": n, "accepted": False,
                        "proposal": {"policy": lab.INITIAL, "reflection": character * 1800}}
                       for n in range(2)]
            self.assertLessEqual(len(lab.proposal_prompt(lab.INITIAL, summary, history)), 12000)
            self.assertLessEqual(len(json.dumps({"initial": lab.INITIAL, "candidate": lab.INITIAL,
                                   "history": lab.development_history(history)})) + 1000, 12000)

    def test_complete_match_replay_and_budgeted_sides(self):
        config = lab.arena.validate_config({"horizon": 4})
        record = lab.play(41, {"A": lab.INITIAL, "B": lab.INITIAL}, config)
        self.assertTrue(lab.verify_replay(record))
        self.assertLessEqual(len(record["orders"]), 4)
        record["state_hashes"][-1] = "tampered"
        self.assertFalse(lab.verify_replay(record))

    def test_real_paired_evaluation(self):
        config = lab.arena.validate_config({"horizon": 3})
        report = lab.evaluate(lab.INITIAL, (6,), config)
        self.assertEqual(report["matches"], 8)
        self.assertEqual(lab.paired_gain(report, report), 0)
        self.assertEqual({r["side"] for r in report["rows"]}, {"A", "B"})

    def test_existing_run_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            marker = Path(folder) / "marker"
            marker.write_text("retain", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                lab.run(Path(folder))
            self.assertEqual(marker.read_text(), "retain")


if __name__ == "__main__":
    unittest.main()
