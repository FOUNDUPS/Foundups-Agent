/**
 * Universal Tile / Document / Video Feedback controller for Fractal Mall.
 * Enforces membership gate before read, recording intent, attachment, and media playback.
 * Never substitutes WAVE `/api/wave/attachments` (which stays 503 without scanner).
 */
(function () {
  'use strict';

  var MAX_DURATION_SEC = 60;
  var config = {
    apiBase: '',
    getAuthHeaders: function () { return {}; },
    getMembershipStatus: function () { return 'guest'; },
    onRequireMembership: null,
    autoPostBaseUrl: '',
    fixtureCaptureEnabled: false
  };

  var replyCache = new Map();
  var activeMediaUrls = new Set();
  var pendingComposer = null;
  var activeStream = null;
  var activeRecorder = null;
  var activeTimer = null;
  var recordingStartedAt = 0;
  var recordedChunks = [];
  var activeRecorderMime = 'video/webm';
  var stopPromise = null;

  function cleanStr(val, maxLen) {
    if (typeof val !== 'string') return '';
    return val.trim().slice(0, maxLen || 160);
  }

  function normalizeContext(input) {
    if (!input || typeof input !== 'object') return null;
    var foundupId = cleanStr(input.foundupId, 64);
    var tileId = cleanStr(input.tileId, 160);
    if (!/^[a-z0-9][a-z0-9_-]{0,63}$/.test(foundupId) || !tileId) return null;
    var kind = ['tile', 'document', 'video'].includes(input.targetKind) ? input.targetKind : 'tile';
    var ctx = {
      foundupId: foundupId,
      tileId: tileId,
      level: Number.isSafeInteger(input.level) && input.level >= 0 ? input.level : 0,
      targetKind: kind,
      sourceRevision: cleanStr(input.sourceRevision, 96) || null,
      passageAnchor: cleanStr(input.passageAnchor, 160) || null,
      videoId: kind === 'video' ? (cleanStr(input.videoId, 160) || null) : null,
      timestampSec: kind === 'video' && Number.isSafeInteger(input.timestampSec) && input.timestampSec >= 0
        ? input.timestampSec : null,
      title: cleanStr(input.title, 120) || tileId
    };
    return Object.freeze(ctx);
  }

  function cacheKey(ctx) {
    return [ctx.foundupId, ctx.tileId, ctx.targetKind, ctx.sourceRevision || '', ctx.videoId || ''].join('::');
  }

  function authHeaders(extra) {
    var hdrs = Object.assign({}, config.getAuthHeaders ? config.getAuthHeaders() : {});
    if (extra) Object.assign(hdrs, extra);
    return hdrs;
  }

  function revokeAllMediaUrls() {
    if (typeof URL !== 'undefined' && typeof URL.revokeObjectURL === 'function') {
      for (var url of activeMediaUrls) {
        try { URL.revokeObjectURL(url); } catch (_) { /* ignore */ }
      }
    }
    activeMediaUrls.clear();
  }

  function stopActiveCaptureHardware() {
    if (activeTimer) {
      clearInterval(activeTimer);
      activeTimer = null;
    }
    if (activeRecorder && activeRecorder.state === 'recording') {
      try { activeRecorder.stop(); } catch (_) { /* ignore */ }
    }
    if (activeStream && typeof activeStream.getTracks === 'function') {
      activeStream.getTracks().forEach(function (track) {
        try { track.stop(); } catch (_) { /* ignore */ }
      });
    }
    activeStream = null;
    activeRecorder = null;
  }

  function purgeProtectedState() {
    stopActiveCaptureHardware();
    replyCache.clear();
    pendingComposer = null;
    revokeAllMediaUrls();
  }

  function configure(next) {
    if (!next || typeof next !== 'object') return;
    if (typeof next.apiBase === 'string') config.apiBase = next.apiBase.replace(/\/$/, '');
    if (typeof next.getAuthHeaders === 'function') config.getAuthHeaders = next.getAuthHeaders;
    if (typeof next.getMembershipStatus === 'function') config.getMembershipStatus = next.getMembershipStatus;
    if (typeof next.onRequireMembership === 'function' || next.onRequireMembership === null) {
      config.onRequireMembership = next.onRequireMembership;
    }
    if (typeof next.autoPostBaseUrl === 'string') config.autoPostBaseUrl = next.autoPostBaseUrl;
    if (typeof next.fixtureCaptureEnabled === 'boolean') config.fixtureCaptureEnabled = next.fixtureCaptureEnabled;
  }

  function membershipStatus() {
    try {
      return String(config.getMembershipStatus() || 'guest');
    } catch (_) {
      return 'unknown';
    }
  }

  async function fetchTileReplies(input, options) {
    var ctx = normalizeContext(input);
    if (!ctx) return { status: 'invalid', replies: [] };
    var mStatus = membershipStatus();
    var forceServerProbe = Boolean(options && options.probeServer);
    if (mStatus !== 'active' && !forceServerProbe) {
      purgeProtectedState();
      return { status: 'membership_required', membershipStatus: mStatus, replies: [] };
    }
    var params = new URLSearchParams({ foundup_id: ctx.foundupId, tile_id: ctx.tileId });
    if (ctx.sourceRevision) params.set('source_revision', ctx.sourceRevision);
    if (ctx.videoId) params.set('video_id', ctx.videoId);
    if (ctx.timestampSec !== null) params.set('timestamp_sec', String(ctx.timestampSec));

    try {
      var resp = await fetch(config.apiBase + '/pfmall/tile-feedback/list?' + params.toString(), {
        method: 'GET',
        credentials: 'same-origin',
        headers: authHeaders()
      });
      if (resp.status === 401 || resp.status === 403) {
        var errData = await resp.json().catch(function () { return {}; });
        purgeProtectedState();
        return {
          status: errData.code === 'membership_required' ? 'membership_required' : 'denied',
          membershipStatus: errData.membership_status || mStatus,
          replies: []
        };
      }
      if (!resp.ok) {
        return { status: 'unavailable', replies: [], detail: 'Feedback service unavailable.' };
      }
      var data = await resp.json();
      var list = Array.isArray(data.replies) ? data.replies : [];
      replyCache.set(cacheKey(ctx), list);
      return { status: 'ready', replies: list.slice(), context: ctx };
    } catch (_) {
      return { status: 'unavailable', replies: [], detail: 'Could not load feedback service.' };
    }
  }

  function startComposer(input) {
    var ctx = normalizeContext(input);
    if (!ctx) return { ok: false, status: 'invalid' };
    var mStatus = membershipStatus();
    if (mStatus !== 'active') {
      if (typeof config.onRequireMembership === 'function') {
        config.onRequireMembership({
          action: 'camera_feedback',
          targetView: 'feedback',
          context: ctx,
          membershipStatus: mStatus
        });
      }
      return { ok: false, status: 'membership_required', membershipStatus: mStatus };
    }
    var suffix = Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
    pendingComposer = {
      state: 'draft',
      recordingState: 'idle',
      context: ctx,
      audience: 'members',
      provider: 'autopost_local',
      providerVideoId: '',
      durationSec: 0,
      recordedBlob: null,
      recordedMime: '',
      reviewUrl: '',
      uploadedMediaId: null,
      consentUnlisted: false,
      title: '',
      caption: '',
      idempotencyKey: 'idem_' + suffix,
      intentToken: null,
      maxDurationSec: MAX_DURATION_SEC
    };
    return { ok: true, status: 'ready', composer: Object.assign({}, pendingComposer) };
  }

  function pickSupportedVideoMime() {
    if (typeof MediaRecorder !== 'function' || typeof MediaRecorder.isTypeSupported !== 'function') {
      return 'video/webm';
    }
    var candidates = [
      'video/webm;codecs=vp8,opus',
      'video/webm;codecs=vp8',
      'video/webm',
      'video/mp4'
    ];
    for (var i = 0; i < candidates.length; i++) {
      if (MediaRecorder.isTypeSupported(candidates[i])) return candidates[i];
    }
    return 'video/webm';
  }

  async function startRecording(callbacks) {
    if (!pendingComposer) return { ok: false, status: 'no_composer', detail: 'Open the recorder first.' };
    if (membershipStatus() !== 'active') {
      return { ok: false, status: 'membership_required', detail: 'Active membership required.' };
    }
    if (typeof navigator === 'undefined' || !navigator.mediaDevices ||
        typeof navigator.mediaDevices.getUserMedia !== 'function' || typeof MediaRecorder !== 'function') {
      return {
        ok: false,
        status: 'camera_unavailable',
        detail: 'Browser camera or MediaRecorder is unavailable here. Use Open AutoPost Camera.'
      };
    }
    stopActiveCaptureHardware();
    recordedChunks = [];
    stopPromise = null;
    pendingComposer.recordedBlob = null;
    pendingComposer.uploadedMediaId = null;
    pendingComposer.reviewUrl = '';
    pendingComposer.durationSec = 0;

    var stream = null;
    try {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      } catch (_) {
        stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: false });
      }
    } catch (err) {
      return {
        ok: false,
        status: 'permission_denied',
        detail: 'Camera access was denied or no camera device was found.'
      };
    }

    activeStream = stream;
    var chosenMime = pickSupportedVideoMime();
    activeRecorderMime = chosenMime.split(';')[0] || 'video/webm';
    var recorder;
    try {
      recorder = chosenMime ? new MediaRecorder(stream, { mimeType: chosenMime }) : new MediaRecorder(stream);
    } catch (_) {
      recorder = new MediaRecorder(stream);
    }
    activeRecorder = recorder;
    if (recorder.mimeType) activeRecorderMime = recorder.mimeType.split(';')[0] || activeRecorderMime;

    recorder.ondataavailable = function (ev) {
      if (ev && ev.data && ev.data.size > 0) recordedChunks.push(ev.data);
    };

    stopPromise = new Promise(function (resolve) {
      recorder.onstop = function () {
        if (activeTimer) {
          clearInterval(activeTimer);
          activeTimer = null;
        }
        var elapsedMs = Math.max(1000, Date.now() - recordingStartedAt);
        var durationSec = Math.max(1, Math.min(MAX_DURATION_SEC, Math.round(elapsedMs / 1000)));
        var mimeOut = activeRecorderMime || 'video/webm';
        var blob = new Blob(recordedChunks, { type: mimeOut });
        var reviewUrl = typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function'
          ? URL.createObjectURL(blob) : '';
        if (reviewUrl) activeMediaUrls.add(reviewUrl);
        if (activeStream && typeof activeStream.getTracks === 'function') {
          activeStream.getTracks().forEach(function (track) {
            try { track.stop(); } catch (_) { /* ignore */ }
          });
        }
        activeStream = null;
        activeRecorder = null;
        if (pendingComposer) {
          pendingComposer.recordedBlob = blob;
          pendingComposer.recordedMime = mimeOut;
          pendingComposer.reviewUrl = reviewUrl;
          pendingComposer.durationSec = durationSec;
          pendingComposer.provider = 'autopost_local';
          pendingComposer.providerVideoId = 'rec_' + Date.now().toString(36);
          pendingComposer.recordingState = 'stopped';
          pendingComposer.state = 'reviewing';
        }
        var summary = {
          ok: blob.size > 0,
          status: blob.size > 0 ? 'stopped' : 'empty_recording',
          reviewUrl: reviewUrl,
          durationSec: durationSec,
          bytes: blob.size,
          mimeType: mimeOut
        };
        if (typeof callbacks?.onStopped === 'function') {
          try { callbacks.onStopped(summary); } catch (_) { /* ignore */ }
        }
        resolve(summary);
      };
    });

    recordingStartedAt = Date.now();
    pendingComposer.state = 'recording';
    pendingComposer.recordingState = 'recording';
    recorder.start(250);
    activeTimer = setInterval(function () {
      var elapsed = Math.min(MAX_DURATION_SEC, Math.floor((Date.now() - recordingStartedAt) / 1000));
      if (typeof callbacks?.onTick === 'function') {
        try { callbacks.onTick(elapsed, MAX_DURATION_SEC); } catch (_) { /* ignore */ }
      }
      if (Date.now() - recordingStartedAt >= MAX_DURATION_SEC * 1000) {
        stopRecording();
      }
    }, 250);

    return { ok: true, status: 'recording', stream: stream, mimeType: activeRecorderMime };
  }

  async function stopRecording() {
    if (!activeRecorder) {
      return pendingComposer && pendingComposer.recordedBlob
        ? {
            ok: true,
            status: 'stopped',
            reviewUrl: pendingComposer.reviewUrl,
            durationSec: pendingComposer.durationSec,
            bytes: pendingComposer.recordedBlob.size,
            mimeType: pendingComposer.recordedMime
          }
        : { ok: false, status: 'not_recording' };
    }
    var waitStop = stopPromise;
    if (activeRecorder.state === 'recording') {
      activeRecorder.stop();
    }
    return waitStop ? await waitStop : { ok: false, status: 'not_recording' };
  }

  function setRecordedBlob(blob, durationSec, mimeType) {
    if (!pendingComposer || !blob) return false;
    var cleanSec = Number.isInteger(durationSec) && durationSec > 0 && durationSec <= MAX_DURATION_SEC
      ? durationSec : 8;
    var mimeOut = (typeof mimeType === 'string' && mimeType ? mimeType : (blob.type || 'video/webm')).split(';')[0];
    pendingComposer.recordedBlob = blob;
    pendingComposer.recordedMime = mimeOut;
    pendingComposer.durationSec = cleanSec;
    pendingComposer.provider = 'autopost_local';
    pendingComposer.providerVideoId = 'rec_' + Date.now().toString(36);
    pendingComposer.recordingState = 'stopped';
    pendingComposer.state = 'reviewing';
    pendingComposer.uploadedMediaId = null;
    return true;
  }

  function updateComposer(patch) {
    if (!pendingComposer || !patch || typeof patch !== 'object') return null;
    if (['members', 'private', 'team', 'unlisted_link', 'public'].includes(patch.audience)) {
      pendingComposer.audience = patch.audience;
    }
    if (['synthetic_fixture', 'autopost_local', 'access_controlled_local', 'youtube_unlisted'].includes(patch.provider)) {
      pendingComposer.provider = patch.provider;
    }
    if (typeof patch.providerVideoId === 'string' && patch.providerVideoId.trim()) {
      pendingComposer.providerVideoId = patch.providerVideoId.trim().slice(0, 64);
    }
    if (patch.durationSec !== undefined) {
      pendingComposer.durationSec = Number(patch.durationSec);
    }
    if (typeof patch.consentUnlisted === 'boolean') {
      pendingComposer.consentUnlisted = patch.consentUnlisted;
    }
    if (typeof patch.title === 'string') {
      pendingComposer.title = patch.title.slice(0, 120);
    }
    if (typeof patch.caption === 'string') {
      pendingComposer.caption = patch.caption.slice(0, 500);
    }
    if (patch.state === 'reviewing' || patch.state === 'draft') {
      pendingComposer.state = patch.state;
    }
    return Object.assign({}, pendingComposer);
  }

  function discardComposer() {
    stopActiveCaptureHardware();
    pendingComposer = null;
    return { status: 'discarded' };
  }

  async function savePendingFeedback(options) {
    if (!pendingComposer) return { ok: false, status: 'no_composer', detail: 'No pending feedback review.' };
    var c = pendingComposer;
    var mStatus = membershipStatus();
    if (mStatus !== 'active') {
      purgeProtectedState();
      return { ok: false, status: 'membership_required', membershipStatus: mStatus, detail: 'Active membership required.' };
    }
    var hasRecorded = Boolean(c.recordedBlob && (c.recordedBlob.size || c.recordedBlob.byteLength));
    if (!hasRecorded && !(options && options.allowMetadataOnly === true && c.provider === 'youtube_unlisted')) {
      return { ok: false, status: 'recording_required', detail: 'Record a video clip before saving.' };
    }
    if (!Number.isInteger(c.durationSec) || c.durationSec <= 0 || c.durationSec > MAX_DURATION_SEC) {
      return { ok: false, status: 'duration_limit_exceeded', detail: 'Pilot video replies are limited to 1-60 seconds.' };
    }
    if ((c.audience === 'unlisted_link' || c.audience === 'public') && !c.consentUnlisted) {
      return { ok: false, status: 'consent_required', detail: 'Explicit sharing consent is required.' };
    }

    c.state = 'saving';
    try {
      if (!c.intentToken) {
        var intentResp = await fetch(config.apiBase + '/pfmall/tile-feedback/intent', {
          method: 'POST',
          credentials: 'same-origin',
          headers: authHeaders({ 'Content-Type': 'application/json' }),
          body: JSON.stringify({
            foundup_id: c.context.foundupId,
            tile_id: c.context.tileId,
            level: c.context.level,
            target_kind: c.context.targetKind,
            source_revision: c.context.sourceRevision,
            passage_anchor: c.context.passageAnchor,
            video_id: c.context.videoId,
            timestamp_sec: c.context.timestampSec,
            audience: c.audience
          })
        });
        if (!intentResp.ok) {
          var errI = await intentResp.json().catch(function () { return {}; });
          c.state = 'reviewing';
          if (intentResp.status === 401 || intentResp.status === 403) {
            return {
              ok: false,
              status: errI.code === 'membership_required' ? 'membership_required' : 'revoked',
              membershipStatus: errI.membership_status || mStatus,
              detail: errI.detail || 'Membership or permission required.'
            };
          }
          if (intentResp.status === 409) {
            return { ok: false, status: 'conflict_source_changed', detail: errI.detail || 'Source revision changed.' };
          }
          return { ok: false, status: 'failed', detail: errI.detail || 'Could not start feedback intent.' };
        }
        var intentData = await intentResp.json();
        c.intentToken = intentData.intent_token;
      }

      if (hasRecorded && !c.uploadedMediaId) {
        var upResp = await fetch(config.apiBase + '/pfmall/tile-feedback/media-upload', {
          method: 'POST',
          credentials: 'same-origin',
          headers: authHeaders({
            'Content-Type': c.recordedMime || 'video/webm',
            'X-Feedback-Intent-Token': c.intentToken
          }),
          body: c.recordedBlob
        });
        var upData = await upResp.json().catch(function () { return {}; });
        if (!upResp.ok || !upData.media_id) {
          c.state = 'reviewing';
          if (upResp.status === 401 || upResp.status === 403) {
            return {
              ok: false,
              status: upData.code === 'membership_required' ? 'membership_required' : 'revoked',
              membershipStatus: upData.membership_status || mStatus,
              detail: upData.detail || 'Upload permission denied.'
            };
          }
          if (upResp.status === 410) {
            c.intentToken = null;
            return { ok: false, status: 'intent_expired', detail: upData.detail || 'Upload intent expired.' };
          }
          return { ok: false, status: upData.code || 'upload_failed', detail: upData.detail || 'Video upload failed.' };
        }
        c.uploadedMediaId = upData.media_id;
        c.providerVideoId = upData.media_id;
      }

      var attachResp = await fetch(config.apiBase + '/pfmall/tile-feedback/attach', {
        method: 'POST',
        credentials: 'same-origin',
        headers: authHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({
          intent_token: c.intentToken,
          idempotency_key: c.idempotencyKey,
          provider: c.provider,
          provider_video_id: c.uploadedMediaId || c.providerVideoId,
          media_id: c.uploadedMediaId || null,
          duration_sec: c.durationSec,
          consent_unlisted: c.consentUnlisted,
          current_source_revision: options?.currentSourceRevision || c.context.sourceRevision,
          title: c.title,
          caption: c.caption
        })
      });
      var attachData = await attachResp.json().catch(function () { return {}; });
      if (!attachResp.ok) {
        c.state = 'reviewing';
        if (attachResp.status === 410) {
          c.intentToken = null;
          return { ok: false, status: 'intent_expired', detail: attachData.detail || 'Review expired; try again.' };
        }
        if (attachResp.status === 409) {
          return { ok: false, status: 'conflict_source_changed', detail: attachData.detail || 'Source revision changed.' };
        }
        if (attachResp.status === 401 || attachResp.status === 403) {
          return {
            ok: false,
            status: attachData.code === 'membership_required' ? 'membership_required' : 'revoked',
            membershipStatus: attachData.membership_status || mStatus,
            detail: attachData.detail || 'Access denied.'
          };
        }
        return { ok: false, status: attachData.code || 'failed', detail: attachData.detail || 'Attach failed.' };
      }

      var attachedReply = attachData.reply;
      var statusOut = attachData.status === 'already_attached' ? 'already_attached' :
        (attachedReply?.playback_state === 'blocked_unprotected_source' ? 'blocked_unprotected_source' : 'attached');
      pendingComposer = null;
      return { ok: true, status: statusOut, reply: attachedReply };
    } catch (_) {
      if (pendingComposer) pendingComposer.state = 'reviewing';
      return { ok: false, status: 'failed', detail: 'Disconnected before server confirmation; retry safely preserves idempotency key.' };
    }
  }

  async function loadProtectedMedia(reply) {
    if (!reply || typeof reply !== 'object') return { ok: false, status: 'invalid' };
    if (reply.playback_state === 'blocked_unprotected_source' || !reply.playback_url) {
      return {
        ok: false,
        status: 'blocked_unprotected_source',
        detail: 'Blocked: reshareable source cannot enforce members-only playback.'
      };
    }
    var mStatus = membershipStatus();
    if (mStatus !== 'active') {
      purgeProtectedState();
      return { ok: false, status: 'membership_required', membershipStatus: mStatus };
    }
    try {
      var resp = await fetch(config.apiBase + reply.playback_url, {
        method: 'GET',
        credentials: 'same-origin',
        headers: authHeaders()
      });
      if (resp.status === 401 || resp.status === 403) {
        purgeProtectedState();
        var err = await resp.json().catch(function () { return {}; });
        return {
          ok: false,
          status: err.code === 'membership_required' ? 'membership_required' : 'revoked',
          membershipStatus: err.membership_status || mStatus
        };
      }
      if (!resp.ok) return { ok: false, status: 'unavailable' };
      var mediaType = resp.headers.get('content-type') || 'application/octet-stream';
      if (typeof resp.blob === 'function' && typeof URL !== 'undefined' && typeof URL.createObjectURL === 'function') {
        var blob = await resp.blob();
        var objUrl = URL.createObjectURL(blob);
        activeMediaUrls.add(objUrl);
        return { ok: true, status: 'ready', mediaType: mediaType, objectUrl: objUrl, mediaUrl: config.apiBase + reply.playback_url };
      }
      var textBody = typeof resp.text === 'function' ? await resp.text() : '';
      return { ok: true, status: 'ready', mediaType: mediaType, inlineText: textBody, mediaUrl: config.apiBase + reply.playback_url };
    } catch (_) {
      return { ok: false, status: 'unavailable' };
    }
  }

  function buildAutoPostLaunchUrl(context) {
    var ctx = normalizeContext(context);
    if (!ctx || !config.autoPostBaseUrl) return '';
    var returnUrl = typeof window !== 'undefined' && window.location ? window.location.href : '';
    var params = new URLSearchParams({
      caller: 'fractal-mall',
      foundup_id: ctx.foundupId,
      tile_id: ctx.tileId,
      level: String(ctx.level),
      target_kind: ctx.targetKind,
      source_revision: ctx.sourceRevision || '',
      passage_anchor: ctx.passageAnchor || '',
      video_id: ctx.videoId || '',
      timestamp_sec: ctx.timestampSec !== null ? String(ctx.timestampSec) : '',
      max_duration_sec: String(MAX_DURATION_SEC),
      return_url: returnUrl
    });
    return config.autoPostBaseUrl + '?' + params.toString();
  }

  window.mallTileFeedback = Object.freeze({
    configure: configure,
    normalizeContext: normalizeContext,
    fetchTileReplies: fetchTileReplies,
    startComposer: startComposer,
    openCameraFeedback: startComposer,
    startRecording: startRecording,
    stopRecording: stopRecording,
    setRecordedBlob: setRecordedBlob,
    updateComposer: updateComposer,
    discardComposer: discardComposer,
    savePendingFeedback: savePendingFeedback,
    loadProtectedMedia: loadProtectedMedia,
    purgeProtectedState: purgeProtectedState,
    buildAutoPostLaunchUrl: buildAutoPostLaunchUrl,
    getPendingComposer: function () { return pendingComposer ? Object.assign({}, pendingComposer) : null; }
  });
})();
