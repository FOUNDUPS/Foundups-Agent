# `GEOZE` Subpackage — Public Interface (`WSP 11`)

## `modules.gamification.games.geoze.src.world_lore`
- `ROOM_NAMES: dict[int, str]` — 8 emoji-tagged micro-biomes (`0..7`).
- `ROOM_LORE: dict[int, str]` — vivid `0.5 mm` sensory room descriptions grounded in bryophyte/meiofauna biology.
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

## `modules.gamification.games.geoze.src.sfx_resolver`
- `GeozeCuePlan` — frozen dataclass (`receipt_key`, `turn_version`, `event_id`, `event_symbol`, `primary_cue`, `npc_cue`, `overlay_cue`, `ambience_cue`, `pause_ambience`, `feedback_cues`, `has_audible_feedback`).
- `load_geoze_sfx_manifest(manifest_path=None) -> dict`
- `verify_geoze_sfx_assets(sfx_dir=None, *, verify_sha256=True) -> dict`
- `resolve_committed_turn_cues(*, receipt_key, turn_version, prev_state, new_state, meta, ambience_enabled=False, manifest=None) -> GeozeCuePlan`

## `modules.gamification.games.geoze.src.sfx_audio_io`
- `default_windows_wav_player(wav_path: Path) -> bool`
- `default_windows_wav_canceller() -> None` — purges active process `winsound` playback (`SND_PURGE`) without mutating OS volume.
- `scale_pcm16_wav_bytes(src_wav_bytes: bytes, volume: float) -> bytes`
- `build_fallback_foley_wav_bytes(cue_id: str, volume: float, sample_rate: int = 24000) -> bytes`
- `materialize_scaled_wav(cache_root, assets_dir, cue_id, volume, wav_dir_override=None) -> Path`
- `probe_existing_obs_input_readonly(input_name: str) -> bool` — loopback-only (`timeout=1.0`, guaranteed `disconnect()`) read-only OBS input probe.

## `modules.gamification.games.geoze.src.sfx_router`
- `GeozeSfxRouter(...)`
  - `resolve_active_sink() -> tuple[str, str]` — selects strictly ONE sink (`"obs"` XOR `"pc_speaker"` XOR `"none"`).
  - `emit_committed_turn(*, receipt_key, turn_version, prev_state, new_state, meta, blocking=False) -> dict`
  - `set_muted(muted: bool) -> dict`
  - `set_enabled(enabled: bool) -> dict`
  - `set_sink_mode(sink_mode: Optional[str]) -> None`
  - `stop_all_audio(*, reason: str = "manual_stop") -> dict`
  - `get_status_summary() -> dict`
  - `shutdown(timeout=2.0) -> None`
- `get_geoze_sfx_router() -> GeozeSfxRouter`
- `reset_geoze_sfx_router_for_tests() -> None`

## `modules.gamification.games.geoze.src.npc_agents`
- `talk_to_geoze_npc(room_id, player_msg="", *, player_state=None, autoresearcher=None) -> str`
- `procedural_npc_dialogue(room_id, player_msg="", *, player_state=None) -> str`
- `generate_npc_line_with_candidate(candidate, room_id, player_msg, *, player_state=None) -> str`

## `modules.gamification.games.geoze.src.npc_autoresearch`
- `score_npc_character_reply(reply_text, *, room_id, max_chars=200) -> dict` (`0..10000` bp rubric).
- `discover_free_npc_candidates() -> list[NpcCandidateModel]` (strictly `$0` free models).
- `GeozeNpcAutoResearcher(storage_dir=None)` (`evaluate_candidates`, `get_champion_for_room`, `load_champions`).
- `run_npc_character_autoresearch(*, storage_dir=None, custom_generators=None) -> dict`
