import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const CLASSACTION_DIR = path.resolve(__dirname, '..');

function loadClassActionVm() {
  const ctx = {
    URL,
    URLSearchParams,
    globalThis: null,
  };
  ctx.globalThis = ctx;
  ctx.window = ctx;
  vm.createContext(ctx);
  for (const rel of ['js/classaction-data.js', 'js/classaction-gate.js', 'js/classaction-app.js']) {
    const code = fs.readFileSync(path.join(CLASSACTION_DIR, rel), 'utf8');
    vm.runInContext(code, ctx, { filename: rel });
  }
  return ctx;
}

const ctx = loadClassActionVm();
const DATA = ctx.CLASSACTION_DATA;
const GATE = ctx.CLASSACTION_GATE;
const APP = ctx.CLASSACTION_APP;

// 1. Route resolution (direct reload paths + hash fallback)
assert.equal(APP.parseRoute('/classaction/', '', '').view, 'landing');
assert.equal(APP.parseRoute('/classaction/case/CUBE-CA-001', '', '').caseId, 'CUBE-CA-001');
assert.equal(APP.parseRoute('/classaction/case/CUBE-CA-002', '', '').caseId, 'CUBE-CA-002');
assert.equal(APP.parseRoute('/classaction/doc/TILE-DOC-01', '', '?case=CUBE-CA-002').caseId, 'CUBE-CA-002');
assert.equal(APP.parseRoute('/classaction/skills', '', '').view, 'skills');
assert.equal(APP.parseRoute('/classaction/claimant', '', '').view, 'claimant');
assert.equal(APP.parseRoute('/classaction/propose', '', '').view, 'propose');
assert.equal(APP.parseRoute('/classaction/feedback', '', '').view, 'feedback');
assert.equal(APP.parseRoute('/classaction/attorney-gate', '', '').view, 'attorney-gate');
assert.equal(APP.parseRoute('/classaction/', '#/case/CUBE-CA-002', '').caseId, 'CUBE-CA-002');

// 2. Caller-aware Back to Mall allowlist
assert.equal(GATE.resolveBackToMallUrl('?return_to=%2Fmember%2Ffoundup.html%3Fid%3Dclassaction', 'https://foundups.com'), '/member/foundup.html?id=classaction');
assert.equal(GATE.resolveBackToMallUrl('?return_to=https://evil.example/phish', 'https://foundups.com'), '/member/');
assert.equal(GATE.resolveBackToMallUrl('?return_to=//evil.example/phish', 'https://foundups.com'), '/member/');
assert.equal(GATE.resolveBackToMallUrl('?return_to=%2Fmember%2F%3Ftoken%3Dabc', 'https://foundups.com'), '/member/');

// 3. Landing, Case, and all TILE-DOC-00..05 render valid HTML and preserve case isolation
const landingHtml = APP.renderLanding('/member/');
assert.ok(landingHtml.includes('TILE-DOC-00'));
assert.ok(landingHtml.includes('CUBE-CA-001'));
assert.ok(landingHtml.includes('CUBE-CA-002'));
assert.ok(landingHtml.includes('TILE-PLUS-PROPOSE'));

const case1Html = APP.renderCaseView('CUBE-CA-001');
assert.ok(case1Html.includes('SpaceX'));
assert.ok(!case1Html.toLowerCase().includes('nvidia'));
assert.ok(!case1Html.toLowerCase().includes('kistenmacher'));

const case2Html = APP.renderCaseView('CUBE-CA-002');
assert.ok(case2Html.includes('NVIDIA'));
assert.ok(case2Html.includes('5:26-cv-13448'));
assert.ok(!case2Html.toLowerCase().includes('spacex'));
assert.ok(!case2Html.toLowerCase().includes('starlink'));

for (let i = 0; i <= 5; i++) {
  const docId = `TILE-DOC-0${i}`;
  const docHtml = APP.renderDocView(docId, 'CUBE-CA-002');
  assert.ok(docHtml.includes(docId), `Missing docId ${docId}`);
  if (i >= 3) {
    assert.ok(docHtml.includes('Restricted Counsel Asset'), `${docId} must show restricted preview notice`);
    assert.ok(docHtml.includes('Request Counsel Access'), `${docId} must link to Attorney Gate`);
  }
}

// 4. Skills public summaries show 4 skills cleanly
const skillsHtml = APP.renderSkillsView();
for (const slug of [
  'classaction-hub-architect',
  'attorney-vetting-conflict-wall',
  'case-proposal-validator',
  'crypto-gate-watermark-and-opsec-guard',
]) {
  assert.ok(skillsHtml.includes(slug), `Missing skill summary: ${slug}`);
}

// 5. Synthetic adapter boundary: failure, retry, idempotency, arbitrary rejection
const runner = APP.createSyntheticAdapterRunner();
const failed = runner.submitFixture('propose', 'FIXTURE-PROP-SYNTHETIC-01', 'k1', true);
assert.equal(failed.ok, false);
assert.equal(failed.retryable, true);
const retried = runner.submitFixture('propose', 'FIXTURE-PROP-SYNTHETIC-01', 'k1', false);
const replayed = runner.submitFixture('propose', 'FIXTURE-PROP-SYNTHETIC-01', 'k1', false);
assert.equal(retried.ok, true);
assert.equal(retried.receiptId, replayed.receiptId);
assert.equal(runner.submitFixture('claimant', 'ARBITRARY_USER_TEXT', 'k2', false).ok, false);
assert.equal(runner.submitFixture('feedback', 'FREEFORM_PII', 'k3', false).ok, false);

// 6. Gate view state ignores client-flag tamper and fails closed
const gateTamper = GATE.evaluateGateViewState({
  mode: 'POC_TRANSPARENT',
  hasLiveServerGate: false,
  clientTamperRequested: true,
});
assert.equal(gateTamper.restrictedCounselAllowed, false);
assert.equal(gateTamper.tamperIgnored, true);

const ztMissing = GATE.evaluateGateViewState({
  mode: 'ZERO_TRUST_ENFORCED',
  hasLiveServerGate: false,
  clientTamperRequested: true,
});
assert.equal(ztMissing.restrictedCounselAllowed, false);
assert.equal(ztMissing.syntheticDemoAllowed, false);

// 7. Static bundle security & non-persistence checks across public/classaction/
const bundleFiles = [
  'index.html',
  'css/classaction.css',
  'js/classaction-data.js',
  'js/classaction-gate.js',
  'js/classaction-app.js',
];
for (const rel of bundleFiles) {
  const body = fs.readFileSync(path.join(CLASSACTION_DIR, rel), 'utf8');
  assert.ok(!body.includes('BEGIN PRIVATE KEY') && !body.includes('BEGIN RSA PRIVATE KEY'), `Private key in ${rel}`);
  assert.ok(!body.includes('docs.google.com/document/d/'), `Protected Drive URL leaked in ${rel}`);
  assert.ok(!body.includes('drive.google.com/drive/folders/'), `Protected Drive folder URL leaked in ${rel}`);
  assert.ok(!body.includes('RESTRICTED_COUNSEL_INTERNAL_'), `Restricted body leaked in ${rel}`);
  assert.ok(!/\bfetch\s*\(|XMLHttpRequest|sendBeacon|localStorage|sessionStorage|indexedDB/.test(body), `Unexpected network/persistence call in ${rel}`);
}

const indexHtml = fs.readFileSync(path.join(CLASSACTION_DIR, 'index.html'), 'utf8');
assert.ok(indexHtml.includes(DATA.LEGAL_NOTICE), 'index.html must include mandatory legal notice');
assert.ok(indexHtml.includes(DATA.OPSEC_NOTICE), 'index.html must include mandatory OPSEC notice');
assert.ok(indexHtml.includes('caLargePrintBtn'), 'index.html must include Large Print toggle');

console.log('CLASSACTION_UI_VM_ALL_PASSED');

