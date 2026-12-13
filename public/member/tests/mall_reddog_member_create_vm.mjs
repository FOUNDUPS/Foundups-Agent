/**
 * Node VM deterministic E2E & isolation tests for MALL-REDDOG-MEMBER-CREATE-20261208.
 *
 * Run:
 *   node public/member/tests/mall_reddog_member_create_vm.mjs
 *
 * Verifies all 7 acceptance cases using isolated synthetic member identities:
 *   0. Fail-closed guest & spoofed-owner/tenant guards
 *   1. First view: signed-in member spoken Red Dog request -> confirm -> private member Mall (HPC civic parent)
 *   2. Refresh persistence across a fresh VM / reload sharing backing storage
 *   3. Repeat request idempotency: creates exactly once
 *   4. Unrelated-member tenant isolation (second synthetic member cannot access/mutate first member's private Mall)
 *   5. Cancellation: zero state creation/mutation
 *   6. Return to caller: preserves prior Flat Mall scope/scroll and Fractal Mall focus/lens
 *   7. Existing HPC reference architecture & foundup_registry entry remain 100% intact
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const __dirname = dirname(fileURLToPath(import.meta.url));
const memberRoot = dirname(__dirname);
const repoRoot = dirname(dirname(memberRoot));

const graphClientSource = readFileSync(join(memberRoot, 'js', 'mall-tile-graph-client.js'), 'utf8');
const tileFieldSource = readFileSync(join(memberRoot, 'js', 'mall-tile-field.js'), 'utf8');
const restoreSource = readFileSync(join(memberRoot, 'js', 'mall-state-restore.js'), 'utf8');
const dispatcherSource = readFileSync(join(memberRoot, 'js', 'pfmall-control-dispatcher.js'), 'utf8');
const conciergeSource = readFileSync(join(memberRoot, 'js', 'account-concierge.js'), 'utf8');
const registryJson = JSON.parse(readFileSync(join(repoRoot, 'modules', 'foundups', 'foundup_registry.json'), 'utf8'));

const plain = v => JSON.parse(JSON.stringify(v));

let checks = 0;
function check(name, fn) {
  return Promise.resolve().then(fn).then(() => {
    checks++;
    console.log('PASS ' + name);
  });
}

// ---------- Synthetic Storage & DOM Sandbox ----------
function createStorageMap(backingMap = new Map()) {
  return {
    _map: backingMap,
    getItem(k) { return backingMap.has(k) ? backingMap.get(k) : null; },
    setItem(k, v) { backingMap.set(String(k), String(v)); },
    removeItem(k) { backingMap.delete(String(k)); },
    clear() { backingMap.clear(); },
    key(idx) { return [...backingMap.keys()][idx] || null; },
    get length() { return backingMap.size; },
    snapshot() { return JSON.stringify([...backingMap.entries()].sort()); }
  };
}

const htmlEscape = v => String(v).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
const decodeHtml = v => String(v)
  .replaceAll('&quot;', '"')
  .replaceAll('&#39;', "'")
  .replaceAll('&lt;', '<')
  .replaceAll('&gt;', '>')
  .replaceAll('&amp;', '&');

class DOMNode {
  constructor(tag = 'div', ownerDoc = null) {
    this.tagName = tag.toUpperCase();
    this.ownerDocument = ownerDoc;
    this.attributes = Object.create(null);
    this.dataset = {};
    this.style = {};
    this.children = [];
    this.parentElement = null;
    this.parentNode = null;
    this.events = new Map();
    this._classes = new Set();
    this._html = '';
    this._rawInnerHtml = null;
    this._value = '';
    this.scrollTop = 0;
    this.scrollLeft = 0;
    this.scrollHeight = 800;
    this.clientHeight = 600;
    this.scrollWidth = 390;
    this.clientWidth = 390;
    this.classList = {
      add: (...names) => names.forEach(n => n && this._classes.add(n)),
      remove: (...names) => names.forEach(n => this._classes.delete(n)),
      contains: n => this._classes.has(n),
      toggle: (n, force) => {
        const add = force === undefined ? !this._classes.has(n) : !!force;
        if (add) this._classes.add(n);
        else this._classes.delete(n);
        return add;
      }
    };
  }
  get id() { return this.attributes.id || ''; }
  set id(v) { this.setAttribute('id', v); }
  get className() { return [...this._classes].join(' '); }
  set className(v) { this._classes = new Set(String(v).split(/\s+/).filter(Boolean)); }
  get hidden() { return this.hasAttribute('hidden'); }
  set hidden(v) { if (v) this.setAttribute('hidden', ''); else this.removeAttribute('hidden'); }
  get disabled() { return this.hasAttribute('disabled'); }
  set disabled(v) { if (v) this.setAttribute('disabled', ''); else this.removeAttribute('disabled'); }
  get value() { return this._value; }
  set value(v) { this._value = String(v); }
  get firstChild() { return this.children[0] || null; }
  get firstElementChild() { return this.children[0] || null; }
  get nextSibling() {
    if (!this.parentElement) return null;
    const idx = this.parentElement.children.indexOf(this);
    return idx >= 0 && idx + 1 < this.parentElement.children.length ? this.parentElement.children[idx + 1] : null;
  }
  get previousElementSibling() {
    if (!this.parentElement) return null;
    const idx = this.parentElement.children.indexOf(this);
    return idx > 0 ? this.parentElement.children[idx - 1] : null;
  }
  get textContent() {
    if (this._rawInnerHtml != null) {
      let out = '';
      let inTag = false;
      for (let i = 0; i < this._rawInnerHtml.length; i++) {
        const ch = this._rawInnerHtml[i];
        if (ch === '<') { inTag = true; continue; }
        if (ch === '>') { inTag = false; continue; }
        if (!inTag) out += ch;
      }
      return decodeHtml(out);
    }
    if (!this.children.length) return decodeHtml(this._html);
    return decodeHtml(this._html) + this.children.map(c => c.textContent).join('');
  }
  set textContent(v) {
    this.children = [];
    this._rawInnerHtml = null;
    this._html = htmlEscape(v == null ? '' : v);
    for (let p = this.parentElement; p; p = p.parentElement) p._rawInnerHtml = null;
  }
  get innerHTML() {
    if (this._rawInnerHtml != null) return this._rawInnerHtml;
    if (!this.children.length) return this._html;
    return this.children.map(c => c.outerHTML).join('');
  }
  get outerHTML() {
    const attrs = Object.keys(this.attributes).map(k => ` ${k}="${htmlEscape(this.attributes[k])}"`).join('');
    return `<${this.tagName.toLowerCase()}${attrs}>${this.innerHTML}</${this.tagName.toLowerCase()}>`;
  }
  set innerHTML(html) {
    for (const c of this.children) { c.parentElement = c.parentNode = null; }
    this.children = [];
    const raw = String(html || '');
    this._html = raw;
    this._rawInnerHtml = raw;
    for (let p = this.parentElement; p; p = p.parentElement) p._rawInnerHtml = null;
    const stack = [{ el: this, start: 0 }];
    const voidTags = new Set(['area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr']);
    const re = /<(\/?)([a-z][\w:-]*)\b([^>]*)>/gi;
    let m;
    while ((m = re.exec(raw)) !== null) {
      const closing = !!m[1];
      const tag = m[2].toLowerCase();
      if (closing) {
        if (stack.length > 1 && stack[stack.length - 1].el.tagName.toLowerCase() === tag) {
          const item = stack.pop();
          const slice = raw.slice(item.start, m.index);
          item.el._html = slice;
          item.el._rawInnerHtml = slice;
        }
        continue;
      }
      const el = new DOMNode(tag, this.ownerDocument);
      const attrRe = /([\w:-]+)(?:="([^"]*)")?/g;
      let am;
      while ((am = attrRe.exec(m[3])) !== null) {
        el.setAttribute(am[1], decodeHtml(am[2] !== undefined ? am[2] : ''));
      }
      const parent = stack[stack.length - 1].el;
      parent.children.push(el);
      el.parentElement = el.parentNode = parent;
      if (!voidTags.has(tag) && !m[3].endsWith('/')) {
        stack.push({ el, start: m.index + m[0].length });
      } else {
        el._rawInnerHtml = '';
      }
    }
  }
  insertAdjacentHTML(position, html) {
    const tmp = new DOMNode('div', this.ownerDocument);
    tmp.innerHTML = html;
    const nodes = [...tmp.children];
    for (const n of nodes) {
      if (position === 'beforeend') this.appendChild(n);
      else if (position === 'afterbegin') this.insertBefore(n, this.firstChild);
    }
  }
  setAttribute(name, value) {
    this.attributes[name] = String(value);
    if (name === 'id') this._id = String(value);
    if (name === 'class') this.className = value;
    if (name.startsWith('data-')) {
      const camel = name.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
      this.dataset[camel] = String(value);
    }
    if (name === 'value') this._value = String(value);
  }
  getAttribute(name) { return Object.hasOwn(this.attributes, name) ? this.attributes[name] : null; }
  hasAttribute(name) { return Object.hasOwn(this.attributes, name); }
  removeAttribute(name) { delete this.attributes[name]; }
  appendChild(child) {
    if (child && child.tagName === '#FRAGMENT') {
      for (const fc of [...child.children]) this.appendChild(fc);
      return child;
    }
    if (child.parentElement) {
      const idx = child.parentElement.children.indexOf(child);
      if (idx >= 0) child.parentElement.children.splice(idx, 1);
    }
    this.children.push(child);
    child.parentElement = child.parentNode = this;
    for (let p = this; p; p = p.parentElement) p._rawInnerHtml = null;
    return child;
  }
  insertBefore(newNode, refNode) {
    if (!refNode) return this.appendChild(newNode);
    const idx = this.children.indexOf(refNode);
    if (idx < 0) return this.appendChild(newNode);
    if (newNode.parentElement) {
      const oldIdx = newNode.parentElement.children.indexOf(newNode);
      if (oldIdx >= 0) newNode.parentElement.children.splice(oldIdx, 1);
    }
    this.children.splice(idx, 0, newNode);
    newNode.parentElement = newNode.parentNode = this;
    for (let p = this; p; p = p.parentElement) p._rawInnerHtml = null;
    return newNode;
  }
  replaceChildren(...nodes) {
    for (const c of this.children) { c.parentElement = c.parentNode = null; }
    this.children = [];
    for (const n of nodes) this.appendChild(n);
  }
  remove() {
    if (this.parentElement) {
      const idx = this.parentElement.children.indexOf(this);
      if (idx >= 0) this.parentElement.children.splice(idx, 1);
      this.parentElement = this.parentNode = null;
    }
  }
  contains(node) { return this === node || this.children.some(c => c.contains(node)); }
  matches(selector) {
    return selector.split(',').some(part => {
      let q = part.trim();
      if (!q) return false;
      let ok = true;
      q = q.replace(/\[([\w-]+)(?:="([^"]*)")?\]/g, (_, name, val) => {
        if (!this.hasAttribute(name) || (val !== undefined && this.attributes[name] !== val)) ok = false;
        return '';
      });
      q = q.replace(/\.([\w-]+)/g, (_, cls) => {
        if (!this._classes.has(cls)) ok = false;
        return '';
      });
      q = q.replace(/#([\w-]+)/g, (_, id) => {
        if (this.id !== id) ok = false;
        return '';
      });
      if (!ok) return false;
      return !q || q.toUpperCase() === this.tagName;
    });
  }
  closest(selector) {
    for (let cur = this; cur; cur = cur.parentElement) {
      if (cur.matches(selector)) return cur;
    }
    return null;
  }
  querySelectorAll(selector) {
    const out = [];
    for (const c of this.children) {
      if (c.matches(selector)) out.push(c);
      out.push(...c.querySelectorAll(selector));
    }
    return out;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  addEventListener(type, handler) {
    if (!this.events.has(type)) this.events.set(type, []);
    this.events.get(type).push(handler);
  }
  removeEventListener(type, handler) {
    if (!this.events.has(type)) return;
    this.events.set(type, this.events.get(type).filter(h => h !== handler));
  }
  fire(type, extra = {}) {
    const ev = {
      type,
      target: this,
      currentTarget: this,
      bubbles: true,
      defaultPrevented: false,
      preventDefault() { this.defaultPrevented = true; },
      stopPropagation() { this._stopped = true; },
      ...extra
    };
    for (let cur = this; cur; cur = ev.bubbles && !ev._stopped ? cur.parentElement : null) {
      ev.currentTarget = cur;
      for (const h of [...(cur.events.get(type) || [])]) h(ev);
    }
    return ev;
  }
  getBoundingClientRect() { return { left: 0, top: 0, width: 120, height: 120, right: 120, bottom: 120 }; }
  focus() { if (this.ownerDocument) this.ownerDocument.activeElement = this; }
}

function makeSyntheticCatalog() {
  const hpcRegistry = registryJson.entities.find(f => f.foundup_id === 'hpc');
  return [
    {
      foundup_id: 'pfmall',
      title: 'p.fMALL Shell',
      name: 'p.fMALL Shell',
      entity: 'FoundUps',
      category: 'platform',
      creator: '012',
      tags: ['012-lane', 'mall'],
      video_count: 1,
      videos: [{ video_id: 'syn_pfmall_v1', title: 'Intro' }],
      display_order: 1
    },
    {
      foundup_id: hpcRegistry.foundup_id,
      project_ticker: hpcRegistry.project_ticker,
      parent_foundup_id: hpcRegistry.parent_foundup_id,
      title: hpcRegistry.display_name,
      name: hpcRegistry.display_name,
      entity: 'HPC Civic Reference',
      category: 'civic',
      tier: hpcRegistry.tier,
      mall_entry_status: hpcRegistry.mall_entry_status,
      public_url_or_route: hpcRegistry.public_url_or_route,
      poc_url: hpcRegistry.poc_url,
      creator: 'hpc_civic',
      tags: ['civic', 'hpc'],
      video_count: 0,
      videos: [],
      display_order: 2
    },
    {
      foundup_id: 'autopost',
      title: 'AutoPost Studio',
      name: 'AutoPost Studio',
      entity: 'AutoPost',
      category: 'tech',
      source_type: 'internal_app',
      creator: 'foundups',
      tags: ['app'],
      video_count: 0,
      videos: [],
      display_order: 3
    }
  ];
}

function makeSyntheticFractalGraph() {
  const tiles = {
    'tile:mall:root': {
      tile_id: 'tile:mall:root',
      parent_tile_id: null,
      display_name: 'Play FoundUps',
      category: 'platform',
      tile_kind: 'container',
      visibility_scope: 'public',
      child_tiles: ['tile:space:hpc', 'tile:engine:autopost']
    },
    'tile:space:hpc': {
      tile_id: 'tile:space:hpc',
      parent_tile_id: 'tile:mall:root',
      display_name: 'Hasan Piker Coalition',
      category: 'civic',
      tile_kind: 'container',
      operating_lens: 'MODE_2_USER_FRACTAL',
      visibility_scope: 'public',
      foundup_id: 'hpc',
      child_tiles: []
    },
    'tile:engine:autopost': {
      tile_id: 'tile:engine:autopost',
      parent_tile_id: 'tile:mall:root',
      display_name: 'AutoPost',
      category: 'tech',
      tile_kind: 'leaf',
      operating_lens: 'MODE_1_COBUILD',
      visibility_scope: 'public',
      foundup_id: 'autopost',
      child_tiles: []
    }
  };
  return {
    schema_version: 'fractal_tile_graph.v1',
    scope: 'public_mall',
    root_tile_id: 'tile:mall:root',
    tiles
  };
}

function createRuntime(opts = {}) {
  const localBacking = opts.localBacking || new Map();
  const sessionBacking = opts.sessionBacking || new Map();
  const localStorage = createStorageMap(localBacking);
  const sessionStorage = createStorageMap(sessionBacking);

  const doc = new DOMNode('document');
  doc.ownerDocument = doc;
  doc.documentElement = new DOMNode('html', doc);
  doc.documentElement.dataset.mallOpenLanding = 'play';
  doc.readyState = 'complete';
  doc.hidden = false;
  doc.visibilityState = 'visible';
  doc.body = new DOMNode('body', doc);
  doc.head = new DOMNode('head', doc);
  doc.appendChild(doc.head);
  doc.appendChild(doc.body);
  doc.activeElement = doc.body;
  doc.createElement = tag => new DOMNode(tag, doc);
  doc.createDocumentFragment = () => new DOMNode('#fragment', doc);
  doc.getElementById = id => doc.querySelector('#' + id);

  const docEvents = new Map();
  doc.addEventListener = (type, handler) => {
    if (!docEvents.has(type)) docEvents.set(type, []);
    docEvents.get(type).push(handler);
  };
  doc.removeEventListener = (type, handler) => {
    if (!docEvents.has(type)) return;
    docEvents.set(type, docEvents.get(type).filter(h => h !== handler));
  };
  doc.dispatchEvent = ev => {
    for (const fn of [...(docEvents.get(ev.type) || [])]) fn(ev);
    return true;
  };

  // Mount Mall DOM scaffolding + Red Dog Unified Plane
  const wrapper = new DOMNode('div', doc);
  wrapper.classList.add('mall-tile-field-wrapper');
  const fieldEl = new DOMNode('section', doc);
  fieldEl.id = 'mallTileField';
  wrapper.appendChild(fieldEl);
  doc.body.appendChild(wrapper);

  const plane = new DOMNode('aside', doc);
  plane.id = 'accountPlane';
  plane.innerHTML = `
    <div data-reddog-state></div>
    <div data-reddog-identity>
      <img data-account-avatar-img style="display:none" />
      <span data-account-avatar-placeholder></span>
      <span data-account-name></span>
      <span data-account-handle></span>
    </div>
    <div data-reddog-foundups><div data-account-foundups-grid></div></div>
    <div data-reddog-invites>
      <button data-account-invites-toggle type="button"><span data-invite-count></span></button>
      <div data-account-invites-drawer></div>
    </div>
    <div data-reddog-options></div>
    <div data-reddog-concierge></div>
    <button data-account-signout type="button">Sign out</button>
  `;
  const scrim = new DOMNode('div', doc);
  scrim.id = 'accountPlaneScrim';
  const redDogBtn = new DOMNode('button', doc);
  redDogBtn.id = 'redDogBtn';
  doc.body.appendChild(plane);
  doc.body.appendChild(scrim);
  doc.body.appendChild(redDogBtn);

  const winEvents = new Map();
  const emittedCommands = [];
  const dispatchedEvents = [];
  doc.addEventListener('reddog:command', ev => emittedCommands.push(ev.detail));

  class CustomEventShim {
    constructor(type, init = {}) {
      this.type = type;
      this.detail = init.detail;
    }
  }

  const sandbox = {
    console: { log() {}, warn() {}, error() {} },
    URL,
    URLSearchParams,
    TextEncoder,
    Uint8Array,
    Uint32Array,
    Promise,
    Map,
    Set,
    Math,
    Date,
    Number,
    String,
    Array,
    Object,
    JSON,
    Boolean,
    RegExp,
    Error,
    CustomEvent: CustomEventShim,
    encodeURIComponent,
    decodeURIComponent,
    setTimeout,
    clearTimeout,
    requestAnimationFrame: fn => fn(0),
    localStorage,
    sessionStorage,
    document: doc,
    location: {
      origin: 'https://play.foundups.com',
      href: 'https://play.foundups.com/member/',
      pathname: '/member/',
      search: '',
      hash: ''
    },
    history: {
      state: null,
      replaceState(st, _t, url) { this.state = st; if (url) sandbox.location.href = 'https://play.foundups.com' + url; }
    },
    navigation: { type: 'navigate' },
    matchMedia: () => ({ matches: false, addEventListener() {} }),
    IntersectionObserver: class { observe() {} unobserve() {} disconnect() {} },
    ResizeObserver: class { observe() {} disconnect() {} },
    addEventListener(type, fn) {
      if (!winEvents.has(type)) winEvents.set(type, []);
      winEvents.get(type).push(fn);
    },
    removeEventListener(type, fn) {
      if (!winEvents.has(type)) return;
      winEvents.set(type, winEvents.get(type).filter(h => h !== fn));
    },
    dispatchEvent(ev) {
      for (const fn of [...(winEvents.get(ev.type) || [])]) fn(ev);
      if (ev.type === 'pfmall_event') dispatchedEvents.push(ev.detail);
      return true;
    }
  };
  sandbox.window = sandbox;
  sandbox.self = sandbox;
  sandbox.globalThis = sandbox;
  doc.defaultView = sandbox;

  runInNewContext(graphClientSource, sandbox);
  runInNewContext(restoreSource, sandbox);
  runInNewContext(tileFieldSource, sandbox);
  runInNewContext(dispatcherSource, sandbox);
  runInNewContext(conciergeSource, sandbox);

  const catalog = makeSyntheticCatalog();
  sandbox.mallTileField.initialize(catalog);
  sandbox.mallStateRestore.bindAutoSave();

  return {
    sandbox,
    doc,
    plane,
    fieldEl,
    wrapper,
    localStorage,
    sessionStorage,
    localBacking,
    sessionBacking,
    catalog,
    emittedCommands,
    dispatchedEvents,
    redDog: sandbox.redDog,
    tf: sandbox.mallTileField,
    dispatcher: sandbox.pfmallControlDispatcher,
    restore: sandbox.mallStateRestore
  };
}

// ---------- Synthetic Member Identities ----------
const MEMBER_ALPHA = { id: 'usr_syn_w4_alpha_001', username: 'synth_alpha', firstName: 'Alpha' };
const MEMBER_BETA = { id: 'usr_syn_w4_beta_002', username: 'synth_beta', firstName: 'Beta' };

await check('Case 0: Fail closed for unauthenticated guests and spoofed owner/tenant payloads', () => {
  const rt = createRuntime();
  const guestReq = rt.redDog.handleSpokenRequest('create my mall', { channel: 'voice' });
  assert.equal(guestReq.ok, false);
  assert.equal(guestReq.action, 'member_mall_denied');
  assert.equal(guestReq.error.code, 'unauthenticated');

  const dispGuest = rt.dispatcher.dispatch('voice_or_text_intent', { input: 'create my mall', channel: 'voice' });
  assert.equal(dispGuest.status, 'error');
  assert.equal(dispGuest.error.code, 'unauthenticated');
  assert.equal(rt.localStorage.length, 0);

  // Admit Alpha, then try spoofed Beta owner/tenant in request & confirm
  rt.redDog.setMemberAdmission(true);
  rt.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });

  const spoofReq = rt.redDog.handleSpokenRequest('create my mall', {
    channel: 'voice',
    owner: MEMBER_BETA.id
  });
  assert.equal(spoofReq.ok, false);
  assert.equal(spoofReq.error.code, 'owner_tenant_mismatch');

  const spoofTenant = rt.dispatcher.dispatch('request_member_mall', {
    utterance: 'create my mall',
    tenant: 'tenant:' + MEMBER_BETA.id
  });
  assert.equal(spoofTenant.status, 'error');
  assert.equal(spoofTenant.error.code, 'owner_tenant_mismatch');
  assert.deepEqual(plain(rt.redDog.getMemberMalls()), []);
  assert.equal(rt.localStorage.length, 0);
});

const sharedRefreshStorage = new Map();
const sharedRefreshSession = new Map();
let createdAlphaMallId = null;

await check('Case 1: First view — spoken Red Dog request requires explicit confirm & creates one HPC-lineage private Mall', () => {
  const rt = createRuntime({ localBacking: sharedRefreshStorage, sessionBacking: sharedRefreshSession });
  rt.redDog.setMemberAdmission(true);
  rt.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  rt.redDog.open();

  assert.deepEqual(plain(rt.redDog.getMemberMalls()), []);

  const spoken = rt.redDog.handleSpokenRequest('create my private mall called Alpha Cedar Studio', { channel: 'voice' });
  assert.equal(spoken.ok, true);
  assert.equal(spoken.action, 'member_mall_confirm_required');
  assert.equal(spoken.pending, true);
  assert.equal(spoken.alreadyExists, false);
  assert.equal(spoken.proposal.owner, MEMBER_ALPHA.id);
  assert.equal(spoken.proposal.tenant, 'tenant:' + MEMBER_ALPHA.id);
  assert.equal(spoken.proposal.parent_foundup_id, 'hpc');
  assert.deepEqual(plain(spoken.proposal.civic_parent_lineage), ['voteballots', 'hpc']);
  assert.equal(spoken.proposal.visibility, 'private');

  // Zero persistence before confirmation
  assert.deepEqual(plain(rt.redDog.getMemberMalls()), []);

  // Red Dog UI rendered explicit confirm & cancel controls
  const confirmBtn = rt.plane.querySelector('[data-reddog-member-mall-confirm]');
  const cancelBtn = rt.plane.querySelector('[data-reddog-member-mall-cancel]');
  assert.ok(confirmBtn, 'confirm button rendered in Red Dog plane');
  assert.ok(cancelBtn, 'cancel button rendered in Red Dog plane');

  // Click Confirm button in UI
  confirmBtn.fire('click');

  const owned = rt.redDog.getMemberMalls();
  assert.equal(owned.length, 1);
  createdAlphaMallId = owned[0].mall_id;
  assert.equal(owned[0].title, 'Alpha Cedar Studio');
  assert.equal(owned[0].owner, MEMBER_ALPHA.id);
  assert.equal(owned[0].tenant, 'tenant:' + MEMBER_ALPHA.id);
  assert.equal(owned[0].visibility, 'private');
  assert.equal(owned[0].parent_foundup_id, 'hpc');
  assert.deepEqual(plain(owned[0].civic_parent_lineage), ['voteballots', 'hpc']);
  assert.equal(owned[0].reference_architecture, 'hpc');

  // Active first-view projection displays private member Mall banner + tile + Return button
  assert.deepEqual(plain(rt.tf.getFieldScope()), { type: 'member_mall', mallId: createdAlphaMallId });
  assert.equal(rt.tf.getCatalog().length, 1);
  assert.equal(rt.tf.getCatalog()[0].mall_id, createdAlphaMallId);
  const banner = rt.fieldEl.querySelector('[data-member-mall-view="true"]');
  assert.ok(banner, 'member mall view banner mounted');
  assert.equal(banner.getAttribute('data-member-mall-owner'), MEMBER_ALPHA.id);
  assert.equal(banner.getAttribute('data-member-mall-parent'), 'hpc');
  assert.ok(rt.fieldEl.querySelector('[data-member-mall-return="true"]'), 'return-to-caller button rendered');
});

await check('Case 2: Refresh persistence — fresh VM reload preserves Member A private Mall & view', () => {
  // Fresh runtime simulates full page reload sharing localStorage/sessionStorage only
  const rtReload = createRuntime({ localBacking: sharedRefreshStorage, sessionBacking: sharedRefreshSession });
  rtReload.redDog.setMemberAdmission(true);
  rtReload.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  const restored = rtReload.restore.restore();
  assert.equal(restored, true);

  const owned = rtReload.redDog.getMemberMalls();
  assert.equal(owned.length, 1);
  assert.equal(owned[0].mall_id, createdAlphaMallId);
  assert.equal(owned[0].title, 'Alpha Cedar Studio');
  assert.equal(owned[0].parent_foundup_id, 'hpc');
  assert.deepEqual(plain(rtReload.tf.getFieldScope()), { type: 'member_mall', mallId: createdAlphaMallId });
  assert.equal(rtReload.tf.getCatalog().length, 1);
  assert.equal(rtReload.tf.getCatalog()[0].mall_id, createdAlphaMallId);
});

await check('Case 3: Repeat requests — enforces create-exactly-once idempotency', () => {
  const rt = createRuntime({ localBacking: sharedRefreshStorage, sessionBacking: sharedRefreshSession });
  rt.redDog.setMemberAdmission(true);
  rt.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  rt.restore.restore();

  const repeatReq = rt.redDog.handleSpokenRequest('create my mall', { channel: 'voice' });
  assert.equal(repeatReq.ok, true);
  assert.equal(repeatReq.action, 'member_mall_confirm_required');
  assert.equal(repeatReq.alreadyExists, true);
  assert.equal(repeatReq.existingMallId, createdAlphaMallId);

  const repeatConfirm = rt.redDog.confirmMemberMall({ token: repeatReq.token });
  assert.equal(repeatConfirm.ok, true);
  assert.equal(repeatConfirm.created, false);
  assert.equal(repeatConfirm.idempotent, true);
  assert.equal(repeatConfirm.mallCount, 1);
  assert.equal(repeatConfirm.mall.mall_id, createdAlphaMallId);

  // Also test second phrased request + direct dispatcher confirm replay
  const repeatReq2 = rt.dispatcher.dispatch('voice_or_text_intent', {
    input: 'create a new private mall called Duplicate Attempt',
    channel: 'voice'
  });
  assert.equal(repeatReq2.status, 'ok');
  assert.equal(repeatReq2.result.intent.alreadyExists, true);

  const repeatConfirm2 = rt.dispatcher.dispatch('confirm_member_mall', {
    token: repeatReq2.result.intent.token
  });
  assert.equal(repeatConfirm2.status, 'ok');
  assert.equal(repeatConfirm2.result.created, false);
  assert.equal(repeatConfirm2.result.idempotent, true);

  // Extra bare confirm without new request still yields existing single Mall
  const repeatConfirm3 = rt.redDog.confirmMemberMall();
  assert.equal(repeatConfirm3.ok, true);
  assert.equal(repeatConfirm3.created, false);
  assert.equal(repeatConfirm3.idempotent, true);

  assert.equal(rt.redDog.getMemberMalls().length, 1);
  assert.equal(rt.redDog.getMemberMalls()[0].title, 'Alpha Cedar Studio');
});

await check('Case 4: Unrelated-member tenant isolation — Beta cannot read, restore, or open Alpha private Mall', () => {
  // Beta opens SAME browser storage where Alpha left pfmall_mall_state_v1 scoped to Alpha's member_mall
  const rtBeta = createRuntime({ localBacking: sharedRefreshStorage, sessionBacking: sharedRefreshSession });
  rtBeta.redDog.setMemberAdmission(true);
  rtBeta.redDog.setIdentity(MEMBER_BETA, { username: MEMBER_BETA.username });

  // Restore must fail closed against foreign member_mall scope
  const restored = rtBeta.restore.restore();
  assert.equal(restored, false);
  assert.equal(rtBeta.tf.getFieldScope(), null);

  // Beta sees zero member malls
  assert.deepEqual(plain(rtBeta.redDog.getMemberMalls()), []);

  // Direct open of Alpha's mall_id fails closed
  const directOpen = rtBeta.redDog.openMemberMall(createdAlphaMallId);
  assert.equal(directOpen.ok, false);
  assert.equal(directOpen.error.code, 'not_found_or_forbidden');

  // Dispatcher spoof attempt fails closed
  const spoofOpen = rtBeta.dispatcher.dispatch('open_member_mall', {
    mall_id: createdAlphaMallId,
    owner: MEMBER_ALPHA.id,
    tenant: 'tenant:' + MEMBER_ALPHA.id
  });
  assert.equal(spoofOpen.status, 'error');
  assert.equal(spoofOpen.error.code, 'owner_tenant_mismatch');

  // Even calling setFieldScope directly with Alpha's mall_id fails closed
  const scopeRes = rtBeta.tf.setFieldScope({ type: 'member_mall', mallId: createdAlphaMallId });
  assert.equal(scopeRes, false);
  assert.equal(rtBeta.tf.getFieldScope(), null);

  // Beta creating their own private Mall stays strictly isolated from Alpha
  const betaReq = rtBeta.redDog.handleSpokenRequest('create my mall called Beta Workshop', { channel: 'voice' });
  const betaConf = rtBeta.redDog.confirmMemberMall({ token: betaReq.token });
  assert.equal(betaConf.ok, true);
  assert.equal(betaConf.created, true);
  assert.notEqual(betaConf.mall.mall_id, createdAlphaMallId);
  assert.equal(betaConf.mall.owner, MEMBER_BETA.id);
  assert.equal(betaConf.mall.tenant, 'tenant:' + MEMBER_BETA.id);

  // Re-login Alpha: Alpha still has exactly Alpha's untouched Mall
  const rtAlphaCheck = createRuntime({ localBacking: sharedRefreshStorage, sessionBacking: sharedRefreshSession });
  rtAlphaCheck.redDog.setMemberAdmission(true);
  rtAlphaCheck.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  const alphaMalls = rtAlphaCheck.redDog.getMemberMalls();
  assert.equal(alphaMalls.length, 1);
  assert.equal(alphaMalls[0].mall_id, createdAlphaMallId);
  assert.equal(alphaMalls[0].title, 'Alpha Cedar Studio');
});

await check('Case 5: Cancellation — zero creation and zero storage/scope mutation', () => {
  const freshBacking = new Map();
  const freshSession = new Map();
  const rt = createRuntime({ localBacking: freshBacking, sessionBacking: freshSession });
  rt.redDog.setMemberAdmission(true);
  rt.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  rt.redDog.open();

  rt.tf.filterByCategory('civic');
  rt.wrapper.scrollTop = 140;
  const storageBefore = rt.localStorage.snapshot();
  const sessionBefore = rt.sessionStorage.snapshot();
  const scopeBefore = JSON.stringify(rt.tf.getFieldScope());

  const req = rt.redDog.handleSpokenRequest('create private mall called Cancelled Space', { channel: 'voice' });
  assert.equal(req.action, 'member_mall_confirm_required');
  assert.equal(rt.localStorage.snapshot(), storageBefore, 'request staging writes nothing to localStorage');

  const cancelBtn = rt.plane.querySelector('[data-reddog-member-mall-cancel]');
  assert.ok(cancelBtn, 'cancel button rendered');
  cancelBtn.fire('click');

  assert.equal(rt.tf.getPendingMemberMallRequest(), null);
  assert.deepEqual(plain(rt.redDog.getMemberMalls()), []);
  assert.equal(rt.localStorage.snapshot(), storageBefore, 'cancel leaves localStorage identical');
  assert.equal(rt.sessionStorage.snapshot(), sessionBefore, 'cancel leaves sessionStorage identical');
  assert.equal(JSON.stringify(rt.tf.getFieldScope()), scopeBefore, 'cancel preserves active scope');
  assert.equal(rt.wrapper.scrollTop, 140);

  // Also test spoken "cancel" via voice_or_text_intent
  const req2 = rt.dispatcher.dispatch('voice_or_text_intent', { input: 'create my mall', channel: 'voice' });
  assert.equal(req2.result.pending, true);
  const spokenCancel = rt.dispatcher.dispatch('voice_or_text_intent', { input: 'cancel', channel: 'voice' });
  assert.equal(spokenCancel.status, 'ok');
  assert.equal(spokenCancel.result.intent.action, 'member_mall_cancelled');
  assert.deepEqual(plain(rt.redDog.getMemberMalls()), []);
  assert.equal(rt.localStorage.snapshot(), storageBefore);
});

await check('Case 6: Return to caller — preserves both Flat Mall scope/scroll and Fractal Mall focus/lens', () => {
  // 6A: Flat Mall caller state preservation
  const rtFlat = createRuntime();
  rtFlat.redDog.setMemberAdmission(true);
  rtFlat.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  rtFlat.tf.filterBySourceGroup('apps');
  rtFlat.wrapper.scrollTop = 245;
  rtFlat.wrapper.scrollLeft = 12;

  const reqFlat = rtFlat.redDog.handleSpokenRequest('create my mall', { channel: 'voice' });
  const confFlat = rtFlat.redDog.confirmMemberMall({ token: reqFlat.token });
  assert.equal(confFlat.ok, true);
  assert.equal(rtFlat.tf.getFieldScope().type, 'member_mall');

  const returnBtn = rtFlat.fieldEl.querySelector('[data-member-mall-return="true"]');
  assert.ok(returnBtn, 'return button rendered in private Mall view');
  returnBtn.fire('click');

  assert.deepEqual(plain(rtFlat.tf.getFieldScope()), { type: 'source_group', query: 'apps' });
  assert.equal(rtFlat.wrapper.scrollTop, 245);
  assert.equal(rtFlat.wrapper.scrollLeft, 12);

  // 6B: Fractal Mall caller state preservation
  const rtFrac = createRuntime();
  rtFrac.redDog.setMemberAdmission(true);
  rtFrac.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  rtFrac.tf.loadFractalGraph(makeSyntheticFractalGraph(), { forceComputeEtag: true });
  rtFrac.tf.explodeTile('tile:space:hpc');
  rtFrac.tf.setFractalLens('MODE_2_USER_FRACTAL');

  const beforeState = rtFrac.tf.getFractalState();
  assert.equal(beforeState.loaded, true);
  assert.equal(beforeState.currentFocusTileId, 'tile:space:hpc');
  assert.equal(beforeState.lens, 'MODE_2_USER_FRACTAL');

  const reqFrac = rtFrac.dispatcher.dispatch('voice_or_text_intent', { input: 'create my mall', channel: 'voice' });
  assert.equal(reqFrac.status, 'ok');
  const confFrac = rtFrac.dispatcher.dispatch('confirm_member_mall', { token: reqFrac.result.intent.token });
  assert.equal(confFrac.status, 'ok');
  assert.equal(rtFrac.tf.getFractalState().loaded, false, 'switched to private member Mall view');

  const retFrac = rtFrac.dispatcher.dispatch('return_member_mall_caller', {});
  assert.equal(retFrac.status, 'ok');
  assert.equal(retFrac.result.surface, 'fractal_mall');

  const afterState = rtFrac.tf.getFractalState();
  assert.equal(afterState.loaded, true);
  assert.equal(afterState.currentFocusTileId, 'tile:space:hpc');
  assert.equal(afterState.lens, 'MODE_2_USER_FRACTAL');
});

await check('Case 7: Existing HPC reference architecture & foundup_registry remain 100% intact', () => {
  const rt = createRuntime();
  const hpcBefore = JSON.stringify(rt.catalog.find(i => i.foundup_id === 'hpc'));

  rt.redDog.setMemberAdmission(true);
  rt.redDog.setIdentity(MEMBER_ALPHA, { username: MEMBER_ALPHA.username });
  const req = rt.redDog.handleSpokenRequest('create my mall', { channel: 'voice' });
  rt.redDog.confirmMemberMall({ token: req.token });
  rt.redDog.returnToCaller();

  // Clear scope back to full catalog and verify HPC entry + Fractal HPC routing unchanged
  rt.tf.clearFieldScope();
  const hpcAfter = rt.tf.getCatalog().find(i => i.foundup_id === 'hpc');
  assert.equal(JSON.stringify(hpcAfter), hpcBefore, 'HPC catalog entry unchanged');

  rt.tf.loadFractalGraph(makeSyntheticFractalGraph(), { forceComputeEtag: true });
  const hpcNav = rt.dispatcher.dispatch('voice_or_text_intent', { input: 'open hpc', channel: 'voice' });
  assert.equal(hpcNav.status, 'ok');
  assert.equal(hpcNav.result.intent.targetTileId, 'tile:space:hpc');
  assert.equal(rt.tf.getFractalState().currentFocusTileId, 'tile:space:hpc');

  const hpcDisk = registryJson.entities.find(f => f.foundup_id === 'hpc');
  assert.equal(hpcDisk.foundup_id, 'hpc');
  assert.equal(hpcDisk.parent_foundup_id, 'voteballots');
  assert.equal(hpcDisk.mall_entry_status, 'discoverable_only');
});

console.log(`mall_reddog_member_create_vm.mjs: ${checks} passed.`);
