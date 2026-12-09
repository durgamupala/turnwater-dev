// Turnwater offline cache (generated at build)
const V = 'tw-d6a3192770', FILES = ["/play/assets/index-iiTLOhCz.js","/play/icon-180.png","/play/icon-192.png","/play/icon-512.png","/play/","/play/manifest.webmanifest","/play/models/camp.glb","/play/models/diver.glb","/play/models/lifeboat.glb","/play/models/people_elder.glb","/play/models/people_man.glb","/play/models/people_woman.glb","/play/models/trees.glb","/play/og.jpg","/play/title.webp","/play/world/world.json"];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // the world file changes every day: network first, cached copy when offline
  if (u.pathname.includes('/world/')) { e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open(V).then((k) => k.put(e.request, c)); return r; }).catch(() => caches.match(e.request, { ignoreSearch: true, ignoreVary: true }))); return; }
  e.respondWith(caches.match(e.request, { ignoreSearch: true, ignoreVary: true }).then((r) => r || fetch(e.request)));
});
