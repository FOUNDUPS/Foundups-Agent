"""Fail-closed YouTube Studio DOM uploader for Brand-Account channels.

Coordinates browser attachment, Brand-Account identity verification,
sanctioned resident DAEmon handoff leases, SHA-256 duplicate/unknown ledgers,
and YouTube Studio upload wizard execution.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
import time
from typing import Any, Callable, Dict, Optional

from . import channel_config
from .channel_config import (
    CHROME_PORT,
    EDGE_PORT,
    configured_audience,
    get_channel_config,
)
from .studio_upload_guard import (
    DEFAULT_LEDGER_PATH,
    VIDEO_ID_RE,
    StudioDomUploadResult,
    StudioUploadBlocked,
    StudioUploadDuplicateBlocked,
    StudioUploadError,
    StudioUploadLedger,
    StudioUploadOutcomeUnknown,
    StudioUploadValidationError,
    compute_stable_file_sha256,
    validate_studio_upload_request as _validate_request,
)
from .studio_upload_wizard import (
    align_brand_account_fallback,
    complete_upload_wizard_and_verify,
    open_upload_file_input,
    read_native_channel_id,
)
from .video_policy import require_public_gate

logger = logging.getLogger(__name__)

__all__ = [
    "StudioDomUploadResult",
    "StudioUploadBlocked",
    "StudioUploadDuplicateBlocked",
    "StudioUploadError",
    "StudioUploadLedger",
    "StudioUploadOutcomeUnknown",
    "StudioUploadValidationError",
    "compute_stable_file_sha256",
    "upload_video_via_studio_dom",
    "validate_studio_upload_request",
]


def validate_studio_upload_request(**kwargs: Any) -> Dict[str, Any]:
    """Delegate validation while honoring module-level monkeypatches."""
    return _validate_request(
        get_channel_config_fn=get_channel_config,
        configured_audience_fn=configured_audience,
        **kwargs,
    )


def _browser_for_port(port: int) -> str:
    if port == CHROME_PORT:
        return "chrome"
    if port == EDGE_PORT:
        return "edge"
    raise StudioUploadBlocked(f"unsupported_browser_port:{port}")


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


def upload_video_via_studio_dom(
    *,
    channel_key: str,
    video_path: str | Path,
    title: str,
    description: str,
    made_for_kids: bool = False,
    visibility: str = "unlisted",
    content_type: str = "upload",
    allow_public: bool = False,
    lease_anchor_video_id: str = "RDJkIGTIxVc",
    release_dae_lease: bool = True,
    upload_timeout_sec: float = 900.0,
    ledger_path: Optional[Path] = None,
    driver_factory: Optional[Callable[[str], Any]] = None,
    page_targets_fn: Optional[Callable[[int], list[dict]]] = None,
    confirm_channel_fn: Optional[Callable[..., Any]] = None,
    command_queue: Optional[Any] = None,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> StudioDomUploadResult:
    """Upload a local video via YouTube Studio DOM with Brand-Account & DAE safety."""
    req = validate_studio_upload_request(
        channel_key=channel_key,
        video_path=video_path,
        title=title,
        description=description,
        made_for_kids=made_for_kids,
        visibility=visibility,
        content_type=content_type,
        allow_public=allow_public,
    )
    if not VIDEO_ID_RE.fullmatch(lease_anchor_video_id):
        raise StudioUploadValidationError("invalid_lease_anchor_video_id")
    require_public_gate()

    channel_id, sha256 = req["channel_id"], req["sha256"]
    ledger = StudioUploadLedger(ledger_path or DEFAULT_LEDGER_PATH)
    ledger.assert_not_claimed(channel_id, sha256)

    port = int(req["config"].get("preferred_port") or CHROME_PORT)
    browser = _browser_for_port(port)

    if page_targets_fn is None:
        from modules.infrastructure.foundups_selenium.src.youtube_verification import (
            VerificationGate,
            _auth_page,
            _page_targets,
        )

        if VerificationGate(port)._path().exists():
            raise StudioUploadBlocked("verification_gate_active")
        pages = [p for p in _page_targets(port) if p.get("type") == "page"]
        if any(_auth_page(str(p.get("url") or "")) for p in pages):
            raise StudioUploadBlocked("google_auth_challenge_open")
    else:
        pages = [p for p in page_targets_fn(port) if p.get("type") == "page"]

    studio_pages = [p for p in pages if str(p.get("url") or "").startswith("https://studio.youtube.com/")]
    if len(studio_pages) != 1 or not studio_pages[0].get("id"):
        raise StudioUploadBlocked(f"studio_tab_count_invalid:{len(studio_pages)}")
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
                raise StudioUploadBlocked("studio_handoff_owned_by_other")
            lease = existing_lease
        else:
            lease = command_queue.pause_studio(
                browser, channel_id, lease_anchor_video_id, handle, reason="operator_edit"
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
        raise StudioUploadBlocked("browser_attach_failed")

    started_transfer = False
    observed_video_id: Optional[str] = None
    lease_released = not has_handoff_api
    try:
        if driver.current_window_handle != handle:
            driver.switch_to.window(handle)
        if owns_driver:
            from modules.communication.livechat.src.ooda_activity_signal import (
                dismiss_passive_studio_promo_dialogs,
            )

            dismiss_passive_studio_promo_dialogs(driver)

        align_fn = confirm_channel_fn or getattr(channel_config, "confirm_index_catalog_channel", None)
        reasons: list[str] = []
        aligned = False
        if callable(align_fn):
            aligned = bool(
                asyncio.run(
                    align_fn(
                        driver,
                        channel_id,
                        "upload",
                        handle,
                        on_blocked=reasons.append,
                        role="shorts",
                    )
                )
            )
        if not aligned and confirm_channel_fn is None and set(reasons) <= {"studio_source_unverified"}:
            aligned = align_brand_account_fallback(
                driver, channel_id, str(req["config"].get("handle") or ""), "upload", sleep_fn
            )
        if aligned is not True:
            raise StudioUploadBlocked(f"channel_alignment_failed:{','.join(reasons) or 'blocked'}")

        native_id = read_native_channel_id(driver)
        if native_id != channel_id:
            raise StudioUploadBlocked(f"native_channel_mismatch:{native_id}!={channel_id}")

        file_input = open_upload_file_input(driver, sleep_fn)
        native_before_send = read_native_channel_id(driver)
        if native_before_send != channel_id:
            raise StudioUploadBlocked(f"native_channel_changed_before_upload:{native_before_send}")

        ledger.claim_in_progress(
            channel_key=req["channel_key"],
            channel_id=channel_id,
            sha256=sha256,
            video_path=req["video_path"],
            title=req["title"],
            visibility=req["visibility"],
            content_type=req["content_type"],
        )
        started_transfer = True
        file_input.send_keys(str(req["video_path"]))
        logger.info("[STUDIO-UPLOAD] File transfer initiated for %s (%s)", req["video_path"].name, channel_id)

        def _remember_vid(vid: str) -> None:
            nonlocal observed_video_id
            observed_video_id = vid

        verified_video_id = complete_upload_wizard_and_verify(
            driver=driver,
            req=req,
            ledger=ledger,
            upload_timeout_sec=upload_timeout_sec,
            sleep_fn=sleep_fn,
            on_video_id=_remember_vid,
        )
        observed_video_id = verified_video_id

        ledger.update(
            channel_id,
            sha256,
            status="verified",
            video_id=verified_video_id,
            catalog_readback_verified=True,
        )

        if release_dae_lease and has_handoff_api and lease is not None:
            driver.get(f"https://studio.youtube.com/channel/{channel_id}/videos/short")
            for _ in range(30):
                sleep_fn(0.5)
                if _is_clean_shorts_catalog(driver, handle, channel_id):
                    lease_released = bool(
                        command_queue.finish_studio_handoff(lease, catalog_verified=True)
                    )
                    break

        return StudioDomUploadResult(
            video_id=verified_video_id,
            channel_key=req["channel_key"],
            channel_id=channel_id,
            visibility=req["visibility"],
            content_type=req["content_type"],
            artifact_sha256=sha256,
            watch_url=f"https://www.youtube.com/watch?v={verified_video_id}",
            studio_edit_url=f"https://studio.youtube.com/video/{verified_video_id}/edit",
            catalog_readback_verified=True,
            dae_lease_released=lease_released,
        )
    except Exception as exc:
        if started_transfer:
            ledger.update(
                channel_id,
                sha256,
                status="unknown",
                video_id=observed_video_id,
                error=f"{type(exc).__name__}:{exc}",
            )
            if isinstance(exc, StudioUploadOutcomeUnknown):
                raise
            raise StudioUploadOutcomeUnknown(
                f"upload_started_outcome_unknown:{observed_video_id or 'no_id'}:{exc}"
            ) from exc
        if acquired_own_lease and has_handoff_api and lease is not None:
            try:
                active_cid = read_native_channel_id(driver) or channel_id
                driver.get(f"https://studio.youtube.com/channel/{active_cid}/videos/short")
                for _ in range(16):
                    sleep_fn(0.5)
                    if _is_clean_shorts_catalog(driver, handle, active_cid):
                        command_queue.finish_studio_handoff(lease, catalog_verified=True)
                        break
            except Exception:
                pass
        raise
    finally:
        if owns_driver and driver is not None:
            try:
                driver.service.stop()
            except Exception:
                pass
