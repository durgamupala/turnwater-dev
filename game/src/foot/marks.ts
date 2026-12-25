import * as THREE from 'three';
import { airOn, seeded } from '../next/cine';
import { scan } from '../next/place';
import type { Solids } from './solids';
/* What a shell leaves in the road: a real hole you can step down into, its stones thrown about, soot round it. The street remembers:
   a mark is still there the next morning, and mended the morning after. Your own and theirs look the same. */
export interface Mark { x: number; z: number; r: number; day: number; seed: number }
const MAX = 8, HOLE = { value: Array.from({ length: MAX }, () => new THREE.Vector4(0, 0, 0, 0)) };
/** how far the ragged edge lies in this direction, as a share of r. The same sum runs in the shader */
const edge = (a: number, s: number) => 1 + 0.09 * Math.sin(a * 5 + s) + 0.05 * Math.sin(a * 11 + s * 2.3) + 0.03 * Math.sin(a * 23 + s);
/** ground that can be broken: its material leaves out what lies inside a hole */
export function breaks<T extends THREE.Material>(m: T): T {
  const was = m.onBeforeCompile, key = m.customProgramCacheKey; m.onBeforeCompile = (s, r) => { was.call(m, s, r); s.uniforms.uHole = HOLE; s.vertexShader = 'varying vec2 vHole;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvHole=(modelMatrix*vec4(position,1.)).xz;');
    s.fragmentShader = `varying vec2 vHole;uniform vec4 uHole[${MAX}];\n` + s.fragmentShader.replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>\nfor(int i=0;i<${MAX};i++){vec4 h=uHole[i];if(h.z<=0.)break;vec2 e=vHole-h.xy;float d=length(e);if(d<h.z*1.2){float a=atan(e.x,e.y);if(d<h.z*(1.+.09*sin(a*5.+h.w)+.05*sin(a*11.+h.w*2.3)+.03*sin(a*23.+h.w)))discard;}}`); }; m.customProgramCacheKey = () => key.call(m) + 'hole'; return m;
}
const DEEP = 0.36, dip = (k: number) => k >= 1 ? 0 : -DEEP * Math.pow(1 - k * k, 0.8);
export class Marks {
  root = new THREE.Group(); list: Mark[] = []; private shown: { m: Mark; o: THREE.Group }[] = []; private soil: THREE.Material; private stone: THREE.Material; private soot: THREE.Material; private cob: THREE.BufferGeometry;
  constructor(private solids: Solids, tl: THREE.TextureLoader) {
    this.soil = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/path_d', true, 0.9), normalMap: scan(tl, 'next/home/path_n', false, 0.9), vertexColors: true, roughness: 1 }); this.stone = new THREE.MeshStandardMaterial({ map: scan(tl, 'next/home/plaster_d', true, 1), color: 0xffffff, roughness: 0.85 });
    const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d')!, R = seeded(31); { const g = x.createRadialGradient(128, 128, 30, 128, 128, 126); g.addColorStop(0, 'rgba(12,10,8,.86)'); g.addColorStop(0.35, 'rgba(16,13,10,.62)'); g.addColorStop(0.7, 'rgba(24,20,15,.2)'); g.addColorStop(1, 'rgba(24,20,15,0)'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); for (let i = 0; i < 46; i++) { const a = R() * 6.283, l = 62 + R() * 62, w = 0.02 + R() * 0.05; x.fillStyle = `rgba(18,14,10,${0.08 + R() * 0.2})`; x.beginPath(); x.moveTo(128 + Math.cos(a - w) * 40, 128 + Math.sin(a - w) * 40); x.lineTo(128 + Math.cos(a) * l, 128 + Math.sin(a) * l); x.lineTo(128 + Math.cos(a + w) * 40, 128 + Math.sin(a + w) * 40); x.fill(); } }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; this.soot = breaks(new THREE.MeshStandardMaterial({ map: t, transparent: true, depthWrite: false, roughness: 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 }));
    // one worn paving stone, its corners rubbed round
    const g = new THREE.BoxGeometry(0.17, 0.12, 0.13, 3, 3, 3), p = g.getAttribute('position'), v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const q = v.clone().set(v.x / 0.085, v.y / 0.06, v.z / 0.065), k = q.length(); v.multiplyScalar(k > 1.25 ? 1.25 / k * 1.02 : 1); p.setXYZ(i, v.x, v.y, v.z); } g.computeVertexNormals(); this.cob = g;
  }
  /** a shell has gone off here. The oldest hole is filled in when there are too many */
  add(x: number, z: number, r: number, day: number) { if (this.list.some((m) => Math.hypot(m.x - x, m.z - z) < (m.r + r) * 0.8)) return null; const m: Mark = { x, z, r, day, seed: 1 + ((x * 12.9 + z * 78.2) % 6 + 6) % 6 }; this.list.push(m); if (this.list.length > MAX) this.list.shift(); this.show(); return m; }
  /** a new morning: what is older than yesterday has been mended */
  morning(day: number) { this.list = this.list.filter((m) => m.day >= day - 1); this.show(); }
  /** how far the ground is dug away here */
  dig(x: number, z: number) { let h = 0; for (const m of this.list) { const d = Math.hypot(x - m.x, z - m.z); if (d < m.r) h = Math.min(h, dip(d / m.r)); } return h; }
  private show() { for (const s of this.shown.filter((s) => !this.list.includes(s.m))) { this.root.remove(s.o); s.o.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && m.geometry !== this.cob) m.geometry.dispose(); }); } this.shown = this.shown.filter((s) => this.list.includes(s.m)); for (const m of this.list) if (!this.shown.some((s) => s.m === m)) { const o = this.build(m); airOn(o); this.root.add(o); this.shown.push({ m, o }); } HOLE.value.forEach((h, i) => { const m = this.list[i]; if (m) h.set(m.x, m.z, m.r, m.seed); else h.set(0, 0, 0, 0); }); }
  private build(m: Mark) {
    const o = new THREE.Group(), y = this.flat(m.x, m.z), R = seeded(Math.round(m.seed * 1000)), NA = 56, NR = 9, P: number[] = [], U: number[] = [], C: number[] = [], I: number[] = []; o.position.set(m.x, y, m.z);
    for (let j = 0; j <= NR; j++) for (let i = 0; i <= NA; i++) { const a = i / NA * Math.PI * 2, k = j / NR, d = m.r * k * 1.03 * edge(a, m.seed), rough = (Math.sin(a * 7 + k * 9 + m.seed) + Math.sin(a * 13 - k * 17)) * 0.018 * (k < 1 ? 1 : 0), h = j === NR ? 0.004 : dip(k) + rough; P.push(Math.sin(a) * d, h, Math.cos(a) * d); U.push(m.x + Math.sin(a) * d, m.z + Math.cos(a) * d); const s = 0.1 + 0.2 * Math.pow(k, 1.6) + 0.03 * Math.sin(a * 9 + k * 5); C.push(s * 1.02, s * 0.84, s * 0.72); }
    for (let j = 0; j < NR; j++) for (let i = 0; i < NA; i++) { const a = j * (NA + 1) + i, b = a + NA + 1; I.push(a, b, a + 1, a + 1, b, b + 1); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals(); const bowl = new THREE.Mesh(g, this.soil); bowl.receiveShadow = true; o.add(bowl);
    const s = new THREE.PlaneGeometry(m.r * 5, m.r * 5); s.rotateX(-Math.PI / 2); const soot = new THREE.Mesh(s, this.soot); soot.position.y = 0.006; soot.receiveShadow = true; o.add(soot);
    const n = Math.round(44 * m.r), st = new THREE.InstancedMesh(this.cob, this.stone, n), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), c = new THREE.Color(); for (let i = 0; i < n; i++) { const a = R() * Math.PI * 2, rim = i < n * 0.55, inside = i > n * 0.86, d = m.r * (rim ? 0.97 + R() * 0.2 : inside ? 0.15 + R() * 0.55 : 1.15 + Math.pow(R(), 1.6) * 1.7), k = 0.75 + R() * 0.6, x = Math.sin(a) * d, z = Math.cos(a) * d, h = inside ? dip(d / m.r) + 0.03 : rim ? 0.035 + R() * 0.03 : this.flat(m.x + x, m.z + z) - y + 0.04 * k; E.set(rim ? 0.5 * Math.cos(a) + (R() - 0.5) * 0.9 : (R() - 0.5) * 0.5, R() * 6.3, rim ? -0.5 * Math.sin(a) + (R() - 0.5) * 0.9 : (R() - 0.5) * 0.5); M.compose(new THREE.Vector3(x, h, z), Q.setFromEuler(E), new THREE.Vector3(k, k, k)); st.setMatrixAt(i, M); const l = 0.1 + R() * 0.1; st.setColorAt(i, c.setRGB(l * 1.05, l * 0.97, l * 0.85)); } st.castShadow = st.receiveShadow = true; o.add(st); return o;
  }
  /** the road before anything fell on it */
  private flat(x: number, z: number) { return this.solids.ground(x, z) - this.dig(x, z); }
}
