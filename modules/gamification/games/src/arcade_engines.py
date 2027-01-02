# -*- coding: utf-8 -*-
"""Blood v0.0.26 WASM LiveChat Arcade Engines (`Connect-4`, `Tic-Tac-Toe`, `Othello`, `Nim`, `RPS`)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from .blood_games_bridge import (
    c4_ai_col,
    c4_drop,
    nim_ai_take,
    nim_step,
    othello_ai_sq,
    othello_flips,
    rps_ai_pick,
    ttt_ai_move,
    ttt_step,
)

# ── 1. Connect-4 (7 cols x 6 rows) ────────────────────────────────────────────


class Connect4Engine:
    def new_game(self) -> str:
        return "0:0"

    @staticmethod
    def _unpack(state: str) -> Tuple[int, int]:
        parts = (state or "0:0").split(":")
        return int(parts[0]), int(parts[1]) if len(parts) > 1 else 0

    @staticmethod
    def _set_cell(lo: int, hi: int, idx: int, player: int) -> Tuple[int, int]:
        if idx < 32:
            sh = idx * 2
            lo = (lo & ~(3 << sh)) | ((player & 3) << sh)
        else:
            sh = (idx - 32) * 2
            hi = (hi & ~(3 << sh)) | ((player & 3) << sh)
        return lo, hi

    @staticmethod
    def _get_cell(lo: int, hi: int, row: int, col: int) -> int:
        idx = row * 7 + col
        return ((lo >> (idx * 2)) & 3) if idx < 32 else ((hi >> ((idx - 32) * 2)) & 3)

    def make_move(self, state: str, move_str: str, *, player: int) -> Dict[str, Any]:
        tok = (move_str or "").strip().lower()
        if not tok.isdigit() or not (1 <= int(tok) <= 7):
            return {"valid": False, "error": "Pick column 1-7 (e.g. /c4 4)"}
        col = int(tok) - 1
        lo, hi = self._unpack(state)
        res = c4_drop(lo, hi, col, player)
        if res is None:
            return {"valid": False, "error": f"Column {col + 1} is full!"}
        status, row, new_hi = res
        new_lo, _ = self._set_cell(lo, hi, row * 7 + col, player)
        next_state = f"{new_lo}:{new_hi}"
        return {
            "valid": True,
            "board": next_state,
            "move_san": f"Col {col + 1}",
            "win": status in (2, 3),
            "draw": status == 4,
        }

    def pick_ai_move(self, state: str, *, ai_player: int = 2) -> Optional[str]:
        lo, hi = self._unpack(state)
        col = c4_ai_col(lo, hi, ai_player)
        return str(col + 1) if 0 <= col < 7 else None

    def compact_chat_board(self, state: str) -> str:
        lo, hi = self._unpack(state)
        sym = {0: "·", 1: "🔴", 2: "🟡"}
        rows = []
        for r in range(5, -1, -1):
            line = "".join(sym[self._get_cell(lo, hi, r, c)] for c in range(7))
            if line != "·······" or r == 0:
                rows.append(line)
        return "1234567 | " + " / ".join(rows[:4])

    def to_grid(self, state: str) -> List[List[int]]:
        lo, hi = self._unpack(state)
        return [[self._get_cell(lo, hi, r, c) for c in range(7)] for r in range(5, -1, -1)]


# ── 2. Tic-Tac-Toe (3x3) ──────────────────────────────────────────────────────

_TTT_COORDS = {
    "a1": 0, "b1": 1, "c1": 2,
    "a2": 3, "b2": 4, "c2": 5,
    "a3": 6, "b3": 7, "c3": 8,
}


class TicTacToeEngine:
    def new_game(self) -> str:
        return "0"

    def make_move(self, state: str, move_str: str, *, player: int) -> Dict[str, Any]:
        tok = (move_str or "").strip().lower()
        if tok.isdigit() and 1 <= int(tok) <= 9:
            cell = int(tok) - 1
        elif tok in _TTT_COORDS:
            cell = _TTT_COORDS[tok]
        else:
            return {"valid": False, "error": "Pick cell 1-9 (or a1..c3), e.g. /ttt 5"}
        board = int(state or "0")
        packed = ttt_step(board, cell, player)
        if packed == 0:
            return {"valid": False, "error": f"Cell {cell + 1} is already taken!"}
        status = (packed >> 24) & 0xFF
        new_board = packed & 0x00FFFFFF
        return {
            "valid": True,
            "board": str(new_board),
            "move_san": f"#{cell + 1}",
            "win": status in (2, 3),
            "draw": status == 4,
        }

    def pick_ai_move(self, state: str, *, ai_player: int = 2) -> Optional[str]:
        cell = ttt_ai_move(int(state or "0"), ai_player)
        return str(cell + 1) if 0 <= cell < 9 else None

    def compact_chat_board(self, state: str) -> str:
        b = int(state or "0")
        rows = []
        for r in range(3):
            cells = []
            for c in range(3):
                idx = r * 3 + c
                v = (b >> (idx * 2)) & 3
                cells.append("❌" if v == 1 else ("⭕" if v == 2 else str(idx + 1)))
            rows.append("".join(cells))
        return " / ".join(rows)


# ── 3. Othello / Reversi (8x8) ────────────────────────────────────────────────


class OthelloEngine:
    def new_game(self) -> str:
        # Standard center 4 discs: d4(27)=W, e5(36)=W, e4(28)=B, d5(35)=B
        w = (1 << 27) | (1 << 36)
        b = (1 << 28) | (1 << 35)
        return f"{w}:{b}"

    @staticmethod
    def _unpack(state: str) -> Tuple[int, int]:
        p = (state or "0:0").split(":")
        return int(p[0]), int(p[1])

    @staticmethod
    def _has_any_move(w: int, b: int, is_black: bool) -> bool:
        return any(othello_flips(w, b, sq, is_black) != 0 for sq in range(64))

    def make_move(self, state: str, move_str: str, *, player: int) -> Dict[str, Any]:
        tok = (move_str or "").strip().lower()
        if len(tok) != 2 or not ("a" <= tok[0] <= "h") or not ("1" <= tok[1] <= "8"):
            return {"valid": False, "error": "Use square a1-h8 (e.g. /othello d3)"}
        sq = (int(tok[1]) - 1) * 8 + (ord(tok[0]) - ord("a"))
        w, b = self._unpack(state)
        is_black = player == 1  # In Othello, Black (player 1) moves first
        flips = othello_flips(w, b, sq, is_black)
        if flips == 0:
            return {"valid": False, "error": f"{tok} doesn't outflank any opponent discs!"}
        bit = 1 << sq
        if is_black:
            b = (b | bit | flips)
            w = w & ~flips
        else:
            w = (w | bit | flips)
            b = b & ~flips
        opp_has = self._has_any_move(w, b, not is_black)
        my_has = self._has_any_move(w, b, is_black)
        game_over = (not opp_has) and (not my_has)
        b_cnt, w_cnt = b.bit_count(), w.bit_count()
        win = False
        draw = False
        winner_color: Optional[str] = None
        if game_over:
            if b_cnt == w_cnt:
                draw = True
            else:
                win = True
                winner_color = "white" if (b_cnt > w_cnt) else "black"  # player1='white' slot in GameState
        return {
            "valid": True,
            "board": f"{w}:{b}",
            "move_san": f"{tok} (+{flips.bit_count()})",
            "pass_turn": (not opp_has) and my_has,
            "win": win,
            "draw": draw,
            "winner_slot": winner_color,
            "scores": (b_cnt, w_cnt),
        }

    def pick_ai_move(self, state: str, *, ai_player: int = 2) -> Optional[str]:
        w, b = self._unpack(state)
        sq = othello_ai_sq(w, b, ai_player == 1)
        if 0 <= sq < 64:
            return chr(ord("a") + (sq % 8)) + str((sq // 8) + 1)
        return None

    def compact_chat_board(self, state: str) -> str:
        w, b = self._unpack(state)
        return f"⚫Black:{b.bit_count()} vs ⚪White:{w.bit_count()} (8x8 Reversi)"


# ── 4. 21-Stones Nim ──────────────────────────────────────────────────────────


class NimEngine:
    def new_game(self) -> str:
        return "21"

    def make_move(self, state: str, move_str: str, *, player: int = 1) -> Dict[str, Any]:
        tok = (move_str or "").strip()
        if not tok.isdigit() or int(tok) not in (1, 2, 3):
            return {"valid": False, "error": "Take 1, 2, or 3 stones (e.g. /nim 2)"}
        stones = int(state or "21")
        take = int(tok)
        rem = nim_step(stones, take)
        if rem == 0xFFFFFFFF:
            return {"valid": False, "error": f"Only {stones} stone(s) left — take 1..{min(3, stones)}!"}
        return {
            "valid": True,
            "board": str(rem),
            "move_san": f"-{take} ({rem} left)",
            "win": rem == 0,
            "draw": False,
        }

    def pick_ai_move(self, state: str, *, ai_player: int = 2) -> Optional[str]:
        stones = int(state or "0")
        return str(nim_ai_take(stones)) if stones > 0 else None

    def compact_chat_board(self, state: str) -> str:
        rem = int(state or "0")
        gems = "🪨" * min(rem, 12) + (f"+{rem - 12}" if rem > 12 else "")
        return f"{rem} stones left {gems} (take 1-3, last stone wins!)"


# ── 5. Rock-Paper-Scissors (`0=rock, 1=paper, 2=scissors`) ────────────────────

_RPS_MAP = {
    "r": 0, "rock": 0, "🪨": 0,
    "p": 1, "paper": 1, "📄": 1,
    "s": 2, "scissors": 2, "✂️": 2, "✂": 2,
}
_RPS_LABELS = {0: "🪨 ROCK", 1: "📄 PAPER", 2: "✂️ SCISSORS"}


def resolve_rps_vs_ai(choice_str: str, history: List[int]) -> Dict[str, Any]:
    tok = (choice_str or "").strip().lower()
    if tok not in _RPS_MAP:
        return {"valid": False, "error": "Choose rock, paper, or scissors (e.g. /rps rock)"}
    human = _RPS_MAP[tok]
    last_h = history[-1] if len(history) >= 1 else 3
    prev_h = history[-2] if len(history) >= 2 else 3
    ai = rps_ai_pick(last_h, prev_h, len(history) + 1)
    history.append(human)
    if len(history) > 16:
        del history[:-16]
    if human == ai:
        outcome = "DRAW"
    elif (human - ai) % 3 == 1:
        outcome = "WIN"
    else:
        outcome = "LOSS"
    return {
        "valid": True,
        "human_label": _RPS_LABELS[human],
        "ai_label": _RPS_LABELS[ai],
        "outcome": outcome,
    }
