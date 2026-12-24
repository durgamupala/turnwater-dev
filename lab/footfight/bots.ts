/* Hands of three kinds play the walking gun fight by the hundred: node bots.js <fights> [free|mark|tap]. (game/src/footfight/hand.ts)
   Build: cd game; node -e "import('vite').then((v) => v.build({ configFile: false, publicDir: false, logLevel: 'error', build: { ssr: '../lab/footfight/bots.ts', outDir: '/tmp/ff', emptyOutDir: false } }))" */
import { FootFight, type Aim } from '../../game/src/footfight/fight';
import { Hand, type Skill } from '../../game/src/footfight/hand';
const DT = 1 / 30, [, , N = '100', ONLY] = process.argv;
export function play(aim: Aim, skill: Skill, seed: number, hard = 1) {
  const S = new FootFight(aim, seed, hard), hand = new Hand(skill, DT); let tries = 0;
  while (S.t < 420 && S.over !== 'won') { if (S.over === 'lost') { if (++tries >= 6) break; S.again(); hand.reset(); } S.step(DT, hand.next(S)); S.ev.length = 0; }
  return { won: S.over === 'won', tries, t: S.t, S };
}
for (const aim of (ONLY ? [ONLY] : ['free', 'mark', 'tap']) as Aim[]) for (const hand of ['slow', 'new', 'good'] as const) {
  const n = +N, r = Array.from({ length: n }, (_, k) => play(aim, hand, k * 77 + 5)), av = (f: (x: (typeof r)[0]) => number) => (r.reduce((a, x) => a + f(x), 0) / n).toFixed(1), lost: Record<string, number> = {}; for (const x of r) for (const [k, v] of Object.entries(x.S.stat.lost)) lost[k] = (lost[k] ?? 0) + v;
  console.log(aim.padEnd(5), hand.padEnd(5), `done ${Math.round((r.filter((x) => x.won).length / n) * 100)}%`, `first try ${Math.round((r.filter((x) => x.won && !x.tries).length / n) * 100)}%`, `falls ${av((x) => x.tries)}`, `time ${av((x) => x.t)}`, `metres ${av((x) => x.S.stat.metres)}`, `in cover ${av((x) => (x.S.stat.coverT / Math.max(1, x.S.stat.fightT)) * 100)}%`, `hits ${av((x) => (x.S.stat.hits / Math.max(1, x.S.stat.shots)) * 100)}%`, `rolls ${av((x) => x.S.stat.rolls)} climbs ${av((x) => x.S.stat.climbs)}`, JSON.stringify(lost));
}
