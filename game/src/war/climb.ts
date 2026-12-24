import * as THREE from 'three';
import { SQUARE, STAIR, type Climb } from './climb_rules';
import type { Clip } from '../next/crowd';
import type { Place, Spec } from './place';
import type { Fight, Man } from './rules';
import { crew, Way, type Route, type Tex } from './way';
/* THE WAY UP THE CLOCK TOWER, drawn: four pictures over the square, one through the open door from the very same spot, four on the stairs behind the great clock, one from the roof (lab/warmap/place/tower_way.sh). Metres from the first gun's eye on the square, as everywhere in fight.ts. */
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
/** Blender's place for the first eye */ const OX = -140, OY = 405, OZ = 16.2, GROUND = 10.72 - OZ; /** the inside of the tower: its door, on the same map */ const DX = -144.164, DY = 437.1;
const out = (x: number, y: number, z: number, yaw: number, pitch: number, n: string): Spec => ({ yaw, pitch, fov: 62, eye: [x - OX, z - OZ, OY - y], plate: 'c_' + n, depth: `c_${n}_z`, clouds: 0, fire: 'sd'.includes(n[0]) ? .5 : 1.6 });
const inn = (y: number, z: number, pitch: number, n: string) => out(DX, DY + y, z + 10.72, 0, pitch, n);
export const ROOF = out(-144.164, 436.55, 31.07, 165, -5, 'top');
export const CLIMB: Spec[] = [out(-141.5, 417, 12.6, 5, 7, 't0'), out(-142.7, 424, 12.55, 7, 8, 't1'), out(-143.7, 430.6, 12.5, 4, 6, 't2'), out(-144.1, 434.2, 12.95, 1, 2, 't3'), out(-144.1, 434.2, 12.95, 1, 2, 'd0'), inn(.2, 1.75, 22, 's0'), inn(2.4, 2.85, 20, 's1'), inn(4.5, 6.2, 5, 's2'), inn(5.9, 7.6, -7, 's3'), ROOF];
const AT = [0, 7.1, 13.77, SQUARE], ATS = [0, 1.1, 2.6, 4.3, STAIR], A = V(...CLIMB[0].eye!), B = V(...CLIMB[3].eye!), DIR = V(B.x - A.x, 0, B.z - A.z).normalize(), SIDE = V(-DIR.z, 0, DIR.x), IN = V(0, 0, -1), step = (y: number) => Math.max(0, Math.min(1, (y - 1.4) / 5.4)) * 6;
/** night over the square; on the stairs oil lamps below and the moon through the clock behind them */ let moon: THREE.DirectionalLight, lamp: THREE.DirectionalLight, sky: THREE.HemisphereLight;
const ROUTE: Route = { pics: CLIMB, flat: true, behind: true, light: (g) => { moon = new THREE.DirectionalLight(0x9db8ff, 1.5); moon.position.set(-30, 30, 10); lamp = new THREE.DirectionalLight(0xffa552, 1.6); lamp.position.set(12, 14, 30); sky = new THREE.HemisphereLight(0x5570a8, 0x4a3520, 1.1); g.add(moon, lamp, sky); } };
export class Stairs extends Way {
  static async open(pl: Place, tex: Tex[]) { return new Stairs(pl, tex, { x0: 0, y0: 0, d: 1, nx: 1, z: [0] }, await crew(), ROUTE); }
  /** how dark it is while you go out by the last door, 0..1 */ dark = 0; private roof = false;
  override begin() { this.pl.move(CLIMB[0], this.tex[0]); this.crowd.group.visible = true; }
  override point(s: number, x: number, inside = false) { return inside ? V(DX - OX + x, GROUND + step(s), OY - DY - s) : A.clone().addScaledVector(DIR, s).addScaledVector(SIDE, x).setY(GROUND); }
  override chest(m: Man) { return this.point(m.s, m.x, m.id > 3).add(V(0, 1.25, 0)); }
  override step(f0: Fight, dt: number, h: number) { const f = f0 as Climb; if (!f.road) return; this.T += dt; this.last = h; const inside = f.inside, s = f.gone, pl = this.pl, go = f.road.go, u0 = f.road.u, L = THREE.MathUtils.lerp;
    this.dark = Math.max(0, (u0 - 1.77) / .16); if (inside) { moon.intensity = 1.5; moon.position.set(0, 8, -30); lamp.intensity = 3.2; sky.intensity = .7; }
    if (go) { const at = inside ? ATS : AT, o = inside ? 4 : 0; let i = 0; while (i < at.length - 2 && at[i + 1] <= s) i++; const u = Math.min(1, (s - at[i]) / (at[i + 1] - at[i])), a = CLIMB[o + i], b = CLIMB[o + i + 1], k = u * u * (3 - 2 * u), bob = Math.sin(this.T * 10.5), on = inside ? 1 : Math.min(1, s / 2), p = V(...a.eye!).lerp(V(...b.eye!), u); p.y += Math.abs(bob) * (inside ? .10 - Math.min(1, s) * .03 : .10) * on; p.x += Math.sin(this.T * 5.25) * .05 * on;
      pl.look(p, L(a.yaw, b.yaw, k), L(a.pitch, b.pitch, k), Math.sin(this.T * 5.25) * .008 * on); pl.plate.visible = false; this.mesh.forEach((m, j) => { const w = j - o; m.visible = w === i || w === i + 1; const q = (m.material as THREE.ShaderMaterial).uniforms; q.uBack.value = w === i ? .00035 : 0; q.uIn.value = w === i ? 0 : 1; }); }
    f.foes.forEach((m, i) => { const id = this.ids[i], theirs = m.id > 3; if (!m.t || theirs !== inside || m.s - s < (inside ? 1.4 : 3)) return void this.crowd.set(id, 0, -900, 0, 0, 'Stand', 0); const up = Math.min(1, m.t / .35), p = this.point(m.s, m.x, inside); let clip: Clip = up < 1 ? 'Jog' : 'Aim', t = m.t; if (m.gone) { clip = i % 2 ? 'Blown' : 'DieBack'; t = Math.min(m.gone, .94); } else if (m.fired) { clip = 'Duck'; /* your men behind you see to him */ if (inside && s > m.s - 3.4) { m.gone = .001; } } const d = inside ? IN : DIR; /* they step out of the dark at the side */ p.addScaledVector(inside ? V(1, 0, 0) : SIDE, (1 - up) * Math.sign(m.x || 1) * (inside ? .7 : 1.6)); /* up on the landing he goes over the rail, out of your way */ if (inside && m.gone) { const z = m.gone; p.x += (m.x > .3 ? 1 : -1) * z * 3.4; p.y -= Math.max(0, z - .35) ** 2 * 7; if (z > 1.3) p.y = -900; } this.crowd.set(id, p.x, p.y, p.z, Math.atan2(-d.x, -d.z), clip, t); });
    this.ours.forEach((id, i) => { if (inside || i > 2) return void this.crowd.set(id, 0, -900, 0, 0, 'Stand', 0); const x = [-1.9, 2.2, -2.9][i], q = Math.min(s + 8.2 - i * 1.3 - (go ? 0 : 1), SQUARE + 1 - i), p = this.point(q, x * Math.min(1, .35 + (SQUARE + 2 - q) / 9)); this.crowd.set(id, p.x, p.y, p.z, Math.atan2(DIR.x, DIR.z), go ? 'Jog' : 'Aim', this.T * (go ? 1.25 : .3) + i * .31); });
    this.crowd.update(pl.cam, dt, h * 2); }
  /** up here you are alone with the gun */ override hold() { /* nobody to move */ } override fell() { /* nobody to fall */ }
  override end() { if (this.roof) return; this.roof = true; this.mesh.forEach((m) => { m.visible = false; }); this.hide(); this.crowd.group.visible = false; this.dark = 0; this.pl.move(ROOF, this.tex[9]); this.pl.plate.visible = true; this.tex.slice(0, 9).forEach((t) => { t.a.dispose(); t.d.dispose(); }); }
}
