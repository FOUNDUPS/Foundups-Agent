# -*- coding: utf-8 -*-
"""Move2Japan Comment Triage, LM Studio Auto-Start, Cooldown Guard & Hostile Troll Mockery Helpers.

Extracted under WSP 62 (<500 LOC file, <=50 LOC per function) to keep existing video_comments
owners net-negative in line count while enforcing:
  1. Zero-comment / unfinished-inbox 012 Digital Twin break suppression + optional comment cap.
  2. Automatic `lms server start --port 1234` + `qwen3.5-4b` co-residency check.
  3. Polymer `__data` + unambiguous handle-to-UC Member/Delegate resolution (`_resolved_author_channel_id`).
  4. Hostile troll detection (`@DeusVult85`, slurs/dogwhistles), prior-like un-toggling, and online/offline mockery.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import subprocess
from typing import Any, Callable, Dict, Optional, Tuple
import urllib.request

logger = logging.getLogger(__name__)

HOSTILE_TROLL_PATTERNS: Tuple[str, ...] = (
    "white guilt", "gay af", "cringe", "woke garbage", "woke trash",
    "woke mind virus", "libtard", "democrap", "commie", "cuck",
    "soyboy", "soy boy", "beta male", "trash channel", "garbage channel",
    "clown channel", "pathetic", "delusional", "deport",
)

HOSTILE_TROLL_HANDLES: Tuple[str, ...] = (
    "deusvult", "deus_vult", "1488", "groyper", "whitepower", "antiwoke",
)


def should_suppress_comment_break(
    comments_processed: int, stats: Optional[Dict[str, Any]] = None
) -> bool:
    """Return True when a post-session 012 comment break MUST NOT be rolled."""
    if int(comments_processed or 0) <= 0:
        return True
    if isinstance(stats, dict) and stats.get("all_processed") is False:
        return True
    return False


def apply_comment_break_cap(c_until: float, state: Dict[str, Any], now_val: float) -> float:
    """Cap `surface='comments'` break horizon when `YT_012_COMMENT_MAX_BREAK_SEC` is configured."""
    raw_cap = os.getenv("YT_012_COMMENT_MAX_BREAK_SEC", "").strip()
    if not raw_cap or c_until <= 0.0:
        return c_until
    try:
        cap_s = max(60.0, float(raw_cap))
        c_started = float(state.get("on_break_started_at") or state.get("last_updated") or now_val)
        return min(c_until, c_started + cap_s)
    except ValueError:
        return c_until


def _fetch_lms_models(api_url: str, timeout: float = 2.5) -> Optional[Dict[str, Any]]:
    with urllib.request.urlopen(api_url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="ignore"))


def ensure_lmstudio_model_resident(tars_api_url: str, model_id: str) -> bool:
    """Start LM Studio local HTTP server if offline and ensure `model_id` is loaded."""
    lms_candidates = (
        Path(os.getenv("USERPROFILE", "")) / ".lmstudio" / "bin" / ("lms.exe" if os.name == "nt" else "lms"),
        Path.home() / ".lmstudio" / "bin" / ("lms.exe" if os.name == "nt" else "lms"),
    )
    lms_bin = next((p for p in lms_candidates if p.is_file()), None)
    cflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
    api_url = f"{tars_api_url.rstrip('/')}/api/v0/models"
    try:
        payload = _fetch_lms_models(api_url, timeout=2.5)
    except Exception:
        if lms_bin is None:
            return False
        logger.info("[DAE-MODEL] LM Studio HTTP server offline — starting via 'lms server start'...")
        try:
            subprocess.run(
                [str(lms_bin), "server", "start", "--port", "1234"],
                capture_output=True, text=True, timeout=25, check=False, creationflags=cflags,
            )
            payload = _fetch_lms_models(api_url, timeout=3.5)
        except Exception as exc:
            logger.warning("[DAE-MODEL] LM Studio server start failed: %s", type(exc).__name__)
            return False
    entries = payload.get("data") if isinstance(payload, dict) else None
    target = next((m for m in (entries or ()) if isinstance(m, dict) and m.get("id") == model_id), None)
    if not target:
        return False
    if target.get("state") == "loaded":
        return True
    if lms_bin is None:
        return False
    try:
        proc = subprocess.run(
            [str(lms_bin), "load", model_id, "-y", "--gpu", "max", "--context-length", "4096", "--parallel", "1"],
            capture_output=True, text=True, timeout=35, check=False, creationflags=cflags,
        )
        return proc.returncode == 0
    except Exception:
        return False


def resolve_row_member_and_role(
    processor: Any, comment_data: Dict[str, Any], results: Dict[str, Any]
) -> Optional[Dict[str, str]]:
    """Resolve Member/Delegate `UC...` ID without mutating `comment_data['channel_id']`."""
    mod_hint = comment_data.get("author_name") or comment_data.get("author_handle")
    effective_cid = comment_data.get("channel_id") or comment_data.get("polymer_author_channel_id")
    if effective_cid:
        comment_data["_resolved_author_channel_id"] = effective_cid
        if not results.get("commenter_channel_id"):
            results["commenter_channel_id"] = effective_cid
    dossier_role = None
    if processor.check_moderators and (effective_cid or mod_hint):
        try:
            from modules.communication.video_comments.src.foundup_member_dossier import (
                classify_foundup_member_or_delegate,
                resolve_member_channel_id,
            )
            resolved_cid = resolve_member_channel_id(effective_cid, author_handle=mod_hint)
            if resolved_cid:
                effective_cid = resolved_cid
                comment_data["_resolved_author_channel_id"] = resolved_cid
                results["commenter_channel_id"] = resolved_cid
            dossier_role = classify_foundup_member_or_delegate(effective_cid)
        except Exception:
            dossier_role = None
    if dossier_role is not None:
        processor.stats["moderators_detected"] += 1
        results.update(
            moderator_detected=True,
            moderator_name=mod_hint or effective_cid,
            foundups_role=dossier_role["foundups_role"],
        )
        comment_data["is_mod"] = True
        return dossier_role
    if processor.check_moderators and processor.mod_lookup and (effective_cid or mod_hint):
        try:
            is_mod, mod_name = processor.mod_lookup.is_active_moderator(
                effective_cid, activity_window_minutes=10, username=mod_hint
            )
        except TypeError:
            is_mod, mod_name = processor.mod_lookup.is_active_moderator(
                effective_cid or mod_hint, activity_window_minutes=10
            )
        if is_mod:
            processor.stats["moderators_detected"] += 1
            results.update(moderator_detected=True, moderator_name=mod_name)
            comment_data["is_mod"] = True
            return None
    results["moderator_detected"] = False
    return None


async def untoggle_mistaken_troll_like(
    processor: Any, comment_idx: int, dom_threads_accessible: bool, results: Dict[str, Any]
) -> None:
    """Remove a prior mistaken Creator Like if a classified troll row is currently liked."""
    if not (dom_threads_accessible and processor.use_dom):
        return
    try:
        if processor._read_action_ui_state(comment_idx, "like").pressed:
            await processor.click_element_dom(comment_idx, "like")
            results["troll_unliked"] = True
            logger.info("  [PRE-EVAL] ✊ Removed prior mistaken LIKE from troll comment")
    except Exception:
        pass


def extra_hostile_troll_score(comment_text: str, author_name: str) -> float:
    """Return additional troll score for alt-right/slur/anti-channel handles & phrases."""
    text_low = (comment_text or "").lower()
    name_low = (author_name or "").lower()
    score = 0.85 if any(p in text_low for p in HOSTILE_TROLL_PATTERNS) else 0.0
    if any(h in name_low for h in HOSTILE_TROLL_HANDLES):
        score = min(1.0, score + 0.55)
    return score


def _special_tier_guidance(semantic_tier: Any, semantic_context: Any) -> Optional[Tuple[str, int]]:
    is_hostile = isinstance(semantic_context, dict) and semantic_context.get("is_hostile_troll") is True
    is_member = isinstance(semantic_context, dict) and bool(semantic_context.get("foundups_member_or_delegate"))
    if semantic_tier == 0:
        if is_hostile:
            return (
                'Write ONE short, witty, sharp creator mock challenge (e.g. "Haha, is this the best you can do?" '
                "or playfully asking which actual point in their comment they think holds up), using ONLY words/concepts "
                "present in their own comment. Do NOT claim personal facts and do NOT use slurs.",
                0,
            )
        return (
            "Write ONE short, calm Socratic question asking the commenter which specific point they are challenging, "
            "using ONLY concepts present in their own comment. Do NOT claim personal facts and do NOT use slurs or insults.",
            0,
        )
    if semantic_tier == 2 and is_member:
        return (
            "Write ONE short, warm, appreciative creator reply to a trusted FoundUps Member / Delegate, engaging directly "
            "with what they wrote in TODAY's comment using ONLY supplied facts. Do not invent external facts, dates or links. "
            "No mockery or forced slogan.",
            2,
        )
    return None


def select_semantic_tier_guidance(
    semantic_tier: Any,
    semantic_context: Any,
    assessed_intent: Any,
    friendly_tone: str,
    personality_name: Any,
) -> Tuple[str, int]:
    """Select writer guidance & writer tier for `reply_surface == 'comments'`."""
    special = _special_tier_guidance(semantic_tier, semantic_context)
    if special is not None:
        return special
    if assessed_intent == "appreciation":
        return (
            "Write ONE short, warm thank-you sentence acknowledging ONLY what the commenter praised in TODAY's comment. "
            "Do not mention unrelated topics from prior notes, do not ask unrelated questions, and do not add slogans. "
            "No mockery or forced slogan.",
            1,
        )
    if assessed_intent == "opinion":
        return (
            "Write ONE short neutral acknowledgment naming ONLY the exact topics the commenter listed in their comment, "
            "followed by ONE short open question asking which of those topics they think comes first. Never claim agreement, "
            "public opinion, or external facts. No mockery or forced slogan.",
            1,
        )
    return (
        "Answer the meaning and question recorded in the assessment using ONLY supplied facts. If facts are absent, ask one "
        "short open question grounded strictly in the commenter's own terms without stating what the video covered or omitted. "
        "Never assume agreement or hostility from identity, keywords or a political name. No mockery or forced slogan. "
        "The receiving channel personality affects friendly tone only: "
        + str({"name": personality_name, "tone": friendly_tone}),
        1,
    )


def offline_tier_skill_reply(
    generator: Any,
    comment_text: str,
    author_name: str,
    author_channel_id: Optional[str],
    semantic_tier: Any,
    target_channel_id: Optional[str],
    recent_replies: Any,
    publishable_fn: Callable[[Optional[str]], bool],
) -> Optional[str]:
    """Deterministic Tier-0 mockery & Tier-2 Member appreciation when LLM route is offline."""
    if semantic_tier == 0:
        skill_tag, candidate, src = "skill_0", "Haha, is this the best you can do? 😂 #FFCPLN", "skill_0:contextual_mockery"
        s0 = getattr(generator, "skill_0", None)
        pool = list(getattr(s0, "TROLL_RESPONSES", ())) if s0 is not None else []
    elif semantic_tier == 2:
        skill_tag, candidate, src = "skill_2", "Appreciate you holding the line! 🛡️ #FFCPLN", "skill_2:member_delegate_appreciation"
        s2 = getattr(generator, "skill_2", None)
        pool = list(getattr(s2, "MOD_RESPONSES", ())) if s2 is not None else []
    else:
        return None
    chosen = next(
        (c for c in [candidate, *pool] if publishable_fn(c) and " ".join(c.lower().split()) not in recent_replies),
        None,
    )
    if not chosen:
        return None
    generator._last_llm_source = src
    generator._current_generation_context = {
        "comment": comment_text, "author": author_name, "author_channel_id": author_channel_id,
        "receiving_channel_id": target_channel_id, "reply_surface": "comments",
        "deterministic_tier_skill": skill_tag,
    }
    return chosen


def approve_offline_tier_review(
    reply_surface: str, result_reason: Optional[str], prompt_json: str
) -> Optional[Dict[str, Any]]:
    """Approve publishable deterministic Tier-0/Tier-2 skill reply when LLM review is offline."""
    if reply_surface != "comments" or result_reason != "route_unavailable":
        return None
    gen_ctx = (json.loads(prompt_json).get("supplied_generation_context") or {})
    skill_tag = gen_ctx.get("deterministic_tier_skill")
    if skill_tag in {"skill_0", "skill_2"}:
        return {
            "approved": True,
            "reason": "deterministic_tier_skill_offline_approved",
            "review_provider": "deterministic_skill",
            "review_model": skill_tag,
            "review_route_id": "deterministic_tier_offline",
        }
    return None
