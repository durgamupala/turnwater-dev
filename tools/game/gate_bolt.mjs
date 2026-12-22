// Lightning gate (held frames, phone 390x844): for ch1 (the struck tree, seen from 160 m downhill) and ch4 (the held bolt at the
// camp) it takes a pre-strike frame and a flash frame (bolt at 0.04 s: first return stroke) with time held, and checks
//   1. core:   the bolt's brightest core is thin: 90th percentile width of the hard core (near-white pixels well above
//              their surroundings) <= 4 px
//   2. strike: the strike point (the channel's base, on the struck thing's top) projects inside the frame, no terrain
//              stands between it and the eye, and the flash frame is >= 40 levels brighter there (the channel lands on it)
//   3. flash:  mean ground luma in the flash frame >= 1.5x the pre-strike frame (the return stroke lights the scene)
//   node tools/game/gate_bolt.mjs [port=5173] [outdir] [ch1|ch4]     exit 0 = pass
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const port = process.argv[2] ?? '5173', out = process.argv[3]; if (out) fs.mkdirSync(out, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const W = 390, H = 844;
const CASES = [
  { name: 'ch1', q: 'view=world&ch=1&q=0.3&nostory&at=66,-148&look=-150,24&bolt=-0.3&hold', get: 'window.__ch1', set: (c, t) => { c.bolt.t = t; } },
  { name: 'ch4', q: 'view=world&ch=4&q=0.3&nostory', get: 'window.__ch4', set: (c, t) => { c.bolt.t = t; c.powers.holding = true; c.powers.scale = 0; } },
];
// pixel analysis runs in the page on the PNG the screenshot returned
const analyse = async ({ pre, fl, sp }) => {
  const px = async (u) => { const im = await createImageBitmap(await (await fetch(u)).blob()); const cv = new OffscreenCanvas(im.width, im.height), g = cv.getContext('2d'); g.drawImage(im, 0, 0); return g.getImageData(0, 0, im.width, im.height); };
  const A = await px(pre), B = await px(fl), w = B.width, h = B.height, Y = (D, i) => 0.2126 * D.data[i * 4] + 0.7152 * D.data[i * 4 + 1] + 0.0722 * D.data[i * 4 + 2];
  const L = new Float32Array(w * h); for (let i = 0; i < w * h; i++) L[i] = Y(B, i);
  // core mask: near-white (every channel >= 235) and >= 45 levels above the mean of a ring 7 px out (a saturated sky is not a core)
  const core = new Uint8Array(w * h); const R = 7, ring = []; for (let k = 0; k < 16; k++) ring.push([Math.round(Math.cos(k / 16 * 6.283) * R), Math.round(Math.sin(k / 16 * 6.283) * R)]);
  for (let y = R; y < h - R; y++) for (let x = R; x < w - R; x++) { const i = y * w + x; const d = B.data; if (d[i * 4] < 235 || d[i * 4 + 1] < 235 || d[i * 4 + 2] < 235) continue;
    let m = 0; for (const [u, v] of ring) m += L[(y + v) * w + x + u]; if (L[i] - m / 16 >= 45) core[i] = 1; }
  const widths = []; for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (!core[i]) continue;
    let a = x, c = x; while (a > 0 && core[i - (x - a) - 1]) a--; while (c < w - 1 && core[i + (c - x) + 1]) c++;
    let e = y, f = y; while (e > 0 && core[(e - 1) * w + x]) e--; while (f < h - 1 && core[(f + 1) * w + x]) f++;
    widths.push(Math.min(c - a + 1, f - e + 1)); }
  widths.sort((p, q) => p - q); const p90 = widths.length ? widths[Math.floor(widths.length * 0.9)] : 0;
  // ground: the lower 62-92% of the frame (HUD hidden); strike: the brightest pixel within 10 px of the strike point
  let g0 = 0, g1 = 0, n = 0; for (let y = Math.floor(h * 0.62); y < Math.floor(h * 0.92); y++) for (let x = 0; x < w; x++) { const i = y * w + x; g0 += Y(A, i); g1 += L[i]; n++; }
  let near = 0; for (let y = Math.max(0, sp[1] - 10); y < Math.min(h, sp[1] + 10); y++) for (let x = Math.max(0, sp[0] - 10); x < Math.min(w, sp[0] + 10); x++) near = Math.max(near, L[y * w + x] - Y(A, y * w + x));
  return { corePx: widths.length, coreP90: p90, groundPre: g0 / n, groundFlash: g1 / n, nearStrikeRise: near };
};
let ok = true;
for (const C of CASES.filter((c) => !process.argv[4] || c.name === process.argv[4])) for (let attempt = 1; attempt <= 3; attempt++) {   // a renderer crash (out of memory on a shared box) is retried
  const p = await b.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
  try {
    await p.goto(`http://localhost:${port}/?${C.q}&shot`); await p.waitForFunction(() => window.__ready, null, { timeout: 300000 });
    const hide = () => document.querySelectorAll('body > div, body > button').forEach((d) => { d.style.visibility = 'hidden'; });
    const set = async (t) => { await p.evaluate(`(${C.set})(${C.get}, ${t})`); await p.evaluate(hide); await p.waitForTimeout(2500); };
    await set(C.name === 'ch1' ? -0.3 : 5); await p.waitForTimeout(1500); const pre = await p.screenshot({ type: 'png', timeout: 240000 });
    await set(0.04); const fl = await p.screenshot({ type: 'png', timeout: 240000 });
    if (out) { fs.writeFileSync(`${out}/gate_${C.name}_pre.png`, pre); fs.writeFileSync(`${out}/gate_${C.name}_flash.png`, fl); }
    const s = await p.evaluate(`(() => { const c = ${C.get}, v = c.bolt3.group.position.clone().project(c.camera); const e = c.camera.position, T = c.terrain; let seen = true;
      for (let k = 1; k < 60; k++) { const u = k / 60, b = c.bolt3.group.position; if (T.heightAt(e.x + (b.x - e.x) * u, e.z + (b.z - e.z) * u) > e.y + (b.y - e.y) * u - 0.3) seen = false; }
      return [v.x, v.y, v.z, seen]; })()`);
    const sp = [Math.round((s[0] * 0.5 + 0.5) * W), Math.round((-s[1] * 0.5 + 0.5) * H)], inFrame = s[2] < 1 && Math.abs(s[0]) < 0.97 && Math.abs(s[1]) < 0.97 && s[3];
    const r = await p.evaluate(analyse, { pre: 'data:image/png;base64,' + pre.toString('base64'), fl: 'data:image/png;base64,' + fl.toString('base64'), sp });
    const ratio = r.groundFlash / Math.max(r.groundPre, 1e-3);
    const checks = { core: r.corePx > 20 && r.coreP90 <= 4, strike: inFrame && r.nearStrikeRise >= 40, flash: ratio >= 1.5, errors: !errs.length };
    console.log(`${C.name}: core p90 ${r.coreP90} px (${r.corePx} core px) ${checks.core ? 'PASS' : 'FAIL'} | strike at ${sp.join(',')} in frame and unoccluded ${inFrame}, channel rise there ${r.nearStrikeRise.toFixed(0)} ${checks.strike ? 'PASS' : 'FAIL'} | ground luma ${r.groundPre.toFixed(1)} -> ${r.groundFlash.toFixed(1)} (x${ratio.toFixed(2)}) ${checks.flash ? 'PASS' : 'FAIL'}${errs.length ? ' | ERRORS ' + errs.join('; ') : ''}`);
    ok &&= Object.values(checks).every(Boolean); await p.close(); break;
  } catch (e) { const crash = /crash|Timeout/i.test(e.message); console.log(`${C.name}: ${crash && attempt < 3 ? 'retry after' : 'FAIL'} ${e.message.split('\n')[0]}`); await p.close().catch(() => {}); if (!crash || attempt === 3) { ok = false; break; } }
}
await b.close(); console.log(ok ? 'GATE PASS' : 'GATE FAIL'); process.exit(ok ? 0 : 1);
