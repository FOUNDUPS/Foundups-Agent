(function (global) {
  'use strict';

  var SCORE_CATALOG_URL = '/member/discovery/foundup-scores.json';
  var VALID_STATUSES = { assessed: true, unreviewed: true, stale: true, unknown: true };

  var scoreRecordsById = Object.create(null);
  var scoreReferenceDate = null;
  var catalogLoaded = false;
  var catalogAvailable = false;
  var activeLoadPromise = null;
  var mountedTargets = [];

  function esc(val) {
    return String(val == null ? '' : val)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function parseIsoDayMs(raw) {
    if (typeof raw !== 'string' || !raw.trim()) return NaN;
    var parsed = Date.parse(raw.trim().slice(0, 10) + 'T00:00:00Z');
    return Number.isFinite(parsed) ? parsed : NaN;
  }

  function resolveEffectiveStatus(record, referenceDate) {
    if (!record || typeof record !== 'object') return 'unknown';
    var st = record.status;
    if (!VALID_STATUSES[st]) return 'unknown';
    if (st === 'assessed' && referenceDate) {
      var refMs = parseIsoDayMs(referenceDate);
      var asOfMs = parseIsoDayMs(record.as_of);
      var ttlDays = typeof record.ttl_days === 'number' && Number.isFinite(record.ttl_days) && record.ttl_days >= 0
        ? record.ttl_days
        : 30;
      if (!Number.isFinite(refMs) || !Number.isFinite(asOfMs)) return 'stale';
      if (((refMs - asOfMs) / 86400000) > ttlDays) return 'stale';
    }
    return st;
  }

  function displayStatusLabel(status, assessedInputs) {
    if (status === 'assessed') {
      var total = assessedInputs && typeof assessedInputs === 'object' ? assessedInputs.total : null;
      if (typeof total === 'number' && Number.isFinite(total)) {
        return 'Assessed (' + total + ')';
      }
      return 'Assessed';
    }
    if (status === 'unreviewed') return 'Unreviewed';
    if (status === 'stale') return 'Stale';
    if (status === 'unrated') return 'Unrated';
    if (status === 'unavailable') return 'Unavailable';
    return 'Unknown';
  }

  function blankScoreRecord(foundupId, status) {
    return {
      foundup_id: typeof foundupId === 'string' ? foundupId : '',
      parent_id: null,
      eligibility: null,
      wsp15_mps: null,
      rubric_version: null,
      scope_rubric: null,
      assessed_inputs: null,
      cabr_score: null,
      f_stage: null,
      reviewer: null,
      as_of: null,
      ttl_days: 30,
      status: status,
      display_status: displayStatusLabel(status, null),
      evidence_scope: 'public_safe',
      aliases: [],
      advisory_only: true,
      grants_promotion: false,
      grants_token_or_access: false
    };
  }

  function refreshMountedTargets(referenceDate) {
    for (var i = 0; i < mountedTargets.length; i++) {
      var target = mountedTargets[i];
      if (!target || !target.badge) continue;
      renderBadge(target.badge, target.foundupId, referenceDate || target.referenceDate);
    }
  }

  function setScores(payload, options) {
    scoreRecordsById = Object.create(null);
    scoreReferenceDate = (options && options.referenceDate) || (payload && typeof payload.as_of === 'string' && payload.as_of) || null;
    if (!payload || typeof payload !== 'object') {
      catalogLoaded = true;
      catalogAvailable = false;
      refreshMountedTargets();
      return false;
    }
    var rawList = Array.isArray(payload.records)
      ? payload.records
      : (payload.scores && typeof payload.scores === 'object' ? Object.values(payload.scores) : null);
    if (!Array.isArray(rawList)) {
      catalogLoaded = true;
      catalogAvailable = false;
      refreshMountedTargets();
      return false;
    }

    for (var i = 0; i < rawList.length; i++) {
      var rec = rawList[i];
      if (!rec || typeof rec !== 'object' || typeof rec.foundup_id !== 'string' || !rec.foundup_id.trim()) continue;
      if (rec.eligibility === 'private_hold' || rec.eligibility === 'registry_only' || rec.evidence_scope !== 'public_safe') continue;
      var st = rec.status;
      if (!VALID_STATUSES[st]) continue;
      var safeInputs = (st === 'assessed' || st === 'stale') && rec.assessed_inputs && typeof rec.assessed_inputs === 'object'
        ? Object.assign({}, rec.assessed_inputs)
        : null;
      if ((st === 'unreviewed' || st === 'unknown') && rec.assessed_inputs != null) continue;

      var normalized = {
        foundup_id: rec.foundup_id,
        parent_id: typeof rec.parent_id === 'string' ? rec.parent_id : null,
        eligibility: rec.eligibility || 'member_catalog',
        wsp15_mps: typeof rec.wsp15_mps === 'number' && Number.isFinite(rec.wsp15_mps) ? rec.wsp15_mps : null,
        rubric_version: typeof rec.rubric_version === 'string' ? rec.rubric_version : null,
        scope_rubric: rec.scope_rubric && typeof rec.scope_rubric === 'object' ? Object.assign({}, rec.scope_rubric) : null,
        assessed_inputs: safeInputs,
        cabr_score: typeof rec.cabr_score === 'number' && Number.isFinite(rec.cabr_score) ? rec.cabr_score : null,
        f_stage: typeof rec.f_stage === 'string' ? rec.f_stage : null,
        reviewer: typeof rec.reviewer === 'string' ? rec.reviewer : null,
        as_of: typeof rec.as_of === 'string' ? rec.as_of : null,
        ttl_days: typeof rec.ttl_days === 'number' && Number.isFinite(rec.ttl_days) ? rec.ttl_days : 30,
        status: st,
        evidence_scope: 'public_safe',
        aliases: Array.isArray(rec.aliases) ? rec.aliases.slice() : [],
        advisory_only: true,
        grants_promotion: false,
        grants_token_or_access: false
      };
      scoreRecordsById[rec.foundup_id] = normalized;
      for (var j = 0; j < normalized.aliases.length; j++) {
        var alias = normalized.aliases[j];
        if (typeof alias === 'string' && alias && !scoreRecordsById[alias]) {
          scoreRecordsById[alias] = normalized;
        }
      }
    }

    catalogLoaded = true;
    catalogAvailable = true;
    refreshMountedTargets(scoreReferenceDate);
    return true;
  }

  function markUnavailable() {
    scoreRecordsById = Object.create(null);
    catalogLoaded = true;
    catalogAvailable = false;
    refreshMountedTargets();
  }

  function getScore(foundupId, referenceDate) {
    var fid = typeof foundupId === 'string' ? foundupId.trim() : '';
    if (!catalogLoaded || !catalogAvailable) return blankScoreRecord(fid, 'unavailable');
    if (!fid || !scoreRecordsById[fid]) return blankScoreRecord(fid, 'unrated');
    var rec = scoreRecordsById[fid];
    var effStatus = resolveEffectiveStatus(rec, referenceDate || scoreReferenceDate);
    return Object.assign({}, rec, {
      status: effStatus,
      display_status: displayStatusLabel(effStatus, rec.assessed_inputs),
      advisory_only: true,
      grants_promotion: false,
      grants_token_or_access: false
    });
  }

  function formatBadgeHtml(foundupId, referenceDate) {
    var score = getScore(foundupId, referenceDate);
    var st = score.status;
    var scopeText = (st === 'assessed' && score.assessed_inputs && typeof score.assessed_inputs.total === 'number')
      ? String(score.assessed_inputs.total)
      : score.display_status;
    var mpsText = typeof score.wsp15_mps === 'number' ? String(score.wsp15_mps) : '\u2014';
    var cabrText = typeof score.cabr_score === 'number' ? String(score.cabr_score) : '\u2014';
    var stageText = score.f_stage || '\u2014';

    return '<span class="deck-score-label">Scope Overlay</span>' +
      '<span class="deck-score-status deck-score-' + esc(st) + '">' + esc(score.display_status) + '</span>' +
      '<span class="deck-score-metrics">' +
        '<span><b>WSP15 MPS</b> ' + esc(mpsText) + '</span>' +
        '<span><b>Scope Draft</b> ' + esc(scopeText) + '</span>' +
        '<span><b>CABR</b> ' + esc(cabrText) + '</span>' +
        '<span><b>F-Stage</b> ' + esc(stageText) + '</span>' +
      '</span>';
  }

  function renderBadge(badge, foundupId, referenceDate) {
    if (!badge) return;
    var score = getScore(foundupId, referenceDate);
    if (typeof badge.setAttribute === 'function') {
      badge.setAttribute('data-score-foundup-id', score.foundup_id || '');
      badge.setAttribute('data-score-status', score.status);
      badge.setAttribute('data-score-advisory', 'true');
    }
    badge.hidden = false;
    badge.innerHTML = formatBadgeHtml(foundupId, referenceDate);
  }

  function loadScores(options) {
    var fetcher = (options && typeof options.fetcher === 'function')
      ? options.fetcher
      : (typeof fetch === 'function' ? fetch : null);
    if (!fetcher) {
      markUnavailable();
      return Promise.resolve(false);
    }
    var force = options && options.force === true;
    if (activeLoadPromise && !force) return activeLoadPromise;
    activeLoadPromise = Promise.resolve().then(function () {
      return fetcher(SCORE_CATALOG_URL, { credentials: 'omit', cache: 'no-cache' });
    }).then(function (resp) {
      if (!resp || !resp.ok) {
        markUnavailable();
        return false;
      }
      return resp.json();
    }).then(function (payload) {
      if (!payload) {
        markUnavailable();
        return false;
      }
      return setScores(payload, options);
    }).catch(function () {
      markUnavailable();
      return false;
    });
    return activeLoadPromise;
  }

  function mount(options) {
    var opts = options && typeof options === 'object' ? options : {};
    var doc = opts.document || (typeof document !== 'undefined' ? document : null);
    var container = opts.container || null;
    var main = opts.main || (doc && typeof doc.querySelector === 'function' ? doc.querySelector('main[data-foundup-id]') : null);
    var foundupId = (typeof opts.foundupId === 'string' && opts.foundupId.trim())
      ? opts.foundupId.trim()
      : ((main && typeof main.getAttribute === 'function' && main.getAttribute('data-foundup-id')) || '');

    var badge = null;
    if (container && typeof container.querySelector === 'function') {
      badge = container.querySelector('[data-deck-score-slot]');
    }
    if (!badge && container && doc && typeof doc.createElement === 'function') {
      badge = doc.createElement('div');
      badge.className = 'deck-score-badge';
      badge.setAttribute('data-deck-score-slot', '');
      badge.setAttribute('role', 'status');
      badge.setAttribute('aria-live', 'polite');
      if (opts.insertBefore && typeof container.insertBefore === 'function' && opts.insertBefore.parentNode === container) {
        container.insertBefore(badge, opts.insertBefore);
      } else if (typeof container.appendChild === 'function') {
        container.appendChild(badge);
      }
    }

    if (badge) {
      mountedTargets.push({
        badge: badge,
        foundupId: foundupId,
        referenceDate: opts.referenceDate || null
      });
      renderBadge(badge, foundupId, opts.referenceDate || null);
    }

    if (opts.autoload !== false) {
      loadScores({ fetcher: opts.fetcher, force: opts.force === true, referenceDate: opts.referenceDate });
    }
    return badge;
  }

  global.foundupDeckScore = {
    SCORE_CATALOG_URL: SCORE_CATALOG_URL,
    setScores: setScores,
    markUnavailable: markUnavailable,
    getScore: getScore,
    formatBadgeHtml: formatBadgeHtml,
    loadScores: loadScores,
    mount: mount
  };
})(typeof window !== 'undefined' ? window : globalThis);
