/**
 * Mall Tile Field — shared video and property discovery surface
 *
 * Portrait-first 9:16 video wall (Shorts-style)
 * SoftProto mount point: #mallTileField[data-softproto-mount="tile-field"]
 *
 * Gestures (Mall context):
 *   - Tap tile: Start lane autoplay through FoundUp's video queue (Shorts-style)
 *   - Enter button: Navigate to /f/{foundup_id} (WSP 104 canonical)
 *   - Pinch-out on tile: Expand into FoundUp's video field
 *   - Pinch-in (expanded): Collapse back to Mall
 *   - Swipe: Navigate snapped field (default) or glide (override)
 *
 * Motion modes:
 *   - Snap (default): discrete paging like iPhone home screens
 *   - Glide: fluid scroll for browsing
 *
 * Density presets (AI-controlled or viewport-adaptive):
 *   - 3x4, 3x5, 4x6, 5x8 (portrait-first dense walls)
 *   - 6x3 (desktop wide viewport - auto-selected for fine-pointer + landscape)
 */
(function() {
  'use strict';

  // Double-tap detection window (ms)
  var DOUBLE_TAP_WINDOW = 300;
  var lastTapTime = 0;
  var lastTapTarget = null;

  // DOM references (populated on init)
  var tileFieldWrapper = null;
  var tileField = null;
  var collapseHint = null;
  var mallCatalog = [];

  // Projection state
  var currentProjection = 'default';
  var layoutMode = 'rows';
  var desktopPosterBrowsing = false;
  var desktopInlineTile = null;
  var rowOffsets = Object.create(null);
  var escapeBound = false;
  var originalOrder = [];  // Preserve original catalog order

  // Field scope state (filter before projection)
  var currentFieldScope = null;  // null = all, 'personal' = 012 lanes only
  var fullCatalog = [];  // Unscoped catalog reference

  // Authenticated Private Member Mall state (MALL-REDDOG-MEMBER-CREATE-20261208)
  var MEMBER_MALL_STORAGE_PREFIX = 'pfmall_member_malls_v1:';
  var MEMBER_MALL_CALLER_PREFIX = 'pfmall_member_mall_caller_v1:';
  var memberAuthSession = null;
  var pendingMemberMallRequest = null;
  var activeMemberMallCaller = null;
  var memberMallTokenCounter = 0;

  // Optional spatial projection. The catalog still has one owner; rows contain
  // stable listing IDs, never independent Mall instances or synthetic FoundUps.
  var groupDefinitions = null;
  var visibleGroups = [];
  var groupPositions = Object.create(null);
  var activeGroupKey = null;
  var groupScrollTop = 0;
  var groupScrollOffset = 0;
  var restoringGroups = false;

  // Category → theme fallback (used when item.theme and item.foundup_id have no CSS match)
  var CATEGORY_THEME = {
    'travel': 'cat-travel',
    'music': 'cat-music',
    'startup': 'cat-startup',
    'media': 'cat-media',
    'thought-leadership': 'cat-thought-leadership',
    'ai-education': 'cat-ai-education',
    'ai-research': 'cat-ai-research',
    'infrastructure': 'cat-infrastructure',
    'civic': 'cat-civic',
    'trading': 'cat-trading',
    'games': 'cat-games',
    'community': 'cat-community',
    'science': 'cat-science',
    'marketplace': 'cat-marketplace'
  };

  // Video Mall runtime state
  var motionMode = 'snap'; // 'snap' | 'glide'
  var currentDensity = '3x5';
  var densityManuallySet = false; // Whether 012 manually overrode density
  var expandedFoundUp = null; // Index of expanded FoundUp, or null
  var fixedVideoField = false; // Public projection starts and stays inside one lane.
  var entityPortraitField = false; // Opt-in public FoundUp grid; never an expanded video lane.
  var entityRenderedCount = 0;
  var catalogPager = null;
  var catalogLoad = null;
  var catalogEpoch = 0;
  var catalogRefreshPending = false;
  var catalogError = '';
  var videoPager = null;
  var videoRecord = null;
  var videoLoad = null;
  var selectionController = null;
  var selectionEpoch = 0;
  var pendingEntityId = null;
  var pendingSelection = null;
  var selectedControls = null;
  var selectedLogo = null;
  var selectedLogoOriginal = null;
  var discoveryError = '';
  var selectedNotice = '';
  var selectedVideoIndex = 0;
  var playerCaller = null;
  var retainedLane = null;
  var catalogLifetimeBound = false;
  var entityContainerChildren = null;
  var entityContainerSource = 'unavailable';
  var entityPublicDocsReady = null;
  var publicDocsCache = Object.create(null);
  var entityContainerQuery = '';
  var entityContentCollection = 'all';
  var rootCanvasActive = false;
  var rootCanvasReturnFocus = null;
  var contentCollectionEpoch = 0;
  var entityChildCaller = null;
  var entityChildPushedHistory = false;
  var pendingInitialEntityId = null;
  var initialEntityReady = null;
  var entityHistoryBound = false;

  // Empty by default. Harmless child fixtures can be injected only on loopback.
  var localChildFixtures = Object.create(null);

  var FIXED_VIDEO_COLUMNS = 3;
  var FIXED_VIDEO_BATCH = 6;
  var PHONE_PATCH_BATCH = 9;
  var HOVER_FLIP_DELAY_MS = 650;
  var HOLD_FLIP_DELAY_MS = 450;
  var activeFlippedTile = null;
  var desktopBlockNav = null;
  var fixedRenderedCount = 0;
  var fixedTailObserver = null;
  var advanceCatalogTail = null;
  var fixedBrowsePosition = null;
  var scopedTheaterRequested = false;
  var scopedPlaybackDismissed = false;
  var scopedTheaterState = null;
  var scopedPlaybackPosition = null;
  var scopedPhoneQuery = '';
  var scopedPhoneIndices = null;
  var scopedPhonePlaybackIndices = null;
  var scopedRenderedIndices = null;
  var SCOPED_PLAYER_HISTORY = 'pfmallScopedPlayer';
  var browseScrollTop = 0;
  var expandSourceIndex = null; // Original tile index for collapse animation
  var expandSourceVisual = null; // { bgImage, bgColor } for collapse continuity
  var playingIndex = null; // Index of currently playing tile

  // Inline preview state
  var previewPaused = false;       // Whether current preview is paused
  var previewMuted = true;         // Whether current preview audio is muted
  var inlineYTPlayer = null;       // YouTube IFrame API player instance
  var inlineHTML5Video = null;     // HTML5 <video> element reference
  var ytAPIReady = false;          // Whether YouTube IFrame API is loaded
  var ytAPILoading = false;        // Prevent duplicate script injection
  var previewGeneration = 0;       // Guard against stale callbacks
  var tapGuardActive = false;      // Prevent double-fire on audio button tap

  // Lane autoplay state (Shorts-style queue traversal)
  var currentLaneFoundupIndex = null;  // Which FoundUp lane is playing (catalog index)
  var laneVideoIndex = 0;              // Current position in lane's videos[] queue
  var laneAutoplayEnabled = true;      // Whether to auto-advance on video end

  // ========== Intelligent Grid Loading (PFM11B) ==========
  // WSP 97 TRUTH BOUNDARIES:
  //   - Viewport-aware loading only
  //   - No content trust filtering in this slice
  //   - No verification claims (verified/safe/authentic are reserved)
  //   - No adaptive network/device routing claims

  // Load policy configuration (matches ContentLoadPolicy schema)
  var loadPolicy = {
    viewportMarginPx: 200,         // Extra margin around viewport for pre-loading
    loadBatchSize: 6,              // Number of tiles to load per batch
    debounceMs: 100,               // Debounce time for scroll events
    thumbnailInitialQuality: 'low',  // Start with low-quality thumbnails
    thumbnailUpgradeQuality: 'high', // Upgrade to high-quality when visible
    enableViewportLazyLoad: true   // Enable IntersectionObserver-based loading
  };

  // Tile load state tracking: index -> state
  // States: 'pending' | 'visible' | 'loading' | 'loaded' | 'failed' | 'placeholder'
  var tileLoadStates = {};

  // IntersectionObserver for viewport detection
  var tileObserver = null;

  /**
   * Initialize IntersectionObserver for viewport-aware tile loading.
   * Fallback to eager loading if IntersectionObserver is unavailable.
   */
  function initTileObserver() {
    if (!loadPolicy.enableViewportLazyLoad) return;

    // Fallback for browsers without IntersectionObserver
    if (typeof IntersectionObserver === 'undefined') {
      console.warn('[mall-tile-field] IntersectionObserver unavailable, using eager load');
      markAllTilesLoaded();
      return;
    }

    // Clean up previous observer
    if (tileObserver) {
      tileObserver.disconnect();
      tileObserver = null;
    }

    tileObserver = new IntersectionObserver(handleTileIntersection, {
      root: tileFieldWrapper || null,
      rootMargin: loadPolicy.viewportMarginPx + 'px',
      threshold: 0.01  // Trigger when any part enters viewport
    });

    observeTiles(tileField ? tileField.querySelectorAll('.mall-tile') : []);
  }

  function isPhonePatchViewport() {
    if (!loadPolicy.enableViewportLazyLoad || typeof IntersectionObserver === 'undefined') return false;
    if (desktopPosterBrowsing) return false;
    return !!(window.matchMedia && window.matchMedia('(max-width: 899px), (pointer: coarse)').matches);
  }

  function usesProgressivePatchGrid() {
    if (fixedVideoField) return true;
    if (!isPhonePatchViewport() || groupDefinitions !== null) return false;
    return expandedFoundUp !== null || layoutMode === 'grid';
  }

  function activePatchBatchSize() {
    return fixedVideoField || entityPortraitField ? FIXED_VIDEO_BATCH : PHONE_PATCH_BATCH;
  }

  function hydrateTilePoster(tile) {
    if (!tile) return;
    var deferredUrl = tile.dataset.posterUrl || '';
    if (deferredUrl && (!tile.style.backgroundImage || tile.style.backgroundImage === 'none')) {
      tile.style.backgroundImage = 'url(' + deferredUrl.replace(/["\\]/g, '\\$&') + ')';
    }
    var bgImage = tile.style.backgroundImage;
    if (bgImage && bgImage !== 'none') {
      var urlMatch = bgImage.match(/url\(["']?([^"')]+)["']?\)/);
      if (urlMatch && urlMatch[1]) {
        if (typeof Image !== 'undefined') {
          var img = new Image();
          img.onload = function() { tile.classList.add('thumb-loaded'); };
          img.onerror = function() { tile.classList.add('thumb-loaded'); };
          img.src = urlMatch[1];
        } else {
          tile.classList.add('thumb-loaded');
        }
        return;
      }
    }
    tile.classList.add('thumb-loaded');
  }

  function setTileFlipped(tile, flipped, options) {
    if (!tile) return false;
    var next = typeof flipped === 'boolean' ? flipped : !tile.classList.contains('is-card-flipped');
    return setCardFlipped(tile, next, options);
  }

  function observeTiles(tiles) {
    tiles.forEach(function(tile) {
      var index = Number(tile.dataset.index);
      tile.dataset.tileIndex = index;
      var alreadyHydrated = !tile.dataset.posterUrl || (tile.style.backgroundImage && tile.style.backgroundImage !== 'none');
      tileLoadStates[index] = tileObserver ? (alreadyHydrated ? 'loaded' : 'pending') : 'loaded';
      if (alreadyHydrated) hydrateTilePoster(tile);
      else if (tileObserver) tileObserver.observe(tile);
      else hydrateTilePoster(tile);
    });
  }

  /**
   * Handle IntersectionObserver entries for tile visibility.
   * @param {IntersectionObserverEntry[]} entries
   */
  function handleTileIntersection(entries) {
    entries.forEach(function(entry) {
      var tile = entry.target;
      var index = parseInt(tile.dataset.tileIndex, 10);
      if (isNaN(index)) return;

      if (entry.isIntersecting) {
        // Tile entered viewport
        var currentState = tileLoadStates[index];
        if (currentState === 'pending') {
          tileLoadStates[index] = 'visible';
          // Trigger load (hydrate deferred poster thumbnail)
          loadTileContent(index, tile);
        }
        if (tileObserver) tileObserver.unobserve(tile);
      }
      // Note: We don't downgrade state when leaving viewport
    });
  }

  /**
   * Load content for a single tile.
   * @param {number} index - Tile index
   * @param {HTMLElement} tile - Tile DOM element
   */
  function loadTileContent(index, tile) {
    if (tileLoadStates[index] === 'loaded' || tileLoadStates[index] === 'loading') {
      return;
    }
    tileLoadStates[index] = 'loading';
    hydrateTilePoster(tile);
    tileLoadStates[index] = 'loaded';
  }

  /**
   * Mark all tiles as loaded (fallback for no IntersectionObserver).
   */
  function markAllTilesLoaded() {
    var tiles = tileField ? tileField.querySelectorAll('.mall-tile') : [];
    tiles.forEach(function(tile, index) {
      index = Number(tile.dataset.index);
      tile.dataset.tileIndex = index;
      hydrateTilePoster(tile);
      tileLoadStates[index] = 'loaded';
    });
  }

  /**
   * Get load state for a single tile.
   * @param {number} index - Tile index
   * @returns {string|null} Load state or null if not tracked
   */
  function getTileLoadState(index) {
    return tileLoadStates.hasOwnProperty(index) ? tileLoadStates[index] : null;
  }

  /**
   * Get all tile load states.
   * @returns {Object} Map of index -> state
   */
  function getTileLoadStates() {
    // Return shallow copy to prevent external mutation
    var copy = {};
    for (var k in tileLoadStates) {
      if (tileLoadStates.hasOwnProperty(k)) {
        copy[k] = tileLoadStates[k];
      }
    }
    return copy;
  }

  /**
   * Get current load policy configuration.
   * @returns {Object} Load policy object
   */
  function getLoadPolicy() {
    // Return shallow copy
    return {
      viewportMarginPx: loadPolicy.viewportMarginPx,
      loadBatchSize: loadPolicy.loadBatchSize,
      debounceMs: loadPolicy.debounceMs,
      thumbnailInitialQuality: loadPolicy.thumbnailInitialQuality,
      thumbnailUpgradeQuality: loadPolicy.thumbnailUpgradeQuality,
      enableViewportLazyLoad: loadPolicy.enableViewportLazyLoad
    };
  }

  /**
   * Check if IntersectionObserver is being used.
   * @returns {boolean} True if observer is active
   */
  function isViewportLoadingActive() {
    return tileObserver !== null;
  }

  // ========== YouTube IFrame API Helpers ==========

  function ensureYouTubeAPI() {
    if (ytAPIReady) return Promise.resolve();
    if (ytAPILoading) {
      return new Promise(function(resolve) {
        var check = setInterval(function() {
          if (ytAPIReady) { clearInterval(check); resolve(); }
        }, 100);
      });
    }
    ytAPILoading = true;
    return new Promise(function(resolve) {
      var prev = window.onYouTubeIframeAPIReady;
      window.onYouTubeIframeAPIReady = function() {
        ytAPIReady = true;
        ytAPILoading = false;
        if (prev) prev();
        resolve();
      };
      var tag = document.createElement('script');
      tag.src = 'https://www.youtube.com/iframe_api';
      document.head.appendChild(tag);
    });
  }

  function extractYouTubeVideoId(url) {
    if (!url) return null;
    var m = url.match(/(?:youtu\.be\/|youtube\.com\/(?:watch\?.*v=|embed\/|v\/))([A-Za-z0-9_-]{11})/);
    return m ? m[1] : null;
  }

  function destroyInlineYTPlayer() {
    if (inlineYTPlayer) {
      try { inlineYTPlayer.destroy(); } catch (e) { /* ignore */ }
      inlineYTPlayer = null;
    }
  }

  function getTilePreviewVideo(index) {
    var items = expandedFoundUp !== null ? getExpandedVideos() : mallCatalog;
    var item = items[index];
    if (!item || isPropertyListing(item)) return null;
    // In expanded mode or single video_data, use direct reference
    if (item.video_data) return item.video_data;
    // In lane mode, use current lane video index
    if (item.videos && item.videos.length) {
      var vidIdx = (currentLaneFoundupIndex === index) ? laneVideoIndex : 0;
      return item.videos[vidIdx] || item.videos[0];
    }
    return null;
  }

  /**
   * Get video from lane queue at specific position
   * @param {number} foundupIndex - FoundUp index in catalog
   * @param {number} videoIndex - Position in videos[] queue
   * @returns {Object|null} Video data object
   */
  function getLaneVideo(foundupIndex, videoIndex) {
    var item = mallCatalog[foundupIndex];
    if (!item || isPropertyListing(item) || !item.videos || !item.videos.length) return null;
    return item.videos[videoIndex] || null;
  }

  /**
   * Advance to next video in current lane queue
   * Policy: Loop to start when queue ends (Shorts-style continuous play)
   */
  function advanceToNextInLane() {
    if (currentLaneFoundupIndex === null || !laneAutoplayEnabled) return;
    var item = mallCatalog[currentLaneFoundupIndex];
    if (!item || !item.videos || !item.videos.length) return;

    var nextIndex = laneVideoIndex + 1;
    // Loop policy: wrap to start when queue ends
    if (nextIndex >= item.videos.length) {
      nextIndex = 0;
    }
    laneVideoIndex = nextIndex;
    // Start preview at new position (keep mute state)
    startLanePreview(currentLaneFoundupIndex, laneVideoIndex, previewMuted);
  }

  /**
   * Start lane preview at specific video position
   * @param {number} foundupIndex - FoundUp catalog index
   * @param {number} videoIndex - Position in videos[] queue
   * @param {boolean} muted - Whether to start muted
   */
  function startLanePreview(foundupIndex, videoIndex, muted) {
    var item = mallCatalog[foundupIndex];
    if (!item || isPropertyListing(item) || !item.videos || !item.videos.length) return;

    var video = item.videos[videoIndex];
    if (!video) return;

    // Get the tile element for this FoundUp
    var tile = getTileElement(foundupIndex);
    if (!tile) return;

    // Stop any existing preview FIRST (this clears lane state)
    stopInlinePreview();

    // Set lane state AFTER stopInlinePreview so it survives
    currentLaneFoundupIndex = foundupIndex;
    laneVideoIndex = videoIndex;

    var videoUrl = video.embed_url || video.embedUrl || video.source_url || video.sourceUrl || '';
    if (!videoUrl || typeof videoUrl !== 'string' || videoUrl.length < 5) return;

    var ytId = extractYouTubeVideoId(videoUrl);
    var stage = tile.querySelector('.mall-tile-preview-stage');
    if (!stage) return;

    playingIndex = foundupIndex;
    previewPaused = false;
    previewMuted = muted !== false;
    previewGeneration++;
    var gen = previewGeneration;

    applyTilePreviewState(foundupIndex, { previewing: true, paused: false, muted: previewMuted });

    if (ytId) {
      ensureYouTubeAPI().then(function() {
        if (gen !== previewGeneration) return;
        var hostDiv = document.createElement('div');
        hostDiv.className = 'mall-tile-preview-host';
        hostDiv.id = 'yt-preview-' + foundupIndex + '-' + gen;
        stage.innerHTML = '';
        stage.appendChild(hostDiv);
        inlineYTPlayer = new YT.Player(hostDiv.id, {
          videoId: ytId,
          playerVars: {
            autoplay: 1, mute: 1, controls: 0, modestbranding: 1,
            rel: 0, playsinline: 1
            // Note: removed loop - we handle advancement manually
          },
          events: {
            onReady: function(event) {
              if (gen !== previewGeneration) return;
              if (previewMuted) event.target.mute();
              else event.target.unMute();
              event.target.playVideo();
            },
            onStateChange: function(event) {
              if (gen !== previewGeneration) return;
              // YT.PlayerState.ENDED = 0
              if (event.data === 0) {
                advanceToNextInLane();
              }
            },
            onError: function(event) {
              if (gen !== previewGeneration) return;
              // Skip to next on error
              advanceToNextInLane();
            }
          }
        });
      });
    } else if (videoUrl) {
      var videoEl = document.createElement('video');
      videoEl.className = 'mall-tile-preview-media';
      videoEl.muted = previewMuted;
      videoEl.autoplay = true;
      videoEl.playsInline = true;
      videoEl.setAttribute('playsinline', '');
      // Advance on video end
      videoEl.addEventListener('ended', function() {
        if (gen !== previewGeneration) return;
        advanceToNextInLane();
      });
      videoEl.onerror = function() {
        if (gen !== previewGeneration) return;
        advanceToNextInLane();
      };
      stage.innerHTML = '';
      stage.appendChild(videoEl);
      inlineHTML5Video = videoEl;
      videoEl.src = videoUrl;
      videoEl.play().catch(function() {
        if (gen !== previewGeneration) return;
        advanceToNextInLane();
      });
    }
  }

  // ========== Inline Preview Runtime ==========

  function applyTilePreviewState(index, state) {
    if (!tileField) return;
    var allTiles = tileField.querySelectorAll('.mall-tile');
    allTiles.forEach(function(t) {
      t.classList.remove('is-previewing', 'is-paused', 'has-video-controls');
      var btn = t.querySelector('.mall-tile-audio');
      if (btn) btn.classList.remove('is-active', 'is-muted');
    });
    if (index === null || index === undefined || !state) return;
    var tile = getTileElement(index);
    if (!tile) return;
    if (state.previewing) {
      tile.classList.add('is-previewing', 'has-video-controls');
      if (state.paused) tile.classList.add('is-paused');
    }
    var audioBtn = tile.querySelector('.mall-tile-audio');
    if (audioBtn && state.previewing) {
      audioBtn.classList.add('is-active');
      if (state.muted) audioBtn.classList.add('is-muted');
      // Update SVG icon and accessibility text
      if (state.muted) {
        audioBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M11 5L6 9H2v6h4l5 4V5z"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>';
        audioBtn.setAttribute('aria-label', 'Unmute preview');
        audioBtn.title = 'Unmute preview';
      } else {
        audioBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M11 5L6 9H2v6h4l5 4V5z"/><path d="M19.07 4.93a10 10 0 010 14.14"/><path d="M15.54 8.46a5 5 0 010 7.07"/></svg>';
        audioBtn.setAttribute('aria-label', 'Mute preview');
        audioBtn.title = 'Mute preview';
      }
    }
  }

  function stopInlinePreview() {
    if (playingIndex === null) return;
    // Increment generation FIRST to invalidate any pending async callbacks
    previewGeneration++;
    destroyInlineYTPlayer();
    if (inlineHTML5Video) {
      // Remove error handler to prevent stale callback
      inlineHTML5Video.onerror = null;
      inlineHTML5Video.pause();
      inlineHTML5Video.src = '';
      // Call load() to release media buffers (mobile resource discipline)
      try { inlineHTML5Video.load(); } catch (e) { /* ignore */ }
      // Remove from DOM to ensure cleanup
      if (inlineHTML5Video.parentNode) {
        inlineHTML5Video.parentNode.removeChild(inlineHTML5Video);
      }
      inlineHTML5Video = null;
    }
    var tile = getTileElement(playingIndex);
    if (tile) {
      var stage = tile.querySelector('.mall-tile-preview-stage');
      if (stage) stage.innerHTML = '';
    }
    applyTilePreviewState(null, null);
    playingIndex = null;
    previewPaused = false;
    // Reset lane state
    currentLaneFoundupIndex = null;
    laneVideoIndex = 0;
  }

  function pauseInlinePreview() {
    if (playingIndex === null) return;
    if (inlineYTPlayer && typeof inlineYTPlayer.pauseVideo === 'function') {
      inlineYTPlayer.pauseVideo();
    }
    if (inlineHTML5Video) inlineHTML5Video.pause();
    previewPaused = true;
    applyTilePreviewState(playingIndex, { previewing: true, paused: true, muted: previewMuted });
  }

  function resumeInlinePreview() {
    if (playingIndex === null) return;
    if (inlineYTPlayer && typeof inlineYTPlayer.playVideo === 'function') {
      inlineYTPlayer.playVideo();
    }
    if (inlineHTML5Video) inlineHTML5Video.play();
    previewPaused = false;
    applyTilePreviewState(playingIndex, { previewing: true, paused: false, muted: previewMuted });
  }

  function startInlinePreview(index, muted) {
    // Defensive cleanup: always stop previous preview first
    stopInlinePreview();

    var videoData = getTilePreviewVideo(index);
    if (!videoData) return;

    var videoUrl = videoData.embed_url || videoData.embedUrl || videoData.source_url || videoData.sourceUrl || '';
    // Invalid URL fail-safe: don't attempt preview with empty/malformed URLs
    if (!videoUrl || typeof videoUrl !== 'string' || videoUrl.length < 5) {
      return;
    }
    var ytId = extractYouTubeVideoId(videoUrl);
    var tile = getTileElement(index);
    if (!tile) return;
    var stage = tile.querySelector('.mall-tile-preview-stage');
    if (!stage) return;

    playingIndex = index;
    previewPaused = false;
    previewMuted = muted !== false;
    previewGeneration++;
    var gen = previewGeneration;

    applyTilePreviewState(index, { previewing: true, paused: false, muted: previewMuted });

    if (ytId) {
      ensureYouTubeAPI().then(function() {
        if (gen !== previewGeneration) return;
        var hostDiv = document.createElement('div');
        hostDiv.className = 'mall-tile-preview-host';
        hostDiv.id = 'yt-preview-' + index + '-' + gen;
        stage.innerHTML = '';
        stage.appendChild(hostDiv);
        inlineYTPlayer = new YT.Player(hostDiv.id, {
          videoId: ytId,
          playerVars: {
            autoplay: 1, mute: 1, controls: 0, modestbranding: 1,
            rel: 0, playsinline: 1, loop: 1, playlist: ytId
          },
          events: {
            onReady: function(event) {
              if (gen !== previewGeneration) return;
              if (previewMuted) event.target.mute();
              else event.target.unMute();
              event.target.playVideo();
            },
            onError: function(event) {
              // YouTube player error: fail quietly, clean up state
              if (gen !== previewGeneration) return;
              stopInlinePreview();
            }
          }
        });
      });
    } else if (videoUrl) {
      var video = document.createElement('video');
      video.className = 'mall-tile-preview-media';
      video.muted = previewMuted;
      video.autoplay = true;
      video.loop = true;
      video.playsInline = true;
      video.setAttribute('playsinline', '');
      // Error handler: fail quietly without poisoning state
      video.onerror = function() {
        if (gen !== previewGeneration) return;
        stopInlinePreview();
      };
      stage.innerHTML = '';
      stage.appendChild(video);
      inlineHTML5Video = video;
      video.src = videoUrl;
      video.play().catch(function() {
        // Autoplay may be blocked — fail quietly, stop preview state
        if (gen !== previewGeneration) return;
        stopInlinePreview();
      });
    }
  }

  function togglePreviewMute() {
    if (playingIndex === null) return;
    previewMuted = !previewMuted;
    if (inlineYTPlayer) {
      if (previewMuted) { if (typeof inlineYTPlayer.mute === 'function') inlineYTPlayer.mute(); }
      else { if (typeof inlineYTPlayer.unMute === 'function') inlineYTPlayer.unMute(); }
    }
    if (inlineHTML5Video) inlineHTML5Video.muted = previewMuted;

    var tile = getTileElement(playingIndex);
    if (tile) {
      var audioBtn = tile.querySelector('.mall-tile-audio');
      if (audioBtn) {
        if (previewMuted) {
          audioBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M11 5L6 9H2v6h4l5 4V5z"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>';
        } else {
          audioBtn.innerHTML = '<svg viewBox="0 0 24 24"><path d="M11 5L6 9H2v6h4l5 4V5z"/><path d="M19.07 4.93a10 10 0 010 14.14"/><path d="M15.54 8.46a5 5 0 010 7.07"/></svg>';
        }
      }
    }
    applyTilePreviewState(playingIndex, { previewing: true, paused: previewPaused, muted: previewMuted });
  }

  // ========== Page Visibility Resource Discipline ==========

  var visibilityBound = false;

  /**
   * Bind page visibility handler - pause preview when tab/page is hidden
   * to avoid burning resources offscreen (mobile battery discipline)
   */
  function bindVisibilityHandler() {
    if (visibilityBound) return;
    visibilityBound = true;

    document.addEventListener('visibilitychange', function() {
      if (document.hidden && playingIndex !== null) {
        // Page hidden: pause preview to save resources
        pauseInlinePreview();
      }
      // Note: we do NOT auto-resume on visible - user taps to resume
      // This is intentional: prevents unexpected audio/video playback
    });
  }

  // Locomotion state
  var dragScrollInstance = null;

  /**
   * Initialize tile field with catalog data
   * @param {Array} catalog - Array of FoundUp objects (with video data)
   */
  function initialize(catalog, options) {
    bindVideoOptionPlacement();
    // Search consumers replace their result set without reinstalling page listeners.
    if (tileField) {
      updateCatalog(catalog, options);
      return;
    }
    fullCatalog = Array.isArray(catalog) ? catalog.slice() : [];
    mallCatalog = fullCatalog.slice();
    originalOrder = mallCatalog.slice();  // Preserve original order
    currentFieldScope = null;  // Reset scope on init
    fixedVideoField = options?.fixedVideoField === true && mallCatalog.length === 1;
    entityPortraitField = options?.entityPortraitField === true && !fixedVideoField;
    replaceCatalogPager(options?.catalogPager);
    if (!catalogLifetimeBound) {
      catalogLifetimeBound = true;
      window.addEventListener('pagehide', function(event) {
        if (!event.persisted) { catalogPager?.close(); videoPager?.close(); selectionController?.abort(); }
      });
    }
    if (entityPortraitField) layoutMode = 'grid';
    scopedTheaterRequested = false;
    scopedPlaybackDismissed = false;
    scopedTheaterState = null;
    if (fixedVideoField) {
      expandedFoundUp = 0;
      layoutMode = 'grid';
    }
    tileField = document.getElementById('mallTileField');

    if (!tileField) {
      console.warn('[mall-tile-field] #mallTileField not found');
      return;
    }

    // Wrap tile field for scroll snapping
    tileFieldWrapper = tileField.parentElement;
    if (tileFieldWrapper && !tileFieldWrapper.classList.contains('mall-tile-field-wrapper')) {
      // Create wrapper if not already wrapped
      var wrapper = document.createElement('div');
      wrapper.className = 'mall-tile-field-wrapper';
      tileField.parentNode.insertBefore(wrapper, tileField);
      wrapper.appendChild(tileField);
      tileFieldWrapper = wrapper;
    }

    configureGroups(options);
    desktopPosterBrowsing = window.matchMedia?.('(min-width: 1024px) and (hover: hover) and (pointer: fine)').matches === true;
    if (desktopPosterBrowsing && !fixedVideoField && groupDefinitions === null) layoutMode = 'grid';

    // Create collapse hint
    if (fixedVideoField) setMotionMode('glide');
    else createCollapseHint();

    // Auto-select density based on viewport (respects manual override)
    autoSelectDensity();

    // Bind resize handler for adaptive density
    window.addEventListener('resize', handleResize);
    window.addEventListener('mallFoundUpScoresUpdated', function() { refreshCardScoreViews(); });
    window.mallPlanes?.loadFoundUpScores?.();

    // Enable desktop drag-to-scroll
    bindDragScroll();

    // Track scroll state for edge shadows
    bindScrollState();

    // Bind page visibility handler for resource discipline
    bindVisibilityHandler();

    pendingInitialEntityId = (entityPortraitField && typeof options?.initialEntityId === 'string' && options.initialEntityId)
      ? options.initialEntityId : null;
    initialEntityReady = null;

    if (pendingInitialEntityId) {
      // Direct entry into a child FoundUp must never paint a frame of root tiles.
      tileField.classList.add('mall-entity-portrait-grid');
      tileField.innerHTML = '<div class="mall-tile-field-loading" role="status">Loading…</div>';
      bindProjectionChips();
      if (groupDefinitions === null) {
        window.mallVideoProjection?.mountMemberDock?.();
        ensureDesktopBlockNav();
        bindBlockSwipe();
      }
      syncDesktopBlockNav();
      syncSelectedControls();
      bindEntityChildHistory();
      var targetInitialId = pendingInitialEntityId;
      function showInitialUnavailable() {
        tileField.innerHTML = '<div class="mall-tile-field-empty" role="status"><span class="mall-tile-field-empty-icon">&#x1F6D2;</span><span>Requested FoundUp is unavailable right now.</span><button type="button" class="mall-empty-reset">Return to Mall</button></div>';
        var resetBtn = tileField.querySelector('.mall-empty-reset');
        if (resetBtn) {
          resetBtn.addEventListener('click', function() {
            if (typeof window !== 'undefined' && window.history?.replaceState && window.location) {
              var url = new URL(window.location.href);
              url.searchParams.delete('foundup');
              window.history.replaceState(window.history.state, '', url.pathname + url.search + url.hash);
            }
            renderTiles();
            bindInteractions();
            syncSelectedControls();
          });
        }
      }
      initialEntityReady = openEntityById(targetInitialId, { directEntry: true, pushHistory: false }).then(function(opened) {
        if (!opened && pendingInitialEntityId === targetInitialId) {
          pendingInitialEntityId = null;
          pendingEntityId = null;
          syncSelectedControls();
          showInitialUnavailable();
        }
        return opened;
      }).catch(function() {
        if (pendingInitialEntityId === targetInitialId) {
          pendingInitialEntityId = null;
          pendingEntityId = null;
          syncSelectedControls();
          showInitialUnavailable();
        }
        return false;
      });
      return;
    }

    renderTiles();
    bindInteractions();
    bindProjectionChips();
    if (fixedVideoField) bindScopedPlayerHistory(mallCatalog[0].foundup_id);
    else {
      initTileObserver();
      if (entityPortraitField) bindEntityChildHistory();
      if (groupDefinitions === null) {
        window.mallVideoProjection?.mountMemberDock?.();
        ensureDesktopBlockNav();
        bindBlockSwipe();
      }
      syncDesktopBlockNav();
      if (options && options.fractalGraph) {
        loadFractalGraph(options.fractalGraph, options);
      } else if (options && options.autoBootstrapFractal && !fixedVideoField && groupDefinitions === null) {
        bootstrapFractalGraph(options.fractalGraphUrl || DEFAULT_FRACTAL_GRAPH_URL, options);
      }
    }
  }

  /** Replace a public result set. This is presentation, not an access-control gate. */
  function updateCatalog(catalog, options) {
    if (fixedVideoField) return false;
    if (!tileField) {
      initialize(catalog, options);
      return;
    }
    if (fractalGraph) {
      exitFractalMode({ skipRender: true });
    }
    stopInlinePreview();
    window.mallVideoPlayer?.close?.({ restore: false });
    cancelEntitySelection();
    replaceCatalogPager(options?.catalogPager);
    if (window.mallPlanes && typeof window.mallPlanes.closeView === 'function') {
      window.mallPlanes.closeView();
    }
    expandedFoundUp = null;
    if (collapseHint) collapseHint.classList.remove('visible');
    fullCatalog = Array.isArray(catalog) ? catalog.slice() : [];
    mallCatalog = fullCatalog.slice();
    originalOrder = mallCatalog.slice();
    currentFieldScope = null;
    currentProjection = 'default';
    tileLoadStates = {};
    if (options && Object.prototype.hasOwnProperty.call(options, 'entityPortraitField')) {
      entityPortraitField = options.entityPortraitField === true;
      if (entityPortraitField) layoutMode = 'grid';
    }
    configureGroups(options);
    if (window.mallPlanes && typeof window.mallPlanes.setCatalog === 'function') {
      window.mallPlanes.setCatalog(mallCatalog);
    }
    renderTiles();
    bindInteractions();
    initTileObserver();
    updateProjectionChips();
  }

  /** Opt in atomically with initialize/updateCatalog(catalog, {groups}). */
  function configureGroups(options) {
    var entering = groupDefinitions === null;
    groupDefinitions = options && Array.isArray(options.groups) ? options.groups.map(function(group) {
      return group && typeof group.key === 'string' && group.key ? {
        key: group.key,
        label: typeof group.label === 'string' ? group.label : group.key,
        subtitle: typeof group.subtitle === 'string' ? group.subtitle : '',
        itemIds: Array.isArray(group.itemIds) ? group.itemIds.slice() : []
      } : null;
    }).filter(Boolean) : null;
    if (groupDefinitions !== null && entering) setMotionMode('snap');
  }

  function resolveGroups() {
    var itemIndices = Object.create(null);
    mallCatalog.forEach(function(item, index) {
      if (typeof item.listing_id !== 'string' || !item.listing_id) return;
      // An ambiguous listing ID cannot establish row membership.
      itemIndices[item.listing_id] = Object.prototype.hasOwnProperty.call(itemIndices, item.listing_id) ? -1 : index;
    });
    var seenGroups = Object.create(null);
    var seenItems = Object.create(null);
    return groupDefinitions.filter(function(group) {
      if (seenGroups[group.key]) return false;
      seenGroups[group.key] = true;
      return true;
    }).map(function(group) {
      var indices = [];
      group.itemIds.forEach(function(id) {
        if (typeof id !== 'string' || seenItems[id] || !Object.prototype.hasOwnProperty.call(itemIndices, id) || itemIndices[id] < 0) return;
        seenItems[id] = true;
        indices.push(itemIndices[id]);
      });
      return { key: group.key, label: group.label, subtitle: group.subtitle, indices: indices };
    }).filter(function(group) { return group.indices.length > 0; });
  }

  function groupForIndex(index) {
    for (var i = 0; i < visibleGroups.length; i++) {
      if (visibleGroups[i].indices.indexOf(index) !== -1) return visibleGroups[i];
    }
    return null;
  }

  function groupElement(key) {
    var rows = tileField.querySelectorAll('.mall-field-group');
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].dataset.groupKey === key) return rows[i];
    }
    return null;
  }

  function rowPosition(key) {
    if (!groupPositions[key]) groupPositions[key] = { left: 0, activeId: null, activeIndex: 0, anchorId: null, anchorOffset: 0 };
    return groupPositions[key];
  }

  function clampScroll(value, extent, viewport) {
    return Math.max(0, Math.min(Number.isFinite(value) ? value : 0, Math.max(0, extent - viewport)));
  }

  function rememberTrack(track, selectVisible) {
    if (restoringGroups) return;
    var tiles = track.querySelectorAll('.mall-tile');
    if (!tiles.length) return; // Keep a temporarily empty area's last position.
    var state = rowPosition(track.dataset.groupKey);
    state.left = track.scrollLeft;
    var anchor = tiles[0];
    tiles.forEach(function(tile) {
      if (tile.offsetLeft <= track.scrollLeft + 1) anchor = tile;
    });
    state.anchorId = anchor.dataset.listingId;
    state.anchorOffset = track.scrollLeft - anchor.offsetLeft;
    if (selectVisible) {
      var center = track.scrollLeft + track.clientWidth / 2;
      var nearest = tiles[0];
      tiles.forEach(function(tile) {
        if (Math.abs(tile.offsetLeft + tile.offsetWidth / 2 - center) < Math.abs(nearest.offsetLeft + nearest.offsetWidth / 2 - center)) nearest = tile;
      });
      state.activeId = nearest.dataset.listingId;
      state.activeIndex = Array.prototype.indexOf.call(tiles, nearest);
      updateGroupButtons(track.closest('.mall-field-group'));
    }
  }

  function setTrackScroll(track, left) {
    // A queued native scroll event from restoration/keyboard movement must not
    // replace the explicitly selected listing with a different visible card.
    if (track.scrollLeft !== left) track._mallScrollTarget = left;
    track.scrollLeft = left;
  }

  function rememberGroupScroll() {
    if (restoringGroups) return;
    var rows = tileField.querySelectorAll('.mall-field-group');
    if (!rows.length) return;
    groupScrollTop = tileFieldWrapper.scrollTop;
    var nearest = rows[0];
    rows.forEach(function(row) {
      if (Math.abs(row.offsetTop - groupScrollTop) < Math.abs(nearest.offsetTop - groupScrollTop)) nearest = row;
    });
    activeGroupKey = nearest.dataset.groupKey;
    groupScrollOffset = groupScrollTop - nearest.offsetTop;
  }

  function captureGroupState() {
    tileField.querySelectorAll('.mall-field-group-track').forEach(function(track) { rememberTrack(track); });
    rememberGroupScroll();
    var focused = document.activeElement;
    if (!focused || !tileField.contains(focused)) return null;
    var tile = focused.closest('.mall-tile');
    var row = focused.closest('.mall-field-group');
    return {
      id: tile && tile.dataset.listingId, foundupId: tile && tile.dataset.foundupId,
      groupKey: row && row.dataset.groupKey,
      groupIndex: row ? Array.prototype.indexOf.call(tileField.querySelectorAll('.mall-field-group'), row) : 0,
      itemIndex: tile && row ? Array.prototype.indexOf.call(row.querySelectorAll('.mall-tile'), tile) : 0
    };
  }

  function restoreGroupState(focus) {
    restoringGroups = true;
    visibleGroups.forEach(function(group) {
      var row = groupElement(group.key);
      var track = row.querySelector('.mall-field-group-track');
      var tiles = track.querySelectorAll('.mall-tile');
      var state = rowPosition(group.key);
      var anchor = null;
      tiles.forEach(function(tile) { if (tile.dataset.listingId === state.anchorId) anchor = tile; });
      setTrackScroll(track, clampScroll(anchor ? anchor.offsetLeft + state.anchorOffset : state.left, track.scrollWidth, track.clientWidth));
      updateGroupButtons(row);
    });
    var activeRow = groupElement(activeGroupKey);
    tileFieldWrapper.scrollTop = clampScroll(activeRow ? activeRow.offsetTop + groupScrollOffset : groupScrollTop, tileFieldWrapper.scrollHeight, tileFieldWrapper.clientHeight);
    restoringGroups = false;

    // Do not steal focus from an open search plane or from a filter input.
    if (!focus || tileField.closest('[inert]')) return;
    var target = null;
    tileField.querySelectorAll('.mall-tile').forEach(function(tile) {
      if (tile.dataset.listingId === focus.id && tile.dataset.foundupId === focus.foundupId) target = tile;
    });
    if (!target && visibleGroups.length) {
      var row = groupElement(focus.groupKey) || groupElement(visibleGroups[Math.min(Math.max(focus.groupIndex, 0), visibleGroups.length - 1)].key);
      var candidates = row.querySelectorAll('.mall-tile');
      target = candidates[Math.min(Math.max(focus.itemIndex, 0), candidates.length - 1)] || tileField.querySelector('.mall-tile');
    }
    if (target) {
      target.focus({ preventScroll: true });
      rememberActiveTile(target);
    }
    else {
      tileField.setAttribute('tabindex', '-1');
      tileField.focus({ preventScroll: true });
    }
  }

  function geographicTenant() {
    if (!tileField || groupDefinitions === null || !visibleGroups.length) return null;
    var tenant = null;
    for (var i = 0; i < mallCatalog.length; i++) {
      var id = mallCatalog[i] && mallCatalog[i].foundup_id;
      if (typeof id !== 'string' || !id || (tenant !== null && id !== tenant)) return null;
      tenant = id;
    }
    return tenant;
  }

  /** Public presentation state only: stable area/listing IDs, never user data. */
  function getGeographicState() {
    var tenant = geographicTenant();
    if (!tenant) return null;
    captureGroupState();
    return {
      version: 1, foundup_id: tenant, activeGroupKey: activeGroupKey,
      scrollTop: groupScrollTop, groupOffset: groupScrollOffset,
      rows: visibleGroups.map(function(group) {
        var state = rowPosition(group.key);
        return { key: group.key, activeId: state.activeId, activeIndex: state.activeIndex,
          anchorId: state.anchorId, anchorOffset: state.anchorOffset, left: state.left };
      })
    };
  }

  /** Restore only known groups and members, clamped to this rendered catalog. */
  function restoreGeographicState(state) {
    var tenant = geographicTenant();
    function boundedNumber(value, signed) {
      return typeof value === 'number' && Number.isFinite(value) &&
        value >= (signed ? -1e7 : 0) && value <= 1e7;
    }
    function validId(value, limit, nullable) {
      return nullable && value === null || typeof value === 'string' && value.length > 0 &&
        value.length <= limit && !/[\u0000-\u001f\u007f]/.test(value);
    }
    if (!tenant || !state || typeof state !== 'object' || Array.isArray(state) ||
        state.version !== 1 || state.foundup_id !== tenant ||
        !validId(state.activeGroupKey, 1024, true) ||
        !boundedNumber(state.scrollTop, false) || !boundedNumber(state.groupOffset, true) ||
        !Array.isArray(state.rows) || state.rows.length > 500) return false;
    var seen = Object.create(null);
    for (var i = 0; i < state.rows.length; i++) {
      var record = state.rows[i];
      if (!record || typeof record !== 'object' || Array.isArray(record) ||
          !validId(record.key, 1024, false) || seen[record.key] ||
          !validId(record.activeId, 160, true) || !validId(record.anchorId, 160, true) ||
          !Number.isInteger(record.activeIndex) || record.activeIndex < 0 || record.activeIndex > 500 ||
          !boundedNumber(record.left, false) || !boundedNumber(record.anchorOffset, true)) return false;
      seen[record.key] = true;
    }
    state.rows.forEach(function(record) {
      var group = visibleGroups.find(function(candidate) { return candidate.key === record.key; });
      if (!group) return;
      var ids = group.indices.map(function(index) { return mallCatalog[index].listing_id; });
      groupPositions[group.key] = {
        activeId: ids.indexOf(record.activeId) !== -1 ? record.activeId : null,
        activeIndex: Math.min(record.activeIndex, ids.length - 1),
        anchorId: ids.indexOf(record.anchorId) !== -1 ? record.anchorId : null,
        anchorOffset: record.anchorOffset, left: record.left
      };
    });
    activeGroupKey = visibleGroups.some(function(group) { return group.key === state.activeGroupKey; }) ? state.activeGroupKey : null;
    groupScrollTop = state.scrollTop;
    groupScrollOffset = state.groupOffset;
    restoreGroupState(null);
    return true;
  }

  function activeRowIndex(group) {
    var state = rowPosition(group.key);
    var selected = group.indices.findIndex(function(index) { return mallCatalog[index].listing_id === state.activeId; });
    return selected >= 0 ? selected : Math.min(state.activeIndex, group.indices.length - 1);
  }

  function updateGroupButtons(row) {
    var group = visibleGroups.find(function(item) { return item.key === row.dataset.groupKey; });
    if (!group) return;
    var selected = activeRowIndex(group);
    row.querySelectorAll('.mall-group-nav').forEach(function(button) {
      button.disabled = selected < 0 || (button.dataset.groupStep === '-1' ? selected <= 0 : selected >= group.indices.length - 1);
    });
  }

  function rememberActiveTile(tile) {
    var track = tile.closest('.mall-field-group-track');
    if (!track) return;
    var state = rowPosition(track.dataset.groupKey);
    state.activeId = tile.dataset.listingId;
    state.activeIndex = Array.prototype.indexOf.call(track.querySelectorAll('.mall-tile'), tile);
    updateGroupButtons(track.closest('.mall-field-group'));
  }

  function focusGroupedTile(tile, alignRow) {
    if (!tile || tileField.closest('[inert]')) return;
    var track = tile.closest('.mall-field-group-track');
    var row = track.closest('.mall-field-group');
    tile.focus({ preventScroll: true });
    rememberActiveTile(tile);
    setTrackScroll(track, clampScroll(tile.offsetLeft, track.scrollWidth, track.clientWidth));
    rememberTrack(track);
    if (alignRow) {
      tileFieldWrapper.scrollTop = clampScroll(row.offsetTop, tileFieldWrapper.scrollHeight, tileFieldWrapper.clientHeight);
      rememberGroupScroll();
    }
  }

  function navigateGroupedTile(tile, key) {
    var group = groupForIndex(Number(tile.dataset.index));
    if (!group) return;
    var groupIndex = visibleGroups.indexOf(group);
    var itemIndex = group.indices.indexOf(Number(tile.dataset.index));
    var vertical = key === 'ArrowUp' || key === 'ArrowDown';
    if (vertical) {
      var step = key === 'ArrowDown' ? 1 : -1;
      do { groupIndex += step; } while (visibleGroups[groupIndex] && !visibleGroups[groupIndex].indices.length);
      group = visibleGroups[groupIndex];
      if (!group) return;
      itemIndex = Math.max(0, activeRowIndex(group));
    } else {
      itemIndex += key === 'ArrowRight' ? 1 : -1;
      if (itemIndex < 0 || itemIndex >= group.indices.length) return;
    }
    var row = groupElement(group.key);
    var target = row.querySelectorAll('.mall-tile')[itemIndex];
    focusGroupedTile(target, vertical);
  }

  function bindGroupedRows() {
    tileField.querySelectorAll('.mall-field-group-track').forEach(function(track) {
      track.addEventListener('scroll', function() {
        var programmatic = Number.isFinite(track._mallScrollTarget) && Math.abs(track.scrollLeft - track._mallScrollTarget) < 1;
        delete track._mallScrollTarget;
        rememberTrack(track, !programmatic);
      }, { passive: true });
    });
    tileField.querySelectorAll('.mall-group-nav').forEach(function(button) {
      button.addEventListener('click', function() {
        var row = button.closest('.mall-field-group');
        var group = visibleGroups.find(function(item) { return item.key === row.dataset.groupKey; });
        if (!group) return;
        var index = activeRowIndex(group) + Number(button.dataset.groupStep);
        if (index >= 0 && index < group.indices.length) focusGroupedTile(row.querySelectorAll('.mall-tile')[index], false);
      });
    });
  }

  /**
   * Enable drag-to-scroll on desktop for the wrapper
   * Uses custom implementation with tap guard (gesture-engine lacks 2D + guard)
   */
  function bindDragScroll() {
    if (!tileFieldWrapper) return;

    // Clean up previous instance
    if (dragScrollInstance && dragScrollInstance.destroy) {
      dragScrollInstance.destroy();
    }

    // Custom implementation: 2D scroll + tap guard + is-dragging class
    {
      var isDragging = false;
      var startX = 0;
      var startY = 0;
      var scrollStartX = 0;
      var scrollStartY = 0;
      var dragMoved = false;
      var dragTrack = null;
      var dragAxis = null;
      var horizontalTarget = null;

      function onMouseDown(e) {
        // Each row uses its own horizontal track. Geographic rows retain their
        // axis lock; ordinary category browsing keeps the shared two-axis drag.
        if (groupDefinitions !== null) {
          if (tileField.closest('[inert]') || e.target.closest('button, a, input, select, textarea, [contenteditable]')) return;
          dragTrack = e.target.closest('.mall-field-group-track');
        } else {
          if (e.target.closest('button, a, input, select, textarea')) return;
          dragTrack = null;
        }
        if (e.button !== 0) return;

        isDragging = true;
        dragMoved = false;
        dragAxis = null;
        startX = e.clientX;
        startY = e.clientY;
        horizontalTarget = groupDefinitions !== null
          ? (dragTrack || tileFieldWrapper)
          : (e.target.closest('.mall-category-track') || tileFieldWrapper);
        scrollStartX = horizontalTarget.scrollLeft;
        scrollStartY = tileFieldWrapper.scrollTop;
        if (groupDefinitions === null) {
          tileFieldWrapper.classList.add('is-dragging');
          e.preventDefault();
        }
      }

      function onMouseMove(e) {
        if (!isDragging) return;
        var dx = e.clientX - startX;
        var dy = e.clientY - startY;
        if (Math.abs(dx) > 5 || Math.abs(dy) > 5) {
          dragMoved = true;
          tapGuardActive = true;
          tileFieldWrapper.classList.add('is-dragging');
          if (!dragAxis) dragAxis = dragTrack && Math.abs(dx) > Math.abs(dy) ? 'x' : 'y';
        }
        if (groupDefinitions === null) {
          horizontalTarget.scrollLeft = scrollStartX - dx;
          tileFieldWrapper.scrollTop = scrollStartY - dy;
        } else if (dragMoved) {
          e.preventDefault();
          if (dragAxis === 'x') {
            dragTrack.scrollLeft = clampScroll(scrollStartX - dx, dragTrack.scrollWidth, dragTrack.clientWidth);
            rememberTrack(dragTrack, true);
          } else {
            tileFieldWrapper.scrollTop = clampScroll(scrollStartY - dy, tileFieldWrapper.scrollHeight, tileFieldWrapper.clientHeight);
            rememberGroupScroll();
          }
        }
      }

      function onMouseUp() {
        if (!isDragging) return;
        isDragging = false;
        tileFieldWrapper.classList.remove('is-dragging');
        // Brief guard to prevent tap after drag
        if (dragMoved) {
          setTimeout(function() { tapGuardActive = false; }, 100);
        } else {
          tapGuardActive = false;
        }
        dragTrack = null;
        dragAxis = null;
        horizontalTarget = null;
      }

      tileFieldWrapper.addEventListener('mousedown', onMouseDown);
      document.addEventListener('mousemove', onMouseMove);
      document.addEventListener('mouseup', onMouseUp);

      dragScrollInstance = {
        destroy: function() {
          tileFieldWrapper.removeEventListener('mousedown', onMouseDown);
          document.removeEventListener('mousemove', onMouseMove);
          document.removeEventListener('mouseup', onMouseUp);
        }
      };
    }
  }

  /**
   * Track scroll state for edge shadow indicators
   */
  function bindScrollState() {
    if (!tileFieldWrapper) return;

    function updateScrollState() {
      var canScrollUp = tileFieldWrapper.scrollTop > 10;
      var canScrollDown = tileFieldWrapper.scrollTop < (tileFieldWrapper.scrollHeight - tileFieldWrapper.clientHeight - 10);
      tileFieldWrapper.classList.toggle('can-scroll-up', canScrollUp);
      tileFieldWrapper.classList.toggle('can-scroll-down', canScrollDown);
      if (tileFieldWrapper.scrollTop > 0) advanceCatalogTail?.();
      if (groupDefinitions !== null) rememberGroupScroll();
      if (fixedVideoField && !scopedPlaybackPosition) fixedBrowsePosition = captureFixedPosition();
    }

    tileFieldWrapper.addEventListener('scroll', updateScrollState, { passive: true });
    // Initial check
    updateScrollState();
  }

  /**
   * Create collapse hint element (shown when in expanded mode)
   */
  function createCollapseHint() {
    if (entityPortraitField) return;
    collapseHint = document.createElement('div');
    collapseHint.className = 'mall-tile-field-collapse-hint';
    collapseHint.textContent = 'Pinch in to collapse';
    collapseHint.id = 'tileFieldCollapseHint';
    document.body.appendChild(collapseHint);
  }

  /**
   * Render the existing Mall tile interaction for a public property record.
   * Property identity belongs to a FoundUp; it is not a synthetic FoundUp ID.
   */
  function isPropertyListing(item) {
    return !!item && item.source_type === 'property_listing';
  }

  function propertyArea(value) {
    return typeof value === 'number' && Number.isFinite(value) && value >= 0
      ? value.toLocaleString('en-US') + ' m\u00b2' : 'Not stated';
  }

  function renderPropertyTile(item, index) {
    var name = item.name || item.title || 'House listing';
    var location = [item.locality || item.locality_ja, item.municipality, item.prefecture, item.country].filter(Boolean).join(' \u00b7 ');
    var price = typeof item.price_jpy === 'number' && Number.isFinite(item.price_jpy) && item.price_jpy >= 0
      ? '\u00a5' + item.price_jpy.toLocaleString('en-US') : item.price_status === 'negotiable' ? 'Price negotiable' : 'Price not stated';
    var condition = item.repair_level === 'major' ? 'Major repairs required' :
      item.repair_level === 'some' ? 'Some repairs required' :
      item.repair_level === 'none_reported' ? 'No repairs reported at source' : 'Repair needs not stated';
    var theme = /^[a-z0-9_-]+$/i.test(item.theme || '') ? item.theme : 'default';
    // Source photographs remain on their original listing. Ignore supplied video,
    // token, readiness, avatar and poster fields on property records.
    return '<article class="mall-tile non-video property-listing theme-' + theme + '" data-index="' + index +
      '" data-foundup-id="' + escapeAttr(item.foundup_id || '') + '" data-listing-id="' + escapeAttr(item.listing_id || '') +
      '" data-tile-type="property" tabindex="0" role="button" aria-haspopup="dialog" aria-label="' + escapeAttr(name + ', ' + price + ', ' + location) + '">' +
      '<span class="mall-property-photo-note">Photos at source</span>' +
      '<div class="mall-tile-inner">' +
        '<span class="mall-property-location">' + escapeHtml(location) + '</span>' +
        '<p class="mall-tile-name">' + escapeHtml(name) + '</p>' +
        '<strong class="mall-property-price">' + escapeHtml(price) + '</strong>' +
        '<span class="mall-property-area">Land ' + escapeHtml(propertyArea(item.land_area_m2)) + '</span>' +
        '<span class="mall-property-area">Building ' + escapeHtml(propertyArea(item.building_area_m2)) + '</span>' +
        '<span class="mall-property-condition">' + escapeHtml(condition) + '</span>' +
        '<span class="mall-property-open">View house details \u2197</span>' +
      '</div></article>';
  }

  function isEntityGrid() {
    return entityPortraitField && !fixedVideoField && !rootCanvasActive && expandedFoundUp === null &&
      groupDefinitions === null && layoutMode === 'grid';
  }

  function isEntityContainerScope() {
    return entityPortraitField && !fixedVideoField && (rootCanvasActive || expandedFoundUp !== null) &&
      Array.isArray(entityContainerChildren);
  }

  function activeContentFoundUpId() {
    return rootCanvasActive ? 'mall' : mallCatalog[expandedFoundUp]?.foundup_id || null;
  }

  function resetContentCollection() {
    contentCollectionEpoch++;
    entityContentCollection = 'all';
    entityContainerQuery = '';
    window.mallWaveRooms?.close?.();
  }

  function getContentScopeContext() {
    if (fractalGraph) {
      var currentId = activeLeafTileId || currentFocusTileId || fractalRootTileId;
      var node = fractalTiles[currentId];
      var owner = containmentContentOwner(currentId);
      // A shared, unowned component keeps its caller's containment scope. DAG
      // cross-links/imports never grant the target's room or team authority.
      if (!owner && currentId !== currentFocusTileId) owner = containmentContentOwner(currentFocusTileId);
      if (!owner) {
        for (var i = navigationStack.length - 1; i >= 0 && !owner; i--) {
          owner = containmentContentOwner(navigationStack[i].tileId);
        }
      }
      var context = { foundupId: owner || 'mall', tileId: currentId, level: navigationStack.length };
      var revision = node?.metadata?.source_inspection?.source_revision;
      if (typeof revision === 'string' && /^[a-f0-9]{40}$/.test(revision)) context.sourceRevision = revision;
      return context;
    }
    var fid = fixedVideoField ? mallCatalog[0]?.foundup_id : activeContentFoundUpId();
    return { foundupId: fid || 'mall', tileId: fid || 'mall', level: fid && fid !== 'mall' ? 1 : 0 };
  }

  function containmentContentOwner(tileId) {
    function canonical(id) {
      if (typeof id !== 'string' || !/^[a-z0-9][a-z0-9_-]{0,63}$/.test(id) ||
          ['mall', 'constructor', 'prototype', '__proto__'].includes(id)) return null;
      return fullCatalog.some(function(item) { return canonicalFoundUpId(item) === id; }) ||
        window.mallVideoProjection?.getRegisteredScope?.(id)?.canonicalDestination === true ? id : null;
    }
    var visited = new Set();
    for (var depth = 0; tileId && depth < 64 && !visited.has(tileId); depth++) {
      visited.add(tileId);
      var node = fractalTiles[tileId];
      if (!node) return null;
      var meta = node.metadata || {}, verified = meta.registry_verification || {};
      var candidates = [node.canonical_foundup_id, node.foundup_id, meta.canonical_foundup_id, meta.foundup_id,
        verified.canonical_foundup_id, verified.foundup_id];
      if (verified.owner_provenance === 'manifest_verified' && typeof verified.registry_id === 'string') {
        var moduleId = /^modules\/foundups\/([a-z0-9][a-z0-9_-]{0,63})$/.exec(verified.registry_id);
        if (moduleId) candidates.push(moduleId[1]);
      }
      var owners = Array.from(new Set(candidates.map(canonical).filter(Boolean)));
      if (owners.length) return owners.length === 1 ? owners[0] : null;
      tileId = typeof node.parent_tile_id === 'string' ? node.parent_tile_id : null;
    }
    return null;
  }

  // A collection is a view of this scope's approved children, never a second
  // directory or a grant to another FoundUp. The shell Canvas uses the same
  // public-document projection reader, and stays unavailable without approval.
  async function setContentCollection(collection, options) {
    options = options || {};
    if (!['all', 'documents', 'cases', 'canvas'].includes(collection) || !entityPortraitField || fixedVideoField || fractalGraph) return false;
    if (!isEntityContainerScope()) {
      if (collection === 'all') {
        resetContentCollection();
        clearFieldScope();
        return true;
      }
      if (collection !== 'canvas' && collection !== 'documents') return false;
      var rootIntent = ++contentCollectionEpoch;
      var scopeIntent = selectionEpoch;
      var ready = await hydrateEntityPublicDocs('mall', scopeIntent);
      if (!ready || rootIntent !== contentCollectionEpoch || scopeIntent !== selectionEpoch || isSelectedEntityScope()) return false;
      entityChildCaller = capturePlayerCaller({ foundup_id: 'mall' }, null);
      entityChildCaller.renderedCount = entityRenderedCount;
      rootCanvasReturnFocus = options.returnFocusTo?.isConnected ? options.returnFocusTo : null;
      rootCanvasActive = true;
      entityContainerChildren = getEntityContainerChildren({ foundup_id: 'mall' });
      entityContainerSource = 'public_docs';
      entityChildPushedHistory = false;
      if (!options.fromHistory && window.history?.pushState) {
        window.history.pushState(Object.assign({}, window.history.state || {}, { pfmallRootCanvas: true }), '');
        entityChildPushedHistory = true;
      }
    } else if (rootCanvasActive && collection === 'all') {
      returnEntityToMall();
      return true;
    }
    contentCollectionEpoch++;
    entityContentCollection = collection === 'canvas' ? 'documents' : collection;
    entityContainerQuery = '';
    renderTiles();
    bindInteractions();
    syncSelectedControls();
    if (tileFieldWrapper) tileFieldWrapper.scrollTop = 0;
    window.mallStateRestore?.save?.();
    return true;
  }

  function hasEntityChildren(item) {
    var fid = item && item.foundup_id;
    var registered = fid && window.mallVideoProjection?.getRegisteredScope?.(fid);
    return Boolean(entityPortraitField && fid && canonicalFoundUpId(item) === fid &&
      registered && registered.publicVideoScope === false &&
      registered.workspacePath === '/f/' + fid && item.routing_prefix === registered.workspacePath);
  }

  function localFixtureScope(context) {
    var location = window.location;
    if (!location || !['http:', 'https:'].includes(location.protocol) ||
        !['localhost', '127.0.0.1', '[::1]'].includes(location.hostname)) return null;
    function ownRecord(value, keys) {
      if (!value || typeof value !== 'object' || Array.isArray(value) || Object.getOwnPropertySymbols(value).length) return false;
      var proto = Object.getPrototypeOf(value);
      if (proto !== null && Object.getPrototypeOf(proto) !== null) return false;
      return Object.getOwnPropertyNames(value).every(function(key) {
        var descriptor = Object.getOwnPropertyDescriptor(value, key);
        return keys.includes(key) && descriptor && 'value' in descriptor;
      });
    }
    if (!ownRecord(context, ['foundupId', 'tileId', 'level']) ||
        typeof context.foundupId !== 'string' || !/^[a-z0-9][a-z0-9_-]{0,63}$/.test(context.foundupId) ||
        ['constructor', 'prototype', '__proto__'].includes(context.foundupId) ||
        context.tileId !== context.foundupId || context.level !== 1) return null;
    var record = fullCatalog.find(function(item) { return item.foundup_id === context.foundupId; });
    if (!hasEntityChildren(record)) return null;
    return { context: { foundupId: context.foundupId, tileId: context.tileId, level: 1 }, ownRecord: ownRecord };
  }

  // This local test seam supplies no membership, source-read or action grant.
  // It accepts text-only synthetic cases; documents still require projection approval.
  function registerLocalChildFixtures(context, children) {
    var scope = localFixtureScope(context);
    if (!scope || !Array.isArray(children) || children.length > 20) return false;
    var ids = new Set(), built = [];
    for (var child of children) {
      if (!scope.ownRecord(child, ['id', 'title', 'description']) ||
          typeof child.id !== 'string' || !/^[a-z0-9][a-z0-9_-]{0,39}$/.test(child.id) || ids.has(child.id) ||
          typeof child.title !== 'string' || !child.title.trim() || child.title.length > 120 ||
          (child.description !== undefined && (typeof child.description !== 'string' || child.description.length > 1000)) ||
          /https?:\/\/|docs\.google|drive\.google|Sentinel_/i.test(child.title + ' ' + (child.description || ''))) return false;
      ids.add(child.id);
      built.push({ foundup_id: context.foundupId + '_synth_case_' + child.id, parent_foundup_id: context.foundupId,
        name: child.title, title: child.title, description: child.description || '',
        category: 'civic', theme: context.foundupId, hero_label: 'TEST',
        launch_readiness: 'discoverable_only', badge_label: 'Synthetic test case', tagline: 'Local test fixture' });
    }
    localChildFixtures[context.foundupId] = { context: scope.context, children: built };
    if (isEntityContainerScope() && activeContentFoundUpId() === context.foundupId) {
      entityContainerChildren = getEntityContainerChildren({ foundup_id: context.foundupId });
      renderTiles(); bindInteractions();
    }
    return true;
  }

  function getEntityContainerChildren(item) {
    var fid = item && item.foundup_id;
    var docs = fid && Array.isArray(publicDocsCache[fid]) ? publicDocsCache[fid] : [];
    var fixture = fid && localChildFixtures[fid];
    var scope = fixture && localFixtureScope(fixture.context);
    var fixtures = scope && fixture.context.foundupId === fid && fixture.context.tileId === fid && fixture.context.level === 1
      ? fixture.children : [];
    return docs.concat(fixtures).map(function(child) { return Object.assign({}, child); });
  }

  function buildPublicDocChildTiles(payload) {
    if (!payload || !['MANIFEST_APPROVED_PUBLIC_GITHUB', 'SHELL_ALLOWLIST_APPROVED_PUBLIC_GITHUB'].includes(payload.approval_status) ||
        (payload.approval_status === 'SHELL_ALLOWLIST_APPROVED_PUBLIC_GITHUB' && (payload.foundup_id !== 'mall' || payload.scope_kind !== 'mall_shell')) ||
        !Array.isArray(payload.documents) || !payload.documents.length) {
      return null;
    }
    var fid = payload.foundup_id;
    var overview = payload.overview && typeof payload.overview === 'object' ? payload.overview : {};
    var missingSources = Array.isArray(payload.missing_sources) ? payload.missing_sources : [];
    var tiles = payload.documents.map(function(doc) {
      var kind = String(doc.kind || 'document');
      var hero = kind === 'skill' ? 'SKILL' : kind === 'roadmap' ? 'ROADMAP' : kind === 'implementation' ? 'API' : 'DOC';
      var badge = kind === 'skill' ? 'Read-only skill' : kind === 'roadmap' ? 'Public roadmap' : 'Public GitHub doc';
      return {
        foundup_id: doc.doc_id,
        parent_foundup_id: fid,
        name: doc.title || doc.doc_id,
        title: doc.title || doc.doc_id,
        category: 'civic',
        theme: fid === 'classaction' ? 'classaction' : 'default',
        hero_label: hero,
        launch_readiness: 'discoverable_only',
        badge_label: badge,
        tagline: doc.subtitle || doc.source_path || '',
        description: doc.execution_notice || 'Manifest-approved public GitHub documentation (read-only).',
        outcome: overview.outcome || '',
        solution: overview.solution || '',
        pain: overview.pain || '',
        public_doc: Object.assign({}, doc, {
          foundup_id: fid,
          approval_status: payload.approval_status,
          scope_kind: payload.scope_kind,
          overview: overview,
          missing_sources: missingSources
        })
      };
    });
    if (payload.locked_team_surface && typeof payload.locked_team_surface === 'object') {
      var locked = payload.locked_team_surface;
      tiles.push({
        foundup_id: locked.tile_id || (fid + '_team_surface'),
        parent_foundup_id: fid,
        name: locked.display_label || 'Team Workspace',
        title: locked.display_label || 'Team Workspace',
        category: 'civic',
        theme: fid === 'classaction' ? 'classaction' : 'default',
        hero_label: 'LOCKED',
        launch_readiness: 'discoverable_only',
        badge_label: 'Team role required',
        tagline: 'Separately granted FoundUp or site team role required',
        description: locked.policy_note || 'Private team material requires a separately granted FoundUp or site team role.',
        outcome: 'Signals a separate team surface without exposing any private titles, snippets, URLs, attachments, or indexed content.',
        solution: 'Routes through the single contextual Gate backed by fail-closed server-side role verification.',
        pain: 'Prevents ordinary membership, payment, or BYO compute from granting team access.',
        locked_team_surface: Object.assign({}, locked)
      });
    }
    return tiles;
  }

  async function hydrateEntityPublicDocs(foundupId, epoch) {
    if (typeof fetch !== 'function' || typeof foundupId !== 'string' || !/^[a-z0-9][a-z0-9_-]{0,63}$/.test(foundupId)) {
      return false;
    }
    if (Array.isArray(publicDocsCache[foundupId]) && publicDocsCache[foundupId].length) {
      return true;
    }
    try {
      var resp = await fetch('/member/discovery/docs/' + encodeURIComponent(foundupId) + '.public.json', {
        cache: 'no-store',
        credentials: 'omit'
      });
      if (!resp.ok) return false;
      var payload = await resp.json();
      if (payload?.foundup_id !== foundupId) return false;
      var built = buildPublicDocChildTiles(payload);
      if (!built || !built.length) return false;
      publicDocsCache[foundupId] = built;
      if (epoch !== selectionEpoch || !isEntityContainerScope() || activeContentFoundUpId() !== foundupId) {
        return true;
      }
      entityContainerChildren = getEntityContainerChildren({ foundup_id: foundupId });
      entityContainerSource = 'public_docs';
      renderTiles();
      bindInteractions();
      syncSelectedControls();
      return true;
    } catch (e) {
      return false;
    }
  }

  function openEntityChildItem(item, targetTile) {
    if (!item) return false;
    if (item.locked_team_surface) {
      return Boolean(window.mallVideoProjection?.showContextualGate?.({
        foundupId: item.parent_foundup_id || mallCatalog[expandedFoundUp]?.foundup_id || 'classaction',
        itemId: item.locked_team_surface.tile_id || item.foundup_id,
        itemTitle: item.title || item.name || 'Team Workspace',
        action: 'open_team_surface'
      }, false, targetTile || document.activeElement));
    }
    if (item.public_doc && typeof window.mallVideoPlayer?.open === 'function') {
      var parentId = item.parent_foundup_id || mallCatalog[expandedFoundUp]?.foundup_id || 'classaction';
      var docChildren = (entityContainerChildren || []).filter(function(child) { return Boolean(child && child.public_doc); });
      var docQueue = docChildren.map(function(child) {
        return {
          id: child.public_doc.doc_id,
          video_id: child.public_doc.doc_id,
          title: child.public_doc.title || child.title || child.foundup_id,
          public_doc: child.public_doc
        };
      });
      var startIdx = docQueue.findIndex(function(entry) { return entry.id === item.public_doc.doc_id; });
      if (startIdx < 0) startIdx = 0;
      window.mallVideoPlayer.open(parentId, docQueue, startIdx, {
        returnFocusTo: targetTile || null,
        autoplay: false
      });
      return true;
    }
    return false;
  }

  function getVisibleEntityContainerChildren() {
    if (!Array.isArray(entityContainerChildren)) return [];
    return entityContainerChildren.filter(function(child) {
      if (entityContentCollection === 'documents' && !child.public_doc) return false;
      if (entityContentCollection === 'cases' && !/_synth_case_/.test(child.foundup_id || '')) return false;
      if (/^(?:all\s+)?(?:research\s+)?papers?$/i.test(entityContainerQuery)) return child.public_doc?.collection === 'papers';
      return !entityContainerQuery || matchesCatalogQuery(child, entityContainerQuery);
    });
  }

  function getExpandedItems() {
    return isEntityContainerScope() ? getVisibleEntityContainerChildren() : getExpandedVideos();
  }

  function bindEntityChildHistory() {
    if (entityHistoryBound || typeof window === 'undefined' || typeof window.addEventListener !== 'function') return;
    entityHistoryBound = true;
    window.addEventListener('popstate', function() {
      if (!entityPortraitField) return;
      if (window.history?.state?.pfmallRootCanvas) {
        if (!rootCanvasActive) setContentCollection('canvas', { fromHistory: true });
        return;
      }
      var childState = window.history?.state?.pfmallEntityChild;
      if (childState && typeof childState.foundupId === 'string') {
        if (!isEntityContainerScope() || mallCatalog[expandedFoundUp]?.foundup_id !== childState.foundupId) {
          openEntityById(childState.foundupId, { pushHistory: false, fromHistory: true });
        }
      } else if (isEntityContainerScope()) {
        returnEntityToMall({ fromHistory: true });
      }
    });
  }

  function isSelectedEntityScope() {
    return entityPortraitField && !fixedVideoField && expandedFoundUp !== null;
  }

  function selectedDesktop() {
    return window.matchMedia?.('(min-width: 900px) and (hover: hover) and (pointer: fine)').matches === true;
  }

  function capturePlayerCaller(record, tile) {
    var bounds = tileFieldWrapper.getBoundingClientRect();
    return {
      foundupId: record.foundup_id || record.id,
      expandedId: expandedFoundUp === null ? null : mallCatalog[expandedFoundUp]?.foundup_id,
      videoId: tile?.dataset.videoId || null,
      scrollTop: tileFieldWrapper.scrollTop,
      scrollLeft: tileFieldWrapper.scrollLeft,
      offset: tile ? tile.getBoundingClientRect().top - bounds.top : null,
      rows: captureRowOffsets(),
      inlineOpen: tileFieldWrapper.classList.contains('member-inline-open'),
      fieldScope: currentFieldScope,
      projection: currentProjection,
      catalogEpoch: catalogEpoch,
      renderedCount: isEntityGrid() ? entityRenderedCount : 0
    };
  }

  function restorePlayerCaller(caller) {
    if (!caller || caller.catalogEpoch !== catalogEpoch) return null;
    // A zero-scroll desktop caller can already contain later catalog batches.
    // Restore those same cards before focus; pixels alone do not materialize them.
    if (isEntityGrid() && Number.isInteger(caller.renderedCount) && caller.renderedCount > entityRenderedCount) {
      renderTiles(Math.min(caller.renderedCount, mallCatalog.length));
    }
    var tile = null;
    if (fixedVideoField) {
      var queue = mallCatalog[0]?.videos || [];
      tile = getScopedTile(queue.findIndex(function(video) { return video.video_id === caller.videoId; }));
    } else if (caller.expandedId && expandedFoundUp !== null) {
      var lane = mallCatalog[expandedFoundUp];
      if (lane?.foundup_id === caller.expandedId) {
        var videoIndex = lane.videos.findIndex(function(video) { return video.video_id === caller.videoId; });
        if (videoIndex >= 0) tile = getTileElement(videoIndex);
      }
    } else {
      var index = mallCatalog.findIndex(function(item) { return (item.foundup_id || item.id) === caller.foundupId; });
      if (index >= 0) tile = getTileElement(index);
    }
    restoreRowOffsets(caller.rows);
    if (!restoreBrowsePosition(caller.scrollTop, caller.scrollLeft)) {
      tileFieldWrapper.scrollTo({ top: caller.scrollTop, left: caller.scrollLeft, behavior: 'instant' });
    }
    if (tile && Number.isFinite(caller.offset)) {
      var rect = tile.getBoundingClientRect();
      var bounds = tileFieldWrapper.getBoundingClientRect();
      if (rect.bottom <= bounds.top || rect.top >= bounds.bottom) {
        tileFieldWrapper.scrollTop += rect.top - bounds.top -
          Math.max(1 - rect.height, Math.min(caller.offset, bounds.height - 1));
      }
    }
    (tile || tileField.querySelector('.mall-tile'))?.focus({ preventScroll: true });
    return tile;
  }

  // One ephemeral caller belongs to the existing player session. The catalog,
  // pager and history owners remain authoritative; no second navigation stack.
  function preparePlayerReturn(record, tile, caller) {
    caller = caller || capturePlayerCaller(record, tile);
    playerCaller = caller;
    var foundupId = record.foundup_id || record.id;
    var historyView = { type: 'video', foundupId: foundupId, retainedPlayer: true };
    if (!fixedVideoField) window.mallStateRestore?.openView?.(historyView, caller);
    return {
      onReturnToMall: function(options) {
        if (caller.catalogEpoch !== catalogEpoch) return false;
        if (fixedVideoField) {
          scopedTheaterRequested = false;
          window.mallStateRestore?.setScopedPresentation?.('grid');
          syncScopedTiles();
        }
        if (isSelectedEntityScope()) {
          retainedLane = {
            record: mallCatalog[expandedFoundUp], epoch: selectionEpoch, catalogEpoch: catalogEpoch,
            scrollTop: tileFieldWrapper.scrollTop, scrollLeft: tileFieldWrapper.scrollLeft,
            renderedCount: fixedRenderedCount, sourceIndex: expandSourceIndex,
            sourceVisual: expandSourceVisual, browseScrollTop: browseScrollTop
          };
          if (!caller.expandedId) collapseFoundUp({ retainPlayback: true });
        }
        tileField.querySelector('.mall-tile[aria-current]')?.removeAttribute('aria-current');
        // Restore the caller's original snap/anchor condition as well as its
        // pixels. Enabling mandatory snap here shifts a lane captured while
        // Floating by the player's former clearance height.
        tileFieldWrapper.classList.toggle('member-inline-open', caller.inlineOpen === true);
        desktopInlineTile = null;
        var origin = restorePlayerCaller(caller);
        if (!options?.fromHistory) {
          if (fixedVideoField) {
            if (window.history.state?.[SCOPED_PLAYER_HISTORY] === foundupId) window.history.back();
          } else window.mallStateRestore?.closeView?.('video');
        }
        window.mallStateRestore?.save?.();
        return origin;
      },
      onResumeFromMall: function(options) {
        if (caller.catalogEpoch !== catalogEpoch ||
            !fullCatalog.some(function(item) { return (item.foundup_id || item.id) === foundupId; })) return false;
        if (!fixedVideoField && (currentFieldScope !== caller.fieldScope || currentProjection !== caller.projection)) {
          setFieldScope(caller.fieldScope);
          if (currentProjection !== caller.projection) setProjection(caller.projection, { preserveScope: true });
        }
        if (retainedLane) {
          if (retainedLane.epoch !== selectionEpoch || retainedLane.catalogEpoch !== catalogEpoch ||
              retainedLane.record.foundup_id !== foundupId) return false;
          var index = mallCatalog.findIndex(function(item) { return item.foundup_id === foundupId; });
          if (index < 0) return false;
          expandedFoundUp = index;
          expandSourceIndex = index;
          expandSourceVisual = retainedLane.sourceVisual;
          browseScrollTop = retainedLane.browseScrollTop;
          renderTiles();
          if (retainedLane.renderedCount > fixedRenderedCount) renderTiles(retainedLane.renderedCount);
          bindInteractions();
          tileFieldWrapper.scrollTo({ top: retainedLane.scrollTop, left: retainedLane.scrollLeft, behavior: 'instant' });
          syncSelectedControls();
        }
        var player = window.mallVideoPlayer;
        var currentId = player.getCurrentVideoId?.();
        var currentTile;
        if (fixedVideoField) {
          currentTile = getScopedTile(mallCatalog[0].videos.findIndex(function(video) { return video.video_id === currentId; }));
        } else if (isSelectedEntityScope()) {
          var lane = mallCatalog[expandedFoundUp];
          var currentIndex = lane.videos.findIndex(function(video) { return video.video_id === currentId; });
          currentTile = currentIndex < 0 ? null : getTileElement(currentIndex);
        } else {
          var currentIndex = mallCatalog.findIndex(function(item) { return (item.foundup_id || item.id) === foundupId; });
          currentTile = currentIndex < 0 ? null : getTileElement(currentIndex);
        }
        if (!currentTile) return false;
        retainedLane = null;
        currentTile.setAttribute('aria-current', 'true');
        if (!fixedVideoField) {
          desktopInlineTile = currentTile;
          tileFieldWrapper.classList.add('member-inline-open');
        }
        if (!options?.fromHistory) {
          if (fixedVideoField) pushScopedPlayerHistory(foundupId);
          else window.mallStateRestore?.openView?.(historyView, caller);
        }
        return currentTile;
      }
    };
  }

  function replaceCatalogPager(session) {
    if (catalogPager === (session || null)) return;
    catalogPager?.close();
    catalogPager = session || null;
    catalogLoad = null;
    catalogRefreshPending = false;
    catalogError = '';
    catalogEpoch++;
  }

  function syncSelectedControls() {
    if (!entityPortraitField) return;
    var selected = isSelectedEntityScope();
    var visible = selected || rootCanvasActive || pendingEntityId !== null;
    var header = document.querySelector('.mall-header');
    var logo = header?.querySelector('.mall-brand-minimal');
    if (logo && logo !== selectedLogo) {
      selectedLogo = logo;
      selectedLogoOriginal = { href: logo.getAttribute('href'), label: logo.getAttribute('aria-label') };
      logo.addEventListener('click', function(event) {
        if (entityPortraitField && (isSelectedEntityScope() || rootCanvasActive || pendingEntityId !== null)) {
          event.preventDefault();
          returnEntityToMall();
        }
      });
    }
    if (logo) {
      if (visible) {
        logo.setAttribute('href', 'https://play.foundups.com/');
        logo.setAttribute('aria-label', 'Return to Play Mall');
      } else {
        ['href', 'aria-label'].forEach(function(attribute) {
          var value = attribute === 'href' ? selectedLogoOriginal.href : selectedLogoOriginal.label;
          if (value === null) logo.removeAttribute(attribute);
          else logo.setAttribute(attribute, value);
        });
      }
    }
    if (!selectedControls && header) {
      selectedControls = document.createElement('div');
      selectedControls.className = 'mall-selected-controls';
      selectedControls.innerHTML = '<button type="button" data-selected-back>Back to Mall</button>' +
        '<span class="mall-selected-label" role="status"></span>' +
        '<button type="button" data-selected-watch>Watch</button>';
      header.appendChild(selectedControls);
      selectedControls.querySelector('[data-selected-back]').addEventListener('click', returnEntityToMall);
      selectedControls.querySelector('[data-selected-watch]').addEventListener('click', function() {
        var player = window.mallVideoPlayer;
        var index = player?.isOpen?.() ? player.getCurrentIndex() : selectedVideoIndex;
        openDesktopVideo(index, false, { autoplay: true });
      });
    }
    if (selectedControls) {
      var containerScope = isEntityContainerScope();
      selectedControls.hidden = !visible;
      header.classList.toggle('mall-selected-header', visible);
      var item = selected ? mallCatalog[expandedFoundUp] : fullCatalog.find(function(record) {
        return record.foundup_id === (pendingEntityId || pendingInitialEntityId);
      });
      selectedControls.querySelector('.mall-selected-label').textContent = (pendingEntityId || pendingInitialEntityId)
        ? 'Loading ' + (item?.name || item?.title || (pendingInitialEntityId === 'classaction' ? 'ClassAction' : 'videos')) + '…'
        : containerScope
          ? (rootCanvasActive ? 'Play FoundUps' : item?.name || item?.title || 'FoundUp') + ' · ' +
            (entityContentCollection === 'documents' ? 'Documents' : entityContentCollection === 'cases' ? 'Synthetic Cases' : 'All')
          : (item?.name || item?.title || 'Videos') + ' · Catalog order' + selectedNotice;
      selectedControls.querySelector('[data-selected-watch]').hidden = !selected || containerScope || pendingEntityId !== null || pendingInitialEntityId !== null;
    }
    tileFieldWrapper?.classList.toggle('mall-selected-video-wrapper', selected && !isEntityContainerScope());
    if (collapseHint) collapseHint.hidden = true;
    window.mallVideoPlayer?.syncFloatingGeometry?.();
  }

  function cancelEntitySelection() {
    var owned = isSelectedEntityScope() || rootCanvasActive || pendingEntityId !== null || retainedLane !== null;
    rootCanvasActive = false;
    resetContentCollection();
    retainedLane = null;
    playerCaller = null;
    entityContainerChildren = null;
    entityContainerSource = 'unavailable';
    entityPublicDocsReady = null;
    entityContainerQuery = '';
    entityChildCaller = null;
    entityChildPushedHistory = false;
    selectionEpoch++;
    selectionController?.abort();
    selectionController = null;
    videoPager?.close();
    videoPager = null;
    videoLoad = null;
    if (videoRecord) videoRecord.videos = [];
    videoRecord = null;
    pendingEntityId = null;
    pendingSelection = null;
    selectedNotice = '';
    selectedVideoIndex = 0;
    discoveryError = '';
    if (owned) window.mallVideoPlayer?.close?.({ restore: false });
  }

  function returnEntityToMall(options) {
    if (isEntityContainerScope()) {
      var returnControl = rootCanvasActive ? rootCanvasReturnFocus : null;
      rootCanvasReturnFocus = null;
      window.mallVideoPlayer?.close?.({ restore: false });
      var savedCaller = entityChildCaller;
      var pushedHistory = entityChildPushedHistory;
      var sourceId = mallCatalog[expandedFoundUp ?? expandSourceIndex]?.foundup_id;
      rootCanvasActive = false;
      resetContentCollection();
      entityContainerChildren = null;
      entityContainerSource = 'unavailable';
      entityPublicDocsReady = null;
      entityContainerQuery = '';
      entityChildCaller = null;
      entityChildPushedHistory = false;
      expandedFoundUp = null;
      expandSourceIndex = null;
      pendingEntityId = null;
      pendingInitialEntityId = null;
      if (catalogRefreshPending) {
        mallCatalog = filterByScope(currentFieldScope);
        originalOrder = mallCatalog.slice();
        mallCatalog = sortByProjection(currentProjection);
        catalogRefreshPending = false;
      }
      var sourceIdx = mallCatalog.findIndex(function(item) { return item.foundup_id === sourceId; });
      var minCount = sourceIdx >= 0 ? Math.ceil((sourceIdx + 1) / FIXED_VIDEO_BATCH) * FIXED_VIDEO_BATCH : FIXED_VIDEO_BATCH;
      var targetCount = Math.max(savedCaller?.renderedCount || 0, minCount);
      renderTiles();
      bindInteractions();
      if (targetCount > entityRenderedCount) {
        renderTiles(targetCount);
      }
      syncSelectedControls();
      var restoredTile = null;
      if (savedCaller && !savedCaller.directEntry) {
        if (tileFieldWrapper && tileFieldWrapper.style) {
          tileFieldWrapper.style.scrollSnapType = 'none';
        }
        restoredTile = restorePlayerCaller(savedCaller);
        if (tileFieldWrapper && Number.isFinite(savedCaller.scrollTop)) {
          var expectedTop = savedCaller.scrollTop;
          var expectedLeft = savedCaller.scrollLeft || 0;
          var wrapperRef = tileFieldWrapper;
          if (typeof requestAnimationFrame === 'function') {
            requestAnimationFrame(function() {
              if (!isEntityContainerScope() && wrapperRef.isConnected) {
                wrapperRef.scrollTo({ top: expectedTop, left: expectedLeft, behavior: 'instant' });
                requestAnimationFrame(function() {
                  if (wrapperRef.style) wrapperRef.style.scrollSnapType = '';
                });
              } else if (wrapperRef.style) {
                wrapperRef.style.scrollSnapType = '';
              }
            });
          } else if (wrapperRef.style) {
            wrapperRef.style.scrollSnapType = '';
          }
        }
      } else {
        restoredTile = sourceIdx < 0 ? null : getTileElement(sourceIdx);
        if (restoredTile && typeof restoredTile.scrollIntoView === 'function') {
          try { restoredTile.scrollIntoView({ block: 'center', behavior: 'instant' }); } catch (_e) { restoredTile.scrollIntoView({ block: 'center' }); }
        }
        (restoredTile || tileField.querySelector('.mall-tile'))?.focus({ preventScroll: true });
      }
      if (returnControl?.isConnected && !returnControl.closest?.('[hidden],[inert]') &&
          typeof returnControl.focus === 'function') returnControl.focus({ preventScroll: true });
      if (typeof document !== 'undefined') document.title = 'Play FoundUps Mall | FoundUPS';
      if (!options?.fromHistory && typeof window !== 'undefined' && window.history) {
        if (pushedHistory && typeof window.history.back === 'function') {
          window.history.back();
        } else if (typeof window.history.replaceState === 'function') {
          var homePath = window.mallVideoProjection?.hostScope?.(window.location) === 'classaction'
            ? '/member/?foundup=mall' : '/member/';
          var cleanState = Object.assign({}, window.history.state || {});
          delete cleanState.pfmallEntityChild;
          delete cleanState.pfmallRootCanvas;
          window.history.replaceState(cleanState, '', homePath);
        }
      }
      window.mallStateRestore?.save?.();
      return restoredTile;
    }
    if (window.mallVideoPlayer?.isOpen?.() && !window.mallVideoPlayer.isMallHidden?.()) {
      return window.mallVideoPlayer.returnToMall?.();
    }
    var sourceId = mallCatalog[expandedFoundUp ?? expandSourceIndex]?.foundup_id;
    if (isSelectedEntityScope()) collapseFoundUp();
    else cancelEntitySelection();
    syncSelectedControls();
    var source = mallCatalog.findIndex(function(item) { return item.foundup_id === sourceId; });
    var tile = source < 0 ? null : getTileElement(source);
    tile?.focus({ preventScroll: true });
    window.mallStateRestore?.save?.();
  }

  async function loadCatalogPage() {
    if (!catalogPager?.hasMore) return [];
    if (catalogLoad) return catalogLoad;
    var session = catalogPager;
    var epoch = catalogEpoch;
    catalogLoad = (async function() {
      try {
        var batch = await session.loadNext();
        if (session !== catalogPager || epoch !== catalogEpoch) return [];
        catalogError = '';
        batch.forEach(function(item) {
          if (!fullCatalog.some(function(existing) { return existing.foundup_id === item.foundup_id; })) fullCatalog.push(item);
        });
        window.mallPlanes?.setCatalog?.(fullCatalog);
        if (isSelectedEntityScope()) catalogRefreshPending = true;
        else if (pendingInitialEntityId !== null) {
          catalogRefreshPending = false;
          mallCatalog = filterByScope(currentFieldScope);
          originalOrder = mallCatalog.slice();
          mallCatalog = sortByProjection(currentProjection);
        } else {
          catalogRefreshPending = false;
          var canAppend = currentFieldScope === null && currentProjection === 'default';
          mallCatalog = filterByScope(currentFieldScope);
          originalOrder = mallCatalog.slice();
          mallCatalog = sortByProjection(currentProjection);
          if (canAppend) renderTiles(entityRenderedCount + FIXED_VIDEO_BATCH);
          else { renderTiles(); bindInteractions(); }
        }
        return batch;
      } catch (error) {
        if (session === catalogPager && error.name !== 'AbortError') {
          catalogError = 'Could not load the next cards. Use Load more cards to retry.';
          if (!isSelectedEntityScope() && pendingInitialEntityId === null) {
            tileField.querySelector('.mall-video-grid-tail')?.remove();
            renderFixedTail(mallCatalog.length, true, FIXED_VIDEO_BATCH);
          }
        }
        return [];
      } finally { if (session === catalogPager && epoch === catalogEpoch) catalogLoad = null; }
    })();
    return catalogLoad;
  }

  async function loadSelectedPage() {
    if (window.mallVideoPlayer?.isMallHidden?.()) return [];
    if (!isSelectedEntityScope() || !videoPager?.hasMore) return [];
    if (videoLoad) return videoLoad;
    var session = videoPager;
    var epoch = selectionEpoch;
    var lane = mallCatalog[expandedFoundUp];
    videoLoad = (async function() {
      try {
        var batch = await session.loadNext();
        if (session !== videoPager || epoch !== selectionEpoch ||
            (!isSelectedEntityScope() && retainedLane?.record !== lane)) return [];
        discoveryError = '';
        var additions = batch.filter(function(video) {
          return !lane.videos.some(function(existing) { return existing.video_id === video.video_id; });
        });
        lane.videos.push.apply(lane.videos, additions);
        if (!window.mallVideoPlayer?.isMallHidden?.()) {
          renderTiles(fixedRenderedCount + FIXED_VIDEO_BATCH);
          window.mallVideoPlayer?.refreshQueue?.();
        }
        return additions;
      } catch (error) {
        if (session === videoPager && error.name !== 'AbortError') {
          discoveryError = 'Could not load the next videos. Use Load more videos to retry.';
          if (!window.mallVideoPlayer?.isMallHidden?.()) {
            tileField.querySelector('.mall-video-grid-tail')?.remove();
            renderFixedTail(lane.videos.length, false, FIXED_VIDEO_BATCH);
          }
        }
        return [];
      } finally { if (session === videoPager && epoch === selectionEpoch) videoLoad = null; }
    })();
    return videoLoad;
  }

  async function openEntityVideos(index, options) {
    var record = mallCatalog[index];
    if (!entityPortraitField || !record || isPropertyListing(record)) return false;
    if (window.mallVideoPlayer?.isMallHidden?.() && window.mallVideoPlayer.getFoundUpId?.() === record.foundup_id) {
      return window.mallVideoPlayer.resumeFromMall({ tileActivation: options?.tileActivation === true, autoplay: options?.autoplay !== false });
    }
    if (isSelectedEntityScope() && expandedFoundUp === index) {
      return openDesktopVideo(0, options?.immersive === true, {
        autoplay: options?.autoplay !== false, tileActivation: options?.tileActivation === true
      });
    }
    if (pendingEntityId === record.foundup_id && pendingSelection) return pendingSelection;
    if (!record.videos?.length && !record.video_pages?.catalog) {
      if (pendingEntityId === record.foundup_id) {
        cancelEntitySelection();
        syncSelectedControls();
      }
      return false;
    }
    if (isSelectedEntityScope()) collapseFoundUp();
    var callerIndex = mallCatalog.findIndex(function(item) { return item.foundup_id === record.foundup_id; });
    if (callerIndex < 0) return false;
    var caller = capturePlayerCaller(record, getTileElement(callerIndex));
    cancelEntitySelection();
    var epoch = selectionEpoch;
    var controller = new AbortController();
    selectionController = controller;
    pendingEntityId = record.foundup_id;
    discoveryError = '';
    syncSelectedControls();
    pendingSelection = (async function() {
      try {
        if (record.video_pages?.catalog) {
          var session = await window.mallDiscoveryPager.openVideos(record, 'catalog', { signal: controller.signal });
          if (controller.signal.aborted || epoch !== selectionEpoch) { session.close(); return false; }
          videoPager = session;
          videoRecord = record;
          record.videos = session.items.slice();
        }
        if (controller.signal.aborted || epoch !== selectionEpoch || !record.videos?.length) return false;
        index = mallCatalog.findIndex(function(item) { return item.foundup_id === record.foundup_id; });
        if (index < 0) { cancelEntitySelection(); syncSelectedControls(); return false; }
        pendingEntityId = null;
        expandFoundUp(index);
        browseScrollTop = caller.scrollTop;
        tileFieldWrapper.scrollTop = 0;
        var selectedIndex = options?.videoId ? record.videos.findIndex(function(video) {
          return video.video_id === options.videoId;
        }) : 0;
        if (selectedIndex < 0) {
          selectedIndex = 0;
          selectedNotice = ' · Previous video is outside the loaded page; showing its first video.';
        }
        selectedVideoIndex = selectedIndex;
        syncSelectedControls();
        openDesktopVideo(selectedIndex, options?.immersive === true, {
          autoplay: options?.autoplay !== false, queueQuery: options?.queueQuery,
          tileActivation: options?.tileActivation === true, caller: caller,
          interactiveId: options?.interactiveId
        });
        window.mallStateRestore?.save?.();
        return true;
      } catch (error) {
        if (epoch === selectionEpoch && error.name !== 'AbortError') {
          pendingEntityId = null;
          discoveryError = 'Could not load videos. Select the card to retry.';
          syncSelectedControls();
          renderTiles(); bindInteractions();
        }
        return false;
      } finally { if (epoch === selectionEpoch) pendingSelection = null; }
    })();
    return pendingSelection;
  }

  function openEntityChildren(index, options) {
    options = options || {};
    var record = mallCatalog[index];
    if (!entityPortraitField || !record || !hasEntityChildren(record)) return false;
    selectionEpoch++;
    rootCanvasActive = false;
    resetContentCollection();
    var minRendered = Math.ceil((index + 1) / FIXED_VIDEO_BATCH) * FIXED_VIDEO_BATCH;
    var caller = options.directEntry
      ? {
          foundupId: record.foundup_id,
          directEntry: true,
          scrollTop: 0,
          scrollLeft: 0,
          offset: null,
          renderedCount: minRendered,
          fieldScope: currentFieldScope,
          projection: currentProjection,
          catalogEpoch: catalogEpoch
        }
      : capturePlayerCaller(record, getTileElement(index));
    caller.renderedCount = Math.max(entityRenderedCount || 0, minRendered);
    pendingInitialEntityId = null;
    pendingEntityId = null;
    entityChildCaller = caller;
    entityContainerChildren = getEntityContainerChildren(record);
    entityContainerSource = (record.foundup_id && Array.isArray(publicDocsCache[record.foundup_id]) && publicDocsCache[record.foundup_id].length)
      ? 'public_docs' : 'unavailable';
    entityContainerQuery = '';
    expandedFoundUp = index;
    expandSourceIndex = index;
    browseScrollTop = caller.scrollTop || 0;
    entityChildPushedHistory = false;
    var docsEpoch = selectionEpoch;
    entityPublicDocsReady = hydrateEntityPublicDocs(record.foundup_id, docsEpoch);

    if (options.pushHistory !== false && !options.directEntry && !options.fromHistory &&
        typeof window !== 'undefined' && window.history && typeof window.history.pushState === 'function') {
      var prior = window.history.state || {};
      if (!prior.pfmallEntityChild && typeof window.history.replaceState === 'function') {
        window.history.replaceState(Object.assign({}, prior, {
          pfmallEntityRoot: { foundupId: record.foundup_id, scrollTop: caller.scrollTop || 0 }
        }), '');
      }
      var nextState = Object.assign({}, window.history.state || {}, {
        pfmallEntityChild: { foundupId: record.foundup_id }
      });
      window.history.pushState(nextState, '', '/member/?foundup=' + encodeURIComponent(record.foundup_id));
      entityChildPushedHistory = true;
    }

    if (typeof document !== 'undefined') {
      document.title = (record.name || record.title || 'FoundUp') + ' | Play FoundUps Mall';
    }
    renderTiles();
    bindInteractions();
    if (tileFieldWrapper) {
      tileFieldWrapper.scrollTop = 0;
      tileFieldWrapper.scrollLeft = 0;
    }
    syncSelectedControls();
    tileField.querySelector('.mall-tile')?.focus({ preventScroll: true });
    return true;
  }

  function matchesFoundUpId(item, targetId) {
    return Boolean(item && targetId && (item.foundup_id === targetId || canonicalFoundUpId(item) === targetId));
  }

  function focusEntityCard(targetId) {
    if (!entityPortraitField || typeof targetId !== 'string') return false;
    var index = mallCatalog.findIndex(function(item) { return matchesFoundUpId(item, targetId); });
    if (index < 0) return false;
    if (index >= entityRenderedCount) {
      renderTiles(Math.ceil((index + 1) / FIXED_VIDEO_BATCH) * FIXED_VIDEO_BATCH);
      bindInteractions();
    }
    var tile = getTileElement(index);
    if (!tile) return false;
    tile.scrollIntoView?.({ block: 'center' });
    if (tile.querySelector?.('.mall-card-back')) {
      setCardFlipped(tile, true, { pinned: true });
      var targetControl = tile.querySelector('.mall-card-enter, .mall-card-flip-back');
      if (targetControl && typeof targetControl.focus === 'function') {
        targetControl.focus({ preventScroll: true });
      } else {
        tile.focus?.({ preventScroll: true });
      }
    } else {
      tile.focus?.({ preventScroll: true });
    }
    return true;
  }

  async function openEntityById(foundupId, options) {
    if (!entityPortraitField || typeof foundupId !== 'string') return false;
    var missing = !fullCatalog.some(function(item) { return matchesFoundUpId(item, foundupId); });
    if (missing) {
      if (isSelectedEntityScope()) collapseFoundUp();
      else cancelEntitySelection();
      pendingEntityId = foundupId;
      syncSelectedControls();
    }
    var intent = selectionEpoch;
    var catalogIntent = catalogEpoch;
    while (!fullCatalog.some(function(item) { return matchesFoundUpId(item, foundupId); }) && catalogPager?.hasMore) {
      var batch = await loadCatalogPage();
      if (selectionEpoch !== intent || catalogEpoch !== catalogIntent) return false;
      if (!batch.length) { pendingEntityId = null; syncSelectedControls(); return false; }
    }
    if (selectionEpoch !== intent || catalogEpoch !== catalogIntent) return false;
    var index = mallCatalog.findIndex(function(item) { return matchesFoundUpId(item, foundupId); });
    if (index < 0) { pendingEntityId = null; syncSelectedControls(); return false; }
    if (hasEntityChildren(mallCatalog[index])) {
      var opened = openEntityChildren(index, options);
      if (opened && entityPublicDocsReady) {
        await entityPublicDocsReady;
      }
      return opened;
    }
    return openEntityVideos(index, options);
  }

  // Catalog mappings are explicit registry evidence. A channel/profile ID is not
  // a FoundUp identity merely because it can be formatted as a route.
  function canonicalFoundUpId(item) {
    var identifier = item && item.canonical_foundup_id;
    return typeof identifier === 'string' && /^[a-z0-9][a-z0-9_-]{0,63}$/i.test(identifier) &&
      !['__proto__', 'constructor', 'prototype'].includes(identifier) ? identifier : null;
  }

  function validPublicHttpUrl(value) {
    if (typeof value !== 'string' || !value || /[\u0000-\u0020\\]/.test(value)) return '';
    try {
      var parsed = new URL(value);
      return parsed.protocol === 'https:' && parsed.hostname && !parsed.username && !parsed.password ? parsed.href : '';
    } catch (e) {
      return '';
    }
  }

  function publicLaunchLabel(item) {
    var fid = item && item.foundup_id;
    if (fid === 'autopost') return 'Enter AutoPost \u2197';
    if (fid === 'science_swarm') return 'Enter Science Swarm \u2197';
    if (fid === 'hpc') return 'Open HPC Shorts \u2197';
    if (fid === 'esingularity_001') return 'Open eSingularity.ai \u2197';
    if (item && (String(item.category || '').toLowerCase() === 'marketplace' || fid === 'gotjunk_001')) return 'Open Shop \u2197';
    if (item && item.source_type === 'github_repo') return 'View Repo \u2197';
    if (item && item.launch_readiness === 'discoverable_only') return 'Project Info \u2197';
    return 'Open Preview \u2197';
  }

  function openNonVideoFoundUpDetail(index) {
    var item = mallCatalog[index];
    if (!item) return;
    if (isEntityGrid() && item.discovery_kind === 'candidate') {
      var candidateTile = getTileElement(index);
      if (candidateTile) setCardFlipped(candidateTile, true, { pinned: true });
      return;
    }
    var foundupId = item.foundup_id || item.id;
    if (desktopInlineTile && !window.mallVideoPlayer?.isTucked?.() && !window.mallVideoPlayer?.isMallHidden?.()) window.mallVideoPlayer.close();
    if (foundupId && window.mallPlanes && typeof window.mallPlanes.openFoundUpById === 'function') {
      window.mallPlanes.openFoundUpById(foundupId);
      return;
    }
    if (foundupId) navigateToFoundUp(foundupId);
  }

  function stepMallBlock(direction) {
    if (!tileFieldWrapper || fixedVideoField || groupDefinitions !== null || expandedFoundUp !== null || fractalGraph) return;
    var step = Math.max(240, Math.round(((tileFieldWrapper.clientHeight || (typeof window !== 'undefined' && window.innerHeight)) || 640) * 0.72));
    var delta = (direction < 0 ? -1 : 1) * step;
    if (delta > 0 && isEntityGrid() && catalogPager?.hasMore &&
        ((tileFieldWrapper.scrollTop || 0) + (tileFieldWrapper.clientHeight || 0) >= (tileFieldWrapper.scrollHeight || 0) - step)) {
      loadCatalogPage();
    }
    if (typeof tileFieldWrapper.scrollBy === 'function') {
      tileFieldWrapper.scrollBy({ top: delta, behavior: prefersReducedMotion() ? 'auto' : 'smooth' });
    } else {
      tileFieldWrapper.scrollTop = clampScroll((tileFieldWrapper.scrollTop || 0) + delta, tileFieldWrapper.scrollHeight || 0, tileFieldWrapper.clientHeight || 0);
    }
  }

  function syncDesktopBlockNav() {
    if (!desktopBlockNav) return;
    var suppressForFractal = !!(fractalGraph || (desktopBlockNav.dataset && desktopBlockNav.dataset.fractalSuppressed === '1'));
    desktopBlockNav.hidden = suppressForFractal || fixedVideoField || groupDefinitions !== null || expandedFoundUp !== null || !mallCatalog.length;
  }

  function ensureDesktopBlockNav() {
    if (typeof document === 'undefined' || typeof document.querySelector !== 'function') return null;
    var hostShell = document.querySelector('.mall-shell');
    if (!hostShell) return desktopBlockNav;
    if (desktopBlockNav) {
      syncDesktopBlockNav();
      return desktopBlockNav;
    }
    var nav = typeof hostShell.querySelector === 'function' ? hostShell.querySelector('.mall-desktop-block-nav') : null;
    if (!nav && typeof document.createElement === 'function') {
      nav = document.createElement('div');
      nav.className = 'mall-desktop-block-nav';
      nav.setAttribute('aria-label', 'Mall block navigation');
      nav.innerHTML =
        '<button type="button" class="mall-block-step-btn" data-mall-block-step="-1" aria-label="Previous block" title="Previous block">\u25c0</button>' +
        '<button type="button" class="mall-block-step-btn" data-mall-block-step="1" aria-label="Next block" title="Next block">\u25b6</button>';
      hostShell.appendChild(nav);
    }
    if (!nav) return null;
    if (nav.dataset && !nav.dataset.blockNavBound && typeof nav.querySelectorAll === 'function') {
      nav.dataset.blockNavBound = '1';
      nav.querySelectorAll('[data-mall-block-step]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          stepMallBlock(Number((btn.dataset && btn.dataset.mallBlockStep) || 1));
        });
      });
    }
    desktopBlockNav = nav;
    syncDesktopBlockNav();
    return desktopBlockNav;
  }

  function bindBlockSwipe() {
    if (!tileFieldWrapper || !tileFieldWrapper.dataset || tileFieldWrapper.dataset.blockSwipeBound) return;
    tileFieldWrapper.dataset.blockSwipeBound = '1';
    var startX = 0;
    var startY = 0;
    var swipeActive = false;
    tileFieldWrapper.addEventListener('touchstart', function(e) {
      if (fixedVideoField || groupDefinitions !== null || layoutMode !== 'grid' || expandedFoundUp !== null || activeFlippedTile || fractalGraph) {
        swipeActive = false;
        return;
      }
      if (!e.touches || e.touches.length !== 1 || (e.target && typeof e.target.closest === 'function' && e.target.closest('.mall-card-back, .mall-field-group-track, .mall-category-track'))) {
        swipeActive = false;
        return;
      }
      startX = e.touches[0].clientX;
      startY = e.touches[0].clientY;
      swipeActive = true;
    }, { passive: true });
    tileFieldWrapper.addEventListener('touchend', function(e) {
      if (!swipeActive) return;
      swipeActive = false;
      if (e.touches && e.touches.length > 0) return;
      if (!e.changedTouches || e.changedTouches.length !== 1) return;
      var dx = e.changedTouches[0].clientX - startX;
      var dy = e.changedTouches[0].clientY - startY;
      if (Math.abs(dx) > 64 && Math.abs(dx) > Math.abs(dy) * 1.6) {
        // Swipe LEFT advances next block; swipe RIGHT returns previous block
        stepMallBlock(dx < 0 ? 1 : -1);
      }
    }, { passive: true });
    tileFieldWrapper.addEventListener('touchcancel', function() { swipeActive = false; }, { passive: true });
  }

  function renderCardBack(item, index, canonical, cardHasVideos) {
    var name = item.name || item.title || 'Untitled source';
    var candidate = item.discovery_kind === 'candidate';
    var watchInMall = canonical === 'hpc' && isEntityGrid() && typeof window.mallVideoProjection?.loadPublicVideoProjection === 'function';
    var sourceLabel = item.source_type === 'linkedin_profile' ? 'Source profile' : 'Source channel';
    var kind = canonical ? 'FoundUp' : sourceLabel + ' · not a canonical FoundUp';
    var pitch = item.one_sentence_pitch || item.tagline || 'No public pitch provided.';
    var description = item.description || 'No public description provided.';
    var entitySub = (item.entity && item.entity !== name && item.entity !== (item.title || ''))
      ? '<p class="mall-card-kind">' + escapeHtml(item.entity) + '</p>' : '';
    var osp = ['outcome', 'solution', 'pain'].filter(function(key) { return item[key]; }).map(function(key) {
      return '<div class="mall-tile-osp-row"><span class="mall-tile-osp-kicker osp-' + key + '">' +
        key.charAt(0).toUpperCase() + key.slice(1) + '</span><p>' + escapeHtml(item[key]) + '</p></div>';
    }).join('');
    if (candidate) kind = 'Project candidate · canonical registration unverified';
    var stage = canonical || candidate ? 'Stage: ' + (item.lifecycle_stage || 'not supplied') +
      ' · ' + (item.launch_readiness || 'readiness not supplied').replace(/_/g, ' ') : '';
    var publicUrl = (!candidate) ? (validPublicHttpUrl(item.external_url) || validPublicHttpUrl(item.public_poc_url)) : '';
    var scoreTargetId = canonical || (typeof item.foundup_id === 'string' ? item.foundup_id : '');
    var scoreHtml = scoreTargetId
      ? '<div class="mall-card-score" data-score-foundup-id="' + escapeAttr(scoreTargetId) + '">' +
          (window.mallPlanes?.formatScoreSummaryHtml
            ? window.mallPlanes.formatScoreSummaryHtml(scoreTargetId)
            : '<div class="fv-score-block" data-score-foundup-id="' + escapeAttr(scoreTargetId) + '" data-score-status="unknown"><div class="fv-score-head"><span class="fv-score-title">Scope Overlay</span><span class="fv-score-status fv-score-unknown">Unknown</span></div></div>') +
        '</div>'
      : '';
    var backExpandBtn = (!candidate && !cardHasVideos)
      ? '<button type="button" class="mall-card-expand-detail" data-expand-foundup="1" aria-label="' +
        escapeAttr('Expand ' + name + ' full details') + '" title="Expand full details (or pinch out)">\u2922</button>'
      : '';
    return '<section class="mall-card-back" id="mall-card-about-' + index + '" role="group" aria-label="' +
      escapeAttr('About ' + name) + '" hidden inert>' +
      '<div class="mall-card-back-bar">' +
        '<button type="button" class="mall-card-flip-back">Back to portrait</button>' +
        backExpandBtn +
      '</div>' +
      '<h3>' + escapeHtml(name) + '</h3>' +
      entitySub +
      '<p class="mall-card-kind">' + escapeHtml(kind) + '</p>' +
      '<p class="mall-card-pitch"><strong>Pitch</strong> ' + escapeHtml(pitch) + '</p>' +
      '<p>' + escapeHtml(description) + '</p>' +
      osp +
      scoreHtml +
      (stage ? '<p class="mall-card-stage">' + escapeHtml(stage) + '</p>' : '') +
      (item.entry_copy ? '<p>' + escapeHtml(item.entry_copy) + '</p>' : '') +
      (candidate && item.public_plan_url === 'https://github.com/FOUNDUPS/Foundups-Agent/blob/72a3182c70974f0523be91d5ce4bd32808d824bc/modules/foundups/docs/PFMALL_OPPORTUNITY_INSTANCE_MODEL.md'
        ? '<a class="mall-card-plan" href="' + escapeAttr(item.public_plan_url) + '" target="_blank" rel="noopener noreferrer">Read public plan (new tab)</a>' : '') +
      ((watchInMall || item.videos?.length || item.video_pages?.catalog) ? '<button type="button" class="mall-tile-osp-play"' + (watchInMall ? ' data-watch-in-mall="hpc"' : '') + '>' + (watchInMall ? 'Watch in Mall' : 'Play queue') + '</button>' : '') +
      (canonical === 'eduit' ? '<button type="button" class="mall-tile-interactive-launch" data-interactive-foundup="eduit" data-interactive-id="games">Open EDUIT Games</button><button type="button" class="mall-tile-interactive-launch" data-interactive-foundup="eduit" data-interactive-id="sumophonics">Play Sumo Phonics</button>' : '') +
      (publicUrl ? '<a class="mall-card-public-launch" data-public-launch-id="' + escapeAttr(item.foundup_id || '') +
        '" href="' + escapeAttr(publicUrl) + '" target="_blank" rel="noopener noreferrer">' + escapeHtml(publicLaunchLabel(item)) + '</a>' : '') +
      (canonical ? '<button type="button" class="mall-card-enter" data-canonical-foundup-id="' +
        escapeAttr(canonical) + '">Enter FoundUp · Member Portal</button>' : '') +
      '</section>';
  }

  function refreshCardScoreViews(root) {
    var container = root || tileField;
    if (!container || typeof container.querySelectorAll !== 'function' || !window.mallPlanes?.formatScoreSummaryHtml) return;
    var nodes = container.querySelectorAll('.mall-card-score[data-score-foundup-id]');
    for (var i = 0; i < nodes.length; i++) {
      var fid = nodes[i].getAttribute?.('data-score-foundup-id') || nodes[i].dataset?.scoreFoundupId || '';
      if (fid) nodes[i].innerHTML = window.mallPlanes.formatScoreSummaryHtml(fid);
    }
  }

  function setCardFlipped(tile, flipped, options) {
    if (!tile || typeof tile.querySelector !== 'function') return false;
    var front = tile.querySelector('.mall-card-front');
    var back = tile.querySelector('.mall-card-back');
    if (!front || !back) return false;
    flipped = !!flipped;
    if (flipped && activeFlippedTile && activeFlippedTile !== tile) {
      setCardFlipped(activeFlippedTile, false, { focus: false });
    }
    if (flipped) refreshCardScoreViews(tile);
    if (tile.classList) tile.classList.toggle('is-card-flipped', flipped);
    if (tile.dataset) {
      if (flipped && options && options.pinned) tile.dataset.flipPinned = '1';
      else if (!flipped || (options && options.pinned === false)) delete tile.dataset.flipPinned;
    }
    tile.tabIndex = flipped ? -1 : 0;
    front.hidden = front.inert = flipped;
    back.hidden = back.inert = !flipped;
    if (typeof front.setAttribute === 'function') {
      if (flipped) front.setAttribute('hidden', '');
      else if (typeof front.removeAttribute === 'function') front.removeAttribute('hidden');
    }
    if (typeof back.setAttribute === 'function') {
      if (flipped && typeof back.removeAttribute === 'function') back.removeAttribute('hidden');
      else if (!flipped) back.setAttribute('hidden', '');
    }
    var trigger = front.querySelector('.mall-card-flip');
    if (trigger && typeof trigger.setAttribute === 'function') {
      trigger.setAttribute('aria-expanded', String(flipped));
    }
    activeFlippedTile = flipped ? tile : (activeFlippedTile === tile ? null : activeFlippedTile);
    if (!options || options.focus !== false) {
      var targetFocus = flipped ? back.querySelector('.mall-card-flip-back') : trigger;
      if (targetFocus && typeof targetFocus.focus === 'function') {
        try { targetFocus.focus({ preventScroll: true }); } catch (_e) { targetFocus.focus(); }
      }
    }
    return flipped;
  }

  function setTileFlipped(tile, flipped, options) {
    if (!tile) return false;
    var hasClass = !!(tile.classList && tile.classList.contains('is-card-flipped'));
    var next = typeof flipped === 'boolean' ? flipped : !hasClass;
    return setCardFlipped(tile, next, options);
  }

  function bindCardFlipGestures(tile) {
    if (!tile || typeof tile.querySelector !== 'function') return null;
    var hasOspBack = !!tile.querySelector('.mall-card-back');
    var hoverTimer = null;
    var holdTimer = null;
    var holdTriggered = false;
    var holdStartX = 0;
    var holdStartY = 0;

    if (hasOspBack) {
      tile.addEventListener('pointerenter', function(e) {
        if (e && e.pointerType !== 'mouse') return;
        clearTimeout(hoverTimer);
        hoverTimer = setTimeout(function() {
          var activeEl = typeof document !== 'undefined' ? document.activeElement : null;
          var tileContainsActive = activeEl && typeof tile.contains === 'function' && tile.contains(activeEl);
          var prevContainsActive = activeEl && activeFlippedTile && typeof activeFlippedTile.contains === 'function' && activeFlippedTile.contains(activeEl);
          if (!tapGuardActive && tile.isConnected !== false && !tileContainsActive && !prevContainsActive) {
            setTileFlipped(tile, true, { focus: false });
          }
        }, HOVER_FLIP_DELAY_MS);
      });
      tile.addEventListener('pointerleave', function(e) {
        if (e && e.pointerType !== 'mouse') return;
        clearTimeout(hoverTimer);
        hoverTimer = null;
        var activeEl = typeof document !== 'undefined' ? document.activeElement : null;
        var tileContainsActive = activeEl && typeof tile.contains === 'function' && tile.contains(activeEl);
        if (tile.classList && tile.classList.contains('is-card-flipped') && (!tile.dataset || tile.dataset.flipPinned !== '1') && !tileContainsActive) {
          setTileFlipped(tile, false, { focus: false });
        }
      });
      tile.addEventListener('touchstart', function(e) {
        if (!e.touches || e.touches.length !== 1) {
          clearTimeout(holdTimer);
          holdTimer = null;
          return;
        }
        if (e.target && typeof e.target.closest === 'function' && e.target.closest('button, a')) return;
        holdStartX = e.touches[0].clientX;
        holdStartY = e.touches[0].clientY;
        holdTriggered = false;
        clearTimeout(holdTimer);
        holdTimer = setTimeout(function() {
          holdTimer = null;
          if (tile.isConnected === false) return;
          holdTriggered = true;
          tapGuardActive = true;
          setTileFlipped(tile, !(tile.classList && tile.classList.contains('is-card-flipped')), { pinned: true });
        }, HOLD_FLIP_DELAY_MS);
      }, { passive: true });
      tile.addEventListener('touchmove', function(e) {
        if (!holdTimer) return;
        if (!e.touches || e.touches.length !== 1) {
          clearTimeout(holdTimer);
          holdTimer = null;
          return;
        }
        var dx = e.touches[0].clientX - holdStartX;
        var dy = e.touches[0].clientY - holdStartY;
        if (Math.abs(dx) > 10 || Math.abs(dy) > 10) {
          clearTimeout(holdTimer);
          holdTimer = null;
        }
      }, { passive: true });
      tile.addEventListener('touchend', function() {
        if (holdTimer) {
          clearTimeout(holdTimer);
          holdTimer = null;
        }
        if (holdTriggered) {
          holdTriggered = false;
          setTimeout(function() { tapGuardActive = false; }, 220);
        }
      }, { passive: true });
      tile.addEventListener('touchcancel', function() {
        if (holdTimer) {
          clearTimeout(holdTimer);
          holdTimer = null;
        }
        if (holdTriggered) tapGuardActive = false;
        holdTriggered = false;
      }, { passive: true });
    }

    var flipBtn = tile.querySelector('.mall-card-flip');
    var flipBackBtn = tile.querySelector('.mall-card-flip-back');
    if (flipBtn && flipBackBtn) {
      flipBtn.addEventListener('click', function(e) {
        if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
        clearTimeout(hoverTimer);
        if (!tapGuardActive) setCardFlipped(tile, true, { pinned: true });
      });
      flipBackBtn.addEventListener('click', function(e) {
        if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
        setCardFlipped(tile, false);
      });
    }

    return {
      hasOspBack: hasOspBack,
      clearHoverTimer: function() {
        clearTimeout(hoverTimer);
        hoverTimer = null;
      }
    };
  }

  function renderTiles(appendThrough, keepSlot) {
    var entityGrid = isEntityGrid();
    var containerScope = isEntityContainerScope();
    var incremental = fixedVideoField || entityGrid || (isSelectedEntityScope() && !containerScope) || usesProgressivePatchGrid();
    var batchSize = activePatchBatchSize();
    var append = incremental && Number.isInteger(appendThrough);
    if (!append && desktopInlineTile && !window.mallVideoPlayer?.isTucked?.() && !window.mallVideoPlayer?.isMallHidden?.()) {
      window.mallVideoPlayer.close({ restore: false });
    }
    syncSelectedControls();
    var groupedFocus = captureGroupState();
    captureRowOffsets();
    var itemsToRender = containerScope || expandedFoundUp !== null ? getExpandedItems() : mallCatalog;
    if (!append) fixedTailObserver?.disconnect();
    if (fixedVideoField && !append) scopedRenderedIndices = scopedVisibleIndices();
    var indices = fixedVideoField ? scopedRenderedIndices : null;
    if (indices) itemsToRender = indices.map(function(index) { return itemsToRender[index]; });
    var start = append ? (entityGrid ? entityRenderedCount : fixedRenderedCount) : 0;
    var end = incremental
      ? Math.min(itemsToRender.length, append ? appendThrough : batchSize)
      : itemsToRender.length;
    if (append && end <= start) return;
    if (!append) activeFlippedTile = null;
    var phoneLazyPosters = isPhonePatchViewport();
    var grouped = groupDefinitions !== null && expandedFoundUp === null &&
      !(currentFieldScope && currentFieldScope.type === 'member_mall');
    var memberPlayer = usesMemberVideoPlayer();
    var desktopGrid = memberPlayer && desktopPosterBrowsing && layoutMode === 'grid';
    visibleGroups = grouped ? resolveGroups() : [];
    tileField.setAttribute('data-layout', grouped ? 'grouped' : layoutMode);
    tileField.classList.toggle('mall-entity-portrait-grid', entityGrid || containerScope);
    tileFieldWrapper.classList.toggle('mall-field-grouped-wrapper', grouped);
    tileFieldWrapper.classList.toggle('browse-rows', !grouped && layoutMode === 'rows');
    tileFieldWrapper.classList.toggle('desktop-poster-grid', desktopGrid);

    if ((!grouped && !itemsToRender.length) || (grouped && !visibleGroups.length)) {
      if (entityGrid) entityRenderedCount = 0;
      if (tileObserver) tileObserver.disconnect();
      if (fixedTailObserver) fixedTailObserver.disconnect();
      fixedRenderedCount = 0;
      tileLoadStates = {};
      tileField.classList.remove('expanded-mode');
      if (indices) {
        tileField.innerHTML = '<p class="mall-video-grid-empty" role="status">No videos match your search.</p>';
        syncDesktopBlockNav();
        return;
      }
      if (containerScope) {
        tileField.innerHTML = '<p class="mall-video-grid-empty" role="status">' +
          (entityContentCollection === 'cases' ? 'No public cases are available in this scope.' : 'Public documents are loading or unavailable in this scope.') + '</p>';
        syncDesktopBlockNav();
        return;
      }
      var hasResettableScope = Boolean(currentFieldScope);
      tileField.innerHTML = '<div class="mall-tile-field-empty" role="status"><span class="mall-tile-field-empty-icon">&#x1F6D2;</span><span>' +
        (catalogPager ? 'No loaded cards match these filters.' : 'No results match these filters') + '</span>' +
        (hasResettableScope ? '<button type="button" class="mall-empty-reset">Clear search</button>' : '') +
        '</div>';
      var clearEmptyBtn = tileField.querySelector('.mall-empty-reset');
      if (clearEmptyBtn) {
        clearEmptyBtn.addEventListener('click', function() {
          document.querySelectorAll('.mall-member-search-bar textarea, .mall-member-search-bar input, [data-reddog-search-input]').forEach(function(input) {
            input.value = '';
          });
          clearFieldScope();
          window.mallStateRestore?.save?.();
        });
      }
      if (entityGrid && catalogPager?.hasMore) renderFixedTail(0, true, FIXED_VIDEO_BATCH);
      if (grouped) restoreGroupState(groupedFocus);
      syncDesktopBlockNav();
      return;
    }

    var tileMarkup = itemsToRender.slice(start, end).map(function(item, localIdx) {
      var index = localIdx + start;
      if (indices) index = indices[index];
      if (isPropertyListing(item)) return renderPropertyTile(item, index);
      var theme = escapeAttr(item.theme || item.foundup_id || CATEGORY_THEME[item.category] || 'default');
      var readiness = item.launch_readiness || item.status || 'discoverable_only';
      var badgeClass = readiness === 'ready' ? 'ready' : (readiness === 'conditional' ? 'conditional' : '');

      // Video-backed: use channel_avatar_url (preferred) or poster_url as background
      // Track tile type for CSS background-size: avatar uses contain, video uses cover
      var isAvatarTile = !!item.channel_avatar_url && !item.video_data;
      var posterUrl = item.channel_avatar_url || item.poster_url || '';
      var memberMedia = item.video_data || item;
      var memberCard = window.mallVideoPlayer?.isMemberCardVideo?.(memberMedia) ? memberMedia.member_card : null;
      if (memberCard) posterUrl = '';
      var deferPoster = phoneLazyPosters && !append && index >= loadPolicy.loadBatchSize && !!posterUrl;
      var posterStyle = (posterUrl && !deferPoster) ? 'background-image: url(' + escapeAttr(posterUrl) + ')' : '';
      var posterDataAttr = posterUrl ? ' data-poster-url="' + escapeAttr(posterUrl) + '"' : '';
      var tileType = isAvatarTile ? 'avatar' : 'video';
      var canonical = canonicalFoundUpId(item);
      var candidate = item.discovery_kind === 'candidate';
      var cardBack = !fixedVideoField && (expandedFoundUp === null || containerScope);
      var sourceLabel = item.source_type === 'linkedin_profile' ? 'Source profile' : 'Source channel';
      if (entityGrid || containerScope) tileType = canonical ? 'foundup' : candidate ? 'candidate' : (containerScope ? 'child' : 'source');

      // Determine if tile has videos (includes expanded video tiles with video_data)
      var hasVideos = item.videos?.length || item.video_data || (entityPortraitField && item.video_pages?.catalog && item.video_count) || (!memberPlayer && item.video_count);
      var inlineControls = hasVideos && !fixedVideoField && !memberPlayer;

      // Queue count (true_video_count preferred, then video_count, then videos array length)
      var queueCount = item.true_video_count || item.video_count || (item.videos ? item.videos.length : 0);
      var queueBadge = queueCount > 0 ? '<span class="mall-tile-queue-count">' + queueCount + ' videos</span>' : '';

      // Play indicator — video tiles only
      var playIndicator = inlineControls ? '<div class="mall-tile-play-indicator"></div>' : '';

      // Corner expand button for explicit fullscreen entry — video tiles only
      var expandIcon = fixedVideoField
        ? '<svg aria-hidden="true" viewBox="0 0 24 24"><path d="M14 4h6v6m0-6-6 6M10 20H4v-6m0 6 6-6"/></svg>'
        : '&#9654;';
      var expandBtn = hasVideos ? '<button type="button" class="mall-tile-expand" aria-label="Open fullscreen" title="Fullscreen">' + expandIcon + '</button>' : '';
      var detailExpandBtn = (!hasVideos && cardBack && !candidate)
        ? '<button type="button" class="mall-card-expand-detail" data-expand-foundup="1" aria-label="' +
          escapeAttr('Expand ' + (item.name || item.title || 'this card') + ' full details') +
          '" title="Expand full details (or pinch out)">\u2922</button>'
        : '';

      // Enter FoundUp button (bottom-left, visible during preview) — video tiles only
      // Uses stable foundup_id for WSP 104 canonical routing
      var enterFoundupBtn = inlineControls && (!entityPortraitField || canonicalFoundUpId(mallCatalog[expandedFoundUp ?? index])) ? '<button class="mall-tile-enter" aria-label="Enter FoundUp" title="Enter FoundUp"><svg viewBox="0 0 24 24"><path d="M15 3h6v6M14 10l6.1-6.1M9 21H3v-6M10 14l-6.1 6.1"/></svg></button>' : '';

      // Inline preview container (YouTube iframe or HTML5 video goes here) — video tiles only
      var previewContainer = inlineControls ? '<div class="mall-tile-preview"><div class="mall-tile-preview-stage"></div></div>' : '';

      // Speaker button for mute/unmute (top-left, video-backed only)
      var speakerSvg = '<svg viewBox="0 0 24 24"><path d="M11 5L6 9H2v6h4l5 4V5z"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>';
      var audioBtn = inlineControls ? '<button class="mall-tile-audio" aria-label="Start muted preview" title="Start muted preview">' + speakerSvg + '</button>' : '';

      // Non-video source type action badge
      var sourceTypeActions = {
        'github_repo': 'View Repo',
        'external_app': 'Open App',
        'internal_app': 'Open App',
        'internal_service': 'Open Service'
      };
      var sourceAction = !entityGrid && !hasVideos && item.source_type && sourceTypeActions[item.source_type];
      var sourceActionBadge = sourceAction ? '<span class="mall-tile-action-badge">' + sourceAction + '</span>' : '';

      // Non-video tile class modifier
      var tileClass = 'mall-tile theme-' + theme + (hasVideos ? '' : ' non-video') + (memberCard ? ' mall-member-card' : '');

      var videoId = (fixedVideoField || isSelectedEntityScope()) ? ' data-video-id="' + escapeAttr(item.video_data?.video_id || '') + '"' : '';
      var classification = entityGrid ? ' data-catalog-kind="' + (canonical ? 'foundup' : candidate ? 'candidate' : 'source') +
        '" data-canonical-foundup-id="' + escapeAttr(canonical || '') + '"' : '';
      return '<article class="' + tileClass + '" data-index="' + index + '"' + videoId + posterDataAttr + classification + ' data-foundup-id="' + escapeAttr(item.foundup_id || item.id || '') + '" data-tile-type="' + tileType + '" tabindex="0" aria-label="' + escapeAttr(item.name || item.title || '') + '" style="' + posterStyle + '">' +
        (cardBack ? '<div class="mall-card-front">' : '') +
        previewContainer +
        (fixedVideoField ? '' : '<span class="mall-tile-badge ' + badgeClass + '">' +
          escapeHtml(item.badge_label || (entityGrid ? (canonical ? 'FoundUp' : candidate ? 'Project candidate' : sourceLabel) : readiness.replace('_', ' '))) + '</span>') +
        detailExpandBtn +
        queueBadge +
        sourceActionBadge +
        playIndicator +
        audioBtn +
        enterFoundupBtn +
        (memberCard ? '' : expandBtn) +
        (memberCard ? renderMemberCard(memberCard, expandBtn) : '<div class="mall-tile-inner">' +
          '<span class="mall-tile-token">' + escapeHtml(item.token_symbol || '') + '</span>' +
          '<span class="mall-tile-hero">' + escapeHtml(item.hero_label || '') + '</span>' +
          '<p class="mall-tile-name">' + escapeHtml(item.name || item.title || '') + '</p>' +
        '</div>') +
        (cardBack ? '<button type="button" class="mall-card-flip" aria-expanded="false" aria-controls="mall-card-about-' +
          index + '" aria-label="' + escapeAttr('About ' + (item.name || item.title || 'this source')) + '">About</button></div>' +
          renderCardBack(item, index, canonical, !!hasVideos) : '') +
      '</article>';
    });

    if (append) {
      tileField.querySelector('.mall-video-grid-tail')?.remove();
      tileField.insertAdjacentHTML('beforeend', tileMarkup.join(''));
    } else if (grouped) {
      if (fixedTailObserver) fixedTailObserver.disconnect();
      fixedRenderedCount = 0;
      tileField.innerHTML = visibleGroups.map(function(group, groupIndex) {
        var headingId = 'mallGroupHeading-' + groupIndex;
        var trackId = 'mallGroupTrack-' + groupIndex;
        return '<section class="mall-field-group" data-group-key="' + escapeAttr(group.key) + '" aria-labelledby="' + headingId + '">' +
          '<header class="mall-field-group-header"><div>' +
            '<h2 class="mall-field-group-heading" id="' + headingId + '">' + escapeHtml(group.label) + '</h2>' +
            (group.subtitle ? '<p class="mall-field-group-subtitle">' + escapeHtml(group.subtitle) + '</p>' : '') +
          '</div><div class="mall-field-group-controls">' +
            '<button class="mall-group-nav" data-group-step="-1" type="button" aria-label="' + escapeAttr('Previous home in ' + group.label) + '" aria-controls="' + trackId + '">\u2190</button>' +
            '<button class="mall-group-nav" data-group-step="1" type="button" aria-label="' + escapeAttr('Next home in ' + group.label) + '" aria-controls="' + trackId + '">\u2192</button>' +
          '</div></header>' +
          '<div class="mall-field-group-track" id="' + trackId + '" data-group-key="' + escapeAttr(group.key) + '" role="group" aria-labelledby="' + headingId + '">' +
            (group.indices.length ? group.indices.map(function(index) { return tileMarkup[index]; }).join('') : '<p class="mall-field-group-empty">No homes match in this area.</p>') +
          '</div></section>';
      }).join('');
      bindGroupedRows();
      restoreGroupState(groupedFocus);
    } else if (layoutMode === 'rows' && expandedFoundUp === null) {
      if (fixedTailObserver) fixedTailObserver.disconnect();
      fixedRenderedCount = 0;
      var groups = new Map();
      itemsToRender.forEach(function(item, index) {
        var key = item.category || 'Other';
        if (!groups.has(key)) groups.set(key, []);
        groups.get(key).push(tileMarkup[index]);
      });
      var rows = [];
      groups.forEach(function(markup, key) {
        rows.push('<section class="mall-category-row"><h2 class="mall-category-title">' + escapeHtml(key) + '</h2>' +
          '<div class="mall-row-controls"><button type="button" data-row-step="-1" aria-label="Previous in ' + escapeAttr(key) + '">←</button>' +
          '<button type="button" data-row-step="1" aria-label="Next in ' + escapeAttr(key) + '">→</button></div>' +
          '<div class="mall-category-track" data-row-key="' + escapeAttr(key) + '" tabindex="0" role="region" aria-label="' + escapeAttr(key) + '">' + markup.join('') + '</div></section>');
      });
      tileField.innerHTML = rows.join('');
      tileField.querySelectorAll('[data-row-step]').forEach(function(button) {
        button.addEventListener('click', function() {
          var track = button.closest('.mall-category-row').querySelector('.mall-category-track');
          track.scrollBy({ left: Number(button.dataset.rowStep) * track.clientWidth * 0.8,
            behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
        });
      });
      restoreRowOffsets(rowOffsets);
    } else if (keepSlot) {
      Array.from(tileField.children).forEach(function(child) {
        if (child !== keepSlot) child.remove();
      });
      keepSlot.insertAdjacentHTML('beforebegin', tileMarkup.join(''));
    } else {
      tileField.innerHTML = tileMarkup.join('');
    }

    // Update expanded mode class (keep root portrait grid geometry unchanged during container child swap)
    tileField.classList.toggle('expanded-mode', expandedFoundUp !== null && !containerScope);

    var tiles = tileField.querySelectorAll('.mall-tile');
    if (append) {
      tiles = Array.from(tiles).slice(start);
      observeTiles(tiles);
      bindInteractions(tiles);
    } else {
      tileLoadStates = {};
      initTileObserver();
    }
    if (incremental) {
      if (entityGrid) entityRenderedCount = end;
      else fixedRenderedCount = end;
      renderFixedTail(itemsToRender.length, entityGrid, batchSize);
    }
    if (containerScope) {
      tileField.querySelector('.mall-grid-add-video')?.remove();
      var activeParentId = mallCatalog[expandedFoundUp]?.foundup_id;
      if (activeParentId === 'classaction') {
        var addDocBtn = document.createElement('button');
        addDocBtn.type = 'button';
        addDocBtn.className = 'mall-grid-add-video';
        addDocBtn.setAttribute('aria-label', 'Add Document to ClassAction');
        addDocBtn.innerHTML = '<span aria-hidden="true">+</span><span>Add Document</span>';
        addDocBtn.addEventListener('click', function () {
          window.mallVideoProjection?.showContextualGate?.({
            foundupId: 'classaction',
            itemId: 'classaction',
            itemTitle: 'ClassAction',
            action: 'add_document'
          }, false, addDocBtn);
        });
        var existingTail = tileField.querySelector('.mall-video-grid-tail');
        if (existingTail) tileField.insertBefore(addDocBtn, existingTail);
        else tileField.appendChild(addDocBtn);
      }
    }
    if (!append && currentFieldScope && currentFieldScope.type === 'member_mall') {
      var activeOwned = readMemberMallsForSession();
      var currentMall = activeOwned.find(function(item) {
        return !currentFieldScope.mallId || item.mall_id === currentFieldScope.mallId;
      }) || activeOwned[0] || null;
      if (currentMall) {
        var existingMemberBanner = tileField.querySelector('[data-member-mall-view]');
        if (existingMemberBanner) existingMemberBanner.remove();
        var memberBanner = document.createElement('div');
        memberBanner.className = 'mall-member-mall-banner';
        memberBanner.setAttribute('data-member-mall-view', 'true');
        memberBanner.setAttribute('data-member-mall-id', currentMall.mall_id);
        memberBanner.setAttribute('data-member-mall-owner', currentMall.owner);
        memberBanner.setAttribute('data-member-mall-tenant', currentMall.tenant);
        memberBanner.setAttribute('data-member-mall-parent', currentMall.parent_foundup_id || 'hpc');
        memberBanner.innerHTML =
          '<div class="mall-member-mall-meta">' +
            '<strong class="mall-member-mall-title">' + escapeHtml(currentMall.title || 'My Private Mall') + '</strong>' +
            '<span class="mall-member-mall-badge">Private · ' + escapeHtml(currentMall.creator_display || currentMall.owner) +
              ' · Civic parent: ' + escapeHtml(String(currentMall.parent_foundup_id || 'hpc').toUpperCase()) + '</span>' +
          '</div>' +
          '<button type="button" class="mall-member-return-btn" data-member-mall-return="true">&larr; Return to Mall</button>';
        var returnBtn = memberBanner.querySelector('[data-member-mall-return]');
        if (returnBtn) {
          returnBtn.addEventListener('click', function() { returnToCaller(); });
        }
        if (tileField.firstChild) tileField.insertBefore(memberBanner, tileField.firstChild);
        else tileField.appendChild(memberBanner);
      }
    }
    syncDesktopBlockNav();
  }

  // Typed media uses the same selection and accessible expand controls.
  function renderMemberCard(card, expandBtn) {
    var hashtag = String(card.hashtag || '');
    var action = /OUT$/.test(hashtag)
      ? escapeHtml(hashtag.slice(0, -3)) + '<strong>OUT</strong>' : escapeHtml(hashtag);
    return '<div class="mall-member-card-content">' +
      '<header class="mall-member-card-heading"><h3>' + escapeHtml(card.name || '') + '</h3>' +
      '<p>' + escapeHtml([card.chamber, card.constituency].filter(Boolean).join(' · ')) + '</p></header>' +
      '<div class="mall-member-card-art"><picture><source media="(prefers-reduced-motion: no-preference)" type="image/webp" srcset="' +
      escapeAttr(card.animation_url || card.still_url || '') + '"><img src="' + escapeAttr(card.still_url || '') +
      '" alt="' + escapeAttr('AI caricature of ' + (card.name || 'a member of Congress')) + '" loading="lazy"></picture>' + (expandBtn || '') + '</div>' +
      '<footer class="mall-member-card-footer"><p class="mall-member-card-hashtag">' + action + '</p>' +
      '<p class="mall-member-card-scores"><span>UDP <b>Pending</b></span><span>CU <b>Pending</b></span></p></footer></div>';
  }

  function renderFixedTail(total, entityGrid, batchSize) {
    tileField.querySelector('.mall-grid-add-video')?.remove();
    var step = batchSize || FIXED_VIDEO_BATCH;
    var fieldError = entityGrid ? (catalogError || discoveryError) : discoveryError;
    fixedTailObserver?.disconnect();
    advanceCatalogTail = null;
    var tail = document.createElement('div');
    tail.className = 'mall-video-grid-tail';
    var rendered = entityGrid ? entityRenderedCount : fixedRenderedCount;
    var session = entityGrid ? catalogPager : (isSelectedEntityScope() ? videoPager : null);
    if (rendered < total || session?.hasMore) {
      var more = document.createElement('button');
      more.type = 'button';
      more.textContent = entityGrid ? 'Load more cards' : 'Load more videos';
      var load = async function() {
        if (!tail.isConnected || more.disabled) return;
        more.disabled = true;
        more.setAttribute('aria-busy', 'true');
        if (rendered < total) renderTiles(rendered + step);
        else if (entityGrid) await loadCatalogPage();
        else await loadSelectedPage();
        if (tail.isConnected) {
          more.disabled = false;
          more.removeAttribute('aria-busy');
        }
      };
      more.addEventListener('click', load);
      tail.appendChild(more);
      if (typeof IntersectionObserver !== 'undefined') {
        if (entityGrid && !fieldError) {
          // The tail can start within the observer margin before any scrolling.
          advanceCatalogTail = function() {
            if (tail.isConnected && tail.getBoundingClientRect().top <= tileFieldWrapper.getBoundingClientRect().bottom + 120) load();
          };
        }
        fixedTailObserver = new IntersectionObserver(function(entries) {
          // Fill an unscrollable viewport in bounded pages, then follow scroll.
          var viewportNeedsCards = entityGrid && tileFieldWrapper.clientHeight > 0 &&
            tileFieldWrapper.scrollHeight - tileFieldWrapper.clientHeight <= 1;
          if (!fieldError && (!session || viewportNeedsCards || tileFieldWrapper.scrollTop > 0) &&
              entries.some(function(entry) { return entry.isIntersecting; })) load();
        }, { root: tileFieldWrapper, rootMargin: '120px 0px' });
        fixedTailObserver.observe(tail);
      }
    } else tail.textContent = entityGrid ? 'End of catalog' : 'End of collection';
    if (fieldError) {
      var error = document.createElement('p');
      error.setAttribute('role', 'status');
      error.textContent = fieldError;
      tail.appendChild(error);
    }
    if (fixedVideoField && mallCatalog[0]?.foundup_id === 'hpc' &&
        !(window.mallVideoProjection?.isOpenMallHost?.(window.location) &&
          !window.mallVideoProjection?.isAdmissionRequest?.(window.location))) {
      var addVideo = document.createElement('button');
      addVideo.type = 'button';
      addVideo.className = 'mall-grid-add-video';
      addVideo.setAttribute('aria-label', 'Add Video to HPC');
      addVideo.innerHTML = '<span aria-hidden="true">+</span><span>Add Video</span>';
      addVideo.addEventListener('click', function () {
        window.mallVideoProjection?.showContributionReview?.({ action: 'add-video', foundupId: 'hpc' }, false, addVideo);
      });
      if (window.mallStateRestore?.getVideoOptions?.().addVideoPosition === 'first') tileField.prepend(addVideo);
      else tileField.appendChild(addVideo);
    }
    tileField.appendChild(tail);
  }

  function captureFixedPosition(tile) {
    if (!tileFieldWrapper || !tileField) return null;
    var top = tileFieldWrapper.getBoundingClientRect().top;
    var state = { scrollTop: tileFieldWrapper.scrollTop, scrollLeft: 0 };
    tile = tile || Array.from(tileField.querySelectorAll('.mall-tile')).find(function(card) {
      return card.getBoundingClientRect().bottom > top;
    });
    if (tile?.dataset.videoId) {
      state.anchorVideoId = tile.dataset.videoId;
      state.anchorOffset = tile.getBoundingClientRect().top - top;
    }
    return state;
  }

  function rememberTheater() {
    var player = window.mallVideoPlayer;
    if (player?.isMallHidden?.()) return;
    var lane = mallCatalog[0];
    if (!player?.isOpen?.() || player.getFoundUpId?.() !== lane?.foundup_id) return;
    var video = lane?.videos?.[player.getCurrentIndex()];
    if (!video?.video_id) return;
    // Retain the existing bookmark key across all three shared presentations.
    scopedTheaterState = {
      videoId: video.video_id,
      query: player.getQueueQuery()
    };
  }

  function getVideoGridState() {
    if (!fixedVideoField) return null;
    rememberTheater();
    var position = scopedPlaybackPosition || captureFixedPosition();
    if (!position) return null;
    // Persist an active WikiTube selection without overwriting the grid caller.
    // Once playback is hidden, the grid anchor remains authoritative.
    var player = window.mallVideoPlayer;
    if (scopedTheaterState && player?.isOpen?.() && player.isWikiTube?.() &&
        !player.isMallHidden?.() && player.getFoundUpId?.() === mallCatalog[0]?.foundup_id) {
      position = { ...position, anchorVideoId: scopedTheaterState.videoId, anchorOffset: 0 };
    }
    if (scopedTheaterState) position = { ...position, theater: scopedTheaterState };
    return scopedPhoneQuery ? { ...position, phoneQuery: scopedPhoneQuery } : position;
  }

  function restoreVideoGridState(state) {
    if (!fixedVideoField || !state || !tileFieldWrapper) return false;
    if (state.theater) scopedTheaterState = state.theater;
    if (typeof state.phoneQuery === 'string' && state.phoneQuery !== scopedPhoneQuery) {
      updateScopedPhoneQuery(state.phoneQuery);
      syncScopedTiles();
    }
    var queue = mallCatalog[0].videos || [];
    var index = state.anchorVideoId ? queue.findIndex(function(video) {
      return video.video_id === state.anchorVideoId;
    }) : -1;
    var tile = getScopedTile(index);
    var targetTop = state.scrollTop;
    if (tile) {
      var rect = tile.getBoundingClientRect();
      var offset = Math.max(1 - rect.height, Math.min(state.anchorOffset, tileFieldWrapper.clientHeight - 1));
      targetTop = tileFieldWrapper.scrollTop + rect.top - tileFieldWrapper.getBoundingClientRect().top - offset;
    }
    while (fixedRenderedCount < scopedVisibleCount() &&
        targetTop > tileFieldWrapper.scrollHeight - tileFieldWrapper.clientHeight) {
      renderTiles(fixedRenderedCount + FIXED_VIDEO_BATCH);
    }
    tileFieldWrapper.scrollTop = targetTop;
    tileFieldWrapper.scrollLeft = 0;
    fixedBrowsePosition = captureFixedPosition(tile);
    return true;
  }

  function scopedVisibleCount() {
    return scopedRenderedIndices?.length ?? mallCatalog[0].videos.length;
  }

  function scopedVisibleIndices() {
    return scopedTheaterRequested ? null : scopedPhonePlaybackIndices || scopedPhoneIndices;
  }

  function matchesScopedVideo(video, query) {
    return matchesCatalogQuery({ creator: video.source_label, videos: [video] }, query);
  }

  function updateScopedPhoneQuery(query) {
    scopedPhoneQuery = query.trim().slice(0, 300);
    scopedPhoneIndices = scopedPhoneQuery ? [] : null;
    scopedPhonePlaybackIndices = null;
    if (scopedPhoneIndices) {
      mallCatalog[0].videos.forEach(function(video, index) {
        if (matchesScopedVideo(video, scopedPhoneQuery)) scopedPhoneIndices.push(index);
      });
    }
  }

  function replaceScopedTiles() {
    renderTiles(undefined, tileField.querySelector('.mall-inline-player-slot'));
    bindInteractions();
  }

  function syncScopedTiles() {
    if (scopedRenderedIndices !== scopedVisibleIndices()) replaceScopedTiles();
  }

  function setScopedPhoneQuery(query) {
    if (!fixedVideoField || scopedTheaterRequested || typeof query !== 'string') return;
    // Filtering the browsing field must not dismiss its separate shared player.
    // Its existing queue remains scoped until a deliberate new selection.
    updateScopedPhoneQuery(query);
    replaceScopedTiles();
    tileFieldWrapper.scrollTop = 0;
    fixedBrowsePosition = captureFixedPosition();
  }

  /**
   * Get videos for expanded FoundUp
   * @returns {Array} Video items for current expanded FoundUp
   */
  function getExpandedVideos() {
    if (expandedFoundUp === null) return [];
    var foundup = mallCatalog[expandedFoundUp];
    if (!foundup || !foundup.videos) return [];

    // Map videos to tile-compatible format
    return foundup.videos.map(function(video, idx) {
      return {
        foundup_id: foundup.foundup_id + '_video_' + idx,
        name: video.title,
        title: video.title,
        poster_url: video.poster_url || video.thumbnail_url,
        theme: foundup.theme || foundup.foundup_id || CATEGORY_THEME[foundup.category] || 'default',
        launch_readiness: foundup.launch_readiness || foundup.status || 'discoverable_only',
        token_symbol: foundup.token_symbol,
        hero_label: '',
        video_data: video,
        parent_foundup_index: expandedFoundUp
      };
    });
  }

  /**
   * Bind tile interactions (video Mall runtime + HPC card flip/expand parity)
   */
  function bindInteractions(batch) {
    var tiles = batch || tileField.querySelectorAll('.mall-tile');

    tiles.forEach(function(tile) {
      var flipCtrl = bindCardFlipGestures(tile);

      // Tap selects public browsing, playback or quick view. Member entry uses
      // its own explicit control.
      tile.addEventListener('click', function(e) {
        if (flipCtrl) flipCtrl.clearHoverTimer();
        if (tile.classList && tile.classList.contains('is-card-flipped')) return;
        if (e.target && typeof e.target.closest === 'function' &&
            e.target.closest('.mall-card-front[hidden], .mall-card-back, .mall-card-flip, .mall-card-expand-detail')) return;
        // Ignore tap if guard is active (just finished dragging)
        if (tapGuardActive) return;
        if (groupDefinitions !== null && tileField.closest('[inert]')) return;


        var index = Number(tile.dataset.index || 0);
        if (groupDefinitions !== null) rememberActiveTile(tile);
        togglePlay(index);
      });

      // Keyboard support
      tile.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && tile.classList && tile.classList.contains('is-card-flipped')) {
          e.preventDefault();
          e.stopPropagation();
          setCardFlipped(tile, false);
          return;
        }
        if ((tile.classList && tile.classList.contains('is-card-flipped')) ||
            (e.target !== tile && e.target && typeof e.target.closest === 'function' &&
             e.target.closest('.mall-card-flip, .mall-card-back, .mall-card-expand-detail'))) return;
        var index = Number(tile.dataset.index || 0);
        var memberPlayer = usesMemberVideoPlayer();
        if ((e.key === 'i' || e.key === 'f') && e.target === tile && flipCtrl && flipCtrl.hasOspBack) {
          e.preventDefault();
          setTileFlipped(tile, undefined, { pinned: true });
          return;
        }
        if ((fixedVideoField || memberPlayer) && e.target !== tile) return;
        if (groupDefinitions !== null && tileField.closest('[inert]')) return;
        if (groupDefinitions !== null && /^Arrow(Left|Right|Up|Down)$/.test(e.key)) {
          e.preventDefault();
          navigateGroupedTile(tile, e.key);
        } else if (e.key === ' ') {
          e.preventDefault();
          togglePlay(index);
        } else if (e.key === 'Enter') {
          e.preventDefault();
          // Match the pointer path in the shared video presentations.
          if (fixedVideoField || memberPlayer) togglePlay(index);
          else if (isEntityGrid()) togglePlay(index);
          else openFullscreenFromTile(index);
        }
      });

      if (groupDefinitions !== null) {
        tile.addEventListener('focus', function() { rememberActiveTile(tile); });
      }

      if (typeof tile.querySelector === 'function') {
        var ospPlay = tile.querySelector('.mall-tile-osp-play');
        if (ospPlay) {
          ospPlay.addEventListener('click', function(e) {
            e.stopPropagation();
            if (tapGuardActive) return;
            if (ospPlay.dataset.watchInMall === 'hpc') {
              // Explicit secondary playback stays in this shell. Primary tile
              // activation continues through its verified canonical destination.
              var record = mallCatalog[Number(tile.dataset.index || 0)];
              if (canonicalFoundUpId(record) !== 'hpc' || !isEntityGrid()) return;
              var epoch = selectionEpoch, generation = catalogEpoch;
              ospPlay.disabled = true;
              window.mallVideoProjection.loadPublicVideoProjection('hpc').then(function(projection) {
                if (epoch !== selectionEpoch || generation !== catalogEpoch || !isEntityGrid()) return false;
                var index = mallCatalog.findIndex(function(item) { return item.foundup_id === record.foundup_id; });
                if (index < 0 || projection.lane.canonical_foundup_id !== 'hpc') return false;
                record.videos = projection.lane.videos.slice();
                // The already approved lane joins the existing ephemeral queue;
                // no published catalog, route or registry is changed.
                setCardFlipped(tile, false);
                return openEntityVideos(index, { tileActivation: true, autoplay: true });
              }).catch(function() {
                if (ospPlay.isConnected) ospPlay.textContent = 'Retry Watch in Mall';
              }).finally(function() { if (ospPlay.isConnected) ospPlay.disabled = false; });
              return;
            }
            setCardFlipped(tile, false);
            togglePlay(Number(tile.dataset.index || 0));
          });
        }
        var pubLaunch = tile.querySelector('.mall-card-public-launch');
        if (pubLaunch) {
          pubLaunch.addEventListener('click', function(e) {
            e.stopPropagation();
          });
        }
        var cardEnter = tile.querySelector('.mall-card-enter');
        if (cardEnter) {
          cardEnter.addEventListener('click', function(e) {
            e.stopPropagation();
            var targetFoundupId = (e && e.currentTarget && e.currentTarget.dataset && e.currentTarget.dataset.canonicalFoundupId) ||
              (cardEnter.dataset && cardEnter.dataset.canonicalFoundupId);
            if (targetFoundupId) {
              navigateToFoundUp(targetFoundupId);
            }
          });
        }
        tile.querySelectorAll('.mall-tile-interactive-launch').forEach(function(interactiveLaunch) {
          interactiveLaunch.addEventListener('click', function(e) {
            e.stopPropagation();
            if (tapGuardActive) return;
            var idx = Number(tile.dataset.index || 0);
            var activityId = interactiveLaunch.dataset.interactiveId || 'sumophonics';
            setCardFlipped(tile, false, { focus: false });
            if (entityPortraitField && expandedFoundUp === null) {
              openEntityVideos(idx, { tileActivation: true, autoplay: false, interactiveId: activityId });
            } else {
              openDesktopVideo(idx, false, { tileActivation: true, autoplay: false, interactiveId: activityId });
            }
          });
        });
      }
      if (typeof tile.querySelectorAll === 'function') {
        tile.querySelectorAll('.mall-card-expand-detail').forEach(function(detailBtn) {
          detailBtn.addEventListener('click', function(e) {
            e.stopPropagation();
            if (tapGuardActive) return;
            setCardFlipped(tile, false, { focus: false });
            var idx = Number(tile.dataset.index || 0);
            if (isEntityContainerScope()) {
              var childItem = getExpandedItems()[idx];
              if (openEntityChildItem(childItem, tile)) return;
            }
            openNonVideoFoundUpDetail(idx);
          });
        });
      }

      // Pinch support via gesture engine (if available)
      if (window.gestureZone) {
        window.gestureZone(tile, {
          onPinchOut: function() {
            var index = Number(tile.dataset.index || 0);
            var activeItems = isEntityContainerScope() || expandedFoundUp !== null ? getExpandedItems() : mallCatalog;
            var item = activeItems[index];
            if (isEntityContainerScope() && openEntityChildItem(item, tile)) return;
            var tileHasVideos = item && (item.videos?.length || item.video_data || (entityPortraitField && item.video_pages?.catalog && item.video_count) || (!usesMemberVideoPlayer() && item.video_count));
            if (!tileHasVideos && !fixedVideoField && !isPropertyListing(item)) {
              setCardFlipped(tile, false, { focus: false });
              openNonVideoFoundUpDetail(index);
              return;
            }
            if (tile.classList && tile.classList.contains('is-card-flipped')) return;
            if (fixedVideoField || expandedFoundUp !== null) {
              openFullscreenFromTile(index);
              return;
            }
            if (isPropertyListing(mallCatalog[index])) {
              togglePlay(index);
              return;
            }
            if (entityPortraitField) openEntityVideos(index);
            else expandFoundUp(index);
          },
          onPinchIn: function() {
            if (tile.classList && tile.classList.contains('is-card-flipped')) return;
            if (isEntityContainerScope()) {
              returnEntityToMall();
            } else if (expandedFoundUp !== null) {
              collapseFoundUp();
            }
          }
        });
      }
    });

    // Corner expand buttons — open fullscreen, stop event from reaching tile tap
    var expandBtns = batch ? batch.flatMap(function(tile) {
      return Array.from(tile.querySelectorAll('.mall-tile-expand'));
    }) : tileField.querySelectorAll('.mall-tile-expand');
    expandBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        // Ignore if guard is active (just finished dragging)
        if (tapGuardActive) return;
        var tile = btn.closest('.mall-tile');
        if (!tile) return;
        var index = Number(tile.dataset.index || 0);
        openFullscreenFromTile(index);
      });
    });

    // Audio buttons — toggle mute or start muted preview
    var audioBtns = batch ? [] : tileField.querySelectorAll('.mall-tile-audio');
    audioBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        if (tapGuardActive) return;
        var tile = btn.closest('.mall-tile');
        if (!tile) return;
        var index = Number(tile.dataset.index || 0);
        if (playingIndex === index) {
          togglePreviewMute();
        } else {
          startInlinePreview(index, true);
        }
      });
    });

    // Enter FoundUp buttons — navigate to canonical /f/{foundup_id} route
    var enterBtns = batch ? [] : tileField.querySelectorAll('.mall-tile-enter');
    enterBtns.forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        if (tapGuardActive) return;
        var tile = btn.closest('.mall-tile');
        if (!tile) return;
        var index = Number(tile.dataset.index || 0);

        // In expanded mode, route to PARENT FoundUp, not synthetic video ID
        var foundupId;
        if (expandedFoundUp !== null) {
          var parentItem = mallCatalog[expandedFoundUp];
          foundupId = parentItem ? (parentItem.foundup_id || parentItem.id) : null;
        } else {
          // In Mall mode, use stable foundup_id from data attribute
          foundupId = tile.dataset.foundupId;
        }
        if (entityPortraitField) foundupId = canonicalFoundUpId(mallCatalog[expandedFoundUp ?? index]);

        if (foundupId) {
          navigateToFoundUp(foundupId);
        }
      });
    });

    // Bind once: rerendering rows must not accumulate document listeners.
    if (escapeBound) return;
    escapeBound = true;
    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape' && document.querySelector('dialog[open]')) return;
      if (e.key === 'Escape' && !fractalGraph && activeFlippedTile) {
        e.stopPropagation();
        setTileFlipped(activeFlippedTile, false);
      } else if (e.key === 'Escape' && (rootCanvasActive || expandedFoundUp !== null) && !fixedVideoField && !window.mallVideoPlayer?.isOpen?.()) {
        e.stopPropagation();
        collapseFoundUp();
      } else if (e.key === 'Escape' && playingIndex !== null) {
        e.stopPropagation();
        stopInlinePreview();
      }
    });
  }

  function usesMemberVideoPlayer() {
    return !fixedVideoField && groupDefinitions === null &&
      typeof window.mallVideoPlayer?.openDesktopVideo === 'function';
  }

  /**
   * Activate a tile using the current field's playback or quick-view path.
   * @param {number} index - Tile index
   */
  function togglePlay(index) {
    if (fixedVideoField) {
      openScopedVideo(index, false, { tileActivation: true });
      return;
    }
    var targetTile = getTileElement(index);

    // Immediate visual feedback: tap pulse
    if (targetTile) {
      targetTile.classList.remove('tap-pulse');
      // Force reflow to restart animation
      void targetTile.offsetWidth;
      targetTile.classList.add('tap-pulse');
    }

    // Get item to check if it has videos or container children (includes expanded video tiles with video_data)
    var items = isEntityContainerScope() || expandedFoundUp !== null ? getExpandedItems() : mallCatalog;
    var item = items[index];
    if (isEntityContainerScope() && openEntityChildItem(item, targetTile)) {
      return;
    }
    if (entityPortraitField && expandedFoundUp === null && hasEntityChildren(item)) {
      openEntityChildren(index, { pushHistory: true });
      return;
    }
    if (isPropertyListing(item)) {
      stopInlinePreview();
      if (window.mallPlanes && typeof window.mallPlanes.openListingById === 'function') {
        var group = groupForIndex(index);
        window.mallPlanes.setCatalog(group ? group.indices.map(function(itemIndex) { return mallCatalog[itemIndex]; }) : mallCatalog);
        window.mallPlanes.openListingById(item.foundup_id, item.listing_id);
      }
      return;
    }
    if (isEntityGrid() && item?.discovery_kind !== 'candidate') {
      var publicDestination = window.mallVideoProjection?.publicBrowsePath?.(canonicalFoundUpId(item));
      if (publicDestination) {
        window.mallStateRestore?.rememberBrowseCaller?.(item.foundup_id);
        window.location.assign(publicDestination);
        return;
      }
    }
    var memberPlayer = usesMemberVideoPlayer();
    var hasVideos = item && (item.videos?.length || item.video_data || (entityPortraitField && item.video_pages?.catalog && item.video_count) || (!memberPlayer && item.video_count));

    // Non-video tiles: scoped member projection on portal, or flip card to reveal OSP & actions
    if (!hasVideos) {
      if (isEntityGrid() && item?.discovery_kind === 'candidate') {
        var candidateTile = getTileElement(index);
        if (candidateTile) setCardFlipped(candidateTile, true, { pinned: true });
        return;
      }
      if (desktopInlineTile && !window.mallVideoPlayer?.isMallHidden?.()) window.mallVideoPlayer.close();
      var foundupId = item && (item.foundup_id || item.id);
      var memberProjection = foundupId && !fixedVideoField && window.mallVideoProjection?.memberPath?.(foundupId);
      if (memberProjection && !entityPortraitField) {
        if (desktopInlineTile) window.mallVideoPlayer.close();
        window.mallStateRestore?.save?.();
        if (typeof window.location?.assign === 'function') {
          window.location.assign(memberProjection);
        } else if (window.location) {
          window.location.href = memberProjection;
        }
        return;
      }
      var nonVideoTile = getTileElement(index);
      if (nonVideoTile && typeof nonVideoTile.querySelector === 'function' && nonVideoTile.querySelector('.mall-card-back')) {
        setCardFlipped(nonVideoTile, !(nonVideoTile.classList && nonVideoTile.classList.contains('is-card-flipped')), { pinned: true });
        return;
      }
      openNonVideoFoundUpDetail(index);
      return;
    }

    if (entityPortraitField && expandedFoundUp === null && hasVideos) {
      openEntityVideos(index, { tileActivation: true });
      return;
    }

    if (memberPlayer) {
      openDesktopVideo(index, false, { tileActivation: true });
      return;
    }

    // Video tiles: inline preview behavior
    if (playingIndex === index) {
      if (previewPaused) resumeInlinePreview();
      else pauseInlinePreview();
      return;
    }

    // In Mall mode (not expanded): use lane autoplay through videos[] queue
    if (expandedFoundUp === null && item.videos && item.videos.length) {
      startLanePreview(index, 0, false);
    } else {
      // Expanded mode or single video: use existing preview
      startInlinePreview(index, false);
    }
  }

  function getScopedTile(index) {
    var rank = scopedRenderedIndices ? scopedRenderedIndices.indexOf(index) : index;
    if (rank < 0) return null;
    if (rank >= fixedRenderedCount) {
      renderTiles(Math.ceil((rank + 1) / FIXED_VIDEO_BATCH) * FIXED_VIDEO_BATCH);
    }
    return getTileElement(index);
  }

  function replaceScopedTile(slot, tile) {
    var indices = scopedRenderedIndices;
    var index = Number(tile.dataset.index);
    var rank = indices ? indices.indexOf(index) : index;
    var firstInRow = rank - rank % FIXED_VIDEO_COLUMNS;
    var firstTile = getTileElement(indices ? indices[firstInRow] : firstInRow);
    if (!slot.isConnected) {
      firstTile.before(slot);
    } else if (slot.nextElementSibling !== firstTile) {
      // Move the tiles around the slot so resizing leaves the provider iframe mounted.
      var tiles = Array.from(tileField.querySelectorAll('.mall-tile'));
      slot.before(...tiles.slice(0, firstInRow));
      slot.after(...tiles.slice(firstInRow));
    }
    tile.setAttribute('data-video-replaced', '');
  }

  function openScopedEntry() {
    var player = window.mallVideoPlayer;
    var lane = mallCatalog[0];
    if (!fixedVideoField || scopedPlaybackDismissed || !player || !lane?.videos?.length ||
        player.isOpen?.() || player.isMallHidden?.()) return false;
    var sequence = scopedVisibleIndices() || lane.videos.map(function (_, index) { return index; });
    var eligible = sequence.filter(function (index) {
      return !!lane.videos[index] && matchesScopedVideo(lane.videos[index], scopedPhoneQuery);
    });
    if (!eligible.length) return false;
    var anchorId = fixedBrowsePosition?.anchorVideoId || scopedTheaterState?.videoId;
    var restoredIndex = eligible.find(function (index) { return lane.videos[index].video_id === anchorId; });
    var presentation = window.mallStateRestore?.getVideoOptions?.()?.tileTapDestination;
    if (!['floating', 'wikitube', 'full-video'].includes(presentation)) {
      presentation = selectedDesktop() ? 'wikitube' : 'floating';
    }
    // Host startup is not a deliberate tile activation or an extra Back step.
    openScopedVideo(restoredIndex === undefined ? eligible[0] : restoredIndex, false, { entryPresentation: presentation });
    return player.isOpen?.() && player.getFoundUpId?.() === lane.foundup_id;
  }

  function setScopedTheater(enabled) {
    if (!fixedVideoField) return;
    scopedTheaterRequested = enabled;
    var player = window.mallVideoPlayer;
    if (player?.isMallHidden?.()) return;
    var lane = mallCatalog[0];
    // Keep the immersive WikiTube dialog's inert siblings mounted until it closes.
    if (document.getElementById('videoPlayerFullscreen')?.getAttribute('aria-modal') === 'true') return;
    if (!enabled && player.isTheater() && scopedPhoneIndices) {
      var activeIndex = player.getCurrentIndex();
      // Keep an out-of-filter desktop selection visible while it is playing.
      scopedPhonePlaybackIndices = scopedPhoneIndices.includes(activeIndex) ? null : [activeIndex, ...scopedPhoneIndices];
    }
    syncScopedTiles();
    if (enabled) {
      if (player.isOpen()) {
        tileField.querySelector('[data-video-replaced]')?.removeAttribute('data-video-replaced');
        player.setTheater?.(true);
      } else {
        if (scopedPlaybackDismissed) return;
        var restoredIndex = lane.videos.findIndex(function(video) {
          return video.video_id === scopedTheaterState?.videoId;
        });
        openScopedVideo(Math.max(0, restoredIndex), false);
      }
      return;
    }
    if (!player.isTheater?.()) return;

    rememberTheater();
    var index = player.getCurrentIndex();
    var tile = getScopedTile(index);
    player.setTheater(false, tile);
    if (tile) {
      tileField.querySelector('.mall-tile[aria-current]')?.removeAttribute('aria-current');
      tile.setAttribute('aria-current', 'true');
      tile.scrollIntoView({ block: 'center', behavior: 'instant' });
      scopedPlaybackPosition = captureFixedPosition(tile);
    }
    pushScopedPlayerHistory(lane.foundup_id);
  }

  function pushScopedPlayerHistory(foundupId) {
    if (window.history.state?.[SCOPED_PLAYER_HISTORY] !== foundupId) {
      window.history.pushState({ ...window.history.state, [SCOPED_PLAYER_HISTORY]: foundupId }, '');
    }
  }

  function syncScopedActiveTile(activeIndex) {
    tileField.querySelector('.mall-tile[aria-current]')?.removeAttribute('aria-current');
    var activeTile = getScopedTile(activeIndex);
    if (activeTile) activeTile.setAttribute('aria-current', 'true');
    return activeTile;
  }

  // Trial's first action enters through the existing scoped tile lifecycle.
  function openFirstHpcVideo() {
    if (!window.mallVideoProjection?.isHpcHudTrial?.() || !fixedVideoField ||
        mallCatalog[0]?.foundup_id !== 'hpc' || window.mallVideoPlayer?.isOpen?.()) return false;
    var videos = mallCatalog[0].videos;
    var sequence = scopedVisibleIndices() || videos.map(function (_, index) { return index; });
    var first = sequence.find(function (index) { return !!videos[index] && matchesScopedVideo(videos[index], scopedPhoneQuery); });
    if (first === undefined) return false;
    openScopedVideo(first, false);
    return window.mallVideoPlayer?.isOpen?.() && window.mallVideoPlayer.getFoundUpId() === 'hpc' &&
      window.mallVideoPlayer.getCurrentIndex() === first;
  }

  function openScopedVideo(index, immersive, options) {
    var player = window.mallVideoPlayer;
    var lane = mallCatalog[0];
    if (!player || !lane?.videos?.[index]) return;
    syncScopedTiles();
    var tile = getScopedTile(index);
    if (!tile) return;
    var tileActivation = options?.tileActivation === true;
    if (tileActivation) scopedPlaybackDismissed = false;
    var entryPresentation = ['floating', 'wikitube', 'full-video'].includes(options?.entryPresentation)
      ? options.entryPresentation : null;
    var theater = !tileActivation && !entryPresentation && scopedTheaterRequested && !immersive;
    var autoplay = !entryPresentation && (theater || canAutoplayFromTile(tile));

    var samePlayer = player.isOpen() && player.getFoundUpId() === lane.foundup_id;
    if (samePlayer && player.isMallHidden?.() && player.getCurrentIndex() === index) {
      return player.resumeFromMall({ tileActivation: tileActivation, autoplay: autoplay });
    }
    // A new deliberate selection owns the visible grid caller. Resuming the
    // old retained theater first can hide/reflow that grid before capture.
    var activationCaller = tileActivation && player.isMallHidden?.()
      ? capturePlayerCaller(lane, tile) : null;
    if (player.isMallHidden?.()) {
      if (!samePlayer || player.resumeFromMall({ fromHistory: true, autoplay: false }) === false) {
        player.close({ restore: false });
        samePlayer = false;
      }
    }
    if (samePlayer && !tileActivation) {
      if (player.getCurrentIndex() === index) {
        if (immersive) {
        if (player.isTheater?.()) player.setTheater(false, tile);
        player.openWikiTube ? player.openWikiTube() : player.expandInline();
      }
        else if (player.isTucked?.()) player.untuck();
        else if (autoplay && player.getPlaybackSnapshot?.()?.state !== 'playing') {
          player.selectVideo?.(index, { autoplay: true, returnTile: tile });
        }
        return;
      }
      syncScopedActiveTile(index);
      if (!theater && !entryPresentation) pushScopedPlayerHistory(lane.foundup_id);
      if (immersive && !player.isWikiTube?.()) {
        player.selectVideo?.(index, { autoplay: autoplay, returnTile: tile });
        player.openWikiTube?.();
        return;
      }
      if (typeof player.selectVideo === 'function') {
        player.selectVideo(index, { autoplay: autoplay, returnTile: tile });
        return;
      }
    }

    if (!samePlayer || !tileActivation) player.close({ restore: false });
    syncScopedTiles();
    tile = getScopedTile(index);
    if (!tile) return;
    scopedPlaybackPosition = captureFixedPosition(theater ? null : tile);
    if (!theater && !entryPresentation) pushScopedPlayerHistory(lane.foundup_id);
    syncScopedActiveTile(index);

    player.open(lane.foundup_id, lane.videos, index, {
      getCanvasLeaf: canvasLeafProvider(lane),
      ...preparePlayerReturn(lane, tile, activationCaller),
      tileActivation: tileActivation,
      ...(entryPresentation ? { entryPresentation: entryPresentation } : {}),
      floating: entryPresentation ? entryPresentation === 'floating' : !immersive && !theater,
      scoped: true,
      returnTile: tile,
      theater: theater,
      query: scopedTheaterState?.query,
      queueQuery: entryPresentation ? (scopedTheaterState?.query ?? scopedPhoneQuery) : scopedPhoneQuery,
      matchesQuery: matchesScopedVideo,
      autoplay: autoplay,
      onSelectChange: function(nextIdx) {
        if (!fixedVideoField) return;
        var nextTile = syncScopedActiveTile(nextIdx);
        if (nextTile) scopedPlaybackPosition = captureFixedPosition(theater ? null : nextTile);
      },
      onClose: function(restore, lifecycle) {
        if ((restore || lifecycle?.dismissPlayback) && !lifecycle?.preserveQueueOwner) scopedPlaybackDismissed = true;
        if (restore && !lifecycle?.preserveQueueOwner && fixedVideoField &&
            mallCatalog[0]?.foundup_id === lane.foundup_id) {
          scopedTheaterRequested = false;
          window.mallStateRestore?.setScopedPresentation?.('grid');
        }
        tileField.querySelector('[data-video-replaced]')?.removeAttribute('data-video-replaced');
        tileField.querySelector('.mall-tile[aria-current]')?.removeAttribute('aria-current');
        var hadFilterInjection = !!scopedPhonePlaybackIndices;
        var position = scopedPlaybackPosition;
        scopedPlaybackPosition = null;
        scopedPhonePlaybackIndices = null;
        if (restore) {
          syncScopedTiles();
          if (hadFilterInjection && position) restoreVideoGridState(position);
          if (window.history.state?.[SCOPED_PLAYER_HISTORY] === lane.foundup_id) window.history.back();
        }
      }
    });
  }

  function bindScopedPlayerHistory(foundupId) {
    // A reload never reopens playback, even if it occurred on the player entry.
    if (window.history.state?.[SCOPED_PLAYER_HISTORY] === foundupId) {
      var state = { ...window.history.state };
      delete state[SCOPED_PLAYER_HISTORY];
      window.history.replaceState(state, '');
    }
    window.addEventListener('popstate', function() {
      if (window.history.state?.[SCOPED_PLAYER_HISTORY] === foundupId &&
          window.mallVideoPlayer?.getFoundUpId() === foundupId && window.mallVideoPlayer.isMallHidden?.()) {
        window.mallVideoPlayer.resumeFromMall({ fromHistory: true, autoplay: false });
      } else if (window.history.state?.[SCOPED_PLAYER_HISTORY] !== foundupId &&
          window.mallVideoPlayer?.getFoundUpId() === foundupId &&
          !window.mallVideoPlayer.isTheater?.() && !window.mallVideoPlayer.isMallHidden?.()) {
        window.mallVideoPlayer.returnToMall({ fromHistory: true });
      }
    });
  }

  function openFullscreenFromTile(index) {
    stopInlinePreview();
    if (fixedVideoField) {
      openScopedVideo(index, true);
      return;
    }
    if (expandedFoundUp === null && isPropertyListing(mallCatalog[index])) {
      togglePlay(index);
      return;
    }
    if (entityPortraitField && expandedFoundUp === null && mallCatalog[index]?.video_count > 0) {
      openEntityVideos(index, { immersive: true });
      return;
    }
    if (!window.mallVideoPlayer) return;
    if (usesMemberVideoPlayer()) {
      openDesktopVideo(index, true);
      return;
    }

    if (expandedFoundUp !== null) {
      // Expanded mode: tiles are individual videos from one FoundUp
      var parentItem = mallCatalog[expandedFoundUp];
      if (!parentItem || !parentItem.videos || !parentItem.videos.length) return;
      var foundupId = parentItem.foundup_id || parentItem.id || '';
      var activeQuery = activeScopeQuery();
      window.mallVideoPlayer.open(foundupId, parentItem.videos, index, {
        getCanvasLeaf: canvasLeafProvider(parentItem),
        query: activeQuery || '',
        queueQuery: activeQuery,
        matchesQuery: matchesScopedVideo
      });
    } else {
      // Mall mode: tiles are FoundUps — open queue at first video (or enter member projection)
      var item = mallCatalog[index];
      if (!item) return;
      var foundupId = item.foundup_id || item.id || '';
      var queue = item.videos || [];
      if (!queue.length) {
        if (foundupId && window.mallVideoProjection?.memberPath?.(foundupId)) {
          togglePlay(index);
        }
        return;
      }
      var activeMallQuery = activeScopeQuery();
      var startIdx = 0;
      if (activeMallQuery) {
        var matchedIdx = queue.findIndex(function(video) { return matchesScopedVideo(video, activeMallQuery); });
        if (matchedIdx >= 0) startIdx = matchedIdx;
      }
      window.mallVideoPlayer.open(foundupId, queue, startIdx, {
        getCanvasLeaf: canvasLeafProvider(item),
        query: activeMallQuery || '',
        queueQuery: activeMallQuery,
        matchesQuery: matchesScopedVideo
      });
    }
  }

  function activeScopeQuery() {
    if (!currentFieldScope || typeof currentFieldScope.query !== 'string') return '';
    return (currentFieldScope.type === 'query' || currentFieldScope.type === 'tag')
      ? currentFieldScope.query.trim().slice(0, 300)
      : '';
  }

  function openDesktopVideo(index, immersive, opts) {
    var player = window.mallVideoPlayer;
    var tile = getTileElement(index);
    var lane = mallCatalog[expandedFoundUp ?? index];
    var activeQueueQuery = typeof opts?.queueQuery === 'string'
      ? opts.queueQuery.trim().slice(0, 300)
      : activeScopeQuery();
    var videoIndex = Number.isInteger(opts?.videoIndex) && opts.videoIndex >= 0
      ? opts.videoIndex
      : (expandedFoundUp === null ? 0 : index);
    if (expandedFoundUp === null && opts?.videoIndex === undefined && activeQueueQuery && Array.isArray(lane?.videos)) {
      var firstMatch = lane.videos.findIndex(function(video) {
        return matchesScopedVideo(video, activeQueueQuery);
      });
      if (firstMatch >= 0) videoIndex = firstMatch;
    }
    if (!tile || !lane?.videos?.[videoIndex]) return false;
    var targetFoundUpId = lane.foundup_id || lane.id;
    var autoplay = opts?.autoplay !== undefined ? opts.autoplay : canAutoplayFromTile(tile);
    var activationCaller = opts?.caller;
    if (!activationCaller && opts?.tileActivation && player.isMallHidden?.() &&
        (player.getFoundUpId?.() !== targetFoundUpId || player.getCurrentIndex() !== videoIndex)) {
      activationCaller = capturePlayerCaller(lane, tile);
    }
    if (player.isMallHidden?.() && player.getFoundUpId?.() === targetFoundUpId) {
      if (player.getCurrentIndex() === videoIndex) {
        return player.resumeFromMall({ tileActivation: opts?.tileActivation === true, autoplay: autoplay });
      }
      if (player.resumeFromMall({ fromHistory: true, autoplay: false }) === false) return false;
    }
    var selectedScope = isSelectedEntityScope();
    var scopeEpoch = selectionEpoch;
    var wantTheater = !opts?.tileActivation && !immersive && selectedScope && selectedDesktop();

    if (!opts?.tileActivation && desktopInlineTile === tile && opts?.videoIndex === undefined && player.isOpen() && player.getFoundUpId?.() === targetFoundUpId) {
      if (immersive) {
        if (player.isTheater?.()) player.setTheater(false, tile);
        player.openWikiTube ? player.openWikiTube() : player.expandInline();
      }
      else if (player.isTucked?.()) player.untuck();
      else if (autoplay && player.getPlaybackSnapshot?.()?.state !== 'playing') {
        player.selectVideo?.(player.getCurrentIndex(), { autoplay: true, returnTile: tile });
      }
      return true;
    }

    stopInlinePreview();
    if (desktopInlineTile && desktopInlineTile !== tile) {
      desktopInlineTile.removeAttribute('aria-current');
      desktopInlineTile = null;
    }
    var returnOptions = preparePlayerReturn(lane, tile, activationCaller);
    tile.setAttribute('aria-current', 'true');
    desktopInlineTile = tile;
    tileFieldWrapper.classList.add('member-inline-open');

    player.openDesktopVideo(targetFoundUpId, lane.videos, videoIndex, {
      getCanvasLeaf: canvasLeafProvider(lane),
      ...returnOptions,
      tileActivation: opts?.tileActivation === true,
      interactiveId: opts?.interactiveId,
      floating: !immersive && !wantTheater,
      theater: wantTheater,
      onQueueEnd: selectedScope ? async function() {
        var batch = await loadSelectedPage();
        return selectionEpoch === scopeEpoch && batch.length > 0;
      } : undefined,
      onPinchReturn: selectedScope ? returnEntityToMall : undefined,
      returnFocusTo: tile,
      matchesQuery: matchesScopedVideo,
      query: activeQueueQuery,
      queueQuery: activeQueueQuery,
      autoplay: autoplay,
      muted: opts?.muted === true,
      onSelectChange: function(nextIdx) {
        if (selectedScope) selectedVideoIndex = nextIdx;
        if (expandedFoundUp !== null) {
          tileField.querySelector('.mall-tile[aria-current]')?.removeAttribute('aria-current');
          var nextTile = getTileElement(nextIdx);
          if (nextTile) {
            nextTile.setAttribute('aria-current', 'true');
            desktopInlineTile = nextTile;
          }
        }
      },
      onClose: function(restore, lifecycle) {
        if (!lifecycle?.preserveQueueOwner) {
          tileField.querySelector('.mall-tile[aria-current]')?.removeAttribute('aria-current');
          tileFieldWrapper.classList.remove('member-inline-open');
          desktopInlineTile = null;
        }
        // Final player Close disposes playback, not the selected field's pager.
        // The field remains browsable and owns cancellation on scope changes.
        // Its bounded page may finish, but the player's generation/intent gate
        // prevents that completion from recreating a closed provider/session.
        if (!lifecycle?.preserveQueueOwner) retainedLane = null;
        if (!lifecycle?.preserveQueueOwner) playerCaller = null;
      }
    });
    return true;
  }

  // Reused9bac read model: current public video only, not graph membership or a new query owner.
  function canvasLeafProvider(record) {
    var foundupId = record.foundup_id || record.id;
    var contentEpoch = selectionEpoch, canvasCatalogEpoch = catalogEpoch;
    var canvasProjection = currentProjection, canvasFieldScope = currentFieldScope;
    return function(videoId, activeVideo, requestedKind) {
        if (canvasCatalogEpoch !== catalogEpoch || contentEpoch !== selectionEpoch ||
            currentProjection !== canvasProjection || currentFieldScope !== canvasFieldScope ||
            !mallCatalog.includes(record) || mallCatalog.filter(function(item) {
              return (item.foundup_id || item.id) === foundupId;
            }).length !== 1) return null;
        if (!Array.isArray(record.videos)) return null;
        var matches = record.videos.filter(function(item) {
          return (item.video_id || item.videoId || item.id) === videoId;
        });
        if (matches.length !== 1) return null;
        var video = matches[0];
        if (typeof videoId !== 'string' || !videoId || !video || video !== activeVideo) return null;
        if (requestedKind === 'image') {
          if (foundupId !== 'hpc' || record.canonical_foundup_id !== 'hpc') return null;
          return {
            kind: 'image', tileId: 'hpc-banner-public-image', sourceVideoId: videoId,
            foundupId: foundupId, rootScope: fixedVideoField ? foundupId : 'mall',
            sourceRevision: '8f7dbb210a7c912461b59b94626e44eb84859974',
            image: {
              path: '/member/hpc-banner.webp', mime: 'image/webp', bytes: 146984,
              gitBlob: 'a7a299914be689411c97e4ec6c9361371e9b6869',
              sha256: '12dc9f3e88bc60f9367d4d9290d67cc7881631ab62446d69e9f86397293933f9',
              title: 'HPC banner artwork', alt: 'Existing HPC public banner artwork'
            }
          };
        }
        if (requestedKind === 'interactive') {
          if (foundupId !== 'eduit' || (record.canonical_foundup_id && record.canonical_foundup_id !== 'eduit')) return null;
          return {
            kind: 'interactive',
            activityId: 'sumophonics',
            tileId: 'eduit:sumophonics',
            foundupId: foundupId,
            rootScope: fixedVideoField ? foundupId : 'mall',
            title: 'Sumo Phonics'
          };
        }
        if (requestedKind === 'games') {
          if (foundupId !== 'eduit' || (record.canonical_foundup_id && record.canonical_foundup_id !== 'eduit')) return null;
          return {
            kind: 'interactive',
            activityId: 'games',
            tileId: 'eduit:games',
            foundupId: foundupId,
            rootScope: fixedVideoField ? foundupId : 'mall',
            title: 'EDUIT Games',
            storytime: {
              identityId: 'kids_episodes',
              route: '/eduit/storytime/',
              embedRoute: '/eduit/storytime/?embed=1',
              title: 'Storytime · Little Shrew'
            },
            leaves: ['storytime', 'sumophonics']
          };
        }
        if (requestedKind && requestedKind !== 'about') return null;
        function text(value, max) { return typeof value === 'string' ? value.slice(0, max) : ''; }
        return {
          kind: 'about', tileId: videoId, foundupId: foundupId,
          rootScope: fixedVideoField ? foundupId : 'mall',
          content: {
            foundupId: foundupId,
            name: text(video.title, 500) || text(record.name || record.title, 500) || foundupId,
            tagline: [record.name || record.title || foundupId, video.source_label,
              video.editorial_label, text(video.timestamp, 10)].filter(function(value) {
                return typeof value === 'string';
              }).join(' · ').slice(0, 800),
            outcome: text(record.outcome, 2000), solution: text(record.solution, 2000),
            pain: text(record.pain, 2000)
          }
        };
    };
  }

  function getActiveVideo() {
    if (fixedVideoField || groupDefinitions !== null) return null;
    var player = window.mallVideoPlayer;
    if (player && typeof player.isOpen === 'function' && player.isOpen() && !player.isMallHidden?.()) {
      var foundupId = player.getFoundUpId?.();
      var videoId = player.getCurrentVideoId?.();
      if (!videoId && foundupId) {
        var lane = mallCatalog.find(function(item) { return (item.foundup_id || item.id) === foundupId; }) ||
          fullCatalog.find(function(item) { return (item.foundup_id || item.id) === foundupId; });
        var idx = player.getCurrentIndex?.() ?? -1;
        var v = lane?.videos?.[idx];
        videoId = v ? (v.video_id || v.videoId || v.id || null) : null;
      }
      if (foundupId && videoId) {
        return {
          foundupId: foundupId,
          videoId: videoId,
          queueQuery: (player.getQueueQuery?.() || activeScopeQuery()).slice(0, 300)
        };
      }
    }
    if (playingIndex !== null) {
      var activeLane = expandedFoundUp !== null ? mallCatalog[expandedFoundUp] : mallCatalog[playingIndex];
      var activeFid = activeLane && (activeLane.foundup_id || activeLane.id);
      var vIdx = expandedFoundUp !== null ? playingIndex : laneVideoIndex;
      var pv = activeLane?.videos?.[vIdx];
      var pvId = pv ? (pv.video_id || pv.videoId || pv.id || null) : null;
      if (activeFid && pvId) {
        return {
          foundupId: activeFid,
          videoId: pvId,
          queueQuery: activeScopeQuery()
        };
      }
    }
    return null;
  }

  function restoreActiveVideo(activeVideo) {
    if (fixedVideoField || groupDefinitions !== null || !activeVideo || typeof activeVideo !== 'object') return false;
    var foundupId = activeVideo.foundupId;
    var videoId = activeVideo.videoId;
    var queueQuery = typeof activeVideo.queueQuery === 'string' ? activeVideo.queueQuery.slice(0, 300) : '';
    if (!foundupId || !videoId) return false;
    if (entityPortraitField && catalogPager) return openEntityById(foundupId, { autoplay: false, videoId: videoId, queueQuery: queueQuery });
    var laneIndex = mallCatalog.findIndex(function(item) {
      return (item.foundup_id || item.id) === foundupId;
    });
    if (laneIndex < 0) return false;
    var lane = mallCatalog[laneIndex];
    if (!Array.isArray(lane?.videos) || !lane.videos.length) return false;
    var videoIndex = lane.videos.findIndex(function(video) {
      return (video.video_id || video.videoId || video.id) === videoId;
    });
    if (videoIndex < 0) return false;
    if (usesMemberVideoPlayer()) {
      return openDesktopVideo(laneIndex, false, {
        videoIndex: videoIndex,
        queueQuery: queueQuery,
        autoplay: false
      });
    }
    if (window.mallVideoPlayer && typeof window.mallVideoPlayer.open === 'function') {
      window.mallVideoPlayer.open(foundupId, lane.videos, videoIndex, {
        getCanvasLeaf: canvasLeafProvider(lane),
        query: queueQuery,
        queueQuery: queueQuery,
        matchesQuery: matchesScopedVideo,
        autoplay: false
      });
      return true;
    }
    return false;
  }

  function canAutoplayFromTile(tile) {
    if (tile?.classList.contains('mall-member-card')) return true;
    // YouTube requires at least 120 × 70 CSS pixels for an autoplay trigger.
    var rect = tile?.getBoundingClientRect();
    return !!rect && rect.width >= 120 && rect.height >= 70;
  }

  function sizeMemberVideoSlot(slot) {
    if (!slot || !slot.style) return;
    var columns = window.getComputedStyle(tileField).gridTemplateColumns.split(' ');
    var width = parseFloat(columns[0]) || 1;
    if (columns.length > 1) {
      slot.style.setProperty('--member-inline-columns', Math.min(columns.length, Math.ceil(360 / width)));
    }
  }

  /**
   * Get tile element by index
   * @param {number} index - Tile index
   * @returns {HTMLElement|null}
   */
  function getTileElement(index) {
    if (!tileField) return null;
    var numericIndex = Number(index);
    if (!Number.isInteger(numericIndex) || numericIndex < 0) return null;
    if (isEntityGrid() && numericIndex < mallCatalog.length && numericIndex >= entityRenderedCount) {
      renderTiles(Math.ceil((numericIndex + 1) / FIXED_VIDEO_BATCH) * FIXED_VIDEO_BATCH);
    }
    if (!isEntityGrid() && (isSelectedEntityScope() || usesProgressivePatchGrid()) && numericIndex < getExpandedVideos().length && numericIndex >= fixedRenderedCount) {
      renderTiles(Math.ceil((numericIndex + 1) / activePatchBatchSize()) * activePatchBatchSize());
    }
    return tileField.querySelector('.mall-tile[data-index="' + numericIndex + '"]');
  }

  /** Materialize only the batches needed to restore a public-grid scroll position. */
  function restoreBrowsePosition(top, left) {
    if (!isEntityGrid() || !tileFieldWrapper || !Number.isFinite(top) || top < 0) return false;
    while (entityRenderedCount < mallCatalog.length &&
        tileFieldWrapper.scrollHeight - tileFieldWrapper.clientHeight < top) {
      renderTiles(entityRenderedCount + FIXED_VIDEO_BATCH);
    }
    // Restoration must settle before a FLIP transition measures its target.
    var scrollLeft = Number.isFinite(left) && left >= 0 ? left : tileFieldWrapper.scrollLeft;
    tileFieldWrapper.scrollTo({ top: top, left: scrollLeft, behavior: 'instant' });
    return true;
  }

  async function restoreBrowseCaller(foundupId, top, left) {
    if (!isEntityGrid() || !tileFieldWrapper) return false;
    var epoch = catalogEpoch;
    var index = mallCatalog.findIndex(function(item) { return item.foundup_id === foundupId; });
    restoreBrowsePosition(top, left);
    while (catalogPager?.hasMore && (index < 0 || tileFieldWrapper.scrollHeight - tileFieldWrapper.clientHeight < top)) {
      var batch = await loadCatalogPage();
      if (epoch !== catalogEpoch || !isEntityGrid()) return false;
      if (!batch.length) break;
      index = mallCatalog.findIndex(function(item) { return item.foundup_id === foundupId; });
      restoreBrowsePosition(top, left);
    }
    var tile = index < 0 ? null : getTileElement(index);
    restoreBrowsePosition(top, left);
    tile?.focus({ preventScroll: true });
    return !!tile;
  }

  /**
   * Check if reduced-motion is preferred
   * @returns {boolean}
   */
  function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  }

  /**
   * Create FLIP transition layer for expand/collapse animation
   * @param {DOMRect} sourceRect - Starting bounding rect
   * @param {string} backgroundImage - CSS background-image value
   * @param {string} backgroundColor - Fallback background color
   * @returns {HTMLElement} Transition layer element
   */
  function createFlipLayer(sourceRect, backgroundImage, backgroundColor) {
    var layer = document.createElement('div');
    layer.className = 'mall-flip-layer';
    layer.style.left = sourceRect.left + 'px';
    layer.style.top = sourceRect.top + 'px';
    layer.style.width = sourceRect.width + 'px';
    layer.style.height = sourceRect.height + 'px';
    if (backgroundImage) {
      layer.style.backgroundImage = backgroundImage;
    }
    if (backgroundColor) {
      layer.style.backgroundColor = backgroundColor;
    }
    document.body.appendChild(layer);
    return layer;
  }

  /**
   * Clean up FLIP transition layer
   * @param {HTMLElement} layer - Transition layer to remove
   */
  function cleanupFlipLayer(layer) {
    if (layer && layer.parentNode) {
      layer.parentNode.removeChild(layer);
    }
  }

  /**
   * Expand a FoundUp into its video field
   * @param {number} index - FoundUp index in catalog
   */
  function expandFoundUp(index) {
    if (fixedVideoField || expandedFoundUp === index) return;
    if (isPropertyListing(mallCatalog[index])) {
      togglePlay(index);
      return;
    }
    stopInlinePreview();

    var item = mallCatalog[index];
    if (!item || !item.videos || !item.videos.length) {
      console.warn('[mall-tile-field] Cannot expand: no videos for FoundUp', index);
      return;
    }

    var sourceTile = getTileElement(index);
    var sourceRect = sourceTile ? sourceTile.getBoundingClientRect() : null;
    var reducedMotion = prefersReducedMotion();

    if (expandedFoundUp === null) browseScrollTop = tileFieldWrapper.scrollTop;

    // Store source index and visual for collapse animation continuity
    expandSourceIndex = index;
    var bgImage = sourceTile ? sourceTile.style.backgroundImage || '' : '';
    var bgColor = sourceTile ? window.getComputedStyle(sourceTile).backgroundColor : '';
    expandSourceVisual = { bgImage: bgImage, bgColor: bgColor };

    // FLIP animation (skip if reduced motion)
    if (sourceRect && !reducedMotion) {
      var flipLayer = createFlipLayer(sourceRect, bgImage, bgColor);

      // Target: full viewport (the expanded field area)
      var targetRect = tileField.getBoundingClientRect();

      // Force reflow to establish initial geometry
      void flipLayer.offsetWidth;

      // Add transition class BEFORE setting target (enables CSS transition)
      flipLayer.classList.add('flip-animating');

      // Force another reflow so browser registers the transition
      void flipLayer.offsetWidth;

      // Animate to target geometry
      flipLayer.style.left = targetRect.left + 'px';
      flipLayer.style.top = targetRect.top + 'px';
      flipLayer.style.width = targetRect.width + 'px';
      flipLayer.style.height = targetRect.height + 'px';
      flipLayer.style.borderRadius = '0';

      // Render actual content during animation
      tileField.classList.add('transitioning');
      expandedFoundUp = index;
      playingIndex = null;
      renderTiles();
      bindInteractions();

      // Cleanup after animation
      setTimeout(function() {
        cleanupFlipLayer(flipLayer);
        tileField.classList.remove('transitioning');
        if (collapseHint && expandedFoundUp === index) {
          collapseHint.classList.add('visible');
        }
      }, 300);
    } else {
      // Reduced motion or no source: instant transition
      tileField.classList.add('transitioning');

      {
        expandedFoundUp = index;
        playingIndex = null;
        renderTiles();
        bindInteractions();
        tileField.classList.remove('transitioning');
        if (collapseHint && expandedFoundUp === index) {
          collapseHint.classList.add('visible');
        }
      }
    }
  }

  /**
   * Collapse expanded video field back to Mall
   */
  function collapseFoundUp(options) {
    if ((expandedFoundUp === null && !rootCanvasActive) || fixedVideoField) return;
    stopInlinePreview();
    if (isEntityContainerScope()) {
      returnEntityToMall(options);
      return;
    }
    if (entityPortraitField && !options?.retainPlayback) cancelEntitySelection();

    // Hide collapse hint first
    if (collapseHint) {
      collapseHint.classList.remove('visible');
    }

    var sourceIndex = expandSourceIndex;
    if (entityPortraitField && catalogRefreshPending) {
      var sourceId = mallCatalog[sourceIndex]?.foundup_id;
      mallCatalog = filterByScope(currentFieldScope);
      originalOrder = mallCatalog.slice();
      mallCatalog = sortByProjection(currentProjection);
      sourceIndex = mallCatalog.findIndex(function(item) { return item.foundup_id === sourceId; });
      expandSourceIndex = sourceIndex;
      catalogRefreshPending = false;
    }
    var expandedRect = tileField.getBoundingClientRect();
    var reducedMotion = prefersReducedMotion();

    if (options?.retainPlayback) {
      expandedFoundUp = null;
      playingIndex = null;
      renderTiles();
      bindInteractions();
      if (playerCaller) restorePlayerCaller(playerCaller);
      expandSourceIndex = null;
      expandSourceVisual = null;
      return;
    }

    // FLIP animation (skip if reduced motion)
    if (sourceIndex !== null && expandSourceVisual && !reducedMotion) {
      // Use stored source visual for continuity (not first tile in expanded view)
      var bgImage = expandSourceVisual.bgImage || '';
      var bgColor = expandSourceVisual.bgColor || '';
      var flipLayer = createFlipLayer(expandedRect, bgImage, bgColor);
      flipLayer.style.borderRadius = '0';

      // Render mall tiles (to get target rect)
      tileField.classList.add('transitioning');
      expandedFoundUp = null;
      playingIndex = null;
      renderTiles();
      bindInteractions();
      if (isEntityGrid() && sourceIndex !== null) getTileElement(sourceIndex);
      if (!restoreBrowsePosition(browseScrollTop, 0)) tileFieldWrapper.scrollTop = browseScrollTop;

      // Find target tile position
      var targetTile = getTileElement(sourceIndex);
      var targetRect = targetTile ? targetTile.getBoundingClientRect() : null;

      if (targetRect) {
        // Force reflow to establish initial geometry
        void flipLayer.offsetWidth;

        // Add transition class BEFORE setting target (enables CSS transition)
        flipLayer.classList.add('flip-collapsing');

        // Force another reflow so browser registers the transition
        void flipLayer.offsetWidth;

        // Animate to target tile position
        flipLayer.style.left = targetRect.left + 'px';
        flipLayer.style.top = targetRect.top + 'px';
        flipLayer.style.width = targetRect.width + 'px';
        flipLayer.style.height = targetRect.height + 'px';
        flipLayer.style.borderRadius = '';  // Return to tile radius

        // Cleanup after animation
        setTimeout(function() {
          cleanupFlipLayer(flipLayer);
          tileField.classList.remove('transitioning');
          expandSourceIndex = null;
          expandSourceVisual = null;
        }, 270);
      } else {
        // No target found, instant cleanup
        cleanupFlipLayer(flipLayer);
        tileField.classList.remove('transitioning');
        expandSourceIndex = null;
        expandSourceVisual = null;
      }
    } else {
      // Reduced motion: instant transition
      tileField.classList.add('transitioning');

      {
        expandedFoundUp = null;
        playingIndex = null;
        renderTiles();
        bindInteractions();
        if (isEntityGrid() && sourceIndex !== null) getTileElement(sourceIndex);
        if (!restoreBrowsePosition(browseScrollTop, 0)) tileFieldWrapper.scrollTop = browseScrollTop;
        tileField.classList.remove('transitioning');
        expandSourceIndex = null;
        expandSourceVisual = null;
      }
    }
  }

  // Shared browsing layout. Catalog indexes remain stable inside grouped DOM rows.
  function captureRowOffsets() {
    if (tileField) tileField.querySelectorAll('[data-row-key]').forEach(function(row) {
      rowOffsets[row.dataset.rowKey] = row.scrollLeft;
    });
    return Object.assign({}, rowOffsets);
  }

  function restoreRowOffsets(offsets) {
    if (!offsets || typeof offsets !== 'object') return;
    Object.keys(offsets).forEach(function(key) {
      if (Number.isFinite(offsets[key]) && offsets[key] >= 0) rowOffsets[key] = offsets[key];
    });
    if (tileField) tileField.querySelectorAll('[data-row-key]').forEach(function(row) {
      row.scrollLeft = rowOffsets[row.dataset.rowKey] || 0;
    });
  }

  function setLayoutMode(mode) {
    if (mode !== 'rows' && mode !== 'grid') return false;
    if (entityPortraitField && mode !== 'grid') return false;
    // A product adapter owns its geographic projection. Category/grid controls
    // cannot silently replace that declaration or report an unapplied change.
    if (groupDefinitions !== null) return false;
    stopInlinePreview();
    layoutMode = mode;
    if (tileField) { renderTiles(); bindInteractions(); }
    return true;
  }

  // Projection changes invalidate index-based media state.
  function resetMediaScope() {
    if (entityPortraitField && !window.mallVideoPlayer?.isMallHidden?.()) cancelEntitySelection();
    stopInlinePreview();
    expandedFoundUp = null;
    expandSourceIndex = null;
    if (collapseHint) collapseHint.classList.remove('visible');
  }

  // Bounded local catalog search, not semantic ranking or a conversation runtime.
  function searchCatalog(query) {
    if (typeof document !== 'undefined') document.getElementById?.('mallUnavailableBanner')?.remove?.();
    if (fractalGraph) {
      currentFractalQuery = typeof query === 'string' ? query.trim().slice(0, 300) : '';
      var searchInput = fractalControlsEl && fractalControlsEl.querySelector('[data-fractal-search-input]');
      if (searchInput) searchInput.value = currentFractalQuery;
      currentFieldScope = currentFractalQuery ? { type: 'query', query: currentFractalQuery } : null;
      renderFractalGrid();
      window.mallStateRestore?.save?.();
      return Promise.resolve();
    }
    // Geographic filters belong to the registered domain adapter, including
    // clearing a query. Preserve its form, URL and catalog as one state owner.
    if (groupDefinitions !== null) return false;
    if (typeof query !== 'string') return;
    query = query.trim().slice(0, 300);
    if (isEntityContainerScope()) {
      entityContainerQuery = query;
      renderTiles();
      bindInteractions();
      return Promise.resolve();
    }
    if (!query) { clearFieldScope(); return; }
    var scope = { type: 'query', query: query };
    setFieldScope(scope);
    return (async function() {
      // An explicit search may inspect small metadata pages, never other queues.
      while (catalogPager?.hasMore && currentFieldScope === scope && !isSelectedEntityScope()) {
        if (!(await loadCatalogPage()).length) break;
      }
      window.mallStateRestore?.save?.();
    })();
  }

  function matchesCatalogQuery(item, query) {
    var normalized = query.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, ' ').trim().replace(/\s+/g, ' ');
    // Only remove a recognized leading request. Keep negation, budgets and
    // other unsupported constraints as literal terms; this is not intent AI.
    normalized = normalized.replace(/^(?:hey\s+)?(?:red\s+dog\s+)?(?:please\s+)?(?:i\s+(?:m|am)\s+looking\s+for|show\s+me|find|browse)\s+/, '');
    var words = normalized.split(/\s+/).filter(function(word) {
      return word && !['hey', 'please', 'show', 'me', 'find', 'browse', 'on', 'in', 'about', 'the', 'some'].includes(word);
    });
    var wantsVideos = words.some(function(word) { return word === 'videos' || word === 'video'; });
    if (wantsVideos && !(item.videos?.length || item.video_count)) return false;
    words = words.filter(function(word) { return word !== 'videos' && word !== 'video'; });
    var clothingTerms = 'clothes clothing apparel fashion';
    var aliases = { houses: 'house housing homes property real-estate', house: 'house housing homes property real-estate',
      cars: 'car cars automotive vehicles', clothes: clothingTerms, clothing: clothingTerms, apparel: clothingTerms };
    var metadata = [item.foundup_id, canonicalFoundUpId(item), item.name, item.title, item.description, item.tagline, item.creator, item.creator_display,
      item.entity, item.category, item.topic_family, item.geo, item.tags].concat((item.videos || []).map(function(video) {
        return [video.title, video.description, video.tags, video.geo].join(' ');
      })).join(' ').toLowerCase();
    return words.every(function(word) {
      return (aliases[word] || word).split(' ').some(function(term) { return metadata.indexOf(term) !== -1; });
    });
  }

  // ========== Motion Mode Control ==========

  /**
   * Set field motion mode
   * @param {string} mode - 'snap' | 'glide'
   */
  function setMotionMode(mode) {
    if (mode !== 'snap' && mode !== 'glide') {
      mode = 'snap';
    }
    motionMode = mode;

    if (tileFieldWrapper) {
      tileFieldWrapper.classList.toggle('motion-glide', mode === 'glide');
      tileFieldWrapper.classList.toggle('motion-snap', mode === 'snap');
    }
  }

  /**
   * Get current motion mode
   * @returns {string} 'snap' | 'glide'
   */
  function getMotionMode() {
    return motionMode;
  }

  // ========== Density Control ==========

  // All valid density presets
  var ALL_DENSITIES = ['3x4', '3x5', '4x6', '5x8', '6x3', '8x2', '8x5', '10x6', '12x3', '12x8', '15x4'];

  // Density tiers by device class
  var DENSITY_TIERS = {
    phone: ['3x4', '3x5'],
    tablet: ['3x4', '3x5', '4x6', '5x8'],
    desktop: ALL_DENSITIES
  };

  /**
   * Get device class based on pointer type and viewport
   * @returns {{ deviceClass: string, shortSide: number, isCoarse: boolean, isLandscape: boolean }}
   */
  function getDeviceInfo() {
    var width = window.innerWidth;
    var height = window.innerHeight;
    var isCoarsePointer = window.matchMedia && window.matchMedia('(pointer: coarse)').matches;
    var isLandscape = width > height;
    var shortSide = Math.min(width, height);

    var deviceClass;
    if (!isCoarsePointer) {
      deviceClass = 'desktop';
    } else if (shortSide < 600) {
      deviceClass = 'phone';
    } else {
      deviceClass = 'tablet';
    }

    return {
      deviceClass: deviceClass,
      shortSide: shortSide,
      isCoarse: isCoarsePointer,
      isLandscape: isLandscape,
      width: width,
      height: height
    };
  }

  /**
   * Get allowed density presets for current device
   * @returns {{ allowed: string[], deviceClass: string, reason: string }}
   */
  function getDevicePolicy() {
    var info = getDeviceInfo();
    var allowed = DENSITY_TIERS[info.deviceClass] || DENSITY_TIERS.phone;

    return {
      allowed: allowed,
      deviceClass: info.deviceClass,
      reason: info.deviceClass === 'phone'
        ? 'Phone (coarse pointer, short side < 600px)'
        : info.deviceClass === 'tablet'
          ? 'Tablet (coarse pointer, short side >= 600px)'
          : 'Desktop (fine pointer)'
    };
  }

  /**
   * Safe public API for density changes from AI/RedDog
   * Validates against device policy before applying
   * @param {string} preset - Requested density preset
   * @param {{ source?: string }} [options] - Options with source identifier
   * @returns {{ applied: boolean, preset: string, reason?: string }}
   */
  function requestDensity(preset, options) {
    options = options || {};
    var source = options.source || 'unknown';
    var policy = getDevicePolicy();

    if (!ALL_DENSITIES.includes(preset)) {
      return {
        applied: false,
        preset: preset,
        reason: 'Invalid density preset: ' + preset
      };
    }

    if (!policy.allowed.includes(preset)) {
      return {
        applied: false,
        preset: preset,
        reason: 'Density ' + preset + ' not allowed for ' + policy.deviceClass + '. Allowed: ' + policy.allowed.join(', ')
      };
    }

    setDensity(preset, true);
    return {
      applied: true,
      preset: preset,
      source: source,
      deviceClass: policy.deviceClass
    };
  }

  /**
   * Set field density preset (internal/low-level)
   * External callers should use requestDensity() for policy enforcement
   * @param {string} density - Density preset
   * @param {boolean} [isManual=true] - Whether this is a manual user override
   * @private
   */
  function setDensity(density, isManual) {
    if (!ALL_DENSITIES.includes(density)) {
      density = '3x5';
    }
    currentDensity = density;

    // Track manual override (defaults to true for API calls)
    if (isManual !== false) {
      densityManuallySet = true;
      if (groupDefinitions === null && layoutMode !== 'grid') setLayoutMode('grid');
    }

    if (tileField) {
      tileField.dataset.density = density;
    }
  }

  /**
   * Get current density preset
   * @returns {string}
   */
  function getDensity() {
    return currentDensity;
  }

  /**
   * Detect viewport class and return optimal density
   * Uses device policy to ensure returned density is always allowed
   * @returns {string} Optimal density preset
   */
  function detectOptimalDensity() {
    var info = getDeviceInfo();
    var policy = getDevicePolicy();

    // Desktop: fine pointer + wide viewport + landscape
    if (info.deviceClass === 'desktop' && info.isLandscape) {
      if (info.width >= 2560) return '12x3';
      if (info.width >= 1920) return '10x6';
      if (info.width >= 1440) return '8x5';
      if (info.width >= 1024) return '6x3';
    }

    // Tablet landscape: coarse pointer but wide enough
    if (info.deviceClass === 'tablet' && info.isLandscape) {
      return '4x6';
    }

    if (info.deviceClass === 'tablet') return '4x6';
    // Phone: safe mobile default
    return '3x5';
  }

  /**
   * Auto-select density based on viewport (only if not manually set)
   */
  function autoSelectDensity() {
    if (densityManuallySet && getDevicePolicy().allowed.includes(currentDensity)) return;
    densityManuallySet = false;
    var optimal = detectOptimalDensity();
    setDensity(optimal, false); // false = not manual
  }

  /**
   * Handle viewport resize - re-evaluate density if not manually set
   */
  function handleResize() {
    if (fixedVideoField) {
      if (fixedBrowsePosition && !scopedPlaybackPosition) restoreVideoGridState(fixedBrowsePosition);
      return;
    }
    autoSelectDensity();
    if (isSelectedEntityScope() && window.mallVideoPlayer?.isOpen?.() && !window.mallVideoPlayer.isMallHidden?.() && !window.mallVideoPlayer.isWikiTube?.()) {
      window.mallVideoPlayer.setTheater?.(selectedDesktop());
    }
    if (desktopInlineTile || window.mallVideoPlayer?.isOpen?.()) {
      window.mallVideoPlayer?.syncFloatingGeometry?.();
    }
  }

  /**
   * Reset manual density override - allows auto-selection to resume
   */
  function resetDensityOverride() {
    densityManuallySet = false;
    autoSelectDensity();
  }

  // ========== Expanded State Queries ==========

  /**
   * Check if field is in expanded mode
   * @returns {boolean}
   */
  function isExpanded() {
    return expandedFoundUp !== null;
  }

  /**
   * Get expanded FoundUp index
   * @returns {number|null}
   */
  function getExpandedIndex() {
    return expandedFoundUp;
  }

  /**
   * Get currently playing index
   * @returns {number|null}
   */
  function getPlayingIndex() {
    return playingIndex;
  }

  /**
   * Navigate to canonical FoundUp landing page
   * Uses WSP 104 routing: /f/{foundup_id}
   * @param {string} foundupId - Stable FoundUp identity
   */
  function navigateToFoundUp(foundupId) {
    if (fixedVideoField) return;
    if (!foundupId) return;
    // Stop any active preview before navigation
    stopInlinePreview();
    if (window.mallVideoProjection?.isOpenMallHost?.(window.location)) {
      window.mallStateRestore?.save?.();
      var portalUrl = window.mallVideoProjection.memberPortalUrl(foundupId);
      if (typeof window.location?.assign === 'function') window.location.assign(portalUrl);
      else window.location.href = portalUrl;
      return;
    }
    // Navigate to canonical route (WSP 104)
    window.location.href = '/f/' + encodeURIComponent(foundupId);
  }

  /**
   * Enter FoundUp view (legacy - opens quick-view plane)
   * @param {number} index - Tile index
   */
  function enterFoundUp(index) {
    // If in expanded mode, enter the parent FoundUp
    var targetIndex = index;
    if (expandedFoundUp !== null) {
      var items = getExpandedVideos();
      if (items[index] && items[index].parent_foundup_index !== undefined) {
        targetIndex = items[index].parent_foundup_index;
      }
      collapseFoundUp();
    }

    if (window.mallPlanes && typeof window.mallPlanes.openFoundUp === 'function') {
      window.mallPlanes.openFoundUp(targetIndex);
    }
  }

  // Utility: escape HTML
  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  // Utility: escape attribute
  function escapeAttr(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
  }

  // ========== Projection System ==========

  /**
   * Readiness priority for sorting (higher = more ready)
   */
  var READINESS_ORDER = {
    'ready': 3,
    'conditional': 2,
    'discoverable_only': 1
  };

  /**
   * Sort catalog by projection mode
   * @param {string} projection - Projection name
   * @returns {Array} Sorted catalog
   */
  function sortByProjection(projection) {
    var sorted = mallCatalog.slice();

    switch (projection) {
      case 'alpha':
        sorted.sort(function(a, b) {
          var nameA = (a.name || '').toLowerCase();
          var nameB = (b.name || '').toLowerCase();
          return nameA.localeCompare(nameB);
        });
        break;

      case 'readiness':
        sorted.sort(function(a, b) {
          var readA = READINESS_ORDER[a.launch_readiness || a.status] || 0;
          var readB = READINESS_ORDER[b.launch_readiness || b.status] || 0;
          // Higher readiness first, then alpha
          if (readB !== readA) return readB - readA;
          return (a.name || '').toLowerCase().localeCompare((b.name || '').toLowerCase());
        });
        break;

      case 'category':
        sorted.sort(function(a, b) {
          var catA = (a.category || 'zzz').toLowerCase();
          var catB = (b.category || 'zzz').toLowerCase();
          if (catA !== catB) return catA.localeCompare(catB);
          return (a.name || '').toLowerCase().localeCompare((b.name || '').toLowerCase());
        });
        break;

      default:
        // 'default' - restore original order
        sorted = originalOrder.slice();
        break;
    }

    return sorted;
  }

  /**
   * Load remaining small discovery pages when an explicit sort/filter chip needs full-catalog coverage.
   */
  async function hydrateCatalogForFilter(expectedScope, expectedProjection) {
    while (catalogPager?.hasMore && currentFieldScope === expectedScope && currentProjection === expectedProjection) {
      var batch = await loadCatalogPage();
      if (!batch.length) break;
    }
  }

  /**
   * Set projection mode and re-render tiles
   * @param {string} projection - Projection name: default, alpha, readiness, category
   */
  function setProjection(projection, options) {
    if (fixedVideoField) return;
    if (fractalGraph && fractalGraph.schema_version === 'mall.guest_directory.v1') {
      currentProjection = ['default', 'alpha', 'readiness', 'category'].includes(projection) ? projection : 'default';
      var sortMap = { default: 'default', alpha: 'title_asc', category: 'category_asc', readiness: 'default' };
      setFractalSort(sortMap[currentProjection] || 'default');
      updateProjectionChips();
      return;
    }
    if (fractalGraph) {
      exitFractalMode({ skipRender: true });
    }
    resetMediaScope();
    if (!['default', 'alpha', 'readiness', 'category'].includes(projection)) {
      projection = 'default';
    }

    if (!options?.preserveScope) currentFieldScope = null;
    mallCatalog = options?.preserveScope ? filterByScope(currentFieldScope) : fullCatalog.slice();
    originalOrder = mallCatalog.slice();
    currentProjection = projection;
    mallCatalog = sortByProjection(projection);
    renderTiles();
    bindInteractions();
    updateProjectionChips();
  }

  /**
   * Get current projection mode
   * @returns {string}
   */
  function getProjection() {
    return currentProjection;
  }

  /**
   * Reset to default projection
   */
  function resetProjection() {
    setProjection('default');
  }

  /**
   * Update projection chip active states
   */
  function updateProjectionChips() {
    var activeGroup = currentFieldScope && currentFieldScope.type === 'source_group'
      ? currentFieldScope.query : null;
    var chips = document.querySelectorAll('.mall-projection-chip[data-projection]');
    chips.forEach(function(chip) {
      var proj = chip.dataset.projection;
      var active = activeGroup ? false : (proj === currentProjection);
      chip.classList.toggle('active', active);
    });
    var groupChips = document.querySelectorAll('.mall-projection-chip[data-scope-group]');
    groupChips.forEach(function(chip) {
      chip.classList.toggle('active', chip.dataset.scopeGroup === activeGroup);
    });
  }

  /**
   * Bind projection chip click handlers and progressive Build v24 discovery pills
   */
  function bindProjectionChips() {
    var nav = document.getElementById('mallProjection');
    if (nav && !fixedVideoField && groupDefinitions === null && !nav.dataset.discoveryFiltersBound) {
      nav.dataset.discoveryFiltersBound = '1';
      [
        { group: 'videos', label: 'Videos' },
        { group: 'apps', label: 'Apps' },
        { group: 'shop', label: 'Shop' }
      ].forEach(function(spec) {
        if (nav.querySelector('[data-scope-group="' + spec.group + '"]')) return;
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'mall-projection-chip mall-filter-chip';
        btn.setAttribute('data-scope-group', spec.group);
        btn.textContent = spec.label;
        btn.addEventListener('click', function() {
          if (currentFieldScope && currentFieldScope.type === 'source_group' &&
              currentFieldScope.query === spec.group) {
            clearFieldScope();
          } else {
            filterBySourceGroup(spec.group);
            hydrateCatalogForFilter(currentFieldScope, currentProjection);
          }
          window.mallStateRestore?.save?.();
        });
        nav.appendChild(btn);
      });
      if (!nav.querySelector('[data-fractal-mode-btn]')) {
        var fractalBtn = document.createElement('button');
        fractalBtn.type = 'button';
        fractalBtn.className = 'mall-projection-chip mall-filter-chip';
        fractalBtn.setAttribute('data-fractal-mode-btn', '1');
        fractalBtn.textContent = 'Explore codebase';
        fractalBtn.setAttribute('aria-label', 'Explore codebase');
        fractalBtn.addEventListener('click', function() {
          if (fractalGraph) {
            exitFractalMode();
            return;
          }
          var clickAtMs = nowMs();
          bootstrapFractalGraph(DEFAULT_FRACTAL_GRAPH_URL, { clickAtMs: clickAtMs }).then(function(res) {
            if (!res || !res.ok) {
              console.warn('[mall-tile-field] Fractal bootstrap unavailable:', res && res.reason);
            }
          });
        });
        nav.appendChild(fractalBtn);
      }
    }
    var chips = document.querySelectorAll('.mall-projection-chip[data-projection]');
    chips.forEach(function(chip) {
      if (chip.dataset.projectionBound) return;
      chip.dataset.projectionBound = '1';
      chip.addEventListener('click', function() {
        var proj = chip.dataset.projection || 'default';
        if (proj === 'default' && currentFieldScope !== null) {
          clearFieldScope();
        } else {
          setProjection(proj);
          if (proj !== 'default') {
            hydrateCatalogForFilter(currentFieldScope, currentProjection);
          }
        }
        window.mallStateRestore?.save?.();
      });
    });
    updateProjectionChips();
  }

  // ========== Field Scope System ==========

  /**
   * Apply field scope filter to catalog
   * @param {Object|string|null} scope - Scope options or 'personal' or null
   * @returns {Array} Filtered catalog
   */
  function filterByScope(scope) {
    if (!scope) return fullCatalog.slice();

    // Legacy string support
    if (scope === 'personal') {
      scope = { type: 'personal' };
    }

    if (scope.type === 'source_group' && scope.query) {
      var groupKey = String(scope.query).toLowerCase();
      if (groupKey === 'videos') {
        return sortScopedResults(fullCatalog.filter(function(item) {
          return ((item.videos && item.videos.length) || item.video_count || 0) > 0;
        }));
      }
      if (groupKey === 'apps') {
        return sortScopedResults(fullCatalog.filter(function(item) {
          return ['github_repo', 'external_app', 'internal_app', 'internal_service'].indexOf(item.source_type) !== -1;
        }));
      }
      if (groupKey === 'shop') {
        return sortScopedResults(fullCatalog.filter(function(item) {
          return String(item.category || '').toLowerCase() === 'marketplace' ||
            String(item.source_type || '').toLowerCase() === 'marketplace';
        }));
      }
      return fullCatalog.slice();
    }

    if (scope.type === 'query' && typeof scope.query === 'string') {
      return sortScopedResults(fullCatalog.filter(function(item) { return matchesCatalogQuery(item, scope.query); }));
    }

    if (scope.type === 'personal') {
      // Filter to 012 lanes only, plus authenticated member's own private Malls if any
      var personal = fullCatalog.filter(function(item) {
        return item.creator === '012' || item.tags?.includes('012-lane');
      });
      var ownedMalls = readMemberMallsForSession();
      if (ownedMalls.length) {
        var seenOwned = Object.create(null);
        personal.forEach(function(item) {
          if (item && item.foundup_id) seenOwned[item.foundup_id] = true;
        });
        ownedMalls.forEach(function(m) {
          if (!seenOwned[m.foundup_id]) personal.push(m);
        });
      }
      return sortScopedResults(personal);
    }

    if (scope.type === 'member_mall') {
      if (!memberAuthSession || memberAuthSession.authenticated !== true) {
        return [];
      }
      var memberOwned = readMemberMallsForSession();
      if (scope.mallId) {
        return memberOwned.filter(function(item) {
          return item.mall_id === scope.mallId &&
            item.owner === memberAuthSession.owner &&
            item.tenant === memberAuthSession.tenant;
        });
      }
      return memberOwned;
    }

    if (scope.type === 'creator' && scope.query) {
      // Filter by creator name (case-insensitive substring match)
      var query = scope.query.toLowerCase();
      var matches = fullCatalog.filter(function(item) {
        var creator = (item.creator || '').toLowerCase();
        var entity = (item.entity || '').toLowerCase();
        return creator.indexOf(query) !== -1 || entity.indexOf(query) !== -1;
      });
      return sortScopedResults(matches);
    }

    if (scope.type === 'category' && scope.query) {
      // Filter by category (case-insensitive match)
      var catQuery = scope.query.toLowerCase();
      var catMatches = fullCatalog.filter(function(item) {
        return (item.category || '').toLowerCase() === catQuery;
      });
      return sortScopedResults(catMatches);
    }

    if (scope.type === 'tag' && scope.query) {
      // Filter by tag (exact match in tags array)
      var tagQuery = scope.query.toLowerCase();
      var tagMatches = fullCatalog.filter(function(item) {
        if (!item.tags || !Array.isArray(item.tags)) return false;
        return item.tags.some(function(t) {
          return t.toLowerCase() === tagQuery;
        });
      });
      return sortScopedResults(tagMatches);
    }

    return fullCatalog.slice();
  }

  /**
   * Sort scoped results: video_count > 0 first, then display_order
   * @param {Array} items - Filtered items
   * @returns {Array} Sorted items
   */
  function sortScopedResults(items) {
    items.sort(function(a, b) {
      var aHasVideos = (a.video_count || 0) > 0;
      var bHasVideos = (b.video_count || 0) > 0;

      // Videos first, zero-video at end
      if (aHasVideos && !bHasVideos) return -1;
      if (!aHasVideos && bHasVideos) return 1;

      // Within same video status, sort by display_order
      var orderA = a.display_order || 999;
      var orderB = b.display_order || 999;
      return orderA - orderB;
    });
    return items;
  }

  /**
   * Set field scope with options
   * @param {Object} options - { type: 'personal'|'creator'|'category'|'tag', query?: string }
   */
  function setFieldScope(options) {
    if (fixedVideoField) return false;
    if (!options || !options.type) {
      clearFieldScope();
      return;
    }
    if (options.type === 'member_mall') {
      if (!memberAuthSession || memberAuthSession.authenticated !== true) {
        clearFieldScope();
        return false;
      }
      var ownedList = readMemberMallsForSession();
      var matchedOwned = options.mallId
        ? ownedList.filter(function(item) { return item.mall_id === options.mallId; })
        : ownedList;
      if (!matchedOwned.length) {
        clearFieldScope();
        return false;
      }
    }
    if (fractalGraph) {
      exitFractalMode({ skipRender: true });
    }

    resetMediaScope();
    currentFieldScope = options;
    mallCatalog = filterByScope(options);
    originalOrder = mallCatalog.slice();
    currentProjection = 'default';
    if (tileField) {
      renderTiles();
      bindInteractions();
      updateProjectionChips();
    }
    return true;
  }

  /**
   * Project Personal Mall (012 lanes only)
   * Scopes field to creator === '012'
   */
  function projectPersonalMall() {
    setFieldScope({ type: 'personal' });
  }

  /**
   * Search by creator name (string match, no backend)
   * @param {string} query - Creator name search string
   */
  function searchByCreator(query) {
    if (!query || !query.trim()) {
      clearFieldScope();
      return;
    }
    setFieldScope({ type: 'creator', query: query.trim() });
  }

  /**
   * Filter by category
   * @param {string} category - Category name
   */
  function filterByCategory(category) {
    if (!category || !category.trim()) {
      clearFieldScope();
      return;
    }
    setFieldScope({ type: 'category', query: category.trim() });
  }

  /**
   * Filter by tag
   * @param {string} tag - Tag name
   */
  function filterByTag(tag) {
    if (!tag || !tag.trim()) {
      clearFieldScope();
      return;
    }
    setFieldScope({ type: 'tag', query: tag.trim() });
  }

  /**
   * Filter by content source group ('videos' | 'apps')
   * @param {string} group - Source group identifier
   */
  function filterBySourceGroup(group) {
    if (!group || !String(group).trim()) {
      clearFieldScope();
      return;
    }
    setFieldScope({ type: 'source_group', query: String(group).trim().toLowerCase() });
  }

  /**
   * Clear field scope (show all lanes)
   */
  function clearFieldScope() {
    if (fixedVideoField) return;
    if (fractalGraph) {
      exitFractalMode({ skipRender: true });
    }
    if (currentFieldScope === null) return;
    resetMediaScope();
    currentFieldScope = null;
    mallCatalog = fullCatalog.slice();
    originalOrder = mallCatalog.slice();
    currentProjection = 'default';
    if (tileField) {
      renderTiles();
      bindInteractions();
      updateProjectionChips();
    }
  }

  /**
   * Get current field scope
   * @returns {Object|null} Scope options or null
   */
  function getFieldScope() {
    return currentFieldScope;
  }

  // ========== Authenticated Private Member Mall Creation (MALL-REDDOG-MEMBER-CREATE-20261208) ==========

  function cloneJsonSafe(val) {
    if (val === null || val === undefined) return null;
    try {
      return JSON.parse(JSON.stringify(val));
    } catch (_e) {
      return null;
    }
  }

  function stableMemberHash(input) {
    var str = String(input || '');
    var hash = 0x811c9dc5;
    for (var i = 0; i < str.length; i++) {
      hash ^= str.charCodeAt(i);
      hash = (hash + (hash << 1) + (hash << 4) + (hash << 7) + (hash << 8) + (hash << 24)) >>> 0;
    }
    return hash.toString(16).padStart(8, '0');
  }

  function memberMallStorageKey(tenant) {
    return MEMBER_MALL_STORAGE_PREFIX + encodeURIComponent(String(tenant || ''));
  }

  function memberMallCallerKey(tenant) {
    return MEMBER_MALL_CALLER_PREFIX + encodeURIComponent(String(tenant || ''));
  }

  function safeStorageGet(storageObj, key) {
    try {
      if (!storageObj || typeof storageObj.getItem !== 'function') return null;
      return storageObj.getItem(key);
    } catch (_e) {
      return null;
    }
  }

  function safeStorageSet(storageObj, key, val) {
    try {
      if (!storageObj || typeof storageObj.setItem !== 'function') return false;
      storageObj.setItem(key, val);
      return true;
    } catch (_e) {
      return false;
    }
  }

  function safeStorageRemove(storageObj, key) {
    try {
      if (!storageObj || typeof storageObj.removeItem !== 'function') return false;
      storageObj.removeItem(key);
      return true;
    } catch (_e) {
      return false;
    }
  }

  function sanitizeMemberMallTitle(rawTitle, handle) {
    if (typeof rawTitle === 'string') {
      var cleaned = rawTitle.replace(/[<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, 80);
      if (cleaned) return cleaned;
    }
    if (handle) {
      var cleanHandle = String(handle).replace(/^@+/, '').replace(/[^\w.-]/g, '').slice(0, 40);
      if (cleanHandle) return '@' + cleanHandle + ' Private Mall';
    }
    return 'My Private Mall';
  }

  function verifyMemberSessionAndPayload(payload) {
    if (!memberAuthSession || memberAuthSession.authenticated !== true ||
        typeof memberAuthSession.owner !== 'string' || !memberAuthSession.owner ||
        typeof memberAuthSession.tenant !== 'string' || !memberAuthSession.tenant) {
      return {
        ok: false,
        status: 'error',
        error: {
          code: 'unauthenticated',
          message: 'Signed-in member session required for private Mall operations.'
        }
      };
    }
    if (payload && typeof payload === 'object') {
      var ownerFields = ['owner', 'owner_id', 'ownerId', 'principalId', 'principal_id'];
      for (var i = 0; i < ownerFields.length; i++) {
        var oVal = payload[ownerFields[i]];
        if (oVal !== undefined && oVal !== null && String(oVal).trim() !== '' &&
            String(oVal).trim() !== memberAuthSession.owner) {
          return {
            ok: false,
            status: 'error',
            error: {
              code: 'owner_tenant_mismatch',
              message: 'Caller owner does not match authenticated session.'
            }
          };
        }
      }
      var tenantFields = ['tenant', 'tenant_id', 'tenantId'];
      for (var j = 0; j < tenantFields.length; j++) {
        var tVal = payload[tenantFields[j]];
        if (tVal !== undefined && tVal !== null && String(tVal).trim() !== '' &&
            String(tVal).trim() !== memberAuthSession.tenant) {
          return {
            ok: false,
            status: 'error',
            error: {
              code: 'owner_tenant_mismatch',
              message: 'Caller tenant does not match authenticated session.'
            }
          };
        }
      }
    }
    return { ok: true, session: memberAuthSession };
  }

  function isValidOwnedMemberMall(item, session) {
    if (!item || typeof item !== 'object' || Array.isArray(item)) return false;
    if (!session || session.authenticated !== true) return false;
    return typeof item.mall_id === 'string' && /^member_mall_[a-f0-9]{8}$/.test(item.mall_id) &&
      item.owner === session.owner &&
      item.tenant === session.tenant &&
      item.visibility === 'private' &&
      item.entity_type === 'member_mall' &&
      item.parent_foundup_id === 'hpc';
  }

  function readMemberMallsForSession() {
    if (!memberAuthSession || memberAuthSession.authenticated !== true) return [];
    var store = typeof localStorage !== 'undefined' ? localStorage : null;
    var raw = safeStorageGet(store, memberMallStorageKey(memberAuthSession.tenant));
    if (!raw || raw.length > 65536) return [];
    try {
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) return [];
      return parsed.filter(function(item) {
        return isValidOwnedMemberMall(item, memberAuthSession);
      }).map(cloneJsonSafe).filter(Boolean);
    } catch (_e) {
      return [];
    }
  }

  function writeMemberMallsForSession(list) {
    if (!memberAuthSession || memberAuthSession.authenticated !== true) return false;
    var store = typeof localStorage !== 'undefined' ? localStorage : null;
    var safeList = (Array.isArray(list) ? list : []).filter(function(item) {
      return isValidOwnedMemberMall(item, memberAuthSession);
    });
    return safeStorageSet(store, memberMallStorageKey(memberAuthSession.tenant), JSON.stringify(safeList));
  }

  function getHpcReferenceBlueprint() {
    var hpcEntry = null;
    for (var i = 0; i < fullCatalog.length; i++) {
      if (fullCatalog[i] && fullCatalog[i].foundup_id === 'hpc') {
        hpcEntry = fullCatalog[i];
        break;
      }
    }
    var parentLineage = ['voteballots', 'hpc'];
    if (hpcEntry && typeof hpcEntry.parent_foundup_id === 'string' && hpcEntry.parent_foundup_id) {
      parentLineage = [hpcEntry.parent_foundup_id, 'hpc'];
    }
    return {
      reference_architecture: 'hpc',
      parent_foundup_id: 'hpc',
      civic_parent_lineage: parentLineage,
      tier: (hpcEntry && hpcEntry.tier) || 'F0_DAE',
      theme: (hpcEntry && hpcEntry.theme) || 'civic',
      category: 'member_mall'
    };
  }

  function setAuthenticatedMemberSession(session) {
    var prevTenant = memberAuthSession ? memberAuthSession.tenant : null;
    if (!session || session.authenticated !== true ||
        typeof session.owner !== 'string' || !session.owner.trim() ||
        typeof session.tenant !== 'string' || !session.tenant.trim()) {
      memberAuthSession = null;
      pendingMemberMallRequest = null;
      activeMemberMallCaller = null;
      if (currentFieldScope && currentFieldScope.type === 'member_mall') {
        clearFieldScope();
      }
      return null;
    }
    var nextOwner = session.owner.trim();
    var nextTenant = session.tenant.trim();
    var nextHandle = typeof session.handle === 'string' ? session.handle.trim() : '';
    memberAuthSession = {
      authenticated: true,
      owner: nextOwner,
      tenant: nextTenant,
      handle: nextHandle
    };
    if (prevTenant !== nextTenant) {
      pendingMemberMallRequest = null;
      activeMemberMallCaller = null;
      if (currentFieldScope && currentFieldScope.type === 'member_mall') {
        clearFieldScope();
      }
    }
    return cloneJsonSafe(memberAuthSession);
  }

  function getAuthenticatedMemberSession() {
    return memberAuthSession ? cloneJsonSafe(memberAuthSession) : null;
  }

  function parseMemberMallSpokenIntent(rawInput) {
    if (typeof rawInput !== 'string') return { matched: false, title: null };
    var normalized = rawInput.trim().replace(/\s+/g, ' ');
    if (!normalized || normalized.length > 300) return { matched: false, title: null };
    var lower = normalized.toLowerCase();
    var match = lower.match(/^(?:please\s+)?(?:hey\s+red\s*dog[,:\s]+|red\s*dog[,:\s]+)?(?:create|make|build|start|launch|open\s+a\s+new)\s+(?:my\s+|a\s+|an\s+|new\s+|private\s+|member\s+|personal\s+){1,3}mall(?:\s+(?:called|named|for)\s+(.+))?$/i);
    if (!match) return { matched: false, title: null };
    var rawTitle = null;
    if (match[1]) {
      var origSuffix = normalized.slice(normalized.length - match[1].length).trim().replace(/^["']|["']$/g, '').replace(/[.!?]+$/, '').trim();
      if (origSuffix) rawTitle = origSuffix.slice(0, 80);
    }
    return { matched: true, title: rawTitle };
  }

  function captureCallerSnapshot(extra) {
    if (currentFieldScope && currentFieldScope.type === 'member_mall' && activeMemberMallCaller) {
      return activeMemberMallCaller;
    }
    var wrapper = tileFieldWrapper;
    var scrollTop = wrapper && Number.isFinite(wrapper.scrollTop) ? wrapper.scrollTop : 0;
    var scrollLeft = wrapper && Number.isFinite(wrapper.scrollLeft) ? wrapper.scrollLeft : 0;
    var snap = {
      fieldScope: cloneJsonSafe(currentFieldScope),
      projection: currentProjection || 'default',
      layoutMode: layoutMode || 'rows',
      scrollTop: scrollTop,
      scrollLeft: scrollLeft,
      fractalActive: !!fractalGraph,
      fractalState: fractalGraph ? cloneJsonSafe(getFractalState()) : null,
      fractalGraph: fractalGraph || null,
      fractalOptions: fractalGraph ? {
        allowArchitect: fractalAllowArchitect,
        sessionScope: fractalSessionScope
      } : null,
      surface: extra && typeof extra.callerSurface === 'string' ? extra.callerSurface : (fractalGraph ? 'fractal_mall' : 'flat_mall'),
      capturedAt: Date.now()
    };
    return snap;
  }

  function persistCallerSnapshot(session, snap) {
    if (!session || !snap) return;
    activeMemberMallCaller = snap;
    var serializable = {
      fieldScope: snap.fieldScope,
      projection: snap.projection,
      layoutMode: snap.layoutMode,
      scrollTop: snap.scrollTop,
      scrollLeft: snap.scrollLeft,
      surface: snap.surface,
      capturedAt: snap.capturedAt
    };
    var sessStore = typeof sessionStorage !== 'undefined' ? sessionStorage : null;
    safeStorageSet(sessStore, memberMallCallerKey(session.tenant), JSON.stringify(serializable));
  }

  function loadPersistedCallerSnapshot(session) {
    if (activeMemberMallCaller) return activeMemberMallCaller;
    if (!session) return null;
    var sessStore = typeof sessionStorage !== 'undefined' ? sessionStorage : null;
    var raw = safeStorageGet(sessStore, memberMallCallerKey(session.tenant));
    if (!raw || raw.length > 8192) return null;
    try {
      var parsed = JSON.parse(raw);
      return parsed && typeof parsed === 'object' ? parsed : null;
    } catch (_e) {
      return null;
    }
  }

  function clearPersistedCallerSnapshot(session) {
    activeMemberMallCaller = null;
    if (!session) return;
    var sessStore = typeof sessionStorage !== 'undefined' ? sessionStorage : null;
    safeStorageRemove(sessStore, memberMallCallerKey(session.tenant));
  }

  function requestMemberMallCreate(payload) {
    payload = payload || {};
    var guard = verifyMemberSessionAndPayload(payload);
    if (!guard.ok) return guard;
    var session = guard.session;

    var existingList = readMemberMallsForSession();
    var existing = existingList.length ? existingList[0] : null;
    var canonicalMallId = 'member_mall_' + stableMemberHash(session.owner + '|' + session.tenant);
    var blueprint = getHpcReferenceBlueprint();
    var proposedTitle = existing
      ? existing.title
      : sanitizeMemberMallTitle(payload.title || parseMemberMallSpokenIntent(payload.utterance || '').title, session.handle);
    var channel = payload.channel === 'voice' ? 'voice' : 'text';

    memberMallTokenCounter += 1;
    var token = 'mmc_' + stableMemberHash(session.owner + '|' + session.tenant) + '_' + memberMallTokenCounter;
    var callerSnap = captureCallerSnapshot(payload);

    pendingMemberMallRequest = {
      token: token,
      owner: session.owner,
      tenant: session.tenant,
      handle: session.handle,
      mall_id: existing ? existing.mall_id : canonicalMallId,
      title: proposedTitle,
      channel: channel,
      utterance: typeof payload.utterance === 'string' ? payload.utterance.slice(0, 300) : '',
      parent_foundup_id: blueprint.parent_foundup_id,
      civic_parent_lineage: blueprint.civic_parent_lineage.slice(),
      alreadyExists: !!existing,
      callerSnapshot: callerSnap,
      createdAt: Date.now()
    };

    return {
      ok: true,
      status: 'confirmation_required',
      pending: true,
      alreadyExists: !!existing,
      existingMallId: existing ? existing.mall_id : null,
      token: token,
      proposal: {
        mall_id: pendingMemberMallRequest.mall_id,
        title: pendingMemberMallRequest.title,
        owner: session.owner,
        tenant: session.tenant,
        visibility: 'private',
        parent_foundup_id: blueprint.parent_foundup_id,
        civic_parent_lineage: blueprint.civic_parent_lineage.slice(),
        reference_architecture: blueprint.reference_architecture
      }
    };
  }

  function confirmMemberMallCreate(options) {
    options = options || {};
    var guard = verifyMemberSessionAndPayload(options);
    if (!guard.ok) return guard;
    var session = guard.session;

    var existingList = readMemberMallsForSession();
    var existing = existingList.length ? existingList[0] : null;

    if (!pendingMemberMallRequest) {
      if (existing) {
        if (!currentFieldScope || currentFieldScope.type !== 'member_mall') {
          persistCallerSnapshot(session, captureCallerSnapshot(options));
          setFieldScope({ type: 'member_mall', mallId: existing.mall_id });
          window.mallStateRestore?.save?.();
        }
        return {
          ok: true,
          status: 'ok',
          created: false,
          idempotent: true,
          mall: cloneJsonSafe(existing),
          mallCount: existingList.length
        };
      }
      return {
        ok: false,
        status: 'error',
        error: {
          code: 'no_pending_request',
          message: 'No pending private Mall creation request to confirm.'
        }
      };
    }

    if (pendingMemberMallRequest.owner !== session.owner ||
        pendingMemberMallRequest.tenant !== session.tenant ||
        (options.token && options.token !== pendingMemberMallRequest.token)) {
      return {
        ok: false,
        status: 'error',
        error: {
          code: 'confirmation_mismatch',
          message: 'Confirmation token or session does not match pending private Mall request.'
        }
      };
    }

    var pending = pendingMemberMallRequest;
    pendingMemberMallRequest = null;

    if (existing) {
      if (!currentFieldScope || currentFieldScope.type !== 'member_mall') {
        persistCallerSnapshot(session, pending.callerSnapshot || captureCallerSnapshot(options));
        setFieldScope({ type: 'member_mall', mallId: existing.mall_id });
        window.mallStateRestore?.save?.();
      }
      return {
        ok: true,
        status: 'ok',
        created: false,
        idempotent: true,
        mall: cloneJsonSafe(existing),
        mallCount: existingList.length
      };
    }

    var blueprint = getHpcReferenceBlueprint();
    var record = {
      mall_id: pending.mall_id,
      foundup_id: pending.mall_id,
      title: pending.title,
      name: pending.title,
      entity: pending.title,
      owner: session.owner,
      tenant: session.tenant,
      creator: session.owner,
      creator_display: session.handle ? '@' + session.handle.replace(/^@+/, '') : session.owner,
      visibility: 'private',
      privacy: 'private_member_owned',
      entity_type: 'member_mall',
      parent_foundup_id: blueprint.parent_foundup_id,
      reference_architecture: blueprint.reference_architecture,
      civic_parent_lineage: blueprint.civic_parent_lineage.slice(),
      mall_entry_status: 'private_member_owned',
      category: blueprint.category,
      theme: blueprint.theme,
      tier: blueprint.tier,
      source_type: 'member_mall',
      status: 'active',
      launch_readiness: 'private_member_owned',
      tags: ['member-mall', 'private', 'hpc-lineage'],
      videos: [],
      video_count: 0,
      created_at: new Date().toISOString(),
      request_channel: pending.channel
    };

    if (!writeMemberMallsForSession([record])) {
      return {
        ok: false,
        status: 'error',
        error: {
          code: 'storage_unavailable',
          message: 'Unable to persist private Mall for authenticated member.'
        }
      };
    }

    persistCallerSnapshot(session, pending.callerSnapshot || captureCallerSnapshot(options));
    setFieldScope({ type: 'member_mall', mallId: record.mall_id });
    window.mallStateRestore?.save?.();

    return {
      ok: true,
      status: 'ok',
      created: true,
      idempotent: false,
      mall: cloneJsonSafe(record),
      mallCount: 1
    };
  }

  function cancelMemberMallCreate(options) {
    options = options || {};
    var guard = verifyMemberSessionAndPayload(options);
    if (!guard.ok) {
      pendingMemberMallRequest = null;
      return guard;
    }
    if (pendingMemberMallRequest && options.token && options.token !== pendingMemberMallRequest.token) {
      return {
        ok: false,
        status: 'error',
        error: {
          code: 'confirmation_mismatch',
          message: 'Cancellation token does not match pending request.'
        }
      };
    }
    pendingMemberMallRequest = null;
    return {
      ok: true,
      status: 'cancelled',
      cancelled: true,
      created: false,
      mallCount: readMemberMallsForSession().length
    };
  }

  function getPendingMemberMallRequest() {
    if (!pendingMemberMallRequest || !memberAuthSession || memberAuthSession.authenticated !== true) return null;
    if (pendingMemberMallRequest.owner !== memberAuthSession.owner ||
        pendingMemberMallRequest.tenant !== memberAuthSession.tenant) return null;
    return cloneJsonSafe({
      token: pendingMemberMallRequest.token,
      mall_id: pendingMemberMallRequest.mall_id,
      title: pendingMemberMallRequest.title,
      owner: pendingMemberMallRequest.owner,
      tenant: pendingMemberMallRequest.tenant,
      parent_foundup_id: pendingMemberMallRequest.parent_foundup_id,
      civic_parent_lineage: pendingMemberMallRequest.civic_parent_lineage,
      alreadyExists: pendingMemberMallRequest.alreadyExists
    });
  }

  function getMemberMalls(options) {
    var guard = verifyMemberSessionAndPayload(options);
    if (!guard.ok) return [];
    return readMemberMallsForSession();
  }

  function openMemberMall(mallId, options) {
    options = options || {};
    var guard = verifyMemberSessionAndPayload(options);
    if (!guard.ok) return guard;
    var session = guard.session;
    var owned = readMemberMallsForSession();
    var target = null;
    if (typeof mallId === 'string' && mallId.trim()) {
      for (var i = 0; i < owned.length; i++) {
        if (owned[i].mall_id === mallId.trim() && owned[i].owner === session.owner && owned[i].tenant === session.tenant) {
          target = owned[i];
          break;
        }
      }
    } else if (owned.length) {
      target = owned[0];
    }
    if (!target) {
      return {
        ok: false,
        status: 'error',
        error: {
          code: 'not_found_or_forbidden',
          message: 'Private Mall does not exist in authenticated member tenant.'
        }
      };
    }
    if (!currentFieldScope || currentFieldScope.type !== 'member_mall') {
      persistCallerSnapshot(session, captureCallerSnapshot(options));
    }
    setFieldScope({ type: 'member_mall', mallId: target.mall_id });
    window.mallStateRestore?.save?.();
    return {
      ok: true,
      status: 'ok',
      mall: cloneJsonSafe(target)
    };
  }

  function returnToCaller(options) {
    options = options || {};
    var guard = verifyMemberSessionAndPayload(options);
    if (!guard.ok) return guard;
    var session = guard.session;
    var snap = loadPersistedCallerSnapshot(session);
    clearPersistedCallerSnapshot(session);

    if (snap && snap.fractalActive && snap.fractalGraph) {
      currentFieldScope = snap.fieldScope && snap.fieldScope.type !== 'member_mall' ? snap.fieldScope : null;
      mallCatalog = fullCatalog.slice();
      originalOrder = mallCatalog.slice();
      loadFractalGraph(snap.fractalGraph, snap.fractalOptions || {});
      if (snap.fractalState) {
        restoreFractalNavigationState(snap.fractalState);
      }
      if (tileFieldWrapper && typeof snap.scrollTop === 'number') {
        tileFieldWrapper.scrollTop = snap.scrollTop;
        tileFieldWrapper.scrollLeft = snap.scrollLeft || 0;
      }
      window.mallStateRestore?.save?.();
      return {
        ok: true,
        status: 'ok',
        restored: true,
        surface: 'fractal_mall',
        caller: cloneJsonSafe(snap.fractalState)
      };
    }

    if (snap && snap.fieldScope && snap.fieldScope.type && snap.fieldScope.type !== 'member_mall') {
      setFieldScope(snap.fieldScope);
    } else {
      clearFieldScope();
    }
    if (snap && snap.projection && snap.projection !== 'default') {
      setProjection(snap.projection, { preserveScope: true });
    }
    if (snap && snap.layoutMode && ['rows', 'grid'].indexOf(snap.layoutMode) !== -1) {
      layoutMode = snap.layoutMode;
      if (tileField) renderTiles();
    }
    if (tileFieldWrapper && snap) {
      if (typeof snap.scrollTop === 'number') tileFieldWrapper.scrollTop = snap.scrollTop;
      if (typeof snap.scrollLeft === 'number') tileFieldWrapper.scrollLeft = snap.scrollLeft;
    }
    window.mallStateRestore?.save?.();
    return {
      ok: true,
      status: 'ok',
      restored: true,
      surface: 'flat_mall',
      caller: snap ? {
        fieldScope: cloneJsonSafe(snap.fieldScope),
        projection: snap.projection || 'default',
        layoutMode: snap.layoutMode || 'rows',
        scrollTop: snap.scrollTop || 0,
        scrollLeft: snap.scrollLeft || 0
      } : null
    };
  }

  // ========== Fractal Tile Field Engine (§9.5 & §9.6) ==========

  var DEFAULT_FRACTAL_GRAPH_URL = '/pfmall/tile-graph?scope=public_mall';
  var DEFAULT_FRACTAL_SOURCE_FILES_URL = '/pfmall/source-files?scope=public_mall';
  var ELEMENT_MODES = ['video', 'pictures', 'podcast', 'cards'];
  var ELEMENT_MODE_LABELS = {
    video: 'Video',
    pictures: 'Pictures',
    podcast: 'Podcast / Audio',
    cards: 'Cards / Tools'
  };

  var fractalGraph = null;
  var fractalTiles = {};
  var fractalRootTileId = 'tile:mall:root';
  var fractalSessionScope = 'public_mall';
  var fractalAllowArchitect = false;
  var fractalPublicEtag = null;
  var fractalCounts = null;

  var currentFocusTileId = 'tile:mall:root';
  var currentFractalLens = 'ALL';
  var currentFractalElementMode = 'video';
  var currentFractalQuery = '';
  var currentFractalSort = 'default';
  var currentFractalEditorialFilter = 'all';
  var navigationStack = [];
  var activeLeafTileId = null;
  var selectedTileId = null;
  var fractalSourceFileIndex = null;
  var fractalPendingSourceFileIndexUrl = null;
  var fractalSourceFileIndexPromise = null;
  var fractalSourceFileFetchImpl = null;
  var fractalAuthOptions = null;
  var fractalSourceFileIndexLoading = false;
  var fractalSourceFileIndexError = null;
  var selectedSourceFilePath = null;
  var leafReturnScroll = null;
  var fractalLeafExpanded = false;
  var fractalPublicEtagVerified = false;
  var fractalClientCanonicalEtag = null;
  var fractalEntryMetrics = null;

  function nowMs() {
    if (typeof performance !== 'undefined' && performance && typeof performance.now === 'function') {
      return performance.now();
    }
    return Date.now();
  }

  function roundMetricMs(value) {
    return Number.isFinite(value) ? Math.round(value * 100) / 100 : null;
  }

  function fractalClientOpts() {
    return {
      allowArchitect: fractalAllowArchitect,
      validated: !fractalAllowArchitect && fractalSessionScope === 'public_mall'
    };
  }

  function syncFractalDesktopBlockNav(isFractalActive) {
    if (typeof document === 'undefined' || typeof document.querySelectorAll !== 'function') return;
    var navs = document.querySelectorAll('.mall-desktop-block-nav');
    for (var i = 0; i < navs.length; i++) {
      var nav = navs[i];
      if (isFractalActive) {
        if (!nav.hidden) {
          if (nav.dataset) nav.dataset.fractalSuppressed = '1';
          nav.hidden = true;
        }
      } else if (nav.dataset && nav.dataset.fractalSuppressed === '1') {
        delete nav.dataset.fractalSuppressed;
        nav.hidden = false;
      }
    }
  }

  function quiesceFlatVideoPlaybackOnFractalEnter() {
    if (playingIndex !== null) {
      pauseInlinePreview();
      stopInlinePreview();
    }
    if (typeof window !== 'undefined' && window.mallVideoPlayer) {
      var vp = window.mallVideoPlayer;
      var shouldClose = typeof vp.isOpen === 'function' ? !!vp.isOpen() : true;
      if (shouldClose && typeof vp.close === 'function') {
        vp.close({ restore: false });
      } else if (typeof vp.pause === 'function') {
        vp.pause();
      }
    }
  }

  async function resolveMemberAuthHeaders(options) {
    options = options || {};
    var token = typeof options.bearerToken === 'string' && options.bearerToken ? options.bearerToken : '';
    if (!token && typeof options.getAuthToken === 'function') {
      try {
        token = await options.getAuthToken();
      } catch (_e) {
        token = '';
      }
    }
    if (!token && typeof window !== 'undefined' && window.Clerk && window.Clerk.session &&
        typeof window.Clerk.session.getToken === 'function') {
      try {
        token = await window.Clerk.session.getToken();
      } catch (_e2) {
        token = '';
      }
    }
    if (typeof token === 'string' && token) {
      return { 'Authorization': 'Bearer ' + token };
    }
    return {};
  }

  function isPublicDedicatedHostSurface() {
    if (typeof window === 'undefined' || !window.location) return false;
    var vp = window.mallVideoProjection;
    return !!(vp && typeof vp.hostScope === 'function' && vp.hostScope(window.location));
  }

  function captureScrollOffsets() {
    var wrapperTop = (tileFieldWrapper && Number.isFinite(tileFieldWrapper.scrollTop) && tileFieldWrapper.scrollTop >= 0)
      ? tileFieldWrapper.scrollTop : 0;
    var winY = 0;
    if (typeof window !== 'undefined') {
      if (Number.isFinite(window.scrollY) && window.scrollY >= 0) {
        winY = window.scrollY;
      } else if (typeof document !== 'undefined' && document.documentElement &&
                 Number.isFinite(document.documentElement.scrollTop) && document.documentElement.scrollTop >= 0) {
        winY = document.documentElement.scrollTop;
      }
    }
    return { scrollTop: wrapperTop, windowScrollY: winY };
  }

  function restoreScrollOffsets(scrollTop, windowScrollY) {
    if (tileFieldWrapper && Number.isFinite(scrollTop) && scrollTop >= 0) {
      if (typeof tileFieldWrapper.scrollTo === 'function') {
        try {
          tileFieldWrapper.scrollTo({ top: scrollTop, behavior: 'instant' });
        } catch (_e) {
          tileFieldWrapper.scrollTop = scrollTop;
        }
      }
      tileFieldWrapper.scrollTop = scrollTop;
    }
    if (Number.isFinite(windowScrollY) && windowScrollY >= 0 &&
        typeof window !== 'undefined' && typeof window.scrollTo === 'function') {
      try {
        window.scrollTo(0, windowScrollY);
      } catch (_e) {
        // Ignore in minimal DOM shims without scrollTo implementation
      }
    }
  }

  function encodeRepoPathSegments(repoPath) {
    return String(repoPath || '').split('/').map(function(seg) {
      return encodeURIComponent(seg);
    }).join('/');
  }

  function buildPinnedFileUrl(repoSlug, revision, repoPath) {
    if (!repoSlug || !revision || !repoPath) return null;
    return safeHttpUrl('https://github.com/' + repoSlug + '/blob/' + encodeURIComponent(revision) + '/' + encodeRepoPathSegments(repoPath));
  }

  function loadFractalSourceFileIndex(indexDoc, options) {
    options = options || {};
    if (!indexDoc || typeof indexDoc !== 'object') {
      throw new Error('Invalid fractal source file index payload');
    }
    if (indexDoc.schema_version !== 'fractal_source_file_index.v1') {
      throw new Error('Unsupported source file index schema_version: ' + String(indexDoc.schema_version || ''));
    }
    if (indexDoc.public_hpc_surface_allowed !== false) {
      throw new Error('Gated envelope violation: source file index must prohibit public HPC surface exposure');
    }
    var idxScope = indexDoc.scope;
    if (idxScope !== 'public_mall' && idxScope !== '012_architect') {
      throw new Error('Invalid source file index scope: ' + String(idxScope || ''));
    }
    var allowArchitect = options.allowArchitect === true || fractalAllowArchitect === true;
    if (idxScope === '012_architect' && (!allowArchitect || fractalSessionScope !== '012_architect')) {
      throw new Error('Public projection violation: cannot load 012_architect source file index in public_mall scope');
    }
    if (fractalSessionScope && idxScope !== fractalSessionScope) {
      throw new Error('Source file index scope mismatch: expected ' + fractalSessionScope + ', got ' + idxScope);
    }
    fractalSourceFileIndex = indexDoc;
    if (options.skipLeafRefresh !== true) {
      if (activeLeafTileId) {
        openLeafSurface(activeLeafTileId, { skipSave: true, preserveReturnScroll: true });
      } else if (fractalGraph) {
        renderFractalNavChrome();
      }
    }
    return {
      ok: true,
      scope: idxScope,
      sourceRevision: indexDoc.source_revision || '',
      counts: indexDoc.counts ? Object.assign({}, indexDoc.counts) : null
    };
  }

  async function bootstrapFractalSourceFileIndex(url, options) {
    options = options || {};
    if (isPublicDedicatedHostSurface()) {
      return { ok: false, reason: 'gated_envelope_required' };
    }
    var targetUrl = url || DEFAULT_FRACTAL_SOURCE_FILES_URL;
    var fetchFn = options.fetchImpl || fractalSourceFileFetchImpl || (typeof fetch === 'function' ? fetch : null);
    if (typeof fetchFn !== 'function') {
      return { ok: false, reason: 'fetch_unavailable' };
    }
    fractalSourceFileIndexLoading = true;
    fractalSourceFileIndexError = null;
    try {
      var authHeaders = await resolveMemberAuthHeaders(Object.assign({}, fractalAuthOptions, options));
      var response = await fetchFn(targetUrl, {
        cache: 'no-store',
        credentials: 'same-origin',
        headers: authHeaders
      });
      if (!response || !response.ok) {
        var httpStatus = response ? Number(response.status || 0) : 0;
        fractalSourceFileIndexError = 'http_' + (httpStatus || 'error');
        return { ok: false, reason: fractalSourceFileIndexError, httpStatus: httpStatus };
      }
      var doc = await response.json();
      fractalSourceFileIndexLoading = false;
      fractalPendingSourceFileIndexUrl = null;
      return loadFractalSourceFileIndex(doc, options);
    } catch (err) {
      fractalSourceFileIndexError = String(err && err.message ? err.message : err);
      return { ok: false, reason: fractalSourceFileIndexError };
    } finally {
      fractalSourceFileIndexLoading = false;
      fractalSourceFileIndexPromise = null;
    }
  }

  function ensureFractalSourceFileIndexLoaded() {
    if (fractalSourceFileIndex) {
      return Promise.resolve({ ok: true, cached: true });
    }
    if (!fractalPendingSourceFileIndexUrl) {
      return Promise.resolve({ ok: false, reason: 'no_source_file_index_configured' });
    }
    if (fractalSourceFileIndexPromise) {
      return fractalSourceFileIndexPromise;
    }
    var activeFilter = (fractalLeafSurfaceEl && fractalLeafSurfaceEl.querySelector('[data-source-file-filter]'))
      ? String(fractalLeafSurfaceEl.querySelector('[data-source-file-filter]').value || '')
      : '';
    fractalSourceFileIndexPromise = bootstrapFractalSourceFileIndex(fractalPendingSourceFileIndexUrl, {
      allowArchitect: fractalAllowArchitect,
      fetchImpl: fractalSourceFileFetchImpl,
      bearerToken: fractalAuthOptions && fractalAuthOptions.bearerToken,
      getAuthToken: fractalAuthOptions && fractalAuthOptions.getAuthToken,
      skipLeafRefresh: true
    }).then(function(res) {
      if (activeLeafTileId && fractalGraph) {
        var currentFilterEl = fractalLeafSurfaceEl && fractalLeafSurfaceEl.querySelector('[data-source-file-filter]');
        var filterVal = currentFilterEl ? String(currentFilterEl.value || '') : activeFilter;
        openLeafSurface(activeLeafTileId, {
          skipSave: true,
          preserveReturnScroll: true,
          preserveFilterValue: filterVal
        });
      }
      return res;
    });
    return fractalSourceFileIndexPromise;
  }

  function parkFractalLeafSurface() {
    if (fractalTileGridEl && typeof fractalTileGridEl.querySelectorAll === 'function') {
      var flipped = fractalTileGridEl.querySelectorAll('.fractal-tile[data-fractal-flipped]');
      for (var i = 0; i < flipped.length; i++) {
        flipped[i].removeAttribute('data-fractal-flipped');
      }
      var currentTiles = fractalTileGridEl.querySelectorAll('.fractal-tile[aria-current]');
      for (var j = 0; j < currentTiles.length; j++) {
        currentTiles[j].removeAttribute('aria-current');
      }
    }
    if (fractalLeafSurfaceEl) {
      if (typeof fractalLeafSurfaceEl.removeAttribute === 'function') {
        fractalLeafSurfaceEl.removeAttribute('data-inline-layout');
      }
      if (fractalLeafSurfaceEl.style) {
        if (typeof fractalLeafSurfaceEl.style.removeProperty === 'function') {
          fractalLeafSurfaceEl.style.removeProperty('--fractal-inline-columns');
        } else {
          delete fractalLeafSurfaceEl.style['--fractal-inline-columns'];
        }
      }
      if (tileField && fractalLeafSurfaceEl.parentElement === fractalTileGridEl) {
        tileField.appendChild(fractalLeafSurfaceEl);
      }
    }
  }

  function mountFractalLeafInline(tileId) {
    if (!ensureFractalShellDOM() || !fractalTileGridEl || !fractalLeafSurfaceEl) return;
    parkFractalLeafSurface();
    if (fractalCleanCanvas) {
      if (tileField && fractalLeafSurfaceEl.parentElement !== tileField) {
        tileField.insertBefore(fractalLeafSurfaceEl, fractalTileGridEl);
      } else if (tileField && fractalLeafSurfaceEl.nextSibling !== fractalTileGridEl) {
        tileField.insertBefore(fractalLeafSurfaceEl, fractalTileGridEl);
      }
      fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      if (tileField) {
        tileField.setAttribute('data-canvas-open', 'true');
        tileField.setAttribute('data-canvas-mode', fractalCanvasMode);
      }
      applyCanvasPositionStyles();
      return;
    }
    var anchorCard = fractalTileGridEl.querySelector('.fractal-tile[data-tile-id="' + tileId + '"]');
    var cols = 3;
    var colWidth = 120;
    if (typeof window !== 'undefined' && typeof window.getComputedStyle === 'function') {
      try {
        var gridStyle = window.getComputedStyle(fractalTileGridEl);
        if (gridStyle && gridStyle.gridTemplateColumns) {
          var tracks = String(gridStyle.gridTemplateColumns).trim().split(/\s+/).filter(Boolean);
          if (tracks.length > 0) {
            cols = tracks.length;
            var parsedW = parseFloat(tracks[0]);
            if (Number.isFinite(parsedW) && parsedW > 0) colWidth = parsedW;
          }
        }
      } catch (_e) {
        // Fallback to 3 columns in minimal VM DOM
      }
    }

    if (anchorCard && anchorCard.parentElement === fractalTileGridEl) {
      anchorCard.setAttribute('data-fractal-flipped', 'true');
      anchorCard.setAttribute('aria-current', 'true');
      if (cols <= 4) {
        var cards = Array.prototype.slice.call(fractalTileGridEl.querySelectorAll('.fractal-tile'));
        var cardIdx = cards.indexOf(anchorCard);
        var firstInRow = cardIdx >= 0 ? (cardIdx - (cardIdx % cols)) : 0;
        var refCard = cards[firstInRow] || anchorCard;
        fractalLeafSurfaceEl.dataset.inlineLayout = 'phone-row';
        fractalTileGridEl.insertBefore(fractalLeafSurfaceEl, refCard);
      } else {
        var spanCols = Math.min(cols, Math.max(3, Math.ceil(360 / colWidth)));
        fractalLeafSurfaceEl.dataset.inlineLayout = 'desktop-slot';
        if (fractalLeafSurfaceEl.style) {
          if (typeof fractalLeafSurfaceEl.style.setProperty === 'function') {
            fractalLeafSurfaceEl.style.setProperty('--fractal-inline-columns', String(spanCols));
          } else {
            fractalLeafSurfaceEl.style['--fractal-inline-columns'] = String(spanCols);
          }
        }
        fractalTileGridEl.insertBefore(fractalLeafSurfaceEl, anchorCard);
      }
    } else {
      fractalLeafSurfaceEl.dataset.inlineLayout = 'container-top';
      var firstChild = (fractalTileGridEl.children && fractalTileGridEl.children[0]) || null;
      fractalTileGridEl.insertBefore(fractalLeafSurfaceEl, firstChild);
    }
    if (fractalLeafSurfaceEl.classList) {
      fractalLeafSurfaceEl.classList.toggle('is-expanded', !!fractalLeafExpanded);
    }
  }

  function getSourceFilesForTile(tileId) {
    if (!fractalSourceFileIndex || !fractalSourceFileIndex.tiles || !tileId) return null;
    if (fractalSessionScope === 'public_mall' && fractalSourceFileIndex.scope !== 'public_mall') return null;
    var entry = fractalSourceFileIndex.tiles[tileId];
    if (!entry || typeof entry !== 'object') return null;
    var prefix = typeof entry.path_prefix === 'string' ? entry.path_prefix : '';
    var repoSlug = fractalSourceFileIndex.repository_slug || 'FOUNDUPS/Foundups-Agent';
    var rev = fractalSourceFileIndex.source_revision || '';
    var files = (Array.isArray(entry.files) ? entry.files : []).map(function(rel) {
      var fullPath = prefix + rel;
      return {
        relativePath: rel,
        fullPath: fullPath,
        url: buildPinnedFileUrl(repoSlug, rev, fullPath)
      };
    });
    var metaOnly = (fractalAllowArchitect && Array.isArray(entry.metadata_only_files))
      ? entry.metadata_only_files.slice()
      : [];
    var gitlinks = Array.isArray(entry.gitlinks) ? entry.gitlinks.map(function(g) { return Object.assign({}, g); }) : [];
    return {
      tileId: tileId,
      registryId: entry.registry_id || '',
      pathPrefix: prefix,
      repositorySlug: repoSlug,
      sourceRevision: rev,
      fileCount: files.length,
      files: files,
      metadataOnlyFiles: metaOnly,
      gitlinks: gitlinks
    };
  }

  function lookupEmbeddedBlob(repoPath) {
    if (!repoPath || typeof window === 'undefined') return null;
    var store = window.__PFMALL_EMBEDDED_CONTENT__;
    if (!store || typeof store !== 'object') return null;
    if (!Object.prototype.hasOwnProperty.call(store, repoPath)) return null;
    var entry = store[repoPath];
    if (typeof entry === 'string') {
      return { text: entry, revision: null };
    }
    if (entry && typeof entry === 'object') {
      var txt = typeof entry.content === 'string' ? entry.content
        : (typeof entry.text === 'string' ? entry.text : null);
      if (txt !== null) {
        return { text: txt, revision: entry.revision || entry.sha || entry.source_revision || null };
      }
    }
    return null;
  }

  function formatSafeInlineMarkdown(rawLine) {
    var escaped = escapeHtml(rawLine);
    escaped = escaped.replace(/`([^`]+)`/g, '<code>$1</code>');
    escaped = escaped.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    return escaped;
  }

  function renderSafeMarkdown(markdownText) {
    var lines = String(markdownText == null ? '' : markdownText).split(/\r?\n/);
    var htmlParts = [];
    var inCodeBlock = false;
    var codeLang = '';
    var codeLines = [];
    var listItems = [];
    var paraLines = [];

    function flushParagraph() {
      if (!paraLines.length) return;
      htmlParts.push('<p class="fractal-md-p">' + paraLines.map(formatSafeInlineMarkdown).join('<br>') + '</p>');
      paraLines = [];
    }

    function flushList() {
      if (!listItems.length) return;
      htmlParts.push('<ul class="fractal-md-list">' + listItems.map(function(item) {
        return '<li>' + formatSafeInlineMarkdown(item) + '</li>';
      }).join('') + '</ul>');
      listItems = [];
    }

    for (var i = 0; i < lines.length; i++) {
      var line = lines[i];
      var fenceMatch = line.match(/^```([A-Za-z0-9_.-]*)\s*$/);
      if (fenceMatch) {
        if (!inCodeBlock) {
          flushParagraph();
          flushList();
          inCodeBlock = true;
          codeLang = fenceMatch[1] || '';
          codeLines = [];
        } else {
          htmlParts.push(
            '<pre class="fractal-md-code"' + (codeLang ? ' data-code-lang="' + escapeAttr(codeLang) + '"' : '') +
            '><code>' + escapeHtml(codeLines.join('\n')) + '</code></pre>'
          );
          inCodeBlock = false;
          codeLang = '';
          codeLines = [];
        }
        continue;
      }
      if (inCodeBlock) {
        codeLines.push(line);
        continue;
      }

      var trimmed = line.trim();
      if (!trimmed) {
        flushParagraph();
        flushList();
        continue;
      }

      var headingMatch = line.match(/^(#{1,4})\s+(.+)$/);
      if (headingMatch) {
        flushParagraph();
        flushList();
        var level = headingMatch[1].length;
        var hTag = level === 1 ? 'h4' : (level === 2 ? 'h5' : 'h6');
        htmlParts.push('<' + hTag + ' class="fractal-md-h' + level + '">' + formatSafeInlineMarkdown(headingMatch[2]) + '</' + hTag + '>');
        continue;
      }

      var listMatch = line.match(/^\s*[-*]\s+(.+)$/);
      if (listMatch) {
        flushParagraph();
        listItems.push(listMatch[1]);
        continue;
      }

      var quoteMatch = line.match(/^>\s?(.*)$/);
      if (quoteMatch) {
        flushParagraph();
        flushList();
        htmlParts.push('<blockquote class="fractal-md-quote">' + formatSafeInlineMarkdown(quoteMatch[1]) + '</blockquote>');
        continue;
      }

      flushList();
      paraLines.push(line);
    }

    if (inCodeBlock) {
      htmlParts.push('<pre class="fractal-md-code"><code>' + escapeHtml(codeLines.join('\n')) + '</code></pre>');
    }
    flushParagraph();
    flushList();
    return htmlParts.join('');
  }

  function isChapterTileId(tid) {
    return typeof tid === 'string' && /\.ch\d+$/i.test(tid);
  }

  function isDocumentReaderTile(tile, tileId) {
    if (!tile || typeof tile !== 'object') return false;
    var meta = tile.metadata || {};
    if (meta.doc_id && Array.isArray(meta.sections) && isClassActionTile(tileId)) return true;
    var children = Array.isArray(tile.children_tile_ids) ? tile.children_tile_ids : [];
    var hasChapterChildren = Number(meta.chapter_count || 0) > 0 || children.some(isChapterTileId);
    if (hasChapterChildren) return true;
    var repoPath = (tile.action_target && tile.action_target.repo_path) ||
      (meta.source_inspection && (meta.source_inspection.repo_path || meta.source_inspection.path)) || '';
    if (!repoPath) return false;
    var tkind = tile.tile_kind || '';
    return tkind === 'opus_item' ||
      tkind === 'opus_series' ||
      Boolean(meta.document_class) ||
      Boolean(meta.chapter_index) ||
      Boolean(meta.parent_document_title) ||
      isChapterTileId(tileId) ||
      /\.md$/i.test(repoPath);
  }

  function parseRevisionAndLinesFromUrl(rawUrl) {
    var out = { revision: null, lineStart: null, lineEnd: null };
    if (typeof rawUrl !== 'string' || !rawUrl) return out;
    var revMatch = rawUrl.match(/\/blob\/([0-9a-f]{7,40})\//i);
    if (revMatch) out.revision = revMatch[1];
    var lineMatch = rawUrl.match(/#L(\d+)(?:-L(\d+))?/);
    if (lineMatch) {
      out.lineStart = Number(lineMatch[1]);
      out.lineEnd = lineMatch[2] ? Number(lineMatch[2]) : out.lineStart;
    }
    return out;
  }

  function resolveDocumentChapterContext(tile, tileId) {
    var client = getGraphClient();
    var cOpts = fractalClientOpts();
    var meta = (tile && tile.metadata) || {};
    var visibleChildChapters = [];
    if (client && tile) {
      var childIds = client.getChildTileIds(fractalGraph, tileId, cOpts);
      visibleChildChapters = childIds.filter(function(cid) {
        var ct = fractalTiles[cid];
        return isChapterTileId(cid) || !!(ct && ct.metadata && ct.metadata.chapter_index != null);
      });
    }

    var parentTile = (tile && tile.parent_tile_id && fractalTiles[tile.parent_tile_id]) ? fractalTiles[tile.parent_tile_id] : null;
    var siblingChapters = [];
    var currentIndex = -1;
    if (parentTile && client) {
      var parentChildren = client.getChildTileIds(fractalGraph, parentTile.tile_id, cOpts);
      siblingChapters = parentChildren.filter(function(cid) {
        var ct = fractalTiles[cid];
        return isChapterTileId(cid) || !!(ct && ct.metadata && ct.metadata.chapter_index != null);
      });
      currentIndex = siblingChapters.indexOf(tileId);
    }

    return {
      isChapter: isChapterTileId(tileId) || meta.chapter_index != null || currentIndex !== -1,
      parentDocumentTileId: (currentIndex !== -1 && parentTile) ? parentTile.tile_id : null,
      parentDocumentTitle: meta.parent_document_title || (parentTile && parentTile.display_name) || '',
      childChapters: visibleChildChapters,
      siblingChapters: siblingChapters,
      currentIndex: currentIndex,
      prevChapterId: currentIndex > 0 ? siblingChapters[currentIndex - 1] : null,
      nextChapterId: (currentIndex >= 0 && currentIndex < siblingChapters.length - 1) ? siblingChapters[currentIndex + 1] : null
    };
  }

  function tileHasInspectableSource(tileId) {
    var tile = fractalTiles[tileId];
    if (!tile) return false;
    var meta = tile.metadata || {};
    if (meta.source_inspection && typeof meta.source_inspection === 'object') return true;
    if (isDocumentReaderTile(tile, tileId)) return true;
    var sf = getSourceFilesForTile(tileId);
    return !!(sf && (sf.fileCount > 0 || sf.metadataOnlyFiles.length > 0 || sf.gitlinks.length > 0));
  }

  function selectSourceFile(fullPath) {
    if (!activeLeafTileId || !fractalLeafSurfaceEl) return { ok: false, reason: 'no_active_drawer' };
    var sf = getSourceFilesForTile(activeLeafTileId);
    if (!sf) return { ok: false, reason: 'no_source_files' };
    var match = null;
    for (var i = 0; i < sf.files.length; i++) {
      if (sf.files[i].fullPath === fullPath || sf.files[i].relativePath === fullPath) {
        match = sf.files[i];
        break;
      }
    }
    if (!match) return { ok: false, reason: 'file_not_mapped_to_tile' };
    selectedSourceFilePath = match.fullPath;
    var items = fractalLeafSurfaceEl.querySelectorAll('[data-source-file-item]');
    for (var j = 0; j < items.length; j++) {
      var isSel = items[j].dataset.sourceFileItem === match.fullPath;
      items[j].classList.toggle('is-selected', isSel);
      var selBtn = items[j].querySelector('[data-source-file-select]');
      if (selBtn) selBtn.setAttribute('aria-pressed', isSel ? 'true' : 'false');
    }
    var banner = fractalLeafSurfaceEl.querySelector('[data-source-selected-banner]');
    if (banner) {
      banner.hidden = false;
      banner.setAttribute('data-selected-source-file', match.fullPath);
      var shortRev = sf.sourceRevision ? sf.sourceRevision.slice(0, 9) : '';
      var blob = lookupEmbeddedBlob(match.fullPath);
      var blobRev = (blob && blob.revision ? String(blob.revision).slice(0, 9) : '') || shortRev || 'local';
      var blobPreviewHtml = '';
      if (blob && typeof blob.text === 'string') {
        var blobLines = blob.text.split(/\r?\n/);
        var maxLines = 160;
        var slicedLines = blobLines.slice(0, maxLines);
        blobPreviewHtml =
          '<div class="fractal-source-blob-preview" data-source-blob-preview="true" data-blob-revision="' + escapeAttr(blobRev) + '">' +
            '<div class="fractal-source-blob-header">' +
              '<span>Pinned Local Git Blob</span>' +
              '<code class="fractal-source-blob-rev">@ ' + escapeHtml(blobRev) + '</code>' +
            '</div>' +
            '<pre class="fractal-source-blob-code"><code>' + escapeHtml(slicedLines.join('\n')) + '</code></pre>' +
            (blobLines.length > maxLines
              ? '<div class="fractal-source-blob-note">Showing L1-L' + maxLines + ' of ' + blobLines.length + ' lines</div>'
              : '') +
          '</div>';
      } else {
        blobPreviewHtml =
          '<div class="fractal-source-blob-preview is-unavailable" data-source-blob-preview="true" data-blob-available="false">' +
            '<span class="fractal-source-blob-note">Local Git blob snapshot not embedded for <code>' + escapeHtml(match.fullPath) + '</code> (@ ' + escapeHtml(shortRev || 'pinned') + ').</span>' +
          '</div>';
      }
      banner.innerHTML =
        '<div class="fractal-source-selected-path"><strong>Selected File:</strong> <code>' + escapeHtml(match.fullPath) + '</code></div>' +
        (match.url
          ? '<a class="fractal-source-selected-cta" data-selected-source-file-link href="' + escapeAttr(match.url) + '" target="_blank" rel="noopener noreferrer">Open pinned file @ ' + escapeHtml(shortRev) + ' ↗</a>'
          : '') +
        blobPreviewHtml;
    }
    return { ok: true, tileId: activeLeafTileId, fullPath: match.fullPath, url: match.url, sourceRevision: sf.sourceRevision };
  }

  function notifyFractalStateChanged() {
    if (typeof window !== 'undefined' && window.mallStateRestore && typeof window.mallStateRestore.save === 'function') {
      try {
        window.mallStateRestore.save();
      } catch (_e) {
        // Storage unavailable — ignore
      }
    }
  }

  function syncFractalSelectionHighlight(focusDom) {
    if (!fractalTileGridEl) return;
    var cards = fractalTileGridEl.querySelectorAll('.fractal-tile');
    var targetCard = null;
    for (var i = 0; i < cards.length; i++) {
      var card = cards[i];
      var match = !!(selectedTileId && card.dataset.tileId === selectedTileId);
      card.classList.toggle('is-selected', match);
      card.setAttribute('aria-selected', match ? 'true' : 'false');
      if (match) targetCard = card;
    }
    if (focusDom && targetCard && typeof targetCard.focus === 'function') {
      try {
        targetCard.focus({ preventScroll: true });
      } catch (_e) {
        targetCard.focus();
      }
    }
  }

  var fractalHeaderEl = null;
  var fractalControlsEl = null;
  var fractalTileGridEl = null;
  var fractalWikiTubeBarEl = null;
  var fractalLeafSurfaceEl = null;
  var fractalTuckHandleEl = null;
  var fractalEventsBound = false;
  var fractalApplyingHash = false;

  var wikitubeMediaEl = null;
  var wikitubeMediaEndedHandler = null;
  var wikitubeState = {
    activeTileId: null,
    playlistTitle: '',
    autoplayContinuous: false,
    loopMode: 'sequence',
    orderedSegments: [],
    currentIndex: -1,
    currentSegment: null,
    playing: false,
    blocked: false,
    error: null,
    playAttempts: 0
  };

  // Clean-Front HPC v26 Unified 4-State Stage, Single H1F Bottom Pill & Parent-Scoped Guided Browse
  var fractalCleanCanvas = false;
  var fractalCanvasMode = 'floating'; // 'floating' | 'tucked' | 'docked' | 'fullscreen'
  var fractalCanvasRestoreMode = 'floating'; // last persistent 'floating' | 'docked' mode
  var fractalActiveStageTitle = '';
  var fractalCanvasPosition = null; // { x, y } when dragged in floating mode
  var fractalDockSheetOpen = false;
  var fractalUnloadCleanupBound = false;
  var fractalCodeBlockPath = null; // null = graph children; '' or 'sub/' = module code blocks inside currentFocusTileId
  var fractalActiveDimension = 'all'; // 'all' | 'videos' | 'audio' | 'images' | 'cards' | 'code' | 'sim'
  var fractalMediaLaneId = null; // when inside a hydrated video/audio lane cube
  var fractalVideoCatalogByLane = Object.create(null); // laneId -> { lane, videos[] }
  var fractalAllVideos = []; // flattened public video cards across catalog + graph
  var fractalMediaDisplayLimit = 60;
  var fractalActiveVideoId = null;
  var fractalWorkerSimActiveTileId = null;
  var classActionReactionsList = [];
  var classActionListing = null;
  var classActionGuestConsent = false;
  var activeReadingAnchor = null;
  var activeRequestedEditionRevision = null;
  var YOUTUBE_UNLISTED_NOTICE = 'Anyone who receives an unlisted YouTube link can reshare it. Open-case guest viewing requires explicit consent and approval.';
  var fractalDeepGate = {
    enforced: false,          // false in local full-Mall test build; true in hosted play.foundups.com gated mode
    accountSignedIn: false,   // signed-in account alone does NOT pass deeper layers without processedKey
    keyProcessed: false,      // true only after server-verified (or explicit local-test) key processing
    lastBlockedTarget: null
  };
  var FRACTAL_DIMENSIONS = ['all', 'videos', 'audio', 'images', 'cards', 'code', 'sim'];
  var FRACTAL_DIMENSION_LABELS = {
    all: 'All',
    videos: 'Videos',
    audio: 'Audio',
    images: 'Images',
    cards: 'Cards',
    code: 'Code',
    sim: 'Sim'
  };
  var guidedAutoplayPref = true; // default enabled for eligible content; saved OFF wins
  var guidedBrowseState = {
    active: false,
    order: 'manual', // 'manual' | 'sequential' | 'shuffle'
    intervalMs: 4000,
    parentTileId: null,
    stepCount: 0,
    maxSteps: 200,
    timerId: null,
    visitedIds: []
  };

  function isPwaStandalone() {
    if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
      try {
        if (window.matchMedia('(display-mode: standalone)').matches) return true;
        if (window.matchMedia('(display-mode: fullscreen)').matches) return true;
      } catch (_e) {}
    }
    if (typeof navigator !== 'undefined' && navigator && navigator.standalone === true) {
      return true;
    }
    return false;
  }

  function getCanvasDeviceProfile() {
    var vw = (typeof window !== 'undefined' && Number.isFinite(window.innerWidth)) ? window.innerWidth : 1280;
    var coarse = false;
    var anyFine = false;
    var anyHover = false;
    if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
      try { coarse = !!window.matchMedia('(pointer: coarse)').matches; } catch (_e) {}
      try { anyFine = !!window.matchMedia('(any-pointer: fine)').matches; } catch (_e2) {}
      try { anyHover = !!window.matchMedia('(any-hover: hover)').matches; } catch (_e3) {}
    }
    if (vw < 900) return 'phone';
    if (coarse && !anyFine && !anyHover) return 'phone';
    return 'desktop';
  }

  function getDeviceRuntimeInfo() {
    var vw = (typeof window !== 'undefined' && Number.isFinite(window.innerWidth)) ? window.innerWidth : 1280;
    var profile = getCanvasDeviceProfile();
    var pwa = isPwaStandalone();
    return {
      profile: profile,
      pwaStandalone: pwa,
      columns: vw >= 900 ? 6 : (vw >= 600 ? 4 : 3),
      aspectRatio: vw >= 900 ? '3/4' : '9/16',
      canvasMode: fractalCanvasMode
    };
  }

  function readSavedCanvasMode(profile) {
    var key = 'pfmall.canvas_mode.' + (profile || getCanvasDeviceProfile());
    try {
      if (typeof localStorage !== 'undefined' && localStorage) {
        var val = localStorage.getItem(key);
        if (val === 'floating' || val === 'docked') return val;
      }
    } catch (_e) {}
    return null;
  }

  function saveCanvasMode(mode, profile) {
    if (mode !== 'floating' && mode !== 'docked') return;
    var key = 'pfmall.canvas_mode.' + (profile || getCanvasDeviceProfile());
    try {
      if (typeof localStorage !== 'undefined' && localStorage) {
        localStorage.setItem(key, mode);
      }
    } catch (_e) {}
  }

  function readSavedGuidedAutoplay() {
    try {
      if (typeof localStorage !== 'undefined' && localStorage) {
        var val = localStorage.getItem('pfmall.guided_autoplay');
        if (val === 'off') return false;
        if (val === 'on') return true;
      }
    } catch (_e) {}
    return true;
  }

  function setGuidedAutoplayEnabled(enabled) {
    guidedAutoplayPref = !!enabled;
    try {
      if (typeof localStorage !== 'undefined' && localStorage) {
        localStorage.setItem('pfmall.guided_autoplay', guidedAutoplayPref ? 'on' : 'off');
      }
    } catch (_e) {}
    if (!guidedAutoplayPref && guidedBrowseState.active) {
      pauseGuidedBrowse();
    } else {
      renderGuidedControls();
    }
    return guidedAutoplayPref;
  }

  function isGuidedAutoplayEnabled() {
    return !!guidedAutoplayPref;
  }

  function syncCleanCanvasClasses() {
    var devInfo = getDeviceRuntimeInfo();
    if (tileField && tileField.classList) {
      tileField.classList.toggle('fractal-clean-canvas', !!fractalCleanCanvas);
      if (fractalCleanCanvas) {
        tileField.setAttribute('data-clean-canvas', 'true');
        tileField.setAttribute('data-canvas-mode', fractalCanvasMode);
        tileField.setAttribute('data-device-profile', devInfo.profile);
        tileField.setAttribute('data-pwa-standalone', devInfo.pwaStandalone ? 'true' : 'false');
        tileField.setAttribute('data-active-dimension', fractalActiveDimension);
      } else if (typeof tileField.removeAttribute === 'function') {
        tileField.removeAttribute('data-clean-canvas');
        tileField.removeAttribute('data-canvas-mode');
        tileField.removeAttribute('data-canvas-open');
        tileField.removeAttribute('data-device-profile');
        tileField.removeAttribute('data-pwa-standalone');
        tileField.removeAttribute('data-active-dimension');
      }
    }
    if (tileFieldWrapper && tileFieldWrapper.classList) {
      tileFieldWrapper.classList.toggle('fractal-clean-canvas-wrapper', !!fractalCleanCanvas);
      if (fractalCleanCanvas) {
        tileFieldWrapper.setAttribute('data-device-profile', devInfo.profile);
        tileFieldWrapper.setAttribute('data-pwa-standalone', devInfo.pwaStandalone ? 'true' : 'false');
      } else if (typeof tileFieldWrapper.removeAttribute === 'function') {
        tileFieldWrapper.removeAttribute('data-device-profile');
        tileFieldWrapper.removeAttribute('data-pwa-standalone');
      }
    }
  }

  function applyCanvasPositionStyles() {
    if (!fractalLeafSurfaceEl || !fractalLeafSurfaceEl.style) return;
    if (fractalCleanCanvas && fractalCanvasMode === 'floating' && fractalCanvasPosition) {
      fractalLeafSurfaceEl.style.left = fractalCanvasPosition.x + 'px';
      fractalLeafSurfaceEl.style.top = fractalCanvasPosition.y + 'px';
      fractalLeafSurfaceEl.style.right = 'auto';
      fractalLeafSurfaceEl.style.bottom = 'auto';
    } else {
      fractalLeafSurfaceEl.style.left = '';
      fractalLeafSurfaceEl.style.top = '';
      fractalLeafSurfaceEl.style.right = '';
      fractalLeafSurfaceEl.style.bottom = '';
    }
  }

  function clampCanvasCoordinates(x, y) {
    var vw = (typeof window !== 'undefined' && Number.isFinite(window.innerWidth)) ? window.innerWidth : 1280;
    var vh = (typeof window !== 'undefined' && Number.isFinite(window.innerHeight)) ? window.innerHeight : 800;
    var boxW = (fractalLeafSurfaceEl && typeof fractalLeafSurfaceEl.getBoundingClientRect === 'function')
      ? (fractalLeafSurfaceEl.getBoundingClientRect().width || 460)
      : 460;
    var boxH = (fractalLeafSurfaceEl && typeof fractalLeafSurfaceEl.getBoundingClientRect === 'function')
      ? (fractalLeafSurfaceEl.getBoundingClientRect().height || 420)
      : 420;
    var maxX = Math.max(12, Math.round(vw - Math.min(boxW, vw - 24) - 12));
    var maxY = Math.max(12, Math.round(vh - Math.min(boxH, vh - 104) - 88));
    var cx = Math.max(12, Math.min(maxX, Math.round(Number(x) || 12)));
    var cy = Math.max(12, Math.min(maxY, Math.round(Number(y) || 12)));
    return { x: cx, y: cy };
  }

  function setCanvasPosition(x, y) {
    var clamped = clampCanvasCoordinates(x, y);
    fractalCanvasPosition = clamped;
    if (fractalCleanCanvas && fractalCanvasMode === 'floating') {
      applyCanvasPositionStyles();
    }
    return Object.assign({}, clamped);
  }

  function syncTuckHandle() {
    if (!fractalTuckHandleEl) return;
    var showTuck = !!(fractalCleanCanvas && fractalCanvasMode === 'tucked' && activeLeafTileId !== null);
    fractalTuckHandleEl.hidden = !showTuck;
    if (showTuck) {
      var rawTitle = fractalActiveStageTitle ||
        (activeLeafTileId && fractalTiles[activeLeafTileId] && fractalTiles[activeLeafTileId].display_name) ||
        'Stage';
      var snippet = rawTitle.length > 26 ? (rawTitle.slice(0, 25) + '…') : rawTitle;
      var titleEl = fractalTuckHandleEl.querySelector('[data-fractal-tuck-title]');
      if (titleEl) titleEl.textContent = snippet;
      fractalTuckHandleEl.setAttribute('aria-label', 'Restore ' + rawTitle);
      fractalTuckHandleEl.setAttribute('data-tucked-tile-id', activeLeafTileId || '');
    } else if (typeof fractalTuckHandleEl.removeAttribute === 'function') {
      fractalTuckHandleEl.removeAttribute('data-tucked-tile-id');
    }
  }

  function ensureStageVisibleForOpen() {
    if (fractalCleanCanvas && fractalCanvasMode === 'tucked') {
      var restore = (fractalCanvasRestoreMode === 'floating' || fractalCanvasRestoreMode === 'docked')
        ? fractalCanvasRestoreMode
        : (getCanvasDeviceProfile() === 'desktop' ? 'floating' : 'docked');
      fractalCanvasMode = restore;
      if (fractalLeafSurfaceEl) {
        fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
        if (typeof fractalLeafSurfaceEl.removeAttribute === 'function') {
          fractalLeafSurfaceEl.removeAttribute('aria-hidden');
        }
      }
      if (tileField) tileField.setAttribute('data-canvas-mode', fractalCanvasMode);
      applyCanvasPositionStyles();
      syncTuckHandle();
    }
  }

  function buildStageDragHandleHtml() {
    if (!fractalCleanCanvas) return '';
    return '<button type="button" class="fractal-canvas-drag-handle" data-canvas-drag-handle title="Drag floating stage" aria-label="Drag floating stage">⋮⋮</button>';
  }

  function buildStageActionsHtml(extraPreActionsHtml, closeAriaLabel) {
    var pre = extraPreActionsHtml || '';
    var closeLabel = closeAriaLabel || 'Close content stage';
    if (fractalCleanCanvas) {
      var isFloating = fractalCanvasMode === 'floating';
      var isFull = fractalCanvasMode === 'fullscreen';
      return '<div class="fractal-leaf-actions">' +
        pre +
        '<button type="button" class="fractal-leaf-tuck" data-leaf-tuck aria-pressed="' + (fractalCanvasMode === 'tucked' ? 'true' : 'false') + '" aria-label="Tuck stage to right edge" title="Tuck to edge">Tuck</button>' +
        '<button type="button" class="fractal-leaf-canvas-toggle" data-leaf-canvas-toggle aria-pressed="' + (isFloating ? 'true' : 'false') + '">' +
          (isFloating ? 'Dock' : 'Float') +
        '</button>' +
        '<button type="button" class="fractal-leaf-fullscreen" data-leaf-fullscreen aria-pressed="' + (isFull ? 'true' : 'false') + '">' +
          (isFull ? 'Restore' : 'Full') +
        '</button>' +
        '<button type="button" class="fractal-leaf-close" data-leaf-close aria-label="' + escapeAttr(closeLabel) + '">✕</button>' +
      '</div>';
    }
    return '<div class="fractal-leaf-actions">' +
      pre +
      '<button type="button" class="fractal-leaf-expand" data-leaf-expand aria-expanded="' + (fractalLeafExpanded ? 'true' : 'false') + '">' + (fractalLeafExpanded ? 'Compact' : 'Expand') + '</button>' +
      '<button type="button" class="fractal-leaf-close" data-leaf-close aria-label="' + escapeAttr(closeLabel) + '">✕</button>' +
    '</div>';
  }

  function syncStageHeaderButtons() {
    if (!fractalLeafSurfaceEl) return;
    var isFloating = fractalCanvasMode === 'floating';
    var isFull = fractalCanvasMode === 'fullscreen';
    var leafToggle = fractalLeafSurfaceEl.querySelector('[data-leaf-canvas-toggle]');
    if (leafToggle) {
      leafToggle.textContent = isFloating ? 'Dock' : 'Float';
      leafToggle.setAttribute('aria-pressed', isFloating ? 'true' : 'false');
    }
    var fullBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-fullscreen]');
    if (fullBtn) {
      fullBtn.textContent = isFull ? 'Restore' : 'Full';
      fullBtn.setAttribute('aria-pressed', isFull ? 'true' : 'false');
    }
    var tuckBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-tuck]');
    if (tuckBtn) {
      tuckBtn.setAttribute('aria-pressed', fractalCanvasMode === 'tucked' ? 'true' : 'false');
    }
  }

  function bindStageHeaderControls(onCloseExtra) {
    if (!fractalLeafSurfaceEl) return;
    var closeBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-close]');
    if (closeBtn) {
      closeBtn.addEventListener('click', function() {
        if (typeof onCloseExtra === 'function') onCloseExtra();
        closeContentCanvas();
      });
    }
    var expandBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-expand]');
    if (expandBtn) {
      expandBtn.addEventListener('click', function() {
        fractalLeafExpanded = !fractalLeafExpanded;
        if (fractalLeafSurfaceEl.classList) {
          fractalLeafSurfaceEl.classList.toggle('is-expanded', fractalLeafExpanded);
        }
        expandBtn.setAttribute('aria-expanded', fractalLeafExpanded ? 'true' : 'false');
        expandBtn.textContent = fractalLeafExpanded ? 'Compact' : 'Expand';
      });
    }
    var tuckBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-tuck]');
    if (tuckBtn) {
      tuckBtn.addEventListener('click', function() {
        tuckContentCanvas();
      });
    }
    var canvasToggleBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-canvas-toggle]');
    if (canvasToggleBtn) {
      canvasToggleBtn.addEventListener('click', function() {
        setCanvasMode(fractalCanvasMode === 'floating' ? 'docked' : 'floating');
      });
    }
    var fullBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-fullscreen]');
    if (fullBtn) {
      fullBtn.addEventListener('click', function() {
        if (fractalCanvasMode === 'fullscreen') {
          var restore = (fractalCanvasRestoreMode === 'floating' || fractalCanvasRestoreMode === 'docked')
            ? fractalCanvasRestoreMode
            : (getCanvasDeviceProfile() === 'desktop' ? 'floating' : 'docked');
          setCanvasMode(restore, { persist: false });
        } else {
          setCanvasMode('fullscreen', { persist: false });
        }
      });
    }
    var dragHandle = fractalLeafSurfaceEl.querySelector('[data-canvas-drag-handle]');
    if (dragHandle) {
      bindCanvasDrag(dragHandle);
    }
  }

  function setCanvasMode(mode, opts) {
    opts = opts || {};
    if (mode !== 'docked' && mode !== 'floating' && mode !== 'tucked' && mode !== 'fullscreen') return false;
    if (mode === 'floating' || mode === 'docked') {
      fractalCanvasRestoreMode = mode;
      if (opts.persist !== false) {
        saveCanvasMode(mode);
      }
    } else if (fractalCanvasMode === 'floating' || fractalCanvasMode === 'docked') {
      fractalCanvasRestoreMode = fractalCanvasMode;
    }
    fractalCanvasMode = mode;
    if (fractalLeafSurfaceEl) {
      fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      if (fractalCanvasMode === 'tucked') {
        fractalLeafSurfaceEl.setAttribute('aria-hidden', 'true');
      } else if (typeof fractalLeafSurfaceEl.removeAttribute === 'function') {
        fractalLeafSurfaceEl.removeAttribute('aria-hidden');
      }
    }
    if (tileField && fractalCleanCanvas) {
      tileField.setAttribute('data-canvas-mode', fractalCanvasMode);
    }
    if (mode === 'floating' && !fractalCanvasPosition) {
      var vw = (typeof window !== 'undefined' && Number.isFinite(window.innerWidth)) ? window.innerWidth : 1280;
      fractalCanvasPosition = clampCanvasCoordinates(Math.max(16, vw - 492), 18);
    }
    applyCanvasPositionStyles();
    syncTuckHandle();
    renderFractalNavChrome();
    syncStageHeaderButtons();
    notifyFractalStateChanged();
    return true;
  }

  function tuckContentCanvas() {
    if (!fractalGraph || activeLeafTileId === null) {
      return { ok: false, reason: 'no_active_canvas' };
    }
    setCanvasMode('tucked', { persist: false });
    return {
      ok: true,
      canvasMode: fractalCanvasMode,
      restoreMode: fractalCanvasRestoreMode,
      activeLeafTileId: activeLeafTileId,
      activeVideoId: fractalActiveVideoId,
      selectedSourceFilePath: selectedSourceFilePath,
      workerSimActiveTileId: fractalWorkerSimActiveTileId
    };
  }

  function untuckContentCanvas() {
    if (!fractalGraph || activeLeafTileId === null) {
      return { ok: false, reason: 'no_active_canvas' };
    }
    var restore = (fractalCanvasRestoreMode === 'floating' || fractalCanvasRestoreMode === 'docked')
      ? fractalCanvasRestoreMode
      : (getCanvasDeviceProfile() === 'desktop' ? 'floating' : 'docked');
    setCanvasMode(restore, { persist: false });
    return {
      ok: true,
      canvasMode: fractalCanvasMode,
      activeLeafTileId: activeLeafTileId,
      activeVideoId: fractalActiveVideoId,
      selectedSourceFilePath: selectedSourceFilePath,
      workerSimActiveTileId: fractalWorkerSimActiveTileId
    };
  }

  function getCanvasMode() {
    return fractalCanvasMode;
  }

  function setDockSheetOpen(open) {
    fractalDockSheetOpen = !!open;
    if (!fractalControlsEl) return fractalDockSheetOpen;
    var sheet = fractalControlsEl.querySelector('[data-fractal-dock-sheet]');
    var toggleBtn = fractalControlsEl.querySelector('[data-fractal-dock-toggle]');
    if (sheet) {
      sheet.hidden = fractalCleanCanvas ? !fractalDockSheetOpen : false;
      if (sheet.classList) sheet.classList.toggle('is-open', fractalDockSheetOpen);
    }
    if (toggleBtn) {
      toggleBtn.setAttribute('aria-expanded', fractalDockSheetOpen ? 'true' : 'false');
      toggleBtn.classList.toggle('active', fractalDockSheetOpen);
    }
    return fractalDockSheetOpen;
  }

  function bindCanvasDrag(handleEl) {
    if (!handleEl || handleEl.dataset.dragBound === '1') return;
    handleEl.dataset.dragBound = '1';
    handleEl.addEventListener('pointerdown', function(ev) {
      if (!fractalCleanCanvas || !fractalLeafSurfaceEl) return;
      if (ev.button !== undefined && ev.button !== 0) return;
      if (typeof ev.preventDefault === 'function') ev.preventDefault();
      if (fractalCanvasMode !== 'floating') {
        setCanvasMode('floating');
      }
      var rect = (typeof fractalLeafSurfaceEl.getBoundingClientRect === 'function')
        ? fractalLeafSurfaceEl.getBoundingClientRect()
        : { left: 16, top: 16 };
      var startX = ev.clientX || 0;
      var startY = ev.clientY || 0;
      var originX = fractalCanvasPosition ? fractalCanvasPosition.x : rect.left;
      var originY = fractalCanvasPosition ? fractalCanvasPosition.y : rect.top;
      if (fractalLeafSurfaceEl.classList) fractalLeafSurfaceEl.classList.add('is-dragging');
      var onMove = function(moveEv) {
        var dx = (moveEv.clientX || 0) - startX;
        var dy = (moveEv.clientY || 0) - startY;
        setCanvasPosition(originX + dx, originY + dy);
      };
      var onUp = function() {
        if (fractalLeafSurfaceEl && fractalLeafSurfaceEl.classList) {
          fractalLeafSurfaceEl.classList.remove('is-dragging');
        }
        if (typeof window !== 'undefined' && typeof window.removeEventListener === 'function') {
          window.removeEventListener('pointermove', onMove);
          window.removeEventListener('pointerup', onUp);
          window.removeEventListener('pointercancel', onUp);
        }
      };
      if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
        window.addEventListener('pointermove', onMove);
        window.addEventListener('pointerup', onUp);
        window.addEventListener('pointercancel', onUp);
      }
    });
  }

  function pauseGuidedBrowse() {
    if (guidedBrowseState.timerId !== null) {
      try { clearInterval(guidedBrowseState.timerId); } catch (_e) {}
      guidedBrowseState.timerId = null;
    }
    guidedBrowseState.active = false;
    renderGuidedControls();
    return getGuidedBrowseState();
  }

  function setGuidedOrder(order) {
    if (order !== 'manual' && order !== 'sequential' && order !== 'shuffle') return false;
    guidedBrowseState.order = order;
    if (order === 'manual' && guidedBrowseState.active) {
      pauseGuidedBrowse();
    } else {
      renderGuidedControls();
    }
    return true;
  }

  function stepGuidedBrowse() {
    if (!fractalGraph) return { ok: false, reason: 'fractal_graph_not_loaded' };
    if (guidedBrowseState.parentTileId && guidedBrowseState.parentTileId !== currentFocusTileId) {
      pauseGuidedBrowse();
      return { ok: false, reason: 'parent_changed' };
    }
    var entries = computeVisibleFractalEntries();
    if (!entries.length) {
      pauseGuidedBrowse();
      return { ok: false, reason: 'no_children' };
    }
    if (guidedBrowseState.stepCount >= guidedBrowseState.maxSteps) {
      pauseGuidedBrowse();
      return { ok: false, reason: 'step_cap_reached' };
    }
    var ids = entries.map(function(e) { return e.tileId; });
    var currentId = activeLeafTileId || selectedTileId;
    var nextId = null;
    if (guidedBrowseState.order === 'shuffle' && ids.length > 1) {
      var remaining = ids.filter(function(id) {
        return id !== currentId && guidedBrowseState.visitedIds.indexOf(id) === -1;
      });
      if (!remaining.length) {
        guidedBrowseState.visitedIds = currentId ? [currentId] : [];
        remaining = ids.filter(function(id) { return id !== currentId; });
      }
      var pickIdx = (guidedBrowseState.stepCount * 7 + remaining.length - 1) % remaining.length;
      nextId = remaining[pickIdx];
    } else {
      var curIdx = ids.indexOf(currentId);
      nextId = ids[(curIdx + 1) % ids.length];
    }
    if (!nextId || !fractalTiles[nextId]) {
      return { ok: false, reason: 'no_next_tile' };
    }
    guidedBrowseState.parentTileId = currentFocusTileId;
    guidedBrowseState.stepCount += 1;
    if (guidedBrowseState.visitedIds.indexOf(nextId) === -1) {
      guidedBrowseState.visitedIds.push(nextId);
    }
    var client = getGraphClient();
    var nextIsParent = !!(client && client.isParentCube(fractalGraph, nextId, fractalClientOpts()));
    selectedTileId = nextId;
    if (!nextIsParent || tileHasInspectableSource(nextId)) {
      openLeafSurface(nextId, { skipSave: true, preserveReturnScroll: true });
    } else {
      syncFractalSelectionHighlight(false);
    }
    renderGuidedControls();
    return {
      ok: true,
      tileId: nextId,
      parentTileId: currentFocusTileId,
      stepCount: guidedBrowseState.stepCount,
      order: guidedBrowseState.order
    };
  }

  function startGuidedBrowse(opts) {
    opts = opts || {};
    if (!fractalGraph) return getGuidedBrowseState();
    pauseGuidedBrowse();
    var intervalMs = Number(opts.intervalMs);
    if (!Number.isFinite(intervalMs) || intervalMs < 1500) intervalMs = 4000;
    if (intervalMs > 30000) intervalMs = 30000;
    var order = opts.shuffle === true ? 'shuffle' : (opts.order || (guidedBrowseState.order === 'manual' ? 'sequential' : guidedBrowseState.order));
    if (order !== 'sequential' && order !== 'shuffle') order = 'sequential';

    guidedBrowseState.order = order;
    guidedBrowseState.intervalMs = intervalMs;
    guidedBrowseState.parentTileId = currentFocusTileId;
    guidedBrowseState.stepCount = 0;
    guidedBrowseState.visitedIds = activeLeafTileId ? [activeLeafTileId] : (selectedTileId ? [selectedTileId] : []);
    guidedBrowseState.active = true;

    if (!fractalUnloadCleanupBound && typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
      fractalUnloadCleanupBound = true;
      window.addEventListener('beforeunload', function() {
        pauseGuidedBrowse();
      });
    }
    guidedBrowseState.timerId = setInterval(function() {
      if (!guidedBrowseState.active || !fractalGraph) {
        pauseGuidedBrowse();
        return;
      }
      stepGuidedBrowse();
    }, intervalMs);
    renderGuidedControls();
    return getGuidedBrowseState();
  }

  function getGuidedBrowseState() {
    return {
      active: !!guidedBrowseState.active,
      order: guidedBrowseState.order,
      intervalMs: guidedBrowseState.intervalMs,
      parentTileId: guidedBrowseState.parentTileId,
      stepCount: guidedBrowseState.stepCount,
      maxSteps: guidedBrowseState.maxSteps
    };
  }

  function renderGuidedControls() {
    if (!fractalControlsEl) return;
    var toggleBtn = fractalControlsEl.querySelector('[data-fractal-guided-toggle]');
    if (toggleBtn) {
      toggleBtn.textContent = guidedBrowseState.active ? '⏸ Pause' : '▶ Guided';
      toggleBtn.setAttribute('aria-pressed', guidedBrowseState.active ? 'true' : 'false');
      toggleBtn.classList.toggle('active', !!guidedBrowseState.active);
    }
    var orderBtns = fractalControlsEl.querySelectorAll('[data-guided-order]');
    for (var i = 0; i < orderBtns.length; i++) {
      var b = orderBtns[i];
      var match = b.dataset.guidedOrder === guidedBrowseState.order;
      b.classList.toggle('active', match);
      b.setAttribute('aria-pressed', match ? 'true' : 'false');
    }
    var statusBadge = fractalControlsEl.querySelector('[data-guided-status]');
    if (statusBadge) {
      statusBadge.textContent = guidedBrowseState.active
        ? ('Guided (' + guidedBrowseState.order + ', step ' + guidedBrowseState.stepCount + '/' + guidedBrowseState.maxSteps + ')')
        : ('Mode: ' + guidedBrowseState.order + (guidedAutoplayPref ? ' · Autoplay ON' : ' · Autoplay OFF'));
    }
    var autoplayBtn = fractalControlsEl.querySelector('[data-guided-autoplay-toggle]');
    if (autoplayBtn) {
      autoplayBtn.textContent = guidedAutoplayPref ? 'Autoplay: ON' : 'Autoplay: OFF';
      autoplayBtn.setAttribute('aria-pressed', guidedAutoplayPref ? 'true' : 'false');
      autoplayBtn.classList.toggle('active', !!guidedAutoplayPref);
    }
    var ifaceBtns = fractalControlsEl.querySelectorAll('[data-interface-canvas-mode]');
    for (var j = 0; j < ifaceBtns.length; j++) {
      var ib = ifaceBtns[j];
      var isCur = ib.dataset.interfaceCanvasMode === fractalCanvasMode;
      ib.classList.toggle('active', isCur);
      ib.setAttribute('aria-pressed', isCur ? 'true' : 'false');
    }
  }

  function navigateHome() {
    if (!fractalGraph) return { ok: false, reason: 'fractal_graph_not_loaded' };
    pauseGuidedBrowse();
    navigationStack = [];
    currentFocusTileId = fractalRootTileId;
    fractalCodeBlockPath = null;
    fractalMediaLaneId = null;
    fractalActiveVideoId = null;
    fractalWorkerSimActiveTileId = null;
    fractalActiveDimension = 'all';
    currentFractalQuery = '';
    selectedTileId = null;
    closeLeafSurface({ skipSave: true });
    var searchInput = fractalControlsEl && fractalControlsEl.querySelector('[data-fractal-search-input]');
    if (searchInput) searchInput.value = '';
    updateHashForTile(fractalRootTileId);
    syncCleanCanvasClasses();
    renderFractalGrid();
    restoreScrollOffsets(0, 0);
    setDockSheetOpen(false);
    notifyFractalStateChanged();
    return { ok: true, currentFocusTileId: currentFocusTileId, stackDepth: 0 };
  }

  function tileRequiresProcessedKey(tileId, isCodeBlock) {
    if (!fractalDeepGate.enforced || fractalDeepGate.keyProcessed) return false;
    if (isCodeBlock) return true;
    var tid = String(tileId || '');
    if (!tid || tid === fractalRootTileId) return false;
    // Public surface video/media/HPC lanes remain explorable before key processing
    if (tid === 'tile:stream:root' || tid.indexOf('tile:stream:') === 0 ||
        tid === 'tile:space:hpc' || tid.indexOf('tile:space:hpc.') === 0 ||
        tid === 'tile:pubs:root' || tid === 'tile:market:japan_akiya') {
      return false;
    }
    // Deeper architecture, code modules, tools, governance, simulator & deeper sub-layers require processed key
    if (tid.indexOf('tile:modules:') === 0 || tid.indexOf('tile:domain:') === 0 ||
        tid.indexOf('tile:mod:') === 0 || tid.indexOf('tile:sys:') === 0 ||
        tid.indexOf('tile:tools:') === 0 || tid.indexOf('tile:tool:') === 0 ||
        tid.indexOf('tile:sub:') === 0 || tid.indexOf('tile:socket:') === 0 ||
        tid.indexOf('tile:mockup:') === 0) {
      return true;
    }
    return navigationStack.length >= 1;
  }

  function setDeepAccessGateState(next) {
    next = next || {};
    if (typeof next.enforced === 'boolean') fractalDeepGate.enforced = next.enforced;
    if (typeof next.accountSignedIn === 'boolean') fractalDeepGate.accountSignedIn = next.accountSignedIn;
    if (typeof next.keyProcessed === 'boolean') fractalDeepGate.keyProcessed = next.keyProcessed;
    if (!fractalDeepGate.enforced || fractalDeepGate.keyProcessed) {
      fractalDeepGate.lastBlockedTarget = null;
    }
    renderFractalNavChrome();
    return Object.assign({}, fractalDeepGate);
  }

  function getDeepAccessGateState() {
    return Object.assign({}, fractalDeepGate);
  }

  function openEnterKeyGateSurface(targetTileId, targetLabel) {
    if (!fractalGraph || !ensureFractalShellDOM()) return { ok: false, reason: 'unavailable' };
    ensureStageVisibleForOpen();
    fractalDeepGate.lastBlockedTarget = targetTileId || null;
    activeLeafTileId = targetTileId || currentFocusTileId || fractalRootTileId;
    fractalActiveStageTitle = 'Enter Your Key';
    if (tileField && fractalCleanCanvas) tileField.setAttribute('data-canvas-open', 'true');
    fractalLeafSurfaceEl.setAttribute('data-leaf-tile-id', activeLeafTileId);
    fractalLeafSurfaceEl.setAttribute('data-enter-key-gate', 'true');
    if (fractalCleanCanvas) {
      fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      applyCanvasPositionStyles();
    }
    var targetTile = fractalTiles[targetTileId];
    var displayName = targetLabel || (targetTile && targetTile.display_name) || targetTileId || 'Deeper Cube Layer';
    fractalLeafSurfaceEl.innerHTML =
      '<div class="fractal-leaf-header fractal-canvas-compact-header">' +
        '<h3 class="fractal-leaf-title">🔑 Enter Your Key</h3>' +
        '<div class="fractal-leaf-actions">' +
          '<button type="button" class="fractal-leaf-close" data-leaf-close aria-label="Close key gate">✕</button>' +
        '</div>' +
      '</div>' +
      '<div class="fractal-canvas-primary-body" data-canvas-primary-body="true">' +
        '<section class="fractal-key-gate-panel" data-key-gate-panel="true">' +
          '<p class="fractal-key-gate-lead"><strong>' + escapeHtml(displayName) + '</strong> is a deeper Fractal Mall layer.</p>' +
          '<p>Signing into an account alone does not unlock deeper code blocks, architecture layers, or worker-agent simulations. Your account must process an access key to pass. Videos and surface cards remain open.</p>' +
          '<div class="fractal-key-gate-status">' +
            '<span>Account: <strong>' + (fractalDeepGate.accountSignedIn ? 'Signed In' : 'Sign-In Required') + '</strong></span>' +
            '<span>Key Processed: <strong>' + (fractalDeepGate.keyProcessed ? 'Verified' : 'Required') + '</strong></span>' +
          '</div>' +
          '<form class="fractal-key-gate-form" data-enter-key-form="true">' +
            '<input type="text" class="fractal-key-gate-input" data-enter-key-input maxlength="64" placeholder="Enter your access key..." aria-label="Access key">' +
            '<button type="submit" class="fractal-key-gate-submit">Process Key</button>' +
          '</form>' +
          '<div class="fractal-key-gate-actions">' +
            '<button type="button" class="fractal-guided-chip" data-key-gate-videos>Explore Videos</button>' +
            '<button type="button" class="fractal-guided-chip" data-key-gate-home>Back to Categories</button>' +
          '</div>' +
          '<p class="fractal-source-blob-note" data-key-gate-feedback role="status" aria-live="polite">Hosted play.foundups.com verifies account sign-in and key redemption server-side (WSP 71); client previews never grant hosted authority.</p>' +
        '</section>' +
      '</div>';

    mountFractalLeafInline(activeLeafTileId);
    fractalLeafSurfaceEl.hidden = false;
    var closeBtn = fractalLeafSurfaceEl.querySelector('[data-leaf-close]');
    if (closeBtn) closeBtn.addEventListener('click', function() { closeContentCanvas(); });
    var videosBtn = fractalLeafSurfaceEl.querySelector('[data-key-gate-videos]');
    if (videosBtn) videosBtn.addEventListener('click', function() { closeContentCanvas(); setFractalDimension('videos'); });
    var homeBtn = fractalLeafSurfaceEl.querySelector('[data-key-gate-home]');
    if (homeBtn) homeBtn.addEventListener('click', function() { navigateHome(); });
    var keyForm = fractalLeafSurfaceEl.querySelector('[data-enter-key-form]');
    var keyFeedback = fractalLeafSurfaceEl.querySelector('[data-key-gate-feedback]');
    if (keyForm) {
      keyForm.addEventListener('submit', function(ev) {
        ev.preventDefault();
        var input = keyForm.querySelector('[data-enter-key-input]');
        var raw = input ? String(input.value || '').trim() : '';
        if (!raw) {
          if (keyFeedback) keyFeedback.textContent = 'Enter a key to continue.';
          return;
        }
        if (keyFeedback) {
          keyFeedback.textContent = 'Server-side key redemption is required on hosted play.foundups.com. Switch Access Gate to "Full Local Test" in + > Interface to inspect deeper layers locally.';
        }
      });
    }
    renderFractalNavChrome();
    return { ok: false, gated: true, reason: 'enter_key_required', targetTileId: targetTileId };
  }

  function openWorkerSimSurface(tileId) {
    if (!fractalGraph || !ensureFractalShellDOM()) return { ok: false, reason: 'unavailable' };
    var targetId = (tileId && fractalTiles[tileId]) ? tileId : (currentFocusTileId || fractalRootTileId);
    if (tileRequiresProcessedKey(targetId, true)) {
      return openEnterKeyGateSurface(targetId, 'Worker Agent Build Simulation');
    }
    ensureStageVisibleForOpen();
    var tile = fractalTiles[targetId] || {};
    var sf = getSourceFilesForTile(targetId);
    var hasCodeBlocks = !!(sf && sf.fileCount > 0);
    var cubeApi = (typeof window !== 'undefined' && window.FoundupCube) ? window.FoundupCube : null;
    activeLeafTileId = targetId;
    fractalWorkerSimActiveTileId = targetId;
    fractalActiveStageTitle = 'Worker Sim · ' + (tile.display_name || targetId);
    if (tileField && fractalCleanCanvas) tileField.setAttribute('data-canvas-open', 'true');
    fractalLeafSurfaceEl.setAttribute('data-leaf-tile-id', targetId);
    fractalLeafSurfaceEl.setAttribute('data-worker-sim-surface', 'true');
    if (fractalCleanCanvas) {
      fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      applyCanvasPositionStyles();
    }
    var simStageHtml = cubeApi
      ? '<div class="fractal-sim-canvas-wrap" data-worker-sim-live="true">' +
          '<canvas id="buildCanvas" class="fractal-worker-sim-canvas" width="440" height="260" aria-label="FoundUp worker agent cube simulation"></canvas>' +
        '</div>' +
        '<div class="fractal-sim-controls">' +
          '<button type="button" class="fractal-guided-chip" data-sim-cmd="spawnBuilder">+ Spawn Builder</button>' +
          '<button type="button" class="fractal-guided-chip" data-sim-cmd="fillBlocks">+ Build Block</button>' +
          '<button type="button" class="fractal-guided-chip" data-sim-cmd="reset">↺ Reset</button>' +
          (hasCodeBlocks ? '<button type="button" class="fractal-guided-chip active" data-sim-explode-code="' + escapeAttr(targetId) + '">Explode ' + sf.fileCount + ' Code Blocks →</button>' : '') +
        '</div>'
      : '<div class="fractal-source-blob-preview is-unavailable" data-worker-sim-fallback="true">' +
          '<p><strong>FoundUp Worker Build Cube</strong> (' + escapeHtml(tile.display_name || targetId) + ')</p>' +
          '<p class="fractal-source-blob-note">Worker simulation engine (<code>public/js/foundup-cube.js</code>) is not loaded in this runtime; cube blocks map directly to module structure.</p>' +
          (hasCodeBlocks ? '<p><button type="button" class="fractal-guided-chip active" data-sim-explode-code="' + escapeAttr(targetId) + '">Explode ' + sf.fileCount + ' Code Blocks →</button></p>' : '') +
        '</div>';

    fractalLeafSurfaceEl.innerHTML =
      '<div class="fractal-leaf-header fractal-canvas-compact-header">' +
        buildStageDragHandleHtml() +
        '<h3 class="fractal-leaf-title">🧱 Worker Sim · ' + escapeHtml(tile.display_name || targetId) + '</h3>' +
        buildStageActionsHtml('', 'Close worker simulation') +
      '</div>' +
      '<div class="fractal-canvas-primary-body" data-canvas-primary-body="true">' +
        simStageHtml +
      '</div>' +
      '<details class="fractal-canvas-details" data-canvas-details="true">' +
        '<summary>Details, Source &amp; Links</summary>' +
        '<div class="fractal-leaf-meta"><code>' + escapeHtml(targetId) + '</code> · Worker simulation seam: <code>public/js/foundup-cube.js</code> (builder / promoter / staker / founder agents)</div>' +
      '</details>';

    mountFractalLeafInline(targetId);
    fractalLeafSurfaceEl.hidden = false;
    if (cubeApi && typeof cubeApi.init === 'function') {
      try {
        var cv = fractalLeafSurfaceEl.querySelector('#buildCanvas');
        if (cv && typeof cv.getContext === 'function') {
          cubeApi.init('buildCanvas');
        }
      } catch (_simErr) {}
    }
    bindStageHeaderControls(function() { fractalWorkerSimActiveTileId = null; });
    fractalLeafSurfaceEl.querySelectorAll('[data-sim-cmd]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        if (!cubeApi || typeof cubeApi.command !== 'function') return;
        var cmd = btn.dataset.simCmd;
        if (cmd === 'spawnBuilder') cubeApi.command('spawnAgent', { type: 'builder', status: 'BUILDING' });
        else if (cmd === 'fillBlocks') cubeApi.command('fillBlocks', { count: 4 });
        else if (cmd === 'reset') cubeApi.command('reset');
      });
    });
    fractalLeafSurfaceEl.querySelectorAll('[data-sim-explode-code]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        enterCodeBlockView(btn.dataset.simExplodeCode, '');
      });
    });
    renderFractalNavChrome();
    return { ok: true, tileId: targetId, liveCubeEngine: !!cubeApi, hasCodeBlocks: hasCodeBlocks };
  }

  function normalizeVideoLaneKey(rawId) {
    if (!rawId) return '';
    return String(rawId).toLowerCase()
      .replace(/^tile:stream:lane\./, '')
      .replace(/^tile:investor:/, '')
      .replace(/^tile:space:/, '')
      .replace(/^tile:engine:/, '')
      .trim();
  }

  function formatDurationLabel(sec) {
    var n = Number(sec);
    if (!Number.isFinite(n) || n <= 0) return '';
    var m = Math.floor(n / 60);
    var s = Math.floor(n % 60);
    return m + ':' + (s < 10 ? '0' : '') + s;
  }

  function hydrateFractalVideoCatalog(catalogList) {
    fractalVideoCatalogByLane = Object.create(null);
    fractalAllVideos = [];
    var seenVid = Object.create(null);
    var sourceList = Array.isArray(catalogList) ? catalogList : [];
    for (var i = 0; i < sourceList.length; i++) {
      var lane = sourceList[i];
      if (!lane || typeof lane !== 'object') continue;
      var fid = normalizeVideoLaneKey(lane.foundup_id || lane.canonical_foundup_id || '');
      if (!fid) continue;
      var rawVideos = Array.isArray(lane.videos) ? lane.videos : [];
      var normalized = [];
      for (var j = 0; j < rawVideos.length; j++) {
        var v = rawVideos[j];
        if (!v || !v.video_id) continue;
        var vidObj = {
          video_id: String(v.video_id),
          title: String(v.title || v.video_id),
          thumbnail_url: safeHttpUrl(v.thumbnail_url) || ('https://i.ytimg.com/vi/' + encodeURIComponent(String(v.video_id)) + '/hqdefault.jpg'),
          embed_url: 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(String(v.video_id)) + '?playsinline=1&rel=0',
          source_url: safeHttpUrl(v.source_url) || ('https://www.youtube.com/watch?v=' + encodeURIComponent(String(v.video_id))),
          timestamp: v.timestamp || '',
          duration_seconds: Number(v.duration_seconds) || 0,
          lane_id: fid,
          lane_title: String(lane.title || fid),
          is_audio: fid === 'antifafm' || /song|radio|music|podcast|audio/i.test(String(v.title || ''))
        };
        normalized.push(vidObj);
        if (!seenVid[vidObj.video_id]) {
          seenVid[vidObj.video_id] = true;
          fractalAllVideos.push(vidObj);
        }
      }
      if (normalized.length) {
        var bucket = { laneId: fid, title: String(lane.title || fid), posterUrl: safeHttpUrl(lane.poster_url) || '', videos: normalized };
        fractalVideoCatalogByLane[fid] = bucket;
        if (lane.canonical_foundup_id) {
          fractalVideoCatalogByLane[normalizeVideoLaneKey(lane.canonical_foundup_id)] = bucket;
        }
      }
    }
    // Also index graph-native video tiles (e.g. HPC SchumerOUT Shorts)
    if (fractalTiles) {
      Object.keys(fractalTiles).forEach(function(tid) {
        var t = fractalTiles[tid];
        var m = t && t.metadata;
        if (!m || !m.video_id) return;
        var vid = String(m.video_id);
        var laneKey = normalizeVideoLaneKey(t.parent_tile_id || 'hpc');
        var vObj = {
          video_id: vid,
          title: String(t.display_name || vid),
          thumbnail_url: safeHttpUrl(m.thumbnail_url) || ('https://i.ytimg.com/vi/' + encodeURIComponent(vid) + '/hqdefault.jpg'),
          embed_url: 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(vid) + '?playsinline=1&rel=0',
          source_url: safeHttpUrl(t.action_target && t.action_target.primary_url) || ('https://www.youtube.com/watch?v=' + encodeURIComponent(vid)),
          timestamp: m.published_date || '',
          duration_seconds: Number(m.duration_seconds) || 0,
          lane_id: laneKey,
          lane_title: (fractalTiles[t.parent_tile_id] && fractalTiles[t.parent_tile_id].display_name) || laneKey,
          is_audio: false
        };
        if (!fractalVideoCatalogByLane[laneKey]) {
          fractalVideoCatalogByLane[laneKey] = { laneId: laneKey, title: vObj.lane_title, posterUrl: '', videos: [] };
        }
        fractalVideoCatalogByLane[laneKey].videos.push(vObj);
        if (!seenVid[vid]) {
          seenVid[vid] = true;
          fractalAllVideos.push(vObj);
        }
      });
    }
  }

  function isClassActionTile(tileId) {
    if (!tileId) return false;
    if (tileId === 'tile:foundup:classaction' || tileId.indexOf('tile:classaction:') === 0) return true;
    var t = fractalTiles[tileId];
    if (!t || !t.metadata) return false;
    var m = t.metadata;
    return m.foundup_id === 'classaction' ||
      m.parent_foundup_id === 'classaction' ||
      !!m.classaction_doc_id ||
      !!m.classaction_case_id;
  }

  function resolveClassActionScope(tileId) {
    var t = tileId ? fractalTiles[tileId] : null;
    var m = (t && t.metadata) || {};
    var anchor = activeReadingAnchor && (!tileId || activeReadingAnchor.tileId === tileId) ? activeReadingAnchor : null;
    var docId = m.classaction_doc_id || m.doc_id || (anchor && anchor.docId) || null;
    var caseId = m.classaction_case_id || (anchor && anchor.caseId) || m.primary_case_id || null;
    var editionRevision = m.edition_revision || (anchor && anchor.editionRevision) || null;
    var sectionAnchor = (anchor && anchor.sectionAnchor) ||
      (Array.isArray(m.sections) && m.sections.length ? m.sections[0].section_anchor : null);
    return {
      tileId: tileId || (activeReadingAnchor && activeReadingAnchor.tileId) || 'tile:foundup:classaction',
      caseId: caseId,
      docId: docId,
      editionRevision: editionRevision,
      sectionAnchor: sectionAnchor
    };
  }

  function normalizeClassActionReactionCard(item) {
    if (!item || typeof item !== 'object' || !item.video_id) return null;
    var rawVid = String(item.video_id);
    var docId = item.doc_id || null;
    var caseId = item.case_id || null;
    return {
      video_id: rawVid,
      title: String(item.title || ('Reaction on ' + (docId || caseId || rawVid))),
      thumbnail_url: safeHttpUrl(item.thumbnail_url) || ('https://i.ytimg.com/vi/' + encodeURIComponent(rawVid) + '/hqdefault.jpg'),
      embed_url: 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(rawVid) + '?playsinline=1&rel=0',
      source_url: safeHttpUrl(item.source_url) || ('https://www.youtube.com/watch?v=' + encodeURIComponent(rawVid)),
      timestamp: item.created_at || item.timestamp || '',
      duration_seconds: item.duration_ms ? Math.round(Number(item.duration_ms) / 1000) : (Number(item.duration_seconds) || 0),
      lane_id: 'classaction',
      lane_title: docId ? (docId + (caseId ? ' · ' + caseId : '')) : (caseId || 'ClassAction'),
      is_audio: false,
      classaction_scope: {
        reactionId: item.reaction_id || rawVid,
        caseId: caseId,
        docId: docId,
        editionRevision: item.edition_revision || null,
        sectionAnchor: item.section_anchor || null,
        privacyStatus: item.privacy_status || 'unlisted',
        status: item.status || 'approved',
        publicPlaylist: !!item.public_playlist,
        embeddable: item.embeddable !== false,
        audience: item.audience || 'PUBLIC_APPROVED'
      }
    };
  }

  function getClassActionVideosForTile(tileId) {
    if (!isClassActionTile(tileId)) return [];
    var scope = resolveClassActionScope(tileId);
    var results = [];
    for (var i = 0; i < classActionReactionsList.length; i++) {
      var r = classActionReactionsList[i];
      if (!r || r.status !== 'approved') continue;
      if (r.privacy_status !== 'unlisted' || r.public_playlist !== false || r.embeddable !== true || r.link_reshare_consent !== true) continue;
      if (r.audience === 'PUBLIC_APPROVED') {
        if (!classActionGuestConsent || r.guest_viewing_consent !== true) continue;
      } else if (r.audience !== 'MEMBER_ONLY' || !window.classActionResearch?.isMember()) continue;
      if (scope.docId && r.doc_id !== scope.docId) continue;
      if (scope.editionRevision && r.edition_revision !== scope.editionRevision) continue;
      if (scope.caseId && r.case_id !== scope.caseId) continue;
      var card = normalizeClassActionReactionCard(r);
      if (card) results.push(card);
    }
    return results;
  }

  function loadClassActionListing(scope, more) {
    const key = JSON.stringify([scope.tileId, scope.caseId, scope.docId, scope.editionRevision]);
    if (classActionListing?.key !== key) {
      classActionListing?.controller.abort();
      classActionListing = null;
      classActionReactionsList = [];
    }
    if (classActionListing && !more) return classActionListing;
    const listing = { key, state: 'loading', controller: new AbortController(), total: classActionListing?.total || 0 };
    classActionListing = listing;
    const offset = classActionReactionsList.length;
    window.classActionResearch.reactions(scope, listing.controller.signal, offset).then(result => {
      if (classActionListing !== listing) return;
      classActionReactionsList = classActionReactionsList.concat(result.items);
      listing.total = result.total_eligible;
      listing.state = 'ready';
    }).catch(() => { listing.state = 'unavailable'; }).finally(() => {
      if (classActionListing === listing && fractalActiveDimension === 'videos' &&
          (fractalMediaLaneId || currentFocusTileId) === scope.tileId) renderFractalMediaWallGrid();
    });
    return listing;
  }

  function setClassActionReactions(list, opts) {
    opts = opts || {};
    classActionReactionsList = Array.isArray(list) ? list.slice() : [];
    if (typeof opts.guestConsent === 'boolean') {
      classActionGuestConsent = opts.guestConsent;
    }
    if (fractalGraph && isClassActionTile(fractalMediaLaneId || currentFocusTileId)) {
      renderFractalNavChrome();
      if (fractalCleanCanvas && (fractalMediaLaneId !== null || fractalActiveDimension === 'videos')) {
        renderFractalMediaWallGrid();
      }
    }
    return classActionReactionsList.length;
  }

  function setClassActionGuestConsent(consented) {
    classActionGuestConsent = !!consented;
    if (fractalGraph && isClassActionTile(fractalMediaLaneId || currentFocusTileId)) {
      renderFractalNavChrome();
      if (fractalCleanCanvas && (fractalMediaLaneId !== null || fractalActiveDimension === 'videos')) {
        renderFractalMediaWallGrid();
      }
    }
    return classActionGuestConsent;
  }

  function buildClassActionReactHandoff(scopeOpts) {
    scopeOpts = scopeOpts || {};
    var tileId = scopeOpts.tileId || activeLeafTileId || fractalMediaLaneId || currentFocusTileId || 'tile:foundup:classaction';
    var scope = resolveClassActionScope(tileId);
    var caseId = scopeOpts.caseId !== undefined ? scopeOpts.caseId : scope.caseId;
    var docId = scopeOpts.docId !== undefined ? scopeOpts.docId : scope.docId;
    var editionRevision = scopeOpts.editionRevision !== undefined ? scopeOpts.editionRevision : scope.editionRevision;
    var sectionAnchor = scopeOpts.sectionAnchor !== undefined ? scopeOpts.sectionAnchor : scope.sectionAnchor;
    var scrollOffset = Number.isFinite(Number(scopeOpts.scrollOffset))
      ? Number(scopeOpts.scrollOffset)
      : ((activeReadingAnchor && activeReadingAnchor.scrollOffset) || captureScrollOffsets().scrollTop || 0);
    var origin = (typeof window !== 'undefined' && window.location && /^https?:$/.test(window.location.protocol))
      ? window.location.origin
      : 'https://play.foundups.com';
    var returnUrl = new URL('/member/?foundup=classaction&fractal=1', origin);
    if (caseId) returnUrl.searchParams.set('ca_case', String(caseId));
    if (docId) returnUrl.searchParams.set('ca_doc', String(docId));
    if (editionRevision) returnUrl.searchParams.set('ca_rev', String(editionRevision));
    if (sectionAnchor) returnUrl.searchParams.set('ca_sec', String(sectionAnchor));
    if (scrollOffset > 0) returnUrl.searchParams.set('ca_scroll', String(Math.round(scrollOffset)));
    returnUrl.hash = '#tile:' + String(tileId);
    return {
      returnTo: returnUrl.href,
      caseId: caseId,
      docId: docId,
      editionRevision: editionRevision,
      sectionAnchor: sectionAnchor,
      scrollOffset: scrollOffset,
      reshareNotice: YOUTUBE_UNLISTED_NOTICE
    };
  }

  function openClassActionSourceFromReaction(reactionScope) {
    reactionScope = reactionScope || {};
    var targetTileId = reactionScope.docId
      ? ('tile:classaction:' + reactionScope.docId)
      : (reactionScope.caseId ? ('tile:classaction:' + reactionScope.caseId) : 'tile:foundup:classaction');
    if (!fractalTiles[targetTileId]) {
      targetTileId = 'tile:foundup:classaction';
    }
    var opened = openLeafSurface(targetTileId, {
      sectionAnchor: reactionScope.sectionAnchor || null,
      requestedEditionRevision: reactionScope.editionRevision || null,
      caseId: reactionScope.caseId || null,
      preserveReturnScroll: true
    });
    if (opened && Number.isFinite(Number(reactionScope.scrollOffset))) {
      restoreScrollOffsets(Number(reactionScope.scrollOffset), 0);
    }
    return {
      ok: !!opened,
      tileId: targetTileId,
      readingAnchor: activeReadingAnchor ? Object.assign({}, activeReadingAnchor) : null
    };
  }

  function getVideosForTile(tileId) {
    if (!tileId) return [];
    if (isClassActionTile(tileId)) {
      return getClassActionVideosForTile(tileId);
    }
    var key = normalizeVideoLaneKey(tileId);
    if (key && fractalVideoCatalogByLane[key] && fractalVideoCatalogByLane[key].videos.length) {
      return fractalVideoCatalogByLane[key].videos;
    }
    var t = fractalTiles[tileId];
    var fid = t && t.metadata && normalizeVideoLaneKey(t.metadata.foundup_id || t.metadata.canonical_foundup_id || '');
    if (fid && fractalVideoCatalogByLane[fid] && fractalVideoCatalogByLane[fid].videos.length) {
      return fractalVideoCatalogByLane[fid].videos;
    }
    if (t && Array.isArray(t.children_tile_ids) && t.children_tile_ids.length) {
      var childVids = [];
      for (var ci = 0; ci < t.children_tile_ids.length; ci++) {
        var cid = t.children_tile_ids[ci];
        var cKey = normalizeVideoLaneKey(cid);
        if (cKey && fractalVideoCatalogByLane[cKey] && fractalVideoCatalogByLane[cKey].videos.length) {
          childVids = childVids.concat(fractalVideoCatalogByLane[cKey].videos);
        }
      }
      if (childVids.length) return childVids;
    }
    if (tileId === fractalRootTileId || tileId === 'tile:stream:root') {
      return fractalAllVideos;
    }
    return [];
  }

  function tileHasEnterableVideos(tileId) {
    if (!fractalCleanCanvas || !tileId || !fractalTiles[tileId]) return false;
    var key = normalizeVideoLaneKey(tileId);
    return !!(key && fractalVideoCatalogByLane[key] && fractalVideoCatalogByLane[key].videos.length > 0);
  }

  function enterVideoLaneView(tileId, opts) {
    opts = opts || {};
    var classActionScoped = isClassActionTile(tileId);
    var vids = getVideosForTile(tileId);
    if (!vids.length && !classActionScoped) return { ok: false, reason: 'no_videos_for_tile' };
    if (opts.skipPush !== true && (currentFocusTileId !== tileId || fractalMediaLaneId !== tileId)) {
      var offsets = captureScrollOffsets();
      navigationStack.push({
        tileId: currentFocusTileId,
        codeBlockPath: fractalCodeBlockPath,
        mediaLaneId: fractalMediaLaneId,
        dimension: fractalActiveDimension,
        activeLeafTileId: activeLeafTileId,
        selectedTileId: tileId,
        selectedSourceFilePath: selectedSourceFilePath,
        readingAnchor: activeReadingAnchor ? Object.assign({}, activeReadingAnchor) : null,
        lens: currentFractalLens,
        query: currentFractalQuery,
        sortOrder: currentFractalSort,
        editorialFilter: currentFractalEditorialFilter,
        scrollTop: offsets.scrollTop,
        windowScrollY: offsets.windowScrollY,
        leafReturnScroll: leafReturnScroll ? Object.assign({}, leafReturnScroll) : null,
        fromLeafJump: false
      });
    }
    pauseGuidedBrowse();
    if (!classActionScoped) currentFocusTileId = tileId;
    fractalCodeBlockPath = null;
    fractalMediaLaneId = tileId;
    fractalActiveDimension = 'videos';
    fractalMediaDisplayLimit = 60;
    selectedTileId = tileId;
    closeLeafSurface({ skipSave: true });
    updateHashForTile(classActionScoped ? currentFocusTileId : tileId);
    syncCleanCanvasClasses();
    renderFractalGrid();
    restoreScrollOffsets(0, 0);
    if (opts.skipSave !== true) notifyFractalStateChanged();
    return { ok: true, tileId: tileId, videoCount: vids.length, scoped: classActionScoped, stackDepth: navigationStack.length };
  }

  function getActiveMediaList() {
    var activeTile = fractalMediaLaneId || currentFocusTileId;
    if (isClassActionTile(activeTile)) {
      var caBase = getVideosForTile(activeTile);
      if (fractalActiveDimension === 'audio') {
        return caBase.filter(function(v) { return !!v.is_audio; });
      }
      return caBase;
    }
    var base = getVideosForTile(activeTile);
    if (!base.length) base = fractalAllVideos;
    if (fractalActiveDimension === 'audio') {
      return base.filter(function(v) { return !!v.is_audio; });
    }
    return base;
  }

  function openVideoCardSurface(videoId, opts) {
    opts = opts || {};
    if (!fractalGraph || !ensureFractalShellDOM()) return { ok: false, reason: 'unavailable' };
    var list = getActiveMediaList();
    var idx = -1;
    for (var i = 0; i < list.length; i++) {
      if (list[i].video_id === videoId) { idx = i; break; }
    }
    if (idx < 0 && !isClassActionTile(fractalMediaLaneId || currentFocusTileId) && fractalAllVideos.length) {
      list = fractalAllVideos;
      for (var ai = 0; ai < list.length; ai++) {
        if (list[ai].video_id === videoId) { idx = ai; break; }
      }
    }
    if (idx < 0 && opts.tile && opts.tile.metadata && opts.tile.metadata.video_id) {
      var mt = opts.tile.metadata;
      var rawVid = String(mt.video_id);
      list = [{
        video_id: rawVid,
        title: String(opts.tile.display_name || rawVid),
        thumbnail_url: safeHttpUrl(mt.thumbnail_url) || ('https://i.ytimg.com/vi/' + encodeURIComponent(rawVid) + '/hqdefault.jpg'),
        embed_url: 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(rawVid) + '?playsinline=1&rel=0',
        source_url: safeHttpUrl(opts.tile.action_target && opts.tile.action_target.primary_url) || ('https://www.youtube.com/watch?v=' + encodeURIComponent(rawVid)),
        timestamp: mt.published_date || '',
        duration_seconds: Number(mt.duration_seconds) || 0,
        lane_id: normalizeVideoLaneKey(opts.tile.parent_tile_id || 'hpc'),
        lane_title: (fractalTiles[opts.tile.parent_tile_id] && fractalTiles[opts.tile.parent_tile_id].display_name) || 'Video',
        is_audio: false
      }];
      idx = 0;
    }
    if (idx < 0) return { ok: false, reason: 'video_not_found' };
    ensureStageVisibleForOpen();
    var vid = list[idx];
    var prevVid = idx > 0 ? list[idx - 1] : null;
    var nextVid = idx + 1 < list.length ? list[idx + 1] : null;
    activeLeafTileId = (opts.tileId && fractalTiles[opts.tileId]) ? opts.tileId : (currentFocusTileId || fractalRootTileId);
    if (opts.tileId && fractalTiles[opts.tileId]) {
      selectedTileId = opts.tileId;
      syncFractalSelectionHighlight(false);
    }
    fractalActiveVideoId = vid.video_id;
    fractalActiveStageTitle = vid.title || vid.video_id;
    if (tileField && fractalCleanCanvas) tileField.setAttribute('data-canvas-open', 'true');
    fractalLeafSurfaceEl.setAttribute('data-leaf-tile-id', activeLeafTileId);
    fractalLeafSurfaceEl.setAttribute('data-active-video-id', vid.video_id);
    if (fractalCleanCanvas) {
      fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      applyCanvasPositionStyles();
    }
    var stepNavHtml =
      (prevVid ? '<button type="button" class="fractal-canvas-step-btn" data-media-step-id="' + escapeAttr(prevVid.video_id) + '" aria-label="Previous video">←</button>' : '') +
      (nextVid ? '<button type="button" class="fractal-canvas-step-btn" data-media-step-id="' + escapeAttr(nextVid.video_id) + '" aria-label="Next video">→</button>' : '');
    var dur = formatDurationLabel(vid.duration_seconds);
    var caMeta = vid.classaction_scope || null;
    var caActionsHtml = caMeta ? (
      '<div class="fractal-ca-video-actions" data-ca-video-actions="true">' +
        '<button type="button" class="fractal-crosslink-pill" data-ca-read-source="true">Read source' +
          (caMeta.docId ? ' (' + escapeHtml(caMeta.docId) + ')' : '') +
        '</button>' +
        '<button type="button" class="fractal-crosslink-pill" data-ca-canvas-toggle="true">' +
          (fractalCanvasMode === 'fullscreen' ? 'Split View' : 'Full Screen') +
        '</button>' +
        classActionReactLink(caMeta) +
        '<p class="fractal-ca-reshare-note" data-ca-reshare-notice="true">' + escapeHtml(YOUTUBE_UNLISTED_NOTICE) + '</p>' +
      '</div>'
    ) : '';
    fractalLeafSurfaceEl.innerHTML =
      '<div class="fractal-leaf-header fractal-canvas-compact-header">' +
        buildStageDragHandleHtml() +
        '<h3 class="fractal-leaf-title">' + escapeHtml(vid.title) + '</h3>' +
        buildStageActionsHtml(stepNavHtml, 'Close video stage') +
      '</div>' +
      '<div class="fractal-canvas-primary-body" data-canvas-primary-body="true">' +
        '<div class="fractal-video-stage" data-video-player-stage="true">' +
          '<iframe class="fractal-video-iframe" src="' + escapeAttr(vid.embed_url) + '" title="' + escapeAttr(vid.title) + '" ' +
            'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>' +
        '</div>' +
        '<div class="fractal-video-caption">' +
          '<span>' + escapeHtml(vid.lane_title + (dur ? ' · ' + dur : '')) + '</span>' +
          '<a href="' + escapeAttr(vid.source_url) + '" target="_blank" rel="noopener noreferrer">Open on YouTube ↗</a>' +
        '</div>' +
        caActionsHtml +
      '</div>' +
      '<details class="fractal-canvas-details" data-canvas-details="true">' +
        '<summary>Details, Source &amp; Links</summary>' +
        '<div class="fractal-leaf-meta"><code>video:' + escapeHtml(vid.video_id) + '</code> · ' + escapeHtml(vid.lane_title) + (vid.timestamp ? ' · ' + escapeHtml(vid.timestamp) : '') + '</div>' +
        '<p class="fractal-source-blob-note">External YouTube embed requires network access and may be blocked in offline file previews; use Open on YouTube if unavailable.</p>' +
      '</details>';

    mountFractalLeafInline(activeLeafTileId);
    fractalLeafSurfaceEl.hidden = false;
    bindStageHeaderControls(function() { fractalActiveVideoId = null; });
    fractalLeafSurfaceEl.querySelectorAll('[data-media-step-id]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        openVideoCardSurface(btn.dataset.mediaStepId);
      });
    });
    if (caMeta) {
      bindClassActionReact(fractalLeafSurfaceEl, caMeta);
      var readSourceBtn = fractalLeafSurfaceEl.querySelector('[data-ca-read-source]');
      if (readSourceBtn) {
        readSourceBtn.addEventListener('click', function() {
          openClassActionSourceFromReaction(caMeta);
        });
      }
    }
    var videoCanvasToggle = fractalLeafSurfaceEl.querySelector('[data-ca-canvas-toggle]');
    if (videoCanvasToggle) {
      videoCanvasToggle.addEventListener('click', function() {
        var nextMode = fractalCanvasMode === 'fullscreen' ? 'docked' : 'fullscreen';
        setCanvasMode(nextMode);
        openVideoCardSurface(vid.video_id, opts);
      });
    }
    renderFractalNavChrome();
    notifyFractalStateChanged();
    return { ok: true, videoId: vid.video_id, tileId: activeLeafTileId, laneId: vid.lane_id, index: idx, total: list.length };
  }

  function tileHasEnterableCodeBlocks(tileId) {
    if (!fractalCleanCanvas || !tileId || !fractalTiles[tileId]) return false;
    var tile = fractalTiles[tileId];
    if (isDocumentReaderTile(tile, tileId)) return false;
    var sf = getSourceFilesForTile(tileId);
    return !!(sf && sf.fileCount > 0);
  }

  function getCodeBlocksForTile(tileId, subPath) {
    var sf = getSourceFilesForTile(tileId);
    if (!sf || !sf.files.length) return { folders: [], files: [], subPath: '', totalFiles: 0, sf: null };
    var prefix = typeof subPath === 'string' ? subPath.replace(/^\/+/, '') : '';
    if (prefix && prefix.charAt(prefix.length - 1) !== '/') prefix += '/';
    var folderMap = Object.create(null);
    var directFiles = [];
    for (var i = 0; i < sf.files.length; i++) {
      var f = sf.files[i];
      var rel = String(f.relativePath || '').replace(/^\/+/, '');
      if (prefix && rel.indexOf(prefix) !== 0) continue;
      var rest = prefix ? rel.slice(prefix.length) : rel;
      if (!rest) continue;
      var slashIdx = rest.indexOf('/');
      if (slashIdx !== -1) {
        var dirName = rest.slice(0, slashIdx);
        var dirPath = prefix + dirName + '/';
        if (!folderMap[dirPath]) {
          folderMap[dirPath] = { kind: 'folder', name: dirName, subPath: dirPath, fileCount: 0, sampleFiles: [] };
        }
        folderMap[dirPath].fileCount += 1;
        if (folderMap[dirPath].sampleFiles.length < 4) {
          folderMap[dirPath].sampleFiles.push(rest.slice(slashIdx + 1));
        }
      } else {
        var dotIdx = rest.lastIndexOf('.');
        var ext = dotIdx > 0 ? rest.slice(dotIdx + 1).toLowerCase() : 'file';
        directFiles.push({
          kind: 'file',
          name: rest,
          ext: ext,
          fullPath: f.fullPath,
          relativePath: f.relativePath,
          url: f.url,
          hasEmbeddedBlob: !!lookupEmbeddedBlob(f.fullPath)
        });
      }
    }
    var folders = Object.keys(folderMap).sort().map(function(k) { return folderMap[k]; });
    directFiles.sort(function(a, b) { return a.name.localeCompare(b.name); });
    return { folders: folders, files: directFiles, subPath: prefix, totalFiles: sf.fileCount, sf: sf };
  }

  function enterCodeBlockView(tileId, subPath, opts) {
    opts = opts || {};
    if (!fractalGraph || !fractalTiles[tileId]) return { ok: false, reason: 'tile_not_found' };
    if (tileRequiresProcessedKey(tileId, true)) {
      return openEnterKeyGateSurface(tileId, (fractalTiles[tileId] && fractalTiles[tileId].display_name) || tileId);
    }
    var sf = getSourceFilesForTile(tileId);
    if (!sf || !sf.fileCount) return { ok: false, reason: 'no_source_files' };
    var targetSub = typeof subPath === 'string' ? subPath.replace(/^\/+/, '') : '';
    if (targetSub && targetSub.charAt(targetSub.length - 1) !== '/') targetSub += '/';

    if (opts.skipPush !== true && (currentFocusTileId !== tileId || fractalCodeBlockPath !== targetSub)) {
      var offsets = captureScrollOffsets();
      navigationStack.push({
        tileId: currentFocusTileId,
        codeBlockPath: fractalCodeBlockPath,
        dimension: fractalActiveDimension,
        activeLeafTileId: activeLeafTileId,
        selectedTileId: tileId,
        selectedSourceFilePath: selectedSourceFilePath,
        lens: currentFractalLens,
        query: currentFractalQuery,
        sortOrder: currentFractalSort,
        editorialFilter: currentFractalEditorialFilter,
        scrollTop: offsets.scrollTop,
        windowScrollY: offsets.windowScrollY,
        leafReturnScroll: leafReturnScroll ? Object.assign({}, leafReturnScroll) : null,
        fromLeafJump: false
      });
    }

    pauseGuidedBrowse();
    currentFocusTileId = tileId;
    fractalCodeBlockPath = targetSub;
    fractalActiveDimension = 'all';
    selectedTileId = tileId;
    closeLeafSurface({ skipSave: true });
    updateHashForTile(tileId);
    syncCleanCanvasClasses();
    renderFractalGrid();
    restoreScrollOffsets(0, 0);
    if (opts.skipSave !== true) notifyFractalStateChanged();
    return { ok: true, tileId: tileId, codeBlockPath: fractalCodeBlockPath, fileCount: sf.fileCount, stackDepth: navigationStack.length };
  }

  function openCodeFileSurface(tileId, fullPath) {
    if (!fractalGraph || !fractalTiles[tileId] || !ensureFractalShellDOM()) return { ok: false, reason: 'unavailable' };
    var sf = getSourceFilesForTile(tileId);
    if (!sf) return { ok: false, reason: 'no_source_files' };
    var match = null;
    for (var i = 0; i < sf.files.length; i++) {
      if (sf.files[i].fullPath === fullPath || sf.files[i].relativePath === fullPath) {
        match = sf.files[i];
        break;
      }
    }
    if (!match) return { ok: false, reason: 'file_not_found' };
    var shortRev = sf.sourceRevision ? sf.sourceRevision.slice(0, 9) : 'pinned';
    var blob = lookupEmbeddedBlob(match.fullPath);
    var blobRev = (blob && blob.revision ? String(blob.revision).slice(0, 9) : '') || shortRev;
    var isMd = /\.md$/i.test(match.relativePath);
    var bodyHtml = '';
    if (blob && typeof blob.text === 'string') {
      if (isMd) {
        bodyHtml = '<section class="fractal-document-reader fractal-document-reader-primary" data-document-reader="true">' +
          '<div class="fractal-reader-body" data-document-body="true" data-content-source="local_source_blob">' +
            renderSafeMarkdown(blob.text) +
          '</div></section>';
      } else {
        var lines = blob.text.split(/\r?\n/);
        var maxLines = 240;
        bodyHtml =
          '<div class="fractal-source-blob-preview" data-source-blob-preview="true" data-blob-revision="' + escapeAttr(blobRev) + '">' +
            '<div class="fractal-source-blob-header"><span>Pinned Source File</span><code class="fractal-source-blob-rev">@ ' + escapeHtml(blobRev) + '</code></div>' +
            '<pre class="fractal-source-blob-code"><code>' + escapeHtml(lines.slice(0, maxLines).join('\n')) + '</code></pre>' +
            (lines.length > maxLines ? '<div class="fractal-source-blob-note">Showing L1-L' + maxLines + ' of ' + lines.length + ' lines</div>' : '') +
          '</div>';
      }
    } else {
      bodyHtml =
        '<div class="fractal-source-blob-preview is-unavailable" data-source-blob-preview="true" data-blob-available="false">' +
          '<p>File mapped in pinned module index <code>' + escapeHtml(match.fullPath) + '</code> (@ <code>' + escapeHtml(shortRev) + '</code>).</p>' +
          '<p class="fractal-source-blob-note">Inline source text is not embedded for this file in the offline snapshot; use the pinned GitHub source link below.</p>' +
          (match.url ? '<p><a class="fractal-source-selected-cta" data-selected-source-file-link href="' + escapeAttr(match.url) + '" target="_blank" rel="noopener noreferrer">Open pinned file @ ' + escapeHtml(shortRev) + ' ↗</a></p>' : '') +
        '</div>';
    }

    ensureStageVisibleForOpen();
    var fileName = match.relativePath.split('/').pop() || match.relativePath;
    activeLeafTileId = tileId;
    selectedSourceFilePath = match.fullPath;
    fractalActiveStageTitle = fileName;
    if (tileField && fractalCleanCanvas) tileField.setAttribute('data-canvas-open', 'true');
    fractalLeafSurfaceEl.setAttribute('data-leaf-tile-id', tileId);
    fractalLeafSurfaceEl.setAttribute('data-code-file-path', match.fullPath);
    if (fractalCleanCanvas) {
      fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      applyCanvasPositionStyles();
    }
    fractalLeafSurfaceEl.innerHTML =
      '<div class="fractal-leaf-header fractal-canvas-compact-header">' +
        buildStageDragHandleHtml() +
        '<h3 class="fractal-leaf-title">' + escapeHtml(fileName) + '</h3>' +
        buildStageActionsHtml('', 'Close code stage') +
      '</div>' +
      '<div class="fractal-canvas-primary-body" data-canvas-primary-body="true">' + bodyHtml + '</div>' +
      '<details class="fractal-canvas-details" data-canvas-details="true">' +
        '<summary>Details, Source &amp; Links</summary>' +
        '<div class="fractal-leaf-meta"><code>' + escapeHtml(match.fullPath) + '</code> · <span data-reader-revision="' + escapeAttr(blobRev) + '">@ ' + escapeHtml(blobRev) + '</span></div>' +
        (match.url ? '<div class="fractal-leaf-primary-link"><a href="' + escapeAttr(match.url) + '" target="_blank" rel="noopener noreferrer">Open verified target ↗</a></div>' : '') +
      '</details>';

    mountFractalLeafInline(tileId);
    fractalLeafSurfaceEl.hidden = false;
    bindStageHeaderControls();
    renderFractalNavChrome();
    notifyFractalStateChanged();
    return { ok: true, tileId: tileId, fullPath: match.fullPath, hasBlob: !!blob };
  }

  function tileMatchesDimension(tile, dim) {
    if (!dim || dim === 'all') return true;
    if (!tile) return false;
    var client = getGraphClient();
    var tid = String(tile.tile_id || '');
    var lowTid = tid.toLowerCase();
    var tkind = tile.tile_kind || '';
    var modes = (client && typeof client.deriveElementModes === 'function') ? client.deriveElementModes(tile) : ['cards'];
    var fkind = (client && typeof client.deriveFoundupKind === 'function') ? client.deriveFoundupKind(tile) : 'tool';
    var sf = getSourceFilesForTile(tid);
    if (dim === 'videos') {
      return tkind === 'wikitube_stream' || lowTid.indexOf('tile:stream:') === 0 ||
        lowTid.indexOf('schumerout') !== -1 || modes.indexOf('video') !== -1 ||
        !!(tile.metadata && (tile.metadata.video_id || (Array.isArray(tile.metadata.videos) && tile.metadata.videos.length)));
    }
    if (dim === 'audio') {
      return modes.indexOf('podcast') !== -1 || lowTid.indexOf('antifafm') !== -1 || lowTid.indexOf('audio') !== -1 || lowTid.indexOf('podcast') !== -1;
    }
    if (dim === 'images') {
      return modes.indexOf('pictures') !== -1 || tkind === 'mockup_cube' || tkind === 'market_override' ||
        !!(tile.metadata && (tile.metadata.poster_url || tile.metadata.image_url));
    }
    if (dim === 'cards') {
      return fkind === 'card' || tkind === 'opus_series' || tkind === 'opus_item' || lowTid.indexOf('tile:pubs:') === 0 || lowTid.indexOf('tile:opus:') === 0;
    }
    if (dim === 'code') {
      return !!(sf && sf.fileCount > 0) || tkind === 'system_cube' || tkind === 'code_module' || tkind === 'subcomponent' ||
        lowTid.indexOf('tile:mod:') === 0 || lowTid.indexOf('tile:domain:') === 0 || lowTid.indexOf('tile:modules:') === 0 || lowTid.indexOf('tile:sys:') === 0;
    }
    if (dim === 'sim') {
      return lowTid.indexOf('simulator') !== -1 || lowTid.indexOf('buildcanvas') !== -1 || lowTid.indexOf('mockup') !== -1 || tkind === 'system_cube' || tkind === 'foundup_venture';
    }
    return true;
  }

  function setFractalDimension(dim) {
    if (!fractalGraph || FRACTAL_DIMENSIONS.indexOf(dim) === -1) return false;
    pauseGuidedBrowse();
    // If human picks 'code' while standing inside a tile that owns source files, enter its code blocks directly!
    if (dim === 'code' && fractalCodeBlockPath === null && tileHasEnterableCodeBlocks(currentFocusTileId)) {
      enterCodeBlockView(currentFocusTileId, '');
      return true;
    }
    if (dim === 'all') {
      fractalMediaLaneId = null;
      fractalActiveVideoId = null;
      if (fractalCodeBlockPath !== null && currentFocusTileId &&
          getGraphClient() && getGraphClient().isParentCube(fractalGraph, currentFocusTileId, fractalClientOpts())) {
        fractalCodeBlockPath = null;
      }
    } else if (dim === 'videos' || dim === 'audio') {
      fractalCodeBlockPath = null;
      fractalMediaDisplayLimit = 60;
    }
    if (dim === 'sim') {
      fractalActiveDimension = 'sim';
      syncCleanCanvasClasses();
      renderFractalGrid();
      openWorkerSimSurface(currentFocusTileId);
      notifyFractalStateChanged();
      return true;
    }
    fractalActiveDimension = dim;
    syncCleanCanvasClasses();
    renderFractalGrid();
    restoreScrollOffsets(0, 0);
    notifyFractalStateChanged();
    return true;
  }

  function exitFractalDimension() {
    if (!fractalGraph) return false;
    if (fractalMediaLaneId !== null) {
      fractalMediaLaneId = null;
      fractalActiveVideoId = null;
      fractalActiveDimension = 'all';
      return navigateBack().ok || (syncCleanCanvasClasses(), renderFractalGrid(), true);
    }
    if (fractalActiveDimension !== 'all') {
      fractalActiveDimension = 'all';
      fractalActiveVideoId = null;
      syncCleanCanvasClasses();
      renderFractalGrid();
      restoreScrollOffsets(0, 0);
      notifyFractalStateChanged();
      return true;
    }
    if (fractalCodeBlockPath !== null) {
      return navigateBack().ok;
    }
    return false;
  }

  function closeContentCanvas() {
    if (!fractalGraph) return { ok: false, reason: 'fractal_graph_not_loaded' };
    pauseGuidedBrowse();
    var savedScroll = leafReturnScroll;
    var preservedFocus = currentFocusTileId;
    closeLeafSurface({ skipSave: true });
    renderFractalNavChrome();
    syncFractalSelectionHighlight(true);
    if (savedScroll) {
      restoreScrollOffsets(savedScroll.scrollTop, savedScroll.windowScrollY);
    }
    notifyFractalStateChanged();
    return { ok: true, currentFocusTileId: preservedFocus, activeLeafTileId: null };
  }

  function getGraphClient() {
    if (typeof window !== 'undefined' && window.mallTileGraphClient) return window.mallTileGraphClient;
    if (typeof globalThis !== 'undefined' && globalThis.mallTileGraphClient) return globalThis.mallTileGraphClient;
    return null;
  }

  function safeHttpUrl(rawUrl) {
    if (typeof rawUrl !== 'string' || !rawUrl) return null;
    try {
      var u = new URL(rawUrl);
      if ((u.protocol === 'https:' || u.protocol === 'http:') && !u.username && !u.password) {
        return u.href;
      }
    } catch (_e) {
      return null;
    }
    return null;
  }

  function ensureFractalMountHost() {
    if (!tileField) {
      tileField = document.getElementById('mallTileField');
    }
    if (!tileField) return false;
    tileFieldWrapper = tileField.parentElement;
    if (tileFieldWrapper && !tileFieldWrapper.classList.contains('mall-tile-field-wrapper') && tileField.parentNode) {
      if (tileFieldWrapper.tagName !== 'BODY') {
        var wrapper = document.createElement('div');
        wrapper.className = 'mall-tile-field-wrapper';
        tileField.parentNode.insertBefore(wrapper, tileField);
        wrapper.appendChild(tileField);
        tileFieldWrapper = wrapper;
      }
    }
    return true;
  }

  function ensureFractalShellDOM() {
    if (!ensureFractalMountHost()) return false;
    tileField.classList.add('fractal-mode');
    if (tileFieldWrapper && tileFieldWrapper.classList) {
      tileFieldWrapper.classList.add('fractal-field-wrapper');
    }
    syncCleanCanvasClasses();
    syncFractalDesktopBlockNav(true);

    var alreadyMounted = fractalHeaderEl && fractalControlsEl && fractalTileGridEl && fractalWikiTubeBarEl && fractalLeafSurfaceEl && fractalTuckHandleEl &&
      tileField.contains(fractalHeaderEl) && tileField.contains(fractalControlsEl) && tileField.contains(fractalTileGridEl) &&
      tileField.contains(fractalWikiTubeBarEl) && tileField.contains(fractalLeafSurfaceEl) && tileField.contains(fractalTuckHandleEl);

    if (alreadyMounted) return true;

    // Preserve persistent WikiTube bar if already created outside/inside tileField
    var preservedWikiTube = fractalWikiTubeBarEl;
    tileField.innerHTML = '';

    // Compact single-row HPC v26 Top Header (mounted outside #fractalControls, sticky at top of .fractal-clean-canvas)
    fractalHeaderEl = document.createElement('header');
    fractalHeaderEl.id = 'fractalV26Header';
    fractalHeaderEl.className = 'fractal-v26-header fractal-context-strip';
    fractalHeaderEl.setAttribute('data-fractal-v26-header', 'true');
    fractalHeaderEl.setAttribute('data-fractal-context-strip', '');
    fractalHeaderEl.setAttribute('aria-label', 'Fractal workspace header');
    fractalHeaderEl.hidden = !fractalCleanCanvas;
    fractalHeaderEl.innerHTML =
      '<div class="fractal-v26-header-row fractal-context-row">' +
        '<nav class="fractal-live-breadcrumbs" data-fractal-live-breadcrumbs aria-label="Current cube location"></nav>' +
        '<div class="fractal-dimension-bar" data-fractal-dimension-bar role="tablist" aria-label="Tile selection elements"></div>' +
        '<button type="button" class="fractal-exit-dimension-btn" data-fractal-exit-dimension hidden>✕ Exit View</button>' +
      '</div>';

    fractalControlsEl = document.createElement('div');
    fractalControlsEl.id = 'fractalControls';
    fractalControlsEl.className = 'fractal-controls';
    fractalControlsEl.innerHTML =
      '<div class="fractal-dock-sheet" data-fractal-dock-sheet' + (fractalCleanCanvas ? ' hidden' : '') + '>' +
        '<details class="fractal-dock-group" data-dock-group="interface" open>' +
          '<summary>Interface</summary>' +
          '<div class="fractal-interface-canvas-row" data-interface-canvas-row aria-label="Content canvas layout">' +
            '<span class="fractal-guided-label">Canvas:</span>' +
            '<button type="button" class="fractal-guided-chip" data-interface-canvas-mode="floating" aria-pressed="true">Floating</button>' +
            '<button type="button" class="fractal-guided-chip" data-interface-canvas-mode="docked" aria-pressed="false">Docked (WikiTube)</button>' +
            '<button type="button" class="fractal-guided-chip" data-interface-key-gate-toggle aria-pressed="false">Gate: Local Unlocked</button>' +
          '</div>' +
          '<div class="fractal-element-bar" data-fractal-element-bar role="tablist" aria-label="Canonical element modes"></div>' +
          '<div class="fractal-lens-bar" role="tablist" aria-label="Fractal operating lenses"></div>' +
        '</details>' +
        '<details class="fractal-dock-group" data-dock-group="options" open>' +
          '<summary>Options &amp; Guided Browse</summary>' +
          '<div class="fractal-guided-row" data-fractal-guided-bar aria-label="Guided browse controls">' +
            '<button type="button" class="fractal-guided-chip active" data-guided-autoplay-toggle aria-pressed="true">Autoplay: ON</button>' +
            '<button type="button" class="fractal-guided-chip active" data-guided-order="manual" aria-pressed="true">Manual</button>' +
            '<button type="button" class="fractal-guided-chip" data-guided-order="sequential" aria-pressed="false">Auto</button>' +
            '<button type="button" class="fractal-guided-chip" data-guided-order="shuffle" aria-pressed="false">Shuffle</button>' +
            '<span class="fractal-guided-status" data-guided-status role="status" aria-live="polite">Mode: manual</span>' +
          '</div>' +
          '<div class="fractal-nav-row">' +
            '<button type="button" class="fractal-exit-btn" data-fractal-exit aria-label="Return to Mall">← Mall</button>' +
            '<nav class="fractal-breadcrumbs" aria-label="Fractal path"></nav>' +
            '<button type="button" class="fractal-inspect-source-btn" data-fractal-inspect-source hidden>Inspect Source</button>' +
            '<select id="fractalSortSelect" class="fractal-sort-select" data-fractal-sort aria-label="Sort tiles"></select>' +
            '<span class="fractal-counts-badge" data-fractal-counts></span>' +
          '</div>' +
          '<div class="fractal-editorial-bar" data-fractal-editorial-bar hidden></div>' +
        '</details>' +
        '<details class="fractal-snapshot-info" data-fractal-snapshot-info>' +
          '<summary>Local Snapshot Info</summary>' +
          '<p>Read-only local projection (public_mall). Live streams, hosted auth, and HTTP APIs are held outside this offline surface.</p>' +
        '</details>' +
      '</div>' +
      '<div class="fractal-dock-pill" data-fractal-dock-pill role="toolbar" aria-label="Mall floating controls">' +
        '<button type="button" class="fractal-dock-plus" data-fractal-dock-toggle aria-expanded="false" aria-label="Open Mall controls menu">+</button>' +
        '<button type="button" class="fractal-home-btn" data-fractal-home aria-label="Home">Home</button>' +
        '<button type="button" class="fractal-back-btn" data-fractal-back aria-label="Back">← Back</button>' +
        '<form class="fractal-search-row" role="search">' +
          '<input type="search" id="fractalSearchInput" class="fractal-search-input" data-fractal-search-input maxlength="300" placeholder="Search Mall, papers, JHR, ROC, tools..." aria-label="Search fractal tile graph">' +
          '<button type="submit" class="fractal-search-btn" data-fractal-search-submit>Search</button>' +
          '<button type="button" class="fractal-dictate-btn" data-fractal-dictate aria-pressed="false" aria-label="Dictate navigation">🎤</button>' +
          '<span class="fractal-dictation-status" data-fractal-dictation-status role="status" aria-live="polite"></span>' +
        '</form>' +
        '<button type="button" class="fractal-canvas-mode-btn" data-fractal-canvas-mode-toggle hidden aria-pressed="false" aria-label="Toggle stage layout">Float</button>' +
        '<button type="button" class="fractal-guided-toggle-btn" data-fractal-guided-toggle aria-pressed="false" aria-label="Toggle Red Dog guided browse">▶ Guided</button>' +
      '</div>';

    fractalTileGridEl = document.createElement('div');
    fractalTileGridEl.id = 'fractalTileGrid';
    fractalTileGridEl.className = 'fractal-tile-grid';
    fractalTileGridEl.setAttribute('role', 'grid');
    fractalTileGridEl.setAttribute('aria-label', 'Fractal tiles');

    if (preservedWikiTube) {
      fractalWikiTubeBarEl = preservedWikiTube;
    } else {
      fractalWikiTubeBarEl = document.createElement('section');
      fractalWikiTubeBarEl.id = 'fractalWikiTubeBar';
      fractalWikiTubeBarEl.className = 'fractal-wikitube-bar';
      fractalWikiTubeBarEl.setAttribute('aria-label', 'WikiTube continuous playback');
      fractalWikiTubeBarEl.hidden = true;
      fractalWikiTubeBarEl.innerHTML =
        '<div class="fractal-wikitube-meta">' +
          '<span class="fractal-wikitube-eyebrow">WIKITUBE CONTINUOUS</span>' +
          '<strong class="fractal-wikitube-title" data-wikitube-title></strong>' +
          '<span class="fractal-wikitube-segment" data-wikitube-segment></span>' +
        '</div>' +
        '<div class="fractal-wikitube-actions">' +
          '<span class="fractal-wikitube-status" data-wikitube-status role="status" aria-live="polite"></span>' +
          '<button type="button" class="fractal-wikitube-recover" data-wikitube-recover hidden>Play video</button>' +
          '<button type="button" class="fractal-wikitube-next" data-wikitube-next aria-label="Next segment">Next ▶</button>' +
        '</div>';
    }

    fractalLeafSurfaceEl = document.createElement('aside');
    fractalLeafSurfaceEl.id = 'fractalLeafSurface';
    fractalLeafSurfaceEl.className = 'fractal-leaf-surface';
    fractalLeafSurfaceEl.setAttribute('aria-label', 'Tile inspection drawer');
    fractalLeafSurfaceEl.hidden = true;

    fractalTuckHandleEl = document.createElement('button');
    fractalTuckHandleEl.type = 'button';
    fractalTuckHandleEl.setAttribute('type', 'button');
    fractalTuckHandleEl.id = 'fractalTuckHandle';
    fractalTuckHandleEl.className = 'fractal-tuck-handle';
    fractalTuckHandleEl.setAttribute('data-fractal-tuck-handle', '');
    fractalTuckHandleEl.setAttribute('aria-label', 'Restore tucked stage');
    fractalTuckHandleEl.hidden = true;
    fractalTuckHandleEl.innerHTML =
      '<span class="fractal-tuck-pulse" aria-hidden="true"></span>' +
      '<span class="fractal-tuck-title" data-fractal-tuck-title>Stage</span>';

    tileField.appendChild(fractalHeaderEl);
    tileField.appendChild(fractalControlsEl);
    tileField.appendChild(fractalTileGridEl);
    tileField.appendChild(fractalWikiTubeBarEl);
    tileField.appendChild(fractalLeafSurfaceEl);
    tileField.appendChild(fractalTuckHandleEl);

    bindFractalControlsEvents();
    bindFractalGlobalEvents();
    renderWikiTubeBar();
    syncTuckHandle();
    return true;
  }

  function bindFractalGlobalEvents() {
    if (fractalEventsBound) return;
    fractalEventsBound = true;

    document.addEventListener('keydown', function(e) {
      if (!fractalGraph) return;
      var activeEl = document.activeElement;
      var activeTag = activeEl && activeEl.tagName ? activeEl.tagName.toUpperCase() : '';
      var isEditable = activeTag === 'INPUT' || activeTag === 'TEXTAREA' || activeTag === 'SELECT' ||
        !!(activeEl && activeEl.hasAttribute && activeEl.hasAttribute('contenteditable'));

      if (e.altKey && e.key === 'ArrowLeft') {
        e.preventDefault();
        navigateBack();
      } else if (!isEditable && e.key === 'Backspace' && (navigationStack.length > 0 || activeLeafTileId !== null)) {
        e.preventDefault();
        navigateBack();
      } else if (e.key === 'Escape') {
        var activeFlippedInGrid = !!(activeFlippedTile && fractalTileGridEl &&
          (typeof fractalTileGridEl.contains !== 'function' || fractalTileGridEl.contains(activeFlippedTile)));
        if (activeFlippedInGrid) {
          e.stopPropagation();
          setTileFlipped(activeFlippedTile, false);
        } else if (activeLeafTileId !== null) {
          e.stopPropagation();
          if (fractalCleanCanvas && fractalCanvasMode === 'fullscreen') {
            var restoreMode = (fractalCanvasRestoreMode === 'floating' || fractalCanvasRestoreMode === 'docked')
              ? fractalCanvasRestoreMode
              : (getCanvasDeviceProfile() === 'desktop' ? 'floating' : 'docked');
            setCanvasMode(restoreMode, { persist: false });
          } else if (currentFocusTileId === activeLeafTileId && navigationStack.length > 0) {
            navigateBack();
          } else {
            closeLeafSurface();
            renderFractalNavChrome();
            syncFractalSelectionHighlight(true);
            notifyFractalStateChanged();
          }
        } else if (!isEditable && navigationStack.length > 0) {
          e.stopPropagation();
          navigateBack();
        }
      }
    });

    if (typeof window !== 'undefined' && typeof window.addEventListener === 'function') {
      window.addEventListener('resize', function() {
        if (!fractalGraph || !fractalCleanCanvas) return;
        var nextProfile = getCanvasDeviceProfile();
        var saved = readSavedCanvasMode(nextProfile);
        var nextMode = saved || (nextProfile === 'desktop' ? 'floating' : 'docked');
        fractalCanvasRestoreMode = nextMode;
        if (fractalCanvasMode !== 'tucked' && fractalCanvasMode !== 'fullscreen' && nextMode !== fractalCanvasMode) {
          fractalCanvasMode = nextMode;
          if (fractalLeafSurfaceEl) fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
          applyCanvasPositionStyles();
        }
        syncCleanCanvasClasses();
        renderFractalNavChrome();
      });
      window.addEventListener('hashchange', function() {
        if (!fractalGraph || fractalApplyingHash) return;
        var hash = (window.location && window.location.hash) || '';
        if (hash.indexOf('#tile:') === 0) {
          var targetId = decodeURIComponent(hash.slice(6));
          if (targetId && targetId !== currentFocusTileId && fractalTiles[targetId]) {
            explodeTile(targetId);
          }
        }
      });
    }
  }

  function bindFractalControlsEvents() {
    if (fractalHeaderEl && fractalHeaderEl.dataset.bound !== '1') {
      fractalHeaderEl.dataset.bound = '1';
      var exitDimBtn = fractalHeaderEl.querySelector('[data-fractal-exit-dimension]');
      if (exitDimBtn) {
        exitDimBtn.addEventListener('click', function() {
          exitFractalDimension();
        });
      }
    }
    if (fractalTuckHandleEl && fractalTuckHandleEl.dataset.bound !== '1') {
      fractalTuckHandleEl.dataset.bound = '1';
      fractalTuckHandleEl.addEventListener('click', function() {
        untuckContentCanvas();
      });
    }
    if (!fractalControlsEl || fractalControlsEl.dataset.bound === '1') return;
    fractalControlsEl.dataset.bound = '1';

    var exitBtn = fractalControlsEl.querySelector('[data-fractal-exit]');
    if (exitBtn) {
      exitBtn.addEventListener('click', function() {
        if (isGuestResearch()) window.location.assign('/f/classaction');
        else exitFractalMode();
      });
    }

    var backBtn = fractalControlsEl.querySelector('[data-fractal-back]');
    if (backBtn) {
      backBtn.addEventListener('click', function() {
        navigateBack();
      });
    }

    var homeBtn = fractalControlsEl.querySelector('[data-fractal-home]');
    if (homeBtn) {
      homeBtn.addEventListener('click', function() {
        navigateHome();
      });
    }

    var dockToggleBtn = fractalControlsEl.querySelector('[data-fractal-dock-toggle]');
    if (dockToggleBtn) {
      dockToggleBtn.addEventListener('click', function() {
        setDockSheetOpen(!fractalDockSheetOpen);
      });
    }

    var canvasModeBtn = fractalControlsEl.querySelector('[data-fractal-canvas-mode-toggle]');
    if (canvasModeBtn) {
      canvasModeBtn.addEventListener('click', function() {
        if (fractalCanvasMode === 'tucked') {
          untuckContentCanvas();
        } else if (fractalCanvasMode === 'fullscreen') {
          var restoreMode = (fractalCanvasRestoreMode === 'floating' || fractalCanvasRestoreMode === 'docked')
            ? fractalCanvasRestoreMode
            : (getCanvasDeviceProfile() === 'desktop' ? 'floating' : 'docked');
          setCanvasMode(restoreMode, { persist: false });
        } else {
          setCanvasMode(fractalCanvasMode === 'floating' ? 'docked' : 'floating');
        }
      });
    }

    var guidedToggleBtn = fractalControlsEl.querySelector('[data-fractal-guided-toggle]');
    if (guidedToggleBtn) {
      guidedToggleBtn.addEventListener('click', function() {
        if (guidedBrowseState.active) {
          pauseGuidedBrowse();
        } else {
          startGuidedBrowse();
        }
      });
    }

    fractalControlsEl.querySelectorAll('[data-guided-order]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        var order = btn.dataset.guidedOrder;
        setGuidedOrder(order);
        if (order === 'sequential' || order === 'shuffle') {
          startGuidedBrowse({ order: order });
        }
      });
    });

    var autoplayToggleBtn = fractalControlsEl.querySelector('[data-guided-autoplay-toggle]');
    if (autoplayToggleBtn) {
      autoplayToggleBtn.addEventListener('click', function() {
        setGuidedAutoplayEnabled(!guidedAutoplayPref);
      });
    }

    fractalControlsEl.querySelectorAll('[data-interface-canvas-mode]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        setCanvasMode(btn.dataset.interfaceCanvasMode);
      });
    });

    var keyGateToggleBtn = fractalControlsEl.querySelector('[data-interface-key-gate-toggle]');
    if (keyGateToggleBtn) {
      keyGateToggleBtn.addEventListener('click', function() {
        setDeepAccessGateState({ enforced: !fractalDeepGate.enforced, keyProcessed: false });
      });
    }

    var inspectSourceBtn = fractalControlsEl.querySelector('[data-fractal-inspect-source]');
    if (inspectSourceBtn) {
      inspectSourceBtn.addEventListener('click', function() {
        if (!currentFocusTileId || !fractalTiles[currentFocusTileId]) return;
        if (activeLeafTileId === currentFocusTileId) {
          var savedScroll = leafReturnScroll;
          closeLeafSurface({ skipSave: true });
          renderFractalNavChrome();
          syncFractalSelectionHighlight(true);
          if (savedScroll) restoreScrollOffsets(savedScroll.scrollTop, savedScroll.windowScrollY);
          notifyFractalStateChanged();
        } else {
          openLeafSurface(currentFocusTileId);
        }
      });
    }

    var searchForm = fractalControlsEl.querySelector('.fractal-search-row');
    var searchInput = fractalControlsEl.querySelector('[data-fractal-search-input]');
    var dictateBtn = fractalControlsEl.querySelector('[data-fractal-dictate]');
    var statusEl = fractalControlsEl.querySelector('[data-fractal-dictation-status]');
    var sortSelect = fractalControlsEl.querySelector('[data-fractal-sort]');

    if (searchForm && searchInput) {
      searchForm.addEventListener('submit', function(e) {
        e.preventDefault();
        applyVoiceOrTextIntent(searchInput.value || '', 'text');
      });
    }

    if (sortSelect) {
      sortSelect.addEventListener('change', function() {
        setFractalSort(sortSelect.value);
      });
    }

    if (dictateBtn && searchInput) {
      dictateBtn.addEventListener('click', function() {
        var Recognition = (typeof window !== 'undefined') ? (window.SpeechRecognition || window.webkitSpeechRecognition) : null;
        if (!Recognition || typeof Recognition.available !== 'function' || !('processLocally' in Recognition.prototype)) {
          if (statusEl) statusEl.textContent = 'Use the microphone on your keyboard to dictate.';
          return;
        }
        var lang = (typeof navigator !== 'undefined' && navigator.language) || 'en-US';
        dictateBtn.setAttribute('aria-pressed', 'true');
        if (statusEl) statusEl.textContent = 'Starting dictation…';
        Recognition.available({ langs: [lang], processLocally: true }).then(function(availability) {
          if (availability !== 'available') {
            dictateBtn.setAttribute('aria-pressed', 'false');
            if (statusEl) statusEl.textContent = 'Use the microphone on your keyboard to dictate.';
            return;
          }
          var recognition = new Recognition();
          recognition.lang = lang;
          recognition.processLocally = true;
          recognition.onstart = function() {
            if (statusEl) statusEl.textContent = 'Listening for navigation…';
          };
          recognition.onresult = function(ev) {
            var transcript = ev && ev.results && ev.results[0] && ev.results[0][0] && ev.results[0][0].transcript
              ? String(ev.results[0][0].transcript).trim() : '';
            if (!transcript) return;
            searchInput.value = transcript;
            if (statusEl) statusEl.textContent = 'Voice intent: ' + transcript;
            applyVoiceOrTextIntent(transcript, 'voice');
          };
          recognition.onerror = function() {
            dictateBtn.setAttribute('aria-pressed', 'false');
            if (statusEl) statusEl.textContent = 'Use the microphone on your keyboard to dictate.';
          };
          recognition.onend = function() {
            dictateBtn.setAttribute('aria-pressed', 'false');
          };
          recognition.start();
        }).catch(function() {
          dictateBtn.setAttribute('aria-pressed', 'false');
          if (statusEl) statusEl.textContent = 'Use the microphone on your keyboard to dictate.';
        });
      });
    }

    if (fractalWikiTubeBarEl && fractalWikiTubeBarEl.dataset.bound !== '1') {
      fractalWikiTubeBarEl.dataset.bound = '1';
      var recoverBtn = fractalWikiTubeBarEl.querySelector('[data-wikitube-recover]');
      var nextBtn = fractalWikiTubeBarEl.querySelector('[data-wikitube-next]');
      if (recoverBtn) {
        recoverBtn.addEventListener('click', function() {
          recoverWikiTubePlayback();
        });
      }
      if (nextBtn) {
        nextBtn.addEventListener('click', function() {
          advanceWikiTubeSegment(true);
        });
      }
    }
  }

  function renderFractalLensBar() {
    if (!fractalControlsEl) return;
    var client = getGraphClient();
    var lensBar = fractalControlsEl.querySelector('.fractal-lens-bar');
    if (!lensBar || !client) return;

    var html = client.OPERATING_LENSES.map(function(lensId) {
      var label = client.LENS_LABELS[lensId] || lensId;
      var active = currentFractalLens === lensId;
      return '<button type="button" role="tab" class="fractal-lens-chip' + (active ? ' active' : '') +
        '" data-fractal-lens="' + escapeAttr(lensId) + '" aria-selected="' + (active ? 'true' : 'false') + '">' +
        escapeHtml(label) + '</button>';
    }).join('');
    lensBar.innerHTML = html;
    lensBar.querySelectorAll('[data-fractal-lens]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        setFractalLens(btn.dataset.fractalLens);
      });
    });

    var sortSelect = fractalControlsEl.querySelector('[data-fractal-sort]');
    if (sortSelect) {
      var sortOptions = [
        { value: 'default', label: 'Order: Default' },
        { value: 'published_desc', label: 'Published (Newest)' },
        { value: 'published_asc', label: 'Published (Oldest)' },
        { value: 'title_asc', label: 'Title (A-Z)' }
      ];
      if (fractalSessionScope === '012_architect') {
        sortOptions.push({ value: 'scheduled_asc', label: 'Scheduled (Next Release)' });
      }
      sortSelect.innerHTML = sortOptions.map(function(opt) {
        var sel = currentFractalSort === opt.value ? ' selected' : '';
        return '<option value="' + escapeAttr(opt.value) + '"' + sel + '>' + escapeHtml(opt.label) + '</option>';
      }).join('');
      sortSelect.value = currentFractalSort;
    }

    var editorialBar = fractalControlsEl.querySelector('[data-fractal-editorial-bar]');
    if (editorialBar) {
      if (fractalSessionScope === '012_architect') {
        editorialBar.hidden = false;
        editorialBar.innerHTML = ['all', 'published', 'scheduled', 'draft', 'planned'].map(function(stage) {
          var active = currentFractalEditorialFilter === stage;
          return '<button type="button" class="fractal-editorial-chip' + (active ? ' active' : '') +
            '" data-editorial-filter="' + escapeAttr(stage) + '">' + escapeHtml(stage) + '</button>';
        }).join('');
        editorialBar.querySelectorAll('[data-editorial-filter]').forEach(function(btn) {
          btn.addEventListener('click', function() {
            setFractalEditorialFilter(btn.dataset.editorialFilter);
          });
        });
      } else {
        editorialBar.hidden = true;
        editorialBar.innerHTML = '';
      }
    }
  }

  function renderFractalElementBar() {
    if (tileField) {
      tileField.setAttribute('data-element-mode', currentFractalElementMode);
    }
    if (fractalTileGridEl) {
      fractalTileGridEl.setAttribute('data-element-mode', currentFractalElementMode);
    }
    if (!fractalControlsEl) return;
    var client = getGraphClient();
    var elementBar = fractalControlsEl.querySelector('[data-fractal-element-bar]');
    if (!elementBar) return;
    var modes = (client && Array.isArray(client.ELEMENT_MODES)) ? client.ELEMENT_MODES : ELEMENT_MODES;
    var labels = (client && client.ELEMENT_MODE_LABELS) ? client.ELEMENT_MODE_LABELS : ELEMENT_MODE_LABELS;

    elementBar.innerHTML = modes.map(function(modeId) {
      var label = labels[modeId] || modeId;
      var active = currentFractalElementMode === modeId;
      return '<button type="button" role="tab" class="fractal-element-chip' + (active ? ' active' : '') +
        '" data-element-mode="' + escapeAttr(modeId) + '" aria-selected="' + (active ? 'true' : 'false') + '">' +
        escapeHtml(label) + '</button>';
    }).join('');
    elementBar.querySelectorAll('[data-element-mode]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        setFractalElementMode(btn.dataset.elementMode);
      });
    });
  }

  function renderFractalNavChrome() {
    if (!fractalControlsEl) return;
    var backBtn = fractalControlsEl.querySelector('[data-fractal-back]');
    if (backBtn) {
      backBtn.disabled = navigationStack.length === 0 && activeLeafTileId === null;
    }

    var homeBtn = fractalControlsEl.querySelector('[data-fractal-home]');
    if (homeBtn) {
      homeBtn.disabled = currentFocusTileId === fractalRootTileId && activeLeafTileId === null && !currentFractalQuery &&
        fractalCodeBlockPath === null && fractalActiveDimension === 'all';
    }

    var keyGateBtn = fractalControlsEl.querySelector('[data-interface-key-gate-toggle]');
    if (keyGateBtn) {
      keyGateBtn.textContent = fractalDeepGate.enforced
        ? (fractalDeepGate.keyProcessed ? 'Gate: Key Verified' : 'Gate: Key Required')
        : 'Gate: Local Unlocked';
      keyGateBtn.setAttribute('aria-pressed', fractalDeepGate.enforced ? 'true' : 'false');
      keyGateBtn.classList.toggle('active', !!fractalDeepGate.enforced);
    }

    var contextStrip = fractalHeaderEl || fractalControlsEl.querySelector('[data-fractal-context-strip]');
    if (contextStrip) {
      contextStrip.hidden = !fractalCleanCanvas;
    }

    var exitDimBtn = contextStrip ? contextStrip.querySelector('[data-fractal-exit-dimension]') : null;
    if (exitDimBtn) {
      var showExitDim = !!(fractalCleanCanvas && (fractalActiveDimension !== 'all' || fractalCodeBlockPath !== null));
      exitDimBtn.hidden = !showExitDim;
      exitDimBtn.textContent = fractalActiveDimension !== 'all'
        ? ('✕ Exit ' + (FRACTAL_DIMENSION_LABELS[fractalActiveDimension] || fractalActiveDimension))
        : '← Exit Code Blocks';
    }

    var dimBar = contextStrip ? contextStrip.querySelector('[data-fractal-dimension-bar]') : null;
    if (dimBar && fractalCleanCanvas) {
      var dimensions = isGuestResearch() ? ['all', 'videos'] : FRACTAL_DIMENSIONS;
      dimBar.innerHTML = dimensions.map(function(dimId) {
        var active = fractalActiveDimension === dimId || (dimId === 'code' && fractalCodeBlockPath !== null && fractalActiveDimension === 'all');
        var label = FRACTAL_DIMENSION_LABELS[dimId] || dimId;
        if (isGuestResearch() && dimId === 'all') label = 'Documents';
        if (dimId === 'videos' && !isClassActionTile(currentFocusTileId) && fractalAllVideos.length > 0) {
          var vTarget = fractalMediaLaneId || currentFocusTileId;
          var vList = getVideosForTile(vTarget);
          var vCount = isClassActionTile(vTarget) ? vList.length : (vList.length || fractalAllVideos.length);
          label = 'Videos (' + vCount + ')';
        } else if (dimId === 'code' && fractalCodeBlockPath === null && tileHasEnterableCodeBlocks(currentFocusTileId)) {
          var sfCur = getSourceFilesForTile(currentFocusTileId);
          if (sfCur && sfCur.fileCount > 0) label = 'Code (' + sfCur.fileCount + ')';
        }
        return '<button type="button" role="tab" class="fractal-dim-chip' + (active ? ' active' : '') +
          '" data-fractal-dimension="' + escapeAttr(dimId) + '" aria-selected="' + (active ? 'true' : 'false') + '">' +
          escapeHtml(label) + '</button>';
      }).join('');
      dimBar.querySelectorAll('[data-fractal-dimension]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          setFractalDimension(btn.dataset.fractalDimension);
        });
      });
    }

    var canvasModeBtn = fractalControlsEl.querySelector('[data-fractal-canvas-mode-toggle]');
    if (canvasModeBtn) {
      var showCanvasBtn = !!(fractalCleanCanvas && activeLeafTileId !== null);
      canvasModeBtn.hidden = !showCanvasBtn;
      if (fractalCanvasMode === 'tucked') {
        canvasModeBtn.textContent = 'Untuck';
        canvasModeBtn.setAttribute('aria-pressed', 'true');
      } else if (fractalCanvasMode === 'fullscreen') {
        canvasModeBtn.textContent = 'Restore';
        canvasModeBtn.setAttribute('aria-pressed', 'true');
      } else {
        canvasModeBtn.textContent = fractalCanvasMode === 'floating' ? 'Dock' : 'Float';
        canvasModeBtn.setAttribute('aria-pressed', fractalCanvasMode === 'floating' ? 'true' : 'false');
      }
    }

    syncTuckHandle();
    renderGuidedControls();

    var bcTargets = [fractalControlsEl.querySelector('.fractal-breadcrumbs'), contextStrip ? contextStrip.querySelector('[data-fractal-live-breadcrumbs]') : null];
    for (var bci = 0; bci < bcTargets.length; bci++) {
      var bc = bcTargets[bci];
      if (!bc) continue;
      var trail = navigationStack.map(function(frame, idx) {
        var t = fractalTiles[frame.tileId];
        var label = (t && t.display_name) || frame.tileId;
        if (frame.codeBlockPath) {
          label += ' / ' + frame.codeBlockPath.replace(/\/$/, '');
        }
        return '<button type="button" class="fractal-breadcrumb-btn" data-breadcrumb-index="' + idx + '">' +
          escapeHtml(label) + '</button>';
      });
      var currentTile = fractalTiles[currentFocusTileId];
      var curLabel = (currentTile && currentTile.display_name) || currentFocusTileId;
      if (fractalCodeBlockPath !== null) {
        curLabel += fractalCodeBlockPath ? (' / ' + fractalCodeBlockPath.replace(/\/$/, '')) : ' (Code Blocks)';
      }
      trail.push('<span class="fractal-breadcrumb-current" aria-current="page">' + escapeHtml(curLabel) + '</span>');
      bc.innerHTML = trail.join('<span class="fractal-breadcrumb-sep" aria-hidden="true"> › </span>');
      bc.querySelectorAll('[data-breadcrumb-index]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          var idx = Number(btn.dataset.breadcrumbIndex);
          if (Number.isInteger(idx) && idx >= 0 && idx < navigationStack.length) {
            var targetFrame = navigationStack[idx];
            navigationStack = navigationStack.slice(0, idx);
            restoreNavigationFrame(targetFrame);
          }
        });
      });
    }

    var inspectBtn = fractalControlsEl.querySelector('[data-fractal-inspect-source]');
    if (inspectBtn) {
      var canInspectCurrent = !!(currentFocusTileId && currentFocusTileId !== fractalRootTileId && tileHasInspectableSource(currentFocusTileId));
      inspectBtn.hidden = !canInspectCurrent;
      if (canInspectCurrent) {
        var curSf = getSourceFilesForTile(currentFocusTileId);
        var isDrawerOpenForCurrent = activeLeafTileId === currentFocusTileId;
        inspectBtn.textContent = isDrawerOpenForCurrent
          ? 'Hide Source'
          : (curSf && curSf.fileCount > 0 ? ('Inspect Source (' + curSf.fileCount + ')') : 'Inspect Source');
        inspectBtn.setAttribute('aria-expanded', isDrawerOpenForCurrent ? 'true' : 'false');
      }
    }

    var countsBadge = fractalControlsEl.querySelector('[data-fractal-counts]');
    if (countsBadge) {
      var total = fractalCounts ? fractalCounts.total_tiles : Object.keys(fractalTiles).length;
      countsBadge.textContent = total + ' tiles · ' + currentFractalLens;
    }
  }

  function tileMatchesEditorialFilter(tile, filter) {
    if (!filter || filter === 'all') return true;
    var stage = (tile && tile.metadata && tile.metadata.editorial_stage) || '';
    var deliv = (tile && tile.metadata && tile.metadata.delivery_state) || '';
    var state = (tile && tile.lifecycle && tile.lifecycle.state) || '';
    if (filter === 'published') {
      return stage === 'APPROVED' || stage === 'REPO_TRACKED' || stage.indexOf('PUBLISHED') === 0 || deliv === 'VERIFIED_LIVE';
    }
    if (filter === 'scheduled') {
      return stage === 'SCHEDULED_VERIFIED' || !!(tile.metadata && tile.metadata.scheduled_release_at);
    }
    if (filter === 'draft') {
      return stage === 'DRAFT' || stage === 'DRAFTED' || stage === 'HISTORICAL_CORPUS_BASELINE' || deliv === 'METADATA_ONLY_PRIVATE';
    }
    if (filter === 'planned') {
      return stage === 'PLANNED_SOCKET' || state === 'BLUE';
    }
    return true;
  }

  function collectLensEntryEntries(lens) {
    var client = getGraphClient();
    var allIds = Object.keys(fractalTiles);
    var out = [];
    var seen = Object.create(null);

    // Prefer root children that match lens, plus top-level entry points for the lens
    var rootChildren = client.getChildTileIds(fractalGraph, fractalRootTileId, fractalClientOpts());
    for (var i = 0; i < rootChildren.length; i++) {
      var rid = rootChildren[i];
      if (client.tileMatchesLens(fractalTiles[rid], lens)) {
        seen[rid] = true;
        out.push({ tileId: rid, isCrossLink: false });
      }
    }
    // Add high-signal lens tiles (e.g. AutoPost under MODE_3, Simulator under MODE_1, playlists under MODE_5)
    for (var j = 0; j < allIds.length; j++) {
      var tid = allIds[j];
      if (tid === fractalRootTileId || seen[tid]) continue;
      var t = fractalTiles[tid];
      if (!fractalAllowArchitect && !client.isPublicTile(t)) continue;
      if (client.tileMatchesLens(t, lens)) {
        var parentIsAlsoInOut = t.parent_tile_id && seen[t.parent_tile_id];
        if (!parentIsAlsoInOut && (t.tile_kind === 'licensable_engine' || t.tile_kind === 'socket_slot' ||
            tid === 'tile:sys:simulator' || tid === 'tile:mod:foundups.pfmall' ||
            tid === 'tile:space:hpc.schumerout' || tid === 'tile:stream:wikitube_featured' || tid === 'tile:stream:wikitube_hpc_schumer')) {
          seen[tid] = true;
          out.push({ tileId: tid, isCrossLink: false });
        }
      }
    }
    return out;
  }

  function computeVisibleFractalEntries() {
    var client = getGraphClient();
    if (!fractalGraph || !client) return [];

    var entries = [];
    var seen = Object.create(null);

    if (currentFractalQuery) {
      if (fractalSessionScope === 'public_mall') {
        var hits = client.publicSearch(fractalGraph, currentFractalQuery, {
          lens: currentFractalLens === 'ALL' ? null : currentFractalLens
        });
        for (var h = 0; h < hits.length; h++) {
          entries.push({ tileId: hits[h].tile_id, isCrossLink: false });
        }
      } else {
        var qLower = currentFractalQuery.toLowerCase();
        Object.keys(fractalTiles).forEach(function(tid) {
          var t = fractalTiles[tid];
          if (!client.tileMatchesLens(t, currentFractalLens)) return;
          var hay = [tid, t.display_name, (t.search_keywords || []).join(' '), (t.author_aliases || []).join(' ')].join(' ').toLowerCase();
          if (hay.indexOf(qLower) !== -1) entries.push({ tileId: tid, isCrossLink: false });
        });
      }
    } else if (currentFractalLens !== 'ALL' && currentFocusTileId === fractalRootTileId) {
      entries = collectLensEntryEntries(currentFractalLens);
    } else {
      var cOpts = fractalClientOpts();
      var childIds = client.getChildTileIds(fractalGraph, currentFocusTileId, cOpts);
      for (var c = 0; c < childIds.length; c++) {
        seen[childIds[c]] = true;
        entries.push({ tileId: childIds[c], isCrossLink: false });
      }
      var crossIds = client.getCrossLinkTileIds(fractalGraph, currentFocusTileId, cOpts);
      for (var x = 0; x < crossIds.length; x++) {
        if (!seen[crossIds[x]]) {
          seen[crossIds[x]] = true;
          entries.push({ tileId: crossIds[x], isCrossLink: true });
        }
      }
      var curFocusObj = fractalTiles[currentFocusTileId];
      var caseActionIds = (curFocusObj && curFocusObj.metadata && Array.isArray(curFocusObj.metadata.case_actions))
        ? curFocusObj.metadata.case_actions
        : ((curFocusObj && curFocusObj.dag_edges && Array.isArray(curFocusObj.dag_edges.calls)) ? curFocusObj.dag_edges.calls : []);
      for (var ai = 0; ai < caseActionIds.length; ai++) {
        var actId = caseActionIds[ai];
        if (actId && fractalTiles[actId] && !seen[actId]) {
          seen[actId] = true;
          entries.push({ tileId: actId, isCrossLink: false });
        }
      }
      if (entries.length === 0 && fractalTiles[currentFocusTileId]) {
        entries.push({ tileId: currentFocusTileId, isCrossLink: false });
      }
    }

    if (fractalSessionScope === '012_architect' && currentFractalEditorialFilter !== 'all') {
      entries = entries.filter(function(entry) {
        return tileMatchesEditorialFilter(fractalTiles[entry.tileId], currentFractalEditorialFilter);
      });
    }

    if (fractalCleanCanvas && fractalActiveDimension !== 'all' && fractalCodeBlockPath === null) {
      entries = entries.filter(function(entry) {
        return tileMatchesDimension(fractalTiles[entry.tileId], fractalActiveDimension);
      });
    }

    // Apply sort preserving isCrossLink flag
    var crossFlagById = Object.create(null);
    var tileObjs = [];
    for (var i = 0; i < entries.length; i++) {
      var e = entries[i];
      crossFlagById[e.tileId] = !!e.isCrossLink;
      if (fractalTiles[e.tileId]) tileObjs.push(fractalTiles[e.tileId]);
    }
    var sorted = client.sortFractalTiles(tileObjs, currentFractalSort, {
      allowArchitect: fractalAllowArchitect,
      scope: fractalSessionScope
    });
    return sorted.map(function(t) {
      return { tileId: t.tile_id, tile: t, isCrossLink: !!crossFlagById[t.tile_id] };
    });
  }

  function renderSkeletonMarkup(caption) {
    return '<div class="mall-tile-field-loading" role="status" aria-label="' + escapeAttr(caption || 'Loading tiles') + '">' +
      '<div class="mall-skeleton-grid" aria-hidden="true">' +
        '<div class="mall-tile-skeleton"></div>' +
        '<div class="mall-tile-skeleton"></div>' +
        '<div class="mall-tile-skeleton"></div>' +
        '<div class="mall-tile-skeleton"></div>' +
        '<div class="mall-tile-skeleton"></div>' +
        '<div class="mall-tile-skeleton"></div>' +
      '</div>' +
      '<span class="mall-skeleton-caption">' + escapeHtml(caption || 'Loading tiles...') + '</span>' +
    '</div>';
  }

  function renderFractalCardBack(tile, tid, cardIdx, info) {
    var name = tile.display_name || tid;
    var state = info.state || 'GRAY';
    var stateLabel = info.stateLabel || state;
    var meta = tile.metadata || {};
    var rv = (meta.registry_verification && typeof meta.registry_verification === 'object') ? meta.registry_verification : null;
    var be = (meta.benchmark_evidence && typeof meta.benchmark_evidence === 'object') ? meta.benchmark_evidence : null;
    var srcInfo = (meta.source_inspection && typeof meta.source_inspection === 'object') ? meta.source_inspection : null;
    var pitchText = (rv && rv.purpose) || meta.summary || (be && be.summary) || meta.description ||
      (info.englishTitle && info.englishTitle !== name ? info.englishTitle : '') || 'Explore module structure and provenance.';
    var sf = getSourceFilesForTile(tid);
    var repoPath = (srcInfo && srcInfo.repo_path) || (tile.action_target && tile.action_target.repo_path) || '';
    var outcomeParts = [state + ' ' + stateLabel];
    if (rv && rv.functionality_state) outcomeParts.push(rv.functionality_state);
    if (rv && rv.integration_state) outcomeParts.push(rv.integration_state);
    if (info.statusBadgeText) outcomeParts.push(info.statusBadgeText);
    var solutionParts = [];
    if (repoPath) solutionParts.push(repoPath);
    if (sf && sf.fileCount > 0) solutionParts.push(sf.fileCount + ' mapped files');
    else if (info.isContainer) solutionParts.push(info.childrenCount + ' child tiles');
    var painText = (be && be.missing_capability_reason) ||
      (tile.evidence_status === 'claim_requires_independent_evidence' ? 'Independent evidence required' : '') ||
      ((Array.isArray(meta.open_sockets) && meta.open_sockets.length) ? (meta.open_sockets.length + ' open sockets') : '');
    var ospRows =
      '<div class="mall-tile-osp-row"><span class="mall-tile-osp-kicker osp-outcome">Outcome</span><p>' + escapeHtml(outcomeParts.join(' \u00b7 ')) + '</p></div>' +
      (solutionParts.length ? '<div class="mall-tile-osp-row"><span class="mall-tile-osp-kicker osp-solution">Solution</span><p>' + escapeHtml(solutionParts.join(' \u00b7 ')) + '</p></div>' : '') +
      (painText ? '<div class="mall-tile-osp-row"><span class="mall-tile-osp-kicker osp-pain">Pain</span><p>' + escapeHtml(painText) + '</p></div>' : '');
    var primaryUrl = safeHttpUrl(tile.action_target && tile.action_target.primary_url);
    var openChildrenBtn = (info.isContainer || info.isStepExplodable)
      ? '<button type="button" class="mall-card-public-launch fractal-card-open-children" data-fractal-open-children="' + escapeAttr(tid) + '">Open ' +
          escapeHtml(String(info.isContainer ? info.childrenCount + ' items' : info.crossCount + ' links')) + ' \u2198</button>'
      : '';
    var inspectStageBtn = '<button type="button" class="mall-card-enter fractal-card-inspect-stage" data-fractal-inspect-stage="' + escapeAttr(tid) + '">' +
      escapeHtml(tileHasInspectableSource(tid) ? 'Inspect Source & Files \u2922' : 'Open Details \u2922') + '</button>';
    var externalBtn = primaryUrl
      ? '<a class="mall-card-public-launch" href="' + escapeAttr(primaryUrl) + '" target="_blank" rel="noopener noreferrer">Open verified target \u2197</a>'
      : '';

    return '<section class="mall-card-back fractal-card-back" id="fractal-card-about-' + cardIdx + '" role="group" aria-label="' +
      escapeAttr('About ' + name) + '" hidden inert>' +
      '<div class="mall-card-back-bar">' +
        '<button type="button" class="mall-card-flip-back">Back to tile</button>' +
        '<button type="button" class="mall-card-expand-detail fractal-card-expand" data-fractal-expand-detail="' + escapeAttr(tid) + '" aria-label="' +
          escapeAttr('Expand ' + name + ' full details') + '" title="Expand details & source (or pinch out)">\u2922</button>' +
      '</div>' +
      '<h3>' + escapeHtml(name) + '</h3>' +
      '<p class="mall-card-kind">' + escapeHtml((tile.tile_kind || 'tile') + ' \u00b7 ' + state + ' ' + stateLabel) + '</p>' +
      '<p class="mall-card-pitch">' + escapeHtml(pitchText) + '</p>' +
      ospRows +
      openChildrenBtn +
      externalBtn +
      inspectStageBtn +
    '</section>';
  }

  function renderFractalCodeBlockGrid() {
    var blocks = getCodeBlocksForTile(currentFocusTileId, fractalCodeBlockPath || '');
    var itemsHtml = [];
    for (var fi = 0; fi < blocks.folders.length; fi++) {
      var fld = blocks.folders[fi];
      itemsHtml.push(
        '<article class="mall-tile non-video thumb-loaded fractal-tile fractal-code-block-tile is-parent" ' +
          'data-code-block-kind="folder" data-code-block-subpath="' + escapeAttr(fld.subPath) + '" tabindex="0" role="gridcell" ' +
          'aria-label="' + escapeAttr('Folder ' + fld.name + ' (' + fld.fileCount + ' files)') + '">' +
          '<div class="mall-card-front">' +
            '<div class="mall-tile-inner">' +
              '<span class="fractal-code-block-kicker">MODULE BLOCK · ' + fld.fileCount + ' FILES</span>' +
              '<p class="mall-tile-name fractal-tile-title">📁 ' + escapeHtml(fld.name + '/') + '</p>' +
              '<p class="fractal-card-excerpt">' + escapeHtml(fld.sampleFiles.join(' · ')) + '</p>' +
            '</div>' +
            '<span class="fractal-tile-arrow" aria-hidden="true">↘</span>' +
          '</div>' +
        '</article>'
      );
    }
    for (var bi = 0; bi < blocks.files.length; bi++) {
      var fl = blocks.files[bi];
      var isSel = selectedSourceFilePath === fl.fullPath;
      itemsHtml.push(
        '<article class="mall-tile non-video thumb-loaded fractal-tile fractal-code-block-tile is-leaf' + (isSel ? ' is-selected' : '') + '" ' +
          'data-code-block-kind="file" data-code-block-path="' + escapeAttr(fl.fullPath) + '" tabindex="0" role="gridcell" ' +
          'aria-selected="' + (isSel ? 'true' : 'false') + '" aria-label="' + escapeAttr('Source file ' + fl.name) + '">' +
          '<div class="mall-card-front">' +
            '<div class="mall-tile-inner">' +
              '<span class="fractal-code-block-kicker">' + escapeHtml(fl.ext.toUpperCase() + (fl.hasEmbeddedBlob ? ' · INLINE BLOB' : ' · PINNED')) + '</span>' +
              '<p class="mall-tile-name fractal-tile-title">' + escapeHtml(fl.name) + '</p>' +
              '<p class="fractal-card-excerpt">' + escapeHtml(fl.relativePath) + '</p>' +
            '</div>' +
            '<span class="fractal-tile-arrow" aria-hidden="true">↗</span>' +
          '</div>' +
        '</article>'
      );
    }
    if (!itemsHtml.length) {
      fractalTileGridEl.innerHTML = '<div class="fractal-empty-state" role="status">No module files mapped at this path.</div>';
      return;
    }
    fractalTileGridEl.innerHTML = itemsHtml.join('');
    fractalTileGridEl.querySelectorAll('[data-code-block-kind]').forEach(function(card) {
      var run = function() {
        var kind = card.dataset.codeBlockKind;
        if (kind === 'folder') {
          enterCodeBlockView(currentFocusTileId, card.dataset.codeBlockSubpath || '');
        } else if (kind === 'file') {
          openCodeFileSurface(currentFocusTileId, card.dataset.codeBlockPath || '');
        }
      };
      card.addEventListener('click', run);
      card.addEventListener('keydown', function(ev) {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); run(); }
      });
    });
  }

  function renderFractalMediaWallGrid() {
    var scopeTileId = fractalMediaLaneId || currentFocusTileId;
    var isCaScope = isClassActionTile(scopeTileId);
    var liveReader = Boolean(window.classActionResearch);
    var listing = isCaScope && liveReader && classActionGuestConsent
      ? loadClassActionListing(resolveClassActionScope(scopeTileId), false) : null;
    var list = getActiveMediaList();
    if (!list.length) {
      if (isCaScope) {
        var caScope = resolveClassActionScope(scopeTileId);
        fractalTileGridEl.innerHTML =
          '<div class="fractal-empty-state fractal-ca-empty-state" data-ca-video-state="' +
            (liveReader ? listing?.state || 'consent' : 'ready') + '" role="status">' +
            (!liveReader || listing?.state === 'ready'
              ? '<p data-ca-video-empty="true">No reviewed reactions yet for ' + escapeHtml(caScope.docId || caScope.caseId || 'this ClassAction scope') + '.</p>'
              : listing?.state === 'loading' ? '<p>Loading reviewed reactions…</p>'
              : listing?.state === 'unavailable' ? '<p>Reviewed videos are unavailable right now.</p><button type="button" data-ca-load>Try again</button>'
              : '<button type="button" data-ca-load>Show reviewed reactions</button>') +
            '<p class="fractal-ca-reshare-note">' + escapeHtml(YOUTUBE_UNLISTED_NOTICE) + '</p>' +
            '<div class="fractal-ca-empty-actions">' +
              classActionReactLink(caScope) +
              '<button type="button" class="fractal-crosslink-pill" data-ca-read-source-empty="true">Read source</button>' +
              '<button type="button" class="fractal-crosslink-pill" data-ca-video-back="true">&larr; Back</button>' +
            '</div>' +
          '</div>';
        fractalTileGridEl.querySelector('[data-ca-load]')?.addEventListener('click', function() {
          classActionGuestConsent = true;
          classActionListing = null;
          renderFractalMediaWallGrid();
        });
        var readEmptyBtn = fractalTileGridEl.querySelector('[data-ca-read-source-empty]');
        bindClassActionReact(fractalTileGridEl, caScope);
        if (readEmptyBtn) {
          readEmptyBtn.addEventListener('click', function() {
            openClassActionSourceFromReaction(caScope);
          });
        }
        var backEmptyBtn = fractalTileGridEl.querySelector('[data-ca-video-back]');
        if (backEmptyBtn) {
          backEmptyBtn.addEventListener('click', function() {
            navigateBack();
          });
        }
        return;
      }
      fractalTileGridEl.innerHTML = '<div class="fractal-empty-state" role="status">No ' + escapeHtml(fractalActiveDimension) + ' items in this cube yet.</div>';
      return;
    }
    var visible = list.slice(0, fractalMediaDisplayLimit);
    var html = visible.map(function(vid) {
      var dur = formatDurationLabel(vid.duration_seconds);
      var isSel = fractalActiveVideoId === vid.video_id;
      return '<article class="mall-tile thumb-loaded fractal-tile fractal-media-card-tile is-leaf' + (isSel ? ' is-selected' : '') + '" ' +
        'data-media-video-id="' + escapeAttr(vid.video_id) + '" data-media-lane="' + escapeAttr(vid.lane_id) + '" ' +
        'style="background-image: linear-gradient(180deg, rgba(10,8,20,0.12) 0%, rgba(10,8,20,0.88) 72%), url(\'' + escapeAttr(vid.thumbnail_url) + '\'); background-size: cover; background-position: center;" ' +
        'tabindex="0" role="gridcell" aria-selected="' + (isSel ? 'true' : 'false') + '" aria-label="' + escapeAttr(vid.title) + '">' +
        '<div class="mall-card-front fractal-media-card-front">' +
          '<div class="mall-tile-inner">' +
            '<span class="fractal-media-lane-pill">' + escapeHtml(vid.lane_title + (dur ? ' · ' + dur : '')) + '</span>' +
            '<p class="mall-tile-name fractal-tile-title">' + escapeHtml(vid.title) + '</p>' +
          '</div>' +
          '<span class="fractal-tile-arrow" aria-hidden="true">▶</span>' +
        '</div>' +
      '</article>';
    }).join('');
    if (list.length > visible.length || (listing && listing.total > classActionReactionsList.length)) {
      html += '<button type="button" class="fractal-load-more-media" data-load-more-media="true"' +
        (listing?.state === 'loading' ? ' disabled' : '') + '>' +
        (listing?.state === 'unavailable' ? 'Retry loading more videos' : 'Load more videos') + '</button>';
    }
    fractalTileGridEl.innerHTML = html;
    fractalTileGridEl.querySelectorAll('[data-media-video-id]').forEach(function(card) {
      var run = function() { openVideoCardSurface(card.dataset.mediaVideoId); };
      card.addEventListener('click', run);
      card.addEventListener('keydown', function(ev) {
        if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); run(); }
      });
    });
    var moreBtn = fractalTileGridEl.querySelector('[data-load-more-media]');
    if (moreBtn) {
      moreBtn.addEventListener('click', function() {
        fractalMediaDisplayLimit += 60;
        if (listing && listing.total > classActionReactionsList.length) loadClassActionListing(resolveClassActionScope(scopeTileId), true);
        renderFractalMediaWallGrid();
      });
    }
  }

  function renderFractalGrid() {
    if (!ensureFractalShellDOM() || !fractalGraph) return;
    parkFractalLeafSurface();
    activeFlippedTile = null;
    var client = getGraphClient();
    renderFractalLensBar();
    renderFractalElementBar();
    renderFractalNavChrome();

    if (fractalCleanCanvas && fractalCodeBlockPath !== null) {
      renderFractalCodeBlockGrid();
      return;
    }
    if (fractalCleanCanvas && (fractalMediaLaneId !== null || (fractalActiveDimension === 'videos' && isClassActionTile(currentFocusTileId)) || ((fractalActiveDimension === 'videos' || fractalActiveDimension === 'audio') && fractalAllVideos.length > 0))) {
      renderFractalMediaWallGrid();
      return;
    }

    var entries = computeVisibleFractalEntries();
    if (!entries.length) {
      fractalTileGridEl.innerHTML = '<div class="fractal-empty-state" role="status">No tiles match this view.</div>';
      return;
    }

    var cOpts = fractalClientOpts();
    var cardsHtml = entries.map(function(entry, cardIdx) {
      var tile = entry.tile;
      var tid = entry.tileId;
      var state = (tile.lifecycle && tile.lifecycle.state) || 'GRAY';
      var stateLabel = (tile.lifecycle && tile.lifecycle.state_label) || state;
      var stateSlug = state.toLowerCase();
      var childrenCount = client.getChildTileIds(fractalGraph, tid, cOpts).length;
      var crossCount = client.getCrossLinkTileIds(fractalGraph, tid, cOpts).length;
      var isContainer = childrenCount > 0;
      var isStepExplodable = !isContainer && crossCount > 0 && !!(tile.metadata && tile.metadata.step_explodable === true);
      var isPlaylist = tile.domain_override_manifest && tile.domain_override_manifest.override_type === 'wikitube_playlist';
      var requiresEvidence = tile.evidence_status === 'claim_requires_independent_evidence';
      var englishTitle = tile.metadata && tile.metadata.english_title;
      var pubDate = tile.metadata && (tile.metadata.published_date || '');
      var foundupKind = (client && typeof client.deriveFoundupKind === 'function')
        ? client.deriveFoundupKind(tile)
        : ((tile.metadata && (tile.metadata.foundup_kind === 'application' || tile.metadata.foundup_kind === 'card')) ? tile.metadata.foundup_kind : 'tool');
      var kindChipLabel = foundupKind === 'card' ? 'CARD' : (foundupKind === 'application' ? 'APP' : 'TOOL');
      var mediaStatus = (client && typeof client.deriveElementMediaStatus === 'function')
        ? client.deriveElementMediaStatus(tile, currentFractalElementMode)
        : { mode: currentFractalElementMode, state: 'snapshot_ready', available: true, label: 'Local snapshot' };
      var schedHtml = '';
      if (fractalSessionScope === '012_architect' && tile.metadata && tile.metadata.scheduled_release_at) {
        schedHtml = '<span class="fractal-tile-schedule">' +
          escapeHtml(tile.metadata.scheduled_release_at) +
          (tile.metadata.timezone ? ' (' + escapeHtml(tile.metadata.timezone) + ')' : '') +
          '</span>';
      }
      var countLine = isContainer
        ? (childrenCount + ' items' + (crossCount ? ' \u00b7 +' + crossCount + ' link' : ''))
        : (isStepExplodable
          ? ((tile.tile_kind || 'leaf') + ' \u00b7 ' + crossCount + ' evidence links')
          : (isPlaylist ? 'WikiTube playlist' : (tile.tile_kind || 'leaf')));

      var statusInfo = client.deriveStandardStatusSurface ? client.deriveStandardStatusSurface(tile) : null;
      var statusBadgeText = statusInfo
        ? (statusInfo.verdictSurface + (statusInfo.decisionLifecycle === 'PROVISIONAL' ? ' \u00b7 PROVISIONAL' : ''))
        : '';
      var isSelected = !!(selectedTileId && selectedTileId === tid);
      var kindChipHtml = '<span class="fractal-kind-chip fractal-kind-' + escapeAttr(foundupKind) +
        '" data-foundup-kind="' + escapeAttr(foundupKind) + '">' + kindChipLabel + '</span>';
      var frontPillsHtml = '<div class="fractal-front-pills">' +
        kindChipHtml +
        (statusBadgeText ? '<span class="fractal-verdict-badge" data-verdict-badge="' + escapeAttr(statusInfo.verdictSurface) + '">' + escapeHtml(statusBadgeText) + '</span>' : '') +
        (entry.isCrossLink ? '<span class="fractal-crosslink-badge">Cross-Link</span>' : '') +
        (requiresEvidence ? '<span class="fractal-evidence-warning" data-evidence-warning="claim_requires_independent_evidence">Evidence required</span>' : '') +
      '</div>';

      var tileMeta = tile.metadata || {};
      var cardExcerptHtml = (foundupKind === 'card' && typeof tileMeta.chapter_excerpt === 'string' && tileMeta.chapter_excerpt.trim())
        ? '<p class="fractal-card-excerpt" data-card-excerpt="true">' + escapeHtml(tileMeta.chapter_excerpt.trim()) + '</p>'
        : '';
      var dirCoverHtml = '';
      if (tileMeta.directory_kind === 'foundup') {
        var dirImg = safeHttpUrl(tileMeta.channel_avatar_url) || safeHttpUrl(tileMeta.poster_url) || (typeof tileMeta.poster_url === 'string' && tileMeta.poster_url.startsWith('/') ? tileMeta.poster_url : '');
        var dirLabel = String(tileMeta.category || 'foundup') + (tileMeta.directory_status ? ' · ' + tileMeta.directory_status : '');
        dirCoverHtml = '<div class="mall-dir-card-media" data-media-kind="' + escapeAttr(tileMeta.media_kind || 'doc') + '">' +
          (dirImg ? '<img src="' + escapeAttr(dirImg) + '" alt="" loading="lazy">' : '<span class="mall-dir-card-cover-label">' + escapeHtml(dirLabel) + '</span>') +
          (Number(tileMeta.video_count) > 0 ? '<span class="mall-tile-queue-count">' + escapeHtml(String(tileMeta.video_count)) + ' videos</span>' : '') +
        '</div>';
      }
      var plusLaunchHtml = tileMeta.plus_launch_tile === true
        ? '<span class="fractal-tile-plus-glyph" aria-hidden="true">+</span>'
        : '';
      var caTractionHtml = '';
      if (tileMeta.traction && typeof tileMeta.traction === 'object') {
        var tr = tileMeta.traction;
        caTractionHtml =
          '<div class="fractal-ca-traction" data-ca-traction="true">' +
            '<div class="fractal-ca-traction-item"><span>Status</span><strong>' + escapeHtml(tr.status_label || 'OPEN') + '</strong></div>' +
            '<div class="fractal-ca-traction-item"><span>Supporters / Claimants</span><strong>' + escapeHtml(String(tr.supporters_count ?? 0) + ' / ' + String(tr.verified_claimants_count ?? 0)) + '</strong></div>' +
            '<div class="fractal-ca-traction-item"><span>Compute Assigned</span><strong>' + escapeHtml(String(tr.compute_assigned_cu ?? 0) + ' CU') + '</strong></div>' +
          '</div>';
      }
      var videoThumbStyleAttr = '';
      if (fractalCleanCanvas && !isContainer && tile.metadata && tile.metadata.video_id) {
        var vThumb = safeHttpUrl(tile.metadata.thumbnail_url) ||
          ('https://i.ytimg.com/vi/' + encodeURIComponent(String(tile.metadata.video_id)) + '/hqdefault.jpg');
        videoThumbStyleAttr = ' style="background-image: linear-gradient(180deg, rgba(10,8,20,0.12) 0%, rgba(10,8,20,0.88) 72%), url(\'' +
          escapeAttr(vThumb) + '\'); background-size: cover; background-position: center;"';
      }
      return '<article class="mall-tile non-video thumb-loaded fractal-tile fractal-tile-state-' + escapeAttr(stateSlug) +
        (tileMeta.plus_launch_tile ? ' fractal-tile-plus-launch' : '') +
        (entry.isCrossLink ? ' is-crosslink' : '') + (isContainer ? ' is-parent' : ' is-leaf') +
        (isSelected ? ' is-selected' : '') +
        '" data-tile-id="' + escapeAttr(tid) +
        (tileMeta.plus_launch_tile ? '" data-ca-plus-launch="true' : '') +
        (tileMeta.foundup_id ? '" data-foundup-id="' + escapeAttr(tileMeta.foundup_id) : '') +
        '" data-foundup-kind="' + escapeAttr(foundupKind) +
        '" data-fractal-state="' + escapeAttr(state) +
        '" data-verdict-surface="' + escapeAttr(statusInfo ? statusInfo.verdictSurface : '') +
        '" data-tile-kind="' + escapeAttr(tile.tile_kind || '') +
        '" data-cross-link="' + (entry.isCrossLink ? 'true' : 'false') +
        '" data-step-explodable="' + (isStepExplodable ? 'true' : 'false') + '"' +
        videoThumbStyleAttr +
        ' tabindex="0" role="gridcell" aria-selected="' + (isSelected ? 'true' : 'false') +
        '" aria-label="' + escapeAttr((tile.display_name || tid) + ' ' + state + ' ' + stateLabel) + '">' +
        '<div class="mall-card-front">' +
          '<span class="mall-tile-badge fractal-state-badge fractal-badge-' + escapeAttr(stateSlug) + '">' +
            escapeHtml(state + ' ' + stateLabel) +
          '</span>' +
          '<button type="button" class="mall-card-expand-detail fractal-card-expand" data-fractal-expand-detail="' + escapeAttr(tid) + '" aria-label="' +
            escapeAttr('Expand ' + (tile.display_name || tid) + ' full details') + '" title="Expand details & source (or pinch out)">\u2922</button>' +
          frontPillsHtml +
          '<div class="mall-tile-inner">' +
            dirCoverHtml +
            plusLaunchHtml +
            '<span class="mall-tile-token">' + escapeHtml(countLine + (pubDate ? ' \u00b7 ' + pubDate : '')) + '</span>' +
            '<span class="fractal-media-status fractal-media-' + escapeAttr(mediaStatus.state) +
              '" data-media-availability="' + escapeAttr(mediaStatus.state) + '">' + escapeHtml(mediaStatus.label) + '</span>' +
            ((englishTitle && englishTitle !== tile.display_name) ? '<span class="mall-tile-hero">' + escapeHtml(englishTitle) + '</span>' : (schedHtml || '')) +
            '<p class="mall-tile-name fractal-tile-title">' + escapeHtml(tile.display_name || tid) + '</p>' +
            caTractionHtml +
            cardExcerptHtml +
          '</div>' +
          '<button type="button" class="mall-card-flip" aria-expanded="false" aria-controls="fractal-card-about-' +
            cardIdx + '" aria-label="' + escapeAttr('About ' + (tile.display_name || tid)) + '">About</button>' +
          '<span class="fractal-tile-arrow" aria-hidden="true">' + ((isContainer || isStepExplodable) ? '\u2198' : '\u2197') + '</span>' +
        '</div>' +
        renderFractalCardBack(tile, tid, cardIdx, {
          state: state,
          stateLabel: stateLabel,
          isContainer: isContainer,
          isStepExplodable: isStepExplodable,
          childrenCount: childrenCount,
          crossCount: crossCount,
          englishTitle: englishTitle,
          statusBadgeText: statusBadgeText
        }) +
      '</article>';
    }).join('');

    fractalTileGridEl.innerHTML = cardsHtml;

    var cardsList = Array.prototype.slice.call(fractalTileGridEl.querySelectorAll('.fractal-tile'));
    cardsList.forEach(function(card, cardIdx) {
      var flipCtrl = bindCardFlipGestures(card);
      var activate = function() {
        var tid = card.dataset.tileId;
        var isCross = card.dataset.crossLink === 'true';
        var isStepExp = card.dataset.stepExplodable === 'true';
        if (!tid || !fractalTiles[tid]) return;
        selectedTileId = tid;
        var cardTile = fractalTiles[tid];
        var hasDirectVideo = !!(fractalCleanCanvas && cardTile && cardTile.metadata && cardTile.metadata.video_id);
        if (isCross || isStepExp || hasDirectVideo || client.isParentCube(fractalGraph, tid, fractalClientOpts()) || tileHasEnterableCodeBlocks(tid) || tileHasEnterableVideos(tid)) {
          explodeTile(tid);
        } else {
          openLeafSurface(tid);
        }
      };
      card.addEventListener('click', function(e) {
        if (flipCtrl) flipCtrl.clearHoverTimer();
        if (card.classList && card.classList.contains('is-card-flipped')) return;
        if (e && e.target && typeof e.target.closest === 'function' &&
            e.target.closest('.mall-card-front[hidden], .mall-card-back, .mall-card-flip, .mall-card-expand-detail')) return;
        if (tapGuardActive) return;
        activate();
      });
      if (typeof card.querySelectorAll === 'function') {
        card.querySelectorAll('.fractal-card-expand').forEach(function(expBtn) {
          expBtn.addEventListener('click', function(e) {
            if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
            if (tapGuardActive) return;
            var tid = card.dataset.tileId;
            if (!tid || !fractalTiles[tid]) return;
            setCardFlipped(card, false, { focus: false });
            openLeafSurface(tid);
          });
        });
      }
      if (typeof card.querySelector === 'function') {
        var openChildBtn = card.querySelector('.fractal-card-open-children');
        if (openChildBtn) {
          openChildBtn.addEventListener('click', function(e) {
            if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
            var tid = card.dataset.tileId;
            if (!tid || !fractalTiles[tid]) return;
            setCardFlipped(card, false, { focus: false });
            explodeTile(tid);
          });
        }
        var inspectStageBtn = card.querySelector('.fractal-card-inspect-stage');
        if (inspectStageBtn) {
          inspectStageBtn.addEventListener('click', function(e) {
            if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
            var tid = card.dataset.tileId;
            if (!tid || !fractalTiles[tid]) return;
            setCardFlipped(card, false, { focus: false });
            openLeafSurface(tid);
          });
        }
        var backLink = card.querySelector('.mall-card-public-launch[href]');
        if (backLink) {
          backLink.addEventListener('click', function(e) {
            if (e && typeof e.stopPropagation === 'function') e.stopPropagation();
          });
        }
      }
      if (window.gestureZone) {
        window.gestureZone(card, {
          onPinchOut: function() {
            var tid = card.dataset.tileId;
            if (!tid || !fractalTiles[tid]) return;
            setCardFlipped(card, false, { focus: false });
            if (activeLeafTileId === tid && fractalLeafSurfaceEl && !fractalLeafExpanded) {
              fractalLeafExpanded = true;
              if (fractalLeafSurfaceEl.classList) fractalLeafSurfaceEl.classList.add('is-expanded');
            } else {
              openLeafSurface(tid);
            }
          },
          onPinchIn: function() {
            if (card.classList && card.classList.contains('is-card-flipped')) {
              setCardFlipped(card, false);
              return;
            }
            if (activeLeafTileId !== null || navigationStack.length > 0) {
              navigateBack();
            }
          }
        });
      }
      card.addEventListener('focus', function() {
        if (card.dataset.tileId && selectedTileId !== card.dataset.tileId) {
          selectedTileId = card.dataset.tileId;
          syncFractalSelectionHighlight(false);
        }
      });
      card.addEventListener('keydown', function(e) {
        if (e.key === 'Escape' && card.classList && card.classList.contains('is-card-flipped')) {
          e.preventDefault();
          e.stopPropagation();
          setCardFlipped(card, false);
          return;
        }
        if ((card.classList && card.classList.contains('is-card-flipped')) ||
            (e.target !== card && e.target && typeof e.target.closest === 'function' &&
             e.target.closest('.mall-card-flip, .mall-card-back, .mall-card-expand-detail'))) return;
        if ((e.key === 'i' || e.key === 'f') && e.target === card && flipCtrl && flipCtrl.hasOspBack) {
          e.preventDefault();
          setTileFlipped(card, undefined, { pinned: true });
          return;
        }
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          activate();
        } else if (e.key === 'ArrowRight' || e.key === 'ArrowDown') {
          e.preventDefault();
          var nextIdx = Math.min(cardsList.length - 1, cardIdx + 1);
          if (cardsList[nextIdx]) {
            selectedTileId = cardsList[nextIdx].dataset.tileId || null;
            syncFractalSelectionHighlight(true);
          }
        } else if (e.key === 'ArrowLeft' && !e.altKey) {
          e.preventDefault();
          var prevIdx = Math.max(0, cardIdx - 1);
          if (cardsList[prevIdx]) {
            selectedTileId = cardsList[prevIdx].dataset.tileId || null;
            syncFractalSelectionHighlight(true);
          }
        } else if (e.key === 'ArrowUp') {
          e.preventDefault();
          var upIdx = Math.max(0, cardIdx - 1);
          if (cardsList[upIdx]) {
            selectedTileId = cardsList[upIdx].dataset.tileId || null;
            syncFractalSelectionHighlight(true);
          }
        } else if (e.key === 'Home' && cardsList[0]) {
          e.preventDefault();
          selectedTileId = cardsList[0].dataset.tileId || null;
          syncFractalSelectionHighlight(true);
        } else if (e.key === 'End' && cardsList.length > 0) {
          e.preventDefault();
          selectedTileId = cardsList[cardsList.length - 1].dataset.tileId || null;
          syncFractalSelectionHighlight(true);
        }
      });
    });
  }

  function updateHashForTile(tileId) {
    if (typeof window === 'undefined' || !window.location) return;
    fractalApplyingHash = true;
    try {
      window.location.hash = '#tile:' + tileId;
    } finally {
      fractalApplyingHash = false;
    }
  }

  function explodeTile(tileId, opts) {
    opts = opts || {};
    var client = getGraphClient();
    if (!fractalGraph || !client) return { ok: false, reason: 'fractal_graph_not_loaded' };
    var target = fractalTiles[tileId];
    if (!target) return { ok: false, reason: 'tile_not_found' };
    if (!fractalAllowArchitect && !client.isPublicTile(target)) {
      return { ok: false, reason: 'public_projection_denied' };
    }
    if (fractalCleanCanvas && tileRequiresProcessedKey(tileId, false)) {
      return openEnterKeyGateSurface(tileId, target.display_name || tileId);
    }
    if (fractalCleanCanvas && tileId === 'tile:mockup:public_index_buildCanvas') {
      return openWorkerSimSurface(tileId);
    }
    if (fractalGraph && fractalGraph.schema_version === 'mall.guest_directory.v1' &&
        tileId === 'tile:foundup:classaction' && !fractalTiles['tile:classaction:CUBE-CA-001']) {
      try {
        window.history?.pushState?.(null, '', '/member/?foundup=classaction&fractal=1');
      } catch (_histErr) {}
      if (window.mallVideoProjection && typeof window.mallVideoProjection.mount === 'function' &&
          window.mallVideoProjection.resolve(window.location) === 'classaction') {
        return window.mallVideoProjection.mount('classaction');
      }
      return mountGuestDirectory('classaction', { fromMallDirectory: true });
    }
    if (target.metadata && target.metadata.classaction_action) {
      if (target.metadata.classaction_action === 'reaction_video') {
        return enterVideoLaneView(currentFocusTileId || 'tile:foundup:classaction', opts);
      }
      openLeafSurface(tileId, { skipSave: opts.skipSave === true });
      return { ok: true, tileId: tileId, isParent: false, openedLeaf: true, stackDepth: navigationStack.length };
    }

    var offsets = captureScrollOffsets();
    var cOpts = fractalClientOpts();
    var isParent = client.isParentCube(fractalGraph, tileId, cOpts);

    // Clean-canvas mode: clicking a video lane cube ENTERS its hydrated video cards!
    if (fractalCleanCanvas && !isParent && tileHasEnterableVideos(tileId) && opts.fromLeafDrawer !== true) {
      return enterVideoLaneView(tileId, opts);
    }

    // Clean-canvas mode: clicking a code module cube with mapped source files ENTERS its recursive module block space!
    if (fractalCleanCanvas && !isParent && tileHasEnterableCodeBlocks(tileId) && opts.fromLeafDrawer !== true) {
      return enterCodeBlockView(tileId, '', opts);
    }

    // Clean-canvas mode: selecting a sibling leaf of the current parent replaces content in the SAME canvas
    // while keeping the current parent's child tile field visible and clickable.
    if (fractalCleanCanvas && !isParent && target.parent_tile_id === currentFocusTileId && tileId !== currentFocusTileId) {
      selectedTileId = tileId;
      updateHashForTile(tileId);
      if (target.metadata && target.metadata.video_id) {
        var vidRes = openVideoCardSurface(String(target.metadata.video_id), { tileId: tileId, tile: target });
        return {
          ok: !!(vidRes && vidRes.ok),
          tileId: tileId,
          videoId: String(target.metadata.video_id),
          isParent: false,
          openedLeaf: true,
          openedVideoStage: true,
          replacedSiblingInCanvas: true,
          stackDepth: navigationStack.length
        };
      }
      openLeafSurface(tileId, { skipSave: true, preserveReturnScroll: activeLeafTileId !== null });
      if (opts.skipSave !== true) {
        notifyFractalStateChanged();
      }
      return {
        ok: true,
        tileId: tileId,
        isParent: false,
        openedLeaf: true,
        replacedSiblingInCanvas: true,
        stackDepth: navigationStack.length
      };
    }

    if (guidedBrowseState.active && tileId !== currentFocusTileId) {
      pauseGuidedBrowse();
    }

    // Child -> parent pill jump when already inside parent's child grid
    if (currentFocusTileId === tileId) {
      if (activeLeafTileId !== null && activeLeafTileId !== tileId) {
        navigationStack.push({
          tileId: currentFocusTileId,
          activeLeafTileId: activeLeafTileId,
          selectedTileId: activeLeafTileId,
          selectedSourceFilePath: selectedSourceFilePath,
          lens: currentFractalLens,
          query: currentFractalQuery,
          sortOrder: currentFractalSort,
          editorialFilter: currentFractalEditorialFilter,
          scrollTop: offsets.scrollTop,
          windowScrollY: offsets.windowScrollY,
          leafReturnScroll: leafReturnScroll ? Object.assign({}, leafReturnScroll) : null,
          fromLeafJump: true
        });
        selectedTileId = tileId;
        updateHashForTile(tileId);
        openLeafSurface(tileId, { skipSave: true, preserveReturnScroll: false });
        if (opts.skipSave !== true) {
          notifyFractalStateChanged();
        }
        return {
          ok: true,
          tileId: tileId,
          isParent: isParent,
          openedLeaf: true,
          stackDepth: navigationStack.length
        };
      }
      return {
        ok: true,
        tileId: tileId,
        isParent: isParent,
        openedLeaf: activeLeafTileId === tileId,
        stackDepth: navigationStack.length
      };
    }

    var jumpedFromLeaf = !!(opts.fromLeafDrawer === true && activeLeafTileId !== null);
    navigationStack.push({
      tileId: currentFocusTileId,
      codeBlockPath: fractalCodeBlockPath,
      mediaLaneId: fractalMediaLaneId,
      dimension: fractalActiveDimension,
      activeLeafTileId: activeLeafTileId,
      selectedTileId: jumpedFromLeaf ? activeLeafTileId : tileId,
      selectedSourceFilePath: jumpedFromLeaf ? selectedSourceFilePath : null,
      lens: currentFractalLens,
      query: currentFractalQuery,
      sortOrder: currentFractalSort,
      editorialFilter: currentFractalEditorialFilter,
      scrollTop: offsets.scrollTop,
      windowScrollY: offsets.windowScrollY,
      leafReturnScroll: leafReturnScroll ? Object.assign({}, leafReturnScroll) : null,
      fromLeafJump: jumpedFromLeaf
    });

    currentFocusTileId = tileId;
    fractalCodeBlockPath = null;
    fractalMediaLaneId = null;
    fractalActiveVideoId = null;
    fractalWorkerSimActiveTileId = null;
    fractalActiveDimension = 'all';
    selectedTileId = tileId;
    if (opts.targetLens && client.OPERATING_LENSES.indexOf(opts.targetLens) !== -1) {
      currentFractalLens = opts.targetLens;
    }
    if (opts.preserveQuery !== true) {
      currentFractalQuery = '';
      var searchInput = fractalControlsEl && fractalControlsEl.querySelector('[data-fractal-search-input]');
      if (searchInput && opts.clearInput !== false) searchInput.value = '';
    }

    updateHashForTile(tileId);

    renderFractalGrid();
    restoreScrollOffsets(0, 0);

    var shouldOpenLeaf = !isParent || (opts.fromLeafDrawer === true && tileHasInspectableSource(tileId));
    if (shouldOpenLeaf) {
      if (fractalCleanCanvas && !isParent && target.metadata && target.metadata.video_id) {
        openVideoCardSurface(String(target.metadata.video_id), { tileId: tileId, tile: target });
      } else {
        openLeafSurface(tileId, { skipSave: true, preserveReturnScroll: false });
      }
    } else {
      closeLeafSurface({ skipSave: true });
      renderFractalNavChrome();
    }

    if (opts.skipSave !== true) {
      notifyFractalStateChanged();
    }

    return {
      ok: true,
      tileId: tileId,
      isParent: isParent,
      openedLeaf: shouldOpenLeaf,
      stackDepth: navigationStack.length
    };
  }

  function restoreNavigationFrame(frame, opts) {
    if (!frame) return { ok: false };
    opts = opts || {};
    var client = getGraphClient();
    currentFocusTileId = frame.tileId;
    fractalCodeBlockPath = (typeof frame.codeBlockPath === 'string') ? frame.codeBlockPath : null;
    fractalMediaLaneId = (typeof frame.mediaLaneId === 'string') ? frame.mediaLaneId : null;
    fractalActiveVideoId = null;
    fractalActiveDimension = (frame.dimension && FRACTAL_DIMENSIONS.indexOf(frame.dimension) !== -1) ? frame.dimension : 'all';
    currentFractalLens = frame.lens || 'ALL';
    currentFractalQuery = frame.query || '';
    currentFractalSort = frame.sortOrder || 'default';
    currentFractalEditorialFilter = frame.editorialFilter || 'all';
    selectedTileId = frame.selectedTileId || frame.activeLeafTileId || frame.tileId;
    activeReadingAnchor = frame.readingAnchor ? Object.assign({}, frame.readingAnchor) : null;
    activeLeafTileId = null;

    var searchInput = fractalControlsEl && fractalControlsEl.querySelector('[data-fractal-search-input]');
    if (searchInput) searchInput.value = currentFractalQuery;

    updateHashForTile(currentFocusTileId);
    closeLeafSurface({ skipSave: true });
    leafReturnScroll = frame.leafReturnScroll ? Object.assign({}, frame.leafReturnScroll) : null;
    renderFractalGrid();
    var restoredTile = fractalTiles[currentFocusTileId];
    var restoredIsParent = client && client.isParentCube(fractalGraph, currentFocusTileId, fractalClientOpts());
    if (frame.activeLeafTileId && fractalTiles[frame.activeLeafTileId] &&
        (fractalAllowArchitect || (client && client.isPublicTile(fractalTiles[frame.activeLeafTileId])))) {
      openLeafSurface(frame.activeLeafTileId, {
        skipSave: true,
        preserveReturnScroll: true,
        selectedSourceFilePath: frame.selectedSourceFilePath || null
      });
    } else if (restoredTile && !restoredIsParent && fractalCodeBlockPath === null && fractalMediaLaneId === null) {
      openLeafSurface(currentFocusTileId, {
        skipSave: true,
        preserveReturnScroll: true,
        selectedSourceFilePath: frame.selectedSourceFilePath || null
      });
    }
    syncFractalSelectionHighlight(opts.focusSelected === true);
    restoreScrollOffsets(frame.scrollTop, frame.windowScrollY);
    if (opts.skipSave !== true) {
      notifyFractalStateChanged();
    }
    return {
      ok: true,
      restoredTileId: currentFocusTileId,
      selectedTileId: selectedTileId,
      activeLeafTileId: activeLeafTileId,
      stackDepth: navigationStack.length
    };
  }

  function closeActiveDrawerOnBack(stackDepth) {
    var prevLeaf = activeLeafTileId;
    var savedScroll = leafReturnScroll;
    closeLeafSurface({ skipSave: true });
    selectedTileId = prevLeaf;
    updateHashForTile(currentFocusTileId);
    renderFractalNavChrome();
    syncFractalSelectionHighlight(true);
    if (savedScroll) {
      restoreScrollOffsets(savedScroll.scrollTop, savedScroll.windowScrollY);
    }
    notifyFractalStateChanged();
    return { ok: true, restoredTileId: currentFocusTileId, selectedTileId: selectedTileId, stackDepth: stackDepth, closedDrawer: true };
  }

  function navigateBack() {
    if (!fractalGraph) return { ok: false, reason: 'fractal_graph_not_loaded' };
    pauseGuidedBrowse();
    var client = getGraphClient();
    var currentIsParent = !!(client && currentFocusTileId &&
      client.isParentCube(fractalGraph, currentFocusTileId, fractalClientOpts()));
    var currentActsAsContainer = currentIsParent || fractalCodeBlockPath !== null || fractalMediaLaneId !== null ||
      (fractalCleanCanvas && (fractalActiveDimension === 'videos' || fractalActiveDimension === 'audio'));
    var topFrame = navigationStack.length > 0 ? navigationStack[navigationStack.length - 1] : null;
    var isLeafJumpDrawer = !!(topFrame && topFrame.fromLeafJump === true && activeLeafTileId === currentFocusTileId);
    if (activeLeafTileId !== null && !isLeafJumpDrawer && (activeLeafTileId !== currentFocusTileId || currentActsAsContainer)) {
      return closeActiveDrawerOnBack(navigationStack.length);
    }
    if (navigationStack.length === 0) {
      if (activeLeafTileId !== null) {
        return closeActiveDrawerOnBack(0);
      }
      return { ok: false, reason: 'at_root' };
    }
    var frame = navigationStack.pop();
    return restoreNavigationFrame(frame, { focusSelected: true });
  }

  function getNavigationStack() {
    return navigationStack.map(function(frame) {
      return Object.assign({}, frame);
    });
  }

  function buildClassActionWorkflowHtml(tile, tileId, opts) {
    opts = opts || {};
    var meta = (tile && tile.metadata) || {};
    var action = meta.classaction_action || (opts.caGateReason ? 'member_gate' : '');
    if (!action) return '';
    var isMember = Boolean(window.classActionResearch && window.classActionResearch.isMember());
    var scopedCaseId = opts.caseId || meta.case_id || meta.classaction_case_id || null;
    if (!scopedCaseId && navigationStack.length) {
      var prevFrame = navigationStack[navigationStack.length - 1];
      scopedCaseId = prevFrame && resolveClassActionScope(prevFrame.tileId).caseId;
    }
    scopedCaseId = scopedCaseId || 'CUBE-CA-001';
    var canvasToggleBtn =
      '<button type="button" class="fractal-crosslink-pill" data-ca-canvas-toggle="true">' +
        (fractalCanvasMode === 'fullscreen' ? 'Split View' : 'Full Screen') +
      '</button>';
    var backBtn = '<button type="button" class="fractal-crosslink-pill" data-ca-reader-back="true">&larr; Back</button>';
    var barHtml =
      '<div class="fractal-ca-reader-actions" data-ca-workflow-bar="true">' +
        canvasToggleBtn +
        backBtn +
      '</div>';

    var requiresMember = action === 'propose_launch' || action === 'add_documentation' ||
      action === 'assign_compute' || action === 'harmed' || action === 'member_gate';
    if (requiresMember && (!isMember || opts.caGateReason)) {
      var gateHeading = action === 'propose_launch'
        ? 'Become a Member to Launch a Class Action'
        : (action === 'add_documentation'
          ? 'Become a Member to Submit Documentation'
          : (action === 'assign_compute'
            ? 'Become a Member to Assign Compute'
            : (action === 'harmed'
              ? 'Become a Member to File a Harm Report'
              : 'Become a Member to Continue')));
      var gateCopy = opts.caGateReason ||
        'All ClassAction research, case cubes, and public documents are open to browse anonymously. Launching new actions, submitting documentation, assigning compute, or filing harm reports requires a Play FoundUps membership.';
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-membership-gate="true" data-ca-gate-action="' + escapeAttr(action) + '">' +
        barHtml +
        '<h4>' + escapeHtml(gateHeading) + '</h4>' +
        '<p class="fractal-ca-gate-copy">' + escapeHtml(gateCopy) + '</p>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-signin-cta="true">Become a Member to Launch</button>' +
        '</div>' +
      '</section>';
    }

    if (action === 'propose_launch') {
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-launch-form="true">' +
        barHtml +
        '<h4>Launch a Class Action (Red Dog Quarantine CA-v1)</h4>' +
        '<p>New proposals enter Red Dog Quarantine (CA-v1) for source corroboration, public entity verification, and standing triage before publishing as a live Case Cube.</p>' +
        '<label class="fractal-ca-field"><span>Respondent / Entity</span><input type="text" data-ca-launch-entity="true" placeholder="e.g. Example Corp"></label>' +
        '<label class="fractal-ca-field"><span>Factual Summary &amp; Jurisdictional Basis</span><textarea rows="3" data-ca-launch-summary="true" placeholder="Public record basis and alleged harm scope..."></textarea></label>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-launch-submit="true">Submit to Red Dog Quarantine (CA-v1)</button>' +
        '</div>' +
        '<p class="fractal-ca-workflow-status" data-ca-launch-status="true" hidden></p>' +
      '</section>';
    }

    if (action === 'add_documentation') {
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-doc-intake="true">' +
        barHtml +
        '<h4>Submit Public Documentation · ' + escapeHtml(scopedCaseId) + '</h4>' +
        '<p>Submit verifiable public filings, congressional records, or docket citations. Unverified URLs remain quarantined until reviewed.</p>' +
        '<label class="fractal-ca-field"><span>Source URL (Public Record / Court Filing)</span><input type="url" data-ca-doc-url="true" placeholder="https://..."></label>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-doc-submit="true">Queue Citation for Review</button>' +
        '</div>' +
        '<p class="fractal-ca-workflow-status" data-ca-workflow-status="true" hidden></p>' +
      '</section>';
    }

    if (action === 'assign_compute') {
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-compute-form="true">' +
        barHtml +
        '<h4>Assign Compute · ' + escapeHtml(scopedCaseId) + '</h4>' +
        '<p>Allocate 0102 UPS research compute to accelerate public document verification and citation clustering.</p>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-compute-pledge="100">Assign 100 UPS</button>' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-compute-pledge="500">Assign 500 UPS</button>' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-compute-pledge="2500">Assign 2,500 UPS</button>' +
        '</div>' +
        '<p class="fractal-ca-workflow-status" data-ca-workflow-status="true" hidden></p>' +
      '</section>';
    }

    if (action === 'harmed') {
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-harm-form="true">' +
        barHtml +
        '<h4>Were You Harmed? · ' + escapeHtml(scopedCaseId) + '</h4>' +
        '<p>Record bounded standing signals for ' + escapeHtml(scopedCaseId) + '. Do not enter SSNs, confidential medical records, or privileged secrets here.</p>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-harm-submit="true">Confirm Eligibility Signal</button>' +
        '</div>' +
        '<p class="fractal-ca-workflow-status" data-ca-workflow-status="true" hidden></p>' +
      '</section>';
    }

    if (action === 'attorney_portal') {
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-attorney-portal="true">' +
        barHtml +
        '<h4>Attorney Portal · Bar &amp; Non-Adverse Gate</h4>' +
        '<p><strong>Non-binding endorsement notice:</strong> Community votes reflect interest only. Formal lead counsel appointment rests solely with the court.</p>' +
        '<label class="fractal-ca-check"><input type="checkbox" data-ca-bar-attest="true"> I attest active bar licensure or supervised legal staff standing.</label>' +
        '<label class="fractal-ca-check"><input type="checkbox" data-ca-nonadverse-attest="true"> I attest no adverse conflict against the putative class.</label>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-endorse-btn="lead">Endorse Lead Counsel</button>' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-endorse-btn="co_counsel">Register Co-Counsel Interest</button>' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-endorse-btn="amicus">Amicus / Observer</button>' +
        '</div>' +
        '<p class="fractal-ca-workflow-status" data-ca-endorse-status="true" hidden></p>' +
      '</section>';
    }

    if (action === 'skills_feedback') {
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-skills-portal="true">' +
        barHtml +
        '<h4>0102 ClassAction Skills &amp; Feedback</h4>' +
        '<ul>' +
          '<li><code>ca.doc.verify</code> — Public docket &amp; congressional source citation verification</li>' +
          '<li><code>ca.standing.screen</code> — Claimant eligibility &amp; harm-window triage</li>' +
          '<li><code>ca.quarantine.triage</code> — Red Dog CA-v1 new proposal intake validation</li>' +
          '<li><code>ca.reaction.autopost</code> — 60s reviewed YouTube AutoPost reaction bridge</li>' +
        '</ul>' +
        '<label class="fractal-ca-field"><span>012 / Community Feedback</span><textarea rows="2" data-ca-feedback-text="true" placeholder="Report missing citations, UX issues, or skill gaps..."></textarea></label>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-feedback-submit="true">Log Feedback Signal</button>' +
        '</div>' +
        '<p class="fractal-ca-workflow-status" data-ca-workflow-status="true" hidden></p>' +
      '</section>';
    }

    if (action === 'reaction_video') {
      var vidScope = { tileId: tileId, caseId: scopedCaseId, docId: meta.doc_id || 'TILE-DOC-00' };
      return '<section class="fractal-document-reader fractal-document-reader-primary" data-ca-reaction-hub="true">' +
        barHtml +
        '<h4>60s Reaction Video · ' + escapeHtml(scopedCaseId) + '</h4>' +
        '<p>' + escapeHtml(YOUTUBE_UNLISTED_NOTICE) + '</p>' +
        '<div class="fractal-ca-empty-actions">' +
          '<button type="button" class="fractal-crosslink-pill" data-ca-switch-videos="' + escapeAttr(tileId) + '">Open Video Deck</button>' +
          classActionReactLink(vidScope) +
        '</div>' +
      '</section>';
    }

    return '';
  }

  function openLeafSurface(tileId, opts) {
    opts = opts || {};
    if (!fractalGraph || !ensureFractalShellDOM()) return false;
    var client = getGraphClient();
    var tile = fractalTiles[tileId];
    if (!tile) return false;
    if (!fractalAllowArchitect && !client.isPublicTile(tile)) return false;

    if (fractalCleanCanvas && opts.forceMetadataDrawer !== true &&
        tile.metadata && tile.metadata.video_id &&
        !client.isParentCube(fractalGraph, tileId, fractalClientOpts())) {
      return !!openVideoCardSurface(String(tile.metadata.video_id), { tileId: tileId, tile: tile }).ok;
    }

    ensureStageVisibleForOpen();
    if (activeFlippedTile) {
      setCardFlipped(activeFlippedTile, false, { focus: false });
    }
    if (opts.preserveReturnScroll !== true && activeLeafTileId === null) {
      leafReturnScroll = captureScrollOffsets();
    }
    if (typeof opts.selectedSourceFilePath === 'string' && opts.selectedSourceFilePath) {
      selectedSourceFilePath = opts.selectedSourceFilePath;
    } else if (activeLeafTileId !== tileId) {
      selectedSourceFilePath = null;
    }

    activeLeafTileId = tileId;
    selectedTileId = tileId;
    fractalActiveStageTitle = tile.display_name || tileId;
    syncFractalSelectionHighlight(false);
    var state = (tile.lifecycle && tile.lifecycle.state) || 'GRAY';
    var stateLabel = (tile.lifecycle && tile.lifecycle.state_label) || state;
    var stateSlug = state.toLowerCase();
    var meta = tile.metadata || {};
    var domOverride = tile.domain_override_manifest || {};
    var payload = domOverride.payload || {};
    var statusSurface = client.deriveStandardStatusSurface ? client.deriveStandardStatusSurface(tile) : null;

    var primaryUrl = safeHttpUrl(tile.action_target && tile.action_target.primary_url);
    var primaryLinkHtml = primaryUrl
      ? '<a class="fractal-leaf-primary-cta" href="' + escapeAttr(primaryUrl) + '" target="_blank" rel="noopener noreferrer">Open verified target ↗</a>'
      : '';

    var sourceInspectHtml = '';
    var srcInfo = meta.source_inspection || null;
    var tileSourceFiles = getSourceFilesForTile(tileId);
    if (!fractalSourceFileIndex && fractalPendingSourceFileIndexUrl) {
      ensureFractalSourceFileIndexLoaded();
    }
    var srcParts = [];
    if (srcInfo && typeof srcInfo === 'object') {
      var srcUrl = safeHttpUrl(srcInfo.source_url);
      if (srcInfo.repository_slug) srcParts.push('<div><strong>Repository:</strong> <code>' + escapeHtml(srcInfo.repository_slug) + '</code></div>');
      if (srcInfo.source_revision) srcParts.push('<div><strong>Source Revision:</strong> <code>' + escapeHtml(srcInfo.source_revision) + '</code></div>');
      if (srcInfo.repo_path) srcParts.push('<div><strong>Tracked Path:</strong> <code>' + escapeHtml(srcInfo.repo_path) + '</code></div>');
      if (srcInfo.availability_status) srcParts.push('<div><strong>Source Availability:</strong> <code>' + escapeHtml(srcInfo.availability_status) + '</code></div>');
      if (srcUrl) srcParts.push('<div><strong>Pinned Directory / Target Link:</strong> <a href="' + escapeAttr(srcUrl) + '" target="_blank" rel="noopener noreferrer">Inspect @ exact revision ↗</a></div>');
    }
    var mappedFilesHtml = '';
    if (tileSourceFiles && (tileSourceFiles.fileCount > 0 || tileSourceFiles.metadataOnlyFiles.length > 0 || tileSourceFiles.gitlinks.length > 0)) {
      var sfShortRev = tileSourceFiles.sourceRevision ? tileSourceFiles.sourceRevision.slice(0, 9) : '';
      mappedFilesHtml =
        '<div class="fractal-source-files" data-source-files-panel="true" data-source-file-total="' + escapeAttr(String(tileSourceFiles.fileCount)) + '">' +
          '<div class="fractal-source-files-header">' +
            '<strong>Mapped Files @ <code>' + escapeHtml(sfShortRev || 'pinned') + '</code></strong>' +
            '<span class="fractal-source-file-count" data-source-file-count>' + escapeHtml(String(tileSourceFiles.fileCount)) + ' files</span>' +
          '</div>' +
          (tileSourceFiles.fileCount > 0
            ? '<input type="search" class="fractal-source-file-filter" data-source-file-filter placeholder="Filter mapped files..." aria-label="Filter mapped source files">'
            : '') +
          '<div class="fractal-source-selected" data-source-selected-banner hidden></div>' +
          '<ul class="fractal-source-file-list" data-source-file-list></ul>' +
          '<button type="button" class="fractal-source-show-all" data-source-file-show-all hidden>Show all files</button>' +
        '</div>';
    } else if (!fractalSourceFileIndex && (fractalPendingSourceFileIndexUrl || fractalSourceFileIndexLoading)) {
      mappedFilesHtml =
        '<div class="fractal-source-files" data-source-files-loading="true">' +
          '<div class="fractal-source-files-header"><strong>Mapped Files</strong><span class="fractal-source-file-count">Loading on demand…</span></div>' +
        '</div>';
    } else if (fractalSourceFileIndexError) {
      mappedFilesHtml =
        '<div class="fractal-source-files" data-source-files-error="' + escapeAttr(fractalSourceFileIndexError) + '">' +
          '<div class="fractal-source-files-header"><strong>Mapped Files Unavailable</strong><span class="fractal-source-file-count">' + escapeHtml(fractalSourceFileIndexError) + '</span></div>' +
        '</div>';
    }
    if (srcParts.length || mappedFilesHtml) {
      sourceInspectHtml = '<section class="fractal-leaf-section" data-source-inspection="true"><h4>Source &amp; Revision Provenance</h4>' +
        (srcParts.length ? '<div class="fractal-kv-grid">' + srcParts.join('') + '</div>' : '') +
        mappedFilesHtml +
      '</section>';
    }

    var evidenceBadgeHtml = tile.evidence_status === 'claim_requires_independent_evidence'
      ? '<div class="fractal-evidence-warning" data-evidence-warning="claim_requires_independent_evidence">Independent evidence required (' + escapeHtml(tile.evidence_status) + ')</div>'
      : '';

    // Per-destination evidence (e.g. JHR #003 website UNVERIFIED vs linkedin VERIFIED_LIVE)
    var destHtml = '';
    if (meta.per_destination_evidence && typeof meta.per_destination_evidence === 'object') {
      var destRows = Object.keys(meta.per_destination_evidence).map(function(destName) {
        var d = meta.per_destination_evidence[destName] || {};
        var destUrl = safeHttpUrl(d.url || d.series_url);
        var obs = d.observed_on || d.verified_at || meta.observed_on || '';
        return '<li class="fractal-dest-item" data-dest-name="' + escapeAttr(destName) + '" data-dest-status="' + escapeAttr(d.status || '') + '">' +
          '<strong>' + escapeHtml(destName) + '</strong>: ' +
          '<span class="fractal-dest-status">' + escapeHtml(d.status || 'UNKNOWN') + '</span>' +
          (obs ? ' <span class="fractal-dest-date">(observed ' + escapeHtml(obs) + ')</span>' : '') +
          (destUrl ? ' — <a href="' + escapeAttr(destUrl) + '" target="_blank" rel="noopener noreferrer">link ↗</a>' : '') +
        '</li>';
      }).join('');
      if (destRows) {
        destHtml = '<section class="fractal-leaf-section"><h4>Delivery Destinations</h4><ul class="fractal-dest-list">' + destRows + '</ul></section>';
      }
    }

    // Glass-box co-building section
    var interfaceDoc = tile.action_target && tile.action_target.interface_doc;
    var repoPath = tile.action_target && tile.action_target.repo_path;
    var openSockets = (Array.isArray(meta.open_sockets) ? meta.open_sockets : []).filter(function(s) {
      if (!s || typeof s !== 'object') return false;
      if (!fractalAllowArchitect && s.visibility_scope === 'principal_only') return false;
      var sid = String(s.socket_id || '');
      if (!fractalAllowArchitect && sid.indexOf('tile:') === 0) {
        return !!(fractalTiles[sid] && client.isPublicTile(fractalTiles[sid]));
      }
      return true;
    });
    var reusable = (tile.dag_edges && Array.isArray(tile.dag_edges.reusable_candidates)) ? tile.dag_edges.reusable_candidates : [];
    var wsp = tile.wsp15_canonical || {};
    var rescueScore = tile.mall_rescue_score;

    var glassParts = [];
    if (interfaceDoc) glassParts.push('<div><strong>INTERFACE.md:</strong> <code>' + escapeHtml(interfaceDoc) + '</code></div>');
    if (repoPath) glassParts.push('<div><strong>Repo path:</strong> <code>' + escapeHtml(repoPath) + '</code></div>');
    if (wsp.applicable) {
      glassParts.push('<div><strong>WSP 15 Canonical:</strong> MPS ' + escapeHtml(String(wsp.mps)) + ' (' + escapeHtml(wsp.priority_band || '') + ')</div>');
    }
    if (rescueScore !== null && rescueScore !== undefined) {
      glassParts.push('<div><strong>Mall Rescue Score:</strong> ' + escapeHtml(String(rescueScore)) + ' / 100</div>');
    }
    if (openSockets.length) {
      glassParts.push('<div><strong>Open Sockets (' + openSockets.length + '):</strong><ul>' +
        openSockets.map(function(s) {
          return '<li><code>' + escapeHtml(s.socket_id || '') + '</code> [' + escapeHtml(s.status || '') + '] ' + escapeHtml(s.summary || '') + '</li>';
        }).join('') + '</ul></div>');
    }
    if (reusable.length) {
      glassParts.push('<div><strong>Reusable Candidates:</strong> ' +
        reusable.filter(function(rid) {
          return fractalTiles[rid] && (fractalAllowArchitect || client.isPublicTile(fractalTiles[rid]));
        }).map(function(rid) {
          return '<button type="button" class="fractal-crosslink-pill" data-explode-tile="' + escapeAttr(rid) + '">' + escapeHtml(rid) + '</button>';
        }).join(' ') + '</div>');
    }
    var glassHtml = glassParts.length
      ? '<section class="fractal-leaf-section"><h4>Glass-Box Co-Building &amp; Contracts</h4>' + glassParts.join('') + '</section>'
      : '';

    // Registry Verification (separate functionality_state vs integration_state vs test execution)
    var regHtml = '';
    if (meta.registry_verification && typeof meta.registry_verification === 'object') {
      var rv = meta.registry_verification;
      var funcEv = rv.functionality_evidence || {};
      var integEv = rv.integration_evidence || {};
      var regParts = [];
      if (rv.registry_id) regParts.push('<div><strong>Registry ID:</strong> <code>' + escapeHtml(rv.registry_id) + '</code></div>');
      if (rv.revision) regParts.push('<div><strong>Revision:</strong> <code>' + escapeHtml(rv.revision) + '</code></div>');
      if (rv.purpose) regParts.push('<div><strong>Purpose:</strong> ' + escapeHtml(rv.purpose) + '</div>');
      if (rv.owner) {
        regParts.push('<div><strong>Owner:</strong> ' + escapeHtml(rv.owner) +
          (rv.owner_provenance ? ' <code>(' + escapeHtml(rv.owner_provenance) + ')</code>' : '') + '</div>');
      }
      if (rv.functionality_state) {
        regParts.push('<div><strong>Functionality State:</strong> <code data-functionality-state="' + escapeAttr(rv.functionality_state) + '">' + escapeHtml(rv.functionality_state) + '</code></div>');
      }
      if (rv.integration_state) {
        regParts.push('<div><strong>Integration State:</strong> <code data-integration-state="' + escapeAttr(rv.integration_state) + '">' + escapeHtml(rv.integration_state) + '</code></div>');
      }
      if (rv.test_execution_status) {
        regParts.push('<div><strong>Test Execution:</strong> <code>' + escapeHtml(rv.test_execution_status) + '</code></div>');
      }
      regParts.push('<div><strong>Functionality Evidence:</strong> ' +
        escapeHtml(String(funcEv.non_test_py_count ?? 0)) + ' runtime .py · ' +
        escapeHtml(String(funcEv.test_py_count ?? 0)) + ' test files · docs: ' +
        escapeHtml((funcEv.docs_present || []).join(', ') || 'none') +
        '</div>');
      var callerWindow = rv.inbound_callers_window || null;
      var callerWindowTxt = callerWindow
        ? (' (shown ' + escapeHtml(String(callerWindow.shown_count ?? 0)) + '/' + escapeHtml(String(callerWindow.total_count ?? 0)) + ')')
        : '';
      regParts.push('<div><strong>Integration Evidence:</strong> ' +
        escapeHtml(String(integEv.inbound_cross_module_non_test_callers_count ?? 0)) + ' cross-module callers' + callerWindowTxt + ' · ' +
        'main.py hooks: ' + escapeHtml(String((integEv.main_py_hooks || []).length)) + ' · ' +
        'JS/HTML/config refs: ' + escapeHtml(String((integEv.js_html_config_refs || []).length)) +
        '</div>');
      if (rv.production_status) {
        regParts.push('<div><strong>Production Status:</strong> <code>' + escapeHtml(rv.production_status) + '</code></div>');
      }
      regHtml = '<section class="fractal-leaf-section" data-registry-verification="true"><h4>Registry Verification</h4><div class="fractal-kv-grid">' + regParts.join('') + '</div></section>';
    }

    // Benchmark & Exact-Revision Evidence section
    var benchHtml = '';
    if (meta.benchmark_evidence && typeof meta.benchmark_evidence === 'object') {
      var be = meta.benchmark_evidence;
      var beParts = [];
      if (be.verdict) {
        var lifeSuffix = be.decision_lifecycle ? (' · <code>' + escapeHtml(be.decision_lifecycle) + '</code>') : '';
        beParts.push('<div><strong>Verdict:</strong> <code data-bench-verdict="' + escapeAttr(String(be.verdict).toUpperCase()) + '">' + escapeHtml(String(be.verdict).toUpperCase()) + '</code>' + lifeSuffix + '</div>');
      }
      if (be.adjudication_status) {
        beParts.push('<div><strong>Adjudication Status:</strong> <code>' + escapeHtml(be.adjudication_status) + '</code></div>');
      }
      if (be.intervention_classification) {
        beParts.push('<div><strong>Intervention Class:</strong> <code>' + escapeHtml(be.intervention_classification) + '</code></div>');
      }
      if (be.model_name) beParts.push('<div><strong>Model:</strong> <code>' + escapeHtml(be.model_name) + '</code></div>');
      if (be.scaffold_name) beParts.push('<div><strong>Scaffold:</strong> <code>' + escapeHtml(be.scaffold_name) + '</code></div>');
      if (be.packet_id) beParts.push('<div><strong>Packet:</strong> <code>' + escapeHtml(be.packet_id) + '</code></div>');
      if (be.parse_status || be.schema_status) {
        beParts.push('<div><strong>Parse Status:</strong> <code>' + escapeHtml(be.parse_status || 'UNKNOWN') + '</code> · <strong>Schema Status:</strong> <code data-schema-status="' + escapeAttr(be.schema_status || '') + '">' + escapeHtml(be.schema_status || 'UNKNOWN') + '</code></div>');
      }
      if (be.factual_coverage !== undefined && be.factual_coverage !== null) {
        beParts.push('<div><strong>Factual Coverage:</strong> ' + escapeHtml(String(be.factual_coverage)) + ' · <strong>Schema Valid:</strong> ' + escapeHtml(String(!!be.schema_valid)) + '</div>');
      }
      if (be.candidate_aggregate && typeof be.candidate_aggregate === 'object') {
        var ca = be.candidate_aggregate;
        beParts.push('<div><strong>Candidate Aggregate:</strong> ' +
          escapeHtml(String(ca.accepted_count ?? 0) + '/' + String(ca.runs_count ?? 0) + ' accepted · mean ' + String(ca.mean_semantic_score ?? ca.mean_coverage ?? 0)) +
          '</div>');
      }
      if (be.latency_ms !== undefined && be.latency_ms !== null) {
        var tokStr = (be.input_tokens != null || be.output_tokens != null)
          ? (' · <strong>Tokens:</strong> ' + escapeHtml(String(be.input_tokens ?? '?')) + ' in / ' + escapeHtml(String(be.output_tokens ?? '?')) + ' out')
          : '';
        beParts.push('<div><strong>Latency:</strong> ' + escapeHtml(String(be.latency_ms)) + ' ms' + tokStr + '</div>');
      }
      if (be.cost_usd !== undefined && be.cost_usd !== null) {
        beParts.push('<div><strong>Cost:</strong> $' + escapeHtml(Number(be.cost_usd).toFixed(2)) +
          (be.error_taxonomy ? (' · <strong>Taxonomy:</strong> <code>' + escapeHtml(be.error_taxonomy) + '</code>') : '') + '</div>');
      }
      if (be.git_revision) beParts.push('<div><strong>Git Revision:</strong> <code>' + escapeHtml(be.git_revision) + '</code></div>');
      if (be.target_repo_path) beParts.push('<div><strong>Target Path:</strong> <code>' + escapeHtml(be.target_repo_path) + '</code></div>');
      if (be.harness_receipt_id) beParts.push('<div><strong>Effective Receipt ID:</strong> <code data-effective-receipt-id="' + escapeAttr(be.harness_receipt_id) + '">' + escapeHtml(be.harness_receipt_id) + '</code></div>');
      if (be.candidate_v2_1_receipt_id) beParts.push('<div><strong>Candidate v2.1 Receipt ID:</strong> <code data-v21-receipt-id="' + escapeAttr(be.candidate_v2_1_receipt_id) + '">' + escapeHtml(be.candidate_v2_1_receipt_id) + '</code></div>');
      if (be.candidate_v2_2_receipt_id) beParts.push('<div><strong>Candidate v2.2 Receipt ID:</strong> <code data-v22-receipt-id="' + escapeAttr(be.candidate_v2_2_receipt_id) + '">' + escapeHtml(be.candidate_v2_2_receipt_id) + '</code></div>');
      if (be.candidate_v2_3_receipt_id) beParts.push('<div><strong>Candidate v2.3 Receipt ID:</strong> <code data-v23-receipt-id="' + escapeAttr(be.candidate_v2_3_receipt_id) + '">' + escapeHtml(be.candidate_v2_3_receipt_id) + '</code></div>');
      if (be.supersedes_receipt_id) beParts.push('<div><strong>Supersedes Receipt ID:</strong> <code>' + escapeHtml(be.supersedes_receipt_id) + '</code></div>');
      if (fractalSessionScope === '012_architect' && be.receipt_history && typeof be.receipt_history === 'object') {
        beParts.push('<div data-provisional-receipt-history="true"><strong>Superseded Provisional History:</strong> <code>' +
          escapeHtml(JSON.stringify(be.receipt_history)) + '</code></div>');
      }
      if (be.sealed_packet_sha256) beParts.push('<div><strong>Sealed Packet SHA-256:</strong> <code>' + escapeHtml(be.sealed_packet_sha256) + '</code></div>');
      if (be.verifier_artifact_sha256) beParts.push('<div><strong>Verifier SHA-256:</strong> <code>' + escapeHtml(be.verifier_artifact_sha256) + '</code></div>');
      if (be.missing_capability_reason) beParts.push('<div><strong>Capability Gap / Blocker:</strong> ' + escapeHtml(be.missing_capability_reason) + '</div>');
      if (be.summary) beParts.push('<div><strong>Summary:</strong> ' + escapeHtml(be.summary) + '</div>');
      if (be.what_it_does) beParts.push('<div><strong>Verified Behavior:</strong> ' + escapeHtml(be.what_it_does) + '</div>');
      if (Array.isArray(be.schema_errors) && be.schema_errors.length) {
        beParts.push('<div><strong>Schema Violations:</strong><ul>' + be.schema_errors.map(function(se) {
          return '<li><code>' + escapeHtml(se) + '</code></li>';
        }).join('') + '</ul></div>');
      }
      if (Array.isArray(be.evaluated_modules) && be.evaluated_modules.length) {
        beParts.push('<div><strong>Evaluated Modules:</strong> ' + escapeHtml(be.evaluated_modules.join(', ')) + '</div>');
      }
      if (Array.isArray(be.models) && be.models.length) {
        beParts.push('<div><strong>Host Models:</strong><ul>' + be.models.map(function(m) {
          return '<li><code>' + escapeHtml(m) + '</code></li>';
        }).join('') + '</ul></div>');
      }
      if (Array.isArray(be.supported_claims) && be.supported_claims.length) {
        beParts.push('<div><strong>Supported Claims:</strong><ul>' + be.supported_claims.map(function(c) {
          return '<li>' + escapeHtml(c) + '</li>';
        }).join('') + '</ul></div>');
      }
      if (Array.isArray(be.missed_facts) && be.missed_facts.length) {
        beParts.push('<div><strong>Missed Facts:</strong><ul>' + be.missed_facts.map(function(c) {
          return '<li>' + escapeHtml(c) + '</li>';
        }).join('') + '</ul></div>');
      }
      if (Array.isArray(be.corrections_summary) && be.corrections_summary.length) {
        beParts.push('<div><strong>Verifier Corrections:</strong><ul>' + be.corrections_summary.map(function(c) {
          return '<li>' + escapeHtml(c) + '</li>';
        }).join('') + '</ul></div>');
      }
      if (beParts.length) {
        benchHtml = '<section class="fractal-leaf-section" data-benchmark-evidence="true"><h4>Benchmark &amp; Revision Evidence</h4><div class="fractal-kv-grid">' + beParts.join('') + '</div></section>';
      }
    }

    // Typed relationships (calls, reads_from, evaluates, runs_through, produces_receipt, verified_by, imports_tiles, collection_refs) + Inbound callers
    var typedHtml = '';
    var inboundMap = { called_by: [], used_by: [], evaluated_by: [] };
    if (client && typeof client.getTypedNeighbors === 'function') {
      var cOpts = fractalClientOpts();
      var neighborMap = client.getTypedNeighbors(fractalGraph, tileId, cOpts);
      inboundMap = typeof client.getInboundNeighbors === 'function'
        ? client.getInboundNeighbors(fractalGraph, tileId, cOpts)
        : inboundMap;
      var orderedEdgeFields = ['calls', 'reads_from', 'evaluates', 'runs_through', 'produces_receipt', 'verified_by', 'imports_tiles']
        .concat(tile.tile_kind === 'opus_series' ? [] : ['collection_refs']);
      var INBOUND_PILL_CAP = 24;
      var renderTargetPillHtml = function(t) {
        return '<button type="button" class="fractal-crosslink-pill" data-explode-tile="' + escapeAttr(t.tile_id) + '">' +
          escapeHtml(t.display_name || t.tile_id) + '</button>';
      };
      var typedRows = [];
      for (var ei = 0; ei < orderedEdgeFields.length; ei++) {
        var edgeName = orderedEdgeFields[ei];
        var targets = neighborMap[edgeName] || [];
        if (!targets.length) continue;
        typedRows.push(
          '<div class="fractal-typed-edge-row" data-typed-edge="' + escapeAttr(edgeName) + '">' +
            '<span class="fractal-typed-edge-label">' + escapeHtml(edgeName) + ':</span> ' +
            '<span class="fractal-crosslink-pills">' +
              targets.map(renderTargetPillHtml).join('') +
            '</span>' +
          '</div>'
        );
      }
      ['called_by', 'used_by', 'evaluated_by'].forEach(function(inName) {
        var inTargets = inboundMap[inName] || [];
        if (!inTargets.length) return;
        var visibleTargets = inTargets.slice(0, INBOUND_PILL_CAP);
        var remainingCount = inTargets.length - visibleTargets.length;
        var moreBtnHtml = remainingCount > 0
          ? '<button type="button" class="fractal-crosslink-pill fractal-more-callers-btn" data-more-callers-edge="' +
              escapeAttr(inName) + '" data-more-callers-count="' + escapeAttr(String(remainingCount)) +
              '">+' + escapeHtml(String(remainingCount)) + ' more callers</button>'
          : '';
        typedRows.push(
          '<div class="fractal-typed-edge-row" data-typed-edge="' + escapeAttr(inName) + '" data-total-targets="' + escapeAttr(String(inTargets.length)) + '">' +
            '<span class="fractal-typed-edge-label">' + escapeHtml(inName) + ':</span> ' +
            '<span class="fractal-crosslink-pills">' +
              visibleTargets.map(renderTargetPillHtml).join('') +
              moreBtnHtml +
            '</span>' +
          '</div>'
        );
      });
      if (typedRows.length) {
        typedHtml = '<section class="fractal-leaf-section" data-typed-relationships="true"><h4>Typed Dependencies, Evidence &amp; Callers</h4>' + typedRows.join('') + '</section>';
      }
    }

    // Domain overrides (WikiTube, Akiya, AutoPost license)
    var overrideHtml = '';
    if (domOverride.override_type === 'wikitube_playlist' ||
        (tile.tile_kind === 'wikitube_stream' && (Array.isArray(payload.ordered_segments) || client.getChildTileIds(fractalGraph, tileId, fractalClientOpts()).length > 0))) {
      overrideHtml = '<section class="fractal-leaf-section"><h4>WikiTube Autoplay</h4>' +
        '<button type="button" class="fractal-wikitube-start-btn" data-wikitube-start="' + escapeAttr(tileId) + '">Play WikiTube</button>' +
      '</section>';
    } else if (domOverride.override_type === 'akiya_property') {
      var avail = payload.availability || {};
      var akiyaUrl = safeHttpUrl(payload.source_url);
      overrideHtml = '<section class="fractal-leaf-section"><h4>Akiya Property Override</h4>' +
        '<div>Price: ' + escapeHtml(payload.price_jpy != null ? ('¥' + Number(payload.price_jpy).toLocaleString('en-US')) : 'Negotiable / Unknown') + '</div>' +
        '<div>Land: ' + escapeHtml(String(payload.land_area_m2 ?? 'unknown')) + ' m² · Building: ' + escapeHtml(String(payload.building_area_m2 ?? 'unknown')) + ' m²</div>' +
        '<div>Availability: ' + escapeHtml(avail.source_status || 'unknown') + ' (broker confirmed: ' + escapeHtml(String(!!avail.broker_availability_confirmed)) + ') · Checked: ' + escapeHtml(payload.last_checked || '') + '</div>' +
        '<div>1/6 Land Tax Shield: ' + escapeHtml(payload.land_tax_1_6_shield_status || 'unknown') + ' · 2027 Inheritance: ' + escapeHtml(payload.inheritance_reg_2027_status || 'unknown') + '</div>' +
        (akiyaUrl ? '<a href="' + escapeAttr(akiyaUrl) + '" target="_blank" rel="noopener noreferrer">Open source listing ↗</a>' : '') +
      '</section>';
    } else if (domOverride.override_type === 'autopost_license') {
      overrideHtml = '<section class="fractal-leaf-section"><h4>Licensable Engine Override</h4>' +
        '<div>License tier: ' + escapeHtml(payload.license_tier || '') + ' · Consumers: ' + escapeHtml(String(payload.consuming_fractals_count || 0)) + '</div>' +
        '<div>Channels: ' + escapeHtml((payload.supported_channels || []).join(', ')) + '</div>' +
      '</section>';
    }

    var crossLinks = (tile.dag_edges && Array.isArray(tile.dag_edges.cross_links)) ? tile.dag_edges.cross_links : [];
    var crossLinksHtml = crossLinks.length
      ? '<section class="fractal-leaf-section"><h4>Cross-Links</h4><div class="fractal-crosslink-pills">' +
        crossLinks.filter(function(cid) {
          return fractalTiles[cid] && (fractalAllowArchitect || client.isPublicTile(fractalTiles[cid]));
        }).map(function(cid) {
          return '<button type="button" class="fractal-crosslink-pill" data-explode-tile="' + escapeAttr(cid) + '">' +
            escapeHtml(fractalTiles[cid].display_name || cid) + '</button>';
        }).join('') + '</div></section>'
      : '';

    var leafVerdictBadge = statusSurface
      ? ('<span class="fractal-verdict-badge" data-verdict-badge="' + escapeAttr(statusSurface.verdictSurface) + '">' +
          escapeHtml(statusSurface.verdictSurface + (statusSurface.decisionLifecycle === 'PROVISIONAL' ? ' · PROVISIONAL' : '')) + '</span>')
      : '';

    var leafFoundupKind = (client && typeof client.deriveFoundupKind === 'function')
      ? client.deriveFoundupKind(tile)
      : ((meta.foundup_kind === 'application' || meta.foundup_kind === 'card') ? meta.foundup_kind : 'tool');
    var leafKindChipLabel = leafFoundupKind === 'card' ? 'CARD' : (leafFoundupKind === 'application' ? 'APP' : 'TOOL');
    var leafKindChipHtml = '<span class="fractal-kind-chip fractal-kind-' + escapeAttr(leafFoundupKind) +
      '" data-foundup-kind="' + escapeAttr(leafFoundupKind) + '">' + leafKindChipLabel + '</span>';
    var leafMediaStatus = (client && typeof client.deriveElementMediaStatus === 'function')
      ? client.deriveElementMediaStatus(tile, currentFractalElementMode)
      : { mode: currentFractalElementMode, state: 'snapshot_ready', available: true, label: 'Local snapshot' };
    var leafMediaBannerHtml = '<div class="fractal-leaf-media-status fractal-media-' + escapeAttr(leafMediaStatus.state) +
      '" data-leaf-media-status="' + escapeAttr(leafMediaStatus.state) + '" data-element-mode="' + escapeAttr(currentFractalElementMode) + '">' +
      escapeHtml(leafMediaStatus.label) + '</div>';

    var documentReaderHtml = '';
    var cleanPrimaryBodyHtml = '';
    var cleanSecondaryDocMetaHtml = '';
    var cleanHeaderChapterNavHtml = '';
    if (isDocumentReaderTile(tile, tileId)) {
      var docRepoPath = (tile.action_target && tile.action_target.repo_path) ||
        (srcInfo && (srcInfo.repo_path || srcInfo.path)) || '';
      var parsedUrlMeta = parseRevisionAndLinesFromUrl(
        (tile.action_target && tile.action_target.primary_url) || (srcInfo && (srcInfo.source_url || srcInfo.url)) || ''
      );
      var docRevision = (srcInfo && (srcInfo.source_revision || srcInfo.revision)) ||
        (fractalGraph && fractalGraph.source_revision) ||
        (fractalSourceFileIndex && fractalSourceFileIndex.source_revision) ||
        parsedUrlMeta.revision || '';
      var docLineStart = Number.isFinite(Number(meta.start_line)) ? Number(meta.start_line)
        : (srcInfo && Number.isFinite(Number(srcInfo.line_start)) ? Number(srcInfo.line_start) : parsedUrlMeta.lineStart);
      var docLineEnd = Number.isFinite(Number(meta.end_line)) ? Number(meta.end_line)
        : (srcInfo && Number.isFinite(Number(srcInfo.line_end)) ? Number(srcInfo.line_end) : parsedUrlMeta.lineEnd);
      var docLineRange = (docLineStart && docLineEnd)
        ? ('L' + docLineStart + '-L' + docLineEnd)
        : (docLineStart ? ('L' + docLineStart) : '');

      var embeddedDoc = docRepoPath ? lookupEmbeddedBlob(docRepoPath) : null;
      if (!docRevision && embeddedDoc && embeddedDoc.revision) {
        docRevision = String(embeddedDoc.revision);
      }
      var docShortSha = docRevision ? String(docRevision).slice(0, 9) : 'local';

      var rawDocMarkdown = '';
      var docContentSource = 'unavailable';
      if (embeddedDoc && typeof embeddedDoc.text === 'string') {
        var fullDocLines = embeddedDoc.text.split(/\r?\n/);
        if (docLineStart && docLineStart >= 1) {
          var sliceEnd = (docLineEnd && docLineEnd >= docLineStart) ? docLineEnd : fullDocLines.length;
          rawDocMarkdown = fullDocLines.slice(docLineStart - 1, sliceEnd).join('\n');
        } else {
          rawDocMarkdown = embeddedDoc.text;
        }
        docContentSource = 'embedded_blob';
      } else if (typeof meta.chapter_excerpt === 'string' && meta.chapter_excerpt.trim()) {
        rawDocMarkdown = meta.chapter_excerpt;
        docContentSource = 'chapter_excerpt';
      }

      var isCaDocTile = isClassActionTile(tileId) && !!meta.doc_id;
      var caActionsBarHtml = '';
      var caSupersededHtml = '';
      var caSectionsNavHtml = '';
      if (isCaDocTile) {
        var requestedRev = opts.requestedEditionRevision || activeRequestedEditionRevision || null;
        var currentEditionRev = String(meta.edition_revision || docRevision || 'current');
        var isSuperseded = !!(requestedRev && meta.edition_revision && requestedRev !== meta.edition_revision);
        var chosenSection = opts.sectionAnchor ||
          (activeReadingAnchor && activeReadingAnchor.docId === meta.doc_id && activeReadingAnchor.sectionAnchor) ||
          (Array.isArray(meta.sections) && meta.sections.length ? meta.sections[0].section_anchor : null);
        var caller = navigationStack[navigationStack.length - 1];
        var callerTile = caller && fractalTiles[caller.tileId];
        var caseContext = opts.caseId || (callerTile && callerTile.metadata && callerTile.metadata.classaction_case_id) ||
          (activeReadingAnchor && activeReadingAnchor.tileId === tileId && activeReadingAnchor.caseId);
        activeReadingAnchor = {
          tileId: tileId,
          caseId: Array.isArray(meta.applicable_case_ids) && meta.applicable_case_ids.includes(caseContext) ? caseContext : meta.primary_case_id || null,
          docId: meta.doc_id,
          editionRevision: currentEditionRev,
          sectionAnchor: chosenSection,
          scrollOffset: Number.isFinite(Number(opts.scrollOffset)) ? Number(opts.scrollOffset) : (leafReturnScroll ? leafReturnScroll.scrollTop : 0)
        };
        if (isSuperseded) {
          caSupersededHtml =
            '<div class="fractal-evidence-banner" data-ca-superseded-warning="true" role="status">' +
              'Superseded edition warning: anchored reaction referenced <code>' + escapeHtml(requestedRev) +
              '</code>; displaying current edition <code>' + escapeHtml(currentEditionRev) + '</code>.' +
            '</div>';
        }
        if (Array.isArray(meta.sections) && meta.sections.length) {
          caSectionsNavHtml =
            '<div class="fractal-reader-nav" data-ca-sections="true">' +
              meta.sections.map(function(sec) {
                var isCurSec = sec.section_anchor === chosenSection;
                return '<button type="button" class="fractal-reader-chapter-link' + (isCurSec ? ' is-current' : '') +
                  '" data-ca-section-anchor="' + escapeAttr(sec.section_anchor) + '" aria-pressed="' + (isCurSec ? 'true' : 'false') + '">' +
                  escapeHtml(sec.heading || sec.section_anchor) + '</button>';
              }).join('') +
            '</div>';
        }
        caActionsBarHtml =
          '<div class="fractal-ca-reader-actions" data-ca-reader-actions="true">' +
            '<span class="fractal-badge-green" data-ca-edition-rev="' + escapeAttr(currentEditionRev) + '">' +
              'Research summary' + (meta.as_of_date ? ' · ' + escapeHtml(meta.as_of_date) : '') +
            '</span>' +
            '<button type="button" class="fractal-crosslink-pill" data-ca-switch-videos="' + escapeAttr(tileId) + '">Switch to Videos</button>' +
            '<button type="button" class="fractal-crosslink-pill" data-ca-canvas-toggle="true">' +
              (fractalCanvasMode === 'fullscreen' ? 'Split View' : 'Full Screen') +
            '</button>' +
            classActionReactLink(activeReadingAnchor) +
            '<button type="button" class="fractal-crosslink-pill" data-ca-reader-back="true">&larr; Back</button>' +
          '</div>';
      }

      var chCtx = resolveDocumentChapterContext(tile, tileId);
      var chapterNavParts = [];
      if (chCtx.prevChapterId) {
        var prevTile = fractalTiles[chCtx.prevChapterId];
        chapterNavParts.push(
          '<button type="button" class="fractal-reader-nav-btn" data-reader-prev-chapter="true" data-explode-tile="' +
            escapeAttr(chCtx.prevChapterId) + '" title="' + escapeAttr((prevTile && prevTile.display_name) || chCtx.prevChapterId) + '">← Prev</button>'
        );
      }
      if (chCtx.parentDocumentTileId) {
        chapterNavParts.push(
          '<button type="button" class="fractal-reader-nav-btn fractal-reader-parent-btn" data-reader-parent-doc="true" data-explode-tile="' +
            escapeAttr(chCtx.parentDocumentTileId) + '">↑ ' + escapeHtml(chCtx.parentDocumentTitle || 'Document Index') + '</button>'
        );
      }
      if (chCtx.nextChapterId) {
        var nextTile = fractalTiles[chCtx.nextChapterId];
        chapterNavParts.push(
          '<button type="button" class="fractal-reader-nav-btn" data-reader-next-chapter="true" data-explode-tile="' +
            escapeAttr(chCtx.nextChapterId) + '" title="' + escapeAttr((nextTile && nextTile.display_name) || chCtx.nextChapterId) + '">Next →</button>'
        );
      }

      var indexListChapters = chCtx.childChapters.length ? chCtx.childChapters : chCtx.siblingChapters;
      var chapterIndexHtml = '';
      if (indexListChapters.length) {
        chapterIndexHtml =
          '<nav class="fractal-reader-chapter-index" data-chapter-index="true" aria-label="Document chapters">' +
            indexListChapters.map(function(cid, idx) {
              var ct = fractalTiles[cid];
              var isCurrent = cid === tileId;
              var chLabel = (ct && ct.display_name) || ('Chapter ' + (idx + 1));
              return '<button type="button" class="fractal-reader-chapter-link' + (isCurrent ? ' is-current' : '') +
                '" data-chapter-jump="' + escapeAttr(cid) + '" data-explode-tile="' + escapeAttr(cid) + '"' +
                (isCurrent ? ' aria-current="true"' : '') + '>' + escapeHtml(chLabel) + '</button>';
            }).join('') +
          '</nav>';
      }

      var docBodyHtml = rawDocMarkdown
        ? '<div class="fractal-reader-body" data-document-body="true" data-content-source="' + escapeAttr(docContentSource) + '">' +
            renderSafeMarkdown(rawDocMarkdown) +
          '</div>'
        : '<div class="fractal-reader-unavailable" data-reader-unavailable="true">' +
            'Local blob text is not embedded for <code>' + escapeHtml(docRepoPath || tileId) + '</code> in this offline snapshot.' +
          '</div>';
      if (isCaDocTile && Array.isArray(meta.sections)) {
        docBodyHtml = '<div class="fractal-reader-body" data-document-body="true">' + meta.sections.map(function(section) {
          return '<section data-ca-passage="' + escapeAttr(section.section_anchor) + '"><h3>' + escapeHtml(section.heading) +
            '</h3>' + renderSafeMarkdown(section.body) + '</section>';
        }).join('') + '</div>';
        if (meta.source_citations?.length) {
          docBodyHtml += '<details class="fractal-reader-body"><summary>Sources cited</summary><ul>' +
            meta.source_citations.map(function(citation) {
              var url = safeHttpUrl(citation);
              return '<li>' + (url ? '<a href="' + escapeAttr(url) + '" target="_blank" rel="noopener noreferrer">' +
                escapeHtml(new URL(url).hostname) + '</a>' : escapeHtml(citation)) + '</li>';
            }).join('') + '</ul></details>';
        }
      }

      if (chCtx.prevChapterId) {
        cleanHeaderChapterNavHtml += '<button type="button" class="fractal-canvas-step-btn" data-reader-prev-chapter="true" data-explode-tile="' +
          escapeAttr(chCtx.prevChapterId) + '" aria-label="Previous chapter">←</button>';
      }
      if (chCtx.nextChapterId) {
        cleanHeaderChapterNavHtml += '<button type="button" class="fractal-canvas-step-btn" data-reader-next-chapter="true" data-explode-tile="' +
          escapeAttr(chCtx.nextChapterId) + '" aria-label="Next chapter">→</button>';
      }
      cleanPrimaryBodyHtml =
        '<section class="fractal-document-reader fractal-document-reader-primary" data-document-reader="true">' +
          caSupersededHtml +
          caActionsBarHtml +
          caSectionsNavHtml +
          docBodyHtml +
        '</section>';
      cleanSecondaryDocMetaHtml =
        '<div class="fractal-reader-meta">' +
          '<span class="fractal-reader-rev" data-reader-revision="' + escapeAttr(docShortSha) + '">@ ' + escapeHtml(docShortSha) + '</span>' +
          (docRepoPath ? '<code class="fractal-reader-path" data-reader-repo-path="' + escapeAttr(docRepoPath) + '">' + escapeHtml(docRepoPath) + '</code>' : '') +
          (docLineRange ? '<span class="fractal-reader-lines" data-reader-lines="' + escapeAttr(docLineRange) + '">' + escapeHtml(docLineRange) + '</span>' : '') +
          (chCtx.currentIndex >= 0 ? '<span class="fractal-reader-chapter-pos">Chapter ' + (chCtx.currentIndex + 1) + ' of ' + chCtx.siblingChapters.length + '</span>' : '') +
        '</div>' +
        chapterIndexHtml;

      documentReaderHtml =
        '<section class="fractal-leaf-section fractal-document-reader" data-document-reader="true">' +
          '<div class="fractal-reader-header">' +
            '<h4>In-Mall Document Reader</h4>' +
            '<span class="fractal-reader-rev" data-reader-revision="' + escapeAttr(docShortSha) + '">@ ' + escapeHtml(docShortSha) + '</span>' +
          '</div>' +
          '<div class="fractal-reader-meta">' +
            (docRepoPath ? '<code class="fractal-reader-path" data-reader-repo-path="' + escapeAttr(docRepoPath) + '">' + escapeHtml(docRepoPath) + '</code>' : '') +
            (docLineRange ? '<span class="fractal-reader-lines" data-reader-lines="' + escapeAttr(docLineRange) + '">' + escapeHtml(docLineRange) + '</span>' : '') +
            (chCtx.currentIndex >= 0 ? '<span class="fractal-reader-chapter-pos">Chapter ' + (chCtx.currentIndex + 1) + ' of ' + chCtx.siblingChapters.length + '</span>' : '') +
          '</div>' +
          (chapterNavParts.length ? '<div class="fractal-reader-nav">' + chapterNavParts.join('') + '</div>' : '') +
          chapterIndexHtml +
          docBodyHtml +
        '</section>';
    }

    if (fractalCleanCanvas) {
      var showQuietMediaNotice = (leafFoundupKind === 'application' && !leafMediaStatus.available && currentFractalElementMode !== 'cards');
      var caWorkflowDrawerHtml = buildClassActionWorkflowHtml(tile, tileId, opts);
      var primaryContentHtml = caWorkflowDrawerHtml || cleanPrimaryBodyHtml || overrideHtml || sourceInspectHtml || '';
      var secondarySourceHtml = (primaryContentHtml === sourceInspectHtml) ? '' : sourceInspectHtml;
      var secondaryOverrideHtml = (primaryContentHtml === overrideHtml) ? '' : overrideHtml;
      fractalLeafSurfaceEl.innerHTML =
        '<div class="fractal-leaf-header fractal-canvas-compact-header">' +
          buildStageDragHandleHtml() +
          '<h3 class="fractal-leaf-title">' + escapeHtml(tile.display_name || tileId) + '</h3>' +
          buildStageActionsHtml(cleanHeaderChapterNavHtml, 'Close content stage') +
        '</div>' +
        (meta.english_title ? '<p class="fractal-leaf-subtitle">' + escapeHtml(meta.english_title) + '</p>' : '') +
        (showQuietMediaNotice ? leafMediaBannerHtml : '') +
        '<div class="fractal-canvas-primary-body" data-canvas-primary-body="true">' +
          primaryContentHtml +
        '</div>' +
        '<details class="fractal-canvas-details" data-canvas-details="true">' +
          '<summary>Details, Source &amp; Links</summary>' +
          '<div class="fractal-leaf-meta"><code>' + escapeHtml(tileId) + '</code> · ' + escapeHtml(tile.tile_kind || '') + '</div>' +
          evidenceBadgeHtml +
          primaryLinkHtml +
          cleanSecondaryDocMetaHtml +
          secondarySourceHtml +
          destHtml +
          secondaryOverrideHtml +
          regHtml +
          benchHtml +
          glassHtml +
          typedHtml +
          crossLinksHtml +
        '</details>';
    } else {
      fractalLeafSurfaceEl.innerHTML =
        '<div class="fractal-leaf-header">' +
          '<span class="fractal-state-badge fractal-badge-' + escapeAttr(stateSlug) + '">' + escapeHtml(state + ' ' + stateLabel) + '</span>' +
          leafKindChipHtml +
          leafVerdictBadge +
          buildStageActionsHtml('', 'Close content canvas') +
        '</div>' +
        '<h3 class="fractal-leaf-title">' + escapeHtml(tile.display_name || tileId) + '</h3>' +
        (meta.english_title ? '<p class="fractal-leaf-subtitle">' + escapeHtml(meta.english_title) + '</p>' : '') +
        '<div class="fractal-leaf-meta"><code>' + escapeHtml(tileId) + '</code> · ' + escapeHtml(tile.tile_kind || '') + '</div>' +
        leafMediaBannerHtml +
        evidenceBadgeHtml +
        primaryLinkHtml +
        documentReaderHtml +
        sourceInspectHtml +
        destHtml +
        overrideHtml +
        regHtml +
        benchHtml +
        glassHtml +
        typedHtml +
        crossLinksHtml;
    }

    mountFractalLeafInline(tileId);
    fractalLeafSurfaceEl.hidden = false;
    renderFractalNavChrome();
    if (typeof fractalLeafSurfaceEl.scrollIntoView === 'function' && opts.preserveReturnScroll !== true) {
      try {
        fractalLeafSurfaceEl.scrollIntoView({ block: 'nearest' });
      } catch (_e) {}
    }

    if (tileSourceFiles) {
      var sfListEl = fractalLeafSurfaceEl.querySelector('[data-source-file-list]');
      var sfFilterEl = fractalLeafSurfaceEl.querySelector('[data-source-file-filter]');
      if (sfFilterEl && typeof opts.preserveFilterValue === 'string' && opts.preserveFilterValue) {
        sfFilterEl.value = opts.preserveFilterValue;
      }
      var sfCountEl = fractalLeafSurfaceEl.querySelector('[data-source-file-count]');
      var sfShowAllBtn = fractalLeafSurfaceEl.querySelector('[data-source-file-show-all]');
      var sfShort = tileSourceFiles.sourceRevision ? tileSourceFiles.sourceRevision.slice(0, 9) : 'rev';
      var sfShowAll = false;

      var renderSourceFilesList = function() {
        if (!sfListEl) return;
        var q = sfFilterEl ? String(sfFilterEl.value || '').trim().toLowerCase() : '';
        var matched = q
          ? tileSourceFiles.files.filter(function(f) {
              return f.relativePath.toLowerCase().indexOf(q) !== -1 || f.fullPath.toLowerCase().indexOf(q) !== -1;
            })
          : tileSourceFiles.files;
        var cap = (q || sfShowAll) ? matched.length : Math.min(50, matched.length);
        var shown = matched.slice(0, cap);

        var rowsHtml = shown.map(function(f) {
          var isSel = selectedSourceFilePath === f.fullPath;
          return '<li class="fractal-source-file-item' + (isSel ? ' is-selected' : '') + '" data-source-file-item="' + escapeAttr(f.fullPath) + '">' +
            '<button type="button" class="fractal-source-file-select" data-source-file-select="' + escapeAttr(f.fullPath) + '" aria-pressed="' + (isSel ? 'true' : 'false') + '"><code>' + escapeHtml(f.relativePath) + '</code></button>' +
            (f.url
              ? '<a class="fractal-source-file-open" data-source-file-link="true" data-source-file-path="' + escapeAttr(f.fullPath) + '" href="' + escapeAttr(f.url) + '" target="_blank" rel="noopener noreferrer">Open @ ' + escapeHtml(sfShort) + ' ↗</a>'
              : '') +
          '</li>';
        });

        if (!q && tileSourceFiles.metadataOnlyFiles.length) {
          tileSourceFiles.metadataOnlyFiles.forEach(function(mp) {
            rowsHtml.push(
              '<li class="fractal-source-file-item is-metadata-only" data-metadata-only-path="' + escapeAttr(mp) + '">' +
                '<code>' + escapeHtml(mp) + '</code>' +
                '<span class="fractal-source-meta-badge">METADATA_ONLY_PRIVATE</span>' +
              '</li>'
            );
          });
        }
        if (!q && tileSourceFiles.gitlinks.length) {
          tileSourceFiles.gitlinks.forEach(function(gl) {
            rowsHtml.push(
              '<li class="fractal-source-file-item is-gitlink" data-gitlink-path="' + escapeAttr(gl.path) + '">' +
                '<code>' + escapeHtml(gl.path) + '</code>' +
                '<span class="fractal-source-meta-badge">GITLINK @ ' + escapeHtml((gl.commit_sha || '').slice(0, 9)) + '</span>' +
              '</li>'
            );
          });
        }

        if (!rowsHtml.length) {
          sfListEl.innerHTML = '<li class="fractal-source-file-empty">No mapped files match filter.</li>';
        } else {
          sfListEl.innerHTML = rowsHtml.join('');
        }

        if (sfCountEl) {
          sfCountEl.textContent = q
            ? (matched.length + ' / ' + tileSourceFiles.fileCount + ' files')
            : (tileSourceFiles.fileCount + ' files');
        }
        if (sfShowAllBtn) {
          var hasMore = !q && !sfShowAll && matched.length > cap;
          sfShowAllBtn.hidden = !hasMore;
          if (hasMore) {
            sfShowAllBtn.textContent = 'Show all ' + matched.length + ' files';
          }
        }

        sfListEl.querySelectorAll('[data-source-file-select]').forEach(function(btn) {
          btn.addEventListener('click', function() {
            selectSourceFile(btn.dataset.sourceFileSelect);
          });
        });
      };

      renderSourceFilesList();
      if (selectedSourceFilePath) {
        selectSourceFile(selectedSourceFilePath);
      }
      if (sfFilterEl) {
        sfFilterEl.addEventListener('input', renderSourceFilesList);
      }
      if (sfShowAllBtn) {
        sfShowAllBtn.addEventListener('click', function() {
          sfShowAll = true;
          renderSourceFilesList();
        });
      }
    }

    bindStageHeaderControls();
    function bindLeafJumpButtons(scopeEl) {
      if (!scopeEl) return;
      scopeEl.querySelectorAll('[data-explode-tile]').forEach(function(btn) {
        btn.addEventListener('click', function() {
          var targetId = btn.dataset.explodeTile;
          var targetTile = targetId ? fractalTiles[targetId] : null;
          if (fractalCleanCanvas && targetTile &&
              !client.isParentCube(fractalGraph, targetId, fractalClientOpts()) &&
              targetTile.parent_tile_id === currentFocusTileId) {
            openLeafSurface(targetId, { preserveReturnScroll: true });
            return;
          }
          explodeTile(targetId, { fromLeafDrawer: true });
        });
      });
    }
    bindLeafJumpButtons(fractalLeafSurfaceEl);
    fractalLeafSurfaceEl.querySelectorAll('[data-more-callers-edge]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        var edgeKey = btn.dataset.moreCallersEdge;
        var list = (inboundMap && inboundMap[edgeKey]) || [];
        var rowEl = btn.closest('.fractal-typed-edge-row');
        var pillsEl = rowEl && rowEl.querySelector('.fractal-crosslink-pills');
        if (pillsEl && list.length) {
          pillsEl.innerHTML = list.map(function(t) {
            return '<button type="button" class="fractal-crosslink-pill" data-explode-tile="' + escapeAttr(t.tile_id) + '">' +
              escapeHtml(t.display_name || t.tile_id) + '</button>';
          }).join('');
          bindLeafJumpButtons(pillsEl);
        }
      });
    });
    fractalLeafSurfaceEl.querySelectorAll('[data-wikitube-start]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        startWikiTubePlaylist(fractalTiles[btn.dataset.wikitubeStart]);
      });
    });
    var switchVidBtn = fractalLeafSurfaceEl.querySelector('[data-ca-switch-videos]');
    if (switchVidBtn) {
      bindClassActionReact(fractalLeafSurfaceEl, resolveClassActionScope(tileId));
      switchVidBtn.addEventListener('click', function() {
        enterVideoLaneView(switchVidBtn.dataset.caSwitchVideos);
      });
    } else if (isClassActionTile(tileId)) {
      bindClassActionReact(fractalLeafSurfaceEl, resolveClassActionScope(tileId));
    }
    var leafCanvasToggle = fractalLeafSurfaceEl.querySelector('[data-ca-canvas-toggle]');
    if (leafCanvasToggle) {
      leafCanvasToggle.addEventListener('click', function() {
        var nextMode = fractalCanvasMode === 'fullscreen' ? 'docked' : 'fullscreen';
        setCanvasMode(nextMode);
        openLeafSurface(tileId, Object.assign({}, opts, { skipSave: true, preserveReturnScroll: true }));
      });
    }
    var caSignInBtn = fractalLeafSurfaceEl.querySelector('[data-ca-signin-cta]');
    if (caSignInBtn) {
      caSignInBtn.addEventListener('click', function() {
        var returnTo = opts.caReturnTo || (typeof window !== 'undefined' && window.location ? window.location.href : '/member/?foundup=classaction&fractal=1');
        if (window.classActionResearch && typeof window.classActionResearch.signInFromReader === 'function') {
          window.classActionResearch.signInFromReader(returnTo);
        } else if (typeof window !== 'undefined' && window.location) {
          window.location.href = '/?signin=required&returnTo=' + encodeURIComponent(returnTo);
        }
      });
    }
    var caLaunchSubmitBtn = fractalLeafSurfaceEl.querySelector('[data-ca-launch-submit]');
    if (caLaunchSubmitBtn) {
      caLaunchSubmitBtn.addEventListener('click', function() {
        var entityInput = fractalLeafSurfaceEl.querySelector('[data-ca-launch-entity]');
        var statusEl = fractalLeafSurfaceEl.querySelector('[data-ca-launch-status]');
        var entity = entityInput ? String(entityInput.value || '').trim() : '';
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = entity
            ? ('Queued "' + entity + '" for Red Dog Quarantine (CA-v1) & 0102 corroboration review — not yet a public filing.')
            : 'Enter a target entity name before submitting to Red Dog Quarantine (CA-v1).';
        }
      });
    }
    fractalLeafSurfaceEl.querySelectorAll('[data-ca-endorse-btn]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        var statusEl = fractalLeafSurfaceEl.querySelector('[data-ca-endorse-status]');
        var barOk = !!fractalLeafSurfaceEl.querySelector('[data-ca-bar-attest]')?.checked;
        var conflictOk = !!fractalLeafSurfaceEl.querySelector('[data-ca-nonadverse-attest]')?.checked;
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = (barOk && conflictOk)
            ? ('Recorded non-binding endorsement signal ("' + btn.dataset.caEndorseBtn + '"). Formal appointment remains strictly court-controlled.')
            : 'Check both Bar licensure and Non-Adverse conflict attestations first.';
        }
      });
    });
    var caDocSubmitBtn = fractalLeafSurfaceEl.querySelector('[data-ca-doc-submit]');
    if (caDocSubmitBtn) {
      caDocSubmitBtn.addEventListener('click', function() {
        var statusEl = fractalLeafSurfaceEl.querySelector('[data-ca-workflow-status]');
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = 'Citation queued for corroboration review (not yet published to open research).';
        }
      });
    }
    fractalLeafSurfaceEl.querySelectorAll('[data-ca-compute-pledge]').forEach(function(btn) {
      btn.addEventListener('click', function() {
        var statusEl = fractalLeafSurfaceEl.querySelector('[data-ca-workflow-status]');
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = 'Recorded ' + btn.dataset.caComputePledge + ' UPS compute pledge for research clustering.';
        }
      });
    });
    var caHarmSubmitBtn = fractalLeafSurfaceEl.querySelector('[data-ca-harm-submit]');
    if (caHarmSubmitBtn) {
      caHarmSubmitBtn.addEventListener('click', function() {
        var statusEl = fractalLeafSurfaceEl.querySelector('[data-ca-workflow-status]');
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = 'Eligibility signal logged for non-binding standing triage.';
        }
      });
    }
    var caFeedbackSubmitBtn = fractalLeafSurfaceEl.querySelector('[data-ca-feedback-submit]');
    if (caFeedbackSubmitBtn) {
      caFeedbackSubmitBtn.addEventListener('click', function() {
        var statusEl = fractalLeafSurfaceEl.querySelector('[data-ca-workflow-status]');
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = 'Feedback recorded for 0102 skill & UX review.';
        }
      });
    }
    var caBackBtn = fractalLeafSurfaceEl.querySelector('[data-ca-reader-back]');
    if (caBackBtn) {
      caBackBtn.addEventListener('click', function() {
        navigateBack();
      });
    }
    fractalLeafSurfaceEl.querySelectorAll('[data-ca-section-anchor]').forEach(function(secBtn) {
      secBtn.addEventListener('click', function() {
        var anchor = secBtn.dataset.caSectionAnchor;
        if (activeReadingAnchor) activeReadingAnchor.sectionAnchor = anchor;
        var passage = Array.from(fractalLeafSurfaceEl.querySelectorAll('[data-ca-passage]')).find(function(section) {
          return section.getAttribute('data-ca-passage') === anchor;
        });
        passage?.scrollIntoView?.({ block: 'nearest' });
        fractalLeafSurfaceEl.querySelectorAll('[data-ca-section-anchor]').forEach(function(other) {
          var isSel = other === secBtn;
          if (other.classList) other.classList.toggle('is-current', isSel);
          other.setAttribute('aria-pressed', isSel ? 'true' : 'false');
        });
      });
    });
    if (opts.skipSave !== true) {
      notifyFractalStateChanged();
    }
    return true;
  }

  function closeLeafSurface(opts) {
    opts = opts || {};
    parkFractalLeafSurface();
    activeLeafTileId = null;
    selectedSourceFilePath = null;
    fractalActiveVideoId = null;
    fractalWorkerSimActiveTileId = null;
    fractalActiveStageTitle = '';
    leafReturnScroll = null;
    fractalLeafExpanded = false;
    if (fractalCanvasMode === 'tucked' || fractalCanvasMode === 'fullscreen') {
      fractalCanvasMode = (fractalCanvasRestoreMode === 'floating' || fractalCanvasRestoreMode === 'docked')
        ? fractalCanvasRestoreMode
        : (getCanvasDeviceProfile() === 'desktop' ? 'floating' : 'docked');
    }
    if (tileField && typeof tileField.removeAttribute === 'function') {
      tileField.removeAttribute('data-canvas-open');
      if (fractalCleanCanvas) tileField.setAttribute('data-canvas-mode', fractalCanvasMode);
    }
    if (fractalLeafSurfaceEl) {
      if (fractalLeafSurfaceEl.classList) fractalLeafSurfaceEl.classList.remove('is-expanded');
      if (fractalLeafSurfaceEl.classList) fractalLeafSurfaceEl.classList.remove('is-dragging');
      if (typeof fractalLeafSurfaceEl.removeAttribute === 'function') {
        fractalLeafSurfaceEl.removeAttribute('aria-hidden');
      }
      if (fractalCleanCanvas) {
        fractalLeafSurfaceEl.setAttribute('data-canvas-mode', fractalCanvasMode);
      }
      fractalLeafSurfaceEl.hidden = true;
      fractalLeafSurfaceEl.innerHTML = '';
    }
    syncTuckHandle();
    if (opts.skipSave === false) {
      notifyFractalStateChanged();
    }
  }

  function setFractalLens(lens) {
    var client = getGraphClient();
    if (!fractalGraph || !client) return false;
    if (client.OPERATING_LENSES.indexOf(lens) === -1) return false;
    currentFractalLens = lens;
    if (lens !== 'ALL' && currentFocusTileId !== fractalRootTileId && !client.tileMatchesLens(fractalTiles[currentFocusTileId], lens)) {
      currentFocusTileId = fractalRootTileId;
    }
    renderFractalGrid();
    notifyFractalStateChanged();
    return true;
  }

  function getFractalLens() {
    return currentFractalLens;
  }

  function setFractalElementMode(mode) {
    if (!fractalGraph) return false;
    var client = getGraphClient();
    var allowed = (client && Array.isArray(client.ELEMENT_MODES)) ? client.ELEMENT_MODES : ELEMENT_MODES;
    if (allowed.indexOf(mode) === -1) return false;
    currentFractalElementMode = mode;
    renderFractalGrid();
    notifyFractalStateChanged();
    return true;
  }

  function getFractalElementMode() {
    return currentFractalElementMode;
  }

  function setFractalSort(sortOrder) {
    if (!fractalGraph) return false;
    if (sortOrder === 'scheduled_asc' && fractalSessionScope !== '012_architect') {
      throw new Error('Public projection violation: scheduled_asc sort is restricted to 012_architect scope');
    }
    if (['default', 'published_desc', 'published_asc', 'title_asc', 'category_asc', 'scheduled_asc'].indexOf(sortOrder) === -1) {
      sortOrder = 'default';
    }
    currentFractalSort = sortOrder;
    renderFractalGrid();
    notifyFractalStateChanged();
    return true;
  }

  function setFractalEditorialFilter(filter) {
    if (fractalSessionScope !== '012_architect') return false;
    if (['all', 'published', 'scheduled', 'draft', 'planned'].indexOf(filter) === -1) return false;
    currentFractalEditorialFilter = filter;
    renderFractalGrid();
    notifyFractalStateChanged();
    return true;
  }

  function applyVoiceOrTextIntent(rawInput, channel, options) {
    var normalizedChannel = channel === 'voice' ? 'voice' : 'text';
    var memberIntent = parseMemberMallSpokenIntent(rawInput);
    if (memberIntent.matched) {
      var reqRes = requestMemberMallCreate(Object.assign({}, options || {}, {
        utterance: rawInput,
        title: memberIntent.title,
        channel: normalizedChannel
      }));
      if (!reqRes.ok) {
        return {
          action: 'member_mall_denied',
          navigated: false,
          ok: false,
          error: reqRes.error,
          normalizedQuery: String(rawInput || '').trim().toLowerCase(),
          channel: normalizedChannel
        };
      }
      return {
        action: 'member_mall_confirm_required',
        navigated: false,
        ok: true,
        pending: true,
        alreadyExists: reqRes.alreadyExists,
        existingMallId: reqRes.existingMallId,
        token: reqRes.token,
        proposal: reqRes.proposal,
        normalizedQuery: String(rawInput || '').trim().toLowerCase(),
        channel: normalizedChannel
      };
    }

    if (pendingMemberMallRequest && typeof rawInput === 'string') {
      var trimmedLower = rawInput.trim().toLowerCase();
      if (/^(?:yes|confirm|confirm\s+create|create\s+it)$/.test(trimmedLower)) {
        var confRes = confirmMemberMallCreate(Object.assign({}, options || {}, {
          token: pendingMemberMallRequest.token
        }));
        return {
          action: confRes.ok ? (confRes.idempotent ? 'member_mall_idempotent' : 'member_mall_created') : 'member_mall_denied',
          navigated: !!confRes.ok,
          ok: !!confRes.ok,
          created: !!confRes.created,
          idempotent: !!confRes.idempotent,
          mall: confRes.mall || null,
          mallCount: confRes.mallCount || 0,
          error: confRes.error || null,
          normalizedQuery: trimmedLower,
          channel: normalizedChannel
        };
      }
      if (/^(?:no|cancel|stop|never\s*mind)$/.test(trimmedLower)) {
        var cancelRes = cancelMemberMallCreate(Object.assign({}, options || {}, {
          token: pendingMemberMallRequest.token
        }));
        return {
          action: cancelRes.ok ? 'member_mall_cancelled' : 'member_mall_denied',
          navigated: false,
          ok: !!cancelRes.ok,
          cancelled: !!cancelRes.cancelled,
          created: false,
          mallCount: cancelRes.mallCount || 0,
          error: cancelRes.error || null,
          normalizedQuery: trimmedLower,
          channel: normalizedChannel
        };
      }
    }

    var client = getGraphClient();
    if (!fractalGraph || !client) return { action: 'unavailable', navigated: false };
    var intent = client.resolveNavigationIntent(fractalGraph, rawInput, channel);

    if (intent.action === 'back') {
      var backRes = navigateBack();
      return Object.assign({}, intent, { navigated: !!backRes.ok });
    }
    if (intent.action === 'clear') {
      currentFractalQuery = '';
      renderFractalGrid();
      return Object.assign({}, intent, { navigated: true });
    }
    if (intent.action === 'no_match' || !intent.targetTileId) {
      currentFractalQuery = intent.normalizedQuery || '';
      renderFractalGrid();
      return Object.assign({}, intent, { navigated: false });
    }

    var expRes = explodeTile(intent.targetTileId, { targetLens: intent.lens || 'ALL' });
    return Object.assign({}, intent, { navigated: !!(expRes && expRes.ok) });
  }

  // ========== Persistent WikiTube Player & Blocked Recovery (§9.6) ==========

  function ensureWikiTubeMediaElement() {
    if (wikitubeMediaEl) return wikitubeMediaEl;
    if (typeof document === 'undefined' || typeof document.createElement !== 'function') return null;
    var video = document.createElement('video');
    video.className = 'fractal-wikitube-media';
    video.playsInline = true;
    video.setAttribute('playsinline', '');
    if (fractalWikiTubeBarEl) {
      fractalWikiTubeBarEl.appendChild(video);
    }
    wikitubeMediaEl = video;
    return video;
  }

  function attachWikiTubeMediaListeners(mediaEl) {
    if (!mediaEl || typeof mediaEl.addEventListener !== 'function') return;
    if (wikitubeMediaEl && wikitubeMediaEl !== mediaEl && wikitubeMediaEndedHandler && typeof wikitubeMediaEl.removeEventListener === 'function') {
      wikitubeMediaEl.removeEventListener('ended', wikitubeMediaEndedHandler);
    }
    if (wikitubeMediaEndedHandler && typeof mediaEl.removeEventListener === 'function') {
      mediaEl.removeEventListener('ended', wikitubeMediaEndedHandler);
    }
    wikitubeMediaEndedHandler = function() {
      if (wikitubeState.autoplayContinuous) {
        advanceWikiTubeSegment(false);
      } else {
        wikitubeState.playing = false;
        renderWikiTubeBar();
      }
    };
    mediaEl.addEventListener('ended', wikitubeMediaEndedHandler);
  }

  function resolveWikiTubeSegments(tileOrPayload) {
    if (!tileOrPayload || typeof tileOrPayload !== 'object') return null;
    var dom = tileOrPayload.domain_override_manifest;
    if (dom && dom.override_type === 'wikitube_playlist' && dom.payload && Array.isArray(dom.payload.ordered_segments)) {
      return {
        tileId: tileOrPayload.tile_id || null,
        title: tileOrPayload.display_name || 'WikiTube Playlist',
        autoplayContinuous: dom.payload.autoplay_continuous !== false,
        loopMode: dom.payload.loop_mode || 'sequence',
        segments: dom.payload.ordered_segments.slice()
      };
    }
    if (Array.isArray(tileOrPayload.ordered_segments)) {
      return {
        tileId: tileOrPayload.tile_id || null,
        title: tileOrPayload.title || tileOrPayload.display_name || 'WikiTube Playlist',
        autoplayContinuous: tileOrPayload.autoplay_continuous !== false,
        loopMode: tileOrPayload.loop_mode || 'sequence',
        segments: tileOrPayload.ordered_segments.slice()
      };
    }
    if (tileOrPayload.tile_id && Array.isArray(tileOrPayload.children_tile_ids) && tileOrPayload.children_tile_ids.length) {
      var segs = tileOrPayload.children_tile_ids.map(function(cid, idx) {
        var child = fractalTiles[cid];
        if (!child) return null;
        var m = child.metadata || {};
        return {
          segment_id: cid,
          sequence_index: idx,
          video_id: m.video_id || cid,
          title: child.display_name || m.title || cid,
          embed_url: m.embed_url || '',
          source_url: m.source_url || (child.action_target && child.action_target.primary_url) || ''
        };
      }).filter(Boolean);
      if (segs.length) {
        return {
          tileId: tileOrPayload.tile_id,
          title: tileOrPayload.display_name || tileOrPayload.tile_id,
          autoplayContinuous: true,
          loopMode: 'sequence',
          segments: segs
        };
      }
    }
    return null;
  }

  function renderWikiTubeBar() {
    if (!fractalWikiTubeBarEl) return;
    if (!wikitubeState.orderedSegments.length) {
      fractalWikiTubeBarEl.hidden = true;
      return;
    }
    fractalWikiTubeBarEl.hidden = false;
    fractalWikiTubeBarEl.classList.toggle('is-blocked', !!wikitubeState.blocked);
    fractalWikiTubeBarEl.classList.toggle('is-playing', !!wikitubeState.playing);

    var titleEl = fractalWikiTubeBarEl.querySelector('[data-wikitube-title]');
    var segEl = fractalWikiTubeBarEl.querySelector('[data-wikitube-segment]');
    var statusEl = fractalWikiTubeBarEl.querySelector('[data-wikitube-status]');
    var recoverBtn = fractalWikiTubeBarEl.querySelector('[data-wikitube-recover]');

    if (titleEl) titleEl.textContent = wikitubeState.playlistTitle || 'WikiTube';
    if (segEl) {
      var segTitle = wikitubeState.currentSegment ? (wikitubeState.currentSegment.title || wikitubeState.currentSegment.video_id || '') : '';
      segEl.textContent = (wikitubeState.currentIndex + 1) + '/' + wikitubeState.orderedSegments.length + ' · ' + segTitle;
    }
    if (statusEl) {
      statusEl.textContent = wikitubeState.blocked
        ? 'Playback paused by browser policy — tap Play video to continue.'
        : (wikitubeState.playing ? 'Playing' : 'Ready');
    }
    if (recoverBtn) {
      recoverBtn.hidden = !wikitubeState.blocked;
      recoverBtn.textContent = 'Play video';
    }
  }

  function playCurrentWikiTubeSegment() {
    var seg = wikitubeState.orderedSegments[wikitubeState.currentIndex];
    if (!seg) {
      wikitubeState.playing = false;
      return Promise.resolve(getWikiTubeState());
    }
    wikitubeState.currentSegment = seg;
    wikitubeState.playAttempts += 1;
    wikitubeState.blocked = false;
    wikitubeState.error = null;

    var mediaEl = wikitubeMediaEl || ensureWikiTubeMediaElement();
    if (mediaEl) {
      var segUrl = seg.embed_url || seg.source_url || '';
      try { mediaEl.src = segUrl; } catch (_e) {}
    }

    if (!mediaEl || typeof mediaEl.play !== 'function') {
      wikitubeState.playing = true;
      renderWikiTubeBar();
      return Promise.resolve(getWikiTubeState());
    }

    try {
      var playResult = mediaEl.play();
      if (playResult && typeof playResult.then === 'function') {
        return playResult.then(function(outcome) {
          if (outcome && outcome.blocked) {
            wikitubeState.playing = false;
            wikitubeState.blocked = true;
            wikitubeState.error = outcome.reason || 'NotAllowedError';
          } else {
            wikitubeState.playing = true;
            wikitubeState.blocked = false;
            wikitubeState.error = null;
          }
          renderWikiTubeBar();
          return getWikiTubeState();
        }).catch(function(err) {
          wikitubeState.playing = false;
          wikitubeState.blocked = true;
          wikitubeState.error = (err && (err.name || err.message)) || 'NotAllowedError';
          renderWikiTubeBar();
          return getWikiTubeState();
        });
      }
      if (playResult && playResult.blocked) {
        wikitubeState.playing = false;
        wikitubeState.blocked = true;
        wikitubeState.error = playResult.reason || 'NotAllowedError';
      } else {
        wikitubeState.playing = true;
        wikitubeState.blocked = false;
        wikitubeState.error = null;
      }
      renderWikiTubeBar();
      return Promise.resolve(getWikiTubeState());
    } catch (err) {
      wikitubeState.playing = false;
      wikitubeState.blocked = true;
      wikitubeState.error = (err && (err.name || err.message)) || 'NotAllowedError';
      renderWikiTubeBar();
      return Promise.resolve(getWikiTubeState());
    }
  }

  function advanceWikiTubeSegment(manual) {
    if (!wikitubeState.orderedSegments.length) return Promise.resolve(getWikiTubeState());
    var nextIdx = wikitubeState.currentIndex + 1;
    if (nextIdx >= wikitubeState.orderedSegments.length) {
      if (wikitubeState.loopMode === 'sequence' || manual) {
        nextIdx = 0;
      } else {
        wikitubeState.playing = false;
        renderWikiTubeBar();
        return Promise.resolve(getWikiTubeState());
      }
    }
    wikitubeState.currentIndex = nextIdx;
    wikitubeState.currentSegment = wikitubeState.orderedSegments[nextIdx];
    return playCurrentWikiTubeSegment();
  }

  function startWikiTubePlaylist(tileOrPayload, mediaElementOptional) {
    ensureFractalShellDOM();
    var resolved = resolveWikiTubeSegments(tileOrPayload);
    if (!resolved || !resolved.segments.length) {
      return Promise.resolve(Object.assign(getWikiTubeState(), { started: false, reason: 'no_segments' }));
    }

    var mediaEl = mediaElementOptional || ensureWikiTubeMediaElement();
    if (mediaEl) {
      attachWikiTubeMediaListeners(mediaEl);
      wikitubeMediaEl = mediaEl;
    }

    wikitubeState.activeTileId = resolved.tileId;
    wikitubeState.playlistTitle = resolved.title;
    wikitubeState.autoplayContinuous = resolved.autoplayContinuous;
    wikitubeState.loopMode = resolved.loopMode;
    wikitubeState.orderedSegments = resolved.segments;
    wikitubeState.currentIndex = 0;
    wikitubeState.currentSegment = resolved.segments[0];

    renderWikiTubeBar();
    return playCurrentWikiTubeSegment();
  }

  function recoverWikiTubePlayback() {
    if (!wikitubeState.orderedSegments.length) {
      return Promise.resolve(getWikiTubeState());
    }
    return playCurrentWikiTubeSegment();
  }

  function getWikiTubeState() {
    return {
      activeTileId: wikitubeState.activeTileId,
      playlistTitle: wikitubeState.playlistTitle,
      autoplayContinuous: wikitubeState.autoplayContinuous,
      loopMode: wikitubeState.loopMode,
      segmentCount: wikitubeState.orderedSegments.length,
      currentIndex: wikitubeState.currentIndex,
      currentSegment: wikitubeState.currentSegment ? Object.assign({}, wikitubeState.currentSegment) : null,
      playing: wikitubeState.playing,
      blocked: wikitubeState.blocked,
      error: wikitubeState.error,
      playAttempts: wikitubeState.playAttempts
    };
  }

  function isGuestResearch() {
    return fractalGraph && (fractalGraph.schema_version === 'classaction.guest_research.v1' ||
      fractalGraph.schema_version === 'mall.guest_directory.v1');
  }

  function classActionReactLink(scope) {
    var effectiveDocId = (scope && scope.docId) || (scope && scope.caseId ? 'TILE-DOC-00' : null);
    if (!effectiveDocId) return '';
    var isMember = Boolean(window.classActionResearch && window.classActionResearch.isMember());
    return isMember
      ? '<button type="button" class="fractal-crosslink-pill" data-ca-react-link="true">Record Video (60s AutoPost)</button>'
      : '<button type="button" class="fractal-crosslink-pill" data-ca-react-link="true">Sign in to Record Video</button>';
  }

  function bindClassActionReact(container, scope) {
    const control = container.querySelector('[data-ca-react-link]');
    var effectiveDocId = (scope && scope.docId) || (scope && scope.caseId ? 'TILE-DOC-00' : null);
    if (!control || !effectiveDocId) return;
    control.addEventListener('click', function() {
      const current = scope.tileId ? resolveClassActionScope(scope.tileId) :
        { ...scope, tileId: 'tile:classaction:' + effectiveDocId };
      if (!current.docId) current.docId = effectiveDocId;
      const handoff = buildClassActionReactHandoff(current);
      if (window.classActionResearch && window.classActionResearch.isMember()) {
        window.classActionResearch.startCapture(current, handoff);
      } else if (window.classActionResearch) {
        window.classActionResearch.signInFromReader(handoff.returnTo);
      } else {
        openLeafSurface('tile:classaction:TILE-PLUS-PROPOSE', {
          caGateReason: 'Sign in / Become a Member to record a 60-second AutoPost reaction.',
          caReturnTo: handoff.returnTo,
          preserveReturnScroll: true
        });
      }
    });
  }

  async function mountGuestDirectory(scope, opts) {
    opts = opts || {};
    var mode = scope === 'mall' ? 'mall' : 'classaction';
    if (mode === 'mall') {
      if (window.mallVideoProjection && window.mallVideoProjection.resolve(window.location) !== 'mall') {
        throw new Error('Invalid Mall directory entry');
      }
      const response = await fetch('/member/foundup-directory.json', { credentials: 'omit', cache: 'no-store' });
      if (!response.ok) throw new Error('Play FoundUps directory unavailable');
      const guest = await response.json();
      if (guest.schema_version !== 'mall.guest_directory.v1' || guest.scope !== 'public_mall' ||
          guest.root_tile_id !== 'tile:mall:root' || !guest.tiles?.[guest.root_tile_id]) {
        throw new Error('Invalid public Play FoundUps directory');
      }
      const selected = window.location.hash;
      if (selected.startsWith('#tile:') && !guest.tiles[selected.slice(6)]) {
        throw new Error('Unknown public FoundUp tile');
      }
      var videoCatalog = [];
      try {
        const vRes = await fetch('/member/mall-video-catalog.json', { credentials: 'omit', cache: 'no-store' });
        if (vRes.ok) {
          const parsedCatalog = await vRes.json();
          if (Array.isArray(parsedCatalog)) videoCatalog = parsedCatalog;
        }
      } catch (_vErr) {}
      if (!tileField) initialize([]);
      return renderFractalGraph(guest, { cleanCanvas: true, videoCatalog: videoCatalog });
    }

    if (!opts.fromMallDirectory && window.mallVideoProjection.resolve(window.location) !== 'classaction') {
      throw new Error('Invalid ClassAction entry');
    }
    const response = await fetch('/classaction/open-research.json', { credentials: 'omit', cache: 'no-store' });
    if (!response.ok) throw new Error('ClassAction directory unavailable');
    const guest = await response.json();
    if (guest.schema_version !== 'classaction.guest_research.v1' || guest.scope !== 'public_mall' ||
        guest.root_tile_id !== 'tile:foundup:classaction' || !guest.tiles?.[guest.root_tile_id] ||
        !Object.keys(guest.tiles).every(id => id === guest.root_tile_id || /^tile:classaction:(?:CUBE-CA-\d+|TILE-DOC-\d+|TILE-PLUS-PROPOSE|action\.[a-z_]+)$/.test(id))) {
      throw new Error('Invalid public ClassAction directory');
    }
    const selected = window.location.hash;
    if (selected.startsWith('#tile:') && !guest.tiles[selected.slice(6)]) {
      throw new Error('Unknown public research tile');
    }
    if (!tileField) initialize([]);
    const state = renderFractalGraph(guest, { cleanCanvas: true, videoCatalog: [] });
    const params = new URLSearchParams(window.location.search);
    const docId = params.get('ca_doc');
    const doc = guest.tiles[activeLeafTileId];
    if (doc && docId && doc.metadata.doc_id === docId) {
      const sections = Array.isArray(doc.metadata.sections) ? doc.metadata.sections : [];
      const section = sections.find(s => s.section_anchor === params.get('ca_sec'));
      const scroll = params.get('ca_scroll');
      const offset = scroll && /^\d{1,8}$/.test(scroll) ? Number(scroll) : 0;
      openLeafSurface(activeLeafTileId, {caseId: params.get('ca_case'), sectionAnchor: section?.section_anchor,
        requestedEditionRevision: params.get('ca_rev'), scrollOffset: offset, skipSave: true});
      const body = fractalLeafSurfaceEl?.querySelector('.fractal-reader-body');
      const passage = Array.from(body?.querySelectorAll('[data-ca-passage]') || [])
        .find(item => item.getAttribute('data-ca-passage') === section?.section_anchor);
      if (offset && body) body.scrollTop = offset;
      else passage?.scrollIntoView?.({ block: 'nearest' });
    }
    if (params.get('ca_view') === 'videos') enterVideoLaneView(activeLeafTileId || currentFocusTileId);
    return state;
  }

  async function mountClassActionResearch() {
    return mountGuestDirectory('classaction');
  }

  function loadFractalGraph(graph, options) {
    if (isPublicDedicatedHostSurface()) {
      throw new Error('Gated fractal envelope violation: fractal tile graph cannot mount on public sub-fractal host surface');
    }
    return renderFractalGraph(graph, options || {});
  }

  function renderFractalGraph(graph, options) {
    var loadStartMs = nowMs();
    var client = getGraphClient();
    if (!client) {
      throw new Error('mallTileGraphClient must be loaded before loadFractalGraph()');
    }

    var allowArchitect = options.allowArchitect === true && options.sessionScope === '012_architect' &&
      graph && graph.scope === client.ARCHITECT_SCOPE;

    if (!allowArchitect) {
      client.assertPublicProjection(graph);
      fractalAllowArchitect = false;
      fractalSessionScope = client.PUBLIC_SCOPE;
      var serverPublicEtag = (typeof graph.public_graph_etag === 'string' && graph.public_graph_etag.trim())
        ? graph.public_graph_etag.trim()
        : '';
      if (serverPublicEtag && options.forceComputeEtag !== true) {
        fractalPublicEtag = serverPublicEtag;
        fractalClientCanonicalEtag = null;
        fractalPublicEtagVerified = false;
      } else {
        fractalPublicEtag = client.getPublicGraphEtag(graph);
        fractalClientCanonicalEtag = fractalPublicEtag;
        fractalPublicEtagVerified = true;
      }
      fractalCounts = client.getPublicCounts(graph, { validated: true });
    } else {
      fractalAllowArchitect = true;
      fractalSessionScope = client.ARCHITECT_SCOPE;
      fractalPublicEtag = graph.public_graph_etag || null;
      fractalClientCanonicalEtag = null;
      fractalPublicEtagVerified = false;
      fractalCounts = null;
    }

    quiesceFlatVideoPlaybackOnFractalEnter();

    if (fractalSourceFileIndex && fractalSourceFileIndex.scope !== fractalSessionScope) {
      fractalSourceFileIndex = null;
    }
    selectedSourceFilePath = null;
    leafReturnScroll = null;

    fractalGraph = graph;
    fractalTiles = client.normalizeTilesMap(graph);
    fractalRootTileId = (graph.root_tile_id && fractalTiles[graph.root_tile_id]) ? graph.root_tile_id : 'tile:mall:root';

    navigationStack = [];
    currentFocusTileId = fractalRootTileId;
    fractalCodeBlockPath = null;
    fractalMediaLaneId = null;
    fractalActiveVideoId = null;
    fractalWorkerSimActiveTileId = null;
    fractalActiveDimension = 'all';
    fractalDeepGate = {
      enforced: options.enforceDeepKeyGate === true,
      accountSignedIn: options.accountSignedIn === true,
      keyProcessed: options.keyProcessed === true,
      lastBlockedTarget: null
    };
    var videoCatalogSrc = Array.isArray(options.videoCatalog)
      ? options.videoCatalog
      : ((typeof window !== 'undefined' && Array.isArray(window.__PFMALL_VIDEO_CATALOG__))
        ? window.__PFMALL_VIDEO_CATALOG__
        : (Array.isArray(mallCatalog) ? mallCatalog : []));
    hydrateFractalVideoCatalog(videoCatalogSrc);
    currentFractalLens = (options.lens && client.OPERATING_LENSES.indexOf(options.lens) !== -1) ? options.lens : 'ALL';
    currentFractalElementMode = (options.elementMode && ELEMENT_MODES.indexOf(options.elementMode) !== -1) ? options.elementMode : 'video';
    fractalCleanCanvas = options.cleanCanvas === true;
    var deviceProfile = getCanvasDeviceProfile();
    var savedCanvasMode = readSavedCanvasMode(deviceProfile);
    if (options.canvasMode === 'floating' || options.canvasMode === 'docked') {
      fractalCanvasMode = options.canvasMode;
    } else if (savedCanvasMode) {
      fractalCanvasMode = savedCanvasMode;
    } else {
      fractalCanvasMode = (deviceProfile === 'desktop') ? 'floating' : 'docked';
    }
    fractalCanvasRestoreMode = fractalCanvasMode;
    fractalActiveStageTitle = '';
    guidedAutoplayPref = readSavedGuidedAutoplay();
    fractalCanvasPosition = null;
    fractalDockSheetOpen = false;
    pauseGuidedBrowse();
    currentFractalQuery = '';
    currentFractalSort = 'default';
    currentFractalEditorialFilter = 'all';
    activeLeafTileId = null;
    selectedTileId = null;
    syncCleanCanvasClasses();
    syncTuckHandle();
    setDockSheetOpen(false);

    if (options.sourceFileIndex) {
      loadFractalSourceFileIndex(options.sourceFileIndex, { allowArchitect: fractalAllowArchitect });
    }

    var startHash = (typeof window !== 'undefined' && window.location && window.location.hash) || '';
    if (startHash.indexOf('#tile:') === 0) {
      var hashId = decodeURIComponent(startHash.slice(6));
      if (hashId && fractalTiles[hashId] && (fractalAllowArchitect || client.isPublicTile(fractalTiles[hashId]))) {
        if (hashId !== fractalRootTileId) {
          var ancestors = [];
          var seenAnc = Object.create(null);
          var cursor = fractalTiles[hashId].parent_tile_id;
          while (cursor && !seenAnc[cursor]) {
            seenAnc[cursor] = true;
            var pTile = fractalTiles[cursor];
            if (pTile && (fractalAllowArchitect || client.isPublicTile(pTile))) {
              ancestors.unshift(cursor);
            }
            cursor = pTile ? pTile.parent_tile_id : null;
          }
          if (!ancestors.length || ancestors[0] !== fractalRootTileId) {
            ancestors.unshift(fractalRootTileId);
          }
          for (var ai = 0; ai < ancestors.length; ai++) {
            var ancId = ancestors[ai];
            var nextSel = (ai + 1 < ancestors.length) ? ancestors[ai + 1] : hashId;
            navigationStack.push({
              tileId: ancId,
              activeLeafTileId: null,
              selectedTileId: nextSel,
              lens: currentFractalLens,
              query: '',
              sortOrder: 'default',
              editorialFilter: 'all',
              scrollTop: 0
            });
          }
        }
        currentFocusTileId = hashId;
        selectedTileId = hashId;
      }
    }

    var parseEndMs = nowMs();
    renderFractalGrid();
    if (currentFocusTileId !== fractalRootTileId && fractalTiles[currentFocusTileId] &&
        !client.isParentCube(fractalGraph, currentFocusTileId, fractalClientOpts())) {
      openLeafSurface(currentFocusTileId, { skipSave: true });
    }
    var renderEndMs = nowMs();

    var timing = options._entryTiming || null;
    if (timing) {
      fractalEntryMetrics = {
        clickAtMs: roundMetricMs(timing.clickAtMs),
        fetchStartMs: roundMetricMs(timing.fetchStartMs),
        fetchEndMs: roundMetricMs(timing.fetchEndMs),
        parseEndMs: roundMetricMs(parseEndMs),
        renderEndMs: roundMetricMs(renderEndMs),
        networkMs: roundMetricMs(Math.max(0, timing.fetchEndMs - timing.fetchStartMs)),
        parseMs: roundMetricMs(Math.max(0, parseEndMs - timing.fetchEndMs)),
        renderMs: roundMetricMs(Math.max(0, renderEndMs - parseEndMs))
      };
    } else {
      fractalEntryMetrics = {
        clickAtMs: null,
        fetchStartMs: null,
        fetchEndMs: null,
        parseEndMs: roundMetricMs(parseEndMs),
        renderEndMs: roundMetricMs(renderEndMs),
        networkMs: null,
        parseMs: roundMetricMs(Math.max(0, parseEndMs - loadStartMs)),
        renderMs: roundMetricMs(Math.max(0, renderEndMs - parseEndMs))
      };
    }
    return getFractalState();
  }

  function restoreFractalNavigationState(savedState) {
    if (!fractalGraph || !savedState || typeof savedState !== 'object') return false;
    var client = getGraphClient();
    if (!client) return false;
    if (savedState.scope !== fractalSessionScope) return false;

    function isTileAllowed(tid) {
      if (typeof tid !== 'string' || !tid || !fractalTiles[tid]) return false;
      return fractalAllowArchitect || client.isPublicTile(fractalTiles[tid]);
    }

    var startHash = (typeof window !== 'undefined' && window.location && window.location.hash) || '';
    if (startHash.indexOf('#tile:') === 0) {
      var hashId = decodeURIComponent(startHash.slice(6));
      // If URL explicitly requests a different valid tile than saved focus/leaf, honor explicit URL deep link.
      if (hashId && isTileAllowed(hashId) &&
          hashId !== savedState.currentFocusTileId &&
          hashId !== savedState.activeLeafTileId) {
        return false;
      }
    }

    if (!isTileAllowed(savedState.currentFocusTileId)) return false;

    var validStack = [];
    if (Array.isArray(savedState.navigationStack)) {
      for (var i = 0; i < savedState.navigationStack.length; i++) {
        var f = savedState.navigationStack[i];
        if (!f || !isTileAllowed(f.tileId)) continue;
        validStack.push({
          tileId: f.tileId,
          activeLeafTileId: (f.activeLeafTileId && isTileAllowed(f.activeLeafTileId)) ? f.activeLeafTileId : null,
          selectedTileId: (f.selectedTileId && isTileAllowed(f.selectedTileId)) ? f.selectedTileId : f.tileId,
          lens: (f.lens && client.OPERATING_LENSES.indexOf(f.lens) !== -1) ? f.lens : 'ALL',
          query: typeof f.query === 'string' ? f.query.slice(0, 300) : '',
          sortOrder: typeof f.sortOrder === 'string' ? f.sortOrder : 'default',
          editorialFilter: (fractalSessionScope === '012_architect' && typeof f.editorialFilter === 'string') ? f.editorialFilter : 'all',
          scrollTop: Number.isFinite(f.scrollTop) && f.scrollTop >= 0 ? f.scrollTop : 0,
          windowScrollY: Number.isFinite(f.windowScrollY) && f.windowScrollY >= 0 ? f.windowScrollY : 0,
          fromLeafJump: f.fromLeafJump === true
        });
      }
    }

    navigationStack = validStack;
    currentFocusTileId = savedState.currentFocusTileId;
    currentFractalLens = (savedState.lens && client.OPERATING_LENSES.indexOf(savedState.lens) !== -1) ? savedState.lens : 'ALL';
    currentFractalElementMode = (savedState.elementMode && ELEMENT_MODES.indexOf(savedState.elementMode) !== -1) ? savedState.elementMode : 'video';
    currentFractalQuery = typeof savedState.query === 'string' ? savedState.query.slice(0, 300) : '';
    var allowedSorts = ['default', 'published_desc', 'published_asc', 'title_asc'].concat(fractalSessionScope === '012_architect' ? ['scheduled_asc'] : []);
    currentFractalSort = allowedSorts.indexOf(savedState.sortOrder) !== -1 ? savedState.sortOrder : 'default';
    currentFractalEditorialFilter = (fractalSessionScope === '012_architect' &&
      ['all', 'published', 'scheduled', 'draft', 'planned'].indexOf(savedState.editorialFilter) !== -1)
      ? savedState.editorialFilter : 'all';
    selectedTileId = (savedState.selectedTileId && isTileAllowed(savedState.selectedTileId))
      ? savedState.selectedTileId
      : ((savedState.activeLeafTileId && isTileAllowed(savedState.activeLeafTileId)) ? savedState.activeLeafTileId : currentFocusTileId);

    var searchInput = fractalControlsEl && fractalControlsEl.querySelector('[data-fractal-search-input]');
    if (searchInput) searchInput.value = currentFractalQuery;

    updateHashForTile(currentFocusTileId);
    closeLeafSurface({ skipSave: true });
    renderFractalGrid();

    if (savedState.activeLeafTileId && isTileAllowed(savedState.activeLeafTileId)) {
      openLeafSurface(savedState.activeLeafTileId, { skipSave: true });
    } else if (!client.isParentCube(fractalGraph, currentFocusTileId, fractalClientOpts())) {
      openLeafSurface(currentFocusTileId, { skipSave: true });
    }

    syncFractalSelectionHighlight(false);
    restoreScrollOffsets(
      Number.isFinite(savedState.scrollTop) && savedState.scrollTop >= 0 ? savedState.scrollTop : 0,
      Number.isFinite(savedState.windowScrollY) && savedState.windowScrollY >= 0 ? savedState.windowScrollY : 0
    );
    return true;
  }

  async function bootstrapFractalGraph(url, options) {
    options = options || {};
    var clickAtMs = Number.isFinite(options.clickAtMs) ? options.clickAtMs : nowMs();
    if (isPublicDedicatedHostSurface()) {
      return { ok: false, reason: 'gated_envelope_required' };
    }
    var targetUrl = url || DEFAULT_FRACTAL_GRAPH_URL;
    var fetchFn = options.fetchImpl || (typeof fetch === 'function' ? fetch : null);
    if (typeof fetchFn !== 'function') {
      return { ok: false, reason: 'fetch_unavailable' };
    }
    var restorePreBootstrapField = function() {
      if (tileField && !fractalGraph && !tileField.classList.contains('fractal-mode')) {
        renderTiles();
        bindInteractions();
        initTileObserver();
      }
    };
    try {
      if (!fractalGraph && ensureFractalMountHost() && tileField && !tileField.classList.contains('fractal-mode')) {
        tileField.innerHTML = renderSkeletonMarkup('Loading codebase tiles...');
      }
      fractalAuthOptions = {
        bearerToken: options.bearerToken || null,
        getAuthToken: options.getAuthToken || null
      };
      var authHeaders = await resolveMemberAuthHeaders(options);
      var fetchStartMs = nowMs();
      var response = await fetchFn(targetUrl, {
        cache: 'no-store',
        credentials: 'same-origin',
        headers: authHeaders
      });
      var fetchEndMs = nowMs();
      if (!response || !response.ok) {
        restorePreBootstrapField();
        var httpStatus = response ? Number(response.status || 0) : 0;
        return { ok: false, reason: 'http_' + (httpStatus || 'error'), httpStatus: httpStatus };
      }
      var graph = await response.json();
      loadFractalGraph(graph, Object.assign({}, options, {
        _entryTiming: {
          clickAtMs: clickAtMs,
          fetchStartMs: fetchStartMs,
          fetchEndMs: fetchEndMs
        }
      }));
      var idxUrl = (options.skipSourceFileIndex !== true && !options.sourceFileIndex)
        ? (options.sourceFileIndexUrl || (fractalAllowArchitect ? null : DEFAULT_FRACTAL_SOURCE_FILES_URL))
        : null;
      fractalPendingSourceFileIndexUrl = idxUrl;
      fractalSourceFileFetchImpl = options.fetchImpl || null;
      fractalSourceFileIndexPromise = null;
      fractalSourceFileIndexLoading = false;
      fractalSourceFileIndexError = null;
      var sourceIndexResult = { deferred: !!idxUrl, loaded: !!fractalSourceFileIndex };
      if (idxUrl && options.eagerSourceFileIndex === true) {
        sourceIndexResult = await ensureFractalSourceFileIndexLoaded();
      } else if (activeLeafTileId && idxUrl && !fractalSourceFileIndex) {
        sourceIndexResult = await ensureFractalSourceFileIndexLoaded();
      }
      return { ok: true, state: getFractalState(), sourceFileIndex: sourceIndexResult };
    } catch (err) {
      restorePreBootstrapField();
      return { ok: false, reason: String(err && err.message ? err.message : err) };
    }
  }

  function exitFractalMode(opts) {
    opts = opts || {};
    pauseGuidedBrowse();
    closeLeafSurface({ skipSave: true });
    fractalCleanCanvas = false;
    fractalCanvasMode = 'docked';
    fractalCanvasRestoreMode = 'docked';
    fractalActiveStageTitle = '';
    fractalCanvasPosition = null;
    fractalDockSheetOpen = false;
    if (fractalHeaderEl) fractalHeaderEl.hidden = true;
    syncTuckHandle();
    syncCleanCanvasClasses();
    fractalGraph = null;
    fractalTiles = {};
    fractalPublicEtagVerified = false;
    fractalClientCanonicalEtag = null;
    fractalEntryMetrics = null;
    fractalSourceFileIndex = null;
    fractalPendingSourceFileIndexUrl = null;
    fractalSourceFileIndexPromise = null;
    fractalSourceFileFetchImpl = null;
    fractalAuthOptions = null;
    fractalSourceFileIndexLoading = false;
    fractalSourceFileIndexError = null;
    navigationStack = [];
    currentFocusTileId = 'tile:mall:root';
    currentFractalElementMode = 'video';
    activeLeafTileId = null;
    selectedTileId = null;
    if (tileField) {
      tileField.classList.remove('fractal-mode');
      if (typeof tileField.removeAttribute === 'function') {
        tileField.removeAttribute('data-element-mode');
      }
    }
    if (fractalTileGridEl && typeof fractalTileGridEl.removeAttribute === 'function') {
      fractalTileGridEl.removeAttribute('data-element-mode');
    }
    if (tileFieldWrapper && tileFieldWrapper.classList) {
      tileFieldWrapper.classList.remove('fractal-field-wrapper');
    }
    syncFractalDesktopBlockNav(false);
    if (typeof window !== 'undefined') {
      if (window.mallStateRestore && typeof window.mallStateRestore.clearFractal === 'function') {
        try { window.mallStateRestore.clearFractal(); } catch (_e) {}
      }
      if (window.location && window.location.hash && window.location.hash.indexOf('#tile:') === 0 &&
          window.history && typeof window.history.replaceState === 'function') {
        try {
          window.history.replaceState(window.history.state, '', window.location.pathname + window.location.search);
        } catch (_e) {}
      }
    }
    if (tileField && opts.skipRender !== true) {
      renderTiles();
      bindInteractions();
      initTileObserver();
      updateProjectionChips();
    }
    return { ok: true, mode: 'flat_mall' };
  }

  function getFractalState() {
    if (!fractalGraph) {
      return {
        loaded: false,
        scope: null,
        rootTileId: null,
        currentFocusTileId: null,
        selectedTileId: null,
        lens: null,
        elementMode: null,
        sortOrder: null,
        editorialFilter: null,
        query: '',
        activeLeafTileId: null,
        selectedSourceFilePath: null,
        sourceFileIndexLoaded: false,
        sourceFileIndexLoading: false,
        sourceFileIndexDeferred: false,
        navigationDepth: 0,
        navigationStack: [],
        publicGraphEtag: null,
        publicGraphEtagVerified: false,
        clientCanonicalEtag: null,
        graphEtag: null,
        counts: null,
        entryMetrics: null,
        wikitube: getWikiTubeState()
      };
    }
    return {
      loaded: true,
      scope: fractalSessionScope,
      rootTileId: fractalRootTileId,
      currentFocusTileId: currentFocusTileId,
      selectedTileId: selectedTileId,
      lens: currentFractalLens,
      elementMode: currentFractalElementMode,
      sortOrder: currentFractalSort,
      editorialFilter: fractalSessionScope === '012_architect' ? currentFractalEditorialFilter : null,
      query: currentFractalQuery,
      activeLeafTileId: activeLeafTileId,
      selectedSourceFilePath: selectedSourceFilePath,
      sourceFileIndexLoaded: !!fractalSourceFileIndex,
      sourceFileIndexLoading: !!fractalSourceFileIndexLoading,
      sourceFileIndexDeferred: !!(!fractalSourceFileIndex && fractalPendingSourceFileIndexUrl),
      navigationDepth: navigationStack.length,
      navigationStack: getNavigationStack(),
      publicGraphEtag: fractalPublicEtag,
      publicGraphEtagVerified: fractalPublicEtagVerified,
      clientCanonicalEtag: fractalClientCanonicalEtag,
      graphEtag: fractalGraph.graph_etag || fractalPublicEtag,
      counts: fractalCounts ? Object.assign({}, fractalCounts) : null,
      entryMetrics: fractalEntryMetrics ? Object.assign({}, fractalEntryMetrics) : null,
      cleanCanvas: !!fractalCleanCanvas,
      canvasMode: fractalCanvasMode,
      canvasRestoreMode: fractalCanvasRestoreMode,
      tucked: fractalCanvasMode === 'tucked',
      deviceProfile: getCanvasDeviceProfile(),
      pwaStandalone: isPwaStandalone(),
      codeBlockPath: fractalCodeBlockPath,
      mediaLaneId: fractalMediaLaneId,
      activeVideoId: fractalActiveVideoId,
      selectedClipId: fractalActiveVideoId,
      readingAnchor: activeReadingAnchor ? Object.assign({}, activeReadingAnchor) : null,
      hydratedVideoCount: fractalAllVideos.length,
      workerSimActiveTileId: fractalWorkerSimActiveTileId,
      deepAccessGate: getDeepAccessGateState(),
      activeDimension: fractalActiveDimension,
      canvasPosition: fractalCanvasPosition ? Object.assign({}, fractalCanvasPosition) : null,
      dockSheetOpen: !!fractalDockSheetOpen,
      guidedBrowse: getGuidedBrowseState(),
      wikitube: getWikiTubeState()
    };
  }

  function verifyFractalPublicEtag() {
    var client = getGraphClient();
    if (!fractalGraph || !client || fractalAllowArchitect) return null;
    var result = client.verifyPublicGraphEtag(fractalGraph);
    fractalClientCanonicalEtag = result.computedEtag;
    if (!fractalPublicEtag) {
      fractalPublicEtag = result.computedEtag;
    }
    fractalPublicEtagVerified = true;
    return result;
  }

  async function submitTilePatch(patchOptions) {
    var client = getGraphClient();
    if (!client) throw new Error('mallTileGraphClient unavailable');
    patchOptions = patchOptions || {};
    if (fractalGraph && !fractalAllowArchitect && !fractalPublicEtagVerified) {
      verifyFractalPublicEtag();
    }
    var res = await client.submitGraphPatch(Object.assign({}, patchOptions, {
      baseGraphEtag: patchOptions.baseGraphEtag || (fractalGraph && (fractalGraph.graph_etag || fractalPublicEtag)) || ''
    }));
    if (res && res.ok && fractalGraph) {
      if (res.graph_etag) fractalGraph.graph_etag = res.graph_etag;
      if (res.public_graph_etag) {
        fractalGraph.public_graph_etag = res.public_graph_etag;
        fractalPublicEtag = res.public_graph_etag;
        fractalClientCanonicalEtag = null;
        fractalPublicEtagVerified = false;
      }
    }
    return res;
  }

  async function retryLastTilePatch(overrideOpts) {
    var client = getGraphClient();
    if (!client) throw new Error('mallTileGraphClient unavailable');
    return client.retryLastPatch(overrideOpts);
  }

  // Expose public API
  var videoOptionsSubscription = null;
  function bindVideoOptionPlacement() {
    if (videoOptionsSubscription) return;
    videoOptionsSubscription = window.mallStateRestore?.subscribeVideoOptions?.(function(options) {
      var add = tileField?.querySelector('.mall-grid-add-video');
      if (!fixedVideoField || !add) return;
      var position = captureFixedPosition();
      if (options.addVideoPosition === 'first') tileField.prepend(add);
      else tileField.insertBefore(add, tileField.querySelector('.mall-video-grid-tail'));
      restoreVideoGridState(position);
    });
  }

  window.mallTileField = {
    // Shared responsive browse and local discovery
    setLayoutMode: setLayoutMode,
    getLayoutMode: function() { return groupDefinitions !== null ? 'grouped' : layoutMode; },
    getRowOffsets: captureRowOffsets,
    restoreRowOffsets: restoreRowOffsets,
    restoreBrowsePosition: restoreBrowsePosition,
    restoreBrowseCaller: restoreBrowseCaller,
    searchCatalog: searchCatalog,
    setContentCollection: setContentCollection,
    getContentCollection: function() { return entityContentCollection; },
    getContentScopeContext: getContentScopeContext,
    registerLocalChildFixtures: registerLocalChildFixtures,

    // Core
    initialize: initialize,
    updateCatalog: updateCatalog,
    openEntityById: openEntityById,
    focusEntityCard: focusEntityCard,
    getLoadedCatalog: function() { return fullCatalog.slice(); },
    preparePlayerReturn: preparePlayerReturn,
    getGeographicState: getGeographicState,
    restoreGeographicState: restoreGeographicState,
    getVideoGridState: getVideoGridState,
    openScopedEntry: openScopedEntry,
    setScopedTheater: setScopedTheater,
    getScopedPhoneQuery: function() { return scopedPhoneQuery; },
    setScopedPhoneQuery: setScopedPhoneQuery,
    matchesVideoQuery: matchesScopedVideo,
    restoreVideoGridState: restoreVideoGridState,
    enterFoundUp: enterFoundUp,
    navigateToFoundUp: navigateToFoundUp,

    // Video runtime
    togglePlay: togglePlay,
    openFirstHpcVideo: openFirstHpcVideo,
    getPlayingIndex: getPlayingIndex,
    getActiveVideo: getActiveVideo,
    restoreActiveVideo: restoreActiveVideo,
    expandFoundUp: expandFoundUp,
    collapseFoundUp: collapseFoundUp,
    returnEntityToMall: returnEntityToMall,
    isEntityContainerScope: isEntityContainerScope,
    whenInitialEntityReady: function() { return initialEntityReady || Promise.resolve(false); },
    isExpanded: isExpanded,
    getExpandedIndex: getExpandedIndex,

    // Lane autoplay
    startLanePreview: startLanePreview,
    advanceToNextInLane: advanceToNextInLane,
    getLaneVideoIndex: function() { return laneVideoIndex; },
    getCurrentLaneFoundupIndex: function() { return currentLaneFoundupIndex; },

    // Inline preview
    startInlinePreview: startInlinePreview,
    stopInlinePreview: stopInlinePreview,
    pauseInlinePreview: pauseInlinePreview,
    resumeInlinePreview: resumeInlinePreview,
    togglePreviewMute: togglePreviewMute,

    // Motion mode
    setMotionMode: setMotionMode,
    getMotionMode: getMotionMode,

    // Density (use requestDensity for AI/RedDog, setDensity is low-level)
    requestDensity: requestDensity,
    getDevicePolicy: getDevicePolicy,
    setDensity: setDensity,
    getDensity: getDensity,
    detectOptimalDensity: detectOptimalDensity,
    autoSelectDensity: autoSelectDensity,
    resetDensityOverride: resetDensityOverride,

    // Projection
    setProjection: setProjection,
    getProjection: getProjection,
    resetProjection: resetProjection,

    // Field Scope (My Mall + Search + Authenticated Private Member Mall)
    projectPersonalMall: projectPersonalMall,
    setFieldScope: setFieldScope,
    clearFieldScope: clearFieldScope,
    getFieldScope: getFieldScope,
    searchByCreator: searchByCreator,
    filterByCategory: filterByCategory,
    filterByTag: filterByTag,
    filterBySourceGroup: filterBySourceGroup,
    setAuthenticatedMemberSession: setAuthenticatedMemberSession,
    getAuthenticatedMemberSession: getAuthenticatedMemberSession,
    parseMemberMallSpokenIntent: parseMemberMallSpokenIntent,
    requestMemberMallCreate: requestMemberMallCreate,
    confirmMemberMallCreate: confirmMemberMallCreate,
    cancelMemberMallCreate: cancelMemberMallCreate,
    getPendingMemberMallRequest: getPendingMemberMallRequest,
    getMemberMalls: getMemberMalls,
    openMemberMall: openMemberMall,
    returnToCaller: returnToCaller,

    // Intelligent Grid Loading (PFM11B)
    getTileLoadState: getTileLoadState,
    getTileLoadStates: getTileLoadStates,
    getLoadPolicy: getLoadPolicy,
    isViewportLoadingActive: isViewportLoadingActive,
    isPhonePatchViewport: isPhonePatchViewport,
    flipTile: function(id, flipped) {
      var safeId = String(id || '').replace(/["\\]/g, '');
      if (!safeId) return false;
      if (fractalGraph && fractalTileGridEl) {
        var fCard = fractalTileGridEl.querySelector('.fractal-tile[data-tile-id="' + safeId + '"]');
        if (fCard) return setTileFlipped(fCard, flipped);
      }
      if (!tileField) return false;
      var tile = tileField.querySelector('.mall-tile[data-foundup-id="' + safeId + '"]');
      return setTileFlipped(tile, flipped);
    },

    // Fractal Tile Graph Engine (§9.5 & §9.6)
    loadFractalGraph: loadFractalGraph,
    mountGuestDirectory: mountGuestDirectory,
    mountClassActionResearch: mountClassActionResearch,
    bootstrapFractalGraph: bootstrapFractalGraph,
    exitFractalMode: exitFractalMode,
    loadFractalSourceFileIndex: loadFractalSourceFileIndex,
    bootstrapFractalSourceFileIndex: bootstrapFractalSourceFileIndex,
    ensureFractalSourceFileIndexLoaded: ensureFractalSourceFileIndexLoaded,
    getSourceFilesForTile: getSourceFilesForTile,
    selectSourceFile: selectSourceFile,
    restoreFractalNavigationState: restoreFractalNavigationState,
    getFractalState: getFractalState,
    explodeTile: explodeTile,
    navigateBack: navigateBack,
    navigateHome: navigateHome,
    getNavigationStack: getNavigationStack,
    setFractalLens: setFractalLens,
    getFractalLens: getFractalLens,
    setFractalElementMode: setFractalElementMode,
    getFractalElementMode: getFractalElementMode,
    setCanvasMode: setCanvasMode,
    getCanvasMode: getCanvasMode,
    tuckContentCanvas: tuckContentCanvas,
    untuckContentCanvas: untuckContentCanvas,
    getCanvasDeviceProfile: getCanvasDeviceProfile,
    isPwaStandalone: isPwaStandalone,
    getDeviceRuntimeInfo: getDeviceRuntimeInfo,
    enterCodeBlockView: enterCodeBlockView,
    openCodeFileSurface: openCodeFileSurface,
    enterVideoLaneView: enterVideoLaneView,
    openVideoCardSurface: openVideoCardSurface,
    openWorkerSimSurface: openWorkerSimSurface,
    setDeepAccessGateState: setDeepAccessGateState,
    getDeepAccessGateState: getDeepAccessGateState,
    setFractalDimension: setFractalDimension,
    exitFractalDimension: exitFractalDimension,
    setCanvasPosition: setCanvasPosition,
    closeContentCanvas: closeContentCanvas,
    setDockSheetOpen: setDockSheetOpen,
    startGuidedBrowse: startGuidedBrowse,
    pauseGuidedBrowse: pauseGuidedBrowse,
    setGuidedOrder: setGuidedOrder,
    stepGuidedBrowse: stepGuidedBrowse,
    getGuidedBrowseState: getGuidedBrowseState,
    setGuidedAutoplayEnabled: setGuidedAutoplayEnabled,
    isGuidedAutoplayEnabled: isGuidedAutoplayEnabled,
    setFractalSort: setFractalSort,
    setFractalEditorialFilter: setFractalEditorialFilter,
    openLeafSurface: openLeafSurface,
    closeLeafSurface: closeLeafSurface,
    applyVoiceOrTextIntent: applyVoiceOrTextIntent,
    startWikiTubePlaylist: startWikiTubePlaylist,
    getWikiTubeState: getWikiTubeState,
    recoverWikiTubePlayback: recoverWikiTubePlayback,
    submitTilePatch: submitTilePatch,
    retryLastTilePatch: retryLastTilePatch,
    verifyFractalPublicEtag: verifyFractalPublicEtag,
    setClassActionReactions: setClassActionReactions,
    setClassActionGuestConsent: setClassActionGuestConsent,
    buildClassActionReactHandoff: buildClassActionReactHandoff,
    openClassActionSourceFromReaction: openClassActionSourceFromReaction,
    getClassActionVideosForTile: getClassActionVideosForTile,

    // Debug helpers
    debugTiles: function() {
      var items = expandedFoundUp !== null ? getExpandedVideos() : mallCatalog;
      console.table(items.map(function(item, i) {
        return {
          index: i,
          foundup_id: item.foundup_id,
          name: (item.name || item.title || '').substring(0, 30),
          poster_url: (item.poster_url || '').substring(0, 50)
        };
      }));
      console.log('Total tiles:', items.length, '| Density:', currentDensity, '| Expanded:', expandedFoundUp);
    },
    getCatalog: function() { return mallCatalog; }
  };

})();
