# -*- coding: utf-8 -*-
"""Unit and Blood v0.0.26 WASM differential parity tests for `o2ing_evidence_monitor` (`YT-BLOOD-S05`)."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
import random
import shutil
import time
from typing import Any, Dict

import pytest

from modules.ai_intelligence.o2ing_evidence_monitor.src import (
    LAYER_NAMES,
    O2ingEvidenceMonitor,
    O2ingLiveStreamWatcher,
    enqueue_o2ing_marker,
    parse_https_targets_env,
    parse_wan_endpoints_env,
    probe_audio_endpoints,
    read_latest_o2ing_summary,
)
from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
    evaluate_o2ing_artifact_scan_live,
    evaluate_o2ing_localize_live,
    py_evaluate_o2ing_artifact_scan,
    py_evaluate_o2ing_localize,
)


def _clean_probe_bundle(
    *,
    ts_offset: float = 0.0,
    loop_lag_ms: float = 3.0,
    cpu_pct: float = 18.0,
    daemon_err_delta: int = 0,
    audio_interrupted: bool = False,
    wifi_present: bool = True,
    wifi_signal_pct: int = 88,
    vpn_active: bool = False,
    gw_loss_bp: int = 0,
    gw_rtt_ms: float = 3.2,
    ep1_loss_bp: int = 0,
    ep2_loss_bp: int = 0,
    wan_rtt_ms: int = 15,
    wan_jitter_ms: int = 4,
    dns_ms: float = 11.0,
    tcp_ms: float = 16.0,
    tls_https_ms: float = 54.0,
    stage_fails: int = 0,
) -> Dict[str, Any]:
    async def _host(**kwargs: Any) -> Dict[str, Any]:
        return {
            "cpu_percent": cpu_pct,
            "process_cpu_percent": 4.0,
            "memory_percent": 46.0,
            "process_rss_mb": 120.0,
            "event_loop_lag_ms": loop_lag_ms,
            "daemon_error_count": daemon_err_delta,
            "daemon_error_delta": daemon_err_delta,
        }

    async def _audio(_prev: Any = None) -> Dict[str, Any]:
        return {
            "backend": "synthetic",
            "capture_count": 0 if audio_interrupted else 2,
            "render_count": 3,
            "topology_hash": "drop" if audio_interrupted else "ok123",
            "probe_ok": True,
            "interrupted": audio_interrupted,
            "interrupt_reasons": ["microphone_capture_device_dropped"] if audio_interrupted else [],
        }

    async def _local(_prev: Any = None) -> Dict[str, Any]:
        return {
            "active_nic_count": 2 if vpn_active else 1,
            "active_nics": ["Ethernet", "WireGuard"] if vpn_active else ["Wi-Fi"],
            "nic_set_sig": "eth|wg" if vpn_active else "wifi",
            "vpn_overlay_active": vpn_active,
            "vpn_interfaces": ["WireGuard"] if vpn_active else [],
            "mtu_anomalies": [],
            "interface_changed": False,
            "total_drops_errs": 0,
            "nic_drop_err_delta": 0,
            "wifi_present": wifi_present,
            "wifi_signal_pct": wifi_signal_pct,
            "wifi_bssid_hash": "a1b2c3d4e5f6",
            "wifi_roamed": False,
            "gateway_detected": True,
            "gateway_scope": "rfc1918_private_lan",
            "gateway_loss_bp": gw_loss_bp,
            "gateway_loss_pct": gw_loss_bp / 100.0,
            "gateway_rtt_ms": gw_rtt_ms,
        }

    async def _wan(_eps: Any = None) -> Dict[str, Any]:
        return {
            "endpoints": [
                {"label": "cf", "endpoint": "1.1.1.1:443", "loss_bp": ep1_loss_bp, "rtt_avg_ms": float(wan_rtt_ms), "jitter_ms": float(wan_jitter_ms)},
                {"label": "gg", "endpoint": "8.8.8.8:443", "loss_bp": ep2_loss_bp, "rtt_avg_ms": float(wan_rtt_ms), "jitter_ms": float(wan_jitter_ms)},
            ],
            "ep1_loss_bp": ep1_loss_bp,
            "ep2_loss_bp": ep2_loss_bp,
            "corroborated_loss": bool(ep1_loss_bp > 0 and ep2_loss_bp > 0),
            "min_corroborated_rtt_ms": wan_rtt_ms,
            "max_jitter_ms": wan_jitter_ms,
        }

    async def _https(_tgts: Any = None) -> Dict[str, Any]:
        return {
            "targets": [],
            "max_dns_ms": dns_ms,
            "max_tcp_ms": tcp_ms,
            "max_tls_https_ms": tls_https_ms,
            "stage_fail_count": stage_fails,
            "failed_stages": ["tls:TimeoutError"] * stage_fails,
        }

    async def _pkt(_enabled: bool = True) -> Dict[str, Any]:
        return {"mode": "metadata_counters_only", "raw_packet_capture_permitted": False, "tcp_state_counts": {"ESTABLISHED": 4}}

    return {"host": _host, "audio": _audio, "local": _local, "wan": _wan, "https": _https, "packet": _pkt}


class _StubWatcher(O2ingLiveStreamWatcher):
    async def poll_stream_state(self, dae: Any = None) -> Dict[str, Any]:
        self.is_live = True
        self.video_id = "Yhh4wJGFHRw"
        self.stream_title = "UnDaoDu is live o2ing ChatGPT LIVE voice"
        self.is_o2ing_stream = True
        events = self.drain_recent_artifact_events()
        return {
            "channel_id": self.channel_id,
            "channel_handle": self.channel_handle,
            "is_live": True,
            "video_id": self.video_id,
            "stream_title": self.stream_title,
            "is_o2ing_stream": True,
            "captions_available": False,
            "poll_interval_ms": 10000,
            "window_o_for_zero_count": sum(int(e["o_for_zero_count"]) for e in events),
            "window_garble_stutter_count": sum(int(e["garble_stutter_count"]) for e in events),
            "window_disconnect_goodbye_count": sum(int(e["disconnect_goodbye_count"]) for e in events),
            "window_artifact_events": events,
            "cumulative_artifacts": {
                "frames_scanned": self.total_frames_scanned,
                "o_for_zero_count": self.total_o_for_zero,
                "garble_stutter_count": self.total_garble_stutter,
                "disconnect_goodbye_count": self.total_disconnect_goodbye,
            },
        }


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js required for Blood WASM execution")
def test_blood_pilot7_o2ing_wasm_vs_python_differential_parity():
    rng = random.Random(20261231)
    for _ in range(90):
        kw = {
            "metric_flags": rng.randint(0, 255),
            "cpu_pct": rng.choice([12, 55, 94]),
            "mem_pct": rng.choice([40, 88, 95]),
            "loop_lag_ms": rng.choice([2, 45, 220]),
            "wifi_signal_pct": rng.choice([32, 65, 92]),
            "gw_loss_bp": rng.choice([0, 250, 1000, 5000]),
            "gw_rtt_ms": rng.choice([2, 18, 55]),
            "ep1_loss_bp": rng.choice([0, 2000, 6000]),
            "ep2_loss_bp": rng.choice([0, 2000, 6000]),
            "min_corroborated_rtt_ms": rng.choice([14, 90, 165]),
            "max_jitter_ms": rng.choice([4, 28, 70]),
            "dns_ms": rng.choice([10, 140, 210]),
            "tcp_ms": rng.choice([15, 195]),
            "https_tls_ms": rng.choice([60, 480, 720]),
            "onsets_ms": tuple(rng.randint(0, 1200) for _ in range(6)),
        }
        wasm_out = evaluate_o2ing_localize_live(**kw, backend="wasm")
        py_out = py_evaluate_o2ing_localize(**kw)
        assert wasm_out == py_out

    corpus = [
        "",
        "UnDaoDu is live o2ing ChatGPT LIVE voice",
        "We are O2ing now! It said O1O2 and 0-1-0-2 and O12 with o instead of zero",
        "wait wait wait [inaudible] choppy audio cutting out... Goodbye! End O2ing",
        "Normal period audio clear, 0102 canonical symbol preserved",
        "sorry, i didn't catch that — reconnecting after packet latency and o102 / 01o2 / o201",
    ]
    for sample in corpus:
        assert evaluate_o2ing_artifact_scan_live(sample, backend="wasm") == py_evaluate_o2ing_artifact_scan(sample)


def test_o_for_zero_excludes_intentional_o2ing_verb_and_redacts_raw_text():
    watcher = O2ingLiveStreamWatcher()
    clean = watcher.ingest_text_observation("UnDaoDu is live o2ing ChatGPT LIVE voice", source="title")
    assert clean["o_for_zero_count"] == 0
    assert clean["garble_stutter_count"] == 0
    assert clean["disconnect_goodbye_count"] == 0

    hit = watcher.ingest_text_observation(
        "Voice output rendered O1O2 and 0-1-0-2 instead of 0102; the the the [inaudible] Goodbye",
        source="livechat",
    )
    assert hit["o_for_zero_count"] == 2
    assert hit["garble_stutter_count"] == 2
    assert hit["disconnect_goodbye_count"] == 1
    # Privacy boundary: raw text must never appear in stored event payload
    dumped = json.dumps(hit)
    assert "instead of 0102" not in dumped
    assert len(hit["segment_sha256_12"]) == 12


def test_we_are_o2ing_lifecycle_localizes_earliest_failing_layer_and_clean_path_artifacts(tmp_path: Path):
    async def _scenario() -> None:
        watcher = _StubWatcher()
        mon = O2ingEvidenceMonitor(
            log_dir=tmp_path / "o2ing_logs",
            auto_detect_o2ing_stream=False,
            stream_watcher=watcher,
            probe_overrides=_clean_probe_bundle(vpn_active=True),
        )

        # 1. Explicit "We are O2ing" start + clean baseline sample + normal_period marker
        start_ev = mon.start_o2ing_session(note="Fiber Wi-Fi test start")
        assert mon.o2ing_active is True
        sid = start_ev["session_id"]

        t0 = time.time()
        s_clean = await mon.collect_once()
        assert s_clean["blood_localization"]["first_layer_id"] == 0
        mon.record_marker("normal_period", note="baseline clear", unix_timestamp=t0)

        # 2. Clean network path + O-for-0 artifact -> must localize to L5 (NEVER falsely blame Wi-Fi/WAN!)
        mon.observe_live_text("TTS spoke O1O2 and 0-1-0-2 during turn", source="caption")
        summaries_mid = mon.build_correlation_summary()
        assert summaries_mid["live_stream"]["cumulative_artifacts"]["o_for_zero_count"] == 2
        last_marker = list(mon._markers)[-1]
        assert last_marker["marker_type"] == "o_for_zero_artifact"
        assert last_marker["window_localization"]["first_layer_name"] == LAYER_NAMES[6]

        # 3. Inject earlier Wi-Fi/gateway spike followed by WAN jitter, then choppy_audio marker -> L2 wins!
        mon._samples.clear()
        mon._probe_overrides = _clean_probe_bundle(wifi_signal_pct=35, gw_rtt_ms=65.0, gw_loss_bp=1000)
        s_l2 = await mon.collect_once()
        s_l2["unix_timestamp"] = t0 + 10.0

        mon._probe_overrides = _clean_probe_bundle(
            wifi_signal_pct=35, gw_rtt_ms=70.0, ep1_loss_bp=3300, ep2_loss_bp=3300, wan_rtt_ms=155, wan_jitter_ms=60
        )
        s_l2_l3 = await mon.collect_once()
        s_l2_l3["unix_timestamp"] = t0 + 12.0

        choppy = mon.record_marker("choppy_audio", note="voice broke up", unix_timestamp=t0 + 13.0)
        assert choppy["window_localization"]["first_layer_name"] == LAYER_NAMES[3]  # L2_LOCAL_LINK_WIFI_VPN_OR_GATEWAY
        assert choppy["window_localization"]["onset_relative_to_marker_ms"] < 0

        # 4. "End O2ing" stops session and writes structured append-only summary
        final_summary = mon.end_o2ing_session(note="End O2ing")
        assert mon.o2ing_active is False
        assert final_summary["session_id"] == sid
        assert (tmp_path / "o2ing_logs" / "o2ing_measurements.jsonl").is_file()
        assert (tmp_path / "o2ing_logs" / "o2ing_markers.jsonl").is_file()
        assert (tmp_path / "o2ing_logs" / "latest_o2ing_summary.json").is_file()
        loaded = read_latest_o2ing_summary(tmp_path / "o2ing_logs")
        assert loaded is not None
        assert loaded["session_id"] == sid
        assert "Cannot inspect private remote server processing" in loaded["evidence_boundary"]

    asyncio.run(_scenario())


def test_single_endpoint_wan_blip_does_not_false_positive_and_inbox_drains_nonblocking(tmp_path: Path):
    async def _scenario() -> None:
        log_dir = tmp_path / "o2ing_inbox_test"
        watcher = _StubWatcher()
        # Only ep1 has 25% loss while ep2 has 0% loss and 14ms RTT -> uncorroborated single-target blip!
        mon = O2ingEvidenceMonitor(
            log_dir=log_dir,
            passive_interval_sec=1.0,
            active_o2ing_interval_sec=0.5,
            auto_detect_o2ing_stream=False,
            stream_watcher=watcher,
            probe_overrides=_clean_probe_bundle(ep1_loss_bp=2500, ep2_loss_bp=0, wan_rtt_ms=14, wan_jitter_ms=5),
        )
        await mon.start()
        try:
            await asyncio.sleep(0.15)
            enqueue_o2ing_marker("start", note="CLI start", log_dir=log_dir)
            enqueue_o2ing_marker("unexpected_goodbye", note="Assistant said goodbye unexpectedly", log_dir=log_dir)
            await asyncio.sleep(1.3)
            assert mon.o2ing_active is True
            sample = mon._samples[-1]
            assert sample["blood_localization"]["first_layer_id"] == 0  # Single endpoint blip ignored!
            enqueue_o2ing_marker("stop", note="CLI end", log_dir=log_dir)
            await asyncio.sleep(1.2)
            assert mon.o2ing_active is False
        finally:
            summary = await mon.stop()
        assert summary["marker_counts"]["by_type"].get("unexpected_goodbye") == 1

    asyncio.run(_scenario())


def test_env_parsers_and_audio_interruption_detector():
    eps = parse_wan_endpoints_env("cf=1.1.1.1:443,quad9=9.9.9.9:443")
    assert eps == (("cf", "1.1.1.1", 443), ("quad9", "9.9.9.9", 443))
    tgts = parse_https_targets_env("yt=www.youtube.com:443/generate_204")
    assert tgts == (("yt", "www.youtube.com", 443, "/generate_204"),)

    async def _check_audio() -> None:
        first = await probe_audio_endpoints(None)
        assert first["interrupted"] is False
        # Simulate capture device count dropping from 3 -> 1
        fake_prev = {"probe_ok": True, "capture_count": (first.get("capture_count") or 0) + 2, "render_count": first.get("render_count", 1), "topology_hash": "prior_hash"}
        second = await probe_audio_endpoints(fake_prev)
        if second.get("probe_ok"):
            assert second["interrupted"] is True
            assert "microphone_capture_device_dropped" in second["interrupt_reasons"]

    asyncio.run(_check_audio())


def test_stream_metadata_reuses_no_quota_checker_and_parses_polymer_past_768kb(monkeypatch: pytest.MonkeyPatch):
    from modules.ai_intelligence.o2ing_evidence_monitor.src import o2ing_stream_watcher as sw

    class _FakeChecker:
        def check_channel_for_live(self, channel_id: str, channel_name: str):
            assert channel_id == "UCfHM9Fw9HD-NwiS0seD_oIA"
            assert channel_name == "UnDaoDu"
            return {"live": True, "video_id": "Yhh4wJGFHRw", "title": "Live stream on UnDaoDu"}

    # Simulate 900 KB Polymer header followed by ytInitialPlayerResponse + oEmbed title
    big_page = (
        '<link rel="canonical" href="undefined">'
        + ("x" * (900 * 1024))
        + '{"isLive":true,"captionTracks":[{"baseUrl":"https:\\/\\/www.youtube.com\\/api\\/timedtext?v=Yhh4wJGFHRw"}]}'
    )

    def _fake_fetch(url: str, timeout_sec: float = 8.0, max_bytes: int = 2 * 1024 * 1024) -> str:
        if "oembed?" in url:
            return '{"title": "UnDaoDu is live o2ing ChatGPT LIVE voice"}'
        assert "watch?v=Yhh4wJGFHRw" in url
        assert max_bytes >= 1024 * 1024
        return big_page

    monkeypatch.setattr(sw, "_fetch_url_text_sync", _fake_fetch)
    meta = sw._discover_live_stream_metadata_sync(
        "@UnDaoDu",
        None,
        channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
        stream_checker=_FakeChecker(),
    )
    assert meta["ok"] is True
    assert meta["is_live"] is True
    assert meta["video_id"] == "Yhh4wJGFHRw"
    assert meta["title"] == "UnDaoDu is live o2ing ChatGPT LIVE voice"
    assert meta["is_o2ing_stream"] is True
    assert meta["caption_url"] == "https://www.youtube.com/api/timedtext?v=Yhh4wJGFHRw"
