# -*- coding: utf-8 -*-
"""
Pre-Task Browser Page Inspection & Studio Alignment Guard for UI-TARS / TarsAccountSwapper.

Fixes Edge/Chrome startup off-domain defaults (e.g. `antigravity.com`, `ntp.msn.com`,
`edge://newtab`, `about:blank`) and Brand-Account mismatches (`"Oops! You don't have
permission to view this page."`) by inspecting the active browser tab BEFORE dispatching
any YouTube Studio channel task.

WSP Compliance: WSP 27 (Action -> Verify), WSP 50 (Pre-Action Verification), WSP 62 (<500 LOC), WSP 91.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)

STUDIO_ROOT_URL = "https://studio.youtube.com/"
_AUTH_HOST_SUFFIXES = ("accounts.google.com", "consent.youtube.com", "consent.google.com")
_STARTUP_SCHEMES = ("about", "edge", "chrome", "devtools", "data")


def is_google_auth_or_challenge_url(url: Optional[str]) -> bool:
    """Return True when URL is a Google Auth, Consent, or `/sorry` CAPTCHA challenge screen."""
    parsed = urlsplit(str(url or "").strip())
    host = (parsed.hostname or "").lower()
    path_low = (parsed.path or "").lower()
    if any(host == s or host.endswith("." + s) for s in _AUTH_HOST_SUFFIXES):
        return True
    return (host == "google.com" or host.endswith(".google.com")) and "/sorry" in path_low


def is_off_domain_or_startup_url(url: Optional[str]) -> bool:
    """Return True when URL is an off-domain startup/NTP tab rather than YouTube or Google Auth."""
    raw = str(url or "").strip()
    if not raw:
        return True
    parsed = urlsplit(raw)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    if scheme in _STARTUP_SCHEMES or not host:
        return True
    if is_google_auth_or_challenge_url(raw):
        return False
    if host == "youtube.com" or host.endswith(".youtube.com"):
        return False
    return True


def is_safe_studio_restore_url(url: Optional[str]) -> bool:
    """Return True only when an origin URL is a genuine `https://studio.youtube.com/...` page."""
    parsed = urlsplit(str(url or "").strip())
    return parsed.scheme == "https" and (parsed.hostname or "").lower() == "studio.youtube.com"


async def align_driver_startup_or_hold(driver: Any, *, label: str = "Edge", sleep_fn: Any = asyncio.sleep) -> bool:
    """Focus best Studio handle, align off-domain startup tab, and return False on Google Auth/challenge."""
    focus_best_studio_or_youtube_handle(driver)
    cur_url = str(getattr(driver, "current_url", "") or "").strip()
    if is_google_auth_or_challenge_url(cur_url):
        logger.warning("[ROTATE] [%s] Google auth/challenge page active — holding fail-closed for operator", label)
        return False
    if is_off_domain_or_startup_url(cur_url):
        logger.info("[ROTATE] [%s] Startup tab (%s) -> opening %s", label, cur_url[:72], STUDIO_ROOT_URL)
        await asyncio.to_thread(driver.get, STUDIO_ROOT_URL)
        await sleep_fn(3)
        if is_google_auth_or_challenge_url(getattr(driver, "current_url", "")):
            logger.warning("[ROTATE] [%s] Studio redirected to auth/challenge — holding fail-closed", label)
            return False
    return True


def focus_best_studio_or_youtube_handle(driver: Any) -> Optional[str]:
    """Focus the best existing `studio.youtube.com` (or `youtube.com`) tab without closing tabs.

    Edge 146+/159+ frequently pre-renders an internal `ntp.msn.com` or startup tab as `handles[0]`
    while YouTube Studio lives on `handles[1]`. Blindly keeping `handles[0]` and closing `handles[1:]`
    destroys the Studio session and leaves Selenium on the wrong page.
    """
    try:
        handles = list(getattr(driver, "window_handles", None) or [])
    except Exception:
        return None
    if len(handles) <= 1:
        return handles[0] if handles else None

    best_handle: Optional[str] = None
    best_score = -1
    for handle in handles:
        try:
            driver.switch_to.window(handle)
            cur_url = str(getattr(driver, "current_url", "") or "").strip()
        except Exception:
            continue
        host = (urlsplit(cur_url).hostname or "").lower()
        if host == "studio.youtube.com":
            score = 30
        elif host == "youtube.com" or host.endswith(".youtube.com"):
            score = 20
        elif not is_off_domain_or_startup_url(cur_url):
            score = 10
        else:
            score = 0
        if score > best_score:
            best_score = score
            best_handle = handle
            if score >= 30:
                break

    if best_handle is not None:
        try:
            driver.switch_to.window(best_handle)
            logger.info("[TARS-PRECHECK] Focused best browser handle (score=%d, url=%s)", best_score, getattr(driver, "current_url", ""))
        except Exception as err:
            logger.debug("[TARS-PRECHECK] Handle focus warning: %s", err)
    return best_handle


async def inspect_page_before_task(swapper: Any) -> Dict[str, Any]:
    """Inspect current browser URL, DOM permission state, and active channel before running a task."""
    driver = swapper.driver
    try:
        cur_url = str(getattr(driver, "current_url", "") or "").strip()
    except Exception:
        cur_url = ""
    parsed = urlsplit(cur_url)
    host = (parsed.hostname or "").lower()

    is_auth = is_google_auth_or_challenge_url(cur_url)
    is_oops = False
    if not is_auth and (host == "studio.youtube.com" or host.endswith(".youtube.com")):
        is_oops = bool(swapper._is_permission_error())

    native_id: Optional[str] = None
    detected_id: Optional[str] = None
    if not is_auth and not is_off_domain_or_startup_url(cur_url):
        native_id = await swapper._detect_current_channel_id(require_native=True)
        detected_id = native_id or await swapper._detect_current_channel_id(require_native=False)

    channel_name: Optional[str] = None
    if detected_id:
        for name, cfg in (swapper.CHANNELS or {}).items():
            if cfg.get("id") == detected_id:
                channel_name = name
                break

    if is_auth:
        page_class = "google_auth_or_challenge"
    elif is_oops:
        page_class = "oops_permission_error"
    elif host == "studio.youtube.com":
        page_class = "studio_ready"
    elif host == "youtube.com" or host.endswith(".youtube.com"):
        page_class = "youtube_web"
    else:
        page_class = "off_domain_startup"

    snapshot = {
        "url": cur_url,
        "hostname": host,
        "page_class": page_class,
        "is_oops": is_oops,
        "native_channel_id": native_id,
        "current_channel_id": detected_id,
        "current_channel_name": channel_name,
    }
    logger.info(
        "[TARS-PRECHECK] Page state before task: class=%s host=%s channel=%s (%s) oops=%s",
        page_class,
        host or "<none>",
        channel_name or "unknown",
        detected_id or "none",
        is_oops,
    )
    await swapper._verify_step(
        "pre_task_page_check",
        f"Pre-task browser inspection ({page_class}) on {host or 'startup_tab'}",
    )
    return snapshot


async def prepare_page_before_swap_or_task(
    swapper: Any, target: str, *, navigate_to_comments: bool = True
) -> Optional[bool]:
    """Align startup/off-domain or OOPS screens before dispatching a channel task.

    Returns:
      - `True` when target Studio surface is already verified and ready for the task;
      - `False` when blocked on an auth/challenge screen or failed OOPS recovery;
      - `None` when on a clean Studio/YouTube page signed into a different channel,
        indicating `swap_to` should execute its Avatar -> Switch Account picker sequence.
    """
    if target not in swapper.CHANNELS:
        return False
    target_id = swapper.CHANNELS[target]["id"]

    focus_best_studio_or_youtube_handle(swapper.driver)
    state = await inspect_page_before_task(swapper)

    if state["page_class"] == "google_auth_or_challenge":
        logger.warning("[TARS-PRECHECK] Auth/challenge page detected (%s) — holding for operator", state["hostname"])
        return False

    if await swapper._ensure_target_access(target, navigate_to_comments=navigate_to_comments):
        logger.info("[TARS-PRECHECK] Already on verified %s Studio surface", target)
        return True

    if state["page_class"] == "oops_permission_error":
        logger.info("[TARS-PRECHECK] Permission OOPS screen detected before %s task -> recovering", target)
        return await swapper.swap_from_oops_page(target, navigate_to_comments=navigate_to_comments)

    if state["page_class"] == "off_domain_startup":
        logger.info(
            "[TARS-PRECHECK] Off-domain startup tab (%s) detected before %s task -> opening channel-neutral %s",
            state["url"][:80] or "<blank>",
            target,
            STUDIO_ROOT_URL,
        )
        swapper.driver.get(STUDIO_ROOT_URL)
        await asyncio.sleep(3)
        state = await inspect_page_before_task(swapper)
        if state["page_class"] == "google_auth_or_challenge":
            return False
        if state["page_class"] == "oops_permission_error":
            return await swapper.swap_from_oops_page(target, navigate_to_comments=navigate_to_comments)
        if state["page_class"] == "studio_ready" and state["native_channel_id"] == target_id:
            await swapper._navigate_to_target_surface(target, navigate_to_comments)
        if await swapper._ensure_target_access(target, navigate_to_comments=navigate_to_comments):
            return True

    # If Studio is already signed into the target channel (e.g. Studio Dashboard), go straight to surface
    if state["page_class"] == "studio_ready" and state["native_channel_id"] == target_id:
        logger.info("[TARS-PRECHECK] Active Studio cookie already matches %s -> opening requested surface", target)
        await swapper._navigate_to_target_surface(target, navigate_to_comments)
        if await swapper._ensure_target_access(target, navigate_to_comments=navigate_to_comments):
            return True
        if swapper._is_permission_error():
            return await swapper.swap_from_oops_page(target, navigate_to_comments=navigate_to_comments)

    return None
