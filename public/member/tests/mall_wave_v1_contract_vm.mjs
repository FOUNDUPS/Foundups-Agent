/** Contract test bridging wave.v1 snapshots into public/member/js/mall-wave-rooms.js. */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const MEMBER_DIR = dirname(dirname(fileURLToPath(import.meta.url)));
const ROOMS_JS = readFileSync(join(MEMBER_DIR, 'js/mall-wave-rooms.js'), 'utf8');
const clone = (value) => JSON.parse(JSON.stringify(value));

let checks = 0;
async function check(name, action) {
  await action();
  checks += 1;
  console.log('PASS ' + name);
}

function bootRoomsRuntime(href = 'http://127.0.0.1:8765/member/') {
  let now = 2000000;
  let nextTimer = 0;
  let networkCalls = 0;
  const timers = new Map();
  const window = { location: new URL(href) };
  runInNewContext(ROOMS_JS, {
    window,
    URL,
    AbortController,
    Date: { now: () => now },
    setTimeout(callback, duration) {
      const id = ++nextTimer;
      timers.set(id, { callback, at: now + duration });
      return id;
    },
    clearTimeout(id) {
      timers.delete(id);
    },
    fetch() {
      networkCalls += 1;
      throw new Error('mall-wave-rooms must not invoke network fetch');
    },
  });
  return {
    api: window.mallWaveRooms,
    now: () => now,
    networkCalls: () => networkCalls,
    advance(ms) {
      now += ms;
      for (const [id, timer] of [...timers]) {
        if (timer.at <= now) {
          timers.delete(id);
          timer.callback();
        }
      }
    },
  };
}

/**
 * Bridge a wave.v1 WaveletSnapshot strictly to the projected mall-wave-rooms.js shape:
 * { id, title, messages: [{ id, text, author }] } with zero unprojected fields.
 */
function projectWaveV1SnapshotToRoom(snapshot) {
  const w = snapshot.wavelet;
  const roomId = `${w.tenant_id}_${w.thread_id}`.replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 80);
  const title = `${w.tenant_id} / ${w.context_resource_id} / ${w.audience_policy}`.slice(0, 120);
  const blipEntries = Array.isArray(snapshot.blips)
    ? snapshot.blips
    : Object.values(snapshot.blips || {});
  const messages = blipEntries.slice(0, 40).map((b, idx) => ({
    id: String(b.blip_id || b.id || `blip_${idx}`).replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 80),
    text: String(b.body ?? b.text ?? '').slice(0, 4000),
    author: String(b.author_id || b.author || 'anonymous').slice(0, 120),
  }));
  return { id: roomId, title, messages };
}

function makeWaveV1Bridge(runtime, entries) {
  const byKey = new Map();
  const drafts = new Map();

  function keyFor(ctx) {
    return JSON.stringify([ctx.foundupId, ctx.tileId, ctx.level, ctx.sourceRevision || '']);
  }

  for (const entry of entries) {
    byKey.set(keyFor(entry.context), {
      context: clone(entry.context),
      snapshot: clone(entry.snapshot),
      permitted: entry.permitted !== false,
      policyRevision: entry.policyRevision || 'wave_v1_rev_1',
      expiresAt: entry.expiresAt || (runtime.now() + 30000),
      subscribers: new Set(),
      unsubscribes: 0,
    });
  }

  const adapter = {
    getAvailability(context) {
      const rec = byKey.get(keyFor(context));
      if (!rec || !rec.permitted) {
        return { available: false, policyRevision: 'denied', expiresAt: runtime.now() };
      }
      return {
        available: true,
        policyRevision: rec.policyRevision,
        expiresAt: rec.expiresAt,
      };
    },
    readRoom(context) {
      const rec = byKey.get(keyFor(context));
      if (!rec || !rec.permitted) {
        return Promise.reject(new Error('DENIED'));
      }
      return Promise.resolve({
        status: 'ready',
        context: clone(context),
        policyRevision: rec.policyRevision,
        expiresAt: rec.expiresAt,
        room: projectWaveV1SnapshotToRoom(rec.snapshot),
      });
    },
    subscribe(context, callback) {
      const rec = byKey.get(keyFor(context));
      if (!rec) return () => {};
      rec.subscribers.add(callback);
      return () => {
        rec.unsubscribes += 1;
        rec.subscribers.delete(callback);
      };
    },
  };

  function draftKey(ctx, policy) {
    return `${keyFor(ctx)}::${policy}`;
  }

  return {
    adapter,
    saveDraft(ctx, policy, text) {
      const rec = byKey.get(keyFor(ctx));
      if (!rec || !rec.permitted) return false;
      drafts.set(draftKey(ctx, policy), String(text));
      return true;
    },
    readDraft(ctx, policy) {
      const rec = byKey.get(keyFor(ctx));
      if (!rec || !rec.permitted) return '';
      return drafts.get(draftKey(ctx, policy)) || '';
    },
    revoke(ctx) {
      const rec = byKey.get(keyFor(ctx));
      if (!rec) return;
      rec.permitted = false;
      const prefix = keyFor(ctx) + '::';
      for (const k of [...drafts.keys()]) {
        if (k.startsWith(prefix)) drafts.delete(k);
      }
      for (const cb of [...rec.subscribers]) {
        cb({ status: 'revoked', context: clone(ctx) });
      }
    },
    getRecord(ctx) {
      return byKey.get(keyFor(ctx));
    },
  };
}

const ctxAlpha = {
  foundupId: 'alpha_hub',
  tileId: 'tile:alpha_hub:overview',
  level: 1,
  sourceRevision: 'a'.repeat(40),
};
const ctxBeta = {
  foundupId: 'beta_lab',
  tileId: 'tile:beta_lab:notes',
  level: 2,
  sourceRevision: 'b'.repeat(40),
};

const snapAlpha = {
  schema_version: 'wave.v1',
  wavelet: {
    tenant_id: 'alpha_hub',
    context_resource_id: 'tile:alpha_hub:overview',
    audience_policy: 'member',
    thread_id: 'main',
    uri: 'wave://alpha_hub/tile:alpha_hub:overview/member/main',
  },
  version: 3,
  history_hash: 'c'.repeat(64),
  root_thread_id: 'main',
  participants: [
    { participant_id: 'member_1', kind: 'human', role: 'owner' },
    { participant_id: 'agent_0102_a', kind: 'agent_0102', role: 'curator' },
  ],
  blips: {
    blip_1: { blip_id: 'blip_1', author_id: 'member_1', body: 'Alpha wave v1 message' },
    blip_2: { blip_id: 'blip_2', author_id: 'agent_0102_a', body: 'Agent summary blip' },
  },
  threads: { main: { thread_id: 'main', blip_ids: ['blip_1', 'blip_2'] } },
};

const snapBeta = {
  schema_version: 'wave.v1',
  wavelet: {
    tenant_id: 'beta_lab',
    context_resource_id: 'tile:beta_lab:notes',
    audience_policy: 'steward',
    thread_id: 'design',
    uri: 'wave://beta_lab/tile:beta_lab:notes/steward/design',
  },
  version: 1,
  history_hash: 'd'.repeat(64),
  root_thread_id: 'design',
  participants: [{ participant_id: 'steward_1', kind: 'human', role: 'owner' }],
  blips: {
    blip_b1: { blip_id: 'blip_b1', author_id: 'steward_1', body: 'Beta steward message' },
  },
  threads: { design: { thread_id: 'design', blip_ids: ['blip_b1'] } },
};

await check('production play.foundups.com/member/ refuses registerLocalAdapter and returns unavailable', async () => {
  const rt = bootRoomsRuntime('https://play.foundups.com/member/');
  const bridge = makeWaveV1Bridge(rt, [{ context: ctxAlpha, snapshot: snapAlpha }]);
  assert.equal(rt.api.registerLocalAdapter(bridge.adapter), false);
  assert.deepEqual(clone(rt.api.getAvailability(ctxAlpha)), {
    available: false,
    reason: 'WAVE rooms are unavailable on this build.',
  });
  const opened = clone(await rt.api.open(ctxAlpha));
  assert.equal(opened.status, 'unavailable');
  assert.equal('room' in opened, false);
  assert.equal(rt.networkCalls(), 0);
});

await check('loopback wave.v1 bridge passes open and isolates drafts per context', async () => {
  const rt = bootRoomsRuntime('http://127.0.0.1:8765/member/');
  const bridge = makeWaveV1Bridge(rt, [
    { context: ctxAlpha, snapshot: snapAlpha },
    { context: ctxBeta, snapshot: snapBeta },
  ]);
  assert.equal(rt.api.registerLocalAdapter(bridge.adapter), true);

  const openedAlpha = clone(await rt.api.open(ctxAlpha));
  assert.equal(openedAlpha.status, 'ready');
  assert.equal(openedAlpha.room.id, 'alpha_hub_main');
  assert.equal(openedAlpha.room.title, 'alpha_hub / tile:alpha_hub:overview / member');
  assert.equal(openedAlpha.room.messages.length, 2);
  assert.deepEqual(Object.keys(openedAlpha.room).sort(), ['id', 'messages', 'title']);
  assert.deepEqual(Object.keys(openedAlpha.room.messages[0]).sort(), ['author', 'id', 'text']);

  assert.equal(bridge.saveDraft(ctxAlpha, 'member', 'Alpha unsent draft'), true);
  assert.equal(bridge.readDraft(ctxAlpha, 'member'), 'Alpha unsent draft');
  assert.equal(bridge.readDraft(ctxBeta, 'steward'), '');

  assert.equal(rt.api.syncContext(ctxBeta), true);
  const openedBeta = clone(await rt.api.open(ctxBeta));
  assert.equal(openedBeta.status, 'ready');
  assert.equal(openedBeta.room.id, 'beta_lab_design');
  assert.equal(bridge.saveDraft(ctxBeta, 'steward', 'Beta unsent draft'), true);

  // Returning to Alpha preserves Alpha's draft without leaking Beta's draft
  assert.equal(rt.api.syncContext(ctxAlpha), true);
  const reopenedAlpha = clone(await rt.api.open(ctxAlpha));
  assert.equal(reopenedAlpha.status, 'ready');
  assert.equal(bridge.readDraft(ctxAlpha, 'member'), 'Alpha unsent draft');
  assert.equal(bridge.readDraft(ctxBeta, 'steward'), 'Beta unsent draft');
  assert.equal(rt.networkCalls(), 0);
});

await check('mid-session revocation clears active room, wipes context draft, and blocks subsequent open', async () => {
  const rt = bootRoomsRuntime('http://127.0.0.1:8765/member/');
  const bridge = makeWaveV1Bridge(rt, [
    { context: ctxAlpha, snapshot: snapAlpha },
    { context: ctxBeta, snapshot: snapBeta },
  ]);
  const events = [];
  rt.api.registerLocalAdapter(bridge.adapter);
  rt.api.subscribe((ev) => events.push(ev));

  assert.equal((await rt.api.open(ctxAlpha)).status, 'ready');
  assert.equal(bridge.saveDraft(ctxAlpha, 'member', 'Sensitive alpha draft'), true);
  assert.equal(bridge.saveDraft(ctxBeta, 'steward', 'Intact beta draft'), true);

  // Mid-session revocation of Alpha
  bridge.revoke(ctxAlpha);
  const lastEvent = events.at(-1);
  assert.equal(lastEvent.status, 'revoked');
  assert.equal('room' in lastEvent, false);
  assert.equal(bridge.readDraft(ctxAlpha, 'member'), '');
  assert.equal(rt.api.getAvailability(ctxAlpha).available, false);

  const deniedReopen = clone(await rt.api.open(ctxAlpha));
  assert.equal(deniedReopen.status, 'denied');
  assert.equal('room' in deniedReopen, false);

  // Beta remains unaffected by Alpha revocation
  assert.equal(bridge.readDraft(ctxBeta, 'steward'), 'Intact beta draft');
  const openedBeta = clone(await rt.api.open(ctxBeta));
  assert.equal(openedBeta.status, 'ready');
});

await check('unprojected wave.v1 fields leaked onto room payload fail closed with denied', async () => {
  const rt = bootRoomsRuntime('http://127.0.0.1:8765/member/');
  const leakyAdapter = {
    getAvailability() {
      return { available: true, policyRevision: 'rev1', expiresAt: rt.now() + 5000 };
    },
    readRoom(context) {
      return Promise.resolve({
        status: 'ready',
        context: clone(context),
        policyRevision: 'rev1',
        expiresAt: rt.now() + 5000,
        room: {
          ...projectWaveV1SnapshotToRoom(snapAlpha),
          participants: snapAlpha.participants,
        },
      });
    },
    subscribe() {
      return () => {};
    },
  };
  assert.equal(rt.api.registerLocalAdapter(leakyAdapter), true);
  const res = clone(await rt.api.open(ctxAlpha));
  assert.equal(res.status, 'denied');
  assert.equal('room' in res, false);
});

console.log(JSON.stringify({ checks, suite: 'mall_wave_v1_contract_vm', passed: true }));
