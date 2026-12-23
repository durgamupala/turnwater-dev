import * as THREE from 'three';
import type { Body } from '../next/body';
import type { HouseSound } from '../next/housesound';
import type { Card } from './shelf';

/* What you can do with an invention, and what you see and hear when you do. It is chosen by what the thing can do and how
   strongly, never by what it looks like. An ability with no action of its own yet can still be picked up or looked over. */
type V3 = THREE.Vector3; const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export interface Thing { c: Card; o: THREE.Group; me: Body; snd: HouseSound; /** what goes on after your hand has left it: a flame, bubbles */ lit: ((dt: number) => void) | null; end: (() => void) | null }
type Act = { say: (t: Thing) => string; run: (t: Thing) => Promise<void> };
const mid = (t: Thing, b: Card['box'], up = 1) => { const [a, z] = t.c.box; return V((b[0][0] + b[1][0]) / 2 - (a[0] + z[0]) / 2, b[0][1] + (b[1][1] - b[0][1]) * up - a[1] - t.c.ground, (b[0][2] + b[1][2]) / 2 - (a[2] + z[2]) / 2); };
const wide = (b: Card['box']) => Math.min(b[1][0] - b[0][0], b[1][2] - b[0][2]), HARD = new Set(['iron', 'steel', 'copper', 'bronze', 'tin', 'pyrite', 'stainless_steel']), FUEL = ['charcoal', 'oak', 'pine', 'reed', 'grass', 'bark', 'tallow', 'animal_fat', 'beeswax', 'resin'];
const stop = (t: Thing) => { t.end?.(); t.end = t.lit = null; };

let fireTex: THREE.Texture | null = null;
/** a filmed flame of the height this heat makes: L = 0.235 Q^(2/5) - 1.02 D, Q in kW (Heskestad) */
function flame(t: Thing, at: V3, watts: number, D: number) {
  const Q = watts / 1000, L = Math.max(0.03, 0.235 * Math.pow(Q, 0.4) - 1.02 * D), w = Math.max(L * 0.55, D * 1.1), k = { value: 0 }, f = { value: 0 };
  fireTex ??= Object.assign(new THREE.TextureLoader().load('next/home/fire.webp'), { colorSpace: THREE.SRGBColorSpace });
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, uniforms: { t: { value: fireTex }, f, k },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; vec4 c = modelViewMatrix * vec4(0.0, 0.0, 0.0, 1.0); vec3 up = normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz), r = normalize(cross(up, -normalize(c.xyz))); c.xyz += r * position.x + up * position.y; gl_Position = projectionMatrix * c; }',
    fragmentShader: 'uniform sampler2D t; uniform float f, k; varying vec2 vUv; vec3 fr(float n){ n = mod(floor(n), 48.0); vec2 c = vec2(mod(n, 8.0), 5.0 - floor(n / 8.0)); return texture2D(t, (c + clamp(vUv, 0.01, 0.99)) / vec2(8.0, 6.0)).rgb; } void main(){ vec3 c = mix(fr(f), fr(f + 1.0), fract(f)); float e = smoothstep(0.0, 0.12, vUv.x) * smoothstep(1.0, 0.88, vUv.x) * smoothstep(1.0, 0.85, vUv.y); gl_FragColor = vec4(c * c * 3.0 * k * e, 1.0); }' });
  const q = new THREE.Mesh(new THREE.PlaneGeometry(w, L * 1.5).translate(0, L * 0.68, 0), m); q.frustumCulled = false; q.position.copy(at); const glow = new THREE.PointLight(0xff8a3c, 0, 9, 2); glow.position.copy(at).y += L * 0.6; t.o.add(q, glow); let s = 0;
  t.lit = (dt) => { s += dt; f.value = s * 24; k.value = Math.min(1, s * 1.4); glow.intensity = k.value * Math.min(5, 0.6 + Q * 1.6) * (0.86 + 0.14 * Math.sin(s * 11) * Math.sin(s * 7.3)); };
  t.end = () => { t.o.remove(q, glow); q.geometry.dispose(); m.dispose(); glow.dispose(); t.snd.loop('fire', 0); };
}
const burn = (what: string, out: string): Act => ({ say: (t) => (t.lit ? out : what), run: async (t) => {
  if (t.lit) { stop(t); t.snd.play('plop'); return; } t.snd.play('strike'); await t.me.wait(0.5); const lamp = t.c.can.lamp_g_h, small = t.c.ability === 'lamp_g_h', cord = t.c.parts.find((p) => p.form === 'fibre');
  const fuel = small ? cord ?? t.c.parts.find((p) => FUEL.includes(p.stuff)) : FUEL.map((s) => t.c.parts.find((p) => p.stuff === s && p.form === 'lump')).find(Boolean) ?? t.c.parts.find((p) => FUEL.includes(p.stuff)), b = fuel?.box ?? t.c.box;
  flame(t, mid(t, b, small ? 0.98 : 0.85), small ? lamp / 3600 * 37000 : t.c.can.heat_W ?? 3000, small ? 0.01 : Math.min(0.3, wide(b))); if (!small) t.snd.loop('fire', 0.35); await t.me.wait(1.2); } });

/** the salt water a cell needs, when a vessel of its own stands upright round its metals */
function brine(t: Thing, ask: true): object | null; function brine(t: Thing): { y: number; metals: Card['parts']; fill: (k: number) => void; off: () => void; x: number; z: number } | null;
function brine(t: Thing, ask?: true) {
  const pot = t.c.parts.find((p) => p.form === 'hollow'), ms = t.c.parts.filter((p) => p !== pot && HARD.has(p.stuff)); if (!pot || !ms.length) return null; const [a, b] = pot.box, w = b[0] - a[0], d = b[2] - a[2], h = b[1] - a[1];
  if (Math.abs(w - d) > 0.06 * w || !ms.every((p) => { const x = (p.box[0][0] + p.box[1][0]) / 2, z = (p.box[0][2] + p.box[1][2]) / 2; return x > a[0] && x < b[0] && z > a[2] && z < b[2] && p.box[0][1] < b[1] && p.box[0][1] > a[1] + 0.004; })) return null; if (ask) return pot;
  const c = mid(t, pot.box, 0), top = Math.max(0.55, Math.min(0.86, (Math.max(...ms.map((p) => p.box[1][1])) - a[1]) / h * 1.15)), g = new THREE.CircleGeometry(w / 2 * 0.93, 48).rotateX(-Math.PI / 2), m = new THREE.MeshStandardMaterial({ color: 0x31403c, roughness: 0.05, transparent: true, opacity: 0.62 }), q = new THREE.Mesh(g, m); q.position.copy(c); t.o.add(q);
  return { x: c.x, z: c.z, y: c.y + h * top, metals: ms, fill: (k: number) => { q.position.y = c.y + h * (0.12 + (top - 0.12) * k); }, off: () => { t.o.remove(q); g.dispose(); m.dispose(); } };
}
const fillable = (c: Card) => { const p = c.parts.find((q) => q.form === 'hollow'); return !!p && !c.turns.length && p.box[1][0] - p.box[0][0] >= 0.12 && Math.abs((p.box[1][0] - p.box[0][0]) - (p.box[1][2] - p.box[0][2])) <= 0.06 * (p.box[1][0] - p.box[0][0]); };
/** plain water in an upright vessel, to a little under the brim */
function fill(t: Thing) {
  const pot = t.c.parts.find((p) => p.form === 'hollow'); if (!pot || !fillable(t.c)) return null; const [a, b] = pot.box, w = b[0] - a[0], h = b[1] - a[1];
  const c = mid(t, pot.box, 0), g = new THREE.CircleGeometry(w / 2 * 0.93, 48).rotateX(-Math.PI / 2), m = new THREE.MeshStandardMaterial({ color: 0x31403c, roughness: 0.05, transparent: true, opacity: 0.62 }), q = new THREE.Mesh(g, m); q.position.copy(c); return { q, to: (k: number) => { q.position.y = c.y + h * (0.12 + 0.68 * k); }, off: () => { t.o.remove(q); g.dispose(); m.dispose(); } };
}
const ACTS: Record<string, Act> = {
  fire_T: burn('Light it', 'Put it out'), kiln: burn('Light it', 'Put it out'), lamp_g_h: burn('Light it', 'Put it out'),
  sound_dB: { say: (t) => (t.c.can.tube && !t.c.parts.some((p) => p.form === 'film') ? 'Blow it' : 'Strike it'), run: async (t) => {
    const skin = t.c.parts.find((p) => p.form === 'film' || p.form === 'cloth'), body = t.c.parts.find((p) => p.form === 'hollow') ?? t.c.parts[0], v = Math.min(1, Math.pow(10, (t.c.can.sound_dB - 115) / 40));
    if (skin) { const f = Math.max(45, 60 / Math.max(0.1, wide(body.box))); for (let i = 0; i < 3; i++) { t.snd.beat(f, 0.55, v); await t.me.tw(0.42, (k) => { const s = Math.sin(k * 40) * (1 - k); t.o.scale.set(1 + s * 0.004, 1 - s * 0.006, 1 + s * 0.004); }); } }
    else { const L = Math.max(0.04, body.box[1][1] - body.box[0][1]); t.snd.pipe(Math.min(2600, 343 / (2 * (L + 0.6 * wide(body.box) / 2))), 1.1, v); await t.me.wait(1.3); } } },
  volts: { say: (t) => (t.lit ? 'Tip the water out' : brine(t, true) ? 'Pour salt water in' : 'Look at it'), run: async (t) => {
    if (t.lit) { stop(t); t.snd.play('pour'); return; } const pot = brine(t); if (!pot) return look(t); t.snd.play('pour'); await t.me.tw(1.6, (k) => pot.fill(k));
    /* the metals are joined, so the current starts as soon as they are wet. It is far too weak for a spark: what you see is gas coming off the metal, more of it the more volts there are */
    const N = 90, P = new Float32Array(N * 3), age = Array.from({ length: N }, () => Math.random()), g = new THREE.BufferGeometry().setAttribute('position', new THREE.BufferAttribute(P, 3)), home = age.map((_, i) => { const p = pot.metals[i % pot.metals.length].box, u = Math.random() * 6.28, r = wide(p) / 2 * (0.4 + 0.7 * Math.sqrt(Math.random())), c = mid(t, p, 0.4 + 0.6 * Math.random()); return V(c.x + Math.cos(u) * r, Math.min(c.y, pot.y - 0.01), c.z + Math.sin(u) * r); });
    const m = new THREE.PointsMaterial({ color: 0xe8f2f4, size: 0.0075, transparent: true, opacity: 0.8 }), q = new THREE.Points(g, m), rate = 0.25 + Math.min(2, t.c.can.volts) * 0.5; q.frustumCulled = false; q.renderOrder = 2; m.onBeforeCompile = (x) => { x.fragmentShader = x.fragmentShader.replace('#include <map_particle_fragment>', 'float rr = length(gl_PointCoord - 0.5) * 2.0; if (rr > 1.0) discard; diffuseColor.a *= 0.35 + 0.65 * smoothstep(0.35, 0.9, rr);'); }; t.o.add(q); t.snd.loop('sizzle', 0.12);
    t.lit = (dt) => { for (let i = 0; i < N; i++) { age[i] += dt * rate * (0.6 + (i % 7) * 0.12); if (age[i] > 1) age[i] = 0; const h = home[i], a = age[i]; const w = 1 + 0.5 * a; P[i * 3] = pot.x + (h.x - pot.x) * w + Math.sin(a * 9 + i) * 0.004; P[i * 3 + 1] = h.y + (pot.y - h.y + 0.002) * Math.min(1, a * 1.3); P[i * 3 + 2] = pot.z + (h.z - pot.z) * w + Math.cos(a * 8 + i) * 0.004; } g.getAttribute('position').needsUpdate = true; }; t.lit(0);
    t.end = () => { t.o.remove(q); g.dispose(); m.dispose(); pot.off(); t.snd.loop('sizzle', 0); }; await t.me.wait(1.6); } },
  holds_L: { say: (t) => (t.lit ? 'Pour it out' : fillable(t.c) ? 'Fill it' : 'Look at it'), run: async (t) => { if (t.lit) { stop(t); t.snd.play('pour'); return; } const f = fill(t); if (!f) return look(t); t.o.add(f.q); t.end = f.off; t.lit = () => { /* it stands full */ }; t.snd.play('pour'); await t.me.tw(1.8, f.to); } },
  clock_s: { say: () => 'Time it', run: async (t) => { const T = Math.max(0.3, t.c.can.clock_s); for (let i = 0; i < 6; i++) { t.snd.play('click'); await t.me.tw(T / 2, (k) => { t.o.rotation.z = 0.05 * Math.sin((i + k) * Math.PI); }, (x) => x); } t.o.rotation.z = 0; } },
  toil_x: { say: () => 'Roll it', run: async (t) => { const n = t.c.turns.map((u) => ({ o: t.o.getObjectByName(u.node), a: V(...u.axis).normalize() })).filter((u) => u.o); if (!n.length) return look(t); const R = Math.max(0.1, (t.c.box[1][1] - t.c.box[0][1]) / 2), a = n[0].a.clone().setY(0).normalize(), way = V(0, 1, 0).cross(a).normalize().applyQuaternion(t.o.quaternion), p0 = t.o.position.clone(), far = 1.2; t.snd.loop('gravel', 0.25);
    await t.me.tw(3.4, (k) => { const s = Math.sin(k * Math.PI) * far; t.o.position.copy(p0).addScaledVector(way, s); for (const u of n) u.o!.quaternion.setFromAxisAngle(u.a, -s / R); }); t.o.position.copy(p0); t.snd.loop('gravel', 0); } },
};
const knock = (t: Thing) => t.snd.play(HARD.has(t.c.parts[0].stuff) ? 'clink' : ['hide', 'grass', 'reed', 'bast_fibre'].includes(t.c.parts[0].stuff) ? 'cloth' : 'bump');
/** small enough to hold: it comes to your hands and turns once. Too big: you look it over from where you stand */
async function look(t: Thing) {
  const [a, b] = t.c.box, big = Math.max(b[0] - a[0], b[1] - a[1], b[2] - a[2]); knock(t);
  if (t.c.kg > 14 || big > 1) { const p = t.o.position.clone(); for (const y of [0.9, 0.2, 0.55]) { t.me.look(p.clone().setY(p.y + (b[1] - a[1]) * y)); await t.me.wait(0.8); } return; }
  const par = t.o.parent!, p0 = t.o.position.clone(), q0 = t.o.quaternion.clone(), d = 0.35 + big * 1.1; await t.me.take(t.o, V(0, -(b[1] - a[1]) / 2 - 0.02, -d), new THREE.Euler(0.25, 0, 0), 0.6); await t.me.tw(2.6, (k) => t.o.rotation.set(0.25, k * Math.PI * 2, 0)); await t.me.put(t.o, par, p0, q0, 0.6); knock(t);
}
const LOOK: Act = { say: () => 'Look at it', run: look };
/** the action for what it is mainly for; if that has none yet, for another thing it can really do; if none, a close look */
const NEXT = ['lamp_g_h', 'fire_T', 'sound_dB', 'toil_x', 'clock_s', 'holds_L'];
const key = (c: Card) => (c.ability in ACTS ? c.ability : NEXT.find((k) => c.can[k] > 0 && (k !== 'holds_L' || fillable(c)) && (k !== 'toil_x' || c.turns.length > 0)));
export const actFor = (c: Card): Act => ACTS[key(c) ?? ''] ?? LOOK;
export const hasOwnAct = (c: Card) => !!key(c);
