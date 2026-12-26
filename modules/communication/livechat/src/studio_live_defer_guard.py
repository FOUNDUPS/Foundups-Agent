# -*- coding: utf-8 -*-
"""YouTube Studio Oops permission-page detector and selective LiveChat deferral guard (WSP 62).

Prevents two live resident DAEmon rotation stalls:
1. Video titles containing words like ``"Troops"``, ``"Loops"``, ``"Whoops"``, or ``"Oops"`` on an
   authenticated Studio catalog page falsely triggering ``_is_oops_page(driver)`` (substring ``"oops"``).
2. A 24/7 HTTP-polled radio livestream (such as ``antifaFM`` ``UCVSmg5aOhP4tnQ9KFUg97qA``) globally
   freezing Studio stall rectification, scheduling, or Ask Studio indexing across Chrome (``:9222``)
   and Edge (``:9223``) when ``_live_chat_active`` is ``True``.
"""

from __future__ import annotations

import os
import re
from typing import Any, Mapping, Optional, Sequence

_DENIAL_PHRASES = (
    "oops, you don't have permission",
    "oops, you dont have permission",
    "don't have permission",
    "dont have permission",
    "do not have permission",
    "you need permission",
    "permission to view this page",
    "access denied",
)

_OOPS_DOM_SNAPSHOT_JS = r"""
const hasSurface = !!document.querySelector(
    'ytcp-video-section-content, ytcp-video-row, ytcp-comments-section, ytcp-comment-thread, #title-textarea'
);
const hasApp = !!document.querySelector('ytcp-app');
const hasSelectAccount = !!document.querySelector('#selectaccount-link');
const title = (document.title || '').trim().toLowerCase();
const text = ((document.body && document.body.innerText) || '').slice(0, 4000);
return {hasSurface, hasApp, hasSelectAccount, title, text};
"""


def _truthy(val: Optional[str], default: str = "false") -> bool:
    return str(val if val is not None else default).strip().lower() in {"1", "true", "yes", "on"}


def _text_has_denial(raw_text: str, *, allow_standalone_oops: bool = False) -> bool:
    norm = (raw_text or "").lower().replace("\u2019", "'")
    if any(phrase in norm for phrase in _DENIAL_PHRASES):
        return True
    if allow_standalone_oops and re.search(r"\boops\b", norm):
        return True
    return False


def is_studio_permission_oops_page(driver: Any) -> bool:
    """Return True only on genuine YouTube Studio permission-denial / Oops surfaces."""
    try:
        snap = driver.execute_script(_OOPS_DOM_SNAPSHOT_JS)
        if isinstance(snap, Mapping):
            if snap.get("hasSelectAccount") is True:
                return True
            if snap.get("hasSurface") is True:
                return False
            title = str(snap.get("title") or "").strip().lower()
            if title == "oops":
                return True
            return _text_has_denial(
                str(snap.get("text") or ""),
                allow_standalone_oops=not bool(snap.get("hasApp")),
            )
        if isinstance(snap, str):
            return _text_has_denial(snap, allow_standalone_oops=(snap.strip().lower() == "oops"))
        return False
    except Exception:
        return False


def should_live_chat_defer_studio(
    browser_name: str,
    *,
    live_stream_pending: bool,
    live_chat_active: bool,
    confirmed_live_channel_id: Optional[str],
    browser_channels: Optional[Sequence[Mapping[str, Any]]] = None,
    env: Optional[Mapping[str, str]] = None,
) -> bool:
    """Determine whether active LiveChat polling must defer YouTube Studio work on ``browser_name``.

    Fails closed (returns ``True``) during transient ``live_stream_pending`` discovery or when
    ``live_chat_active`` is ``True`` without a bound ``confirmed_live_channel_id`` / channel roster.
    When ``confirmed_live_channel_id`` is bound, pure HTTP API ``LiveChatCore`` polling does not
    drive Studio browser tabs, so Studio loops continue unless ``YT_DEFER_ALL_STUDIO_ON_LIVE`` or
    ``YT_DEFER_SAME_BROWSER_STUDIO_ON_LIVE`` is explicitly enabled.
    """
    if live_stream_pending:
        return True
    if not live_chat_active:
        return False
    live_cid = str(confirmed_live_channel_id or "").strip()
    if not live_cid:
        return True
    env_map = os.environ if env is None else env
    if _truthy(env_map.get("YT_DEFER_ALL_STUDIO_ON_LIVE"), "false"):
        return True
    roster = list(browser_channels) if browser_channels is not None else None
    if roster is None:
        try:
            from modules.infrastructure.shared_utilities.youtube_channel_registry import (
                group_channels_by_browser,
            )

            roster = list(group_channels_by_browser().get(str(browser_name or "").lower(), []))
        except Exception:
            return True
    if not roster:
        return True
    if _truthy(env_map.get("YT_DEFER_SAME_BROWSER_STUDIO_ON_LIVE"), "false"):
        return any(isinstance(ch, Mapping) and ch.get("id") == live_cid for ch in roster)
    return False


__all__ = [
    "is_studio_permission_oops_page",
    "should_live_chat_defer_studio",
]
