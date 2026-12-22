import { defineConfig } from 'vite';
export default defineConfig({ base: './', build: { target: 'es2022', rollupOptions: { input: { index: 'index.html', deadstill: 'deadstill/index.html', noonfall: 'noonfall/index.html', shearline: 'shearline/index.html' } } } });
