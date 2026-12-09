import { defineConfig } from 'vite';
import { readdirSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { createHash } from 'node:crypto';

// BASE: where the game is served ('/' on turnwater.app, '/play/' for the unlinked preview).
const base = process.env.BASE || '/';

// Offline play: after the build, write sw.js that pre-caches every file of the game (versioned by their names).
function offline() {
  let outDir = 'dist';
  return {
    name: 'turnwater-offline',
    configResolved(c: { build: { outDir: string } }) { outDir = c.build.outDir; },
    closeBundle() {
      const files: string[] = [];
      const walk = (d: string) => { for (const f of readdirSync(d)) { const p = join(d, f); if (statSync(p).isDirectory()) walk(p); else files.push(relative(outDir, p).split('\\').join('/')); } };
      walk(outDir);
      const list = files.filter((f) => f !== 'sw.js' && f !== 'CNAME' && f !== '.nojekyll' && f !== '404.html').map((f) => base + (f === 'index.html' ? '' : f));
      const v = createHash('sha1').update(list.join('|') + statSync(join(outDir, 'index.html')).mtimeMs).digest('hex').slice(0, 10);
      writeFileSync(join(outDir, 'sw.js'), `// Turnwater offline cache (generated at build)
const V = 'tw-${v}', FILES = ${JSON.stringify(list)};
self.addEventListener('install', (e) => { e.waitUntil(caches.open(V).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())); });
self.addEventListener('activate', (e) => { e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', (e) => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  // the world file changes every day: network first, cached copy when offline
  if (u.pathname.includes('/world/')) { e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open(V).then((k) => k.put(e.request, c)); return r; }).catch(() => caches.match(e.request, { ignoreSearch: true, ignoreVary: true }))); return; }
  e.respondWith(caches.match(e.request, { ignoreSearch: true, ignoreVary: true }).then((r) => r || fetch(e.request)));
});
`);
    },
  };
}

export default defineConfig({ base, plugins: [offline()], build: { target: 'es2020', assetsInlineLimit: 0, chunkSizeWarningLimit: 900 } });
