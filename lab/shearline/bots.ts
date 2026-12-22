import { Sim } from './sim.ts'; import { makeBot } from './bot.ts';
declare const process: any;
const N = +(process.argv[2] ?? 200), O: any = {};
for (const b of ['idle', 'random', 'careless', 'skilled']) {
  let w = 0, k = 0, tt = 0, rel = 0, sp = 0, fh = 0; const why: any = {}, ks: number[] = []; let ms = 0, first = 0, fk = 0, land = 0, ln = 0;
  for (let i = 1; i <= N; i++) { const s = new Sim(i), bot = makeBot(b, i); const t0 = performance.now(); let f = 0; const seen = new Map<number, number>();
    while (!s.over && s.t < 140) { bot(s); s.step(); for (const e of s.ev) { if (e.k === 'release') { sp += e.a!; if (!f) { f = s.t; } } if (e.k === 'hit' && !seen.has(e.a!)) { seen.set(e.a!, 1); const q = s.slides.find(z => z.id === e.a!); if (q) { land += s.t - q.t; ln++; } } if (e.k === 'forthit') fh++; } if (s.t > 6 && s.t < 6.02) fk += s.kills; }
    ms += (performance.now() - t0) / (s.t * 60); if (s.over > 0) w++; why[s.over > 0 ? 'win' : s.why || 'time'] = (why[s.over > 0 ? 'win' : s.why || 'time'] ?? 0) + 1; k += s.kills / (s.total + 5 * (s.machines.length - 1)); ks.push(s.kills); tt += s.t; rel += s.releases; first += f; }
  ks.sort((a, b) => a - b);
  console.log(b.padEnd(9), `win ${(100 * w / N).toFixed(0)}%`, `kills ${(k / N * 100).toFixed(0)}% median ${ks[N >> 1]} p10 ${ks[N * .1 | 0]} p90 ${ks[N * .9 | 0]}`, `time ${(tt / N).toFixed(0)}s`, `cuts ${(rel / N).toFixed(1)}`, `span ${(sp / (rel || 1)).toFixed(0)}`, `first cut ${(first / N).toFixed(1)}s kills@6s ${(fk / N).toFixed(0)}`, `landing ${(land / (ln || 1)).toFixed(2)}s`, `forthits ${(fh / N).toFixed(1)}`, JSON.stringify(why), `${(ms / N).toFixed(3)}ms/step`);
}
