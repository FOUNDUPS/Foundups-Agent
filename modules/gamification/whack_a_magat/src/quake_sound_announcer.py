# -*- coding: utf-8 -*-
"""
Quake III Arena x Duke Nukem 3D x Hell PC Speaker Sound Announcer for MAGADOOM (whack_a_magat).
WSP Compliance: WSP 3, WSP 11, WSP 62 (<500 LOC), WSP 71, WSP 84, WSP 90, WSP 91.
"""

from __future__ import annotations

import argparse, base64, hashlib, io, json, logging, math, os, queue, re, shutil
import struct, subprocess, sys, tempfile, threading, time, urllib.error, urllib.request, wave
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, Optional, Set, Tuple

from modules.gamification.whack_a_magat.src.quake_pattern_vocalizer import (
    select_duke_nukem_line,
    synthesize_pattern_vocalized_callout,
)

logger = logging.getLogger(__name__)
CREATE_NO_WINDOW, SAMPLE_RATE, MAX_CACHED_WAVS = getattr(subprocess, "CREATE_NO_WINDOW", 0), 44100, 128
DSP_CACHE_VER = "v6_duke_arsenal_loudness"
QUAKE_VOICE_INSTRUCTIONS = (
    "Speak like a fierce hybrid of the 1999 Quake III Arena announcer and Duke Nukem: "
    "high-energy arena shouts on Killing Sprees, gravelly dry cigar-swagger on Duke one-liners "
    "like 'Let God sort em out!', and a deep ominous sub-baritone drop on 'See you in hell.'"
)
GEMINI_SPEECH_STYLE = "intense, commanding, gravelly baritone, punchy"
_CANONICAL_SPOKEN_HANDLES = {
    "undaodu": "Un Dao Du", "move2japan": "Move 2 Japan", "0102": "Zero One Zero Two",
    "antifafm": "Antifa F M", "foundups": "Found Ups", "reddog": "Red Dog", "012": "Zero One Two",
}
_BLOCKED_SPEECH_SUBSTRINGS = ("nigger", "nigga", "faggot", "kike", "chink", "wetback")
_MULTI_WHACK_CALLOUTS = {2: "DOUBLE WHACK!", 3: "MULTI WHACK!", 4: "MEGA WHACK!", 5: "ULTRA WHACK!", 6: "MONSTER WHACK!", 7: "LUDICROUS WHACK!"}
_SPREE_MILESTONE_CALLOUTS = {5: "KILLING SPREE!", 10: "RAMPAGE!", 15: "DOMINATING!", 20: "UNSTOPPABLE!", 25: "GODLIKE!", 30: "WICKED SICK!", 50: "IMMORTAL!", 100: "CENTURY OF PAIN!"}
_DISABLED_API_PROVIDERS: Set[str] = set()


@dataclass(frozen=True)
class QuakeCalloutSpec:
    script: str; event_kind: str; priority: int; mod_spoken: str; target_spoken: str; duke_line: str = ""


def reset_api_circuit_breakers() -> None:
    _DISABLED_API_PROVIDERS.clear()

def _is_permanent_auth_or_quota_error(err: BaseException) -> bool:
    code = getattr(err, "code", None) or getattr(err, "status_code", None)
    return code in {401, 402, 403} or any(tok in str(err).lower() for tok in ("401", "402", "403", "invalid_api_key", "unauthorized", "billing"))

def is_pc_sound_enabled() -> bool:
    if os.getenv("MAGADOOM_PC_SOUND_ENABLED", "1").strip().lower() in {"0", "false", "no", "off"}:
        return False
    return (os.getenv("MAGADOOM_PC_SOUND_FORCE_IN_PYTEST", "0").strip().lower() in {"1", "true", "yes", "on"}) if (os.getenv("PYTEST_CURRENT_TEST") or os.getenv("PYTHON_DOTENV_DISABLED") == "1") else True


def sanitize_handle_for_speech(raw_name: Optional[str], fallback: str = "Intruder") -> str:
    if not raw_name:
        return fallback
    cleaned = re.sub(r"https?://\S+|www\.\S+", " ", str(raw_name), flags=re.IGNORECASE).lstrip("@").strip()
    compact_key = re.sub(r"[^a-z0-9]", "", cleaned.lower())
    if any(bad in compact_key for bad in _BLOCKED_SPEECH_SUBSTRINGS):
        return fallback
    if compact_key in _CANONICAL_SPOKEN_HANDLES:
        return _CANONICAL_SPOKEN_HANDLES[compact_key]
    cleaned = re.sub(r"[^A-Za-z0-9 _\-]", " ", cleaned)
    cleaned = re.sub(r"([a-z])([A-Z])", r"\1 \2", cleaned)
    spoken = re.sub(r"\s+", " ", re.sub(r"[_\-]+", " ", cleaned)).strip()[:28].strip()
    return spoken if len(spoken) >= 2 else fallback


def build_quake_callout(
    *, mod_name: str, target_name: str, duration_sec: int, multi_count: int = 1,
    streak: int = 1, new_rank: Optional[str] = None, new_title: Optional[str] = None,
    duke_line: Optional[str] = None, rotation_index: Optional[int] = None,
) -> QuakeCalloutSpec:
    mod_spoken = sanitize_handle_for_speech(mod_name, fallback="Moderator")
    target_spoken = sanitize_handle_for_speech(target_name, fallback="Intruder")
    segments, priority, event_kind = [], 1, "frag"
    if new_rank:
        rc = sanitize_handle_for_speech(new_rank, fallback="Hunter").upper()
        tc = sanitize_handle_for_speech(new_title, fallback="Warrior") if new_title else None
        segments.append(f"{mod_spoken} ranked up to {rc}! Now {tc}!" if tc else f"{mod_spoken} ranked up to {rc}!")
        priority, event_kind = 3, "rank_up"
    if multi_count >= 2:
        segments.append(_MULTI_WHACK_CALLOUTS.get(multi_count, "GODLIKE! MONSTER WHACK!"))
        priority, event_kind = max(priority, 2), ("multi_whack" if event_kind == "frag" else event_kind)
    if duration_sec >= 999999:
        segments.append(f"B F G 9000! Banish {target_spoken} permanently! See you in hell!")
        priority, event_kind = 3, "apocalypse"
    elif duration_sec >= 86400:
        segments.append(f"APOCALYPSE! Banish {target_spoken} for 24 hours! See you in hell!")
        priority, event_kind = 3, "apocalypse"
    elif multi_count < 2:
        if streak == 1 and duration_sec < 1800 and not new_rank:
            segments.append("FIRST BLOOD!")
        if duration_sec >= 3600:
            segments.append(f"MEGA PUNISHMENT! Banish {target_spoken} for 1 hour!"); priority = max(priority, 2)
        elif duration_sec >= 1800:
            segments.append(f"DEVASTATOR! {target_spoken} obliterated!"); priority = max(priority, 2)
        elif duration_sec >= 600:
            segments.append(f"CRUSHING BLOW! {target_spoken} timed out!")
        elif duration_sec >= 300:
            segments.append(f"TACTICAL NUKE! {target_spoken} eliminated!")
        elif duration_sec >= 60:
            segments.append(f"SHOTGUN BLAST! {target_spoken}!")
        else:
            segments.append(f"HUMILIATION! {target_spoken} slapped!")
    if streak in _SPREE_MILESTONE_CALLOUTS:
        segments.append(_SPREE_MILESTONE_CALLOUTS[streak]); priority = max(priority, 2)
    script = " ".join(segments)
    chosen_duke = duke_line if duke_line is not None else (
        "" if (event_kind == "apocalypse" and streak not in _SPREE_MILESTONE_CALLOUTS)
        else select_duke_nukem_line(script, rotation_index=rotation_index)
    )
    return QuakeCalloutSpec(script, event_kind, priority, mod_spoken, target_spoken, chosen_duke)


def _wrap_pcm16_as_wav(pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(channels); wf.setsampwidth(2); wf.setframerate(sample_rate); wf.writeframes(pcm_bytes)
    return buf.getvalue()


def _build_arena_stinger_wav_bytes(event_kind: str = "frag", sample_rate: int = SAMPLE_RATE) -> bytes:
    dur = 0.28 if event_kind == "apocalypse" else (0.22 if event_kind == "rank_up" else 0.13)
    n_samples, frames = int(sample_rate * dur), bytearray()
    for i in range(n_samples):
        t, prog = i / sample_rate, i / max(1, n_samples)
        env = math.exp(-4.6 * prog) * min(1.0, i / (0.006 * sample_rate + 1))
        if event_kind == "apocalypse":
            sub = math.sin(2.0 * math.pi * (68.0 - 37.0 * prog) * t)
            chord = 0.65 * math.sin(2.0 * math.pi * 98.0 * t) + 0.5 * math.sin(2.0 * math.pi * 147.0 * t)
            bell = 0.25 * math.exp(-14.0 * prog) * math.sin(2.0 * math.pi * 1140.0 * t)
            val = math.tanh(1.9 * (0.75 * sub + 0.55 * chord + bell)) * env * 0.84
        elif event_kind == "rank_up":
            fn = 110.0 if prog < 0.33 else (165.0 if prog < 0.66 else 220.0)
            val = math.tanh(1.6 * (math.sin(2.0 * math.pi * fn * t) + 0.45 * math.sin(4.0 * math.pi * fn * t))) * min(1.0, (1.0 - prog) * 2.2) * 0.74
        else:
            val = math.tanh(1.8 * math.sin(2.0 * math.pi * (135.0 - 88.0 * prog) * t)) * env * 0.72
        frames.extend(struct.pack("<h", max(-32767, min(32767, int(val * 32767)))))
    return _wrap_pcm16_as_wav(bytes(frames), sample_rate=sample_rate, channels=1)


def _synthesize_gemini_tts_wav(script: str, out_path: Path, *, explicit: bool = True) -> bool:
    if "gemini" in _DISABLED_API_PROVIDERS:
        return False
    fallback_keys = (os.getenv("GOOGLE_AISTUDIO_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "") if explicit else ""
    api_key = (os.getenv("MAGADOOM_GEMINI_API_KEY") or fallback_keys).strip()
    if not api_key:
        return False
    model = os.getenv("MAGADOOM_GEMINI_TTS_MODEL", "gemini-3.8-flash-tts").strip() or "gemini-3.8-flash-tts"
    voice = os.getenv("MAGADOOM_GEMINI_TTS_VOICE", "Algenib").strip() or "Algenib"
    payload = {
        "model": model, "store": False,
        "input": [{"type": "user_input", "content": [{"type": "text", "text": script, "annotations": [{"type": "speech_metadata", "style": GEMINI_SPEECH_STYLE}]}]}],
        "response_format": {"type": "audio"}, "generation_config": {"speech_config": [{"voice": voice}]},
    }
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"x-goog-api-key": api_key, "Content-Type": "application/json"}, method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        audios = [c for s in body.get("steps", []) if s.get("type") == "model_output" for c in s.get("content", []) if c.get("type") == "audio" and c.get("data")]
        raw = base64.b64decode(audios[-1]["data"]) if audios else b""
        if not raw:
            return False
        out_path.write_bytes(raw if raw[:4] == b"RIFF" else _wrap_pcm16_as_wav(raw, sample_rate=24000))
        return True
    except Exception as err:
        if _is_permanent_auth_or_quota_error(err):
            _DISABLED_API_PROVIDERS.add("gemini")
        logger.debug("[QUAKE-SOUND] Gemini 3.8 TTS fallback (%s)", type(err).__name__)
        return False


def _synthesize_openai_wav(script: str, out_path: Path, *, explicit: bool = True) -> bool:
    if "openai" in _DISABLED_API_PROVIDERS:
        return False
    api_key = (os.getenv("MAGADOOM_OPENAI_API_KEY") or (os.getenv("OPENAI_API_KEY") if explicit else "") or "").strip()
    if not api_key:
        return False
    try:
        import openai
        client = openai.OpenAI(api_key=api_key, timeout=6.0)
        pref = os.getenv("MAGADOOM_OPENAI_TTS_MODEL", "gpt-4o-mini-tts").strip()
        voice = os.getenv("MAGADOOM_OPENAI_TTS_VOICE", "onyx").strip() or "onyx"
        for model_name in ([pref] if pref == "tts-1" else [pref, "tts-1"]):
            try:
                kw: Dict[str, Any] = {"model": model_name, "voice": voice, "input": script, "response_format": "wav"}
                if "gpt-4o" in model_name:
                    kw["instructions"] = QUAKE_VOICE_INSTRUCTIONS
                resp = client.audio.speech.create(**kw)
                wav_bytes = getattr(resp, "content", None) or resp.read()
                if wav_bytes and wav_bytes[:4] == b"RIFF":
                    out_path.write_bytes(wav_bytes)
                    return True
            except Exception as inner_err:
                if _is_permanent_auth_or_quota_error(inner_err):
                    _DISABLED_API_PROVIDERS.add("openai"); break
                logger.debug("[QUAKE-SOUND] OpenAI model %s fallback (%s)", model_name, type(inner_err).__name__)
    except Exception as err:
        if _is_permanent_auth_or_quota_error(err):
            _DISABLED_API_PROVIDERS.add("openai")
        logger.debug("[QUAKE-SOUND] OpenAI TTS unavailable (%s)", type(err).__name__)
    return False


def _synthesize_windows_sapi_wav(script: str, out_path: Path) -> bool:
    if sys.platform != "win32":
        return False
    ps_exe = shutil.which("powershell.exe") or "powershell.exe"
    ps_cmd = (
        "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "try { $s.SelectVoice('Microsoft David Desktop') } catch { $s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::Male) }; "
        "$s.Rate = 2; $s.Volume = 100; $s.SetOutputToWaveFile($env:MAGADOOM_TTS_OUT); $s.Speak($env:MAGADOOM_TTS_TEXT); $s.Dispose()"
    )
    child_env = os.environ.copy()
    child_env["TEMP"] = child_env["TMP"] = str(out_path.parent)
    child_env["MAGADOOM_TTS_TEXT"], child_env["MAGADOOM_TTS_OUT"] = script, str(out_path)
    try:
        proc = subprocess.run([ps_exe, "-NoProfile", "-NonInteractive", "-Command", ps_cmd], env=child_env, capture_output=True, timeout=12, check=False, creationflags=CREATE_NO_WINDOW)
        return proc.returncode == 0 and out_path.is_file() and out_path.stat().st_size > 44
    except Exception as err:
        logger.warning("[QUAKE-SOUND] Windows SAPI fallback failed (%s)", type(err).__name__)
        return False


def _apply_quake_arena_dsp(stinger_path: Path, voice_path: Optional[Path], dest_path: Path, volume: float = 1.0) -> bool:
    ffmpeg_bin = shutil.which("ffmpeg")
    if ffmpeg_bin and voice_path and voice_path.is_file():
        v_gain = max(0.1, min(2.0, float(volume)))
        filt = (
            "[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=mono[s];"
            "[1:a]silenceremove=start_periods=1:start_threshold=-45dB:stop_periods=-1:stop_duration=0.14:stop_threshold=-45dB,"
            "aresample=44100,rubberband=pitch=0.81225:tempo=1.05:formant=preserved:pitchq=quality,"
            "aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=mono,"
            "equalizer=f=110:width_type=h:width=85:g=6.5,equalizer=f=3100:width_type=h:width=1100:g=5.8,"
            "acompressor=threshold=-22dB:ratio=6:attack=3:release=45:makeup=6.5,"
            f"aecho=0.84:0.86:42|84:0.22|0.11,volume={v_gain:.3f},alimiter=limit=0.95[v];"
            "[s][v]concat=n=2:v=0:a=1,alimiter=limit=0.96[out]"
        )
        try:
            proc = subprocess.run(
                [ffmpeg_bin, "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-i", str(stinger_path), "-i", str(voice_path), "-filter_complex", filt, "-map", "[out]", "-ar", str(SAMPLE_RATE), "-ac", "1", "-c:a", "pcm_s16le", str(dest_path)],
                capture_output=True, timeout=15, check=False, creationflags=CREATE_NO_WINDOW,
            )
            if proc.returncode == 0 and dest_path.is_file() and dest_path.stat().st_size > 44:
                return True
        except Exception as err:
            logger.warning("[QUAKE-SOUND] FFmpeg DSP fallback (%s)", type(err).__name__)
    shutil.copyfile(voice_path if (voice_path and voice_path.is_file()) else stinger_path, dest_path)
    return True


def _default_windows_speaker_player(wav_path: Path) -> bool:
    if sys.platform != "win32": return False
    import winsound
    winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_NODEFAULT)
    return True

def _safe_float_env(explicit_val: Optional[float], env_key: str, default: float, lo: float, hi: float) -> float:
    raw = explicit_val if explicit_val is not None else (os.getenv(env_key) or str(default))
    try: return max(lo, min(hi, float(raw)))
    except (TypeError, ValueError): return default


class QuakeSoundAnnouncer:
    """Bounded, non-blocking PC speaker Quake x Duke Nukem 3D sound engine for MAGADOOM."""

    def __init__(
        self, *, cache_dir: Optional[Path] = None, provider: Optional[str] = None,
        enabled: Optional[bool] = None, cooldown_sec: Optional[float] = None,
        volume: Optional[float] = None, loudness_boost_db: Optional[float] = None,
        max_queue_size: int = 8, player_fn: Optional[Callable[[Path], bool]] = None,
        voice_synth_fn: Optional[Callable[[str, Path], Tuple[bool, str]]] = None,
    ) -> None:
        env_cache = (os.getenv("MAGADOOM_SOUND_CACHE_DIR") or "").strip()
        default_cache = Path(env_cache) if env_cache else (Path(__file__).resolve().parent.parent / "memory" / "quake_sound_cache")
        self.cache_dir = Path(cache_dir) if cache_dir else default_cache
        self.provider = (provider or os.getenv("MAGADOOM_TTS_PROVIDER", "auto")).strip().lower()
        self._explicit_enabled = enabled
        self.cooldown_sec = _safe_float_env(cooldown_sec, "MAGADOOM_SOUND_COOLDOWN_SEC", 1.5, 0.0, 120.0)
        self.volume = _safe_float_env(volume, "MAGADOOM_SOUND_VOLUME", 1.0, 0.05, 2.0)
        self.loudness_boost_db = _safe_float_env(loudness_boost_db, "MAGADOOM_LOUDNESS_BOOST_DB", 4.8, 0.0, 12.0)
        self._player_fn, self._voice_synth_fn = player_fn or _default_windows_speaker_player, voice_synth_fn
        self._queue: "queue.Queue[Optional[QuakeCalloutSpec]]" = queue.Queue(maxsize=max_queue_size)
        self._lock, self._stop_event, self._worker = threading.Lock(), threading.Event(), None
        self._last_standard_enqueue_ts, self._last_event_ts, self._boot_epoch_sec = 0.0, 0.0, time.time()
        self._played_count, self._dropped_count, self._cache_hits, self._last_backend = 0, 0, 0, "none"

    def set_volume(self, volume: float, loudness_boost_db: Optional[float] = None) -> Dict[str, float]:
        with self._lock:
            self.volume = max(0.05, min(2.0, float(volume)))
            if loudness_boost_db is not None:
                self.loudness_boost_db = max(0.0, min(12.0, float(loudness_boost_db)))
            return {"volume": self.volume, "loudness_boost_db": self.loudness_boost_db}

    def is_enabled(self) -> bool:
        return self._explicit_enabled if self._explicit_enabled is not None else is_pc_sound_enabled()

    def _prune_cache(self) -> None:
        wavs = sorted(self.cache_dir.glob("quake_*.wav"), key=lambda p: p.stat().st_mtime)
        while len(wavs) > MAX_CACHED_WAVS:
            wavs.pop(0).unlink(missing_ok=True)

    def synthesize_callout_wav(self, spec: QuakeCalloutSpec) -> Tuple[Path, str, bool]:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        cache_sig = f"{DSP_CACHE_VER}|{self.provider}|{self.volume:.2f}|{self.loudness_boost_db:.1f}|{spec.event_kind}|{spec.script}|{spec.duke_line}"
        digest = hashlib.sha256(cache_sig.encode("utf-8")).hexdigest()[:24]
        final_path = self.cache_dir / f"quake_{digest}.wav"
        if final_path.is_file() and final_path.stat().st_size > 44:
            with self._lock:
                self._cache_hits += 1
            return final_path, "cache", True

        with tempfile.TemporaryDirectory(prefix="quake_tts_", dir=str(self.cache_dir)) as tmp_dir:
            tmp_root = Path(tmp_dir)
            staged_out = self.cache_dir / f".tmp_{digest}_{threading.get_ident()}.wav"
            raw_voice_path = tmp_root / "raw_voice.wav"
            backend_used, has_voice, direct_master = "stinger_only", False, False
            pv_kw = dict(
                script=spec.script, event_kind=spec.event_kind, mod_spoken=spec.mod_spoken,
                target_spoken=spec.target_spoken, dest_path=staged_out, work_dir=tmp_root,
                duke_line=(spec.duke_line if spec.duke_line == "__NONE__" else (spec.duke_line or None)),
                volume=self.volume, loudness_boost_db=self.loudness_boost_db, priority=spec.priority,
            )
            if self._voice_synth_fn is not None:
                has_voice, backend_used = self._voice_synth_fn(spec.script, raw_voice_path)
            elif self.provider == "pattern":
                if synthesize_pattern_vocalized_callout(**pv_kw):
                    direct_master, backend_used = True, "duke_quake_pattern_v6"
            elif self.provider in {"auto", "gemini"} and _synthesize_gemini_tts_wav(spec.script, raw_voice_path, explicit=(self.provider == "gemini")):
                has_voice, backend_used = True, "gemini"
            elif self.provider in {"auto", "openai"} and _synthesize_openai_wav(spec.script, raw_voice_path, explicit=(self.provider == "openai")):
                has_voice, backend_used = True, "openai"
            elif self.provider in {"auto", "sapi"} and synthesize_pattern_vocalized_callout(**pv_kw):
                direct_master, backend_used = True, "duke_quake_pattern_v6"
            elif self.provider in {"auto", "sapi"} and _synthesize_windows_sapi_wav(spec.script, raw_voice_path):
                has_voice, backend_used = True, "sapi"
            if not direct_master:
                stinger_path = tmp_root / "stinger.wav"
                stinger_path.write_bytes(_build_arena_stinger_wav_bytes(spec.event_kind))
                _apply_quake_arena_dsp(stinger_path, raw_voice_path if has_voice else None, staged_out, volume=self.volume)
            os.replace(staged_out, final_path)

        self._prune_cache()
        with self._lock:
            self._last_backend = backend_used
        return final_path, backend_used, False

    def _ensure_worker(self) -> None:
        with self._lock:
            if self._worker is not None and self._worker.is_alive():
                return
            self._stop_event.clear()
            self._worker = threading.Thread(target=self._worker_loop, name="magadoom-quake-pc-sound", daemon=True)
            self._worker.start()

    def _worker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                spec = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue
            if spec is None:
                self._queue.task_done(); break
            try:
                wav_path, backend, cached = self.synthesize_callout_wav(spec)
                if not self._stop_event.is_set():
                    self._player_fn(wav_path)
                    with self._lock:
                        self._played_count += 1; self._last_event_ts = time.time()
                    logger.info("[QUAKE-SOUND] Played (%s, cached=%s, duke=%r): %s", backend, cached, spec.duke_line, spec.script)
            except Exception as err:
                logger.warning("[QUAKE-SOUND] Playback error (%s)", type(err).__name__)
            finally:
                self._queue.task_done()

    def _try_enqueue(self, spec: QuakeCalloutSpec) -> Tuple[bool, str]:
        try:
            self._queue.put_nowait(spec); return True, "ok"
        except queue.Full:
            if spec.priority < 2:
                with self._lock: self._dropped_count += 1
                return False, "queue_full"
            try:
                evicted = self._queue.get_nowait(); self._queue.task_done()
                if evicted is None:
                    try: self._queue.put_nowait(None)
                    except queue.Full: pass
                    return False, "shutting_down"
                with self._lock: self._dropped_count += 1
            except queue.Empty:
                pass
            try:
                self._queue.put_nowait(spec); return True, "evicted_older"
            except queue.Full:
                with self._lock: self._dropped_count += 1
                return False, "queue_full"

    def announce_callout(
        self, spec: QuakeCalloutSpec, *, blocking: bool = False, event_timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not self.is_enabled():
            return {"queued": False, "reason": "disabled", "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind}
        if event_timestamp:
            try:
                ev_ts = datetime.fromisoformat(str(event_timestamp).replace("Z", "+00:00")).timestamp()
                if ev_ts < (self._boot_epoch_sec - 2.0) or (time.time() - ev_ts) > 90.0:
                    return {"queued": False, "reason": "historical_event_skipped", "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind}
            except Exception:
                pass
        if spec.priority == 1:
            now = time.monotonic()
            with self._lock:
                if (now - self._last_standard_enqueue_ts) < self.cooldown_sec:
                    self._dropped_count += 1
                    return {"queued": False, "reason": "cooldown", "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind}
                self._last_standard_enqueue_ts = now
        if blocking:
            wav_path, backend, cached = self.synthesize_callout_wav(spec)
            played = self._player_fn(wav_path)
            with self._lock:
                if played:
                    self._played_count += 1; self._last_event_ts = time.time()
            return {"queued": True, "played": played, "backend": backend, "cached": cached, "wav_path": str(wav_path), "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind}
        self._ensure_worker()
        ok, reason = self._try_enqueue(spec)
        if not ok:
            return {"queued": False, "reason": reason, "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind}
        return {"queued": True, "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind, "priority": spec.priority}

    def announce_whack(
        self, *, mod_name: str, target_name: str, duration_sec: int, multi_count: int = 1,
        streak: int = 1, new_rank: Optional[str] = None, new_title: Optional[str] = None,
        duke_line: Optional[str] = None, blocking: bool = False, event_timestamp: Optional[str] = None,
    ) -> Dict[str, Any]:
        spec = build_quake_callout(
            mod_name=mod_name, target_name=target_name, duration_sec=int(duration_sec),
            multi_count=int(multi_count), streak=int(streak), new_rank=new_rank,
            new_title=new_title, duke_line=duke_line,
        )
        return self.announce_callout(spec, blocking=blocking, event_timestamp=event_timestamp)

    def get_health_status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "enabled": self.is_enabled(), "provider": self.provider,
                "volume": self.volume, "loudness_boost_db": self.loudness_boost_db,
                "worker_alive": bool(self._worker and self._worker.is_alive()),
                "queued_count": self._queue.qsize(), "played_count": self._played_count,
                "dropped_count": self._dropped_count, "cache_hits": self._cache_hits,
                "last_backend": self._last_backend, "last_event_ts": self._last_event_ts,
            }

    def shutdown(self, timeout: float = 3.0) -> None:
        self._stop_event.set()
        with self._lock:
            worker = self._worker
        if worker and worker.is_alive():
            try: self._queue.put_nowait(None)
            except queue.Full: pass
            worker.join(timeout=timeout)


_SINGLETON_LOCK, _SINGLETON_ANNOUNCER = threading.Lock(), None

def get_quake_sound_announcer() -> QuakeSoundAnnouncer:
    global _SINGLETON_ANNOUNCER
    with _SINGLETON_LOCK:
        if _SINGLETON_ANNOUNCER is None: _SINGLETON_ANNOUNCER = QuakeSoundAnnouncer()
        return _SINGLETON_ANNOUNCER

def announce_whack_on_pc_speakers(**kwargs: Any) -> Dict[str, Any]:
    return get_quake_sound_announcer().announce_whack(**kwargs)


def main() -> int:
    try: from dotenv import load_dotenv; load_dotenv()
    except Exception: pass
    p = argparse.ArgumentParser(description="MAGADOOM Quake x Duke Nukem 3D PC Speaker Sound Demo")
    for flg, dflt in (("--mod", "UnDaoDu"), ("--target", "Troll"), ("--rank", "HUNTER"), ("--title", "Seasoned Warrior"), ("--provider", None), ("--duke-line", None)):
        p.add_argument(flg, default=dflt)
    p.add_argument("--duration", type=int, default=86400); p.add_argument("--volume", type=float, default=None)
    a = p.parse_args()
    print(QuakeSoundAnnouncer(provider=a.provider, enabled=True, volume=a.volume).announce_whack(mod_name=a.mod, target_name=a.target, duration_sec=a.duration, new_rank=a.rank or None, new_title=a.title or None, duke_line=a.duke_line, blocking=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
