import type { Card, Plan } from './rival';
import type { Sent } from './strike';

/* REVENGE. Break a rival's bridge and he comes back the next day with exactly what you sent him, in the order you sent it.
   Only this browser knows about it; nothing leaves the phone. No drawing here. */
export interface Debt { id: string; name: string; at: number; sent: [number, Sent][] }
const KEY = 'deadstill.revenge', HOUR = 3.6e6;
const all = (): Debt[] => { try { const o = JSON.parse(localStorage.getItem(KEY) ?? '[]'); return Array.isArray(o) ? o.filter((d) => d && typeof d.id === 'string' && typeof d.at === 'number' && Array.isArray(d.sent)) : []; } catch { return []; } };
const put = (l: Debt[]) => { try { localStorage.setItem(KEY, JSON.stringify(l)); } catch { /* private window */ } };
/** he remembers the last beating only */
export const owe = (d: Debt) => put([...all().filter((o) => o.id !== d.id), d]);
export const settle = (id: string) => put(all().filter((o) => o.id !== id));
/** ready once a night has passed: at least five hours, and another day. A day turns at five in the morning, so a game after midnight still belongs to the evening */
export const ripe = (at: number, now = Date.now()) => now - at > 5 * HOUR && new Date(now - 5 * HOUR).toDateString() !== new Date(at - 5 * HOUR).toDateString();
/** a night slept in the game is a night: whoever you owe is ready in the morning */
export const sleptOn = () => put(all().map((d) => ({ ...d, at: 0 })));
/** who is coming, ready or not */
export const next = (): Debt | null => all().sort((a, b) => a.at - b.at)[0] ?? null;
export const due = (now = Date.now()): Debt | null => all().filter((d) => ripe(d.at, now)).sort((a, b) => a.at - b.at)[0] ?? null;
const AS: Record<Sent, Card> = { jet: 'jet', charge: 'charge', train: 'train', volley: 'volley', tower: 'tower' };
/** a quiet look at his army before the first thing comes */ const FIRST = 5;
/** what each does to his own gate when you throw it back: the more you sent, the thicker the gate he comes with */ const WORTH: Record<Sent, number> = { jet: 0.06, charge: 0.09, train: 0.11, volley: 0.05, tower: 1 };
/** when the last of it is on its way */ export const spent = (p: Plan) => p.beats[p.beats.length - 1][0] + 0.5;
/** what you sent, coming the other way. A short attack comes round again, as every plan does */
export const plan = (d: Debt): Plan => {
  const beats: Plan['beats'] = [], sent = d.sent.length ? d.sent : [[0, 'jet'] as [number, Sent]], T = sent.filter(([, k]) => k === 'tower').length; let last = 0, prev = 0;
  for (const [t, k] of sent.filter(([, k]) => k !== 'tower')) { last = beats.length ? last + Math.min(2.8, Math.max(1.1, (t - prev) * 0.9)) : FIRST; prev = t; beats.push([last, AS[k] ?? 'jet']); }
  for (let i = 0; i < T; i++) { last = beats.length ? last + (i ? 7 : 3) : FIRST; beats.push([last, 'tower']); }   // the biggest thing you sent comes last
  return { name: 'With everything you sent', gate: Math.max(0.35, sent.reduce((a, [, k]) => a + (WORTH[k] ?? 0.06), 0) * 0.62), ramp: 0.75, beats };
};
/** what is still to come at t seconds into his attack */
export const left = (p: Plan, t: number) => { const o: Partial<Record<Sent, number>> = {}; for (const [at, c] of p.beats) o[c as Sent] = (o[c as Sent] ?? 0) + (at > t ? 1 : 0); return o; };
/** in words, for the radio: '3 jets, 2 trains and a tower' */
export const words = (d: Debt) => { const N: Record<Sent, [string, string]> = { jet: ['a jet', 'jets'], charge: ['a regiment', 'regiments'], train: ['a train', 'trains'], volley: ['a volley', 'volleys'], tower: ['a tower', 'towers'] }, c = count(d.sent), l = (Object.keys(c) as Sent[]).map((k) => c[k] === 1 ? N[k][0] : `${c[k]} ${N[k][1]}`); return l.length > 1 ? `${l.slice(0, -1).join(', ')} and ${l[l.length - 1]}` : l[0] ?? 'his army'; };
export const count = (sent: [number, Sent][]) => { const o: Partial<Record<Sent, number>> = {}; for (const [, k] of sent) o[k] = (o[k] ?? 0) + 1; return o; };
/** the day is spent at the bridge or at the clock tower. He may come two days running; then the fields have their turn and he waits */
export const bridgeNext = () => { try { const last = localStorage.getItem('day.last'); return last === 'bridge' ? !!next() && Number(localStorage.getItem('day.bridges') ?? 1) < 2 : last === 'tower'; } catch { return false; } };
