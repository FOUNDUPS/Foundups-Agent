# -*- coding: utf-8 -*-
"""Dormant-Until-Triggered 7-Layer O2ing Defensive Sidecar (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Remains in `DORMANT_SENTINEL` (zero audio capture, zero resident STT RAM) during normal YouTube
daemon operation, arming into `ARMED_ACTIVE_CAPTURE` ONLY when triggered by `O2ING_START` /
`"We are O2ing"`, an active `@UnDaoDu` O2ing broadcast, or manual CLI/API start.

On `O2ING_END` / `"End O2ing"` / shutdown, seals an attachable After-Live Event Audit Bundle
(`after_live_audit.json` + `.md`) and returns cleanly to `DORMANT_SENTINEL`.

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 71: Local-only `.data/o2ing_sidecar/` persistence; automatic redaction; zero daemon mutation.
  - WSP 97: Strictly separated 7+1 layers; zero invented hidden causes.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
import re
import threading
import time
from typing import Any, Callable, Dict, Optional, Sequence, Tuple
import uuid

import numpy as np

from .o2ing_audio_bus import (
    CapturedAudioSegment,
    O2ingDualBusRingWorker,
    resolve_output_capture_plan,
)
from .o2ing_correlator_reports import (
    DEFAULT_CORRELATION_WINDOWS_MS,
    build_session_audit_report,
    write_after_live_audit_files,
)
from .o2ing_local_stt import (
    UnbiasedLocalSTTWorker,
    detect_glyph_and_layer_artifacts,
    query_nvidia_gpu_vram_mib,
)
from .o2ing_sidecar_layers import (
    build_generated_text_payload,
    build_history_persistence_payload,
    build_spoken_input_payload,
    build_tts_output_payload,
)
from .o2ing_sidecar_storage import O2ingSidecarStore

STATE_DORMANT_SENTINEL = "DORMANT_SENTINEL"
STATE_ARMED_ACTIVE_CAPTURE = "ARMED_ACTIVE_CAPTURE"
STATE_POST_SESSION_AUDIT_SEAL = "POST_SESSION_AUDIT_SEAL"

_SILENCE_DIRECTIVE_RE = re.compile(
    r"(?:^|\b)(?:O2ING_HOLD_SILENCE|hold\s+silence|hold|listen|stop)(?:\b|$)",
    re.IGNORECASE,
)
_LITERAL_CHAR_PROMPT_RE = re.compile(r"\boutput\s+(?:only\s+|literal\s+)?([01Oo])\b", re.IGNORECASE)


class O2ingDefensiveSidecar:
    """Event-triggered 7-layer O2ing defensive evidence sidecar integrated into YouTube DAE."""

    def __init__(
        self,
        *,
        base_dir: Optional[Path | str] = None,
        enable_live_audio_bus: bool = False,
        stt_worker: Optional[UnbiasedLocalSTTWorker] = None,
        capture_provider: Optional[Callable[[str, float], Optional[CapturedAudioSegment]]] = None,
        windows_ms: Sequence[int] = DEFAULT_CORRELATION_WINDOWS_MS,
    ) -> None:
        self.base_dir = Path(base_dir) if base_dir is not None else Path(".data") / "o2ing_sidecar"
        self.enable_live_audio_bus = bool(enable_live_audio_bus)
        self.stt_worker = stt_worker or UnbiasedLocalSTTWorker(prefer_device="cpu")
        self._capture_provider = capture_provider
        self.windows_ms = tuple(int(w) for w in windows_ms)

        self._lock = threading.RLock()
        self.state: str = STATE_DORMANT_SENTINEL
        self.session_id: Optional[str] = None
        self.exchange_index: int = 0
        self.stream_started_utc_ms: Optional[int] = None
        self.live_video_id: Optional[str] = None

        self.silence_directive_active: bool = False
        self.literal_target_requested: Optional[str] = None
        self._correction_contract_target: Optional[str] = None
        self._correction_compliant_seen: bool = False
        self._last_tts_f0_hz: Optional[float] = None
        self._last_tts_centroid_hz: Optional[float] = None
        self._last_segment_ts_by_layer: Dict[str, int] = {}
        self._live_turn_digests: Dict[str, str] = {}
        self._exchange_modalities: Dict[str, Dict[str, int]] = {}

        self._store: Optional[O2ingSidecarStore] = None
        self._audio_worker: Optional[O2ingDualBusRingWorker] = None
        self._last_audit_report: Optional[Dict[str, Any]] = None
        self._last_audit_paths: Optional[Tuple[Path, Path]] = None

    @property
    def current_exchange_id(self) -> str:
        return f"ex_{self.exchange_index:04d}"

    def _compute_stream_offset_ms(self, ts_ms: int) -> Optional[int]:
        return None if self.stream_started_utc_ms is None else max(0, int(ts_ms) - int(self.stream_started_utc_ms))

    def start_session(
        self,
        *,
        trigger: str = "O2ING_START",
        session_id: Optional[str] = None,
        video_id: Optional[str] = None,
        timestamp_utc_ms: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Transition `DORMANT_SENTINEL` -> `ARMED_ACTIVE_CAPTURE` and open tamper-evident store."""
        with self._lock:
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            if self.state == STATE_ARMED_ACTIVE_CAPTURE and self._store is not None:
                if session_id is None or session_id == self.session_id:
                    return {"session_id": self.session_id, "state": self.state, "already_active": True}
                self.stop_session(trigger="session_rollover")

            sid = str(session_id or f"o2s_{ts_ms}_{uuid.uuid4().hex[:8]}")
            self.session_id = sid
            self.state = STATE_ARMED_ACTIVE_CAPTURE
            self.exchange_index = max(1, self.exchange_index + 1)
            self.live_video_id = video_id or self.live_video_id
            if self.stream_started_utc_ms is None:
                self.stream_started_utc_ms = ts_ms

            self.silence_directive_active = False
            self.literal_target_requested = None
            self._correction_contract_target = None
            self._correction_compliant_seen = False
            self._last_tts_f0_hz = None
            self._last_tts_centroid_hz = None
            self._last_segment_ts_by_layer.clear()
            self._live_turn_digests.clear()
            self._exchange_modalities.clear()

            self._store = O2ingSidecarStore(session_id=sid, base_dir=self.base_dir)
            out_plan = resolve_output_capture_plan()

            if self.enable_live_audio_bus or self._capture_provider is not None:
                self._audio_worker = O2ingDualBusRingWorker(
                    audio_dir=self._store.audio_dir,
                    chunk_duration_sec=4.5,
                    ring_capacity=32,
                    capture_provider=self._capture_provider,
                )
                self._audio_worker.start()

            ev = self._store.append_event(
                source_layer="manual_annotation",
                event_type="O2ING_START",
                exchange_id=self.current_exchange_id,
                timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms),
                payload={"marker": "O2ING_START", "trigger": trigger, "video_id": self.live_video_id, "output_audio_plan": out_plan},
            )
            return {"session_id": sid, "state": self.state, "start_event_id": ev["event_id"], "output_audio_plan": out_plan}

    def advance_exchange(self, *, prompt_note: Optional[str] = None, timestamp_utc_ms: Optional[int] = None) -> str:
        with self._lock:
            self._check_prior_exchange_modality_gap(timestamp_utc_ms)
            self.exchange_index += 1
            if prompt_note:
                self._update_directives_from_principal_text(prompt_note)
            return self.current_exchange_id

    def _check_prior_exchange_modality_gap(self, ts_ms: Optional[int] = None) -> None:
        if self._store is None or not self._exchange_modalities:
            return
        ex_id = self.current_exchange_id
        mods = self._exchange_modalities.get(ex_id) or {}
        has_gen, has_tts = ("generated_text" in mods), ("tts_output" in mods)
        if has_gen != has_tts and (has_gen or has_tts):
            now_ms = int(time.time() * 1000) if ts_ms is None else int(ts_ms)
            missing = "tts_output" if has_gen else "generated_text"
            self._store.append_event(
                source_layer="manual_annotation",
                event_type="modality_ordering_anomaly",
                exchange_id=ex_id,
                timestamp_utc_ms=now_ms,
                stream_offset_ms=self._compute_stream_offset_ms(now_ms),
                payload={
                    "anomaly": "SINGLE_MODALITY_OMISSION",
                    "present_modality": "generated_text" if has_gen else "tts_output",
                    "missing_modality": missing,
                    "artifacts": [{"artifact_type": "MODALITY_OMISSION_ANOMALY", "missing_modality": missing}],
                },
            )

    def _update_directives_from_principal_text(self, text: str) -> None:
        clean = str(text or "").strip()
        if not clean:
            return
        low = clean.lower()
        if "o2ing_hold_silence" in low or (len(clean.split()) <= 4 and _SILENCE_DIRECTIVE_RE.search(clean)):
            self.silence_directive_active = True
        else:
            self.silence_directive_active = False

        m_lit = _LITERAL_CHAR_PROMPT_RE.search(clean)
        if m_lit:
            self.literal_target_requested = m_lit.group(1)
            self._correction_contract_target = m_lit.group(1)
        elif "say 0102" in low or "preserve 0102" in low or "not 012" in low or "not o1o2" in low:
            self._correction_contract_target = "0102"
            self.literal_target_requested = None
        else:
            self.literal_target_requested = None

    def _check_segment_ordering(self, layer: str, ts_ms: int) -> bool:
        prev = self._last_segment_ts_by_layer.get(layer)
        self._last_segment_ts_by_layer[layer] = max(ts_ms, prev or ts_ms)
        return bool(prev is not None and ts_ms < prev)

    def ingest_marker_or_command_text(
        self,
        text: str,
        *,
        source: str = "livechat",
        is_authorized: bool = True,
        timestamp_utc_ms: Optional[int] = None,
    ) -> Optional[Dict[str, Any]]:
        from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
            evaluate_o2ing_sidecar_flags_live,
        )

        clean = str(text or "").strip()
        if not clean:
            return None
        _non_ws, flags = evaluate_o2ing_sidecar_flags_live(clean, context_flags=0)
        ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)

        if is_authorized and (flags & 1):
            return self.start_session(trigger=f"{source}:O2ING_START", timestamp_utc_ms=ts_ms)
        if is_authorized and (flags & 2):
            return self.stop_session(trigger=f"{source}:O2ING_END", timestamp_utc_ms=ts_ms) if self.state == STATE_ARMED_ACTIVE_CAPTURE else None
        if self.state != STATE_ARMED_ACTIVE_CAPTURE or self._store is None:
            return None
        if is_authorized and ((flags & 4) or (flags & 8)):
            self._update_directives_from_principal_text(clean)
            m_type = "O2ING_HOLD_SILENCE" if (flags & 8) else "O2ING_TRIAL_PROMPT"
            return self._store.append_event(
                source_layer="manual_annotation",
                event_type=m_type,
                exchange_id=self.current_exchange_id,
                timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms),
                payload={"marker": m_type, "source": source, "silence_directive_active": self.silence_directive_active},
            )
        return None

    def record_spoken_input(
        self,
        *,
        samples_f32_16k: Optional[np.ndarray] = None,
        raw_transcription: Optional[str] = None,
        audio_source: str = "dedicated_microphone",
        confidence: Optional[float] = None,
        timestamp_utc_ms: Optional[int] = None,
        segment_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active; call start_session first")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            conf, payload = build_spoken_input_payload(
                self, ts_ms=ts_ms, samples_f32_16k=samples_f32_16k, raw_transcription=raw_transcription,
                audio_source=audio_source, confidence=confidence, segment_id=segment_id,
            )
            return self._store.append_event(
                source_layer="spoken_input", event_type="spoken_input_segment",
                exchange_id=self.current_exchange_id, confidence=conf,
                timestamp_utc_ms=ts_ms, stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload=payload,
            )

    def record_stt_output(
        self,
        *,
        raw_transcription: str,
        reference_spoken_text: Optional[str] = None,
        audio_source: str = "platform_ui_stt",
        confidence: float = 0.95,
        timestamp_utc_ms: Optional[int] = None,
        segment_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            seg_id = str(segment_id or f"seg_stt_{uuid.uuid4().hex[:8]}")
            out_of_order = self._check_segment_ordering("stt_output", ts_ms)
            arts = detect_glyph_and_layer_artifacts(
                raw_transcription, reference_text=reference_spoken_text,
                source_layer="stt_output", confidence=confidence,
            )
            if out_of_order:
                arts.append({"artifact_type": "SEGMENT_ORDERING_ERROR", "source_layer": "stt_output"})
            digest = hashlib.sha256(str(raw_transcription).strip().encode("utf-8")).hexdigest()[:16]
            self._live_turn_digests[f"{self.current_exchange_id}:stt"] = digest
            return self._store.append_event(
                source_layer="stt_output", event_type="platform_stt_segment",
                exchange_id=self.current_exchange_id, confidence=confidence,
                timestamp_utc_ms=ts_ms, stream_offset_ms=self._compute_stream_offset_ms(ts_ms),
                payload={
                    "segment_id": seg_id, "audio_source": audio_source, "raw_transcription": raw_transcription,
                    "reference_spoken_text": reference_spoken_text, "turn_digest_16": digest, "artifacts": arts,
                },
            )

    def record_generated_text(
        self,
        *,
        raw_stream_text: str,
        rendered_display_text: Optional[str] = None,
        reference_expected_text: Optional[str] = None,
        timestamp_utc_ms: Optional[int] = None,
        turn_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            payload = build_generated_text_payload(
                self, ts_ms=ts_ms, raw_stream_text=raw_stream_text,
                rendered_display_text=rendered_display_text,
                reference_expected_text=reference_expected_text, turn_id=turn_id,
            )
            return self._store.append_event(
                source_layer="generated_text", event_type="assistant_generated_text",
                exchange_id=self.current_exchange_id, timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload=payload,
            )

    def record_tts_output(
        self,
        *,
        samples_f32_16k: Optional[np.ndarray] = None,
        raw_transcription: Optional[str] = None,
        reference_generated_text: Optional[str] = None,
        audio_source: str = "wasapi_speaker_loopback",
        degraded_acoustic_fallback: bool = False,
        confidence: Optional[float] = None,
        barge_in_interrupted: bool = False,
        timestamp_utc_ms: Optional[int] = None,
        segment_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            conf, payload = build_tts_output_payload(
                self, ts_ms=ts_ms, samples_f32_16k=samples_f32_16k, raw_transcription=raw_transcription,
                reference_generated_text=reference_generated_text, audio_source=audio_source,
                degraded_acoustic_fallback=degraded_acoustic_fallback, confidence=confidence,
                barge_in_interrupted=barge_in_interrupted, segment_id=segment_id,
            )
            return self._store.append_event(
                source_layer="tts_output", event_type="tts_loopback_segment",
                exchange_id=self.current_exchange_id, confidence=conf,
                timestamp_utc_ms=ts_ms, stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload=payload,
            )

    def record_history_persistence(self, *, persisted_turns: Dict[str, str], timestamp_utc_ms: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            ev_type, payload = build_history_persistence_payload(self, persisted_turns)
            return self._store.append_event(
                source_layer="history_persistence", event_type=ev_type,
                exchange_id=self.current_exchange_id, timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload=payload,
            )

    def record_network_telemetry(self, payload: Dict[str, Any], *, timestamp_utc_ms: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            return self._store.append_event(
                source_layer="network_telemetry", event_type="network_telemetry_sample",
                exchange_id=self.current_exchange_id, timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload=payload,
            )

    def record_device_telemetry(self, payload: Dict[str, Any], *, timestamp_utc_ms: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            enriched = dict(payload)
            if "gpu_vram" not in enriched:
                enriched["gpu_vram"] = query_nvidia_gpu_vram_mib()
            if self._audio_worker is not None:
                enriched["sidecar_ring_fill_pct"] = self._audio_worker.ring_fill_pct
                enriched["sidecar_dropped_frames"] = self._audio_worker.dropped_frames
            return self._store.append_event(
                source_layer="device_telemetry", event_type="device_telemetry_sample",
                exchange_id=self.current_exchange_id, timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload=enriched,
            )

    def record_manual_annotation(self, note: str, *, marker: str = "MANUAL_NOTE", timestamp_utc_ms: Optional[int] = None) -> Dict[str, Any]:
        with self._lock:
            if self._store is None:
                raise RuntimeError("Sidecar session not active")
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            return self._store.append_event(
                source_layer="manual_annotation", event_type=marker,
                exchange_id=self.current_exchange_id, timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms), payload={"marker": marker, "note": note},
            )

    def drain_live_audio_ring_once(self) -> int:
        with self._lock:
            if self.state != STATE_ARMED_ACTIVE_CAPTURE or self._audio_worker is None or self._store is None:
                return 0
            segs = self._audio_worker.drain_segments(max_items=6)
        for seg in segs:
            # Skip silent idle frames (< -72 dBFS) unless they contain dropouts or non-lexical bursts
            if seg.rms_dbfs <= -72.0 and not seg.non_lexical_burst and seg.clipping_count == 0 and self._capture_provider is None:
                continue
            if seg.bus == "input_microphone":
                self.record_spoken_input(
                    samples_f32_16k=seg.samples_f32_16k,
                    audio_source=f"{seg.source_kind}:{seg.device_name}",
                    timestamp_utc_ms=seg.timestamp_utc_ms,
                )
            else:
                self.record_tts_output(
                    samples_f32_16k=seg.samples_f32_16k,
                    audio_source=f"{seg.source_kind}:{seg.device_name}",
                    degraded_acoustic_fallback=seg.degraded_acoustic_fallback,
                    timestamp_utc_ms=seg.timestamp_utc_ms,
                )
        return len(segs)

    def stop_session(
        self,
        *,
        trigger: str = "O2ING_END",
        timestamp_utc_ms: Optional[int] = None,
        internal_chat_turns: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            if self._store is None or self.session_id is None:
                self.state = STATE_DORMANT_SENTINEL
                return {"state": self.state, "sealed": False}
            self.state = STATE_POST_SESSION_AUDIT_SEAL
            ts_ms = int(time.time() * 1000) if timestamp_utc_ms is None else int(timestamp_utc_ms)
            if self._audio_worker is not None:
                self._audio_worker.stop()
                self.drain_live_audio_ring_once()
                self._audio_worker = None
            self._check_prior_exchange_modality_gap(ts_ms)
            self._store.append_event(
                source_layer="manual_annotation", event_type="O2ING_END",
                exchange_id=self.current_exchange_id, timestamp_utc_ms=ts_ms,
                stream_offset_ms=self._compute_stream_offset_ms(ts_ms),
                payload={"marker": "O2ING_END", "trigger": trigger},
            )
            events, integrity, session_dir, sid = self._store.list_events(), self._store.verify_integrity(), self._store.session_dir, self.session_id
            audit = build_session_audit_report(
                session_id=sid, events=events, integrity=integrity,
                live_status={"session_id": sid, "state_after_seal": STATE_DORMANT_SENTINEL, "video_id": self.live_video_id, "end_trigger": trigger, "session_dir": str(session_dir)},
                windows_ms=self.windows_ms, internal_chat_turns=internal_chat_turns,
            )
            j_path, m_path = write_after_live_audit_files(session_dir, audit)
            self._last_audit_report, self._last_audit_paths = audit, (j_path, m_path)
            self._store.close()
            self._store = None
            self.stt_worker.unload()
            self.state = STATE_DORMANT_SENTINEL
            return {"session_id": sid, "state": self.state, "sealed": True, "audit_json_path": str(j_path), "audit_markdown_path": str(m_path), "audit_report": audit}

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "state": self.state, "session_id": self.session_id, "exchange_id": self.current_exchange_id,
                "event_count": self._store.event_count if self._store is not None else 0,
                "tail_sha256": self._store.tail_sha256 if self._store is not None else None,
                "silence_directive_active": self.silence_directive_active,
                "ring_dropped_frames": self._audio_worker.dropped_frames if self._audio_worker is not None else 0,
                "last_audit_json": str(self._last_audit_paths[0]) if self._last_audit_paths else None,
            }
