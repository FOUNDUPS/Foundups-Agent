/** Real tab-activity owner; synthetic events only, with prohibited APIs trapped. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const memberRoot = dirname(dirname(fileURLToPath(import.meta.url)));
const source = readFileSync(join(memberRoot, 'js/mall-local-activity.js'), 'utf8');
const probeSource = readFileSync(join(memberRoot, 'js/mall-ux-friction.js'), 'utf8');
const ownerImport = "import { createOlderPageProbe } from './mall-ux-friction.js?v=30';";
assert.ok(source.includes(ownerImport), 'monitor uses the shipped probe');
const executable = (probeSource + '\n' + source.replace(ownerImport, '')).replace(/^export /gm, '');
const activityEvents = ['mallVideoPlayback', 'videoPlayerOpen', 'videoPlayerClose',
  'videoPlayerModeChange', 'videoPlayerTuck', 'videoPlayerSave', 'videoPlayerDismiss'];
const copy = value => JSON.parse(JSON.stringify(value));
let checks = 0;
function check(name, callback) { callback(); checks++; console.log('PASS ' + name); }

function runtime(snapshot = null) {
  const forbidden = [];
  const deny = name => () => { forbidden.push(name); throw Error('Forbidden activity side effect: ' + name); };
  const listeners = new Map();
  let snapshots = 0, clock = 0;
  const view = {
    performance: { now: () => clock },
    addEventListener(name, callback) {
      if (!listeners.has(name)) listeners.set(name, new Set());
      listeners.get(name).add(callback);
    },
    removeEventListener(name, callback) { listeners.get(name)?.delete(callback); },
    mallVideoPlayer: { getPlaybackSnapshot() { snapshots++; return snapshot; } },
    fetch: deny('view.fetch'), WebSocket: deny('WebSocket'), Worker: deny('Worker'),
    navigator: { mediaDevices: { getUserMedia: deny('getUserMedia') }, sendBeacon: deny('sendBeacon') },
    localStorage: { getItem: deny('storage read'), setItem: deny('storage write') },
    setTimeout: deny('timer'), setInterval: deny('polling')
  };
  const context = { fetch: deny('fetch'), WebSocket: view.WebSocket, Worker: view.Worker,
    navigator: view.navigator, localStorage: view.localStorage,
    setTimeout: view.setTimeout, setInterval: view.setInterval };
  // Strip ESM export syntax only; execute the unchanged function bodies in a
  // bounded VM without DOM, network, media, persistence, model or timer owners.
  runInNewContext(executable, context, { timeout: 1000 });
  const api = context.createLocalActivityMonitor(view);
  return { api, view, forbidden, context, tick(ms) { clock += ms; }, snapshots: () => snapshots,
    owner: () => context.createLocalActivityMonitor(view),
    count: name => listeners.get(name)?.size || 0,
    emit(name, detail) { for (const callback of [...(listeners.get(name) || [])]) callback({ type: name, detail }); } };
}

check('monitor is opt-in, has one owner per tab, and repeated enable never duplicates listeners', () => {
  const h = runtime({ videoId: 'HPC00000001', state: 'playing' });
  assert.equal(h.owner(), h.api);
  assert.equal(h.count('pagehide'), 1);
  assert.deepEqual(copy(h.api.getSnapshot()), { enabled: false, entries: [] });
  h.emit('mallVideoPlayback', { videoId: 'HPC00000001', state: 'playing' });
  assert.equal(h.api.getSnapshot().entries.length, 0);
  assert.equal(h.snapshots(), 0);
  h.api.setEnabled(true); h.api.setEnabled(true); h.api.setEnabled(true);
  assert.equal(h.snapshots(), 1);
  assert.equal(h.api.getSnapshot().entries.length, 1);
  for (const event of activityEvents) assert.equal(h.count(event), 1, event);
  h.api.setEnabled(false); h.api.setEnabled(false);
  for (const event of activityEvents) assert.equal(h.count(event), 0, event);
  assert.deepEqual(h.forbidden, []);
});

check('event values use a bounded field allowlist without invoking payload getters or serializers', () => {
  const h = runtime(); h.api.setEnabled(true);
  let getters = 0;
  const hostile = Object.create({ get videoId() { getters++; return 'HPC00000001'; } });
  for (const key of ['state', 'code', 'saved', 'privateText']) {
    Object.defineProperty(hostile, key, { enumerable: true, get() { getters++; throw Error('Payload getter'); } });
  }
  hostile.toJSON = () => { getters++; throw Error('Payload serializer'); };
  h.emit('mallVideoPlayback', hostile);
  h.emit('videoPlayerSave', { videoId: 'HPC00000001', state: 'paused', code: 153, saved: false,
    transcript: 'private fixture text', caption: 'discarded fixture caption', credential: 'discarded fixture value' });
  h.emit('videoPlayerOpen', { videoId: 'not-a-video-id', state: 'invented', code: 999, saved: 'true' });
  h.emit('unregistered-private-event', { videoId: 'HPC00000001' });
  const entries = copy(h.api.getSnapshot()).entries;
  assert.equal(getters, 0);
  assert.equal(entries.length, 3);
  assert.deepEqual(Object.keys(entries[0]).sort(), ['action', 'sequence', 'time']);
  assert.deepEqual(Object.keys(entries[1]).sort(), ['action', 'code', 'saved', 'sequence', 'state', 'time', 'videoId']);
  assert.equal(entries[1].saved, false);
  assert.equal(entries[1].code, 153);
  assert.deepEqual(Object.keys(entries[2]).sort(), ['action', 'sequence', 'time']);
  assert.equal(JSON.stringify(entries).includes('private fixture'), false);
  const canonicalStates = ['configuration', 'playback-error', 'client-identification',
    'timeout', 'continuity-unavailable', 'provider-state'];
  for (const state of canonicalStates) h.emit('mallVideoPlayback', { videoId: 'HPC00000001', state });
  assert.deepEqual(copy(h.api.getSnapshot()).entries.slice(3).map(entry => entry.state), canonicalStates,
    'Canonical provider failures must remain distinct in the local activity feed');
  assert.deepEqual(h.forbidden, []);
});

check('repeated playback snapshots deduplicate while changed state remains observable', () => {
  const h = runtime(); h.api.setEnabled(true);
  for (let i = 0; i < 25; i++) h.emit('mallVideoPlayback', {
    videoId: 'HPC00000001', state: 'playing', positionSeconds: i, providerPayload: { i }
  });
  assert.equal(h.api.getSnapshot().entries.length, 1);
  h.emit('mallVideoPlayback', { videoId: 'HPC00000001', state: 'paused' });
  h.emit('mallVideoPlayback', { videoId: 'HPC00000001', state: 'playing' });
  assert.deepEqual(copy(h.api.getSnapshot()).entries.map(e => e.state), ['playing', 'paused', 'playing']);
  assert.deepEqual(copy(h.api.getSnapshot()).entries.map(e => e.sequence), [1, 2, 3]);
  assert.deepEqual(h.forbidden, []);
});

check('history retains at most100 entries and consumers cannot mutate retained data', () => {
  const h = runtime(); h.api.setEnabled(true);
  for (let i = 0; i < 125; i++) h.emit('videoPlayerOpen', { videoId: 'HPC00000001' });
  const snapshot = h.api.getSnapshot();
  assert.equal(snapshot.entries.length, 100);
  assert.equal(snapshot.entries[0].sequence, 26);
  assert.equal(snapshot.entries.at(-1).sequence, 125);
  snapshot.entries[0].videoId = 'altered'; snapshot.entries.length = 0;
  assert.equal(h.api.getSnapshot().entries.length, 100);
  assert.equal(h.api.getSnapshot().entries[0].videoId, 'HPC00000001');
  h.api.clear();
  assert.equal(h.api.getSnapshot().enabled, true);
  assert.equal(h.api.getSnapshot().entries.length, 0);
  h.emit('mallVideoPlayback', { videoId: 'HPC00000001', state: 'playing' });
  assert.equal(h.api.getSnapshot().entries.length, 1);
  assert.deepEqual(h.forbidden, []);
});

check('pagehide detaches activity listeners; explicit re-enable remains single and bounded', () => {
  const h = runtime(); h.api.setEnabled(true);
  h.emit('videoPlayerOpen', { videoId: 'HPC00000001' });
  h.emit('pagehide', {});
  assert.equal(h.api.getSnapshot().enabled, false);
  for (const event of activityEvents) assert.equal(h.count(event), 0, event);
  h.emit('mallVideoPlayback', { videoId: 'HPC00000001', state: 'playing' });
  assert.equal(h.api.getSnapshot().entries.length, 1);
  h.api.setEnabled(true); h.api.setEnabled(true);
  for (const event of activityEvents) assert.equal(h.count(event), 1, event);
  assert.equal(h.count('pagehide'), 1);
  h.emit('videoPlayerClose', {});
  assert.equal(h.api.getSnapshot().entries.length, 2);
  assert.deepEqual(h.forbidden, []);
});

check('subscription snapshots are isolated and unsubscribe stops delivery', () => {
  const h = runtime(); const good = [];
  const off = h.api.subscribe(value => good.push(copy(value)));
  h.api.subscribe(value => { if (value.enabled) throw Error('Consumer failure'); });
  h.api.setEnabled(true);
  h.emit('videoPlayerOpen', { videoId: 'HPC00000001' });
  assert.equal(good.at(-1).entries.length, 1);
  good.at(-1).entries[0].videoId = 'changed';
  assert.equal(h.api.getSnapshot().entries[0].videoId, 'HPC00000001');
  const calls = good.length; off(); off();
  h.api.clear(); h.api.setEnabled(false);
  assert.equal(good.length, calls);
  assert.deepEqual(h.forbidden, []);
});

const scope = Symbol(), target = Symbol();
function cycle(h, serial, transform = rows => rows) {
  const rows = [
    { kind: 'request', surface: 'older-page' },
    { kind: 'intent', surface: 'older-page', gesture: 'scroll-touch' },
    { kind: 'page-result', surface: 'older-page', result: 'loaded' },
    { kind: 'departure', from: 'older-page', to: 'caller', cause: 'owner-confirmed-no-action' },
    { kind: 'return', from: 'caller', to: 'older-page', action: 'tap', explicit: true }
  ].map(row => ({ serial, scope, target, ...row }));
  for (const row of transform(rows)) h.api.observeSyntheticOlderPage(row);
}
function findings(h) { return h.api.getSnapshot().entries.filter(entry => entry.provenance); }

check('two complete distinct cycles qualify, duplicate callbacks and requests do not count twice', () => {
  const h = runtime(); h.api.setEnabled(true);
  cycle(h, 1); cycle(h, 1);
  assert.equal(findings(h).length, 0);
  cycle(h, 2, rows => rows.flatMap(row => [row, row]));
  const result = copy(findings(h));
  assert.equal(result.length, 1);
  assert.equal(result[0].interactionCost, null);
  assert.deepEqual(Object.keys(result[0]).sort(), [
    'action', 'confidence', 'interactionCost', 'precedingGesture', 'provenance', 'returnAction',
    'sequence', 'time', 'transition'
  ].sort());
  assert.equal(result[0].provenance, 'synthetic');
  assert.equal(result[0].confidence, 'advisory');
  assert.equal(result[0].precedingGesture, 'scroll-touch');
  assert.equal(result[0].returnAction, 'tap');
  cycle(h, 3); cycle(h, 4);
  assert.equal(findings(h).length, 1);
  h.tick(300000); cycle(h, 5); cycle(h, 6, rows => {
    Object.assign(rows.at(-1), { modeled: true, n: 2, d: 0.75, z: 1, r: 1 });
    return rows;
  });
  assert.equal(findings(h)[1].interactionCost, 6.5);
  assert.deepEqual(h.forbidden, []);
});

check('unmodeled, missing and invalid aggregates have unknown cost', () => {
  for (const input of [{ n: 2, d: 0.75, z: 1, r: 1 }, { modeled: true, n: 2 }, { modeled: true, n: 2, d: 0.75, z: 1 },
    { modeled: true, n: 2, d: NaN, z: 1, r: 1 }, { modeled: true, n: 2, d: 1, z: -1, r: 1 }]) {
    const h = runtime(); h.api.setEnabled(true); cycle(h, 1);
    cycle(h, 2, rows => { Object.assign(rows[4], input); return rows; });
    assert.equal(findings(h)[0].interactionCost, null);
  }
});
check('window departure clears behavior while preserving player observations', () => {
  const h = runtime(); h.api.setEnabled(true);
  h.emit('videoPlayerOpen', {}); cycle(h, 1); cycle(h, 2);
  h.emit('blur', {});
  assert.equal(findings(h).length, 0); assert.equal(h.api.getSnapshot().entries.length, 1);
});
const negatives = [
  ['conflicting duplicate request', rows => [rows[0], { ...rows[0], scope: Symbol() }, ...rows.slice(1)]],
  ['ambiguous gesture', rows => [rows[0], rows[1], { ...rows[1], gesture: 'scroll-key' }, ...rows.slice(2)]],
  ...['back', 'close', 'end', 'menu', 'background', 'foreground', 'reload', 'expired', 'unknown']
    .map(cause => [cause, rows => { rows[3].cause = cause; return rows; }]),
  ['missing intent', rows => rows.filter(row => row.kind !== 'intent')],
  ['request missing', rows => rows.slice(1)],
  ['page result missing', rows => rows.filter(row => row.kind !== 'page-result')],
  ['result exhausted', rows => { rows[2].result = 'end'; return rows; }],
  ['result failed', rows => { rows[2].result = 'failed'; return rows; }],
  ['different owner', rows => { rows[4].scope = Symbol(); return rows; }],
  ['different target', rows => { rows[4].target = Symbol(); return rows; }],
  ['wrong view', rows => { rows[4].to = 'video'; return rows; }],
  ['implicit return', rows => { rows[4].explicit = false; return rows; }],
  ['unknown return', rows => { rows[4].action = 'auto'; return rows; }],
  ['wrong source', rows => { rows[1].surface = 'menu'; return rows; }],
  ['unrelated scroll', rows => { rows[1].gesture = 'pointer-hover'; return rows; }],
  ['unscoped source', rows => rows.map(row => ({ ...row, target: undefined }))],
  ['missing departure', rows => rows.filter(row => row.kind !== 'departure')]
];
for (const [name, transform] of negatives) check('excluded: ' + name, () => {
  const h = runtime(); h.api.setEnabled(true);
  cycle(h, 1); cycle(h, 2, transform);
  assert.equal(findings(h).length, 0);
  assert.deepEqual(h.forbidden, []);
});

check('expired and interrupted chains, consent loss, and tab reload cannot combine visits', () => {
  for (const interrupt of [
    h => h.tick(60001), h => h.emit('blur', {}),
    h => h.api.observeSyntheticOlderPage({ kind: 'interrupt' }),
    h => h.api.clear(), h => { h.api.setEnabled(false); h.api.setEnabled(true); },
    h => { h.emit('pagehide', {}); h.api.setEnabled(true); }
  ]) {
    const h = runtime(); h.api.setEnabled(true);
    cycle(h, 1); interrupt(h); cycle(h, 2);
    assert.equal(findings(h).length, 0);
  }
  const h = runtime(); h.api.setEnabled(true);
  cycle(h, 1); cycle(h, 2, rows => {
    for (const row of rows.slice(0, 4)) h.api.observeSyntheticOlderPage(row);
    h.tick(15001);
    return rows.slice(4);
  });
  assert.equal(findings(h).length, 0);
  cycle(h, 3); cycle(h, 4); assert.equal(findings(h).length, 1);
  h.api.setEnabled(false); assert.equal(findings(h).length, 0);
});

check('off by default; unknown/private event fields and JS getters cannot enter a finding', () => {
  const h = runtime(); cycle(h, 1); cycle(h, 2); assert.equal(findings(h).length, 0);
  let reads = 0; h.api.setEnabled(true);
  const inject = rows => {
    rows.forEach(row => { row.text = 'private_marker'; row.path = 'private_marker';
      Object.defineProperty(row, 'sender', { get() { reads++; return 'private_marker'; } }); });
    Object.defineProperty(rows[4], 'modeled', { get() { reads++; return true; } });
    return rows;
  };
  cycle(h, 1, inject); cycle(h, 2, inject);
  assert.equal(reads, 0);
  assert.equal(JSON.stringify(findings(h)).includes('private_marker'), false);
  assert.equal(findings(h)[0].interactionCost, null);
  assert.deepEqual(h.forbidden, []);
});

// Exercise the actual install callback over a pre-existing v30 shell bucket.
// This models one CacheStorage transaction; a real PWA upgrade is a device gate.
{
  const sw = readFileSync(join(memberRoot, 'member-sw.js'), 'utf8');
  const handlers = new Map(), origin = 'https://mall.test', batches = [];
  const installed = new Map([['/member/js/mall-local-activity.js?v=30', 'prior']]);
  const bucket = { async addAll(requests) {
    batches.push(requests.map(req => ({ url: req.url, cache: req.cache, credentials: req.credentials })));
    for (const req of requests) installed.set(req.url.slice(origin.length), 'candidate');
  } };
  const caches = { async open(name) { assert.equal(name, 'pfmall-member-v30'); return bucket; } };
  const self = { location: { origin }, addEventListener: (kind, fn) => handlers.set(kind, fn), skipWaiting() {} };
  runInNewContext(sw, { self, caches, Request, URL }, { timeout: 1000 });
  let pending; handlers.get('install')({ waitUntil(job) { pending = job; } }); await pending;
  assert.equal(batches.length, 1);
  for (const path of ['mall-local-activity.js', 'mall-ux-friction.js']) {
    assert.equal(installed.get('/member/js/' + path + '?v=30'), 'candidate');
  }
  for (const request of batches[0]) {
    assert.equal(request.cache, 'reload'); assert.equal(request.credentials, 'omit');
  }
  checks++; console.log('PASS updated worker precaches owner and probe together over existing shell cache');
}

// Exercise the checked-in Open DAEmon change handler, including its async import,
// with a VM module resolver and DOM stand-ins. This is not a browser proof.
{
  const dock = readFileSync(join(memberRoot, 'js/mall-video-projection.js'), 'utf8');
  const start = dock.indexOf("daemonToggle.addEventListener('change', async () => {");
  const end = dock.indexOf('    const options = form.querySelector', start);
  assert.ok(start >= 0 && end > start);
  const handler = dock.slice(start, end);
  const imported = "import('/member/js/mall-local-activity.js?v=30')";
  assert.ok(handler.includes(imported));

  const h = runtime(), exposed = [];
  const doc = { createElement() { return node(); } };
  function node() {
    return { ownerDocument: doc, textContent: '', isConnected: true,
      closest: () => null, addEventListener() {}, setAttribute() {}, append(...items) { exposed.push(...items); },
      replaceChildren() {} };
  }
  const feed = node(), panel = { hidden: true };
  const toggle = { checked: false, addEventListener(event, handler) {
    assert.equal(event, 'change'); this.change = handler;
  } };
  runInNewContext('let activityMonitor, activityView;\n' + handler.replace(imported, 'resolveLocal()'), {
    daemonToggle: toggle, daemonPanel: panel, window: h.view, dialog: { querySelector: () => feed },
    placeOptions() {}, resolveLocal: async () => h.context
  }, { timeout: 1000 });
  toggle.checked = true; await toggle.change();
  assert.equal(panel.hidden, false); assert.equal(h.api.getSnapshot().enabled, true);
  cycle(h, 1); cycle(h, 2); assert.equal(findings(h).length, 1);
  assert.ok(exposed.some(n => n.textContent.includes('Live departure cause is unavailable')));
  assert.ok(exposed.some(n => n.textContent.includes('Modeled cost unknown')));
  toggle.checked = false; await toggle.change();
  assert.equal(panel.hidden, true); assert.equal(h.api.getSnapshot().enabled, false);
  assert.equal(findings(h).length, 0); assert.deepEqual(h.forbidden, []);
  checks++; console.log('PASS real Open DAEmon handler in VM with synthetic DOM and module resolver');
}

console.log(JSON.stringify({ checks, real_browser: 'UNEXECUTED', microphone: 'UNEXECUTED',
  model: 'UNEXECUTED', network_or_storage_calls: 0, synthetic_events_only: true }));
