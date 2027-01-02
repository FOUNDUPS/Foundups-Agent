# -*- coding: utf-8 -*-
"""LiveChat Slash & Bang Game Command Router for 0102 Blood Arcade (`WSP 11`, `WSP 62`).

Supports BOTH 2-player piece-to-piece matchmaking AND instant `vs 0102` Blood WASM AI:
  - `/games` (or `!games`): list all 7 Blood-powered LiveChat games
  - `/chess` | `/chess ai` | `/chess e2e4` | `/chess Nf3` | `/chess board` | `/chess resign`
  - `/checkers` | `/checkers ai` | `/checkers b3c4`
  - `/c4` (or `/connect4`) | `/c4 ai` | `/c4 4`
  - `/ttt` | `/ttt ai` | `/ttt 5`
  - `/othello` (or `/reversi`) | `/othello ai` | `/othello d3`
  - `/nim` | `/nim ai` | `/nim 2`
  - `/rps rock|paper|scissors`
  - `/move <mv>` | `/board [game]` | `/resign [game]`
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from .game_manager import get_game_manager

logger = logging.getLogger(__name__)

GAME_COMMAND_PREFIXES = (
    "/games", "!games",
    "/chess", "!chess",
    "/checkers", "!checkers",
    "/c4", "!c4", "/connect4", "!connect4",
    "/ttt", "!ttt", "/tictactoe", "!tictactoe",
    "/othello", "!othello", "/reversi", "!reversi",
    "/nim", "!nim",
    "/rps", "!rps",
    "/move", "!move",
    "/board", "!board",
    "/resign", "!resign",
)

_CMD_TO_GAMETYPE = {
    "chess": "chess",
    "checkers": "checkers",
    "c4": "connect4",
    "connect4": "connect4",
    "ttt": "ttt",
    "tictactoe": "ttt",
    "othello": "othello",
    "reversi": "othello",
    "nim": "nim",
}

_ICONS = {
    "chess": "♟️",
    "checkers": "⚫",
    "connect4": "🔴",
    "ttt": "❌",
    "othello": "⚪",
    "nim": "🪨",
}


def is_livechat_game_command(text: str) -> bool:
    tl = (text or "").strip().lower()
    if not tl or tl[0] not in ("/", "!"):
        return False
    first = tl.split()[0]
    return first in GAME_COMMAND_PREFIXES


def route_livechat_game_command(
    text: str,
    username: str,
    user_id: str,
) -> Optional[str]:
    """Route any `/chess`, `/c4`, `/ttt`, `/othello`, `/nim`, `/rps`, `/games` command."""
    raw = (text or "").strip()
    if not is_livechat_game_command(raw):
        return None

    mention = f"@{username.lstrip('@')}"
    parts = raw.split()
    head = parts[0][1:].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    arg_low = arg.lower()
    gm = get_game_manager()

    if head == "games":
        return (
            f"{mention} 🎮 0102 BLOOD WASM ARCADE (2P or `ai` vs 0102): "
            "/chess [e2e4|ai] • /checkers [b3c4|ai] • /c4 [1-7|ai] • "
            "/ttt [1-9|ai] • /othello [d3|ai] • /nim [1-3|ai] • /rps [rock|paper|scissors] ✊✋🖐️"
        )

    if head == "rps":
        if not arg_low:
            return f"{mention} ✂️ Usage: /rps rock | /rps paper | /rps scissors (vs 0102 Blood Markov AI!) ✊✋🖐️"
        res = gm.play_rps(username, user_id, arg_low)
        return res["message"] + " ✊✋🖐️"

    if head == "move":
        if not arg:
            return f"{mention} Usage: !move e2e4 (or /chess e2e4, /c4 4, /ttt 5) ✊✋🖐️"
        res = gm.make_move(username, user_id, arg)
        return f"{mention} {res['message']} ✊✋🖐️"

    if head == "resign":
        gtype = _CMD_TO_GAMETYPE.get(arg_low)
        res = gm.resign(username, user_id, game_type=gtype)
        return f"{mention} {res['message']} ✊✋🖐️"

    if head == "board":
        gtype = _CMD_TO_GAMETYPE.get(arg_low)
        res = gm.get_board(username, game_type=gtype)
        return f"{mention} {res['message']} ✊✋🖐️"

    gtype = _CMD_TO_GAMETYPE.get(head)
    if gtype is None:
        return None
    icon = _ICONS.get(gtype, "🎮")

    if not arg:
        res = gm.join_game(gtype, username, user_id)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low in {"ai", "0102", "bot", "cpu", "solo"}:
        res = gm.join_game(gtype, username, user_id, vs_ai=True, force_new=True)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low in {"new", "reset", "restart"}:
        res = gm.join_game(gtype, username, user_id, force_new=True)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low == "resign":
        res = gm.resign(username, user_id, game_type=gtype)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low == "board":
        res = gm.get_board(username, game_type=gtype)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg.startswith("@"):
        res = gm.join_game(gtype, username, user_id)
        if res["status"] == "waiting":
            target = arg.lstrip("@")
            cmd = "/c4" if gtype == "connect4" else f"/{gtype}"
            return f"{mention} {icon} CHALLENGED @{target} to {gtype.upper()}! @{target} type {cmd} to accept! ✊✋🖐️"
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    # Inline piece-to-piece move (e.g. `/chess e2e4`, `/chess Nf3`, `/c4 4`, `/ttt 5`, `/othello d3`, `/nim 2`)!
    # If no game active yet for single-player quick-start on `/ttt 5` / `/nim 2`? No — require active game or auto-hint!
    res = gm.make_move(username, user_id, arg, game_type=gtype)
    return f"{mention} {icon} {res['message']} ✊✋🖐️"
