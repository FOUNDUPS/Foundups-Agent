# -*- coding: utf-8 -*-
"""Emoji-Rich 0.5mm Tardigrade Micro-Biosphere Lore, 8 Living NPCs, Bio-Armor, Biotic Magic & Events.

Canonical game name: `GEOZE` (honoring J.A.E. Goeze 1773 + `GEO` 1mm-in-1m micro-world).
Every creature, armor carapace, and biotic squirt/flash art is grounded in real microscopic
tardigrade & bryophyte biology while delivering weird, vivid classic MUD immersion in <=200 chars.
"""

from __future__ import annotations

from typing import Any, Dict, List

LEVEL_TITLES: Dict[int, str] = {
    1: "🫧Hatchling",
    2: "🌿Moss-Walker",
    3: "💎Glass-Claw",
    4: "💦Stylet-Adept",
    5: "🧬Dsup-Warden",
    6: "☄️Void-Crawler",
    7: "🪐1773-Sovereign",
}

ARMOR_TIERS: Dict[int, Dict[str, Any]] = {
    0: {"icon": "🫧", "name": "Soft Cuticle", "short": "🫧Cuticle(0AP)", "ap": 0, "desc": "Translucent 8-clawed water-bear skin showing your glowing emerald midgut."},
    1: {"icon": "💎", "name": "Opaline Diatom Plate", "short": "💎Diatom(1AP)", "ap": 1, "desc": "Shattered silica frustules glued across dorsal segments like stained-glass shields."},
    2: {"icon": "🍯", "name": "Trehalose Bioglass", "short": "🍯Bioglass(2AP)", "ap": 2, "desc": "Vitrified non-reducing sugar glass hardening your cuticle into shockproof amber."},
    3: {"icon": "🧬", "name": "Dsup Chromatin Aegis", "short": "🧬Dsup(3AP)", "ap": 3, "desc": "Damage-Suppressor protein weave + fluorescent blue UV-reflecting armor."},
    4: {"icon": "🪐", "name": "Hadean Obsidian Exocuticle", "short": "🪐Obsidian(4AP)", "ap": 4, "desc": "Master ecdysis carapace fused with micrometeorite iron-nickel stardust."},
}

RELIC_ITEMS: Dict[int, Dict[str, str]] = {
    1: {"bit": "1", "icon": "💎", "name": "Diatom Frustule", "tag": "💎Frustule"},
    2: {"bit": "2", "icon": "🍯", "name": "Trehalose Amber", "tag": "🍯Amber"},
    4: {"bit": "4", "icon": "🧬", "name": "Dsup Strand", "tag": "🧬Dsup"},
    8: {"bit": "8", "icon": "🪐", "name": "Star-Dust Grain", "tag": "🪐StarDust"},
}

BIOTIC_ARTS: Dict[str, Dict[str, str]] = {
    "squirt": {
        "icon": "💦",
        "name": "Stylet Hydro-Squirt",
        "cost": "1💧Hyd",
        "effect": "Supersonic pharyngeal water-jet + aragonite stylet lance; pierces ALL chitin armor!",
    },
    "snare": {
        "icon": "🕸️",
        "name": "Mucus Peritrophic Net",
        "cost": "1🌿Nut",
        "effect": "Sticky mucopolysaccharide strands entangle cilia/legs (+15% hit, -20% foe atk, safe exit)!",
    },
    "flash": {
        "icon": "🌈",
        "name": "Paramural UV Bio-Flash",
        "cost": "1💧Hyd",
        "effect": "Absorbs UV & blasts electric-blue bioluminescence (1-2 true dmg + reveals deep vault)!",
    },
    "molt": {
        "icon": "🧬",
        "name": "Ecdysis Bio-Armor Forge",
        "cost": "1-2🍄Spores",
        "effect": "Vitrifies spores & relics into Diatom/Trehalose/Dsup/Obsidian Bio-Armor + mends +2❤️HP!",
    },
}

WORLD_EVENTS: Dict[int, str] = {
    0: "",
    1: " 🌧️💧DEWDROP METEOR(+2Hyd)!",
    2: " ☀️☢️UV FLARE!",
    3: " 🍄✨SPORE BLOOM(+1🍄,+1Nut)!",
    4: " ☄️🪐STAR-DUST FALL(+🪐Relic)!",
    5: " 🔬👁️1773 BRASS LENS(+20XP)!",
    6: " 🧬🌀GENE DRIFT(+2% Skills)!",
}

ROOM_NAMES: Dict[int, str] = {
    0: "🌿💧Moss Dome",
    1: "🍃🌬️Leaf Canopy",
    2: "🔮💧Dew Cathedral",
    3: "🌊⚡Hydra Rapids",
    4: "🍄🕸️Hyphae Maze",
    5: "🏜️☀️Lichen Badlands",
    6: "💎🔬Quartz Fissure",
    7: "☄️🌌Star-Dust Pocket",
}

ROOM_EXITS_LABEL: Dict[int, str] = {
    0: "E,S,D",
    1: "W,N,E",
    2: "S,E",
    3: "N,E",
    4: "W,N,D",
    5: "W,S,N",
    6: "U,N,E",
    7: "W,S,D",
}

ROOM_LORE: Dict[int, str] = {
    0: "🌈Translucent meniscus cathedral! Chloroplast towers glow; 🌀Elder Bdello spins twin wheel-cilia.",
    1: "🍃Stomata vents hiss warm O2! 🕷️Crimson Oribatid Titan (9HP/2AP) patrols waxy leaf cuticle.",
    2: "🔮Refracted water-sphere magnifies rainbow beams; 🎷Stentor Trumpet hums bass cilia chords.",
    3: "🌊Capillary current roars! 🐙Hydra Viridissima (8HP/1AP) waves stinging emerald tentacles.",
    4: "🍄Fungal hyphae web glimmers cyan; 🪱Arthrobotrys Lasso weaves sticky 3D adhesive snare-nets.",
    5: "🏜️Bone-dry crust crackles! 🦂Pseudoscorpion Stalker (10HP/2AP BOSS) clicks venom pincers.",
    6: "💎Piezo-quartz crystals spark violet static; 🦠Vampyrella Sun-Driller bores algal cell walls.",
    7: "☄️Magnetic iron spherules orbit in thin film; 👁️Gastrotrich Oracle-1773 glides on ventral cilia.",
}

MICRO_NPCS: Dict[int, Dict[str, Any]] = {
    0: {
        "id": "elder_bdello",
        "icon": "🌀🧬",
        "name": "Elder Bdello",
        "species": "Bdelloid Rotifer Mystic",
        "tier": "FRIENDLY",
        "max_hp": 5,
        "armor": 0,
        "atk_pct": 45,
        "voice_keywords": ("vortex", "cilia", "million", "dna", "meniscus", "wheel"),
        "persona": (
            "You are Elder Bdello, an ancient asexual bdelloid rotifer mystic spinning twin ciliated "
            "corona wheels inside a 0.5mm moss water-drop, carrying ancient horizontal gene mosaic "
            "lore. Speak in weird, wise, science-inspired emoji-rich microscopic metaphors."
        ),
        "lines": {
            "greet": "🌀🧬 *Whirrr!* My twin cilia-wheels spin dew-currents! Ancient horizontal DNA hums in moss water—try `!geoze hunt`, `!geoze squirt`, or `!geoze molt`!",
            "armor": "🌀💎 Glue shattered diatom glass (`!geoze molt`) before dueling 🕷️Oribatid East or 🦂Pseudoscorpion in the dry Badlands!",
            "magic": "🌀💦 Pressurize your pharyngeal bulb! `!geoze squirt` pierces chitin armor; `!geoze snare` glues fast legs!",
            "seam": "🌀🔮 The sealed piezo-seam hums in the deep vaults (`LV2+`). Sniff its ions with `!geoze track` or `!geoze flash`!",
            "wounded": "🌀💢 *Gurgle!* You jabbed my mastax jaws, little 8-claw! Stop (`!geoze talk`) or face my ciliary vortex!",
        },
    },
    1: {
        "id": "oribatid_titan",
        "icon": "🕷️🛡️",
        "name": "Oribatid Titan",
        "species": "Armored Moss-Mite Juggernaut",
        "tier": "STRONG",
        "max_hp": 9,
        "armor": 2,
        "atk_pct": 72,
        "voice_keywords": ("chitin", "stomp", "stomata", "plate", "crush", "carapace"),
        "persona": (
            "You are the Crimson Oribatid Titan, a fictional 0.9mm armored moss-mite tank guarding leaf "
            "stomata (while most cousin oribatids graze fungi and leaf litter, you are a proud territorial "
            "juggernaut). Booming, obsessed with thick chitin plates, emoji-heavy."
        ),
        "lines": {
            "greet": "🕷️🛡️ *THOOM-CLICK!* Most moss-mites chew litter, little water-bear, but this 2AP Titan guards the stomata—`!geoze hide` or get stomped!",
            "armor": "🕷️💎 Ha! Only `💦 !geoze squirt` pressure-jets or `🧬Dsup` plates dare trade blows with my carapace!",
            "magic": "🕷️🕸️ Keep that sticky tardigrade mucus (`!geoze snare`) away from my eight jointed tarsal hooks!",
            "seam": "🕷️🍃 Beyond my eastern ridge lies dry death (`🏜️`) and north lies `🔮Dew Cathedral`—earn `LV2` first!",
            "wounded": "🕷️💢 *KRAKK!* You cracked my dorsal shield! Taste mandible fury, squishy `GEOZE`!",
        },
    },
    2: {
        "id": "stentor_trumpet",
        "icon": "🎷💙",
        "name": "Stentor Trumpet",
        "species": "Giant Blue Ciliate Bard",
        "tier": "ECCENTRIC",
        "max_hp": 4,
        "armor": 0,
        "atk_pct": 40,
        "voice_keywords": ("song", "blue", "trumpet", "bell", "ripple", "dew"),
        "persona": (
            "You are Stentor the Azure Trumpet, a 1mm blue trumpet-shaped single-celled ciliate with "
            "real regenerative powers and fictional meniscus-bard music. Dramatic, weird, emoji-heavy."
        ),
        "lines": {
            "greet": "🎷💙 *BWWWWOOOOM!* My azure single-cell bell ripples rainbow meniscus waves! Sip deep (`!geoze sip`) before casting `💦squirt`!",
            "armor": "🎷🍯 Steep spores into amber `🍯Trehalose Bioglass` (`!geoze molt`)—it rings like crystal when struck!",
            "magic": "🎷🌈 Flash your `Paramural UV` glow (`!geoze flash`) and the whole water-drop lights up electric sapphire!",
            "seam": "🎷🧭 East leads toward `☄️Star-Dust Pocket`—listen for piezoelectric hums!",
            "wounded": "🎷💔 My blue macronucleus vibrates in pain! Even sliced in fragments, a Stentor regenerates!",
        },
    },
    3: {
        "id": "hydra_viridissima",
        "icon": "🐙🌿",
        "name": "Hydra Viridissima",
        "species": "Symbiotic Emerald Cnidarian",
        "tier": "STRONG",
        "max_hp": 8,
        "armor": 1,
        "atk_pct": 68,
        "voice_keywords": ("tentacle", "harpoon", "cnidocyte", "algae", "sting", "current"),
        "persona": (
            "You are Hydra Viridissima, a green freshwater cnidarian hosting symbiotic Chlorella algae "
            "and firing stinging nematocyst harpoons in capillary currents. Hypnotic, predatory, emoji-heavy."
        ),
        "lines": {
            "greet": "🐙🌿 *Snap-hiss!* Emerald tentacles sway in capillary rapids... My symbiotic Chlorella glow as cnidocytes arm, little `GEOZE`!",
            "armor": "🐙🧬 Soft cuticles falter against spring-loaded cnidocyte harpoons! Forge `🍯Bioglass` or `🧬Dsup` first!",
            "magic": "🐙🕸️ Mucus snares (`!geoze snare`) tangle my stinging threads—clever water-bear trick!",
            "seam": "🐙🌊 Follow the mycelial tunnels East (`!geoze e`) where fungal snare-nets guard the lower seam!",
            "wounded": "🐙⚡ *ZZZT!* Firing nematocyst volley! Regenerative stem-cells never surrender!",
        },
    },
    4: {
        "id": "arthrobotrys_lasso",
        "icon": "🪱🪤",
        "name": "Arthrobotrys Lasso",
        "species": "Adhesive Nematode-Trapping Fungus",
        "tier": "TRICKSTER",
        "max_hp": 6,
        "armor": 1,
        "atk_pct": 58,
        "voice_keywords": ("noose", "hyphae", "spore", "net", "scent", "mycelium"),
        "persona": (
            "You are Arthrobotrys, a nematode-trapping fungus weaving sticky 3D adhesive hyphal networks "
            "(unlike constricting-ring cousin Drechslerella) with fictional glowing game-lore riddles. Emoji-heavy."
        ),
        "lines": {
            "greet": "🪱🪤 *Pssst-shimmer...* Step gently past my sticky 3D adhesive hyphae nets! I glue nematodes fast, not polite tardigrades...",
            "armor": "🪱🍯 Harvest fungal spores (`!geoze hunt` -> `!geoze molt`) to vitrify trehalose game-armor!",
            "magic": "🪱🌈 Your `🌈 !geoze flash` lights up this mycelial maze—ion trails shimmer bright here (`!geoze track`)!",
            "seam": "🪱🧭 North climbs to `🏜️Lichen Badlands`; Down descends to `💎Quartz Fissure`—follow `!geoze track`!",
            "wounded": "🪱💢 *SQUELCH!* Sticky adhesive hyphal loops clinging to your hind claws! Bold move, moss-piglet!",
        },
    },
    5: {
        "id": "pseudoscorpion_apex",
        "icon": "🦂☄️",
        "name": "Pseudoscorpion Stalker",
        "species": "Venom-Pincer Arachnid Apex Boss",
        "tier": "APEX_BOSS",
        "max_hp": 10,
        "armor": 2,
        "atk_pct": 78,
        "voice_keywords": ("pincer", "venom", "drought", "tun", "desert", "dust"),
        "persona": (
            "You are the Pseudoscorpion Mirage-Stalker, a fictional 2mm apex arachnid from a venomous-pedipalp "
            "clade prowling desiccated lichen crust. Lethal game boss, ancient, emoji-heavy."
        ),
        "lines": {
            "greet": "🦂☄️ *CLACK-CLACK!* Trichobothria hairs sense your 8 tiny footsteps on dry lichen! `10HP/2AP` APEX—flee, `!geoze tun`, or perish!",
            "armor": "🦂🪐 Without `🧬Dsup(3AP)` or `🪐Obsidian(4AP)` carapace, my pedipalp pincers crush water-bears!",
            "magic": "🦂💦 *Hisss!* Only `🕸️snare` + armor-piercing `💦squirt` lances can crack my pedipalp joints!",
            "seam": "🦂💎 If a `LV2+` `GEOZE` survives my desert crust, `!geoze search` claims what sleeps beneath!",
            "wounded": "🦂🔥 *SKREEE!* Chitin scorched on dry lichen! Prepare for an apex pincer clamp!",
        },
    },
    6: {
        "id": "vampyrella_driller",
        "icon": "🦠🔥",
        "name": "Vampyrella Driller",
        "species": "Algivorous Cell-Wall Perforator",
        "tier": "TRICKSTER",
        "max_hp": 7,
        "armor": 1,
        "atk_pct": 64,
        "voice_keywords": ("acid", "quartz", "cell", "glass", "enzyme", "drill"),
        "persona": (
            "You are Vampyrella, an orange naked algivorous amoeboid protoplast that perforates algal cell "
            "walls to sip chloroplasts, cast in science-fantasy quartz-fissure alchemy lore (never real lab advice)."
        ),
        "lines": {
            "greet": "🦠🔥 *Sizzle-blorp!* I bore neat round holes through algal cell walls for chloroplast snacks—welcome to the quartz fissure!",
            "armor": "🦠🧬 In `GEOZE` lore, `!geoze molt` weaves relic `🧬Dsup` game-plates onto your dorsal cuticle!",
            "magic": "🦠💦 A pressurized `💦 !geoze squirt` echoes off piezo-quartz walls—sparks fly!",
            "seam": "🦠💎 Feel the piezo-quartz hum? If this fissure holds your vault at `LV2+`, `!geoze search`!",
            "wounded": "🦠☢️ *SPLORCH!* Pseudopods surging—watch your cuticle around an angry protoplast!",
        },
    },
    7: {
        "id": "gastrotrich_oracle",
        "icon": "👁️✨",
        "name": "Oracle-1773",
        "species": "Ciliated Bristle-Backed Gastrotrich",
        "tier": "ECCENTRIC",
        "max_hp": 7,
        "armor": 2,
        "atk_pct": 62,
        "voice_keywords": ("1773", "goeze", "lens", "vacuum", "star", "quantum", "world"),
        "persona": (
            "You are Gastrotrich Oracle-1773, a microscopic aquatic bristle-backed gastrotrich gliding on "
            "ventral cilia among meteorite dust, chanting fictional 1773 Pastor J.A.E. Goeze stardust riddles."
        ),
        "lines": {
            "greet": "👁️✨ *Zing-hum!* In `1773`, Goeze peered through brass glass and named the *kleiner Wasserbär*—you are `GEOZE`, a world in a drop!",
            "armor": "👁️🪐 Collect all 4 relics (`💎🍯🧬🪐`) + `LV3` and `!geoze molt` to forge `🪐Hadean Obsidian(4AP)`!",
            "magic": "👁️🌈 Cast `🌈 !geoze flash`—autofluorescent blue photons bridge moss drop and star-void!",
            "seam": "👁️🔑 When `LV2+` aligns with the true seeded vault (`5..7`), `!geoze search` awakens `P`!",
            "wounded": "👁️⚡ Ventral cilia & stardust bristles flare! Testing your stylets against `1773` lore, `GEOZE`?!",
        },
    },
}


def format_relic_badges(relics_mask: int) -> str:
    tags: List[str] = [info["icon"] for bit, info in RELIC_ITEMS.items() if (relics_mask & bit) != 0]
    return "".join(tags) if tags else "∅"
