# -*- coding: utf-8 -*-
"""Fractal Mall Video & Cutaway Clip Discoverability Facets (``fractal_mall_video_facets.v1``).

Concatenates YouTube DAE ``video_indexer`` / Ask Studio outputs and Studio `"clips"`
playlist / duration signals into typed Fractal Mall Engine discovery metadata:
  - ``asset_role`` (``cutaway_clip``, ``short``, ``standalone_upload``, ``livestream_archive``, ``transduced_derivative``)
  - ``visibility_scope`` (``principal_only`` for Unlisted building-block clips; ``public`` strictly for approved public catalog media)
  - ``visual_cues`` (shot type, character gaze/action, environment, mood, audio profile)
  - ``reuse_affordances`` (``cutaway_broll``, ``reaction_insert``, ``mashup_segment``, ``chapter_anchor``, ``twin_lora_training``)
  - ``decomposed_intervals`` (Fractal Mall Paper §4 ``T_decompose`` timestamped sub-anchors)
  - ``foundup_mappings`` (``A_rel`` cross-branch Fractal Tile Graph links)
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence

from modules.ai_intelligence.pfmall_discovery.src.foundup_matcher import (
    match_indexed_video_to_foundups,
)

FACET_SCHEMA_VERSION = "fractal_mall_video_facets.v1"

VALID_ASSET_ROLES = frozenset({
    "cutaway_clip",
    "short",
    "standalone_upload",
    "livestream_archive",
    "transduced_derivative",
})

_VISUAL_ACTION_RULES = (
    (("looking", "gaze", "staring", "watching", "eye contact", "reacts", "reaction", "expression", "face"), "character_looking"),
    (("walk", "walking", "hiking", "trail", "stroll", "footsteps", "hillside"), "pov_walking"),
    (("rain", "rainy", "storm", "wet", "drizzle"), "rain_atmosphere"),
    (("spring", "stream", "creek", "river", "water", "ocean", "surf", "wave"), "water_motion"),
    (("forest", "woods", "trees", "mountain", "nature", "garden", "bamboo"), "nature_environment"),
    (("hornet", "vespa", "wasp", "bee", "hive", "insect"), "wildlife_macro"),
    (("code", "coding", "terminal", "screen", "diagram", "architecture", "browser", "ide"), "screen_architecture"),
    (("lego", "minifig", "brick", "equalizer"), "lego_animation"),
    (("speaking", "talking", "monologue", "explains", "interview", "podcast"), "speaker_address"),
)

_MOOD_RULES = (
    (("calm", "peaceful", "quiet", "rainy", "meditative", "gentle", "ambient", "spring"), "calm_ambient"),
    (("urgent", "breaking", "expose", "protest", "resist", "fire", "warning"), "urgent_editorial"),
    (("funny", "satire", "joke", "parody", "laugh"), "satirical"),
    (("emergence", "quantum", "0102", "prophecy", "convergence", "architecture"), "analytical_futurist"),
)


def parse_timestamp_seconds(ts: Any) -> Optional[float]:
    """Parse ``MM:SS`` or ``HH:MM:SS`` or numeric seconds into float seconds."""
    if isinstance(ts, (int, float)) and not isinstance(ts, bool):
        val = float(ts)
        return val if val >= 0.0 else None
    raw = str(ts or "").strip()
    if not raw:
        return None
    if "/" in raw:
        raw = raw.split("/")[-1].strip()
    parts = raw.split(":")
    try:
        if len(parts) == 2:
            return float(int(parts[0]) * 60 + float(parts[1]))
        if len(parts) == 3:
            return float(int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2]))
        if re.fullmatch(r"\d+(?:\.\d+)?", raw):
            return float(raw)
    except ValueError:
        return None
    return None


def _parse_ask_json(index_doc: Optional[Mapping[str, Any]], video_id: str) -> Dict[str, Any]:
    if not isinstance(index_doc, Mapping):
        return {}
    raw = (index_doc.get("gemini_summary") or {}).get("ask_response") if isinstance(index_doc.get("gemini_summary"), Mapping) else None
    if not isinstance(raw, str) or not raw.strip().startswith("{"):
        return {}
    try:
        parsed = json.loads(raw)
    except ValueError:
        return {}
    if not isinstance(parsed, dict):
        return {}
    if video_id and parsed.get("source_video_id") not in (None, "", video_id):
        return {}
    return parsed


def _infer_visual_cues(
    blob: str,
    *,
    ask_payload: Mapping[str, Any],
    index_doc: Optional[Mapping[str, Any]],
    asset_role: str,
) -> Dict[str, Any]:
    explicit = ask_payload.get("visual_cues") if isinstance(ask_payload.get("visual_cues"), Mapping) else {}
    low = blob.lower()

    actions: List[str] = []
    raw_actions = explicit.get("gaze_or_action")
    if isinstance(raw_actions, str) and raw_actions.strip():
        actions.append(raw_actions.strip().lower().replace(" ", "_"))
    elif isinstance(raw_actions, Sequence) and not isinstance(raw_actions, (str, bytes)):
        for item in raw_actions:
            clean = str(item or "").strip().lower().replace(" ", "_")
            if clean and clean not in actions:
                actions.append(clean)

    for triggers, tag in _VISUAL_ACTION_RULES:
        if any(re.search(rf"\b{re.escape(t)}\b", low) for t in triggers) and tag not in actions:
            actions.append(tag)
    if not actions:
        actions.append("broll_cutaway" if asset_role == "cutaway_clip" else "general_scene")

    shot_type = str(explicit.get("shot_type") or "").strip().lower()
    if not shot_type:
        if "character_looking" in actions:
            shot_type = "character_gaze_reaction"
        elif "pov_walking" in actions:
            shot_type = "pov_walk"
        elif "nature_environment" in actions or "water_motion" in actions:
            shot_type = "establishing_nature"
        elif "screen_architecture" in actions:
            shot_type = "screen_architecture"
        elif "lego_animation" in actions:
            shot_type = "lego_stage"
        else:
            shot_type = "cutaway_insert" if asset_role == "cutaway_clip" else "studio_talk"

    mood = str(explicit.get("mood") or "").strip().lower()
    if not mood:
        mood = "neutral_observational"
        for triggers, m_label in _MOOD_RULES:
            if any(t in low for t in triggers):
                mood = m_label
                break

    audio_profile = str(explicit.get("audio_profile") or "").strip().lower()
    if not audio_profile:
        has_speech = bool(((index_doc or {}).get("youtube_transcript")) or ((index_doc or {}).get("whisper_transcript")))
        if "lego_animation" in actions or "suno" in low or "ffcpln" in low or "music" in low:
            audio_profile = "music_bed"
        elif asset_role == "cutaway_clip" and not has_speech:
            audio_profile = "ambient_nature" if ("nature_environment" in actions or "water_motion" in actions or "rain_atmosphere" in actions) else "ambient_broll"
        else:
            audio_profile = "clean_speech"

    environment = str(explicit.get("environment") or "").strip()
    if not environment:
        vis_desc = str(((index_doc or {}).get("visual") or {}).get("description") or "").strip() if isinstance((index_doc or {}).get("visual"), Mapping) else ""
        environment = vis_desc[:120] if vis_desc else ("outdoor_nature" if "nature_environment" in actions else "studio_or_field")

    return {
        "shot_type": shot_type,
        "gaze_or_action": actions,
        "environment": environment,
        "mood": mood,
        "audio_profile": audio_profile,
    }


def _extract_decomposed_intervals(
    video_id: str,
    duration_sec: Optional[float],
    ask_payload: Mapping[str, Any],
    index_doc: Optional[Mapping[str, Any]],
) -> List[Dict[str, Any]]:
    """Build Fractal Mall Paper §4 ``T_decompose`` timestamped sub-intervals."""
    raw_segments = ask_payload.get("segments")
    if not isinstance(raw_segments, list) or not raw_segments:
        audio_block = (index_doc or {}).get("audio") if isinstance(index_doc, Mapping) else None
        raw_segments = audio_block.get("segments") if isinstance(audio_block, Mapping) else []
    if not isinstance(raw_segments, list) or not raw_segments:
        return []

    parsed_points: List[Dict[str, Any]] = []
    for seg in raw_segments:
        if not isinstance(seg, Mapping):
            continue
        start_s = parse_timestamp_seconds(seg.get("time") if "time" in seg else seg.get("start"))
        if start_s is None:
            continue
        end_s = parse_timestamp_seconds(seg.get("end"))
        topic = str(seg.get("topic") or "").strip()
        summary = str(seg.get("summary") or seg.get("text") or "").strip()
        label = topic or (summary.split(".", 1)[0].strip()[:72] if summary else f"Segment {int(start_s)}s")
        parsed_points.append({
            "start_sec": round(start_s, 3),
            "end_sec": round(end_s, 3) if end_s is not None and end_s > start_s else None,
            "label": label,
            "summary": summary[:220],
        })

    parsed_points.sort(key=lambda item: item["start_sec"])
    intervals: List[Dict[str, Any]] = []
    for idx, pt in enumerate(parsed_points[:24]):
        st = pt["start_sec"]
        en = pt["end_sec"]
        if en is None:
            if idx + 1 < len(parsed_points) and parsed_points[idx + 1]["start_sec"] > st:
                en = parsed_points[idx + 1]["start_sec"]
            elif duration_sec and duration_sec > st:
                en = round(float(duration_sec), 3)
            else:
                en = round(st + 15.0, 3)
        intervals.append({
            "interval_id": f"seg:{video_id}:{int(round(st * 1000))}_{int(round(en * 1000))}",
            "start_sec": st,
            "end_sec": en,
            "deep_link_url": f"https://www.youtube.com/watch?v={video_id}&t={int(st)}s",
            "label": pt["label"],
            "summary": pt["summary"],
        })
    return intervals


def extract_fractal_mall_video_facets(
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
    min_standalone_upload_duration_sec: float = 60.0,
    clips_playlist_names: Sequence[str] = ("clips", "Clips"),
    rights_state: str = "RIGHTS_VERIFIED",
    is_transduced_derivative: bool = False,
    catalog_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Derive canonical ``fractal_mall_video_facets.v1`` discoverability metadata."""
    ask = _parse_ask_json(index_doc, video_id)
    eff_dur = duration_sec
    if eff_dur is None and isinstance(index_doc, Mapping):
        eff_dur = parse_timestamp_seconds(
            index_doc.get("duration_sec") or index_doc.get("duration") or (index_doc.get("metadata") or {}).get("duration")
        )

    norm_playlists = {str(p).strip().casefold() for p in playlists if str(p).strip()}
    clip_targets = {str(p).strip().casefold() for p in clips_playlist_names if str(p).strip()}
    in_clips_playlist = bool(norm_playlists & clip_targets)
    ask_role = str(ask.get("asset_role") or "").strip().lower()

    norm_ct = (content_type or "upload").strip().lower()
    if is_transduced_derivative or ask_role == "transduced_derivative":
        asset_role = "transduced_derivative"
    elif in_clips_playlist or ask_role == "cutaway_clip" or (
        norm_ct == "upload" and eff_dur is not None and 0.0 < eff_dur < float(min_standalone_upload_duration_sec)
    ):
        asset_role = "cutaway_clip"
    elif norm_ct == "short":
        asset_role = "short"
    elif eff_dur is not None and eff_dur >= 900.0:
        asset_role = "livestream_archive"
    else:
        asset_role = "standalone_upload"

    topics: List[str] = []
    for src_list in (
        ask.get("topics") or (),
        ((index_doc or {}).get("metadata") or {}).get("topics") if isinstance((index_doc or {}).get("metadata"), Mapping) else (),
        re.findall(r"(?<!\w)#([A-Za-z0-9_]{2,40})", f"{title} {description}"),
    ):
        if isinstance(src_list, Sequence) and not isinstance(src_list, (str, bytes)):
            for item in src_list:
                clean = str(item or "").strip()
                if clean and clean.casefold() not in {t.casefold() for t in topics}:
                    topics.append(clean)

    summary_text = str(
        ask.get("viewer_description")
        or ((index_doc or {}).get("metadata") or {}).get("summary")
        or description
        or ""
    ).strip()
    vis_desc = ""
    if isinstance(index_doc, Mapping) and isinstance(index_doc.get("visual"), Mapping):
        vis_desc = str(index_doc["visual"].get("description") or "")

    blob = " ".join(filter(None, [title, description, summary_text, vis_desc, " ".join(topics)]))
    visual_cues = _infer_visual_cues(blob, ask_payload=ask, index_doc=index_doc, asset_role=asset_role)

    affordances: List[str] = []
    raw_aff = ask.get("reuse_affordances")
    if isinstance(raw_aff, Sequence) and not isinstance(raw_aff, (str, bytes)):
        for item in raw_aff:
            clean = str(item or "").strip().lower()
            if clean and clean not in affordances:
                affordances.append(clean)
    if asset_role == "cutaway_clip":
        for req in ("cutaway_broll", "mashup_segment"):
            if req not in affordances:
                affordances.append(req)
        if "character_looking" in visual_cues["gaze_or_action"] and "reaction_insert" not in affordances:
            affordances.append("reaction_insert")
    else:
        if "standalone_playback" not in affordances:
            affordances.append("standalone_playback")
        if "mashup_segment" not in affordances:
            affordances.append("mashup_segment")
    if rights_state == "RIGHTS_VERIFIED" and "twin_lora_training" not in affordances:
        affordances.append("twin_lora_training")

    intervals = _extract_decomposed_intervals(video_id, eff_dur, ask, index_doc)
    if intervals and "chapter_anchor" not in affordances:
        affordances.append("chapter_anchor")

    norm_vis = (visibility or "unlisted").strip().lower()
    # FMA-01 / Master Architecture line 82: Unlisted contributions & cutaway clips stay principal_only.
    visibility_scope = "public" if (norm_vis == "public" and asset_role != "cutaway_clip") else "principal_only"

    foundup_map = match_indexed_video_to_foundups(
        channel_id=channel_id,
        title=title,
        description=summary_text or description,
        channel_key=channel_key,
        topics=topics,
        visual_tags=[visual_cues["shot_type"], *visual_cues["gaze_or_action"], visual_cues["mood"]],
        catalog_path=catalog_path,
    )

    search_keywords: List[str] = []
    for tok in [
        video_id,
        channel_key,
        asset_role,
        "cutaway" if asset_role == "cutaway_clip" else "",
        "clips" if (asset_role == "cutaway_clip" or in_clips_playlist) else "",
        "b-roll" if asset_role == "cutaway_clip" else "",
        visual_cues["shot_type"],
        visual_cues["mood"],
        visual_cues["audio_profile"],
        *visual_cues["gaze_or_action"],
        *affordances,
        *topics,
    ]:
        clean = str(tok or "").strip()
        if clean and clean.casefold() not in {k.casefold() for k in search_keywords}:
            search_keywords.append(clean)

    return {
        "schema_version": FACET_SCHEMA_VERSION,
        "video_id": video_id,
        "channel_key": (channel_key or "").strip().lower(),
        "channel_id": channel_id,
        "title": title,
        "duration_sec": round(float(eff_dur), 3) if eff_dur is not None else None,
        "content_type": norm_ct,
        "visibility": norm_vis,
        "visibility_scope": visibility_scope,
        "in_clips_playlist": in_clips_playlist,
        "asset_role": asset_role,
        "exclude_from_public_schedule": asset_role == "cutaway_clip",
        "rights_state": rights_state,
        "topics": topics,
        "visual_cues": visual_cues,
        "reuse_affordances": affordances,
        "decomposed_intervals": intervals,
        "foundup_mappings": foundup_map,
        "search_keywords": search_keywords,
    }


def build_fractal_mall_ask_prompt(
    title: str,
    video_id: str,
    *,
    content_type: str = "upload",
    duration_sec: Optional[float] = None,
    in_clips_playlist: bool = False,
    channel_entry: Optional[Mapping[str, Any]] = None,
    winning_topics: Sequence[str] = (),
) -> str:
    """Build a single-line Ask Studio JSON prompt capturing SEO + Fractal Mall visual/cutaway facets.

    Preserves 100% compatibility with ``video_indexer.src.ask_answer.answer_summary`` while
    adding ``asset_role``, ``visual_cues``, and ``reuse_affordances`` for 0102/012 Fractal Mall search.
    """
    safe_title = " ".join((title or "").split()).replace('"', "'")
    is_short_clip = bool(in_clips_playlist or (content_type == "upload" and duration_sec is not None and duration_sec < 60.0))
    role_hint = (
        'This is a short horizontal building-block cutaway clip (<60s or in the "clips" playlist): '
        'set "asset_role":"cutaway_clip" and describe exact camera framing, whether a character is looking/reacting, '
        "environment, motion, and ambient sound so 0102 can discover it as B-roll or training material."
        if is_short_clip
        else f"Format is {'YouTube Short (9:16)' if content_type == 'short' else 'Long-Form Video (16:9)'}: "
             "capture both searchable spoken topics and key visual scenes/character actions for Fractal Mall discovery."
    )
    ch_clause = ""
    if isinstance(channel_entry, Mapping) and channel_entry.get("name"):
        ch_name = " ".join(str(channel_entry["name"]).split()).replace('"', "'")
        ch_clause = f" Channel is {ch_name}."
    winners = [" ".join(str(t).split()).replace('"', "'") for t in winning_topics if str(t or "").strip()][:4]
    win_clause = f" Note factual overlap with channel themes ({', '.join(winners)}) when present." if winners else ""

    return (
        f'Analyze video "{safe_title}" (video id {video_id}, studio.youtube.com/video/{video_id}) '
        f"for YouTube SEO and FoundUps Fractal Mall 0102 clip/scene discovery. {role_hint}{ch_clause}{win_clause} "
        "Never invent links or URLs; ground timestamps at 0:00 in real audio/visual content. "
        f'Respond ONLY with valid JSON: {{"source_video_id":"{video_id}",'
        '"content_category":"...","asset_role":"cutaway_clip|short|standalone_upload|livestream_archive",'
        '"topics":["..."],"suggested_title":"...","viewer_description":"...",'
        '"visual_cues":{"shot_type":"...","gaze_or_action":["..."],"environment":"...","mood":"...","audio_profile":"..."},'
        '"reuse_affordances":["cutaway_broll","reaction_insert","mashup_segment"],'
        '"segments":[{"time":"0:00","topic":"...","summary":"..."}]}'
    )
