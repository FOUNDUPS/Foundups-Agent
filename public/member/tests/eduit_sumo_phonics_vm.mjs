/**
 * Node VM E2E contract tests for EDUIT Sumo Phonics Interactive Tile (EDUIT-TILE-20261209).
 * Executes actual frontend source modules in an isolated Node VM without browser/backend.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createContext, runInContext } from 'node:vm';

const memberDir = dirname(dirname(fileURLToPath(import.meta.url)));
const sumoSource = readFileSync(join(memberDir, 'js/eduit-sumo-phonics.js'), 'utf8');
const fieldSource = readFileSync(join(memberDir, 'js/mall-tile-field.js'), 'utf8');
const playerSource = readFileSync(join(memberDir, 'js/mall-video-player.js'), 'utf8');

let checks = 0;
function check(name, fn) {
  fn();
  checks++;
  console.log('PASS ' + name);
}

function makeFakeElement(tag) {
  const el = {
    tagName: String(tag || 'div').toUpperCase(),
    className: '',
    dataset: {},
    attributes: {},
    children: [],
    hidden: false,
    disabled: false,
    tabIndex: 0,
    textContent: '',
    innerHTML: '',
    style: { setProperty() {}, removeProperty() {} },
    listeners: {},
    classList: {
      set: new Set(),
      add(...cls) { cls.forEach(c => this.set.add(c)); },
      remove(...cls) { cls.forEach(c => this.set.delete(c)); },
      toggle(c, force) {
        if (force === undefined) force = !this.set.has(c);
        if (force) this.set.add(c); else this.set.delete(c);
        return force;
      },
      contains(c) { return this.set.has(c); }
    },
    setAttribute(k, v) { this.attributes[k] = String(v); },
    getAttribute(k) { return this.attributes[k] ?? null; },
    append(...nodes) {
      for (const n of nodes) {
        if (typeof n === 'string') {
          this.children.push({ textContent: n });
        } else if (n) {
          n.parentNode = this;
          this.children.push(n);
        }
      }
    },
    appendChild(node) { this.append(node); return node; },
    replaceChildren(...nodes) {
      this.children = [];
      this.append(...nodes);
    },
    addEventListener(type, fn) {
      this.listeners[type] = this.listeners[type] || [];
      this.listeners[type].push(fn);
    },
    removeEventListener(type, fn) {
      this.listeners[type] = (this.listeners[type] || []).filter(f => f !== fn);
    },
    dispatchEvent(ev) {
      const e = Object.assign({ preventDefault() {}, stopPropagation() {}, target: this }, ev);
      for (const fn of this.listeners[e.type] || []) fn(e);
    },
    click() { this.dispatchEvent({ type: 'click' }); },
    focus() {},
    querySelectorAll(sel) {
      const out = [];
      const visit = node => {
        if (!node || typeof node !== 'object') return;
        if (sel.startsWith('[') && sel.endsWith(']')) {
          const inner = sel.slice(1, -1);
          const eqIdx = inner.indexOf('=');
          if (eqIdx === -1) {
            if (node.attributes && inner in node.attributes) out.push(node);
          } else {
            const k = inner.slice(0, eqIdx);
            const val = inner.slice(eqIdx + 1).replace(/^"|"$/g, '');
            if (k.startsWith('data-')) {
              const camel = k.slice(5).replace(/-([a-z])/g, (_, c) => c.toUpperCase());
              if (node.dataset && node.dataset[camel] === val) out.push(node);
            } else if (node.attributes && node.attributes[k] === val) {
              out.push(node);
            }
          }
        } else if (sel.startsWith('.')) {
          const cls = sel.slice(1);
          if (String(node.className || '').split(/\s+/).includes(cls)) out.push(node);
        }
        for (const c of node.children || []) visit(c);
      };
      visit(this);
      return out;
    },
    querySelector(sel) { return this.querySelectorAll(sel)[0] || null; }
  };
  return el;
}

function createBootedSumoContext() {
  const spoken = [];
  let cancelCount = 0;
  let oscStopped = 0;

  const speechSynthesis = {
    speak(utterance) { spoken.push(utterance); },
    cancel() { cancelCount++; }
  };
  class FakeUtterance {
    constructor(text) { this.text = text; }
  }
  class FakeAudioContext {
    constructor() { this.currentTime = 0; this.destination = {}; }
    createOscillator() {
      return {
        frequency: { setValueAtTime() {} },
        connect(dest) { return dest; },
        start() {},
        stop() { oscStopped++; },
        disconnect() {}
      };
    }
    createGain() {
      return {
        gain: { setValueAtTime() {}, exponentialRampToValueAtTime() {} },
        connect(dest) { return dest; }
      };
    }
    close() {}
  }

  const fakeDoc = {
    createElement: makeFakeElement,
    createTextNode(txt) { return { textContent: txt }; },
    documentElement: { dataset: {} },
    body: makeFakeElement('body')
  };

  const windowObj = {
    speechSynthesis,
    SpeechSynthesisUtterance: FakeUtterance,
    AudioContext: FakeAudioContext,
    location: { origin: 'https://play.foundups.com', hostname: 'play.foundups.com', pathname: '/member/', search: '' }
  };
  windowObj.window = windowObj;

  const ctx = createContext({
    window: windowObj,
    document: fakeDoc,
    Set,
    Map,
    Array,
    Object,
    String,
    Number,
    Boolean,
    JSON,
    Math,
    performance: { now: () => 0 }
  });

  runInContext(sumoSource, ctx);
  return {
    ctx,
    windowObj,
    api: windowObj.eduitSumoPhonics,
    spoken,
    getCancelCount: () => cancelCount,
    getOscStopped: () => oscStopped
  };
}

function extractActualFn(source, name) {
  const match = new RegExp('^  (?:async )?function ' + name + '\\(', 'm').exec(source);
  assert.ok(match, name + ' must exist in source');
  const rest = source.slice(match.index + match[0].length);
  const next = /^  (?:async )?function \w+\(/m.exec(rest);
  return source.slice(match.index, next ? match.index + match[0].length + next.index : undefined);
}

check('validates interactive leaf strictly for eduit:sumophonics and rejects non-eduit', () => {
  const { api } = createBootedSumoContext();
  assert.equal(api.validateInteractiveLeaf({
    kind: 'interactive',
    activityId: 'sumophonics',
    foundupId: 'eduit',
    tileId: 'eduit:sumophonics',
    rootScope: 'mall'
  }), true);
  assert.equal(api.validateInteractiveLeaf({
    kind: 'interactive',
    activityId: 'sumophonics',
    foundupId: 'hpc',
    tileId: 'eduit:sumophonics',
    rootScope: 'mall'
  }), false);
  assert.equal(api.validateInteractiveLeaf({
    kind: 'interactive',
    activityId: 'other',
    foundupId: 'eduit',
    tileId: 'eduit:sumophonics',
    rootScope: 'mall'
  }), false);
});

check('canvasLeafProvider emits interactive sumophonics leaf only for eduit', () => {
  const eduitRecord = {
    foundup_id: 'eduit',
    canonical_foundup_id: 'eduit',
    videos: [{ video_id: 'v1', title: 'EDUIT Video 1' }]
  };
  const hpcRecord = {
    foundup_id: 'hpc',
    canonical_foundup_id: 'hpc',
    videos: [{ video_id: 'v2', title: 'HPC Video 1' }]
  };
  const ctx = createContext({
    selectionEpoch: 1,
    catalogEpoch: 1,
    currentProjection: 'default',
    currentFieldScope: null,
    fixedVideoField: false,
    mallCatalog: [eduitRecord, hpcRecord]
  });
  runInContext(extractActualFn(fieldSource, 'canvasLeafProvider'), ctx);
  const eduitProvider = ctx.canvasLeafProvider(eduitRecord);
  const hpcProvider = ctx.canvasLeafProvider(hpcRecord);

  const eduitLeaf = eduitProvider('v1', eduitRecord.videos[0], 'interactive');
  assert.deepEqual(JSON.parse(JSON.stringify(eduitLeaf)), {
    kind: 'interactive',
    activityId: 'sumophonics',
    tileId: 'eduit:sumophonics',
    foundupId: 'eduit',
    rootScope: 'mall',
    title: 'Sumo Phonics'
  });
  assert.equal(hpcProvider('v2', hpcRecord.videos[0], 'interactive'), null);
});

check('admittedCanvasLeaf in mall-video-player admits interactive leaf only for eduit', () => {
  const { api } = createBootedSumoContext();
  const eduitVideo = { video_id: 'v1', title: 'EDUIT Intro' };
  const leafObj = {
    kind: 'interactive',
    activityId: 'sumophonics',
    tileId: 'eduit:sumophonics',
    foundupId: 'eduit',
    rootScope: 'mall'
  };
  const ctx = createContext({
    isOpen: true,
    tucked: false,
    mallHidden: false,
    currentFoundUpId: 'eduit',
    currentQueue: [eduitVideo],
    currentIndex: 0,
    getCanvasLeaf: (_id, _v, kind) => (kind === 'interactive' ? leafObj : null),
    window: { eduitSumoPhonics: api }
  });
  runInContext(extractActualFn(playerSource, 'admittedCanvasLeaf'), ctx);
  assert.equal(ctx.admittedCanvasLeaf('interactive').tileId, 'eduit:sumophonics');

  ctx.currentFoundUpId = 'hpc';
  assert.equal(ctx.admittedCanvasLeaf('interactive'), null);
});

check('six phoneme rounds use phonetic speech cues (not letter names), retry keeps turn, match advances once, complete & restart', () => {
  const { api, spoken, getCancelCount } = createBootedSumoContext();
  const session = api.createSession(null, {
    speechSynthesis: { speak: u => spoken.push(u), cancel: () => {} },
    SpeechSynthesisUtterance: function (t) { this.text = t; },
    AudioContext: null
  });

  const rounds = session.getRounds();
  assert.deepEqual(Array.from(rounds, r => r.letter), ['M', 'S', 'F', 'N', 'V', 'Z']);
  assert.deepEqual(Array.from(rounds, r => r.speechText), ['mmmm', 'ssss', 'ffff', 'nnnn', 'vvvv', 'zzzz']);

  session.playCue();
  assert.equal(spoken[0].text, 'mmmm');

  // Wrong choice does not advance roundIndex.
  const wrong = session.selectChoice('S');
  assert.equal(wrong.matched, false);
  assert.equal(session.getState().roundIndex, 0);
  assert.equal(session.getState().status, 'retry');
  assert.equal(session.getState().attempts, 1);

  // Correct choices advance one by one through all 6 rounds.
  for (let i = 0; i < rounds.length; i++) {
    const res = session.selectChoice(rounds[i].letter);
    assert.equal(res.matched, true);
    assert.equal(res.complete, i === rounds.length - 1);
  }
  assert.equal(session.getState().status, 'complete');
  assert.equal(session.getState().matchedLetters.length, 6);

  // Restart resets cleanly.
  session.restart();
  assert.equal(session.getState().status, 'playing');
  assert.equal(session.getState().roundIndex, 0);
  assert.equal(session.getState().matchedLetters.length, 0);
});

check('quiet mode suppresses audio and cancels pending TTS immediately', () => {
  const { api, spoken, getCancelCount, getOscStopped } = createBootedSumoContext();
  const session = api.createSession();
  session.playCue();
  assert.equal(spoken.length, 1);
  const cancelsBefore = getCancelCount();

  session.setQuietMode(true);
  assert.ok(getCancelCount() > cancelsBefore);
  assert.ok(getOscStopped() >= 1);
  assert.equal(session.playCue(), false);
  assert.equal(spoken.length, 1);
});

check('DOM mount supports keyboard letters, replay (R), Escape exit with speech cancel, and turn-state retention', () => {
  const { api, spoken, getCancelCount } = createBootedSumoContext();
  const host = makeFakeElement('div');
  let latestState = null;
  let exitReason = null;

  const mounted = api.mount(host, {
    onStateChange: st => { latestState = st; },
    onExit: info => { exitReason = info.reason; }
  });

  // Press R to replay sound.
  mounted.node.dispatchEvent({ type: 'keydown', key: 'r' });
  assert.equal(spoken.length, 1);
  assert.equal(spoken[0].text, 'mmmm');

  // Press wrong letter S -> stays on round 0.
  mounted.node.dispatchEvent({ type: 'keydown', key: 's' });
  assert.equal(latestState.roundIndex, 0);
  assert.equal(latestState.status, 'retry');

  // Press matching letter M -> advances to round 1 (S).
  mounted.node.dispatchEvent({ type: 'keydown', key: 'm' });
  assert.equal(latestState.roundIndex, 1);
  assert.equal(latestState.matchedLetters.join(','), 'M');

  // Escape stops speech and invokes clean exit.
  const cancelsBefore = getCancelCount();
  mounted.node.dispatchEvent({ type: 'keydown', key: 'Escape' });
  assert.ok(getCancelCount() > cancelsBefore);
  assert.equal(exitReason, 'escape');

  // Remount with retained state restores round 1 cleanly.
  const host2 = makeFakeElement('div');
  const remounted = api.mount(host2, { state: latestState });
  assert.equal(remounted.getState().roundIndex, 1);
  assert.equal(remounted.getState().matchedLetters.join(','), 'M');
  remounted.dispose();
});

check('mall-video-player back/close/returnToMall cancels interactive audio and restores focus to eduit tile', () => {
  let stopAudioCalls = 0;
  let disposeCalls = 0;
  let returnToMallCalls = 0;
  let restoredFocus = false;
  const fakeTile = {
    isConnected: true,
    dataset: { foundupId: 'eduit' },
    focus() { restoredFocus = true; }
  };
  const ctx = createContext({
    isOpen: true,
    mallHidden: false,
    contentView: 'canvas',
    retainedMedia: null,
    interactiveEntry: {
      leaf: { foundupId: 'eduit', tileId: 'eduit:sumophonics', rootScope: 'mall', activityId: 'sumophonics' },
      direct: true,
      controller: {
        stopAudio() { stopAudioCalls++; },
        dispose() { disposeCalls++; }
      }
    },
    interactiveStates: new Map([['k', { roundIndex: 2 }]]),
    stage: { querySelector() { return null; } },
    container: {
      dataset: {},
      classList: { contains() { return false; }, add() {}, remove() {}, toggle() {} },
      setAttribute() {},
      removeAttribute() {}
    },
    canvasPane: { hidden: false, replaceChildren() {} },
    chatPane: { hidden: true, replaceChildren() {} },
    viewerFrame: { style: { removeProperty() {} } },
    currentQueue: [],
    currentIndex: -1,
    currentFoundUpId: 'eduit',
    returnTile: fakeTile,
    imageCanvas: null,
    imageLoadAbort: null,
    docCanvasState: null,
    documentCanvases: new Map(),
    chromeTimer: null,
    railTimer: null,
    memberQueueDock: null,
    queueSearchForm: { hidden: true },
    onReturnToMall: () => fakeTile,
    onClose: null,
    onSelectChange: null,
    onQueueEnd: null,
    onPinchReturn: null,
    onResumeFromMall: null,
    queueContinuation: null,
    resetChromeTimer() {},
    applyWikiTubePresentation() {},
    closeChat() {},
    leaveImageCanvas() {},
    currentImageValid() { return false; },
    setContentView() { return true; },
    cancelImageLoad() {},
    flushCurrentPlaybackPosition() {},
    pausePlayback() { ctx.stopInteractiveAudio(); },
    releaseModalInert() {},
    untuck() {},
    syncFloatingGeometry() {},
    resetPlayback() {},
    clearTimeout() {},
    failedQueueIndices: new Set(),
    consecutiveAutoSkips: 0,
    queueHalted: false,
    inline: false,
    floating: false,
    theater: false,
    wikitube: false,
    hiddenSelectionPending: false,
    mallReturnMode: null,
    pendingResumeSeconds: null,
    selectionScopeContext: null,
    currentEntryIdentity: undefined,
    returnScroll: null,
    document: { querySelectorAll() { return [fakeTile]; } },
    window: { dispatchEvent() {} },
    CustomEvent: function (t, o) { this.type = t; this.detail = o?.detail; },
    returnToMall() {
      returnToMallCalls++;
      ctx.stopInteractiveAudio();
      const caller = ctx.onReturnToMall();
      if (caller && caller.focus) caller.focus();
      return true;
    }
  });
  runInContext([
    extractActualFn(playerSource, 'stopInteractiveAudio'),
    extractActualFn(playerSource, 'disposeInteractiveCanvas'),
    extractActualFn(playerSource, 'resetContentView'),
    extractActualFn(playerSource, 'performAction')
  ].join('\n'), ctx);

  ctx.performAction('back');
  assert.equal(returnToMallCalls, 1);
  assert.ok(stopAudioCalls >= 1);
  assert.equal(restoredFocus, true);

  ctx.resetContentView(true);
  assert.equal(disposeCalls, 1);
  assert.equal(ctx.interactiveEntry, null);
});

check('validates eduit:games container bound to kids_episodes and sumophonics leaf, rejects non-eduit', () => {
  const { api } = createBootedSumoContext();
  const validGames = {
    kind: 'interactive',
    activityId: 'games',
    foundupId: 'eduit',
    tileId: 'eduit:games',
    rootScope: 'mall',
    storytime: {
      identityId: 'kids_episodes',
      route: '/eduit/storytime/',
      embedRoute: '/eduit/storytime/?embed=1'
    },
    leaves: ['storytime', 'sumophonics']
  };
  assert.equal(api.validateGamesLeaf(validGames), true);
  assert.equal(api.validateGamesLeaf({ ...validGames, foundupId: 'kids_episodes' }), false);
  assert.equal(api.validateGamesLeaf({
    ...validGames,
    storytime: { ...validGames.storytime, identityId: 'other' }
  }), false);
  assert.equal(api.validateGamesLeaf({ ...validGames, leaves: ['sumophonics'] }), false);
});

check('canvasLeafProvider and admittedCanvasLeaf emit and admit eduit:games only for eduit', () => {
  const eduitRecord = {
    foundup_id: 'eduit',
    canonical_foundup_id: 'eduit',
    videos: [{ video_id: 'v1', title: 'EDUIT' }]
  };
  const kidsRecord = {
    foundup_id: 'kids_episodes',
    canonical_foundup_id: 'kids_episodes',
    videos: [{ video_id: 'k1', title: 'Kids' }]
  };
  const ctx = createContext({
    Array,
    Object,
    String,
    Number,
    Boolean,
    selectionEpoch: 1,
    catalogEpoch: 1,
    currentProjection: 'default',
    currentFieldScope: null,
    fixedVideoField: false,
    mallCatalog: [eduitRecord, kidsRecord]
  });
  runInContext(extractActualFn(fieldSource, 'canvasLeafProvider'), ctx);

  const eduitGames = ctx.canvasLeafProvider(eduitRecord)('v1', eduitRecord.videos[0], 'games');
  assert.equal(eduitGames.tileId, 'eduit:games');
  assert.equal(eduitGames.activityId, 'games');
  assert.equal(eduitGames.storytime.identityId, 'kids_episodes');
  assert.equal(eduitGames.storytime.embedRoute, '/eduit/storytime/?embed=1');
  assert.deepEqual(Array.from(eduitGames.leaves), ['storytime', 'sumophonics']);
  assert.equal(ctx.canvasLeafProvider(kidsRecord)('k1', kidsRecord.videos[0], 'games'), null);

  const { api } = createBootedSumoContext();
  const playerCtx = createContext({
    Set,
    Map,
    Array,
    Object,
    String,
    Boolean,
    isOpen: true,
    tucked: false,
    mallHidden: false,
    currentIndex: 0,
    currentQueue: [eduitRecord.videos[0]],
    currentFoundUpId: 'eduit',
    window: { eduitSumoPhonics: api },
    getCanvasLeaf: (id, video, kind) => ctx.canvasLeafProvider(eduitRecord)(id, video, kind)
  });
  runInContext(extractActualFn(playerSource, 'admittedCanvasLeaf'), playerCtx);

  const admittedGames = playerCtx.admittedCanvasLeaf('interactive', 'games');
  assert.equal(admittedGames?.tileId, 'eduit:games');
  playerCtx.currentFoundUpId = 'kids_episodes';
  assert.equal(playerCtx.admittedCanvasLeaf('interactive', 'games'), null);
});

check('mountGames provides one-stage Storytime & Sumo Phonics play, preserves selection/state, separates adult notes, and exits cleanly', () => {
  const { ctx, api, getCancelCount } = createBootedSumoContext();
  const host = ctx.document.createElement('div');
  let exitPayload = null;
  let lastState = null;

  const controller = api.mountGames(host, {
    onStateChange: (s) => { lastState = s; },
    onExit: (meta) => { exitPayload = meta; }
  });

  const stage = host.children[0];
  assert.equal(stage.dataset.eduitGamesHome, 'true');
  assert.equal(stage.dataset.eduitGamesView, 'home');

  const storyCard = stage.querySelector('[data-eduit-activity="storytime"]');
  const sumoCard = stage.querySelector('[data-eduit-activity="sumophonics"]');
  assert.ok(storyCard);
  assert.ok(sumoCard);
  assert.equal(storyCard.dataset.storytimeIdentity, 'kids_episodes');
  assert.equal(sumoCard.dataset.sumoTileId, 'eduit:sumophonics');

  const adultNotes = stage.querySelector('.eduit-grownup-notes');
  assert.ok(adultNotes);
  assert.equal(adultNotes.tagName, 'DETAILS');
  assert.equal(Boolean(adultNotes.open), false);

  // Track focus restoration when returning from Storytime.
  let storyFocusCalls = 0;
  storyCard.click();
  assert.equal(stage.dataset.eduitGamesView, 'storytime');
  const frame = stage.querySelector('.eduit-storytime-frame');
  assert.ok(frame);
  assert.equal(frame.getAttribute('src'), '/eduit/storytime/?embed=1');

  const returnBtn = stage.querySelector('[data-eduit-games-return="true"]');
  assert.ok(returnBtn);
  const origQuery = stage.querySelector.bind(stage);
  stage.querySelector = function (sel) {
    const found = origQuery(sel);
    if (sel === '[data-eduit-activity="storytime"]' && found) {
      const origFocus = found.focus.bind(found);
      found.focus = () => { storyFocusCalls++; origFocus(); };
    }
    return found;
  };
  returnBtn.click();
  assert.equal(frame.getAttribute('src'), 'about:blank');
  assert.equal(stage.dataset.eduitGamesView, 'home');
  assert.equal(lastState.selectedActivity, 'storytime');
  assert.equal(storyFocusCalls, 1);
  assert.equal(stage.querySelector('[data-eduit-activity="storytime"]').dataset.selected, 'true');
  stage.querySelector = origQuery;

  // Enter Sumo Phonics, solve first phoneme (/m/), and Escape back to Games home.
  stage.querySelector('[data-eduit-activity="sumophonics"]').click();
  assert.equal(stage.dataset.eduitGamesView, 'sumophonics');
  const mBtn = stage.querySelectorAll('.sumo-letter-btn').find(b => b.dataset.sumoLetter === 'M');
  assert.ok(mBtn);
  mBtn.click();
  assert.equal(lastState.sumoState.roundIndex, 1);

  const cancelBeforeEscape = getCancelCount();
  stage.dispatchEvent({ type: 'keydown', key: 'Escape' });
  assert.ok(getCancelCount() > cancelBeforeEscape);
  assert.equal(stage.dataset.eduitGamesView, 'home');
  assert.equal(exitPayload, null);
  assert.equal(stage.querySelector('[data-eduit-activity="sumophonics"]').dataset.selected, 'true');

  // Re-entering Sumo Phonics preserves round 1 (/s/) in-memory state.
  stage.querySelector('[data-eduit-activity="sumophonics"]').click();
  const sBtn = stage.querySelectorAll('.sumo-letter-btn').find(b => b.dataset.sumoLetter === 'S');
  assert.ok(sBtn);
  stage.dispatchEvent({ type: 'keydown', key: 'Escape' });

  // Back on Games home invokes onExit to leave EDUIT Games stage.
  stage.querySelector('.eduit-games-back-btn').click();
  assert.equal(exitPayload.reason, 'back');
  controller.dispose();
});

console.log(`eduit_sumo_phonics_vm.mjs: ${checks} passed.`);
