# -*- coding: utf-8 -*-
"""Single-Sink OBS vs PC Speaker Audio Router for `GEOZE` (`GEOZE-ONBOARD-20261212#SFX`).

Guarantees:
  - Opt-in audio (`GEOZE_SFX_ENABLED=true`, default `"false"`), explicit mute (`GEOZE_SFX_MUTED`),
    and clamped volume (`GEOZE_SFX_VOLUME` `0.0..1.0`, default `0.55`) without changing OS/stream
    master volume.
  - Strictly ONE output sink (`"obs"` OR `"pc_speaker"` OR `"none"`) — ZERO double playback:
    - `"auto"` (default when enabled): routes to `"obs"` ONLY when OBS Studio is running locally
      AND a `GEOZE` OBS sink is verified (`GEOZE_SFX_OBS_BROWSER_SOURCE_ACTIVE=true`, fresh
      heartbeat file, or verified existing `GEOZE_SFX_OBS_INPUT_NAME`); otherwise routes cleanly
      to `"pc_speaker"` (ideal when `012` streams with a phone while PC runs DAEmon).
  - Non-interfering OBS policy (`WSP 91`): never creates OBS inputs/scenes and never starts/stops
    OBS streaming.
  - Bounded non-blocking `pc_speaker` worker queue (`maxsize=6`), committed-receipt LRU dedupe,
    on-demand cached `ffmpeg` (`CREATE_NO_WINDOW`) MP3->WAV decoding + PCM16 volume scaling,
    and strict `C:` drive + sealed-CI (`PYTHON_DOTENV_DISABLED=1`) write guards.
"""

from __future__ import annotations

import array, collections, io, json, logging, math, os, queue, shutil, struct
import subprocess, sys, threading, time, wave
from pathlib import Path
from typing import Any, Callable, Deque, Dict, Mapping, Optional, Set, Tuple

from modules.gamification.games.src.obs_detector import is_obs_running
from .sfx_resolver import (
    SFX_ASSETS_DIR,
    GeozeCuePlan,
    load_geoze_sfx_manifest,
    resolve_committed_turn_cues,
)

logger = logging.getLogger(__name__)
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DEFAULT_SFX_VOLUME, OBS_HEARTBEAT_TTL_SEC = 0.55, 30.0
MAX_SEEN_RECEIPTS, MAX_RECENT_OBS_EVENTS = 512, 16


def _truthy(val: Optional[str], default: bool = False) -> bool:
    if val is None or not str(val).strip():
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "y", "on"}


def _clamp_volume(raw: Any, default: float = DEFAULT_SFX_VOLUME) -> float:
    try:
        v = float(raw)
        return max(0.0, min(1.0, v)) if math.isfinite(v) else default
    except (TypeError, ValueError):
        return default


def _resolve_sfx_data_dir(explicit_dir: Optional[Path] = None) -> Tuple[Path, bool]:
    if explicit_dir is not None:
        return Path(explicit_dir), True
    env_dir = os.getenv("GEOZE_SFX_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir), True
    db_env = os.getenv("FOUNDUPS_DB_PATH", "").strip()
    if db_env and not db_env.startswith(":") and not db_env.lower().startswith("file:"):
        return Path(db_env).resolve().parent / "geoze_sfx", False
    return Path(__file__).resolve().parents[5] / "data" / "geoze_sfx", False


def _default_windows_wav_player(wav_path: Path) -> bool:
    if sys.platform != "win32":
        return False
    import winsound

    winsound.PlaySound(str(wav_path), winsound.SND_FILENAME | winsound.SND_NODEFAULT)
    return True


def _scale_pcm16_wav_bytes(src_wav_bytes: bytes, volume: float) -> bytes:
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


def _build_fallback_foley_wav_bytes(cue_id: str, volume: float, sample_rate: int = 24000) -> bytes:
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


_OBS_PROBE_CACHE: Dict[str, Tuple[float, bool]] = {}
_OBS_PROBE_TTL_SEC = 12.0
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})


def _probe_existing_obs_input_readonly(input_name: str) -> bool:
    """Read-only local loopback check that an explicit named OBS input exists (NEVER mutates OBS)."""
    target = (input_name or "").strip()
    if not target:
        return False
    now_mono = time.monotonic()
    cached = _OBS_PROBE_CACHE.get(target)
    if cached is not None and (now_mono - cached[0]) < _OBS_PROBE_TTL_SEC:
        return cached[1]
    ws = None
    found = False
    try:
        from modules.platform_integration.antifafm_broadcaster.src import obs_controller as obs_mod
        from modules.platform_integration.antifafm_broadcaster.src.obs_logging_guard import install_obs_logging_guard

        if obs_mod.OBS_CLIENT is None or getattr(obs_mod, "obs", None) is None:
            return False
        ctrl = obs_mod.OBSController()
        host = str(getattr(ctrl, "host", "") or "").strip().lower()
        if host not in _LOOPBACK_HOSTS:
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


class GeozeSfxRouter:
    """Bounded, opt-in, single-sink (`obs` XOR `pc_speaker`) sound router for `GEOZE`."""

    def __init__(
        self,
        *,
        data_dir: Optional[Path] = None,
        sfx_assets_dir: Optional[Path] = None,
        wav_dir: Optional[Path] = None,
        enabled: Optional[bool] = None,
        muted: Optional[bool] = None,
        volume: Optional[float] = None,
        sink_mode: Optional[str] = None,
        ambience_enabled: Optional[bool] = None,
        allow_in_tests: bool = False,
        speaker_player: Optional[Callable[[Path], bool]] = None,
        obs_running_fn: Optional[Callable[[], bool]] = None,
        obs_verified_fn: Optional[Callable[[], bool]] = None,
        max_queue_size: int = 6,
    ) -> None:
        self._explicit_data_arg = data_dir is not None
        self._data_dir, self._explicit_data = _resolve_sfx_data_dir(data_dir)
        self._assets_dir = Path(sfx_assets_dir) if sfx_assets_dir is not None else SFX_ASSETS_DIR
        self._wav_dir_override = Path(wav_dir) if wav_dir is not None else None
        self._enabled_override, self._muted_override = enabled, muted
        self._volume_override, self._sink_override = volume, sink_mode
        self._ambience_override, self._allow_in_tests = ambience_enabled, allow_in_tests
        self._speaker_player = speaker_player or _default_windows_wav_player
        self._obs_running_fn, self._obs_verified_fn = obs_running_fn, obs_verified_fn

        self._lock = threading.Lock()
        self._seen_order: Deque[str] = collections.deque(maxlen=MAX_SEEN_RECEIPTS)
        self._seen_set: Set[str] = set()
        self._obs_seq = 0
        self._recent_obs_events: Deque[Dict[str, Any]] = collections.deque(maxlen=MAX_RECENT_OBS_EVENTS)
        self._queue: "queue.Queue[Optional[Tuple[Tuple[str, ...], float]]]" = queue.Queue(maxsize=max_queue_size)
        self._stop_event = threading.Event()
        self._worker: Optional[threading.Thread] = None
        self._emitted_obs_count = self._emitted_speaker_count = self._dropped_count = 0

    def _validate_writable_data_dir(self) -> Path:
        if not self._explicit_data and os.getenv("PYTHON_DOTENV_DISABLED", "").strip() == "1":
            raise PermissionError("Refusing implicit GEOZE SFX disk write under PYTHON_DOTENV_DISABLED=1")
        if self._data_dir.resolve().drive.upper() == "C:" and not self._explicit_data_arg:
            raise PermissionError("Refusing C: drive storage for GEOZE SFX cache/IPC")
        self._data_dir.mkdir(parents=True, exist_ok=True)
        return self._data_dir

    def _is_test_sandbox_blocked(self) -> bool:
        if self._allow_in_tests or _truthy(os.getenv("GEOZE_SFX_FORCE_IN_PYTEST"), False):
            return False
        return ("PYTEST_CURRENT_TEST" in os.environ) or (os.getenv("PYTHON_DOTENV_DISABLED", "").strip() == "1")

    def is_enabled(self) -> bool:
        raw = self._enabled_override if self._enabled_override is not None else _truthy(os.getenv("GEOZE_SFX_ENABLED"), False)
        return bool(raw) and not self._is_test_sandbox_blocked()

    def is_muted(self) -> bool:
        return bool(self._muted_override) if self._muted_override is not None else _truthy(os.getenv("GEOZE_SFX_MUTED"), False)

    def get_volume(self) -> float:
        raw = self._volume_override if self._volume_override is not None else os.getenv("GEOZE_SFX_VOLUME", str(DEFAULT_SFX_VOLUME))
        return _clamp_volume(raw)

    def is_ambience_enabled(self) -> bool:
        return bool(self._ambience_override) if self._ambience_override is not None else _truthy(os.getenv("GEOZE_SFX_AMBIENCE_ENABLED"), False)

    def _is_obs_running_now(self) -> bool:
        if self._obs_running_fn is not None:
            return bool(self._obs_running_fn())
        if "PYTEST_CURRENT_TEST" in os.environ and not os.getenv("YT_OBS_ACTIVE", "").strip():
            return False
        return is_obs_running()

    def _is_obs_sink_verified_now(self) -> bool:
        if self._obs_verified_fn is not None:
            return bool(self._obs_verified_fn())
        if _truthy(os.getenv("GEOZE_SFX_OBS_BROWSER_SOURCE_ACTIVE"), False):
            return True
        hb_raw = os.getenv("GEOZE_SFX_OBS_HEARTBEAT_FILE", "").strip()
        hb_path = Path(hb_raw) if hb_raw else (self._data_dir / "obs_heartbeat.json")
        if hb_path.is_file():
            try:
                hb = json.loads(hb_path.read_text(encoding="utf-8"))
                age_ms = time.time() * 1000.0 - float(hb.get("ts_ms", 0.0))
                if -5000.0 <= age_ms <= (OBS_HEARTBEAT_TTL_SEC * 1000.0):
                    return True
            except Exception:
                pass
        obs_input = os.getenv("GEOZE_SFX_OBS_INPUT_NAME", "").strip()
        return _probe_existing_obs_input_readonly(obs_input) if obs_input else False

    def _evaluate_sink_and_obs(self) -> Tuple[str, str, bool, bool]:
        if not self.is_enabled():
            return ("none", "sfx_disabled", False, False)
        if self.is_muted() or self.get_volume() <= 0.0:
            return ("none", "sfx_muted", False, False)
        mode = (self._sink_override if self._sink_override is not None else os.getenv("GEOZE_SFX_SINK", "auto")).strip().lower() or "auto"
        if mode == "none":
            return ("none", "sink_none", False, False)
        if mode == "pc_speaker":
            return ("pc_speaker", "pc_speaker_forced", False, False)
        obs_up = self._is_obs_running_now()
        obs_ok = obs_up and self._is_obs_sink_verified_now()
        if mode == "obs":
            return ("obs", "obs_forced_verified", obs_up, obs_ok) if obs_ok else ("none", "obs_not_verified", obs_up, obs_ok)
        if mode == "auto":
            if obs_ok:
                return ("obs", "obs_verified_active", obs_up, obs_ok)
            return ("pc_speaker", "obs_offline_fallback_speaker" if not obs_up else "obs_unverified_fallback_speaker", obs_up, obs_ok)
        return ("none", "invalid_sink_mode", obs_up, obs_ok)

    def resolve_active_sink(self) -> Tuple[str, str]:
        """Select strictly ONE output sink: `'obs'`, `'pc_speaker'`, or `'none'`."""
        sink, reason, _, _ = self._evaluate_sink_and_obs()
        return (sink, reason)

    def _claim_receipt_once(self, dedupe_key: str) -> bool:
        with self._lock:
            if dedupe_key in self._seen_set:
                return False
            if len(self._seen_order) == MAX_SEEN_RECEIPTS:
                self._seen_set.discard(self._seen_order.popleft())
            self._seen_order.append(dedupe_key)
            self._seen_set.add(dedupe_key)
            return True

    def _materialize_scaled_wav(self, cue_id: str, volume: float) -> Path:
        cache_dir = self._validate_writable_data_dir() / "wav_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        vol_bucket = max(1, min(100, int(round(volume * 100))))
        scaled_path = cache_dir / f"{cue_id}_v{vol_bucket:03d}.wav"
        if scaled_path.is_file() and scaled_path.stat().st_size > 44:
            return scaled_path

        base_wav = cache_dir / f"{cue_id}_base.wav"
        if not (base_wav.is_file() and base_wav.stat().st_size > 44):
            env_wav = os.getenv("GEOZE_SFX_WAV_DIR", "").strip()
            wav_src = self._wav_dir_override or (Path(env_wav) if env_wav else None)
            if wav_src is not None and (wav_src / f"{cue_id}.wav").is_file():
                shutil.copyfile(wav_src / f"{cue_id}.wav", base_wav)
            else:
                mp3_path, ffmpeg_bin, decoded = self._assets_dir / "web" / f"{cue_id}.mp3", shutil.which("ffmpeg"), False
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
                    base_wav.write_bytes(_build_fallback_foley_wav_bytes(cue_id, 1.0))

        tmp_scaled = cache_dir / f".tmp_scaled_{cue_id}_{vol_bucket}_{threading.get_ident()}.wav"
        tmp_scaled.write_bytes(_scale_pcm16_wav_bytes(base_wav.read_bytes(), volume))
        os.replace(tmp_scaled, scaled_path)
        return scaled_path

    def _ensure_speaker_worker(self) -> None:
        with self._lock:
            if self._worker is not None and self._worker.is_alive():
                return
            self._stop_event.clear()
            self._worker = threading.Thread(target=self._speaker_loop, name="geoze-sfx-pc-speaker", daemon=True)
            self._worker.start()

    def _speaker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                item = self._queue.get(timeout=0.4)
            except queue.Empty:
                continue
            if item is None:
                self._queue.task_done()
                break
            cues, vol = item
            try:
                for cue_id in cues:
                    if self._stop_event.is_set():
                        break
                    if self._speaker_player(self._materialize_scaled_wav(cue_id, vol)):
                        with self._lock:
                            self._emitted_speaker_count += 1
            except Exception as exc:
                logger.debug("[GEOZE-SFX] PC speaker cue skipped (%s)", type(exc).__name__)
            finally:
                self._queue.task_done()

    def _dispatch_pc_speaker(self, plan: GeozeCuePlan, volume: float, *, blocking: bool) -> Dict[str, Any]:
        cues = plan.feedback_cues
        if not cues:
            return {"emitted": False, "sink": "pc_speaker", "reason": "silent_event", "cues": ()}
        if blocking:
            played = sum(1 for cid in cues if self._speaker_player(self._materialize_scaled_wav(cid, volume)))
            with self._lock:
                self._emitted_speaker_count += played
            return {"emitted": played > 0, "sink": "pc_speaker", "cues": cues, "played_clips": played}

        self._ensure_speaker_worker()
        if self._queue.qsize() >= 2 and len(cues) > 1:
            cues = cues[:1]
        try:
            self._queue.put_nowait((cues, volume))
        except queue.Full:
            try:
                evicted = self._queue.get_nowait()
                self._queue.task_done()
                if evicted is None:
                    self._queue.put_nowait(None)
                    return {"emitted": False, "sink": "pc_speaker", "reason": "shutting_down", "cues": ()}
                with self._lock:
                    self._dropped_count += 1
                self._queue.put_nowait((cues[:1], volume))
            except Exception:
                with self._lock:
                    self._dropped_count += 1
                return {"emitted": False, "sink": "pc_speaker", "reason": "queue_full", "cues": ()}
        return {"emitted": True, "sink": "pc_speaker", "cues": cues}

    def _dispatch_obs(self, plan: GeozeCuePlan, volume: float) -> Dict[str, Any]:
        if not plan.has_audible_feedback and not self.is_ambience_enabled():
            return {"emitted": False, "sink": "obs", "reason": "silent_event", "cues": ()}
        root, now_ms = self._validate_writable_data_dir(), int(time.time() * 1000)
        with self._lock:
            self._obs_seq += 1
            seq = self._obs_seq
            self._recent_obs_events.append({
                "seq": seq, "receipt_key": plan.receipt_key, "turn_version": plan.turn_version,
                "event_id": plan.event_id, "event_symbol": plan.event_symbol,
                "primary_cue": plan.primary_cue, "npc_cue": plan.npc_cue, "overlay_cue": plan.overlay_cue,
                "feedback_cues": list(plan.feedback_cues), "ambience_cue": plan.ambience_cue,
                "pause_ambience": plan.pause_ambience, "volume": round(volume, 3),
                "muted": False, "emitted_utc_ms": now_ms,
            })
            packet = {
                "schema": "geoze_sfx_obs_events.v1", "seq": seq, "volume": round(volume, 3),
                "ambience_enabled": self.is_ambience_enabled(), "updated_utc_ms": now_ms,
                "recent_events": list(self._recent_obs_events),
            }
            self._emitted_obs_count += 1

        out_path, tmp_path = root / "obs_events.json", root / f".tmp_obs_events_{threading.get_ident()}.json"
        tmp_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, out_path)
        return {"emitted": True, "sink": "obs", "seq": seq, "cues": plan.feedback_cues, "obs_events_path": str(out_path)}

    def emit_committed_turn(
        self,
        *,
        receipt_key: str,
        turn_version: int,
        prev_state: Optional[Mapping[str, Any]],
        new_state: Optional[Mapping[str, Any]],
        meta: Optional[Mapping[str, Any]],
        blocking: bool = False,
    ) -> Dict[str, Any]:
        """Resolve and emit audio for one committed `GEOZE` turn onto at most ONE sink."""
        plan = resolve_committed_turn_cues(
            receipt_key=receipt_key, turn_version=turn_version, prev_state=prev_state,
            new_state=new_state, meta=meta, ambience_enabled=self.is_ambience_enabled(),
            manifest=load_geoze_sfx_manifest(self._assets_dir / "manifest.json"),
        )
        sink, sink_reason = self.resolve_active_sink()
        if sink == "none":
            return {"emitted": False, "sink": "none", "reason": sink_reason, "cues": plan.feedback_cues}
        if not plan.has_audible_feedback and not (sink == "obs" and self.is_ambience_enabled()):
            return {"emitted": False, "sink": sink, "reason": "silent_event", "cues": ()}
        if not self._claim_receipt_once(f"{receipt_key}#v{turn_version}"):
            return {"emitted": False, "sink": sink, "reason": "duplicate_receipt", "cues": ()}

        vol = self.get_volume()
        return self._dispatch_obs(plan, vol) if sink == "obs" else self._dispatch_pc_speaker(plan, vol, blocking=blocking)

    def get_status_summary(self) -> Dict[str, Any]:
        sink, reason, obs_up, obs_ok = self._evaluate_sink_and_obs()
        return {
            "enabled": self.is_enabled(), "muted": self.is_muted(), "volume": self.get_volume(),
            "selected_sink": sink, "sink_reason": reason,
            "obs_running": obs_up, "obs_sink_verified": obs_ok,
            "ambience_enabled": self.is_ambience_enabled(), "cue_count": 70,
            "emitted_obs_count": self._emitted_obs_count,
            "emitted_speaker_count": self._emitted_speaker_count, "dropped_count": self._dropped_count,
        }

    def shutdown(self, timeout: float = 2.0) -> None:
        self._stop_event.set()
        with self._lock:
            worker = self._worker
        if worker and worker.is_alive():
            try:
                self._queue.put_nowait(None)
            except queue.Full:
                pass
            worker.join(timeout=timeout)


_router_singleton: Optional[GeozeSfxRouter] = None
_router_lock = threading.Lock()


def get_geoze_sfx_router() -> GeozeSfxRouter:
    global _router_singleton
    with _router_lock:
        if _router_singleton is None:
            _router_singleton = GeozeSfxRouter()
        return _router_singleton


def reset_geoze_sfx_router_for_tests() -> None:
    global _router_singleton
    with _router_lock:
        old = _router_singleton
        _router_singleton = None
    if old is not None:
        old.shutdown(timeout=1.0)
