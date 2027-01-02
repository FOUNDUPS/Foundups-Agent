# 0102 Blood WASM LiveChat Games (`modules/gamification/games`)

Zero-dependency chat-based board & arcade games for YouTube Live streams, powered by the hermetically sandboxed **`Blood v0.0.26` WebAssembly kernel** (`wasm/games_kernel.wasm`, `caps: []`, `0` host imports, `pkg/verify` `Verdict.Proved`) — **no `python-chess` pip dependency required**.

## Supported Games (2-Player Piece-to-Piece & `vs 0102` Blood WASM AI)

| Command | Game | 2-Player / Inline Move | Single-Player vs `0102` AI |
|---------|------|------------------------|----------------------------|
| `/chess` (`/mindchess`) | **Mind Chess (FIDE + Duke/Quake Voice)** | `/chess` -> `/chess e2e4`, `/chess mind`, `/chess remove` | `/chess ai` |
| `/checkers` (`/mindcheckers`) | **Mind Checkers (8x8 + Duke/Quake Voice)** | `/checkers` -> `/checkers b3c4`, `/checkers mind`, `/checkers remove` | `/checkers ai` |
| `/c4` | **Connect-4 (7x6)** | `/c4` -> `/c4 4` (column 1–7) | `/c4 ai` |
| `/ttt` | **Tic-Tac-Toe (3x3)** | `/ttt` -> `/ttt 5` (cell 1–9) | `/ttt ai` (Unbeatable Minimax!) |
| `/othello` | **Reversi / Othello (8x8)** | `/othello` -> `/othello d3` | `/othello ai` |
| `/nim` | **21-Stones Mind Duel** | `/nim` -> `/nim 2` (take 1–3) | `/nim ai` (`mod 4` proved!) |
| `/rps` | **Rock-Paper-Scissors** | `/rps rock` / `paper` / `scissors` | Instant vs `0102` Markov AI |
| `/games` | **Arcade Menu** | Lists all 7 LiveChat Blood games | — |

Also supports `!` prefixes (`!chess`, `!mindchess`, `!checkers`, `!mindcheckers`, `!c4`, `!move e2e4`, `!mind`, `!undo`, `!remove`, `!board`, `!resign`), `@opponent` direct challenges (`/chess @User`), `/chess mind` & `/checkers mind` mental-board piece-coordinate readouts, `/chess remove` & `/checkers remove` move takebacks, Duke Nukem x Quake III Arena PC speaker voice announcements (`YT_MIND_GAMES_VOICE_ENABLED=1`), and `/chess new` to reset abandoned matches.

## OBS Browser Sources

- `assets/chess_board.html` — 800x800 live Chess board
- `assets/checkers_board.html` — 800x800 live Checkers board
- `assets/arcade_board.html` — 800x800 unified 0102 Blood Arcade overlay

## Pinned `Blood` Provenance (`WSP 71` §5.6)

- **Compiler**: `anomalyco/blood` `v0.0.26` (`5e39bf1df33b6f948a10ad29dc8060682bf0233d`, MIT)
- **Artifact**: `wasm/games_kernel.wasm` (`14,131` bytes, `0` host imports)
- **SHA-256**: `f79b1afd7bfa301d770c58f1030c9d51c6c1def6d0b3f99c3d7395c1aec28df4`

## Reusable interaction review

Use EDUIT's candidate [interactive experience review Skillz](../../foundups/eduit/skillz/interactive_experience_review/SKILLz.md)
for audience, layout, timing, scoring and lifecycle audits of game/web interfaces.
It retains failures and independent evidence through existing WRE boundaries;
it is not a production worker or a proven cross-game improvement. Storytime's
browser engine remains EDUIT-owned; this module's chat board/arcade manager
is not a replacement for it. Forward-test the candidate on the next real task.

## Geoze Move2Japan MUD

!geoze is available through the explicit channel_key="move2japan" adapter path.
The engine is default-off, deterministic and independent of YouTube. It keys state by
the receiving channel and opaque author id, deduplicates native message ids, keeps
replies bounded and records the private P entitlement only after the synthetic
prologue finds P. See src/geoze_mud.py and its offline test for the WSP 97
contract. The live processor must pass the proven channel key and native event id.
