import { answers, type Answer } from '../answers';
import { sip } from '../sips';
import type { Sim } from '../sim';
import { C } from './ground';
import type { M5 } from './rules';
/* What stands about under the wells and answers: barrels, ropes up to the yards, pillars with old words on them, the iron gates. Shelves, wheels, boards and the ladder's call belong to the parts themselves. */
const WORDS = ['You feel letters under your thumb: “Mind your head, 1788.” Somebody didn’t, and wrote it down.', 'Forty short strokes, side by side. Somebody counted the days down here.', '“Anna, will you?” And below it, another hand: “Ask me upstairs.”', 'A little fish, cut into the stone. So high up? Then the water’s been here before.'];
export function things(S: Sim, W: M5) { const open = new Map<string, number>(); let n = 0;
  const key = (k: string, i: number) => `${W.part}${k}${i}`, got = (k: string) => open.has(k), take = (k: string) => open.set(k, n++);
  /** what is in a barrel: dealt once per barrel, in turn */
  const barrel = (b: { x: number; y: number; z: number }, i: number): Answer => { const k = key('b', i), full = !got(k), what = (i + W.part.length) % 4; return { at: { x: b.x, y: b.y + 0.85, z: b.z }, name: 'Barrel', s: full ? 'LIFT LID' : what === 0 || what === 2 ? 'DRINK' : 'KNOCK', snd: 'wood',
    say: full ? ['Rainwater, clean and cold.', 'Winter apples, in straw. Nobody will count them.', 'Well water. The best in town, they say.', 'Salt, nails, and ten cartridges wrapped in a shirt.'][what] : what === 0 || what === 2 ? undefined : 'Empty now. It sounds like a drum.',
    go: () => { if (full) W.lids.push({ p: b, what }); if (what === 0 || what === 2) { take(k); if (!full) sip(S, { what: 'water', done: () => { S.you.hp = Math.min(100, S.you.hp + 12); S.you.energy = 1; } }); } else if (full) { take(k); if (what === 1) sip(S, { what: 'apple', done: () => { S.you.hp = Math.min(100, S.you.hp + 25); } }); else S.pool = (S.pool ?? 0) + 10; } } }; };
  const list = (): Answer[] => { const g = W.g, P = W.P, l: Answer[] = []; if (!g || !P || W.ride) return l; const dry = (x: number, z: number) => { const i = g.cell(x, z); return i >= 0 && g.water[i] < 0.5; };
    W.barrels.forEach((b, i) => { if (dry(b.x, b.z)) l.push(barrel(b, i)); });
    /* ropes up to the other yards */ P.wells.forEach((w, i) => { const c = g.at(w.x, w.z); if (!g.open(c) || w.x === P.ladder[0] && w.z === P.ladder[1] || W.part === 'p_5_round' && w.x >= 10) return; const x = g.cx(c) + 0.2, z = g.cz(c), k = key('w', i); l.push({ at: { x, y: g.floor(x, z) + 1.5, z }, name: `Rope to ${w.name}`, s: got(k) ? 'TUG TWICE' : 'PULL ROPE', r: 1.5, snd: 'creak', say: got(k) ? ['Two tugs come back: “We’re still here.”', 'Somebody up there laughs, very far away.'] : 'A bucket comes down with eight cartridges in it, and a note: “Come home dirty.”', go: () => { if (!W.pails.some((q) => q.id === k)) W.pails.push({ p: { x, y: g.floor(x, z), z }, t: 0, id: k }); if (!got(k)) { take(k); S.pool = (S.pool ?? 0) + 8; } } }); });
    /* two pillars of every hall were written on */ g.pillars.slice(0, 2).forEach((p, i) => { if (dry(p.x, p.z + 0.9)) l.push({ at: { x: p.x, y: g.floor(p.x, p.z) + 1.35, z: p.z }, name: 'Old words', s: 'READ', r: 1.5, say: WORDS[(i + W.part.length * 2) % 4], snd: 'chalk' }); });
    /* the iron gates */ for (const q of W.gates) { const c = q.dam.cells, a = c[0], b = c[c.length - 1], x = (g.cx(a) + g.cx(b)) / 2, z = (g.cz(a) + g.cz(b)) / 2; if (q.dam.open) continue; l.push({ at: { x, y: Math.min(...c.map((i) => g.bed[i])) + 1.3, z }, name: 'Iron gate', s: 'LISTEN', r: 1.3 + C * 0.3, snd: 'metal', say: ['You put your ear to it. A whole lake’s breathing behind there.', 'Cold, wet, and as thick as your hand. The wheel moves it, not you.'] }); }
    return l; };
  answers(S, 'p_5_', list); }
