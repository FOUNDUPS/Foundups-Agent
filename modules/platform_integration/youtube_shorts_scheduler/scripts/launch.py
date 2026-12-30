#!/usr/bin/env python3
"""
YouTube Shorts Scheduler - Launch Script

WSP 62 Compliance: Extracted to scripts/launch.py for main.py integration.

Browser Port Routing:
- Chrome (9222): Registry-driven
- Edge (9223): Registry-driven

Usage:
    from modules.platform_integration.youtube_shorts_scheduler.scripts.launch import run_shorts_scheduler
    run_shorts_scheduler(mode="enhance")

    # Multi-channel rotation (Edge)
    run_multi_channel_scheduler(browser="edge", mode="schedule")
"""

import logging
from typing import Optional, List
from modules.infrastructure.shared_utilities import youtube_channel_registry as _yt_registry
from modules.infrastructure.shared_utilities.youtube_channel_registry import (
    get_channel_by_key,
    get_channels,
    get_channels_readonly,
    group_channels_by_browser,
    registry_signature,
)

logger = logging.getLogger(__name__)

# WRE CoT preflight - recursive enforcement after watch period
try:
    from modules.infrastructure.wre_core.src.dae_preflight import run_dae_preflight
    _WRE_PREFLIGHT_AVAILABLE = True
except ImportError:
    _WRE_PREFLIGHT_AVAILABLE = False
    run_dae_preflight = None

def _build_browser_channels() -> dict:
    grouped = {"chrome": [], "edge": []}
    for ch in get_channels_readonly(role="shorts"):
        browser = (ch.get("browser") or {}).get("comment_browser", "chrome")
        grouped.setdefault(browser, []).append(ch["key"])
    return grouped


# Browser-channel mappings for rotation (registry-driven, hot-reloaded on youtube_channels.json edit)
BROWSER_CHANNELS = _build_browser_channels()
_LAST_BROWSER_REGISTRY_PATH = str(_yt_registry._REGISTRY_PATH)
_LAST_BROWSER_REGISTRY_SIG = registry_signature()


def _get_browser_channels() -> dict:
    """Refresh BROWSER_CHANNELS in-place only when the active youtube_channels.json changes on disk."""
    global _LAST_BROWSER_REGISTRY_PATH, _LAST_BROWSER_REGISTRY_SIG
    cur_path = str(_yt_registry._REGISTRY_PATH)
    sig = registry_signature()
    if cur_path != _LAST_BROWSER_REGISTRY_PATH:
        _LAST_BROWSER_REGISTRY_PATH = cur_path
        _LAST_BROWSER_REGISTRY_SIG = sig
        return BROWSER_CHANNELS
    if sig != _LAST_BROWSER_REGISTRY_SIG:
        _LAST_BROWSER_REGISTRY_SIG = sig
        fresh = _build_browser_channels()
        BROWSER_CHANNELS.clear()
        BROWSER_CHANNELS.update(fresh)
    return BROWSER_CHANNELS

BROWSER_PORTS = {
    "chrome": 9222,
    "edge": 9223,
}

# LEGACY bare per-account fallback slots (overnight-heavy, NO US-peak / tz
# awareness). RETAINED for reference only -- the long-form path now uses the
# canonical US-ET peak slots (peak_window.get_peak_slots_et) DST-converted to
# each channel's Studio-account tz, identical to the shorts path
# (LONG_FORM_TZ_PEAK_WINDOW_PHASE1, #847 follow-up). Do not reintroduce these
# as a long-form source; they publish off the US peak for non-ET channels.
_DEFAULT_TIME_SLOTS_FALLBACK = [
    "12:00 AM", "3:00 AM", "6:00 AM", "9:00 AM",
    "12:00 PM", "3:00 PM", "6:00 PM", "9:00 PM",
]


# ---------------------------------------------------------------------------
# Scheduling pre-check cache
# Remembers whether a channel had unlisted videos on the previous cycle.
# If the last cycle found ZERO unlisted videos (not just "all already
# scheduled" — truly empty), skip the channel for a cooldown period to
# avoid a wasteful 30s account-swap + navigate + filter round-trip.
# ---------------------------------------------------------------------------
import json
import os
import time as _time
from pathlib import Path

_SCHEDULE_CACHE_PATH = Path(__file__).resolve().parent.parent / "memory" / "channel_schedule_cache.json"
_SKIP_COOLDOWN_SECONDS = int(os.getenv("YT_SCHEDULE_SKIP_COOLDOWN", "1800"))  # 30 min base
_MAX_EMPTY_COOLDOWN_SECONDS = int(os.getenv("YT_EMPTY_CHANNEL_MAX_COOLDOWN", "14400"))  # 4h cap for repeated empty audits


def _extract_studio_channel_id(url: object) -> Optional[str]:
    """Extract the `UC...` channel ID from a channel-scoped YouTube Studio URL, or None."""
    if not isinstance(url, str) or not url.strip():
        return None
    from urllib.parse import urlsplit
    parts = [p for p in urlsplit(url.strip()).path.split("/") if p]
    if len(parts) >= 2 and parts[0] == "channel" and parts[1].startswith("UC"):
        return parts[1]
    return None


def _can_restore_origin_without_account_split(origin_url: object, current_url: object) -> bool:
    """Allow raw `driver.get(origin_url)` only when it will not split Studio Brand-Account cookies."""
    origin_cid = _extract_studio_channel_id(origin_url)
    current_cid = _extract_studio_channel_id(current_url)
    if origin_cid and current_cid and origin_cid != current_cid:
        return False
    return True


def _load_schedule_cache() -> dict:
    """Load the per-channel scheduling cache."""
    try:
        if _SCHEDULE_CACHE_PATH.exists():
            return json.loads(_SCHEDULE_CACHE_PATH.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _save_schedule_cache(cache: dict) -> None:
    """Persist the per-channel scheduling cache and refresh the WSP 15 DAE Memex."""
    try:
        _SCHEDULE_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        _SCHEDULE_CACHE_PATH.write_text(
            json.dumps(cache, indent=2), encoding="utf-8"
        )
    except Exception as e:
        print(f"[CACHE] Warning: could not save schedule cache: {e}")
    try:
        from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
            refresh_all_channels_memex,
        )
        refresh_all_channels_memex(persist=True)
    except Exception:
        pass


def _channel_empty_cooldown_seconds(entry: Optional[dict]) -> float:
    """Adaptive exponential backoff (30m -> 1h -> 2h -> 4h) for channels repeatedly auditing at 0 unlisted videos."""
    base = float(_SKIP_COOLDOWN_SECONDS)
    max_cd = max(base, float(_MAX_EMPTY_COOLDOWN_SECONDS))
    if not isinstance(entry, dict):
        return base
    try:
        streak = max(1, int(entry.get("consecutive_empty_passes", 1) or 1))
    except (TypeError, ValueError):
        streak = 1
    return min(max_cd, base * (2 ** min(streak - 1, 6)))


def _is_verified_empty_channel(channel_key: str, cache: Optional[dict], *, channel_id: str = None) -> bool:
    """True when the latest verified catalog audit confirmed 0 unlisted videos for this exact channel_id."""
    if not isinstance(cache, dict):
        return False
    entry = cache.get(channel_key)
    if not isinstance(entry, dict):
        return False
    expected = channel_id or (get_channel_by_key(channel_key) or {}).get("id")
    if not expected or entry.get("channel_id") != expected or entry.get("inventory_complete") is not True:
        return False
    return entry.get("last_unlisted_count", -1) == 0


def _should_skip_channel(channel_key: str, cache: dict, *, channel_id: str = None) -> bool:
    """
    Return True if this channel is currently in its WSP 15 complete-channel timeout (6h -> 12h),
    OR had 0 unlisted videos on the last cycle and its adaptive empty-audit cooldown hasn't expired yet.

    Channels that had videos (even if all were already-scheduled "skips")
    are NEVER skipped unless explicitly placed in complete-channel timeout.
    """
    try:
        from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
            is_channel_in_complete_timeout,
        )
        in_to, _ = is_channel_in_complete_timeout(channel_key, channel_id=channel_id)
        if in_to:
            return True
    except Exception:
        pass
    if not _is_verified_empty_channel(channel_key, cache, channel_id=channel_id):
        return False
    entry = cache.get(channel_key) or {}
    last_ts = entry.get("last_checked_ts", 0)
    elapsed = _time.time() - last_ts
    return elapsed < _channel_empty_cooldown_seconds(entry)


def _record_channel_result(channel_key: str, cache: dict, unlisted_count: int, skipped_count: int,
                           *, channel_id: str = None, inventory_complete: bool = False) -> None:
    """Record this cycle's result and update consecutive_empty_passes for adaptive backoff."""
    resolved_id = channel_id or (get_channel_by_key(channel_key) or {}).get("id")
    prev = cache.get(channel_key) if isinstance(cache, dict) else None
    prev_streak = 0
    if isinstance(prev, dict) and prev.get("channel_id") == resolved_id:
        try:
            prev_streak = max(0, int(prev.get("consecutive_empty_passes", 0) or 0))
        except (TypeError, ValueError):
            prev_streak = 0
    if inventory_complete is True and unlisted_count == 0:
        streak = prev_streak + 1
    elif unlisted_count > 0:
        streak = 0
    else:
        streak = prev_streak
    cache[channel_key] = {
        "channel_id": resolved_id,
        "inventory_complete": inventory_complete is True,
        "settled_empty": inventory_complete is True and unlisted_count == 0,
        "consecutive_empty_passes": streak,
        "last_unlisted_count": unlisted_count,
        "last_skipped_count": skipped_count,
        "last_checked_ts": _time.time(),
        "last_checked": __import__("datetime").datetime.now().isoformat(),
    }


# ---------------------------------------------------------------------------
# Schedule-priority steering (SHORTS_PRIORITY_WIRING_PHASE1 +
#                             YOUTUBE_SHORTS_ROTATION_LIVE_SCHEDULE_SIGNAL_PRIORITY_PHASE1 +
#                             YOUTUBE_ROTATION_UNIFIED_SHORTS_VIDEOS_SIGNAL_PHASE1)
#
# Flag-gated, default-off, fallback-safe. When YT_SCHEDULE_PRIORITY_ENABLED=1
# we consume the read-only `what_should_i_schedule` ranking (deficit per channel
# over the upcoming window) to (a) process the highest-need channel first and
# (b) DROP channels whose deficit==0 (already at the hard cap -> nothing to
# schedule, so no work is lost by skipping them). On ANY error we return the
# ORIGINAL channel order unchanged -> the scheduler never breaks. This only
# orders/skips; it never mutates schedule content.
#
# LIVE SIGNAL WIRING: When BOTH YT_SCHEDULE_PRIORITY_ENABLED=1 AND
# YT_LIVE_SCHEDULE_SIGNAL_ENABLED=1 AND a driver is supplied, the ranking uses
# the live 'Has schedule' DOM check (shorts_live_schedule_signal) as the count
# source instead of the offline tracker JSON. A channel that the live signal
# confirms has 0 scheduled items gets a maximum-deficit override (ranks FIRST
# regardless of what the tracker holds). If the live check fails for any channel
# or the flag is off, that channel falls back to the offline tracker count
# transparently (never drops a channel from the ranking).
#
# VIDEOS LIVE SIGNAL (YOUTUBE_ROTATION_UNIFIED_SHORTS_VIDEOS_SIGNAL_PHASE1):
# When YT_VIDEO_PROCESSING_ENABLED=1 a parallel videos ranking is computed using
# the same build_live_count_fn factory with content_type="upload". Result is
# stored in _videos_ranking_result for the video loop to consume (priority-only;
# no upload scheduling behavior changes). If this second ranking fails entirely,
# the videos loop falls back to original channel order (safe).
# Decision: IF Shorts=0 AND Videos=0 -> Shorts first (deterministic).
# ---------------------------------------------------------------------------

# Module-level pass-local store for the videos priority ranking.
# Set by _prioritize_channels; consumed by the video loop in run_multi_channel_scheduler.
# Reset to None at the start of each call to _prioritize_channels to ensure no
# cross-pass contamination. Thread safety: the channel rotation loop is single-threaded
# per browser pass so a module-level dict is sufficient.
_pass_video_ranking: "dict[str, list]" = {}


def _refill_rotation(channels, target, *, schedule_cache: Optional[dict] = None):
    """Prioritize least-stocked active calendars while demoting verified 0-unlisted channels and
    tie-breaking by cached unlisted backlog (so high-backlog channels like Move2Japan outrank idle peers)."""
    if target <= 0:
        return list(channels), {}
    from modules.communication.livechat.src.operator_command_queue import get_unresolved_scheduling_claims
    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker
    include_uploads = os.getenv("YT_VIDEO_PROCESSING_ENABLED", "false").lower() in ("1", "true", "yes")
    observed = {}
    native_by_key = {}
    for key in dict.fromkeys(channels):
        try:
            channel = get_channel_by_key(key)
            native = channel["id"]
            native_by_key[key] = native
            # Both browser workers and the command watcher share the manifest lock.
            # Retry a busy read only. No edit or reservation runs in this loop.
            for attempt in range(4):
                try:
                    claims = get_unresolved_scheduling_claims(native)
                    break
                except TimeoutError:
                    if attempt == 3:
                        raise
                    _time.sleep(0.05 * (attempt + 1))
            unresolved_ids = {q["video_id"] for q in claims}
            shorts_count = ScheduleTracker(native).confirmed_future_count(
                channel["timezone"], unresolved=unresolved_ids
            )
            upload_count = 0
            if include_uploads and "upload" in (channel.get("content_types") or ()):
                up_tracker = ScheduleTracker(native, content_type="upload")
                if up_tracker.tracker_file.exists():
                    up_confirmed = up_tracker.confirmed_future_count(
                        channel["timezone"], unresolved=unresolved_ids
                    )
                    if up_confirmed is not None:
                        upload_count = up_confirmed
            observed[key] = None if shorts_count is None else (shorts_count + upload_count)
        except Exception as exc:
            logger.info("[ROTATION] Future inventory unknown for %s (%s)", key, type(exc).__name__)
            observed[key] = None
        logger.info("[ROTATION] %s confirmed_future=%s minimum=%d", key, observed[key], target)

    def _in_complete_timeout(key, native):
        try:
            from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
                is_channel_in_complete_timeout,
            )
            in_to, _ = is_channel_in_complete_timeout(key, channel_id=native)
            return bool(in_to)
        except Exception:
            return False

    if not isinstance(schedule_cache, dict) or not schedule_cache:
        return sorted(
            channels,
            key=lambda key: (1 if _in_complete_timeout(key, native_by_key.get(key)) else 0, min(observed[key] or 0, target)),
        ), observed

    def _workload_key(key):
        native = native_by_key.get(key)
        is_empty = _is_verified_empty_channel(key, schedule_cache, channel_id=native) or _in_complete_timeout(key, native)
        entry = schedule_cache.get(key) if isinstance(schedule_cache.get(key), dict) else {}
        cached_unlisted = 0
        if native and entry.get("channel_id") == native:
            try:
                cached_unlisted = max(0, int(entry.get("last_unlisted_count", 0) or 0))
            except (TypeError, ValueError):
                cached_unlisted = 0
        return (1 if is_empty else 0, min(observed[key] or 0, target), -cached_unlisted)

    return sorted(channels, key=_workload_key), observed


def _prioritize_channels(channels: "list[str]", driver=None) -> "list[str]":
    """Reorder `channels` (channel KEYS) highest scheduling-need first and drop
    deficit==0 channels, gated on YT_SCHEDULE_PRIORITY_ENABLED.

    When YT_LIVE_SCHEDULE_SIGNAL_ENABLED=1 AND a driver is provided, the
    ranking substitutes the live shorts_live_schedule_signal count for the
    offline tracker count (deficit override when live says 0). If the live
    check is disabled, unavailable, or fails for a channel, the offline tracker
    count is used for that channel (fallback contract, never breaks).

    When YT_VIDEO_PROCESSING_ENABLED=1, also computes a videos ranking
    (content_type="upload") and stores it in _pass_video_ranking for the video
    loop to consume. Videos ranking failure falls back gracefully; Shorts ranking
    is NEVER affected by the videos ranking pass.

    Args:
        channels: original rotation order (list of registry channel keys).
        driver: optional Selenium WebDriver (already connected) for the live
                DOM check. None -> offline tracker only (existing behavior).

    Returns:
        Reordered+filtered keys when the flag is on and ranking succeeds;
        otherwise the ORIGINAL `channels` list (fallback-safe, default-off).
    """
    # Reset the pass-local video ranking at the start of each call.
    _pass_video_ranking.clear()

    if os.getenv("YT_SCHEDULE_PRIORITY_ENABLED", "0") != "1":
        return channels

    try:
        from modules.platform_integration.youtube_shorts_scheduler.skillz.what_should_i_schedule.executor import (
            build_live_count_fn,
            rank_channels_by_need,
        )
        from modules.infrastructure.shared_utilities.youtube_channel_registry import (
            get_channels,
        )

        # Map channel_id -> key for the shorts channels so we can translate the
        # ranking (which is keyed by channel_id) back onto the rotation keys.
        id_to_key = {
            ch.get("id"): ch.get("key")
            for ch in get_channels(role="shorts")
            if ch.get("id") and ch.get("key")
        }

        # LIVE SIGNAL (SHORTS): when the flag is on AND a driver is available,
        # build the live-aware count_fn for shorts. On any import error fall back
        # gracefully (None -> rank_channels_by_need uses the offline tracker).
        live_count_fn = None
        live_signal_active = False
        shorts_count_source = "offline_tracker"
        if driver is not None and os.getenv("YT_LIVE_SCHEDULE_SIGNAL_ENABLED", "0") == "1":
            try:
                live_count_fn = build_live_count_fn(driver, content_type="short")
                live_signal_active = True
                shorts_count_source = "live"
                logger.info("[PRIORITY] live schedule signal ACTIVE (YT_LIVE_SCHEDULE_SIGNAL_ENABLED=1)")
            except Exception as _live_exc:
                logger.warning(
                    "[PRIORITY] build_live_count_fn(short) failed; using offline tracker: %s", _live_exc,
                )

        # Build kwargs: inject live_count_fn only when available.
        rank_kwargs: "dict" = {}
        if live_count_fn is not None:
            rank_kwargs["count_fn"] = live_count_fn

        ranking = rank_channels_by_need(**rank_kwargs)  # read-only; tracker or live

        logger.info(
            "[PRIORITY] shorts ranking source=%s channels=%d",
            shorts_count_source,
            len(ranking),
        )

        # Walk the ranking in need order; keep only keys present in this
        # browser's rotation and whose deficit > 0 (something to schedule).
        original = list(channels)
        original_set = set(original)
        ordered: "list[str]" = []
        skipped: "list[str]" = []
        seen: set = set()

        # Per-channel breadcrumb data (Addendum G).
        channel_breadcrumbs: "dict[str, dict]" = {}

        for row in ranking:
            key = id_to_key.get(row.get("channel_id"))
            if key is None or key not in original_set or key in seen:
                continue
            seen.add(key)
            ch_deficit = int(row.get("total_deficit", 0))
            channel_breadcrumbs[key] = {
                "shorts_live_count": row.get("total_deficit"),
                "shorts_count_source": shorts_count_source,
            }
            if ch_deficit > 0:
                ordered.append(key)
            else:
                skipped.append(key)

        # Any rotation key the ranking didn't cover (registry/ranking drift):
        # keep it, in original order, so we never silently drop real work.
        uncovered = [k for k in original if k not in seen]
        result = ordered + uncovered

        if not result:
            # Everything was deficit==0 (or ranking covered nothing actionable).
            # Don't hand the scheduler an empty list -- fall back to original.
            logger.info("[PRIORITY] all channels at cap (deficit==0); using original order")
            return original

        # VIDEOS LIVE SIGNAL (YOUTUBE_ROTATION_UNIFIED_SHORTS_VIDEOS_SIGNAL_PHASE1):
        # Only run when YT_VIDEO_PROCESSING_ENABLED=1 AND driver available AND live
        # signal enabled. Failure of this block MUST NOT affect Shorts ranking/result.
        # Addendum F: does NOT enable video processing, does NOT change scheduling.
        video_processing_enabled = os.getenv("YT_VIDEO_PROCESSING_ENABLED", "false").lower() in (
            "1", "true", "yes"
        )
        if video_processing_enabled and driver is not None and os.getenv(
            "YT_LIVE_SCHEDULE_SIGNAL_ENABLED", "0"
        ) == "1":
            try:
                video_live_count_fn = build_live_count_fn(driver, content_type="upload")
                video_ranking = rank_channels_by_need(count_fn=video_live_count_fn)
                # Store for the video loop: channel_key -> {total_deficit, days_empty, ...}
                for vrow in video_ranking:
                    vkey = id_to_key.get(vrow.get("channel_id"))
                    if vkey:
                        _pass_video_ranking[vkey] = vrow
                        # Merge into channel breadcrumbs (Addendum G).
                        bc = channel_breadcrumbs.setdefault(vkey, {})
                        bc["videos_live_count"] = vrow.get("total_deficit")
                        bc["videos_count_source"] = "live"
                        # Deterministic decision: if both empty -> Shorts first.
                        s_count = bc.get("shorts_live_count", 1)
                        v_count = vrow.get("total_deficit", 1)
                        if s_count == 0 and v_count == 0:
                            bc["decision"] = "both_empty_shorts_first"
                        elif s_count == 0:
                            bc["decision"] = "shorts_priority"
                        elif v_count == 0:
                            bc["decision"] = "videos_priority"
                        else:
                            bc["decision"] = "both_sufficient"
                logger.info(
                    "[PRIORITY] videos ranking computed source=live channels=%d",
                    len(video_ranking),
                )
            except Exception as _vexc:
                # Videos ranking failure MUST NOT affect Shorts result.
                # Addendum E (systemic videos failure): all channels fall back
                # for videos; Shorts ranking unaffected.
                logger.warning(
                    "[PRIORITY] videos live ranking failed (systemic); "
                    "video loop will use original order: %s", _vexc,
                )
                # Mark all video breadcrumbs as error_fallback.
                for k in original:
                    bc = channel_breadcrumbs.setdefault(k, {})
                    bc["videos_live_count"] = None
                    bc["videos_count_source"] = "error_fallback"
                    bc["decision"] = "videos_systemic_fallback"
        elif not video_processing_enabled:
            # Addendum H: YT_VIDEO_PROCESSING_ENABLED=0 -> video live check NOT run.
            for k in original:
                bc = channel_breadcrumbs.setdefault(k, {})
                bc["videos_live_count"] = None
                bc["videos_count_source"] = "disabled"
                bc["decision"] = bc.get("decision", "shorts_only_videos_disabled")

        _emit_priority_breadcrumb(
            original, result, skipped,
            live_signal_active=live_signal_active,
            channel_breadcrumbs=channel_breadcrumbs,
        )
        logger.info(
            "[PRIORITY] reordered %s -> %s (skipped deficit==0: %s)",
            original, result, skipped,
        )
        return result
    except Exception as exc:
        # Never break the scheduler: fall back to the original order untouched.
        logger.warning("[PRIORITY] ranking failed, using original order: %s", exc)
        return channels


def _emit_priority_breadcrumb(
    original: "list[str]",
    chosen: "list[str]",
    skipped: "list[str]",
    *,
    live_signal_active: bool = False,
    channel_breadcrumbs: "dict | None" = None,
) -> None:
    """Emit a WSP 91 breadcrumb of the chosen priority order + skips (best-effort).

    The `live_signal_active` flag is included in the metadata so the operator
    (and WRE pattern memory) can tell whether the live DOM signal or the offline
    tracker drove the ranking decision for this rotation pass (WSP 91 breadcrumb).

    channel_breadcrumbs: per-channel low-cardinality signal summary (Addendum G).
    Keys per channel: shorts_live_count, videos_live_count, shorts_count_source,
    videos_count_source, decision. No DOM text, no auth material.
    """
    try:
        from modules.communication.livechat.src.breadcrumb_telemetry import (
            get_breadcrumb_telemetry,
        )

        signal_label = "live_schedule_signal" if live_signal_active else "offline_tracker"
        get_breadcrumb_telemetry().store_breadcrumb(
            source_dae="youtube_shorts_scheduler",
            event_type="schedule_priority_order",
            message=(
                f"priority steer [{signal_label}]: {len(chosen)} channel(s) by need; "
                f"order={chosen}; skipped(deficit==0)={skipped}"
            ),
            phase="SHORTS_PRIORITY_WIRING",
            metadata={
                "original_order": original,
                "chosen_order": chosen,
                "skipped_sufficient": skipped,
                "ranking_signal": signal_label,
                "live_signal_active": live_signal_active,
                # Addendum G: low-cardinality per-channel breadcrumb.
                "channel_signals": channel_breadcrumbs or {},
            },
        )
    except Exception as exc:  # pragma: no cover - telemetry is best-effort
        logger.warning(f"[PRIORITY] breadcrumb emit failed: {exc}")


# ---------------------------------------------------------------------------
# Idle Detection for Continuous Rotation
# ---------------------------------------------------------------------------
_IDLE_THRESHOLD_SECONDS = int(os.getenv("YT_IDLE_THRESHOLD", "60"))  # 1 min default


def _is_browser_idle(cache: dict, channels: list, cooldown: int = None) -> bool:
    """
    Check if ALL channels for a browser have no work (idle state).

    Returns True if every channel either:
    - Had 0 unlisted videos recently (within adaptive cooldown)
    - Has been checked and has no work
    """
    now = _time.time()

    for ch in channels:
        entry = cache.get(ch)
        if not entry:
            # Never checked - has potential work
            return False

        eff_cd = _channel_empty_cooldown_seconds(entry) if cooldown is None else cooldown
        last_unlisted = entry.get("last_unlisted_count", -1)
        last_ts = entry.get("last_checked_ts", 0)
        elapsed = now - last_ts

        # Channel has work if: had videos OR cooldown expired
        if last_unlisted != 0 or elapsed >= eff_cd:
            return False

    # All channels skipped within cooldown = browser idle
    return True


def _get_idle_wait_time(cache: dict, channels: list, cooldown: int = None) -> float:
    """
    Calculate how long until the next channel's cooldown expires.

    Returns seconds until next channel becomes available, or 0 if one is ready now.
    """
    now = _time.time()
    min_wait = float('inf')

    for ch in channels:
        entry = cache.get(ch)
        if not entry:
            return 0  # Never checked - ready now

        last_unlisted = entry.get("last_unlisted_count", -1)
        if last_unlisted != 0:
            return 0  # Had videos - ready to check again

        eff_cd = _channel_empty_cooldown_seconds(entry) if cooldown is None else cooldown
        last_ts = entry.get("last_checked_ts", 0)
        elapsed = now - last_ts
        remaining = eff_cd - elapsed

        if remaining <= 0:
            return 0  # Cooldown expired - ready now

        min_wait = min(min_wait, remaining)

    return min_wait if min_wait != float('inf') else 0


def run_continuous_scheduler(
    browser: str = "both",
    mode: str = "schedule",
    max_per_channel: int = 9999,
) -> None:
    """
    Run scheduler continuously, auto-rotating when idle.

    This is the autonomous mode - keeps running until Ctrl+C.
    When all channels are idle (no unlisted videos), waits for cooldown and retries.

    Args:
        browser: "chrome", "edge", or "both"
        mode: "enhance" or "schedule"
        max_per_channel: Max videos to process per channel per cycle
    """
    # WRE preflight before long-running autonomous mode
    if _WRE_PREFLIGHT_AVAILABLE and run_dae_preflight:
        if not run_dae_preflight("youtube_shorts_continuous"):
            print("[ABORT] WRE preflight failed - startup blocked")
            return

    import threading
    import signal

    print("\n" + "=" * 60)
    print("[CONTINUOUS] Autonomous Rotation Mode")
    print("=" * 60)
    print(f"Browser: {browser.upper()}")
    print(f"Mode: {mode.upper()}")
    print(f"Cooldown: {_SKIP_COOLDOWN_SECONDS}s between idle checks")
    print("Press Ctrl+C to stop")
    print("=" * 60)

    stop_event = threading.Event()
    rotation_count = 0

    def _signal_handler(sig, frame):
        print("\n[STOP] Ctrl+C received - stopping after current cycle...")
        stop_event.set()

    signal.signal(signal.SIGINT, _signal_handler)

    try:
        while not stop_event.is_set():
            rotation_count += 1
            print(f"\n[ROTATION {rotation_count}] Starting cycle...")

            if browser == "both":
                # Run both browsers in parallel
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
                    chrome_future = executor.submit(
                        run_multi_channel_scheduler,
                        browser="chrome", mode=mode, max_per_channel=max_per_channel,
                        stop_event=stop_event
                    )
                    edge_future = executor.submit(
                        run_multi_channel_scheduler,
                        browser="edge", mode=mode, max_per_channel=max_per_channel,
                        stop_event=stop_event
                    )
                    chrome_result = chrome_future.result()
                    edge_result = edge_future.result()

                total_scheduled = (
                    chrome_result.get("total_scheduled", 0) +
                    edge_result.get("total_scheduled", 0)
                )
            else:
                # Single browser
                result = run_multi_channel_scheduler(
                    browser=browser, mode=mode, max_per_channel=max_per_channel,
                    stop_event=stop_event
                )
                total_scheduled = result.get("total_scheduled", 0)

            if stop_event.is_set():
                break

            # Check idle state
            cache = _load_schedule_cache()
            channels = BROWSER_CHANNELS.get(browser, [])
            if browser == "both":
                channels = BROWSER_CHANNELS.get("chrome", []) + BROWSER_CHANNELS.get("edge", [])

            if total_scheduled == 0 and _is_browser_idle(cache, channels):
                wait_time = _get_idle_wait_time(cache, channels)
                if wait_time > 0:
                    wait_mins = wait_time / 60
                    print(f"\n[IDLE] All channels idle. Waiting {wait_mins:.1f}m until next cycle...")
                    # Sleep in small increments to allow Ctrl+C
                    sleep_interval = min(30, wait_time)
                    slept = 0
                    while slept < wait_time and not stop_event.is_set():
                        _time.sleep(min(sleep_interval, wait_time - slept))
                        slept += sleep_interval
                else:
                    print(f"\n[READY] Cooldown expired - starting next cycle...")
            else:
                # Brief pause between active rotations
                print(f"\n[ACTIVE] Scheduled {total_scheduled} videos. Brief pause before next cycle...")
                _time.sleep(5)

    except KeyboardInterrupt:
        print("\n[STOP] Keyboard interrupt - exiting...")

    print(f"\n[DONE] Completed {rotation_count} rotation cycles")


def run_shorts_scheduler(
    mode: str = "enhance",
    channel_id: Optional[str] = None,
    batch: bool = False,
    dry_run: bool = False
) -> None:
    """
    Launch YouTube Shorts Scheduler.
    
    Args:
        mode: Operation mode
            - "enhance": Filter unlisted → enhance title/desc → save (Layer 1+2)
            - "schedule": Filter unlisted → enhance → schedule (Layer 1+2+3)
        channel_id: YouTube channel ID (defaults to CHANNEL_ID env var)
        batch: Process all unlisted shorts (not just first)
        dry_run: Preview changes without saving
    """
    if mode == 'schedule' and dry_run is not True:
        print('[BLOCKED] Legacy live scheduling has no qualified calendar owner. '
              'Use run_multi_channel_scheduler or the selected-batch scheduler CLI.')
        return
    import os
    import time
    import re

    def _ascii_safe(text: str) -> str:
        """
        0102-first console safety on Windows: avoid UnicodeEncodeError on cp932 consoles.
        Keep output machine-readable and ASCII-safe.
        """
        if text is None:
            return ""
        return str(text).encode("ascii", "backslashreplace").decode("ascii")

    def _strip_console_only_emojis(text: str) -> str:
        # Keep it simple: strip common emoji range for console display only.
        # (We still allow the actual title to contain emojis when sent to Studio.)
        return re.sub(r"[\U00010000-\U0010ffff]", "", text or "")
    
    # Get channel ID
    # 012 control: allow selecting by channel key (defaults to move2japan).
    channel_key = (os.getenv("YT_SHORTS_SCHEDULER_CHANNEL_KEY", "").strip().lower() or "")
    channel_id = channel_id or os.getenv("CHANNEL_ID", "UC-LSSlOZwpGIRIYihaz8zCw")
    
    print(f"\n[SHORTS-SCHEDULER] YouTube Shorts Scheduler")
    print("=" * 60)
    print(f"Channel: {channel_id}")
    print(f"Mode: {mode.upper()}")
    print(f"Batch: {'Yes' if batch else 'No (first only)'}")
    print(f"Dry Run: {'Yes (preview only)' if dry_run else 'No (will save)'}")
    print("=" * 60)
    
    try:
        # Import scheduler components
        import importlib
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options as ChromeOptions
        from selenium.webdriver.edge.options import Options as EdgeOptions
        # Hot-reload DOM automation for long-lived menu sessions (0102-first reliability).
        # Prevents stale in-memory imports from running outdated selector logic.
        import modules.platform_integration.youtube_shorts_scheduler.src.dom_automation as dom_automation
        dom_automation = importlib.reload(dom_automation)
        YouTubeStudioDOM = dom_automation.YouTubeStudioDOM
        from modules.platform_integration.youtube_shorts_scheduler.src.schedule_dba import record_schedule_outcome
        from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import CHANNELS
        # If a channel_key was provided, map it to the channel_id for this legacy launcher flow.
        if channel_key and channel_key in CHANNELS and CHANNELS[channel_key].get("id"):
            channel_id = str(CHANNELS[channel_key]["id"])

        from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker
        from modules.platform_integration.youtube_shorts_scheduler.skillz.ffcpln_title_enhance.executor import (
            FFCPLNTitleEnhanceSkill,
            SkillContext
        )

        # Determine browser/port from channel_id or explicit port
        chrome_port = int(os.getenv("CHROME_PORT", "9222"))

        # Auto-detect browser from channel_id (Edge for FoundUps/antifaFM)
        use_edge = False
        for cfg in CHANNELS.values():
            if cfg.get("id") == channel_id and cfg.get("chrome_port") == 9223:
                use_edge = True
                chrome_port = 9223
                break

        browser_name = "Edge" if use_edge else "Chrome"
        print(f"\n[CONNECT] Connecting to {browser_name} on port {chrome_port}...")

        try:
            if use_edge:
                options = EdgeOptions()
                options.add_experimental_option("debuggerAddress", f"127.0.0.1:{chrome_port}")
                driver = webdriver.Edge(options=options)
            else:
                options = ChromeOptions()
                options.add_experimental_option("debuggerAddress", f"127.0.0.1:{chrome_port}")
                driver = webdriver.Chrome(options=options)
            from modules.infrastructure.dependency_launcher.src.dae_dependencies import _guard_attached_chromium_driver
            driver = _guard_attached_chromium_driver(driver, chrome_port, 'ms' if use_edge else 'goog')
        except Exception as e:
            print(f"[ERROR] Failed to connect to {browser_name}. Is it running with remote debugging?")
            print(f"  Error: {e}")
            if use_edge:
                print("  Start Edge with: msedge.exe --remote-debugging-port=9223")
            else:
                print("  Start Chrome with: chrome.exe --remote-debugging-port=9222")
            return

        dom = YouTubeStudioDOM(driver)
        print(f"[OK] Connected to {browser_name}")

        # FIX: Close extra tabs if session restore opened multiple (2026-01-18)
        # Keep only the first tab to avoid Selenium confusion
        handles = driver.window_handles
        if len(handles) > 1:
            print(f"[FIX] Closing {len(handles) - 1} extra tab(s) from session restore...")
            main_handle = handles[0]
            for handle in handles[1:]:
                driver.switch_to.window(handle)
                driver.close()
            driver.switch_to.window(main_handle)
            print(f"[OK] Now operating on single tab")

        # Resolve channel config (for scheduling slots)
        channel_cfg = None
        for cfg in CHANNELS.values():
            if cfg.get("id") == channel_id:
                channel_cfg = cfg
                break
        time_slots = (channel_cfg or {}).get("time_slots", ["5:00 AM", "11:00 AM", "5:00 PM"])
        max_per_day = int((channel_cfg or {}).get("max_per_day", 3))

        tracker = ScheduleTracker(channel_id)

        # Optional: sync scheduled count from Studio before choosing next slot (best-effort).
        # This prevents collisions when the JSON tracker is stale.
        if mode == "schedule":
            try:
                if dom.navigate_to_shorts_with_fallback(channel_id, "SCHEDULED"):
                    inventory = dom.read_scheduled_inventory(channel_id)
                    if not tracker.sync_from_youtube(inventory.get("videos", []), inventory=inventory):
                        print("[SYNC] Scheduled inventory is incomplete; existing tracker retained")
                else:
                    print("[SYNC] Scheduled filter not verified; existing tracker retained")
            except Exception:
                print("[SYNC] Scheduled inventory unavailable; existing tracker retained")
        
        # Layer 1: Navigate and filter
        print("\n[LAYER 1] Navigating to unlisted shorts...")
        if not dom.navigate_to_shorts_with_fallback(channel_id, "UNLISTED"):
            print("[ERROR] Failed to apply unlisted filter")
            return
        
        print("[OK] Filtered to unlisted shorts")
        time.sleep(2)
        
        # Layer 2: Edit and enhance
        print("\n[LAYER 2] Clicking edit on first video...")
        video_id = dom.click_first_video_edit_button()
        
        if not video_id:
            print("[ERROR] Failed to open edit page")
            return
        
        print(f"[OK] Editing video: {video_id}")
        time.sleep(2)
        
        # Capture exact detail-page originals, never the stale list-row title.
        dom.begin_policy_cycle()
        session = dom.begin_policy_edit(channel_id, video_id)
        current_title = session.original["title"]
        current_desc = session.original["description"]
        skill = FFCPLNTitleEnhanceSkill()
        result = skill.execute(SkillContext(
            original_title=current_title, original_description=current_desc,
            video_duration=60, video_id=video_id,
        ))

        safe_title_for_console = _ascii_safe(_strip_console_only_emojis(result.enhanced_title))
        print(f"[NEW TITLE] {safe_title_for_console}")
        print(f"[CONFIDENCE] {result.confidence}")
        
        if dry_run:
            print("\n[DRY RUN] Preview only - no changes saved")
            return
        
        # Apply enhanced content via JavaScript
        print("\n[APPLYING] Setting new title and description...")
        
        dom.edit_title(result.enhanced_title)
        dom.edit_description(result.enhanced_description)

        time.sleep(1)

        if mode == "schedule":
            # Layer 3: schedule current video (full flow)
            slot = tracker.get_next_available_slot(time_slots=time_slots, max_per_day=max_per_day)
            if not slot:
                print("[ERROR] No available schedule slots (tracker window filled)")
                return
            date_str, time_str = slot
            print(f"\n[LAYER 3] Scheduling: {date_str} @ {time_str}")
            ok = dom.schedule_video(date_str, time_str)
            if ok:
                tracker.increment(date_str, video_id=video_id)
                record_schedule_outcome(
                    channel_id=channel_id,
                    video_id=video_id,
                    date_str=date_str,
                    time_str=time_str,
                    mode="schedule",
                    success=True,
                    agent="selenium",
                    details={"launcher": "scripts/launch.py"},
                )
                print(f"\n[SUCCESS] Scheduled video {video_id} for {date_str} at {time_str}")
            else:
                record_schedule_outcome(
                    channel_id=channel_id,
                    video_id=video_id,
                    date_str=date_str,
                    time_str=time_str,
                    mode="schedule",
                    success=False,
                    agent="selenium",
                    details={"launcher": "scripts/launch.py", "error": "dom.schedule_video returned false"},
                )
                print("\n[ERROR] Schedule flow failed (see DOM logs above)")
                return
        else:
            # Enhance-only: click Save once
            print("[SAVING] Clicking Save button...")
            dom.click_save()
            print("[UNVERIFIED] Save submitted; independent same-video readback required")

    except Exception as e:
        print(f"\n[ERROR] Shorts scheduler failed: {e}")
        logger.error(f"Shorts scheduler error: {e}", exc_info=True)


def show_shorts_scheduler_menu() -> str:
    """
    Display the scheduler submenu and return choice.

    2026-02-24: Added browser selection and continuous autonomous mode.
    2026-12-24: Dynamic browser roster labels from youtube_channel_registry.
    """
    browser_map = _get_browser_channels()
    chrome_label = " + ".join(
        (get_channel_by_key(k) or {}).get("name", k) for k in browser_map.get("chrome", [])
    ) or "(none)"
    edge_label = " + ".join(
        (get_channel_by_key(k) or {}).get("name", k) for k in browser_map.get("edge", [])
    ) or "(none)"
    print("\n[MENU] YouTube Shorts Scheduler")
    print("=" * 60)
    print("Select browser to schedule shorts:")
    print("=" * 60)
    print(f"1. CHROME (9222) - {chrome_label}")
    print(f"2. EDGE (9223)   - {edge_label}")
    print("3. BOTH PARALLEL - Chrome + Edge at same time")
    print("4. CONTINUOUS    - Auto-rotate until Ctrl+C (never idle)")
    print("0. Back")
    print("=" * 60)
    print("[DEV] Multi-channel: --browser chrome|edge")

    return input("\nSelect: ").strip()


def run_selenium_test(test_name: str) -> bool:
    """Run a specific Selenium layer test."""
    import os
    import subprocess
    import sys
    
    # Aligned with actual test files
    test_map = {
        "full_chain": "test_full_chain",
        "layer0": "test_layer0_entry",
        "layer1": "test_layer1_filter",
        "layer2": "test_layer2_edit",
        "layer3": "test_layer3_schedule",
    }
    
    test_module = test_map.get(test_name)
    if not test_module:
        print(f"[ERROR] Unknown test: {test_name}")
        return False
    
    print(f"\n[SELENIUM] Running {test_module}...")
    print("=" * 60)
    
    cmd = [
        sys.executable, "-m",
        f"modules.platform_integration.youtube_shorts_scheduler.tests.{test_module}",
        "--selenium"
    ]

    # If running the production-aligned full cake, allow channel/max overrides.
    if test_name == "full_chain":
        channel_key = (os.getenv("YT_SHORTS_SCHEDULER_CHANNEL_KEY", "move2japan").strip().lower() or "move2japan")
        max_videos = (os.getenv("YT_SHORTS_SCHEDULER_MAX_VIDEOS", "0").strip() or "0")  # 0 = unlimited (2026-01-28)
        cmd.extend(["--channel", channel_key, "--max", max_videos])
    
    try:
        # 0102-first: make subprocess console UTF-8 safe on Windows.
        env = os.environ.copy()
        env.setdefault("PYTHONUTF8", "1")
        env.setdefault("PYTHONIOENCODING", "utf-8")
        result = subprocess.run(cmd, cwd="o:\\Foundups-Agent", env=env)
        success = result.returncode == 0
        print(f"\n[{'OK' if success else 'FAIL'}] Test completed with code {result.returncode}")
        return success
    except Exception as e:
        print(f"[ERROR] Test failed: {e}")
        return False


async def _has_schedule_target_access(swapper, channel_key: str, expected_channel_id: str) -> bool:
    """Bind the shared account verifier to the canonical registry identity."""
    try:
        channel = get_channel_by_key(channel_key)
        if (not isinstance(expected_channel_id, str) or not expected_channel_id
                or not channel or channel.get("id") != expected_channel_id):
            return False
        candidates = []
        for attr in ("studio_label", "name"):
            val = channel.get(attr)
            if isinstance(val, str) and val.strip() and val.strip() not in candidates:
                candidates.append(val.strip())
        name = next((c for c in candidates if swapper.CHANNELS.get(c, {}).get("id") == channel["id"]), None)
        if not name:
            return False
        return await swapper._ensure_target_access(name, navigate_to_comments=False,
                                                  expected_channel_id=expected_channel_id) is True
    except Exception:
        return False


def _run_stream_schedule_requests(driver, requests, *, dry_run=False, stop_event=None, queue=None,
                                  inspect_only=False):
    """Consume frozen manifest work through this already-owned browser only.

    No ordinary rotation, extra-tab cleanup, audit navigation or origin restore
    follows this branch. Discovery is read-only; the queue lock covers only the
    immutable claim, never browser work or a scheduler Save.
    """
    if inspect_only and (not isinstance(requests, list) or len(requests) != 1
            or not isinstance(requests[0], dict) or requests[0].get('source_kind') != 'recorded'
            or requests[0].get('first_test_only') is not True):
        return {'stream_schedule_requests': [{'status': 'blocked', 'reason': 'single_recorded_first_test_required'}],
                'saved_state_verified': False, 'operator_handoff_required': False, 'inspection_only': True}
    import asyncio
    from modules.communication.livechat.src.operator_command_queue import OperatorCommandQueue
    from modules.communication.livechat.src.automation_gates import stop_active, _env_truthy
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_id
    from modules.infrastructure.foundups_selenium.src.youtube_verification import VerificationHandoff
    from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import verify_schedule_target_access
    from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import YouTubeShortsScheduler
    from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import YouTubeStudioDOM

    queue = queue if queue is not None else OperatorCommandQueue(None)
    outcomes = []
    handoff_required = False
    for request in requests:
        claimed = None
        try:
            # Validate current queue-owned snapshots before any navigation.
            if request not in queue.get_pending_stream_schedule_requests():
                outcomes.append({'status': 'blocked', 'reason': 'request_not_pending'})
                continue
            if (dry_run or stop_active('scheduling') or not _env_truthy('YT_AUTOMATION_ENABLED', 'true')
                    or not _env_truthy('YT_SHORTS_SCHEDULING_ENABLED', 'true')
                    or (stop_event is not None and stop_event.is_set())):
                outcomes.append({'status': 'blocked', 'reason': 'stream_schedule_gate_closed'})
                break
            config = get_channel_by_id(request['channel_id'])
            if not config:
                outcomes.append({'status': 'blocked', 'reason': 'receiving_channel_not_registered'})
                continue
            driver.get(f"https://studio.youtube.com/video/{request['parent_video_id']}/edit")
            access_options = ({'expected_title': request['stream_title']}
                              if request.get('source_kind') == 'recorded' else {})
            access = verify_schedule_target_access(driver, request['channel_id'],
                                                    request['parent_video_id'], **access_options)
            if access.get('verified') is not True:
                outcomes.append({'status': 'pending', 'reason': 'same_target_access_unverified',
                                 'access_reason': access.get('reason') if access.get('reason') in {
                                     'invalid_schedule_target', 'studio_permission_denied',
                                     'studio_permission_unobserved', 'studio_parent_title_changed',
                                     'studio_parent_access_unverified'} else 'studio_parent_access_unverified'})
                continue
            scheduler = YouTubeShortsScheduler(config['key'], dry_run=inspect_only)
            if (scheduler.channel_id != request['channel_id']
                    or scheduler.config['id'] != request['channel_id']
                    or scheduler.tracker.channel_id != request['channel_id']):
                raise ValueError('stream_schedule_channel_mismatch')
            scheduler.driver = driver
            scheduler.request_driver = driver
            scheduler.dom = YouTubeStudioDOM(driver, capture_diagnostics=not inspect_only)
            scheduler.stream_schedule_request = request
            scheduler.stop_event = stop_event
            batch = scheduler.discover_stream_title_batch(request['stream_title'])
            if inspect_only:
                outcomes.append({'status': 'inspected', 'reason': batch.get('reason'),
                                 'inventory_complete': batch.get('complete') is True,
                                 'matching_count': len(batch.get('video_ids', [])),
                                 'diagnostics': batch.get('diagnostics', {})})
                break  # Inspection never claims a batch, reserves a slot or saves.
            if batch.get('complete') is not True:
                outcomes.append({'status': 'pending', 'reason': 'stream_title_inventory_incomplete',
                                 'inventory_reason': batch.get('reason'),
                                 'diagnostics': batch.get('diagnostics', {})})
                continue
            claimed = queue.claim_stream_schedule_request(request, batch['video_ids'])
            handoff_required = True
            scheduler.stream_schedule_request = claimed
            if not claimed['video_ids']:
                queue.finish_stream_schedule_request(request['id'], reason='no_matching_shorts', no_submission=True)
                outcomes.append({'status': 'blocked', 'reason': 'no_matching_shorts'})
                break
            # Freeze the complete discovery, but the recorded-stream qualification
            # phase permits only its first member. A failed first member cannot
            # fall through to a different Short. Remainder stays held in the queue.
            first_test = claimed.get('first_test_only') is True
            options = ({'video_ids': claimed['video_ids'][:1], 'max_videos': 1,
                        'update_metadata': False} if first_test else
                       {'video_ids': claimed['video_ids'], 'max_videos': 0})
            result = asyncio.run(scheduler.run_scheduling_cycle(**options))
            submitted = result.get('submitted_ids') if isinstance(result, dict) else None
            no_submission = (isinstance(result, dict) and result.get('status') == 'blocked'
                             and submitted == [])
            queue.finish_stream_schedule_request(request['id'], reason='scheduler_no_submission' if no_submission else 'schedule_readback_unqualified',
                                                 submitted_ids=submitted or [], no_submission=no_submission)
            outcomes.append({'status': 'blocked' if no_submission else 'unknown',
                             'reason': 'scheduler_no_submission' if no_submission else 'schedule_readback_unqualified',
                             'saved_state_verified': False})
            break  # Preserve the claimed request's final editor for operator review.
        except VerificationHandoff:
            handoff_required = True
            if inspect_only:
                outcomes.append({'status': 'blocked', 'reason': 'verification_handoff'})
                break
            # Never try another request/browser after manual or authentication takeover.
            if claimed is None:
                try:
                    claimed = queue.claim_stream_schedule_request(request, [])
                except (ValueError, TimeoutError):
                    pass
            if claimed is not None:
                queue.finish_stream_schedule_request(request['id'], reason='verification_handoff',
                                                     no_submission=not claimed['video_ids'])
            outcomes.append({'status': 'blocked' if claimed is None or not claimed['video_ids'] else 'unknown',
                             'reason': 'verification_handoff'})
            break
        except Exception:
            if claimed is not None:
                # Any exception after ownership claim is terminal, including a
                # partial submission whose provider outcome cannot be observed.
                try:
                    queue.finish_stream_schedule_request(request['id'], reason='execution_outcome_unknown')
                except (OSError, ValueError, TimeoutError):
                    pass  # The already-durable unknown claim remains authoritative.
            outcomes.append({'status': 'unknown' if claimed else 'blocked',
                             'reason': 'execution_outcome_unknown' if claimed else 'request_unavailable'})
            break
    return {'stream_schedule_requests': outcomes, 'saved_state_verified': False,
            'operator_handoff_required': handoff_required, 'inspection_only': inspect_only}


def run_multi_channel_scheduler(
    browser: str = "edge",
    mode: str = "schedule",
    max_per_channel: int = 9999,  # Run until complete
    dry_run: bool = False,
    stop_event: "threading.Event | None" = None,
    stream_schedule_requests: Optional[List[dict]] = None,
    stream_schedule_inspect_only: bool = False,
) -> dict:
    """
    Run scheduler across multiple channels in a single browser session.

    This is the rotation pattern:
    - Chrome (9222): Move2Japan -> UnDaoDu
    - Edge (9223): FoundUps -> antifaFM

    Args:
        browser: "chrome" or "edge"
        mode: "enhance" or "schedule"
        max_per_channel: Max videos to process per channel
        dry_run: Preview mode

    Returns:
        Dict with results per channel
    """
    if stream_schedule_inspect_only and (not isinstance(stream_schedule_requests, list)
            or len(stream_schedule_requests) != 1 or not isinstance(stream_schedule_requests[0], dict)
            or stream_schedule_requests[0].get('source_kind') != 'recorded'
            or stream_schedule_requests[0].get('first_test_only') is not True):
        return {'error': 'inspection_requires_frozen_request', 'inspection_only': True,
                'saved_state_verified': False}
    import os
    import asyncio
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options as ChromeOptions
    from selenium.webdriver.edge.options import Options as EdgeOptions
    from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import get_peak_slots_et
    
    # Reuse LEGO blocks from multi_channel_coordinator (oops detection)
    from modules.communication.livechat.src.multi_channel_coordinator import (
        _is_oops_page,
        CHANNEL_FALLBACKS,
        CHANNEL_IDS,
    )
    
    # Import DAE vitals for health monitoring
    from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
        DAEVitals,
    )

    # Initialize fresh LOCAL vitals for this run (thread-safe: no global singleton)
    # NOTE: When Chrome + Edge run in parallel via asyncio.gather(), each thread
    # gets its own DAEVitals instance through this local variable.
    vitals = DAEVitals()

    browser = browser.lower()
    browser_channels = _get_browser_channels()
    if browser not in browser_channels:
        print(f"[ERROR] Unknown browser: {browser}. Use 'chrome' or 'edge'")
        return {"error": f"Unknown browser: {browser}"}

    channels = list(browser_channels[browser])
    port = BROWSER_PORTS[browser]

    # SHORTS_SCHEDULE_ROTATION_FAIRNESS_PHASE1: per-channel per-pass budget.
    # Without this, each channel is scheduled with max_videos=max_per_channel
    # (default 9999), so the FIRST channel drains its ENTIRE backlog (up to the
    # 60-day window / ~180 videos at the HARD_CAP_PER_DAY=3 spread) before the
    # loop ever reaches the next channel -> unfair, channel-starving.
    #
    # FAIRNESS: cap each channel to ~3 days of content per pass
    # (YT_SHORTS_PER_CHANNEL_PER_PASS, default "9" = 3 days x 3/day). The loop
    # then ROTATES to the next channel, and the daemon's NEXT PHASE 3 cycle
    # re-invokes run_multi_channel_scheduler -> draining continues round-robin
    # until every backlog is empty. This requires NO change to
    # run_scheduling_cycle internals: max_videos only limits the count.
    #
    # Default-ON (this is the requested rotation behavior). Tunable: set
    # YT_SHORTS_PER_CHANNEL_PER_PASS very high to restore old drain-one-fully.
    try:
        per_channel_per_pass = int(os.getenv("YT_SHORTS_PER_CHANNEL_PER_PASS", "9"))
    except (TypeError, ValueError):
        per_channel_per_pass = 9
    if per_channel_per_pass <= 0:
        per_channel_per_pass = 9

    print(f"\n[MULTI-CHANNEL] {browser.upper()} Rotation Scheduler")
    print("=" * 60)
    print(f"Browser: {browser.upper()} (port {port})")
    print(f"Channels: {' -> '.join(channels)}")
    print(f"Mode: {mode.upper()}")
    print(f"Max per channel: {max_per_channel}")
    # SHORTS_SCHEDULE_ROTATION_FAIRNESS_PHASE1 breadcrumb: rotation active.
    print(
        f"[ROTATION] Per-channel budget this pass: {per_channel_per_pass} "
        f"(~{per_channel_per_pass / 3:.0f} days @ 3/day) -> rotate to next channel, "
        f"daemon's next PHASE 3 continues draining"
    )
    print(f"Dry run: {dry_run}")
    print(vitals.to_dashboard())  # Show initial vitals
    print("=" * 60)

    # Connect to browser
    print(f"\n[CONNECT] Connecting to {browser.upper()} on port {port}...")
    try:
        if browser == "edge":
            options = EdgeOptions()
            options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
            driver = webdriver.Edge(options=options)
        else:
            options = ChromeOptions()
            options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
            driver = webdriver.Chrome(options=options)
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import _guard_attached_chromium_driver
        driver = _guard_attached_chromium_driver(driver, port, 'ms' if browser == 'edge' else 'goog')
        print(f"[OK] Connected to {browser.upper()}")
    except Exception as e:
        print(f"[ERROR] Failed to connect: {e}")
        return {"error": str(e)}

    if stream_schedule_requests is not None:
        return _run_stream_schedule_requests(driver, stream_schedule_requests,
                                             dry_run=dry_run, stop_event=stop_event,
                                             inspect_only=stream_schedule_inspect_only)

    # FIX: Close extra tabs if session restore opened multiple (2026-01-18)
    # HARDENED 2026-03-18: Handle Chrome 146 timeout issues gracefully
    handles = driver.window_handles
    if len(handles) > 1:
        print(f"[FIX] Closing {len(handles) - 1} extra tab(s) from session restore...")
        main_handle = handles[0]
        for handle in handles[1:]:
            try:
                driver.switch_to.window(handle)
                # Use JavaScript to close tab (more reliable than driver.close())
                driver.execute_script("window.close();")
            except Exception as close_err:
                print(f"[WARN] Tab close failed (non-fatal): {close_err}")
                # Tab may already be closed or unresponsive - continue
        try:
            driver.switch_to.window(main_handle)
            print(f"[OK] Now operating on single tab")
        except Exception as switch_err:
            print(f"[WARN] Switch to main tab failed: {switch_err}")
            # Try to get any available handle
            if driver.window_handles:
                driver.switch_to.window(driver.window_handles[0])

    # Import scheduler components
    from modules.platform_integration.youtube_shorts_scheduler.src.scheduler import YouTubeShortsScheduler
    from modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill import TarsAccountSwapper

    # SHORTS_PRIORITY_WIRING_PHASE1 + YOUTUBE_SHORTS_ROTATION_LIVE_SCHEDULE_SIGNAL_PRIORITY_PHASE1:
    # Priority steering is now done AFTER driver connect so the live 'Has schedule'
    # DOM check (shorts_live_schedule_signal) can be wired in when
    # YT_LIVE_SCHEDULE_SIGNAL_ENABLED=1. When the flag is off or driver is
    # unavailable, _prioritize_channels degrades to offline tracker (no behavior
    # change vs. the original SHORTS_PRIORITY_WIRING_PHASE1 path). On any error
    # the original channel order is returned unchanged -> scheduler never breaks.
    # 2026-01-30: Load schedule cache BEFORE ranking so verified 0-unlisted channels
    # are demoted behind active backlog channels instead of jumping to #1 on 0 < 20.
    schedule_cache = _load_schedule_cache()

    try:
        refill_target = max(0, int(os.getenv("YT_SHORTS_MIN_SCHEDULED", "0")))
    except ValueError:
        refill_target = 0
        logger.warning("[ROTATION] Invalid future booking minimum, using regular rotation")
    future_counts = {}
    if refill_target:
        channels, future_counts = _refill_rotation(channels, refill_target, schedule_cache=schedule_cache)
    else:
        channels = _prioritize_channels(channels, driver=driver)

    results = {"browser": browser, "channels": {}}

    # 2026-01-30: Track origin URL so we can restore the browser after scheduling.
    # Without this, the browser stays on the LAST channel processed, leaving the
    # comment engagement loop on the wrong channel.
    origin_url = None
    try:
        origin_url = driver.current_url
        print(f"[ORIGIN] Browser origin: {origin_url[:80]}...")
    except Exception:
        pass

    # Channel key → Studio switcher label mapping (registry-driven; zero hardcoded roster)
    _DISPLAY_NAMES = {
        ch["key"]: (ch.get("studio_label") or ch.get("name") or ch["key"])
        for ch in get_channels_readonly(role="shorts")
        if ch.get("key")
    }

    attempted_channel_ids = set()
    # Process each canonical receiving channel at most once in this rotation.
    for i, channel_key in enumerate(channels):
        # 2026-02-01: STOP SIGNAL — if caller set stop_event, abort gracefully.
        # This prevents thread leak: when Phase 3 timeout fires in the DAE loop,
        # it sets stop_event so this thread stops touching the browser.
        if stop_event is not None and stop_event.is_set():
            print(f"[STOP] ⛔ Stop signal received — aborting before {channel_key}")
            results["aborted_by_stop_signal"] = True
            break

        print(f"\n[CHANNEL {i+1}/{len(channels)}] Processing {channel_key.upper()}")
        print("-" * 40)

        channel_config = get_channel_by_key(channel_key) or {}
        expected_channel_id = channel_config.get("id")
        if not isinstance(expected_channel_id, str) or not expected_channel_id:
            results["channels"][channel_key] = {"error": "channel_identity_unconfigured", "total_errors": 1}
            vitals.record_channel(processed=False)
            continue
        if expected_channel_id in attempted_channel_ids:
            results.setdefault("duplicate_channel_entries", []).append(channel_key)
            continue
        attempted_channel_ids.add(expected_channel_id)

        # 2026-01-30 / 2026-12-25: PRE-CHECK — skip channels that had 0 unlisted videos recently
        # OR are sleeping in their WSP 15 complete-channel timeout (6h -> 12h cap).
        if _should_skip_channel(channel_key, schedule_cache, channel_id=expected_channel_id):
            _in_complete_to, _rem_to_sec = False, 0.0
            try:
                from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
                    is_channel_in_complete_timeout,
                )
                _in_complete_to, _rem_to_sec = is_channel_in_complete_timeout(
                    channel_key, channel_id=expected_channel_id
                )
            except Exception:
                _in_complete_to, _rem_to_sec = False, 0.0
            if _in_complete_to:
                print(
                    f"[SKIP][COMPLETE-TIMEOUT] {channel_key} all goals complete — sleeping "
                    f"{_rem_to_sec / 3600.0:.1f}h before next check"
                )
                _skip_reason = "complete_channel_timeout"
            else:
                cache_entry = schedule_cache.get(channel_key, {})
                mins_ago = (_time.time() - cache_entry.get("last_checked_ts", 0)) / 60
                cooldown_mins = _channel_empty_cooldown_seconds(cache_entry) / 60
                print(f"[SKIP] {channel_key} had 0 unlisted videos {mins_ago:.0f}m ago (adaptive cooldown: {cooldown_mins:.0f}m)")
                _skip_reason = "no_unlisted_recent"
            results["channels"][channel_key] = {
                "channel_id": expected_channel_id,
                "requested_channel_id": expected_channel_id,
                "status": "no_eligible_candidates",
                "prior_empty_pass_settled": True,
                "unlisted_inventory": {"complete": True, "count": 0, "remaining": 0},
                "total_scheduled": 0, "total_errors": 0, "total_skipped": 0,
                "scheduled": [], "submitted_ids": [], "reserved_ids": [],
                "skipped_reason": _skip_reason,
                "timeout_remaining_seconds": _rem_to_sec if _in_complete_to else 0.0,
                "cycle_seconds": 0,
            }
            vitals.record_channel(processed=True)
            continue

        # The first channel needs the same access proof as later channels.
        # Failed access must stay outside the broad scheduling/CPS fallback.
        target_name = _DISPLAY_NAMES.get(channel_key, channel_key)
        try:
            swapper = TarsAccountSwapper(driver)
            switch_ok = asyncio.run(swapper.swap_to(target_name, navigate_to_comments=False))
            access_ok = switch_ok is True and asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id))
        except Exception:
            access_ok = False
        if not access_ok:
            result = {"error": "receiving_channel_not_verified", "total_errors": 1,
                      "requested_channel_id": expected_channel_id}
            fallback = CHANNEL_FALLBACKS.get(target_name)
            if fallback:
                # Never change the requested label after binding its scheduler.
                # The fallback gets its own canonical rotation entry and budget.
                result["fallback_deferred_to"] = fallback
            results["channels"][channel_key] = result
            print(f"[BLOCKED] {channel_key}: receiving account not verified; no scheduling attempted")
            vitals.record_channel(processed=False)
            continue

        # Exceptions after entering a writer have an unknown outcome; they do
        # not authorize a second writer against the same channel.
        cycle_started = False
        # Run scheduler for this channel
        try:
            scheduler = YouTubeShortsScheduler(channel_key, dry_run=dry_run)
            if (scheduler.channel_id != expected_channel_id
                    or scheduler.config.get("id") != expected_channel_id
                    or scheduler.tracker.channel_id != expected_channel_id):
                results["channels"][channel_key] = {"error": "scheduler_channel_binding_mismatch", "total_errors": 1}
                vitals.record_channel(processed=False)
                continue
            scheduler.driver = driver  # Reuse existing driver
            scheduler.dom = None  # Will be created on first use

            # Initialize DOM
            from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import YouTubeStudioDOM
            scheduler.dom = YouTubeStudioDOM(driver)
            
            # HARDENED: Check for oops page before scheduling
            if _is_oops_page(driver):
                print(f"[OOPS] 🚨 Permission error detected for {channel_key}")
                vitals.record_oops()  # Track oops event
                
                results["channels"][channel_key] = {"error": "oops_page", "total_errors": 1,
                    "fallback_deferred_to": CHANNEL_FALLBACKS.get(target_name)}
                vitals.record_channel(processed=False)
                continue

            if not asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id)):
                results["channels"][channel_key] = {"error": "receiving_channel_changed", "total_errors": 1}
                vitals.record_channel(processed=False)
                continue

            # SHORTS_SCHEDULE_ROTATION_FAIRNESS_PHASE1: cap THIS channel to the
            # per-pass budget so we schedule ~3 days then rotate. max_videos only
            # limits the count inside run_scheduling_cycle (no other behavior).
            pass_budget = min(max_per_channel, per_channel_per_pass)
            known = future_counts.get(channel_key)
            cache_row = schedule_cache.get(channel_key) if isinstance(schedule_cache, dict) else None
            cached_unlisted = (
                max(0, int(cache_row.get("last_unlisted_count", 0) or 0))
                if isinstance(cache_row, dict) and cache_row.get("channel_id") == expected_channel_id
                else 0
            )
            sibling_needs_refill = any(
                (future_counts.get(sib) is None or future_counts.get(sib, 0) < refill_target)
                and not _is_verified_empty_channel(sib, schedule_cache)
                for sib in channels if sib != channel_key
            )
            try:
                surplus_drain_cap = max(0, int(os.getenv("YT_SURPLUS_DRAIN_PER_PASS", "4")))
            except ValueError:
                surplus_drain_cap = 4
            allow_surplus_drain = bool(
                refill_target > 0 and known is not None and known >= refill_target
                and not sibling_needs_refill and cached_unlisted > 0 and surplus_drain_cap > 0
            )
            if refill_target > 0 and known is not None and known >= refill_target and not allow_surplus_drain:
                print(
                    f"[PIPE-TARGET-MET] {channel_key}: {known} >= {refill_target} scheduled in pipe "
                    f"-> rotating to Indexing / Enhancement / Comments"
                )
                preopt_summary = None
                if (
                    not dry_run
                    and cached_unlisted > 0
                    and os.getenv("YT_UNLISTED_PREOPT_ENABLED", "false").lower() in ("1", "true", "yes")
                ):
                    try:
                        from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
                            preoptimize_unlisted_batch,
                        )
                        preopt_cap = max(1, int(os.getenv("YT_UNLISTED_PREOPT_PER_PASS", "2")))
                        print(
                            f"[PRE-OPTIMIZE] {channel_key}: pipe >= {refill_target} met; "
                            f"pre-optimizing up to {preopt_cap} still-Unlisted video(s) via Ask Studio"
                        )
                        preopt_summary = asyncio.run(
                            preoptimize_unlisted_batch(
                                driver,
                                channel_key,
                                expected_channel_id,
                                content_type="short",
                                max_videos=preopt_cap,
                                stop_event=stop_event,
                            )
                        )
                    except Exception as preopt_exc:
                        print(f"[PRE-OPTIMIZE] {channel_key}: skipped ({preopt_exc})")
                channel_results = {
                    "channel": scheduler.channel_name,
                    "channel_id": expected_channel_id,
                    "requested_channel_id": expected_channel_id,
                    "status": "pipe_target_met",
                    "saved_state_verified": True,
                    "confirmed_future_scheduled": known,
                    "pipe_target": refill_target,
                    "total_scheduled": 0,
                    "total_errors": 0,
                    "total_skipped": 0,
                    "scheduled": [],
                    "skipped": [],
                    "errors": [],
                    "submitted_ids": [],
                    "reserved_ids": [],
                    "cycle_seconds": 0,
                }
                if preopt_summary is not None:
                    channel_results["unlisted_preoptimization"] = preopt_summary
            else:
                if allow_surplus_drain:
                    pass_budget = min(pass_budget, surplus_drain_cap)
                    print(
                        f"[SURPLUS-DRAIN] {channel_key}: pipe {known}>={refill_target} met across active siblings; "
                        f"draining up to {pass_budget} of {cached_unlisted} cached unlisted videos"
                    )
                elif known is not None and 0 < refill_target - known < pass_budget:
                    pass_budget = refill_target - known
                cycle_started = True
                channel_results = asyncio.run(
                    scheduler.run_scheduling_cycle(max_videos=pass_budget)
                )
            if isinstance(channel_results, dict) and channel_results.get("editor_hold") is True:
                result = dict(channel_results, requested_channel_id=expected_channel_id)
                if result.get("channel_id") != expected_channel_id:
                    result = dict(requested_channel_id=expected_channel_id, error="editor_owner_mismatch",
                                  total_errors=1, hold_reason="editor_owner_mismatch", editor_hold=True)
                results["channels"][channel_key] = result
                results["operator_handoff_required"] = True
                return results
            if (not isinstance(channel_results, dict)
                    or channel_results.get("channel_id") != expected_channel_id
                    or not asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id))):
                results["channels"][channel_key] = {"error": "post_cycle_receiving_channel_not_verified",
                    "requested_channel_id": expected_channel_id, "total_errors": 1,
                    "outcome": "unverified", "reported_cycle": channel_results}
                continue
            channel_results["requested_channel_id"] = expected_channel_id
            results["channels"][channel_key] = channel_results
            
            # Track vitals
            scheduled = channel_results.get('total_scheduled', 0)
            errors = channel_results.get('total_errors', 0)
            for _ in range(scheduled):
                vitals.record_op(success=True)
            for _ in range(errors):
                vitals.record_op(success=False)
            vitals.record_channel(processed=True)
            
            print(f"[OK] {channel_key}: Scheduled {scheduled}, Errors {errors}")
            # SHORTS_SCHEDULE_ROTATION_FAIRNESS_PHASE1 breadcrumb: per-channel
            # scheduled count vs per-pass budget; rotation moves to next channel.
            print(
                f"[ROTATION] {channel_key}: scheduled {scheduled}/{pass_budget} this pass "
                f"-> rotating to next channel (remaining backlog drains next PHASE 3)"
            )
            print(vitals.to_dashboard())  # Show updated vitals
            vitals.emit_to_telemetry(phase=f"channel_{channel_key}")  # Store for 012 review

            # 2026-01-30: Record result for pre-check cache.
            # "unlisted_found" = total videos the scheduler saw (scheduled + skipped + errors).
            # If 0, the channel had no unlisted content at all → skip next cycle.
            unlisted_found = scheduled + errors + len(channel_results.get("skipped", []))
            inventory_complete = channel_results.get("inventory_complete") is True
            if unlisted_found > 0 or inventory_complete:
                _record_channel_result(channel_key, schedule_cache, unlisted_found,
                    len(channel_results.get("skipped", [])), channel_id=expected_channel_id,
                    inventory_complete=inventory_complete)
            
            # 2026-02-05: VIDEO PROCESSING PASS -- process Videos tab for channels
            # that produce uploads (vlogs), not just shorts (FFCPLN songs).
            # LONG_FORM_SCHEDULING_ENABLE_PHASE1: master-gated by
            # YT_VIDEO_PROCESSING_ENABLED (DEFAULT OFF -- OUTWARD-FACING: scheduling a
            # long-form upload publishes it PUBLIC at its slot, so 012 enables this
            # deliberately). When ON, every channel whose registry content_types
            # include "upload" runs the Videos-tab pass (now all 4 channels).
            #
            # YOUTUBE_ROTATION_UNIFIED_SHORTS_VIDEOS_SIGNAL_PHASE1 priority gate:
            # If _pass_video_ranking has a ranking for this channel and its
            # total_deficit == 0 (videos coverage sufficient), skip the video pass
            # for this channel this cycle. This is priority-ONLY: does NOT change
            # YT_VIDEO_PROCESSING_ENABLED default, does NOT alter upload scheduling
            # behavior, does NOT create new navigation outside the existing pass.
            # Addendum F: VIDEO_PASS_PRIORITY_ONLY_NO_VIDEO_BEHAVIOR_CHANGE.
            video_processing_enabled = os.getenv("YT_VIDEO_PROCESSING_ENABLED", "false").lower() in ("1", "true", "yes")
            if video_processing_enabled and not asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id)):
                channel_results["video_pass_error"] = "receiving_channel_changed"
                channel_results["total_errors"] = channel_results.get("total_errors", 0) + 1
                continue
            if video_processing_enabled:
                # YOUTUBE_ROTATION_UNIFIED_SHORTS_VIDEOS_SIGNAL_PHASE1 priority gate:
                # If _pass_video_ranking has an entry for this channel with
                # total_deficit == 0, skip the video pass (coverage sufficient).
                # Addendum F: priority-only, no video scheduling behavior change.
                _vrow = _pass_video_ranking.get(channel_key)
                _video_pass_skipped = (
                    _vrow is not None and int(_vrow.get("total_deficit", 1)) == 0
                )
                if _video_pass_skipped:
                    print(
                        f"[VIDEO][PRIORITY] {channel_key}: videos coverage sufficient "
                        f"(deficit=0 from live signal) -> skipping video pass this cycle"
                    )
                    results["channels"].setdefault(channel_key, {}).update(
                        {"video_pass_skipped_reason": "videos_deficit_zero_live_signal"}
                    )
                else:
                    reg_channel = get_channel_by_key(channel_key)
                    channel_content_types = (reg_channel or {}).get("content_types", ["short"])
                    pipe_now = (known or 0) + scheduled if known is not None else None
                    if refill_target > 0 and pipe_now is not None and pipe_now >= refill_target:
                        print(
                            f"[VIDEO][PIPE-TARGET-MET] {channel_key}: {pipe_now} >= {refill_target} "
                            f"scheduled across Shorts+Videos -> skipping video refill this pass"
                        )
                        results["channels"].setdefault(channel_key, {}).update(
                            {"video_pass_skipped_reason": "pipe_target_met"}
                        )
                    elif "upload" in channel_content_types:
                        print(f"\n[VIDEO] Processing Videos tab for {channel_key}...")
                        try:
                            from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import ContentPageScheduler
                            from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker

                            vps = ContentPageScheduler(driver)
                            if (vps.navigate_to_content(channel_key, content_type="upload", visibility="UNLISTED")
                                    and asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id))):
                                import inspect
                                if "content_type" in inspect.signature(ScheduleTracker).parameters:
                                    vps_tracker = ScheduleTracker(expected_channel_id, content_type="upload")
                                else:
                                    vps_tracker = ScheduleTracker(expected_channel_id)
                                vps_config = None
                                try:
                                    from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import get_channel_config
                                    vps_config = get_channel_config(channel_key)
                                except Exception:
                                    pass

                                # LONG_FORM_TZ_PEAK_WINDOW_PHASE1: use the canonical
                                # US-ET peak slots as the ET base (identical to the
                                # shorts path scheduler.py:90), NOT the bare per-account
                                # time_slots. These ET slots get DST-converted to the
                                # channel account tz inside schedule_all_visible via the
                                # channel_tz forwarded below (#847 conversion path), so
                                # long-form publishes at the US peak for EVERY channel.
                                vps_time_slots = get_peak_slots_et()

                                # LONG_FORM_SCHEDULING_ENABLE_PHASE1: per-channel per-pass
                                # ROTATION budget (mirror of the shorts #858 fairness fix).
                                # Without this the FIRST upload-eligible channel would drain
                                # its whole long-form backlog (bounded only by max_per_channel)
                                # before the loop rotates -> channel-starving. Cap each channel
                                # to a few days of long-form per pass; the daemon's next PHASE 3
                                # re-invocation continues draining round-robin.
                                # Default "8" = 2 days x 4/day (max_per_day=4 below). Tunable via
                                # YT_VIDEO_PER_CHANNEL_PER_PASS; non-positive/garbage -> default.
                                try:
                                    vps_per_pass = int(os.getenv("YT_VIDEO_PER_CHANNEL_PER_PASS", "8"))
                                except (TypeError, ValueError):
                                    vps_per_pass = 8
                                if vps_per_pass <= 0:
                                    vps_per_pass = 8
                                vps_max = min(max_per_channel, vps_per_pass)  # rotation-budgeted
                                if refill_target > 0 and pipe_now is not None and 0 < refill_target - pipe_now < vps_max:
                                    vps_max = refill_target - pipe_now

                                # LONG_FORM_TZ_PEAK_WINDOW_PHASE1 (#847 follow-up, GAP CLOSED):
                                # The channel's Studio-account tz (registry field) is now
                                # forwarded into schedule_all_visible, which DST-converts the
                                # canonical ET peak slots above to that account's local
                                # wall-clock -- identical to the shorts path
                                # (scheduler.py self.channel_tz). So long-form publishes at the
                                # US-ET peak for EVERY channel: identity for ET-account channels
                                # (foundups/antifafm), shifted for Asia/Tokyo (move2japan/undaodu).
                                vps_channel_tz = (vps_config or {}).get("timezone")
                                vps_tz = vps_channel_tz or "as-is"

                                # LONG_FORM_SCHEDULING_ENABLE_PHASE1 breadcrumb: pass is running.
                                # tz here is now the ET->account conversion target, not a warning.
                                print(
                                    f"[VIDEO][LONG-FORM] {channel_key}: pass START "
                                    f"(budget={vps_max}/pass, max_per_day=4, "
                                    f"ET-peak->tz={vps_tz})"
                                )

                                vps_results = asyncio.run(
                                    vps.schedule_all_visible(
                                        tracker=vps_tracker,
                                        time_slots=vps_time_slots,
                                        max_per_day=4,  # Lower rate for long-form videos
                                        max_videos=vps_max,
                                        stop_event=stop_event,
                                        channel_tz=vps_channel_tz,
                                    )
                                )

                                vps_results["requested_channel_id"] = expected_channel_id
                                vps_results["channel_id"] = expected_channel_id
                                if not asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id)):
                                    results["channels"][f"{channel_key}_videos"] = {
                                        "error": "post_cycle_receiving_channel_not_verified", "total_errors": 1,
                                        "requested_channel_id": expected_channel_id, "outcome": "unverified",
                                        "reported_cycle": vps_results}
                                    continue
                                vps_scheduled = vps_results.get("total_scheduled", 0)
                                vps_errors = vps_results.get("total_errors", 0)
                                print(f"[VIDEO] {channel_key}: {vps_scheduled} videos scheduled, {vps_errors} errors")
                                # LONG_FORM_SCHEDULING_ENABLE_PHASE1 breadcrumb: per-channel
                                # scheduled count vs per-pass budget; rotation moves to next.
                                print(
                                    f"[VIDEO][LONG-FORM] {channel_key}: scheduled "
                                    f"{vps_scheduled}/{vps_max} this pass -> rotating "
                                    f"(remaining long-form backlog drains next PHASE 3)"
                                )

                                # Track in vitals
                                vitals.record_scheduling_cycle(vps_scheduled)
                                for _ in range(vps_scheduled):
                                    vitals.record_op(success=True)
                                vps_err_rows = vps_results.get("errors") if isinstance(vps_results, dict) else None
                                vps_local_inv_only = bool(
                                    vps_errors
                                    and isinstance(vps_err_rows, list)
                                    and vps_err_rows
                                    and not vps_results.get("submitted_ids")
                                    and not vps_results.get("reserved_ids")
                                    and not vps_results.get("editor_hold")
                                    and all(
                                        isinstance(e, dict)
                                        and e.get("error") in {"unlisted_inventory_unverified", "calendar_not_qualified"}
                                        for e in vps_err_rows
                                    )
                                )
                                if vps_local_inv_only and hasattr(vitals, "record_channel_inventory_error"):
                                    for _ in range(vps_errors):
                                        vitals.record_channel_inventory_error()
                                else:
                                    for _ in range(vps_errors):
                                        vitals.record_op(success=False)

                                # Store video results alongside shorts; normalize pure no-write
                                # optional Long-Form refusals so qualified Shorts release Phase 2 Indexing.
                                if vps_local_inv_only and vps_scheduled == 0:
                                    results["channels"][f"{channel_key}_videos"] = {
                                        "channel_id": expected_channel_id,
                                        "requested_channel_id": expected_channel_id,
                                        "status": "blocked",
                                        "reason": "long_form_calendar_unqualified",
                                        "total_errors": 0,
                                        "total_scheduled": 0,
                                        "scheduled": [],
                                    }
                                else:
                                    results["channels"][f"{channel_key}_videos"] = vps_results
                            else:
                                print(f"[VIDEO] Navigation to Videos tab failed for {channel_key}")
                        except Exception as vps_err:
                            print(f"[VIDEO] Video processing error for {channel_key}: {vps_err}")
                            logger.error(f"Video processing error: {vps_err}", exc_info=True)

            # AUTO-STOP: Check for critical vitals
            alert = vitals.check_and_alert()
            if alert:
                print(alert)
                print("[AUTO-STOP] 🛑 Aborting rotation due to critical vitals")
                results["abort"] = True
                results["vitals"] = vitals.to_dict()
                break

            # 2026-02-01: Check stop signal after each channel too
            if stop_event is not None and stop_event.is_set():
                print(f"[STOP] ⛔ Stop signal received after {channel_key} — stopping rotation")
                results["aborted_by_stop_signal"] = True
                break

        except Exception as e:
            print(f"[ERROR] {channel_key} failed: {e}")
            vitals.record_op(success=False)
            vitals.record_channel(processed=False)
            results["channels"][channel_key] = {"error": str(e), "total_errors": 1,
                "requested_channel_id": expected_channel_id,
                "outcome": "unverified" if cycle_started else "not_submitted"}

            # 2026-02-01: CONTENT PAGE FALLBACK — if per-video scheduling fails,
            # try the Content Page Scheduler (inline popup from video list table).
            cps_enabled = os.getenv("YT_CPS_FALLBACK_ENABLED", "true").lower() in ("1", "true", "yes")
            if (cps_enabled and not dry_run and not cycle_started
                    and asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id))):
                print(f"[FALLBACK] Trying Content Page Scheduler for {channel_key}...")
                try:
                    from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import ContentPageScheduler
                    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker

                    cps = ContentPageScheduler(driver)
                    if (cps.navigate_to_content(channel_key, visibility="UNLISTED")
                            and asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id))):
                        cps_tracker = ScheduleTracker(expected_channel_id)
                        cps_config = None
                        try:
                            from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import get_channel_config
                            cps_config = get_channel_config(channel_key)
                        except Exception:
                            pass

                        cps_time_slots = (cps_config or {}).get("time_slots", [
                            "12:00 AM", "3:00 AM", "6:00 AM", "9:00 AM",
                            "12:00 PM", "3:00 PM", "6:00 PM", "9:00 PM",
                        ])
                        cps_max = min(max_per_channel, 5)  # Conservative fallback limit

                        cps_results = asyncio.run(
                            cps.schedule_all_visible(
                                tracker=cps_tracker,
                                time_slots=cps_time_slots,
                                max_per_day=8,
                                max_videos=cps_max,
                                stop_event=stop_event,
                            )
                        )

                        cps_results["requested_channel_id"] = expected_channel_id
                        cps_results["channel_id"] = expected_channel_id
                        if not asyncio.run(_has_schedule_target_access(swapper, channel_key, expected_channel_id)):
                            results["channels"][channel_key].update({"outcome": "unverified",
                                "requested_channel_id": expected_channel_id, "reported_cycle": cps_results})
                            continue
                        cps_scheduled = cps_results.get("total_scheduled", 0)
                        cps_errors = cps_results.get("total_errors", 0)
                        print(f"[FALLBACK] CPS result: {cps_scheduled} scheduled, {cps_errors} errors")

                        # Merge CPS results
                        if cps_scheduled > 0:
                            results["channels"][channel_key] = cps_results
                            results["channels"][channel_key]["method"] = "content_page_fallback"
                            for _ in range(cps_scheduled):
                                vitals.record_op(success=True)
                            vitals.record_channel(processed=True)
                    else:
                        print(f"[FALLBACK] CPS navigation failed for {channel_key}")
                except ImportError as cps_ie:
                    print(f"[FALLBACK] CPS not available: {cps_ie}")
                except Exception as cps_err:
                    print(f"[FALLBACK] CPS failed: {cps_err}")

    # 2026-02-05 / 2026-12-26 (YT-DAE-S13b): CALENDAR AUDIT WITH MEMEX RETENTION
    # Trust the last healthy archived calendar audit in Memex when 0 new videos were scheduled
    # on that channel this pass, eliminating repetitive 'Has schedule' Studio table scans.
    audit_enabled = os.getenv("YT_SCHEDULE_AUDIT_ENABLED", "true").lower() in ("1", "true", "yes")
    if audit_enabled and not dry_run and not results.get("abort"):
        print(f"\n[AUDIT] Checking calendar audit / Memex archive for {len(channels)} channels...")
        for channel_key_audit in channels:
            try:
                ch_cfg_audit = get_channel_by_key(channel_key_audit) or {}
                ch_id_audit = str(ch_cfg_audit.get("id") or "").strip()
                ch_res_audit = results["channels"].get(channel_key_audit) or {}
                newly_scheduled = int(ch_res_audit.get("total_scheduled", 0) or 0) + int(
                    (results["channels"].get(f"{channel_key_audit}_videos") or {}).get("total_scheduled", 0) or 0
                )
                from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
                    load_archived_calendar_audit,
                    runtime_feature_default,
                    save_archived_calendar_audit,
                )
                if newly_scheduled == 0 and ch_id_audit and runtime_feature_default("YT_TRUST_MEMEX_CALENDAR_AUDIT", True):
                    archived_audit = load_archived_calendar_audit(channel_key_audit, ch_id_audit)
                    if archived_audit is not None:
                        age_mins = float(archived_audit.get("archive_age_seconds") or 0.0) / 60.0
                        print(
                            f"[AUDIT][MEMEX] {channel_key_audit}: trusting last archived audit "
                            f"({archived_audit.get('total_scheduled')} scheduled, 0 conflicts, age={age_mins:.0f}m)"
                        )
                        results["channels"].setdefault(channel_key_audit, {})["audit"] = archived_audit
                        continue

                from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import ContentPageScheduler
                audit_cps = ContentPageScheduler(driver)
                audit_result = audit_cps.audit_calendar(channel_key_audit, max_per_day=8)
                conflicts = len(audit_result.get("conflicts", []))
                heavy_days = len(audit_result.get("heavy_days", []))
                if audit_result.get("status") == "complete":
                    total_scheduled_audit = audit_result.get("total_scheduled")
                    print(f"[AUDIT] {channel_key_audit}: {total_scheduled_audit} scheduled, {conflicts} conflicts, {heavy_days} heavy days")
                    if ch_id_audit:
                        save_archived_calendar_audit(channel_key_audit, ch_id_audit, audit_result)
                else:
                    print(f"[AUDIT] {channel_key_audit}: incomplete inventory; scheduled total unknown")
                results["channels"].setdefault(channel_key_audit, {})["audit"] = audit_result
            except Exception as audit_err:
                print(f"[AUDIT] {channel_key_audit} audit failed: {audit_err}")

    # Summary
    print("\n" + "=" * 60)
    print("[SUMMARY] Multi-Channel Scheduling Results")
    print("=" * 60)
    total_scheduled = 0
    total_errors = 0
    total_skipped = 0
    total_seconds = 0.0
    for ch, res in results["channels"].items():
        scheduled = res.get("total_scheduled", 0)
        errors = res.get("total_errors", 0)
        skipped = res.get("total_skipped", 0)
        secs = res.get("cycle_seconds", 0)
        total_scheduled += scheduled
        total_errors += errors
        total_skipped += skipped
        total_seconds += secs
        status = "OK" if errors == 0 else "WARN"
        print(f"  [{status}] {ch:<15} {scheduled:>3} scheduled | {errors:>2} errors | {skipped:>2} skipped | {secs:.0f}s")
        # Show date spread per channel
        for v in res.get("scheduled", []):
            print(f"        {v.get('video_id', '?'):>12} → {v.get('date', '?')} @ {v.get('time', '?')}")
    print("-" * 60)
    print(f"  TOTAL:  {total_scheduled} scheduled | {total_errors} errors | {total_skipped} skipped | {total_seconds:.0f}s")
    if total_scheduled > 0:
        print(f"  AVG:    {total_seconds / total_scheduled:.1f}s per video")
    print(vitals.to_dashboard())  # Final vitals
    results["vitals"] = vitals.to_dict()
    results["total_scheduled"] = total_scheduled
    results["total_errors"] = total_errors
    results["total_seconds"] = round(total_seconds, 1)

    # 2026-01-30: Save schedule cache for next cycle's pre-checks & refresh WSP 15 Memex
    if not dry_run:
        _save_schedule_cache(schedule_cache)

    # 2026-01-30: RESTORE browser to origin URL after scheduling rotation only when
    # doing so does not split a Studio Brand-Account Manager session across channel IDs.
    if origin_url and len(channels) > 1:
        try:
            current_url = driver.current_url
            if current_url != origin_url:
                if _can_restore_origin_without_account_split(origin_url, current_url):
                    print(f"[RESTORE] Returning browser to origin channel...")
                    driver.get(origin_url)
                    import time as _restore_time
                    _restore_time.sleep(3)
                    print(f"[RESTORE] Browser restored to: {origin_url[:80]}...")
                else:
                    print(
                        "[RESTORE] Skipping cross-account raw URL restore to avoid "
                        "Studio Brand-Account split-brain session"
                    )
            else:
                print(f"[RESTORE] Browser already on origin — no restore needed")
        except Exception as restore_err:
            print(f"[RESTORE] ⚠️ Failed to restore origin: {restore_err}")

    return results


# CLI entry point
if __name__ == "__main__":
    import argparse

    # WRE preflight for CLI entry
    if _WRE_PREFLIGHT_AVAILABLE and run_dae_preflight:
        if not run_dae_preflight("youtube_shorts_cli"):
            print("[ABORT] WRE preflight failed - startup blocked")
            import sys
            sys.exit(1)

    parser = argparse.ArgumentParser(description="YouTube Shorts Scheduler")
    parser.add_argument("--mode", choices=["enhance", "schedule"], default="enhance")
    parser.add_argument("--channel", help="YouTube channel ID")
    parser.add_argument("--batch", action="store_true", help="Process all unlisted")
    parser.add_argument("--dry-run", action="store_true", help="Preview only")
    parser.add_argument("--browser", choices=["chrome", "edge"], help="Run multi-channel rotation for browser")
    parser.add_argument("--max-per-channel", type=int, default=5, help="Max videos per channel in rotation")
    # 2026-02-01: Content Page Scheduler CLI options
    parser.add_argument("--content-page", action="store_true", help="Use Content Page Scheduler (inline popup)")
    parser.add_argument("--audit", action="store_true", help="Audit calendar for conflicts/gaps (no scheduling)")
    parser.add_argument("--channel-key", help="Channel key for CPS: move2japan, undaodu, foundups, antifafm")

    args = parser.parse_args()

    if args.content_page or args.audit:
        # Content Page Scheduler mode
        from modules.platform_integration.youtube_shorts_scheduler.src.content_page_scheduler import (
            run_content_page_scheduler,
        )
        run_content_page_scheduler(
            browser=args.browser or "edge",
            channel_key=args.channel_key or "foundups",
            mode=args.mode,
            max_videos=args.max_per_channel,
            audit_only=args.audit,
        )
    elif args.browser:
        # Multi-channel rotation mode
        run_multi_channel_scheduler(
            browser=args.browser,
            mode=args.mode,
            max_per_channel=args.max_per_channel,
            dry_run=args.dry_run,
        )
    else:
        run_shorts_scheduler(
            mode=args.mode,
            channel_id=args.channel,
            batch=args.batch,
            dry_run=args.dry_run
        )
