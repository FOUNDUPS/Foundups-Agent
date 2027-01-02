# -*- coding: utf-8 -*-
"""012 Human-Takeover Detector & UI-TARS Cooldown Trigger for YouTube Studio Browsers.

Detects when 012 (the human principal) manually takes over an isolated Studio browser
(Chrome `:9222` or Edge `:9223`) so the YouTube DAE yields control immediately and enters
a randomized `012_takeover` cooldown without yanking tabs, switching accounts, or clobbering
manual edits (while keeping passive LiveChat, Mind Games, Member Dossiers, and O2ing active).

Detection Layers (Defense-in-Depth, Zero False-Positive under Selenium):
  1. Trusted Hardware Input Sensor (`window.__yt012TakeoverSensor`):
     - Tracks real physical `pointerdown`, `keydown`, and `wheel` events (`event.isTrusted === true`)
       that occur outside DAE automation windows (`window.__ytDaeActingUntil`).
     - Synthetic `execute_script("el.click()")` calls have `isTrusted === false` and never trip it.
  2. Active Human Modal / Editable Focus Sensor:
     - Detects open `ytcp-settings-dialog` (e.g. `Settings -> Community moderation`), `ytcp-uploads-dialog`,
       focused editable `#textbox` / `textarea` with active human focus (`document.hasFocus() === true`),
       or manual URL divergence away from the last DAE-commanded URL.
  3. UI-TARS Visual Verification (`observe_012_takeover_visual`):
     - Captures viewport PNG via `UITarsBridge` and queries `ui-tars-1.5-7b` (`operator_takeover` crop)
       when available to confirm active manual Studio dialogs/menus.
  4. Cooldown & Switchboard Escalation:
     - Calls `get_012_pacer().trigger_012_takeover_cooldown(browser=..., reason=...)` (default 8-13 min
       randomized `012` cooldown, NOT bypassed by `live_override=True`) and emits `012_human_takeover`
       into `OrchestrationSwitchboard` for Auto-Researcher WRE learning.

WSP Compliance: WSP 3, WSP 48, WSP 62 (<500 LOC), WSP 73, WSP 77, WSP 91.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

_INSTALL_SENSOR_AND_READ_SCRIPT = r"""
const now = Date.now();
const quietWindowMs = Number(arguments[0] || 12000);
if (!window.__yt012TakeoverSensor) {
    const s = {
        installedAt: now,
        lastTrustedKeyTs: 0,
        lastTrustedClickTs: 0,
        lastTrustedWheelTs: 0,
        trustedEventCount: 0
    };
    const outsideDae = () => Date.now() > Number(window.__ytDaeActingUntil || 0);
    window.addEventListener('keydown', (ev) => {
        if (ev && ev.isTrusted === true && outsideDae()) {
            s.lastTrustedKeyTs = Date.now();
            s.trustedEventCount += 1;
        }
    }, {capture: true, passive: true});
    window.addEventListener('pointerdown', (ev) => {
        if (ev && ev.isTrusted === true && outsideDae()) {
            s.lastTrustedClickTs = Date.now();
            s.trustedEventCount += 1;
        }
    }, {capture: true, passive: true});
    window.addEventListener('wheel', (ev) => {
        if (ev && ev.isTrusted === true && outsideDae()) {
            s.lastTrustedWheelTs = Date.now();
            s.trustedEventCount += 1;
        }
    }, {capture: true, passive: true});
    window.__yt012TakeoverSensor = s;
}
const sensor = window.__yt012TakeoverSensor;
const lastInputTs = Math.max(
    Number(sensor.lastTrustedKeyTs || 0),
    Number(sensor.lastTrustedClickTs || 0),
    Number(sensor.lastTrustedWheelTs || 0)
);
const recentTrustedMs = lastInputTs > 0 ? (now - lastInputTs) : -1;
const hasFocus = typeof document.hasFocus === 'function' ? Boolean(document.hasFocus()) : false;
const active = document.activeElement;
const tag = active && active.tagName ? active.tagName.toLowerCase() : '';
const isEditableFocused = Boolean(
    hasFocus && active && (
        tag === 'textarea' ||
        (tag === 'input' && !['checkbox', 'radio', 'button', 'submit', 'hidden'].includes((active.type || '').toLowerCase())) ||
        active.isContentEditable === true ||
        (active.getAttribute && active.getAttribute('contenteditable') === 'true')
    )
);
const settingsOpen = Boolean(document.querySelector('ytcp-settings-dialog, ytcp-uploads-dialog[opened], ytcp-confirmation-dialog[opened]'));
return {
    now_ms: now,
    recent_trusted_ms: recentTrustedMs,
    recent_trusted_input: recentTrustedMs >= 0 && recentTrustedMs <= quietWindowMs,
    trusted_key_recent: sensor.lastTrustedKeyTs > 0 && (now - sensor.lastTrustedKeyTs) <= quietWindowMs,
    trusted_event_count: Number(sensor.trustedEventCount || 0),
    document_has_focus: hasFocus,
    editable_focused: isEditableFocused,
    manual_dialog_open: settingsOpen,
    url: window.location.href
};
"""


def takeover_detection_enabled() -> bool:
    if os.getenv("PYTHON_DOTENV_DISABLED") == "1":
        return False
    if "PYTEST_CURRENT_TEST" in os.environ and os.getenv("YT_012_TAKEOVER_DETECT_ENABLED", "").strip() == "":
        return False
    return os.getenv("YT_012_TAKEOVER_DETECT_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}


def mark_dae_automation_window(driver: Any, duration_ms: int = 2500) -> None:
    """Stamp `window.__ytDaeActingUntil` so DAE-initiated WebDriver actions are never misclassified as 012."""
    if driver is None:
        return
    try:
        driver.execute_script(
            "window.__ytDaeActingUntil = Date.now() + Number(arguments[0] || 2500);",
            max(250, int(duration_ms)),
        )
    except Exception:
        pass


def probe_012_browser_activity(driver: Any, *, recent_window_sec: float = 15.0) -> Dict[str, Any]:
    """Read DOM trusted-input sensor, manual modal state, and URL divergence without mutating page state."""
    if driver is None:
        return {"takeover_detected": False, "reason": "no_driver"}
    try:
        window_ms = max(1000, int(float(recent_window_sec) * 1000))
        obs = driver.execute_script(_INSTALL_SENSOR_AND_READ_SCRIPT, window_ms)
        if not isinstance(obs, dict):
            return {"takeover_detected": False, "reason": "sensor_unavailable"}
    except Exception as exc:
        return {"takeover_detected": False, "reason": f"probe_error:{type(exc).__name__}"}

    reasons = []
    if obs.get("recent_trusted_input") is True:
        reasons.append("trusted_human_input")
    if obs.get("manual_dialog_open") is True and not getattr(driver, "_dae_opened_dialog", False):
        reasons.append("manual_studio_dialog_open")
    if obs.get("editable_focused") is True and obs.get("trusted_key_recent") is True:
        reasons.append("manual_typing_in_editor")

    last_dae_url = getattr(driver, "_last_dae_url", None)
    cur_url = str(obs.get("url") or "")
    if (
        isinstance(last_dae_url, str)
        and last_dae_url
        and cur_url
        and obs.get("document_has_focus") is True
        and cur_url.split("?")[0].rstrip("/") != last_dae_url.split("?")[0].rstrip("/")
    ):
        reasons.append("manual_focused_navigation")

    return {
        "takeover_detected": bool(reasons),
        "reasons": reasons,
        "primary_reason": reasons[0] if reasons else "idle",
        "observation": obs,
    }


def record_dae_navigation(driver: Any, url: Optional[str] = None) -> None:
    """Record the URL last commanded by the DAE so manual 012 navigation can be distinguished."""
    if driver is None:
        return
    try:
        target = url if isinstance(url, str) and url else getattr(driver, "current_url", "")
        setattr(driver, "_last_dae_url", str(target or ""))
        mark_dae_automation_window(driver, 3000)
    except Exception:
        pass


async def detect_012_takeover_and_cooldown(
    driver: Any,
    *,
    browser: str = "chrome",
    ui_tars_bridge: Any = None,
    cooldown_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """Check if 012 is actively using `browser` (or already in takeover cooldown); if so, trigger/extend cooldown."""
    from modules.infrastructure.shared_utilities.delay_utils import get_012_pacer

    pacer = get_012_pacer()
    bkey = (browser or "chrome").strip().lower()
    active_cd, rem_sec, cd_reason = pacer.get_browser_takeover_cooldown(bkey)

    if not takeover_detection_enabled():
        if active_cd:
            return {"takeover": True, "browser": bkey, "remaining_sec": rem_sec, "reason": cd_reason}
        return {"takeover": False, "browser": bkey, "remaining_sec": 0.0, "reason": None}

    probe = probe_012_browser_activity(driver)
    visual_label = "not_checked"

    # Optional UI-TARS visual confirmation when DOM flags activity or when bridge is explicitly provided
    if ui_tars_bridge is not None and (probe.get("takeover_detected") or getattr(driver, "_force_tars_takeover_scan", False)):
        try:
            shot = await ui_tars_bridge.capture_screenshot(driver=driver)
            png_bytes = getattr(shot, "png_bytes", None)
            if not png_bytes and getattr(shot, "path", None) and os.path.isfile(shot.path):
                with open(shot.path, "rb") as fh:
                    png_bytes = fh.read()
            if png_bytes:
                from modules.infrastructure.foundups_vision.src.ui_tars_bridge import observe_012_takeover_visual
                visual_label = observe_012_takeover_visual(png_bytes)
                if visual_label == "operator_active_dialog" and not probe.get("takeover_detected"):
                    probe["takeover_detected"] = True
                    probe["reasons"] = ["ui_tars_operator_dialog"]
                    probe["primary_reason"] = "ui_tars_operator_dialog"
        except Exception as exc:
            logger.debug("[012-TAKEOVER] UI-TARS visual check skipped: %s", exc)

    if probe.get("takeover_detected"):
        reason = f"012_takeover:{probe.get('primary_reason') or 'human_input'}"
        receipt = pacer.trigger_012_takeover_cooldown(
            browser=bkey,
            reason=reason,
            duration_sec=cooldown_sec,
        )
        logger.warning(
            "[012-TAKEOVER] 🖐️ Detected 012 manual activity on %s (%s, visual=%s) -> yielding Studio DAE for %.1fm",
            bkey.upper(),
            ",".join(probe.get("reasons") or ()),
            visual_label,
            receipt["wait_sec"] / 60.0,
        )
        try:
            from modules.ai_intelligence.seo_optimizer.src.studio_surface_advisor import emit_dae_cube_signal
            emit_dae_cube_signal(
                "012_human_takeover",
                source_dae="ui_tars_012_detector",
                metadata={
                    "browser": bkey,
                    "reasons": probe.get("reasons") or [],
                    "visual": visual_label,
                    "cooldown_sec": round(receipt["wait_sec"], 1),
                },
            )
        except Exception:
            pass
        return {
            "takeover": True,
            "newly_triggered": True,
            "browser": bkey,
            "remaining_sec": receipt["wait_sec"],
            "reason": reason,
            "visual": visual_label,
        }

    if active_cd:
        return {
            "takeover": True,
            "newly_triggered": False,
            "browser": bkey,
            "remaining_sec": rem_sec,
            "reason": cd_reason,
            "visual": visual_label,
        }

    return {
        "takeover": False,
        "newly_triggered": False,
        "browser": bkey,
        "remaining_sec": 0.0,
        "reason": None,
        "visual": visual_label,
    }
