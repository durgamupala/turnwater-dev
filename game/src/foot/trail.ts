import * as THREE from 'three';
import type { P3, Solids } from './solids';
import type { Ways } from './ways';
/* The way to the gold mark, drawn on the ground: a short row of small warm lights that starts a step in front of you and leads round
   the corner. It shows the next dozen metres only, moves slowly the way you should go, and is gone when you are nearly there. */
const N = 13, GAP = 1.05, NEAR = 1.5;
export class Trail {
  mesh: THREE.InstancedMesh; private way: { x: number; z: number }[] | null = null; private look = 0; private k = 0; private t = 0; private m = new THREE.Matrix4(); private c = new THREE.Color();
  constructor(private solids: Solids, private ways: Ways) {
    const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.2, 'rgba(255,255,255,.95)'); g.addColorStop(0.36, 'rgba(255,255,255,.32)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64);
    const flat = new THREE.PlaneGeometry(1, 1); flat.rotateX(-Math.PI / 2); this.mesh = new THREE.InstancedMesh(flat, new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4, fog: false }), N); this.mesh.frustumCulled = false; this.mesh.renderOrder = 3; this.mesh.visible = false; for (let i = 0; i < N; i++) this.mesh.setColorAt(i, this.c.set(0));
  }
  /** `to`: where the mark stands, or null for none */
  update(dt: number, you: P3, to: { x: number; z: number } | null, bright: number) {
    this.t += dt; this.look -= dt; if (!to) this.way = null; else if (this.look <= 0) { this.look = 0.35; this.way = this.ways.path(you, to.x, to.z) ?? this.way; }
    const w = this.way, far = to ? Math.hypot(to.x - you.x, to.z - you.z) : 0; this.k += ((w && (far > 4 || w.length > 2) ? 1 : 0) - this.k) * Math.min(1, dt * 3); this.mesh.visible = this.k > 0.02 && !!w; if (!w || !this.mesh.visible) return;
    const p = [{ x: you.x, z: you.z }, ...w.slice(1)], slide = (this.t * 0.55) % GAP; let all = 0; for (let i = 1; i < p.length; i++) all += Math.hypot(p[i].x - p[i - 1].x, p[i].z - p[i - 1].z);
    for (let i = 0; i < N; i++) { let s = NEAR + i * GAP + slide; const at = s, a = this.k * Math.min(1, (at - NEAR) / 0.8) * Math.min(1, (NEAR + N * GAP - at) / 5) * Math.min(1, Math.max(0, (all - at - 0.6) / 1.2)); let x = you.x, z = you.z; for (let j = 1; j < p.length; j++) { const L = Math.hypot(p[j].x - p[j - 1].x, p[j].z - p[j - 1].z); if (s <= L || j === p.length - 1) { const q = Math.min(1, s / Math.max(L, 1e-3)); x = p[j - 1].x + (p[j].x - p[j - 1].x) * q; z = p[j - 1].z + (p[j].z - p[j - 1].z) * q; break; } s -= L; }
      const y = this.solids.floor(x, z, you.y + 0.1) + 0.035, r = 0.3; this.m.makeScale(r, 1, r).setPosition(x, y, z); this.mesh.setMatrixAt(i, this.m); this.mesh.setColorAt(i, this.c.setRGB(1, 0.62, 0.16).multiplyScalar(Math.max(0, a) * bright)); }
    this.mesh.instanceMatrix.needsUpdate = true; this.mesh.instanceColor!.needsUpdate = true;
  }
}
