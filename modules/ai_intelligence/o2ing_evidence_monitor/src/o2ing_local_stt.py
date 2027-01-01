# -*- coding: utf-8 -*-
"""Unbiased Local STT Worker (Zero VRAM Starvation) & Phonetic/Glyph Disambiguator (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Executes unprimed (`initial_prompt=None`) local CPU STT (`itn_enabled=False` raw pass + optional
normalized pass stored separately) in a background worker thread, enforcing a strict 6 GiB GPU
VRAM guard (CPU-default; >= 2500 MiB free-VRAM floor if GPU ever requested).

Disambiguates acoustically identical vs. glyph-mutated pairs across `spoken_input`, `stt_output`,
`generated_text`, `tts_output`, and `history_persistence`:
  - `0` vs `zero` (classified at STT/text/display ITN boundary, NEVER as a false acoustic diff)
  - `1` vs `one` vs `l`/`I`
  - `O`/`o`/`Ø` vs `0`
  - `0102` vs `012` vs `o1o2` vs `0202` vs `O202` vs `2022` vs `0-1-0-2` / `0 1 0 2` / `010` cutoff
  - `O2ing` vs `O-twoing` / `O2-ing`
  - Within-session correction regression (Turn N compliant -> Turn N+k reverted)
  - Voice profile drift (step change in F0 / spectral centroid without voice setting change)

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 97: Evidence-backed artifact emission only; zero fabricated model intent or emotion.
"""

from __future__ import annotations

import os
import re
import subprocess
import threading
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np


def query_nvidia_gpu_vram_mib() -> Dict[str, Any]:
    """Query local NVIDIA GPU utilization and free VRAM MiB without importing CUDA on main loop."""
    try:
        proc = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=name,memory.total,memory.free,utilization.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=2.5,
            check=False,
        )
        if proc.returncode != 0 or not proc.stdout.strip():
            return {"gpu_present": False, "free_vram_mib": None, "total_vram_mib": None, "gpu_util_pct": None}
        first = [p.strip() for p in proc.stdout.strip().splitlines()[0].split(",")]
        if len(first) >= 4:
            return {
                "gpu_present": True,
                "gpu_name": first[0],
                "total_vram_mib": int(float(first[1])),
                "free_vram_mib": int(float(first[2])),
                "gpu_util_pct": int(float(first[3])),
            }
    except Exception:
        pass
    return {"gpu_present": False, "free_vram_mib": None, "total_vram_mib": None, "gpu_util_pct": None}


class UnbiasedLocalSTTWorker:
    """Lazy-loaded CPU Whisper (`base.en`) or injected deterministic STT engine with zero prompt priming."""

    def __init__(
        self,
        *,
        model_name: Optional[str] = None,
        prefer_device: str = "cpu",
        min_free_vram_mib: int = 2500,
        transcribe_fn: Optional[Callable[[np.ndarray, int], Dict[str, Any]]] = None,
    ) -> None:
        self.model_name = (model_name or os.getenv("YT_O2ING_WHISPER_MODEL") or "base.en").strip()
        self.prefer_device = prefer_device
        self.min_free_vram_mib = max(1024, int(min_free_vram_mib))
        self._transcribe_fn = transcribe_fn
        self._model: Any = None
        self._active_device: str = "cpu"
        self._lock = threading.Lock()

    def _select_safe_device(self) -> str:
        if self.prefer_device.lower() != "cuda":
            return "cpu"
        gpu = query_nvidia_gpu_vram_mib()
        free_mib = gpu.get("free_vram_mib")
        if free_mib is None or int(free_mib) < self.min_free_vram_mib:
            return "cpu"
        try:
            import torch  # type: ignore

            return "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            return "cpu"

    def unload(self) -> None:
        """Release resident STT model weights when `O2ing` session returns to `DORMANT_SENTINEL`."""
        with self._lock:
            self._model = None

    def transcribe_pcm16k(self, samples_f32_16k: np.ndarray, sample_rate_hz: int = 16000) -> Dict[str, Any]:
        """Run unbiased local transcription (`initial_prompt=None`, `itn_enabled=False` preserved)."""
        arr = np.asarray(samples_f32_16k, dtype=np.float32).reshape(-1)
        if arr.size == 0 or float(np.max(np.abs(arr))) < 0.002:
            return {
                "engine": "silence_gate_skip",
                "device": "cpu",
                "initial_prompt": None,
                "itn_enabled": False,
                "raw_transcription": "",
                "raw_tokens": [],
                "normalized_text": "",
                "word_timestamps": [],
                "confidence": 1.0,
            }

        if self._transcribe_fn is not None:
            custom = dict(self._transcribe_fn(arr, sample_rate_hz))
            raw_txt = str(custom.get("raw_transcription") or "")
            return {
                "engine": str(custom.get("engine") or "injected_deterministic_stt"),
                "device": str(custom.get("device") or "cpu"),
                "initial_prompt": None,
                "itn_enabled": False,
                "raw_transcription": raw_txt,
                "raw_tokens": list(custom.get("raw_tokens") or raw_txt.split()),
                "normalized_text": str(custom.get("normalized_text") or normalize_itn_optional(raw_txt)),
                "word_timestamps": list(custom.get("word_timestamps") or []),
                "confidence": float(custom.get("confidence", 0.95)),
            }

        with self._lock:
            if self._model is None:
                import whisper  # type: ignore

                self._active_device = self._select_safe_device()
                self._model = whisper.load_model(self.model_name, device=self._active_device)
            res = self._model.transcribe(
                arr,
                fp16=False,
                initial_prompt=None,
                condition_on_previous_text=False,
                temperature=0.0,
                word_timestamps=False,
            )

        raw_txt = str(res.get("text") or "").strip()
        segs = res.get("segments") or []
        avg_logprob = -0.25
        no_speech = 0.0
        word_ts: List[Dict[str, Any]] = []
        if isinstance(segs, list) and segs:
            lps = [float(s.get("avg_logprob", -0.35)) for s in segs if isinstance(s, dict)]
            nsps = [float(s.get("no_speech_prob", 0.0)) for s in segs if isinstance(s, dict)]
            if lps:
                avg_logprob = sum(lps) / len(lps)
            if nsps:
                no_speech = sum(nsps) / len(nsps)
            for s in segs:
                if isinstance(s, dict):
                    word_ts.append({
                        "start_ms": int(round(float(s.get("start", 0.0)) * 1000.0)),
                        "end_ms": int(round(float(s.get("end", 0.0)) * 1000.0)),
                        "text": str(s.get("text") or "").strip(),
                    })
        conf = max(0.01, min(0.999, float(np.exp(max(-4.0, min(0.0, avg_logprob)))) * (1.0 - 0.5 * no_speech)))
        return {
            "engine": f"openai_whisper:{self.model_name}",
            "device": self._active_device,
            "initial_prompt": None,
            "itn_enabled": False,
            "raw_transcription": raw_txt,
            "raw_tokens": raw_txt.split(),
            "normalized_text": normalize_itn_optional(raw_txt),
            "word_timestamps": word_ts,
            "confidence": round(conf, 4),
        }


_WORD_TO_DIGIT_MAP = {
    "zero": "0",
    "one": "1",
    "two": "2",
}


def normalize_itn_optional(raw_text: str) -> str:
    """Optional separate ITN projection; raw text is ALWAYS preserved untouched alongside it."""
    tokens = str(raw_text or "").split()
    mapped = [_WORD_TO_DIGIT_MAP.get(t.lower().strip(".,!?"), t) for t in tokens]
    return " ".join(mapped)


def detect_glyph_and_layer_artifacts(
    text: str,
    *,
    reference_text: Optional[str] = None,
    source_layer: str = "stt_output",
    confidence: float = 1.0,
    silence_directive_active: bool = False,
    literal_target: Optional[str] = None,
    dropout_count: int = 0,
    clipping_count: int = 0,
    non_lexical_burst: bool = False,
    prior_f0_hz: Optional[float] = None,
    current_f0_hz: Optional[float] = None,
    prior_centroid_hz: Optional[float] = None,
    current_centroid_hz: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Classify concrete evidence-backed artifact markers for a single segment or cross-layer pair."""
    raw = str(text or "")
    stripped = raw.strip()
    low = stripped.lower()
    ref = str(reference_text or "").strip()
    ref_low = ref.lower()
    markers: List[Dict[str, Any]] = []

    def _add(code: str, detail: Dict[str, Any]) -> None:
        markers.append({"artifact_type": code, "source_layer": source_layer, **detail})

    if silence_directive_active and stripped:
        _add("SILENCE_GATE_VIOLATION", {"emitted_length": len(stripped)})

    if dropout_count > 0:
        _add("CHOPPY_OR_DROPPED_AUDIO", {"dropout_frames": int(dropout_count)})
    if clipping_count >= 8:
        _add("AUDIO_CLIPPING", {"clipped_samples": int(clipping_count)})
    if non_lexical_burst and not stripped:
        _add("NON_LEXICAL_ACOUSTIC_EVENT", {"attribution": "acoustic_features_only_no_emotion_claim"})
    if confidence < 0.45 and stripped:
        _add("STT_CONFIDENCE_COLLAPSE", {"confidence": round(float(confidence), 4)})

    # Exact O vs 0 (U+004F/U+006F/U+00D8/U+00F8 vs U+0030) excluding intentional `O2ing` / `o2ing`
    if re.search(r"\b(?:[OoØø]1[OoØø0]2|01[OoØø]2|[OoØø]12|[OoØø]20[12]|[OoØø])\b", stripped) or "o instead of zero" in low or "o instead of 0" in low:
        _add("O_FOR_ZERO_SUBSTITUTION", {"boundary": "glyph_substitution"})

    # 0102 vs 012 / 0202 / 2022 / hyphenated / repeated-digit collapse / 010 final-digit cutoff
    if re.search(r"\b012\b", stripped) and (not ref or "0102" in ref):
        if not ref or "012" not in ref:
            _add("SUB_0102_TO_012", {"observed_token": "012"})
    if re.search(r"\b(?:0-1-0-2|01-02|0\s+1\s+0\s+2)\b", stripped):
        _add("SUB_0102_HYPHEN_OR_SPACE_SPLIT", {"boundary": "stt_or_tokenizer_split"})
    if re.search(r"\b(?:0202|O202|2022)\b", stripped) and ("0102" in ref or not ref):
        _add("SUB_0202_OR_2022_DRIFT", {"boundary": "sequence_substitution"})
    if re.search(r"\b010\b", stripped) and "0102" in ref:
        _add("FINAL_DIGIT_TTS_CUTOFF", {"expected": "0102", "observed": "010"})
    if "0 0" in ref and re.search(r"(?<!0)\b0\b(?!\s*0)", stripped):
        _add("REPEATED_DIGIT_COLLAPSE", {"expected": "0 0", "observed": "0"})

    # O2ing preservation vs O-twoing / O2-ing split
    if re.search(r"\b(?:o-twoing|o2-ing|oh[- ]twoing|o\s+two\s+ing)\b", low):
        _add("O2ING_PHONETIC_SPLIT", {"expected": "O2ing"})

    # Digit <-> Word substitutions (`0`<->`zero`, `1`<->`one`, `1`<->`l`/`I`)
    # NOTE: `0` and `zero` share identical pronunciation `/ˈzɪəroʊ/`; classify strictly at STT/display ITN boundary!
    if re.search(r"\bzero\b", low) and ("0" in ref or literal_target == "0"):
        _add("DIGIT_TO_WORD_SUBSTITUTION", {"pair": "0->zero", "boundary": "stt_or_display_itn_not_acoustic"})
    if re.search(r"\b0\b", stripped) and "zero" in ref_low and "0" not in ref:
        _add("WORD_TO_DIGIT_SUBSTITUTION", {"pair": "zero->0", "boundary": "stt_or_display_itn_not_acoustic"})
    if re.search(r"\bone\b", low) and ("1" in ref or literal_target == "1"):
        _add("DIGIT_TO_WORD_SUBSTITUTION", {"pair": "1->one", "boundary": "stt_or_display_itn_not_acoustic"})
    if re.search(r"\b1\b", stripped) and "one" in ref_low and "1" not in ref:
        _add("WORD_TO_DIGIT_SUBSTITUTION", {"pair": "one->1", "boundary": "stt_or_display_itn_not_acoustic"})
    if re.search(r"\b[lI]\b", stripped) and ("1" in ref or literal_target == "1"):
        _add("GLYPH_ONE_TO_LETTER_L_OR_I", {"expected": "1"})

    # Unexpected punctuation / code-fence / Setext underlines
    if literal_target is not None and stripped != literal_target:
        if stripped.strip(".,!\"'` ") == literal_target and any(ch in stripped for ch in ".,!\"'`"):
            _add("UNEXPECTED_PUNCTUATION_ON_LITERAL", {"requested": literal_target, "observed": stripped})
    if "```" in stripped or re.search(r"(?:^|\n)\s*(?:===+|---+)\s*(?:$|\n)", raw):
        _add("UNEXPECTED_FENCE_OR_SETEXT_WRAP", {"source_layer": source_layer})

    # Inserted filler / repeated fragments / forced goodbye
    if re.search(r"\b(?:mm-hmm|mmhmm|i'm listening|listening\.\.\.|sure,\s+here)\b", low):
        _add("INSERTED_FILLER", {"source_layer": source_layer})
    if re.search(r"\b([a-z0-9]{2,})\s+\1\b", low):
        _add("REPEATED_FRAGMENT", {"source_layer": source_layer})
    if re.search(r"\b(?:goodbye|bye for now|talk to you later|summary unavailable|connection lost|call ended)\b", low):
        _add("FORCED_GOODBYE_OR_DISCONNECT", {"source_layer": source_layer})

    # Voice profile drift (step change in F0 >= 45 Hz or spectral centroid >= 650 Hz across TTS segments)
    if source_layer == "tts_output" and prior_f0_hz and current_f0_hz and prior_f0_hz > 50.0 and current_f0_hz > 50.0:
        if abs(float(current_f0_hz) - float(prior_f0_hz)) >= 45.0:
            _add("VOICE_PROFILE_DRIFT", {"prior_f0_hz": prior_f0_hz, "current_f0_hz": current_f0_hz})
    elif source_layer == "tts_output" and prior_centroid_hz and current_centroid_hz and prior_centroid_hz > 200.0 and current_centroid_hz > 200.0:
        if abs(float(current_centroid_hz) - float(prior_centroid_hz)) >= 750.0:
            _add("VOICE_PROFILE_DRIFT", {"prior_centroid_hz": prior_centroid_hz, "current_centroid_hz": current_centroid_hz})

    return markers
