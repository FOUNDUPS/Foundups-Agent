# Games Module Tests

## Test Files

- `test_chess_engine.py` - Chess move validation and game logic
- `test_checkers_engine.py` - Checkers move validation and game logic
- `test_game_manager.py` - Matchmaking, turns, state management
- `test_blood_arcade_games.py` - Blood WASM 7-game LiveChat arcade parity
- `test_mind_games_and_troll_voice.py` - Mind Chess/Checkers & `/troll` Duke/Quake voice
- `test_geoze_mud.py` - `!GEOZE` Blood WASM differential parity, persistence & fail-closed entitlement
- `../geoze/tests/test_geoze_npc_magic_autoresearch.py` - 8 attackable NPCs, Bio-Armor, Biotic Magic & AutoResearcher
- `../geoze/tests/test_geoze_sfx_soundboard.py` - 70-cue micro-Foley Soundboard & OBS/Speaker single-sink router
- `../geoze/tests/test_geoze_sfx_transitions.py` - Dynamic `pc_speaker <-> obs` drain/cancel, mute & OBS ambience-TTL transitions

## Running Tests

```bash
cd O:\Foundups-Agent
python -m pytest modules/gamification/games/tests/ -v
```

## Dependencies

- pytest
- python-chess (for chess tests)
