# -*- coding: utf-8 -*-
"""Fail-closed YouTube Studio DOM Video Upload & Short Scheduler Adapter (S11).

Wraps ``YouTubeShortsScheduler(..., content_type=content_type).run_scheduling_cycle(..., video_ids=...)``
with sanctioned ``OperatorCommandQueue.pause_studio`` browser handoff leases, Brand-Account
``CHANNEL_ID`` alignment, bounded calendar-lock retry, independent saved-slot readback, and
``memory/video_index`` schedule weaving so newly uploaded ``0102`` mashup Video Uploads appear
immediately in YouTube Studio ``Content -> Videos -> Scheduled`` for ``012`` inspection.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import logging
from pathlib import Path
import time
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import channel_config
from .channel_config import CHROME_PORT, EDGE_PORT, get_channel_config
from .dom_automation import YouTubeStudioDOM
from .index_weave import update_index_after_schedule
from .scheduler import YouTubeShortsScheduler
from .studio_upload_guard import VIDEO_ID_RE
from .studio_upload_wizard import (
    align_brand_account_fallback,
    finalize_draft_video_to_unlisted_if_needed,
    read_native_channel_id,
)
from .video_policy import require_public_gate

logger = logging.getLogger(__name__)


class StudioScheduleError(RuntimeError):
    """Studio DOM targeted video scheduling or saved-slot readback failed."""


class StudioScheduleBlocked(StudioScheduleError):
    """Fail-closed browser, auth, lease, channel identity, or calendar refusal."""


@dataclass(frozen=True)
class StudioDomScheduleResult:
    """Verified receipt from targeted YouTube Studio DOM video scheduling."""

    channel_key: str
    channel_id: str
    content_type: str
    status: str
    saved_state_verified: bool
    scheduled: Tuple[Dict[str, Any], ...]
    dae_lease_released: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.saved_state_verified,
            "channel_key": self.channel_key,
            "channel_id": self.channel_id,
            "content_type": self.content_type,
            "status": self.status,
            "saved_state_verified": self.saved_state_verified,
            "scheduled": [dict(row) for row in self.scheduled],
            "dae_lease_released": self.dae_lease_released,
        }


__all__ = [
    "StudioDomScheduleResult",
    "StudioScheduleBlocked",
    "StudioScheduleError",
    "schedule_video_via_studio_dom",
]


def _browser_for_port(port: int) -> str:
    if port == CHROME_PORT:
        return "chrome"
    if port == EDGE_PORT:
        return "edge"
    raise StudioScheduleBlocked(f"unsupported_browser_port:{port}")


def _normalize_video_ids(video_ids: str | Sequence[str]) -> List[str]:
    raw_items = [video_ids] if isinstance(video_ids, str) else list(video_ids or ())
    out: List[str] = []
    for item in raw_items:
        vid = str(item or "").strip()
        if not VIDEO_ID_RE.fullmatch(vid):
            raise ValueError(f"invalid_video_id:{item!r}")
        if vid not in out:
            out.append(vid)
    if not out:
        raise ValueError("schedule_requires_video_ids")
    return out


def _is_clean_shorts_catalog(driver: Any, handle: str, channel_id: str) -> bool:
    studio_src = getattr(channel_config, "_studio_source", None)
    if callable(studio_src):
        src = studio_src(driver, handle, [channel_id])
        return bool(src and src[0] == channel_id and src[2] == "catalog")
    return bool(
        driver.current_window_handle == handle
        and read_native_channel_id(driver) == channel_id
        and str(driver.current_url or "").startswith(
            f"https://studio.youtube.com/channel/{channel_id}/videos/short"
        )
    )


def _preapply_scheduled_filter_for_cycle(
    driver: Any,
    dom: Any,
    channel_id: str,
    content_type: str,
    sleep_fn: Callable[[float], None],
    *,
    skip_nav: bool = False,
) -> bool:
    """Apply Studio ``Filter -> Visibility -> Has schedule -> Apply`` on ``/videos/{content_type}``."""
    if not hasattr(driver, "execute_script"):
        return False
    base_url = f"https://studio.youtube.com/channel/{channel_id}/videos/{content_type}"
    cur_url = str(getattr(driver, "current_url", "") or "")
    if not skip_nav and not cur_url.startswith(base_url):
        driver.get(base_url)
        sleep_fn(4.0)
    clicked_inp = driver.execute_script(
        """
        const inp = document.querySelector('ytcp-chip-bar input#text-input, input[placeholder="Filter"]');
        if (!inp) return false;
        inp.click();
        return true;
        """
    )
    if not clicked_inp:
        return False
    sleep_fn(0.8)
    clicked_vis = driver.execute_script(
        """
        const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
        const item = [...document.querySelectorAll('tp-yt-paper-item, [role="menuitem"], [role="option"]')]
            .find(e => vis(e) && (e.innerText || '').trim().toLowerCase() === 'visibility');
        if (!item) return false;
        item.click();
        return true;
        """
    )
    if not clicked_vis:
        return False
    sleep_fn(0.8)
    clicked_sched = driver.execute_script(
        """
        const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
        const lbl = [...document.querySelectorAll('ytcp-filter-dialog label, tp-yt-paper-dialog label, label')]
            .find(e => vis(e) && (e.innerText || '').trim().toLowerCase() === 'has schedule');
        if (!lbl) return false;
        lbl.click();
        return true;
        """
    )
    if not clicked_sched:
        return False
    sleep_fn(0.5)
    driver.execute_script(
        """
        const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
        const btn = [...document.querySelectorAll('ytcp-filter-dialog ytcp-button#apply-button, tp-yt-paper-dialog ytcp-button#apply-button, ytcp-button')]
            .find(e => vis(e) && (e.innerText || '').trim().toLowerCase() === 'apply');
        if (btn) (btn.querySelector('button') || btn).click();
        """
    )
    for _ in range(12):
        sleep_fn(0.5)
        settled = driver.execute_script(
            """
            const loading = document.querySelector('tp-yt-paper-progress:not([hidden]), ytcp-animatable[loading]');
            if (loading && loading.getClientRects && loading.getClientRects().length) return false;
            const rows = [...document.querySelectorAll('ytcp-video-row')];
            if (!rows.length) return !!document.querySelector('ytcp-video-section-content');
            return rows.every(r => {
                const cell = r.querySelector('div.tablecell-visibility');
                const txt = ((cell && cell.innerText) || '').trim().toLowerCase();
                return !txt || txt.includes('scheduled');
            });
            """
        )
        if not isinstance(settled, bool) or settled:
            break
    sleep_fn(1.0)
    return True


def _release_lease_to_shorts(
    driver: Any,
    handle: str,
    channel_id: str,
    command_queue: Any,
    lease: Optional[Dict[str, Any]],
    has_handoff_api: bool,
    release_dae_lease: bool,
    sleep_fn: Callable[[float], None],
) -> bool:
    if not (release_dae_lease and has_handoff_api and lease is not None):
        return not has_handoff_api
    driver.get(f"https://studio.youtube.com/channel/{channel_id}/videos/short")
    for _ in range(30):
        sleep_fn(0.5)
        if _is_clean_shorts_catalog(driver, handle, channel_id):
            return bool(command_queue.finish_studio_handoff(lease, catalog_verified=True))
    return False


def schedule_video_via_studio_dom(
    *,
    channel_key: str,
    video_ids: str | Sequence[str],
    content_type: str = "upload",
    update_metadata: bool = False,
    dry_run: bool = False,
    tracker_storage_dir: Optional[Path] = None,
    release_dae_lease: bool = True,
    lock_wait_sec: float = 30.0,
    driver_factory: Optional[Callable[[str], Any]] = None,
    page_targets_fn: Optional[Callable[[int], list[dict]]] = None,
    confirm_channel_fn: Optional[Callable[..., Any]] = None,
    command_queue: Optional[Any] = None,
    scheduler_factory: Optional[Callable[..., Any]] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> StudioDomScheduleResult:
    """Schedule exact ``video_ids`` via ``YouTubeShortsScheduler`` under a sanctioned Studio lease."""
    norm_key = str(channel_key or "").strip().lower()
    if content_type not in {"short", "upload"}:
        raise ValueError(f"unsupported_content_type:{content_type}")
    clean_ids = _normalize_video_ids(video_ids)
    cfg = get_channel_config(norm_key)
    if not isinstance(cfg, dict) or not cfg.get("id"):
        raise ValueError(f"unknown_channel_key:{channel_key}")
    if not dry_run:
        require_public_gate()

    channel_id = str(cfg["id"])
    port = int(cfg.get("preferred_port") or CHROME_PORT)
    browser = _browser_for_port(port)

    if page_targets_fn is None:
        from modules.infrastructure.foundups_selenium.src.youtube_verification import (
            VerificationGate,
            _auth_page,
            _page_targets,
        )

        if VerificationGate(port)._path().exists():
            raise StudioScheduleBlocked("verification_gate_active")
        pages = [p for p in _page_targets(port) if p.get("type") == "page"]
        if any(_auth_page(str(p.get("url") or "")) for p in pages):
            raise StudioScheduleBlocked("google_auth_challenge_open")
    else:
        pages = [p for p in page_targets_fn(port) if p.get("type") == "page"]

    studio_pages = [p for p in pages if str(p.get("url") or "").startswith("https://studio.youtube.com/")]
    if len(studio_pages) != 1 or not studio_pages[0].get("id"):
        raise StudioScheduleBlocked(f"studio_tab_count_invalid:{len(studio_pages)}")
    handle = str(studio_pages[0]["id"])

    if command_queue is None:
        from modules.communication.livechat.src.operator_command_queue import (
            OperatorCommandQueue,
        )

        command_queue = OperatorCommandQueue(None)

    lease: Optional[Dict[str, Any]] = None
    acquired_own_lease = False
    has_handoff_api = hasattr(command_queue, "studio_handoff") and hasattr(command_queue, "pause_studio")
    if has_handoff_api:
        existing_lease = command_queue.studio_handoff(browser)
        if existing_lease is not None:
            if (
                existing_lease.get("channel_id") != channel_id
                or existing_lease.get("handle") != handle
                or existing_lease.get("reason") != "operator_edit"
            ):
                raise StudioScheduleBlocked("studio_handoff_owned_by_other")
            lease = existing_lease
        else:
            lease = command_queue.pause_studio(
                browser, channel_id, clean_ids[0], handle, reason="operator_edit"
            )
            acquired_own_lease = lease is not None

    owns_driver = False
    if driver_factory is None:
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
            connect_chrome_with_retry,
            connect_edge_with_retry,
        )

        connect_fn = connect_chrome_with_retry if browser == "chrome" else connect_edge_with_retry
        driver = connect_fn(max_retries=2, relaunch_on_fail=False)
        owns_driver = True
    else:
        driver = driver_factory(browser)
    if driver is None:
        raise StudioScheduleBlocked("browser_attach_failed")

    entered_scheduler_cycle = False
    try:
        if driver.current_window_handle != handle:
            driver.switch_to.window(handle)
        if owns_driver:
            from modules.communication.livechat.src.ooda_activity_signal import (
                dismiss_passive_studio_promo_dialogs,
            )

            dismiss_passive_studio_promo_dialogs(driver)

        if read_native_channel_id(driver) != channel_id:
            align_fn = confirm_channel_fn or getattr(channel_config, "confirm_index_catalog_channel", None)
            reasons: List[str] = []
            aligned = False
            if callable(align_fn):
                aligned = bool(
                    asyncio.run(
                        align_fn(driver, channel_id, content_type, handle, on_blocked=reasons.append, role="shorts")
                    )
                )
            if not aligned and confirm_channel_fn is None and set(reasons) <= {"studio_source_unverified"}:
                aligned = align_brand_account_fallback(
                    driver, channel_id, str(cfg.get("handle") or ""), content_type, sleep_fn
                )
            if aligned is not True:
                raise StudioScheduleBlocked(f"channel_alignment_failed:{','.join(reasons) or 'blocked'}")

        if read_native_channel_id(driver) != channel_id:
            raise StudioScheduleBlocked(f"native_channel_mismatch:{read_native_channel_id(driver)}!={channel_id}")

        if not dry_run:
            for vid in clean_ids:
                finalize_draft_video_to_unlisted_if_needed(driver, channel_id, vid, sleep_fn)

        sched_cls = scheduler_factory or YouTubeShortsScheduler
        scheduler = sched_cls(
            norm_key,
            storage_dir=tracker_storage_dir,
            dry_run=dry_run,
            content_type=content_type,
        )
        scheduler.driver = driver
        if getattr(scheduler, "dom", None) is None:
            scheduler.dom = YouTubeStudioDOM(driver, capture_diagnostics=not dry_run)

        orig_verify_filter = getattr(scheduler.dom, "verify_visibility_filter", None)
        if not dry_run and callable(orig_verify_filter):
            def _verify_or_apply_has_schedule(vis: str = "UNLISTED") -> bool:
                if orig_verify_filter(vis):
                    return True
                if str(vis or "").upper() == "SCHEDULED":
                    _preapply_scheduled_filter_for_cycle(
                        driver, scheduler.dom, channel_id, content_type, sleep_fn, skip_nav=True
                    )
                    return bool(orig_verify_filter(vis))
                return False

            scheduler.dom.verify_visibility_filter = _verify_or_apply_has_schedule

        deadline = time.monotonic() + max(0.5, float(lock_wait_sec))
        cycle_res: Optional[Dict[str, Any]] = None
        while True:
            try:
                entered_scheduler_cycle = True
                cycle_res = asyncio.run(
                    scheduler.run_scheduling_cycle(
                        max_videos=len(clean_ids),
                        update_metadata=update_metadata,
                        video_ids=list(clean_ids),
                    )
                )
                break
            except TimeoutError as lock_exc:
                entered_scheduler_cycle = False
                msg = str(lock_exc)
                if ("scheduling_channel_busy" in msg or "runtime_operation_lock_timeout" in msg) and time.monotonic() < deadline:
                    sleep_fn(0.75)
                    continue
                raise StudioScheduleBlocked(f"calendar_lock_busy:{lock_exc}") from lock_exc

        if not isinstance(cycle_res, dict):
            raise StudioScheduleError("scheduler_returned_invalid_receipt")

        scheduled_rows = tuple(
            dict(r) for r in (cycle_res.get("scheduled") or ()) if isinstance(r, dict) and r.get("video_id")
        )
        verified = bool(
            cycle_res.get("saved_state_verified") is True
            or (dry_run and cycle_res.get("batch_complete") is True and len(scheduled_rows) == len(clean_ids))
        )
        if not verified:
            hold_editor = bool(cycle_res.get("editor_hold") or cycle_res.get("submitted_ids"))
            if not hold_editor:
                _release_lease_to_shorts(
                    driver, handle, channel_id, command_queue, lease, has_handoff_api, release_dae_lease, sleep_fn
                )
            err_detail = cycle_res.get("hold_reason") or cycle_res.get("reason") or cycle_res.get("errors") or cycle_res.get("status")
            raise StudioScheduleError(f"studio_schedule_unverified:{err_detail}")

        if not dry_run:
            for row in scheduled_rows:
                try:
                    update_index_after_schedule(
                        channel_key=norm_key,
                        video_id=str(row["video_id"]),
                        scheduled_date=str(row.get("date") or ""),
                        scheduled_time=str(row.get("time") or ""),
                    )
                except Exception as idx_exc:
                    logger.debug("[STUDIO-SCHED] Index schedule weave skipped for %s: %s", row.get("video_id"), idx_exc)

        lease_released = _release_lease_to_shorts(
            driver, handle, channel_id, command_queue, lease, has_handoff_api, release_dae_lease, sleep_fn
        )
        return StudioDomScheduleResult(
            channel_key=norm_key,
            channel_id=channel_id,
            content_type=content_type,
            status=str(cycle_res.get("status") or ("preview" if dry_run else "verified")),
            saved_state_verified=True,
            scheduled=scheduled_rows,
            dae_lease_released=lease_released,
        )
    except Exception:
        if not entered_scheduler_cycle and (acquired_own_lease or release_dae_lease) and has_handoff_api and lease is not None:
            try:
                active_cid = read_native_channel_id(driver) or channel_id
                _release_lease_to_shorts(
                    driver, handle, active_cid, command_queue, lease, has_handoff_api, release_dae_lease, sleep_fn
                )
            except Exception:
                pass
        raise
    finally:
        if owns_driver and driver is not None:
            try:
                driver.service.stop()
            except Exception:
                pass
