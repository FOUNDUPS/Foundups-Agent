# -*- coding: utf-8 -*-
"""Layer Event Builders for 7-Layer O2ing Defensive Sidecar (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Keeps `o2ing_sidecar.py` and `o2ing_sidecar_layers.py` each strictly <= 500 lines (`WSP_62`)
while preserving strict layer separation (`spoken_input`, `stt_output`, `generated_text`,
`tts_output`, `history_persistence`).
"""

from __future__ import annotations

import hashlib
from typing import Any, Dict, List, Optional, Tuple
import uuid

import numpy as np

from .o2ing_audio_bus import compute_acoustic_features, persist_audio_chunk_immutable
from .o2ing_local_stt import detect_glyph_and_layer_artifacts

_DEFAULT_IN_FEATS = {
    "rms_dbfs": -24.0, "peak_dbfs": -6.0, "leading_silence_ms": 0, "trailing_silence_ms": 0,
    "f0_hz_median": 135.0, "spectral_centroid_hz": 950.0, "clipping_count": 0, "dropout_count": 0,
    "non_lexical_burst": False,
}
_DEFAULT_TTS_FEATS = {
    "rms_dbfs": -20.0, "peak_dbfs": -4.0, "leading_silence_ms": 0, "trailing_silence_ms": 0,
    "f0_hz_median": 185.0, "spectral_centroid_hz": 1250.0, "clipping_count": 0, "dropout_count": 0,
    "non_lexical_burst": False,
}


def build_spoken_input_payload(
    sidecar: Any,
    *,
    ts_ms: int,
    samples_f32_16k: Optional[np.ndarray],
    raw_transcription: Optional[str],
    audio_source: str,
    confidence: Optional[float],
    segment_id: Optional[str],
) -> Tuple[float, Dict[str, Any]]:
    seg_id = str(segment_id or f"seg_in_{uuid.uuid4().hex[:8]}")
    feats = compute_acoustic_features(samples_f32_16k, 16000) if samples_f32_16k is not None else dict(_DEFAULT_IN_FEATS)
    audio_path, audio_sha = (
        persist_audio_chunk_immutable(sidecar._store.audio_dir, f"{seg_id}_{ts_ms}", samples_f32_16k, 16000)
        if samples_f32_16k is not None
        else (None, None)
    )
    if raw_transcription is None and samples_f32_16k is not None:
        stt_res = sidecar.stt_worker.transcribe_pcm16k(samples_f32_16k, 16000)
        txt = stt_res["raw_transcription"]
        conf = float(stt_res["confidence"]) if confidence is None else float(confidence)
        norm_txt, word_ts = stt_res["normalized_text"], stt_res["word_timestamps"]
    else:
        txt = str(raw_transcription or "")
        conf = 0.98 if confidence is None else float(confidence)
        norm_txt, word_ts = txt, []

    sidecar._update_directives_from_principal_text(txt)
    out_of_order = sidecar._check_segment_ordering("spoken_input", ts_ms)
    arts = detect_glyph_and_layer_artifacts(
        txt, source_layer="spoken_input", confidence=conf,
        dropout_count=feats["dropout_count"], clipping_count=feats["clipping_count"],
        non_lexical_burst=feats["non_lexical_burst"],
    )
    if out_of_order:
        arts.append({"artifact_type": "SEGMENT_ORDERING_ERROR", "source_layer": "spoken_input"})
    return (
        conf,
        {
            "segment_id": seg_id, "audio_source": audio_source, "degraded_acoustic_fallback": False,
            "itn_enabled": False, "initial_prompt": None, "raw_transcription": txt,
            "raw_tokens": txt.split(), "normalized_text": norm_txt, "word_timestamps": word_ts,
            "audio_chunk_path": audio_path, "audio_sha256": audio_sha, **feats, "artifacts": arts,
        },
    )


def build_generated_text_payload(
    sidecar: Any,
    *,
    ts_ms: int,
    raw_stream_text: str,
    rendered_display_text: Optional[str],
    reference_expected_text: Optional[str],
    turn_id: Optional[str],
) -> Dict[str, Any]:
    disp = raw_stream_text if rendered_display_text is None else rendered_display_text
    tid = str(turn_id or f"{sidecar.current_exchange_id}_gen")
    arts = detect_glyph_and_layer_artifacts(
        disp,
        reference_text=reference_expected_text or sidecar._correction_contract_target,
        source_layer="generated_text",
        silence_directive_active=sidecar.silence_directive_active,
        literal_target=sidecar.literal_target_requested,
    )
    if raw_stream_text != disp:
        arts.append({"artifact_type": "STREAM_VS_RENDERED_DISPLAY_DIFF", "source_layer": "generated_text"})

    target = sidecar._correction_contract_target
    if target:
        is_exact_ok = (disp.strip() == target) if len(target) == 1 else (target in disp and not arts)
        if is_exact_ok:
            sidecar._correction_compliant_seen = True
        elif sidecar._correction_compliant_seen:
            arts.append({
                "artifact_type": "WITHIN_SESSION_CORRECTION_REGRESSION",
                "source_layer": "generated_text",
                "contract_target": target,
            })

    digest = hashlib.sha256(disp.strip().encode("utf-8")).hexdigest()[:16]
    sidecar._live_turn_digests[tid] = digest
    sidecar._exchange_modalities.setdefault(sidecar.current_exchange_id, {})["generated_text"] = ts_ms
    return {
        "turn_id": tid, "raw_stream_text": raw_stream_text, "rendered_display_text": disp,
        "turn_digest_16": digest, "silence_directive_active": sidecar.silence_directive_active,
        "literal_target_requested": sidecar.literal_target_requested, "artifacts": arts,
    }


def build_tts_output_payload(
    sidecar: Any,
    *,
    ts_ms: int,
    samples_f32_16k: Optional[np.ndarray],
    raw_transcription: Optional[str],
    reference_generated_text: Optional[str],
    audio_source: str,
    degraded_acoustic_fallback: bool,
    confidence: Optional[float],
    barge_in_interrupted: bool,
    segment_id: Optional[str],
) -> Tuple[float, Dict[str, Any]]:
    seg_id = str(segment_id or f"seg_tts_{uuid.uuid4().hex[:8]}")
    if audio_source == "microphone_degraded_fallback":
        degraded_acoustic_fallback = True
    feats = compute_acoustic_features(samples_f32_16k, 16000) if samples_f32_16k is not None else dict(_DEFAULT_TTS_FEATS)
    audio_path, audio_sha = (
        persist_audio_chunk_immutable(sidecar._store.audio_dir, f"{seg_id}_{ts_ms}", samples_f32_16k, 16000)
        if samples_f32_16k is not None
        else (None, None)
    )
    if raw_transcription is None and samples_f32_16k is not None:
        stt_res = sidecar.stt_worker.transcribe_pcm16k(samples_f32_16k, 16000)
        txt = stt_res["raw_transcription"]
        conf = float(stt_res["confidence"]) if confidence is None else float(confidence)
    else:
        txt = str(raw_transcription or "")
        conf = 0.96 if confidence is None else float(confidence)

    out_of_order = sidecar._check_segment_ordering("tts_output", ts_ms)
    eff_dropouts = 0 if degraded_acoustic_fallback else int(feats["dropout_count"])
    eff_clip = 0 if degraded_acoustic_fallback else int(feats["clipping_count"])
    arts = detect_glyph_and_layer_artifacts(
        txt,
        reference_text=reference_generated_text or sidecar._correction_contract_target,
        source_layer="tts_output", confidence=conf,
        silence_directive_active=sidecar.silence_directive_active,
        dropout_count=eff_dropouts, clipping_count=eff_clip,
        non_lexical_burst=bool(feats["non_lexical_burst"]),
        prior_f0_hz=sidecar._last_tts_f0_hz, current_f0_hz=float(feats["f0_hz_median"]),
        prior_centroid_hz=sidecar._last_tts_centroid_hz, current_centroid_hz=float(feats["spectral_centroid_hz"]),
    )
    if float(feats["f0_hz_median"]) > 50.0:
        sidecar._last_tts_f0_hz = float(feats["f0_hz_median"])
    if float(feats["spectral_centroid_hz"]) > 200.0:
        sidecar._last_tts_centroid_hz = float(feats["spectral_centroid_hz"])
    if barge_in_interrupted:
        arts.append({"artifact_type": "TTS_INTERRUPTION", "source_layer": "tts_output"})
    if out_of_order:
        arts.append({"artifact_type": "SEGMENT_ORDERING_ERROR", "source_layer": "tts_output"})

    ex_mods = sidecar._exchange_modalities.setdefault(sidecar.current_exchange_id, {})
    ex_mods["tts_output"] = ts_ms
    if "generated_text" in ex_mods and abs(ts_ms - ex_mods["generated_text"]) >= 3500:
        arts.append({"artifact_type": "ABNORMAL_DISPLAY_TO_SPEECH_LAG", "lag_ms": ts_ms - ex_mods["generated_text"]})

    return (
        conf,
        {
            "segment_id": seg_id, "audio_source": audio_source,
            "degraded_acoustic_fallback": degraded_acoustic_fallback,
            "itn_enabled": False, "initial_prompt": None, "raw_transcription": txt,
            "reference_generated_text": reference_generated_text,
            "barge_in_interrupted": barge_in_interrupted,
            "audio_chunk_path": audio_path, "audio_sha256": audio_sha, **feats, "artifacts": arts,
        },
    )


def build_history_persistence_payload(
    sidecar: Any,
    persisted_turns: Dict[str, str],
) -> Tuple[str, Dict[str, Any]]:
    persisted_digests = {
        str(tid): hashlib.sha256(str(txt).strip().encode("utf-8")).hexdigest()[:16]
        for tid, txt in persisted_turns.items()
    }
    missing_or_altered: List[Dict[str, str]] = []
    for live_tid, live_dig in sidecar._live_turn_digests.items():
        if live_tid.endswith(":stt"):
            continue
        if live_tid not in persisted_digests:
            missing_or_altered.append({"turn_id": live_tid, "discontinuity": "OMITTED_AFTER_RELOAD"})
        elif persisted_digests[live_tid] != live_dig:
            missing_or_altered.append({"turn_id": live_tid, "discontinuity": "DIGEST_ALTERED_AFTER_RELOAD"})

    arts = [
        {"artifact_type": "HISTORY_DISCONTINUITY", "source_layer": "history_persistence", **m}
        for m in missing_or_altered
    ]
    ev_type = "history_discontinuity" if arts else "history_persistence_snapshot"
    return (
        ev_type,
        {
            "persisted_turn_count": len(persisted_digests),
            "persisted_turn_digests": persisted_digests,
            "discontinuities": missing_or_altered,
            "artifacts": arts,
        },
    )
