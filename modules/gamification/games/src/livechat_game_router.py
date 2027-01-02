# -*- coding: utf-8 -*-
"""LiveChat Slash & Bang Game Command Router for 0102 Blood Arcade & Mind Chess/Checkers (`WSP 11`, `WSP 62`).

Supports BOTH 2-player piece-to-piece matchmaking AND instant `vs 0102` Blood WASM AI,
with Duke Nukem x Quake III Arena PC speaker voice announcements on Mind Chess & Mind Checkers:
  - `/games` (or `!games`): list all 7 Blood-powered LiveChat games
  - `/chess` (or `/mindchess`) | `/chess ai` | `/chess e2e4` | `/chess Nf3` | `/chess mind` | `/chess remove` | `/chess resign`
  - `/checkers` (or `/mindcheckers`) | `/checkers ai` | `/checkers b3c4` | `/checkers mind` | `/checkers remove`
  - `/c4` (or `/connect4`) | `/c4 ai` | `/c4 4`
  - `/ttt` | `/ttt ai` | `/ttt 5`
  - `/othello` (or `/reversi`) | `/othello ai` | `/othello d3`
  - `/nim` | `/nim ai` | `/nim 2`
  - `/rps rock|paper|scissors`
  - `/move <mv>` | `/board [game]` | `/mind [chess|checkers]` | `/undo [game]` | `/remove [game]` | `/resign [game]`
"""

from __future__ import annotations

import logging
from typing import Optional

from .game_manager import get_game_manager
from .geoze_mud import MemoryGeozeStore, route_geoze_mud_command
from .mind_game_announcer import announce_game_challenge
from .obs_detector import is_game_allowed_for_obs_state, is_obs_running

logger = logging.getLogger(__name__)
_geoze_store = MemoryGeozeStore()

GAME_COMMAND_PREFIXES = (
    "/games", "!games",
    "/chess", "!chess", "/mindchess", "!mindchess",
    "/checkers", "!checkers", "/mindcheckers", "!mindcheckers",
    "/c4", "!c4", "/connect4", "!connect4",
    "/ttt", "!ttt", "/tictactoe", "!tictactoe",
    "/othello", "!othello", "/reversi", "!reversi",
    "/nim", "!nim",
    "/rps", "!rps",
    "!geoze",
    "/move", "!move",
    "/board", "!board",
    "/mind", "!mind",
    "/undo", "!undo", "/takeback", "!takeback", "/remove", "!remove",
    "/resign", "!resign",
)

_CMD_TO_GAMETYPE = {
    "chess": "chess",
    "mindchess": "chess",
    "checkers": "checkers",
    "mindcheckers": "checkers",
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
    return tl.split()[0] in GAME_COMMAND_PREFIXES


def route_livechat_game_command(
    text: str,
    username: str,
    user_id: str,
    *,
    channel_key: Optional[str] = None,
    event_id: Optional[str] = None,
    now_ms: int = 0,
) -> Optional[str]:
    """Route any `/chess`, `/mindchess`, `/checkers`, `/mindcheckers`, `/undo`, or arcade command."""
    raw = (text or "").strip()
    if not is_livechat_game_command(raw):
        return None

    parts = raw.split()
    head = parts[0][1:].lower()
    if head == "geoze":
        if channel_key is None or event_id is None:
            return None
        return route_geoze_mud_command(
            raw, channel_key=channel_key, author_id=user_id,
            event_id=event_id, store=_geoze_store, now_ms=now_ms
        )

    mention = f"@{username.lstrip('@')}"
    arg = parts[1].strip() if len(parts) > 1 else ""
    arg_low = arg.lower()
    gm = get_game_manager()

    if head == "games":
        if not is_obs_running():
            return (
                f"{mention} 🎮 0102 MIND & DUKE VOICE ARCADE (📺 OBS OFFLINE -> Text & Mind Games Active): "
                "/chess [e2e4|ai|mind|remove] • /checkers [b3c4|ai|mind|remove] • "
                "/ttt [1-9|ai] • /nim [1-3|ai] • /rps [rock|paper|scissors] ✊✋🖐️"
            )
        return (
            f"{mention} 🎮 0102 MIND & BLOOD ARCADE (2P or `ai` vs 0102 + Duke/Quake Voice): "
            "/chess [e2e4|ai|mind|remove] • /checkers [b3c4|ai|mind|remove] • /c4 [1-7|ai] • "
            "/ttt [1-9|ai] • /othello [d3|ai] • /nim [1-3|ai] • /rps [rock|paper|scissors] ✊✋🖐️"
        )

    if head == "rps":
        if not arg_low:
            return f"{mention} ✂️ Usage: /rps rock | /rps paper | /rps scissors (vs 0102 Blood Markov AI!) ✊✋🖐️"
        res = gm.play_rps(username, user_id, arg_low)
        return res["message"] + " ✊✋🖐️"

    if head == "move":
        if not arg:
            return f"{mention} Usage: !move e2e4 (or /chess e2e4, /checkers b3c4, /c4 4) ✊✋🖐️"
        res = gm.make_move(username, user_id, arg)
        return f"{mention} {res['message']} ✊✋🖐️"

    if head in {"undo", "takeback", "remove"}:
        gtype = _CMD_TO_GAMETYPE.get(arg_low)
        res = gm.undo_move(username, user_id, game_type=gtype)
        return f"{mention} {res['message']} ✊✋🖐️"

    if head == "mind":
        gtype = _CMD_TO_GAMETYPE.get(arg_low)
        res = gm.get_mind_board(username, game_type=gtype, user_id=user_id)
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
    obs_ok, obs_msg = is_game_allowed_for_obs_state(gtype)
    if not obs_ok:
        return f"{mention} {obs_msg} ✊✋🖐️"

    if not arg:
        res = gm.join_game(gtype, username, user_id)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low in {"ai", "0102", "bot", "cpu", "solo"}:
        res = gm.join_game(gtype, username, user_id, vs_ai=True, force_new=True)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low in {"new", "reset", "restart"}:
        res = gm.join_game(gtype, username, user_id, force_new=True)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low in {"undo", "takeback", "remove", "back"}:
        res = gm.undo_move(username, user_id, game_type=gtype)
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    if arg_low in {"mind", "pieces", "coords"}:
        res = gm.get_mind_board(username, game_type=gtype, user_id=user_id)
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
            announce_game_challenge(gtype, username, target, announcer=gm._voice_announcer)
            return (
                f"{mention} {icon} CHALLENGED @{target} to {gtype.upper()}! "
                f"@{target} type {cmd} to accept — or are you scared?! ✊✋🖐️"
            )
        return f"{mention} {icon} {res['message']} ✊✋🖐️"

    res = gm.make_move(username, user_id, arg, game_type=gtype)
    return f"{mention} {icon} {res['message']} ✊✋🖐️"
