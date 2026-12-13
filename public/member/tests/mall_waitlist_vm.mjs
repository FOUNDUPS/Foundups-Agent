/** Execute the actual member runtime waitlist & inviteGate logic in a Node VM.
 * Tests new and existing users, missing email, denied write/read, and retry
 * behavior without granting membership on waitlist states.
 */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const html = fs.readFileSync(path.join(here, '../index.html'), 'utf8');
const runtime = html.match(/<script type="module" id="memberRuntime">([\s\S]*?)<\/script>/)?.[1];
assert.ok(runtime, 'memberRuntime script must exist in public/member/index.html');
const script = new vm.Script(runtime.replace(/\bimport\(/g, '__import('), { filename: 'member/index.html#memberRuntime' });

const snapshot = data => ({ exists: () => data !== null, data: () => data });
const flush = async () => { for (let i = 0; i < 10; i++) await new Promise(resolve => setImmediate(resolve)); };

function harness(options = {}) {
  const page = new URL(options.url || 'https://foundups.com/member/');
  const location = {};
  for (const key of ['pathname', 'search', 'hash', 'hostname', 'origin']) {
    Object.defineProperty(location, key, { get: () => page[key] });
  }
  Object.defineProperty(location, 'href', {
    get: () => page.href, set: value => { page.href = value; },
  });
  location.replace = () => {};

  const state = { reads: [], writes: [], fetches: [], admissions: [], field: [] };
  const nodes = new Map();
  function node(id) {
    if (!nodes.has(id)) {
      nodes.set(id, {
        id,
        style: {},
        textContent: '',
        innerHTML: '',
        hidden: false,
        disabled: false,
        value: '',
        listeners: [],
        classList: { add() {}, remove() {} },
        addEventListener(type, handler) { this.listeners.push({ type, handler }); },
        async trigger(type) {
          for (const entry of this.listeners.filter(l => l.type === type)) {
            await entry.handler({ preventDefault() {} });
          }
        },
      });
    }
    return nodes.get(id);
  }
  for (const id of [
    'loadingState', 'memberArea', 'inviteGate', 'usernameModal', 'mallUserHandle',
    'mallTileField', 'overlayScrim', 'redDogBtn', 'foundupOverlay', 'foundupOverlayBody',
    'gateToggleInvite', 'gateToggleWaitlist', 'gateInvitePanel', 'gateWaitlistPanel',
    'gateWaitlistAlert', 'gateWaitlistConfirmed', 'gateWaitlistError', 'gateWaitlistErrorMsg',
    'gateWaitlistRetryBtn', 'gateUserEmail', 'gateWaitlistEmailText', 'gateWaitlistNoEmailText',
    'gateInviteStatus',
  ]) {
    node(id);
  }
  nodes.get('memberArea').style.display = 'none';
  nodes.get('inviteGate').style.display = 'none';
  nodes.get('usernameModal').style.display = 'none';

  const document = {
    visibilityState: 'visible',
    body: { classList: { add() {}, remove() {} }, appendChild() {} },
    getElementById: node,
    createElement: () => node('temporary'),
    querySelector: () => null,
    addEventListener() {},
  };

  const storage = new Map();
  const localStorage = {
    getItem: k => storage.get(k) ?? null,
    setItem: (k, v) => storage.set(k, v),
    removeItem: k => storage.delete(k),
  };
  const sessionStorage = { getItem: () => null, setItem() {}, removeItem() {} };

  const clerk = {
    user: options.user ?? null,
    load: async () => {},
    addListener() {},
  };

  const win = {
    location,
    document,
    localStorage,
    Clerk: clerk,
    FOUNDUPS_CLERK_APPEARANCE: {},
    mallVideoProjection: {
      resolve: () => null,
      hostScope: () => null,
      publicEntryPath: () => null,
      shouldLoadMemberAuth: () => true,
      isAdmissionRequest: () => false,
      resolveMember: () => null,
      resolveMemberEntry: () => null,
    },
    mallStateRestore: {
      rememberMemberVideoReturn() {},
      consumeProductReturn: () => null,
      consumeAdmissionIntent: () => null,
      restore() {},
      bindAutoSave() {},
    },
    mallTileField: {
      initialize(items) { state.field.push(['initialize', items]); },
    },
    mallPlanes: { setCatalog() {} },
    redDog: {
      setMemberAdmission(v) { state.admissions.push(v); },
      setIdentity() {},
      setFoundUps() {},
      setInvites() {},
      close() {},
    },
    addEventListener() {},
  };

  const fetch = async url => {
    state.fetches.push(url);
    return { ok: true, json: async () => [{ foundup_id: 'gotjunk_001' }], headers: { get: () => null } };
  };

  const modules = {
    'https://www.gstatic.com/firebasejs/11.4.0/firebase-app.js': { initializeApp: () => ({}) },
    '/js/firebase-runtime-config.js': { loadFirebaseRuntimeConfig: async () => ({}) },
    'https://www.gstatic.com/firebasejs/11.4.0/firebase-firestore.js': {
      getFirestore: () => ({}),
      doc: (_, collection, id) => ({ collection, id }),
      getDoc: async ref => {
        state.reads.push(ref);
        if (options.getDoc) return snapshot(await options.getDoc(ref));
        return snapshot(options.data ?? null);
      },
      setDoc: async (ref, payload, opts) => {
        if (options.setDoc) await options.setDoc(ref, payload, opts);
        state.writes.push({ ref, payload, opts });
      },
      collection: (_, name) => ({ name }),
      where: (field, op, value) => ({ field, op, value }),
      query: (collection, ...filters) => ({ collection, filters }),
      getDocs: async () => ({ empty: true, docs: [] }),
    },
  };

  const context = vm.createContext({
    window: win,
    document,
    localStorage,
    sessionStorage,
    fetch,
    URL,
    URLSearchParams,
    console: { log() {}, warn() {}, error() {} },
    setTimeout(callback, ms) { if (ms < 8000) queueMicrotask(callback); return 1; },
    clearTimeout() {},
    __import: async spec => {
      if (!modules[spec]) throw new Error('Unexpected import: ' + spec);
      return modules[spec];
    },
  });

  script.runInContext(context);
  return { state, nodes, win };
}

let passed = 0;
async function check(name, fn) {
  await fn();
  passed++;
  console.log('PASS', name);
}

await check('existing waitlist user sees confirmed waitlist without duplicate write or membership', async () => {
  const h = harness({
    user: { id: 'user_wait_1', primaryEmailAddress: { emailAddress: 'wait@example.com' } },
    data: { clerkUserId: 'user_wait_1', email: 'wait@example.com', inviteValidated: false },
  });
  await flush();
  assert.equal(h.nodes.get('inviteGate').style.display, 'flex');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');
  assert.equal(h.state.writes.length, 0);
  await h.nodes.get('gateToggleWaitlist').trigger('click');
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistAlert').style.display, 'none');
  assert.equal(h.nodes.get('gateUserEmail').textContent, 'wait@example.com');
  assert.equal(h.nodes.get('gateWaitlistEmailText').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistNoEmailText').style.display, 'none');
});

await check('existing admitted user enters Mall without waitlist gate', async () => {
  const h = harness({
    user: { id: 'user_ok_1', primaryEmailAddress: { emailAddress: 'ok@example.com' } },
    data: { clerkUserId: 'user_ok_1', inviteValidated: true, username: 'alpha', inviteCodes: [] },
  });
  await flush();
  assert.equal(h.nodes.get('inviteGate').style.display, 'none');
  assert.equal(h.nodes.get('memberArea').style.display, 'block');
  assert.equal(h.state.writes.length, 0);
});

await check('new user with email is written as waitlist-only without granting membership', async () => {
  const h = harness({
    user: { id: 'user_new_1', primaryEmailAddress: { emailAddress: 'new@example.com' } },
    data: null,
  });
  await flush();
  assert.equal(h.state.writes.length, 1);
  assert.equal(h.state.writes[0].payload.clerkUserId, 'user_new_1');
  assert.equal(h.state.writes[0].payload.email, 'new@example.com');
  assert.equal(h.state.writes[0].payload.inviteValidated, false);
  assert.equal(h.nodes.get('inviteGate').style.display, 'flex');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'none');
  assert.equal(h.nodes.get('gateUserEmail').textContent, 'new@example.com');
});

await check('new user with missing email writes empty email cleanly without granting membership', async () => {
  const h = harness({
    user: { id: 'user_noemail_1', primaryEmailAddress: null },
    data: null,
  });
  await flush();
  assert.equal(h.state.writes.length, 1);
  assert.equal(h.state.writes[0].payload.email, '');
  assert.equal(h.state.writes[0].payload.inviteValidated, false);
  assert.equal(h.nodes.get('inviteGate').style.display, 'flex');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistEmailText').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistNoEmailText').style.display, 'block');
});

await check('denied Firestore write hides waitlist success and surfaces error + retry', async () => {
  const h = harness({
    user: { id: 'user_denied_1', primaryEmailAddress: { emailAddress: 'denied@example.com' } },
    data: null,
    setDoc: async () => { throw new Error('Missing or insufficient permissions.'); },
  });
  await flush();
  assert.equal(h.state.writes.length, 0);
  assert.equal(h.nodes.get('inviteGate').style.display, 'flex');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistAlert').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistRetryBtn').disabled, false);
});

await check('denied Firestore read does not report false waitlist success', async () => {
  const h = harness({
    user: { id: 'user_read_err_1', primaryEmailAddress: { emailAddress: 'readerr@example.com' } },
    getDoc: async () => { throw new Error('Firestore read denied'); },
  });
  await flush();
  assert.equal(h.nodes.get('inviteGate').style.display, 'flex');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistAlert').style.display, 'block');
});

await check('retry keeps error when write fails again, then confirms waitlist without granting membership when write succeeds', async () => {
  let attempt = 0;
  const h = harness({
    user: { id: 'user_retry_1', primaryEmailAddress: { emailAddress: 'retry@example.com' } },
    data: null,
    setDoc: async () => {
      attempt++;
      if (attempt <= 2) throw new Error('permission-denied');
    },
  });
  await flush();
  assert.equal(attempt, 1);
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'block');

  // Retry 1: still denied
  await h.nodes.get('gateWaitlistRetryBtn').trigger('click');
  assert.equal(attempt, 2);
  assert.equal(h.state.writes.length, 0);
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistRetryBtn').disabled, false);
  assert.equal(h.nodes.get('memberArea').style.display, 'none');

  // Retry 2: succeeds, records waitlist entry without granting membership
  await h.nodes.get('gateWaitlistRetryBtn').trigger('click');
  assert.equal(attempt, 3);
  assert.equal(h.state.writes.length, 1);
  assert.equal(h.state.writes[0].payload.inviteValidated, false);
  assert.equal(h.nodes.get('gateWaitlistConfirmed').style.display, 'block');
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'none');
  assert.equal(h.nodes.get('gateWaitlistAlert').style.display, 'none');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');
});

await check('retry admits user cleanly if invite was validated before retry', async () => {
  let calls = 0;
  const h = harness({
    user: { id: 'user_retry_admit', primaryEmailAddress: { emailAddress: 'admit@example.com' } },
    getDoc: async () => {
      calls++;
      if (calls === 1) throw new Error('transient');
      return { clerkUserId: 'user_retry_admit', inviteValidated: true, username: 'beta', inviteCodes: [] };
    },
  });
  await flush();
  assert.equal(h.nodes.get('gateWaitlistError').style.display, 'block');
  assert.equal(h.nodes.get('memberArea').style.display, 'none');

  await h.nodes.get('gateWaitlistRetryBtn').trigger('click');
  assert.equal(h.nodes.get('inviteGate').style.display, 'none');
  assert.equal(h.nodes.get('memberArea').style.display, 'block');
});

console.log(`Mall waitlist runtime: ${passed} passed.`);
