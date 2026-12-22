const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch({ args: ['--autoplay-policy=user-gesture-required', '--use-gl=swiftshader', '--enable-unsafe-swiftshader'] });
  const p = await b.newPage({ viewport: { width: 390, height: 844 } });
  const logs = []; p.on('console', (m) => logs.push(m.type() + ': ' + m.text())); p.on('pageerror', (e) => logs.push('ERR ' + e.message));
  const url = process.argv[2];
  await p.goto(url); await p.waitForTimeout(2500);
  const before = await p.evaluate(() => ({ ctx: window.__audio?.ctx?.state ?? 'none' }));
  await p.mouse.click(200, 300); await p.waitForTimeout(400);
  await p.evaluate(() => { const a = window.__audio; const c = a.ctx; const an = c.createAnalyser(); an.fftSize = 8192; a.master.connect(an); window.__an = an; window.__played = []; const sfx = a.sfx.bind(a); a.sfx = (n, o) => { window.__played.push(n); return sfx(n, o); }; });   // which one-shots fired
  const rms = async () => p.evaluate(() => { const d = new Float32Array(8192); window.__an.getFloatTimeDomainData(d); let s = 0; for (const v of d) s += v * v; return +(10 * Math.log10(s / d.length + 1e-12)).toFixed(1); });
  const out = { before };
  for (const w of [1500, 3000, 6000]) { await p.waitForTimeout(w); out['rms@' + w] = await rms(); }
  out.state = await p.evaluate(() => ({ ctx: window.__audio.ctx.state, music: window.__audio.musicNow?.id, loop: window.__audio.musicNow ? [+window.__audio.musicNow.src.loopStart.toFixed(3), +window.__audio.musicNow.src.loopEnd.toFixed(3)] : null, beds: [...window.__audio.beds.keys()], loaded: [...window.__audio.bufs.keys()] }));
  if (process.argv[3] === 'walk') { await p.keyboard.down('KeyW'); await p.waitForTimeout(5000); out.walk = await rms(); await p.keyboard.up('KeyW');
    await p.keyboard.down('Space'); await p.waitForTimeout(1500); out.hold = await rms(); out.holdLP = await p.evaluate(() => window.__audio.holdLP.frequency.value); await p.keyboard.up('Space'); await p.waitForTimeout(1500); out.released = await rms();
    out.state2 = await p.evaluate(() => ({ beds: [...window.__audio.beds.entries()].map(([k, v]) => k + ':' + v.target.toFixed(3)), loaded: [...window.__audio.bufs.keys()] })); }
  out.played = await p.evaluate(() => window.__played);
  console.log(JSON.stringify(out, null, 1)); console.log(logs.filter((l) => /audio|ERR|error/i.test(l)).slice(0, 20).join('\n'));
  await b.close();
})();
