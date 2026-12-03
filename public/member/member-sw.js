// p.fMALL Member Service Worker
//
// p.fMALL is an AI interaction space for engaging with everything — video,
// documents, community, FoundUps. Video is the default catalog layer; the same
// interaction paradigm (pinch, zoom, navigate) extends to any content type,
// with AI mediating all engagement.
//
// Caches shell assets for installability and fast reload.
// Auth flows (Clerk, Firebase) are NEVER cached.
// Catalog is network-first with cache fallback.

const CACHE_NAME = 'pfmall-member-v27';
const POSTER_CACHE_NAME = 'pfmall-posters-v1';
const PROPERTY_CACHE_NAME = 'pfmall-properties-v1';
const MAX_POSTER_ENTRIES = 60;
const SHELL_DOCUMENT = '/member/';
const PROPERTY_CATALOG_URL = '/move2japan/properties.json';

// Shell assets pre-cached on install
const SHELL_ASSETS = [
  '/member/',
  '/member/manifest.json',
  '/member/hpc.webmanifest',
  '/member/hpc-banner.webp',
  '/member/hpc-icon-180.png',
  '/member/hpc-icon-192.png',
  '/member/hpc-icon-512.png',
  '/member/css/member.css',
  '/member/css/account-concierge.css',
  '/member/css/mall-planes.css',
  '/member/css/mall-tile-field.css?v=27',
  '/member/css/mall-video-player.css?v=27',
  '/member/css/mall-video-projection.css?v=27',
  '/member/js/gesture-engine.js?v=27',
  '/member/js/shell-bridge-interceptor.js',
  '/member/js/mall-planes.js?v=27',
  '/member/js/mall-discovery-pager.js?v=27',
  '/member/js/mall-tile-graph-client.js',
  '/member/js/classaction-research.js',
  '/member/js/mall-tile-field.js?v=27',
  '/member/js/mall-video-player.js?v=27',
  '/member/js/mall-video-projection.js?v=27',
  '/member/js/mall-local-activity.js?v=27',
  '/member/js/account-concierge.js',
  '/js/reddog-fractal-focus.js',
  '/js/reddog-public-client.js',
  '/member/js/red-dog-concierge.js',
  '/member/js/mall-state-restore.js?v=27',
  '/move2japan/property-search.js',
  '/move2japan/move2japan.css',
  '/logo-dog.png',
  '/logo-foundups.svg',
  '/favicon-32x32.png',
];

// Catalog: network-first with cache fallback
const CATALOG_URL = '/member/mall-video-catalog.json';
const PUBLIC_VIDEO_CATALOG_URL = '/member/mall-public-video-catalog.json';
const RETIRED_MEMBER_JSON_URLS = [
  '/member/fractal_tile_graph.public.json',
  '/member/fractal_source_files.public.json',
];
const PROTECTED_MEMBER_API_PREFIXES = [
  '/pfmall/tile-graph',
  '/pfmall/source-files',
  '/pfmall/classaction',
];
const MEMBER_DATA_URLS = [CATALOG_URL].concat(RETIRED_MEMBER_JSON_URLS);

// URLs that must NEVER be cached — auth, SDK, dynamic API, gated member data
const NEVER_CACHE = [
  'clerk.accounts.dev',
  'clerk.',
  'firebaseapp.com',
  'googleapis.com/identitytoolkit',
  'googleapis.com/securetoken',
  'cloudfunctions.net',
  'gstatic.com/firebasejs',
  '/sso-callback/',
  '/pfmall/tile-graph/patches',
  '/pfmall/tile-graph',
  '/pfmall/source-files',
  '/pfmall/classaction',
  '/member/fractal_tile_graph.public.json',
  '/member/fractal_source_files.public.json',
  '/member/foundup-directory.json',
  '/classaction/open-research.json',
];

function shouldNeverCache(url) {
  return NEVER_CACHE.some(function(pattern) { return url.indexOf(pattern) !== -1; });
}

function evictProtectedMemberEntries(cache, includeCatalog) {
  var staticTargets = includeCatalog ? MEMBER_DATA_URLS : RETIRED_MEMBER_JSON_URLS;
  var deletes = staticTargets.map(function(path) {
    return cache.delete(path);
  });
  if (typeof cache.keys !== 'function') {
    return Promise.all(deletes);
  }
  return cache.keys().then(function(requests) {
    requests.forEach(function(req) {
      try {
        var reqPath = new URL(req.url, self.location.origin).pathname;
        var matchesProtected = PROTECTED_MEMBER_API_PREFIXES.some(function(prefix) {
          return reqPath.indexOf(prefix) === 0;
        });
        if (matchesProtected || RETIRED_MEMBER_JSON_URLS.indexOf(reqPath) !== -1) {
          deletes.push(cache.delete(req));
        }
      } catch (_e) {}
    });
    return Promise.all(deletes);
  });
}

// Install: pre-cache shell assets
self.addEventListener('install', function(event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function(cache) {
      // A new shell generation must not precache a previous HTTP response
      // just because its static URL is unchanged.
      return cache.addAll(SHELL_ASSETS.map(function(path) {
        return new Request(new URL(path, self.location.origin), { cache: 'reload', credentials: 'omit' });
      }));
    })
  );
  self.skipWaiting();
});

// Activate: clean old caches and evict retired/protected member JSON entries
var KEEP_CACHES = [CACHE_NAME, POSTER_CACHE_NAME, PROPERTY_CACHE_NAME];
self.addEventListener('activate', function(event) {
  event.waitUntil(
    caches.keys().then(function(keys) {
      return Promise.all(
        keys.map(function(key) {
          // Other FoundUps own their caches on this origin. Retire only ours.
          if (/^pfmall-(member|posters|properties)-v\d+$/.test(key) && KEEP_CACHES.indexOf(key) === -1) {
            return caches.delete(key);
          }
          if (/^pfmall-member-v\d+$/.test(key)) {
            return caches.open(key).then(function(cache) {
              return evictProtectedMemberEntries(cache, false);
            });
          }
          return Promise.resolve();
        })
      );
    })
  );
  self.clients.claim();
});

// Trim poster cache to MAX_POSTER_ENTRIES (oldest entries evicted first)
function trimPosterCache() {
  caches.open(POSTER_CACHE_NAME).then(function(cache) {
    cache.keys().then(function(keys) {
      if (keys.length > MAX_POSTER_ENTRIES) {
        var excess = keys.length - MAX_POSTER_ENTRIES;
        for (var i = 0; i < excess; i++) {
          cache.delete(keys[i]);
        }
      }
    });
  });
}

function storeResponse(cacheName, key, response) {
  return caches.open(cacheName).then(function(cache) {
    return cache.put(key, response.clone());
  }).catch(function() { /* Quota/private-mode failure must not hide a network result. */ });
}

function usableResponse(response, kind) {
  if (!response || !response.ok || response.redirected) return false;
  var type = response.headers.get('Content-Type') || '';
  return kind === 'html' ? /^text\/html\b/i.test(type) : /^(application\/json|[^;]+\+json)\b/i.test(type);
}

function networkFirst(request, cacheName, key, kind, fallback) {
  // These are fixed public source paths, never an authenticated API response.
  return fetch(request, { cache: 'no-cache', credentials: 'omit' }).then(function(response) {
    if (!usableResponse(response, kind)) throw new Error('Public source response unavailable');
    return storeResponse(cacheName, key, response).then(function() { return response; });
  }).catch(function() {
    return caches.open(cacheName).then(function(cache) { return cache.match(key); })
      .catch(function() { return null; })
      .then(function(cached) { return cached || fallback(); });
  });
}

function emptyVideoCatalog() {
  return new Response('[]', {
    status: 200,
    headers: { 'Content-Type': 'application/json', 'X-Offline-Fallback': '1' }
  });
}

// Fetch strategy: exact same-origin public paths only. Member APIs, arbitrary
// routes, unrecognized asset versions and third-party URLs remain network-only.
self.addEventListener('fetch', function(event) {
  if (event.request.method !== 'GET') return;
  var url = new URL(event.request.url);
  if (url.origin !== self.location.origin || shouldNeverCache(url.origin + url.pathname)) return;

  // The product query selects a view inside the existing shell. Cache one
  // static document, never account/filter query strings or return URLs.
  if (event.request.mode === 'navigate' &&
      (url.pathname === '/member/' || url.pathname === '/member/index.html')) {
    event.respondWith(networkFirst(SHELL_DOCUMENT, CACHE_NAME, SHELL_DOCUMENT, 'html', function() {
      return new Response('The Foundups Mall is unavailable offline. Reconnect and retry.', {
        status: 503, headers: { 'Content-Type': 'text/plain; charset=utf-8' }
      });
    }));
    return;
  }

  var assetKey = url.pathname + url.search;
  if (url.search && SHELL_ASSETS.indexOf(assetKey) === -1) return;

  if (url.pathname === PROPERTY_CATALOG_URL) {
    event.respondWith(networkFirst(event.request, PROPERTY_CACHE_NAME, PROPERTY_CATALOG_URL, 'json', function() {
      // No fabricated empty catalog or fresh timestamp. Cached source bytes,
      // including observed_on, are returned unchanged when available.
      return new Response('{"error":"public_property_catalog_unavailable"}', {
        status: 503, headers: { 'Content-Type': 'application/json', 'X-Offline-Fallback': '1' }
      });
    }));
    return;
  }

  // Cache only requested public bounded pages. Never prefetch all videos.
  // Generation-bound cursors reject mixed cached generations in the pager.
  if (!url.search && /^\/member\/discovery\/(?:catalog\.json|[a-f0-9]{64}\/(?:catalog|videos\/[a-z0-9][a-z0-9_-]{0,63}\/catalog)\/\d{4}\.json)$/.test(url.pathname)) {
    event.respondWith(networkFirst(event.request, CACHE_NAME, url.pathname, 'json', function() {
      return new Response('{"error":"public_discovery_page_unavailable"}', {
        status: 503, headers: { 'Content-Type': 'application/json', 'X-Offline-Fallback': '1' }
      });
    }));
    return;
  }

  // Catalog: network-first, cache fallback, empty-array last resort
  if (url.pathname === CATALOG_URL) {
    event.respondWith(networkFirst(event.request, CACHE_NAME, CATALOG_URL, 'json', emptyVideoCatalog));
    return;
  }

  if (url.pathname === PUBLIC_VIDEO_CATALOG_URL) {
    event.respondWith(networkFirst(event.request, CACHE_NAME, PUBLIC_VIDEO_CATALOG_URL, 'json', function() {
      return new Response('{"error":"public_video_catalog_unavailable"}', {
        status: 503, headers: { 'Content-Type': 'application/json', 'X-Offline-Fallback': '1' }
      });
    }));
    return;
  }

  // Poster images under /media/posters/: cache-first, bounded poster cache
  if (/^\/media\/posters\/[^/]+\.(jpg|jpeg|png|webp|avif)$/i.test(url.pathname)) {
    event.respondWith(
      caches.open(POSTER_CACHE_NAME).then(function(posterCache) {
        return posterCache.match(event.request).then(function(cached) {
          if (cached) return cached;
          return fetch(event.request, { credentials: 'omit' }).then(function(response) {
            if (response.ok && !response.redirected) {
              posterCache.put(event.request, response.clone());
              trimPosterCache();
            }
            return response;
          });
        });
      })
    );
    return;
  }

  // Only declared static shell assets are eligible, not everything /member/*.
  if (SHELL_ASSETS.indexOf(assetKey) !== -1) {
    event.respondWith(
      caches.open(CACHE_NAME).then(function(cache) { return cache.match(assetKey); }).then(function(cached) {
        if (cached) return cached;
        return fetch(event.request, { credentials: 'omit' }).then(function(response) {
          if (response.ok && !response.redirected) {
            return storeResponse(CACHE_NAME, assetKey, response).then(function() { return response; });
          }
          return response;
        });
      })
    );
    return;
  }

  // Everything else: network only (fonts, external CDN, etc.)
});

self.addEventListener('message', function(event) {
  if (!event.data || event.data.type !== 'CLEAR_MEMBER_DATA') return;
  event.waitUntil(
    caches.keys().then(function(keys) {
      return Promise.all(
        keys.filter(function(key) { return /^pfmall-member-v\d+$/.test(key); })
          .map(function(key) {
            return caches.open(key).then(function(cache) {
              return evictProtectedMemberEntries(cache, true);
            });
          })
      );
    }).then(function() {
      if (event.ports && event.ports[0] && typeof event.ports[0].postMessage === 'function') {
        event.ports[0].postMessage({ cleared: true });
      }
    })
  );
});
