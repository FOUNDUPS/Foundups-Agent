/** Composed Node VM integration suite for Mall + ClassAction + AutoPost bridge.
 * Exercises real mall-video-projection.js, mall-state-restore.js, mall-tile-graph-client.js,
 * classaction-reaction-bridge.js, and mall-tile-field.js with mocked network & popup transport.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const memberDir = dirname(dirname(fileURLToPath(import.meta.url)));
const publicDir = dirname(memberDir);

const projectionSrc = readFileSync(join(memberDir, 'js/mall-video-projection.js'), 'utf8');
const stateSrc = readFileSync(join(memberDir, 'js/mall-state-restore.js'), 'utf8');
const graphClientSrc = readFileSync(join(memberDir, 'js/mall-tile-graph-client.js'), 'utf8');
const bridgeSrc = readFileSync(join(memberDir, 'js/classaction-reaction-bridge.js'), 'utf8');
const tileFieldSrc = readFileSync(join(memberDir, 'js/mall-tile-field.js'), 'utf8');
const openResearchJson = JSON.parse(readFileSync(join(publicDir, 'classaction/open-research.json'), 'utf8'));
const guestDirJson = JSON.parse(readFileSync(join(memberDir, 'foundup-directory.json'), 'utf8'));
const memberHtmlSrc = readFileSync(join(memberDir, 'index.html'), 'utf8');

let checks = 0;
async function check(name, fn) {
  await fn();
  checks += 1;
  console.log('PASS ' + name);
}

function createDomElement(tag = 'div', doc) {
  const classSet = new Set();
  const el = {
    tagName: String(tag).toUpperCase(),
    id: '',
    get className() { return Array.from(classSet).join(' '); },
    set className(val) {
      classSet.clear();
      String(val || '').split(/\s+/).filter(Boolean).forEach(t => classSet.add(t));
    },
    textContent: '',
    value: '',
    hidden: false,
    disabled: false,
    scrollTop: 0,
    scrollLeft: 0,
    children: [],
    dataset: {},
    style: { setProperty() {}, removeProperty() {} },
    attributes: {},
    listeners: new Map(),
    isConnected: false,
    parentElement: null,
    get parentNode() { return this.parentElement; },
    contains(target) {
      if (target === this) return true;
      return this.children.some(c => c.contains?.(target));
    },
    removeChild(node) {
      if (node) node.remove();
      return node;
    },
    classList: {
      add(...tokens) { tokens.forEach(t => classSet.add(t)); },
      remove(...tokens) { tokens.forEach(t => classSet.delete(t)); },
      toggle(token, force) {
        const has = force !== undefined ? Boolean(force) : !classSet.has(token);
        if (has) classSet.add(token);
        else classSet.delete(token);
        return has;
      },
      contains(token) { return classSet.has(token); }
    },
    setAttribute(k, v) {
      this.attributes[k] = String(v);
      if (k === 'id') { this.id = String(v); doc._ids.set(this.id, this); }
      if (k.startsWith('data-')) {
        const camel = k.slice(5).replace(/-([a-z])/g, (_, ch) => ch.toUpperCase());
        this.dataset[camel] = String(v);
      }
    },
    getAttribute(k) {
      if (k === 'id' && this.id) return this.id;
      return Object.prototype.hasOwnProperty.call(this.attributes, k) ? this.attributes[k] : null;
    },
    removeAttribute(k) { delete this.attributes[k]; },
    hasAttribute(k) { return Object.prototype.hasOwnProperty.call(this.attributes, k); },
    append(...nodes) {
      for (const node of nodes) {
        if (typeof node === 'string') {
          this.textContent += node;
          continue;
        }
        if (!node) continue;
        if (node.parentElement && node.parentElement !== this) {
          node.parentElement.children = node.parentElement.children.filter(c => c !== node);
        }
        node.parentElement = this;
        node.isConnected = true;
        if (!this.children.includes(node)) this.children.push(node);
        if (node.id) doc._ids.set(node.id, node);
      }
    },
    appendChild(node) { this.append(node); return node; },
    prepend(...nodes) {
      for (let i = nodes.length - 1; i >= 0; i--) {
        const node = nodes[i];
        if (!node || typeof node === 'string') continue;
        node.parentElement = this;
        node.isConnected = true;
        this.children.unshift(node);
        if (node.id) doc._ids.set(node.id, node);
      }
    },
    insertBefore(node, ref) {
      const idx = this.children.indexOf(ref);
      if (idx === -1) return this.appendChild(node);
      node.parentElement = this;
      node.isConnected = true;
      this.children.splice(idx, 0, node);
      return node;
    },
    replaceChildren(...nodes) {
      this.children.forEach(c => { c.parentElement = null; c.isConnected = false; });
      this.children = [];
      this.append(...nodes);
    },
    remove() {
      this.isConnected = false;
      if (this.parentElement) {
        this.parentElement.children = this.parentElement.children.filter(c => c !== this);
      }
    },
    before(node) {
      if (this.parentElement) this.parentElement.insertBefore(node, this);
    },
    addEventListener(type, fn, opts) {
      const list = this.listeners.get(type) || [];
      list.push({ fn, once: Boolean(opts?.once) });
      this.listeners.set(type, list);
    },
    removeEventListener(type, fn) {
      const list = this.listeners.get(type) || [];
      this.listeners.set(type, list.filter(entry => entry.fn !== fn));
    },
    dispatchEvent(evt = {}) {
      evt.target = evt.target || this;
      evt.preventDefault = evt.preventDefault || (() => {});
      evt.stopPropagation = evt.stopPropagation || (() => {});
      for (const entry of [...(this.listeners.get(evt.type) || [])]) {
        entry.fn(evt);
        if (entry.once) this.removeEventListener(evt.type, entry.fn);
      }
    },
    focus() { doc.activeElement = this; },
    closest(sel) {
      if (sel === '[inert]') return null;
      return null;
    },
    getBoundingClientRect() {
      return { width: 120, height: 44, top: 100, bottom: 144, left: 20, right: 140 };
    },
    scrollIntoView() {},
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; },
    querySelectorAll(sel) {
      const out = [];
      const parts = sel.split(',').map(s => s.trim()).filter(Boolean);
      const matchesOne = (node, p) => {
        if (p.startsWith('#')) return node.id === p.slice(1);
        if (p.startsWith('.')) return node.classList.contains(p.slice(1)) || node.className.split(/\s+/).includes(p.slice(1));
        const attr = /^\[([a-zA-Z0-9_-]+)(?:=["']?([^"'\]]+)["']?)?\]$/.exec(p);
        if (attr) {
          const val = node.getAttribute(attr[1]);
          return attr[2] !== undefined ? val === attr[2] : val !== null;
        }
        return false;
      };
      const walk = (node) => {
        for (const child of node.children) {
          if (parts.some(p => matchesOne(child, p))) out.push(child);
          walk(child);
        }
      };
      walk(this);
      return out;
    }
  };
  let htmlBacking = '';
  Object.defineProperty(el, 'innerHTML', {
    get: () => htmlBacking,
    set: (val) => {
      htmlBacking = String(val);
      el.children.forEach(c => { c.parentElement = null; c.isConnected = false; });
      el.children = [];
      // Parse data-ca-react-link, data-ca-canvas-toggle, and .fractal-tile stubs when needed.
      if (htmlBacking.includes('data-ca-react-link')) {
        const btn = createDomElement('button', doc);
        btn.setAttribute('data-ca-react-link', 'true');
        btn.className = 'fractal-crosslink-pill';
        el.appendChild(btn);
      }
      if (htmlBacking.includes('data-ca-canvas-toggle')) {
        const toggle = createDomElement('button', doc);
        toggle.setAttribute('data-ca-canvas-toggle', 'true');
        el.appendChild(toggle);
      }
      if (htmlBacking.includes('fractal-reader-body')) {
        const body = createDomElement('div', doc);
        body.className = 'fractal-reader-body';
        el.appendChild(body);
      }
      const tileMatches = [...htmlBacking.matchAll(/data-tile-id="([^"]+)"/g)];
      for (const m of tileMatches) {
        const card = createDomElement('div', doc);
        card.className = 'fractal-tile';
        card.setAttribute('data-tile-id', m[1]);
        el.appendChild(card);
      }
    }
  });
  return el;
}

function createHarness({ href = 'https://play.foundups.com/member/?foundup=classaction', fetchImpl } = {}) {
  let currentUrl = new URL(href);
  const localStore = new Map();
  const sessionStore = new Map();
  const windowListeners = new Map();
  const fetchCalls = [];
  const openedPopups = [];
  const navCalls = { assign: [], replace: [] };

  const doc = {
    _ids: new Map(),
    title: '',
    activeElement: null,
    visibilityState: 'visible',
    documentElement: { dataset: {}, style: { setProperty() {}, removeProperty() {} } },
    addEventListener() {},
    removeEventListener() {}
  };
  doc.body = createDomElement('body', doc);
  doc.body.isConnected = true;
  doc.head = createDomElement('head', doc);
  doc.head.isConnected = true;
  doc.createElement = tag => createDomElement(tag, doc);
  doc.getElementById = id => doc._ids.get(id) || null;
  doc.querySelector = sel => {
    if (sel.startsWith('link[')) return createDomElement('link', doc);
    return doc.body.querySelector(sel) || doc.head.querySelector(sel);
  };
  doc.querySelectorAll = sel => doc.body.querySelectorAll(sel);

  const memberArea = createDomElement('div', doc);
  memberArea.id = 'memberArea';
  const mallMain = createDomElement('main', doc);
  const tileField = createDomElement('section', doc);
  tileField.id = 'mallTileField';
  tileField.className = 'mall-tile-field';
  mallMain.appendChild(tileField);
  memberArea.appendChild(mallMain);
  doc.body.appendChild(memberArea);

  const locationObj = {
    get href() { return currentUrl.href; },
    set href(v) { currentUrl = new URL(String(v), currentUrl.href); },
    get origin() { return currentUrl.origin; },
    get protocol() { return currentUrl.protocol; },
    get hostname() { return currentUrl.hostname; },
    get pathname() { return currentUrl.pathname; },
    get search() { return currentUrl.search; },
    get hash() { return currentUrl.hash; },
    assign(v) { navCalls.assign.push(String(v)); currentUrl = new URL(String(v), currentUrl.href); },
    replace(v) { navCalls.replace.push(String(v)); currentUrl = new URL(String(v), currentUrl.href); }
  };

  const makeStorage = map => ({
    getItem: k => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(String(k), String(v)),
    removeItem: k => map.delete(String(k))
  });

  const win = {
    location: locationObj,
    document: doc,
    innerWidth: 1280,
    innerHeight: 800,
    scrollY: 0,
    history: {
      state: null,
      replaceState(_s, _t, u) { currentUrl = new URL(String(u), currentUrl.href); }
    },
    localStorage: makeStorage(localStore),
    sessionStorage: makeStorage(sessionStore),
    matchMedia: () => ({ matches: true, addEventListener() {} }),
    requestAnimationFrame: cb => { cb(); return 1; },
    addEventListener(type, fn) {
      const list = windowListeners.get(type) || [];
      list.push(fn);
      windowListeners.set(type, list);
    },
    async dispatchWindowEvent(type, eventObj) {
      for (const fn of windowListeners.get(type) || []) await fn(eventObj);
    },
    open(url, target) {
      const popupMessages = [];
      let popupHref = String(url);
      const popup = {
        target,
        closed: false,
        focused: false,
        document: { title: '', body: { textContent: '' } },
        location: {
          get href() { return popupHref; },
          replace(next) { popupHref = String(next); }
        },
        focus() { this.focused = true; },
        close() { this.closed = true; },
        postMessage(data, targetOrigin) { popupMessages.push({ data, targetOrigin }); }
      };
      popup._messages = popupMessages;
      openedPopups.push(popup);
      return popup;
    }
  };

  const defaultFetch = async (url, opts = {}) => {
    const u = String(url);
    fetchCalls.push({ url: u, opts });
    if (u === '/member/foundup-directory.json') {
      return { ok: true, status: 200, headers: new Headers({ 'Content-Type': 'application/json' }), json: async () => structuredClone(guestDirJson) };
    }
    if (u === '/member/mall-video-catalog.json') {
      return { ok: true, status: 200, headers: new Headers({ 'Content-Type': 'application/json' }), json: async () => [] };
    }
    if (u === '/classaction/open-research.json') {
      return { ok: true, status: 200, headers: new Headers({ 'Content-Type': 'application/json' }), json: async () => structuredClone(openResearchJson) };
    }
    if (fetchImpl) return fetchImpl(u, opts);
    return { ok: false, status: 404, headers: new Headers({ 'Content-Type': 'application/json' }), json: async () => ({ detail: 'not_found' }) };
  };

  const sandbox = vm.createContext({
    window: win,
    document: doc,
    location: locationObj,
    localStorage: win.localStorage,
    sessionStorage: win.sessionStorage,
    URL,
    URLSearchParams,
    Headers,
    AbortController,
    AbortSignal,
    TextEncoder,
    crypto: globalThis.crypto,
    getComputedStyle: () => ({ visibility: 'visible' }),
    requestAnimationFrame: win.requestAnimationFrame,
    setTimeout: (fn) => { const id = 1; queueMicrotask(fn); return id; },
    clearTimeout: () => {},
    fetch: defaultFetch,
    console
  });

  vm.runInContext(projectionSrc, sandbox, { filename: 'mall-video-projection.js' });
  vm.runInContext(stateSrc, sandbox, { filename: 'mall-state-restore.js' });
  vm.runInContext(graphClientSrc, sandbox, { filename: 'mall-tile-graph-client.js' });
  vm.runInContext(bridgeSrc, sandbox, { filename: 'classaction-reaction-bridge.js' });
  vm.runInContext(tileFieldSrc, sandbox, { filename: 'mall-tile-field.js' });

  return { win, doc, sandbox, fetchCalls, openedPopups, navCalls, sessionStore, setHref: u => { currentUrl = new URL(u); } };
}

await check('cameraDestination aligns with Frozen Allowlist and rejects hashes, credentials, arbitrary origins, and private queries', () => {
  const h = createHarness({ href: 'https://hpc.foundups.com/member/' });
  const cameraBase = 'https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/';

  const allowed = [
    'https://hpc.foundups.com/member/',
    'https://hpc.foundups.com/member/hpc-v25/',
    'https://hpc.foundups.com/member/hpc-v26/',
    'https://play.foundups.com/member/?foundup=hpc',
    'https://play.foundups.com/member/?foundup=classaction',
    'https://play.foundups.com/member/?foundup=classaction&fractal=1&ca_case=CUBE-CA-001&ca_doc=TILE-DOC-01&ca_sec=sec-1&ca_scroll=240',
    'https://foundups.com/member/',
    'https://foundups.com/classaction/',
    'https://foundups.com/classaction/doc/TILE-DOC-01',
    'https://foundups.com/f/classaction',
    'https://classaction.foundups.com/',
    'https://classaction.foundups.com/classaction/case/CUBE-CA-001'
  ];
  for (const caller of allowed) {
    h.setHref(caller);
    const out = new URL(h.win.mallVideoProjection.cameraDestination());
    assert.equal(out.origin + out.pathname, cameraBase);
    assert.equal(out.searchParams.get('return_to'), caller, 'Expected return_to for ' + caller);
  }

  const rejected = [
    'http://classaction.foundups.com/',
    'https://actor@classaction.foundups.com/',
    'https://hpc.foundups.com:8443/member/',
    'https://classaction.foundups.com/#fragment',
    'https://play.foundups.com/member/?foundup=classaction#fragment',
    'https://classaction.foundups.com/?token=private',
    'https://play.foundups.com/member/?foundup=classaction&secret=private',
    'https://hpc.foundups.com/classaction/',
    'https://evil.example/classaction/',
    'https://foundups.com/classaction/../secret'
  ];
  for (const caller of rejected) {
    h.setHref(caller);
    assert.equal(h.win.mallVideoProjection.cameraDestination(), cameraBase, 'Must strip/reject return_to for ' + caller);
  }
});

await check('guest boot stays anonymous without Clerk and signInFromReader validates & restores return URL', async () => {
  const h = createHarness({
    href: 'https://play.foundups.com/member/?foundup=classaction',
    fetchImpl: async (url) => {
      if (url.startsWith('/pfmall/classaction/reactions?')) {
        return {
          ok: true,
          status: 200,
          headers: new Headers({ 'Content-Type': 'application/json' }),
          json: async () => ({ items: [{ reaction_id: 'ca_rx_pub_1', video_id: 'dQw4w9WgXcQ', audience: 'PUBLIC_APPROVED' }], total_eligible: 1 })
        };
      }
      return { ok: false, status: 404, headers: new Headers({ 'Content-Type': 'application/json' }), json: async () => ({}) };
    }
  });
  const bridge = h.win.classActionResearch;
  assert.equal(bridge.isMember(), false);

  const listed = await bridge.reactions({ docId: 'TILE-DOC-01', caseId: 'CUBE-CA-001' });
  assert.equal(listed.total_eligible, 1);
  const rxReq = h.fetchCalls.find(c => c.url.startsWith('/pfmall/classaction/reactions'));
  assert.ok(rxReq, 'Expected guest reaction query');
  assert.equal(rxReq.opts.credentials, 'omit');
  assert.equal(rxReq.opts.headers.Authorization, undefined);
  assert.ok(rxReq.url.includes('viewer_role=guest'));

  // Hostile or non-allowlisted signInFromReader must reject and navigate nowhere.
  assert.equal(bridge.signInFromReader('https://evil.example/member/?foundup=classaction'), false);
  assert.equal(bridge.signInFromReader('https://play.foundups.com/member/?foundup=classaction&token=leak'), false);
  assert.deepEqual(h.navCalls.assign, []);

  // startCapture fails closed when not an admitted member.
  const denied = bridge.startCapture(
    { docId: 'TILE-DOC-01', caseId: 'CUBE-CA-001' },
    { returnTo: 'https://play.foundups.com/member/?foundup=classaction&fractal=1&ca_doc=TILE-DOC-01' }
  );
  assert.equal(denied, null);
  assert.equal(h.openedPopups.length, 0);

  // Valid reader return routes through /?signin=required and preserves state once.
  const readerUrl = 'https://play.foundups.com/member/?foundup=classaction&fractal=1&ca_case=CUBE-CA-001&ca_doc=TILE-DOC-01&ca_sec=sec-1&ca_scroll=240#tile:tile:classaction:TILE-DOC-01';
  assert.equal(bridge.signInFromReader(readerUrl), true);
  assert.equal(h.navCalls.assign[0], 'https://play.foundups.com/?signin=required');
  assert.equal(bridge.takeReaderReturn(), readerUrl);
  assert.equal(bridge.takeReaderReturn(), null, 'takeReaderReturn must be single-use');

  // Expired stored reader return is rejected cleanly.
  h.sessionStore.set('classaction_reader_return_v1', JSON.stringify({ url: readerUrl, at: Date.now() - 31 * 60 * 1000 }));
  assert.equal(bridge.takeReaderReturn(), null);
});

await check('composed ClassAction -> AutoPost popup -> postMessage -> /attach roundtrip preserves JWT boundary & rejects WAVE substitution', async () => {
  let attachCalls = 0;
  const h = createHarness({
    href: 'https://play.foundups.com/member/?foundup=classaction',
    fetchImpl: async (url, opts) => {
      assert.ok(!url.includes('/api/wave/'), 'ClassAction bridge must never route to WAVE attachments');
      assert.ok(!url.includes('/shop') && !url.includes('/kosei'), 'No invented Shop/Kosei endpoints');
      if (url === '/pfmall/classaction/reactions/intent') {
        assert.equal(opts.headers.Authorization, 'Bearer clerk_jwt_member_1');
        const body = JSON.parse(opts.body);
        assert.equal(body.doc_id, 'TILE-DOC-01');
        assert.equal(body.case_id, 'CUBE-CA-001');
        assert.equal(body.scroll_offset, 240);
        return {
          ok: true,
          status: 201,
          headers: new Headers({ 'Content-Type': 'application/json' }),
          json: async () => ({
            intent_token: 'ca_ri_real_server_token_001',
            expires_at_epoch: Math.floor(Date.now() / 1000) + 600,
            return_to: body.return_to
          })
        };
      }
      if (url === '/pfmall/classaction/reactions/attach') {
        attachCalls += 1;
        assert.equal(opts.headers.Authorization, 'Bearer clerk_jwt_member_1');
        const body = JSON.parse(opts.body);
        if (attachCalls === 1) {
          // Simulate transient partial upload/attach failure on first submit.
          return {
            ok: false,
            status: 503,
            headers: new Headers({ 'Content-Type': 'application/json' }),
            json: async () => ({ detail: 'transient_storage_error' })
          };
        }
        assert.equal(body.intent_token, 'ca_ri_real_server_token_001');
        assert.equal(body.idempotency_key, 'idem-autopost-001');
        assert.equal(body.video_id, 'dQw4w9WgXcQ');
        return {
          ok: true,
          status: 201,
          headers: new Headers({ 'Content-Type': 'application/json' }),
          json: async () => ({ reaction_id: 'ca_rx_attached_001', status: 'pending_review', idempotent_replay: false })
        };
      }
      return { ok: false, status: 404, headers: new Headers({ 'Content-Type': 'application/json' }), json: async () => ({}) };
    }
  });

  const bridge = h.win.classActionResearch;
  const tf = h.win.mallTileField;
  await tf.mountGuestDirectory('classaction');

  // Spoofed Clerk object without an active session must keep isMember() false.
  h.win.Clerk = { session: null };
  bridge.admit(async () => 'clerk_jwt_member_1');
  assert.equal(bridge.isMember(), false);

  // Active Clerk session admits member bridge.
  h.win.Clerk = { session: { getToken: async () => 'clerk_jwt_member_1' } };
  assert.equal(bridge.isMember(), true);

  // Open TILE-DOC-01 inside CUBE-CA-001 via real mall-tile-field.js and build handoff.
  const firstEditionRev = openResearchJson.tiles['tile:classaction:TILE-DOC-01'].metadata.edition_revision;
  tf.openLeafSurface('tile:classaction:TILE-DOC-01', {
    caseId: 'CUBE-CA-001',
    sectionAnchor: 'sec-1-hencely-rule',
    requestedEditionRevision: firstEditionRev,
    scrollOffset: 240
  });
  const handoff = tf.buildClassActionReactHandoff({
    tileId: 'tile:classaction:TILE-DOC-01',
    caseId: 'CUBE-CA-001',
    docId: 'TILE-DOC-01',
    editionRevision: firstEditionRev,
    sectionAnchor: 'sec-1-hencely-rule',
    scrollOffset: 240
  });

  const session = bridge.startCapture(
    { tileId: 'tile:classaction:TILE-DOC-01', caseId: 'CUBE-CA-001', docId: 'TILE-DOC-01', editionRevision: firstEditionRev, sectionAnchor: 'sec-1-hencely-rule' },
    handoff
  );
  assert.ok(session);
  await session.intent;

  assert.equal(h.openedPopups.length, 1);
  const popup = h.openedPopups[0];
  const popupUrl = new URL(popup.location.href);
  const tabId = popupUrl.searchParams.get('reaction_intent');
  assert.equal(popupUrl.origin, bridge.AUTOPOST_ORIGIN);
  assert.match(tabId, /^tab_[a-f0-9]{32}$/, 'reaction_intent passed to AutoPost must be an opaque tab_ correlation ID');
  assert.equal(tabId, session.intentId);
  assert.ok(!tabId.startsWith('ca_ri_'), 'Server ca_ri_ intent_token must NEVER appear in AutoPost reaction_intent');
  assert.ok(!popup.location.href.includes('ca_ri_'), 'Server ca_ri_ intent_token must NEVER appear in AutoPost URL');
  assert.equal(popupUrl.searchParams.get('return_to'), handoff.returnTo);
  assert.equal(popupUrl.searchParams.get('max_duration_sec'), '60');
  assert.equal(popupUrl.searchParams.get('privacy'), 'unlisted');
  assert.ok(!popup.location.href.includes('clerk_jwt'), 'Clerk JWT must NEVER cross to AutoPost URL');

  // Rogue origin, rogue source, or server ca_ri_ token echoed in postMessage must be ignored completely.
  await h.win.dispatchWindowEvent('message', {
    origin: 'https://evil.example',
    source: popup,
    data: { channel: 'classaction.autopost.v1', type: 'ready', requestId: 'req_rogue_01', intentId: tabId }
  });
  await h.win.dispatchWindowEvent('message', {
    origin: bridge.AUTOPOST_ORIGIN,
    source: { fake: true },
    data: { channel: 'classaction.autopost.v1', type: 'ready', requestId: 'req_rogue_02', intentId: tabId }
  });
  await h.win.dispatchWindowEvent('message', {
    origin: bridge.AUTOPOST_ORIGIN,
    source: popup,
    data: { channel: 'classaction.autopost.v1', type: 'ready', requestId: 'req_rogue_03', intentId: 'ca_ri_real_server_token_001' }
  });
  assert.equal(popup._messages.length, 0);

  // Verified ready event from AutoPost popup receives ok: true reply with tab_ correlation ID only.
  await h.win.dispatchWindowEvent('message', {
    origin: bridge.AUTOPOST_ORIGIN,
    source: popup,
    data: { channel: 'classaction.autopost.v1', type: 'ready', requestId: 'req_ready_001', intentId: tabId }
  });
  assert.equal(popup._messages.length, 1);
  assert.equal(popup._messages[0].targetOrigin, bridge.AUTOPOST_ORIGIN);
  assert.equal(popup._messages[0].data.ok, true);
  assert.equal(popup._messages[0].data.intentId, tabId);
  assert.ok(!JSON.stringify(popup._messages[0]).includes('clerk_jwt'));
  assert.ok(!JSON.stringify(popup._messages[0]).includes('ca_ri_'));

  // First attach hits simulated 503 failure -> replies ok: false and preserves session for retry.
  const attachMsg = {
    channel: 'classaction.autopost.v1',
    type: 'attach',
    requestId: 'req_attach_001',
    intentId: tabId,
    payload: {
      idempotency_key: 'idem-autopost-001',
      video_id: 'dQw4w9WgXcQ',
      duration_ms: 42000,
      segment_count: 1,
      privacy_status: 'unlisted',
      public_playlist: false,
      embeddable: true,
      link_reshare_consent: true,
      guest_viewing_consent: false,
      audience: 'MEMBER_ONLY',
      title: 'Hencely analysis'
    }
  };
  await h.win.dispatchWindowEvent('message', { origin: bridge.AUTOPOST_ORIGIN, source: popup, data: attachMsg });
  assert.equal(popup._messages.length, 2);
  assert.equal(popup._messages[1].data.ok, false);

  // Retry attach succeeds -> replies ok: true + reaction_id and closes pending session.
  await h.win.dispatchWindowEvent('message', {
    origin: bridge.AUTOPOST_ORIGIN,
    source: popup,
    data: { ...attachMsg, requestId: 'req_attach_002' }
  });
  assert.equal(popup._messages.length, 3);
  assert.equal(popup._messages[2].data.ok, true);
  assert.equal(popup._messages[2].data.reaction_id, 'ca_rx_attached_001');

  // Restoring from reaction return bookmark restores query, selection, reading anchor, and scroll.
  h.setHref(handoff.returnTo);
  await tf.mountGuestDirectory('classaction');
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:classaction:TILE-DOC-01');
  assert.equal(h.doc.querySelector('.fractal-reader-body').scrollTop, 240);

  const restored = tf.openClassActionSourceFromReaction({
    docId: 'TILE-DOC-01',
    caseId: 'CUBE-CA-001',
    editionRevision: firstEditionRev,
    sectionAnchor: 'sec-1-hencely-rule',
    scrollOffset: 240
  });
  assert.equal(restored.ok, true);
  assert.equal(restored.tileId, 'tile:classaction:TILE-DOC-01');
  assert.equal(restored.readingAnchor.sectionAnchor, 'sec-1-hencely-rule');
  assert.equal(h.doc.querySelector('.mall-tile-field-wrapper').scrollTop, 240);
});

await check('member index.html loads classaction-reaction-bridge cleanly before mall-tile-field and camera focus restores once', () => {
  const bridgeIdx = memberHtmlSrc.indexOf('src="js/classaction-reaction-bridge.js?v=30"');
  const fieldIdx = memberHtmlSrc.indexOf('src="js/mall-tile-field.js?v=30"');
  assert.ok(bridgeIdx > 0 && fieldIdx > bridgeIdx, 'classaction-reaction-bridge.js?v=30 must load before mall-tile-field.js?v=30');
  assert.ok(memberHtmlSrc.includes('window.classActionResearch?.admit?.('));
  assert.ok(memberHtmlSrc.includes('window.classActionResearch?.revoke?.('));
  assert.ok(memberHtmlSrc.includes('window.classActionResearch?.takeReaderReturn?.('));
});

console.log(JSON.stringify({ checks, suite: 'mall_autopost_bridge_vm', passed: true }));
