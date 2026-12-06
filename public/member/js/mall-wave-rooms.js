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
  var current = { status: 'unavailable', context: null };
  var unavailable = 'WAVE rooms are unavailable on this build.';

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

  function emit(status, room) {
    current = { status: status, context: boundContext };
    if (room) current.room = room;
    for (var listener of listeners) {
      try { listener(snapshot(current)); } catch (_) { /* One reader cannot block another. */ }
    }
    return snapshot(current);
  }

  function invalidate(status) {
    generation++;
    controller?.abort();
    controller = null;
    clearTimeout(expiryTimer);
    expiryTimer = null;
    var unsubscribe = sourceUnsubscribe;
    sourceUnsubscribe = null;
    if (unsubscribe) {
      try { unsubscribe(); } catch (_) { /* The generation also rejects late events. */ }
    }
    return emit(status);
  }

  function grantFor(context) {
    if (!context || !localAdapter) return null;
    try {
      var grant = localAdapter.getAvailability(context);
      if (!ownRecord(grant, ['available', 'policyRevision', 'expiresAt']) || grant.available !== true ||
          typeof grant.policyRevision !== 'string' || !/^[A-Za-z0-9_-]{1,80}$/.test(grant.policyRevision) ||
          !Number.isFinite(grant.expiresAt) || grant.expiresAt <= Date.now() ||
          grant.expiresAt > Date.now() + MAX_GRANT_MS) return null;
      return { policyRevision: grant.policyRevision, expiresAt: grant.expiresAt };
    } catch (_) { return null; }
  }

  function getAvailability(input) {
    var context = normalizeContext(input);
    return grantFor(context) ? { available: true, reason: '' }
      : { available: false, reason: unavailable };
  }

  function projectRoom(payload, context, grant) {
    if (!ownRecord(payload, ['status', 'context', 'policyRevision', 'expiresAt', 'room']) || payload.status !== 'ready' ||
        !sameContext(normalizeContext(payload.context), context) || payload.policyRevision !== grant.policyRevision ||
        payload.expiresAt !== grant.expiresAt || !ownRecord(payload.room, ['id', 'title', 'messages'])) return null;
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
    return { id: room.id, title: room.title, messages: messages };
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
      var latest = grantFor(next);
      if (!latest || latest.policyRevision !== grant.policyRevision || latest.expiresAt !== grant.expiresAt) return invalidate('denied');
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

  function registerLocalAdapter(adapter) {
    if (!['http:', 'https:'].includes(window.location?.protocol) ||
        !['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)) return false;
    if (!ownRecord(adapter, ['getAvailability', 'readRoom', 'subscribe']) ||
        !['getAvailability', 'readRoom', 'subscribe'].every(function (name) { return typeof adapter[name] === 'function'; })) return false;
    invalidate('closed');
    localAdapter = adapter;
    return true;
  }

  window.mallWaveRooms = Object.freeze({
    getAvailability: getAvailability,
    syncContext: syncContext,
    open: open,
    close: function () { return invalidate('closed'); },
    registerLocalAdapter: registerLocalAdapter,
    clearLocalAdapter: function () { invalidate('closed'); localAdapter = null; },
    subscribe: function (listener) {
      if (typeof listener !== 'function') return function () {};
      listeners.add(listener);
      return function () { listeners.delete(listener); };
    }
  });
})();
