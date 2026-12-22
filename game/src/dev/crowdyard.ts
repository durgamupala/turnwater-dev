import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { loadSky, applySky, aimSun, Meter, Look } from '../look';
import { url } from '../assets';
import { makeGround, groundAlbedo } from '../ground';
import { SunShadows } from '../world/shadows';
import { hollowSkin } from '../fight/fight';
import { Crowd, STRIDE, type CrowdClip, type CrowdKind } from '../fight/crowd';

// Dev only: the battle crowd (fight/crowd.ts) on a plain field, for looks and frame cost. Not linked from the game.
//   ?view=crowd&n=120&time=dusk            two lines of n/2 meet, seen over a front fighter's shoulder
//   ?view=crowd&row=<file>&kind=band&clip=Chop&t=0.14&d=8&turn=30     the full body, then detail levels 0, 1, 2, all d metres off
// window.__yard: { crowd, bench(frames) } ; bench = milliseconds of crowd.update() per frame
const BAND = ['david_d16i_lod0.glb', 'woman_jade_j21b_lod0.glb', 'elder_v51_lod0.glb', 'hollow/t_man2.glb', 'hollow/t_man3.glb', 'hollow/t_man5.glb'], HOLLOW = ['hollow/t_man2.glb', 'hollow/t_man3.glb', 'hollow/t_man5.glb'];

export async function makeCrowdYard(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search), num = (k: string, d: number) => Number(q.get(k) ?? d);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(num('fov', 54.4), innerWidth / innerHeight, 0.1, 2000), sky = await loadSky(renderer, url(''), q.get('time') ?? 'dusk', groundAlbedo('leafy_grass'));
  applySky(scene, sky); scene.add(await makeGround('leafy_grass', 160)); const meter = new Meter(); meter.target = num('luma', 0.36); meter.up = 1;
  const row = q.get('row'), phone = matchMedia('(pointer: coarse)').matches, shadows = row ? null : new SunShadows(scene, camera, sky, { far: 220, cascades: 3, size: phone ? 1024 : 2048 });
  const crowd = await Crowd.load(row ? [row] : [...new Set([...BAND, ...HOLLOW])], () => 0, 300); scene.add(crowd.group); let t = 0, first = true, reg = 9; const step: ((dt: number) => void)[] = [];

  if (row) {
    const kind = (q.get('kind') ?? 'band') as CrowdKind, clip = (q.get('clip') ?? 'Idle') as CrowdClip, d = num('d', 8), turn = THREE.MathUtils.degToRad(num('turn', 0)), gap = num('gap', 1.3), only = q.has('lod') ? num('lod', 0) : -1;
    const g = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(url('people/' + (row.includes('/') ? row : 'tribe/' + row))); g.scene.position.x = -1.5 * gap; g.scene.rotation.y = turn; g.scene.traverse((o) => { o.castShadow = o.receiveShadow = true; o.frustumCulled = false; });
    if (kind !== 'band') { const u = hollowSkin(g.scene, new THREE.Color(0.35, 0.55, 1), 0); u.uCut.value = 0; u.uGlow.value = Math.pow(2, -sky.ev); }
    if (only < 0) scene.add(g.scene);
    // a crowd each, so every body is held at its own level
    const levels = only < 0 ? [0, 1, 2] : [only]; for (const L of levels) { const c = L === levels[0] ? crowd : await Crowd.load([row], () => 0, 4); scene.add(c.group); c.near = L === 0 ? 1e9 : 0; c.far = L === 2 ? 0 : 1e9; c.shadowFar = 1e9;
      const id = c.add(row, kind); step.push((dt) => { c.set(id, only < 0 ? (L - 0.5) * gap : 0, 0, turn, clip, num('t', 0)); c.fx(id, { ice: num('ice', 0), cut: num('cut', 0), heat: num('heat', 0), flash: num('flash', 0) }); c.update(camera, dt, sky.ev); }); }
    camera.position.set(0, num('eye', 1.6), d); camera.lookAt(0, num('at', 0.95), 0); aimSun(sky, new THREE.Vector3(), 4); scene.add(sky.sun, sky.sun.target);
  } else {
    // two lines meet and trade blows: enough movement to see feet, shadows, levels of detail and the look of a mass
    const n = num('n', 120), side = n / 2, wide = num('wide', 15), men = Array.from({ length: n }, (_, i) => { const ours = i < side, k = ours ? i : i - side, rank = Math.floor(k / wide), col = k % wide, r = (s: number) => { const v = Math.sin(i * 12.9 + s * 78.2) * 43758.5; return v - Math.floor(v); };
      const kind: CrowdKind = ours ? (k % 7 === 3 ? 'echo' : 'band') : k === side - 1 ? 'champion' : 'hollow', file = kind === 'echo' ? BAND[0] : ours ? BAND[k % BAND.length] : HOLLOW[k % 3];
      return { id: crowd.add(file, kind), ours, x: (col - (wide - 1) / 2) * 1.25 + (r(1) - 0.5) * 0.7, z0: (ours ? 1 : -1) * (12 + rank * 1.6 + r(2) * 0.8), stop: (ours ? 1 : -1) * (0.75 + rank * 1.55 + r(3) * 0.5), seed: r(4) * 3, turn: (r(5) - 0.5) * 0.35 }; });
    step.push((dt) => { for (const m of men) { const go = Math.max(0, t - 1 - m.seed * 0.15) * STRIDE.Run, z = m.ours ? Math.max(m.stop, m.z0 - go) : Math.min(m.stop, m.z0 + go), moving = go > 0 && z !== m.stop, front = Math.abs(m.stop) < 1.4, beat = (t + m.seed * 2) % 2.2;
        const clip: CrowdClip = t < 1 + m.seed * 0.15 ? 'Idle' : moving ? 'Run' : front && beat < 0.6 ? 'Chop' : front && beat > 1.3 && beat < 1.7 ? 'HitReact' : 'Idle', time = clip === 'Chop' ? beat : clip === 'HitReact' ? beat - 1.3 : t + m.seed;
        crowd.set(m.id, m.x, z, (m.ours ? Math.PI : 0) + m.turn, clip, time); crowd.fx(m.id, { heat: !m.ours && clip === 'Idle' && front ? Math.max(0, beat - 1.7) * 2 : 0, flash: clip === 'HitReact' && beat < 1.42 ? 1 : 0 }); }
      crowd.update(camera, dt, sky.ev); });
    camera.position.set(num('x', 0.55), num('eye', 2.1), num('z', 9)); camera.rotation.set(num('pitch', -0.08), num('yaw', 0), 0, 'YXZ');
  }
  const update = (dt: number) => { t += dt; camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); for (const s of step) s(dt); if (shadows) { if ((reg += dt) > 1) { reg = 0; shadows.register(scene); } camera.updateMatrixWorld(); shadows.update(); } meter.update(renderer, look, scene, camera, sky.ev, dt, first); first = false; };
  const bench = (frames = 300) => { const t0 = performance.now(); for (let i = 0; i < frames; i++) { t += 1 / 60; for (const s of step) s(1 / 60); } return (performance.now() - t0) / frames; };
  (window as any).__yard = { crowd, bench, renderer, scene, camera, at: (s: number) => { t = s - 1 / 60; } }; (window as any).__viewReady = 'crowd'; return { scene, camera, update };
}
