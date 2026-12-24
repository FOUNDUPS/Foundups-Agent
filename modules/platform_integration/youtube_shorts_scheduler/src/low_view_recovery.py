"""Channel-relative view distribution RSI cohort analysis, top-performer hashtag mining,
and bounded Scheduled/Public low-view enhancement & rescheduling across Shorts and Videos.

Zero hardcoded <100 view ceiling: lower and upper cohorts scale dynamically with each
channel's own observed total_views, mean_views, and median_views.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
from statistics import median
from typing import Any, Dict, Iterable, Optional, Sequence, Tuple
from urllib.parse import urlsplit

import pytz

from modules.communication.livechat.src.operator_command_queue import get_unresolved_scheduling_claims
from modules.infrastructure.foundups_selenium.src.youtube_verification import VerificationHandoff
from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key
from ..skillz.shorts_live_schedule_signal.executor import DEFAULT_LOW_VIEW_THRESHOLD, parse_view_count
from .channel_config import verify_schedule_target_access
from .content_generator import validated_video_evidence
from .index_weave import (
    RSI_COHORT_FILENAME,
    build_topic_hashtags,
    extract_winning_channel_hashtags,
    get_index_base_dir,
    load_index_json,
)
from .peak_window import PEAK_SLOTS_TZ
from .schedule_inventory import _DATE, _date_value, collect_public_inventory, qualified_inventory
from .video_policy import DETAIL_SNAPSHOT_SCRIPT, VideoPolicyBlocked, detail_identity, require_public_gate, scheduling_policy


def apply_enabled() -> bool:
    """True only when 012 explicitly authorizes scheduled low-view slot moves."""
    return os.getenv("YT_RESCHEDULE_APPLY", "0").strip() == "1"


def numeric_views(text: Any) -> Optional[int]:
    """Read the numeric count from one complete Studio views cell."""
    if not isinstance(text, str) or not re.fullmatch(
            r"(?:\d+|\d{1,3}(?:[,.]\d{3})+|\d+(?:\.\d+)?[KMB])(?:\s+views?)?", text.strip(), re.I):
        return None
    return parse_view_count(text)


def compute_relative_view_cohort(rows: Optional[Iterable[Dict[str, Any]]]) -> Dict[str, Any]:
    """Derive dynamic lower/upper view cutoffs from the channel's own observed view distribution.

    Never locks to a hardcoded 100-view ceiling: if a channel's low videos sit at 1,000 views
    and top performers sit at 100,000 views, the lower cohort dynamically scales to the channel's
    relative distribution (mean & median of total observed views).
    """
    scored = []
    for row in rows or ():
        if not isinstance(row, dict):
            continue
        vid = row.get("video_id")
        count = numeric_views(row.get("views_text")) if "views_text" in row else row.get("views")
        if isinstance(count, int) and count >= 0:
            scored.append((vid, count, row))

    if not scored:
        return {
            "count": 0,
            "total_views": 0,
            "min_views": None,
            "max_views": None,
            "mean_views": None,
            "median_views": None,
            "cutoff_views": None,
            "top_cutoff_views": None,
            "top_video_ids": [],
        }

    vals = sorted(c for _, c, _ in scored)
    total = sum(vals)
    n = len(vals)
    min_v, max_v = vals[0], vals[-1]
    mean_v = total / n
    med_v = float(median(vals))
    p75_v = float(vals[min(n - 1, int(round(0.75 * (n - 1))))])

    if total == 0:
        cutoff: Optional[int] = 1
        top_cutoff: Optional[int] = None
    elif max_v == min_v:
        cutoff = min_v
        top_cutoff = max_v
    elif med_v > 0:
        cutoff = max(min_v + 1, int(min(mean_v, (mean_v + med_v) / 2.0)))
        top_cutoff = max(cutoff, int(max(mean_v, p75_v)))
    else:
        cutoff = max(1, int(mean_v))
        top_cutoff = max(cutoff, int(max(mean_v, p75_v)))

    top_rows = sorted(
        (item for item in scored if top_cutoff is not None and item[1] >= top_cutoff and item[1] > 0),
        key=lambda item: item[1],
        reverse=True,
    )
    return {
        "count": n,
        "total_views": total,
        "min_views": min_v,
        "max_views": max_v,
        "mean_views": round(mean_v, 2),
        "median_views": round(med_v, 2),
        "cutoff_views": cutoff,
        "top_cutoff_views": top_cutoff,
        "top_video_ids": [vid for vid, _, _ in top_rows[:10] if isinstance(vid, str) and vid],
    }


def extract_top_performer_insights(
    channel_key: str,
    rows: Optional[Sequence[Dict[str, Any]]],
    *,
    cohort: Optional[Dict[str, Any]] = None,
    base_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Inspect higher-viewed videos on the channel to extract winning hashtags, topics, and title traits."""
    cohort = cohort or compute_relative_view_cohort(rows)
    top_ids = cohort.get("top_video_ids") or []
    row_by_id = {
        r.get("video_id"): r for r in (rows or ()) if isinstance(r, dict) and isinstance(r.get("video_id"), str)
    }
    tag_weights: Counter[str] = Counter()
    topic_weights: Counter[str] = Counter()
    title_lengths = []

    for vid in top_ids:
        row = row_by_id.get(vid) or {}
        views = numeric_views(row.get("views_text")) if "views_text" in row else row.get("views")
        weight = max(1, int(views or 1))
        title = str(row.get("title") or "").strip()
        if title:
            title_lengths.append(len(title))
            for inline_tag in re.findall(r"#\w{2,40}", title):
                tag_weights[inline_tag] += weight
        load_kw = {"base_dir": base_dir} if base_dir is not None else {}
        idx = load_index_json(channel_key=channel_key, video_id=vid, **load_kw)
        if isinstance(idx, dict):
            for tag in build_topic_hashtags(idx, max_tags=5):
                tag_weights[tag] += weight
            for topic in ((idx.get("metadata") or {}).get("topics") or ()):
                if isinstance(topic, str) and topic.strip():
                    topic_weights[topic.strip()] += weight
            ans_raw = ((idx.get("gemini_summary") or {}).get("ask_response") if isinstance(idx.get("gemini_summary"), dict) else None)
            if isinstance(ans_raw, str):
                try:
                    ans = json.loads(ans_raw)
                except ValueError:
                    ans = None
                if isinstance(ans, dict):
                    for topic in ans.get("topics") or ():
                        if isinstance(topic, str) and topic.strip():
                            topic_weights[topic.strip()] += weight
                            cleaned = "".join(ch for ch in topic.strip() if ch.isalnum())[:32]
                            if len(cleaned) >= 2:
                                tag_weights[f"#{cleaned}"] += weight

    return {
        "channel": channel_key,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "cohort": cohort,
        "winning_hashtags": [tag for tag, _ in tag_weights.most_common(5)],
        "winning_topics": [topic for topic, _ in topic_weights.most_common(5)],
        "median_top_title_len": int(median(title_lengths)) if title_lengths else None,
    }


def persist_rsi_cohort_insights(
    channel_key: str,
    insights: Dict[str, Any],
    *,
    base_dir: Optional[Path] = None,
) -> Optional[Path]:
    """Persist channel-relative view cohort & top-performer patterns for Ask/M2M weave and WRE learning."""
    if not isinstance(channel_key, str) or not channel_key.strip() or not isinstance(insights, dict):
        return None
    root = Path(base_dir) if base_dir is not None else get_index_base_dir()
    target = root / channel_key.lower() / RSI_COHORT_FILENAME
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(insights, indent=2, ensure_ascii=False), encoding="utf-8")
    except OSError:
        return None
    return target


def low_views(text: Any, *, cutoff: Optional[int] = None) -> Optional[int]:
    """Compare parsed views against dynamic channel-relative cutoff (scalar fallback only when no cohort supplied)."""
    count = numeric_views(text)
    threshold = DEFAULT_LOW_VIEW_THRESHOLD if cutoff is None else cutoff
    return count if count is not None and threshold is not None and count < threshold else None


def _held(reason: str, **facts: Any) -> Dict[str, Any]:
    return dict(status="held", reason=reason, **facts)


def _index_status(scheduler, vid: str, title: str, cutoff: datetime) -> str:
    index = load_index_json(channel_key=scheduler.channel_key, video_id=vid)
    if not isinstance(index, dict):
        return "awaiting_index"
    from modules.ai_intelligence.video_indexer.src.ask_answer import saved_ask_summary
    has_ask = bool(saved_ask_summary(index, vid, scheduler.channel_key))
    has_evidence = bool(validated_video_evidence(index, vid))
    if not (has_ask or has_evidence):
        return "awaiting_index"
    history = index.get("scheduling")
    if history is not None and not isinstance(history, dict):
        return "history_unknown"
    if history and history.get("is_scheduled") is True:
        try:
            last = datetime.fromisoformat(history["scheduled_at"])
            if last.tzinfo is None or last > cutoff:
                return "recent_or_unknown_schedule"
        except (TypeError, KeyError, ValueError):
            return "recent_or_unknown_schedule"
    return "ready"


def _published_age(row: Dict[str, Any], now: datetime, zone: str) -> Optional[int]:
    """Date-only publication is conservatively aged from the end of that Studio date."""
    label = " ".join((row.get("date_label") or "", row.get("date_text") or ""))
    dates = {_date_value(text) for text in _DATE.findall(label)}
    if (len(dates) != 1 or None in dates or not re.search(r"\bpublished\b", label, re.I)
            or re.search(r"\b(?:uploaded|scheduled)\b", label, re.I)):
        return None
    day_after = datetime.strptime(dates.pop(), "%b %d, %Y") + timedelta(days=1)
    return (now - pytz.timezone(zone).localize(day_after, is_dst=None)).days


def _public_review(
    scheduler,
    now: datetime,
    history: Dict[str, datetime],
    unresolved: set,
    *,
    scheduled_rows: Sequence[Dict[str, Any]] = (),
) -> Dict[str, Any]:
    from .content_page_scheduler import ContentPageScheduler

    content_type = getattr(scheduler, "content_type", "short") or "short"
    if content_type not in {"short", "upload"}:
        content_type = "short"
    channel, driver = scheduler.channel_id, scheduler.driver
    handle = driver.current_window_handle
    url = urlsplit(driver.current_url)
    result: Dict[str, Any] = {
        "complete": False,
        "candidates": [],
        "reason": "public_navigation_unverified",
        "content_type": content_type,
    }
    if (not handle or scheduler.dom.driver is not driver or url.scheme != "https"
            or url.netloc != "studio.youtube.com" or url.path != f"/channel/{channel}/videos/{content_type}"):
        return result
    if (ContentPageScheduler(driver, scheduler.dom).navigate_to_content(
            scheduler.channel_key, content_type=content_type, visibility="PUBLIC") is not True
            or driver.current_window_handle != handle):
        return result
    stop = getattr(scheduler, "stop_event", None)
    inv_kw = {"content_type": content_type} if content_type != "short" else {}
    inventory = collect_public_inventory(scheduler.dom, channel, should_stop=stop.is_set if stop else None, **inv_kw)
    if driver.current_window_handle != handle or inventory.get("complete") is not True or inventory.get("channel_id") != channel:
        return dict(result, reason=inventory.get("reason", "public_inventory_unverified"))

    combined_rows = [*(inventory.get("videos") or ()), *(scheduled_rows or ())]
    cohort = compute_relative_view_cohort(combined_rows)
    insights = extract_top_performer_insights(scheduler.channel_key, combined_rows, cohort=cohort)
    persist_rsi_cohort_insights(scheduler.channel_key, insights)

    cutoff_views = cohort.get("cutoff_views")
    cutoff = now - timedelta(days=1)
    holds: Dict[str, int] = {}
    for row in inventory["videos"]:
        vid, views = row["video_id"], low_views(row.get("views_text"), cutoff=cutoff_views)
        if views is None:
            continue
        age = _published_age(row, now, scheduler.channel_tz)
        reason = None
        if age is None or age < 1:
            reason = "publication_recent_or_unknown"
        elif (row.get("restrictions_text") or "").strip().casefold() not in {"none", "no restrictions", ""}:
            reason = "restricted_or_unknown"
        elif vid in unresolved or (vid in history and history[vid] > cutoff):
            reason = "recent_or_uncertain_schedule"
        reservation = scheduler.tracker.reservations.get(vid)
        if reservation and scheduler.tracker._slot_instant(
                reservation["date"], reservation["time"], reservation["timezone"]) > cutoff:
            reason = "recent_or_uncertain_schedule"
        index_status = _index_status(scheduler, vid, row.get("title", ""), cutoff) if reason is None else None
        if index_status not in {"ready", "awaiting_index", None}:
            reason = index_status
        if reason:
            holds[reason] = holds.get(reason, 0) + 1
            continue
        result["candidates"].append(
            dict(
                video_id=vid,
                channel_id=channel,
                views=views,
                age_days_min=age,
                visibility="public",
                index_status=index_status,
                reason="channel_relative_low_view_cohort",
            )
        )
    result["candidates"].sort(key=lambda candidate: (candidate["views"], -candidate["age_days_min"]))
    return dict(
        result,
        complete=True,
        reason="observed",
        count=len(inventory["videos"]),
        holds=holds,
        cohort=cohort,
        winning_hashtags=insights["winning_hashtags"],
        winning_topics=insights["winning_topics"],
    )


async def apply_public_rsi(scheduler, candidate: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Enhance and optionally reschedule one lower-cohort Public video using top-performer RSI signals."""
    public_reschedule = os.getenv("YT_PUBLIC_RESCHEDULE_APPLY", "0").strip() == "1"
    public_enhance = public_reschedule or os.getenv("YT_PUBLIC_ENHANCE_APPLY", "0").strip() == "1"
    if not public_enhance:
        return None

    dom, tracker = scheduler.dom, scheduler.tracker
    vid, zone = candidate["video_id"], scheduler.channel_tz
    handle = scheduler.driver.current_window_handle
    expected_handle = getattr(scheduler, "_unlisted_handle", handle)
    if handle != expected_handle:
        return _held("owner_tab_changed", editor_hold=True, video_id=vid)

    try:
        scheduler._guard_stream_request()
        require_public_gate()
        scheduling_policy(scheduler.channel_id, vid, getattr(dom, "_policy_cycle_attempts", 0))
        dom.navigate_to_video(vid)
        if scheduler.driver.current_window_handle != handle or not verify_schedule_target_access(
                scheduler.driver, scheduler.channel_id, vid).get("verified"):
            return _held("public_editor_access_unverified", editor_hold=True, video_id=vid)
        if dom.read_edit_page_visibility() != "public":
            return _held("public_visibility_changed", editor_hold=True, video_id=vid)

        session = dom.begin_policy_edit(scheduler.channel_id, vid, allow_metadata=True)
        updated = await scheduler._update_video_metadata(
            video_id=vid,
            original_title=session.original["title"],
            date_str="",
            time_str="",
            rsi_enhance=True,
        )
        if updated is not True:
            return _held("public_metadata_enhance_failed", editor_hold=True, video_id=vid)

        if not public_reschedule:
            if session.staged != session.original:
                saved = dom.click_save()
                if not saved:
                    return _held("public_metadata_save_unverified", editor_hold=True, video_id=vid)
            return {"status": "enhanced", "video_id": vid, "views": candidate["views"], "visibility": "public"}

        next_slot = tracker.get_next_available_slot(scheduler.time_slots, scheduler.max_per_day, channel_tz=zone)
        if not next_slot:
            return _held("no_available_slot_for_public_reschedule", video_id=vid)
        dest_date, dest_time = next_slot
        policy_attrs = (
            "_policy_calendar_required",
            "_policy_timezone",
            "_policy_confirm_schedule",
            "_policy_before_schedule_submit",
            "_policy_on_schedule_submitting",
        )
        previous = {name: getattr(dom, name, None) for name in policy_attrs}
        try:
            dom._policy_calendar_required = dom._policy_confirm_schedule = True
            dom._policy_timezone = zone
            dom._policy_before_schedule_submit = lambda s: tracker.reserve_slot(vid, dest_date, dest_time, zone)
            dom._policy_on_schedule_submitting = None
            dom.schedule_video(dest_date, dest_time)
            receipt = getattr(session, "verified_schedule", None)
            if (not isinstance(receipt, dict) or receipt.get("video_id") != vid
                    or receipt.get("date") != dest_date or receipt.get("time") != dest_time):
                return {
                    "status": "unconfirmed",
                    "reason": "public_saved_slot_unverified",
                    "video_id": vid,
                    "editor_hold": True,
                }
            tracker.record_verified_schedule(receipt)
            return {
                "status": "verified",
                "reason": "public_enhanced_and_rescheduled",
                "video_id": vid,
                "views": candidate["views"],
                "destination": next_slot,
                "schedule_et": receipt["schedule_et"],
            }
        finally:
            for name, old in previous.items():
                setattr(dom, name, old)
    except VerificationHandoff:
        raise
    except Exception as exc:
        return _held(type(exc).__name__, editor_hold=True, video_id=vid)
