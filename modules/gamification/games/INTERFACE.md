# Games Module — Public Interface (`WSP 11`)

## `GameManager` (`modules.gamification.games.src.game_manager`)

- `get_game_manager() -> GameManager`
- `gm.join_game(game_type, username, user_id, *, vs_ai=False, force_new=False) -> dict`
  - `game_type in {"chess", "checkers", "connect4", "ttt", "othello", "nim"}`
- `gm.join_chess(username, user_id, *, vs_ai=False, force_new=False) -> dict`
- `gm.join_checkers(username, user_id, *, vs_ai=False, force_new=False) -> dict`
- `gm.make_move(username, user_id, move, *, game_type=None) -> dict`
  - Routes by active `user_id` membership so concurrent games across different types never collide, chains instant `0102` Blood WASM AI replies when `vs_ai=True`, and emits Duke Nukem x Quake III Arena PC speaker voice tracking on Mind Chess & Mind Checkers (moves, piece captures/removals, king crownings, check, checkmate, and illegal moves).
- `gm.undo_move(username, user_id, *, game_type=None) -> dict`
  - Removes/undoes the last move (or last human+`0102` pair in AI mode) and announces the rewind over PC speakers.
- `gm.get_mind_board(username, game_type=None) -> dict`
  - Returns single-line blindfold Mind Chess / Mind Checkers remaining piece coordinates.
- `gm.play_rps(username, user_id, choice) -> dict`
- `gm.resign(username, user_id, *, game_type=None) -> dict`
- `gm.get_board(username, game_type=None) -> dict`

## `mind_game_announcer` (`modules.gamification.games.src.mind_game_announcer`)
- `announce_mind_game_start(game_type, white_player, black_player, *, announcer=None) -> dict`
- `announce_mind_turn(game_type, steps, *, capture_count=0, announcer=None) -> dict`
- `announce_mind_move_removed(game_type, actor_name, removed_moves, turn_player, *, announcer=None) -> dict`
- `announce_mind_illegal_move(game_type, actor_name, *, announcer=None) -> dict`

## `route_livechat_game_command(text, username, user_id, *, receiving_channel_id=None, live_chat_id=None, message_id=None) -> Optional[str]`
- Canonical LiveChat slash/bang command router (`src/livechat_game_router.py`).
- Routes `!geoze` (`!GEOZE`) to `GeozeMudStore.process_chat_command(...)` when `GEOZE_LIVECHAT_ENABLED` is truthy and `receiving_channel_id` resolves via `resolve_channel_key(channel_id=...)` to an allowed channel (`GEOZE_ALLOWED_CHANNELS`, default `move2japan`).

## `geoze` Subpackage (`modules.gamification.games.geoze`) & `geoze_mud_db`
- See [geoze/INTERFACE.md](geoze/INTERFACE.md) for `world_lore`, `sfx_resolver` / `sfx_router` (70-cue opt-in `OBS` vs `PC Speaker` single-sink soundboard), `talk_to_geoze_npc` (Free-AI & procedural NPC dialogue), and `GeozeNpcAutoResearcher` (`0..10000` bp character rubric).
- `is_geoze_stream_authorized(receiving_channel_id) -> bool`
- `get_geoze_mud_store() -> GeozeMudStore` (`WSP 78` `ModuleDB("geoze_mud")`, atomic single-transaction `(receiving_channel_id, live_chat_id, message_id)` receipt dedupe + `(receiving_channel_id, author_id)` optimistic `turn_version` CAS + injectable UTC cooldown; NPC `talk` and post-commit `GeozeSfxRouter` audio dispatch run outside SQLite write lock)
- `verify_geoze_private_entitlement(*, receiving_channel_id, authenticated_channel_id, claimed_author_id=None, verified_at_ms=None, now_ms=None, max_age_ms=300000, store=None) -> dict` (fail-closed private entitlement stub verifying server-earned `P` unlock with `qtarra_keys=0`)

## Standalone `GEOZE` MUD Prologue Adapter (`src/geoze_mud.py`)

`route_geoze_mud_command` in `src/geoze_mud.py` is a default-off, channel-gated
Move2Japan prologue adapter. The caller supplies a proven `channel_key`, opaque
`author_id`, native `event_id` and an injected `WSP 78` store. It returns one bounded reply for
a fresh event and `None` for wrong channels, lookalike tokens and replays.
