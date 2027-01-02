# -*- coding: utf-8 -*-
"""LiveChat end-to-end routing, channel gating, batch dedupe, and suppressed-send tests for `!GEOZE`."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import AsyncMock, MagicMock
import pytest

from modules.communication.livechat.src.livechat_core import LiveChatCore
from modules.gamification.games.src.geoze_mud_db import (
    get_geoze_mud_store,
    reset_geoze_mud_store_for_tests,
)
from modules.infrastructure.database.src.db_manager import DatabaseManager

MOVE2JAPAN_ID = "UC-LSSlOZwpGIRIYihaz8zCw"
FOUNDUPS_ID = "UCSNTUXjAgpd4sgWYP0xoJgw"
SYNTH_BOT_ID = "UC-LSSlOZwpGIRIYihaz8zCw"
SYNTH_CHAT_ID = "LC_M2J_BATCH_01"


@pytest.fixture
def isolated_livechat_geoze(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "livechat_geoze.sqlite3"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_ENGINE", "sqlite")
    monkeypatch.setenv("FOUNDUPS_DB_PATH", str(db_file))
    monkeypatch.setenv("GEOZE_PLAYER_COOLDOWN_MS", "0")
    monkeypatch.setenv("YT_LIVECHAT_ENGAGE_MODS_ONLY", "true")
    DatabaseManager.reset_for_tests()
    reset_geoze_mud_store_for_tests()
    yield db_file
    reset_geoze_mud_store_for_tests()
    DatabaseManager.reset_for_tests()


def _make_raw_yt_item(
    msg_id: str,
    text: str,
    *,
    author_id: str = "UC_VIEWER_01",
    display_name: str = "ViewerOne",
    live_chat_id: str = SYNTH_CHAT_ID,
    published_at: Optional[str] = None,
    is_mod: bool = False,
    is_owner: bool = False,
    is_member: bool = False,
    capture_only: bool = False,
) -> Dict[str, Any]:
    ts = published_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    item: Dict[str, Any] = {
        "id": msg_id,
        "snippet": {
            "liveChatId": live_chat_id,
            "displayMessage": text,
            "publishedAt": ts,
        },
        "authorDetails": {
            "channelId": author_id,
            "displayName": display_name,
            "isChatModerator": is_mod,
            "isChatOwner": is_owner,
            "isChatSponsor": is_member,
        },
    }
    if capture_only:
        item["_capture_only"] = True
    return item


def _build_fake_core(receiving_channel_id: Optional[str]) -> Tuple[LiveChatCore, List[str]]:
    youtube = MagicMock()
    core = LiveChatCore(youtube_service=youtube, video_id="vid_synth_1", live_chat_id=SYNTH_CHAT_ID)
    core.channel_id = receiving_channel_id
    core.bot_channel_id = SYNTH_BOT_ID if receiving_channel_id == MOVE2JAPAN_ID else receiving_channel_id
    core.message_processor.channel_id = receiving_channel_id
    core.message_processor.channel_name = "Move2Japan"
    core.message_processor.stream_title = "Move2Japan Live"
    core.message_processor._await_intelligent_reply = AsyncMock(
        side_effect=AssertionError("LLM model must NEVER be invoked for !geoze")
    )
    core.message_processor.agentic_engine.generate_agentic_response = MagicMock(
        side_effect=AssertionError("Legacy agentic engine must NEVER be invoked for !geoze")
    )
    core.intelligent_throttle = None
    core.memory_manager.store_message = MagicMock()

    sent: List[str] = []
    core.chat_sender.live_chat_id = SYNTH_CHAT_ID
    core.chat_sender.bot_channel_id = core.bot_channel_id

    async def fake_send(message_text: str, response_type: str = "general", skip_delay: bool = False) -> bool:
        snap = getattr(message_text, "destination_snapshot", None)
        if snap is not None and snap != (core.chat_sender.live_chat_id, core.chat_sender.bot_channel_id):
            return False
        sent.append(str(message_text))
        return True

    core.chat_sender.send_message = AsyncMock(side_effect=fake_send)
    return core, sent


def test_default_off_wrong_channel_missing_owner_and_spoofed_persona_stay_silent(
    isolated_livechat_geoze: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    # 1. Default-off (`GEOZE_LIVECHAT_ENABLED` unset) -> silent even on Move2Japan
    monkeypatch.delenv("GEOZE_LIVECHAT_ENABLED", raising=False)
    core_off, sent_off = _build_fake_core(MOVE2JAPAN_ID)
    asyncio.run(core_off.process_message_batch([_make_raw_yt_item("m_off_1", "!geoze")]))
    assert sent_off == []
    assert get_geoze_mud_store().get_player_snapshot(MOVE2JAPAN_ID, "UC_VIEWER_01") is None

    # 2. Enabled, but wrong channel (`FOUNDUPS_ID` with misleading persona/title/author "Move2Japan") -> silent!
    monkeypatch.setenv("GEOZE_LIVECHAT_ENABLED", "true")
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan")
    core_wrong, sent_wrong = _build_fake_core(FOUNDUPS_ID)
    core_wrong.message_processor.persona_key = "move2japan"
    asyncio.run(
        core_wrong.process_message_batch([
            _make_raw_yt_item("m_wrong_1", "!GEOZE", display_name="Move2Japan", is_mod=True),
        ])
    )
    assert sent_wrong == []
    assert get_geoze_mud_store().get_player_snapshot(FOUNDUPS_ID, "UC_VIEWER_01") is None

    # 3. Missing owner (`channel_id=None`) -> silent!
    core_none, sent_none = _build_fake_core(None)
    asyncio.run(core_none.process_message_batch([_make_raw_yt_item("m_none_1", "!geoze")]))
    assert sent_none == []

    # 4. Multi-channel `GEOZE_ALLOWED_CHANNELS="move2japan,foundups"` authorizes FoundUps cleanly by ID
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan,foundups")
    core_fup, sent_fup = _build_fake_core(FOUNDUPS_ID)
    asyncio.run(core_fup.process_message_batch([_make_raw_yt_item("m_fup_1", "!GEOZE")]))
    assert len(sent_fup) == 1 and "GEOZE" in sent_fup[0]


def test_roles_collision_isolation_batch_filters_duplicate_replay_and_suppressed_send(
    isolated_livechat_geoze: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEOZE_LIVECHAT_ENABLED", "true")
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan")
    core, sent = _build_fake_core(MOVE2JAPAN_ID)

    # First-poll `_capture_only` and stale (>300s old) `!geoze` items are NEVER executed
    stale_ts = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
    asyncio.run(
        core.process_message_batch([
            _make_raw_yt_item("m_cap", "!geoze", author_id="UC_V1", capture_only=True),
            _make_raw_yt_item("m_stale", "!geoze", author_id="UC_V1", published_at=stale_ts),
        ])
    )
    assert sent == []
    assert get_geoze_mud_store().get_player_snapshot(MOVE2JAPAN_ID, "UC_V1") is None

    # Viewer, Member, Moderator, and Owner ALL play independent lives (`same display_name`, distinct `author_id`)
    roles_batch = [
        _make_raw_yt_item("m_r1", "  !GEOZE  ", author_id="UC_ROLE_USER", display_name="SameName"),
        _make_raw_yt_item("m_r2", "!geoze graze", author_id="UC_ROLE_MEM", display_name="SameName", is_member=True),
        _make_raw_yt_item("m_r3", "!Geoze Hunt", author_id="UC_ROLE_MOD", display_name="SameName", is_mod=True),
        _make_raw_yt_item("m_r4", "!GEOZE actions", author_id="UC_ROLE_OWN", display_name="SameName", is_owner=True),
    ]
    asyncio.run(core.process_message_batch(roles_batch))
    assert len(sent) == 4
    assert all(len(msg) <= 200 for msg in sent)
    assert get_geoze_mud_store().get_player_snapshot(MOVE2JAPAN_ID, "UC_ROLE_USER")["turn_version"] == 1
    assert get_geoze_mud_store().get_player_snapshot(MOVE2JAPAN_ID, "UC_ROLE_MEM")["turn_version"] == 2

    # Embedded `fc @name` or `!research` inside `!geoze ...` returns bounded `!geoze` usage (never calls FC or PQN)
    sent.clear()
    core.message_processor._handle_factcheck = AsyncMock(side_effect=AssertionError("FC hijacked !geoze"))
    core.message_processor._handle_pqn_research = MagicMock(side_effect=AssertionError("PQN hijacked !geoze"))
    asyncio.run(
        core.process_message_batch([
            _make_raw_yt_item("m_emb_1", "!geoze fc @Someone", author_id="UC_ROLE_MOD", is_mod=True),
            _make_raw_yt_item("m_emb_2", "!geoze !research", author_id="UC_ROLE_MOD", is_mod=True),
        ])
    )
    assert len(sent) == 2 and all("GEOZE MUD:" in s for s in sent)

    # Suffix lookalike `!geozex` is NOT claimed as `!geoze`
    assert core.message_processor._check_whack_command("!geozex") is False
    assert core.message_processor._check_m2j_command("!m2j") is True
    assert core.message_processor._check_m2j_command("!geoze") is False

    # Duplicate replay across a fresh `LiveChatCore` instance (cleared in-memory IDs) spends 0 turns & emits 0 messages
    sent.clear()
    ver_before = get_geoze_mud_store().get_player_snapshot(MOVE2JAPAN_ID, "UC_ROLE_MEM")["turn_version"]
    core2, sent2 = _build_fake_core(MOVE2JAPAN_ID)
    asyncio.run(
        core2.process_message_batch([
            _make_raw_yt_item("m_r2", "!geoze graze", author_id="UC_ROLE_MEM", display_name="SameName", is_member=True),
        ])
    )
    assert sent2 == []
    assert get_geoze_mud_store().get_player_snapshot(MOVE2JAPAN_ID, "UC_ROLE_MEM")["turn_version"] == ver_before

    # Stream destination change mid-delivery suppresses send, and `!geoze stats` recovers persisted state!
    core3, sent3 = _build_fake_core(MOVE2JAPAN_ID)
    orig_gen = core3.message_processor.generate_response

    async def gen_and_switch_stream(processed_msg: Dict[str, Any]):
        out = await orig_gen(processed_msg)
        core3.chat_sender.live_chat_id = "LC_DIFFERENT_STREAM_99"
        core3.live_chat_id = "LC_DIFFERENT_STREAM_99"
        return out

    core3.message_processor.generate_response = gen_and_switch_stream  # type: ignore[method-assign]
    asyncio.run(
        core3.process_message_batch([
            _make_raw_yt_item("m_sup_1", "!geoze sip", author_id="UC_ROLE_USER", display_name="ViewerOne"),
        ])
    )
    assert sent3 == []  # suppressed because stream changed after snapshot!
    # Recover state on restored stream via `!geoze stats`
    core4, sent4 = _build_fake_core(MOVE2JAPAN_ID)
    asyncio.run(
        core4.process_message_batch([
            _make_raw_yt_item("m_rec_1", "!geoze stats", author_id="UC_ROLE_USER", display_name="ViewerOne"),
        ])
    )
    assert len(sent4) == 1 and "GEOZE L1" in sent4[0]


def test_async_startup_lazy_bot_id_and_oauth_rotation_deliver_geoze_replies(
    isolated_livechat_geoze: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEOZE_LIVECHAT_ENABLED", "true")
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan")
    monkeypatch.setenv("YT_LIVECHAT_DRY_RUN", "false")

    async def _exercise() -> None:
        yt1 = MagicMock()
        yt1.channels.return_value.list.return_value.execute.return_value = {"items": [{"id": MOVE2JAPAN_ID}]}
        inserted_payloads: List[Dict[str, Any]] = []
        yt1.liveChatMessages.return_value.insert.return_value.execute.side_effect = (
            lambda: {"id": f"sent_{len(inserted_payloads)}"}
        )

        def _capture_insert(**kwargs: Any):
            inserted_payloads.append(kwargs)
            m = MagicMock()
            m.execute.return_value = {"id": f"sent_{len(inserted_payloads)}"}
            return m

        yt1.liveChatMessages.return_value.insert.side_effect = _capture_insert

        # Construct inside running event loop so LiveChatCore skips sync _get_bot_channel_id (leaving bot_channel_id=None)
        core = LiveChatCore(youtube_service=yt1, video_id="vid_async_1", live_chat_id=SYNTH_CHAT_ID)
        assert core.bot_channel_id is None and core.chat_sender.bot_channel_id is None
        core.channel_id = MOVE2JAPAN_ID
        core.message_processor.channel_id = MOVE2JAPAN_ID
        core.message_processor.channel_name = "Move2Japan"
        core.intelligent_throttle = None
        core.memory_manager.store_message = MagicMock()
        core.chat_sender.random_delay_enabled = False
        core.chat_sender.min_global_delay = 0.0
        core.chat_sender.last_any_message_time = 0.0

        # 1. Async startup with bot_channel_id=None resolves lazily BEFORE snapshot and delivers!
        await core.process_message_batch([
            _make_raw_yt_item("m_lazy_1", "!GEOZE", author_id="UC_ASYNC_P1", display_name="PlayerLazy"),
        ])
        assert len(inserted_payloads) == 1
        assert core.chat_sender.bot_channel_id == MOVE2JAPAN_ID and core.bot_channel_id == MOVE2JAPAN_ID

        # 2a. Valid OAuth token refresh resetting chat_sender.bot_channel_id = None -> re-resolves MOVE2JAPAN_ID & delivers!
        yt2 = MagicMock()
        yt2.channels.return_value.list.return_value.execute.return_value = {"items": [{"id": MOVE2JAPAN_ID}]}
        yt2.liveChatMessages.return_value.insert.side_effect = _capture_insert
        core.chat_sender.update_youtube_service(yt2)
        assert core.chat_sender.bot_channel_id is None
        core.chat_sender.last_any_message_time = 0.0

        await core.process_message_batch([
            _make_raw_yt_item("m_rot_1", "!geoze graze", author_id="UC_ASYNC_P1", display_name="PlayerLazy"),
        ])
        assert len(inserted_payloads) == 2
        assert core.chat_sender.bot_channel_id == MOVE2JAPAN_ID and core.bot_channel_id == MOVE2JAPAN_ID

        # 2b. Foreign-account rotation mismatch -> synced bot_channel_id triggers account-mismatch block (0 inserts)
        yt3 = MagicMock()
        yt3.channels.return_value.list.return_value.execute.return_value = {"items": [{"id": FOUNDUPS_ID}]}
        yt3.liveChatMessages.return_value.insert.side_effect = _capture_insert
        core.chat_sender.update_youtube_service(yt3)
        core.chat_sender.last_any_message_time = 0.0
        await core.process_message_batch([
            _make_raw_yt_item("m_rot_bad", "!geoze sip", author_id="UC_ASYNC_P1", display_name="PlayerLazy"),
        ])
        assert len(inserted_payloads) == 2

    asyncio.run(_exercise())
