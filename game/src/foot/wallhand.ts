import * as THREE from 'three';
import type { Hero } from './hero';
/* Whoever stands beside a wall puts a hand on it. The place is looked for on the drawn stones themselves (skin.ts), as big as a hand and
   flat; near a corner the hand slides back until all of it lies on the wall, so its side ends at the edge. It stays on its stone while he
   sways or steps slowly, and lets go when he walks off. */
const V = () => new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), ss = (x: number) => x * x * (3 - 2 * x);
const ANGLES = [50, 68, 34, 84, 18], HIGH = [-0.02, -0.13, 0.08];
export class WallHand {
  /** which hand, how far it is there (0 to 1), and the place under its palm */ h: 0 | 1 = 0; k = 0; at = V(); into = V(); along = V(); private still = 0; private next = 0; private on = false; /** it lies on a table, not on a wall */ private top = false; /** how deep the stone lies under each fingertip, against the palm's own */ deep = [0, 0, 0, 0, 0];
  /** the dark where the hand meets the stone: without it the hand seems to hover */ private dark = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d')!, r = x.createRadialGradient(32, 32, 4, 32, 32, 31); r.addColorStop(0, 'rgba(8,6,5,.85)'); r.addColorStop(0.55, 'rgba(8,6,5,.5)'); r.addColorStop(1, 'rgba(8,6,5,0)'); x.fillStyle = r; x.fillRect(0, 0, 64, 64); const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: 0, map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, fog: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8 })); m.renderOrder = 1; m.visible = false; m.name = 'hand shade'; return m; })();
  constructor(private hero: Hero, scene: THREE.Object3D) { scene.add(this.dark); }
  private shoulder(h: 0 | 1) { return V().setFromMatrixPosition(this.hero.bones[h ? 'upperarm_r' : 'upperarm_l'].matrixWorld); }
  /** `free`: his hands have nothing else to do */
  update(dt: number, free: boolean) {
    const H = this.hero; if (!H.skin || !H.bones.upperarm_l || !H.bones.hand_l) return; const slow = H.speed < 1.05; this.still = free && slow ? this.still + dt * (H.speed < 0.2 ? 1 : 0.5) : 0; this.next -= dt;
    if (this.on) { const s = this.shoulder(this.h), d = this.at.clone().sub(s), F = V().set(Math.sin(H.yaw), 0, Math.cos(H.yaw)); if (!free || H.speed > 1.25 || d.length() > (this.top ? 0.66 : 0.6) || d.length() < 0.2 || d.dot(F) < -0.16 || this.across(this.h, d) > 0.1) this.on = false; }
    else if (this.k <= 0 && this.still > 0.5 && this.next <= 0) { this.next = 0.3; this.on = this.look(); }
    /* the wrist lies in line with the arm (hero.ts): the stone is felt anew under the turned hand, and where it does not all fit he leaves it */ if (this.on && !this.top && this.k > 0.05 && this.k < 0.98) { const D = this.along.clone().applyAxisAngle(this.into, H.wrist[this.h]); if (!this.laid && this.k > 0.3) { this.laid = true; const p = this.at.clone(); if (!this.flat(p, this.into, D, D.clone().cross(this.into).normalize()) || p.distanceTo(this.at) > 0.03) { this.on = false; this.next = 1.5; } } this.sunk(D); if (this.rough && this.k > 0.3 && this.k < 0.6) { this.on = false; this.next = 1.5; } }
    const had = this.k > 0; this.k = Math.max(0, Math.min(1, this.k + (this.on ? dt * 1.7 : -dt * (free ? 2.6 : 5)))); if (!had && !this.k) { this.dark.visible = false; return; }
    const k = ss(this.k); { const m = this.dark, x = this.along.clone().cross(this.into).normalize(), z = this.into.clone().negate(); m.visible = k > 0.03; m.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, this.along, z)); m.position.copy(this.at).addScaledVector(this.along, 0.012).addScaledVector(this.into, -0.003); m.scale.set(0.17 + 0.1 * (1 - k), 0.25 + 0.1 * (1 - k), 1); (m.material as THREE.MeshBasicMaterial).opacity = k * k * 0.9; } H.lay(this.h, this.at.clone().addScaledVector(this.into, -0.05 * (1 - k)), this.into, this.along, k, this.deep);
  }
  /** how far something lies on the other side of his body, m */ private across(h: 0 | 1, d: THREE.Vector3) { const y = this.hero.yaw, r = -d.x * Math.cos(y) + d.z * Math.sin(y); return h ? -r : r; }
  private look() {
    const H = this.hero, S = H.skin!, n = V(); let best = 0.0; for (const h of (H.tuck > 0.2 ? [0] : [0, 1]) as (0 | 1)[]) for (const a of ANGLES) for (const up of HIGH) {
      const s = this.shoulder(h), y = H.yaw + (h ? -1 : 1) * a * Math.PI / 180, dir = V().set(Math.sin(y), 0, Math.cos(y)), C = V().set(H.pos.x, s.y + up, H.pos.z), t = S.cut(C, C.clone().addScaledVector(dir, 0.85), n); if (t === null || S.turns(S.hit)) continue; if (n.dot(dir) < 0) n.negate(); if (Math.abs(n.y) > 0.12 || n.dot(dir) < 0.5) continue;
      const N = n.clone().setY(0).normalize(), p = C.addScaledVector(dir, t), F = V().set(Math.sin(H.yaw), 0, Math.cos(H.yaw)), d = UP.clone().addScaledVector(F.addScaledVector(N, -F.dot(N)), 0.55).normalize(), e = d.clone().cross(N).normalize(); if (!this.flat(p, N, d, e)) continue;
      const L = p.distanceTo(s); if (L < 0.27 || L > 0.53) continue; const w = 1 - Math.abs(L - 0.42) * 2.2 - Math.abs(a - 50) / 160 - Math.abs(up + 0.02); if (w > best) { best = w; this.h = h; this.top = false; this.at.copy(p); this.into.copy(N); this.along.copy(d); }
    }
    /* a counter, a table, the top of a low wall: the palm comes down on it, near the edge, where nothing lies */ for (const h of (H.tuck > 0.2 ? [0] : [0, 1]) as (0 | 1)[]) for (const a of [8, 26, -8, 44]) for (const far of [0.36, 0.44, 0.52]) {
      const s = this.shoulder(h), y = H.yaw + (h ? -1 : 1) * a * Math.PI / 180, f = V().set(Math.sin(H.yaw + (h ? 1 : -1) * 0.22), 0, Math.cos(H.yaw + (h ? 1 : -1) * 0.22)), x = s.x + (Math.sin(y) - 0) * (far - 0.06), z = s.z + Math.cos(y) * (far - 0.06), C = V().set(x, H.pos.y + 1.24, z), t = S.cut(C, V().set(x, H.pos.y + 0.72, z), n); if (t === null || S.turns(S.hit) || Math.abs(n.y) < 0.97) continue;
      const p = V().set(x, C.y - t, z), N = V().set(0, -1, 0), e = f.clone().cross(N).normalize(); if (!this.flat(p, N, f, e)) continue; const L = p.distanceTo(s); if (L > 0.62 || L < 0.3) continue; const w = 1.05 - Math.abs(L - 0.52) * 1.5 - Math.abs(a - 12) / 160; if (w > best) { best = w; this.h = h; this.top = true; this.at.copy(p); this.into.copy(N); this.along.copy(f); }
    }
    if (best <= 0) return false; this.sunk(this.along); this.laid = false; return true;
  }
  /** how deep the stone lies under each fingertip of a hand that points along D */ private sunk(D: THREE.Vector3) {
    const S = this.hero.skin!, e = D.clone().cross(this.into).normalize(), T = [[0.10, 0.03], [0.11, 0.01], [0.10, -0.012], [0.08, -0.034], [0.045, 0.08]], side = this.h ? 1 : -1; this.rough = false; this.deep = T.map(([u, v]) => { const q = this.at.clone().addScaledVector(D, u).addScaledVector(e, v * side), t = S.cut(q.clone().addScaledVector(this.into, -0.1), q.clone().addScaledVector(this.into, 0.05)); if (t === null || Math.abs(t - 0.1) > 0.014) this.rough = true; return t === null ? 0 : Math.max(-0.012, Math.min(0.012, t - 0.1)); });
  }
  /** its last turn is checked */ private laid = false; /** a rail or a gap under one of the fingers */ private rough = false;
  /** is there stone under the whole hand? If its rim hangs over an edge the hand moves in, twice at most */
  private flat(p: THREE.Vector3, N: THREE.Vector3, d: THREE.Vector3, e: THREE.Vector3) {
    const S = this.hero.skin!; for (let i = 0; i < 5; i++) { const go = V(); let bad = 0; for (const [u, v] of [[0.125, 0], [-0.07, 0], [0.02, 0.055], [0.02, -0.055], [0.1, 0.045], [0.1, -0.045]]) { const q = p.clone().addScaledVector(d, u).addScaledVector(e, v), t = S.cut(q.clone().addScaledVector(N, -0.12), q.clone().addScaledVector(N, 0.04)); if (t === null || Math.abs(t - 0.12) > 0.013) { bad++; go.addScaledVector(d, -Math.sign(u - 0.02)).addScaledVector(e, -Math.sign(v)); } } if (!bad) return true; if (bad > 4 || go.lengthSq() < 0.1) return false; p.addScaledVector(go.normalize(), 0.026); }
    return false;
  }
}
