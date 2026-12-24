// Runs first in each part of the day. The page host refuses .bin and .glb files, so they arrive as text; the clock waits for them.
window.openPicture = window.createImageBitmap?.bind(window); window.createImageBitmap = undefined;   // makes three.js read model textures through <img>, which the page's rules allow
// ?fps and ?light=0..4 on the outer page, or a long press on the title while it loads, are kept by the shell and handed to every part here
try { const w = localStorage.getItem('day.flags'); if (w && !/[?&](fps|light)\b/.test(location.search)) history.replaceState(null, '', location.pathname + (location.search ? location.search + '&' : '?') + w); } catch { /* private window */ }
(() => {
  const real = window.fetch.bind(window), raf = window.requestAnimationFrame.bind(window), tell = (day) => { if (parent !== window) parent.postMessage({ day, page }, '*'); };
  const page = location.pathname.split('/').pop() + (/[?&]evening/.test(location.search) ? '?evening' : /[?&]day/.test(location.search) ? '?day' : ''), home = page.startsWith('day');
  let open = 0, seen = 0, done = 0, held = home ? null : []; tell('here');
  window.fetch = async (u, o) => {
    const url = String(u?.url ?? u); if (!/\.(bin|glb|lod|ktx2|wasm)$/.test(url)) return real(u, o); open++; seen++;
    try { const r = await real(url + '.json'); if (!r.ok) return r; const [{ b64, gz }] = await r.json(), s = atob(b64 ?? gz), bytes = Uint8Array.from(s, (c) => c.charCodeAt(0)); return new Response(gz ? new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip')) : bytes); } finally { open--; done++; if (parent !== window) parent.postMessage({ day: 'part', k: done / Math.max(seen, home ? 26 : 2) }, '*'); }
  };
  // the battle and the town do not start their clocks until their people have arrived
  if (held) window.requestAnimationFrame = (f) => (held ? held.push(f) : raf(f));
  const t0 = performance.now(); let calm = 0;
  const look = setInterval(() => {
    const late = performance.now() - t0 > 25000; if (home ? !window.__ok : !(seen && !open && document.readyState === 'complete') && !late) { calm = 0; return; } if (!home && ++calm < 3 && !late) return;
    clearInterval(look); const q = held ?? []; held = null; q.forEach((f) => raf(f)); raf(() => raf(() => tell('ready')));
  }, 80);
  // give the picture memory back at once, not when the phone gets round to it
  addEventListener('pagehide', () => { tell('leave'); for (const c of document.querySelectorAll('canvas')) { try { (c.getContext('webgl2') || c.getContext('webgl'))?.getExtension('WEBGL_lose_context')?.loseContext(); } catch { /* not a 3D canvas */ } } });
  addEventListener('error', (e) => { if (!e.message || document.getElementById('stopped')) return; const d = document.createElement('button'); d.id = 'stopped'; d.style.cssText = 'position:fixed;inset:auto 16px 30vh;z-index:99;background:#14141a;color:#fff;border:0;border-radius:6px;padding:16px;font:600 15px/1.4 system-ui'; d.textContent = 'This part stopped. Tap to start it again. (' + e.message.slice(0, 160) + ')'; d.onclick = () => location.reload(); document.body.append(d); tell('ready'); });
})();
