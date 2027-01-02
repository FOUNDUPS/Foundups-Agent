# Games Module - ModLog

## 2027-01-03 — `GEOZE` 70-Cue Original Micro-Foley Soundboard & Single-Sink OBS/PC Speaker Auto-Detection (`GEOZE-ONBOARD-20261212#SFX`)

- Integrated 70 SHA-256-verified original synthetic micro-Foley cues under `geoze/assets/sfx/` (`manifest.json`, `web/*.mp3`, `Soundboard.html`, `geoze_obs_soundboard.html`) plus `geoze/src/sfx_resolver.py` and `geoze/src/sfx_router.py`.
- Wired `GeozeMudStore.process_chat_command` (`src/geoze_mud_db.py`, `< 500` LOC) to emit cues outside the SQLite write lock strictly after committed receipts, routing to **`obs`** when OBS Studio + a `GEOZE` OBS sink are active or automatically falling back to **`pc_speaker`** (`0` double playback, opt-in `GEOZE_SFX_ENABLED=true`, `!geoze sfx` view).
- Refined `geoze/src/world_lore.py` biological accuracy notes and `src/geoze_mud_formatter.py` committed numerical delta emoji badges (`❤️‍🩹+HP`, `🔴-HP`, `💧+Hyd`/`💧MAX`, `🌿+Nut`, `🍄+Spore`, `🟠HUNGRY`, `💧LOW`) with zero Blood WASM ABI or entitlement changes. WSP 3, 11, 15, 22, 49, 62, 71, 84, 91, 97.

## 2027-01-02 — `!GEOZE` Emoji Micro-Biosphere, Attackable Free-AI NPCs, AutoResearcher, Bio-Armor & Biotic Magic under `games/geoze/` (`GEOZE-ONBOARD-20261212#CHAT-MUD`)

- Added `WSP 49` subpackage `geoze/` (`world_lore.py`, `combat_companion.py`, `npc_agents.py`, `npc_autoresearch.py`) and `blood/games_kernel/{geoze,geoze_combat}.blood` compiled into zero-import `wasm/games_kernel.wasm` (`22,110` bytes, SHA-256 `bc31604d422faafaa94a9f499bd2d1d030e220d9a7f155fffa7b837194678203`), adding 8 living/attackable `0.5mm` NPCs (`🌀Bdello` to `🦂Pseudoscorpion` `10HP/2AP` Apex Boss), 5-tier Tardigrade Bio-Armor (`🫧 -> 💎 -> 🍯 -> 🧬Dsup -> 🪐Obsidian`), 4 Biotic Magic Arts (`💦squirt`, `🕸️snare`, `🌈flash`, `🧬molt`), 6 random micro-world events, free local/OpenRouter `$0` NPC dialogue + `GeozeNpcAutoResearcher`, and `/games` `!GEOZE` registration.
- Added `src/geoze_mud_kernel.py`, `src/geoze_mud_formatter.py` (`<= 200`-char emoji-rich replies, canonical `GEOZE` naming, anonymous same-room occupancy count), and `src/geoze_mud_db.py` (`WSP 78` `ModuleDB("geoze_mud")`, default-off `GEOZE_LIVECHAT_ENABLED`, verified `channel_id` gate, single-transaction receipt dedupe + optimistic `turn_version` CAS, and fail-closed `verify_geoze_private_entitlement` stub). WSP 3, 11, 15, 22, 48, 49, 62, 71, 77, 78, 84, 97.

## 2027-01-02 — Duke Nukem Challenge / All-AI / Capture Mockery Voice & OBS Auto-Detection Gate

- Added `src/obs_detector.py` (`is_obs_running`, `is_game_allowed_for_obs_state`) gating visual-overlay-dependent grid games (`/c4`, `/othello`) when OBS Studio (`obs64.exe`/`obs32.exe` or WebSocket `:4455`) is offline while keeping text & Mind-Voice games (`/chess`, `/mindchess`, `/checkers`, `/mindcheckers`, `/ttt`, `/nim`, `/rps`) active.
- Extended `src/mind_game_announcer.py`, `src/game_manager.py`, and `src/livechat_game_router.py` so `@target` challenges, EVERY `vs 0102` AI game start, and piece captures mock opponents over PC speakers like Duke Nukem (`"Haha! Is this the best you can do?!"`, `"Thanks for the free <Piece>, baby!"`). WSP 15, 22, 62, 84, 91, 97.

## 2027-01-02 — Mind Chess & Mind Checkers Duke/Quake PC Speaker Voice Tracking, Capture Removal & Undo

- Added `src/mind_game_announcer.py` (`< 280` LOC) connecting Mind Chess (`/chess`, `/mindchess`) and Mind Checkers (`/checkers`, `/mindcheckers`) to `QuakeSoundAnnouncer.announce_callout(...)` (`YT_MIND_GAMES_VOICE_ENABLED=1`) so start, piece-to-piece moves (including combined `0102` counter-moves), captured/removed pieces (`"<Piece> on <Sq> REMOVED!"`, including *en passant* and checkers jumps), Checkers King crownings, `CHECK`, `APOCALYPSE! CHECKMATE! ... See you in hell!`, illegal moves, and move removals (`/chess remove`, `/checkers remove`, `/undo`) are spoken aloud with Duke Nukem x Quake III Arena vocalization.
- Enhanced `src/chess_engine.py`, `src/checkers_engine.py` (jump-and-king-priority AI, blocked-opponent victory, `b3-c4`/`b3xd5` separators, `mind_board_summary`), `src/game_manager.py` (`board_history`, `undo_move`, `get_mind_board`, `< 420` LOC), and `src/livechat_game_router.py` (`WSP 11`, `WSP 15`, `WSP 22`, `WSP 62`, `WSP 84`, `WSP 97`).

## 2027-01-02 — Zero-Dependency `Blood v0.0.26` WASM Chess + 7-Game LiveChat Arcade

- Replaced the missing external `python-chess` dependency with a zero-capability `Blood v0.0.26` WASM FIDE Chess & Arcade kernel (`wasm/games_kernel.wasm`, SHA-256 `f79b1afd7bfa301d770c58f1030c9d51c6c1def6d0b3f99c3d7395c1aec28df4`, `0` host imports, `pkg/verify` `Verdict.Proved`).
- Added Connect-4 (`/c4`), Tic-Tac-Toe (`/ttt`), Othello/Reversi (`/othello`), 21-Stones Nim (`/nim`), Rock-Paper-Scissors (`/rps`), and `/games` arcade menu.
- Enabled inline piece-to-piece moves (`/chess e2e4`, `/chess Nf3`) and single-player `vs 0102` Blood WASM AI (`/chess ai`, `/c4 ai`, `/ttt ai`, `/othello ai`, `/nim ai`), fixed multi-game player routing collisions, and moved runtime OBS state JSON out of tracked git paths (`WSP 15`, `WSP 49`, `WSP 62`, `WSP 71`, `WSP 97`).

## 2026-10-27 — Cross-product review candidate

Linked EDUIT's prototype interactive-experience Skillz for audience, visible UI,
timing, incentives and state audits. Reused WRE ownership and evidence boundaries;
no game runtime, registry, admission or scheduler changes. First-use evidence
belongs to EDUIT. Cross-game transfer remains unverified. WSP 95/97; docs only.

## V1.0.0 (2026-03-05)

### Initial Release

**Features:**
- Chess game engine (python-chess wrapper)
- Checkers game engine (custom implementation)
- GameManager for matchmaking and turn management
- Random color assignment for fairness
- OBS Browser Source displays for visual boards
- Chat command integration (!chess, !checkers, !move, !resign, !board)

**Architecture:**
- `src/game_manager.py` - Singleton game orchestrator
- `src/chess_engine.py` - Chess logic via python-chess
- `src/checkers_engine.py` - Native checkers implementation
- `assets/chess_board.html` - OBS browser source for chess
- `assets/checkers_board.html` - OBS browser source for checkers
- `data/*.json` - State files for IPC with browser sources

**WSP Compliance:**
- WSP 3: gamification domain
- WSP 49: Standard module structure
- WSP 72: Independent of other modules (uses file IPC)

**Dependencies:**
- python-chess >= 1.9.0

**Integration:**
- Command routing via livechat/command_handler.py
- Command detection via livechat/message_processor.py

**Testing (V1.0.0)**:
- **17/17 tests passing** (see tests/TestModLog.md)
- Manual test runner (`run_tests.py`) bypasses web3 pytest plugin issues
- Chess: 5 tests (new_game, moves, board display, legal moves)
- Checkers: 5 tests (new_game, moves, jumps, king promotion)
- GameManager: 7 tests (matchmaking, turns, resign, state)
- Bug fixed: Checkers jump test used light squares instead of dark
