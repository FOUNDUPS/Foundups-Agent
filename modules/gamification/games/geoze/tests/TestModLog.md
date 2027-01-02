# `GEOZE` Subpackage — TestModLog (`WSP 22`)

## 2027-01-03 — 70-Cue Micro-Foley Soundboard, Single-Sink OBS/Speaker Arbitration & Committed Delta Badge Suite (`GEOZE-ONBOARD-20261212#SFX`)

- Added `test_geoze_sfx_soundboard.py` verifying SHA-256 integrity across all 70 MP3 assets in `assets/sfx/manifest.json`, untouched `games_kernel.wasm` ABI (`bc31604d422faafaa94a9f499bd2d1d030e220d9a7f155fffa7b837194678203`), `48`-outcome coverage (`43` audible + `5` silent), `6` world events, `8` room ambiences + pause-on-hide/tun, `8` NPC entrance cues, single-crossing `hunger_warning`/`hydration_warning` overlays, reserved `defensive_counter_candidate` non-emission, single-sink `obs` vs `pc_speaker` arbitration (`0` double playback), PCM16 volume scaling, sealed-CI/`C:` write guards, silence on duplicate receipts/cooldowns/views/NPC talk, biological lore fixes, and committed numerical delta badges.

## 2027-01-02 — NPC Combat, Bio-Armor, Biotic Squirt/Flash/Snare Magic, Free-AI NPC Dialogue & AutoResearcher Suite

- Added `test_geoze_npc_magic_autoresearch.py` verifying WASM-vs-Python parity across all 22 opcodes (`0..21`), boss vs hatchling combat lethality, 5-tier Bio-Armor mitigation, armor-piercing `💦 squirt` / `🕸️ snare` / `🌈 flash` / `🧬 molt`, deterministic micro-world events, `!geoze talk` free-AI & procedural dialogue + per-player cooldown enforcement, bare-domain/compound-alias/token-claim safety guards, lazy gitignored `data/geoze_autoresearch/` + sealed-CI/`C:` guards, `GeozeNpcAutoResearcher` `0..10000` bp champion persistence, and `<= 200`-char `/games` `!GEOZE` listing.
