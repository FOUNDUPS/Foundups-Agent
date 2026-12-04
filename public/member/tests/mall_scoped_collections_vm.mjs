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

function runtime(fetcher = async path => ({ ok: true, json: async () => path.includes('classaction') ? caDocs : rootDocs })) {
  const renders = [], history = [], opens = [], restored = [];
  const wrapper = { scrollTop: 240, scrollLeft: 0, style: {}, isConnected: true,
    classList: { contains: () => false }, getBoundingClientRect: () => ({ top: 0 }),
    scrollTo({ top, left }) { this.scrollTop = top; this.scrollLeft = left; } };
  const win = { history: { state: null,
    pushState(state) { this.state = state; history.push(copy(state)); },
    replaceState(state) { this.state = state; }, back() { history.push('back'); } },
    mallVideoPlayer: { open: (...args) => opens.push(args), close() {} },
    mallStateRestore: { save() {} }, mallWaveRooms: { close() {} },
    location: new URL('https://play.foundups.com/member/'), addEventListener() {} };
  const context = { window: win, document: { activeElement: null }, fetch: fetcher,
    console: { log() {}, warn() {} }, URL, URLSearchParams, setTimeout, clearTimeout };
  // Only test hooks are injected. The production collection, hydration, queue,
  // return and provider functions below execute unchanged from the actual file.
  const hooks = `
    window.collectionTest = {
      setup: function(wrapper, renders, restored) {
        entityPortraitField = true; layoutMode = 'grid';
        mallCatalog = [{foundup_id:'classaction',name:'ClassAction'}, {foundup_id:'hpc', name:'HPC'}];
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
      root: function(){return {foundupId:'mall',tileId:'mall',level:0};}
    };
  `;
  runInNewContext(source.replace(/\}\)\(\);\s*$/, hooks + '\n})();'), context);
  win.collectionTest.setup(wrapper, renders, restored);
  return { api: win.mallTileField, t: win.collectionTest, wrapper, renders, history, opens, restored };
}

await check('ClassAction All has four approved documents and two synthetic cases', async () => {
  const h = runtime(); assert.equal(h.t.enter(), true); await h.t.ready();
  const children = copy(h.t.visible());
  assert.deepEqual(children.filter(x => x.public_doc).map(x => x.public_doc.doc_id), caDocs.documents.map(x => x.doc_id));
  assert.equal(children.filter(x => /_synth_case_/.test(x.foundup_id)).length, 2);
  assert.equal(children.some(x => /_synth_doc_/.test(x.foundup_id)), false);
  assert.equal(children.filter(x => x.locked_team_surface).length, 1);
});

await check('Documents and Cases stay inside the active child scope and clear queries', async () => {
  const h = runtime(); h.t.enter(); await h.t.ready();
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

console.log(JSON.stringify({ checks, browser_layout: 'NOT_TESTED', server_authorization: 'UNCHANGED_NOT_TESTED', live_network: false }));
