// Echo Raids, what this player has: the Echoes their fights left behind, which three guard the fire, embers, stars.
// Kept on this device ('tw.raids'). No three.js and no DOM: the menus read it too.
//   practice camps  made by us from recorded fights, and always labelled so: 3 stars each, embers for every new star
//   a friend's camp comes in a link (?s=raid&c=...), theirs for real, with no server in between
//   the night       the Unturner's Hollow test the fire once a day while you are away; your guards answer for it
import { local } from '../ui/settings';
import { raidDay, isOpen } from './daily';
import { FIRST, MAX_GUARDS, MAX_LEVEL, SECOND, campName, pack, unpack, type Camp, type Guard, type Life } from './echoes';

export interface Echo { id: number; life: Life; level: number }
export interface Night { came: number; held: number; embers: number }
export interface Raids { name: [number, number]; embers: number; next: number; roster: Echo[]; guard: number[]; stars: Record<string, number>; friends: Record<string, number>; night: number; news: Night | null; firsts: string[] }
export const KEEP = 6;

const PRACTICE_TEXT = [
  'ARIGAAABAdwABAUIAijMHL0bkxuSIoUigAI-tEOpR58_ljmKMIACO7M0pzOZN4tBgS-AA4qAeIBmgFSAQoAwgAMagBqAKIAhgBKAD4ADioB4gGaAVIBCgDCAAyiAKIAogB2AEIAPgAOJgHeAZYBTgEGAMIB2LA',
  'AQMOAAABAXgTDjwIASdcI18iXyJfIl8TgAEMchZPFk8WTxhvI4ABFJ4VnROeGIsggCGAARitGJsYmxibGZYRgAEbXiBVKWQodSSEIYABLqUuli-TKoUhfyqAASZqGG4Wdh5-FIAUgAF2Z2pqXG5Oc0B5MYAI7Q',
  'AQwHAAACAXgTDjwIASdcI18iXyJfIl8TgAEMchZPFk8WTxhvI4ABFJ4VnROeGIsggCGAARitGJsYmxibGZYRgAEbXiBVKWQodSSEIYABLqUuli-TKoUhfyqAASZqGG4Wdh5-FIAUgAF2Z2pqXG5Oc0B5MYAB3AAEBQgCKMwcvRuTG5IihSKAAj60Q6lHnz-WOYowgAI7szSnM5k3i0GBL4ADioB4gGaAVIBCgDCAAxqAGoAogCGAEoAPgAOKgHiAZoBUgEKAMIADKIAogCiAHYAQgA-AA4mAd4BlgFOAQYAwgA3u',
  'AQgCAAACAWcsDlEIATyUN480ijKGMYIxgAFGXideJl4kXiReI4ABDmsscid4Fn8UgBSAAQyqDKoMqhGBEIAQgAFRY0JmOmgubiZ3IYABFGsPgA-AD4APgA-AASSUJYsigSGAIYAhgAEVYRdtFX0gfRWAFYABVywOTAgBFKIUohyTHJERgBGAASJmImYiZiJmG3YpgAEMjRtuE4ATgBOAE4ABQW1BbTxvNXclfCKAAS9yI3khfjN9I30ggAE2bTZtM28beh58KoABDAQV7RqKS4JBgDCAASiSM448jDeDJoAkgJMT',
  'AQoRAAADAVcsDkwIARSiFKIckxyREYARgAEiZiJmImYiZht2KYABDI0bbhOAE4ATgBOAAUFtQW08bzV3JXwigAEvciN5IX4zfSN9IIABNm02bTNvG3oefCqAAQwEFe0aikuCQYAwgAEokjOOPIw3gyaAJIAB3AAEBQgCKMwcvRuTG5IihSKAAj60Q6lHnz-WOYowgAI7szSnM5k3i0GBL4ADioB4gGaAVIBCgDCAAxqAGoAogCGAEoAPgAOKgHiAZoBUgEKAMIADKIAogCiAHYAQgA-AA4mAd4BlgFOAQYAwgAF4Ew48CAEnXCNfIl8iXyJfE4ABDHIWTxZPFk8YbyOAARSeFZ0TnhiLIIAhgAEYrRibGJsYmxmWEYABG14gVSlkKHUkhCGAAS6lLpYvkyqFIX8qgAEmahhuFnYefhSAFIABdmdqalxuTnNAeTGAYUI',
  'AQ4KAAADAWcsDlEIATyUN480ijKGMYIxgAFGXideJl4kXiReI4ABDmsscid4Fn8UgBSAAQyqDKoMqhGBEIAQgAFRY0JmOmgubiZ3IYABFGsPgA-AD4APgA-AASSUJYsigSGAIYAhgAEVYRdtFX0gfRWAFYABWB0OWQgCMIIwgjCCMIIwgTCAAjJ7Mns5fDJ8MX4xgAIzhDGDMIIwgTCAMIACMXsxfTF-MH8wgDCAAjGDMYMxgjCBMIEwgAMxgDGAMYAxgDGAMYADKH0ofSh9KHwofiiAAh2HKockhyKFHYEdgAFXHwtVCAIxezF8MX4xfzF_MYACYHxgfGB8VH5CfzCAAiyNLI0pkTCKJYEigAJJe0l7SXtJe0B8MIACNIU2hjV4OIc2hi-AAj99P31AgUCBP4AwgAKEdHR3ZHpTfUJ_MIADdXhjeFF4P3g0ejGAZrk',
  'ARYIAAADAlcfC1UIAjF7MXwxfjF_MX8xgAJgfGB8YHxUfkJ_MIACLI0sjSmRMIolgSKAAkl7SXtJe0l7QHwwgAI0hTaGNXg4hzaGL4ACP30_fUCBQIE_gDCAAoR0dHdkelN9Qn8wgAN1eGN4UXg_eDR6MYACz0YLYggCQIgyiDGFMIMwgTCAAkh5SHlIeUh5P3swgAI2rDCgL44vjTd7KIACI6YkpCqMKowthiGAA2J1ZHdadUl0O3kxgAIzgjSCQXw7gDmGMYACaX5Vf1J_TH9BgDCAAkJxT3hYe1R_QoAwgAJYHQ5ZCAIwgjCCMIIwgjCBMIACMnsyezl8MnwxfjGAAjOEMYMwgjCBMIAwgAIxezF9MX4wfzCAMIACMYMxgzGCMIEwgTCAAzGAMYAxgDGAMYAxgAMofSh9KH0ofCh-KIACHYcqhySHIoUdgR2Axx0',
  'AQ8WAAADBEZEC2MIARhXGVoZWhZaHYEjgAIMpw6QHXwcgByAHIACDI4WgCGBHIIxgCKAAiWLJIcjhSKDIoIigAI0ijOIMoYyhTGCMYACMoUyhTiEQYMxgzGAAjGGMYMxgzGCMIEwgAIjjCKIIocihzR_IYAEcT8PXAgCKXspeyl7KXsviyl_Aop3eXhnelJ9QH8ugAKPgXmAZ4BVgEOAMYACOZRLhUuFS4VBgS-AAlp1XHVcdU13PXowgAIyhjKEMYMxgjGBMYADZ25mcVd0RXQ5eTCAAxqmGqYnpiaUNYAxgATPRgtiCAJAiDKIMYUwgzCBMIACSHlIeUh5SHk_ezCAAjasMKAvji-NN3sogAIjpiSkKowqjC2GIYADYnVkd1p1SXQ7eTGAAjOCNIJBfDuAOYYxgAJpflV_Un9Mf0GAMIACQnFPeFh7VH9CgDCAh0c',
];
/** eight camps built by us, easiest first. Their Echoes were recorded in real fights by our own test players (bots) */
export const PRACTICE: Camp[] = PRACTICE_TEXT.map((t) => unpack(t)!);

const pick = (n: number) => { try { return crypto.getRandomValues(new Uint32Array(1))[0] % n; } catch { return Math.floor(Math.random() * n); } };
function read(): Raids {
  let v: Partial<Raids> = {}; try { v = JSON.parse(local.get('raids') ?? '{}') ?? {}; } catch { /* a broken save starts over */ }
  const r: Raids = { name: v.name ?? [pick(FIRST.length), pick(SECOND.length)], embers: v.embers ?? 0, next: v.next ?? 1, roster: v.roster ?? [], guard: v.guard ?? [], stars: v.stars ?? {}, friends: v.friends ?? {}, night: v.night ?? 0, news: v.news ?? null, firsts: v.firsts ?? [] };
  if (!v.name) write(r);
  return r;
}
function write(r: Raids) { local.set('raids', JSON.stringify(r)); }

/** the state now; a night that passed since the last look has been fought */
export function raids(d = raidDay()): Raids {
  const r = read();
  if (!r.night) { r.night = d; write(r); }
  else if (d > r.night) { if (r.guard.length && isOpen()) { r.news = night(r, d); r.embers += r.news.embers; } r.night = d; write(r); }
  return r;
}
/** four attacks, each harder than the last, against what the guards are worth. The date is the dice, so a reload changes nothing */
export function night(r: Raids, d: number): Night {
  const worth = guards(r).reduce((s, e) => s + 20 + e.life.rating * 0.5 + (e.level - 1) * 18, 0); let held = 0, h = Math.imul(d, 2654435761) >>> 0;
  for (let k = 1; k <= 4; k++) { h = Math.imul(h ^ (h >>> 15), 2246822519) >>> 0; const luck = 0.8 + (h >>> 24) / 256 * 0.4; if (worth * luck > 34 * k + (k - 1) * 14) held++; else break; }
  return { came: 4, held, embers: held * 8 };
}
export function clearNews() { const r = read(); r.news = null; write(r); }
export const guards = (r: Raids) => r.guard.map((id) => r.roster.find((e) => e.id === id)).filter((e): e is Echo => !!e);
export const strength = (e: Echo) => e.life.rating + (e.level - 1) * 20;

/** a won fight leaves an Echo. It joins the roster if it beats the weakest, and takes a guard's place only if a place is free */
export function learn(life: Life | null | undefined): Echo | null {
  if (!life) return null; const r = raids(), e: Echo = { id: r.next++, life, level: 1 };
  if (r.roster.length >= KEEP) {
    const weak = r.roster.filter((x) => !r.guard.includes(x.id)).sort((a, b) => strength(a) - strength(b))[0];
    if (!weak || strength(weak) >= strength(e)) return null;
    r.roster = r.roster.filter((x) => x !== weak);
  }
  r.roster.push(e); if (r.guard.length < MAX_GUARDS) r.guard.push(e.id); write(r); return e;
}
/** put an Echo on guard, or stand it down; a full guard swaps out its weakest. The last guard stays */
export function toggle(id: number) {
  const r = read(); if (!r.roster.some((e) => e.id === id)) return r;
  if (r.guard.includes(id)) { if (r.guard.length > 1) r.guard = r.guard.filter((x) => x !== id); }
  else { if (r.guard.length >= MAX_GUARDS) { const weak = guards(r).sort((a, b) => strength(a) - strength(b))[0]; r.guard = r.guard.filter((x) => x !== weak.id); } r.guard.push(id); }
  write(r); return r;
}
export const tendCost = (e: Echo) => e.level >= MAX_LEVEL ? 0 : 30 * e.level;
export function tend(id: number): boolean {
  const r = read(), e = r.roster.find((x) => x.id === id); if (!e) return false; const c = tendCost(e); if (!c || r.embers < c) return false;
  r.embers -= c; e.level++; write(r); return true;
}
export function myCamp(r = read()): Camp | null { const g = guards(r); return g.length ? { name: r.name, trophies: 0, guards: g.map(({ life, level }) => ({ life, level })) } : null; }

// ---------- the raid this page is for ----------
export interface Target { camp: Camp; kind: 'practice' | 'friend' | 'player'; key: string; label: string; revenge?: boolean; sentries: Guard[] }
/** a camp with fewer than three Echoes is not a walkover: sentries of ours, plain fighters without powers, stand in the empty places */
const sentries = (c: Camp): Guard[] => Array.from({ length: MAX_GUARDS - c.guards.length }, () => ({ level: 1, life: { ...PRACTICE[0].guards[0].life, freeze: 0, rewind: 0 as const } }));
/** the player's camp picked on the raids screen (net/raids.ts), kept so the raid page has it before anything loads */
export interface Foe { id: string; camp: string; name: [number, number]; trophies: number; revenge: boolean }
export const foe = (): Foe | null => { try { return JSON.parse(local.get('foe') ?? 'null'); } catch { return null; } };
export function setFoe(f: Foe) { local.set('foe', JSON.stringify(f)); return `?s=raid&t=${f.id}`; }
export function target(q = new URLSearchParams(location.search)): Target | null {
  const c = q.get('c'); if (c) { const camp = unpack(c); return camp ? { camp, kind: 'friend', key: c.slice(-24), label: 'A friend\u2019s camp', sentries: sentries(camp) } : null; }
  const t = q.get('t'); if (t) { const f = foe(), camp = f && f.id === t ? unpack(f.camp) : null; return f && camp ? { camp: { ...camp, name: f.name, trophies: f.trophies }, kind: 'player', key: t, label: f.revenge ? 'Your revenge' : 'Another player\u2019s camp', revenge: f.revenge, sentries: sentries(camp) } : null; }
  const k = Number(q.get('p') ?? nextPractice()), camp = PRACTICE[k]; return camp ? { camp, kind: 'practice', key: String(k), label: `Practice camp ${k + 1} of ${PRACTICE.length}`, sentries: [] } : null;
}
/** the first camp not yet beaten, or the first without all its stars, or the last */
export function nextPractice(r = read()) { const s = PRACTICE.map((_, k) => r.stars[k] ?? 0), a = s.indexOf(0), b = s.findIndex((x) => x < 3); return a >= 0 ? a : b >= 0 ? b : PRACTICE.length - 1; }
export const starsWon = (r: Raids) => PRACTICE.reduce((s, _, k) => s + (r.stars[k] ?? 0), 0);

export interface Reward { embers: number; newStars: number; best: number }
export function reward(t: Target, stars: number): Reward {
  const r = raids(); let embers = 0, newStars = 0, best = stars;
  if (t.kind === 'practice') { const had = r.stars[t.key] ?? 0; best = Math.max(had, stars); newStars = best - had; r.stars[t.key] = best; embers = newStars * 15 + (newStars || !stars ? 0 : 3); }
  else if (t.kind === 'player') embers = stars * 15;
  else { const d = raidDay(); if (stars && r.friends[t.key] !== d) { embers = stars * 10; r.friends[t.key] = d; for (const k of Object.keys(r.friends)) if (r.friends[k] < d - 2) delete r.friends[k]; } }
  r.embers += embers; write(r); return { embers, newStars, best };
}
/** players' raids on this camp, told once: what they carried off (never more than a fifth of what you hold), and what your Echoes raked up by holding */
export function raided(fresh: { stars: number }[]) {
  const r = read(); let lost = 0, won = 0; for (const x of fresh) { if (x.stars) lost += x.stars * 5; else won += 10; }
  lost = Math.min(lost, Math.floor(r.embers / 5)); if (lost || won) { r.embers += won - lost; write(r); } return { lost, won, held: fresh.filter((x) => !x.stars).length };
}
export const raidLink = (camp: Camp) => `${location.origin}${location.pathname}?s=raid&c=${pack(camp)}`;
export { campName };
