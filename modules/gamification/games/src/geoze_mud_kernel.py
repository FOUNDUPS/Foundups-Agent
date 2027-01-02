# -*- coding: utf-8 -*-
"""Classic RuneQuest (`BRP d100`) Tardigrade MUD Kernel & Command Parser (`!GEOZE`, <430 LOC).

Bit-identical Python companion to `blood/games_kernel/{geoze,geoze_combat}.blood` (`games_kernel.wasm`).
Honors J.A.E. Goeze (1773) + GEO (0.5mm-in-1m Micro-World). Always styled `GEOZE`.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Dict, Tuple

from modules.gamification.games.geoze.src.combat_companion import (
    apply_combat_or_biotic_cmd,
    apply_world_event_effects,
    geoze_d100,
    geoze_npc_armor,
    geoze_npc_atk_pct,
    geoze_npc_max_hp,
    geoze_npc_raw_dmg,
    geoze_roll_world_event,
    geoze_room_relic_bit,
    geoze_rq_tier,
)
from modules.gamification.games.geoze.src.world_lore import (
    LEVEL_TITLES,
    ROOM_EXITS_LABEL,
    ROOM_LORE,
    ROOM_NAMES,
)

(
    GEOZE_CMD_LOOK, GEOZE_CMD_NORTH, GEOZE_CMD_SOUTH, GEOZE_CMD_EAST, GEOZE_CMD_WEST,
    GEOZE_CMD_UP, GEOZE_CMD_DOWN, GEOZE_CMD_GRAZE, GEOZE_CMD_HUNT, GEOZE_CMD_SIP,
    GEOZE_CMD_HIDE, GEOZE_CMD_TRACK, GEOZE_CMD_TUN, GEOZE_CMD_WAKE, GEOZE_CMD_REST,
    GEOZE_CMD_SEARCH, GEOZE_CMD_RESTART,
    GEOZE_CMD_ATTACK, GEOZE_CMD_SQUIRT, GEOZE_CMD_SNARE, GEOZE_CMD_FLASH, GEOZE_CMD_MOLT,
) = range(22)

GEOZE_FLAG_TUN, GEOZE_FLAG_WAKE, GEOZE_FLAG_HIDDEN, GEOZE_FLAG_P_EARNED = 1, 2, 4, 8
GEOZE_FLAG_TRACKED, GEOZE_FLAG_GRAZED, GEOZE_FLAG_TUN_XP, GEOZE_FLAG_SNARED = 16, 32, 64, 128

(
    _, GEOZE_EV_LOOK, GEOZE_EV_DEAD_LOCKED, GEOZE_EV_RESTARTED, GEOZE_EV_TUN_ENTERED,
    GEOZE_EV_TUN_HOLD, GEOZE_EV_WAKE_READY, GEOZE_EV_ALREADY_AWAKE, GEOZE_EV_TUN_REHYDRATED,
    GEOZE_EV_NO_EXIT, GEOZE_EV_MOVED_SAFE, GEOZE_EV_MOVED_PREDATOR, GEOZE_EV_AMBUSH_HIT,
    GEOZE_EV_DIED, GEOZE_EV_SIPPED, GEOZE_EV_DRY_NO_DEW, GEOZE_EV_GRAZED, GEOZE_EV_HUNT_CRIT,
    GEOZE_EV_HUNT_OK, GEOZE_EV_HUNT_MISS, GEOZE_EV_HUNT_FUMBLE, GEOZE_EV_HIDE_OK,
    GEOZE_EV_HIDE_SLIP, GEOZE_EV_TRACK_OK, GEOZE_EV_TRACK_FAINT, GEOZE_EV_RESTED,
    GEOZE_EV_REST_DENIED, GEOZE_EV_SEARCH_WRONG_ROOM, GEOZE_EV_SEARCH_NEED_LEVEL,
    GEOZE_EV_SEARCH_SKILL_GAIN, GEOZE_EV_SEARCH_P_FOUND, GEOZE_EV_SEARCH_P_ALREADY,
    GEOZE_EV_NPC_SLAIN_MELEE, GEOZE_EV_ATTACK_EXCHANGE, GEOZE_EV_ATTACK_CLEAN,
    GEOZE_EV_FOE_COUNTER_ONLY, GEOZE_EV_DRY_NO_TURGOR, GEOZE_EV_NPC_SLAIN_SQUIRT,
    GEOZE_EV_SQUIRT_EXCHANGE, GEOZE_EV_SQUIRT_CLEAN, GEOZE_EV_COMBAT_CLASH,
    GEOZE_EV_HUNGRY_NO_MUCUS, GEOZE_EV_SNARE_HIT, GEOZE_EV_SNARE_SLIP,
    GEOZE_EV_FLASH_PULSE, GEOZE_EV_NPC_SLAIN_FLASH, GEOZE_EV_ARMOR_FORGED,
    GEOZE_EV_MOLT_HEALED, GEOZE_EV_MOLT_NEED_SPORES,
) = range(49)

ROOM_BLURBS = ROOM_LORE
PREDATOR_NAMES = {1: "🕷️Oribatid Titan", 3: "🐙Hydra Viridissima", 6: "🦠Vampyrella Driller"}
DIR_NAMES = {0: "HERE", 1: "north", 2: "south", 3: "east", 4: "west", 5: "up", 6: "down"}
TIER_LABELS = {0: "", 1: "⚡CRIT!", 2: "✨SPECIAL!", 3: "🎯OK", 4: "💨MISS", 5: "💥FUMBLE!"}

_VERB_TO_ACTION: Dict[str, Tuple[str, Any]] = {}
for _aliases, _target in (
    (("", "look", "l"), ("kernel", GEOZE_CMD_LOOK)),
    (("north", "n", "go north"), ("kernel", GEOZE_CMD_NORTH)),
    (("south", "s", "go south"), ("kernel", GEOZE_CMD_SOUTH)),
    (("east", "e", "go east"), ("kernel", GEOZE_CMD_EAST)),
    (("west", "w", "go west"), ("kernel", GEOZE_CMD_WEST)),
    (("up", "u", "climb"), ("kernel", GEOZE_CMD_UP)),
    (("down", "d", "descend"), ("kernel", GEOZE_CMD_DOWN)),
    (("graze", "eat", "forage"), ("kernel", GEOZE_CMD_GRAZE)),
    (("hunt", "stalk", "prey"), ("kernel", GEOZE_CMD_HUNT)),
    (("sip", "drink", "water"), ("kernel", GEOZE_CMD_SIP)),
    (("hide", "sneak", "cover"), ("kernel", GEOZE_CMD_HIDE)),
    (("track", "sniff", "scent"), ("kernel", GEOZE_CMD_TRACK)),
    (("tun", "curl", "cryptobiosis"), ("kernel", GEOZE_CMD_TUN)),
    (("wake", "uncurl"), ("kernel", GEOZE_CMD_WAKE)),
    (("rest", "camp", "heal"), ("kernel", GEOZE_CMD_REST)),
    (("search", "dig", "scan"), ("kernel", GEOZE_CMD_SEARCH)),
    (("restart", "rebirth", "reset"), ("kernel", GEOZE_CMD_RESTART)),
    (("attack", "fight", "strike", "bite", "hit", "kill", "slash"), ("kernel", GEOZE_CMD_ATTACK)),
    (("squirt", "jet", "lance", "spit", "cast squirt"), ("kernel", GEOZE_CMD_SQUIRT)),
    (("snare", "net", "mucus", "web", "cast snare"), ("kernel", GEOZE_CMD_SNARE)),
    (("flash", "glow", "uv", "pulse", "cast flash"), ("kernel", GEOZE_CMD_FLASH)),
    (("molt", "craft", "forge", "armor", "equip", "cast molt"), ("kernel", GEOZE_CMD_MOLT)),
    (("actions", "commands", "help", "?"), ("view", "actions")),
    (("stats", "sheet", "status", "score"), ("view", "stats")),
    (("skills", "rq"), ("view", "skills")),
    (("inv", "inventory", "bag", "gear"), ("view", "inv")),
    (("npc", "creature", "foe", "bestiary"), ("view", "npc")),
    (("magic", "spells", "arts", "cast"), ("view", "magic")),
    (("research", "models", "ai", "autoresearch"), ("view", "research")),
    (("sound", "sfx", "audio", "soundboard"), ("view", "sfx")),
):
    for _k in _aliases:
        _VERB_TO_ACTION[_k] = _target

_TALK_HEADS = frozenset({"talk", "ask", "speak", "chat", "say", "greet"})
_ATTACK_HEADS = frozenset({"attack", "fight", "strike", "bite", "hit", "kill", "slash"})


def is_geoze_command(text: str) -> bool:
    parts = (text or "").strip().split()
    return bool(parts and parts[0].lower() == "!geoze")


def parse_geoze_command(text: str) -> Tuple[str, Any]:
    if not is_geoze_command(text):
        return ("none", None)
    tokens = (text or "").strip().split()
    rest = tokens[1:]
    suffix = " ".join(t.lower() for t in rest)
    if suffix in _VERB_TO_ACTION:
        return _VERB_TO_ACTION[suffix]
    if rest:
        head = rest[0].lower()
        if head in _TALK_HEADS:
            return ("talk", " ".join(rest[1:]).strip())
        if head in _ATTACK_HEADS:
            return ("kernel", GEOZE_CMD_ATTACK)
    return ("invalid", suffix)


_UNICODE_TAG_STRIP_RE = re.compile(r"\[U\+[0-9A-Fa-f]{1,8}\]", re.IGNORECASE)


def sanitize_geoze_mention(display_name: str) -> str:
    stripped = _UNICODE_TAG_STRIP_RE.sub("", display_name or "")
    raw = "".join(ch for ch in stripped if unicodedata.category(ch)[0] != "C" and ch not in "@[]").strip()
    if not raw:
        return ""
    reserved = {"mentioned", "everyone", "here", "all"}
    if re.fullmatch(r"[A-Za-z0-9_-]{2,20}", raw) and raw.lower() not in reserved:
        return f"@{raw} "
    cleaned = raw[:14].strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{2,14}", cleaned) and cleaned.lower() not in reserved:
        return f"@{cleaned} "
    return f"{cleaned}: " if cleaned else ""


def geoze_level_for_xp(xp: int) -> int:
    for thresh, lvl in ((1200, 7), (900, 6), (640, 5), (420, 4), (240, 3), (100, 2)):
        if xp >= thresh:
            return lvl
    return 1


def geoze_room_exit(room: int, direction: int) -> int:
    table = {
        0: {3: 1, 2: 3, 6: 6}, 1: {4: 0, 1: 2, 3: 5}, 2: {2: 1, 3: 7}, 3: {1: 0, 3: 4},
        4: {4: 3, 1: 5, 6: 6}, 5: {4: 1, 2: 4, 1: 7}, 6: {5: 0, 1: 4, 3: 7}, 7: {4: 2, 2: 5, 6: 6},
    }
    return table.get(room, {}).get(direction, 8)


def geoze_hint_dir(room: int, vault_room: int) -> int:
    if room == vault_room:
        return 0
    if vault_room == 5:
        return {0: 3, 1: 3, 2: 2, 3: 3, 4: 1, 6: 1}.get(room, 2)
    if vault_room == 6:
        return {0: 6, 1: 4, 2: 3, 3: 3, 4: 6, 5: 2}.get(room, 6)
    return {0: 3, 1: 1, 2: 3, 3: 3, 4: 1, 5: 1}.get(room, 3)


def geoze_pack_lo(
    room: int, hp: int, max_hp: int, hyd: int, nut: int, level: int,
    vault_room: int, food_bag: int, flags: int, con: int, siz: int, dex: int, pow_stat: int,
) -> int:
    return (
        (room & 0xF) | ((hp & 0xF) << 4) | ((max_hp & 0xF) << 8) | ((hyd & 0xF) << 12)
        | ((nut & 0xF) << 16) | ((level & 0xF) << 20) | ((vault_room & 0xF) << 24)
        | ((food_bag & 0xF) << 28) | ((flags & 0xFF) << 32) | ((con & 0x3F) << 40)
        | ((siz & 0x3F) << 46) | ((dex & 0x3F) << 52) | ((pow_stat & 0x3F) << 58)
    )


def geoze_pack_hi(
    xp: int, moves: int, armor: int, relics: int, npc_dmg: int,
    sk_forage: int, sk_stealth: int, sk_track: int, sk_crypto: int,
) -> int:
    return (
        (xp & 0x1FFF) | ((moves & 0xFF) << 13) | ((armor & 0x7) << 21)
        | ((relics & 0xF) << 24) | ((npc_dmg & 0xF) << 28)
        | ((sk_forage & 0xFF) << 32) | ((sk_stealth & 0xFF) << 40)
        | ((sk_track & 0xFF) << 48) | ((sk_crypto & 0xFF) << 56)
    )


def _pack_meta(
    ev: int, roll: int, tier: int, lvl_up: int, hint: int,
    world_ev: int, grace_ren: bool, consumed: bool, dmg_flag: int,
) -> int:
    return (
        (ev & 0xFF) | ((roll & 0xFF) << 8) | ((tier & 0x7) << 16)
        | ((lvl_up & 0x7) << 19) | ((hint & 0x7) << 22) | ((world_ev & 0x7) << 25)
        | ((1 << 28) if grace_ren else 0) | ((1 << 29) if consumed else 0)
        | ((dmg_flag & 0x3) << 30)
    )


def py_geoze_init(seed: int) -> Tuple[int, int]:
    s = seed & 0xFFFFFFFF
    vault_room, con, siz, dex, pow_stat = (
        5 + (s % 3), 11 + ((s >> 3) % 7), 8 + ((s >> 7) % 7), 11 + ((s >> 11) % 7), 11 + ((s >> 15) % 7)
    )
    lo = geoze_pack_lo(0, 3, 3, 8, 8, 1, vault_room, 1, 0, con, siz, dex, pow_stat)
    hi = geoze_pack_hi(0, 0, 0, 0, 0, 52 + (pow_stat // 2), 54 + (dex // 2), 45 + (pow_stat // 2), 58 + (con // 2))
    return lo, hi


def unpack_geoze_state(lo: int, hi: int) -> Dict[str, Any]:
    flags = (lo >> 32) & 0xFF
    return {
        "room": lo & 0xF, "hp": (lo >> 4) & 0xF, "max_hp": (lo >> 8) & 0xF,
        "hydration": (lo >> 12) & 0xF, "nutrition": (lo >> 16) & 0xF, "level": (lo >> 20) & 0xF,
        "vault_room": (lo >> 24) & 0xF, "food_bag": (lo >> 28) & 0xF, "flags": flags,
        "mode": "tun" if (flags & GEOZE_FLAG_TUN) else "awake",
        "wake_requested": bool(flags & GEOZE_FLAG_WAKE), "hidden": bool(flags & GEOZE_FLAG_HIDDEN),
        "p_unlocked": bool(flags & GEOZE_FLAG_P_EARNED), "tracked": bool(flags & GEOZE_FLAG_TRACKED),
        "snared": bool(flags & GEOZE_FLAG_SNARED),
        "con": (lo >> 40) & 0x3F, "siz": (lo >> 46) & 0x3F, "dex": (lo >> 52) & 0x3F, "pow": (lo >> 58) & 0x3F,
        "xp": hi & 0x1FFF, "moves": (hi >> 13) & 0xFF,
        "armor": (hi >> 21) & 0x7, "relics": (hi >> 24) & 0xF, "npc_dmg": (hi >> 28) & 0xF,
        "sk_forage": (hi >> 32) & 0xFF, "sk_stealth": (hi >> 40) & 0xFF,
        "sk_track": (hi >> 48) & 0xFF, "sk_crypto": (hi >> 56) & 0xFF,
    }


def unpack_geoze_meta(meta: int) -> Dict[str, Any]:
    return {
        "event": meta & 0xFF, "roll": (meta >> 8) & 0xFF, "tier": (meta >> 16) & 0x7,
        "leveled_up": (meta >> 19) & 0x7, "hint_dir": (meta >> 22) & 0x7,
        "world_event": (meta >> 25) & 0x7,
        "grace_renewed": bool((meta >> 28) & 1), "turn_consumed": bool((meta >> 29) & 1),
        "dmg_flag": (meta >> 30) & 0x3,
    }


def py_geoze_apply_step(lo: int, hi: int, seed: int, cmd: int, in_grace: int, turn_no: int) -> Tuple[int, int, int]:
    st = unpack_geoze_state(lo, hi)
    room, hp, max_hp, hyd, nut, level = st["room"], st["hp"], st["max_hp"], st["hydration"], st["nutrition"], st["level"]
    vault_room, food_bag, flags = st["vault_room"], st["food_bag"], st["flags"]
    con, siz, dex, pow_stat = st["con"], st["siz"], st["dex"], st["pow"]
    xp, moves, armor, relics, npc_dmg = st["xp"], st["moves"], st["armor"], st["relics"], st["npc_dmg"]
    sk_forage, sk_stealth, sk_track, sk_crypto = st["sk_forage"], st["sk_stealth"], st["sk_track"], st["sk_crypto"]
    hint0 = geoze_hint_dir(room, vault_room)

    if cmd == GEOZE_CMD_LOOK:
        return lo, hi, _pack_meta(GEOZE_EV_LOOK, 0, 0, 0, hint0, 0, True, False, 0)
    if cmd == GEOZE_CMD_RESTART:
        kept_p = flags & GEOZE_FLAG_P_EARNED
        b_lo, b_hi = py_geoze_init(seed)
        b_lo |= (kept_p & 0xFF) << 32
        return b_lo, b_hi, _pack_meta(GEOZE_EV_RESTARTED, 0, 0, 0, geoze_hint_dir(0, (b_lo >> 24) & 0xF), 0, True, True, 0)
    if hp == 0:
        return lo, hi, _pack_meta(GEOZE_EV_DEAD_LOCKED, 0, 0, 0, hint0, 0, False, False, 0)

    if cmd == GEOZE_CMD_TUN:
        flags = (flags | GEOZE_FLAG_TUN) & (0xFF ^ (GEOZE_FLAG_WAKE | GEOZE_FLAG_SNARED))
        if not (flags & GEOZE_FLAG_TUN_XP):
            flags |= GEOZE_FLAG_TUN_XP
            xp, sk_crypto = min(8000, xp + 20), min(99, sk_crypto + 3)
        n_lvl = geoze_level_for_xp(xp)
        lvl_up = n_lvl if n_lvl > level else 0
        if lvl_up:
            max_hp, hp, level = 2 + n_lvl, min(2 + n_lvl, hp + (n_lvl - level)), n_lvl
        return (
            geoze_pack_lo(room, hp, max_hp, hyd, nut, level, vault_room, food_bag, flags, con, siz, dex, pow_stat),
            geoze_pack_hi(xp, moves, armor, relics, npc_dmg, sk_forage, sk_stealth, sk_track, sk_crypto),
            _pack_meta(GEOZE_EV_TUN_ENTERED, 0, 0, lvl_up, hint0, 0, False, True, 0),
        )
    if cmd == GEOZE_CMD_WAKE:
        if flags & GEOZE_FLAG_TUN:
            flags |= GEOZE_FLAG_WAKE
            return (
                geoze_pack_lo(room, hp, max_hp, hyd, nut, level, vault_room, food_bag, flags, con, siz, dex, pow_stat),
                hi, _pack_meta(GEOZE_EV_WAKE_READY, 0, 0, 0, hint0, 0, False, True, 0),
            )
        return lo, hi, _pack_meta(GEOZE_EV_ALREADY_AWAKE, 0, 0, 0, hint0, 0, False, False, 0)
    if flags & GEOZE_FLAG_TUN:
        if cmd == GEOZE_CMD_SIP and (flags & GEOZE_FLAG_WAKE):
            flags &= 0xFF ^ (GEOZE_FLAG_TUN | GEOZE_FLAG_WAKE)
            hyd, xp, sk_crypto = min(10, hyd + 3), min(8000, xp + 20), min(99, sk_crypto + 3)
            n_lvl = geoze_level_for_xp(xp)
            lvl_up = n_lvl if n_lvl > level else 0
            if lvl_up:
                max_hp, hp, level = 2 + n_lvl, min(2 + n_lvl, hp + (n_lvl - level)), n_lvl
            return (
                geoze_pack_lo(room, hp, max_hp, hyd, nut, level, vault_room, food_bag, flags, con, siz, dex, pow_stat),
                geoze_pack_hi(xp, moves, armor, relics, npc_dmg, sk_forage, sk_stealth, sk_track, sk_crypto),
                _pack_meta(GEOZE_EV_TUN_REHYDRATED, 0, 0, lvl_up, hint0, 0, False, True, 0),
            )
        return lo, hi, _pack_meta(GEOZE_EV_TUN_HOLD, 0, 0, 0, hint0, 0, False, False, 0)

    roll, tier, ev, dmg_flag = geoze_d100(seed & 0xFFFFFFFF, turn_no & 0xFFFFFFFF, room, cmd), 0, GEOZE_EV_LOOK, 0
    if GEOZE_CMD_NORTH <= cmd <= GEOZE_CMD_DOWN:
        dest = geoze_room_exit(room, cmd)
        if dest >= 8:
            return lo, hi, _pack_meta(GEOZE_EV_NO_EXIT, 0, 0, 0, hint0, 0, False, False, 0)
        unhidden_pred = (room in PREDATOR_NAMES) and not (flags & GEOZE_FLAG_HIDDEN) and not (flags & GEOZE_FLAG_SNARED) and dest != 0
        room, npc_dmg = dest, 0
        flags &= 0xFF ^ (GEOZE_FLAG_HIDDEN | GEOZE_FLAG_TUN_XP | GEOZE_FLAG_SNARED)
        moves = (moves + 1) if moves < 250 else (248 + ((moves + 1) & 1))
        xp = min(8000, xp + 12)
        if in_grace == 0:
            if (moves % 2) == 0 and nut > 0:
                nut -= 1
            if (moves >= 5 or room == 5) and hyd > 0:
                hyd -= 1
        if unhidden_pred:
            if armor < 3 and hp > 0:
                hp -= 1
                dmg_flag = 2
            sk_crypto = min(99, sk_crypto + 3)
            ev = GEOZE_EV_DIED if hp == 0 else GEOZE_EV_AMBUSH_HIT
        else:
            if in_grace == 0 and (hyd == 0 or nut == 0) and hp > 0:
                hp -= 1
            ev = GEOZE_EV_DIED if hp == 0 else (GEOZE_EV_MOVED_PREDATOR if room in PREDATOR_NAMES else GEOZE_EV_MOVED_SAFE)
    elif cmd == GEOZE_CMD_SIP:
        if room == 5:
            ev = GEOZE_EV_DRY_NO_DEW
        else:
            if hyd < 10:
                xp = min(8000, xp + 15)
            hyd, ev = min(10, hyd + (3 if room in (0, 2, 7) else 2)), GEOZE_EV_SIPPED
    elif cmd == GEOZE_CMD_GRAZE:
        if room == 5 and food_bag > 0:
            food_bag, nut, xp = food_bag - 1, min(10, nut + 3), min(8000, xp + 15)
        else:
            if not (flags & GEOZE_FLAG_GRAZED) or nut < 10:
                xp, sk_forage = min(8000, xp + 25), min(99, sk_forage + 3)
            else:
                xp = min(8000, xp + 5)
            flags |= GEOZE_FLAG_GRAZED
            nut = min(10, nut + 2)
        ev = GEOZE_EV_GRAZED
    elif cmd == GEOZE_CMD_HUNT:
        tier = geoze_rq_tier(roll, sk_forage)
        if tier in (1, 2):
            nut, food_bag = min(10, nut + 4), min(15, food_bag + 1)
            relics |= geoze_room_relic_bit(room)
            xp, sk_forage, ev = min(8000, xp + 50), min(99, sk_forage + 6), GEOZE_EV_HUNT_CRIT
        elif tier == 3:
            nut, food_bag = min(10, nut + 3), min(15, food_bag + 1)
            xp, sk_forage, ev = min(8000, xp + 35), min(99, sk_forage + 4), GEOZE_EV_HUNT_OK
        elif tier == 5:
            if armor < 2 and hp > 0:
                hp, dmg_flag = hp - 1, 2
            xp, sk_crypto = min(8000, xp + 10), min(99, sk_crypto + 3)
            ev = GEOZE_EV_DIED if hp == 0 else GEOZE_EV_HUNT_FUMBLE
        else:
            if in_grace == 0 and hyd > 1:
                hyd -= 1
            xp, sk_forage, ev = min(8000, xp + 12), min(99, sk_forage + 5), GEOZE_EV_HUNT_MISS
    elif cmd == GEOZE_CMD_HIDE:
        tier = geoze_rq_tier(roll, min(96, sk_stealth + (25 if room in (0, 1, 3, 6) else 0)))
        if tier <= 3:
            if not (flags & GEOZE_FLAG_HIDDEN):
                xp, sk_stealth = min(8000, xp + 35), min(99, sk_stealth + 4)
            flags |= GEOZE_FLAG_HIDDEN
            ev = GEOZE_EV_HIDE_OK
        else:
            xp, sk_stealth, ev = min(8000, xp + 12), min(99, sk_stealth + 8), GEOZE_EV_HIDE_SLIP
    elif cmd == GEOZE_CMD_TRACK:
        tier = geoze_rq_tier(roll, min(96, sk_track + (20 if room == 4 else 0)))
        if tier <= 3:
            xp = min(8000, xp + (35 if not (flags & GEOZE_FLAG_TRACKED) else 10))
            flags |= GEOZE_FLAG_TRACKED
            sk_track, ev = min(99, sk_track + 5), GEOZE_EV_TRACK_OK
        else:
            xp, sk_track, ev = min(8000, xp + 12), min(99, sk_track + 10), GEOZE_EV_TRACK_FAINT
    elif cmd == GEOZE_CMD_REST:
        if ((room in PREDATOR_NAMES) and not (flags & GEOZE_FLAG_HIDDEN)) or hyd < 4 or nut < 4 or hp >= max_hp:
            return lo, hi, _pack_meta(GEOZE_EV_REST_DENIED, 0, 0, 0, hint0, 0, False, False, 0)
        hp, nut, ev = min(max_hp, hp + 1), max(1, nut - 1), GEOZE_EV_RESTED
    elif cmd == GEOZE_CMD_SEARCH:
        if (flags & GEOZE_FLAG_P_EARNED) and room == vault_room:
            return lo, hi, _pack_meta(GEOZE_EV_SEARCH_P_ALREADY, 0, 0, 0, 0, 0, False, True, 0)
        if room != vault_room:
            sk_track, ev = min(99, sk_track + 3), GEOZE_EV_SEARCH_WRONG_ROOM
        elif level < 2:
            ev = GEOZE_EV_SEARCH_NEED_LEVEL
        else:
            tier = geoze_rq_tier(roll, min(98, sk_track + (level * 6) + (15 if (flags & GEOZE_FLAG_TRACKED) else 0)))
            if tier <= 3:
                flags |= GEOZE_FLAG_P_EARNED
                xp, sk_track, ev = min(8000, xp + 60), min(99, sk_track + 6), GEOZE_EV_SEARCH_P_FOUND
            else:
                xp, sk_track, ev = min(8000, xp + 15), min(99, sk_track + 15), GEOZE_EV_SEARCH_SKILL_GAIN
    elif cmd >= GEOZE_CMD_ATTACK:
        res = apply_combat_or_biotic_cmd(
            cmd=cmd, roll=roll, seed=seed, turn_no=turn_no, room=room,
            hp=hp, max_hp=max_hp, hyd=hyd, nut=nut, level=level,
            food_bag=food_bag, flags=flags, xp=xp, armor=armor, relics=relics,
            npc_dmg=npc_dmg, sk_track=sk_track, sk_crypto=sk_crypto,
        )
        hp, hyd, nut, food_bag, flags = res["hp"], res["hyd"], res["nut"], res["food_bag"], res["flags"]
        xp, armor, relics, npc_dmg = res["xp"], res["armor"], res["relics"], res["npc_dmg"]
        sk_track, sk_crypto = res["sk_track"], res["sk_crypto"]
        tier, ev, dmg_flag = res["tier"], res["ev"], res["dmg_flag"]

    world_ev = geoze_roll_world_event(seed, turn_no, room, cmd) if hp > 0 else 0
    if world_ev:
        wres = apply_world_event_effects(
            world_ev=world_ev, hyd=hyd, nut=nut, food_bag=food_bag, flags=flags,
            xp=xp, armor=armor, relics=relics, sk_forage=sk_forage,
            sk_stealth=sk_stealth, sk_track=sk_track, sk_crypto=sk_crypto,
        )
        hyd, nut, food_bag, flags, xp = wres["hyd"], wres["nut"], wres["food_bag"], wres["flags"], wres["xp"]
        relics, sk_forage, sk_stealth = wres["relics"], wres["sk_forage"], wres["sk_stealth"]
        sk_track, sk_crypto = wres["sk_track"], wres["sk_crypto"]

    new_lvl = geoze_level_for_xp(xp)
    leveled_up = new_lvl if (new_lvl > level and hp > 0) else 0
    if leveled_up:
        max_hp, hp, level = 2 + new_lvl, min(2 + new_lvl, hp + (new_lvl - level)), new_lvl
    return (
        geoze_pack_lo(room, hp, max_hp, hyd, nut, level, vault_room, food_bag, flags, con, siz, dex, pow_stat),
        geoze_pack_hi(xp, moves, armor, relics, npc_dmg, sk_forage, sk_stealth, sk_track, sk_crypto),
        _pack_meta(ev, roll, tier, leveled_up, geoze_hint_dir(room, vault_room), world_ev, False, True, dmg_flag),
    )
