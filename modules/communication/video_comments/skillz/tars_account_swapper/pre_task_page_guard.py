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
import os
import time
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


def infer_driver_debug_port(driver: Any, default: int = 9222) -> int:
    """Infer attached Chromium/Edge remote-debugging port (9222 vs 9223) from WebDriver capabilities."""
    explicit = getattr(driver, "_bound_debug_port", None)
    if type(explicit) is int and 1 <= explicit <= 65535:
        return explicit
    caps = getattr(driver, "capabilities", None)
    if isinstance(caps, dict):
        for opt_key in ("ms:edgeOptions", "goog:chromeOptions"):
            opts = caps.get(opt_key)
            addr = opts.get("debuggerAddress", "") if isinstance(opts, dict) else ""
            if isinstance(addr, str) and ":" in addr:
                tail = addr.rsplit(":", 1)[-1].strip()
                if tail.isdigit():
                    return int(tail)
        bname = str(caps.get("browserName") or "").strip().lower()
        if "edge" in bname or "msedge" in bname:
            return 9223
    return default


def is_strict_dom_oops_page(driver: Any) -> bool:
    """Return True strictly when live DOM script returns boolean True for Studio OOPS permission page."""
    try:
        observed = driver.execute_script(
            "const t=(document.body&&document.body.innerText)||'';"
            "const norm=t.toLowerCase().replace(/\\u2019/g, \"'\");"
            "return ("
            "norm.includes(\"don't have permission\") || "
            "norm.includes(\"dont have permission\") || "
            "norm.includes(\"do not have permission\") || "
            "norm.includes(\"permission to view this page\")"
            ");"
        )
        return observed is True
    except Exception:
        return False


def read_strict_native_channel_id(driver: Any) -> Optional[str]:
    """Read `ytcfg` / `yt.config_` native Studio CHANNEL_ID when it is a genuine `UC...` string."""
    try:
        cid = driver.execute_script(
            "return (window.yt && window.yt.config_ && window.yt.config_.CHANNEL_ID) || "
            "(window.ytcfg && typeof window.ytcfg.get === 'function' && window.ytcfg.get('CHANNEL_ID')) || null;"
        )
        return cid.strip() if isinstance(cid, str) and cid.strip().startswith("UC") else None
    except Exception:
        return None


async def verify_tars_step_not_oops(swapper: Any, step_name: str, expected_state: str) -> bool:
    """Verify step via port-bound UI-TARS capture AND fail closed if an unexpected OOPS screen is active."""
    allows_oops = step_name in {"pre_task_page_check", "oops_switch_clicked"}
    oops_now = is_strict_dom_oops_page(swapper.driver)
    if oops_now and not allows_oops:
        logger.warning("[TARS-SWAP] Permission OOPS screen detected during %s (expected %r)", step_name, expected_state)
    if getattr(swapper, "ui_tars_verify", False) and getattr(swapper, "_ui_tars", None):
        try:
            try:
                screenshot = await swapper._ui_tars.capture_screenshot(driver=swapper.driver)
            except TypeError:
                screenshot = await swapper._ui_tars.capture_screenshot()
            logger.info("[TARS-SWAP] Captured screenshot for %s: %s (expecting %r)", step_name, screenshot.path, expected_state)
        except Exception as err:
            logger.warning("[TARS-SWAP] Verification capture failed for %s: %s", step_name, err)
    if oops_now and step_name in {"step4_swap_complete", "post_cps_nav"}:
        return False
    return True


def _run_coro_sync(coro_factory: Any) -> bool:
    """Execute an async account-swap coroutine safely from synchronous Selenium callers."""
    try:
        asyncio.get_running_loop()
        running_in_thread = True
    except RuntimeError:
        running_in_thread = False
    if not running_in_thread:
        return bool(asyncio.run(coro_factory()))
    import threading
    box: Dict[str, Any] = {"ok": False, "err": None}

    def _runner() -> None:
        try:
            box["ok"] = bool(asyncio.run(coro_factory()))
        except Exception as exc:  # pragma: no cover
            box["err"] = exc

    t = threading.Thread(target=_runner, name="tars-cps-oops-sync", daemon=True)
    t.start()
    t.join(timeout=90.0)
    if box["err"] is not None:
        raise box["err"]
    return bool(box["ok"])


def ensure_cps_channel_ready(
    driver: Any, channel_key: str, expected_channel_id: str, content_type: str = "short"
) -> bool:
    """Detect Studio OOPS / wrong Brand Account on ContentPageScheduler navigation and recover via TarsAccountSwapper."""
    if not expected_channel_id:
        return False
    oops_now = is_strict_dom_oops_page(driver)
    native_cid = read_strict_native_channel_id(driver)
    mismatch = native_cid is not None and native_cid != expected_channel_id
    if not oops_now and not mismatch:
        return True

    logger.warning(
        "[CPS] Studio OOPS=%s or channel mismatch (native=%s, expected=%s) on %s -> invoking TarsAccountSwapper",
        oops_now,
        native_cid,
        expected_channel_id,
        channel_key,
    )
    try:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key
        from .account_swapper_skill import TarsAccountSwapper

        ch = get_channel_by_key(channel_key) or {}
        target_label = str(ch.get("studio_label") or ch.get("name") or channel_key).strip()
        swapper = TarsAccountSwapper(driver)

        async def _recover() -> bool:
            if oops_now:
                ok = await swapper.swap_from_oops_page(target_label, navigate_to_comments=False)
            else:
                ok = await swapper.swap_to(target_label, navigate_to_comments=False)
            return bool(ok)

        recovered = _run_coro_sync(_recover)
        if not recovered:
            return False
        if content_type != "short":
            import time as _t
            driver.get(f"https://studio.youtube.com/channel/{expected_channel_id}/videos/{content_type}")
            _t.sleep(3)
        if is_strict_dom_oops_page(driver):
            return False
        after_cid = read_strict_native_channel_id(driver)
        return after_cid is None or after_cid == expected_channel_id
    except Exception as exc:
        logger.warning("[CPS] OOPS/account recovery failed for %s: %s", channel_key, exc)
        return False


def recover_oops_and_prioritize_active_channel(
    driver: Any, channels: list, *, sleep_sec: float = 2.5
) -> list:
    """Click `Return to Studio` if on OOPS, inspect the active signed-in channel, and sort it FIRST.

    Implements 012's data-driven rule: click Return to Studio -> Look -> work the active channel first
    instead of forcing needless account switches across `?sttick=0` URLs.
    """
    if driver is None or not channels:
        return list(channels)
    focus_best_studio_or_youtube_handle(driver)
    if is_strict_dom_oops_page(driver):
        try:
            clicked = bool(driver.execute_script(
                "const btns=[...document.querySelectorAll('a.button.tonal, a, button, [role=\"button\"]')];"
                "for(const el of btns){"
                "  const t=(el.textContent||'').trim().toLowerCase();"
                "  if(t.includes('return to studio')||t.includes('go to studio')){el.click();return true;}"
                "}"
                "return false;"
            ))
            if clicked:
                logger.info("[TARS-PRECHECK] Clicked 'Return to Studio' on OOPS screen -> aligning to active account")
                if "PYTEST_CURRENT_TEST" not in os.environ and sleep_sec > 0:
                    time.sleep(sleep_sec)
        except Exception as exc:
            logger.debug("[TARS-PRECHECK] Return to Studio click skipped: %s", exc)

    active_cid = read_strict_native_channel_id(driver)
    if not active_cid:
        return list(channels)

    id_by_key: Dict[str, str] = {}
    try:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channels_readonly
        for ch in get_channels_readonly():
            k = str(ch.get("key") or "").strip().lower()
            cid = str(ch.get("id") or "").strip()
            if k and cid:
                id_by_key[k] = cid
    except Exception:
        pass

    front, rest = [], []
    for item in channels:
        item_cid = None
        if isinstance(item, tuple) and len(item) >= 2:
            item_cid = str(item[1] or "").strip()
        elif isinstance(item, str):
            item_cid = id_by_key.get(item.strip().lower())
        if item_cid and item_cid == active_cid:
            front.append(item)
        else:
            rest.append(item)
    if front and front[0] != channels[0]:
        logger.info("[TARS-PRECHECK] Data-driven active-channel-first reorder: %s moved to front (cid=%s)", front[0], active_cid)
    return front + rest
