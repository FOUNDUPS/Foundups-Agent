import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const REPO_ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, '$1')), '../../..');
const INDEX_HTML = fs.readFileSync(path.join(REPO_ROOT, 'public/index.html'), 'utf8');
const ADAPTER_JS = fs.readFileSync(path.join(REPO_ROOT, 'public/js/apex-discovery-wikiplayer.js'), 'utf8');
const CATALOG = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'public/js/apex-discovery-catalog.json'), 'utf8'));
const MALL_DOCS = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'public/member/discovery/docs/mall.public.json'), 'utf8'));
const PUBLIC_CATALOG = JSON.parse(fs.readFileSync(path.join(REPO_ROOT, 'public/f/public_catalog.json'), 'utf8'));
const FOOTER_JS = fs.readFileSync(path.join(REPO_ROOT, 'public/member/js/mall-approved-footer.js'), 'utf8');

let checks = 0;
function check(name, fn) {
  fn();
  checks++;
  console.log('PASS', name);
}

async function checkAsync(name, fn) {
  await fn();
  checks++;
  console.log('PASS', name);
}

function makeFakeElement(tag) {
  const el = {
    tagName: String(tag || 'DIV').toUpperCase(),
    id: '',
    className: '',
    hidden: false,
    disabled: false,
    textContent: '',
    href: '',
    src: '',
    alt: '',
    max: 1,
    value: 1,
    style: {},
    dataset: {},
    attributes: {},
    children: [],
    listeners: {},
    classList: {
      set: new Set(),
      add(...cls) { cls.forEach(c => this.set.add(c)); },
      remove(...cls) { cls.forEach(c => this.set.delete(c)); },
      toggle(c, force) {
        const next = force === undefined ? !this.set.has(c) : Boolean(force);
        if (next) this.set.add(c); else this.set.delete(c);
        return next;
      },
      contains(c) { return this.set.has(c); }
    },
    setAttribute(k, v) { this.attributes[k] = String(v); },
    getAttribute(k) { return this.attributes[k] ?? null; },
    appendChild(child) {
      if (child) {
        child.parentNode = this;
        this.children.push(child);
      }
      return child;
    },
    replaceChildren(...nodes) {
      this.children = [];
      for (const n of nodes) this.appendChild(n);
    },
    addEventListener(type, fn) {
      this.listeners[type] = this.listeners[type] || [];
      this.listeners[type].push(fn);
    },
    click() {
      if (this.disabled) return;
      for (const fn of this.listeners.click || []) fn({ preventDefault() {}, stopPropagation() {}, target: this });
    },
    querySelectorAll(sel) {
      const out = [];
      const visit = node => {
        if (!node || typeof node !== 'object') return;
        if (sel.startsWith('#') && node.id === sel.slice(1)) out.push(node);
        else if (sel.startsWith('[') && sel.endsWith(']')) {
          const k = sel.slice(1, -1);
          if (k.startsWith('data-')) {
            const camel = k.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
            if (node.dataset && camel in node.dataset) out.push(node);
          }
        }
        for (const c of node.children || []) visit(c);
      };
      visit(this);
      return out;
    },
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  };
  return el;
}

function buildAdapterHarness({ isSignedIn = false, fetchDocs = null, audioPlayReject = false } = {}) {
  const elements = {};
  const ids = [
    'discovery', 'apexCatalogSummary', 'apexDiscoveryFilters', 'apexDiscoveryStage',
    'apexStageTitle', 'apexStageVoice', 'apexRoutingBadge', 'apexSlideStage',
    'apexSlideEyebrow', 'apexSlideHeading', 'apexSlideWords', 'apexSlideArt',
    'apexSlideProgress', 'apexPlaybackStatus', 'apexSlideBackBtn', 'apexSlideCount',
    'apexSlideNextBtn', 'apexPlayBtn', 'apexVoiceBtn', 'apexWordsBtn',
    'apexEnterFoundupBtn', 'apexOpenWikiTubeBtn', 'apexRoutingNote', 'apexGateStatus',
    'apexPublicDocsPanel', 'apexNarratorAudio', 'apexDiscoveryTiles', 'disclaimerModal'
  ];
  for (const id of ids) {
    const el = makeFakeElement(id === 'apexNarratorAudio' ? 'audio' : 'div');
    el.id = id;
    elements[id] = el;
  }
  const filterAll = makeFakeElement('button');
  filterAll.dataset.discoveryFilter = 'all';
  const filterCore = makeFakeElement('button');
  filterCore.dataset.discoveryFilter = 'core';
  elements.apexDiscoveryFilters.appendChild(filterAll);
  elements.apexDiscoveryFilters.appendChild(filterCore);

  let audioPaused = 0;
  let audioPlayed = 0;
  elements.apexNarratorAudio.pause = () => { audioPaused++; };
  elements.apexNarratorAudio.play = () => {
    audioPlayed++;
    if (audioPlayReject) return Promise.reject(Object.assign(new Error('NotAllowed'), { name: 'NotAllowedError' }));
    return Promise.resolve();
  };

  const fakeDoc = {
    hidden: false,
    readyState: 'complete',
    createElement: makeFakeElement,
    createTextNode(txt) { return { textContent: String(txt) }; },
    getElementById(id) { return elements[id] || null; },
    addEventListener() {}
  };

  const navigations = [];
  const wikiCalls = [];
  let authGatesOpened = 0;
  let signedInState = isSignedIn;

  const windowObj = {
    __APEX_DISCOVERY_NO_AUTOBOOT__: true,
    document: fakeDoc,
    location: { origin: 'https://foundups.com', hostname: 'foundups.com', pathname: '/', assign(u) { navigations.push(u); } },
    Clerk: signedInState ? { user: { id: 'u1' } } : null,
    mallVideoProjection: {
      memberEntryPath: (id) => '/member/foundup.html?id=' + encodeURIComponent(id)
    },
    mallVideoPlayer: {
      open(fid, queue, idx, opts) { wikiCalls.push({ fid, queue, idx, opts }); }
    },
    CustomEvent: function (t, o) { this.type = t; this.detail = o?.detail; },
    dispatchEvent() {},
    addEventListener() {}
  };
  windowObj.window = windowObj;

  const ctx = vm.createContext({
    window: windowObj,
    document: fakeDoc,
    Set,
    Map,
    Array,
    Object,
    String,
    Number,
    Boolean,
    JSON,
    URL,
    Promise,
    CustomEvent: windowObj.CustomEvent,
    setTimeout,
    clearTimeout,
    performance: { now: () => 1000 }
  });
  vm.runInContext(FOOTER_JS, ctx);
  vm.runInContext(ADAPTER_JS, ctx);

  const adapter = windowObj.apexDiscoveryWikiPlayer.createAdapter({
    document: fakeDoc,
    root: elements.discovery,
    catalog: {
      ...CATALOG,
      items: [...CATALOG.items, {
        ...CATALOG.items.find(item => item.kind === 'portfolio_entry'),
        id: 'unapproved-fixture', foundup_id: 'unapproved-fixture'
      }]
    },
    navigate: (url) => navigations.push(url),
    isSignedIn: () => signedInState,
    openAuthGate: () => { authGatesOpened++; },
    fetch: fetchDocs || (async (url) => {
      if (url.includes('mall.public.json')) return { ok: true, json: async () => MALL_DOCS };
      if (url === '/f/public_catalog.json') return { ok: true, json: async () => PUBLIC_CATALOG };
      return { ok: false, status: 404, json: async () => ({}) };
    })
  });

  return {
    api: windowObj.apexDiscoveryWikiPlayer,
    adapter,
    elements,
    navigations,
    wikiCalls,
    getAuthGatesOpened: () => authGatesOpened,
    setSignedIn: (val) => { signedInState = Boolean(val); },
    getAudioStats: () => ({ audioPaused, audioPlayed })
  };
}

check('catalog preserves 3 core decks and approved public presentations with Kokoro af_heart metadata and zero leaks/scores', () => {
  assert.equal(CATALOG.core_deck_count, 3);
  assert.equal(CATALOG.portfolio_entry_count, PUBLIC_CATALOG.entities.length);
  assert.equal(CATALOG.total_entries, 3 + PUBLIC_CATALOG.entities.length);
  assert.equal(CATALOG.items.length, CATALOG.total_entries);
  assert.equal(CATALOG.voice_profile.engine, 'kokoro-82m');
  assert.equal(CATALOG.voice_profile.voice_id, 'af_heart');

  const core = CATALOG.items.filter(x => x.kind === 'core_deck');
  assert.equal(core.length, 3);
  assert.deepEqual(core.map(c => [c.title, c.revision]), [
    ['What Is a FoundUp?', 'r07'],
    ['What Is the FoundUp Mall?', 'r02'],
    ['FoundUps Economic Engine', 'r05']
  ]);
  assert.equal(core[0].slides.length, 10);
  assert.equal(core[0].slides[0].audio, '/overview/audio/01.mp3');
  assert.equal(core[0].slides[9].audio, '/overview/audio/10.mp3');

  const rawText = JSON.stringify(CATALOG).toLowerCase();
  for (const forbidden of ['the_affair', 'getk', 'wsp15_mps', 'cabr_score', 'docs.google', 'drive.google']) {
    assert.equal(rawText.includes(forbidden), false, 'Catalog must not leak ' + forbidden);
  }
});

check('public/index.html preserves #playFoundupsCta, #enterBtn, Clerk modals, and wires shared WikiTube + Discovery adapter', () => {
  assert.ok(INDEX_HTML.includes('id="playFoundupsCta"'));
  assert.ok(INDEX_HTML.includes('id="enterBtn"'));
  assert.ok(INDEX_HTML.includes('id="disclaimerModal"'));
  assert.ok(INDEX_HTML.includes('id="discovery"'));
  assert.ok(INDEX_HTML.includes('/member/js/mall-video-player.js?v=30'));
  assert.ok(INDEX_HTML.includes('/js/apex-discovery-wikiplayer.js?v=2'));
  assert.ok(INDEX_HTML.includes('/css/apex-discovery-wikiplayer.css?v=1'));
});

await checkAsync('tapping Discovery tiles switches pitch, deck, and /member/discovery/docs/*.public.json in place without navigating', async () => {
  const h = buildAdapterHarness();
  const ok = await h.adapter.init();
  assert.equal(ok, true);
  await Promise.resolve();

  const rows = h.adapter.getVisibleItems('all');
  const ids = Array.from(rows, r => r.foundup_id).filter(id => id !== 'mall').sort();
  assert.deepEqual(ids, PUBLIC_CATALOG.entities.map(r => r.foundup_id).sort());
  assert.equal(h.elements.apexDiscoveryTiles.children.length, rows.length);
  assert.equal(h.elements.apexStageTitle.textContent, 'What Is a FoundUp? (r07)');
  assert.equal(h.elements.apexStageVoice.textContent, 'Narration: kokoro-82m · af_heart');
  assert.ok(!h.elements.apexCatalogSummary.textContent.includes('privately'));
  const findTile = id => h.elements.apexDiscoveryTiles.children.find(c => c.dataset.discoveryId === id);
  findTile('hpc').click();
  assert.equal(h.adapter.getActiveEntry().id, 'hpc');
  assert.equal(h.elements.apexRoutingBadge.textContent, 'Public Guest');
  findTile('what-is-the-foundup-mall').click();
  await new Promise(setImmediate);
  assert.equal(h.navigations.length, 0);
  assert.equal(h.adapter.getActiveEntry().id, 'what-is-the-foundup-mall');
  assert.equal(h.elements.apexPublicDocsPanel.children[0].children[0].textContent, MALL_DOCS.documents[0].title);
});

await checkAsync('enforces public-guest, member-only, and discovery-only routing gates strictly on explicit Enter FoundUp', async () => {
  const h = buildAdapterHarness({ isSignedIn: false });
  await h.adapter.init();

  // 1. public-guest (eSingularity)
  h.adapter.selectEntry('esingularity_001');
  h.elements.apexEnterFoundupBtn.click();
  assert.deepEqual(h.navigations, ['https://esingularity.ai/']);

  // 2. member-only signed out (kosei) -> opens disclaimer/auth gate, NO navigation
  h.adapter.selectEntry('kosei');
  h.elements.apexEnterFoundupBtn.click();
  assert.equal(h.navigations.length, 1);
  assert.equal(h.getAuthGatesOpened(), 1);

  // 2b. member-only signed in (kosei) -> navigates to /member/foundup.html?id=kosei
  h.setSignedIn(true);
  h.elements.apexEnterFoundupBtn.click();
  assert.deepEqual(h.navigations, ['https://esingularity.ai/', '/member/foundup.html?id=kosei']);

  assert.equal(h.adapter.selectEntry('unapproved-fixture'), null);
  assert.equal(h.adapter.getActiveEntry().id, 'kosei');
  assert.equal(h.navigations.length, 2);

  const requests = [];
  const offline = buildAdapterHarness({fetchDocs: async (url, options) => {
    requests.push([url, options.credentials, options.cache]);
    throw new Error('offline fixture');
  }});
  assert.equal(offline.adapter.selectEntry('hpc'), null);
  assert.equal(await offline.adapter.init(), true);
  assert.deepEqual(requests[0], ['/f/public_catalog.json', 'omit', 'no-store']);
  assert.ok(offline.adapter.getCatalog().items.every(item => item.kind === 'core_deck'));
  assert.equal(offline.adapter.selectEntry('hpc'), null);
  assert.equal(offline.adapter.getActiveEntry().id, 'what-is-a-foundup');
});

await checkAsync('openInWikiTube pauses inline narration and opens shared mallVideoPlayer in WikiTube mode', async () => {
  const h = buildAdapterHarness({ audioPlayReject: true });
  await h.adapter.init();

  h.elements.apexPlayBtn.click();
  await Promise.resolve();
  // Rejected audio falls back to silent clock cleanly.
  assert.equal(h.elements.apexVoiceBtn.hidden, false);

  const pausesBefore = h.getAudioStats().audioPaused;
  await h.adapter.openInWikiTube(h.elements.apexOpenWikiTubeBtn);
  assert.ok(h.getAudioStats().audioPaused > pausesBefore);
  assert.equal(h.wikiCalls.length, 1);
  assert.equal(h.wikiCalls[0].fid, 'mall');
  assert.equal(h.wikiCalls[0].opts.scoped, true);
  assert.equal(h.wikiCalls[0].opts.entryPresentation, 'wikitube');
  assert.equal(h.wikiCalls[0].queue[0].source_url, '/media/mall-intro/foundups.mp4');
  assert.ok(h.wikiCalls[0].queue.some(q => q.public_doc && q.public_doc.doc_id === 'mall-readme'));
});

await checkAsync('overview-only cards retain their shelf reader and never open a placeholder video', async () => {
  const h = buildAdapterHarness();
  await h.adapter.init();
  h.adapter.selectEntry('kosei');
  assert.equal(h.elements.apexOpenWikiTubeBtn.hidden, true);
  assert.equal(await h.adapter.openInWikiTube(h.elements.apexOpenWikiTubeBtn), false);
  assert.equal(h.wikiCalls.length, 0);
  const entry = { id: 'portfolio', public_docs_id: 'mall' };
  assert.equal(h.api.buildWikiTubeQueue(entry, { ...MALL_DOCS, approval_status: 'UNREVIEWED' }).length, 0);
  assert.equal(h.api.buildWikiTubeQueue(entry, { ...MALL_DOCS, scope_kind: 'other' }).length, 0);
});

check('rejects unsafe external URLs and path traversal in sanitizeEnterUrl', () => {
  const { api } = buildAdapterHarness();
  assert.equal(api.sanitizeEnterUrl('javascript:alert(1)'), null);
  assert.equal(api.sanitizeEnterUrl('//evil.example/steal'), null);
  assert.equal(api.sanitizeEnterUrl('https://evil.example/foo'), null);
  assert.equal(api.sanitizeEnterUrl('http://foundups.com/'), null);
  assert.equal(api.sanitizeEnterUrl('https://play.foundups.com/'), 'https://play.foundups.com/');
  assert.equal(api.sanitizeEnterUrl('/overview/'), '/overview/');
});

console.log(`apex_discovery_wikiplayer_vm.mjs: ${checks} passed.`);
