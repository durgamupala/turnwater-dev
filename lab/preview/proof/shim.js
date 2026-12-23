// Runs before the scene. Decodes the files the page host only takes as text, shows real loading progress, then measures the frame rate at two sharpness levels.
window.createImageBitmap = undefined;   // makes three.js read pictures through <img>, which the page's rules allow
(() => {
  const SIZES = /*SIZES*/{}, all = Object.values(SIZES).reduce((a, b) => a + b, 0) || 1, real = window.fetch.bind(window), $ = (i) => document.getElementById(i);
  let got = 0, bad = false;
  const step = (url) => { got += SIZES[url.split('/').pop()] ?? 0; const b = $('bar'); if (b) b.style.width = `${Math.min(100, got / all * 100)}%`; };
  window.fetch = async (u, o) => {
    const url = String(u?.url ?? u); if (!/\.(glb|ktx2|wasm|hdr)$/.test(url)) { const r = await real(u, o); step(url); return r; }
    const r = await real(url + '.json'); if (!r.ok) return r; const [{ b64 }] = await r.json(), s = atob(b64); step(url); return new Response(Uint8Array.from(s, (c) => c.charCodeAt(0)));
  };
  const stop = (m) => { if (bad) return; bad = true; $('wait')?.remove(); const o = $('out'); if (o) { o.hidden = false; o.textContent = `The test stopped. A screenshot of this will help fix it.\n${String(m).slice(0, 200)}`; } };
  addEventListener('error', (e) => { if (e.message) stop(e.message); }); addEventListener('unhandledrejection', (e) => stop(e.reason?.message ?? e.reason));

  const sharp = window.devicePixelRatio, RUNS = [['Full sharpness', Math.min(sharp, 2)], ['Lighter', Math.min(sharp, 1.5)]], LONG = 14000, done = [];
  const pixels = (v) => { Object.defineProperty(window, 'devicePixelRatio', { value: v, configurable: true }); dispatchEvent(new Event('resize')); };
  const sum = (d) => { const s = [...d].sort((a, b) => a - b), mean = s.reduce((a, b) => a + b, 0) / s.length; return [Math.round(1000 / mean), Math.round(1000 / s[Math.floor(s.length * .98)])]; };
  // how long the phone really needs for a picture: draw many without waiting for the screen, so a 30 a second limit (Low Power Mode) does not hide the true speed
  const real1 = () => { try { const P = window.__p, g = P.r.getContext(), px = new Uint8Array(4), ms = []; for (let i = 0; i < 26; i++) { const a = performance.now(); P.draw((i / 26) * P.END); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, px); if (i > 3) ms.push(performance.now() - a); } return Math.round(1000 / (ms.reduce((a, b) => a + b, 0) / ms.length)); } catch { return 0; } };
  let tapped = false, capped = false, run = 0, from = 0, last = 0, shown = 0, d = [], started = false;
  const tick = (t) => {
    if (bad) return; requestAnimationFrame(tick); if (!window.__ready) return;
    if (!started) { /* Safari holds a page inside another page to 30 pictures a second until a finger touches it, so the test begins with a tap */
      const g = $('go'); if (g.hidden) { g.hidden = false; $('track').hidden = true; $('step').textContent = 'Ready. The test takes half a minute.'; g.addEventListener('click', () => { tapped = true; }); } if (!tapped) return; started = true; const w = $('wait'); w.style.opacity = 0; w.style.pointerEvents = 'none'; setTimeout(() => w.remove(), 600); $('out').hidden = false; $('out').textContent = 'Measuring speed'; from = t; return; }
    const gap = t - last; last = t; if (run >= RUNS.length) return;
    if (gap > 1500) { from = t; d = []; return; }   // the phone was put away: start this part again
    if (t - from < 1500) return;                    // the first moments still load pictures into the graphics chip
    d.push(gap); if (t - shown < 500) return; shown = t; const [mean, low] = sum(d);
    if (t - from < LONG) { $('out').textContent = `Measuring, part ${run + 1} of 2\n${mean} frames a second`; return; }
    const sorted = [...d].sort((a, b) => a - b), true1 = real1(); if (mean >= 27 && mean <= 31 && sorted[Math.floor(sorted.length * .05)] > 25 && true1 > 36) capped = true;
    done.push(`${RUNS[run][0]}: ${mean} frames a second, slowest moments ${low}${true1 ? `. Without the screen's limit: about ${true1}` : ''}`); d = []; from = performance.now(); last = from; run++;
    if (run < RUNS.length) pixels(RUNS[run][1]); else { pixels(sharp); $('out').textContent = `Result on this device\n${done.join('\n')}${capped ? '\nSomething is holding this page to 30 a second. Low Power Mode does that.' : ''}`; }
  };
  requestAnimationFrame(tick);
})();
