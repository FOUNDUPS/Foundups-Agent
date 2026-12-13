/**
 * EDUIT Sumo Phonics — Bounded Interactive Tile Controller (EDUIT-TILE-20261209).
 *
 * Pure browser-side phoneme matching game mounted inside the shared Fractal Mall
 * stage (canvasPane). Zero microphone, zero camera, zero PII, zero durable child
 * identifiers, zero advertising. External demonstration links sit strictly inside
 * a collapsed grown-up explainer.
 */
(function () {
  'use strict';

  var PHONEME_ROUNDS = Object.freeze([
    Object.freeze({
      letter: 'M',
      phoneme: '/m/',
      speechText: 'mmmm',
      cueText: 'Listen for /m/ and pick the matching letter.',
      hint: 'Press your lips together and hum /m/.',
      choices: Object.freeze(['M', 'S', 'F']),
      freqHz: 220
    }),
    Object.freeze({
      letter: 'S',
      phoneme: '/s/',
      speechText: 'ssss',
      cueText: 'Listen for /s/ and pick the matching letter.',
      hint: 'Hiss softly like a snake for /s/.',
      choices: Object.freeze(['S', 'M', 'N']),
      freqHz: 520
    }),
    Object.freeze({
      letter: 'F',
      phoneme: '/f/',
      speechText: 'ffff',
      cueText: 'Listen for /f/ and pick the matching letter.',
      hint: 'Blow gentle air over your bottom lip for /f/.',
      choices: Object.freeze(['F', 'V', 'S']),
      freqHz: 440
    }),
    Object.freeze({
      letter: 'N',
      phoneme: '/n/',
      speechText: 'nnnn',
      cueText: 'Listen for /n/ and pick the matching letter.',
      hint: 'Hum through your nose with tongue behind top teeth for /n/.',
      choices: Object.freeze(['N', 'M', 'Z']),
      freqHz: 262
    }),
    Object.freeze({
      letter: 'V',
      phoneme: '/v/',
      speechText: 'vvvv',
      cueText: 'Listen for /v/ and pick the matching letter.',
      hint: 'Feel your bottom lip buzz for /v/.',
      choices: Object.freeze(['V', 'F', 'Z']),
      freqHz: 330
    }),
    Object.freeze({
      letter: 'Z',
      phoneme: '/z/',
      speechText: 'zzzz',
      cueText: 'Listen for /z/ and pick the matching letter.',
      hint: 'Buzz like a busy bee for /z/.',
      choices: Object.freeze(['Z', 'S', 'V']),
      freqHz: 392
    })
  ]);

  var VALID_LETTERS = new Set(PHONEME_ROUNDS.map(function (r) { return r.letter; }));

  var STORYTIME_CONFIG = Object.freeze({
    identityId: 'kids_episodes',
    activityId: 'storytime',
    tileId: 'eduit:storytime',
    foundupId: 'eduit',
    title: 'Storytime · Little Shrew',
    subtitle: 'Listen and guide the woodland family home.',
    route: '/eduit/storytime/',
    embedRoute: '/eduit/storytime/?embed=1'
  });

  function validateInteractiveLeaf(leaf) {
    if (!leaf || typeof leaf !== 'object' || Array.isArray(leaf)) return false;
    return leaf.kind === 'interactive' &&
      leaf.activityId === 'sumophonics' &&
      leaf.foundupId === 'eduit' &&
      leaf.tileId === 'eduit:sumophonics' &&
      ['mall', 'eduit'].includes(leaf.rootScope);
  }

  function validateStorytimeLeaf(leaf) {
    if (!leaf || typeof leaf !== 'object' || Array.isArray(leaf)) return false;
    return leaf.identityId === STORYTIME_CONFIG.identityId &&
      leaf.foundupId === 'eduit' &&
      leaf.route === STORYTIME_CONFIG.route &&
      leaf.embedRoute === STORYTIME_CONFIG.embedRoute;
  }

  function validateGamesLeaf(leaf) {
    if (!leaf || typeof leaf !== 'object' || Array.isArray(leaf)) return false;
    var hasStorytime = Boolean(
      leaf.storytime &&
      validateStorytimeLeaf({
        identityId: leaf.storytime.identityId,
        foundupId: leaf.foundupId,
        route: leaf.storytime.route,
        embedRoute: leaf.storytime.embedRoute
      })
    );
    var leaves = Array.isArray(leaf.leaves) ? leaf.leaves : [];
    return leaf.kind === 'interactive' &&
      leaf.activityId === 'games' &&
      leaf.foundupId === 'eduit' &&
      leaf.tileId === 'eduit:games' &&
      ['mall', 'eduit'].includes(leaf.rootScope) &&
      hasStorytime &&
      leaves.includes('storytime') &&
      leaves.includes('sumophonics');
  }

  function cloneState(state) {
    return {
      roundIndex: state.roundIndex,
      attempts: state.attempts,
      status: state.status,
      quietMode: state.quietMode,
      matchedLetters: state.matchedLetters.slice(),
      lastSelectedLetter: state.lastSelectedLetter,
      feedback: state.feedback
    };
  }

  function normalizeInitialState(raw) {
    var src = raw && typeof raw === 'object' ? raw : {};
    var roundIndex = Number.isInteger(src.roundIndex) && src.roundIndex >= 0 && src.roundIndex <= PHONEME_ROUNDS.length
      ? src.roundIndex : 0;
    var status = ['playing', 'retry', 'complete'].includes(src.status) ? src.status : 'playing';
    if (roundIndex >= PHONEME_ROUNDS.length) status = 'complete';
    var matched = Array.isArray(src.matchedLetters)
      ? src.matchedLetters.filter(function (l) { return VALID_LETTERS.has(l); })
      : [];
    return {
      roundIndex: roundIndex,
      attempts: Number.isInteger(src.attempts) && src.attempts >= 0 ? src.attempts : 0,
      status: status,
      quietMode: src.quietMode === true,
      matchedLetters: matched,
      lastSelectedLetter: typeof src.lastSelectedLetter === 'string' && VALID_LETTERS.has(src.lastSelectedLetter)
        ? src.lastSelectedLetter : null,
      feedback: typeof src.feedback === 'string' ? src.feedback : ''
    };
  }

  function createSession(initialState, deps) {
    var env = deps || {};
    var state = normalizeInitialState(initialState);
    var playbackEpoch = 0;
    var activeOscillator = null;
    var activeAudioCtx = null;
    var audioPlaying = false;
    var listeners = new Set();

    function notify() {
      var snap = cloneState(state);
      listeners.forEach(function (fn) {
        try { fn(snap); } catch (_) { /* ignore observer errors */ }
      });
    }

    function currentRound() {
      return state.roundIndex < PHONEME_ROUNDS.length ? PHONEME_ROUNDS[state.roundIndex] : null;
    }

    function stopOscillator() {
      if (activeOscillator) {
        try { activeOscillator.stop(); } catch (_) { /* already stopped */ }
        try { activeOscillator.disconnect(); } catch (_) { /* ignore */ }
        activeOscillator = null;
      }
      if (activeAudioCtx && typeof activeAudioCtx.close === 'function') {
        try { activeAudioCtx.close(); } catch (_) { /* ignore */ }
        activeAudioCtx = null;
      }
    }

    function getSpeechApi() {
      if (Object.prototype.hasOwnProperty.call(env, 'speechSynthesis')) return env.speechSynthesis;
      return typeof window !== 'undefined' ? window.speechSynthesis : null;
    }

    function getUtteranceCtor() {
      if (Object.prototype.hasOwnProperty.call(env, 'SpeechSynthesisUtterance')) return env.SpeechSynthesisUtterance;
      return typeof window !== 'undefined' ? window.SpeechSynthesisUtterance : null;
    }

    function stopAudio() {
      playbackEpoch++;
      audioPlaying = false;
      stopOscillator();
      var synth = getSpeechApi();
      if (synth && typeof synth.cancel === 'function') {
        try { synth.cancel(); } catch (_) { /* ignore */ }
      }
    }

    function playCue() {
      var round = currentRound();
      if (!round) return false;
      stopAudio();
      if (state.quietMode) {
        state.feedback = 'Quiet mode: ' + round.hint;
        notify();
        return false;
      }
      var epoch = playbackEpoch;
      audioPlaying = true;

      // Optional gentle Web Audio phoneme tone cue (browser-safe, no external audio dependency).
      try {
        var AudioCtor = env.AudioContext || (typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext));
        if (typeof AudioCtor === 'function') {
          var ctx = new AudioCtor();
          activeAudioCtx = ctx;
          var osc = ctx.createOscillator();
          var gain = ctx.createGain();
          osc.type = 'sine';
          osc.frequency.setValueAtTime(round.freqHz, ctx.currentTime);
          gain.gain.setValueAtTime(0.001, ctx.currentTime);
          gain.gain.exponentialRampToValueAtTime(0.12, ctx.currentTime + 0.04);
          gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.28);
          osc.connect(gain).connect(ctx.destination);
          osc.start(ctx.currentTime);
          osc.stop(ctx.currentTime + 0.3);
          activeOscillator = osc;
        }
      } catch (_) { /* Web Audio optional */ }

      // Spoken phoneme prompt via SpeechSynthesis (cancelled cleanly on exit).
      var synth = getSpeechApi();
      var UtteranceCtor = getUtteranceCtor();
      if (synth && typeof synth.speak === 'function') {
        try {
          var utterance = typeof UtteranceCtor === 'function'
            ? new UtteranceCtor(round.speechText)
            : { text: round.speechText, lang: 'en-US', rate: 0.85 };
          utterance.lang = 'en-US';
          utterance.rate = 0.85;
          utterance.onend = function () {
            if (epoch === playbackEpoch) audioPlaying = false;
          };
          utterance.onerror = function () {
            if (epoch === playbackEpoch) audioPlaying = false;
          };
          synth.speak(utterance);
        } catch (_) {
          if (epoch === playbackEpoch) audioPlaying = false;
        }
      } else {
        audioPlaying = false;
      }
      return true;
    }

    function selectChoice(rawLetter) {
      var round = currentRound();
      if (!round || state.status === 'complete') return { ok: false, reason: 'complete' };
      var letter = typeof rawLetter === 'string' ? rawLetter.trim().toUpperCase() : '';
      if (!round.choices.includes(letter)) return { ok: false, reason: 'invalid-choice' };

      state.attempts += 1;
      state.lastSelectedLetter = letter;

      if (letter === round.letter) {
        if (!state.matchedLetters.includes(letter)) state.matchedLetters.push(letter);
        var nextIndex = state.roundIndex + 1;
        if (nextIndex >= PHONEME_ROUNDS.length) {
          stopAudio();
          state.roundIndex = PHONEME_ROUNDS.length;
          state.status = 'complete';
          state.feedback = 'All 6 sounds matched! Play again or return to EDUIT.';
          notify();
          return { ok: true, matched: true, complete: true };
        }
        state.roundIndex = nextIndex;
        state.status = 'playing';
        var nextRound = PHONEME_ROUNDS[nextIndex];
        state.feedback = 'Matched ' + round.phoneme + '! Next sound: ' + nextRound.phoneme + '.';
        notify();
        if (!state.quietMode) playCue();
        return { ok: true, matched: true, complete: false };
      }

      // Wait for the matching sound: keep turn in progress and gently retry.
      state.status = 'retry';
      state.feedback = 'Not ' + letter + ' — listen again for ' + round.phoneme + '.';
      notify();
      if (!state.quietMode) playCue();
      return { ok: true, matched: false, complete: false };
    }

    function setQuietMode(enabled) {
      state.quietMode = Boolean(enabled);
      if (state.quietMode) {
        stopAudio();
        var round = currentRound();
        if (round) state.feedback = 'Quiet mode on: ' + round.hint;
      } else {
        state.feedback = 'Sound on.';
      }
      notify();
      return state.quietMode;
    }

    function restart() {
      stopAudio();
      state.roundIndex = 0;
      state.attempts = 0;
      state.status = 'playing';
      state.matchedLetters = [];
      state.lastSelectedLetter = null;
      state.feedback = 'Round 1 of 6: ' + PHONEME_ROUNDS[0].cueText;
      notify();
      if (!state.quietMode) playCue();
      return cloneState(state);
    }

    return {
      getRounds: function () { return PHONEME_ROUNDS; },
      getCurrentRound: currentRound,
      getState: function () { return cloneState(state); },
      isAudioPlaying: function () { return audioPlaying; },
      subscribe: function (fn) { listeners.add(fn); return function () { listeners.delete(fn); }; },
      playCue: playCue,
      stopAudio: stopAudio,
      selectChoice: selectChoice,
      setQuietMode: setQuietMode,
      restart: restart
    };
  }

  function mount(hostEl, options) {
    if (!hostEl) return null;
    var opts = options || {};
    var session = createSession(opts.state, opts.deps);
    var onStateChange = typeof opts.onStateChange === 'function' ? opts.onStateChange : null;
    var onExit = typeof opts.onExit === 'function' ? opts.onExit : null;

    var root = document.createElement('section');
    root.className = 'sumo-phonics-tile';
    root.dataset.interactiveTile = 'sumophonics';
    root.setAttribute('aria-label', 'Sumo Phonics interactive game');
    root.tabIndex = -1;

    var header = document.createElement('header');
    header.className = 'sumo-header';

    var titleGroup = document.createElement('div');
    titleGroup.className = 'sumo-title-group';
    var heading = document.createElement('h2');
    heading.textContent = 'Sumo Phonics';
    var roundEl = document.createElement('span');
    roundEl.className = 'sumo-round-pill';
    titleGroup.append(heading, roundEl);

    var toolbar = document.createElement('div');
    toolbar.className = 'sumo-toolbar';

    var replayBtn = document.createElement('button');
    replayBtn.type = 'button';
    replayBtn.className = 'sumo-ctrl-btn';
    replayBtn.dataset.sumoAction = 'replay';
    replayBtn.textContent = 'Replay Sound';
    replayBtn.setAttribute('aria-label', 'Replay current phoneme sound');

    var quietBtn = document.createElement('button');
    quietBtn.type = 'button';
    quietBtn.className = 'sumo-ctrl-btn';
    quietBtn.dataset.sumoAction = 'quiet';
    quietBtn.textContent = 'Quiet Mode';

    var backBtn = document.createElement('button');
    backBtn.type = 'button';
    backBtn.className = 'sumo-ctrl-btn sumo-back-btn';
    backBtn.dataset.sumoAction = 'back';
    backBtn.textContent = 'Back';
    backBtn.setAttribute('aria-label', 'Exit Sumo Phonics and return');

    toolbar.append(replayBtn, quietBtn, backBtn);
    header.append(titleGroup, toolbar);

    var cueCard = document.createElement('div');
    cueCard.className = 'sumo-cue-card';
    var phonemeBadge = document.createElement('p');
    phonemeBadge.className = 'sumo-phoneme-badge';
    var cueLine = document.createElement('p');
    cueLine.className = 'sumo-cue-text';
    var hintLine = document.createElement('p');
    hintLine.className = 'sumo-hint-text';
    cueCard.append(phonemeBadge, cueLine, hintLine);

    var feedbackEl = document.createElement('p');
    feedbackEl.className = 'sumo-feedback';
    feedbackEl.dataset.sumoFeedback = 'true';
    feedbackEl.setAttribute('role', 'status');
    feedbackEl.setAttribute('aria-live', 'polite');

    var choicesGrid = document.createElement('div');
    choicesGrid.className = 'sumo-choices';
    choicesGrid.setAttribute('role', 'group');
    choicesGrid.setAttribute('aria-label', 'Choose the matching letter');

    var restartBtn = document.createElement('button');
    restartBtn.type = 'button';
    restartBtn.className = 'sumo-ctrl-btn sumo-restart-btn';
    restartBtn.dataset.sumoAction = 'restart';
    restartBtn.textContent = 'Play Again';
    restartBtn.hidden = true;

    // External demonstration links remain separated in a collapsed grown-up explainer.
    var grownUp = document.createElement('details');
    grownUp.className = 'sumo-grownup-explainer';
    var summary = document.createElement('summary');
    summary.textContent = 'Grown-up guide & demonstrations';
    var explainerBody = document.createElement('div');
    explainerBody.className = 'sumo-grownup-body';
    var explainerNote = document.createElement('p');
    explainerNote.textContent = 'Play listens for spoken consonant phonemes (M, S, F, N, V, Z) with local transient state only. No microphone, camera, or account data is used.';
    var linksList = document.createElement('p');
    linksList.className = 'sumo-demo-links';
    var matLink = document.createElement('a');
    matLink.href = 'https://www.youtube.com/watch?v=1gL4Nf9llSU';
    matLink.target = '_blank';
    matLink.rel = 'noopener noreferrer';
    matLink.textContent = 'Original alphabet mat demo';
    var sep = document.createTextNode(' · ');
    var standLink = document.createElement('a');
    standLink.href = 'https://www.youtube.com/watch?v=Ve_WDup47PI';
    standLink.target = '_blank';
    standLink.rel = 'noopener noreferrer';
    standLink.textContent = 'Standing demonstration';
    linksList.append(matLink, sep, standLink);
    explainerBody.append(explainerNote, linksList);
    grownUp.append(summary, explainerBody);

    root.append(header, cueCard, feedbackEl, choicesGrid, restartBtn, grownUp);

    function render(state) {
      var round = session.getCurrentRound();
      var total = PHONEME_ROUNDS.length;
      var complete = state.status === 'complete' || !round;
      roundEl.textContent = complete ? ('Complete · ' + total + ' / ' + total) : ('Round ' + (state.roundIndex + 1) + ' / ' + total);
      quietBtn.setAttribute('aria-pressed', state.quietMode ? 'true' : 'false');
      quietBtn.textContent = state.quietMode ? 'Quiet: On' : 'Quiet Mode';
      replayBtn.hidden = complete;
      restartBtn.hidden = !complete;
      choicesGrid.hidden = complete;

      if (complete) {
        phonemeBadge.textContent = 'Great job!';
        cueLine.textContent = 'All 6 consonant sounds matched (' + state.matchedLetters.join(', ') + ').';
        hintLine.textContent = 'Select Play Again for another round or Back to return.';
      } else {
        phonemeBadge.textContent = round.phoneme;
        cueLine.textContent = round.cueText;
        hintLine.textContent = round.hint;
        choicesGrid.replaceChildren();
        round.choices.forEach(function (letter) {
          var btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'sumo-letter-btn';
          btn.dataset.sumoLetter = letter;
          btn.setAttribute('aria-label', 'Letter ' + letter);
          btn.textContent = letter;
          if (state.status === 'retry' && state.lastSelectedLetter === letter) {
            btn.classList.add('is-retry');
          }
          btn.addEventListener('click', function () {
            session.selectChoice(letter);
          });
          choicesGrid.appendChild(btn);
        });
      }

      feedbackEl.textContent = state.feedback || (complete ? 'All 6 sounds matched!' : 'Tap or press the matching letter key.');
      if (onStateChange) onStateChange(state);
    }

    var unsub = session.subscribe(render);
    render(session.getState());

    replayBtn.addEventListener('click', function () { session.playCue(); });
    quietBtn.addEventListener('click', function () { session.setQuietMode(!session.getState().quietMode); });
    restartBtn.addEventListener('click', function () { session.restart(); });
    backBtn.addEventListener('click', function () {
      session.stopAudio();
      if (onExit) onExit({ reason: 'back', state: session.getState() });
    });

    function onKeyDown(event) {
      if (!event) return;
      var key = typeof event.key === 'string' ? event.key : '';
      if (key === 'Escape') {
        event.preventDefault();
        event.stopPropagation();
        session.stopAudio();
        if (onExit) onExit({ reason: 'escape', state: session.getState() });
        return;
      }
      if (key.toLowerCase() === 'r') {
        event.preventDefault();
        session.playCue();
        return;
      }
      var upper = key.toUpperCase();
      var round = session.getCurrentRound();
      if (round && round.choices.includes(upper)) {
        event.preventDefault();
        session.selectChoice(upper);
      }
    }

    root.addEventListener('keydown', onKeyDown);
    hostEl.replaceChildren(root);

    return {
      node: root,
      session: session,
      stopAudio: session.stopAudio,
      getState: session.getState,
      dispose: function () {
        session.stopAudio();
        root.removeEventListener('keydown', onKeyDown);
        unsub();
      }
    };
  }

  function mountGames(hostEl, options) {
    if (!hostEl) return null;
    options = options || {};
    var onExit = typeof options.onExit === 'function' ? options.onExit : null;
    var onStateChange = typeof options.onStateChange === 'function' ? options.onStateChange : null;

    var initial = options.state && typeof options.state === 'object' ? options.state : {};
    var state = {
      view: (initial.view === 'storytime' || initial.view === 'sumophonics') ? initial.view : 'home',
      selectedActivity: (initial.selectedActivity === 'storytime' || initial.selectedActivity === 'sumophonics')
        ? initial.selectedActivity
        : null,
      sumoState: initial.sumoState && typeof initial.sumoState === 'object' ? cloneState(initial.sumoState) : null
    };

    var root = document.createElement('section');
    root.className = 'eduit-games-stage';
    root.setAttribute('role', 'region');
    root.setAttribute('aria-label', 'EDUIT Games');
    root.tabIndex = -1;

    var activeSumoController = null;
    var activeStoryFrame = null;
    var disposed = false;

    function cloneGamesState() {
      return {
        view: state.view,
        selectedActivity: state.selectedActivity,
        sumoState: state.sumoState ? cloneState(state.sumoState) : null
      };
    }

    function notifyGamesState() {
      if (onStateChange) onStateChange(cloneGamesState());
    }

    function stopChildActivities() {
      if (activeSumoController) {
        try { activeSumoController.dispose(); } catch (e) { /* already stopped */ }
        activeSumoController = null;
      }
      if (activeStoryFrame) {
        try { activeStoryFrame.setAttribute('src', 'about:blank'); } catch (e) { /* ignore */ }
        activeStoryFrame = null;
      }
    }

    function focusActivityCard(activityId) {
      if (!activityId) return;
      var card = root.querySelector('[data-eduit-activity="' + activityId + '"]');
      if (card && typeof card.focus === 'function') card.focus();
    }

    function openActivity(activityId) {
      if (disposed) return false;
      if (activityId !== 'storytime' && activityId !== 'sumophonics') return false;
      stopChildActivities();
      state.selectedActivity = activityId;
      state.view = activityId;
      notifyGamesState();
      renderView();
      return true;
    }

    function returnToGamesHome(meta) {
      if (disposed) return;
      var previous = state.selectedActivity || state.view;
      stopChildActivities();
      state.view = 'home';
      if (previous === 'storytime' || previous === 'sumophonics') {
        state.selectedActivity = previous;
      }
      if (meta && meta.state) state.sumoState = cloneState(meta.state);
      notifyGamesState();
      renderView();
      focusActivityCard(state.selectedActivity);
    }

    function renderHome() {
      root.dataset.eduitGamesHome = 'true';
      root.dataset.eduitGamesView = 'home';

      var head = document.createElement('div');
      head.className = 'eduit-games-head';

      var headText = document.createElement('div');
      var title = document.createElement('h3');
      title.className = 'eduit-games-title';
      title.textContent = 'EDUIT Games';
      var subtitle = document.createElement('p');
      subtitle.className = 'eduit-games-subtitle';
      subtitle.textContent = 'Choose a story or a sound game.';
      headText.appendChild(title);
      headText.appendChild(subtitle);

      var backBtn = document.createElement('button');
      backBtn.type = 'button';
      backBtn.className = 'sumo-btn eduit-games-back-btn';
      backBtn.textContent = 'Back';
      backBtn.setAttribute('aria-label', 'Back to Mall');
      backBtn.addEventListener('click', function () {
        stopChildActivities();
        if (onExit) onExit({ reason: 'back', state: cloneGamesState() });
      });

      head.appendChild(headText);
      head.appendChild(backBtn);

      var cards = document.createElement('div');
      cards.className = 'eduit-games-cards';
      cards.setAttribute('role', 'list');

      var storyCard = document.createElement('button');
      storyCard.type = 'button';
      storyCard.className = 'sumo-btn eduit-games-card';
      storyCard.dataset.eduitActivity = 'storytime';
      storyCard.dataset.storytimeIdentity = STORYTIME_CONFIG.identityId;
      storyCard.dataset.storytimeRoute = STORYTIME_CONFIG.route;
      if (state.selectedActivity === 'storytime') {
        storyCard.dataset.selected = 'true';
        storyCard.setAttribute('aria-current', 'true');
      }
      var storyHeading = document.createElement('span');
      storyHeading.className = 'eduit-games-card-title';
      storyHeading.textContent = 'Storytime';
      var storyDesc = document.createElement('span');
      storyDesc.className = 'eduit-games-card-desc';
      storyDesc.textContent = 'Little Shrew woodland story adventure.';
      storyCard.appendChild(storyHeading);
      storyCard.appendChild(storyDesc);
      storyCard.addEventListener('click', function () { openActivity('storytime'); });

      var sumoCard = document.createElement('button');
      sumoCard.type = 'button';
      sumoCard.className = 'sumo-btn eduit-games-card';
      sumoCard.dataset.eduitActivity = 'sumophonics';
      sumoCard.dataset.sumoTileId = 'eduit:sumophonics';
      if (state.selectedActivity === 'sumophonics') {
        sumoCard.dataset.selected = 'true';
        sumoCard.setAttribute('aria-current', 'true');
      }
      var sumoHeading = document.createElement('span');
      sumoHeading.className = 'eduit-games-card-title';
      sumoHeading.textContent = 'Sumo Phonics';
      var sumoDesc = document.createElement('span');
      sumoDesc.className = 'eduit-games-card-desc';
      sumoDesc.textContent = 'Listen and match letter sounds.';
      sumoCard.appendChild(sumoHeading);
      sumoCard.appendChild(sumoDesc);
      sumoCard.addEventListener('click', function () { openActivity('sumophonics'); });

      cards.appendChild(storyCard);
      cards.appendChild(sumoCard);

      var grownup = document.createElement('details');
      grownup.className = 'sumo-grownup-explainer eduit-grownup-notes';
      var summary = document.createElement('summary');
      summary.textContent = 'For grown-ups (history & sources stay apart from play)';
      var noteP = document.createElement('p');
      noteP.textContent = 'Child play stays inside Storytime and Sumo Phonics with no accounts, no profiles, and no recording. Adult video history, development logs, and project references live separately in the Watch TV lane.';
      var storyLink = document.createElement('a');
      storyLink.href = STORYTIME_CONFIG.route;
      storyLink.target = '_blank';
      storyLink.rel = 'noopener noreferrer';
      storyLink.textContent = 'Open standalone Storytime page';
      grownup.appendChild(summary);
      grownup.appendChild(noteP);
      grownup.appendChild(storyLink);

      root.replaceChildren(head, cards, grownup);
    }

    function renderStorytime() {
      root.dataset.eduitGamesHome = 'false';
      root.dataset.eduitGamesView = 'storytime';

      var pane = document.createElement('div');
      pane.className = 'eduit-storytime-stage';
      pane.dataset.eduitStorytimeStage = 'true';
      pane.dataset.storytimeIdentity = STORYTIME_CONFIG.identityId;

      var toolbar = document.createElement('div');
      toolbar.className = 'eduit-storytime-bar';

      var returnBtn = document.createElement('button');
      returnBtn.type = 'button';
      returnBtn.className = 'sumo-btn eduit-games-return-btn';
      returnBtn.dataset.eduitGamesReturn = 'true';
      returnBtn.textContent = 'Back to Games';
      returnBtn.setAttribute('aria-label', 'Back to EDUIT Games');
      returnBtn.addEventListener('click', function () { returnToGamesHome({ reason: 'back' }); });

      var heading = document.createElement('span');
      heading.className = 'eduit-storytime-title';
      heading.textContent = STORYTIME_CONFIG.title;

      var fullLink = document.createElement('a');
      fullLink.className = 'eduit-storytime-link';
      fullLink.href = STORYTIME_CONFIG.route;
      fullLink.target = '_blank';
      fullLink.rel = 'noopener noreferrer';
      fullLink.textContent = 'Open page';

      toolbar.appendChild(returnBtn);
      toolbar.appendChild(heading);
      toolbar.appendChild(fullLink);

      var frame = document.createElement('iframe');
      frame.className = 'eduit-storytime-frame';
      frame.src = STORYTIME_CONFIG.embedRoute;
      frame.setAttribute('src', STORYTIME_CONFIG.embedRoute);
      frame.title = STORYTIME_CONFIG.title;
      frame.setAttribute('title', STORYTIME_CONFIG.title);
      frame.setAttribute('allow', 'autoplay');
      activeStoryFrame = frame;

      pane.appendChild(toolbar);
      pane.appendChild(frame);
      root.replaceChildren(pane);
    }

    function renderSumoPhonics() {
      root.dataset.eduitGamesHome = 'false';
      root.dataset.eduitGamesView = 'sumophonics';

      var slot = document.createElement('div');
      slot.className = 'eduit-games-sumo-slot';
      root.replaceChildren(slot);

      activeSumoController = mount(slot, {
        state: state.sumoState,
        onStateChange: function (nextSumoState) {
          state.sumoState = cloneState(nextSumoState);
          notifyGamesState();
        },
        onExit: function (meta) {
          returnToGamesHome(meta);
        }
      });
    }

    function renderView() {
      if (state.view === 'storytime') {
        renderStorytime();
      } else if (state.view === 'sumophonics') {
        renderSumoPhonics();
      } else {
        renderHome();
      }
    }

    function onKeyDown(event) {
      if (!event || event.key !== 'Escape') return;
      event.preventDefault();
      event.stopPropagation();
      if (state.view === 'home') {
        stopChildActivities();
        if (onExit) onExit({ reason: 'escape', state: cloneGamesState() });
      } else {
        returnToGamesHome({ reason: 'escape' });
      }
    }

    root.addEventListener('keydown', onKeyDown);
    renderView();
    hostEl.replaceChildren(root);

    return {
      node: root,
      openActivity: openActivity,
      returnToHome: returnToGamesHome,
      stopAudio: stopChildActivities,
      getState: cloneGamesState,
      dispose: function () {
        disposed = true;
        stopChildActivities();
        root.removeEventListener('keydown', onKeyDown);
      }
    };
  }

  window.eduitSumoPhonics = {
    PHONEME_ROUNDS: PHONEME_ROUNDS,
    STORYTIME_CONFIG: STORYTIME_CONFIG,
    validateInteractiveLeaf: validateInteractiveLeaf,
    validateStorytimeLeaf: validateStorytimeLeaf,
    validateGamesLeaf: validateGamesLeaf,
    createSession: createSession,
    mount: mount,
    mountGames: mountGames
  };

  window.eduitGames = {
    STORYTIME_CONFIG: STORYTIME_CONFIG,
    validateStorytimeLeaf: validateStorytimeLeaf,
    validateGamesLeaf: validateGamesLeaf,
    mount: mountGames
  };
})();
