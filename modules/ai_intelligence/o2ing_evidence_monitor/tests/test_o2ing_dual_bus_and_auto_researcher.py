# -*- coding: utf-8 -*-
"""Unit tests for Dual-Bus WASAPI routing and Built-In DAE Auto-Researcher (`S06`)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from modules.ai_intelligence.o2ing_evidence_monitor.src.dae_auto_researcher import (
    run_dae_auto_research_cycle,
)
from modules.ai_intelligence.o2ing_evidence_monitor.src.o2ing_audio_bus import (
    CapturedAudioSegment,
)
from modules.ai_intelligence.o2ing_evidence_monitor.src.o2ing_dual_wasapi import (
    _downsample_16k_mono,
)
from modules.ai_intelligence.o2ing_evidence_monitor.src.o2ing_local_stt import (
    UnbiasedLocalSTTWorker,
)
from modules.ai_intelligence.o2ing_evidence_monitor.src.o2ing_sidecar import (
    O2ingDefensiveSidecar,
)


def test_downsample_16k_mono_converts_48khz_stereo_cleanly() -> None:
    stereo_48k = np.ones(48000 * 2, dtype=np.float32) * 0.25
    mono_16k = _downsample_16k_mono(stereo_48k, src_rate=48000, channels=2)
    assert mono_16k.shape == (16000,)
    assert np.allclose(mono_16k, 0.25, atol=1e-5)


def test_drain_live_audio_ring_routes_dual_buses_and_skips_idle_silence(tmp_path: Path) -> None:
    calls = []

    def _fake_stt(samples: np.ndarray, _sr: int):
        calls.append(float(np.mean(np.abs(samples))))
        if len(calls) == 1:
            return {"raw_transcription": "The graphic is ready in the chat.", "confidence": 0.92}
        return {"raw_transcription": "Live is all caps LIVE 0102.", "confidence": 0.90}

    sidecar = O2ingDefensiveSidecar(
        base_dir=tmp_path / "sidecar",
        stt_worker=UnbiasedLocalSTTWorker(transcribe_fn=_fake_stt),
        enable_live_audio_bus=False,
    )
    sidecar.start_session(trigger="test_dual_bus_routing")

    class _FakeRing:
        def __init__(self, items):
            self._items = list(items)
            self.dropped_frames = 0

        def drain_segments(self, max_items: int = 6):
            out, self._items = self._items[:max_items], self._items[max_items:]
            return out

        def stop(self) -> None:
            self._items.clear()

    base_kwargs = {
        "bus": "output_loopback",
        "source_kind": "wasapi_speaker_loopback",
        "device_name": "Realtek",
        "backend": "WASAPI_SHARED",
        "degraded_acoustic_fallback": False,
        "sample_rate_hz": 16000,
        "channels": 1,
        "bit_depth": 16,
        "timestamp_utc_ms": 1798775000000,
        "monotonic_ns": 100,
        "duration_ms": 4500,
        "samples_f32_16k": np.zeros(1600, dtype=np.float32),
        "audio_file_path": None,
        "audio_sha256": "0" * 64,
        "rms_dbfs": -96.0,
        "peak_dbfs": -90.0,
        "leading_silence_ms": 4500,
        "trailing_silence_ms": 4500,
        "f0_hz_median": 0.0,
        "spectral_centroid_hz": 0.0,
        "clipping_count": 0,
        "dropout_count": 0,
        "non_lexical_burst": False,
        "buffer_underruns": 0,
    }
    silent_seg = CapturedAudioSegment(**base_kwargs)
    tts_seg = CapturedAudioSegment(
        **{
            **base_kwargs,
            "samples_f32_16k": np.ones(1600, dtype=np.float32) * 0.08,
            "rms_dbfs": -26.5,
            "peak_dbfs": -12.0,
            "f0_hz_median": 182.0,
        }
    )
    mic_seg = CapturedAudioSegment(
        **{
            **base_kwargs,
            "bus": "input_microphone",
            "source_kind": "dedicated_microphone",
            "device_name": "JBL_Quantum350",
            "samples_f32_16k": np.ones(1600, dtype=np.float32) * 0.05,
            "rms_dbfs": -31.0,
            "peak_dbfs": -15.0,
            "f0_hz_median": 164.0,
        }
    )
    sidecar._audio_worker = _FakeRing([silent_seg, tts_seg, mic_seg])  # type: ignore[assignment]
    drained = sidecar.drain_live_audio_ring_once()

    assert drained == 3
    assert len(calls) == 2
    assert sidecar._store is not None
    tts_rows = sidecar._store.list_events(source_layer="tts_output")
    mic_rows = sidecar._store.list_events(source_layer="spoken_input")
    assert len(tts_rows) == 1
    assert len(mic_rows) == 1
    assert tts_rows[0]["payload"]["raw_transcription"] == "The graphic is ready in the chat."
    assert mic_rows[0]["payload"]["raw_transcription"] == "Live is all caps LIVE 0102."
    sidecar.stop_session(trigger="done")


def test_dae_auto_research_cycle_writes_ranked_wsp15_proposals(tmp_path: Path) -> None:
    fake_vitals = {
        "undaodu": {
            "channel_id": "UCfHM9Fw9HD-NwiS0seD_oIA",
            "unlisted_known": False,
            "non_ask_backlog": 12,
            "scheduled_unindexed_count": 2,
        }
    }
    with patch(
        "modules.ai_intelligence.o2ing_evidence_monitor.src.dae_auto_researcher.collect_channel_pipeline_vitals",
        return_value=fake_vitals,
    ):
        report = run_dae_auto_research_cycle(
            repo_root=tmp_path,
            o2ing_snapshot={"sidecar": {"session_id": "o2_test", "event_count": 10}},
            latest_o2ing_measurement={
                "vpn_overlay_active": True,
                "vpn_interfaces": ["WireGuard"],
                "gateway_rtt_ms": 1.0,
                "wan_rtt_ms": 195,
                "max_tls_https_ms": 540.0,
            },
            oauth_healthy_sets=[10],
            oauth_expired_sets=[1],
            ports_open={"chrome_9222": True, "edge_9223": True},
            run_external_refresher=False,
        )

    proposals = report["how_could_we_improve_proposals"]
    assert len(proposals) >= 6
    scores = [p["mps"]["total_mps"] for p in proposals]
    assert scores == sorted(scores, reverse=True)
    status_file = tmp_path / "logs" / "dae_auto_researcher_status.json"
    assert status_file.is_file()
    persisted = json.loads(status_file.read_text(encoding="utf-8"))
    assert persisted["schema"] == "dae_auto_researcher_report.v1"
