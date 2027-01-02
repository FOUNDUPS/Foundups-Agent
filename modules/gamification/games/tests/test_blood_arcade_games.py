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
    assert info["wasm_bytes"] == 14131
    assert CHESS_AVAILABLE is True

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
    assert "/chess" in menu and "/c4" in menu and "/othello" in menu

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
