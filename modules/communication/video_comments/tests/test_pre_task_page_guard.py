# -*- coding: utf-8 -*-
"""Unit tests for UI-TARS / TarsAccountSwapper Pre-Task Page Guard and Discovery Cooldown Cap."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Dict, List, Optional
import pytest

from modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill import (
    TarsAccountSwapper,
)
from modules.communication.video_comments.skillz.tars_account_swapper.pre_task_page_guard import (
    STUDIO_ROOT_URL,
    focus_best_studio_or_youtube_handle,
    inspect_page_before_task,
    is_off_domain_or_startup_url,
    is_safe_studio_restore_url,
)
from modules.infrastructure.shared_utilities.delay_utils import O12DigitalTwinPacer


class _FakeTabDriver:
    """Deterministic multi-tab Edge/Chrome driver double modeling startup & Brand-Account states."""

    def __init__(
        self,
        tabs: Dict[str, str],
        *,
        active_handle: str,
        active_channel_id: Optional[str],
        oops_urls: Optional[set[str]] = None,
    ) -> None:
        self.tabs = dict(tabs)
        self.current_window_handle = active_handle
        self.active_channel_id = active_channel_id
        self.oops_urls = set(oops_urls or ())
        self.visited: List[str] = []
        self.closed_calls = 0

    @property
    def window_handles(self) -> List[str]:
        return list(self.tabs.keys())

    @property
    def current_url(self) -> str:
        return self.tabs[self.current_window_handle]

    def switch_to_window(self, handle: str) -> None:
        assert handle in self.tabs
        self.current_window_handle = handle

    @property
    def switch_to(self):
        return SimpleNamespace(window=self.switch_to_window)

    def get(self, url: str) -> None:
        self.visited.append(url)
        if url == STUDIO_ROOT_URL and self.active_channel_id:
            self.tabs[self.current_window_handle] = f"https://studio.youtube.com/channel/{self.active_channel_id}"
        else:
            self.tabs[self.current_window_handle] = url

    def execute_script(self, script: str, *args):
        if "window.close" in script:
            self.closed_calls += 1
            return None
        if "CHANNEL_ID" in script:
            if is_off_domain_or_startup_url(self.current_url):
                return None
            return self.active_channel_id
        if "permission to view this page" in script:
            if self.current_url in self.oops_urls:
                return True
            if (
                self.current_url.startswith("https://studio.youtube.com/channel/")
                and self.active_channel_id
                and f"/channel/{self.active_channel_id}" not in self.current_url
            ):
                return True
            return False
        return False


def _make_swapper(driver: _FakeTabDriver, monkeypatch: pytest.MonkeyPatch) -> TarsAccountSwapper:
    swapper = object.__new__(TarsAccountSwapper)
    swapper.driver = driver
    swapper.ui_tars_verify = False
    swapper._ui_tars = None

    async def _fast_sleep(*_a, **_kw):
        return None

    monkeypatch.setattr(asyncio, "sleep", _fast_sleep)
    swapper.sleep_human = _fast_sleep
    return swapper


def test_url_classification_distinguishes_startup_tabs_studio_and_auth() -> None:
    assert is_off_domain_or_startup_url("https://antigravity.com/") is True
    assert is_off_domain_or_startup_url("https://ntp.msn.com/edge/ntp?locale=ja") is True
    assert is_off_domain_or_startup_url("edge://newtab/") is True
    assert is_off_domain_or_startup_url("about:blank") is True
    assert is_off_domain_or_startup_url("https://www.google.com/sorry/index") is False
    assert is_off_domain_or_startup_url("https://accounts.google.com/signin") is False
    assert is_off_domain_or_startup_url("https://studio.youtube.com/") is False

    assert is_safe_studio_restore_url("https://studio.youtube.com/channel/UCSNTUXjAgpd4sgWYP0xoJgw") is True
    assert is_safe_studio_restore_url("https://ntp.msn.com/edge/ntp") is False
    assert is_safe_studio_restore_url("https://antigravity.com/") is False


def test_focus_best_handle_keeps_studio_tab_instead_of_ntp_or_antigravity() -> None:
    drv = _FakeTabDriver(
        {
            "h_ntp": "https://ntp.msn.com/edge/ntp?locale=ja",
            "h_ag": "https://antigravity.com/",
            "h_studio": "https://studio.youtube.com/channel/UCSNTUXjAgpd4sgWYP0xoJgw/comments/inbox",
        },
        active_handle="h_ntp",
        active_channel_id="UCSNTUXjAgpd4sgWYP0xoJgw",
    )
    chosen = focus_best_studio_or_youtube_handle(drv)
    assert chosen == "h_studio"
    assert drv.current_window_handle == "h_studio"
    assert drv.closed_calls == 0


def test_edge_startup_on_antigravity_aligns_to_studio_and_switches_antifafm_to_foundups_shorts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    antifa_id = "UCVSmg5aOhP4tnQ9KFUg97qA"
    foundups_id = "UCSNTUXjAgpd4sgWYP0xoJgw"
    drv = _FakeTabDriver(
        {"h0": "https://antigravity.com/"},
        active_handle="h0",
        active_channel_id=antifa_id,
    )
    swapper = _make_swapper(drv, monkeypatch)
    verify_steps: List[str] = []

    async def _record_verify(step_name: str, _desc: str) -> bool:
        verify_steps.append(step_name)
        return True

    async def _click_ok() -> bool:
        return True

    async def _select_foundups(target_name: str, match_terms=None) -> bool:
        assert target_name == "FoundUps"
        drv.active_channel_id = foundups_id
        drv.tabs["h0"] = f"https://studio.youtube.com/channel/{foundups_id}"
        return True

    swapper._verify_step = _record_verify
    swapper.click_avatar = _click_ok
    swapper.click_switch_account = _click_ok
    swapper.select_account = _select_foundups

    ok = asyncio.run(swapper.swap_to("FoundUps", navigate_to_comments=False))
    assert ok is True
    # Must visit channel-neutral Studio root FIRST (never /channel/<FoundUps_ID> while signed into antifaFM!)
    assert drv.visited[0] == STUDIO_ROOT_URL
    assert drv.current_url == f"https://studio.youtube.com/channel/{foundups_id}/videos/short"
    assert "pre_task_page_check" in verify_steps


def test_edge_startup_on_antigravity_same_cookie_goes_directly_to_foundups_without_avatar_click(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    foundups_id = "UCSNTUXjAgpd4sgWYP0xoJgw"
    drv = _FakeTabDriver(
        {"h0": "https://antigravity.com/"},
        active_handle="h0",
        active_channel_id=foundups_id,
    )
    swapper = _make_swapper(drv, monkeypatch)
    avatar_clicks = 0

    async def _fail_if_avatar_clicked() -> bool:
        nonlocal avatar_clicks
        avatar_clicks += 1
        return False

    swapper.click_avatar = _fail_if_avatar_clicked
    ok = asyncio.run(swapper.swap_to("FoundUps", navigate_to_comments=False))
    assert ok is True
    assert avatar_clicks == 0
    assert drv.visited == [
        STUDIO_ROOT_URL,
        f"https://studio.youtube.com/channel/{foundups_id}/videos/short",
    ]


def test_oops_permission_page_recovers_to_shorts_surface_when_navigate_to_comments_false(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    antifa_id = "UCVSmg5aOhP4tnQ9KFUg97qA"
    foundups_id = "UCSNTUXjAgpd4sgWYP0xoJgw"
    oops_url = f"https://studio.youtube.com/channel/{foundups_id}/comments/inbox"
    drv = _FakeTabDriver(
        {"h0": oops_url},
        active_handle="h0",
        active_channel_id=antifa_id,
        oops_urls={oops_url},
    )
    swapper = _make_swapper(drv, monkeypatch)
    swapper._click_permission_switch = lambda: True

    async def _select_foundups(target_name: str, match_terms=None) -> bool:
        assert target_name == "FoundUps"
        drv.active_channel_id = foundups_id
        drv.oops_urls.clear()
        drv.tabs["h0"] = STUDIO_ROOT_URL
        return True

    swapper.select_account = _select_foundups
    snap = asyncio.run(inspect_page_before_task(swapper))
    assert snap["page_class"] == "oops_permission_error" and snap["is_oops"] is True

    ok = asyncio.run(swapper.swap_to("FoundUps", navigate_to_comments=False))
    assert ok is True
    assert drv.current_url == f"https://studio.youtube.com/channel/{foundups_id}/videos/short"


def test_google_auth_challenge_holds_fail_closed_without_blind_navigation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from modules.communication.video_comments.skillz.tars_account_swapper.pre_task_page_guard import (
        is_google_auth_or_challenge_url,
    )

    # Spoofed query/path substrings must never bypass hostname validation
    assert is_off_domain_or_startup_url("https://antigravity.com/?continue=https://studio.youtube.com/") is True
    assert is_off_domain_or_startup_url("https://evil.example/studio.youtube.com") is True
    assert is_google_auth_or_challenge_url("https://antigravity.com/?next=https://accounts.google.com/") is False
    assert is_google_auth_or_challenge_url("https://accounts.google.com/v3/signin?continue=https://studio.youtube.com/") is True
    assert is_google_auth_or_challenge_url("https://www.google.com/sorry/index?continue=https://www.youtube.com/") is True

    drv = _FakeTabDriver(
        {"h0": "https://accounts.google.com/v3/signin/challenge"},
        active_handle="h0",
        active_channel_id=None,
    )
    swapper = _make_swapper(drv, monkeypatch)
    assert asyncio.run(swapper.swap_to("FoundUps", navigate_to_comments=True)) is False
    assert drv.visited == []


def test_coordinator_edge_engagement_holds_fail_closed_on_google_auth_or_sorry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace
    from modules.communication.livechat.src.multi_channel_coordinator import MultiChannelCoordinator
    import modules.infrastructure.dependency_launcher.src.dae_dependencies as dae_deps

    drv = _FakeTabDriver(
        {"h0": "https://www.google.com/sorry/index?continue=https://studio.youtube.com/"},
        active_handle="h0",
        active_channel_id=None,
    )
    monkeypatch.setattr(dae_deps, "connect_edge_with_retry", lambda **kw: drv)
    coord = MultiChannelCoordinator(
        log_studio_context=lambda *a: None,
        verify_studio_inbox_clear=lambda *a: True,
        reconnect_chrome_driver=lambda *a: None,
        reconnect_edge_driver=lambda *a: None,
        detect_current_channel_id=lambda *a: None,
        update_engagement_status=lambda *a: None,
        set_active_channel=lambda *a: None,
        is_live_stream_pending=lambda: False,
        get_confirmed_live_channel=lambda: None,
    )
    monkeypatch.setattr(coord, "_comments_halt", lambda *a, **k: False)
    dispatched = []
    runner = SimpleNamespace(run_engagement=lambda **kw: dispatched.append(kw))
    res = asyncio.run(coord._run_edge_engagement(runner, [("FoundUps", "UCSNTUXjAgpd4sgWYP0xoJgw")], 1, False))
    assert res == 0
    assert drv.visited == []
    assert dispatched == []


def test_discovery_cooldown_caps_comment_break_inheritance_to_3_minutes(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state_file = tmp_path / "break_state.json"
    monkeypatch.setenv("YT_012_BREAK_STATE_FILE", str(state_file))
    monkeypatch.setenv("YT_012_COOLDOWNS_ENABLED", "true")
    monkeypatch.setenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "true")
    monkeypatch.delenv("YT_012_DISCOVERY_MAX_BREAK_SEC", raising=False)

    t0 = 1_798_858_800.0  # Daytime JST (12:00 JST)
    pacer = O12DigitalTwinPacer(state_file)
    roll = pacer.roll_session_cooldown(
        units_in_session=3, now_ts=t0, trigger_roll_bp=100, tier_roll_bp=2000, dur_roll_bp=5000
    )
    assert roll["on_break"] is True and roll["wait_sec"] >= 7200.0

    # Immediately after break starts, both comments and discovery pause
    assert pacer.get_active_cooldown(now_ts=t0 + 30.0, surface="comments")[0] is True
    assert pacer.get_active_cooldown(now_ts=t0 + 30.0, surface="discovery")[0] is True

    # After 3m05s, Studio commenting remains on its multi-hour break while live discovery wakes up!
    assert pacer.get_active_cooldown(now_ts=t0 + 185.0, surface="comments")[0] is True
    assert pacer.get_active_cooldown(now_ts=t0 + 185.0, surface="discovery") == (False, 0.0, None)


def test_infer_driver_debug_port_binds_edge_9223_and_chrome_9222(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill as tas_mod
    from modules.communication.video_comments.skillz.tars_account_swapper.pre_task_page_guard import (
        infer_driver_debug_port,
    )

    edge_drv = SimpleNamespace(
        capabilities={"browserName": "msedge", "ms:edgeOptions": {"debuggerAddress": "127.0.0.1:9223"}}
    )
    chrome_drv = SimpleNamespace(
        capabilities={"browserName": "chrome", "goog:chromeOptions": {"debuggerAddress": "127.0.0.1:9222"}}
    )
    assert infer_driver_debug_port(edge_drv) == 9223
    assert infer_driver_debug_port(chrome_drv) == 9222

    captured_ports: List[int] = []

    class _FakeBridge:
        def __init__(self, browser_port: int = 9222) -> None:
            captured_ports.append(browser_port)

    monkeypatch.setattr(tas_mod, "UI_TARS_AVAILABLE", True)
    monkeypatch.setattr(tas_mod, "UITarsBridge", _FakeBridge)
    monkeypatch.setattr(tas_mod, "get_human_behavior", lambda _d: SimpleNamespace(human_delay=lambda *_a: 0.0))

    edge_swapper = TarsAccountSwapper(edge_drv, ui_tars_verify=True)
    assert edge_swapper.browser_port == 9223
    assert captured_ports == [9223]


def test_verify_tars_step_not_oops_fails_closed_on_post_swap_oops_screen(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from modules.communication.video_comments.skillz.tars_account_swapper.pre_task_page_guard import (
        verify_tars_step_not_oops,
    )

    oops_url = "https://studio.youtube.com/channel/UC_lY08knSkEV5FCZj9Xf37A/videos/short?sttick=0"
    drv = _FakeTabDriver(
        {"h0": oops_url},
        active_handle="h0",
        active_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        oops_urls={oops_url},
    )
    swapper = _make_swapper(drv, monkeypatch)
    # Pre-task inspection is allowed to observe OOPS so it can route recovery
    assert asyncio.run(verify_tars_step_not_oops(swapper, "pre_task_page_check", "Precheck")) is True
    # Final post-swap step MUST fail closed when OOPS permission error is still on screen
    assert asyncio.run(verify_tars_step_not_oops(swapper, "step4_swap_complete", "HornetHunter Studio")) is False


def test_ensure_cps_channel_ready_recovers_oops_and_refuses_unrecovered_oops(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill as tas_mod
    from modules.communication.video_comments.skillz.tars_account_swapper.pre_task_page_guard import (
        ensure_cps_channel_ready,
    )

    hornet_id = "UC_lY08knSkEV5FCZj9Xf37A"
    m2j_id = "UC-LSSlOZwpGIRIYihaz8zCw"
    oops_url = f"https://studio.youtube.com/channel/{hornet_id}/videos/short"

    # Case 1: Recovery fails -> returns False (ContentPageScheduler refuses to mount stale SPA!)
    drv_fail = _FakeTabDriver(
        {"h0": oops_url}, active_handle="h0", active_channel_id=m2j_id, oops_urls={oops_url}
    )

    class _FailSwapper:
        def __init__(self, driver) -> None:
            self.driver = driver

        async def swap_from_oops_page(self, target: str, *, navigate_to_comments: bool = False) -> bool:
            return False

    monkeypatch.setattr(tas_mod, "TarsAccountSwapper", _FailSwapper)
    assert ensure_cps_channel_ready(drv_fail, "hornethunter", hornet_id, "short") is False

    # Case 2: Recovery succeeds -> updates active_channel_id, clears OOPS, returns True
    drv_ok = _FakeTabDriver(
        {"h0": oops_url}, active_handle="h0", active_channel_id=m2j_id, oops_urls={oops_url}
    )

    class _OkSwapper:
        def __init__(self, driver) -> None:
            self.driver = driver

        async def swap_from_oops_page(self, target: str, *, navigate_to_comments: bool = False) -> bool:
            self.driver.active_channel_id = hornet_id
            self.driver.oops_urls.clear()
            self.driver.tabs["h0"] = oops_url
            return True

    monkeypatch.setattr(tas_mod, "TarsAccountSwapper", _OkSwapper)
    assert ensure_cps_channel_ready(drv_ok, "hornethunter", hornet_id, "short") is True


def test_swap_to_returns_false_when_step4_swap_complete_detects_oops(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    foundups_id = "UCSNTUXjAgpd4sgWYP0xoJgw"
    drv = _FakeTabDriver(
        {"h0": "https://studio.youtube.com/channel/UCVSmg5aOhP4tnQ9KFUg97qA"},
        active_handle="h0",
        active_channel_id="UCVSmg5aOhP4tnQ9KFUg97qA",
    )
    swapper = _make_swapper(drv, monkeypatch)

    async def _ok(*_a, **_k) -> bool:
        return True

    async def _nav_sets_oops(target: str, comments: bool) -> None:
        url = f"https://studio.youtube.com/channel/{foundups_id}/videos/short"
        drv.tabs["h0"] = url
        drv.active_channel_id = foundups_id

    async def _access_after_nav(*_a, **_k) -> bool:
        return drv.active_channel_id == foundups_id

    swapper.click_avatar = _ok
    swapper.click_switch_account = _ok
    swapper.select_account = _ok
    swapper._navigate_to_target_surface = _nav_sets_oops
    swapper._ensure_target_access = _access_after_nav
    # Simulate sudden OOPS overlay appearing right as step4_swap_complete runs
    drv.oops_urls.add(f"https://studio.youtube.com/channel/{foundups_id}/videos/short")

    assert asyncio.run(swapper.swap_to("FoundUps", navigate_to_comments=False)) is False
