// Turnwater offline cache (generated at build)
const V = 'tw-340ab43795', FILES = ["/play/assets/index-CoLJTfxd.js","/play/icon-180.png","/play/icon-192.png","/play/icon-512.png","/play/","/play/manifest.webmanifest","/play/models/camp.glb","/play/models/diver.glb","/play/models/lifeboat.glb","/play/models/people_elder.glb","/play/models/people_man.glb","/play/models/people_woman.glb","/play/models/trees.glb","/play/og.jpg","/play/tex/CREDITS.txt","/play/tex/bark_brown_02_d.webp","/play/tex/bark_brown_02_n.webp","/play/tex/brown_leather_d.webp","/play/tex/brown_leather_n.webp","/play/tex/brown_mud_02_d.webp","/play/tex/brown_mud_02_n.webp","/play/tex/coast_sand_01_d.webp","/play/tex/coast_sand_01_n.webp","/play/tex/forest_ground_04_d.webp","/play/tex/forest_ground_04_n.webp","/play/tex/leafy_grass_d.webp","/play/tex/leafy_grass_n.webp","/play/tex/rock_face_d.webp","/play/tex/rock_face_n.webp","/play/tex/sparse_grass_d.webp","/play/tex/sparse_grass_n.webp","/play/title.webp","/play/world/futures.json","/play/world/world.json"];
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // the world file changes every day: network first, cached copy when offline
  if (u.pathname.includes('/world/')) { e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open(V).then((k) => k.put(e.request, c)); return r; }).catch(() => caches.match(e.request, { ignoreSearch: true, ignoreVary: true }))); return; }
  e.respondWith(caches.match(e.request, { ignoreSearch: true, ignoreVary: true }).then((r) => r || fetch(e.request)));
});
