// Runs before the battle. Decodes the files the page host only takes as text, shows real loading progress, and writes the phone's speed under the end card.
window.createImageBitmap = undefined;   // makes three.js read pictures through <img>, which the page's rules allow
(() => {
  const SIZES = /*SIZES*/{}, all = Object.values(SIZES).reduce((a, b) => a + b, 0) || 1, real = window.fetch.bind(window), $ = (q) => document.querySelector(q);
  let got = 0, bad = false;
  const step = (url) => { got += SIZES[url.split('/').pop()] ?? 0; const i = $('#open i'); if (i) i.textContent = `Loading ${Math.min(99, Math.round(got / all * 100))}%`; };
  window.fetch = async (u, o) => {
    const url = String(u?.url ?? u); if (!/\.(glb|ktx2|wasm|hdr|bin\.json)$/.test(url)) { const r = await real(u, o); step(url); return r; }
    const r = await real(url.endsWith('.json') ? url : url + '.json'); if (!r.ok) return r; const [{ b64, gz }] = await r.json(), s = atob(b64 ?? gz), bytes = Uint8Array.from(s, (c) => c.charCodeAt(0)); step(url); return new Response(gz ? new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')) : bytes);
  };
  const stop = (m) => { if (bad || window.__ready) return; bad = true; const i = $('#open i'); if (i) i.textContent = `It stopped loading: ${String(m).slice(0, 120)}`; };
  addEventListener('error', (e) => { if (e.message) stop(e.message); }); addEventListener('unhandledrejection', (e) => stop(e.reason?.message ?? e.reason));
  // speed: every frame of the fight, not the title or the end card
  let last = 0, d = [], line = null; const tick = (t) => { requestAnimationFrame(tick); const gap = t - last; last = t; const p = window.__b?.phase; if (p === 'fight' && gap < 1000) { d.push(gap); line?.remove(); line = null; } const end = $('.bk-end.on'); if (end && d.length > 200 && !line) { const s = [...d].sort((a, b) => a - b), mean = s.reduce((a, b) => a + b, 0) / s.length; line = document.createElement('div'); line.style.cssText = 'position:fixed;left:0;right:0;bottom:3px;text-align:center;font:600 12px/1 Deadstill,sans-serif;color:#9fb0bd;z-index:50;pointer-events:none'; line.textContent = `${Math.round(1000 / mean)} frames a second, slowest ${Math.round(1000 / s[Math.floor(s.length * .98)])}, sharpness ${window.__b.sharp?.toFixed(1) ?? ''}`; document.body.append(line); d = []; } }; requestAnimationFrame(tick);
})();
