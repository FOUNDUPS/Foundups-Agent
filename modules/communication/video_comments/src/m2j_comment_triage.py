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

OWNED_STUDIO_CHANNEL_IDS: frozenset[str] = frozenset({
    "UC-LSSlOZwpGIRIYihaz8zCw",  # Move2Japan
    "UCfHM9Fw9HD-NwiS0seD_oIA",  # UnDaoDu
    "UCSNTUXjAgpd4sgWYP0xoJgw",  # FoundUps
    "UCVSmg5aOhP4tnQ9KFUg97qA",  # antifaFM
})


def sanitize_author_channel_id(
    raw_cid: Optional[str],
    target_channel_id: Optional[str] = None,
    is_owned_author: bool = False,
) -> Optional[str]:
    """Reject Studio receiving-channel `UC...` leaks onto third-party commenters."""
    if not isinstance(raw_cid, str):
        return None
    cid = raw_cid.strip()
    if not cid.startswith("UC") or len(cid) != 24:
        return None
    if target_channel_id and cid == target_channel_id.strip() and not is_owned_author:
        return None
    if cid in OWNED_STUDIO_CHANNEL_IDS and not is_owned_author:
        return None
    return cid


def allow_comment_dossier_capture(
    surface: str,
    author_channel_id: Optional[str],
    target_channel_id: Optional[str],
    author_name: Optional[str],
    text: str,
) -> Optional[str]:
    """Return rejection reason if a video_comment event must not write to Member dossier logs."""
    if surface != "video_comment":
        return None
    if sanitize_author_channel_id(author_channel_id, target_channel_id, is_owned_author=False) is None:
        return "receiving_or_owned_channel_id_rejected"
    if extra_hostile_troll_score(text, str(author_name or "")) >= 0.8:
        return "hostile_troll_override"
    return None


def resolve_worktree_memory_roots(repo_root: Path) -> Tuple[Path, ...]:
    """Return unique candidate roots (`repo_root`, `YT_PRIMARY_REPO_ROOT`, runtime `Path.cwd()`) for memory DBs."""
    roots = [repo_root]
    env_root = os.getenv("YT_PRIMARY_REPO_ROOT", "").strip()
    extras = ([Path(env_root)] if env_root else []) + ([] if "PYTEST_CURRENT_TEST" in os.environ else [Path.cwd()])
    for extra in extras:
        try:
            r = extra.resolve()
            if r not in [p.resolve() for p in roots]:
                roots.append(extra)
        except Exception:
            pass
    return tuple(roots)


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
            [
                str(lms_bin), "load", model_id, "-y", "--identifier", model_id,
                "--ttl", "3600", "--gpu", "max", "--context-length", "4096", "--parallel", "1",
            ],
            capture_output=True, text=True, timeout=35, check=False, creationflags=cflags,
        )
        return proc.returncode == 0
    except Exception:
        return False


def is_hostile_troll_override(
    comment_text: str, author_name: str, author_channel_id: Optional[str] = None
) -> bool:
    """Return True when hostile troll handle/slurs must override unverified DOM/name mod flags."""
    if extra_hostile_troll_score(comment_text, author_name) < 0.8:
        return False
    clean_cid = sanitize_author_channel_id(author_channel_id, None, is_owned_author=False)
    if clean_cid:
        try:
            from modules.communication.video_comments.src.foundup_member_dossier import (
                classify_foundup_member_or_delegate,
            )
            if classify_foundup_member_or_delegate(clean_cid) is not None:
                return False
        except Exception:
            pass
    return True


def _resolve_dossier_for_row(
    processor: Any, effective_cid: Optional[str], mod_hint: Optional[str],
    comment_data: Dict[str, Any], results: Dict[str, Any],
) -> Tuple[Optional[str], Optional[Dict[str, str]]]:
    if not (processor.check_moderators and (effective_cid or mod_hint)):
        return effective_cid, None
    try:
        from modules.communication.video_comments.src.foundup_member_dossier import (
            classify_foundup_member_or_delegate,
            resolve_member_channel_id,
        )
        chat_dbs = getattr(getattr(processor, "mod_lookup", None), "chat_db_paths", ()) or ()
        resolved_cid = resolve_member_channel_id(effective_cid, author_handle=mod_hint, chat_db_paths=chat_dbs)
        resolved_cid = sanitize_author_channel_id(
            resolved_cid, getattr(processor, "target_channel_id", None), bool(results.get("owned_channel_detected"))
        )
        if resolved_cid:
            effective_cid = resolved_cid
            comment_data["_resolved_author_channel_id"] = resolved_cid
            results["commenter_channel_id"] = resolved_cid
        return effective_cid, classify_foundup_member_or_delegate(effective_cid)
    except Exception:
        return effective_cid, None


def resolve_row_member_and_role(
    processor: Any, comment_data: Dict[str, Any], results: Dict[str, Any]
) -> Optional[Dict[str, str]]:
    """Resolve Member/Delegate `UC...` ID without mutating `comment_data['channel_id']`."""
    mod_hint = comment_data.get("author_name") or comment_data.get("author_handle")
    is_owned = bool(results.get("owned_channel_detected"))
    target_cid = getattr(processor, "target_channel_id", None)
    raw_direct = sanitize_author_channel_id(comment_data.get("channel_id"), target_cid, is_owned)
    raw_poly = sanitize_author_channel_id(comment_data.get("polymer_author_channel_id"), target_cid, is_owned)
    if comment_data.get("polymer_author_channel_id") and raw_poly is None:
        comment_data["polymer_author_channel_id"] = None
    effective_cid = raw_direct or raw_poly
    results["commenter_channel_id"] = effective_cid
    if effective_cid:
        comment_data["_resolved_author_channel_id"] = effective_cid
    effective_cid, dossier_role = _resolve_dossier_for_row(processor, effective_cid, mod_hint, comment_data, results)
    if not is_owned and dossier_role is None and extra_hostile_troll_score(comment_data.get("text", ""), mod_hint or "") >= 0.8:
        comment_data["is_mod"] = False
        comment_data["is_hostile_troll"] = True
        results["moderator_detected"] = False
        return None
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
    """Remove prior mistaken Creator Like and/or Heart if a classified troll row has active reactions."""
    if not (dom_threads_accessible and processor.use_dom):
        return
    for action, res_key in (("like", "troll_unliked"), ("heart", "troll_unhearted")):
        try:
            if processor._read_action_ui_state(comment_idx, action).pressed:
                await processor.click_element_dom(comment_idx, action)
                results[res_key] = True
                logger.info("  [PRE-EVAL] ✊ Removed prior mistaken %s from troll comment", action.upper())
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
