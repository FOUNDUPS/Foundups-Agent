"""Independent automated verification; canned fixtures never authorize inference."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import arena, commander_lab, commander_session as session
from modules.foundups.layer_command.src import commander_task, experiment as lab
from modules.foundups.layer_command.src import feedback_plan as author
from modules.foundups.layer_command.src import feedback_plan_verifier as verifier
from modules.foundups.layer_command.tests.test_commander_session import staged_plan


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class FeedbackVerifierTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix="lc-feedback-verifier-")
        self.root = Path(self.folder.name)
        self.parent = staged_plan(self.root / "synthetic-parent")
        plan = read(self.parent / "plan.json")
        plan.update(future_evaluation={}, proposed_only={})
        commander_lab._write(self.parent / "plan.json", plan)
        commander_lab._write(self.parent / "source-snapshot/plan.json", plan)
        commander_lab._write(self.parent / "receipt.json", dict(plan_digest=lab.digest(plan), synthetic_test_only=True))
        audit = read(self.parent / "independent-audit.json")
        audit.update(plan_digest=lab.digest(plan), artifact_bindings={name: sha(self.parent / name) for name in audit["artifact_bindings"]})
        commander_lab._write(self.parent / "independent-audit.json", audit)
        self.policy = commander_task.starter_policy()
        self.policy["scout_action"] = "move"
        self.prior = self.root / "prior"
        result = session.run(self.prior, self.runtime(self.policy), self.parent, [94601], max_calls=1)
        self.assertEqual(result["status"], "complete")
        verifier.verify_session(self.prior)

    def tearDown(self):
        self.folder.cleanup()

    def runtime(self, policy):
        return session.CannedRuntime([json.dumps(dict(policy=policy, reflection="Explicit synthetic one-field test data."))])

    def stage(self, name="derived", action="baseline", parent=None, prior=None):
        decision = self.root / (name + "-decision.json")
        commander_lab._write(decision, dict(scout_action=action, hypothesis="Measure this one scout action on new public development inputs."))
        path = self.root / name
        author.stage(path, parent or self.parent, prior or self.prior, decision_path=decision,
                     additional_retired_ids=[93001, 93002, 94001, 94002])
        return path

    def test_two_feedback_bound_cycles_verify_without_manual_acceptance_and_are_idempotent(self):
        first = self.stage()
        audit = verifier.verify_plan(first)
        self.assertTrue(audit["accepted"])
        self.assertFalse(audit["spending_authority"])
        before = (first / "independent-audit.json").read_bytes()
        self.assertEqual(verifier.verify(first), audit)
        self.assertEqual((first / "independent-audit.json").read_bytes(), before)
        candidate = copy.deepcopy(self.policy)
        candidate["scout_action"] = "baseline"
        completed = self.root / "cycle1"
        self.assertEqual(session.run(completed, self.runtime(candidate), first, [94602], max_calls=1)["status"], "complete")
        receipt1 = verifier.verify_session(completed)
        self.assertEqual(receipt1["arena_replays_verified"], 16)
        second = self.stage("derived2", "observe", first, completed)
        receipt2 = verifier.verify_plan(second)
        self.assertEqual(read(second / "public-context.json")["prior_policy"], candidate)
        self.assertEqual(receipt2["prior_session_binding"]["session_report_sha256"], sha(completed / "report.json"))
        self.assertEqual(read(second / "private-retired-seeds.json")["seeds"],
                         [90001, 93001, 93002, 94001, 94002, 94601, 94602])
        candidate["scout_action"] = "observe"
        final = self.root / "cycle2"
        self.assertEqual(session.run(final, self.runtime(candidate), second, [94603], max_calls=1)["status"], "complete")
        self.assertTrue(verifier.verify_session(final)["accepted"])
        self.assertEqual(read(final / "report.json")["model_calls"], 0)

    def test_tampered_prompt_decision_or_derivation_never_receives_an_accepted_audit(self):
        for index, mutate in enumerate((
            lambda p: (p / "prompt.txt").write_bytes(b"unbound instructions"),
            lambda p: (p / "decision.json").write_bytes(b'{}'),
            lambda p: (p / "derivation-snapshot/feedback_plan.py").write_bytes(b"different owner"),
        )):
            path = self.stage("bad" + str(index))
            mutate(path)
            with self.subTest(index=index), self.assertRaises(ValueError):
                verifier.verify_plan(path)
            self.assertFalse((path / "independent-audit.json").exists())

    def test_legal_replay_with_wrong_controller_orders_is_independently_rejected(self):
        evaluation = self.prior / "evaluation"
        result = read(evaluation / "report.json")
        context = result["comparisons"][0]["contexts"][0]
        file = evaluation / "replays" / context["replay"]
        record = read(file)
        state = arena.reset(record["seed"], record["config"])
        used = {order["unit_id"] for order in record["turns"][0]["orders"]["A"]["orders"]}
        extra = next(unit["id"] for unit in arena.observe(state, "A")["own_units"] if unit["id"] not in used)
        record["turns"][0]["orders"]["A"]["orders"].append(dict(unit_id=extra, action="WAIT"))
        for tick in record["turns"]:
            state = arena.step(state, tick["orders"])
        altered = arena.export_replay(state)
        self.assertTrue(arena.replay(altered)["ended"])
        commander_lab._write(file, altered)
        context["replay_sha256"] = sha(file)
        commander_lab._write(evaluation / "report.json", result)
        report = read(self.prior / "report.json")
        report["evaluation"]["report_sha256"] = sha(evaluation / "report.json")
        commander_lab._write(self.prior / "report.json", report)
        old_audit = (self.prior / "independent-audit.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "declared_controller_mismatch"):
            verifier.verify_session(self.prior)
        self.assertEqual((self.prior / "independent-audit.json").read_bytes(), old_audit)

    def test_known_accounted_microchange_violation_stops_without_game_or_repeat(self):
        plan = self.stage()
        verifier.verify_plan(plan)
        policy = copy.deepcopy(self.policy)
        policy["scout_action"] = "baseline"
        policy["base_policy"]["parameters"]["aggression"] = .99
        path = self.root / "invalid-candidate"
        result = session.run(path, self.runtime(policy), plan, [94602], max_calls=1)
        self.assertEqual(result["status"], "halted")
        self.assertEqual(result["reason"], "invalid_microchange_proposal")
        self.assertEqual(result["fixture_responses"], 1)
        self.assertIsNone(result["pending_call"])
        self.assertFalse((path / "evaluation").exists())
        with self.assertRaises(ValueError):
            verifier.verify_session(path)
        self.assertFalse((path / "independent-audit.json").exists())

    def test_feedback_owner_expiry_refuses_before_runtime_entry(self):
        plan = self.stage()
        verifier.verify_plan(plan)
        prior_audit = (plan / "independent-audit.json").read_bytes()
        (plan / "derivation-snapshot/feedback_plan.py").write_bytes(b"stale owner")
        owner = self.runtime(self.policy)
        with patch.object(owner, "ask") as ask, self.assertRaises(ValueError):
            session.run(self.root / "no-entry", owner, plan, [94602], max_calls=1)
        ask.assert_not_called()
        self.assertEqual((plan / "independent-audit.json").read_bytes(), prior_audit)
        self.assertFalse((self.root / "no-entry").exists())


if __name__ == "__main__":
    unittest.main()
