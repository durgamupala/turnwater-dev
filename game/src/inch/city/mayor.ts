/* A quiet computer mayor: lives through the evenings nobody played (a scene opened out of order), and plays for the checks. No picture. */
import { CAMP, City, DAYS, RIGHT, touches, type Job, type P, type Project, type StreetId } from './rules.ts';
export const arc = (r: number, a: number, w: number): P[] => [...Array(20)].map((_, i) => [Math.cos(a + (w * i) / 19) * r, Math.sin(a + (w * i) / 19) * r]);
const slant = (a: number): P[] => [...Array(20)].map((_, i) => { const r = 84 - i * 3, k = a + i * 0.045; return [Math.cos(k) * r, Math.sin(k) * r]; });
/** a street that fits */
export function street(c: City): P[] { const k = c.streets.length; for (let t = 0; t < 60; t++) { const l = slant(0.5 + k * 1.57 + t * 0.37); if (c.tryLine(l).ok) return l; } for (let r = 80; r > 26; r -= 6) for (let a = 0; a < 6.2; a += 0.3) { const l = arc(r, a, 60 / r); if (c.tryLine(l).ok) return l; } return []; }
/** a wall or a path that can be dug */
export function trench(c: City): { k: 'wall' | 'path'; line: P[] } | null { const known = c.camps.slice(0, c.known).map(CAMP); for (const a of known) for (const r of [92, 86, 80, 74, 66]) for (const o of [0, 0.2, -0.2]) { const line = arc(r, a + o - 21 / r, 42 / r); if (tryDig(c, 'wall', line)) return { k: 'wall', line }; }
  for (const s of c.streets) for (const p of s.line) { const a = Math.atan2(p[1], p[0]), R = Math.hypot(p[0], p[1]), line: P[] = [[Math.cos(a) * R, Math.sin(a) * R], [Math.cos(a) * 18, Math.sin(a) * 18]]; if (tryDig(c, 'path', line) && touches(line, s)) return { k: 'path', line }; } return null; }
const tryDig = (c: City, k: 'wall' | 'path', l: P[]) => { const t = Object.assign(new City(1), { ...c, works: [...c.works], streets: c.streets }); return t.work1(k, l); };
/** who does what tonight */
export function jobs(c: City) { const S = c.streets.map((s) => s.id).filter((s) => !c.asleep(s)), J: Partial<Record<StreetId, Job>> = {}, free = [...S], take = (s: StreetId | undefined, j: Job) => { if (s && free.includes(s)) { J[s] = j; free.splice(free.indexOf(s), 1); } }; c.plan = [];
  if (S.length > 1) for (const t of c.threats) take(RIGHT[t], 'guard'); let b = c.bread; while (free.length && b < c.eat + 1) { const s = free[free.length - 1]; b += c.yieldOf(s, 'bread'); take(s, 'bread'); }
  while (free.length) { const o = c.open().filter((p) => c.cost(p, free[0]) <= c.wood), p: Project | undefined = o.find((x) => x.p === 'between') ?? (c.i < 9 ? o.find((x) => x.p === 'house') : undefined) ?? o.find((x) => x.p === 'raise') ?? o[0]; if (p && !c.plan.length) { c.plan.push({ ...p, by: free[0] }); take(free[0], 'build'); } else take(free[0], 'wood'); } c.jobs = J; }
/** one whole evening */
export function live(c: City) { if (c.last) return; const w = c.waits; if (w) c.draw(w, street(c)); if (c.visit) c.answer(c.visit, c.i % 2 === 0); if (c.digging) { const t = trench(c); if (t) c.work1(t.k, t.line); } jobs(c); c.sleep(); }
/** everything up to the evening of that day */
export function until(c: City, day: number) { const i = day > DAYS[DAYS.length - 1] ? DAYS.length : Math.max(0, DAYS.findIndex((d) => d >= day)); while (c.i < i) live(c); return c; }
