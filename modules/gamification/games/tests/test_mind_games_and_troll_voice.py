# -*- coding: utf-8 -*-
"""Unit & integration tests for Member/Mod `/troll @name` Duke/Quake Roaster + Mind Chess & Mind Checkers Voice."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import pytest

from modules.communication.livechat.src.command_handler import CommandHandler
from modules.communication.livechat.src.message_processor import MessageProcessor
from modules.gamification.games.src.checkers_engine import CheckersEngine
from modules.gamification.games.src.chess_engine import ChessEngine
from modules.gamification.games.src.game_manager import GameManager
from modules.gamification.games.src import game_manager as gm_mod
from modules.gamification.games.src.livechat_game_router import route_livechat_game_command
from modules.gamification.whack_a_magat.src.duke_troll_roaster import (
    execute_duke_quake_troll,
    reset_troll_roaster_state,
)
from modules.gamification.whack_a_magat.src.quake_pattern_vocalizer import (
    decompose_callout_into_acts,
    normalize_for_vocalizer_phonetics,
)
from modules.gamification.whack_a_magat.src.quake_sound_announcer import (
    QuakeCalloutSpec,
    QuakeSoundAnnouncer,
    sanitize_handle_for_speech,
)


class _RecordingAnnouncer:
    """Deterministic fake `QuakeSoundAnnouncer` capturing every spoken `QuakeCalloutSpec`."""

    def __init__(self) -> None:
        self.specs: List[QuakeCalloutSpec] = []

    def announce_callout(self, spec: QuakeCalloutSpec, **_kw: Any) -> Dict[str, Any]:
        self.specs.append(spec)
        return {"queued": True, "script": spec.script, "duke_line": spec.duke_line, "kind": spec.event_kind}


@pytest.fixture(autouse=True)
def _reset_roaster_and_singleton(monkeypatch: pytest.MonkeyPatch) -> None:
    reset_troll_roaster_state()
    monkeypatch.setattr(gm_mod, "_game_manager", None)


def test_troll_command_authorized_for_members_mods_and_owner_and_blocked_for_regular_viewers() -> None:
    rec = _RecordingAnnouncer()

    # Non-member regular viewer -> denied, zero sound emitted
    denied = execute_duke_quake_troll(
        raw_command="/troll @SomeCamper",
        actor_name="ViewerJoe",
        actor_id="u_viewer",
        role="USER",
        is_member=False,
        announcer=rec,
    )
    assert denied["ok"] is False and denied["reason"] == "unauthorized"
    assert "Channel Members & Moderators" in denied["chat_message"]
    assert len(rec.specs) == 0

    # Channel Member (`is_member=True`, `role="USER"`) -> allowed!
    mem_res = execute_duke_quake_troll(
        raw_command="/troll @BadActor99",
        actor_name="LoyalMember",
        actor_id="u_member_1",
        role="USER",
        is_member=True,
        announcer=rec,
        rotation_index=0,
    )
    assert mem_res["ok"] is True and mem_res["mode"] == "duke"
    assert "@BadActor99" in mem_res["chat_message"]
    assert len(rec.specs) == 1
    assert "Bad Actor99" in rec.specs[-1].script
    assert rec.specs[-1].duke_line != ""

    # Immediate repeat by same Member hits 15s cooldown
    cd_res = execute_duke_quake_troll(
        raw_command="/troll @BadActor99",
        actor_name="LoyalMember",
        actor_id="u_member_1",
        role="USER",
        is_member=True,
        announcer=rec,
    )
    assert cd_res["ok"] is False and cd_res["reason"] == "cooldown"

    # Moderator explicit Quake mode -> allowed!
    mod_res = execute_duke_quake_troll(
        raw_command="!troll quake @https://evil.test/x SpammerBot",
        actor_name="ModSarah",
        actor_id="u_mod_1",
        role="MOD",
        is_member=False,
        recent_messages=["WHY ARE YOU ALL SHOUTING???"],
        announcer=rec,
    )
    assert mod_res["ok"] is True and mod_res["mode"] == "quake"
    assert "evil.test" not in mod_res["chat_message"]
    assert "evil" not in rec.specs[-1].script.lower()
    assert "Caps-lock jammed" in rec.specs[-1].script

    # OWNER (`012`) has zero cooldown across consecutive `/troll` calls
    r1 = execute_duke_quake_troll(
        raw_command="/troll duke @TargetA", actor_name="UnDaoDu", actor_id="u_012",
        role="OWNER", is_member=True, announcer=rec,
    )
    r2 = execute_duke_quake_troll(
        raw_command="/troll quake @TargetB", actor_name="UnDaoDu", actor_id="u_012",
        role="OWNER", is_member=True, announcer=rec,
    )
    assert r1["ok"] is True and r2["ok"] is True


def test_message_processor_and_command_handler_route_troll_and_mind_commands(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    mp = object.__new__(MessageProcessor)
    assert mp._check_whack_command("/troll @TrollUser") is True
    assert mp._check_whack_command("!troll @TrollUser") is True
    assert mp._check_whack_command("/mindchess ai") is True
    assert mp._check_whack_command("/mindcheckers ai") is True
    assert mp._check_whack_command("/undo chess") is True
    assert mp._check_whack_command("!remove checkers") is True

    rec = _RecordingAnnouncer()
    import modules.gamification.whack_a_magat.src.quake_sound_announcer as qsa_mod

    monkeypatch.setattr(qsa_mod, "get_quake_sound_announcer", lambda: rec)
    ch = CommandHandler(timeout_manager=None, message_processor=None)
    monkeypatch.setattr(ch, "_get_user_recent_messages", lambda *_a, **_kw: [])

    denied_msg = ch.handle_whack_command("/troll @TrollUser", "RandomViewer", "u_rand", "USER", is_member=False)
    assert denied_msg and "Channel Members & Moderators" in denied_msg
    assert len(rec.specs) == 0

    ok_msg = ch.handle_whack_command("/troll @TrollUser", "ChannelMember1", "u_mem", "USER", is_member=True)
    assert ok_msg and "@TrollUser" in ok_msg
    assert len(rec.specs) == 1


def test_0102_digit_zero_phonetics_and_quiet_move_no_finisher() -> None:
    assert sanitize_handle_for_speech("0102") == "Zero One Zero Two"
    assert "Zero One Zero Two" in normalize_for_vocalizer_phonetics("0102 counters Knight f6")
    acts = decompose_callout_into_acts(
        "SHOTGUN BLAST! Un Dao Du moves Pawn E 2 to E 4.",
        event_kind="mind_move",
        mod_spoken="Un Dao Du",
        target_spoken="Zero One Zero Two",
        duke_line="__NONE__",
    )
    assert [a.role for a in acts] == ["apocalypse", "duke_swagger"]


def test_mind_chess_tracks_moves_captures_en_passant_check_checkmate_mind_and_remove() -> None:
    rec = _RecordingAnnouncer()
    gm = GameManager(voice_announcer=rec)
    engine = ChessEngine()

    # Verify en passant removed-square tracking (`e5xd6` removes black pawn on `d5`)
    ep_fen = "rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3"
    ep_out = engine.make_move(ep_fen, "exd6")
    assert ep_out["valid"] is True
    assert ep_out["captured_piece"] == "Pawn"
    assert ep_out["captured_sq"] == "d5"

    # Start 2-player Mind Chess match -> voice announces Mind Chess start
    w1 = gm.join_chess("Alice", "u_a")
    assert w1["status"] == "waiting"
    s = gm.join_chess("Bob", "u_b")
    assert s["status"] == "started" and "MIND CHESS" in s["message"]
    assert "Mind Chess engaged" in rec.specs[-1].script

    game = gm._active_chess
    assert game is not None
    w_name, w_id = game.white_player, game.white_id
    b_name, b_id = game.black_player, game.black_id

    # Fool's Mate sequence with piece move tracking, undo/remove, capture, and checkmate
    m1 = gm.make_move(w_name, w_id, "f2f3", game_type="chess")
    assert m1["status"] == "moved"
    assert "Pawn F 2 to F 3" in rec.specs[-1].script and rec.specs[-1].duke_line == "__NONE__"

    # Test `/chess remove` (undo last ply in 2P mode)
    u1 = gm.undo_move(w_name, w_id, game_type="chess")
    assert u1["status"] == "move_removed" and u1["removed_moves"] == ["f3"]
    assert "Mind Chess move removed" in rec.specs[-1].script

    # Replay Fool's Mate -> Checkmate (`Qh4#`) triggers APOCALYPSE + Hell Drop!
    assert gm.make_move(w_name, w_id, "f3", game_type="chess")["status"] == "moved"
    assert gm.make_move(b_name, b_id, "e5", game_type="chess")["status"] == "moved"
    assert gm.make_move(w_name, w_id, "g4", game_type="chess")["status"] == "moved"

    mind_readout = gm.get_mind_board(b_name, game_type="chess")
    assert mind_readout["status"] == "mind_board" and "MIND CHESS" in mind_readout["message"]

    mate = gm.make_move(b_name, b_id, "Qh4", game_type="chess")
    assert mate["status"] == "checkmate"
    assert rec.specs[-1].event_kind == "apocalypse"
    assert "CHECKMATE!" in rec.specs[-1].script and "See you in hell!" in rec.specs[-1].script


def test_mind_chess_vs_0102_combines_voice_turn_and_removes_both_plies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = _RecordingAnnouncer()
    gm = GameManager(voice_announcer=rec)
    monkeypatch.setattr(gm_mod, "_game_manager", gm)

    start_txt = route_livechat_game_command("/mindchess ai", "UnDaoDu", "u_012")
    assert start_txt and "MIND CHESS" in start_txt

    mv_txt = route_livechat_game_command("/chess e2e4", "UnDaoDu", "u_012")
    assert mv_txt and "🤖0102:" in mv_txt
    # Single combined voice callout tracks both UnDaoDu's move AND 0102's counter-move
    turn_spec = rec.specs[-1]
    assert "Un Dao Du moves Pawn E 2 to E 4" in turn_spec.script
    assert "Zero One Zero Two moves" in turn_spec.script

    # `/chess remove` against 0102 rewinds BOTH plies back to White's turn
    undo_txt = route_livechat_game_command("/chess remove", "UnDaoDu", "u_012")
    assert undo_txt and "MOVE REMOVED" in undo_txt
    assert gm._active_chess is not None
    assert gm._active_chess.moves == [] and gm._active_chess.current_turn == "white"


def test_mind_checkers_tracks_jumps_removed_squares_king_crowning_ai_and_undo(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = _RecordingAnnouncer()
    gm = GameManager(voice_announcer=rec)
    monkeypatch.setattr(gm_mod, "_game_manager", gm)

    # Start Mind Checkers vs 0102
    s_txt = route_livechat_game_command("/mindcheckers ai", "UnDaoDu", "u_012")
    assert s_txt and "MIND CHECKERS" in s_txt
    assert "Mind Checkers engaged" in rec.specs[-1].script

    m_txt = route_livechat_game_command("/checkers b3-c4", "UnDaoDu", "u_012")
    assert m_txt and "🤖0102:" in m_txt
    assert "Checker B 3 to C 4" in rec.specs[-1].script

    mind_txt = route_livechat_game_command("/checkers mind", "UnDaoDu", "u_012")
    assert mind_txt and "MIND CHECKERS" in mind_txt

    u_txt = route_livechat_game_command("/checkers undo", "UnDaoDu", "u_012")
    assert u_txt and "MOVE REMOVED" in u_txt
    assert "Mind Checkers move removed" in rec.specs[-1].script

    # Direct CheckersEngine jump + King promotion + win verification
    chk = CheckersEngine()
    board = [["." for _ in range(8)] for _ in range(8)]
    board[5][1] = "w"  # b6
    board[6][2] = "b"  # c7 (only black piece -> jump b6->d8 captures c7 AND crowns White King on d8!)
    board_str = "".join("".join(r) for r in board)

    gm2 = GameManager(voice_announcer=rec)
    gm2.join_checkers("Alice", "u1")
    gm2.join_checkers("Bob", "u2")
    g2 = gm2._active_checkers
    assert g2 is not None
    g2.board_fen = board_str
    g2.board_history = [board_str]
    w_name, w_id = g2.white_player, g2.white_id

    win_res = gm2.make_move(w_name, w_id, "b6xd8", game_type="checkers")
    assert win_res["status"] == "win"
    assert "[Checker c7 REMOVED!]" in win_res["message"]
    assert "[CROWNED KING!]" in win_res["message"]
    assert "Checker on C 7 REMOVED!" in rec.specs[-1].script
    assert "Crowned King on D 8!" in rec.specs[-1].script
    assert "Mind Checkers!" in rec.specs[-1].script


def test_sound_announcer_synthesizes_wav_exclusively_in_custom_cache_dir(tmp_path: Path) -> None:
    played: List[Path] = []

    def _fake_voice(script: str, out: Path) -> tuple[bool, str]:
        return False, "stinger_only"

    ann = QuakeSoundAnnouncer(
        cache_dir=tmp_path / "quake_cache",
        enabled=True,
        player_fn=lambda p: (played.append(p) or True),
        voice_synth_fn=_fake_voice,
    )
    res = execute_duke_quake_troll(
        raw_command="/troll duke @TrollBot",
        actor_name="UnDaoDu",
        actor_id="u_012",
        role="OWNER",
        is_member=True,
        announcer=ann,
    )
    ann.shutdown(timeout=3.0)
    assert res["ok"] is True
    assert all(str(p).startswith(str(tmp_path)) for p in played)


def test_r2_troll_chat_target_blocks_slurs_and_bidi_control_chars() -> None:
    rec = _RecordingAnnouncer()
    res = execute_duke_quake_troll(
        raw_command="/troll @kike_test\u202e\x07",
        actor_name="Mem1",
        actor_id="u_m1",
        role="USER",
        is_member=True,
        announcer=rec,
    )
    assert res["ok"] is True
    assert "kike" not in res["chat_message"].lower()
    assert "\u202e" not in res["chat_message"] and "\x07" not in res["chat_message"]
    assert "@Camper" in res["chat_message"]
    assert rec.specs[-1].target_spoken == "Camper"


def test_r2_effect_guard_dotenv_disabled_mutes_pc_sound_even_without_pytest_env(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from modules.gamification.whack_a_magat.src.quake_sound_announcer import is_pc_sound_enabled

    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    monkeypatch.delenv("MAGADOOM_PC_SOUND_FORCE_IN_PYTEST", raising=False)
    monkeypatch.setenv("PYTHON_DOTENV_DISABLED", "1")
    monkeypatch.setenv("MAGADOOM_PC_SOUND_ENABLED", "1")
    assert is_pc_sound_enabled() is False


def test_r2_undo_move_restores_captures_count_and_othello_pass_turn_and_mind_prefers_caller(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = _RecordingAnnouncer()
    gm = GameManager(voice_announcer=rec)
    monkeypatch.setattr(gm_mod, "_game_manager", gm)

    # 1. `captures_count` decrements cleanly on capture undo
    gm.join_chess("Alice", "u_a")
    gm.join_chess("Bob", "u_b")
    gc = gm._active_chess
    assert gc is not None
    w_n, w_id, b_n, b_id = gc.white_player, gc.white_id, gc.black_player, gc.black_id
    gm.make_move(w_n, w_id, "e4", game_type="chess")
    gm.make_move(b_n, b_id, "d5", game_type="chess")
    gm.make_move(w_n, w_id, "exd5", game_type="chess")
    assert gc.captures_count == 1
    gm.undo_move(w_n, w_id, game_type="chess")
    assert gc.captures_count == 0 and gc.current_turn == "white"

    # 2. Bare `/mind` prefers the caller's active Mind Checkers game when Mind Chess is also active
    gm.join_checkers("Charlie", "u_c", vs_ai=True)
    mind_c = route_livechat_game_command("/mind", "Charlie", "u_c")
    assert mind_c and "MIND CHECKERS" in mind_c
    mind_a = route_livechat_game_command("/mind", w_n, w_id)
    assert mind_a and "MIND CHESS" in mind_a

    # 3. 2P Othello forced `pass_turn` undo restores `current_turn == "white"` (never flips to `"black"`)
    gm.join_game("othello", "Oth1", "u_o1")
    gm.join_game("othello", "Oth2", "u_o2")
    go = gm._active["othello"]
    assert go is not None
    pass_fen = f"{(1 << 1) | (1 << 62)}:{(1 << 0) | (1 << 63)}"
    go.board_fen = pass_fen
    go.board_history = [pass_fen]
    go.turn_history = ["white"]
    go.captures_history = [0]
    go.current_turn = "white"
    ow_n, ow_id = go.white_player, go.white_id
    mv_pass = gm.make_move(ow_n, ow_id, "c1", game_type="othello")
    assert mv_pass["status"] == "moved" and go.current_turn == "white"
    un_pass = gm.undo_move(ow_n, ow_id, game_type="othello")
    assert un_pass["status"] == "move_removed"
    assert go.board_fen == pass_fen and go.current_turn == "white"


def test_duke_voice_challenges_all_ai_games_piece_capture_mockery_and_obs_gate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rec = _RecordingAnnouncer()
    gm = GameManager(voice_announcer=rec)
    monkeypatch.setattr(gm_mod, "_game_manager", gm)

    # 1. `@target` challenge announces over PC speakers
    chal_txt = route_livechat_game_command("/chess @RivalPlayer", "UnDaoDu", "u_012")
    assert chal_txt and "CHALLENGED @RivalPlayer" in chal_txt
    assert rec.specs[-1].event_kind == "game_challenge"
    assert "Challenge issued!" in rec.specs[-1].script

    # 2. EVERY `vs 0102` AI game (`ttt`, `nim`, `connect4`, `chess`, `checkers`) announces & trolls challenger
    ttt_txt = route_livechat_game_command("/ttt ai", "UnDaoDu", "u_012")
    assert ttt_txt and "0102" in ttt_txt
    assert rec.specs[-1].event_kind == "ai_game_start"
    assert "Tic Tac Toe engaged!" in rec.specs[-1].script
    assert rec.specs[-1].duke_line != "__NONE__"

    # 3. Piece capture triggers Duke Nukem mockery finisher
    gm.join_chess("UnDaoDu", "u_012", vs_ai=False, force_new=True)
    gm.join_chess("Rival", "u_riv", vs_ai=False)
    gc = gm._active_chess
    assert gc is not None
    w_n, w_id, b_n, b_id = gc.white_player, gc.white_id, gc.black_player, gc.black_id
    gm.make_move(w_n, w_id, "e4", game_type="chess")
    gm.make_move(b_n, b_id, "d5", game_type="chess")
    gm.make_move(w_n, w_id, "exd5", game_type="chess")
    assert "Pawn on D 5 REMOVED!" in rec.specs[-1].script
    assert "best you can do" in rec.specs[-1].duke_line.lower()

    # 4. OBS offline (`YT_OBS_ACTIVE=0`) restricts visual-only `/c4` & `/othello` to text & Mind games
    monkeypatch.setenv("YT_OBS_ACTIVE", "0")
    games_menu = route_livechat_game_command("/games", "UnDaoDu", "u_012")
    assert games_menu and "OBS OFFLINE" in games_menu and "/chess" in games_menu
    c4_blocked = route_livechat_game_command("/c4 ai", "UnDaoDu", "u_012")
    assert c4_blocked and "OBS stream overlay is OFFLINE" in c4_blocked
    oth_blocked = route_livechat_game_command("/othello ai", "UnDaoDu", "u_012")
    assert oth_blocked and "OBS stream overlay is OFFLINE" in oth_blocked
    # Text & Mind games still work when OBS is offline!
    nim_ok = route_livechat_game_command("/nim ai", "UnDaoDu", "u_012")
    assert nim_ok and "NIM" in nim_ok.upper()
