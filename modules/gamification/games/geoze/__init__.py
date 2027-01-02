# -*- coding: utf-8 -*-
"""GEOZE Classic RuneQuest (`d100`) Tardigrade Micro-World MUD Subpackage (`WSP 3`, `WSP 49`)."""

from .src.npc_agents import talk_to_geoze_npc
from .src.npc_autoresearch import (
    GeozeNpcAutoResearcher,
    run_npc_character_autoresearch,
    score_npc_character_reply,
)
from .src.world_lore import (
    ARMOR_TIERS,
    BIOTIC_ARTS,
    MICRO_NPCS,
    RELIC_ITEMS,
    ROOM_EXITS_LABEL,
    ROOM_LORE,
    ROOM_NAMES,
    WORLD_EVENTS,
)

__all__ = [
    "ARMOR_TIERS",
    "BIOTIC_ARTS",
    "GeozeNpcAutoResearcher",
    "MICRO_NPCS",
    "RELIC_ITEMS",
    "ROOM_EXITS_LABEL",
    "ROOM_LORE",
    "ROOM_NAMES",
    "WORLD_EVENTS",
    "run_npc_character_autoresearch",
    "score_npc_character_reply",
    "talk_to_geoze_npc",
]
