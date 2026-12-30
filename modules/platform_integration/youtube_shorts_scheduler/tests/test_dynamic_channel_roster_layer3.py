"""Layer 3 tests: Dynamic channel roster, Us Story Time / HornetHunter onboarding, and zero hardcoding."""

import json

from modules.communication.video_comments.skillz.tars_account_swapper.account_swapper_skill import TarsAccountSwapper
from modules.communication.video_comments.skillz.tars_like_heart_reply.src.comment_processor import (
    is_owned_channel,
)
from modules.infrastructure.shared_utilities import youtube_channel_registry as registry
from modules.platform_integration.youtube_shorts_scheduler.scripts import launch as launch_mod
from modules.platform_integration.youtube_shorts_scheduler.src import channel_config
from modules.platform_integration.youtube_shorts_scheduler.src.dom_automation import YouTubeStudioDOM


def test_us_story_time_and_hornethunter_onboard_dynamically_via_registry(tmp_path, monkeypatch):
    reg_file = tmp_path / "youtube_channels.json"
    reg_file.write_text(
        json.dumps({"version": 1, "channels": registry._default_channels()}),
        encoding="utf-8",
    )
    monkeypatch.setattr(registry, "_REGISTRY_PATH", reg_file)

    ok_story, _ = registry.add_channel(
        {
            "key": "us_story_time",
            "id": "UCfo9NxwyjAQvaVn3cEjXT4g",
            "name": "Us Story Time",
            "studio_label": "Us_Story_Time",
            "handle": "@Us_Story_Time",
            "timezone": "America/New_York",
            "content_types": ["short", "upload"],
            "shorts": {
                "made_for_kids": True,
                "description_template": "us_story_time",
                "description_hashtag": "#StoryTime",
            },
            "browser": {"comment_browser": "edge", "preferred_port": 9223, "account_section": 1},
        }
    )
    ok_hornet, _ = registry.add_channel(
        {
            "key": "hornethunter",
            "id": "UC_lY08knSkEV5FCZj9Xf37A",
            "name": "HornetHunter.com",
            "studio_label": "HornetHunter.com",
            "handle": "@HornetHuntercom",
            "timezone": "Asia/Tokyo",
            "content_types": ["short", "upload"],
            "shorts": {
                "made_for_kids": False,
                "description_template": "hornethunter",
                "description_hashtag": "#HornetHunter",
            },
            "browser": {"comment_browser": "chrome", "preferred_port": 9222, "account_section": 0},
        }
    )
    assert ok_story is True and ok_hornet is True

    # Force hot-reload against the newly edited active registry path
    monkeypatch.setattr(channel_config, "_LAST_REGISTRY_PATH", str(reg_file))
    monkeypatch.setattr(channel_config, "_LAST_REGISTRY_SIG", (-1, -1))
    cfg = channel_config.get_channel_config("us_story_time")
    assert cfg is not None
    assert cfg["id"] == "UCfo9NxwyjAQvaVn3cEjXT4g"
    assert cfg["made_for_kids"] is True
    assert cfg["studio_label"] == "Us_Story_Time"

    # Cross-comment loop prevention dynamically covers every registered channel & studio_label
    for label in (
        "Move2Japan",
        "antifaFM",
        "@antifaFM",
        "HornetHunter.com",
        "@HornetHuntercom",
        "Us Story Time",
        "@Us_Story_Time",
        "Us_Story_Time",
        "Foundups",
    ):
        assert is_owned_channel(label) is True, f"Expected {label!r} to be recognized as owned"
    assert is_owned_channel("RandomViewer123") is False

    # DOM oops-recovery and TarsAccountSwapper resolve both newly added channels without hardcoding
    dom = object.__new__(YouTubeStudioDOM)
    assert dom.get_target_channel_name("UCfo9NxwyjAQvaVn3cEjXT4g") == "Us_Story_Time"
    assert dom.get_target_channel_name("UC_lY08knSkEV5FCZj9Xf37A") == "HornetHunter.com"

    swapper = object.__new__(TarsAccountSwapper)
    assert swapper.CHANNELS["Us_Story_Time"]["id"] == "UCfo9NxwyjAQvaVn3cEjXT4g"
    assert swapper.CHANNELS["HornetHunter.com"]["id"] == "UC_lY08knSkEV5FCZj9Xf37A"


def test_registry_signature_hot_reload_updates_browser_channels_while_preserving_monkeypatch(monkeypatch):
    monkeypatch.setattr(launch_mod, "_LAST_BROWSER_REGISTRY_PATH", str(registry._REGISTRY_PATH))
    monkeypatch.setattr(launch_mod, "_LAST_BROWSER_REGISTRY_SIG", launch_mod.registry_signature())
    monkeypatch.setitem(launch_mod.BROWSER_CHANNELS, "edge", ["fixture_edge"])
    assert launch_mod._get_browser_channels()["edge"] == ["fixture_edge"]

    # When the active registry file signature changes on disk, hot-reload picks up new channel
    monkeypatch.setattr(launch_mod, "registry_signature", lambda: (999999, 999))
    monkeypatch.setattr(
        launch_mod,
        "get_channels_readonly",
        lambda role=None: [
            {"key": "move2japan", "browser": {"comment_browser": "chrome"}},
            {"key": "antifafm", "browser": {"comment_browser": "edge"}},
            {"key": "us_story_time", "browser": {"comment_browser": "edge"}},
            {"key": "brand_new_channel", "browser": {"comment_browser": "edge"}},
        ],
    )
    refreshed = launch_mod._get_browser_channels()
    assert "brand_new_channel" in refreshed["edge"]
