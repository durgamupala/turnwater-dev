// Per-scene sound: which beds play and how loud, footsteps by surface, positional loops, the score's timing.
// Views call <scene>Sound(...) once and .update(...) every frame (real dt, so pause/hold logic stays in audio.ts).
import * as THREE from 'three';
import { audio } from './audio';

/** footsteps from distance walked: a step every stride metres (longer when running), surface chosen by the scene */
class Steps {
  private acc = 0; private last = new THREE.Vector3(); private has = false;
  update(pos: THREE.Vector3, dt: number, surface: string, gain = 0.55) {
    if (!this.has) { this.last.copy(pos); this.has = true; return; }
    const d = Math.hypot(pos.x - this.last.x, pos.z - this.last.z); this.last.copy(pos);
    if (d > 3 || dt <= 0) return;                      // teleports / paused frames make no steps
    const speed = d / dt, stride = speed > 2.6 ? 1.05 : 0.72;
    if (speed < 0.3) { this.acc = Math.min(this.acc, stride * 0.6); return; }   // stopping: the next step comes soon after starting
    this.acc += d; if (this.acc < stride) return; this.acc = 0;
    if (surface === 'wade') { void audio.sfx('splash', { gain: gain * 0.35, rate: 1.1 + Math.random() * 0.3, vary: true }); return; }
    void audio.sfx('fs_' + surface, { gain: gain * (speed > 2.6 ? 1.15 : 1) });
  }
}
const listen = (cam: THREE.Camera) => { const p = cam.position; const e = new THREE.Euler().setFromQuaternion(cam.quaternion, 'YXZ'); Object.assign(audio.listener, { x: p.x, y: p.y, z: p.z, yaw: e.y }); };
const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** era I valley: day/night beds by the clock (or the storm), river by distance to water, camp fire, score now and then */
export function valleySound(o: { storm: boolean; night: boolean; waterAt: (x: number, z: number) => number; fire: THREE.Vector2; woods: (x: number, z: number) => number }) {
  const steps = new Steps(); let riverT = 0, riverD = 999, t = 0, held = false, echo = false;
  audio.preload(o.storm ? ['amb/storm', 'sfx/thunder_close', 'sfx/lightning_crack', 'sfx/power_hold', 'sfx/power_release', 'sfx/power_hold_loop'] : ['amb/valley_day', 'amb/river', 'sfx/power_hold', ...[1, 2, 3, 4, 5, 6].flatMap((i) => [`sfx/fs_grass_${i}`, `sfx/fs_dirt_${i}`])]);
  if (o.storm) void audio.music('theme', 0.32, 6);   // ch4: the theme under the storm, low
  let nextScore = o.storm ? 1e9 : 25, scoreOff = 1e9;
  return {
    update(dt: number, cam: THREE.Camera, pos: THREE.Vector3, hour: number | null, holding: boolean, echoOn: boolean) {
      t += dt; listen(cam);
      if (holding !== held) { held = holding; audio.hold(holding); }
      if (echoOn !== echo) { echo = echoOn; void audio.sfx('power_echo', { bus: 'power', gain: 0.5, rate: echoOn ? 1 : 1.25 }); }
      if (o.storm) audio.bed('storm', 0.9);
      else {
        const day = hour === null ? (o.night ? 0 : 1) : smooth(4.8, 6.6, hour) * (1 - smooth(18.8, 20.6, hour));
        audio.bed('valley_day', 0.85 * day + 0.0001); audio.bed('valley_night', 0.8 * (1 - day) + 0.0001);
      }
      // river: nearest wet ground on rings round the player (sampled 2x a second)
      if ((riverT -= dt) <= 0) { riverT = 0.5; riverD = 999;
        for (const r of [0, 6, 14, 28, 50, 80]) { for (let k = 0; k < (r ? 10 : 1); k++) { const a = (k / 10) * Math.PI * 2; if (o.waterAt(pos.x + Math.cos(a) * r, pos.z + Math.sin(a) * r) > 0.05) { riverD = r; break; } } if (riverD < 999) break; } }
      audio.bed('river', riverD > 90 ? 0 : 0.9 * Math.pow(1 - riverD / 90, 1.6) + (o.storm ? 0 : 0.0001), 1.2);
      const df = Math.hypot(pos.x - o.fire.x, pos.z - o.fire.y);
      audio.bed('campfire', df > 60 ? 0 : 1.9 * Math.min(1, 5 / Math.max(5, df)) ** 1.2, 0.8);
      // footsteps: in water you wade; at camp and under trees, bare earth; the storm soaks it all; else meadow grass
      const wet = o.waterAt(pos.x, pos.z); const camp = df < 16;
      steps.update(pos, dt, wet > 0.08 ? 'wade' : o.storm || camp || o.woods(pos.x, pos.z) > 0.5 ? 'dirt' : 'grass');
      // the score: the valley piece once, 25 s in, then rests ~2.5 min between plays (open-world pacing, not wall-to-wall)
      if (t > nextScore) { void audio.music('valley', 0.5, 8); nextScore = 1e9; scoreOff = t + 118; }
      if (t > scoreOff) { void audio.music(null, 0, 10); scoreOff = 1e9; nextScore = t + 150; }
    },
  };
}

/** Highward: high wind + city hum, gusts, the sky-tram's rumble by distance, metal decks and the glass bridge */
export function highwardSound(o: { tram: () => THREE.Object3D | null; onBridge: (pos: THREE.Vector3) => boolean }) {
  const steps = new Steps(); let gust = 8, held = false;
  audio.preload(['amb/highward_wind', 'amb/highward_city', 'sfx/unmake', 'sfx/power_hold', 'sfx/power_release', ...[1, 2, 3, 4, 5, 6].flatMap((i) => [`sfx/fs_metal_${i}`, `sfx/fs_glass_${i}`])]);
  void audio.music('theme', 0.55, 4);
  const tp = new THREE.Vector3();
  return {
    update(dt: number, cam: THREE.Camera, pos: THREE.Vector3, holding: boolean) {
      listen(cam);
      if (holding !== held) { held = holding; audio.hold(holding); }
      audio.bed('highward_wind', 0.75); audio.bed('highward_city', 0.6);
      if ((gust -= dt) <= 0) { gust = 10 + Math.random() * 16; if (!holding) void audio.sfx('gust', { gain: 0.35 + Math.random() * 0.25, pan: Math.random() * 1.4 - 0.7, vary: true }); }
      const tr = o.tram(); if (tr) { tr.getWorldPosition(tp); const d = tp.distanceTo(pos); audio.bed('tram_loop', d > 260 ? 0 : 1.1 * Math.min(1, 25 / Math.max(25, d)), 0.5); }
      steps.update(pos, dt, o.onBridge(pos) ? 'glass' : 'metal', 0.5);
    },
  };
}
