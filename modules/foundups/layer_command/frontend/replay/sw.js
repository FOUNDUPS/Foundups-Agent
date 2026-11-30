const PREFIX='layer-command-local-game-',CACHE=PREFIX+'v2',BASE=new URL('./',self.location.href);
const SHELL=['./','index.html','app.mjs','local.mjs','style.css','manifest.webmanifest','sample.json','commander-baseline.json','commander-observe.json','../icons/icon.svg','../../src/replay_view.mjs'].map(path=>new URL(path,BASE).href);
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key.startsWith(PREFIX)&&key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET')return;
  const url=new URL(event.request.url);url.search='';url.hash='';
  if(!SHELL.includes(url.href))return; // In particular, never cache /api/*.
  event.respondWith(caches.open(CACHE).then(cache=>cache.match(url.href).then(hit=>hit||fetch(event.request))));
});
