"""YT-DAE-S22 anti-bot pacing, CAPTCHA challenge detection, and rectify circuit-breaker tests."""

from __future__ import annotations

import asyncio
import time
from unittest.mock import MagicMock, patch

import pytest

from modules.communication.livechat.src.auto_moderator_dae import AutoModeratorDAE
from modules.communication.video_comments.skillz.tars_like_heart_reply.comment_engagement_dae import (
    CommentEngagementDAE,
)
from modules.platform_integration.stream_resolver.src.no_quota_stream_checker import (
    NoQuotaStreamChecker,
)


def _bare_checker() -> NoQuotaStreamChecker:
    checker = NoQuotaStreamChecker.__new__(NoQuotaStreamChecker)
    checker.captcha_cooldown_until = None
    checker.consecutive_captcha_count = 0
    checker.max_videos_to_check = 3
    checker.channel_cooldowns = {}
    checker.last_rate_limit = None
    checker.request_timeout_sec = 5.0
    checker.qwen_intelligence = None
    checker.session = MagicMock()
    checker.USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    ]
    return checker


@pytest.mark.parametrize(
    "sample",
    [
        "https://www.google.com/sorry/index?continue=https://www.youtube.com/",
        "https://consent.youtube.com/m?continue=https://www.youtube.com/",
        "Sign in to confirm you're not a bot",
        "Sign in to confirm you\u2019re not a bot",
        "Our systems have detected unusual traffic from your computer network",
        '<div class="g-recaptcha" data-sitekey="abc"></div>',
    ],
)
def test_looks_like_captcha_detects_modern_google_challenges(sample: str):
    assert NoQuotaStreamChecker._looks_like_captcha(sample) is True


def test_captcha_cooldown_escalates_preserves_cookies_and_fails_closed(monkeypatch):
    monkeypatch.setenv("YT_CAPTCHA_COOLDOWN_BASE_SEC", "900")
    checker = _bare_checker()
    c1 = checker._register_captcha_hit()
    c2 = checker._register_captcha_hit()
    assert 930.0 <= c1 <= 1080.0
    assert 1830.0 <= c2 <= 1980.0
    checker.session.cookies.clear.assert_not_called()

    # Must return immediately during cooldown without sleeping or issuing HTTP requests.
    with patch("time.sleep") as sleep_mock:
        res = checker.check_channel_for_live("UC_TEST", "Test")
    sleep_mock.assert_not_called()
    checker.session.get.assert_not_called()
    assert res["rate_limited"] is True
    assert res["captcha"] is True


def test_strict_live_indicators_scrape_floor_and_false_live_suppression(monkeypatch):
    monkeypatch.setenv("YT_STREAM_API_VERIFY", "false")
    monkeypatch.setenv("YOUTUBE_API_ENABLED", "false")
    monkeypatch.setenv("YT_NO_QUOTA_MIN_CHANNEL_INTERVAL_SEC", "180")
    monkeypatch.setenv("YT_FALSE_LIVE_COOLDOWN_SEC", "900")
    checker = _bare_checker()
    checker._anti_detection_delay = MagicMock()
    checker._get_random_headers = MagicMock(return_value={})

    resp = checker.session.get.return_value
    resp.status_code = 200
    resp.url = "https://www.youtube.com/channel/UC_OFFLINE/live"
    resp.headers = {}
    # Weak sidebar strings must NOT trigger false-positive live stream.
    resp.text = '<span>LIVE</span> "text":"LIVE" 12 watching now "videoId":"fakeVid1234"'
    assert checker.check_channel_for_live("UC_OFFLINE", "Offline") is None

    # Immediate repeat scrape blocked by per-channel interval floor.
    assert checker.session.get.call_count == 2  # /live + /streams once
    assert checker.check_channel_for_live("UC_OFFLINE", "Offline") is None
    assert checker.session.get.call_count == 2

    # Strong indicator with suppressed false-live video ID must not fire.
    checker.record_false_live_video("JB5VULMRP5I", "UC_CH2", cooldown_sec=900)
    assert checker._is_false_live_suppressed("JB5VULMRP5I") is True


def test_daemon_rectify_backoff_and_3_strike_circuit_breaker(monkeypatch):
    monkeypatch.setenv("YT_RECTIFY_RELAPSE_WINDOW_SEC", "900")
    monkeypatch.setenv("YT_RECTIFY_MAX_CONSECUTIVE", "3")
    dae = object.__new__(AutoModeratorDAE)
    dae._live_stream_pending = False
    dae._live_chat_active = False

    rect_mock = MagicMock(return_value={"rectified": True, "action": "verified_clean_studio_surface"})
    with patch("modules.communication.livechat.src.studio_stall.rectify_safe_studio_stall", rect_mock):
        # Strike 1 succeeds and sets ~5m cooldown.
        assert asyncio.run(dae._try_rectify_stalled_browser("chrome")) is True
        assert rect_mock.call_count == 1
        # Immediate retry blocked by cooldown (no browser call).
        assert asyncio.run(dae._try_rectify_stalled_browser("chrome")) is False
        assert rect_mock.call_count == 1

        # Simulate cooldown elapsed but still inside 15m relapse window -> Strike 2.
        dae._rectify_backoff_state["chrome"]["cooldown_until"] = time.time() - 1
        assert asyncio.run(dae._try_rectify_stalled_browser("chrome")) is True
        assert rect_mock.call_count == 2

        # Simulate cooldown elapsed again -> Strike 3 trips 60m circuit breaker & returns False.
        dae._rectify_backoff_state["chrome"]["cooldown_until"] = time.time() - 1
        assert asyncio.run(dae._try_rectify_stalled_browser("chrome")) is False
        assert dae._rectify_backoff_state["chrome"]["consecutive"] == 3
        assert dae._rectify_backoff_state["chrome"]["cooldown_until"] - time.time() > 2500.0


def test_comment_breaks_default_on_bounded_and_opt_out(monkeypatch):
    monkeypatch.delenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", raising=False)
    monkeypatch.delenv("YT_COMMENT_ALLOW_OFF_DAY_BREAK", raising=False)
    dae = object.__new__(CommentEngagementDAE)
    dae._sessions_since_long_break = 6
    dae._on_break_until = 0
    dae._last_break_reason = None
    assert dae._should_take_break(10) is True
    for _ in range(30):
        dur, reason = dae._calculate_break_duration()
        assert reason != "off_day"
        assert 15 * 60 <= dur <= 6 * 3600

    monkeypatch.setenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "false")
    assert dae._should_take_break(10) is False


def test_pure_evaluate_antibot_scrape_gate_priority_order():
    from modules.platform_integration.stream_resolver.src.no_quota_antibot_pacing import (
        SCRAPE_ALLOW,
        SCRAPE_BLOCK_CAPTCHA,
        SCRAPE_BLOCK_CHANNEL_FLOOR,
        SCRAPE_BLOCK_FALSE_LIVE,
        SCRAPE_BLOCK_HUMAN_BREAK,
        SCRAPE_BLOCK_RATELIMIT,
        evaluate_antibot_scrape_gate,
    )

    assert evaluate_antibot_scrape_gate(
        in_012_human_break=True,
        human_break_until_ms=500_000,
        now_ms=100_000,
        captcha_cooldown_until_ms=900_000,
        channel_ratelimit_until_ms=0,
        false_live_until_ms=0,
        last_channel_scrape_ms=0,
    ) == (SCRAPE_BLOCK_HUMAN_BREAK, 400_000)

    assert evaluate_antibot_scrape_gate(
        in_012_human_break=False,
        human_break_until_ms=0,
        now_ms=100_000,
        captcha_cooldown_until_ms=250_000,
        channel_ratelimit_until_ms=200_000,
        false_live_until_ms=0,
        last_channel_scrape_ms=0,
    ) == (SCRAPE_BLOCK_CAPTCHA, 150_000)

    assert evaluate_antibot_scrape_gate(
        in_012_human_break=False,
        human_break_until_ms=0,
        now_ms=100_000,
        captcha_cooldown_until_ms=0,
        channel_ratelimit_until_ms=160_000,
        false_live_until_ms=150_000,
        last_channel_scrape_ms=0,
    ) == (SCRAPE_BLOCK_RATELIMIT, 60_000)

    assert evaluate_antibot_scrape_gate(
        in_012_human_break=False,
        human_break_until_ms=0,
        now_ms=100_000,
        captcha_cooldown_until_ms=0,
        channel_ratelimit_until_ms=0,
        false_live_until_ms=140_000,
        last_channel_scrape_ms=0,
    ) == (SCRAPE_BLOCK_FALSE_LIVE, 40_000)

    assert evaluate_antibot_scrape_gate(
        in_012_human_break=False,
        human_break_until_ms=0,
        now_ms=100_000,
        captcha_cooldown_until_ms=0,
        channel_ratelimit_until_ms=0,
        false_live_until_ms=0,
        last_channel_scrape_ms=10_000,
        min_channel_interval_ms=180_000,
        jitter_bp=10_000,
    ) == (SCRAPE_BLOCK_CHANNEL_FLOOR, 90_000)

    assert evaluate_antibot_scrape_gate(
        in_012_human_break=False,
        human_break_until_ms=0,
        now_ms=300_000,
        captcha_cooldown_until_ms=0,
        channel_ratelimit_until_ms=0,
        false_live_until_ms=0,
        last_channel_scrape_ms=100_000,
        min_channel_interval_ms=180_000,
        jitter_bp=10_000,
    ) == (SCRAPE_ALLOW, 0)


def test_shared_012_digital_twin_cooldown_blocks_no_quota_scraping_and_wakes_on_live_override(
    monkeypatch, tmp_path
):
    from modules.infrastructure.shared_utilities.delay_utils import (
        O12DigitalTwinPacer,
        get_012_pacer,
    )

    state_file = tmp_path / "shared_012_break.json"
    monkeypatch.setenv("YT_012_BREAK_STATE_FILE", str(state_file))
    monkeypatch.setenv("YT_012_COOLDOWNS_ENABLED", "true")
    monkeypatch.setenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "true")

    pacer = O12DigitalTwinPacer(state_file)
    roll = pacer.roll_session_cooldown(
        units_in_session=3,
        trigger_roll_bp=500,
        tier_roll_bp=5000,
        dur_roll_bp=5000,
    )
    assert roll["on_break"] is True
    assert roll["reason"] in {"short", "medium", "long", "very_long"}
    assert roll["wait_sec"] >= 900.0

    # Global singleton reads the shared persisted break ledger and gates NoQuotaStreamChecker
    assert get_012_pacer().get_active_cooldown()[0] is True
    # Live broadcast / manual trigger override wakes immediately
    assert get_012_pacer().get_active_cooldown(live_override=True) == (False, 0.0, None)

    checker = _bare_checker()
    with patch("time.sleep") as sleep_mock:
        res = checker.check_channel_for_live("UC_FOUND_TEST", "FoundUps")
    sleep_mock.assert_not_called()
    checker.session.get.assert_not_called()
    assert res["skipped"] is True
    assert res["reason"] == "012_human_break"
    assert res["cooldown"] > 0

    # Manual StreamTrigger clear_active_cooldown wakes NoQuotaStreamChecker immediately
    get_012_pacer().clear_active_cooldown(reason="stream_trigger", surface="all")
    assert get_012_pacer().get_active_cooldown(surface="discovery") == (False, 0.0, None)
    live_resp = MagicMock()
    live_resp.status_code = 200
    live_resp.url = "https://www.youtube.com/@FoundUps/live"
    live_resp.headers = {}
    live_resp.text = "<html>offline</html>"
    checker.session.get.return_value = live_resp
    checker._anti_detection_delay = MagicMock()
    assert checker.check_channel_for_live("UCSNTUXjAgpd4sgWYP0xoJgw", "FoundUps") is None
    assert checker.session.get.call_count >= 1


def test_comment_cooldown_skips_phase1_comments_without_starving_phase2_indexing_and_isolates_break_file(
    monkeypatch, tmp_path
):
    from unittest.mock import AsyncMock
    from modules.infrastructure.shared_utilities.delay_utils import get_012_pacer

    state_file = tmp_path / "comment_break.json"
    monkeypatch.setenv("YT_012_BREAK_STATE_FILE", str(state_file))
    monkeypatch.setenv("YT_012_COOLDOWNS_ENABLED", "true")
    monkeypatch.setenv("YT_COMMENT_RANDOM_BREAKS_ENABLED", "true")

    # CommentEngagementDAE load/save routes through YT_012_BREAK_STATE_FILE (never hardcoded repo .break_state.json)
    c_dae = object.__new__(CommentEngagementDAE)
    c_dae._on_break_until = time.time() + 1800.0
    c_dae._sessions_since_long_break = 2
    c_dae._last_break_reason = "short"
    c_dae._total_breaks_taken = 1
    c_dae._save_break_state()
    assert state_file.is_file()

    # Opt-in off_day probability in standalone _calculate_break_duration stays ~5% (never 50%)
    monkeypatch.setenv("YT_COMMENT_ALLOW_OFF_DAY_BREAK", "true")
    c_dae._sessions_since_long_break = 1
    off_days = sum(1 for _ in range(200) if c_dae._calculate_break_duration()[1] == "off_day")
    assert off_days < 35

    # Active comment break skips PHASE 1 comments while PHASE 2 Ask Studio Indexing still runs!
    dae = object.__new__(AutoModeratorDAE)
    dae.multi_channel_coordinator = MagicMock()
    dae.multi_channel_coordinator.run_browser_engagement = AsyncMock(return_value=0)
    dae._shorts_scheduler_available = False
    dae._skill_trigger = None
    dae._shorts_total_cycles = 0
    dae._shorts_total_scheduled = 0
    dae._shorts_last_cycle_result = None

    idx_mock = AsyncMock(return_value={"indexed": 1})

    async def _stop_sleep(*_a, **_kw):
        raise asyncio.CancelledError()

    monkeypatch.setenv("YT_COMMENTS_ENABLED", "true")
    monkeypatch.setenv("YT_VIDEO_INDEXING_ENABLED", "true")
    monkeypatch.setenv("YT_SHORTS_SCHEDULING_ENABLED", "false")
    monkeypatch.setenv("YT_VIDEO_LAB_DAILY_FEEDER_ENABLED", "false")
    monkeypatch.setenv("LN_FEED_ENGAGEMENT_ENABLED", "false")

    with patch("modules.ai_intelligence.video_indexer.src.studio_ask_indexer.run_video_indexing_cycle", idx_mock), \
         patch("modules.communication.livechat.src.auto_moderator_dae.asyncio.sleep", side_effect=_stop_sleep):
        with pytest.raises(asyncio.CancelledError):
            asyncio.run(dae._browser_engagement_loop("edge", MagicMock(), 5, "subprocess", 10))

    dae.multi_channel_coordinator.run_browser_engagement.assert_not_called()
    idx_mock.assert_called_once()
    get_012_pacer().clear_active_cooldown(reason="cleanup", surface="all")


def test_streams_tab_302_sorry_redirect_triggers_captcha_cooldown(monkeypatch):
    monkeypatch.setenv("YT_STREAM_API_VERIFY", "false")
    monkeypatch.setenv("YOUTUBE_API_ENABLED", "false")
    checker = _bare_checker()
    checker._anti_detection_delay = MagicMock()
    checker._get_random_headers = MagicMock(return_value={})

    live_resp = MagicMock()
    live_resp.status_code = 200
    live_resp.url = "https://www.youtube.com/@FoundUps/live"
    live_resp.headers = {}
    live_resp.text = "<html>quiet channel page</html>"

    streams_resp = MagicMock()
    streams_resp.status_code = 302
    streams_resp.url = "https://www.youtube.com/channel/UCSNTUXjAgpd4sgWYP0xoJgw/streams"
    streams_resp.headers = {"Location": "https://www.google.com/sorry/index?continue=https://www.youtube.com"}
    streams_resp.text = ""

    checker.session.get.side_effect = [live_resp, streams_resp]
    res = checker.check_channel_for_live("UCSNTUXjAgpd4sgWYP0xoJgw", "FoundUps")
    assert res["rate_limited"] is True
    assert res["captcha"] is True
    assert checker.consecutive_captcha_count == 1
    assert checker.captcha_cooldown_until is not None


def test_stream_discovery_skips_duplicate_4channel_scan_when_session_cache_empty():
    from modules.communication.livechat.src.stream_discovery_service import StreamDiscoveryService

    svc = StreamDiscoveryService(service=None)
    resolver = MagicMock()
    resolver._get_channel_display_name.side_effect = lambda cid: cid
    resolver.resolve_stream.return_value = None
    svc.stream_resolver = resolver

    with patch(
        "modules.communication.livechat.src.stream_discovery_service.SessionUtils.load_cache",
        return_value={},
    ), patch.object(svc, "_get_channels_to_check", return_value=["UC_1", "UC_2", "UC_3", "UC_4"]):
        assert svc.find_livestream() is None

    # Must check each of the 4 channels ONCE (never resolve_stream(None) + 4 more)
    assert resolver.resolve_stream.call_count == 4
    assert [c.args[0] for c in resolver.resolve_stream.call_args_list] == ["UC_1", "UC_2", "UC_3", "UC_4"]


def test_012_non_metronome_poll_and_reaction_jitter():
    from modules.communication.livechat.src.stream_trigger import create_intelligent_delay
    from modules.infrastructure.foundups_selenium.src.human_behavior import HumanBehavior

    hb = HumanBehavior(driver=None)
    reaction_samples = [hb.human_delay(1.0, 0.5) for _ in range(40)]
    assert all(0.5 <= s <= 1.5 for s in reaction_samples)
    assert len({round(s, 4) for s in reaction_samples}) > 25

    poll_samples = [create_intelligent_delay(0, has_trigger=True, min_delay=30.0) for _ in range(30)]
    assert all(25.8 <= p <= 37.2 for p in poll_samples)
    assert len({round(p, 4) for p in poll_samples}) > 20


