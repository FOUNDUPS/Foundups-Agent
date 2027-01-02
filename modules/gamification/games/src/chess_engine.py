# -*- coding: utf-8 -*-
"""Zero-Dependency Blood v0.0.26 WASM FIDE Chess Engine (`CHESS_AVAILABLE = True`).

Replaces the optional external `python-chess` dependency with our verified
zero-capability `Blood v0.0.26` WASM chess kernel (`games_kernel.wasm`) plus a
100% bit-identical pure-Python parity oracle so `/chess` works everywhere out
of the box (2-player piece-to-piece AND `/chess ai` vs `0102`).
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .blood_games_bridge import (
    CHESS_COLOR_BLACK,
    CHESS_KING,
    CHESS_PAWN,
    CHESS_QUEEN,
    CHESS_ROOK,
    SPECIAL_CASTLE_K,
    SPECIAL_CASTLE_Q,
    SPECIAL_EN_PASSANT,
    SPECIAL_PROMOTION,
    chess_best_move,
    chess_validate_move,
    py_try_apply_chess_move,
)

CHESS_AVAILABLE = True
STARTING_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"

_CHAR_TO_CODE = {
    "P": 1, "N": 2, "B": 3, "R": 4, "Q": 5, "K": 6,
    "p": 9, "n": 10, "b": 11, "r": 12, "q": 13, "k": 14,
}
_CODE_TO_CHAR = {v: k for k, v in _CHAR_TO_CODE.items()}
_CODE_TO_UNICODE = {
    1: "♙", 2: "♘", 3: "♗", 4: "♖", 5: "♕", 6: "♔",
    9: "♟", 10: "♞", 11: "♝", 12: "♜", 13: "♛", 14: "♚",
}
_PROMO_CHAR_TO_CODE = {"n": 2, "b": 3, "r": 4, "q": 5}
_PROMO_CODE_TO_SAN = {2: "N", 3: "B", 4: "R", 5: "Q"}
_PT_TO_SAN = {2: "N", 3: "B", 4: "R", 5: "Q", 6: "K"}
_PT_TO_NAME = {1: "Pawn", 2: "Knight", 3: "Bishop", 4: "Rook", 5: "Queen", 6: "King"}


def sq_to_name(sq: int) -> str:
    return chr(ord("a") + (sq % 8)) + str((sq // 8) + 1)


def name_to_sq(name: str) -> int:
    if len(name) != 2 or not ("a" <= name[0] <= "h") or not ("1" <= name[1] <= "8"):
        return -1
    return (int(name[1]) - 1) * 8 + (ord(name[0]) - ord("a"))


def parse_fen(fen: str) -> Tuple[List[int], int, int, int, int, int]:
    parts = (fen or STARTING_FEN).strip().split()
    placement = parts[0]
    side = 1 if (len(parts) > 1 and parts[1] == "b") else 0
    cast_str = parts[2] if len(parts) > 2 else "-"
    ep_str = parts[3] if len(parts) > 3 else "-"
    halfmove = min(255, max(0, int(parts[4]))) if len(parts) > 4 and parts[4].isdigit() else 0
    fullmove = max(1, int(parts[5])) if len(parts) > 5 and parts[5].isdigit() else 1

    board = [0] * 64
    rows = placement.split("/")
    if len(rows) != 8:
        raise ValueError(f"Invalid FEN placement: {fen}")
    for r_idx, row in enumerate(rows):
        rank = 7 - r_idx
        file_idx = 0
        for ch in row:
            if ch.isdigit():
                file_idx += int(ch)
            elif ch in _CHAR_TO_CODE and file_idx < 8:
                board[rank * 8 + file_idx] = _CHAR_TO_CODE[ch]
                file_idx += 1
            else:
                raise ValueError(f"Invalid FEN char '{ch}' in {fen}")
    castling = (
        (1 if "K" in cast_str else 0)
        | (2 if "Q" in cast_str else 0)
        | (4 if "k" in cast_str else 0)
        | (8 if "q" in cast_str else 0)
    )
    ep_sq = name_to_sq(ep_str)
    if ep_sq < 0:
        ep_sq = 64
    return board, side, castling, ep_sq, halfmove, fullmove


def encode_state68(board: List[int], side: int, castling: int, ep_sq: int, halfmove: int) -> bytes:
    return bytes(board[:64] + [side & 1, castling & 0xF, ep_sq & 0x7F, min(255, max(0, halfmove))])


def serialize_fen(board: List[int], side: int, castling: int, ep_sq: int, halfmove: int, fullmove: int) -> str:
    rows: List[str] = []
    for rank in range(7, -1, -1):
        empty = 0
        out = ""
        for f in range(8):
            code = board[rank * 8 + f]
            if code == 0:
                empty += 1
            else:
                if empty:
                    out += str(empty)
                    empty = 0
                out += _CODE_TO_CHAR[code]
        if empty:
            out += str(empty)
        rows.append(out)
    c_str = (
        ("K" if (castling & 1) else "")
        + ("Q" if (castling & 2) else "")
        + ("k" if (castling & 4) else "")
        + ("q" if (castling & 8) else "")
    ) or "-"
    ep_str = sq_to_name(ep_sq) if 0 <= ep_sq < 64 else "-"
    return f"{'/'.join(rows)} {'b' if side else 'w'} {c_str} {ep_str} {halfmove} {fullmove}"


def _enumerate_legal_tuples(
    board: List[int], side: int, castling: int, ep_sq: int, halfmove: int
) -> List[Tuple[int, int, int, str, str]]:
    """Return list of `(from_sq, to_sq, promo, uci, san)` for all legal moves."""
    is_black = bool(side)
    cbit = CHESS_COLOR_BLACK if is_black else 0
    raw_moves: List[Tuple[int, int, int, Dict]] = []
    for f in range(64):
        p = board[f]
        if p == 0 or (p & CHESS_COLOR_BLACK) != cbit:
            continue
        pt = p & 7
        for t in range(64):
            is_promo = pt == CHESS_PAWN and ((is_black and (t // 8) == 0) or (not is_black and (t // 8) == 7))
            promos = (5, 4, 3, 2) if is_promo else (0,)
            for pr in promos:
                res = py_try_apply_chess_move(board, is_black, castling, ep_sq, halfmove, f, t, pr)
                if res["valid"]:
                    raw_moves.append((f, t, pr, res))

    out: List[Tuple[int, int, int, str, str]] = []
    for f, t, pr, res in raw_moves:
        p = board[f]
        pt = p & 7
        uci = sq_to_name(f) + sq_to_name(t) + ({2: "n", 3: "b", 4: "r", 5: "q"}.get(pr, ""))
        if res["special"] == SPECIAL_CASTLE_K:
            san = "O-O"
        elif res["special"] == SPECIAL_CASTLE_Q:
            san = "O-O-O"
        elif pt == CHESS_PAWN:
            is_cap = res["captured"] != 0 or res["special"] == SPECIAL_EN_PASSANT
            san = (sq_to_name(f)[0] + "x" + sq_to_name(t)) if is_cap else sq_to_name(t)
            if res["special"] == SPECIAL_PROMOTION or pr:
                san += "=" + _PROMO_CODE_TO_SAN.get(res["eff_promo"] or pr or 5, "Q")
        else:
            letter = _PT_TO_SAN[pt]
            peers = [
                pf for (pf, pt_to, ppr, _) in raw_moves
                if pf != f and pt_to == t and ppr == pr and (board[pf] & 7) == pt
            ]
            disamb = ""
            if peers:
                same_file = any((pf % 8) == (f % 8) for pf in peers)
                same_rank = any((pf // 8) == (f // 8) for pf in peers)
                if not same_file:
                    disamb = sq_to_name(f)[0]
                elif not same_rank:
                    disamb = sq_to_name(f)[1]
                else:
                    disamb = sq_to_name(f)
            cap = "x" if res["captured"] != 0 else ""
            san = f"{letter}{disamb}{cap}{sq_to_name(t)}"
        out.append((f, t, pr, uci, san))
    return out


class ChessEngine:
    """Zero-dependency Blood WASM FIDE Chess Engine."""

    def __init__(self) -> None:
        self._board = None
        self._board_fen: str = STARTING_FEN

    def new_game(self) -> str:
        self._board_fen = STARTING_FEN
        return self._board_fen

    def make_move(self, fen: str, move_str: str) -> Dict:
        board, side, castling, ep_sq, halfmove, fullmove = parse_fen(fen)
        legal = _enumerate_legal_tuples(board, side, castling, ep_sq, halfmove)
        token = (move_str or "").strip()
        clean_san = token.rstrip("+#!?").replace("0-0-0", "O-O-O").replace("0-0", "O-O")
        clean_uci = token.lower().replace("-", "").replace("=", "")

        chosen: Optional[Tuple[int, int, int, str, str]] = None
        for entry in legal:
            f, t, pr, uci, san = entry
            if clean_uci == uci or (len(clean_uci) == 4 and pr == 5 and uci == clean_uci + "q") or clean_san == san:
                chosen = entry
                break
        if chosen is None:
            for entry in legal:
                san = entry[4]
                if clean_san.lower() == san.lower() and not (clean_san[:1] == "B" and san[:1] == "b"):
                    chosen = entry
                    break

        if chosen is None:
            sample = [e[4] for e in legal[:10]]
            return {
                "valid": False,
                "error": f"Legal moves include: {', '.join(sample)}" + ("..." if len(legal) > 10 else ""),
            }

        f, t, pr, uci, san = chosen
        state68 = encode_state68(board, side, castling, ep_sq, halfmove)
        verdict = chess_validate_move(state68, f, t, pr)
        if not verdict["valid"]:
            return {"valid": False, "error": "Move rejected by Blood chess kernel"}

        applied = py_try_apply_chess_move(board, bool(side), castling, ep_sq, halfmove, f, t, pr)
        moving_pt = board[f] & 7
        from_name, to_name = sq_to_name(f), sq_to_name(t)
        is_ep = applied["special"] == SPECIAL_EN_PASSANT
        cap_code = applied["captured"]
        cap_piece = "Pawn" if is_ep else (_PT_TO_NAME.get(cap_code & 7) if cap_code else None)
        cap_sq = sq_to_name((f // 8) * 8 + (t % 8)) if is_ep else (to_name if cap_code else None)
        castle_side = (
            "kingside" if applied["special"] == SPECIAL_CASTLE_K
            else ("queenside" if applied["special"] == SPECIAL_CASTLE_Q else None)
        )
        promo_name = _PT_TO_NAME.get(applied["eff_promo"] or pr) if (applied["special"] == SPECIAL_PROMOTION or pr) else None
        next_side = 1 - side
        next_full = fullmove + (1 if side == 1 else 0)
        new_fen = serialize_fen(
            applied["board"],
            next_side,
            verdict["next_castling"],
            verdict["next_ep"],
            verdict["next_halfmove"],
            next_full,
        )
        self._board_fen = new_fen
        suffix = "#" if verdict["checkmate"] else ("+" if verdict["check"] else "")
        return {
            "valid": True,
            "board": new_fen,
            "move_uci": uci,
            "move_san": san + suffix,
            "piece_name": _PT_TO_NAME.get(moving_pt, "Piece"),
            "from_sq": from_name,
            "to_sq": to_name,
            "captured_piece": cap_piece,
            "captured_sq": cap_sq,
            "castle_side": castle_side,
            "promoted_to": promo_name,
            "check": verdict["check"],
            "checkmate": verdict["checkmate"],
            "stalemate": verdict["stalemate"],
            "draw": verdict["draw"] and not verdict["checkmate"],
        }

    def pick_ai_move(self, fen: str, *, depth: int = 2) -> Optional[str]:
        board, side, castling, ep_sq, halfmove, _ = parse_fen(fen)
        state68 = encode_state68(board, side, castling, ep_sq, halfmove)
        picked = chess_best_move(state68, depth=depth)
        if not picked:
            return None
        f, t, pr = picked
        return sq_to_name(f) + sq_to_name(t) + ({2: "n", 3: "b", 4: "r", 5: "q"}.get(pr, ""))

    def board_to_text(self, fen: str) -> str:
        board, _, _, _, _, _ = parse_fen(fen)
        lines: List[str] = []
        for rank in range(7, -1, -1):
            row = [(_CODE_TO_CHAR.get(board[rank * 8 + f], ".")) for f in range(8)]
            lines.append(" ".join(row))
        return "\n".join(lines)

    def compact_chat_board(self, fen: str) -> str:
        """Compact single-line rank summary safe for YouTube Live Chat's 200-char limit."""
        board, side, _, _, _, fullmove = parse_fen(fen)
        w_cnt = sum(1 for c in board if 0 < c < 8)
        b_cnt = sum(1 for c in board if c >= 9)
        top_ranks = []
        for rank in (7, 4, 3, 0):
            r_str = "".join(_CODE_TO_UNICODE.get(board[rank * 8 + f], "·") for f in range(8))
            top_ranks.append(f"{rank+1}:{r_str}")
        return f"Move {fullmove} ({'Black' if side else 'White'}) W:{w_cnt} B:{b_cnt} | " + " ".join(top_ranks)

    def mind_board_summary(self, fen: str) -> str:
        """Single-line blindfold Mind Chess piece-coordinate map for YouTube LiveChat."""
        board, side, _, _, _, fullmove = parse_fen(fen)

        def _fmt_side(is_blk: bool) -> str:
            cbit = CHESS_COLOR_BLACK if is_blk else 0
            majors: List[str] = []
            pawns: List[str] = []
            for pt_order, sym in ((6, "K"), (5, "Q"), (4, "R"), (3, "B"), (2, "N")):
                sqs = [sq_to_name(i) for i, c in enumerate(board) if c and (c & CHESS_COLOR_BLACK) == cbit and (c & 7) == pt_order]
                if sqs:
                    majors.append(f"{sym}{','.join(sqs)}")
            for i, c in enumerate(board):
                if c and (c & CHESS_COLOR_BLACK) == cbit and (c & 7) == 1:
                    pawns.append(sq_to_name(i))
            if pawns:
                majors.append(f"P({','.join(pawns)})" if len(pawns) <= 4 else f"P×{len(pawns)}")
            return " ".join(majors) or "none"

        turn_lbl = "Black" if side else "White"
        return f"🧠 MIND CHESS M{fullmove} ({turn_lbl}) | W: {_fmt_side(False)} | B: {_fmt_side(True)}"

    def get_legal_moves(self, fen: str) -> List[str]:
        board, side, castling, ep_sq, halfmove, _ = parse_fen(fen)
        return [e[4] for e in _enumerate_legal_tuples(board, side, castling, ep_sq, halfmove)]
