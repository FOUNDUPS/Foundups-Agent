# -*- coding: utf-8 -*-
"""Window Correlation & Session Summary Builder for `O2ingEvidenceMonitor`.

Extracted from `o2ing_evidence_monitor.py` so every module file stays strictly <= 500 lines (`WSP_62`).
"""

from __future__ import annotations

from collections import Counter
import statistics
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple

from .o2ing_probes import utc_now_iso


def correlate_marker_window(
    samples: Sequence[Dict[str, Any]],
    marker_unix: float,
    *,
    evaluate_fn: Callable[..., Dict[str, Any]],
    layer_names: Mapping[int, str],
    window_before_sec: float = 20.0,
    window_after_sec: float = 8.0,
    is_disruption: bool = True,
) -> Dict[str, Any]:
    window_samples = [
        s for s in samples
        if (marker_unix - window_before_sec) <= float(s["unix_timestamp"]) <= (marker_unix + window_after_sec)
    ]
    if not window_samples and samples:
        window_samples = [samples[-1]]
    if not window_samples:
        return {
            "matched_samples": 0,
            "first_layer_id": 6 if is_disruption else 0,
            "first_layer_name": layer_names[6 if is_disruption else 0],
            "note": "no_prior_samples_in_window",
        }

    t_base = min(float(s["unix_timestamp"]) for s in window_samples)
    earliest_by_bit: Dict[int, int] = {}
    worst_host = {"cpu_percent": 0.0, "memory_percent": 0.0, "event_loop_lag_ms": 0.0, "daemon_error_delta": 0}
    worst_audio = {"interrupted": False}
    worst_local: Dict[str, Any] = {
        "wifi_present": False, "wifi_signal_pct": 100, "vpn_overlay_active": False,
        "interface_changed": False, "wifi_roamed": False, "nic_drop_err_delta": 0,
        "gateway_detected": False, "gateway_loss_bp": 0, "gateway_rtt_ms": 0.0,
    }
    worst_wan = {"ep1_loss_bp": 0, "ep2_loss_bp": 0, "min_corroborated_rtt_ms": 0, "max_jitter_ms": 0}
    worst_https = {"max_dns_ms": 0.0, "max_tcp_ms": 0.0, "max_tls_https_ms": 0.0, "stage_fail_count": 0}
    agg_stream = {"window_o_for_zero_count": 0, "window_garble_stutter_count": 0, "window_disconnect_goodbye_count": 0}

    for s in window_samples:
        rel_ms = max(0, min(65534, int(round((float(s["unix_timestamp"]) - t_base) * 1000.0))))
        mask = int(s["blood_localization"]["layer_mask"])
        for bit_idx in range(5):
            if (mask & (1 << bit_idx)) and (bit_idx not in earliest_by_bit):
                earliest_by_bit[bit_idx] = rel_ms

        h = s["layer0_host_daemon"]
        worst_host["cpu_percent"] = max(worst_host["cpu_percent"], float(h.get("cpu_percent") or 0.0))
        worst_host["memory_percent"] = max(worst_host["memory_percent"], float(h.get("memory_percent") or 0.0))
        worst_host["event_loop_lag_ms"] = max(worst_host["event_loop_lag_ms"], float(h.get("event_loop_lag_ms") or 0.0))
        worst_host["daemon_error_delta"] += int(h.get("daemon_error_delta") or 0)

        worst_audio["interrupted"] = bool(worst_audio["interrupted"] or s["layer1_audio_endpoints"].get("interrupted"))

        loc = s["layer2_local_link_gateway"]
        worst_local["wifi_present"] = bool(worst_local["wifi_present"] or loc.get("wifi_present"))
        if loc.get("wifi_present"):
            worst_local["wifi_signal_pct"] = min(int(worst_local["wifi_signal_pct"]), int(loc.get("wifi_signal_pct") or 100))
        worst_local["vpn_overlay_active"] = bool(worst_local["vpn_overlay_active"] or loc.get("vpn_overlay_active"))
        worst_local["interface_changed"] = bool(worst_local["interface_changed"] or loc.get("interface_changed"))
        worst_local["wifi_roamed"] = bool(worst_local["wifi_roamed"] or loc.get("wifi_roamed"))
        worst_local["nic_drop_err_delta"] = max(int(worst_local["nic_drop_err_delta"]), int(loc.get("nic_drop_err_delta") or 0))
        if loc.get("gateway_detected"):
            worst_local["gateway_detected"] = True
            worst_local["gateway_loss_bp"] = max(int(worst_local["gateway_loss_bp"]), int(loc.get("gateway_loss_bp") or 0))
            worst_local["gateway_rtt_ms"] = max(float(worst_local["gateway_rtt_ms"]), float(loc.get("gateway_rtt_ms") or 0.0))

        w = s["layer3_wan_endpoints"]
        worst_wan["ep1_loss_bp"] = max(worst_wan["ep1_loss_bp"], int(w.get("ep1_loss_bp") or 0))
        worst_wan["ep2_loss_bp"] = max(worst_wan["ep2_loss_bp"], int(w.get("ep2_loss_bp") or 0))
        worst_wan["min_corroborated_rtt_ms"] = max(worst_wan["min_corroborated_rtt_ms"], int(w.get("min_corroborated_rtt_ms") or 0))
        worst_wan["max_jitter_ms"] = max(worst_wan["max_jitter_ms"], int(w.get("max_jitter_ms") or 0))

        tr = s["layer4_dns_tcp_https"]
        worst_https["max_dns_ms"] = max(worst_https["max_dns_ms"], float(tr.get("max_dns_ms") or 0.0))
        worst_https["max_tcp_ms"] = max(worst_https["max_tcp_ms"], float(tr.get("max_tcp_ms") or 0.0))
        worst_https["max_tls_https_ms"] = max(worst_https["max_tls_https_ms"], float(tr.get("max_tls_https_ms") or 0.0))
        worst_https["stage_fail_count"] += int(tr.get("stage_fail_count") or 0)

        st = s["layer5_live_stream_artifacts"]
        agg_stream["window_o_for_zero_count"] += int(st.get("window_o_for_zero_count") or 0)
        agg_stream["window_garble_stutter_count"] += int(st.get("window_garble_stutter_count") or 0)
        agg_stream["window_disconnect_goodbye_count"] += int(st.get("window_disconnect_goodbye_count") or 0)

    marker_rel_ms = max(0, min(65534, int(round((marker_unix - t_base) * 1000.0))))
    onsets: Tuple[int, int, int, int, int, int] = (
        earliest_by_bit.get(0, 65000),
        earliest_by_bit.get(1, 65000),
        earliest_by_bit.get(2, 65000),
        earliest_by_bit.get(3, 65000),
        earliest_by_bit.get(4, 65000),
        marker_rel_ms,
    )
    verdict = evaluate_fn(
        host=worst_host, audio=worst_audio, local=worst_local, wan=worst_wan,
        transport=worst_https, stream=agg_stream, disruption_marker=is_disruption, onsets_ms=onsets,
    )
    verdict["matched_samples"] = len(window_samples)
    verdict["onset_relative_to_marker_ms"] = int(verdict["earliest_onset_ms"]) - marker_rel_ms
    verdict["vpn_overlay_active"] = bool(worst_local["vpn_overlay_active"])
    return verdict


def build_monitor_correlation_summary(
    monitor: Any,
    *,
    session_id: Optional[str],
    end_reason: str,
    layer_names: Mapping[int, str],
    disruption_types: frozenset[str],
    epistemic_note: str,
) -> Dict[str, Any]:
    target_sid = session_id or monitor.session_id
    samples = [
        s for s in monitor._samples
        if target_sid is None or s.get("session_id") == target_sid or not any(x.get("session_id") == target_sid for x in monitor._samples)
    ]
    markers = [
        m for m in monitor._markers
        if target_sid is None or m.get("session_id") == target_sid or m.get("event") == "o2ing_marker"
    ]
    disruption_markers = [m for m in markers if m.get("marker_type") in disruption_types]
    normal_markers = [m for m in markers if m.get("marker_type") == "normal_period"]

    def _summarize_bucket(bucket: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not bucket:
            return {"sample_count": 0}
        lags = [float(s["layer0_host_daemon"]["event_loop_lag_ms"]) for s in bucket]
        gw_rtts = [
            float(s["layer2_local_link_gateway"]["gateway_rtt_ms"])
            for s in bucket if s["layer2_local_link_gateway"].get("gateway_rtt_ms") is not None
        ]
        wan_rtts = [float(s["layer3_wan_endpoints"]["min_corroborated_rtt_ms"]) for s in bucket]
        wan_jits = [float(s["layer3_wan_endpoints"]["max_jitter_ms"]) for s in bucket]
        tls_ms = [float(s["layer4_dns_tcp_https"]["max_tls_https_ms"]) for s in bucket]
        dns_ms = [float(s["layer4_dns_tcp_https"]["max_dns_ms"]) for s in bucket]
        return {
            "sample_count": len(bucket),
            "median_event_loop_lag_ms": round(statistics.median(lags), 2),
            "max_event_loop_lag_ms": round(max(lags), 2),
            "median_gateway_rtt_ms": round(statistics.median(gw_rtts), 2) if gw_rtts else None,
            "max_gateway_rtt_ms": round(max(gw_rtts), 2) if gw_rtts else None,
            "median_wan_rtt_ms": round(statistics.median(wan_rtts), 2),
            "max_wan_jitter_ms": round(max(wan_jits), 2),
            "corroborated_wan_loss_samples": sum(1 for s in bucket if s["layer3_wan_endpoints"].get("corroborated_loss")),
            "median_dns_ms": round(statistics.median(dns_ms), 2),
            "max_tls_https_ms": round(max(tls_ms), 2),
            "vpn_overlay_active_samples": sum(1 for s in bucket if s["layer2_local_link_gateway"].get("vpn_overlay_active")),
        }

    disruption_times = [float(m["unix_timestamp"]) for m in disruption_markers]
    disruption_samples = [
        s for s in samples
        if any((t - 20.0) <= float(s["unix_timestamp"]) <= (t + 8.0) for t in disruption_times)
    ]
    baseline_samples = [s for s in samples if s not in disruption_samples]

    first_layer_counts: Counter[str] = Counter()
    marker_timelines: List[Dict[str, Any]] = []
    for m in disruption_markers:
        loc = m.get("window_localization") or monitor._correlate_window_at(float(m["unix_timestamp"]), is_disruption=True)
        lname = str(loc.get("first_layer_name") or layer_names[0])
        first_layer_counts[lname] += 1
        marker_timelines.append({
            "utc_timestamp": m.get("utc_timestamp"),
            "marker_type": m.get("marker_type"),
            "first_failing_layer": lname,
            "onset_relative_to_marker_ms": loc.get("onset_relative_to_marker_ms"),
            "vpn_overlay_active": loc.get("vpn_overlay_active"),
            "evidence_code": loc.get("evidence_code"),
        })

    if not first_layer_counts:
        for s in samples:
            lid = int(s["blood_localization"]["first_layer_id"])
            if lid != 0:
                first_layer_counts[layer_names.get(lid, "UNKNOWN")] += 1

    dominant = first_layer_counts.most_common(1)[0][0] if first_layer_counts else layer_names[0]
    sw = monitor.stream_watcher
    return {
        "schema": "o2ing_correlation_summary.v1",
        "generated_utc": utc_now_iso(),
        "session_id": target_sid,
        "o2ing_active": monitor.o2ing_active,
        "end_reason": end_reason,
        "live_stream": {
            "channel_handle": sw.channel_handle,
            "video_id": sw.video_id,
            "stream_title": sw.stream_title,
            "is_live": sw.is_live,
            "cumulative_artifacts": {
                "frames_scanned": sw.total_frames_scanned,
                "o_for_zero_count": sw.total_o_for_zero,
                "garble_stutter_count": sw.total_garble_stutter,
                "disconnect_goodbye_count": sw.total_disconnect_goodbye,
            },
        },
        "marker_counts": {
            "total_markers": len(markers),
            "disruption_markers": len(disruption_markers),
            "normal_period_markers": len(normal_markers),
            "by_type": dict(Counter(str(m.get("marker_type")) for m in markers)),
        },
        "baseline_measurements": _summarize_bucket(baseline_samples),
        "disruption_window_measurements": _summarize_bucket(disruption_samples),
        "first_failing_layer_distribution": dict(first_layer_counts),
        "dominant_first_failing_layer": dominant,
        "marker_correlations": marker_timelines[-25:],
        "sidecar": monitor.sidecar.snapshot() if getattr(monitor, "sidecar", None) is not None else None,
        "evidence_boundary": epistemic_note,
    }
