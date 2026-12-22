// The Daily Rift: one raid a day, the same for every player. The Unturner's raid arrives at 18:00 UTC (10 PM Dubai)
// and stays open until the next one. Its date is the seed: it sets the night's name, sky, waves and sides, so two
// players on the same day fight the same fight and can compare scores.
//   hold it     -> win a thing back for the Archive (stolen things come back first), streak +1
//   lose it     -> try again until the raid closes
//   never came  -> the streak ends and he takes one thing out of the Archive (won back by holding the next raid)
// No three.js and no DOM here: the title screen reads it too. Everything is kept on this device ('tw.rift').
import { local } from '../ui/settings';
import type { Kind, Spawn } from './arena';

export const RAID_HOUR = 18, DAY_MS = 86400000;
const OFF = RAID_HOUR * 3600000;
/** which raid is open now (days since 1970, turning over at RAID_HOUR UTC) */
export const raidDay = (t = Date.now()) => Math.floor((t - OFF) / DAY_MS);
/** when raid `d` closes and the next one arrives */
export const raidEnds = (d: number) => (d + 1) * DAY_MS + OFF;
/** the raid this page is playing: fixed at load, so a fight begun at 17:58 still counts for the night it began */
export const runDay = raidDay();
export const dayLabel = (d: number) => new Date(d * DAY_MS + OFF).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', timeZone: 'UTC' });

// ---------- the seed ----------
function rng(seed: number) { let a = Math.imul(seed ^ 0x5eab1e, 0x9e3779b1) >>> 0; return () => { a = (a + 0x6d2b79f5) >>> 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
/** what each wave is made of (r runner, b brute, s snatcher, t thrower), the pace, and how sides are picked */
export interface Night { id: string; name: string; line: string; sky: string; waves: [string, string, string]; pace: number; sides: 'any' | 'one' | 'all' }
export const NIGHTS: Night[] = [
  { id: 'pack', name: 'The Pack', line: 'Runners, and nothing but runners. They never come alone.', sky: 'night', waves: ['rrrrrr', 'rrrrrrrrrr', 'rrrrrrrrrrrr'], pace: 0.7, sides: 'any' },
  { id: 'shards', name: 'Shard Storm', line: 'Throwers at every wood edge. Stand still and you are finished.', sky: 'night', waves: ['rrtrr', 'rtrtrrtr', 'rtrtbrtrtrrr'], pace: 0.9, sides: 'all' },
  { id: 'thieves', name: 'Two Thieves', line: 'They are not here for you. Watch the fire.', sky: 'night', waves: ['rrrrr', 'rrsrrtrr', 'rrtrsrrbrrtr'], pace: 0.9, sides: 'all' },
  { id: 'giants', name: 'The Broken Giants', line: 'Two of the big ones tonight. Freeze first, then hit.', sky: 'night', waves: ['rrrrr', 'brrrtrrr', 'rbrrtrsrrrtr'], pace: 0.9, sides: 'any' },
  { id: 'oneroad', name: 'One Road In', line: 'Every one of them comes from the same dark. Hold the line.', sky: 'night', waves: ['rrrrrr', 'rrtrrrtrr', 'rrbrrtrrbrrr'], pace: 0.75, sides: 'one' },
  { id: 'surround', name: 'From Every Side', line: 'Three wood edges, all at once. Never stop turning.', sky: 'night', waves: ['rrrr', 'rrrtrrsr', 'rrrtbrrrtsrr'], pace: 0.75, sides: 'all' },
];
/** one night per raid; every night comes up once before any repeats */
export function nightOf(d: number): Night {
  const n = NIGHTS.length, block = Math.floor(d / n), i = ((d % n) + n) % n, deal = (b: number) => { const r = rng(b * 7919 + 11), a = NIGHTS.map((_, k) => k); for (let k = n - 1; k > 0; k--) { const j = Math.floor(r() * (k + 1)); [a[k], a[j]] = [a[j], a[k]]; } return a; };
  const a = deal(block), before = deal(block - 1); if (a[0] === before[n - 1]) [a[0], a[1]] = [a[1], a[0]];   // never the same night twice running
  return NIGHTS[a[i]];
}
const KINDS: Record<string, Kind> = { r: 'runner', b: 'brute', s: 'snatcher', t: 'thrower' };
/** the night's three waves, in the fight's own shape. Same day, same waves, on every device. */
export function dailyWaves(d: number): Spawn[][] {
  const N = nightOf(d), r = rng(d), road = Math.floor(r() * 3);
  return N.waves.map((mix, wi) => {
    // shuffle who comes when, but the first two are always runners in the opening wave, so a fight never opens on a surprise
    const order = mix.split(''); for (let k = order.length - 1; k > (wi === 0 ? 2 : 0); k--) { const j = (wi === 0 ? 2 : 0) + Math.floor(r() * (k + 1 - (wi === 0 ? 2 : 0))); [order[k], order[j]] = [order[j], order[k]]; }
    let at = 0.5, side = Math.floor(r() * 3);
    return order.map((c, k) => {
      if (N.sides === 'one') side = road; else if (N.sides === 'all') side = (side + 1 + Math.floor(r() * 2)) % 3; else if (k % 2 === 0) side = Math.floor(r() * 3);
      const s = { k: KINDS[c], side, at: Math.round(at * 10) / 10 };
      at += (k % 2 === 0 ? 0.5 + r() * 0.4 : 1.7 + r() * 1.5) * N.pace;   // they come in pairs, with a breath between
      return s;
    });
  });
}

/** what holding the fire, speed and spare lives add to the score */
export const bonus = (kept: boolean, loops: number, secs: number) => kept ? 2000 + Math.max(0, 300 - secs) * 10 + Math.max(0, 3 - loops) * 500 : 0;
/** could night `d` give this score? The most its Hollow are worth, in no less time than they take to come. The board's check against made-up scores */
export function fair(d: number, score: number, kept: boolean, loops: number, secs: number) {
  const w = dailyWaves(d), fought = score - bonus(kept, loops, secs), most = w.reduce((n, x) => n + x.length, 0) * 250 * 5;
  return fought >= 0 && fought <= most && fought % 50 === 0 && (!kept || secs >= w.reduce((n, x) => n + x[x.length - 1].at, 0));
}

// ---------- the Archive: what was cut from history and won back, oldest first ----------
export interface Relic { id: string; name: string; era: string; line: string }
export const RELICS: Relic[] = [
  { id: 'hand_axe', name: 'Hand axe', era: 'Era I', line: 'The first tool. Everything else on this shelf was cut, carved or built by its grandchildren.' },
  { id: 'bone_flute', name: 'Bone flute', era: 'Era I', line: 'Five holes in a vulture bone. Somebody was cold and hungry and made music anyway.' },
  { id: 'reed_basket', name: 'Reed basket', era: 'Era I', line: 'The day people could carry more than two hands hold, they started planning for tomorrow.' },
  { id: 'water_skin', name: 'Water skin', era: 'Era I', line: 'It let the band walk a day away from the river and come back.' },
  { id: 'clay_bowl_fired', name: 'Fired bowl', era: 'Era I', line: 'Mud, until lightning showed them what a fire can do to it.' },
  { id: 'frame_drum', name: 'Frame drum', era: 'Era I', line: 'One skin, one hoop, and thirty people moving as one.' },
  { id: 'flint_sickle', name: 'Flint sickle', era: 'Era I', line: 'The first harvest was a handful of wild grass and a very sharp stone.' },
  { id: 'era1_pump_drill', name: 'Pump drill', era: 'Era I', line: 'Push down, and it spins. The first machine that did more than the hand that worked it.' },
  { id: 'quern', name: 'Quern', era: 'Era II', line: 'Bread begins here, with a very sore pair of arms.' },
  { id: 'bronze_knife', name: 'Bronze knife', era: 'Era II', line: 'Two soft metals, melted together by mistake, came out hard.' },
  { id: 'era2_cart', name: 'Ox cart', era: 'Era II', line: 'The wheel was only half the idea. The other half was the ox.' },
  { id: 'iron_hatchet', name: 'Iron hatchet', era: 'Era III', line: 'It ate forests, and built every ship that found another shore.' },
  { id: 'plank_chest', name: 'Plank chest', era: 'Era III', line: 'Something to lock means something to leave to your children.' },
  { id: 'carved_ladle', name: 'Carved ladle', era: 'Era III', line: 'Nobody needed the carving. That is why it matters.' },
  { id: 'pocket_watch', name: 'Pocket watch', era: 'Era IV', line: 'The first time anyone on Veyra held time in one hand. You know the feeling.' },
  { id: 'era4_locomotive', name: 'Locomotive', era: 'Era IV', line: 'Water, fire and iron, in a hurry.' },
  { id: 'era5_bicycle', name: 'Bicycle', era: 'Era V', line: 'The best use of a pair of legs anyone has found.' },
  { id: 'desk_telephone', name: 'Telephone', era: 'Era V', line: 'A voice, without the person. The first ones were afraid to pick it up.' },
  { id: 'table_lamp', name: 'Table lamp', era: 'Era V', line: 'The night became a choice.' },
  { id: 'era6_biplane', name: 'Biplane', era: 'Era VI', line: 'Cloth, wire and nerve. It flew.' },
  { id: 'flashlight', name: 'Torch lamp', era: 'Era VI', line: 'Ama\u2019s ember, nine thousand years later, with a switch.' },
  { id: 'coffee_machine', name: 'Coffee machine', era: 'Era VII', line: 'Steam once pulled trains. Now it pulls people out of bed.' },
  { id: 'smartphone', name: 'Pocket glass', era: 'Era VII', line: 'Every other thing on this shelf, in your pocket.' },
  { id: 'hw_skytram_cabin', name: 'Sky tram', era: 'Era VIII', line: 'The way home to Highward. The last thread. Your Archive is whole.' },
];
export const relic = (id: string) => RELICS.find((r) => r.id === id);

// ---------- what this player has ----------
export interface News { kind: 'won' | 'taken'; id: string | null; streak: number }   // shown once on the timeline
export interface Rift {
  archive: string[]; taken: string[]; streak: number; topStreak: number;
  first: number | null; held: number | null; settled: number;   // first raid seen, last raid held, last raid day checked for a miss
  day: number; dayBest: number; best: number; bestDay: number | null; news: News | null;
}
const EMPTY: Rift = { archive: [], taken: [], streak: 0, topStreak: 0, first: null, held: null, settled: 0, day: 0, dayBest: 0, best: 0, bestDay: null, news: null };
function read(): Rift { try { const v = JSON.parse(local.get('rift') ?? '{}'); const r = { ...EMPTY, ...v }; r.archive = [...(v.archive ?? [])]; r.taken = [...(v.taken ?? [])]; return r; } catch { return { ...EMPTY, archive: [], taken: [] }; } }
function write(r: Rift) { local.set('rift', JSON.stringify(r)); }

/** the player's state now; a raid that came and went unfought costs the streak and one thing (once per absence) */
export function rift(d = raidDay()): Rift {
  const r = read(); let dirty = false;
  if (r.day !== d && d > r.day) { r.day = d; r.dayBest = 0; dirty = true; }
  if (r.first !== null && d > r.settled) {
    // the first raid you ever see is free to skip: the Unturner only punishes players who know he comes
    const last = Math.max(r.held ?? 0, r.first);
    if (last < d - 1) { const id = r.archive.pop() ?? null; if (id) r.taken.push(id); if (id || r.streak) r.news = { kind: 'taken', id, streak: r.streak }; r.streak = 0; }
    r.settled = d; dirty = true;
  }
  if (dirty) write(r);
  return r;
}
/** the first fight was won: the Archive opens with its first thing, and raids begin */
export function openArchive() { const r = rift(); if (r.first !== null) return; const d = raidDay(); r.first = d; r.settled = d; if (!r.archive.length) r.archive = ['hand_axe']; write(r); }
export const isOpen = () => read().first !== null;
/** what holding the next raid wins: stolen things first, then the next thing in history (null = the shelf is full) */
export function prize(r: Rift): Relic | null { if (r.taken.length) return relic(r.taken[r.taken.length - 1]) ?? null; return RELICS.find((x) => !r.archive.includes(x.id)) ?? null; }
export const isHeld = (r: Rift, d = raidDay()) => r.held !== null && r.held >= d;

export interface Result { score: number; kept: boolean; newBest: boolean; prize: Relic | null; streak: number; firstHold: boolean }
/** a finished run of raid `d` */
export function record(d: number, score: number, kept: boolean): Result {
  const r = rift(Math.max(d, raidDay())); if (r.first === null) { r.first = d; r.settled = d; }
  const newBest = score > r.best; if (newBest) { r.best = score; r.bestDay = d; }
  if (r.day === d) r.dayBest = Math.max(r.dayBest, score);
  let won: Relic | null = null; const firstHold = kept && !isHeld(r, d);
  if (firstHold) {
    won = prize(r); if (won) { r.taken = r.taken.filter((x) => x !== won!.id); r.archive.push(won.id); }
    r.streak = r.held === d - 1 || r.streak === 0 ? r.streak + 1 : 1; r.topStreak = Math.max(r.topStreak, r.streak); r.held = d; r.news = { kind: 'won', id: won?.id ?? null, streak: r.streak };
  }
  write(r); return { score, kept, newBest, prize: won, streak: r.streak, firstHold };
}
export function takeNews(): News | null { const r = read(); const n = r.news; if (n) { r.news = null; write(r); } return n; }

/** a friend's score to beat, from their share link; only for the same night's fight */
export const beat = (() => { try { const q = new URLSearchParams(location.search), b = Number(q.get('beat')); return Number(q.get('d')) === runDay && Number.isInteger(b) && b > 0 && b < 1e6 ? b : 0; } catch { return 0; } })();
export const shareUrl = (score: number) => `${location.origin}${location.pathname}?s=daily&d=${runDay}&beat=${score}`;
export const n0 = (v: number) => Math.round(v).toLocaleString('en-US');
/** hh:mm:ss until `t` */
export function until(t: number, now = Date.now()) { const s = Math.max(0, Math.ceil((t - now) / 1000)); return [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map((x) => String(x).padStart(2, '0')).join(':'); }
