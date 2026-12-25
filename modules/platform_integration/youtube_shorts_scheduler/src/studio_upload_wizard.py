"""YouTube Studio upload dialog wizard DOM mechanics (WSP 62 split)."""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict, Optional

from .channel_config import build_studio_url, configured_audience
from .studio_upload_guard import VIDEO_ID_RE, StudioUploadBlocked, StudioUploadError, StudioUploadLedger

logger = logging.getLogger(__name__)


def read_native_channel_id(driver: Any) -> Optional[str]:
    cid = driver.execute_script("return window.ytcfg?.get?.('CHANNEL_ID') || window.yt?.config_?.CHANNEL_ID || null;")
    return cid if isinstance(cid, str) and cid else None


def align_brand_account_fallback(
    driver: Any, channel_id: str, account_handle: str, content_type: str, sleep_fn: Callable[[float], None]
) -> bool:
    """Switch Studio Brand Account via avatar menu when catalog helper is absent."""
    target_url = f"https://studio.youtube.com/channel/{channel_id}/videos/{content_type}"
    for _ in range(16):
        if read_native_channel_id(driver) is not None:
            break
        sleep_fn(0.4)
    if read_native_channel_id(driver) is None:
        driver.get("https://studio.youtube.com/")
        for _ in range(20):
            if read_native_channel_id(driver) is not None:
                break
            sleep_fn(0.4)
    if read_native_channel_id(driver) != channel_id:
        norm_handle = (account_handle or "").strip().lower()
        if not norm_handle.startswith("@"):
            return False
        for stage in ("avatar", "switch", "select"):
            clicked = False
            for _ in range(20):
                if read_native_channel_id(driver) == channel_id:
                    clicked = True
                    break
                ctrl = driver.execute_script(
                    """
                    const vis = el => !!(el && (el.offsetWidth || el.offsetHeight || (el.getClientRects && el.getClientRects().length)) && getComputedStyle(el).visibility !== 'hidden');
                    const [st, h] = arguments;
                    let cands = [];
                    if (st === 'avatar') {
                        cands = [...document.querySelectorAll('ytcp-header #avatar-btn, ytcp-header button#avatar, ytcp-header ytcp-img-shadow#avatar')].filter(vis);
                    } else if (st === 'switch') {
                        cands = [...document.querySelectorAll('ytd-compact-link-renderer, tp-yt-paper-item')]
                            .filter(el => vis(el) && (el.innerText || '').trim().toLowerCase() === 'switch account');
                    } else {
                        cands = [...document.querySelectorAll('ytcp-account-item-renderer, ytd-account-item-renderer')]
                            .filter(el => vis(el) && (el.innerText || '').split(/[\\r\\n]/).some(l => l.trim().toLowerCase() === h));
                    }
                    cands = cands.filter(el => !cands.some(o => o !== el && o.contains(el)));
                    return cands.length === 1 ? cands[0] : null;
                    """,
                    stage,
                    norm_handle,
                )
                if ctrl is not None:
                    try:
                        ctrl.click()
                    except Exception:
                        driver.execute_script("arguments[0].click();", ctrl)
                    clicked = True
                    break
                sleep_fn(0.3)
            if not clicked:
                return False
            sleep_fn(0.6)
        for _ in range(30):
            if read_native_channel_id(driver) == channel_id:
                break
            sleep_fn(0.4)
        if read_native_channel_id(driver) != channel_id:
            return False
    driver.get(target_url)
    for _ in range(20):
        if read_native_channel_id(driver) == channel_id:
            return True
        sleep_fn(0.3)
    return False


def open_upload_file_input(driver: Any, sleep_fn: Callable[[float], None]) -> Any:
    """Click Studio Create -> Upload videos and return ``input[type='file']``."""
    clicked_create = driver.execute_script(
        """
        const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
        const btn = [
            ...document.querySelectorAll('ytcp-button.ytcpAppHeaderCreateIcon button[aria-label="Create"]'),
            ...document.querySelectorAll('ytcp-header button[aria-label="Create"]'),
            ...document.querySelectorAll('#create-icon')
        ].find(vis);
        if (!btn) return false;
        btn.click();
        return true;
        """
    )
    if not clicked_create:
        raise StudioUploadBlocked("studio_create_button_not_found")
    sleep_fn(0.75)
    clicked_upload = driver.execute_script(
        """
        const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
        const item = [
            ...document.querySelectorAll('tp-yt-paper-item[test-id="upload"], tp-yt-paper-item#text-item-0, tp-yt-paper-item, [role="menuitem"]')
        ].find(el => vis(el) && (el.innerText || '').trim().toLowerCase().startsWith('upload video'));
        if (!item) return false;
        item.click();
        return true;
        """
    )
    if not clicked_upload:
        raise StudioUploadBlocked("studio_upload_menu_item_not_found")
    for _ in range(20):
        found = driver.execute_script('return document.querySelector(\'ytcp-uploads-dialog input[type="file"]\');')
        if found is not None:
            return found
        sleep_fn(0.4)
    raise StudioUploadBlocked("studio_upload_file_input_not_found")


def _set_dialog_textbox(driver: Any, selector: str, value: str) -> str:
    actual = driver.execute_script(
        """
        const box = document.querySelector(arguments[0]);
        if (!box) return null;
        box.scrollIntoView({block: 'center', behavior: 'instant'});
        box.focus();
        box.textContent = arguments[1];
        box.dispatchEvent(new Event('input', {bubbles: true}));
        box.dispatchEvent(new Event('change', {bubbles: true}));
        box.blur();
        const read = typeof box.innerText === 'string' && box.innerText.length ? box.innerText : (box.textContent || '');
        return read.replace(/\\r\\n/g, '\\n').trim();
        """,
        selector,
        value,
    )
    if not isinstance(actual, str):
        raise StudioUploadError(f"textbox_not_found:{selector}")
    return actual


def extract_dialog_video_id(driver: Any) -> Optional[str]:
    raw = driver.execute_script(
        """
        const dlg = document.querySelector('ytcp-uploads-dialog');
        if (!dlg) return null;
        const hrefs = [...dlg.querySelectorAll('a[href]')].map(a => a.href || '');
        for (const src of [...hrefs, dlg.innerText || '']) {
            const m = src.match(/(?:youtu\\.be\\/|watch\\?v=|\\/shorts\\/|\\/video\\/)([A-Za-z0-9_-]{11})(?:[/?&#\\s]|$)/);
            if (m && m[1]) return m[1];
        }
        return null;
        """
    )
    return raw if isinstance(raw, str) and VIDEO_ID_RE.fullmatch(raw) else None


def _dismiss_post_upload_dialogs(driver: Any, sleep_fn: Callable[[float], None]) -> None:
    for _ in range(30):
        sleep_fn(1.0)
        still_open = driver.execute_script(
            """
            const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
            const c = [...document.querySelectorAll('ytcp-uploads-still-processing-dialog #close-button, ytcp-video-share-dialog #close-button')]
                .find(el => vis(el) && !el.closest('ytcp-uploads-dialog'));
            if (c) { (c.querySelector('button') || c).click(); return true; }
            const up = document.querySelector('ytcp-uploads-dialog');
            return !!(up && vis(up));
            """
        )
        if not still_open:
            break


def complete_upload_wizard_and_verify(
    *,
    driver: Any,
    req: Dict[str, Any],
    ledger: StudioUploadLedger,
    upload_timeout_sec: float,
    sleep_fn: Callable[[float], None],
    on_video_id: Callable[[str], None],
) -> str:
    """Fill Details/Audience/Visibility, await 100% transfer, Save, and verify catalog."""
    channel_id, sha256 = req["channel_id"], req["sha256"]
    observed_video_id: Optional[str] = None
    editor_ready = False
    for _ in range(90):
        sleep_fn(0.75)
        vid = extract_dialog_video_id(driver)
        if vid and not observed_video_id:
            observed_video_id = vid
            on_video_id(vid)
        ready = driver.execute_script(
            """
            const t = document.querySelector('ytcp-uploads-dialog #title-textarea #textbox[contenteditable="true"]');
            const d = document.querySelector('ytcp-uploads-dialog #description-textarea #textbox[contenteditable="true"]');
            return !!(t && d && t.getClientRects().length && d.getClientRects().length);
            """
        )
        if ready:
            editor_ready = True
            break
    if not editor_ready:
        raise StudioUploadError("upload_metadata_editor_timeout")

    for _ in range(40):
        if observed_video_id:
            break
        vid = extract_dialog_video_id(driver)
        if vid:
            observed_video_id = vid
            on_video_id(vid)
            break
        sleep_fn(0.5)
    if observed_video_id:
        ledger.update(channel_id, sha256, video_id=observed_video_id)

    if _set_dialog_textbox(driver, 'ytcp-uploads-dialog #title-textarea #textbox[contenteditable="true"]', req["title"]) != req["title"]:
        raise StudioUploadError("title_write_readback_mismatch")
    if _set_dialog_textbox(driver, 'ytcp-uploads-dialog #description-textarea #textbox[contenteditable="true"]', req["description"]) != req["description"].replace("\r\n", "\n"):
        raise StudioUploadError("description_write_readback_mismatch")

    mfk_name = "VIDEO_MADE_FOR_KIDS_MFK" if req["made_for_kids"] else "VIDEO_MADE_FOR_KIDS_NOT_MFK"
    audience_ok = driver.execute_script(
        """
        const radio = document.querySelector('ytcp-uploads-dialog tp-yt-paper-radio-button[name="' + arguments[0] + '"]');
        if (!radio) return false;
        radio.scrollIntoView({block: 'center', behavior: 'instant'});
        radio.click();
        return radio.checked === true || radio.getAttribute('aria-checked') === 'true';
        """,
        mfk_name,
    )
    if not audience_ok:
        raise StudioUploadError(f"audience_radio_selection_failed:{mfk_name}")

    vis_radio_name = req["visibility"].upper()
    reached_visibility = False
    for _ in range(6):
        has_vis = driver.execute_script(
            """
            const dlg = document.querySelector('ytcp-uploads-dialog');
            if (!dlg) return false;
            let r = dlg.querySelector('tp-yt-paper-radio-button[name="' + arguments[0] + '"]');
            if (!(r && r.getClientRects().length)) {
                const exp = dlg.querySelector('#first-container-expand-button, #first-container');
                if (exp && exp.getClientRects().length) exp.click();
                r = dlg.querySelector('tp-yt-paper-radio-button[name="' + arguments[0] + '"]');
            }
            return !!(r && r.getClientRects().length);
            """,
            vis_radio_name,
        )
        if has_vis:
            reached_visibility = True
            break
        clicked_next = driver.execute_script(
            """
            const btn = document.querySelector('ytcp-uploads-dialog #next-button');
            if (!btn || btn.hasAttribute('disabled') || btn.getAttribute('aria-disabled') === 'true') return false;
            (btn.querySelector('button') || btn).click();
            return true;
            """
        )
        if not clicked_next:
            raise StudioUploadError("wizard_next_button_unavailable")
        sleep_fn(1.0)
    if not reached_visibility:
        raise StudioUploadError("visibility_step_not_reached")

    vis_selected = driver.execute_script(
        """
        const r = document.querySelector('ytcp-uploads-dialog tp-yt-paper-radio-button[name="' + arguments[0] + '"]');
        if (!r) return false;
        r.scrollIntoView({block: 'center', behavior: 'instant'});
        r.click();
        return r.checked === true || r.getAttribute('aria-checked') === 'true';
        """,
        vis_radio_name,
    )
    if not vis_selected:
        raise StudioUploadError(f"visibility_selection_failed:{vis_radio_name}")

    deadline = time.monotonic() + float(upload_timeout_sec)
    last_log = 0.0
    done_ready = False
    while time.monotonic() < deadline:
        vid = extract_dialog_video_id(driver)
        if vid and not observed_video_id:
            observed_video_id = vid
            on_video_id(vid)
        status = driver.execute_script(
            """
            const prog = document.querySelector('ytcp-uploads-dialog ytcp-video-upload-progress, ytcp-uploads-dialog .progress-label');
            const txt = (prog ? (prog.innerText || prog.textContent || '') : '').trim();
            const done = document.querySelector('ytcp-uploads-dialog #done-button');
            const doneEnabled = !!(done && done.getClientRects().length &&
                !done.hasAttribute('disabled') && done.getAttribute('aria-disabled') !== 'true');
            const low = txt.toLowerCase();
            const stillUploading = /uploading\\s+\\d+%/i.test(txt) || low.includes('preparing upload') || low.startsWith('uploading ');
            return {progressText: txt, doneEnabled, stillUploading};
            """
        )
        now = time.monotonic()
        if isinstance(status, dict):
            if now - last_log >= 15.0:
                logger.info("[STUDIO-UPLOAD] video_id=%s progress=%r done=%s", observed_video_id, status.get("progressText"), status.get("doneEnabled"))
                last_log = now
            if status.get("doneEnabled") is True and status.get("stillUploading") is False:
                done_ready = True
                break
        sleep_fn(2.0)
    if not done_ready:
        raise StudioUploadError("upload_transfer_or_done_button_timeout")

    observed_video_id = observed_video_id or extract_dialog_video_id(driver)
    if not observed_video_id:
        raise StudioUploadError("uploaded_video_id_unobserved_before_save")
    on_video_id(observed_video_id)
    ledger.update(channel_id, sha256, video_id=observed_video_id)

    clicked_done = driver.execute_script(
        """
        const done = document.querySelector('ytcp-uploads-dialog #done-button');
        if (!done || done.hasAttribute('disabled') || done.getAttribute('aria-disabled') === 'true') return false;
        (done.querySelector('button') || done).click();
        return true;
        """
    )
    if not clicked_done:
        raise StudioUploadError("done_button_click_failed")
    ledger.update(channel_id, sha256, status="submitted", video_id=observed_video_id)
    _dismiss_post_upload_dialogs(driver, sleep_fn)

    driver.get(build_studio_url(channel_id, req["content_type"], vis_radio_name))
    for _ in range(8):
        sleep_fn(1.0)
        matched = driver.execute_script(
            """
            const cid = window.ytcfg?.get?.('CHANNEL_ID') || window.yt?.config_?.CHANNEL_ID || null;
            if (cid !== arguments[0]) return false;
            return [...document.querySelectorAll('ytcp-video-row a[href*="/video/"]')]
                .some(a => (a.getAttribute('href') || '').includes('/video/' + arguments[1] + '/'));
            """,
            channel_id,
            observed_video_id,
        )
        if matched is True:
            return observed_video_id

    driver.get(f"https://studio.youtube.com/video/{observed_video_id}/edit")
    for _ in range(20):
        sleep_fn(1.0)
        editor_ok = driver.execute_script(
            """
            const cid = window.ytcfg?.get?.('CHANNEL_ID') || window.yt?.config_?.CHANNEL_ID || null;
            if (cid !== arguments[0] || !location.pathname.startsWith('/video/' + arguments[1] + '/edit')) return false;
            const titleEl = document.querySelector('#title-textarea #textbox');
            if (!titleEl || (titleEl.textContent || '').trim() !== arguments[2]) return false;
            if ((document.body?.innerText || '').toLowerCase().includes('this video is in a draft state')) return 'draft';
            const visEl = document.querySelector('ytcp-video-metadata-visibility');
            if (visEl && !(visEl.getClientRects && visEl.getClientRects().length)) return false;
            const saves = [...document.querySelectorAll('ytcp-button#save, ytcp-button#save-button, button#save-button')]
                .filter(el => el.getClientRects && el.getClientRects().length);
            return !saves.length || saves.every(el => el.disabled === true || el.hasAttribute('disabled') || el.getAttribute('aria-disabled') === 'true');
            """,
            channel_id,
            observed_video_id,
            req["title"],
        )
        if editor_ok == "draft":
            finalize_draft_video_to_unlisted_if_needed(driver, channel_id, observed_video_id, sleep_fn)
            driver.get(f"https://studio.youtube.com/video/{observed_video_id}/edit")
            continue
        if editor_ok is True:
            return observed_video_id
    raise StudioUploadError(f"catalog_readback_unverified:{observed_video_id}")


def finalize_draft_video_to_unlisted_if_needed(
    driver: Any, channel_id: str, video_id: str, sleep_fn: Callable[[float], None]
) -> bool:
    """Promote a Studio ``Draft`` upload (``Edit draft`` banner) to ``Unlisted`` before scheduling."""
    if not hasattr(driver, "execute_script"):
        return False
    driver.get(f"https://studio.youtube.com/video/{video_id}/edit")
    draft_state: Optional[Dict[str, Any]] = None
    for _ in range(16):
        sleep_fn(0.5)
        res = driver.execute_script(
            """
            const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
            if (!document.querySelector('#title-textarea #textbox')) return null;
            const visComp = document.querySelector('ytcp-video-metadata-visibility');
            const editBtn = [...document.querySelectorAll('ytcp-button, button')]
                .find(b => vis(b) && (b.innerText || '').trim().toLowerCase() === 'edit draft');
            return {has_vis: vis(visComp), has_edit_draft: !!editBtn};
            """
        )
        if isinstance(res, dict):
            draft_state = res
            if res.get("has_vis") or res.get("has_edit_draft"):
                break
    if not draft_state or not draft_state.get("has_edit_draft") or draft_state.get("has_vis"):
        return False

    logger.info("[STUDIO-WIZARD] Promoting Draft video %s to Unlisted via Edit draft", video_id)
    clicked = driver.execute_script(
        """
        const vis = el => !!(el && el.getClientRects && el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden');
        const btn = [...document.querySelectorAll('ytcp-button, button')]
            .find(b => vis(b) && (b.innerText || '').trim().toLowerCase() === 'edit draft');
        if (!btn) return false;
        (btn.querySelector('button') || btn).click();
        return true;
        """
    )
    if not clicked:
        raise StudioUploadError(f"edit_draft_button_click_failed:{video_id}")
    sleep_fn(2.0)
    mfk_name = "VIDEO_MADE_FOR_KIDS_MFK" if configured_audience(channel_id) is True else "VIDEO_MADE_FOR_KIDS_NOT_MFK"
    driver.execute_script(
        """
        const r = document.querySelector('ytcp-uploads-dialog tp-yt-paper-radio-button[name="' + arguments[0] + '"]');
        if (r) { r.scrollIntoView({block: 'center', behavior: 'instant'}); r.click(); }
        """,
        mfk_name,
    )
    sleep_fn(0.5)
    reached = False
    for _ in range(6):
        found_unl = bool(
            driver.execute_script(
                """
                const vis = el => !!(el && el.getClientRects && el.getClientRects().length);
                const dlg = document.querySelector('ytcp-uploads-dialog');
                if (!dlg) return false;
                let r = dlg.querySelector('tp-yt-paper-radio-button[name="UNLISTED"]');
                if (!vis(r)) {
                    const exp = dlg.querySelector('#first-container-expand-button, #first-container');
                    if (vis(exp)) exp.click();
                    r = dlg.querySelector('tp-yt-paper-radio-button[name="UNLISTED"]');
                }
                if (vis(r)) { r.scrollIntoView({block: 'center', behavior: 'instant'}); r.click(); return true; }
                return false;
                """
            )
        )
        if found_unl:
            reached = True
            break
        stepped = bool(
            driver.execute_script(
                """
                const btn = document.querySelector('ytcp-uploads-dialog #next-button');
                if (!btn || btn.hasAttribute('disabled') || btn.getAttribute('aria-disabled') === 'true') return false;
                (btn.querySelector('button') || btn).click();
                return true;
                """
            )
        )
        if not stepped:
            break
        sleep_fn(1.0)
    if not reached:
        raise StudioUploadError(f"draft_visibility_unlisted_unreachable:{video_id}")
    sleep_fn(0.8)
    if not driver.execute_script(
        """
        const done = document.querySelector('ytcp-uploads-dialog #done-button');
        if (!done || done.hasAttribute('disabled') || done.getAttribute('aria-disabled') === 'true') return false;
        (done.querySelector('button') || done).click();
        return true;
        """
    ):
        raise StudioUploadError(f"draft_done_button_unavailable:{video_id}")
    _dismiss_post_upload_dialogs(driver, sleep_fn)
    sleep_fn(2.0)
    return True
