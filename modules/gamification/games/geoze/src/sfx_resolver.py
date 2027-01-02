# -*- coding: utf-8 -*-
"""Deterministic Committed-Receipt Sound Cue Resolver for `GEOZE` (`GEOZE-ONBOARD-20261212#SFX`).

Maps committed `(prev_state, new_state, meta)` transitions from `GeozeMudStore` onto Prima's
70 original synthetic Foley cues (`assets/sfx/manifest.json`):
  - `48` outcome event IDs (`43` audible + `5` intentionally silent: `1`, `2`, `5`, `7`, `31`)
  - `6` deterministic micro-world random event cues (`1..6`)
  - `8` room ambience loops (`0..7`, opt-in, paused when `hidden`, in `tun`, or `0 HP`)
  - `8` creature entrance cues (`0..7`, triggered on room entry or rebirth)
  - Discrete state-delta overlays (`level_up`, `hydration_warning`, `hunger_warning`,
    `food_found`, `health_gain`, `health_loss`), capped at `<= 1` overlay per turn so
    gameplay feedback never spams or overlaps uncontrollably.
  - `defensive_counter_candidate` remains reserved and is NEVER emitted by live turns.
  - NEVER derives cues from AI-generated NPC dialogue or free-text regex matching.

WSP Compliance: WSP 3, WSP 11, WSP 49, WSP 62 (<500 LOC), WSP 71, WSP 84, WSP 97.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Tuple

SFX_ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "sfx"
MANIFEST_PATH = SFX_ASSETS_DIR / "manifest.json"
RESERVED_CANDIDATE_CUES = frozenset({"defensive_counter_candidate"})
SILENT_EVENT_IDS = frozenset({1, 2, 5, 7, 31})
GEOZE_EV_RESTARTED_ID = 3
LOW_VITAL_THRESHOLD = 2

_DEDICATED_HEAL_CUES = frozenset({"rest_heal", "molt_heal", "armor_forged", "hatch"})
_DEDICATED_HIT_CUES = frozenset({"ambush_hit", "hunt_fumble", "foe_counter", "death"})
_DEDICATED_FOOD_CUES = frozenset({"hunt_critical", "hunt_success"})


@dataclass(frozen=True)
class GeozeCuePlan:
    """Immutable sound plan derived from a single committed `GEOZE` receipt."""

    receipt_key: str
    turn_version: int
    event_id: int
    event_symbol: str
    primary_cue: Optional[str]
    npc_cue: Optional[str]
    overlay_cue: Optional[str]
    ambience_cue: Optional[str]
    pause_ambience: bool

    @property
    def feedback_cues(self) -> Tuple[str, ...]:
        ordered: List[str] = []
        for cue in (self.primary_cue, self.npc_cue, self.overlay_cue):
            if cue and cue not in RESERVED_CANDIDATE_CUES and cue not in ordered:
                ordered.append(cue)
        return tuple(ordered)

    @property
    def has_audible_feedback(self) -> bool:
        return bool(self.feedback_cues)


@lru_cache(maxsize=2)
def load_geoze_sfx_manifest(manifest_path: Optional[Path] = None) -> Dict[str, Any]:
    """Load and structurally validate the 70-cue `GEOZE` SFX manifest."""
    target = Path(manifest_path) if manifest_path is not None else MANIFEST_PATH
    data = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or len(data.get("assets", ())) != 70:
        raise ValueError(f"Invalid GEOZE SFX manifest at {target}")
    return data


def _verify_mp3_files(
    base: Path, assets: List[Dict[str, Any]], verify_sha256: bool
) -> Tuple[Dict[str, Dict[str, Any]], int]:
    asset_by_id: Dict[str, Dict[str, Any]] = {}
    total_bytes = 0
    for item in assets:
        cid = str(item["id"])
        mp3_path = base / str(item["mp3"])
        if not mp3_path.is_file():
            raise FileNotFoundError(f"Missing GEOZE MP3 cue: {mp3_path}")
        size = mp3_path.stat().st_size
        if size <= 64:
            raise ValueError(f"Truncated GEOZE MP3 cue: {mp3_path}")
        if verify_sha256:
            digest = hashlib.sha256(mp3_path.read_bytes()).hexdigest()
            if digest != item["mp3_sha256"]:
                raise ValueError(f"SHA-256 mismatch for {cid}: {digest} != {item['mp3_sha256']}")
        asset_by_id[cid] = item
        total_bytes += size
    return asset_by_id, total_bytes


def verify_geoze_sfx_assets(sfx_dir: Optional[Path] = None, *, verify_sha256: bool = True) -> Dict[str, Any]:
    """Verify all 70 `web/*.mp3` files, 48 outcome mappings, 6 world cues, and 8 room/NPC cues."""
    base = Path(sfx_dir) if sfx_dir is not None else SFX_ASSETS_DIR
    manifest = load_geoze_sfx_manifest(base / "manifest.json")
    asset_by_id, total_bytes = _verify_mp3_files(base, manifest["assets"], verify_sha256)
    events = manifest["events"]
    audible_events, silent_events = 0, 0
    for ev_num in range(1, 49):
        entry = events.get(str(ev_num))
        if not isinstance(entry, dict):
            raise ValueError(f"Missing event {ev_num} in manifest")
        cue = entry.get("cue")
        if cue is None:
            silent_events += 1
            if ev_num not in SILENT_EVENT_IDS:
                raise ValueError(f"Unexpected silent event {ev_num}")
        elif cue not in asset_by_id:
            raise ValueError(f"Event {ev_num} references unknown cue {cue!r}")
        else:
            audible_events += 1
    for section, expected_keys in (
        ("world_events", tuple(str(i) for i in range(1, 7))),
        ("room_ambience", tuple(str(i) for i in range(8))),
        ("npc_cue", tuple(str(i) for i in range(8))),
    ):
        mapping = manifest.get(section, {})
        if tuple(sorted(mapping.keys(), key=int)) != expected_keys:
            raise ValueError(f"Manifest {section} key mismatch: {sorted(mapping.keys())}")
        if any(cue not in asset_by_id for cue in mapping.values()):
            raise ValueError(f"Manifest {section} references unknown cue")
    return {
        "asset_count": len(asset_by_id), "audible_events": audible_events, "silent_events": silent_events,
        "world_events": len(manifest["world_events"]), "room_ambience": len(manifest["room_ambience"]),
        "npc_cues": len(manifest["npc_cue"]), "total_mp3_bytes": total_bytes,
    }


def _select_overlay_cue(
    *,
    prev_state: Optional[Mapping[str, Any]],
    new_state: Mapping[str, Any],
    meta: Mapping[str, Any],
    primary_cue: Optional[str],
    overlays_map: Mapping[str, str],
    world_map: Mapping[str, str],
) -> Optional[str]:
    if not bool(meta.get("turn_consumed", False)) or int(meta.get("event", 0)) in SILENT_EVENT_IDS:
        return None

    world_ev = int(meta.get("world_event", 0))
    if 1 <= world_ev <= 6:
        wcue = world_map.get(str(world_ev))
        if wcue:
            return str(wcue)

    if int(meta.get("leveled_up", 0)) > 0:
        return str(overlays_map.get("leveled_up", "level_up"))

    if prev_state is None or int(meta.get("event", 0)) == GEOZE_EV_RESTARTED_ID:
        return None

    new_hp = int(new_state.get("hp", 0))
    prev_hp = int(prev_state.get("hp", new_hp))
    prev_hyd = int(prev_state.get("hydration", 0))
    new_hyd = int(new_state.get("hydration", 0))
    prev_nut = int(prev_state.get("nutrition", 0))
    new_nut = int(new_state.get("nutrition", 0))
    prev_bag = int(prev_state.get("food_bag", 0))
    new_bag = int(new_state.get("food_bag", 0))

    if new_hp > 0 and prev_hyd > LOW_VITAL_THRESHOLD >= new_hyd:
        return str(overlays_map.get("hydration_low_crossing", "hydration_warning"))
    if new_hp > 0 and prev_nut > LOW_VITAL_THRESHOLD >= new_nut:
        return str(overlays_map.get("nutrition_low_crossing", "hunger_warning"))
    if new_bag > prev_bag and primary_cue not in _DEDICATED_FOOD_CUES:
        return str(overlays_map.get("food_bag_increase", "food_found"))
    if new_hp > prev_hp and primary_cue not in _DEDICATED_HEAL_CUES:
        return str(overlays_map.get("positive_hp_delta", "health_gain"))
    if 0 < new_hp < prev_hp and primary_cue not in _DEDICATED_HIT_CUES:
        return str(overlays_map.get("negative_hp_delta", "health_loss"))
    return None


def _did_enter_room(
    event_id: int, new_hp: int, new_room: int,
    prev_state: Optional[Mapping[str, Any]], meta: Mapping[str, Any],
) -> bool:
    if event_id in SILENT_EVENT_IDS or new_hp <= 0:
        return False
    if event_id == GEOZE_EV_RESTARTED_ID:
        return True
    if prev_state is not None:
        return int(prev_state.get("room", new_room)) != new_room
    return bool(meta.get("turn_consumed", False))


def resolve_committed_turn_cues(
    *,
    receipt_key: str,
    turn_version: int,
    prev_state: Optional[Mapping[str, Any]],
    new_state: Optional[Mapping[str, Any]],
    meta: Optional[Mapping[str, Any]],
    ambience_enabled: bool = False,
    manifest: Optional[Mapping[str, Any]] = None,
) -> GeozeCuePlan:
    """Resolve at most 1 primary cue, optional room-entry NPC cue, and <= 1 overlay cue."""
    if not receipt_key or not new_state or not meta:
        return GeozeCuePlan(str(receipt_key or ""), int(turn_version or 0), 0, "NONE", None, None, None, None, True)
    mf = manifest or load_geoze_sfx_manifest()
    event_id = int(meta.get("event", 0))
    ev_entry = mf.get("events", {}).get(str(event_id), {})
    event_symbol = str(ev_entry.get("symbol", f"GEOZE_EV_{event_id}"))
    raw_primary = ev_entry.get("cue")
    primary_cue = str(raw_primary) if (raw_primary and raw_primary not in RESERVED_CANDIDATE_CUES) else None
    new_room, new_hp = int(new_state.get("room", 0)), int(new_state.get("hp", 0))
    raw_npc = mf.get("npc_cue", {}).get(str(new_room)) if _did_enter_room(event_id, new_hp, new_room, prev_state, meta) else None
    npc_cue = str(raw_npc) if raw_npc else None
    overlay_cue = _select_overlay_cue(
        prev_state=prev_state, new_state=new_state, meta=meta, primary_cue=primary_cue,
        overlays_map=mf.get("overlays", {}), world_map=mf.get("world_events", {}),
    )
    if overlay_cue in RESERVED_CANDIDATE_CUES:
        overlay_cue = None
    pause_ambience = new_hp <= 0 or bool(new_state.get("hidden", False)) or str(new_state.get("mode", "awake")) == "tun"
    ambience_cue = (str(mf.get("room_ambience", {}).get(str(new_room), "")) or None) if ambience_enabled else None
    return GeozeCuePlan(
        str(receipt_key), int(turn_version), event_id, event_symbol,
        primary_cue, npc_cue, overlay_cue, ambience_cue, pause_ambience,
    )
