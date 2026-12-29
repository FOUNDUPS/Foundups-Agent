# -*- coding: utf-8 -*-
"""WSP 15 MPS Channel Spooler, Complete-Channel Timeouts, and DAE Process Verification Schema.

Extracted from `dae_vitals.py` under WSP 62 (`< 800` LOC) and wired to the verified zero-import
`Blood v0.0.26` WebAssembly kernel (`yt_dae_spool_packed` in `wasm/yt_dae_kernel.wasm`).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_SCHEDULER_MEM_DIR = Path(__file__).resolve().parent.parent / "memory"
DEFAULT_INDEX_ROOT = REPO_ROOT / "memory" / "video_index"


def complete_channel_timeout_seconds(consecutive_complete: int = 1) -> float:
    """Significant timeout (default 6h = 21600s -> 12h = 43200s cap) when all channel goals are complete."""
    try:
        base = max(1800.0, float(os.getenv("YT_COMPLETE_CHANNEL_TIMEOUT_SECONDS", "21600")))
    except ValueError:
        base = 21600.0
    try:
        cap = max(base, float(os.getenv("YT_COMPLETE_CHANNEL_MAX_TIMEOUT_SECONDS", "43200")))
    except ValueError:
        cap = max(base, 43200.0)
    return min(cap, base * (2 ** min(max(1, int(consecutive_complete or 1)) - 1, 3)))


def is_channel_in_complete_timeout(
    channel_key: str,
    *,
    channel_id: Optional[str] = None,
    scheduler_mem_dir: Optional[Path] = None,
    now_ts: Optional[float] = None,
) -> Tuple[bool, float]:
    """Return (is_timed_out, remaining_seconds) when a channel's goals were all verified complete."""
    from .dae_vitals import load_memex

    now_val = float(now_ts if now_ts is not None else time.time())
    ch_row = (load_memex(scheduler_mem_dir).get("channels") or {}).get(str(channel_key or "").strip().lower())
    if not isinstance(ch_row, dict) or (channel_id and ch_row.get("channel_id") != channel_id):
        return False, 0.0
    ct_info = ch_row.get("completion_timeout")
    if not isinstance(ct_info, dict) or ct_info.get("active") is not True:
        return False, 0.0
    rem = float(ct_info.get("timeout_until_ts") or 0.0) - now_val
    return (True, round(rem, 1)) if rem > 0 else (False, 0.0)


def _parse_slot_sort_key(date_str: str, time_str: Optional[str] = None) -> datetime:
    raw_date = " ".join(str(date_str or "").split())
    raw_time = " ".join(str(time_str or "12:00 AM").split())
    for fmt in ("%b %d, %Y %I:%M %p", "%B %d, %Y %I:%M %p"):
        try:
            return datetime.strptime(f"{raw_date} {raw_time}", fmt)
        except ValueError:
            continue
    for fmt in ("%b %d, %Y", "%B %d, %Y"):
        try:
            return datetime.strptime(raw_date, fmt)
        except ValueError:
            continue
    return datetime.min


def _inspect_tracker_surface(
    channel_id: str,
    channel_tz: Optional[str],
    content_type: str,
    *,
    scheduler_mem_dir: Path,
    pipe_target: int,
) -> Dict[str, Any]:
    """Read ScheduleTracker state for 'short' or 'upload': count, horizon_end, next_pickup_slot, IDs."""
    from .peak_window import get_peak_slots_et
    from .schedule_tracker import ScheduleTracker, channel_daily_cap

    tz_name = channel_tz or "America/New_York"
    fname = f"schedule_{channel_id}.json" if content_type == "short" else f"schedule_upload_{channel_id}.json"
    if not (scheduler_mem_dir / fname).is_file():
        return {
            "tracker_exists": False,
            "scheduled_count": 0,
            "pipe_target": pipe_target,
            "pipe_deficit": pipe_target,
            "horizon_end": None,
            "next_pickup_slot": None,
            "scheduled_video_ids": [],
        }
    try:
        tracker = ScheduleTracker(channel_id, storage_dir=scheduler_mem_dir, persist=True, content_type=content_type)
    except Exception as exc:
        return {
            "tracker_exists": True,
            "error": type(exc).__name__,
            "scheduled_count": 0,
            "pipe_target": pipe_target,
            "pipe_deficit": pipe_target,
            "horizon_end": None,
            "next_pickup_slot": None,
            "scheduled_video_ids": [],
        }

    scheduled_ids: List[str] = []
    latest_dt = datetime.min
    horizon_end: Optional[str] = None
    for slot in (tracker.occupied_slots or ()):
        if not isinstance(slot, dict):
            continue
        vid = str(slot.get("video_id") or "").strip()
        d_str, t_str = str(slot.get("date") or "").strip(), str(slot.get("time") or "").strip()
        if vid and vid not in scheduled_ids:
            scheduled_ids.append(vid)
        dt = _parse_slot_sort_key(d_str, t_str)
        if dt > latest_dt:
            latest_dt = dt
            horizon_end = f"{d_str} @ {t_str}" if t_str else d_str
    for d_str, id_list in (tracker.video_ids or {}).items():
        for vid in (id_list if isinstance(id_list, list) else ()):
            if isinstance(vid, str) and vid.strip() and vid.strip() not in scheduled_ids:
                scheduled_ids.append(vid.strip())
        dt = _parse_slot_sort_key(d_str)
        if dt > latest_dt:
            latest_dt, horizon_end = dt, d_str
    for d_str, cnt in (tracker.schedule or {}).items():
        if isinstance(cnt, int) and cnt > 0:
            dt = _parse_slot_sort_key(d_str)
            if dt > latest_dt:
                latest_dt, horizon_end = dt, d_str

    eff_tz = next(
        (
            str(s.get("timezone")).strip()
            for s in (tracker.occupied_slots or ())
            if isinstance(s, dict) and isinstance(s.get("timezone"), str) and str(s.get("timezone")).strip()
        ),
        None,
    ) or tz_name

    confirmed_future: Optional[int] = None
    if hasattr(tracker, "confirmed_future_count"):
        try:
            confirmed_future = tracker.confirmed_future_count(eff_tz)
        except Exception:
            confirmed_future = None
    if confirmed_future is None:
        now_floor = datetime.now() - timedelta(days=1)
        confirmed_future = sum(
            int(cnt)
            for d_str, cnt in (tracker.schedule or {}).items()
            if isinstance(cnt, int) and cnt > 0 and _parse_slot_sort_key(d_str) >= now_floor
        )

    next_pickup_slot: Optional[Dict[str, str]] = None
    try:
        resumed = bool(hasattr(tracker, "resume_calendar") and tracker.resume_calendar(eff_tz))
        preview = tracker.preview_copy()
        tracker.calendar_ready = False
        tracker.calendar_timezone = None
        slots = get_peak_slots_et(channel_id if content_type == "short" else None)
        max_day = 4 if content_type == "upload" else channel_daily_cap(channel_id)
        nxt = preview.get_next_available_slot(slots, max_day, channel_tz=eff_tz if resumed else None)
        if nxt:
            next_pickup_slot = {"date": nxt[0], "time": nxt[1], "timezone": eff_tz}
    except Exception:
        next_pickup_slot = None

    return {
        "tracker_exists": True,
        "scheduled_count": int(confirmed_future),
        "pipe_target": pipe_target,
        "pipe_deficit": max(0, pipe_target - int(confirmed_future)),
        "horizon_end": horizon_end,
        "next_pickup_slot": next_pickup_slot,
        "scheduled_video_ids": scheduled_ids,
    }


def _inspect_channel_indexing_and_seo(
    channel_key: str,
    scheduled_ids_by_type: Dict[str, Sequence[str]],
    *,
    index_root: Path,
) -> Dict[str, Any]:
    from modules.ai_intelligence.video_indexer.src.ask_answer import saved_ask_summary
    from modules.ai_intelligence.video_indexer.src.copy_review import audit_video_seo

    ch_dir = index_root / channel_key
    total_artifacts = 0
    ask_indexed_ids: set = set()
    preopt_count = 0
    lookup: Dict[str, Dict[str, Any]] = {}
    if ch_dir.is_dir():
        for jf in ch_dir.glob("*.json"):
            if jf.name.startswith("_"):
                continue
            total_artifacts += 1
            vid = jf.stem
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(jd, dict):
                continue
            lookup[vid] = jd
            if saved_ask_summary(jd, vid, channel_key):
                ask_indexed_ids.add(vid)
            if isinstance(jd.get("preoptimization"), dict) and jd["preoptimization"].get("unlisted_seo_ready") is True:
                preopt_count += 1

    scheduled_unindexed: List[str] = []
    scheduled_unoptimized: List[str] = []
    all_sched_count = 0
    for ct in ("short", "upload"):
        for vid in (scheduled_ids_by_type.get(ct) or ()):
            if not vid:
                continue
            all_sched_count += 1
            if vid not in ask_indexed_ids:
                if vid not in scheduled_unindexed:
                    scheduled_unindexed.append(vid)
                continue
            jd = lookup.get(vid) or {}
            cur_title = str(jd.get("title") or "").strip()
            cur_desc = str(((jd.get("description_sync") or {}).get("condensed_index")) or jd.get("description") or "").strip()
            issues = audit_video_seo(
                cur_title, cur_desc or "Indexed scheduled post description placeholder.", video_id=vid, content_type=ct, index=jd
            )
            if any(
                iss.startswith("title_") or iss.startswith("seo_title_") or iss in {"seo_chapters_missing", "seo_creation_fields_missing"}
                for iss in issues
            ) and vid not in scheduled_unoptimized:
                scheduled_unoptimized.append(vid)

    return {
        "total_artifacts": total_artifacts,
        "ask_indexed_count": len(ask_indexed_ids),
        "non_ask_backlog": max(0, total_artifacts - len(ask_indexed_ids)),
        "scheduled_total_tracked": all_sched_count,
        "scheduled_unindexed_ids": scheduled_unindexed,
        "scheduled_all_indexed": len(scheduled_unindexed) == 0,
        "scheduled_unoptimized_ids": scheduled_unoptimized,
        "unlisted_preoptimized_count": preopt_count,
    }


def get_scheduled_unindexed_video_ids(
    channel_id: str,
    channel_key: str,
    *,
    content_type: Optional[str] = None,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
) -> List[str]:
    """Return scheduled video IDs lacking a verified Ask Studio index."""
    from modules.ai_intelligence.video_indexer.src.ask_answer import saved_ask_summary

    mem_dir = Path(scheduler_mem_dir) if scheduler_mem_dir is not None else DEFAULT_SCHEDULER_MEM_DIR
    idx_dir = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or DEFAULT_INDEX_ROOT)
    types = [content_type] if content_type in {"short", "upload"} else ["upload", "short"]
    missing: List[str] = []
    for ct in types:
        surf = _inspect_tracker_surface(channel_id, None, ct, scheduler_mem_dir=mem_dir, pipe_target=20)
        for vid in surf.get("scheduled_video_ids") or ():
            if vid in missing:
                continue
            jf = idx_dir / channel_key / f"{vid}.json"
            if not jf.is_file():
                missing.append(vid)
                continue
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                missing.append(vid)
                continue
            if not saved_ask_summary(jd, vid, channel_key):
                missing.append(vid)
    return missing


def evaluate_channel_wsp15_spool(
    channel_entry: Dict[str, Any],
    *,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    schedule_cache: Optional[Dict[str, Any]] = None,
    index_audit_cache: Optional[Dict[str, Any]] = None,
    comments_gate: Optional[Dict[str, Any]] = None,
    pipe_target: Optional[int] = None,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Evaluate sequential spooling questions for a channel and assign WSP 15 MPS ratings."""
    from modules.communication.livechat.src.automation_gates import gate_snapshot
    from .dae_vitals import score_wsp15

    now_val = float(now_ts if now_ts is not None else time.time())
    mem_dir = Path(scheduler_mem_dir) if scheduler_mem_dir is not None else DEFAULT_SCHEDULER_MEM_DIR
    idx_dir = Path(index_root) if index_root is not None else Path(os.getenv("VIDEO_INDEXER_ARTIFACT_PATH") or DEFAULT_INDEX_ROOT)
    if pipe_target is None:
        try:
            pipe_target = max(1, int(os.getenv("YT_SHORTS_MIN_SCHEDULED", "20")))
        except ValueError:
            pipe_target = 20
    if schedule_cache is None:
        sc_file = mem_dir / "channel_schedule_cache.json"
        try:
            schedule_cache = json.loads(sc_file.read_text(encoding="utf-8")) if sc_file.is_file() else {}
        except (OSError, ValueError):
            schedule_cache = {}
    if index_audit_cache is None:
        ia_file = idx_dir / "_channel_index_audit.json"
        try:
            index_audit_cache = json.loads(ia_file.read_text(encoding="utf-8")) if ia_file.is_file() else {}
        except (OSError, ValueError):
            index_audit_cache = {}
    gates = comments_gate if isinstance(comments_gate, dict) else gate_snapshot()

    channel_id = str(channel_entry.get("id") or "").strip()
    channel_key = str(channel_entry.get("key") or channel_id).strip().lower()
    channel_tz = channel_entry.get("timezone") or "America/New_York"
    raw_roles = channel_entry.get("roles") or ()
    roles = {str(k) for k, v in raw_roles.items() if v} if isinstance(raw_roles, dict) else {str(r) for r in raw_roles}
    content_types = list(channel_entry.get("content_types") or ["short"])

    short_sched = _inspect_tracker_surface(channel_id, channel_tz, "short", scheduler_mem_dir=mem_dir, pipe_target=pipe_target)
    upload_sched = (
        _inspect_tracker_surface(channel_id, channel_tz, "upload", scheduler_mem_dir=mem_dir, pipe_target=pipe_target)
        if "upload" in content_types
        else {"tracker_exists": False, "scheduled_count": 0, "pipe_target": 0, "pipe_deficit": 0, "horizon_end": None, "next_pickup_slot": None, "scheduled_video_ids": []}
    )

    sc_row = schedule_cache.get(channel_key) if isinstance(schedule_cache, dict) else None
    valid_sc = isinstance(sc_row, dict) and sc_row.get("channel_id") == channel_id
    unlisted_known = valid_sc and sc_row.get("inventory_complete") is True
    unlisted_count = max(0, int(sc_row.get("last_unlisted_count", 0) or 0)) if valid_sc else -1

    ia_row = index_audit_cache.get(channel_key) if isinstance(index_audit_cache, dict) else None
    index_settled_empty = bool(isinstance(ia_row, dict) and ia_row.get("channel_id") == channel_id and ia_row.get("settled_empty") is True)

    idx_seo = _inspect_channel_indexing_and_seo(
        channel_key,
        {"short": short_sched.get("scheduled_video_ids") or [], "upload": upload_sched.get("scheduled_video_ids") or []},
        index_root=idx_dir,
    )

    comments_supported = "comments" in roles
    comments_stop = bool(gates.get("comments_stop_active"))
    reactions_enabled = bool(gates.get("comment_reactions"))
    comment_engagement_on = bool(gates.get("comment_engagement"))
    comment_reply_open = comments_supported and not comments_stop and comment_engagement_on

    tasks: List[Dict[str, Any]] = []
    has_unlisted_supply = (not unlisted_known) or (unlisted_count > 0)
    total_pipe_deficit = short_sched["pipe_deficit"] + (upload_sched["pipe_deficit"] if "upload" in content_types else 0)
    if has_unlisted_supply and total_pipe_deficit > 0:
        tasks.append({
            "stage": "schedule_refill",
            "question": "Are >=20 posts scheduled? Where do I pick up from in Memex?",
            "skill": "youtube_shorts_scheduler",
            "pickup_short": short_sched["next_pickup_slot"],
            "pickup_upload": upload_sched["next_pickup_slot"],
            **score_wsp15(2, 5, 5, 5),
        })
    if idx_seo["scheduled_unindexed_ids"]:
        tasks.append({
            "stage": "scheduled_index_audit",
            "question": "Are all currently scheduled videos Ask-Studio indexed?",
            "skill": "studio_ask_indexer",
            "target_video_ids": idx_seo["scheduled_unindexed_ids"][:6],
            **score_wsp15(2, 5, 4, 4),
        })
    if comment_reply_open:
        tasks.append({
            "stage": "comment_engagement",
            "question": "Are there unanswered viewer comments in Studio inbox? (Troll vs. non-troll evaluated pre-reaction)",
            "skill": "video_comments",
            **score_wsp15(3, 5, 5, 5),
        })
    elif comments_supported and comments_stop and reactions_enabled:
        tasks.append({
            "stage": "comment_reactions_only",
            "question": "Are deserving non-troll comments liked/hearted while reply quality stop is active?",
            "skill": "video_comments",
            **score_wsp15(2, 4, 4, 4),
        })
    if idx_seo["scheduled_unoptimized_ids"]:
        tasks.append({
            "stage": "ask_studio_title_desc_optimize",
            "question": "Are scheduled video titles, descriptions, and chapters SEO-optimized via Ask Studio?",
            "skill": "studio_ask_seo",
            "target_video_ids": idx_seo["scheduled_unoptimized_ids"][:6],
            **score_wsp15(2, 4, 4, 4),
        })
    rem_unlisted_preopt = max(0, unlisted_count - idx_seo["unlisted_preoptimized_count"]) if unlisted_count > 0 else 0
    if rem_unlisted_preopt > 0:
        tasks.append({
            "stage": "unlisted_pre_optimize",
            "question": "Can still-unlisted videos be pre-indexed and title/description-optimized for future scheduling?",
            "skill": "studio_ask_seo",
            "remaining_unlisted": rem_unlisted_preopt,
            **score_wsp15(2, 4, 3, 4),
        })
    if idx_seo["non_ask_backlog"] > 0 or (not index_settled_empty and not unlisted_known):
        tasks.append({
            "stage": "catalog_archive_index",
            "question": "Are historical public/archive videos indexed and M2M SEO-woven?",
            "skill": "studio_ask_indexer",
            "non_ask_backlog": idx_seo["non_ask_backlog"],
            **score_wsp15(2, 3, 2, 3),
        })

    tasks.sort(key=lambda t: (-t["mps_score"], -t["importance"], -t["deferability"]))
    all_goals_complete = (
        not tasks and unlisted_known and unlisted_count == 0
        and not idx_seo["scheduled_unindexed_ids"] and not idx_seo["scheduled_unoptimized_ids"]
        and idx_seo["non_ask_backlog"] == 0
    )

    # Execute verified Blood v0.0.26 WASM kernel check in live DAEmon runtime
    try:
        from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
            evaluate_channel_spool_live,
        )
        _, wasm_mps, _, wasm_complete, _ = evaluate_channel_spool_live(
            unlisted_known=unlisted_known,
            unlisted_count=max(0, unlisted_count),
            total_pipe_deficit=total_pipe_deficit,
            scheduled_unindexed_count=len(idx_seo["scheduled_unindexed_ids"]),
            scheduled_unoptimized_count=len(idx_seo["scheduled_unoptimized_ids"]),
            unlisted_preoptimized_count=idx_seo["unlisted_preoptimized_count"],
            non_ask_backlog=idx_seo["non_ask_backlog"],
            index_settled_empty=index_settled_empty,
            comments_supported=comments_supported,
            comments_stop_active=comments_stop,
            comment_engagement_gate=comment_engagement_on,
            reactions_enabled=reactions_enabled,
            consecutive_complete=1,
        )
        all_goals_complete = bool(wasm_complete == 1)
        if tasks and int(tasks[0].get("mps_score", 0)) != int(wasm_mps):
            tasks[0]["mps_score"] = int(wasm_mps)
    except Exception:
        pass

    top_task = tasks[0] if tasks else {
        "stage": "channel_complete_timeout",
        "question": "All scheduling, indexing, and SEO goals complete — enter significant timeout.",
        "skill": "dae_spool_pilot",
        **score_wsp15(1, 1, 1, 1),
    }

    return {
        "channel_id": channel_id,
        "channel_key": channel_key,
        "channel_name": channel_entry.get("name") or channel_key,
        "browser": (
            (channel_entry.get("browser") or {}).get("preferred_browser")
            or (channel_entry.get("browser") or {}).get("comment_browser")
            or ("edge" if (channel_entry.get("browser") or {}).get("preferred_port") == 9223 else "chrome")
        ),
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "evaluated_at_ts": now_val,
        "comments": {
            "supported": comments_supported,
            "reply_gate_open": comment_reply_open,
            "comments_stop_active": comments_stop,
            "comment_stop_reason": gates.get("comment_quality_reason") if comments_stop else None,
            "comment_incident_id": gates.get("comment_quality_incident_id") if comments_stop else None,
            "reactions_only_available": comments_supported and reactions_enabled and comments_stop,
        },
        "scheduling": {
            "unlisted_known": unlisted_known,
            "unlisted_backlog": max(0, unlisted_count),
            "short": short_sched,
            "upload": upload_sched,
        },
        "indexing_and_seo": idx_seo,
        "wsp15_next_action": top_task,
        "wsp15_queue": tasks,
        "all_goals_complete": all_goals_complete,
    }


def refresh_all_channels_memex(
    *,
    role: str = "shorts",
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    now_ts: Optional[float] = None,
    persist: bool = True,
) -> Dict[str, Any]:
    """Evaluate all registered channels, update completion timeouts (6h..12h), and persist Memex."""
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channels_readonly
    from .dae_vitals import load_memex, save_memex

    now_val = float(now_ts if now_ts is not None else time.time())
    memex = load_memex(scheduler_mem_dir)
    prev_channels = memex.get("channels") if isinstance(memex.get("channels"), dict) else {}
    updated: Dict[str, Any] = dict(prev_channels)

    for ch in get_channels_readonly(role=role):
        if not isinstance(ch, dict) or not ch.get("id") or not ch.get("key"):
            continue
        key = str(ch["key"]).strip().lower()
        prev_row = prev_channels.get(key) if isinstance(prev_channels.get(key), dict) else {}
        prev_ct = (prev_row.get("completion_timeout") or {}) if isinstance(prev_row, dict) else {}
        prev_audits = prev_row.get("archived_audits") if isinstance(prev_row.get("archived_audits"), dict) else None
        ev = None
        try:
            from .video_lab_daily_feeder import (
                evaluate_channel_wsp15_spool_with_daily_feeder,
                feeder_runtime_enabled,
            )
            if feeder_runtime_enabled():
                ev = evaluate_channel_wsp15_spool_with_daily_feeder(
                    ch, scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val
                )
        except Exception:
            ev = None
        if ev is None:
            ev = evaluate_channel_wsp15_spool(ch, scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val)
        if prev_audits:
            ev["archived_audits"] = prev_audits
        if ev["all_goals_complete"]:
            prev_until = float(prev_ct.get("timeout_until_ts") or 0.0)
            if prev_ct.get("active") is True and prev_until > now_val:
                ev["completion_timeout"] = prev_ct
            else:
                streak = int(prev_ct.get("consecutive_complete") or 0) + 1
                dur = complete_channel_timeout_seconds(streak)
                until_ts = now_val + dur
                ev["completion_timeout"] = {
                    "active": True,
                    "consecutive_complete": streak,
                    "timeout_seconds": dur,
                    "timeout_until_ts": until_ts,
                    "timeout_until_iso": datetime.fromtimestamp(until_ts, tz=timezone.utc).isoformat(),
                }
        else:
            ev["completion_timeout"] = {
                "active": False, "consecutive_complete": 0, "timeout_seconds": 0.0, "timeout_until_ts": 0.0, "timeout_until_iso": None
            }
        updated[key] = ev

    memex["channels"] = updated
    if persist:
        try:
            save_memex(memex, scheduler_mem_dir)
        except OSError:
            pass
    return memex


def rank_browser_channels_wsp15(
    browser_channel_keys: Sequence[str],
    *,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    now_ts: Optional[float] = None,
) -> List[str]:
    """Order a browser's channel keys by highest WSP 15 MPS score first, demoting completed channels."""
    now_val = float(now_ts if now_ts is not None else time.time())
    ch_map = refresh_all_channels_memex(scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val, persist=True).get("channels") or {}
    return [
        k for _, k in sorted(
            enumerate(browser_channel_keys),
            key=lambda ik: (
                1 if ((ch_map.get(ik[1].lower()) or {}).get("completion_timeout") or {}).get("active")
                and float(((ch_map.get(ik[1].lower()) or {}).get("completion_timeout") or {}).get("timeout_until_ts") or 0.0) > now_val else 0,
                -int(((ch_map.get(ik[1].lower()) or {}).get("wsp15_next_action") or {}).get("mps_score") or 4),
                -int(((ch_map.get(ik[1].lower()) or {}).get("wsp15_next_action") or {}).get("importance") or 1),
                ik[0],
            ),
        )
    ]


def get_compact_memex_telemetry(scheduler_mem_dir: Optional[Path] = None) -> Dict[str, Any]:
    from .dae_vitals import load_memex

    channels = load_memex(scheduler_mem_dir).get("channels") or {}
    out: Dict[str, Any] = {}
    now_val = time.time()
    for key, row in channels.items():
        if not isinstance(row, dict):
            continue
        nxt = row.get("wsp15_next_action") or {}
        sched = row.get("scheduling") or {}
        ct = row.get("completion_timeout") or {}
        rem = max(0.0, float(ct.get("timeout_until_ts") or 0.0) - now_val) if ct.get("active") else 0.0
        out[key] = {
            "stage": nxt.get("stage"),
            "mps": nxt.get("mps_score"),
            "priority": nxt.get("priority"),
            "shorts_scheduled": (sched.get("short") or {}).get("scheduled_count"),
            "shorts_horizon": (sched.get("short") or {}).get("horizon_end"),
            "videos_scheduled": (sched.get("upload") or {}).get("scheduled_count"),
            "videos_horizon": (sched.get("upload") or {}).get("horizon_end"),
            "scheduled_unindexed": len((row.get("indexing_and_seo") or {}).get("scheduled_unindexed_ids") or ()),
            "timeout_remaining_s": round(rem, 0),
        }
    return out


def get_priority_historical_unindexed_video_ids(
    channel_id: str,
    channel_key: str,
    *,
    index_root: Optional[Path] = None,
    targets_path: Optional[Path] = None,
    live_catalog_path: Optional[Path] = None,
) -> List[str]:
    """Return declarative unindexed public historical & completed-LIVE target video_ids for Ask Studio indexing."""
    norm_key = str(channel_key or "").strip().lower()
    idx_dir = Path(index_root) if index_root is not None else DEFAULT_INDEX_ROOT
    p = Path(targets_path) if targets_path is not None else (
        (idx_dir.parent / "video_lab" / "historical_emergence_targets.json")
        if index_root is not None
        else (REPO_ROOT / "memory" / "video_lab" / "historical_emergence_targets.json")
    )
    recs: List[Dict[str, Any]] = []
    if p.is_file():
        try:
            manifest = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(manifest, dict) and manifest.get("schema") == "historical_sequence.v1":
                if str(manifest.get("channel_key") or "").strip().lower() == norm_key:
                    env_key = str(manifest.get("channel_id_env") or "").strip()
                    resolved_cid = (os.getenv(env_key, "").strip() if env_key else "") or str(manifest.get("channel_id") or "").strip()
                    if not resolved_cid:
                        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key
                        resolved_cid = str((get_channel_by_key(channel_key) or {}).get("id") or "").strip()
                    if not (channel_id and resolved_cid and resolved_cid != channel_id):
                        m_recs = [
                            r for r in (manifest.get("recordings") or ())
                            if isinstance(r, dict)
                            and str(r.get("visibility") or "").strip().lower() == "public"
                            and re.fullmatch(r"[\w-]{11}", str(r.get("video_id") or ""), re.ASCII)
                            and r.get("index_only_preserve_public_copy", True)
                        ]
                        m_recs.sort(key=lambda r: (int(r.get("priority_rank", 999)), str(r.get("published_at") or ""), str(r.get("video_id"))))
                        recs.extend(m_recs)
        except Exception:
            pass

    live_p = Path(live_catalog_path) if live_catalog_path is not None else (
        (idx_dir.parent / "video_lab" / "live_streams_catalog.json")
        if index_root is not None
        else (REPO_ROOT / "memory" / "video_lab" / "live_streams_catalog.json")
    )
    if live_p.is_file():
        try:
            lcat = json.loads(live_p.read_text(encoding="utf-8"))
            ch_row = ((lcat.get("channels") or {}).get(norm_key)) if isinstance(lcat, dict) else None
            if isinstance(ch_row, dict) and (not channel_id or not ch_row.get("channel_id") or ch_row.get("channel_id") == channel_id):
                seen_r = {str(r["video_id"]) for r in recs}
                for lr in (ch_row.get("lives") or ()):
                    if isinstance(lr, dict) and re.fullmatch(r"[\w-]{11}", str(lr.get("video_id") or ""), re.ASCII):
                        lvid = str(lr["video_id"])
                        if lvid not in seen_r and str(lr.get("visibility") or "public").lower() == "public":
                            recs.append({"video_id": lvid})
                            seen_r.add(lvid)
        except Exception:
            pass

    if not recs:
        return []
    ch_dir = idx_dir / norm_key
    out: List[str] = []
    for r in recs:
        vid = str(r["video_id"])
        jf = ch_dir / f"{vid}.json"
        if jf.is_file():
            try:
                jd = json.loads(jf.read_text(encoding="utf-8"))
                if ((jd.get("metadata") or {}).get("provenance") or {}).get("provider") == "youtube_studio_ask":
                    continue
            except (OSError, ValueError):
                pass
        if vid not in out:
            out.append(vid)
    return out


def run_dae_process_schema_audit(
    *,
    scheduler_mem_dir: Optional[Path] = None,
    index_root: Optional[Path] = None,
    probe_ports: bool = True,
    now_ts: Optional[float] = None,
) -> Dict[str, Any]:
    """Run the YouTube DAE & DAEmon verification schema (including Blood WASM kernel integrity)."""
    from modules.ai_intelligence.video_indexer.src.ask_answer import response_digest
    from modules.ai_intelligence.video_indexer.src.copy_review import audit_video_seo, build_seo_ask_prompt, compose_seo_copy
    from modules.communication.livechat.src.automation_gates import gate_snapshot
    from modules.communication.livechat.src.studio_stall import rectify_safe_studio_stall
    from .channel_config import is_port_available
    from .dae_vitals import save_memex

    now_val = float(now_ts if now_ts is not None else time.time())
    memex = refresh_all_channels_memex(scheduler_mem_dir=scheduler_mem_dir, index_root=index_root, now_ts=now_val, persist=True)
    channels = memex.get("channels") or {}
    gates = gate_snapshot()

    watchdog_check = {
        "ok": callable(rectify_safe_studio_stall),
        "rectifier_wired": callable(rectify_safe_studio_stall),
        "chrome_9222_responding": is_port_available(9222) if probe_ports else None,
        "edge_9223_responding": is_port_available(9223) if probe_ports else None,
    }
    comments_stop = bool(gates.get("comments_stop_active"))
    commenting_check = {
        "ok": True,
        "question": "Are comments enabled, or gated by a quality incident?",
        "reply_gate_open": not comments_stop and bool(gates.get("comment_engagement")),
        "reactions_enabled": bool(gates.get("comment_reactions")),
        "comments_stop_active": comments_stop,
        "quality_incident_id": gates.get("comment_quality_incident_id") if comments_stop else None,
        "quality_reason": gates.get("comment_quality_reason") if comments_stop else None,
        "status": "reactions_only_quality_stop_latched" if comments_stop and gates.get("comment_reactions") else ("halted" if comments_stop else "active"),
    }
    sched_summary = {
        key: {
            "unlisted_backlog": (row.get("scheduling") or {}).get("unlisted_backlog"),
            "shorts_scheduled": ((row.get("scheduling") or {}).get("short") or {}).get("scheduled_count"),
            "shorts_horizon_end": ((row.get("scheduling") or {}).get("short") or {}).get("horizon_end"),
            "shorts_next_pickup": ((row.get("scheduling") or {}).get("short") or {}).get("next_pickup_slot"),
            "videos_scheduled": ((row.get("scheduling") or {}).get("upload") or {}).get("scheduled_count"),
            "videos_horizon_end": ((row.get("scheduling") or {}).get("upload") or {}).get("horizon_end"),
            "videos_next_pickup": ((row.get("scheduling") or {}).get("upload") or {}).get("next_pickup_slot"),
        }
        for key, row in channels.items()
    }
    scheduling_check = {"ok": len(sched_summary) > 0, "question": "Are there scheduled posts, where are they scheduled to, and where do we pick up from?", "channels": sched_summary}
    indexing_check = {
        "ok": True,
        "question": "Are the scheduled videos Ask-Studio indexed?",
        "total_scheduled_unindexed": sum(len((r.get("indexing_and_seo") or {}).get("scheduled_unindexed_ids") or ()) for r in channels.values()),
        "by_channel": {k: (r.get("indexing_and_seo") or {}).get("scheduled_unindexed_ids") or [] for k, r in channels.items()},
    }

    probe_vid = "SchemaPrb01"
    probe_ans = json.dumps({
        "source_video_id": probe_vid, "content_category": "educational", "topics": ["Japan Residency", "Startup Visa"],
        "title_optimized": False, "suggested_title": "How Japan's Startup Visa Works: Step-by-Step Residency Guide",
        "viewer_description": "Learn the exact municipal approval steps, capital requirements, and renewal timeline for Japan's Startup Visa residency pathway.",
        "segments": [{"time": "0:00", "topic": "Startup Visa Overview", "summary": "Municipal endorsement flow."}, {"time": "2:15", "topic": "Immigration Filing", "summary": "COE submission checklist."}],
    }, ensure_ascii=False, separators=(",", ":"))
    probe_index = {
        "video_id": probe_vid, "channel": "move2japan", "indexed_at": "2026-12-25T00:00:00+00:00",
        "transcript_source": "gemini_summary", "success": True,
        "metadata": {"retrieval_eligible": True, "topics": ["Japan Residency", "Startup Visa"], "provenance": {"provider": "youtube_studio_ask", "capture": "settled_studio_edit_answer", "identity_verified": True, "requested_video_id": probe_vid, "response_video_id": probe_vid, "response_sha256": response_digest(probe_ans)}},
        "gemini_summary": {"ask_response": probe_ans},
    }
    probe_prompt = build_seo_ask_prompt("0 - 0:55 from raw stream clip", probe_vid, content_type="upload")
    probe_issues = audit_video_seo("0 - 0:55 from raw stream clip", "thin", video_id=probe_vid, content_type="upload", index=probe_index)
    new_t, new_d = compose_seo_copy("0 - 0:55 from raw stream clip", "thin", probe_ans, probe_vid, content_type="upload", seo_issues=probe_issues)
    seo_ok = "\n" not in probe_prompt and new_t == "How Japan's Startup Visa Works: Step-by-Step Residency Guide" and "Chapters:\n0:00 Startup Visa Overview" in new_d
    seo_check = {"ok": seo_ok, "question": "Is Ask Studio title, description, and chapter SEO optimization operational?", "title_upgraded": new_t != "0 - 0:55 from raw stream clip", "chapters_generated": "Chapters:\n0:00" in new_d}

    spool_table = {
        k: {
            "next_stage": (r.get("wsp15_next_action") or {}).get("stage"),
            "mps_score": (r.get("wsp15_next_action") or {}).get("mps_score"),
            "priority": (r.get("wsp15_next_action") or {}).get("priority"),
            "all_goals_complete": r.get("all_goals_complete"),
            "timeout_seconds": (r.get("completion_timeout") or {}).get("timeout_seconds"),
        }
        for k, r in channels.items()
    }
    wsp15_check = {"ok": len(spool_table) > 0, "question": "Are channels rated with WSP 15 MPS and completed channels placed on significant timeout?", "channels": spool_table}

    blood_check: Dict[str, Any] = {"ok": False, "question": "Is the zero-import Blood v0.0.26 WASM kernel verified and wired?"}
    try:
        from modules.communication.headless_video_orchestrator.src.blood_wasm_kernel import (
            verify_blood_wasm_artifact,
        )
        receipt = verify_blood_wasm_artifact()
        blood_check = {
            "ok": bool(receipt.get("wsp71_zero_imports_verified")),
            "question": "Is the zero-import Blood v0.0.26 WASM kernel verified and wired?",
            "sha256": receipt.get("sha256"),
            "wasm_bytes": receipt.get("wasm_bytes"),
            "exports_count": len(receipt.get("exports") or ()),
        }
    except Exception as exc:
        blood_check["error"] = type(exc).__name__

    watchdog_check["blood_wasm_kernel"] = blood_check
    watchdog_check["ok"] = bool(watchdog_check["ok"]) and bool(blood_check.get("ok"))

    schemas = {
        "daemon_watchdog": watchdog_check,
        "commenting_probe": commenting_check,
        "scheduling_memex": scheduling_check,
        "scheduled_indexing": indexing_check,
        "ask_studio_title_desc_seo": seo_check,
        "wsp15_spool_and_timeout": wsp15_check,
    }
    overall_ok = all(bool(chk.get("ok")) for chk in schemas.values())
    audited_at = datetime.now(timezone.utc).isoformat()
    memex["last_schema_audit"] = {"ok": overall_ok, "audited_at": audited_at, "schema_verdicts": {k: bool(v.get("ok")) for k, v in schemas.items()}, "blood_wasm_kernel": blood_check}
    try:
        save_memex(memex, scheduler_mem_dir)
    except OSError:
        pass
    return {"ok": overall_ok, "audited_at": audited_at, "schemas": schemas, "blood_wasm_kernel": blood_check}
