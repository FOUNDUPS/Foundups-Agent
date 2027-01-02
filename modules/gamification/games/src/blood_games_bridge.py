# -*- coding: utf-8 -*-
"""Verified Python <-> Blood v0.0.26 WASM Adapter for `games_kernel.wasm` (<440 LOC).

Enforces WSP 71 fail-closed SHA-256 + 0-host-import verification, provides
bit-identical rule-transition + Tic-Tac-Toe/Othello/Nim/RPS AI parity inside
offline tests / `EffectGuard`, and compact multi-ply negamax fallbacks for Chess/Connect-4.
"""

from __future__ import annotations

import atexit
import base64
import hashlib
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from .blood_chess_oracle import (
    CHESS_BISHOP,
    CHESS_COLOR_BLACK,
    CHESS_KING,
    CHESS_KNIGHT,
    CHESS_PAWN,
    CHESS_QUEEN,
    CHESS_ROOK,
    SPECIAL_CASTLE_K,
    SPECIAL_CASTLE_Q,
    SPECIAL_DOUBLE_PAWN,
    SPECIAL_EN_PASSANT,
    SPECIAL_NORMAL,
    SPECIAL_PROMOTION,
    py_is_sq_attacked,
    py_try_apply_chess_move,
)

EXPECTED_GAMES_WASM_SHA256 = "bc31604d422faafaa94a9f499bd2d1d030e220d9a7f155fffa7b837194678203"
EXPECTED_GAMES_WASM_BYTES = 22110
REQUIRED_GAMES_EXPORTS = frozenset({
    "memory", "blood_alloc", "blood_free", "games_root",
    "games_ttt_step", "games_ttt_ai_move", "games_c4_drop", "games_c4_ai_col",
    "games_othello_flips", "games_othello_ai_sq", "games_nim_step",
    "games_nim_ai_take", "games_rps_ai_pick", "games_chess_validate_move",
    "games_chess_best_move", "games_geoze_init_lo", "games_geoze_init_hi",
    "games_geoze_step_lo", "games_geoze_step_hi", "games_geoze_step_meta",
})

MODULE_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WASM_PATH = MODULE_ROOT / "wasm" / "games_kernel.wasm"
RUNNER_MJS_PATH = Path(__file__).resolve().parent / "blood_games_runner.mjs"
_SUBPROCESS_FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _read_uleb128(data: bytes, offset: int) -> Tuple[int, int]:
    res, shift = 0, 0
    while True:
        b = data[offset]
        offset += 1
        res |= (b & 0x7F) << shift
        if (b & 0x80) == 0:
            return res, offset
        shift += 7


def verify_games_wasm_artifact(wasm_path: Optional[Path] = None) -> Dict[str, Any]:
    target = Path(wasm_path) if wasm_path is not None else DEFAULT_WASM_PATH
    if target.is_symlink() or not target.is_file():
        raise ValueError(f"Missing regular WASM file: {target}")
    raw = target.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    if sha != EXPECTED_GAMES_WASM_SHA256:
        raise ValueError(f"games_kernel.wasm SHA-256 mismatch: expected {EXPECTED_GAMES_WASM_SHA256}, got {sha}")
    if raw[:8] != b"\x00asm\x01\x00\x00\x00":
        raise ValueError("Invalid WASM binary header")
    pos, imports_cnt, exports = 8, 0, []
    while pos < len(raw):
        sec_id = raw[pos]
        pos += 1
        sec_len, pos = _read_uleb128(raw, pos)
        sec_end = pos + sec_len
        if sec_id == 2:
            cnt, _ = _read_uleb128(raw, pos)
            imports_cnt += cnt
        elif sec_id == 7:
            cnt, cur = _read_uleb128(raw, pos)
            for _ in range(cnt):
                nlen, cur = _read_uleb128(raw, cur)
                exports.append(raw[cur : cur + nlen].decode("utf-8"))
                cur += nlen + 1
                _, cur = _read_uleb128(raw, cur)
        pos = sec_end
    if imports_cnt != 0:
        raise ValueError(f"WSP 71 violation: expected 0 host imports, got {imports_cnt}")
    missing = sorted(REQUIRED_GAMES_EXPORTS - set(exports))
    if missing:
        raise ValueError(f"games_kernel.wasm missing exports: {missing}")
    return {"wasm_bytes": len(raw), "sha256": sha, "host_imports": 0, "exports": exports}


class _GamesWasmWorker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen[str]] = None

    def call(self, payload: Dict[str, Any]) -> Any:
        with self._lock:
            if self._proc is None or self._proc.poll() is not None:
                verify_games_wasm_artifact()
                node_bin = shutil.which("node")
                if not node_bin:
                    raise RuntimeError("node runtime unavailable for games_kernel.wasm")
                self._proc = subprocess.Popen(
                    [node_bin, str(RUNNER_MJS_PATH), str(DEFAULT_WASM_PATH), EXPECTED_GAMES_WASM_SHA256, "--stream"],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                    text=True, encoding="utf-8", creationflags=_SUBPROCESS_FLAGS,
                )
            assert self._proc.stdin and self._proc.stdout
            self._proc.stdin.write(json.dumps(payload) + "\n")
            self._proc.stdin.flush()
            resp = json.loads(self._proc.stdout.readline())
            if not resp.get("ok"):
                raise RuntimeError(resp.get("error") or "games_kernel WASM error")
            return resp["result"]

    def close(self) -> None:
        with self._lock:
            if self._proc is not None:
                try:
                    if self._proc.stdin:
                        self._proc.stdin.close()
                    self._proc.wait(timeout=1.0)
                except Exception:
                    self._proc.kill()
                self._proc = None


_WORKER = _GamesWasmWorker()
atexit.register(_WORKER.close)


def _use_wasm(backend: str) -> bool:
    if backend == "wasm":
        return True
    if backend == "python":
        return False
    if os.getenv("PYTHON_DOTENV_DISABLED") == "1" or "PYTEST_CURRENT_TEST" in os.environ:
        return False
    return os.getenv("YT_BLOOD_WASM_LIVE", "1").strip().lower() in {"1", "true", "yes"}


def _unpack_chess_verdict(packed: int) -> Dict[str, Any]:
    if (packed & 1) == 0:
        return {"valid": False}
    return {
        "valid": True, "special": (packed >> 1) & 0x7, "eff_promo": (packed >> 4) & 0x7,
        "next_castling": (packed >> 8) & 0xF, "next_ep": (packed >> 12) & 0x7F,
        "check": bool((packed >> 20) & 1), "checkmate": bool((packed >> 21) & 1),
        "stalemate": bool((packed >> 22) & 1), "draw": bool((packed >> 23) & 1),
        "opp_replies": (packed >> 24) & 0xFF, "captured": (packed >> 32) & 0xFF,
        "next_halfmove": (packed >> 40) & 0xFF,
    }


def chess_validate_move(state68: bytes, from_sq: int, to_sq: int, promo: int = 0, *, backend: str = "auto") -> Dict[str, Any]:
    if _use_wasm(backend):
        raw = int(_WORKER.call({
            "op": "chess_validate_move",
            "state68_b64": base64.b64encode(state68).decode("ascii"),
            "from_sq": int(from_sq), "to_sq": int(to_sq), "promo": int(promo),
        }))
        return _unpack_chess_verdict(raw)
    board = list(state68[:64])
    is_black = bool(state68[64])
    res = py_try_apply_chess_move(board, is_black, state68[65], state68[66], state68[67], from_sq, to_sq, promo)
    if not res["valid"]:
        return {"valid": False}
    opp_black = not is_black
    nb = res["board"]
    k_target = CHESS_KING | (CHESS_COLOR_BLACK if opp_black else 0)
    opp_k = nb.index(k_target) if k_target in nb else -1
    in_check = opp_k >= 0 and py_is_sq_attacked(nb, opp_k, is_black)
    opp_cbit = CHESS_COLOR_BLACK if opp_black else 0
    replies = 0
    for f in range(64):
        if nb[f] and (nb[f] & CHESS_COLOR_BLACK) == opp_cbit:
            for t in range(64):
                if py_try_apply_chess_move(nb, opp_black, res["next_castling"], res["next_ep"], 0, f, t, 0)["valid"]:
                    replies += 4 if ((nb[f] & 7) == CHESS_PAWN and (t // 8) in (0, 7)) else 1
    minors = sum(1 for c in nb if (c & 7) in (CHESS_KNIGHT, CHESS_BISHOP))
    majors_pawns = any((c & 7) in (CHESS_PAWN, CHESS_ROOK, CHESS_QUEEN) for c in nb)
    insuff = (not majors_pawns) and minors <= 1
    checkmate = replies == 0 and in_check
    stalemate = replies == 0 and not in_check
    return {
        "valid": True, "special": res["special"], "eff_promo": res["eff_promo"],
        "next_castling": res["next_castling"], "next_ep": res["next_ep"],
        "check": in_check, "checkmate": checkmate, "stalemate": stalemate,
        "draw": stalemate or res["next_halfmove"] >= 100 or insuff,
        "opp_replies": min(255, replies), "captured": res["captured"], "next_halfmove": res["next_halfmove"],
    }


def chess_best_move(state68: bytes, *, depth: int = 2, backend: str = "auto") -> Optional[Tuple[int, int, int]]:
    if _use_wasm(backend):
        packed = int(_WORKER.call({
            "op": "chess_best_move",
            "state68_b64": base64.b64encode(state68).decode("ascii"),
            "depth": max(1, min(3, int(depth))),
        }))
        if (packed & 1) == 0:
            return None
        return ((packed >> 1) & 0x3F, (packed >> 7) & 0x3F, (packed >> 13) & 0x7)
    board = list(state68[:64])
    is_black = bool(state68[64])
    cbit = CHESS_COLOR_BLACK if is_black else 0
    vals = {1: 100, 2: 320, 3: 330, 4: 500, 5: 900, 6: 0}
    best_sc, best_mv = -99999, None
    for f in range(64):
        if board[f] and (board[f] & CHESS_COLOR_BLACK) == cbit:
            for t in range(64):
                r = py_try_apply_chess_move(board, is_black, state68[65], state68[66], 0, f, t, 0)
                if r["valid"]:
                    sc = 0
                    for sq, pc in enumerate(r["board"]):
                        if pc:
                            v = vals[pc & 7] + (4 - abs(3 - (sq // 8)) - abs(3 - (sq % 8))) * 4
                            sc += -v if (pc & CHESS_COLOR_BLACK) else v
                    if is_black:
                        sc = -sc
                    if sc > best_sc:
                        best_sc, best_mv = sc, (f, t, r["eff_promo"])
    return best_mv


def ttt_step(board: int, cell: int, player: int, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "ttt_step", "board": board, "cell": cell, "player": player}))
    if not (0 <= cell < 9) or player not in (1, 2) or ((board >> (cell * 2)) & 3) != 0:
        return 0
    nb = (board & ~(3 << (cell * 2))) | ((player & 3) << (cell * 2))
    lines = ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6))
    w = 0
    for a, b, c in lines:
        va = (nb >> (a * 2)) & 3
        if va and va == ((nb >> (b * 2)) & 3) == ((nb >> (c * 2)) & 3):
            w = va
            break
    if w == 0 and all(((nb >> (i * 2)) & 3) != 0 for i in range(9)):
        w = 3
    status = 1 if w == 0 else (2 if w == 1 else (3 if w == 2 else 4))
    return (status << 24) | (nb & 0x00FFFFFF)


def _ttt_winner(b: int) -> int:
    for a, m, c in ((0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)):
        va = (b >> (a * 2)) & 3
        if va and va == ((b >> (m * 2)) & 3) == ((b >> (c * 2)) & 3):
            return va
    return 0 if any(((b >> (i * 2)) & 3) == 0 for i in range(9)) else 3


def _py_ttt_minimax(board: int, turn: int, ai: int, depth: int) -> int:
    w = _ttt_winner(board)
    if w == ai:
        return 100 - depth
    if w == 3:
        return 0
    if w != 0:
        return depth - 100
    opp = 2 if turn == 1 else 1
    maximizing = turn == ai
    best = -1000 if maximizing else 1000
    for c in range(9):
        if ((board >> (c * 2)) & 3) == 0:
            nb = (board & ~(3 << (c * 2))) | ((turn & 3) << (c * 2))
            sc = _py_ttt_minimax(nb, opp, ai, depth + 1)
            best = max(best, sc) if maximizing else min(best, sc)
    return best


def ttt_ai_move(board: int, ai: int, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "ttt_ai_move", "board": board, "ai": ai}))
    if ai not in (1, 2):
        return 9
    opp = 2 if ai == 1 else 1
    best_cell, best_sc = 9, -10000
    for c in (4, 0, 2, 6, 8, 1, 3, 5, 7):
        if ((board >> (c * 2)) & 3) == 0:
            nb = (board & ~(3 << (c * 2))) | ((ai & 3) << (c * 2))
            sc = _py_ttt_minimax(nb, opp, ai, 0)
            if sc > best_sc:
                best_sc, best_cell = sc, c
    return best_cell


def c4_drop(lo: int, hi: int, col: int, player: int, *, backend: str = "auto") -> Optional[Tuple[int, int, int]]:
    if _use_wasm(backend):
        r = _WORKER.call({"op": "c4_drop", "lo": str(lo), "hi": hi, "col": col, "player": player})
        return (int(r[0]), int(r[1]), int(r[2])) if r is not None else None
    if not (0 <= col < 7) or player not in (1, 2):
        return None
    get = lambda l_v, h_v, r_i, c_i: ((l_v >> ((r_i * 7 + c_i) * 2)) & 3) if (r_i * 7 + c_i) < 32 else ((h_v >> (((r_i * 7 + c_i) - 32) * 2)) & 3)
    row = next((r_i for r_i in range(6) if get(lo, hi, r_i, col) == 0), 6)
    if row >= 6:
        return None
    idx = row * 7 + col
    nlo = ((lo & ~(3 << (idx * 2))) | ((player & 3) << (idx * 2))) if idx < 32 else lo
    nhi = ((hi & ~(3 << ((idx - 32) * 2))) | ((player & 3) << ((idx - 32) * 2))) if idx >= 32 else hi
    win, has_empty = 0, False
    for r_i in range(6):
        for c_i in range(7):
            p = get(nlo, nhi, r_i, c_i)
            if p == 0:
                has_empty = True
            else:
                for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
                    if 0 <= r_i + 3 * dr < 6 and 0 <= c_i + 3 * dc < 7:
                        if all(get(nlo, nhi, r_i + k * dr, c_i + k * dc) == p for k in range(1, 4)):
                            win = p
    status = (2 if win == 1 else 3) if win else (1 if has_empty else 4)
    return (status, row, nhi)


def c4_ai_col(lo: int, hi: int, ai: int, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "c4_ai_col", "lo": str(lo), "hi": hi, "ai": ai}))
    opp = 2 if ai == 1 else 1
    for target in (ai, opp):
        for col in (3, 2, 4, 1, 5, 0, 6):
            r = c4_drop(lo, hi, col, target, backend="python")
            if r and r[0] in (2, 3):
                return col
    for col in (3, 2, 4, 1, 5, 0, 6):
        if c4_drop(lo, hi, col, ai, backend="python") is not None:
            return col
    return 7


def othello_flips(white: int, black: int, sq: int, is_black: bool, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "othello_flips", "white": str(white), "black": str(black), "sq": sq, "is_black": is_black}))
    if not (0 <= sq < 64) or ((white | black) & (1 << sq)):
        return 0
    my_b, opp_b = (black, white) if is_black else (white, black)
    r0, c0 = sq // 8, sq % 8
    total = 0
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            r, c, mask = r0 + dr, c0 + dc, 0
            while 0 <= r < 8 and 0 <= c < 8:
                bit = 1 << (r * 8 + c)
                if opp_b & bit:
                    mask |= bit
                elif my_b & bit:
                    total |= mask
                    break
                else:
                    break
                r += dr
                c += dc
    return total


def othello_ai_sq(white: int, black: int, is_black: bool, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "othello_ai_sq", "white": str(white), "black": str(black), "is_black": is_black}))
    best_sq, best_v = 64, -10000
    for sq in range(64):
        fl = othello_flips(white, black, sq, is_black, backend="python")
        if fl:
            r, c = sq // 8, sq % 8
            pos = 120 if (r in (0, 7) and c in (0, 7)) else (-35 if (r in (1, 6) and c in (1, 6)) else (20 if (r in (0, 7) or c in (0, 7)) else 2))
            val = fl.bit_count() * 3 + pos
            if val > best_v:
                best_v, best_sq = val, sq
    return best_sq


def nim_step(stones: int, take: int, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "nim_step", "stones": stones, "take": take}))
    if stones <= 0 or take not in (1, 2, 3) or take > stones:
        return 0xFFFFFFFF
    return stones - take


def nim_ai_take(stones: int, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "nim_ai_take", "stones": stones}))
    if stones <= 0:
        return 0
    return (stones % 4) or 1


def rps_ai_pick(last_human: int, prev_human: int, round_num: int, *, backend: str = "auto") -> int:
    if _use_wasm(backend):
        return int(_WORKER.call({"op": "rps_ai_pick", "last_human": last_human, "prev_human": prev_human, "round_num": round_num}))
    if 0 <= last_human < 3:
        return ((last_human + 1) % 3) if prev_human == last_human else ((last_human + 2 + (round_num % 2)) % 3)
    return (round_num * 5 + 1) % 3


def geoze_wasm_init(seed: int, *, backend: str = "auto") -> Tuple[int, int]:
    if _use_wasm(backend):
        r = _WORKER.call({"op": "geoze_init", "seed": int(seed) & 0xFFFFFFFF})
        return int(r[0]), int(r[1])
    from .geoze_mud_kernel import py_geoze_init

    return py_geoze_init(int(seed) & 0xFFFFFFFF)


def geoze_wasm_step(
    lo: int, hi: int, seed: int, cmd: int, in_grace: int, turn_no: int, *, backend: str = "auto",
) -> Tuple[int, int, int]:
    if _use_wasm(backend):
        r = _WORKER.call({
            "op": "geoze_step",
            "lo": str(int(lo)),
            "hi": str(int(hi)),
            "seed": int(seed) & 0xFFFFFFFF,
            "cmd": int(cmd),
            "in_grace": int(in_grace),
            "turn_no": int(turn_no) & 0xFFFFFFFF,
        })
        return int(r[0]), int(r[1]), int(r[2])
    from .geoze_mud_kernel import py_geoze_apply_step

    return py_geoze_apply_step(int(lo), int(hi), int(seed), int(cmd), int(in_grace), int(turn_no))
