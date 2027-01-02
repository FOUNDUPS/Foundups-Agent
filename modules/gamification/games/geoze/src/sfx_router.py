# -*- coding: utf-8 -*-
"""Single-Sink OBS vs PC Speaker Audio Router for `GEOZE` (`GEOZE-ONBOARD-20261212#SFX`).

Software guarantee: per-receipt and cross-transition single-sink arbitration (`obs` XOR `pc_speaker`
XOR `none`) with epoch-checked speaker queue purge, bounded drain-or-defer on `pc_speaker -> obs`,
and explicit `stop_all` OBS control packets + ambience TTL on `obs -> pc_speaker` / `mute` / `disable`.
Physical acoustic output latency/tail remains host-OS/hardware governed (never mutates OS master volume).
"""

from __future__ import annotations

import collections
import json
import logging
import math
import os
from pathlib import Path
import queue
import threading
import time
from typing import Any, Callable, Deque, Dict, Mapping, Optional, Set, Tuple

from modules.gamification.games.src.obs_detector import is_obs_running
from .sfx_audio_io import (
    _OBS_PROBE_CACHE,
    default_windows_wav_canceller,
    default_windows_wav_player,
    materialize_scaled_wav,
    probe_existing_obs_input_readonly as _probe_existing_obs_input_readonly,
)
from .sfx_resolver import (
    SFX_ASSETS_DIR,
    GeozeCuePlan,
    load_geoze_sfx_manifest,
    resolve_committed_turn_cues,
)

logger = logging.getLogger(__name__)
DEFAULT_SFX_VOLUME, OBS_HEARTBEAT_TTL_SEC, DEFAULT_AMBIENCE_TTL_SEC = 0.55, 30.0, 15.0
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


class GeozeSfxRouter:
    """Bounded, opt-in, transition-safe single-sink (`obs` XOR `pc_speaker`) sound router."""

    def __init__(
        self, *, data_dir: Optional[Path] = None, sfx_assets_dir: Optional[Path] = None,
        wav_dir: Optional[Path] = None, enabled: Optional[bool] = None, muted: Optional[bool] = None,
        volume: Optional[float] = None, sink_mode: Optional[str] = None,
        ambience_enabled: Optional[bool] = None, allow_in_tests: bool = False,
        speaker_player: Optional[Callable[[Path], bool]] = None,
        speaker_canceller: Optional[Callable[[], None]] = None,
        obs_running_fn: Optional[Callable[[], bool]] = None,
        obs_verified_fn: Optional[Callable[[], bool]] = None,
        max_queue_size: int = 6, transition_drain_sec: float = 0.35,
        ambience_ttl_sec: float = DEFAULT_AMBIENCE_TTL_SEC,
    ) -> None:
        self._explicit_data_arg = data_dir is not None
        self._data_dir, self._explicit_data = _resolve_sfx_data_dir(data_dir)
        self._assets_dir = Path(sfx_assets_dir) if sfx_assets_dir is not None else SFX_ASSETS_DIR
        self._wav_dir_override = Path(wav_dir) if wav_dir is not None else None
        self._enabled_override, self._muted_override = enabled, muted
        self._volume_override, self._sink_override = volume, sink_mode
        self._ambience_override, self._allow_in_tests = ambience_enabled, allow_in_tests
        self._speaker_player = speaker_player or default_windows_wav_player
        self._speaker_canceller = speaker_canceller or default_windows_wav_canceller
        self._obs_running_fn, self._obs_verified_fn = obs_running_fn, obs_verified_fn
        self._transition_drain_sec = max(0.0, float(transition_drain_sec))
        self._ambience_ttl_sec = max(1.0, float(ambience_ttl_sec))

        self._lock = threading.Lock()
        self._seen_order: Deque[str] = collections.deque(maxlen=MAX_SEEN_RECEIPTS)
        self._seen_set: Set[str] = set()
        self._obs_seq, self._obs_stream_live = 0, False
        self._recent_obs_events: Deque[Dict[str, Any]] = collections.deque(maxlen=MAX_RECENT_OBS_EVENTS)
        self._queue: "queue.Queue[Optional[Tuple[Tuple[str, ...], float, int]]]" = queue.Queue(maxsize=max_queue_size)
        self._speaker_epoch, self._speaker_was_started = 0, False
        self._speaker_idle_event = threading.Event()
        self._speaker_idle_event.set()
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

    def set_muted(self, muted: bool) -> Dict[str, Any]:
        self._muted_override = bool(muted)
        return self.stop_all_audio(reason="muted") if self._muted_override else {"stopped": False}

    def set_enabled(self, enabled: bool) -> Dict[str, Any]:
        self._enabled_override = bool(enabled)
        return self.stop_all_audio(reason="disabled") if not self._enabled_override else {"stopped": False}

    def set_sink_mode(self, sink_mode: Optional[str]) -> None:
        self._sink_override = sink_mode
        sink, reason = self.resolve_active_sink()
        self._reconcile_sink_transition(sink, reason)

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
        sink, reason, _, _ = self._evaluate_sink_and_obs()
        return (sink, reason)

    def _stop_speaker_sink(self, drain_timeout: float) -> bool:
        with self._lock:
            self._speaker_epoch += 1
            should_cancel = self._speaker_was_started or (not self._speaker_idle_event.is_set())
            self._speaker_was_started = False
        drained_items = 0
        while True:
            try:
                item = self._queue.get_nowait()
            except queue.Empty:
                break
            self._queue.task_done()
            if item is None:
                try:
                    self._queue.put_nowait(None)
                except queue.Full:
                    pass
                break
            drained_items += 1
        if drained_items:
            with self._lock:
                self._dropped_count += drained_items
        if should_cancel:
            try:
                self._speaker_canceller()
            except Exception:
                pass
        return bool(self._speaker_idle_event.wait(timeout=max(0.0, drain_timeout)))

    def _publish_obs_stop_packet(self, active_sink: str, reason: str) -> bool:
        with self._lock:
            if not self._obs_stream_live:
                return False
            self._obs_stream_live = False
            self._obs_seq += 1
            seq = self._obs_seq
            self._recent_obs_events.clear()
        root, now_ms = self._validate_writable_data_dir(), int(time.time() * 1000)
        packet = {
            "schema": "geoze_sfx_obs_events.v1", "seq": seq, "active_sink": active_sink,
            "muted": bool(self.is_muted() or active_sink == "none"), "stop_all": True,
            "stop_reason": reason, "volume": 0.0, "ambience_enabled": False,
            "ambience_ttl_ms": int(self._ambience_ttl_sec * 1000), "updated_utc_ms": now_ms,
            "recent_events": [],
        }
        out_path, tmp_path = root / "obs_events.json", root / f".tmp_obs_stop_{threading.get_ident()}.json"
        tmp_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, out_path)
        return True

    def _reconcile_sink_transition(self, target_sink: str, reason: str) -> Tuple[bool, str]:
        if target_sink != "pc_speaker":
            drained = self._stop_speaker_sink(self._transition_drain_sec if target_sink == "obs" else 0.05)
            if target_sink == "obs" and not drained:
                return (False, "deferred_speaker_draining")
        if target_sink != "obs":
            self._publish_obs_stop_packet(target_sink, reason)
        return (True, reason)

    def stop_all_audio(self, *, reason: str = "manual_stop") -> Dict[str, Any]:
        spk_drained = self._stop_speaker_sink(self._transition_drain_sec)
        obs_stopped = self._publish_obs_stop_packet("none", reason)
        return {"stopped": True, "speaker_drained": spk_drained, "obs_stop_published": obs_stopped}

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
        return materialize_scaled_wav(
            self._validate_writable_data_dir(), self._assets_dir, cue_id, volume, self._wav_dir_override,
        )

    def _ensure_speaker_worker(self) -> None:
        with self._lock:
            if self._worker is not None and self._worker.is_alive():
                return
            self._stop_event.clear()
            self._worker = threading.Thread(target=self._speaker_loop, name="geoze-sfx-pc-speaker", daemon=True)
            self._worker.start()

    def _speaker_cue_allowed(self, item_epoch: int) -> bool:
        if self._stop_event.is_set():
            return False
        with self._lock:
            if item_epoch != self._speaker_epoch:
                return False
        return self.resolve_active_sink()[0] == "pc_speaker"

    def _play_single_speaker_cue(self, cue_id: str, vol: float, item_epoch: int) -> bool:
        if not self._speaker_cue_allowed(item_epoch):
            with self._lock:
                self._dropped_count += 1
            return False
        eff_vol = min(vol, self.get_volume())
        if eff_vol <= 0.0:
            return False
        wav_p = self._materialize_scaled_wav(cue_id, eff_vol)
        if self.resolve_active_sink()[0] != "pc_speaker":
            with self._lock:
                self._dropped_count += 1
            return False
        with self._lock:
            if self._stop_event.is_set() or item_epoch != self._speaker_epoch:
                self._dropped_count += 1
                return False
            self._speaker_idle_event.clear()
            self._speaker_was_started = True
        try:
            if self._speaker_player(wav_p) and self._speaker_cue_allowed(item_epoch):
                with self._lock:
                    self._emitted_speaker_count += 1
                return True
        finally:
            self._speaker_idle_event.set()
        return False

    def _speaker_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                item = self._queue.get(timeout=0.4)
            except queue.Empty:
                continue
            if item is None:
                self._queue.task_done()
                break
            cues, vol, item_epoch = item
            try:
                for cue_id in cues:
                    if not self._play_single_speaker_cue(cue_id, vol, item_epoch):
                        break
            except Exception as exc:
                logger.debug("[GEOZE-SFX] PC speaker cue skipped (%s)", type(exc).__name__)
            finally:
                self._queue.task_done()

    def _dispatch_pc_speaker(self, plan: GeozeCuePlan, volume: float, *, blocking: bool) -> Dict[str, Any]:
        cues = plan.feedback_cues
        if not cues:
            return {"emitted": False, "sink": "pc_speaker", "reason": "silent_event", "cues": ()}
        with self._lock:
            epoch = self._speaker_epoch
        if blocking:
            played = sum(1 for cid in cues if self._play_single_speaker_cue(cid, volume, epoch))
            return {"emitted": played > 0, "sink": "pc_speaker", "cues": cues, "played_clips": played}
        self._ensure_speaker_worker()
        if self._queue.qsize() >= 2 and len(cues) > 1:
            cues = cues[:1]
        try:
            self._queue.put_nowait((cues, volume, epoch))
        except queue.Full:
            try:
                evicted = self._queue.get_nowait()
                self._queue.task_done()
                if evicted is None:
                    self._queue.put_nowait(None)
                    return {"emitted": False, "sink": "pc_speaker", "reason": "shutting_down", "cues": ()}
                with self._lock:
                    self._dropped_count += 1
                self._queue.put_nowait((cues[:1], volume, epoch))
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
            self._obs_stream_live = True
            self._recent_obs_events.append({
                "seq": seq, "receipt_key": plan.receipt_key, "turn_version": plan.turn_version,
                "event_id": plan.event_id, "event_symbol": plan.event_symbol,
                "primary_cue": plan.primary_cue, "npc_cue": plan.npc_cue, "overlay_cue": plan.overlay_cue,
                "feedback_cues": list(plan.feedback_cues), "ambience_cue": plan.ambience_cue,
                "pause_ambience": plan.pause_ambience, "volume": round(volume, 3),
                "muted": False, "emitted_utc_ms": now_ms,
            })
            packet = {
                "schema": "geoze_sfx_obs_events.v1", "seq": seq, "active_sink": "obs",
                "muted": False, "stop_all": False, "volume": round(volume, 3),
                "ambience_enabled": self.is_ambience_enabled(),
                "ambience_ttl_ms": int(self._ambience_ttl_sec * 1000),
                "updated_utc_ms": now_ms, "recent_events": list(self._recent_obs_events),
            }
            self._emitted_obs_count += 1
        out_path, tmp_path = root / "obs_events.json", root / f".tmp_obs_events_{threading.get_ident()}.json"
        tmp_path.write_text(json.dumps(packet, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp_path, out_path)
        return {"emitted": True, "sink": "obs", "seq": seq, "cues": plan.feedback_cues, "obs_events_path": str(out_path)}

    def emit_committed_turn(
        self, *, receipt_key: str, turn_version: int, prev_state: Optional[Mapping[str, Any]],
        new_state: Optional[Mapping[str, Any]], meta: Optional[Mapping[str, Any]], blocking: bool = False,
    ) -> Dict[str, Any]:
        plan = resolve_committed_turn_cues(
            receipt_key=receipt_key, turn_version=turn_version, prev_state=prev_state,
            new_state=new_state, meta=meta, ambience_enabled=self.is_ambience_enabled(),
            manifest=load_geoze_sfx_manifest(self._assets_dir / "manifest.json"),
        )
        sink, sink_reason = self.resolve_active_sink()
        ready, trans_reason = self._reconcile_sink_transition(sink, sink_reason)
        if sink == "none":
            return {"emitted": False, "sink": "none", "reason": sink_reason, "cues": plan.feedback_cues}
        if not ready:
            return {"emitted": False, "sink": sink, "reason": trans_reason, "cues": ()}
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
        self.stop_all_audio(reason="shutdown")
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
