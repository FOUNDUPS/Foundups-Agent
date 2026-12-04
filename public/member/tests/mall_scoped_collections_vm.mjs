/** Actual collection/state functions, with rendering and browser geometry stubbed.
 * No network, browser, server authorization or physical-device claims.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const member = dirname(dirname(fileURLToPath(import.meta.url)));
const source = readFileSync(join(member, 'js/mall-tile-field.js'), 'utf8');
const rootDocs = JSON.parse(readFileSync(join(member, 'discovery/docs/mall.public.json'), 'utf8'));
const caDocs = JSON.parse(readFileSync(join(member, 'discovery/docs/classaction.public.json'), 'utf8'));
const copy = value => JSON.parse(JSON.stringify(value));
let checks = 0;
async function check(name, fn) { await fn(); console.log('PASS ' + name); checks++; }

const localCases = [{ id: 'alpha', title: 'Synthetic Case Alpha', description: 'Harmless local test only.' },
  { id: 'beta', title: 'Synthetic Case Beta', description: 'Second harmless local test only.' }];
const caScope = { foundupId: 'classaction', tileId: 'classaction', level: 1 };

function runtime(fetcher = async path => ({ ok: true, json: async () => path.includes('classaction') ? caDocs : rootDocs }), origin = 'https://play.foundups.com') {
  const renders = [], history = [], opens = [], restored = [];
  const wrapper = { scrollTop: 240, scrollLeft: 0, style: {}, isConnected: true,
    classList: { contains: () => false }, getBoundingClientRect: () => ({ top: 0 }),
    scrollTo({ top, left }) { this.scrollTop = top; this.scrollLeft = left; } };
  const win = { history: { state: null,
    pushState(state) { this.state = state; history.push(copy(state)); },
    replaceState(state) { this.state = state; }, back() { history.push('back'); } },
    mallVideoPlayer: { open: (...args) => opens.push(args), close() {} },
    mallStateRestore: { save() {} }, mallWaveRooms: { close() {} },
    mallVideoProjection: { getRegisteredScope: id => id === 'classaction' ? { id, publicVideoScope: false, workspacePath: '/f/classaction' } : null },
    location: new URL(origin + '/member/'), addEventListener() {} };
  const context = { window: win, document: { activeElement: null }, fetch: fetcher,
    console: { log() {}, warn() {} }, URL, URLSearchParams, setTimeout, clearTimeout };
  // Only test hooks are injected. The production collection, hydration, queue,
  // return and provider functions below execute unchanged from the actual file.
  const hooks = `
    window.collectionTest = {
      setup: function(wrapper, renders, restored) {
        entityPortraitField = true; layoutMode = 'grid';
        mallCatalog = [{foundup_id:'classaction',canonical_foundup_id:'classaction',routing_prefix:'/f/classaction',name:'ClassAction'}, {foundup_id:'hpc',canonical_foundup_id:'hpc',name:'HPC'}];
        fullCatalog = mallCatalog.slice(); entityRenderedCount = 12;
        tileFieldWrapper = wrapper; tileField = {querySelector:function(){return null;}};
        renderTiles = function(){ renders.push(getExpandedItems().map(function(x){return x.foundup_id;})); };
        bindInteractions = function(){}; syncSelectedControls = function(){};
        restorePlayerCaller = function(caller){ restored.push(caller); wrapper.scrollTop=caller.scrollTop; return null; };
        getTileElement = function(){return null;}; captureRowOffsets=function(){return {};};
      },
      enter: function(){return openEntityChildren(0, {pushHistory:false});},
      ready: function(){return entityPublicDocsReady;},
      visible: function(){return getVisibleEntityContainerChildren();},
      activate: function(index){return openEntityChildItem(getVisibleEntityContainerChildren()[index], null);},
      state: function(){return {query:entityContainerQuery,collection:entityContentCollection,root:rootCanvasActive,epoch:selectionEpoch};},
      cancel: cancelEntitySelection,
      provider: canvasLeafProvider,
      setCatalog: function(records){mallCatalog=records;},
      invalidate: function(){selectionEpoch++;},
      graph: function(tiles, focus, leaf, stack){fractalGraph={tiles:tiles};fractalTiles=tiles;currentFocusTileId=focus;activeLeafTileId=leaf;navigationStack=stack||[];},
      root: function(){return {foundupId:'mall',tileId:'mall',level:0};}
    };
  `;
  runInNewContext(source.replace(/\}\)\(\);\s*$/, hooks + '\n})();'), context);
  win.collectionTest.setup(wrapper, renders, restored);
  return { api: win.mallTileField, t: win.collectionTest, wrapper, renders, history, opens, restored };
}

await check('production ClassAction All has approved documents and generic lock but no demo cases', async () => {
  const h = runtime(); assert.equal(h.t.enter(), true); await h.t.ready();
  const children = copy(h.t.visible());
  assert.deepEqual(children.filter(x => x.public_doc).map(x => x.public_doc.doc_id), caDocs.documents.map(x => x.doc_id));
  assert.equal(children.filter(x => /_synth_case_/.test(x.foundup_id)).length, 0);
  assert.equal(children.some(x => /_synth_doc_/.test(x.foundup_id)), false);
  assert.equal(children.filter(x => x.locked_team_surface).length, 1);
  await h.api.setContentCollection('cases'); assert.equal(h.t.visible().length, 0);
  assert.equal(source.includes('classaction_synth_case_alpha'), false);
  assert.equal(source.includes('Synthetic Document Index'), false);
});

await check('Documents and Cases stay inside the active child scope and clear queries', async () => {
  const h = runtime(undefined, 'http://127.0.0.1');
  assert.equal(h.api.registerLocalChildFixtures(caScope, localCases), true);
  h.t.enter(); await h.t.ready();
  await h.api.searchCatalog('Overview');
  assert.ok(h.t.visible().length < 7);
  assert.equal(await h.api.setContentCollection('documents'), true);
  assert.equal(h.t.state().query, ''); assert.equal(h.t.visible().length, 4);
  assert.ok(h.t.visible().every(x => x.public_doc));
  assert.equal(await h.api.setContentCollection('cases'), true);
  assert.equal(h.t.visible().length, 2); assert.ok(h.t.visible().every(x => /_synth_case_/.test(x.foundup_id)));
  assert.deepEqual(copy(h.api.getContentScopeContext()), { foundupId: 'classaction', tileId: 'classaction', level: 1 });
  assert.equal(await h.api.setContentCollection('all'), true); assert.equal(h.t.visible().length, 7);
});

await check('fixture injection is loopback-only and cannot assert another scope or authority', async () => {
  for (const origin of ['https://play.foundups.com', 'https://foundupscom--play-wave5-release-20261205-safe.web.app', 'http://localhost.example.invalid']) {
    const h = runtime(undefined, origin);
    assert.equal(h.api.registerLocalChildFixtures(caScope, localCases), false);
    h.t.enter(); await h.t.ready(); assert.equal(h.t.visible().length, 5);
  }
  const h = runtime(undefined, 'http://localhost');
  for (const context of [{ ...caScope, tileId: 'hpc' }, { ...caScope, level: 0 }, { ...caScope, role: 'team' },
    { foundupId: 'hpc', tileId: 'hpc', level: 1 }, Object.create(caScope)]) {
    assert.equal(h.api.registerLocalChildFixtures(context, localCases), false);
  }
  for (const children of [[{ ...localCases[0], public_doc: {} }], [{ ...localCases[0], title: 'https://example.invalid' }],
    [{ ...localCases[0], locked_team_surface: {} }], [localCases[0], localCases[0]]]) {
    assert.equal(h.api.registerLocalChildFixtures(caScope, children), false);
  }
  let accessed = false;
  const context = { ...caScope }; Object.defineProperty(context, 'level', { get() { accessed = true; return 1; } });
  assert.equal(h.api.registerLocalChildFixtures(context, localCases), false); assert.equal(accessed, false);
});

await check('local fixtures never replace documents and are cleared by an empty injection', async () => {
  const h = runtime(undefined, 'http://localhost'); h.t.enter(); await h.t.ready();
  assert.equal(h.api.registerLocalChildFixtures(caScope, localCases), true); assert.equal(h.t.visible().length, 7);
  assert.equal(h.api.registerLocalChildFixtures(caScope, []), true); assert.equal(h.t.visible().length, 5);
  await h.api.setContentCollection('documents'); assert.equal(h.t.visible().length, 4);
});

await check('normal document activation uses the shared scoped document queue', async () => {
  const h = runtime(); h.t.enter(); await h.t.ready(); await h.api.setContentCollection('documents');
  assert.equal(h.t.activate(0), true);
  assert.equal(h.opens.length, 1); assert.equal(h.opens[0][0], 'classaction');
  assert.equal(h.opens[0][1].length, 4); assert.equal(h.opens[0][1][0].public_doc.doc_id, 'classaction-readme');
});

await check('root Canvas reuses the approved document field and Back restores root scroll', async () => {
  const h = runtime(); assert.deepEqual(copy(h.api.getContentScopeContext()), copy(h.t.root()));
  assert.equal(await h.api.setContentCollection('cases'), false);
  assert.equal(await h.api.setContentCollection('canvas'), true);
  assert.equal(h.t.state().root, true); assert.equal(h.t.visible().length, rootDocs.documents.length);
  assert.deepEqual(copy(h.api.getContentScopeContext()), copy(h.t.root()));
  h.t.activate(0); assert.equal(h.opens[0][0], 'mall'); assert.equal(h.opens[0][1].length, 5);
  h.wrapper.scrollTop = 800; h.api.returnEntityToMall();
  assert.equal(h.t.state().root, false); assert.equal(h.wrapper.scrollTop, 240);
  assert.equal(h.history.at(-1), 'back'); assert.equal(h.t.state().query, '');
});

await check('Back/Forward restoration does not push another root Canvas entry', async () => {
  const h = runtime(); assert.equal(await h.api.setContentCollection('canvas', { fromHistory: true }), true);
  assert.equal(h.history.length, 0);
});

await check('papers and all papers return the approved scoped set including a title without paper', async () => {
  const h = runtime(); await h.api.setContentCollection('canvas');
  const expected = rootDocs.documents.filter(x => x.collection === 'papers').map(x => x.doc_id);
  for (const query of ['papers', 'all papers']) {
    await h.api.searchCatalog(query);
    assert.deepEqual(copy(h.t.visible().map(x => x.public_doc.doc_id)), expected);
  }
  assert.ok(expected.includes('mall-fractal-paper'));
  assert.equal(rootDocs.documents.find(x => x.doc_id === 'mall-fractal-paper').title.toLowerCase().includes('paper'), false);
});

await check('scope change suppresses late root Canvas completion', async () => {
  let finish; const h = runtime(() => new Promise(resolve => { finish = resolve; }));
  const pending = h.api.setContentCollection('canvas');
  h.t.cancel(); finish({ ok: true, json: async () => rootDocs });
  assert.equal(await pending, false); assert.equal(h.t.state().root, false); assert.equal(h.renders.length, 0);
});

await check('unapproved or cross-scope projection cannot mount the root Canvas', async () => {
  for (const payload of [{ ...rootDocs, approval_status: 'PUBLIC' }, { ...caDocs }, { ...rootDocs, scope_kind: 'foundup' }]) {
    const h = runtime(async () => ({ ok: true, json: async () => payload }));
    assert.equal(await h.api.setContentCollection('canvas'), false); assert.equal(h.t.state().root, false);
  }
});

await check('late ClassAction response cannot overwrite a returned root field', async () => {
  let finish; const h = runtime(() => new Promise(resolve => { finish = resolve; }));
  h.t.enter(); const ready = h.t.ready(); h.api.returnEntityToMall({ fromHistory: true }); const count = h.renders.length;
  finish({ ok: true, json: async () => caDocs }); await ready;
  assert.equal(h.api.isEntityContainerScope(), false); assert.equal(h.renders.length, count);
});

await check('adopted HPC canvas provider rejects stale, duplicate and wrong video identity', () => {
  const h = runtime(); const video = { video_id: 'safe-clip', title: 'Synthetic clip' };
  const lane = { foundup_id: 'hpc', name: 'HPC', videos: [video] }; h.t.setCatalog([lane]);
  const provider = h.t.provider(lane);
  assert.equal(provider('safe-clip', video).kind, 'about');
  assert.equal(provider('safe-clip', { ...video }), null);
  lane.videos.push(video); assert.equal(provider('safe-clip', video), null); lane.videos.pop();
  h.t.setCatalog([lane, lane]); assert.equal(provider('safe-clip', video), null); h.t.setCatalog([lane]);
  h.t.invalidate(); assert.equal(provider('safe-clip', video), null);
});

await check('graph room identity follows canonical metadata and containment, preserving actual focus and depth', () => {
  const h = runtime();
  const tiles = {
    root: {}, hpc: { metadata: { foundup_id: 'hpc' }, parent_tile_id: 'root' },
    module: { parent_tile_id: 'hpc' }, passage: { parent_tile_id: 'module', metadata: { source_inspection: { source_revision: 'a'.repeat(40) } } },
    ca: { canonical_foundup_id: 'classaction', parent_tile_id: 'root' },
    caDoc: { parent_tile_id: 'ca' },
    verified: { metadata: { registry_verification: { registry_id: 'modules/foundups/hpc', owner_provenance: 'manifest_verified' } } }
  };
  h.t.graph(tiles, 'module', 'passage', [{ tileId: 'root' }, { tileId: 'hpc' }]);
  assert.deepEqual(copy(h.api.getContentScopeContext()), { foundupId: 'hpc', tileId: 'passage', level: 2, sourceRevision: 'a'.repeat(40) });
  h.t.graph(tiles, 'ca', 'caDoc', [{ tileId: 'root' }]);
  assert.deepEqual(copy(h.api.getContentScopeContext()), { foundupId: 'classaction', tileId: 'caDoc', level: 1 });
  h.t.graph(tiles, 'verified', null, []);
  assert.equal(h.api.getContentScopeContext().foundupId, 'hpc');
});

await check('shared links do not transfer room authority, and cyclic or unknown containment stays bounded', () => {
  const h = runtime();
  const tiles = { root: {}, hpc: { metadata: { foundup_id: 'hpc' } },
    shared: { parent_tile_id: 'root', dag_edges: { cross_links: ['ca'] }, display_name: 'ClassAction' },
    ca: { metadata: { foundup_id: 'classaction' } },
    a: { parent_tile_id: 'b' }, b: { parent_tile_id: 'a' },
    unknown: { metadata: { foundup_id: 'not_registered', registry_verification: { registry_id: 'modules/foundups/classaction', owner_provenance: 'title_guess' } } } };
  h.t.graph(tiles, 'shared', null, [{ tileId: 'hpc' }]);
  assert.deepEqual(copy(h.api.getContentScopeContext()), { foundupId: 'hpc', tileId: 'shared', level: 1 });
  h.t.graph(tiles, 'shared', null, []); assert.equal(h.api.getContentScopeContext().foundupId, 'mall');
  h.t.graph(tiles, 'a', null, []); assert.equal(h.api.getContentScopeContext().foundupId, 'mall');
  h.t.graph(tiles, 'unknown', null, []); assert.equal(h.api.getContentScopeContext().foundupId, 'mall');
});

console.log(JSON.stringify({ checks, browser_layout: 'NOT_TESTED', server_authorization: 'UNCHANGED_NOT_TESTED', live_network: false }));
