// Play harness for blind tests: one browser per player, games paused between moves.
// GET /start?g=A|B|C|D          -> {img} first frame
// GET /act?x=&y=&ms=            -> tap (optional), then let ms of game time pass; {img, over, result}
// Images are 3 frames in a row (start, middle, end of that time), small, so motion shows.
const http = require('http'), { chromium } = require('playwright'), url = require('url'), path = require('path');
const PORT = Number(process.argv[2] || 5310), OUT = process.argv[3] || '/tmp/play', BASE = process.argv[4] || 'http://localhost:5301/', FF = process.argv[5] || 'http://localhost:5194/';
require('fs').mkdirSync(OUT, { recursive: true });
const MAP = JSON.parse(process.env.MAP || '{"A":"c","B":"a","C":"b","D":"ff"}');   // blind letters -> pages (players never see file names)
let page, kind, n = 0;
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  page = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  const step = async (ms) => { const k = Math.max(1, Math.round(ms / 50)); await page.evaluate(([k, ff]) => { for (let i = 0; i < k; i++) { if (ff) window.__ff.step(0.05); else window.__g.step(0.05); } if (ff) window.__ff.render(); }, [k, kind.startsWith('ff')]); };
  const strip = async (ms) => {
    const shots = []; const parts = [0, ms / 2, ms / 2];
    for (const p of parts) { if (p) await step(p); shots.push(await page.screenshot({ type: 'png' })); }
    const file = path.join(OUT, `f${String(n++).padStart(4, '0')}.png`);
    await require('child_process').execFileSync('python3', ['-c', `import sys,io\nfrom PIL import Image\nims=[Image.open(p).convert('RGB').resize((195,422)) for p in sys.argv[2:]]\nc=Image.new('RGB',(195*len(ims)+8*(len(ims)-1),422),(0,0,0))\nfor i,im in enumerate(ims): c.paste(im,(i*203,0))\nc.save(sys.argv[1])`, file, ...await Promise.all(shots.map(async (s, i) => { const f = path.join(OUT, `_t${i}.png`); require('fs').writeFileSync(f, s); return f; }))]);
    return file;
  };
  const state = async () => page.evaluate((ff) => { if (ff) { const F = window.__ff.F; return { over: !!F.over, result: F.over || '' }; } const S = window.__g.state(); return { over: !!S.over, result: S.res || '' }; }, kind.startsWith('ff'));
  http.createServer(async (req, res) => {
    const q = url.parse(req.url, true).query, p = url.parse(req.url).pathname; let out;
    try {
      if (p === '/start') { kind = MAP[q.g]; if (!kind) throw new Error('game must be A, B, C or D');
        if (kind.startsWith('ff')) { await page.goto(FF + 'firefight.html?day&shot&dpr=1&q=0.5' + (kind === 'ffa' ? '&arms' : '')); await page.evaluate(() => { localStorage.clear(); localStorage.setItem('ff.round', '2'); }); await page.reload(); await page.waitForFunction('window.__ff && window.__ff.F && window.__ff.F.foes.length', null, { timeout: 120000 }); await page.waitForTimeout(3000); }
        else { await page.goto(BASE + kind + '.html?lab'); await page.waitForTimeout(300); }
        out = { img: await strip(100), ...(await state()) }; }
      else if (p === '/act') { if (q.x !== undefined) await page.mouse.click(Number(q.x), Number(q.y)); out = { img: await strip(Math.min(3000, Math.max(100, Number(q.ms || 600)))), ...(await state()) }; }
      else throw new Error('use /start or /act');
    } catch (e) { out = { error: String(e.message || e) }; }
    res.setHeader('content-type', 'application/json'); res.end(JSON.stringify(out));
  }).listen(PORT, () => console.log('harness on', PORT));
})();
