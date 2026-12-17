/**
 * Node VM deterministic unit & E2E journey tests for PlayFoundups Mall Fractal Tile Graph (§9.5 & §9.6).
 *
 * Run:
 *   node public/member/tests/mall_fractal_tile_graph_vm.mjs
 *
 * Covers:
 *   - Self-contained public_mall & 012_architect fixtures (plus optional live public JSON check)
 *   - Public-projection-only enforcer (refuses 012_architect, RED, principal_only; strict ETag/counts/search/links)
 *   - One universal tap law & caller-preserving HPC -> AutoPost -> Back + Alt+Left + hash
 *   - Pubs drill-down (Pubs -> ROC / UnDaoDu / JHR #001-#003), sorting, 012_architect scheduled_asc w/ timezone
 *   - Shared voice/text navigation intent parity & local SpeechRecognition dictation
 *   - 5 Operating Lenses, state badges (GREEN/AMBER/BLUE wireframe/GRAY/architect RED), Glass-Box & Akiya evidence
 *   - Persistent WikiTube player uninterrupted across tile transitions + blocked-playback recovery CTA
 *   - Authenticated UI patch client (201 committed, 200 idempotent_replay, 409 conflict, 401/403, 503, retryLastPatch)
 *   - Dispatcher fractal commands, Service Worker graph/patch caching boundaries, and flat v19/v22 fallback
 */
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const __dirname = dirname(fileURLToPath(import.meta.url));
const memberRoot = dirname(__dirname);
const repoRoot = dirname(dirname(memberRoot));
const moduleProjectionsDir = join(repoRoot, 'modules', 'foundups', 'pfmall', 'projections');

const clientSource = readFileSync(join(memberRoot, 'js', 'mall-tile-graph-client.js'), 'utf8');
const fieldSource = readFileSync(join(memberRoot, 'js', 'mall-tile-field.js'), 'utf8');
const restoreSource = readFileSync(join(memberRoot, 'js', 'mall-state-restore.js'), 'utf8');
const dispatcherSource = readFileSync(join(memberRoot, 'js', 'pfmall-control-dispatcher.js'), 'utf8');
const swSource = readFileSync(join(memberRoot, 'member-sw.js'), 'utf8');
const shellCacheName = swSource.match(/const CACHE_NAME = '(pfmall-member-v\d+)';/)[1];
const graphClientAsset = swSource.match(/'(\/member\/js\/mall-tile-graph-client\.js\?v=\d+)'/)[1];

let checks = 0;
function check(name, fn) {
  return Promise.resolve().then(fn).then(() => {
    checks++;
    console.log('PASS ' + name);
  });
}

// ---------- Bounded DOM & Browser Runtime Fixture ----------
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
  setAttribute(name, value) {
    this.attributes[name] = String(value);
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
      bubbles: true,
      defaultPrevented: false,
      preventDefault() { this.defaultPrevented = true; },
      stopPropagation() { this._stopped = true; },
      ...extra
    };
    for (let cur = this; cur; cur = ev.bubbles && !ev._stopped ? cur.parentElement : null) {
      for (const h of [...(cur.events.get(type) || [])]) h(ev);
    }
    return ev;
  }
  getBoundingClientRect() { return { left: 0, top: 0, width: 120, height: 120, right: 120, bottom: 120 }; }
  focus() { if (this.ownerDocument) this.ownerDocument.activeElement = this; }
}

function createRuntime(opts = {}) {
  const doc = new DOMNode('document');
  doc.ownerDocument = doc;
  doc.readyState = 'complete';
  doc.hidden = false;
  doc.body = new DOMNode('body', doc);
  doc.head = new DOMNode('head', doc);
  doc.appendChild(doc.head);
  doc.appendChild(doc.body);
  doc.activeElement = doc.body;
  doc.createElement = tag => new DOMNode(tag, doc);
  doc.getElementById = id => doc.querySelector('#' + id);

  const wrapper = new DOMNode('div', doc);
  wrapper.classList.add('mall-tile-field-wrapper');
  const fieldEl = new DOMNode('section', doc);
  fieldEl.id = 'mallTileField';
  fieldEl.setAttribute('data-softproto-mount', 'tile-field');
  wrapper.appendChild(fieldEl);
  doc.body.appendChild(wrapper);

  const winEvents = new Map();
  const loc = {
    origin: 'https://play.foundups.com',
    href: 'https://play.foundups.com/member/?fractal=1',
    pathname: '/member/',
    search: '?fractal=1',
    _hash: opts.initialHash || '',
    get hash() { return this._hash; },
    set hash(v) {
      const next = String(v).startsWith('#') ? String(v) : ('#' + v);
      const changed = next !== this._hash;
      this._hash = next;
      if (changed) {
        for (const fn of winEvents.get('hashchange') || []) fn({ newURL: this.href, oldURL: '' });
      }
    }
  };

  const sandbox = {
    console: { log() {}, warn() {}, error() {} },
    URL,
    URLSearchParams,
    TextEncoder,
    Uint8Array,
    Uint32Array,
    Promise,
    Set,
    Map,
    Date,
    Math,
    Number,
    JSON,
    setTimeout,
    clearTimeout,
    setInterval,
    clearInterval,
    document: doc,
    location: loc,
    navigator: { language: 'en-US' },
    innerWidth: opts.innerWidth || 390,
    innerHeight: opts.innerHeight || 844,
    matchMedia: opts.matchMedia || (() => ({ matches: false })),
    getComputedStyle: () => ({ backgroundColor: '#111', gridTemplateColumns: '1fr 1fr 1fr' }),
    Image: class { set src(_v) {} },
    CustomEvent: function(name, init) { this.type = name; this.detail = (init && init.detail) || null; },
    addEventListener(type, fn) {
      if (!winEvents.has(type)) winEvents.set(type, []);
      winEvents.get(type).push(fn);
    },
    dispatchEvent(ev) {
      for (const fn of winEvents.get(ev.type) || []) fn(ev);
      return true;
    }
  };
  function makeMemStorage(backing = new Map()) {
    return {
      getItem: k => (backing.has(String(k)) ? backing.get(String(k)) : null),
      setItem: (k, v) => { backing.set(String(k), String(v)); },
      removeItem: k => { backing.delete(String(k)); },
      clear: () => { backing.clear(); },
      _map: backing
    };
  }
  sandbox.localStorage = opts.localStorage || makeMemStorage();
  sandbox.sessionStorage = opts.sessionStorage || makeMemStorage();
  if (opts.performance !== undefined) {
    if (opts.performance) sandbox.performance = opts.performance;
  } else if (typeof globalThis.performance !== 'undefined') {
    sandbox.performance = globalThis.performance;
  }
  if (opts.SpeechRecognition) sandbox.SpeechRecognition = opts.SpeechRecognition;
  if (opts.fetchImpl) sandbox.fetch = opts.fetchImpl;
  sandbox.window = sandbox;
  sandbox.globalThis = sandbox;

  runInNewContext(clientSource, sandbox, { filename: 'mall-tile-graph-client.js' });
  runInNewContext(fieldSource, sandbox, { filename: 'mall-tile-field.js' });
  runInNewContext(restoreSource, sandbox, { filename: 'mall-state-restore.js' });
  runInNewContext(dispatcherSource, sandbox, { filename: 'pfmall-control-dispatcher.js' });

  return { sandbox, doc, wrapper, fieldEl, loc, winEvents };
}

// ---------- Self-Contained Deterministic Graph Fixtures ----------
function makeTile(overrides) {
  return Object.assign({
    tile_id: 'tile:unknown',
    display_name: 'Untitled',
    rename_history: [],
    tile_kind: 'system_cube',
    visibility_scope: 'public',
    owner_namespace: 'foundups_core',
    parent_tile_id: 'tile:mall:root',
    children_tile_ids: [],
    dag_edges: {
      imports_tiles: [],
      used_by_foundups: [],
      reusable_candidates: [],
      oss_candidates: [],
      cross_links: [],
      collection_refs: []
    },
    lifecycle: {
      state: 'GREEN',
      state_label: 'LIVE_VERIFIED',
      inbound_ast_imports: 0,
      has_entrypoint: false,
      contracts_present: [],
      drift_flags: []
    },
    wsp15_canonical: { applicable: false, mps: null, priority_band: 'N/A' },
    mall_rescue_score: null,
    rescue_axes: null,
    commercial_lens: { monetization_class: 'internal_infra', licensable_standalone: false, investor_summary: '' },
    action_target: {},
    domain_override_manifest: { override_type: 'none', payload: {} },
    evidence_status: 'verified_repo_or_receipt',
    search_keywords: [],
    author_aliases: [],
    metadata: {}
  }, overrides);
}

function buildArchitectFixture() {
  const tiles = {
    'tile:mall:root': makeTile({
      tile_id: 'tile:mall:root',
      display_name: 'PlayFoundups Mall',
      parent_tile_id: null,
      children_tile_ids: ['tile:pubs:root', 'tile:space:hpc', 'tile:investor:root', 'tile:market:japan_akiya', 'tile:stream:root', 'tile:sys:simulator', 'tile:mod:red_orphan'],
      search_keywords: ['PlayFoundups', 'Mall']
    }),
    'tile:pubs:root': makeTile({
      tile_id: 'tile:pubs:root',
      display_name: 'Pubs (Opus, Papers, JHR & Series)',
      tile_kind: 'opus_series',
      children_tile_ids: ['tile:opus:roc', 'tile:opus:undaodu_linkedin', 'tile:opus:jhr', 'tile:opus:papers'],
      search_keywords: ['pubs', 'publications']
    }),
    'tile:opus:roc': makeTile({
      tile_id: 'tile:opus:roc',
      display_name: 'Return on Compute (ROC)',
      tile_kind: 'opus_series',
      parent_tile_id: 'tile:pubs:root',
      children_tile_ids: ['tile:opus:roc.issue_1', 'tile:opus:roc.roi_to_roc_baseline'],
      action_target: { primary_url: 'https://www.linkedin.com/newsletters/7448137996484182016/' },
      search_keywords: ['Return on Compute', 'ROC'],
      author_aliases: ['UnDaoDu']
    }),
    'tile:opus:roc.issue_1': makeTile({
      tile_id: 'tile:opus:roc.issue_1',
      display_name: 'ROC Edition #1 — Compute Economics',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:roc',
      action_target: { primary_url: 'https://www.linkedin.com/newsletters/7448137996484182016/' },
      search_keywords: ['Return on Compute', 'ROC'],
      author_aliases: ['UnDaoDu'],
      metadata: { published_date: '2026-09-01', editorial_stage: 'APPROVED' }
    }),
    'tile:opus:roc.roi_to_roc_baseline': makeTile({
      tile_id: 'tile:opus:roc.roi_to_roc_baseline',
      display_name: 'ROI to RoC Baseline (Private)',
      tile_kind: 'opus_item',
      visibility_scope: 'principal_only',
      parent_tile_id: 'tile:opus:roc',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: ['metadata_only_private'] },
      metadata: { editorial_stage: 'HISTORICAL_CORPUS_BASELINE' }
    }),
    'tile:opus:undaodu_linkedin': makeTile({
      tile_id: 'tile:opus:undaodu_linkedin',
      display_name: 'UnDaoDu — LinkedIn Articles & Papers',
      tile_kind: 'opus_series',
      parent_tile_id: 'tile:pubs:root',
      children_tile_ids: ['tile:opus:linkedin.personal_undaodu.1'],
      dag_edges: { imports_tiles: [], used_by_foundups: [], reusable_candidates: [], oss_candidates: [], cross_links: [], collection_refs: ['tile:opus:jhr.001', 'tile:opus:jhr.003'] },
      search_keywords: ['UnDaoDu', 'LinkedIn'],
      author_aliases: ['UnDaoDu', 'Michael J. Trout']
    }),
    'tile:opus:linkedin.personal_undaodu.1': makeTile({
      tile_id: 'tile:opus:linkedin.personal_undaodu.1',
      display_name: 'Why Autonomous Systems Need Proof of Benefit',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:undaodu_linkedin',
      action_target: { primary_url: 'https://www.linkedin.com/pulse/proof-of-benefit-undaodu' },
      search_keywords: ['UnDaoDu', 'Proof of Benefit'],
      author_aliases: ['UnDaoDu'],
      metadata: { published_date: '2026-08-20', editorial_stage: 'APPROVED' }
    }),
    'tile:opus:jhr': makeTile({
      tile_id: 'tile:opus:jhr',
      display_name: 'Japan Hyperscaler Report (JHR)',
      tile_kind: 'opus_series',
      parent_tile_id: 'tile:pubs:root',
      children_tile_ids: ['tile:opus:jhr.001', 'tile:opus:jhr.002', 'tile:opus:jhr.003', 'tile:opus:jhr.004', 'tile:opus:jhr.synthetic_scheduled_fixture'],
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: [] },
      search_keywords: ['Japan Hyperscaler Report', 'JHR'],
      author_aliases: ['UnDaoDu']
    }),
    'tile:opus:jhr.001': makeTile({
      tile_id: 'tile:opus:jhr.001',
      display_name: 'JHR #001 — Hyperscalers Have Arrived in Japan',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:jhr',
      action_target: { primary_url: 'https://esingularity.ai/reports/jhr#jhr-001' },
      search_keywords: ['JHR', 'JHR-001'],
      author_aliases: ['UnDaoDu'],
      metadata: {
        published_date: '2026-09-10',
        published_at_utc: '2026-09-14T06:05:33Z',
        editorial_stage: 'APPROVED',
        per_destination_evidence: {
          website: { status: 'VERIFIED_LIVE', url: 'https://esingularity.ai/reports/jhr#jhr-001', observed_on: '2026-11-16' },
          linkedin: { status: 'VERIFIED_LIVE', url: 'https://www.linkedin.com/pulse/hyperscalers-have-arrived-japan-foundups-hb8tc', observed_on: '2026-11-16' }
        }
      }
    }),
    'tile:opus:jhr.002': makeTile({
      tile_id: 'tile:opus:jhr.002',
      display_name: 'JHR #002 — Why Fukui Needs AI Koban',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:jhr',
      action_target: { primary_url: 'https://esingularity.ai/reports/jhr#jhr-002' },
      search_keywords: ['JHR', 'JHR-002'],
      author_aliases: ['UnDaoDu'],
      metadata: { published_date: '2026-09-18', published_at_utc: '2026-09-18T06:00:00Z', editorial_stage: 'APPROVED' }
    }),
    'tile:opus:jhr.003': makeTile({
      tile_id: 'tile:opus:jhr.003',
      display_name: '誰が日本の「AI田んぼ」を持つのか',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:jhr',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: ['website_archive_mismatch_observed_2026-11-16'] },
      action_target: { primary_url: 'https://jp.linkedin.com/pulse/jhr-003' },
      search_keywords: ['JHR', 'JHR-003', 'Japan Hyperscaler Report'],
      author_aliases: ['UnDaoDu'],
      metadata: {
        english_title: 'Who Owns Japan AI Rice Fields',
        published_date: '2026-09-29',
        published_at_utc: '2026-09-29T03:20:52Z',
        observed_on: '2026-11-16',
        editorial_stage: 'APPROVED',
        per_destination_evidence: {
          website: { status: 'UNVERIFIED', url: 'https://esingularity.ai/reports/jhr#jhr-003', observed_on: '2026-11-16' },
          linkedin: { status: 'VERIFIED_LIVE', url: 'https://jp.linkedin.com/pulse/jhr-003', verified_at: '2026-11-16T12:49Z' }
        }
      }
    }),
    'tile:opus:jhr.004': makeTile({
      tile_id: 'tile:opus:jhr.004',
      display_name: 'JHR #004 (Private Unapproved Draft)',
      tile_kind: 'opus_item',
      visibility_scope: 'principal_only',
      parent_tile_id: 'tile:opus:jhr',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: ['metadata_only_private'] },
      metadata: { editorial_stage: 'DRAFT' }
    }),
    'tile:opus:jhr.synthetic_scheduled_fixture': makeTile({
      tile_id: 'tile:opus:jhr.synthetic_scheduled_fixture',
      display_name: 'Synthetic Scheduled JHR Fixture',
      tile_kind: 'socket_slot',
      visibility_scope: 'principal_only',
      parent_tile_id: 'tile:opus:jhr',
      lifecycle: { state: 'BLUE', state_label: 'PLANNED_SOCKET', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: [] },
      metadata: {
        editorial_stage: 'SCHEDULED_VERIFIED',
        scheduled_release_at: '2026-12-01T09:00:00+09:00',
        timezone: 'Asia/Tokyo',
        is_synthetic_fixture: true
      }
    }),
    'tile:opus:papers': makeTile({
      tile_id: 'tile:opus:papers',
      display_name: 'Research Papers & Empirical Records',
      tile_kind: 'opus_series',
      parent_tile_id: 'tile:pubs:root',
      children_tile_ids: ['tile:opus:papers.resp_quantum_self_reference.md', 'tile:opus:papers.cmst_geometry_bridge_lite.md'],
      search_keywords: ['papers', 'all papers', 'research']
    }),
    'tile:opus:papers.resp_quantum_self_reference.md': makeTile({
      tile_id: 'tile:opus:papers.resp_quantum_self_reference.md',
      display_name: 'The Bell State of AI (rESP v3.4.1)',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:papers',
      evidence_status: 'claim_requires_independent_evidence',
      action_target: { primary_url: 'https://github.com/FOUNDUPS/Foundups-Agent/blob/main/WSP_knowledge/docs/Papers/rESP_Quantum_Self_Reference.md' },
      search_keywords: ['rESP', 'papers', 'all papers'],
      author_aliases: ['UnDaoDu'],
      metadata: { published_date: '2026-10-04', editorial_stage: 'REPO_TRACKED' }
    }),
    'tile:opus:papers.cmst_geometry_bridge_lite.md': makeTile({
      tile_id: 'tile:opus:papers.cmst_geometry_bridge_lite.md',
      display_name: 'CMST Geometry Bridge Lite',
      tile_kind: 'opus_item',
      parent_tile_id: 'tile:opus:papers',
      search_keywords: ['CMST', 'papers'],
      metadata: { published_date: '2026-09-02', editorial_stage: 'REPO_TRACKED' }
    }),
    'tile:space:hpc': makeTile({
      tile_id: 'tile:space:hpc',
      display_name: 'Hasan Piker Coalition (HPC)',
      tile_kind: 'community_fractal',
      owner_namespace: 'hpc_coalition',
      children_tile_ids: ['tile:space:hpc.schumerout', 'tile:space:hpc.vote'],
      dag_edges: { imports_tiles: ['tile:engine:autopost'], used_by_foundups: [], reusable_candidates: [], oss_candidates: [], cross_links: ['tile:engine:autopost'], collection_refs: [] },
      search_keywords: ['HPC', 'SchumerOUT']
    }),
    'tile:space:hpc.schumerout': makeTile({
      tile_id: 'tile:space:hpc.schumerout',
      display_name: 'SchumerOUT',
      tile_kind: 'wikitube_stream',
      owner_namespace: 'hpc_coalition',
      parent_tile_id: 'tile:space:hpc',
      children_tile_ids: ['tile:space:hpc.schumerout.clip1'],
      search_keywords: ['HPC', 'SchumerOUT']
    }),
    'tile:space:hpc.schumerout.clip1': makeTile({
      tile_id: 'tile:space:hpc.schumerout.clip1',
      display_name: 'SchumerOUT Clip 1',
      tile_kind: 'wikitube_stream',
      owner_namespace: 'hpc_coalition',
      parent_tile_id: 'tile:space:hpc.schumerout',
      action_target: { primary_url: 'https://www.youtube.com/shorts/iJuguXpbRR4' },
      metadata: { video_id: 'iJuguXpbRR4', embed_url: 'https://www.youtube.com/embed/iJuguXpbRR4', source_url: 'https://www.youtube.com/shorts/iJuguXpbRR4' }
    }),
    'tile:space:hpc.vote': makeTile({
      tile_id: 'tile:space:hpc.vote',
      display_name: 'HPC Vote Action',
      tile_kind: 'foundup_venture',
      owner_namespace: 'hpc_coalition',
      parent_tile_id: 'tile:space:hpc',
      action_target: { primary_url: 'https://vote.foundups.com/' }
    }),
    'tile:investor:root': makeTile({
      tile_id: 'tile:investor:root',
      display_name: 'Investor & Licensable Portfolio',
      tile_kind: 'foundup_venture',
      children_tile_ids: ['tile:engine:autopost']
    }),
    'tile:engine:autopost': makeTile({
      tile_id: 'tile:engine:autopost',
      display_name: 'AutoPost (External Camera & Distribution Engine)',
      tile_kind: 'licensable_engine',
      parent_tile_id: 'tile:investor:root',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: true, contracts_present: [], drift_flags: ['external_repo_unprobed'] },
      dag_edges: { imports_tiles: [], used_by_foundups: ['tile:space:hpc'], reusable_candidates: [], oss_candidates: [], cross_links: ['tile:space:hpc'], collection_refs: [] },
      evidence_status: 'claim_requires_independent_evidence',
      action_target: { primary_url: 'https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/', interface_doc: 'modules/foundups/pfmall/AUTOPOST_ITEM_CAPTURE_HANDOFF.md' },
      domain_override_manifest: {
        override_type: 'autopost_license',
        payload: { supported_channels: ['youtube_shorts', 'x_twitter'], license_tier: 'partner_override', consuming_fractals_count: 2 }
      },
      search_keywords: ['AutoPost', 'camera']
    }),
    'tile:market:japan_akiya': makeTile({
      tile_id: 'tile:market:japan_akiya',
      display_name: 'FoundUp House Market — Japan Akiya (空き家)',
      tile_kind: 'market_override',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: [] },
      children_tile_ids: ['tile:market:japan_akiya.fukui.wakasa.fukui-87'],
      evidence_status: 'claim_requires_independent_evidence',
      search_keywords: ['Akiya', 'Japan Akiya', 'Fukui']
    }),
    'tile:market:japan_akiya.fukui.wakasa.fukui-87': makeTile({
      tile_id: 'tile:market:japan_akiya.fukui.wakasa.fukui-87',
      display_name: 'Farmhouse in Wakasa',
      tile_kind: 'market_override',
      parent_tile_id: 'tile:market:japan_akiya',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: [] },
      evidence_status: 'claim_requires_independent_evidence',
      domain_override_manifest: {
        override_type: 'akiya_property',
        payload: {
          price_jpy: 800000,
          land_area_m2: 253.26,
          building_area_m2: 161.46,
          last_checked: '2026-10-17',
          land_tax_1_6_shield_status: 'unknown',
          inheritance_reg_2027_status: 'unknown',
          availability: { source_status: 'source_listed', broker_availability_confirmed: false },
          source_url: 'https://akiya.pref.fukui.lg.jp/webroot/public/estate/detail/87'
        }
      },
      search_keywords: ['Wakasa', 'Akiya']
    }),
    'tile:stream:root': makeTile({
      tile_id: 'tile:stream:root',
      display_name: 'WikiTube Continuous Stream',
      tile_kind: 'wikitube_stream',
      children_tile_ids: ['tile:stream:wikitube_featured'],
      search_keywords: ['WikiTube']
    }),
    'tile:stream:wikitube_featured': makeTile({
      tile_id: 'tile:stream:wikitube_featured',
      display_name: 'WikiTube Featured Stream',
      tile_kind: 'wikitube_stream',
      parent_tile_id: 'tile:stream:root',
      domain_override_manifest: {
        override_type: 'wikitube_playlist',
        payload: {
          autoplay_continuous: true,
          loop_mode: 'sequence',
          ordered_segments: [
            { segment_id: 'seg:1', video_id: 'JFp2l1fnf_4', title: 'Segment One', embed_url: 'https://www.youtube.com/embed/JFp2l1fnf_4', source_url: 'https://www.youtube.com/shorts/JFp2l1fnf_4' },
            { segment_id: 'seg:2', video_id: 'iJuguXpbRR4', title: 'Segment Two', embed_url: 'https://www.youtube.com/embed/iJuguXpbRR4', source_url: 'https://www.youtube.com/shorts/iJuguXpbRR4' }
          ]
        }
      },
      search_keywords: ['WikiTube', 'playlist']
    }),
    'tile:sys:simulator': makeTile({
      tile_id: 'tile:sys:simulator',
      display_name: 'FoundUps Simulator',
      tile_kind: 'system_cube',
      lifecycle: { state: 'AMBER', state_label: 'IN_PROGRESS_OR_DRIFT', inbound_ast_imports: 5, has_entrypoint: true, contracts_present: ['INTERFACE.md'], drift_flags: ['open_socket:export_adapter'] },
      children_tile_ids: ['tile:sub:simulator.cabr_flow_router', 'tile:socket:simulator.export_adapter'],
      dag_edges: { imports_tiles: [], used_by_foundups: [], reusable_candidates: ['tile:mod:communication.moltbot_bridge'], oss_candidates: [], cross_links: [], collection_refs: [] },
      wsp15_canonical: { applicable: true, complexity: 5, importance: 5, deferability: 5, impact: 5, mps: 20, priority_band: 'P0' },
      mall_rescue_score: 86,
      action_target: { interface_doc: 'modules/foundups/simulator/INTERFACE.md', repo_path: 'modules/foundups/simulator' },
      search_keywords: ['Simulator', 'CABR']
    }),
    'tile:sub:simulator.cabr_flow_router': makeTile({
      tile_id: 'tile:sub:simulator.cabr_flow_router',
      display_name: 'simulator.cabr_flow_router',
      tile_kind: 'code_module',
      parent_tile_id: 'tile:sys:simulator',
      dag_edges: { imports_tiles: [], used_by_foundups: [], reusable_candidates: ['tile:mod:foundups.pfmall'], oss_candidates: [], cross_links: [], collection_refs: [] },
      wsp15_canonical: { applicable: true, complexity: 4, importance: 4, deferability: 3, impact: 4, mps: 15, priority_band: 'P1' },
      mall_rescue_score: 89,
      action_target: { interface_doc: 'modules/foundups/simulator/INTERFACE.md', repo_path: 'modules/foundups/simulator/economics/cabr_flow_router.py' },
      metadata: {
        open_sockets: [
          { socket_id: 'seam:simulator:export_adapter', status: 'PLANNED_OR_OPEN', summary: 'Connect SimulatorStateProvider' }
        ]
      },
      search_keywords: ['CABR', 'router']
    }),
    'tile:socket:simulator.export_adapter': makeTile({
      tile_id: 'tile:socket:simulator.export_adapter',
      display_name: 'simulator.export_adapter (BLUE Socket)',
      tile_kind: 'socket_slot',
      visibility_scope: 'principal_only',
      parent_tile_id: 'tile:sys:simulator',
      lifecycle: { state: 'BLUE', state_label: 'PLANNED_SOCKET', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: [] },
      wsp15_canonical: { applicable: true, complexity: 3, importance: 5, deferability: 4, impact: 5, mps: 17, priority_band: 'P0' },
      mall_rescue_score: 81
    }),
    'tile:mod:foundups.pfmall': makeTile({
      tile_id: 'tile:mod:foundups.pfmall',
      display_name: 'foundups.pfmall',
      tile_kind: 'code_module',
      parent_tile_id: null,
      action_target: { interface_doc: 'modules/foundups/pfmall/INTERFACE.md', repo_path: 'modules/foundups/pfmall' }
    }),
    'tile:mod:red_orphan': makeTile({
      tile_id: 'tile:mod:red_orphan',
      display_name: 'red_orphan_candidate',
      tile_kind: 'code_module',
      visibility_scope: 'principal_only',
      lifecycle: { state: 'RED', state_label: 'ORPHANED_OR_BROKEN', inbound_ast_imports: 0, has_entrypoint: false, contracts_present: [], drift_flags: ['6_channel_zero_coupling_candidate'] }
    })
  };

  return {
    schema_version: 'fractal_tile_graph.v1',
    scope: '012_architect',
    graph_etag: 'arch-etag-001',
    public_graph_etag: 'pub-etag-placeholder',
    root_tile_id: 'tile:mall:root',
    tiles
  };
}

function projectPublicFixture(archGraph) {
  const pubIds = new Set(Object.keys(archGraph.tiles).filter(id => {
    const t = archGraph.tiles[id];
    return t.visibility_scope === 'public' && t.lifecycle.state !== 'RED';
  }));
  const pubTiles = {};
  for (const id of [...pubIds].sort()) {
    const t = JSON.parse(JSON.stringify(archGraph.tiles[id]));
    t.children_tile_ids = t.children_tile_ids.filter(c => pubIds.has(c));
    for (const ef of ['imports_tiles', 'reusable_candidates', 'cross_links', 'collection_refs']) {
      t.dag_edges[ef] = t.dag_edges[ef].filter(x => pubIds.has(x));
    }
    pubTiles[id] = t;
  }
  return {
    schema_version: 'fractal_tile_graph.v1',
    scope: 'public_mall',
    graph_etag: 'pub-etag-from-fixture',
    public_graph_etag: 'pub-etag-from-fixture',
    root_tile_id: 'tile:mall:root',
    counts: { total_tiles: 99999 }, // Intentionally bogus to prove client recomputes strictly from tiles!
    tiles: pubTiles
  };
}

// ---------- Tests ----------

await check('1. Public-projection-only enforcer rejects 012_architect, RED, principal_only & derives counts/ETag/links from tiles alone', () => {
  const rt = createRuntime();
  const client = rt.sandbox.mallTileGraphClient;
  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);

  assert.throws(() => client.assertPublicProjection(arch), /012_architect/);
  assert.throws(() => rt.sandbox.mallTileField.loadFractalGraph(arch), /012_architect/);

  // Injecting a RED tile into a scope='public_mall' payload must be rejected
  const leakedRed = projectPublicFixture(arch);
  leakedRed.tiles['tile:bad:red'] = makeTile({ tile_id: 'tile:bad:red', lifecycle: { state: 'RED', state_label: 'ORPHANED_OR_BROKEN' } });
  assert.throws(() => client.assertPublicProjection(leakedRed), /RED/);

  // Injecting a principal_only tile into scope='public_mall' must be rejected
  const leakedPrivate = projectPublicFixture(arch);
  leakedPrivate.tiles['tile:opus:jhr.004'] = JSON.parse(JSON.stringify(arch.tiles['tile:opus:jhr.004']));
  assert.throws(() => client.assertPublicProjection(leakedPrivate), /principal_only/);

  // Spoofed counts / graph_etag are ignored in favor of tiles-derived truth
  const counts = client.getPublicCounts(pub);
  assert.equal(counts.total_tiles, Object.keys(pub.tiles).length);
  assert.notEqual(counts.total_tiles, 99999);
  assert.equal(counts.by_state.RED || 0, 0);

  // Links only resolve for public tiles
  assert.equal(client.getPublicTileLink(pub, 'tile:opus:jhr.003'), '#tile:tile:opus:jhr.003');
  assert.equal(client.getPublicTileLink(pub, 'tile:opus:jhr.004'), null);
  assert.equal(client.getPublicTileLink(pub, 'tile:mod:red_orphan'), null);

  // Private mutation outside public_mall leaves computed public ETag byte-identical
  const archMutated = buildArchitectFixture();
  archMutated.tiles['tile:opus:jhr.004'].display_name = 'Mutated Private Draft';
  const pubAfterPrivate = projectPublicFixture(archMutated);
  assert.equal(client.getPublicGraphEtag(pub), client.getPublicGraphEtag(pubAfterPrivate));

  // Public tile search never exposes private titles
  const jhrHits = client.publicSearch(pub, 'JHR');
  assert.equal(jhrHits.some(h => h.tile_id === 'tile:opus:jhr.004'), false);
  assert.equal(jhrHits.some(h => h.tile_id === 'tile:opus:jhr.synthetic_scheduled_fixture'), false);
});

await check('2. Shared voice/text navigation intent parity across required phrases and local SpeechRecognition', async () => {
  let activeRecognizer = null;
  class FakeLocalSpeechRecognition {
    static async available(opts) { return opts && opts.processLocally ? 'available' : 'unavailable'; }
    constructor() { this.lang = 'en-US'; this.processLocally = false; activeRecognizer = this; }
    start() { if (this.onstart) this.onstart(); }
    stop() { if (this.onend) this.onend(); }
    abort() {}
  }
  FakeLocalSpeechRecognition.prototype.processLocally = false;

  const rt = createRuntime({ SpeechRecognition: FakeLocalSpeechRecognition });
  const tf = rt.sandbox.mallTileField;
  const client = rt.sandbox.mallTileGraphClient;
  const pub = projectPublicFixture(buildArchitectFixture());
  tf.loadFractalGraph(pub);

  const expectedTargets = [
    ['all papers', 'tile:opus:papers', 'explode'],
    ['show me all papers!', 'tile:opus:papers', 'explode'],
    ['UnDaoDu', 'tile:opus:undaodu_linkedin', 'explode'],
    ['Return on Compute', 'tile:opus:roc', 'explode'],
    ['ROC', 'tile:opus:roc', 'explode'],
    ['Japan Hyperscaler Report', 'tile:opus:jhr', 'explode'],
    ['JHR', 'tile:opus:jhr', 'explode'],
    ['HPC', 'tile:space:hpc', 'explode'],
    ['SchumerOUT', 'tile:space:hpc', 'explode'],
    ['AutoPost', 'tile:engine:autopost', 'inspect'],
    ['Akiya', 'tile:market:japan_akiya', 'explode'],
    ['Japan Akiya', 'tile:market:japan_akiya', 'explode'],
    ['Simulator', 'tile:sys:simulator', 'explode'],
    ['back', null, 'back'],
    ['go back', null, 'back']
  ];

  for (const [phrase, expectedId, expectedAction] of expectedTargets) {
    const v = client.resolveNavigationIntent(pub, phrase, 'voice');
    const t = client.resolveNavigationIntent(pub, phrase, 'text');
    assert.equal(v.action, expectedAction, `voice action for "${phrase}"`);
    assert.equal(v.targetTileId, expectedId, `voice target for "${phrase}"`);
    assert.deepEqual(
      { action: v.action, targetTileId: v.targetTileId, matchedTileIds: v.matchedTileIds, lens: v.lens },
      { action: t.action, targetTileId: t.targetTileId, matchedTileIds: t.matchedTileIds, lens: t.lens },
      `voice/text parity failed for "${phrase}"`
    );
  }

  // Test UI dictation button parity vs form submission
  const dictateBtn = rt.doc.querySelector('[data-fractal-dictate]');
  dictateBtn.fire('click');
  await new Promise(r => setTimeout(r, 10));
  assert.ok(activeRecognizer && activeRecognizer.processLocally === true, 'local SpeechRecognition initialized');
  activeRecognizer.onresult({ results: [[{ transcript: 'all papers' }]] });
  const voiceState = tf.getFractalState();
  assert.equal(voiceState.currentFocusTileId, 'tile:opus:papers');

  tf.explodeTile('tile:mall:root');
  const input = rt.doc.querySelector('[data-fractal-search-input]');
  input.value = 'all papers';
  rt.doc.querySelector('.fractal-search-row').fire('submit');
  const textState = tf.getFractalState();
  assert.equal(textState.currentFocusTileId, voiceState.currentFocusTileId);
  assert.equal(textState.lens, voiceState.lens);
});

await check('3. Caller-preserving HPC -> AutoPost -> Back navigation, Alt+Left, breadcrumbs & hash sync', () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  const pub = projectPublicFixture(buildArchitectFixture());
  tf.loadFractalGraph(pub);

  // Enter HPC
  const hpcCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:space:hpc"]');
  assert.ok(hpcCard, 'HPC card rendered at root');
  hpcCard.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc');
  assert.equal(rt.loc.hash, '#tile:tile:space:hpc');

  // Verify HPC renders both children AND cross-linked AutoPost
  const autoPostCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:engine:autopost"]');
  assert.ok(autoPostCard, 'cross-linked AutoPost card displayed inside HPC');
  assert.equal(autoPostCard.dataset.crossLink, 'true');

  // Click cross-linked AutoPost (whose canonical parent_tile_id is tile:investor:root!)
  autoPostCard.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:engine:autopost');
  assert.equal(rt.loc.hash, '#tile:tile:engine:autopost');
  assert.equal(tf.getNavigationStack().at(-1).tileId, 'tile:space:hpc');

  // Leaf surface displays AutoPost evidence warning & AMBER badge
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leaf.hidden, false);
  assert.match(leaf.innerHTML, /claim_requires_independent_evidence/);
  assert.match(leaf.innerHTML, /AMBER IN_PROGRESS_OR_DRIFT/);

  // Back button returns strictly to tile:space:hpc (not tile:investor:root!)
  rt.doc.querySelector('[data-fractal-back]').fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc');
  assert.equal(rt.loc.hash, '#tile:tile:space:hpc');
  assert.equal(leaf.hidden, true);

  // Re-enter AutoPost and test Alt+Left keyboard back
  rt.doc.querySelector('.fractal-tile[data-tile-id="tile:engine:autopost"]').fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:engine:autopost');
  rt.doc.fire('keydown', { key: 'ArrowLeft', altKey: true });
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc');

  // Voice/text 'back' returns from HPC to root
  const backIntent = tf.applyVoiceOrTextIntent('go back', 'voice');
  assert.equal(backIntent.action, 'back');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:mall:root');
});

await check('4. Pubs drill-down (ROC, UnDaoDu, JHR #003 per-destination evidence), sorting & 012_architect scheduled view', () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);
  tf.loadFractalGraph(pub);

  tf.explodeTile('tile:pubs:root');
  tf.explodeTile('tile:opus:jhr');

  const jhrTiles = rt.doc.querySelectorAll('.fractal-tile').map(el => el.dataset.tileId);
  assert.deepEqual(jhrTiles, ['tile:opus:jhr.001', 'tile:opus:jhr.002', 'tile:opus:jhr.003']);
  assert.equal(jhrTiles.includes('tile:opus:jhr.004'), false, 'private JHR #004 absent in public');

  // Pubs sort: published_desc vs published_asc vs title_asc
  tf.setFractalSort('published_desc');
  assert.deepEqual(
    rt.doc.querySelectorAll('.fractal-tile').map(el => el.dataset.tileId),
    ['tile:opus:jhr.003', 'tile:opus:jhr.002', 'tile:opus:jhr.001']
  );
  tf.setFractalSort('published_asc');
  assert.deepEqual(
    rt.doc.querySelectorAll('.fractal-tile').map(el => el.dataset.tileId),
    ['tile:opus:jhr.001', 'tile:opus:jhr.002', 'tile:opus:jhr.003']
  );
  // scheduled_asc forbidden in public_mall
  assert.throws(() => tf.setFractalSort('scheduled_asc'), /012_architect/);

  // Inspect JHR #003 -> website UNVERIFIED vs linkedin VERIFIED_LIVE + 2026-11-16
  rt.doc.querySelector('.fractal-tile[data-tile-id="tile:opus:jhr.003"]').fire('click');
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leaf.hidden, false);
  assert.match(leaf.innerHTML, /website[\s\S]*UNVERIFIED/);
  assert.match(leaf.innerHTML, /linkedin[\s\S]*VERIFIED_LIVE/);
  assert.match(leaf.innerHTML, /2026-11-16/);

  // Authorized 012_architect session exposes scheduled_asc w/ Asia/Tokyo timezone and RED badge
  tf.loadFractalGraph(arch, { allowArchitect: true, sessionScope: '012_architect' });
  tf.explodeTile('tile:opus:jhr');
  tf.setFractalSort('scheduled_asc');
  const schedEl = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:opus:jhr.synthetic_scheduled_fixture"]');
  assert.ok(schedEl, 'synthetic scheduled fixture rendered in 012_architect');
  assert.match(schedEl.innerHTML, /Asia\/Tokyo/);
  assert.match(schedEl.innerHTML, /BLUE PLANNED_SOCKET/);

  // RED tile rendered only in 012_architect
  tf.explodeTile('tile:mall:root');
  const redEl = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:mod:red_orphan"]');
  assert.ok(redEl);
  assert.match(redEl.innerHTML, /RED ORPHANED_OR_BROKEN/);
});

await check('5. 5 operating lenses, glass-box co-building, and Akiya independent-evidence warning', () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  const pub = projectPublicFixture(buildArchitectFixture());
  tf.loadFractalGraph(pub);

  for (const lens of ['MODE_1_COBUILD', 'MODE_2_USER_FRACTAL', 'MODE_3_INVESTOR_LICENSE', 'MODE_4_MARKET_OVERRIDE', 'MODE_5_WIKITUBE_STREAM', 'ALL']) {
    assert.equal(tf.setFractalLens(lens), true);
    assert.equal(tf.getFractalLens(), lens);
  }

  // Co-Build Glass-Box check
  tf.setFractalLens('MODE_1_COBUILD');
  tf.explodeTile('tile:sys:simulator');
  rt.doc.querySelector('.fractal-tile[data-tile-id="tile:sub:simulator.cabr_flow_router"]').fire('click');
  const leafHtml = rt.doc.getElementById('fractalLeafSurface').innerHTML;
  assert.match(leafHtml, /modules\/foundups\/simulator\/INTERFACE\.md/);
  assert.match(leafHtml, /seam:simulator:export_adapter/);
  assert.match(leafHtml, /tile:mod:foundups\.pfmall/);
  assert.match(leafHtml, /MPS 15 \(P1\)/);
  assert.match(leafHtml, /89 \/ 100/);

  // Akiya Market evidence check
  tf.setFractalLens('MODE_4_MARKET_OVERRIDE');
  tf.explodeTile('tile:market:japan_akiya');
  rt.doc.querySelector('.fractal-tile[data-tile-id="tile:market:japan_akiya.fukui.wakasa.fukui-87"]').fire('click');
  const akiyaHtml = rt.doc.getElementById('fractalLeafSurface').innerHTML;
  assert.match(akiyaHtml, /claim_requires_independent_evidence/);
  assert.match(akiyaHtml, /¥800,000/);
  assert.match(akiyaHtml, /broker confirmed: false/);
});

await check('6. Persistent WikiTube playback uninterrupted across tile navigation + blocked-playback recovery CTA', async () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  const pub = projectPublicFixture(buildArchitectFixture());
  tf.loadFractalGraph(pub);

  const listeners = {};
  let blockPlay = false;
  const mockMedia = {
    src: '',
    addEventListener(evt, fn) { (listeners[evt] ||= []).push(fn); },
    removeEventListener(evt, fn) { listeners[evt] = (listeners[evt] || []).filter(h => h !== fn); },
    play() {
      if (blockPlay) {
        const err = new Error('Autoplay prevented');
        err.name = 'NotAllowedError';
        return Promise.reject(err);
      }
      return Promise.resolve();
    }
  };

  const playlistTile = pub.tiles['tile:stream:wikitube_featured'];
  const startState = await tf.startWikiTubePlaylist(playlistTile, mockMedia);
  assert.equal(startState.playing, true);
  assert.equal(startState.blocked, false);
  assert.equal(startState.currentIndex, 0);
  assert.equal(startState.currentSegment.video_id, 'JFp2l1fnf_4');

  const wtBar = rt.doc.getElementById('fractalWikiTubeBar');
  assert.ok(wtBar && wtBar.hidden === false, 'WikiTube bar mounted & visible outside #fractalTileGrid');
  assert.equal(rt.doc.getElementById('fractalTileGrid').contains(wtBar), false, '#fractalWikiTubeBar is sibling OUTSIDE #fractalTileGrid');

  // Navigate HPC -> AutoPost -> Back and Pubs -> JHR while WikiTube plays
  tf.explodeTile('tile:space:hpc');
  tf.explodeTile('tile:engine:autopost');
  tf.navigateBack();
  tf.explodeTile('tile:pubs:root');
  tf.explodeTile('tile:opus:jhr');

  assert.equal(rt.doc.getElementById('fractalWikiTubeBar'), wtBar, 'exact WikiTube bar DOM node survived tile transitions');
  assert.equal(tf.getWikiTubeState().playing, true);
  assert.equal(tf.getWikiTubeState().currentSegment.video_id, 'JFp2l1fnf_4');

  // Auto-advance on ended
  blockPlay = true; // Next segment hits browser autoplay block!
  for (const fn of listeners.ended || []) fn();
  await new Promise(r => setTimeout(r, 15));

  const blockedState = tf.getWikiTubeState();
  assert.equal(blockedState.currentIndex, 1, 'advanced to segment 2');
  assert.equal(blockedState.currentSegment.video_id, 'iJuguXpbRR4');
  assert.equal(blockedState.blocked, true);
  assert.equal(blockedState.playing, false);

  const recoverBtn = rt.doc.querySelector('[data-wikitube-recover]');
  assert.equal(recoverBtn.hidden, false, 'Play video recovery CTA is visible when blocked');
  assert.equal(recoverBtn.textContent, 'Play video');
  assert.match(wtBar.innerHTML, /Playback paused by browser policy/);

  // 012 taps Play video recovery button
  blockPlay = false;
  recoverBtn.fire('click');
  await new Promise(r => setTimeout(r, 15));
  const recovered = tf.getWikiTubeState();
  assert.equal(recovered.blocked, false);
  assert.equal(recovered.playing, true);
  assert.equal(recoverBtn.hidden, true);
});

await check('7. Authenticated UI Patch Client (201, 200 idempotent_replay, 409 conflict, 401, 503, retryLastPatch)', async () => {
  const rt = createRuntime();
  const client = rt.sandbox.mallTileGraphClient;
  const calls = [];
  let nextResponse = { status: 201, body: { patch_id: 'p-1', receipt: { seq: 1 }, graph_etag: 'etag-2', public_graph_etag: 'pub-2' } };

  const mockFetch = async (url, init) => {
    calls.push({ url, init });
    return {
      status: nextResponse.status,
      async json() { return nextResponse.body; }
    };
  };

  // 201 committed
  const r201 = await client.submitGraphPatch({
    fetchImpl: mockFetch,
    bearerToken: 'tok-abc',
    origin: 'https://play.foundups.com',
    patchId: 'p-1',
    baseGraphEtag: 'etag-1',
    tenant: 'hpc_coalition',
    scope: 'community_fractal',
    op: 'reorder_children',
    targetTileId: 'tile:space:hpc',
    payload: { children_tile_ids: ['tile:space:hpc.vote', 'tile:space:hpc.schumerout'] }
  });
  assert.equal(r201.ok, true);
  assert.equal(r201.outcome, 'committed');
  assert.equal(calls[0].url, '/pfmall/tile-graph/patches');
  assert.equal(calls[0].init.headers.Authorization, 'Bearer tok-abc');
  assert.equal(calls[0].init.headers.Origin, 'https://play.foundups.com');
  assert.equal(calls[0].init.headers['If-Match'], '"etag-1"');
  assert.equal(JSON.parse(calls[0].init.body).patch_id, 'p-1');

  // retryLastPatch preserves exact patch_id, base_graph_etag & payload -> 200 idempotent_replay
  nextResponse = { status: 200, body: { patch_id: 'p-1', receipt: { seq: 1 }, graph_etag: 'etag-2' } };
  const r200 = await client.retryLastPatch({ fetchImpl: mockFetch });
  assert.equal(r200.ok, true);
  assert.equal(r200.outcome, 'idempotent_replay');
  assert.equal(r200.receipt.seq, 1);
  assert.equal(calls[1].init.body, calls[0].init.body, 'retryLastPatch sends byte-identical body');

  // 409 conflict
  nextResponse = { status: 409, body: { detail: 'stale_etag', current_graph_etag: 'etag-99' } };
  const r409 = await client.retryLastPatch({ fetchImpl: mockFetch });
  assert.equal(r409.ok, false);
  assert.equal(r409.outcome, 'conflict');
  assert.equal(r409.detail, 'stale_etag');
  assert.equal(r409.current_graph_etag, 'etag-99');

  // 401/403 unauthorized & 503 unavailable
  nextResponse = { status: 403, body: { detail: 'forbidden_tenant' } };
  const r403 = await client.retryLastPatch({ fetchImpl: mockFetch });
  assert.equal(r403.outcome, 'unauthorized');

  nextResponse = { status: 503, body: { detail: 'patch_store_unavailable' } };
  const r503 = await client.retryLastPatch({ fetchImpl: mockFetch });
  assert.equal(r503.outcome, 'unavailable');
});

await check('8. Dispatcher fractal commands, SW graph/patch boundaries & backward flat catalog fallback', async () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  const disp = rt.sandbox.pfmallControlDispatcher;
  const pub = projectPublicFixture(buildArchitectFixture());

  // Backward fallback: flat v19 catalog initializes without errors
  tf.initialize([{ foundup_id: 'move2japan', name: 'Move2Japan', category: 'travel', videos: [{ video_id: 'v1', title: 'Clip 1' }], video_count: 1 }]);
  assert.equal(tf.getCatalog().length, 1);

  // Load fractal graph and drive via pfmallControlDispatcher
  tf.loadFractalGraph(pub);
  const ins = disp.dispatch('inspect_state', {});
  assert.equal(ins.status, 'ok');
  assert.equal(ins.result.tile_field.fractal.loaded, true);
  assert.equal(ins.result.tile_field.fractal.scope, 'public_mall');

  const nav = disp.dispatch('navigate_fractal', { tile_id: 'tile:space:hpc' });
  assert.equal(nav.status, 'ok');
  assert.equal(nav.result.state.currentFocusTileId, 'tile:space:hpc');

  const intentRes = disp.dispatch('voice_or_text_intent', { input: 'Japan Hyperscaler Report', channel: 'voice' });
  assert.equal(intentRes.status, 'ok');
  assert.equal(intentRes.result.state.currentFocusTileId, 'tile:opus:jhr');

  const backRes = disp.dispatch('navigate_fractal', { action: 'back' });
  assert.equal(backRes.status, 'ok');
  assert.equal(backRes.result.state.currentFocusTileId, 'tile:space:hpc');

  // Verify Service Worker includes client asset, network-first graph JSON, and NEVER_CACHE for patches
  const handlers = new Map();
  const stores = new Map();
  const ORIGIN = 'https://play.foundups.com';
  const keyOf = k => new URL(typeof k === 'string' ? k : k.url, ORIGIN).href;
  const caches = {
    async open(name) {
      if (!stores.has(name)) stores.set(name, new Map());
      const entries = stores.get(name);
      return {
        async match(k) { return entries.get(keyOf(k))?.clone(); },
        async put(k, r) { entries.set(keyOf(k), r.clone()); },
        async addAll(reqs) {
          for (const r of reqs) entries.set(keyOf(r), new Response('ok', { headers: { 'Content-Type': 'text/plain' } }));
        },
        async keys() { return [...entries.keys()].map(url => ({ url })); },
        async delete(k) { return entries.delete(keyOf(k)); }
      };
    },
    async keys() { return [...stores.keys()]; },
    async delete(n) { return stores.delete(n); }
  };
  let swNetwork = async () => new Response(JSON.stringify(pub), { headers: { 'Content-Type': 'application/json' } });
  const swCtx = {
    self: { location: { origin: ORIGIN }, addEventListener: (k, fn) => handlers.set(k, fn), skipWaiting: () => Promise.resolve(), clients: { claim: () => Promise.resolve() } },
    URL, Request, Response, Headers, caches,
    fetch: (req, opt) => swNetwork(req, opt)
  };
  runInNewContext(swSource, swCtx);
  const wait = [];
  handlers.get('install')({ waitUntil: p => wait.push(p) });
  await Promise.all(wait);
  const memberCache = await caches.open(shellCacheName);
  assert.ok(await memberCache.match(graphClientAsset), 'current client JS precached in SHELL_ASSETS');

  let interceptedPatch = false;
  handlers.get('fetch')({
    request: { url: ORIGIN + '/pfmall/tile-graph/patches', method: 'GET', mode: 'cors' },
    respondWith() { interceptedPatch = true; }
  });
  assert.equal(interceptedPatch, false, '/pfmall/tile-graph/patches MUST NOT be intercepted or cached');

  let interceptedGraphApi = false;
  handlers.get('fetch')({
    request: { url: ORIGIN + '/pfmall/tile-graph?scope=public_mall', method: 'GET', mode: 'same-origin' },
    respondWith() { interceptedGraphApi = true; }
  });
  assert.equal(interceptedGraphApi, false, '/pfmall/tile-graph MUST NOT be intercepted or cached');

  let interceptedSourceApi = false;
  handlers.get('fetch')({
    request: { url: ORIGIN + '/pfmall/source-files?scope=public_mall', method: 'GET', mode: 'same-origin' },
    respondWith() { interceptedSourceApi = true; }
  });
  assert.equal(interceptedSourceApi, false, '/pfmall/source-files MUST NOT be intercepted or cached');

  let interceptedRetiredStatic = false;
  handlers.get('fetch')({
    request: { url: ORIGIN + '/member/fractal_tile_graph.public.json', method: 'GET', mode: 'same-origin' },
    respondWith() { interceptedRetiredStatic = true; }
  });
  assert.equal(interceptedRetiredStatic, false, 'retired static graph path MUST NOT be intercepted or cached');

  // Verify activation sweeps legacy cached member fractal entries while keeping current cache bucket
  await memberCache.put('/member/fractal_tile_graph.public.json', new Response('{}'));
  await memberCache.put('/pfmall/tile-graph?scope=public_mall', new Response('{}'));
  const actWait = [];
  handlers.get('activate')({ waitUntil: p => actWait.push(p) });
  await Promise.all(actWait);
  assert.equal(await memberCache.match('/member/fractal_tile_graph.public.json'), undefined);
  assert.equal(await memberCache.match('/pfmall/tile-graph?scope=public_mall'), undefined);
});

assert.equal(existsSync(join(memberRoot, 'fractal_tile_graph.public.json')), false, 'static public graph must not exist in public/member/');
assert.equal(existsSync(join(memberRoot, 'fractal_source_files.public.json')), false, 'static source files must not exist in public/member/');

// Verify module data projections when present in worktree
const livePublicJsonPath = join(moduleProjectionsDir, 'fractal_tile_graph.public.json');
const liveSourceFilesPath = join(moduleProjectionsDir, 'fractal_source_files.public.json');
if (existsSync(livePublicJsonPath)) {
  await check('9. Live modules/foundups/pfmall/projections/fractal_tile_graph.public.json loads & passes E2E journeys', () => {
    const rt = createRuntime();
    const tf = rt.sandbox.mallTileField;
    const client = rt.sandbox.mallTileGraphClient;
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const st = tf.loadFractalGraph(liveGraph);
    assert.equal(st.loaded, true);
    assert.equal(st.scope, 'public_mall');
    assert.equal(client.getPublicCounts(liveGraph).by_state.RED || 0, 0);

    // Verify all 14 voice/text phrases resolve with 100% parity on the live 211-tile graph
    const livePhrases = [
      'all papers', 'UnDaoDu', 'Return on Compute', 'ROC',
      'Japan Hyperscaler Report', 'JHR', 'HPC', 'SchumerOUT',
      'AutoPost', 'Akiya', 'Japan Akiya', 'Simulator', 'back', 'go back'
    ];
    for (const phrase of livePhrases) {
      const v = client.resolveNavigationIntent(liveGraph, phrase, 'voice');
      const t = client.resolveNavigationIntent(liveGraph, phrase, 'text');
      assert.deepEqual(
        { action: v.action, targetTileId: v.targetTileId, matchedTileIds: v.matchedTileIds, lens: v.lens },
        { action: t.action, targetTileId: t.targetTileId, matchedTileIds: t.matchedTileIds, lens: t.lens },
        `live voice/text parity failed for "${phrase}"`
      );
      assert.ok(v.action === 'back' || v.targetTileId, `live phrase "${phrase}" resolves`);
    }

    // Live HPC -> cross-linked AutoPost -> Back journey
    tf.explodeTile('tile:space:hpc');
    const liveAutoPost = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:engine:autopost"]');
    assert.ok(liveAutoPost, 'live HPC exposes cross-linked AutoPost');
    liveAutoPost.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:engine:autopost');
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc');

    // Live JHR #003 per-destination evidence
    tf.openLeafSurface('tile:opus:jhr.003');
    const jhrHtml = rt.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(jhrHtml, /website[\s\S]*UNVERIFIED/);
    assert.match(jhrHtml, /linkedin[\s\S]*VERIFIED_LIVE/);
    assert.match(jhrHtml, /2026-11-16/);
  });

  await check('10. Live Sprint 2 walkthrough: Tools -> Benchmark -> harness -> config -> run -> evidence @ 7432d31e5 -> Back', () => {
    const rt = createRuntime();
    const tf = rt.sandbox.mallTileField;
    const client = rt.sandbox.mallTileGraphClient;
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    tf.loadFractalGraph(liveGraph);

    // Voice & text navigation parity for Tools & Benchmark targets
    for (const phrase of ['Tools', 'Benchmark', 'benchmark harness', 'WRE Auto Researcher']) {
      const v = client.resolveNavigationIntent(liveGraph, phrase, 'voice');
      const t = client.resolveNavigationIntent(liveGraph, phrase, 'text');
      assert.deepEqual(
        { action: v.action, targetTileId: v.targetTileId, matchedTileIds: v.matchedTileIds, lens: v.lens },
        { action: t.action, targetTileId: t.targetTileId, matchedTileIds: t.matchedTileIds, lens: t.lens },
        `Sprint 2 voice/text parity failed for "${phrase}"`
      );
      assert.ok(v.targetTileId, `phrase "${phrase}" resolves`);
    }

    // Step 1: Root -> Tools
    const toolsCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:tools:root"]');
    assert.ok(toolsCard, 'Tools card rendered at Mall root');
    toolsCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:tools:root');

    // Step 2: Tools -> Benchmark
    const benchCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:tools:benchmark"]');
    assert.ok(benchCard, 'Benchmark card rendered under Tools');
    benchCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:tools:benchmark');
    // Benchmark exposes cross-linked canonical PC tools + Missing Socket child via WRE Auto Researcher
    assert.ok(
      rt.doc.querySelector('.fractal-tile[data-tile-id="tile:tool:ollama_local"]'),
      'Canonical Ollama tool visible inside Benchmark via cross-link'
    );

    // Step 3: Benchmark -> Model Combination Benchmark Harness
    const harnessId = 'tile:harness:model_combination_benchmark';
    const harnessCard = rt.doc.querySelector(`.fractal-tile[data-tile-id="${harnessId}"]`);
    assert.ok(harnessCard, 'Harness card rendered under Benchmark');
    harnessCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, harnessId);

    // Step 4: Harness -> Antigravity 0102 Blind + Scaffold B Configuration
    const cfgId = 'tile:benchcfg:antigravity_0102_blind_scaffold_b';
    const cfgCard = rt.doc.querySelector(`.fractal-tile[data-tile-id="${cfgId}"]`);
    assert.ok(cfgCard, 'Model/scaffold configuration rendered under Harness');
    cfgCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, cfgId);

    // Step 5: Configuration -> Run (step-explodable into evidence/receipts)
    const runId = 'tile:benchrun:antigravity_0102_blind__scaffold_b_wsp97_holo_pkt_01_module_discovery';
    const runCard = rt.doc.querySelector(`.fractal-tile[data-tile-id="${runId}"]`);
    assert.ok(runCard, 'Scored run card rendered under configuration');
    runCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, runId);
    const runLeafHtml = rt.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(runLeafHtml, /7432d31e5a68544d2bbab6715f02f64b0b5b6f85/);
    assert.match(runLeafHtml, /\$0\.00/);
    assert.match(runLeafHtml, /data-typed-edge="reads_from"/);
    assert.match(runLeafHtml, /data-typed-edge="produces_receipt"/);
    assert.match(runLeafHtml, /data-typed-edge="verified_by"/);

    // Test single-identity cross-view jump from Run -> canonical Tool -> Back to Run
    const toolPill = rt.doc.querySelector('[data-explode-tile="tile:tool:antigravity_0102"]');
    assert.ok(toolPill, 'Run drawer exposes runs_through tool relationship pill');
    toolPill.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:tool:antigravity_0102');
    rt.doc.querySelector('[data-fractal-back]').fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, runId);

    // Step 6: Run -> Evidence at exact revision 7432d31e5
    const evId = 'tile:benchevidence:pkt_01_module_discovery';
    const evCard = rt.doc.querySelector(`.fractal-tile[data-tile-id="${evId}"]`);
    assert.ok(evCard, 'Evidence at exact revision card visible under Run');
    evCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, evId);
    assert.equal(rt.loc.hash, `#tile:${evId}`);
    const evLeafHtml = rt.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(evLeafHtml, /7432d31e5a68544d2bbab6715f02f64b0b5b6f85/);
    assert.match(evLeafHtml, /modules\/foundups\/agent_market/);
    assert.match(evLeafHtml, /5a065f453048d2771f227a6d573c5fa143b8a10b4081a340ba7ed363d6fae72e/);

    // Step 7: Back step-by-step all the way to Mall Root
    const expectedBackStops = [runId, cfgId, harnessId, 'tile:tools:benchmark', 'tile:tools:root', 'tile:mall:root'];
    for (const stopId of expectedBackStops) {
      rt.doc.querySelector('[data-fractal-back]').fire('click');
      assert.equal(tf.getFractalState().currentFocusTileId, stopId);
      assert.equal(rt.loc.hash, `#tile:${stopId}`);
    }

    // Question 4 check: WRE Auto Researcher -> Missing AuditPacketResearchAdapter BLUE socket
    tf.explodeTile('tile:harness:wre_auto_researcher');
    const missCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:socket:benchmark.audit_packet_research_adapter"]');
    assert.ok(missCard, 'Missing AuditPacketResearchAdapter BLUE socket rendered under WRE Auto Researcher');
    assert.match(missCard.innerHTML, /BLUE PLANNED_SOCKET/);
  });

  await check('11. Sprint 2.1 reload isolation, incumbent::pkt_02 <-> receipt agreement, whole-repo drill-down & two-caller Back', () => {
    const rt1 = createRuntime();
    // Seed legacy Mall state in localStorage to prove fractal reload never overwrites or gets wiped by it
    const legacySeed = JSON.stringify({ projection: 'alpha', scrollTop: 120 });
    rt1.sandbox.localStorage.setItem('pfmall_mall_state_v1', legacySeed);

    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    rt1.sandbox.mallTileField.loadFractalGraph(liveGraph);

    // Navigate Tools -> Benchmark -> Harness -> Incumbent -> incumbent::pkt_02
    rt1.doc.querySelector('.fractal-tile[data-tile-id="tile:tools:root"]').fire('click');
    rt1.doc.querySelector('.fractal-tile[data-tile-id="tile:tools:benchmark"]').fire('click');
    rt1.doc.querySelector('.fractal-tile[data-tile-id="tile:harness:model_combination_benchmark"]').fire('click');
    rt1.doc.querySelector('.fractal-tile[data-tile-id="tile:benchcfg:incumbent_deterministic_ast_holo"]').fire('click');

    const incRunId = 'tile:benchrun:incumbent_deterministic_ast_holo_pkt_02_dependency_tracing';
    const incRecId = 'tile:receipt:v2_2_pkt_02';
    const incV23RecId = 'tile:receipt:v2_3_pkt_02';
    const expectedV21ReceiptId = 'model_combination_benchmark_run:4bbcd81bea4a8eb33c6174c444d08e7ff12f64a77d11b725de0f8d68d9108b1b';
    const expectedV22ReceiptId = 'model_combination_benchmark_run:7a09e758637fe7611a0feec70c33f0c2a136f3711179077c6ceabca20bd65faa';
    const expectedV23ReceiptId = 'model_combination_benchmark_run:1d8fd00dec561e424b702695385bcd9e02e21776a653eeba6448fb1f724dc731';

    const incCard = rt1.doc.querySelector(`.fractal-tile[data-tile-id="${incRunId}"]`);
    assert.ok(incCard, 'incumbent::pkt_02 card rendered');
    assert.match(incCard.innerHTML, /PROVISIONAL/);
    incCard.fire('click');
    assert.equal(rt1.sandbox.mallTileField.getFractalState().currentFocusTileId, incRunId);

    const incRunHtml = rt1.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(incRunHtml, /REJECT/);
    assert.match(incRunHtml, /PROVISIONAL/);
    assert.match(incRunHtml, /SCHEMA_VALID/);
    assert.match(incRunHtml, new RegExp(expectedV21ReceiptId));
    assert.match(incRunHtml, new RegExp(expectedV22ReceiptId));
    assert.match(incRunHtml, new RegExp(expectedV23ReceiptId));
    assert.ok(!incRunHtml.includes('receipt_history'), 'public run drawer strips receipt_history');

    // Preserved v2.1 & v2.2 receipt cards remain visible alongside superseding v2.3 receipt card
    assert.ok(rt1.doc.querySelector('.fractal-tile[data-tile-id="tile:receipt:v2_1_pkt_02"]'), 'preserved v2.1 receipt card rendered');
    const recCard = rt1.doc.querySelector(`.fractal-tile[data-tile-id="${incRecId}"]`);
    assert.ok(recCard, 'preserved v2.2 receipt card rendered under incumbent::pkt_02');
    recCard.fire('click');
    const recHtml = rt1.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(recHtml, new RegExp(expectedV22ReceiptId));
    assert.match(recHtml, new RegExp(expectedV21ReceiptId));
    assert.match(recHtml, /PROVISIONAL/);

    rt1.doc.querySelector('[data-fractal-back]').fire('click');
    const v23RecCard = rt1.doc.querySelector(`.fractal-tile[data-tile-id="${incV23RecId}"]`);
    assert.ok(v23RecCard, 'superseding candidate v2.3 receipt card rendered under incumbent::pkt_02');
    v23RecCard.fire('click');
    const v23RecHtml = rt1.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(v23RecHtml, new RegExp(expectedV23ReceiptId));
    assert.match(v23RecHtml, new RegExp(expectedV22ReceiptId));
    assert.match(v23RecHtml, /PROVISIONAL/);
    assert.ok(!v23RecHtml.includes('receipt_history'), 'public v2.3 receipt drawer strips receipt_history');

    // Persist fractal state & simulate hard reload on a brand-new runtime sharing localStorage
    rt1.sandbox.mallStateRestore.save();
    assert.equal(rt1.sandbox.localStorage.getItem('pfmall_mall_state_v1'), legacySeed, 'legacy Mall storage untouched');
    assert.ok(rt1.sandbox.localStorage.getItem('pfmall_fractal_state_v1'), 'fractal state persisted');

    const rt2 = createRuntime({ localStorage: rt1.sandbox.localStorage });
    rt2.sandbox.mallTileField.loadFractalGraph(liveGraph);
    rt2.sandbox.mallStateRestore.restore();
    const restored = rt2.sandbox.mallTileField.getFractalState();
    assert.equal(restored.loaded, true, 'fractal shell intact after restore');
    assert.equal(restored.currentFocusTileId, incV23RecId, 'reload restored candidate receipt focus');
    assert.equal(restored.activeLeafTileId, incV23RecId, 'reload restored open candidate receipt drawer');
    assert.equal(restored.navigationDepth, 6, 'reload restored full 6-frame navigation stack');

    // Back from receipt -> incumbent::pkt_02 run -> reload again on run -> Back to root
    rt2.doc.querySelector('[data-fractal-back]').fire('click');
    assert.equal(rt2.sandbox.mallTileField.getFractalState().currentFocusTileId, incRunId);
    rt2.sandbox.mallStateRestore.save();

    const rt3 = createRuntime({ localStorage: rt2.sandbox.localStorage });
    rt3.sandbox.mallTileField.loadFractalGraph(liveGraph);
    rt3.sandbox.mallStateRestore.restore();
    assert.equal(rt3.sandbox.mallTileField.getFractalState().currentFocusTileId, incRunId, 'reload restored incumbent::pkt_02 focus');
    assert.equal(rt3.sandbox.mallTileField.getFractalState().navigationDepth, 5, 'reload restored 5-frame stack on run');

    for (const stopId of [
      'tile:benchcfg:incumbent_deterministic_ast_holo',
      'tile:harness:model_combination_benchmark',
      'tile:tools:benchmark',
      'tile:tools:root',
      'tile:mall:root'
    ]) {
      rt3.doc.querySelector('[data-fractal-back]').fire('click');
      assert.equal(rt3.sandbox.mallTileField.getFractalState().currentFocusTileId, stopId);
    }

    // Whole-repository drill-down:
    // (a) Mall Root -> Repository Architecture -> Domain: foundups -> module (gotjunk) -> Source @ 7432d31e5 -> Back to Root
    rt3.doc.querySelector('.fractal-tile[data-tile-id="tile:modules:root"]').fire('click');
    rt3.doc.querySelector('.fractal-tile[data-tile-id="tile:domain:foundups"]').fire('click');
    rt3.doc.querySelector('.fractal-tile[data-tile-id="tile:mod:foundups.gotjunk"]').fire('click');
    const gjHtml = rt3.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(gjHtml, /7432d31e5a68544d2bbab6715f02f64b0b5b6f85/);
    assert.match(gjHtml, /modules\/foundups\/gotjunk/);
    assert.match(gjHtml, /VERIFIED_AT_CENSUS_BASELINE_REVISION/);
    while (rt3.sandbox.mallTileField.getFractalState().navigationDepth > 0) {
      rt3.doc.querySelector('[data-fractal-back]').fire('click');
    }

    // (b) Mall Root -> Core Systems -> agent_market -> Source @ 7432d31e5 & 13 callers
    rt3.doc.querySelector('.fractal-tile[data-tile-id="tile:sys:core_systems"]').fire('click');
    rt3.doc.querySelector('.fractal-tile[data-tile-id="tile:mod:foundups.agent_market"]').fire('click');
    const amHtml = rt3.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.match(amHtml, /7432d31e5a68544d2bbab6715f02f64b0b5b6f85/);
    assert.match(amHtml, /modules\/foundups\/agent_market/);
    assert.match(amHtml, /VERIFIED_AT_CENSUS_BASELINE_REVISION/);
    assert.match(amHtml, /TEST_FILES_PRESENT_UNEXECUTED/);
    assert.match(amHtml, /WIRED_STATIC_CALLERS/);
    assert.match(amHtml, /13 cross-module callers/);
    assert.match(amHtml, /data-typed-edge="called_by"/);
    assert.match(amHtml, /data-source-inspection/);

    // Direct #tile:<id> entry without session history falls back along containment ancestors (PR #2427 §13.2)
    const rtDeep = createRuntime({ initialHash: '#tile:tile:mod:foundups.gotjunk' });
    rtDeep.sandbox.mallTileField.loadFractalGraph(liveGraph);
    assert.ok(
      rtDeep.sandbox.mallTileField.getFractalState().activeLeafTileId === 'tile:mod:foundups.gotjunk' ||
      rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId === 'tile:mod:foundups.gotjunk'
    );
    if (rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId === 'tile:mod:foundups.gotjunk') {
      rtDeep.doc.querySelector('[data-fractal-back]').fire('click');
      assert.equal(rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId, 'tile:domain:foundups');
    } else {
      rtDeep.doc.querySelector('[data-fractal-back]').fire('click');
      assert.equal(rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId, 'tile:domain:foundups');
    }
    rtDeep.doc.querySelector('[data-fractal-back]').fire('click');
    assert.equal(rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId, 'tile:modules:root');
    rtDeep.doc.querySelector('[data-fractal-back]').fire('click');
    assert.equal(rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId, 'tile:mall:root');

    // Shared component AutoPost reached via TWO callers -> Back returns to originating caller
    rtDeep.sandbox.mallTileField.explodeTile('tile:space:hpc');
    rtDeep.doc.querySelector('.fractal-tile[data-tile-id="tile:engine:autopost"]').fire('click');
    rtDeep.doc.querySelector('[data-fractal-back]').fire('click');
    assert.equal(rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId, 'tile:space:hpc');

    rtDeep.sandbox.mallTileField.explodeTile('tile:investor:root');
    rtDeep.doc.querySelector('.fractal-tile[data-tile-id="tile:engine:autopost"]').fire('click');
    rtDeep.doc.querySelector('[data-fractal-back]').fire('click');
    assert.equal(rtDeep.sandbox.mallTileField.getFractalState().currentFocusTileId, 'tile:investor:root');
  });

  await check('12. Public socket leak guard: restricted export_adapter absent from public JSON/DOM & approved public sockets work', () => {
    const rawJson = readFileSync(livePublicJsonPath, 'utf8');
    for (const forbidden of [
      'tile:socket:simulator.export_adapter',
      'open_socket:export_adapter',
      'pfmall_state_provider.py',
      'SimulatorStateProvider'
    ]) {
      assert.equal(rawJson.includes(forbidden), false, `restricted socket token leaked in public JSON: ${forbidden}`);
    }

    const rt = createRuntime();
    const tf = rt.sandbox.mallTileField;
    const liveGraph = JSON.parse(rawJson);
    tf.loadFractalGraph(liveGraph);

    // Open simulator leaf surface in public_mall: restricted socket never renders; approved public seams still render
    tf.openLeafSurface('tile:sys:simulator');
    const simHtml = rt.doc.getElementById('fractalLeafSurface').innerHTML;
    assert.equal(simHtml.includes('tile:socket:simulator.export_adapter'), false);
    assert.equal(simHtml.includes('pfmall_state_provider.py'), false);
    assert.match(simHtml, /seam:modules\/foundups\/simulator:/);

    // Approved public sockets remain navigable and render BLUE PLANNED_SOCKET
    tf.explodeTile('tile:tools:root');
    const hermesCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:socket:benchmark.hermes_cli_runner"]');
    assert.ok(hermesCard, 'approved public Hermes CLI socket rendered under Tools');
    assert.match(hermesCard.innerHTML, /BLUE PLANNED_SOCKET/);

    tf.explodeTile('tile:harness:wre_auto_researcher');
    const g01Card = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:socket:benchmark.audit_packet_research_adapter"]');
    assert.ok(g01Card, 'approved public AuditPacketResearchAdapter socket rendered under WRE Auto Researcher');
    assert.match(g01Card.innerHTML, /BLUE PLANNED_SOCKET/);
  });

  await check('13. Source file drawer, container Inspect Source, two-caller shared service, & Back scroll restoration', () => {
    assert.ok(existsSync(liveSourceFilesPath), 'modules/foundups/pfmall/projections/fractal_source_files.public.json must exist');
    const rawFilesJson = readFileSync(liveSourceFilesPath, 'utf8');
    assert.equal(rawFilesJson.includes('pfmall_state_provider.py'), false, 'restricted adapter path must stay absent from public source index');
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const liveSourceIndex = JSON.parse(rawFilesJson);

    const rt = createRuntime();
    const tf = rt.sandbox.mallTileField;
    let scrolledY = 0;
    rt.sandbox.scrollY = 0;
    rt.sandbox.scrollTo = (_x, y) => { scrolledY = y; rt.sandbox.scrollY = y; };

    tf.loadFractalGraph(liveGraph);
    tf.loadFractalSourceFileIndex(liveSourceIndex);

    // Architect source file index MUST be rejected in public_mall scope
    assert.throws(
      () => tf.loadFractalSourceFileIndex(Object.assign({}, liveSourceIndex, { scope: '012_architect' })),
      /Public projection violation|scope mismatch/i
    );

    // Route 1: Mall -> Core Systems -> FoundUps Simulator -> Inspect Source -> select mesa_model.py
    tf.explodeTile('tile:sys:core_systems');
    const wrapper = rt.doc.querySelector('.mall-tile-field-wrapper');
    wrapper.scrollTop = 240;
    rt.sandbox.scrollY = 180;
    tf.explodeTile('tile:sys:simulator');
    const inspectBtn = rt.doc.querySelector('[data-fractal-inspect-source]');
    assert.ok(inspectBtn && inspectBtn.hidden === false, 'container tile:sys:simulator must show Inspect Source button');
    inspectBtn.fire('click');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:sys:simulator');
    const selSim = tf.selectSourceFile('modules/foundups/simulator/mesa_model.py');
    assert.equal(selSim.ok, true);
    assert.match(selSim.url, /\/blob\/7432d31e5a68544d2bbab6715f02f64b0b5b6f85\/modules\/foundups\/simulator\/mesa_model\.py$/);

    // Shared dependency Entry 2: from Simulator drawer -> calls -> tile:mod:foundups.agent_market -> Back restores Simulator!
    const leafEl = rt.doc.getElementById('fractalLeafSurface');
    const amPill = leafEl.querySelector('[data-explode-tile="tile:mod:foundups.agent_market"]');
    assert.ok(amPill, 'Simulator drawer must link to tile:mod:foundups.agent_market');
    amPill.fire('click');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:mod:foundups.agent_market');
    const selAm = tf.selectSourceFile('modules/foundups/agent_market/src/in_memory.py');
    assert.equal(selAm.ok, true);
    assert.match(selAm.url, /\/blob\/7432d31e5a68544d2bbab6715f02f64b0b5b6f85\/modules\/foundups\/agent_market\/src\/in_memory\.py$/);

    // Back from shared dependency restores Simulator caller, then Back closes drawer, then Back restores Core Systems + scrollTop/windowScrollY
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:simulator');
    tf.navigateBack();
    assert.equal(tf.getFractalState().activeLeafTileId, null);
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:core_systems');
    assert.equal(tf.getFractalState().selectedTileId, 'tile:sys:simulator');
    assert.equal(wrapper.scrollTop, 240, 'Back must restore wrapper scrollTop');
    assert.equal(scrolledY, 180, 'Back must restore window scrollY');

    // Shared dependency Entry 1: from Core Systems directly -> agent_market -> Back restores Core Systems + selected agent_market + scroll
    wrapper.scrollTop = 310;
    rt.sandbox.scrollY = 95;
    tf.openLeafSurface('tile:mod:foundups.agent_market');
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:core_systems');
    assert.equal(tf.getFractalState().selectedTileId, 'tile:mod:foundups.agent_market');
    assert.equal(wrapper.scrollTop, 310);
    assert.equal(scrolledY, 95);

    // Route 3: Web & Cloud Surfaces -> public/member -> mall-tile-field.js
    const pmFiles = tf.getSourceFilesForTile('tile:sys:public_member');
    assert.ok(pmFiles && pmFiles.fileCount === 76);
    assert.ok(pmFiles.files.some((f) => f.fullPath === 'public/member/js/mall-tile-field.js'));
  });

  await check('14. Gated fractal envelope guard: refuses mount on public unauthenticated HPC host surface', async () => {
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const rt = createRuntime();
    rt.sandbox.mallVideoProjection = { hostScope: () => 'hpc' };
    assert.throws(
      () => rt.sandbox.mallTileField.loadFractalGraph(liveGraph),
      /Gated fractal envelope violation/i
    );
    const bootRes = await rt.sandbox.mallTileField.bootstrapFractalGraph('/pfmall/tile-graph?scope=public_mall', {
      fetchImpl: async () => ({ ok: true, json: async () => liveGraph })
    });
    assert.equal(bootRes.ok, false);
    assert.equal(bootRes.reason, 'gated_envelope_required');
  });

  await check('15. Normal /member/ entry sends Bearer token to /pfmall/tile-graph, defers /pfmall/source-files, fails closed 401/403, & exits cleanly', async () => {
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const liveSourceIndex = JSON.parse(readFileSync(liveSourceFilesPath, 'utf8'));
    const fetchedReqs = [];
    let denyStatus = 0;
    const mockFetch = async (url, init = {}) => {
      fetchedReqs.push({ url: String(url), init });
      if (denyStatus) return { ok: false, status: denyStatus };
      if (String(url).includes('/pfmall/tile-graph')) return { ok: true, json: async () => liveGraph };
      if (String(url).includes('/pfmall/source-files')) return { ok: true, json: async () => liveSourceIndex };
      return { ok: false, status: 404 };
    };

    const rtDenied = createRuntime({ fetchImpl: mockFetch });
    rtDenied.sandbox.Clerk = { session: { async getToken() { return 'clerk_jwt_denied'; } } };
    denyStatus = 401;
    const res401 = await rtDenied.sandbox.mallTileField.bootstrapFractalGraph('/pfmall/tile-graph?scope=public_mall');
    assert.equal(res401.ok, false);
    assert.equal(res401.httpStatus, 401);
    denyStatus = 403;
    const res403 = await rtDenied.sandbox.mallTileField.bootstrapFractalGraph('/pfmall/tile-graph?scope=public_mall');
    assert.equal(res403.ok, false);
    assert.equal(res403.httpStatus, 403);
    denyStatus = 0;
    fetchedReqs.length = 0;

    const rt = createRuntime({ fetchImpl: mockFetch });
    rt.sandbox.Clerk = { session: { async getToken() { return 'clerk_jwt_admitted_demo'; } } };
    const navEl = rt.doc.createElement('nav');
    navEl.id = 'mallProjection';
    rt.doc.body.insertBefore(navEl, rt.wrapper);

    rt.sandbox.mallTileField.initialize([
      { foundup_id: 'move2japan', name: 'Move2Japan', category: 'travel', videos: [{ video_id: 'v1', title: 'Clip 1' }], video_count: 1 }
    ]);
    const exploreBtn = navEl.querySelector('[data-fractal-mode-btn]');
    assert.ok(exploreBtn, 'Explore codebase chip must mount in #mallProjection');
    assert.equal(exploreBtn.textContent, 'Explore codebase');

    exploreBtn.fire('click');
    await new Promise((r) => setTimeout(r, 20));
    assert.equal(fetchedReqs.length, 1, 'graph entry must fetch ONLY /pfmall/tile-graph');
    assert.equal(fetchedReqs[0].url, '/pfmall/tile-graph?scope=public_mall');
    assert.equal(fetchedReqs[0].init.cache, 'no-store');
    assert.equal(fetchedReqs[0].init.credentials, 'same-origin');
    assert.equal(fetchedReqs[0].init.headers.Authorization, 'Bearer clerk_jwt_admitted_demo');
    const stEntry = rt.sandbox.mallTileField.getFractalState();
    assert.equal(stEntry.loaded, true);
    assert.equal(stEntry.sourceFileIndexLoaded, false, 'source index must stay deferred until first source inspection');
    assert.equal(stEntry.sourceFileIndexDeferred, true);

    // First source inspection triggers deferred /pfmall/source-files fetch with fresh Bearer token
    rt.sandbox.mallTileField.explodeTile('tile:modules:root');
    rt.sandbox.mallTileField.explodeTile('tile:domain:foundups');
    rt.sandbox.mallTileField.explodeTile('tile:mod:foundups.gotjunk');
    await new Promise((r) => setTimeout(r, 20));
    assert.equal(fetchedReqs.length, 2, 'first source inspection must fetch /pfmall/source-files once');
    assert.equal(fetchedReqs[1].url, '/pfmall/source-files?scope=public_mall');
    assert.equal(fetchedReqs[1].init.cache, 'no-store');
    assert.equal(fetchedReqs[1].init.headers.Authorization, 'Bearer clerk_jwt_admitted_demo');
    assert.equal(rt.sandbox.mallTileField.getFractalState().sourceFileIndexLoaded, true);
    assert.ok(rt.doc.getElementById('fractalLeafSurface').querySelector('[data-source-file-filter]'));

    // Exit button returns cleanly to flat Mall without page reload
    const exitBtn = rt.doc.querySelector('[data-fractal-exit]');
    assert.ok(exitBtn, 'Return to Mall exit button must exist in fractal nav row');
    exitBtn.fire('click');
    assert.equal(rt.sandbox.mallTileField.getFractalState().loaded, false);
    assert.equal(rt.fieldEl.classList.contains('fractal-mode'), false);
  });

  await check('16. Inline tile front/back reveal mounts inside #fractalTileGrid before flipped row & restores on Back', () => {
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const liveSourceIndex = JSON.parse(readFileSync(liveSourceFilesPath, 'utf8'));
    const rt = createRuntime();
    const tf = rt.sandbox.mallTileField;
    tf.loadFractalGraph(liveGraph, { sourceFileIndex: liveSourceIndex });

    tf.explodeTile('tile:modules:root');
    tf.explodeTile('tile:domain:foundups');
    const grid = rt.doc.getElementById('fractalTileGrid');
    const gjCard = grid.querySelector('.fractal-tile[data-tile-id="tile:mod:foundups.gotjunk"]');
    assert.ok(gjCard);
    gjCard.fire('click');

    const leaf = rt.doc.getElementById('fractalLeafSurface');
    assert.equal(leaf.hidden, false);
    assert.equal(leaf.parentElement, grid, 'tile-back reveal must mount inline inside #fractalTileGrid, not at page bottom');
    assert.equal(gjCard.getAttribute('data-fractal-flipped'), 'true', 'originating tile card must mark flipped state');

    const idxLeaf = grid.children.indexOf(leaf);
    const idxCard = grid.children.indexOf(gjCard);
    assert.ok(idxLeaf >= 0 && idxLeaf <= idxCard && idxLeaf % 3 === 0, 'phone 3-col inline reveal inserts at start of row');

    // Back restores front tile & parks reveal surface
    tf.navigateBack();
    assert.equal(leaf.hidden, true);
    assert.equal(leaf.parentElement, rt.fieldEl);
    assert.equal(gjCard.getAttribute('data-fractal-flipped'), null);
  });

  await check('17. Service Worker CLEAR_MEMBER_DATA message evicts member/fractal JSON caches while keeping shell assets', async () => {
    const pub = projectPublicFixture(buildArchitectFixture());
    const handlers = new Map();
    const stores = new Map();
    const ORIGIN = 'https://play.foundups.com';
    const keyOf = k => new URL(typeof k === 'string' ? k : k.url, ORIGIN).href;
    const caches = {
      async open(name) {
        if (!stores.has(name)) stores.set(name, new Map());
        const entries = stores.get(name);
        return {
          async match(k) { return entries.get(keyOf(k))?.clone(); },
          async put(k, r) { entries.set(keyOf(k), r.clone()); },
          async addAll(reqs) {
            for (const r of reqs) entries.set(keyOf(r), new Response('ok', { headers: { 'Content-Type': 'text/plain' } }));
          },
          async keys() { return [...entries.keys()].map(url => ({ url })); },
          async delete(k) { return entries.delete(keyOf(k)); }
        };
      },
      async keys() { return [...stores.keys()]; },
      async delete(n) { return stores.delete(n); }
    };
    const swCtx = {
      self: { location: { origin: ORIGIN }, addEventListener: (k, fn) => handlers.set(k, fn), skipWaiting: () => Promise.resolve(), clients: { claim: () => Promise.resolve() } },
      URL, Request, Response, Headers, caches,
      fetch: async () => new Response('{}', { headers: { 'Content-Type': 'application/json' } })
    };
    runInNewContext(swSource, swCtx);
    const memberCache = await caches.open(shellCacheName);
    await memberCache.put('/member/css/member.css', new Response('body{}'));
    await memberCache.put('/member/mall-video-catalog.json', new Response('[]'));
    await memberCache.put('/member/fractal_tile_graph.public.json', new Response('{}'));
    await memberCache.put('/member/fractal_source_files.public.json', new Response('{}'));
    await memberCache.put('/pfmall/tile-graph?scope=public_mall', new Response('{}'));
    await memberCache.put('/pfmall/source-files?scope=public_mall', new Response('{}'));

    const wait = [];
    let acked = false;
    handlers.get('message')({
      data: { type: 'CLEAR_MEMBER_DATA' },
      ports: [{ postMessage: (msg) => { acked = !!(msg && msg.cleared); } }],
      waitUntil: p => wait.push(p)
    });
    await Promise.all(wait);
    assert.equal(acked, true);
    assert.ok(await memberCache.match('/member/css/member.css'), 'static shell CSS retained');
    assert.equal(await memberCache.match('/member/mall-video-catalog.json'), undefined);
    assert.equal(await memberCache.match('/member/fractal_tile_graph.public.json'), undefined);
    assert.equal(await memberCache.match('/member/fractal_source_files.public.json'), undefined);
    assert.equal(await memberCache.match('/pfmall/tile-graph?scope=public_mall'), undefined);
    assert.equal(await memberCache.match('/pfmall/source-files?scope=public_mall'), undefined);
  });

  await check('18. Live entry optimization: skips synchronous 2MB SHA-256 on entry, deduplicates asserts, & instruments entryMetrics', async () => {
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const rt = createRuntime({
      fetchImpl: async (url) => {
        if (String(url).includes('/pfmall/tile-graph')) {
          return { ok: true, json: async () => JSON.parse(JSON.stringify(liveGraph)) };
        }
        return { ok: false, status: 404 };
      }
    });
    const client = rt.sandbox.mallTileGraphClient;
    const tf = rt.sandbox.mallTileField;

    let assertCalls = 0;
    let etagCalls = 0;
    let verifyCalls = 0;
    const origAssert = client.assertPublicProjection;
    const origEtag = client.getPublicGraphEtag;
    const origVerify = client.verifyPublicGraphEtag;
    client.assertPublicProjection = function(g) {
      assertCalls += 1;
      return origAssert(g);
    };
    client.getPublicGraphEtag = function(g) {
      etagCalls += 1;
      return origEtag(g);
    };
    client.verifyPublicGraphEtag = function(g) {
      verifyCalls += 1;
      return origVerify(g);
    };

    // Note: Playwright/browser telemetry harnesses should tap-dismiss first-visit #gestureHints (z-index: 300)
    // before triggering [data-fractal-mode-btn] so 6000ms auto-dismiss wait does not pollute clickAtMs.
    const bootRes = await tf.bootstrapFractalGraph('/pfmall/tile-graph?scope=public_mall', {
      bearerToken: 'tok-live-perf',
      clickAtMs: 12.5
    });
    assert.equal(bootRes.ok, true);
    assert.equal(assertCalls, 1, 'assertPublicProjection runs once on entry, not per visible tile in renderFractalGrid');
    assert.equal(etagCalls, 0, 'server-verified public_graph_etag skips synchronous 2MB getPublicGraphEtag on entry');
    assert.equal(verifyCalls, 0, 'verifyPublicGraphEtag is deferred lazily off explorer entry');

    const st = tf.getFractalState();
    assert.equal(st.publicGraphEtag, liveGraph.public_graph_etag);
    assert.equal(st.publicGraphEtagVerified, false);
    assert.ok(st.entryMetrics && typeof st.entryMetrics === 'object', 'entryMetrics exposed on getFractalState()');
    for (const k of ['clickAtMs', 'fetchStartMs', 'fetchEndMs', 'parseEndMs', 'renderEndMs', 'networkMs', 'parseMs', 'renderMs']) {
      assert.equal(typeof st.entryMetrics[k], 'number', `entryMetrics.${k} is numeric`);
      assert.equal(Number.isFinite(st.entryMetrics[k]), true, `entryMetrics.${k} is finite`);
    }
    assert.equal(st.entryMetrics.clickAtMs, 12.5);
    assert.ok(st.entryMetrics.networkMs >= 0 && st.entryMetrics.parseMs >= 0 && st.entryMetrics.renderMs >= 0);

    // Navigating deeper must not re-run full-graph assertPublicProjection per visible tile
    tf.explodeTile('tile:sys:core_systems');
    assert.equal(assertCalls, 1, 'drilling into core_systems reuses load-validated public projection');

    // Lazy / on-patch deterministic canonical SHA-256 verification remains intact
    const verified = tf.verifyFractalPublicEtag();
    assert.equal(verifyCalls, 1, 'verifyFractalPublicEtag runs canonical verification on demand');
    assert.equal(verified.ok, true);
    assert.equal(verified.serverEtag, liveGraph.public_graph_etag);
    assert.equal(verified.computedEtag, origEtag(liveGraph));
    assert.equal(tf.getFractalState().publicGraphEtag, liveGraph.public_graph_etag);
    assert.equal(tf.getFractalState().clientCanonicalEtag, verified.computedEtag);
    assert.equal(tf.getFractalState().publicGraphEtagVerified, true);
  });

  await check('19. Live multi-caller navigation: bare used_by_foundups, collection_refs, +N more callers expand & child->parent Back', () => {
    const liveGraph = JSON.parse(readFileSync(livePublicJsonPath, 'utf8'));
    const liveSourceIndex = JSON.parse(readFileSync(liveSourceFilesPath, 'utf8'));
    const rt = createRuntime();
    const client = rt.sandbox.mallTileGraphClient;
    const tf = rt.sandbox.mallTileField;
    let scrolledY = 0;
    rt.sandbox.scrollY = 0;
    rt.sandbox.scrollTo = (_x, y) => { scrolledY = y; rt.sandbox.scrollY = y; };
    tf.loadFractalGraph(liveGraph, { sourceFileIndex: liveSourceIndex });

    // Bare foundup_id tokens in used_by_foundups resolve to visible tiles without leaking principal_only
    const simInbound = client.getInboundNeighbors(liveGraph, 'tile:sys:simulator');
    const simUsedIds = simInbound.used_by.map(x => x.tile_id);
    assert.equal(simUsedIds.includes('tile:mod:foundups.agent_market'), true, 'simulator used_by resolves bare agent_market');
    assert.equal(simUsedIds.includes('tile:mod:foundups.pfmall'), true, 'simulator used_by resolves bare pfmall');

    const wreInbound = client.getInboundNeighbors(liveGraph, 'tile:mod:infrastructure.wre_core');
    const wreUsedIds = wreInbound.used_by.map(x => x.tile_id);
    assert.equal(wreUsedIds.includes('tile:investor:gotjunk_001'), true, 'wre_core resolves bare gotjunk_001');
    assert.equal(wreUsedIds.includes('tile:investor:antifafm_001'), false, 'principal_only antifafm_001 never leaked');

    // Non-series opus item surfaces collection_refs pills
    tf.openLeafSurface('tile:opus:jhr.003');
    const jhrLeaf = rt.doc.getElementById('fractalLeafSurface');
    assert.ok(jhrLeaf.querySelector('[data-typed-edge="collection_refs"]'), 'jhr.003 exposes collection_refs pills');

    // Leaf -> parent-with-source jump from agent_market -> used_by FoundUps Simulator -> Back restores scroll + agent_market
    tf.explodeTile('tile:sys:core_systems');
    rt.wrapper.scrollTop = 275;
    rt.sandbox.scrollY = 140;
    tf.openLeafSurface('tile:mod:foundups.agent_market');
    const amLeaf = rt.doc.getElementById('fractalLeafSurface');
    const amUsedByRow = amLeaf.querySelector('[data-typed-edge="used_by"]');
    const simUsedPill = amUsedByRow && amUsedByRow.querySelector('[data-explode-tile="tile:sys:simulator"]');
    assert.ok(simUsedPill, 'agent_market drawer shows resolved FoundUps Simulator caller pill');
    simUsedPill.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:simulator');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:sys:simulator', 'parent-with-source jump opens Simulator drawer');
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:core_systems');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:mod:foundups.agent_market');
    assert.equal(rt.wrapper.scrollTop, 275, 'Back restores wrapper scrollTop');
    assert.equal(scrolledY, 140, 'Back restores window scrollY');

    // Child -> parent pill jump inside tile:sys:holo_index + explicit +N more callers expand
    tf.explodeTile('tile:sys:holo_index');
    const holoChildCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:evalmod:holo_index_tq_benchmarks"]');
    assert.ok(holoChildCard, 'HoloIndex child benchmark module rendered');
    holoChildCard.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:holo_index');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:evalmod:holo_index_tq_benchmarks');

    const childLeaf = rt.doc.getElementById('fractalLeafSurface');
    const holoParentPill = childLeaf.querySelector('[data-explode-tile="tile:sys:holo_index"]');
    assert.ok(holoParentPill, 'child drawer exposes calls pill to parent tile:sys:holo_index');
    holoParentPill.fire('click');
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:holo_index');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:sys:holo_index', 'child->parent pill jump opens parent HoloIndex drawer');

    const holoLeaf = rt.doc.getElementById('fractalLeafSurface');
    const calledByRow = holoLeaf.querySelector('[data-typed-edge="called_by"]');
    assert.ok(calledByRow, 'HoloIndex drawer shows called_by row');
    const initialCalledPills = calledByRow.querySelectorAll('[data-explode-tile]');
    assert.equal(initialCalledPills.length, 24, 'initially renders 24 caller pills');
    const moreBtn = calledByRow.querySelector('[data-more-callers-edge="called_by"]');
    assert.ok(moreBtn, 'surfaces explicit +N more callers indicator instead of silent truncation');
    assert.match(moreBtn.textContent, /^\+\d+ more callers$/);
    const totalCallers = Number(calledByRow.dataset.totalTargets);
    assert.ok(totalCallers > 24);
    moreBtn.fire('click');
    assert.equal(calledByRow.querySelectorAll('[data-explode-tile]').length, totalCallers, 'clicking +N more callers reveals all callers');
    assert.equal(calledByRow.querySelector('[data-more-callers-edge]'), null);

    // Back from HoloIndex drawer returns cleanly to child benchmark drawer, then Back closes drawer to HoloIndex grid
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:holo_index');
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:evalmod:holo_index_tq_benchmarks');
    tf.navigateBack();
    assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:holo_index');
    assert.equal(tf.getFractalState().activeLeafTileId, null);
    assert.equal(tf.getFractalState().selectedTileId, 'tile:evalmod:holo_index_tq_benchmarks');
  });
} else {
  console.log('INFO modules/foundups/pfmall/projections/fractal_tile_graph.public.json not yet present in worktree; fixture coverage passed.');
}

await check('Flat projections use visible titles for unnamed cards and preserve the original order', async () => {
  const tf = createRuntime().sandbox.mallTileField;
  const cards = [
    { foundup_id: 'z', title: 'Zebra' },
    { foundup_id: 'm', name: 'Middle', title: 'Zulu' },
    { foundup_id: 'a', title: 'apple' }
  ].map(item => ({ ...item, category: 'tools', launch_readiness: 'ready', videos: [] }));
  tf.initialize(cards);
  const ids = () => [...tf.getCatalog()].map(item => item.foundup_id);
  for (const mode of ['alpha', 'readiness', 'category']) {
    tf.setProjection(mode);
    assert.deepEqual(ids(), ['a', 'm', 'z'], mode);
  }
  tf.setProjection('default');
  assert.deepEqual(ids(), ['z', 'm', 'a']);
});

await check('20. Compatibility seams: setProjection resets scope, video player quiesced without clearing saved queue, block nav suppressed & updateCatalog exits cleanly', async () => {
  const savedQueueSeed = JSON.stringify({ move2japan_v1: { foundupId: 'move2japan', savedAt: '2026-11-20T00:00:00Z' } });
  const rt = createRuntime({ performance: null }); // Also exercises Date.now() fallback when performance is absent
  rt.sandbox.localStorage.setItem('pfmall_saved_videos', savedQueueSeed);

  const blockNav = rt.doc.createElement('nav');
  blockNav.className = 'mall-desktop-block-nav';
  rt.doc.body.appendChild(blockNav);

  let playerOpen = true;
  let playerCloseCalls = [];
  rt.sandbox.mallVideoPlayer = {
    isOpen: () => playerOpen,
    close: (opts) => { playerCloseCalls.push(opts || {}); playerOpen = false; }
  };

  const tf = rt.sandbox.mallTileField;
  const catalog = [
    { foundup_id: 'zeta', name: 'Zeta App', source_type: 'external_app', category: 'tools', videos: [], video_count: 0 },
    { foundup_id: 'alpha', name: 'Alpha Video', source_type: 'youtube', category: 'media', videos: [{ video_id: 'v1', title: 'Clip 1' }], video_count: 1 }
  ];
  tf.initialize(catalog);

  // Apps filter followed by flat projection switch clears currentFieldScope and restores full catalog
  tf.filterBySourceGroup('apps');
  assert.deepEqual({ ...tf.getFieldScope() }, { type: 'source_group', query: 'apps' });
  assert.equal(tf.getCatalog().length, 1);
  tf.setProjection('alpha');
  assert.equal(tf.getFieldScope(), null, 'setProjection clears currentFieldScope');
  assert.deepEqual([...tf.getCatalog().map(x => x.foundup_id)], ['alpha', 'zeta'], 'setProjection resets filtered view and sorts full catalog');

  // Entering fractal mode closes open video player without clearing saved video queue and hides block nav
  const pub = projectPublicFixture(buildArchitectFixture());
  const st = tf.loadFractalGraph(pub);
  assert.equal(st.loaded, true);
  assert.equal(playerCloseCalls.length, 1);
  assert.deepEqual({ ...playerCloseCalls[0] }, { restore: false });
  assert.equal(rt.sandbox.localStorage.getItem('pfmall_saved_videos'), savedQueueSeed, 'saved video queue preserved');
  assert.equal(blockNav.hidden, true, 'desktop block nav suppressed in fractal mode');
  assert.ok(st.entryMetrics && Number.isFinite(st.entryMetrics.renderMs));

  // updateCatalog runs full exitFractalMode cleanup and restores block nav
  tf.explodeTile('tile:space:hpc');
  rt.sandbox.mallStateRestore.save();
  assert.ok(rt.sandbox.localStorage.getItem('pfmall_fractal_state_v1'));
  tf.updateCatalog(catalog);
  assert.equal(tf.getFractalState().loaded, false);
  assert.equal(rt.fieldEl.classList.contains('fractal-mode'), false);
  assert.equal(rt.wrapper.classList.contains('fractal-field-wrapper'), false);
  assert.equal(blockNav.hidden, false, 'desktop block nav restored after exiting fractal mode');
  assert.equal(rt.sandbox.localStorage.getItem('pfmall_fractal_state_v1'), null, 'updateCatalog clears fractal state via exitFractalMode');
});

await check('21. Fixture child->parent pill jump, collection_refs, +N more callers & submitTilePatch lazy canonical ETag verification', async () => {
  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);

  // Build parent with 26 callers and child -> parent edge + non-series collection_refs
  const callers = [];
  for (let i = 1; i <= 26; i++) {
    const cid = `tile:caller:c_${String(i).padStart(2, '0')}`;
    callers.push(cid);
    pub.tiles[cid] = makeTile({
      tile_id: cid,
      display_name: `Caller ${i}`,
      tile_kind: 'code_module',
      parent_tile_id: 'tile:sys:simulator',
      dag_edges: { calls: ['tile:sys:simulator'], imports_tiles: [], used_by_foundups: [], reusable_candidates: [], oss_candidates: [], cross_links: [], collection_refs: [] }
    });
  }
  pub.tiles['tile:sys:simulator'].children_tile_ids = ['tile:sub:simulator.cabr_flow_router'].concat(callers);
  pub.tiles['tile:sub:simulator.cabr_flow_router'].dag_edges.calls = ['tile:sys:simulator'];
  pub.tiles['tile:sub:simulator.cabr_flow_router'].dag_edges.collection_refs = ['tile:pubs:root'];

  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  tf.loadFractalGraph(pub);

  tf.explodeTile('tile:sys:simulator');
  rt.doc.querySelector('.fractal-tile[data-tile-id="tile:sub:simulator.cabr_flow_router"]').fire('click');
  const childLeaf = rt.doc.getElementById('fractalLeafSurface');
  const childCollRow = childLeaf.querySelector('[data-typed-edge="collection_refs"]');
  assert.ok(childCollRow && childCollRow.querySelector('[data-explode-tile="tile:pubs:root"]'), 'non-series collection_refs pill rendered');

  const parentPill = childLeaf.querySelector('[data-explode-tile="tile:sys:simulator"]');
  assert.ok(parentPill);
  parentPill.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:simulator');
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:sys:simulator');

  const parentLeaf = rt.doc.getElementById('fractalLeafSurface');
  const calledByRow = parentLeaf.querySelector('[data-typed-edge="called_by"]');
  assert.equal(calledByRow.querySelectorAll('[data-explode-tile]').length, 24);
  const moreBtn = calledByRow.querySelector('[data-more-callers-edge="called_by"]');
  assert.equal(moreBtn.textContent, '+3 more callers');
  moreBtn.fire('click');
  assert.equal(calledByRow.querySelectorAll('[data-explode-tile]').length, 27);

  // Back returns to child drawer, then Back closes child drawer
  tf.navigateBack();
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:sub:simulator.cabr_flow_router');
  tf.navigateBack();
  assert.equal(tf.getFractalState().activeLeafTileId, null);

  // Patch mutation verifies canonical public ETag lazily when skipped at entry
  assert.equal(tf.getFractalState().publicGraphEtagVerified, false);
  const patchRes = await tf.submitTilePatch({
    fetchImpl: async () => ({ status: 201, async json() { return { patch_id: 'p-lazy', receipt: { seq: 1 }, graph_etag: 'etag-next', public_graph_etag: 'pub-next' }; } }),
    bearerToken: 'tok-patch',
    origin: 'https://play.foundups.com',
    patchId: 'p-lazy',
    tenant: 'foundups_core',
    scope: 'public_mall',
    op: 'reorder_children',
    targetTileId: 'tile:sys:simulator',
    payload: {}
  });
  assert.equal(patchRes.ok, true);
});

await check('22. HPC Build v24 tile parity on flat FoundUps Mall & Fractal Mall (front/back flip, OSP, expand, Shop chip, aria-current)', async () => {
  const rt = createRuntime();
  const openedDetailIds = [];
  rt.sandbox.mallPlanes = {
    openFoundUpById(fid) { openedDetailIds.push(fid); },
    openFoundUp() {},
    setCatalog() {},
    closeView() {}
  };
  const navEl = rt.doc.createElement('nav');
  navEl.id = 'mallProjection';
  rt.doc.body.insertBefore(navEl, rt.wrapper);

  const realCatalog = JSON.parse(readFileSync(join(memberRoot, 'mall-video-catalog.json'), 'utf8'));
  const tf = rt.sandbox.mallTileField;
  tf.initialize(realCatalog);

  // Shop chip exists, filters marketplace/gotjunk, and redundant HPC shortcut chip is absent
  assert.equal(navEl.querySelector('[data-hpc-shortcut]'), null, 'redundant top HPC shortcut chip must be removed');
  const shopChip = navEl.querySelector('[data-scope-group="shop"]');
  assert.ok(shopChip, 'Shop discovery filter chip must exist');
  shopChip.fire('click');
  assert.deepEqual([...tf.getCatalog().map(x => x.foundup_id)], ['gotjunk_001']);
  shopChip.fire('click'); // toggles back to full catalog
  assert.equal(tf.getCatalog().length, realCatalog.length);

  // Flat non-video tile renders HPC .mall-card-front / .mall-card-back + OSP + expand button
  const gjFlat = rt.doc.querySelector('.mall-tile[data-foundup-id="gotjunk_001"]');
  assert.ok(gjFlat);
  const flatFront = gjFlat.querySelector('.mall-card-front');
  const flatBack = gjFlat.querySelector('.mall-card-back');
  assert.ok(flatFront && flatBack, 'flat tile must wrap front/back faces');
  assert.equal(flatFront.hidden, false);
  assert.equal(flatBack.hidden, true);
  assert.equal(gjFlat.querySelectorAll('.mall-tile-osp-row').length, 3, 'Outcome/Solution/Pain rows rendered on flat card back');
  assert.ok(gjFlat.querySelector('.mall-card-public-launch'), 'teal/purple public launch CTA rendered');

  // Single tap on non-video flat tile flips in place; Back to portrait unflips; expand calls openFoundUpById
  gjFlat.fire('click');
  assert.equal(gjFlat.classList.contains('is-card-flipped'), true);
  assert.equal(flatFront.hidden, true);
  assert.equal(flatBack.hidden, false);
  gjFlat.querySelector('.mall-card-flip-back').fire('click');
  assert.equal(gjFlat.classList.contains('is-card-flipped'), false);
  gjFlat.fire('keydown', { key: 'i' });
  assert.equal(gjFlat.classList.contains('is-card-flipped'), true, 'i shortcut flips card in place');
  gjFlat.fire('keydown', { key: 'Escape' });
  assert.equal(gjFlat.classList.contains('is-card-flipped'), false, 'Escape restores front face');
  gjFlat.querySelector('.mall-card-expand-detail').fire('click');
  assert.deepEqual([...openedDetailIds], ['gotjunk_001']);

  // Switch to Fractal Mall and verify container + leaf cards emulate HPC front/back + flip + expand + active highlight
  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);
  tf.loadFractalGraph(pub);

  const rootCard = rt.doc.querySelector('.fractal-tile.is-parent');
  assert.ok(rootCard && rootCard.querySelector('.mall-card-front') && rootCard.querySelector('.mall-card-back'));
  const rootFront = rootCard.querySelector('.mall-card-front');
  const rootBack = rootCard.querySelector('.mall-card-back');
  assert.ok(rootFront.querySelector('.mall-card-flip') && rootFront.querySelector('.mall-card-expand-detail'));
  rootFront.querySelector('.mall-card-flip').fire('click');
  assert.equal(rootCard.classList.contains('is-card-flipped'), true, 'fractal container flips in place via About');
  assert.equal(rootFront.hidden, true);
  assert.equal(rootBack.hidden, false);
  const openChildrenBtn = rootBack.querySelector('.fractal-card-open-children');
  assert.ok(openChildrenBtn, 'container back has Open items CTA');
  const rootTid = rootCard.dataset.tileId;
  openChildrenBtn.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, rootTid, 'Open items CTA explodes into children cleanly');

  // Navigate to a grid containing both parent & leaf tiles (tile:space:hpc has child tile:engine:autopost)
  tf.exitFractalMode({ skipRender: true });
  tf.loadFractalGraph(pub);
  const hpcExp = tf.explodeTile('tile:space:hpc');
  assert.equal(hpcExp.ok, true);
  const leafCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:engine:autopost"]');
  assert.ok(leafCard, 'leaf tile in child grid must render');
  assert.equal(tf.flipTile('tile:engine:autopost', true), true, 'public flipTile works on fractal tiles');
  assert.equal(leafCard.classList.contains('is-card-flipped'), true);
  leafCard.fire('keydown', { key: 'Escape' });
  assert.equal(leafCard.classList.contains('is-card-flipped'), false);

  leafCard.querySelector('.fractal-card-expand').fire('click');
  const leafSurface = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leafSurface.hidden, false);
  assert.equal(leafCard.getAttribute('aria-current'), 'true', 'active tile marked aria-current like HPC floating stage');
  assert.equal(leafCard.getAttribute('data-fractal-flipped'), 'true');
});

await check('23. Canonical Element Mode bar (video default, pictures/podcast/cards), TOOL/APP kind chips & honest offline media states', () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  const client = rt.sandbox.mallTileGraphClient;
  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);

  // Add explicit metadata overrides + an offline podcast/antifafm tile
  pub.tiles['tile:sys:simulator'].metadata.foundup_kind = 'application';
  pub.tiles['tile:sub:simulator.cabr_flow_router'].metadata.foundup_kind = 'tool';
  pub.tiles['tile:stream:antifafm_demo'] = makeTile({
    tile_id: 'tile:stream:antifafm_demo',
    display_name: 'AntifaFM Radio Stream',
    tile_kind: 'wikitube_stream',
    parent_tile_id: 'tile:mall:root',
    metadata: {
      foundup_kind: 'application',
      canonical_element_modes: ['video', 'podcast', 'cards']
    }
  });
  pub.tiles['tile:mockup:build_canvas'] = makeTile({
    tile_id: 'tile:mockup:build_canvas',
    display_name: 'BuildCanvas',
    tile_kind: 'mockup_cube',
    parent_tile_id: 'tile:mall:root',
    metadata: {
      foundup_kind: 'application',
      canonical_element_modes: ['pictures', 'cards']
    }
  });
  pub.tiles['tile:mall:root'].children_tile_ids.push('tile:stream:antifafm_demo', 'tile:mockup:build_canvas');

  assert.deepEqual([...client.ELEMENT_MODES], ['video', 'pictures', 'podcast', 'cards']);
  assert.equal(client.ELEMENT_MODE_LABELS.video, 'Video');
  assert.equal(client.ELEMENT_MODE_LABELS.pictures, 'Pictures');
  assert.equal(client.ELEMENT_MODE_LABELS.podcast, 'Podcast / Audio');
  assert.equal(client.ELEMENT_MODE_LABELS.cards, 'Cards / Tools');

  tf.loadFractalGraph(pub);

  // Default visitor-facing active mode is 'video'
  assert.equal(tf.getFractalElementMode(), 'video');
  assert.equal(tf.getFractalState().elementMode, 'video');
  assert.equal(rt.fieldEl.getAttribute('data-element-mode'), 'video');
  const grid = rt.doc.getElementById('fractalTileGrid');
  assert.equal(grid.getAttribute('data-element-mode'), 'video');

  const elemBar = rt.doc.querySelector('[data-fractal-element-bar]');
  assert.ok(elemBar, 'element mode bar mounted inside #fractalControls');
  assert.equal(rt.doc.getElementById('fractalControls').contains(elemBar), true);
  assert.deepEqual(
    elemBar.querySelectorAll('[data-element-mode]').map(b => b.dataset.elementMode),
    ['video', 'pictures', 'podcast', 'cards']
  );
  assert.equal(elemBar.querySelector('[data-element-mode="video"]').getAttribute('aria-selected'), 'true');

  // Verify TOOL / APP kind chips & honest offline media indicator in video mode
  const simCard = grid.querySelector('.fractal-tile[data-tile-id="tile:sys:simulator"]');
  assert.ok(simCard);
  assert.equal(simCard.querySelector('[data-foundup-kind]').textContent, 'APP');
  assert.match(simCard.querySelector('[data-media-availability]').textContent, /No video stream in local snapshot/i);

  const streamCard = grid.querySelector('.fractal-tile[data-tile-id="tile:stream:root"]');
  assert.ok(streamCard);
  assert.equal(streamCard.querySelector('[data-foundup-kind]').textContent, 'APP');
  assert.match(streamCard.querySelector('[data-media-availability]').textContent, /Local snapshot metadata/i);

  // BuildCanvas with canonical_element_modes ['pictures','cards'] and NO poster/image/gallery reports available: false
  const buildCanvasStatus = client.deriveElementMediaStatus(pub.tiles['tile:mockup:build_canvas'], 'pictures');
  assert.equal(buildCanvasStatus.available, false);
  assert.equal(buildCanvasStatus.state, 'snapshot_unavailable');
  assert.equal(client.deriveElementMediaStatus(pub.tiles['tile:stream:antifafm_demo'], 'podcast').available, false);

  // Switch modes via UI buttons and setFractalElementMode API
  for (const mode of ['pictures', 'podcast', 'cards', 'video']) {
    const btn = elemBar.querySelector(`[data-element-mode="${mode}"]`);
    assert.ok(btn, `element mode button exists for ${mode}`);
    btn.fire('click');
    assert.equal(tf.getFractalElementMode(), mode);
    assert.equal(tf.getFractalState().elementMode, mode);
    assert.equal(rt.fieldEl.getAttribute('data-element-mode'), mode);
    assert.equal(grid.getAttribute('data-element-mode'), mode);
    assert.equal(elemBar.querySelector(`[data-element-mode="${mode}"]`).getAttribute('aria-selected'), 'true');
    if (mode === 'pictures') {
      const bcCard = grid.querySelector('.fractal-tile[data-tile-id="tile:mockup:build_canvas"]');
      assert.ok(bcCard);
      const bcAvail = bcCard.querySelector('[data-media-availability]');
      assert.equal(bcAvail.dataset.mediaAvailability, 'snapshot_unavailable');
      assert.match(bcAvail.textContent, /no image\/poster offline/i);
    }
  }

  // Verify TOOL chip inside Simulator children
  tf.explodeTile('tile:sys:simulator');
  const cabrCard = grid.querySelector('.fractal-tile[data-tile-id="tile:sub:simulator.cabr_flow_router"]');
  assert.ok(cabrCard);
  assert.equal(cabrCard.querySelector('[data-foundup-kind]').textContent, 'TOOL');

  // Invalid element mode rejected gracefully
  assert.equal(tf.setFractalElementMode('hologram'), false);
  assert.equal(tf.getFractalElementMode(), 'video');
});

await check('24. In-Mall paper chapter reader, JHR/ROC report reader, escaped Markdown, Prev/Next + Back & selectSourceFile blob preview', () => {
  const rt = createRuntime();
  const tf = rt.sandbox.mallTileField;
  let scrolledY = 0;
  rt.sandbox.scrollY = 0;
  rt.sandbox.scrollTo = (_x, y) => { scrolledY = y; rt.sandbox.scrollY = y; };

  const paperPath = 'WSP_knowledge/docs/Papers/rESP_Quantum_Self_Reference.md';
  const jhrPath = 'modules/foundups/esingularity/jhr/JHR_001.md';
  const simFilePath = 'modules/foundups/simulator/mesa_model.py';
  const fullSha = '7432d31e5a68544d2bbab6715f02f64b0b5b6f85';
  const shortSha = '7432d31e5';

  rt.sandbox.__PFMALL_EMBEDDED_CONTENT__ = {
    [paperPath]: [
      '# Title Header',
      '## 1. Bell State Foundations',
      'Intro with **bold** and `inline_code` plus <script>alert(1)</script> raw tag.',
      '- First item',
      '```python',
      'print("escaped <tag>")',
      '```',
      '## 2. Empirical Protocol',
      'Chapter two body at **exact** line range.'
    ].join('\n'),
    [jhrPath]: '# JHR #001\nHyperscalers in Fukui.',
    [simFilePath]: 'class FoundUpsModel:\n    def step(self):\n        return True\n'
  };

  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);
  pub.source_revision = fullSha;

  // Add chapter children to rESP paper and repo_path to JHR #001
  const paperId = 'tile:opus:papers.resp_quantum_self_reference.md';
  const ch1Id = `${paperId}.ch01`;
  const ch2Id = `${paperId}.ch02`;
  pub.tiles[paperId].action_target.repo_path = paperPath;
  pub.tiles[paperId].children_tile_ids = [ch1Id, ch2Id];
  pub.tiles[paperId].metadata.chapter_count = 2;
  pub.tiles[paperId].metadata.source_inspection = {
    repo_path: paperPath,
    source_revision: fullSha,
    line_start: 1,
    line_end: 9
  };

  pub.tiles[ch1Id] = makeTile({
    tile_id: ch1Id,
    display_name: '1. Bell State Foundations',
    tile_kind: 'opus_item',
    parent_tile_id: paperId,
    action_target: {
      repo_path: paperPath,
      primary_url: `https://github.com/FOUNDUPS/Foundups-Agent/blob/${fullSha}/${paperPath}#L2-L7`
    },
    metadata: {
      chapter_index: 1,
      chapter_count: 2,
      start_line: 2,
      end_line: 7,
      parent_document_title: pub.tiles[paperId].display_name,
      chapter_excerpt: 'Fallback excerpt should not override embedded blob',
      source_inspection: { repo_path: paperPath, source_revision: fullSha, line_start: 2, line_end: 7 }
    }
  });
  pub.tiles[ch2Id] = makeTile({
    tile_id: ch2Id,
    display_name: '2. Empirical Protocol',
    tile_kind: 'opus_item',
    parent_tile_id: paperId,
    action_target: {
      repo_path: paperPath,
      primary_url: `https://github.com/FOUNDUPS/Foundups-Agent/blob/${fullSha}/${paperPath}#L8-L9`
    },
    metadata: {
      chapter_index: 2,
      chapter_count: 2,
      start_line: 8,
      end_line: 9,
      parent_document_title: pub.tiles[paperId].display_name,
      chapter_excerpt: 'Chapter 2 fallback excerpt'
    }
  });

  // JHR report without embedded blob falls back cleanly to unavailable notice or excerpt
  pub.tiles['tile:opus:jhr.001'].action_target.repo_path = jhrPath;
  pub.tiles['tile:opus:jhr.002'].action_target.repo_path = 'modules/foundups/esingularity/jhr/JHR_002_MISSING.md';

  const sourceIndex = {
    schema_version: 'fractal_source_file_index.v1',
    scope: 'public_mall',
    public_hpc_surface_allowed: false,
    repository_slug: 'FOUNDUPS/Foundups-Agent',
    source_revision: fullSha,
    counts: { tiles: 1, files: 1 },
    tiles: {
      'tile:sys:simulator': {
        registry_id: 'foundups.simulator',
        path_prefix: 'modules/foundups/simulator/',
        files: ['mesa_model.py'],
        metadata_only_files: [],
        gitlinks: []
      }
    }
  };

  tf.loadFractalGraph(pub, { sourceFileIndex: sourceIndex });

  // Open paper container -> chapter grid, capture scroll, click Chapter 1
  tf.explodeTile('tile:opus:papers');
  tf.explodeTile(paperId);
  rt.wrapper.scrollTop = 185;
  rt.sandbox.scrollY = 65;

  const ch1Card = rt.doc.querySelector(`.fractal-tile[data-tile-id="${ch1Id}"]`);
  assert.ok(ch1Card, 'chapter 1 tile rendered in paper chapter grid');
  assert.equal(ch1Card.dataset.foundupKind, 'card', 'papers and chapters carry card element kind');
  assert.equal(ch1Card.querySelector('[data-foundup-kind]')?.textContent, 'CARD');
  assert.ok(ch1Card.querySelector('[data-card-excerpt="true"]'), 'chapter card renders front excerpt');
  assert.deepEqual([...rt.sandbox.mallTileGraphClient.deriveElementModes(pub.tiles[paperId])], ['cards']);
  assert.equal(rt.sandbox.mallTileGraphClient.deriveElementMediaStatus(pub.tiles[ch1Id], 'cards').label, 'Card element · Papers & text');
  assert.equal(rt.sandbox.mallTileGraphClient.deriveElementMediaStatus(pub.tiles[ch1Id], 'video').available, false);
  ch1Card.fire('click');

  const leaf = rt.doc.getElementById('fractalLeafSurface');
  const reader = leaf.querySelector('[data-document-reader="true"]');
  assert.ok(reader, 'document reader rendered for chapter 1');
  assert.equal(reader.querySelector('[data-reader-revision]').textContent, `@ ${shortSha}`);
  assert.equal(reader.querySelector('[data-reader-repo-path]').textContent, paperPath);
  assert.equal(reader.querySelector('[data-reader-lines]').textContent, 'L2-L7');
  const readerBodyHtml = reader.querySelector('[data-document-body]').innerHTML;
  assert.match(readerBodyHtml, /Bell State Foundations/);
  assert.match(readerBodyHtml, /<strong>bold<\/strong>/);
  assert.match(readerBodyHtml, /<code>inline_code<\/code>/);
  assert.equal(readerBodyHtml.includes('<script>alert(1)</script>'), false, 'raw HTML script tag MUST be escaped');
  assert.ok(readerBodyHtml.includes('&lt;script&gt;alert(1)&lt;/script&gt;'));
  assert.match(readerBodyHtml, /<pre class="fractal-md-code"/);
  assert.equal(reader.querySelector('[data-reader-prev-chapter]'), null, 'no Prev button on chapter 1');

  // Next Chapter button calls explodeTile(ch2Id) and preserves Back stack + scroll!
  const nextBtn = reader.querySelector('[data-reader-next-chapter]');
  assert.ok(nextBtn, 'Next Chapter button rendered on chapter 1');
  nextBtn.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, ch2Id);
  assert.equal(tf.getFractalState().activeLeafTileId, ch2Id);
  const reader2 = rt.doc.getElementById('fractalLeafSurface').querySelector('[data-document-reader="true"]');
  assert.equal(reader2.querySelector('[data-reader-lines]').textContent, 'L8-L9');
  assert.match(reader2.querySelector('[data-document-body]').innerHTML, /Empirical Protocol/);
  assert.ok(reader2.querySelector('[data-reader-prev-chapter]'), 'Prev Chapter button rendered on chapter 2');

  // Back from chapter 2 restores chapter 1 drawer inside paperId grid + exact scrollTop/scrollY!
  tf.navigateBack();
  assert.equal(tf.getFractalState().currentFocusTileId, paperId);
  assert.equal(tf.getFractalState().activeLeafTileId, ch1Id);
  assert.equal(rt.wrapper.scrollTop, 185, 'Back restores wrapper scrollTop');
  assert.equal(scrolledY, 65, 'Back restores window scrollY');

  // JHR report with embedded blob & missing blob honest unavailable notice
  tf.openLeafSurface('tile:opus:jhr.001');
  assert.match(rt.doc.getElementById('fractalLeafSurface').querySelector('[data-document-body]').innerHTML, /Hyperscalers in Fukui/);
  tf.openLeafSurface('tile:opus:jhr.002');
  assert.ok(
    rt.doc.getElementById('fractalLeafSurface').querySelector('[data-reader-unavailable="true"]'),
    'missing local blob renders honest unavailable notice'
  );

  // selectSourceFile renders inline [data-source-blob-preview="true"] @ shortSha + preserves GitHub permalink
  tf.explodeTile('tile:sys:simulator');
  tf.openLeafSurface('tile:sys:simulator');
  const selRes = tf.selectSourceFile(simFilePath);
  assert.equal(selRes.ok, true);
  const blobPreview = rt.doc.getElementById('fractalLeafSurface').querySelector('[data-source-blob-preview="true"]');
  assert.ok(blobPreview, 'selectSourceFile renders inline [data-source-blob-preview="true"]');
  assert.match(blobPreview.innerHTML, new RegExp(`@ ${shortSha}`));
  assert.match(blobPreview.innerHTML, /class FoundUpsModel:/);
  assert.ok(rt.doc.getElementById('fractalLeafSurface').querySelector('[data-selected-source-file-link]'), 'GitHub permalink preserved');

  // Jump from Simulator drawer -> Back restores Simulator drawer + blob preview
  tf.explodeTile('tile:sub:simulator.cabr_flow_router', { fromLeafDrawer: true });
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sub:simulator.cabr_flow_router');
  tf.navigateBack();
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:sys:simulator');
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:sys:simulator');
  assert.ok(
    rt.doc.getElementById('fractalLeafSurface').querySelector('[data-source-blob-preview="true"]'),
    'Back restores selected source file blob preview'
  );
});

await check('25. Clean-front floating canvas default, + > Interface docked persistence, single bottom dock, Home/Back/Close, sibling replacement & parent-scoped guided browse', () => {
  const rt = createRuntime({ innerWidth: 1440, innerHeight: 900 });
  const tf = rt.sandbox.mallTileField;
  const arch = buildArchitectFixture();
  const pub = projectPublicFixture(arch);

  const paperId = 'tile:opus:papers.resp_quantum_self_reference.md';
  const ch1Id = `${paperId}.ch01`;
  const ch2Id = `${paperId}.ch02`;
  const ch3Id = `${paperId}.ch03`;
  pub.tiles[paperId].children_tile_ids = [ch1Id, ch2Id, ch3Id];
  pub.tiles[paperId].metadata.chapter_count = 3;
  [
    [ch1Id, '1. Bell State', 1],
    [ch2Id, '2. CMST Protocol', 2],
    [ch3Id, '3. Conclusion', 3]
  ].forEach(([cid, title, idx]) => {
    pub.tiles[cid] = makeTile({
      tile_id: cid,
      display_name: title,
      tile_kind: 'opus_item',
      parent_tile_id: paperId,
      action_target: { repo_path: 'WSP_knowledge/docs/Papers/rESP_Quantum_Self_Reference.md' },
      metadata: { chapter_index: idx, chapter_count: 3, chapter_excerpt: `Excerpt for ${title}` }
    });
  });

  // Fresh desktop defaults to FLOATING canvas and single bottom dock with sheet closed
  tf.loadFractalGraph(pub, { cleanCanvas: true });
  assert.equal(tf.getFractalState().cleanCanvas, true);
  assert.equal(tf.getCanvasMode(), 'floating', 'desktop fresh default is floating');
  assert.equal(tf.isGuidedAutoplayEnabled(), true, 'guided autoplay defaults ON');
  assert.equal(rt.doc.querySelectorAll('[data-fractal-search-input]').length, 1, 'exactly one search surface');
  assert.equal(rt.doc.querySelector('[data-fractal-dock-sheet]').hidden, true, 'upward + sheet starts closed');

  // Entering paper changes tile field to chapter children; opening ch01 mounts canvas BEFORE grid (never below grid)
  tf.explodeTile('tile:opus:papers');
  tf.explodeTile(paperId);
  const grid = rt.doc.getElementById('fractalTileGrid');
  assert.deepEqual(
    grid.querySelectorAll('.fractal-tile').map(el => el.dataset.tileId),
    [ch1Id, ch2Id, ch3Id]
  );

  tf.explodeTile(ch1Id);
  assert.equal(tf.getFractalState().currentFocusTileId, paperId, 'sibling leaf keeps current parent child grid');
  assert.equal(tf.getFractalState().activeLeafTileId, ch1Id);
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leaf.getAttribute('data-canvas-mode'), 'floating');
  assert.ok(rt.fieldEl.children.indexOf(leaf) < rt.fieldEl.children.indexOf(grid), 'canvas mounted above grid, never appended below grid');

  // Sibling selection replaces content in SAME canvas without losing child grid
  tf.explodeTile(ch2Id);
  assert.equal(tf.getFractalState().currentFocusTileId, paperId);
  assert.equal(tf.getFractalState().activeLeafTileId, ch2Id);
  assert.equal(grid.querySelectorAll('.fractal-tile').length, 3);

  // Drag position clamped inside viewport while tiles stay clickable
  const pos = tf.setCanvasPosition(42, 56);
  assert.deepEqual({ ...pos }, { x: 42, y: 56 });
  assert.equal(leaf.style.left, '42px');
  assert.equal(leaf.style.top, '56px');

  // Switch to Docked via + > Interface persists per device in localStorage
  tf.setDockSheetOpen(true);
  assert.equal(rt.doc.querySelector('[data-fractal-dock-sheet]').hidden, false);
  const dockBtn = rt.doc.querySelector('[data-interface-canvas-mode="docked"]');
  dockBtn.fire('click');
  assert.equal(tf.getCanvasMode(), 'docked');
  assert.equal(rt.sandbox.localStorage.getItem('pfmall.canvas_mode.desktop'), 'docked');

  // Close dismisses content canvas without losing current parent place
  tf.closeContentCanvas();
  assert.equal(tf.getFractalState().activeLeafTileId, null);
  assert.equal(tf.getFractalState().currentFocusTileId, paperId);

  // Parent-scoped guided browse advances strictly inside current parent children & stops on Home/pause
  tf.setGuidedOrder('sequential');
  const s1 = tf.stepGuidedBrowse();
  assert.equal(s1.ok, true);
  assert.equal(s1.parentTileId, paperId);
  assert.ok([ch1Id, ch2Id, ch3Id].includes(s1.tileId));
  tf.setGuidedOrder('shuffle');
  const s2 = tf.stepGuidedBrowse();
  assert.equal(s2.ok, true);
  assert.equal(s2.parentTileId, paperId);
  assert.notEqual(s2.tileId, s1.tileId);

  // Persistent autoplay OFF wins across reload
  tf.setGuidedAutoplayEnabled(false);
  assert.equal(rt.sandbox.localStorage.getItem('pfmall.guided_autoplay'), 'off');

  // Home returns to root from deep depth cleanly
  const homeRes = tf.navigateHome();
  assert.equal(homeRes.ok, true);
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:mall:root');
  assert.equal(tf.getFractalState().navigationDepth, 0);
  assert.equal(tf.getFractalState().activeLeafTileId, null);

  // Reload honors saved docked desktop preference and saved autoplay OFF
  tf.loadFractalGraph(pub, { cleanCanvas: true });
  assert.equal(tf.getCanvasMode(), 'docked', 'saved desktop docked preference survives reload');
  assert.equal(tf.isGuidedAutoplayEnabled(), false, 'saved autoplay OFF wins across reload');
});

await check('26. Content-first clean canvas reader, quiet card media status, preserved source details & adaptive hybrid pointer capability', () => {
  const fullSha = '7bc8577d24b9e6a871b242a7e5c57010f5f7a4b5';
  const shortSha = fullSha.slice(0, 9);
  const paperPath = 'WSP_knowledge/docs/Papers/rESP_Quantum_Self_Reference.md';

  // Single runtime exercising hybrid touchscreen desktop, coarse-only tablet, and narrow phone profiles
  let mediaMatcher = q => q === '(pointer: coarse)' || q === '(any-pointer: fine)' || q === '(any-hover: hover)';
  const hybridRt = createRuntime({
    innerWidth: 1440,
    innerHeight: 900,
    matchMedia: q => ({ matches: mediaMatcher(q) })
  });
  const tf = hybridRt.sandbox.mallTileField;
  assert.equal(tf.getCanvasDeviceProfile(), 'desktop', 'large hybrid touchscreen with fine pointer stays desktop');

  // Pure coarse tablet/touch-only without fine pointer or hover -> phone/touch docked default
  hybridRt.sandbox.innerWidth = 1024;
  mediaMatcher = q => q === '(pointer: coarse)';
  assert.equal(tf.getCanvasDeviceProfile(), 'phone', 'coarse-only touch device resolves phone/docked profile');

  // Narrow viewport -> phone profile
  hybridRt.sandbox.innerWidth = 390;
  mediaMatcher = () => false;
  assert.equal(tf.getCanvasDeviceProfile(), 'phone', 'narrow viewport resolves phone profile');

  // Restore hybrid desktop laptop profile for content-first canvas checks
  hybridRt.sandbox.innerWidth = 1440;
  mediaMatcher = q => q === '(pointer: coarse)' || q === '(any-pointer: fine)' || q === '(any-hover: hover)';
  assert.equal(tf.getCanvasDeviceProfile(), 'desktop');

  // Seed embedded markdown blob for content-first clean canvas check
  hybridRt.sandbox.__PFMALL_EMBEDDED_CONTENT__ = {
    [paperPath]: [
      '# rESP Paper',
      '## 1. Bell State Foundations',
      'Actual chapter prose visible immediately at top of canvas.',
      'Second paragraph of verified paper content.',
      '## 2. Empirical Protocol',
      'Protocol verification text.'
    ].join('\n')
  };

  const pub = projectPublicFixture(buildArchitectFixture());
  pub.source_revision = fullSha;
  const paperId = 'tile:opus:papers.resp_quantum_self_reference.md';
  const ch1Id = `${paperId}.ch01`;
  const ch2Id = `${paperId}.ch02`;
  pub.tiles[paperId].children_tile_ids = [ch1Id, ch2Id];
  pub.tiles[paperId].metadata.chapter_count = 2;
  pub.tiles[ch1Id] = makeTile({
    tile_id: ch1Id,
    display_name: '1. Bell State Foundations',
    tile_kind: 'opus_item',
    parent_tile_id: paperId,
    action_target: {
      repo_path: paperPath,
      primary_url: `https://github.com/FOUNDUPS/Foundups-Agent/blob/${fullSha}/${paperPath}#L2-L4`
    },
    metadata: {
      chapter_index: 1,
      chapter_count: 2,
      start_line: 2,
      end_line: 4,
      parent_document_title: pub.tiles[paperId].display_name,
      chapter_excerpt: 'Fallback excerpt',
      source_inspection: { repo_path: paperPath, source_revision: fullSha, line_start: 2, line_end: 4 }
    }
  });
  pub.tiles[ch2Id] = makeTile({
    tile_id: ch2Id,
    display_name: '2. Empirical Protocol',
    tile_kind: 'opus_item',
    parent_tile_id: paperId,
    action_target: {
      repo_path: paperPath,
      primary_url: `https://github.com/FOUNDUPS/Foundups-Agent/blob/${fullSha}/${paperPath}#L5-L6`
    },
    metadata: { chapter_index: 2, chapter_count: 2, start_line: 5, end_line: 6, chapter_excerpt: 'Ch2 excerpt' }
  });

  tf.loadFractalGraph(pub, { cleanCanvas: true });
  assert.equal(tf.getCanvasMode(), 'floating', 'hybrid desktop defaults to floating canvas');

  // Open paper chapter in cleanCanvas mode
  tf.explodeTile('tile:opus:papers');
  tf.explodeTile(paperId);
  tf.explodeTile(ch1Id);

  const leaf = hybridRt.doc.getElementById('fractalLeafSurface');
  const html = leaf.innerHTML;
  const primaryBody = leaf.querySelector('[data-canvas-primary-body="true"]');
  const detailsEl = leaf.querySelector('[data-canvas-details="true"]');
  assert.ok(primaryBody, 'clean canvas renders primary content body container');
  assert.ok(detailsEl, 'clean canvas tucks metadata into collapsible Details');
  assert.equal(detailsEl.hasAttribute('open'), false, 'Details disclosure starts collapsed');
  assert.ok(
    html.indexOf('data-canvas-primary-body="true"') < html.indexOf('data-canvas-details="true"'),
    'primary chapter body renders BEFORE secondary metadata details'
  );
  assert.match(primaryBody.innerHTML, /Actual chapter prose visible immediately at top of canvas/);
  assert.equal(Boolean(leaf.querySelector('[data-leaf-media-status]')), false, 'no irrelevant video-unavailable banner on paper card');

  // Source identity & chapter links remain preserved inside collapsed Details
  assert.equal(detailsEl.querySelector('[data-reader-revision]').textContent, `@ ${shortSha}`);
  assert.equal(detailsEl.querySelector('[data-reader-repo-path]').textContent, paperPath);
  assert.equal(detailsEl.querySelector('[data-reader-lines]').textContent, 'L2-L4');
  assert.ok(detailsEl.querySelector('[data-chapter-index]'), 'chapter index preserved inside Details');
  assert.match(detailsEl.innerHTML, /Open verified target/);

  // Compact header next-chapter button switches chapter without expanding Details
  const nextStepBtn = leaf.querySelector('[data-reader-next-chapter]');
  assert.ok(nextStepBtn, 'compact header renders next-chapter button');
  nextStepBtn.fire('click');
  assert.equal(tf.getFractalState().activeLeafTileId, ch2Id);
  assert.match(
    hybridRt.doc.getElementById('fractalLeafSurface').querySelector('[data-canvas-primary-body="true"]').innerHTML,
    /Protocol verification text/
  );

  // Tool/subcomponent tile in cleanCanvas also suppresses irrelevant video banner
  tf.explodeTile('tile:sys:simulator');
  tf.openLeafSurface('tile:sub:simulator.cabr_flow_router');
  assert.equal(
    Boolean(hybridRt.doc.getElementById('fractalLeafSurface').querySelector('[data-leaf-media-status]')),
    false,
    'no irrelevant video-unavailable banner on tool tile in cleanCanvas'
  );

  // Saved hybrid desktop preference survives phone adaptation and return to wide layout
  tf.setCanvasMode('docked', { persist: true });
  assert.equal(hybridRt.sandbox.localStorage.getItem('pfmall.canvas_mode.desktop'), 'docked');
  hybridRt.wrapper.scrollTop = 240;
  tf.explodeTile('tile:opus:papers');
  tf.navigateBack();
  assert.equal(hybridRt.wrapper.scrollTop, 240, 'Back preserves scrollTop on existing scroll owner while docked');

  // Narrow to phone profile -> docked phone layout; return to wide desktop -> restores saved desktop preference
  hybridRt.sandbox.innerWidth = 390;
  mediaMatcher = () => false;
  assert.equal(tf.getCanvasDeviceProfile(), 'phone');
  tf.loadFractalGraph(pub, { cleanCanvas: true });
  assert.equal(tf.getCanvasMode(), 'docked', 'phone adaptation resolves docked');

  hybridRt.sandbox.innerWidth = 1440;
  mediaMatcher = q => q === '(pointer: coarse)' || q === '(any-pointer: fine)' || q === '(any-hover: hover)';
  tf.loadFractalGraph(pub, { cleanCanvas: true });
  assert.equal(tf.getCanvasMode(), 'docked', 'saved hybrid desktop mode restores on return to wide layout');

  // CSS scroll-owner regression: docked canvas uses sticky stage inside bounded wrapper while floating stays fixed
  const fieldCss = readFileSync(join(memberRoot, 'css', 'mall-tile-field.css'), 'utf8');
  assert.match(
    fieldCss,
    /\.mall-tile-field-wrapper\.fractal-field-wrapper\s*\{[^}]*max-height:\s*100dvh;[^}]*overflow-y:\s*auto;/s,
    'fractal-field-wrapper bounds scroll container for sticky docked stage'
  );
  assert.match(
    fieldCss,
    /\.fractal-clean-canvas\s*\{[^}]*overflow:\s*visible;[^}]*padding:\s*0\.6rem 0\.75rem 7\.8rem 0\.75rem;/s,
    'clean canvas preserves sticky ancestry and bottom dock + context strip clearance'
  );
  assert.match(
    fieldCss,
    /\.fractal-clean-canvas #fractalLeafSurface\[data-canvas-mode="docked"\]\s*\{[^}]*position:\s*sticky;[^}]*top:\s*0\.6rem;[^}]*z-index:\s*30;/s,
    'docked clean canvas stays pinned via sticky stage during child grid scroll'
  );
  assert.match(
    fieldCss,
    /\.fractal-clean-canvas #fractalLeafSurface\[data-canvas-mode="floating"\]\s*\{[^}]*position:\s*fixed;[^}]*z-index:\s*50;/s,
    'floating clean canvas remains fixed overlay'
  );
  assert.doesNotMatch(
    fieldCss,
    /\.fractal-clean-canvas \.mall-tile\.fractal-tile\s*\{[^}]*aspect-ratio:\s*auto;/s,
    'clean-front tiles must preserve HPC 3/4 desktop & 9/16 mobile dimensions (never override aspect-ratio: auto)'
  );
});

await check('27. Layer 1: Recursive code-cube block entry, always-visible breadcrumbs/dimensions, Exit View & PWA standalone detection', () => {
  const fullSha = '7bc8577d24b9e6a871b242a7e5c57010f5f7a4b5';
  let standalone = true;
  const rt = createRuntime({
    innerWidth: 1440,
    innerHeight: 900,
    matchMedia: q => ({
      matches: q === '(display-mode: standalone)' ? standalone : false
    })
  });
  const tf = rt.sandbox.mallTileField;
  rt.sandbox.__PFMALL_EMBEDDED_CONTENT__ = {
    'modules/foundups/pfmall/shell_core.py': 'class PfmallShell:\n    def boot(self):\n        return True\n',
    'modules/foundups/pfmall/tests/test_shell.py': 'def test_boot():\n    assert True\n'
  };
  const pub = projectPublicFixture(buildArchitectFixture());
  pub.source_revision = fullSha;
  pub.tiles['tile:mod:foundups.pfmall'] = makeTile({
    tile_id: 'tile:mod:foundups.pfmall',
    display_name: 'p.fMALL Shell & API',
    tile_kind: 'system_cube',
    parent_tile_id: 'tile:mall:root',
    children_tile_ids: []
  });
  pub.tiles['tile:mall:root'].children_tile_ids.push('tile:mod:foundups.pfmall');

  const sfIndex = {
    schema_version: 'fractal_source_file_index.v1',
    scope: 'public_mall',
    public_hpc_surface_allowed: false,
    repository_slug: 'FOUNDUPS/Foundups-Agent',
    source_revision: fullSha,
    counts: { tiles: 1, files: 3 },
    tiles: {
      'tile:mod:foundups.pfmall': {
        registry_id: 'foundups.pfmall',
        path_prefix: 'modules/foundups/pfmall/',
        files: ['README.md', 'shell_core.py', 'tests/test_shell.py'],
        metadata_only_files: [],
        gitlinks: []
      }
    }
  };

  tf.loadFractalGraph(pub, { cleanCanvas: true, sourceFileIndex: sfIndex });
  const devInfo = tf.getDeviceRuntimeInfo();
  assert.equal(devInfo.profile, 'desktop');
  assert.equal(devInfo.pwaStandalone, true);
  assert.equal(devInfo.columns, 6);
  assert.equal(devInfo.aspectRatio, '3/4');
  assert.equal(rt.fieldEl.getAttribute('data-pwa-standalone'), 'true');
  assert.equal(rt.doc.querySelector('[data-fractal-context-strip]').hidden, false, 'context/dimension strip visible in cleanCanvas');

  // Clicking a code module cube ENTERS it into folder/file block tiles (never dead-ends on root!)
  const modCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:mod:foundups.pfmall"]');
  assert.ok(modCard, 'code module cube rendered at root');
  modCard.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:mod:foundups.pfmall');
  assert.equal(tf.getFractalState().codeBlockPath, '');
  const folderCard = rt.doc.querySelector('[data-code-block-kind="folder"][data-code-block-subpath="tests/"]');
  const fileCard = rt.doc.querySelector('[data-code-block-kind="file"][data-code-block-path="modules/foundups/pfmall/shell_core.py"]');
  assert.ok(folderCard, 'subfolder block card rendered inside code cube');
  assert.ok(fileCard, 'direct source file card rendered inside code cube');
  assert.match(rt.doc.querySelector('[data-fractal-live-breadcrumbs]').textContent, /p\.fMALL Shell & API \(Code Blocks\)/);

  // Drill into subfolder tests/ and click test_shell.py -> content-first canvas opens inline blob
  folderCard.fire('click');
  assert.equal(tf.getFractalState().codeBlockPath, 'tests/');
  const nestedFile = rt.doc.querySelector('[data-code-block-path="modules/foundups/pfmall/tests/test_shell.py"]');
  assert.ok(nestedFile, 'nested file card rendered inside tests/ block');
  nestedFile.fire('click');
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leaf.hidden, false);
  assert.match(leaf.querySelector('[data-canvas-primary-body="true"]').innerHTML, /def test_boot/);

  // Back climbs cleanly: closes canvas -> p.fMALL root blocks -> Mall root
  tf.navigateBack();
  assert.equal(tf.getFractalState().activeLeafTileId, null);
  assert.equal(tf.getFractalState().codeBlockPath, 'tests/');
  tf.navigateBack();
  assert.equal(tf.getFractalState().codeBlockPath, '');
  tf.navigateBack();
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:mall:root');
  assert.equal(tf.getFractalState().codeBlockPath, null);

  // Dimension pivot & Exit View back to categories
  assert.equal(tf.setFractalDimension('cards'), true);
  assert.equal(tf.getFractalState().activeDimension, 'cards');
  assert.equal(rt.doc.querySelector('[data-fractal-exit-dimension]').hidden, false);
  assert.equal(tf.exitFractalDimension(), true);
  assert.equal(tf.getFractalState().activeDimension, 'all');
  assert.equal(rt.doc.querySelector('[data-fractal-exit-dimension]').hidden, true);
});

await check('28. Layer 2: Hydrated real video catalog, video lane entry, Videos dimension wall pivot & Exit back to categories', () => {
  const rt = createRuntime({ innerWidth: 1440, innerHeight: 900 });
  const tf = rt.sandbox.mallTileField;
  const pub = projectPublicFixture(buildArchitectFixture());
  pub.tiles['tile:stream:lane.foundups_main'] = makeTile({
    tile_id: 'tile:stream:lane.foundups_main',
    display_name: 'FoundUps',
    tile_kind: 'wikitube_stream',
    parent_tile_id: 'tile:stream:root',
    children_tile_ids: []
  });
  pub.tiles['tile:stream:lane.antifafm'] = makeTile({
    tile_id: 'tile:stream:lane.antifafm',
    display_name: 'antifaFM',
    tile_kind: 'wikitube_stream',
    parent_tile_id: 'tile:stream:root',
    children_tile_ids: []
  });
  pub.tiles['tile:stream:root'].children_tile_ids.push('tile:stream:lane.foundups_main', 'tile:stream:lane.antifafm');

  const sampleCatalog = [
    {
      foundup_id: 'foundups_main',
      title: 'FoundUps',
      videos: [
        { video_id: '5Ymfv9dOjvQ', title: 'Future of Work is Autonomous', duration_seconds: 60, timestamp: '2026-03-20T10:39:07Z' },
        { video_id: 'abc12345678', title: 'FoundUps Cube Demo', duration_seconds: 125, timestamp: '2026-03-21T10:00:00Z' }
      ]
    },
    {
      foundup_id: 'antifafm',
      title: 'antifaFM',
      videos: [
        { video_id: 'mWtHin6VuyI', title: 'antifaFM 160 Songs Radio Stream', duration_seconds: 60, timestamp: '2026-03-20T12:30:46Z' }
      ]
    }
  ];

  tf.loadFractalGraph(pub, { cleanCanvas: true, videoCatalog: sampleCatalog });
  assert.ok(tf.getFractalState().hydratedVideoCount >= 3, 'hydrated catalog videos plus any graph-native videos');
  const totalVids = tf.getFractalState().hydratedVideoCount;

  // Clicking Videos dimension turns the Mall wall into real video cards
  assert.equal(tf.setFractalDimension('videos'), true);
  assert.equal(rt.doc.querySelectorAll('[data-media-video-id]').length, totalVids, 'Mall wall becomes real video cards');
  assert.equal(rt.doc.querySelector('[data-fractal-exit-dimension]').hidden, false);

  // Clicking a video card opens video player canvas with YouTube embed & Prev/Next steppers
  rt.doc.querySelector('[data-media-video-id="5Ymfv9dOjvQ"]').fire('click');
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leaf.hidden, false);
  assert.equal(tf.getFractalState().activeVideoId, '5Ymfv9dOjvQ');
  assert.match(leaf.querySelector('[data-canvas-primary-body="true"]').innerHTML, /youtube-nocookie\.com\/embed\/5Ymfv9dOjvQ/);
  const nextVidBtn = leaf.querySelector('[data-media-step-id="abc12345678"]');
  assert.ok(nextVidBtn, 'Next video stepper rendered in compact header');
  nextVidBtn.fire('click');
  assert.equal(tf.getFractalState().activeVideoId, 'abc12345678');

  // Exit Videos returns immediately to root categories
  tf.closeContentCanvas();
  assert.equal(tf.exitFractalDimension(), true);
  assert.equal(tf.getFractalState().activeDimension, 'all');
  assert.equal(rt.doc.querySelectorAll('[data-media-video-id]').length, 0, 'exited video wall back to category cubes');

  // Entering WikiTube -> FoundUps lane tile enters that lane's 2 videos directly
  tf.explodeTile('tile:stream:root');
  rt.doc.querySelector('.fractal-tile[data-tile-id="tile:stream:lane.foundups_main"]').fire('click');
  assert.equal(tf.getFractalState().mediaLaneId, 'tile:stream:lane.foundups_main');
  assert.equal(rt.doc.querySelectorAll('[data-media-video-id]').length, 2, 'entered FoundUps lane video cards');
  tf.navigateBack();
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:stream:root');
  assert.equal(tf.getFractalState().mediaLaneId, null);

  // Audio dimension filters antifaFM audio/radio stream
  assert.equal(tf.setFractalDimension('audio'), true);
  assert.equal(rt.doc.querySelectorAll('[data-media-video-id]').length, 1, 'Audio dimension filters audio/radio cards');
});

await check('29. Layer 3: FoundupCube worker simulation bridge & two-tier Enter Your Key deeper-layer gate (videos open, signed-in without key blocked)', () => {
  const fullSha = '7bc8577d24b9e6a871b242a7e5c57010f5f7a4b5';
  const rt = createRuntime({ innerWidth: 1440, innerHeight: 900 });
  const tf = rt.sandbox.mallTileField;
  const cubeCommands = [];
  rt.sandbox.FoundupCube = {
    init(id) { cubeCommands.push({ op: 'init', id }); },
    command(action, params) { cubeCommands.push({ op: action, params }); return true; }
  };

  const pub = projectPublicFixture(buildArchitectFixture());
  pub.source_revision = fullSha;
  pub.tiles['tile:mod:foundups.pfmall'] = makeTile({
    tile_id: 'tile:mod:foundups.pfmall',
    display_name: 'p.fMALL Shell & API',
    tile_kind: 'system_cube',
    parent_tile_id: 'tile:mall:root',
    children_tile_ids: []
  });
  pub.tiles['tile:mall:root'].children_tile_ids.push('tile:mod:foundups.pfmall');
  const sfIndex = {
    schema_version: 'fractal_source_file_index.v1',
    scope: 'public_mall',
    public_hpc_surface_allowed: false,
    repository_slug: 'FOUNDUPS/Foundups-Agent',
    source_revision: fullSha,
    counts: { tiles: 1, files: 1 },
    tiles: {
      'tile:mod:foundups.pfmall': {
        registry_id: 'foundups.pfmall',
        path_prefix: 'modules/foundups/pfmall/',
        files: ['shell_core.py'],
        metadata_only_files: [],
        gitlinks: []
      }
    }
  };
  const sampleCatalog = [{
    foundup_id: 'foundups_main',
    title: 'FoundUps',
    videos: [{ video_id: '5Ymfv9dOjvQ', title: 'Future of Work', duration_seconds: 60 }]
  }];

  // 1. Hosted gated state: signed-in account WITHOUT processed key can browse Videos, hits Enter Your Key on deeper code cubes
  tf.loadFractalGraph(pub, {
    cleanCanvas: true,
    sourceFileIndex: sfIndex,
    videoCatalog: sampleCatalog,
    enforceDeepKeyGate: true,
    accountSignedIn: true,
    keyProcessed: false
  });

  // Videos dimension stays open before key processing
  assert.equal(tf.setFractalDimension('videos'), true);
  assert.ok(rt.doc.querySelectorAll('[data-media-video-id]').length >= 1, 'Videos stay explorable before key processing');
  tf.exitFractalDimension();

  // Deeper code cube hits Enter Your Key gate
  const gatedRes = tf.explodeTile('tile:mod:foundups.pfmall');
  assert.equal(gatedRes.ok, false);
  assert.equal(gatedRes.gated, true);
  assert.equal(gatedRes.reason, 'enter_key_required');
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(leaf.hidden, false);
  assert.ok(leaf.querySelector('[data-key-gate-panel="true"]'), 'Enter Your Key panel rendered');
  assert.match(leaf.innerHTML, /Enter Your Key/);
  assert.match(leaf.innerHTML, /Signed In/);
  assert.match(leaf.innerHTML, /Required/);

  // 2. Processed key (or local unlocked mode) unlocks deeper cube + worker simulation bridge!
  tf.setDeepAccessGateState({ keyProcessed: true });
  const simRes = tf.openWorkerSimSurface('tile:mod:foundups.pfmall');
  assert.equal(simRes.ok, true);
  assert.equal(simRes.liveCubeEngine, true);
  assert.equal(simRes.hasCodeBlocks, true);
  const spawnBtn = rt.doc.getElementById('fractalLeafSurface').querySelector('[data-sim-cmd="spawnBuilder"]');
  assert.ok(spawnBtn, 'Worker simulation Spawn Builder control rendered');
  spawnBtn.fire('click');
  assert.ok(cubeCommands.some(c => c.op === 'spawnAgent'), 'FoundupCube.command(spawnAgent) wired');

  // Explode directly from Worker Sim into module code blocks!
  const explodeCodeBtn = rt.doc.getElementById('fractalLeafSurface').querySelector('[data-sim-explode-code="tile:mod:foundups.pfmall"]');
  assert.ok(explodeCodeBtn, 'Explode Code Blocks bridge rendered inside Worker Sim');
  explodeCodeBtn.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:mod:foundups.pfmall');
  assert.equal(tf.getFractalState().codeBlockPath, '');
});

await check('30. Stages 2 & 3: Single H1F bottom pill, sticky HPC v26 top header, 4-state unified stage across all 4 surfaces & HPC fractal drill-down', () => {
  const fullSha = '7bc8577d24b9e6a871b242a7e5c57010f5f7a4b5';
  const paperPath = 'WSP_knowledge/docs/Papers/rESP_Quantum_Self_Reference.md';
  const codePath = 'modules/foundups/pfmall/shell_core.py';
  let mediaMatcher = q => q === '(any-pointer: fine)' || q === '(any-hover: hover)';
  const rt = createRuntime({
    innerWidth: 1440,
    innerHeight: 900,
    matchMedia: q => ({ matches: mediaMatcher(q) })
  });
  const tf = rt.sandbox.mallTileField;
  rt.sandbox.FoundupCube = {
    init() {},
    command() { return true; }
  };
  rt.sandbox.__PFMALL_EMBEDDED_CONTENT__ = {
    [paperPath]: '# rESP Paper\n## 1. Bell State\nUnified stage paper prose.',
    [codePath]: 'class PfmallShell:\n    def boot(self):\n        return True\n'
  };

  // Verify HPC 900px PC threshold contract
  rt.sandbox.innerWidth = 899;
  assert.equal(tf.getCanvasDeviceProfile(), 'phone', '899px resolves phone profile under HPC 900px threshold');
  rt.sandbox.innerWidth = 900;
  assert.equal(tf.getCanvasDeviceProfile(), 'desktop', '900px fine-pointer resolves desktop profile');
  rt.sandbox.innerWidth = 1440;

  const pub = projectPublicFixture(buildArchitectFixture());
  pub.source_revision = fullSha;
  pub.tiles['tile:mod:foundups.pfmall'] = makeTile({
    tile_id: 'tile:mod:foundups.pfmall',
    display_name: 'p.fMALL Shell & API',
    tile_kind: 'system_cube',
    parent_tile_id: 'tile:mall:root',
    children_tile_ids: []
  });
  pub.tiles['tile:mall:root'].children_tile_ids.push('tile:mod:foundups.pfmall');
  pub.tiles['tile:opus:papers.resp_quantum_self_reference.md'].action_target.repo_path = paperPath;

  const sfIndex = {
    schema_version: 'fractal_source_file_index.v1',
    scope: 'public_mall',
    public_hpc_surface_allowed: false,
    repository_slug: 'FOUNDUPS/Foundups-Agent',
    source_revision: fullSha,
    counts: { tiles: 1, files: 1 },
    tiles: {
      'tile:mod:foundups.pfmall': {
        registry_id: 'foundups.pfmall',
        path_prefix: 'modules/foundups/pfmall/',
        files: ['shell_core.py'],
        metadata_only_files: [],
        gitlinks: []
      }
    }
  };
  const sampleCatalog = [{
    foundup_id: 'foundups_main',
    title: 'FoundUps',
    videos: [{ video_id: '5Ymfv9dOjvQ', title: 'Future of Work', duration_seconds: 60 }]
  }];

  tf.loadFractalGraph(pub, { cleanCanvas: true, sourceFileIndex: sfIndex, videoCatalog: sampleCatalog });

  // 1. Single-pill H1F bottom dock: #fractalControls does NOT contain [data-fractal-context-strip]
  const controls = rt.doc.getElementById('fractalControls');
  const v26Header = rt.doc.querySelector('[data-fractal-v26-header]');
  assert.ok(v26Header, 'compact HPC v26 top header mounted in #mallTileField');
  assert.equal(rt.fieldEl.contains(v26Header), true, 'v26 header lives inside #mallTileField');
  assert.equal(controls.contains(v26Header), false, '#fractalControls must NOT contain stacked context strip');
  assert.equal(controls.querySelector('[data-fractal-context-strip]'), null, 'zero stacked bar inside #fractalControls');
  assert.equal(v26Header.hasAttribute('data-fractal-context-strip'), true, 'v26 header preserves data-fractal-context-strip');
  assert.equal(v26Header.hidden, false, 'v26 header visible in cleanCanvas');
  assert.ok(v26Header.querySelector('[data-fractal-live-breadcrumbs]'), 'live breadcrumbs mounted inside v26 header');
  assert.ok(v26Header.querySelector('[data-fractal-dimension-bar]'), 'v26 Tile Selection Elements mounted inside v26 header');
  assert.ok(v26Header.querySelector('[data-fractal-exit-dimension]'), 'Exit View button mounted inside v26 header');
  assert.equal(
    v26Header.querySelectorAll('[data-fractal-dimension]').map(el => el.dataset.fractalDimension).join(','),
    'all,videos,audio,images,cards,code,sim',
    'all 7 v26 Tile Selection Element chips rendered'
  );
  assert.ok(controls.querySelector('[data-fractal-dictate]'), 'Mic/Dictate button present in H1F bottom pill');

  const leaf = rt.doc.getElementById('fractalLeafSurface');
  const tuckHandle = rt.doc.getElementById('fractalTuckHandle');
  assert.ok(tuckHandle && tuckHandle.hasAttribute('data-fractal-tuck-handle'), 'right-edge tuck handle mounted');
  assert.equal(tuckHandle.hidden, true, 'tuck handle starts hidden');

  // Helper to verify full 4-state unified stage transitions (floating -> tucked -> untuck -> docked -> fullscreen -> restore)
  function verifyFourStateStage(label, expectedTitleSnippet, stateVerifier) {
    assert.equal(leaf.hidden, false, `${label}: stage visible`);
    assert.ok(leaf.querySelector('[data-canvas-drag-handle]'), `${label}: drag handle present`);
    assert.ok(leaf.querySelector('[data-leaf-tuck]'), `${label}: Tuck control present`);
    assert.ok(leaf.querySelector('[data-leaf-canvas-toggle]'), `${label}: Dock/Float control present`);
    assert.ok(leaf.querySelector('[data-leaf-fullscreen]'), `${label}: Full/Restore control present`);
    assert.ok(leaf.querySelector('[data-leaf-close]'), `${label}: Close control present`);

    // Start in floating -> Tuck via button
    tf.setCanvasMode('floating', { persist: true });
    assert.equal(tf.getCanvasMode(), 'floating');
    leaf.querySelector('[data-leaf-tuck]').fire('click');
    assert.equal(tf.getCanvasMode(), 'tucked', `${label}: enters tucked mode`);
    assert.equal(tf.getFractalState().tucked, true);
    assert.equal(leaf.getAttribute('data-canvas-mode'), 'tucked');
    assert.equal(tuckHandle.hidden, false, `${label}: right-edge tuck handle visible`);
    assert.ok(tuckHandle.querySelector('.fractal-tuck-pulse'), `${label}: pulse dot rendered on tuck handle`);
    assert.ok(
      tuckHandle.querySelector('[data-fractal-tuck-title]').textContent.includes(expectedTitleSnippet),
      `${label}: tuck handle shows active title snippet`
    );
    assert.equal(rt.sandbox.localStorage.getItem('pfmall.canvas_mode.desktop'), 'floating', `${label}: tucked state never persisted to localStorage`);
    stateVerifier();

    // Tap tuck handle to restore immediately to floating
    tuckHandle.fire('click');
    assert.equal(tf.getCanvasMode(), 'floating', `${label}: tuck handle restores floating mode`);
    assert.equal(tuckHandle.hidden, true, `${label}: tuck handle hides on restore`);
    stateVerifier();

    // Switch to docked -> fullscreen -> restore back to docked (never persisting fullscreen)
    leaf.querySelector('[data-leaf-canvas-toggle]').fire('click');
    assert.equal(tf.getCanvasMode(), 'docked', `${label}: switches to docked mode`);
    assert.equal(rt.sandbox.localStorage.getItem('pfmall.canvas_mode.desktop'), 'docked');
    leaf.querySelector('[data-leaf-fullscreen]').fire('click');
    assert.equal(tf.getCanvasMode(), 'fullscreen', `${label}: enters fullscreen mode`);
    assert.equal(leaf.getAttribute('data-canvas-mode'), 'fullscreen');
    assert.equal(leaf.querySelector('[data-leaf-fullscreen]').textContent, 'Restore');
    assert.equal(rt.sandbox.localStorage.getItem('pfmall.canvas_mode.desktop'), 'docked', `${label}: fullscreen never persisted to localStorage`);
    leaf.querySelector('[data-leaf-fullscreen]').fire('click');
    assert.equal(tf.getCanvasMode(), 'docked', `${label}: Restore returns to prior docked mode`);
    stateVerifier();
  }

  // 2a. Paper / Card Text surface
  tf.explodeTile('tile:opus:papers');
  tf.openLeafSurface('tile:opus:papers.resp_quantum_self_reference.md');
  verifyFourStateStage('Paper text', 'Bell State', () => {
    assert.equal(tf.getFractalState().activeLeafTileId, 'tile:opus:papers.resp_quantum_self_reference.md');
  });
  tf.closeContentCanvas();

  // 2b. Video Card surface
  tf.openVideoCardSurface('5Ymfv9dOjvQ');
  verifyFourStateStage('Video card', 'Future of Work', () => {
    assert.equal(tf.getFractalState().activeVideoId, '5Ymfv9dOjvQ');
  });
  tf.closeContentCanvas();

  // 2c. Code File surface
  tf.openCodeFileSurface('tile:mod:foundups.pfmall', codePath);
  verifyFourStateStage('Code file', 'shell_core.py', () => {
    assert.equal(tf.getFractalState().selectedSourceFilePath, codePath);
  });
  tf.closeContentCanvas();

  // 2d. FoundupCube Worker Sim surface
  tf.openWorkerSimSurface('tile:mod:foundups.pfmall');
  verifyFourStateStage('Worker Sim', 'Worker Sim', () => {
    assert.equal(tf.getFractalState().workerSimActiveTileId, 'tile:mod:foundups.pfmall');
  });
  tf.closeContentCanvas();

  // 3. HPC fractal drill-down: tile:space:hpc -> tile:space:hpc.schumerout -> video tile opens unified stage
  tf.navigateHome();
  const hpcCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:space:hpc"]');
  assert.ok(hpcCard, 'tile:space:hpc rendered at root');
  hpcCard.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc');
  assert.match(v26Header.querySelector('[data-fractal-live-breadcrumbs]').textContent, /Hasan Piker Coalition/);

  const schumerCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:space:hpc.schumerout"]');
  assert.ok(schumerCard, 'tile:space:hpc.schumerout rendered inside HPC fractal');
  schumerCard.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc.schumerout');

  const clipCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:space:hpc.schumerout.clip1"]');
  assert.ok(clipCard, 'SchumerOUT Clip 1 video tile rendered inside SchumerOUT');
  clipCard.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc.schumerout', 'sibling video clip keeps SchumerOUT grid');
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:space:hpc.schumerout.clip1');
  assert.equal(tf.getFractalState().activeVideoId, 'iJuguXpbRR4');
  assert.match(leaf.querySelector('[data-canvas-primary-body="true"]').innerHTML, /youtube-nocookie\.com\/embed\/iJuguXpbRR4/);

  // Tuck & untuck the HPC SchumerOUT video stage via exported APIs
  const tuckRes = tf.tuckContentCanvas();
  assert.equal(tuckRes.ok, true);
  assert.equal(tuckRes.canvasMode, 'tucked');
  assert.equal(tuckRes.activeVideoId, 'iJuguXpbRR4');
  assert.equal(tuckHandle.hidden, false);
  assert.match(tuckHandle.querySelector('[data-fractal-tuck-title]').textContent, /SchumerOUT Clip 1/);
  const untuckRes = tf.untuckContentCanvas();
  assert.equal(untuckRes.ok, true);
  assert.equal(untuckRes.activeVideoId, 'iJuguXpbRR4');
  assert.equal(tuckHandle.hidden, true);

  // Back closes video stage -> stays on SchumerOUT -> Back returns to HPC
  tf.navigateBack();
  assert.equal(tf.getFractalState().activeLeafTileId, null);
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc.schumerout');
  tf.navigateBack();
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:space:hpc');

  // CSS contract checks for single H1F pill, sticky v26 header, 4-state stage & HPC tile geometry
  const fieldCss = readFileSync(join(memberRoot, 'css', 'mall-tile-field.css'), 'utf8');
  assert.match(fieldCss, /\.fractal-clean-canvas #fractalControls\s*\{[^}]*36\.5rem[^}]*584px/s, 'H1F bottom pill uses 36.5rem / 584px max width');
  assert.match(fieldCss, /\.fractal-clean-canvas #fractalLeafSurface\[data-canvas-mode="tucked"\]/s, 'tucked stage CSS present');
  assert.match(fieldCss, /\.fractal-clean-canvas #fractalLeafSurface\[data-canvas-mode="fullscreen"\]/s, 'fullscreen stage CSS present');
  assert.match(fieldCss, /\.fractal-tuck-handle\s*\{[^}]*right:\s*0;/s, 'right-edge tuck handle CSS present');
  assert.match(fieldCss, /\.fractal-v26-header[\s\S]*position:\s*sticky;/s, 'sticky HPC v26 top header CSS present');
  assert.doesNotMatch(fieldCss, /\.fractal-clean-canvas \.mall-tile\.fractal-tile\s*\{[^}]*aspect-ratio:\s*auto;/s);
});

// ClassAction edition/dossier acceptance from #2510 remains held there. These invented
// fixtures exercise the imported shared behaviors without importing or approving its data.
function loadSyntheticClassActionGraph() {
  const raw = JSON.parse(readFileSync(join(__dirname, 'fixtures', 'classaction.synthetic-graph.json'), 'utf8'));
  assert.equal(raw.fixture_kind, 'SYNTHETIC_TEST_ONLY');
  assert.ok(!/https?:\/\//i.test(JSON.stringify(raw)), 'synthetic graph contains no source/attachment URLs');
  const tiles = {};
  for (const [tileId, overrides] of Object.entries(raw.tiles)) {
    tiles[tileId] = makeTile({ ...overrides, tile_id: tileId,
      metadata: { ...overrides.metadata, fixture_kind: 'SYNTHETIC_TEST_ONLY' } });
  }
  return { ...raw, tiles };
}

await check('31. SYNTHETIC ClassAction fractal Video-View (no fractalAllVideos fallback), React handoff, Read source supersession, Back & unfamiliar fixture tile', async () => {
  const synthetic = loadSyntheticClassActionGraph();
  const pub = projectPublicFixture(buildArchitectFixture());
  Object.assign(pub.tiles, synthetic.tiles);
  pub.tiles[pub.root_tile_id].children_tile_ids.push(synthetic.root_tile_id);
  const z99Id = 'tile:foundup:fixture_foundup_z99';
  pub.tiles[z99Id] = {
    tile_id: z99Id,
    display_name: 'Fixture FoundUp Z99',
    tile_kind: 'foundup_venture',
    visibility_scope: 'public',
    owner_namespace: 'fixture_z99',
    parent_tile_id: pub.root_tile_id,
    children_tile_ids: [],
    dag_edges: { cross_links: [], imports_tiles: [], used_by_foundups: [], reusable_candidates: [], oss_candidates: [], collection_refs: [], calls: [], reads_from: [], evaluates: [], runs_through: [], produces_receipt: [], verified_by: [] },
    lifecycle: { state: 'GREEN', state_label: 'Live' },
    wsp15_canonical: { priority_score: 10 },
    action_target: {},
    search_keywords: ['fixture_foundup_z99', 'Z99'],
    metadata: { foundup_id: 'fixture_foundup_z99', foundup_kind: 'application' }
  };
  pub.tiles[pub.root_tile_id].children_tile_ids.push(z99Id);

  const rt = createRuntime();
  pub.public_graph_etag = rt.sandbox.window.mallTileGraphClient.getPublicGraphEtag(pub);
  const tf = rt.sandbox.window.mallTileField;
  tf.initialize([
    { foundup_id: 'hpc', videos: [{ video_id: 'unrelatedGlobal01', title: 'Unrelated Global Short', duration_seconds: 12 }] }
  ]);
  tf.loadFractalGraph(pub, { cleanCanvas: true });

  // Unfamiliar fixture FoundUp renders & navigates without hardcoded switch branches
  const zCard = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:foundup:fixture_foundup_z99"]');
  assert.ok(zCard, 'unfamiliar fixture_foundup_z99 tile renders generically at root');
  zCard.fire('click');
  assert.equal(tf.getFractalState().activeLeafTileId, z99Id);
  tf.navigateBack();

  // Enter ClassAction FoundUp -> open TILE-DOC-91 (CUBE-CA-901 only)
  const caTile = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:foundup:classaction"]');
  assert.ok(caTile, 'tile:foundup:classaction present in public graph');
  caTile.fire('click');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:foundup:classaction');

  const originScrollOwner = rt.wrapper;
  originScrollOwner.scrollTop = 73;
  tf.explodeTile('tile:classaction:CUBE-CA-901');
  originScrollOwner.scrollTop = 123;
  const doc1Tile = rt.doc.querySelector('.fractal-tile[data-tile-id="tile:classaction:TILE-DOC-91"]');
  assert.ok(doc1Tile, 'TILE-DOC-91 open public tile present');
  doc1Tile.fire('click');
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:classaction:TILE-DOC-91');
  assert.ok(leaf.querySelector('[data-ca-edition-rev]'), 'edition revision badge shown');
  assert.ok(leaf.querySelector('[data-ca-section-anchor="synthetic-section-one"]'), 'section anchor selector shown');

  // Switch to Videos while global fractalAllVideos is populated -> MUST NOT fall back to unrelatedGlobal01
  const vidRes = tf.enterVideoLaneView('tile:classaction:TILE-DOC-91');
  assert.equal(vidRes.ok, true);
  assert.equal(vidRes.videoCount, 0);
  const grid = rt.doc.getElementById('fractalTileGrid');
  assert.ok(grid.querySelector('[data-ca-video-empty="true"]'), 'authoritative empty state shown for ClassAction Videos');
  assert.ok(!grid.innerHTML.includes('unrelatedGlobal01'), 'NEVER falls back to fractalAllVideos');

  // The tile supplies reader position. The admitted Mall creates the capture session.
  const handoff = tf.buildClassActionReactHandoff({
    tileId: 'tile:classaction:TILE-DOC-91',
    caseId: 'CUBE-CA-901',
    docId: 'TILE-DOC-91',
    sectionAnchor: 'synthetic-section-two',
    scrollOffset: 120
  });
  assert.equal(handoff.url, undefined);
  const retUrl = new URL(handoff.returnTo);
  assert.equal(retUrl.searchParams.get('ca_case'), 'CUBE-CA-901');
  assert.equal(retUrl.searchParams.get('ca_doc'), 'TILE-DOC-91');
  assert.equal(retUrl.searchParams.get('ca_sec'), 'synthetic-section-two');
  assert.match(handoff.reshareNotice, /unlisted YouTube link can reshare/i);

  // Scoped approved unlisted reaction requires guest consent, filters out wrong doc/unapproved
  const currentRev = pub.tiles['tile:classaction:TILE-DOC-91'].metadata.edition_revision;
  const observations = [
    { reaction_id: 'r1', case_id: 'CUBE-CA-901', doc_id: 'TILE-DOC-91', edition_revision: currentRev, section_anchor: 'synthetic-section-two', video_id: 'caReact001', title: 'SYNTHETIC reaction one', duration_ms: 45000, privacy_status: 'unlisted', status: 'approved', audience: 'PUBLIC_APPROVED' },
    { reaction_id: 'r4', case_id: 'CUBE-CA-901', doc_id: 'TILE-DOC-91', edition_revision: 'sha256:oldrev000', video_id: 'caEarlier01', title: 'Earlier edition', duration_ms: 45000, privacy_status: 'unlisted', status: 'approved', audience: 'PUBLIC_APPROVED' },
    { reaction_id: 'r2', case_id: 'CUBE-CA-902', doc_id: 'TILE-DOC-92', edition_revision: 'sha256:other', video_id: 'caReact002', title: 'Wrong Doc Reaction', duration_ms: 30000, privacy_status: 'unlisted', status: 'approved', audience: 'PUBLIC_APPROVED' },
    { reaction_id: 'r3', case_id: 'CUBE-CA-901', doc_id: 'TILE-DOC-91', edition_revision: currentRev, video_id: 'caPending03', title: 'Unapproved Reaction', duration_ms: 30000, privacy_status: 'unlisted', status: 'pending', audience: 'PUBLIC_APPROVED' }
  ];
  tf.setClassActionReactions(observations.map(row => ({ ...row, embeddable: true, public_playlist: false,
    link_reshare_consent: true, guest_viewing_consent: true })));
  assert.equal(tf.getClassActionVideosForTile('tile:classaction:TILE-DOC-91').length, 0, 'blocked before guest consent');
  tf.setClassActionGuestConsent(true);
  const visibleCa = tf.getClassActionVideosForTile('tile:classaction:TILE-DOC-91');
  assert.equal(visibleCa.length, 1);
  assert.equal(visibleCa[0].video_id, 'caReact001');

  // Open reaction card -> click Read source -> opens superseded warning on old revision -> Back returns safely
  const openedCard = tf.openVideoCardSurface('caReact001');
  assert.equal(openedCard.ok, true);
  assert.ok(leaf.querySelector('[data-ca-read-source="true"]'), 'Read source button rendered on ClassAction reaction stage');
  const readRes = tf.openClassActionSourceFromReaction({
    caseId: 'CUBE-CA-901',
    docId: 'TILE-DOC-91',
    editionRevision: 'sha256:oldrev000',
    sectionAnchor: 'synthetic-section-two',
    scrollOffset: 42
  });
  assert.equal(readRes.ok, true);
  assert.equal(readRes.readingAnchor.docId, 'TILE-DOC-91');
  assert.equal(readRes.readingAnchor.sectionAnchor, 'synthetic-section-two');
  assert.ok(leaf.querySelector('[data-ca-superseded-warning="true"]'), 'superseded edition warning shown for older revision');

  // Native Back closes the source drawer, restores its original reader frame,
  // then closes that reader before returning to its containing synthetic case list.
  assert.equal(tf.navigateBack().closedDrawer, true);
  assert.equal(tf.getFractalState().mediaLaneId, 'tile:classaction:TILE-DOC-91');
  tf.navigateBack();
  assert.equal(tf.getFractalState().activeLeafTileId, 'tile:classaction:TILE-DOC-91');
  assert.equal(tf.getFractalState().mediaLaneId, null);
  assert.equal(tf.getFractalState().selectedTileId, 'tile:classaction:TILE-DOC-91');
  assert.equal(originScrollOwner.scrollTop, 123, 'original document-list scroll restored');
  assert.equal(tf.navigateBack().closedDrawer, true);
  tf.navigateBack();
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:foundup:classaction');
  assert.equal(tf.getFractalState().selectedTileId, 'tile:classaction:CUBE-CA-901');
  assert.equal(originScrollOwner.scrollTop, 73, 'containing scope scroll restored');
});

await check('32. Approved public FoundUp directory (hidden/unregistered excluded, discoverable non-portfolio included), SYNTHETIC ClassAction tiles, UI Propose gate & mocked AutoPost handoff', async () => {
  // Source public identity set is real; only the legacy graph-shaped transport and child data are test fixtures.
  const catalog = JSON.parse(readFileSync(join(memberRoot, 'mall-video-catalog.json'), 'utf8'));
  const publicRows = catalog.filter(row => typeof row.canonical_foundup_id === 'string');
  const ids = publicRows.map(row => 'tile:foundup:' + row.canonical_foundup_id);
  assert.equal(new Set(ids).size, ids.length, 'actual public catalog has no duplicate canonical scopes');
  const guestDir = { schema_version: 'mall.guest_directory.v1', scope: 'public_mall', root_tile_id: 'tile:mall:root', tiles: {
    'tile:mall:root': makeTile({ tile_id: 'tile:mall:root', parent_tile_id: null, children_tile_ids: ids })
  }};
  for (const row of publicRows) {
    const id = 'tile:foundup:' + row.canonical_foundup_id;
    guestDir.tiles[id] = makeTile({ tile_id: id, display_name: row.name || row.title || row.foundup_id,
      search_keywords: [row.canonical_foundup_id], metadata: { foundup_id: row.canonical_foundup_id } });
  }
  const openResearch = loadSyntheticClassActionGraph();
  const fetchedPaths = [];
  const rt = createRuntime();
  rt.sandbox.window.mallVideoProjection = {
    resolve(loc) {
      const url = new URL(String(loc.href || 'https://play.foundups.com/member/'));
      return url.searchParams.get('foundup') === 'classaction' ? 'classaction' : 'mall';
    }
  };
  rt.sandbox.fetch = async (url) => {
    const s = String(url);
    fetchedPaths.push(s);
    if (s === '/member/foundup-directory.json') return { ok: true, async json() { return structuredClone(guestDir); } };
    if (s === '/classaction/open-research.json') return { ok: true, async json() { return structuredClone(openResearch); } };
    if (s === '/member/mall-video-catalog.json') return { ok: true, async json() { return []; } };
    throw new Error('Unexpected network effect in synthetic graph test: ' + s);
  };
  const tf = rt.sandbox.window.mallTileField;
  await tf.mountGuestDirectory('mall');

  const gridEl = rt.doc.getElementById('fractalTileGrid');
  const mallCards = Array.from(gridEl.querySelectorAll('.fractal-tile'));
  assert.equal(mallCards.length, 15, 'Expected exactly the 15 registry-approved public FoundUps, got ' + mallCards.length);
  const renderedIds = mallCards.map(el => el.getAttribute('data-tile-id'));
  // Approved public positives: promoted, listed, discoverable portfolio, and discoverable non-portfolio
  for (const requiredId of [
    'tile:foundup:move2japan', 'tile:foundup:antifafm_001', 'tile:foundup:esingularity_001',
    'tile:foundup:science_swarm_hub', 'tile:foundup:classaction', 'tile:foundup:hpc',
    'tile:foundup:voteballots', 'tile:foundup:eduit', 'tile:foundup:trade',
    'tile:foundup:gotjunk_001', 'tile:foundup:magadoom_001', 'tile:foundup:kids_episodes',
    'tile:foundup:autopost', 'tile:foundup:kosei', 'tile:foundup:holoindex_prod_01'
  ]) {
    assert.ok(renderedIds.includes(requiredId), 'Missing expected approved public FoundUp tile: ' + requiredId);
  }
  // Hidden & missing-row negatives must never appear in emitted public directory
  for (const forbiddenId of [
    'tile:foundup:detect_ai', 'tile:foundup:getk', 'tile:foundup:shield',
    'tile:foundup:layer_command', 'tile:foundup:memory_horizon', 'tile:foundup:agent_market',
    'tile:foundup:labs', 'tile:foundup:pfmall', 'tile:foundup:pqn_portal',
    'tile:foundup:simulator', 'tile:foundup:social_twin', 'tile:foundup:the_affair',
    'tile:foundup:shop', 'tile:foundup:voice', 'tile:foundup:polyvoice',
    'tile:foundup:hornet_hunter', 'tile:foundup:identity_shield'
  ]) {
    assert.equal(renderedIds.includes(forbiddenId), false, 'Hidden or unapproved tile leaked into public directory: ' + forbiddenId);
  }

  // Search and sort the actual approved public identity set in the existing field
  tf.searchCatalog('ClassAction');
  const filteredCards = Array.from(gridEl.querySelectorAll('.fractal-tile'));
  assert.ok(filteredCards.some(el => el.getAttribute('data-tile-id') === 'tile:foundup:classaction'));
  tf.searchCatalog('');
  tf.setProjection('category_asc');
  assert.equal(tf.getFractalState().currentFocusTileId, 'tile:mall:root');

  // Tap ClassAction directly from PLAY FOUNDUPS directory (no throw on /member/ -> ClassAction transition)
  await tf.explodeTile('tile:foundup:classaction');

  const liveGrid = rt.doc.getElementById('fractalTileGrid');
  const l1Cards = Array.from(liveGrid.querySelectorAll('.fractal-tile')).map(el => el.getAttribute('data-tile-id'));
  for (const l1Id of [
    'tile:classaction:CUBE-CA-901', 'tile:classaction:CUBE-CA-903',
    'tile:classaction:CUBE-CA-904', 'tile:classaction:CUBE-CA-902',
    'tile:classaction:TILE-PLUS-PROPOSE', 'tile:classaction:TILE-DOC-90',
    'tile:classaction:action.attorney_portal', 'tile:classaction:action.skills_feedback'
  ]) {
    assert.ok(l1Cards.includes(l1Id), 'Missing ClassAction L1 tile: ' + l1Id);
  }
  assert.ok(rt.doc.querySelector('[data-ca-traction="true"]'), 'Case tiles render traction metadata strip');
  assert.ok(rt.doc.querySelector('[data-ca-plus-launch="true"]'), '+ Propose / Launch tile rendered');

  // Signed-out + Propose / Launch -> membership gate ("Become a Member to Launch")
  tf.explodeTile('tile:classaction:TILE-PLUS-PROPOSE');
  const leaf = rt.doc.getElementById('fractalLeafSurface');
  assert.ok(leaf.querySelector('[data-ca-membership-gate="true"]'), '+ Propose / Launch shows membership gate when signed out');

  // Local member UI stub reveals the form; it grants no server authority and never submits.
  // Real edition approvals, server authorization and live capture remain with the held ClassAction owner.
  const startedCaptures = [];
  rt.sandbox.window.classActionResearch = {
    isMember: () => true,
    startCapture: (scope, handoff) => { startedCaptures.push({ scope, handoff }); },
    signInFromReader: () => {},
    reactions: async () => ({ items: [], total_eligible: 0 })
  };
  tf.navigateBack();
  tf.explodeTile('tile:classaction:TILE-PLUS-PROPOSE');
  assert.ok(leaf.querySelector('[data-ca-launch-form="true"]'), '+ Propose / Launch shows Red Dog Quarantine CA-v1 form for members');
  tf.navigateBack();

  // Case CUBE-CA-901 -> Level 2 shows action tiles + docs
  tf.explodeTile('tile:classaction:CUBE-CA-901');
  const l2Cards = Array.from(liveGrid.querySelectorAll('.fractal-tile')).map(el => el.getAttribute('data-tile-id'));
  for (const actId of [
    'tile:classaction:action.harmed', 'tile:classaction:action.attorney_portal',
    'tile:classaction:action.add_documentation', 'tile:classaction:action.assign_compute',
    'tile:classaction:action.reaction_video', 'tile:classaction:TILE-DOC-91'
  ]) {
    assert.ok(l2Cards.includes(actId), 'Missing CUBE-CA-901 L2 tile: ' + actId);
  }

  // Open TILE-DOC-91 -> toggle Split/Full-Screen -> click Record Video (60s AutoPost)
  tf.explodeTile('tile:classaction:TILE-DOC-91');
  const toggleBtn = leaf.querySelector('[data-ca-canvas-toggle="true"]');
  assert.ok(toggleBtn, 'Doc reader includes Full Screen / Split View canvas toggle');
  toggleBtn.fire('click');
  assert.equal(tf.getCanvasMode(), 'fullscreen');
  const reactBtn = leaf.querySelector('[data-ca-react-link="true"]');
  assert.ok(reactBtn, 'Doc reader includes Record Video (60s AutoPost) action');
  reactBtn.fire('click');
  assert.equal(startedCaptures.length, 1);
  assert.equal(startedCaptures[0].scope.docId, 'TILE-DOC-91');
  assert.ok(startedCaptures[0].handoff.returnTo.includes('ca_doc=TILE-DOC-91'));
  assert.equal(startedCaptures[0].handoff.url, undefined, 'mock records intent only, never an upload or publication URL');
  assert.deepEqual(fetchedPaths, ['/member/foundup-directory.json', '/member/mall-video-catalog.json', '/classaction/open-research.json']);
});

console.log(`mall_fractal_tile_graph_vm.mjs: ${checks} passed.`);
