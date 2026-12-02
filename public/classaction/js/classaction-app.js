(function (global) {
  'use strict';

  var DATA = global.CLASSACTION_DATA;
  var GATE = global.CLASSACTION_GATE;

  function esc(str) {
    return String(str == null ? '' : str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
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
    if (clean === '/feedback') return { view: 'feedback', params: params, routeKey: '/feedback' };
    if (clean === '/attorney-gate') return { view: 'attorney-gate', params: params, routeKey: '/attorney-gate' };

    var caseMatch = clean.match(/^\/case\/(CUBE-CA-00[12])$/);
    if (caseMatch) {
      return { view: 'case', caseId: caseMatch[1], params: params, routeKey: '/case/' + caseMatch[1] };
    }

    var docMatch = clean.match(/^\/doc\/(TILE-DOC-0[0-5])$/);
    if (docMatch) {
      return {
        view: 'doc',
        docId: docMatch[1],
        caseId: params.get('case') || null,
        params: params,
        routeKey: '/doc/' + docMatch[1]
      };
    }

    return { view: 'not-found', raw: clean, params: params, routeKey: clean };
  }

  function createSyntheticAdapterRunner() {
    var cache = {};
    var counter = 0;
    return {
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
          message: 'SYNTHETIC_DEMO confirmed locally (no network transmission, no storage persistence).'
        };
      }
    };
  }

  function renderLanding(backUrl) {
    var c1 = DATA.CASES['CUBE-CA-001'];
    var c2 = DATA.CASES['CUBE-CA-002'];
    return (
      '<section class="ca-card">' +
        '<div class="ca-badge-row">' +
          '<span class="ca-badge ca-badge-public">PUBLIC_APPROVED</span>' +
          '<span class="ca-badge ca-badge-synthetic">STAGE 1 POC &middot; SYNTHETIC DEMO</span>' +
        '</div>' +
        '<h1>ClassAction FoundUp</h1>' +
        '<p>Unified public legal research, accessible claimant walkthrough, quarantined case proposals, and separated counsel workspaces inside p.fMALL.</p>' +
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-primary" href="/classaction/doc/TILE-DOC-00" data-ca-route="/doc/TILE-DOC-00">START HERE &middot; TILE-DOC-00</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/propose" data-ca-route="/propose">Propose a Case (TILE-PLUS-PROPOSE)</a>' +
        '</div>' +
      '</section>' +
      '<div class="ca-grid ca-grid-2">' +
        renderCasePreviewCard(c1) +
        renderCasePreviewCard(c2) +
      '</div>' +
      '<section class="ca-card">' +
        '<h2>Workspaces &amp; Governance</h2>' +
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/claimant" data-ca-route="/claimant">Claimant Demo</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/attorney-gate" data-ca-route="/attorney-gate">Attorney Gate</a>' +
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
        '</div>' +
      '</article>'
    );
  }

  function renderCaseView(caseId) {
    var c = DATA.CASES[caseId];
    if (!c) return renderNotFound('/case/' + caseId);
    var responsesHtml = c.party_responses.map(function (r) {
      return '<li><strong>' + esc(r.party) + '</strong> (' + esc(r.date) + ' &middot; ' + esc(r.evidence_type) + '): ' + esc(r.statement) + '</li>';
    }).join('');
    var docsHtml = c.doc_ids.map(function (docId) {
      var d = DATA.DOCUMENTS[docId];
      var isRestricted = d.visibility_class === 'RESTRICTED_COUNSEL';
      return (
        '<article class="ca-card">' +
          '<div class="ca-badge-row">' +
            '<span class="ca-badge">' + esc(docId) + '</span>' +
            '<span class="ca-badge ' + (isRestricted ? 'ca-badge-restricted' : 'ca-badge-public') + '">' + esc(d.visibility_class) + '</span>' +
          '</div>' +
          '<h3>' + esc(d.title) + '</h3>' +
          '<p>' + esc(isRestricted ? d.synthetic_sample : (d.case_excerpts ? d.case_excerpts[caseId] : d.excerpt)) + '</p>' +
          '<div class="ca-actions">' +
            '<a class="ca-btn ca-btn-primary" href="/classaction/doc/' + esc(docId) + '?case=' + esc(caseId) + '" data-ca-route="/doc/' + esc(docId) + '?case=' + esc(caseId) + '">' +
              (isRestricted ? 'View Preview &amp; Gate Flow' : 'Read ' + esc(docId)) +
            '</a>' +
          '</div>' +
        '</article>'
      );
    }).join('');

    return (
      '<section class="ca-card">' +
        '<div class="ca-actions"><a class="ca-btn" href="/classaction/" data-ca-route="/">&larr; Back to ClassAction Home</a></div>' +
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
        '<div class="ca-actions">' +
          '<a class="ca-btn ca-btn-primary" href="/classaction/claimant?case=' + esc(c.cube_id) + '" data-ca-route="/claimant?case=' + esc(c.cube_id) + '">Claimant Entry (Synthetic Demo)</a>' +
          '<a class="ca-btn ca-btn-secondary" href="/classaction/attorney-gate?case=' + esc(c.cube_id) + '" data-ca-route="/attorney-gate?case=' + esc(c.cube_id) + '">Attorney Entry (Gate Walkthrough)</a>' +
        '</div>' +
      '</section>' +
      '<h2>Case-Scoped Documents (' + esc(c.cube_id) + ')</h2>' +
      '<div class="ca-grid ca-grid-2">' + docsHtml + '</div>'
    );
  }

  function renderDocView(docId, caseId) {
    var d = DATA.DOCUMENTS[docId];
    if (!d) return renderNotFound('/doc/' + docId);
    var activeCase = caseId && DATA.CASES[caseId] ? caseId : 'CUBE-CA-001';
    var isRestricted = d.visibility_class === 'RESTRICTED_COUNSEL';
    var bodyText = isRestricted
      ? d.synthetic_sample
      : (d.case_excerpts ? (d.case_excerpts[activeCase] || d.case_excerpts['CUBE-CA-001']) : d.excerpt);
    var backHref = docId === 'TILE-DOC-00' ? '/classaction/' : ('/classaction/case/' + activeCase);
    var backRoute = docId === 'TILE-DOC-00' ? '/' : ('/case/' + activeCase);

    return (
      '<article class="ca-card">' +
        '<div class="ca-actions"><a class="ca-btn" href="' + esc(backHref) + '" data-ca-route="' + esc(backRoute) + '">&larr; Return</a></div>' +
        '<div class="ca-badge-row" style="margin-top:0.75rem;">' +
          '<span class="ca-badge">' + esc(d.doc_id) + '</span>' +
          '<span class="ca-badge ' + (isRestricted ? 'ca-badge-restricted' : 'ca-badge-public') + '">' + esc(d.visibility_class) + '</span>' +
          '<span class="ca-badge">' + esc(d.engineering_state) + '</span>' +
          '<span class="ca-badge">' + esc(d.evidence_type) + '</span>' +
        '</div>' +
        '<h1>' + esc(d.title) + '</h1>' +
        (isRestricted ? '<div class="ca-alert ca-alert-info"><strong>Restricted Counsel Asset:</strong> Full content is withheld from Stage 1 public bundles. Only a labelled synthetic preview is shown below.</div>' : '') +
        '<p>' + esc(bodyText) + '</p>' +
        '<dl class="ca-meta-dl">' +
          '<dt>Source</dt><dd>' + esc(d.source) + '</dd>' +
          '<dt>Publication / Anchor Date</dt><dd>' + esc(d.date) + '</dd>' +
          '<dt>Observed At</dt><dd>' + esc(d.observed_at) + '</dd>' +
          '<dt>Legal Procedure</dt><dd>' + esc(d.legal_procedure_status) + '</dd>' +
          '<dt>Uncertainty / Coverage</dt><dd>' + esc(d.uncertainty) + '</dd>' +
        '</dl>' +
        '<div class="ca-actions">' +
          (isRestricted ? '<a class="ca-btn ca-btn-primary" href="/classaction/attorney-gate?case=' + esc(activeCase) + '" data-ca-route="/attorney-gate?case=' + esc(activeCase) + '">Request Counsel Access</a>' : '') +
          '<a class="ca-btn ca-btn-secondary" href="' + esc(backHref) + '" data-ca-route="' + esc(backRoute) + '">Back</a>' +
        '</div>' +
      '</article>'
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
        '<p>Stage 1 disables live claimant intake and file attachments. Select a supplied synthetic fixture to test validation, idempotency, failure, and retry. Any typed scratchpad text stays strictly in-memory and cannot be transmitted or persisted.</p>' +
        '<form id="caClaimantForm" novalidate>' +
          '<div class="ca-field">' +
            '<label for="caClaimantFixture">Supplied Synthetic Fixture</label>' +
            '<select id="caClaimantFixture" class="ca-select">' + optionsHtml + '</select>' +
          '</div>' +
          '<div class="ca-field">' +
            '<label for="caClaimantScratch">Ephemeral Demo Scratchpad (must remain empty to submit synthetic fixture)</label>' +
            '<input id="caClaimantScratch" type="text" class="ca-input" placeholder="Leave blank for synthetic fixture submission">' +
          '</div>' +
          '<div class="ca-field">' +
            '<label><input id="caClaimantConsent" type="checkbox"> I acknowledge this is a synthetic demo (no legal advice, no attorney-client relationship).</label>' +
          '</div>' +
          '<div class="ca-field">' +
            '<label><input id="caClaimantFailSim" type="checkbox"> Simulate provider outage (exercise retry flow)</label>' +
          '</div>' +
          '<div class="ca-actions">' +
            '<button type="submit" class="ca-btn ca-btn-primary">Run Synthetic Submission</button>' +
          '</div>' +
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
        '<div class="ca-badge-row"><span class="ca-badge ca-badge-synthetic">TILE-PLUS-PROPOSE &middot; QUARANTINED FLOW</span></div>' +
        '<h1>Case Proposal Walkthrough (Synthetic Demo)</h1>' +
        '<p>Proposals enter private quarantine and require two independent evidenced assessments plus designated counsel approval bound to the content hash before promotion.</p>' +
        '<form id="caProposeForm" novalidate>' +
          '<div class="ca-field">' +
            '<label for="caPropFixture">Synthetic Proposal Fixture</label>' +
            '<select id="caPropFixture" class="ca-select">' + optionsHtml + '</select>' +
          '</div>' +
          '<div class="ca-field">' +
            '<label for="caPropIdem">Idempotency Key</label>' +
            '<input id="caPropIdem" type="text" class="ca-input" value="demo-proposal-001">' +
          '</div>' +
          '<div class="ca-field">' +
            '<label><input id="caPropFailSim" type="checkbox"> Simulate provider outage (exercise retry)</label>' +
          '</div>' +
          '<div class="ca-actions">' +
            '<button type="submit" class="ca-btn ca-btn-primary">Submit Synthetic Proposal</button>' +
          '</div>' +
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
          '<div class="ca-field">' +
            '<label for="caFeedbackCode">Sanitized Issue Category</label>' +
            '<select id="caFeedbackCode" class="ca-select">' + optionsHtml + '</select>' +
          '</div>' +
          '<div class="ca-field">' +
            '<label for="caFeedbackCheck">Optional OPSEC Pattern Self-Check (ephemeral, never submitted)</label>' +
            '<input id="caFeedbackCheck" type="text" class="ca-input" placeholder="Must stay empty to run synthetic receipt">' +
          '</div>' +
          '<div class="ca-field">' +
            '<label><input id="caFeedbackFailSim" type="checkbox"> Simulate provider outage (exercise retry)</label>' +
          '</div>' +
          '<div class="ca-actions">' +
            '<button type="submit" class="ca-btn ca-btn-primary">Send Synthetic Technical Feedback</button>' +
          '</div>' +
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
          '<span class="ca-badge ca-badge-restricted">' + esc(gateState.mode) + '</span>' +
          (gateState.simulated ? '<span class="ca-badge ca-badge-synthetic">SIMULATED DECISION</span>' : '') +
        '</div>' +
        '<h1>Attorney Entry &amp; foundups.com Gate Adapter</h1>' +
        '<div class="ca-alert ca-alert-info">' + esc(gateState.statusText) + '</div>' +
        '<dl class="ca-meta-dl">' +
          '<dt>Restricted Counsel Access</dt><dd>' + (gateState.restrictedCounselAllowed ? 'ALLOWED' : 'DENIED (Fail-Closed)') + '</dd>' +
          '<dt>Live Claimant Intake</dt><dd>DISABLED IN STAGE 1</dd>' +
          '<dt>Member Portal Sign-In Handoff</dt><dd>' + esc(gateState.memberPortalSignInPath) + '</dd>' +
        '</dl>' +
        '<div class="ca-actions">' +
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
      else if (parsed.view === 'case') html = renderCaseView(parsed.caseId);
      else if (parsed.view === 'doc') html = renderDocView(parsed.docId, parsed.caseId);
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
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">Blocked: arbitrary user-entered text cannot be submitted or persisted in Stage 1. Clear the scratchpad to run the supplied synthetic fixture.</div>';
            return;
          }
          var res = runner.submitFixture('claimant', fixture, 'claimant-' + fixture, failSim);
          out.innerHTML = res.ok
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' Receipt: <strong>' + esc(res.receiptId) + '</strong></div>'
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
            ? '<div class="ca-alert ca-alert-ok">' + esc(res.message) + ' Receipt: <strong>' + esc(res.receiptId) + '</strong> (Quarantine status: SYNTHETIC_DEMO)</div>'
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
            out.innerHTML = '<div class="ca-alert ca-alert-error" role="alert">Blocked: arbitrary free-form feedback text is not transmitted in Stage 1. Clear the scratchpad to send the sanitized issue code.</div>';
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
    createSyntheticAdapterRunner: createSyntheticAdapterRunner,
    renderLanding: renderLanding,
    renderCaseView: renderCaseView,
    renderDocView: renderDocView,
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

