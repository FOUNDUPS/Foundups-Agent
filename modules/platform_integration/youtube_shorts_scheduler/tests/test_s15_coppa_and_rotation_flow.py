"""Offline regression suite for YT-DAE-S15: COPPA policy, passive tab cleanup, 0-page recovery, and rotation flow."""

import asyncio
import json
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from modules.ai_intelligence.video_indexer.src.copy_review import (
    build_seo_ask_prompt,
    compose_seo_copy,
    no_ad_appeal_enabled,
    sanitize_coppa_kids_metadata,
    select_related_longform_video,
)
from modules.communication.livechat.src.ooda_activity_signal import (
    close_passive_auxiliary_tabs,
    is_passive_auxiliary_tab_url,
)
from modules.communication.livechat.src import studio_stall
from modules.infrastructure.shared_utilities import youtube_channel_registry as reg
from modules.platform_integration.youtube_shorts_scheduler.src import schedule_inventory as inv
from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import (
    build_index_metadata_context,
)


KIDS_CID = "UCfo9NxwyjAQvaVn3cEjXT4g"
HORNET_CID = "UC_lY08knSkEV5FCZj9Xf37A"
FOUNDUPS_CID = "UCSNTUXjAgpd4sgWYP0xoJgw"
M2J_CID = "UC-LSSlOZwpGIRIYihaz8zCw"


def test_coppa_channel_policy_and_role_defaults(monkeypatch):
    # Declarative normalization: made_for_kids=True defaults comments & live_check to False without hardcoding keys.
    norm_kids = reg._normalize_channel(
        {
            "key": "synthetic_kids_club",
            "id": KIDS_CID,
            "name": "Synthetic Kids Club",
            "browser": {"comment_browser": "edge", "preferred_port": 9223, "account_section": 1},
            "shorts": {"made_for_kids": True},
        }
    )
    assert norm_kids["coppa_made_for_kids"] is True
    assert norm_kids["roles"]["comments"] is False
    assert norm_kids["roles"]["live_check"] is False
    assert norm_kids["roles"]["shorts"] is True
    assert norm_kids["roles"]["indexing"] is True

    # Non-kids channel preserves default comments=True and live_check=True.
    norm_adult = reg._normalize_channel(
        {
            "key": "synthetic_general",
            "id": M2J_CID,
            "name": "Synthetic General",
            "shorts": {"made_for_kids": False},
        }
    )
    assert norm_adult["coppa_made_for_kids"] is False
    assert norm_adult["roles"]["comments"] is True
    assert norm_adult["roles"]["live_check"] is True

    policy = reg.coppa_feature_policy(channel_entry=norm_kids)
    assert policy == {
        "coppa_made_for_kids": True,
        "audience_made_for_kids": True,
        "comments_allowed": False,
        "live_chat_allowed": False,
        "personalized_ads_appeal_allowed": False,
        "external_social_promo_allowed": False,
        "related_video_popup_allowed": False,
        "engagement_ctas_allowed": False,
    }

    # Defense-in-depth: MultiChannelCoordinator never includes a COPPA kids channel even if roles.comments were True.
    import modules.communication.livechat.src.multi_channel_coordinator as mcc

    forced_kids = dict(norm_kids, roles={**norm_kids["roles"], "comments": True})
    monkeypatch.setattr(mcc, "get_rotation_order", lambda role=None: ["foundups", "synthetic_kids_club"])
    monkeypatch.setattr(
        mcc,
        "get_channels",
        lambda role=None: [
            reg._normalize_channel(
                {
                    "key": "foundups",
                    "id": FOUNDUPS_CID,
                    "name": "FoundUps",
                    "browser": {"comment_browser": "edge", "preferred_port": 9223, "account_section": 1},
                }
            ),
            forced_kids,
        ],
    )
    chrome_acc, edge_acc = mcc._get_ordered_accounts_by_browser()
    assert chrome_acc == []
    assert edge_acc == [("FoundUps", FOUNDUPS_CID)]


def test_coppa_metadata_sanitization_and_related_video_suppression(tmp_path, monkeypatch):
    kids_entry = reg._normalize_channel(
        {
            "key": "us_story_time",
            "id": KIDS_CID,
            "name": "Us Story Time",
            "browser": {"comment_browser": "edge", "preferred_port": 9223, "account_section": 1},
            "shorts": {"made_for_kids": True, "description_hashtag": "#UsStoryTime"},
        }
    )
    monkeypatch.setattr(reg, "get_channels_readonly", lambda role=None: [kids_entry])

    vid = "kIdS1234567"
    prompt = build_seo_ask_prompt(
        "Bedtime Bunny Adventure",
        vid,
        content_type="short",
        channel_entry=kids_entry,
        winning_topics=["Bedtime Stories", "pedo bad token", "Gentle Folktales"],
    )
    assert "COPPA made_for_kids" in prompt
    assert "comment below" in prompt
    assert "pedo" not in prompt.lower()

    payload = json.dumps(
        {
            "source_video_id": vid,
            "content_category": "educational",
            "topics": ["Bedtime Story", "Kindness"],
            "suggested_title": "The Little Lantern Bunny Story for Bedtime",
            "viewer_description": (
                "A gentle bedtime tale about a bunny sharing a warm lantern in the forest. "
                "Comment down below your favorite animal! Turn on the notification bell! "
                "Follow us on X at https://x.com/example"
            ),
            "segments": [{"time": "0:00", "topic": "Lantern Walk", "summary": "Bunny shares light."}],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )

    clean_title, clean_desc = compose_seo_copy(
        "IMG_0012",
        "Check https://discord.gg/kids and leave a comment!",
        payload,
        vid,
        content_type="short",
        seo_issues=("seo_title_filename_or_stub", "seo_description_thin"),
        channel_key="us_story_time",
    )
    assert clean_title == "The Little Lantern Bunny Story for Bedtime"
    human_prose = clean_desc.split("[Ask Studio video index ", 1)[0]
    assert "A gentle bedtime tale about a bunny sharing a warm lantern in the forest." in human_prose
    assert "comment" not in human_prose.lower()
    assert "notification" not in human_prose.lower()
    assert re.findall(r"(?i)(?:https?://|www\.)\S+", human_prose) == []
    assert f"[Ask Studio video index {vid} " in clean_desc

    # Related video popup must be suppressed by default on COPPA kids channels.
    ch_dir = tmp_path / "us_story_time"
    ch_dir.mkdir(parents=True)
    long_id = "L0ngKids123"
    (ch_dir / f"{long_id}.json").write_text(
        json.dumps(
            {
                "video_id": long_id,
                "channel": "us_story_time",
                "content_type": "upload",
                "title": "Full Bedtime Story Collection",
                "metadata": {"topics": ["Bedtime Story", "Kindness"]},
            }
        ),
        encoding="utf-8",
    )
    short_idx = {"video_id": vid, "metadata": {"topics": ["Bedtime Story"]}}
    monkeypatch.delenv("YT_COPPA_ALLOW_RELATED_VIDEO", raising=False)
    assert select_related_longform_video("us_story_time", vid, short_idx, base_dir=tmp_path) is None

    # Also verify index_weave._finalize_metadata_context sanitizes legacy M2M descriptions on COPPA channels.
    t2, d2 = sanitize_coppa_kids_metadata(
        "Bunny Tale - Comment below!",
        "A sweet forest story.\nLeave a comment below!\nhttps://twitter.com/story\n\nM2M_CONTEXT\n{\"video_id\":\"kIdS1234567\"}",
    )
    assert t2 == "Bunny Tale"
    d2_prose = d2.split("\n\nM2M_CONTEXT\n", 1)[0]
    assert "comment" not in d2_prose.lower()
    assert re.findall(r"(?i)(?:https?://|www\.)\S+", d2_prose) == []
    assert 'M2M_CONTEXT\n{"video_id":"kIdS1234567"}' in d2
    _ = build_index_metadata_context  # imported sanity check


def test_passive_auxiliary_tab_cleanup_closes_coppa_help_video_and_ntp_fail_closed():
    assert is_passive_auxiliary_tab_url("https://support.google.com/youtube/answer/9528076?hl=en") is True
    assert is_passive_auxiliary_tab_url("https://ntp.msn.com/edge/ntp?locale=ja") is True
    assert is_passive_auxiliary_tab_url("chrome://newtab/") is True
    assert is_passive_auxiliary_tab_url("edge://newtab") is True
    assert is_passive_auxiliary_tab_url("about:blank") is True

    assert is_passive_auxiliary_tab_url("https://studio.youtube.com/video/abc123def45/edit") is False
    assert is_passive_auxiliary_tab_url("https://accounts.google.com/v3/signin") is False
    assert is_passive_auxiliary_tab_url("https://www.youtube.com/watch?v=-JzXiSkoFKw") is False

    urls_by_handle = {
        "studio-h": f"https://studio.youtube.com/channel/{KIDS_CID}/videos/short",
        "coppa-h": "https://support.google.com/youtube/answer/9528076?hl=en",
        "ntp-h": "https://ntp.msn.com/edge/ntp?sp=Bing",
    }

    class FakeDriver:
        def __init__(self, mapping):
            self.mapping = dict(mapping)
            self.current_window_handle = next(iter(self.mapping))
            self.closed_handles = []
            self.switch_to = SimpleNamespace(window=self._switch)

        @property
        def window_handles(self):
            return list(self.mapping.keys())

        @property
        def current_url(self):
            return self.mapping[self.current_window_handle]

        def _switch(self, h):
            self.current_window_handle = h

        def close(self):
            self.closed_handles.append(self.current_window_handle)
            del self.mapping[self.current_window_handle]

    drv = FakeDriver(urls_by_handle)
    aux_pages = [
        {"id": "coppa-h", "url": urls_by_handle["coppa-h"]},
        {"id": "ntp-h", "url": urls_by_handle["ntp-h"]},
    ]
    res = close_passive_auxiliary_tabs(drv, aux_pages, keep_handle="studio-h")
    assert res == {"ok": True, "handle": "studio-h", "closed": 2}
    assert drv.closed_handles == ["coppa-h", "ntp-h"]
    assert drv.current_window_handle == "studio-h"

    # Fail-closed if an operator watch/docs tab is open alongside Studio
    drv2 = FakeDriver(
        {
            "studio-h": f"https://studio.youtube.com/channel/{KIDS_CID}/videos/short",
            "watch-h": "https://www.youtube.com/watch?v=RDJkIGTIxVc",
        }
    )
    res2 = close_passive_auxiliary_tabs(
        drv2,
        [{"id": "watch-h", "url": "https://www.youtube.com/watch?v=RDJkIGTIxVc"}],
        keep_handle="studio-h",
    )
    assert res2["ok"] is False and res2["reason"] == "non_passive_auxiliary_tab_open"
    assert drv2.closed_handles == []


def test_rectify_safe_studio_stall_zero_page_spawn_aux_close_and_non_comment_pivot(monkeypatch, tmp_path):
    import modules.infrastructure.dependency_launcher.src.dae_dependencies as deps
    import modules.infrastructure.foundups_selenium.src.youtube_verification as yv
    import modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill as tas

    monkeypatch.setattr(studio_stall.time, "sleep", lambda *_: None)
    monkeypatch.setenv("YT_012_MANIFEST_STATE_FILE", str(tmp_path / "no_handoff_state.json"))

    # Case 1: Chrome :9222 has 0 page targets (only background glic target). open_devtools_page spawns recovery tab.
    target_calls = {"count": 0, "spawned": []}

    def fake_page_targets_zero(port):
        target_calls["count"] += 1
        if target_calls["count"] == 1:
            return [{"id": "glic-1", "type": "page", "url": "https://gemini.google.com/glic?hl=en-US"}]
        return [
            {"id": "glic-1", "type": "page", "url": "https://gemini.google.com/glic?hl=en-US"},
            {"id": "new-studio", "type": "page", "url": f"https://studio.youtube.com/channel/{M2J_CID}"},
        ]

    def fake_open_page(port, url="about:blank", timeout=3.0):
        target_calls["spawned"].append((port, url))
        return True

    fake_chrome_drv = SimpleNamespace(
        current_window_handle="new-studio",
        window_handles=["new-studio"],
        current_url=f"https://studio.youtube.com/channel/{M2J_CID}",
        title="Channel dashboard - YouTube Studio",
        switch_to=SimpleNamespace(window=lambda *_: None),
        execute_script=lambda *_: False,
        service=SimpleNamespace(stop=lambda: None),
    )
    monkeypatch.setattr(yv, "_page_targets", fake_page_targets_zero)
    monkeypatch.setattr(yv, "VerificationGate", lambda port: SimpleNamespace(_path=lambda: tmp_path / f"gate_{port}"))
    monkeypatch.setattr(deps, "open_devtools_page", fake_open_page)
    monkeypatch.setattr(deps, "connect_chrome_with_retry", lambda **kw: fake_chrome_drv)
    monkeypatch.setattr(
        reg,
        "group_channels_by_browser_readonly",
        lambda role=None: {
            "chrome": [
                reg._normalize_channel({"key": "move2japan", "id": M2J_CID, "name": "Move2Japan"}),
            ],
            "edge": [],
        },
    )

    out_chrome = studio_stall.rectify_safe_studio_stall("chrome")
    assert out_chrome["rectified"] is True
    assert out_chrome["action"] == "spawned_studio_tab_from_zero_page"
    assert out_chrome["spawned_zero_page"] is True
    assert target_calls["spawned"] == [(deps.CHROME_DEBUG_PORT, "https://studio.youtube.com/")]

    # Case 2: Edge :9223 stranded on Us Story Time (COPPA, comments=False) + COPPA help tab + MSN NTP tab.
    edge_tabs = {
        "studio-ust": f"https://studio.youtube.com/channel/{KIDS_CID}/videos/short",
        "coppa-help": "https://support.google.com/youtube/answer/9528076?hl=en",
        "edge-ntp": "https://ntp.msn.com/edge/ntp",
    }

    class EdgeSimDriver:
        def __init__(self):
            self.tabs = dict(edge_tabs)
            self.current_window_handle = "coppa-help"
            self.title = "Channel content - YouTube Studio"
            self.switch_to = SimpleNamespace(window=self._sw)
            self.service = SimpleNamespace(stop=lambda: None)

        @property
        def window_handles(self):
            return list(self.tabs.keys())

        @property
        def current_url(self):
            return self.tabs[self.current_window_handle]

        def _sw(self, h):
            self.current_window_handle = h

        def close(self):
            del self.tabs[self.current_window_handle]

        def execute_script(self, *_a):
            return False

    sim_edge = EdgeSimDriver()
    swapped_targets = []

    class FakeSwapper:
        def __init__(self, driver, ui_tars_verify=False):
            self.driver = driver

        async def swap_to(self, target_name, *, navigate_to_comments=True):
            swapped_targets.append((target_name, navigate_to_comments))
            self.driver.tabs["studio-ust"] = f"https://studio.youtube.com/channel/{FOUNDUPS_CID}/comments/inbox"
            return True

    edge_roster = [
        reg._normalize_channel(
            {
                "key": "foundups",
                "id": FOUNDUPS_CID,
                "name": "FoundUps",
                "browser": {"comment_browser": "edge", "preferred_port": 9223, "account_section": 1},
            }
        ),
        reg._normalize_channel(
            {
                "key": "us_story_time",
                "id": KIDS_CID,
                "name": "Us Story Time",
                "browser": {"comment_browser": "edge", "preferred_port": 9223, "account_section": 1},
                "shorts": {"made_for_kids": True},
            }
        ),
    ]
    monkeypatch.setattr(
        yv,
        "_page_targets",
        lambda port: [{"id": k, "type": "page", "url": v} for k, v in edge_tabs.items()],
    )
    monkeypatch.setattr(deps, "connect_edge_with_retry", lambda **kw: sim_edge)
    monkeypatch.setattr(
        reg,
        "group_channels_by_browser_readonly",
        lambda role=None: {"chrome": [], "edge": edge_roster},
    )
    monkeypatch.setattr(reg, "get_channels_readonly", lambda role=None: edge_roster)
    monkeypatch.setattr(tas, "TarsAccountSwapper", FakeSwapper)

    out_edge = studio_stall.rectify_safe_studio_stall("edge")
    assert out_edge["rectified"] is True
    assert out_edge["action"] == "switched_off_non_comment_channel"
    assert out_edge["from_channel_id"] == KIDS_CID
    assert out_edge["to_channel"] == "FoundUps"
    assert out_edge["closed_auxiliary_tabs"] == 2
    assert swapped_targets == [("FoundUps", True)]
    assert list(sim_edge.tabs.keys()) == ["studio-ust"]


def test_empty_channel_no_content_available_inventory_and_complete_timeout_skip(monkeypatch):
    assert "No content available" in inv.SCHEDULED_PAGE_SCRIPT
    assert ".no-content-header" in inv.SCHEDULED_PAGE_SCRIPT
    assert "No content available" in inv._PUBLIC_PAGE_SCRIPT

    monkeypatch.setattr("time.sleep", lambda *_: None)
    empty_frame = {
        "native_filtered_empty": True,
        "list_present": True,
        "filter_present": True,
        "channel_id": HORNET_CID,
        "url": f"https://studio.youtube.com/channel/{HORNET_CID}/videos/upload?filter=%5B%5D",
        "chip_texts": ["Visibility: Unlisted"],
        "search_text": "",
        "loading": False,
        "empty": True,
        "previous_page": None,
        "next_page": None,
        "rows": [],
    }
    dom = SimpleNamespace(
        driver=SimpleNamespace(
            current_window_handle="h1",
            execute_script=MagicMock(side_effect=[empty_frame, empty_frame]),
        )
    )
    unlisted_res = inv.collect_unlisted_inventory(dom, HORNET_CID, content_type="upload")
    assert unlisted_res["complete"] is True
    assert unlisted_res["video_ids"] == []
    assert unlisted_res["reason"] == "observed"

    # Complete-channel timeout must skip and demote Us Story Time even when schedule_cache is empty {}.
    import modules.platform_integration.youtube_shorts_scheduler.scripts.launch as launch_mod
    import modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals as vitals_mod
    import modules.communication.livechat.src.operator_command_queue as ocq
    import modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker as st_mod

    monkeypatch.setattr(
        vitals_mod,
        "is_channel_in_complete_timeout",
        lambda key, channel_id=None: (key == "us_story_time", 18000.0 if key == "us_story_time" else 0.0),
    )
    assert launch_mod._should_skip_channel("us_story_time", {}, channel_id=KIDS_CID) is True
    assert launch_mod._should_skip_channel("foundups", {}, channel_id=FOUNDUPS_CID) is False

    ch_lookup = {
        "us_story_time": {"key": "us_story_time", "id": KIDS_CID, "timezone": "UTC", "content_types": ["short"]},
        "foundups": {"key": "foundups", "id": FOUNDUPS_CID, "timezone": "America/New_York", "content_types": ["short"]},
    }
    monkeypatch.setattr(launch_mod, "get_channel_by_key", lambda k: ch_lookup[k])
    monkeypatch.setattr(ocq, "get_unresolved_scheduling_claims", lambda cid: [])
    monkeypatch.setattr(
        st_mod,
        "ScheduleTracker",
        lambda cid, content_type="short": SimpleNamespace(
            confirmed_future_count=lambda tz, unresolved=(): (0 if cid == KIDS_CID else 5),
            tracker_file=SimpleNamespace(exists=lambda: False),
        ),
    )
    ordered, _ = launch_mod._refill_rotation(["us_story_time", "foundups"], 20, schedule_cache={})
    assert ordered == ["foundups", "us_story_time"]


def test_comment_engagement_zero_action_streak_breaks_stalled_head_loop(monkeypatch, tmp_path):
    import modules.communication.video_comments.skillz.tars_like_heart_reply.comment_engagement_dae as ced_mod
    from modules.communication.video_comments.skillz.tars_like_heart_reply.comment_engagement_dae import (
        CommentEngagementDAE,
    )
    import modules.communication.livechat.src.automation_gates as gates

    monkeypatch.setattr(gates, "comment_stop_result", lambda: None)
    monkeypatch.setattr(ced_mod, "TELEMETRY_DIR", tmp_path)
    monkeypatch.setenv("YT_COMMENT_MAX_ZERO_ACTION_STREAK", "3")

    dae = CommentEngagementDAE.__new__(CommentEngagementDAE)
    dae.session_id = "test-zero-streak"
    dae.channel_id = M2J_CID
    dae.parent_pid = None
    dae.livechat_sender = None
    dae.use_vision = False
    dae.human = None
    dae.stats = {"comments_processed": 0, "likes": 0, "hearts": 0, "replies": 0, "errors": 0}
    dae._sessions_since_long_break = 0
    dae._should_take_break = lambda *_: False
    dae._save_break_state = lambda: None
    dae.driver = SimpleNamespace(
        current_url=f"https://studio.youtube.com/channel/{M2J_CID}/comments/inbox",
        refresh=MagicMock(),
    )
    dae._wait_for_comments_loaded = AsyncMock(return_value=4)
    dae.get_comment_count = MagicMock(return_value=4)
    dae._has_empty_inbox_indicator = MagicMock(return_value=False)
    dae._detect_012_manual_replies = AsyncMock()
    dae.comment_processor = SimpleNamespace(
        delay_multiplier=0.1,
        engage_comment=AsyncMock(
            return_value={
                "comment_idx": 1,
                "author_name": "@viewer",
                "commenter_type": "regular",
                "like": False,
                "heart": False,
                "reply": False,
            }
        ),
    )
    dae.reply_executor = SimpleNamespace(process_nested_replies=AsyncMock(return_value=[]))
    monkeypatch.setattr("asyncio.sleep", AsyncMock())

    summary = asyncio.run(dae.engage_all_comments(max_comments=0, refresh_between=True))
    # Must stop right at 3 zero-action attempts instead of spinning to 999,999 / 90m timeout!
    assert dae.comment_processor.engage_comment.await_count == 3
    assert summary["total_processed"] == 3
