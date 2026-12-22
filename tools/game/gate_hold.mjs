// Hold-freeze gate: while HOLD is held the world must stop (water, grass, reeds, tree wind, clouds, rain, particles,
// fire, animals, people); only the UI stays live. For each scene, load it with ?hold (Hold engaged from frame 1), let
// powers.scale settle to 0, take two PNG frames 2 s apart and measure the per-pixel mean absolute difference (0-255,
// averaged over R,G,B) on the lower half of the frame, where the vegetation, water and people are. The only motion left
// should be the film grain (re-seeded every frame, ~3-4 levels per pixel): fail at THRESH or above. The grain averages
// out over a 4x4 block while real motion does not, and a mean over half a phone frame of dark water can hide a reed bed
// swaying, so the gate also fails when more than MOVING (0.5%) of the lower half's 4x4 blocks change by over 6 levels
// (the old wall-clock wind: 1.7%). The top 15% (sky) is printed as the noise floor.
//   node tools/game/gate_hold.mjs [--port 5173] [--out dir] [scene ...]      scenes: valley ch4 highward ch7rain (default: all)
import { createRequire } from 'module'; import fs from 'fs';
const { chromium } = createRequire(import.meta.url)('playwright');
const args = process.argv.slice(2); const opt = (k, d) => { const i = args.indexOf(k); if (i < 0) return d; const v = args[i + 1]; args.splice(i, 2); return v; };
const PORT = opt('--port', process.env.PORT ?? '5173'), OUT = opt('--out', null), THRESH = Number(opt('--thresh', '4')), MOVING = Number(opt('--moving', '0.005')), GAP = Number(opt('--gap', '2000'));
const SCENES = {
  valley: 'view=world&clock=11&q=0.3&nostory&at=215,-460&look=48,-10&hold',   // river, reeds, grass and birches at camp
  ch4: 'view=world&ch=4&q=0.3&nostory&hold',
  highward: 'view=highward&q=0.3&nostory&hold',
  ch7rain: 'view=world&ch=7&time=storm&rain&q=0.3&nostory&hold',
};
const pick = args.length ? args : Object.keys(SCENES);
if (OUT) fs.mkdirSync(OUT, { recursive: true });
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
// decode both PNGs in a blank page and diff them there (no image libraries needed)
const calc = await b.newPage();
const diff = (a, c) => calc.evaluate(async ([a, c]) => {
  const load = async (s) => { const im = await createImageBitmap(await (await fetch('data:image/png;base64,' + s)).blob()); const cv = new OffscreenCanvas(im.width, im.height), x = cv.getContext('2d'); x.drawImage(im, 0, 0); return x.getImageData(0, 0, im.width, im.height); };
  const A = await load(a), C = await load(c), W = A.width, H = A.height;
  const mean = (y0, y1) => { let s = 0, n = 0; for (let y = Math.floor(y0 * H); y < Math.floor(y1 * H); y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4; s += Math.abs(A.data[i] - C.data[i]) + Math.abs(A.data[i + 1] - C.data[i + 1]) + Math.abs(A.data[i + 2] - C.data[i + 2]); n += 3; } return s / n; };
  let mv = 0, nb = 0; for (let by = Math.floor(H / 8); by < Math.floor(H / 4); by++) for (let bx = 0; bx < Math.floor(W / 4); bx++) {   // lower half in 4x4 blocks
    let d = 0; for (let ch = 0; ch < 3; ch++) { let s = 0; for (let y = 0; y < 4; y++) for (let x = 0; x < 4; x++) { const i = ((by * 4 + y) * W + bx * 4 + x) * 4 + ch; s += A.data[i] - C.data[i]; } d += Math.abs(s) / 16; }
    nb++; if (d / 3 > 6) mv++; }
  return { lower: mean(0.5, 1), sky: mean(0, 0.15), moving: mv / nb };
}, [a.toString('base64'), c.toString('base64')]);
let fail = false;
for (const name of pick) {
  const q = SCENES[name]; if (!q) { console.log(name, 'unknown scene'); fail = true; continue; }
  const t0 = Date.now(), p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 }); const errs = []; p.on('pageerror', (e) => errs.push(e.message));
  let r = null;
  try {
    await p.goto(`http://localhost:${PORT}/?${q}&shot`, { waitUntil: 'load' });
    await p.waitForFunction(() => window.__ready, null, { timeout: 300000 });
    await p.waitForFunction(() => !document.querySelector('#ld.on'), null, { timeout: 60000 }).catch(() => {});
    await p.waitForTimeout(4000);   // powers.scale eases to 0 (14/s) and the first frames settle
    const a = await p.screenshot({ type: 'png', timeout: 240000 }); await p.waitForTimeout(GAP); const c = await p.screenshot({ type: 'png', timeout: 240000 });
    if (OUT) { fs.writeFileSync(`${OUT}/${name}_00.png`, a); fs.writeFileSync(`${OUT}/${name}_01.png`, c); }
    r = await diff(a, c);
  } catch (e) { errs.push('FAIL ' + e.message); }
  const ok = r && r.lower < THRESH && r.moving <= MOVING && !errs.length; fail ||= !ok;
  console.log(`${ok ? 'PASS' : 'FAIL'} ${name.padEnd(9)} lower-half mean |diff| ${r ? r.lower.toFixed(2) : '-'} (limit ${THRESH}), moving blocks ${r ? (r.moving * 100).toFixed(2) + '%' : '-'} (limit ${(MOVING * 100).toFixed(1)}%), sky ${r ? r.sky.toFixed(2) : '-'}  ${((Date.now() - t0) / 1000).toFixed(0)}s ${errs.slice(0, 3).join(' | ')}`);
  await p.close();
}
await b.close(); process.exit(fail ? 1 : 0);
