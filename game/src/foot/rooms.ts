import * as THREE from 'three';
import type { Home } from '../next/home';
import { measure } from '../next/contact';
import { indoorAll } from '../next/indoor';
import { scan } from '../next/place';
import type { Eye } from './eye';
import type { Folk } from './folk';
import type { Hero } from './hero';
import type { Pair } from './pair';
/* Small things that make the place hold together when you walk through it: nobody and nothing you deal with is hidden behind your own
   back, windows look dark from the street by day, the lane answers when you come near, and the kitchen has nothing newer than 1905. */
/* the edge of a body, seen almost along its skin, now and then computes to no number at all and lights up as a white dot */
{ const C = THREE.ShaderChunk as Record<string, string>; if (!C.opaque_fragment.includes('sane')) C.opaque_fragment = `{ /* sane */ float s = outgoingLight.r + outgoingLight.g + outgoingLight.b; /* by its bits: a phone's chip drops the plain test */ if ((floatBitsToUint(s) & 0x7f800000u) == 0x7f800000u || !(s >= 0.0 && s < 60.0)) outgoingLight = diffuseColor.rgb * 0.2; }\n` + C.opaque_fragment; }
{ // thin splinters of a barrel or a roof tile carry no direction at all (0, 0, 0): dividing by that length gave black triangles. They take the direction of their own face
  const C = THREE.ShaderChunk as Record<string, string>, v = 'vNormal = normalize( transformedNormal );', f = 'vec3 normal = normalize( vNormal );';
  C.normal_vertex = C.normal_vertex.replace(v, 'vNormal = transformedNormal * inversesqrt( max( dot( transformedNormal, transformedNormal ), 1e-12 ) );');
  C.normal_fragment_begin = C.normal_fragment_begin.replace(f, 'vec3 normal = dot( vNormal, vNormal ) > 1e-4 ? normalize( vNormal ) : normalize( cross( dFdx( vViewPosition ), dFdy( vViewPosition ) ) + vec3( 0.0, 0.0, 1e-9 ) ) * faceDirection;');
}
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export class Rooms {
  day = 1; /** something bigger is being said */ hush = false; say: (s: string, d?: number) => void = () => { /* page */ }; private glass: THREE.MeshStandardMaterial[] = []; private heard = new Set<string>(); private t = 0; private quiet = 0; private left = 1; private late = false;
  constructor(private home: Home, private folk: Folk, private pair: Pair, private eye: Eye, private hero: Hero) { }
  load(tl: THREE.TextureLoader) {
    const r = this.home.root, stand = r.getObjectByName('coat_stand'); r.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; const q = m.material as THREE.MeshStandardMaterial; if (/sponge|scourer/.test(q.name)) o.visible = false; if (q.transparent && q.opacity > 0.129 && q.opacity < 0.131 && !this.glass.includes(q)) this.glass.push(q); });
    if (stand) { for (const n of ['coat_stand_c_coat0', 'coat_stand_c_coat1']) { const o = stand.getObjectByName(n); if (!o) continue; const b = new THREE.Box3().setFromObject(o); if (b.isEmpty()) continue; /* already changed for the new coats */ const c = b.getCenter(V()), s = b.getSize(V()), top = b.max.y, g = this.coat(s.y, n.endsWith('0') ? 1 : 2), m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: n.endsWith('0') ? 0x3a332b : 0x3b4650, normalMap: scan(tl, 'next/home/linen_n', false, 1), roughness: 0.96, side: THREE.DoubleSide })); m.castShadow = m.receiveShadow = true; const k = new THREE.Group(), w = stand.getWorldPosition(V()), out = Math.atan2(c.x - w.x, c.z - w.z); m.position.set(0, 0, 0); k.add(m); k.position.set(w.x + Math.sin(out) * 0.17, top, w.z + Math.cos(out) * 0.17); k.rotation.y = out; indoorAll(k); r.attach(k); o.visible = false; } }
    /* once the title stands and the loading is over: while the game opens, memory is tightest */ setTimeout(() => measure(r, /^outer$|loaf|bread|door|tablecloth|egg/i), 2500);
  }
  /** a coat on its peg: gathered at the collar, sleeves hanging, the cloth falling in folds */
  private coat(h: number, seed: number) {
    const N = 40, M = 16, P: number[] = [], U: number[] = [], I: number[] = [], tube = (cx: number, cz: number, y0: number, len: number, rx: (k: number) => number, rz: (k: number) => number, folds: number, deep: number, tilt: number) => { const b = P.length / 3; for (let j = 0; j <= M; j++) { const k = j / M; for (let i = 0; i <= N; i++) { const a = i / N * Math.PI * 2, f = 1 + deep * k * (Math.sin(a * folds + seed + k * 0.8) + 0.5 * Math.sin(a * (folds * 2 - 1) + seed * 3)); P.push(cx + Math.sin(a) * rx(k) * f + tilt * k, y0 - k * len + (k > 0.98 ? 0.012 * Math.sin(a * 3 + seed) : 0), cz + Math.cos(a) * rz(k) * f); U.push(i / N * 3, k * len * 4); } } for (let j = 0; j < M; j++) for (let i = 0; i < N; i++) { const a = b + j * (N + 1) + i, c = a + N + 1; I.push(a, c, a + 1, a + 1, c, c + 1); } };
    const ease = (k: number) => Math.min(1, k * 6) ** 0.55; tube(0, 0, 0, h, (k) => 0.03 + 0.125 * ease(k) + 0.045 * k, (k) => 0.025 + 0.05 * ease(k) + 0.03 * k, 5, 0.13, 0); for (const s of [-1, 1]) tube(s * 0.13, 0.015, -0.075, Math.min(0.62, h * 0.72), (k) => 0.03 + 0.03 * ease(k) - 0.008 * k, (k) => 0.03 + 0.03 * ease(k) - 0.008 * k, 3, 0.1, s * 0.045); tube(0, -0.005, 0.035, 0.07, () => 0.062, () => 0.045, 3, 0.05, 0);
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); return g;
  }
  /** has this been said today */ knows(id: string) { return this.heard.has(this.day + id); }
  /** once in a day */
  private once(id: string, near: boolean, line: string, d = 4.5) { const k = this.day + id; if (!near || this.quiet > 0 || this.heard.has(k)) return; this.heard.add(k); this.quiet = 6; this.say(line, d); }
  update(dt: number, room: boolean, thing: THREE.Vector3 | null) {
    this.t += dt; this.quiet -= dt; const p = this.hero.pos, y = this.eye.yaw, f = V(Math.sin(y), 0, Math.cos(y)), r = V(-Math.cos(y), 0, Math.sin(y)), dusk = this.home.dusk > 0.5, eyeIn = room; const o = eyeIn ? 0.13 : dusk ? 0.2 : 0.74; for (const g of this.glass) g.opacity += (o - g.opacity) * Math.min(1, dt * 5);
    // who greets you, and what you could take, must not stand behind your own back
    let q: THREE.Vector3 | null = thing; for (const a of this.folk.all) if (a.hail > 0 && Math.hypot(a.x - p.x, a.z - p.z) < 3.2) q = V(a.x, p.y, a.z); if (q && this.eye.wantSide === null) { const dx = q.x - p.x, dz = q.z - p.z, on = dx * f.x + dz * f.z, side = dx * r.x + dz * r.z; if (on > 0.2 && Math.abs(side) < 1.1) { if (q !== thing && Math.abs(side) > 0.08) this.left = side < 0 ? -1 : 1; this.eye.wantSide = room ? 0.8 : q === thing ? 1.05 : 1.0 * this.left; } }
    if (dusk !== this.late) { /* at dusk wool takes the brown of the street, not the blue of the sky */ this.late = dusk; this.folk.crowd.group.traverse((o) => { const m = (o as THREE.Mesh).material as THREE.MeshStandardMaterial | undefined; if (m?.isMeshStandardMaterial) m.color.setRGB(...(!dusk ? [1, 1, 1] : m.defines?.SKIN !== undefined ? [1.3, 0.95, 0.75] : [0.95, 0.75, 0.6]) as [number, number, number]); }); }
    if (room || this.hush) return; const s = this.pair.step, d = Math.hypot(p.x - s.x, p.z - s.z);
    if (this.pair.up && this.day === 1) this.once('boots', d < 4.2, 'A woman, behind the door: \u201cBoots! Every day, boots!\u201d Somebody laughs.'); else if (!this.pair.up && this.day > 2) this.once('gone', Math.hypot(p.x - s.x - 4, p.z - s.z) < 9, 'A neighbour: \u201cNumber 7? There is a 6 and a 9.\u201d', 5.5);
  }
}
