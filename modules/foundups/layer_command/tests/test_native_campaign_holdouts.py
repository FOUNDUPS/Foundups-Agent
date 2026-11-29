"""Independent campaign controls. Runtime/evaluator fixtures are explicitly synthetic.

These tests make no provider calls and do not qualify an AI improvement.
"""
import copy
from decimal import Decimal
import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from modules.foundups.layer_command.src import campaign
from modules.foundups.layer_command.src import native_runtime as native


class SyntheticRuntime:
    def __init__(self, policy=None):
        self.policy = copy.deepcopy(policy or campaign.lab.INITIAL)
        self.calls = []
        self.quote_identity = "independent-synthetic-budget"

    def quote(self, prompt, role):
        return dict(ok=True, reservation_usd="0.02", max_input_tokens=4096,
                    max_output_tokens=1024, remaining_calls=24-len(self.calls),
                    remaining_usd="1", budget_contract_digest=self.quote_identity)

    def ask(self, prompt, role):
        self.calls.append((prompt, role))
        value = (dict(policy=self.policy, reflection="Synthetic held-out fixture.")
                 if role == "proposer" else dict(accept=True, reason="Synthetic fixture."))
        return dict(ok=True, content=json.dumps(value), evidence=dict(
            synthetic_test=True, made_network_call=False, accounting_complete=True,
            cost_usd="0.001", usage=dict(total_tokens=100)))


def synthetic_evaluate(path, state, policy, seeds, league, label, start):
    """Selection-state fixture only; no claim that these are actual game results."""
    fitness = float(label.endswith("candidate"))
    rows = [dict(seed=seed, opponent=opponent["id"], side=side, fitness=fitness,
                 trajectory_digest="synthetic-candidate" if label.endswith("candidate") else "synthetic-control")
            for opponent in league for seed in seeds for side in ("A", "B")]
    return dict(matches=len(rows), fitness=fitness, average_turns=1, draw_rate=0, rows=rows)


class NativeCampaignHoldouts(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="layer-command-independent-campaign-")
        self.path = Path(self.temp.name) / "campaign"
        # Separate workers may still write native_runtime.py during these offline tests.
        self.sources = patch.object(campaign, "_sources", return_value={"campaign.py":hashlib.sha256(Path(campaign.__file__).read_bytes()).hexdigest()})
        self.sources.start()

    def tearDown(self):
        self.sources.stop()
        self.temp.cleanup()

    def create(self, **overrides):
        caps = dict(max_batches=2, max_calls=4, max_matches=200, train_seeds=1,
                    validation_seeds=1, test_seeds=1, league_archive=0)
        caps.update(overrides)
        return campaign.create_campaign(self.path, {"horizon": 1}, caps,
                                        seed_namespace="sealed-independent-fixture")

    def test_reads_latest_checkpoint_after_exclusive_claim(self):
        self.create()
        original_open = Path.open
        injected = False

        def open_with_prior_completion(path, mode="r", *args, **kwargs):
            nonlocal injected
            if path.name == "runner.lock" and mode == "x" and not injected:
                injected = True
                completed = campaign.load_campaign(self.path)
                completed["calls_used"] = 1
                completed["invocations"] = 1
                campaign._save(self.path, completed)
            return original_open(path, mode, *args, **kwargs)

        with patch.object(Path, "open", new=open_with_prior_completion):
            report = campaign.run_campaign(self.path, None, resume=True)
        self.assertEqual(report["calls_used"], 1)
        self.assertEqual(report["stop_reason"], "admitted_runtime_required")
        self.assertFalse((self.path / "runner.lock").exists())

    def test_existing_claim_cannot_dispatch_or_mutate_checkpoint(self):
        self.create()
        before = (self.path / "checkpoint.json").read_bytes()
        (self.path / "runner.lock").write_text("another-owner", encoding="ascii")
        runtime = SyntheticRuntime()
        with self.assertRaises(FileExistsError):
            campaign.run_campaign(self.path, runtime)
        self.assertEqual(runtime.calls, [])
        self.assertEqual((self.path / "checkpoint.json").read_bytes(), before)
        self.assertEqual((self.path / "runner.lock").read_text(), "another-owner")

    def test_reservation_is_durable_before_native_entry_and_unknown_never_retries(self):
        self.create()
        runtime = SyntheticRuntime()

        def interrupted(prompt, role):
            runtime.calls.append((prompt, role))
            saved = campaign.load_campaign(self.path)
            self.assertEqual(saved["calls_used"], 1)
            self.assertEqual(saved["pending_call"]["role"], role)
            self.assertEqual(saved["pending_call"]["prompt_digest"], campaign.lab.digest(prompt))
            raise TimeoutError("synthetic provider outcome unknown")

        runtime.ask = interrupted
        with patch.object(campaign, "_evaluate", side_effect=synthetic_evaluate):
            report = campaign.run_campaign(self.path, runtime)
        self.assertTrue(report["pending_effects"])
        self.assertEqual(report["status"], "halted")
        campaign.run_campaign(self.path, runtime, resume=True)
        self.assertEqual(len(runtime.calls), 1)

    def test_paid_evidence_survives_invalid_proposal(self):
        self.create(max_batches=1)
        runtime = SyntheticRuntime()
        original = runtime.ask

        def invalid(prompt, role):
            result = original(prompt, role)
            result["content"] = "not JSON"
            return result

        runtime.ask = invalid
        with patch.object(campaign, "_evaluate", side_effect=synthetic_evaluate):
            report = campaign.run_campaign(self.path, runtime)
        self.assertEqual(report["calls_used"], 1)
        self.assertEqual(report["tokens_used"], 100)
        self.assertEqual(report["usd_used"], "0.001")
        self.assertEqual(len(report["provider_evidence"]), 1)
        self.assertEqual(report["incumbent"], campaign.lab.INITIAL)
        self.assertFalse(report["pending_effects"])

    def test_overrun_halts_before_selection_and_retains_actual_cost(self):
        self.create()
        runtime = SyntheticRuntime()
        original = runtime.ask

        def overrun(prompt, role):
            result = original(prompt, role)
            result["evidence"]["cost_usd"] = "0.03"
            return result

        runtime.ask = overrun
        with patch.object(campaign, "_evaluate", side_effect=synthetic_evaluate):
            report = campaign.run_campaign(self.path, runtime)
        self.assertEqual(report["stop_reason"], "reported_budget_overrun")
        self.assertEqual(report["usd_used"], "0.03")
        self.assertEqual(report["incumbent"], campaign.lab.INITIAL)
        campaign.run_campaign(self.path, runtime, resume=True)
        self.assertEqual(len(runtime.calls), 1)

    def test_runtime_budget_identity_cannot_change_on_resume(self):
        self.create()
        runtime = SyntheticRuntime()
        with patch.object(campaign, "_evaluate", side_effect=synthetic_evaluate):
            campaign.run_campaign(self.path, runtime, max_batches=1)
            before = len(runtime.calls)
            runtime.quote_identity = "different-synthetic-budget"
            report = campaign.run_campaign(self.path, runtime, resume=True)
        self.assertEqual(report["stop_reason"], "runtime_budget_contract_drift")
        self.assertEqual(len(runtime.calls), before)

    def test_interrupted_sealed_test_is_retired_and_never_retried(self):
        self.create()
        runtime = SyntheticRuntime()
        attempted = []

        def interrupted_test(path, state, policy, seeds, league, label, start):
            if label == "test-control":
                attempted.append(tuple(seeds))
                raise KeyboardInterrupt("synthetic process interruption")
            return synthetic_evaluate(path, state, policy, seeds, league, label, start)

        with patch.object(campaign, "_evaluate", side_effect=interrupted_test):
            with self.assertRaises(KeyboardInterrupt):
                campaign.run_campaign(self.path, runtime, max_batches=1)
        before = campaign.load_campaign(self.path)
        self.assertEqual(before["incumbent"], campaign.lab.INITIAL)
        with patch.object(campaign, "_evaluate", side_effect=synthetic_evaluate):
            report = campaign.run_campaign(self.path, runtime, resume=True)
        saved = campaign.load_campaign(self.path)
        self.assertEqual(saved["batches"][0]["reason"], "interrupted_batch_splits_retired")
        self.assertNotEqual(tuple(saved["batches"][1]["splits"]["test"]), attempted[0])
        self.assertEqual(len(saved["used_seeds"]), len(set(saved["used_seeds"])))
        self.assertEqual(report["calls_used"], 4)
        for prompt, _ in runtime.calls:
            self.assertNotIn(saved["seed_namespace"], prompt)
            for seed in saved["used_seeds"]:
                self.assertNotIn(str(seed), prompt)

    def test_real_games_pair_sides_and_saved_replays_reproduce(self):
        self.create(max_batches=1)
        report = campaign.run_campaign(self.path, SyntheticRuntime())
        self.assertEqual(report["matches_completed"], 48)
        records = [json.loads(path.read_text()) for path in (self.path / "replays").glob("*.json")]
        self.assertEqual(len(records), 48)
        self.assertTrue(all(campaign.lab.verify_replay(record) for record in records))
        saved = campaign.load_campaign(self.path)
        self.assertEqual(len(saved["used_seeds"]), 3)
        self.assertFalse(report["production_promotion"])
        self.assertFalse(report["general_improvement_proved"])
        self.assertFalse(report["trained_weights"])

    def test_model_feedback_excludes_held_out_derived_retention_bit(self):
        self.create()
        state = campaign.load_campaign(self.path)
        state["contract"]["development_history"] = [dict(
            policy=copy.deepcopy(campaign.lab.INITIAL), reflection="Public development feedback.",
            training_gain=.1, validation_gain=.1, critic_accept=True,
            critic_reason="Public critique.", retained=False)]
        state["batches"] = [dict(
            proposal=dict(policy=copy.deepcopy(campaign.lab.INITIAL), reflection="Public proposal."),
            training_gain=.2, validation_gain=.2,
            review=dict(accept=True, reason="Public review."), accepted=True,
            test_gain=.314159, splits=dict(test=[987654321234]))]
        feedback = campaign._public_feedback(state)
        self.assertEqual(len(feedback), 2)
        for record in feedback:
            self.assertNotIn("retained", record)
            self.assertNotIn("accepted", record)
            self.assertNotIn("test_gain", record)
            self.assertNotIn("splits", record)
        training = dict(matches=64, fitness=.5, average_turns=24, draw_rate=.1)
        for prompt in (campaign._prompt(state, training), campaign._review_prompt(
                state, campaign.lab.INITIAL, .2, .2)):
            self.assertNotIn("987654321234", prompt)
            self.assertNotIn("0.314159", prompt)
            self.assertNotIn('"retained"', prompt)
            self.assertLessEqual(len(prompt.encode("utf-8")), 10000)


class NativeBoundaryHoldouts(unittest.TestCase):
    """Public-hook fixtures and ledger construction only; no process launches."""

    @staticmethod
    def request(**changes):
        import httpx
        body = dict(model=native.MODEL, max_tokens=native.OUTPUT_PER_REQUEST,
                    stream=False, provider=copy.deepcopy(native.PROVIDER),
                    messages=[dict(role="user", content="Synthetic fixture only.")])
        body.update(changes)
        return httpx.Request("POST", native.BASE_URL + "/chat/completions", json=body)

    def test_native_call_and_spend_caps_are_frozen_after_construction(self):
        with tempfile.TemporaryDirectory(prefix="lc-independent-native-caps-") as folder:
            for index, (name, value) in enumerate((
                ("max_usd", Decimal("100")), ("max_calls", 100),
                ("timeout_seconds", 999), ("model", "unqualified/model"),
            )):
                runtime = native.NativeRuntime(campaign_root=Path(folder) / str(index))
                try:
                    setattr(runtime, name, value)
                except (AttributeError, TypeError):
                    continue
                with self.assertRaises((ValueError, RuntimeError)):
                    runtime.quote("Synthetic test.", "proposer")

    def test_fourth_native_request_rejected_before_egress(self):
        observer = native.NativeRequestObserver()
        for _ in range(3):
            observer.before(self.request())
        self.assertEqual(len(observer.rows), 3)
        with self.assertRaises(ValueError):
            observer.before(self.request())
        self.assertEqual(len(observer.rows), 3)

    def test_changed_provider_tools_or_output_cap_are_never_admitted(self):
        for change in (
            dict(provider={**native.PROVIDER, "allow_fallbacks": True}),
            dict(tools=[dict(type="function", function=dict(name="forbidden"))]),
            dict(max_tokens=native.OUTPUT_PER_REQUEST + 1),
            dict(stream=True),
        ):
            with self.subTest(change=change):
                observer = native.NativeRequestObserver()
                with self.assertRaises(ValueError):
                    observer.before(self.request(**change))
                self.assertEqual(observer.rows, [])

    def test_unexpected_served_model_cannot_receive_complete_accounting(self):
        import httpx
        observer = native.NativeRequestObserver()
        request = self.request()
        observer.before(request)
        response = httpx.Response(200, request=request, json=dict(
            id="synthetic-generation-id", model="different/unqualified-model", provider="Venice",
            usage=dict(prompt_tokens=10, completion_tokens=2, total_tokens=12, cost=0.00001)))
        observer.after(response)
        self.assertNotEqual(observer.rows[0]["status"], "complete")


if __name__ == "__main__":
    unittest.main()
