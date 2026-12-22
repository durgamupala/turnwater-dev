import { defineConfig } from 'vite';
export default defineConfig({ base: './', build: { target: 'es2022', rollupOptions: { input: { noonfall: 'noonfall/index.html', shearline: 'shearline/index.html' } } } });
