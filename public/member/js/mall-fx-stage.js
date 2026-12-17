/**
 * Shared HPC-style Fractal Mall Player for Exchange (/f/ and /f/{id}).
 * Converges Exchange tiles, recursive nested tiles, public Documents/Videos,
 * WAVE comments, Video Feedback, and the Freemium/Member gate onto ONE
 * shared stage, ONE bottom Search Dock, and ONE history stack (WSP 102 §8A).
 */
(function () {
  'use strict';

  var SKIN_TOKENS = {
    gotjunk_001: { top: '#3c2415', bottom: '#18110c', accent: '#f59e0b', badge: 'Marketplace' },
    kosei: { top: '#1e1b4b', bottom: '#0f0e1f', accent: '#818cf8', badge: 'Creator AI' },
    holoindex_prod_01: { top: '#062c22', bottom: '#081512', accent: '#34d399', badge: 'Dual Identity' },
    esingularity_001: { top: '#2e191b', bottom: '#120d10', accent: '#fb7185', badge: 'Fukui Pilot' },
    move2japan: { top: '#2c1016', bottom: '#120b0e', accent: '#f43f5e', badge: 'Japan Portal' },
    classaction: { top: '#132238', bottom: '#0b121c', accent: '#38bdf8', badge: 'Legal Commons' },
    hpc: { top: '#2b1710', bottom: '#120d0b', accent: '#f5c451', badge: 'Public Shorts' }
  };

  var DOC_MANIFEST_MAP = {
    classaction: '/member/discovery/docs/classaction.public.json',
    mall: '/member/discovery/docs/mall.public.json'
  };

  var SORT_LABELS = {
    priority: 'Default order',
    alpha: 'Name (A-Z)',
    readiness: 'Readiness'
  };

  var sessionState = {
    principalId: null,
    authToken: '',
    tokenSource: 'none',
    membershipStatus: 'guest',
    sortBy: 'priority',
    mode: 'floating'
  };

  var runtimeState = {
    container: null,
    entities: [],
    filter: null,
    getReadinessOptions: null,
    rerenderGrid: null,
    depthStack: [],
    currentFrame: null,
    docsCache: new Map(),
    publicVideosCache: null,
    floatingClip: null,
    returnAfterAuth: null,
    waveSubscribed: false,
    waveMessages: [],
    waveRoomStatus: 'closed',
    repliesList: [],
    repliesStatus: 'idle',
    apiOriginAuthorized: false,
    waveHttpReady: false,
    pendingReturnConsumed: false,
    outboundAuthIntentPending: false,
    navigateTo: function (url) {
      if (typeof window !== 'undefined' && window.location && typeof window.location.assign === 'function') {
        window.location.assign(url);
      } else if (typeof window !== 'undefined' && window.location) {
        window.location.href = url;
      }
    }
  };

  function isLoopbackHost() {
    var host = typeof window !== 'undefined' && window.location ? window.location.hostname : '';
    return ['localhost', '127.0.0.1', '[::1]'].includes(host);
  }

  function skinFor(foundupId) {
    return SKIN_TOKENS[foundupId] || { top: '#1e2030', bottom: '#0b0c14', accent: '#f5c451', badge: 'FoundUp' };
  }

  function esc(val) {
    var div = document.createElement('div');
    div.textContent = val == null ? '' : String(val);
    return div.innerHTML;
  }

  function getAuthHeaders() {
    return sessionState.authToken ? { Authorization: 'Bearer ' + sessionState.authToken } : {};
  }

  function restoreSessionStorage() {
    try {
      if (!isLoopbackHost() || typeof sessionStorage === 'undefined') return;
      var saved = sessionStorage.getItem('fx_trial_session');
      if (!saved) return;
      var parsed = JSON.parse(saved);
      if (parsed && typeof parsed.authToken === 'string' && parsed.authToken) {
        sessionState.principalId = String(parsed.principalId || parsed.authToken);
        sessionState.authToken = parsed.authToken;
        sessionState.membershipStatus = String(parsed.membershipStatus || 'unknown');
      }
    } catch (_) { /* Ignore malformed storage */ }
  }

  function persistSessionStorage() {
    try {
      if (!isLoopbackHost() || typeof sessionStorage === 'undefined') return;
      if (!sessionState.authToken || sessionState.tokenSource === 'clerk') {
        sessionStorage.removeItem('fx_trial_session');
      } else {
        sessionStorage.setItem('fx_trial_session', JSON.stringify({
          principalId: sessionState.principalId,
          authToken: sessionState.authToken,
          membershipStatus: sessionState.membershipStatus
        }));
      }
    } catch (_) { /* Ignore */ }
  }

  async function syncClerkSessionToken() {
    if (typeof window === 'undefined' || !window.Clerk) return;
    try {
      if (window.Clerk.session && typeof window.Clerk.session.getToken === 'function') {
        if (!sessionState.authToken || sessionState.tokenSource === 'clerk') {
          var tok = await window.Clerk.session.getToken();
          if (typeof tok === 'string' && tok) {
            sessionState.authToken = tok;
            sessionState.tokenSource = 'clerk';
            sessionState.principalId = window.Clerk.session.id || 'clerk_session';
          }
        }
      } else if (sessionState.tokenSource === 'clerk') {
        sessionState.authToken = '';
        sessionState.tokenSource = 'none';
        sessionState.principalId = null;
        sessionState.membershipStatus = 'guest';
      }
    } catch (_) { /* Keep current session state fail-closed */ }
  }

  async function refreshEntitlementFromServer() {
    await syncClerkSessionToken();
    try {
      var resp = await fetch('/pfmall/tile-feedback/entitlement', {
        method: 'GET',
        credentials: 'same-origin',
        headers: getAuthHeaders()
      });
      if (!resp.ok) return sessionState.membershipStatus;
      var data = await resp.json();
      if (typeof data.membership_status === 'string') {
        sessionState.membershipStatus = data.membership_status;
        persistSessionStorage();
      }
    } catch (_) { /* Static hosting build keeps guest/default status */ }
    return sessionState.membershipStatus;
  }

  function configureIntegrations() {
    restoreSessionStorage();
    if (window.mallTileFeedback) {
      var cameraDest = 'https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/';
      if (typeof window.mallVideoProjection?.cameraDestination === 'function') {
        try {
          cameraDest = String(window.mallVideoProjection.cameraDestination() || cameraDest).split('?')[0];
        } catch (_) { /* Keep default camera host */ }
      }
      window.mallTileFeedback.configure({
        apiBase: '',
        getAuthHeaders: getAuthHeaders,
        getMembershipStatus: function () { return sessionState.membershipStatus; },
        autoPostBaseUrl: cameraDest,
        fixtureCaptureEnabled: isLoopbackHost(),
        onRequireMembership: function (detail) {
          openMembershipModal(detail);
        }
      });
    }
    if (window.mallWaveRooms && !runtimeState.waveHttpReady && isLoopbackHost() &&
        typeof window.mallWaveRooms.registerHttpAdapter === 'function') {
      runtimeState.waveHttpReady = window.mallWaveRooms.registerHttpAdapter({
        apiBase: '',
        getAuthHeader: function () {
          return sessionState.authToken ? 'Bearer ' + sessionState.authToken : '';
        },
        getMembershipStatus: function () { return sessionState.membershipStatus; },
        resolveWaveletUri: function (ctx) {
          var slug = String(ctx.tileId || ctx.foundupId).replace(/[^A-Za-z0-9._:-]/g, '_');
          return 'wave://' + ctx.foundupId + '/tile:' + ctx.foundupId + ':' + slug + '/member/feedback';
        }
      });
    }
    if (window.mallWaveRooms && !runtimeState.waveSubscribed) {
      runtimeState.waveSubscribed = true;
      window.mallWaveRooms.subscribe(function (ev) {
        runtimeState.waveRoomStatus = ev.status;
        if (ev.status === 'ready' && ev.room) {
          runtimeState.waveMessages = ev.room.messages || [];
        } else if (['revoked', 'denied', 'membership_required', 'closed'].includes(ev.status)) {
          runtimeState.waveMessages = [];
          if (runtimeState.currentFrame && runtimeState.currentFrame.view === 'wave' &&
              (ev.status === 'revoked' || ev.status === 'membership_required')) {
            renderActiveStageSurface();
          }
        }
      });
    }
    if (!runtimeState.sessionEventsBound && typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
      runtimeState.sessionEventsBound = true;
      ['mall:session-changed', 'mall:membership-changed'].forEach(function (evName) {
        window.addEventListener(evName, async function () {
          var verified = await refreshEntitlementFromServer();
          if (verified !== 'active') {
            purgeProtectedViewBuffersOnly();
          }
          updateTopBarPill();
          if (runtimeState.currentFrame) renderCurrentStage();
        });
      });
    }
  }

  async function applyLocalTrialIdentity(token, labelStatus) {
    sessionState.authToken = token || '';
    sessionState.tokenSource = token ? 'loopback' : 'none';
    sessionState.principalId = token || null;
    sessionState.membershipStatus = token ? (labelStatus || 'unknown') : 'guest';
    persistSessionStorage();
    if (!token) {
      purgeOnSignOutOrRevocation();
      return 'guest';
    }
    var verified = await refreshEntitlementFromServer();
    if (verified !== 'active') {
      purgeProtectedViewBuffersOnly();
    }
    updateTopBarPill();
    return verified;
  }

  function purgeProtectedViewBuffersOnly() {
    runtimeState.waveMessages = [];
    runtimeState.repliesList = [];
    window.mallWaveRooms?.close?.();
    window.mallTileFeedback?.purgeProtectedState?.();
    if (runtimeState.currentFrame && ['wave', 'feedback'].includes(runtimeState.currentFrame.view)) {
      runtimeState.currentFrame.view = 'about';
    }
    runtimeState.depthStack.forEach(function (frame) {
      if (frame && ['wave', 'feedback'].includes(frame.view)) {
        frame.view = 'about';
      }
    });
  }

  function purgeOnSignOutOrRevocation() {
    sessionState.principalId = null;
    sessionState.authToken = '';
    sessionState.tokenSource = 'none';
    sessionState.membershipStatus = 'guest';
    persistSessionStorage();
    purgeProtectedViewBuffersOnly();
    updateTopBarPill();
    if (runtimeState.currentFrame) {
      renderCurrentStage();
    }
  }

  async function loadPublicDocsForFoundUp(foundupId) {
    if (runtimeState.docsCache.has(foundupId)) {
      return runtimeState.docsCache.get(foundupId);
    }
    var targetUrl = DOC_MANIFEST_MAP[foundupId] || DOC_MANIFEST_MAP.mall;
    try {
      var resp = await fetch(targetUrl, { credentials: 'same-origin' });
      if (!resp.ok) throw new Error('doc_manifest_unavailable');
      var data = await resp.json();
      var docs = Array.isArray(data.documents) ? data.documents :
        Array.isArray(data.docs) ? data.docs :
        Array.isArray(data.items) ? data.items : [];
      var normalized = docs.map(function (d, i) {
        var sections = Array.isArray(d.sections) ? d.sections : [];
        var combinedBody = sections.length
          ? sections.map(function (sec) { return (sec.heading ? sec.heading + ': ' : '') + (sec.body || ''); }).join('\n\n')
          : String(d.body || d.content || d.subtitle || d.summary || 'Approved public documentation.');
        var anchorList = sections.length
          ? sections.map(function (sec) { return String(sec.section_id || 'sec'); }).slice(0, 6)
          : (Array.isArray(d.anchors) && d.anchors.length ? d.anchors : ['sec-overview', 'sec-architecture', 'sec-evidence']);
        return {
          tileId: String(d.doc_id || d.id || (foundupId + '-doc-' + i)),
          title: String(d.title || d.name || 'Public Document'),
          summary: String(d.subtitle || d.summary || d.excerpt || ''),
          body: combinedBody,
          sections: sections,
          sourceRevision: String(d.pinned_revision || d.source_revision || d.revision || d.sha || 'public_v1'),
          anchors: anchorList
        };
      });
      if (!normalized.length) throw new Error('empty_docs_manifest');
      runtimeState.docsCache.set(foundupId, normalized);
      return normalized;
    } catch (_) {
      var fallback = [{
        tileId: foundupId + '-about-brief',
        title: foundupId + ' Public Overview',
        summary: 'Approved public specification and roadmap summary.',
        body: 'Public discovery overview. Official public documentation renders here without requiring membership.',
        sourceRevision: 'public_v1',
        anchors: ['sec-overview', 'sec-roadmap']
      }];
      runtimeState.docsCache.set(foundupId, fallback);
      return fallback;
    }
  }

  async function loadOfficialPublicVideos(foundupId) {
    if (!runtimeState.publicVideosCache) {
      try {
        var resp = await fetch('/member/mall-public-video-catalog.json', { credentials: 'same-origin' });
        if (resp.ok) {
          var data = await resp.json();
          runtimeState.publicVideosCache = data;
        } else {
          runtimeState.publicVideosCache = {};
        }
      } catch (_) {
        runtimeState.publicVideosCache = {};
      }
    }
    var src = runtimeState.publicVideosCache || {};
    var scopedBucket = src && typeof src === 'object' ? src[foundupId] : null;
    var items = Array.isArray(scopedBucket?.lane?.videos) ? scopedBucket.lane.videos :
      Array.isArray(scopedBucket?.videos) ? scopedBucket.videos :
      Array.isArray(src) ? src :
      Array.isArray(src.videos) ? src.videos :
      Array.isArray(src.items) ? src.items : [];
    var filtered = items.filter(function (v) {
      if (scopedBucket) return true;
      var fid = v.foundup_id || src.foundup_id || 'hpc';
      return fid === foundupId;
    });
    return filtered.slice(0, 12).map(function (v, idx) {
      return {
        videoId: String(v.video_id || v.id || (foundupId + '-clip-' + idx)),
        title: String(v.title || 'Official Public Clip #' + (idx + 1)),
        durationLabel: String(v.duration_seconds ? (v.duration_seconds + 's') : (v.duration || '0:45')),
        sourceRevision: String(v.source_revision || 'public_clip_v1'),
        summary: String(v.description || v.summary || 'Approved public FoundUp video clip.'),
        embedUrl: typeof v.embed_url === 'string' ? v.embed_url : ''
      };
    });
  }

  function updateTopBarPill() {
    var pill = document.querySelector('.fx-member-pill');
    if (!pill) return;
    pill.dataset.status = sessionState.membershipStatus;
    pill.textContent = sessionState.membershipStatus === 'active'
      ? 'Member · Active'
      : sessionState.authToken
        ? ('Account: ' + sessionState.membershipStatus)
        : 'Guest · Log in';
  }

  function ensureChrome(container) {
    container.classList.add('fx-hpc-converged');
    var rootShell = container.closest('.entry-shell') || document.body;
    rootShell.classList.add('fx-shell-converged');

    if (!rootShell.querySelector('.fx-bottom-dock')) {
      var dock = document.createElement('nav');
      dock.className = 'fx-bottom-dock';
      dock.setAttribute('aria-label', 'Fractal Mall Search Dock');

      var plusBtn = document.createElement('button');
      plusBtn.type = 'button';
      plusBtn.className = 'fx-dock-btn';
      plusBtn.dataset.fxAction = 'toggle-plus';
      plusBtn.setAttribute('aria-label', 'Options and filters');
      plusBtn.textContent = '+';

      var backBtn = document.createElement('button');
      backBtn.type = 'button';
      backBtn.className = 'fx-dock-btn';
      backBtn.dataset.fxAction = 'dock-back';
      backBtn.textContent = 'Back';
      backBtn.hidden = true;

      var homeBtn = document.createElement('button');
      homeBtn.type = 'button';
      homeBtn.className = 'fx-dock-btn';
      homeBtn.dataset.fxAction = 'dock-home';
      homeBtn.textContent = 'Home';
      homeBtn.hidden = true;

      var camBtn = document.createElement('button');
      camBtn.type = 'button';
      camBtn.className = 'fx-dock-btn';
      camBtn.dataset.fxAction = 'dock-camera';
      camBtn.setAttribute('aria-label', 'Record video reply');
      camBtn.textContent = 'Cam';

      var waveBtn = document.createElement('button');
      waveBtn.type = 'button';
      waveBtn.className = 'fx-dock-btn';
      waveBtn.dataset.fxAction = 'dock-wave';
      waveBtn.setAttribute('aria-label', 'Open WAVE discussion');
      waveBtn.textContent = 'WAVE';

      var existingSearch = container.querySelector('#showcaseSearch');
      var searchInput = existingSearch || document.createElement('input');
      searchInput.type = 'search';
      searchInput.className = 'fx-dock-search';
      searchInput.placeholder = 'Search tiles…';
      searchInput.setAttribute('aria-label', 'Search FoundUps projects or tiles');

      dock.append(plusBtn, backBtn, homeBtn, searchInput, camBtn, waveBtn);
      rootShell.appendChild(dock);

      var plusSheet = document.createElement('div');
      plusSheet.className = 'fx-plus-sheet';
      plusSheet.hidden = true;
      var sheetTitle = document.createElement('h4');
      sheetTitle.style.margin = '0 0 10px';
      sheetTitle.textContent = 'Mall Controls & Membership';

      var existingReadiness = container.querySelector('#showcaseReadiness');
      var readinessWrap = document.createElement('div');
      readinessWrap.style.marginBottom = '10px';
      if (existingReadiness) readinessWrap.appendChild(existingReadiness);

      var sortRow = document.createElement('div');
      sortRow.className = 'fx-btn-row';
      ['priority', 'alpha', 'readiness'].forEach(function (mode) {
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'fx-btn';
        b.dataset.fxSort = mode;
        b.textContent = SORT_LABELS[mode];
        b.addEventListener('click', function () {
          sessionState.sortBy = mode;
          if (runtimeState.rerenderGrid && !runtimeState.currentFrame) {
            applyShowcaseSortAndDecorate();
          }
        });
        sortRow.appendChild(b);
      });

      var acctSection = document.createElement('div');
      acctSection.style.marginTop = '12px';
      acctSection.className = 'fx-account-controls';

      plusSheet.append(sheetTitle, readinessWrap, sortRow, acctSection);
      rootShell.appendChild(plusSheet);

      plusBtn.addEventListener('click', function () {
        plusSheet.hidden = !plusSheet.hidden;
        if (!plusSheet.hidden) renderAccountControls(acctSection);
      });
      backBtn.addEventListener('click', function () { stepBack(); });
      homeBtn.addEventListener('click', function () { goHome(); });
      camBtn.addEventListener('click', function () { openCameraForCurrentTarget(); });
      waveBtn.addEventListener('click', function () { openWaveForCurrentTarget(); });
    }

    if (!rootShell.querySelector('.fx-modal-backdrop')) {
      var modalBackdrop = document.createElement('div');
      modalBackdrop.className = 'fx-modal-backdrop';
      modalBackdrop.hidden = true;
      var modalCard = document.createElement('div');
      modalCard.className = 'fx-modal-card';
      modalBackdrop.appendChild(modalCard);
      modalBackdrop.addEventListener('click', function (ev) {
        if (ev.target === modalBackdrop) {
          window.mallTileFeedback?.discardComposer?.();
          modalBackdrop.hidden = true;
        }
      });
      rootShell.appendChild(modalBackdrop);
    }

    window.addEventListener('mallMembershipPrompt', function (ev) {
      openMembershipModal(ev.detail || {});
    });
  }

  function renderAccountControls(target) {
    target.replaceChildren();
    var summary = document.createElement('p');
    summary.style.fontSize = '0.78rem';
    summary.style.margin = '0 0 8px';
    summary.textContent = 'Membership status: ' + sessionState.membershipStatus +
      (sessionState.tokenSource === 'clerk' ? ' (Clerk session)' : '');
    target.appendChild(summary);

    var primaryStatus = document.createElement('p');
    primaryStatus.className = 'fx-topbar-sub';
    var primaryRow = document.createElement('div');
    primaryRow.className = 'fx-btn-row';
    if (sessionState.membershipStatus === 'guest' || !sessionState.authToken) {
      var sheetLoginBtn = document.createElement('button');
      sheetLoginBtn.type = 'button';
      sheetLoginBtn.className = 'fx-btn fx-btn-primary';
      sheetLoginBtn.textContent = 'Log in';
      sheetLoginBtn.addEventListener('click', function () {
        navigateToMainLogin({
          action: 'login',
          fromRoot: !runtimeState.currentFrame,
          targetView: runtimeState.currentFrame?.view || 'wave'
        }, primaryStatus);
      });
      primaryRow.appendChild(sheetLoginBtn);
    }
    if (sessionState.membershipStatus !== 'active') {
      var sheetJoinBtn = document.createElement('button');
      sheetJoinBtn.type = 'button';
      sheetJoinBtn.className = sessionState.authToken ? 'fx-btn fx-btn-primary' : 'fx-btn';
      sheetJoinBtn.textContent = sessionState.membershipStatus === 'expired' ? 'Renew membership' : 'Become a member';
      sheetJoinBtn.addEventListener('click', function () {
        navigateToMembershipEnrollment({
          action: 'join',
          fromRoot: !runtimeState.currentFrame,
          targetView: runtimeState.currentFrame?.view || 'wave'
        }, primaryStatus);
      });
      primaryRow.appendChild(sheetJoinBtn);
    }
    if (primaryRow.children.length) {
      target.append(primaryRow, primaryStatus);
    }

    if (!isLoopbackHost()) return;
    var p = document.createElement('p');
    p.className = 'fx-divider-note';
    p.style.fontSize = '0.78rem';
    p.style.margin = '8px 0';
    p.textContent = 'Local Test Session Fixture (synthetic accounts — no billing charge):';
    target.appendChild(p);
    var row = document.createElement('div');
    row.className = 'fx-btn-row';
    [
      { label: 'Guest', token: '', status: 'guest' },
      { label: 'Free Account', token: 'free_acct', status: 'free' },
      { label: 'Expired', token: 'expired_acct', status: 'expired' },
      { label: 'Active Member (6mo+)', token: 'member_a', status: 'active' },
      { label: 'Team Lead', token: 'team_lead', status: 'active' }
    ].forEach(function (preset) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'fx-btn' + (sessionState.authToken === preset.token ? ' fx-btn-primary' : '');
      btn.textContent = preset.label;
      btn.addEventListener('click', async function () {
        await applyLocalTrialIdentity(preset.token, preset.status);
        renderAccountControls(target);
        document.querySelector('.fx-plus-sheet').hidden = true;
        if (runtimeState.currentFrame) renderCurrentStage();
      });
      row.appendChild(btn);
    });
    target.appendChild(row);
  }

  function syncDockDepthButtons() {
    var backBtn = document.querySelector('[data-fx-action="dock-back"]');
    var homeBtn = document.querySelector('[data-fx-action="dock-home"]');
    var inTile = Boolean(runtimeState.currentFrame);
    if (backBtn) backBtn.hidden = !inTile;
    if (homeBtn) homeBtn.hidden = !inTile;
  }

  function applyShowcaseSortAndDecorate() {
    var grid = runtimeState.container?.querySelector('#showcaseGrid');
    if (!grid) return;
    var cards = Array.from(grid.querySelectorAll('.portfolio-card'));
    var byId = new Map(runtimeState.entities.map(function (e) { return [e.foundup_id, e]; }));

    if (sessionState.sortBy === 'alpha') {
      cards.sort(function (a, b) {
        var na = (a.querySelector('.portfolio-card-name')?.textContent || '').toLowerCase();
        var nb = (b.querySelector('.portfolio-card-name')?.textContent || '').toLowerCase();
        return na.localeCompare(nb);
      });
      cards.forEach(function (c) { grid.appendChild(c); });
    } else if (sessionState.sortBy === 'readiness') {
      cards.sort(function (a, b) {
        var ra = a.querySelector('.portfolio-badge-readiness')?.textContent || '';
        var rb = b.querySelector('.portfolio-badge-readiness')?.textContent || '';
        return ra.localeCompare(rb);
      });
      cards.forEach(function (c) { grid.appendChild(c); });
    }

    cards.forEach(function (card) {
      var links = card.querySelector('.portfolio-card-links');
      var fid = links?.getAttribute('data-foundup-id') || '';
      var skin = skinFor(fid);
      card.style.setProperty('--skin-top', skin.top);
      card.style.setProperty('--skin-bottom', skin.bottom);
      card.style.setProperty('--skin-accent', skin.accent);
      card.dataset.foundupId = fid;
      if (!card.dataset.fxWired) {
        card.dataset.fxWired = '1';
        card.tabIndex = 0;
        card.setAttribute('role', 'button');
        var enterFn = function (ev) {
          if (ev.target && ev.target.closest('a') && !ev.target.closest('.portfolio-link-btn-main')) return;
          if (ev.metaKey || ev.ctrlKey || ev.shiftKey) return;
          ev.preventDefault();
          var item = byId.get(fid);
          if (item) enterFoundUpTile(item, { view: 'all' });
        };
        card.addEventListener('click', enterFn);
        card.addEventListener('keydown', function (ev) {
          if (ev.key === 'Enter' || ev.key === ' ') enterFn(ev);
        });
      }
    });
  }

  function injectTopBar(parentEl) {
    var existing = parentEl.querySelector('.fx-topbar');
    if (existing) return existing;
    var bar = document.createElement('header');
    bar.className = 'fx-topbar';

    var brand = document.createElement('a');
    brand.href = '/f/';
    brand.className = 'fx-brand-pill';
    brand.addEventListener('click', function (ev) {
      if (!ev.metaKey && !ev.ctrlKey) {
        ev.preventDefault();
        goHome();
      }
    });
    var img = document.createElement('img');
    img.src = '/logo-dog.png';
    img.alt = '';
    var brandText = document.createElement('span');
    brandText.textContent = 'Play FoundUps · Exchange';
    brand.append(img, brandText);

    var meta = document.createElement('div');
    meta.className = 'fx-topbar-meta';
    var pill = document.createElement('button');
    pill.type = 'button';
    pill.className = 'fx-member-pill';
    pill.addEventListener('click', function () {
      if (!isLoopbackHost() && sessionState.membershipStatus === 'guest' && !sessionState.authToken) {
        navigateToMainLogin({
          action: 'login',
          fromRoot: !runtimeState.currentFrame,
          targetView: runtimeState.currentFrame?.view || 'wave'
        });
        return;
      }
      var sheet = document.querySelector('.fx-plus-sheet');
      if (sheet) {
        sheet.hidden = false;
        renderAccountControls(sheet.querySelector('.fx-account-controls'));
      }
    });
    meta.appendChild(pill);
    bar.append(brand, meta);
    parentEl.prepend(bar);
    updateTopBarPill();
    return bar;
  }

  function currentFeedbackTarget() {
    var f = runtimeState.currentFrame;
    if (!f) {
      return { foundupId: 'classaction', tileId: 'exchange-root', level: 0, targetKind: 'tile', title: 'FoundUps Exchange' };
    }
    if (f.view === 'documents' && f.selectedDoc) {
      return {
        foundupId: f.foundupId,
        tileId: f.docTileId || (f.foundupId + '/docs/' + f.selectedDoc.tileId),
        level: f.level,
        targetKind: 'document',
        sourceRevision: f.selectedDoc.sourceRevision,
        passageAnchor: f.passageAnchor || 'sec-overview',
        title: f.selectedDoc.title
      };
    }
    if (f.view === 'videos' && f.selectedVideo) {
      return {
        foundupId: f.foundupId,
        tileId: f.tileId,
        level: f.level,
        targetKind: 'video',
        sourceRevision: f.selectedVideo.sourceRevision,
        videoId: f.selectedVideo.videoId,
        timestampSec: f.timestampSec || 0,
        title: f.selectedVideo.title
      };
    }
    return {
      foundupId: f.foundupId,
      tileId: f.tileId,
      level: f.level,
      targetKind: 'tile',
      sourceRevision: f.sourceRevision || 'public_v1',
      title: f.title
    };
  }

  function currentWaveContext() {
    var t = currentFeedbackTarget();
    var rev40 = t.sourceRevision && /^[a-f0-9]{40}$/.test(t.sourceRevision)
      ? t.sourceRevision
      : undefined;
    var ctx = { foundupId: t.foundupId, tileId: t.tileId, level: t.level };
    if (rev40) ctx.sourceRevision = rev40;
    return ctx;
  }

  function snapshotCurrentFrameForStack() {
    if (!runtimeState.currentFrame) return null;
    var docReader = document.querySelector('.fx-doc-reader');
    if (docReader) runtimeState.currentFrame.docScrollTop = docReader.scrollTop;
    runtimeState.currentFrame.pageScrollY = window.scrollY || 0;
    runtimeState.currentFrame.searchQuery = runtimeState.filter?.query || '';
    runtimeState.currentFrame.readiness = runtimeState.filter?.readiness || '';
    return Object.assign({}, runtimeState.currentFrame);
  }

  function enterFoundUpTile(item, options) {
    if (!item || !item.foundup_id) return;
    if (runtimeState.currentFrame) {
      runtimeState.depthStack.push(snapshotCurrentFrameForStack());
    } else {
      runtimeState.depthStack.push({
        isRoot: true,
        pageScrollY: window.scrollY || 0,
        searchQuery: runtimeState.filter?.query || '',
        readiness: runtimeState.filter?.readiness || ''
      });
    }
    runtimeState.currentFrame = {
      foundupId: item.foundup_id,
      tileId: options?.tileId || item.foundup_id,
      level: options?.level || 1,
      title: options?.title || item.display_name || item.foundup_id,
      item: item,
      view: options?.view || 'all',
      selectedDoc: options?.selectedDoc || null,
      docTileId: options?.docTileId || null,
      passageAnchor: options?.passageAnchor || 'sec-overview',
      docScrollTop: 0,
      selectedVideo: options?.selectedVideo || null,
      timestampSec: 0,
      videoPaused: true,
      sourceRevision: options?.sourceRevision || 'public_v1'
    };
    if (window.history && typeof window.history.pushState === 'function') {
      try {
        window.history.pushState({ fxTile: item.foundup_id }, '', '/f/' + encodeURIComponent(item.foundup_id));
      } catch (_) { /* ignore */ }
    }
    renderCurrentStage();
  }

  function stepBack() {
    if (!runtimeState.depthStack.length) {
      goHome();
      return;
    }
    var prev = runtimeState.depthStack.pop();
    if (prev.isRoot) {
      runtimeState.currentFrame = null;
      restoreRootView(prev);
      return;
    }
    if (sessionState.membershipStatus !== 'active' && ['wave', 'feedback'].includes(prev.view)) {
      prev.view = 'about';
    }
    runtimeState.currentFrame = prev;
    renderCurrentStage();
    setTimeout(function () {
      var dr = document.querySelector('.fx-doc-reader');
      if (dr && prev.docScrollTop) dr.scrollTop = prev.docScrollTop;
      if (typeof prev.pageScrollY === 'number') window.scrollTo(0, prev.pageScrollY);
    }, 0);
  }

  function goHome() {
    runtimeState.depthStack = [];
    runtimeState.currentFrame = null;
    if (window.history && typeof window.history.pushState === 'function') {
      try { window.history.pushState({ fxRoot: true }, '', '/f/'); } catch (_) { /* ignore */ }
    }
    restoreRootView({});
  }

  function restoreRootView(prev) {
    var rootHost = runtimeState.container?.querySelector('.portfolio-container') || runtimeState.container;
    if (!rootHost) return;
    var grid = rootHost.querySelector('#showcaseGrid');
    if (!grid) {
      window.location.href = '/f/';
      return;
    }
    var stageEl = rootHost.querySelector('.fx-tile-stage');
    if (stageEl) stageEl.remove();
    grid.hidden = false;
    syncDockDepthButtons();
    if (runtimeState.filter && typeof prev.searchQuery === 'string') {
      runtimeState.filter.query = prev.searchQuery;
      var sEl = document.querySelector('#showcaseSearch');
      if (sEl) sEl.value = prev.searchQuery;
    }
    if (runtimeState.rerenderGrid) {
      runtimeState.rerenderGrid();
      applyShowcaseSortAndDecorate();
    }
    if (typeof prev.pageScrollY === 'number') {
      setTimeout(function () { window.scrollTo(0, prev.pageScrollY); }, 0);
    }
  }

  function renderCurrentStage() {
    var f = runtimeState.currentFrame;
    if (!f || !runtimeState.container) return;
    var host = runtimeState.container.querySelector('.portfolio-container') || runtimeState.container;
    injectTopBar(host);
    var grid = host.querySelector('#showcaseGrid');
    if (grid) grid.hidden = true;
    var legacyEntry = host.querySelector('.entry-hero');
    if (legacyEntry) {
      host.querySelectorAll('.play-entry, .project-search, .entry-canonical-route, .entry-hero, .entry-readiness-block, .entry-cta-block, .entry-description, .entry-footer').forEach(function (el) {
        el.hidden = true;
      });
    }

    var stage = host.querySelector('.fx-tile-stage');
    if (!stage) {
      stage = document.createElement('section');
      stage.className = 'fx-tile-stage';
      host.appendChild(stage);
    }
    var skin = skinFor(f.foundupId);
    stage.style.setProperty('--skin-top', skin.top);
    stage.style.setProperty('--skin-bottom', skin.bottom);
    stage.style.setProperty('--skin-accent', skin.accent);

    stage.replaceChildren();
    var banner = document.createElement('div');
    banner.className = 'fx-stage-banner';
    var left = document.createElement('div');
    var crumb = document.createElement('div');
    crumb.className = 'fx-stage-crumb';
    crumb.textContent = 'Level ' + f.level + ' · ' + f.foundupId + ' · ' + f.tileId;
    var h1 = document.createElement('h1');
    h1.className = 'fx-stage-title';
    h1.textContent = f.title;
    left.append(crumb, h1);

    var tabs = document.createElement('div');
    tabs.className = 'fx-stage-tabs';
    tabs.setAttribute('role', 'tablist');
    [
      { id: 'all', label: 'All' },
      { id: 'about', label: 'About' },
      { id: 'documents', label: 'Documents' },
      { id: 'videos', label: 'Videos' },
      { id: 'wave', label: sessionState.membershipStatus === 'active' ? 'WAVE' : '🔒 WAVE' },
      { id: 'feedback', label: sessionState.membershipStatus === 'active' ? 'Video Feedback' : '🔒 Member videos' }
    ].forEach(function (t) {
      var btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'fx-tab-btn';
      btn.setAttribute('role', 'tab');
      btn.setAttribute('aria-selected', f.view === t.id ? 'true' : 'false');
      btn.dataset.fxView = t.id;
      btn.textContent = t.label;
      btn.addEventListener('click', function () {
        f.view = t.id;
        tabs.querySelectorAll('.fx-tab-btn').forEach(function (el) {
          el.setAttribute('aria-selected', el.dataset.fxView === f.view ? 'true' : 'false');
        });
        renderActiveStageSurface();
      });
      tabs.appendChild(btn);
    });

    banner.append(left, tabs);

    var surface = document.createElement('div');
    surface.className = 'fx-stage-surface';
    stage.append(banner, surface);

    syncDockDepthButtons();
    if (typeof window.scrollTo === 'function') window.scrollTo(0, 0);
    renderActiveStageSurface();
  }

  async function renderActiveStageSurface() {
    var f = runtimeState.currentFrame;
    var surface = document.querySelector('.fx-stage-surface');
    if (!f || !surface) return;
    surface.replaceChildren();

    if (f.view === 'all') {
      await renderAllChildrenSurface(f, surface);
    } else if (f.view === 'about') {
      renderAboutSurface(f, surface);
    } else if (f.view === 'documents') {
      await renderDocumentsSurface(f, surface);
    } else if (f.view === 'videos') {
      await renderVideosSurface(f, surface);
    } else if (f.view === 'wave') {
      await renderWaveSurface(f, surface);
    } else if (f.view === 'feedback') {
      await renderFeedbackSurface(f, surface);
    }
  }

  async function renderAllChildrenSurface(f, surface) {
    var docs = await loadPublicDocsForFoundUp(f.foundupId);
    var vids = await loadOfficialPublicVideos(f.foundupId);
    var grid = document.createElement('div');
    grid.className = 'fx-subtile-grid';

    docs.forEach(function (doc) {
      var card = document.createElement('button');
      card.type = 'button';
      card.className = 'fx-subtile-card';
      card.innerHTML = '<span class="fx-subtile-kind">Document · Free</span>' +
        '<span class="fx-subtile-title">' + esc(doc.title) + '</span>' +
        '<span class="fx-topbar-sub">' + esc(doc.sourceRevision.slice(0, 12)) + '</span>';
      card.addEventListener('click', function () {
        runtimeState.depthStack.push(snapshotCurrentFrameForStack());
        runtimeState.currentFrame = Object.assign({}, f, {
          tileId: f.foundupId + '/docs/' + doc.tileId,
          level: f.level + 1,
          title: doc.title,
          view: 'documents',
          selectedDoc: doc,
          docTileId: f.foundupId + '/docs/' + doc.tileId,
          passageAnchor: doc.anchors[0] || 'sec-overview',
          sourceRevision: doc.sourceRevision
        });
        renderCurrentStage();
      });
      grid.appendChild(card);
    });

    vids.slice(0, 4).forEach(function (vid) {
      var card = document.createElement('button');
      card.type = 'button';
      card.className = 'fx-subtile-card';
      card.innerHTML = '<span class="fx-subtile-kind">Video · Free · ' + esc(vid.durationLabel) + '</span>' +
        '<span class="fx-subtile-title">' + esc(vid.title) + '</span>' +
        '<span class="fx-topbar-sub">' + esc(vid.videoId) + '</span>';
      card.addEventListener('click', function () {
        runtimeState.depthStack.push(snapshotCurrentFrameForStack());
        runtimeState.currentFrame = Object.assign({}, f, {
          tileId: f.foundupId + '/videos/' + vid.videoId,
          level: f.level + 1,
          title: vid.title,
          view: 'videos',
          selectedVideo: vid,
          timestampSec: 0,
          videoPaused: true,
          sourceRevision: vid.sourceRevision
        });
        renderCurrentStage();
      });
      grid.appendChild(card);
    });

    var waveTile = document.createElement('button');
    waveTile.type = 'button';
    waveTile.className = 'fx-subtile-card';
    waveTile.innerHTML = '<span class="fx-subtile-kind">' + (sessionState.membershipStatus === 'active' ? 'WAVE' : '🔒 Member') + '</span>' +
      '<span class="fx-subtile-title">WAVE Discussion</span>' +
      '<span class="fx-topbar-sub">6mo+ Member</span>';
    waveTile.addEventListener('click', function () {
      f.view = 'wave';
      renderCurrentStage();
    });

    var fbTile = document.createElement('button');
    fbTile.type = 'button';
    fbTile.className = 'fx-subtile-card';
    fbTile.innerHTML = '<span class="fx-subtile-kind">' + (sessionState.membershipStatus === 'active' ? 'Replies' : '🔒 Member') + '</span>' +
      '<span class="fx-subtile-title">Member Video Feedback</span>' +
      '<span class="fx-topbar-sub">6mo+ Member</span>';
    fbTile.addEventListener('click', function () {
      f.view = 'feedback';
      renderCurrentStage();
    });

    grid.append(waveTile, fbTile);
    surface.appendChild(grid);
  }

  function renderAboutSurface(f, surface) {
    var item = f.item || {};
    var h = document.createElement('h2');
    h.style.marginTop = '0';
    h.textContent = item.display_name || f.title;
    var summary = document.createElement('p');
    summary.textContent = item.public_summary || 'Public FoundUp discovery summary.';
    var canonical = document.createElement('p');
    canonical.className = 'fx-topbar-sub';
    canonical.textContent = 'Canonical route: /f/' + f.foundupId + ' · Readiness: ' + (item.poc_landing_status || 'discoverable_only');
    surface.append(h, summary, canonical);
    if (item.token_symbol) {
      var tok = document.createElement('p');
      tok.className = 'fx-topbar-sub';
      tok.textContent = 'Declared symbol: $' + item.token_symbol + ' (not trading or token deployment evidence).';
      surface.appendChild(tok);
    }
  }

  async function renderDocumentsSurface(f, surface) {
    var docs = await loadPublicDocsForFoundUp(f.foundupId);
    if (!f.selectedDoc || !docs.some(function (d) { return d.tileId === f.selectedDoc.tileId; })) {
      f.selectedDoc = docs[0];
    }
    var doc = f.selectedDoc;
    f.docTileId = f.foundupId + '/docs/' + doc.tileId;
    if (f.tileId === f.docTileId) {
      f.sourceRevision = doc.sourceRevision;
    }

    var switcher = document.createElement('div');
    switcher.className = 'fx-btn-row';
    docs.forEach(function (d) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'fx-btn' + (d.tileId === doc.tileId ? ' fx-btn-primary' : '');
      b.textContent = d.title;
      b.addEventListener('click', function () {
        f.selectedDoc = d;
        f.docTileId = f.foundupId + '/docs/' + d.tileId;
        f.sourceRevision = d.sourceRevision;
        f.passageAnchor = d.anchors[0] || 'sec-overview';
        renderActiveStageSurface();
      });
      switcher.appendChild(b);
    });

    var anchorBar = document.createElement('div');
    anchorBar.style.marginTop = '10px';
    (doc.anchors || ['sec-overview']).forEach(function (anc) {
      var ab = document.createElement('button');
      ab.type = 'button';
      ab.className = 'fx-passage-btn' + (f.passageAnchor === anc ? ' active' : '');
      ab.dataset.anchor = anc;
      ab.textContent = '#' + anc;
      ab.addEventListener('click', function () {
        f.passageAnchor = anc;
        anchorBar.querySelectorAll('.fx-passage-btn').forEach(function (x) {
          x.classList.toggle('active', x.dataset.anchor === anc);
        });
      });
      anchorBar.appendChild(ab);
    });

    var reader = document.createElement('article');
    reader.className = 'fx-doc-reader';
    reader.innerHTML = '<div class="fx-stage-crumb">Edition ' + esc(doc.sourceRevision) + ' · Anchor #' + esc(f.passageAnchor) + '</div>' +
      '<h3 style="margin:6px 0">' + esc(doc.title) + '</h3>' +
      '<p>' + esc(doc.summary) + '</p>' +
      '<p>' + esc(doc.body) + '</p>';

    surface.append(switcher, anchorBar, reader);
  }

  async function renderVideosSurface(f, surface) {
    var vids = await loadOfficialPublicVideos(f.foundupId);
    if (!vids.length) {
      var empty = document.createElement('div');
      empty.innerHTML = '<h3 style="margin-top:0">Official Public Videos</h3>' +
        '<p class="fx-topbar-sub">No approved official public videos are published for ' + esc(f.foundupId) + ' yet.</p>' +
        '<p class="fx-topbar-sub">Use Documents, About, WAVE, or Member Video Feedback at this tile level.</p>';
      surface.appendChild(empty);
      return;
    }
    if (!f.selectedVideo || !vids.some(function (v) { return v.videoId === f.selectedVideo.videoId; })) {
      f.selectedVideo = vids[0];
    }
    var vid = f.selectedVideo;

    var playerBox = document.createElement('div');
    playerBox.className = 'fx-reply-card';
    playerBox.innerHTML = '<div class="fx-stage-crumb">Official Public Clip · Free</div>' +
      '<h3 style="margin:4px 0">' + esc(vid.title) + '</h3>' +
      '<p class="fx-topbar-sub">' + esc(vid.summary) + '</p>' +
      '<p class="fx-topbar-sub" data-fx-playback-status>State: ' + (f.videoPaused ? 'Paused' : 'Playing') + ' @ ' + (f.timestampSec || 0) + 's</p>';

    var controls = document.createElement('div');
    controls.className = 'fx-btn-row';
    var playBtn = document.createElement('button');
    playBtn.type = 'button';
    playBtn.className = 'fx-btn fx-btn-primary';
    playBtn.textContent = f.videoPaused ? 'Play clip' : 'Pause clip';
    playBtn.addEventListener('click', function () {
      f.videoPaused = !f.videoPaused;
      if (!f.videoPaused && f.timestampSec === 0) f.timestampSec = 12;
      renderActiveStageSurface();
    });

    var seekBtn = document.createElement('button');
    seekBtn.type = 'button';
    seekBtn.className = 'fx-btn';
    seekBtn.textContent = '+15s bookmark';
    seekBtn.addEventListener('click', function () {
      f.timestampSec = (f.timestampSec || 0) + 15;
      renderActiveStageSurface();
    });

    var floatBtn = document.createElement('button');
    floatBtn.type = 'button';
    floatBtn.className = 'fx-btn';
    floatBtn.textContent = 'Float clip (keep tile target)';
    floatBtn.addEventListener('click', function () {
      runtimeState.floatingClip = { title: vid.title, videoId: vid.videoId, foundupId: f.foundupId };
      renderFloatingClip();
    });

    controls.append(playBtn, seekBtn, floatBtn);
    playerBox.appendChild(controls);

    var selectorRow = document.createElement('div');
    selectorRow.className = 'fx-btn-row';
    vids.slice(0, 6).forEach(function (v) {
      var vb = document.createElement('button');
      vb.type = 'button';
      vb.className = 'fx-btn' + (v.videoId === vid.videoId ? ' fx-btn-primary' : '');
      vb.textContent = v.title.slice(0, 24);
      vb.addEventListener('click', function () {
        f.selectedVideo = v;
        f.timestampSec = 0;
        renderActiveStageSurface();
      });
      selectorRow.appendChild(vb);
    });

    surface.append(playerBox, selectorRow);
  }

  function renderFloatingClip() {
    var existing = document.querySelector('.fx-floating-clip');
    if (existing) existing.remove();
    if (!runtimeState.floatingClip) return;
    var box = document.createElement('aside');
    box.className = 'fx-floating-clip';
    box.innerHTML = '<strong>Floating: ' + esc(runtimeState.floatingClip.title) + '</strong>' +
      '<p class="fx-topbar-sub" style="margin:4px 0">Floating clip never changes feedback target.</p>';
    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'fx-btn';
    closeBtn.textContent = 'Close float';
    closeBtn.addEventListener('click', function () {
      runtimeState.floatingClip = null;
      box.remove();
    });
    box.appendChild(closeBtn);
    document.body.appendChild(box);
  }

  function admissionActionFor(targetView, action) {
    if (action === 'camera_feedback' || action === 'tile-record') return 'tile-record';
    if (targetView === 'feedback') return 'tile-videos';
    return 'tile-comments';
  }

  function rememberTileIntent(detail) {
    if (detail?.fromRoot === true || (!runtimeState.currentFrame && !detail?.context?.foundupId)) {
      if (window.mallStateRestore && typeof window.mallStateRestore.rememberAdmissionIntent === 'function') {
        return window.mallStateRestore.rememberAdmissionIntent({
          action: 'account',
          returnPath: '/f/'
        });
      }
      return false;
    }
    var target = detail?.context || currentFeedbackTarget();
    var targetView = detail?.targetView === 'feedback' || detail?.action === 'camera_feedback' ? 'feedback' : 'wave';
    var intentInput = {
      action: admissionActionFor(targetView, detail?.action),
      foundupId: target.foundupId,
      tileId: target.tileId,
      targetView: targetView,
      returnPath: '/f/' + target.foundupId
    };
    if (target.sourceRevision) intentInput.sourceRevision = target.sourceRevision;
    if (target.passageAnchor) intentInput.passageAnchor = target.passageAnchor;
    if (target.videoId) intentInput.videoId = target.videoId;
    if (Number.isSafeInteger(target.timestampSec)) intentInput.timestampSec = target.timestampSec;
    if (window.mallStateRestore && typeof window.mallStateRestore.rememberAdmissionIntent === 'function') {
      return window.mallStateRestore.rememberAdmissionIntent(intentInput);
    }
    return false;
  }

  function navigateToMainLogin(detail, statusEl) {
    runtimeState.outboundAuthIntentPending = true;
    if (!rememberTileIntent(detail)) {
      runtimeState.outboundAuthIntentPending = false;
      if (statusEl) {
        statusEl.textContent = 'Could not save safe return target; sign-in navigation paused.';
      }
      return false;
    }
    var loginUrl = typeof window.mallVideoProjection?.signInUrl === 'function'
      ? window.mallVideoProjection.signInUrl(window.location)
      : '/?signin=required';
    runtimeState.navigateTo(loginUrl);
    return true;
  }

  function navigateToMembershipEnrollment(detail, statusEl) {
    runtimeState.outboundAuthIntentPending = true;
    if (!rememberTileIntent(detail)) {
      runtimeState.outboundAuthIntentPending = false;
      if (statusEl) {
        statusEl.textContent = 'Could not save safe return target; membership navigation paused.';
      }
      return false;
    }
    if (typeof window.mallVideoProjection?.openMembership === 'function') {
      var pending = window.mallStateRestore?.peekAdmissionIntent?.();
      window.mallVideoProjection.openMembership(pending);
      return true;
    }
    if (!sessionState.authToken || sessionState.membershipStatus === 'guest') {
      var loginUrl = typeof window.mallVideoProjection?.signInUrl === 'function'
        ? window.mallVideoProjection.signInUrl(window.location)
        : '/?signin=required';
      runtimeState.navigateTo(loginUrl);
      return true;
    }
    var portal = typeof window.mallVideoProjection?.portalOrigin === 'function'
      ? window.mallVideoProjection.portalOrigin(window.location)
      : '';
    runtimeState.navigateTo(portal + '/member/#account');
    return true;
  }

  async function restoreAdmissionReturnIfMatching() {
    if (runtimeState.outboundAuthIntentPending || runtimeState.pendingReturnConsumed || !window.mallStateRestore ||
        typeof window.mallStateRestore.peekAdmissionIntent !== 'function') return false;
    var peeked = window.mallStateRestore.peekAdmissionIntent();
    if (!peeked || !['tile-comments', 'tile-videos', 'tile-record'].includes(peeked.action)) return false;
    var targetFoundUp = runtimeState.currentFrame ? runtimeState.currentFrame.foundupId : null;
    if (targetFoundUp && peeked.foundupId !== targetFoundUp) return false;
    var intent = window.mallStateRestore.consumeAdmissionIntent();
    if (!intent) return false;
    runtimeState.pendingReturnConsumed = true;
    var item = runtimeState.entities.find(function (e) { return e.foundup_id === intent.foundupId; });
    if (!runtimeState.currentFrame && item) {
      enterFoundUpTile(item, { view: 'about' });
    }
    var f = runtimeState.currentFrame;
    if (!f || f.foundupId !== intent.foundupId) return false;
    if (intent.tileId) f.tileId = intent.tileId;
    if (intent.sourceRevision) f.sourceRevision = intent.sourceRevision;
    if (intent.passageAnchor) f.passageAnchor = intent.passageAnchor;
    if (Number.isSafeInteger(intent.timestampSec)) f.timestampSec = intent.timestampSec;
    if (intent.tileId && intent.tileId.indexOf('/docs/') !== -1) {
      f.docTileId = intent.tileId;
      var docSlug = intent.tileId.split('/docs/')[1];
      var docs = await loadPublicDocsForFoundUp(f.foundupId);
      var matchDoc = docs.find(function (d) { return d.tileId === docSlug; });
      if (matchDoc) f.selectedDoc = matchDoc;
    }
    if (intent.videoId) {
      var vids = await loadOfficialPublicVideos(f.foundupId);
      var matchVid = vids.find(function (v) { return v.videoId === intent.videoId; });
      if (matchVid) f.selectedVideo = matchVid;
    }
    if (sessionState.membershipStatus === 'active') {
      f.view = intent.targetView === 'feedback' || intent.action === 'tile-videos' || intent.action === 'tile-record'
        ? 'feedback' : 'wave';
      renderCurrentStage();
      if (intent.action === 'tile-record') {
        openFeedbackComposerModal(currentFeedbackTarget());
      }
      return true;
    }
    f.view = intent.targetView === 'feedback' ? 'feedback' : 'wave';
    renderCurrentStage();
    return true;
  }

  function joinPromptHeadline(targetView, action) {
    if (action === 'camera_feedback') return 'Log in to leave feedback.';
    if (targetView === 'feedback') return 'Log in to watch member videos.';
    return 'Log in to read comments.';
  }

  function buildJoinGateElement(targetView, f) {
    var wrap = document.createElement('section');
    wrap.className = 'fx-join-gate';
    var headline = joinPromptHeadline(targetView, targetView === 'feedback' ? 'watch' : 'read');
    wrap.innerHTML = '<h3>Join the conversation</h3>' +
      '<p><strong>' + esc(headline) + '</strong></p>' +
      '<p>Read member discussions, watch member video responses and contribute your own feedback.</p>' +
      '<p class="fx-join-term">6-month minimum subscription</p>';
    var statusNote = document.createElement('p');
    statusNote.className = 'fx-topbar-sub';
    var row = document.createElement('div');
    row.className = 'fx-btn-row';
    if (sessionState.membershipStatus === 'guest' || !sessionState.authToken) {
      var loginBtn = document.createElement('button');
      loginBtn.type = 'button';
      loginBtn.className = 'fx-btn fx-btn-primary';
      loginBtn.textContent = 'Log in';
      loginBtn.addEventListener('click', function () {
        navigateToMainLogin({ action: 'login', targetView: targetView, context: currentFeedbackTarget() }, statusNote);
      });
      row.appendChild(loginBtn);
    }
    var joinBtn = document.createElement('button');
    joinBtn.type = 'button';
    joinBtn.className = sessionState.authToken ? 'fx-btn fx-btn-primary' : 'fx-btn';
    joinBtn.textContent = sessionState.membershipStatus === 'expired' ? 'Renew membership' : 'Become a member';
    joinBtn.addEventListener('click', function () {
      navigateToMembershipEnrollment({ action: 'join', targetView: targetView, context: currentFeedbackTarget() }, statusNote);
    });
    var backTileBtn = document.createElement('button');
    backTileBtn.type = 'button';
    backTileBtn.className = 'fx-btn';
    backTileBtn.textContent = 'Back to tile';
    backTileBtn.addEventListener('click', function () {
      f.view = f.selectedDoc ? 'documents' : 'about';
      renderCurrentStage();
    });
    row.append(joinBtn, backTileBtn);
    wrap.append(row, statusNote);
    return wrap;
  }

  async function renderWaveSurface(f, surface) {
    surface.replaceChildren();
    if (sessionState.membershipStatus !== 'active') {
      surface.appendChild(buildJoinGateElement('wave', f));
      return;
    }
    var ctx = currentWaveContext();
    var res = window.mallWaveRooms ? await window.mallWaveRooms.open(ctx) : { status: 'unavailable' };
    if (res.status === 'membership_required' || res.status === 'denied' || res.status === 'revoked') {
      if (res.status === 'revoked') purgeProtectedViewBuffersOnly();
      surface.appendChild(buildJoinGateElement('wave', f));
      return;
    }
    if (res.status !== 'ready') {
      var unavail = document.createElement('p');
      unavail.textContent = 'WAVE discussion rooms are not connected on this build.';
      surface.appendChild(unavail);
      return;
    }

    var head = document.createElement('div');
    head.innerHTML = '<h3 style="margin:0 0 4px">' + esc(res.room.title) + '</h3>' +
      '<p class="fx-topbar-sub">Context: ' + esc(ctx.foundupId + ' / ' + ctx.tileId) + '</p>';
    surface.appendChild(head);

    var draft = document.createElement('textarea');
    draft.className = 'fx-dock-search';
    draft.style.width = '100%';
    draft.style.height = '64px';
    draft.style.padding = '8px';
    draft.placeholder = 'Write a member comment for this tile…';
    draft.value = window.mallWaveRooms.getDraft(ctx) || '';
    var statusP = document.createElement('p');
    statusP.className = 'fx-topbar-sub';
    var sendBtn = document.createElement('button');
    sendBtn.type = 'button';
    sendBtn.className = 'fx-btn fx-btn-primary';
    sendBtn.textContent = 'Send';
    var opId = null;
    draft.addEventListener('input', function () {
      opId = null;
      window.mallWaveRooms.saveDraft(draft.value, ctx);
    });
    sendBtn.addEventListener('click', async function () {
      if (!draft.value.trim()) {
        statusP.textContent = 'Enter a comment before sending.';
        return;
      }
      if (!opId) opId = 'fx_op_' + Date.now() + '_' + Math.random().toString(36).slice(2, 7);
      sendBtn.disabled = true;
      statusP.textContent = 'Sending comment…';
      var out = await window.mallWaveRooms.sendComment(draft.value, { clientOpId: opId });
      sendBtn.disabled = false;
      if (out.ok) {
        opId = null;
        draft.value = '';
        await renderWaveSurface(f, surface);
      } else {
        statusP.textContent = out.reason || 'Send failed; draft kept.';
      }
    });
    surface.append(draft, sendBtn, statusP);

    var ol = document.createElement('ol');
    ol.className = 'fx-wave-msg-list';
    (res.room.messages || []).forEach(function (m) {
      var li = document.createElement('li');
      li.className = 'fx-wave-msg';
      li.innerHTML = '<strong>' + esc(m.author) + '</strong><p style="margin:4px 0 0">' + esc(m.text) + '</p>';
      ol.appendChild(li);
    });
    surface.appendChild(ol);
  }

  async function renderFeedbackSurface(f, surface) {
    if (sessionState.membershipStatus !== 'active') {
      surface.appendChild(buildJoinGateElement('feedback', f));
      return;
    }
    var target = currentFeedbackTarget();
    var hdr = document.createElement('div');
    hdr.style.display = 'flex';
    hdr.style.justifyContent = 'space-between';
    hdr.style.alignItems = 'center';
    hdr.innerHTML = '<div><h3 style="margin:0">Member Video Feedback</h3>' +
      '<p class="fx-topbar-sub" style="margin:2px 0 0">Target: ' + esc(target.foundupId + ' / ' + target.tileId + ' (' + target.targetKind + ')') + '</p></div>';
    var recBtn = document.createElement('button');
    recBtn.type = 'button';
    recBtn.className = 'fx-btn fx-btn-primary';
    recBtn.textContent = 'Record video reply (<=60s)';
    recBtn.addEventListener('click', function () {
      openFeedbackComposerModal(target);
    });
    hdr.appendChild(recBtn);
    surface.appendChild(hdr);

    var resp = window.mallTileFeedback
      ? await window.mallTileFeedback.fetchTileReplies(target)
      : { status: 'unavailable', replies: [] };
    if (resp.status === 'membership_required' || resp.status === 'denied') {
      surface.replaceChildren(buildJoinGateElement('feedback', f));
      return;
    }
    if (resp.status !== 'ready') {
      var msg = document.createElement('p');
      msg.className = 'fx-topbar-sub';
      msg.textContent = resp.detail || 'Video feedback service is unavailable in this build.';
      surface.appendChild(msg);
      return;
    }
    if (!resp.replies.length) {
      var empty = document.createElement('p');
      empty.className = 'fx-topbar-sub';
      empty.textContent = 'No member video replies on this tile yet.';
      surface.appendChild(empty);
      return;
    }
    var ul = document.createElement('ul');
    ul.className = 'fx-reply-list';
    for (var rep of resp.replies) {
      var li = document.createElement('li');
      li.className = 'fx-reply-card';
      li.innerHTML = '<strong>' + esc(rep.title || 'Member video reply') + '</strong>' +
        '<p class="fx-topbar-sub" style="margin:4px 0">' + esc(rep.audience + ' · ' + rep.duration_sec + 's · ' + rep.provider) +
        (rep.passage_anchor ? ' · #' + esc(rep.passage_anchor) : '') +
        (rep.timestamp_sec !== null && rep.timestamp_sec !== undefined ? ' · @' + rep.timestamp_sec + 's' : '') + '</p>' +
        (rep.caption ? '<p style="margin:4px 0">' + esc(rep.caption) + '</p>' : '');
      if (rep.playback_state === 'blocked_unprotected_source') {
        var blk = document.createElement('p');
        blk.className = 'fx-topbar-sub';
        blk.textContent = 'Playback blocked: reshareable URL cannot enforce members-only access.';
        li.appendChild(blk);
      } else if (rep.playback_url) {
        var playWrap = document.createElement('div');
        var watchBtn = document.createElement('button');
        watchBtn.type = 'button';
        watchBtn.className = 'fx-btn';
        watchBtn.textContent = 'Play access-controlled reply';
        (function (replyObj, mountWrap, triggerBtn) {
          triggerBtn.addEventListener('click', async function () {
            triggerBtn.disabled = true;
            var media = await window.mallTileFeedback.loadProtectedMedia(replyObj);
            triggerBtn.disabled = false;
            if (!media.ok) {
              mountWrap.textContent = media.detail || 'Access denied or revoked.';
              if (media.status === 'membership_required' || media.status === 'revoked') {
                purgeOnSignOutOrRevocation();
              }
              return;
            }
            mountWrap.replaceChildren();
            var mediaUrl = media.objectUrl || media.mediaUrl;
            var video = document.createElement('video');
            video.className = 'fx-reply-video';
            video.controls = true;
            video.playsInline = true;
            video.preload = 'metadata';
            video.src = mediaUrl;
            video.setAttribute('aria-label', replyObj.title || 'Access-controlled member video reply');
            var metaLine = document.createElement('p');
            metaLine.className = 'fx-topbar-sub';
            metaLine.style.margin = '4px 0 0';
            var sizeKb = replyObj.media_bytes ? (' · ' + Math.max(1, Math.round(replyObj.media_bytes / 1024)) + ' KB') : '';
            metaLine.textContent = 'Access-controlled stream · ' + (media.mediaType || replyObj.media_mime || 'video/webm') + sizeKb;
            mountWrap.append(video, metaLine);
          });
        })(rep, playWrap, watchBtn);
        playWrap.appendChild(watchBtn);
        li.appendChild(playWrap);
      }
      ul.appendChild(li);
    }
    surface.appendChild(ul);
  }

  function openCameraForCurrentTarget() {
    var target = currentFeedbackTarget();
    if (sessionState.membershipStatus !== 'active') {
      openMembershipModal({
        action: 'camera_feedback',
        targetView: 'feedback',
        context: target,
        membershipStatus: sessionState.membershipStatus
      });
      return;
    }
    openFeedbackComposerModal(target);
  }

  function openWaveForCurrentTarget() {
    if (!runtimeState.currentFrame && runtimeState.entities.length) {
      enterFoundUpTile(runtimeState.entities[0], { view: 'wave' });
      return;
    }
    if (runtimeState.currentFrame) {
      runtimeState.currentFrame.view = 'wave';
      renderCurrentStage();
    }
  }

  function openMembershipModal(detail) {
    var backdrop = document.querySelector('.fx-modal-backdrop');
    var card = backdrop?.querySelector('.fx-modal-card');
    if (!backdrop || !card) return;
    runtimeState.returnAfterAuth = {
      frame: snapshotCurrentFrameForStack(),
      targetView: detail?.targetView || 'wave',
      action: detail?.action || 'join'
    };
    card.replaceChildren();
    var headline = joinPromptHeadline(detail?.targetView || 'wave', detail?.action || 'join');
    var body = document.createElement('div');
    body.innerHTML = '<h2 style="margin-top:0">Join the conversation</h2>' +
      '<p><strong>' + esc(headline) + '</strong></p>' +
      '<p>Read member discussions, watch member video responses and contribute your own feedback.</p>' +
      '<p class="fx-join-term">6-month minimum subscription</p>' +
      (detail?.context ? '<p class="fx-topbar-sub">Return target preserved: ' + esc(detail.context.foundupId + ' / ' + detail.context.tileId) + '</p>' : '');
    card.appendChild(body);

    var statusNote = document.createElement('p');
    statusNote.className = 'fx-topbar-sub';

    var primaryRow = document.createElement('div');
    primaryRow.className = 'fx-btn-row';
    if (sessionState.membershipStatus === 'guest' || !sessionState.authToken) {
      var loginMainBtn = document.createElement('button');
      loginMainBtn.type = 'button';
      loginMainBtn.className = 'fx-btn fx-btn-primary';
      loginMainBtn.textContent = 'Log in';
      loginMainBtn.addEventListener('click', function () {
        navigateToMainLogin(detail, statusNote);
      });
      primaryRow.appendChild(loginMainBtn);
    }

    var enrollBtn = document.createElement('button');
    enrollBtn.type = 'button';
    enrollBtn.className = sessionState.authToken ? 'fx-btn fx-btn-primary' : 'fx-btn';
    enrollBtn.textContent = sessionState.membershipStatus === 'expired' ? 'Renew membership' : 'Become a member';
    enrollBtn.addEventListener('click', function () {
      navigateToMembershipEnrollment(detail, statusNote);
    });

    var cancelBtn = document.createElement('button');
    cancelBtn.type = 'button';
    cancelBtn.className = 'fx-btn';
    cancelBtn.textContent = 'Back to tile';
    cancelBtn.addEventListener('click', function () {
      backdrop.hidden = true;
    });
    primaryRow.append(enrollBtn, cancelBtn);
    card.append(primaryRow, statusNote);

    if (isLoopbackHost()) {
      var localSection = document.createElement('div');
      localSection.className = 'fx-divider-note';
      var localLabel = document.createElement('p');
      localLabel.className = 'fx-topbar-sub';
      localLabel.style.margin = '0 0 6px';
      localLabel.textContent = 'Local Trial Fixture (loopback test mode only):';
      var localRow = document.createElement('div');
      localRow.className = 'fx-btn-row';
      var activateBtn = document.createElement('button');
      activateBtn.type = 'button';
      activateBtn.className = 'fx-btn';
      activateBtn.textContent = 'Continue as Local Trial Member';
      activateBtn.addEventListener('click', async function () {
        var status = await applyLocalTrialIdentity('member_a', 'active');
        backdrop.hidden = true;
        if (status === 'active' && runtimeState.returnAfterAuth) {
          var ret = runtimeState.returnAfterAuth;
          runtimeState.returnAfterAuth = null;
          if (runtimeState.currentFrame) {
            runtimeState.currentFrame.view = ret.targetView === 'feedback' || ret.action === 'camera_feedback' ? 'feedback' : 'wave';
            renderCurrentStage();
            if (ret.action === 'camera_feedback') openFeedbackComposerModal(currentFeedbackTarget());
          }
        }
      });
      var freeBtn = document.createElement('button');
      freeBtn.type = 'button';
      freeBtn.className = 'fx-btn';
      freeBtn.textContent = 'Simulate Free Account';
      freeBtn.addEventListener('click', async function () {
        await applyLocalTrialIdentity('free_acct', 'free');
        openMembershipModal(Object.assign({}, detail, { membershipStatus: 'free' }));
      });
      localRow.append(activateBtn, freeBtn);
      localSection.append(localLabel, localRow);
      card.appendChild(localSection);
    }
    backdrop.hidden = false;
  }

  function openFeedbackComposerModal(target) {
    if (!window.mallTileFeedback) return;
    var started = window.mallTileFeedback.startComposer(target);
    if (!started.ok) return;
    var comp = started.composer;
    var backdrop = document.querySelector('.fx-modal-backdrop');
    var card = backdrop?.querySelector('.fx-modal-card');
    if (!backdrop || !card) return;

    card.replaceChildren();
    card.innerHTML = '<h2 style="margin-top:0">Video Feedback (<= 60s Pilot)</h2>' +
      '<p class="fx-topbar-sub">Target: ' + esc(comp.context.foundupId + ' / ' + comp.context.tileId + ' (' + comp.context.targetKind + ')') +
      (comp.context.sourceRevision ? ' · rev ' + esc(comp.context.sourceRevision) : '') +
      (comp.context.passageAnchor ? ' · #' + esc(comp.context.passageAnchor) : '') +
      (comp.context.timestampSec !== null ? ' · @' + comp.context.timestampSec + 's' : '') + '</p>';

    var videoEl = document.createElement('video');
    videoEl.className = 'fx-recorder-video';
    videoEl.playsInline = true;
    videoEl.muted = true;
    videoEl.hidden = true;

    var timerEl = document.createElement('div');
    timerEl.className = 'fx-recorder-timer';
    timerEl.textContent = '0s / 60s · Ready to record with camera';

    var captureRow = document.createElement('div');
    captureRow.className = 'fx-btn-row';
    var startRecBtn = document.createElement('button');
    startRecBtn.type = 'button';
    startRecBtn.className = 'fx-btn fx-btn-primary';
    startRecBtn.textContent = 'Start recording';

    var stopRecBtn = document.createElement('button');
    stopRecBtn.type = 'button';
    stopRecBtn.className = 'fx-btn';
    stopRecBtn.textContent = 'Stop recording';
    stopRecBtn.disabled = true;

    var autoPostUrl = window.mallTileFeedback.buildAutoPostLaunchUrl(target);
    if (autoPostUrl) {
      var apLink = document.createElement('a');
      apLink.href = autoPostUrl;
      apLink.target = '_blank';
      apLink.rel = 'noopener noreferrer';
      apLink.className = 'fx-btn';
      apLink.textContent = 'Open AutoPost Camera';
      captureRow.appendChild(apLink);
    }
    captureRow.prepend(startRecBtn, stopRecBtn);

    var form = document.createElement('div');
    form.style.marginTop = '10px';
    var titleIn = document.createElement('input');
    titleIn.className = 'fx-dock-search';
    titleIn.style.width = '100%';
    titleIn.style.marginBottom = '8px';
    titleIn.placeholder = 'Reply title (optional)';

    var captionIn = document.createElement('textarea');
    captionIn.className = 'fx-dock-search';
    captionIn.style.width = '100%';
    captionIn.style.height = '56px';
    captionIn.style.marginBottom = '8px';
    captionIn.placeholder = 'Summary note (optional)';

    var audSel = document.createElement('select');
    audSel.className = 'fx-dock-search';
    audSel.style.width = '100%';
    audSel.style.marginBottom = '8px';
    [
      { v: 'members', l: 'Audience: Members only (access-controlled)' },
      { v: 'private', l: 'Audience: Private (author only)' },
      { v: 'team', l: 'Audience: Team permission only' }
    ].forEach(function (opt) {
      var o = document.createElement('option');
      o.value = opt.v;
      o.textContent = opt.l;
      audSel.appendChild(o);
    });

    var statusP = document.createElement('p');
    statusP.className = 'fx-topbar-sub';

    var row = document.createElement('div');
    row.className = 'fx-btn-row';
    var saveBtn = document.createElement('button');
    saveBtn.type = 'button';
    saveBtn.className = 'fx-btn fx-btn-primary';
    saveBtn.textContent = 'Save feedback reply';
    saveBtn.disabled = true;

    function finishCaptureUi(res) {
      stopRecBtn.disabled = true;
      startRecBtn.disabled = false;
      startRecBtn.textContent = 'Re-record';
      if (res && res.ok) {
        videoEl.srcObject = null;
        videoEl.src = res.reviewUrl;
        videoEl.muted = false;
        videoEl.controls = true;
        videoEl.hidden = false;
        timerEl.textContent = res.durationSec + 's / 60s · Recorded ' + res.mimeType + ' (' + Math.max(1, Math.round(res.bytes / 1024)) + ' KB) — review clip below';
        saveBtn.disabled = false;
        statusP.textContent = 'Review your clip, then click Save feedback reply.';
      } else {
        saveBtn.disabled = true;
        statusP.textContent = res?.detail || 'Recording stopped without video frames.';
      }
    }

    startRecBtn.addEventListener('click', async function () {
      saveBtn.disabled = true;
      startRecBtn.disabled = true;
      statusP.textContent = 'Starting camera…';
      var res = await window.mallTileFeedback.startRecording({
        onTick: function (sec, maxSec) {
          timerEl.textContent = sec + 's / ' + maxSec + 's · Recording…';
        },
        onStopped: function (summary) {
          finishCaptureUi(summary);
        }
      });
      if (!res.ok) {
        startRecBtn.disabled = false;
        stopRecBtn.disabled = true;
        statusP.textContent = res.detail || 'Camera unavailable.';
        return;
      }
      videoEl.controls = false;
      videoEl.muted = true;
      videoEl.hidden = false;
      videoEl.src = '';
      videoEl.srcObject = res.stream;
      if (typeof videoEl.play === 'function') {
        try { videoEl.play(); } catch (_) { /* ignore */ }
      }
      stopRecBtn.disabled = false;
      timerEl.textContent = '0s / 60s · Recording (' + res.mimeType + ')…';
      statusP.textContent = 'Recording live camera video (max 60s).';
    });

    stopRecBtn.addEventListener('click', async function () {
      stopRecBtn.disabled = true;
      statusP.textContent = 'Finalizing recorded clip…';
      await window.mallTileFeedback.stopRecording();
    });

    saveBtn.addEventListener('click', async function () {
      window.mallTileFeedback.updateComposer({
        title: titleIn.value,
        caption: captionIn.value,
        audience: audSel.value,
        state: 'reviewing'
      });
      saveBtn.disabled = true;
      statusP.textContent = 'Uploading recorded video and saving reply…';
      var out = await window.mallTileFeedback.savePendingFeedback();
      if (out.ok) {
        backdrop.hidden = true;
        if (runtimeState.currentFrame) {
          runtimeState.currentFrame.view = 'feedback';
          renderCurrentStage();
        }
      } else {
        saveBtn.disabled = false;
        statusP.textContent = out.detail || 'Could not save feedback.';
      }
    });

    var discardBtn = document.createElement('button');
    discardBtn.type = 'button';
    discardBtn.className = 'fx-btn';
    discardBtn.textContent = 'Discard';
    discardBtn.addEventListener('click', function () {
      window.mallTileFeedback.discardComposer();
      backdrop.hidden = true;
    });

    row.append(saveBtn, discardBtn);
    form.append(titleIn, captionIn, audSel, statusP, row);
    card.append(videoEl, timerEl, captureRow, form);
    backdrop.hidden = false;
  }

  function mountShowcase(opts) {
    if (!opts || !opts.container) return;
    runtimeState.container = opts.container;
    runtimeState.entities = Array.isArray(opts.entities) ? opts.entities : [];
    runtimeState.filter = opts.filter || null;
    runtimeState.getReadinessOptions = opts.getReadinessOptions || null;
    runtimeState.rerenderGrid = opts.rerenderGrid || null;

    var containerEl = opts.container.querySelector('.portfolio-container') || opts.container;
    injectTopBar(containerEl);
    ensureChrome(opts.container);
    configureIntegrations();
    var hadInboundIntent = Boolean(window.mallStateRestore?.peekAdmissionIntent?.());
    refreshEntitlementFromServer().then(async function () {
      updateTopBarPill();
      if (hadInboundIntent && !runtimeState.outboundAuthIntentPending) {
        await restoreAdmissionReturnIfMatching();
      }
    });
    applyShowcaseSortAndDecorate();
    syncDockDepthButtons();
  }

  function mountEntry(opts) {
    if (!opts || !opts.container || !opts.item) return;
    runtimeState.container = opts.container;
    runtimeState.entities = Array.isArray(opts.allItems) ? opts.allItems : [opts.item];
    injectTopBar(opts.container);
    ensureChrome(opts.container);
    configureIntegrations();
    var hadInboundIntent = Boolean(window.mallStateRestore?.peekAdmissionIntent?.());
    runtimeState.depthStack = [{ isRoot: true, pageScrollY: 0, searchQuery: '', readiness: '' }];
    runtimeState.currentFrame = {
      foundupId: opts.item.foundup_id,
      tileId: opts.item.foundup_id,
      level: 1,
      title: opts.item.display_name || opts.item.foundup_id,
      item: opts.item,
      view: 'all',
      selectedDoc: null,
      docTileId: null,
      passageAnchor: 'sec-overview',
      docScrollTop: 0,
      selectedVideo: null,
      timestampSec: 0,
      videoPaused: true,
      sourceRevision: 'public_v1'
    };
    renderCurrentStage();
    refreshEntitlementFromServer().then(async function () {
      updateTopBarPill();
      var restored = (hadInboundIntent && !runtimeState.outboundAuthIntentPending)
        ? await restoreAdmissionReturnIfMatching()
        : false;
      if (!restored) renderActiveStageSurface();
    });
  }

  window.mallFxStage = Object.freeze({
    mountShowcase: mountShowcase,
    mountEntry: mountEntry,
    applyShowcaseSortAndDecorate: applyShowcaseSortAndDecorate,
    enterFoundUpTile: enterFoundUpTile,
    stepBack: stepBack,
    goHome: goHome,
    applyLocalTrialIdentity: applyLocalTrialIdentity,
    purgeOnSignOutOrRevocation: purgeOnSignOutOrRevocation,
    currentFeedbackTarget: currentFeedbackTarget,
    setNavigateHandlerForTests: function (fn) {
      if (isLoopbackHost() && typeof fn === 'function') runtimeState.navigateTo = fn;
    },
    getSessionState: function () { return Object.assign({}, sessionState); },
    getCurrentFrame: function () { return runtimeState.currentFrame ? Object.assign({}, runtimeState.currentFrame) : null; }
  });
})();
