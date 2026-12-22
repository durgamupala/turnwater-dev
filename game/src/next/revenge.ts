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
export const due = (now = Date.now()): Debt | null => all().filter((d) => ripe(d.at, now)).sort((a, b) => a.at - b.at)[0] ?? null;
const AS: Record<Sent, Card> = { jet: 'jet', charge: 'charge', train: 'train', volley: 'volley', tower: 'tower' };
/** what you sent, coming the other way. A short attack comes round again, as every plan does */
export const plan = (d: Debt): Plan => {
  const beats: Plan['beats'] = []; let last = 0; for (const [t, k] of d.sent) { last = Math.max(last + 0.45, 3 + t * 0.55); beats.push([last, AS[k] ?? 'jet']); }
  if (!beats.length) beats.push([3, 'jet']); return { name: 'With everything you sent', gate: 1.2, ramp: 0.8, beats };
};
/** what is still to come at t seconds into his attack */
export const left = (p: Plan, t: number) => { const o: Partial<Record<Sent, number>> = {}; for (const [at, c] of p.beats) o[c as Sent] = (o[c as Sent] ?? 0) + (at > t ? 1 : 0); return o; };
export const count = (sent: [number, Sent][]) => { const o: Partial<Record<Sent, number>> = {}; for (const [, k] of sent) o[k] = (o[k] ?? 0) + 1; return o; };
