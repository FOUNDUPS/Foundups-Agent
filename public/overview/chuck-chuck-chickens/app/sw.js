const cacheName = 'cc-chicken-demo-v1';
const files = ['./','./index.html','./app.js','./style.css','./manifest.webmanifest','./egg.svg','../../art/farm.webp'];
const urls = files.map(path => new URL(path,self.location.href).href);
self.addEventListener('install', event => event.waitUntil(caches.open(cacheName).then(cache => cache.addAll(files))));
self.addEventListener('fetch', event => {
  if (event.request.method==='GET' && urls.includes(event.request.url)) {
    event.respondWith(fetch(event.request).catch(() => caches.open(cacheName).then(cache => cache.match(event.request))));
  }
});
