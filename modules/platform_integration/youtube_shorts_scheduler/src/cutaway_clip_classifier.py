# -*- coding: utf-8 -*-
"""Declarative Cutaway Clip Classifier, Schedule-Slot Reconciler & B-Roll Inventory (S10).

Identifies short horizontal building-block clips on ``/videos/upload`` (e.g. 19s cutaways
or members of YouTube Studio's ``"clips"`` playlist), prevents them from polluting
standalone Long-Form public schedules, and indexes them into
``memory/video_lab/cutaway_clips_inventory.json`` with ``fractal_mall_video_facets.v1``
for 0102 Video Lab mashups and ``012_architect`` Fractal Mall discovery.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import time
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set

from modules.ai_intelligence.pfmall_discovery.src.fractal_video_facets import (
    extract_fractal_mall_video_facets,
    parse_timestamp_seconds,
)
from modules.infrastructure.shared_utilities.runtime_artifact_safety import (
    runtime_operation_lock,
)

from .schedule_tracker import ScheduleTracker, TRACKER_DIR, channel_calendar_lock

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / "config" / "video_lab_feeder_policy.json"
CUTAWAY_INVENTORY_SCHEMA_VERSION = "cutaway_clips_inventory.v1"
DEFAULT_CUTAWAY_INVENTORY_PATH = REPO_ROOT / "memory" / "video_lab" / "cutaway_clips_inventory.json"
_VID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")


def load_cutaway_policy(
    policy: Optional[Mapping[str, Any]] = None,
    *,
    policy_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Load declarative ``cutaway_clips`` policy without hardcoded channel rules."""
    raw_pol: Dict[str, Any] = {}
    if isinstance(policy, Mapping):
        raw_pol = dict(policy)
    else:
        p = Path(policy_path) if policy_path is not None else DEFAULT_POLICY_PATH
        if p.is_file():
            loaded = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                raw_pol = loaded
    block = dict(raw_pol.get("cutaway_clips") or {}) if isinstance(raw_pol.get("cutaway_clips"), Mapping) else {}
    names = [str(n).strip() for n in (block.get("playlist_names") or ("clips", "Clips")) if str(n).strip()]
    if not names:
        names = ["clips", "Clips"]
    default_pl = str(block.get("default_playlist_name") or names[0]).strip() or "clips"
    inv_rel = str(block.get("inventory_path") or "memory/video_lab/cutaway_clips_inventory.json").strip()
    inv_path = Path(inv_rel) if Path(inv_rel).is_absolute() else (REPO_ROOT / inv_rel)
    return {
        "enabled": bool(block.get("enabled", True)),
        "min_standalone_upload_duration_sec": float(block.get("min_standalone_upload_duration_sec", 60.0)),
        "playlist_names": names,
        "default_playlist_name": default_pl,
        "create_playlist_if_missing": bool(block.get("create_playlist_if_missing", True)),
        "target_visibility": str(block.get("target_visibility") or "unlisted").strip().lower(),
        "exclude_from_public_schedule": bool(block.get("exclude_from_public_schedule", True)),
        "inventory_path": inv_path,
    }


def parse_studio_duration_seconds(raw: Any) -> Optional[float]:
    """Parse Studio badge ``"0:19"``, info ``"0:00 / 0:19"``, or float seconds."""
    return parse_timestamp_seconds(raw)


def classify_upload_asset_role(
    *,
    video_id: str,
    channel_key: str,
    channel_id: str = "",
    title: str = "",
    description: str = "",
    content_type: str = "upload",
    duration_sec: Optional[float] = None,
    playlists: Sequence[str] = (),
    visibility: str = "unlisted",
    index_doc: Optional[Mapping[str, Any]] = None,
    policy: Optional[Mapping[str, Any]] = None,
    catalog_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Classify whether a Studio upload is a reusable cutaway clip + compute Mall facets."""
    cut_pol = load_cutaway_policy(policy)
    min_dur = float(cut_pol["min_standalone_upload_duration_sec"])
    facets = extract_fractal_mall_video_facets(
        video_id=video_id,
        channel_key=channel_key,
        channel_id=channel_id,
        title=title,
        description=description,
        content_type=content_type,
        duration_sec=duration_sec,
        playlists=playlists,
        visibility=visibility,
        index_doc=index_doc,
        min_standalone_upload_duration_sec=min_dur,
        clips_playlist_names=cut_pol["playlist_names"],
        catalog_path=catalog_path,
    )
    eff_dur = facets["duration_sec"]
    reasons: List[str] = []
    if facets["in_clips_playlist"]:
        reasons.append("in_clips_playlist")
    if (content_type or "upload").strip().lower() == "upload" and eff_dur is not None and 0.0 < eff_dur < min_dur:
        reasons.append("duration_below_min_standalone_upload")
    if facets["asset_role"] == "cutaway_clip" and not reasons:
        reasons.append("ask_studio_cutaway_role")

    is_cutaway = bool(cut_pol["enabled"] and facets["asset_role"] == "cutaway_clip")
    return {
        "video_id": video_id,
        "channel_key": (channel_key or "").strip().lower(),
        "channel_id": channel_id,
        "is_cutaway_clip": is_cutaway,
        "asset_role": facets["asset_role"],
        "reasons": reasons,
        "duration_sec": eff_dur,
        "min_standalone_upload_duration_sec": min_dur,
        "target_playlist": cut_pol["default_playlist_name"],
        "target_visibility": cut_pol["target_visibility"],
        "exclude_from_public_schedule": bool(is_cutaway and cut_pol["exclude_from_public_schedule"]),
        "facets": facets,
    }


def reconcile_unscheduled_upload_slot(
    channel_id: str,
    video_id: str,
    *,
    storage_dir: Optional[str | Path] = None,
    clear_reservation: bool = True,
    lock_timeout_sec: float = 10.0,
) -> Dict[str, Any]:
    """Purge a cutaway clip's bogus slot from ``schedule_upload_<channel_id>.json``."""
    s_dir = Path(storage_dir) if storage_dir is not None else TRACKER_DIR
    tracker_path = s_dir / f"schedule_upload_{channel_id}.json"
    if not tracker_path.is_file():
        return {"removed": False, "removed_slots": [], "tracker_file": str(tracker_path)}

    deadline = time.monotonic() + max(0.05, float(lock_timeout_sec))
    while True:
        try:
            with channel_calendar_lock(channel_id, "upload"):
                tracker = ScheduleTracker(channel_id, storage_dir=s_dir, persist=True, content_type="upload")
                removed_slots = [dict(r) for r in tracker.occupied_slots if r.get("video_id") == video_id]
                in_video_ids = any(video_id in ids for ids in tracker.video_ids.values())
                in_reservations = bool(clear_reservation and video_id in tracker.reservations)

                if not removed_slots and not in_video_ids and not in_reservations:
                    return {"removed": False, "removed_slots": [], "tracker_file": str(tracker_path)}

                if tracker.occupied_slots:
                    kept_slots = [dict(r) for r in tracker.occupied_slots if r.get("video_id") != video_id]
                    tracker._set_occupied_slots(kept_slots)
                elif in_video_ids:
                    for day_k in list(tracker.video_ids.keys()):
                        ids = [v for v in tracker.video_ids[day_k] if v != video_id]
                        if ids:
                            tracker.video_ids[day_k] = ids
                            tracker.schedule[day_k] = len(ids)
                        else:
                            tracker.video_ids.pop(day_k, None)
                            tracker.schedule.pop(day_k, None)

                retained_res = dict(tracker._read_state().get("reservations") or {})
                if clear_reservation:
                    retained_res.pop(video_id, None)
                    tracker.reservations.pop(video_id, None)
                tracker._persist_state(retained_res)
                break
        except TimeoutError:
            if time.monotonic() >= deadline:
                raise
            time.sleep(0.25)

    return {
        "removed": True,
        "removed_slots": removed_slots,
        "cleared_reservation": in_reservations,
        "tracker_file": str(tracker_path),
    }


class CutawayClipsInventory:
    """Durable atomic JSON registry of 0102 reusable cutaway / ``"clips"`` building blocks."""

    def __init__(self, path: Optional[str | Path] = None) -> None:
        self.path = Path(path or DEFAULT_CUTAWAY_INVENTORY_PATH).resolve()
        self._lock_id = os.path.normcase(str(self.path))

    def _read_unlocked(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {"schema_version": CUTAWAY_INVENTORY_SCHEMA_VERSION, "updated_at": None, "clips": {}}
        data = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("schema_version") != CUTAWAY_INVENTORY_SCHEMA_VERSION or not isinstance(data.get("clips"), dict):
            raise ValueError(f"Invalid cutaway inventory schema at {self.path}")
        return data

    def _write_unlocked(self, state: Dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        state["updated_at"] = datetime.now(timezone.utc).isoformat()
        raw = (json.dumps(state, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
        tmp = self.path.with_suffix(f"{self.path.suffix}.tmp")
        with tmp.open("wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        tmp.replace(self.path)

    def upsert_clip(
        self,
        *,
        video_id: str,
        channel_key: str,
        channel_id: str,
        title: str,
        description: str = "",
        duration_sec: Optional[float] = None,
        filename: str = "",
        playlists: Sequence[str] = ("clips",),
        visibility: str = "unlisted",
        previous_visibility: Optional[str] = None,
        facets: Optional[Mapping[str, Any]] = None,
        studio_persisted_readback: bool = False,
        rights_state: str = "RIGHTS_VERIFIED",
    ) -> Dict[str, Any]:
        if not _VID_RE.fullmatch(str(video_id or "")):
            raise ValueError(f"Invalid YouTube video_id: {video_id!r}")
        ck = str(channel_key or "").strip().lower()
        comp_facets = dict(facets) if isinstance(facets, Mapping) else extract_fractal_mall_video_facets(
            video_id=video_id,
            channel_key=ck,
            channel_id=channel_id,
            title=title,
            description=description,
            content_type="upload",
            duration_sec=duration_sec,
            playlists=playlists,
            visibility=visibility,
            rights_state=rights_state,
        )
        now_iso = datetime.now(timezone.utc).isoformat()
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            state = self._read_unlocked()
            existing = dict(state["clips"].get(video_id) or {})
            record = {
                "video_id": video_id,
                "channel_key": ck,
                "channel_id": channel_id,
                "title": title,
                "description": description,
                "filename": filename or existing.get("filename") or "",
                "duration_sec": comp_facets.get("duration_sec") if duration_sec is None else round(float(duration_sec), 3),
                "playlists": list(dict.fromkeys([str(p).strip() for p in playlists if str(p).strip()])),
                "visibility": str(visibility or "unlisted").strip().lower(),
                "previous_visibility": previous_visibility or existing.get("previous_visibility"),
                "visibility_scope": "principal_only",
                "asset_role": "cutaway_clip",
                "rights_state": rights_state,
                "studio_persisted_readback": bool(studio_persisted_readback),
                "studio_edit_url": f"https://studio.youtube.com/video/{video_id}/edit",
                "watch_url": f"https://www.youtube.com/watch?v={video_id}",
                "facets": comp_facets,
                "first_registered_at": existing.get("first_registered_at") or now_iso,
                "updated_at": now_iso,
            }
            state["clips"][video_id] = record
            self._write_unlocked(state)
            return record

    def get_clip(self, video_id: str) -> Optional[Dict[str, Any]]:
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            rec = self._read_unlocked()["clips"].get(str(video_id or ""))
            return dict(rec) if isinstance(rec, dict) else None

    def is_cutaway_clip(self, video_id: str) -> bool:
        return self.get_clip(video_id) is not None

    def cutaway_video_ids(self, channel_key: Optional[str] = None) -> Set[str]:
        norm_ck = str(channel_key).strip().lower() if channel_key else None
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            clips = self._read_unlocked()["clips"]
            return {
                vid for vid, rec in clips.items()
                if isinstance(rec, dict) and (norm_ck is None or str(rec.get("channel_key") or "").lower() == norm_ck)
            }

    def list_clips(
        self,
        *,
        channel_key: Optional[str] = None,
        visual_tag: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        norm_ck = str(channel_key).strip().lower() if channel_key else None
        needle = str(visual_tag).strip().lower() if visual_tag else None
        out: List[Dict[str, Any]] = []
        with runtime_operation_lock(self._lock_id, timeout_seconds=5):
            for vid, rec in sorted(self._read_unlocked()["clips"].items()):
                if not isinstance(rec, dict):
                    continue
                if norm_ck and str(rec.get("channel_key") or "").lower() != norm_ck:
                    continue
                if needle:
                    kws = [str(k).lower() for k in ((rec.get("facets") or {}).get("search_keywords") or ())]
                    blob = " ".join([str(rec.get("title") or "").lower(), *kws])
                    if needle not in blob:
                        continue
                out.append(dict(rec))
        return out

    def select_cutaway_media_paths(
        self,
        *,
        video_cache_dir: Optional[str | Path] = None,
        topic_hints: Sequence[str] = (),
        max_clips: int = 3,
    ) -> List[Path]:
        """Return rights-verified local PC MP4 paths of cutaway clips matching ``topic_hints``."""
        cache_dir = Path(video_cache_dir) if video_cache_dir is not None else (REPO_ROOT / "memory" / "video_cache")
        hints = [str(h).strip().lower() for h in topic_hints if str(h).strip()]
        scored: List[tuple[int, str, Path]] = []
        for rec in self.list_clips():
            if rec.get("rights_state") != "RIGHTS_VERIFIED":
                continue
            vid = str(rec.get("video_id") or "")
            mp4 = cache_dir / f"{vid}.mp4"
            if not mp4.is_file() or mp4.stat().st_size <= 0:
                continue
            kws = [str(k).lower() for k in ((rec.get("facets") or {}).get("search_keywords") or ())]
            blob = " ".join([str(rec.get("title") or "").lower(), str(rec.get("description") or "").lower(), *kws])
            hits = sum(1 for h in hints if h in blob)
            scored.append((-hits, vid, mp4))
        scored.sort()
        return [item[2] for item in scored[: max(0, int(max_clips))]]
