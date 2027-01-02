# -*- coding: utf-8 -*-
"""Delay Utilities & Unified `012` Digital Twin Cooldown + Takeover Engine (`WSP 3`, `WSP 62`)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import io
import json
import logging
import os
from pathlib import Path
import random
import sys
import threading
import time
from typing import Any, Dict, Optional, Tuple

if __name__ == "__main__" and sys.platform.startswith("win"):
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except (OSError, ValueError):
        pass

logger = logging.getLogger(__name__)

# Deterministic `012` cooldown action codes shared with `yt_dae_kernel` (`Blood v0.0.26`)
O12_CD_WORK = 0
O12_CD_HOLD_EXISTING = 1
O12_CD_MICRO_PAUSE = 2
O12_CD_SHORT_TEA = 3
O12_CD_MEDIUM_ERRAND = 4
O12_CD_LONG_AWAY = 5
O12_CD_CIRCADIAN_REST = 6
O12_CD_OFF_DAY = 7

ACTION_TO_REASON: Dict[int, str] = {
    O12_CD_WORK: "active",
    O12_CD_HOLD_EXISTING: "active_break",
    O12_CD_MICRO_PAUSE: "micro_pause",
    O12_CD_SHORT_TEA: "short",
    O12_CD_MEDIUM_ERRAND: "medium",
    O12_CD_LONG_AWAY: "long",
    O12_CD_CIRCADIAN_REST: "very_long",
    O12_CD_OFF_DAY: "off_day",
}

_SYS_RNG = random.SystemRandom()
_JST = timezone(timedelta(hours=9))
_REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_BREAK_STATE_PATH = (
    _REPO_ROOT / "modules" / "communication" / "video_comments" / "memory" / ".break_state.json"
)


class DelayUtils:
    """Exponential backoff, activity-poll throttling, and jitter helpers."""
    MIN_DELAY, MAX_DELAY, JITTER_FACTOR = 5.0, 1800.0, 0.1
    EXPONENTIAL_BACKOFF_BASE, MAX_BACKOFF_DELAY = 2.0, 300.0
    ACTIVITY_POLL_DELAYS_SECONDS = (60, 120, 240, 480, 960, 1920, 3600)

    @staticmethod
    def calculate_activity_poll_delay(previous_delay_seconds: int = 60, *, activity: Optional[bool] = None) -> int:
        if type(previous_delay_seconds) is not int or previous_delay_seconds not in DelayUtils.ACTIVITY_POLL_DELAYS_SECONDS:
            raise ValueError("invalid_activity_poll_delay_seconds")
        if activity is not None and type(activity) is not bool:
            raise ValueError("activity_must_be_bool_or_none")
        return previous_delay_seconds if activity is None else (60 if activity else min(previous_delay_seconds * 2, 3600))

    @staticmethod
    def calculate_enhanced_delay(
        active_users: int = 0,
        previous_delay: Optional[float] = None,
        consecutive_failures: int = 0,
        retry_count: int = 0,
        force_dev_delay: bool = False,
    ) -> float:
        """Enhanced delay calculation scaling from 5 seconds to 30 minutes based on activity."""
        if force_dev_delay:
            return 1.0
        if consecutive_failures == 0:
            base_delay = DelayUtils.MIN_DELAY
        elif consecutive_failures <= 5:
            base_delay = DelayUtils.MIN_DELAY * (1.5 ** consecutive_failures)
        elif consecutive_failures <= 10:
            base_delay = 60 + (30 * (consecutive_failures - 5))
        elif consecutive_failures <= 15:
            base_delay = 300 + ((consecutive_failures - 10) * 180)
        else:
            base_delay = min(1200 + ((consecutive_failures - 15) * 120), DelayUtils.MAX_DELAY)

        if active_users > 0:
            base_delay = DelayUtils.MIN_DELAY if active_users > 1000 else (DelayUtils.MIN_DELAY * 2 if active_users > 100 else (DelayUtils.MIN_DELAY * 4 if active_users > 10 else 30))

        if retry_count > 0:
            base_delay = min(base_delay * (DelayUtils.EXPONENTIAL_BACKOFF_BASE ** retry_count), DelayUtils.MAX_BACKOFF_DELAY)
        if previous_delay is not None and previous_delay > 0:
            base_delay = (base_delay * 0.3) + (previous_delay * 0.7)
        jitter = base_delay * DelayUtils.JITTER_FACTOR
        delay = max(DelayUtils.MIN_DELAY, min(base_delay + random.uniform(-jitter, jitter), DelayUtils.MAX_DELAY))
        if delay >= 60:
            logger.info(f"[THROTTLE] Intelligent throttle: {delay/60:.1f} minutes (failures: {consecutive_failures}, retry: {retry_count})")
        else:
            logger.debug(f"[DELAY] Delay: {delay:.1f}s (failures: {consecutive_failures}, retry: {retry_count})")
        return delay

    @staticmethod
    def calculate_circuit_breaker_delay(failure_count: int, timeout_seconds: int = 300) -> float:
        return timeout_seconds if failure_count <= 3 else timeout_seconds * (2 ** (failure_count - 3))

    @staticmethod
    def add_jitter_to_delay(base_delay: float, jitter_percent: float = 0.1) -> float:
        jitter = base_delay * jitter_percent
        return base_delay + random.uniform(-jitter, jitter)


def calculate_enhanced_delay(
    active_users: int = 0,
    previous_delay: Optional[float] = None,
    consecutive_failures: int = 0,
    retry_count: int = 0,
    force_dev_delay: bool = False,
) -> float:
    return DelayUtils.calculate_enhanced_delay(
        active_users, previous_delay, consecutive_failures, retry_count, force_dev_delay
    )


def _env_truthy(name: str, default: str = "true") -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "y", "on"}


def _is_isolated_unit_suite() -> bool:
    if os.getenv("YT_012_BREAK_STATE_FILE", "").strip():
        return False
    return "PYTEST_CURRENT_TEST" in os.environ or os.getenv("PYTHON_DOTENV_DISABLED") == "1"


def current_tokyo_hour(now_ts: Optional[float] = None) -> int:
    ts = float(now_ts if now_ts is not None else time.time())
    return datetime.fromtimestamp(ts, tz=_JST).hour


def sample_012_bounded_delay(
    min_sec: float,
    max_sec: float,
    *,
    skew_alpha: float = 2.2,
    skew_beta: float = 3.4,
) -> float:
    """Sample right-skewed `012` delay in `[min_sec, max_sec]`."""
    lo, hi = max(0.0, float(min_sec)), max(max(0.0, float(min_sec)), float(max_sec))
    return lo if hi <= lo else lo + (hi - lo) * max(0.0, min(1.0, _SYS_RNG.betavariate(max(0.2, skew_alpha), max(0.2, skew_beta))))


def sample_012_reaction_delay(base: float, variance: float = 0.5) -> float:
    """Right-skewed `012` reaction delay."""
    b, v = max(0.0, float(base)), max(0.0, float(variance))
    return b if (v == 0.0 or b == 0.0) else sample_012_bounded_delay(max(0.0, b * (1.0 - v)), max(0.0, b * (1.0 + v)))


def sample_012_inter_channel_delay(min_sec: float = 2.0, max_sec: float = 7.5) -> float:
    """Natural `012` pause when rotating from one channel check to the next."""
    base = sample_012_bounded_delay(min_sec, max_sec, skew_alpha=2.0, skew_beta=3.6)
    if not _is_isolated_unit_suite() and _SYS_RNG.random() < 0.14:
        return sample_012_bounded_delay(max_sec, max(max_sec + 1.0, 15.0), skew_alpha=1.8, skew_beta=3.0)
    return base


def sample_012_scrape_backoff(
    min_delay: float = 10.0,
    max_delay: float = 18.0,
    multiplier: float = 1.0,
) -> float:
    """Anti-bot HTTP scrape backoff with heavy-tail `012` distraction pauses on default live calls."""
    mult = max(float(multiplier), 1.0)
    lo = max(0.0, float(min_delay) * mult)
    hi = min(max(lo, float(max_delay) * mult), 60.0)
    custom_bounds = abs(float(min_delay) - 10.0) > 1e-6 or abs(float(max_delay) - 18.0) > 1e-6
    if (not custom_bounds) and (not _is_isolated_unit_suite()) and _SYS_RNG.random() < 0.18:
        tail_hi = min(max(hi, 36.0 * mult), 60.0)
        return sample_012_bounded_delay(hi, tail_hi, skew_alpha=1.8, skew_beta=3.2)
    return sample_012_bounded_delay(lo, hi, skew_alpha=2.2, skew_beta=3.2)


def _py_fallback_012_cooldown(
    *,
    flags: int,
    now_sec: int,
    break_until_sec: int,
    sessions_since_long_break: int,
    units_in_session: int,
    tokyo_hour: int,
    trigger_roll_bp: int,
    tier_roll_bp: int,
    dur_roll_bp: int,
) -> Tuple[int, int, int]:
    f = max(0, int(flags)) & 0xFFFF_FFFF
    clamped = max(0, min(250, int(sessions_since_long_break)))
    if (f & 1) == 0 or (f & 2) != 0:
        return (O12_CD_WORK, clamped, 0)
    now_s, brk_s = max(0, int(now_sec)), max(0, int(break_until_sec))
    if brk_s > now_s:
        return (O12_CD_HOLD_EXISTING, clamped, min(0xFFFF_FFFF_FFFF, brk_s - now_s))
    if (f & 4) == 0:
        return (O12_CD_WORK, clamped, 0)
    trig_bp = max(0, min(9999, int(trigger_roll_bp)))
    tier_bp = max(0, min(9999, int(tier_roll_bp)))
    dur_bp = max(0, min(10000, int(dur_roll_bp)))
    night = 1 <= (max(0, int(tokyo_hour)) % 24) <= 5
    if clamped >= 6:
        if night or tier_bp < 3500:
            return (O12_CD_CIRCADIAN_REST, 0, 14400 + (7200 * dur_bp) // 10000)
        return (O12_CD_LONG_AWAY, 0, 7200 + (7200 * dur_bp) // 10000)
    if (f & 8) != 0 and trig_bp < 500:
        return (O12_CD_OFF_DAY, 0, 64800 + (43200 * dur_bp) // 10000)
    chance = min(8800, 3000 + min(max(0, int(units_in_session)), 4) * 500 + min(clamped, 5) * 300 + (2200 if night else 0))
    nxt = min(250, clamped + 1)
    if trig_bp < chance:
        if tier_bp < (4000 if night else 1200):
            return (O12_CD_CIRCADIAN_REST, 0, 14400 + (7200 * dur_bp) // 10000)
        if tier_bp < (7000 if night else 3500):
            return (O12_CD_LONG_AWAY, 0, 7200 + (7200 * dur_bp) // 10000)
        if tier_bp < (8800 if night else 6500):
            return (O12_CD_MEDIUM_ERRAND, nxt, 2100 + (3300 * dur_bp) // 10000)
        return (O12_CD_SHORT_TEA, nxt, 900 + (1800 * dur_bp) // 10000)
    if (f & 16) != 0 and tier_bp < 2200:
        return (O12_CD_MICRO_PAUSE, nxt, 25 + (70 * dur_bp) // 10000)
    return (O12_CD_WORK, nxt, 0)


def evaluate_012_cooldown_decision(
    *,
    flags: int,
    now_sec: int,
    break_until_sec: int,
    sessions_since_long_break: int,
    units_in_session: int,
    tokyo_hour: int,
    trigger_roll_bp: int,
    tier_roll_bp: int,
    dur_roll_bp: int,
) -> Tuple[int, int, int]:
    """Dispatch `012` cooldown evaluation through `Blood v0.0.26` WASM in live runs or pure Python in unit suites."""
    if not _is_isolated_unit_suite() and "PYTEST_CURRENT_TEST" not in os.environ and os.getenv("PYTHON_DOTENV_DISABLED") != "1":
        try:
            from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
                evaluate_012_cooldown_live,
            )
            return evaluate_012_cooldown_live(
                flags=flags,
                now_sec=now_sec,
                break_until_sec=break_until_sec,
                sessions_since_long_break=sessions_since_long_break,
                units_in_session=units_in_session,
                tokyo_hour=tokyo_hour,
                trigger_roll_bp=trigger_roll_bp,
                tier_roll_bp=tier_roll_bp,
                dur_roll_bp=dur_roll_bp,
            )
        except Exception:
            pass
    return _py_fallback_012_cooldown(
        flags=flags,
        now_sec=now_sec,
        break_until_sec=break_until_sec,
        sessions_since_long_break=sessions_since_long_break,
        units_in_session=units_in_session,
        tokyo_hour=tokyo_hour,
        trigger_roll_bp=trigger_roll_bp,
        tier_roll_bp=tier_roll_bp,
        dur_roll_bp=dur_roll_bp,
    )


class O12DigitalTwinPacer:
    """Thread-safe shared `012` Digital Twin cooldown coordinator backed by `.break_state.json`."""

    def __init__(self, state_path: Optional[str | Path] = None) -> None:
        self._lock = threading.Lock()
        self._custom_path = Path(state_path) if state_path is not None else None
        self._loaded_source_key: Optional[str] = None
        self._mem_state: Dict[str, Any] = self._empty_state()

    @staticmethod
    def _empty_state() -> Dict[str, Any]:
        return {
            "on_break_until": 0.0, "on_break_started_at": 0.0,
            "sessions_since_long_break": 0, "last_break_reason": None, "total_breaks_taken": 0,
            "discovery_break_until": 0.0, "discovery_break_reason": None,
            "discovery_sweeps_since_roll": 0, "last_action_code": O12_CD_WORK, "last_updated": 0.0,
            "takeover_chrome_until": 0.0, "takeover_edge_until": 0.0, "takeover_reason": None,
        }

    def _resolve_state_path(self) -> Optional[Path]:
        if self._custom_path is not None:
            return self._custom_path
        override = os.getenv("YT_012_BREAK_STATE_FILE", "").strip()
        if override:
            return Path(override)
        if _is_isolated_unit_suite():
            return None
        return DEFAULT_BREAK_STATE_PATH

    @staticmethod
    def cooldowns_enabled() -> bool:
        return _env_truthy("YT_012_COOLDOWNS_ENABLED", "true") and _env_truthy(
            "YT_COMMENT_RANDOM_BREAKS_ENABLED", "true"
        )

    def _load_locked(self) -> Dict[str, Any]:
        target = self._resolve_state_path()
        source_key = str(target) if target is not None else "__isolated_ephemeral__"
        if source_key != self._loaded_source_key:
            self._mem_state = self._empty_state()
            self._loaded_source_key = source_key
        if target is None:
            if self._custom_path is None and _is_isolated_unit_suite():
                return self._empty_state()
            return dict(self._mem_state)
        if not target.is_file():
            self._mem_state = self._empty_state()
            return dict(self._mem_state)
        try:
            data = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                merged = self._empty_state()
                merged["on_break_until"] = float(data.get("on_break_until") or 0.0)
                merged["on_break_started_at"] = float(data.get("on_break_started_at") or 0.0)
                merged["sessions_since_long_break"] = int(data.get("sessions_since_long_break") or 0)
                merged["last_break_reason"] = data.get("last_break_reason")
                merged["total_breaks_taken"] = int(data.get("total_breaks_taken") or 0)
                merged["discovery_break_until"] = float(data.get("discovery_break_until") or 0.0)
                merged["discovery_break_reason"] = data.get("discovery_break_reason")
                merged["discovery_sweeps_since_roll"] = int(data.get("discovery_sweeps_since_roll") or 0)
                merged["last_action_code"] = int(data.get("last_action_code") or O12_CD_WORK)
                merged["last_updated"] = float(data.get("last_updated") or 0.0)
                merged["takeover_chrome_until"] = float(data.get("takeover_chrome_until") or 0.0)
                merged["takeover_edge_until"] = float(data.get("takeover_edge_until") or 0.0)
                merged["takeover_reason"] = data.get("takeover_reason")
                self._mem_state = merged
        except Exception as exc:
            logger.debug("[012-COOLDOWN] State read fallback: %s", exc)
        return dict(self._mem_state)

    def _save_locked(self, state: Dict[str, Any]) -> None:
        state["last_updated"] = time.time()
        self._mem_state = dict(state)
        target = self._resolve_state_path()
        if target is None:
            return
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp = target.with_suffix(target.suffix + ".tmp")
            tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
            os.replace(tmp, target)
        except Exception as exc:
            logger.debug("[012-COOLDOWN] State save fallback: %s", exc)

    def load_comment_break_fields(self) -> Dict[str, Any]:
        with self._lock:
            st = self._load_locked()
        return {
            "on_break_until": float(st.get("on_break_until") or 0.0),
            "sessions_since_long_break": int(st.get("sessions_since_long_break") or 0),
            "last_break_reason": st.get("last_break_reason"),
            "total_breaks_taken": int(st.get("total_breaks_taken") or 0),
        }

    def save_comment_break_fields(
        self, *, on_break_until: float, sessions_since_long_break: int,
        last_break_reason: Optional[str], total_breaks_taken: int,
    ) -> None:
        with self._lock:
            st = self._load_locked()
            st["on_break_until"] = float(on_break_until or 0.0)
            st["sessions_since_long_break"] = max(0, int(sessions_since_long_break or 0))
            st["last_break_reason"] = last_break_reason
            st["total_breaks_taken"] = max(0, int(total_breaks_taken or 0))
            self._save_locked(st)

    def clear_active_cooldown(self, *, reason: str = "stream_trigger", surface: str = "all") -> None:
        """Clear active break deadlines immediately (e.g. on manual StreamTrigger or live broadcast)."""
        with self._lock:
            st = self._load_locked()
            changed = False
            if surface in ("all", "discovery") and float(st.get("discovery_break_until") or 0.0) > 0.0:
                st["discovery_break_until"] = 0.0
                st["discovery_break_reason"] = None
                st["discovery_sweeps_since_roll"] = 0
                changed = True
            if surface in ("all", "comments") and float(st.get("on_break_until") or 0.0) > 0.0:
                st["on_break_until"] = 0.0
                changed = True
            if changed:
                st["last_action_code"] = O12_CD_WORK
                self._save_locked(st)
                logger.info("[012-COOLDOWN] Cleared active %s cooldown (%s)", surface, reason)

    @staticmethod
    def _discovery_cap_sec(jst_hr: int) -> float:
        default_cap = "600" if (1 <= (jst_hr % 24) <= 5) else "180"
        try:
            return max(60.0, float(os.getenv("YT_012_DISCOVERY_MAX_BREAK_SEC", default_cap)))
        except ValueError:
            return 180.0

    def get_active_cooldown(
        self, *, now_ts: Optional[float] = None, live_override: bool = False, surface: str = "comments",
    ) -> Tuple[bool, float, Optional[str]]:
        now_val = float(now_ts if now_ts is not None else time.time())
        jst_hr = current_tokyo_hour(now_val)
        enabled = self.cooldowns_enabled()
        with self._lock:
            st = self._load_locked()
        c_until = float(st.get("on_break_until") or 0.0)
        d_until = float(st.get("discovery_break_until") or 0.0)
        if surface == "discovery":
            c_started = float(st.get("on_break_started_at") or st.get("last_updated") or now_val)
            c_disc_until = min(c_until, c_started + self._discovery_cap_sec(jst_hr)) if c_until > 0 else 0.0
            if d_until >= c_disc_until and d_until > 0:
                brk_until = d_until
                brk_reason = st.get("discovery_break_reason") or st.get("last_break_reason") or "short"
            else:
                brk_until = c_disc_until
                brk_reason = st.get("last_break_reason") or "short"
        else:
            from modules.communication.video_comments.src.m2j_comment_triage import apply_comment_break_cap
            brk_until = apply_comment_break_cap(c_until, st, now_val)
            brk_reason = st.get("last_break_reason") or "short"
        act, _, wait_sec = evaluate_012_cooldown_decision(
            flags=(1 if enabled else 0) | (2 if live_override else 0),
            now_sec=int(now_val),
            break_until_sec=int(brk_until) if brk_until > 0 else 0,
            sessions_since_long_break=int(st.get("sessions_since_long_break") or 0),
            units_in_session=0,
            tokyo_hour=current_tokyo_hour(now_val),
            trigger_roll_bp=5000,
            tier_roll_bp=5000,
            dur_roll_bp=5000,
        )
        if act == O12_CD_HOLD_EXISTING and wait_sec > 0:
            rem = max(0.0, brk_until - now_val) or float(wait_sec)
            return (True, rem, str(brk_reason))
        return (False, 0.0, None)

    def roll_session_cooldown(
        self, *, units_in_session: int = 1, live_override: bool = False,
        allow_micro_pause: bool = False, allow_off_day: Optional[bool] = None,
        now_ts: Optional[float] = None, trigger_roll_bp: Optional[int] = None,
        tier_roll_bp: Optional[int] = None, dur_roll_bp: Optional[int] = None,
    ) -> Dict[str, Any]:
        now_val = float(now_ts if now_ts is not None else time.time())
        enabled = self.cooldowns_enabled()
        off_day_ok = _env_truthy("YT_COMMENT_ALLOW_OFF_DAY_BREAK", "false") if allow_off_day is None else bool(allow_off_day)
        trig = _SYS_RNG.randint(0, 9999) if trigger_roll_bp is None else int(trigger_roll_bp)
        tier = _SYS_RNG.randint(0, 9999) if tier_roll_bp is None else int(tier_roll_bp)
        dur = int(round(_SYS_RNG.betavariate(2.0, 2.6) * 10000)) if dur_roll_bp is None else int(dur_roll_bp)
        jst_hr = current_tokyo_hour(now_val)
        flags = (1 if enabled else 0) | (2 if live_override else 0) | 4 | (8 if off_day_ok else 0) | (16 if allow_micro_pause else 0)
        with self._lock:
            st = self._load_locked()
            brk_until = float(st.get("on_break_until") or 0.0)
            act, next_streak, wait_sec = evaluate_012_cooldown_decision(
                flags=flags,
                now_sec=int(now_val),
                break_until_sec=int(brk_until) if brk_until > 0 else 0,
                sessions_since_long_break=int(st.get("sessions_since_long_break") or 0),
                units_in_session=max(0, int(units_in_session)),
                tokyo_hour=jst_hr,
                trigger_roll_bp=trig,
                tier_roll_bp=tier,
                dur_roll_bp=dur,
            )
            reason = ACTION_TO_REASON.get(act, "short")
            st["sessions_since_long_break"] = int(next_streak)
            st["last_action_code"] = int(act)
            st["discovery_sweeps_since_roll"] = 0
            if act >= O12_CD_SHORT_TEA and wait_sec > 0:
                st["on_break_started_at"] = now_val
                st["on_break_until"] = now_val + float(wait_sec)
                st["last_break_reason"] = reason
                st["total_breaks_taken"] = int(st.get("total_breaks_taken") or 0) + 1
            self._save_locked(st)
        on_brk = act in {
            O12_CD_HOLD_EXISTING, O12_CD_SHORT_TEA, O12_CD_MEDIUM_ERRAND,
            O12_CD_LONG_AWAY, O12_CD_CIRCADIAN_REST, O12_CD_OFF_DAY,
        } and wait_sec > 0
        return {
            "action": act,
            "reason": st.get("last_break_reason") if act == O12_CD_HOLD_EXISTING else reason,
            "on_break": on_brk,
            "wait_sec": float(wait_sec),
            "on_break_until": float(st.get("on_break_until") or 0.0),
            "sessions_since_long_break": int(st.get("sessions_since_long_break") or 0),
            "total_breaks_taken": int(st.get("total_breaks_taken") or 0),
            "tokyo_hour": jst_hr,
        }

    def record_discovery_sweep(
        self, *, found_live: bool = False, live_override: bool = False, now_ts: Optional[float] = None
    ) -> Dict[str, Any]:
        now_val = float(now_ts if now_ts is not None else time.time())
        jst_hr = current_tokyo_hour(now_val)
        if found_live or live_override or not self.cooldowns_enabled():
            return {"action": O12_CD_WORK, "reason": "active", "on_break": False, "wait_sec": 0.0, "tokyo_hour": jst_hr}
        active, rem, reason = self.get_active_cooldown(now_ts=now_val, live_override=False, surface="discovery")
        if active:
            return {"action": O12_CD_HOLD_EXISTING, "reason": reason or "short", "on_break": True, "wait_sec": rem, "tokyo_hour": jst_hr}
        try:
            sweeps_target = max(1, int(os.getenv("YT_012_SWEEPS_PER_SESSION", "12")))
        except ValueError:
            sweeps_target = 12
        disc_cap_sec = self._discovery_cap_sec(jst_hr)
        with self._lock:
            st = self._load_locked()
            sweeps = int(st.get("discovery_sweeps_since_roll") or 0) + 1
            if sweeps < sweeps_target:
                st["discovery_sweeps_since_roll"] = sweeps
                self._save_locked(st)
                if not _is_isolated_unit_suite() and _SYS_RNG.random() < 0.22:
                    micro = sample_012_bounded_delay(25.0, 85.0, skew_alpha=2.0, skew_beta=3.0)
                    return {"action": O12_CD_MICRO_PAUSE, "reason": "micro_pause", "on_break": False, "wait_sec": micro, "tokyo_hour": jst_hr}
                return {"action": O12_CD_WORK, "reason": "active", "on_break": False, "wait_sec": 0.0, "tokyo_hour": jst_hr}

            act, _, wait_sec = evaluate_012_cooldown_decision(
                flags=1 | 4 | 16,
                now_sec=int(now_val),
                break_until_sec=0,
                sessions_since_long_break=min(5, int(st.get("sessions_since_long_break") or 0)),
                units_in_session=1,
                tokyo_hour=jst_hr,
                trigger_roll_bp=_SYS_RNG.randint(0, 9999),
                tier_roll_bp=_SYS_RNG.randint(0, 9999),
                dur_roll_bp=int(round(_SYS_RNG.betavariate(2.0, 2.6) * 10000)),
            )
            st["discovery_sweeps_since_roll"] = 0
            st["last_action_code"] = int(act)
            reason = ACTION_TO_REASON.get(act, "short")
            eff_wait = min(float(wait_sec), disc_cap_sec) if act >= O12_CD_SHORT_TEA else float(wait_sec)
            if act >= O12_CD_SHORT_TEA and eff_wait > 0:
                st["discovery_break_until"] = now_val + eff_wait
                st["discovery_break_reason"] = reason
            self._save_locked(st)
        return {
            "action": act,
            "reason": reason,
            "on_break": act >= O12_CD_SHORT_TEA and eff_wait > 0,
            "wait_sec": eff_wait,
            "tokyo_hour": jst_hr,
        }

    def trigger_012_takeover_cooldown(
        self, *, browser: str = "chrome", reason: str = "012_takeover",
        duration_sec: Optional[float] = None, now_ts: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Put `browser` Studio automation on cooldown when 012 takes manual control (not bypassed by live_override)."""
        now_val = float(now_ts if now_ts is not None else time.time())
        bkey = "edge" if "edge" in str(browser or "").lower() else "chrome"
        if duration_sec is not None:
            wait_sec = max(30.0, float(duration_sec))
        else:
            base = float(os.getenv("YT_012_TAKEOVER_COOLDOWN_SEC", "600") or "600")
            wait_sec = sample_012_bounded_delay(base * 0.8, base * 1.3)
        field_key = f"takeover_{bkey}_until"
        with self._lock:
            st = self._load_locked()
            st[field_key] = max(float(st.get(field_key) or 0.0), now_val + wait_sec)
            st["takeover_reason"] = str(reason or "012_takeover")
            self._save_locked(st)
        return {"browser": bkey, "on_takeover": True, "wait_sec": round(st[field_key] - now_val, 1), "reason": st["takeover_reason"]}

    def get_browser_takeover_cooldown(
        self, browser: str = "chrome", *, now_ts: Optional[float] = None,
    ) -> Tuple[bool, float, Optional[str]]:
        now_val = float(now_ts if now_ts is not None else time.time())
        bkey = "edge" if "edge" in str(browser or "").lower() else "chrome"
        with self._lock:
            st = self._load_locked()
        until = float(st.get(f"takeover_{bkey}_until") or 0.0)
        if until > now_val:
            return (True, round(until - now_val, 1), str(st.get("takeover_reason") or "012_takeover"))
        return (False, 0.0, None)

    def snapshot(self, *, now_ts: Optional[float] = None) -> Dict[str, Any]:
        now_val = float(now_ts if now_ts is not None else time.time())
        with self._lock:
            st = self._load_locked()
        enabled = self.cooldowns_enabled()
        c_rem = max(0.0, float(st.get("on_break_until") or 0.0) - now_val) if enabled else 0.0
        d_rem = max(0.0, float(st.get("discovery_break_until") or 0.0) - now_val) if enabled else 0.0
        return {
            "enabled": enabled,
            "on_break": c_rem > 0.0,
            "remaining_sec": round(c_rem, 1),
            "reason": st.get("last_break_reason") if c_rem > 0.0 else None,
            "discovery_on_break": d_rem > 0.0,
            "discovery_remaining_sec": round(d_rem, 1),
            "discovery_reason": st.get("discovery_break_reason") if d_rem > 0.0 else None,
            "sessions_since_long_break": int(st.get("sessions_since_long_break") or 0),
            "total_breaks_taken": int(st.get("total_breaks_taken") or 0),
            "discovery_sweeps_since_roll": int(st.get("discovery_sweeps_since_roll") or 0),
            "tokyo_hour": current_tokyo_hour(now_val),
        }


_DEFAULT_PACER = O12DigitalTwinPacer()


def get_012_pacer() -> O12DigitalTwinPacer:
    return _DEFAULT_PACER
