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
  const docCase = i === 1 ? 'CUBE-CA-001' : 'CUBE-CA-002';
  const docHtml = APP.renderDocView(docId, docCase);
  assert.ok(docHtml.includes(docId), `Missing docId ${docId}`);
  assert.ok(docHtml.includes('PUBLIC_APPROVED'), `${docId} must be openly readable PUBLIC_APPROVED`);
  assert.ok(docHtml.includes('PUBLIC_OPEN'), `${docId} must expose PUBLIC_OPEN edition badge`);
}

// Explicit refusal of silent CUBE-CA-001 fallback on invalid or mismatched case scope
const badCaseDoc = APP.renderDocView('TILE-DOC-01', 'UNKNOWN-CASE');
assert.ok(badCaseDoc.includes('data-ca-scope-error="unknown_case"'), 'Unknown caseId refuses silent fallback');
assert.ok(!badCaseDoc.includes('Hencely v. Fluor'), 'Unknown caseId must not render SpaceX fallback excerpt');
const mismatchedDoc = APP.renderDocView('TILE-DOC-01', 'CUBE-CA-002');
assert.ok(mismatchedDoc.includes('data-ca-scope-error="inapplicable_case"'), 'Inapplicable caseId refused cleanly');
assert.ok(!mismatchedDoc.includes('Hencely v. Fluor'), 'CUBE-CA-002 must never silently load SpaceX doc body');

// Docs <-> Videos mode, authoritative empty video state, guest consent, React handoff & superseded Read source
const emptyVideoDoc = APP.renderDocView('TILE-DOC-01', 'CUBE-CA-001', { mode: 'videos', guestConsent: true, reactions: [] });
assert.ok(emptyVideoDoc.includes('data-ca-video-empty="true"'), 'Authoritative empty video state shown');
const unconsentedVideoDoc = APP.renderDocView('TILE-DOC-01', 'CUBE-CA-001', {
  mode: 'videos',
  guestConsent: false,
  reactions: [{ reaction_id: 'r1', case_id: 'CUBE-CA-001', doc_id: 'TILE-DOC-01', video_id: 'abc', privacy_status: 'unlisted', status: 'approved', audience: 'PUBLIC_APPROVED' }]
});
assert.ok(unconsentedVideoDoc.includes('data-ca-consent-required="true"'), 'Guest consent gate enforced before displaying reactions');
const consentedVideoDoc = APP.renderDocView('TILE-DOC-01', 'CUBE-CA-001', {
  mode: 'videos',
  guestConsent: true,
  reactions: [{ reaction_id: 'r1', case_id: 'CUBE-CA-001', doc_id: 'TILE-DOC-01', edition_revision: 'sha256:old', section_anchor: 'sec-1-ca001-fit', video_id: 'abc', privacy_status: 'unlisted', status: 'approved', audience: 'PUBLIC_APPROVED', title: 'Scoped Review' }]
});
assert.ok(consentedVideoDoc.includes('data-ca-read-source="true"'), 'Consented reaction displays Read source link');
const supersededDoc = APP.renderDocView('TILE-DOC-01', 'CUBE-CA-001', { requestedRev: 'sha256:old', sectionAnchor: 'sec-1-ca001-fit' });
assert.ok(supersededDoc.includes('data-ca-superseded-warning="true"'), 'Read source surfaces superseded edition warning on stale rev');
assert.ok(APP.renderLanding('/member/').includes('/member/?foundup=classaction'), 'Landing links to Fractal Mall');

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

// 5b. Red Dog Analysis, FAM Compute reserve/debit/release, and Non-Binding Coalition Endorsement
const rdOutage = runner.submitFixture('reddog_analyze', 'CUBE-CA-001', 'rd1', true);
assert.equal(rdOutage.ok, false);
assert.equal(rdOutage.retryable, true);
const rdOk = runner.submitFixture('reddog_analyze', 'CUBE-CA-001', 'rd1', false);
assert.equal(rdOk.ok, true);
const compFail = runner.submitFixture('assign_compute', 20, 'c1', true);
assert.equal(compFail.ok, false);
assert.equal(runner.getComputeBalance(), 120);
const compOk = runner.submitFixture('assign_compute', 20, 'c2', false);
assert.equal(compOk.ok, true);
assert.equal(runner.getComputeBalance(), 100);
const endorseOk = runner.submitFixture('attorney_endorse', { caseId: 'CUBE-CA-002', counselLabel: 'Candidate Firm' }, 'actor1', false);
assert.equal(endorseOk.ok, true);
assert.equal(endorseOk.nonBinding, true);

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

