# -*- coding: utf-8 -*-
"""Step 6 Insights cohort normalizer and Step 8 VTT/rights/duplicate clip validator (S19)."""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

_VTT_CUE_HEADER_RE = re.compile(
    r"^\s*(?P<start>(?:\d{1,2}:)?\d{2}:\d{2}(?:[.,]\d{1,3})?)\s*-->\s*"
    r"(?P<end>(?:\d{1,2}:)?\d{2}:\d{2}(?:[.,]\d{1,3})?)"
)
_NOT_ENOUGH_DATA_MARKERS = frozenset({
    "not enough data", "no data", "n/a", "na", "-", "--", "—", "", "unavailable",
})


def timestamp_to_seconds(token: str) -> Optional[float]:
    """Parse MM:SS or HH:MM:SS(.mmm) into non-negative seconds, or None."""
    raw = str(token or "").strip().replace(",", ".")
    parts = raw.split(":")
    try:
        if len(parts) == 2:
            mins, secs = int(parts[0]), float(parts[1])
            return mins * 60.0 + secs if mins >= 0 and 0.0 <= secs < 60.0 else None
        if len(parts) == 3:
            hrs, mins, secs = int(parts[0]), int(parts[1]), float(parts[2])
            return hrs * 3600.0 + mins * 60.0 + secs if hrs >= 0 and 0 <= mins < 60 and 0.0 <= secs < 60.0 else None
    except ValueError:
        return None
    return None


def normalize_studio_insights_observation(
    *,
    channel_id: str,
    video_id: str,
    content_format: str,
    age_window: str,
    raw_metrics: Mapping[str, Any],
) -> Dict[str, Any]:
    """Normalize Studio Insights panel values while preserving 'Not enough data' as None (never 0)."""
    fmt = str(content_format or "").strip().lower()
    if fmt not in {"long_form", "short"}:
        raise ValueError(f"invalid_content_format:{content_format}")
    win = str(age_window or "").strip().lower()
    if win not in {"24h", "7d", "lifetime_snapshot"}:
        raise ValueError(f"invalid_age_window:{age_window}")

    metric_keys = (
        "views", "watch_time_hours", "subscribers_net", "realtime_views",
        "impressions", "impressions_ctr_pct", "early_retention_pct", "likes", "unique_viewers",
    )
    normalized: Dict[str, Optional[float]] = {}
    not_enough_data: List[str] = []
    for key in metric_keys:
        val = raw_metrics.get(key)
        if val is None or isinstance(val, bool):
            normalized[key] = None
            not_enough_data.append(key)
            continue
        if isinstance(val, (int, float)):
            normalized[key] = float(val) if isinstance(val, float) else int(val)
            continue
        s_val = " ".join(str(val).strip().split())
        if s_val.casefold() in _NOT_ENOUGH_DATA_MARKERS or "not enough data" in s_val.casefold():
            normalized[key] = None
            not_enough_data.append(key)
            continue
        cleaned = s_val.rstrip("%").replace(",", "").strip()
        try:
            normalized[key] = float(cleaned) if "." in cleaned else int(cleaned)
        except ValueError:
            normalized[key] = None
            not_enough_data.append(key)

    traffic_sources = raw_metrics.get("traffic_sources")
    return {
        "channel_id": channel_id,
        "video_id": video_id,
        "content_format": fmt,
        "age_window": win,
        "metrics": normalized,
        "traffic_sources": list(traffic_sources) if isinstance(traffic_sources, (list, tuple)) else [],
        "not_enough_data_metrics": not_enough_data,
        "zero_imputed": False,
    }


def compare_matched_channel_cohort(
    candidate_obs: Mapping[str, Any],
    baseline_obs: Mapping[str, Any],
) -> Dict[str, Any]:
    """Compare Insights strictly within the same channel, format (long_form vs short), and age window."""
    for axis in ("channel_id", "content_format", "age_window"):
        if candidate_obs.get(axis) != baseline_obs.get(axis):
            return {"ok": False, "status": f"mismatched_cohort_axis:{axis}", "causal_claim_permitted": False}
    deltas: Dict[str, Optional[float]] = {}
    uncomparable: List[str] = []
    c_metrics = candidate_obs.get("metrics") or {}
    b_metrics = baseline_obs.get("metrics") or {}
    for key in c_metrics:
        c_val, b_val = c_metrics.get(key), b_metrics.get(key)
        if isinstance(c_val, (int, float)) and isinstance(b_val, (int, float)):
            deltas[key] = round(float(c_val) - float(b_val), 4)
        else:
            deltas[key] = None
            uncomparable.append(key)
    return {
        "ok": True,
        "status": "matched_cohort_compared",
        "channel_id": candidate_obs.get("channel_id"),
        "content_format": candidate_obs.get("content_format"),
        "age_window": candidate_obs.get("age_window"),
        "deltas": deltas,
        "uncomparable_missing_metrics": uncomparable,
        "comparison_class": "descriptive_matched_cohort_only",
        "causal_claim_permitted": False,
    }


def parse_vtt_cues(vtt_text: str) -> List[Dict[str, Any]]:
    """Parse WebVTT caption text into timed cues with line counts for truncation checks."""
    cues: List[Dict[str, Any]] = []
    lines = str(vtt_text or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    idx = 0
    while idx < len(lines):
        m = _VTT_CUE_HEADER_RE.match(lines[idx])
        if not m:
            idx += 1
            continue
        st = timestamp_to_seconds(m.group("start"))
        en = timestamp_to_seconds(m.group("end"))
        idx += 1
        body_lines: List[str] = []
        while idx < len(lines) and lines[idx].strip():
            body_lines.append(re.sub(r"<[^>]+>", "", lines[idx]).strip())
            idx += 1
        text = " ".join(ln for ln in body_lines if ln).strip()
        if st is not None and en is not None and st < en and text:
            cues.append({
                "start_sec": round(st, 3),
                "end_sec": round(en, 3),
                "text": text,
                "line_count": len([ln for ln in body_lines if ln]),
            })
    return cues


def validate_ask_clip_proposals(
    *,
    channel_id: str,
    source_video_id: str,
    proposals: Sequence[Mapping[str, Any]],
    vtt_cues: Sequence[Mapping[str, Any]],
    media_duration_sec: float,
    audio_mode: str = "narration_only",
    authorized_music_asset_id: Optional[str] = None,
    consumed_lineages: Iterable[str] = (),
    reject_three_line_truncation: bool = True,
) -> Dict[str, Any]:
    """Gate Ask Studio clip timestamps against approved VTT cues, duration, audio rights, and duplicates."""
    consumed = set(consumed_lineages or ())
    rights_ok = (
        audio_mode == "narration_only"
        or (audio_mode == "authorized_original_local_music" and bool(str(authorized_music_asset_id or "").strip()))
    )
    admitted: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for raw in proposals or ():
        st = raw.get("start_sec")
        en = raw.get("end_sec")
        if not isinstance(st, (int, float)):
            st = timestamp_to_seconds(str(raw.get("start_timecode") or ""))
        if not isinstance(en, (int, float)):
            en = timestamp_to_seconds(str(raw.get("end_timecode") or ""))
        label = str(raw.get("label") or "").strip()
        reasons: List[str] = []

        if not rights_ok:
            reasons.append("unverified_music_rights")
        if st is None or en is None or st < 0 or en <= st or en > float(media_duration_sec or 0.0):
            reasons.append("timecode_out_of_media_bounds")
        else:
            span = float(en) - float(st)
            if span < 5.0 or span > 60.0:
                reasons.append("clip_duration_outside_short_bounds")
            lineage_key = f"ask_clip:{source_video_id}:{int(round(st * 1000))}-{int(round(en * 1000))}"
            if lineage_key in consumed:
                reasons.append("duplicate_clip_lineage")

            overlapping = [
                c for c in (vtt_cues or ())
                if float(c.get("end_sec", 0.0)) > float(st) and float(c.get("start_sec", 0.0)) < float(en)
            ]
            if not overlapping:
                reasons.append("caption_timecode_mismatch")
            else:
                first_gap = abs(float(overlapping[0].get("start_sec", 0.0)) - float(st))
                last_gap = abs(float(overlapping[-1].get("end_sec", 0.0)) - float(en))
                if first_gap > 3.0 or last_gap > 4.0:
                    reasons.append("caption_timecode_mismatch")
                if reject_three_line_truncation and any(int(c.get("line_count") or 1) >= 3 for c in overlapping):
                    reasons.append("three_line_caption_truncation_hold")

        entry = {
            "source_video_id": source_video_id,
            "channel_id": channel_id,
            "start_sec": st,
            "end_sec": en,
            "label": label,
            "audio_mode": audio_mode,
            "authorized_music_asset_id": authorized_music_asset_id if audio_mode == "authorized_original_local_music" else None,
            "publish_authorized": False,
        }
        if reasons:
            rejected.append({**entry, "status": "rejected", "reasons": reasons})
        else:
            lineage_key = f"ask_clip:{source_video_id}:{int(round(float(st) * 1000))}-{int(round(float(en) * 1000))}"
            consumed.add(lineage_key)
            admitted.append({
                **entry,
                "status": "admitted_private_preview_candidate",
                "lineage_key": lineage_key,
                "cue_count": len([
                    c for c in (vtt_cues or ())
                    if float(c.get("end_sec", 0.0)) > float(st) and float(c.get("start_sec", 0.0)) < float(en)
                ]),
            })

    return {
        "ok": len(rejected) == 0 and len(admitted) > 0,
        "admitted": admitted,
        "rejected": rejected,
        "native_studio_clip_published": False,
    }
