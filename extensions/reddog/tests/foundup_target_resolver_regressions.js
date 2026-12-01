'use strict';

const assert = require('assert');
const fs = require('fs');
const path = require('path');

function brandedFixture(writeFixture, fixtureEntity) {
  const entity = fixtureEntity('alpha_brand', 'Alpha Project', 'ALPHA', 'alpha_brand');
  entity.brand_context_path = entity.module_path + '/brand_context.json';
  const repo = writeFixture([entity]);
  const child = {
    foundup_id: 'harbor_me', canonical_brand: 'HARBOR.me', relationship: 'movement',
    aliases: ['Harbor', 'HARBOR.me', '雪'], public_urls: ['https://harbor.example/'], rules: ['Brand only.']
  };
  const context = {
    schema_version: '1.0.0', foundup_id: entity.foundup_id, canonical_brand: 'Alpha.example',
    aliases: ['Alpha'], public_urls: [], default_locale: 'ja', rules: [], child_foundups: [child],
    authority_boundary: 'BRANDING_ONLY_NO_EXECUTION_AUTHORITY'
  };
  const save = () => fs.writeFileSync(path.join(repo, entity.brand_context_path), JSON.stringify(context));
  save();
  return { repo, entity, context, save };
}

function assertPrivateNotRead(grounding, writeFixture, fixtureEntity, authority, relative) {
  const fixture = brandedFixture(writeFixture, fixtureEntity);
  const originalPath = path.join(fixture.repo, fixture.entity.brand_context_path);
  fixture.entity.brand_context_path = relative;
  fs.writeFileSync(path.join(fixture.repo, grounding.REGISTRY_PATH), JSON.stringify({
    schema_version: '1.0.0', last_updated: '2026-08-02T00:00:00Z', entities: [fixture.entity]
  }));
  if (!relative.includes('..') && relative) {
    fs.mkdirSync(path.dirname(path.join(fixture.repo, relative)), { recursive: true });
    fs.copyFileSync(originalPath, path.join(fixture.repo, relative));
  }
  const options = authority(fixture.repo);
  let read = false;
  const original = fs.readFileSync;
  fs.readFileSync = function (file, ...args) {
    if (path.resolve(String(file)) === path.resolve(fixture.repo, relative)) { read = true; throw new Error('synthetic_private_read'); }
    return original.call(fs, file, ...args);
  };
  try { assert.strictEqual(grounding.resolveFoundupWorkGrounding(fixture.repo, 'work on Harbor FoundUp', options).passed, false); }
  finally { fs.readFileSync = original; }
  assert.strictEqual(read, false, relative);
}

function runBrandContextEvidenceChecks(ctx) {
  const { grounding, writeFixture, fixtureEntity, authority } = ctx;
  const brand = brandedFixture(writeFixture, fixtureEntity);
  for (const reference of ['HARBOR.me', 'Harbor', '雪']) {
    const receipt = grounding.resolveFoundupWorkGrounding(brand.repo, 'work on ' + reference + ' FoundUp', authority(brand.repo));
    assert.strictEqual(receipt.passed, true, JSON.stringify(receipt));
    assert.strictEqual(receipt.foundup_id, 'alpha_brand');
    assert.strictEqual(receipt.brand_foundup_id, 'harbor_me');
    assert.strictEqual(receipt.canonical_brand, 'HARBOR.me');
    assert.strictEqual(receipt.brand_context_path, brand.entity.brand_context_path);
    assert(receipt.evidence_targets.includes(grounding.BRAND_CONTEXT_SCHEMA_PATH));
    assert(receipt.evidence_targets.includes(brand.entity.brand_context_path));
    assert.deepStrictEqual(receipt.safe_mutation_surfaces, ['modules/foundups/alpha_brand/**']);
    assert.strictEqual(receipt.grants_authority, false);
  }
  const brandAuthority = authority(brand.repo);
  for (const relative of [brand.entity.brand_context_path, grounding.BRAND_CONTEXT_SCHEMA_PATH]) {
    const dirty = Object.assign({}, brandAuthority, { dirty_paths: [relative] });
    assert(grounding.resolveFoundupWorkGrounding(brand.repo, 'work on Harbor FoundUp', dirty)
      .rejection_reasons.includes('foundup_brand_context_evidence_dirty'));
    const missing = Object.assign({}, brandAuthority, { tracked_paths: brandAuthority.tracked_paths.filter((p) => p !== relative) });
    assert(grounding.resolveFoundupWorkGrounding(brand.repo, 'work on Harbor FoundUp', missing)
      .rejection_reasons.includes('foundup_brand_context_evidence_missing'));
  }
  const brandReceipt = grounding.resolveFoundupWorkGrounding(brand.repo, 'work on Harbor FoundUp', brandAuthority);
  brand.context.rules.push('Changed public context.'); brand.save();
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(brand.repo, brandReceipt, brandAuthority), false);
}

function runBrandContextTests(ctx) {
  const { grounding, writeFixture, fixtureEntity, authority, sourceRoot } = ctx;
  runBrandContextEvidenceChecks(ctx);
  for (const mode of ['duplicate', 'alias', 'two-references', 'root-alias']) {
    const fixture = brandedFixture(writeFixture, fixtureEntity);
    const child = Object.assign({}, fixture.context.child_foundups[0]);
    if (mode !== 'duplicate') child.foundup_id = 'second_child';
    if (mode === 'two-references') { child.canonical_brand = 'Other'; child.aliases = ['Other']; }
    if (mode === 'root-alias') { child.canonical_brand = 'Other'; child.aliases = ['Alpha Project']; }
    fixture.context.child_foundups.push(child); fixture.save();
    const prompt = mode === 'two-references' ? 'work on Harbor FoundUp and Other FoundUp' : 'work on Harbor FoundUp';
    assert.strictEqual(grounding.resolveFoundupWorkGrounding(fixture.repo, prompt, authority(fixture.repo)).passed, false, mode);
  }
  for (const relative of ['secrets/context.json', '.netrc', 'modules/private_key.json', '../escape.json', '']) {
    assertPrivateNotRead(grounding, writeFixture, fixtureEntity, authority, relative);
  }
  const brandHelper = require('../foundup_brand_context');
  const linked = brandedFixture(writeFixture, fixtureEntity);
  fs.symlinkSync(path.join(linked.repo, linked.entity.module_path), path.join(linked.repo, 'public-link'), process.platform === 'win32' ? 'junction' : 'dir');
  assert.strictEqual(brandHelper.realFile(linked.repo, 'public-link/brand_context.json'), null);
  fs.linkSync(path.join(linked.repo, linked.entity.brand_context_path), path.join(linked.repo, 'hardlink.json'));
  assert.strictEqual(brandHelper.realFile(linked.repo, 'hardlink.json'), null);
  const brandSource = fs.readFileSync(path.join(sourceRoot, 'extensions/reddog/foundup_brand_context.js'), 'utf8');
  assert(brandSource.split(/\r?\n/).length <= 200);
  assert(!/child_process|\bexec(?:File|Sync)?\b|\bspawn(?:Sync)?\b|\bsubprocess\b/.test(brandSource));
}

function runLiveCompleteTargetTests(ctx) {
  const { grounding, root, rootAuthority } = ctx;
  for (const prompt of [
    'work on Identity Shield FoundUp', 'work on identity_shield foundup',
    'work on identity-shield foundup', 'work on FoundUp Identity Shield', 'work on Shield Pro FoundUp',
    'work on Progressive Execution Agent FoundUp', 'work on progressive_execution_agent foundup'
  ]) {
    const res = grounding.resolveFoundupWorkGrounding(root, prompt, rootAuthority);
    assert.strictEqual(res.passed, true, prompt);
    assert.strictEqual(res.applied, false, 'suffix/partial prompt must remain unresolved: ' + prompt);
    assert.strictEqual(res.requires_wsp109_resolution, true, prompt);
  }
  const shieldDet = grounding.resolveFoundupWorkGrounding(root, 'work on the Shield FoundUp', rootAuthority);
  assert.strictEqual(shieldDet.foundup_id, 'shield');
  assert.strictEqual(shieldDet.matched_target_phrase, 'shield');
  const huang = grounding.resolveFoundupWorkGrounding(root, 'work on The Huang Affair FoundUp', rootAuthority);
  assert.strictEqual(huang.foundup_id, 'the_affair');
  assert.strictEqual(huang.matched_target_phrase, 'the huang affair');
}

function runCompoundFixtureTests(ctx) {
  const { grounding, writeFixture, fixtureEntity, authority } = ctx;
  const compoundRepo = writeFixture([
    fixtureEntity('shield', 'Shield', 'SHD', 'shield'),
    fixtureEntity('identity_shield', 'Identity Shield', 'ISH', 'identity_shield')
  ]);
  const compoundAuth = authority(compoundRepo);
  assert.strictEqual(grounding.resolveFoundupWorkGrounding(compoundRepo, 'work on Identity Shield FoundUp', compoundAuth).foundup_id, 'identity_shield');
  assert.strictEqual(grounding.resolveFoundupWorkGrounding(compoundRepo, 'work on identity_shield foundup', compoundAuth).foundup_id, 'identity_shield');
  assert.strictEqual(grounding.resolveFoundupWorkGrounding(compoundRepo, 'work on FoundUp Identity Shield', compoundAuth).foundup_id, 'identity_shield');
  assert.strictEqual(grounding.resolveFoundupWorkGrounding(compoundRepo, 'work on Shield FoundUp', compoundAuth).foundup_id, 'shield');
  assert.strictEqual(grounding.resolveFoundupWorkGrounding(compoundRepo, 'work on identity_shield_v2 foundup', compoundAuth).applied, false);
  const ambig = grounding.resolveFoundupWorkGrounding(compoundRepo, 'work on Shield FoundUp and Identity Shield FoundUp', compoundAuth);
  assert.strictEqual(ambig.passed, false);
  assert(ambig.rejection_reasons.includes('foundup_reference_ambiguous'));
}

function runVerificationTests(ctx) {
  const { grounding, root, rootAuthority, writeFixture, fixtureEntity, authority } = ctx;
  const tierRepo = writeFixture([
    fixtureEntity('alpha_core', 'Alpha Core', 'ALC', 'alpha_core'),
    fixtureEntity('beta_core', 'alpha_core', 'BTC', 'beta_core')
  ]);
  assert.strictEqual(
    grounding.resolveFoundupWorkGrounding(tierRepo, 'work on alpha_core foundup', authority(tierRepo)).foundup_id,
    'alpha_core', 'exact_id tier must take precedence over declared_alias tier'
  );
  const conflictRepo = writeFixture([
    fixtureEntity('gamma_one', 'Shared Alias', 'GMA', 'gamma_one'),
    fixtureEntity('gamma_two', 'Shared Alias', 'GMB', 'gamma_two')
  ]);
  const conflict = grounding.resolveFoundupWorkGrounding(conflictRepo, 'work on Shared Alias FoundUp', authority(conflictRepo));
  assert.strictEqual(conflict.passed, false);
  assert(conflict.rejection_reasons.includes('foundup_reference_ambiguous'));
  const shieldDirect = grounding.resolveFoundupWorkGrounding(root, 'work on Shield FoundUp', rootAuthority);
  assert.strictEqual(shieldDirect.foundup_id, 'shield');
  assert.strictEqual(shieldDirect.matched_target_phrase, 'shield');
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(root, shieldDirect, rootAuthority), true);
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(root, shieldDirect, rootAuthority, 'work on Shield FoundUp'), true);
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(root, shieldDirect, rootAuthority, 'work on the Shield FoundUp'), true);
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(root, shieldDirect, rootAuthority, 'work on Identity Shield FoundUp'), false);
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(root, shieldDirect, Object.assign({}, rootAuthority, { task_text: 'work on Identity Shield FoundUp' })), false);
  assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(root, Object.assign({}, shieldDirect, { matched_target_phrase: 'identity_shield' }), rootAuthority), false);
}

function runPartialMarkdownManifestTests(ctx) {
  const { grounding, writeFixture, fixtureEntity, authority, sourceRoot } = ctx;
  const affairDraftPath = 'modules/foundups/media/the_affair/FOUNDUP_MANIFEST_DRAFT.md';
  const entity = Object.assign(fixtureEntity('the_affair', 'The Huang Affair', null, 'media/the_affair'), {
    entity_type: 'skeleton_candidate', token_status: 'TOKEN_DEFERRED', manifest_status: 'partial', manifest_path: affairDraftPath
  });
  const repo = writeFixture([entity]);
  fs.writeFileSync(path.join(repo, affairDraftPath), fs.readFileSync(path.join(sourceRoot, affairDraftPath)));
  const cleanAuth = authority(repo);
  for (const prompt of ['work on The Huang Affair FoundUp', 'work on the_affair foundup']) {
    const receipt = grounding.resolveFoundupWorkGrounding(repo, prompt, cleanAuth);
    assert.strictEqual(receipt.passed, true, prompt);
    assert.strictEqual(receipt.applied, true, prompt);
    assert.strictEqual(receipt.foundup_id, 'the_affair');
    assert.strictEqual(receipt.manifest_path, null);
    assert.deepStrictEqual(receipt.safe_mutation_surfaces, []);
    assert.strictEqual(receipt.grants_authority, false);
    assert(receipt.evidence_targets.includes(affairDraftPath));
    assert.strictEqual(grounding.verifyFoundupWorkGroundingReceipt(repo, receipt, cleanAuth), true);
  }
  const dirtyAuth = Object.assign({}, cleanAuth, { dirty_paths: [affairDraftPath] });
  assert(grounding.resolveFoundupWorkGrounding(repo, 'work on The Huang Affair FoundUp', dirtyAuth)
    .rejection_reasons.includes('foundup_manifest_evidence_dirty'));
  const strictRepo = writeFixture([Object.assign({}, entity, { manifest_status: 'exists' })]);
  fs.writeFileSync(path.join(strictRepo, affairDraftPath), fs.readFileSync(path.join(sourceRoot, affairDraftPath)));
  assert.strictEqual(grounding.resolveFoundupWorkGrounding(strictRepo, 'work on The Huang Affair FoundUp', authority(strictRepo)).passed, false);
}

function run(ctx) {
  runBrandContextTests(ctx);
  runLiveCompleteTargetTests(ctx);
  runCompoundFixtureTests(ctx);
  runVerificationTests(ctx);
  runPartialMarkdownManifestTests(ctx);
}

module.exports = { run };
