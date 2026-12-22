// Shared by every test on the private preview page: loading picture, frame rate, a way back, and a readable message if a test stops.
window.createImageBitmap = undefined;   // makes three.js read model textures through <img>, which the preview page's rules allow
const realFetch = window.fetch.bind(window);   // the page host refuses .bin, .glb and .lod files, so they arrive as text (see build.sh)
window.fetch = async (u, o) => {
  const at = String(u?.url ?? u); if (!/\.(bin|glb|lod)$/.test(at)) return realFetch(u, o);
  const r = await realFetch(at + '.json'); if (!r.ok) return r; const [{ b64 }] = await r.json(), s = atob(b64); return new Response(Uint8Array.from(s, (c) => c.charCodeAt(0)));
};
(() => {
  const me = document.currentScript, name = me.dataset.name, mk = (css, html) => { const d = document.createElement('div'); d.style.cssText = css; d.innerHTML = html; document.body.append(d); return d; };
  const F = 'font:600 12px/1 ui-sans-serif,-apple-system,"Segoe UI",Roboto,sans-serif;color:#fff;text-shadow:0 1px 4px #000,0 0 2px #000;', low = 'bottom:max(10px,env(safe-area-inset-bottom));z-index:50;';
  const wait = mk(`position:fixed;inset:0;z-index:40;background:#14141a url(../art/${me.dataset.art}) center/cover;transition:opacity .5s;display:grid;place-items:end center;${F}`, `<p style="font-size:16px;margin:0 0 18vh;background:rgba(0,0,0,.6);padding:12px 18px;border-radius:4px">Loading ${name}</p>`);
  const fps = mk(`position:fixed;right:12px;${low}pointer-events:none;${F}opacity:.8;font-variant-numeric:tabular-nums`, '');
  const back = document.createElement('a'); back.href = '../index.html'; back.textContent = 'All tests'; back.style.cssText = `position:fixed;left:0;${low}padding:14px 12px;margin-bottom:-14px;opacity:.8;text-decoration:none;${F}`; document.body.append(back);
  back.addEventListener('click', (e) => { if (back.dataset.sure) return; e.preventDefault(); back.dataset.sure = 1; back.textContent = 'Leave? Tap again'; setTimeout(() => { delete back.dataset.sure; back.textContent = 'All tests'; }, 2500); });   // one stray tap in play must not quit
  let last = 0, buf = [], since = 0, gone = false;
  const tick = (t) => {
    requestAnimationFrame(tick);
    if (!gone && (window.__ready || window.__lab)) { gone = true; wait.style.opacity = 0; wait.style.pointerEvents = 'none'; setTimeout(() => wait.remove(), 600); last = 0; return; }
    if (!gone) return; if (last && t - last < 1000) buf.push(t - last); last = t; if (buf.length > 240) buf.shift();
    if (t - since > 500 && buf.length > 20) { since = t; const s = [...buf].sort((a, b) => a - b), av = s.reduce((a, b) => a + b, 0) / s.length; fps.textContent = `${Math.round(1000 / av)} fps, slowest ${Math.round(1000 / s[Math.floor(s.length * 0.98)])}`; }
  };
  requestAnimationFrame(tick);
  const stop = (m) => { if (document.getElementById('stopped')) return; const d = mk(`position:fixed;inset:auto 16px 30vh;z-index:60;background:#14141a;padding:16px;border-radius:4px;${F}font-size:15px;line-height:1.4;text-shadow:none`, 'This test stopped. A screenshot of this message will help fix it.<br><br>'); d.id = 'stopped'; d.append(String(m).slice(0, 200)); };
  addEventListener('error', (e) => { if (e.message) stop(e.message); }); addEventListener('unhandledrejection', (e) => stop(e.reason?.message ?? e.reason));
})();
