# -*- coding: utf-8 -*-
"""Dual-Bus Non-Blocking Audio Capture & Acoustic Feature Extractor (`O2ING-SIGNAL-ARTIFACT-20261227#S04`).

Captures channel-separated Output (`tts_output`) and Input (`spoken_input`) buses only while an
`O2ing` session is armed, using bounded ring buffers (`dropped_frames` recorded on backpressure)
so the live YouTube daemon's `asyncio` loop is never blocked.

Output Bus Priority Order:
  1. `wasapi_speaker_loopback` (native Windows Core Audio `IAudioClient` `AUDCLNT_STREAMFLAGS_LOOPBACK` or `soundcard`)
  2. `system_audio_monitor` (virtual cable / Stereo Mix / What U Hear via `winmm`)
  3. `explicit_session_endpoint` (`YT_O2ING_OUTPUT_DEVICE`)
  4. `microphone_degraded_fallback` (tagged `degraded_acoustic_fallback: True` — blocks waveform TTS claims)

WSP Compliance:
  - WSP 62: Modular file <= 500 lines.
  - WSP 71: Local-only immutable `.flac`/`.wav` chunk storage under `.data/o2ing_sidecar/<session_id>/audio/`.
"""

from __future__ import annotations

from collections import deque
import ctypes
from ctypes import wintypes
from dataclasses import dataclass
import hashlib
import math
import os
from pathlib import Path
import sys
import threading
import time
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple
import wave

import numpy as np


@dataclass
class CapturedAudioSegment:
    bus: str  # "output_loopback" | "input_microphone"
    source_kind: str  # "wasapi_speaker_loopback" | "system_audio_monitor" | "explicit_session_endpoint" | "microphone_degraded_fallback" | "dedicated_microphone"
    device_name: str
    backend: str
    degraded_acoustic_fallback: bool
    sample_rate_hz: int
    channels: int
    bit_depth: int
    timestamp_utc_ms: int
    monotonic_ns: int
    duration_ms: int
    samples_f32_16k: np.ndarray
    audio_file_path: Optional[str]
    audio_sha256: str
    rms_dbfs: float
    peak_dbfs: float
    leading_silence_ms: int
    trailing_silence_ms: int
    f0_hz_median: float
    spectral_centroid_hz: float
    clipping_count: int
    dropout_count: int
    non_lexical_burst: bool
    buffer_underruns: int


def compute_acoustic_features(samples_16k: np.ndarray, sample_rate_hz: int = 16000) -> Dict[str, Any]:
    """Deterministic acoustic feature extraction on mono float32 [-1, 1] PCM."""
    arr = np.asarray(samples_16k, dtype=np.float32).reshape(-1)
    n = int(arr.size)
    if n == 0:
        return {"rms_dbfs": -120.0, "peak_dbfs": -120.0, "leading_silence_ms": 0, "trailing_silence_ms": 0, "f0_hz_median": 0.0, "spectral_centroid_hz": 0.0, "clipping_count": 0, "dropout_count": 0, "non_lexical_burst": False}
    rms, peak = float(np.sqrt(np.mean(np.square(arr)))), float(np.max(np.abs(arr)))
    rms_db, peak_db = round(20.0 * math.log10(max(rms, 1e-6)), 2), round(20.0 * math.log10(max(peak, 1e-6)), 2)
    clipping = int(np.sum(np.abs(arr) >= 0.985))
    win = max(1, int(sample_rate_hz * 0.02))
    n_frames = n // win
    if n_frames <= 0:
        return {"rms_dbfs": rms_db, "peak_dbfs": peak_db, "leading_silence_ms": 0, "trailing_silence_ms": 0, "f0_hz_median": 0.0, "spectral_centroid_hz": 0.0, "clipping_count": clipping, "dropout_count": 0, "non_lexical_burst": False}
    framed = arr[: n_frames * win].reshape(n_frames, win)
    frame_rms = np.sqrt(np.mean(np.square(framed), axis=1))
    active_thresh = 0.012
    active_idx = np.where(frame_rms >= active_thresh)[0]

    if active_idx.size == 0:
        lead_ms = int(round((n / sample_rate_hz) * 1000.0))
        trail_ms = lead_ms
        dropouts = 0
    else:
        first_act = int(active_idx[0])
        last_act = int(active_idx[-1])
        lead_ms = first_act * 20
        trail_ms = max(0, (n_frames - 1 - last_act) * 20)
        # Count internal zero/near-zero frame dropouts inside an active speech span
        interior = frame_rms[first_act : last_act + 1]
        dropouts = int(np.sum(interior < 0.0015))

    # Spectral centroid + median F0 across voiced frames
    f0_vals: List[float] = []
    centroids: List[float] = []
    freqs = np.fft.rfftfreq(win, d=1.0 / sample_rate_hz)
    min_lag = max(1, int(sample_rate_hz / 420.0))
    max_lag = min(win - 2, int(sample_rate_hz / 75.0))
    aperiodic_active = 0

    for idx in active_idx[:60]:
        fr = framed[int(idx)]
        mag = np.abs(np.fft.rfft(fr * np.hanning(win)))
        mag_sum = float(np.sum(mag))
        if mag_sum > 1e-6:
            centroids.append(float(np.sum(freqs * mag) / mag_sum))
        fr_c = fr - float(np.mean(fr))
        denom = float(np.dot(fr_c, fr_c))
        if denom > 1e-6 and max_lag > min_lag:
            ac = np.correlate(fr_c, fr_c, mode="full")[win - 1 :]
            seg = ac[min_lag : max_lag + 1]
            best_rel = int(np.argmax(seg))
            peak_corr = float(seg[best_rel] / denom)
            if peak_corr >= 0.35:
                f0_vals.append(float(sample_rate_hz / (min_lag + best_rel)))
            else:
                aperiodic_active += 1

    f0_med = round(float(np.median(f0_vals)), 2) if f0_vals else 0.0
    cent_med = round(float(np.median(centroids)), 2) if centroids else 0.0
    # Breath/sigh/click non-lexical candidate: short active burst (< 1.1s) dominated by high-centroid aperiodic energy
    non_lex = bool(
        0 < active_idx.size <= 55
        and aperiodic_active >= max(2, int(active_idx.size * 0.6))
        and cent_med >= 1400.0
        and rms_db >= -38.0
    )

    return {
        "rms_dbfs": rms_db,
        "peak_dbfs": peak_db,
        "leading_silence_ms": int(lead_ms),
        "trailing_silence_ms": int(trail_ms),
        "f0_hz_median": f0_med,
        "spectral_centroid_hz": cent_med,
        "clipping_count": clipping,
        "dropout_count": dropouts,
        "non_lexical_burst": non_lex,
    }


def compute_cross_bus_bleed(output_16k: np.ndarray, input_16k: np.ndarray) -> float:
    """Normalized zero-mean cross-correlation [0.0, 1.0] detecting speaker->mic acoustic bleed."""
    a = np.asarray(output_16k, dtype=np.float32).reshape(-1)
    b = np.asarray(input_16k, dtype=np.float32).reshape(-1)
    m = min(int(a.size), int(b.size), 16000)
    if m < 400:
        return 0.0
    a = a[:m] - float(np.mean(a[:m]))
    b = b[:m] - float(np.mean(b[:m]))
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na < 1e-5 or nb < 1e-5:
        return 0.0
    # Check +/- 25ms lag window via FFT cross-correlation
    nfft = 1 << (2 * m - 1).bit_length()
    cc = np.fft.irfft(np.fft.rfft(a, nfft) * np.conj(np.fft.rfft(b, nfft)), nfft)
    max_lag = min(400, m - 1)
    windowed = np.concatenate([cc[-max_lag:], cc[: max_lag + 1]])
    return round(min(1.0, max(0.0, float(np.max(np.abs(windowed)) / (na * nb)))), 4)


def persist_audio_chunk_immutable(
    audio_dir: Path,
    prefix: str,
    samples_16k: np.ndarray,
    sample_rate_hz: int = 16000,
) -> Tuple[str, str]:
    """Write immutable PCM16 `.flac` (via `soundfile`) or `.wav` chunk and return `(path, sha256)`."""
    audio_dir.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(np.asarray(samples_16k, dtype=np.float32).reshape(-1), -1.0, 1.0)
    pcm16 = (clipped * 32767.0).astype(np.int16)

    out_path: Path
    try:
        import soundfile as sf  # type: ignore

        out_path = audio_dir / f"{prefix}.flac"
        if not out_path.exists():
            sf.write(str(out_path), pcm16, sample_rate_hz, format="FLAC", subtype="PCM_16")
    except Exception:
        out_path = audio_dir / f"{prefix}.wav"
        if not out_path.exists():
            with wave.open(str(out_path), "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate_hz)
                wf.writeframes(pcm16.tobytes())

    digest = hashlib.sha256(out_path.read_bytes()).hexdigest()
    return (str(out_path), digest)


def _downsample_to_16k_mono(raw_frames: np.ndarray, src_rate: int, channels: int) -> np.ndarray:
    arr = np.asarray(raw_frames, dtype=np.float32)
    if channels > 1 and arr.size >= channels:
        usable = (arr.size // channels) * channels
        arr = arr[:usable].reshape(-1, channels).mean(axis=1)
    else:
        arr = arr.reshape(-1)
    if src_rate == 16000 or arr.size == 0:
        return arr.astype(np.float32)
    if src_rate == 48000 and arr.size >= 3:
        usable = (arr.size // 3) * 3
        return arr[:usable].reshape(-1, 3).mean(axis=1).astype(np.float32)
    target_len = max(1, int(round(arr.size * (16000.0 / float(src_rate)))))
    x_old = np.linspace(0.0, 1.0, num=arr.size, endpoint=False)
    x_new = np.linspace(0.0, 1.0, num=target_len, endpoint=False)
    return np.interp(x_new, x_old, arr).astype(np.float32)


def enumerate_winmm_devices() -> Tuple[List[Tuple[int, str, int]], List[Tuple[int, str, int]]]:
    """Return `(capture_devices, render_devices)` as `[(index, name, channels), ...]` on Windows."""
    if not sys.platform.startswith("win"):
        return ([], [])
    try:
        winmm = ctypes.windll.winmm

        class _INCAPS(ctypes.Structure):
            _fields_ = [
                ("wMid", wintypes.WORD), ("wPid", wintypes.WORD), ("vDriverVersion", wintypes.UINT),
                ("szPname", wintypes.WCHAR * 32), ("dwFormats", wintypes.DWORD),
                ("wChannels", wintypes.WORD), ("wReserved1", wintypes.WORD),
            ]

        class _OUTCAPS(ctypes.Structure):
            _fields_ = [
                ("wMid", wintypes.WORD), ("wPid", wintypes.WORD), ("vDriverVersion", wintypes.UINT),
                ("szPname", wintypes.WCHAR * 32), ("dwFormats", wintypes.DWORD),
                ("wChannels", wintypes.WORD), ("wReserved1", wintypes.WORD), ("dwSupport", wintypes.DWORD),
            ]

        ins: List[Tuple[int, str, int]] = []
        for i in range(int(winmm.waveInGetNumDevs())):
            c = _INCAPS()
            if winmm.waveInGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == 0:
                ins.append((i, str(c.szPname).strip(), max(1, int(c.wChannels))))
        outs: List[Tuple[int, str, int]] = []
        for i in range(int(winmm.waveOutGetNumDevs())):
            c = _OUTCAPS()
            if winmm.waveOutGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c)) == 0:
                outs.append((i, str(c.szPname).strip(), max(1, int(c.wChannels))))
        return (ins, outs)
    except Exception:
        return ([], [])


def resolve_output_capture_plan(
    *,
    wasapi_loopback_available: Optional[bool] = None,
    capture_devices: Optional[List[Tuple[int, str, int]]] = None,
    render_devices: Optional[List[Tuple[int, str, int]]] = None,
    explicit_output_device: Optional[str] = None,
) -> Dict[str, Any]:
    """Resolve preferred `tts_output` capture source strictly following 1->2->3->4 priority order."""
    ins, outs = (capture_devices, render_devices) if capture_devices is not None and render_devices is not None else enumerate_winmm_devices()
    explicit = (explicit_output_device if explicit_output_device is not None else os.getenv("YT_O2ING_OUTPUT_DEVICE", "")).strip()

    wasapi_ok = wasapi_loopback_available
    if wasapi_ok is None:
        wasapi_ok = bool(sys.platform.startswith("win") and outs)

    if wasapi_ok:
        default_render = outs[0][1] if outs else "Windows Default Render Speaker"
        return {"available": True, "source_kind": "wasapi_speaker_loopback", "backend": "wasapi_shared_loopback", "device_name": default_render, "device_index": 0, "degraded_acoustic_fallback": False}

    monitor_tokens = ("cable output", "stereo mix", "what u hear", "loopback", "monitor", "virtual")
    for idx, name, _ch in ins:
        if any(tok in name.lower() for tok in monitor_tokens):
            return {"available": True, "source_kind": "system_audio_monitor", "backend": "winmm_pcm16", "device_name": name, "device_index": idx, "degraded_acoustic_fallback": False}

    if explicit:
        for idx, name, _ch in ins:
            if explicit.lower() in name.lower():
                return {"available": True, "source_kind": "explicit_session_endpoint", "backend": "winmm_pcm16", "device_name": name, "device_index": idx, "degraded_acoustic_fallback": False}

    if ins:
        return {"available": True, "source_kind": "microphone_degraded_fallback", "backend": "winmm_pcm16", "device_name": ins[0][1], "device_index": ins[0][0], "degraded_acoustic_fallback": True}

    return {"available": False, "source_kind": "none", "backend": "unavailable", "device_name": "none", "device_index": -1, "degraded_acoustic_fallback": True}


def _capture_wasapi_loopback_chunk_sync(duration_sec: float) -> Optional[Tuple[np.ndarray, int, int, int, int]]:
    """Capture one `duration_sec` chunk from Windows WASAPI default speaker loopback via `o2ing_dual_wasapi`."""
    from .o2ing_dual_wasapi import capture_wasapi_endpoint_sync

    got = capture_wasapi_endpoint_sync(data_flow=0, role=0, duration_sec=duration_sec)
    if got is None:
        return None
    mono16, _friendly, rate, ch, bits, discont = got
    return (mono16, rate, ch, bits, discont)


class O2ingDualBusRingWorker:
    """Bounded lock-free ring-buffer dual-bus audio worker active ONLY while an `O2ing` session is armed."""

    def __init__(
        self,
        *,
        audio_dir: Path,
        chunk_duration_sec: float = 3.0,
        ring_capacity: int = 24,
        capture_provider: Optional[Callable[[str, float], Optional[CapturedAudioSegment]]] = None,
    ) -> None:
        self.audio_dir = Path(audio_dir)
        self.chunk_duration_sec = max(0.5, float(chunk_duration_sec))
        self.ring_capacity = max(4, int(ring_capacity))
        self._provider = capture_provider
        self._ring: Deque[CapturedAudioSegment] = deque()
        self._dropped_frames: int = 0
        self._segments_captured: int = 0
        self._stop_evt = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self.output_plan: Dict[str, Any] = resolve_output_capture_plan()

    @property
    def dropped_frames(self) -> int:
        return self._dropped_frames

    @property
    def ring_fill_pct(self) -> float:
        return round((len(self._ring) / float(self.ring_capacity)) * 100.0, 1)

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._worker_loop, name="o2ing-wasapi-ring", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        if self._thread is not None and self._thread.is_alive():
            self._thread.join(timeout=self.chunk_duration_sec + 1.5)
        self._thread = None

    def push_segment(self, seg: CapturedAudioSegment) -> None:
        if len(self._ring) >= self.ring_capacity:
            self._ring.popleft()
            self._dropped_frames += 1
        self._ring.append(seg)
        self._segments_captured += 1

    def drain_segments(self, max_items: int = 8) -> List[CapturedAudioSegment]:
        out: List[CapturedAudioSegment] = []
        while self._ring and len(out) < max_items:
            out.append(self._ring.popleft())
        return out

    def _worker_loop(self) -> None:
        from .o2ing_dual_wasapi import capture_synchronized_dual_wasapi_pair

        idx = 0
        while not self._stop_evt.is_set():
            ts_ms = int(time.time() * 1000)
            mono_ns = int(time.monotonic_ns())
            if self._provider is not None:
                seg = self._provider("output_loopback", self.chunk_duration_sec)
                if seg is not None:
                    self.push_segment(seg)
                    idx += 1
                else:
                    self._stop_evt.wait(timeout=min(1.0, self.chunk_duration_sec))
                continue

            if self.output_plan.get("source_kind") == "wasapi_speaker_loopback":
                out_got, in_got = capture_synchronized_dual_wasapi_pair(self.chunk_duration_sec)
                pushed_any = False
                for bus_name, src_kind, got_item in (
                    ("output_loopback", "wasapi_speaker_loopback", out_got),
                    ("input_microphone", "dedicated_microphone", in_got),
                ):
                    if got_item is None:
                        continue
                    arr16, dev_friendly, rate, ch, bits, underruns = got_item
                    feats = compute_acoustic_features(arr16, 16000)
                    # Only write FLAC to disk when segment contains audible energy (> -72 dBFS) or every 20th heartbeat chunk
                    fpath, fsha = (None, "")
                    if feats["rms_dbfs"] > -72.0 or (idx % 20 == 0):
                        tag_prefix = "out" if bus_name == "output_loopback" else "mic"
                        fpath, fsha = persist_audio_chunk_immutable(
                            self.audio_dir, f"{tag_prefix}_{idx:05d}_{ts_ms}", arr16, 16000
                        )
                    self.push_segment(
                        CapturedAudioSegment(
                            bus=bus_name,
                            source_kind=src_kind,
                            device_name=dev_friendly,
                            backend="wasapi_shared_loopback" if bus_name == "output_loopback" else "wasapi_shared_capture",
                            degraded_acoustic_fallback=False,
                            sample_rate_hz=rate,
                            channels=ch,
                            bit_depth=bits,
                            timestamp_utc_ms=ts_ms,
                            monotonic_ns=mono_ns,
                            duration_ms=int(round(len(arr16) / 16.0)),
                            samples_f32_16k=arr16,
                            audio_file_path=fpath,
                            audio_sha256=fsha,
                            rms_dbfs=feats["rms_dbfs"],
                            peak_dbfs=feats["peak_dbfs"],
                            leading_silence_ms=feats["leading_silence_ms"],
                            trailing_silence_ms=feats["trailing_silence_ms"],
                            f0_hz_median=feats["f0_hz_median"],
                            spectral_centroid_hz=feats["spectral_centroid_hz"],
                            clipping_count=feats["clipping_count"],
                            dropout_count=feats["dropout_count"],
                            non_lexical_burst=feats["non_lexical_burst"],
                            buffer_underruns=underruns,
                        )
                    )
                    pushed_any = True
                if pushed_any:
                    idx += 1
                    continue
            self._stop_evt.wait(timeout=min(1.0, self.chunk_duration_sec))
