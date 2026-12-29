# a still copy of the page, so that checks are not disturbed by edits
cd /home/user/turnwater-dev/game; cat > .still.config.mjs <<'C'
export default { base: './', publicDir: false, define: { __TW_VERSION__: '"x"' }, build: { target: 'es2022', assetsInlineLimit: 0, rollupOptions: { input: 'inch.html' } } };
C
npx vite build --config .still.config.mjs --outDir /tmp/still2 --emptyOutDir 2>&1 | grep -E "built|rror"; rm .still.config.mjs
for f in public/*; do ln -sfn $PWD/$f /tmp/still2/$(basename $f) 2>/dev/null; done; ls /tmp/still2/*.html
