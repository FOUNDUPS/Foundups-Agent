# -*- coding: utf-8 -*-
"""Emoji-Rich (<200-char) Classic RuneQuest (`d100`) Tardigrade Micro-World Formatter (`!GEOZE`).

Enforces:
  - Always styled `GEOZE` (J.A.E. Goeze 1773 + GEO micro-world; zero token/URL/secret output).
  - Vivid `0.5mm` sensory emoji prose across rooms, 8 living NPCs, 5 bio-armor tiers,
    4 biotic magic arts (`squirt`, `snare`, `flash`, `molt`), and 6 random micro-world events.
  - At most one sanitized mention (`sanitize_geoze_mention`), total reply `<= 200` characters.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from modules.gamification.games.geoze.src.npc_agents import talk_to_geoze_npc
from modules.gamification.games.geoze.src.npc_autoresearch import (
    GeozeNpcAutoResearcher,
    discover_free_npc_candidates,
)
from modules.gamification.games.geoze.src.sfx_router import get_geoze_sfx_router
from modules.gamification.games.geoze.src.world_lore import (
    ARMOR_TIERS,
    MICRO_NPCS,
    ROOM_EXITS_LABEL,
    ROOM_LORE,
    ROOM_NAMES,
    WORLD_EVENTS,
    format_relic_badges,
)
from .geoze_mud_kernel import (
    DIR_NAMES,
    GEOZE_EV_ALREADY_AWAKE,
    GEOZE_EV_AMBUSH_HIT,
    GEOZE_EV_ARMOR_FORGED,
    GEOZE_EV_ATTACK_CLEAN,
    GEOZE_EV_ATTACK_EXCHANGE,
    GEOZE_EV_COMBAT_CLASH,
    GEOZE_EV_DEAD_LOCKED,
    GEOZE_EV_DIED,
    GEOZE_EV_DRY_NO_DEW,
    GEOZE_EV_DRY_NO_TURGOR,
    GEOZE_EV_FLASH_PULSE,
    GEOZE_EV_FOE_COUNTER_ONLY,
    GEOZE_EV_GRAZED,
    GEOZE_EV_HIDE_OK,
    GEOZE_EV_HIDE_SLIP,
    GEOZE_EV_HUNGRY_NO_MUCUS,
    GEOZE_EV_HUNT_CRIT,
    GEOZE_EV_HUNT_FUMBLE,
    GEOZE_EV_HUNT_MISS,
    GEOZE_EV_HUNT_OK,
    GEOZE_EV_LOOK,
    GEOZE_EV_MOLT_HEALED,
    GEOZE_EV_MOLT_NEED_SPORES,
    GEOZE_EV_MOVED_PREDATOR,
    GEOZE_EV_MOVED_SAFE,
    GEOZE_EV_NO_EXIT,
    GEOZE_EV_NPC_SLAIN_FLASH,
    GEOZE_EV_NPC_SLAIN_MELEE,
    GEOZE_EV_NPC_SLAIN_SQUIRT,
    GEOZE_EV_REST_DENIED,
    GEOZE_EV_RESTARTED,
    GEOZE_EV_RESTED,
    GEOZE_EV_SEARCH_NEED_LEVEL,
    GEOZE_EV_SEARCH_P_ALREADY,
    GEOZE_EV_SEARCH_P_FOUND,
    GEOZE_EV_SEARCH_SKILL_GAIN,
    GEOZE_EV_SEARCH_WRONG_ROOM,
    GEOZE_EV_SIPPED,
    GEOZE_EV_SNARE_HIT,
    GEOZE_EV_SNARE_SLIP,
    GEOZE_EV_SQUIRT_CLEAN,
    GEOZE_EV_SQUIRT_EXCHANGE,
    GEOZE_EV_TRACK_FAINT,
    GEOZE_EV_TRACK_OK,
    GEOZE_EV_TUN_ENTERED,
    GEOZE_EV_TUN_HOLD,
    GEOZE_EV_TUN_REHYDRATED,
    GEOZE_EV_WAKE_READY,
    LEVEL_TITLES,
    TIER_LABELS,
    sanitize_geoze_mention,
)

MAX_REPLY_CHARS = 200


def _clamp_200(prefix: str, body: str) -> str:
    text = f"{prefix}{body}".strip()
    if len(text) <= MAX_REPLY_CHARS:
        return text
    budget = max(20, MAX_REPLY_CHARS - len(prefix) - 3)
    return f"{prefix}{body[:budget].rstrip()}..."


def _crowd_tag(others_in_room: int) -> str:
    return f" (+{others_in_room} GEOZE)" if others_in_room > 0 else ""


def _vitals_tag(st: Dict[str, Any]) -> str:
    ap_icon = ARMOR_TIERS.get(int(st.get("armor", 0)), ARMOR_TIERS[0])["icon"]
    ap = int(st.get("armor", 0))
    return f"[L{st['level']} ❤️{st['hp']}/{st['max_hp']} 💧{st['hydration']} 🌿{st['nutrition']} {ap_icon}{ap}AP]"


def _committed_delta_tag(prev_st: Optional[Dict[str, Any]], st: Dict[str, Any], meta: Dict[str, Any]) -> str:
    """Render exact numerical deltas & low-vital threshold crossings from committed before/after state."""
    if prev_st is None or not meta.get("turn_consumed") or int(st.get("hp", 0)) <= 0:
        return ""
    if int(meta.get("event", 0)) == GEOZE_EV_RESTARTED:
        return ""
    parts: List[str] = []
    d_hp = int(st["hp"]) - int(prev_st["hp"])
    d_hyd = int(st["hydration"]) - int(prev_st["hydration"])
    d_nut = int(st["nutrition"]) - int(prev_st["nutrition"])
    d_sp = int(st["food_bag"]) - int(prev_st["food_bag"])
    if d_hp > 0:
        parts.append(f"❤️‍🩹+{d_hp}HP")
    elif d_hp < 0:
        parts.append(f"🔴{d_hp}HP")
    if d_hyd > 0:
        parts.append(f"💧+{d_hyd}")
    if d_nut > 0:
        parts.append(f"🌿+{d_nut}")
    if d_sp > 0:
        parts.append(f"🍄+{d_sp}")
    if int(prev_st["nutrition"]) > 2 >= int(st["nutrition"]):
        parts.append("🟠HUNGRY")
    if int(prev_st["hydration"]) > 2 >= int(st["hydration"]):
        parts.append("💧LOW")
    return (" " + " ".join(parts)) if parts else ""


def format_geoze_usage(display_name: str) -> str:
    prefix = sanitize_geoze_mention(display_name)
    body = (
        "🐻‍❄️🔬GEOZE MUD: !geoze [look|n/s/e/w/u/d|talk|attack|squirt|snare|flash|molt|"
        "hunt|graze|sip|hide|track|search|tun|wake|rest|stats|skills|inv|npc|magic|restart]"
    )
    return _clamp_200(prefix, body)


def format_geoze_npc_talk_reply(
    display_name: str, st: Dict[str, Any], player_msg: str, *, others_in_room: int = 0,
) -> str:
    prefix = sanitize_geoze_mention(display_name)
    line = talk_to_geoze_npc(st["room"], player_msg, player_state=st)
    return _clamp_200(prefix, f"{line}{_crowd_tag(others_in_room)}")


def _format_sfx_view(rname: str, sfx_router: Optional[Any]) -> str:
    active_router = sfx_router if sfx_router is not None else get_geoze_sfx_router()
    info = active_router.get_status_summary()
    vol_pct = int(round(float(info["volume"]) * 100))
    if info["enabled"] and info["selected_sink"] != "none":
        sink_lbl = "📺OBS" if info["selected_sink"] == "obs" else "🔈PC-SPEAKER"
        return f"🔊🔬GEOZE Soundboard: ON | Sink: {sink_lbl} (Vol {vol_pct}% • 70 Foley cues) | Room: {rname}"
    return f"🔇🔬GEOZE Soundboard: OFF (70 Foley cues • opt-in `GEOZE_SFX_ENABLED=true` • OBS/Speaker single-sink Vol {vol_pct}%)"


def _vital_gain_label(prev_st: Optional[Dict[str, Any]], st: Dict[str, Any], key: str, icon: str, fallback: str) -> str:
    if prev_st is None:
        return fallback
    diff = int(st[key]) - int(prev_st[key])
    return f"{icon}+{diff}" if diff > 0 else f"{icon}MAX"


def format_geoze_view(
    view_kind: str, display_name: str, st: Dict[str, Any], others_in_room: int = 0, *, sfx_router: Optional[Any] = None,
) -> str:
    prefix = sanitize_geoze_mention(display_name)
    room = st["room"]
    rname = ROOM_NAMES.get(room, "🌿💧Moss Dome")
    title = LEVEL_TITLES.get(st["level"], "🫧Hatchling")
    p_tag = "🔑P:UNLOCKED" if st["p_unlocked"] else "🔒P:LOCKED"
    npc = MICRO_NPCS.get(room, MICRO_NPCS[0])
    armor_info = ARMOR_TIERS.get(int(st.get("armor", 0)), ARMOR_TIERS[0])

    if view_kind == "actions":
        return format_geoze_usage(display_name)
    if view_kind == "skills":
        return _clamp_200(prefix, f"🐻‍❄️📜GEOZE L{st['level']} {title} d100 | 🌿Forage {st['sk_forage']}% • 🥷Stealth {st['sk_stealth']}% • 🧭Track {st['sk_track']}% • 💦Stylet/Biotic {st['sk_crypto']}%!")
    if view_kind == "magic":
        return _clamp_200(prefix, "💦✨GEOZE Biotic Arts: `!geoze squirt`(1💧 armor-pierce jet) • `!geoze snare`(1🌿 mucus web) • `!geoze flash`(1💧 UV shock+radar) • `!geoze molt`(🍄 forge Bio-Armor+heal)!")
    if view_kind == "npc":
        hp_left = max(1, int(npc["max_hp"]) - int(st.get("npc_dmg", 0)))
        snare_s = " 🕸️SNARED" if st.get("snared") else ""
        return _clamp_200(prefix, f"{npc['icon']} {npc['name']} ({npc['species']} • {npc['tier']}) in {rname} | ❤️{hp_left}/{npc['max_hp']} 🛡️{npc['armor']}AP ⚔️{npc['atk_pct']}%{snare_s} | `!geoze talk` or `!geoze attack`!")
    if view_kind == "research":
        champ = GeozeNpcAutoResearcher().get_champion_for_room(room)
        free_cnt = len(discover_free_npc_candidates())
        return _clamp_200(prefix, f"🧪🤖GEOZE NPC AutoResearcher | {npc['icon']}{npc['name']} Champion: `{champ}` ({free_cnt} $0-free AI models registered) | Try `!geoze talk hello`!")
    if view_kind == "sfx":
        return _clamp_200(prefix, _format_sfx_view(rname, sfx_router))
    if view_kind == "inv":
        mode_s = "🛡️TUN" if st["mode"] == "tun" else ("🥷HIDDEN" if st["hidden"] else "🐻‍❄️AWAKE")
        return _clamp_200(prefix, f"🎒🔬GEOZE Pack in {rname}{_crowd_tag(others_in_room)} | {armor_info['short']} • 🍄Spores:{st['food_bag']} • Relics:{format_relic_badges(int(st.get('relics', 0)))} • {mode_s} • {p_tag}")
    return _clamp_200(
        prefix,
        f"🐻‍❄️🔬GEOZE L{st['level']} {title} ({st['xp']}XP {p_tag}) in {rname}{_crowd_tag(others_in_room)} | "
        f"❤️{st['hp']}/{st['max_hp']} 💧{st['hydration']}/10 🌿{st['nutrition']}/10 {armor_info['short']} | CON{st['con']} DEX{st['dex']} POW{st['pow']}",
    )


def format_geoze_turn_reply(
    display_name: str, st: Dict[str, Any], meta: Dict[str, Any], *, others_in_room: int = 0, prev_st: Optional[Dict[str, Any]] = None,
) -> str:
    prefix, ev, roll = sanitize_geoze_mention(display_name), meta["event"], meta["roll"]
    tier_lbl, lvl_up = TIER_LABELS.get(meta["tier"], ""), meta["leveled_up"]
    hint, wev_tag = DIR_NAMES.get(meta["hint_dir"], "east"), WORLD_EVENTS.get(int(meta.get("world_event", 0)), "")
    room = st["room"]
    rname, exits, npc = ROOM_NAMES.get(room, "🌿💧Moss Dome"), ROOM_EXITS_LABEL.get(room, "E,S,D"), MICRO_NPCS.get(room, MICRO_NPCS[0])
    npc_hp_left = max(1, int(npc["max_hp"]) - int(st.get("npc_dmg", 0)))
    armor_info = ARMOR_TIERS.get(int(st.get("armor", 0)), ARMOR_TIERS[0])
    crowd, delta_s = _crowd_tag(others_in_room), _committed_delta_tag(prev_st, st, meta)
    vtag = f"{delta_s} {_vitals_tag(st)}".strip()
    lvl_s = f" 🎉LV{lvl_up} {LEVEL_TITLES.get(lvl_up, '')}!" if lvl_up else ""

    if ev == GEOZE_EV_SEARCH_P_FOUND:
        return _clamp_200(prefix, f"🔑✨ P found! 🐻‍❄️GEOZE L{st['level']} (d100={roll} {tier_lbl}). Your private game unlock is recorded.")
    if ev == GEOZE_EV_SEARCH_P_ALREADY:
        return _clamp_200(prefix, f"🔑✨ P already found for your GEOZE L{st['level']}! Private unlock remains recorded. {vtag}")
    if ev == GEOZE_EV_LOOK:
        blurb = ROOM_LORE.get(room, "🌈Water-film shimmers.")
        if room == st["vault_room"] and st["level"] >= 2 and not st["p_unlocked"]:
            blurb = f"💎✨A piezo-glint hums on the wet seam beside {npc['icon']}{npc['name']}! Try `!geoze search`!"
        return _clamp_200(prefix, f"🐻‍❄️🔬GEOZE in {rname}{crowd} [{exits}]. {blurb} {_vitals_tag(st)}")
    if ev == GEOZE_EV_DEAD_LOCKED:
        return _clamp_200(prefix, "💀🫧Your GEOZE floats motionless at 0 HP. Type `!geoze restart` to hatch in 🌿💧Moss Dome!")
    if ev == GEOZE_EV_RESTARTED:
        p_note = " (🔑P retained)" if st["p_unlocked"] else ""
        return _clamp_200(prefix, f"🐻‍❄️🌱GEOZE reborn in 🌿💧Moss Dome{p_note}! 30s grace. Try `!geoze talk`, `!geoze hunt`, or `!geoze squirt`! {_vitals_tag(st)}")
    if ev == GEOZE_EV_DIED:
        return _clamp_200(prefix, f"💀💥GEOZE perished in {rname} vs {npc['icon']}{npc['name']} (0/{st['max_hp']} HP)! Type `!geoze restart`!")
    if ev == GEOZE_EV_TUN_ENTERED:
        return _clamp_200(prefix, f"🛡️🫧GEOZE vitrified into a cryptobiotic Tun! Hazards frozen.{lvl_s} Type `!geoze wake` -> `!geoze sip`!")
    if ev == GEOZE_EV_TUN_HOLD:
        nxt = "`!geoze sip`" if st["wake_requested"] else "`!geoze wake`"
        return _clamp_200(prefix, f"🛡️🫧Cryptobiotic Tun shield holds! Type {nxt} to rehydrate.")
    if ev == GEOZE_EV_WAKE_READY:
        return _clamp_200(prefix, f"🫧✨GEOZE stirs inside amber Tun glass! Type `!geoze sip` to drink dew & uncurl! {vtag}")
    if ev == GEOZE_EV_ALREADY_AWAKE:
        return _clamp_200(prefix, f"🐻‍❄️💧GEOZE is awake in {rname} [{exits}] with {npc['icon']}{npc['name']}. {_vitals_tag(st)}")
    if ev == GEOZE_EV_TUN_REHYDRATED:
        return _clamp_200(prefix, f"💧🌱Osmotic surge! Awake in {rname} [{exits}]!{lvl_s} {vtag}")
    if ev == GEOZE_EV_NO_EXIT:
        return _clamp_200(prefix, f"🚧🫧Meniscus wall blocks that way in {rname}. Exits [{exits}]. Try `!geoze look`. {_vitals_tag(st)}")
    if ev == GEOZE_EV_MOVED_PREDATOR:
        return _clamp_200(prefix, f"{rname}{crowd} [{exits}]! ⚠️{npc['icon']}{npc['name']}({npc['max_hp']}HP/{npc['armor']}AP) looms!{lvl_s} `!geoze hide`, `snare`, or `talk`! {vtag}")
    if ev == GEOZE_EV_AMBUSH_HIT:
        blk = " (🧬Dsup tanked it!)" if meta.get("dmg_flag", 0) == 0 else " (🔴-1HP ambush!)"
        return _clamp_200(prefix, f"💥🐾Ambush{blk} Scrambled into {rname}{crowd} [{exits}] ({npc['icon']}{npc['name']}).{lvl_s} {vtag}")
    if ev == GEOZE_EV_MOVED_SAFE:
        glint = " ✨Wet seam glints—`!geoze search`!" if (room == st["vault_room"] and st["level"] >= 2) else f" {npc['icon']}{npc['name']} watches."
        return _clamp_200(prefix, f"{rname}{crowd} [{exits}].{glint}{lvl_s} {vtag}")
    if ev == GEOZE_EV_SIPPED:
        d_hyd_lbl = _vital_gain_label(prev_st, st, "hydration", "💧", "+Hyd")
        return _clamp_200(prefix, f"💧🔮Slurped surface-tension dew ({d_hyd_lbl})!{lvl_s} [{exits}] {vtag}")
    if ev == GEOZE_EV_DRY_NO_DEW:
        return _clamp_200(prefix, f"🏜️☀️Lichen Badlands are bone-dry! Crawl W/S for dew or `!geoze tun`! {vtag}")
    if ev == GEOZE_EV_GRAZED:
        d_nut_lbl = _vital_gain_label(prev_st, st, "nutrition", "🌿", "+Nut")
        return _clamp_200(prefix, f"🌿🥣Pierced moss cells with stylets ({d_nut_lbl}, Forage {st['sk_forage']}%)!{lvl_s} {vtag}")
    if ev == GEOZE_EV_HUNT_CRIT:
        return _clamp_200(prefix, f"🏹💎d100={roll} {tier_lbl} Impaled diatom prey (+Relic {format_relic_badges(st['relics'])})!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_HUNT_OK:
        return _clamp_200(prefix, f"🏹🥣d100={roll} Speared micro-algae prey!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_HUNT_MISS:
        return _clamp_200(prefix, f"💨🦠d100={roll} Ciliate prey jetted away (Forage->{st['sk_forage']}%)!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_HUNT_FUMBLE:
        hit_s = " (Armor blocked!)" if meta.get("dmg_flag", 0) == 0 else " (-1❤️ nip!)"
        return _clamp_200(prefix, f"💥🪱d100={roll} FUMBLE! Rotifer snapped back{hit_s}{wev_tag} {vtag}")
    if ev == GEOZE_EV_HIDE_OK:
        return _clamp_200(prefix, f"🥷🌿d100={roll} Tucked 8 claws under moss film (Stealth {st['sk_stealth']}%)! {npc['icon']} misses you.{lvl_s} {vtag}")
    if ev == GEOZE_EV_HIDE_SLIP:
        return _clamp_200(prefix, f"💦👀d100={roll} Water-film rippled (Stealth->{st['sk_stealth']}%)! Try `!geoze hide` or `!geoze snare`! {vtag}")
    if ev == GEOZE_EV_TRACK_OK:
        d_msg = "💎RIGHT HERE (`!geoze search`)" if meta["hint_dir"] == 0 else f"🧭{hint.upper()} (`!geoze {hint}`)"
        return _clamp_200(prefix, f"🧭✨d100={roll} Ion-scent lock: piezo-seam pulls {d_msg}!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_TRACK_FAINT:
        return _clamp_200(prefix, f"🧭🌫️d100={roll} Faint mineral ions (Track->{st['sk_track']}%). Try `!geoze flash` or `!geoze track`!{wev_tag} {vtag}")
    if ev == GEOZE_EV_RESTED:
        return _clamp_200(prefix, f"🛌💧Cushioned in cool moss (+1❤️HP)! {vtag}")
    if ev == GEOZE_EV_REST_DENIED:
        return _clamp_200(prefix, f"⚠️🫧Need safe cover, 💧>=4, 🌿>=4 & injured HP to rest (or use `!geoze molt`)! {vtag}")
    if ev == GEOZE_EV_SEARCH_WRONG_ROOM:
        return _clamp_200(prefix, f"🔍🫧No seam in {rname}. Ions pull 🧭{hint} (`!geoze {hint}`). {vtag}")
    if ev == GEOZE_EV_SEARCH_NEED_LEVEL:
        return _clamp_200(prefix, f"🔒💎Piezo-seam hums! Reach LV2 ({st['xp']}/100XP) via `!geoze attack`, `squirt`, or `hunt` first!")
    if ev == GEOZE_EV_SEARCH_SKILL_GAIN:
        return _clamp_200(prefix, f"⛏️💎d100={roll} Quartz seam loosens (Track->{st['sk_track']}%)! `!geoze search` again! {vtag}")
    if ev in (GEOZE_EV_NPC_SLAIN_MELEE, GEOZE_EV_NPC_SLAIN_SQUIRT, GEOZE_EV_NPC_SLAIN_FLASH):
        how = "💦HYDRO-SQUIRT" if ev == GEOZE_EV_NPC_SLAIN_SQUIRT else ("🌈UV-FLASH" if ev == GEOZE_EV_NPC_SLAIN_FLASH else "⚔️8-CLAW")
        return _clamp_200(prefix, f"🏆💥{how} VICTORY! Defeated {npc['icon']}{npc['name']} (+2🍄, Relic {format_relic_badges(st['relics'])})!{wev_tag}{lvl_s} {vtag}")
    if ev in (GEOZE_EV_ATTACK_EXCHANGE, GEOZE_EV_SQUIRT_EXCHANGE):
        atk_i = "💦Squirt-lance" if ev == GEOZE_EV_SQUIRT_EXCHANGE else "⚔️Stylet-claw"
        cnt_s = "🛡️Armor tanked counter!" if (meta.get("dmg_flag", 0) & 2) == 0 else "💥Countered!"
        return _clamp_200(prefix, f"{atk_i} d100={roll} {tier_lbl} hit {npc['icon']}{npc['name']}(❤️{npc_hp_left}/{npc['max_hp']})! {cnt_s}{wev_tag}{lvl_s} {vtag}")
    if ev in (GEOZE_EV_ATTACK_CLEAN, GEOZE_EV_SQUIRT_CLEAN):
        atk_i = "💦Hydro-Squirt" if ev == GEOZE_EV_SQUIRT_CLEAN else "⚔️Stylet-slash"
        return _clamp_200(prefix, f"{atk_i} d100={roll} {tier_lbl} pierced {npc['icon']}{npc['name']}(❤️{npc_hp_left}/{npc['max_hp']}) & dodged!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_FOE_COUNTER_ONLY:
        cnt_s = "🛡️Bio-Armor deflected!" if (meta.get("dmg_flag", 0) & 2) == 0 else "💥Struck back!"
        return _clamp_200(prefix, f"💨⚔️Missed {npc['icon']}{npc['name']}(❤️{npc_hp_left})—{cnt_s}{wev_tag} {vtag}")
    if ev == GEOZE_EV_COMBAT_CLASH:
        return _clamp_200(prefix, f"⚡🐾Claws clashed with {npc['icon']}{npc['name']}(❤️{npc_hp_left}/{npc['max_hp']}) in swirling dew!{wev_tag} {vtag}")
    if ev == GEOZE_EV_DRY_NO_TURGOR:
        return _clamp_200(prefix, f"🏜️💧0 Hydration! Sip dew (`!geoze sip`) before casting `💦squirt` or `🌈flash`! {vtag}")
    if ev == GEOZE_EV_HUNGRY_NO_MUCUS:
        return _clamp_200(prefix, f"🌿🫧0 Nutrition! Graze algae (`!geoze graze`) before spinning `🕸️snare` mucus! {vtag}")
    if ev == GEOZE_EV_SNARE_HIT:
        return _clamp_200(prefix, f"🕸️🧪Mucus Peritrophic Net entangled {npc['icon']}{npc['name']} (+15% hit, -20% foe atk)!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_SNARE_SLIP:
        return _clamp_200(prefix, f"🕸️💨{npc['icon']}{npc['name']} tore free of your slime strand!{wev_tag} {vtag}")
    if ev == GEOZE_EV_FLASH_PULSE:
        d_msg = "💎HERE" if meta["hint_dir"] == 0 else f"🧭{hint.upper()}"
        return _clamp_200(prefix, f"🌈⚡Paramural UV-Blue Flash shocked {npc['icon']}{npc['name']}(❤️{npc_hp_left})! Seam radar: {d_msg}!{wev_tag}{lvl_s} {vtag}")
    if ev == GEOZE_EV_ARMOR_FORGED:
        return _clamp_200(prefix, f"🧬🛡️MOLT COMPLETE! Forged {armor_info['icon']} {armor_info['name']} ({armor_info['ap']}AP, +2❤️)!{lvl_s} {vtag}")
    if ev == GEOZE_EV_MOLT_HEALED:
        return _clamp_200(prefix, f"🍯❤️Metabolized 2🍄 spores into Trehalose mend (+2❤️HP)! {vtag}")
    if ev == GEOZE_EV_MOLT_NEED_SPORES:
        return _clamp_200(prefix, f"🍄🔬Need more 🍄Spores & Relics ({format_relic_badges(st['relics'])}) via `!geoze hunt` or `!geoze attack` to upgrade {armor_info['short']}!")

    return _clamp_200(prefix, f"🐻‍❄️🔬GEOZE in {rname} [{exits}]. {vtag}")
