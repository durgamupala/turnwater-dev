import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { dress, stuffs } from './stuff';

/* Everything Veyra's people have invented, as the World Clock wrote it down. The list is read when the game opens, so an
   invention made last night is in the game this morning with no new version of the game. tools/invent_game/pack.py fills it. */
type P3 = [number, number, number];
export interface Card {
  id: string; name: string; place: string; day: number; /** what it is mainly for, in the engine's own word */ ability: string; group: string; use: string; /** what it does and why it works, in plain words */ does: string; why: string;
  /** every ability with its number, from the engine */ can: Record<string, number>; kg: number; file: string; kb: number; tris: number; stuffs: string[]; box: [P3, P3]; parts: { stuff: string; form: string; box: [P3, P3] }[];
  turns: { node: string; at: P3; axis: P3; range_deg: [number, number] }[]; /** metres of it that stand below the ground */ ground: number;
}
const num = (x: unknown): x is number => typeof x === 'number' && Number.isFinite(x), p3 = (x: unknown): x is P3 => Array.isArray(x) && x.length === 3 && x.every(num), box = (x: unknown): x is [P3, P3] => Array.isArray(x) && x.length === 2 && x.every(p3), str = (x: unknown): x is string => typeof x === 'string' && x.length > 0 && x.length < 600;
/** why a card cannot be used, or null. A bad card costs the player nothing but that one invention */
export function wrong(c: Partial<Card> | null, known: Record<string, unknown>): string | null {
  if (!c || typeof c !== 'object') return 'not a card'; for (const k of ['id', 'name', 'place', 'ability', 'does', 'use'] as const) if (!str(c[k])) return 'no ' + k;
  if (!num(c.day) || !num(c.kg)) return 'no day or weight'; if (!str(c.file) || !/^[a-z0-9_]+\.glb$/.test(c.file)) return 'bad file name'; if (!box(c.box)) return 'no size';
  if (!num(c.tris) || c.tris > 60000 || !num(c.kb) || c.kb > 700) return 'too heavy'; if (!c.can || typeof c.can !== 'object' || !num(c.can[c.ability!])) return 'no number for what it does';
  if (!Array.isArray(c.stuffs) || !c.stuffs.length) return 'no stuffs'; const s = c.stuffs.find((x) => !Object.prototype.hasOwnProperty.call(known, x)); if (s) return 'no look for ' + s;
  if (!Array.isArray(c.parts) || !c.parts.every((p) => p && box(p.box) && str(p.stuff) && str(p.form))) return 'bad parts'; if (!Array.isArray(c.turns) || !c.turns.every((t) => t && str(t.node) && p3(t.axis))) return 'bad turning parts'; return null;
}
const gl = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), late = <T>(p: Promise<T>, ms: number) => { let t = 0; return Promise.race([p, new Promise<T>((_, no) => { t = window.setTimeout(() => no(new Error('took too long')), ms); })]).finally(() => clearTimeout(t)); };

export class Shelf {
  cards: Card[] = []; /** what was left out, and why */ left: { id: string; why: string }[] = []; day = 0;
  constructor(/** the folder pack.py wrote */ public from = 'invent/now/') { if (!this.from.endsWith('/')) this.from += '/'; }
  /** read the list. Never throws: with no list, or a broken one, there is simply nothing new */
  async open() {
    try {
      const [r, known] = await late(Promise.all([fetch(this.from + 'index.json', { cache: 'no-cache' }), stuffs()]), 15000); if (!r.ok) throw new Error('index.json ' + r.status);
      const j = await r.json() as { day?: number; inventions?: Partial<Card>[] }; this.day = num(j.day) ? j.day : 0; this.cards = []; this.left = [];
      for (const c of Array.isArray(j.inventions) ? j.inventions : []) { const w = wrong(c, known); if (w) this.left.push({ id: String(c?.id ?? '?'), why: w }); else this.cards.push(c as Card); }
      // the newest first; but something nobody in the world could do before stays at the front for a week
      const first = new Map<string, Card>(); for (const c of [...this.cards].sort((a, b) => a.day - b.day || (a.id < b.id ? -1 : 1))) if (!first.has(c.ability)) first.set(c.ability, c);
      const top = (c: Card) => (first.get(c.ability) === c && this.day - c.day <= 7 ? 1000 : 0) + c.day; this.cards.sort((a, b) => top(b) - top(a) || (a.id < b.id ? -1 : 1));
    } catch (e) { console.warn('no new inventions:', e); } return this;
  }
  /** the model, dressed in its stuffs and standing on y = 0 round its own middle */
  async bring(c: Card): Promise<THREE.Group> {
    const g = await late(gl.loadAsync(this.from + c.file), 20000), o = new THREE.Group(), jobs: Promise<unknown>[] = [];
    g.scene.traverse((x) => { const m = x as THREE.Mesh; if (!m.isMesh) return; m.castShadow = m.receiveShadow = true; jobs.push(dress(String((m.material as THREE.Material).name).replace(/^stuff:/, '').replace(/\.\d+$/, '')).then((s) => { m.material = s; })); });
    if (!jobs.length) throw new Error('an empty model'); await Promise.all(jobs); const [a, b] = c.box; g.scene.position.set(-(a[0] + b[0]) / 2, -a[1] - c.ground, -(a[2] + b[2]) / 2); o.add(g.scene); o.name = 'invention:' + c.id; return o;
  }
}
