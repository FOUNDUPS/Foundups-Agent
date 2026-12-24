/**
 * Apex Discovery Shelf + Shared WikiTube & Overview Narration Adapter.
 *
 * Reuses the existing WikiTube player (window.mallVideoPlayer), projection
 * routing helpers (window.mallVideoProjection), and /overview/player.js audio
 * narration contract (Kokoro 82M af_heart + silent-timer fallback) without
 * creating a second competing video player or mutating Play-only /member/.
 */
(function (global) {
  'use strict';

  var CATALOG_URL = '/js/apex-discovery-catalog.json';
  var DOCS_PREFIX = '/member/discovery/docs/';
  var SLUG_RE = /^[a-z0-9][a-z0-9_-]{0,63}$/i;
  var RESERVED_SLUGS = new Set(['__proto__', 'constructor', 'prototype']);
  var ALLOWED_EXTERNAL_HOSTS = new Set([
    'foundups.com',
    'play.foundups.com',
    'hpc.foundups.com',
    'hpc.foundups.org',
    'classaction.foundups.com',
    'vote.foundups.com',
    'esingularity.ai',
    'foundupscom.web.app',
    'foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app'
  ]);

  function validSlug(value) {
    return typeof value === 'string' && SLUG_RE.test(value) && !RESERVED_SLUGS.has(value.toLowerCase())
      ? value
      : '';
  }

  function sanitizeEnterUrl(rawUrl) {
    if (typeof rawUrl !== 'string' || !rawUrl || /[\u0000-\u0020\\]/.test(rawUrl)) return null;
    if (rawUrl.startsWith('/') && !rawUrl.startsWith('//')) return rawUrl;
    try {
      var parsed = new URL(rawUrl);
      if (parsed.protocol !== 'https:' || parsed.username || parsed.password) return null;
      var host = parsed.hostname.toLowerCase();
      return ALLOWED_EXTERNAL_HOSTS.has(host) ? parsed.href : null;
    } catch (_err) {
      return null;
    }
  }

  function resolveRoutingGate(entry, opts) {
    if (!entry || typeof entry !== 'object') {
      return { gate: 'discovery-only', allowed: false, action: 'stay', destination: null };
    }
    if (entry.staged_private === true || entry.public_visible === false) {
      return { gate: 'discovery-only', allowed: false, action: 'stay', destination: null };
    }
    var gate = entry.routing_gate || 'discovery-only';
    var isSignedIn = Boolean(opts && opts.isSignedIn);
    var projection = opts && opts.projection ? opts.projection : global.mallVideoProjection;

    if (gate === 'public-guest') {
      var publicDest = sanitizeEnterUrl(entry.enter_url);
      if (!publicDest) {
        return { gate: 'discovery-only', allowed: false, action: 'stay', destination: null };
      }
      return { gate: 'public-guest', allowed: true, action: 'navigate', destination: publicDest };
    }

    if (gate === 'member-only') {
      var memberId = validSlug(entry.foundup_id || entry.id);
      if (!memberId) {
        return { gate: 'discovery-only', allowed: false, action: 'stay', destination: null };
      }
      if (!isSignedIn) {
        return { gate: 'member-only', allowed: false, action: 'auth-gate', destination: null };
      }
      var memberDest = projection?.memberEntryPath?.(memberId) || ('/member/foundup.html?id=' + encodeURIComponent(memberId));
      return { gate: 'member-only', allowed: true, action: 'navigate', destination: sanitizeEnterUrl(memberDest) };
    }

    return { gate: 'discovery-only', allowed: false, action: 'stay', destination: null };
  }

  function gateBadgeLabel(gate) {
    if (gate === 'public-guest') return 'Public Guest';
    if (gate === 'member-only') return 'Member Only';
    return 'Discovery Only';
  }

  function buildSyntheticPublicDocItem(entry) {
    return {
      id: entry.id + '-overview',
      video_id: entry.id + '-overview',
      title: entry.title + ' — Public Overview',
      public_doc: {
        doc_id: entry.id + '-overview',
        foundup_id: entry.foundup_id || entry.id,
        kind: 'document',
        title: entry.title,
        canonical_github_url: 'https://github.com/FOUNDUPS/Foundups-Agent',
        pinned_revision: 'approved-discovery',
        execution_notice: 'Read-only Discovery overview staged from registry-approved metadata.',
        overview: {
          outcome: entry.summary,
          solution: entry.subtitle || 'Shared WikiTube & Discovery adapter presentation.',
          pain: 'Access gate: ' + gateBadgeLabel(entry.routing_gate) + '.'
        },
        sections: (entry.slides || []).map(function (s, idx) {
          return {
            section_id: 'slide-' + (idx + 1),
            heading: (s.eyebrow ? s.eyebrow + ' — ' : '') + s.title,
            body: s.words || ''
          };
        })
      }
    };
  }

  function buildWikiTubeQueue(entry, docsPayload) {
    var queue = [];
    if (entry.wikitube_media && typeof entry.wikitube_media.source_url === 'string') {
      queue.push({
        id: entry.id + '-media',
        video_id: entry.id + '-media',
        title: entry.wikitube_media.title || entry.title,
        source_url: entry.wikitube_media.source_url
      });
    }
    if (docsPayload && Array.isArray(docsPayload.documents)) {
      docsPayload.documents.forEach(function (doc) {
        if (!doc || !doc.doc_id) return;
        queue.push({
          id: doc.doc_id,
          video_id: doc.doc_id,
          title: doc.title || doc.doc_id,
          public_doc: Object.assign({}, doc, {
            foundup_id: docsPayload.foundup_id || entry.foundup_id || entry.id,
            overview: docsPayload.overview || null
          })
        });
      });
    }
    if (!queue.length) {
      queue.push(buildSyntheticPublicDocItem(entry));
    }
    return queue;
  }

  function createAdapter(config) {
    config = config || {};
    var doc = config.document || global.document;
    var root = config.root || (doc ? doc.getElementById('discovery') : null);
    var fetchImpl = config.fetch || (typeof global.fetch === 'function' ? global.fetch.bind(global) : null);
    var navigateImpl = config.navigate || function (url) { global.location.assign(url); };
    var authCheckImpl = config.isSignedIn || function () { return Boolean(global.Clerk && global.Clerk.user); };
    var openAuthGateImpl = config.openAuthGate || function () {
      if (typeof global.dispatchEvent === 'function' && typeof global.CustomEvent === 'function') {
        global.dispatchEvent(new global.CustomEvent('apex:open-disclaimer'));
      }
      var modal = doc && doc.getElementById('disclaimerModal');
      if (modal && modal.style.display !== 'flex') modal.style.display = 'flex';
    };

    var catalog = null;
    var docsCache = new Map();
    var activeFilter = 'all';
    var activeId = null;
    var slideIndex = 0;
    var loadedAudioSrc = null;
    var playing = false;
    var finished = false;
    var silent = false;
    var timer = null;
    var deadline = 0;
    var remaining = 0;
    var revision = 0;
    var selectionEpoch = 0;
    var wordsHidden = false;
    var activeDocIndex = 0;

    function byId(id) {
      return (root && root.querySelector('#' + id)) || (doc && doc.getElementById(id));
    }

    function getVisibleItems(filter) {
      if (!catalog || !Array.isArray(catalog.items)) return [];
      var targetFilter = filter || activeFilter;
      return catalog.items.filter(function (item) {
        if (!item || item.public_visible !== true || item.staged_private === true) return false;
        if (targetFilter === 'core') return item.kind === 'core_deck';
        if (targetFilter === 'public-guest') return item.routing_gate === 'public-guest';
        if (targetFilter === 'member-only') return item.routing_gate === 'member-only';
        return true;
      });
    }

    function getActiveEntry() {
      if (!catalog || !Array.isArray(catalog.items)) return null;
      return catalog.items.find(function (item) { return item.id === activeId; }) || null;
    }

    function audioEl() { return byId('apexNarratorAudio'); }

    function updatePlaybackControls() {
      var playBtn = byId('apexPlayBtn');
      var voiceBtn = byId('apexVoiceBtn');
      if (playBtn) {
        var label = playing ? 'Pause' : (finished ? 'Replay' : 'Play');
        playBtn.textContent = label;
        playBtn.setAttribute('aria-label', label + (silent ? ' slides' : ' narration'));
      }
      if (voiceBtn) voiceBtn.hidden = !silent;
    }

    function pauseNarration() {
      if (timer && typeof performance !== 'undefined') {
        remaining = Math.max(1, deadline - performance.now());
      }
      clearTimeout(timer);
      timer = null;
      revision++;
      playing = false;
      var audio = audioEl();
      if (audio && typeof audio.pause === 'function') audio.pause();
      updatePlaybackControls();
    }

    function currentSlide() {
      var entry = getActiveEntry();
      var slides = entry && Array.isArray(entry.slides) ? entry.slides : [];
      return slides[slideIndex] || null;
    }

    function slideDurationMs() {
      var entry = getActiveEntry();
      var durations = entry?.narration?.durations;
      var sec = Array.isArray(durations) && Number.isFinite(durations[slideIndex]) ? durations[slideIndex] : 8;
      return Math.max(1000, sec * 1000);
    }

    function advanceSlide() {
      if (!playing) return;
      var entry = getActiveEntry();
      var slides = entry?.slides || [];
      if (slideIndex + 1 < slides.length) {
        showSlide(slideIndex + 1);
      } else {
        finished = true;
        pauseNarration();
        var statusEl = byId('apexPlaybackStatus');
        if (statusEl) statusEl.textContent = 'End of presentation.';
      }
    }

    function startSilentClock() {
      var token = ++revision;
      silent = true;
      var audio = audioEl();
      if (audio && typeof audio.pause === 'function') audio.pause();
      clearTimeout(timer);
      var ms = remaining || slideDurationMs();
      deadline = (typeof performance !== 'undefined' ? performance.now() : Date.now()) + ms;
      timer = setTimeout(function () {
        if (token !== revision) return;
        timer = null;
        advanceSlide();
      }, ms);
      updatePlaybackControls();
    }

    function startNarration() {
      var slide = currentSlide();
      if (!slide) return;
      playing = true;
      finished = false;
      var statusEl = byId('apexPlaybackStatus');
      if (statusEl) statusEl.textContent = '';
      updatePlaybackControls();
      if (silent || !slide.audio) {
        startSilentClock();
        return;
      }
      var token = ++revision;
      var audio = audioEl();
      if (!audio) { startSilentClock(); return; }
      function fallback(err) {
        if (token !== revision || !playing) return;
        if (err && err.name !== 'NotAllowedError' && statusEl) {
          statusEl.textContent = 'Narration unavailable. Slides will continue.';
        }
        loadedAudioSrc = null;
        startSilentClock();
      }
      try {
        if (loadedAudioSrc !== slide.audio) {
          audio.pause();
          audio.src = slide.audio;
          loadedAudioSrc = slide.audio;
        } else if (audio.ended) {
          audio.currentTime = 0;
        }
        Promise.resolve(audio.play()).catch(fallback);
      } catch (err) {
        fallback(err);
      }
    }

    function renderSlide() {
      var entry = getActiveEntry();
      if (!entry) return;
      var slides = Array.isArray(entry.slides) ? entry.slides : [];
      var slide = slides[slideIndex] || slides[0];
      var total = slides.length || 1;
      var eyebrow = byId('apexSlideEyebrow');
      var heading = byId('apexSlideHeading');
      var words = byId('apexSlideWords');
      var art = byId('apexSlideArt');
      var count = byId('apexSlideCount');
      var progress = byId('apexSlideProgress');
      var backBtn = byId('apexSlideBackBtn');
      var nextBtn = byId('apexSlideNextBtn');
      var slideStage = byId('apexSlideStage');

      if (slide) {
        if (eyebrow) eyebrow.textContent = slide.eyebrow || '';
        if (heading) heading.textContent = slide.title || entry.title;
        if (words) words.textContent = slide.words || '';
        if (art && slide.art) {
          art.src = slide.art;
          art.alt = slide.art_alt || entry.title;
        }
      }
      if (count) count.textContent = (slideIndex + 1) + ' / ' + total;
      if (progress) {
        progress.max = total;
        progress.value = slideIndex + 1;
      }
      if (backBtn) backBtn.disabled = slideIndex <= 0;
      if (nextBtn) nextBtn.disabled = slideIndex >= total - 1;
      if (slideStage) slideStage.classList.toggle('hide-words', wordsHidden);
      updatePlaybackControls();
    }

    function showSlide(nextIdx) {
      var entry = getActiveEntry();
      var slides = entry?.slides || [];
      var clamped = Math.min(Math.max(0, nextIdx), Math.max(0, slides.length - 1));
      var changed = clamped !== slideIndex;
      var resume = playing;
      if (changed) {
        pauseNarration();
        loadedAudioSrc = null;
        remaining = 0;
        finished = false;
        var statusEl = byId('apexPlaybackStatus');
        if (statusEl) statusEl.textContent = '';
      }
      slideIndex = clamped;
      renderSlide();
      if (changed && resume) startNarration();
    }

    function renderDocsPanel(entry, payload, docIdx) {
      var panel = byId('apexPublicDocsPanel');
      if (!panel) return;
      panel.dataset.readOnly = 'true';
      panel.dataset.executable = 'false';

      if (!entry.public_docs_id) {
        panel.replaceChildren();
        var empty = doc.createElement('p');
        empty.className = 'apex-docs-empty';
        empty.textContent = 'No approved public GitHub documentation bundle is staged for this FoundUp yet. Overview reflects registry-approved metadata only.';
        panel.appendChild(empty);
        return;
      }

      if (!payload || !Array.isArray(payload.documents) || !payload.documents.length) {
        panel.replaceChildren();
        var loading = doc.createElement('p');
        loading.className = 'apex-docs-empty';
        loading.textContent = 'Loading approved public documentation (/member/discovery/docs/' + entry.public_docs_id + '.public.json)...';
        panel.appendChild(loading);
        return;
      }

      var idx = Math.min(Math.max(0, docIdx || 0), payload.documents.length - 1);
      activeDocIndex = idx;
      var activeDoc = payload.documents[idx];

      var tabs = doc.createElement('div');
      tabs.className = 'apex-docs-tabs';
      tabs.setAttribute('role', 'tablist');
      tabs.setAttribute('aria-label', 'Approved public project documents');
      payload.documents.forEach(function (d, i) {
        var tab = doc.createElement('button');
        tab.type = 'button';
        tab.className = 'apex-doc-tab' + (i === idx ? ' is-active' : '');
        tab.setAttribute('role', 'tab');
        tab.setAttribute('aria-selected', String(i === idx));
        tab.textContent = d.title || d.doc_id;
        tab.addEventListener('click', function () {
          renderDocsPanel(entry, payload, i);
        });
        tabs.appendChild(tab);
      });

      var meta = doc.createElement('div');
      meta.className = 'apex-docs-meta';
      var badge = doc.createElement('span');
      badge.className = 'apex-doc-badge';
      badge.textContent = String(activeDoc.kind || 'document').toUpperCase() + ' · READ-ONLY';
      meta.appendChild(badge);
      var ghHref = sanitizeEnterUrl(activeDoc.canonical_github_url || '') ||
        (typeof activeDoc.canonical_github_url === 'string' && activeDoc.canonical_github_url.startsWith('https://github.com/')
          ? activeDoc.canonical_github_url
          : null);
      if (ghHref) {
        var link = doc.createElement('a');
        link.className = 'apex-doc-source-link';
        link.href = ghHref;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = (activeDoc.source_path || 'Source') + ' @ ' + String(activeDoc.pinned_revision || '').slice(0, 7);
        meta.appendChild(link);
      }

      var body = doc.createElement('div');
      body.className = 'apex-docs-body';
      if (payload.overview && (payload.overview.outcome || payload.overview.solution || payload.overview.pain)) {
        var ov = doc.createElement('div');
        ov.className = 'apex-doc-overview';
        [['Outcome', payload.overview.outcome], ['Solution', payload.overview.solution], ['Pain', payload.overview.pain]]
          .forEach(function (pair) {
            if (!pair[1]) return;
            var p = doc.createElement('p');
            var strong = doc.createElement('strong');
            strong.textContent = pair[0] + ': ';
            p.appendChild(strong);
            p.appendChild(doc.createTextNode(pair[1]));
            ov.appendChild(p);
          });
        body.appendChild(ov);
      }

      var sections = Array.isArray(activeDoc.sections) ? activeDoc.sections.slice(0, 4) : [];
      sections.forEach(function (sec) {
        var secEl = doc.createElement('section');
        secEl.className = 'apex-doc-section';
        var h4 = doc.createElement('h4');
        h4.textContent = sec.heading || 'Section';
        var text = doc.createElement('p');
        text.textContent = String(sec.body || '').slice(0, 600);
        secEl.appendChild(h4);
        secEl.appendChild(text);
        body.appendChild(secEl);
      });

      panel.replaceChildren(tabs, meta, body);
    }

    async function hydratePublicDocs(entry, epoch) {
      var docsId = validSlug(entry && entry.public_docs_id);
      if (!docsId) {
        renderDocsPanel(entry, null, 0);
        return null;
      }
      if (docsCache.has(docsId)) {
        var cached = docsCache.get(docsId);
        if (epoch === selectionEpoch) renderDocsPanel(entry, cached, 0);
        return cached;
      }
      renderDocsPanel(entry, null, 0);
      if (!fetchImpl) return null;
      try {
        var resp = await fetchImpl(DOCS_PREFIX + encodeURIComponent(docsId) + '.public.json', {
          credentials: 'omit',
          cache: 'no-store'
        });
        if (!resp.ok) return null;
        var payload = await resp.json();
        if (!payload || payload.foundup_id !== docsId || !Array.isArray(payload.documents)) return null;
        docsCache.set(docsId, payload);
        if (epoch === selectionEpoch) renderDocsPanel(entry, payload, 0);
        return payload;
      } catch (_err) {
        return null;
      }
    }

    function renderTiles() {
      var grid = byId('apexDiscoveryTiles');
      if (!grid) return;
      var items = getVisibleItems(activeFilter);
      grid.replaceChildren();
      items.forEach(function (item) {
        var btn = doc.createElement('button');
        btn.type = 'button';
        btn.className = 'apex-discovery-tile' + (item.id === activeId ? ' is-selected' : '');
        btn.dataset.discoveryId = item.id;
        btn.dataset.routingGate = item.routing_gate;
        btn.setAttribute('aria-pressed', String(item.id === activeId));

        var top = doc.createElement('span');
        top.className = 'apex-tile-meta';
        var kindTag = item.kind === 'core_deck'
          ? ('DECK · ' + String(item.revision || '').toUpperCase())
          : String(item.category || 'portfolio').toUpperCase();
        top.textContent = kindTag;

        var title = doc.createElement('strong');
        title.className = 'apex-tile-title';
        title.textContent = item.title;

        var gatePill = doc.createElement('span');
        gatePill.className = 'apex-tile-gate apex-gate-' + item.routing_gate;
        gatePill.textContent = gateBadgeLabel(item.routing_gate);

        btn.appendChild(top);
        btn.appendChild(title);
        btn.appendChild(gatePill);
        btn.addEventListener('click', function () {
          selectEntry(item.id);
        });
        grid.appendChild(btn);
      });
    }

    function renderFilterChips() {
      var bar = byId('apexDiscoveryFilters');
      if (!bar) return;
      var buttons = bar.querySelectorAll('[data-discovery-filter]');
      buttons.forEach(function (btn) {
        var f = btn.dataset.discoveryFilter;
        var active = f === activeFilter;
        btn.classList.toggle('is-active', active);
        btn.setAttribute('aria-pressed', String(active));
      });
    }

    function renderStageHeader(entry) {
      var titleEl = byId('apexStageTitle');
      var voiceEl = byId('apexStageVoice');
      var gateBadge = byId('apexRoutingBadge');
      var gateNote = byId('apexRoutingNote');
      var gateStatus = byId('apexGateStatus');
      var enterBtn = byId('apexEnterFoundupBtn');
      var countMeta = byId('apexCatalogSummary');

      if (titleEl) titleEl.textContent = entry.title + (entry.revision ? ' (' + entry.revision + ')' : '');
      if (voiceEl) {
        var engine = entry?.narration?.engine || 'kokoro-82m';
        var voiceId = entry?.narration?.voice_id || 'af_heart';
        voiceEl.textContent = 'Narration: ' + engine + ' · ' + voiceId;
      }
      var effectiveGate = (entry.staged_private === true || entry.public_visible === false)
        ? 'discovery-only'
        : entry.routing_gate;
      if (gateBadge) {
        gateBadge.textContent = gateBadgeLabel(effectiveGate);
        gateBadge.className = 'apex-routing-badge apex-gate-' + effectiveGate;
      }
      if (gateNote) {
        gateNote.textContent = effectiveGate === 'public-guest'
          ? 'Open public discovery route. Explicit Enter FoundUp opens the destination.'
          : (effectiveGate === 'member-only'
              ? 'Member admission required. Enter FoundUp routes through Clerk terms & invite check.'
              : 'Discovery-only preview. Held in place with no outbound workspace navigation.');
      }
      if (gateStatus) gateStatus.textContent = '';
      if (enterBtn) {
        enterBtn.dataset.routingGate = effectiveGate;
        enterBtn.dataset.entryId = entry.id;
        enterBtn.textContent = effectiveGate === 'discovery-only'
          ? 'Discovery Only (Stay Here)'
          : (entry.enter_label || 'Enter FoundUp');
      }
      if (countMeta && catalog) {
        countMeta.textContent = catalog.core_deck_count + ' core decks · ' +
          catalog.portfolio_entry_count + ' public FoundUps';
      }
    }

    function selectEntry(entryId) {
      if (!catalog || !Array.isArray(catalog.items)) return null;
      var next = catalog.items.find(function (item) { return item.id === entryId; });
      if (!next) return null;
      selectionEpoch++;
      pauseNarration();
      loadedAudioSrc = null;
      remaining = 0;
      finished = false;
      silent = false;
      activeId = next.id;
      slideIndex = 0;
      activeDocIndex = 0;
      renderTiles();
      renderStageHeader(next);
      renderSlide();
      hydratePublicDocs(next, selectionEpoch);
      return next;
    }

    function enterSelectedFoundUp() {
      var entry = getActiveEntry();
      if (!entry) return { gate: 'discovery-only', allowed: false, action: 'stay', destination: null };
      var decision = resolveRoutingGate(entry, {
        isSignedIn: authCheckImpl(),
        projection: global.mallVideoProjection
      });
      var statusEl = byId('apexGateStatus');
      if (decision.action === 'navigate' && decision.destination) {
        if (statusEl) statusEl.textContent = 'Entering ' + entry.title + '...';
        navigateImpl(decision.destination);
      } else if (decision.action === 'auth-gate') {
        if (statusEl) statusEl.textContent = 'Member-only FoundUp: accept terms and sign in with an invite code to enter.';
        openAuthGateImpl(entry);
      } else {
        if (statusEl) statusEl.textContent = 'Discovery-only entry: no public workspace route is active for this item yet.';
      }
      return decision;
    }

    async function openInWikiTube(triggerEl) {
      var entry = getActiveEntry();
      if (!entry || !global.mallVideoPlayer || typeof global.mallVideoPlayer.open !== 'function') return false;
      pauseNarration();
      var docsId = validSlug(entry.public_docs_id);
      var docsPayload = docsId ? (docsCache.get(docsId) || await hydratePublicDocs(entry, selectionEpoch)) : null;
      var queue = buildWikiTubeQueue(entry, docsPayload);
      global.mallVideoPlayer.open(entry.foundup_id || entry.id, queue, 0, {
        theater: true,
        scoped: true,
        autoplay: false,
        returnFocusTo: triggerEl || byId('apexOpenWikiTubeBtn')
      });
      return true;
    }

    function bindStaticControls() {
      var filters = byId('apexDiscoveryFilters');
      if (filters) {
        filters.querySelectorAll('[data-discovery-filter]').forEach(function (btn) {
          btn.addEventListener('click', function () {
            activeFilter = btn.dataset.discoveryFilter || 'all';
            renderFilterChips();
            renderTiles();
          });
        });
      }
      var backBtn = byId('apexSlideBackBtn');
      var nextBtn = byId('apexSlideNextBtn');
      var playBtn = byId('apexPlayBtn');
      var voiceBtn = byId('apexVoiceBtn');
      var wordsBtn = byId('apexWordsBtn');
      var enterBtn = byId('apexEnterFoundupBtn');
      var wikiBtn = byId('apexOpenWikiTubeBtn');
      var audio = audioEl();

      if (backBtn) backBtn.addEventListener('click', function () { showSlide(slideIndex - 1); });
      if (nextBtn) nextBtn.addEventListener('click', function () { showSlide(slideIndex + 1); });
      if (playBtn) {
        playBtn.addEventListener('click', function () {
          if (playing) { pauseNarration(); return; }
          if (finished) showSlide(0);
          startNarration();
        });
      }
      if (voiceBtn) {
        voiceBtn.addEventListener('click', function () {
          pauseNarration();
          silent = false;
          remaining = 0;
          if (finished) showSlide(0);
          loadedAudioSrc = null;
          startNarration();
        });
      }
      if (wordsBtn) {
        wordsBtn.addEventListener('click', function () {
          wordsHidden = !wordsHidden;
          wordsBtn.setAttribute('aria-pressed', String(!wordsHidden));
          var slideStage = byId('apexSlideStage');
          if (slideStage) slideStage.classList.toggle('hide-words', wordsHidden);
        });
      }
      if (enterBtn) enterBtn.addEventListener('click', enterSelectedFoundUp);
      if (wikiBtn) wikiBtn.addEventListener('click', function () { openInWikiTube(wikiBtn); });
      if (audio) {
        audio.addEventListener('ended', function () {
          if (playing && !silent) advanceSlide();
        });
        audio.addEventListener('error', function () {
          if (!playing || silent) return;
          var statusEl = byId('apexPlaybackStatus');
          if (statusEl) statusEl.textContent = 'Narration unavailable. Slides will continue.';
          loadedAudioSrc = null;
          startSilentClock();
        });
      }
      if (typeof global.addEventListener === 'function') {
        global.addEventListener('pagehide', pauseNarration);
      }
      if (doc && typeof doc.addEventListener === 'function') {
        doc.addEventListener('visibilitychange', function () {
          if (doc.hidden && playing) pauseNarration();
        });
      }
    }

    async function readPublicJson(url) {
      if (!fetchImpl) return null;
      try {
        var response = await fetchImpl(url, { credentials: 'omit', cache: 'no-store' });
        return response.ok ? await response.json() : null;
      } catch (_err) {
        return null;
      }
    }

    async function init() {
      var footer = global.mallApprovedFooter;
      var inputs = await Promise.all([
        config.catalog || readPublicJson(CATALOG_URL),
        footer ? readPublicJson(footer.PUBLIC_CATALOG_URL) : null
      ]);
      var presentations = inputs[0];
      if (!Array.isArray(presentations?.items)) return false;
      var approved = footer ? footer.selectApprovedPublicEntries(inputs[1]) : [];
      var approvedIds = new Set(approved.map(function (entry) { return entry.foundup_id; }));
      var coreDeckIds = new Set(['what-is-a-foundup', 'what-is-the-foundup-mall', 'foundups-economic-engine']);
      var items = presentations.items.filter(function (item) {
        if (!item || item.public_visible !== true || item.staged_private === true) return false;
        if (item.kind === 'core_deck') return item.foundup_id === 'mall' && coreDeckIds.has(item.id);
        return item.kind === 'portfolio_entry' && approvedIds.has(item.foundup_id);
      });
      var coreCount = items.filter(function (item) { return item.kind === 'core_deck'; }).length;
      catalog = Object.assign({}, presentations, {
        items: items, total_entries: items.length, core_deck_count: coreCount,
        portfolio_entry_count: items.length - coreCount
      });
      if (!items.length) return false;
      bindStaticControls();
      renderFilterChips();
      selectEntry(items[0].id);
      return true;
    }

    return {
      init: init,
      getCatalog: function () { return catalog; },
      getVisibleItems: getVisibleItems,
      getActiveEntry: getActiveEntry,
      getSlideIndex: function () { return slideIndex; },
      selectEntry: selectEntry,
      showSlide: showSlide,
      startNarration: startNarration,
      pauseNarration: pauseNarration,
      enterSelectedFoundUp: enterSelectedFoundUp,
      openInWikiTube: openInWikiTube
    };
  }

  var api = {
    resolveRoutingGate: resolveRoutingGate,
    sanitizeEnterUrl: sanitizeEnterUrl,
    buildWikiTubeQueue: buildWikiTubeQueue,
    createAdapter: createAdapter
  };
  global.apexDiscoveryWikiPlayer = api;

  if (global.document && !global.__APEX_DISCOVERY_NO_AUTOBOOT__) {
    var boot = function () {
      var section = global.document.getElementById('discovery');
      if (!section) return;
      var adapter = createAdapter({ root: section });
      global.apexDiscoveryWikiPlayer.instance = adapter;
      adapter.init();
    };
    if (global.document.readyState === 'loading') {
      global.document.addEventListener('DOMContentLoaded', boot);
    } else {
      boot();
    }
  }
})(typeof window !== 'undefined' ? window : globalThis);
