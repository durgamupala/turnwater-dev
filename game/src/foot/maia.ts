import * as THREE from 'three';
import { Skirt, type Legs } from './skirt';
import { Tail } from './tail';
import { solidParts } from './take';
import { Cloud } from './cloth';
import { Woman } from './woman';
import type { Sees } from './eyes';
import NET from './maia_net.json';
/* Maia, ten years old. She moves by the same recordings, fitted to her own short legs; besides that she wears a pinafore whose skirt is real cloth (skirt.ts) and two plaits (tail.ts). */
const V = () => new THREE.Vector3(), LINKS = [1, 2, 3, 4, 5, 6];
/** her limbs in stocking and breeches, half as thick as they are, m */ const LIMBS: Legs = { hip: 0.078, thigh: 0.072, knee: 0.063, calf: 0.049, ankle: 0.044, foot: 0.036, arm: 0.032, hand: 0.018, middle: [[-0.011, 0.015], [-0.004, 0.009], [0.006, -0.014], [0.006, -0.012]] };
/** what lies under the skirt counts for the eye as this much further away (m), so that a thigh does not show through the drawn folds of the cloth lying on it */ const UNDER = 0.028;
const under = (m: THREE.Material) => { const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was(s, r); s.vertexShader = s.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
vec4 undr = projectionMatrix * vec4(mvPosition.xyz * (1. + ${UNDER} / max(.05, length(mvPosition.xyz))), 1.); gl_Position.z = undr.z / undr.w * gl_Position.w;`); }; m.customProgramCacheKey = () => key + 'under'; m.needsUpdate = true; };
/** How much of the room's light a part gets that lies in a hollow or under lids, [mirrored, soft]. A material's own envMapIntensity does nothing when the light comes from scene.environment (three r163 on): eyes mirrored the whole sky and turned to milk */
const DIM: [RegExp, number, number][] = [[/_eyes$/, 0.34, 0.5], [/_teeth$/, 0.5, 1], [/_(tongue|inlip)$/, 0.12, 1], [/_lash$/, 0.05, 0.3], [/_fly_/, 0.05, 0.6], [/_hair_plait/, 0.35, 0.8]];
export function dim(m: THREE.Material, mirror: number, soft: number) { const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
#if defined( RE_IndirectDiffuse )
  irradiance *= ${soft.toFixed(3)}; iblIrradiance *= ${soft.toFixed(3)};
#endif
#if defined( RE_IndirectSpecular )
  radiance *= ${mirror.toFixed(3)};
#endif`); }; m.customProgramCacheKey = () => key + `dim${mirror},${soft}`; m.needsUpdate = true; }
/** flesh.ts darkens every dark red-brown point, meant for the wall of an open mouth. At the edge of black hair on brown skin the same colours stand: it cut hard black crumbs into her hairline, behind the ears, into the parting, and a torn line into the mouth. Her mouth has its own shade by depth, so she goes without */
export function whole(m: THREE.Material) { const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace(/float wall = [^;]*;/, 'float wall = 0.;').replace('#include <aomap_fragment>', THREE.ShaderChunk.aomap_fragment); /* put on before flesh.ts or after it, either way */ }; m.customProgramCacheKey = () => key + 'whole'; m.needsUpdate = true; }
/** The small bright window that stands in every living eye. A lamp high up is mirrored under the lid, where nobody sees it, and the eye looks dead; real light comes from a whole bright wall or sky, whose lower edge is seen in the dark of the eye. Only there: the white has its own wet shine */
export function gleam(m: THREE.Material) { const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey(); m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
{ vec3 gd = normalize(vec3(-.5, .3, .8)); float ga = .5;
#if NUM_DIR_LIGHTS > 0
  gd = inverseTransformDirection(directionalLights[0].direction, viewMatrix); vec3 gv = inverseTransformDirection(geometryViewDir, viewMatrix); gd = normalize(vec3(gd.x, 0., gd.z)) * .5 + normalize(vec3(gv.x, 0., gv.z)) * .7; gd.y = .5; gd = (viewMatrix * vec4(normalize(gd), 0.)).xyz; ga = .5 + .8 * min(2., dot(directionalLights[0].color, vec3(.333)));
#endif
  vec3 gr = reflect(-geometryViewDir, normal); vec3 gx = normalize(cross(vec3(0., 1., 0.), gd)), gy = cross(gd, gx); vec2 gp = vec2(dot(gr, gx), dot(gr, gy)) / vec2(.15, .20);
  float gw = (1. - smoothstep(.75, 1.1, max(abs(gp.x), abs(gp.y)))) * step(0., dot(gr, gd)) * (1. - smoothstep(.12, .3, dot(diffuseColor.rgb, vec3(.333)))); reflectedLight.directSpecular += gw * ga; }`); }; m.customProgramCacheKey = () => key + 'gleam'; m.needsUpdate = true; }
/** Where a fold of cloth turns away from the eye, single points of its far side win over the near one along the edge. They are lit from the wrong side: rows of tiny light and dark dots on skirt, straps and sleeves, as if one saw through. A side counts as the far one only when it clearly looks away */
export function edges(m: THREE.Material) { if (m.userData.edges || !(m as THREE.MeshStandardMaterial).isMeshStandardMaterial) return; m.userData.edges = true; const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m); m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
#if defined( DOUBLE_SIDED ) && ! defined( FLAT_SHADED )
if (!gl_FrontFacing && dot(normalize(vNormal), normalize(vViewPosition)) > -.3) { normal = nonPerturbedNormal = normalize(vNormal); faceDirection = 1.;
#ifdef USE_NORMALMAP_TANGENTSPACE
tbn[0] = -tbn[0]; tbn[1] = -tbn[1]; tbn[2] = normal;
#endif
}
#endif`); }; m.customProgramCacheKey = () => key() + 'edges'; m.needsUpdate = true; }
/** What lives on Maia's body by itself: the linen skirt and the two plaits. For any body that has her bones and meshes: `new Worn(woman)` once she is loaded, `step` when she stands as she will be seen (An Inch: Human.dress) */
export class Worn {
  skirt: Skirt | null = null; readonly plaits: Tail[] = []; private readonly bones: Record<string, THREE.Object3D>;
  constructor(readonly she: Woman) {
    she.o.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && /_(head|hands|knees)$/.test(m.name)) for (const x of [m.material].flat()) if (!x.userData.whole) { x.userData.whole = true; whole(x); } if (m.isMesh) for (const [n, a, b] of DIM) if (n.test(m.name)) { for (const x of [m.material].flat()) { if (x.userData.dimmed) continue; x.userData.dimmed = true; dim(x, a, b); if (n.source.includes("eyes")) gleam(x); } } }); if (she.face) she.face.ease0 = 0.16;
    she.o.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && !/_(hair|fly|lash|eyes)/.test(m.name)) for (const x of [m.material].flat()) edges(x); });
    const bones = this.bones = she.bones; she.o.updateMatrixWorld(true); const worn = bones.maia_skirt as THREE.SkinnedMesh | undefined; if (worn) this.skirt = new Skirt(bones, worn, NET as number[][], LIMBS); for (const n of ['maia_breeches', 'maia_knees']) { const m = bones[n] as THREE.SkinnedMesh | undefined; if (m?.isMesh) { m.material = (m.material as THREE.Material).clone(); under(m.material); } }
    const solid = solidParts(bones, she.skins); for (const s of ['l', 'r']) { const c = LINKS.map((k) => bones[`plait_${s}_${k}`]); if (c.every(Boolean)) { const t = new Tail(c, c[c.length - 1].position.clone(), bones, solid); t.swing = 0.984; t.side = s === 'l' ? 0.047 : -0.047; this.plaits.push(t); } }
    this.wool(); (she as unknown as { body: { skirt?: { knees: number; elbows: number } } }).body.skirt = { knees: 0.13, elbows: 0.2 };
    const P = this.plaits, me = this; if (P.length) she.tail = { reset: () => { this.lies(); P.forEach((t) => t.reset()); this.skirt?.reset(); }, step: (dt: number) => { if (this.unseen) return; this.lies(); P.forEach((t) => t.step(dt)); }, set floor(y: number) { P.forEach((t) => (t.floor = y)); if (me.skirt) me.skirt.floor = y; } } as unknown as Tail;
  }
  /** points of the jumper round the plaits, about a finger's breadth apart: the plaits lie on them */ private jumper: { m: THREE.SkinnedMesh; i: number }[] = []; private surf = { p: [] as THREE.Vector3[], n: [] as THREE.Vector3[] };
  private wool() { const seen = new Set<string>(), at = LINKS.flatMap((k) => ['l', 'r'].map((s) => this.bones[`plait_${s}_${k}`])).filter(Boolean).map((b) => b.getWorldPosition(V())), v = V(); if (!at.length) return; for (const n of ['maia_knit', 'maia_knit_neck', 'maia_strap1', 'maia_strap-1', 'maia_bib']) { const m = this.bones[n] as THREE.SkinnedMesh | undefined; if (!m?.isSkinnedMesh) continue; const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); m.applyBoneTransform(i, v); v.applyMatrix4(m.matrixWorld); const far = Math.min(...at.map((a) => a.distanceTo(v))); if (far > 0.34) continue; /* the sleeves too: head down, a plait hangs against them */ if (n !== 'maia_knit') { /* straps and bib: the outer face only. */ /* the collar is a roll: its inner side looks at her neck and would push a plait lying outside it round to the front */ const flat = n === 'maia_knit_neck' ? 0 : 1, c = this.bones[flat ? 'spine_03' : 'neck_01'].getWorldPosition(V()), q = V().fromBufferAttribute(P, i).addScaledVector(V().fromBufferAttribute(m.geometry.attributes.normal, i), 0.01); m.applyBoneTransform(i, q); q.applyMatrix4(m.matrixWorld).sub(v); c.negate().add(v); if (!flat) { q.y = 0; } if (q.dot(c) < 0) continue; } const gap = far > 0.17 ? 0.016 : 0.011, k = [v.x, v.y, v.z].map((x) => Math.round(x / gap)).join() + gap; if (seen.has(k)) continue; seen.add(k); this.jumper.push({ m, i }); this.surf.p.push(V()); this.surf.n.push(V()); } } this.plaits.forEach((t) => (t.cloth = this.surf)); }
  private cloud: Cloud | null = null; private lies() { const S = this.surf; if (!this.jumper.length) return;
    if (!this.cloud) { const all: THREE.Object3D[] = [], v = V(), M = new THREE.Matrix4(); this.cloud = new Cloud(all, this.jumper.map(({ m, i }) => { const g = m.geometry.attributes, e = { mesh: m, swell: [], turn: [], b: [0, 0, 0, 0], w: [0, 0, 0, 0], l: new Array(12).fill(0) as number[], m: new Array(12).fill(0) as number[] }; for (let k = 0; k < 4; k++) { const j = g.skinIndex.getComponent(i, k), w = g.skinWeight.getComponent(i, k); if (!w) continue; const B = m.skeleton.bones[j]; let n = all.indexOf(B); if (n < 0) n = all.push(B) - 1; M.multiplyMatrices(m.skeleton.boneInverses[j], m.bindMatrix); e.b[k] = n; e.w[k] = w; const p = v.fromBufferAttribute(g.position, i).applyMatrix4(M).clone(); p.toArray(e.l, k * 3); v.fromBufferAttribute(g.normal, i).multiplyScalar(0.01).add(new THREE.Vector3().fromBufferAttribute(g.position, i)).applyMatrix4(M).sub(p).toArray(e.m, k * 3); } return e; })); }
    this.cloud.place(); S.p.forEach((p, k) => { p.fromArray(this.cloud!.p, k * 3); S.n[k].fromArray(this.cloud!.q, k * 3); }); }
  /** the cloth, when her bones are where they shall be and the plaits have been stepped with her (woman.ts does that) */ step(dt: number, floor: number) { if (!this.skirt) return; /* nobody sees her (she sits under the table, out of the picture): cloth and plaits rest, and are laid anew when she comes. Left to swing under her as she crept about, the skirt came out on the wrong side of her legs */ if (this.unseen) { this.away = true; return; } if (this.away) { this.away = false; this.skirt.reset(); this.plaits.forEach((t) => t.reset()); } this.she.o.updateMatrixWorld(true); this.skirt.floor = floor; this.skirt.step(dt); }
  private away = false; /** she, or what she stands in, is not drawn */ private get unseen() { let o: THREE.Object3D | null = this.she.o; while (o) { if (!o.visible) return true; o = o.parent; } return false; }
  /** a thing she lifts or carries, where it is in this picture; null: nothing. The skirt lies against it */ holds(box: THREE.Box3 | null, at?: THREE.Matrix4) { const S = this.skirt; if (!S) return; const i = S.boxes.findIndex((b) => b.aside); if (i >= 0) S.boxes.splice(i, 1); if (box && at) S.thing(box, at, true); }
  /** she sits on this now: boxes, each in its own space, and where that stands. None: she stands */ sits(things: { box: THREE.Box3; at: THREE.Matrix4 }[]) { if (!this.skirt) return; this.skirt.boxes.length = 0; for (const t of things) this.skirt.thing(t.box, t.at); }
}
export class Maia extends Woman {
  override loose = 0.3; override fan = 0.16;
  worn: Worn | null = null; get skirt() { return this.worn?.skirt ?? null; } get plaits() { return this.worn?.plaits ?? []; }
  override async load(file: string, gl: THREE.WebGLRenderer) { await super.load(file, gl); this.worn = new Worn(this); }
  /** what she sits on is there for the cloth too */
  override play(name: string) { const t = super.play(name); this.chairs(); return t; }
  override put(x: number, y: number, z: number, yaw: number) { super.put(x, y, z, yaw); this.chairs(); }
  private chairs() { const S = this.skirt, t = this.now?.take as import('./take').Take | undefined, B = (x0: number, y0: number, z0: number, x1: number, y1: number, z1: number) => new THREE.Box3(V().set(x0, y0, z0), V().set(x1, y1, z1)); if (!S) return; S.boxes.length = 0; const at = new THREE.Matrix4().makeRotationY(this.from.yaw).setPosition(this.from.x, this.from.y, this.from.z); if (t?.chair) { const c = t.chair; S.thing(B(-0.21, c.y - 0.05, -0.2, 0.21, c.y, 0.21), at.clone().multiply(new THREE.Matrix4().makeRotationY(c.yaw).setPosition(c.x, 0, c.z))); } for (const b of t?.slabs ?? []) S.thing(B(b.x0 - 0.15, 0, b.z0, b.x1 + 0.15, b.y, b.z1), at); S.reset(); }
  private crate() { const k = this.now?.take as import('./take').Take | undefined, b = k?.box; if (!k || !b) return; const u = Math.min(k.n - 1.001, Math.max(0, this.now!.t * k.fps)), i = Math.floor(u), f = u - i, w = [0, 1, 2, 3].map((j) => b.way[i * 5 + j] * (1 - f) + b.way[(i + 1) * 5 + j] * f), [x, y, z] = b.size.map((v) => v / 2); this.worn?.holds(new THREE.Box3(V().set(-x, -y, -z), V().set(x, y, z)), new THREE.Matrix4().makeRotationY(this.from.yaw).setPosition(this.from.x, this.from.y, this.from.z).multiply(new THREE.Matrix4().makeRotationY(w[3]).setPosition(w[0], w[1], w[2]))); }
  override step(dt: number, sees: Partial<Sees> = {}) { super.step(dt, sees); this.crate(); this.worn?.step(dt, this.from.y); }
}
