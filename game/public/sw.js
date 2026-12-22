// Turnwater service worker: the menus open offline, and every scene file is kept after its first download, so a second
// visit loads from the phone instead of the network. One cache per build (sw.js?v=<build>); older builds are dropped.
const V = new URL(location.href).searchParams.get('v') || 'dev';
const CACHE = 'tw-' + V;
const SHELL = ['./', 'index.html', 'manifest.webmanifest', 'ui/keyart.webp', 'ui/keyart_portrait.webp', 'ui/wordmark.webp', 'ui/icon-192.png',
  'ui/art_raid.webp',
  ...['highward', 'f1', 'raids', 'timeline', 'daily', 'ch1', 'ch2', 'ch4', 'ch5', 'ch6', 'ch7', 'ch8', 'ch3', 'valley', 'orbit'].flatMap((id) => [`ui/art_${id}.webp`, `ui/th_${id}.webp`])];
// the page's own hashed scripts are read out of index.html so the menus open with no connection at all
self.addEventListener('install', (e) => { e.waitUntil(caches.open(CACHE).then(async (c) => {
  await c.addAll(SHELL);
  const html = await (await fetch('index.html', { cache: 'no-cache' })).text();
  const own = [...html.matchAll(/(?:src|href)="(\.?\/?assets\/[^"]+)"/g)].map((m) => m[1]);
  if (own.length) await c.addAll(own);
}).catch(() => {}).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith('tw-') && k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  const r = e.request; const u = new URL(r.url);
  if (r.method !== 'GET' || u.origin !== location.origin || r.headers.has('range')) return;
  // pages and the size list: network first (a new build shows at once), cached copy when offline
  if (r.mode === 'navigate' || u.pathname.endsWith('.html') || u.pathname.endsWith('loadsize.json')) {
    e.respondWith(fetch(r).then((res) => { if (res.ok) { const c = res.clone(); caches.open(CACHE).then((k) => k.put(r.mode === 'navigate' ? 'index.html' : r, c)).catch(() => {}); } return res; })
      .catch(() => caches.match(r.mode === 'navigate' ? 'index.html' : r, { ignoreSearch: true, ignoreVary: true }).then((m) => m || Response.error())));
    return;
  }
  // everything else is build-stamped: cache first, fill on first download (quota errors just skip caching)
  e.respondWith(caches.match(r, { ignoreVary: true }).then((m) => m || fetch(r).then((res) => { if (res.ok && res.type === 'basic') { const c = res.clone(); caches.open(CACHE).then((k) => k.put(r, c)).catch(() => {}); } return res; })));
});
