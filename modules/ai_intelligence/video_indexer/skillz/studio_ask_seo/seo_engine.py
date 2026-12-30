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

__all__ = [
    "audit_video_seo",
    "build_seo_ask_prompt",
    "build_youtube_chapters",
    "compose_seo_copy",
    "execute_skill",
    "load_channel_rsi_signals",
    "select_related_longform_video",
    "seo_enhance_enabled",
]


async def execute_skill(
    *,
    action: str = "audit",
    title: str = "",
    description: str = "",
    video_id: str = "",
    channel_key: str = "",
    content_type: str = "short",
    index: Optional[Dict[str, Any]] = None,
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
        }

    return {"ok": False, "error": f"unknown_action:{act}"}
