import * as THREE from 'three';
import type { Camp } from '../world/camp';
import type { Terrain } from '../world/terrain';
import { FilmImpostor } from '../world/litimpostor';
import type { Sky } from '../look';
// Lab harness (?film=...): the camp's four goats walk in file at a place set by window.__herd(x, z, yaw, t); drawn as the
// shipped mesh (film without "goat") or as film impostors (?film=goat). &herd=N adds more (film only).
const SPEED = 0.958, LOOP = 0.95;   // stance speed measured on the rig: feet do not slide
export async function filmLab(scene: THREE.Scene, camp: Camp, terrain: Terrain, sky: Sky, q: URLSearchParams) {
  const goats = camp.models.filter((m) => m.id === 'wild_goat'); const film = /goat/.test(q.get('film') ?? ''); const N = film ? Number(q.get('herd') ?? 4) : 4;
  const S = { x: 288.6, z: -469.8, yaw: 0, t: 0.3 }; let imp: FilmImpostor | null = null;
  if (film) { imp = await FilmImpostor.load(q.get('fgoat') ?? 'goat_walk', N, { blend: q.get('fblend') === '1', exactDepth: q.get('fdepth') !== '0' }); scene.add(imp.mesh); for (const g of goats) g.root.visible = false; }
  const mix = goats.map((g) => { const mx = new THREE.AnimationMixer(g.root); const c = g.gltf.animations.find((a) => a.name === 'walk')!; mx.clipAction(c).play(); return { mx, d: c.duration }; });
  camp.mixers.length = 0;
  const slot = (i: number) => ({ along: -(i % 4) * 2.3 - (i % 3) * 0.35, side: ((i * 0.618) % 1 - 0.5) * 1.6 + Math.floor(i / 4) * 2.4, ph: (i * 0.37) % 1, dy: ((i * 0.77) % 1 - 0.5) * 0.24 });
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), U = new THREE.Vector3(0, 1, 0);
  (window as any).__herd = (x: number, z: number, yaw: number, t: number) => Object.assign(S, { x, z, yaw, t });
  (window as any).__film = imp;
  // &crowd=N: a host of the band's man, 12 a rank, marching down a line set by window.__crowd(x, z, yaw, t)
  const nc = Number(q.get('crowd') ?? 0), CR = { x: 280, z: -480, yaw: 0, t: 0 }; let men: FilmImpostor | null = null;
  if (nc) { men = await FilmImpostor.load('man_walk', nc, { shadow: q.get('cshadow') !== '0', steps: 8 }); scene.add(men.mesh); (window as any).__men = men; }
  (window as any).__crowd = (x: number, z: number, yaw: number, t: number) => Object.assign(CR, { x, z, yaw, t });
  const rnd = (i: number, k: number) => { const s = Math.sin(i * 127.1 + k * 311.7) * 43758.5453; return s - Math.floor(s); };
  return () => { if (men) { const f = [Math.sin(CR.yaw), Math.cos(CR.yaw)], W = Math.ceil(Math.sqrt(nc * 1.6));
      for (let i = 0; i < nc; i++) { const a = -Math.floor(i / W) * 1.7 + (rnd(i, 1) - 0.5) * 1.1 + CR.t * 1.25, b = (i % W - W / 2) * 1.25 + (rnd(i, 2) - 0.5) * 0.8, x = CR.x + f[0] * a + f[1] * b, z = CR.z + f[1] * a - f[0] * b, k = 0.94 + rnd(i, 3) * 0.12;
        M.compose(new THREE.Vector3(x, terrain.heightAt(x, z) - 0.02, z), Q.setFromAxisAngle(U, CR.yaw + (rnd(i, 4) - 0.5) * 0.35), new THREE.Vector3(k, k, k)); men.mesh.setMatrixAt(i, M); men.frame.setX(i, (CR.t / 1.083 + rnd(i, 5)) % 1 * men.m.F); }
      men.mesh.count = nc; men.mesh.instanceMatrix.needsUpdate = true; men.frame.needsUpdate = true; men.sun(sky.sunDir); }
    const f = new THREE.Vector3(Math.sin(S.yaw), 0, Math.cos(S.yaw)), r = new THREE.Vector3(f.z, 0, -f.x);
    for (let i = 0; i < N; i++) { const s = slot(i), a = s.along + S.t * SPEED, x = S.x + f.x * a + r.x * s.side, z = S.z + f.z * a + r.z * s.side, y = terrain.heightAt(x, z) - 0.02, yaw = S.yaw + s.dy, ph = (S.t / LOOP + s.ph) % 1;
      if (imp) { M.compose(new THREE.Vector3(x, y, z), Q.setFromAxisAngle(U, yaw), new THREE.Vector3(1, 1, 1)); imp.mesh.setMatrixAt(i, M); imp.frame.setX(i, ph * imp.m.F); }
      else { goats[i].root.position.set(x, y, z); goats[i].root.rotation.y = yaw; mix[i].mx.setTime(ph * mix[i].d); } }
    if (imp) { imp.mesh.count = N; imp.mesh.instanceMatrix.needsUpdate = true; imp.frame.needsUpdate = true; imp.sun(sky.sunDir); } };
}
