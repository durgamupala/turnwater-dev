// bots of five kinds play Firefight (?arms or not) on the real page, seeded, no render
const { chromium } = require('playwright');
const [base, N = '6', kinds = 'idle,random,sloppy,new,expert', extra = '&arms'] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const p = await b.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 1 });
  const errs = []; p.on('pageerror', (e) => errs.push(e.message));
  const all = {};
  for (const kind of kinds.split(',')) { all[kind] = [];
    for (let i = 0; i < Number(N); i++) { const seed = Number(process.env.SEED0 || 1000) + i * 37;
      await p.goto(base + 'firefight.html?day&shot&dpr=1&q=0.3&film=0' + extra);
      await p.evaluate(([seed, ROUND, NW]) => { window.__R = Number(ROUND); localStorage.clear(); localStorage.setItem('ff.round', String(window.__R || 2)); localStorage.setItem('seed', String(seed)); if (NW) localStorage.setItem('ff.nonwin', '1'); }, [seed, process.env.ROUND || '2', process.env.NW === '1']);
      await p.addInitScript(() => { let s = Number(localStorage.getItem('seed') || 1); Math.random = () => { s = (s * 16807) % 2147483647; return (s - 1) / 2147483646; }; });
      await p.reload(); await p.waitForFunction('window.__ff && window.__ff.F && window.__ff.F.foes.length', null, { timeout: 120000 }); await p.waitForTimeout(1500);
      const r = await p.evaluate(([kind, seed]) => { const g = window.__ff, F = g.F, A = g.arms; let s = seed * 7 + 3; const R = () => { s = (s * 48271) % 2147483647; return s / 2147483647; };
        const P = { sloppy: { react: 0.9, wait: 0.45, miss: 0.35, aim: 16, cad: 1.6, smart: 0.15 }, new: { react: 0.6, wait: 0.62, miss: 0.18, aim: 10, cad: 1.0, smart: 0.4 }, expert: { react: 0.2, wait: 0.86, miss: 0.03, aim: 3, cad: 0.45, smart: 0.95 } }[kind];
        const moves = {}, mv = (k) => { moves[k] = (moves[k] || 0) + 1; }; let near = 0, nextAct = 1, aimT = -1, seen = new Map(); const Z = () => F.foeZ;
        const thick = () => { const up = F.foes.filter((m) => m.up); let bx = 0, bn = -1; for (let x = -45; x <= 45; x += 5) { const n = up.filter((m) => Math.abs(m.x - x) < 8).length; if (n > bn) { bn = n; bx = x; } } return bx; };
        let n = 0; const OURZ = 300;
        while (!F.over && n++ < 5000) { g.step(0.05); const t = F.t;
          if (kind === 'idle') continue;
          if (kind === 'random') { if (t > nextAct) { nextAct = t + 0.35 + R() * 0.5; const c = R(); if (c < 0.35) { const v = F.volleys.find((v) => !v.frozen && !v.done); if (v && v.t >= v.dur * 0.53 && F.stop(v)) mv('stop'); } else if (c < 0.5 && F.hanging) { F.send((R() - 0.5) * 100, OURZ + 20 + R() * (Z() - OURZ)); mv('send'); } else if (c < 0.6 && g.rid.on && !g.rid.frozen) { g.rid.frozen = true; g.rid.ht = 0; mv('freezeRiders'); } else { const w = Math.floor(R() * 3); if (g.armsFire(w, (R() - 0.5) * 100, OURZ + 20 + R() * (Z() - OURZ + 10))) mv('w' + w); } } continue; }
          // volleys: see it, wait, stop it
          for (const v of F.volleys) { if (v.frozen || v.done) continue; if (!seen.has(v.id)) seen.set(v.id, R() < P.miss ? 99 : Math.max(P.react, v.dur * (P.wait + (R() - 0.5) * 0.2))); if (v.t >= seen.get(v.id) && v.t >= v.dur * 0.53) { if (F.stop(v)) { mv('stop'); if (v.dur - v.t < 0.4) near++; } } }
          const h = F.hanging; if (h) { if (aimT < 0) aimT = t + 0.3 + (1 - P.smart) * 1.0; if (t >= aimT) { aimT = -1; if (R() < P.smart && A.cd[2] <= 0 && h.power >= 0.6) { h.power = Math.min(2, h.power + 0.5); A.cd[2] = 9; mv('cannonBoost'); } F.send(thick() + (R() - 0.5) * P.aim, Z() - 1); mv('send'); } continue; }
          // their shell: stop it when it is ready, throw at their gun
          const B = g.ball; if (B.on && !B.frozen && !B.thrown) { if (B.t > B.dur * (P.wait - 0.1) && R() > P.miss * 0.05) { B.frozen = true; mv('stopShell'); if (B.t > B.dur * 0.85) near++; } }
          else if (B.on && B.frozen && !B.thrown) { const gg = g.guns.find((x) => !x.down && x.m.visible); B.thrown = true; B.to.copy(gg ? gg.m.position : B.p1); B.to.x += (R() - 0.5) * P.aim; B.ft = 0; mv('throwShell'); }
          // riders
          const Rd = g.rid; if (Rd.on && !Rd.thrown) { if (!Rd.frozen && Rd.t > 1 + P.react * 2 && R() < 0.1) { if (R() < P.smart || A.cd[0] > 0) { Rd.frozen = true; Rd.ht = 0; Rd.hx = Rd.x; Rd.hz = Rd.z; mv('freezeRiders'); } else if (g.armsFire(0, Rd.x, Rd.z)) mv('w0'); }
            else if (Rd.frozen && Rd.ht > 0.4) { if (R() < 0.5 || A.cd[0] > 0) { Rd.thrown = true; Rd.to.set(thick(), 0, Z()); Rd.ft = 0; mv('throwRiders'); } else if (g.armsFire(0, Rd.x, Rd.z)) mv('w0'); } }
          // our guns, at its own pace
          if (t > nextAct) { nextAct = t + P.cad * (0.7 + R() * 0.6); const gg = g.guns.find((x) => !x.down && x.m.visible);
            if (gg && A.cd[2] <= 0 && R() < P.smart + 0.2) { if (g.armsFire(2, gg.x + (R() - 0.5) * P.aim, gg.m.position.z)) mv('w2'); }
            else if (A.cd[1] <= 0 && R() < 0.6) { if (g.armsFire(1, thick() + (R() - 0.5) * P.aim, Z())) mv('w1'); }
            else if (A.cd[0] <= 0) { if (g.armsFire(0, thick() + (R() - 0.5) * P.aim * 2, Z())) mv('w0'); } }
        }
        const tot = Object.values(moves).reduce((a, b) => a + b, 0) || 1, top = Object.entries(moves).sort((a, b) => b[1] - a[1])[0] || ['-', 0];
        return { won: F.over === 'won', held: F.held, fell: F.fellBack, help: !!(window.__ff.help && window.__ff.help.battery), t: Math.round(F.t), ours: F.line ? F.line.alive() : -1, foes: F.foes.filter((m) => m.up).length, near, top: top[0], topPct: Math.round(100 * top[1] / tot), kills: A ? A.kills : null };
      }, [kind, seed]);
      all[kind].push(r); console.log(kind, seed, JSON.stringify(r));
    }
    const rs = all[kind], won = rs.filter((r) => r.won).length; console.log(`== ${kind}: won ${won}/${rs.length}, late ${rs.filter((r) => r.t >= 45).length}, near avg ${(rs.reduce((a, r) => a + r.near, 0) / rs.length).toFixed(1)}`);
  }
  require('fs').writeFileSync('/tmp/arms/bots_' + Date.now() + '.json', JSON.stringify(all));
  console.log('errors:', [...new Set(errs)].join(' | ') || 'none'); await b.close();
})();
