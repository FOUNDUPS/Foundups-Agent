"""Deterministic, private Move2Japan chat prologue for Geoze.

This module is deliberately independent of YouTube. The live-chat adapter
supplies a proven channel key, an opaque author id and the native message id.
Persistence is injected through GeozeStore so WSP 78 storage can be used
without making the game engine know about credentials, display names or raw
chat text.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from hashlib import sha256
from typing import Dict, Optional, Protocol, Set, Tuple


CHANNEL = "move2japan"
COMMAND = "!geoze"
MAX_REPLY = 280


class GeozeStore(Protocol):
    def load(self, key: Tuple[str, str]) -> Optional["GeozeState"]: ...
    def save(self, key: Tuple[str, str], state: "GeozeState") -> None: ...
    def seen(self, key: Tuple[str, str], event_id: str) -> bool: ...
    def mark(self, key: Tuple[str, str], event_id: str) -> None: ...


@dataclass
class GeozeState:
    """Only game state is retained. author_id is an opaque channel id."""

    seed: int
    room: str = "moss"
    x: int = 0
    y: int = 0
    hp: int = 3
    hydration: int = 8
    nutrition: int = 8
    hidden: bool = False
    p_found: bool = False
    dead: bool = False
    version: int = 0
    last_action_ms: int = 0
    events: Set[str] = field(default_factory=set, repr=False)

    def copy(self) -> "GeozeState":
        return GeozeState(
            seed=self.seed,
            room=self.room,
            x=self.x,
            y=self.y,
            hp=self.hp,
            hydration=self.hydration,
            nutrition=self.nutrition,
            hidden=self.hidden,
            p_found=self.p_found,
            dead=self.dead,
            version=self.version,
            last_action_ms=self.last_action_ms,
            events=set(self.events),
        )


class MemoryGeozeStore:
    """Small offline store used by tests and local dry runs."""

    def __init__(self) -> None:
        self.states: Dict[Tuple[str, str], GeozeState] = {}
        self.events: Set[Tuple[str, str, str]] = set()

    def load(self, key: Tuple[str, str]) -> Optional[GeozeState]:
        state = self.states.get(key)
        return state.copy() if state else None

    def save(self, key: Tuple[str, str], state: GeozeState) -> None:
        self.states[key] = state.copy()

    def seen(self, key: Tuple[str, str], event_id: str) -> bool:
        return (*key, event_id) in self.events

    def mark(self, key: Tuple[str, str], event_id: str) -> None:
        self.events.add((*key, event_id))


def _new(seed: int) -> GeozeState:
    return GeozeState(seed=seed & 0xFFFFFFFF)


def _seed_for(key: Tuple[str, str]) -> int:
    digest = sha256((key[0] + "\0" + key[1]).encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big")


def _summary(state: GeozeState) -> str:
    return (
        f"Geoze · {state.room} · HP {state.hp}/3 · "
        f"water {state.hydration}/10 · food {state.nutrition}/10"
    )


def _reply(state: GeozeState, text: str) -> str:
    result = f"{text} {_summary(state)}"
    return result[:MAX_REPLY]


def route_geoze_mud_command(
    text: str,
    *,
    channel_key: Optional[str],
    author_id: str,
    event_id: str,
    store: GeozeStore,
    now_ms: int = 0,
) -> Optional[str]:
    """Apply one exact !geoze event, returning one bounded reply.

    None means the command belongs to another channel, is a lookalike token,
    or is a replay. A live adapter should suppress sends for None.
    """

    if channel_key != CHANNEL or not isinstance(author_id, str) or not author_id:
        return None
    parts = (text or "").strip().split()
    if not parts or parts[0].lower() != COMMAND:
        return None
    key = (CHANNEL, author_id)
    if not event_id or store.seen(key, event_id):
        return None

    state = store.load(key) or _new(_seed_for(key))
    action = "look" if len(parts) == 1 else " ".join(parts[1:]).lower()
    response = ""
    if action in {"look", "status"}:
        response = "Moss Patch. Algae sway in a water film. Try !geoze graze."
    elif action == "join":
        response = "Welcome to the wet film. Your life is ready."
    elif action == "graze in moss":
        state.nutrition = min(10, state.nutrition + 1)
        response = "You sip the algae. A leaf edge rises to the east."
    elif action == "east":
        state.room, state.x, state.hidden = "cover", 1, False
        response = "Something stirs above the leaf. Hide beneath it."
    elif action == "hide":
        if state.room != "cover":
            response = "There is no cover here. The moss trembles. Try east."
        else:
            state.hidden = True
            response = "The hunter passes. A seam opens to the north."
    elif action == "north":
        if state.room != "cover":
            response = "A current blocks that route. Follow the leaf edge east."
        else:
            state.room, state.y = "seam", 1
            response = "A glint catches on the wet seam. Search here."
    elif action == "search":
        if state.room == "seam" and state.hidden:
            state.p_found = True
            response = "P found. Your private game unlock is recorded."
        else:
            response = "Nothing yet. Follow the wet seam before searching."
    elif action == "restart":
        state = _new(state.seed + state.version + 1)
        response = "A new water bear wakes in a nearby moss patch."
    elif action in {"graze", "east into cover", "hide to avoid a hunter",
                    "north to a seam", "search to find p"}:
        aliases = {
            "graze": "graze in moss",
            "east into cover": "east",
            "hide to avoid a hunter": "hide",
            "north to a seam": "north",
            "search to find p": "search",
        }
        store.mark(key, event_id)
        store.save(key, state)
        return route_geoze_mud_command(
            f"{COMMAND} {aliases[action]}",
            channel_key=channel_key,
            author_id=author_id,
            event_id=event_id + ":alias",
            store=store,
            now_ms=now_ms,
        )
    else:
        response = "Usage: !geoze [join|look|graze|east|hide|north|search|status|restart]"

    state.version += 1
    state.last_action_ms = now_ms
    store.mark(key, event_id)
    store.save(key, state)
    return _reply(state, response)


def private_entitlement(
    *, channel_key: Optional[str], author_id: str, store: GeozeStore
) -> bool:
    """Return the private browser entitlement for this verified player only."""

    if channel_key != CHANNEL or not author_id:
        return False
    state = store.load((CHANNEL, author_id))
    return bool(state and state.p_found and not state.dead)