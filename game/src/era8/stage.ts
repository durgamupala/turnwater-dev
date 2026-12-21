import * as THREE from 'three';
import { computeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { loadModel, url, type Model } from '../assets';
import { loadSky, applySky, Meter, Look, fitFieldCamera } from '../look';
import { Terrain } from '../world/terrain';
import { Water } from '../world/water';
import { Controls } from '../controls';
import { SunShadows } from '../world/shadows';
import { CAMP } from '../world/camp';
import { farLand } from '../world/farland';
import { highwardSound } from '../audio/scene';
import { shake } from '../juice';
import { litWindows, valleyLights, skyGrade } from './lights';

(THREE.BufferGeometry.prototype as any).computeBoundsTree = computeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

// Era VIII stage: Highward again, built exactly as the prologue builds it (src/views/highward.ts, copied 21 Dec rather
// than hooked, so the prologue's file stays untouched while the game thread keeps editing it). What differs: the hour
// (sunset by default, the sky turned to put the sun ahead-left of the deck road; ?time= to change), no prologue cut / HUD / fall (src/era8/returns.ts runs this chapter's beats), and
// the plaza stations are placed by the chapter. Same frozen models, same first-load split (islands + towers first, the
// bridge, plaza dress, hulls, mast and tram stream in after __ready), so the phone first load matches the prologue's.
const RIM = new THREE.Vector3(194.08, 361.01, -97.3), STEP1 = new THREE.Vector3(20.5, 1.601, -5.9), STEP2 = new THREE.Vector3(143.5, 1.601, -5.9);
const ALT = 2000;
export const C = new THREE.Vector3(97.3, 0, -97.3);   // island A deck centre (city frame)

export type Stage = Awaited<ReturnType<typeof makeStage>>;

export async function makeStage(renderer: THREE.WebGLRenderer, look: Look, opts: { time: string; at: [number, number]; face: [number, number]; sunAt?: number }) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.1, 40000);
  const sky = await loadSky(renderer, url(''), q.get('time') ?? opts.time, new THREE.Color(0.11, 0.108, 0.057));
  applySky(scene, sky);
  // last light: the sky turned so the low sun sits ahead-left of the deck road (opts.sunAt: bearing in degrees as atan2(z, x)
  // of sky.sunDir; the light arrives from the opposite bearing, as the HDR's own sun does; ?sunat= to try others). Background, light probe and sun turn together (as era6/jetfall.ts).
  { const want = THREE.MathUtils.degToRad(Number(q.get('sunat') ?? opts.sunAt ?? 120)); const now0 = Math.atan2(sky.sunDir.z, sky.sunDir.x); const th = now0 - want;
    scene.backgroundRotation.set(0, th, 0); scene.environmentRotation.set(0, th, 0); sky.sunDir.applyAxisAngle(new THREE.Vector3(0, 1, 0), th); }
  scene.fog = new THREE.FogExp2(sky.horizon.clone().multiply(new THREE.Color(1.3, 0.86, 0.62)), 1 / 14000);
  if (q.get('grade') !== '0') scene.add(skyGrade(sky.sunDir.clone().negate()));
  scene.environmentIntensity = Number(q.get('envk') ?? 1.35);   // a little more sky fill: the deck reads in the low light (the prologue's high sun lit it directly)
  const terrain = await Terrain.load('valley'); scene.add(terrain.group, farLand(terrain));
  try { const water = await Water.load(terrain, url('regions/valley/')); scene.add(water.group); } catch { /* the valley reads without rivers */ }

  const city = new THREE.Group(); scene.add(city);
  const mid = STEP1.clone().add(STEP2).multiplyScalar(0.5);
  const bridgePos = RIM.clone().sub(STEP1);
  const s2 = bridgePos.clone().add(STEP2);
  const islandB = new THREE.Vector3(s2.x + RIM.x, 0, s2.z + RIM.z);
  const midW = bridgePos.clone().add(mid);
  city.position.set(CAMP.x - midW.x, terrain.heightAt(CAMP.x, CAMP.z) + ALT - midW.y, CAMP.z - midW.z);
  const walkables: THREE.Object3D[] = [];
  const lod0 = (m: Model) => { const out: THREE.Mesh[] = []; m.root.traverse((o) => { const mm = o as THREE.Mesh; if (mm.isMesh && !/_LOD[12]/.test(o.name + (o.parent?.name ?? ''))) out.push(mm); }); return out; };
  const addWalk = (m: Model) => { for (const mm of lod0(m)) { (mm.geometry as any).computeBoundsTree(); walkables.push(mm); } };
  const toUseFrame = (m: Model) => { m.root.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(m.root);
    if (b.min.x < -1) { const d = new THREE.Vector3(-b.min.x, 0, -b.max.z); for (const c of m.root.children) c.position.add(d); } return m; };
  // deck paving detail: identical to the prologue (see highward.ts)
  const texL = new THREE.TextureLoader(); const tex = (f: string) => { const t = texL.load(url('tex/pbr/' + f)); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
  const pave = q.get('pave') === '0' ? null : { tPave: { value: tex('hw_pave_d.webp') }, tAsph: { value: tex('hw_asph_d.webp') } };
  const deckDetail = (m: Model) => { if (!pave) return; m.root.traverse((o) => { const mm = o as THREE.Mesh; if (!mm.isMesh) return;
    const mats = Array.isArray(mm.material) ? mm.material : [mm.material];
    for (const mt of mats) { if (!/^baked_lacquer/.test(mt.name) || mt.userData.deck) continue; mt.userData.deck = true;
      mt.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, pave);
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vDk; varying float vDkUp;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvDk = position; vDkUp = normal.y;');
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vDk; varying float vDkUp; uniform sampler2D tPave, tAsph;')
          .replace('#include <map_fragment>', `#include <map_fragment>
          { float dk = (1.0 - smoothstep(0.08, 0.14, abs(vDk.y - 370.0))) * smoothstep(0.86, 0.97, vDkUp);
            if (dk > 0.0) { float lum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
              vec3 pv = texture2D(tPave, vDk.xz / 1.8).rgb; float pl = dot(pv, vec3(0.2126, 0.7152, 0.0722)); pv = mix(vec3(pl), pv, 0.45) * (0.21 / 0.208);
              vec3 as = texture2D(tAsph, vDk.xz / 3.0).rgb * (lum / 0.11);
              diffuseColor.rgb = mix(diffuseColor.rgb, pv, smoothstep(0.16, 0.23, lum) * dk);
              diffuseColor.rgb = mix(diffuseColor.rgb, as, (1.0 - smoothstep(0.1, 0.15, lum)) * dk); }
             }`); };
      mt.customProgramCacheKey = () => 'hwdeck'; mt.needsUpdate = true; } }); };
  const isl = toUseFrame(await loadModel('hw_district_island')); deckDetail(isl);
  const A = isl.root; city.add(A); addWalk(isl);
  const islB = toUseFrame(await loadModel('hw_district_island')); deckDetail(islB); islB.root.position.copy(islandB); islB.root.rotation.y = Math.PI; city.add(islB.root); addWalk(islB);
  const brG = new THREE.Group(); brG.position.copy(bridgePos); city.add(brG); const brBox = new THREE.Box3();
  let bridge: Model | null = null;
  let tram: THREE.Object3D | null = null; const ropeA = new THREE.Vector3(islandB.x + 97.3 + 110, 372 + 22, islandB.z + 97.3), ropeB = new THREE.Vector3(980, 360 + 40, 40);
  try { const tw = await loadModel('e8_highward_tower'); litWindows(tw.root);
    for (const island of [A, islB.root]) for (const pz of [-112.303, -82.297]) { const g = tw.root.clone(true); g.position.set(97.3, 370.24, pz); island.add(g); } } catch { /* pads stay bare */ }
  litWindows(A); litWindows(islB.root);
  scene.add(valleyLights(terrain));
  const rc = new THREE.Raycaster(); rc.firstHitOnly = true;
  city.updateMatrixWorld(true);
  /** deck height (city frame) under a city-frame x, z */
  const deckAt = (lx: number, lz: number) => { city.updateMatrixWorld(true); const w = new THREE.Vector3(lx, 600, lz).applyMatrix4(city.matrixWorld); rc.set(w, new THREE.Vector3(0, -1, 0)); rc.far = 400; const h = rc.intersectObjects(walkables, false)[0]; return h ? city.worldToLocal(h.point.clone()).y : 370.4; };
  const shadows = new SunShadows(scene, camera, sky, { far: 420, cascades: 4, size: 2048 }); shadows.register(scene);
  const now = q.has('shot') || q.has('e8now');
  const waitReady = () => new Promise<void>((r) => { const f = () => ((window as any).__ready ? r() : setTimeout(f, 200)); f(); });
  const streamIn = (async () => { if (!now) await waitReady();
    try { const br = toUseFrame(await loadModel('hw_glass_bridge')); brG.add(br.root); addWalk(br); brG.updateMatrixWorld(true); brBox.setFromObject(br.root).expandByScalar(0.5); bridge = br; } catch { /* no crossing */ }
    if (q.get('dress') !== '0') {
      const put = async (id: string, spots: [number, number, number][]) => { try { const m = await loadModel(id);
        for (const [dx, dz, yaw] of spots) { const g = m.root.clone(true); const x = C.x + dx, z = C.z + dz; g.position.set(x, deckAt(x, z) - m.box.min.y, z); g.rotation.y = yaw; city.add(g); } } catch (e) { console.warn('plaza: skip', id, (e as Error).message); } };
      const S0 = new THREE.Vector2(C.x + 15, C.z - 31), F0 = new THREE.Vector2(C.x - 6, C.z - 36).sub(S0).normalize(), L0 = new THREE.Vector2(F0.y, -F0.x);
      const sight = (f: number, l: number): [number, number] => [S0.x + F0.x * f + L0.x * l - C.x, S0.y + F0.y * f + L0.y * l - C.z];
      const cafe: [number, number][] = [sight(12.5, 4.2), sight(15.5, 6.2), sight(18, 3.8)];
      await put('dining_table', cafe.map(([x, z], i) => [x, z, 0.3 + i * 0.7]));
      await put('dining_chair', cafe.flatMap(([x, z], i) => [0, Math.PI].map((a) => { const r = 0.85, t = 0.3 + i * 0.7 + a; return [x + Math.sin(t) * r, z + Math.cos(t) * r, t + Math.PI] as [number, number, number]; })));
      const yawF = Math.atan2(F0.x, F0.y); await put('era5_bicycle', [[...sight(8.5, 5.2), yawF + 1.45], [...sight(9.6, 5.3), yawF + 1.45], [...sight(10.7, 5.4), yawF + 1.5]] as [number, number, number][]);
    }
    try { const hull = await loadModel('hw_lift_hull');
      for (const [x, y, z, yaw] of [[-260, 330, 120, 0.4], [700, 300, -420, 1.9], [420, 410, 260, 2.6], [-120, 250, -460, 1.1], [980, 360, 40, 0.2]]) {
        const h = hull.root.clone(true); h.position.set(x, y, z); h.rotation.y = yaw; city.add(h); } } catch { /* sky without hulls */ }
    try { const mast = await loadModel('hw_mooring_mast'); mast.root.position.set(97.3 + 30, 367.1, -97.3 - 30); city.add(mast.root); } catch { /* optional */ }
    try { const t = await loadModel('hw_skytram_cabin'); const tr = t.root; city.add(tr); tr.userData.hang = t.box.max.y;
      const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 6), new THREE.MeshStandardMaterial({ color: 0x2a2a2a, metalness: 0.8, roughness: 0.4 }));
      const d = ropeB.clone().sub(ropeA); rope.scale.y = d.length(); rope.position.copy(ropeA).addScaledVector(d, 0.5); rope.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()); city.add(rope);
      tram = tr; } catch { tram = null; }
    shadows.register(scene);
  })();

  // walking (same as the prologue); fly with ?fly
  const ctl = new Controls(renderer.domElement); const fly = q.has('fly'); const eye = Number(q.get('h') ?? 1.65);
  const at = (q.get('at') ?? `${C.x + opts.at[0]},${C.z + opts.at[1]}`).split(',').map(Number);
  const lk = (q.get('look') ?? `${opts.face[0]},${opts.face[1]}`).split(',').map(Number); ctl.yaw = THREE.MathUtils.degToRad(lk[0]); ctl.pitch = THREE.MathUtils.degToRad(lk[1]);
  const groundAt = (x: number, z: number, fromY: number) => { rc.set(new THREE.Vector3(x, fromY + 1.2, z), new THREE.Vector3(0, -1, 0)); rc.far = 6; const h = rc.intersectObjects(walkables, false)[0]; return h ? h.point.y : null; };
  const pos = new THREE.Vector3(at[0], 0, at[1]).add(city.position);
  { rc.set(new THREE.Vector3(pos.x, city.position.y + 500, pos.z), new THREE.Vector3(0, -1, 0)); rc.far = 1000; const h = rc.intersectObjects(walkables, false)[0]; pos.y = (h ? h.point.y : city.position.y + midW.y) + eye; }
  const meter = new Meter(); meter.cap = Number(q.get('mcap') ?? 0.5); meter.target = Number(q.get('mt') ?? 0.3); let first = true;
  terrain.update(pos);
  const sound = highwardSound({ tram: () => tram, onBridge: (p) => brBox.containsPoint(new THREE.Vector3(p.x, p.y - eye + 0.3, p.z)) });

  const st = {
    meter, terrain, scene, camera, sky, city, brG, brBox, get bridge() { return bridge; }, pos, ctl, eye, fly, deckAt, streamIn, shadows, midW, bridgePos,
    /** set false to freeze walking (cinematic beats); the look stays free */
    walk: true,
    /** an override camera for cinematic beats: when set, update() places the camera from it instead of the walker */
    cine: null as null | ((cam: THREE.PerspectiveCamera) => void),
    /** per frame: walking, camera, tram, terrain, shadows, exposure. tSim = held-time seconds (the tram stops with time) */
    update(dtReal: number, tSim: number, holding: boolean) {
      fitFieldCamera(camera);
      const mv = ctl.move(dtReal, fly ? 40 : 1.4 * (ctl.run ? 2.6 : 1));
      const f = new THREE.Vector3(-Math.sin(ctl.yaw), 0, -Math.cos(ctl.yaw)), r = new THREE.Vector3(-f.z, 0, f.x);
      const nx = pos.x + f.x * mv.y + r.x * mv.x, nz = pos.z + f.z * mv.y + r.z * mv.x;
      if (fly) { pos.x = nx; pos.z = nz; pos.y += mv.z; }
      else if (st.walk && (mv.x || mv.y)) { const g = groundAt(nx, nz, pos.y - eye); if (g !== null && g < pos.y - eye + 0.45) { pos.x = nx; pos.z = nz; pos.y = g + eye; } }
      camera.position.copy(pos); camera.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ');
      if (st.cine) st.cine(camera);
      shake(camera, dtReal);
      if (!fly) sound.update(dtReal, camera, pos, holding);
      if (tram) { const u = 0.5 - 0.5 * Math.cos(tSim * Math.PI / 120); const p = ropeA.clone().lerp(ropeB, u); p.y -= tram.userData.hang; tram.position.copy(p); tram.rotation.y = -Math.atan2(ropeB.z - ropeA.z, ropeB.x - ropeA.x); }
      terrain.update(new THREE.Vector3(pos.x, terrain.heightAt(pos.x, pos.z), pos.z));
      camera.updateMatrixWorld(); shadows.update();
      meter.update(renderer, look, scene, camera, sky.ev, dtReal, first); first = false;
    },
  };
  return st;
}
