# -*- coding: utf-8 -*-
"""Asynchronous O2ing Evidence Monitor & Event-Triggered 7-Layer Sidecar Bridge (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Integrates into `main.py` (`monitor_youtube` & `--o2ing-*` controls) and `AutoModeratorDAE`:
  - Stays in `DORMANT_SENTINEL` (zero heavy audio/STT load) during normal YouTube DAE operation.
  - Triggers `ARMED_ACTIVE_CAPTURE` on `O2ING_START` / `"We are O2ing"`, live `@UnDaoDu` O2ing
    stream detection, or CLI `--o2ing` / `--o2ing-start`.
  - Records strictly separated 7-layer tamper-evident SQLite WAL + UTF-8 JSONL evidence and seals
    an attachable After-Live Event Audit Bundle (`after_live_audit.json` + `.md`) on `O2ING_END`.

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 97: Empirical evidence localization only; zero fabricated hidden causes.
"""

from __future__ import annotations

import asyncio
from collections import deque
import json
import logging
import os
from pathlib import Path
import time
from typing import Any, Callable, Deque, Dict, Mapping, Optional, Sequence, Tuple
import uuid

from .o2ing_probes import (
    parse_https_targets_env,
    parse_wan_endpoints_env,
    probe_audio_endpoints,
    probe_daemon_and_host_health,
    probe_dns_tcp_https_stages,
    probe_independent_wan_endpoints,
    probe_local_link_wifi_vpn_gateway,
    probe_optional_packet_metadata,
    utc_now_iso,
)
from .o2ing_sidecar import O2ingDefensiveSidecar, STATE_ARMED_ACTIVE_CAPTURE
from .o2ing_stream_watcher import O2ingLiveStreamWatcher
from .o2ing_summary_builder import build_monitor_correlation_summary, correlate_marker_window

logger = logging.getLogger(__name__)

LAYER_NAMES: Dict[int, str] = {
    0: "NONE_ALL_MEASURED_LAYERS_CLEAN",
    1: "L0_HOST_OR_DAEMON_EVENT_LOOP",
    2: "L1_LOCAL_AUDIO_OR_MIC_ENDPOINT",
    3: "L2_LOCAL_LINK_WIFI_VPN_OR_GATEWAY",
    4: "L3_CORROBORATED_WAN_LATENCY_OR_LOSS",
    5: "L4_DNS_TCP_OR_HTTPS_TLS_TRANSPORT",
    6: "L5_UNOBSERVED_REMOTE_APP_OR_EXTERNAL_DEVICE",
}

SEVERITY_NAMES: Dict[int, str] = {
    0: "normal",
    1: "artifact_on_clean_local_and_network_path",
    2: "degraded",
    3: "critical",
}

VALID_MARKER_TYPES = frozenset({
    "we_are_o2ing", "end_o2ing", "o2ing_trial_prompt", "o2ing_hold_silence",
    "choppy_audio", "garbled_output", "transcription_error",
    "o_for_zero_artifact", "forced_disconnect", "unexpected_goodbye", "normal_period",
})

DISRUPTION_MARKER_TYPES = frozenset({
    "choppy_audio", "garbled_output", "transcription_error",
    "o_for_zero_artifact", "forced_disconnect", "unexpected_goodbye",
})

EPISTEMIC_BOUNDARY_NOTE = (
    "Evidence collection only: localizes measurable host CPU/memory/event-loop, local audio "
    "endpoint topology, Wi-Fi/NIC/VPN/default-gateway, multi-endpoint WAN, DNS/TCP/TLS/HTTPS, "
    "and public @UnDaoDu stream artifact signals. Cannot inspect private remote server processing "
    "or decrypt encrypted voice payloads; does not claim proof of underlying intelligence."
)


def resolve_o2ing_log_dir(base_dir: Optional[str | Path] = None) -> Path:
    raw = str(base_dir) if base_dir is not None else os.getenv("YT_O2ING_LOG_DIR", "logs/o2ing_evidence")
    p = Path(raw)
    return p if p.is_absolute() else (Path.cwd() / p)


def enqueue_o2ing_marker(
    marker_type: str,
    *,
    note: str = "",
    source: str = "cli_012",
    log_dir: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Append an external O2ing marker/command to `markers_inbox.jsonl` for the active daemon."""
    norm = marker_type.strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "start": "we_are_o2ing", "start_o2ing": "we_are_o2ing", "o2ing_start": "we_are_o2ing",
        "stop": "end_o2ing", "stop_o2ing": "end_o2ing", "o2ing_end": "end_o2ing",
        "trial_prompt": "o2ing_trial_prompt", "hold_silence": "o2ing_hold_silence",
        "choppy": "choppy_audio", "garbled": "garbled_output",
        "o_for_0": "o_for_zero_artifact", "o_for_zero": "o_for_zero_artifact",
        "disconnect": "forced_disconnect", "goodbye": "unexpected_goodbye", "normal": "normal_period",
    }
    canonical = aliases.get(norm, norm)
    if canonical not in VALID_MARKER_TYPES:
        raise ValueError(f"Unsupported O2ing marker_type '{marker_type}'. Valid: {sorted(VALID_MARKER_TYPES)}")

    target_dir = resolve_o2ing_log_dir(log_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    record = {
        "marker_id": f"m_{uuid.uuid4().hex[:12]}",
        "utc_timestamp": utc_now_iso(),
        "unix_timestamp": round(time.time(), 4),
        "marker_type": canonical,
        "source": str(source)[:64],
        "note": str(note)[:280],
    }
    with (target_dir / "markers_inbox.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        fh.flush()
    return record


def read_latest_o2ing_summary(log_dir: Optional[str | Path] = None) -> Optional[Dict[str, Any]]:
    summary_path = resolve_o2ing_log_dir(log_dir) / "latest_o2ing_summary.json"
    return json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.is_file() else None


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(dict(payload), ensure_ascii=False) + "\n")
        fh.flush()


class O2ingEvidenceMonitor:
    """Non-blocking background & event-triggered 7-layer `O2ing` evidence collector."""

    def __init__(
        self, *, dae: Optional[Any] = None, log_dir: Optional[str | Path] = None,
        sidecar_dir: Optional[str | Path] = None, passive_interval_sec: Optional[float] = None,
        active_o2ing_interval_sec: Optional[float] = None, auto_start_o2ing: bool = False,
        auto_detect_o2ing_stream: bool = True, enable_live_audio_bus: Optional[bool] = None,
        wan_endpoints: Optional[Sequence[Tuple[str, str, int]]] = None,
        https_targets: Optional[Sequence[Tuple[str, str, int, str]]] = None,
        enable_packet_metadata: Optional[bool] = None, stream_watcher: Optional[O2ingLiveStreamWatcher] = None,
        sidecar: Optional[O2ingDefensiveSidecar] = None, probe_overrides: Optional[Dict[str, Callable[..., Any]]] = None,
    ) -> None:
        self.dae = dae
        self.log_dir = resolve_o2ing_log_dir(log_dir)
        self.measurements_path = self.log_dir / "o2ing_measurements.jsonl"
        self.markers_path = self.log_dir / "o2ing_markers.jsonl"
        self.summaries_path = self.log_dir / "o2ing_summaries.jsonl"
        self.latest_summary_path = self.log_dir / "latest_o2ing_summary.json"
        self.inbox_path = self.log_dir / "markers_inbox.jsonl"

        self.passive_interval_sec = max(1.0, float(passive_interval_sec if passive_interval_sec is not None else os.getenv("YT_O2ING_PASSIVE_INTERVAL_SEC", "15.0")))
        self.active_o2ing_interval_sec = max(0.5, float(active_o2ing_interval_sec if active_o2ing_interval_sec is not None else os.getenv("YT_O2ING_ACTIVE_INTERVAL_SEC", "5.0")))
        self.auto_start_o2ing = bool(auto_start_o2ing or os.getenv("YT_O2ING_AUTO_START", "0").strip().lower() in {"1", "true", "yes", "on"})
        self.auto_detect_o2ing_stream = bool(auto_detect_o2ing_stream)
        self.wan_endpoints = tuple(wan_endpoints) if wan_endpoints else parse_wan_endpoints_env(os.getenv("YT_O2ING_WAN_ENDPOINTS"))
        self.https_targets = tuple(https_targets) if https_targets else parse_https_targets_env(os.getenv("YT_O2ING_HTTPS_TARGETS"))
        self.enable_packet_metadata = (
            enable_packet_metadata if enable_packet_metadata is not None
            else os.getenv("YT_O2ING_PACKET_METADATA", "false").strip().lower() in {"1", "true", "yes", "on"}
        )

        sc_base = Path(sidecar_dir) if sidecar_dir is not None else (
            Path(os.getenv("YT_O2ING_SIDECAR_DIR", ".data/o2ing_sidecar")) if log_dir is None else (self.log_dir / "sidecar")
        )
        audio_bus_on = (
            enable_live_audio_bus if enable_live_audio_bus is not None
            else os.getenv("YT_O2ING_AUDIO_CAPTURE", "0").strip().lower() in {"1", "true", "yes", "on"}
        )
        self.sidecar = sidecar or O2ingDefensiveSidecar(base_dir=sc_base, enable_live_audio_bus=audio_bus_on)
        self.stream_watcher = stream_watcher or O2ingLiveStreamWatcher()
        self._probe_overrides = dict(probe_overrides or {})

        self.running: bool = False
        self.o2ing_active: bool = False
        self.session_id: Optional[str] = None
        self.session_started_utc: Optional[str] = None
        self.session_started_unix: Optional[float] = None
        self._inbox_offset: int = 0
        self._prev_audio: Optional[Dict[str, Any]] = None
        self._prev_local: Optional[Dict[str, Any]] = None
        self._prev_daemon_errors: int = 0
        self._external_daemon_errors: int = 0

        self._samples: Deque[Dict[str, Any]] = deque(maxlen=720)
        self._markers: Deque[Dict[str, Any]] = deque(maxlen=360)
        self._loop_task: Optional[asyncio.Task[None]] = None
        self._inbox_task: Optional[asyncio.Task[None]] = None

    def attach_dae(self, dae: Any) -> None:
        self.dae = dae

    def record_daemon_error(self, count: int = 1) -> None:
        self._external_daemon_errors += max(0, int(count))

    def _current_daemon_error_total(self) -> int:
        hb = (getattr(self.dae, "heartbeat_service", None) or getattr(self.dae, "heartbeat", None)) if self.dae is not None else None
        return (int(getattr(hb, "total_errors_detected", 0) or 0) if hb is not None else 0) + self._external_daemon_errors

    def observe_live_text(self, text: str, *, source: str = "livechat", is_operator_or_mod: bool = False, video_offset_ms: Optional[int] = None) -> Dict[str, Any]:
        """Ingest livechat or caption text; trigger O2ing session or record layer evidence."""
        clean = str(text or "")
        low = clean.lower()
        if is_operator_or_mod and "o2ing_start" in low:
            self.start_o2ing_session(reason=f"{source}:O2ING_START", note=f"source={source}")
        elif is_operator_or_mod and "o2ing_end" in low:
            self.end_o2ing_session(reason=f"{source}:O2ING_END", note=f"source={source}")
        elif is_operator_or_mod and ("o2ing_trial_prompt" in low or "o2ing_hold_silence" in low):
            self.sidecar.ingest_marker_or_command_text(clean, source=source, is_authorized=True)

        scan = self.stream_watcher.ingest_text_observation(
            clean, source=source, video_offset_ms=video_offset_ms, allow_session_commands=is_operator_or_mod,
        )
        if not scan.get("scanned"):
            return scan

        flags = int(scan.get("session_signal_flags") or 0)
        if is_operator_or_mod and (flags & 1):
            self.start_o2ing_session(reason="live_command_we_are_o2ing", note=f"source={source}")

        if self.sidecar.state == STATE_ARMED_ACTIVE_CAPTURE and source == "youtube_live_captions":
            self.sidecar.record_stt_output(raw_transcription=clean, audio_source=source)

        if int(scan.get("o_for_zero_count") or 0) > 0:
            self.record_marker("o_for_zero_artifact", note=f"source={source} count={scan['o_for_zero_count']} seg={scan.get('segment_sha256_12')}", source=source)
        if int(scan.get("garble_stutter_count") or 0) > 0:
            self.record_marker("transcription_error", note=f"source={source} garble_count={scan['garble_stutter_count']} seg={scan.get('segment_sha256_12')}", source=source)
        if int(scan.get("disconnect_goodbye_count") or 0) > 0:
            self.record_marker("unexpected_goodbye", note=f"source={source} goodbye_count={scan['disconnect_goodbye_count']} seg={scan.get('segment_sha256_12')}", source=source)
        if is_operator_or_mod and (flags & 4):
            self.record_marker("choppy_audio", note=f"source={source} operator_report", source=source)
        if is_operator_or_mod and (flags & 8):
            self.record_marker("normal_period", note=f"source={source} operator_normal", source=source)
        if is_operator_or_mod and (flags & 2):
            self.end_o2ing_session(reason="live_command_end_o2ing", note=f"source={source}")
        return scan

    def start_o2ing_session(self, *, reason: str = "we_are_o2ing", note: str = "") -> Dict[str, Any]:
        """Arm active `O2ing` capture (`O2ING_START` / `We are O2ing`) and initialize sidecar store."""
        now_utc, now_unix = utc_now_iso(), round(time.time(), 4)
        if not self.o2ing_active:
            self.o2ing_active = True
            self.session_id = f"o2ing_{int(now_unix)}_{uuid.uuid4().hex[:8]}"
            self.session_started_utc, self.session_started_unix = now_utc, now_unix
            self.sidecar.start_session(
                trigger=reason, session_id=self.session_id,
                video_id=self.stream_watcher.video_id, timestamp_utc_ms=int(now_unix * 1000),
            )
            logger.info("[O2ING] Session ARMED (%s, reason=%s)", self.session_id, reason)
        ev = {
            "event": "o2ing_session_start", "session_id": self.session_id,
            "utc_timestamp": now_utc, "unix_timestamp": now_unix,
            "marker_type": "we_are_o2ing", "reason": reason, "note": note[:280],
            "video_id": self.stream_watcher.video_id,
        }
        self._markers.append(ev)
        _append_jsonl(self.markers_path, ev)
        return ev

    def end_o2ing_session(self, *, reason: str = "end_o2ing", note: str = "") -> Dict[str, Any]:
        """Stop `O2ing` capture (`O2ING_END`), seal tamper-evident sidecar audit bundle, and go dormant."""
        now_utc, now_unix = utc_now_iso(), round(time.time(), 4)
        ended_session_id = self.session_id or f"o2ing_adhoc_{int(now_unix)}"
        sealed_sidecar = self.sidecar.stop_session(trigger=reason, timestamp_utc_ms=int(now_unix * 1000))
        ev = {
            "event": "o2ing_session_end", "session_id": ended_session_id,
            "utc_timestamp": now_utc, "unix_timestamp": now_unix,
            "marker_type": "end_o2ing", "reason": reason, "note": note[:280],
            "video_id": self.stream_watcher.video_id,
        }
        self._markers.append(ev)
        _append_jsonl(self.markers_path, ev)
        summary = self.build_correlation_summary(session_id=ended_session_id, end_reason=reason)
        if sealed_sidecar.get("sealed"):
            summary["after_live_audit"] = {
                "audit_json_path": sealed_sidecar.get("audit_json_path"),
                "audit_markdown_path": sealed_sidecar.get("audit_markdown_path"),
                "audit_report_sha256": sealed_sidecar["audit_report"]["audit_report_sha256"],
                "evidence_chain_head_sha256": sealed_sidecar["audit_report"]["7_evidence_hash"]["head_sha256"],
            }
        _append_jsonl(self.summaries_path, summary)
        self.latest_summary_path.parent.mkdir(parents=True, exist_ok=True)
        self.latest_summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.o2ing_active = False
        self.session_id = None
        return summary

    def record_marker(self, marker_type: str, *, note: str = "", source: str = "operator", utc_timestamp: Optional[str] = None, unix_timestamp: Optional[float] = None) -> Dict[str, Any]:
        norm = marker_type.strip().lower().replace("-", "_").replace(" ", "_")
        if norm in {"we_are_o2ing", "o2ing_start"}:
            return self.start_o2ing_session(reason=f"marker:{source}", note=note)
        if norm in {"end_o2ing", "o2ing_end"}:
            return self.end_o2ing_session(reason=f"marker:{source}", note=note)
        if norm not in VALID_MARKER_TYPES:
            raise ValueError(f"Invalid marker_type '{marker_type}'")

        ts_unix = float(unix_timestamp) if unix_timestamp is not None else round(time.time(), 4)
        ts_utc = utc_timestamp or utc_now_iso()
        if self.sidecar.state == STATE_ARMED_ACTIVE_CAPTURE:
            if norm in {"o2ing_trial_prompt", "o2ing_hold_silence"}:
                self.sidecar.ingest_marker_or_command_text(f"{norm.upper()} {note}", source=source, is_authorized=True, timestamp_utc_ms=int(ts_unix * 1000))
            else:
                self.sidecar.record_manual_annotation(note or norm, marker=norm.upper(), timestamp_utc_ms=int(ts_unix * 1000))

        correlated = self._correlate_window_at(ts_unix, is_disruption=(norm in DISRUPTION_MARKER_TYPES))
        rec = {
            "event": "o2ing_marker", "marker_id": f"m_{uuid.uuid4().hex[:12]}",
            "session_id": self.session_id, "o2ing_active": self.o2ing_active,
            "utc_timestamp": ts_utc, "unix_timestamp": ts_unix,
            "marker_type": norm, "source": source[:64], "note": note[:280],
            "video_id": self.stream_watcher.video_id, "window_localization": correlated,
        }
        self._markers.append(rec)
        _append_jsonl(self.markers_path, rec)
        return rec

    def _evaluate_blood_localization(
        self, *, host: Mapping[str, Any], audio: Mapping[str, Any], local: Mapping[str, Any],
        wan: Mapping[str, Any], transport: Mapping[str, Any], stream: Mapping[str, Any],
        disruption_marker: bool, onsets_ms: Tuple[int, int, int, int, int, int] = (100, 100, 100, 100, 100, 100),
    ) -> Dict[str, Any]:
        from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import evaluate_o2ing_localize_live

        artifact_present = any(int(stream.get(k) or 0) > 0 for k in ("window_o_for_zero_count", "window_garble_stutter_count", "window_disconnect_goodbye_count"))
        flags = (
            (1 if local.get("wifi_present") else 0) | (2 if local.get("vpn_overlay_active") else 0)
            | (4 if disruption_marker else 0) | (8 if artifact_present else 0)
            | (16 if int(host.get("daemon_error_delta") or 0) > 0 else 0) | (32 if audio.get("interrupted") else 0)
            | (64 if (local.get("interface_changed") or local.get("wifi_roamed") or int(local.get("nic_drop_err_delta") or 0) >= 5) else 0)
            | (128 if int(transport.get("stage_fail_count") or 0) > 0 else 0)
        )
        first_layer, layer_mask, severity, earliest_onset_ms, evidence_code = evaluate_o2ing_localize_live(
            metric_flags=flags, cpu_pct=int(round(float(host.get("cpu_percent") or 0.0))),
            mem_pct=int(round(float(host.get("memory_percent") or 0.0))), loop_lag_ms=int(round(float(host.get("event_loop_lag_ms") or 0.0))),
            wifi_signal_pct=int(local.get("wifi_signal_pct") if local.get("wifi_signal_pct") is not None else 100),
            gw_loss_bp=int(local.get("gateway_loss_bp") or 0) if local.get("gateway_detected") else 0,
            gw_rtt_ms=int(round(float(local.get("gateway_rtt_ms") or 0.0))) if local.get("gateway_rtt_ms") is not None else 0,
            ep1_loss_bp=int(wan.get("ep1_loss_bp") or 0), ep2_loss_bp=int(wan.get("ep2_loss_bp") or 0),
            min_corroborated_rtt_ms=int(wan.get("min_corroborated_rtt_ms") or 0), max_jitter_ms=int(wan.get("max_jitter_ms") or 0),
            dns_ms=int(round(float(transport.get("max_dns_ms") or 0.0))), tcp_ms=int(round(float(transport.get("max_tcp_ms") or 0.0))),
            https_tls_ms=int(round(float(transport.get("max_tls_https_ms") or 0.0))), onsets_ms=onsets_ms,
        )
        return {"first_layer_id": first_layer, "first_layer_name": LAYER_NAMES.get(first_layer, "UNKNOWN"), "layer_mask": layer_mask, "severity_code": severity, "severity": SEVERITY_NAMES.get(severity, "unknown"), "earliest_onset_ms": earliest_onset_ms, "evidence_code": evidence_code}

    async def collect_once(self) -> Dict[str, Any]:
        """Execute one complete non-blocking L0..L5 cycle; persist to 7-layer sidecar only when armed."""
        ts_utc, ts_unix, mono_ms = utc_now_iso(), round(time.time(), 4), int(round(time.monotonic() * 1000.0))
        cur_errs = self._current_daemon_error_total()

        host_res, audio_res, local_res, wan_res, https_res, pkt_res, stream_res = await asyncio.gather(
            self._probe_overrides.get("host", probe_daemon_and_host_health)(daemon_error_count=cur_errs, prev_daemon_error_count=self._prev_daemon_errors),
            self._probe_overrides.get("audio", probe_audio_endpoints)(self._prev_audio),
            self._probe_overrides.get("local", probe_local_link_wifi_vpn_gateway)(self._prev_local),
            self._probe_overrides.get("wan", probe_independent_wan_endpoints)(self.wan_endpoints),
            self._probe_overrides.get("https", probe_dns_tcp_https_stages)(self.https_targets),
            self._probe_overrides.get("packet", probe_optional_packet_metadata)(self.enable_packet_metadata),
            self.stream_watcher.poll_stream_state(self.dae),
        )
        self._prev_daemon_errors, self._prev_audio, self._prev_local = cur_errs, audio_res, local_res

        if self.auto_detect_o2ing_stream and not self.o2ing_active and stream_res.get("is_live") and stream_res.get("is_o2ing_stream"):
            self.start_o2ing_session(reason="auto_detected_live_o2ing_broadcast", note=f"video_id={stream_res.get('video_id')}")

        if self.o2ing_active and self.sidecar.state == STATE_ARMED_ACTIVE_CAPTURE:
            ts_ms = int(ts_unix * 1000)
            self.sidecar.live_video_id = stream_res.get("video_id") or self.sidecar.live_video_id
            self.sidecar.record_network_telemetry(
                {**local_res, **wan_res, **https_res, "packet_metadata": pkt_res},
                timestamp_utc_ms=ts_ms,
            )
            self.sidecar.record_device_telemetry(
                {**host_res, "audio_endpoints": audio_res, "audio_interrupted": bool(audio_res.get("interrupted"))},
                timestamp_utc_ms=ts_ms,
            )
            await asyncio.to_thread(self.sidecar.drain_live_audio_ring_once)

        localization = self._evaluate_blood_localization(
            host=host_res, audio=audio_res, local=local_res, wan=wan_res,
            transport=https_res, stream=stream_res, disruption_marker=False,
        )
        sample = {
            "schema": "o2ing_measurement.v1", "utc_timestamp": ts_utc, "unix_timestamp": ts_unix,
            "monotonic_ms": mono_ms, "o2ing_active": self.o2ing_active, "session_id": self.session_id,
            "sidecar_state": self.sidecar.state,
            "layer0_host_daemon": host_res, "layer1_audio_endpoints": audio_res,
            "layer2_local_link_gateway": local_res, "layer3_wan_endpoints": wan_res,
            "layer4_dns_tcp_https": https_res, "layer5_live_stream_artifacts": stream_res,
            "optional_packet_metadata": pkt_res, "blood_localization": localization,
        }
        self._samples.append(sample)
        _append_jsonl(self.measurements_path, sample)
        return sample

    def _correlate_window_at(
        self, marker_unix: float, *, window_before_sec: float = 20.0, window_after_sec: float = 8.0, is_disruption: bool = True
    ) -> Dict[str, Any]:
        return correlate_marker_window(
            list(self._samples), marker_unix,
            evaluate_fn=self._evaluate_blood_localization, layer_names=LAYER_NAMES,
            window_before_sec=window_before_sec, window_after_sec=window_after_sec, is_disruption=is_disruption,
        )

    def build_correlation_summary(self, *, session_id: Optional[str] = None, end_reason: str = "snapshot") -> Dict[str, Any]:
        return build_monitor_correlation_summary(
            self, session_id=session_id, end_reason=end_reason,
            layer_names=LAYER_NAMES, disruption_types=DISRUPTION_MARKER_TYPES, epistemic_note=EPISTEMIC_BOUNDARY_NOTE,
        )

    def drain_inbox_once(self) -> int:
        if not self.inbox_path.is_file():
            return 0
        processed = 0
        try:
            with self.inbox_path.open("rb") as fh:
                fh.seek(self._inbox_offset)
                chunk = fh.read()
                self._inbox_offset = fh.tell()
            for raw_line in chunk.decode("utf-8", errors="ignore").splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                item = json.loads(line)
                mtype = str(item.get("marker_type") or "")
                if mtype in VALID_MARKER_TYPES:
                    self.record_marker(
                        mtype, note=str(item.get("note") or ""), source=str(item.get("source") or "inbox"),
                        utc_timestamp=item.get("utc_timestamp"), unix_timestamp=item.get("unix_timestamp"),
                    )
                    processed += 1
        except Exception as exc:
            logger.debug("[O2ING] Marker inbox poll warning: %s", exc)
        return processed

    async def _inbox_loop(self) -> None:
        while self.running:
            self.drain_inbox_once()
            await asyncio.sleep(1.0)

    async def _measure_loop(self) -> None:
        if self.auto_start_o2ing and not self.o2ing_active:
            self.start_o2ing_session(reason="startup_o2ing_flag")
        while self.running:
            try:
                await self.collect_once()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.warning("[O2ING] Evidence cycle error: %s", exc)
            await asyncio.sleep(self.active_o2ing_interval_sec if self.o2ing_active else self.passive_interval_sec)

    async def start(self) -> None:
        if self.running:
            return
        self.log_dir.mkdir(parents=True, exist_ok=True)
        if self.inbox_path.is_file():
            self._inbox_offset = self.inbox_path.stat().st_size
        self.running = True
        self._inbox_task = asyncio.create_task(self._inbox_loop(), name="o2ing-marker-inbox")
        self._loop_task = asyncio.create_task(self._measure_loop(), name="o2ing-evidence-loop")

    async def stop(self) -> Dict[str, Any]:
        self.running = False
        tasks = [t for t in (self._inbox_task, self._loop_task) if t is not None]
        for t in tasks:
            if not t.done():
                t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
        self._inbox_task = self._loop_task = None
        self.drain_inbox_once()
        if self.o2ing_active:
            return self.end_o2ing_session(reason="daemon_shutdown")
        summary = self.build_correlation_summary(end_reason="daemon_shutdown")
        _append_jsonl(self.summaries_path, summary)
        self.latest_summary_path.parent.mkdir(parents=True, exist_ok=True)
        self.latest_summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return summary

    def snapshot(self) -> Dict[str, Any]:
        latest = self._samples[-1] if self._samples else None
        return {
            "running": self.running, "o2ing_active": self.o2ing_active, "sidecar_state": self.sidecar.state,
            "session_id": self.session_id, "samples_collected": len(self._samples), "markers_recorded": len(self._markers),
            "live_video_id": self.stream_watcher.video_id, "is_o2ing_stream": self.stream_watcher.is_o2ing_stream,
            "o_for_zero_count": self.stream_watcher.total_o_for_zero, "garble_stutter_count": self.stream_watcher.total_garble_stutter,
            "disconnect_goodbye_count": self.stream_watcher.total_disconnect_goodbye,
            "last_localization": latest.get("blood_localization") if latest else None, "sidecar": self.sidecar.snapshot(),
        }
