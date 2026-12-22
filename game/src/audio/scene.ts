// Per-scene sound: which beds play and how loud, footsteps by surface, positional loops, the score's timing.
// Views call <scene>Sound(...) once and .update(...) every frame (real dt, so pause/hold logic stays in audio.ts).
import * as THREE from 'three';
import { audio } from './audio';
import { CAMP } from '../world/camp';

// where the camp's animals graze (same layout as world/camp.ts: angle, distance from the camp)
const at = (a: number, d: number) => new THREE.Vector2(CAMP.x + Math.cos(a) * d, CAMP.z + Math.sin(a) * d);
const HERDS = [
  { kind: 'goat', c: at(-1.2, 36), every: [7, 16], gain: 0.55 },
  { kind: 'horse', c: at(2.6, 78), every: [16, 32], gain: 0.7 },
  { kind: 'ox', c: at(3.3, 103), every: [14, 28], gain: 0.8 },
];
// each chapter's own cue; free roam gets the valley piece
// mix: music files -18 LUFS, beds -24 LUFS (tools/audio/fix_sound.py); cue gains keep the score ~4-6 LU above the beds
const CUE: Record<string, { id: string; gain: number; at: number; rest: number }> = {
  '1': { id: 'root', gain: 0.55, at: 6, rest: 120 }, '2': { id: 'lesson', gain: 0.5, at: 4, rest: 90 },
  '4': { id: 'spark', gain: 0.5, at: 1, rest: 0 }, 'f1': { id: 'spark', gain: 0.5, at: 1, rest: 0 }, '7': { id: 'spark', gain: 0.5, at: 1, rest: 0 }, '8': { id: 'lesson', gain: 0.45, at: 6, rest: 0 }, '3': { id: 'valley', gain: 0.55, at: 2, rest: 0 }, '': { id: 'valley', gain: 0.5, at: 25, rest: 150 },
};
// footstep level by surface (files normalised per family; metal decks were ~8 LU under the Highward beds)
const STEP_GAIN: Record<string, number> = { metal: 1.7, glass: 1 };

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
    void audio.sfx('fs_' + surface, { gain: gain * (STEP_GAIN[surface] ?? 1) * (speed > 2.6 ? 1.15 : 1) });
  }
}
const listen = (cam: THREE.Camera) => { const p = cam.position; const e = new THREE.Euler().setFromQuaternion(cam.quaternion, 'YXZ'); Object.assign(audio.listener, { x: p.x, y: p.y, z: p.z, yaw: e.y }); };
const smooth = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** era I valley: day/night beds by the clock (or the storm), river by distance to water, camp fire, score now and then */
export function valleySound(o: { ch?: string; storm: boolean; night: boolean; waterAt: (x: number, z: number) => number; fire: THREE.Vector2; fireLevel?: () => number; woods: (x: number, z: number) => number }) {
  const steps = new Steps(); let riverT = 0, riverD = 999, t = 0, held = false, echo = false;
  audio.preload(o.storm ? ['amb/storm', 'sfx/thunder_close', 'sfx/thunder_far', 'sfx/gust', 'sfx/lightning_crack', 'sfx/power_hold', 'sfx/power_release', 'sfx/power_hold_loop'] : ['amb/valley_day', 'amb/river', 'sfx/power_hold', ...[1, 2, 3, 4, 5, 6].flatMap((i) => [`sfx/fs_grass_${i}`, `sfx/fs_dirt_${i}`])]);
  const cue = CUE[o.ch ?? ''] ?? CUE['']; audio.preload(['music/' + cue.id, 'amb/herd', ...HERDS.map((h) => `sfx/${h.kind}_1`)]);
  let nextScore = cue.at, scoreOff = 1e9; const calls = HERDS.map((h) => h.every[0] * Math.random());
  let voiceT = 4;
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
      audio.bed('river', riverD > 90 ? 0 : 0.75 * Math.pow(1 - riverD / 90, 1.6) + (o.storm ? 0 : 0.0001), 1.2);
      const df = Math.hypot(pos.x - o.fire.x, pos.z - o.fire.y);
      audio.bed('campfire', df > 60 ? 0 : 1.35 * Math.min(1, 5 / Math.max(5, df)) ** 1.2 * (o.fireLevel ? o.fireLevel() : 1), 0.8);   // only while the pit burns (world/campfire.ts)
      // footsteps: in water you wade; at camp and under trees, bare earth; the storm soaks it all; else meadow grass
      const wet = o.waterAt(pos.x, pos.z); const camp = df < 16;
      steps.update(pos, dt, wet > 0.08 ? 'wade' : o.storm || camp || o.woods(pos.x, pos.z) > 0.5 ? 'dirt' : 'grass');
      // the score: the valley piece once, 25 s in, then rests ~2.5 min between plays (open-world pacing, not wall-to-wall)
      // the score: the chapter's cue (the storm's plays throughout); others play once, then rest (open-world pacing)
      if (t > nextScore) { void audio.music(cue.id, cue.gain, 6); nextScore = 1e9; scoreOff = cue.rest ? t + 110 : 1e9; }
      if (t > scoreOff) { void audio.music(null, 0, 10); scoreOff = 1e9; nextScore = t + cue.rest; }
      // the herds: a grazing bed by distance to the nearest group, and calls from each group now and then (none in the storm)
      let near = 1e9; HERDS.forEach((h, i) => { const d = Math.hypot(pos.x - h.c.x, pos.z - h.c.y); near = Math.min(near, d);
        if (!o.storm && (calls[i] -= dt) <= 0) { calls[i] = h.every[0] + Math.random() * (h.every[1] - h.every[0]);
          if (d < 260 && !holding) audio.at(h.kind, h.c.x + (Math.random() - 0.5) * 8, pos.y, h.c.y + (Math.random() - 0.5) * 8, { gain: h.gain, ref: 14, delay: true }); } });
      audio.bed('herd', o.storm || near > 200 ? 0 : 0.6 * Math.min(1, 30 / Math.max(30, near)), 1.5);
      // the band's voices, once the tribe stands in the camp (window.__tribe set by the people code): murmur + calls, no real words
      const tribe = !!(window as any).__tribe && !o.storm;
      audio.bed('tribe_murmur', tribe && df < 90 ? 0.9 * Math.min(1, 10 / Math.max(10, df)) ** 0.9 : 0, 1.2);
      if (tribe && df < 120 && (voiceT -= dt) <= 0 && !holding) { voiceT = 6 + Math.random() * 12; const r = Math.random();
        audio.at(r < 0.4 ? 'call_man' : r < 0.75 ? 'call_woman' : 'laugh', o.fire.x + (Math.random() - 0.5) * 16, pos.y, o.fire.y + (Math.random() - 0.5) * 16, { gain: 0.6, ref: 10, delay: true }); }
    },
  };
}

/** Highward: high wind + city hum, gusts, the sky-tram's rumble by distance, metal decks and the glass bridge */
export function highwardSound(o: { tram: () => THREE.Object3D | null; onBridge: (pos: THREE.Vector3) => boolean }) {
  const steps = new Steps(); let gust = 8, held = false;
  audio.preload(['amb/highward_wind', 'amb/highward_city', 'sfx/unmake', 'sfx/power_hold', 'sfx/power_release', ...[1, 2, 3, 4, 5, 6].flatMap((i) => [`sfx/fs_metal_${i}`, `sfx/fs_glass_${i}`])]);
  void audio.music('theme', 0.8, 4);
  const tp = new THREE.Vector3();
  return {
    update(dt: number, cam: THREE.Camera, pos: THREE.Vector3, holding: boolean) {
      listen(cam);
      if (holding !== held) { held = holding; audio.hold(holding); }
      audio.bed('highward_wind', 0.75); audio.bed('highward_city', 0.6);
      if ((gust -= dt) <= 0) { gust = 10 + Math.random() * 16; if (!holding) void audio.sfx('gust', { gain: 0.35 + Math.random() * 0.25, pan: Math.random() * 1.4 - 0.7, vary: true }); }
      const tr = o.tram(); if (tr) { tr.getWorldPosition(tp); const d = tp.distanceTo(pos); audio.bed('tram_loop', d > 260 ? 0 : 1.3 * Math.min(1, 25 / Math.max(25, d)), 0.5); }
      steps.update(pos, dt, o.onBridge(pos) ? 'glass' : 'metal', 0.5);
    },
  };
}
