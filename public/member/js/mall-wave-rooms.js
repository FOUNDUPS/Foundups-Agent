/** Scoped WAVE room reader. The live room service has no admitted binding yet. */
(function () {
  'use strict';

  var MAX_GRANT_MS = 5 * 60 * 1000;
  var localAdapter = null;
  var boundContext = null;
  var generation = 0;
  var controller = null;
  var sourceUnsubscribe = null;
  var expiryTimer = null;
  var listeners = new Set();
  var scopedDrafts = new Map();
  var current = { status: 'unavailable', context: null };
  var unavailable = 'WAVE rooms are unavailable on this build.';

  function draftKeyFor(context) {
    if (!context) return '';
    return [context.foundupId, context.tileId, context.level, context.sourceRevision || ''].join('::');
  }

  function ownRecord(value, keys) {
    if (!value || typeof value !== 'object' || Array.isArray(value) || Object.getOwnPropertySymbols(value).length) return false;
    var proto = Object.getPrototypeOf(value);
    if (proto !== null && Object.getPrototypeOf(proto) !== null) return false;
    return Object.getOwnPropertyNames(value).every(function (key) {
      var descriptor = Object.getOwnPropertyDescriptor(value, key);
      return keys.includes(key) && descriptor && 'value' in descriptor;
    });
  }

  function normalizeContext(input) {
    if (!ownRecord(input, ['foundupId', 'tileId', 'level', 'sourceRevision'])) return null;
    if (typeof input.foundupId !== 'string' || !/^[a-z0-9][a-z0-9_-]{0,63}$/.test(input.foundupId) ||
        ['constructor', 'prototype', '__proto__'].includes(input.foundupId) ||
        typeof input.tileId !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9:._/-]{0,159}$/.test(input.tileId) ||
        input.tileId.includes('//') || input.tileId.split('/').includes('..') ||
        !Number.isSafeInteger(input.level) || input.level < 0 || input.level > 64 ||
        (input.sourceRevision !== undefined && (typeof input.sourceRevision !== 'string' ||
          !/^[a-f0-9]{40}$/.test(input.sourceRevision)))) return null;
    var context = { foundupId: input.foundupId, tileId: input.tileId, level: input.level };
    if (input.sourceRevision !== undefined) context.sourceRevision = input.sourceRevision;
    return Object.freeze(context);
  }

  function sameContext(left, right) {
    return !!left && !!right && left.foundupId === right.foundupId && left.tileId === right.tileId &&
      left.level === right.level && left.sourceRevision === right.sourceRevision;
  }

  function snapshot(value) {
    return JSON.parse(JSON.stringify(value));
  }

  function emit(status, room, meta) {
    current = { status: status, context: boundContext };
    if (room) current.room = room;
    if (meta && meta.membershipStatus) current.membershipStatus = meta.membershipStatus;
    for (var listener of listeners) {
      try { listener(snapshot(current)); } catch (_) { /* One reader cannot block another. */ }
    }
    return snapshot(current);
  }

  function invalidate(status, meta) {
    generation++;
    controller?.abort();
    controller = null;
    clearTimeout(expiryTimer);
    expiryTimer = null;
    if (status === 'revoked' || status === 'membership_required') {
      scopedDrafts.clear();
    }
    var unsubscribe = sourceUnsubscribe;
    sourceUnsubscribe = null;
    if (unsubscribe) {
      try { unsubscribe(); } catch (_) { /* The generation also rejects late events. */ }
    }
    return emit(status, null, meta);
  }

  function grantFor(context) {
    if (!context || !localAdapter) return null;
    try {
      var grant = localAdapter.getAvailability(context);
      if (!ownRecord(grant, ['available', 'policyRevision', 'expiresAt', 'membershipRequired', 'membershipStatus', 'canWrite'])) return null;
      if (grant.membershipRequired === true) {
        return {
          available: false,
          membershipRequired: true,
          membershipStatus: typeof grant.membershipStatus === 'string' ? grant.membershipStatus : 'guest'
        };
      }
      if (grant.available !== true ||
          typeof grant.policyRevision !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(grant.policyRevision) ||
          !Number.isFinite(grant.expiresAt) || grant.expiresAt <= Date.now() ||
          grant.expiresAt > Date.now() + MAX_GRANT_MS) return null;
      return {
        available: true,
        policyRevision: grant.policyRevision,
        expiresAt: grant.expiresAt,
        canWrite: grant.canWrite === true
      };
    } catch (_) { return null; }
  }

  function getAvailability(input) {
    var context = normalizeContext(input);
    var grant = grantFor(context);
    if (!grant) return { available: false, reason: unavailable };
    if (grant.membershipRequired) {
      return {
        available: false,
        membershipRequired: true,
        membershipStatus: grant.membershipStatus,
        reason: 'Join to read comments, watch member replies and leave feedback.'
      };
    }
    return { available: true, reason: '' };
  }

  function projectRoom(payload, context, grant) {
    if (!ownRecord(payload, ['status', 'context', 'policyRevision', 'expiresAt', 'room']) || payload.status !== 'ready' ||
        !sameContext(normalizeContext(payload.context), context) || payload.policyRevision !== grant.policyRevision ||
        payload.expiresAt !== grant.expiresAt || !ownRecord(payload.room, ['id', 'title', 'messages', 'canWrite'])) return null;
    var room = payload.room;
    if (typeof room.id !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(room.id) ||
        typeof room.title !== 'string' || !room.title.trim() || room.title.length > 120 ||
        !Array.isArray(room.messages) || room.messages.length > 40) return null;
    var messages = [];
    var ids = new Set();
    var textSize = 0;
    for (var message of room.messages) {
      if (!ownRecord(message, ['id', 'text', 'author']) || typeof message.id !== 'string' ||
          !/^[A-Za-z0-9_-]{1,80}$/.test(message.id) || ids.has(message.id) ||
          typeof message.text !== 'string' || message.text.length > 4000 ||
          typeof message.author !== 'string' || message.author.length > 120) return null;
      ids.add(message.id);
      textSize += message.text.length;
      if (textSize > 20000) return null;
      messages.push({ id: message.id, text: message.text, author: message.author });
    }
    var projected = { id: room.id, title: room.title, messages: messages };
    if (room.canWrite === true || grant.canWrite === true) projected.canWrite = true;
    return projected;
  }

  function syncContext(input) {
    var next = normalizeContext(input);
    if (sameContext(next, boundContext)) return false;
    invalidate('context-changed');
    boundContext = next;
    current = { status: 'unavailable', context: boundContext };
    return true;
  }

  async function open(input) {
    var next = normalizeContext(input);
    if (!next) { invalidate('denied'); boundContext = null; return emit('denied'); }
    invalidate('loading');
    boundContext = next;
    var grant = grantFor(next);
    if (!grant) return emit(localAdapter ? 'denied' : 'unavailable');
    if (grant.membershipRequired) {
      return emit('membership_required', null, { membershipStatus: grant.membershipStatus });
    }
    var adapter = localAdapter;
    var requestGeneration = generation;
    controller = new AbortController();
    try {
      var unsubscribe = adapter.subscribe(next, function (event) {
        if (requestGeneration !== generation) return;
        if (!ownRecord(event, ['status', 'context']) || event.status !== 'revoked' ||
            !sameContext(normalizeContext(event.context), next)) return;
        invalidate('revoked');
      });
      if (typeof unsubscribe !== 'function') { invalidate('denied'); return snapshot(current); }
      if (requestGeneration !== generation) { unsubscribe(); return { status: 'stale', context: null }; }
      sourceUnsubscribe = unsubscribe;
      var payload = await adapter.readRoom(next, { signal: controller.signal });
      if (requestGeneration !== generation || adapter !== localAdapter || !sameContext(next, boundContext)) return { status: 'stale', context: null };
      if (payload && payload.status === 'membership_required') {
        return invalidate('membership_required', { membershipStatus: payload.membershipStatus || 'guest' });
      }
      var latest = grantFor(next);
      if (!latest || !latest.available || latest.policyRevision !== grant.policyRevision || latest.expiresAt !== grant.expiresAt) return invalidate('denied');
      var room = projectRoom(payload, next, latest);
      if (!room) return invalidate('denied');
      expiryTimer = setTimeout(function () {
        if (requestGeneration === generation) invalidate('revoked');
      }, latest.expiresAt - Date.now());
      return emit('ready', room);
    } catch (_) {
      if (requestGeneration !== generation) return { status: 'stale', context: null };
      return invalidate('unavailable');
    }
  }

  async function sendComment(text, options) {
    if (!boundContext || !localAdapter || typeof localAdapter.sendComment !== 'function') {
      return { ok: false, status: 'unavailable', reason: unavailable };
    }
    var trimmed = typeof text === 'string' ? text.trim() : '';
    if (!trimmed || trimmed.length > 4000) {
      return { ok: false, status: 'invalid', reason: 'Enter between 1 and 4000 characters.' };
    }
    var grant = grantFor(boundContext);
    if (!grant) return { ok: false, status: 'denied', reason: 'Room access unavailable.' };
    if (grant.membershipRequired) {
      invalidate('membership_required', { membershipStatus: grant.membershipStatus });
      return { ok: false, status: 'membership_required', membershipStatus: grant.membershipStatus };
    }
    if (!grant.available || !(grant.canWrite || current?.room?.canWrite)) {
      return { ok: false, status: 'denied', reason: 'Commenting permission denied.' };
    }
    var sendContext = boundContext;
    var clientOpId = typeof options?.clientOpId === 'string' && options.clientOpId ? options.clientOpId
      : 'op_' + Date.now() + '_' + Math.random().toString(36).slice(2, 10);
    try {
      var result = await localAdapter.sendComment(sendContext, {
        text: trimmed,
        clientOpId: clientOpId,
        sourceAnchor: options?.sourceAnchor || null
      });
      if (!sameContext(sendContext, boundContext)) return { ok: false, status: 'stale' };
      if (!result || result.ok !== true) {
        if (result?.status === 'membership_required' || result?.status === 'revoked' || result?.status === 'denied') {
          invalidate(result.status, { membershipStatus: result.membershipStatus });
        }
        return {
          ok: false,
          status: result?.status || 'failed',
          reason: result?.reason || 'Could not send comment.'
        };
      }
      saveDraft('', sendContext);
      if (result.room) {
        var latest = grantFor(sendContext);
        if (latest && latest.available) {
          var projected = projectRoom({
            status: 'ready',
            context: sendContext,
            policyRevision: latest.policyRevision,
            expiresAt: latest.expiresAt,
            room: result.room
          }, sendContext, latest);
          if (projected) emit('ready', projected);
        }
      }
      return { ok: true, status: 'committed', messageId: result.messageId || clientOpId, duplicate: !!result.duplicate };
    } catch (_) {
      return { ok: false, status: 'failed', reason: 'Network or host write error.' };
    }
  }

  function getDraft(input) {
    var ctx = input ? normalizeContext(input) : boundContext;
    if (!ctx) return '';
    if (localAdapter && typeof localAdapter.getDraft === 'function') {
      try {
        var adapterDraft = localAdapter.getDraft(ctx);
        if (typeof adapterDraft === 'string') return adapterDraft;
      } catch (_) { /* Fall back to scoped memory. */ }
    }
    return scopedDrafts.get(draftKeyFor(ctx)) || '';
  }

  function saveDraft(text, input) {
    var ctx = input ? normalizeContext(input) : boundContext;
    if (!ctx || typeof text !== 'string') return false;
    var bounded = text.slice(0, 4000);
    var key = draftKeyFor(ctx);
    if (bounded) scopedDrafts.set(key, bounded);
    else scopedDrafts.delete(key);
    if (localAdapter && typeof localAdapter.saveDraft === 'function') {
      try { localAdapter.saveDraft(ctx, bounded); } catch (_) { /* Keep scoped local draft. */ }
    }
    return true;
  }

  function registerLocalAdapter(adapter) {
    if (!['http:', 'https:'].includes(window.location?.protocol) ||
        !['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)) return false;
    var allowedKeys = ['getAvailability', 'readRoom', 'subscribe', 'sendComment', 'getDraft', 'saveDraft', 'canWrite'];
    var requiredFns = ['getAvailability', 'readRoom', 'subscribe'];
    var optionalFns = ['sendComment', 'getDraft', 'saveDraft'];
    if (!ownRecord(adapter, allowedKeys) ||
        !requiredFns.every(function (name) { return typeof adapter[name] === 'function'; }) ||
        !optionalFns.every(function (name) { return adapter[name] === undefined || typeof adapter[name] === 'function'; })) return false;
    invalidate('closed');
    localAdapter = adapter;
    return true;
  }

  function registerHttpAdapter(config) {
    if (!['http:', 'https:'].includes(window.location?.protocol)) return false;
    var isLoopback = ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname);
    if (!isLoopback && config?.sameOriginAuthorized !== true) return false;
    if (!config || typeof config.getAuthHeader !== 'function' || typeof config.getMembershipStatus !== 'function') return false;
    var base = typeof config.apiBase === 'string' ? config.apiBase.replace(/\/$/, '') : '';
    var versionMap = new Map();
    var policyRev = typeof config.policyRevision === 'string' && /^[A-Za-z0-9_-]{1,80}$/.test(config.policyRevision)
      ? config.policyRevision : 'http_v1';
    var leaseExpiry = Date.now() + MAX_GRANT_MS - 5000;
    function waveletFor(context) {
      if (typeof config.resolveWaveletUri === 'function') return config.resolveWaveletUri(context);
      var tileSlug = String(context.tileId || context.foundupId).replace(/[^A-Za-z0-9._:-]/g, '_');
      return 'wave://' + context.foundupId + '/tile:' + context.foundupId + ':' + tileSlug + '/member/feedback';
    }
    var httpAdapter = {
      getAvailability: function () {
        var mStatus = String(config.getMembershipStatus() || 'guest');
        if (mStatus !== 'active') {
          return { available: false, membershipRequired: true, membershipStatus: mStatus };
        }
        if (Date.now() >= leaseExpiry - 10000) {
          leaseExpiry = Date.now() + MAX_GRANT_MS - 5000;
        }
        return {
          available: true,
          canWrite: true,
          policyRevision: policyRev,
          expiresAt: leaseExpiry
        };
      },
      readRoom: async function (context, request) {
        var auth = String(config.getAuthHeader() || '');
        if (!auth) return { status: 'membership_required', membershipStatus: String(config.getMembershipStatus() || 'guest') };
        var wuri = waveletFor(context);
        var url = base + '/api/wave/rooms?wavelet_uri=' + encodeURIComponent(wuri) + '&audience_policy=members';
        var resp = await fetch(url, {
          method: 'GET',
          signal: request?.signal,
          credentials: 'same-origin',
          headers: { Authorization: auth }
        });
        if (resp.status === 401 || resp.status === 403) {
          var errBody = await resp.json().catch(function () { return {}; });
          if (errBody.code === 'membership_required') {
            return { status: 'membership_required', membershipStatus: errBody.membership_status || 'free' };
          }
          return { status: 'denied' };
        }
        if (!resp.ok) throw new Error('wave_room_fetch_failed');
        var data = await resp.json();
        var doc = data.snapshot || data.room || {};
        versionMap.set(wuri, Number.isSafeInteger(doc.version) ? doc.version : 0);
        var rawMessages = [];
        if (Array.isArray(doc.messages)) {
          rawMessages = doc.messages;
        } else if (doc.blips && typeof doc.blips === 'object' && !Array.isArray(doc.blips)) {
          var rootThreadId = typeof doc.root_thread_id === 'string' && doc.root_thread_id ? doc.root_thread_id : 'feedback';
          var orderedIds = Array.isArray(doc.threads?.[rootThreadId]?.blip_ids)
            ? doc.threads[rootThreadId].blip_ids
            : (Array.isArray(doc.threads?.feedback?.blip_ids)
              ? doc.threads.feedback.blip_ids
              : (Array.isArray(doc.threads?.main?.blip_ids) ? doc.threads.main.blip_ids : Object.keys(doc.blips)));
          rawMessages = orderedIds.map(function (bid) { return doc.blips[bid]; }).filter(function (b) { return b && !b.tombstone; });
        } else if (Array.isArray(doc.blips)) {
          rawMessages = doc.blips;
        }
        var normalized = rawMessages.slice(0, 40).map(function (m, idx) {
          return {
            id: String(m.blip_id || m.id || ('msg_' + idx)).replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 80),
            author: String(m.author_id || m.author || 'Member').slice(0, 120),
            text: String(m.body || m.text || '').slice(0, 4000)
          };
        });
        var avail = httpAdapter.getAvailability(context);
        return {
          status: 'ready',
          context: context,
          policyRevision: avail.policyRevision,
          expiresAt: avail.expiresAt,
          room: {
            id: String(doc.wavelet_uri || wuri).replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 80),
            title: 'WAVE Discussion — ' + context.tileId,
            canWrite: true,
            messages: normalized
          }
        };
      },
      sendComment: async function (context, opts) {
        var auth = String(config.getAuthHeader() || '');
        if (!auth) return { ok: false, status: 'membership_required', membershipStatus: 'guest' };
        var wuri = waveletFor(context);
        var baseVersion = versionMap.has(wuri) ? versionMap.get(wuri) : 0;
        var blipId = 'blip_' + String(opts.clientOpId || Date.now()).replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 48);
        var resp = await fetch(base + '/api/wave/deltas', {
          method: 'POST',
          credentials: 'same-origin',
          headers: { Authorization: auth, 'Content-Type': 'application/json' },
          body: JSON.stringify({
            wavelet_uri: wuri,
            base_version: baseVersion,
            client_op_id: opts.clientOpId,
            ops: [{ kind: 'create_blip', blip_id: blipId, body: opts.text }],
            source_anchor: opts.sourceAnchor || null
          })
        });
        if (resp.status === 401 || resp.status === 403) {
          var errBody = await resp.json().catch(function () { return {}; });
          return {
            ok: false,
            status: errBody.code === 'membership_required' ? 'membership_required' : 'revoked',
            membershipStatus: errBody.membership_status || 'revoked',
            reason: errBody.detail || 'Access denied.'
          };
        }
        if (!resp.ok) {
          return { ok: false, status: 'failed', reason: 'Could not persist WAVE comment (' + resp.status + ').' };
        }
        var reloaded = await httpAdapter.readRoom(context, {});
        if (reloaded.status !== 'ready') return { ok: false, status: reloaded.status };
        return { ok: true, messageId: blipId, room: reloaded.room };
      },
      saveDraft: function (context, bodyText) {
        var auth = String(config.getAuthHeader() || '');
        if (!auth || String(config.getMembershipStatus() || '') !== 'active') return;
        var wuri = waveletFor(context);
        fetch(base + '/api/wave/draft', {
          method: 'POST',
          credentials: 'same-origin',
          headers: { Authorization: auth, 'Content-Type': 'application/json' },
          body: JSON.stringify({ wavelet_uri: wuri, anchor_key: 'reply', body: bodyText })
        }).catch(function () {});
      },
      subscribe: function (_context, callback) {
        if (typeof config.onSubscribe === 'function') return config.onSubscribe(_context, callback);
        return function () {};
      }
    };
    return registerLocalAdapter(httpAdapter);
  }

  window.mallWaveRooms = Object.freeze({
    getAvailability: getAvailability,
    syncContext: syncContext,
    open: open,
    sendComment: sendComment,
    getDraft: getDraft,
    saveDraft: saveDraft,
    close: function () { return invalidate('closed'); },
    registerLocalAdapter: registerLocalAdapter,
    registerHttpAdapter: registerHttpAdapter,
    clearLocalAdapter: function () { invalidate('closed'); scopedDrafts.clear(); localAdapter = null; },
    canonicalFeedbackWaveletUri: function (context) {
      var ctx = normalizeContext(context);
      if (!ctx) return '';
      var tileSlug = String(ctx.tileId || ctx.foundupId).replace(/[^A-Za-z0-9._:-]/g, '_');
      return 'wave://' + ctx.foundupId + '/tile:' + ctx.foundupId + ':' + tileSlug + '/member/feedback';
    },
    subscribe: function (listener) {
      if (typeof listener !== 'function') return function () {};
      listeners.add(listener);
      return function () { listeners.delete(listener); };
    }
  });
})();
