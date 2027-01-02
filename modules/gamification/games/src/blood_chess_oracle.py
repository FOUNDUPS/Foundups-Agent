# -*- coding: utf-8 -*-
"""Pure-Python FIDE Chess Parity Oracle for `games_kernel.wasm` (`WSP 62` <200 LOC)."""

from __future__ import annotations

from typing import Any, Dict, List

CHESS_PAWN = 1
CHESS_KNIGHT = 2
CHESS_BISHOP = 3
CHESS_ROOK = 4
CHESS_QUEEN = 5
CHESS_KING = 6
CHESS_COLOR_BLACK = 8

SPECIAL_NORMAL = 0
SPECIAL_DOUBLE_PAWN = 1
SPECIAL_EN_PASSANT = 2
SPECIAL_CASTLE_K = 3
SPECIAL_CASTLE_Q = 4
SPECIAL_PROMOTION = 5


def py_is_sq_attacked(board: List[int], sq: int, by_black: bool) -> bool:
    r0, f0 = sq // 8, sq % 8
    cbit = CHESS_COLOR_BLACK if by_black else 0
    pr = r0 + (1 if by_black else -1)
    if 0 <= pr < 8:
        if f0 - 1 >= 0 and board[pr * 8 + (f0 - 1)] == (CHESS_PAWN | cbit):
            return True
        if f0 + 1 < 8 and board[pr * 8 + (f0 + 1)] == (CHESS_PAWN | cbit):
            return True
    for dr, df in ((-2, -1), (-2, 1), (-1, -2), (-1, 2), (1, -2), (1, 2), (2, -1), (2, 1)):
        nr, nf = r0 + dr, f0 + df
        if 0 <= nr < 8 and 0 <= nf < 8 and board[nr * 8 + nf] == (CHESS_KNIGHT | cbit):
            return True
    for dr in (-1, 0, 1):
        for df in (-1, 0, 1):
            if (dr or df) and 0 <= r0 + dr < 8 and 0 <= f0 + df < 8:
                if board[(r0 + dr) * 8 + (f0 + df)] == (CHESS_KING | cbit):
                    return True
    rays = ((-1, 0, True), (1, 0, True), (0, -1, True), (0, 1, True),
            (-1, -1, False), (-1, 1, False), (1, -1, False), (1, 1, False))
    for dr, df, orth in rays:
        sr, sf = r0 + dr, f0 + df
        while 0 <= sr < 8 and 0 <= sf < 8:
            p = board[sr * 8 + sf]
            if p != 0:
                if (p & CHESS_COLOR_BLACK) == cbit:
                    pt = p & 7
                    if pt == CHESS_QUEEN or (orth and pt == CHESS_ROOK) or (not orth and pt == CHESS_BISHOP):
                        return True
                break
            sr += dr
            sf += df
    return False


def _clear_rook_castling(castling: int, sq: int) -> int:
    return {0: castling & ~2, 7: castling & ~1, 56: castling & ~8, 63: castling & ~4}.get(sq, castling)


def py_try_apply_chess_move(
    board: List[int], is_black: bool, castling: int, ep_sq: int, halfmove: int,
    from_sq: int, to_sq: int, promo: int,
) -> Dict[str, Any]:
    inv = {"valid": False}
    if not (0 <= from_sq < 64 and 0 <= to_sq < 64) or from_sq == to_sq:
        return inv
    p = board[from_sq]
    my_cbit = CHESS_COLOR_BLACK if is_black else 0
    if p == 0 or (p & CHESS_COLOR_BLACK) != my_cbit:
        return inv
    dst = board[to_sq]
    if dst != 0 and (dst & CHESS_COLOR_BLACK) == my_cbit:
        return inv
    pt = p & 7
    r1, f1 = from_sq // 8, from_sq % 8
    r2, f2 = to_sq // 8, to_sq % 8
    dr, df = r2 - r1, f2 - f1
    nb = list(board)
    ncast, nep, special, eff_promo, captured = castling, 64, SPECIAL_NORMAL, 0, dst

    if pt == CHESS_PAWN:
        d = -1 if is_black else 1
        start_r, promo_r = (6, 0) if is_black else (1, 7)
        if df == 0 and dr == d and dst == 0:
            pass
        elif df == 0 and dr == 2 * d and r1 == start_r and dst == 0 and board[(r1 + d) * 8 + f1] == 0:
            special, nep = SPECIAL_DOUBLE_PAWN, (r1 + d) * 8 + f1
        elif abs(df) == 1 and dr == d and dst != 0:
            pass
        elif abs(df) == 1 and dr == d and dst == 0 and to_sq == ep_sq:
            special = SPECIAL_EN_PASSANT
            captured = nb[r1 * 8 + f2]
            nb[r1 * 8 + f2] = 0
        else:
            return inv
        if r2 == promo_r:
            special = SPECIAL_PROMOTION
            eff_promo = promo if 2 <= promo <= 5 else 5
        elif promo != 0:
            return inv
    elif pt == CHESS_KNIGHT:
        if promo != 0 or sorted((abs(dr), abs(df))) != [1, 2]:
            return inv
    elif pt in (CHESS_BISHOP, CHESS_ROOK, CHESS_QUEEN):
        if promo != 0:
            return inv
        diag = abs(dr) == abs(df) and dr != 0
        orth = (dr == 0 or df == 0) and (dr != 0 or df != 0)
        if (pt == CHESS_BISHOP and not diag) or (pt == CHESS_ROOK and not orth) or (pt == CHESS_QUEEN and not (diag or orth)):
            return inv
        sr = 0 if dr == 0 else (1 if dr > 0 else -1)
        sf = 0 if df == 0 else (1 if df > 0 else -1)
        cr, cf = r1 + sr, f1 + sf
        while (cr, cf) != (r2, f2):
            if board[cr * 8 + cf] != 0:
                return inv
            cr += sr
            cf += sf
    elif pt == CHESS_KING:
        if promo != 0:
            return inv
        if abs(dr) <= 1 and abs(df) <= 1:
            pass
        elif dr == 0 and df == 2:
            rbit, hsq = (4, 60) if is_black else (1, 4)
            if from_sq != hsq or not (castling & rbit) or dst != 0 or board[hsq + 1] or board[hsq + 2]:
                return inv
            if board[hsq + 3] != (CHESS_ROOK | my_cbit):
                return inv
            if py_is_sq_attacked(board, hsq, not is_black) or py_is_sq_attacked(board, hsq + 1, not is_black):
                return inv
            special = SPECIAL_CASTLE_K
            nb[hsq + 1], nb[hsq + 3] = nb[hsq + 3], 0
        elif dr == 0 and df == -2:
            rbit, hsq = (8, 60) if is_black else (2, 4)
            if from_sq != hsq or not (castling & rbit) or dst != 0 or board[hsq - 1] or board[hsq - 2] or board[hsq - 3]:
                return inv
            if board[hsq - 4] != (CHESS_ROOK | my_cbit):
                return inv
            if py_is_sq_attacked(board, hsq, not is_black) or py_is_sq_attacked(board, hsq - 1, not is_black):
                return inv
            special = SPECIAL_CASTLE_Q
            nb[hsq - 1], nb[hsq - 4] = nb[hsq - 4], 0
        else:
            return inv

    nb[from_sq] = 0
    nb[to_sq] = (eff_promo | my_cbit) if eff_promo else p
    if pt == CHESS_KING:
        ncast = ncast & (~12 if is_black else ~3)
    ncast = _clear_rook_castling(_clear_rook_castling(ncast, from_sq), to_sq) & 0xF
    k_target = CHESS_KING | my_cbit
    ksq = nb.index(k_target) if k_target in nb else -1
    if ksq < 0 or py_is_sq_attacked(nb, ksq, not is_black):
        return inv
    nhalf = 0 if (pt == CHESS_PAWN or captured != 0) else min(255, halfmove + 1)
    return {
        "valid": True, "board": nb, "next_castling": ncast, "next_ep": nep,
        "next_halfmove": nhalf, "captured": captured, "special": special, "eff_promo": eff_promo,
    }
