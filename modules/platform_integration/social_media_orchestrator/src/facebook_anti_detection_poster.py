# -*- coding: utf-8 -*-
"""Facebook Anti-Detection & Graph Page Poster with 012 Digital Twin HumanBehavior (S11).

Supports two non-destructive transports:
1. Meta Graph Page API (``/{page_id}/feed``) when ``FACEBOOK_PAGE_ID_<KEY>`` and
   ``FACEBOOK_PAGE_TOKEN_<KEY>`` (or ``FACEBOOK_PAGE_ACCESS_TOKEN``) are configured.
2. Tab-isolated Selenium browser posting using ``HumanBehavior`` (Bezier curve mouse paths,
   012 burst-cadence typing, and natural preview-card dwell pauses) inside a temporary tab
   that closes cleanly and restores the original browser tab (never hijacking YouTube Studio).
"""

from __future__ import annotations

from contextlib import contextmanager
import json
import logging
import os
import time
from typing import Any, Callable, Dict, Iterator, Optional
import urllib.error
import urllib.parse
import urllib.request

from modules.infrastructure.foundups_selenium.src.human_behavior import (
    HumanBehavior,
    get_human_behavior,
)

logger = logging.getLogger(__name__)
GRAPH_API_VERSION = "v21.0"


@contextmanager
def isolated_browser_tab(driver: Any) -> Iterator[str]:
    """Open a temporary browser tab and guarantee restoration of the caller's original tab."""
    original_handle = driver.current_window_handle
    before_handles = set(driver.window_handles)
    temp_handle: Optional[str] = None
    try:
        switch_to = getattr(driver, "switch_to", None)
        if switch_to is not None and hasattr(switch_to, "new_window"):
            switch_to.new_window("tab")
            temp_handle = driver.current_window_handle
        else:
            driver.execute_script("window.open('about:blank', '_blank');")
            after = [h for h in driver.window_handles if h not in before_handles]
            if not after:
                raise RuntimeError("isolated_tab_open_failed")
            temp_handle = after[-1]
            driver.switch_to.window(temp_handle)
        yield temp_handle
    finally:
        if temp_handle is not None:
            try:
                if temp_handle in driver.window_handles and len(driver.window_handles) > 1:
                    driver.switch_to.window(temp_handle)
                    driver.close()
            except Exception:
                pass
        try:
            if original_handle in driver.window_handles:
                driver.switch_to.window(original_handle)
        except Exception:
            pass


def _type_with_012_human_cadence(
    driver: Any,
    human: HumanBehavior,
    element: Any,
    content: str,
    *,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> None:
    """Click composer with 012 Bezier motion and enter text (BMP via send_keys cadence, full Unicode commit)."""
    try:
        human.human_click(element)
    except Exception:
        element.click()
    sleep_fn(human.human_delay(0.35, 0.35))

    has_non_bmp = any(ord(ch) > 0xFFFF for ch in content)
    if not has_non_bmp and len(content) <= 420:
        idx = 0
        n = len(content)
        while idx < n:
            chunk = content[idx : min(n, idx + 3)]
            element.send_keys(chunk)
            idx += len(chunk)
            sleep_fn(human.human_delay(0.035, 0.35))
    else:
        driver.execute_script(
            """
            const el = arguments[0];
            const txt = arguments[1];
            el.focus();
            if ('value' in el && (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT')) {
                el.value = txt;
            } else {
                el.textContent = txt;
            }
            el.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertText', data: txt}));
            el.dispatchEvent(new Event('change', {bubbles: true}));
            """,
            element,
            content,
        )
    sleep_fn(human.human_delay(0.6, 0.35))


class AntiDetectionFacebook:
    """012 Digital Twin Facebook Page announcer (Graph API + tab-isolated HumanBehavior Selenium)."""

    def __init__(
        self,
        page_key: str = "foundups",
        *,
        driver: Optional[Any] = None,
        driver_factory: Optional[Callable[[], Any]] = None,
        urlopen_fn: Callable[..., Any] = urllib.request.urlopen,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.page_key = str(page_key or "foundups").strip().lower()
        self.driver = driver
        self._driver_factory = driver_factory
        self._urlopen = urlopen_fn
        self._sleep = sleep_fn

    def _resolve_graph_credentials(self) -> tuple[Optional[str], Optional[str]]:
        upper = self.page_key.upper()
        page_id = (
            os.getenv(f"FACEBOOK_PAGE_ID_{upper}")
            or os.getenv("FACEBOOK_PAGE_ID")
            or ""
        ).strip() or None
        token = (
            os.getenv(f"FACEBOOK_PAGE_TOKEN_{upper}")
            or os.getenv("FACEBOOK_PAGE_ACCESS_TOKEN")
            or ""
        ).strip() or None
        return (page_id, token)

    def _resolve_page_url(self) -> str:
        upper = self.page_key.upper()
        custom = (os.getenv(f"FACEBOOK_PAGE_URL_{upper}") or "").strip()
        if custom.startswith("https://www.facebook.com/"):
            return custom
        default_slugs = {
            "foundups": "FoundUps",
            "undaodu": "UnDaoDu",
            "move2japan": "Move2Japan",
            "antifafm": "antifaFM",
            "hornethunter": "HornetHunter",
        }
        slug = default_slugs.get(self.page_key, self.page_key)
        return f"https://www.facebook.com/{slug}"

    def post_via_graph_api(self, content: str, *, link_url: Optional[str] = None) -> Dict[str, Any]:
        """Publish to Facebook Page feed via official Meta Graph API when Page token is present."""
        page_id, token = self._resolve_graph_credentials()
        if not page_id or not token:
            return {"success": False, "status": "graph_credentials_unconfigured", "transport": "graph_api"}

        endpoint = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{urllib.parse.quote(page_id)}/feed"
        form: Dict[str, str] = {"message": content, "access_token": token}
        if link_url and link_url.startswith(("https://www.youtube.com/", "https://youtu.be/")):
            form["link"] = link_url
        payload = urllib.parse.urlencode(form).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            method="POST",
        )
        try:
            with self._urlopen(req, timeout=25) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw) if raw else {}
            post_id = str(parsed.get("id") or "").strip()
            if not post_id:
                return {"success": False, "status": "graph_missing_post_id", "transport": "graph_api"}
            return {
                "success": True,
                "status": "posted",
                "transport": "graph_api",
                "page_key": self.page_key,
                "post_id": post_id,
                "post_url": f"https://www.facebook.com/{post_id}",
            }
        except urllib.error.HTTPError as http_exc:
            return {
                "success": False,
                "status": f"graph_http_{http_exc.code}",
                "transport": "graph_api",
            }
        except Exception as exc:
            return {
                "success": False,
                "status": f"graph_error:{type(exc).__name__}",
                "transport": "graph_api",
            }

    def _obtain_driver(self) -> tuple[Optional[Any], bool]:
        if self.driver is not None:
            return (self.driver, False)
        if self._driver_factory is not None:
            return (self._driver_factory(), False)
        from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
            connect_chrome_with_retry,
        )

        drv = connect_chrome_with_retry(max_retries=1, relaunch_on_fail=False)
        return (drv, True)

    def post_via_browser_tab(self, content: str) -> Dict[str, Any]:
        """Publish to Facebook in a temporary tab with 012 HumanBehavior without disturbing other tabs."""
        driver, owns_service = self._obtain_driver()
        if driver is None:
            return {"success": False, "status": "browser_unavailable", "transport": "selenium_tab"}

        human = get_human_behavior(driver)
        page_url = self._resolve_page_url()
        try:
            with isolated_browser_tab(driver):
                driver.get(page_url)
                self._sleep(human.human_delay(2.8, 0.3))
                cur_url = str(driver.current_url or "").lower()
                auth_blocked = bool(
                    "/login" in cur_url
                    or "checkpoint" in cur_url
                    or driver.execute_script(
                        "return !!document.querySelector('input[name=\"email\"], input[name=\"pass\"], form#login_form');"
                    )
                )
                if auth_blocked:
                    return {
                        "success": False,
                        "status": "auth_required",
                        "transport": "selenium_tab",
                        "page_key": self.page_key,
                    }

                trigger = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const nodes = [...document.querySelectorAll('div[role="button"], span')];
                    for (const n of nodes) {
                        if (!vis(n)) continue;
                        const t = (n.innerText || n.textContent || '').trim().toLowerCase();
                        if (t.includes("what's on your mind") || t === 'create post' || t === 'write something...') {
                            return n.closest('div[role="button"]') || n;
                        }
                    }
                    return null;
                    """
                )
                if trigger is None:
                    return {
                        "success": False,
                        "status": "composer_trigger_not_found",
                        "transport": "selenium_tab",
                        "page_key": self.page_key,
                    }
                try:
                    human.human_click(trigger)
                except Exception:
                    driver.execute_script("arguments[0].click();", trigger)
                self._sleep(human.human_delay(1.8, 0.3))

                textbox = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const boxes = [...document.querySelectorAll(
                        'div[role="dialog"] div[role="textbox"][contenteditable="true"], div[role="textbox"][contenteditable="true"]'
                    )].filter(vis);
                    return boxes.length ? boxes[0] : null;
                    """
                )
                if textbox is None:
                    return {
                        "success": False,
                        "status": "composer_textbox_not_found",
                        "transport": "selenium_tab",
                        "page_key": self.page_key,
                    }

                _type_with_012_human_cadence(driver, human, textbox, content, sleep_fn=self._sleep)
                # Allow Facebook link preview card to hydrate before clicking Post
                self._sleep(human.human_delay(2.4, 0.3))

                post_btn = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const btns = [...document.querySelectorAll(
                        'div[role="dialog"] div[aria-label="Post"][role="button"], div[role="dialog"] div[aria-label="Publish"][role="button"], div[aria-label="Post"][role="button"]'
                    )].filter(el => vis(el) && el.getAttribute('aria-disabled') !== 'true');
                    return btns.length ? btns[0] : null;
                    """
                )
                if post_btn is None:
                    return {
                        "success": False,
                        "status": "post_button_unavailable",
                        "transport": "selenium_tab",
                        "page_key": self.page_key,
                    }
                try:
                    human.human_click(post_btn)
                except Exception:
                    driver.execute_script("arguments[0].click();", post_btn)
                self._sleep(human.human_delay(2.6, 0.3))
                return {
                    "success": True,
                    "status": "posted",
                    "transport": "selenium_tab",
                    "page_key": self.page_key,
                    "post_url": page_url,
                }
        finally:
            if owns_service and driver is not None:
                try:
                    driver.service.stop()
                except Exception:
                    pass

    def post_to_facebook(self, content: str, *, link_url: Optional[str] = None) -> Dict[str, Any]:
        """Try Meta Graph Page API when configured; otherwise use tab-isolated 012 Selenium composer."""
        graph_res = self.post_via_graph_api(content, link_url=link_url)
        if graph_res.get("success") or graph_res.get("status") != "graph_credentials_unconfigured":
            return graph_res
        return self.post_via_browser_tab(content)
