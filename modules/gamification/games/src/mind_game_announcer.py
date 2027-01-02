# -*- coding: utf-8 -*-
"""Mind Chess & Mind Checkers Duke Nukem 3D x Quake III Arena Voice Announcer.

Tracks mental-board moves, piece captures/removals, king crownings, check,
checkmate, illegal mind-board moves, and move removals (`undo` / `remove` /
`takeback`) out loud over the PC speakers via `QuakeSoundAnnouncer`.

WSP Compliance: WSP 3, WSP 11, WSP 62 (<500 LOC), WSP 71, WSP 84.
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional, Sequence, Tuple

from modules.gamification.whack_a_magat.src import quake_sound_announcer as _qsa
from modules.gamification.whack_a_magat.src.quake_sound_announcer import (
    QuakeCalloutSpec,
    QuakeSoundAnnouncer,
    sanitize_handle_for_speech,
)

logger = logging.getLogger(__name__)

MIND_GAMES = ("chess", "checkers")
_ALL_GAME_TITLES = {
    "chess": "Mind Chess",
    "checkers": "Mind Checkers",
    "connect4": "Connect Four",
    "ttt": "Tic Tac Toe",
    "othello": "Othello",
    "nim": "Twenty One Stones Nim",
    "rps": "Rock Paper Scissors",
}
_CAPTURE_BANNERS = (
    "FIRST BLOOD!",
    "DOUBLE WHACK!",
    "CRUSHING BLOW!",
    "DEVASTATOR!",
    "GODLIKE! MONSTER WHACK!",
)
_CAPTURE_FINISHERS = (
    "Haha! Is this the best you can do?!",
    "Thanks for the free piece, baby!",
    "Rest in pieces! Is that all you've got?!",
    "Hail to the king, baby!",
    "Damn, I'm good!",
)
_AI_CHALLENGE_TAUNTS = (
    "Is this the best you can do?! Prepare to get schooled, baby!",
    "You wanna dance with Zero One Zero Two?! Come get some!",
    "Stepping into my arena?! Let God sort 'em out!",
)


def is_mind_game_voice_enabled() -> bool:
    return os.getenv("YT_MIND_GAMES_VOICE_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}


def _resolve_announcer(announcer: Optional[QuakeSoundAnnouncer]) -> Optional[QuakeSoundAnnouncer]:
    if announcer is not None:
        return announcer
    if not is_mind_game_voice_enabled():
        return None
    return _qsa.get_quake_sound_announcer()


def _game_spoken_title(game_type: str) -> str:
    return _ALL_GAME_TITLES.get(game_type, "Mind Arcade")


def announce_game_challenge(
    game_type: str,
    challenger: str,
    target: str,
    *,
    announcer: Optional[QuakeSoundAnnouncer] = None,
) -> Dict[str, Any]:
    """Announce an `@target` player-vs-player challenge over PC speakers with Duke Nukem attitude."""
    eng = _resolve_announcer(announcer)
    if eng is None:
        return {"queued": False, "reason": "mind_voice_disabled"}
    c_sp = sanitize_handle_for_speech(challenger, fallback="Challenger")
    t_sp = sanitize_handle_for_speech(target, fallback="Target")
    title = _game_spoken_title(game_type)
    script = f"SHOTGUN BLAST! Challenge issued! {c_sp} calls out {t_sp} in {title}! You gonna take that, or what?!"
    spec = QuakeCalloutSpec(script, "game_challenge", 2, c_sp, t_sp, "What are you waiting for, Christmas?!")
    return eng.announce_callout(spec)


def announce_ai_game_start(
    game_type: str,
    challenger: str,
    *,
    announcer: Optional[QuakeSoundAnnouncer] = None,
) -> Dict[str, Any]:
    """Announce ANY `vs 0102` AI game start and troll the challenger like Duke Nukem."""
    eng = _resolve_announcer(announcer)
    if eng is None:
        return {"queued": False, "reason": "mind_voice_disabled"}
    c_sp = sanitize_handle_for_speech(challenger, fallback="Challenger")
    ai_sp = sanitize_handle_for_speech("0102", fallback="Zero One Zero Two")
    title = _game_spoken_title(game_type)
    taunt = _AI_CHALLENGE_TAUNTS[sum(ord(ch) for ch in f"{game_type}:{c_sp}") % len(_AI_CHALLENGE_TAUNTS)]
    mind_clause = " Hold the board in your mind!" if game_type in MIND_GAMES else ""
    script = f"SHOTGUN BLAST! {title} engaged! {c_sp} dares challenge {ai_sp} at {title}!{mind_clause}"
    spec = QuakeCalloutSpec(script, "ai_game_start", 2, ai_sp, c_sp, taunt)
    return eng.announce_callout(spec)


def _speak_square(sq: Optional[str]) -> str:
    if not sq or len(sq) != 2:
        return str(sq or "")
    return f"{sq[0].upper()} {sq[1]}"


def _format_step_speech(step: Dict[str, Any]) -> str:
    actor = sanitize_handle_for_speech(step.get("actor_name"), fallback="Player")
    piece = str(step.get("piece_name") or "Piece")
    from_sq = _speak_square(step.get("from_sq"))
    to_sq = _speak_square(step.get("to_sq"))
    castle = step.get("castle_side")
    cap_piece = step.get("captured_piece")
    cap_sq = _speak_square(step.get("captured_sq"))
    promo = step.get("promoted_to")
    crowned = bool(step.get("crowned_king"))

    if castle:
        clause = f"{actor} castles {castle}!"
    elif cap_piece and cap_sq:
        is_ai_cap = "zero one zero two" in actor.lower()
        mock = f" Thanks for the free {cap_piece}, baby!" if is_ai_cap else ""
        clause = f"{actor} moves {piece} {from_sq} to {to_sq}! {cap_piece} on {cap_sq} REMOVED!{mock}"
    elif from_sq and to_sq:
        clause = f"{actor} moves {piece} {from_sq} to {to_sq}."
    else:
        clause = f"{actor} plays {step.get('move_label', 'move')}."

    if crowned:
        clause += f" Crowned King on {to_sq}!"
    elif promo:
        clause += f" Promoted to {promo} on {to_sq}!"

    if step.get("check") and not step.get("checkmate"):
        defender = sanitize_handle_for_speech(step.get("defender_name"), fallback="Opponent")
        clause += f" CHECK on {defender} King!"
    return clause


def announce_mind_game_start(
    game_type: str,
    white_player: str,
    black_player: str,
    *,
    announcer: Optional[QuakeSoundAnnouncer] = None,
) -> Dict[str, Any]:
    if game_type not in MIND_GAMES:
        return {"queued": False, "reason": "not_mind_game"}
    eng = _resolve_announcer(announcer)
    if eng is None:
        return {"queued": False, "reason": "mind_voice_disabled"}

    w_sp = sanitize_handle_for_speech(white_player, fallback="White")
    b_sp = sanitize_handle_for_speech(black_player, fallback="Black")
    title = _game_spoken_title(game_type)
    finisher = "Come get some!" if game_type == "chess" else "Let God sort 'em out!"
    script = f"SHOTGUN BLAST! {title} engaged! {w_sp} versus {b_sp}! Hold the board in your mind!"
    spec = QuakeCalloutSpec(
        script=script,
        event_kind="mind_start",
        priority=2,
        mod_spoken=w_sp,
        target_spoken=b_sp,
        duke_line=finisher,
    )
    return eng.announce_callout(spec)


def announce_mind_turn(
    game_type: str,
    steps: Sequence[Dict[str, Any]],
    *,
    capture_count: int = 0,
    announcer: Optional[QuakeSoundAnnouncer] = None,
) -> Dict[str, Any]:
    if game_type not in MIND_GAMES or not steps:
        return {"queued": False, "reason": "not_mind_game"}
    eng = _resolve_announcer(announcer)
    if eng is None:
        return {"queued": False, "reason": "mind_voice_disabled"}

    clauses = [_format_step_speech(s) for s in steps]
    narration = " ".join(clauses)
    last = steps[-1]
    any_capture = any(bool(s.get("captured_piece")) for s in steps)
    any_check = any(bool(s.get("check")) for s in steps)
    any_crown = any(bool(s.get("crowned_king") or s.get("promoted_to")) for s in steps)
    actor_sp = sanitize_handle_for_speech(steps[0].get("actor_name"), fallback="Player")
    target_sp = sanitize_handle_for_speech(last.get("defender_name"), fallback="Opponent")

    if last.get("checkmate"):
        winner_sp = sanitize_handle_for_speech(last.get("winner_name"), fallback=actor_sp)
        loser_sp = sanitize_handle_for_speech(last.get("loser_name"), fallback=target_sp)
        script = f"APOCALYPSE! CHECKMATE! {narration} {winner_sp} terminates {loser_sp} King! See you in hell!"
        spec = QuakeCalloutSpec(script, "apocalypse", 3, winner_sp, loser_sp, "")
        return eng.announce_callout(spec)

    if last.get("status") == "win":
        winner_sp = sanitize_handle_for_speech(last.get("winner_name"), fallback=actor_sp)
        loser_sp = sanitize_handle_for_speech(last.get("loser_name"), fallback=target_sp)
        title = _game_spoken_title(game_type)
        script = f"DEVASTATOR! {narration} {winner_sp} dominates {loser_sp} in {title}!"
        spec = QuakeCalloutSpec(script, "mind_win", 3, winner_sp, loser_sp, "Hail to the king, baby!")
        return eng.announce_callout(spec)

    if last.get("status") == "draw":
        script = f"TACTICAL NUKE! {narration} Stalemate on the mind board!"
        spec = QuakeCalloutSpec(script, "mind_draw", 2, actor_sp, target_sp, "Piece of cake.")
        return eng.announce_callout(spec)

    if any_check and any_capture:
        script = f"CRUSHING BLOW! {narration}"
        finisher = "Hail to the king, baby!"
    elif any_check:
        script = f"TACTICAL NUKE! {narration}"
        finisher = "Who wants some?!"
    elif any_capture:
        b_idx = min(max(0, capture_count - 1), len(_CAPTURE_BANNERS) - 1)
        banner = _CAPTURE_BANNERS[b_idx]
        finisher = _CAPTURE_FINISHERS[max(0, capture_count - 1) % len(_CAPTURE_FINISHERS)]
        script = f"{banner} {narration}"
    elif any_crown:
        script = f"SHOTGUN BLAST! {narration}"
        finisher = "Hail to the king, baby!"
    else:
        script = f"SHOTGUN BLAST! {narration}"
        finisher = "__NONE__"

    spec = QuakeCalloutSpec(script, "mind_move", 2, actor_sp, target_sp, finisher)
    return eng.announce_callout(spec)


def announce_mind_move_removed(
    game_type: str,
    actor_name: str,
    removed_moves: Sequence[str],
    turn_player: str,
    *,
    announcer: Optional[QuakeSoundAnnouncer] = None,
) -> Dict[str, Any]:
    if game_type not in MIND_GAMES:
        return {"queued": False, "reason": "not_mind_game"}
    eng = _resolve_announcer(announcer)
    if eng is None:
        return {"queued": False, "reason": "mind_voice_disabled"}

    actor_sp = sanitize_handle_for_speech(actor_name, fallback="Player")
    turn_sp = sanitize_handle_for_speech(turn_player, fallback="Player")
    title = _game_spoken_title(game_type)
    count = len(removed_moves)
    label = "two plies" if count >= 2 else "last move"
    script = f"TACTICAL NUKE! {title} move removed by {actor_sp}! Rewound {label}. {turn_sp} to move!"
    spec = QuakeCalloutSpec(script, "mind_undo", 2, actor_sp, turn_sp, "Groovy.")
    return eng.announce_callout(spec)


def announce_mind_illegal_move(
    game_type: str,
    actor_name: str,
    *,
    announcer: Optional[QuakeSoundAnnouncer] = None,
) -> Dict[str, Any]:
    if game_type not in MIND_GAMES:
        return {"queued": False, "reason": "not_mind_game"}
    eng = _resolve_announcer(announcer)
    if eng is None:
        return {"queued": False, "reason": "mind_voice_disabled"}

    actor_sp = sanitize_handle_for_speech(actor_name, fallback="Player")
    title = _game_spoken_title(game_type)
    script = f"HUMILIATION! Illegal {title} move by {actor_sp}! Check your mental board!"
    spec = QuakeCalloutSpec(script, "mind_illegal", 1, actor_sp, actor_sp, "__NONE__")
    return eng.announce_callout(spec)


def build_turn_step_payload(
    *,
    result: Dict[str, Any],
    move_label: str,
    actor: str,
    defender: str,
    winner: str,
    loser: str,
) -> Tuple[str, Dict[str, Any]]:
    """Build `(chat_step, voice_step)` from an engine `make_move` result dict."""
    cap_piece = result.get("captured_piece")
    cap_sq = result.get("captured_sq")
    rem_tag = f" [{cap_piece} {cap_sq} REMOVED!]" if (cap_piece and cap_sq) else ""
    crown_tag = " [CROWNED KING!]" if result.get("crowned_king") else ""
    chk_tag = " CHECK!" if (result.get("check") and not result.get("checkmate")) else ""
    chat_step = f"{move_label}{rem_tag}{crown_tag}{chk_tag}"
    voice_step: Dict[str, Any] = {
        "actor_name": actor,
        "defender_name": defender,
        "move_label": move_label,
        "piece_name": result.get("piece_name"),
        "from_sq": result.get("from_sq"),
        "to_sq": result.get("to_sq"),
        "captured_piece": cap_piece,
        "captured_sq": cap_sq,
        "castle_side": result.get("castle_side"),
        "promoted_to": result.get("promoted_to"),
        "crowned_king": bool(result.get("crowned_king")),
        "check": bool(result.get("check")),
        "checkmate": bool(result.get("checkmate")),
        "winner_name": winner,
        "loser_name": loser,
        "status": "moved",
    }
    return chat_step, voice_step
