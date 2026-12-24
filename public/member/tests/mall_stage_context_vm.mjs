/** Actual stage/field scope functions and public HUD getter. No browser or backend. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';
import { webcrypto } from 'node:crypto';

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
    selectionScopeContext: null, contentView: 'tv', chatContext: null, imageCanvas: null,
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
    contentView: 'canvas', tucked: false, queueHalted: false, failedQueueIndices: new Set(), imageCanvas: null,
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
    cancelImageLoad() {},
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
  // This isolated stage has no Mall header. Real shell borrowing and
  // restoration are exercised in the scoped browser navigation tests.
  h.context.viewerHome = null;
  h.context.document.querySelector = () => null;
  runInContext(actualFunction(playerSource, 'showViewerHome'), h.context, { timeout: 1000 });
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
  const observed = [];
  let railHeight = 96;
  const queueRail = { getBoundingClientRect: () => ({ height: railHeight }) };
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
    queueRail, ResizeObserver: class {
      constructor(callback) { this.callback = callback; }
      observe(node) { observed.push(node); }
      disconnect() { observed.length = 0; }
    },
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
    railHeight = 96;
    context.scopedQueueQuery = 'scope-' + cycle;
    runInContext('borrowScopedPhoneDock();borrowScopedPhoneDock();', context, { timeout: 1000 });
    assert.equal(hosts.length, 1); assert.equal(hosts[0].className, 'video-player-shared-dock-host');
    assert.equal(hosts[0].children[0], dockElement); assert.equal(context.memberQueueDock, dock);
    assert.equal(styles.get('--shared-dock-rail-bottom'), '60px');
    assert.equal(styles.get('--shared-queue-rail-height'), '96px');
    assert.equal(observed.length, 2); assert.equal(observed[1], queueRail);
    railHeight = 132;
    context.sharedDockGeometryObserver.callback();
    assert.equal(styles.get('--shared-queue-rail-height'), '132px');
    assert.equal(input.value, 'scope-' + cycle); assert.equal(dockElement.hidden, false);
    assert.equal([...listeners.values()].reduce((sum, set) => sum + set.size, 0), 4);
    input.value = 'selected-' + cycle;
    runInContext('restoreScopedPhoneDock()', context, { timeout: 1000 });
    assert.deepEqual(root.children, [dockElement]); assert.equal(hosts.length, 0);
    assert.equal(context.memberQueueDock, previous); assert.equal(previous.value, 'selected-' + cycle);
    assert.equal(searchContext, 'root'); assert.equal(restored, cycle + 1);
    assert.equal(styles.has('--shared-dock-rail-bottom'), false);
    assert.equal(styles.has('--shared-queue-rail-height'), false);
    assert.equal(observed.length, 0);
    assert.equal([...listeners.values()].reduce((sum, set) => sum + set.size, 0), 0);
  }
});
function scopedEntryRuntime(presentation = 'wikitube', overrides = {}) {
  const calls = [], history = [], lane = { foundup_id: 'hpc', videos: [
    { video_id: 'aaaaaaaaaaa' }, { video_id: 'bbbbbbbbbbb' }] };
  let opened = !!overrides.opened, reads = 0;
  const player = { isOpen: () => opened, isMallHidden: () => !!overrides.hidden,
    getFoundUpId: () => 'hpc', close() { calls.push({ action: 'close' }); opened = false; },
    open(...args) { calls.push({ action: 'open', args }); opened = true; } };
  const context = createContext({ fixedVideoField: true, scopedPlaybackDismissed: false,
    mallCatalog: [lane], scopedTheaterRequested: false, scopedTheaterState: { videoId: 'bbbbbbbbbbb' },
    fixedBrowsePosition: overrides.anchor ? { anchorVideoId: overrides.anchor } : null,
    scopedPhonePlaybackIndices: null, scopedPhoneIndices: overrides.eligible ?? null,
    scopedRenderedIndices: overrides.eligible ?? null, fixedRenderedCount: 2,
    scopedPhoneQuery: 'retained query', scopedPlaybackPosition: null,
    window: { mallVideoPlayer: player, mallStateRestore: { getVideoOptions() { reads++; return { tileTapDestination: presentation }; } } },
    syncScopedTiles() {}, selectedDesktop: () => true,
    getTileElement: index => lane.videos[index] ? { fixture: 'visible tile', index,
      dataset: { videoId: lane.videos[index].video_id }, getBoundingClientRect: () => ({ top: 0, bottom: 200, height: 200 }) } : null,
    renderTiles() { throw new Error('Both fixture tiles are already rendered.'); },
    canAutoplayFromTile() { throw new Error('Startup must not manufacture a tile gesture.'); },
    captureFixedPosition: () => ({ scope: 'hpc', position: 123 }), syncScopedActiveTile() {},
    preparePlayerReturn: () => ({ caller: 'existing scoped caller' }), canvasLeafProvider: () => null,
    matchesScopedVideo: video => overrides.eligible ? overrides.eligible.includes(lane.videos.indexOf(video)) : true,
    pushScopedPlayerHistory: id => history.push(id) });
  if (overrides.dismissed) context.scopedPlaybackDismissed = true;
  runInContext(['scopedVisibleIndices', 'getScopedTile', 'openScopedEntry', 'openScopedVideo']
    .map(name => actualFunction(fieldSource, name)).join('\n'), context, { timeout: 1000 });
  return { context, calls, history, reads: () => reads,
    enter: () => runInContext('openScopedEntry()', context, { timeout: 1000 }) };
}
for (const presentation of ['floating', 'wikitube', 'full-video']) {
  check('canonical startup honors ' + presentation + ' without a fake tile gesture, autoplay or history step', () => {
    const h = scopedEntryRuntime(presentation);
    assert.equal(h.enter(), true);
    const open = h.calls.find(x => x.action === 'open');
    assert.equal(open.args[0], 'hpc'); assert.equal(open.args[2], 1, 'Retain the restored source identity.');
    const options = open.args[3];
    assert.equal(options.entryPresentation, presentation); assert.equal(options.tileActivation, false);
    assert.equal(options.floating, presentation === 'floating'); assert.equal(options.theater, false);
    assert.equal(options.autoplay, false); assert.equal(options.caller, 'existing scoped caller');
    assert.deepEqual(h.history, []); assert.equal(h.reads(), 1);
    assert.equal(h.enter(), false, 'An already open player cannot be selected again by startup.');
    assert.equal(h.calls.filter(x => x.action === 'open').length, 1);
  });
}
for (const state of [{ dismissed: true }, { opened: true }, { hidden: true }]) {
  check('startup preserves dismissed or existing media ' + JSON.stringify(state), () => {
    const h = scopedEntryRuntime('wikitube', state);
    assert.equal(h.enter(), false); assert.deepEqual(h.calls, []); assert.deepEqual(h.history, []);
    assert.equal(h.reads(), 0);
    if (state.dismissed) assert.equal(h.context.scopedPlaybackDismissed, true);
  });
}
check('startup uses a restored filtered anchor without selecting an excluded first clip', () => {
  const h = scopedEntryRuntime('wikitube', { eligible: [1], anchor: 'bbbbbbbbbbb' });
  h.context.scopedTheaterState = { videoId: 'aaaaaaaaaaa' };
  assert.equal(h.enter(), true);
  assert.equal(h.calls.find(x => x.action === 'open').args[2], 1);
  assert.equal(h.context.scopedPhoneQuery, 'retained query');
});
check('startup prefers the current browse anchor to a stale legacy Theater clip', () => {
  const h = scopedEntryRuntime('wikitube', { anchor: 'aaaaaaaaaaa' });
  assert.equal(h.enter(), true); assert.equal(h.calls.find(x => x.action === 'open').args[2], 0);
});
check('startup falls back to the first eligible clip and leaves an empty query result in Mall', () => {
  const filtered = scopedEntryRuntime('wikitube', { eligible: [1], anchor: 'missing' });
  filtered.context.scopedTheaterState = null;
  assert.equal(filtered.enter(), true); assert.equal(filtered.calls.find(x => x.action === 'open').args[2], 1);
  const empty = scopedEntryRuntime('wikitube', { eligible: [] });
  assert.equal(empty.enter(), false); assert.deepEqual(empty.calls, []); assert.deepEqual(empty.history, []);
  assert.equal(empty.reads(), 0);
});
check('the existing scoped bookmark retains WikiTube clip and queue query independently of the Mall filter', () => {
  const h = scopedEntryRuntime(); assert.equal(h.enter(), true);
  h.context.window.mallVideoPlayer.getCurrentIndex = () => 1;
  h.context.window.mallVideoPlayer.getQueueQuery = () => 'saved queue search';
  h.context.scopedTheaterState = null;
  runInContext(actualFunction(fieldSource, 'rememberTheater'), h.context, { timeout: 1000 });
  runInContext('rememberTheater()', h.context, { timeout: 1000 });
  assert.deepEqual(copy(h.context.scopedTheaterState), { videoId: 'bbbbbbbbbbb', query: 'saved queue search' });
  const fresh = scopedEntryRuntime(); fresh.context.scopedTheaterState = copy(h.context.scopedTheaterState);
  assert.equal(fresh.enter(), true);
  const options = fresh.calls.find(x => x.action === 'open').args[3];
  assert.equal(options.query, 'saved queue search'); assert.equal(options.queueQuery, 'saved queue search');
  assert.equal(fresh.context.scopedPhoneQuery, 'retained query', 'Restoring the player query cannot replace the Mall filter.');
  h.context.window.mallVideoPlayer.getFoundUpId = () => 'another-foundup';
  h.context.scopedTheaterState = null; runInContext('rememberTheater()', h.context, { timeout: 1000 });
  assert.equal(h.context.scopedTheaterState, null, 'Another scope cannot replace the current scoped bookmark.');
});
check('actual scroll restoration retains a selected source that shares a row with the first visible tile', () => {
  const h = scopedEntryRuntime();
  h.context.tileFieldWrapper = { scrollTop: 0, scrollLeft: 0, clientHeight: 900, scrollHeight: 1000,
    getBoundingClientRect: () => ({ top: 0 }) };
  h.context.captureFixedPosition = tile => ({ scrollTop: 0, anchorVideoId: tile?.dataset.videoId || 'aaaaaaaaaaa', anchorOffset: 0 });
  runInContext(['scopedVisibleCount', 'restoreVideoGridState'].map(name => actualFunction(fieldSource, name)).join('\n'), h.context, { timeout: 1000 });
  h.context.restoreState = { scrollTop: 0, anchorVideoId: 'bbbbbbbbbbb', anchorOffset: 0,
    theater: { videoId: 'aaaaaaaaaaa', query: '' } };
  assert.equal(runInContext('restoreVideoGridState(restoreState)', h.context), true);
  assert.equal(h.context.fixedBrowsePosition.anchorVideoId, 'bbbbbbbbbbb');
  assert.equal(h.enter(), true); assert.equal(h.calls.find(x => x.action === 'open').args[2], 1);
});
check('normal scoped Return persists the Mall choice through the existing owner, and stale callers cannot write it', () => {
  const writes = [], origin = {}, caller = { catalogEpoch: 5, inlineOpen: false };
  const context = createContext({ fixedVideoField: true, scopedTheaterRequested: true, catalogEpoch: 5,
    playerCaller: null, desktopInlineTile: {}, SCOPED_PLAYER_HISTORY: 'scoped',
    tileField: { querySelector: () => null }, tileFieldWrapper: { classList: { toggle() {} } },
    isEntityGrid: () => false, isSelectedEntityScope: () => false, syncScopedTiles() {}, restorePlayerCaller: () => origin,
    window: { history: { state: {} }, mallStateRestore: {
      setScopedPresentation: value => writes.push(value), save: () => writes.push('save') } } });
  runInContext(actualFunction(fieldSource, 'preparePlayerReturn'), context, { timeout: 1000 });
  context.caller = caller;
  runInContext("var handlers=preparePlayerReturn({foundup_id:'hpc'},null,caller)", context);
  assert.equal(runInContext('handlers.onReturnToMall({})', context), origin);
  assert.deepEqual(writes, ['grid', 'save']); assert.equal(context.scopedTheaterRequested, false);
  context.catalogEpoch = 6;
  assert.equal(runInContext('handlers.onReturnToMall({})', context), false);
  assert.deepEqual(writes, ['grid', 'save'], 'A stale scope must not change the current persisted Mall choice.');
});
function playerOpenPresentation(options, destination = 'floating') {
  const start = playerSource.indexOf('    var tileActivation = resumeOpts?.tileActivation === true;');
  const end = playerSource.indexOf('    var canReuseOpenPlayer =', start);
  assert.ok(start > 0 && end > start, 'Use the actual shared player open decision.');
  const context = createContext({ resumeOpts: options, tucked: false,
    videoOptions: () => ({ tileTapDestination: destination, revealSelectedPlayer: true }) });
  runInContext(playerSource.slice(start, end), context, { timeout: 1000 });
  return copy(runInContext('({tileActivation, wantTheater, wantFloating, wantFullVideo})', context));
}
check('shared open maps startup to the three existing presentations, retaining explicit tile and legacy owners', () => {
  assert.deepEqual(playerOpenPresentation({ entryPresentation: 'wikitube', theater: true }),
    { tileActivation: false, wantTheater: false, wantFloating: false, wantFullVideo: false });
  assert.deepEqual(playerOpenPresentation({ entryPresentation: 'full-video' }),
    { tileActivation: false, wantTheater: false, wantFloating: false, wantFullVideo: true });
  assert.equal(playerOpenPresentation({ entryPresentation: 'floating' }).wantFloating, true);
  assert.equal(playerOpenPresentation({ tileActivation: true, entryPresentation: 'wikitube' }, 'full-video').wantFullVideo, true);
  assert.equal(playerOpenPresentation({ theater: true }).wantTheater, true, 'Unrelated legacy Theater API remains available.');
  assert.equal(playerOpenPresentation({ entryPresentation: 'unrecognized', theater: true }).wantTheater, true);
});
function projectionStartup({ scope = 'hpc', desktop = true, memberCards = false, saved = null, active = false } = {}) {
  const start = projectionSource.indexOf('      function applyPresentation() {');
  const end = projectionSource.indexOf('      function showScopedGrid()', start);
  assert.ok(start > 0 && end > start, 'Use the actual canonical projection startup.');
  const events = [], context = createContext({ scope, memberCards, desktop: { matches: desktop },
    initialPresentationPending: true, info: {}, document: { documentElement: { dataset: {} } },
    dock: { show: value => events.push(['dock', value]) },
    window: { mallStateRestore: { getScopedPresentation: () => saved },
      mallVideoPlayer: { isOpen: () => active }, mallTileField: {
        setScopedTheater: value => events.push(['legacy', value]),
        openScopedEntry: () => { events.push(['entry']); active = true; } } } });
  runInContext(projectionSource.slice(start, end), context, { timeout: 1000 });
  return { context, events, apply: () => runInContext('applyPresentation()', context, { timeout: 1000 }) };
}
check('fresh canonical desktop enters once and resize preserves its active presentation', () => {
  const h = projectionStartup(); h.apply();
  assert.deepEqual(h.events, [['legacy', false], ['dock', true], ['entry']]);
  h.context.desktop.matches = false; h.apply(); h.context.desktop.matches = true; h.apply();
  assert.equal(h.events.filter(x => x[0] === 'entry').length, 1);
  assert.equal(h.events.filter(x => x[0] === 'legacy').length, 1);
  assert.equal(h.context.document.documentElement.dataset.mallVideoLayout, 'grid');
});
for (const settings of [{ saved: 'grid' }, { desktop: false }, { active: true }, { scope: 'voteballots', memberCards: true }]) {
  check('canonical startup retains Mall, phone, active content and VOTE ' + JSON.stringify(settings), () => {
    const h = projectionStartup(settings); h.apply();
    // Active content also remains guarded by the field owner; no presentation setter runs.
    if (settings.active) assert.equal(h.events.filter(x => x[0] === 'legacy').length, 0);
    else assert.equal(h.events.filter(x => x[0] === 'entry').length, 0);
    assert.ok(h.events.some(x => x[0] === 'dock' && x[1] === true));
  });
}
check('generic fullscreen sizes active Canvas and video without a play command or content replacement', () => {
  const calls = [], classes = new Set(), documentState = { docId: 'approved-fixture', sectionId: 'reading', scrollTop: 420 };
  const context = createContext({ isOpen: true, mallHidden: false, theater: false, contentView: 'canvas', imageCanvas: null,
    docCanvasState: documentState, retainedMedia: { mediaVideoId: 'aaaaaaaaaaa', positionSeconds: 47.125, state: 'paused' },
    container: { classList: { contains: name => classes.has(name) } }, resetChromeTimer() {},
    applyWikiTubePresentation(immediate, full) {
      calls.push({ immediate, full });
      if (full) classes.add('video-player-full-video'); else classes.delete('video-player-full-video');
    } });
  runInContext(actualFunction(playerSource, 'performAction'), context, { timeout: 1000 });
  for (let cycle = 0; cycle < 3; cycle++) {
    assert.equal(runInContext("performAction('fullscreen')", context), true);
    assert.equal(classes.has('video-player-full-video'), true);
    assert.equal(context.contentView, 'canvas'); assert.equal(context.docCanvasState, documentState);
    assert.equal(runInContext("performAction('fullscreen')", context), true);
    assert.equal(classes.has('video-player-full-video'), false);
  }
  assert.equal(calls.length, 6); assert.ok(calls.every(call => call.immediate === false));
  assert.equal(context.retainedMedia.positionSeconds, 47.125); assert.equal(context.retainedMedia.state, 'paused');
  context.contentView = 'tv'; assert.equal(runInContext("performAction('fullscreen')", context), true);
  assert.equal(calls.at(-1).immediate, false, 'Presentation alone cannot resume a manually paused video.');
  context.mallHidden = true;
  assert.equal(runInContext("performAction('fullscreen')", context), false);
  assert.equal(calls.length, 7, 'A parked player cannot acquire a visible fullscreen surface.');
  context.mallHidden = false; context.theater = true; context.contentView = 'canvas';
  assert.equal(runInContext("performAction('fullscreen')", context), true);
  assert.equal(calls.at(-1).immediate, false, 'A visible legacy Canvas can explicitly enter the shared fullscreen owner.');
  if (!classes.has('video-player-full-video')) runInContext("performAction('fullscreen')", context);
  const beforeBack = calls.length;
  assert.equal(runInContext("performAction('back')", context), true);
  assert.equal(calls.length, beforeBack + 1); assert.equal(calls.at(-1).full, undefined);
  assert.equal(calls.at(-1).immediate, false); assert.equal(context.contentView, 'canvas');
  assert.equal(context.docCanvasState, documentState, 'Fullscreen Back returns to the same Canvas rather than Video or Mall.');
});
for (const view of ['canvas', 'chat']) {
  check('the actual ' + view + ' HUD exposes generic fullscreen while hiding video-only commands', () => {
    const start = projectionSource.indexOf('      const appContent = player &&');
    const end = projectionSource.indexOf('    function showHudViews(', start);
    assert.ok(start > 0 && end > start);
    const source = projectionSource.slice(start, end).replace(/\n    }\s*$/, '');
    const buttons = [ { dataset: { hudPlayer: 'back' } }, { dataset: { hudPlayer: 'fullscreen' } },
      { dataset: { hudPlayer: 'save' } }, { dataset: { hud: 'views' } } ];
    const details = {}, commands = {}, playerSourceLink = {}, link = {};
    const attributes = {}, heading = {};
    const context = createContext({ player: { getContentView: () => view }, state: { provider: 'public-doc' },
      hudControls: { querySelector: () => details,
        querySelectorAll: selector => selector === 'button' ? buttons : buttons.filter(x => x.dataset.hud) },
      dialog: { querySelector: selector => selector === '[data-video-commands]' ? commands : playerSourceLink,
        setAttribute: (key, value) => { attributes['dialog-' + key] = value; } },
      options: { setAttribute: (key, value) => { attributes[key] = value; } },
      optionsHeading: heading, optionsLabel: 'Video options', compact: false, link });
    runInContext(source, context, { timeout: 1000 });
    assert.equal(buttons[0].hidden, false); assert.equal(buttons[1].hidden, false);
    assert.equal(buttons[2].hidden, true); assert.equal(buttons[3].hidden, false);
    assert.equal(commands.hidden, true); assert.equal(playerSourceLink.hidden, true); assert.equal(link.hidden, true);
    assert.equal(heading.textContent, 'View options'); assert.equal(attributes['dialog-aria-label'], 'View options');
  });
}
check('manual-play keeps one provider-owned notice without rewriting its state', () => {
  const start = projectionSource.indexOf('      const blocked = state &&');
  const end = projectionSource.indexOf('      // The same Back/Views owner', start);
  assert.ok(start > 0 && end > start);
  const primary = { hidden: false, textContent: 'The video is ready to play.' };
  const notice = {};
  const state = { state: 'manual-play', provider: 'youtube' };
  const context = createContext({ state, player: { isTucked: () => false }, playbackNotice: notice,
    document: { querySelector: selector => {
      assert.equal(selector, '#videoPlayerFullscreen .video-player-status'); return primary;
    } } });
  runInContext(projectionSource.slice(start, end), context, { timeout: 1000 });
  assert.equal(notice.hidden, true, 'A ready message and generic Dock warning must not overlap.');
  assert.equal(primary.hidden, false); assert.equal(primary.textContent, 'The video is ready to play.');
  assert.equal(state.state, 'manual-play', 'Presentation must not invent playback success.');
});
check('Dock retains failed-playback fallback when the player has no visible message', () => {
  const start = projectionSource.indexOf('      const blocked = state &&');
  const end = projectionSource.indexOf('      // The same Back/Views owner', start);
  for (const primary of [null, { hidden: true, textContent: 'Hidden prior message' },
    { hidden: false, textContent: '  ' }]) {
    const notice = {}, state = { state: 'playback-error', message: 'Provider unavailable.' };
    const context = createContext({ state, player: { isTucked: () => false }, playbackNotice: notice,
      document: { querySelector: () => primary } });
    runInContext(projectionSource.slice(start, end), context, { timeout: 1000 });
    assert.equal(notice.hidden, false); assert.equal(notice.textContent, 'Provider unavailable.');
    state.state = 'playing';
    runInContext('(function(){' + projectionSource.slice(start, end) + '})()', context, { timeout: 1000 });
    assert.equal(notice.hidden, true);
  }
});
// The actual image source/selection/queue/Back functions run here with explicit
// DOM/provider adapters. Native decode/layout and browser input remain untested.
async function asyncCheck(name, fn) { await fn(); checks++; console.log('PASS ' + name); }
function fakeNode() {
  const classes = new Set();
  return { dataset: {}, scrollTop: 0, hidden: false, inert: false, isConnected: true,
    classList: { add: (...items) => items.forEach(x => classes.add(x)), remove: (...items) => items.forEach(x => classes.delete(x)),
      contains: x => classes.has(x), toggle: (x, on) => { if (on) classes.add(x); else classes.delete(x); } },
    replaceChildren(...items) { this.firstChild = this.firstElementChild = items[0] || null; },
    append(...items) { this.children = [...(this.children || []), ...items]; },
    removeAttribute(name) { if (name === 'data-hud-open') delete this.dataset.hudOpen; },
    focus() {}, querySelector: () => null, querySelectorAll: () => [], scrollTo() {} };
}
function imageRuntime() {
  const video = { video_id: 'synthetic-hpc-clip', title: 'Harmless clip' };
  const record = { foundup_id: 'hpc', canonical_foundup_id: 'hpc', videos: [video] };
  const canvas = fakeNode(), about = fakeNode(), stage = fakeNode(), frame = { id: 'same-provider' };
  canvas.replaceChildren(about); canvas.scrollTop = 90; stage.querySelector = selector => selector === 'video' ? null : frame;
  const context = createContext({ URL, AbortController, setTimeout, clearTimeout,
    CustomEvent: class { constructor(name, options) { this.name = name; this.detail = options?.detail; } },
    fixedVideoField: true, selectionEpoch: 1, catalogEpoch: 2, currentProjection: 'public', currentFieldScope: 'hpc',
    mallCatalog: [record], record, currentQueue: [video], currentIndex: 0, currentFoundUpId: 'hpc',
    isOpen: true, tucked: false, mallHidden: false, theater: false, floating: false, wikitube: true,
    contentView: 'canvas', imageCanvas: null, imageReturn: null, imageLoadAbort: null, imageLoadEpoch: 0,
    contentGeometry: null, docCanvasState: null, canvasLeafKey: 'hpc|hpc|synthetic-hpc-clip',
    retainedContent: null, retainedMedia: { video, identity: 'preserved-media' },
    selectionScopeContext: { foundupId: 'hpc', tileId: video.video_id, level: 2 },
    canvasResumePlayback: false, hudControlsOpen: false, hudResumePlayback: false,
    playbackStatus: { provider: 'youtube', videoId: video.video_id, state: 'paused' },
    scopedQueueQuery: 'original-query', railQuery: 'original-query', filteredIndices: null,
    memberQueueDock: { element: { hidden: false }, input: { value: 'original-query' } }, queueSearch: { value: '' },
    queueEmpty: {}, queueTrack: fakeNode(), canvasPane: canvas, stage, chatPane: fakeNode(), container: fakeNode(),
    viewerFrame: { getBoundingClientRect: () => ({ width: 640, height: 360 }), style: { setProperty() {}, removeProperty() {} } },
    documentCanvases: new Map(), document: { activeElement: about },
    chatEpoch: 0, chatContext: null, chatReturn: null, roomUnsubscribe: null,
    isPlaybackDisplayed: () => context.contentView === 'tv' && !context.hudControlsOpen && !context.mallHidden,
    playbackIntentEpoch: 0, autoplayRequested: false, memberAnimation: null, clearPlaybackTimers() {},
    ytPlayer: { pauseVideo() {} }, requestYouTubePlay() { context.plays++; context.playbackStatus.state = 'playing'; }, plays: 0,
    showHint() {}, resetChromeTimer() {}, syncCanvasPresentationControls() {}, updateFrameGripLabel() {}, ensureDOM() {}, esc: value => String(value || ''),
    returnToMall() { context.mallHidden = true; context.mallReturns++; return true; }, mallReturns: 0,
    close() { context.isOpen = false; }, renderRoom(result) { context.roomStatus = result.status; },
    window: { dispatchEvent() {}, getSelection: () => null, mallPlanes: {
      createAboutContent: () => about, createImageContent: async () => { context.factories++; return { node: fakeNode(), dispose: () => context.disposed++ }; }
    }, mallWaveRooms: { subscribe: () => () => {}, open: async () => ({ status: 'unavailable' }), close() {} } },
    factories: 0, disposed: 0, performance: { now: () => 1000 }, gestureClickBlockedUntil: 0,
    videoOptions: () => ({ fullVideoSwipeRight: 'next' }), TUCK_SWIPE_PX: 48,
    chromeTapHandlers: { onTap() {} }, syncTopBarButtons() {} });
  runInContext(actualFunction(fieldSource, 'canvasLeafProvider'), context, { timeout: 1000 });
  runInContext('getCanvasLeaf=canvasLeafProvider(record)', context);
  const names = ['isPublicDocItem', 'normalizeSelectionContext', 'admittedCanvasLeaf', 'imageLeafKey', 'currentImageValid',
    'cancelImageLoad', 'leaveImageCanvas', 'openImageCanvas', 'holdContentGeometry', 'resetContentView', 'setContentView',
    'pausePlayback', 'resumeMountedMedia', 'setHudOpen',
    'roomContext', 'openChat', 'closeChat', 'filterRail', 'renderRail', 'updateRailSelection', 'activeSequence',
    'nextVideo', 'prevVideo', 'goToVideo', 'selectVideo', 'handleRailClick', 'isHorizontalScrollTarget',
    'handlePlayerSwipeEnd', 'performAction', 'toggleSave'];
  runInContext(names.map(name => actualFunction(playerSource, name)).join('\n'), context, { timeout: 1000 });
  return { context, record, video, canvas, about, frame,
    call: expression => runInContext(expression, context, { timeout: 1000 }),
    flush: async () => { await new Promise(resolve => setImmediate(resolve)); } };
}
check('typed image provider admits only the pinned HPC image and preserves About default', () => {
  const h = imageRuntime(), leaf = h.call("admittedCanvasLeaf('image')");
  assert.equal(leaf.kind, 'image'); assert.equal(leaf.tileId, 'hpc-banner-public-image');
  assert.equal(leaf.image.bytes, 146984); assert.equal(leaf.image.path, '/member/hpc-banner.webp');
  assert.equal(h.call('admittedCanvasLeaf()').kind, 'about');
  assert.notEqual(h.call('imageLeafKey(admittedCanvasLeaf("image"))'), h.context.canvasLeafKey);
  h.context.selectionEpoch++; assert.equal(h.call("admittedCanvasLeaf('image')"), null);
});
check('singleton image frame label never promises advancing its retained video', () => {
  const attributes = {}, context = createContext({ imageCanvas: {}, floating: false,
    gestureGrip: { setAttribute: (name, value) => { attributes[name] = value; } },
    container: { classList: { contains: () => true } }, videoOptions: () => ({ fullVideoSwipeRight: 'next' }) });
  runInContext(actualFunction(playerSource, 'updateFrameGripLabel'), context, { timeout: 1000 });
  runInContext('updateFrameGripLabel()', context);
  assert.equal(attributes['aria-label'], 'Image controls; pinch to change view');
  assert.equal(context.gestureGrip.title, attributes['aria-label']);
  context.imageCanvas = null; runInContext('updateFrameGripLabel()', context);
  assert.equal(attributes['aria-label'], 'Video controls; swipe right for next video');
});
check('image scope, canonical identity, pin, active video and unknown source fail closed', () => {
  for (const mutate of [h => { h.record.canonical_foundup_id = 'classaction'; },
    h => { h.context.mallCatalog.push(h.record); },
    h => { h.context.currentFoundUpId = 'classaction'; }, h => { h.context.currentQueue = [{ video_id: h.video.video_id }]; },
    h => { const provider = h.context.getCanvasLeaf; h.context.getCanvasLeaf = (...args) => ({ ...provider(...args), sourceRevision: 'b'.repeat(40) }); },
    h => { const provider = h.context.getCanvasLeaf; h.context.getCanvasLeaf = (...args) => { const leaf = provider(...args); return { ...leaf, image: { ...leaf.image, path: 'https://example.invalid/private.webp' } }; }; }]) {
    const h = imageRuntime(); mutate(h); assert.equal(h.call("admittedCanvasLeaf('image')"), null);
  }
});
await asyncCheck('verified image mount reuses Canvas and cached node; Back preserves About/query/scroll and media', async () => {
  const h = imageRuntime();
  for (let cycle = 0; cycle < 3; cycle++) {
    const request = h.call("setContentView('images')"); assert.equal(typeof request.then, 'function');
    assert.equal(h.context.contentView, 'canvas'); assert.equal(h.context.imageCanvas, null, 'Accepted request is not a rendered image.');
    assert.equal(await request, true);
    assert.ok(h.context.imageCanvas); assert.equal(h.context.canvasPane.firstChild, h.context.imageCanvas.node);
    assert.equal(h.call('roomContext()').tileId, 'hpc-banner-public-image');
    assert.equal(h.call('roomContext()').sourceRevision, '8f7dbb210a7c912461b59b94626e44eb84859974');
    h.canvas.scrollTop = 55;
    h.call("performAction('back')");
    assert.equal(h.canvas.firstChild, h.about); assert.equal(h.canvas.scrollTop, 90);
    assert.equal(h.context.scopedQueueQuery, 'original-query'); assert.equal(h.context.memberQueueDock.input.value, 'original-query');
    assert.equal(h.context.currentQueue[0], h.video); assert.equal(h.context.stage.querySelector(), h.frame);
    assert.equal(h.context.playbackStatus.state, 'paused');
  }
  assert.equal(h.context.factories, 1, 'The same pinned edition reuses one verified image node.');
});
await asyncCheck('singleton image rail/query/swipes cannot select or save retained video', async () => {
  const h = imageRuntime(); h.call("setContentView('images')"); await h.flush();
  assert.match(h.context.queueTrack.innerHTML, /data-image-id="hpc-banner-public-image"/);
  assert.doesNotMatch(h.context.queueTrack.innerHTML, /data-index|data-video-id/);
  for (const action of ['nextVideo()', 'prevVideo()', 'goToVideo(0)', 'selectVideo(0)', 'toggleSave()']) assert.equal(h.call(action), false);
  h.context.memberQueueDock.input.value = 'no match'; h.call('filterRail()'); assert.equal(h.context.queueTrack.innerHTML, '');
  assert.equal(h.context.scopedQueueQuery, 'original-query');
  h.context.memberQueueDock.input.value = 'HPC'; h.call('filterRail()'); assert.match(h.context.queueTrack.innerHTML, /IMAGE/);
  const target = { closest: selector => selector.includes('video-player-canvas') ? target : null, scrollHeight: 1, clientHeight: 1 };
  h.context.target = target; h.call('handlePlayerSwipeEnd(140,0,target)'); h.call('handlePlayerSwipeEnd(-140,0,target)');
  assert.equal(h.context.currentIndex, 0); assert.equal(h.context.currentQueue[0], h.video);
});
await asyncCheck('image Chat remains unavailable, keeps image pin and returns same node; stale Back purges it', async () => {
  const h = imageRuntime(); h.call("setContentView('images')"); await h.flush(); const image = h.canvas.firstChild;
  h.canvas.scrollTop = 70;
  assert.equal(await h.call('openChat()'), false); assert.equal(h.context.roomStatus, 'unavailable');
  assert.equal(h.call('roomContext()').tileId, 'hpc-banner-public-image');
  assert.equal(h.call('closeChat()'), true); assert.equal(h.canvas.firstChild, image); assert.equal(h.canvas.scrollTop, 70);
  await h.call('openChat()'); h.context.selectionEpoch++;
  assert.equal(h.call('roomContext()'), null);
  assert.equal(h.call('closeChat()'), false); assert.equal(h.context.disposed, 1); assert.equal(h.context.mallReturns, 1);
});
await asyncCheck('a stale image reuse request purges its cached node instead of displaying a previous edition', async () => {
  const h = imageRuntime(); h.call("setContentView('images')"); await h.flush();
  h.context.catalogEpoch++;
  assert.equal(await h.call("setContentView('images')"), false);
  assert.equal(h.context.imageCanvas, null); assert.equal(h.context.documentCanvases.size, 0);
  assert.equal(h.context.disposed, 1); assert.equal(h.context.mallReturns, 1);
});
await asyncCheck('late image completion after another view or scope never replaces Canvas', async () => {
  for (const transition of ['view', 'scope']) {
    const h = imageRuntime(); let resolve;
    h.context.window.mallPlanes.createImageContent = () => new Promise(done => { resolve = done; });
    h.call("setContentView('images')");
    if (transition === 'view') h.call("setContentView('tv')"); else h.context.catalogEpoch++;
    resolve({ node: fakeNode(), dispose: () => h.context.disposed++ }); await h.flush();
    assert.equal(h.context.imageCanvas, null); assert.equal(h.context.disposed, 1);
    assert.equal(h.context.stage.querySelector(), h.frame);
  }
});
await asyncCheck('delayed image admission captures the latest reading/query state at verified mount', async () => {
  const h = imageRuntime(); let resolve;
  h.context.window.mallPlanes.createImageContent = () => new Promise(done => { resolve = done; });
  h.call("setContentView('images')");
  h.canvas.scrollTop = 150; h.context.scopedQueueQuery = 'changed-while-loading';
  h.context.memberQueueDock.input.value = 'changed-while-loading';
  resolve({ node: fakeNode(), dispose() {} }); await h.flush();
  h.call("performAction('back')");
  assert.equal(h.canvas.firstChild, h.about); assert.equal(h.canvas.scrollTop, 150);
  assert.equal(h.context.scopedQueueQuery, 'changed-while-loading');
  assert.equal(h.context.memberQueueDock.input.value, 'changed-while-loading');
});
await asyncCheck('existing HUD owns pause through delayed native ACK, verified image mount and Video return', async () => {
  const h = imageRuntime(); let resolve;
  h.context.contentView = 'tv'; h.context.playbackStatus.state = 'playing';
  h.context.window.mallPlanes.createImageContent = () => new Promise(done => { resolve = done; });
  h.call('setHudOpen(true)');
  const pending = h.call("setContentView('images')");
  // The provider acknowledges the HUD-owned pause after the image request.
  h.context.playbackStatus.state = 'paused'; h.context.playbackIntentEpoch++;
  assert.equal(h.context.hudControlsOpen, true); assert.equal(h.context.hudResumePlayback, true);
  resolve({ node: fakeNode(), dispose() {} }); assert.equal(await pending, true);
  assert.equal(h.context.canvasResumePlayback, true);
  h.call('setHudOpen(false)'); assert.equal(h.context.plays, 0, 'Closing HUD cannot play hidden media behind the image.');
  h.call('setHudOpen(true)'); h.call("setContentView('tv')"); h.call('setHudOpen(false)');
  assert.equal(h.context.plays, 1); assert.equal(h.context.playbackStatus.state, 'playing');
});
await asyncCheck('closing HUD cancels pending image; later explicit pause cancels without resuming', async () => {
  for (const explicitPause of [false, true]) {
    const h = imageRuntime(); let resolve;
    h.context.contentView = 'tv'; h.context.playbackStatus.state = 'playing';
    h.context.window.mallPlanes.createImageContent = () => new Promise(done => { resolve = done; });
    h.call('setHudOpen(true)'); const pending = h.call("setContentView('images')");
    h.context.playbackStatus.state = 'paused'; h.context.playbackIntentEpoch++;
    if (explicitPause) h.call('pausePlayback()'); else h.call('cancelImageLoad()');
    h.call('setHudOpen(false)');
    resolve({ node: fakeNode(), dispose: () => h.context.disposed++ }); assert.equal(await pending, false);
    assert.equal(h.context.imageCanvas, null); assert.equal(h.context.disposed, 1);
    assert.equal(h.context.plays, explicitPause ? 0 : 1);
  }
});

const planesSource = readFileSync(join(member, 'js/mall-planes.js'), 'utf8');
const approvedImageBytes = readFileSync(join(member, 'hpc-banner.webp'));
function imageFactoryRuntime({ corrupt = false, oversize = false, mime = 'image/webp', hangDecode = false } = {}) {
  const h = imageRuntime(), leaf = h.call("admittedCanvasLeaf('image')");
  let fetches = 0, created = 0, revoked = 0, canceled = 0;
  const bytes = oversize ? new Uint8Array(approvedImageBytes.length + 1) : new Uint8Array(approvedImageBytes); if (corrupt) bytes[0] ^= 1;
  const context = createContext({ crypto: webcrypto, Uint8Array, Blob, Promise,
    URL: { createObjectURL: () => { created++; return 'blob:harmless-vm'; }, revokeObjectURL: () => revoked++ },
    document: { createElement: tag => Object.assign(fakeNode(), tag === 'img' ? {
      naturalWidth: 1, naturalHeight: 1, decode: () => hangDecode ? new Promise(() => {}) : Promise.resolve()
    } : {}) },
    fetch: async (path, options) => {
      fetches++; assert.equal(path, '/member/hpc-banner.webp'); assert.equal(options.credentials, 'omit'); assert.equal(options.redirect, 'error');
      return { ok: true, redirected: false, headers: { get: () => mime },
        body: new ReadableStream({ start(controller) { controller.enqueue(bytes); if (!oversize) controller.close(); }, cancel() { canceled++; } }) };
    }, leaf, signal: null });
  runInContext(actualFunction(planesSource, 'createImageContent'), context, { timeout: 1000 });
  return { context, counts: () => ({ fetches, created, revoked, canceled }),
    render(signal) { context.signal = signal; return runInContext('createImageContent(leaf,signal)', context, { timeout: 1000 }); } };
}
await asyncCheck('actual image factory hashes real approved bytes; DOM adapter is not native image decode proof', async () => {
  const h = imageFactoryRuntime(); const entry = await h.render(new AbortController().signal);
  assert.equal(entry.node.dataset.imageId, 'hpc-banner-public-image'); assert.equal(h.counts().fetches, 1);
  assert.equal(entry.node.children[1].href, 'https://github.com/FOUNDUPS/Foundups-Agent/blob/8f7dbb210a7c912461b59b94626e44eb84859974/public/member/hpc-banner.webp');
  assert.equal(entry.node.children[2].draggable, false); entry.dispose(); assert.equal(h.counts().revoked, 1);
});
await asyncCheck('actual image factory rejects altered bytes/MIME and cancels pending decode without leaking Blob URL', async () => {
  for (const options of [{ corrupt: true }, { mime: 'text/html' }, { oversize: true }]) {
    const h = imageFactoryRuntime(options); await assert.rejects(h.render(new AbortController().signal));
    assert.equal(h.counts().created, 0);
    if (options.oversize) assert.equal(h.counts().canceled, 1);
  }
  const h = imageFactoryRuntime({ hangDecode: true }), controller = new AbortController(), work = h.render(controller.signal);
  while (!h.counts().created) await new Promise(resolve => setImmediate(resolve));
  controller.abort(); await assert.rejects(work); assert.equal(h.counts().revoked, 1);
});
console.log(JSON.stringify({ checks, mode: 'ACTUAL_PURE_FUNCTIONS_AND_HUD_GETTER', media_ui_cycles: 'NOT_EXECUTED', image_native_decode_layout: 'NOT_EXECUTED_DOM_ADAPTER_ONLY', live_backend: 'NOT_USED', network: false }));
