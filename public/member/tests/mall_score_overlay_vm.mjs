/** Actual mall-planes + mall-tile-field dynamic score overlay tests. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const member = dirname(dirname(fileURLToPath(import.meta.url)));
const planesSource = readFileSync(join(member, 'js/mall-planes.js'), 'utf8');
const fieldSource = readFileSync(join(member, 'js/mall-tile-field.js'), 'utf8');
const scoresCatalog = JSON.parse(readFileSync(join(member, 'discovery/foundup-scores.json'), 'utf8'));

let checks = 0;
function check(name, fn) { fn(); checks++; console.log('PASS ' + name); }
async function asyncCheck(name, fn) { await fn(); checks++; console.log('PASS ' + name); }

function actualFunction(source, name) {
  const match = new RegExp('^  (?:async )?function ' + name + '\\(', 'm').exec(source);
  assert.ok(match, name + ' exists in source');
  const rest = source.slice(match.index + match[0].length);
  const next = /^  (?:async )?function \w+\(/m.exec(rest);
  return source.slice(match.index, next ? match.index + match[0].length + next.index : undefined);
}

class FakeElement {
  constructor(attrs = {}) {
    this._html = '';
    this.attributes = { ...attrs };
    this.dataset = {};
    this.style = { setProperty() {}, removeProperty() {} };
    this.classList = { toggle() {}, add() {}, remove() {}, contains: () => false };
    this.children = [];
  }
  set textContent(val) {
    this._html = String(val).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  }
  get textContent() { return this._html; }
  set innerHTML(val) { this._html = String(val); }
  get innerHTML() { return this._html; }
  getAttribute(name) { return this.attributes[name] ?? null; }
  setAttribute(name, val) { this.attributes[name] = String(val); }
  removeAttribute(name) { delete this.attributes[name]; }
  addEventListener() {}
  focus() {}
  querySelector() { return null; }
  querySelectorAll() { return []; }
}

function makeRuntime() {
  const plane = new FakeElement();
  const body = new FakeElement();
  const closeBtn = new FakeElement();
  const scrim = new FakeElement();
  const events = [];
  const doc = {
    body: new FakeElement(),
    activeElement: null,
    getElementById: id => ({
      foundupViewPlane: plane,
      foundupViewBody: body,
      foundupViewClose: closeBtn,
      foundupViewScrim: scrim
    }[id] || null),
    createElement: () => new FakeElement(),
    addEventListener() {}
  };
  const win = {
    location: new URL('https://play.foundups.com/member/'),
    dispatchEvent(ev) { events.push(ev); }
  };
  const ctx = createContext({
    document: doc,
    window: win,
    URL,
    CustomEvent: function (name, opts) { this.type = name; this.detail = opts?.detail; }
  });
  runInContext(planesSource, ctx, { timeout: 1000 });
  return { ctx, win, plane, body, events };
}

check('actual exported foundup-scores.json separates WSP15 MPS, unreviewed 4-factor draft, and excludes trade/private_hold', () => {
  assert.equal(scoresCatalog.schema_version, '1.0.0');
  assert.equal(scoresCatalog.rubric_version, 'ecosystem_scope_4factor_draft_v1');
  assert.equal(scoresCatalog.scores.trade, undefined);
  assert.equal(scoresCatalog.scores.teachme, undefined);
  assert.equal(scoresCatalog.scores.eduit.wsp15_mps, 15);
  assert.equal(scoresCatalog.scores.eduit.status, 'unreviewed');
  assert.equal(scoresCatalog.scores.eduit.assessed_inputs, null);
});

await asyncCheck('loadFoundUpScores populates popup renderView and About deck dynamically without hard-coded scores', async () => {
  const { win, body } = makeRuntime();
  win.mallPlanes.setCatalog([{ foundup_id: 'eduit', canonical_foundup_id: 'eduit', name: 'EDUIT', source_type: 'internal_app' }]);

  let payload = JSON.parse(JSON.stringify(scoresCatalog));
  await win.mallPlanes.loadFoundUpScores({
    force: true,
    fetcher: async () => ({ ok: true, json: async () => payload })
  });

  win.mallPlanes.openFoundUpById('eduit');
  assert.ok(body.innerHTML.includes('Unreviewed'), 'unreviewed entry shows Unreviewed');
  assert.ok(body.innerHTML.includes('WSP15 MPS</b> 15'));
  assert.ok(!body.innerHTML.includes('Assessed (0)'), 'unreviewed must never display as numeric 0');

  // Single record update in JSON dynamically updates popup & About without touching HTML/JS/slides
  payload = {
    schema_version: '1.0.0',
    rubric_version: 'ecosystem_scope_4factor_draft_v1',
    as_of: '2026-12-13',
    records: [
      {
        foundup_id: 'eduit',
        eligibility: 'member_catalog',
        wsp15_mps: 15,
        assessed_inputs: { scope_clarity: 4, ecosystem_fit: 5, build_readiness: 4, evidence_strength: 4, total: 17 },
        cabr_score: 0.72,
        f_stage: 'F0_DAE',
        reviewer: '012',
        as_of: '2026-12-13',
        status: 'assessed',
        evidence_scope: 'public_safe'
      }
    ]
  };
  await win.mallPlanes.loadFoundUpScores({
    force: true,
    fetcher: async () => ({ ok: true, json: async () => payload })
  });

  assert.ok(body.innerHTML.includes('Assessed (17)'));
  assert.ok(body.innerHTML.includes('Reviewer: 012'));
  const about = win.mallPlanes.createAboutContent({ foundupId: 'eduit', name: 'EDUIT' });
  assert.ok(about.innerHTML.includes('Assessed (17)'));
});

check('assessed zero, unreviewed, stale, and unknown remain strictly distinct in UI', () => {
  const { win } = makeRuntime();
  win.mallPlanes.setFoundUpScores({
    as_of: '2026-12-13',
    records: [
      {
        foundup_id: 'zero_fup',
        eligibility: 'public_catalog',
        wsp15_mps: 5,
        assessed_inputs: { scope_clarity: 0, ecosystem_fit: 0, build_readiness: 0, evidence_strength: 0, total: 0 },
        reviewer: '012',
        as_of: '2026-12-13',
        status: 'assessed',
        evidence_scope: 'public_safe'
      },
      {
        foundup_id: 'unrev_fup',
        eligibility: 'public_catalog',
        wsp15_mps: 12,
        assessed_inputs: null,
        status: 'unreviewed',
        evidence_scope: 'public_safe'
      },
      {
        foundup_id: 'stale_fup',
        eligibility: 'public_catalog',
        wsp15_mps: 10,
        assessed_inputs: { scope_clarity: 3, ecosystem_fit: 3, build_readiness: 3, evidence_strength: 3, total: 12 },
        reviewer: '012',
        as_of: '2026-01-01',
        ttl_days: 30,
        status: 'assessed',
        evidence_scope: 'public_safe'
      }
    ]
  });

  const zeroHtml = win.mallPlanes.formatScoreSummaryHtml('zero_fup');
  const unrevHtml = win.mallPlanes.formatScoreSummaryHtml('unrev_fup');
  const staleHtml = win.mallPlanes.formatScoreSummaryHtml('stale_fup');
  const unknownHtml = win.mallPlanes.formatScoreSummaryHtml('missing_fup');

  assert.ok(zeroHtml.includes('data-score-status="assessed"') && zeroHtml.includes('Assessed (0)'));
  assert.ok(unrevHtml.includes('data-score-status="unreviewed"') && unrevHtml.includes('Unreviewed') && !unrevHtml.includes('Assessed (0)'));
  assert.ok(staleHtml.includes('data-score-status="stale"') && staleHtml.includes('Stale'));
  assert.ok(unknownHtml.includes('data-score-status="unknown"') && unknownHtml.includes('Unknown'));
});

check('fail-closed rejection of private_hold, registry_only, non-public_safe, and unreviewed numeric injection', () => {
  const { win } = makeRuntime();
  win.mallPlanes.setFoundUpScores({
    records: [
      {
        foundup_id: 'trade',
        eligibility: 'private_hold',
        wsp15_mps: 13,
        assessed_inputs: { scope_clarity: 5, ecosystem_fit: 5, build_readiness: 5, evidence_strength: 5, total: 20 },
        reviewer: '012',
        as_of: '2026-12-13',
        status: 'assessed',
        evidence_scope: 'public_safe'
      },
      {
        foundup_id: 'secret_draft',
        eligibility: 'public_catalog',
        status: 'unreviewed',
        assessed_inputs: null,
        evidence_scope: 'private_only'
      },
      {
        foundup_id: 'fake_unrev',
        eligibility: 'public_catalog',
        status: 'unreviewed',
        assessed_inputs: { scope_clarity: 4, ecosystem_fit: 4, build_readiness: 4, evidence_strength: 4, total: 16 },
        evidence_scope: 'public_safe'
      }
    ]
  });

  assert.equal(win.mallPlanes.getFoundUpScore('trade').status, 'unknown');
  assert.equal(win.mallPlanes.getFoundUpScore('secret_draft').status, 'unknown');
  assert.equal(win.mallPlanes.getFoundUpScore('fake_unrev').status, 'unknown');
});

check('card-back rendering and canvasLeafProvider propagate dynamic scores in mall-tile-field.js', () => {
  const { win } = makeRuntime();
  win.mallPlanes.setFoundUpScores(scoresCatalog);
  const fCtx = createContext({
    window: win,
    mallCatalog: [{ foundup_id: 'eduit', canonical_foundup_id: 'eduit', name: 'EDUIT', videos: [{ video_id: 'v1', title: 'Intro' }] }],
    selectionEpoch: 1,
    catalogEpoch: 1,
    currentProjection: 'default',
    currentFieldScope: null,
    fixedVideoField: false,
    tileField: null,
    escapeHtml: s => String(s || '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;'),
    escapeAttr: s => String(s || '').replaceAll('"', '&quot;'),
    canonicalFoundUpId: item => item.canonical_foundup_id || item.foundup_id,
    validPublicHttpUrl: () => '',
    publicLaunchLabel: () => 'Open',
    entityLabel: () => '',
    isEntityGrid: () => false
  });
  runInContext(
    actualFunction(fieldSource, 'renderCardBack') + '\n' +
    actualFunction(fieldSource, 'refreshCardScoreViews') + '\n' +
    actualFunction(fieldSource, 'canvasLeafProvider'),
    fCtx,
    { timeout: 1000 }
  );

  const html = fCtx.renderCardBack({ foundup_id: 'eduit', canonical_foundup_id: 'eduit', name: 'EDUIT' }, 0, 'eduit', false);
  assert.ok(html.includes('mall-card-score'));
  assert.ok(html.includes('data-score-foundup-id="eduit"'));
  assert.ok(html.includes('WSP15 MPS</b> 15'));

  const slot = new FakeElement({ 'data-score-foundup-id': 'eduit' });
  const container = { querySelectorAll: () => [slot] };
  win.mallPlanes.setFoundUpScores({
    as_of: '2026-12-13',
    records: [{
      foundup_id: 'eduit',
      eligibility: 'member_catalog',
      wsp15_mps: 15,
      assessed_inputs: { scope_clarity: 5, ecosystem_fit: 5, build_readiness: 4, evidence_strength: 4, total: 18 },
      reviewer: '012',
      as_of: '2026-12-13',
      status: 'assessed',
      evidence_scope: 'public_safe'
    }]
  });
  fCtx.refreshCardScoreViews(container);
  assert.ok(slot.innerHTML.includes('Assessed (18)'));

  const leaf = fCtx.canvasLeafProvider(fCtx.mallCatalog[0])('v1', fCtx.mallCatalog[0].videos[0], 'about');
  assert.equal(leaf.content.foundupId, 'eduit');
});

console.log('mall_score_overlay_vm.mjs: ' + checks + ' passed.');
