"""Independent consumer checks. All owners/quotes are explicit refusal/data fixtures."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from modules.foundups.layer_command.src import commander_session as session
from modules.foundups.layer_command.src import commander_task, experiment as lab
from modules.foundups.layer_command.tests.test_commander_session import staged_plan


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


class CommanderSessionHoldouts(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="lc-session-independent-")
        self.root = Path(self.folder.name)
        self.plan = staged_plan(self.root / "synthetic-plan")
        self.output = self.root / "session"

    def tearDown(self):
        self.folder.cleanup()

    def owner(self, text=None):
        return session.CannedRuntime([text or commander_task.offline_fixtures()["novel"]])

    def test_pending_is_durable_before_uncertain_effect_and_existing_run_never_reenters(self):
        owner = self.owner()
        calls = []
        def uncertain(*args):
            before = read(self.output / "report.json")
            self.assertEqual(before["calls_used"], 1)
            self.assertEqual(before["pending_call"]["id"], "agent-a")
            calls.append(args)
            raise TimeoutError("fixture: effect cannot be established")
        with patch.object(owner, "ask", side_effect=uncertain):
            result = session.run(self.output, owner, self.plan, [93401], max_calls=1)
            self.assertEqual(result["status"], "halted")
            self.assertEqual(result["reason"], "session_effects_unknown")
            self.assertIsNotNone(result["pending_call"])
            self.assertEqual(len(calls), 1)
            self.assertFalse((self.output / "evaluation").exists())
            with self.assertRaises(FileExistsError):
                session.run(self.output, owner, self.plan, [93401], max_calls=1)
            self.assertEqual(len(calls), 1)

    def test_accounted_provider_record_and_raw_output_exist_before_parser_rejection(self):
        owner = self.owner("{invalid-json")
        def reject_after_inspection(content):
            before = read(self.output / "report.json")
            self.assertEqual(len(before["provider_evidence"]), 1)
            self.assertEqual(before["provider_evidence"][0]["accounting_complete"], True)
            self.assertEqual(before["fixture_responses"], 1)
            self.assertEqual(before["parsed_proposals"], 0)
            self.assertIsNone(before["pending_call"])
            self.assertEqual((self.output / "proposals/agent-a.txt").read_text(), content)
            raise ValueError("synthetic parser refusal")
        with patch.object(commander_task, "parse_proposal", side_effect=reject_after_inspection):
            result = session.run(self.output, owner, self.plan, [93401], max_calls=1)
        self.assertEqual(result["reason"], "invalid_commander_proposal")
        self.assertEqual(result["fixture_responses"], 1)
        self.assertEqual(result["parsed_proposals"], 0)
        self.assertEqual(result["model_calls"], 0)
        self.assertFalse((self.output / "evaluation").exists())

    def test_fixed_control_remains_legacy_initial_in_real_referee_evaluation(self):
        initial = copy.deepcopy(lab.INITIAL)
        result = session.run(self.output, self.owner(), self.plan, [93401], max_calls=1)
        self.assertEqual(result["status"], "complete")
        contract = read(self.output / "contract.json")
        evaluation = read(self.output / "evaluation/contract.json")
        fixed = dict(controller="legacy", policy=initial)
        self.assertEqual(contract["fixed_control"], fixed)
        self.assertEqual(evaluation["profiles"][0], dict(id="legacy-initial", **fixed))
        self.assertEqual(evaluation["profiles"][1]["controller"], "commander")
        self.assertEqual(result["evaluation"]["matches_completed"], 16)
        self.assertEqual((result["model_calls"], result["provider_generations_observed"]), (0, 0))
        self.assertEqual((result["fixture_responses"], result["parsed_proposals"]), (1, 1))
        self.assertFalse(result["policy_selected"])
        self.assertFalse(result["production_promotion"])
        self.assertEqual(lab.INITIAL, initial)
        self.assertFalse((self.output / "native-budget.json").exists())

    def test_quote_time_plan_or_source_expiry_stops_before_output_and_owner_entry(self):
        owner = self.owner()
        quote = owner.quote
        def stale_quote(*args):
            result = quote(*args)
            (self.plan / "prompt.txt").write_bytes(b"changed after initial validation")
            return result
        with patch.object(owner, "quote", side_effect=stale_quote), patch.object(owner, "ask") as ask:
            with self.assertRaises(ValueError):
                session.run(self.output, owner, self.plan, [93401], max_calls=1)
            ask.assert_not_called()
        self.assertFalse(self.output.exists())
        other_plan = staged_plan(self.root / "other-plan")
        current = session._sources()
        changed = dict(current, **{"commander_session.py": "0" * 64})
        with patch.object(session, "_sources", side_effect=[current, changed]), patch.object(owner, "ask") as ask:
            with self.assertRaises(ValueError):
                session.run(self.output, owner, other_plan, [93401], max_calls=1)
            ask.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_closed_native_quote_cannot_create_a_session_or_fall_back_to_canned(self):
        # Uninitialized exact-type refusal double: no constructor, ledger, key or SDK entry.
        owner = object.__new__(session.NativeRuntime)
        with patch.object(owner, "quote", return_value=dict(ok=False)) as quote, patch.object(owner, "ask") as ask:
            with self.assertRaisesRegex(ValueError, "runtime_quote_unavailable"):
                session.run(self.output, owner, self.plan, [93401], max_calls=1, mode="LIVE_NATIVE")
            quote.assert_called_once()
            ask.assert_not_called()
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
