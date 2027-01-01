# -*- coding: utf-8 -*-
"""Video Lab input contract, declarative channel profile resolver, and lease/STOP guards (S02-LAB).

Strictly <=500 lines per WSP 62. Declarative channel profile resolution; re-exports R11 S20 QA/variant
helpers, editorial short assembler (S03-LAB), and multi-act story stitcher (S04-LAB).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping, Optional, Sequence

from .antifafm_staging import check_duplicate_delivery
from .media_signal_audit import (
    extract_24fps_audio_telemetry,
    parse_embedded_srt,
    probe_media_artifact,
    run_media_cmd,
    sha256_file,
)
from .r11_short_qa_and_variant_prep import (
    R11_NAMED_CHANNEL_PRIORITY,
    fit_verbatim_caption_lines,
    inspect_panel_black_flashes_and_source_freezes,
    plan_r11_channel_variants_and_shorts,
    resolve_r11_audio_bed_policy,
)
from .video_lab_assembler import (
    EditorialSegmentSpec,
    EndCardSpec,
    FORBIDDEN_CAPTION_SOURCES,
    VerbatimCaptionCue,
    assemble_editorial_short,
    stitch_multi_act_story,
)

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_JOB_ID_RE = re.compile(r"^\d{8}__[a-z0-9_-]+__[a-z0-9_-]+__[0-9a-f]{12}$")


def resolve_declarative_channel_profile(
    channel_key: str,
    *,
    profiles_config: Mapping[str, Any],
    env: Optional[Mapping[str, str]] = None,
    registry_channels: Optional[Sequence[Mapping[str, Any]]] = None,
    require_channel_id: bool = False,
) -> dict[str, Any]:
    """Resolve channel or Brand-subchannel editorial profile strictly from declarative config + env/registry."""
    key = str(channel_key or "").strip().lower()
    if not _SLUG_RE.fullmatch(key):
        raise ValueError(f"Invalid channel_key: {channel_key!r}")
    channels_map = profiles_config.get("channels") if isinstance(profiles_config, Mapping) else None
    if not isinstance(channels_map, Mapping) or key not in channels_map:
        raise KeyError(f"Channel {key!r} not declared in profiles_config")
    raw = channels_map[key]
    if not isinstance(raw, Mapping):
        raise ValueError(f"Declarative profile for {key!r} must be a mapping")

    env_map = os.environ if env is None else env
    id_env_name = str(raw.get("channel_id_env") or "").strip()
    resolved_id = str(env_map.get(id_env_name, "")).strip() if id_env_name else ""
    if not resolved_id and registry_channels:
        for entry in registry_channels:
            if isinstance(entry, Mapping) and str(entry.get("key", "")).strip().lower() == key:
                resolved_id = str(entry.get("id") or "").strip()
                break
    if not resolved_id:
        resolved_id = str(raw.get("channel_id") or "").strip()
    if require_channel_id and not resolved_id:
        raise ValueError(f"Missing resolved channel_id for {key!r} (env={id_env_name!r})")

    parent_account_key = str(raw.get("parent_account_key") or key).strip().lower()
    safe_zone = raw.get("shorts_safe_zone") or {}
    return {
        "channel_key": key,
        "parent_account_key": parent_account_key,
        "is_brand_subchannel": parent_account_key != key,
        "channel_id": resolved_id or None,
        "channel_id_env": id_env_name or None,
        "handle": str(raw.get("handle") or "").strip() or None,
        "oauth_set_env": str(raw.get("oauth_set_env") or "").strip() or None,
        "editorial_style": str(raw.get("editorial_style") or "editorial_story").strip(),
        "default_pointer_channel_key": str(raw.get("default_pointer_channel_key") or "").strip().lower() or None,
        "shorts_safe_zone": {
            "max_text_right_x": int(safe_zone.get("max_text_right_x", 888)),
            "max_caption_bottom_y": int(safe_zone.get("max_caption_bottom_y", 1460)),
        },
    }


def check_stop_and_lease(
    *,
    stop_file_path: Optional[str | Path] = None,
    lease_owner: str,
    lease_expires_at: str,
    now_utc: Optional[datetime] = None,
) -> dict[str, Any]:
    """Fail-closed STOP check and WSP 91 §3.0 finite worker lease validation."""
    if stop_file_path is not None and Path(stop_file_path).exists():
        raise PermissionError(f"Video Lab STOP active at {stop_file_path}")
    owner = str(lease_owner or "").strip()
    if not owner:
        raise ValueError("lease_owner is required")
    try:
        exp_dt = datetime.fromisoformat(str(lease_expires_at).replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid ISO-8601 lease_expires_at: {lease_expires_at!r}") from exc
    if exp_dt.tzinfo is None:
        raise ValueError("lease_expires_at must include explicit UTC/timezone offset")
    ref_now = now_utc or datetime.now(timezone.utc)
    if exp_dt <= ref_now:
        raise PermissionError(f"Worker lease expired at {lease_expires_at} for {owner}")
    return {"lease_owner": owner, "lease_expires_at": exp_dt.isoformat(), "stop_checked": True}


def validate_video_lab_job_manifest(
    envelope: Mapping[str, Any],
    *,
    stop_file_path: Optional[str | Path] = None,
    now_utc: Optional[datetime] = None,
) -> dict[str, Any]:
    """Validate canonical WSP_99 0102_m2m_v1 task envelope wrapping video_lab_job.v1 payload."""
    if not isinstance(envelope, Mapping) or envelope.get("schema") != "0102_m2m_v1":
        raise ValueError("Outer envelope must carry canonical WSP_99 schema='0102_m2m_v1'")
    job = envelope.get("job")
    if not isinstance(job, Mapping) or job.get("media_schema") != "video_lab_job.v1":
        raise ValueError("Envelope job must carry media_schema='video_lab_job.v1'")

    job_id = str(job.get("job_id") or "").strip()
    if not _JOB_ID_RE.fullmatch(job_id):
        raise ValueError(f"job_id must match YYYYMMDD__channel__slug__sha12: {job_id!r}")
    edit_rev = job.get("edit_revision")
    if isinstance(edit_rev, bool) or not isinstance(edit_rev, int) or edit_rev < 1:
        raise ValueError("edit_revision must be a positive integer")

    source = job.get("source")
    if not isinstance(source, Mapping):
        raise PermissionError("source mapping is required before Video Lab admission")
    rights_state = str(source.get("rights_state") or "RIGHTS_VERIFIED").strip().upper()
    if rights_state == "RIGHTS_VERIFIED":
        if source.get("rights_verified") is not True:
            raise PermissionError("Source rights_verified=True is required when rights_state='RIGHTS_VERIFIED'")
    elif rights_state == "RIGHTS_PENDING_OFFLINE_REVIEW_ONLY":
        if source.get("rights_verified") is not False:
            raise PermissionError("Pending-rights offline review requires explicit rights_verified=False")
    else:
        raise PermissionError(f"Unsupported or rejected source rights_state: {rights_state!r}")
    src_sha = str(source.get("sha256") or "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", src_sha) or not job_id.endswith(f"__{src_sha[:12]}"):
        raise ValueError("job_id suffix must bind to first 12 hex chars of source.sha256")
    if not str(source.get("audio_rights_basis") or "").strip():
        raise PermissionError("source.audio_rights_basis is required")
    if not str(source.get("recording_date_label") or "").strip() or not str(source.get("verified_published_at") or "").strip():
        raise ValueError("source must separate recording_date_label and verified_published_at")

    caption_source = str(job.get("caption_provenance_source") or "").strip().lower()
    if caption_source in FORBIDDEN_CAPTION_SOURCES:
        raise ValueError(f"Non-verbatim or missing caption_provenance_source refused: {caption_source!r}")

    disclosures = job.get("disclosures")
    if not isinstance(disclosures, Mapping):
        raise ValueError("disclosures mapping is required")
    if not isinstance(disclosures.get("made_for_kids"), bool):
        raise ValueError("disclosures.made_for_kids must be an explicit bool (never defaulted)")
    if not isinstance(disclosures.get("contains_synthetic_media"), bool):
        raise ValueError("disclosures.contains_synthetic_media must be an explicit bool (never defaulted)")

    safety = job.get("safety") if isinstance(job.get("safety"), Mapping) else {}
    lease_info = check_stop_and_lease(
        stop_file_path=stop_file_path,
        lease_owner=str(safety.get("lease_owner") or ""),
        lease_expires_at=str(safety.get("lease_expires_at") or ""),
        now_utc=now_utc,
    )
    return {
        "admitted": True,
        "job_id": job_id,
        "edit_revision": edit_rev,
        "source_sha256": src_sha,
        "rights_state": rights_state,
        "publish_eligible": False,
        "lease": lease_info,
    }


def stage_incoming_job_package(
    *,
    source_path: str | Path,
    package_root_dir: str | Path,
    date_yyyymmdd: str,
    channel_key: str,
    project_slug: str,
    start_sec: float,
    end_sec: float,
    srt_text: str,
    caption_provenance_source: str,
    rights_verified: bool,
    audio_rights_basis: str,
    recording_date_label: str,
    verified_published_at: str,
    made_for_kids: bool,
    contains_synthetic_media: bool,
    lease_owner: str,
    lease_expires_at: str,
    rights_state: str = "RIGHTS_VERIFIED",
    source_video_id: Optional[str] = None,
    handle_sec: float = 5.0,
    max_clip_bytes: int = 45 * 1024 * 1024,
    edit_revision: int = 1,
    existing_sha256_set: Sequence[str] = (),
    stop_file_path: Optional[str | Path] = None,
    now_utc: Optional[datetime] = None,
) -> dict[str, Any]:
    """Package immutable pre-trimmed source clip, synced_cues.srt, 24fps audio_telemetry.json, and manifest.json."""
    if not re.fullmatch(r"\d{8}", str(date_yyyymmdd)):
        raise ValueError("date_yyyymmdd must be YYYYMMDD")
    ch_slug = str(channel_key).strip().lower()
    proj_slug = str(project_slug).strip().lower()
    if not (_SLUG_RE.fullmatch(ch_slug) and _SLUG_RE.fullmatch(proj_slug)):
        raise ValueError("channel_key and project_slug must be lowercase slugs")
    if end_sec <= start_sec or handle_sec < 0:
        raise ValueError("Invalid trim/handle bounds")

    src_file = Path(source_path).resolve()
    src_probe = probe_media_artifact(src_file)
    orig_sha = src_probe["sha256"]
    dedup = check_duplicate_delivery(orig_sha, existing_sha256_set)
    if not dedup["allow_upload"]:
        raise FileExistsError(f"Duplicate source SHA256 refused: {orig_sha}")

    job_id = f"{date_yyyymmdd}__{ch_slug}__{proj_slug}__{orig_sha[:12]}"
    envelope = {
        "schema": "0102_m2m_v1",
        "ROLE": "worker",
        "ORIGIN": "internal_handoff",
        "T": "YT-VIDEO-LAB-20261224",
        "job": {
            "media_schema": "video_lab_job.v1",
            "job_id": job_id,
            "edit_revision": edit_revision,
            "target_channel_key": ch_slug,
            "caption_provenance_source": caption_provenance_source,
            "source": {
                "source_video_id": source_video_id,
                "sha256": orig_sha,
                "rights_state": rights_state,
                "rights_verified": rights_verified,
                "audio_rights_basis": audio_rights_basis,
                "recording_date_label": recording_date_label,
                "verified_published_at": verified_published_at,
                "requested_window_sec": [round(start_sec, 3), round(end_sec, 3)],
                "pilot_handle_sec": round(handle_sec, 3),
                "pilot_max_clip_bytes": int(max_clip_bytes),
            },
            "publish_eligible": False,
            "release_hold_reasons": (
                ["rights_pending_offline_review_only", "independent_non_author_av_review_pending"]
                if str(rights_state).strip().upper() != "RIGHTS_VERIFIED"
                else ["independent_non_author_av_review_pending"]
            ),
            "disclosures": {
                "made_for_kids": made_for_kids,
                "contains_synthetic_media": contains_synthetic_media,
            },
            "safety": {"lease_owner": lease_owner, "lease_expires_at": lease_expires_at},
        },
    }
    validate_video_lab_job_manifest(envelope, stop_file_path=stop_file_path, now_utc=now_utc)

    pkg_dir = Path(package_root_dir).resolve() / job_id
    if pkg_dir.exists():
        raise FileExistsError(f"Immutable job directory already exists: {pkg_dir}")
    pkg_dir.mkdir(parents=True, exist_ok=False)

    dur_limit = float((src_probe.get("video") or {}).get("duration_sec") or src_probe["container_duration_sec"])
    trim_start = max(0.0, round(start_sec - handle_sec, 3))
    trim_end = min(dur_limit, round(end_sec + handle_sec, 3))
    if (trim_end - trim_start) >= 180.0:
        raise ValueError("Pre-trimmed Short candidate window must stay strictly < 180.0s")

    clip_out = pkg_dir / "source_clip.mp4"
    run_media_cmd(
        [
            "ffmpeg", "-nostdin", "-y", "-hide_banner", "-loglevel", "error", "-protocol_whitelist", "file,pipe",
            "-ss", f"{trim_start:.3f}", "-to", f"{trim_end:.3f}", "-i", str(src_file),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(clip_out),
        ],
        timeout=120,
    )
    clip_probe = probe_media_artifact(clip_out)
    if clip_probe["size_bytes"] > max_clip_bytes:
        raise ValueError(f"Pre-trimmed clip {clip_probe['size_bytes']}B exceeds pilot bound {max_clip_bytes}B")
    if sha256_file(src_file) != orig_sha:
        raise RuntimeError("Original source file mutated unexpectedly")

    parsed_srt = parse_embedded_srt(srt_text, max_audio_duration_sec=clip_probe["container_duration_sec"] + 0.5)
    if parsed_srt["positive_lyric_cue_count"] < 1:
        raise ValueError("synced_cues.srt requires at least one positive-duration verbatim cue")
    (pkg_dir / "synced_cues.srt").write_text(srt_text.strip() + "\n", encoding="utf-8")

    telemetry = extract_24fps_audio_telemetry(clip_out, fps=24)
    (pkg_dir / "audio_telemetry.json").write_text(json.dumps(telemetry, indent=2), encoding="utf-8")

    envelope["job"]["assets"] = {
        "media_file": "source_clip.mp4",
        "media_sha256": clip_probe["sha256"],
        "media_size_bytes": clip_probe["size_bytes"],
        "trimmed_window_sec": [trim_start, trim_end],
        "subtitles_file": "synced_cues.srt",
        "telemetry_file": "audio_telemetry.json",
    }
    manifest_path = pkg_dir / "manifest.json"
    manifest_path.write_text(json.dumps(envelope, indent=2), encoding="utf-8")
    return {"job_id": job_id, "package_dir": str(pkg_dir), "manifest_path": str(manifest_path), "clip_sha256": clip_probe["sha256"]}


def build_kitchen_videos_handoff_packet(
    entries: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Emit social_media_orchestrator kitchen_videos.v1 packet from Video Lab provenance receipts."""
    if not entries or len(entries) > 12:
        raise ValueError("kitchen_videos.v1 requires 1..12 entries")
    items: list[dict[str, Any]] = []
    for entry in entries:
        prov = entry.get("provenance")
        if not isinstance(prov, Mapping) or prov.get("schema_version") != "video_lab_output.v1":
            raise ValueError("Each entry requires a video_lab_output.v1 provenance mapping")
        media_id = str(entry.get("media_id") or "").strip()
        manifest_id = str(entry.get("manifest_id") or "").strip()
        if not (re.fullmatch(r"[A-Za-z0-9_-]{8,160}", media_id) and re.fullmatch(r"[A-Za-z0-9_-]{8,160}", manifest_id)):
            raise ValueError("Invalid Drive media_id or manifest_id reference")
        out_sha = str(prov.get("output_video_sha256") or "").strip().lower()
        drive_sha = str(entry.get("drive_sha256") or out_sha).strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", out_sha) or drive_sha != out_sha:
            raise ValueError("drive_sha256 must match 64-hex output_video_sha256")
        verif = prov.get("verification") if isinstance(prov.get("verification"), Mapping) else {}
        ebur = prov.get("ebur128_loudness") if isinstance(prov.get("ebur128_loudness"), Mapping) else {}
        tp = ebur.get("true_peak_dbtp")
        tech_pass = verif.get("status") == "TECHNICAL_DECODE_PASSED_REVIEW_REQUIRED" and (tp is None or float(tp) <= -0.5)
        rights_state = str(prov.get("rights_state") or "UNKNOWN").strip().upper()
        if rights_state not in {"RIGHTS_PENDING_OFFLINE_REVIEW_ONLY", "RIGHTS_VERIFIED", "UNKNOWN"}:
            raise ValueError(f"Invalid kitchen_videos.v1 rights_state: {rights_state!r}")
        pub_ok = prov.get("publish_eligible") is True
        raw_routes = entry.get("routes")
        routes = list(raw_routes) if isinstance(raw_routes, Sequence) and raw_routes else [
            {
                "platform": "youtube",
                "destination": str(prov.get("target_channel_key") or "") or None,
                "state": "not_placed",
                "receipt": None,
                "copy_sha256": None,
                "approval": None,
            }
        ]
        items.append(
            {
                "media_id": media_id,
                "manifest_id": manifest_id,
                "drive_sha256": drive_sha,
                "output_video_sha256": out_sha,
                "rights_state": rights_state,
                "publish_eligible": pub_ok,
                "technical_pass": bool(tech_pass),
                "routes": routes,
            }
        )
    return {"schema": "kitchen_videos.v1", "items": items}


def extract_verbatim_cues_from_video_index(
    index_json: Mapping[str, Any],
    *,
    clip_start_sec: float,
    clip_end_sec: float,
) -> list[VerbatimCaptionCue]:
    """Bridge YouTube DAE video_indexer audio.segments into render-relative VerbatimCaptionCues."""
    if clip_end_sec <= clip_start_sec:
        raise ValueError("clip_end_sec must exceed clip_start_sec")
    audio_block = index_json.get("audio") if isinstance(index_json, Mapping) else None
    segments = audio_block.get("segments") if isinstance(audio_block, Mapping) else None
    if not isinstance(segments, Sequence):
        return []
    cues: list[VerbatimCaptionCue] = []
    for seg in segments:
        if not isinstance(seg, Mapping):
            continue
        txt = str(seg.get("text") or "").strip()
        if not txt:
            continue
        s0 = max(float(clip_start_sec), float(seg.get("start", 0.0)))
        s1 = min(float(clip_end_sec), float(seg.get("end", 0.0)))
        if s1 - s0 >= 0.15:
            cues.append(
                VerbatimCaptionCue(
                    start_sec=round(s0 - float(clip_start_sec), 3),
                    end_sec=round(s1 - float(clip_start_sec), 3),
                    text=txt,
                    provenance_source="video_indexer_audio_segments_verbatim",
                )
            )
    return cues


__all__ = [
    "EditorialSegmentSpec",
    "EndCardSpec",
    "FORBIDDEN_CAPTION_SOURCES",
    "R11_NAMED_CHANNEL_PRIORITY",
    "VerbatimCaptionCue",
    "assemble_editorial_short",
    "build_kitchen_videos_handoff_packet",
    "check_stop_and_lease",
    "extract_verbatim_cues_from_video_index",
    "fit_verbatim_caption_lines",
    "inspect_panel_black_flashes_and_source_freezes",
    "plan_r11_channel_variants_and_shorts",
    "resolve_declarative_channel_profile",
    "resolve_r11_audio_bed_policy",
    "stage_incoming_job_package",
    "stitch_multi_act_story",
    "validate_video_lab_job_manifest",
]
