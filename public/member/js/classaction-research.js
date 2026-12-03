/* The public reader and the admitted member use the same tile field. Only the
 * admitted Mall window may issue an intent or attach a reviewed camera result. */
(function () {
  'use strict';
  const API = '/pfmall/classaction/reactions';
  const CAMERA = location.hostname === 'foundupscom--classaction-fractal-preview-rmd9l10a.web.app'
    ? 'https://foundupscom--classaction-camera-preview-6090pipy.web.app'
    : 'https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app';
  const CHANNEL = 'classaction.autopost.v1';
  const RETURN_KEY = 'classaction_reader_return_v1';
  let memberToken = null;
  let pending = null;

  async function request(path, options = {}, member = false) {
    const headers = { Accept: 'application/json' };
    if (options.body) headers['Content-Type'] = 'application/json';
    if (member) {
      const token = await memberToken?.();
      if (!token) throw new Error('Membership could not be verified.');
      headers.Authorization = 'Bearer ' + token;
    }
    const response = await fetch(API + path, { signal: AbortSignal.timeout(12000),
      ...options, headers, cache: 'no-store', credentials: 'same-origin' });
    if (!response.ok || !/^application\/json\b/i.test(response.headers.get('Content-Type') || '')) {
      throw new Error('The ClassAction reaction service is unavailable.');
    }
    return response.json();
  }

  function readerReturn(url) {
    try {
      const target = new URL(url, location.origin);
      const params = target.searchParams;
      const doc = params.get('ca_doc');
      const fields = { foundup: /^classaction$/, fractal: /^1$/, ca_doc: /^TILE-DOC-\d+$/,
        ca_case: /^CUBE-CA-\d+$/, ca_rev: /^sha256:[a-f0-9]{64}$/, ca_sec: /^[\w-]{1,96}$/, ca_scroll: /^\d{1,8}$/ };
      if (target.origin !== location.origin || target.username || target.password || target.pathname !== '/member/' ||
          params.get('foundup') !== 'classaction' || params.get('fractal') !== '1' || !doc ||
          target.hash !== '#tile:tile:classaction:' + doc) return null;
      for (const [key, value] of params) {
        if (!Object.hasOwn(fields, key) || !fields[key].test(value) || params.getAll(key).length !== 1) return null;
      }
      return target;
    } catch {}
    return null;
  }

  function rememberReader(url) {
    const target = readerReturn(url);
    if (target) sessionStorage.setItem(RETURN_KEY, JSON.stringify({ url: target.href, at: Date.now() }));
  }

  async function signInFromReader(url) {
    if (!readerReturn(url)) return;
    if (location.hostname === 'foundupscom--classaction-fractal-preview-rmd9l10a.web.app') {
      try {
        const response = await fetch('/pfmall/classaction/capabilities', {
          headers: { Accept: 'application/json' }, cache: 'no-store', credentials: 'omit', signal: AbortSignal.timeout(6000)
        });
        if (!response.ok || !/^application\/json\b/i.test(response.headers.get('Content-Type') || '') ||
            (await response.json()).member_actions_available !== true) throw new Error();
      } catch {
        status('Member sign-in is unavailable on this preview. You can keep reading the cases and documents.');
        return;
      }
    }
    rememberReader(url);
    location.assign('/?signin=required');
  }

  function takeReaderReturn() {
    try {
      const record = JSON.parse(sessionStorage.getItem(RETURN_KEY));
      sessionStorage.removeItem(RETURN_KEY);
      if (!record || Date.now() < record.at || Date.now() - record.at > 30 * 60 * 1000) return null;
      return readerReturn(record.url)?.href || null;
    } catch { return null; }
  }

  async function reactions(scope, signal, offset = 0) {
    const query = new URLSearchParams({ viewer_role: memberToken ? 'member' : 'guest', guest_consent: 'true',
      offset: String(offset), limit: '60' });
    if (!scope.docId && !scope.caseId) query.set('foundup_id', 'classaction');
    if (scope.caseId) query.set('case_id', scope.caseId);
    if (scope.docId) query.set('doc_id', scope.docId);
    if (scope.editionRevision) query.set('edition_revision', scope.editionRevision);
    const data = await request('?' + query, { signal }, !!memberToken);
    if (!Array.isArray(data.items) || !Number.isSafeInteger(data.total_eligible)) throw new Error('Invalid reaction list.');
    return data;
  }

  function status(message) {
    let note = document.getElementById('classActionPostStatus');
    if (!note) {
      note = document.createElement('p');
      note.id = 'classActionPostStatus';
      note.setAttribute('role', 'status');
      document.getElementById('mallTileField')?.before(note);
    }
    note.textContent = message;
  }

  function startCapture(scope, handoff) {
    if (!scope.docId || !memberToken || !readerReturn(handoff.returnTo)) return;
    if (pending && !pending.popup.closed) { pending.popup.focus(); return; }
    const intentId = crypto.randomUUID();
    const camera = new URL(CAMERA);
    camera.searchParams.set('reaction_intent', intentId);
    camera.searchParams.set('return_to', handoff.returnTo);
    camera.searchParams.set('max_duration_sec', '60');
    camera.searchParams.set('privacy', 'unlisted');
    const popup = window.open('about:blank', '_blank');
    if (!popup) { status('Allow the camera window to open, then select React again.'); return; }
    const session = { popup, intentId };
    pending = session;
    popup.document.title = 'ClassAction';
    popup.document.body.textContent = 'Checking access to record a reaction…';
    session.intent = request('/intent', { method: 'POST', body: JSON.stringify({
      doc_id: scope.docId, case_id: scope.caseId, edition_revision: scope.editionRevision,
      section_anchor: scope.sectionAnchor, scroll_offset: handoff.scrollOffset, return_to: handoff.returnTo
    }) }, true).then(result => {
      if (typeof result.intent_token !== 'string' || !result.intent_token ||
          !Number.isFinite(result.expires_at_epoch) || result.return_to !== handoff.returnTo) throw new Error();
      if (pending !== session || popup.closed) throw new Error();
      popup.location.replace(camera.href);
      return result;
    }).catch(() => {
      if (!popup.closed) popup.close();
      if (pending === session) pending = null;
      status('Recording is unavailable because the member posting service could not confirm this document.');
      return null;
    });
  }

  window.addEventListener('message', async event => {
    const session = pending;
    const message = event.data;
    if (!session || session.popup.closed || event.origin !== CAMERA || event.source !== session.popup ||
        !message || message.channel !== CHANNEL || message.intentId !== session.intentId ||
        !['ready', 'attach'].includes(message.type) || !/^[a-zA-Z0-9_-]{8,128}$/.test(message.requestId || '')) return;
    const reply = { channel: CHANNEL, type: 'result', requestId: message.requestId, intentId: session.intentId, ok: false };
    try {
      const intent = await session.intent;
      if (pending !== session || !intent || Date.now() >= intent.expires_at_epoch * 1000) throw new Error();
      if (message.type === 'attach') {
        const p = message.payload;
        if (!p || !['PUBLIC_APPROVED', 'MEMBER_ONLY'].includes(p.audience) || p.link_reshare_consent !== true ||
            p.privacy_status !== 'unlisted' || p.public_playlist !== false || p.segment_count !== 1 ||
            p.embeddable !== true || !Number.isSafeInteger(p.duration_ms) || p.duration_ms <= 0 || p.duration_ms > 60000 ||
            p.guest_viewing_consent !== (p.audience === 'PUBLIC_APPROVED')) throw new Error();
        const result = await request('/attach', { method: 'POST', body: JSON.stringify({
          idempotency_key: p.idempotency_key, video_id: p.video_id, duration_ms: p.duration_ms,
          segment_count: 1, privacy_status: 'unlisted', public_playlist: false, embeddable: p.embeddable === true,
          link_reshare_consent: true, guest_viewing_consent: p.guest_viewing_consent === true,
          audience: p.audience, title: p.title, intent_token: intent.intent_token
        }) }, true);
        if (!result.reaction_id) throw new Error();
        reply.reaction_id = result.reaction_id;
        status('Your video was attached to this edition and is awaiting review.');
      }
      reply.ok = true;
    } catch { status('The reaction has not been confirmed. Check the camera for the available retry.'); }
    if (pending === session && !session.popup.closed) session.popup.postMessage(reply, CAMERA);
  });

  window.classActionResearch = { reactions, startCapture, signInFromReader, takeReaderReturn,
    admit(getToken) { memberToken = getToken; },
    isMember() { return typeof memberToken === 'function'; }
  };
  window.addEventListener('pagehide', () => { memberToken = null; pending = null; });
})();
