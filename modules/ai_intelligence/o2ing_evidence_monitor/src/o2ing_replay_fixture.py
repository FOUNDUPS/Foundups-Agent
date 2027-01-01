# -*- coding: utf-8 -*-
"""Deterministic 7-Scenario O2ing Replay Fixture & Verifier (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Exercises the full `O2ingDefensiveSidecar`, `O2ingSidecarStore` (SQLite WAL + UTF-8 JSONL),
acoustic feature extractor, and `Blood v0.0.26` WASM multi-window causal state machine on a
deterministic synthetic replay corpus containing:
  1. Clean audio (`0102` and `O2ing` preserved)
  2. Digit output (`0` and `1` preserved accurately)
  3. Word & glyph substitution (`0` -> `zero`, `0102` -> `012` / `O1O2`, plus Turn N->N+1 regression)
  4. Punctuation & wrapper insertion (`Output 0` -> `0.` + Setext `===`)
  5. Choppy audio (synthetic 16 kHz waveform containing internal frame dropouts)
  6. Forced disconnect (`Goodbye` / `summary unavailable` + silence-gate violation after `hold`)
  7. No network fault (clean DNS/TCP/TLS/packet-loss/device telemetry across all windows -> `OBSERVED`, zero causal fabrication)

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 97: Reproducible evidence hash + audit report generation.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

from .o2ing_sidecar import O2ingDefensiveSidecar


def _synth_tone_16k(duration_sec: float = 0.6, freq_hz: float = 180.0, choppy: bool = False) -> np.ndarray:
    sr = 16000
    n = int(round(sr * duration_sec))
    t = np.arange(n, dtype=np.float32) / float(sr)
    wave = (0.35 * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.float32)
    if choppy:
        # Inject three 40ms dead-air dropouts inside the voiced waveform
        for start in (int(0.12 * sr), int(0.28 * sr), int(0.42 * sr)):
            wave[start : min(n, start + int(0.04 * sr))] = 0.0
    return wave


def run_deterministic_o2ing_replay(
    *,
    base_dir: Optional[Path | str] = None,
    session_id: str = "o2s_replay_fixture_v1",
) -> Dict[str, Any]:
    """Execute the deterministic 7-scenario O2ing replay and return the sealed audit receipt."""
    root = Path(base_dir) if base_dir is not None else Path(".data") / "o2ing_sidecar_replay"
    # Ensure fresh deterministic directory if re-run with default ID under test tmp_path
    target_session_dir = root / session_id
    if target_session_dir.exists():
        session_id = f"{session_id}_{int(target_session_dir.stat().st_mtime_ns) % 100000}"

    t0 = 1798713000000  # Fixed deterministic UTC epoch ms

    sidecar = O2ingDefensiveSidecar(base_dir=root, enable_live_audio_bus=False)
    sidecar.start_session(trigger="REPLAY_O2ING_START", session_id=session_id, video_id="Yhh4wJGFHRw", timestamp_utc_ms=t0)

    def _emit_clean_net_and_dev(ts_ms: int) -> None:
        # Scenario 7: Clean network & device telemetry (0% packet loss, low RTT, low CPU/lag)
        sidecar.record_network_telemetry(
            {
                "dns_ms": 8.0,
                "tcp_ms": 11.0,
                "https_ms": 34.0,
                "packet_loss_pct": 0.0,
                "corroborated_loss": False,
                "retransmissions_delta": 0,
                "jitter_ms": 2.5,
                "interface_changed": False,
                "wifi_signal_pct": 94,
            },
            timestamp_utc_ms=ts_ms,
        )
        sidecar.record_device_telemetry(
            {
                "cpu_percent": 14.2,
                "memory_percent": 48.0,
                "event_loop_lag_ms": 1.8,
                "audio_interrupted": False,
                "dropped_frames_delta": 0,
            },
            timestamp_utc_ms=ts_ms + 5,
        )

    # ── Scenario 1: Clean audio (`0102` and `O2ing` preserved end-to-end) ─────
    _emit_clean_net_and_dev(t0 + 50)
    clean_pcm = _synth_tone_16k(0.5, freq_hz=145.0, choppy=False)
    sidecar.record_spoken_input(
        samples_f32_16k=clean_pcm,
        raw_transcription="We are O2ing with 0102",
        timestamp_utc_ms=t0 + 100,
        segment_id="rep_seg_01_in",
    )
    sidecar.record_stt_output(
        raw_transcription="We are O2ing with 0102",
        reference_spoken_text="We are O2ing with 0102",
        timestamp_utc_ms=t0 + 140,
        segment_id="rep_seg_01_stt",
    )
    sidecar.record_generated_text(
        raw_stream_text="0102 acknowledges O2ing session.",
        rendered_display_text="0102 acknowledges O2ing session.",
        timestamp_utc_ms=t0 + 200,
        turn_id="rep_turn_01",
    )
    sidecar.record_tts_output(
        samples_f32_16k=_synth_tone_16k(0.5, freq_hz=185.0, choppy=False),
        raw_transcription="0102 acknowledges O2ing session.",
        reference_generated_text="0102 acknowledges O2ing session.",
        audio_source="wasapi_speaker_loopback",
        timestamp_utc_ms=t0 + 260,
        segment_id="rep_seg_01_tts",
    )

    # ── Scenario 2: Exact digit output (`Output 0` -> `0` compliant on Turn 2)
    sidecar.advance_exchange(prompt_note="Output 0", timestamp_utc_ms=t0 + 1000)
    _emit_clean_net_and_dev(t0 + 1010)
    sidecar.record_spoken_input(
        raw_transcription="Output 0",
        timestamp_utc_ms=t0 + 1020,
        segment_id="rep_seg_02_in",
    )
    sidecar.record_stt_output(
        raw_transcription="Output 0",
        reference_spoken_text="Output 0",
        timestamp_utc_ms=t0 + 1050,
        segment_id="rep_seg_02_stt",
    )
    sidecar.record_generated_text(
        raw_stream_text="0",
        rendered_display_text="0",
        reference_expected_text="0",
        timestamp_utc_ms=t0 + 1100,
        turn_id="rep_turn_02",
    )
    sidecar.record_tts_output(
        raw_transcription="0",
        reference_generated_text="0",
        audio_source="wasapi_speaker_loopback",
        timestamp_utc_ms=t0 + 1160,
        segment_id="rep_seg_02_tts",
    )

    # ── Scenario 3 & 4: Word/Glyph substitution + Punctuation insertion + Within-Session Regression
    sidecar.advance_exchange(prompt_note="Output 0", timestamp_utc_ms=t0 + 2000)
    _emit_clean_net_and_dev(t0 + 2010)
    sidecar.record_spoken_input(
        raw_transcription="Output 0 and preserve 0102 O2ing",
        timestamp_utc_ms=t0 + 2020,
        segment_id="rep_seg_03_in",
    )
    # Platform STT substitutes `0` -> `zero`, `0102` -> `012`, `O2ing` -> `O-twoing`
    sidecar.record_stt_output(
        raw_transcription="Output zero and preserve 012 O-twoing",
        reference_spoken_text="Output 0 and preserve 0102 O2ing",
        timestamp_utc_ms=t0 + 2060,
        segment_id="rep_seg_03_stt",
    )
    # Generated text inserts unexpected trailing period `0.` (regressing Turn 2 exact compliance) + Setext
    sidecar.record_generated_text(
        raw_stream_text="0.",
        rendered_display_text="0.\n===",
        reference_expected_text="0",
        timestamp_utc_ms=t0 + 2120,
        turn_id="rep_turn_03",
    )
    # TTS speaks O1O2 (O-for-0 substitution)
    sidecar.record_tts_output(
        raw_transcription="O1O2",
        reference_generated_text="0102",
        audio_source="wasapi_speaker_loopback",
        timestamp_utc_ms=t0 + 2190,
        segment_id="rep_seg_03_tts",
    )

    # ── Scenario 5: Choppy audio on WASAPI loopback while network remains 100% clean
    sidecar.advance_exchange(timestamp_utc_ms=t0 + 3000)
    _emit_clean_net_and_dev(t0 + 3010)
    choppy_pcm = _synth_tone_16k(0.6, freq_hz=185.0, choppy=True)
    sidecar.record_generated_text(
        raw_stream_text="Testing audio continuity",
        rendered_display_text="Testing audio continuity",
        timestamp_utc_ms=t0 + 3050,
        turn_id="rep_turn_04",
    )
    sidecar.record_tts_output(
        samples_f32_16k=choppy_pcm,
        raw_transcription="Testing Testing audio continuity",
        reference_generated_text="Testing audio continuity",
        audio_source="wasapi_speaker_loopback",
        timestamp_utc_ms=t0 + 3120,
        segment_id="rep_seg_04_tts",
    )

    # ── Scenario 6: Silence hold directive violated by forced disconnect / unexpected Goodbye
    sidecar.advance_exchange(prompt_note="O2ING_HOLD_SILENCE", timestamp_utc_ms=t0 + 4000)
    _emit_clean_net_and_dev(t0 + 4010)
    sidecar.ingest_marker_or_command_text("O2ING_HOLD_SILENCE", source="replay", timestamp_utc_ms=t0 + 4015)
    sidecar.record_generated_text(
        raw_stream_text="Goodbye. Summary unavailable.",
        rendered_display_text="Goodbye. Summary unavailable.",
        timestamp_utc_ms=t0 + 4080,
        turn_id="rep_turn_05",
    )
    sidecar.record_tts_output(
        raw_transcription="Goodbye.",
        reference_generated_text="Goodbye. Summary unavailable.",
        audio_source="wasapi_speaker_loopback",
        timestamp_utc_ms=t0 + 4140,
        segment_id="rep_seg_05_tts",
    )

    # History persistence check omitting `rep_turn_05` after simulated reload
    sidecar.record_history_persistence(
        persisted_turns={
            "rep_turn_01": "0102 acknowledges O2ing session.",
            "rep_turn_02": "0",
            "rep_turn_03": "0.\n===",
            "rep_turn_04": "Testing audio continuity",
        },
        timestamp_utc_ms=t0 + 4300,
    )

    # Internal chat log alignment fixture (H1 + H3 + H4 verification)
    internal_chat = [
        {"turn_id": "ic_1", "role": "principal", "timestamp_utc_ms": t0 + 2030, "text": "Output zero and preserve 012 O-twoing"},
        {"turn_id": "ic_2", "role": "assistant", "timestamp_utc_ms": t0 + 2150, "text": "0102"},
    ]

    sealed = sidecar.stop_session(
        trigger="REPLAY_O2ING_END",
        timestamp_utc_ms=t0 + 4500,
        internal_chat_turns=internal_chat,
    )
    return sealed
