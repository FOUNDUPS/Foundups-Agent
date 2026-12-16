/* ClassAction <-> AutoPost Mall reaction runtime bridge.
 * Guest browsing stays read-only without auth; only an admitted Mall session
 * with a verified Clerk JWT may mint a capture intent or attach a reaction.
 */
(function () {
  'use strict';

  const API = '/pfmall/classaction/reactions';
  const AUTOPOST_ORIGIN =
    typeof location !== 'undefined' &&
    location.hostname === 'foundupscom--classaction-fractal-preview-rmd9l10a.web.app'
      ? 'https://foundupscom--classaction-camera-preview-6090pipy.web.app'
      : 'https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app';
  const CHANNEL = 'classaction.autopost.v1';
  const RETURN_KEY = 'classaction_reader_return_v1';
  const FORBIDDEN_QUERY_KEYS = new Set([
    'token', 'access_token', 'id_token', 'session', 'bearer', 'secret',
    'key', 'authorization', 'reaction_intent', 'intent_token', 'email', 'ssn', 'auth'
  ]);
  const READER_PARAM_RULES = {
    foundup: /^classaction$/,
    fractal: /^1$/,
    admission: /^resume$/,
    ca_doc: /^TILE-DOC-\d+$/,
    ca_case: /^CUBE-CA-\d+$/,
    ca_rev: /^(?:sha256:[a-f0-9]{64}|[\w:-]{1,96})$/,
    ca_sec: /^[\w:-]{1,96}$/,
    ca_scroll: /^\d{1,8}$/,
    ca_view: /^videos$/
  };

  let memberToken = null;
  let pending = null;

  function isMember() {
    if (typeof memberToken !== 'function') return false;
    if (typeof window !== 'undefined' && window.Clerk) {
      return Boolean(
        window.Clerk.session &&
        typeof window.Clerk.session.getToken === 'function'
      );
    }
    return true;
  }

  function admit(getToken) {
    memberToken = typeof getToken === 'function' ? getToken : null;
    return isMember();
  }

  function revoke() {
    memberToken = null;
    pending = null;
  }

  async function request(path, options = {}, member = false) {
    const headers = { Accept: 'application/json' };
    if (options.body) headers['Content-Type'] = 'application/json';
    if (member) {
      if (!isMember()) throw new Error('Membership could not be verified.');
      const token = await memberToken();
      if (typeof token !== 'string' || !token) {
        throw new Error('Membership could not be verified.');
      }
      headers.Authorization = 'Bearer ' + token;
    }
    const fetchOpts = {
      ...options,
      headers,
      cache: 'no-store',
      credentials: member ? 'same-origin' : 'omit'
    };
    if (!fetchOpts.signal && typeof AbortSignal !== 'undefined' && typeof AbortSignal.timeout === 'function') {
      fetchOpts.signal = AbortSignal.timeout(12000);
    }
    const response = await fetch(API + path, fetchOpts);
    if (!response.ok || !/^application\/json\b/i.test(response.headers?.get('Content-Type') || '')) {
      throw new Error('The ClassAction reaction service is unavailable.');
    }
    return response.json();
  }

  function readerReturn(url) {
    if (typeof url !== 'string' || !url || url.length > 1024 || url !== url.trim()) return null;
    if (/[\\\u0000-\u001f\u007f]/.test(url)) return null;
    try {
      const origin = typeof location !== 'undefined' && location.origin ? location.origin : 'https://play.foundups.com';
      const target = new URL(url, origin);
      if (target.origin !== origin || target.username || target.password) return null;
      const params = target.searchParams;
      for (const [key] of params) {
        if (FORBIDDEN_QUERY_KEYS.has(key.toLowerCase())) return null;
      }
      const isMemberReader = target.pathname === '/member/' && params.get('foundup') === 'classaction';
      const isClassActionRoute =
        /^\/f\/classaction(?:\/app)?\/?$/.test(target.pathname) ||
        /^\/classaction(?:\/(?:[A-Za-z0-9_-]+|index\.html))*\/?$/.test(target.pathname);
      if (!isMemberReader && !isClassActionRoute) return null;
      if (isMemberReader) {
        for (const [key, value] of params) {
          if (!Object.prototype.hasOwnProperty.call(READER_PARAM_RULES, key) ||
              !READER_PARAM_RULES[key].test(value) ||
              params.getAll(key).length !== 1) {
            return null;
          }
        }
        const doc = params.get('ca_doc');
        const caCase = params.get('ca_case');
        if (target.hash) {
          const validHashes = ['#tile:tile:foundup:classaction'];
          if (doc) validHashes.push('#tile:tile:classaction:' + doc);
          if (caCase) validHashes.push('#tile:tile:classaction:' + caCase);
          if (!validHashes.includes(target.hash)) return null;
        }
      } else if (params.size > 0 || target.hash) {
        return null;
      }
      return target;
    } catch (_err) {
      return null;
    }
  }

  function rememberReader(url) {
    const target = readerReturn(url);
    if (!target) return false;
    try {
      sessionStorage.setItem(RETURN_KEY, JSON.stringify({ url: target.href, at: Date.now() }));
      return true;
    } catch (_err) {
      return false;
    }
  }

  function signInFromReader(returnTo) {
    const target = readerReturn(returnTo);
    if (!target) return false;
    try {
      window.mallStateRestore?.save?.();
    } catch (_err) { /* Optional state save never blocks sign-in route. */ }
    rememberReader(target.href);
    const dest = window.mallVideoProjection?.signInUrl?.(window.location) || '/?signin=required';
    location.assign(dest);
    return true;
  }

  function takeReaderReturn() {
    try {
      const raw = sessionStorage.getItem(RETURN_KEY);
      sessionStorage.removeItem(RETURN_KEY);
      if (!raw) return null;
      const record = JSON.parse(raw);
      if (!record || !Number.isFinite(record.at) || Date.now() < record.at || Date.now() - record.at > 30 * 60 * 1000) {
        return null;
      }
      return readerReturn(record.url)?.href || null;
    } catch (_err) {
      return null;
    }
  }

  async function reactions(scope, signal, offset = 0) {
    const cleanScope = scope || {};
    const member = isMember();
    const query = new URLSearchParams({
      viewer_role: member ? 'member' : 'guest',
      guest_consent: 'true',
      offset: String(offset),
      limit: '60'
    });
    if (!cleanScope.docId && !cleanScope.caseId) query.set('foundup_id', 'classaction');
    if (cleanScope.caseId) query.set('case_id', cleanScope.caseId);
    if (cleanScope.docId) query.set('doc_id', cleanScope.docId);
    if (cleanScope.editionRevision) query.set('edition_revision', cleanScope.editionRevision);
    const data = await request('?' + query.toString(), signal ? { signal } : {}, member);
    if (!Array.isArray(data.items) || !Number.isSafeInteger(data.total_eligible)) {
      throw new Error('Invalid reaction list.');
    }
    return data;
  }

  function status(message) {
    if (typeof document === 'undefined') return;
    let note = document.getElementById('classActionPostStatus');
    if (!note) {
      note = document.createElement('p');
      note.id = 'classActionPostStatus';
      note.setAttribute('role', 'status');
      document.getElementById('mallTileField')?.before(note);
    }
    note.textContent = message;
  }

  function generateTabCorrelationId() {
    if (typeof crypto !== 'undefined') {
      if (typeof crypto.randomUUID === 'function') {
        return 'tab_' + crypto.randomUUID().replace(/-/g, '');
      }
      if (typeof crypto.getRandomValues === 'function') {
        const bytes = new Uint8Array(16);
        crypto.getRandomValues(bytes);
        return 'tab_' + Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('');
      }
    }
    throw new Error('Secure random source unavailable.');
  }

  function buildAutoPostUrl(tabId, validatedReturnTo) {
    const camera = new URL(AUTOPOST_ORIGIN + '/');
    camera.searchParams.set('reaction_intent', tabId);
    camera.searchParams.set('return_to', validatedReturnTo);
    camera.searchParams.set('max_duration_sec', '60');
    camera.searchParams.set('privacy', 'unlisted');
    return camera.href;
  }

  function startCapture(current, handoff) {
    const scope = current || {};
    const safeReturn = handoff && readerReturn(handoff.returnTo);
    if (!scope.docId || !isMember() || !safeReturn) return null;
    if (pending && pending.popup && !pending.popup.closed) {
      pending.popup.focus?.();
      return pending;
    }
    const tabId = generateTabCorrelationId();
    const popup = window.open('about:blank', '_blank');
    if (!popup) {
      status('Allow the camera window to open, then select Record Video again.');
      return null;
    }
    const session = { popup, intentId: tabId };
    pending = session;
    try {
      if (popup.document) {
        popup.document.title = 'ClassAction';
        if (popup.document.body) {
          popup.document.body.textContent = 'Checking access to record a reaction…';
        }
      }
    } catch (_err) { /* Cross-origin handle guard. */ }

    session.intent = request('/intent', {
      method: 'POST',
      body: JSON.stringify({
        doc_id: scope.docId,
        case_id: scope.caseId || null,
        edition_revision: scope.editionRevision || null,
        section_anchor: scope.sectionAnchor || null,
        scroll_offset: Number.isFinite(Number(handoff.scrollOffset)) ? Math.max(0, Math.round(Number(handoff.scrollOffset))) : 0,
        return_to: safeReturn.href
      })
    }, true).then(result => {
      if (!result || typeof result.intent_token !== 'string' || !result.intent_token ||
          !Number.isFinite(result.expires_at_epoch) || Date.now() >= result.expires_at_epoch * 1000 ||
          result.return_to !== safeReturn.href) {
        throw new Error('Invalid capture intent.');
      }
      if (pending !== session || popup.closed) throw new Error('Capture canceled.');
      const destUrl = buildAutoPostUrl(session.intentId, result.return_to);
      if (popup.location && typeof popup.location.replace === 'function') {
        popup.location.replace(destUrl);
      } else {
        popup.location = destUrl;
      }
      return result;
    }).catch(() => {
      try { if (!popup.closed) popup.close(); } catch (_err) {}
      if (pending === session) pending = null;
      status('Recording is unavailable because the member posting service could not confirm this document.');
      return null;
    });
    return session;
  }

  function isValidAttachPayload(p) {
    return Boolean(
      p && typeof p === 'object' && !Array.isArray(p) &&
      ['PUBLIC_APPROVED', 'MEMBER_ONLY'].includes(p.audience) &&
      p.link_reshare_consent === true &&
      p.privacy_status === 'unlisted' &&
      p.public_playlist === false &&
      p.segment_count === 1 &&
      p.embeddable === true &&
      Number.isSafeInteger(p.duration_ms) && p.duration_ms > 0 && p.duration_ms <= 60000 &&
      p.guest_viewing_consent === (p.audience === 'PUBLIC_APPROVED') &&
      typeof p.video_id === 'string' && /^[A-Za-z0-9_-]{11}$/.test(p.video_id) &&
      typeof p.idempotency_key === 'string' && p.idempotency_key.length >= 1 && p.idempotency_key.length <= 200
    );
  }

  async function handleAutoPostMessage(event) {
    const session = pending;
    const message = event?.data;
    if (!session || !session.popup || session.popup.closed ||
        event.origin !== AUTOPOST_ORIGIN || event.source !== session.popup ||
        !message || typeof message !== 'object' || message.channel !== CHANNEL ||
        !['ready', 'attach'].includes(message.type) ||
        !/^[a-zA-Z0-9_-]{8,128}$/.test(message.requestId || '')) {
      return;
    }
    let intent = null;
    try {
      intent = await session.intent;
    } catch (_err) {
      intent = null;
    }
    if (!intent || pending !== session ||
        typeof message.intentId !== 'string' ||
        !/^[A-Za-z0-9_-]{8,128}$/.test(message.intentId) ||
        message.intentId.startsWith('ca_ri_') ||
        message.intentId !== session.intentId ||
        Date.now() >= intent.expires_at_epoch * 1000) {
      return;
    }
    const reply = {
      channel: CHANNEL,
      type: 'result',
      requestId: message.requestId,
      intentId: session.intentId,
      ok: false
    };
    try {
      if (message.type === 'attach') {
        const p = message.payload;
        if (!isValidAttachPayload(p)) throw new Error('Invalid attach payload.');
        const result = await request('/attach', {
          method: 'POST',
          body: JSON.stringify({
            idempotency_key: p.idempotency_key,
            video_id: p.video_id,
            duration_ms: p.duration_ms,
            segment_count: 1,
            privacy_status: 'unlisted',
            public_playlist: false,
            embeddable: true,
            link_reshare_consent: true,
            guest_viewing_consent: p.guest_viewing_consent === true,
            audience: p.audience,
            title: typeof p.title === 'string' ? p.title : '',
            intent_token: intent.intent_token
          })
        }, true);
        if (!result || !result.reaction_id) throw new Error('Missing reaction acknowledgment.');
        reply.reaction_id = result.reaction_id;
        status('Your video was attached to this edition and is awaiting review.');
      }
      reply.ok = true;
    } catch (_err) {
      status('The reaction has not been confirmed. Check the camera for the available retry.');
    }
    if (pending === session && session.popup && !session.popup.closed) {
      session.popup.postMessage(reply, AUTOPOST_ORIGIN);
    }
    if (message.type === 'attach' && reply.ok && pending === session) {
      pending = null;
    }
  }

  if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
    window.addEventListener('message', handleAutoPostMessage);
    window.addEventListener('pagehide', revoke);
  }

  const bridgeApi = {
    AUTOPOST_ORIGIN,
    admit,
    revoke,
    isMember,
    reactions,
    startCapture,
    signInFromReader,
    takeReaderReturn,
    readerReturn
  };

  if (typeof window !== 'undefined') {
    window.classActionResearch = bridgeApi;
  }
})();
