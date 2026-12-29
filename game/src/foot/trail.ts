import * as THREE from 'three';
import type { P3, Solids } from './solids';
import type { Ways } from './ways';
import { Lead } from './lead';
import { GUIDE } from './goal';
/* The way to the gold mark, drawn on the ground so that nobody has to read: a row of gold arrows that leads round the corner, one bigger
   arrow that always lies at your own feet and turns towards the way (also when the way is behind you). The place itself has its sign; a
   column of light over it looked like nothing in the world. All of it is gone when you are nearly there. */
const N = 11, GAP = 1.25, NEAR = 2.3, M = N + 1;
export class Trail {
  lead = GUIDE ? new Lead() : null; /** seconds since he whistled */ called = 9;
  /** where the camera is */ eye: P3 | null = null; root = new THREE.Group(); mesh: THREE.InstancedMesh; /** which way to go from here (as yaw), or null */ dir: number | null = null; /** metres left on foot */ left = 0; /** the first place where the way bends: a doorway, a corner; null when it goes straight there */ turn: { x: number; z: number } | null = null; private way: { x: number; z: number }[] | null = null; private look = 0; private k = 0; private yaw = 0; private t = 0; private m = new THREE.Matrix4(); private q = new THREE.Quaternion(); private c = new THREE.Color();
  constructor(private solids: Solids, private ways: Ways) {
    const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d')!; x.lineJoin = 'round'; x.beginPath(); for (const [i, [u, v]] of [[64, 12], [112, 66], [83, 66], [83, 114], [45, 114], [45, 66], [16, 66]].entries()) if (i) x.lineTo(u, v); else x.moveTo(u, v); x.closePath(); x.strokeStyle = 'rgba(30,16,2,.62)'; x.lineWidth = 15; x.stroke(); x.strokeStyle = x.fillStyle = '#fff'; x.lineWidth = 5; x.stroke(); x.fill(); const map = new THREE.CanvasTexture(c); map.anisotropy = 8; map.colorSpace = THREE.SRGBColorSpace;
    const flat = new THREE.PlaneGeometry(1, 1); flat.rotateX(-Math.PI / 2); flat.rotateY(Math.PI); this.mesh = new THREE.InstancedMesh(flat, new THREE.MeshBasicMaterial({ map, transparent: true, /* like worn chalk, the floor shows through: solid white read as a fault */ opacity: 0.45, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, fog: false }), M); this.mesh.frustumCulled = false; this.mesh.renderOrder = 3; this.mesh.visible = false; for (let i = 0; i < M; i++) this.mesh.setColorAt(i, this.c.set(0));
    this.root.add(this.mesh); if (this.lead) this.root.add(this.lead.root);
  }
  /** `to`: where the mark stands, or null for none */
  update(dt: number, you: P3, to: { x: number; z: number } | null, bright: number, room = false) {
    this.t += dt; this.called += dt; this.look -= dt; if (!to) this.way = null; else if (this.look <= 0) { this.look = 0.35; this.way = this.ways.path(you, to.x, to.z) ?? this.way; }
    const w = this.way, far = to ? Math.hypot(to.x - you.x, to.z - you.z) : 0, on = !!w && (far > (room || GUIDE ? 1.7 : 4) || w.length > 2); this.k += ((on ? 1 : 0) - this.k) * Math.min(1, dt * 3); this.mesh.visible = this.k > 0.02 && !!w; this.dir = this.turn = null;
    if (this.lead) this.lead.root.visible = false; if (!w || !this.mesh.visible) return;
    const p = [{ x: you.x, z: you.z }, ...w.slice(1)], slide = (this.t * 0.8) % GAP; let all = 0; for (let i = 1; i < p.length; i++) all += Math.hypot(p[i].x - p[i - 1].x, p[i].z - p[i - 1].z); this.left = all;
    const at = (s: number) => { for (let j = 1; j < p.length; j++) { const L = Math.hypot(p[j].x - p[j - 1].x, p[j].z - p[j - 1].z); if (s <= L || j === p.length - 1) { const q = Math.min(1, s / Math.max(L, 1e-3)); return { x: p[j - 1].x + (p[j].x - p[j - 1].x) * q, z: p[j - 1].z + (p[j].z - p[j - 1].z) * q }; } s -= L; } return p[0]; };
    const put = (i: number, x: number, z: number, yaw: number, size: number, lit: number) => { /* right under the lens it would be one huge yellow shape */ if (this.eye) size *= 0.001 + Math.min(1, Math.max(0, (Math.hypot(this.eye.x - x, this.eye.z - z) - 1.3) / 0.9)); /* as it shrinks away at the end it would be a white crumb on the mat */ if (size < 0.13) size = 0.0001; const y = this.solids.floor(x, z, you.y + 0.1) + 0.035; this.m.compose(new THREE.Vector3(x, y, z), this.q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(size, 1, size)); this.mesh.setMatrixAt(i, this.m); this.mesh.setColorAt(i, this.c.setRGB(0.84, 0.7, 0.5).multiplyScalar(lit * bright)); };
    if (this.lead) { const q = at(Math.min(all, 1.8)); this.dir = Math.atan2(q.x - you.x, q.z - you.z); this.mesh.visible = false; { let s = 0; for (let i = 1; i < p.length - 1; i++) { const a = p[i - 1], b = p[i], c = p[i + 1]; s += Math.hypot(b.x - a.x, b.z - a.z); if (s < 0.9) continue; const t = Math.atan2(c.x - b.x, c.z - b.z) - Math.atan2(b.x - you.x, b.z - you.z); if (Math.abs(Math.atan2(Math.sin(t), Math.cos(t))) > 0.4) { this.turn = b; break; } } } /* outdoors a faint trace of it shows through sandbags; on the wall of a room that was a stain */ this.lead.root.children[1].visible = !room; this.lead.update(this.t, this.k, p, all, you, this.eye ?? you, (x, z) => this.solids.floor(x, z, you.y + 0.1), bright, this.called < 2.6 ? this.called : -1); return; }
    for (let i = 0; i < N; i++) { const s = NEAR + i * GAP + slide, a = this.k * Math.min(1, (s - NEAR) / 0.5) * Math.min(1, (NEAR + N * GAP - s) / 3) * Math.min(1, Math.max(0, (all - s - 0.5) / 0.6)), q = at(s), r = at(s - 0.45), e = at(s + 0.45); put(i, q.x, q.z, Math.atan2(e.x - r.x, e.z - r.z), 0.36 * Math.max(0.001, a), 0.8); }
    { /* the one at your feet */ const q = at(Math.min(all, 1.8)), want = Math.atan2(q.x - you.x, q.z - you.z), d = Math.atan2(Math.sin(want - this.yaw), Math.cos(want - this.yaw)); this.yaw += d * Math.min(1, dt * 7); this.dir = want; const r = 1.0 + 0.09 * Math.sin(this.t * 4.2); put(N, you.x + Math.sin(this.yaw) * r, you.z + Math.cos(this.yaw) * r, this.yaw, 0.48 * this.k * Math.min(1, Math.max(0, (all - 1.4) / 1.5)) + 0.001, 0.9); }
    this.mesh.instanceMatrix.needsUpdate = true; this.mesh.instanceColor!.needsUpdate = true;
  }
}
