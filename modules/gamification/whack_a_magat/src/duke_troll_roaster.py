# -*- coding: utf-8 -*-
"""Duke Nukem 3D x Quake III Arena `/troll @name` Taunt & PC Speaker Voice Roaster.

Authorized callers:
  - `OWNER` (0s cooldown)
  - `MOD` (5s per-caller cooldown)
  - Channel Members (`is_member=True`, 15s per-caller cooldown)

Delivers a rotating Duke Nukem or Quake III Arena arcade insult aimed at `@target`
both in LiveChat (<= 195 chars) and out loud through the PC speakers via
`QuakeSoundAnnouncer.announce_callout(...)`, with full speech sanitization so
malicious display names, URLs, or slurs can never be injected into TTS.

WSP Compliance: WSP 3, WSP 11, WSP 62 (<500 LOC), WSP 71, WSP 84.
"""

from __future__ import annotations

import logging
import re
import threading
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

from . import quake_sound_announcer as _qsa
from .quake_sound_announcer import (
    QuakeCalloutSpec,
    QuakeSoundAnnouncer,
    _BLOCKED_SPEECH_SUBSTRINGS,
    sanitize_handle_for_speech,
)

logger = logging.getLogger(__name__)

MOD_TROLL_COOLDOWN_SEC = 5.0
MEMBER_TROLL_COOLDOWN_SEC = 15.0

# Tuple of (mode, banner, body_template, duke_finisher, chat_emoji)
_DUKE_QUAKE_TAUNTS: Tuple[Tuple[str, str, str, str, str], ...] = (
    (
        "duke",
        "HUMILIATION!",
        "{target}, your brain is running on dial-up in a fiber lobby!",
        "Your face, your ass, what's the difference?",
        "🕶️",
    ),
    (
        "quake",
        "SHOTGUN BLAST!",
        "{actor} tags {target} right out of the spawn room! Zero frags, zero clue!",
        "Come get some!",
        "💀",
    ),
    (
        "duke",
        "CRUSHING BLOW!",
        "{target} brought training wheels to a B F G 9000 arena!",
        "It's time to kick ass and chew bubble gum, and I'm all outta gum.",
        "🔥",
    ),
    (
        "quake",
        "TACTICAL NUKE!",
        "Arena radar locked on {target}: all chatter, zero skill!",
        "Hail to the king, baby!",
        "☢️",
    ),
    (
        "duke",
        "DEVASTATOR!",
        "{target} just stepped on their own rocket in front of {actor}!",
        "Rest in pieces.",
        "💥",
    ),
    (
        "quake",
        "HUMILIATION!",
        "Telefragged on arrival! {target} wandered into the wrong tier!",
        "Who wants some?!",
        "⚡",
    ),
    (
        "duke",
        "SHOTGUN BLAST!",
        "{target} talks like a final boss and plays like a tutorial crate!",
        "Piece of cake.",
        "🕶️",
    ),
    (
        "quake",
        "CRUSHING BLOW!",
        "Gauntlet humiliation on {target}! {actor} didn't even waste ammo!",
        "Damn, I'm good!",
        "🎯",
    ),
    (
        "duke",
        "TACTICAL NUKE!",
        "{target}'s hot take just missed the broad side of E1M1!",
        "Blow it out your ass!",
        "💣",
    ),
    (
        "quake",
        "DEVASTATOR!",
        " Camper alert! {target} is hiding behind weak bait in chat!",
        "Let God sort 'em out!",
        "🚨",
    ),
)

_TROLL_LOCK = threading.Lock()
_TROLL_CURSOR = 0
_LAST_CALLER_TS: Dict[str, float] = {}


def reset_troll_roaster_state() -> None:
    """Reset rotation cursor and caller cooldown timestamps (used by unit tests)."""
    global _TROLL_CURSOR
    with _TROLL_LOCK:
        _TROLL_CURSOR = 0
        _LAST_CALLER_TS.clear()


def sanitize_chat_target(raw_target: str, fallback: str = "Camper") -> str:
    """Return a clean, single-line `@`-stripped display handle safe for public LiveChat."""
    cleaned = re.sub(r"https?://\S+|www\.\S+", "", str(raw_target or ""), flags=re.IGNORECASE)
    cleaned = re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2066-\u2069`]+", " ", cleaned)
    cleaned = cleaned.lstrip("@").strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip()[:32].strip()
    compact_key = re.sub(r"[^a-z0-9]", "", cleaned.lower())
    if not cleaned or any(bad in compact_key for bad in _BLOCKED_SPEECH_SUBSTRINGS):
        return fallback
    return cleaned


def is_authorized_to_troll(role: str, is_member: bool) -> bool:
    """Allow Channel Owner, Moderators, and Channel Members (`is_member=True`)."""
    return (str(role or "").upper() in {"OWNER", "MOD"}) or bool(is_member)


def parse_troll_arguments(raw_command: str) -> Tuple[Optional[str], Optional[str]]:
    """Parse `/troll [@target]` or `/troll [duke|quake] [@target]`.

    Returns `(requested_style, target_display)` where `requested_style` is
    `'duke'`, `'quake'`, or `None` (auto-rotate).
    """
    stripped = (raw_command or "").strip()
    parts = stripped.split(None, 1)
    if len(parts) < 2 or not parts[1].strip():
        return None, None
    rest = parts[1].strip()
    sub = rest.split(None, 1)
    if len(sub) == 2 and sub[0].lower() in {"duke", "quake"} and sub[1].strip():
        return sub[0].lower(), sanitize_chat_target(sub[1])
    return None, sanitize_chat_target(rest)


def _contextual_tag_from_messages(messages: Optional[Sequence[str]]) -> str:
    if not messages:
        return ""
    joined = " ".join(str(m or "") for m in messages[-3:]).strip()
    if not joined:
        return ""
    letters = [ch for ch in joined if ch.isalpha()]
    if len(letters) >= 8 and (sum(1 for ch in letters if ch.isupper()) / len(letters)) >= 0.7:
        return " Caps-lock jammed too!"
    if joined.count("?") >= 3:
        return " Still lost on the map!"
    return ""


def execute_duke_quake_troll(
    *,
    raw_command: str,
    actor_name: str,
    actor_id: str,
    role: str,
    is_member: bool,
    recent_messages: Optional[List[str]] = None,
    announcer: Optional[QuakeSoundAnnouncer] = None,
    rotation_index: Optional[int] = None,
) -> Dict[str, Any]:
    """Authorize, cooldown-gate, vocalize on PC speakers, and return LiveChat roast."""
    actor_clean = actor_name.lstrip("@").strip() or "Member"
    mention = f"@{actor_clean}"
    norm_role = str(role or "USER").upper()

    if not is_authorized_to_troll(norm_role, is_member):
        return {
            "ok": False,
            "reason": "unauthorized",
            "chat_message": f"{mention} 🔒 /troll is for Channel Members & Moderators! Join to unleash Duke & Quake roasts! 💀✊✋🖐️",
            "sound": {"queued": False, "reason": "unauthorized"},
        }

    style, target_chat = parse_troll_arguments(raw_command)
    if not target_chat:
        return {
            "ok": False,
            "reason": "missing_target",
            "chat_message": f"{mention} 🎯 Usage: /troll @name (or /troll duke @name | /troll quake @name) 💀✊✋🖐️",
            "sound": {"queued": False, "reason": "missing_target"},
        }

    cooldown_req = 0.0 if norm_role == "OWNER" else (MOD_TROLL_COOLDOWN_SEC if norm_role == "MOD" else MEMBER_TROLL_COOLDOWN_SEC)
    now = time.monotonic()
    caller_key = str(actor_id or actor_clean)
    with _TROLL_LOCK:
        if cooldown_req > 0.0 and caller_key in _LAST_CALLER_TS:
            rem = cooldown_req - (now - _LAST_CALLER_TS[caller_key])
            if rem > 0.0:
                return {
                    "ok": False,
                    "reason": "cooldown",
                    "chat_message": f"{mention} ⏳ Reloading shotgun ({int(rem) + 1}s cooldown on /troll)! 💀",
                    "sound": {"queued": False, "reason": "cooldown"},
                }
        _LAST_CALLER_TS[caller_key] = now
        global _TROLL_CURSOR
        pool = [t for t in _DUKE_QUAKE_TAUNTS if (style is None or t[0] == style)] or list(_DUKE_QUAKE_TAUNTS)
        idx = int(rotation_index) if rotation_index is not None else _TROLL_CURSOR
        if rotation_index is None:
            _TROLL_CURSOR += 1

    chosen_mode, banner, body_tpl, finisher, icon = pool[idx % len(pool)]
    actor_spoken = sanitize_handle_for_speech(actor_clean, fallback="Moderator")
    target_spoken = sanitize_handle_for_speech(target_chat, fallback="Camper")
    ctx_tag = _contextual_tag_from_messages(recent_messages)

    spoken_body = body_tpl.format(actor=actor_spoken, target=target_spoken).strip()
    spoken_script = f"{banner} {spoken_body}{ctx_tag}"
    spec = QuakeCalloutSpec(
        script=spoken_script,
        event_kind="troll_taunt",
        priority=2,
        mod_spoken=actor_spoken,
        target_spoken=target_spoken,
        duke_line=finisher,
    )
    sound_engine = announcer or _qsa.get_quake_sound_announcer()
    sound_res = sound_engine.announce_callout(spec)

    chat_body = body_tpl.format(actor=f"@{actor_clean}", target=f"@{target_chat}").replace("B F G 9000", "BFG-9000").strip()
    tag_label = "DUKE" if chosen_mode == "duke" else "QUAKE"
    chat_out = f"{icon} [{tag_label}] {banner} {chat_body}{ctx_tag} \"{finisher}\" ✊✋🖐️"
    return {
        "ok": True,
        "mode": chosen_mode,
        "target": target_chat,
        "chat_message": chat_out[:198],
        "sound": sound_res,
        "spec": spec,
    }
