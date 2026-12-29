import type { Thing } from '../things/list';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { ACROSS, Baked } from '../../foot/baked';
import { houses, slices } from '../../foot/slices';
import { airOn } from '../../next/cine';
import type { Outdoors } from './light';
/* The engine's own table for shine holds 0 where a face is seen exactly edge on, and it divides by that: 1 / 0, then times no light, is not a number. On an iPhone that is a black or pink dot. For every material of the page */
{ const C = THREE.ShaderChunk as Record<string, string>, was = 'float EssMs = material.dfg.x + material.dfg.y;'; if (!C.lights_fragment_begin.includes(was)) { if (!C.lights_fragment_begin.includes('float EssMs = max(')) throw new Error('the engine has changed how it counts shine: look again whether it can divide by nothing'); } else C.lights_fragment_begin = C.lights_fragment_begin.replace(was, 'float EssMs = max( material.dfg.x + material.dfg.y, 0.01 );'); }
/* What street, yard, lane and bridge share: baked pieces that lie in map metres already, the hour's light on them, and giving everything back. */
const DEEP = /^(near|ground|deep|home|rear|far|far2|bram)$/, OWN = /^inch_/;
/** what the houses of lane, yard and bridge are painted with: [from this x on, red, green, blue, 1 = yellowish brick]. Limewash gone grey, thin ochre, bare brick; nothing bright */
const PAINT: [string, number[][]][] = [
  ['z > 50.0', [[-99, 0.45, 0.41, 0.33, 0], [-40, 0.43, 0.42, 0.38, 1]]],
  ['z > -20.4 && s < 50.0', [[-99, 0.42, 0.40, 0.35, 0], [10, 0.47, 0.39, 0.27, 0], [16.5, 0.45, 0.45, 0.42, 0], [22, 0.36, 0.34, 0.30, 0.7], [31.2, 0.50, 0.46, 0.38, 0], [37.5, 0.44, 0.34, 0.22, 0], [44, 0.45, 0.43, 0.38, 0]]],
  ['s < 49.7', [[-99, 0.45, 0.41, 0.34, 0], [10, 0.38, 0.32, 0.25, 0], [21, 0.48, 0.47, 0.43, 0], [27, 0.45, 0.38, 0.26, 0], [33, 0.36, 0.34, 0.30, 0.7], [42, 0.46, 0.43, 0.36, 0]]],
  ['true', [[-99, 0.47, 0.44, 0.37, 1], [57.2, 0.44, 0.38, 0.28, 1], [65.9, 0.40, 0.38, 0.33, 0]]]];
const FRONT = `vec4 front(float s, float z) { vec4 c = vec4(0.5, 0.47, 0.42, 0.0); ${PAINT.map(([w, l]) => `if (${w}) { ${l.map((f) => `if (s > ${f[0].toFixed(2)}) c = vec4(${f.slice(1).map((x) => x.toFixed(3)).join(', ')});`).join(' ')} }`).join(' else ')} return c; }`;
/** what the weather does to a poor lane's plaster, and never the same twice: damp climbing from the ground, rain running down, and places where it has come off the bricks */
const WEATHER = `if (uReal > 0.5 && real && lay > 1 && lay < 5 && abs(vFace.y) < 0.3) { float u = abs(vFace.x) > 0.6 ? vStand.z + 31.0 + 5.3 * floor(vStand.x + 0.5) : vStand.x + 7.7 * floor(vStand.z + 0.5), y = vStand.y, big = soft2(vec2(u * 0.35, y * 0.30) + 7.0), run = soft2(vec2(u * 2.2, y * 0.14 + 9.0)) * 0.6 + soft2(vec2(u * 6.0, y * 0.25)) * 0.4, damp = smoothstep(1.7, 0.2, y + 0.9 * soft2(vec2(u * 0.9, 3.0)));
  float f = soft2(vec2(u * 0.55 + 3.0, y * 0.5)) * 0.60 + soft2(vec2(u * 1.9, y * 1.7)) * 0.26 + soft2(vec2(u * 6.3, y * 6.1)) * 0.10 + soft2(vec2(u * 19.0, y * 21.0)) * 0.04 + 0.13 * smoothstep(1.9, 0.4, y), e = max(fwidth(f), 0.003), gone = smoothstep(0.715, 0.715 + e * 2.0, f), rim = smoothstep(0.68, 0.715, f) * (1.0 - gone);
  diffuseColor.rgb *= mix(vec3(1.0), vec3(0.60, 0.585, 0.52), damp * 0.8) * (1.0 - 0.34 * smoothstep(0.48, 0.78, run) * (0.35 + 0.65 * big)) * (0.90 + 0.22 * big) * (1.0 - 0.10 * rim);
  if (gone > 0.0) { vec2 b = vec2(u, y) / 3.0; vec3 q = textureGrad(tDetail, vec3(b, 5.0), dFdx(b), dFdy(b)).rgb; q = mix(vec3(dot(q, vec3(0.3, 0.6, 0.1))), q, 0.7); vec3 brick = vec3(0.175, 0.125, 0.095) * q * q * 4.0 * (0.8 + 0.4 * big); /* the edge of the plaster above throws a small shadow on them */ float under = smoothstep(0.715, 0.74, f); dt.rgb = mix(dt.rgb, vec3(0.5), gone); diffuseColor.rgb = mix(diffuseColor.rgb, brick * (0.55 + 0.45 * under), gone); } }
`;
/** the photo of trodden earth has green and purple spots, which its own tint makes much stronger */
const EARTH = 'else dt = textureGrad(tDetail, vec3(at, lyr), dFdx(uvp), dFdy(uvp));', earth = (f: string) => { const n = f.replace(EARTH, EARTH + ' if (lay == 14) dt.rgb = mix(dt.rgb, vec3(dot(dt.rgb, vec3(0.333))), 0.85);').replace('if (!strip) tn = texture2D(tTint, vB.zw).rgb;', 'if (!strip) tn = texture2D(tTint, vB.zw).rgb; /* its colour comes from one warm grey brown: the packed picture has blocks of pink and green in it */ if (lay == 14) tn = dot(tn, vec3(0.333)) * vec3(1.12, 1.03, 0.85);'); if (!n.includes('pink and green') || !n.includes('0.85);')) throw new Error('the ground keeps its spots: baked.ts has changed'); return n; };
function soil(m: THREE.Material) { const was = m.onBeforeCompile; m.onBeforeCompile = function (s, r) { was.call(m, s, r); s.fragmentShader = earth(s.fragmentShader); }; m.customProgramCacheKey = () => 'baked earth'; }
function paint(m: THREE.Material) { const was = m.onBeforeCompile; m.onBeforeCompile = function (s, r) { was.call(m, s, r); const n = s.fragmentShader.replace(/vec4 front\(float s, float side\) \{.*\n/, FRONT + '\n').replace('(own.a > 0.5 ? vec3(0.34, 0.25, 0.145) : vec3(0.175, 0.106, 0.074))', '(own.a > 0.5 ? vec3(0.27, 0.215, 0.155) : vec3(0.165, 0.112, 0.085))').replace('vec3(0.42, 0.20, 0.15)', 'vec3(0.40, 0.33, 0.20)'); if (n === s.fragmentShader) throw new Error('the walls of the lane keep the colours of the street: front() of baked.ts has changed'); if (!n.includes('/* weather */')) throw new Error('nowhere to put the weather: baked.ts has changed'); s.fragmentShader = earth(n.replace('/* weather */', WEATHER)); }; m.customProgramCacheKey = () => 'baked inch'; }
/** The sun's shadow of what never moves is already in the baked light. For people, hands and carried things one single plain shape throws it: the big walls of the list, 12 cm slimmer than they are, so that it stays inside the baked shadow. What moves keeps throwing its own */
export function shade(root: THREE.Object3D, list: Thing[], day: Outdoors, W: Walls) {
  const moves = new Set(list.filter((t) => t.kind === 'move' || t.kind === 'loose').map((t) => t.id)); const off = (o: THREE.Object3D) => { if (moves.has(o.name)) return; if ((o as THREE.Mesh).isMesh && (o as THREE.Mesh).castShadow) o.castShadow = false; for (const c of o.children) off(c); }; off(root); if (day.sun.power <= 1) return;
  const P: number[] = [], m = new THREE.Matrix4(), v = new THREE.Vector3(), box = new THREE.BoxGeometry(1, 1, 1).toNonIndexed(), B = box.getAttribute('position'); for (const t of list) { if (t.kind !== 'wall' || t.size[1] < 1.6 || t.id.startsWith('front_') || Math.max(t.size[0], t.size[2]) < 0.6) continue; const w = Math.max(0.05, t.size[0] - 0.24), d = Math.max(0.05, t.size[2] - 0.24), h = t.size[1] - 0.12; m.makeRotationY(t.turn ?? 0).setPosition(t.x, (t.y ?? 0) + h / 2, t.z).scale(v.set(w, h, d)); for (let i = 0; i < B.count; i++) P.push(...v.fromBufferAttribute(B, i).applyMatrix4(m).toArray()); } box.dispose();
  const o = new THREE.Mesh(W.keep(new THREE.BufferGeometry()), W.keep(new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }))); o.geometry.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.name = 'sun_shade'; o.castShadow = true; root.add(o);
}
const noAcross = new URLSearchParams(location.search).has('noacross');
export class Walls {
  readonly gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder); readonly ktx: KTX2Loader; readonly baked: Baked; private goods: Promise<THREE.Texture> | null = null; private across: Promise<THREE.Texture> | null = null; private extra: { dispose(): void }[] = [];
  constructor(private gl: THREE.WebGLRenderer, day: Outdoors) {
    this.ktx = new KTX2Loader().setTranscoderPath('basis/').detectSupport(gl); const b = this.baked = new Baked(this.gltf, this.ktx, 'street/');
    b.from = (n) => (OWN.test(n) ? 'inch/' : DEEP.test(n) ? 'street_deep/' : 'street/'); if (!new URLSearchParams(location.search).has('before')) b.stack = 'inch/detail.ktx2'; b.real.value = new URLSearchParams(location.search).has('before') ? 0 : 1; b.film.value.set(0.08, 0.8, 0, day.walls.noon ? 1 : 0.95); b.hour.sky.value.copy(day.walls.sky); b.hour.noon.value = day.walls.noon; b.hour.lamps.value = day.walls.lamps;
  }
  /** a texture, shape or material of its own that goes when the place goes */ keep<T extends { dispose(): void }>(x: T): T { this.extra.push(x); return x; }
  /** `first`: changes the shape before it is parted into houses */ async piece(name: string, first?: (m: THREE.Mesh) => void): Promise<THREE.Mesh> {
    const m = await this.baked.load(name), u = (m.material as THREE.Material).userData.u as Record<string, THREE.IUniform>; if (OWN.test(name)) paint(m.material as THREE.Material); else if (name === 'ground') soil(m.material as THREE.Material); airOn(m);
    if (name === 'inch_town' && !noAcross) u.tAcross.value = await this.mirror(); if (/^(near|deep|home|rear|far|far2|bram)$/.test(name)) { u.uShop.value = 1; if (!noAcross) u.tAcross.value = await this.mirror(); u.tGoods.value = await (this.goods ??= this.ktx.loadAsync('inch/rooms/goods.ktx2').then((t) => { /* packed for the graphics chip: a quarter of the memory */ t.anisotropy = 4; return this.keep(t); })); }
    first?.(m); if (name === 'ground') m.castShadow = false; if (m.userData.parts) houses(m); else if (/^(near|far)$/.test(name)) slices(m, 14); return m;
  }
  /** both rows of houses seen straight on, for whatever is glass */ mirror() { return (this.across ??= this.ktx.loadAsync('inch/across.ktx2').then((t) => { t.wrapS = THREE.ClampToEdgeWrapping; t.anisotropy = 4; return this.keep(t); })); }
  /** a pane before a room that is really there: it shows the street, and by day the room behind it is dimmer than the street. x from..to, y from..to, its plane, which way it looks */
  async pane(x0: number, x1: number, y0: number, y1: number, z: number, out: 1 | -1): Promise<THREE.Mesh> {
    const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { tA: { value: await this.mirror() }, uSky: this.baked.hour.sky }, vertexShader: 'varying vec3 p, n; void main() { vec4 w = modelMatrix * vec4(position, 1.0); p = w.xyz; n = mat3(modelMatrix) * normal; gl_Position = projectionMatrix * viewMatrix * w; }',
      fragmentShader: `uniform sampler2D tA; uniform vec3 uSky; varying vec3 p, n; ${ACROSS} void main() { vec3 go = normalize(p - cameraPosition), N = normalize(n); vec2 cell = floor(vec2(p.x / 1.0, p.y / 0.95)); /* old glass is not quite flat, and no two panes hang alike */ N = normalize(N + vec3(sin(p.y * 5.0 + cell.x * 2.0) * 0.006 + sin(cell.x * 7.1 + cell.y * 3.3) * 0.010, sin(p.x * 4.0 + cell.y) * 0.006 + sin(cell.x * 3.7 + cell.y * 9.1) * 0.010, 0.0)); vec3 m = reflect(go, N); vec4 c = across(tA, p, m); float k = 0.16 + 0.84 * pow(max(1.0 - max(-dot(go, N), 0.0), 0.0), 3.0), near = smoothstep(0.6, 3.0, distance(p, cameraPosition)), dim = 0.52 * near; vec3 see = mix(c.rgb, vec3(0.62, 0.74, 0.92) * uSky, c.a) * k; float a = 1.0 - (1.0 - k) * (1.0 - dim); gl_FragColor = vec4(see / max(a, 0.001), a); #include <tonemapping_fragment>
#include <colorspace_fragment>
}`.replace('; #include', ';\n#include') });
    const g = new THREE.Mesh(this.keep(new THREE.PlaneGeometry(x1 - x0, y1 - y0)), this.keep(m)); g.position.set((x0 + x1) / 2, (y0 + y1) / 2, z); if (out < 0) g.rotation.y = Math.PI; g.name = 'window_glass'; g.renderOrder = 2; return g;
  }
  free(root: THREE.Object3D) {
    const gone = new Set<{ dispose(): void }>(this.extra); const tex = (v: unknown) => { if (v && (v as THREE.Texture).isTexture) gone.add(v as THREE.Texture); };
    root.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; gone.add(m.geometry); for (const x of Array.isArray(m.material) ? m.material : [m.material]) { gone.add(x); for (const v of Object.values(x)) tex(v); for (const v of Object.values((x.userData.u ?? {}) as Record<string, THREE.IUniform>)) tex(v.value); } });
    /* pictures that only a shader of the bakery or the washing knows: what the renderer itself has bound for these materials. What belongs to the page (its sky, its shadows) stays; anything else shared comes back by itself when it is drawn again */
    const seen = new Set<THREE.Material>(); root.traverse((o) => { const m = (o as THREE.Mesh).material; for (const x of Array.isArray(m) ? m : m ? [m] : []) seen.add(x); }); for (const x of seen) { const u = (this.gl.properties.get(x) as { uniforms?: Record<string, THREE.IUniform> }).uniforms ?? {}; for (const [k, v] of Object.entries({ ...u, ...((x as THREE.ShaderMaterial).uniforms ?? {}) })) { const t = v?.value as THREE.Texture | undefined; if (t?.isTexture && !/^(envMap|ltc_|.*ShadowMap|transmission)/.test(k) && !(t as { isRenderTargetTexture?: boolean }).isRenderTargetTexture) gone.add(t); } }
    for (const x of gone) x.dispose(); this.ktx.dispose(); root.removeFromParent(); root.clear();
  }
}
