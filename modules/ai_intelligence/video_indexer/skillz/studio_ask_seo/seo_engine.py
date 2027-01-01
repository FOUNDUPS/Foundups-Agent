# -*- coding: utf-8 -*-
"""WRE SKILLz entrypoint for `studio_ask_seo` (delegates to canonical `copy_review` owners per WSP 84)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from modules.ai_intelligence.video_indexer.src.ask_answer import description_payload
from modules.ai_intelligence.video_indexer.src.copy_review import (
    audit_video_seo,
    build_seo_ask_prompt,
    build_youtube_chapters,
    compose_seo_copy,
    load_channel_rsi_signals,
    select_related_longform_video,
    seo_enhance_enabled,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_contract import (
    NAMED_CHANNEL_SEO_PRIORITY,
    build_channel_studio_ask_prompt,
    compare_matched_channel_cohort,
    normalize_studio_insights_observation,
    order_channels_by_seo_priority,
    parse_vtt_cues,
    stage_description_hashtag_append,
    validate_ask_clip_proposals,
    validate_public_ask_prompt_and_copy,
    verify_owner_hashtag_save_approval,
    verify_vtt_source_provenance,
)
from modules.ai_intelligence.video_indexer.src.studio_ask_uitars_workflow import (
    StudioAskUITarsWorkflowRunner,
    run_studio_ask_uitars_workflow,
)

__all__ = [
    "NAMED_CHANNEL_SEO_PRIORITY",
    "StudioAskUITarsWorkflowRunner",
    "audit_video_seo",
    "build_channel_studio_ask_prompt",
    "build_seo_ask_prompt",
    "build_youtube_chapters",
    "compare_matched_channel_cohort",
    "compose_seo_copy",
    "execute_skill",
    "load_channel_rsi_signals",
    "normalize_studio_insights_observation",
    "order_channels_by_seo_priority",
    "parse_vtt_cues",
    "run_studio_ask_uitars_workflow",
    "select_related_longform_video",
    "seo_enhance_enabled",
    "stage_description_hashtag_append",
    "validate_ask_clip_proposals",
    "validate_public_ask_prompt_and_copy",
    "verify_owner_hashtag_save_approval",
    "verify_vtt_source_provenance",
]


async def execute_skill(
    *,
    action: str = "audit",
    title: str = "",
    description: str = "",
    video_id: str = "",
    channel_key: str = "",
    channel_id: str = "",
    content_type: str = "short",
    index: Optional[Dict[str, Any]] = None,
    **kwargs: Any,
) -> Dict[str, Any]:
    """Entrypoint for WRE / CLI invocations of `studio_ask_seo`."""
    from modules.infrastructure.shared_utilities.youtube_channel_registry import get_channel_by_key

    act = (action or "audit").strip().lower()
    if act == "audit":
        issues = audit_video_seo(
            title, description, video_id=video_id, content_type=content_type, index=index
        )
        return {"ok": True, "video_id": video_id, "issues": issues, "needs_enhancement": bool(issues)}

    if act == "build_prompt":
        entry = get_channel_by_key(channel_key) if channel_key else None
        rsi = load_channel_rsi_signals(channel_key) if channel_key else {}
        prompt = build_seo_ask_prompt(
            title,
            video_id,
            content_type=content_type,
            channel_entry=entry,
            winning_topics=rsi.get("winning_topics") or (),
        )
        return {"ok": True, "video_id": video_id, "prompt": prompt}

    if act == "compose_copy":
        if not isinstance(index, dict) or not channel_key:
            return {"ok": False, "error": "index_and_channel_key_required"}
        payload = description_payload(index, video_id, channel_key)
        issues = audit_video_seo(
            title, description, video_id=video_id, content_type=content_type, index=index
        )
        new_title, new_desc = compose_seo_copy(
            title, description, payload, video_id, content_type=content_type, seo_issues=issues
        )
        return {
            "ok": True,
            "video_id": video_id,
            "issues": issues,
            "new_title": new_title,
            "new_description": new_desc,
        }

    if act == "select_related":
        match = select_related_longform_video(
            channel_key, video_id, index, short_title=title
        )
        return {"ok": True, "video_id": video_id, "related": match}

    if act == "ask_title_desc_question":
        entry = get_channel_by_key(channel_key) if channel_key else None
        rsi = load_channel_rsi_signals(channel_key) if channel_key else {}
        issues = audit_video_seo(
            title, description, video_id=video_id, content_type=content_type, index=index
        )
        title_issues = [
            iss for iss in issues
            if iss.startswith("title_") or iss.startswith("seo_title_")
        ]
        desc_issues = [
            iss for iss in issues
            if iss in {
                "description_missing",
                "seo_description_thin",
                "seo_chapters_missing",
                "seo_highlight_description_inherited",
                "seo_hashtags_missing",
            }
        ]
        prompt = build_seo_ask_prompt(
            title,
            video_id,
            content_type=content_type,
            channel_entry=entry,
            winning_topics=rsi.get("winning_topics") or (),
        )
        return {
            "ok": True,
            "video_id": video_id,
            "needs_title_upgrade": bool(title_issues),
            "needs_description_upgrade": bool(desc_issues),
            "issues": issues,
            "ask_prompt": prompt,
            "prompt": prompt,
        }

    if act == "build_channel_public_prompt":
        entry = get_channel_by_key(channel_key) if channel_key else None
        resolved_ch_id = channel_id or str((entry or {}).get("id") or "")
        try:
            prompt = build_channel_studio_ask_prompt(
                channel_id=resolved_ch_id,
                channel_key=channel_key,
                video_id=video_id,
                title=title,
                mode=str(kwargs.get("prompt_mode") or "hashtags_and_clips"),
                has_local_japan_example=bool(kwargs.get("has_local_japan_example", False)),
            )
        except ValueError as exc:
            return {"ok": False, "video_id": video_id, "error": str(exc)}
        return {"ok": True, "video_id": video_id, "channel_id": resolved_ch_id, "prompt": prompt}

    if act == "stage_hashtag_append_draft":
        entry = get_channel_by_key(channel_key) if channel_key else None
        resolved_ch_id = channel_id or str((entry or {}).get("id") or "")
        baseline = kwargs.get("baseline_snapshot") or {
            "channel_id": resolved_ch_id,
            "video_id": video_id,
            "title": title,
            "description": description,
            "visibility": kwargs.get("visibility", "Unknown"),
        }
        current = kwargs.get("current_snapshot") or baseline
        return stage_description_hashtag_append(
            channel_id=resolved_ch_id,
            channel_key=channel_key,
            video_id=video_id,
            baseline_snapshot=baseline,
            current_snapshot=current,
            recommended_hashtags=kwargs.get("recommended_hashtags") or (),
            proposed_title=kwargs.get("proposed_title"),
            owner_title_locked=kwargs.get("owner_title_locked"),
        )

    if act == "normalize_studio_insights":
        entry = get_channel_by_key(channel_key) if channel_key else None
        resolved_ch_id = channel_id or str((entry or {}).get("id") or "")
        fmt = "long_form" if content_type == "upload" else ("long_form" if content_type == "long_form" else "short")
        obs = normalize_studio_insights_observation(
            channel_id=resolved_ch_id,
            video_id=video_id,
            content_format=fmt,
            age_window=str(kwargs.get("age_window") or "7d"),
            raw_metrics=kwargs.get("raw_metrics") or {},
        )
        return {"ok": True, "video_id": video_id, "observation": obs}

    if act == "validate_ask_clip_proposals":
        entry = get_channel_by_key(channel_key) if channel_key else None
        resolved_ch_id = channel_id or str((entry or {}).get("id") or "")
        vtt_text = str(kwargs.get("vtt_text") or "")
        vtt_cues = kwargs.get("vtt_cues")
        if vtt_cues is None and vtt_text:
            vtt_cues = parse_vtt_cues(vtt_text)
        return validate_ask_clip_proposals(
            channel_id=resolved_ch_id,
            source_video_id=video_id,
            proposals=kwargs.get("proposals") or (),
            vtt_cues=vtt_cues,
            vtt_text=vtt_text,
            vtt_provenance=kwargs.get("vtt_provenance"),
            media_duration_sec=float(kwargs.get("media_duration_sec") or 0.0),
            audio_mode=str(kwargs.get("audio_mode") or "narration_only"),
            authorized_music_asset_id=kwargs.get("authorized_music_asset_id"),
            consumed_lineages=kwargs.get("consumed_lineages") or (),
        )

    if act == "run_uitars_8step_workflow":
        driver = kwargs.pop("driver", None)
        if driver is None:
            return {"ok": False, "error": "driver_required"}
        entry = get_channel_by_key(channel_key) if channel_key else None
        resolved_ch_id = channel_id or str((entry or {}).get("id") or "")
        fmt = "long_form" if content_type in {"upload", "long_form"} else "short"
        return await run_studio_ask_uitars_workflow(
            driver,
            channel_id=resolved_ch_id,
            channel_key=channel_key,
            video_id=video_id,
            content_format=fmt,
            **kwargs,
        )

    return {"ok": False, "error": f"unknown_action:{act}"}
