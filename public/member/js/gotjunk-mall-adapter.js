/**
 * Reversible GotJunk 2 -> Play FoundUps Mall Member Adapter (Synthetic Preview)
 *
 * Preserves stable identity `gotjunk_001`, `/f/gotjunk_001`, legacy Cloud Run
 * fallback `https://gotjunk-56566376153.us-west1.run.app/`, and legacy
 * IndexedDB namespace `got-junk-pwa` / `captured_items`.
 *
 * Disabled by default (`gotjunk1_fallback`). Activate explicitly via
 * `?adapter=gotjunk2` or `window.gotJunkMallAdapter.setMode('gotjunk2_adapter')`.
 * Zero live production fetches or writes.
 */
(function() {
  'use strict';

  var FOUNDUP_ID = 'gotjunk_001';
  var ROUTING_PREFIX = '/f/gotjunk_001';
  var LEGACY_ENTRY_URL = 'https://gotjunk-56566376153.us-west1.run.app/';
  var LEGACY_STORAGE = Object.freeze({
    db: 'got-junk-pwa',
    store: 'captured_items'
  });

  var MODE_LEGACY_FALLBACK = 'gotjunk1_fallback';
  var MODE_ADAPTER_ACTIVE = 'gotjunk2_adapter';

  var CLASSIFICATION_TO_CATEGORY = {
    free: 'reuse',
    discount: 'reuse',
    bid: 'reuse',
    share: 'share',
    wanted: 'share',
    food: 'mutual_aid',
    soup_kitchen: 'mutual_aid',
    bbq: 'mutual_aid',
    dry_food: 'mutual_aid',
    pick: 'mutual_aid',
    garden: 'mutual_aid',
    couch: 'mutual_aid',
    camping: 'mutual_aid',
    housing: 'mutual_aid',
    ice: 'alert',
    police: 'alert'
  };

  var VALID_SOURCE_SYSTEMS = {
    gotjunk_indexeddb: true,
    gotjunk_firestore: true,
    gotjunk_storage: true
  };

  var DEFAULT_SYNTHETIC_FIXTURE = {
    records: [
      {
        item_id: 'item-alice-desk',
        owner_uid: 'owner_alice',
        foundup_id: FOUNDUP_ID,
        source_system: 'gotjunk_firestore',
        classification: 'free',
        status: 'listed',
        title: 'Synthetic oak desk',
        content_sha256: '1111111111111111111111111111111111111111111111111111111111111111'
      },
      {
        item_id: 'item-alice-draft',
        owner_uid: 'owner_alice',
        foundup_id: FOUNDUP_ID,
        source_system: 'gotjunk_indexeddb',
        classification: 'discount',
        status: 'draft',
        title: 'Synthetic private lamp draft',
        content_sha256: '2222222222222222222222222222222222222222222222222222222222222222',
        latitude: 35.6895,
        longitude: 139.6917,
        blob_ref: 'synthetic://blob/alice-draft-1'
      },
      {
        item_id: 'item-bob-drill',
        owner_uid: 'owner_bob',
        foundup_id: FOUNDUP_ID,
        source_system: 'gotjunk_firestore',
        classification: 'share',
        status: 'listed',
        title: 'Synthetic cordless drill',
        content_sha256: '5555555555555555555555555555555555555555555555555555555555555555'
      }
    ],
    approvals: {
      'item-alice-desk': {
        foundup_id: FOUNDUP_ID,
        owner_uid: 'owner_alice',
        state: 'approved_public',
        public_title: 'Synthetic oak desk',
        public_category: 'reuse',
        privacy_reviewed: true,
        field_allowlist_version: 'public_listing_v1'
      },
      'item-bob-drill': {
        foundup_id: FOUNDUP_ID,
        owner_uid: 'owner_bob',
        state: 'approved_public',
        public_title: 'Synthetic cordless drill',
        public_category: 'share',
        privacy_reviewed: true,
        field_allowlist_version: 'public_listing_v1'
      }
    }
  };

  var state = {
    mode: MODE_LEGACY_FALLBACK,
    explicitRollback: false,
    online: true,
    activeCategory: 'all'
  };

  var offlineQueue = Object.create(null);

  function mapCategory(classification) {
    if (typeof classification !== 'string') return 'reuse';
    return CLASSIFICATION_TO_CATEGORY[classification.trim().toLowerCase()] || 'reuse';
  }

  function hasQueryOptIn() {
    try {
      if (typeof window === 'undefined' || !window.location || !window.location.search) {
        return false;
      }
      var params = new URLSearchParams(window.location.search);
      return params.get('adapter') === 'gotjunk2';
    } catch (e) {
      return false;
    }
  }

  function isEnabled() {
    if (state.mode === MODE_ADAPTER_ACTIVE) return true;
    if (state.explicitRollback) return false;
    return hasQueryOptIn();
  }

  function setMode(nextMode) {
    if (nextMode !== MODE_LEGACY_FALLBACK && nextMode !== MODE_ADAPTER_ACTIVE) {
      throw new Error('Unsupported adapter mode: ' + String(nextMode));
    }
    state.mode = nextMode;
    if (nextMode === MODE_ADAPTER_ACTIVE) {
      state.explicitRollback = false;
    }
    return getState();
  }

  function setOnlineStatus(isOnline) {
    state.online = Boolean(isOnline);
    return state.online;
  }

  function getQueueCount() {
    return Object.keys(offlineQueue).length;
  }

  function getState() {
    return {
      mode: isEnabled() ? MODE_ADAPTER_ACTIVE : MODE_LEGACY_FALLBACK,
      enabled: isEnabled(),
      online: state.online,
      foundupId: FOUNDUP_ID,
      routingPrefix: ROUTING_PREFIX,
      legacyEntryUrl: LEGACY_ENTRY_URL,
      legacyStorage: {
        db: LEGACY_STORAGE.db,
        store: LEGACY_STORAGE.store
      },
      offlineQueueCount: getQueueCount()
    };
  }

  function enqueueOfflineCapture(draft) {
    if (!draft || typeof draft !== 'object') {
      throw new Error('Invalid offline capture record');
    }
    var foundupId = draft.foundup_id || FOUNDUP_ID;
    if (foundupId !== FOUNDUP_ID) {
      throw new Error('Cross-FoundUp offline capture rejected');
    }
    var itemId = String(draft.item_id || '');
    var ownerUid = String(draft.owner_uid || '');
    var sourceSystem = String(draft.source_system || 'gotjunk_indexeddb');
    var digest = String(draft.content_sha256 || '');
    var status = String(draft.status || 'draft');

    if (!/^[A-Za-z0-9_-]{1,128}$/.test(itemId)) {
      throw new Error('Invalid item_id');
    }
    if (!/^[A-Za-z0-9_-]{1,128}$/.test(ownerUid)) {
      throw new Error('Invalid owner_uid');
    }
    if (!VALID_SOURCE_SYSTEMS[sourceSystem]) {
      throw new Error('Unsupported source_system');
    }
    if (!/^[a-f0-9]{64}$/.test(digest)) {
      throw new Error('Invalid content_sha256');
    }

    var key = sourceSystem + '|' + itemId;
    var nextState = state.online ? 'ready_for_sync' : 'offline_queued';
    var existing = offlineQueue[key];

    if (existing) {
      if (
        existing.record.owner_uid !== ownerUid ||
        existing.record.content_sha256 !== digest ||
        existing.record.status !== status
      ) {
        throw new Error('Conflicting owner, digest, or status for existing capture');
      }
      existing.retryCount += 1;
      existing.state = nextState;
      return {
        action: 'deduped',
        item_id: itemId,
        state: existing.state,
        retryCount: existing.retryCount,
        writes: 0
      };
    }

    offlineQueue[key] = {
      record: {
        item_id: itemId,
        owner_uid: ownerUid,
        foundup_id: FOUNDUP_ID,
        source_system: sourceSystem,
        classification: String(draft.classification || 'free'),
        status: status,
        title: String(draft.title || ''),
        content_sha256: digest
      },
      state: nextState,
      retryCount: 0
    };

    return {
      action: 'enqueued',
      item_id: itemId,
      state: nextState,
      retryCount: 0,
      writes: 0
    };
  }

  function getOfflineQueue(actorPrincipalId) {
    var keys = Object.keys(offlineQueue);
    var out = [];
    for (var i = 0; i < keys.length; i++) {
      var entry = offlineQueue[keys[i]];
      if (actorPrincipalId && entry.record.owner_uid !== actorPrincipalId) {
        continue;
      }
      out.push({
        state: entry.state,
        retryCount: entry.retryCount,
        record: Object.assign({}, entry.record)
      });
    }
    return out;
  }

  function projectListings(fixtureData, options) {
    var opts = options || {};
    if (opts.foundupId && opts.foundupId !== FOUNDUP_ID) {
      throw new Error('Cross-FoundUp listing access denied');
    }
    var source = fixtureData || DEFAULT_SYNTHETIC_FIXTURE;
    var records = Array.isArray(source.records) ? source.records : [];
    var approvals = (source.approvals && typeof source.approvals === 'object') ? source.approvals : {};
    var actor = typeof opts.actorPrincipalId === 'string' ? opts.actorPrincipalId.trim() : '';
    var categoryFilter = typeof opts.category === 'string' && opts.category !== 'all' ? opts.category : null;
    var queryFilter = typeof opts.query === 'string' ? opts.query.trim().toLowerCase() : '';
    var results = [];

    if (actor) {
      var merged = records.slice();
      var seenIds = Object.create(null);
      for (var m = 0; m < merged.length; m++) {
        seenIds[merged[m].item_id] = true;
      }
      var queued = getOfflineQueue(actor);
      for (var q = 0; q < queued.length; q++) {
        if (!seenIds[queued[q].record.item_id]) {
          merged.push(queued[q].record);
        }
      }
      for (var i = 0; i < merged.length; i++) {
        var rec = merged[i];
        if (!rec || rec.foundup_id !== FOUNDUP_ID || rec.owner_uid !== actor) continue;
        var cat = mapCategory(rec.classification);
        if (categoryFilter && cat !== categoryFilter) continue;
        if (queryFilter && String(rec.title || '').toLowerCase().indexOf(queryFilter) === -1) continue;
        results.push({
          foundup_id: FOUNDUP_ID,
          source_item_id: rec.item_id,
          source_system: rec.source_system,
          owner_uid: rec.owner_uid,
          title: rec.title || rec.item_id,
          category: cat,
          status: rec.status || 'draft',
          visibility: 'owner_private',
          deep_link: ROUTING_PREFIX + '/listings/' + rec.item_id
        });
      }
      return results;
    }

    // Public-only projection matching #2117 allowlist.
    for (var j = 0; j < records.length; j++) {
      var pubRec = records[j];
      if (!pubRec || pubRec.foundup_id !== FOUNDUP_ID) continue;
      if (pubRec.status !== 'listed') continue;
      var pubCat = mapCategory(pubRec.classification);
      if (pubCat === 'alert') continue;
      var approval = approvals[pubRec.item_id];
      if (
        !approval ||
        approval.foundup_id !== FOUNDUP_ID ||
        approval.owner_uid !== pubRec.owner_uid ||
        approval.state !== 'approved_public' ||
        approval.privacy_reviewed !== true ||
        approval.field_allowlist_version !== 'public_listing_v1'
      ) {
        continue;
      }
      var approvedCat = String(approval.public_category || pubCat);
      var approvedTitle = String(approval.public_title || '').trim();
      if (!approvedTitle || approvedTitle.indexOf('://') !== -1 || approvedTitle.indexOf('@') !== -1) {
        continue;
      }
      if (categoryFilter && approvedCat !== categoryFilter) continue;
      if (queryFilter && approvedTitle.toLowerCase().indexOf(queryFilter) === -1) continue;
      results.push({
        foundup_id: FOUNDUP_ID,
        source_item_id: pubRec.item_id,
        source_collection: 'gotjunk_items',
        title: approvedTitle,
        category: approvedCat,
        deep_link: ROUTING_PREFIX + '/listings/' + pubRec.item_id
      });
    }
    return results;
  }

  function esc(val) {
    return String(val || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function ensureStyles() {
    if (typeof document === 'undefined' || !document.head) return;
    if (document.getElementById('gotjunk-mall-adapter-styles')) return;
    var style = document.createElement('style');
    style.id = 'gotjunk-mall-adapter-styles';
    style.textContent = [
      '.gotjunk-adapter-panel{margin:1.5rem;padding:1.25rem;border-radius:16px;background:rgba(124,92,252,0.08);border:1px solid rgba(124,92,252,0.28);max-width:560px;}',
      '@media(min-width:640px){.gotjunk-adapter-panel{margin:1.5rem auto;}}',
      '.gotjunk-adapter-head{display:flex;justify-content:space-between;align-items:center;gap:0.75rem;flex-wrap:wrap;margin-bottom:0.75rem;}',
      '.gotjunk-adapter-badge{font-size:0.75rem;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:#a78bfa;}',
      '.gotjunk-adapter-meta{font-size:0.82rem;color:rgba(228,226,236,0.72);margin-bottom:0.85rem;line-height:1.45;}',
      '.gotjunk-adapter-filters{display:flex;flex-wrap:wrap;gap:0.5rem;margin-bottom:0.85rem;}',
      '.gotjunk-adapter-btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;padding:0.55rem 0.9rem;border-radius:10px;border:1px solid rgba(255,255,255,0.16);background:rgba(255,255,255,0.05);color:#e4e2ec;font-size:0.85rem;font-weight:600;cursor:pointer;text-decoration:none;}',
      '.gotjunk-adapter-btn.active{border-color:#7c5cfc;background:rgba(124,92,252,0.24);}',
      '.gotjunk-adapter-list{display:grid;gap:0.6rem;margin-bottom:1rem;}',
      '.gotjunk-adapter-card{padding:0.8rem 0.95rem;border-radius:12px;background:rgba(8,8,15,0.65);border:1px solid rgba(255,255,255,0.08);}',
      '.gotjunk-adapter-card-title{font-weight:700;font-size:0.95rem;margin-bottom:0.25rem;color:#e4e2ec;}',
      '.gotjunk-adapter-card-route{font-family:monospace;font-size:0.78rem;color:rgba(228,226,236,0.62);}',
      '.gotjunk-adapter-actions{display:flex;flex-wrap:wrap;gap:0.65rem;}'
    ].join('');
    document.head.appendChild(style);
  }

  function removeMountedPanel(container) {
    if (!container || typeof container.querySelector !== 'function') return false;
    var existing = container.querySelector('[data-gotjunk-adapter-root]');
    if (existing && typeof existing.remove === 'function') {
      existing.remove();
      return true;
    }
    return false;
  }

  function rollbackToLegacy(container) {
    var previous = isEnabled() ? MODE_ADAPTER_ACTIVE : MODE_LEGACY_FALLBACK;
    state.mode = MODE_LEGACY_FALLBACK;
    state.explicitRollback = true;
    var unmounted = removeMountedPanel(container);
    return {
      previousMode: previous,
      currentMode: MODE_LEGACY_FALLBACK,
      unmounted: unmounted,
      legacyEntryUrl: LEGACY_ENTRY_URL,
      legacyStoragePreserved: LEGACY_STORAGE.db + '/' + LEGACY_STORAGE.store,
      offlineQueueCount: getQueueCount()
    };
  }

  function renderPanelMarkup(listings) {
    var filterCats = ['all', 'reuse', 'share'];
    var filterButtons = filterCats.map(function(cat) {
      var activeClass = state.activeCategory === cat ? ' active' : '';
      return '<button type="button" class="gotjunk-adapter-btn' + activeClass + '" data-gotjunk-filter="' + esc(cat) + '">' +
        esc(cat === 'all' ? 'All listings' : cat) + '</button>';
    }).join('');

    var cardsHtml = listings.length
      ? listings.map(function(row) {
          return '<div class="gotjunk-adapter-card" data-gotjunk-listing="' + esc(row.source_item_id) + '" data-deep-link="' + esc(row.deep_link) + '">' +
            '<div class="gotjunk-adapter-card-title">' + esc(row.title) + '</div>' +
            '<div class="gotjunk-adapter-card-route">' + esc(row.category) + ' · ' + esc(row.deep_link) + '</div>' +
          '</div>';
        }).join('')
      : '<div class="gotjunk-adapter-card"><div class="gotjunk-adapter-card-route">No synthetic public listings in this category.</div></div>';

    return '' +
      '<div class="gotjunk-adapter-head">' +
        '<span class="gotjunk-adapter-badge">GotJunk 2 Adapter · Synthetic Preview</span>' +
        '<span class="gotjunk-adapter-badge">' + (state.online ? 'Online' : 'Offline queued: ' + getQueueCount()) + '</span>' +
      '</div>' +
      '<div class="gotjunk-adapter-meta">' +
        'Reuses <code>' + esc(FOUNDUP_ID) + '</code> &amp; <code>' + esc(ROUTING_PREFIX) + '</code>. Legacy IndexedDB <code>' +
        esc(LEGACY_STORAGE.db) + '/' + esc(LEGACY_STORAGE.store) + '</code> and GotJunk 1 Cloud Run fallback remain untouched.' +
      '</div>' +
      '<div class="gotjunk-adapter-filters">' + filterButtons + '</div>' +
      '<div class="gotjunk-adapter-list">' + cardsHtml + '</div>' +
      '<div class="gotjunk-adapter-actions">' +
        '<button type="button" class="gotjunk-adapter-btn" data-gotjunk-rollback>Rollback to GotJunk 1 Fallback</button>' +
        '<a class="gotjunk-adapter-btn" href="' + esc(LEGACY_ENTRY_URL) + '" target="_blank" rel="noopener noreferrer">Open GotJunk 1 Legacy App \u2197</a>' +
      '</div>';
  }

  function maybeMount(container, catalogItem, options) {
    if (!catalogItem || catalogItem.foundup_id !== FOUNDUP_ID) {
      return { mounted: false, reason: 'not_gotjunk' };
    }
    if (!isEnabled()) {
      removeMountedPanel(container);
      return { mounted: false, reason: 'legacy_fallback' };
    }
    if (!container || typeof document === 'undefined' || typeof document.createElement !== 'function') {
      return { mounted: false, reason: 'no_dom_container' };
    }

    ensureStyles();
    removeMountedPanel(container);

    var opts = options || {};
    var fixtureData = opts.fixtureData || DEFAULT_SYNTHETIC_FIXTURE;
    var panel = document.createElement('section');
    panel.className = 'gotjunk-adapter-panel';
    panel.setAttribute('data-gotjunk-adapter-root', FOUNDUP_ID);
    panel.setAttribute('aria-label', 'GotJunk 2 adapter preview');

    function updatePanel() {
      var rows = projectListings(fixtureData, { category: state.activeCategory });
      panel.innerHTML = renderPanelMarkup(rows);
    }

    updatePanel();

    panel.addEventListener('click', function(ev) {
      var target = ev.target;
      var filterBtn = target && typeof target.closest === 'function' ? target.closest('[data-gotjunk-filter]') : null;
      if (filterBtn) {
        state.activeCategory = filterBtn.getAttribute('data-gotjunk-filter') || 'all';
        updatePanel();
        return;
      }
      var rollbackBtn = target && typeof target.closest === 'function' ? target.closest('[data-gotjunk-rollback]') : null;
      if (rollbackBtn) {
        rollbackToLegacy(container);
      }
    });

    var footer = typeof container.querySelector === 'function' ? container.querySelector('.entry-footer') : null;
    if (footer && typeof container.insertBefore === 'function') {
      container.insertBefore(panel, footer);
    } else if (typeof container.appendChild === 'function') {
      container.appendChild(panel);
    }

    return {
      mounted: true,
      mode: MODE_ADAPTER_ACTIVE,
      foundupId: FOUNDUP_ID
    };
  }

  var api = {
    FOUNDUP_ID: FOUNDUP_ID,
    ROUTING_PREFIX: ROUTING_PREFIX,
    LEGACY_ENTRY_URL: LEGACY_ENTRY_URL,
    LEGACY_STORAGE: LEGACY_STORAGE,
    MODE_LEGACY_FALLBACK: MODE_LEGACY_FALLBACK,
    MODE_ADAPTER_ACTIVE: MODE_ADAPTER_ACTIVE,
    mapCategory: mapCategory,
    isEnabled: isEnabled,
    setMode: setMode,
    setOnlineStatus: setOnlineStatus,
    getState: getState,
    enqueueOfflineCapture: enqueueOfflineCapture,
    getOfflineQueue: getOfflineQueue,
    projectListings: projectListings,
    maybeMount: maybeMount,
    rollbackToLegacy: rollbackToLegacy
  };

  if (typeof window !== 'undefined') {
    window.gotJunkMallAdapter = api;
  }
})();
