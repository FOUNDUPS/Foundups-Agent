/** Actual stage/field scope functions and public HUD getter. No browser or backend. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const member = dirname(dirname(fileURLToPath(import.meta.url)));
const fieldSource = readFileSync(join(member, 'js/mall-tile-field.js'), 'utf8');
const playerSource = readFileSync(join(member, 'js/mall-video-player.js'), 'utf8');
const projectionSource = readFileSync(join(member, 'js/mall-video-projection.js'), 'utf8');
const copy = value => JSON.parse(JSON.stringify(value));
const revision = 'a'.repeat(40);
let checks = 0;
function check(name, fn) { fn(); checks++; console.log('PASS ' + name); }
function actualFunction(source, name) {
  const match = new RegExp('^  (?:async )?function ' + name + '\\(', 'm').exec(source);
  assert.ok(match, name + ' remains owned by the actual source');
  const rest = source.slice(match.index + match[0].length);
  const next = /^  (?:async )?function \w+\(/m.exec(rest);
  return source.slice(match.index, next ? match.index + match[0].length + next.index : undefined);
}
function publicDocument(foundupId, id, rev = revision) {
  return { public_doc: { doc_id: id, foundup_id: foundupId, pinned_revision: rev,
    source_path: 'README.md', canonical_github_url: 'https://github.com/FOUNDUPS/Foundups-Agent/blob/' + rev + '/README.md',
    approval_status: foundupId === 'mall' ? 'SHELL_ALLOWLIST_APPROVED_PUBLIC_GITHUB' : 'MANIFEST_APPROVED_PUBLIC_GITHUB',
    ...(foundupId === 'mall' ? { scope_kind: 'mall_shell' } : {}),
    read_only: true, executable_from_reader: false, sections: [{ section_id: 'fixture', heading: 'Synthetic', body: 'Harmless test text.' }] } };
}
function runtime() {
  const records = [{ foundup_id: 'classaction', canonical_foundup_id: 'classaction' },
    { foundup_id: 'hpc', canonical_foundup_id: 'hpc' }, { foundup_id: 'undaodu', canonical_foundup_id: null }];
  let reads = 0, registeredCreator = false;
  const context = createContext({ URL, rootCanvasActive: false, fixedVideoField: false,
    expandedFoundUp: null, mallCatalog: records, fullCatalog: records, fractalGraph: null, fractalTiles: {},
    navigationStack: [], activeLeafTileId: null, currentFocusTileId: 'root', fractalRootTileId: 'root',
    currentQueue: [], currentIndex: 0, currentFoundUpId: null, currentEntryIdentity: undefined,
    selectionScopeContext: null, contentView: 'tv', chatContext: null,
    scopedPlayer: false, returnTile: null, returnScroll: null, onClose: null, onSelectChange: null,
    onQueueEnd: null, onPinchReturn: null, onReturnToMall: null, onResumeFromMall: null,
    getCanvasLeaf: null, scopedQueueQuery: '', railQuery: null, filteredIndices: null, matchesQuery: null,
    memberQueueDock: null, queueSearch: { value: '' }, container: { classList: { toggle() {} } },
    updateVideoCaption() {}, renderRail() {}, updateRailSelection() {}, syncTopBarButtons() {},
    document: { documentElement: { dataset: { mallVideoScope: 'mall' } } }, window: {} });
  context.window.mallVideoProjection = { getRegisteredScope: id => id === 'hpc' || (id === 'undaodu' && registeredCreator)
    ? { id, canonicalDestination: true } : null };
  runInContext(['activeContentFoundUpId', 'getContentScopeContext', 'containmentContentOwner', 'canonicalFoundUpId']
    .map(name => actualFunction(fieldSource, name)).join('\n'), context, { timeout: 1000 });
  context.window.mallTileField = { getLoadedCatalog: () => records,
    getContentScopeContext: () => { reads++; return runInContext('getContentScopeContext()', context, { timeout: 1000 }); } };
  runInContext(['isPublicDocItem', 'normalizeSelectionContext', 'selectionContextForOpen', 'roomContext',
    'captureSelectionOwner', 'restoreSelectionOwner'].map(name => actualFunction(playerSource, name)).join('\n'), context, { timeout: 1000 });
  const getter = /getContentContext:\s*(function\s*\(\)\s*\{\s*return roomContext\(\);\s*\})/.exec(playerSource);
  assert.ok(getter, 'The public getter delegates to the actual stage scope owner');
  runInContext('var actualPlayer = {getContentContext:' + getter[1] + '};', context, { timeout: 1000 });
  const hudStatement = /const scope = player\?\.getContentContext\?\.\(\) \|\| window\.mallTileField\?\.getContentScopeContext\?\.\(\) \|\| \{[\s\S]*?\n\s*\};/.exec(projectionSource);
  assert.ok(hudStatement, 'HUD source selection exists');
  return { context, reads: () => reads,
    registerCreator: () => { registeredCreator = true; },
    field(index) { context.fractalGraph = null; context.expandedFoundUp = index; },
    activate(id, item) {
      context.item = item; context.id = id;
      runInContext('selectionScopeContext=selectionContextForOpen(id,item);currentQueue=[item];currentIndex=0;currentFoundUpId=id;contentView="tv";', context, { timeout: 1000 });
    },
    hud(active = true) {
      context.player = active ? context.actualPlayer : null;
      return copy(runInContext('(function(){' + hudStatement[0] + 'return scope;})()', context, { timeout: 1000 }));
    },
    stage: () => copy(runInContext('roomContext()', context, { timeout: 1000 })),
    capture: () => runInContext('captureSelectionOwner()', context, { timeout: 1000 }),
    restore(owner) { context.owner = owner; runInContext('restoreSelectionOwner(owner)', context, { timeout: 1000 }); }
  };
}

check('root Mall HUD keeps level zero', () => {
  const h = runtime(); assert.deepEqual(h.hud(false), { foundupId: 'mall', tileId: 'mall', level: 0 });
});
check('root document HUD identifies its stage leaf at level one and exact revision', () => {
  const h = runtime(); h.activate('mall', publicDocument('mall', 'synthetic-root-document'));
  assert.deepEqual(h.hud(), { foundupId: 'mall', tileId: 'synthetic-root-document', level: 1, sourceRevision: revision });
});
check('ClassAction FoundUp HUD keeps level one', () => {
  const h = runtime(); h.field(0); assert.deepEqual(h.hud(false), { foundupId: 'classaction', tileId: 'classaction', level: 1 });
});
check('ClassAction document HUD identifies its stage leaf at level two', () => {
  const h = runtime(); h.field(0); h.activate('classaction', publicDocument('classaction', 'synthetic-ca-document'));
  assert.deepEqual(h.hud(), { foundupId: 'classaction', tileId: 'synthetic-ca-document', level: 2, sourceRevision: revision });
});
function nested(h) {
  h.context.fractalGraph = { loaded: true };
  h.context.fractalTiles = { hpc: { metadata: { foundup_id: 'hpc' } }, module: { parent_tile_id: 'hpc' },
    leaf: { parent_tile_id: 'module', metadata: { source_inspection: { source_revision: revision } } } };
  h.context.currentFocusTileId = 'module'; h.context.activeLeafTileId = 'leaf';
  h.context.navigationStack = [{ tileId: 'root' }, { tileId: 'hpc' }, { tileId: 'module' }];
}
check('nested graph HUD without an active stage preserves containment level and revision', () => {
  const h = runtime(); nested(h);
  assert.deepEqual(h.hud(false), { foundupId: 'hpc', tileId: 'leaf', level: 3, sourceRevision: revision });
});
check('same nested graph HUD with active stage preserves exact level three context', () => {
  const h = runtime(); nested(h); h.activate('hpc', { entity_id: 'leaf', video_id: 'synthetic-clip' });
  assert.deepEqual(h.hud(), { foundupId: 'hpc', tileId: 'leaf', level: 3, sourceRevision: revision });
});
check('captured media and workspace owners survive three return cycles without reading another field', () => {
  const h = runtime(); nested(h); h.activate('hpc', { entity_id: 'leaf', video_id: 'synthetic-clip' });
  const media = h.capture(), expectedMedia = h.stage();
  h.field(0); h.activate('classaction', publicDocument('classaction', 'synthetic-ca-document'));
  const workspace = h.capture(), expectedWorkspace = h.stage();
  h.field(null); const reads = h.reads();
  for (let n = 0; n < 3; n++) {
    h.restore(media); assert.deepEqual(h.hud(), expectedMedia);
    h.restore(workspace); assert.deepEqual(h.hud(), expectedWorkspace);
  }
  assert.equal(h.reads(), reads, 'An active stage must not borrow live field authority');
});
check('canonical-null creator lanes remain Mall scoped even with a conflicting registration flag', () => {
  const h = runtime(); h.field(2); h.registerCreator(); h.activate('undaodu', { video_id: 'synthetic-creator-clip' });
  assert.deepEqual(h.hud(), { foundupId: 'mall', tileId: 'synthetic-creator-clip', level: 2 });
});
check('legacy catalog without a canonical field preserves explicit registered HPC identity', () => {
  const h = runtime(); h.field(1); delete h.context.fullCatalog[1].canonical_foundup_id;
  h.activate('hpc', { video_id: 'synthetic-legacy-clip' });
  assert.deepEqual(h.hud(), { foundupId: 'hpc', tileId: 'synthetic-legacy-clip', level: 2 });
});
check('queue selection updates its document ID and pinned revision within the captured owner', () => {
  const h = runtime(); h.field(0); h.activate('classaction', publicDocument('classaction', 'first-document'));
  h.context.currentQueue = [publicDocument('classaction', 'first-document'), publicDocument('classaction', 'second-document', 'b'.repeat(40))];
  h.context.currentIndex = 1;
  assert.deepEqual(h.hud(), { foundupId: 'classaction', tileId: 'second-document', level: 2, sourceRevision: 'b'.repeat(40) });
  h.context.currentQueue = [publicDocument('hpc', 'wrong-owner-document')]; h.context.currentIndex = 0;
  assert.equal(h.stage(), null, 'A different document tenant cannot replace the captured owner');
});
check('context values are isolated and malformed authority or getters fail closed', () => {
  const h = runtime(); h.field(0); h.activate('classaction', publicDocument('classaction', 'synthetic-ca-document'));
  const before = h.stage(); const returned = h.context.actualPlayer.getContentContext();
  assert.equal(Object.isFrozen(returned), true); assert.deepEqual(h.stage(), before);
  h.context.invalid = { ...before, role: 'team' };
  assert.equal(runInContext('roomContext(invalid)', h.context, { timeout: 1000 }), null);
  let invoked = false; const invalid = { ...before }; Object.defineProperty(invalid, 'level', { get() { invoked = true; return 2; } });
  h.context.invalid = invalid;
  assert.equal(runInContext('roomContext(invalid)', h.context, { timeout: 1000 }), null); assert.equal(invoked, false);
});

function cachedCanvasRuntime(retained) {
  const item = publicDocument('classaction', 'cached-readme');
  const cached = { state: { foundupId: 'classaction', docId: 'cached-readme', sectionId: 'fixture', scrollTop: 120 }, node: { cached: true } };
  const status = retained
    ? { provider: 'youtube', state: 'paused', videoId: 'retained-hpc-clip', mode: 'floating', tucked: false }
    : { provider: 'public-doc', state: 'reading', videoId: 'stale-document', mode: 'floating', tucked: false };
  const media = retained ? { video: { video_id: 'retained-hpc-clip' } } : null;
  const provider = retained ? { getCurrentTime: () => 47.125 } : null;
  const mounted = [];
  let factoryCalls = 0;
  const context = createContext({ currentFoundUpId: 'classaction', currentQueue: [item], currentIndex: 0,
    playbackStatus: status, retainedMedia: media, ytPlayer: provider,
    contentView: 'canvas', tucked: false, queueHalted: false, failedQueueIndices: new Set(),
    renderGeneration: 2, docCanvasState: { docId: 'stale-document' },
    documentCanvases: new Map([['classaction|cached-readme|' + revision, cached]]),
    canvasPane: { replaceChildren: node => mounted.push(node) },
    document: { createElement() { factoryCalls++; throw Error('A cached read must not enter the DOM factory'); } },
    stage: { querySelector: () => null }, container: { classList: { contains: () => false } },
    currentModeName: () => 'wikitube' });
  runInContext(actualFunction(playerSource, 'createPublicDocCanvas') + '\n' +
    actualFunction(playerSource, 'getPlaybackSnapshot'), context, { timeout: 1000 });
  return { context, status, media, provider, cached, mounted, factoryCalls: () => factoryCalls,
    read() { context.item = item; runInContext('createPublicDocCanvas(item)', context, { timeout: 1000 }); },
    snapshot: () => copy(runInContext('getPlaybackSnapshot()', context, { timeout: 1000 })) };
}

check('cached standalone document refreshes legacy identity without reporting a media video', () => {
  const h = cachedCanvasRuntime(false);
  assert.equal(h.snapshot().videoId, 'stale-document');
  h.read();
  const after = h.snapshot();
  assert.equal(after.provider, 'public-doc'); assert.equal(after.state, 'reading');
  assert.equal(after.videoId, 'cached-readme'); assert.equal(after.mediaVideoId, null);
  assert.equal(after.positionSeconds, null);
  assert.notEqual(h.context.playbackStatus, h.status);
  assert.equal(h.context.docCanvasState, h.cached.state);
  assert.deepEqual(h.mounted, [h.cached.node]); assert.equal(h.factoryCalls(), 0);
});

check('cached document leaves the retained provider status object, identity and time untouched', () => {
  const h = cachedCanvasRuntime(true), before = h.snapshot(), originalStatus = copy(h.status);
  h.read();
  assert.equal(h.context.playbackStatus, h.status);
  assert.deepEqual(copy(h.status), originalStatus);
  assert.equal(h.context.retainedMedia, h.media); assert.equal(h.context.ytPlayer, h.provider);
  assert.deepEqual(h.snapshot(), before);
  assert.equal(before.provider, 'youtube'); assert.equal(before.videoId, 'retained-hpc-clip');
  assert.equal(before.mediaVideoId, 'retained-hpc-clip'); assert.equal(before.positionSeconds, 47.125);
  assert.equal(h.context.docCanvasState, h.cached.state);
  assert.deepEqual(h.mounted, [h.cached.node]); assert.equal(h.factoryCalls(), 0);
});
console.log(JSON.stringify({ checks, mode: 'ACTUAL_PURE_FUNCTIONS_AND_HUD_GETTER', media_ui_cycles: 'NOT_EXECUTED', live_backend: 'NOT_USED', network: false }));
