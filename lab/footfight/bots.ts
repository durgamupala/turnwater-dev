/* Hands of three kinds play the walking gun fight by the hundred, in the real street: bash build.sh, then node /tmp/ff/bots.js <fights> [slow|new|good|all] [street|six|train] [duck] [with=rifle|scatter|glass: only this long gun] (noplan: he never stops the street; duck: cover does not take itself, he presses the button; game/src/foot/hand.ts).
   walls.json = the walls of the town as walk.ts has them (s, w, half sizes, turn, top, thin); written by dump.cjs when the town changes. */
import { FootFight, type Long } from '../../game/src/foot/rules';
import { battlefield, sixmen } from '../../game/src/foot/battlefield';
import { trainfight } from '../../game/src/foot/bridgefight';
import { Hand, type Skill } from '../../game/src/foot/hand';
import WALLS from './walls.json';
/** the train on the bridge: a from, to, b from, to, top, thin (as bridge.ts has them) */
const DECK: [number, number, number, number, number, boolean?][] = [[18, 29, -0.1, 2.8, 3.3], [32, 43, -0.1, 2.8, 1.5], [46, 57, -0.1, 2.8, 3.3], [60, 71, -0.1, 2.8, 3.3], [-0.2, 110, 3.7, 4.02, 0.95, true], [-0.2, 110, -4.02, -3.7, 0.95, true]];
/** gifts=watch2,clip1: what his nights gave him (nights.ts) */ const GIFTS_ON = process.argv.find((a) => a.startsWith('gifts='))?.slice(6).split(',').reduce((o, q) => ({ ...o, [q.slice(0, -1)]: +q.slice(-1) }), {} as Record<string, number>);
const DT = 1 / 30, [, , N = '100', ONLY, PLACE = 'street'] = process.argv, F = { x: (s: number) => s, z: (w: number) => -w }, TRAIN = PLACE === 'train', AREA = TRAIN ? trainfight({ x: F.x, z: (b) => b }, DECK.map(([a0, a1, b0, b1, y1, thin]) => ({ x: (a0 + a1) / 2, z: (b0 + b1) / 2, hx: (a1 - a0) / 2, hz: (b1 - b0) / 2, y1, thin }))) : (PLACE === 'six' ? sixmen : battlefield)(F, WALLS.map(([s, w, hx, hz, turn, y1, thin]) => ({ x: s, z: -w, hx, hz, turn, y1, thin: !!thin })));
const WITH = process.argv.find((a) => a.startsWith('with='))?.slice(5) as Long | undefined, took: Record<string, number> = {};
export function play(skill: Skill, seed: number, hard = 1) {
  const S = new FootFight(AREA, seed, hard, !TRAIN), hand = new Hand(skill, DT); hand.plans = process.argv.includes('noplan') ? 0 : 1; S.manual = process.argv.includes('duck'); S.plans = !process.argv.includes('noplan'); if (GIFTS_ON) S.wear(GIFTS_ON); let tries = 0;
  while (S.t < 420 && S.over !== 'won') { if (S.over === 'lost') { if (++tries >= 6) break; S.again(); hand.reset(); } S.step(DT, hand.next(S)); for (const e of S.ev) if (e.k === 'took') took[e.how!] = (took[e.how!] ?? 0) + 1; if (WITH && S.you.long !== WITH) { S.you.long = WITH; S.you.clip.rifle = S.arms.clip; } S.ev.length = 0; }
  return { won: S.over === 'won', tries, t: S.t, S };
}
for (const hand of (ONLY && ONLY !== 'all' ? [ONLY] : ['slow', 'new', 'good']) as Skill[]) {
  const n = +N, t0 = performance.now(), r = Array.from({ length: n }, (_, k) => play(hand, k * 77 + 5)), av = (f: (x: (typeof r)[0]) => number) => (r.reduce((a, x) => a + f(x), 0) / n).toFixed(1), lost: Record<string, number> = {}; for (const x of r) for (const [k, v] of Object.entries(x.S.stat.lost)) lost[k] = (lost[k] ?? 0) + v;
  console.log(hand.padEnd(5), `done ${Math.round((r.filter((x) => x.won).length / n) * 100)}%`, `first try ${Math.round((r.filter((x) => x.won && !x.tries).length / n) * 100)}%`, `falls ${av((x) => x.tries)}`, `time ${av((x) => x.t)}`, `metres ${av((x) => x.S.stat.metres)}`, `in cover ${av((x) => (x.S.stat.coverT / Math.max(1, x.S.stat.fightT)) * 100)}%`, `hits ${av((x) => (x.S.stat.hits / Math.max(1, x.S.stat.shots)) * 100)}%`, `caught ${av((x) => x.S.stat.caught)} sent ${av((x) => x.S.stat.sent)}`, `rolls ${av((x) => x.S.stat.rolls)} climbs ${av((x) => x.S.stat.climbs)}`, JSON.stringify(lost), `took ${JSON.stringify(took)}`, `plans ${av((x) => x.S.stat.plans)} there ${av((x) => x.S.stat.planned)}`, `${((performance.now() - t0) / r.reduce((a, x) => a + x.t / DT, 0)).toFixed(3)} ms a step`);
}
