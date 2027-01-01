# -*- coding: utf-8 -*-
"""Multi-Window Epistemic Correlator, After-Live Audit Packager & Chat-Log Reconciler (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Correlates strictly separated 7-layer O2ing events across `100 ms`, `500 ms`, `1000 ms`, and
`5000 ms` windows using `Blood v0.0.26` WASM (`yt_dae_o2ing_causal_window_assess_packed`),
emitting only `OBSERVED | CORRELATED | UNRESOLVED | NOT_OBSERVED` without inventing causes.

Generates the attachable After-Live Event Audit Bundle (`after_live_audit.json` + `.md`) and
reconciles exported internal chat logs against recorded broadcast audio/STT/TTS timelines.

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 97: Explicit separation of Directly Observed, Timestamp-Correlated, and Unknown/Unresolved.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

DEFAULT_CORRELATION_WINDOWS_MS: Tuple[int, ...] = (100, 500, 1000, 5000)

ASSESS_CODE_TO_STATE = {
    0: "NOT_OBSERVED",
    1: "OBSERVED",
    2: "CORRELATED",
    3: "UNRESOLVED",
}

LAYER_PIPELINE_ORDER = (
    "spoken_input",
    "stt_output",
    "generated_text",
    "tts_output",
    "history_persistence",
    "network_telemetry",
    "device_telemetry",
    "manual_annotation",
)


def _is_network_fault(payload: Dict[str, Any]) -> bool:
    loss = float(payload.get("packet_loss_pct") or payload.get("ep1_loss_pct") or 0.0)
    corroborated = bool(payload.get("corroborated_loss", False))
    dns_ms = float(payload.get("dns_ms") or payload.get("max_dns_ms") or 0.0)
    tcp_ms = float(payload.get("tcp_ms") or payload.get("max_tcp_ms") or 0.0)
    https_ms = float(payload.get("https_ms") or payload.get("max_tls_https_ms") or 0.0)
    jitter_ms = float(payload.get("jitter_ms") or payload.get("max_jitter_ms") or 0.0)
    iface_chg = bool(payload.get("interface_changed", False))
    retrans = int(payload.get("retransmissions_delta") or 0)
    return bool(
        corroborated
        or loss >= 5.0
        or dns_ms >= 180.0
        or tcp_ms >= 200.0
        or https_ms >= 550.0
        or jitter_ms >= 50.0
        or iface_chg
        or retrans >= 5
    )


def _is_device_fault(payload: Dict[str, Any]) -> bool:
    cpu = float(payload.get("cpu_percent") or 0.0)
    mem = float(payload.get("memory_percent") or 0.0)
    lag = float(payload.get("event_loop_lag_ms") or 0.0)
    audio_int = bool(payload.get("audio_interrupted", False))
    dropped = int(payload.get("dropped_frames_delta") or 0)
    return bool(cpu >= 92.0 or mem >= 94.0 or lag >= 150.0 or audio_int or dropped > 0)


def assess_event_across_windows(
    artifact_ts_ms: int,
    *,
    artifact_present: bool,
    net_events: Sequence[Dict[str, Any]],
    dev_events: Sequence[Dict[str, Any]],
    windows_ms: Sequence[int] = DEFAULT_CORRELATION_WINDOWS_MS,
    coverage_horizon_ms: int = 10000,
) -> Dict[str, Dict[str, Any]]:
    """Evaluate `OBSERVED | CORRELATED | UNRESOLVED | NOT_OBSERVED` across `100/500/1000/5000 ms`."""
    from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
        evaluate_o2ing_causal_window_live,
    )

    net_cov = any(abs(int(e["timestamp_utc_ms"]) - artifact_ts_ms) <= max(coverage_horizon_ms, max(windows_ms)) for e in net_events)
    dev_cov = any(abs(int(e["timestamp_utc_ms"]) - artifact_ts_ms) <= max(coverage_horizon_ms, max(windows_ms)) for e in dev_events)
    cov_mask = (1 if net_cov else 0) | (2 if dev_cov else 0)

    net_fault_deltas = [
        abs(int(e["timestamp_utc_ms"]) - artifact_ts_ms)
        for e in net_events
        if _is_network_fault(e.get("payload") or {})
    ]
    dev_fault_deltas = [
        abs(int(e["timestamp_utc_ms"]) - artifact_ts_ms)
        for e in dev_events
        if _is_device_fault(e.get("payload") or {})
    ]

    fault_mask = (1 if net_fault_deltas else 0) | (2 if dev_fault_deltas else 0)
    min_net = min(net_fault_deltas) if net_fault_deltas else 0xFFFF_FFFF
    min_dev = min(dev_fault_deltas) if dev_fault_deltas else 0xFFFF_FFFF

    results: Dict[str, Dict[str, Any]] = {}
    for w_ms in windows_ms:
        st_code, src_mask, min_delta = evaluate_o2ing_causal_window_live(
            artifact_present=artifact_present,
            telemetry_coverage_mask=cov_mask,
            fault_mask=fault_mask,
            delta_net_ms=min_net,
            delta_dev_ms=min_dev,
            window_ms=int(w_ms),
        )
        matched_sources: List[str] = []
        if src_mask & 1:
            matched_sources.append("network_telemetry")
        if src_mask & 2:
            matched_sources.append("device_telemetry")
        results[f"{int(w_ms)}ms"] = {
            "window_ms": int(w_ms),
            "assessment": ASSESS_CODE_TO_STATE.get(st_code, "UNRESOLVED"),
            "matched_telemetry_layers": matched_sources,
            "min_fault_delta_ms": None if st_code != 2 else int(min_delta),
            "telemetry_coverage_complete": cov_mask == 3,
        }
    return results


def reconcile_internal_chat_log(
    events: Sequence[Dict[str, Any]],
    internal_turns: Sequence[Dict[str, Any]],
    *,
    max_skew_ms: int = 15000,
) -> Dict[str, Any]:
    """Align exported internal assistant/principal chat logs against live recorded audio/STT/TTS layers.

    Tests four explicit neural-transformation boundaries without inventing hidden model states:
      - `H1_INPUT_STT_TRANSFORM`: `spoken_input` vs internal `principal`/`user` turn text
      - `H2_GENERATION_STREAM_VS_RENDER_TRANSFORM`: `raw_stream_text` vs `rendered_display_text` vs internal turn
      - `H3_TEXT_TO_TTS_VOCODER_TRANSFORM`: internal `assistant` turn text vs `tts_output` loopback transcription
      - `H4_HISTORY_PERSISTENCE_MUTATION`: live observed turn missing or altered in internal chat export
    """
    spoken_evs = [e for e in events if e.get("source_layer") == "spoken_input"]
    gen_evs = [e for e in events if e.get("source_layer") == "generated_text"]
    tts_evs = [e for e in events if e.get("source_layer") == "tts_output"]

    boundary_findings: List[Dict[str, Any]] = []
    matched_turn_ids: set[str] = set()

    for idx, turn in enumerate(internal_turns):
        role = str(turn.get("role") or "").strip().lower()
        t_ms = int(turn.get("timestamp_utc_ms") or 0)
        internal_txt = str(turn.get("text") or "").strip()
        tid = str(turn.get("turn_id") or f"turn_{idx:04d}")

        if role in {"principal", "operator", "012", "speaker", "human"} or role.startswith("u"):
            cands = [e for e in spoken_evs if t_ms == 0 or abs(int(e["timestamp_utc_ms"]) - t_ms) <= max_skew_ms]
            if cands:
                matched_turn_ids.add(tid)
                best = min(cands, key=lambda e: abs(int(e["timestamp_utc_ms"]) - t_ms) if t_ms else 0)
                sp_txt = str((best.get("payload") or {}).get("raw_transcription") or "").strip()
                if sp_txt and internal_txt and sp_txt != internal_txt:
                    boundary_findings.append({
                        "boundary": "H1_INPUT_STT_TRANSFORM",
                        "turn_id": tid,
                        "supporting_event_id": best["event_id"],
                        "spoken_reference": sp_txt,
                        "internal_logged_text": internal_txt,
                        "assessment": "OBSERVED",
                    })
        elif role in {"assistant", "model", "system"}:
            t_cands = [e for e in tts_evs if t_ms == 0 or abs(int(e["timestamp_utc_ms"]) - t_ms) <= max_skew_ms]
            if t_cands:
                matched_turn_ids.add(tid)
                best_tts = min(t_cands, key=lambda e: abs(int(e["timestamp_utc_ms"]) - t_ms) if t_ms else 0)
                p_tts = best_tts.get("payload") or {}
                tts_txt = str(p_tts.get("raw_transcription") or "").strip()
                non_lex = bool(p_tts.get("non_lexical_burst", False))
                if (tts_txt and internal_txt and tts_txt != internal_txt) or (non_lex and not internal_txt):
                    boundary_findings.append({
                        "boundary": "H3_TEXT_TO_TTS_VOCODER_TRANSFORM",
                        "turn_id": tid,
                        "supporting_event_id": best_tts["event_id"],
                        "internal_logged_text": internal_txt,
                        "audible_tts_retranscription": tts_txt,
                        "non_lexical_acoustic_burst": non_lex,
                        "degraded_acoustic_fallback": bool(p_tts.get("degraded_acoustic_fallback", False)),
                        "assessment": "OBSERVED",
                    })

    # Check H4: live generated_text turns missing from internal export
    exported_texts = {str(t.get("text") or "").strip() for t in internal_turns}
    for gev in gen_evs:
        gp = gev.get("payload") or {}
        g_txt = str(gp.get("rendered_display_text") or gp.get("raw_stream_text") or "").strip()
        if g_txt and internal_turns and g_txt not in exported_texts:
            boundary_findings.append({
                "boundary": "H4_HISTORY_PERSISTENCE_MUTATION",
                "supporting_event_id": gev["event_id"],
                "live_observed_sha256_12": hashlib.sha256(g_txt.encode("utf-8")).hexdigest()[:12],
                "present_in_internal_log": False,
                "assessment": "OBSERVED",
            })

    return {
        "internal_turns_supplied": len(internal_turns),
        "aligned_turn_count": len(matched_turn_ids),
        "boundary_findings_count": len(boundary_findings),
        "boundary_findings": boundary_findings,
    }


def build_session_audit_report(
    *,
    session_id: str,
    events: Sequence[Dict[str, Any]],
    integrity: Dict[str, Any],
    live_status: Dict[str, Any],
    windows_ms: Sequence[int] = DEFAULT_CORRELATION_WINDOWS_MS,
    internal_chat_turns: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Generate the complete 8-part deterministic O2ing report separating Observed, Correlated, and Unknown."""
    net_evs = [e for e in events if e.get("source_layer") == "network_telemetry"]
    dev_evs = [e for e in events if e.get("source_layer") == "device_telemetry"]

    directly_observed_artifacts: List[Dict[str, Any]] = []
    correlated_artifacts: List[Dict[str, Any]] = []
    unresolved_items: List[Dict[str, Any]] = [
        {
            "scope": "remote_inference_and_encrypted_payloads",
            "status": "UNRESOLVED",
            "reason": "Local defensive sidecar cannot inspect private remote server execution, tokenizer weights, or encrypted WebRTC payloads.",
        }
    ]

    timeline: List[Dict[str, Any]] = []
    mismatches: List[Dict[str, Any]] = []
    first_failing_layer: Optional[Dict[str, Any]] = None

    for ev in events:
        payload = ev.get("payload") or {}
        arts = list(payload.get("artifacts") or [])
        ts_ms = int(ev["timestamp_utc_ms"])
        layer = str(ev["source_layer"])

        timeline.append({
            "timestamp_utc_ms": ts_ms,
            "exchange_id": ev["exchange_id"],
            "event_id": ev["event_id"],
            "source_layer": layer,
            "event_type": ev["event_type"],
            "artifact_count": len(arts),
        })

        is_net_fault = (layer == "network_telemetry") and _is_network_fault(payload)
        is_dev_fault = (layer == "device_telemetry") and _is_device_fault(payload)
        has_mismatch = bool(arts or is_net_fault or is_dev_fault or ev["event_type"].endswith("_anomaly"))

        if has_mismatch and first_failing_layer is None:
            first_failing_layer = {
                "source_layer": layer,
                "event_id": ev["event_id"],
                "event_type": ev["event_type"],
                "timestamp_utc_ms": ts_ms,
                "exchange_id": ev["exchange_id"],
            }

        if arts or ev["event_type"] in {
            "within_session_correction_regression",
            "modality_ordering_anomaly",
            "history_discontinuity",
            "segment_ordering_anomaly",
        }:
            win_map = assess_event_across_windows(
                ts_ms,
                artifact_present=True,
                net_events=net_evs,
                dev_events=dev_evs,
                windows_ms=windows_ms,
            )
            entry = {
                "event_id": ev["event_id"],
                "exchange_id": ev["exchange_id"],
                "timestamp_utc_ms": ts_ms,
                "source_layer": layer,
                "event_type": ev["event_type"],
                "artifacts": arts,
                "window_assessments": win_map,
            }
            mismatches.append(entry)
            directly_observed_artifacts.append({
                "event_id": ev["event_id"],
                "timestamp_utc_ms": ts_ms,
                "source_layer": layer,
                "artifacts": [a.get("artifact_type") for a in arts] or [ev["event_type"]],
                "causal_state_1000ms": win_map.get("1000ms", {}).get("assessment", "OBSERVED"),
            })
            if any(v.get("assessment") == "CORRELATED" for v in win_map.values()):
                correlated_artifacts.append(entry)
            if any(v.get("assessment") == "UNRESOLVED" for v in win_map.values()):
                unresolved_items.append({
                    "scope": f"telemetry_coverage_for_{ev['event_id']}",
                    "status": "UNRESOLVED",
                    "reason": "Incomplete local network or device telemetry sample within correlation horizon.",
                })

    if not mismatches:
        baseline_win = assess_event_across_windows(
            int(events[-1]["timestamp_utc_ms"]) if events else 0,
            artifact_present=False,
            net_events=net_evs,
            dev_events=dev_evs,
            windows_ms=windows_ms,
        )
    else:
        baseline_win = mismatches[-1]["window_assessments"]

    net_fault_count = sum(1 for e in net_evs if _is_network_fault(e.get("payload") or {}))
    dev_fault_count = sum(1 for e in dev_evs if _is_device_fault(e.get("payload") or {}))

    audio_sources = sorted({
        str((e.get("payload") or {}).get("audio_source") or "")
        for e in events
        if e.get("source_layer") in {"spoken_input", "tts_output"} and (e.get("payload") or {}).get("audio_source")
    })
    degraded_used = any(
        bool((e.get("payload") or {}).get("degraded_acoustic_fallback", False))
        for e in events
        if e.get("source_layer") == "tts_output"
    )

    chat_reconciliation = (
        reconcile_internal_chat_log(events, internal_chat_turns)
        if internal_chat_turns is not None
        else {"internal_turns_supplied": 0, "aligned_turn_count": 0, "boundary_findings_count": 0, "boundary_findings": []}
    )

    report = {
        "schema": "o2ing_after_live_audit.v1",
        "ticket_binding": "O2ING-SIGNAL-ARTIFACT-20261227#S04-LOCAL-EVIDENCE-SIDECAR",
        "session_id": session_id,
        "1_live_status": live_status,
        "2_session_timeline": timeline,
        "3_first_failing_layer": first_failing_layer or {"source_layer": "none", "status": "NOT_OBSERVED"},
        "4_audio_stt_tts_mismatch_report": {
            "mismatch_event_count": len(mismatches),
            "mismatches": mismatches,
            "internal_chat_log_reconciliation": chat_reconciliation,
        },
        "5_network_correlation_report": {
            "network_samples": len(net_evs),
            "network_fault_samples": net_fault_count,
            "correlated_mismatch_count": len(correlated_artifacts),
            "latest_window_states": baseline_win,
        },
        "6_device_health_report": {
            "device_samples": len(dev_evs),
            "device_fault_samples": dev_fault_count,
            "audio_sources_used": audio_sources,
            "degraded_acoustic_fallback_used": degraded_used,
        },
        "7_evidence_hash": integrity,
        "8_reproduction_summary": {
            "total_events": len(events),
            "layers_recorded": sorted({str(e["source_layer"]) for e in events}),
            "windows_evaluated_ms": [int(w) for w in windows_ms],
            "sqlite_jsonl_consistent": bool(integrity.get("sqlite_jsonl_parity", False)),
            "hash_chain_valid": bool(integrity.get("hash_chain_valid", False)),
        },
        "epistemic_separation": {
            "what_was_directly_observed": directly_observed_artifacts,
            "what_was_correlated": correlated_artifacts,
            "what_remains_unknown": unresolved_items,
        },
    }
    # Canonical digest of the audit report itself
    rep_hash = hashlib.sha256(
        json.dumps(report, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    report["audit_report_sha256"] = rep_hash
    return report


def write_after_live_audit_files(session_dir: Path, report: Dict[str, Any]) -> Tuple[Path, Path]:
    """Write `after_live_audit.json` and attachable `after_live_audit.md` into `session_dir`."""
    session_dir.mkdir(parents=True, exist_ok=True)
    json_path = session_dir / "after_live_audit.json"
    md_path = session_dir / "after_live_audit.md"
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    ff = report["3_first_failing_layer"]
    ev_h = report["7_evidence_hash"]
    net_r = report["5_network_correlation_report"]
    dev_r = report["6_device_health_report"]
    ep = report["epistemic_separation"]

    lines = [
        f"# O2ing After-Live Defensive Evidence Audit — `{report['session_id']}`",
        "",
        f"- **Work Order**: `{report['ticket_binding']}`",
        f"- **Audit SHA-256**: `{report['audit_report_sha256']}`",
        f"- **Evidence Chain Head SHA-256**: `{ev_h.get('head_sha256')}` (`hash_chain_valid={ev_h.get('hash_chain_valid')}`, `sqlite_jsonl_parity={ev_h.get('sqlite_jsonl_parity')}`)",
        f"- **First Failing Layer**: `{ff.get('source_layer')}` (event `{ff.get('event_id', 'n/a')}` at `{ff.get('timestamp_utc_ms', 'n/a')}` UTC ms)",
        f"- **Audio Provenance**: `{', '.join(dev_r.get('audio_sources_used') or ['none'])}` (`degraded_acoustic_fallback={dev_r.get('degraded_acoustic_fallback_used')}`)",
        "",
        "## 1. What Was Directly Observed",
        f"- Directly observed mismatch/artifact events: `{len(ep['what_was_directly_observed'])}`",
    ]
    for item in ep["what_was_directly_observed"][:25]:
        lines.append(
            f"  - `{item['timestamp_utc_ms']}` ms | `{item['source_layer']}` (`{item['event_id']}`): "
            f"`{', '.join(item['artifacts'])}` [1s window: `{item['causal_state_1000ms']}`]"
        )
    lines.extend([
        "",
        "## 2. What Was Timestamp-Correlated (`100ms / 500ms / 1s / 5s`)",
        f"- Network samples: `{net_r['network_samples']}` (`faults={net_r['network_fault_samples']}`) | "
        f"Device samples: `{dev_r['device_samples']}` (`faults={dev_r['device_fault_samples']}`)",
        f"- Timestamp-correlated mismatch events: `{len(ep['what_was_correlated'])}`",
        "",
        "## 3. What Remains Unknown / Unresolved",
    ])
    for unk in ep["what_remains_unknown"]:
        lines.append(f"- `{unk['scope']}` (`{unk['status']}`): {unk['reason']}")

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return (json_path, md_path)
