(function (global) {
  'use strict';

  var DATA = global.CLASSACTION_DATA;
  var GATE = global.CLASSACTION_GATE;
  var AUTOPOST_BASE_URL = 'https://foundup-japan-ai-autopost-camera-56566376153.us-west1.run.app/';

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function buildReactHandoffUrl(opts) {
    opts = opts || {};
    var origin = (global.location && /^https?:$/.test(global.location.protocol))
      ? global.location.origin
      : 'https://play.foundups.com';
    var returnUrl = new URL('/classaction/' + (opts.docId ? 'doc/' + encodeURIComponent(opts.docId) : ''), origin);
    if (opts.caseId) returnUrl.searchParams.set('case', String(opts.caseId));
    if (opts.editionRevision) returnUrl.searchParams.set('rev', String(opts.editionRevision));
    if (opts.sectionAnchor) returnUrl.searchParams.set('sec', String(opts.sectionAnchor));
    if (Number.isFinite(Number(opts.scrollOffset)) && Number(opts.scrollOffset) > 0) {
      returnUrl.searchParams.set('scroll', String(Math.round(Number(opts.scrollOffset))));
    }
    var intentToken = opts.reactionIntent || (
      'ca_ri_' + [opts.caseId || 'shared', opts.docId || 'hub', opts.editionRevision || 'current'].join('_').replace(/[^A-Za-z0-9_-]/g, '')
    );
    var target = new URL(AUTOPOST_BASE_URL);
    target.searchParams.set('reaction_intent', intentToken);
    target.searchParams.set('return_to', returnUrl.href);
    target.searchParams.set('max_duration_sec', '60');
    target.searchParams.set('privacy', 'unlisted');
    return {
      url: target.href,
      reactionIntent: intentToken,
      returnTo: returnUrl.href,
      reshareNotice: DATA.YOUTUBE_UNLISTED_NOTICE
    };
  }

  function filterScopedReactions(reactions, scopeOpts) {
    scopeOpts = scopeOpts || {};
    var list = Array.isArray(reactions) ? reactions : [];
    var out = [];
    for (var i = 0; i < list.length; i++) {
      var r = list[i];
      if (!r || r.status !== 'approved') continue;
      if (r.privacy_status !== 'unlisted' || r.public_playlist === true || r.embeddable === false) continue;
      if (r.audience === 'PUBLIC_APPROVED' && scopeOpts.guestConsent !== true) continue;
      if (scopeOpts.docId && r.doc_id !== scopeOpts.docId) continue;
      if (scopeOpts.caseId && r.case_id && r.case_id !== scopeOpts.caseId) continue;
      out.push(r);
    }
    return out;
  }

  function parseRoute(pathname, hash, search) {
    var raw = '';
    if (hash && hash.indexOf('#/') === 0) {
      raw = hash.slice(1);
    } else if (pathname && pathname.indexOf('/classaction') === 0) {
      raw = pathname.slice('/classaction'.length) || '/';
      if (raw === '/index.html') raw = '/';
    } else {
      raw = '/';
    }
    var clean = raw.replace(/\/+$/, '') || '/';
    var params = new URLSearchParams(search || '');

    if (clean === '/') return { view: 'landing', params: params, routeKey: '/' };
    if (clean === '/skills') return { view: 'skills', params: params, routeKey: '/skills' };
    if (clean === '/claimant') return { view: 'claimant', params: params, routeKey: '/claimant' };
    if (clean === '/propose') return { view: 'propose', params: params, routeKey: '/propose' };
    if (clean === '/add-documentation') return { view: 'add-documentation', params: params, routeKey: '/add-documentation' };
    if (clean === '/assign-compute') return { view: 'assign-compute', params: params, routeKey: '/assign-compute' };
    if (clean === '/feedback') return { view: 'feedback', params: params, routeKey: '/feedback' };
    if (clean === '/attorney-gate' || clean === '/attorney-portal') {
      return { view: 'attorney-gate', params: params, routeKey: '/attorney-gate' };
    }

    var caseMatch = clean.match(/^\/case\/(CUBE-CA-00[12])$/);
    if (caseMatch) {
      return {
        view: 'case',
        caseId: caseMatch[1],
        mode: params.get('mode') === 'videos' ? 'videos' : 'docs',
        params: params,
        routeKey: '/case/' + caseMatch[1]
      };
    }

    var docMatch = clean.match(/^\/doc\/(TILE-DOC-0[0-5])$/);
    if (docMatch) {
      return {
        view: 'doc',
        docId: docMatch[1],
        caseId: params.get('case') || null,
        mode: params.get('mode') === 'videos' ? 'videos' : 'docs',
        sectionAnchor: params.get('sec') || null,
        requestedRev: params.get('rev') || null,
        params: params,
        routeKey: '/doc/' + docMatch[1]
      };
    }

    return { view: 'not-found', raw: clean, params: params, routeKey: clean };
  }

  function createSyntheticAdapterRunner() {
    var cache = {};
    var counter = 0;
    var endorsements = {};
    var computeBalance = 120;
    return {
      getComputeBalance: function () { return computeBalance; },
      submitFixture: function (kind, fixtureKey, idempotencyKey, simulateFailure) {
        if (!idempotencyKey || !String(idempotencyKey).trim()) {
          return { ok: false, error: 'Idempotency key is required.' };
        }
        if (kind === 'claimant' && !DATA.SYNTHETIC_CLAIMANT_FIXTURES[fixtureKey]) {
          return { ok: false, error: 'Stage 1 rejects non-fixture or arbitrary claimant input.' };
        }
        if (kind === 'propose' && !DATA.SYNTHETIC_PROPOSAL_FIXTURES[fixtureKey]) {
          return { ok: false, error: 'Stage 1 rejects non-fixture or arbitrary proposal text.' };
        }
        if (kind === 'feedback') {
          var validCode = DATA.FEEDBACK_ISSUE_CODES.some(function (x) { return x.code === fixtureKey; });
          if (!validCode) {
            return { ok: false, error: 'Stage 1 technical feedback accepts only sanitized issue codes.' };
          }
        }
        if (kind === 'reddog_analyze') {
          if (simulateFailure) {
            return {
              ok: false,
              retryable: true,
              error: 'Red Dog analysis provider temporarily unavailable. Preserve your quarantine draft and retry cleanly.'
            };
          }
          return {
            ok: true,
            analysisId: 'RDA-' + String(fixtureKey).replace(/[^A-Za-z0-9_-]/g, ''),
            caseId: fixtureKey,
            recommendedDocs: fixtureKey === 'CUBE-CA-001' ? ['TILE-DOC-01', 'TILE-DOC-02', 'TILE-DOC-04'] : ['TILE-DOC-02', 'TILE-DOC-04'],
            quarantineReady: true,
            message: 'Red Dog structural check complete (PUBLIC_APPROVED evidence aligned; no autonomous filing authority).'
          };
        }
        if (kind === 'assign_compute') {
          var cost = Number(fixtureKey) || 10;
          if (cost <= 0 || cost > computeBalance) {
            return { ok: false, error: 'Insufficient FAM compute credits (available: ' + computeBalance + ').' };
          }
          if (simulateFailure) {
            return {
              ok: false,
              retryable: true,
              balance: computeBalance,
              error: 'FAM compute reservation failed before commit; zero credits debited.'
            };
          }
          var cKey = kind + ':' + cost + ':' + idempotencyKey;
          if (!cache[cKey]) {
            computeBalance -= cost;
            counter += 1;
            cache[cKey] = {
              ok: true,
              receiptId: 'FAM-COMP-' + String(counter).padStart(4, '0'),
              debitedCredits: cost,
              balance: computeBalance,
              message: 'Reserved and committed ' + cost + ' FAM compute credits (remaining balance: ' + computeBalance + ').'
            };
          }
          return cache[cKey];
        }
        if (kind === 'attorney_endorse') {
          var payload = fixtureKey && typeof fixtureKey === 'object' ? fixtureKey : {};
          if (!payload.caseId || !DATA.CASES[payload.caseId]) {
            return { ok: false, error: 'Valid case scope required for coalition endorsement.' };
          }
          if (payload.withdraw) {
            delete endorsements[payload.caseId + ':' + idempotencyKey];
            return { ok: true, nonBinding: true, withdrawn: true, caseId: payload.caseId, message: 'Non-binding coalition endorsement withdrawn.' };
          }
          endorsements[payload.caseId + ':' + idempotencyKey] = {
            caseId: payload.caseId,
            counselLabel: String(payload.counselLabel || 'Listed Counsel'),
            nonBinding: true
          };
          return {
            ok: true,
            nonBinding: true,
            caseId: payload.caseId,
            counselLabel: String(payload.counselLabel || 'Listed Counsel'),
            message: 'Non-binding coalition preference recorded (informational only; court order or direct engagement controls).'
          };
        }
        if (simulateFailure) {
          return {
            ok: false,
            retryable: true,
            error: 'Simulated provider error (SYNTHETIC_DEMO). Retry safely using the same idempotency key.'
          };
        }
        var cacheKey = kind + ':' + fixtureKey + ':' + idempotencyKey;
        if (!cache[cacheKey]) {
          counter += 1;
          cache[cacheKey] = 'SYN-' + kind.toUpperCase() + '-' + String(counter).padStart(4, '0');
        }
        return {
          ok: true,
          simulated: true,
          receiptId: cache[cacheKey],
          idempotencyKey: idempotencyKey,
          message: 'SYNTHETIC_DEMO confirmed locally (quarantined; no live network mutation).'
        };
      }
    };
  }

  function renderLanding(backUrl) {
    var c1 = DATA.CASES['CUBE-CA-001'];
    var c2 = DATA.CASES['CUBE-CA-002'];
    var allDocsLinks = Object.keys(DATA.DOCUMENTS).sort().map(function (docId) {
      var d = DATA.DOCUMENTS[docId];
      return '<li><a href="/classaction/doc/' + esc(docId) + '" data-ca-route="/doc/' + esc(docId) + '"><strong>' + esc(d.title) + '</strong></a> (' + esc(d.open_access_tier) + ')</li>';
    }).join('');
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row">' +
          '<span class="ca-badge ca-badge-public">PUBLIC_APPROVED &middot; PUBLIC_OPEN</span>' +
          '<span class="ca-badge ca-badge-synthetic">6 OPEN RESEARCH EDITIONS</span>' +
        '</div>' +
        '<h1>ClassAction FoundUp</h1>' +
        '<p>Unified public legal research, scoped 60-second unlisted video reactions, quarantined member documentation &amp; proposals, FAM compute allocation, and separated Legal Team governance inside p.fMALL.</p>' +
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-primary" href="/classaction/doc/TILE-DOC-00" data-ca-route="/doc/TILE-DOC-00">START HERE &middot; TILE-DOC-00</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/member/?foundup=classaction&amp;fractal=1#tile:foundup:classaction">Open in Fractal Mall</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/propose" data-ca-route="/propose">Red Dog &amp; Propose Case (TILE-PLUS-PROPOSE)</a>' +
        '</div>' +
      '</section>' +
      '<div class="ca-grid ca-grid-2">' +
        renderCasePreviewCard(c1) +
        renderCasePreviewCard(c2) +
      '</div>' +
      '<section class="ca-card">' +
        '<h2>All Six Open Public Research Editions</h2>' +
        '<ul>' + allDocsLinks + '</ul>' +
        '<div class="ca-alert ca-alert-info"><strong>Legal Team Counsel Boundary:</strong> ' + esc(DATA.RESTRICTED_COUNSEL_SUMMARY) + '</div>' +
      '</section>' +
      '<section class="ca-card">' +
        '<h2>Workspaces &amp; Member Actions</h2>' +
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/add-documentation" data-ca-route="/add-documentation">Add Documentation</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/assign-compute" data-ca-route="/assign-compute">Assign Compute</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/attorney-gate" data-ca-route="/attorney-gate">Attorney Portal &mdash; Legal Team</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/claimant" data-ca-route="/claimant">Claimant Demo</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/skills" data-ca-route="/skills">Four Skill Contracts</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/feedback" data-ca-route="/feedback">Technical Feedback</a>' +
          '<a class="ca-btn" href="' + esc(backUrl) + '">Back to Mall</a>' +
        '</div>' +
      '</section>'
    );
  }

  function renderCasePreviewCard(c) {
    return (
      '<article class="ca-card">' +
        '<div class="ca-badge-row">' +
          '<span class="ca-badge ca-badge-public">' + esc(c.cube_id) + '</span>' +
          '<span class="ca-badge">' + esc(c.evidence_type) + '</span>' +
        '</div>' +
        '<h2>' + esc(c.title) + '</h2>' +
        '<p><strong>Dated Status:</strong> ' + esc(c.dated_status) + '</p>' +
        '<p>' + esc(c.summary) + '</p>' +
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-primary" href="/classaction/case/' + esc(c.cube_id) + '" data-ca-route="/case/' + esc(c.cube_id) + '">Open ' + esc(c.cube_id) + '</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/case/' + esc(c.cube_id) + '?mode=videos" data-ca-route="/case/' + esc(c.cube_id) + '?mode=videos">Videos</a>' +
        '</div>' +
      '</article>'
    );
  }

  function renderVideoDeckSection(opts) {
    opts = opts || {};
    var guestConsent = opts.guestConsent === true;
    var scopedReactions = filterScopedReactions(opts.reactions || [], {
      caseId: opts.caseId || null,
      docId: opts.docId || null,
      guestConsent: guestConsent
    });
    var handoff = buildReactHandoffUrl({
      caseId: opts.caseId || null,
      docId: opts.docId || null,
      editionRevision: opts.editionRevision || null,
      sectionAnchor: opts.sectionAnchor || null
    });
    var cardsHtml = '';
    if (!guestConsent) {
      cardsHtml = '<div class="ca-alert ca-alert-info" data-ca-consent-required="true">' +
        '<p><strong>Open-Case Guest Viewing Consent Required:</strong> ' + esc(DATA.YOUTUBE_UNLISTED_NOTICE) + '</p>' +
        '<label><input id="caGuestVideoConsent" type="checkbox"> I understand and consent to view approved unlisted reactions for this case/document.</label>' +
      '</div>';
    } else if (!scopedReactions.length) {
      cardsHtml = '<div class="ca-alert ca-alert-info" data-ca-video-empty="true" role="status">' +
        'No reviewed reactions yet for ' + esc(opts.docId || opts.caseId || 'this scope') + '. Unscoped Mall/HPC videos are never shown here.' +
      '</div>';
    } else {
      cardsHtml = '<div class="ca-grid ca-grid-2">' + scopedReactions.map(function (r) {
        var readHref = '/classaction/doc/' + esc(r.doc_id || opts.docId || 'TILE-DOC-00') +
          (r.case_id ? '?case=' + esc(r.case_id) : '') +
          (r.edition_revision ? (r.case_id ? '&' : '?') + 'rev=' + esc(r.edition_revision) : '') +
          (r.section_anchor ? '&sec=' + esc(r.section_anchor) : '');
        return '<article class="ca-card" data-ca-reaction-id="' + esc(r.reaction_id || r.video_id) + '">' +
          '<div class="ca-badge-row"><span class="ca-badge ca-badge-public">unlisted &middot; approved</span><span class="ca-badge">' + esc(r.case_id || 'shared') + '</span></div>' +
          '<h3>' + esc(r.title || r.video_id) + '</h3>' +
          '<div class="ca-actions">' +
            '<a class="ca-btn ca-btn-primary" data-ca-read-source="true" href="' + esc(readHref) + '">Read source</a>' +
          '</div>' +
        '</article>';
      }).join('') + '</div>';
    }

    return (
      '<section class="ca-card" data-ca-video-deck="true">' +
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-public">SCOPED VIDEO VIEW</span></div>' +
        '<h2>Reviewed 60-Second Unlisted Reactions</h2>' +
        '<p>' + esc(DATA.YOUTUBE_UNLISTED_NOTICE) + '</p>' +
        cardsHtml +
        '<div class="ca-actions" style="margin-top:0.75rem;">' +
          '<a class="ca-btn ca-btn-primary" data-ca-react-handoff="true" href="' + esc(handoff.url) + '" target="_blank" rel="noopener noreferrer">React (60s AutoPost)</a>' +
        '</div>' +
      '</section>'
    );
  }

  function renderCaseView(caseId, options) {
    options = options || {};
    var c = DATA.CASES[caseId];
    if (!c) return renderNotFound('/case/' + caseId);
    var mode = options.mode === 'videos' ? 'videos' : 'docs';
    var responsesHtml = c.party_responses.map(function (r) {
      return '<li><strong>' + esc(r.party) + '</strong> (' + esc(r.date) + ' &middot; ' + esc(r.evidence_type) + '): ' + esc(r.statement) + '</li>';
    }).join('');
    var holdsHtml = (c.research_holds && c.research_holds.length)
      ? '<h2>Research Holds</h2><ul>' + c.research_holds.map(function (h) {
          return '<li><span class="ca-badge">' + esc(h.status) + '</span> <strong>' + esc(h.topic) + '</strong>: ' + esc(h.reason) + '</li>';
        }).join('') + '</ul>'
      : '';
    var docsHtml = c.doc_ids.map(function (docId) {
      var d = DATA.DOCUMENTS[docId];
      var summary = d.case_excerpts ? (d.case_excerpts[caseId] || d.excerpt || '') : (d.excerpt || '');
      return (
        '<article class="ca-card">' +
          '<div class="ca-badge-row">' +
            '<span class="ca-badge">' + esc(docId) + '</span>' +
            '<span class="ca-badge ca-badge-public">' + esc(d.visibility_class) + ' &middot; ' + esc(d.open_access_tier) + '</span>' +
          '</div>' +
          '<h3>' + esc(d.title) + '</h3>' +
          '<p>' + esc(summary) + '</p>' +
          '<div class="ca-actions">' +
            '<a class="ca-btn ca-btn-primary" href="/classaction/doc/' + esc(docId) + '?case=' + esc(caseId) + '" data-ca-route="/doc/' + esc(docId) + '?case=' + esc(caseId) + '">Read ' + esc(docId) + '</a>' +
          '</div>' +
        '</article>'
      );
    }).join('');

    return (
      '<section class="ca-card">' +
        '<div class="ca-actions">' +
          '<a class="ca-btn" href="/classaction/" data-ca-route="/">&larr; Back to ClassAction Home</a>' +
          '<a class="ca-btn ' + (mode === 'docs' ? 'ca-btn-primary' : 'ca-btn-secondary') + '" href="/classaction/case/' + esc(c.cube_id) + '" data-ca-route="/case/' + esc(c.cube_id) + '">Documents</a>' +
          '<a class="ca-btn ' + (mode === 'videos' ? 'ca-btn-primary' : 'ca-btn-secondary') + '" href="/classaction/case/' + esc(c.cube_id) + '?mode=videos" data-ca-route="/case/' + esc(c.cube_id) + '?mode=videos">Videos</a>' +
        '</div>' +
        '<div class="ca-badge-row" style="margin-top:0.75rem;">' +
          '<span class="ca-badge ca-badge-public">' + esc(c.cube_id) + '</span>' +
          '<span class="ca-badge">' + esc(c.legal_procedure_status) + '</span>' +
        '</div>' +
        '<h1>' + esc(c.title) + '</h1>' +
        '<p><strong>Dated Status:</strong> ' + esc(c.dated_status) + '</p>' +
        '<p>' + esc(c.summary) + '</p>' +
        '<dl class="ca-meta-dl">' +
          '<dt>Primary Source Anchor</dt><dd><a href="' + esc(c.source_provenance.source) + '" target="_blank" rel="noopener noreferrer">' + esc(c.source_provenance.source) + '</a></dd>' +
          '<dt>Observed At</dt><dd>' + esc(c.source_provenance.observed_at) + '</dd>' +
          '<dt>Coverage &amp; Limits</dt><dd>' + esc(c.source_provenance.coverage_limits) + '</dd>' +
        '</dl>' +
        '<h2>Recorded Party Positions</h2>' +
        '<ul>' + responsesHtml + '</ul>' +
        holdsHtml +
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-primary" href="/classaction/claimant?case=' + esc(c.cube_id) + '" data-ca-route="/claimant?case=' + esc(c.cube_id) + '">Claimant Entry (Synthetic Demo)</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/attorney-gate?case=' + esc(c.cube_id) + '" data-ca-route="/attorney-gate?case=' + esc(c.cube_id) + '">Attorney Portal &mdash; Legal Team</a>' +
        '</div>' +
      '</section>' +
      (mode === 'videos'
        ? renderVideoDeckSection({ caseId: c.cube_id, reactions: options.reactions, guestConsent: options.guestConsent })
        : ('<h2>Case-Scoped Open Documents (' + esc(c.cube_id) + ')</h2><div class="ca-grid ca-grid-2">' + docsHtml + '</div>'))
    );
  }

  function renderDocView(docId, caseId, options) {
    options = options || {};
    var d = DATA.DOCUMENTS[docId];
    if (!d) return renderNotFound('/doc/' + docId);

    // Explicitly refuse silent CUBE-CA-001 fallback on invalid or non-applicable case scope!
    if (caseId != null && caseId !== '') {
      if (!DATA.CASES[caseId]) {
        return '<section class="ca-card" data-ca-scope-error="unknown_case"><h1>Unknown Case Scope</h1>' +
          '<p>Case identifier <code>' + esc(caseId) + '</code> does not exist. Silent fallback is disabled.</p>' +
          '<div class="ca-actions"><a class="ca-btn ca-btn-primary" href="/classaction/doc/' + esc(docId) + '" data-ca-route="/doc/' + esc(docId) + '">Open ' + esc(docId) + ' Unscoped</a></div></section>';
      }
      if (d.applicable_case_ids.indexOf(caseId) === -1) {
        return '<section class="ca-card" data-ca-scope-error="inapplicable_case"><h1>Case Scope Mismatch</h1>' +
          '<p>Document <strong>' + esc(docId) + '</strong> applies only to: <code>' + esc(d.applicable_case_ids.join(', ')) +
          '</code>. It does not apply to <code>' + esc(caseId) + '</code>.</p>' +
          '<div class="ca-actions"><a class="ca-btn ca-btn-primary" href="/classaction/case/' + esc(caseId) + '" data-ca-route="/case/' + esc(caseId) + '">&larr; Back to ' + esc(caseId) + '</a></div></section>';
      }
    }

    var activeCase = caseId || d.primary_case_id || null;
    var mode = options.mode === 'videos' ? 'videos' : 'docs';
    var requestedRev = options.requestedRev || null;
    var superseded = !!(requestedRev && requestedRev !== d.edition_revision);
    var activeAnchor = options.sectionAnchor || (d.sections && d.sections.length ? d.sections[0].section_anchor : null);
    var backHref = activeCase ? ('/classaction/case/' + activeCase) : '/classaction/';
    var backRoute = activeCase ? ('/case/' + activeCase) : '/';
    var docQuery = activeCase ? ('?case=' + encodeURIComponent(activeCase)) : '';
    var vidQuery = activeCase ? ('?case=' + encodeURIComponent(activeCase) + '&mode=videos') : '?mode=videos';
    var handoff = buildReactHandoffUrl({
      caseId: activeCase,
      docId: docId,
      editionRevision: d.edition_revision,
      sectionAnchor: activeAnchor
    });

    var sectionsHtml = (d.sections || []).map(function (sec) {
      var isCurrent = sec.section_anchor === activeAnchor;
      return '<article id="' + esc(sec.section_anchor) + '" class="ca-card' + (isCurrent ? ' ca-section-focused' : '') + '">' +
        '<h3>' + esc(sec.heading) + ' <small><code>#' + esc(sec.section_anchor) + '</code></small></h3>' +
        '<p>' + esc(sec.body) + '</p>' +
      '</article>';
    }).join('');

    var bodyHtml = (activeCase && d.case_excerpts && d.case_excerpts[activeCase])
      ? ('<p>' + esc(d.case_excerpts[activeCase]) + '</p>' + sectionsHtml)
      : ((d.excerpt ? '<p>' + esc(d.excerpt) + '</p>' : '') + sectionsHtml);

    return (
      '<article class="ca-card">' +
        '<div class="ca-actions">' +
          '<a class="ca-btn" href="' + esc(backHref) + '" data-ca-route="' + esc(backRoute) + '">&larr; Back</a>' +
          '<a class="ca-btn ' + (mode === 'docs' ? 'ca-btn-primary' : 'ca-btn-secondary') + '" href="/classaction/doc/' + esc(docId) + esc(docQuery) + '" data-ca-route="/doc/' + esc(docId) + esc(docQuery) + '">Document</a>' +
          '<a class="ca-btn ' + (mode === 'videos' ? 'ca-btn-primary' : 'ca-btn-secondary') + '" href="/classaction/doc/' + esc(docId) + esc(vidQuery) + '" data-ca-route="/doc/' + esc(docId) + esc(vidQuery) + '">Videos</a>' +
          '<a class="ca-btn ca-btn-secondary" data-ca-react-handoff="true" href="' + esc(handoff.url) + '" target="_blank" rel="noopener noreferrer">React (60s AutoPost)</a>' +
        '</div>' +
        '<div class="ca-badge-row" style="margin-top:0.75rem;">' +
          '<span class="ca-badge">' + esc(d.doc_id) + '</span>' +
          '<span class="ca-badge ca-badge-public">' + esc(d.visibility_class) + ' &middot; ' + esc(d.open_access_tier) + '</span>' +
          '<span class="ca-badge" data-ca-edition-rev="' + esc(d.edition_revision) + '">' + esc(d.edition_revision.slice(0, 18)) + '</span>' +
        '</div>' +
        '<h1>' + esc(d.title) + '</h1>' +
        (superseded ? '<div class="ca-alert ca-alert-info" data-ca-superseded-warning="true"><strong>Superseded Edition Warning:</strong> Anchor referenced <code>' + esc(requestedRev) + '</code>; showing current edition <code>' + esc(d.edition_revision) + '</code>.</div>' : '') +
        (mode === 'videos'
          ? renderVideoDeckSection({
              caseId: activeCase,
              docId: docId,
              editionRevision: d.edition_revision,
              sectionAnchor: activeAnchor,
              reactions: options.reactions,
              guestConsent: options.guestConsent
            })
          : bodyHtml) +
        '<dl class="ca-meta-dl">' +
          '<dt>Applicable Cases</dt><dd>' + esc(d.applicable_case_ids.join(', ')) + '</dd>' +
          '<dt>Source</dt><dd>' + esc(d.source) + '</dd>' +
          '<dt>As Of Date</dt><dd>' + esc(d.date) + '</dd>' +
          '<dt>Edition Revision</dt><dd><code>' + esc(d.edition_revision) + '</code></dd>' +
          '<dt>Uncertainty / Coverage</dt><dd>' + esc(d.uncertainty) + '</dd>' +
          '<dt>Legal Team Boundary</dt><dd>' + esc(DATA.RESTRICTED_COUNSEL_SUMMARY) + '</dd>' +
        '</dl>' +
      '</article>'
    );
  }

  function renderAddDocumentationView() {
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-synthetic">QUARANTINED CONTRIBUTION QUEUE</span></div>' +
        '<h1>Add Documentation (Member Queue)</h1>' +
        '<p>Verified members can propose additional public docket links or corrections. Submissions enter isolated quarantine and never alter open editions directly.</p>' +
        '<form id="caAddDocForm" novalidate>' +
          '<div class="ca-field"><label for="caAddDocCase">Target Case</label><select id="caAddDocCase" class="ca-select"><option value="CUBE-CA-001">CUBE-CA-001 (SpaceX / Starlink)</option><option value="CUBE-CA-002">CUBE-CA-002 (NVIDIA / Kistenmacher)</option></select></div>' +
          '<div class="ca-field"><label for="caAddDocTarget">Document Scope</label><select id="caAddDocTarget" class="ca-select"><option value="TILE-DOC-00">TILE-DOC-00</option><option value="TILE-DOC-01">TILE-DOC-01</option><option value="TILE-DOC-02">TILE-DOC-02</option><option value="TILE-DOC-04">TILE-DOC-04</option></select></div>' +
          '<div class="ca-field"><label for="caAddDocUrl">Public Citation URL (https only)</label><input id="caAddDocUrl" type="url" class="ca-input" value="https://www.supremecourt.gov/"></div>' +
          '<div class="ca-actions"><button type="submit" class="ca-btn ca-btn-primary">Queue Documentation Submission</button></div>' +
        '</form>' +
        '<div id="caAddDocResult" role="status" aria-live="polite"></div>' +
      '</section>'
    );
  }

  function renderAssignComputeView() {
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-public">FAM COMPUTE ACCESS SERVICE</span></div>' +
        '<h1>Assign Compute to ClassAction Research</h1>' +
        '<p>Reserve and allocate FoundUps Compute Credits through the canonical FAM ComputeAccessService wallet (atomic reserve/debit/release).</p>' +
        '<form id="caComputeForm" novalidate>' +
          '<div class="ca-field"><label for="caComputeWorkload">Workload Preset</label><select id="caComputeWorkload" class="ca-select"><option value="20">Docket Index &amp; Red Dog Verification (20 credits)</option><option value="40">Cross-Document Anchor Audit (40 credits)</option></select></div>' +
          '<div class="ca-field"><label><input id="caComputeFailSim" type="checkbox"> Simulate reservation failure (verify zero-debit rollback)</label></div>' +
          '<div class="ca-actions"><button type="submit" class="ca-btn ca-btn-primary">Reserve &amp; Assign Compute</button></div>' +
        '</form>' +
        '<div id="caComputeResult" role="status" aria-live="polite"></div>' +
      '</section>'
    );
  }

  function renderSkillsView() {
    var cards = DATA.SKILLS_PUBLIC_SUMMARIES.map(function (s) {
      return (
        '<article class="ca-card">' +
          '<div class="ca-badge-row">' +
            '<span class="ca-badge ca-badge-public">PUBLIC_APPROVED</span>' +
            '<span class="ca-badge">' + esc(s.status) + '</span>' +
          '</div>' +
          '<h2>' + esc(s.skill_id) + '</h2>' +
          '<p>' + esc(s.summary) + '</p>' +
        '</article>'
      );
    }).join('');
    return (
      '<section class="ca-card">' +
        '<h1>ClassAction Skill Contracts (Public Summaries)</h1>' +
        '<p>Approved public summaries only. Internal validators, watchlists, private storage paths, and protected source links remain excluded from this public view.</p>' +
      '</section>' +
      '<div class="ca-grid ca-grid-2">' + cards + '</div>'
    );
  }

  function renderClaimantView(caseId) {
    var defaultFixture = caseId === 'CUBE-CA-002' ? 'FIXTURE-CA-002-SYNTHETIC' : 'FIXTURE-CA-001-SYNTHETIC';
    var optionsHtml = Object.keys(DATA.SYNTHETIC_CLAIMANT_FIXTURES).map(function (k) {
      var f = DATA.SYNTHETIC_CLAIMANT_FIXTURES[k];
      return '<option value="' + esc(k) + '"' + (k === defaultFixture ? ' selected' : '') + '>' + esc(k + ' (' + f.case_id + ')') + '</option>';
    }).join('');
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-synthetic">SYNTHETIC_DEMO ONLY &middot; NO LIVE INTAKE</span></div>' +
        '<h1>Claimant Intake Walkthrough (Synthetic Demo)</h1>' +
        '<p>Live claimant intake remains disabled. Select a supplied synthetic fixture to exercise validation, idempotency, failure, and retry.</p>' +
        '<form id="caClaimantForm" novalidate>' +
          '<div class="ca-field"><label for="caClaimantFixture">Supplied Synthetic Fixture</label><select id="caClaimantFixture" class="ca-select">' + optionsHtml + '</select></div>' +
          '<div class="ca-field"><label for="caClaimantScratch">Ephemeral Demo Scratchpad (must remain empty to submit synthetic fixture)</label><input id="caClaimantScratch" type="text" class="ca-input" placeholder="Leave blank"></div>' +
          '<div class="ca-field"><label><input id="caClaimantConsent" type="checkbox"> I acknowledge this is a synthetic demo (no legal advice, no attorney-client relationship).</label></div>' +
          '<div class="ca-field"><label><input id="caClaimantFailSim" type="checkbox"> Simulate provider outage (exercise retry flow)</label></div>' +
          '<div class="ca-actions"><button type="submit" class="ca-btn ca-btn-primary">Run Synthetic Submission</button></div>' +
        '</form>' +
        '<div id="caClaimantResult" role="status" aria-live="polite"></div>' +
      '</section>'
    );
  }

  function renderProposeView() {
    var optionsHtml = Object.keys(DATA.SYNTHETIC_PROPOSAL_FIXTURES).map(function (k) {
      return '<option value="' + esc(k) + '">' + esc(k) + '</option>';
    }).join('');
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-synthetic">RED DOG ANALYSIS &middot; CA-V1 QUARANTINE</span></div>' +
        '<h1>Red Dog Case Analysis &amp; Propose Case</h1>' +
        '<p>Run Red Dog structural research analysis or submit a quarantined case proposal bound by CA-v1 quotas prior to counsel promotion.</p>' +
        '<div class="ca-actions" style="margin-bottom:0.85rem;">' +
          '<button id="caRedDogAnalyzeBtn" type="button" class="ca-btn ca-btn-secondary">Run Red Dog Analysis (CUBE-CA-001)</button>' +
          '<label><input id="caRedDogFailSim" type="checkbox"> Simulate Red Dog outage</label>' +
        '</div>' +
        '<div id="caRedDogResult" role="status" aria-live="polite"></div>' +
        '<form id="caProposeForm" novalidate>' +
          '<div class="ca-field"><label for="caPropFixture">Synthetic Proposal Fixture</label><select id="caPropFixture" class="ca-select">' + optionsHtml + '</select></div>' +
          '<div class="ca-field"><label for="caPropIdem">Idempotency Key</label><input id="caPropIdem" type="text" class="ca-input" value="demo-proposal-001"></div>' +
          '<div class="ca-field"><label><input id="caPropFailSim" type="checkbox"> Simulate provider outage (exercise retry)</label></div>' +
          '<div class="ca-actions"><button type="submit" class="ca-btn ca-btn-primary">Submit Quarantined Proposal</button></div>' +
        '</form>' +
        '<div id="caProposeResult" role="status" aria-live="polite"></div>' +
      '</section>'
    );
  }

  function renderFeedbackView() {
    var optionsHtml = DATA.FEEDBACK_ISSUE_CODES.map(function (item) {
      return '<option value="' + esc(item.code) + '">' + esc(item.label) + '</option>';
    }).join('');
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-public">SANITIZED TECHNICAL FEEDBACK ONLY</span></div>' +
        '<h1>Technical Accessibility &amp; Navigation Feedback</h1>' +
        '<p>Submit sanitized technical feedback codes only. Never enter personal, privileged, or case-specific details.</p>' +
        '<form id="caFeedbackForm" novalidate>' +
          '<div class="ca-field"><label for="caFeedbackCode">Sanitized Issue Category</label><select id="caFeedbackCode" class="ca-select">' + optionsHtml + '</select></div>' +
          '<div class="ca-field"><label for="caFeedbackCheck">Optional OPSEC Pattern Self-Check (ephemeral, never submitted)</label><input id="caFeedbackCheck" type="text" class="ca-input" placeholder="Must stay empty"></div>' +
          '<div class="ca-field"><label><input id="caFeedbackFailSim" type="checkbox"> Simulate provider outage (exercise retry)</label></div>' +
          '<div class="ca-actions"><button type="submit" class="ca-btn ca-btn-primary">Send Synthetic Technical Feedback</button></div>' +
        '</form>' +
        '<div id="caFeedbackResult" role="status" aria-live="polite"></div>' +
      '</section>'
    );
  }

  function renderAttorneyGateView(params) {
    var requestedMode = params.get('mode') === 'ZERO_TRUST_ENFORCED' ? 'ZERO_TRUST_ENFORCED' : 'POC_TRANSPARENT';
    var tamperRequested = params.has('admin') || params.has('bypass') || params.has('counsel');
    var gateState = GATE.evaluateGateViewState({
      mode: requestedMode,
      hasLiveServerGate: false,
      clientTamperRequested: tamperRequested
    });

    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row">' +
          '<span class="ca-badge ca-badge-restricted">ATTORNEY PORTAL &mdash; LEGAL TEAM</span>' +
          '<span class="ca-badge">' + esc(gateState.mode) + '</span>' +
        '</div>' +
        '<h1>Attorney Portal &mdash; Legal Team &amp; Non-Binding Endorsement</h1>' +
        '<div class="ca-alert ca-alert-info">' + esc(gateState.statusText) + '</div>' +
        '<dl class="ca-meta-dl">' +
          '<dt>Restricted Counsel Workspace</dt><dd>' + (gateState.restrictedCounselAllowed ? 'ALLOWED' : 'DENIED (Requires revocable case-scoped vetting)') + '</dd>' +
          '<dt>Interest vs Vetted Authority</dt><dd>Interest registration grants zero restricted workspace access.</dd>' +
          '<dt>Member Portal Sign-In Handoff</dt><dd>' + esc(gateState.memberPortalSignInPath) + '</dd>' +
        '</dl>' +
        '<form id="caEndorseForm" novalidate>' +
          '<h2>Non-Binding Coalition Endorsement Ballot</h2>' +
          '<p>Informational member preference only; never appoints counsel or creates representation.</p>' +
          '<div class="ca-field"><label for="caEndorseCase">Case Scope</label><select id="caEndorseCase" class="ca-select"><option value="CUBE-CA-001">CUBE-CA-001</option><option value="CUBE-CA-002">CUBE-CA-002</option></select></div>' +
          '<div class="ca-field"><label for="caEndorseCounsel">Public Counsel Candidate Label</label><input id="caEndorseCounsel" type="text" class="ca-input" value="Public Interest Coalition Fixture"></div>' +
          '<div class="ca-actions"><button type="submit" class="ca-btn ca-btn-primary">Record Non-Binding Preference</button></div>' +
        '</form>' +
        '<div id="caEndorseResult" role="status" aria-live="polite"></div>' +
        '<div class="ca-actions" style="margin-top:0.75rem;">' +
          '<a class="ca-btn ca-btn-primary" href="/member/?signin=required">Open Member Portal Gate</a>' +
          '<button id="caSimulateTamperBtn" type="button" class="ca-btn ca-btn-danger">Test Client-Flag Tamper Denial</button>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/" data-ca-route="/">Return Home</a>' +
        '</div>' +
        '<div id="caGateTamperOut" role="status" aria-live="polite"></div>' +
      '</section>'
    );
  }

  function renderNotFound(pathLabel) {
    return (
      '<section class="ca-card">' +
        '<h1>Route Not Found</h1>' +
        '<p>Unknown ClassAction route: <code>' + esc(pathLabel) + '</code></p>' +
        '<div class="ca-actions"><a class="ca-btn ca-btn-primary" href="/classaction/" data-ca-route="/">Return to ClassAction Home</a></div>' +
      '</section>'
    );
  }

  function mountApp() {
    if (typeof document === 'undefined') return;
    var root = document.getElementById('caAppRoot');
    var shell = document.getElementById('caShell');
    var largePrintBtn = document.getElementById('caLargePrintBtn');
    var backBtn = document.getElementById('caBackToMall');
    var footerBack = document.getElementById('caFooterMall');
    var statusRegion = document.getElementById('caViewStatus');
    var runner = createSyntheticAdapterRunner();
    var guestVideoConsent = false;
    var runtimeReactions = Array.isArray(global.CLASSACTION_REACTIONS) ? global.CLASSACTION_REACTIONS : [];

    var backUrl = GATE.resolveBackToMallUrl(global.location.search, global.location.origin);
    if (backBtn) backBtn.setAttribute('href', backUrl);
    if (footerBack) footerBack.setAttribute('href', backUrl);

    if (largePrintBtn && shell) {
      largePrintBtn.addEventListener('click', function () {
        var next = shell.getAttribute('data-large-print') !== 'true';
        shell.setAttribute('data-large-print', next ? 'true' : 'false');
        largePrintBtn.setAttribute('aria-pressed', next ? 'true' : 'false');
        largePrintBtn.textContent = next ? 'Large Print: On' : 'Large Print: Off';
      });
    }

    function renderCurrent() {
      var parsed = parseRoute(global.location.pathname, global.location.hash, global.location.search);
      var html = '';
      if (parsed.view === 'landing') html = renderLanding(backUrl);
      else if (parsed.view === 'case') html = renderCaseView(parsed.caseId, { mode: parsed.mode, reactions: runtimeReactions, guestConsent: guestVideoConsent });
      else if (parsed.view === 'doc') html = renderDocView(parsed.docId, parsed.caseId, { mode: parsed.mode, sectionAnchor: parsed.sectionAnchor, requestedRev: parsed.requestedRev, reactions: runtimeReactions, guestConsent: guestVideoConsent });
      else if (parsed.view === 'add-documentation') html = renderAddDocumentationView();
      else if (parsed.view === 'assign-compute') html = renderAssignComputeView();
      else if (parsed.view === 'skills') html = renderSkillsView();
      else if (parsed.view === 'claimant') html = renderClaimantView(parsed.params.get('case'));
      else if (parsed.view === 'propose') html = renderProposeView();
      else if (parsed.view === 'feedback') html = renderFeedbackView();
      else if (parsed.view === 'attorney-gate') html = renderAttorneyGateView(parsed.params);
      else html = renderNotFound(parsed.raw);

      root.innerHTML = html;
      if (statusRegion) statusRegion.textContent = 'Loaded view: ' + parsed.view;

      document.querySelectorAll('[data-ca-route]').forEach(function (el) {
        var target = el.getAttribute('data-ca-route');
        if (target === parsed.routeKey) el.setAttribute('aria-current', 'page');
        else el.removeAttribute('aria-current');
      });

      bindViewHandlers();
    }

    function bindViewHandlers() {
      var consentBox = document.getElementById('caGuestVideoConsent');
      if (consentBox) {
        consentBox.checked = guestVideoConsent;
        consentBox.addEventListener('change', function () {
          guestVideoConsent = !!consentBox.checked;
          renderCurrent();
        });
      }

      var cForm = document.getElementById('caClaimantForm');
      if (cForm) {
        cForm.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var out = document.getElementById('caClaimantResult');
          var consent = document.getElementById('caClaimantConsent').checked;
          var scratch = document.getElementById('caClaimantScratch').value.trim();
          var fixture = document.getElementById('caClaimantFixture').value;
          var failSim = document.getElementById('caClaimantFailSim').checked;
          if (!consent) {
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">Please acknowledge the non-law-firm synthetic demo notice first.</div>';
            return;
          }
          if (scratch.length > 0) {
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">Blocked: arbitrary user-entered text cannot be submitted in this demo.</div>';
            return;
          }
          var res = runner.submitFixture('claimant', fixture, 'claimant-' + fixture, failSim);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' Receipt: <strong>' + esc(res.receiptId) + '</strong></div>'
            : '<div class="ca-alert ca-alert-error" role="alert">' + esc(res.error) + '</div>';
        });
      }

      var rdBtn = document.getElementById('caRedDogAnalyzeBtn');
      if (rdBtn) {
        rdBtn.addEventListener('click', function () {
          var out = document.getElementById('caRedDogResult');
          var failSim = !!document.getElementById('caRedDogFailSim')?.checked;
          var res = runner.submitFixture('reddog_analyze', 'CUBE-CA-001', 'rd-ca001', failSim);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' ID: <strong>' + esc(res.analysisId) + '</strong></div>'
            : '<div class="ca-alert ca-alert-error" role="alert">' + esc(res.error) + '</div>';
        });
      }

      var pForm = document.getElementById('caProposeForm');
      if (pForm) {
        pForm.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var out = document.getElementById('caProposeResult');
          var fixture = document.getElementById('caPropFixture').value;
          var idem = document.getElementById('caPropIdem').value;
          var failSim = document.getElementById('caPropFailSim').checked;
          var res = runner.submitFixture('propose', fixture, idem, failSim);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' Receipt: <strong>' + esc(res.receiptId) + '</strong> (Quarantine status: CA-V1)</div>'
            : '<div class="ca-alert ca-alert-error" role="alert">' + esc(res.error) + '</div>';
        });
      }

      var addDocForm = document.getElementById('caAddDocForm');
      if (addDocForm) {
        addDocForm.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var out = document.getElementById('caAddDocResult');
          var caseId = document.getElementById('caAddDocCase').value;
          var docId = document.getElementById('caAddDocTarget').value;
          var citation = document.getElementById('caAddDocUrl').value.trim();
          if (!/^https:\/\//.test(citation)) {
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">Only verified https:// public citation URLs are accepted.</div>';
            return;
          }
          var res = runner.submitFixture('add_documentation', docId + ':' + caseId, 'doc-' + caseId + '-' + docId, false);
          out.innerHTML = '<div class="ca-alert ca-alert-ok">Queued for review in isolated quarantine (' + esc(res.receiptId) + '). Canonical open editions remain unchanged.</div>';
        });
      }

      var compForm = document.getElementById('caComputeForm');
      if (compForm) {
        compForm.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var out = document.getElementById('caComputeResult');
          var amount = document.getElementById('caComputeWorkload').value;
          var failSim = document.getElementById('caComputeFailSim').checked;
          var res = runner.submitFixture('assign_compute', amount, 'comp-' + Date.now(), failSim);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' Receipt: <strong>' + esc(res.receiptId) + '</strong></div>'
            : '<div class="ca-alert ca-alert-error" role="alert">' + esc(res.error) + '</div>';
        });
      }

      var endForm = document.getElementById('caEndorseForm');
      if (endForm) {
        endForm.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var out = document.getElementById('caEndorseResult');
          var caseId = document.getElementById('caEndorseCase').value;
          var counselLabel = document.getElementById('caEndorseCounsel').value;
          var res = runner.submitFixture('attorney_endorse', { caseId: caseId, counselLabel: counselLabel }, 'actor-local', false);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + '</div>'
            : '<div class="ca-alert ca-alert-error" role="alert">' + esc(res.error) + '</div>';
        });
      }

      var fForm = document.getElementById('caFeedbackForm');
      if (fForm) {
        fForm.addEventListener('submit', function (ev) {
          ev.preventDefault();
          var out = document.getElementById('caFeedbackResult');
          var code = document.getElementById('caFeedbackCode').value;
          var check = document.getElementById('caFeedbackCheck').value.trim();
          var failSim = document.getElementById('caFeedbackFailSim').checked;
          if (GATE.hasSupplementalSensitivePattern(check)) {
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">OPSEC warning triggered: unexpected privileged/sensitive pattern detected. Flow halted.</div>';
            return;
          }
          if (check.length > 0) {
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">Blocked: arbitrary free-form feedback text is not transmitted. Clear the scratchpad to send the sanitized issue code.</div>';
            return;
          }
          var res = runner.submitFixture('feedback', code, 'fb-' + code, failSim);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' Receipt: <strong>' + esc(res.receiptId) + '</strong></div>'
            : '<div class="ca-alert ca-alert-error" role="alert">' + esc(res.error) + '</div>';
        });
      }

      var tamperBtn = document.getElementById('caSimulateTamperBtn');
      if (tamperBtn) {
        tamperBtn.addEventListener('click', function () {
          var out = document.getElementById('caGateTamperOut');
          var tampered = GATE.evaluateGateViewState({
            mode: 'POC_TRANSPARENT',
            hasLiveServerGate: false,
            clientTamperRequested: true
          });
          out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">' + esc(tampered.statusText) + '</div>';
        });
      }
    }

    document.addEventListener('click', function (ev) {
      var link = ev.target && ev.target.closest ? ev.target.closest('a[data-ca-route]') : null;
      if (!link || ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey) return;
      ev.preventDefault();
      var nextRoute = link.getAttribute('data-ca-route');
      var targetUrl = '/classaction' + (nextRoute === '/' ? '/' : nextRoute);
      if (global.history && global.history.pushState) {
        global.history.pushState({}, '', targetUrl);
      }
      renderCurrent();
      global.scrollTo(0, 0);
    });

    global.addEventListener('popstate', renderCurrent);
    global.addEventListener('hashchange', renderCurrent);
    renderCurrent();
  }

  global.CLASSACTION_APP = {
    parseRoute: parseRoute,
    buildReactHandoffUrl: buildReactHandoffUrl,
    filterScopedReactions: filterScopedReactions,
    createSyntheticAdapterRunner: createSyntheticAdapterRunner,
    renderLanding: renderLanding,
    renderCaseView: renderCaseView,
    renderDocView: renderDocView,
    renderAddDocumentationView: renderAddDocumentationView,
    renderAssignComputeView: renderAssignComputeView,
    renderSkillsView: renderSkillsView,
    renderClaimantView: renderClaimantView,
    renderProposeView: renderProposeView,
    renderFeedbackView: renderFeedbackView,
    renderAttorneyGateView: renderAttorneyGateView
  };

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', mountApp);
    } else {
      mountApp();
    }
  }
})(typeof window !== 'undefined' ? window : globalThis);
