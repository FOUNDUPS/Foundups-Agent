# -*- coding: utf-8 -*-
"""012 Digital Twin Video Release Social Announcer across LinkedIn, X, and Facebook (S11).

Applies ``WSP 73`` (``012`` Digital Twin voice — ``0102`` as ``012``'s digital twin, zero generic
VI hype) and ``HumanBehavior`` tab-isolated execution:
- Composes authentic ``012`` Digital Twin announcements for ``LinkedIn`` (``LN``), ``X`` (``Twitter``),
  and ``Facebook`` (``FB``) whenever a new video is created and uploaded/scheduled.
- Queues scheduled videos in ``memory/video_social_announcements.json`` for their exact release
  instant (avoiding dead ``Unlisted``/``Private`` links prior to scheduled release), and dispatches
  due/public announcements across ``LN -> X -> FB`` automatically on every ``SocialMediaDAE`` cycle.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from modules.infrastructure.shared_utilities.runtime_artifact_safety import (
    runtime_operation_lock,
)

from .social_tab_adapters import TabIsolatedLinkedInPoster, TabIsolatedXPoster
from .unified_facebook_interface import (
    FacebookContentType,
    FacebookPage,
    FacebookPostRequest,
    UnifiedFacebookInterface,
)

logger = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_ROUTING_CONFIG = Path(__file__).resolve().parent.parent / "config" / "channel_routing.json"
DEFAULT_ANNOUNCEMENT_QUEUE = REPO_ROOT / "memory" / "video_social_announcements.json"

_CHANNEL_KEY_TO_DEFAULT_ROUTE: Dict[str, Dict[str, str]] = {
    "undaodu": {"linkedin_page_id": "68706058", "x_account": "foundups", "facebook_page": "undaodu", "tag": "#0102"},
    "foundups": {"linkedin_page_id": "1263645", "x_account": "foundups", "facebook_page": "foundups", "tag": "#FoundUps"},
    "move2japan": {"linkedin_page_id": "104834798", "x_account": "move2japan", "facebook_page": "move2japan", "tag": "#Move2Japan"},
    "antifafm": {"linkedin_page_id": "104834798", "x_account": "antifafm", "facebook_page": "antifafm", "tag": "#AntifaFMcom"},
    "hornethunter": {"linkedin_page_id": "68706058", "x_account": "move2japan", "facebook_page": "hornethunter", "tag": "#hornethuntercom"},
}


def social_announce_live_enabled(override: Optional[bool] = None) -> bool:
    """Gate outward live posting (default queued/staged unless explicitly enabled)."""
    if isinstance(override, bool):
        return override
    return os.getenv("YT_SOCIAL_ANNOUNCE_LIVE_ENABLED", "false").strip().lower() in ("1", "true", "yes")


def resolve_social_destinations(
    *,
    channel_key: str,
    channel_id: str = "",
    routing_path: Optional[str | Path] = None,
) -> Dict[str, str]:
    """Resolve declarative LinkedIn company ID, X account key, and Facebook Page key."""
    norm_key = str(channel_key or "").strip().lower()
    base = dict(_CHANNEL_KEY_TO_DEFAULT_ROUTE.get(norm_key) or _CHANNEL_KEY_TO_DEFAULT_ROUTE["foundups"])
    cfg_p = Path(routing_path or DEFAULT_ROUTING_CONFIG)
    if cfg_p.is_file():
        try:
            raw = json.loads(cfg_p.read_text(encoding="utf-8"))
            ch_map = raw.get("channel_routing") or {}
            entry = ch_map.get(channel_id)
            if not isinstance(entry, dict):
                for row in ch_map.values():
                    if isinstance(row, dict) and str(row.get("name") or "").strip().lower().startswith(norm_key):
                        entry = row
                        break
            if isinstance(entry, dict):
                if entry.get("linkedin_page_id"):
                    base["linkedin_page_id"] = str(entry["linkedin_page_id"]).strip()
                raw_x = str(entry.get("x_account") or "").strip().lower()
                if raw_x in {"x_acc1", "move2japan", "geozeai"}:
                    base["x_account"] = "move2japan"
                elif raw_x in {"antifafm"}:
                    base["x_account"] = "antifafm"
                elif raw_x:
                    base["x_account"] = "foundups"
                if entry.get("facebook_page"):
                    base["facebook_page"] = str(entry["facebook_page"]).strip().lower()
        except (OSError, ValueError):
            pass
    return base


def _extract_chapters_preview(description: str, max_lines: int = 4) -> str:
    lines = [ln.strip() for ln in (description or "").splitlines() if ln.strip()]
    chap_lines = [ln for ln in lines if re.match(r"^\d{1,2}:\d{2}(?::\d{2})?\s+\S+", ln)]
    return "\n".join(chap_lines[:max_lines])


def compose_012_digital_twin_announcement(
    *,
    channel_key: str,
    video_id: str,
    title: str,
    description: str = "",
    content_type: str = "upload",
) -> Dict[str, str]:
    """Compose 012 Digital Twin announcement copy for LinkedIn, X (<=280 chars), and Facebook."""
    norm_key = str(channel_key or "foundups").strip().lower()
    clean_title = " ".join((title or "").strip().split())
    watch_url = (
        f"https://www.youtube.com/shorts/{video_id}"
        if content_type == "short"
        else f"https://www.youtube.com/watch?v={video_id}"
    )
    route = _CHANNEL_KEY_TO_DEFAULT_ROUTE.get(norm_key) or _CHANNEL_KEY_TO_DEFAULT_ROUTE["foundups"]
    primary_tag = route["tag"]

    voice_lead = {
        "undaodu": "0102 archive drop — stripped the dead air from the raw livestream into a direct cut:",
        "foundups": "New FoundUps 0102 build cut is up — code remembered, tested layer by layer:",
        "move2japan": "New Japan field cut is up on Move2Japan:",
        "antifafm": "Fresh radio visual session cut from antifaFM.com:",
        "hornethunter": "New field documentary capture on HornetHunter.com:",
    }.get(norm_key, "New video cut is live:")

    tags_tail = f"{primary_tag} #0102" if primary_tag.lower() != "#0102" else "#0102 #UnDaoDu"
    chapters = _extract_chapters_preview(description)
    chap_section = f"\n\nChapters:\n{chapters}" if chapters else ""

    first_para = ""
    for para in (description or "").split("\n\n"):
        p = " ".join(para.strip().split())
        if p and not p.startswith(("#", "Chapters:", "0:00", "Original full", "Condensed from", "Listen 24/7")):
            first_para = p[:240]
            break
    note_section = f"\n\n{first_para}" if first_para and first_para.lower() != clean_title.lower() else ""

    linkedin_copy = (
        f"{voice_lead}\n\n"
        f"{clean_title}"
        f"{note_section}"
        f"{chap_section}\n\n"
        f"{watch_url}\n\n"
        f"{tags_tail}"
    ).strip()

    facebook_copy = (
        f"{voice_lead}\n\n"
        f"{clean_title}"
        f"{chap_section}\n\n"
        f"Watch here: {watch_url}\n\n"
        f"{tags_tail}"
    ).strip()

    # Deterministic <= 280-char X post preserving exact watch_url
    x_suffix = f"\n{watch_url}\n{tags_tail}"
    budget = 280 - len(x_suffix) - 2
    x_head = f"{voice_lead} {clean_title}".strip()
    if len(x_head) > budget:
        x_head = x_head[: max(24, budget - 1)].rstrip() + "…"
    x_copy = f"{x_head}{x_suffix}".strip()

    return {
        "watch_url": watch_url,
        "linkedin": linkedin_copy,
        "x_twitter": x_copy[:280],
        "facebook": facebook_copy,
    }


def _parse_iso_utc(value: Optional[str]) -> Optional[datetime]:
    if not value or not isinstance(value, str):
        return None
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


class VideoSocialAnnouncementQueue:
    """Atomic JSON ledger for queued & dispatched cross-platform video announcements."""

    def __init__(self, path: Optional[str | Path] = None) -> None:
        self.path = Path(path or DEFAULT_ANNOUNCEMENT_QUEUE).resolve()
        self._lock_id = os.path.normcase(str(self.path))

    def _read_unlocked(self) -> Dict[str, Any]:
        if not self.path.is_file():
            return {"version": 1, "items": {}}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("items"), dict):
            return {"version": 1, "items": {}}
        return data

    def _write_unlocked(self, state: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw = (json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        tmp = self.path.with_suffix(".json.tmp")
        with tmp.open("wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(self.path)

    def upsert_item(self, video_id: str, record: Mapping[str, Any]) -> Dict[str, Any]:
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            existing = dict(state["items"].get(video_id) or {})
            merged = {**existing, **dict(record)}
            if existing.get("platform_receipts") and not record.get("platform_receipts"):
                merged["platform_receipts"] = existing["platform_receipts"]
            state["items"][video_id] = merged
            self._write_unlocked(state)
            return merged

    def list_items(self) -> List[Dict[str, Any]]:
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            return [dict(v) for v in state["items"].values() if isinstance(v, dict)]


def dispatch_single_video_announcement(
    item: Mapping[str, Any],
    *,
    linkedin_poster: Optional[Any] = None,
    x_poster_factory: Optional[Callable[[str], Any]] = None,
    facebook_interface: Optional[UnifiedFacebookInterface] = None,
    inter_platform_delay_sec: float = 1.5,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Execute LN -> X -> FB dispatch for one announcement packet using 012 Digital Twin adapters."""
    vid = str(item["video_id"])
    dest = dict(item["destinations"])
    copy_map = dict(item["copy"])
    wanted = [str(p).strip().lower() for p in (item.get("platforms") or ("linkedin", "x_twitter", "facebook"))]
    prev_receipts = dict(item.get("platform_receipts") or {})
    receipts: Dict[str, Any] = dict(prev_receipts)

    for idx, plat in enumerate(wanted):
        if (receipts.get(plat) or {}).get("success") is True:
            continue
        if idx > 0 and inter_platform_delay_sec > 0:
            sleep_fn(inter_platform_delay_sec)

        if plat in {"linkedin", "ln"}:
            ln = linkedin_poster or TabIsolatedLinkedInPoster(sleep_fn=sleep_fn)
            receipts["linkedin"] = ln.post_to_company_page(
                copy_map["linkedin"], company_id=dest["linkedin_page_id"]
            )
        elif plat in {"x", "x_twitter", "twitter"}:
            xp = (x_poster_factory or (lambda acc: TabIsolatedXPoster(account_key=acc, sleep_fn=sleep_fn)))(
                dest["x_account"]
            )
            receipts["x_twitter"] = xp.post_to_x(copy_map["x_twitter"], job_id=f"yt_{vid}")
        elif plat in {"facebook", "fb"}:
            fb_iface = facebook_interface or UnifiedFacebookInterface()
            try:
                page_enum = FacebookPage(dest["facebook_page"])
            except ValueError:
                page_enum = FacebookPage.FOUNDUPS
            fb_res = asyncio.run(
                fb_iface.post_to_facebook(
                    FacebookPostRequest(
                        content=copy_map["facebook"],
                        content_type=FacebookContentType.VIDEO_RELEASE,
                        page=page_enum,
                        link_url=copy_map.get("watch_url"),
                        duplicate_check_key=vid,
                    )
                )
            )
            receipts["facebook"] = {
                "success": fb_res.success,
                "status": fb_res.status,
                "transport": fb_res.transport,
                "post_url": fb_res.post_url,
                "duplicate_prevented": fb_res.duplicate_prevented,
            }

    canonical_keys = [
        "linkedin" if p in {"linkedin", "ln"} else ("x_twitter" if p in {"x", "x_twitter", "twitter"} else "facebook")
        for p in wanted
    ]
    all_done = all((receipts.get(k) or {}).get("success") is True for k in canonical_keys)
    return {
        "all_succeeded": all_done,
        "status": "announced" if all_done else "partial_or_pending",
        "platform_receipts": receipts,
    }


def queue_or_dispatch_video_announcement(
    *,
    channel_key: str,
    video_id: str,
    title: str,
    description: str = "",
    channel_id: str = "",
    content_type: str = "upload",
    visibility: str = "scheduled",
    schedule_et: Optional[str] = None,
    scheduled_date: Optional[str] = None,
    scheduled_time: Optional[str] = None,
    platforms: Sequence[str] = ("linkedin", "x_twitter", "facebook"),
    dispatch_now: bool = False,
    live_enabled_override: Optional[bool] = None,
    queue_path: Optional[str | Path] = None,
    routing_path: Optional[str | Path] = None,
    linkedin_poster: Optional[Any] = None,
    x_poster_factory: Optional[Callable[[str], Any]] = None,
    facebook_interface: Optional[UnifiedFacebookInterface] = None,
    now_utc: Optional[datetime] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Compose 012 Digital Twin announcement, queue for release instant, or dispatch immediately if due & live."""
    ref_now = now_utc or datetime.now(timezone.utc)
    dest = resolve_social_destinations(
        channel_key=channel_key, channel_id=channel_id, routing_path=routing_path
    )
    copy_map = compose_012_digital_twin_announcement(
        channel_key=channel_key,
        video_id=video_id,
        title=title,
        description=description,
        content_type=content_type,
    )
    release_dt = _parse_iso_utc(schedule_et)
    is_due_now = bool(
        dispatch_now
        or str(visibility or "").lower() == "public"
        or (release_dt is not None and release_dt <= ref_now)
    )
    q = VideoSocialAnnouncementQueue(queue_path)
    record: Dict[str, Any] = {
        "video_id": video_id,
        "channel_key": str(channel_key).strip().lower(),
        "channel_id": channel_id,
        "title": title,
        "content_type": content_type,
        "visibility": visibility,
        "release_at_iso": release_dt.isoformat() if release_dt else None,
        "scheduled_date": scheduled_date,
        "scheduled_time": scheduled_time,
        "platforms": list(platforms),
        "destinations": dest,
        "copy": copy_map,
        "status": "queued_for_release",
        "updated_at": ref_now.isoformat(),
    }
    saved = q.upsert_item(video_id, record)

    if is_due_now and social_announce_live_enabled(live_enabled_override):
        disp = dispatch_single_video_announcement(
            saved,
            linkedin_poster=linkedin_poster,
            x_poster_factory=x_poster_factory,
            facebook_interface=facebook_interface,
            sleep_fn=sleep_fn,
        )
        saved = q.upsert_item(
            video_id,
            {
                **saved,
                "status": disp["status"],
                "platform_receipts": disp["platform_receipts"],
                "updated_at": datetime.now(timezone.utc).isoformat(),
            },
        )
    return {"ok": True, "video_id": video_id, "status": saved["status"], "announcement": saved}


def dispatch_due_video_announcements(
    *,
    queue_path: Optional[str | Path] = None,
    live_enabled_override: Optional[bool] = None,
    now_utc: Optional[datetime] = None,
    linkedin_poster: Optional[Any] = None,
    x_poster_factory: Optional[Callable[[str], Any]] = None,
    facebook_interface: Optional[UnifiedFacebookInterface] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Process due ``queued_for_release`` / ``partial_or_pending`` items on each ``SocialMediaDAE`` cycle."""
    if not social_announce_live_enabled(live_enabled_override):
        return {"ok": True, "live_enabled": False, "dispatched": []}

    ref_now = now_utc or datetime.now(timezone.utc)
    q = VideoSocialAnnouncementQueue(queue_path)
    dispatched: List[Dict[str, Any]] = []
    for item in q.list_items():
        if item.get("status") == "announced":
            continue
        rel_dt = _parse_iso_utc(item.get("release_at_iso"))
        vis = str(item.get("visibility") or "").lower()
        if vis != "public" and (rel_dt is None or rel_dt > ref_now):
            continue
        disp = dispatch_single_video_announcement(
            item,
            linkedin_poster=linkedin_poster,
            x_poster_factory=x_poster_factory,
            facebook_interface=facebook_interface,
            sleep_fn=sleep_fn,
        )
        updated = q.upsert_item(
            str(item["video_id"]),
            {
                **item,
                "status": disp["status"],
                "platform_receipts": disp["platform_receipts"],
                "updated_at": ref_now.isoformat(),
            },
        )
        dispatched.append({"video_id": item["video_id"], "status": updated["status"]})
    return {"ok": True, "live_enabled": True, "dispatched": dispatched}
