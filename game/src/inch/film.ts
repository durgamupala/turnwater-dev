import * as THREE from 'three';
import { AIR, Cine, GRADE, installAir, paintSky, skyDome, calmShadows } from '../next/cine';
import { FINISH, LENS } from '../foot/filmlook';
import { hills } from '../foot/grass';
import { weigh } from '../foot/weigh';
import { around } from './air';
import { OUTDOORS, toSun, type Outdoors } from './places/light';
import { ROOM_LIGHT, type Kitchen } from './places/kitchen';
import type { SceneId } from './scenes';
/* Sun, sky, air and the last film grade of every scene, once for all: what lies out of doors comes from places/light.ts, a room has its own quieter light. */
const C = (r: number, g: number, b: number) => new THREE.Color(r, g, b);
/** a night in the air: S4 */
const dusk: Outdoors = { ...OUTDOORS.S5!, dir: toSun(158, 40), sun: { color: C(0.62, 0.72, 1), power: 0.7 }, env: 0.5, eye: 1.05,
  sky: { zenith: C(0.018, 0.028, 0.06), mid: C(0.04, 0.055, 0.10), low: C(0.10, 0.11, 0.15), glow: C(0.16, 0.15, 0.17), disc: C(0, 0, 0), cloudLit: C(0.10, 0.12, 0.17), cloudDark: C(0.03, 0.035, 0.055), ground: C(0.012, 0.013, 0.018), cover: 0.45, seed: 3.1, scale: 1 }, air: { cool: C(0.07, 0.085, 0.13), warm: C(0.09, 0.09, 0.11), haze: 0.0009, from: 0 }, hills: null };
/** in a room: light from all round, the sun through the window */
const ROOM: Partial<Record<SceneId, { all: number; sun: number; dir: [number, number, number]; env: number }>> = { S1: { all: 0.75, sun: 3.2, dir: [-0.2, 0.55, 1], env: 0.62 }, S4: { all: 0.3, sun: 0.7, dir: [0.3, 0.6, -0.9], env: 0.6 } };
export class Film {
  readonly cine: Cine; readonly gl: THREE.WebGLRenderer; readonly canvas: HTMLCanvasElement; readonly all = new THREE.HemisphereLight(0xe6ebf0, 0x8f8578, 0); readonly sun = new THREE.DirectionalLight(0xffffff, 1);
  private dome = skyDome(); private skies = new Map<Outdoors, ReturnType<typeof paintSky>>(); private hill: THREE.Object3D | null = null; /** where the sun stands; a cellar may turn it */ readonly dir = new THREE.Vector3(0, 1, 0); private wide = 26;
  constructor(private scene: THREE.Scene, dpr?: number, /** after a crash */ light = false) {
    calmShadows(); installAir(); this.cine = new Cine(Math.min(dpr ?? 1.6, devicePixelRatio || 1, 1.6)); this.cine.clean(dpr ? Math.min(dpr, devicePixelRatio || 1) : undefined); this.cine.touch.set(0.9, 0.5); this.gl = this.cine.renderer; this.canvas = this.gl.domElement; document.getElementById('c')?.remove(); this.canvas.id = 'c';
    const s = this.sun; s.castShadow = true; s.shadow.bias = -0.0003; s.shadow.normalBias = 0.03; s.shadow.mapSize.setScalar(light ? 1024 : 1792); scene.fog = new THREE.FogExp2(0xffffff, 0.001); scene.add(this.all, s, s.target, this.dome.o);
  }
  /** the light of this scene; `doors` = its rooms are real and bring their own lamps */
  set(id: SceneId, real?: Partial<Kitchen>) {
    const day = OUTDOORS[id] ?? dusk, room = ROOM[id], sun = this.sun; for (const [d, q] of this.skies) if (d !== day) { /* one sky at a time: each is 17 MB */ this.skies.delete(d); q.free(); } let s = this.skies.get(day); if (!s) this.skies.set(day, s = paintSky(this.gl, { sun: day.dir, ...day.sky })); this.dome.set(s.back); this.dir.copy(day.dir); this.cine.sun.copy(day.dir);
    AIR.uAirSun.value.copy(day.dir); AIR.uAirCool.value.copy(day.air.cool); AIR.uAirWarm.value.copy(day.air.warm); AIR.uAirD.value.set(day.air.haze, 0.02, 0, 9); AIR.uAirFrom.value = day.air.from;
    if (this.hill) { this.hill.removeFromParent(); this.hill = null; } if (day.hills && !real?.view) this.scene.add(this.hill = hills(day.hills[0], day.hills[1], new THREE.Vector3(34, 0, 0), this.gl));
    if (room) { this.scene.environment = around(this.gl, id === 'S4' ? 'dusk' : 'in'); this.scene.environmentIntensity = room.env; this.all.intensity = room.all; sun.color.copy(day.sun.color); sun.intensity = room.sun; this.dir.set(...room.dir).normalize(); this.wide = 9;
      /* the finished kitchen knows its own light */ if (real?.probe) { const R = ROOM_LIGHT[id === 'S4' ? 'S4' : 'S1']; this.scene.environment = real.probe; /* the bright window alone would leave whoever turns his back to it black: walls and floor give light back */ this.scene.environmentIntensity = R.bake * (id === 'S4' ? 0.13 : 0.36); this.all.color.set(id === 'S4' ? 0xffd9b0 : 0xf3e6d4); this.all.groundColor.set(0xa58a6c); this.all.intensity = id === 'S4' ? 2.6 : 3.8; sun.color.set(R.sunColour || 0xffffff); sun.intensity = R.sun; this.dir.set(R.dir[0], R.dir[1], R.dir[2]).normalize(); this.wide = 4; } } else { this.scene.environment = s.env; this.scene.environmentIntensity = day.env; /* sunlit walls and ground give light back into the shade, else a face turned from the sun goes black */ /* measured with white cards on the road (lab/inch_moves/cards.cjs): what looks up gets as much as the baked stones beside it, what looks down a quarter of that. With more, and as much from below as from the side, people glowed evenly like projections */ this.all.color.set(0xe6ebf0); this.all.groundColor.set(0x8f8578); this.all.intensity = 1.45; sun.color.copy(day.sun.color); sun.intensity = day.sun.power; this.wide = 26; }
    const k = sun.shadow.camera; k.left = k.bottom = -this.wide; k.right = k.top = this.wide; k.near = 1; k.far = 190; k.updateProjectionMatrix(); sun.castShadow = sun.intensity > 0.6; this.cine.grade = GRADE({ ...FINISH, exposure: day.eye, /* by lamplight the eye takes most of the orange away by itself */ ...(id === 'S4' && real?.probe ? { gain: C(0.86, 1.02, 1.42), sat: 0.94, exposure: 0.92 } : {}) }); this.cine.far.set(...LENS[room ? 'in' : 'out']);
  }
  /** a camera that belongs to nobody can be drawn too (the checks) */
  draw(cam: THREE.PerspectiveCamera, at: THREE.Vector3) {
    weigh(cam.position); this.dome.o.position.copy(cam.position); const f = cam.getWorldDirection(new THREE.Vector3()).setY(0).normalize(), t = this.sun.target.position.copy(at).addScaledVector(f, this.wide > 20 ? 14 : 0).setY(at.y);
    /* the shadow's own grid stands still while you walk, or every edge would crawl */ const step = this.wide * 2 / this.sun.shadow.mapSize.x, z = this.dir, x = new THREE.Vector3(0, 1, 0).cross(z).normalize(), y = z.clone().cross(x), a = Math.round(t.dot(x) / step) * step, b = Math.round(t.dot(y) / step) * step, c = t.dot(z); t.set(0, 0, 0).addScaledVector(x, a).addScaledVector(y, b).addScaledVector(z, c); this.sun.position.copy(t).addScaledVector(z, 90); this.sun.target.updateMatrixWorld(); this.cine.render(this.scene, cam);
  }
  fit() { this.cine.fit(); }
}
