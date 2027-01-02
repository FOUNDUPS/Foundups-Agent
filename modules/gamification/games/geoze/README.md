# 🐻‍❄️🔬💧 `GEOZE` — Classic RuneQuest (`d100`) Tardigrade Micro-World MUD (`modules/gamification/games/geoze`)

Emoji-heavy, biologically grounded `0.5 mm`-in-`1 m` tardigrade RPG running inside YouTube LiveChat (`!GEOZE` / `!geoze`), powered by a zero-capability **`Blood v0.0.26` WebAssembly kernel** (`../wasm/games_kernel.wasm`, `0` host imports) + **Free AI NPC Agents** + **`GeozeNpcAutoResearcher`** + **70-Cue Micro-Foley Soundboard (`OBS` XOR `PC Speaker`)**.

Honors **Johann August Ephraim Goeze (`1773`)** + **`GEO`** (World-in-a-Drop). Canonical styling is strictly **`GEOZE`**.

## 🔬 Micro-Biosphere Features

- **8 Living Micro-Biomes & Attackable NPCs (`!geoze talk [msg]` / `!geoze attack`)**:
  - `🌿💧 Moss Dome` — `🌀🧬 Elder Bdello` (Ancient Bdelloid Rotifer Mystic, `5 HP / 0 AP`)
  - `🍃🌬️ Leaf Canopy` — `🕷️🛡️ Oribatid Titan` (Armored Moss-Mite Tank, `9 HP / 2 AP` **STRONG**)
  - `🔮💧 Dew Cathedral` — `🎷💙 Stentor Trumpet` (Giant Blue Ciliate Bard, `4 HP / 0 AP`)
  - `🌊⚡ Hydra Rapids` — `🐙🌿 Hydra Viridissima` (Symbiotic Cnidarian, `8 HP / 1 AP` **STRONG**)
  - `🍄🕸️ Hyphae Maze` — `🪱🪤 Arthrobotrys Lasso` (3D Adhesive Nematode-Trapping Fungus, `6 HP / 1 AP`)
  - `🏜️☀️ Lichen Badlands` — `🦂☄️ Pseudoscorpion Stalker` (Venom-Pincer Arachnid, `10 HP / 2 AP` **APEX BOSS**)
  - `💎🔬 Quartz Fissure` — `🦠🔥 Vampyrella Driller` (Algivorous Cell-Wall Perforator, `7 HP / 1 AP`)
  - `☄️🌌 Star-Dust Pocket` — `👁️✨ Oracle-1773` (Ciliated Bristle-Backed Gastrotrich, `7 HP / 2 AP`)
- **5 Tardigrade Bio-Armor Tiers (`!geoze molt` / `!geoze armor`)**:
  `🫧 Soft Cuticle (0 AP)` -> `💎 Opaline Diatom Plate (1 AP)` -> `🍯 Trehalose Bioglass (2 AP)` -> `🧬 Dsup Chromatin Aegis (3 AP)` -> `🪐 Hadean Obsidian Exocuticle (4 AP)`.
- **4 Tardigrade Biotic "Magic" Arts (`!geoze squirt` | `!geoze snare` | `!geoze flash` | `!geoze molt`)**:
  Supersonic pharyngeal water-jet + aragonite stylet lances, peritrophic mucus snares, *Paramacrobiotus* UV-to-blue autofluorescent pulses, and science-inspired trehalose/Dsup ecdysis forging.
- **70-Cue Micro-Foley Soundboard (`src/sfx_resolver.py`, `src/sfx_router.py`, `assets/sfx/`)**:
  - Opt-in (`GEOZE_SFX_ENABLED=true`, default `"false"`), mute (`GEOZE_SFX_MUTED`), and volume (`GEOZE_SFX_VOLUME=0.55`).
  - Derives audio strictly from committed SQLite receipts (`48` outcome IDs, `6` world events, `8` room ambiences, `8` creature entrance cues, and threshold-crossing vital warnings) — zero sound on passive `look`, views (`!geoze sfx`), NPC `talk`, cooldowns, or duplicate replays.
  - **Single-Sink Auto-Detection & Dynamic Transition Guard (`GEOZE_SFX_SINK=auto`)**: routes to **`obs`** (`assets/sfx/geoze_obs_soundboard.html` reading gitignored `data/geoze_sfx/obs_events.json`) when OBS Studio is active and verified, or automatically falls back to **`pc_speaker`** (for phone-only streaming). Across `pc_speaker <-> obs` and `mute`/`disable` transitions, software single-sink exclusivity is enforced via epoch-checked speaker queue purging, bounded drain-or-defer before OBS activation, explicit `stop_all` OBS control packets, and bounded OBS ambience TTL/missing-IPC expiry (physical OS/hardware acoustic tail remains host-governed without mutating OS master volume).
  - Local 70-button audition preview: `assets/sfx/Soundboard.html`.
- **Free AI NPC Dialogue & AutoResearcher (`src/npc_agents.py`, `src/npc_autoresearch.py`)**:
  Benchmarks zero-cost local `LMStudioBackend` (`qwen3.5-4b`, `gemma-270m`) and `$0`-locked OpenRouter `:free` models (`max_price=0`, `data_collection="deny"`) on a `0..10000` bp character rubric under gitignored `data/geoze_autoresearch/`.
