import { defineConfig } from 'vite';
// BASE: where the game is served ('/' on turnwater.app, '/play/' for the unlinked preview).
export default defineConfig({ base: process.env.BASE || '/', build: { target: 'es2020', assetsInlineLimit: 0, chunkSizeWarningLimit: 900 } });
