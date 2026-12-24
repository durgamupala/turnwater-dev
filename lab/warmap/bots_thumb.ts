// The Marshal's bridge against a careful player: looks at a still picture, decides without a mistake, and the thumb lands `react` seconds later, never two things at once. bash: see bots.sh; [react, pause between touches, chance to miss what is there]
import { Fight, HIS, LATE, RIPE, type Aim } from '../../game/src/war/rules.ts';
const WHO: [string, number, number, number][] = [['paused test player', .42, .3, 0], ['quick thumb', .38, .15, .06], ['usual thumb', .5, .25, .14], ['slow thumb', .7, .35, .25]];
for (const [name, react, rest, miss] of WHO) { const N = 200, why: Record<string, number> = {}; let won = 0, left = 0, clean = 0, secs = 0, few = 0;
  for (let n = 0; n < N; n++) { let s = n * 9301 + 49297; const R = () => ((s = s * 48271 % 2147483647) / 2147483647); const f = new Fight('bridge', 1, { rifles: false, siege: false, light: false, bread: false, boss: true } as never, R); let T = 0; const run = (d: number) => { for (let t = 0; t < d && !f.over; t += 1 / 60) { f.step(1 / 60); T += 1 / 60; f.ev.length = 0; } };
    while (!f.over && T < 150) { /* what the picture shows now */ const iron = f.iron && f.ironUp > .4, aim: Aim = iron ? { what: 'wagon', i: HIS } : { what: 'leg' }, held = f.held, coming = f.shots.filter((q) => !q.held && !q.gone).sort((a, b) => (1 - a.k) * a.dur - (1 - b.k) * b.dur)[0];
      if (R() < miss) { run(rest + .1); continue; } if (held) { run(react); f.send(aim); run(rest); continue; }
      if (coming && coming.k >= RIPE * .8) { run(react * (.8 + R() * .4)); const q = f.shots.filter((q) => !q.held && !q.gone).sort((a, b) => (1 - a.k) * a.dur - (1 - b.k) * b.dur)[0]; if (q) f.tapShot(q); run(rest); continue; }
      if (f.cd <= 0) { run(react); if (!f.held) f.gun(aim); run(rest); continue; } run(.1); }
    won += +(f.over === 'won'); why[f.why] = (why[f.why] ?? 0) + 1; left += f.men; clean += +(f.men === 30); secs += T; few += +(f.over === 'won' && f.men <= 12); }
  console.log(name.padEnd(20), `won ${(won / N * 100).toFixed(0)}%  men left ${(left / N).toFixed(1)}  not a man lost ${(clean / N * 100).toFixed(0)}%  won with 12 or fewer ${(few / N * 100).toFixed(0)}%  ${(secs / N).toFixed(0)} s`, JSON.stringify(why)); }
