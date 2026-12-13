/** Offline VM regression tests for public/overview dynamic score propagation (player.js + deck.js + deck-score.js + mall-planes.js). */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const overviewDir = dirname(dirname(fileURLToPath(import.meta.url)));
const publicDir = dirname(overviewDir);
const memberDir = join(publicDir, 'member');

const deckScoreSource = readFileSync(join(overviewDir, 'deck-score.js'), 'utf8');
const playerSource = readFileSync(join(overviewDir, 'player.js'), 'utf8');
const deckSource = readFileSync(join(overviewDir, 'deck.js'), 'utf8');
const overviewHtml = readFileSync(join(overviewDir, 'index.html'), 'utf8');
const chuckHtml = readFileSync(join(overviewDir, 'chuck-chuck-chickens/index.html'), 'utf8');
const planesSource = readFileSync(join(memberDir, 'js/mall-planes.js'), 'utf8');
const scoresCatalog = JSON.parse(readFileSync(join(memberDir, 'discovery/foundup-scores.json'), 'utf8'));

let checks = 0;
async function asyncCheck(name, fn) { await fn(); checks++; console.log('PASS ' + name); }
function check(name, fn) { fn(); checks++; console.log('PASS ' + name); }

class FakeEl {
  constructor(tag = 'div', attrs = {}) {
    this.tagName = tag.toUpperCase();
    this.id = attrs.id || '';
    this.className = attrs.class || '';
    this.style = { setProperty() {}, removeProperty() {} };
    this.attributes = { ...attrs };
    this.children = [];
    this.parentNode = null;
    this.hidden = false;
    this.disabled = false;
    this._html = '';
    this.innerText = 'Slide';
    this.value = 1;
    this.max = 10;
    this.src = '';
    this.currentTime = 0;
    this.paused = true;
    this.listeners = {};
    const clsSet = new Set(String(this.className).split(/\s+/).filter(Boolean));
    this.classList = {
      add: c => clsSet.add(c),
      remove: c => clsSet.delete(c),
      toggle: (c, force) => (force === undefined ? (clsSet.has(c) ? (clsSet.delete(c), false) : (clsSet.add(c), true)) : (force ? (clsSet.add(c), true) : (clsSet.delete(c), false))),
      contains: c => clsSet.has(c),
    };
  }
  set textContent(val) {
    this._html = String(val).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  }
  get textContent() { return this._html; }
  set innerHTML(val) { this._html = String(val); }
  get innerHTML() { return this._html; }
  getAttribute(name) { return name in this.attributes ? this.attributes[name] : null; }
  setAttribute(name, val) {
    this.attributes[name] = String(val);
    if (name === 'id') this.id = String(val);
    if (name === 'class') this.className = String(val);
  }
  removeAttribute(name) { delete this.attributes[name]; }
  appendChild(child) {
    child.parentNode = this;
    this.children.push(child);
    return child;
  }
  after() {}
  insertBefore(child, ref) {
    child.parentNode = this;
    const idx = this.children.indexOf(ref);
    if (idx >= 0) this.children.splice(idx, 0, child);
    else this.children.push(child);
    return child;
  }
  addEventListener(ev, fn) { (this.listeners[ev] ||= []).push(fn); }
  dispatchEvent(ev) { for (const fn of (this.listeners[ev.type] || [])) fn(ev); }
  focus() {}
  scrollTo() {}
  querySelector(sel) {
    if (sel === '[data-deck-score-slot]') {
      return this.children.find(c => c.getAttribute('data-deck-score-slot') !== null) || null;
    }
    if (sel === 'h1, h2' || sel === 'h1,h2') return new FakeEl('h2');
    if (sel === '.hero' || sel === 'h1, h2, h3') return new FakeEl('div');
    return null;
  }
  querySelectorAll() { return []; }
  pause() { this.paused = true; }
  play() { return Promise.reject(new Error('offline')); }
  load() {}
  remove() {}
  get dataset() {
    const out = {};
    for (const [k, v] of Object.entries(this.attributes)) {
      if (k.startsWith('data-')) out[k.slice(5)] = v;
    }
    return out;
  }
}

function makePlayerHarness(fetchImpl) {
  const stage = new FakeEl('main', { id: 'stage', 'data-foundup-id': 'pfmall' });
  const bar = new FakeEl('div', { class: 'bar' });
  const back = new FakeEl('button', { id: 'back' });
  const next = new FakeEl('button', { id: 'next' });
  const wordsBtn = new FakeEl('button', { id: 'words-button' });
  const play = new FakeEl('button', { id: 'play' });
  const voice = new FakeEl('button', { id: 'voice' });
  const audio = new FakeEl('audio', { id: 'narrator', 'data-seconds': '[5,5]' });
  const status = new FakeEl('p', { id: 'playback-status' });
  const progress = new FakeEl('progress', { id: 'progress' });
  const count = new FakeEl('span', { id: 'count' });
  const slide1 = new FakeEl('section', { id: 'slide-1', class: 'slide' });
  const slide2 = new FakeEl('section', { id: 'slide-2', class: 'slide' });
  slide2.hidden = true;
  const slides = [slide1, slide2];

  const doc = {
    hidden: false,
    body: new FakeEl('body'),
    getElementById: id => ({
      stage, back, next, 'words-button': wordsBtn, play, voice,
      narrator: audio, 'playback-status': status, progress, count
    }[id] || null),
    querySelector: sel => {
      if (sel === '.bar') return bar;
      if (sel === 'main[data-foundup-id]') return stage;
      return null;
    },
    querySelectorAll: sel => (sel === '.slide' ? slides : []),
    createElement: tag => new FakeEl(tag),
    addEventListener() {}
  };
  const win = {
    location: { hash: '#slide-1' },
    matchMedia: () => ({ matches: true }),
    history: {
      replaceState(_s, _t, u) { if (typeof u === 'string' && u.startsWith('#')) win.location.hash = u; },
      pushState(_s, _t, u) { if (typeof u === 'string' && u.startsWith('#')) win.location.hash = u; }
    },
    addEventListener() {}
  };
  const ctx = createContext({
    window: win,
    document: doc,
    location: win.location,
    history: win.history,
    fetch: fetchImpl,
    addEventListener: win.addEventListener,
    matchMedia: win.matchMedia,
    requestAnimationFrame: fn => setTimeout(fn, 0),
    cancelAnimationFrame: id => clearTimeout(id),
    setTimeout,
    clearTimeout,
    URL,
    CustomEvent: function (name, opts) { this.type = name; this.detail = opts?.detail; }
  });
  win.window = win;
  runInContext(deckScoreSource, ctx, { timeout: 1000 });
  runInContext(playerSource, ctx, { timeout: 1000 });
  return { win, doc, bar, stage, next, back, count };
}

function makeFlipDeckHarness(fetchImpl) {
  const mast = new FakeEl('header', { class: 'mast' });
  const sources = new FakeEl('details', { class: 'sources' });
  mast.appendChild(sources);
  const main = new FakeEl('main', { 'data-foundup-id': 'cc_chicken' });
  const controls = new FakeEl('nav', { class: 'controls' });
  const previous = new FakeEl('button', { id: 'previous' });
  const next = new FakeEl('button', { id: 'next' });
  const counter = new FakeEl('span', { id: 'counter' });
  const slide1 = new FakeEl('section', { id: 'slide-1', class: 'slide' });
  const slide2 = new FakeEl('section', { id: 'slide-2', class: 'slide' });
  const slides = [slide1, slide2];

  const doc = {
    title: '',
    body: new FakeEl('body'),
    getElementById: id => ({ previous, next, counter, live: new FakeEl('p') }[id] || null),
    querySelector: sel => {
      if (sel === '.mast') return mast;
      if (sel === '.controls') return controls;
      if (sel === 'details.sources') return sources;
      if (sel === 'main[data-foundup-id]' || sel === 'main') return main;
      return null;
    },
    querySelectorAll: sel => (sel === '.slide' ? slides : []),
    createElement: tag => new FakeEl(tag),
    addEventListener() {}
  };
  const win = {
    location: { hash: '' },
    scrollY: 0,
    history: {
      replaceState(_s, _t, u) { if (typeof u === 'string' && u.startsWith('#')) win.location.hash = u; },
      pushState(_s, _t, u) { if (typeof u === 'string' && u.startsWith('#')) win.location.hash = u; }
    },
    scrollTo() {},
    addEventListener() {}
  };
  const ctx = createContext({
    window: win,
    document: doc,
    location: win.location,
    history: win.history,
    fetch: fetchImpl,
    addEventListener: win.addEventListener,
    scrollY: 0,
    URL,
    CustomEvent: function (name, opts) { this.type = name; this.detail = opts?.detail; }
  });
  win.window = win;
  runInContext(deckScoreSource, ctx, { timeout: 1000 });
  runInContext(deckSource, ctx, { timeout: 1000 });
  return { win, doc, mast, main, next, previous, counter };
}

function makeMemberPopupHarness(fetchImpl) {
  const body = new FakeEl('div', { id: 'foundupViewBody' });
  const doc = {
    body: new FakeEl('body'),
    activeElement: null,
    getElementById: id => ({
      foundupViewPlane: new FakeEl('div'),
      foundupViewBody: body,
      foundupViewClose: new FakeEl('button'),
      foundupViewScrim: new FakeEl('div')
    }[id] || null),
    createElement: tag => new FakeEl(tag),
    addEventListener() {}
  };
  const win = {
    location: new URL('https://play.foundups.com/member/'),
    dispatchEvent() {}
  };
  const ctx = createContext({
    window: win,
    document: doc,
    fetch: fetchImpl,
    URL,
    CustomEvent: function (name, opts) { this.type = name; this.detail = opts?.detail; }
  });
  runInContext(planesSource, ctx, { timeout: 1000 });
  return { win, body };
}

check('deck HTML and engines contain zero hard-coded scores and declare data-foundup-id hooks', () => {
  assert.ok(overviewHtml.includes('data-foundup-id="pfmall"'));
  assert.ok(overviewHtml.includes('src="deck-score.js"'));
  assert.ok(chuckHtml.includes('data-foundup-id="cc_chicken"'));
  assert.ok(chuckHtml.includes('src="../deck-score.js?v=flip1"'));
  for (const src of [overviewHtml, chuckHtml, deckScoreSource, playerSource, deckSource]) {
    assert.ok(!src.includes('"wsp15_mps":'), 'no hard-coded wsp15_mps fixture in deck assets');
    assert.ok(!src.includes('"assessed_inputs":'), 'no hard-coded assessed_inputs fixture in deck assets');
  }
});

await asyncCheck('player.js deck handles offline fetch gracefully (Unavailable != 0) without breaking slide controls', async () => {
  let fetchedUrl = '';
  const { bar, next, count } = makePlayerHarness(async url => {
    fetchedUrl = url;
    throw new Error('offline');
  });
  await new Promise(r => setTimeout(r, 20));
  assert.equal(fetchedUrl, '/member/discovery/foundup-scores.json');
  const badge = bar.querySelector('[data-deck-score-slot]');
  assert.ok(badge, 'score badge mounted in .bar');
  assert.equal(badge.getAttribute('data-score-status'), 'unavailable');
  assert.ok(badge.innerHTML.includes('Unavailable'));
  assert.ok(!badge.innerHTML.includes('Assessed (0)'));
  next.dispatchEvent({ type: 'click' });
  assert.equal(count.textContent, '2 / 2');
});

await asyncCheck('deck.js flip deck handles registry_only / absent entries as Unrated and stays interactive', async () => {
  const { win, mast, next, counter } = makeFlipDeckHarness(async () => ({
    ok: true,
    json: async () => scoresCatalog
  }));
  await new Promise(r => setTimeout(r, 20));
  const badge = mast.querySelector('[data-deck-score-slot]');
  assert.ok(badge, 'score badge mounted in .mast');
  assert.equal(badge.getAttribute('data-score-foundup-id'), 'cc_chicken');
  assert.equal(badge.getAttribute('data-score-status'), 'unrated');
  assert.ok(badge.innerHTML.includes('Unrated'));
  next.dispatchEvent({ type: 'click' });
  assert.equal(counter.textContent, '2 / 2');

  // Fail-closed: private_hold / registry_only / non-public_safe must never appear
  win.foundupDeckScore.setScores({
    as_of: '2026-12-13',
    records: [
      {
        foundup_id: 'cc_chicken',
        eligibility: 'private_hold',
        wsp15_mps: 20,
        assessed_inputs: { scope_clarity: 5, ecosystem_fit: 5, build_readiness: 5, evidence_strength: 5, total: 20 },
        status: 'assessed',
        as_of: '2026-12-13',
        evidence_scope: 'public_safe'
      }
    ]
  });
  assert.equal(badge.getAttribute('data-score-status'), 'unrated');
  assert.ok(!badge.innerHTML.includes('Assessed (20)'));
});

await asyncCheck('single score catalog update propagates simultaneously to player deck, flip deck, and member popup', async () => {
  const sharedPayload = {
    schema_version: '1.0.0',
    rubric_version: 'ecosystem_scope_4factor_draft_v1',
    as_of: '2026-12-14',
    records: [
      {
        foundup_id: 'pfmall',
        eligibility: 'public_catalog',
        wsp15_mps: 19,
        assessed_inputs: { scope_clarity: 5, ecosystem_fit: 5, build_readiness: 4, evidence_strength: 4, total: 18 },
        cabr_score: 0.81,
        f_stage: 'F0_DAE',
        reviewer: '012',
        as_of: '2026-12-14',
        ttl_days: 30,
        status: 'assessed',
        evidence_scope: 'public_safe'
      },
      {
        foundup_id: 'cc_chicken',
        eligibility: 'public_catalog',
        wsp15_mps: 12,
        assessed_inputs: { scope_clarity: 0, ecosystem_fit: 0, build_readiness: 0, evidence_strength: 0, total: 0 },
        cabr_score: 0.2,
        f_stage: 'F0_DAE',
        reviewer: '012',
        as_of: '2026-12-14',
        ttl_days: 30,
        status: 'assessed',
        evidence_scope: 'public_safe'
      }
    ]
  };
  const fetcher = async () => ({ ok: true, json: async () => sharedPayload });

  const player = makePlayerHarness(fetcher);
  const flip = makeFlipDeckHarness(fetcher);
  const popup = makeMemberPopupHarness(fetcher);
  popup.win.mallPlanes.setCatalog([
    { foundup_id: 'pfmall', canonical_foundup_id: 'pfmall', name: 'p.fMALL', source_type: 'internal_app' },
    { foundup_id: 'cc_chicken', canonical_foundup_id: 'cc_chicken', name: 'Chuck Chuck Chickens', source_type: 'internal_app' }
  ]);
  await popup.win.mallPlanes.loadFoundUpScores({ force: true, fetcher });
  await new Promise(r => setTimeout(r, 20));

  const pBadge = player.bar.querySelector('[data-deck-score-slot]');
  assert.equal(pBadge.getAttribute('data-score-status'), 'assessed');
  assert.equal(pBadge.getAttribute('data-score-advisory'), 'true');
  assert.ok(pBadge.innerHTML.includes('Assessed (18)'));
  assert.ok(pBadge.innerHTML.includes('WSP15 MPS</b> 19'));
  assert.ok(pBadge.innerHTML.includes('CABR</b> 0.81'));
  assert.ok(pBadge.innerHTML.includes('F-Stage</b> F0_DAE'));

  const cBadge = flip.mast.querySelector('[data-deck-score-slot]');
  assert.equal(cBadge.getAttribute('data-score-status'), 'assessed');
  assert.ok(cBadge.innerHTML.includes('Assessed (0)'), 'zero assessed must remain distinct from Unrated/Unreviewed');
  assert.ok(cBadge.innerHTML.includes('WSP15 MPS</b> 12'));

  popup.win.mallPlanes.openFoundUpById('pfmall');
  assert.ok(popup.body.innerHTML.includes('Assessed (18)'));
  assert.ok(popup.body.innerHTML.includes('WSP15 MPS</b> 19'));
});

console.log(`deck_score_overlay_vm.mjs: ${checks} passed.`);
