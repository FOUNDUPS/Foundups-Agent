# -*- coding: utf-8 -*-
"""Pure deterministic contract and safety validators for the 8-step UI-TARS Studio Ask workflow."""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
from urllib.parse import urlsplit

from .studio_ask_uitars_clip_insights import (
    compare_matched_channel_cohort,
    normalize_studio_insights_observation,
    parse_vtt_cues,
    qualify_scoped_metadata_save_policy,
    settle_scoped_metadata_save_policy,
    timestamp_to_seconds,
    validate_ask_clip_proposals,
    verify_owner_hashtag_save_approval,
    verify_vtt_source_provenance,
)

NAMED_CHANNEL_SEO_PRIORITY: Tuple[str, ...] = ("move2japan", "undaodu", "antifafm")
CHANNEL_ID_TO_CANONICAL_KEY: Dict[str, str] = {
    "UC-LSSlOZwpGIRIYihaz8zCw": "move2japan",
    "UCfHM9Fw9HD-NwiS0seD_oIA": "undaodu",
    "UCVSmg5aOhP4tnQ9KFUg97qA": "antifafm",
    "UCSNTUXjAgpd4sgWYP0xoJgw": "foundups",
}
FOUNDUPS_CHANNEL_ID = "UCSNTUXjAgpd4sgWYP0xoJgw"
FOUNDUPS_LOCKED_VIDEO_IDS = frozenset({"t75gG4gMgVE"})
APPROVED_CTA_DOMAINS = frozenset({
    "foundups.com", "www.foundups.com", "youtube.com", "www.youtube.com", "youtu.be", "studio.youtube.com",
})
DISALLOWED_AFFILIATE_DOMAINS = frozenset({"move2japan.com", "www.move2japan.com"})

_CHANNEL_ID_RE = re.compile(r"^UC[\w-]{22}$", re.ASCII)
_VIDEO_ID_RE = re.compile(r"^[\w-]{11}$", re.ASCII)
_HASHTAG_RE = re.compile(r"(?<!\w)(#[A-Za-z0-9_]{2,60})")
_URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)[^\s<>()\"']+")
_BARE_MOVE2JAPAN_DOMAIN_RE = re.compile(r"(?i)\b(?:www\.)?move2japan\.com\b")
_EMAIL_RE = re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b")
_CHAPTER_TS_RE = re.compile(r"(?m)^\s*(?:\d{1,2}:)?\d{1,2}:\d{2}\b")
_ALPHA_CAVEAT_RE = re.compile(
    r"(?i)\b(?:alpha|non-investment|not\s+(?:an?\s+)?investment|not\s+financial\s+advice|proposal|prototype)\b"
)
_PRIVATE_CONTEXT_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(r"(?i)\b(?:docs|drive|mail)\.google\.com\b"),
    re.compile(r"(?i)\b0102_moshpit\b"),
    re.compile(r"(?i)\bmosh\s*pit\b"),
    re.compile(r"(?i)\brecipe_draft_id\b"),
    re.compile(r"\bSentinel_[A-Za-z0-9]+\b"),
    re.compile(r"\b(?:AIza[\w-]{10,}|sk-[A-Za-z0-9_-]{12,}|oauth_token[\w-]*|ya29\.[\w-]+)\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._-]{12,}\b"),
)
_UNSAFE_TAG_SUBSTRINGS = frozenset({
    "pedo", "p3do", "nazi", "fuck", "fck", "shit", "bitch", "porn", "nsfw", "rape", "suicide", "terror",
})
_CLIP_RANGE_LINE_RE = re.compile(
    r"(?P<start>(?:\d{1,2}:)?\d{1,2}:\d{2})\s*(?:[-–—]|to)\s*(?P<end>(?:\d{1,2}:)?\d{1,2}:\d{2})"
    r"(?:\s*[:\-–—)]*\s*(?P<label>[^\r\n]{0,160}))?",
    re.IGNORECASE,
)


def order_channels_by_seo_priority(channels: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Order channel entries by canonical Move2Japan -> UnDaoDu -> Antifa FM priority (FoundUps last/locked)."""
    rank_map = {key: idx for idx, key in enumerate(NAMED_CHANNEL_SEO_PRIORITY)}
    items = [dict(ch) for ch in channels if isinstance(ch, Mapping)]

    def _sort_key(entry: Dict[str, Any]) -> Tuple[int, str]:
        ch_id = str(entry.get("id") or "").strip()
        ch_key = str(entry.get("key") or CHANNEL_ID_TO_CANONICAL_KEY.get(ch_id, "")).strip().lower()
        if ch_key == "foundups" or ch_id == FOUNDUPS_CHANNEL_ID:
            return (99, ch_key or ch_id)
        return (rank_map.get(ch_key, 50), ch_key or ch_id)

    return sorted(items, key=_sort_key)


def is_owner_title_locked(
    *, channel_id: str, video_id: str, channel_key: str = "", explicit_lock: Optional[bool] = None
) -> bool:
    """Return True when public title/authored copy is locked against automatic overwrite (e.g. FoundUps R11)."""
    norm_key = str(channel_key or CHANNEL_ID_TO_CANONICAL_KEY.get(channel_id, "")).strip().lower()
    if channel_id == FOUNDUPS_CHANNEL_ID or norm_key == "foundups" or video_id in FOUNDUPS_LOCKED_VIDEO_IDS:
        return True
    return bool(explicit_lock) if explicit_lock is not None else False


def validate_public_ask_prompt_and_copy(text: str, *, allow_foundups_cta: bool = True) -> Tuple[bool, List[str]]:
    """Verify Ask Studio prompt or staged copy contains only public facts and approved domains."""
    if not isinstance(text, str) or not text.strip():
        return (False, ["empty_text"])
    reasons: List[str] = []
    if _BARE_MOVE2JAPAN_DOMAIN_RE.search(text):
        reasons.append("disallowed_domain_move2japan_com")
    if _EMAIL_RE.search(text):
        reasons.append("private_context_rejected:email_address")
    for pat in _PRIVATE_CONTEXT_PATTERNS:
        if pat.search(text):
            reasons.append("private_context_rejected:internal_reference_or_secret")
            break
    for raw_url in _URL_RE.findall(text):
        candidate = raw_url.rstrip(".,;:!?)]}")
        normalized = candidate if "://" in candidate else f"https://{candidate}"
        host = (urlsplit(normalized).hostname or "").casefold()
        if not host:
            continue
        if host in DISALLOWED_AFFILIATE_DOMAINS or host.endswith(".move2japan.com"):
            if "disallowed_domain_move2japan_com" not in reasons:
                reasons.append("disallowed_domain_move2japan_com")
        elif allow_foundups_cta:
            if host not in APPROVED_CTA_DOMAINS and not host.endswith(".foundups.com"):
                reasons.append(f"unapproved_external_domain:{host}")
        elif host not in {"youtube.com", "www.youtube.com", "youtu.be", "studio.youtube.com"}:
            reasons.append(f"unapproved_external_domain:{host}")
    return (len(reasons) == 0, reasons)


def build_channel_studio_ask_prompt(
    *,
    channel_id: str,
    video_id: str,
    title: str,
    channel_key: str = "",
    mode: str = "hashtags_and_clips",
    has_local_japan_example: bool = False,
) -> str:
    """Build a single-line public-source-only Ask Studio prompt tailored to the exact authenticated channel."""
    if not _CHANNEL_ID_RE.fullmatch(str(channel_id or "").strip()):
        raise ValueError("invalid_channel_id")
    if not _VIDEO_ID_RE.fullmatch(str(video_id or "").strip()):
        raise ValueError("invalid_video_id")
    clean_title = " ".join(str(title or "").replace("\r", " ").replace("\n", " ").split()).strip()
    if not clean_title:
        raise ValueError("missing_video_title")
    ok_title, title_reasons = validate_public_ask_prompt_and_copy(clean_title)
    if not ok_title:
        raise ValueError(",".join(title_reasons))

    norm_key = str(channel_key or CHANNEL_ID_TO_CANONICAL_KEY.get(channel_id, "")).strip().lower()
    channel_label = {
        "move2japan": "Move2Japan", "undaodu": "UnDaoDu", "antifafm": "antifaFM", "foundups": "Foundups",
    }.get(norm_key, norm_key or channel_id)

    if mode == "hashtags_and_clips":
        prompt = (
            f"For this exact {channel_label} video, {clean_title} ({video_id}), "
            "propose 3-5 relevant searchable hashtags for the description, preserving the existing title "
            "hashtags and the factual alpha/non-investment caveats. Prioritize accurate audience/search "
            "relevance over keyword stuffing. Explain briefly why, and distinguish hashtags from backend "
            "tags. Then suggest 3 short clip ideas with source timestamps if you can actually analyze the "
            "video; do not invent timestamps or audience metrics."
        )
    elif mode == "channel_variant_draft":
        clauses = {
            "move2japan": (
                " On Move2Japan use a local economy or Japan example only if actually present in the video; "
                "never reference unrelated real-estate domains."
                + ("" if has_local_japan_example else " If no Japan example is spoken in the source, state that plainly.")
            ),
            "undaodu": (
                " On UnDaoDu frame around the founder and economics question, explicitly separating "
                "alpha proposals from measured results."
            ),
            "antifafm": (
                " On antifaFM keep audio framing strictly grounded in the video's narration or authorized "
                "original catalog music; never imply external commercial tracks."
            ),
            "foundups": " Keep the existing Foundups owner-edited public title locked as baseline reference.",
        }
        prompt = (
            f"For this exact {channel_label} video ({video_id}, {clean_title}), draft two accurate titles, "
            "a two-line description, and 3-5 relevant description hashtags. For each title, identify what "
            "the first 30 seconds actually delivers. Use only the public video source and the approved "
            "https://foundups.com destination, never unrelated domains."
            f"{clauses.get(norm_key, '')} State signals used; no invented search volumes. Draft only."
        )
    else:
        raise ValueError(f"unsupported_prompt_mode:{mode}")

    single_line = " ".join(prompt.split())
    ok, reasons = validate_public_ask_prompt_and_copy(single_line)
    if not ok:
        raise ValueError(",".join(reasons))
    return single_line


def extract_hashtags(text: str) -> List[str]:
    """Return unique `#Hashtags` in appearance order (case-preserving, case-insensitively deduplicated)."""
    seen: set[str] = set()
    ordered: List[str] = []
    for tag in _HASHTAG_RE.findall(str(text or "")):
        folded = tag.casefold()
        if folded not in seen:
            seen.add(folded)
            ordered.append(tag)
    return ordered


def capture_baseline_snapshot_digest(snapshot: Mapping[str, Any]) -> Dict[str, Any]:
    """Compute Step 2 structured baseline metadata summary and immutable SHA-256 digest."""
    channel_id = str(snapshot.get("channel_id") or "").strip()
    video_id = str(snapshot.get("video_id") or "").strip()
    title = str(snapshot.get("title") or "")
    description = str(snapshot.get("description") or "")
    visibility = str(snapshot.get("visibility") or "Unknown").strip()
    canonical = {
        "channel_id": channel_id, "video_id": video_id,
        "title": title, "description": description, "visibility": visibility,
    }
    digest = hashlib.sha256(
        json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {
        "channel_id": channel_id,
        "video_id": video_id,
        "title": title,
        "description_char_count": len(description),
        "visibility": visibility,
        "title_hashtags": extract_hashtags(title),
        "description_hashtags": extract_hashtags(description),
        "chapters_count": len(_CHAPTER_TS_RE.findall(description)),
        "has_alpha_non_investment_disclosure": bool(_ALPHA_CAVEAT_RE.search(description)),
        "metadata_digest": digest,
    }


def detect_concurrent_owner_edit(
    baseline_snapshot: Mapping[str, Any], current_snapshot: Mapping[str, Any]
) -> Tuple[bool, List[str]]:
    """Return (changed, changed_fields) comparing live Details snapshot to Step 2 baseline."""
    changed: List[str] = []
    for k in ("channel_id", "video_id", "title", "description", "visibility", "made_for_kids"):
        if k not in baseline_snapshot and k not in current_snapshot:
            continue
        b_val, c_val = baseline_snapshot.get(k), current_snapshot.get(k)
        if b_val is None and c_val is None:
            continue
        if (b_val is None) != (c_val is None) or str(b_val) != str(c_val):
            changed.append(k)
    return (len(changed) > 0, changed)


def parse_ask_studio_hashtags_and_clips(raw_response: str) -> Dict[str, Any]:
    """Extract recommended hashtags and timestamped clip proposals from an Ask Studio response."""
    text = str(raw_response or "").strip()
    hashtags: List[str] = []
    clips: List[Dict[str, Any]] = []
    if not text:
        return {"hashtags": hashtags, "clip_proposals": clips}

    if text.startswith("{"):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                for item in (parsed.get("hashtags") or ()):
                    hashtags.extend(extract_hashtags(str(item)))
                for clip in (parsed.get("clips") or parsed.get("clip_ideas") or ()):
                    if isinstance(clip, Mapping):
                        raw_st = str(clip.get("start") or "").strip()
                        raw_en = str(clip.get("end") or "").strip()
                        st = timestamp_to_seconds(raw_st)
                        en = timestamp_to_seconds(raw_en)
                        clips.append({
                            "start_timecode": raw_st,
                            "end_timecode": raw_en,
                            "start_sec": round(st, 3) if st is not None else None,
                            "end_sec": round(en, 3) if en is not None else None,
                            "label": str(clip.get("label") or clip.get("topic") or "").strip(),
                        })
        except ValueError:
            pass

    if not hashtags:
        hashtags = extract_hashtags(text)

    safe_tags: List[str] = []
    seen_tags: set[str] = set()
    for tag in hashtags:
        low = tag.casefold()
        if low not in seen_tags and not any(bad in low for bad in _UNSAFE_TAG_SUBSTRINGS):
            seen_tags.add(low)
            safe_tags.append(tag)

    if not clips:
        seen_spans: set[Tuple[Any, Any]] = set()
        for match in _CLIP_RANGE_LINE_RE.finditer(text):
            st = timestamp_to_seconds(match.group("start"))
            en = timestamp_to_seconds(match.group("end"))
            span_key = (
                round(st, 3) if st is not None else match.group("start"),
                round(en, 3) if en is not None else match.group("end"),
            )
            if span_key not in seen_spans:
                seen_spans.add(span_key)
                clips.append({
                    "start_timecode": match.group("start"),
                    "end_timecode": match.group("end"),
                    "start_sec": round(st, 3) if st is not None else None,
                    "end_sec": round(en, 3) if en is not None else None,
                    "label": " ".join(str(match.group("label") or "").split()).strip(" .:-–—"),
                })

    return {"hashtags": safe_tags[:5], "clip_proposals": clips[:5]}


def stage_description_hashtag_append(
    *,
    channel_id: str,
    video_id: str,
    baseline_snapshot: Mapping[str, Any],
    current_snapshot: Mapping[str, Any],
    recommended_hashtags: Sequence[str],
    channel_key: str = "",
    proposed_title: Optional[str] = None,
    owner_title_locked: Optional[bool] = None,
    max_hashtags_to_append: int = 5,
) -> Dict[str, Any]:
    """Stage an append-only description hashtag draft while preserving title, body, chapters, and caveats."""
    concurrent, diff_fields = detect_concurrent_owner_edit(baseline_snapshot, current_snapshot)
    if concurrent:
        return {"ok": False, "status": "owner_concurrent_edit_detected", "stage": "blocked", "changed_fields": diff_fields}

    base_title = str(baseline_snapshot.get("title") or "")
    base_desc = str(baseline_snapshot.get("description") or "")
    if proposed_title is not None and proposed_title != base_title:
        if is_owner_title_locked(
            channel_id=channel_id, video_id=video_id, channel_key=channel_key, explicit_lock=owner_title_locked
        ):
            return {"ok": False, "status": "owner_title_locked_no_overwrite", "stage": "blocked", "title": base_title}

    existing_folded = {t.casefold() for t in (*extract_hashtags(base_title), *extract_hashtags(base_desc))}
    cap = max(1, min(5, int(max_hashtags_to_append)))
    unique_new: List[str] = []
    for raw_tag in recommended_hashtags or ():
        for tag in extract_hashtags(str(raw_tag)):
            low = tag.casefold()
            if low in existing_folded or any(bad in low for bad in _UNSAFE_TAG_SUBSTRINGS):
                continue
            ok_tag, _ = validate_public_ask_prompt_and_copy(tag)
            if ok_tag:
                existing_folded.add(low)
                unique_new.append(tag)
                if len(unique_new) >= cap:
                    break
        if len(unique_new) >= cap:
            break

    if not unique_new:
        return {
            "ok": True, "status": "no_new_unique_hashtags", "stage": "no_change", "changed": False,
            "title": base_title, "draft_description": base_desc, "appended_hashtags": [],
            "expected_char_count": len(base_desc),
        }

    trimmed_base = base_desc.rstrip()
    hashtag_tail = " ".join(unique_new)
    draft_desc = f"{trimmed_base}\n\n{hashtag_tail}" if trimmed_base else hashtag_tail
    if len(draft_desc) > 5000:
        return {"ok": False, "status": "description_char_limit_exceeded", "stage": "blocked", "expected_char_count": len(draft_desc)}

    ok_copy, copy_reasons = validate_public_ask_prompt_and_copy(draft_desc)
    if not ok_copy:
        return {"ok": False, "status": "draft_copy_policy_rejected", "stage": "blocked", "reasons": copy_reasons}

    after_digest = capture_baseline_snapshot_digest({
        "channel_id": channel_id, "video_id": video_id, "title": base_title,
        "description": draft_desc, "visibility": baseline_snapshot.get("visibility", "Unknown"),
    })
    return {
        "ok": True, "status": "draft_staged_ready", "stage": "draft", "changed": True,
        "title": base_title, "draft_description": draft_desc, "preserved_prefix": trimmed_base,
        "appended_hashtags": unique_new, "expected_char_count": len(draft_desc),
        "draft_metadata_digest": after_digest["metadata_digest"],
        "chapters_preserved_count": after_digest["chapters_count"],
        "disclosure_preserved": after_digest["has_alpha_non_investment_disclosure"],
    }


__all__ = [
    "CHANNEL_ID_TO_CANONICAL_KEY",
    "FOUNDUPS_CHANNEL_ID",
    "FOUNDUPS_LOCKED_VIDEO_IDS",
    "NAMED_CHANNEL_SEO_PRIORITY",
    "build_channel_studio_ask_prompt",
    "capture_baseline_snapshot_digest",
    "compare_matched_channel_cohort",
    "detect_concurrent_owner_edit",
    "extract_hashtags",
    "is_owner_title_locked",
    "normalize_studio_insights_observation",
    "order_channels_by_seo_priority",
    "parse_ask_studio_hashtags_and_clips",
    "parse_vtt_cues",
    "qualify_scoped_metadata_save_policy",
    "settle_scoped_metadata_save_policy",
    "stage_description_hashtag_append",
    "validate_ask_clip_proposals",
    "validate_public_ask_prompt_and_copy",
    "verify_owner_hashtag_save_approval",
    "verify_vtt_source_provenance",
]
