# Games Module - Test Log

## 2027-01-03 — `GEOZE` 70-Cue Micro-Foley Soundboard & Single-Sink OBS/Speaker Suite (`GEOZE-ONBOARD-20261212#SFX`)

- Added `geoze/tests/test_geoze_sfx_soundboard.py` covering SHA-256 verification of all 70 MP3 cues, untouched `games_kernel.wasm` ABI, `48` outcome events (`43` audible + `5` silent), `6` world events, `8` room ambiences + pause-on-hide/tun, `8` creature entrance cues, threshold-crossing overlays, single-sink `OBS` vs `PC Speaker` auto-detection (`0` double playback), silence on duplicate receipts/cooldowns/views/NPC talk, biological lore fidelity, and committed numerical delta badges.

## 2027-01-02 — `!GEOZE` Blood WASM Differential Parity, RuneQuest MUD & Fail-Closed Entitlement Suite (`GEOZE-ONBOARD-20261212#CHAT-MUD`)

- Added `test_geoze_mud.py`, `geoze/tests/test_geoze_npc_magic_autoresearch.py`, and `modules/communication/livechat/tests/test_geoze_routing.py` verifying `games_kernel.wasm` (`22,110` bytes, `0` host imports, SHA-256 `bc31604d422faafaa94a9f499bd2d1d030e220d9a7f155fffa7b837194678203`) bit-exact WASM-vs-Python parity across all 22 opcodes (`geoze.blood` + `geoze_combat.blood`), `3/3 HP` + `8/10 Hyd` + `8/10 Nut` initialization, 30-second reading grace & zero idle drain, cryptobiotic `tun -> wake -> sip`, 8 attackable NPCs, 5-tier Bio-Armor, 4 Biotic Magic Arts (`squirt`, `snare`, `flash`, `molt`), 6 random micro-world events, Free-AI NPC dialogue & `GeozeNpcAutoResearcher` `0..10000` bp champion selection, `/games` registration, reachable `P` win surviving restart, atomic receipt dedupe, and destination-change send suppression.

## 2027-01-02 — Mind Chess, Mind Checkers & Member/Mod `/troll` Duke/Quake Voice Suite (`43/43` Passed)

- Added `test_mind_games_and_troll_voice.py` verifying Member/Moderator/Owner `/troll @name` & `!troll duke|quake @name` authorization, non-member denial, cooldowns, handle/URL sanitization, `0102 -> Zero One Zero Two` digit-zero phonetics, Mind Chess (*en passant* removed square, Fool's Mate `APOCALYPSE! CHECKMATE!`, vs-`0102` combined turn voice & 2-ply `/chess remove` undo, `/chess mind` coordinate readout), and Mind Checkers (jump piece removal, King crowning, victory, `/checkers undo`, `/checkers mind`).

## 2027-01-02 — Zero-Dependency `Blood v0.0.26` WASM Chess & 7-Game LiveChat Arcade (`36/36` Passed)

- Added `test_blood_arcade_games.py` verifying `games_kernel.wasm` (`14,131` bytes, `0` host imports, SHA-256 `f79b1afd7bfa301d770c58f1030c9d51c6c1def6d0b3f99c3d7395c1aec28df4`), WASM-vs-Python differential parity across FIDE Chess, Connect-4, Tic-Tac-Toe, Othello, Nim, and RPS, Fool's Mate / castling / *en passant* / auto-queen promotion, and concurrent 2-player `/chess e2e4` + `/c4 ai` routing via `CommandHandler` (`36/36` pytest cases green with zero `python-chess` dependency).

## Test Suite

| File | Tests | Description |
|------|-------|-------------|
| run_tests.py | 17 | Manual test runner (bypasses web3 pytest plugin issues) |

### Test Breakdown

| Section | Tests | Coverage |
|---------|-------|----------|
| Chess Engine | 5 | new_game, valid move, invalid move, board_to_text, legal_moves |
| Checkers Engine | 5 | new_game, valid move, board_to_text, jump capture, king promotion |
| Game Manager | 7 | first player waits, second starts, random colors, valid move, turn rejection, resign, checkers |

## Test Run Log

### 2026-03-05 - Initial Test Suite

**Status**: PASS (17/17)

**Command**:
```bash
pip install python-chess
python modules/gamification/games/tests/run_tests.py
```

**Results**:
```
============================================================
GAMES MODULE TESTS
============================================================

[CHESS ENGINE]
  PASS: new_game returns starting FEN
  PASS: valid move e2e4
  PASS: invalid move rejected
  PASS: board_to_text works
  PASS: get_legal_moves returns 20 moves

[CHECKERS ENGINE]
  PASS: new_game has 24 pieces
  PASS: valid move b3c4
  PASS: board_to_text works
  PASS: jump capture works
  PASS: king promotion works

[GAME MANAGER]
  PASS: first player waits
  PASS: second player starts game
  PASS: random colors (randomized assignment)
  PASS: valid move works
  PASS: wrong turn rejected
  PASS: resign works
  PASS: checkers game starts

============================================================
RESULTS: 17 passed, 0 failed
============================================================
```

**Bug Fixed**: Jump capture test was using light squares instead of dark squares.
Checkers uses `(row + col) % 2 == 1` for dark squares. Fixed test to use b3→d5 jump.

**Coverage**:
- ChessEngine: new_game, make_move, board_to_text, get_legal_moves ✓
- CheckersEngine: new_game, make_move, jump capture, king promotion ✓
- GameManager: join_chess, join_checkers, make_move, resign ✓

**Note**: Uses manual test runner (`run_tests.py`) instead of pytest to avoid web3 plugin ImportError with eth_typing.
