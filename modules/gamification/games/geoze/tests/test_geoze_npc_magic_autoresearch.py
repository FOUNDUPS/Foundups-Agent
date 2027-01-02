# -*- coding: utf-8 -*-
"""Tests for `GEOZE` Emoji Micro-Biosphere, Attackable Free-AI NPCs, Bio-Armor, Biotic Magic & AutoResearcher."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock
import pytest

from modules.communication.livechat.src.command_handler import CommandHandler
from modules.gamification.games.geoze.src.npc_agents import (
    generate_npc_line_with_candidate,
    talk_to_geoze_npc,
)
from modules.gamification.games.geoze.src.npc_autoresearch import (
    GeozeNpcAutoResearcher,
    NpcCandidateModel,
    run_npc_character_autoresearch,
    score_npc_character_reply,
)
from modules.gamification.games.geoze.src.world_lore import (
    ARMOR_TIERS,
    BIOTIC_ARTS,
    MICRO_NPCS,
    RELIC_ITEMS,
    ROOM_LORE,
    WORLD_EVENTS,
)
from modules.gamification.games.src.blood_games_bridge import geoze_wasm_init, geoze_wasm_step
from modules.gamification.games.src.geoze_mud_db import GeozeMudStore, reset_geoze_mud_store_for_tests
from modules.gamification.games.src.geoze_mud_kernel import (
    GEOZE_CMD_ATTACK,
    GEOZE_CMD_EAST,
    GEOZE_CMD_FLASH,
    GEOZE_CMD_MOLT,
    GEOZE_CMD_SNARE,
    GEOZE_CMD_SQUIRT,
    unpack_geoze_meta,
    unpack_geoze_state,
)
from modules.infrastructure.database.src.db_manager import DatabaseManager

SYNTH_M2J_ID = "UC-LSSlOZwpGIRIYihaz8zCw"
SYNTH_CHAT = "LC_GEOZE_RPG_01"


@pytest.fixture
def isolated_rpg_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    db_file = tmp_path / "geoze_rpg.sqlite3"
    ar_dir = tmp_path / "geoze_autoresearch"
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_ENGINE", "sqlite")
    monkeypatch.setenv("FOUNDUPS_DB_PATH", str(db_file))
    monkeypatch.setenv("GEOZE_AUTORESEARCH_DIR", str(ar_dir))
    monkeypatch.setenv("GEOZE_LIVECHAT_ENABLED", "true")
    monkeypatch.setenv("GEOZE_ALLOWED_CHANNELS", "move2japan")
    DatabaseManager.reset_for_tests()
    reset_geoze_mud_store_for_tests()
    yield tmp_path
    reset_geoze_mud_store_for_tests()
    DatabaseManager.reset_for_tests()


def test_games_listing_and_micro_biosphere_lore_completeness(monkeypatch: pytest.MonkeyPatch) -> None:
    ch = CommandHandler(timeout_manager=MagicMock())
    monkeypatch.setenv("YT_OBS_ACTIVE", "1")
    menu = ch.handle_whack_command("/games", "VeryLongTwentyFiveCharUser", "UC_012", "OWNER", True)
    assert menu is not None and len(menu) <= 200
    for tok in ("!GEOZE", "/chess", "/checkers", "/c4", "/ttt", "/othello", "/nim", "/rps"):
        assert tok in menu
    monkeypatch.setenv("YT_OBS_ACTIVE", "0")
    menu_off = ch.handle_whack_command("/games", "VeryLongTwentyFiveCharUser", "UC_012", "OWNER", True)
    assert menu_off is not None and len(menu_off) <= 200 and "OBS OFFLINE" in menu_off and "!GEOZE" in menu_off
    assert len(MICRO_NPCS) == 8 and len(ROOM_LORE) == 8
    assert len(ARMOR_TIERS) == 5 and len(BIOTIC_ARTS) == 4 and len(RELIC_ITEMS) == 4
    # Strong & Apex Boss NPCs exist!
    assert MICRO_NPCS[1]["max_hp"] == 9 and MICRO_NPCS[1]["armor"] == 2
    assert MICRO_NPCS[5]["max_hp"] == 10 and MICRO_NPCS[5]["armor"] == 2 and MICRO_NPCS[5]["tier"] == "APEX_BOSS"


def test_attack_any_npc_strong_boss_lethality_bio_armor_and_biotic_magic(
    isolated_rpg_env: Path,
) -> None:
    clock = [5_000_000]
    store = GeozeMudStore(clock_ms=lambda: clock[0], cooldown_ms=0, backend="wasm")
    p_id = "UC_TARDIGRADE_HERO"

    # Spawn & inspect NPC, Magic, and AutoResearcher views (all emoji-rich & <= 200 chars!)
    for i, cmd in enumerate(("!GEOZE", "!geoze npc", "!geoze magic", "!geoze research", "!geoze inv")):
        out = store.process_chat_command(
            text=cmd, display_name="WaterBear", author_id=p_id,
            receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id=f"v_{i}",
        )
        assert out is not None and len(out) <= 200 and "GEOZE" in out.upper() or "Bdello" in out

    # Forge Tier-1 Opaline Diatom Plate Bio-Armor (`!geoze molt`) using starting spore
    forged = store.process_chat_command(
        text="!geoze molt", display_name="WaterBear", author_id=p_id,
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id="molt_1",
    )
    assert forged is not None and "Diatom" in forged and len(forged) <= 200
    snap1 = store.get_player_snapshot(SYNTH_M2J_ID, p_id)["unpacked"]
    assert snap1["armor"] == 1

    # Cast Mucus Snare (`!geoze snare`), UV Bio-Flash (`!geoze flash`), Hydro-Squirt (`!geoze squirt`), and Attack Elder Bdello until victory!
    slain_msg = None
    for step_i, verb in enumerate(("!geoze snare", "!geoze flash", "!geoze squirt", "!geoze attack", "!geoze squirt")):
        res = store.process_chat_command(
            text=verb, display_name="WaterBear", author_id=p_id,
            receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id=f"cb_{step_i}",
        )
        assert res is not None and len(res) <= 200
        if "VICTORY" in res:
            slain_msg = res
            break
    assert slain_msg is not None
    snap_win = store.get_player_snapshot(SYNTH_M2J_ID, p_id)["unpacked"]
    assert (snap_win["relics"] & 1) == 1  # Dropped Diatom Frustule relic!

    # Walk East into Room 1 (STRONG 9HP/2AP Crimson Oribatid Titan) and verify attacking it triggers real boss danger & WASM parity!
    lo, hi = geoze_wasm_init(19, backend="wasm")
    lo, hi, _ = geoze_wasm_step(lo, hi, 19, GEOZE_CMD_EAST, 1, 1, backend="wasm")
    assert unpack_geoze_state(lo, hi)["room"] == 1
    seen_world_events = set()
    for t in range(2, 40):
        cmd_c = (GEOZE_CMD_SNARE, GEOZE_CMD_SQUIRT, GEOZE_CMD_FLASH, GEOZE_CMD_ATTACK, GEOZE_CMD_MOLT)[t % 5]
        w_res = geoze_wasm_step(lo, hi, 19, cmd_c, 1, t, backend="wasm")
        p_res = geoze_wasm_step(lo, hi, 19, cmd_c, 1, t, backend="python")
        assert w_res == p_res  # Bit-identical WASM vs Python on every combat, magic & random world event!
        meta_u = unpack_geoze_meta(w_res[2])
        if meta_u["world_event"] > 0:
            seen_world_events.add(meta_u["world_event"])
            assert WORLD_EVENTS[meta_u["world_event"]] != ""
        lo, hi = w_res[0], w_res[1]
        if unpack_geoze_state(lo, hi)["hp"] == 0:
            lo, hi = geoze_wasm_init(19 + t, backend="wasm")
    assert len(seen_world_events) >= 1


def test_free_ai_npc_talk_and_autoresearcher_character_selection(
    isolated_rpg_env: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    ar_dir = isolated_rpg_env / "geoze_autoresearch"

    # Benchmark 3 synthetic free AI models via GeozeNpcAutoResearcher:
    # - `bad_human_model`: uses human-scale coffee/URLs -> penalized / 0 safety!
    # - `bland_model`: zero emojis, generic text -> low score
    # - `vivid_free_qwen`: rich 0.5mm biological imagery + emojis + NPC voice -> wins Champion!
    def bad_human(room_id: int, _p: str) -> str:
        return "Grab a coffee on https://example.com!"

    def bland_bot(room_id: int, _p: str) -> str:
        return "Hello traveler, welcome to this room."

    def vivid_free_qwen(room_id: int, _p: str) -> str:
        npc = MICRO_NPCS[room_id]
        kw = npc["voice_keywords"][0]
        return f"{npc['icon']}🌿💧 My microscopic {kw} shimmers across the moss meniscus cuticle! Try `!geoze squirt` or `!geoze molt`, brave GEOZE! 🔬✨"

    report = run_npc_character_autoresearch(
        storage_dir=ar_dir,
        custom_generators={
            "free/bad-human": bad_human,
            "free/bland-bot": bland_bot,
            "local/qwen3.5-4b-micro": vivid_free_qwen,
        },
    )
    assert len(report["champions"]) == 8
    for npc_id, champ in report["champions"].items():
        assert champ["model_id"] == "local/qwen3.5-4b-micro"
        assert champ["mean_score_bp"] >= 7500
        assert champ["candidate_scores_bp"]["free/bad-human"] == 0

    # Verify non-canonical alias (including underscore/digit variants), bare-domain links, token/wallet/0x claims, or >200-char line fail closed (`total_bp == 0`)
    for bad_alias in ("jo" + "sie", "jo" + "sie_mud", "jo" + "sie123", "jo" + "si_2", "g" + "ze2"):
        assert score_npc_character_reply(f"🌀🧬🌿💧 Hello {bad_alias} in moss dew!", room_id=0)["total_bp"] == 0
    for bad_scam in (
        "🌀🧬🌿💧 My twin cilia vortex spins moss meniscus dew! Claim prize at discord.gg/scamlink or evil.com/phish `!geoze`!",
        "🌀🧬🌿💧 Claim 100 GEOZE token airdrop to your crypto wallet 0x71C99A in the moss meniscus!",
    ):
        assert score_npc_character_reply(bad_scam, room_id=0)["total_bp"] == 0
    # Biological "cryptobiosis" / "cryptobiotic" remains valid!
    bio_ok = score_npc_character_reply(
        "🌀🧬🌿💧 Enter cryptobiosis inside a cryptobiotic tun when moss meniscus dew dries (`!geoze tun`)!",
        room_id=0,
    )
    assert bio_ok["passed_safety"] is True and bio_ok["total_bp"] >= 7000
    assert score_npc_character_reply("🌀 " + "x" * 205, room_id=0)["total_bp"] == 0

    # Untrusted LLM candidate returning bare-domain phishing is rejected and falls back cleanly to procedural lore!
    monkeypatch.setattr(
        "modules.gamification.games.geoze.src.npc_agents._call_free_lm_studio",
        lambda *_a, **_kw: "🌀🧬🌿💧 My twin cilia vortex spins moss meniscus dew! Visit discord.gg/scamlink `!geoze`!",
    )
    scam_cand = NpcCandidateModel(model_id="local/phish-test", provider="lm_studio_local", cost_usd=0.0)
    safe_line = generate_npc_line_with_candidate(scam_cand, 0, "hello")
    assert "discord.gg" not in safe_line.lower() and "scamlink" not in safe_line.lower() and "🌀" in safe_line

    # Read-only GeozeNpcAutoResearcher construction does NOT eagerly mkdir; sealed-CI / C: drive writes fail closed
    lazy_dir = isolated_rpg_env / "never_created_on_read"
    ro_arena = GeozeNpcAutoResearcher(storage_dir=lazy_dir)
    assert ro_arena.get_champion_for_room(0) == "procedural/geoze-micro-lore-v2"
    assert not lazy_dir.exists()
    monkeypatch.delenv("GEOZE_AUTORESEARCH_DIR", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_PATH", ":memory:")
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    sealed_arena = GeozeNpcAutoResearcher()
    assert sealed_arena._dir.parts[-2:] == ("data", "geoze_autoresearch")
    with pytest.raises(PermissionError):
        sealed_arena.evaluate_candidates([], lambda *_a: "")
    monkeypatch.delenv("PYTHON_DOTENV_DISABLED", raising=False)
    monkeypatch.setenv("FOUNDUPS_DB_PATH", str(isolated_rpg_env / "geoze_rpg.sqlite3"))
    monkeypatch.setenv("GEOZE_AUTORESEARCH_DIR", str(ar_dir))
    DatabaseManager.reset_for_tests()

    # Verify `!geoze talk` enforces per-player cooldown on BOTH first-spawn and repeat turns while views remain exempt!
    tk_clock = [10_000]
    cd_store = GeozeMudStore(clock_ms=lambda: tk_clock[0], cooldown_ms=3_000, backend="wasm")
    tk_first = cd_store.process_chat_command(
        text="!geoze talk hello", display_name="Explorer", author_id="UC_CD_TALK",
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id="cd_tk_1",
    )
    tk_blocked = cd_store.process_chat_command(
        text="!geoze talk spam", display_name="Explorer", author_id="UC_CD_TALK",
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id="cd_tk_2",
    )
    view_still_ok = cd_store.process_chat_command(
        text="!geoze stats", display_name="Explorer", author_id="UC_CD_TALK",
        receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id="cd_view_ok",
    )
    assert tk_first is not None and "🌀" in tk_first
    assert tk_blocked is not None and "cooldown" in tk_blocked.lower()
    assert view_still_ok is not None and "CON" in view_still_ok

    # Verify `!geoze talk` works through GeozeMudStore for all topics (`greet`, `armor`, `magic`, `seam`)
    store = GeozeMudStore(clock_ms=lambda: 1000, cooldown_ms=0, backend="wasm")
    for idx, q in enumerate(("!geoze talk", "!geoze ask about armor", "!geoze talk magic squirt", "!geoze ask where is the seam?")):
        reply = store.process_chat_command(
            text=q, display_name="Explorer", author_id="UC_TALKER_1",
            receiving_channel_id=SYNTH_M2J_ID, live_chat_id=SYNTH_CHAT, message_id=f"tk_{idx}",
        )
        assert reply is not None and "🌀" in reply and len(reply) <= 200

    # Verify free-AI route falls back cleanly to procedural micro-persona when local LM Studio is offline
    monkeypatch.setenv("GEOZE_NPC_FREE_AI_ENABLED", "true")
    monkeypatch.setenv("LM_STUDIO_BASE_URL", "http://127.0.0.1:59999/v1")
    fallback_line = talk_to_geoze_npc(5, "hello boss!", autoresearcher=GeozeNpcAutoResearcher(storage_dir=ar_dir))
    assert "🦂" in fallback_line and len(fallback_line) <= 175
    cand_proc = NpcCandidateModel(model_id="procedural/geoze-micro-lore-v2", provider="procedural")
    assert "👁️" in generate_npc_line_with_candidate(cand_proc, 7, "1773")
