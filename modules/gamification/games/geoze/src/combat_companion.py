# -*- coding: utf-8 -*-
"""Bit-Identical Python Companion for `blood/games_kernel/geoze_combat.blood` (<220 LOC).

Handles RuneQuest (`BRP d100`) NPC melee combat (`attack`), tardigrade biotic turgor magic
(`squirt`, `snare`, `flash`, `molt`), bio-armor mitigation (`0..4 AP`), extremophile relic loot,
and deterministic micro-biosphere random world events (`1..6`).
"""

from __future__ import annotations

from typing import Any, Dict

GEOZE_CMD_ATTACK, GEOZE_CMD_SQUIRT, GEOZE_CMD_SNARE, GEOZE_CMD_FLASH, GEOZE_CMD_MOLT = 17, 18, 19, 20, 21
GEOZE_FLAG_TRACKED, GEOZE_FLAG_SNARED = 16, 128

(
    GEOZE_EV_DIED,
    GEOZE_EV_NPC_SLAIN_MELEE,
    GEOZE_EV_ATTACK_EXCHANGE,
    GEOZE_EV_ATTACK_CLEAN,
    GEOZE_EV_FOE_COUNTER_ONLY,
    GEOZE_EV_DRY_NO_TURGOR,
    GEOZE_EV_NPC_SLAIN_SQUIRT,
    GEOZE_EV_SQUIRT_EXCHANGE,
    GEOZE_EV_SQUIRT_CLEAN,
    GEOZE_EV_COMBAT_CLASH,
    GEOZE_EV_HUNGRY_NO_MUCUS,
    GEOZE_EV_SNARE_HIT,
    GEOZE_EV_SNARE_SLIP,
    GEOZE_EV_FLASH_PULSE,
    GEOZE_EV_NPC_SLAIN_FLASH,
    GEOZE_EV_ARMOR_FORGED,
    GEOZE_EV_MOLT_HEALED,
    GEOZE_EV_MOLT_NEED_SPORES,
) = (13, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48)


def geoze_d100(seed: int, turn_no: int, room: int, cmd: int) -> int:
    u32 = 0xFFFFFFFF
    x0 = ((seed & u32) ^ ((turn_no * 0x9E3779B9) & u32) ^ ((room * 0x85EBCA6B) & u32) ^ ((cmd * 0xC2B2AE35) & u32)) & u32
    x1 = (((x0 ^ (x0 >> 16)) & u32) * 0x7FEB352D) & u32
    x2 = (((x1 ^ (x1 >> 15)) & u32) * 0x846CA68B) & u32
    return (((x2 ^ (x2 >> 16)) & u32) % 100) + 1


def geoze_rq_tier(roll: int, skill: int) -> int:
    if roll <= max(1, skill // 10):
        return 1
    if roll <= max(2, skill // 5):
        return 2
    if roll <= skill:
        return 3
    return 5 if roll >= 97 else 4


def geoze_npc_max_hp(room: int) -> int:
    return {0: 5, 1: 9, 2: 4, 3: 8, 4: 6, 5: 10}.get(room, 7)


def geoze_npc_armor(room: int) -> int:
    return 2 if room in (1, 5, 7) else (1 if room in (3, 4, 6) else 0)


def geoze_npc_atk_pct(room: int) -> int:
    return {5: 78, 1: 72, 3: 68, 6: 64, 7: 62, 4: 58, 0: 45}.get(room, 40)


def geoze_npc_raw_dmg(room: int, is_crit: bool) -> int:
    base = 3 if room == 5 else (2 if room in (1, 3, 6) else 1)
    return base + (1 if is_crit else 0)


def geoze_room_relic_bit(room: int) -> int:
    return 1 if room in (0, 1) else (2 if room in (2, 4) else (4 if room in (3, 6) else 8))


def geoze_roll_world_event(seed: int, turn_no: int, room: int, cmd: int) -> int:
    if cmd not in (8, 11, 17, 18, 19, 20):
        return 0
    r = geoze_d100((seed ^ 0x517CC1B7) & 0xFFFFFFFF, turn_no & 0xFFFFFFFF, room, 77)
    for cap_r, wid in ((4, 1), (8, 2), (12, 3), (16, 4), (20, 5), (24, 6)):
        if r <= cap_r:
            return wid
    return 0


def apply_combat_or_biotic_cmd(
    *,
    cmd: int,
    roll: int,
    seed: int,
    turn_no: int,
    room: int,
    hp: int,
    max_hp: int,
    hyd: int,
    nut: int,
    level: int,
    food_bag: int,
    flags: int,
    xp: int,
    armor: int,
    relics: int,
    npc_dmg: int,
    sk_track: int,
    sk_crypto: int,
) -> Dict[str, Any]:
    tier, ev, dmg_flag = 0, 1, 0
    if cmd in (GEOZE_CMD_ATTACK, GEOZE_CMD_SQUIRT):
        if cmd == GEOZE_CMD_SQUIRT and hyd == 0:
            ev = GEOZE_EV_DRY_NO_TURGOR
        else:
            if cmd == GEOZE_CMD_SQUIRT:
                hyd -= 1
            eff_skill = min(
                97,
                sk_crypto + (level * 3) + (15 if (flags & GEOZE_FLAG_SNARED) else 0) + (8 if (flags & GEOZE_FLAG_TRACKED) else 0),
            )
            tier = geoze_rq_tier(roll, eff_skill)
            npc_hp_max = geoze_npc_max_hp(room)
            npc_ap = 0 if cmd == GEOZE_CMD_SQUIRT else geoze_npc_armor(room)
            dealt = 0
            if tier <= 3:
                raw_hit = (3 if cmd == GEOZE_CMD_SQUIRT else 2) + (2 if tier == 1 else (1 if tier == 2 else 0)) + (1 if level >= 4 else 0)
                dealt = (raw_hit - npc_ap) if raw_hit > npc_ap else 1
                sk_crypto, dmg_flag = min(99, sk_crypto + 4), 1
            else:
                sk_crypto = min(99, sk_crypto + 2)
            if (npc_dmg + dealt) >= npc_hp_max:
                npc_dmg = 0
                flags &= 0xFF ^ GEOZE_FLAG_SNARED
                relics |= geoze_room_relic_bit(room)
                food_bag = min(15, food_bag + 2)
                xp = min(8000, xp + (95 if room == 5 else (75 if room in (1, 3) else 50)))
                dmg_flag = 3
                ev = GEOZE_EV_NPC_SLAIN_SQUIRT if cmd == GEOZE_CMD_SQUIRT else GEOZE_EV_NPC_SLAIN_MELEE
            else:
                npc_dmg = min(15, npc_dmg + dealt)
                foe_roll = geoze_d100((seed ^ 0xA5A55A5A) & 0xFFFFFFFF, turn_no & 0xFFFFFFFF, room, 99)
                base_atk = geoze_npc_atk_pct(room)
                foe_atk = (base_atk - 20) if ((flags & GEOZE_FLAG_SNARED) and base_atk > 20) else base_atk
                if foe_roll <= foe_atk:
                    is_crit = foe_roll <= 8
                    raw_in = geoze_npc_raw_dmg(room, is_crit)
                    adj_in = (raw_in - 1) if ((flags & GEOZE_FLAG_SNARED) and raw_in > 1) else raw_in
                    taken = (adj_in - armor) if adj_in > armor else (1 if (is_crit and armor < 4) else 0)
                    if taken > 0:
                        dmg_flag |= 2
                    hp = max(0, hp - taken)
                    if hp == 0:
                        ev = GEOZE_EV_DIED
                    elif dealt > 0:
                        ev = GEOZE_EV_SQUIRT_EXCHANGE if cmd == GEOZE_CMD_SQUIRT else GEOZE_EV_ATTACK_EXCHANGE
                    else:
                        ev = GEOZE_EV_FOE_COUNTER_ONLY
                else:
                    ev = (GEOZE_EV_SQUIRT_CLEAN if cmd == GEOZE_CMD_SQUIRT else GEOZE_EV_ATTACK_CLEAN) if dealt > 0 else GEOZE_EV_COMBAT_CLASH
    elif cmd == GEOZE_CMD_SNARE:
        if nut == 0:
            ev = GEOZE_EV_HUNGRY_NO_MUCUS
        else:
            nut -= 1
            tier = geoze_rq_tier(roll, min(96, sk_crypto + 14))
            if tier <= 4:
                flags |= GEOZE_FLAG_SNARED
                xp, sk_crypto, ev = min(8000, xp + 22), min(99, sk_crypto + 3), GEOZE_EV_SNARE_HIT
            else:
                sk_crypto, ev = min(99, sk_crypto + 2), GEOZE_EV_SNARE_SLIP
    elif cmd == GEOZE_CMD_FLASH:
        if hyd == 0:
            ev = GEOZE_EV_DRY_NO_TURGOR
        else:
            hyd -= 1
            flags |= GEOZE_FLAG_TRACKED
            tier = geoze_rq_tier(roll, min(96, sk_crypto + 10))
            dealt = 2 if tier <= 3 else 1
            xp, sk_track, sk_crypto = min(8000, xp + 25), min(99, sk_track + 4), min(99, sk_crypto + 3)
            if (npc_dmg + dealt) >= geoze_npc_max_hp(room):
                npc_dmg = 0
                relics |= geoze_room_relic_bit(room)
                food_bag = min(15, food_bag + 2)
                xp, dmg_flag, ev = min(8000, xp + 45), 3, GEOZE_EV_NPC_SLAIN_FLASH
            else:
                npc_dmg, dmg_flag, ev = min(15, npc_dmg + dealt), 1, GEOZE_EV_FLASH_PULSE
    elif cmd == GEOZE_CMD_MOLT:
        rcnt = (relics & 1) + ((relics >> 1) & 1) + ((relics >> 2) & 1) + ((relics >> 3) & 1)
        target_ap = (
            4 if (rcnt >= 4 and level >= 3)
            else 3 if ((relics & 4) or rcnt >= 3)
            else 2 if ((relics & 2) or rcnt >= 2 or food_bag >= 4)
            else 1 if ((relics & 1) or food_bag >= 1)
            else armor
        )
        if target_ap > armor and food_bag >= 1:
            food_bag, armor, hp = food_bag - 1, target_ap, min(max_hp, hp + 2)
            xp, sk_crypto, ev = min(8000, xp + 35), min(99, sk_crypto + 3), GEOZE_EV_ARMOR_FORGED
        elif food_bag >= 2 and hp < max_hp:
            food_bag, hp, xp, ev = food_bag - 2, min(max_hp, hp + 2), min(8000, xp + 15), GEOZE_EV_MOLT_HEALED
        else:
            ev = GEOZE_EV_MOLT_NEED_SPORES

    return {
        "hp": hp, "hyd": hyd, "nut": nut, "food_bag": food_bag, "flags": flags,
        "xp": xp, "armor": armor, "relics": relics, "npc_dmg": npc_dmg,
        "sk_track": sk_track, "sk_crypto": sk_crypto,
        "tier": tier, "ev": ev, "dmg_flag": dmg_flag,
    }


def apply_world_event_effects(
    *,
    world_ev: int,
    hyd: int,
    nut: int,
    food_bag: int,
    flags: int,
    xp: int,
    armor: int,
    relics: int,
    sk_forage: int,
    sk_stealth: int,
    sk_track: int,
    sk_crypto: int,
) -> Dict[str, int]:
    if world_ev == 1:
        hyd = min(10, hyd + 2)
    elif world_ev == 2:
        if armor >= 3:
            xp, flags = min(8000, xp + 25), flags | GEOZE_FLAG_TRACKED
        elif hyd > 1:
            hyd -= 1
    elif world_ev == 3:
        food_bag, nut = min(15, food_bag + 1), min(10, nut + 1)
    elif world_ev == 4:
        relics |= 8
    elif world_ev == 5:
        xp = min(8000, xp + 20)
    elif world_ev == 6:
        sk_forage, sk_stealth = min(99, sk_forage + 2), min(99, sk_stealth + 2)
        sk_track, sk_crypto = min(99, sk_track + 2), min(99, sk_crypto + 2)
    return {
        "hyd": hyd, "nut": nut, "food_bag": food_bag, "flags": flags, "xp": xp,
        "relics": relics, "sk_forage": sk_forage, "sk_stealth": sk_stealth,
        "sk_track": sk_track, "sk_crypto": sk_crypto,
    }
