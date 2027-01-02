# 🐻‍❄️🔬💧 `GEOZE` — Classic RuneQuest (`d100`) Tardigrade Micro-World MUD (`modules/gamification/games/geoze`)

Emoji-heavy, biologically surreal `0.5 mm`-in-`1 m` tardigrade RPG running inside YouTube LiveChat (`!GEOZE` / `!geoze`), powered by a zero-capability **`Blood v0.0.26` WebAssembly kernel** (`../wasm/games_kernel.wasm`, `0` host imports) + **Free AI NPC Agents** + **`GeozeNpcAutoResearcher`**.

Honors **Johann August Ephraim Goeze (`1773`)** + **`GEO`** (World-in-a-Drop). Canonical styling is strictly **`GEOZE`**.

## 🔬 Micro-Biosphere Features

- **8 Living Micro-Biomes & Attackable NPCs (`!geoze talk [msg]` / `!geoze attack`)**:
  - `🌿💧 Moss Dome` — `🌀🧬 Elder Bdello` (40M-year Bdelloid Rotifer Mystic, `5 HP / 0 AP`)
  - `🍃🌬️ Leaf Canopy` — `🕷️🛡️ Oribatid Titan` (Armored Beetle-Mite Tank, `9 HP / 2 AP` **STRONG**)
  - `🔮💧 Dew Cathedral` — `🎷💙 Stentor Trumpet` (Giant Blue Ciliate Bard, `4 HP / 0 AP`)
  - `🌊⚡ Hydra Rapids` — `🐙🌿 Hydra Viridissima` (Venom-Harpoon Cnidarian, `8 HP / 1 AP` **STRONG**)
  - `🍄🕸️ Hyphae Maze` — `🪱🪤 Arthrobotrys Lasso` (Carnivorous Mycelium Ring-Trap, `6 HP / 1 AP`)
  - `🏜️☀️ Lichen Badlands` — `🦂☄️ Pseudoscorpion Stalker` (Venom-Pincer Arachnid, `10 HP / 2 AP` **APEX BOSS**)
  - `💎🔬 Quartz Fissure` — `🦠🔥 Vampyrella Driller` (Silica-Melting Protoplast Alchemist, `7 HP / 1 AP`)
  - `☄️🌌 Star-Dust Pocket` — `👁️✨ Oracle-1773` (Quantum Bristle-Backed Gastrotrich, `7 HP / 2 AP`)
- **5 Tardigrade Bio-Armor Tiers (`!geoze molt` / `!geoze armor`)**:
  `🫧 Soft Cuticle (0 AP)` -> `💎 Opaline Diatom Plate (1 AP)` -> `🍯 Trehalose Bioglass (2 AP)` -> `🧬 Dsup Chromatin Aegis (3 AP)` -> `🪐 Hadean Obsidian Exocuticle (4 AP)`.
- **4 Tardigrade Biotic "Magic" Arts (`!geoze squirt` | `!geoze snare` | `!geoze flash` | `!geoze molt`)**:
  Supersonic pharyngeal water-jet + aragonite stylet lances, peritrophic mucus snares, *Paramacrobiotus* UV-to-blue autofluorescent pulses, and trehalose/Dsup ecdysis forging.
- **6 Random Micro-World Events & 4 Extremophile Relics**:
  `🌧️ Dewdrop Meteor`, `☀️ UV Solar Flare`, `🍄 Spore Bloom`, `☄️ Star-Dust Fall`, `🔬 1773 Brass Lens`, and `🧬 Horizontal Gene Drift`.
- **Free AI NPC Dialogue & AutoResearcher (`src/npc_agents.py`, `src/npc_autoresearch.py`)**:
  Benchmarks zero-cost local `LMStudioBackend` (`qwen3.5-4b`, `gemma-270m`) and `$0`-locked OpenRouter `:free` models (`max_price=0`, `data_collection="deny"`) on a `0..10000` bp character rubric, persisting per-NPC champions under gitignored `data/geoze_autoresearch/`.
