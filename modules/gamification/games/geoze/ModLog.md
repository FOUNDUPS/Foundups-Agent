# `GEOZE` Subpackage — ModLog (`WSP 22`)

## 2027-01-03 — 70-Cue Original Micro-Foley Soundboard, Single-Sink OBS/Speaker Router, Biological Fidelity & Committed Delta Badges (`GEOZE-ONBOARD-20261212#SFX`)

- Staged 70 SHA-256-verified original synthetic micro-Foley cues (`assets/sfx/web/*.mp3`), `assets/sfx/manifest.json`, local audition `assets/sfx/Soundboard.html`, and OBS Browser Source overlay `assets/sfx/geoze_obs_soundboard.html`.
- Added `src/sfx_resolver.py` (`GeozeCuePlan`, `resolve_committed_turn_cues`, `verify_geoze_sfx_assets`) mapping `48` outcome IDs (`43` audible + `5` silent), `6` world events, `8` room ambiences (pausing when hidden/tun/0 HP), `8` creature entrance cues, and `<= 1` deterministic state-delta overlay per committed turn while keeping `defensive_counter_candidate` reserved.
- Added `src/sfx_router.py` (`GeozeSfxRouter`) enforcing opt-in audio (`GEOZE_SFX_ENABLED`), mute/volume (`0.0..1.0` PCM16 scaling without OS volume mutation), committed-receipt deduplication, and single-sink `OBS` vs `PC Speaker` auto-detection (`0` double playback, `0` OBS scene/stream mutation, `C:` & sealed-CI write guards), plus `!geoze sfx` read-only status view.
- Polished `src/world_lore.py` biological fidelity (*Arthrobotrys* 3D adhesive hyphal nets, *Oribatid* litter/fungi ecology context, *Hydra* cnidocyte phrasing, *Vampyrella* algivorous cell-wall perforation) and exact committed numerical delta emoji badges in `geoze_mud_formatter.py` (`❤️‍🩹+HP`, `🔴-HP`, `💧+Hyd`/`💧MAX`, `🌿+Nut`, `🍄+Spore`, `🟠HUNGRY`, `💧LOW`). WSP 3, 11, 15, 22, 49, 62, 71, 84, 91, 97.

## 2027-01-02 — Full `GEOZE` Emoji Micro-Biosphere, Attackable Free-AI NPCs, AutoResearcher, Bio-Armor & Biotic Magic (`GEOZE-ONBOARD-20261212#CHAT-MUD`)

- Created `WSP 49` subpackage `modules/gamification/games/geoze/` under `modules/gamification/games/` with `src/world_lore.py`, `src/combat_companion.py`, `src/npc_agents.py`, and `src/npc_autoresearch.py` (all `< 500` LOC per `WSP 62`).
- Added 8 living, talking, attackable `0.5 mm` creatures (from `🌀🧬 Elder Bdello` to `🕷️🛡️ Oribatid Titan` and `🦂☄️ Pseudoscorpion Stalker`), 5 Tardigrade Bio-Armor tiers (`🫧 -> 💎 -> 🍯 -> 🧬Dsup -> 🪐Obsidian`), 4 Biotic Turgor Magic Arts (`💦 squirt`, `🕸️ snare`, `🌈 flash`, `🧬 molt`), 4 extremophile relics, 6 deterministic micro-world events, free local/OpenRouter `$0` NPC dialogue, and `GeozeNpcAutoResearcher` (`0..10000` bp rubric). WSP 3, 11, 15, 22, 48, 49, 62, 71, 77, 78, 84, 97.
