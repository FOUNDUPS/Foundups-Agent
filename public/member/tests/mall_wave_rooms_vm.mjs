/** Actual local WAVE adapter. Synthetic rooms only, no live service or messages. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const directory = dirname(dirname(fileURLToPath(import.meta.url)));
const source = readFileSync(join(directory, 'js/mall-wave-rooms.js'), 'utf8');
const clone = value => JSON.parse(JSON.stringify(value));
const scope = { foundupId: 'classaction', tileId: 'classaction-readme', level: 2,
  sourceRevision: 'a'.repeat(40) };
let checks = 0;

async function check(name, action) {
  await action();
  checks++;
  console.log('PASS ' + name);
}

function runtime(href = 'http://127.0.0.1:8765/member/') {
  let now = 1000000;
  let nextTimer = 0;
  let network = 0;
  const timers = new Map();
  const window = { location: new URL(href) };
  runInNewContext(source, { window, URL, AbortController,
    Date: { now: () => now },
    setTimeout(callback, duration) { const id = ++nextTimer; timers.set(id, { callback, at: now + duration }); return id; },
    clearTimeout(id) { timers.delete(id); },
    fetch() { network++; throw Error('A room reader must not call a network service.'); } });
  return { api: window.mallWaveRooms, timers, network: () => network,
    now: () => now,
    advance(milliseconds) {
      now += milliseconds;
      for (const [id, timer] of [...timers]) {
        if (timer.at <= now) { timers.delete(id); timer.callback(); }
      }
    } };
}

function fixture(h, options = {}) {
  const state = { reads: 0, subscriptions: 0, unsubscribes: 0, signal: null,
    callback: null, permitted: true, revision: 'policy1', expiry: h.now() + 1000 };
  const allowed = options.scope || scope;
  const contextMatches = candidate => JSON.stringify(candidate) === JSON.stringify(allowed);
  function payload(context) {
    return { status: 'ready', context: clone(context), policyRevision: state.revision,
      expiresAt: state.expiry,
      room: { id: 'synthetic-room-a', title: 'Synthetic discussion',
        messages: [{ id: 'synthetic-message', text: 'Read-only test message.', author: 'Synthetic member' }] } };
  }
  const adapter = {
    getAvailability(context) {
      return { available: state.permitted && contextMatches(context),
        policyRevision: state.revision, expiresAt: state.expiry };
    },
    readRoom(context, request) {
      state.reads++;
      state.signal = request.signal;
      return options.read ? options.read(context, request, state, payload) : Promise.resolve(payload(context));
    },
    subscribe(context, callback) {
      state.subscriptions++;
      state.callback = callback;
      options.onSubscribe?.(context, callback);
      return () => { state.unsubscribes++; };
    }
  };
  return { adapter, state, payload };
}

await check('production has honest unavailable status and refuses local fixture registration', async () => {
  const h = runtime('https://play.foundups.com/member/');
  assert.equal(h.api.registerLocalAdapter(fixture(h).adapter), false);
  assert.deepEqual(clone(h.api.getAvailability(scope)), {
    available: false, reason: 'WAVE rooms are unavailable on this build.' });
  const opened = clone(await h.api.open(scope));
  assert.equal(opened.status, 'unavailable');
  assert.equal('room' in opened, false);
  assert.equal(h.network(), 0);
});

await check('a loopback fixture reads only its exact FoundUp, level, tile and revision', async () => {
  const h = runtime();
  const f = fixture(h);
  assert.equal(h.api.registerLocalAdapter(f.adapter), true);
  assert.equal(h.api.getAvailability(scope).available, true);
  const result = clone(await h.api.open(scope));
  assert.equal(result.status, 'ready');
  assert.deepEqual(result.context, scope);
  assert.equal(result.room.messages.length, 1);
  assert.equal(f.state.reads, 1);
  for (const patch of [{ foundupId: 'hpc' }, { level: 1 }, { tileId: 'another-document' },
    { sourceRevision: 'b'.repeat(40) }]) {
    const denied = clone(await h.api.open({ ...scope, ...patch }));
    assert.equal(denied.status, 'denied');
    assert.equal('room' in denied, false);
  }
  assert.equal(f.state.reads, 1);
  assert.equal(h.network(), 0);
});

await check('synthetic guest and ordinary member cannot claim a team grant in context', async () => {
  const h = runtime();
  const f = fixture(h);
  f.state.permitted = false;
  h.api.registerLocalAdapter(f.adapter);
  assert.equal((await h.api.open(scope)).status, 'denied');
  assert.equal((await h.api.open({ ...scope, role: 'team', authorized: true })).status, 'denied');
  assert.equal(f.state.reads, 0);
  f.state.permitted = true;
  assert.equal((await h.api.open(scope)).status, 'ready');
  assert.equal(f.state.reads, 1);
});

await check('malformed, inherited and accessor contexts reject before source lookup', async () => {
  const h = runtime();
  const f = fixture(h);
  h.api.registerLocalAdapter(f.adapter);
  let getters = 0;
  const accessor = { ...scope };
  Object.defineProperty(accessor, 'tileId', { get() { getters++; return scope.tileId; } });
  const invalid = [null, [], {}, Object.create(scope), accessor,
    { ...scope, foundupId: '__proto__' }, { ...scope, level: -1 }, { ...scope, level: 1.5 },
    { ...scope, tileId: 'https://example.com/private' }, { ...scope, tileId: '../private' },
    { ...scope, sourceRevision: 'main' }, { ...scope, caller: { paragraph: 7 } }];
  for (const input of invalid) assert.equal((await h.api.open(input)).status, 'denied');
  assert.equal(getters, 0);
  assert.equal(f.state.reads, 0);
});

await check('a late room from a different scope is denied without exposing its metadata', async () => {
  const h = runtime();
  const f = fixture(h, { read(context, _request, _state, payload) {
    return { ...payload(context), context: { ...context, foundupId: 'another-foundup' } };
  } });
  h.api.registerLocalAdapter(f.adapter);
  const result = clone(await h.api.open(scope));
  assert.equal(result.status, 'denied');
  assert.equal('room' in result, false);
  assert.equal(f.state.unsubscribes, 1);
});

await check('generation and abort prevent a pending result from replacing new scope', async () => {
  const h = runtime();
  let resolve;
  const f = fixture(h, { read(context, _request, _state, payload) {
    return new Promise(done => { resolve = () => done(payload(context)); });
  } });
  const emitted = [];
  h.api.subscribe(event => emitted.push(event));
  h.api.registerLocalAdapter(f.adapter);
  const pending = h.api.open(scope);
  const signal = f.state.signal;
  h.api.syncContext({ foundupId: 'hpc', tileId: 'hpc', level: 1 });
  assert.equal(signal.aborted, true);
  resolve();
  assert.equal((await pending).status, 'stale');
  assert.equal(emitted.some(event => event.status === 'ready'), false);
  assert.equal(f.state.unsubscribes, 1);
});

await check('revocation removes active room and rejects further reads', async () => {
  const h = runtime();
  const f = fixture(h);
  const events = [];
  h.api.registerLocalAdapter(f.adapter);
  h.api.subscribe(event => events.push(event));
  assert.equal((await h.api.open(scope)).status, 'ready');
  f.state.permitted = false;
  f.state.callback({ status: 'revoked', context: scope });
  assert.equal(events.at(-1).status, 'revoked');
  assert.equal('room' in events.at(-1), false);
  assert.equal(h.api.getAvailability(scope).available, false);
  assert.equal((await h.api.open(scope)).status, 'denied');
  assert.equal(f.state.reads, 1);
});

await check('cross-scope revocation cannot close a permitted active room', async () => {
  const h = runtime();
  const f = fixture(h);
  const events = [];
  h.api.registerLocalAdapter(f.adapter);
  h.api.subscribe(event => events.push(event));
  await h.api.open(scope);
  f.state.callback({ status: 'revoked', context: { ...scope, foundupId: 'hpc' } });
  assert.equal(events.at(-1).status, 'ready');
  h.api.close();
});

await check('expiry revokes the active room even without another interaction', async () => {
  const h = runtime();
  const f = fixture(h);
  const events = [];
  h.api.registerLocalAdapter(f.adapter);
  h.api.subscribe(event => events.push(event));
  await h.api.open(scope);
  assert.equal(h.timers.size, 1);
  h.advance(1000);
  assert.equal(events.at(-1).status, 'revoked');
  assert.equal('room' in events.at(-1), false);
  assert.equal(h.api.getAvailability(scope).available, false);
});

await check('changed policy while opening refuses the former room snapshot', async () => {
  const h = runtime();
  let resolve;
  const f = fixture(h, { read(context, _request, state, payload) {
    const result = payload(context);
    return new Promise(done => { resolve = () => { state.revision = 'policy2'; done(result); }; });
  } });
  h.api.registerLocalAdapter(f.adapter);
  const pending = h.api.open(scope);
  resolve();
  const result = clone(await pending);
  assert.equal(result.status, 'denied');
  assert.equal('room' in result, false);
});

await check('revocation during subscription rejects before reading and cleans up once', async () => {
  const h = runtime();
  const f = fixture(h, { onSubscribe(context, callback) { callback({ status: 'revoked', context }); } });
  h.api.registerLocalAdapter(f.adapter);
  assert.equal((await h.api.open(scope)).status, 'stale');
  assert.equal(f.state.reads, 0);
  assert.equal(f.state.unsubscribes, 1);
});

await check('closed sessions ignore late events and contain no room after Back', async () => {
  const h = runtime();
  const f = fixture(h);
  const events = [];
  h.api.registerLocalAdapter(f.adapter);
  h.api.subscribe(event => events.push(event));
  await h.api.open(scope);
  const callback = f.state.callback;
  const closed = h.api.close();
  assert.equal(closed.status, 'closed');
  assert.equal('room' in closed, false);
  assert.equal(h.timers.size, 0);
  callback({ status: 'revoked', context: scope });
  assert.equal(events.at(-1).status, 'closed');
  assert.equal(f.state.unsubscribes, 1);
});

await check('malformed room projections never emit attachments or indexed private fields', async () => {
  const cases = [
    payload => ({ ...payload, privateIndex: 'hidden' }),
    payload => ({ ...payload, room: { ...payload.room, attachments: ['private'] } }),
    payload => ({ ...payload, room: { ...payload.room, messages: [
      payload.room.messages[0], payload.room.messages[0] ] } }),
    payload => ({ ...payload, room: { ...payload.room, messages: [
      { ...payload.room.messages[0], text: 'x'.repeat(4001) } ] } }),
    payload => ({ ...payload, room: { ...payload.room, id: 'https://private.example/' } })
  ];
  for (const mutate of cases) {
    const h = runtime();
    const f = fixture(h, { read(context, _request, _state, payload) { return mutate(payload(context)); } });
    h.api.registerLocalAdapter(f.adapter);
    const result = clone(await h.api.open(scope));
    assert.equal(result.status, 'denied');
    assert.equal('room' in result, false);
  }
});

await check('observer snapshots cannot mutate state or leak between listeners', async () => {
  const h = runtime();
  const f = fixture(h);
  const events = [];
  h.api.registerLocalAdapter(f.adapter);
  const unsubscribe = h.api.subscribe(event => { if (event.room) event.room.title = 'mutated'; });
  h.api.subscribe(event => events.push(event));
  const result = clone(await h.api.open(scope));
  assert.equal(events.at(-1).room.title, 'Synthetic discussion');
  assert.equal(result.room.title, 'Synthetic discussion');
  unsubscribe();
  h.api.clearLocalAdapter();
  assert.equal((await h.api.open(scope)).status, 'unavailable');
  assert.equal(h.network(), 0);
});

await check('membership_required prompt blocks room read without network calls or leaked comments', async () => {
  const h = runtime();
  let reads = 0;
  h.api.registerLocalAdapter({
    getAvailability() { return { available: false, membershipRequired: true, membershipStatus: 'free' }; },
    readRoom() { reads++; return {}; },
    subscribe() { return () => {}; }
  });
  assert.equal(h.api.getAvailability(scope).membershipRequired, true);
  const opened = clone(await h.api.open(scope));
  assert.equal(opened.status, 'membership_required');
  assert.equal(opened.membershipStatus, 'free');
  assert.equal('room' in opened, false);
  assert.equal(reads, 0);
});

await check('writable WAVE room preserves room-scoped drafts, sends once idempotently, and clears on revocation', async () => {
  const h = runtime();
  const seenOps = new Set();
  const messages = [];
  const otherScope = { ...scope, tileId: 'other-tile' };
  const f = {
    getAvailability(context) {
      return { available: true, canWrite: true, policyRevision: 'w1', expiresAt: h.now() + 5000 };
    },
    readRoom(context) {
      return Promise.resolve({
        status: 'ready', context, policyRevision: 'w1', expiresAt: h.now() + 5000,
        room: { id: 'room_' + context.tileId, title: 'Tile room', canWrite: true, messages: clone(messages) }
      });
    },
    sendComment(context, opts) {
      if (!seenOps.has(opts.clientOpId)) {
        seenOps.add(opts.clientOpId);
        messages.push({ id: 'm_' + messages.length, author: 'member_a', text: opts.text });
      }
      return Promise.resolve({
        ok: true,
        messageId: 'm_0',
        room: { id: 'room_' + context.tileId, title: 'Tile room', canWrite: true, messages: clone(messages) }
      });
    },
    subscribe() { return () => {}; }
  };
  h.api.registerLocalAdapter(f);
  const opened = clone(await h.api.open(scope));
  assert.equal(opened.status, 'ready');
  assert.equal(opened.room.canWrite, true);
  assert.equal(h.api.saveDraft('Unsent tile note', scope), true);
  assert.equal(h.api.saveDraft('Other tile draft', otherScope), true);
  assert.equal(h.api.getDraft(scope), 'Unsent tile note');
  assert.equal(h.api.getDraft(otherScope), 'Other tile draft');

  const first = await h.api.sendComment('Verified member comment', { clientOpId: 'op-123' });
  const retry = await h.api.sendComment('Verified member comment', { clientOpId: 'op-123' });
  assert.equal(first.ok, true);
  assert.equal(retry.ok, true);
  assert.equal(messages.length, 1);
  assert.equal(h.api.getDraft(scope), '');
  assert.equal(h.api.getDraft(otherScope), 'Other tile draft');

  // Revocation purges drafts and active room
  h.api.saveDraft('Sensitive draft', scope);
  h.advance(6000);
  assert.equal(h.api.getDraft(scope), '');
});

console.log(JSON.stringify({ checks, live_backend: 'UNAVAILABLE', live_messages_sent: 0,
  fixture_only: true, origin_permissions_changed: false }));
