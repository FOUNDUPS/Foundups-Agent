"""Offline call-chain regression: result data alone grants no verification authority."""

from dataclasses import replace
import gc
import tempfile
import threading
import unittest

from modules.foundups.hapticsign.src import hapticsign_trust_boundary as boundary
from modules.foundups.hapticsign.tests.test_hapticsign_trust_boundary import (
    NOW_EPOCH, _build_synthetic_policy, _make_signed_wire,
)


class TestActionGateVerificationBinding(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hapticsign_binding_")
        self.store = boundary.PersistentReplayStore(self.tmp.name + "/replay.sqlite")
        self.policy = _build_synthetic_policy()
        self.request = {"action": "write_private_note", "target": "synthetic-note",
                        "params": {"text": "synthetic"}, "artifact_digest": "a" * 64}
        self.receipt = boundary.sign_approval_receipt(
            receipt_id="binding-receipt", principal_id="012", action=self.request["action"],
            target=self.request["target"], params=self.request["params"],
            artifact_digest=self.request["artifact_digest"], expires_at=NOW_EPOCH + 30,
            approval_hmac_key=self.policy.approval_hmac_key)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def verified(self):
        return boundary.verify_envelope(
            _make_signed_wire(self.policy, scope="write_private_note",
                              payload={"action_request": self.request}),
            policy=self.policy, store=self.store, now_epoch=NOW_EPOCH)

    def gate(self, result, **changes):
        kwargs = dict(approval_receipt=self.receipt, policy=self.policy,
                      store=self.store, now_epoch=NOW_EPOCH)
        kwargs.update(changes)
        return boundary.evaluate_action_gate(result, **kwargs)

    def denied_without_consumption(self, result, **changes):
        denied = self.gate(result, **changes)
        self.assertEqual(denied.decision, "BLOCKED")
        self.assertFalse(denied.effect_executed)
        self.assertTrue(self.store.try_consume_approval(
            receipt_id="binding-receipt", consumed_at=NOW_EPOCH,
            action=self.request["action"], target=self.request["target"]))

    def test_constructed_result_has_no_verification_authority(self):
        fabricated = boundary.EnvelopeResult(
            decision="ACCEPT_MESSAGE", reason="ENVELOPE_VALID", principal_id="012",
            sender_id="agent-A", audience_id="reddog-core", scope="write_private_note",
            action_request=self.request)
        self.denied_without_consumption(fabricated)

    def test_copy_is_not_the_verified_instance(self):
        self.denied_without_consumption(replace(self.verified()))

    def test_nested_request_mutation_is_detected(self):
        result = self.verified()
        result.action_request["params"]["text"] = "changed"
        self.denied_without_consumption(result)

    def test_bool_integer_mutation_is_detected(self):
        self.request["params"]["count"] = 1
        result = self.verified()
        result.action_request["params"]["count"] = True
        self.denied_without_consumption(result)

    def test_policy_copy_does_not_inherit_verification(self):
        self.denied_without_consumption(self.verified(), policy=replace(self.policy))

    def test_policy_scope_revocation_is_detected(self):
        result = self.verified()
        self.policy.sender_scopes["agent-A"]["dyadic_bus"] = frozenset()
        self.denied_without_consumption(result)

    def test_changed_key_policy_is_detected(self):
        result = self.verified()
        self.policy.keys["kid-agent-A-v1"] = replace(
            self.policy.keys["kid-agent-A-v1"], revoked=True)
        self.denied_without_consumption(result)

    def test_different_store_does_not_inherit_verification(self):
        other = boundary.PersistentReplayStore(self.tmp.name + "/other.sqlite")
        try:
            self.denied_without_consumption(self.verified(), store=other)
        finally:
            other.close()

    def test_delayed_or_noninteger_evaluation_requires_fresh_processing(self):
        result = self.verified()
        for clock in (NOW_EPOCH + 1, True, float(NOW_EPOCH)):
            with self.subTest(clock=clock):
                self.assertEqual(self.gate(result, now_epoch=clock).decision, "BLOCKED")

    def test_verified_exact_instance_still_allows_once(self):
        result = self.verified()
        self.assertEqual(self.gate(result).decision, "ALLOW_ACTION")
        self.assertEqual(self.gate(result).reason, "CONSUMED_APPROVAL")

    def test_drift_during_receipt_validation_blocks_before_consumption(self):
        result = self.verified()
        paused, changed = threading.Event(), threading.Event()
        policy = self.policy

        class PausedReceipt(dict):
            def keys(receipt):
                paused.set()
                if not changed.wait(5):
                    raise RuntimeError("synthetic revocation barrier timed out")
                return super().keys()

        def revoke():
            if paused.wait(5):
                policy.sender_scopes["agent-A"]["dyadic_bus"] = frozenset()
                changed.set()

        thread = threading.Thread(target=revoke)
        thread.start()
        try:
            self.denied_without_consumption(result, approval_receipt=PausedReceipt(self.receipt))
        finally:
            changed.set()
            thread.join(5)
        self.assertFalse(thread.is_alive())

    def test_host_serializes_processing_and_policy_revocation(self):
        # This is an explicit host contract fixture, not a lock supplied by the
        # module. Both the operation and policy writer must use the same lock.
        lifecycle_lock = threading.RLock()
        writer_ready, revoked = threading.Event(), threading.Event()

        def revoke():
            writer_ready.set()
            with lifecycle_lock:
                self.policy.sender_scopes["agent-A"]["dyadic_bus"] = frozenset()
                revoked.set()

        wire = _make_signed_wire(self.policy, scope="write_private_note",
                                  payload={"action_request": self.request})
        with lifecycle_lock:
            thread = threading.Thread(target=revoke)
            thread.start()
            self.assertTrue(writer_ready.wait(5))
            self.assertFalse(revoked.is_set())
            outcome = boundary.process_wire_message(
                wire, approval_receipt=self.receipt, policy=self.policy,
                store=self.store, now_epoch=NOW_EPOCH)
            self.assertEqual(outcome.action_gate.decision, "ALLOW_ACTION")
            self.assertFalse(revoked.is_set())
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertTrue(revoked.is_set())
        after = boundary.process_wire_message(
            _make_signed_wire(self.policy, nonce="after-revocation", scope="write_private_note",
                              payload={"action_request": self.request}),
            approval_receipt=self.receipt, policy=self.policy,
            store=self.store, now_epoch=NOW_EPOCH)
        self.assertEqual(after.envelope.decision, "DENY_MESSAGE")
        self.assertEqual(after.envelope.reason, "SCOPE_VIOLATION")
        self.assertEqual(after.action_gate.decision, "BLOCKED")

    def test_verification_registry_does_not_keep_result_alive(self):
        import weakref
        result = self.verified()
        ref = weakref.ref(result)
        del result
        gc.collect()
        self.assertIsNone(ref())
