# -*- coding: utf-8 -*-
"""Tests for Blood v0.0.26 Pilot #9 (`O2ing` Claim-Review-Receipt Kernel) and `O2ingClaimLedger`."""

from __future__ import annotations

import random
import shutil
import pytest

from modules.ai_intelligence.o2ing_evidence_monitor.src import (
    O2ING_CLAIM_REVOKED,
    O2ING_CLAIM_VERIFIED_RECEIPT,
    VERIFIED_RECEIPT_SCHEMA,
    O2ingClaimLedger,
    O2ingSidecarStore,
)
from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
    close_blood_live_engine,
    evaluate_o2ing_claim_transition_live,
    py_evaluate_o2ing_claim_transition,
    run_blood_wasm_batch,
)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for Blood WASM parity check")
def test_blood_pilot9_claim_transition_120_vector_wasm_parity():
    rng = random.Random(102026)
    batch_items = []
    expected = []

    for idx in range(120):
        cur = rng.randint(0, 6)
        act = rng.randint(0, 5)
        author = rng.choice([0, 12, 101, 0xCAFE_0102])
        reviewer = rng.choice([0, 12, 101, 202, 0xBEEF_0201])
        ev_cnt = rng.choice([0, 1, 3, 42])
        ev_tag = 0 if ev_cnt == 0 else rng.choice([0, 1, 0x0102_CAFE, 0xFFFF_FFFE])
        flags = rng.randint(0, 3)
        dec = rng.randint(0, 3)
        claim_ts = 1_700_000_000_000 + idx * 100
        rev_ts = claim_ts + rng.choice([-50, 0, 250, 5_000])
        now_ts = max(0, rev_ts + rng.choice([-10, 0, 100, 120_000]))
        ttl_ms = rng.choice([0, 60_000])

        ctrl_p = ((cur & 0xFF) << 24) | ((act & 0xFF) << 16) | ((flags & 0xFF) << 8) | (dec & 0xFF)
        act_p = ((author & 0xFFFF_FFFF) << 32) | (reviewer & 0xFFFF_FFFF)
        ev_p = ((ev_cnt & 0xFFFF_FFFF) << 32) | (ev_tag & 0xFFFF_FFFF)
        batch_items.append({
            "op": "o2ing_claim_transition",
            "ctrl_packed": ctrl_p,
            "actors_packed": str(act_p),
            "ev_packed": str(ev_p),
            "claim_ts_ms": str(claim_ts),
            "review_ts_ms": str(rev_ts),
            "now_ts_ms": str(now_ts),
            "max_review_ttl_ms": str(ttl_ms),
        })
        py_out = py_evaluate_o2ing_claim_transition(
            current_state=cur,
            action=act,
            author_id=author,
            reviewer_id=reviewer,
            evidence_count=ev_cnt,
            evidence_digest_tag=ev_tag,
            flags=flags,
            review_decision=dec,
            claim_ts_ms=claim_ts,
            review_ts_ms=rev_ts,
            now_ts_ms=now_ts,
            max_review_ttl_ms=ttl_ms,
        )
        expected.append(list(py_out))

    wasm_results = run_blood_wasm_batch(batch_items)
    assert wasm_results == expected

    try:
        live_out = evaluate_o2ing_claim_transition_live(
            current_state=1,
            action=3,
            author_id=12,
            reviewer_id=102,
            evidence_count=2,
            evidence_digest_tag=0x0102_CAFE,
            flags=1,
            review_decision=1,
            claim_ts_ms=1000,
            review_ts_ms=1200,
            now_ts_ms=1250,
            max_review_ttl_ms=60_000,
            backend="wasm",
        )
        assert live_out[0] == O2ING_CLAIM_VERIFIED_RECEIPT
        assert live_out[2] == 1
        assert live_out[3] > 0
    finally:
        close_blood_live_engine()


def test_o2ing_claim_ledger_rejects_unbacked_causal_self_review_and_expired_claims(tmp_path):
    store = O2ingSidecarStore(session_id="o2s_claim_neg_test", base_dir=tmp_path)
    try:
        ev1 = store.append_event(
            source_layer="tts_output",
            event_type="tts_retranscribed_segment",
            payload={"raw_tokens": "O1O2 observed on clean fiber"},
            timestamp_utc_ms=10_000,
        )
        ledger = O2ingClaimLedger(store, backend="python")

        # 1. Direct review on DRAFT without bound evidence must fail closed
        ledger.create_claim(
            claim_id="c_draft_shortcut",
            author="0102-sidecar",
            statement="Observed O1O2 glyph substitution in TTS output.",
            claim_ts_ms=10_100,
        )
        r_shortcut = ledger.record_review(
            "c_draft_shortcut",
            reviewer="0102-auditor",
            decision="APPROVE",
            review_ts_ms=10_200,
            now_ts_ms=10_250,
        )
        assert r_shortcut["receipt_issued"] is False
        assert r_shortcut["state"] == "DRAFT"
        assert r_shortcut["reason"] == "ILLEGAL_TRANSITION"

        # 2. Binding unknown event_id must fail closed with MISSING_EVIDENCE
        ledger.create_claim(
            claim_id="c_missing_ev",
            author="0102-sidecar",
            statement="Observed O1O2 glyph substitution.",
            claim_ts_ms=10_100,
        )
        r_missing = ledger.bind_evidence("c_missing_ev", event_ids=["ev_nonexistent_999"], now_ts_ms=10_150)
        assert r_missing["state"] == "REJECTED"
        assert r_missing["reason"] == "MISSING_EVIDENCE"

        # 3. Ungrounded causal assertion without correlated evidence must fail closed
        ledger.create_claim(
            claim_id="c_causal_overclaim",
            author="0102-sidecar",
            statement="TTS artifact was caused by packet loss on hidden server.",
            correlated_evidence=False,
            claim_ts_ms=10_100,
        )
        r_causal = ledger.bind_evidence("c_causal_overclaim", event_ids=[ev1["event_id"]], now_ts_ms=10_150)
        assert r_causal["state"] == "REJECTED"
        assert r_causal["reason"] == "UNGROUNDED_CAUSAL_CLAIM"

        # 4. Self-review (author == reviewer) must fail closed with SELF_REVIEW_FORBIDDEN
        ledger.create_claim(
            claim_id="c_self_review",
            author="0102-sidecar",
            statement="Observed O1O2 glyph substitution at segment 1.",
            claim_ts_ms=10_100,
        )
        assert ledger.bind_evidence("c_self_review", event_ids=[ev1["event_id"]], now_ts_ms=10_150)["state"] == "EVIDENCE_BOUND"
        assert ledger.submit_for_review("c_self_review", now_ts_ms=10_180)["state"] == "UNDER_REVIEW"
        r_self = ledger.record_review(
            "c_self_review",
            reviewer="0102-sidecar",
            decision="APPROVE",
            review_ts_ms=10_200,
            now_ts_ms=10_220,
        )
        assert r_self["receipt_issued"] is False
        assert r_self["state"] == "REJECTED"
        assert r_self["reason"] == "SELF_REVIEW_FORBIDDEN"

        # 5. Expired review past max_review_ttl_ms must fail closed
        ledger.create_claim(
            claim_id="c_expired",
            author="0102-sidecar",
            statement="Observed O1O2 glyph substitution at segment 1.",
            claim_ts_ms=10_100,
        )
        ledger.bind_evidence("c_expired", event_ids=[ev1["event_id"]], now_ts_ms=10_150)
        r_exp = ledger.record_review(
            "c_expired",
            reviewer="0102-auditor",
            decision="APPROVE",
            review_ts_ms=10_200,
            now_ts_ms=90_000,
            max_review_ttl_ms=5_000,
        )
        assert r_exp["receipt_issued"] is False
        assert r_exp["state"] == "REJECTED"
        assert r_exp["reason"] == "STALE_OR_EXPIRED_REVIEW"
    finally:
        store.close()


def test_o2ing_claim_ledger_issues_verified_receipt_and_enforces_terminal_revocation(tmp_path):
    backend = "wasm" if shutil.which("node") is not None else "python"
    store = O2ingSidecarStore(session_id="o2s_claim_pos_test", base_dir=tmp_path)
    try:
        ev_tts = store.append_event(
            source_layer="tts_output",
            event_type="tts_retranscribed_segment",
            payload={"raw_tokens": "O1O2 spoken while LAN gateway clean"},
            timestamp_utc_ms=20_000,
        )
        ev_net = store.append_event(
            source_layer="network_telemetry",
            event_type="transport_probe",
            payload={"gateway_loss_pct": 0.0, "gateway_rtt_ms": 1.0},
            timestamp_utc_ms=20_050,
        )
        ledger = O2ingClaimLedger(store, backend=backend)
        ledger.create_claim(
            claim_id="c_valid_001",
            author="0102-sidecar",
            statement="Observed O1O2 substitution in TTS output with 0% LAN gateway loss.",
            claim_ts_ms=20_100,
        )
        b_res = ledger.bind_evidence(
            "c_valid_001",
            event_ids=[ev_tts["event_id"], ev_net["event_id"]],
            now_ts_ms=20_150,
        )
        assert b_res["state"] == "EVIDENCE_BOUND"
        s_res = ledger.submit_for_review("c_valid_001", now_ts_ms=20_200)
        assert s_res["state"] == "UNDER_REVIEW"

        v_res = ledger.record_review(
            "c_valid_001",
            reviewer="0102-independent-reviewer",
            decision="APPROVE",
            review_notes="Verified raw JSONL/SQLite hash chain and distinct layer records.",
            review_ts_ms=20_300,
            now_ts_ms=20_350,
        )
        assert v_res["receipt_issued"] is True
        assert v_res["state"] == "VERIFIED_RECEIPT"
        receipt = v_res["receipt"]
        assert receipt is not None
        assert receipt["schema"] == VERIFIED_RECEIPT_SCHEMA
        assert len(receipt["receipt_sha256"]) == 64
        assert receipt["blood_commitment_tag"] > 0
        assert receipt["evidence_count"] == 2
        assert receipt["author"] != receipt["reviewer"]

        # Revocation is an absorbing terminal sink
        rev_res = ledger.revoke_claim("c_valid_001", reason_note="Superseded by Stage-2 audit", now_ts_ms=21_000)
        assert rev_res["state"] == "REVOKED"
        assert ledger.get_claim("c_valid_001").state_code == O2ING_CLAIM_REVOKED
        assert ledger.get_claim("c_valid_001").verified_receipt is None

        resurrect = ledger.bind_evidence("c_valid_001", event_ids=[ev_tts["event_id"]], now_ts_ms=21_100)
        assert resurrect["state"] == "REVOKED"
        assert resurrect["reason"] == "TERMINAL_REVOKED"
    finally:
        close_blood_live_engine()
        store.close()
