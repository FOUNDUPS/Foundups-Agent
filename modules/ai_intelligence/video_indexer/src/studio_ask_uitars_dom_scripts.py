# -*- coding: utf-8 -*-
"""Semantic DOM inspection, Step 3 Ask bridge, and atomic baseline-guarded stage/Save scripts for S19."""

from __future__ import annotations

import base64
import os
import time
from typing import Any, Callable, Mapping, Optional

from modules.platform_integration.youtube_shorts_scheduler.src.video_policy import (
    DETAIL_ACTION_SCRIPT,
)

_LIVE_EDITOR_GUARD_PREAMBLE = DETAIL_ACTION_SCRIPT + r"""
function readStudioEditorGuardState() {
    const href = String(window.location.href || '');
    const host = String(window.location.hostname || '').toLowerCase();
    const bodyText = String((document.body && document.body.innerText) || '').toLowerCase();
    const oopsSwitch = !!document.querySelector('#selectaccount-link, a[href*="ServiceLogin"]');
    const pushPrompt = (
        bodyText.includes('check your phone')
        || bodyText.includes('2-step verification')
        || bodyText.includes('verify it\u2019s you')
        || bodyText.includes("verify it's you")
    );
    const signedOut = (
        host.includes('accounts.google.com')
        || oopsSwitch
        || bodyText.includes('sign in to continue to youtube studio')
    );
    const nativeIds = Array.from(new Set([
        window.ytcfg && typeof window.ytcfg.get === 'function' ? window.ytcfg.get('CHANNEL_ID') : null,
        window.yt && window.yt.config_ ? window.yt.config_.CHANNEL_ID : null,
    ].filter(x => typeof x === 'string' && x.length > 0)));
    const visEl = document.querySelector('#visibility-status-span, ytcp-video-metadata-visibility #visibility-text');
    const visibility = visEl ? String(visEl.innerText || visEl.textContent || '').trim() : 'Unknown';
    const textOf = sel => {
        const el = document.querySelector(sel);
        return el ? (typeof el.innerText === 'string' ? el.innerText : el.textContent) : null;
    };
    const semanticSave = studioDetailAction('Save');
    const saveButtons = Array.from(document.querySelectorAll('ytcp-button#save-button, button#save-button'))
        .filter(el => el.getClientRects().length && !(semanticSave && studioVisibilityDone(el)));
    const saveDisabled = semanticSave
        ? studioDetailDisabled(semanticSave) && (!saveButtons.length || (saveButtons.length === 1 && saveButtons[0] === semanticSave))
        : (semanticSave !== null && saveButtons.length === 1 && studioDetailDisabled(saveButtons[0]));
    const promptOpen = Array.from(document.querySelectorAll('tp-yt-paper-dialog, [role="dialog"]'))
        .some(el => el.getClientRects().length);
    const audience = ['VIDEO_MADE_FOR_KIDS_MFK', 'VIDEO_MADE_FOR_KIDS_NOT_MFK'].map(name =>
        Array.from(document.querySelectorAll('tp-yt-paper-radio-button[name="' + name + '"]'))
            .filter(el => el.isConnected && el.getClientRects().length)
    );
    const selected = el => el.checked === true || el.getAttribute('aria-checked') === 'true';
    const audienceReady = audience.every(group => group.length === 1 && !group[0].disabled
        && !group[0].hasAttribute('disabled') && group[0].getAttribute('aria-disabled') !== 'true');
    const audienceConsistent = audienceReady && !audience.every(group => selected(group[0]))
        && audience.every(([el]) => typeof el.checked !== 'boolean' || !el.hasAttribute('aria-checked')
            || el.checked === (el.getAttribute('aria-checked') === 'true'));
    const audienceKnown = audienceConsistent && selected(audience[0][0]) !== selected(audience[1][0]);
    return {
        url: href,
        host: host,
        signed_out: signedOut,
        google_push_signin_required: pushPrompt,
        channel_id: nativeIds.length === 1 ? nativeIds[0] : null,
        visibility: visibility || 'Unknown',
        title: textOf('ytcp-social-suggestions-textbox#title-textarea #textbox'),
        description: textOf('ytcp-social-suggestions-textbox#description-textarea #textbox'),
        made_for_kids: audienceKnown ? selected(audience[0][0]) : null,
        audience_ready: audienceConsistent,
        prompt_open: promptOpen,
        save_disabled: saveDisabled,
        semantic_save: semanticSave,
        save_buttons: saveButtons,
    };
}
function diffGuardState(live, guard, requireCleanDisabledSave) {
    if (!guard || typeof guard !== 'object') return ['missing_guard'];
    const expectedUrl = 'https://studio.youtube.com/video/' + String(guard.video_id || '') + '/edit';
    const changed = [];
    if (live.signed_out || live.google_push_signin_required) changed.push('auth_state');
    if (live.url !== expectedUrl) changed.push('url');
    if (live.channel_id !== guard.channel_id) changed.push('channel_id');
    if (live.prompt_open !== false) changed.push('prompt_open');
    if (requireCleanDisabledSave && live.save_disabled !== true) changed.push('save_disabled');
    if (typeof live.title !== 'string' || live.title !== guard.title) changed.push('title');
    if (typeof live.description !== 'string' || live.description !== guard.description) changed.push('description');
    if (!live.visibility || live.visibility === 'Unknown' || live.visibility !== guard.visibility) changed.push('visibility');
    if (guard.made_for_kids !== undefined && live.made_for_kids !== guard.made_for_kids) changed.push('made_for_kids');
    return changed;
}
"""

STEP1_AUTH_STATE_SCRIPT = r"""
const href = String(window.location.href || '');
const host = String(window.location.hostname || '').toLowerCase();
const bodyText = String((document.body && document.body.innerText) || '').toLowerCase();
const oopsSwitch = !!document.querySelector('#selectaccount-link, a[href*="ServiceLogin"]');
const pushPrompt = (
    bodyText.includes('check your phone')
    || bodyText.includes('2-step verification')
    || bodyText.includes('verify it\u2019s you')
    || bodyText.includes("verify it's you")
);
const signedOut = (
    host.includes('accounts.google.com')
    || oopsSwitch
    || bodyText.includes('sign in to continue to youtube studio')
);
const nativeIds = Array.from(new Set([
    window.ytcfg && typeof window.ytcfg.get === 'function' ? window.ytcfg.get('CHANNEL_ID') : null,
    window.yt && window.yt.config_ ? window.yt.config_.CHANNEL_ID : null,
].filter(x => typeof x === 'string' && x.length > 0)));
const visEl = document.querySelector('#visibility-status-span, ytcp-video-metadata-visibility #visibility-text');
const lightAskButtons = [...document.querySelectorAll(
    'button[aria-label*="Ask Studio"], ytcp-button[aria-label*="Ask Studio"], ' +
    'ytcp-icon-button[aria-label*="Ask"], button[aria-label*="Ask"]'
)].filter(el => el.isConnected && el.getClientRects().length > 0);
const shadowTriggers = [...document.querySelectorAll('ytcp-creator-chat-trigger, ytcp-header ytcp-creator-chat-trigger')]
    .filter(host => {
        if (!host.isConnected) return false;
        const inner = (host.shadowRoot && host.shadowRoot.querySelector('ytcp-icon-button, button')) || host;
        return inner.getClientRects().length > 0;
    });
return {
    url: href,
    host: host,
    signed_out: signedOut,
    google_push_signin_required: pushPrompt,
    channel_id: nativeIds.length === 1 ? nativeIds[0] : null,
    visibility: visEl ? String(visEl.innerText || visEl.textContent || '').trim() : 'Unknown',
    ask_studio_visible: lightAskButtons.length > 0 || shadowTriggers.length > 0,
};
"""

STAGE_DESCRIPTION_DRAFT_SCRIPT = _LIVE_EDITOR_GUARD_PREAMBLE + r"""
const expectedDraft = arguments[0];
const expectedGuard = arguments[1];
const live = readStudioEditorGuardState();
const changed = diffGuardState(live, expectedGuard, true);
if (changed.length > 0) {
    return {ok: false, reason: 'owner_concurrent_edit_before_stage', changed_fields: changed};
}
const box = document.querySelector(
    'ytcp-social-suggestions-textbox#description-textarea #textbox[contenteditable="true"], ' +
    'div#textbox[aria-label*="Tell viewers about your video"]'
);
if (!box || !box.isConnected) {
    return {ok: false, reason: 'description_textbox_missing'};
}
box.focus();
box.textContent = expectedDraft;
box.dispatchEvent(new InputEvent('input', {bubbles: true, cancelable: true, inputType: 'insertText'}));
box.dispatchEvent(new Event('change', {bubbles: true}));
const readback = typeof box.innerText === 'string' ? box.innerText : String(box.textContent || '');
const afterLive = readStudioEditorGuardState();
return {
    ok: true,
    aria_label: String(box.getAttribute('aria-label') || ''),
    readback_text: readback,
    readback_len: readback.length,
    save_enabled: !afterLive.save_disabled,
};
"""

CLICK_SAVE_ONCE_SCRIPT = _LIVE_EDITOR_GUARD_PREAMBLE + r"""
const expectedPreSaveGuard = arguments[0];
const live = readStudioEditorGuardState();
const changed = diffGuardState(live, expectedPreSaveGuard, false);
if (changed.length > 0) {
    return {clicked: false, reason: 'owner_concurrent_edit_before_save', changed_fields: changed};
}
const saveHost = live.semantic_save
    || (live.semantic_save !== null && live.save_buttons.length === 1 ? live.save_buttons[0] : null);
if (!saveHost || !saveHost.isConnected || !saveHost.getClientRects().length) {
    return {clicked: false, reason: 'save_button_missing'};
}
const inner = (saveHost.shadowRoot && saveHost.shadowRoot.querySelector('button'))
    || saveHost.querySelector('button')
    || saveHost;
if (
    live.save_disabled
    || saveHost.hasAttribute('disabled')
    || saveHost.getAttribute('aria-disabled') === 'true'
    || inner.disabled === true
    || inner.getAttribute('aria-disabled') === 'true'
) {
    return {clicked: false, reason: 'save_button_disabled'};
}
inner.click();
return {clicked: true};
"""

SAVE_CONFIRMATION_SCRIPT = r"""
const saveHost = document.querySelector('ytcp-video-details-section ytcp-entity-page-header ytcp-button#save-button')
    || document.querySelector('ytcp-button#save-button, button#save-button');
const inner = saveHost
    ? ((saveHost.shadowRoot && saveHost.shadowRoot.querySelector('button')) || saveHost.querySelector('button') || saveHost)
    : null;
const saveDisabled = !!(
    saveHost && (
        saveHost.hasAttribute('disabled')
        || saveHost.getAttribute('aria-disabled') === 'true'
        || (inner && (inner.disabled === true || inner.getAttribute('aria-disabled') === 'true'))
    )
);
const toastText = [...document.querySelectorAll('tp-yt-paper-toast, ytcp-toast, [role="status"], [aria-live]')]
    .map(n => String(n.innerText || n.textContent || '').trim())
    .filter(Boolean)
    .join(' | ');
return {
    save_disabled: saveDisabled,
    all_changes_saved_visible: toastText.toLowerCase().includes('changes saved') || saveDisabled,
    status_text: toastText.slice(0, 240),
};
"""

LEFT_NAV_CLICK_SCRIPT = r"""
const section = arguments[0];
const routePart = {
    details: '/edit',
    insights: '/analytics',
    editor: '/editor',
    clips: '/clips',
}[section];
if (!routePart) return {ok: false, reason: 'unknown_nav_section'};
const anchors = [...document.querySelectorAll('ytcp-navigation-drawer a[href], nav a[href], a[href]')]
    .filter(a => a.isConnected && String(a.getAttribute('href') || '').includes(routePart));
if (!anchors.length) return {ok: false, reason: 'nav_anchor_missing:' + section};
anchors[0].click();
return {ok: true, href: String(anchors[0].getAttribute('href') || ''), url_after: String(window.location.href || '')};
"""

INSIGHTS_READONLY_SCRIPT = r"""
const tabs = ['Overview', 'Reach', 'Engagement', 'Audience'].filter(label =>
    [...document.querySelectorAll('[role="tab"], tp-yt-paper-tab, button, span')]
        .some(n => String(n.innerText || '').trim().toLowerCase() === label.toLowerCase())
);
const advancedVisible = [...document.querySelectorAll('button, a, ytcp-button')]
    .some(n => String(n.innerText || n.getAttribute('aria-label') || '').toLowerCase().includes('advanced mode'));
const cards = {};
for (const card of document.querySelectorAll('[data-metric-key], yta-key-metric-card, .metric-card')) {
    const key = card.getAttribute('data-metric-key');
    const val = card.getAttribute('data-metric-value') || String(card.innerText || '').trim();
    if (key) cards[key] = val;
}
const bodyLow = String((document.body && document.body.innerText) || '').toLowerCase();
return {
    url: String(window.location.href || ''),
    visible_tabs: tabs,
    advanced_mode_visible: advancedVisible,
    not_enough_data_banner: bodyLow.includes('not enough data'),
    raw_metrics: cards,
};
"""

EDITOR_READONLY_SCRIPT = r"""
const bodyText = String((document.body && document.body.innerText) || '');
const controls = ['Trim & cut', 'Blur', 'Audio', 'End screen', 'Info cards'].filter(label =>
    bodyText.toLowerCase().includes(label.toLowerCase())
);
const timelinePresent = !!document.querySelector('ytve-timeline, [aria-label*="Timeline"], #timeline');
const saveHost = document.querySelector('ytcp-button#save-button, button#save-button, ytcp-button#save');
const saveDisabled = !saveHost || saveHost.hasAttribute('disabled') || saveHost.getAttribute('aria-disabled') === 'true';
return {
    url: String(window.location.href || ''),
    observed_controls: controls,
    timeline_present: timelinePresent,
    save_disabled: saveDisabled,
    mutations_clicked: 0,
};
"""

CLIPS_MENU_READONLY_SCRIPT = r"""
const trigger = [...document.querySelectorAll('ytcp-button, button')]
    .find(n => /create clip or short/i.test(String(n.innerText || n.getAttribute('aria-label') || '')));
let menuOpened = false;
if (trigger) {
    trigger.click();
    menuOpened = true;
}
const bodyText = String((document.body && document.body.innerText) || '');
const options = ['New video clip', 'New Short'].filter(opt =>
    bodyText.toLowerCase().includes(opt.toLowerCase())
);
if (menuOpened && document.activeElement) {
    document.activeElement.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
}
return {
    url: String(window.location.href || ''),
    create_menu_found: !!trigger,
    observed_options: options,
    clip_created: false,
    clip_published: false,
};
"""


def visual_label_via_uitars(driver: Any, *, step_name: str, verifier_fn: Optional[Callable[[str], str]]) -> str:
    """Optional low-compute UI-TARS semantic check; degrades gracefully to 'dom_semantic_only' when offline."""
    if callable(verifier_fn):
        try:
            return str(verifier_fn(step_name) or "unknown")
        except Exception:
            return "unavailable"
    if os.getenv("YT_STUDIO_UITARS_VISUAL_CHECK", "0").strip().lower() not in {"1", "true", "yes", "on"}:
        return "dom_semantic_only"
    try:
        from modules.infrastructure.foundups_vision.src.ui_tars_bridge import _read_studio_crop

        shot = driver.execute_cdp_cmd("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False})
        png = base64.b64decode(shot["data"], validate=True)
        return _read_studio_crop(png, "details_fields" if step_name in {"step2", "step4"} else "editor")
    except Exception:
        return "unavailable"


async def execute_public_prompt_on_studio_indexer(
    indexer: Any, *, video_id: str, prompt_text: str, channel_id: str
) -> str:
    """Submit the exact validated public prompt via StudioAskIndexer's live-proven Ask Studio panel hooks."""
    if callable(getattr(indexer, "query_public_prompt", None)):
        return str(await indexer.query_public_prompt(video_id=video_id, prompt=prompt_text, channel_id=channel_id) or "")

    open_ready = getattr(indexer, "_open_ask_studio_ready", None)
    first_el = getattr(indexer, "_first_element", None)
    selectors = getattr(indexer, "ASK_STUDIO_SELECTORS", None)
    if callable(open_ready) and callable(first_el) and isinstance(selectors, Mapping):
        start_mono = time.monotonic()
        _, total_budget = (
            indexer._effective_timeouts("upload")
            if callable(getattr(indexer, "_effective_timeouts", None))
            else (150.0, 240.0)
        )
        total_deadline = start_mono + float(total_budget)
        indexer._created_handles = []
        try:
            ready_state = await open_ready(video_id, start_monotonic=start_mono, total_deadline=total_deadline)
            if ready_state != "ready" or time.monotonic() >= total_deadline:
                return ""
            prompt_box = first_el(selectors["prompt_box"])
            stream = first_el(selectors["response_stream"])
            if prompt_box is None or stream is None:
                return ""
            baseline_ans = (
                indexer._current_extracted_answer(prompt_text)
                if callable(getattr(indexer, "_current_extracted_answer", None))
                else ""
            )
            indexer._type_prompt_human(prompt_box, prompt_text)
            if callable(getattr(indexer, "_human_delay", None)):
                await indexer._human_delay(0.5, 0.1)
            indexer._submit_ask_prompt(prompt_box)
            ans = await indexer._scrape_ask_response(
                prompt=prompt_text,
                start_monotonic=start_mono,
                total_deadline=total_deadline,
                baseline_answer=baseline_ans,
            )
            if callable(getattr(indexer, "_is_refusal", None)) and indexer._is_refusal(ans):
                return ""
            return str(ans or "")
        finally:
            if callable(getattr(indexer, "_cleanup_created_tabs", None)):
                indexer._cleanup_created_tabs()

    ask_res = await indexer.ask_about_video(video_id, prompt=prompt_text, channel_id=channel_id)
    return str(getattr(ask_res, "response_text", None) or getattr(ask_res, "raw_response", "") or "")
