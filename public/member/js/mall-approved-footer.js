(function (global) {
  'use strict';

  const PUBLIC_CATALOG_URL = '/f/public_catalog.json';
  const OPEN_MALL_ORIGIN = 'https://play.foundups.com';
  const SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
  const RESERVED_IDS = new Set(['__proto__', 'constructor', 'prototype']);
  const APPROVED_PORTFOLIO_STATUSES = new Set([
    'portfolio_candidate',
    'portfolio_ready',
    'portfolio_featured'
  ]);
  const VISIBLE_SURFACE_STATUSES = new Set(['discoverable', 'listed', 'promoted']);
  const LISTED_MALL_STATUSES = new Set(['listed', 'discoverable_only']);
  const ALWAYS_EXCLUDED_IDS = new Set(['the_affair']);
  const PUBLIC_FIELDS = [
    'foundup_id',
    'public_discovery_alias',
    'display_name',
    'public_summary',
    'token_symbol',
    'portfolio_status',
    'poc_landing_status',
    'website_url',
    'poc_url',
    'app_url',
    'github_url',
    'docs_url',
    'portfolio_priority',
    'portfolio_ready'
  ];

  let activeDialog = null;
  let lastTrigger = null;

  function validSlug(value) {
    return typeof value === 'string' && SLUG_RE.test(value) && !RESERVED_IDS.has(value.toLowerCase())
      ? value
      : '';
  }

  function validHttpsUrl(value) {
    if (typeof value !== 'string' || !value || /[\u0000-\u0020\\]/.test(value)) return '';
    try {
      const parsed = new URL(value);
      return parsed.protocol === 'https:' && parsed.hostname && !parsed.username && !parsed.password
        ? parsed.href
        : '';
    } catch (_err) {
      return '';
    }
  }

  function isApprovedPublicEntry(entry) {
    if (!entry || typeof entry !== 'object') return false;
    const id = validSlug(entry.foundup_id);
    if (!id) return false;
    if (ALWAYS_EXCLUDED_IDS.has(id.toLowerCase())) return false;
    const label = typeof entry.display_name === 'string' && entry.display_name.trim()
      ? entry.display_name.trim()
      : (typeof entry.name === 'string' ? entry.name.trim() : '');
    if (!label) return false;
    if (entry.hidden === true || entry.blocked === true || entry.is_blocked === true || entry.approved === false) {
      return false;
    }
    if (!APPROVED_PORTFOLIO_STATUSES.has(entry.portfolio_status)) return false;
    if (typeof entry.public_surface_status === 'string' &&
        !VISIBLE_SURFACE_STATUSES.has(entry.public_surface_status)) {
      return false;
    }
    if (typeof entry.mall_entry_status === 'string' &&
        !LISTED_MALL_STATUSES.has(entry.mall_entry_status)) {
      return false;
    }
    return true;
  }

  function sanitizePublicEntry(entry) {
    const out = {};
    for (const key of PUBLIC_FIELDS) {
      if (Object.prototype.hasOwnProperty.call(entry, key)) {
        out[key] = entry[key];
      }
    }
    if (!out.display_name && typeof entry.name === 'string') {
      out.display_name = entry.name.trim();
    }
    for (const urlKey of ['website_url', 'poc_url', 'app_url', 'github_url', 'docs_url']) {
      if (out[urlKey]) out[urlKey] = validHttpsUrl(out[urlKey]) || null;
    }
    return out;
  }

  function selectApprovedPublicEntries(payload) {
    const raw = Array.isArray(payload) ? payload : (Array.isArray(payload?.entities) ? payload.entities : []);
    const seen = new Set();
    const out = [];
    for (const entry of raw) {
      if (!isApprovedPublicEntry(entry)) continue;
      const key = entry.foundup_id.toLowerCase();
      if (seen.has(key)) continue;
      seen.add(key);
      out.push(sanitizePublicEntry(entry));
    }
    out.sort((a, b) => {
      const pa = Number.isInteger(a.portfolio_priority) ? a.portfolio_priority : 1e9;
      const pb = Number.isInteger(b.portfolio_priority) ? b.portfolio_priority : 1e9;
      if (pa !== pb) return pa - pb;
      return String(a.foundup_id).localeCompare(String(b.foundup_id));
    });
    return out;
  }

  function resolveEnterPlayUrl(entry, locationObj = global.location) {
    const id = validSlug(entry?.foundup_id);
    if (!id) return OPEN_MALL_ORIGIN + '/';
    const onOpenMall = Boolean(global.mallVideoProjection?.isOpenMallHost?.(locationObj));
    const discovered = global.mallVideoProjection?.discoveryPath?.(id, entry?.poc_url || '');
    if (typeof discovered === 'string' && discovered) {
      if (discovered.startsWith('https://')) return discovered;
      if (discovered.startsWith('/')) return onOpenMall ? discovered : OPEN_MALL_ORIGIN + discovered;
    }
    const entryPath = '/member/?enter=' + encodeURIComponent(id);
    return onOpenMall ? entryPath : OPEN_MALL_ORIGIN + entryPath;
  }

  function closePopup() {
    if (!activeDialog) return;
    if (typeof activeDialog.close === 'function' && activeDialog.open) {
      activeDialog.close();
    } else {
      activeDialog.open = false;
      activeDialog.hidden = true;
    }
    if (lastTrigger && typeof lastTrigger.focus === 'function') {
      try { lastTrigger.focus({ preventScroll: true }); } catch (_e) { lastTrigger.focus(); }
    }
    lastTrigger = null;
  }

  function ensureDialog(doc) {
    let dialog = doc.getElementById('mallApprovedFooterDialog');
    if (dialog) return dialog;
    dialog = doc.createElement('dialog');
    dialog.id = 'mallApprovedFooterDialog';
    dialog.className = 'mall-approved-footer-dialog';
    dialog.setAttribute('aria-labelledby', 'mallApprovedPopupTitle');

    const header = doc.createElement('div');
    header.className = 'mall-approved-popup-header';
    const title = doc.createElement('h3');
    title.id = 'mallApprovedPopupTitle';
    title.className = 'mall-approved-popup-title';
    const closeBtn = doc.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'mall-approved-popup-close';
    closeBtn.setAttribute('aria-label', 'Close FoundUp details');
    closeBtn.textContent = '\u00d7';
    closeBtn.addEventListener('click', closePopup);
    header.append(title, closeBtn);

    const meta = doc.createElement('div');
    meta.id = 'mallApprovedPopupMeta';
    meta.className = 'mall-approved-popup-meta';

    const summary = doc.createElement('p');
    summary.id = 'mallApprovedPopupSummary';
    summary.className = 'mall-approved-popup-summary';

    const actions = doc.createElement('div');
    actions.id = 'mallApprovedPopupActions';
    actions.className = 'mall-approved-popup-actions';

    dialog.append(header, meta, summary, actions);
    dialog.addEventListener('click', (event) => {
      if (event.target === dialog) closePopup();
    });
    dialog.addEventListener('cancel', (event) => {
      event.preventDefault();
      closePopup();
    });
    doc.body.appendChild(dialog);
    return dialog;
  }

  function openPopup(entry, triggerEl, options = {}) {
    if (!isApprovedPublicEntry(entry)) return null;
    const doc = options.document || global.document;
    const dialog = ensureDialog(doc);
    activeDialog = dialog;
    lastTrigger = triggerEl || null;

    const title = doc.getElementById('mallApprovedPopupTitle');
    const meta = doc.getElementById('mallApprovedPopupMeta');
    const summary = doc.getElementById('mallApprovedPopupSummary');
    const actions = doc.getElementById('mallApprovedPopupActions');

    title.textContent = entry.display_name;
    meta.replaceChildren();
    for (const label of [entry.token_symbol, entry.poc_landing_status]) {
      if (!label) continue;
      const pill = doc.createElement('span');
      pill.className = 'mall-approved-footer-tile-badge';
      pill.textContent = String(label);
      meta.appendChild(pill);
    }
    summary.textContent = entry.public_summary || 'Approved public FoundUp in Play FoundUps.';

    actions.replaceChildren();
    const enterLink = doc.createElement('a');
    enterLink.className = 'mall-approved-popup-enter';
    enterLink.href = resolveEnterPlayUrl(entry, options.location || global.location);
    enterLink.textContent = 'Enter Play FoundUps';
    actions.appendChild(enterLink);

    const externalHref = validHttpsUrl(entry.website_url) || validHttpsUrl(entry.poc_url);
    if (externalHref && externalHref !== enterLink.href) {
      const siteLink = doc.createElement('a');
      siteLink.className = 'mall-approved-popup-secondary';
      siteLink.href = externalHref;
      siteLink.target = '_blank';
      siteLink.rel = 'noopener noreferrer';
      siteLink.textContent = 'Project page \u2197';
      actions.appendChild(siteLink);
    }

    if (typeof dialog.showModal === 'function') {
      if (!dialog.open) dialog.showModal();
    } else {
      dialog.open = true;
      dialog.hidden = false;
    }
    return dialog;
  }

  function renderApprovedFooter(host, entries, options = {}) {
    const doc = options.document || global.document;
    const approved = selectApprovedPublicEntries(entries);
    const existing = doc.getElementById('mallApprovedFooter');
    if (existing) existing.remove();
    if (!host || !approved.length) return null;

    const footer = doc.createElement('footer');
    footer.id = 'mallApprovedFooter';
    footer.className = 'mall-approved-footer';
    footer.setAttribute('aria-labelledby', 'mallApprovedFooterTitle');

    const head = doc.createElement('div');
    head.className = 'mall-approved-footer-head';
    const heading = doc.createElement('h2');
    heading.id = 'mallApprovedFooterTitle';
    heading.className = 'mall-approved-footer-title';
    heading.textContent = 'Check out our FoundUps';
    const subtitle = doc.createElement('p');
    subtitle.className = 'mall-approved-footer-subtitle';
    subtitle.textContent = 'Approved public FoundUps in Play FoundUps.';
    head.append(heading, subtitle);

    const grid = doc.createElement('div');
    grid.className = 'mall-approved-footer-grid';

    for (const entry of approved) {
      const tile = doc.createElement('button');
      tile.type = 'button';
      tile.className = 'mall-approved-footer-tile';
      tile.dataset.approvedFoundupId = entry.foundup_id;

      const top = doc.createElement('div');
      top.className = 'mall-approved-footer-tile-top';
      const name = doc.createElement('span');
      name.className = 'mall-approved-footer-tile-name';
      name.textContent = entry.display_name;
      top.appendChild(name);

      if (entry.token_symbol || entry.poc_landing_status) {
        const badge = doc.createElement('span');
        badge.className = 'mall-approved-footer-tile-badge';
        badge.textContent = entry.token_symbol || entry.poc_landing_status;
        top.appendChild(badge);
      }

      const summary = doc.createElement('p');
      summary.className = 'mall-approved-footer-tile-summary';
      summary.textContent = entry.public_summary || '';

      tile.append(top, summary);
      tile.addEventListener('click', () => openPopup(entry, tile, options));
      grid.appendChild(tile);
    }

    footer.append(head, grid);
    host.appendChild(footer);
    return footer;
  }

  async function mount(options = {}) {
    const doc = options.document || global.document;
    const scope = doc?.documentElement?.dataset?.mallVideoScope;
    if (scope && scope !== 'mall') return null;
    const host = options.host || doc?.querySelector?.('.mall-tile-field-wrapper') || doc?.querySelector?.('.mall-main');
    if (!host) return null;

    let payload = options.catalog;
    if (!payload) {
      const fetchImpl = options.fetch || global.fetch;
      if (typeof fetchImpl !== 'function') return null;
      try {
        const res = await fetchImpl(PUBLIC_CATALOG_URL, { credentials: 'omit', cache: 'no-store' });
        if (!res?.ok) return null;
        payload = await res.json();
      } catch (_err) {
        return null;
      }
    }
    return renderApprovedFooter(host, payload, options);
  }

  global.mallApprovedFooter = {
    PUBLIC_CATALOG_URL,
    APPROVED_PORTFOLIO_STATUSES,
    isApprovedPublicEntry,
    selectApprovedPublicEntries,
    resolveEnterPlayUrl,
    renderApprovedFooter,
    openPopup,
    closePopup,
    mount
  };
})(typeof window !== 'undefined' ? window : globalThis);
