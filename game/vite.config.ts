import { defineConfig } from 'vite';
// __TW_VERSION__ = build stamp: shown in Credits and keys the service worker's cache (a new build drops the old cache)
const stamp = new Date().toISOString().slice(0, 16).replace(/[-:T]/g, '');
export default defineConfig({ cacheDir: process.env.VITE_CACHE ?? undefined, base: process.env.BASE ?? './', define: { __TW_VERSION__: JSON.stringify(`0.2.${stamp}`) }, build: { target: 'es2022', assetsInlineLimit: 0 } });
