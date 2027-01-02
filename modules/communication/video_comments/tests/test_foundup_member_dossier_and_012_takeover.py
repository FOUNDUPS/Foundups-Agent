# -*- coding: utf-8 -*-
"""Tests for FoundUps Member/Delegate Dossier, 012 Takeover Cooldown, Empty-Description SEO, & DAE Cube."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any, Dict

import pytest

from modules.ai_intelligence.seo_optimizer.src.studio_surface_advisor import (
    build_studio_surface_ask_prompt,
    emit_dae_cube_signal,
    inspect_studio_surface_dom,
    is_studio_row_description_missing,
    studio_surface_url,
    weave_ecosystem_seo_links,
)
from modules.communication.livechat.src.chat_memory_manager import ChatMemoryManager
from modules.communication.video_comments.skillz.skill_0_maga_mockery.executor import (
    MagaMockerySkill,
    SkillContext as TrollSkillContext,
)
from modules.communication.video_comments.skillz.tars_account_swapper.pre_task_page_guard import (
    recover_oops_and_prioritize_active_channel,
)
from modules.communication.video_comments.src.foundup_member_dossier import (
    DEFAULT_FOUNDUPS_MEMBER_MOD_IDS,
    classify_foundup_member_or_delegate,
    extract_studio_community_moderation_dom,
    parse_copied_studio_mod_channels,
    record_member_comment_event,
    record_member_livechat_event,
    save_member_delegate_roster,
)
from modules.communication.video_comments.src.moderator_lookup import ModeratorLookup
from modules.infrastructure.foundups_vision.src.o12_takeover_detector import (
    detect_012_takeover_and_cooldown,
    probe_012_browser_activity,
    record_dae_navigation,
)
from modules.infrastructure.shared_utilities.delay_utils import O12DigitalTwinPacer


def test_all_54_foundups_member_moderators_and_managing_mod_delegates_scoped_logs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert len(DEFAULT_FOUNDUPS_MEMBER_MOD_IDS) == 54
    assert "UC1deOGo-Z5hTh9bMiMmJniw" in DEFAULT_FOUNDUPS_MEMBER_MOD_IDS
    assert "UCGuHb9H1Xe-ZrKvixoD9J1w" in DEFAULT_FOUNDUPS_MEMBER_MOD_IDS

    # Studio Settings -> Community moderation -> three dots "Copy" parsing (handles raw IDs & URLs)
    copied = (
        "https://www.youtube.com/channel/UC1deOGo-Z5hTh9bMiMmJniw, "
        "UCV3Ze1N0bIqaJSAkOlf1hIA\nhttps://youtube.com/channel/UCGuHb9H1Xe-ZrKvixoD9J1w"
    )
    parsed = parse_copied_studio_mod_channels(copied)
    assert parsed == [
        "UC1deOGo-Z5hTh9bMiMmJniw",
        "UCV3Ze1N0bIqaJSAkOlf1hIA",
        "UCGuHb9H1Xe-ZrKvixoD9J1w",
    ]

    dossier_root = tmp_path / "foundup_members"
    monkeypatch.setenv("YT_FOUNDUP_MEMBER_LOG_DIR", str(dossier_root))
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)

    # Promote UC1deOGo-Z5hTh9bMiMmJniw as Managing Moderator (Delegate)
    save_member_delegate_roster(
        managing_moderators=["UC1deOGo-Z5hTh9bMiMmJniw"],
        standard_moderators=[],
        base_dir=dossier_root,
    )
    del_role = classify_foundup_member_or_delegate("UC1deOGo-Z5hTh9bMiMmJniw", base_dir=dossier_root)
    assert del_role == {
        "channel_id": "UC1deOGo-Z5hTh9bMiMmJniw",
        "foundups_role": "delegate",
        "studio_role": "managing_moderator",
    }
    mem_role = classify_foundup_member_or_delegate("UCGuHb9H1Xe-ZrKvixoD9J1w", base_dir=dossier_root)
    assert mem_role == {
        "channel_id": "UCGuHb9H1Xe-ZrKvixoD9J1w",
        "foundups_role": "foundups_member",
        "studio_role": "standard_moderator",
    }
    assert classify_foundup_member_or_delegate("UC0000000000000000000000", base_dir=dossier_root) is None

    # ModeratorLookup recognizes all 54 FoundUps Members & Delegates even when SQLite DBs are absent
    lookup = ModeratorLookup(
        db_path=tmp_path / "missing_auto_mod.db",
        chat_db_path=tmp_path / "missing_chat.db",
        conversation_dir=tmp_path / "missing_conv",
    )
    is_mod, mod_label = lookup.is_moderator("UCGuHb9H1Xe-ZrKvixoD9J1w", username="FoundUpAlly")
    assert is_mod is True and mod_label == "FoundUpAlly"

    # Random non-member chat & comment MUST NOT create individual dossier logs
    skip_chat = record_member_livechat_event(
        author_channel_id="UC0000000000000000000000",
        author_name="RandomTroll",
        message_text="noise",
        session_id="sess_1",
        base_dir=dossier_root,
    )
    assert skip_chat["captured"] is False
    assert not (dossier_root / "logs" / "UC0000000000000000000000.jsonl").exists()

    # Verified Delegate livechat & FoundUps Member comment DO write dedicated per-person logs
    mem_mgr = ChatMemoryManager(memory_dir=str(tmp_path / "livechat_mem"))
    mem_mgr.start_session("NXxowu4_BNk")
    mem_mgr.store_message("DelegateOne", "0102 holding the line!", role="MOD", author_id="UC1deOGo-Z5hTh9bMiMmJniw")
    mem_mgr.store_message("RandomViewer", "hello world", role="USER", author_id="UC9999999999999999999999")

    del_log = dossier_root / "logs" / "UC1deOGo-Z5hTh9bMiMmJniw.jsonl"
    assert del_log.is_file()
    assert not (dossier_root / "logs" / "UC9999999999999999999999.jsonl").exists()
    row1 = json.loads(del_log.read_text(encoding="utf-8").strip())
    assert row1["foundups_role"] == "delegate" and row1["surface"] == "livechat"

    c_res = record_member_comment_event(
        author_channel_id="UCGuHb9H1Xe-ZrKvixoD9J1w",
        author_name="Member54",
        comment_text="Great breakdown!",
        dae_reply="Appreciate you holding the line!",
        liked=True,
        hearted=True,
        target_channel_id="UC-LSSlOZwpGIRIYihaz8zCw",
        video_id="NXxowu4_BNk",
        base_dir=dossier_root,
    )
    assert c_res["captured"] is True
    mem_log = dossier_root / "logs" / "UCGuHb9H1Xe-ZrKvixoD9J1w.jsonl"
    row2 = json.loads(mem_log.read_text(encoding="utf-8").strip())
    assert row2["foundups_role"] == "foundups_member"
    assert row2["surface"] == "video_comment"
    assert row2["liked"] is True and row2["hearted"] is True


def test_studio_community_moderation_dom_reader_and_troll_duke_mockery() -> None:
    class _FakeSettingsDriver:
        def execute_script(self, _script: str) -> Dict[str, Any]:
            return {
                "dialog_open": True,
                "managing": ["UC1deOGo-Z5hTh9bMiMmJniw"],
                "standard": ["UCGuHb9H1Xe-ZrKvixoD9J1w"],
            }

    dom_res = extract_studio_community_moderation_dom(_FakeSettingsDriver())
    assert dom_res["dialog_open"] is True
    assert dom_res["managing_moderators"] == ["UC1deOGo-Z5hTh9bMiMmJniw"]
    assert dom_res["standard_moderators"] == ["UCGuHb9H1Xe-ZrKvixoD9J1w"]

    skill0 = MagaMockerySkill()
    assert any("is this the best you can do" in r.lower() for r in skill0.TROLL_RESPONSES)
    ctx = TrollSkillContext(
        user_id="u_troll",
        username="TrollGuy",
        comment_text="hate this channel",
        classification="MAGA_TROLL",
        confidence=0.92,
        whack_count=1,
    )
    out = skill0.execute(ctx)
    assert "#FFCPLN" in out["reply_text"]


def test_012_takeover_detection_and_ui_tars_cooldown_not_bypassed_by_live(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    state_file = tmp_path / ".break_state.json"
    monkeypatch.setenv("YT_012_BREAK_STATE_FILE", str(state_file))
    monkeypatch.setenv("YT_012_TAKEOVER_DETECT_ENABLED", "1")
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)

    import modules.infrastructure.shared_utilities.delay_utils as du_mod

    pacer = O12DigitalTwinPacer(state_path=state_file)
    monkeypatch.setattr(du_mod, "_DEFAULT_PACER", pacer)

    class _FakeTakeoverDriver:
        current_url = "https://studio.youtube.com/channel/UC_lY08knSkEV5FCZj9Xf37A"

        def execute_script(self, script: str, *args: Any) -> Any:
            if "window.__ytDaeActingUntil" in script and "window.__yt012TakeoverSensor" not in script:
                return None
            return {
                "now_ms": 100000,
                "recent_trusted_ms": 800,
                "recent_trusted_input": True,
                "trusted_key_recent": True,
                "trusted_event_count": 4,
                "document_has_focus": True,
                "editable_focused": True,
                "manual_dialog_open": True,
                "url": self.current_url,
            }

        def get_screenshot_as_png(self) -> bytes:
            return b"\x89PNG\r\n\x1a\nfake"

    drv = _FakeTakeoverDriver()
    record_dae_navigation(drv, "https://studio.youtube.com/channel/UC-LSSlOZwpGIRIYihaz8zCw")
    probe = probe_012_browser_activity(drv)
    assert probe["takeover_detected"] is True
    assert "trusted_human_input" in probe["reasons"]
    assert "manual_studio_dialog_open" in probe["reasons"]

    res = asyncio.run(detect_012_takeover_and_cooldown(drv, browser="chrome", cooldown_sec=300.0))
    assert res["takeover"] is True and res["newly_triggered"] is True
    on_tk, rem_sec, rsn = pacer.get_browser_takeover_cooldown("chrome")
    assert on_tk is True and rem_sec > 250.0 and "012_takeover" in str(rsn)
    # Edge remains independent while Chrome yields to 012
    assert pacer.get_browser_takeover_cooldown("edge")[0] is False


def test_return_to_studio_first_and_active_channel_prioritization(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import modules.infrastructure.shared_utilities.youtube_channel_registry as reg_mod

    monkeypatch.setattr(
        reg_mod,
        "get_channels_readonly",
        lambda **_kw: [
            {"key": "move2japan", "id": "UC-LSSlOZwpGIRIYihaz8zCw"},
            {"key": "undaodu", "id": "UCfHM9Fw9HD-NwiS0seD_oIA"},
            {"key": "hornethunter", "id": "UC_lY08knSkEV5FCZj9Xf37A"},
        ],
    )

    class _FakeOopsDriver:
        def __init__(self) -> None:
            self.window_handles = ["h1"]
            self.current_url = "https://studio.youtube.com/channel/UC_lY08knSkEV5FCZj9Xf37A/videos/short?sttick=0"
            self.oops = True
            self.return_clicked = False

        def switch_to_window(self, _h: str) -> None:
            pass

        def execute_script(self, script: str, *_args: Any) -> Any:
            if "permission to view this page" in script:
                return self.oops
            if "return to studio" in script:
                self.return_clicked = True
                self.oops = False
                self.current_url = "https://studio.youtube.com/channel/UCfHM9Fw9HD-NwiS0seD_oIA"
                return True
            if "CHANNEL_ID" in script:
                return "UCfHM9Fw9HD-NwiS0seD_oIA"
            return None

    drv = _FakeOopsDriver()
    ordered = recover_oops_and_prioritize_active_channel(
        drv, ["hornethunter", "move2japan", "undaodu"], sleep_sec=0.0
    )
    assert drv.return_clicked is True
    assert ordered == ["undaodu", "hornethunter", "move2japan"]


def test_missing_description_short_detection_ecosystem_links_and_studio_surfaces(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("YT_SEO_ECOSYSTEM_LINKS_ENABLED", "1")

    # Public Short N9l49lvkSzA with 955 views and empty / 'Add description' cell is caught!
    assert is_studio_row_description_missing({"video_id": "N9l49lvkSzA", "description_text": ""}) is True
    assert is_studio_row_description_missing({"video_id": "N9l49lvkSzA", "description_text": "Add description"}) is True
    assert is_studio_row_description_missing({"video_id": "N9l49lvkSzA", "description_text": "Real copy here"}) is False

    # Ecosystem links weave foundups.com, mtrout.com, and hornethunter.com before Ask Studio index block
    raw_desc = (
        "Secret of the Bees behind-the-scenes actor clip.\n\n"
        "#SecretOfTheBees #hornethuntercom\n\n"
        '[Ask Studio video index N9l49lvkSzA]\n{"source_video_id":"N9l49lvkSzA"}\n[/Ask Studio video index]'
    )
    woven = weave_ecosystem_seo_links(
        raw_desc,
        channel_key="hornethunter",
        channel_entry={"key": "hornethunter", "description_website": "https://hornethunter.com", "shorts": {"made_for_kids": False}},
    )
    from urllib.parse import urlsplit
    head, _, tail = woven.partition("[Ask Studio video index ")
    woven_hosts = {urlsplit(tok).hostname for tok in head.split() if tok.startswith("https://")}
    assert {"hornethunter.com", "foundups.com", "mtrout.com"} <= woven_hosts
    assert tail.startswith("N9l49lvkSzA]")

    # COPPA made_for_kids channels NEVER get external URLs woven
    kids_woven = weave_ecosystem_seo_links(
        "Little Shrew animated short.",
        channel_key="us_story_time",
        channel_entry={"key": "us_story_time", "shorts": {"made_for_kids": True}},
    )
    assert "http" not in kids_woven

    # Studio sidebar surfaces + Cross-DAE Switchboard Cube signal
    for surf in ("dashboard", "insights", "content_detection", "audio_library"):
        u = studio_surface_url("UC_lY08knSkEV5FCZj9Xf37A", surf)
        assert u.startswith("https://studio.youtube.com/channel/UC_lY08knSkEV5FCZj9Xf37A")
        p = build_studio_surface_ask_prompt(surf, channel_name="HornetHunter.com", winning_topics=("vespa", "bees"))
        assert surf in p

    class _FakeSurfaceDriver:
        def execute_script(self, _s: str, key: str) -> Dict[str, Any]:
            return {"surface": key, "channel_id": "UC_lY08knSkEV5FCZj9Xf37A", "url": "https://studio.youtube.com", "headings": ["Inspiration"], "item_count": 5}

    dom_info = inspect_studio_surface_dom(_FakeSurfaceDriver(), "insights")
    assert dom_info["ok"] is True and dom_info["item_count"] == 5

    sig = emit_dae_cube_signal(
        "empty_description_repaired",
        source_dae="seo_optimizer_dae",
        metadata={"channel_key": "hornethunter", "video_id": "N9l49lvkSzA"},
    )
    assert sig["emitted"] is True


def test_r3_ui_tars_bridge_in_memory_png_bytes_and_mock_driver_safety(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from unittest.mock import MagicMock
    from modules.infrastructure.foundups_vision.src.ui_tars_bridge import UITarsBridge

    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    bridge = UITarsBridge(browser_port=9223)

    class _BytesDriver:
        current_url = "https://studio.youtube.com/channel/UCSNTUXjAgpd4sgWYP0xoJgw"

        def get_screenshot_as_png(self) -> bytes:
            return b"\x89PNG\r\n\x1a\nin_mem"

    shot = asyncio.run(bridge.capture_screenshot(driver=_BytesDriver()))
    assert shot.png_bytes == b"\x89PNG\r\n\x1a\nin_mem"
    assert shot.url == "https://studio.youtube.com/channel/UCSNTUXjAgpd4sgWYP0xoJgw"
    assert not Path(shot.path).exists()

    # Non-bytes Mock driver never raises TypeError inside capture_screenshot
    mock_drv = MagicMock()
    mock_drv.current_url = "https://studio.youtube.com/"
    shot_mock = asyncio.run(bridge.capture_screenshot(driver=mock_drv))
    assert shot_mock.png_bytes is None
    assert shot_mock.url == "https://studio.youtube.com/"
