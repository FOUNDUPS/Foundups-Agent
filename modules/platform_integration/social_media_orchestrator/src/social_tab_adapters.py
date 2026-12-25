# -*- coding: utf-8 -*-
"""Non-hijacking Tab-Isolated LinkedIn & X/Twitter Adapters with 012 HumanBehavior (S11).

Repairs legacy ``AntiDetectionLinkedIn`` and ``AntiDetectionX`` defects without mutating
files sealed in ``scripts/reddog_backend_manifest.json``:
- **LinkedIn**: Honors per-call numeric ``company_id`` (``UnDaoDu = 68706058``,
  ``Move2Japan = 104834798``, ``FoundUps = 1263645``) and opens/closes an isolated
  temporary tab instead of closing extra tabs or hijacking YouTube Studio's active tab.
- **X / Twitter**: Avoids Python 3 binary ``open(..., 'wb', encoding='utf-8')`` crashes,
  prefers ``publish_verified_x`` when API credentials + ``expected_user_id`` are present,
  and falls back to a tab-isolated ``012`` ``HumanBehavior`` composer supporting all
  channel accounts (``@Foundups``, ``@GeozeAi``, ``@UnDaoDu``, ``@antifaFM``).
"""

from __future__ import annotations

import asyncio
import logging
import os
from pathlib import Path
import time
from typing import Any, Callable, Dict, Optional

from modules.infrastructure.foundups_selenium.src.human_behavior import (
    get_human_behavior,
)
from modules.platform_integration.x_twitter.src.verified_x_publisher import (
    publish_verified_x,
)

from .facebook_anti_detection_poster import (
    _type_with_012_human_cadence,
    isolated_browser_tab,
)

logger = logging.getLogger(__name__)
REPO_ROOT = Path(__file__).resolve().parents[4]


def _default_chrome_attach() -> tuple[Optional[Any], bool]:
    from modules.infrastructure.dependency_launcher.src.dae_dependencies import (
        connect_chrome_with_retry,
    )

    drv = connect_chrome_with_retry(max_retries=1, relaunch_on_fail=False)
    return (drv, True)


class TabIsolatedLinkedInPoster:
    """Tab-isolated LinkedIn Company Page poster using 012 HumanBehavior."""

    def __init__(
        self,
        *,
        driver: Optional[Any] = None,
        driver_factory: Optional[Callable[[], Any]] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.driver = driver
        self._driver_factory = driver_factory
        self._sleep = sleep_fn

    def _obtain_driver(self) -> tuple[Optional[Any], bool]:
        if self.driver is not None:
            return (self.driver, False)
        if self._driver_factory is not None:
            return (self._driver_factory(), False)
        return _default_chrome_attach()

    def post_to_company_page(self, content: str, company_id: str) -> Dict[str, Any]:
        clean_id = str(company_id or "").strip()
        if not clean_id.isdigit():
            return {"success": False, "status": f"invalid_company_id:{company_id}", "transport": "selenium_tab"}

        driver, owns_service = self._obtain_driver()
        if driver is None:
            return {"success": False, "status": "browser_unavailable", "transport": "selenium_tab"}

        human = get_human_behavior(driver)
        share_url = f"https://www.linkedin.com/company/{clean_id}/admin/page-posts/published/?share=true"
        fallback_url = f"https://www.linkedin.com/company/{clean_id}/admin/dashboard/?createPageAssets=true"
        try:
            with isolated_browser_tab(driver):
                driver.get(share_url)
                self._sleep(human.human_delay(3.2, 0.3))
                cur_url = str(driver.current_url or "")
                low_url = cur_url.lower()
                if "/login" in low_url or "/uas/login" in low_url or "checkpoint" in low_url:
                    return {
                        "success": False,
                        "status": "auth_required",
                        "company_id": clean_id,
                        "transport": "selenium_tab",
                    }
                if "/unavailable/" in low_url:
                    driver.get(fallback_url)
                    self._sleep(human.human_delay(3.0, 0.3))
                    cur_url = str(driver.current_url or "")
                    if "/unavailable/" in cur_url.lower():
                        return {
                            "success": False,
                            "status": f"company_admin_unavailable:{clean_id}",
                            "company_id": clean_id,
                            "transport": "selenium_tab",
                        }

                editor = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const sels = [
                        '.share-creation-state__text-editor .ql-editor[contenteditable="true"]',
                        'div.ql-editor[contenteditable="true"]',
                        'div[role="textbox"][contenteditable="true"]',
                        'div[aria-label*="Text editor"][contenteditable="true"]'
                    ];
                    for (const s of sels) {
                        const found = [...document.querySelectorAll(s)].find(vis);
                        if (found) return found;
                    }
                    return null;
                    """
                )
                if editor is None:
                    return {
                        "success": False,
                        "status": "linkedin_editor_not_found",
                        "company_id": clean_id,
                        "transport": "selenium_tab",
                    }

                _type_with_012_human_cadence(driver, human, editor, content, sleep_fn=self._sleep)
                self._sleep(human.human_delay(2.2, 0.3))

                post_btn = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const btns = [...document.querySelectorAll(
                        'button.share-actions__primary-action, div.share-box_actions button.artdeco-button--primary, button.artdeco-button--primary'
                    )].filter(b => {
                        if (!vis(b) || b.disabled || b.getAttribute('aria-disabled') === 'true') return false;
                        const txt = (b.innerText || b.textContent || '').trim().toLowerCase();
                        const aria = (b.getAttribute('aria-label') || '').toLowerCase();
                        return txt === 'post' && !aria.includes('schedule');
                    });
                    return btns.length ? btns[0] : null;
                    """
                )
                if post_btn is None:
                    return {
                        "success": False,
                        "status": "linkedin_post_button_unavailable",
                        "company_id": clean_id,
                        "transport": "selenium_tab",
                    }
                try:
                    human.human_click(post_btn)
                except Exception:
                    driver.execute_script("arguments[0].click();", post_btn)
                self._sleep(human.human_delay(2.6, 0.3))
                return {
                    "success": True,
                    "status": "posted",
                    "company_id": clean_id,
                    "transport": "selenium_tab",
                    "post_url": f"https://www.linkedin.com/company/{clean_id}/posts/",
                }
        finally:
            if owns_service and driver is not None:
                try:
                    driver.service.stop()
                except Exception:
                    pass


class TabIsolatedXPoster:
    """API-first + tab-isolated 012 HumanBehavior X/Twitter poster."""

    def __init__(
        self,
        account_key: str = "foundups",
        *,
        driver: Optional[Any] = None,
        driver_factory: Optional[Callable[[], Any]] = None,
        tweepy_client: Optional[Any] = None,
        expected_user_id: Optional[str] = None,
        publication_db_path: Optional[Path] = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.account_key = str(account_key or "foundups").strip().lower()
        self.driver = driver
        self._driver_factory = driver_factory
        self._tweepy_client = tweepy_client
        self._expected_user_id = expected_user_id
        self._db_path = Path(
            publication_db_path or (REPO_ROOT / "memory" / "x_verified_publications.db")
        )
        self._sleep = sleep_fn

    def _build_env_tweepy_client(self) -> tuple[Optional[Any], Optional[str]]:
        if self._tweepy_client is not None and self._expected_user_id:
            return (self._tweepy_client, self._expected_user_id)
        upper = self.account_key.upper()
        uid = (os.getenv(f"X_{upper}_USER_ID") or "").strip()
        ck = (os.getenv(f"X_{upper}_CONSUMER_KEY") or "").strip()
        cs = (os.getenv(f"X_{upper}_CONSUMER_SECRET") or "").strip()
        at = (os.getenv(f"X_{upper}_ACCESS_TOKEN") or "").strip()
        ats = (os.getenv(f"X_{upper}_ACCESS_TOKEN_SECRET") or "").strip()
        if not (uid and ck and cs and at and ats):
            return (None, None)
        try:
            import tweepy

            client = tweepy.Client(
                consumer_key=ck,
                consumer_secret=cs,
                access_token=at,
                access_token_secret=ats,
                wait_on_rate_limit=False,
            )
            return (client, uid)
        except Exception:
            return (None, None)

    def _obtain_driver(self) -> tuple[Optional[Any], bool]:
        if self.driver is not None:
            return (self.driver, False)
        if self._driver_factory is not None:
            return (self._driver_factory(), False)
        return _default_chrome_attach()

    def post_to_x(self, content: str, *, job_id: str) -> Dict[str, Any]:
        if len(content) > 280:
            return {"success": False, "status": f"content_too_long:{len(content)}", "transport": "validation"}

        api_client, exp_uid = self._build_env_tweepy_client()
        if api_client is not None and exp_uid:
            self._db_path.parent.mkdir(parents=True, exist_ok=True)
            api_res = asyncio.run(
                publish_verified_x(
                    content,
                    self.account_key,
                    "yt_video_lab_release",
                    job_id,
                    client=api_client,
                    expected_user_id=exp_uid,
                    db_path=str(self._db_path),
                )
            )
            return {
                "success": bool(api_res.get("success")),
                "status": str(api_res.get("status") or "api_error"),
                "account": self.account_key,
                "transport": "verified_x_api",
                "post_id": api_res.get("post_id"),
                "post_url": api_res.get("post_url"),
                "error": api_res.get("error"),
            }

        driver, owns_service = self._obtain_driver()
        if driver is None:
            return {"success": False, "status": "browser_unavailable", "transport": "selenium_tab"}

        human = get_human_behavior(driver)
        try:
            with isolated_browser_tab(driver):
                driver.get("https://x.com/compose/post")
                self._sleep(human.human_delay(3.0, 0.3))
                cur_url = str(driver.current_url or "").lower()
                if "login" in cur_url or "/i/flow/login" in cur_url:
                    return {
                        "success": False,
                        "status": "auth_required",
                        "account": self.account_key,
                        "transport": "selenium_tab",
                    }

                textbox = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const sels = [
                        'div[data-testid="tweetTextarea_0"][contenteditable="true"]',
                        'div[data-testid="tweetTextarea_0"] div[contenteditable="true"]',
                        'div[role="textbox"][contenteditable="true"]'
                    ];
                    for (const s of sels) {
                        const el = [...document.querySelectorAll(s)].find(vis);
                        if (el) return el;
                    }
                    return null;
                    """
                )
                if textbox is None:
                    return {
                        "success": False,
                        "status": "x_textbox_not_found",
                        "account": self.account_key,
                        "transport": "selenium_tab",
                    }

                _type_with_012_human_cadence(driver, human, textbox, content, sleep_fn=self._sleep)
                self._sleep(human.human_delay(1.8, 0.3))

                tweet_btn = driver.execute_script(
                    """
                    const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                    const btns = [...document.querySelectorAll(
                        'button[data-testid="tweetButton"], button[data-testid="tweetButtonInline"], div[data-testid="tweetButton"]'
                    )].filter(b => vis(b) && !b.disabled && b.getAttribute('aria-disabled') !== 'true');
                    return btns.length ? btns[0] : null;
                    """
                )
                if tweet_btn is None:
                    return {
                        "success": False,
                        "status": "x_post_button_unavailable",
                        "account": self.account_key,
                        "transport": "selenium_tab",
                    }
                try:
                    human.human_click(tweet_btn)
                except Exception:
                    driver.execute_script("arguments[0].click();", tweet_btn)
                self._sleep(human.human_delay(2.4, 0.3))
                return {
                    "success": True,
                    "status": "posted",
                    "account": self.account_key,
                    "transport": "selenium_tab",
                    "post_url": "https://x.com/home",
                }
        finally:
            if owns_service and driver is not None:
                try:
                    driver.service.stop()
                except Exception:
                    pass
