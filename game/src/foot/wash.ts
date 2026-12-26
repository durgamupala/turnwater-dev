import * as THREE from 'three';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { hookAir } from '../next/cine';
import { slices } from './slices';
import { far as thin } from './weigh';
/* Washing on its lines. The clothes are cut out, sewn and hung up by a cloth simulation (tools/game/walkstreet/washing.py), so every fold
   is one the cloth made itself; here they are dyed, pegged to a line that sags, and moved by the wind. */
interface Part { name: string; verts: number; index: number; pegs: number[]; wide: [number, number]; low: number }
interface Piece extends Part { P: Int16Array; U: Uint16Array; N: Int8Array; I: Uint16Array }
/** what hangs on a line: the piece, its dye, and 1 = a striped shirt, 2 = bands at the hem of a towel */
export type Hung = [name: string, dye: number, weave?: number];
export interface Line { a: THREE.Vector3; b: THREE.Vector3; wear: Hung[]; sag?: number }
const ROPE = 0.005;

async function pieces(): Promise<Map<string, Piece>> {
  const [list, bin] = await Promise.all([fetch('foot/wash/wash.json').then((r) => r.json() as Promise<Part[]>), fetch('foot/wash/wash.bin').then((r) => r.arrayBuffer())]), out = new Map<string, Piece>(); let o = 0;
  for (const p of list) {
    const n = p.verts, P = new Int16Array(bin, o, n * 3); o += n * 6 + (n % 2 ? 2 : 0); const U = new Uint16Array(bin, o, n * 2); o += n * 4; const N = new Int8Array(bin, o, n * 4); /* normal, light in the folds */ o += n * 4;
    const I = new Uint16Array(bin, o, p.index); o += p.index * 2 + (p.index % 2 ? 2 : 0); out.set(p.name, { ...p, P, U, N, I });
  }
  return out;
}
/** a wooden peg: a round head and two legs, one on each side of the line */
function peg(): THREE.BufferGeometry {
  const leg = (z: number) => { const g = new THREE.CylinderGeometry(0.0062, 0.0046, 0.068, 7, 1).scale(1, 1, 0.45); g.translate(0, -0.030, z); return g; };
  return mergeGeometries([leg(0.0118), leg(-0.0118), new THREE.CylinderGeometry(0.0062, 0.0128, 0.016, 8, 1).translate(0, 0.012, 0), new THREE.SphereGeometry(0.0088, 8, 6).translate(0, 0.0265, 0)])!;
}

export async function washing(tl: THREE.TextureLoader, lines: Line[], time: { value: number }): Promise<{ root: THREE.Group; /** the ground each line's clothes hang over */ hang: { x: number; z: number; turn: number; hx: number; low: number; top: number }[] }> {
  const all = await pieces(), root = new THREE.Group(), gs: THREE.BufferGeometry[] = [], wood: THREE.BufferGeometry[] = [], cords: THREE.BufferGeometry[] = [], hang: { x: number; z: number; turn: number; hx: number; low: number; top: number }[] = [], up = new THREE.Vector3(0, 1, 0), dye = new THREE.Color(), pegs = peg(); let seed = 0;
  for (const L of lines) {
    const len = L.a.distanceTo(L.b), dir = L.b.clone().sub(L.a).setY(0).normalize(), turn = Math.atan2(-dir.z, dir.x), deep = L.sag ?? 0.2, sag = (d: number) => { const k = d / len; return new THREE.Vector3().lerpVectors(L.a, L.b, k).addScaledVector(up, -deep * 4 * k * (1 - k)); };
    const lay = L.wear.map(([name, c, w]) => ({ p: all.get(name)!, c, w: w ?? 0 })), wide = lay.reduce((a, l) => a + l.p.wide[1] - l.p.wide[0], 0), gap = Math.max(0.03, Math.min(0.24, (len - 0.5 - wide) / (lay.length + 1))); let d = (len - wide - gap * (lay.length - 1)) / 2, low = 0; const from = d;
    for (const { p, c, w } of lay) {
      if (d + p.wide[1] - p.wide[0] > len - 0.1) break; const at = d - p.wide[0], n = p.verts, pos = new Float32Array(n * 3), nor = new Int8Array(n * 4), uv = new Uint16Array(p.U), col = new Uint8Array(n * 4), hung = new Float32Array(n * 4), mid = new Float32Array(n * 3), M = sag(at), q = new THREE.Vector3(); M.y += p.low / 2; dye.set(c); seed++; low = Math.min(low, p.low);
      for (let i = 0; i < n; i++) {
        const x = p.P[i * 3] / 1e4, y = p.P[i * 3 + 1] / 1e4, z = p.P[i * 3 + 2] / 1e4; q.copy(sag(at + x)); pos.set([q.x - dir.z * z, q.y + y, q.z + dir.x * z], i * 3); const a = p.N[i * 4], b = p.N[i * 4 + 1], e = p.N[i * 4 + 2];
        nor.set([dir.x * a - dir.z * e, b, dir.z * a + dir.x * e, 0], i * 4); col.set([dye.r * 255, dye.g * 255, dye.b * 255, w * 100], i * 4); hung.set([dir.x, dir.z, Math.max(0, -y), (p.N[i * 4 + 3] & 255) + seed * 256], i * 4); mid.set([M.x, M.y, M.z], i * 3);
      }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(nor, 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(uv, 2, true)); g.setAttribute('dye', new THREE.BufferAttribute(col, 4, true)); g.setAttribute('hung', new THREE.BufferAttribute(hung, 4)); g.setAttribute('mid', new THREE.BufferAttribute(mid, 3)); g.setIndex(new THREE.BufferAttribute(p.I, 1)); gs.push(g);
      for (const e of p.pegs) { const g2 = pegs.clone(), s = sag(at + e); g2.rotateZ((Math.sin(seed * 7 + e * 31)) * 0.09); g2.rotateY(turn); g2.translate(s.x, s.y, s.z); wood.push(g2); }
      d += p.wide[1] - p.wide[0] + gap;
    }
    const c = sag((from + d - gap) / 2); hang.push({ x: c.x, z: c.z, turn, hx: (d - gap - from) / 2, low: c.y + low, top: c.y });
    for (let i = 0; i < 12; i++) { const a = sag(len * i / 12), b = sag(len * (i + 1) / 12); cords.push(new THREE.CylinderGeometry(ROPE, ROPE, a.distanceTo(b) + 0.002, 5, 1, true).rotateX(Math.PI / 2).applyMatrix4(new THREE.Matrix4().lookAt(a, b, up).setPosition(a.lerp(b, 0.5)))); }
  }
  const map = await tl.loadAsync('foot/wash/wash.webp'); map.flipY = false; map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  const head = '#include <common>\nuniform float uT; attribute vec4 dye; attribute vec4 hung; attribute vec3 mid; uniform vec4 uSeeTo; varying float vGone; varying vec4 vDye; varying vec2 vSky;';
  const wind = `#include <begin_vertex>
    { float d = hung.z, own = floor(hung.w / 256.0), both = hung.w - own * 256.0, s = dot(position.xz, hung.xy); vDye = dye; vSky = vec2(floor(both / 16.0), mod(both, 16.0)) / 15.0; /* the whole of it swings, the hem flutters; what is pegged stays */
      float w = d * d * (0.075 * sin(uT * 1.35 + s * 0.8 + own) + 0.03 * sin(uT * 2.3 + own * 2.1)) + d * 0.028 * sin(uT * 3.3 + s * 5.0 + d * 3.5) * smoothstep(0.05, 0.5, d); transformed.xz += vec2(-hung.y, hung.x) * w; transformed.y += w * w / max(d, 0.1) * 0.5;
      /* a garment between the camera and him goes away as a whole, never with a hole in it */ vec3 a = uSeeTo.xyz - cameraPosition, b = mid - cameraPosition; float L = length(a), t = dot(a, b) / L; vGone = uSeeTo.w > .5 && t > -.6 && t < L - .35 ? 1. - smoothstep(.75, 1.05, length(b - a * (t / L))) : 0.; }`;
  const m = new THREE.MeshStandardMaterial({ map, roughness: 0.94, side: THREE.DoubleSide }); m.userData.whole = true; m.onBeforeCompile = (s) => {
    s.uniforms.uT = time; s.vertexShader = s.vertexShader.replace('#include <common>', head).replace('#include <begin_vertex>', wind);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vGone; varying vec4 vDye; varying vec2 vSky;').replace('#include <map_fragment>', `
      if (vGone > 0.001 && vGone > fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))))) discard;
      #include <map_fragment>
      { vec2 p = vMapUv * vec2(2048.0, 1024.0) / 900.0; vec3 c = vDye.rgb; float px = fwidth(p.x) + fwidth(p.y), kind = vDye.a * 2.55;
        /* woven in: a striped shirt, blue bands on a towel */ if (kind > 0.5 && kind < 1.5) c *= mix(vec3(1.0), vec3(0.42, 0.50, 0.62), smoothstep(0.0, 1.0, (0.5 + 0.5 * sin(p.x * 620.0) - 0.62) * 6.0) * smoothstep(0.012, 0.004, px) + 0.32 * smoothstep(0.004, 0.012, px));
        if (kind > 1.5) c = mix(c, vec3(0.10, 0.15, 0.24), step(abs(p.y - 0.115), 0.011) + step(abs(p.y - 0.142), 0.004) + step(abs(p.y - 0.088), 0.004));
        diffuseColor.rgb *= c * 1.12; }`)
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
      { float sky = gl_FrontFacing ? vSky.x : vSky.y; /* the folds shade themselves */ reflectedLight.indirectDiffuse *= 0.25 + 0.85 * sky; reflectedLight.directDiffuse *= 0.55 + 0.45 * smoothstep(0.15, 0.8, sky); /* thin linen lets some of the light behind it through */ reflectedLight.indirectDiffuse += diffuseColor.rgb * 0.035; }`); };
  m.customProgramCacheKey = () => 'wash5';
  const dm = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, side: THREE.DoubleSide }); dm.onBeforeCompile = (s) => { s.uniforms.uT = time; s.vertexShader = s.vertexShader.replace('#include <common>', head.replace('uniform vec4 uSeeTo;', 'const vec4 uSeeTo = vec4(0.0);')).replace('#include <begin_vertex>', wind); }; dm.customProgramCacheKey = () => 'wash5d';
  hookAir(m); const o = new THREE.Mesh(mergeGeometries(gs)!, m); o.name = 'washing'; o.customDepthMaterial = dm; o.castShadow = o.receiveShadow = true; root.add(o); for (const q of slices(o, 9, 14).values()) thin(q, { cast: 22 });
  const lay = (g: THREE.BufferGeometry[], color: number, name: string, to: number) => { const q = new THREE.Mesh(mergeGeometries(g)!, new THREE.MeshStandardMaterial({ color, roughness: 0.9 })); q.name = name; q.receiveShadow = true; root.add(q); for (const x of slices(q, 9, 14).values()) thin(x, { to }); };
  lay(wood, 0x8d7a5e, 'pegs', 24); lay(cords, 0x7d705c, 'washing line', 1e9); return { root, hang };
}
