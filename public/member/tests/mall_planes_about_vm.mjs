/** Actual shared About owner/provider functions. No browser, live media or network. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const member = dirname(dirname(fileURLToPath(import.meta.url)));
const planesSource = readFileSync(join(member, 'js/mall-planes.js'), 'utf8');
const playerSource = readFileSync(join(member, 'js/mall-video-player.js'), 'utf8');
const fieldSource = readFileSync(join(member, 'js/mall-tile-field.js'), 'utf8');
let checks = 0;
function check(name, fn) { fn(); checks++; console.log('PASS ' + name); }
function actualFunction(source, name) {
  const start = new RegExp('^  (?:async )?function ' + name + '\\(', 'm').exec(source);
  assert.ok(start, name + ' exists in the actual owner');
  const rest = source.slice(start.index + start[0].length);
  const next = /^  (?:async )?function \w+\(/m.exec(rest);
  return source.slice(start.index, next ? start.index + start[0].length + next.index : undefined);
}
class Element {
  constructor() { this._html = ''; }
  set textContent(value) {
    this._html = String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
  }
  get innerHTML() { return this._html; }
  set innerHTML(value) { this._html = value; }
}
const video = { video_id: 'local-proof', title: 'Harmless local clip' };
const lane = { foundup_id: 'hpc', name: 'HPC', outcome: 'Public reading', solution: 'Shared stage', pain: 'Lost context', videos: [video] };
const document = {
  getElementById: id => ['foundupViewPlane', 'foundupViewBody'].includes(id) ? new Element() : null,
  createElement: () => new Element(), addEventListener() {}
};
const context = createContext({ document, window: {}, URL, currentQueue: [video], currentIndex: 0,
  currentFoundUpId: 'hpc', isOpen: true, tucked: false, retainedContent: null,
  selectionEpoch: 1, catalogEpoch: 1, currentProjection: 'default', currentFieldScope: null,
  mallCatalog: [lane], fixedVideoField: true });
runInContext(planesSource, context, { timeout: 1000 });
runInContext(actualFunction(fieldSource, 'canvasLeafProvider') + '\n' +
  actualFunction(playerSource, 'isPublicDocItem') + '\n' + actualFunction(playerSource, 'admittedCanvasLeaf'), context, { timeout: 1000 });
context.lane = lane;
runInContext('var getCanvasLeaf = canvasLeafProvider(lane);', context, { timeout: 1000 });
const gate = /canOpenCanvas:\s*(function\s*\(\)\s*\{[\s\S]*?\}),\r?\n/.exec(playerSource);
assert.ok(gate, 'actual public player Canvas gate exists');
runInContext('var actualCanvasGate = ' + gate[1], context, { timeout: 1000 });

check('shared planes export the About renderer before player activation', () => {
  assert.equal(typeof context.window.mallPlanes.createAboutContent, 'function');
  const html = readFileSync(join(member, 'index.html'), 'utf8');
  assert.ok(html.includes('id="foundupViewPlane"') && html.includes('id="foundupViewBody"'));
  assert.ok(html.indexOf('src="js/mall-planes.js') < html.indexOf('src="js/mall-video-player.js'));
});
check('verified HPC provider opens the existing shared Canvas gate', () => {
  assert.equal(runInContext('actualCanvasGate()', context, { timeout: 1000 }), true);
  assert.equal(runInContext('admittedCanvasLeaf().foundupId', context, { timeout: 1000 }), 'hpc');
});
check('cross-scope or stale provider cannot qualify an About Canvas', () => {
  context.currentFoundUpId = 'classaction';
  assert.equal(runInContext('actualCanvasGate()', context, { timeout: 1000 }), false);
  context.currentFoundUpId = 'hpc'; context.selectionEpoch++;
  assert.equal(runInContext('actualCanvasGate()', context, { timeout: 1000 }), false);
  context.selectionEpoch--;
});
check('About text uses the existing escape owner for title, tagline and all OSP fields', () => {
  const input = '<img src=x onerror=alert(1)><script>local test</script>';
  const article = context.window.mallPlanes.createAboutContent({ name: input, tagline: input, outcome: input, solution: input, pain: input });
  assert.equal(article.className, 'fv-about-content');
  assert.equal(article.innerHTML.includes('<img'), false); assert.equal(article.innerHTML.includes('<script'), false);
  assert.equal(article.innerHTML.match(/&lt;script&gt;/g).length, 5);
  for (const label of ['Outcome', 'Solution', 'Pain']) assert.ok(article.innerHTML.includes(label));
});
check('missing or blank About identity fails without creating another surface', () => {
  for (const input of [null, {}, { name: '' }, { name: ' ' }, { name: 12 }]) {
    assert.equal(context.window.mallPlanes.createAboutContent(input), null);
  }
});
check('approved root document bindings preserve the shell approval kind required by the player', () => {
  runInContext(actualFunction(fieldSource, 'buildPublicDocChildTiles'), context, { timeout: 1000 });
  context.payload = JSON.parse(readFileSync(join(member, 'discovery/docs/mall.public.json'), 'utf8'));
  const result = runInContext('buildPublicDocChildTiles(payload).map(function(tile){return {kind:tile.public_doc.scope_kind,accepted:isPublicDocItem(tile)};})', context, { timeout: 1000 });
  assert.equal(result.length, 5);
  assert.ok(result.every(item => item.kind === 'mall_shell' && item.accepted === true));
});
console.log(JSON.stringify({ checks, browser_video_about_video: 'NOT_EXECUTED', physical_device: 'NOT_EXECUTED', live_network: false }));
