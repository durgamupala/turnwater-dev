import * as THREE from 'three';
import { seeded } from './cine';
import { box, cyl, join, part, solid } from './geo';
import { gable } from './fields';
import { fieldGunGeo } from './gunsprops';
import type { Act, Job, Made, Perk } from './gunsim';
import { after, BROTHERS, left, type Tale } from './gunstale';

/* The town behind the street fights: what each street wins stands here for good, and every night your people make something from it.
   Rough on purpose (the final look is decided elsewhere). x runs left to right as in the rules, so meshes sit at -x. */
type G = THREE.BufferGeometry;
export type Won = Exclude<Job, 'hold' | 'door'>; export const WON: Won[] = ['save', 'wagons', 'gun', 'night'];
/** which street gives what: the same four things in the town, on the cards and in the fights */
export const GIVES: Record<Won, Perk> = { save: 'heart', wagons: 'clip', gun: 'shell', night: 'stop' };
/** what they can make once you own the place it is made in */
export const MAKES: Record<Won, Made> = { save: 'bread', wagons: 'cool', gun: 'shield', night: 'bell' };
/** where everything stands */
export const PLOT: Record<Won | 'bench' | 'men', [number, number]> = { save: [-5.6, 17], wagons: [5.6, 17], gun: [0, 5.5], night: [0, 27], bench: [0, 13.5], men: [0, 10] };

export interface Progress { /** streets won */ n: number; town: Record<Won, number>; made: Made[]; last: Won | ''; offers: (Won | 'door' | 'hold')[]; /** what the story remembers */ tale: Tale; /** the third street of a day is won and nobody has slept yet */ eve: boolean; next: Made | ''; /** the two things they could make tonight */ ideas: Made[]; /** lost the same street so many times running */ lost: number }
const KEY = 'guns.home', fresh = (): Progress => ({ n: 0, town: { save: 0, wagons: 0, gun: 0, night: 0 }, made: [], last: '', offers: [], eve: false, next: '', ideas: [], lost: 0, tale: { lost: '', rook: '', at: 0 } });
export function load(): Progress { try { const p = JSON.parse(localStorage.getItem(KEY) ?? 'null'); return p ? { ...fresh(), ...p } : fresh(); } catch { return fresh(); } }
const keep = (p: Progress) => { try { localStorage.setItem(KEY, JSON.stringify(p)); } catch { /* private */ } };
export const day = (p: Progress) => Math.floor((p.n - (p.eve ? 1 : 0)) / 3) + 1, slot = (p: Progress) => (p.eve ? 3 : p.n % 3);
/** one alone, then the two brothers; when one falls his place stays empty for a street, then a new man takes it */
export const squadOf = (p: Progress) => (p.n < 1 ? 1 : p.tale.lost ? (p.n <= p.tale.at ? 2 : p.n < p.tale.at + 4 ? 3 : 4) : p.n < 6 ? 3 : 4);
export const namesOf = (p: Progress): string[] => (p.n < 1 ? [] : p.tale.lost ? ['', left(p.tale)] : ['', ...BROTHERS]);
/** the evening it happened, and the morning after */ export const isDoorEve = (p: Progress) => !!p.tale.lost && p.eve && p.tale.at === p.n, isDoorDawn = (p: Progress) => !!p.tale.lost && !p.eve && p.tale.at === p.n;
export const CHAIR: [number, number] = [3.4, 10.4];
/** the last of theirs: what you did with him */ export function settle(p: Progress, lost: Tale['lost'], rook: Tale['rook']) { p.tale = { lost, rook, at: p.n }; p.offers = offer(p); keep(p); }
/** his map keeps some of them off you for a day */ export const mapped = (p: Progress) => (p.tale.rook === 'free' && !p.eve && p.n < p.tale.at + 3 ? 1 : 0);
export const perksOf = (p: Progress): Perk[] => [...(p.tale.rook === 'held' ? ['clip' as const] : []), ...WON.flatMap((w) => Array.from({ length: Math.min(2, p.town[w]) }, () => GIVES[w]))];
/** the days after the door: Osk comes himself in the morning, the hut that night, the clock tower the morning after */
export const actNow = (p: Progress): Act => (!p.tale.lost || p.eve ? '' : p.n === p.tale.at ? 'osk' : p.n === p.tale.at + 2 ? 'camp' : p.n === p.tale.at + 3 ? 'tower' : '');
export const actOf = (p: Progress, j: Job): Act => { const a = actNow(p); return a && offer(p)[0] === j ? a : ''; };
/** they have seen the hut and slept on nothing else since */ export const isHutEve = (p: Progress) => !!p.tale.lost && p.eve && p.n === p.tale.at + 3;
/** two roads to pick from: what you have least of first; the last street of a day can be a night */
function offer(p: Progress): Progress['offers'] { const a = actNow(p); if (a) return [a === 'osk' ? 'gun' : a === 'camp' ? 'night' : 'hold']; if (p.n % 3 === 2 && !p.tale.lost) return ['door']; const least = (l: Won[]) => l.filter((w) => w !== p.last).sort((a, b) => p.town[a] - p.town[b]); return p.n % 3 === 2 ? ['night', least(['gun', 'save', 'wagons'])[0]] : least(['save', 'wagons', 'gun']).slice(0, 2); }
export function win(p: Progress, job: Job) { p.n++; p.lost = 0; if (job !== 'hold' && job !== 'door') { p.town[job]++; p.last = job; } p.eve = p.n % 3 === 0; plan(p); p.offers = offer(p); keep(p); }
/** what they will have ready in the morning: decided by the first thing you own that they have not used yet */ function plan(p: Progress) { const can = WON.filter((w) => !p.made.includes(MAKES[w])).sort((a, b) => Math.min(1, p.town[b]) - Math.min(1, p.town[a])); p.ideas = can.slice(0, 2).map((w) => MAKES[w]); p.next = p.ideas[0] ?? ''; }
export function lose(p: Progress) { p.lost++; keep(p); } export function forget(p: Progress) { p.lost = 0; keep(p); }
/** the neighbours who stand in the square (a man of yours has no coat of his own), each once you have won their street, and what they have to say. It carries the story: who is taking people, and why */
export interface Who { name: string; x: number; z: number; coat: number; says: string[] }
export function people(p: Progress): Who[] {
  const d = day(p), t = p.tale, ta = after(t, d), o: Who[] = []; if (p.n && !t.lost) { o.push({ name: 'Corin', x: -0.8, z: 10.4, coat: 0, says: ['We heard shooting. I am Corin. That is Tam.', 'Tam is my brother. He talks. I aim.'] }, { name: 'Tam', x: 0.8, z: 10.4, coat: 0, says: p.n === 2 ? ['Corin! Pia is not in the house!', 'She ran for the radio on her own.'] : ['When this is over we fix that roof. Corin holds the ladder.', 'Corin bets I miss. Corin owes me nine loaves.'] }); if (p.n === 2) return [o[1], o[0]]; } else if (t.lost) o.push({ name: left(t), x: -0.8, z: 10.4, coat: 0, says: ta.brother });
  o.push({ name: 'Pia', x: -2.7, z: 7.6, coat: 0xe0b040, says: t.lost ? [...ta.pia, 'The old lady on the radio knows my name.'] : [p.town.save ? 'I wrote it all down. Every name.' : 'They took Bram up the lane! I saw it.', 'Why do they all want our radio?', 'The old lady on the radio knows my name.', 'I drew a map. Nobody sleeps on it now.'] }); if (isDoorDawn(p)) o.unshift(o.pop()!);
  if (p.town.save) o.push({ name: 'Bram', x: -1.7, z: 17, coat: 0xf2ead8, says: ['They only asked me one thing: where is the radio?', 'I still wake at four. The bread is for everyone.', 'Take a loaf. Hold on to it. I mean it.'] }); if (p.town.wagons) o.push({ name: 'Fenn', x: 2.9, z: 13.4, coat: 0x4a6f9a, says: ['Every crate has a small red kite painted on it.', 'That paint is old. Someone painted it with care.', 'With wheels like these we could go to them.'] });
  if (t.rook === 'held') o.push({ name: 'Rook', x: 5.4, z: 9, coat: 0x9a3a2e, says: ['You locked the door. I would have too.', 'The soup is good. Nobody there gives soup.'] }); if (p.town.night) o.push({ name: 'Wick', x: 1.9, z: 22, coat: 0x6a5a8a, says: ['I lit the lamps. Somebody over there lit one back.', 'It answers every night. Same lamp. Same window.', 'Tonight it blinked twice. That means danger.'] }); return o.map((w) => ({ ...w, says: [...w.says.slice((d - 1) % w.says.length), ...w.says] })); }
/** the radio on the kitchen shelf, in an old woman's voice, last thing at night */
/** what the new day finds: the story moves whether you fight or not */
export const DAWN = ['There is a hole under the old oak. They dug all night and found nothing.', 'A red kite was tied to our door. It has a name sewn in it: Sefi.', 'One of Osk\'s men came over at dawn. He says they are looking for a voice.', 'The house by the oak is gone. Only I remember who lived there.'];
export const RADIO = ['Good. You are all alive. Tomorrow they stop asking, and start digging.', 'Look at the kites, child. Look who painted them.', 'Osk is lying to an old man. Find out what about.', 'He is coming himself soon. I am holding the door as long as I can.'];
export function sleep(p: Progress, make: Made | '') { p.next = make; p.eve = false; if (p.next) p.made.push(p.next); p.next = ''; plan(p); p.offers = offer(p); keep(p); }

export class Town {
  group = new THREE.Group(); private mats: THREE.Material[] = []; private parts = new Map<string, THREE.Group>(); private grow: THREE.Group | null = null; private t = 9; private hand = new THREE.Group();
  constructor(tl: THREE.TextureLoader) {
    const tex = (f: string) => { const t = tl.load(f); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
    this.mats = [solid({ rough: 0.95, metal: 0, wear: 0.5, tri: tex('next/home/plaster_d.webp'), triSize: 3 }), solid({ rough: 0.8, metal: 0, wear: 0.5, tri: tex('next/home/slate_d.webp'), triSize: 2.2 }), solid({ rough: 0.8, metal: 0.05, wear: 0.4 }), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, emissive: 0xffa040, emissiveIntensity: 0.9 }), solid({ rough: 1, metal: 0, wear: 0.4 })];
    const cob = tex('next/home/cobble_d.webp'); cob.repeat.set(7, 7); const sq = new THREE.Mesh(new THREE.CircleGeometry(13.5, 48).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: cob, roughness: 0.92, color: 0xd6cab8 })); sq.position.set(0, 0.02, 15); sq.receiveShadow = true;
    const lawn = new THREE.Mesh(new THREE.PlaneGeometry(260, 260).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: 0x6f7d44, roughness: 1 })); lawn.position.z = 40; lawn.receiveShadow = true; this.group.add(sq, lawn);
    // the houses that were always there
    const R = seeded(11), w: G[] = [], r: G[] = [], t: G[] = []; for (let i = 0; i < 17; i++) { const a = 0.35 + (i / 16) * (Math.PI - 0.7), d = 23 + (i % 2) * 7 + R() * 3, x = Math.cos(a) * d * 0.8, z = 17 + Math.sin(a) * d * 1.05; this.house(w, r, t, t, x, z, 5 + R() * 2, 3.6 + R() * 2.2, 5, a - Math.PI / 2, [0xd8c7a4, 0xc9b08c, 0xe0d5c0, 0xb99a7c][i % 4], i % 3 ? 0x9a5a42 : 0x6f7680, R); } // your own house, a well, trees and a bench: it is home before you win anything
    { const l: G[] = []; this.house(w, r, t, l, 6.6, 6.5, 4.6, 3.1, 4, -0.7, 0xe9ddc6, 0x7a4636, R); this.put(this.group, [[], [], [], l]); } t.push(part(cyl(1, 1.1, 0.8, 16), 0x9a9284, { p: [0, 0.4, 19.5] }), part(cyl(0.8, 0.8, 0.05, 16), 0x24414a, { p: [0, 0.82, 19.5] }), part(box(0.12, 2.1, 0.12), wood2, { p: [-0.95, 1.2, 19.5] }), part(box(0.12, 2.1, 0.12), wood2, { p: [0.95, 1.2, 19.5] })); r.push(part(gable(2.4, 0.8, 1.8, 0.1), 0x9a5a42, { p: [0, 2.2, 19.5] }));
    const leaf: G[] = []; for (const [x, z, k] of [[9.5, 24, 1.3], [-9.5, 25, 1.4], [-9.4, 8, 1.1], [10.5, 12, 1], [6.5, 31, 1.5], [-6, 32, 1.3]]) { t.push(part(cyl(0.16 * k, 0.26 * k, 2.4 * k, 7), 0x5a4632, { p: [x, 1.2 * k, z] })); for (let i = 0; i < 6; i++) leaf.push(part(new THREE.IcosahedronGeometry(1.1 * k, 1), [0x5d7a34, 0x6f8a3c, 0x4f6c30][i % 3], { p: [x + (R() - 0.5) * 2 * k, (2.6 + R() * 1.6) * k, z + (R() - 0.5) * 2 * k] })); } this.put(this.group, [w, r, t, [], leaf]); this.group.add(this.hand);
  }
  private put(o: THREE.Object3D, gs: G[][]) { gs.forEach((g, i) => { if (!g.length) return; const m = new THREE.Mesh(join(g), this.mats[i]); m.castShadow = m.receiveShadow = true; o.add(m); }); }
  private house(w: G[], r: G[], t: G[], lit: G[], x: number, z: number, wide: number, h: number, d: number, yaw: number, c: number, rc: number, R: () => number) {
    const at = (g: G) => g.applyMatrix4(new THREE.Matrix4().makeRotationY(yaw).setPosition(x, 0, z)); w.push(at(part(box(wide, h, d), c, { p: [0, h / 2, 0] }))); r.push(at(part(gable(wide, 2 + R() * 0.6, d, 0.35), rc, { p: [0, h, 0] }))); t.push(at(part(box(1, 2, 0.12), 0x5a3a26, { p: [wide * 0.22, 1, -d / 2 - 0.03] })), at(part(box(0.55, 1.3, 0.55), 0x8a6a56, { p: [wide * 0.28, h + 1.7, 0.6] })));
    for (let f = 0; f < (h > 4.5 ? 2 : 1); f++) for (const e of f ? [-0.27, 0, 0.27] : [-0.3, -0.05]) lit.push(at(part(box(0.75, 1, 0.08), lit === t ? 0x26323e : 0xffc777, { p: [wide * e, 1.7 + f * 2.5, -d / 2 - 0.03] }))); }
  /** one thing you have won, at its size */
  private build(k: Won, lv: number) {
    const o = new THREE.Group(), R = seeded(3), w: G[] = [], r: G[] = [], t: G[] = [], l: G[] = [], [px, pz] = PLOT[k]; o.position.set(-px, 0, pz);
    if (k === 'save') { this.house(w, r, t, l, 0, 0, 5.4 + lv * 0.4, 2.6 + lv * 1.1, 5, -0.5, 0xe8d2a4, 0xa5523a, R); t.push(part(cyl(0.55, 0.7, 2.6 + lv * 0.5, 10), 0x9a5038, { p: [1.6, 3.6 + lv, 1] }), part(box(3.6, 0.12, 1.2), 0xc23b2c, { p: [-1.0, 2.35, -2.9], r: [0.35, -0.5, 0] })); for (let i = 0; i < 4 + lv * 2; i++) l.push(part(new THREE.SphereGeometry(0.22, 8, 6), 0xd0883a, { p: [-1.9 + i * 0.35, 1.05, -3.4 + i * 0.18], s: [1.3, 0.8, 0.8] })); t.push(part(box(3, 0.9, 0.8), wood2, { p: [-0.9, 0.45, -3.1], r: [0, -0.5, 0] })); }
    else if (k === 'wagons') { this.house(w, r, t, l, 0, 0, 6 + lv * 0.5, 3 + lv * 0.8, 6, 0.5, 0xb98a74, 0x59626c, R); for (let i = 0; i < 5 + lv * 4; i++) t.push(part(i % 3 ? box(0.85, 0.75, 0.75) : cyl(0.36, 0.36, 0.9, 12), i % 3 ? 0xa4814f : 0x6f553a, { p: [2.6 - (i % 5) * 0.95, 0.42 + Math.floor(i / 5) * 0.8, -4.1 - (i % 5) * 0.35], r: [0, R() * 0.5, 0] })); }
    else if (k === 'gun') for (let i = 0; i < Math.min(3, lv); i++) { const g = fieldGunGeo().scale(1.25, 1.25, 1.25), x = [0, -3.6, 3.6][i]; t.push(g.translate(x, 0.35, 0), part(cyl(1.7, 1.9, 0.35, 24), 0x9a9284, { p: [x, 0.17, 0] })); t.push(part(cyl(0.05, 0.05, 3.4, 6), 0x3a2c20, { p: [x + 1.3, 1.9, 1.2] }), part(box(1.3, 0.75, 0.04), 0x3f6fb5, { p: [x + 0.62, 3.15, 1.2] })); }
    else { const h = 6.2 + lv * 0.9; w.push(part(box(3.6, h, 3.6), 0xcdbfa4, { p: [0, h / 2, 0] })); r.push(part(new THREE.ConeGeometry(3.1, 4.4, 4), 0x59626c, { p: [0, h + 2.2, 0], r: [0, Math.PI / 4, 0] })); l.push(part(cyl(1.25, 1.25, 0.12, 24), 0xfff0cc, { p: [0, h - 1.8, -1.85], r: [Math.PI / 2, 0, 0] })); t.push(part(box(0.12, 1, 0.08), 0x20242a, { p: [0, h - 1.4, -1.95] }), part(box(0.7, 0.12, 0.08), 0x20242a, { p: [-0.3, h - 1.8, -1.95] }), part(box(1.2, 2.2, 0.1), 0x5a3a26, { p: [0, 1.1, -1.85] })); for (const x of [-6.8, 6.8]) for (let i = 0; i < Math.min(3, lv + 1); i++) { t.push(part(cyl(0.07, 0.1, 3, 8), 0x23282c, { p: [x, 1.5, -18 + i * 5] })); l.push(part(box(0.42, 0.55, 0.42), 0xffd58a, { p: [x, 3.2, -18 + i * 5] })); } }
    this.put(o, [w, r, t, l]); return o;
  }
  private thing(m: Made) {
    const o = new THREE.Group(), t: G[] = [], l: G[] = []; if (m === 'cool') t.push(part(cyl(0.6, 0.6, 1.3, 16), 0x4a6a86, { p: [0, 0.65, 0] }), part(cyl(0.64, 0.64, 0.1, 16), 0x23282c, { p: [0, 1.0, 0] }), part(cyl(0.05, 0.05, 1.6, 8), 0xb98a3a, { p: [0.7, 1.2, 0], r: [0, 0, 0.9] })); else if (m === 'shield') for (const e of [-0.9, 0, 0.9]) t.push(part(box(0.85, 1.5, 0.1), 0x5c646c, { p: [e, 0.85, 0], r: [0.25, 0, 0] })); else if (m === 'bread') { t.push(part(box(1.9, 0.7, 1), wood2, { p: [0, 0.75, 0] }), part(cyl(0.4, 0.4, 0.1, 14), 0x2b231c, { p: [-0.8, 0.4, -0.55], r: [Math.PI / 2, 0, 0] }), part(cyl(0.4, 0.4, 0.1, 14), 0x2b231c, { p: [0.8, 0.4, -0.55], r: [Math.PI / 2, 0, 0] })); for (let i = 0; i < 6; i++) l.push(part(new THREE.SphereGeometry(0.25, 8, 6), 0xd0883a, { p: [-0.7 + (i % 3) * 0.7, 1.2, i < 3 ? -0.25 : 0.25], s: [1.2, 0.7, 0.8] })); } else { for (const e of [-0.8, 0.8]) t.push(part(box(0.14, 2, 0.14), wood2, { p: [e, 1, 0] })); t.push(part(box(1.9, 0.14, 0.2), wood2, { p: [0, 2, 0] }), part(cyl(0.25, 0.6, 0.9, 16), 0xb98a3a, { p: [0, 1.4, 0] })); } this.put(o, [[], [], t, l]); return o;
  }
  /** set it out as it stands today; `fresh` rises out of the ground */
  show(p: Progress, fresh: string) {
    for (const g of this.parts.values()) this.group.remove(g); this.parts.clear(); this.grow = null; this.t = 0; for (const k of WON) if (p.town[k]) { const g = this.build(k, Math.min(3, p.town[k])); this.parts.set(k, g); this.group.add(g); if (k === fresh) this.grow = g; }
    if (p.tale.lost) { /* his chair, his cap on it */ const o = new THREE.Group(), t: G[] = []; for (const [a, b] of [[-0.42, -0.42], [0.42, -0.42], [-0.42, 0.42], [0.42, 0.42]]) t.push(part(box(0.1, 0.9, 0.1), wood2, { p: [a, 0.45, b] })); t.push(part(box(1, 0.1, 1), wood2, { p: [0, 0.92, 0] }), part(box(1, 0.12, 0.1), wood2, { p: [0, 1.9, 0.45] }), part(box(1, 0.12, 0.1), wood2, { p: [0, 1.5, 0.45] })); for (const e of [-0.42, 0.42]) t.push(part(box(0.1, 1.1, 0.1), wood2, { p: [e, 1.4, 0.45] })); t.push(part(cyl(0.36, 0.4, 0.26, 16), 0x35609a, { p: [0, 1.1, -0.05] }), part(cyl(0.42, 0.42, 0.05, 16), 0x1d2a3c, { p: [0, 1.0, -0.18] })); this.put(o, [[], [], t, []]); o.position.set(-CHAIR[0], 0, CHAIR[1]); this.parts.set('chair', o); this.group.add(o); }
    if (p.tale.rook === 'held') { /* the lock-up: he is behind bars */ const o = new THREE.Group(), t: G[] = []; for (let i = 0; i < 6; i++) for (const b of [-0.95, 0.95]) { t.push(part(cyl(0.05, 0.05, 2.7, 6), 0x2b2f34, { p: [-0.95 + i * 0.38, 1.35, b] })); if (i % 5) t.push(part(cyl(0.05, 0.05, 2.7, 6), 0x2b2f34, { p: [b, 1.35, -0.95 + i * 0.38] })); } for (const y of [0.1, 2.7]) t.push(part(box(2.1, 0.12, 2.1), 0x3a3028, { p: [0, y, 0] })); this.put(o, [[], [], t, []]); o.position.set(-5.4, 0, 9); this.parts.set('cell', o); this.group.add(o); }
    p.made.forEach((m, i) => { const g = this.thing(m); g.position.set([3.2, -3.2, 3.4, -3.4][i], 0, [12, 12, 9, 9][i]); if (m === fresh) { g.position.set(0, 0, PLOT.bench[1]); g.scale.setScalar(1.6); this.grow = g; } this.parts.set(m, g); this.group.add(g); });
    if (p.eve && p.next) { const o = new THREE.Group(); this.put(o, [[], [], [part(new THREE.SphereGeometry(1.5, 14, 10), 0x8a8064, { p: [0, 0.6, 0], s: [1, 0.95, 0.8] }), part(box(3, 0.25, 2.2), wood2, { p: [0, 0.12, 0] })], []]); o.position.set(0, 0, PLOT.bench[1]); this.parts.set('cloth', o); this.group.add(o); }
  }
  /** returns true on the frame the new thing lands */
  step(dt: number) { const a = this.t; this.t += dt; if (this.grow) { const u = Math.min(1, Math.max(0, (this.t - 0.5) / 0.7)), k = u < 1 ? u * u * (3 - 2 * u) : 1 + 0.06 * Math.max(0, 1 - (this.t - 1.2) * 4) * Math.sin(this.t * 30); this.grow.scale.y = Math.max(0.001, k * this.grow.scale.x); } return !!this.grow && a < 1.2 && this.t >= 1.2; }
}
const wood2 = 0x6a4a2e;
/** a motor lorry of the time, along +z; with iron over the driver it needs a shell */
export function wagonGeo(iron: boolean): G {
  const g: G[] = [part(box(1.7, 0.18, 4.6), 0x2f2a24, { p: [0, 0.85, 0] }), part(box(1.0, 0.8, 1.1), 0x7a2a20, { p: [0, 1.25, 2.0] }), part(box(0.8, 0.6, 0.06), 0xb98a3a, { p: [0, 1.25, 2.58] }), part(box(1.7, 0.1, 2.9), wood2, { p: [0, 1.0, -0.9] })];
  for (const s of [-1, 1]) { g.push(part(box(0.08, 0.55, 2.9), wood2, { p: [s * 0.85, 1.25, -0.9] })); for (const z of [1.6, -1.5]) { g.push(part(new THREE.TorusGeometry(0.52, 0.09, 7, 20), 0x1d1a18, { p: [s * 0.95, 0.6, z], r: [0, Math.PI / 2, 0] })); for (let i = 0; i < 4; i++) g.push(part(box(0.05, 1, 0.07), 0x8a5a34, { p: [s * 0.95, 0.6, z], r: [i * Math.PI / 4, 0, 0] })); } }
  for (let i = 0; i < 5; i++) g.push(part(box(0.75, 0.62, 0.75), [0xb08a54, 0x9a7646][i % 2], { p: [(i % 2 ? 0.4 : -0.4), 1.4 + (i > 3 ? 0.62 : 0), -2 + Math.floor(i / 2) * 0.85] }));
  if (iron) { for (const s of [-1, 1]) g.push(part(box(0.08, 1.7, 4.3), 0x4c5258, { p: [s * 1.0, 1.75, 0.1] })); g.push(part(box(2.05, 0.08, 4.3), 0x43484e, { p: [0, 2.6, 0.1] })); for (let i = 0; i < 8; i++) for (const s of [-1, 1]) for (const y of [1.05, 2.45]) g.push(part(new THREE.SphereGeometry(0.045, 6, 5), 0x9a9da0, { p: [s * 1.06, y, -1.9 + i * 0.57] })); }
  else g.push(part(box(0.5, 0.7, 0.35), 0xa02420, { p: [0, 1.85, 0.85] }), part(new THREE.SphereGeometry(0.19, 10, 8), 0xd0a07c, { p: [0, 2.4, 0.88] }), part(cyl(0.2, 0.22, 0.14, 12), 0x3a2020, { p: [0, 2.56, 0.88] }));
  return join(g);
}
