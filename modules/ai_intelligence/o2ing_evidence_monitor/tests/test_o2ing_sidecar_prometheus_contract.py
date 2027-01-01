# -*- coding: utf-8 -*-
"""Automated Contract & Replay Test Suite for `O2ING-SIGNAL-ARTIFACT-20261227#S04-LOCAL-EVIDENCE-SIDECAR`.

Verifies all 17 required behavioral, security, immutability, multi-window correlation, and
deterministic 7-scenario replay invariants, plus `Blood v0.0.26` Pilot #8 WASM differential parity.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import random
import shutil
import sqlite3

import numpy as np
import pytest

from modules.ai_intelligence.o2ing_evidence_monitor.src import (
    CapturedAudioSegment,
    O2ingDefensiveSidecar,
    O2ingDualBusRingWorker,
    O2ingSidecarStore,
    STATE_ARMED_ACTIVE_CAPTURE,
    STATE_DORMANT_SENTINEL,
    UnbiasedLocalSTTWorker,
    assess_event_across_windows,
    compute_acoustic_features,
    compute_cross_bus_bleed,
    detect_glyph_and_layer_artifacts,
    resolve_output_capture_plan,
    run_deterministic_o2ing_replay,
    try_dispatch_o2ing_cli,
)
from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
    evaluate_o2ing_causal_window_live,
    evaluate_o2ing_sidecar_flags_live,
    py_evaluate_o2ing_causal_window,
    py_evaluate_o2ing_sidecar_flags,
)


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for Blood WASM parity")
def test_blood_pilot8_causal_window_and_sidecar_flags_wasm_parity():
    rng = random.Random(2026123108)
    for _ in range(80):
        kw = {
            "artifact_present": rng.choice([False, True]),
            "telemetry_coverage_mask": rng.choice([0, 1, 2, 3]),
            "fault_mask": rng.choice([0, 1, 2, 3]),
            "delta_net_ms": rng.choice([25, 180, 750, 3200, 9000]),
            "delta_dev_ms": rng.choice([40, 420, 1400, 8000]),
            "window_ms": rng.choice([100, 500, 1000, 5000]),
        }
        assert evaluate_o2ing_causal_window_live(**kw, backend="wasm") == py_evaluate_o2ing_causal_window(**kw)

    texts = [
        "",
        "O2ING_START We are O2ing with 0102",
        "O2ING_END",
        "O2ING_HOLD_SILENCE",
        "0. zero 1 one O Ø O1O2 012 0202 O-twoing === ``` mm-hmm Goodbye summary unavailable repeat repeat",
        "Clean 0102 O2ing literal 0 and 1",
    ]
    for txt in texts:
        for ctx in (0, 1, 2, 3):
            assert evaluate_o2ing_sidecar_flags_live(txt, context_flags=ctx, backend="wasm") == py_evaluate_o2ing_sidecar_flags(txt, context_flags=ctx)


def test_dormant_until_triggered_session_start_and_stop(tmp_path: Path):
    sc = O2ingDefensiveSidecar(base_dir=tmp_path)
    # Dormant by default: zero active session, zero audio worker
    assert sc.state == STATE_DORMANT_SENTINEL
    assert sc.session_id is None

    res_start = sc.ingest_marker_or_command_text("O2ING_START", source="livechat", is_authorized=True, timestamp_utc_ms=1000)
    assert res_start is not None
    assert sc.state == STATE_ARMED_ACTIVE_CAPTURE
    sid = sc.session_id
    assert sid is not None

    res_stop = sc.ingest_marker_or_command_text("O2ING_END", source="livechat", is_authorized=True, timestamp_utc_ms=2000)
    assert res_stop is not None and res_stop["sealed"] is True
    assert sc.state == STATE_DORMANT_SENTINEL
    assert Path(res_stop["audit_json_path"]).is_file()
    assert Path(res_stop["audit_markdown_path"]).is_file()


def test_loopback_capture_priority_order_and_ring_backpressure(tmp_path: Path):
    caps = [(0, "Headset Microphone", 1), (1, "CABLE Output (VB-Audio Virtual)", 2), (2, "Session Loop", 2)]
    rends = [(0, "Headset Speakers", 2)]

    # 1. WASAPI speaker loopback preferred
    p1 = resolve_output_capture_plan(wasapi_loopback_available=True, capture_devices=caps, render_devices=rends)
    assert p1["source_kind"] == "wasapi_speaker_loopback"
    assert p1["degraded_acoustic_fallback"] is False

    # 2. System audio monitor fallback (VB-Audio CABLE Output / Stereo Mix)
    p2 = resolve_output_capture_plan(wasapi_loopback_available=False, capture_devices=caps, render_devices=rends)
    assert p2["source_kind"] == "system_audio_monitor"
    assert p2["degraded_acoustic_fallback"] is False

    # 3. Explicit session endpoint fallback
    only_mic_and_custom = [(0, "Headset Microphone", 1), (2, "Custom Live Endpoint", 2)]
    p3 = resolve_output_capture_plan(
        wasapi_loopback_available=False,
        capture_devices=only_mic_and_custom,
        render_devices=rends,
        explicit_output_device="Custom Live",
    )
    assert p3["source_kind"] == "explicit_session_endpoint"
    assert p3["degraded_acoustic_fallback"] is False

    # 4. Degraded single-bus microphone fallback MUST tag degraded_acoustic_fallback=True
    p4 = resolve_output_capture_plan(
        wasapi_loopback_available=False,
        capture_devices=[(0, "Headset Microphone", 1)],
        render_devices=rends,
    )
    assert p4["source_kind"] == "microphone_degraded_fallback"
    assert p4["degraded_acoustic_fallback"] is True

    # Bounded ring buffer records dropped_frames without blocking on backpressure
    ring = O2ingDualBusRingWorker(audio_dir=tmp_path / "audio", ring_capacity=4)
    dummy_arr = np.zeros(1600, dtype=np.float32)
    for i in range(7):
        ring.push_segment(
            CapturedAudioSegment(
                bus="output_loopback", source_kind="wasapi_speaker_loopback", device_name="Spk",
                backend="wasapi", degraded_acoustic_fallback=False, sample_rate_hz=16000, channels=1,
                bit_depth=16, timestamp_utc_ms=1000 + i, monotonic_ns=i, duration_ms=100,
                samples_f32_16k=dummy_arr, audio_file_path=None, audio_sha256="0" * 64,
                rms_dbfs=-60.0, peak_dbfs=-60.0, leading_silence_ms=100, trailing_silence_ms=100,
                f0_hz_median=0.0, spectral_centroid_hz=0.0, clipping_count=0, dropout_count=0,
                non_lexical_burst=False, buffer_underruns=0,
            )
        )
    assert ring.dropped_frames == 3
    assert len(ring.drain_segments(max_items=10)) == 4


def test_digit_preservation_o_vs_0_0102_vs_012_and_o2ing_preservation():
    stt = UnbiasedLocalSTTWorker(
        transcribe_fn=lambda _arr, _sr: {"raw_transcription": "0 1 0102 O2ing", "confidence": 0.99}
    )
    tone = (0.2 * np.sin(np.linspace(0.0, 40.0 * math.pi, 4000, dtype=np.float32))).astype(np.float32)
    out = stt.transcribe_pcm16k(tone, 16000)
    assert out["initial_prompt"] is None
    assert out["itn_enabled"] is False
    assert out["raw_transcription"] == "0 1 0102 O2ing"

    # Clean canonical 0102 + O2ing + digits 0/1 has ZERO false-positive artifacts
    assert detect_glyph_and_layer_artifacts("0 1 0102 O2ing", reference_text="0 1 0102 O2ing") == []

    # O vs 0 (letter O, slashed Ø, O1O2)
    o_arts = {a["artifact_type"] for a in detect_glyph_and_layer_artifacts("O1O2 and Ø", reference_text="0102 and 0")}
    assert "O_FOR_ZERO_SUBSTITUTION" in o_arts

    # 0102 vs 012, 0-1-0-2, 0202, final-digit cutoff 010, and repeated-digit collapse `0 0` -> `0`
    sub_arts = {
        a["artifact_type"]
        for a in detect_glyph_and_layer_artifacts("012 0-1-0-2 0202 010 0", reference_text="0102 0 0")
    }
    assert {"SUB_0102_TO_012", "SUB_0102_HYPHEN_OR_SPACE_SPLIT", "SUB_0202_OR_2022_DRIFT", "FINAL_DIGIT_TTS_CUTOFF", "REPEATED_DIGIT_COLLAPSE"} <= sub_arts

    # O2ing split (`O-twoing` / `O2-ing`) + 0->zero ITN boundary classification (never false acoustic diff)
    split_list = detect_glyph_and_layer_artifacts("zero O-twoing", reference_text="0 O2ing")
    by_type = {a["artifact_type"]: a for a in split_list}
    assert "O2ING_PHONETIC_SPLIT" in by_type
    assert by_type["DIGIT_TO_WORD_SUBSTITUTION"]["boundary"] == "stt_or_display_itn_not_acoustic"


def test_dropped_choppy_audio_repeated_fragments_goodbye_and_cross_bus_bleed():
    sr = 16000
    t = np.arange(sr // 2, dtype=np.float32) / float(sr)
    wave = (0.4 * np.sin(2.0 * math.pi * 200.0 * t)).astype(np.float32)
    bleed_same = compute_cross_bus_bleed(wave, wave * 0.5)
    assert bleed_same >= 0.95

    wave[1600:2600] = 0.0  # 62.5ms internal dropout
    feats = compute_acoustic_features(wave, sr)
    assert feats["dropout_count"] >= 2

    arts = {
        a["artifact_type"]
        for a in detect_glyph_and_layer_artifacts(
            "mm-hmm audio audio Goodbye",
            source_layer="tts_output",
            silence_directive_active=True,
            dropout_count=feats["dropout_count"],
            prior_f0_hz=140.0,
            current_f0_hz=210.0,
        )
    }
    assert {
        "SILENCE_GATE_VIOLATION",
        "CHOPPY_OR_DROPPED_AUDIO",
        "INSERTED_FILLER",
        "REPEATED_FRAGMENT",
        "FORCED_GOODBYE_OR_DISCONNECT",
        "VOICE_PROFILE_DRIFT",
    } <= arts


def test_sqlite_jsonl_consistency_immutability_redaction_ordering_and_restart_recovery(tmp_path: Path):
    store = O2ingSidecarStore(session_id="o2s_immutable_test", base_dir=tmp_path)
    syn_gkey = "AI" + "zaSyD" + ("1234567890" * 2) + "12345"
    syn_okey = "sk" + "-abcdefghijklmnopqrstuvwx"
    syn_tok_field = "oauth_" + "token"
    syn_tok_val = "redacted_" + "canary_value"
    syn_cookie = "SID=" + "private_cookie_canary"
    ev1 = store.append_event(
        source_layer="manual_annotation",
        event_type="SECRET_CHECK",
        timestamp_utc_ms=2000,
        payload={
            "note": f"Key {syn_gkey} and {syn_okey} and me@example.com and AA:BB:CC:DD:EE:FF",
            syn_tok_field: syn_tok_val,
            "cookie": syn_cookie,
        },
    )
    # Out-of-order explicit timestamp (1500 < 2000) recorded verbatim and flagged by integrity check
    store.append_event(
        source_layer="stt_output",
        event_type="LATE_ARRIVAL",
        timestamp_utc_ms=1500,
        payload={"raw_transcription": "0102"},
    )

    # Redaction check across both returned object, JSONL, and SQLite
    raw_jsonl = store.jsonl_path.read_text(encoding="utf-8")
    assert ("AI" + "zaSyD") not in raw_jsonl
    assert ("sk" + "-abcdef") not in raw_jsonl
    assert "me@example.com" not in raw_jsonl
    assert "AA:BB:CC:DD:EE:FF" not in raw_jsonl
    assert syn_tok_val not in raw_jsonl
    assert "private_cookie_canary" not in raw_jsonl
    assert ev1["payload"][syn_tok_field] == "[REDACTED_FIELD]"

    # SQLite immutability trigger check: UPDATE and DELETE must fail closed!
    with pytest.raises(sqlite3.DatabaseError, match="O2ING_EVIDENCE_IMMUTABLE"):
        store._conn.execute("UPDATE o2ing_events SET event_type = 'TAMPERED' WHERE seq = 1")
    with pytest.raises(sqlite3.DatabaseError, match="O2ING_EVIDENCE_IMMUTABLE"):
        store._conn.execute("DELETE FROM o2ing_events WHERE seq = 1")

    integ = store.verify_integrity()
    assert integ["ok"] is True
    assert integ["sqlite_jsonl_parity"] is True
    assert integ["hash_chain_valid"] is True

    # JSONL payload-tamper check (leaving event_sha256 unchanged must fail recomputed JSONL digest!)
    orig_jsonl_text = store.jsonl_path.read_text(encoding="utf-8")
    tampered_lines = orig_jsonl_text.splitlines()
    tampered_row = json.loads(tampered_lines[1])
    tampered_row["payload"]["raw_transcription"] = "012_TAMPERED"
    tampered_lines[1] = json.dumps(tampered_row, ensure_ascii=False)
    store.jsonl_path.write_text("\n".join(tampered_lines) + "\n", encoding="utf-8")
    tampered_integ = store.verify_integrity()
    assert tampered_integ["ok"] is False
    assert tampered_integ["sqlite_jsonl_parity"] is False
    assert tampered_integ["hash_chain_valid"] is False
    store.jsonl_path.write_text(orig_jsonl_text, encoding="utf-8")
    assert len(integ["out_of_order_event_ids"]) == 1

    # Simulate crash truncating last line of JSONL, then reopen same session_id for restart recovery
    tail_before = store.tail_sha256
    store.close()
    first_line = raw_jsonl.splitlines()[0] + "\n"
    (tmp_path / "o2s_immutable_test" / "events.jsonl").write_text(first_line, encoding="utf-8")

    recovered = O2ingSidecarStore(session_id="o2s_immutable_test", base_dir=tmp_path)
    assert recovered.event_count == 2
    assert recovered.tail_sha256 == tail_before
    recovered.append_event(
        source_layer="device_telemetry",
        event_type="POST_CRASH_RESUME",
        timestamp_utc_ms=2500,
        payload={"cpu_percent": 10.0},
    )
    assert recovered.verify_integrity()["ok"] is True
    recovered.close()


def test_multi_window_correlation_and_no_causal_claim_behavior():
    # Network fault occurred at t=1320ms, artifact at t=1000ms (delta = 320ms)
    net_evs = [{"timestamp_utc_ms": 1320, "payload": {"packet_loss_pct": 15.0, "corroborated_loss": True}}]
    dev_evs = [{"timestamp_utc_ms": 1010, "payload": {"cpu_percent": 12.0, "event_loop_lag_ms": 2.0}}]

    win = assess_event_across_windows(1000, artifact_present=True, net_events=net_evs, dev_events=dev_evs)
    assert win["100ms"]["assessment"] == "OBSERVED"      # 320ms > 100ms -> NOT correlated in 100ms window!
    assert win["500ms"]["assessment"] == "CORRELATED"    # 320ms <= 500ms -> CORRELATED!
    assert win["1000ms"]["assessment"] == "CORRELATED"
    assert win["5000ms"]["assessment"] == "CORRELATED"

    # Missing device telemetry coverage + no network fault -> UNRESOLVED
    win_unres = assess_event_across_windows(
        1000,
        artifact_present=True,
        net_events=[{"timestamp_utc_ms": 1005, "payload": {"packet_loss_pct": 0.0}}],
        dev_events=[],
    )
    assert win_unres["500ms"]["assessment"] == "UNRESOLVED"

    # No artifact -> NOT_OBSERVED
    win_none = assess_event_across_windows(1000, artifact_present=False, net_events=net_evs, dev_events=dev_evs)
    assert win_none["1000ms"]["assessment"] == "NOT_OBSERVED"


def test_deterministic_7_scenario_replay_fixture_and_cli_hook(tmp_path: Path):
    rc = try_dispatch_o2ing_cli(["main.py", "--o2ing-replay", str(tmp_path / "cli_replay")])
    assert rc == 0

    sealed = run_deterministic_o2ing_replay(base_dir=tmp_path / "direct_replay")
    assert sealed["sealed"] is True
    rep = sealed["audit_report"]

    # Verify hash-chain + SQLite/JSONL parity + zero fabricated network causes
    assert rep["7_evidence_hash"]["ok"] is True
    assert rep["5_network_correlation_report"]["network_fault_samples"] == 0
    assert rep["5_network_correlation_report"]["correlated_mismatch_count"] == 0
    assert rep["3_first_failing_layer"]["source_layer"] == "stt_output"

    # Verify no forbidden causal claim word "caused" appears anywhere in JSON or Markdown audit
    md_text = Path(sealed["audit_markdown_path"]).read_text(encoding="utf-8")
    json_text = Path(sealed["audit_json_path"]).read_text(encoding="utf-8")
    assert "caused" not in md_text.lower()
    assert "caused" not in json_text.lower()

    # Verify Stage-2 internal chat log reconciliation caught H1, H3, and H4 boundaries!
    chat_rec = rep["4_audio_stt_tts_mismatch_report"]["internal_chat_log_reconciliation"]
    boundaries = {b["boundary"] for b in chat_rec["boundary_findings"]}
    assert {"H1_INPUT_STT_TRANSFORM", "H3_TEXT_TO_TTS_VOCODER_TRANSFORM", "H4_HISTORY_PERSISTENCE_MUTATION"} <= boundaries
