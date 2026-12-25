# -*- coding: utf-8 -*-
"""YouTube Studio DOM helpers for Cutaway Clip & ``"clips"`` Playlist designation (WSP 62 split).

Encapsulates ``/video/<id>/edit`` metadata snapshot reads, ``ytcp-playlist-dialog``
checkbox selection/creation, ``ytcp-video-visibility-edit-popup`` ``Scheduled -> Unlisted``
accordion expansion, header ``Save`` verification, and ``/videos/upload`` duration badge scans.
"""

from __future__ import annotations

import re
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

from .cutaway_clip_classifier import parse_studio_duration_seconds


class StudioCutawayError(RuntimeError):
    """Studio DOM cutaway designation or readback failed."""


class StudioCutawayBlocked(StudioCutawayError):
    """Fail-closed browser, auth, lease, or channel identity refusal."""


def inspect_studio_video_cutaway_state(
    driver: Any,
    channel_id: str,
    video_id: str,
    *,
    navigate: bool = True,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Read current title, duration, filename, playlists, visibility, and Save state on ``/video/<id>/edit``."""
    target_url = f"https://studio.youtube.com/video/{video_id}/edit"
    if navigate or not str(driver.current_url or "").startswith(target_url):
        driver.get(target_url)

    snap: Optional[Dict[str, Any]] = None
    for _ in range(35):
        sleep_fn(0.5)
        raw = driver.execute_script(
            """
            const cid = window.ytcfg?.get?.('CHANNEL_ID') || window.yt?.config_?.CHANNEL_ID || null;
            const titleBox = document.querySelector('#title-textarea #textbox');
            const descBox = document.querySelector('#description-textarea #textbox');
            const plComp = document.querySelector('ytcp-video-metadata-playlists');
            const visComp = document.querySelector('ytcp-video-metadata-visibility');
            if (!titleBox || !plComp || !visComp) return null;
            const vEl = document.querySelector('video');
            const vidDur = (vEl && Number.isFinite(vEl.duration) && vEl.duration > 0) ? vEl.duration : null;
            const infoTxt = (document.querySelector('ytcp-video-info')?.innerText || '').trim();
            const visTxt = (
                visComp.querySelector('#visibility-text')?.innerText
                || visComp.innerText || ''
            ).trim().split(/[\\r\\n]+/)[0] || '';
            const plTxt = (
                plComp.querySelector('ytcp-text-dropdown-trigger .left-container, ytcp-text-dropdown-trigger')?.innerText
                || plComp.innerText || ''
            ).trim();
            const findHeaderSave = () => {
                const vis = n => !!(n && n.getClientRects && n.getClientRects().length && getComputedStyle(n).visibility !== 'hidden');
                const hdr = [...document.querySelectorAll('ytcp-video-details-section ytcp-entity-page-header')].find(vis);
                if (hdr) {
                    const byCap = [...hdr.querySelectorAll('ytcp-button, button')].find(
                        n => vis(n) && !(n.matches('button') && n.closest('ytcp-button')) && (n.innerText || '').trim() === 'Save'
                    );
                    if (byCap) return byCap;
                }
                return [...document.querySelectorAll('ytcp-video-metadata-editor-Cta-section ytcp-button#save, ytcp-header ytcp-button#save, ytcp-button#save, ytcp-button#save-button')]
                    .find(el => vis(el) && !el.closest('ytcp-video-visibility-edit-popup'));
            };
            const saveBtn = findHeaderSave();
            const saveDisabled = saveBtn
                ? (saveBtn.hasAttribute('disabled') || saveBtn.getAttribute('aria-disabled') === 'true'
                   || !!(saveBtn.querySelector('button')?.disabled))
                : true;
            return {
                channel_id: cid,
                url: location.href,
                title: (titleBox.innerText || titleBox.textContent || '').trim(),
                description: (descBox?.innerText || descBox?.textContent || '').trim(),
                video_el_duration: vidDur,
                info_text: infoTxt,
                visibility_text: visTxt,
                playlists_text: plTxt,
                save_disabled: saveDisabled,
            };
            """
        )
        if isinstance(raw, dict):
            snap = raw
            if snap.get("video_el_duration") or re.search(
                r"\b\d+:\d{2}(?::\d{2})?\s*/\s*\d+:\d{2}(?::\d{2})?\b",
                str(snap.get("info_text") or ""),
            ):
                break
    if not isinstance(snap, dict):
        raise StudioCutawayError(f"detail_editor_timeout:{video_id}")
    if snap.get("channel_id") != channel_id:
        raise StudioCutawayBlocked(f"detail_channel_mismatch:{snap.get('channel_id')}!={channel_id}")

    dur_sec: Optional[float] = None
    if isinstance(snap.get("video_el_duration"), (int, float)) and float(snap["video_el_duration"]) > 0:
        dur_sec = round(float(snap["video_el_duration"]), 3)
    else:
        for ln in str(snap.get("info_text") or "").splitlines():
            if re.fullmatch(r"\d+:\d{2}(?::\d{2})?(?:\s*/\s*\d+:\d{2}(?::\d{2})?)?", ln.strip()):
                dur_sec = parse_studio_duration_seconds(ln)
                if dur_sec is not None:
                    break

    filename = ""
    info_lines = [ln.strip() for ln in str(snap.get("info_text") or "").splitlines() if ln.strip()]
    for idx, ln in enumerate(info_lines):
        if ln.lower() == "filename" and idx + 1 < len(info_lines):
            filename = info_lines[idx + 1]
            break

    return {
        "channel_id": channel_id,
        "video_id": video_id,
        "title": str(snap.get("title") or ""),
        "description": str(snap.get("description") or ""),
        "duration_sec": dur_sec,
        "filename": filename,
        "visibility_text": str(snap.get("visibility_text") or "").strip(),
        "playlists_text": " ".join(str(snap.get("playlists_text") or "").split()),
        "save_disabled": bool(snap.get("save_disabled")),
    }


def assign_playlist_on_detail_page(
    driver: Any,
    playlist_name: str = "clips",
    *,
    accepted_names: Sequence[str] = ("clips", "Clips"),
    create_if_missing: bool = True,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Open ``ytcp-video-metadata-playlists``, check ``playlist_name`` (or create it), and click ``Done``."""
    opened = bool(
        driver.execute_script(
            """
            const trig = document.querySelector('ytcp-video-metadata-playlists ytcp-text-dropdown-trigger');
            if (!trig) return false;
            trig.scrollIntoView({block: 'center', behavior: 'instant'});
            trig.click();
            return true;
            """
        )
    )
    if not opened:
        raise StudioCutawayError("playlists_dropdown_trigger_not_found")

    dialog_ready = False
    for _ in range(20):
        sleep_fn(0.4)
        dialog_ready = bool(
            driver.execute_script(
                """
                const dlg = document.querySelector('ytcp-playlist-dialog tp-yt-paper-dialog, ytcp-playlist-dialog');
                return !!(dlg && dlg.getClientRects && dlg.getClientRects().length);
                """
            )
        )
        if dialog_ready:
            break
    if not dialog_ready:
        raise StudioCutawayError("playlist_dialog_not_opened")

    sleep_fn(0.6)
    wanted_cf = {str(n).strip().casefold() for n in [playlist_name, *accepted_names] if str(n).strip()}

    def _find_or_check() -> Optional[Dict[str, Any]]:
        res = driver.execute_script(
            """
            const wanted = new Set(arguments[0]);
            const dlg = document.querySelector('ytcp-playlist-dialog');
            if (!dlg) return null;
            const labels = [...dlg.querySelectorAll('#playlists-list label, ytcp-checkbox-group label')];
            for (const lbl of labels) {
                const txt = (lbl.innerText || lbl.textContent || '').trim();
                if (!txt || !wanted.has(txt.toLowerCase())) continue;
                const cb = lbl.querySelector('ytcp-checkbox-lit, tp-yt-paper-checkbox, [role="checkbox"]')
                    || lbl.previousElementSibling || lbl;
                const isChecked = (el) => !!(
                    el && (el.checked === true || el.getAttribute?.('aria-checked') === 'true'
                           || el.hasAttribute?.('checked'))
                );
                const already = isChecked(cb) || isChecked(cb?.querySelector?.('[role="checkbox"]'));
                if (!already) {
                    lbl.scrollIntoView({block: 'center', behavior: 'instant'});
                    lbl.click();
                }
                return {matched_name: txt, already_checked: already};
            }
            return {matched_name: null, available: labels.map(l => (l.innerText || '').trim()).filter(Boolean)};
            """,
            list(wanted_cf),
        )
        return res if isinstance(res, dict) else None

    match_info = _find_or_check()
    created_new = False
    if (not match_info or not match_info.get("matched_name")) and create_if_missing:
        clicked_new = bool(
            driver.execute_script(
                """
                const dlg = document.querySelector('ytcp-playlist-dialog');
                if (!dlg) return false;
                const btn = [...dlg.querySelectorAll('ytcp-button, button')]
                    .find(b => (b.innerText || '').trim().toLowerCase().includes('new playlist'));
                if (!btn) return false;
                btn.click();
                return true;
                """
            )
        )
        if clicked_new:
            sleep_fn(0.5)
            driver.execute_script(
                """
                const item = [...document.querySelectorAll('tp-yt-paper-item, ytcp-ve')]
                    .find(el => el.getClientRects?.().length && (el.innerText || '').trim().toLowerCase() === 'new playlist');
                if (item) item.click();
                """
            )
            sleep_fn(0.8)
            created_new = bool(
                driver.execute_script(
                    """
                    const box = document.querySelector('ytcp-playlist-creation-dialog #title-textarea #textbox, ytcp-playlist-dialog #title-textarea #textbox');
                    if (!box) return false;
                    box.focus();
                    box.textContent = arguments[0];
                    box.dispatchEvent(new Event('input', {bubbles: true}));
                    box.dispatchEvent(new Event('change', {bubbles: true}));
                    const createBtn = [...document.querySelectorAll('ytcp-playlist-creation-dialog ytcp-button#create-button, ytcp-button')]
                        .find(b => b.getClientRects?.().length && (b.innerText || '').trim().toLowerCase() === 'create');
                    if (!createBtn) return false;
                    createBtn.click();
                    return true;
                    """,
                    playlist_name,
                )
            )
            sleep_fn(1.2)
            match_info = _find_or_check()

    if not match_info or not match_info.get("matched_name"):
        raise StudioCutawayError(f"target_playlist_not_found:{playlist_name}")

    sleep_fn(0.4)
    closed = bool(
        driver.execute_script(
            """
            const dlg = document.querySelector('ytcp-playlist-dialog');
            if (!dlg) return false;
            const doneBtn = dlg.querySelector('ytcp-button.done-button, ytcp-button[label="Done"]')
                || [...dlg.querySelectorAll('ytcp-button')].find(b => (b.innerText || '').trim().toLowerCase() === 'done');
            if (!doneBtn) return false;
            (doneBtn.querySelector('button') || doneBtn).click();
            return true;
            """
        )
    )
    if not closed:
        raise StudioCutawayError("playlist_dialog_done_button_not_found")
    sleep_fn(0.6)
    return {
        "matched_playlist": str(match_info["matched_name"]),
        "already_checked": bool(match_info.get("already_checked")),
        "created_playlist": created_new,
    }


def revert_detail_visibility_to_unlisted(
    driver: Any,
    *,
    current_visibility_text: str = "",
    sleep_fn: Callable[[float], None] = time.sleep,
) -> Dict[str, Any]:
    """Switch Studio video detail visibility (including ``Scheduled``) back to ``Unlisted``."""
    if current_visibility_text.strip().lower() == "unlisted":
        return {"changed": False, "previous_visibility": "Unlisted", "visibility": "Unlisted"}

    opened = bool(
        driver.execute_script(
            """
            const visComp = document.querySelector('ytcp-video-metadata-visibility');
            const btn = visComp && visComp.querySelector('ytcp-text-dropdown-trigger, #select-button, [role="button"]');
            if (!btn) return false;
            btn.scrollIntoView({block: 'center', behavior: 'instant'});
            btn.click();
            return true;
            """
        )
    )
    if not opened:
        raise StudioCutawayError("visibility_popup_trigger_not_found")

    popup_ready = False
    for _ in range(20):
        sleep_fn(0.4)
        popup_ready = bool(
            driver.execute_script(
                """
                const p = document.querySelector('ytcp-video-visibility-edit-popup tp-yt-paper-dialog, ytcp-video-visibility-select');
                return !!(p && p.getClientRects && p.getClientRects().length);
                """
            )
        )
        if popup_ready:
            break
    if not popup_ready:
        raise StudioCutawayError("visibility_popup_not_opened")

    expanded_first = bool(
        driver.execute_script(
            """
            const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
            const scope = document.querySelector('ytcp-video-visibility-edit-popup, ytcp-video-visibility-select');
            if (!scope) return false;
            const unl = scope.querySelector('tp-yt-paper-radio-button[name="UNLISTED"]');
            if (vis(unl)) return false;
            const exp = scope.querySelector('#first-container-expand-button, #first-container-expand-icon');
            if (vis(exp)) { exp.click(); return true; }
            const hdr = scope.querySelector('#first-container');
            if (hdr) { hdr.click(); return true; }
            return false;
            """
        )
    )
    if expanded_first:
        sleep_fn(0.5)

    selected = bool(
        driver.execute_script(
            """
            const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
            const scope = document.querySelector('ytcp-video-visibility-edit-popup, ytcp-video-visibility-select') || document;
            const radio = [...scope.querySelectorAll('tp-yt-paper-radio-button[name="UNLISTED"]')].find(vis);
            if (!radio) return false;
            radio.scrollIntoView({block: 'center', behavior: 'instant'});
            radio.click();
            return radio.checked === true || radio.getAttribute('aria-checked') === 'true';
            """
        )
    )
    if not selected:
        raise StudioCutawayError("unlisted_radio_selection_failed")

    sleep_fn(0.4)
    clicked_done = bool(
        driver.execute_script(
            """
            const popup = document.querySelector('ytcp-video-visibility-edit-popup') || document;
            const btn = popup.querySelector('ytcp-button#save-button')
                || [...popup.querySelectorAll('ytcp-button')].find(b => (b.innerText || '').trim().toLowerCase() === 'done');
            if (!btn) return false;
            (btn.querySelector('button') || btn).click();
            return true;
            """
        )
    )
    if not clicked_done:
        raise StudioCutawayError("visibility_done_button_not_found")
    sleep_fn(0.6)
    return {
        "changed": True,
        "previous_visibility": current_visibility_text or "unknown",
        "visibility": "Unlisted",
        "expanded_schedule_accordion": expanded_first,
    }


def click_detail_header_save_and_wait(driver: Any, sleep_fn: Callable[[float], None]) -> bool:
    """Click header ``Save`` on ``/video/<id>/edit`` when enabled and wait for commit."""
    find_js = """
        const vis = n => !!(n && n.getClientRects && n.getClientRects().length && getComputedStyle(n).visibility !== 'hidden');
        const hdr = [...document.querySelectorAll('ytcp-video-details-section ytcp-entity-page-header')].find(vis);
        let btn = hdr ? [...hdr.querySelectorAll('ytcp-button, button')].find(
            n => vis(n) && !(n.matches('button') && n.closest('ytcp-button')) && (n.innerText || '').trim() === 'Save'
        ) : null;
        if (!btn) {
            btn = [...document.querySelectorAll('ytcp-video-metadata-editor-Cta-section ytcp-button#save, ytcp-header ytcp-button#save, ytcp-button#save, ytcp-button#save-button')]
                .find(el => vis(el) && !el.closest('ytcp-video-visibility-edit-popup'));
        }
    """
    clicked = driver.execute_script(
        find_js
        + """
        if (!btn) return 'missing';
        const dis = btn.disabled === true || btn.hasAttribute('disabled') || btn.getAttribute('aria-disabled') === 'true' || !!(btn.querySelector('button')?.disabled);
        if (dis) return 'already_saved';
        (btn.querySelector('button') || btn).click();
        return 'clicked';
        """
    )
    if clicked == "missing":
        raise StudioCutawayError("detail_save_button_not_found")
    if clicked == "already_saved":
        return False

    for _ in range(35):
        sleep_fn(0.5)
        saved_now = bool(
            driver.execute_script(
                find_js
                + """
                return !!(btn && (btn.disabled === true || btn.hasAttribute('disabled') || btn.getAttribute('aria-disabled') === 'true' || btn.querySelector('button')?.disabled));
                """
            )
        )
        if saved_now:
            return True
    raise StudioCutawayError("detail_save_commit_timeout")


def scan_upload_catalog_cutaway_candidates(
    driver: Any,
    *,
    min_standalone_upload_duration_sec: float = 60.0,
) -> List[Dict[str, Any]]:
    """Read visible ``ytcp-video-row`` entries on ``/videos/upload`` shorter than ``min_standalone_upload_duration_sec``."""
    rows = driver.execute_script(
        """
        return [...document.querySelectorAll('ytcp-video-row')].map(r => {
            const link = r.querySelector('a[href*="/video/"]');
            const m = (link?.getAttribute('href') || '').match(/\\/video\\/([A-Za-z0-9_-]{11})\\//);
            const dur = (r.querySelector('div.label.style-scope.ytcp-badge, ytcp-thumbnail .label')?.innerText || '').trim();
            const title = (r.querySelector('#video-title')?.innerText || '').trim();
            const vis = (r.querySelector('.tablecell-visibility .label-span, .tablecell-visibility')?.innerText || '').trim().split(/[\\r\\n]+/)[0] || '';
            return {video_id: m ? m[1] : '', title, badge_duration: dur, visibility: vis};
        }).filter(x => x.video_id);
        """
    )
    out: List[Dict[str, Any]] = []
    for item in (rows if isinstance(rows, list) else ()):
        if not isinstance(item, dict):
            continue
        dur_s = parse_studio_duration_seconds(item.get("badge_duration"))
        if dur_s is not None and 0.0 < dur_s < float(min_standalone_upload_duration_sec):
            out.append({**item, "duration_sec": dur_s})
    return out
