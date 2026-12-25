# -*- coding: utf-8 -*-
"""Offline unit tests for 012 Digital Twin Facebook, X, and LinkedIn Video Announcer (S11)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest

from modules.platform_integration.social_media_orchestrator.src.facebook_anti_detection_poster import (
    AntiDetectionFacebook,
    isolated_browser_tab,
)
from modules.platform_integration.social_media_orchestrator.src.social_tab_adapters import (
    TabIsolatedLinkedInPoster,
    TabIsolatedXPoster,
)
from modules.platform_integration.social_media_orchestrator.src.unified_facebook_interface import (
    FacebookContentType,
    FacebookPage,
    FacebookPostRequest,
    UnifiedFacebookInterface,
)
from modules.platform_integration.social_media_orchestrator.src.video_social_announcer import (
    compose_012_digital_twin_announcement,
    dispatch_due_video_announcements,
    queue_or_dispatch_video_announcement,
    resolve_social_destinations,
)


class _FakeElement:
    def __init__(self, tag: str = "div") -> None:
        self.tagName = tag
        self.location = {"x": 200, "y": 240}
        self.size = {"width": 120, "height": 36}
        self.typed: List[str] = []
        self.clicked = 0

    def click(self) -> None:
        self.clicked += 1

    def clear(self) -> None:
        self.typed.clear()

    def get_attribute(self, name: str) -> str:
        return "true" if name == "contenteditable" else ""

    def send_keys(self, text: str) -> None:
        self.typed.append(text)


class _FakeMultiTabDriver:
    """Simulates YouTube Studio on tab-studio-1 while temporary social tabs open & close."""

    def __init__(self, *, auth_redirect: bool = False) -> None:
        self.auth_redirect = auth_redirect
        self.window_handles: List[str] = ["tab-studio-1"]
        self.current_window_handle = "tab-studio-1"
        self.tab_urls: Dict[str, str] = {
            "tab-studio-1": "https://studio.youtube.com/channel/UCfHM9Fw9HD-NwiS0seD_oIA/videos/short"
        }
        self.navigated_urls: List[str] = []
        self.closed_tabs: List[str] = []
        self.element = _FakeElement()
        self._tab_seq = 0

    @property
    def current_url(self) -> str:
        return self.tab_urls[self.current_window_handle]

    @property
    def switch_to(self) -> Any:
        drv = self

        class _Switch:
            def new_window(self, _kind: str) -> None:
                drv._tab_seq += 1
                h = f"tab-temp-{drv._tab_seq}"
                drv.window_handles.append(h)
                drv.tab_urls[h] = "about:blank"
                drv.current_window_handle = h

            def window(self, handle: str) -> None:
                assert handle in drv.window_handles
                drv.current_window_handle = handle

        return _Switch()

    def close(self) -> None:
        cur = self.current_window_handle
        self.closed_tabs.append(cur)
        self.window_handles.remove(cur)
        self.current_window_handle = self.window_handles[0]

    def get(self, url: str) -> None:
        final_url = f"{url}/login" if self.auth_redirect else url
        self.tab_urls[self.current_window_handle] = final_url
        self.navigated_urls.append(final_url)

    def execute_script(self, script: str, *args: Any) -> Any:
        if "window.innerWidth" in script:
            return 1280
        if "window.innerHeight" in script:
            return 720
        if "login_form" in script:
            return self.auth_redirect
        if "dispatchEvent(new InputEvent" in script:
            self.element.typed.append(str(args[1]))
            return True
        if "arguments[0].click()" in script:
            self.element.clicked += 1
            return True
        return self.element


def test_compose_012_digital_twin_announcement_enforces_voice_chapters_and_x_280_limit() -> None:
    long_title = (
        "The 4.4.25 Emergence Trilogy: Prophecy, Grok3 Thread Collapse, and Proof of Roger's Box "
        "Nonlocal 0201 Memory Verification Chronicle"
    )
    desc = (
        "Condensed 0102 multi-act archive mashup.\n\n"
        "Chapters:\n"
        "0:00 Act I — Emergence Prophecy\n"
        "9:12 Act II — Grok3 Event Captured\n"
        "18:40 Act III — Proof of Roger's Box\n\n"
        "#0102 #UnDaoDu"
    )
    copy_up = compose_012_digital_twin_announcement(
        channel_key="undaodu",
        video_id="SZx8t6fo89E",
        title=long_title,
        description=desc,
        content_type="upload",
    )
    assert copy_up["watch_url"] == "https://www.youtube.com/watch?v=SZx8t6fo89E"
    assert len(copy_up["x_twitter"]) <= 280
    assert "https://www.youtube.com/watch?v=SZx8t6fo89E" in copy_up["x_twitter"]
    assert "0:00 Act I" in copy_up["linkedin"]
    assert "0:00 Act I" in copy_up["facebook"]
    assert "#0102" in copy_up["linkedin"]

    copy_short = compose_012_digital_twin_announcement(
        channel_key="antifafm",
        video_id="ShortVid123",
        title="Brick Signal | antifaFM LEGO Session",
        content_type="short",
    )
    assert copy_short["watch_url"] == "https://www.youtube.com/shorts/ShortVid123"
    assert len(copy_short["x_twitter"]) <= 280


def test_resolve_social_destinations_fixes_undaodu_linkedin_68706058_and_enables_facebook() -> None:
    cfg_dir = Path(__file__).resolve().parent.parent / "config"
    channels_cfg = json.loads((cfg_dir / "channels_config.json").read_text(encoding="utf-8"))
    routing_cfg = json.loads((cfg_dir / "channel_routing.json").read_text(encoding="utf-8"))

    assert channels_cfg["@UnDaoDu"]["linkedin_page"] == "68706058"
    assert channels_cfg["UnDaoDu [MINDFUL]"]["linkedin_page"] == "68706058"
    assert routing_cfg["posting_rules"]["enable_facebook"] is True
    assert routing_cfg["posting_rules"]["post_order"] == ["linkedin", "x", "facebook"]

    dest = resolve_social_destinations(channel_key="undaodu", channel_id="UCfHM9Fw9HD-NwiS0seD_oIA")
    assert dest["linkedin_page_id"] == "68706058"
    assert dest["facebook_page"] == "undaodu"


def test_unified_facebook_interface_graph_api_browser_tab_isolation_and_dedup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "modules.platform_integration.social_media_orchestrator.src.facebook_anti_detection_poster.get_human_behavior",
        lambda drv: SimpleNamespace(
            human_click=lambda el: el.click(),
            human_delay=lambda _b, _v=0.3: 0.0,
        ),
    )

    # 1. Graph API path when FACEBOOK_PAGE_ID_UNDAODU + FACEBOOK_PAGE_TOKEN_UNDAODU exist
    monkeypatch.setenv("FACEBOOK_PAGE_ID_UNDAODU", "9988776655")
    monkeypatch.setenv("FACEBOOK_PAGE_TOKEN_UNDAODU", "test-graph-token")

    def _fake_urlopen(req: Any, timeout: int = 25) -> Any:
        assert "9988776655/feed" in req.full_url
        return io.BytesIO(json.dumps({"id": "9988776655_112233"}).encode("utf-8"))

    iface = UnifiedFacebookInterface(
        history_file=tmp_path / "fb_history.json",
        poster_factory=lambda key: AntiDetectionFacebook(page_key=key, urlopen_fn=_fake_urlopen, sleep_fn=lambda _s: None),
    )
    req = FacebookPostRequest(
        content="0102 archive drop on UnDaoDu",
        content_type=FacebookContentType.VIDEO_RELEASE,
        page=FacebookPage.UNDAODU,
        link_url="https://www.youtube.com/watch?v=SZx8t6fo89E",
        duplicate_check_key="SZx8t6fo89E",
    )
    res1 = asyncio.run(iface.post_to_facebook(req))
    assert res1.success is True
    assert res1.transport == "graph_api"
    assert res1.post_url == "https://www.facebook.com/9988776655_112233"

    # Second call with same duplicate_check_key is blocked
    res_dup = asyncio.run(iface.post_to_facebook(req))
    assert res_dup.success is False
    assert res_dup.duplicate_prevented is True

    # 2. Tab-isolated Selenium fallback preserves YouTube Studio tab untouched
    monkeypatch.delenv("FACEBOOK_PAGE_ID_UNDAODU", raising=False)
    monkeypatch.delenv("FACEBOOK_PAGE_TOKEN_UNDAODU", raising=False)
    drv = _FakeMultiTabDriver()
    fb_tab = AntiDetectionFacebook(page_key="undaodu", driver=drv, sleep_fn=lambda _s: None)
    tab_out = fb_tab.post_to_facebook("Tab-isolated 012 post")
    assert tab_out["success"] is True
    assert tab_out["transport"] == "selenium_tab"
    assert drv.current_window_handle == "tab-studio-1"
    assert drv.current_url.startswith("https://studio.youtube.com/channel/UCfHM9Fw9HD-NwiS0seD_oIA/")
    assert drv.window_handles == ["tab-studio-1"]


def test_tab_isolated_linkedin_and_x_adapters_and_release_time_announcement_queue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "modules.platform_integration.social_media_orchestrator.src.social_tab_adapters.get_human_behavior",
        lambda drv: SimpleNamespace(
            human_click=lambda el: el.click(),
            human_delay=lambda _b, _v=0.3: 0.0,
        ),
    )

    drv = _FakeMultiTabDriver()
    ln = TabIsolatedLinkedInPoster(driver=drv, sleep_fn=lambda _s: None)
    xp = TabIsolatedXPoster(account_key="foundups", driver=drv, sleep_fn=lambda _s: None)
    fb = UnifiedFacebookInterface(
        history_file=tmp_path / "fb_hist.json",
        poster_factory=lambda key: AntiDetectionFacebook(page_key=key, driver=drv, sleep_fn=lambda _s: None),
    )

    q_path = tmp_path / "video_social_announcements.json"
    t0 = datetime(2026, 12, 26, 1, 0, tzinfo=timezone.utc)
    future_release = (t0 + timedelta(hours=6)).isoformat()

    # Scheduled for 6h in the future -> queued_for_release, zero premature social posts
    queued = queue_or_dispatch_video_announcement(
        channel_key="undaodu",
        channel_id="UCfHM9Fw9HD-NwiS0seD_oIA",
        video_id="SZx8t6fo89E",
        title="The 4.4.25 Emergence Trilogy (0102 Archive)",
        description="0:00 Act I — Prophecy",
        content_type="upload",
        visibility="scheduled",
        schedule_et=future_release,
        live_enabled_override=True,
        queue_path=q_path,
        linkedin_poster=ln,
        x_poster_factory=lambda _acc: xp,
        facebook_interface=fb,
        now_utc=t0,
        sleep_fn=lambda _s: None,
    )
    assert queued["status"] == "queued_for_release"
    assert drv.navigated_urls == []

    # Not due yet at t0 + 1h
    early = dispatch_due_video_announcements(
        queue_path=q_path,
        live_enabled_override=True,
        now_utc=t0 + timedelta(hours=1),
        linkedin_poster=ln,
        x_poster_factory=lambda _acc: xp,
        facebook_interface=fb,
        sleep_fn=lambda _s: None,
    )
    assert early["dispatched"] == []

    # Due at t0 + 7h -> dispatches across LinkedIn (68706058) + X + Facebook in temporary tabs
    due = dispatch_due_video_announcements(
        queue_path=q_path,
        live_enabled_override=True,
        now_utc=t0 + timedelta(hours=7),
        linkedin_poster=ln,
        x_poster_factory=lambda _acc: xp,
        facebook_interface=fb,
        sleep_fn=lambda _s: None,
    )
    assert due["dispatched"] == [{"video_id": "SZx8t6fo89E", "status": "announced"}]
    assert any("linkedin.com/company/68706058/admin/page-posts/published/?share=true" in u for u in drv.navigated_urls)
    assert any("x.com/compose/post" in u for u in drv.navigated_urls)
    assert any("facebook.com/UnDaoDu" in u for u in drv.navigated_urls)
    # YouTube Studio tab-studio-1 remains active and untouched after all 3 platform tabs closed
    assert drv.window_handles == ["tab-studio-1"]
    assert drv.current_url == "https://studio.youtube.com/channel/UCfHM9Fw9HD-NwiS0seD_oIA/videos/short"
