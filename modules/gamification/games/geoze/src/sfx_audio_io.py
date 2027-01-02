# -*- coding: utf-8 -*-
"""PCM16 WAV Materialization, Volume Scaling & Loopback OBS Input Probe for `GEOZE` (`WSP 62`)."""

from __future__ import annotations

import array
import io
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import threading
import time
from typing import Dict, Optional, Tuple
import wave

CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_OBS_PROBE_CACHE: Dict[str, Tuple[float, bool]] = {}
_OBS_PROBE_TTL_SEC = 12.0
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def default_windows_wav_player(wav_path: Path) -> bool:
    if sys.platform != "win32":
        return False
    import winsound

    winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_NODEFAULT)
    return True


def default_windows_wav_canceller() -> None:
    if sys.platform != "win32":
        return
    try:
        import winsound

        winsound.PlaySound(None, winsound.SND_PURGE)
    except Exception:
        pass


def scale_pcm16_wav_bytes(src_wav_bytes: bytes, volume: float) -> bytes:
    gain = max(0.0, min(1.0, float(volume)))
    if gain >= 0.995:
        return src_wav_bytes
    with wave.open(io.BytesIO(src_wav_bytes), "rb") as rf:
        nch, sw, fr, raw = rf.getnchannels(), rf.getsampwidth(), rf.getframerate(), rf.readframes(rf.getnframes())
    if sw != 2:
        return src_wav_bytes
    samples = array.array("h")
    samples.frombytes(raw)
    if sys.byteorder != "little":
        samples.byteswap()
    for i in range(len(samples)):
        samples[i] = max(-32767, min(32767, int(samples[i] * gain)))
    if sys.byteorder != "little":
        samples.byteswap()
    out = io.BytesIO()
    with wave.open(out, "wb") as wf:
        wf.setnchannels(nch)
        wf.setsampwidth(2)
        wf.setframerate(fr)
        wf.writeframes(samples.tobytes())
    return out.getvalue()


def build_fallback_foley_wav_bytes(cue_id: str, volume: float, sample_rate: int = 24000) -> bytes:
    gain = max(0.02, min(1.0, float(volume))) * 0.45
    seed = sum((idx + 1) * ord(ch) for idx, ch in enumerate(cue_id))
    base_hz, n_samples, frames = 220.0 + float(seed % 440), int(sample_rate * 0.14), bytearray()
    for i in range(n_samples):
        prog = i / max(1, n_samples)
        env = math.exp(-5.0 * prog) * min(1.0, i / (0.005 * sample_rate + 1))
        val = math.sin(2.0 * math.pi * (base_hz + 60.0 * (1.0 - prog)) * (i / sample_rate)) * env * gain
        frames.extend(struct.pack("<h", max(-32767, min(32767, int(val * 32767)))))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))
    return buf.getvalue()


def materialize_scaled_wav(
    cache_root: Path, assets_dir: Path, cue_id: str, volume: float, wav_dir_override: Optional[Path] = None,
) -> Path:
    cache_dir = cache_root / "wav_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    vol_bucket = max(1, min(100, int(round(volume * 100))))
    scaled_path = cache_dir / f"{cue_id}_v{vol_bucket:03d}.wav"
    if scaled_path.is_file() and scaled_path.stat().st_size > 44:
        return scaled_path
    base_wav = cache_dir / f"{cue_id}_base.wav"
    if not (base_wav.is_file() and base_wav.stat().st_size > 44):
        env_wav = os.getenv("GEOZE_SFX_WAV_DIR", "").strip()
        wav_src = wav_dir_override or (Path(env_wav) if env_wav else None)
        if wav_src is not None and (wav_src / f"{cue_id}.wav").is_file():
            shutil.copyfile(wav_src / f"{cue_id}.wav", base_wav)
        else:
            mp3_path, ffmpeg_bin, decoded = assets_dir / "web" / f"{cue_id}.mp3", shutil.which("ffmpeg"), False
            if ffmpeg_bin and mp3_path.is_file():
                tmp_wav = cache_dir / f".tmp_{cue_id}_{threading.get_ident()}.wav"
                proc = subprocess.run(
                    [ffmpeg_bin, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(mp3_path), "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(tmp_wav)],
                    capture_output=True, timeout=8, check=False, creationflags=CREATE_NO_WINDOW,
                )
                if proc.returncode == 0 and tmp_wav.is_file() and tmp_wav.stat().st_size > 44:
                    os.replace(tmp_wav, base_wav)
                    decoded = True
                else:
                    tmp_wav.unlink(missing_ok=True)
            if not decoded:
                base_wav.write_bytes(build_fallback_foley_wav_bytes(cue_id, 1.0))
    tmp_scaled = cache_dir / f".tmp_scaled_{cue_id}_{vol_bucket}_{threading.get_ident()}.wav"
    tmp_scaled.write_bytes(scale_pcm16_wav_bytes(base_wav.read_bytes(), volume))
    os.replace(tmp_scaled, scaled_path)
    return scaled_path


def probe_existing_obs_input_readonly(input_name: str) -> bool:
    """Read-only local loopback check that an explicit named OBS input exists (NEVER mutates OBS)."""
    target = (input_name or "").strip()
    if not target:
        return False
    now_mono = time.monotonic()
    cached = _OBS_PROBE_CACHE.get(target)
    if cached is not None and (now_mono - cached[0]) < _OBS_PROBE_TTL_SEC:
        return cached[1]
    ws = None
    try:
        from modules.platform_integration.antifafm_broadcaster.src import obs_controller as obs_mod
        from modules.platform_integration.antifafm_broadcaster.src.obs_logging_guard import install_obs_logging_guard

        if obs_mod.OBS_CLIENT is None or getattr(obs_mod, "obs", None) is None:
            return False
        ctrl = obs_mod.OBSController()
        if str(getattr(ctrl, "host", "") or "").strip().lower() not in _LOOPBACK_HOSTS:
            return False
        install_obs_logging_guard()
        ws = obs_mod.obs.ReqClient(host=ctrl.host, port=ctrl.port, password=ctrl.password, timeout=1.0)
        res = ws.get_input_list()
        found = target in {str(inp.get("inputName", "")).strip() for inp in getattr(res, "inputs", ())}
        _OBS_PROBE_CACHE[target] = (now_mono, found)
        return found
    except Exception:
        _OBS_PROBE_CACHE[target] = (now_mono, False)
        return False
    finally:
        if ws is not None and hasattr(ws, "disconnect"):
            try:
                ws.disconnect()
            except Exception:
                pass
