import * as THREE from 'three';
import type { Game } from '../../game';
import { TONE, V, clamp, wrap, type Stage } from './stage';
/* The old signal radio, close to your eyes: a lit scale, a needle, one round knob. The right thumb turns it. Places on the scale: a dance band, a man who reads out names, and hers. */
export const PLACE = { band: 0.2, names: 0.4, her: 0.68 };
export class Radio {
  o = new THREE.Group(); v = 0.05; on = false; /** she is there tonight */ there = true; /** s the needle has stood on her place */ still = 0; turned = 0; private needle: THREE.Object3D; private knob: THREE.Object3D; private yaw = 0; private light = new THREE.PointLight(0xffc27a, 0.9, 2.4, 1.6);
  constructor(readonly g: Game, s: Stage, readonly at: THREE.Vector3, /** where its front looks */ readonly face: number) {
    const o = this.o; o.name = 'radio_close'; o.position.copy(at); o.rotation.y = face; const b = (w: number, h: number, d: number, x: number, y: number, z: number, c: number | THREE.Material) => { const m = s.mesh(new THREE.BoxGeometry(w, h, d), c, o); m.position.set(x, y, z); return m; }; b(0.4, 0.26, 0.2, 0, 0.13, 0, TONE.wood); b(0.43, 0.02, 0.23, 0, 0.268, 0, TONE.dark); b(0.17, 0.17, 0.008, -0.09, 0.14, 0.103, 0x8d7a55); for (let i = 0; i < 6; i++) b(0.15, 0.008, 0.006, -0.09, 0.08 + i * 0.024, 0.108, TONE.dark);
    b(0.17, 0.06, 0.006, 0.09, 0.19, 0.102, s.mat(0xffdf9e, { emissive: 0xffb54a, emissiveIntensity: 1.1 })); for (let i = 0; i <= 10; i++) b(0.0018, i % 5 ? 0.012 : 0.022, 0.002, 0.012 + i * 0.0156, 0.178, 0.106, TONE.dark); this.needle = b(0.003, 0.052, 0.003, 0, 0.19, 0.108, 0x2a1a12); const k = (this.knob = s.mesh(new THREE.CylinderGeometry(0.03, 0.033, 0.03, 24).rotateX(Math.PI / 2), TONE.dark, o)); k.position.set(0.09, 0.09, 0.118); const m = s.mesh(new THREE.BoxGeometry(0.004, 0.024, 0.004), 0xd8d2c0, k); m.position.set(0, 0.014, 0.015); this.light.position.set(0.09, 0.2, 0.35); o.add(this.light); this.light.visible = false; s.root.add(o); this.show();
  }
  private show() { this.needle.position.x = 0.012 + this.v * 0.156; this.knob.rotation.z = -this.v * 9; }
  /** your eyes go close to it */ begin() { const g = this.g; this.on = true; this.still = 0; this.light.visible = true; g.still = g.led = true; this.yaw = this.face + Math.PI; g.eye.yaw = this.yaw; g.eye.pitch = -0.56; }
  end() { this.on = false; for (const n of ['fire', 'fiddle']) this.g.sound.keep(n, 0); }
  /** how clear a place on the scale is, 0..1 */ clear(p: number) { return clamp(1 - (Math.abs(this.v - p) - 0.012) / 0.05, 0, 1); }
  get found() { return this.there && this.still > 0.9; }
  step(dt: number, talking = false) { if (!this.on) return; const g = this.g, d = wrap(g.eye.yaw - this.yaw); g.own = Math.min(1, g.own + dt / 0.5); g.eye.yaw = this.yaw; g.eye.pitch += (-0.56 - g.eye.pitch) * Math.min(1, dt * 6); g.eye.wantFov = 46; if (!talking && Math.abs(d) > 1e-5) { this.v = clamp(this.v - d * 0.16, 0, 1); this.turned += Math.abs(d); } if (this.there && !talking && Math.abs(this.v - PLACE.her) < 0.022) { this.v += (PLACE.her - this.v) * Math.min(1, dt * 3); this.still += dt; } else if (!talking) this.still = 0; this.show(); const her = this.there ? this.clear(PLACE.her) : 0, band = this.clear(PLACE.band), names = this.clear(PLACE.names); g.sound.keep('fire', 0.75 * (1 - Math.max(her, band * 0.8, names * 0.7)) + 0.06); g.sound.keep('fiddle', band * 0.5); this.reading = names; }
  /** how clearly the man with the names is heard */ reading = 0;
}
