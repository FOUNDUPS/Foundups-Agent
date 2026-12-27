"""
OODA activity-signal derivation (RC3 observability).

Channel-scopes the heartbeat's OODA "current activity" signal across BOTH
browser groups instead of deriving it from the Chrome page-type alone.

Browser <-> channel-group binding (fixed): Chrome 9222 = Move2Japan + UnDaoDu;
Edge 9223 = FoundUps + antifaFM. A Chrome page-type therefore says NOTHING about
whether the Edge-bound channels are being processed. Deriving COMMENT_ENGAGEMENT
from the Chrome page alone made the OODA log REPORT comments-for-FoundUps while
only a (possibly stale) Chrome tab sat on the Studio comments page -- the RC3
mislabel that made a live-stream window look like a comment-processing outage,
when in reality the executor was cancelled and nothing was being processed.

This module is PURE (no driver, no router, no I/O) so it is unit-testable
without a live browser. It does NOT change the rollup `current_activity`
precedence (so the downstream `should_pivot` comparison is byte-for-byte
unchanged); it only adds the channel-scoped truth the OODA log/breadcrumb emit.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import re
from typing import Any, Mapping, Optional, Sequence

from modules.infrastructure.activity_control.src.activity_control import ActivityType

# page_type values produced by the heartbeat's page-state probe
# (auto_moderator_dae.py ~2318-2361).
COMMENTS_PAGE = "youtube_studio_comments"
LIVE_PAGE = "youtube_live"


def _page_type(page_state: Optional[dict], browser: str) -> Optional[str]:
    """Safely read page_state[browser]['page_type'] without raising."""
    if not page_state:
        return None
    entry = page_state.get(browser) or {}
    if not isinstance(entry, dict):
        return None
    return entry.get("page_type")


def _activity_for_page(page_type: Optional[str]) -> Optional[ActivityType]:
    """Map a single browser's page_type to the activity it implies, or None."""
    if page_type == COMMENTS_PAGE:
        return ActivityType.COMMENT_ENGAGEMENT
    if page_type == LIVE_PAGE:
        return ActivityType.LIVE_CHAT
    return None  # not a tracked-activity page


@dataclass(frozen=True)
class ActivitySignal:
    """Channel-scoped OODA activity signal across both browser groups."""

    current_activity: ActivityType            # rollup (precedence UNCHANGED; drives should_pivot)
    chrome_activity: Optional[ActivityType]   # Chrome 9222 = Move2Japan / UnDaoDu
    edge_activity: Optional[ActivityType]     # Edge 9223 = FoundUps / antifaFM
    chrome_page_type: Optional[str]
    edge_page_type: Optional[str]
    chrome_on_comments: bool
    edge_on_comments: bool
    chrome_stale_during_live: bool            # live AND Chrome still on a comments page (likely stale tab)
    edge_stale_during_live: bool

    @property
    def is_misleading_comment_signal(self) -> bool:
        """True when the rollup says COMMENT_ENGAGEMENT but it is only a
        (likely stale) browser tab during a live stream -- the RC3 condition an
        observer must NOT read as 'comments are being processed'."""
        return self.current_activity == ActivityType.COMMENT_ENGAGEMENT and (
            self.chrome_stale_during_live or self.edge_stale_during_live
        )

    def log_summary(self) -> str:
        """Human-readable, channel-scoped one-liner for the OODA log."""
        def fmt(a: Optional[ActivityType]) -> str:
            return a.name if a is not None else "none"

        summary = (
            f"chrome(9222 M2J/UnDaoDu)={fmt(self.chrome_activity)}, "
            f"edge(9223 FoundUps/antifaFM)={fmt(self.edge_activity)}"
        )
        if self.chrome_stale_during_live or self.edge_stale_during_live:
            summary += " [STALE-TAB-DURING-LIVE: a comments page is open but NOT active processing]"
        return summary


def derive_activity_signal(page_state: Optional[dict], live_chat_active: bool) -> ActivitySignal:
    """
    Derive the channel-scoped OODA activity signal from BOTH browsers' page state.

    The rollup `current_activity` preserves the historical precedence EXACTLY
    (Chrome-comments wins -> else live -> else COMMENT_ENGAGEMENT) so the
    downstream should_pivot comparison is unchanged. The per-browser activities
    and the stale-during-live flags are the new, honest, channel-scoped signal.
    """
    chrome_pt = _page_type(page_state, "chrome")
    edge_pt = _page_type(page_state, "edge")
    chrome_on_comments = chrome_pt == COMMENTS_PAGE
    edge_on_comments = edge_pt == COMMENTS_PAGE

    # Rollup precedence preserved byte-for-byte (auto_moderator_dae.py:2388-2404).
    if chrome_on_comments:
        current = ActivityType.COMMENT_ENGAGEMENT
    elif live_chat_active:
        current = ActivityType.LIVE_CHAT
    else:
        current = ActivityType.COMMENT_ENGAGEMENT

    return ActivitySignal(
        current_activity=current,
        chrome_activity=_activity_for_page(chrome_pt),
        edge_activity=_activity_for_page(edge_pt),
        chrome_page_type=chrome_pt,
        edge_page_type=edge_pt,
        chrome_on_comments=chrome_on_comments,
        edge_on_comments=edge_on_comments,
        chrome_stale_during_live=bool(live_chat_active and chrome_on_comments),
        edge_stale_during_live=bool(live_chat_active and edge_on_comments),
    )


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


def _truthy_env(val: Optional[str], default: str = "false") -> bool:
    return str(val if val is not None else default).strip().lower() in {"1", "true", "yes", "on"}


def _text_has_denial(raw_text: str, *, allow_standalone_oops: bool = False) -> bool:
    norm = (raw_text or "").lower().replace("\u2019", "'")
    if any(phrase in norm for phrase in _DENIAL_PHRASES):
        return True
    return bool(allow_standalone_oops and re.search(r"\boops\b", norm))


def is_studio_permission_oops_page(driver: Any) -> bool:
    """Return True only on genuine YouTube Studio permission-denial / Oops surfaces."""
    try:
        snap = driver.execute_script(_OOPS_DOM_SNAPSHOT_JS)
        if isinstance(snap, Mapping):
            if snap.get("hasSelectAccount") is True:
                return True
            if snap.get("hasSurface") is True:
                return False
            if str(snap.get("title") or "").strip().lower() == "oops":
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
    """Selective LiveChat Studio deferral: fail-closed when unbound, non-blocking for HTTP radio LiveChat."""
    if live_stream_pending:
        return True
    if not live_chat_active:
        return False
    live_cid = str(confirmed_live_channel_id or "").strip()
    if not live_cid:
        return True
    env_map = os.environ if env is None else env
    if _truthy_env(env_map.get("YT_DEFER_ALL_STUDIO_ON_LIVE"), "false"):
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
    if _truthy_env(env_map.get("YT_DEFER_SAME_BROWSER_STUDIO_ON_LIVE"), "false"):
        return any(isinstance(ch, Mapping) and ch.get("id") == live_cid for ch in roster)
    return False


_EDITOR_TAB_URL_RE = re.compile(r"^https://studio\.youtube\.com/video/[\w-]{11}/edit")
_PASSIVE_AUXILIARY_TAB_URL_RE = re.compile(
    r"^(?:"
    r"about:blank(?:[#?].*)?|"
    r"(?:chrome|edge)://newtab/?(?:[#?].*)?|"
    r"https://ntp\.msn\.com/(?:edge/ntp)?.*|"
    r"https://www\.msn\.com/spartan/ntp.*|"
    r"https://support\.google\.com/youtube/(?:answer|topic|community)?.*"
    r")$",
    re.IGNORECASE,
)


def is_passive_auxiliary_tab_url(url: Any) -> bool:
    """True only for passive browser new-tab pages and YouTube Help / COPPA documentation tabs."""
    raw = str(url or "").strip()
    if not raw:
        return False
    return bool(_PASSIVE_AUXILIARY_TAB_URL_RE.match(raw))


def close_passive_auxiliary_tabs(
    driver: Any,
    auxiliary_pages: Sequence[Mapping[str, Any]],
    *,
    keep_handle: str,
) -> Dict[str, Any]:
    """Close verified passive auxiliary tabs (e.g. Studio COPPA help popups or NTP) and focus keep_handle."""
    handles = list(getattr(driver, "window_handles", ()) or ())
    if not keep_handle or keep_handle not in handles:
        return {"ok": False, "reason": "keep_handle_missing", "closed": 0}
    extras = [
        p for p in (auxiliary_pages or ())
        if isinstance(p, Mapping) and p.get("id") in handles and str(p.get("id")) != keep_handle
    ]
    for page in extras:
        if not is_passive_auxiliary_tab_url(page.get("url")):
            return {"ok": False, "reason": "non_passive_auxiliary_tab_open", "closed": 0}
    closed = 0
    for page in extras:
        hid = str(page["id"])
        if hid not in list(getattr(driver, "window_handles", ()) or ()):
            continue
        driver.switch_to.window(hid)
        live_url = str(getattr(driver, "current_url", "") or "")
        if not is_passive_auxiliary_tab_url(live_url):
            driver.switch_to.window(keep_handle)
            return {"ok": False, "reason": "auxiliary_tab_mutated", "closed": closed}
        driver.close()
        closed += 1
    driver.switch_to.window(keep_handle)
    return {"ok": True, "handle": keep_handle, "closed": closed}
_PASSIVE_TAB_BUSY_JS = r"""
const modal = [...document.querySelectorAll('tp-yt-paper-dialog#dialog, dialog[open], [aria-modal="true"]')]
    .some(el => el.getClientRects?.().length && getComputedStyle(el).display !== 'none');
const activeInput = document.activeElement?.matches?.('input,textarea,[contenteditable="true"]')
    && ((document.activeElement.value || document.activeElement.textContent || '').trim() !== '');
const replyBoxes = [...document.querySelectorAll(
    'ytcp-comment-reply-dialog textarea, ytcp-comment-reply-dialog [contenteditable="true"], #title-textarea #textbox'
)];
const hasDraft = replyBoxes.some(
    el => el.getClientRects?.().length && ((el.value || el.textContent || '').trim() !== '')
);
return Boolean(modal || activeInput || hasDraft);
"""


def _is_editor_or_upload_studio_url(url: str) -> bool:
    raw = str(url or "")
    return bool(_EDITOR_TAB_URL_RE.match(raw) or "d=ud" in raw)


def deduplicate_passive_studio_tabs(
    driver: Any,
    studio_pages: Sequence[Mapping[str, Any]],
    *,
    preferred_handle: Optional[str] = None,
) -> Dict[str, Any]:
    """Close extra passive non-editor Studio tabs while failing closed on multiple editors or drafts."""
    handles = list(getattr(driver, "window_handles", ()) or ())
    live_pages = [
        p for p in studio_pages
        if isinstance(p, Mapping) and p.get("id") in handles
    ]
    if not live_pages:
        return {"ok": False, "reason": "studio_tab_missing"}
    if len(live_pages) == 1:
        only_id = str(live_pages[0]["id"])
        driver.switch_to.window(only_id)
        return {"ok": True, "handle": only_id, "closed": 0}

    editor_pages = [p for p in live_pages if _is_editor_or_upload_studio_url(str(p.get("url") or ""))]
    if len(editor_pages) > 1:
        return {"ok": False, "reason": "multiple_studio_editor_tabs"}

    if preferred_handle and any(p.get("id") == preferred_handle for p in live_pages):
        keep_id = preferred_handle
    elif len(editor_pages) == 1:
        keep_id = str(editor_pages[0]["id"])
    else:
        keep_id = str(live_pages[0]["id"])

    extras = [p for p in live_pages if str(p.get("id")) != keep_id]
    for page in extras:
        if _is_editor_or_upload_studio_url(str(page.get("url") or "")):
            return {"ok": False, "reason": "extra_studio_editor_tab"}

    closed = 0
    for page in extras:
        hid = str(page["id"])
        driver.switch_to.window(hid)
        cur_url = str(getattr(driver, "current_url", "") or "")
        if _is_editor_or_upload_studio_url(cur_url):
            driver.switch_to.window(keep_id)
            return {"ok": False, "reason": "extra_studio_editor_tab"}
        if bool(driver.execute_script(_PASSIVE_TAB_BUSY_JS)):
            driver.switch_to.window(keep_id)
            return {"ok": False, "reason": "extra_studio_tab_has_draft"}
        driver.close()
        closed += 1

    driver.switch_to.window(keep_id)
    return {"ok": True, "handle": keep_id, "closed": closed}


def try_discard_own_save_pending_draft(
    driver: Any,
    snap: Mapping[str, Any],
    video_id: str,
    *,
    index_base_dir: Optional[Any] = None,
) -> bool:
    """Discard an unsaved Studio draft ONLY when its SHA-256 matches the DAE's own save_pending receipt."""
    import json
    from pathlib import Path

    if (
        not isinstance(snap, Mapping)
        or snap.get("save_disabled") is not False
        or snap.get("prompt_open") is not False
    ):
        return False
    cid = str(snap.get("channel_id") or "").strip()
    vid = str(video_id or "").strip()
    if not cid or not vid:
        return False
    title = snap.get("title")
    description = snap.get("description")
    if not isinstance(title, str) or not isinstance(description, str):
        return False

    from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
        DETAIL_SNAPSHOT_SCRIPT,
        save_digest,
    )

    if index_base_dir is None:
        from modules.platform_integration.youtube_shorts_scheduler.src.index_weave import (
            get_index_base_dir,
        )

        base_dir = Path(get_index_base_dir())
    else:
        base_dir = Path(index_base_dir)
    if not base_dir.is_dir():
        return False

    live_sha = save_digest(cid, vid, {"title": title, "description": description})
    matched_path = None
    matched_doc = None
    for idx_path in base_dir.glob(f"*/{vid}.json"):
        try:
            doc = json.loads(idx_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        sync = doc.get("description_sync") if isinstance(doc, Mapping) else None
        if (
            isinstance(sync, Mapping)
            and sync.get("status") == "save_pending"
            and sync.get("video_id") == vid
            and sync.get("draft_sha256") == live_sha
        ):
            matched_path = idx_path
            matched_doc = doc
            break
    if matched_path is None or not isinstance(matched_doc, dict):
        return False

    clicked = bool(
        driver.execute_script(
            """
            const btn = document.querySelector('ytcp-button#discard button, ytcp-button#discard, #discard');
            if (!btn) return false;
            btn.click();
            return true;
            """
        )
    )
    if not clicked:
        return False
    import time

    for _ in range(10):
        time.sleep(0.25)
        after = driver.execute_script(DETAIL_SNAPSHOT_SCRIPT)
        if isinstance(after, Mapping) and after.get("save_disabled") is True:
            matched_doc["description_sync"] = dict(
                matched_doc["description_sync"],
                status="discarded_for_retry",
            )
            try:
                matched_path.write_text(json.dumps(matched_doc, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass
            return True
    return False


_DISMISS_PASSIVE_STUDIO_PROMO_JS = r"""
const vis = el => !!(el && el.getClientRects?.().length && getComputedStyle(el).visibility !== 'hidden' && getComputedStyle(el).display !== 'none');
let dismissed = 0;
const candidates = [
  ...document.querySelectorAll('ytcp-dialog#welcome-dialog, ytcp-warm-welcome-dialog, ytcp-feature-discovery-dialog'),
  ...document.querySelectorAll('tp-yt-paper-dialog, ytcp-dialog, [role="dialog"]')
];
const seen = new Set();
for (const dlg of candidates) {
  if (!dlg || seen.has(dlg) || !vis(dlg)) continue;
  seen.add(dlg);
  if (dlg.closest('ytcp-uploads-dialog, ytcp-confirmation-dialog, ytpp-limited-ads-appeal-dialog, ytcp-playlist-dialog, ytcp-video-visibility-edit-popup')) continue;
  if ([...dlg.querySelectorAll('input, textarea, [contenteditable="true"], tp-yt-paper-radio-button, ytcp-checkbox-lit')].some(vis)) continue;
  const txt = (dlg.innerText || '').trim();
  const low = txt.toLowerCase();
  const isWelcome = dlg.id === 'welcome-dialog' || dlg.matches('ytcp-warm-welcome-dialog, ytcp-feature-discovery-dialog')
    || (low.startsWith('welcome to youtube studio') && low.includes('continue') && txt.length < 320);
  if (!isWelcome) continue;
  const btn = [...dlg.querySelectorAll('ytcp-button, button')].find(b => {
    if (!vis(b)) return false;
    const lbl = ((b.innerText || b.getAttribute('aria-label') || '')).trim().toLowerCase();
    return lbl === 'continue' || lbl === 'got it' || lbl === 'dismiss' || lbl === 'close';
  });
  if (btn) {
    (btn.querySelector?.('button') || btn).click();
    dismissed += 1;
  }
}
return dismissed;
"""


def is_glic_or_internal_browser_url(url: Any) -> bool:
    """True for Chromium background side-panel / omnibox / extension URLs (urlsplit-validated)."""
    from urllib.parse import urlsplit

    raw = str(url or "").strip()
    if not raw:
        return False
    parsed = urlsplit(raw)
    scheme = (parsed.scheme or "").lower()
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").lower()
    if scheme == "chrome-extension":
        return True
    if scheme in {"chrome", "chrome-untrusted"} and (
        host in {"glic", "omnibox-popup.top-chrome"} or host.startswith("omnibox-popup")
    ):
        return True
    if scheme in {"https", "http"} and host == "gemini.google.com" and (
        path == "/glic" or path.startswith("/glic/")
    ):
        return True
    return False


def dismiss_passive_studio_promo_dialogs(driver: Any) -> int:
    """Dismiss only passive YouTube Studio onboarding promo modals (e.g. #welcome-dialog -> Continue)."""
    if driver is None or not hasattr(driver, "execute_script"):
        return 0
    try:
        count = int(driver.execute_script(_DISMISS_PASSIVE_STUDIO_PROMO_JS) or 0)
        if count > 0:
            import time

            time.sleep(0.35)
        return max(0, count)
    except Exception:
        return 0
