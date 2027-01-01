# -*- coding: utf-8 -*-
"""Step 6 Insights cohort normalizer and Step 8 VTT/rights/duplicate clip validator (S19)."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
    EditSession,
    VideoPolicyBlocked,
    claim_save,
    require_public_gate,
    verify_metadata_save,
)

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


def qualify_scoped_metadata_save_policy(
    edit_session: EditSession,
    snapshot: Mapping[str, Any],
    *,
    draft_description: str,
) -> Tuple[bool, str]:
    """Fail-closed check & durable claim through existing automation_gates + OperatorCommandQueue video_policy."""
    try:
        require_public_gate()
        desired = edit_session.desired(
            dict(snapshot),
            proposed={"title": edit_session.original["title"], "description": draft_description},
        )
    except VideoPolicyBlocked as exc:
        return (False, str(exc) or "video_policy_blocked")
    except Exception:
        return (False, "video_policy_unavailable")

    policy = edit_session.policies.get("metadata")
    if not isinstance(policy, Mapping) or policy.get("available") is not True or policy.get("blocked"):
        return (False, "policy_unavailable_or_blocked")
    matched_ids = policy.get("matched_command_ids")
    if not isinstance(matched_ids, list) or len(matched_ids) == 0:
        return (False, "missing_scoped_operator_video_policy")
    desc_mode = policy.get("description_mode")
    if desc_mode not in {"auto", "replace"}:
        return (False, f"policy_description_mode_not_writable:{desc_mode}")
    if desired.get("title") != edit_session.original["title"] or desired.get("description") != draft_description:
        return (False, "policy_desired_fields_mismatch")

    edit_session.staged = dict(desired)
    try:
        claim_save(edit_session)
    except VideoPolicyBlocked as exc:
        return (False, str(exc) or "save_already_claimed_or_unavailable")
    except Exception:
        return (False, "save_claim_failed")
    return (True, "scoped_policy_claimed")


def settle_scoped_metadata_save_policy(
    edit_session: EditSession,
    fresh_snapshot: Mapping[str, Any],
) -> bool:
    """Verify persisted Details readback against the claimed OperatorCommandQueue save digest."""
    try:
        return bool(verify_metadata_save(edit_session, dict(fresh_snapshot)))
    except Exception:
        return False


def verify_owner_hashtag_save_approval(
    approval_receipt: Optional[Mapping[str, Any]],
    *,
    channel_id: str,
    video_id: str,
    baseline_metadata_digest: str,
    now_utc: Optional[datetime] = None,
) -> Tuple[bool, str]:
    """Verify explicit 012 owner save approval bound to exact channel, video, baseline digest, and expiry."""
    if not isinstance(approval_receipt, Mapping):
        return (False, "missing_owner_save_approval_receipt")
    if approval_receipt.get("synthesized_from_cli") is True:
        return (False, "cli_synthesized_authority_rejected")
    if approval_receipt.get("schema") != "yt_studio_hashtag_save_approval.v1":
        return (False, "invalid_approval_schema")
    if approval_receipt.get("principal") != "012" or approval_receipt.get("approved_by_owner") is not True:
        return (False, "unauthenticated_principal_or_owner_flag")
    if approval_receipt.get("action") != "append_description_hashtags":
        return (False, "invalid_approved_action")
    if not str(approval_receipt.get("approval_id") or "").strip():
        return (False, "missing_approval_id")
    if approval_receipt.get("channel_id") != channel_id or approval_receipt.get("video_id") != video_id:
        return (False, "approval_target_mismatch")
    if approval_receipt.get("expected_baseline_digest") != baseline_metadata_digest:
        return (False, "approval_baseline_digest_mismatch")
    exp_raw = str(approval_receipt.get("expires_at_utc") or "").strip()
    if not exp_raw:
        return (False, "missing_approval_expiry")
    try:
        exp_dt = datetime.fromisoformat(exp_raw.replace("Z", "+00:00"))
    except ValueError:
        return (False, "malformed_approval_expiry")
    if exp_dt.tzinfo is None:
        return (False, "naive_approval_expiry_rejected")
    ref_now = now_utc if now_utc is not None else datetime.now(timezone.utc)
    if exp_dt <= ref_now:
        return (False, "approval_expired")
    return (True, "verified")


def verify_vtt_source_provenance(
    vtt_text: str,
    vtt_provenance: Optional[Mapping[str, Any]],
    *,
    channel_id: str,
    source_video_id: str,
) -> Tuple[bool, str]:
    """Verify VTT caption text is cryptographically bound to the exact approved channel and source video."""
    if not isinstance(vtt_text, str) or not vtt_text.strip():
        return (False, "missing_vtt_text")
    if not isinstance(vtt_provenance, Mapping):
        return (False, "missing_vtt_provenance")
    if vtt_provenance.get("schema") != "yt_approved_vtt_provenance.v1":
        return (False, "invalid_vtt_provenance_schema")
    if vtt_provenance.get("approved_source") is not True:
        return (False, "vtt_source_not_approved")
    if vtt_provenance.get("channel_id") != channel_id or vtt_provenance.get("source_video_id") != source_video_id:
        return (False, "vtt_target_mismatch")
    actual_sha = hashlib.sha256(vtt_text.encode("utf-8")).hexdigest()
    if vtt_provenance.get("vtt_sha256") != actual_sha:
        return (False, "vtt_sha256_mismatch")
    return (True, "verified")


def validate_ask_clip_proposals(
    *,
    channel_id: str,
    source_video_id: str,
    proposals: Sequence[Mapping[str, Any]],
    vtt_cues: Optional[Sequence[Mapping[str, Any]]] = None,
    media_duration_sec: float,
    vtt_text: str = "",
    vtt_provenance: Optional[Mapping[str, Any]] = None,
    audio_mode: str = "narration_only",
    authorized_music_asset_id: Optional[str] = None,
    consumed_lineages: Iterable[str] = (),
    reject_three_line_truncation: bool = True,
) -> Dict[str, Any]:
    """Gate Ask Studio clip timestamps against provenance-bound VTT cues, duration, audio rights, and duplicates."""
    prop_list = list(proposals or ())
    if not prop_list:
        if vtt_text or vtt_provenance is not None:
            prov_ok, prov_reason = verify_vtt_source_provenance(
                vtt_text, vtt_provenance, channel_id=channel_id, source_video_id=source_video_id
            )
            if not prov_ok:
                return {
                    "ok": False, "status": "vtt_provenance_unbound", "provenance_reason": prov_reason,
                    "admitted": [], "rejected": [], "native_studio_clip_published": False,
                }
        return {
            "ok": True, "status": "no_clip_proposals",
            "admitted": [], "rejected": [], "native_studio_clip_published": False,
        }

    prov_ok, prov_reason = verify_vtt_source_provenance(
        vtt_text, vtt_provenance, channel_id=channel_id, source_video_id=source_video_id
    )
    resolved_cues = list(vtt_cues) if (prov_ok and vtt_cues is not None) else (parse_vtt_cues(vtt_text) if prov_ok else [])
    consumed = set(consumed_lineages or ())
    rights_ok = (
        audio_mode == "narration_only"
        or (audio_mode == "authorized_original_local_music" and bool(str(authorized_music_asset_id or "").strip()))
    )
    admitted: List[Dict[str, Any]] = []
    rejected: List[Dict[str, Any]] = []

    for raw in prop_list:
        st = raw.get("start_sec")
        en = raw.get("end_sec")
        if not isinstance(st, (int, float)):
            st = timestamp_to_seconds(str(raw.get("start_timecode") or ""))
        if not isinstance(en, (int, float)):
            en = timestamp_to_seconds(str(raw.get("end_timecode") or ""))
        label = str(raw.get("label") or "").strip()
        reasons: List[str] = []

        if not prov_ok:
            reasons.append(f"vtt_provenance_unbound:{prov_reason}")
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
                c for c in resolved_cues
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
                    c for c in resolved_cues
                    if float(c.get("end_sec", 0.0)) > float(st) and float(c.get("start_sec", 0.0)) < float(en)
                ]),
            })

    all_ok = prov_ok and len(rejected) == 0 and len(admitted) > 0
    gate_status = (
        "all_clip_proposals_admitted" if all_ok
        else ("vtt_provenance_unbound" if not prov_ok else "clip_proposals_rejected")
    )
    return {
        "ok": all_ok,
        "status": gate_status,
        "provenance_verified": prov_ok,
        "provenance_reason": prov_reason,
        "admitted": admitted,
        "rejected": rejected,
        "native_studio_clip_published": False,
    }
