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

function cachedPresentationRuntime() {
  const h = cachedCanvasRuntime(true), box = { width: 700, height: 500 }, classes = new Set();
  const attributes = {}, transitions = [];
  let providerPresent = true;
  h.context.viewerFrame = { getBoundingClientRect: () => box };
  h.context.contentGeometry = { width: 1366, height: 800 };
  h.context.stage.querySelector = () => providerPresent ? h.provider : null;
  h.context.container.classList.contains = name => classes.has(name);
  h.context.isOpen = true;
  h.context.fsBtn = { dataset: {}, textContent: 'Full Screen', setAttribute(name, value) { attributes[name] = value; } };
  const replace = h.context.canvasPane.replaceChildren;
  h.context.canvasPane.replaceChildren = node => { replace(node); h.context.canvasPane.firstElementChild = node; };
  function actualReaderControl(name) {
    const marker = '    function ' + name + '(';
    const start = playerSource.indexOf(marker), end = playerSource.indexOf('\n    }', start);
    assert.ok(start >= 0 && end > start && start === playerSource.lastIndexOf(marker), name + ' has one reader owner');
    return playerSource.slice(start, end + '\n    }'.length);
  }
  runInContext(actualFunction(playerSource, 'canShowMediaAlongside') + '\n' +
    actualReaderControl('supportsAlongside') + '\n' + actualReaderControl('syncFsButton') + '\n' +
    actualFunction(playerSource, 'syncCanvasPresentationControls'), h.context, { timeout: 1000 });
  h.cached.syncControls = runInContext('syncFsButton', h.context, { timeout: 1000 });
  h.context.setContentView = (view, options) => {
    transitions.push({ view, options: copy(options) });
    classes.delete('video-player-media-alongside');
    runInContext('syncCanvasPresentationControls()', h.context, { timeout: 1000 });
    return true;
  };
  return { ...h, box, classes, attributes, transitions,
    setProviderPresent(value) { providerPresent = value; },
    eligible: () => runInContext('canShowMediaAlongside()', h.context, { timeout: 1000 }),
    refresh: () => runInContext('syncCanvasPresentationControls()', h.context, { timeout: 1000 }) };
}

check('alongside eligibility uses the current frame and mounted provider, never a stale wide measurement', () => {
  const h = cachedPresentationRuntime();
  h.box.width = 400;
  assert.equal(h.eligible(), false, 'A cached desktop width must not qualify the current phone frame');
  h.box.width = 620; h.box.height = 200; assert.equal(h.eligible(), true);
  h.box.width = 619; assert.equal(h.eligible(), false);
  h.box.width = 700; h.box.height = 199; assert.equal(h.eligible(), false);
  h.box.height = 500; h.setProviderPresent(false); assert.equal(h.eligible(), false);
});

check('cached reader controls refresh for current media and narrowing delegates to the existing Canvas owner', () => {
  const h = cachedPresentationRuntime(), status = h.context.playbackStatus;
  h.read();
  assert.equal(h.context.fsBtn.textContent, 'Video alongside');
  assert.equal(h.context.fsBtn.dataset.canvasControl, 'media-alongside');
  assert.equal(h.attributes['aria-pressed'], 'false');
  h.classes.add('video-player-media-alongside'); h.refresh();
  assert.equal(h.context.fsBtn.textContent, 'Canvas only');
  assert.equal(h.attributes['aria-pressed'], 'true');
  h.box.width = 400; h.refresh();
  assert.deepEqual(h.transitions, [{ view: 'canvas', options: { keepMediaVisible: false } }]);
  assert.equal(h.context.fsBtn.textContent, 'Full Screen');
  assert.equal(h.context.fsBtn.dataset.canvasControl, 'presentation');
  assert.equal(h.context.playbackStatus, status); assert.equal(h.context.ytPlayer, h.provider);
  assert.equal(h.context.docCanvasState, h.cached.state); assert.equal(h.context.docCanvasState.scrollTop, 120);
  assert.deepEqual(h.mounted, [h.cached.node]); assert.equal(h.factoryCalls(), 0);
});

check('returning from visible alongside media cannot undo an existing manual pause', () => {
  const h = cachedCanvasRuntime(true), events = [], classes = new Set(['video-player-media-alongside']);
  let resumes = 0;
  Object.assign(h.context, { isOpen: true, hudControlsOpen: false, hudResumePlayback: false,
    canvasResumePlayback: true, isPublicDocItem: () => false,
    resumeMountedMedia() { resumes++; },
    resetContentView() { h.context.contentView = 'tv'; classes.clear(); },
    CustomEvent: function(name, options) { this.type = name; this.detail = options.detail; },
    window: { dispatchEvent(event) { events.push(event.type); } } });
  h.context.stage.querySelector = () => h.provider;
  h.context.container.classList.contains = name => classes.has(name);
  runInContext(actualFunction(playerSource, 'setContentView'), h.context, { timeout: 1000 });
  assert.equal(runInContext('setContentView("tv")', h.context, { timeout: 1000 }), true);
  assert.equal(resumes, 0); assert.equal(h.context.playbackStatus.state, 'paused');
  assert.equal(h.context.ytPlayer, h.provider); assert.deepEqual(events, ['mallContentViewChange']);
});

check('explicit UI Play clears the closed dialog guard without resuming an old intent first', () => {
  const actionsSource = projectionSource.replace(/\r\n/g, '\n');
  const marker = "dialog.querySelector('.mall-video-actions').addEventListener('click', event => {";
  const start = actionsSource.indexOf(marker), end = actionsSource.indexOf("\n    });\n    dialog.addEventListener('close', syncHudMedia);", start);
  assert.ok(start >= 0 && end > start && start === actionsSource.lastIndexOf(marker), 'One actual playback-action owner exists');
  let guarded = true, played = 0;
  const sequence = [], player = {
    setHudOpen(open, options) { assert.equal(open, false); assert.equal(options.resume, false); guarded = false; sequence.push('clear-without-resume'); },
    untuck() { sequence.push('reveal'); },
    requestPlay() { if (!guarded) played++; sequence.push('explicit-play'); }
  };
  const context = createContext({ window: { mallVideoPlayer: player },
    dialog: { close() { sequence.push('queue-close-event'); } },
    event: { target: { closest() { return { dataset: { playerAction: 'play' } }; } } } });
  // Native dialog.close queues its close event. The explicit action cannot
  // depend on that later event to make the already-visible provider eligible.
  runInContext('(function(event){' + actionsSource.slice(start + marker.length, end) + '\n})(event)', context, { timeout: 1000 });
  assert.equal(played, 1);
  assert.deepEqual(sequence, ['queue-close-event', 'clear-without-resume', 'reveal', 'explicit-play']);
});
function presentationTransitionRuntime() {
  const h = cachedPresentationRuntime(), calls = { play: 0 }, attributes = {};
  let displayed = false;
  h.box.width = 414; h.box.height = 754;
  Object.assign(h.context.container.classList, {
    add(...names) { names.forEach(name => h.classes.add(name)); },
    remove(...names) { names.forEach(name => h.classes.delete(name)); },
    toggle(name, enabled) { if (enabled) h.classes.add(name); else h.classes.delete(name); }
  });
  h.context.container.setAttribute = (name, value) => { attributes[name] = value; };
  Object.assign(h.context.document, { body: { style: { overflow: '' } }, getElementById: () => null });
  Object.assign(h.context, { inline: false, floating: false, theater: false, wikitube: true, mallHidden: false,
    queuePanel: {}, queueSearchForm: {}, previousOverflow: null, returnTile: null, matchesQuery: null,
    memberQueueDock: null, queueRail: { classList: { add() {} } },
    untuck() {}, borrowScopedPhoneDock() {}, renderRail() {}, syncTopBarButtons() {}, syncFloatingGeometry() {},
    resetChromeTimer() {}, playerFocusTarget: () => null, updateRailSelection() {}, requestAnimationFrame: fn => fn(),
    isPlaybackDisplayed: () => displayed, requestYouTubePlay() { calls.play++; }, autoplayRequested: false,
    currentModeName: () => h.classes.has('video-player-full-video') ? 'full-video' : 'wikitube',
    CustomEvent: function (type, options) { this.type = type; this.detail = options.detail; },
    window: { dispatchEvent() {} } });
  runInContext(actualFunction(playerSource, 'applyWikiTubePresentation'), h.context, { timeout: 1000 });
  h.read();
  return { ...h, calls, setDisplayed(value) { displayed = value; },
    present(full, attempt = true) { h.context.full = full; h.context.attempt = attempt;
      runInContext('applyWikiTubePresentation(attempt,full)', h.context, { timeout: 1000 }); } };
}

check('Canvas presentation changes refresh cached labels without starting its manually paused provider', () => {
  const h = presentationTransitionRuntime(), geometry = h.context.contentGeometry, provider = h.context.ytPlayer;
  assert.equal(h.context.fsBtn.textContent, 'Full Screen');
  h.present(true);
  assert.equal(h.context.fsBtn.textContent, 'Split Canvas'); assert.equal(h.attributes['aria-pressed'], 'true');
  assert.equal(h.context.playbackStatus.mode, 'full-video'); assert.equal(h.calls.play, 0);
  h.present(false);
  assert.equal(h.context.fsBtn.textContent, 'Full Screen'); assert.equal(h.attributes['aria-pressed'], 'false');
  assert.equal(h.context.playbackStatus.state, 'paused'); assert.equal(h.context.playbackStatus.mode, 'wikitube');
  assert.equal(h.context.playbackStatus.videoId, 'retained-hpc-clip'); assert.equal(h.context.autoplayRequested, false);
  assert.equal(h.context.ytPlayer, provider); assert.equal(provider.getCurrentTime(), 47.125);
  assert.equal(h.context.contentGeometry, geometry, 'Explicit presentation must retain the WikiTube return footprint');
  assert.equal(h.context.docCanvasState, h.cached.state); assert.equal(h.context.docCanvasState.scrollTop, 120);
  assert.equal(h.calls.play, 0);
});

check('presentation autoplay remains available only to displayed TV and never Canvas or Chat', () => {
  const h = presentationTransitionRuntime(); h.setDisplayed(true);
  h.present(true); assert.equal(h.calls.play, 0, 'Visible alongside media still preserves Canvas pause intent');
  h.context.contentView = 'chat'; h.present(false); assert.equal(h.calls.play, 0);
  h.context.contentView = 'tv'; h.setDisplayed(false); h.present(true); assert.equal(h.calls.play, 0);
  h.setDisplayed(true); h.present(false); assert.equal(h.calls.play, 1);
});

check('hidden WikiTube document entrance restores its Dock before holding the old media footprint or replacing its queue', () => {
  const h = presentationTransitionRuntime(), sequence = [], held = {};
  const clip = { video_id: 'retained-hpc-clip' }, queue = [clip], documentItem = publicDocument('classaction', 'next-document');
  const provider = h.context.ytPlayer, status = h.context.playbackStatus;
  h.box.width = 390; h.box.height = 650;
  Object.assign(h.context, { ensureDOM() {}, rememberMountedMedia() {}, close() { throw Error('Retained media must not close'); },
    currentQueue: queue, currentIndex: 0, currentFoundUpId: 'hpc', contentView: 'tv', mallHidden: true,
    contentGeometry: null, getCanvasLeaf: null, videoOptions: () => ({ tileTapDestination: 'floating' }),
    isPublicDocItem: item => !!item.public_doc,
    selectionContextForOpen: () => ({ foundupId: 'classaction', tileId: 'next-document', level: 2 }),
    extractYouTubeVideoId: () => null, parseYouTubeEmbed: () => null,
    borrowScopedPhoneDock() {
      sequence.push({ step: 'restore-dock', queue: h.context.currentQueue, clip: h.context.currentQueue[h.context.currentIndex] });
      h.box.height = 702;
    },
    renderRail() { sequence.push({ step: 'render-rail', queue: h.context.currentQueue }); },
    goToVideo(index) { assert.equal(h.context.currentQueue[index], documentItem); sequence.push({ step: 'open-document' }); } });
  h.context.container.removeAttribute = () => {};
  h.context.viewerFrame.style = { setProperty(name, value) {
    held[name] = value; sequence.push({ step: 'hold', queue: h.context.currentQueue, clip: h.context.currentQueue[h.context.currentIndex] });
  } };
  runInContext(['restoreContentPresentation', 'holdContentGeometry', 'open'].map(name => actualFunction(playerSource, name)).join('\n'), h.context, { timeout: 1000 });
  h.context.documentQueue = [documentItem];
  runInContext('open("classaction",documentQueue,0,{autoplay:false,scoped:true})', h.context, { timeout: 1000 });
  const restore = sequence.findIndex(event => event.step === 'restore-dock'), hold = sequence.findIndex(event => event.step === 'hold');
  assert.ok(restore >= 0 && hold > restore, 'The existing modal Dock must precede the visible geometry snapshot');
  assert.equal(sequence[restore].queue, queue); assert.equal(sequence[restore].clip, clip);
  assert.equal(sequence[hold].queue, queue); assert.equal(sequence[hold].clip, clip);
  assert.equal(held['--viewer-slot-height'], '702px');
  assert.deepEqual(copy(h.context.contentGeometry), { width: 390, height: 702 });
  assert.equal(h.context.currentQueue[0], documentItem); assert.equal(h.context.ytPlayer, provider);
  assert.equal(h.context.playbackStatus, status); assert.equal(status.state, 'paused');
  assert.equal(provider.getCurrentTime(), 47.125); assert.equal(h.calls.play, 0);
});

check('retained document re-entry dispatches to the existing presentation without changing its mode', () => {
  const calls = [], caller = {}, classes = new Set();
  const context = createContext({ theater: false, floating: false, returnTile: caller,
    container: { classList: { contains: name => classes.has(name) } },
    applyWikiTubePresentation(immediate, full) { calls.push({ presentation: 'wikitube', immediate, full }); },
    setTheater(enabled, tile) { calls.push({ presentation: 'theater', enabled, tile }); return true; } });
  runInContext(actualFunction(playerSource, 'restoreContentPresentation'), context, { timeout: 1000 });
  assert.equal(runInContext('restoreContentPresentation()', context, { timeout: 1000 }), true);
  assert.deepEqual(calls.shift(), { presentation: 'wikitube', immediate: false, full: false });
  classes.add('video-player-full-video');
  assert.equal(runInContext('restoreContentPresentation()', context, { timeout: 1000 }), true);
  assert.deepEqual(calls.shift(), { presentation: 'wikitube', immediate: false, full: true });
  context.theater = true;
  assert.equal(runInContext('restoreContentPresentation()', context, { timeout: 1000 }), true);
  const theaterCall = calls.shift();
  assert.equal(theaterCall.presentation, 'theater'); assert.equal(theaterCall.enabled, true); assert.equal(theaterCall.tile, caller);
  context.theater = false; context.floating = true;
  assert.equal(runInContext('restoreContentPresentation()', context, { timeout: 1000 }), false);
  assert.deepEqual(calls, [], 'Floating content must not acquire a modal Dock');
});

check('the actual shared Dock loan survives three release and re-entry cycles without a duplicate node or stale handlers', () => {
  const listeners = new Map(), styles = new Map(), root = { children: [] }, hosts = [];
  let searchContext = 'root', restored = 0;
  const input = { value: '',
    addEventListener(name, fn) { const set = listeners.get(name) || new Set(); set.add(fn); listeners.set(name, set); },
    removeEventListener(name, fn) { listeners.get(name)?.delete(fn); } };
  const dockElement = { id: 'mallMemberSearchDock', hidden: false, isConnected: true,
    before(marker) { root.children.splice(root.children.indexOf(this), 0, marker); },
    contains() { return false; },
    querySelector() { return { getBoundingClientRect: () => ({ top: 848, height: 44 }) }; } };
  root.children.push(dockElement);
  const dock = { element: dockElement, input, hide() {}, fitInput() {},
    useSearchContext(callback, label, query) {
      const previous = searchContext; searchContext = label; input.value = query;
      return () => { searchContext = previous; restored++; };
    } };
  const previous = { hide() {}, setValue(value) { this.value = value; } };
  const context = createContext({ scopedDockLoan: null, sharedDockGeometryObserver: null,
    matchesQuery() {}, currentFoundUpId: 'classaction', memberQueueDock: previous,
    theater: false, queueSearch: { value: '' }, scopedQueueQuery: '',
    filterRail() {}, playSearchResult() {}, playMemberSearchResult() {},
    window: { innerHeight: 900, mallVideoProjection: { getScopedPhoneDock: () => dock } },
    document: { activeElement: null,
      createComment() { return { replaceWith(node) { root.children.splice(root.children.indexOf(this), 1, node); } }; },
      createElement() {
        const host = { className: '', children: [],
          append(node) { root.children.splice(root.children.indexOf(node), 1); this.children.push(node); },
          remove() { hosts.splice(hosts.indexOf(this), 1); this.children.length = 0; } };
        return host;
      } },
    container: { append(host) { hosts.push(host); }, getBoundingClientRect: () => ({ bottom: 900 }),
      style: { setProperty(name, value) { styles.set(name, value); }, removeProperty(name) { styles.delete(name); } } } });
  runInContext(['syncSharedDockOverlay', 'alignQueueKeyboard', 'borrowScopedPhoneDock', 'restoreScopedPhoneDock']
    .map(name => actualFunction(playerSource, name)).join('\n'), context, { timeout: 1000 });
  for (let cycle = 0; cycle < 3; cycle++) {
    context.scopedQueueQuery = 'scope-' + cycle;
    runInContext('borrowScopedPhoneDock();borrowScopedPhoneDock();', context, { timeout: 1000 });
    assert.equal(hosts.length, 1); assert.equal(hosts[0].className, 'video-player-shared-dock-host');
    assert.equal(hosts[0].children[0], dockElement); assert.equal(context.memberQueueDock, dock);
    assert.equal(styles.get('--shared-dock-rail-bottom'), '60px');
    assert.equal(input.value, 'scope-' + cycle); assert.equal(dockElement.hidden, false);
    assert.equal([...listeners.values()].reduce((sum, set) => sum + set.size, 0), 4);
    input.value = 'selected-' + cycle;
    runInContext('restoreScopedPhoneDock()', context, { timeout: 1000 });
    assert.deepEqual(root.children, [dockElement]); assert.equal(hosts.length, 0);
    assert.equal(context.memberQueueDock, previous); assert.equal(previous.value, 'selected-' + cycle);
    assert.equal(searchContext, 'root'); assert.equal(restored, cycle + 1);
    assert.equal(styles.has('--shared-dock-rail-bottom'), false);
    assert.equal([...listeners.values()].reduce((sum, set) => sum + set.size, 0), 0);
  }
});
console.log(JSON.stringify({ checks, mode: 'ACTUAL_PURE_FUNCTIONS_AND_HUD_GETTER', media_ui_cycles: 'NOT_EXECUTED', live_backend: 'NOT_USED', network: false }));
