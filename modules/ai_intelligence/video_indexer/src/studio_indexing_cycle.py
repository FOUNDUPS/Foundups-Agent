# -*- coding: utf-8 -*-
"""
Multi-Channel Studio Video Indexing Cycle, Empty-Catalog Cooldown, and Daemon Loop.

Extracted from studio_ask_indexer.py per WSP 62 (< 900 LOC ai_intelligence limit).
Resolves runtime collaborators through studio_ask_indexer so existing test monkeypatches hold.
"""

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from . import studio_ask_indexer as _sai

logger = logging.getLogger(__name__)


# Canonical, ordered Studio list passes for a channel: long-form first, shorts
# second. A channel with no usable registry content_types is indexed on BOTH.
_DEFAULT_INDEX_PASSES = ("upload", "short")


def _resolve_index_passes(channel_id: str) -> List[str]:
    """Return the ordered list of content-type passes for ``channel_id``.

    INDEXER_SHORTS_PASS: derived from the channel registry ``content_types``
    (move2japan/undaodu = ["short","upload"] -> both; foundups/antifafm =
    ["short"] -> shorts only). Unknown channel or missing/empty content_types
    falls back to indexing BOTH lists. Order is normalized to upload-then-short
    so long-form is indexed first, shorts second.
    """
    try:
        channel_entry = _sai.get_channel_by_id(channel_id) or {}
        content_types = channel_entry.get("content_types") or []
        wanted = {str(ct).strip().lower() for ct in content_types}
    except Exception as e:
        logger.warning(f"[VIDEO-INDEX] content_types lookup failed for {channel_id}: {e}")
        wanted = set()

    passes = [ct for ct in _DEFAULT_INDEX_PASSES if ct in wanted]
    if not passes:
        # Absent / unrecognized content_types -> default to both passes.
        passes = list(_DEFAULT_INDEX_PASSES)
    return passes


def _merge_pass_results(channel_id: str, pass_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Combine per-pass index_channel_videos summaries into one channel summary.

    Sums indexed/skipped/failed across passes, unions the indexed video ids, and
    keeps a per-pass breakdown (``passes``) so shorts vs long-form contribution
    stays observable. Pass-level errors are surfaced under ``pass_errors``.
    """
    merged: Dict[str, Any] = {
        "channel_id": channel_id,
        "indexed": 0,
        "skipped": 0,
        "failed": 0,
        "videos": [],
        "passes": {},
    }
    pass_errors: Dict[str, str] = {}
    for pr in pass_results:
        ct = pr.get("content_type", "unknown")
        merged["indexed"] += int(pr.get("indexed", 0) or 0)
        merged["skipped"] += int(pr.get("skipped", 0) or 0)
        merged["failed"] += int(pr.get("failed", 0) or 0)
        merged["videos"].extend(pr.get("videos", []) or [])
        merged["passes"][ct] = pr
        if pr.get("error"):
            pass_errors[ct] = pr["error"]
    if pass_errors:
        merged["pass_errors"] = pass_errors
    return merged


_INDEX_AUDIT_FILENAME = "_channel_index_audit.json"
_SCHEDULE_CACHE_REL = Path("modules/platform_integration/youtube_shorts_scheduler/memory/channel_schedule_cache.json")


def _load_index_audit_cache(index_root: Path) -> Dict[str, Any]:
    path = Path(index_root) / _INDEX_AUDIT_FILENAME
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_index_audit_cache(index_root: Path, audit_cache: Dict[str, Any]) -> None:
    if not isinstance(audit_cache, dict):
        return
    path = Path(index_root) / _INDEX_AUDIT_FILENAME
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(audit_cache, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _index_empty_cooldown_seconds(entry: Optional[Dict[str, Any]]) -> float:
    try:
        base = float(int(os.getenv("YT_INDEX_SKIP_COOLDOWN", "1800")))
    except ValueError:
        base = 1800.0
    try:
        max_cd = max(base, float(int(os.getenv("YT_EMPTY_INDEX_MAX_COOLDOWN", "14400"))))
    except ValueError:
        max_cd = max(base, 14400.0)
    if not isinstance(entry, dict):
        return base
    try:
        streak = max(1, int(entry.get("consecutive_empty_passes", 1) or 1))
    except (TypeError, ValueError):
        streak = 1
    return min(max_cd, base * (2 ** min(streak - 1, 6)))


def _record_index_audit_result(
    audit_cache: Dict[str, Any],
    channel_key: str,
    channel_id: str,
    *,
    indexed_count: int,
    had_error_or_defer: bool,
    now_ts: Optional[float] = None,
) -> None:
    if not isinstance(audit_cache, dict) or not channel_key or not channel_id or had_error_or_defer:
        return
    ts = float(now_ts if now_ts is not None else _sai.time.time())
    prev = audit_cache.get(channel_key)
    prev_streak = 0
    if isinstance(prev, dict) and prev.get("channel_id") == channel_id:
        try:
            prev_streak = max(0, int(prev.get("consecutive_empty_passes", 0) or 0))
        except (TypeError, ValueError):
            prev_streak = 0
    streak = (prev_streak + 1) if indexed_count == 0 else 0
    audit_cache[channel_key] = {
        "channel_id": channel_id,
        "last_indexed": int(indexed_count),
        "consecutive_empty_passes": streak,
        "settled_empty": indexed_count == 0,
        "last_checked_ts": ts,
        "last_checked": _sai.datetime.now().isoformat(),
    }


def _score_channel_indexing_need(
    channel_entry: Dict[str, Any],
    index_root: Path,
    *,
    schedule_cache: Optional[Dict[str, Any]] = None,
    audit_cache: Optional[Dict[str, Any]] = None,
    base_budget: int = 3,
    pipe_target: int = 20,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Compute zero-hardcoding Ask Studio indexing priority & adaptive batch budget for one channel."""
    channel_id = str(channel_entry.get("id") or "").strip()
    channel_key = str(channel_entry.get("key") or channel_id).strip().lower()
    now_val = float(now_ts if now_ts is not None else _sai.time.time())

    ch_dir = Path(index_root) / channel_key
    total_artifacts = 0
    ask_count = 0
    if ch_dir.is_dir():
        for jf in ch_dir.glob("*.json"):
            if jf.name.startswith("_"):
                continue
            total_artifacts += 1
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
                prov = ((jd.get("metadata") or {}).get("provenance") or {}) if isinstance(jd, dict) else {}
                if isinstance(prov, dict) and prov.get("provider") == "youtube_studio_ask":
                    ask_count += 1
            except (OSError, ValueError):
                pass
    non_ask_backlog = max(0, total_artifacts - ask_count)

    audit_row = (audit_cache or {}).get(channel_key) if isinstance(audit_cache, dict) else None
    valid_audit = isinstance(audit_row, dict) and audit_row.get("channel_id") == channel_id
    empty_streak = int(audit_row.get("consecutive_empty_passes", 0) or 0) if valid_audit else 0
    in_cooldown = False
    if valid_audit and empty_streak > 0:
        elapsed = now_val - float(audit_row.get("last_checked_ts", 0) or 0)
        in_cooldown = elapsed < _index_empty_cooldown_seconds(audit_row)

    sched_row = (schedule_cache or {}).get(channel_key) if isinstance(schedule_cache, dict) else None
    valid_sched = isinstance(sched_row, dict) and sched_row.get("channel_id") == channel_id
    sched_empty = bool(
        valid_sched
        and sched_row.get("inventory_complete") is True
        and sched_row.get("last_unlisted_count") == 0
    )
    cached_unlisted = max(0, int(sched_row.get("last_unlisted_count", 0) or 0)) if valid_sched else 0

    pipe_met = False
    if pipe_target > 0 and channel_id:
        try:
            from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker
            st = ScheduleTracker(channel_id)
            if st.tracker_file.exists():
                fc = st.confirmed_future_count(channel_entry.get("timezone") or "America/New_York")
                pipe_met = bool(fc is not None and fc >= pipe_target)
        except Exception:
            pipe_met = False

    is_empty_tier = 1 if (empty_streak > 0 or (non_ask_backlog == 0 and sched_empty)) else 0
    sched_unindexed_count = 0
    if schedule_cache is None and channel_id:
        try:
            from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
                get_scheduled_unindexed_video_ids,
                is_channel_in_complete_timeout,
            )
            sched_unindexed_count = len(
                get_scheduled_unindexed_video_ids(channel_id, channel_key, index_root=index_root)
            )
            if sched_unindexed_count == 0 and non_ask_backlog == 0:
                in_complete_to, _ = is_channel_in_complete_timeout(
                    channel_key, channel_id=channel_id, now_ts=now_val
                )
                if in_complete_to:
                    in_cooldown = True
                    is_empty_tier = 1
        except Exception:
            sched_unindexed_count = 0

    if sched_unindexed_count > 0:
        is_empty_tier = 0
        in_cooldown = False

    unlisted_pressure = min(1.0, cached_unlisted / 200.0)
    pipe_boost = 1.5 if pipe_met else 1.0
    if non_ask_backlog > 0 or sched_unindexed_count > 0:
        priority_score = round(
            ((non_ask_backlog * (1.0 - 0.5 * unlisted_pressure) * pipe_boost) / max(1, ask_count))
            + (25.0 * sched_unindexed_count),
            3,
        )
    else:
        priority_score = 0.0 if is_empty_tier else 0.5

    try:
        boost_cap = max(base_budget, int(os.getenv("YT_INDEX_BOOST_MAX_VIDEOS", "6")))
    except ValueError:
        boost_cap = max(base_budget, 6)
    if is_empty_tier:
        adaptive_budget = 1
    elif non_ask_backlog >= 50 and (pipe_met or unlisted_pressure < 0.8):
        adaptive_budget = boost_cap
    elif non_ask_backlog >= 20:
        adaptive_budget = min(boost_cap, base_budget + 1)
    else:
        adaptive_budget = base_budget

    return {
        "channel_id": channel_id,
        "channel_key": channel_key,
        "is_empty_tier": is_empty_tier,
        "in_cooldown": in_cooldown,
        "non_ask_backlog": non_ask_backlog,
        "ask_count": ask_count,
        "cached_unlisted": cached_unlisted,
        "pipe_met": pipe_met,
        "priority_score": priority_score,
        "adaptive_budget": adaptive_budget,
    }


def _prioritize_indexing_channels(
    browser_channels: List[Dict[str, Any]],
    index_root: Path,
    *,
    base_budget: int = 3,
    force_reindex: bool = False,
    schedule_cache: Optional[Dict[str, Any]] = None,
    audit_cache: Optional[Dict[str, Any]] = None,
    now_ts: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """Order browser channels by Ask Studio indexing need (e.g. FoundUps & UnDaoDu first;
    verified 0-video channels like Us Story Time / HornetHunter demoted & skipped on cooldown)."""
    try:
        pipe_target = max(0, int(os.getenv("YT_SHORTS_MIN_SCHEDULED", "20")))
    except ValueError:
        pipe_target = 20
    if schedule_cache is None and _SCHEDULE_CACHE_REL.is_file():
        try:
            schedule_cache = json.loads(_SCHEDULE_CACHE_REL.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            schedule_cache = {}
    if audit_cache is None:
        audit_cache = _load_index_audit_cache(index_root)

    scored = [
        _score_channel_indexing_need(
            ch,
            index_root,
            schedule_cache=schedule_cache,
            audit_cache=audit_cache,
            base_budget=base_budget,
            pipe_target=pipe_target,
            now_ts=now_ts,
        )
        for ch in (browser_channels or ())
        if isinstance(ch, dict) and ch.get("id")
    ]
    scored.sort(key=lambda row: (row["is_empty_tier"], -row["priority_score"], -row["non_ask_backlog"]))
    if force_reindex:
        for row in scored:
            row["in_cooldown"] = False
    return scored


async def run_video_indexing_cycle(
    driver=None,
    channels: Optional[List[str]] = None,
    max_videos_per_channel: int = 3,
    browser: str = "chrome",
    force_reindex: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Run one cycle of video indexing across all channels.

    Called by auto_moderator_dae after comment engagement completes.

    Args:
        driver: Selenium WebDriver (if None, will connect based on browser param)
        channels: List of channel IDs (defaults to env vars)
        max_videos_per_channel: Max videos to index per channel (9999 = all)
        browser: "chrome" (port 9222) or "edge" (port 9223)

    Returns:
        Summary of indexing cycle
    """
    if not os.getenv("YT_VIDEO_INDEXING_ENABLED", "true").lower() in ("1", "true", "yes"):
        logger.info("[VIDEO-INDEX] Video indexing disabled (YT_VIDEO_INDEXING_ENABLED)")
        return {"skipped": True}
    if _sai._stop_active():
        logger.warning("[VIDEO-INDEX] STOP file active (memory/STOP_VIDEO_INDEXER)")
        return {"skipped": True, "reason": "STOP file active"}

    index_root = Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or _sai.INDEX_ROOT)
    if force_reindex is None:
        force_reindex = _sai._consume_reindex_signal()
    else:
        force_reindex = bool(force_reindex)

    explicit_channels = channels is not None
    channel_plan_by_id: Dict[str, Dict[str, Any]] = {}
    audit_cache = _load_index_audit_cache(index_root) if not explicit_channels else {}

    # 2026-03-10: CRITICAL FIX - Filter channels by browser to prevent OOPS
    # Chrome (9222): Move2Japan, UnDaoDu (Set 1)
    # Edge (9223): FoundUps, antifaFM (Set 10)
    # Trying to index an Edge channel on Chrome causes OOPS (wrong account)
    if not channels:
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import (
                group_channels_by_browser,
            )
            grouped = group_channels_by_browser(role="indexing")
            browser_channels = grouped.get(browser.lower(), [])
            ranked_plan = _prioritize_indexing_channels(
                browser_channels,
                index_root,
                base_budget=max_videos_per_channel,
                force_reindex=force_reindex,
                audit_cache=audit_cache,
            )
            channel_plan_by_id = {row["channel_id"]: row for row in ranked_plan}
            channels = [row["channel_id"] for row in ranked_plan]
            logger.info(
                "[VIDEO-INDEX] Ranked %s channels by indexing need: %s",
                browser.upper(),
                [
                    f"{row['channel_key']}(score={row['priority_score']},backlog={row['non_ask_backlog']},budget={row['adaptive_budget']},cooldown={row['in_cooldown']})"
                    for row in ranked_plan
                ],
            )
        except ImportError:
            # Fallback to hardcoded if registry unavailable
            if browser.lower() == "chrome":
                channels = [
                    os.getenv("MOVE2JAPAN_CHANNEL_ID", "UC-LSSlOZwpGIRIYihaz8zCw"),
                    os.getenv("UNDAODU_CHANNEL_ID", "UCfHM9Fw9HD-NwiS0seD_oIA"),
                ]
            else:
                channels = [
                    os.getenv("FOUNDUPS_CHANNEL_ID", "UCSNTUXjAgpd4sgWYP0xoJgw"),
                    os.getenv("ANTIFAFM_CHANNEL_ID", "UCVSmg5aOhP4tnQ9KFUg97qA"),
                ]
        channels = [c for c in channels if c]

    logger.info("=" * 60)
    logger.info(f"[VIDEO-INDEX] Starting video indexing cycle ({browser.upper()})")
    logger.info(f"[VIDEO-INDEX] Channels: {len(channels)}")
    logger.info(f"[VIDEO-INDEX] Max videos per channel: {max_videos_per_channel}")
    logger.info("=" * 60)

    active_channels = [
        cid for cid in channels
        if explicit_channels or not (channel_plan_by_id.get(cid) or {}).get("in_cooldown")
    ]
    counts_before = _sai._count_indexed_by_channel(index_root)

    # Connect to browser only when at least one channel is active (outside empty-catalog cooldown)
    if driver is None and active_channels:
        try:
            from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
                connect_chrome_with_retry,
                connect_edge_with_retry,
            )

            if browser.lower() == "edge":
                logger.info("[VIDEO-INDEX] Connecting to Edge with retry...")
                driver = connect_edge_with_retry(max_retries=3, retry_delay=2.0)
                if driver is None:
                    logger.error("[VIDEO-INDEX] Edge connection failed after retries")
                    return {"error": "Edge connection failed", "total_indexed": 0}
                logger.info("[VIDEO-INDEX] Connected to Edge (with retry)")
            else:
                logger.info("[VIDEO-INDEX] Connecting to Chrome with retry...")
                driver = connect_chrome_with_retry(max_retries=3, retry_delay=2.0)
                if driver is None:
                    logger.error("[VIDEO-INDEX] Chrome connection failed after retries")
                    return {"error": "Chrome connection failed", "total_indexed": 0}
                logger.info("[VIDEO-INDEX] Connected to Chrome (with retry)")
        except Exception as e:
            logger.error(f"[VIDEO-INDEX] Failed to connect to {browser}: {e}")
            return {"error": str(e), "total_indexed": 0}

    indexer = _sai.StudioAskIndexer(
        driver=driver,
        max_videos_per_cycle=max_videos_per_channel
    )

    results = {}
    audit_dirty = False
    for channel_id in channels:
        passes = _resolve_index_passes(channel_id)
        plan_row = channel_plan_by_id.get(channel_id) or {}
        if not explicit_channels and plan_row.get("in_cooldown"):
            logger.info(
                "[VIDEO-INDEX] Skipping %s (%s) — 0 pending videos on prior audit (adaptive empty cooldown)",
                plan_row.get("channel_key", channel_id),
                channel_id,
            )
            cooldown_passes = [
                {
                    "channel_id": channel_id,
                    "content_type": ct,
                    "indexed": 0,
                    "skipped": 0,
                    "failed": 0,
                    "videos": [],
                    "description_sync": {},
                    "complete_for_visible_catalog": True,
                    "skipped_reason": "empty_catalog_cooldown",
                }
                for ct in passes
            ]
            results[channel_id] = _merge_pass_results(channel_id, cooldown_passes)
            continue

        indexer.max_videos_per_cycle = int(plan_row.get("adaptive_budget") or max_videos_per_channel)
        pass_results = []
        for content_type in passes:
            from modules.communication.livechat.src.studio_stall import studio_halted
            if studio_halted():
                return {"total_indexed": sum(r.get("indexed", 0) for r in results.values()), "error": "studio_paused"}
            # Per-pass try/except so one pass failing does not abort the other.
            try:
                pass_result = await indexer.index_channel_videos(
                    channel_id,
                    force_reindex=force_reindex,
                    content_type=content_type,
                )
            except Exception as e:
                logger.error(
                    f"[VIDEO-INDEX] {channel_id} pass={content_type} raised: {e}"
                )
                pass_result = {
                    "channel_id": channel_id,
                    "content_type": content_type,
                    "error": str(e),
                    "indexed": 0,
                }
            pass_results.append(pass_result)
            logger.info(
                f"[VIDEO-INDEX] {channel_id} [{content_type}]: "
                f"{pass_result.get('indexed', 0)} videos indexed"
            )

        result = _merge_pass_results(channel_id, pass_results)
        results[channel_id] = result
        if not explicit_channels and plan_row.get("channel_key"):
            had_err = bool(result.get("pass_errors") or result.get("failed") or result.get("error"))
            _record_index_audit_result(
                audit_cache,
                plan_row["channel_key"],
                channel_id,
                indexed_count=int(result.get("indexed", 0) or 0),
                had_error_or_defer=had_err,
            )
            audit_dirty = True
        logger.info(f"[VIDEO-INDEX] {channel_id}: {result.get('indexed', 0)} videos indexed (all passes)")

    if audit_dirty:
        _save_index_audit_cache(index_root, audit_cache)

    total_indexed = sum(r.get("indexed", 0) for r in results.values())
    total_skipped = sum(r.get("skipped", 0) for r in results.values())
    counts_after = _sai._count_indexed_by_channel(index_root)
    indexed_delta = {k: counts_after.get(k, 0) - counts_before.get(k, 0) for k in counts_after}
    logger.info(f"[VIDEO-INDEX] Cycle complete: {total_indexed} videos indexed")
    logger.info(f"[VIDEO-INDEX] Skip count: {total_skipped}")

    # Provider credentials are not permission for a second, paid analysis pass.
    # Preserve Studio Ask evidence; video-capable shared routing is a separate
    # qualification task. Keep the legacy result key empty for callers.

    return {
        "total_indexed": total_indexed,
        "total_skipped": total_skipped,
        "channels": results,
        "gemini_analysis": {},
        "index_counts_before": counts_before,
        "index_counts_after": counts_after,
        "index_counts_delta": indexed_delta,
        "force_reindex": force_reindex,
        "timestamp": _sai.datetime.now().isoformat(),
    }


async def run_indexing_daemon(
    channels: Optional[List[str]] = None,
    max_videos_per_channel: int = 3,
    browser: str = "chrome",
    interval_minutes: int = 60,
    max_cycles: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Run continuous indexing cycles with STOP/reindex signals.
    """
    cycles = 0
    last_result: Dict[str, Any] = {}
    logger.info("[VIDEO-INDEX] Daemon started")

    while True:
        if _sai._stop_active():
            logger.warning("[VIDEO-INDEX] Daemon stopped (STOP file active)")
            break

        last_result = await run_video_indexing_cycle(
            channels=channels,
            max_videos_per_channel=max_videos_per_channel,
            browser=browser,
        )
        cycles += 1

        if max_cycles and cycles >= max_cycles:
            logger.info("[VIDEO-INDEX] Daemon reached max cycles")
            break

        sleep_seconds = max(60, int(interval_minutes * 60))
        logger.info(f"[VIDEO-INDEX] Daemon sleeping for {sleep_seconds}s")
        for _ in range(0, sleep_seconds, 10):
            if _sai._stop_active():
                break
            await asyncio.sleep(10)
        if _sai._stop_active():
            logger.warning("[VIDEO-INDEX] Daemon stopped during sleep")
            break

    return {
        "cycles": cycles,
        "last_result": last_result,
        "timestamp": _sai.datetime.now().isoformat(),
    }
