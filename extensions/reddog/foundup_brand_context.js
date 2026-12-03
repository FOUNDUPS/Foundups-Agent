'use strict';

const fs = require('fs');
const path = require('path');
const { isTargetReadPathDenied } = require('./target_read_path_policy');
const files = require('./backend_compatibility_filesystem');
const targetPhrase = require('./foundup_target_phrase');
const { validateJsonSchema } = require('./json_schema_subset_validator');

const BRAND_CONTEXT_SCHEMA_PATH = 'modules/foundups/brand_context.schema.json';

function normalized(value) {
  return targetPhrase.normalizedReference(value);
}

function realFile(repoRoot, relative) {
  if (typeof relative !== 'string' || isTargetReadPathDenied(relative)) return null;
  const deps = files.dependencies();
  const root = files.safeRoot(repoRoot, deps);
  if (root.reason) return null;
  const result = files.containedRegularFile(root, relative, deps);
  if (!result.ok || fs.lstatSync(result.candidate).nlink !== 1) return null;
  const resolved = path.relative(root.canonicalRoot, fs.realpathSync(result.candidate)).replace(/\\/g, '/');
  return isTargetReadPathDenied(resolved) ? null : result.candidate;
}

function loadBrandContext(repoRoot, authority, entity) {
  const declared = entity && entity.brand_context_path;
  if (declared == null) return null;
  if (typeof declared !== 'string' || isTargetReadPathDenied(declared)) {
    throw new Error('foundup_brand_context_path_invalid');
  }
  const relative = declared.replace(/\\/g, '/');
  if (!authority || !authority.tracked.has(relative) || !authority.tracked.has(BRAND_CONTEXT_SCHEMA_PATH)) {
    throw new Error('foundup_brand_context_evidence_missing');
  }
  if (authority.dirty.has(relative) || authority.dirty.has(BRAND_CONTEXT_SCHEMA_PATH)) {
    throw new Error('foundup_brand_context_evidence_dirty');
  }
  const contextFile = realFile(repoRoot, relative);
  const schemaFile = realFile(repoRoot, BRAND_CONTEXT_SCHEMA_PATH);
  if (!contextFile || !schemaFile) throw new Error('foundup_brand_context_evidence_missing');
  const context = JSON.parse(fs.readFileSync(contextFile, 'utf8'));
  const schema = JSON.parse(fs.readFileSync(schemaFile, 'utf8'));
  if (validateJsonSchema(context, schema).length) throw new Error('foundup_brand_context_schema_invalid');
  if (context.foundup_id !== entity.foundup_id) throw new Error('foundup_brand_context_identity_mismatch');
  const state = { path: relative, schema_path: BRAND_CONTEXT_SCHEMA_PATH, context };
  brandAliasRecords(state);
  return state;
}

function makeRecord(value, tier, brandFoundupId, canonicalBrand) {
  return {
    reference: normalized(value),
    exact: targetPhrase.exactKey(value),
    tier,
    brand_foundup_id: brandFoundupId,
    canonical_brand: canonicalBrand
  };
}

function brandAliasRecords(state) {
  if (!state || !state.context) return [];
  const context = state.context;
  const records = [];
  const identities = new Set();
  const aliases = new Map();
  for (const brand of [context, ...(context.child_foundups || [])]) {
    if (identities.has(brand.foundup_id)) throw new Error('foundup_brand_identity_ambiguous');
    identities.add(brand.foundup_id);
    const idRecord = makeRecord(brand.foundup_id, 1, brand.foundup_id, brand.canonical_brand);
    if (!idRecord.reference || !idRecord.exact) throw new Error('foundup_brand_alias_invalid');
    if (aliases.has(idRecord.reference) && aliases.get(idRecord.reference) !== brand.foundup_id) {
      throw new Error('foundup_brand_alias_ambiguous');
    }
    aliases.set(idRecord.reference, brand.foundup_id);
    records.push(idRecord);
    for (const value of [brand.canonical_brand, ...(brand.aliases || [])]) {
      const record = makeRecord(value, 2, brand.foundup_id, brand.canonical_brand);
      if (!record.reference || !record.exact) throw new Error('foundup_brand_alias_invalid');
      if (aliases.has(record.reference)) {
        if (aliases.get(record.reference) !== brand.foundup_id) throw new Error('foundup_brand_alias_ambiguous');
        continue;
      }
      aliases.set(record.reference, brand.foundup_id);
      records.push(record);
    }
  }
  return records;
}

function entityCandidateRecords(repoRoot, authority, registry) {
  const entries = [];
  for (const entity of registry.entities) {
    const state = loadBrandContext(repoRoot, authority, entity);
    const canonical = state ? state.context.canonical_brand : entity.display_name;
    const moduleBase = path.posix.basename(String(entity.module_path || '').replace(/\\/g, '/'));
    const records = brandAliasRecords(state);
    const addRecord = (value, tier) => {
      const record = makeRecord(value, tier, entity.foundup_id, canonical);
      if (record.reference.length < 2) return;
      if (records.some((item) => item.reference === record.reference && item.brand_foundup_id !== entity.foundup_id)) {
        throw new Error('foundup_brand_alias_ambiguous');
      }
      if (!records.some((item) => item.tier === tier && item.exact === record.exact && item.reference === record.reference)) {
        records.push(record);
      }
    };
    addRecord(entity.foundup_id, 1);
    for (const alias of [entity.display_name, entity.token_symbol, entity.public_discovery_alias, moduleBase]) {
      addRecord(alias, 2);
    }
    for (const record of records) entries.push(Object.assign({ entity, brand_state: state }, record));
  }
  return entries;
}

function recordMatchesTarget(entry, exactValue, spacedValue) {
  if (!exactValue && !spacedValue) return false;
  if (entry.tier === 1) return exactValue === entry.exact;
  return exactValue === entry.exact || spacedValue === entry.reference;
}

function selectForTarget(entries, target) {
  for (const [exactValue, spacedValue] of [
    [target.exact, target.spaced],
    [target.strippedExact, target.strippedSpaced]
  ]) {
    const hits = entries.filter((entry) => recordMatchesTarget(entry, exactValue, spacedValue));
    if (!hits.length) continue;
    const bestTier = Math.min(...hits.map((entry) => entry.tier));
    const winners = new Map();
    for (const entry of hits) {
      if (entry.tier !== bestTier) continue;
      const key = entry.entity.foundup_id + ':' + entry.brand_foundup_id;
      if (!winners.has(key)) winners.set(key, Object.assign({}, entry, { matched_target_phrase: exactValue }));
    }
    if (winners.size > 1) throw new Error('foundup_reference_ambiguous');
    return winners.values().next().value || null;
  }
  return null;
}

function selectEntity(repoRoot, authority, registry, taskText) {
  const entries = entityCandidateRecords(repoRoot, authority, registry);
  const targets = targetPhrase.extractTargetPhrases(taskText);
  const matches = new Map();
  for (const target of targets) {
    const selected = selectForTarget(entries, target);
    if (!selected) continue;
    const key = selected.entity.foundup_id + ':' + selected.brand_foundup_id;
    if (!matches.has(key)) matches.set(key, selected);
  }
  if (matches.size > 1) throw new Error('foundup_reference_ambiguous');
  return matches.values().next().value || null;
}

module.exports = { BRAND_CONTEXT_SCHEMA_PATH, brandAliasRecords, loadBrandContext, realFile, selectEntity };
