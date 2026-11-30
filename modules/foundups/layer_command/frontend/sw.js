const PREFIX='layer-command-signal-atlas-', CACHE=PREFIX+'geographic-v5';
const BASE=new URL('./',self.location.href);
const SHELL=['./','index.html','app.mjs','style.css','manifest.webmanifest','icons/icon.svg','data/world-countries.geojson','../src/map_demo.mjs'].map(path=>new URL(path,BASE).href);
self.addEventListener('install',event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key.startsWith(PREFIX)&&key!==CACHE).map(key=>caches.delete(key)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
  if(event.request.method!=='GET'||!SHELL.includes(event.request.url))return;
  event.respondWith(caches.open(CACHE).then(cache=>cache.match(event.request).then(hit=>hit||fetch(event.request))));
});
