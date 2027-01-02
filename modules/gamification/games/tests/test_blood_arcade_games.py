# -*- coding: utf-8 -*-
"""Blood v0.0.26 WASM Differential Parity & LiveChat 7-Game Arcade Suite Tests."""

from __future__ import annotations

from unittest.mock import MagicMock

from modules.communication.livechat.src.command_handler import CommandHandler
from modules.gamification.games.src.blood_games_bridge import (
    c4_ai_col,
    c4_drop,
    chess_best_move,
    chess_validate_move,
    geoze_wasm_init,
    geoze_wasm_step,
    nim_ai_take,
    nim_step,
    othello_ai_sq,
    othello_flips,
    rps_ai_pick,
    ttt_ai_move,
    ttt_step,
    verify_games_wasm_artifact,
)
from modules.gamification.games.src.chess_engine import (
    CHESS_AVAILABLE,
    STARTING_FEN,
    ChessEngine,
    encode_state68,
    parse_fen,
)
from modules.gamification.games.src.game_manager import GameManager


def test_games_wasm_wsp71_zero_imports_and_differential_parity():
    info = verify_games_wasm_artifact()
    assert info["host_imports"] == 0
    assert info["wasm_bytes"] == 22110
    assert CHESS_AVAILABLE is True
    assert geoze_wasm_init(42, backend="wasm") == geoze_wasm_init(42, backend="python")
    g_lo, g_hi = geoze_wasm_init(42, backend="wasm")
    assert geoze_wasm_step(g_lo, g_hi, 42, 8, 1, 1, backend="wasm") == geoze_wasm_step(
        g_lo, g_hi, 42, 8, 1, 1, backend="python"
    )

    board, side, castling, ep_sq, halfmove, _ = parse_fen(STARTING_FEN)
    s68 = encode_state68(board, side, castling, ep_sq, halfmove)
    # e2e4 (12 -> 28)
    w_mv = chess_validate_move(s68, 12, 28, 0, backend="wasm")
    p_mv = chess_validate_move(s68, 12, 28, 0, backend="python")
    assert w_mv == p_mv
    assert w_mv["valid"] is True and w_mv["next_ep"] == 20 and w_mv["opp_replies"] == 20

    ai_w = chess_best_move(s68, depth=2, backend="wasm")
    assert ai_w is not None and 0 <= ai_w[0] < 64 and 0 <= ai_w[1] < 64

    # Tic-Tac-Toe, Connect-4, Othello, Nim, RPS WASM vs Python parity
    assert ttt_step(0, 4, 1, backend="wasm") == ttt_step(0, 4, 1, backend="python")
    assert ttt_ai_move(1, 2, backend="wasm") == 4
    assert c4_drop(0, 0, 3, 1, backend="wasm") == c4_drop(0, 0, 3, 1, backend="python")
    assert 0 <= c4_ai_col(0, 0, 1, backend="wasm") < 7
    w_o, b_o = (1 << 27) | (1 << 36), (1 << 28) | (1 << 35)
    assert othello_flips(w_o, b_o, 19, True, backend="wasm") == othello_flips(w_o, b_o, 19, True, backend="python")
    assert 0 <= othello_ai_sq(w_o, b_o, True, backend="wasm") < 64
    assert nim_step(21, 2, backend="wasm") == nim_step(21, 2, backend="python") == 19
    assert nim_ai_take(21, backend="wasm") == nim_ai_take(21, backend="python") == 1
    assert rps_ai_pick(0, 0, 2, backend="wasm") == rps_ai_pick(0, 0, 2, backend="python") == 1


def test_chess_fools_mate_castling_en_passant_and_promotion():
    eng = ChessEngine()
    fen = eng.new_game()
    for mv in ("f3", "e5", "g4"):
        r = eng.make_move(fen, mv)
        assert r["valid"] is True
        fen = r["board"]
    mate = eng.make_move(fen, "Qh4")
    assert mate["valid"] is True and mate["checkmate"] is True and mate["move_san"] == "Qh4#"

    # Castling O-O
    castle_fen = "r3k2r/pppppppp/8/8/8/8/PPPPPPPP/R3K2R w KQkq - 0 1"
    c_res = eng.make_move(castle_fen, "O-O")
    assert c_res["valid"] is True and "RK1" in c_res["board"]

    # En passant
    ep_fen = "rnbqkbnr/ppp1pppp/8/3pP3/8/8/PPPP1PPP/RNBQKBNR w KQkq d6 0 3"
    ep_res = eng.make_move(ep_fen, "exd6")
    assert ep_res["valid"] is True and "3P4" in ep_res["board"]

    # Auto-queen promotion on bare 4-char UCI `a7a8`
    pr_fen = "4k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    pr_res = eng.make_move(pr_fen, "a7a8")
    assert pr_res["valid"] is True and pr_res["board"].startswith("Q3k3")


def test_two_player_inline_chess_and_concurrent_arcade_games_via_command_handler():
    ch = CommandHandler(timeout_manager=MagicMock())
    # Reset singleton for isolated test
    import modules.gamification.games.src.game_manager as gm_mod

    gm_mod._game_manager = GameManager()

    menu = ch.handle_whack_command("/games", "012", "UC_012", "OWNER", True)
    assert "!GEOZE" in menu and "/chess" in menu and "/c4" in menu and "/othello" in menu

    # 2-player /chess join + inline piece-to-piece `/chess e2e4`
    r1 = ch.handle_whack_command("/chess", "Alice", "UC_A", "OWNER", True)
    assert "waiting" in r1.lower()
    r2 = ch.handle_whack_command("/chess", "Bob", "UC_B", "OWNER", True)
    assert "GAME ON" in r2
    gm = gm_mod.get_game_manager()
    white_name = gm._active_chess.white_player
    white_id = gm._active_chess.white_id
    black_name = gm._active_chess.black_player
    black_id = gm._active_chess.black_id

    mv1 = ch.handle_whack_command("/chess e2e4", white_name, white_id, "OWNER", True)
    assert "e4" in mv1 and black_name in mv1
    mv2 = ch.handle_whack_command("/chess Nf6", black_name, black_id, "OWNER", True)
    assert "Nf6" in mv2

    # Concurrent Connect-4 vs 0102 AI by a third viewer does NOT collide with active Chess!
    c4_start = ch.handle_whack_command("/c4 ai", "Charlie", "UC_C", "OWNER", True)
    assert "CONNECT4" in c4_start
    c4_mv = ch.handle_whack_command("/c4 4", "Charlie", "UC_C", "OWNER", True)
    assert "0102:" in c4_mv

    # Tic-Tac-Toe, Othello, Nim, and RPS vs 0102 AI
    assert "TTT" in ch.handle_whack_command("/ttt ai", "Charlie", "UC_C", "OWNER", True)
    assert "0102:" in ch.handle_whack_command("/ttt 5", "Charlie", "UC_C", "OWNER", True)
    assert "OTHELLO" in ch.handle_whack_command("/othello ai", "Charlie", "UC_C", "OWNER", True)
    assert "0102:" in ch.handle_whack_command("/othello d3", "Charlie", "UC_C", "OWNER", True)
    assert "NIM" in ch.handle_whack_command("/nim ai", "Charlie", "UC_C", "OWNER", True)
    assert "0102:" in ch.handle_whack_command("/nim 2", "Charlie", "UC_C", "OWNER", True)
    rps_out = ch.handle_whack_command("/rps rock", "Charlie", "UC_C", "OWNER", True)
    assert "ROCK" in rps_out and "0102" in rps_out


def test_r2_review_regressions_san_case_isolation_pass_turn_and_checkers_color():
    eng = ChessEngine()
    # 1. Case-sensitive b-pawn vs Bishop capture (`bxc4` vs `Bxc4`)
    fen_both = "4k3/8/8/1B6/2p5/1P6/8/4K3 w - - 0 1"
    assert eng.make_move(fen_both, "Bxc4")["move_uci"] == "b5c4"
    assert eng.make_move(fen_both, "bxc4")["move_uci"] == "b3c4"
    fen_both_hi = "4k3/8/8/8/2p5/1P6/8/4KB2 w - - 0 1"
    assert eng.make_move(fen_both_hi, "bxc4")["move_uci"] == "b3c4"
    assert eng.make_move(fen_both_hi, "Bxc4")["move_uci"] == "f1c4"
    # Illegal `Bxc4` when Bishop is on a5 must reject rather than hijacking `b3c4` pawn!
    fen_no_bishop = "4k3/8/8/B7/2p5/1P6/8/4K3 w - - 0 1"
    assert eng.make_move(fen_no_bishop, "Bxc4")["valid"] is False

    # 2. TTT fork-board WASM vs Python exact Minimax parity
    fork_board = (1 << 0) | (2 << 8) | (1 << 16)
    assert ttt_ai_move(fork_board, 2, backend="wasm") == ttt_ai_move(fork_board, 2, backend="python") == 1

    # 3. preferred_type cross-game isolation: `/chess d3` must NOT mutate active Othello
    gm = GameManager()
    gm.join_game("othello", "Alice", "UC_A", vs_ai=True)
    before_fen = gm._active["othello"].board_fen
    cross = gm.make_move("Alice", "UC_A", "d3", game_type="chess")
    assert cross["status"] == "no_game"
    assert gm._active["othello"].board_fen == before_fen

    # 4. Othello forced `pass_turn` vs 0102 AI must never leave current_turn stuck on 0102
    gm._active["othello"].board_fen = f"{(1 << 1) | (1 << 63)}:{(1 << 0) | (1 << 54) | (1 << 62)}"
    gm._active["othello"].current_turn = "white"
    oth_res = gm.make_move("Alice", "UC_A", "c1", game_type="othello")
    assert gm._active["othello"] is None or gm._active["othello"].current_turn == "white"
    assert oth_res["status"] in {"moved", "win", "draw"}

    # 5. Checkers rejects moving opponent's Black piece on White's turn
    gm.join_game("checkers", "Alice", "UC_A", vs_ai=True)
    bad_chk = gm.make_move("Alice", "UC_A", "a6b5", game_type="checkers")
    assert bad_chk["status"] == "invalid_move"
