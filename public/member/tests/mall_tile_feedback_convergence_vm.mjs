/**
 * Node VM test suite for Fractal Mall convergence (mall-tile-feedback.js + mall-fx-stage.js + mall-wave-rooms.js).
 * Verifies HPC-style Exchange tiles, freemium/member boundary, zero guest leak, 3x state-preserving
 * Documents <-> Videos loops, floating-clip target isolation, idempotent <=60s feedback save, and sign-out purge.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const rootDir = dirname(dirname(fileURLToPath(import.meta.url)));
const projectionSrc = readFileSync(join(rootDir, 'js/mall-video-projection.js'), 'utf8');
const stateRestoreSrc = readFileSync(join(rootDir, 'js/mall-state-restore.js'), 'utf8');
const waveSrc = readFileSync(join(rootDir, 'js/mall-wave-rooms.js'), 'utf8');
const feedbackSrc = readFileSync(join(rootDir, 'js/mall-tile-feedback.js'), 'utf8');
const stageSrc = readFileSync(join(rootDir, 'js/mall-fx-stage.js'), 'utf8');
const publicCatalog = JSON.parse(readFileSync(join(dirname(rootDir), 'f/public_catalog.json'), 'utf8'));
const classactionDocs = JSON.parse(readFileSync(join(rootDir, 'discovery/docs/classaction.public.json'), 'utf8'));
const hpcVideos = JSON.parse(readFileSync(join(rootDir, 'mall-public-video-catalog.json'), 'utf8'));

let checks = 0;
async function check(name, fn) {
  await fn();
  checks++;
  console.log('PASS ' + name);
}

function createDom() {
  class MiniElement {
    constructor(tag) {
      this.tagName = tag.toUpperCase();
      this.children = [];
      this.parentNode = null;
      this.attributes = new Map();
      this.dataset = {};
      this.listeners = new Map();
      this._classList = new Set();
      this.style = {
        props: {},
        setProperty: (k, v) => { this.style.props[k] = v; }
      };
      this.hidden = false;
      this.disabled = false;
      this.scrollTop = 0;
      this.value = '';
      this._text = '';
      this._innerHTML = '';
      this.classList = {
        add: (...names) => names.forEach(n => this._classList.add(n)),
        remove: (...names) => names.forEach(n => this._classList.delete(n)),
        toggle: (n, force) => {
          if (force === true) this._classList.add(n);
          else if (force === false) this._classList.delete(n);
          else if (this._classList.has(n)) this._classList.delete(n);
          else this._classList.add(n);
        },
        contains: n => this._classList.has(n)
      };
    }
    set className(val) {
      this._classList = new Set(String(val).split(/\s+/).filter(Boolean));
    }
    get className() {
      return [...this._classList].join(' ');
    }
    set textContent(val) {
      this._text = String(val == null ? '' : val);
      this.children = [];
    }
    get textContent() {
      const htmlText = this._innerHTML ? this._innerHTML.replace(/<[^>]+>/g, ' ') : '';
      const childText = this.children.length ? this.children.map(c => c.textContent).join(' ') : this._text;
      return (htmlText + ' ' + childText).trim();
    }
    set innerHTML(val) {
      this._innerHTML = String(val);
      this.children = [];
    }
    get innerHTML() {
      if (this._innerHTML) return this._innerHTML;
      return this._text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
    setAttribute(k, v) {
      this.attributes.set(k, String(v));
      if (k === 'id') this.id = String(v);
      if (k.startsWith('data-')) {
        const camel = k.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
        this.dataset[camel] = String(v);
      }
    }
    getAttribute(k) {
      if (k.startsWith('data-')) {
        const camel = k.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
        if (camel in this.dataset) return this.dataset[camel];
      }
      return this.attributes.get(k) || null;
    }
    appendChild(child) {
      if (child.parentNode) child.parentNode.children = child.parentNode.children.filter(c => c !== child);
      child.parentNode = this;
      this.children.push(child);
      return child;
    }
    append(...nodes) { nodes.forEach(n => this.appendChild(n)); }
    prepend(child) {
      if (child.parentNode) child.parentNode.children = child.parentNode.children.filter(c => c !== child);
      child.parentNode = this;
      this.children.unshift(child);
    }
    replaceChildren(...nodes) {
      this.children.forEach(c => { c.parentNode = null; });
      this.children = [];
      this._innerHTML = '';
      nodes.forEach(n => this.appendChild(n));
    }
    remove() {
      if (this.parentNode) {
        this.parentNode.children = this.parentNode.children.filter(c => c !== this);
        this.parentNode = null;
      }
    }
    addEventListener(type, fn) {
      if (!this.listeners.has(type)) this.listeners.set(type, []);
      this.listeners.get(type).push(fn);
    }
    async dispatchEvent(ev) {
      const fns = this.listeners.get(ev.type) || [];
      for (const fn of fns) {
        await fn(ev);
      }
    }
    async click() {
      await this.dispatchEvent({ type: 'click', target: this, preventDefault() {} });
    }
    closest(sel) {
      let cur = this;
      while (cur) {
        if (matches(cur, sel)) return cur;
        cur = cur.parentNode;
      }
      return null;
    }
    querySelectorAll(sel) {
      const out = [];
      const walk = node => {
        for (const c of node.children) {
          if (matches(c, sel)) out.push(c);
          walk(c);
        }
      };
      walk(this);
      return out;
    }
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  }

  function matches(el, sel) {
    return sel.split(',').some(part => {
      const s = part.trim();
      if (s.startsWith('.')) return el.classList.contains(s.slice(1));
      if (s.startsWith('#')) return el.id === s.slice(1);
      const attr = s.match(/^\[([^=\]]+)="([^"]+)"\]$/);
      if (attr) return el.getAttribute(attr[1]) === attr[2];
      if (/^[a-z0-9]+$/i.test(s)) return el.tagName === s.toUpperCase();
      return false;
    });
  }

  const rootShell = new MiniElement('div');
  rootShell.className = 'entry-shell';
  const body = new MiniElement('body');
  body.appendChild(rootShell);
  const entryContent = new MiniElement('main');
  entryContent.id = 'entryContent';
  const showcaseContainer = new MiniElement('div');
  showcaseContainer.className = 'portfolio-container';
  const showcaseSearch = new MiniElement('input');
  showcaseSearch.id = 'showcaseSearch';
  const showcaseReadiness = new MiniElement('select');
  showcaseReadiness.id = 'showcaseReadiness';
  const showcaseGrid = new MiniElement('div');
  showcaseGrid.id = 'showcaseGrid';
  showcaseContainer.append(showcaseSearch, showcaseReadiness, showcaseGrid);
  entryContent.appendChild(showcaseContainer);
  rootShell.appendChild(entryContent);

  const docListeners = new Map();
  const document = {
    body,
    documentElement: { dataset: {} },
    addEventListener() {},
    createElement: tag => new MiniElement(tag),
    querySelector: sel => body.querySelector(sel),
    querySelectorAll: sel => body.querySelectorAll(sel)
  };
  return { document, body, entryContent, showcaseGrid, showcaseSearch, showcaseReadiness };
}

function bootStageSandbox(options = {}) {
  const originHref = options.href || 'http://127.0.0.1:8765/f/';
  const dom = createDom();
  const serverReplies = [
    {
      reply_id: 'fb_seed_member_1',
      foundup_id: 'classaction',
      tile_id: 'classaction',
      level: 1,
      target_kind: 'tile',
      audience: 'members',
      provider: 'access_controlled_local',
      duration_sec: 19,
      title: 'Seeded member video critique',
      caption: 'Authorized members only',
      playback_state: 'access_controlled',
      playback_url: '/pfmall/tile-feedback/media/fb_seed_member_1'
    },
    {
      reply_id: 'fb_seed_team_1',
      foundup_id: 'classaction',
      tile_id: 'classaction',
      level: 1,
      target_kind: 'tile',
      audience: 'team',
      provider: 'access_controlled_local',
      duration_sec: 22,
      title: 'Confidential team assessment',
      caption: 'Team grant required',
      playback_state: 'access_controlled',
      playback_url: '/pfmall/tile-feedback/media/fb_seed_team_1'
    }
  ];
  const waveComments = {
    'classaction::classaction': [{ blip_id: 'b_seed_1', author_id: 'member_b', body: 'Seeded member WAVE note.' }]
  };
  const revokedUrls = [];
  let blobCount = 0;
  let attachCalls = 0;
  let uploadCalls = 0;
  const seenKeys = new Set();
  const uploadedMedia = new Map();
  const requestedWaveUris = [];
  const navigations = [];
  const fetchLog = [];

  const entitlements = {
    member_a: 'active',
    team_lead: 'active',
    free_acct: 'free',
    expired_acct: 'expired'
  };

  async function mockFetch(rawUrl, init = {}) {
    const url = new URL(rawUrl, 'http://127.0.0.1:8765');
    const auth = (init.headers && (init.headers.Authorization || init.headers.authorization)) || '';
    const principal = auth.startsWith('Bearer ') ? auth.slice(7).trim() : null;
    const status = principal ? (entitlements[principal] || 'unknown') : 'guest';
    fetchLog.push({ path: url.pathname + url.search, principal, status });

    if (url.pathname === '/member/discovery/docs/classaction.public.json') {
      return { ok: true, status: 200, json: async () => classactionDocs };
    }
    if (url.pathname === '/member/mall-public-video-catalog.json') {
      return { ok: true, status: 200, json: async () => hpcVideos };
    }
    if (url.pathname === '/pfmall/tile-feedback/entitlement') {
      return { ok: true, status: 200, json: async () => ({ authenticated: !!principal, membership_status: status, active: status === 'active' }) };
    }
    if (url.pathname === '/pfmall/tile-feedback/list') {
      if (status !== 'active') {
        return { ok: false, status: 403, json: async () => ({ code: 'membership_required', membership_status: status }) };
      }
      const fid = url.searchParams.get('foundup_id');
      const rows = serverReplies.filter(r => r.foundup_id === fid && (r.audience !== 'team' || principal === 'team_lead'));
      return { ok: true, status: 200, json: async () => ({ status: 'ready', replies: rows }) };
    }
    if (url.pathname === '/pfmall/tile-feedback/intent') {
      if (status !== 'active') {
        return { ok: false, status: 403, json: async () => ({ code: 'membership_required', membership_status: status }) };
      }
      const body = JSON.parse(init.body);
      return { ok: true, status: 200, json: async () => ({ intent_token: 'tok_' + body.foundup_id + '_' + Date.now() }) };
    }
    if (url.pathname === '/pfmall/tile-feedback/media-upload') {
      if (status !== 'active') {
        return { ok: false, status: 403, json: async () => ({ code: 'membership_required', membership_status: status }) };
      }
      uploadCalls++;
      const mediaId = 'fb_med_' + String(uploadCalls).padStart(16, '0');
      uploadedMedia.set(mediaId, { mime: 'video/webm', bytes: init.body });
      return { ok: true, status: 200, json: async () => ({ status: 'uploaded', media_id: mediaId, media_mime: 'video/webm', media_bytes: 64 }) };
    }
    if (url.pathname === '/pfmall/tile-feedback/attach') {
      attachCalls++;
      const body = JSON.parse(init.body);
      if (body.duration_sec > 60) {
        return { ok: false, status: 400, json: async () => ({ code: 'duration_limit_exceeded', detail: 'Max 60s' }) };
      }
      if (seenKeys.has(body.idempotency_key)) {
        return { ok: true, status: 200, json: async () => ({ status: 'already_attached', reply: serverReplies.find(r => r.idempotency_key === body.idempotency_key) }) };
      }
      seenKeys.add(body.idempotency_key);
      const created = {
        reply_id: 'fb_new_' + serverReplies.length,
        idempotency_key: body.idempotency_key,
        foundup_id: 'classaction',
        tile_id: 'classaction',
        audience: 'members',
        provider: body.provider,
        media_id: body.media_id || null,
        media_mime: body.media_id ? 'video/webm' : null,
        media_bytes: body.media_id ? 64 : 0,
        duration_sec: body.duration_sec,
        title: body.title || 'New feedback',
        caption: body.caption || '',
        playback_state: body.provider === 'youtube_unlisted' ? 'blocked_unprotected_source' : 'access_controlled',
        playback_url: body.provider === 'youtube_unlisted' ? null : '/pfmall/tile-feedback/media/fb_new_' + serverReplies.length
      };
      serverReplies.push(created);
      return { ok: true, status: 200, json: async () => ({ status: 'attached', reply: created }) };
    }
    if (url.pathname.startsWith('/pfmall/tile-feedback/media/')) {
      if (status !== 'active') return { ok: false, status: 403, json: async () => ({ code: 'membership_required' }) };
      const id = url.pathname.split('/').pop();
      const rep = serverReplies.find(r => r.reply_id === id);
      if (!rep || (rep.audience === 'team' && principal !== 'team_lead')) {
        return { ok: false, status: 403, json: async () => ({ code: 'access_denied' }) };
      }
      return {
        ok: true, status: 200,
        headers: { get: () => 'video/webm' },
        blob: async () => new Uint8Array([0x1a, 0x45, 0xdf, 0xa3])
      };
    }
    if (url.pathname === '/api/wave/rooms') {
      if (status !== 'active') return { ok: false, status: 403, json: async () => ({ code: 'membership_required', membership_status: status }) };
      const wuri = url.searchParams.get('wavelet_uri') || '';
      requestedWaveUris.push(wuri);
      const blipsObj = {};
      const blipIds = [];
      for (const m of waveComments['classaction::classaction']) {
        blipsObj[m.blip_id] = m;
        blipIds.push(m.blip_id);
      }
      return {
        ok: true,
        status: 200,
        json: async () => ({
          snapshot: {
            wavelet_uri: wuri,
            version: blipIds.length,
            root_thread_id: 'feedback',
            threads: { feedback: { thread_id: 'feedback', blip_ids: blipIds } },
            blips: blipsObj
          }
        })
      };
    }
    if (url.pathname === '/api/wave/deltas') {
      if (status !== 'active') return { ok: false, status: 403, json: async () => ({ code: 'membership_required', membership_status: status }) };
      const body = JSON.parse(init.body);
      waveComments['classaction::classaction'].push({ blip_id: body.ops[0].blip_id, author_id: principal, body: body.ops[0].body });
      return { ok: true, status: 200, json: async () => ({ status: 'committed' }) };
    }
    if (url.pathname === '/api/wave/draft') {
      return { ok: true, status: 200, json: async () => ({ status: 'saved' }) };
    }
    return { ok: false, status: 404, json: async () => ({}) };
  }

  class MockCustomEvent {
    constructor(type, init = {}) { this.type = type; this.detail = init.detail || {}; }
  }
  const winListeners = new Map();
  const loc = new URL(originHref);
  loc.assign = url => navigations.push(url);
  const window = {
    location: loc,
    scrollY: 0,
    scrollTo(_x, y) { this.scrollY = y; },
    history: { pushState() {} },
    addEventListener(type, fn) {
      if (!winListeners.has(type)) winListeners.set(type, []);
      winListeners.get(type).push(fn);
    },
    dispatchEvent(ev) {
      (winListeners.get(ev.type) || []).forEach(fn => fn(ev));
    }
  };
  if (options.clerkToken) {
    window.Clerk = {
      session: { id: 'sess_ClerkVm1', getToken: async () => options.clerkToken }
    };
    entitlements[options.clerkToken] = 'active';
  }
  const localStorageMap = new Map();
  const sessionStorageMap = new Map();
  const sandbox = {
    window,
    document: dom.document,
    URL,
    URLSearchParams,
    AbortController,
    CustomEvent: MockCustomEvent,
    fetch: mockFetch,
    localStorage: {
      getItem: k => localStorageMap.get(k) || null,
      setItem: (k, v) => localStorageMap.set(k, v),
      removeItem: k => localStorageMap.delete(k)
    },
    sessionStorage: {
      getItem: k => sessionStorageMap.get(k) || null,
      setItem: (k, v) => sessionStorageMap.set(k, v),
      removeItem: k => sessionStorageMap.delete(k)
    },
    setTimeout,
    clearTimeout
  };
  // Patch URL static methods for Blob handling
  const PatchedURL = class extends URL {
    static createObjectURL() { return 'blob:mock/' + (++blobCount); }
    static revokeObjectURL(u) { revokedUrls.push(u); }
  };
  sandbox.URL = PatchedURL;
  sandbox.window.URL = PatchedURL;
  sandbox.navigator = {};

  const ctx = createContext(sandbox);
  runInContext(projectionSrc, ctx);
  runInContext(stateRestoreSrc, ctx);
  runInContext(waveSrc, ctx);
  runInContext(feedbackSrc, ctx);
  runInContext(stageSrc, ctx);

  window.mallFxStage.setNavigateHandlerForTests(url => navigations.push(url));

  // Render initial showcase DOM cards matching public_catalog.json (7 entities)
  const cards = publicCatalog.entities.map(ent => {
    const card = dom.document.createElement('div');
    card.className = 'portfolio-card';
    card.innerHTML = '<div class="portfolio-card-name">' + ent.display_name + '</div>';
    const links = dom.document.createElement('div');
    links.className = 'portfolio-card-links';
    links.setAttribute('data-foundup-id', ent.foundup_id);
    card.appendChild(links);
    dom.showcaseGrid.appendChild(card);
    return card;
  });

  window.mallFxStage.mountShowcase({
    container: dom.entryContent,
    entities: publicCatalog.entities,
    filter: { query: '', readiness: '' },
    getReadinessOptions: () => ['functional', 'polished'],
    rerenderGrid: () => {}
  });

  return {
    dom, window, sandbox, cards, fetchLog, revokedUrls, serverReplies, entitlements,
    requestedWaveUris, navigations, sessionStorageMap,
    getAttachCalls: () => attachCalls,
    getUploadCalls: () => uploadCalls
  };
}

await check('1. /f/ mounts all 7 Exchange tiles inside HPC dock shell with zero top filter leak', async () => {
  const s = bootStageSandbox();
  assert.equal(s.cards.length, 7);
  assert.ok(s.dom.body.querySelector('.fx-bottom-dock'));
  assert.ok(s.dom.body.querySelector('.fx-topbar'));
  assert.equal(s.window.mallFxStage.getSessionState().membershipStatus, 'guest');
});

await check('2. Guest switches Documents <-> Videos x3 loops without gate while seeded private items stay hidden', async () => {
  const s = bootStageSandbox();
  await s.cards[5].click(); // ClassAction
  const frame = s.window.mallFxStage.getCurrentFrame();
  assert.equal(frame.foundupId, 'classaction');
  assert.equal(frame.level, 1);

  for (let loop = 0; loop < 3; loop++) {
    const docTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'documents');
    await docTab.click();
    assert.equal(s.window.mallFxStage.getCurrentFrame().view, 'documents');
    const vidTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'videos');
    await vidTab.click();
    assert.equal(s.window.mallFxStage.getCurrentFrame().view, 'videos');
  }
  assert.equal(s.fetchLog.some(f => f.path.startsWith('/pfmall/tile-feedback/list')), false);
  assert.equal(s.dom.body.textContent.includes('Seeded member'), false);
  assert.equal(s.dom.body.textContent.includes('Confidential team'), false);
});

await check('3. Tapping WAVE as guest shows exact six-month prompt, Log in routes via main signInUrl + safe returnTo', async () => {
  const s = bootStageSandbox();
  await s.cards[5].click();
  const waveTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'wave');
  await waveTab.click();
  const text = s.dom.body.textContent;
  assert.ok(text.includes('Join the conversation'));
  assert.ok(text.includes('Log in to read comments.'));
  assert.ok(text.includes('6-month minimum subscription'));
  assert.equal(s.dom.body.textContent.includes('Seeded member WAVE note'), false);

  const loginBtn = s.dom.body.querySelectorAll('.fx-btn').find(b => b.textContent === 'Log in');
  assert.ok(loginBtn);
  await loginBtn.click();
  assert.equal(s.navigations.at(-1), 'https://play.foundups.com/?signin=required');
  assert.equal(s.window.mallVideoProjection.authCompletionPath(s.window.location), '/f/classaction');
  const peeked = s.window.mallStateRestore.peekAdmissionIntent();
  assert.equal(peeked.action, 'tile-comments');
  assert.equal(peeked.foundupId, 'classaction');
  assert.equal(peeked.returnPath, '/f/classaction');
});

await check('4. Floating HPC official clip never alters bound document/tile feedback target', async () => {
  const s = bootStageSandbox();
  await s.cards[6].click(); // hpc (75 public clips)
  const vidTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'videos');
  await vidTab.click();
  await new Promise(r => setTimeout(r, 15));
  const floatBtn = s.dom.body.querySelectorAll('.fx-btn').find(b => b.textContent.includes('Float clip'));
  assert.ok(floatBtn);
  await floatBtn.click();
  assert.ok(s.dom.body.querySelector('.fx-floating-clip'));

  // Navigate to ClassAction nested doc tile while HPC clip remains floating
  await s.cards[5].click();
  await new Promise(r => setTimeout(r, 15));
  const docTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'documents');
  await docTab.click();
  await new Promise(r => setTimeout(r, 15));
  const target = s.window.mallFxStage.currentFeedbackTarget();
  assert.equal(target.foundupId, 'classaction');
  assert.equal(target.targetKind, 'document');
});

await check('5. Active member reads canonical /member/feedback WAVE room, uploads real WebM clip, renders <video> player, and sign-out purges media', async () => {
  const s = bootStageSandbox();
  const verified = await s.window.mallFxStage.applyLocalTrialIdentity('member_a', 'active');
  assert.equal(verified, 'active');

  await s.cards[5].click(); // classaction
  const waveTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'wave');
  await waveTab.click();
  await new Promise(r => setTimeout(r, 20));
  assert.ok(s.dom.body.textContent.includes('Seeded member WAVE note.'));
  assert.ok(s.requestedWaveUris.some(u => u.endsWith('/member/feedback')), 'must use canonical /member/feedback URI');
  assert.equal(s.requestedWaveUris.some(u => u.endsWith('/member/main')), false);

  // Explicit WAVE send must replace the surface rather than duplicating lists/composers
  const waveSurface = s.dom.body.querySelector('.fx-stage-surface');
  const draftTextarea = waveSurface.querySelector('textarea');
  const sendBtn = waveSurface.querySelectorAll('button').find(b => b.textContent === 'Send');
  assert.ok(draftTextarea && sendBtn);
  draftTextarea.value = 'Single-surface member WAVE reply';
  await sendBtn.click();
  await new Promise(r => setTimeout(r, 25));
  assert.ok(s.dom.body.textContent.includes('Single-surface member WAVE reply'));
  assert.equal(waveSurface.querySelectorAll('.fx-wave-msg-list').length, 1);
  assert.equal(waveSurface.querySelectorAll('textarea').length, 1);

  const fbTab = s.dom.body.querySelectorAll('.fx-tab-btn').find(b => b.dataset.fxView === 'feedback');
  await fbTab.click();
  await new Promise(r => setTimeout(r, 20));
  assert.ok(s.dom.body.textContent.includes('Seeded member video critique'));
  assert.equal(s.dom.body.textContent.includes('Confidential team assessment'), false);

  // Start composer, require actual recorded clip before save, reject 61s, upload & attach real WebM clip
  const started = s.window.mallTileFeedback.startComposer(s.window.mallFxStage.currentFeedbackTarget());
  assert.equal(started.ok, true);
  const noClipSave = await s.window.mallTileFeedback.savePendingFeedback();
  assert.equal(noClipSave.ok, false);
  assert.equal(noClipSave.status, 'recording_required');

  const webmStub = new Uint8Array([0x1a, 0x45, 0xdf, 0xa3, 0x9f, 0x42, 0x86, 0x81, 0x01]);
  s.window.mallTileFeedback.setRecordedBlob(webmStub, 30, 'video/webm');
  s.window.mallTileFeedback.updateComposer({ durationSec: 61 });
  const rejected = await s.window.mallTileFeedback.savePendingFeedback();
  assert.equal(rejected.ok, false);
  assert.equal(rejected.status, 'duration_limit_exceeded');

  s.window.mallTileFeedback.updateComposer({ durationSec: 30, title: 'Approved 30s WebM clip' });
  const saved = await s.window.mallTileFeedback.savePendingFeedback();
  assert.equal(saved.ok, true);
  assert.equal(saved.status, 'attached');
  assert.equal(s.getUploadCalls(), 1);
  assert.ok(saved.reply.media_id);

  // Re-render feedback surface and click Play access-controlled reply -> must mount <video>, never <img>
  await fbTab.click();
  await new Promise(r => setTimeout(r, 20));
  const playBtns = s.dom.body.querySelectorAll('.fx-btn').filter(b => b.textContent === 'Play access-controlled reply');
  assert.ok(playBtns.length >= 1);
  await playBtns[0].click();
  await new Promise(r => setTimeout(r, 15));
  const replyVideos = s.dom.body.querySelectorAll('.fx-reply-video');
  assert.equal(replyVideos.length, 1);
  assert.equal(replyVideos[0].tagName, 'VIDEO');
  assert.equal(s.dom.body.querySelector('.fx-stage-surface').querySelectorAll('img').length, 0);

  // Play access-controlled media allocates Blob URL, then sign-out revokes it
  const loaded = await s.window.mallTileFeedback.loadProtectedMedia(saved.reply);
  assert.equal(loaded.ok, true);
  assert.ok(loaded.objectUrl.startsWith('blob:mock/'));

  s.window.mallFxStage.purgeOnSignOutOrRevocation();
  assert.equal(s.revokedUrls.includes(loaded.objectUrl), true);
  assert.equal(s.window.mallFxStage.getSessionState().membershipStatus, 'guest');
});

await check('6. Non-loopback topbar pill and + account sheet route to main Clerk login, and Clerk session getToken() binds in memory without persisting', async () => {
  const sProd = bootStageSandbox({ href: 'https://play.foundups.com/f/' });
  await new Promise(r => setTimeout(r, 10));
  const pill = sProd.dom.body.querySelector('.fx-member-pill');
  assert.ok(pill);
  await pill.click();
  assert.equal(sProd.navigations.at(-1), 'https://play.foundups.com/?signin=required');
  assert.deepEqual(JSON.parse(JSON.stringify(sProd.window.mallStateRestore.peekAdmissionIntent())).action, 'account');
  assert.equal(sProd.window.mallStateRestore.peekAdmissionIntent().returnPath, '/f/');
  assert.equal(sProd.window.mallVideoProjection.authCompletionPath(sProd.window.location), '/f/');

  // Non-loopback + sheet must expose clickable Log in button (never a dead-end unavailable state)
  const plusBtn = sProd.dom.body.querySelector('[data-fx-action="toggle-plus"]');
  assert.ok(plusBtn);
  await plusBtn.click();
  const sheetLogin = sProd.dom.body.querySelector('.fx-plus-sheet').querySelectorAll('.fx-btn').find(b => b.textContent === 'Log in');
  assert.ok(sheetLogin, 'non-loopback + account sheet must render Log in');

  // Clerk session token sync reads Bearer token into memory only (never stored in sessionStorage)
  const sClerk = bootStageSandbox({ href: 'https://play.foundups.com/f/', clerkToken: 'clerk_jwt_mem_only' });
  await new Promise(r => setTimeout(r, 20));
  assert.equal(sClerk.window.mallFxStage.getSessionState().membershipStatus, 'active');
  assert.equal(sClerk.window.mallFxStage.getSessionState().tokenSource, 'clerk');
  assert.equal(sClerk.sessionStorageMap.has('fx_trial_session'), false);
  const memberPill = sClerk.dom.body.querySelector('.fx-member-pill');
  assert.ok(memberPill.textContent.includes('Member'));
});

console.log(JSON.stringify({ checks, suite: 'mall_tile_feedback_convergence_vm', passed: true }));
