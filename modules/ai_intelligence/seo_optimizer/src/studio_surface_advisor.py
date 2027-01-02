# -*- coding: utf-8 -*-
"""YouTube Studio Surface Advisor, Ecosystem SEO Linker, & Cross-DAE Switchboard Cube.

Implements 012's LEGO-to-Cube Studio & Cross-DAE Intelligence layer:
  1. Studio Sidebar LEGO Surfaces (`Dashboard`, `Insights`, `Content detection`, `Audio library`):
     - Context-implicit Ask Gemini Studio prompt builders + read-only DOM/UI-TARS surface readers.
  2. Empty-Description Detector (`is_studio_row_description_missing`):
     - Catches public Shorts/videos with empty descriptions (e.g. `N9l49lvkSzA` on HornetHunter.com)
       even when view count exceeds the low-view bottom-quartile cutoff.
  3. Ecosystem SEO Domain Linker (`weave_ecosystem_seo_links`):
     - Weaves `https://foundups.com` and `https://mtrout.com` (+ channel brand website such as
       `https://hornethunter.com`) into non-COPPA SEO descriptions before `[Ask Studio video index ...]`.
  4. Cross-DAE Switchboard Cube (`emit_dae_cube_signal`):
     - Data-driven triggering across `Comments DAE` -> `Scheduler DAE` -> `SEO DAE` ->
       `Social DAE` -> `Video Lab DAE` -> `Auto-Researcher WRE PatternMemory RSI` (WSP 48 / WSP 77).

WSP Compliance: WSP 3, WSP 15, WSP 48, WSP 62 (<500 LOC), WSP 71, WSP 77, WSP 91.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Sequence

logger = logging.getLogger(__name__)

ECOSYSTEM_DEFAULT_URLS: tuple[str, ...] = (
    "https://foundups.com",
    "https://mtrout.com",
)

STUDIO_SURFACES: Dict[str, str] = {
    "dashboard": "",
    "insights": "/analytics/tab-research",
    "content_detection": "/copyright",
    "audio_library": "/music",
}

_EMPTY_DESC_MARKERS = frozenset({
    "",
    "add description",
    "no description",
    "add a description",
})


def is_studio_row_description_missing(row: Optional[Dict[str, Any]]) -> bool:
    """Return True when a Studio Content row explicitly indicates an empty/missing description."""
    if not isinstance(row, dict):
        return False
    if "description_text" not in row:
        return False
    raw = " ".join(str(row.get("description_text") or "").strip().split()).casefold()
    return raw in _EMPTY_DESC_MARKERS


def ecosystem_links_enabled() -> bool:
    return os.getenv("YT_SEO_ECOSYSTEM_LINKS_ENABLED", "1").strip().lower() not in {"0", "false", "no", "off"}


def resolve_channel_ecosystem_links(
    *,
    channel_id: str = "",
    channel_key: str = "",
    channel_entry: Optional[Dict[str, Any]] = None,
) -> List[str]:
    """Return deduplicated ecosystem URLs (`foundups.com`, `mtrout.com`, + channel brand URL) for non-COPPA channels."""
    if not ecosystem_links_enabled():
        return []
    entry = dict(channel_entry or {})
    try:
        from modules.infrastructure.shared_utilities.youtube_channel_registry import (
            get_channel_by_id,
            get_channel_by_key,
            is_coppa_kids_channel,
        )
        if not entry:
            entry = (
                (get_channel_by_id(channel_id) if channel_id else None)
                or (get_channel_by_key(channel_key) if channel_key else None)
                or {}
            )
        if is_coppa_kids_channel(channel_id=channel_id, channel_key=channel_key, channel_entry=entry):
            return []
    except Exception:
        if (entry.get("shorts") or {}).get("made_for_kids") is True:
            return []

    candidates: List[str] = []
    brand = str(entry.get("description_website") or "").strip()
    key_low = (channel_key or str(entry.get("key") or "")).strip().lower()
    if not brand and key_low == "hornethunter":
        brand = "https://hornethunter.com"
    elif not brand and key_low == "antifafm":
        brand = "https://antifafm.com"
    if brand.startswith(("https://", "http://")):
        candidates.append(brand.rstrip("/"))
    candidates.extend(ECOSYSTEM_DEFAULT_URLS)

    deduped: List[str] = []
    seen = set()
    for url in candidates:
        norm = url.rstrip("/").casefold()
        if norm not in seen:
            seen.add(norm)
            deduped.append(url)
    return deduped


def weave_ecosystem_seo_links(
    description: str,
    *,
    channel_id: str = "",
    channel_key: str = "",
    channel_entry: Optional[Dict[str, Any]] = None,
) -> str:
    """Weave `https://foundups.com` & `https://mtrout.com` (+ brand URL) before `[Ask Studio video index ...]`."""
    raw = str(description or "")
    links = resolve_channel_ecosystem_links(
        channel_id=channel_id, channel_key=channel_key, channel_entry=channel_entry
    )
    if not links:
        return raw

    ask_marker = "[Ask Studio video index "
    head, sep, tail = raw.partition(ask_marker)
    existing_low = head.casefold()
    missing = [u for u in links if u.rstrip("/").casefold() not in existing_low]
    if not missing:
        return raw

    link_line = "Explore more: " + " | ".join(missing)
    head_clean = head.rstrip()
    updated_head = f"{head_clean}\n\n{link_line}" if head_clean else link_line
    if sep:
        return f"{updated_head}\n\n{sep}{tail}"
    return updated_head


def studio_surface_url(channel_id: str, surface: str) -> str:
    """Build canonical YouTube Studio URL for `dashboard`, `insights`, `content_detection`, or `audio_library`."""
    cid = str(channel_id or "").strip()
    if not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", cid):
        raise ValueError(f"Invalid channel_id: {channel_id!r}")
    key = str(surface or "").strip().lower()
    if key not in STUDIO_SURFACES:
        raise ValueError(f"Unsupported Studio surface: {surface!r}")
    return f"https://studio.youtube.com/channel/{cid}{STUDIO_SURFACES[key]}"


def build_studio_surface_ask_prompt(
    surface: str,
    *,
    channel_name: str = "",
    winning_topics: Sequence[str] = (),
) -> str:
    """Build a concise, context-implicit Ask Gemini Studio prompt for each Studio sidebar module."""
    key = str(surface or "").strip().lower()
    ch = str(channel_name or "this channel").strip()
    topics_hint = f" Current top cohort topics: {', '.join(list(winning_topics)[:4])}." if winning_topics else ""
    if key == "dashboard":
        return (
            f"Inspect {ch} Studio Dashboard metrics.{topics_hint} Return JSON only: "
            '{"surface":"dashboard","priority_action":"string","underperforming_format":"short|upload",'
            '"seo_focus":["3 concise search phrases"]}'
        )
    if key == "insights":
        return (
            f"Use {ch} Studio Insights / Research search gaps.{topics_hint} Return JSON only: "
            '{"surface":"insights","content_gaps":["3 high-demand viewer queries"],'
            '"recommended_hooks":["2 Short hooks"],"recommended_hashtags":["#tag1","#tag2","#tag3"]}'
        )
    if key == "content_detection":
        return (
            f"Summarize {ch} Studio Content detection / Copyright matches safely (read-only). Return JSON only: "
            '{"surface":"content_detection","active_matches":0,"remix_opportunity":"string","hold_required":false}'
        )
    if key == "audio_library":
        return (
            f"Recommend mood/tempo tags from YouTube Studio Audio library for {ch} narration-first Shorts "
            "(no third-party copyrighted audio). Return JSON only: "
            '{"surface":"audio_library","moods":["2 moods"],"attribution_free_only":true}'
        )
    raise ValueError(f"Unsupported Studio surface: {surface!r}")


def inspect_studio_surface_dom(driver: Any, surface: str) -> Dict[str, Any]:
    """Read-only DOM summary of a YouTube Studio sidebar module (`dashboard`, `insights`, `content_detection`, `audio_library`)."""
    key = str(surface or "").strip().lower()
    if key not in STUDIO_SURFACES:
        raise ValueError(f"Unsupported Studio surface: {surface!r}")
    script = r"""
    const surface = arguments[0];
    const cid = (window.ytcfg && typeof window.ytcfg.get === 'function' && window.ytcfg.get('CHANNEL_ID'))
        || (window.yt && window.yt.config_ && window.yt.config_.CHANNEL_ID) || null;
    const headings = Array.from(document.querySelectorAll('h1, h2, ytcp-card-header, .card-title'))
        .map(n => (n.innerText || n.textContent || '').trim())
        .filter(Boolean)
        .slice(0, 8);
    const rowCount = document.querySelectorAll('ytcp-video-row, ytcp-music-row, ytcp-copyright-match-row, yta-explore-topic-card').length;
    return {
        surface: surface,
        channel_id: cid,
        url: window.location.href,
        headings: headings,
        item_count: rowCount
    };
    """
    try:
        data = driver.execute_script(script, key) or {}
        return {
            "ok": True,
            "surface": key,
            "channel_id": data.get("channel_id"),
            "url": data.get("url"),
            "headings": list(data.get("headings") or ()),
            "item_count": int(data.get("item_count") or 0),
        }
    except Exception as exc:
        return {"ok": False, "surface": key, "error": type(exc).__name__}


def emit_dae_cube_signal(
    signal_type: str,
    *,
    source_dae: str,
    metadata: Optional[Dict[str, Any]] = None,
    record_rsi: bool = True,
) -> Dict[str, Any]:
    """Emit a data-driven cross-DAE signal into `OrchestrationSwitchboard` and record WSP 48 RSI telemetry."""
    payload = dict(metadata or {})
    if os.getenv("PYTHON_DOTENV_DISABLED") == "1":
        return {"emitted": False, "reason": "sealed_offline_env", "signal_type": signal_type}

    result: Dict[str, Any] = {"emitted": False, "signal_type": signal_type, "source_dae": source_dae}
    try:
        from modules.infrastructure.orchestration_switchboard.src.orchestration_switchboard import (
            OrchestrationSwitchboard,
            SIGNAL_PRIORITIES,
            SignalPriority,
        )
        SIGNAL_PRIORITIES.setdefault("seo_enhancement_complete", SignalPriority.P2_MEDIUM)
        SIGNAL_PRIORITIES.setdefault("empty_description_repaired", SignalPriority.P2_MEDIUM)
        SIGNAL_PRIORITIES.setdefault("social_amplification_trigger", SignalPriority.P2_MEDIUM)
        SIGNAL_PRIORITIES.setdefault("video_lab_remix_ready", SignalPriority.P2_MEDIUM)
        SIGNAL_PRIORITIES.setdefault("studio_surface_insight", SignalPriority.P3_LOW)
        SIGNAL_PRIORITIES.setdefault("member_dossier_captured", SignalPriority.P3_LOW)

        sb = get_shared_dae_switchboard()
        decision = sb.receive_signal(signal_type=signal_type, source_dae=source_dae, metadata=payload)
        result.update(
            emitted=True,
            action=decision.action.value,
            reason=decision.reason,
            execution_id=decision.signal.execution_id,
        )
        if record_rsi:
            sb.execution_history.append({
                "execution_id": decision.signal.execution_id,
                "signal_type": signal_type,
                "source_dae": source_dae,
                "action": decision.action.value,
                "metadata": payload,
            })
    except Exception as exc:
        logger.debug("[DAE-CUBE] Switchboard emit skipped (%s): %s", signal_type, exc)
        result["error"] = type(exc).__name__
    return result


_SHARED_SWITCHBOARD: Any = None


def get_shared_dae_switchboard() -> Any:
    global _SHARED_SWITCHBOARD
    if _SHARED_SWITCHBOARD is None:
        from modules.infrastructure.orchestration_switchboard.src.orchestration_switchboard import (
            OrchestrationSwitchboard,
        )
        repo_root = Path(__file__).resolve().parents[4]
        _SHARED_SWITCHBOARD = OrchestrationSwitchboard(repo_root=repo_root)
    return _SHARED_SWITCHBOARD
