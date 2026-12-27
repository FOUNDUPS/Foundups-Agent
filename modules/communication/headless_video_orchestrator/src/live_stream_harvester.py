# -*- coding: utf-8 -*-
"""First-Party Completed LIVE Stream Harvester & Studio Own-Video Exporter (YT-DAE-S18).

1. ``discover_completed_channel_lives`` / ``load_or_refresh_live_streams_catalog``:
   Uses authorized first-party YouTube Data API v3 credentials (``playlistItems.list`` +
   ``videos.list``, 3 quota units/channel) to discover completed ``was_live`` broadcasts
   (``liveStreamingDetails.actualEndTime`` present, ``duration >= min_duration_sec``) across
   ``FoundUps``, ``UnDaoDu``, ``Move2Japan``, and ``antifaFM``, excluding held/restricted IDs
   declaratively (e.g. ``CX4oJw_IL6A``) and persisting a TTL cache in
   ``memory/video_lab/live_streams_catalog.json``.
2. ``export_own_video_via_studio_dom``:
   Official Creator YouTube Studio own-video MP4 export (``Options ⋮ -> Download`` on
   ``/videos/live`` or ``/videos/upload`` under sanctioned ``OperatorCommandQueue`` Studio
   lease + CDP ``Browser.setDownloadBehavior``) when local cache is absent and anonymous
   ``yt-dlp`` requires interactive sign-in (never bypassing anti-bot/auth gates).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
import os
from pathlib import Path
import re
import shutil
import tempfile
import time
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence

from .media_signal_audit import probe_media_artifact

logger = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_LIVE_CATALOG_PATH = REPO_ROOT / "memory" / "video_lab" / "live_streams_catalog.json"
_VIDEO_ID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)
_CHANNEL_ID_RE = re.compile(r"^UC[\w-]{22}$", re.ASCII)
_ISO_DUR_RE = re.compile(
    r"^PT(?:(?P<hours>\d+)H)?(?:(?P<minutes>\d+)M)?(?:(?P<seconds>\d+)S)?$",
    re.ASCII,
)


def parse_iso8601_duration(raw: str) -> float:
    """Parse YouTube Data API ISO-8601 duration (e.g. ``'PT2H41M50S'``) into seconds."""
    m = _ISO_DUR_RE.fullmatch(str(raw or "").strip())
    if not m:
        return 0.0
    hrs = int(m.group("hours") or 0)
    mins = int(m.group("minutes") or 0)
    secs = int(m.group("seconds") or 0)
    return float(hrs * 3600 + mins * 60 + secs)


def _default_youtube_service_for_channel(channel_id: str) -> Any:
    from modules.communication.livechat.src.persona_registry import (
        resolve_channel_credential_set,
    )
    from modules.platform_integration.youtube_auth.src.youtube_auth import (
        get_authenticated_service,
    )

    token_idx = resolve_channel_credential_set(channel_id)
    return get_authenticated_service(token_index=token_idx if token_idx is not None else 1)


def discover_completed_channel_lives(
    channel_id: str,
    channel_key: str,
    *,
    youtube_service: Optional[Any] = None,
    excluded_source_ids: Sequence[str] = (),
    min_duration_sec: float = 600.0,
    max_results: int = 30,
    allow_unlisted_own_lives: bool = False,
) -> List[Dict[str, Any]]:
    """Query official YouTube Data API v3 for completed first-party LIVE recordings."""
    cid = str(channel_id or "").strip()
    ckey = str(channel_key or "").strip().lower()
    if not _CHANNEL_ID_RE.fullmatch(cid):
        raise ValueError(f"Invalid YouTube channel_id: {channel_id!r}")

    excluded = {str(x).strip() for x in (excluded_source_ids or ()) if str(x).strip()}
    svc = youtube_service if youtube_service is not None else _default_youtube_service_for_channel(cid)
    ch_resp = svc.channels().list(part="contentDetails", id=cid).execute()
    ch_items = ch_resp.get("items") or []
    if not ch_items:
        return []
    uploads_pl = (((ch_items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads"))
    if not uploads_pl:
        return []

    pl_resp = svc.playlistItems().list(
        part="contentDetails",
        playlistId=str(uploads_pl),
        maxResults=max(1, min(50, int(max_results))),
    ).execute()
    vids = [
        str((it.get("contentDetails") or {}).get("videoId") or "").strip()
        for it in (pl_resp.get("items") or ())
    ]
    vids = [v for v in dict.fromkeys(vids) if _VIDEO_ID_RE.fullmatch(v) and v not in excluded]
    if not vids:
        return []

    v_resp = svc.videos().list(
        part="snippet,contentDetails,status,liveStreamingDetails",
        id=",".join(vids),
    ).execute()

    allowed_vis = {"public", "unlisted"} if allow_unlisted_own_lives else {"public"}
    discovered: List[Dict[str, Any]] = []
    for item in (v_resp.get("items") or ()):
        vid = str(item.get("id") or "").strip()
        if not _VIDEO_ID_RE.fullmatch(vid) or vid in excluded:
            continue
        snippet = item.get("snippet") or {}
        status = item.get("status") or {}
        cdetails = item.get("contentDetails") or {}
        live_det = item.get("liveStreamingDetails") or {}

        if str(snippet.get("channelId") or "").strip() != cid:
            continue
        if str(status.get("privacyStatus") or "").strip().lower() not in allowed_vis:
            continue
        if str(snippet.get("liveBroadcastContent") or "none").strip().lower() != "none":
            continue
        if not live_det.get("actualEndTime"):
            continue

        dur_sec = parse_iso8601_duration(str(cdetails.get("duration") or ""))
        if dur_sec < float(min_duration_sec):
            continue

        discovered.append(
            {
                "video_id": vid,
                "channel_id": cid,
                "channel_key": ckey,
                "title": str(snippet.get("title") or "").strip(),
                "description": str(snippet.get("description") or "").strip()[:1200],
                "published_at": str(snippet.get("publishedAt") or ""),
                "actual_end_time": str(live_det.get("actualEndTime") or ""),
                "duration_sec": round(dur_sec, 3),
                "visibility": str(status.get("privacyStatus") or "").strip().lower(),
                "was_live": True,
            }
        )

    discovered.sort(key=lambda r: (r.get("actual_end_time") or r.get("published_at") or ""), reverse=True)
    return discovered


def load_or_refresh_live_streams_catalog(
    *,
    channels: Optional[Sequence[Mapping[str, Any]]] = None,
    catalog_path: Optional[str | Path] = None,
    ttl_sec: float = 21600.0,
    allow_network: bool = False,
    service_factory: Optional[Callable[[str], Any]] = None,
    excluded_source_ids: Sequence[str] = (),
    min_duration_sec: float = 600.0,
    max_results_per_channel: int = 30,
) -> Dict[str, Any]:
    """Load cached ``live_streams_catalog.json`` or refresh stale channels via YouTube Data API v3."""
    c_path = Path(catalog_path or DEFAULT_LIVE_CATALOG_PATH).resolve()
    now_ts = time.time()
    excluded = {str(x).strip() for x in (excluded_source_ids or ()) if str(x).strip()}
    state: Dict[str, Any] = {"schema_version": "live_streams_catalog.v1", "updated_at_ts": 0.0, "channels": {}}
    if c_path.is_file():
        try:
            loaded = json.loads(c_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("channels"), dict):
                state = loaded
        except (OSError, ValueError):
            pass

    if not allow_network:
        # Filter out any newly excluded IDs on read
        for ch_k, ch_row in list((state.get("channels") or {}).items()):
            if isinstance(ch_row, dict) and isinstance(ch_row.get("lives"), list):
                ch_row["lives"] = [
                    r for r in ch_row["lives"]
                    if isinstance(r, dict) and str(r.get("video_id") or "") not in excluded
                ]
        return state

    if channels is None:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import (
            get_channels_readonly,
        )

        channels = get_channels_readonly(role="shorts")

    changed = False
    ch_map = dict(state.get("channels") or {})
    for ch in (channels or ()):
        if not isinstance(ch, Mapping):
            continue
        ckey = str(ch.get("key") or "").strip().lower()
        cid = str(ch.get("id") or "").strip()
        if not ckey or not _CHANNEL_ID_RE.fullmatch(cid):
            continue
        if (ch.get("shorts") or {}).get("made_for_kids") is True:
            continue
        roles = ch.get("roles") if isinstance(ch.get("roles"), Mapping) else {}
        if roles and roles.get("live_check") is False:
            continue

        existing = ch_map.get(ckey) if isinstance(ch_map.get(ckey), dict) else {}
        fetched_ts = float(existing.get("fetched_at_ts") or 0.0)
        if existing and (now_ts - fetched_ts) < max(60.0, float(ttl_sec)):
            continue
        try:
            svc = service_factory(cid) if callable(service_factory) else None
            lives = discover_completed_channel_lives(
                cid,
                ckey,
                youtube_service=svc,
                excluded_source_ids=tuple(excluded),
                min_duration_sec=min_duration_sec,
                max_results=max_results_per_channel,
            )
            ch_map[ckey] = {
                "channel_id": cid,
                "channel_key": ckey,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
                "fetched_at_ts": round(now_ts, 3),
                "lives": lives,
            }
            changed = True
        except Exception as exc:
            logger.warning("[VIDEO-LAB][LIVES] API discovery skipped for %s (%s): %s", ckey, cid, exc)

    state["channels"] = ch_map
    if changed:
        state["updated_at_ts"] = round(now_ts, 3)
        c_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = c_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.replace(c_path)
    return state


def export_own_video_via_studio_dom(
    video_id: str,
    *,
    channel_key: str,
    expected_channel_id: str,
    cache_dir: str | Path = "memory/video_cache",
    should_stop: Optional[Callable[[], bool]] = None,
    timeout_sec: float = 420.0,
    driver_factory: Optional[Callable[[str], Any]] = None,
    page_targets_fn: Optional[Callable[[int], List[Dict[str, Any]]]] = None,
    command_queue: Optional[Any] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Export creator's own MP4 via YouTube Studio ``Options ⋮ -> Download`` under Studio lease."""
    vid = str(video_id or "").strip()
    cid = str(expected_channel_id or "").strip()
    ckey = str(channel_key or "").strip().lower()
    if not _VIDEO_ID_RE.fullmatch(vid) or not _CHANNEL_ID_RE.fullmatch(cid):
        raise ValueError(f"Invalid Studio export target: {vid!r} / {cid!r}")

    from modules.platform_integration.youtube_shorts_scheduler.src.channel_config import (
        CHROME_PORT,
        EDGE_PORT,
        get_channel_config,
    )
    from modules.platform_integration.youtube_shorts_scheduler.src.studio_upload_wizard import (
        align_brand_account_fallback,
        read_native_channel_id,
    )

    cfg = get_channel_config(ckey) or {}
    port = int(cfg.get("preferred_port") or CHROME_PORT)
    browser = "edge" if port == EDGE_PORT else "chrome"

    if page_targets_fn is None:
        from modules.infrastructure.foundups_selenium.src.youtube_verification import (
            VerificationGate,
            _auth_page,
            _page_targets,
        )

        if VerificationGate(port)._path().exists():
            raise RuntimeError("studio_export_blocked:verification_gate_active")
        pages = [p for p in _page_targets(port) if p.get("type") == "page"]
        if any(_auth_page(str(p.get("url") or "")) for p in pages):
            raise RuntimeError("studio_export_blocked:google_auth_challenge_open")
    else:
        pages = [p for p in page_targets_fn(port) if p.get("type") == "page"]

    studio_pages = [p for p in pages if str(p.get("url") or "").startswith("https://studio.youtube.com/")]
    if len(studio_pages) != 1 or not studio_pages[0].get("id"):
        raise RuntimeError(f"studio_export_blocked:studio_tab_count_invalid:{len(studio_pages)}")
    handle = str(studio_pages[0]["id"])

    if command_queue is None:
        from modules.communication.livechat.src.operator_command_queue import (
            OperatorCommandQueue,
        )

        command_queue = OperatorCommandQueue(None)

    if command_queue.studio_handoff(browser) is not None:
        raise RuntimeError("studio_export_blocked:studio_handoff_owned_by_other")

    lease = command_queue.pause_studio(browser, cid, vid, handle, reason="operator_edit")
    owns_driver = False
    driver = None
    cache_root = Path(cache_dir).resolve()
    cache_root.mkdir(parents=True, exist_ok=True)
    dst_mp4 = cache_root / f"{vid}.mp4"

    try:
        if driver_factory is None:
            from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
                connect_chrome_with_retry,
                connect_edge_with_retry,
            )

            driver = (connect_edge_with_retry if browser == "edge" else connect_chrome_with_retry)(
                max_retries=2, relaunch_on_fail=False
            )
            owns_driver = True
        else:
            driver = driver_factory(browser)
        if driver is None:
            raise RuntimeError("studio_export_blocked:browser_attach_failed")

        if driver.current_window_handle != handle:
            driver.switch_to.window(handle)
        if read_native_channel_id(driver) != cid:
            if not align_brand_account_fallback(driver, cid, str(cfg.get("handle") or ""), "short", sleep_fn):
                raise RuntimeError(f"studio_export_blocked:native_channel_mismatch:{read_native_channel_id(driver)}")

        with tempfile.TemporaryDirectory(prefix=f"studio-dl-{vid}-", dir=cache_root) as dl_tmp:
            dl_dir = Path(dl_tmp)
            for cdp_cmd, params in (
                ("Browser.setDownloadBehavior", {"behavior": "allow", "downloadPath": str(dl_dir), "eventsEnabled": False}),
                ("Page.setDownloadBehavior", {"behavior": "allow", "downloadPath": str(dl_dir)}),
            ):
                try:
                    driver.execute_cdp_cmd(cdp_cmd, params)
                    break
                except Exception:
                    continue

            driver.get(f"https://studio.youtube.com/video/{vid}/edit")
            sleep_fn(4.0)
            if read_native_channel_id(driver) != cid:
                raise RuntimeError("studio_export_blocked:edit_page_channel_mismatch")

            clicked_menu = driver.execute_script(
                """
                const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                const btn = [...document.querySelectorAll('ytcp-button#overflow-menu-button, ytcp-icon-button#overflow-menu-button, [aria-label*="Options"], [aria-label*="More actions"]')]
                    .find(vis);
                if (!btn) return false;
                (btn.querySelector('button') || btn).click();
                return true;
                """
            )
            if not clicked_menu:
                raise RuntimeError("studio_export_blocked:overflow_menu_missing")
            sleep_fn(0.8)
            clicked_dl = driver.execute_script(
                """
                const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                const item = [...document.querySelectorAll('tp-yt-paper-item, ytcp-text-menu-item, [role="menuitem"]')]
                    .find(el => vis(el) && (el.innerText || '').trim().toLowerCase() === 'download');
                if (!item) return false;
                item.click();
                return true;
                """
            )
            if not clicked_dl:
                raise RuntimeError("studio_export_blocked:download_menuitem_unavailable")

            deadline = time.monotonic() + max(10.0, float(timeout_sec))
            completed_file: Optional[Path] = None
            while time.monotonic() < deadline:
                if callable(should_stop) and should_stop():
                    raise RuntimeError("studio_export_aborted:should_stop")
                sleep_fn(2.0)
                partials = list(dl_dir.glob("*.crdownload")) + list(dl_dir.glob("*.tmp"))
                mp4s = [f for f in dl_dir.glob("*.mp4") if f.is_file() and f.stat().st_size > 0]
                if mp4s and not partials:
                    completed_file = max(mp4s, key=lambda f: f.stat().st_size)
                    break
            if completed_file is None:
                raise RuntimeError(f"studio_export_timeout:{vid}")

            shutil.move(str(completed_file), str(dst_mp4))

        probe = probe_media_artifact(dst_mp4)
        v_info = probe.get("video") or {}
        w, h = int(v_info.get("width") or 0), int(v_info.get("height") or 0)
        return {
            "video_id": vid,
            "channel_id": cid,
            "title": vid,
            "media_path": str(dst_mp4),
            "sha256": probe["sha256"],
            "duration_sec": probe["container_duration_sec"],
            "width": w,
            "height": h,
            "orientation": "portrait" if h > w else "landscape",
            "caption_path": None,
            "export_source": "youtube_studio_creator_download",
        }
    finally:
        if driver is not None:
            try:
                driver.get(f"https://studio.youtube.com/channel/{cid}/videos/short")
                sleep_fn(2.0)
            except Exception:
                pass
        if lease is not None and hasattr(command_queue, "finish_studio_handoff"):
            try:
                command_queue.finish_studio_handoff(lease, catalog_verified=True)
            except Exception:
                pass
        if owns_driver and driver is not None:
            try:
                driver.service.stop()
            except Exception:
                pass
