(function () {
  'use strict';

  // Dedicated public hosts start guest discovery without member account reads.
  // Scopes register declaratively in FOUNDUP_SCOPE_REGISTRY (hosts, preview patterns,
  // public projection flags, and optional workspace paths) rather than switch branches.
  const OPEN_MALL_ORIGIN = 'https://play.foundups.com';
  const FOUNDUP_SCOPE_REGISTRY = new Map();
  const dedicatedHosts = new Map();
  const previewHostMatchers = [];
  const publicScopes = new Set();

  function registerFoundUpScope(config) {
    if (!config || typeof config !== 'object') return false;
    const id = validFoundUpId(config.id);
    if (!id) return false;
    const hosts = Array.isArray(config.hosts)
      ? config.hosts.filter(h => typeof h === 'string' && h.trim()).map(h => h.trim().toLowerCase())
      : [];
    const entry = {
      id,
      canonicalDestination: config.canonicalDestination === true,
      publicVideoScope: config.publicVideoScope === true,
      workspacePath: typeof config.workspacePath === 'string' && config.workspacePath.startsWith('/')
        ? config.workspacePath : null,
      hosts,
      previewPattern: typeof config.previewPattern?.test === 'function' ? config.previewPattern : null
    };
    FOUNDUP_SCOPE_REGISTRY.set(id, entry);
    if (entry.publicVideoScope) publicScopes.add(id);
    for (const host of hosts) dedicatedHosts.set(host, id);
    if (entry.previewPattern) {
      const existing = previewHostMatchers.findIndex(item => item.id === id);
      const matcher = { id, pattern: entry.previewPattern };
      if (existing >= 0) previewHostMatchers[existing] = matcher;
      else previewHostMatchers.push(matcher);
    }
    return true;
  }

  function getRegisteredScope(scopeId) {
    const clean = validFoundUpId(scopeId);
    return clean ? (FOUNDUP_SCOPE_REGISTRY.get(clean) || null) : null;
  }

  registerFoundUpScope({
    id: 'mall',
    publicVideoScope: false,
    hosts: ['play.foundups.com'],
    previewPattern: /^foundupscom--(?:classaction-fractal-preview|play-fractal-directory|play-open-v2[34]|play-v24-(?:iphone|phone|mobile)|play-v2[56]-iphone|play-v26-(?:controls|gestures|home|home2)|play-wave5-20261127|play-wave5-phone-20261127|play-wave5-pc-20261128|play-wave5-entry-20261203|play-wave5-release-20261205|play-wave5-v29-20261205|play-wave5-canvas-20261205)-[a-z0-9]+\.(?:web\.app|firebaseapp\.com)$/
  });
  registerFoundUpScope({
    id: 'hpc',
    canonicalDestination: true,
    publicVideoScope: true,
    hosts: ['hpc.foundups.com', 'hpc.foundups.org']
  });
  registerFoundUpScope({
    id: 'voteballots',
    publicVideoScope: true,
    hosts: ['vote.foundups.com']
  });
  registerFoundUpScope({
    id: 'classaction',
    publicVideoScope: false,
    workspacePath: '/f/classaction',
    hosts: ['classaction.foundups.com'],
    previewPattern: /^foundupscom--classaction-(?!fractal-preview-)[a-z0-9-]+\.(?:web\.app|firebaseapp\.com)$/
  });

  let scopedPhoneDock = null;
  const memberPaths = new Set(['/member', '/member/', '/member/index.html']);
  // Keep this display label aligned with the shell cache generation.
  const mallBuild = 'v30';
  const buildLabel = `<small class="mall-build-label">Build ${mallBuild} · Home &amp; Dock</small>`;

  // Explicit, HPC-phone-only preview trial. No persisted/global access rule.
  function isHpcHudTrial() {
    return document.documentElement.dataset.mallVideoScope === 'hpc' &&
      document.documentElement.dataset.mallVideoLayout === 'phone' &&
      document.documentElement.dataset.hpcHudTrial === 'six';
  }

  function hostScope(location) {
    const hostname = typeof location?.hostname === 'string' ? location.hostname.toLowerCase() : '';
    if (!hostname) return null;
    if (dedicatedHosts.has(hostname)) return dedicatedHosts.get(hostname);
    for (const matcher of previewHostMatchers) {
      if (matcher.pattern.test(hostname)) return matcher.id;
    }
    return null;
  }

  function isOpenMallHost(location) {
    return hostScope(location) === 'mall';
  }

  function isAdmissionRequest(location) {
    if (!location) return false;
    if (/^\/sso-callback\/?$/.test(location.pathname || '')) return true;
    const query = new URLSearchParams(location.search || '');
    return [...query.keys()].some(key =>
      ['signin', 'auth', 'admission', 'invite', 'invitation', 'code', 'state', 'error'].includes(key) ||
      key.startsWith('__clerk'));
  }

  function publicEntryPath(location) {
    if (!isOpenMallHost(location) || !memberPaths.has(location?.pathname) || isAdmissionRequest(location)) return null;
    const entries = new URLSearchParams(location.search || '').getAll('enter');
    return entries.length === 1 ? memberEntryPath(entries[0]) : null;
  }

  function shouldLoadMemberAuth(location) {
    if (['classaction', 'mall', 'hpc', 'voteballots'].includes(resolve(location))) return false;
    return !hostScope(location) || isAdmissionRequest(location) ||
      (new URLSearchParams(location?.search || '').has('enter') && !publicEntryPath(location));
  }

  function dedicatedLandingPath(location) {
    const scope = hostScope(location);
    if (!scope || !['/', '/index.html'].includes(location?.pathname) || isAdmissionRequest(location)) return null;
    const query = new URLSearchParams(location.search || '');
    // An old entry link must resolve its intended read-only card, not disappear.
    if (query.has('enter')) {
      const entries = query.getAll('enter');
      return entries.length === 1 ? memberEntryPath(entries[0]) : null;
    }
    if (scope === 'classaction') return classActionReaderPath(location);
    const registered = getRegisteredScope(scope);
    if (registered?.workspacePath) {
      return registered.workspacePath + (location.search || '') + (location.hash || '');
    }
    return '/member/' + (location.search || '') + (location.hash || '');
  }

  // Planning/test seam only. The apex does not invoke this redirect in v26.
  function plannedApexLandingUrl(location) {
    if (location?.hostname !== 'foundups.com' || !['/', '/index.html'].includes(location.pathname) ||
        isAdmissionRequest(location)) return null;
    const query = new URLSearchParams(location.search || '');
    if (['enter', 'foundup', 'return_to', 'next'].some(key => query.has(key))) return null;
    return OPEN_MALL_ORIGIN + '/' + (location.search || '') + (location.hash || '');
  }

  function portalOrigin(location = window.location) {
    // A preview remains isolated, including its auth callback. The production
    // HPC site uses Play's existing gate; no provider configuration is changed.
    if (hostScope(location) === 'classaction' && location.origin) return location.origin;
    return isOpenMallHost(location) && location.origin ? location.origin : OPEN_MALL_ORIGIN;
  }

  function signInUrl(location = window.location) {
    return portalOrigin(location) + '/?signin=required';
  }

  function authCompletionPath(location = window.location) {
    return hostScope(location) ? '/member/?admission=resume' : '/member/';
  }

  function validFoundUpId(value) {
    return typeof value === 'string' &&
      /^[a-z0-9][a-z0-9_-]{0,63}$/i.test(value) &&
      value !== '__proto__' &&
      value !== 'constructor' &&
      value !== 'prototype'
      ? value
      : null;
  }

  function resolve(location) {
    if (!location || !memberPaths.has(location.pathname)) return null;
    if (isAdmissionRequest(location) || new URLSearchParams(location.search || '').has('enter')) return null;
    const scope = hostScope(location);
    const requested = new URLSearchParams(location.search).getAll('foundup');
    if (scope === 'classaction' && requested.length === 1 && requested[0] === 'mall') return 'mall';
    if (requested.length === 1 && requested[0] === 'classaction' &&
        (scope === 'mall' || location.hostname === 'foundups.com')) return 'classaction';
    if (scope === 'mall') {
      if (requested.length === 1 && requested[0] === 'move2japan') return null;
      if (requested.length === 1 && publicScopes.has(requested[0])) return requested[0];
      return 'mall';
    }
    return scope;
  }

  // Member boot uses this presentation selection after checking admission.
  function resolveMember(location) {
    if (!location || !memberPaths.has(location.pathname) || (hostScope(location) && !isAdmissionRequest(location))) return null;
    const requested = new URLSearchParams(location.search).getAll('foundup');
    return requested.length === 1 && publicScopes.has(requested[0]) ? requested[0] : null;
  }

  function resolveMemberEntry(location) {
    if (!location || !memberPaths.has(location.pathname) || (hostScope(location) && !isAdmissionRequest(location))) return null;
    const requested = new URLSearchParams(location.search).getAll('enter');
    return requested.length === 1 ? validFoundUpId(requested[0]) : null;
  }

  function memberPath(foundupId) {
    return publicScopes.has(foundupId) ? '/member/?foundup=' + foundupId : null;
  }

  const CLASSACTION_ACTION_ROUTE_MAP = {
    '/classaction/attorney-gate': 'action.attorney_portal',
    '/classaction/attorney-portal': 'action.attorney_portal',
    '/classaction/propose': 'TILE-PLUS-PROPOSE',
    '/classaction/add-documentation': 'action.add_documentation',
    '/classaction/assign-compute': 'action.assign_compute',
    '/classaction/claimant': 'action.harmed',
    '/classaction/skills': 'action.skills_feedback',
    '/classaction/feedback': 'action.skills_feedback'
  };

  function classActionReaderPath(location) {
    const params = new URLSearchParams(location.search || '');
    const target = new URLSearchParams({ foundup: 'classaction' });
    const path = (location.pathname || '').replace(/\/+$/, '');
    const bookmark = /^\/classaction\/(?:case\/(CUBE-CA-\d+)|doc\/(TILE-DOC-\d+))$/.exec(path);
    const actionTile = CLASSACTION_ACTION_ROUTE_MAP[path] || null;
    const hashTile = /^#tile:(?:tile:)?classaction:(TILE-DOC-\d+|CUBE-CA-\d+|TILE-PLUS-PROPOSE|action\.[a-z_]+)$/.exec(location.hash || '')?.[1];
    const caseId = bookmark?.[1] || params.get('ca_case') || params.get('case') || (hashTile && /^CUBE-CA-\d+$/.test(hashTile) ? hashTile : null);
    const docId = bookmark?.[2] || params.get('ca_doc') || params.get('doc') || (hashTile && /^TILE-DOC-\d+$/.test(hashTile) ? hashTile : null);
    if (caseId && /^CUBE-CA-\d+$/.test(caseId)) target.set('ca_case', caseId);
    if (docId && /^TILE-DOC-\d+$/.test(docId)) target.set('ca_doc', docId);
    const tile = target.get('ca_doc') || target.get('ca_case') || actionTile || hashTile;
    for (const [key, short, alias, pattern] of [
      ['ca_sec', 'sec', 'section', /^[\w:-]{1,96}$/],
      ['ca_rev', 'rev', 'revision', /^[\w:-]{1,96}$/],
      ['ca_scroll', 'scroll', 'scroll', /^\d{1,8}$/]
    ]) {
      const value = params.get(key) || params.get(short) || params.get(alias);
      if (tile && value && pattern.test(value)) target.set(key, value);
    }
    if ([params.get('ca_view'), params.get('mode')].includes('videos')) target.set('ca_view', 'videos');
    return '/member/?' + target + (tile ? '#tile:tile:classaction:' + tile : '');
  }

  function openResearchApp(location) {
    if (!/^\/(?:f\/classaction(?:\/app)?|classaction(?:\/(?:index\.html|case\/CUBE-CA-\d+|doc\/TILE-DOC-\d+|attorney-gate|attorney-portal|propose|add-documentation|assign-compute|claimant|skills|feedback))?)\/?$/.test(location.pathname || '')) return false;
    location.replace(classActionReaderPath(location));
    return true;
  }

  function memberEntryPath(foundupId) {
    const clean = validFoundUpId(foundupId);
    return clean ? '/member/foundup.html?id=' + encodeURIComponent(clean) : null;
  }

  function memberPortalUrl(foundupId) {
    const clean = validFoundUpId(foundupId);
    return clean
      ? portalOrigin() + memberEntryPath(clean)
      : signInUrl();
  }

  function isPhoneDockLayout() {
    return ['phone', 'grid'].includes(document.documentElement.dataset.mallVideoLayout) ||
      !window.matchMedia?.('(min-width: 900px) and (hover: hover) and (pointer: fine)').matches;
  }

  function showContributionReview(intent, admitted = false, returnFocusTo = document.activeElement) {
    if (!intent || !['add-foundup', 'add-video'].includes(intent.action)) return false;
    const old = document.getElementById('mallContributionReview');
    if (old?.open) return false;
    old?.remove();
    const dialog = document.createElement('dialog');
    dialog.id = 'mallContributionReview';
    dialog.className = 'mall-member-search-options mall-contribution-review';
    // Reviews have no Dock anchor; explicit viewport coordinates also keep
    // WebKit's native dialog within reach after scrolling the catalog.
    dialog.setAttribute('style', 'inset: 50% auto auto 50%; transform: translate(-50%, -50%);');
    dialog.setAttribute('aria-labelledby', 'mallContributionTitle');
    const title = document.createElement('h2');
    title.id = 'mallContributionTitle';
    title.textContent = intent.action === 'add-video' ? 'Add Video' : 'Add FoundUp';
    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = admitted
      ? 'Sign-in and the existing invite check completed. Submission is unavailable until the owning service verifies current membership and editor permission. No contribution has been submitted.'
      : 'Sign-in and membership are required for contributions at every level. Video curation starts with 012 as the HPC editor. The browser cannot grant editor permission.';
    const detail = document.createElement('p');
    detail.textContent = intent.action === 'add-video'
      ? 'Video is the current HPC type. This pilot restores a review step; it does not publish to the curated catalog.'
      : 'The trailing + adds a FoundUp. Registration/publication requires the existing owning service; this pilot does not create a parallel registry.';
    const signIn = document.createElement('button');
    signIn.type = 'button';
    signIn.className = 'mall-search-option';
    signIn.textContent = admitted ? 'Contribution service not enabled' : 'Sign in and check membership';
    const sameHostReturn = new URL(signInUrl(), window.location.href).origin === window.location.origin;
    signIn.disabled = admitted || !sameHostReturn;
    if (!admitted && !sameHostReturn) {
      signIn.textContent = 'Contribution return not connected';
      status.textContent = 'HPC contribution sign-in return is not connected. Keep browsing; no contribution has been submitted.';
    }
    signIn.addEventListener('click', () => {
      if (admitted || !sameHostReturn) return;
      if (!window.mallStateRestore?.rememberAdmissionIntent?.(intent)) {
        status.textContent = 'The safe return could not be saved. No sign-in or submission was started.';
        return;
      }
      window.mallStateRestore.save();
      window.location.assign(signInUrl());
    });
    const close = document.createElement('button');
    close.type = 'button'; close.textContent = 'Back to browsing';
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('keydown', event => { if (event.key === 'Escape') event.stopPropagation(); });
    dialog.addEventListener('close', () => {
      window.mallVideoPlayer?.setHudOpen?.(false);
      if (returnFocusTo?.isConnected && !returnFocusTo.closest('[inert]')) returnFocusTo.focus({ preventScroll: true });
      dialog.remove();
    }, { once: true });
    dialog.append(title, status, detail, signIn, close);
    document.body.append(dialog);
    window.mallVideoPlayer?.setHudOpen?.(true);
    dialog.showModal();
    (signIn.disabled ? close : signIn).focus({ preventScroll: true });
    return true;
  }

  function showContextualGate(intent, admitted = false, returnFocusTo = document.activeElement) {
    const allowedActions = {
      participate: 'Participate',
      add_document: 'Add Document',
      edit: 'Edit Document',
      open_team_surface: 'Team Workspace'
    };
    if (!intent || !Object.prototype.hasOwnProperty.call(allowedActions, intent.action)) return false;
    const foundupId = validFoundUpId(intent.foundupId) || 'classaction';
    const itemId = typeof intent.itemId === 'string' && intent.itemId.trim() ? intent.itemId.trim().slice(0, 80) : foundupId;
    const itemTitle = typeof intent.itemTitle === 'string' && intent.itemTitle.trim() ? intent.itemTitle.trim().slice(0, 120) : itemId;
    const isTeamSurface = intent.action === 'open_team_surface';

    const old = document.getElementById('mallContributionReview');
    if (old?.open) return false;
    old?.remove();

    const dialog = document.createElement('dialog');
    dialog.id = 'mallContributionReview';
    dialog.className = 'mall-member-search-options mall-contribution-review mall-contextual-gate';
    dialog.setAttribute('style', 'inset: 50% auto auto 50%; transform: translate(-50%, -50%);');
    dialog.setAttribute('aria-labelledby', 'mallContributionTitle');
    dialog.dataset.gateFoundupId = foundupId;
    dialog.dataset.gateItemId = itemId;
    dialog.dataset.gateAction = intent.action;
    dialog.dataset.autoSubmit = 'false';

    const title = document.createElement('h2');
    title.id = 'mallContributionTitle';
    title.textContent = isTeamSurface ? 'Team Workspace — Team Role Required' : allowedActions[intent.action];

    const contextLine = document.createElement('p');
    contextLine.className = 'mall-contextual-gate-context';
    contextLine.textContent = 'Preserved context: ' + itemTitle + ' · Action: ' + allowedActions[intent.action] + ' (no auto-submit)';

    const status = document.createElement('p');
    status.setAttribute('role', 'status');
    status.textContent = isTeamSurface
      ? 'Private team reading requires a separately granted FoundUp or site team role verified server-side. Guests and ordinary members receive no private titles, snippets, URLs, attachments, or indexed content.'
      : (admitted
          ? 'Sign-in is present, but action-specific permission must be verified server-side before ' + allowedActions[intent.action].toLowerCase() + ' is unlocked. Nothing has been submitted.'
          : 'Signed-in members need action-specific permission verified server-side to ' + allowedActions[intent.action].toLowerCase() + '. Returning from sign-in restores this exact item without auto-submitting.');

    const detail = document.createElement('p');
    detail.textContent = 'A tile, ordinary membership, payment, or BYO compute grants no team or editor access. Drive and GitHub permissions stay at origin.';

    const signIn = document.createElement('button');
    signIn.type = 'button';
    signIn.className = 'mall-search-option';
    const sameHostReturn = new URL(signInUrl(), window.location.href).origin === window.location.origin;
    signIn.textContent = admitted
      ? 'Server authority check required'
      : (sameHostReturn ? 'Sign in and return to this item' : 'Sign-in gate not connected on this host');
    signIn.disabled = admitted || !sameHostReturn;

    const preservedIntent = {
      action: intent.action,
      foundupId: foundupId,
      itemId: itemId,
      sectionId: typeof intent.sectionId === 'string' ? intent.sectionId.slice(0, 80) : null,
      autoSubmit: false
    };

    signIn.addEventListener('click', () => {
      if (admitted || !sameHostReturn) return;
      if (!window.mallStateRestore?.rememberAdmissionIntent?.(preservedIntent)) {
        status.textContent = 'The safe return context could not be saved. No sign-in or submission was started.';
        return;
      }
      window.mallStateRestore.save();
      window.location.assign(signInUrl());
    });

    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = 'Back to browsing';
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('keydown', event => { if (event.key === 'Escape') event.stopPropagation(); });
    dialog.addEventListener('close', () => {
      window.mallVideoPlayer?.setHudOpen?.(false);
      if (returnFocusTo?.isConnected && !returnFocusTo.closest('[inert]')) returnFocusTo.focus({ preventScroll: true });
      dialog.remove();
    }, { once: true });

    dialog.append(title, contextLine, status, detail, signIn, close);
    document.body.append(dialog);
    window.mallVideoPlayer?.setHudOpen?.(true);
    dialog.showModal();
    (signIn.disabled ? close : signIn).focus({ preventScroll: true });
    return true;
  }

  function canonicalEntryId(item) {
    if (!item || typeof item !== 'object') return null;
    // Explicit null marks a source/project card without a FoundUp doorway.
    // Older projections retain their existing identity; format is not admission.
    const id = Object.prototype.hasOwnProperty.call(item, 'canonical_foundup_id')
      ? item.canonical_foundup_id : item.foundup_id || item.id;
    return validFoundUpId(id);
  }

  function scopedRedDogPath(scope) {
    return publicScopes.has(scope) ? '/f/' + encodeURIComponent(scope) + '#red-dog' : null;
  }

  function openScopedRedDog(scope) {
    if (!publicScopes.has(scope)) return;
    window.mallStateRestore?.save();
    return window.redDog?.openConversation?.();
  }

  function cameraDestination() {
    const target = new URL('https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/');
    const caller = new URL(window.location.href);
    const hosts = new Set(['hpc.foundups.com', 'play.foundups.com', 'foundups.com', 'classaction.foundups.com']);
    const paths = new Set(['/', '/member', '/member/', '/member/index.html']);
    const snapshot = caller.hostname === 'hpc.foundups.com' && /^\/member\/hpc-v(?:25|26)\/$/.test(caller.pathname);
    const classActionPath = caller.hostname !== 'hpc.foundups.com' && (
      /^\/f\/classaction(?:\/app)?\/?$/.test(caller.pathname) ||
      /^\/classaction(?:\/(?:[A-Za-z0-9_-]+|index\.html))*\/?$/.test(caller.pathname)
    );
    const queries = [...caller.searchParams];
    const validSimpleQuery = queries.length === 0 || (
      queries.length === 1 && queries[0][0] === 'foundup' &&
      (queries[0][1] === 'hpc' || (caller.hostname !== 'hpc.foundups.com' && queries[0][1] === 'classaction'))
    );
    const caRules = {
      foundup: /^classaction$/,
      fractal: /^1$/,
      ca_case: /^CUBE-CA-\d+$/,
      ca_doc: /^TILE-DOC-\d+$/,
      ca_rev: /^(?:sha256:[a-f0-9]{64}|[\w:-]{1,96})$/,
      ca_sec: /^[\w:-]{1,96}$/,
      ca_scroll: /^\d{1,8}$/,
      ca_view: /^videos$/
    };
    const seenKeys = new Set();
    const validClassActionQuery = caller.hostname !== 'hpc.foundups.com' && queries.length > 0 &&
      caller.searchParams.get('foundup') === 'classaction' &&
      queries.every(([key, value]) => {
        if (!Object.prototype.hasOwnProperty.call(caRules, key) || seenKeys.has(key) || !caRules[key].test(value)) return false;
        seenKeys.add(key);
        return true;
      });
    if (caller.protocol === 'https:' && !caller.port && !caller.username && !caller.password &&
        hosts.has(caller.hostname) && (paths.has(caller.pathname) || snapshot || classActionPath) && !caller.hash &&
        (validSimpleQuery || validClassActionQuery) &&
        caller.href.length <= 1024) target.searchParams.set('return_to', caller.href);
    return target.href;
  }

  // Optional UI continuity only. This tab-local hint contains no member,
  // media or caller-supplied state and never establishes admission authority.
  const cameraFocusKey = 'pfmall_camera_focus_return_v1';
  function discardCameraFocus() {
    try {
      window.sessionStorage.removeItem(cameraFocusKey);
      return window.sessionStorage.getItem(cameraFocusKey) === null;
    } catch (error) { return false; }
  }

  function rememberCameraFocus() {
    if (!discardCameraFocus()) return;
    const returnTo = new URL(cameraDestination()).searchParams.get('return_to');
    if (!returnTo || returnTo !== window.location.href) return;
    try {
      window.sessionStorage.setItem(cameraFocusKey, JSON.stringify({
        version: 1, createdAt: Date.now(), returnTo
      }));
    } catch (error) { /* Optional storage never blocks capture navigation. */ }
  }

  function restoreCameraFocus(element, scheduledRaw) {
    try {
      const raw = window.sessionStorage.getItem(cameraFocusKey);
      // Old mount frames must never consume a newer Camera departure's hint.
      if (raw === null || raw !== scheduledRaw) return;
      if (raw.length > 2048 || new TextEncoder().encode(raw).length > 2048) { discardCameraFocus(); return; }
      const hint = JSON.parse(raw);
      const returnTo = new URL(cameraDestination()).searchParams.get('return_to');
      const now = Date.now();
      const valid = hint && !Array.isArray(hint) && Object.keys(hint).length === 3 &&
        Object.keys(hint).every(key => ['version', 'createdAt', 'returnTo'].includes(key)) &&
        hint.version === 1 && Number.isSafeInteger(hint.createdAt) && hint.createdAt >= 0 &&
        now >= hint.createdAt && now - hint.createdAt < 15 * 60 * 1000 &&
        returnTo && hint.returnTo === returnTo && returnTo === window.location.href;
      // Consume even a declined focus hint. Failed removal must not permit replay.
      if (!discardCameraFocus() || !valid || document.visibilityState === 'hidden') return;
      const active = document.activeElement;
      if (active && active !== document.body && active !== document.documentElement) return;
      const camera = element?.querySelector('.mall-search-camera');
      if (!element?.isConnected || !camera || camera.disabled || camera.closest('[inert],[hidden]')) return;
      const rect = camera.getBoundingClientRect();
      if (rect.width < 1 || rect.height < 1 || rect.bottom <= 0 || rect.top >= window.innerHeight ||
          rect.right <= 0 || rect.left >= window.innerWidth || getComputedStyle(camera).visibility === 'hidden') return;
      const overlay = [...document.querySelectorAll('dialog[open], [aria-modal="true"]')]
        .some(node => !node.contains(camera) && node.getClientRects().length > 0 &&
          getComputedStyle(node).visibility !== 'hidden');
      if (overlay) return;
      camera.focus({ preventScroll: true });
    } catch (error) { discardCameraFocus(); }
  }

  function scheduleCameraFocus(element) {
    // Call only after attachment and the existing state/presentation scheduling.
    let scheduledRaw;
    try { scheduledRaw = window.sessionStorage.getItem(cameraFocusKey); }
    catch (error) { return; }
    if (scheduledRaw === null) return;
    window.requestAnimationFrame?.(() => window.requestAnimationFrame?.(() => restoreCameraFocus(element, scheduledRaw)));
  }
  window.addEventListener?.('pageshow', event => {
    // Native BFCache focus is browser-owned. Clear the optional hint so a later
    // reload cannot replay it; this does not claim BFCache restoration support.
    if (event.persisted) discardCameraFocus();
  });

  function dedicatedBrowseUrl(foundupId) {
    if (!publicScopes.has(foundupId) || !getRegisteredScope(foundupId)?.canonicalDestination) return null;
    for (const [host, scope] of dedicatedHosts) {
      if (foundupId === scope) return 'https://' + host + '/';
    }
    return null;
  }

  function discoveryPath(foundupId, pocUrl) {
    const entry = getRegisteredScope(foundupId);
    if (!entry) return null;
    if (foundupId === 'classaction' && ['https://classaction.foundups.com/',
        'https://foundups.com/f/classaction', 'https://foundups.com/classaction/'].includes(pocUrl)) {
      return '/member/?foundup=classaction';
    }
    for (const host of entry.hosts) {
      const url = 'https://' + host + '/';
      // Recognize a cached discovery card from before the host split.
      if (pocUrl === url || (entry.publicVideoScope && pocUrl === 'https://foundups.com' + memberPath(foundupId)) ||
          (entry.workspacePath && pocUrl === 'https://foundups.com' + entry.workspacePath)) {
        return url;
      }
    }
    return null;
  }

  function publicBrowsePath(foundupId, location = window.location) {
    if (!isOpenMallHost(location) || resolve(location) !== 'mall') return null;
    return dedicatedBrowseUrl(foundupId) || memberPath(foundupId);
  }

  // Select install metadata in the head, before the public catalog loads.
  const hpcTitle = 'HPC';
  const hpcPortrait = '/member/hpc-icon-192.png';
  // Root navigation is owned by the gateway's dedicatedLandingPath guard.
  if (typeof document !== 'undefined' && window.location && resolve(window.location) === 'hpc') {
    document.title = hpcTitle;
    document.querySelector('link[rel="manifest"]').href = '/member/hpc.webmanifest';
    document.querySelector('link[rel="apple-touch-icon"]').href = '/member/hpc-icon-180.png';
    const icon = document.querySelector('link[rel="icon"]');
    icon.href = hpcPortrait;
    icon.setAttribute('sizes', '192x192');
    const appleTitle = document.createElement('meta');
    appleTitle.name = 'apple-mobile-web-app-title';
    appleTitle.content = hpcTitle;
    document.head.append(appleTitle);
  }

  function bindDictation(form, input, mic, stopButton, status) {
    const hint = 'Use the microphone on your keyboard to dictate.';
    let attempt = 0;
    let active = null;
    let starting = false;
    let finishing = false;
    let timer;
    function idle() {
      clearTimeout(timer);
      active = null;
      starting = false;
      finishing = false;
      form.removeAttribute('data-dictating');
      form.removeAttribute('data-dictation-hold');
      mic.setAttribute('aria-pressed', 'false');
      stopButton.hidden = true;
    }
    function cancel() {
      attempt += 1;
      const recognition = active;
      idle();
      recognition?.abort();
      status.textContent = '';
    }
    function stop() {
      if (finishing) return;
      if (!active) {
        if (starting) cancel();
        return;
      }
      finishing = true;
      status.textContent = 'Finishing dictation…';
      try { active.stop(); } catch { cancel(); }
    }
    window.addEventListener('pagehide', cancel);
    document.addEventListener('visibilitychange', () => { if (document.hidden) cancel(); });
    input.addEventListener('input', cancel);
    form.addEventListener('focusout', (event) => {
      if (!form.contains(event.relatedTarget)) cancel();
    });
    for (const button of [mic, stopButton]) {
      for (const eventType of ['pointerdown', 'mousedown']) {
        button.addEventListener(eventType, (event) => {
          if (active || starting) event.preventDefault();
        });
      }
    }
    async function start(fromHold = false) {
      cancel();
      if (document.hidden || !input.getClientRects().length) return;
      input.focus(); // Keep iOS keyboard dictation reachable on the original tap.
      const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
      if (!Recognition?.available || !('processLocally' in Recognition.prototype)) {
        status.textContent = hint;
        return;
      }
      const request = attempt;
      const lang = navigator.language || 'en-US';
      starting = true;
      form.setAttribute('data-dictating', '');
      form.toggleAttribute('data-dictation-hold', fromHold);
      mic.setAttribute('aria-pressed', 'true');
      stopButton.hidden = false;
      status.textContent = 'Starting dictation…';
      timer = setTimeout(cancel, 15000);
      try {
        const availability = await Recognition.available({ langs: [lang], processLocally: true });
        if (request !== attempt || document.hidden) return;
        if (availability !== 'available') {
          idle();
          status.textContent = hint;
          return;
        }
        const recognition = new Recognition();
        let receivedTranscript = false;
        recognition.lang = lang;
        recognition.processLocally = true;
        recognition.onstart = () => {
          if (request === attempt && !finishing) status.textContent = 'Listening for search…';
        };
        recognition.onresult = (event) => {
          if (request !== attempt) return;
          const transcript = event.results[0]?.[0]?.transcript?.trim();
          if (!transcript) return;
          receivedTranscript = true;
          input.value = transcript.slice(0, input.maxLength);
          status.textContent = 'Dictation added. Press Search.';
          input.dispatchEvent(new Event('change', { bubbles: true }));
        };
        recognition.onerror = () => { if (request === attempt) status.textContent = hint; };
        recognition.onend = () => {
          if (request !== attempt) return;
          idle();
          if (!receivedTranscript) status.textContent = hint;
        };
        active = recognition;
        recognition.start();
      } catch {
        if (request === attempt) {
          idle();
          status.textContent = hint;
        }
      }
    }
    mic.addEventListener('click', () => { if (active || starting) stop(); else start(); });
    stopButton.addEventListener('click', () => {
      if (document.activeElement === stopButton) input.focus({ preventScroll: true });
      stop();
    });
    return { start, stop, cancel };
  }

  function bindOptions(trigger, open) {
    trigger.addEventListener('click', open);
    if (!window.gestureZone) return;
    window.gestureZone(trigger, {
      onSwipe(direction) {
        if (direction !== 'up') return;
        open();
      }
    });
    // Keep the parent Red Dog mode sheet out of the same swipe.
    trigger.addEventListener('touchstart', (event) => event.stopPropagation(), { passive: true });
    trigger.addEventListener('touchend', (event) => event.stopPropagation(), { passive: true });
  }

  function bindDictationHold(trigger, dictation) {
    let timer;
    let held = false;
    let pressed = false;
    function cancel() {
      clearTimeout(timer);
      if (pressed && held) dictation.cancel();
      pressed = false;
      held = false;
    }
    trigger.title = 'Open Red Dog conversation';
    trigger.addEventListener('pointerdown', (event) => {
      if (!event.isPrimary || event.button !== 0) return;
      held = false;
      pressed = true;
      timer = setTimeout(() => {
        held = true;
        window.redDog?.openConversation?.();
      }, 500);
    });
    trigger.addEventListener('pointerup', () => {
      if (!pressed) return;
      pressed = false;
      clearTimeout(timer);
      // Speech transport is independently admitted by the conversation owner.
    });
    trigger.addEventListener('pointerleave', cancel);
    trigger.addEventListener('pointercancel', cancel);
    window.addEventListener('pagehide', cancel);
    trigger.addEventListener('contextmenu', (event) => event.preventDefault());
    trigger.addEventListener('click', (event) => {
      if (event.detail && held) {
        event.preventDefault();
        event.stopImmediatePropagation();
      }
      held = false;
    });
    return cancel;
  }

  // One touch owner on existing Dock background. Editing and existing vertical
  // gestures retain their owners; provider input is never intercepted.
  let activeDockContact = null;
  let dockContactMonitorBound = false;

  function bindDockVideoSwipes(element, form, input, dialog, borrowedUp, feedback) {
    let contact = null;
    let swallowUntil = 0;
    let composing = false;
    let moveArmedUntil = 0;
    const clock = () => performance.now();
    const editable = 'input,textarea,select,button,a,label,dialog,[contenteditable],[role="textbox"],[role="button"],[role="status"]';
    const editing = 'input,textarea,select,[contenteditable],[role="textbox"]';
    const cancelReasons = new Set(['context', 'multiple-contact', 'unavailable', 'owner-changed', 'timeout',
      'missing-contact', 'axis', 'superseded', 'threshold', 'direction', 'no-media', 'touchcancel', 'editing']);
    const cancelReason = reason => cancelReasons.has(reason) ? reason : 'context';

    if (!dockContactMonitorBound) {
      dockContactMonitorBound = true;
      document.addEventListener('touchstart', (event) => {
        if (activeDockContact && (event.touches.length !== 1 ||
            event.touches[0].identifier !== activeDockContact.id)) activeDockContact.cancelled = true;
      }, { capture: true, passive: true });
      window.addEventListener('blur', () => { if (activeDockContact) activeDockContact.cancelled = true; });
      document.addEventListener('visibilitychange', () => {
        if (document.hidden && activeDockContact) activeDockContact.cancelled = true;
      });
    }

    function release() {
      feedback?.(null, null, null, 'tracking-end', 0);
      if (activeDockContact === contact) activeDockContact = null;
      contact = null;
    }
    function cancel(reason = 'context') {
      if (contact) { contact.cancelled = true; contact.cancelReason ||= cancelReason(reason); }
      feedback?.(null, null, null, 'tracking-end', 0);
    }
    function usable() {
      if (!element.isConnected || element.hidden || element.closest('[hidden],[inert]') ||
          dialog.open || document.querySelector('dialog[open]') || composing || document.hidden ||
          document.fullscreenElement || document.webkitFullscreenElement) return false;
      const focused = document.activeElement;
      if (focused?.matches?.(editing) || window.getSelection()?.isCollapsed === false) return false;
      const rect = form.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return false;
      for (let node = form; node; node = node.parentElement) {
        const style = getComputedStyle(node);
        if (style.display === 'none' || style.visibility !== 'visible' || Number(style.opacity) === 0) return false;
      }
      return true;
    }
    function owner() {
      const player = window.mallVideoPlayer;
      const context = window.mallTileField?.getContentScopeContext?.();
      const contextKey = context ? [context.foundupId, context.tileId, context.level].join('|') : '';
      const hpc = document.documentElement.dataset.mallVideoScope === 'hpc';
      if (!player?.isOpen?.()) return { player, video: null, index: -1, length: 0, mode: 'mall', frame: null, hpc, contextKey };
      if (hpc && player.getFoundUpId?.() !== 'hpc') return null;
      return { player, video: player.getCurrentVideoId(), index: player.getCurrentIndex(),
        length: player.getQueueLength(), mode: player.getPlaybackSnapshot?.()?.mode,
        frame: document.querySelector('#videoPlayerFullscreen iframe, #videoPlayerFullscreen video'), hpc, contextKey };
    }
    function sameOwner(saved) {
      const current = owner();
      return current && saved.player === current.player && saved.video === current.video &&
        saved.index === current.index && saved.length === current.length && saved.mode === current.mode &&
        saved.frame === current.frame && saved.contextKey === current.contextKey;
    }
    function point(event, changed) {
      return Array.from(changed ? event.changedTouches : event.touches).find(t => t.identifier === contact.id);
    }
    function cancelled(saved, reason) {
      if (!saved || saved.reportedCancellation) return;
      saved.reportedCancellation = true;
      const dx = saved.lastX - saved.x, dy = saved.lastY - saved.y;
      const direction = Math.max(Math.abs(dx), Math.abs(dy)) < 2 ? 'none' :
        Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'right' : 'left') : (dy > 0 ? 'down' : 'up');
      feedback?.(direction, saved.owner.mode, 'cancel:' + cancelReason(reason), 'cancelled', clock() - saved.started);
    }
    function invalidReason(saved, event) {
      return saved.cancelReason || (saved.cancelled ? 'context' : event.touches.length ? 'multiple-contact' :
        !usable() ? 'unavailable' : !sameOwner(saved.owner) ? 'owner-changed' :
          clock() - saved.started > 650 ? 'timeout' : null);
    }

    input.addEventListener('compositionstart', () => { composing = true; cancel(); });
    input.addEventListener('compositionend', () => { composing = false; });
    input.addEventListener('input', () => cancel('editing'));
    // Native touch adjustment can dispatch a blank-Dock contact to a nearby tile.
    // This same owner listens at capture, then admits only the actual visible
    // blank Dock hit. No provider/field contact outside that rectangle is owned.
    document.addEventListener('touchstart', (event) => {
      // A new deliberate contact must not inherit the previous click-echo fence.
      if (event.touches.length === 1) swallowUntil = 0;
      if (contact && event.touches.length !== 1) { cancel('multiple-contact'); return; }
      if (contact) cancelled(contact, 'superseded');
      release();
      if (event.touches.length !== 1 || !usable()) return;
      const touch = event.touches[0];
      // Native touch adjustment may target a nearby textarea from blank padding.
      // Classify the actual start point; focused editing still fails usable().
      const hit = document.elementFromPoint(touch.clientX, touch.clientY);
      if (!hit || !element.contains(hit) || hit.closest?.(editable)) return;
      const saved = owner();
      if (!saved) return;
      if (activeDockContact) activeDockContact.cancelled = true;
      contact = { id: touch.identifier, x: touch.clientX, y: touch.clientY,
        started: clock(), axis: null, cancelled: false, owner: saved,
        retargeted: !element.contains(event.target),
        moving: clock() < moveArmedUntil && saved.mode === 'floating' && !saved.player.isTucked() && saved.player.getContentView?.() !== 'canvas',
        lastX: touch.clientX, lastY: touch.clientY };
      moveArmedUntil = 0;
      activeDockContact = contact;
      // An adjusted target outside this Dock must not arm tile/hold handlers.
      // Genuine in-Dock taps and controls keep their existing start propagation.
      if (!element.contains(event.target)) event.stopPropagation();
    }, { capture: true, passive: true });
    element.addEventListener('pointerdown', (event) => {
      if (event.pointerType !== 'touch') swallowUntil = 0;
    }, { capture: true, passive: true });
    document.addEventListener('touchmove', (event) => {
      if (!contact) return;
      if (event.touches.length !== 1) cancel('multiple-contact');
      else if (!usable()) cancel('unavailable');
      else if (!sameOwner(contact.owner)) cancel('owner-changed');
      else if (clock() - contact.started > (contact.moving ? 5000 : 650)) cancel('timeout');
      if (contact.cancelled) return;
      const touch = point(event, false);
      if (!touch) { cancel('missing-contact'); return; }
      if (contact.moving) {
        const moved = contact.owner.player.moveBy?.(touch.clientX - contact.lastX, touch.clientY - contact.lastY);
        contact.lastX = touch.clientX; contact.lastY = touch.clientY;
        const x = touch.clientX - contact.x, y = touch.clientY - contact.y;
        contact.moveDirection ||= Math.abs(x) > Math.abs(y) ? (x > 0 ? 'right' : 'left') : (y > 0 ? 'down' : 'up');
        if (!contact.axis) feedback?.(contact.moveDirection, 'floating', 'move', 'recognized', clock() - contact.started);
        contact.axis = 'move';
        if (!moved) cancel();
        if (event.cancelable) event.preventDefault(); event.stopPropagation(); return;
      }
      const dx = Math.abs(touch.clientX - contact.x), dy = Math.abs(touch.clientY - contact.y);
      contact.lastX = touch.clientX; contact.lastY = touch.clientY;
      if (!contact.axis && Math.max(dx, dy) >= 12) {
        if (dx > dy * 1.6) contact.axis = 'horizontal';
        else if (dy > dx * 1.6) contact.axis = 'vertical';
        else { cancel('axis'); return; }
      }
      if (contact.axis === 'horizontal') {
        if (dy > dx / 1.6) { cancel('axis'); return; }
        feedback?.(touch.clientX > contact.x ? 'right' : 'left', contact.owner.mode,
          null, 'tracking', clock() - contact.started,
          { x: touch.clientX, y: touch.clientY, distance: dx });
        // Idle ink is cosmetic: it does not introduce a grid/page/media action.
        if (contact.owner.hpc && (contact.owner.mode !== 'mall' || (isHpcHudTrial() && touch.clientX > contact.x))) {
          if (event.cancelable) event.preventDefault();
          event.stopPropagation();
        }
      } else if (contact.axis === 'vertical' && touch.clientY < contact.y) {
        // An owned Dock-UP must not start page momentum before opening its dialog.
        // Downward/page contacts and all excluded controls retain native scrolling.
        if (event.cancelable) event.preventDefault();
        event.stopPropagation();
      }
    }, { capture: true, passive: false });
    document.addEventListener('touchend', (event) => {
      if (!contact) return;
      const touch = point(event, true);
      if (!touch) return; // Another finger cannot complete the original contact.
      const saved = contact;
      saved.lastX = touch.clientX; saved.lastY = touch.clientY;
      release();
      const dx = touch.clientX - saved.x, dy = touch.clientY - saved.y;
      // An adjusted blank-Dock tap is not a tile click. Preserve genuine input
      // adjustment, cancelled/multi-contact browser gestures and outside touches.
      if (saved.retargeted && !saved.cancelled && !event.touches.length && usable() &&
          sameOwner(saved.owner) && clock() - saved.started <= 650) {
        swallowUntil = clock() + 400;
        if (event.cancelable) event.preventDefault();
        event.stopPropagation();
      }
      if (saved.axis === 'move') {
        const completed = !saved.cancelled && !event.touches.length && usable() && sameOwner(saved.owner) && clock() - saved.started <= 5000;
        feedback?.(saved.moveDirection || 'up', 'floating', 'move', completed ? 'completed' : 'cancelled', clock() - saved.started);
        swallowUntil = clock() + 400;
        if (event.cancelable) event.preventDefault(); event.stopPropagation(); return;
      }
      if (saved.axis === 'vertical') {
        if (!saved.cancelled && !event.touches.length && usable() &&
          sameOwner(saved.owner) && clock() - saved.started <= 650 && dy <= -50 && Math.abs(dy) > Math.abs(dx) * 1.6) {
          feedback?.('up', saved.owner.mode, 'views', 'recognized', clock() - saved.started);
          if (borrowedUp?.()) {
            feedback?.('up', saved.owner.mode, 'views', 'completed', clock() - saved.started);
            swallowUntil = clock() + 400;
            if (event.cancelable) event.preventDefault();
            event.stopPropagation();
          } else cancelled(saved, 'unavailable');
        } else cancelled(saved, invalidReason(saved, event) || (Math.abs(dy) < 50 ? 'threshold' : 'direction'));
        return;
      }
      // Horizontal video commands retain the qualified HPC owner. The shared
      // extension here is only Dock-UP to this scope's existing HUD picker.
      if (!saved.owner.hpc) { cancelled(saved, 'no-media'); return; }
      if (saved.cancelled || event.touches.length || !usable() || !sameOwner(saved.owner) ||
          clock() - saved.started > 650 || Math.abs(dx) < 48 || Math.abs(dx) <= Math.abs(dy) * 1.6) {
        cancelled(saved, invalidReason(saved, event) || (Math.abs(dx) < 48 ? 'threshold' : 'axis')); return;
      }
      if (isHpcHudTrial() && dx > 0) {
        const first = saved.owner.mode === 'mall';
        const action = first ? 'first' : 'next';
        const autoplay = window.mallStateRestore?.getVideoOptions?.().autoplayNext !== false;
        feedback?.('right', saved.owner.mode, action, 'recognized', clock() - saved.started);
        const accepted = first ? window.mallTileField?.openFirstHpcVideo?.() === true :
          saved.owner.player.next({ autoplay, reveal: true, silent: true }) !== false;
        const changed = first ? saved.owner.player?.isOpen?.() : saved.owner.player.getCurrentIndex() !== saved.owner.index;
        feedback?.('right', saved.owner.mode, action, accepted && changed ? 'completed' : accepted ? 'pending' : 'cancelled', clock() - saved.started);
        swallowUntil = clock() + 400;
        if (event.cancelable) event.preventDefault();
        event.stopPropagation(); return;
      }
      if (saved.owner.mode === 'mall') { cancelled(saved, 'no-media'); return; }
      const player = saved.owner.player;
      const autoplay = window.mallStateRestore?.getVideoOptions?.().autoplayNext !== false;
      const direction = dx > 0 ? 'right' : 'left';
      const action = dx > 0 ? (saved.owner.mode === 'wikitube' ? 'previous' : 'hide') :
        (saved.owner.mode !== 'wikitube' && player.isTucked() ? 'restore' : 'next');
      const view = saved.owner.mode === 'tucked' ? 'floating' : saved.owner.mode;
      feedback?.(direction, view, action, 'recognized', clock() - saved.started);
      let accepted = false;
      if (dx > 0) {
        if (saved.owner.mode === 'wikitube') accepted = player.prev({ autoplay, silent: true }) !== false;
        else {
          if (player.isFloating() && !player.isTucked()) accepted = player.tuck() !== false;
        }
      } else if (saved.owner.mode !== 'wikitube' && player.isTucked()) {
        // Hidden LEFT is Restore, not Next: retain clip, iframe, time and sound intent.
        accepted = player.untuck() !== false;
      } else {
        accepted = player.next({ autoplay, reveal: true, silent: true }) !== false;
      }
      const changed = action === 'hide' ? player.isTucked() : action === 'restore' ? !player.isTucked() : player.getCurrentIndex() !== saved.owner.index;
      feedback?.(direction, view, action, accepted && changed ? 'completed' : accepted ? 'pending' : 'cancelled', clock() - saved.started);
      swallowUntil = clock() + 400;
      if (event.cancelable) event.preventDefault();
      event.stopPropagation();
    }, { capture: true, passive: false });
    document.addEventListener('touchcancel', () => {
      cancelled(contact, 'touchcancel');
      moveArmedUntil = 0; cancel('touchcancel'); release();
    }, { capture: true, passive: true });
    document.addEventListener('click', (event) => {
      if (event.detail > 0 && clock() < swallowUntil) {
        const hit = document.elementFromPoint(event.clientX, event.clientY);
        if (!hit || !element.contains(hit)) return;
        event.preventDefault();
        event.stopImmediatePropagation();
      }
    }, { capture: true });
    const stop = () => { moveArmedUntil = 0; cancelled(contact, contact?.cancelReason || 'context'); cancel(); release(); swallowUntil = 0; };
    stop.armMove = () => {
      stop(); const saved = owner();
      if (!saved || saved.mode !== 'floating' || saved.player.isTucked() || saved.player.getContentView?.() === 'canvas') return false;
      moveArmedUntil = clock() + 10000; return true;
    };
    window.addEventListener('blur', stop);
    document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
    input.addEventListener('focus', stop);
    element.addEventListener('keydown', event => {
      if (event.key === 'Escape' && clock() < moveArmedUntil) { stop(); event.preventDefault(); event.stopPropagation(); }
    });
    return stop;
  }

  function createMemberDock(label, submit, openRedDog, redDogHref) {
    let contextual = false;
    const element = document.createElement('div');
    element.className = 'mall-member-search-dock';
    const optionsLabel = redDogHref ? 'More options' : 'Search options';
    const dogLogo = '<img src="/logo-dog.png" alt="" width="30" height="30">';
    const dogAction = redDogHref || openRedDog
      ? `<button class="mall-search-dog" type="button" aria-label="Open Red Dog conversation">${dogLogo}</button>` : '';
    element.innerHTML = `
      <form class="mall-member-search-bar" role="search">
        <p role="status"></p>
        <button class="mall-search-plus" type="button" aria-haspopup="dialog">+</button>
        <textarea rows="1" maxlength="300" inputmode="search" enterkeyhint="search"></textarea>
        <button class="mall-search-submit" type="submit" aria-label="Search" hidden>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="5.5"/><path d="m15 15 4 4"/></svg>
        </button>
        <button class="mall-search-add" type="button" aria-label="Add FoundUp" title="Add FoundUp">+</button>
        <button class="mall-search-camera" type="button" aria-label="Open AutoPost camera">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="3.5"/>
          </svg>
        </button>
        ${dogAction}
        <button class="mall-search-stop" type="button" aria-label="Stop dictation" hidden>
          <span class="mall-dictation-stop" aria-hidden="true"></span>
        </button>
      </form>
      <dialog class="mall-member-search-options">
        <button class="mall-search-option" type="button" data-action="home" hidden>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 10 9-7 9 7v10h-6v-6H9v6H3z"/></svg>Home
        </button>
        <button class="mall-search-option" type="button" data-action="about" hidden>
          <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-9v1"/></svg>About this FoundUp
        </button>
        <button class="mall-search-option" type="button" data-action="browse-ai">AI / Browse AI</button>
        <div data-browse-ai-pilot hidden></div>
        <a class="mall-search-option" data-action="camera" href="https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7h4l2-3h6l2 3h4v13H3z"/><circle cx="12" cy="13" r="3.5"/></svg>AutoPost camera and photos
        </a>
        <fieldset class="mall-video-options">
          <legend>Video</legend>
          <details data-video-settings><summary>Gesture and autoplay defaults</summary>
          <label>Add Video tile <select data-video-option="addVideoPosition"><option value="last">Last</option><option value="first">First</option></select></label>
          <label>Tap a video tile <select data-video-option="tileTapDestination"><option value="floating">Floating</option><option value="wikitube">WikiTube</option><option value="full-video">Fullscreen in app</option></select></label>
          <label><input type="checkbox" data-video-option="autoplayNext"> Autoplay next clip while visible</label>
          <label>Pinch out <select data-video-option="pinchOutDestination"><option value="wikitube">WikiTube</option><option value="full-video">Fullscreen in app</option></select></label>
          <label>Pinch in return <select data-video-option="pinchInDestination"><option value="" disabled>Keep current return</option><option value="wikitube">WikiTube</option><option value="mall">Mall tiles</option></select></label>
          <label>Swipe up return <select data-video-option="swipeUpDestination"><option value="" disabled>Keep current gesture</option><option value="wikitube">WikiTube</option><option value="mall">Mall tiles</option></select></label>
          <label>Full Video swipe right <select data-video-option="fullVideoSwipeRight"><option value="next">Next video</option><option value="previous">Previous video</option><option value="none">No action</option></select></label>
          <label>Tucked tab swipe right <select data-video-option="tuckedSwipeRight"><option value="next-hidden">Next video, stay hidden</option><option value="next-reveal">Next video and reveal</option><option value="restore">Restore current video</option><option value="none">No action</option></select></label>
          <small>Use the frame edges for app gestures. Gestures inside YouTube belong to YouTube.</small>
          <label>Collapse Full Video to <select data-video-option="collapseDestination"><option value="mall">Mall</option><option value="wikitube">WikiTube</option></select></label>
          <label><input type="checkbox" data-video-option="revealSelectedPlayer"> Show parked player when I select a clip</label>
          <small>A fully hidden player stays paused. Browser/provider playback rules still apply.</small>
          </details>
          <a data-player-source target="_blank" rel="noopener noreferrer" hidden></a>
          <details data-video-commands><summary>Playback actions</summary>
          <div class="mall-video-actions">
            <button type="button" data-player-action="previous">Previous video</button>
            <button type="button" data-player-action="next">Next video</button>
            <button type="button" data-player-action="play">Play / resume video</button>
            <button type="button" data-player-action="expand">Expand video</button>
            <button type="button" data-player-action="collapse">Collapse video</button>
            <button type="button" data-player-action="hide">Hide video</button>
            <button type="button" data-player-action="save">Save video</button>
            <button type="button" data-player-action="share">Share video</button>
            <button type="button" data-player-action="enter" hidden>Enter FoundUp</button>
            <button type="button" data-player-action="return">Return to tiles</button>
            <button type="button" data-player-action="close">Close video</button>
          </div>
          </details>
        </fieldset>
        <label class="mall-daemon-toggle"><input type="checkbox" data-daemon-toggle> Open DAEmon</label>
        <section data-daemon-panel aria-label="DAEmon activity" hidden>
          <div data-daemon-feed></div>
          <details data-preview-diagnostics hidden><summary>Playback diagnostics</summary><div data-mall-daemon-diagnostics></div></details>
        </section>
        ${buildLabel}
        <form method="dialog"><button type="submit">Close</button></form>
      </dialog>`;
    const form = element.querySelector('.mall-member-search-bar');
    const input = form.querySelector('textarea');
    const submitButton = form.querySelector('.mall-search-submit');
    const dialog = element.querySelector('dialog');
    const daemonToggle = dialog.querySelector('[data-daemon-toggle]');
    const daemonPanel = dialog.querySelector('[data-daemon-panel]');
    let activityMonitor = null, activityView = null;
    daemonToggle.addEventListener('change', async () => {
      daemonPanel.hidden = !daemonToggle.checked;
      if (!daemonToggle.checked) { activityMonitor?.setEnabled(false); placeOptions(); return; }
      try {
        const local = await import('/member/js/mall-local-activity.js?v=30');
        if (!daemonToggle.checked) return;
        activityMonitor ||= local.createLocalActivityMonitor(window);
        activityView ||= local.mountLocalActivityView(dialog.querySelector('[data-daemon-feed]'), activityMonitor);
        activityMonitor.setEnabled(true);
        activityView.refresh();
        placeOptions();
      } catch {
        daemonToggle.checked = false;
        dialog.querySelector('[data-daemon-feed]').textContent = 'Activity view is unavailable on this build.';
        placeOptions();
      }
    });
    const options = form.querySelector('.mall-search-plus');
    const cancelDockSwipe = bindDockVideoSwipes(element, form, input, dialog, showHudViews, gestureFeedback);
    dialog.prepend(dialog.querySelector('[data-action="browse-ai"]'),
      dialog.querySelector('[data-browse-ai-pilot]'), dialog.querySelector('.mall-video-options'));
    const add = form.querySelector('.mall-search-add');
    const publicBrowseOnly = isOpenMallHost(window.location) && !isAdmissionRequest(window.location);
    add.hidden = publicBrowseOnly;
    add.disabled = publicBrowseOnly;
    add.addEventListener('click', () => {
      if (publicBrowseOnly) return;
      const scope = document.documentElement.dataset.mallVideoScope;
      const intent = { action: scope === 'hpc' ? 'add-video' : 'add-foundup' };
      if (scope === 'hpc') {
        intent.foundupId = 'hpc';
        const videoId = window.mallVideoPlayer?.getCurrentVideoId?.();
        if (/^[A-Za-z0-9_-]{11}$/.test(videoId || '')) intent.videoId = videoId;
      }
      showContributionReview(intent, false, add);
    });
    options.setAttribute('aria-label', optionsLabel);
    dialog.setAttribute('aria-label', optionsLabel);
    form.setAttribute('aria-label', label);
    input.setAttribute('aria-label', label);
    input.placeholder = label;
    const dictation = bindDictation(form, input, document.createElement('button'),
      form.querySelector('.mall-search-stop'), form.querySelector('[role="status"]'));
    const camera = form.querySelector('.mall-search-camera');
    const cameraLink = dialog.querySelector('[data-action="camera"]');
    const openCamera = (event) => {
      event.preventDefault();
      dictation.cancel(); dialog.close();
      window.mallStateRestore?.save();
      rememberCameraFocus();
      window.location.assign(cameraDestination());
    };
    camera.addEventListener('click', openCamera);
    cameraLink.addEventListener('click', openCamera);

    function fitInput() {
      if (element.hidden) return;
      submitButton.hidden = !input.value.trim();
      form.removeAttribute('data-expanded');
      input.style.height = '';
      if (input.scrollHeight > input.clientHeight) {
        form.setAttribute('data-expanded', '');
        input.style.height = input.scrollHeight + 'px';
      }
    }
    input.addEventListener('input', fitInput);
    input.addEventListener('change', fitInput);
    input.addEventListener('keydown', (event) => {
      if (event.key !== 'Enter' || event.isComposing || event.shiftKey) return;
      event.preventDefault();
      form.requestSubmit();
    });
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      dictation.cancel();
      submit(input.value.trim());
    });
    const playbackNotice = document.createElement('p');
    playbackNotice.className = 'mall-search-playback-notice';
    playbackNotice.setAttribute('role', 'status'); playbackNotice.hidden = true;
    const gestureNotice = document.createElement('span');
    gestureNotice.className = 'mall-search-gesture-notice'; gestureNotice.setAttribute('role', 'status');
    element.append(playbackNotice, gestureNotice);
    const hudControls = document.createElement('section');
    hudControls.className = 'mall-hud-controls';
    hudControls.hidden = document.documentElement.dataset.mallVideoScope !== 'hpc';
    hudControls.setAttribute('aria-label', 'HUD');
    hudControls.innerHTML = '<button type="button" data-hud-player="back" hidden>Back</button>' +
      '<button type="button" data-hud-player="share" hidden>Share video</button>' +
      '<button type="button" data-hud-player="save" aria-pressed="false" hidden>Save video</button>' +
      '<button type="button" data-hud-player="prev" hidden>Previous video</button>' +
      '<button type="button" data-hud-player="float" hidden>Return to floating player</button>' +
      '<button type="button" data-hud-player="expand" hidden>Open WikiTube TV</button>' +
      '<button type="button" data-hud-player="fullscreen" aria-pressed="false" hidden>Full screen</button>' +
      '<button type="button" data-hud="views">HUD · Video / Canvas</button>' +
      '<button type="button" data-hud="next">Next video</button>' +
      '<button type="button" data-hud="visibility">Hide video</button>' +
      '<details><summary>Move player</summary><button type="button" data-hud="move">Arm Move · drag blank Dock edge</button>' +
      '<button type="button" data-hud-move="up" aria-label="Move player up">↑</button>' +
      '<button type="button" data-hud-move="down" aria-label="Move player down">↓</button>' +
      '<button type="button" data-hud-move="left" aria-label="Move player left">←</button>' +
      '<button type="button" data-hud-move="right" aria-label="Move player right">→</button></details>' +
      '<a data-hud-source target="_blank" rel="noopener noreferrer" hidden>Open video source</a>';
    const optionsHeading = dialog.querySelector('h2');
    if (optionsHeading) optionsHeading.after(hudControls); else dialog.prepend(hudControls);
    const typePicker = document.createElement('dialog');
    typePicker.className = 'mall-member-search-options mall-tile-type-picker';
    typePicker.setAttribute('aria-label', 'HUD views');
    typePicker.innerHTML = '<h2>HUD views</h2><button type="button" data-hud-view="tv">Video</button>' +
      '<button type="button" data-hud-view="canvas">About · WikiTube Canvas</button>' +
      '<button type="button" data-hud-view="images" hidden>Images</button>' +
      '<button type="button" data-hud-view="chat">Chat</button>' +
      '<div class="mall-hud-collections"><button type="button" data-hud-collection="all">All</button>' +
      '<button type="button" data-hud-collection="documents">Documents</button>' +
      '<button type="button" data-hud-collection="cases">Cases</button></div>' +
      '<p data-hud-status role="status"></p><button type="button" data-hud-options>Options</button>' +
      '<form method="dialog"><button type="submit">Close</button></form>';
    element.append(typePicker);
    const legacyPickerMarkup = typePicker.innerHTML;
    try {
      if (sessionStorage.getItem('pfmall_hpc_hud_trial') === 'six') document.documentElement.dataset.hpcHudTrial = 'six';
    } catch (_) { /* The in-tab control still works when storage is unavailable. */ }
    const trialToggleLabel = document.createElement('label');
    trialToggleLabel.className = 'mall-hud-trial-choice';
    trialToggleLabel.innerHTML = '<input type="checkbox"> Try six-destination HUD (HPC preview)';
    dialog.append(trialToggleLabel);
    const trialToggle = trialToggleLabel.querySelector('input');
    trialToggle.addEventListener('change', () => {
      if (document.documentElement.dataset.mallVideoScope !== 'hpc' || document.documentElement.dataset.mallVideoLayout !== 'phone') return;
      document.documentElement.dataset.hpcHudTrial = trialToggle.checked ? 'six' : '';
      try { sessionStorage.setItem('pfmall_hpc_hud_trial', trialToggle.checked ? 'six' : ''); } catch (_) {}
      typePicker.close(); syncHud();
    });
    const trialDestinations = [
      ['tv', 'Video', 'M4 5h16v14H4z M9 9l6 3-6 3z'],
      ['audio', 'Audio', 'M4 14v-3a8 8 0 0116 0v3 M4 13h4v7H4z M16 13h4v7h-4z'],
      ['images', 'Images', 'M3 4h18v16H3z M3 17l6-6 4 4 3-3 5 5 M16 8h1'],
      ['canvas', 'Canvas', 'M5 3h10l4 4v14H5z M9 11h6 M9 15h6'],
      ['chat', 'Chat', 'M3 4h18v12H9l-6 5z M7 8h10 M7 12h6'],
      ['modules', 'Modules', 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z']
    ];
    let trialMarkup = false, trialIdleTimer = null, trialPress = false;
    let hudReturnFocus = null, selectedHudView = false, imageChoiceEpoch = 0;
    function clearTrialIdle() { clearTimeout(trialIdleTimer); trialIdleTimer = null; }
    function scheduleTrialIdle() {
      clearTrialIdle();
      if (!isHpcHudTrial() || !typePicker.open || trialPress || typePicker.contains(document.activeElement) ||
          document.activeElement?.matches?.('input,textarea,select,[contenteditable],[role="textbox"]')) return;
      trialIdleTimer = setTimeout(() => {
        if (!trialPress && !typePicker.contains(document.activeElement)) typePicker.close();
      }, 3000);
    }
    function prepareTrialPicker() {
      if (trialMarkup) return;
      trialMarkup = true;
      typePicker.classList.add('mall-hud-six');
      typePicker.innerHTML = '<h2 class="mall-hud-visually-hidden">HUD views</h2><div class="mall-hud-six-row">' +
        trialDestinations.map(([view, name, path], i) => '<button type="button" data-hud-view="' + view +
          '" aria-label="' + name + '" style="--hud-order:' + i + '"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="' + path + '"></path></svg><span>' + name + '</span></button>').join('') +
        '</div><p data-hud-status role="status"></p><section class="mall-hud-availability" hidden><h3></h3><p data-hud-explanation></p>' +
        '<p>This destination is not connected here. Sign-in does not unlock an unavailable service.</p>' +
        '<p>Account links open a new tab. Your clip and queue stay in this tab.</p>' +
        '<a data-hud-early>Sign up for early access</a> <a data-hud-login>Member login</a>' +
        '<button type="button" data-hud-return>Return to current view</button></section>' +
        '<button type="button" class="mall-hud-six-close" data-hud-close>Close HUD</button>';
      for (const link of typePicker.querySelectorAll('a')) {
        link.href = link.hasAttribute('data-hud-login') ? memberPortalUrl() : 'https://foundups.com/';
        link.target = '_blank'; link.rel = 'noopener noreferrer';
        link.setAttribute('aria-label', link.textContent + ' (opens in a new tab)');
        link.addEventListener('click', () => window.mallStateRestore?.save?.());
      }
    }
    function teardownHud() {
      clearTrialIdle(); cancelDockSwipe(); hudReturnFocus = null; selectedHudView = false;
      typePicker.close(); dialog.close(); syncHudMedia();
    }
    function syncHudMedia() {
      window.mallVideoPlayer?.setHudOpen?.(dialog.open || typePicker.open);
    }
    function activeHudPlayer() {
      const player = window.mallVideoPlayer;
      return player?.isOpen?.() && !player?.isMallHidden?.() ? player : null;
    }
    function syncHud() {
      const player = activeHudPlayer(), state = player?.getPlaybackSnapshot?.();
      hudControls.hidden = !player;
      for (const button of hudControls.querySelectorAll('button:not([data-hud-player])')) button.hidden = false;
      const compact = player?.isWikiTube?.() && document.documentElement.dataset.mallVideoLayout === 'phone';
      const noticeParent = compact ? hudControls : element;
      if (playbackNotice.parentElement !== noticeParent) noticeParent.appendChild(playbackNotice);
      playbackNotice.classList.toggle('in-hud-menu', !!compact);
      if (element.id === 'videoScopePhoneDock') {
        const playerContainer = document.querySelector('#videoPlayerFullscreen');
        const hint = playerContainer?.querySelector('.video-player-gesture-hint') || hudControls.querySelector('.video-player-gesture-hint');
        if (hint && playerContainer) {
          const hintParent = compact ? hudControls : playerContainer;
          if (hint.parentElement !== hintParent) hintParent.appendChild(hint);
          hint.classList.toggle('in-hud-menu', !!compact);
        }
      }
      options.setAttribute('aria-label', compact ? 'Video options, Back and Share' : optionsLabel);
      dialog.setAttribute('aria-label', compact ? 'Video options' : optionsLabel);
      for (const button of hudControls.querySelectorAll('button')) button.disabled = !player;
      if (isHpcHudTrial()) hudControls.querySelector('[data-hud="views"]').disabled = false;
      for (const button of hudControls.querySelectorAll('[data-hud-player]')) {
        button.hidden = !player;
        if (button.dataset.hudPlayer === 'prev') button.disabled = !player || !player.canPrevious?.();
        if (button.dataset.hudPlayer === 'float') button.hidden = !player || !player.isWikiTube?.();
        if (button.dataset.hudPlayer === 'expand') button.hidden = !player || player.isWikiTube?.();
        if (button.dataset.hudPlayer === 'fullscreen') {
          button.hidden = !player;
          const full = state?.mode === 'full-video';
          button.textContent = full ? 'Exit full screen' : 'Full screen';
          button.setAttribute('aria-pressed', String(full));
        }
        if (button.dataset.hudPlayer === 'save') button.setAttribute('aria-pressed', String(!!player?.isCurrentSaved?.()));
      }
      for (const button of hudControls.querySelectorAll('[data-hud="move"], [data-hud-move]')) {
        button.disabled = !player || !player.isFloating?.() || player.isTucked() || player.getContentView?.() === 'canvas';
      }
      hudControls.querySelector('[data-hud="visibility"]').textContent = player?.isTucked?.() ? 'Restore same video' : 'Hide video';
      const trial = isHpcHudTrial();
      trialToggleLabel.hidden = document.documentElement.dataset.mallVideoScope !== 'hpc' || document.documentElement.dataset.mallVideoLayout !== 'phone';
      trialToggle.checked = trial;
      if (trial) prepareTrialPicker();
      else if (trialMarkup) {
        typePicker.close(); clearTrialIdle(); trialMarkup = false;
        typePicker.classList.remove('mall-hud-six'); typePicker.style.removeProperty('width');
        typePicker.innerHTML = legacyPickerMarkup;
      }
      for (const button of typePicker.querySelectorAll('[data-hud-view]')) {
        const view = button.dataset.hudView;
        const active = player ? (player.getContentView?.() === 'canvas' && player.getCanvasKind?.() === 'image'
          ? 'images' : player.getContentView?.() || 'tv') : null;
        button.hidden = trial && view === active;
        if (view === 'images' && !player?.canOpenImages?.()) button.hidden = true;
        button.disabled = false;
        button.setAttribute('aria-pressed', String(active === view));
        if (trial) {
          const name = trialDestinations.find(d => d[0] === view)[1];
          button.setAttribute('aria-label', view === 'canvas' && player ? 'Canvas — About this clip' : name);
          button.querySelector('span').textContent = view === 'canvas' && player ? 'Canvas · About' : name;
        }
      }
      const source = document.querySelector('#videoPlayerFullscreen .video-player-source');
      const link = hudControls.querySelector('[data-hud-source]');
      const url = source && !source.hidden ? source.getAttribute('href') : null;
      let permitted = false;
      try { const u = new URL(url); permitted = u.protocol === 'https:' && !u.username && !u.password; } catch (_) {}
      link.hidden = !player || !permitted;
      if (!link.hidden) link.href = url; else link.removeAttribute('href');
      const blocked = state && ['manual-play', 'autoplay-blocked', 'provider-unknown', 'playback-error', 'embedding-disabled', 'unavailable', 'invalid-video'].includes(state.state);
      // The player owns the provider's current message. The Dock is a fallback,
      // so the same playback state never puts two notices over the Canvas.
      const playerNotice = player && document.querySelector('#videoPlayerFullscreen .video-player-status');
      const playerOwnsNotice = !!(playerNotice && !playerNotice.hidden && playerNotice.textContent?.trim());
      playbackNotice.hidden = !blocked || player?.isTucked?.() || playerOwnsNotice;
      playbackNotice.textContent = blocked ? (state.message || 'Playback did not start. Use the video controls or open its source in HUD.') : '';
      // The same Back/Views owner serves app content at every public scope.
      // Video commands must not masquerade as document actions or room grants.
      const appContent = player && (player.getContentView?.() !== 'tv' || state?.provider === 'public-doc');
      hudControls.querySelector('details').hidden = !!appContent;
      dialog.querySelector('[data-video-commands]').hidden = !!appContent;
      if (appContent) {
        for (const button of hudControls.querySelectorAll('button')) {
          button.hidden = !['back', 'fullscreen'].includes(button.dataset.hudPlayer) && button.dataset.hud !== 'views';
        }
        link.hidden = true;
        dialog.querySelector('[data-player-source]').hidden = true;
      } else {
        for (const button of hudControls.querySelectorAll('[data-hud]')) button.hidden = false;
      }
      options.setAttribute('aria-label', appContent ? 'View options, Back and Full screen' : compact ? 'Video options, Back and Share' : optionsLabel);
      dialog.setAttribute('aria-label', appContent ? 'View options' : compact ? 'Video options' : optionsLabel);
      if (optionsHeading) optionsHeading.textContent = appContent ? 'View options' : optionsLabel;
    }
    function showHudViews(fromKeyboard = false) {
      if (element.hidden || typePicker.open) return false;
      cancelDockSwipe();
      hudReturnFocus = options;
      selectedHudView = false;
      dialog.close(); dictation.cancel(); syncHud();
      typePicker.style.margin = '0'; typePicker.style.top = 'auto';
      if (isHpcHudTrial()) {
        const explanation = typePicker.querySelector('.mall-hud-availability');
        explanation.hidden = true;
        typePicker.querySelector('.mall-hud-six-row').hidden = false;
        typePicker.show();
        (fromKeyboard ? typePicker.querySelector('[data-hud-view]:not([hidden])') : options).focus({ preventScroll: true });
        scheduleTrialIdle();
      } else typePicker.showModal();
      placeOptions(typePicker);
      syncHudMedia();
      return true;
    }
    typePicker.addEventListener('click', async event => {
      const target = event.target.closest('[data-hud-view]');
      if (!target) return;
      const player = activeHudPlayer(), view = target.dataset.hudView;
      const scope = player?.getContentContext?.() || window.mallTileField?.getContentScopeContext?.() || {
        foundupId: document.documentElement.dataset.mallVideoScope || 'mall',
        tileId: 'tile:mall:root', level: 0
      };
      if (view === 'images') {
        const choice = ++imageChoiceEpoch;
        const note = typePicker.querySelector('[data-hud-status],[data-hud-explanation]');
        if (note) note.textContent = 'Loading the approved public image…';
        let opened = false;
        try { opened = await player?.setContentView?.('images'); } catch (_) { /* The current view remains available. */ }
        if (choice !== imageChoiceEpoch || !typePicker.open) return;
        if (opened === true) { selectedHudView = true; typePicker.close(); }
        else if (note) note.textContent = 'Approved public images are not available in this scope.';
        return;
      }
      imageChoiceEpoch++;
      if (view === 'chat') {
        if (player?.getCanvasKind?.() === 'image' && !player.getContentContext?.()) return;
        typePicker.close();
        window.mallVideoPlayer?.openChat?.(scope);
        return;
      }
      if (view === 'canvas' && (!player || !player.canOpenCanvas?.())) {
        Promise.resolve(window.mallTileField?.setContentCollection?.('canvas', { returnFocusTo: options })).then(opened => {
          if (opened) typePicker.close();
          else {
            const note = typePicker.querySelector('[data-hud-status],[data-hud-explanation]');
            if (note) note.textContent = 'Approved public Canvas sources are not available in this scope.';
          }
        });
        return;
      }
      if (isHpcHudTrial()) {
        if (view === 'tv' && !player) { typePicker.close(); return; } // Already browsing the public Video collection.
        if (!['tv', 'canvas'].includes(view) || !player || (view === 'canvas' && !player.canOpenCanvas?.())) {
          clearTrialIdle();
          typePicker.querySelector('.mall-hud-six-row').hidden = true;
          const panel = typePicker.querySelector('.mall-hud-availability'); panel.hidden = false;
          panel.querySelector('h3').textContent = target.getAttribute('aria-label');
          panel.querySelector('[data-hud-explanation]').textContent = view === 'canvas' ?
            'Explore the notes and sources behind this clip. Member testing is coming soon.' :
            target.textContent.trim() + ' will offer another way to explore this HPC collection. Member testing is coming soon.';
          panel.querySelector('[data-hud-return]').focus({ preventScroll: true });
          placeOptions(typePicker); return;
        }
      }
      if (player?.setContentView?.(view) === true) { selectedHudView = true; typePicker.close(); }
      syncHud();
    });
    typePicker.addEventListener('click', event => {
      if (event.target.closest('[data-hud-close],[data-hud-return]')) typePicker.close();
      if (event.target.closest('[data-hud-options]')) { typePicker.close(); showOptions(true); }
      const collection = event.target.closest('[data-hud-collection]')?.dataset.hudCollection;
      if (collection) Promise.resolve(window.mallTileField?.setContentCollection?.(collection, { returnFocusTo: options })).then(() => typePicker.close());
    });
    typePicker.addEventListener('keydown', event => {
      if (event.defaultPrevented || event.isComposing) return;
      if (event.key === 'Escape') { event.preventDefault(); event.stopPropagation(); typePicker.close(); }
    });
    typePicker.addEventListener('pointerdown', () => { trialPress = true; clearTrialIdle(); });
    for (const event of ['pointerup', 'pointercancel']) typePicker.addEventListener(event, () => { trialPress = false; scheduleTrialIdle(); });
    for (const event of ['pointerup', 'pointercancel']) document.addEventListener(event, () => {
      if (trialPress) { trialPress = false; scheduleTrialIdle(); }
    }, { capture: true, passive: true });
    window.addEventListener('blur', () => {
      if (isHpcHudTrial() && typePicker.open) { trialPress = false; hudReturnFocus = null; typePicker.close(); }
    });
    typePicker.addEventListener('focusin', clearTrialIdle);
    typePicker.addEventListener('focusout', () => queueMicrotask(scheduleTrialIdle));
    document.addEventListener('focusin', event => {
      if (!isHpcHudTrial() || !typePicker.open || typePicker.contains(event.target) || event.target === options) return;
      hudReturnFocus = null;
      if (event.target.matches?.('input,textarea,select,[contenteditable],[role="textbox"]')) clearTrialIdle();
      else scheduleTrialIdle();
    });
    document.addEventListener('pointerdown', event => {
      if (isHpcHudTrial() && typePicker.open && !typePicker.contains(event.target)) {
        hudReturnFocus = null; typePicker.close();
      }
    }, { capture: true, passive: true });
    element.addEventListener('keydown', event => {
      if (event.defaultPrevented || event.isComposing) return;
      if (event.key === 'Escape' && isHpcHudTrial() && typePicker.open) {
        event.preventDefault(); event.stopPropagation(); typePicker.close();
      }
    });
    // Native dialog controls own their contacts; shell and Dock gestures do not.
    for (const name of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) {
      typePicker.addEventListener(name, event => event.stopPropagation(), { passive: true });
    }
    typePicker.addEventListener('close', () => {
      clearTrialIdle(); trialPress = false;
      imageChoiceEpoch++; activeHudPlayer()?.cancelPendingImage?.();
      syncHudMedia();
      if (selectedHudView && activeHudPlayer()?.getContentView?.() === 'canvas') {
        document.querySelector('#videoPlayerFullscreen .video-player-canvas')?.focus({ preventScroll: true });
        hudReturnFocus = null; selectedHudView = false; return;
      }
      if (hudReturnFocus?.isConnected && !hudReturnFocus.closest('[inert]')) hudReturnFocus.focus({ preventScroll: true });
      hudReturnFocus = null;
    });
    let inkTimer = null;
    function clearInk() {
      clearTimeout(inkTimer); inkTimer = null;
      delete form.dataset.swipeDirection; delete form.dataset.swipeResult; delete form.dataset.swipePhase;
      for (const key of ['left', 'top', 'length']) form.style.removeProperty('--hud-stroke-' + key);
    }
    function gestureFeedback(direction, view, action, result, timingMs, motion) {
      if (result === 'tracking-end') { clearInk(); return; }
      if (result === 'tracking') {
        if (!motion || ![motion.x, motion.y, motion.distance].every(Number.isFinite)) { clearInk(); return; }
        const rect = form.getBoundingClientRect(), reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        const x = Math.max(4, Math.min(rect.width - 4, motion.x - rect.left));
        const y = Math.max(4, Math.min(rect.height - 7, motion.y - rect.top));
        const length = reduced ? Math.min(48, rect.width - 8) : Math.min(56, motion.distance, direction === 'right' ? x - 4 : rect.width - x - 4);
        clearTimeout(inkTimer);
        form.dataset.swipeDirection = direction; form.dataset.swipePhase = 'tracking';
        form.style.setProperty('--hud-stroke-left', (reduced ? (rect.width - length) / 2 : direction === 'right' ? x - length : x) + 'px');
        form.style.setProperty('--hud-stroke-top', (reduced ? rect.height / 2 : y) + 'px');
        form.style.setProperty('--hud-stroke-length', Math.max(0, length) + 'px');
        inkTimer = setTimeout(clearInk, 700);
        return; // Transient coordinates never enter diagnostics, storage or transport.
      }
      if (activeHudPlayer()?.getContentView?.() === 'canvas') view = 'canvas';
      if (view === 'tucked') view = 'floating';
      const detail = { direction, view, action, result, timingMs: Math.max(0, Math.min(5000, Math.round(timingMs))) };
      if (result === 'recognized') {
        clearInk(); void form.offsetWidth;
        form.dataset.swipeDirection = direction;
        form.dataset.swipeResult = result;
        inkTimer = setTimeout(clearInk, 380);
      } else if (form.dataset.swipeDirection) form.dataset.swipeResult = result;
      // Technical rejection reasons belong to opt-in diagnostics, not live
      // announcements for ordinary taps, editing or cancelled browser gestures.
      if (!action?.startsWith('cancel:')) gestureNotice.textContent = action + ': ' + result + '.';
      // Local, explicitly enabled debug only. No storage, network, raw path, text or content identity.
      if (window.PFMALL_DOCK_GESTURE_DEBUG === true) window.dispatchEvent(new CustomEvent('mallDockGesture', { detail }));
    }
    form.addEventListener('animationend', event => {
      if (!['mall-hud-ink', 'mall-hud-ink-static'].includes(event.animationName)) return;
      if (form.dataset.swipePhase !== 'tracking') clearInk();
    });
    hudControls.addEventListener('click', event => {
      const playerAction = event.target.closest('[data-hud-player]')?.dataset.hudPlayer;
      const action = event.target.closest('[data-hud]')?.dataset.hud;
      const move = event.target.closest('[data-hud-move]')?.dataset.hudMove;
      const player = activeHudPlayer();
      if (playerAction) {
        if (!player) return;
        if (playerAction === 'back') optionsReturnFocus = null;
        dialog.close();
        const autoplay = window.mallStateRestore?.getVideoOptions?.().autoplayNext !== false;
        try { player.performAction?.(playerAction, { autoplay }); } finally { syncHudMedia(); }
        if (playerAction !== 'back') options.focus({ preventScroll: true });
        syncHud();
        return;
      }
      if (action === 'views') { showHudViews(event.detail === 0); return; }
      if (!player) return;
      if (move) {
        const delta = { up: [0,-20], down: [0,20], left: [-20,0], right: [20,0] }[move];
        player.moveBy?.(...delta); return;
      }
      if (!action) return;
      dialog.close(); options.focus({ preventScroll: true });
      const autoplay = window.mallStateRestore?.getVideoOptions?.().autoplayNext !== false;
      if (action === 'next') player.next?.({ autoplay, reveal: true, silent: true });
      if (action === 'visibility') { if (player.isTucked()) player.untuck(); else player.tuck(); }
      if (action === 'move') {
        const armed = cancelDockSwipe.armMove?.();
        playbackNotice.hidden = false;
        playbackNotice.textContent = armed ? 'Move armed: drag a blank Dock edge. Arrows are in HUD.' : 'Move is available for the visible floating video.';
      }
      if (action !== 'move') syncHud();
      syncHudMedia();
    });
    for (const name of ['mallVideoPlayback', 'videoPlayerTuck', 'videoPlayerNavigate', 'mallContentViewChange', 'videoPlayerModeChange', 'videoPlayerSave']) window.addEventListener(name, syncHud);
    window.addEventListener('videoPlayerClose', () => { teardownHud(); syncHud(); });
    for (const name of ['videoPlayerModeChange', 'mallContentViewChange']) window.addEventListener(name, cancelDockSwipe);
    element.addEventListener('focusin', event => {
      if (event.target === input) { delete form.dataset.swipeDirection; delete form.dataset.swipeResult; }
    });

    function placeOptions(panel = dialog) {
      if (!panel.open) return;
      if (panel === typePicker && isHpcHudTrial()) panel.style.width = Math.max(0, form.getBoundingClientRect().width) + 'px';
      const rect = options.getBoundingClientRect();
      const viewport = window.visualViewport;
      const top = viewport?.offsetTop || 0;
      const height = viewport?.height || window.innerHeight;
      const barTop = form.getBoundingClientRect().top;
      const above = barTop - top - 16;
      const fitsAbove = above >= 144;
      const left = viewport?.offsetLeft || 0;
      const right = left + (viewport?.width || window.innerWidth);
      panel.style.left = `clamp(max(${left + 12}px, var(--safe-left)), ${rect.left}px, ` +
        `calc(${right - panel.offsetWidth}px - max(12px, var(--safe-right))))`;
      panel.style.bottom = (window.innerHeight - (fitsAbove ? barTop : top + height) + 8) + 'px';
      panel.style.maxHeight = Math.max(0, Math.min(height * .65, fitsAbove ? above : height - 16)) + 'px';
    }
    let detachedOptionsParent = null;
    let optionsReturnFocus = null;
    function showOptions(fromPlayer = false) {
      if (fromPlayer !== true) return showHudViews(true);
      if (dialog.open || (element.hidden && fromPlayer !== true)) return;
      optionsReturnFocus = fromPlayer === true ? document.activeElement : options;
      if (element.hidden) {
        // Reuse this dialog for a floating card on a desktop whose search dock
        // is hidden. Never clone the dock or move/reload the provider frame.
        detachedOptionsParent = dialog.parentElement;
        document.body.append(dialog);
      }
      dictation.cancel();
      const prefs = window.mallStateRestore?.getVideoOptions?.();
      for (const input of dialog.querySelectorAll('[data-video-option]')) {
        if (!prefs) continue;
        const value = prefs[input.dataset.videoOption];
        if (input.type === 'checkbox') input.checked = value;
        else input.value = value === undefined ? '' : value;
      }
      for (const button of dialog.querySelectorAll('[data-player-action]')) {
        button.disabled = window.mallVideoPlayer?.isOpen?.() !== true || window.mallVideoPlayer?.isMallHidden?.() === true;
        if (button.dataset.playerAction === 'enter') button.hidden = window.mallVideoPlayer?.canEnterFoundUp?.() !== true;
      }
      const source = dialog.querySelector('[data-player-source]');
      const attribution = window.mallVideoPlayer?.getAttribution?.();
      source.hidden = true;
      source.removeAttribute('href');
      if (attribution) {
        try {
          const url = new URL(attribution.url);
          if (url.protocol === 'https:' && !url.username && !url.password) {
            source.href = url.href;
            source.textContent = [attribution.title, attribution.label].filter(Boolean).join(' · ');
            source.hidden = false;
          }
        } catch { /* Untrusted catalog links never become menu navigation. */ }
      }
      if (!element.hidden) options.focus({ preventScroll: true });
      if (activityMonitor) {
        daemonToggle.checked = activityMonitor.getSnapshot().enabled;
        daemonPanel.hidden = !daemonToggle.checked;
      }
      syncHud();
      dialog.showModal();
      activityView?.refresh();
      syncHudMedia();
      placeOptions();
    }
    dialog.querySelector('.mall-video-actions').addEventListener('click', event => {
      const action = event.target.closest('[data-player-action]')?.dataset.playerAction;
      if (!action) return;
      // These commands transfer focus through the player/field owner. The
      // asynchronously delivered dialog close must not steal it back to +.
      if (['expand', 'collapse', 'hide', 'enter', 'return', 'close'].includes(action)) optionsReturnFocus = null;
      dialog.close();
      const player = window.mallVideoPlayer;
      if (action === 'play') {
        // close fires later; make the explicit user gesture eligible now without
        // first replaying the intent that was paused when this dialog opened.
        player?.setHudOpen?.(false, { resume: false });
        player?.untuck?.({ immediate: true }); player?.requestPlay?.();
      }
      else if (action === 'next' || action === 'previous') {
        player?.untuck?.({ immediate: true });
        if (action === 'next') player?.next?.();
        else player?.prev?.();
      }
      else if (action === 'expand') player?.openPinchDestination?.();
      else if (action === 'collapse') player?.collapseAppVideo?.();
      else if (action === 'hide') player?.tuck?.();
      else if (action === 'save') player?.save?.();
      else if (action === 'share') player?.share?.();
      else if (action === 'enter') player?.enterFoundUp?.();
      else if (action === 'return') player?.returnToMall?.();
      else if (action === 'close') player?.close?.();
    });
    dialog.addEventListener('close', syncHudMedia);
    window.addEventListener('resize', () => { fitInput(); placeOptions(); placeOptions(typePicker); });
    window.visualViewport?.addEventListener('resize', () => { placeOptions(); placeOptions(typePicker); });
    window.visualViewport?.addEventListener('scroll', () => { placeOptions(); placeOptions(typePicker); });
    bindOptions(options, showOptions);
    for (const input of dialog.querySelectorAll('[data-video-option]')) {
      input.addEventListener('change', () => {
        const value = input.type === 'checkbox' ? input.checked : input.value;
        window.mallStateRestore?.setVideoOptions?.({ [input.dataset.videoOption]: value });
      });
    }
    let browsePilot = null;
    const browseHost = dialog.querySelector('[data-browse-ai-pilot]');
    dialog.querySelector('[data-action="browse-ai"]').addEventListener('click', async event => {
      const button = event.currentTarget;
      browseHost.hidden = false;
      button.disabled = true;
      try {
        const { mountBrowseAiPilot } = await import('/member/js/mall-browser-ai-pilot.js?v=30');
        if (!dialog.open) return;
        browsePilot?.destroy();
        browsePilot = mountBrowseAiPilot(browseHost, { returnFocusTo: button });
        placeOptions();
      } catch (_) {
        browseHost.textContent = 'Browse AI pilot is unavailable in this runtime. No model was loaded.';
      } finally {
        dialog.querySelector('[data-action="browse-ai"]').disabled = false;
      }
    });
    dialog.addEventListener('close', () => {
      browsePilot?.destroy(); browsePilot = null; browseHost.hidden = true;
      if (detachedOptionsParent?.isConnected) detachedOptionsParent.append(dialog);
      detachedOptionsParent = null;
      const returnFocus = optionsReturnFocus;
      optionsReturnFocus = null;
      if (returnFocus?.isConnected && !returnFocus.closest('[inert]') && returnFocus.getClientRects().length) {
        returnFocus.focus({ preventScroll: true });
      }
    });
    dialog.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') event.stopPropagation();
    });
    dialog.addEventListener('cancel', (event) => {
      event.preventDefault();
      event.stopPropagation();
      dialog.close();
    });
    dialog.addEventListener('click', (event) => {
      if (event.target !== dialog) return;
      const rect = dialog.getBoundingClientRect();
      if (event.clientX < rect.left || event.clientX > rect.right ||
          event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
    });
    const autoPost = cameraLink;
    autoPost.addEventListener('click', () => dialog.close());
    const dog = form.querySelector('.mall-search-dog');
    const cancelHold = dog && bindDictationHold(dog, dictation);
    if (redDogHref) {
      dog.addEventListener('click', () => { dog.focus({ preventScroll: true }); window.mallStateRestore?.save(); window.redDog?.openConversation?.(); });
    } else if (openRedDog) {
      dog.addEventListener('click', () => {
        dog.focus({ preventScroll: true });
        window.mallStateRestore?.save();
        window.redDog?.openConversation?.();
      });
    }
    return {
      element, input, dialog, dictation, fitInput,
      showVideoOptions() { showOptions(true); dialog.querySelector('[data-video-commands]').open = true; dialog.querySelector('.mall-video-options')?.scrollIntoView({ block: 'nearest' }); },
      setScoped(scoped) {
        // AutoPost is a working existing action, not a model placeholder.
        autoPost.hidden = false;
        const hpc = document.documentElement.dataset.mallVideoScope === 'hpc';
        const scopedActions = scoped && (hpc || document.documentElement.dataset.mallVideoScope === 'voteballots');
        dialog.querySelector('[data-video-option="addVideoPosition"]').closest('label').hidden = !hpc || publicBrowseOnly;
        add.hidden = publicBrowseOnly || scopedActions;
        if (scopedActions) {
          options.setAttribute('aria-label', 'Available actions');
          options.title = 'Available actions';
          dialog.setAttribute('aria-label', 'Available actions');
        }
        add.setAttribute('aria-label', hpc ? 'Add Video' : 'Add FoundUp');
        add.title = hpc ? 'Add Video' : 'Add FoundUp';
      },
      setValue(value) { input.value = value; fitInput(); },
      isDefaultContext() { return !contextual; },
      useSearchContext(nextSubmit, nextLabel, value) {
        const previous = { submit, label: input.getAttribute('aria-label'), value: input.value,
          start: input.selectionStart, end: input.selectionEnd };
        const scopeOptions = [...dialog.querySelectorAll('[data-action="home"], [data-action="about"]')]
          .map((option) => ({ option, hidden: option.hidden }));
        cancelHold?.(); dialog.close(); dictation.cancel();
        contextual = true;
        submit = nextSubmit;
        form.setAttribute('aria-label', nextLabel);
        input.setAttribute('aria-label', nextLabel);
        input.placeholder = nextLabel;
        input.value = value;
        scopeOptions.forEach(({ option }) => { option.hidden = true; });
        fitInput();
        return () => {
          cancelHold?.(); dialog.close(); dictation.cancel();
          submit = previous.submit;
          contextual = false;
          form.setAttribute('aria-label', previous.label);
          input.setAttribute('aria-label', previous.label);
          input.placeholder = previous.label;
          input.value = previous.value;
          input.setSelectionRange(previous.start, previous.end);
          scopeOptions.forEach(({ option, hidden }) => { option.hidden = hidden; });
          fitInput();
        };
      },
      hide() { cancelHold?.(); dialog.close(); dictation.cancel(); element.hidden = true; }
    };
  }

  function mountMemberDock() {
    const anchor = document.getElementById('redDogAnchor');
    if (!anchor || !window.redDog?.open || anchor.querySelector('.mall-member-search-dock')) return;
    const field = window.mallTileField;
    const dock = createMemberDock('Search the Mall', (query) => {
      field.searchCatalog(query);
      window.mallStateRestore?.save();
    });
    dock.input.addEventListener('input', () => {
      if (dock.isDefaultContext() && !dock.input.value && field.getFieldScope()?.type === 'query') {
        field.searchCatalog('');
        window.mallStateRestore?.save();
      }
    });
    anchor.prepend(dock.element);
    scopedPhoneDock = { scope: null, dock };
    dock.setScoped(false);
    const filters = document.getElementById('mallProjection');
    if (document.documentElement.dataset.mallOpenLanding === 'play' && filters) {
      filters.classList.add('mall-open-filter-options');
      dock.dialog.insertBefore(filters, dock.dialog.querySelector('.mall-build-label'));
    }
    dock.setValue(field.getFieldScope()?.query || '');
    window.redDog.bindSearchDictation?.(dock.dictation);
    window.visualViewport?.addEventListener('resize', () => {
      const viewport = window.visualViewport;
      const keyboard = dock.element.contains(document.activeElement) && viewport.scale === 1
        ? Math.max(0, window.innerHeight - viewport.height - viewport.offsetTop) : 0;
      anchor.style.setProperty('--member-dock-keyboard', keyboard + 'px');
    });
    dock.input.addEventListener('blur', () => anchor.style.removeProperty('--member-dock-keyboard'));
    scheduleCameraFocus(dock.element);
  }

  function createPhoneDock(actions, scope, disclosure, onHome, searchLabel = 'Search HPC Mall') {
    const field = window.mallTileField;
    const dock = createMemberDock(searchLabel, search, () => {
      window.mallStateRestore?.save();
      window.redDog.openConversation();
    });
    scopedPhoneDock = { scope, dock };
    const { element, dialog, input } = dock;
    element.id = 'videoScopePhoneDock';
    element.hidden = true;
    dialog.id = 'videoScopeOptions';
    element.querySelector('[aria-haspopup="dialog"]').setAttribute('aria-controls', dialog.id);
    dock.setScoped(true);
    actions.append(element);
    const viewport = window.visualViewport;
    if (viewport) {
      const alignWithKeyboard = () => {
        const keyboard = document.activeElement === input && viewport.scale === 1
          ? Math.max(0, window.innerHeight - viewport.height - viewport.offsetTop) : 0;
        actions.parentElement.style.setProperty('--video-dock-keyboard', keyboard + 'px');
      };
      viewport.addEventListener('resize', alignWithKeyboard);
      viewport.addEventListener('scroll', alignWithKeyboard);
      input.addEventListener('blur', alignWithKeyboard);
    }
    function search(query) {
      field.setScopedPhoneQuery(query);
      dock.setValue(field.getScopedPhoneQuery());
      window.mallStateRestore.save();
    }
    input.addEventListener('input', () => {
      if (dock.isDefaultContext() && !input.value && field.getScopedPhoneQuery()) search('');
    });
    const home = dialog.querySelector('[data-action="home"]');
    const about = dialog.querySelector('[data-action="about"]');
    home.hidden = about.hidden = false;
    about.lastChild.textContent = 'Site information';
    home.addEventListener('click', () => { dialog.close(); search(''); onHome?.(); });
    about.addEventListener('click', () => { dialog.close(); disclosure.showModal(); });
    return {
      restoreCameraFocus() { scheduleCameraFocus(element); },
      show(visible) {
        if (!dock.isDefaultContext()) return;
        if (!visible) return dock.hide();
        element.hidden = false;
        dock.setValue(field.getScopedPhoneQuery());
      }
    };
  }

  async function mountOpenMall(options) {
    const initialEntityId = typeof options?.initialEntityId === 'string' && options.initialEntityId
      ? options.initialEntityId : null;
    const element = (id) => document.getElementById(id);
    const field = element('mallTileField');
    document.documentElement.dataset.mallOpenLanding = 'play';
    document.title = initialEntityId === 'classaction'
      ? 'ClassAction | Play FoundUps Mall'
      : 'Play FoundUps Mall | FoundUPS';
    element('gestureHints')?.remove();
    element('loadingState').style.display = 'none';
    element('memberArea').style.display = 'block';

    const home = document.querySelector('.mall-header .mall-brand-minimal');
    if (home) {
      home.href = isOpenMallHost(window.location) ? '/member/' : '/member/?foundup=mall';
      home.setAttribute('aria-label', 'Return to Play FoundUps Mall');
      home.addEventListener('click', (event) => {
        if (window.mallTileField?.isEntityContainerScope?.()) {
          event.preventDefault();
          window.mallTileField.returnEntityToMall?.();
          return;
        }
        window.mallStateRestore?.save?.();
      });
    }

    const handle = element('mallUserHandle');
    const avatarTrigger = element('mallAvatarTrigger');
    const selfAnchor = document.querySelector('.mall-self-anchor');
    if (handle) handle.textContent = 'Member Portal';
    if (avatarTrigger) {
      avatarTrigger.setAttribute('aria-label', 'Open Play account');
      avatarTrigger.title = 'Open Play account';
    }
    function openPlayAccount(event) {
      event.preventDefault();
      event.stopPropagation();
      if (!window.mallStateRestore?.rememberAdmissionIntent?.({ action: 'account' })) {
        let status = element('mallAccountReturnStatus');
        if (!status) {
          status = document.createElement('p');
          status.id = 'mallAccountReturnStatus';
          status.setAttribute('role', 'alert');
          document.querySelector('.mall-header')?.after(status);
        }
        status.textContent = 'The safe account return could not be saved. Keep browsing; sign-in has not started.';
        return;
      }
      window.location.assign(memberPortalUrl());
    }
    if (selfAnchor) {
      selfAnchor.classList.add('open-mall-portal-cta');
      // The existing avatar owns a bubbling panel handler. This public account
      // action uses capture so it reaches the same-host sign-in gate once.
      selfAnchor.addEventListener('click', openPlayAccount, true);
    }

    const plane = element('accountPlane');
    if (plane) {
      for (const selector of ['[data-reddog-identity]', '[data-reddog-foundups]', '[data-reddog-invites]', '[data-reddog-options]']) {
        const section = plane.querySelector(selector);
        if (section) section.hidden = true;
      }
      const greeting = plane.querySelector('[data-reddog-greeting]');
      if (greeting) greeting.textContent = 'Play Mall guide · Sign in for account actions';
      const concierge = plane.querySelector('[data-reddog-concierge]');
      if (concierge && !concierge.querySelector('.open-mall-portal-link')) {
        const portalLink = document.createElement('a');
        portalLink.className = 'm2j-account open-mall-portal-link';
        portalLink.href = memberPortalUrl();
        portalLink.textContent = 'Open Play account \u2197';
        portalLink.addEventListener('click', openPlayAccount);
        concierge.prepend(portalLink);
      }
    }

    try {
      const catalogPager = await window.mallDiscoveryPager.openCatalog();
      const catalog = catalogPager.items;
      window.mallTileField?.initialize(catalog, {
        entityPortraitField: true,
        catalogPager,
        initialEntityId: initialEntityId
      });
      if (!initialEntityId) {
        window.mallStateRestore?.restore?.();
        const searchParams = new URLSearchParams(window.location.search);
        const requestedFoundups = searchParams.getAll('foundup');
        const creator = searchParams.getAll('creator');
        if (requestedFoundups.length === 1 && requestedFoundups[0] !== 'mall' && requestedFoundups[0] !== 'move2japan') {
          const requestedId = validFoundUpId(requestedFoundups[0]);
          let handled = false;
          if (requestedId) {
            const opened = await window.mallTileField?.openEntityById?.(requestedId, { directEntry: true, pushHistory: false });
            if (opened) {
              handled = true;
            } else {
              const loaded = window.mallTileField?.getLoadedCatalog?.() || [];
              if (loaded.some(item => item.foundup_id === requestedId || item.canonical_foundup_id === requestedId)) {
                handled = Boolean(window.mallTileField?.focusEntityCard?.(requestedId));
              }
            }
          }
          if (!handled) {
            let banner = element('mallUnavailableBanner');
            if (!banner) {
              banner = document.createElement('div');
              banner.id = 'mallUnavailableBanner';
              banner.className = 'mall-unavailable-banner';
              banner.setAttribute('role', 'status');
              const text = document.createElement('span');
              text.textContent = 'Requested FoundUp is unavailable right now.';
              const browseAll = document.createElement('button');
              browseAll.type = 'button';
              browseAll.className = 'mall-empty-reset';
              browseAll.textContent = 'Browse all FoundUps';
              browseAll.addEventListener('click', () => {
                const url = new URL(window.location.href);
                url.searchParams.delete('foundup');
                window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash);
                banner.remove();
                window.mallTileField?.searchCatalog?.('');
              });
              banner.append(text, browseAll);
              document.querySelector('.mall-main')?.prepend(banner);
            }
          }
        } else if (creator.length === 1 && creator[0] === 'move2japan') {
          await window.mallTileField?.openEntityById?.('move2japan');
        }
      } else {
        await window.mallTileField?.whenInitialEntityReady?.();
      }

      window.mallPlanesSync = function () {};
      window.mallPlanes?.setCatalog(window.mallTileField?.getLoadedCatalog?.() || catalog);
      window.mallStateRestore?.bindAutoSave?.();
      void (async () => {
        try {
          if (!document.querySelector('link[href^="/member/css/mall-approved-footer.css"]')) {
            const footerStyles = document.createElement('link');
            footerStyles.rel = 'stylesheet';
            footerStyles.href = '/member/css/mall-approved-footer.css?v=30';
            document.head?.append?.(footerStyles);
          }
          if (!window.mallApprovedFooter) {
            await import('/member/js/mall-approved-footer.js?v=30');
          }
          await window.mallApprovedFooter?.mount?.();
        } catch (err) {
          console.warn('[Mall] Approved footer unavailable:', err);
        }
      })();

      element('overlayScrim')?.addEventListener('click', () => {
        window.redDog?.close?.();
        window.mallPlanes?.closeView?.();
      });
      document.addEventListener('keydown', (event) => {
        if (event.key !== 'Escape') return;
        if (document.querySelector('dialog[open]') || window.mallVideoPlayer?.isOpen?.()) return;
        if (window.mallTileField?.isExpanded?.()) {
          window.mallTileField.collapseFoundUp();
          return;
        }
        window.redDog?.close?.();
        window.mallPlanes?.closeView?.();
      });
    } catch (error) {
      console.warn('[Mall] Open Mall catalog unavailable:', error);
      field.textContent = 'Play FoundUps Mall is unavailable right now. Reload the page to try again.';
    }
  }

  async function loadPublicVideoProjection(scope, options = {}) {
    if (!getRegisteredScope(scope)?.publicVideoScope) throw new Error('Public video scope unavailable');
    const memberCards = scope === 'voteballots';
    const response = await fetch(memberCards ? '/member/vote/congressional-cards.json' : '/member/mall-public-video-catalog.json',
      { cache: 'no-store', credentials: 'omit', signal: options.signal });
    if (!response.ok) throw new Error('Public video catalog unavailable');
    const projection = (await response.json())[scope];
    if (projection?.lane?.foundup_id !== scope || !projection.lane.videos?.length) throw new Error('Public video projection missing');
    if (memberCards && !projection.lane.videos.every(video => window.mallVideoPlayer.isMemberCardVideo(video))) throw new Error('Public member-card media is invalid');
    const resource = new URL(projection.voice_resource_url);
    if (resource.protocol !== 'https:' || resource.username || resource.password) throw new Error('Invalid civic resource destination');
    return projection;
  }

  async function mount(scope) {
    if (typeof HTMLDialogElement !== 'undefined' && !document.getElementById('mallWelcome')) {
      try {
        const styles = document.createElement('link');
        styles.rel = 'stylesheet';
        styles.href = '/member/css/mall-welcome.css';
        document.head.append(styles);
        await import('/member/js/mall-welcome.js');
        const memberId = window.redDog?.isPresentationAdmitted?.() && window.Clerk?.user?.id;
        await window.mallWelcome(scope, memberId);
      } catch (error) {
        console.warn('[Mall] Introduction unavailable', error);
      }
    }
    window.mallWelcomeMounted = mountCollection(scope);
    return window.mallWelcomeMounted;
  }

  async function mountCollection(scope) {
    const memberCards = scope === 'voteballots';
    if (scope === 'mall') {
      await mountOpenMall();
      return;
    }
    if (scope === 'classaction') {
      await mountOpenMall({ initialEntityId: 'classaction' });
      return;
    }
    const element = (id) => document.getElementById(id);
    const field = element('mallTileField');
    document.documentElement.dataset.mallVideoScope = scope;
    element('gestureHints').remove();
    element('loadingState').style.display = 'none';
    element('memberArea').style.display = 'block';
    field.setAttribute('aria-label', memberCards ? 'Congressional member cards' : 'Shorts');
    const home = document.querySelector('.mall-header .mall-brand-minimal');
    home.href = isOpenMallHost(window.location) ? '/member/' : OPEN_MALL_ORIGIN + '/';
    home.setAttribute('aria-label', 'Return to Play FoundUps Mall');
    home.addEventListener('click', function () { window.mallStateRestore.save(); });
    if (memberCards) {
      const image = home.querySelector('img');
      image.src = '/logo-dog.png';
      image.width = image.height = 32;
      image.alt = '';
    }

    try {
      const projection = await loadPublicVideoProjection(scope);
      const voiceResource = new URL(projection.voice_resource_url);

      document.title = scope === 'hpc' ? hpcTitle : projection.lane.title;
      const title = element('videoScopeTitle');
      title.textContent = scope === 'hpc' ? hpcTitle : projection.lane.title;
      const identity = element('videoScopeIdentity');
      const topic = element('videoScopeTopic');
      identity.textContent = projection.identity;
      topic.textContent = projection.topic;
      identity.hidden = topic.hidden = memberCards;
      const topicLine = document.createElement('div');
      topicLine.className = 'mall-video-scope-topic-line';
      if (scope !== 'hpc') topicLine.innerHTML = buildLabel;
      topicLine.prepend(topic);
      identity.after(topicLine);
      if (scope === 'hpc') {
        // Reuse the existing left identity and navigation target. The build stays
        // in normal flow above the full banner, inside the measured header.
        const banner = identity.parentElement;
        banner.classList.add('mall-hpc-banner');
        for (const metadata of [title, identity, topicLine]) {
          metadata.classList.add('mall-hpc-banner-metadata');
        }
        banner.insertAdjacentHTML('afterbegin', buildLabel);
        const image = home.querySelector('img');
        image.src = '/member/hpc-banner.webp';
        image.width = 1280;
        image.height = 353;
        image.classList.replace('mall-brand-logo-sm', 'mall-hpc-banner-image');
        home.classList.add('mall-hpc-banner-link');
        home.href = window.location.pathname + window.location.search;
        home.setAttribute('aria-label', 'Home: HPC video tiles');
        home.title = 'HPC video tiles';
        home.addEventListener('click', event => {
          if (event.button || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
          event.preventDefault();
          showScopedGrid();
        });
        const mallReturn = document.createElement('a');
        mallReturn.className = 'mall-hpc-mall-return';
        mallReturn.href = isOpenMallHost(window.location) ? '/member/' : OPEN_MALL_ORIGIN + '/';
        mallReturn.setAttribute('aria-label', 'Return to Play FoundUps Mall');
        mallReturn.innerHTML = '<img src="/logo-dog.png" alt="" width="24" height="24"><span>Play FoundUps</span>';
        mallReturn.addEventListener('click', () => window.mallStateRestore?.save());
        banner.append(mallReturn);
        const brandCluster = home.closest('.mall-brand-cluster');
        banner.appendChild(home);
        // The ordinary Mall keeps its logo and LinkedIn cluster. HPC uses the
        // moved banner link, so retire the now-hidden sibling badge and wrapper.
        brandCluster?.remove();
      }
      element('videoScopeCredit').textContent = projection.credit + ' Shorts · Commentary and satire';
      field.setAttribute('aria-describedby', 'videoScopeCredit');
      element('videoScopeDisclosureText').textContent = projection.disclosure;
      const disclosure = element('videoScopeDisclosure');
      if (memberCards) {
        const credit = document.createElement('p');
        credit.textContent = projection.credit;
        const guide = document.createElement('a');
        guide.href = 'https://vote.foundups.com/guide';
        guide.textContent = 'Vote guide';
        disclosure.append(credit, guide);
      }
      if (scope === 'hpc') {
        const campaign = document.createElement('a');
        campaign.href = 'https://hasan4speaker.com/';
        campaign.target = '_blank';
        campaign.rel = 'noopener noreferrer';
        campaign.textContent = 'Hasan for Speaker campaign';
        disclosure.append(campaign);
      }
      const info = element('videoScopeInfo');
      info.addEventListener('click', () => disclosure.showModal());

      const voice = element('videoScopeVoice');
      voice.href = voiceResource.href;
      if (memberCards) voice.textContent = 'Voice your opinion';
      voice.addEventListener('click', () => window.mallStateRestore.save());
      const actions = document.createElement('nav');
      actions.id = 'videoScopeActions';
      actions.setAttribute('aria-label', 'Video collection actions');
      actions.append(voice);
      element('redDogAnchor').prepend(actions);

      const header = element('videoScopeHeader');
      header.hidden = false;
      if (memberCards) {
        const resources = document.createElement('nav');
        resources.className = 'mall-member-card-resources';
        resources.setAttribute('aria-label', 'Vote resources');
        const dispatch = document.createElement('a');
        dispatch.href = 'https://vote.foundups.com/dispatch';
        dispatch.tabIndex = 0;
        dispatch.textContent = 'Dispatch';
        dispatch.addEventListener('click', () => window.mallStateRestore.save());
        resources.append(dispatch);
        const hpcLink = document.createElement('a');
        hpcLink.className = 'mall-vote-hpc-link';
        hpcLink.href = 'https://hpc.foundups.com/';
        hpcLink.setAttribute('aria-label', 'HPC — open Hasan Piker Coalition');
        hpcLink.addEventListener('click', () => window.mallStateRestore.save());
        const hpcBanner = document.createElement('img');
        hpcBanner.src = '/member/hpc-banner.webp';
        hpcBanner.width = 1280;
        hpcBanner.height = 353;
        hpcBanner.alt = 'HPC';
        hpcLink.append(hpcBanner);
        header.append(resources, hpcLink);
      }
      window.mallStateRestore.selectVideoScope(scope);
      window.mallTileField.initialize([projection.lane], { fixedVideoField: true });
      window.mallStateRestore.restore();
      window.mallStateRestore.bindAutoSave();

      const dock = createPhoneDock(actions, scope, disclosure, showScopedGrid, memberCards ? 'Search VOTE cards' : 'Search HPC Mall');
      const desktop = window.matchMedia('(min-width: 900px) and (hover: hover) and (pointer: fine)');
      header.append(voice);
      let initialPresentationPending = true;
      function applyPresentation() {
        const theater = scope !== 'hpc' && desktop.matches && !memberCards && window.mallStateRestore.getScopedPresentation() !== 'grid';
        document.documentElement.dataset.mallVideoLayout = theater ? 'theater' : desktop.matches ? 'grid' : 'phone';
        info.hidden = !theater;
        if (scope !== 'hpc' || !window.mallVideoPlayer?.isOpen?.()) {
          window.mallTileField.setScopedTheater(theater);
        }
        dock.show(!theater);
        if (initialPresentationPending) {
          initialPresentationPending = false;
          if (scope === 'hpc' && desktop.matches && !memberCards &&
              window.mallStateRestore.getScopedPresentation() !== 'grid') {
            window.mallTileField.openScopedEntry?.();
          }
        }
      }
      function showScopedGrid() {
        window.mallStateRestore.save();
        window.mallVideoPlayer.returnToMall?.();
        window.mallStateRestore.setScopedPresentation('grid');
        applyPresentation();
        window.mallStateRestore.save();
      }
      desktop.addEventListener('change', applyPresentation);
      // The shared state owner restores the tab's browse position before startup.
      requestAnimationFrame(applyPresentation);
      dock.restoreCameraFocus();
    } catch (error) {
      console.warn('[Mall] Public video projection unavailable:', error);
      field.textContent = 'This video collection is unavailable. Reload the page to try again.';
    }
  }

  window.mallVideoProjection = {
    mallBuild,
    registerFoundUpScope,
    getRegisteredScope,
    isHpcHudTrial,
    hostScope,
    isOpenMallHost,
    isAdmissionRequest,
    shouldLoadMemberAuth,
    publicEntryPath,
    openResearchApp,
    dedicatedLandingPath,
    plannedApexLandingUrl,
    authCompletionPath,
    signInUrl,
    showContributionReview,
    showContextualGate,
    resolve,
    resolveMember,
    resolveMemberEntry,
    memberPath,
    memberEntryPath,
    memberPortalUrl,
    canonicalEntryId,
    discoveryPath,
    publicBrowsePath,
    mount,
    loadPublicVideoProjection,
    createMemberDock,
    cameraDestination,
    getScopedPhoneDock(scope, options) {
      const sharedDesktopDock = options?.includeDesktop === true;
      return (isPhoneDockLayout() || sharedDesktopDock) && scopedPhoneDock && (scopedPhoneDock.scope === null || scopedPhoneDock.scope === scope)
        ? scopedPhoneDock.dock : null;
    },
    isPhoneDockLayout,
    mountMemberDock,
    openScopedRedDog
  };
})();
