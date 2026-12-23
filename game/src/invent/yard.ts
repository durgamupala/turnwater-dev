import * as THREE from 'three';
import type { Body } from '../next/body';
import type { Use } from '../next/home';
import type { HouseSound } from '../next/housesound';
import { actFor, type Thing } from './acts';
import { Shelf, type Card } from './shelf';
import { dress } from './stuff';

/* The newest inventions, standing where you can walk up and use them. A place in the world gives its free spots; the newest
   things that fit are brought there, one after another, while you play. One that will not load is passed over for the next. */
export interface Spot { x: number; z: number; /** the way it faces */ turn?: number; /** metres of free ground across, and of free air above */ room: number; high?: number; /** where you stand to use it */ from: [number, number] }
const title = (s: string) => s.charAt(0).toUpperCase() + s.slice(1), fits = (c: Card, s: Spot) => Math.max(c.box[1][0] - c.box[0][0], c.box[1][2] - c.box[0][2]) <= s.room && c.box[1][1] - c.box[0][1] <= (s.high ?? 4);
const n1 = (x: number) => String(x >= 10 ? Math.round(x) : Math.round(x * 10) / 10), long = (d: number) => (d >= 730 ? n1(d / 365) + ' years' : n1(d) + ' days');
/** the engine's numbers in a player's words: newtons and degrees mean little on a phone */
const SAY: Record<string, (x: number) => string> = {
  cut: () => 'it cuts', pierce: () => 'it pierces', sew: () => 'it sews', cord_N: (x) => `its cord holds ${n1(x / 9.8)} kilos`, net: () => 'it nets fish', snare: () => 'it catches game', holds_L: (x) => `it holds ${n1(x)} litres`, keep_days: (x) => `it keeps food for ${long(x)}`,
  fire_T: (x) => `its fire reaches ${n1(x)} degrees`, tube: () => 'you can blow through it', clo: () => 'it keeps you warm', shelter_UA: () => 'it gives shelter', height_m: (x) => `it stands ${n1(x)} metres tall`, wound_care: () => 'it dresses wounds', soap: () => 'it washes', cure: () => 'it heals',
  lamp_g_h: () => 'it gives light', light_lm: () => 'it gives light', sound_dB: () => 'it is heard from far away', float_kg: (x) => `it floats ${n1(x)} kilos`, toil_x: (x) => `a load moves ${n1(x)} times easier`, volts: (x) => `it makes a current of ${Math.round(x * 100) / 100} volts`, wire: () => 'it carries a current', wire_km: (x) => `it sends a message ${n1(x)} km`,
  north: () => 'it always turns the same way', magnify: (x) => `it makes things look ${n1(x)} times bigger`, clock_s: () => 'it swings in an even beat', record_years: (x) => `its marks last ${n1(x)} years`, pull_N: () => 'it pulls iron', prism: () => 'it splits light into colours', relay: () => 'it passes a message on',
};
/** the main thing it does, and one more. A line with a number the owner does not want shown is left out */
export const words = (c: Card) => { const a = [c.ability, ...Object.keys(c.can).filter((k) => k !== c.ability && !['cut', 'pierce', 'cord_N', 'tube'].includes(k))].filter((k) => SAY[k] && Number.isFinite(c.can[k])).map((k) => SAY[k](c.can[k])).filter((x) => !/13/.test(x)).slice(0, 2); return a.length ? title(a.join(', and ')) + '.' : c.turns.length ? 'It rolls along the ground.' : `Its makers use it to ${c.use.split(',')[0]}.`; };

export class Yard {
  root = new THREE.Group(); uses: Use[] = []; things: Thing[] = []; missed: { id: string; why: string }[] = [];
  private oak: THREE.Material | null = null;
  constructor(public shelf: Shelf, private me: Body, private snd: HouseSound, private tell: (s: string, sec: number) => void, private groundAt: (x: number, z: number) => number) { }
  async fill(spots: Spot[], /** called as each one arrives */ came?: (t: Thing) => void) {
    await this.shelf.open(); const waiting = [...this.shelf.cards]; let misses = 0;
    for (const s of spots) for (let i = 0; i < waiting.length && misses < 6;) {   // with no connection it gives up after a few
      const c = waiting[i]; if (!fits(c, s)) { i++; continue; } waiting.splice(i, 1);
      try { const o = await this.shelf.bring(c); this.oak ??= await dress('oak'); this.set(c, o, s); came?.(this.things[this.things.length - 1]); break; } catch (e) { misses++; this.missed.push({ id: c.id, why: String((e as Error).message ?? e) }); console.warn('invention left out:', c.id, e); }
    } return this;
  }
  private set(c: Card, o: THREE.Group, s: Spot) {
    o.position.set(s.x, this.groundAt(s.x, s.z), s.z); o.rotation.y = s.turn ?? 0; this.root.add(o); const tall = c.box[1][1] - c.box[0][1], across = Math.max(c.box[1][0] - c.box[0][0], c.box[1][2] - c.box[0][2]);
    if (tall < 0.5 && across < 0.6) {   // small things stand on a block of oak, where you can see them
      const h = Math.max(0.3, Math.min(0.8, (c.parts.some((q) => q.form === 'hollow') ? 0.68 : 0.92) - tall)), w = Math.max(0.34, across + 0.12), g = new THREE.CylinderGeometry(w / 2, w / 2 * 1.06, h + 0.2, 28), uv = g.getAttribute('uv'); for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * w * 3.1, uv.getY(i) * h); const b = new THREE.Mesh(g, this.oak!); b.position.set(s.x, o.position.y + h / 2 - 0.1, s.z); b.castShadow = b.receiveShadow = true; this.root.add(b); o.position.y += h; }
    const t: Thing = { c, o, me: this.me, snd: this.snd, lit: null, end: null }, act = actFor(c), [a, b] = c.box, w = b[0] - a[0], d = b[2] - a[2]; this.things.push(t); const back = Math.max(1, (across * 0.9 + 0.7) / Math.hypot(s.from[0] - s.x, s.from[1] - s.z));   // wide things are seen from further off
    this.me.nav.rect(s.x, s.z, w, d, s.turn ?? 0, 0.2);
    let met = false; this.uses.push({ id: 'inv:' + c.id, say: () => (met ? act.say(t) : `New: ${title(c.name)}`), p: () => o.localToWorld(new THREE.Vector3(0, Math.min(1.5, (b[1] - a[1]) + 0.2), 0)), from: this.me.nav.near(s.x + (s.from[0] - s.x) * back, s.z + (s.from[1] - s.z) * back), near: 5, far: 30, on: () => true,
      run: async () => { this.me.look(o.position.clone().setY(o.position.y + Math.min(1.4, (b[1] - a[1]) * (b[1] - a[1] < 0.5 ? 0.85 : 0.6)))); await this.me.wait(0.35); if (!met) { met = true; this.tell(`${title(c.name)}, made by the people of the ${c.place.replace(/_/g, ' ')}. ${words(c)}`, 6); await this.me.wait(1.2); return; } this.tell(words(c), 4); await act.run(t); } });
  }
  update(dt: number) { for (const t of this.things) t.lit?.(dt); }
}
