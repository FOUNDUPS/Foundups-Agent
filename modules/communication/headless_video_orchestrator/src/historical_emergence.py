# -*- coding: utf-8 -*-
"""Declarative historical livestream sequence reconciler & 1/day digestion planner (S05-LAB).

Reuses `probe_media_artifact`, `extract_verbatim_cues_from_video_index`, `check_duplicate_delivery`,
`archive_discovery.find_clip_reviews`, and `ScheduleTracker.preview_copy()` (WSP 62 / WSP 84 / WSP 97).
Zero hardcoded channel IDs in logic; non-public recordings fail closed; missing media bytes never
fabricate audiovisual inspection.
"""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Optional, Sequence

from .antifafm_staging import check_duplicate_delivery
from .media_signal_audit import probe_media_artifact
from .video_lab_bridge import extract_verbatim_cues_from_video_index

_VIDEO_ID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def parse_timestamp_to_seconds(ts: object) -> Optional[float]:
    """Parse 'M:SS' or 'H:MM:SS' timestamp string to seconds."""
    raw = str(ts or "").strip()
    if not re.fullmatch(r"\d{1,2}:\d{2}(?::\d{2})?", raw):
        return None
    parts = [int(p) for p in raw.split(":")]
    if len(parts) == 2:
        return float(parts[0] * 60 + parts[1])
    return float(parts[0] * 3600 + parts[1] * 60 + parts[2])


def format_chapter_timestamp(seconds: float) -> str:
    """Format non-negative seconds as YouTube chapter timestamp ('M:SS' or 'H:MM:SS')."""
    total = max(0, int(round(float(seconds))))
    hrs, rem = divmod(total, 3600)
    mins, secs = divmod(rem, 60)
    return f"{hrs}:{mins:02d}:{secs:02d}" if hrs > 0 else f"{mins}:{secs:02d}"


def resolve_sequence_channel_id(
    manifest: Mapping[str, Any],
    *,
    env: Optional[Mapping[str, str]] = None,
) -> str:
    """Resolve channel_id declaratively from env or youtube_channel_registry."""
    env_map = os.environ if env is None else env
    env_key = str(manifest.get("channel_id_env") or "").strip()
    if env_key and str(env_map.get(env_key) or "").strip():
        return str(env_map[env_key]).strip()
    explicit = str(manifest.get("channel_id") or "").strip()
    if explicit:
        return explicit
    ch_key = str(manifest.get("channel_key") or "").strip().lower()
    if ch_key:
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import (
                get_channel_by_key,
            )
            entry = get_channel_by_key(ch_key) or {}
            if entry.get("id"):
                return str(entry["id"]).strip()
        except Exception:
            pass
    raise ValueError(f"Unable to resolve channel_id for historical sequence {ch_key!r}")


def validate_historical_sequence_manifest(manifest: Mapping[str, Any]) -> dict[str, Any]:
    """Validate `historical_sequence.v1` and fail closed on non-public recordings."""
    if not isinstance(manifest, Mapping) or manifest.get("schema") != "historical_sequence.v1":
        raise ValueError("Historical manifest must carry schema='historical_sequence.v1'")
    seq_id = str(manifest.get("sequence_id") or "").strip()
    ch_key = str(manifest.get("channel_key") or "").strip().lower()
    if not seq_id or not _SLUG_RE.fullmatch(ch_key):
        raise ValueError("sequence_id and valid lowercase channel_key are required")
    recordings = manifest.get("recordings")
    if not isinstance(recordings, Sequence) or not recordings:
        raise ValueError("recordings must be a non-empty sequence")

    seen_ids: set[str] = set()
    admitted: list[dict[str, Any]] = []
    for idx, rec in enumerate(recordings, start=1):
        if not isinstance(rec, Mapping):
            raise ValueError(f"Recording #{idx} must be a mapping")
        vid = str(rec.get("video_id") or "").strip()
        if not _VIDEO_ID_RE.fullmatch(vid) or vid in seen_ids:
            raise ValueError(f"Invalid or duplicate recording video_id: {vid!r}")
        vis = str(rec.get("visibility") or "").strip().lower()
        if vis != "public":
            raise PermissionError(f"Non-public recording {vid!r} (visibility={vis!r}) excluded fail-closed")
        seen_ids.add(vid)
        admitted.append(
            {
                "video_id": vid,
                "priority_rank": int(rec.get("priority_rank", idx)),
                "title": str(rec.get("title") or "").strip(),
                "published_at": str(rec.get("published_at") or "").strip(),
                "actual_start": str(rec.get("actual_start") or "").strip() or None,
                "duration_sec": int(rec.get("duration_sec") or 0),
                "audio_rights_check_required": bool(rec.get("audio_rights_check_required", False)),
                "index_only_preserve_public_copy": bool(rec.get("index_only_preserve_public_copy", True)),
            }
        )
    admitted.sort(key=lambda r: (r["priority_rank"], r["published_at"], r["video_id"]))
    return {
        "sequence_id": seq_id,
        "channel_key": ch_key,
        "excluded_non_public_count": int(manifest.get("excluded_non_public_count", 0)),
        "recordings": admitted,
    }


def reconcile_historical_sequence_inventory(
    manifest: Mapping[str, Any],
    *,
    video_cache_dir: str | Path = "memory/video_cache",
    video_index_root: str | Path = "memory/video_index",
    ready_to_schedule_dir: Optional[str | Path] = None,
    env: Optional[Mapping[str, str]] = None,
) -> dict[str, Any]:
    """Audit historical recordings across PC video_cache, video_index, clip reviews, and staged cuts.

    Raw multi-hour editing happens on PC (`memory/video_cache/<video_id>.mp4`); only bounded
    pre-trimmed packages (`<=45 MB`) and finished cuts go to Drive `Remix Intake`.
    """
    validated = validate_historical_sequence_manifest(manifest)
    ch_key = validated["channel_key"]
    channel_id = resolve_sequence_channel_id(manifest, env=env)
    cache_root = Path(video_cache_dir)
    idx_root = Path(video_index_root)
    db_path = idx_root / "metadata.sqlite3"

    staged_by_source: dict[str, list[dict[str, Any]]] = {}
    if ready_to_schedule_dir is not None and Path(ready_to_schedule_dir).is_dir():
        for prov_file in sorted(Path(ready_to_schedule_dir).rglob("*.provenance.json")):
            try:
                pdata = json.loads(prov_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(pdata, Mapping):
                continue
            for seg in (pdata.get("segments") or ()):
                src_vid = str((seg or {}).get("source_video_id") or pdata.get("source_video_id") or "").strip()
                if _VIDEO_ID_RE.fullmatch(src_vid):
                    staged_by_source.setdefault(src_vid, []).append(
                        {
                            "job_id": pdata.get("job_id"),
                            "output_video_sha256": pdata.get("output_video_sha256"),
                            "publish_eligible": pdata.get("publish_eligible") is True,
                        }
                    )

    clip_reviews_by_vid: dict[str, list[dict[str, Any]]] = {}
    if db_path.is_file():
        try:
            from modules.ai_intelligence.video_indexer.src.archive_discovery import find_clip_reviews

            all_vids = [r["video_id"] for r in validated["recordings"]]
            for rev in find_clip_reviews(channel_id=channel_id, db_path=db_path, video_ids=all_vids):
                clip_reviews_by_vid.setdefault(rev["video_id"], []).append(rev)
        except Exception:
            pass

    items: list[dict[str, Any]] = []
    pending_ask_ids: list[str] = []
    pending_pc_download_ids: list[str] = []

    for rec in validated["recordings"]:
        vid = rec["video_id"]
        pc_mp4 = cache_root / f"{vid}.mp4"
        pc_present = pc_mp4.is_file() and pc_mp4.stat().st_size > 0
        pc_sha256 = None
        pc_duration_sec = None
        if pc_present:
            probe = probe_media_artifact(pc_mp4)
            pc_sha256 = probe["sha256"]
            pc_duration_sec = probe["container_duration_sec"]
        else:
            pending_pc_download_ids.append(vid)

        idx_file = idx_root / ch_key / f"{vid}.json"
        ask_indexed = False
        ask_segments_count = 0
        verbatim_segments_count = 0
        if idx_file.is_file():
            try:
                idata = json.loads(idx_file.read_text(encoding="utf-8"))
                prov = ((idata.get("metadata") or {}).get("provenance") or {})
                ask_indexed = prov.get("provider") == "youtube_studio_ask"
                raw_ans = (idata.get("gemini_summary") or {}).get("ask_response")
                if isinstance(raw_ans, str) and raw_ans.strip().startswith("{"):
                    parsed_ans = json.loads(raw_ans)
                    ask_segments_count = len(parsed_ans.get("segments") or ())
                elif isinstance(idata.get("segments"), list):
                    ask_segments_count = len(idata["segments"])
                verbatim_segments_count = len(((idata.get("audio") or {}).get("segments")) or ())
            except (OSError, ValueError):
                pass
        if not ask_indexed:
            pending_ask_ids.append(vid)

        staged_cuts = staged_by_source.get(vid, [])
        if staged_cuts:
            av_status = "VERIFIED_CUTS_STAGED"
        elif pc_present:
            av_status = "PC_SOURCE_READY_FOR_INSPECTION_AND_CUTTING"
        elif ask_indexed:
            av_status = "ASK_INDEXED_AWAITING_PC_BYTES"
        else:
            av_status = "UNINSPECTED_AWAITING_ASK_INDEX_AND_PC_BYTES"

        items.append(
            {
                **rec,
                "channel_id": channel_id,
                "pc_cache_present": pc_present,
                "pc_cache_path": str(pc_mp4) if pc_present else None,
                "pc_cache_sha256": pc_sha256,
                "pc_probed_duration_sec": pc_duration_sec,
                "ingest_surface": "pc_video_cache_first_via_studio_or_takeout",
                "drive_role": "trimmed_packages_and_final_cuts_only_le_45mb",
                "ask_studio_indexed": ask_indexed,
                "ask_segments_count": ask_segments_count,
                "verbatim_audio_segments_count": verbatim_segments_count,
                "editorial_clip_reviews_count": len(clip_reviews_by_vid.get(vid, ())),
                "staged_cuts_count": len(staged_cuts),
                "audiovisual_inspection_status": av_status,
            }
        )

    return {
        "sequence_id": validated["sequence_id"],
        "channel_key": ch_key,
        "channel_id": channel_id,
        "total_admitted_public": len(items),
        "excluded_non_public_count": validated["excluded_non_public_count"],
        "pending_ask_index_video_ids": pending_ask_ids,
        "pending_pc_cache_video_ids": pending_pc_download_ids,
        "next_priority_recording": items[0]["video_id"] if items else None,
        "recordings": items,
    }


def build_digestion_candidates_from_index(
    index_json: Mapping[str, Any],
    *,
    source_video_id: str,
    total_duration_sec: float,
    short_target_sec: float = 60.0,
    short_max_sec: float = 175.0,
    longform_min_sec: float = 300.0,
    longform_max_sec: float = 900.0,
) -> dict[str, Any]:
    """Derive 9:16 Short candidate windows and a 0:00-chaptered 16:9 multi-act Long-Form digest brief."""
    if not _VIDEO_ID_RE.fullmatch(str(source_video_id or "")):
        raise ValueError(f"Invalid source_video_id: {source_video_id!r}")
    if total_duration_sec <= 0:
        raise ValueError("total_duration_sec must be positive")

    raw_segments: list[Mapping[str, Any]] = []
    raw_ans = ((index_json.get("gemini_summary") or {}).get("ask_response")) if isinstance(index_json, Mapping) else None
    if isinstance(raw_ans, str) and raw_ans.strip().startswith("{"):
        try:
            parsed = json.loads(raw_ans)
            if isinstance(parsed.get("segments"), list):
                raw_segments = [s for s in parsed["segments"] if isinstance(s, Mapping)]
        except ValueError:
            raw_segments = []
    if not raw_segments and isinstance(index_json.get("segments"), list):
        raw_segments = [s for s in index_json["segments"] if isinstance(s, Mapping)]

    timed: list[tuple[float, str, str]] = []
    for seg in raw_segments:
        sec = seg.get("start") if isinstance(seg.get("start"), (int, float)) else parse_timestamp_to_seconds(seg.get("time"))
        if sec is None or sec < 0 or sec >= total_duration_sec:
            continue
        topic = str(seg.get("topic") or seg.get("summary") or "0102 Emergence Segment").strip()
        summary = str(seg.get("summary") or topic).strip()
        timed.append((float(sec), topic, summary))
    timed.sort(key=lambda r: r[0])

    short_briefs: list[dict[str, Any]] = []
    longform_acts: list[dict[str, Any]] = []
    longform_accum = 0.0
    chapter_lines: list[str] = []

    for idx, (start_s, topic, summary) in enumerate(timed):
        next_s = timed[idx + 1][0] if idx + 1 < len(timed) else float(total_duration_sec)
        natural_span = max(15.0, next_s - start_s)
        short_end = min(float(total_duration_sec), start_s + min(natural_span, short_target_sec, short_max_sec))
        if short_end - start_s >= 15.0:
            cues = extract_verbatim_cues_from_video_index(
                index_json, clip_start_sec=start_s, clip_end_sec=short_end
            )
            short_briefs.append(
                {
                    "format": "short_9x16",
                    "source_video_id": source_video_id,
                    "start_sec": round(start_s, 3),
                    "end_sec": round(short_end, 3),
                    "duration_sec": round(short_end - start_s, 3),
                    "topic": topic,
                    "editorial_note": summary,
                    "verbatim_cues_ready": bool(cues),
                    "verbatim_cue_count": len(cues),
                    "pointer_source_video_id": source_video_id,
                }
            )

        act_span = min(natural_span, max(60.0, longform_max_sec - longform_accum))
        if longform_accum < longform_max_sec and act_span >= 30.0:
            act_end = min(float(total_duration_sec), start_s + act_span)
            chapter_lines.append(f"{format_chapter_timestamp(longform_accum)} {topic[:80]}")
            longform_acts.append(
                {
                    "act_index": len(longform_acts) + 1,
                    "source_video_id": source_video_id,
                    "start_sec": round(start_s, 3),
                    "end_sec": round(act_end, 3),
                    "duration_sec": round(act_end - start_s, 3),
                    "topic": topic,
                }
            )
            longform_accum += act_end - start_s

    longform_brief = None
    if longform_acts and longform_accum >= min(longform_min_sec, total_duration_sec * 0.5):
        if chapter_lines and not chapter_lines[0].startswith("0:00 "):
            chapter_lines[0] = "0:00 " + chapter_lines[0].split(" ", 1)[-1]
        longform_brief = {
            "format": "longform_16x9",
            "source_video_id": source_video_id,
            "total_duration_sec": round(longform_accum, 3),
            "acts": longform_acts,
            "youtube_chapters": "\n".join(chapter_lines),
        }

    return {
        "source_video_id": source_video_id,
        "short_candidates": short_briefs,
        "longform_digest": longform_brief,
    }


def plan_daily_digestion_schedule(
    *,
    channel_id: str,
    candidates: Sequence[Mapping[str, Any]],
    channel_tz: str = "Asia/Tokyo",
    content_type: str = "short",
    max_per_day: int = 1,
    existing_sha256_set: Sequence[str] = (),
    tracker_storage_dir: Optional[str | Path] = None,
    reference_now: Optional[datetime] = None,
) -> dict[str, Any]:
    """Preview 1-video-a-day publication slots reusing ScheduleTracker.preview_copy() (dry-run only)."""
    if not re.fullmatch(r"UC[\w-]{22}", str(channel_id or ""), re.ASCII):
        raise ValueError(f"Invalid YouTube channel_id: {channel_id!r}")
    if max_per_day < 1 or max_per_day > 6:
        raise ValueError("max_per_day must be between 1 and 6")

    from modules.platform_integration.youtube_shorts_scheduler.src.peak_window import get_peak_slots_et
    from modules.platform_integration.youtube_shorts_scheduler.src.schedule_tracker import ScheduleTracker

    tracker = ScheduleTracker(
        channel_id,
        storage_dir=Path(tracker_storage_dir) if tracker_storage_dir else None,
        persist=True,
        content_type=content_type,
    )
    eff_tz = channel_tz
    for row in tracker.occupied_slots:
        if isinstance(row, Mapping) and row.get("timezone"):
            eff_tz = str(row["timezone"])
            break
    resumed = tracker.resume_calendar(eff_tz)
    preview = tracker.preview_copy()
    tracker.calendar_ready = False
    if not resumed:
        preview._inventory_qualified = True
        preview.bind_calendar_timezone(eff_tz)

    import pytz
    from datetime import timedelta
    et_tz = pytz.timezone("America/New_York")
    if reference_now is not None:
        ref_et = reference_now.astimezone(et_tz) if reference_now.tzinfo else et_tz.localize(reference_now)
        start_dt = ref_et + timedelta(days=1)
    else:
        start_dt = datetime.now(et_tz) + timedelta(days=1)
    end_dt = start_dt + timedelta(days=90)

    seen_shas = set(str(s).strip().lower() for s in existing_sha256_set if s)
    planned: list[dict[str, Any]] = []
    for idx_c, item in enumerate(candidates, start=1):
        sha = str(item.get("output_video_sha256") or "").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise ValueError(f"Candidate requires 64-hex output_video_sha256: {sha!r}")
        dedup = check_duplicate_delivery(sha, tuple(seen_shas))
        if not dedup["allow_upload"]:
            raise FileExistsError(f"Duplicate render SHA256 refused (no raw reposts): {sha}")
        seen_shas.add(sha)

        slot = preview.get_next_available_slot(
            get_peak_slots_et(channel_id),
            max_per_day=max_per_day,
            start_date=start_dt,
            end_date=end_dt,
            channel_tz=eff_tz,
        )
        if slot is None:
            raise RuntimeError("No available daily slot in 90-day horizon")
        date_str, time_str = slot
        vid_token = f"plan{idx_c:07d}"
        preview.occupied_slots.append(
            {"video_id": vid_token, "date": date_str, "time": time_str, "timezone": eff_tz}
        )
        preview.increment(date_str, vid_token)
        planned.append(
            {
                "job_id": item.get("job_id"),
                "format": item.get("format", content_type),
                "source_video_id": item.get("source_video_id"),
                "output_video_sha256": sha,
                "scheduled_date": date_str,
                "scheduled_time": time_str,
                "timezone": eff_tz,
                "dry_run": True,
            }
        )

    return {
        "channel_id": channel_id,
        "timezone": eff_tz,
        "max_per_day": max_per_day,
        "calendar_resumed": resumed,
        "planned_count": len(planned),
        "slots": planned,
    }


def get_priority_historical_unindexed_video_ids(
    channel_id: str,
    channel_key: str,
    *,
    index_root: str | Path = "memory/video_index",
    targets_path: str | Path = "memory/video_lab/historical_emergence_targets.json",
) -> list[str]:
    """Delegate to canonical `dae_vitals.get_priority_historical_unindexed_video_ids` owner (WSP 84)."""
    from modules.platform_integration.youtube_shorts_scheduler.src.dae_vitals import (
        get_priority_historical_unindexed_video_ids as _owner_lookup,
    )

    return _owner_lookup(
        channel_id,
        channel_key,
        index_root=Path(index_root),
        targets_path=Path(targets_path),
    )
