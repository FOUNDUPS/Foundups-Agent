# -*- coding: utf-8 -*-
"""Semantic DOM inspection and guarded single-Save scripts for the 8-step Studio workflow (S19)."""

from __future__ import annotations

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

STAGE_DESCRIPTION_DRAFT_SCRIPT = r"""
const expectedDraft = arguments[0];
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
const saveBtn = document.querySelector('ytcp-button#save-button, button#save-button');
const saveDisabled = saveBtn ? (
    saveBtn.disabled === true
    || saveBtn.hasAttribute('disabled')
    || saveBtn.getAttribute('aria-disabled') === 'true'
) : true;
return {
    ok: true,
    aria_label: String(box.getAttribute('aria-label') || ''),
    readback_text: readback,
    readback_len: readback.length,
    save_enabled: !saveDisabled,
};
"""

CLICK_SAVE_ONCE_SCRIPT = r"""
const saveHost = document.querySelector('ytcp-video-details-section ytcp-entity-page-header ytcp-button#save-button')
    || document.querySelector('ytcp-button#save-button, button#save-button');
if (!saveHost || !saveHost.isConnected || !saveHost.getClientRects().length) {
    return {clicked: false, reason: 'save_button_missing'};
}
const inner = (saveHost.shadowRoot && saveHost.shadowRoot.querySelector('button'))
    || saveHost.querySelector('button')
    || saveHost;
if (
    saveHost.hasAttribute('disabled')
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
