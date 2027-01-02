# `GEOZE` Subpackage — Public Interface (`WSP 11`)

## `modules.gamification.games.geoze.src.world_lore`
- `ROOM_NAMES: dict[int, str]` — 8 emoji-tagged micro-biomes (`0..7`).
- `ROOM_LORE: dict[int, str]` — vivid `0.5 mm` sensory room descriptions.
- `MICRO_NPCS: dict[int, dict]` — 8 interactive, attackable creatures (`id`, `icon`, `name`, `species`, `tier`, `max_hp`, `armor`, `atk_pct`, `persona`, `lines`).
- `ARMOR_TIERS: dict[int, dict]` — 5 tardigrade bio-armor tiers (`0..4 AP`).
- `BIOTIC_ARTS: dict[str, dict]` — 4 biotic turgor magic arts (`squirt`, `snare`, `flash`, `molt`).
- `RELIC_ITEMS: dict[int, dict]` — 4 extremophile relics (`1`, `2`, `4`, `8`).
- `WORLD_EVENTS: dict[int, str]` — 6 deterministic micro-world random event banners (`1..6`).

## `modules.gamification.games.geoze.src.combat_companion`
- `geoze_d100(seed, turn_no, room, cmd) -> int` — deterministic Blood-identical SplitMix32 `d100` (`1..100`).
- `geoze_rq_tier(roll, skill) -> int` — RuneQuest `BRP d100` outcome tier (`1..5`).
- `apply_combat_or_biotic_cmd(...) -> dict` — bit-identical companion for `attack`, `squirt`, `snare`, `flash`, and `molt`.
- `apply_world_event_effects(...) -> dict` — bit-identical companion for micro-world random events (`1..6`).

## `modules.gamification.games.geoze.src.npc_agents`
- `talk_to_geoze_npc(room_id, player_msg="", *, player_state=None, autoresearcher=None) -> str`
  - Returns an in-character `<= 165`-char emoji-rich NPC line (zero `@`, zero URLs, canonical `GEOZE`).
- `procedural_npc_dialogue(room_id, player_msg="", *, player_state=None) -> str`
- `generate_npc_line_with_candidate(candidate, room_id, player_msg, *, player_state=None) -> str`

## `modules.gamification.games.geoze.src.npc_autoresearch`
- `score_npc_character_reply(reply_text, *, room_id, max_chars=200) -> dict` (`0..10000` bp rubric).
- `discover_free_npc_candidates() -> list[NpcCandidateModel]` (strictly `$0` free models).
- `GeozeNpcAutoResearcher(storage_dir=None)` (`evaluate_candidates`, `get_champion_for_room`, `load_champions`).
- `run_npc_character_autoresearch(*, storage_dir=None, custom_generators=None) -> dict`
