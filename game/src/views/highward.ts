import * as THREE from 'three';
import { computeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { loadModel, url, type Model } from '../assets';
import { loadSky, applySky, Meter, Look } from '../look';
import { Terrain } from '../world/terrain';
import { Water } from '../world/water';
import { Controls } from '../controls';
import { SunShadows } from '../world/shadows';
import { CAMP } from '../world/camp';
import { farLand } from '../world/farland';

(THREE.BufferGeometry.prototype as any).computeBoundsTree = computeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

// Highward, the opening's stage: the sky-city 2 km above the same valley era I is played in. Everything is a frozen
// pipeline model at real size (Highward thread): two district islands (hw_district_island, 96 m decks on vacuum-cell
// keels) joined by the 120 m glass footbridge (hw_glass_bridge), the sky-tram (hw_skytram_cabin) on its track rope,
// lift hulls (hw_lift_hull) and a mooring mast. You walk the decks and the bridge (stick / WASD); the edges hold you.
//   ?view=highward[&time=late_afternoon][&at=x,z (city metres)][&look=yaw,pitch][&fly]
// Placement comes from the models' own use points (fit.json, Blender z-up -> three: (x, z, -y)):
//   island rim landing  (194.08, 97.30, 361.01)   bridge deck steps (20.5, 5.9, 1.601) and (143.5, 5.9, 1.601)
const RIM = new THREE.Vector3(194.08, 361.01, -97.3), STEP1 = new THREE.Vector3(20.5, 1.601, -5.9), STEP2 = new THREE.Vector3(143.5, 1.601, -5.9);
const ALT = 2000;   // deck height above the valley floor under the city

export async function makeHighward(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search);
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.1, 40000);
  const sky = await loadSky(renderer, url(''), q.get('time') ?? 'late_afternoon', new THREE.Color(0.11, 0.108, 0.057));
  applySky(scene, sky);
  scene.fog = new THREE.FogExp2(sky.horizon.clone(), 1 / 14000);   // thinner air up here: the valley stays legible 2 km down
  const terrain = await Terrain.load('valley'); scene.add(terrain.group, farLand(terrain));   // the region folded out to the horizon
  try { const water = await Water.load(terrain, url('regions/valley/')); scene.add(water.group); } catch { /* the valley reads without rivers */ }

  // the city frame: bridge midpoint straight above the camp, decks ALT above its ground
  const city = new THREE.Group(); scene.add(city);
  const mid = STEP1.clone().add(STEP2).multiplyScalar(0.5);
  const bridgePos = RIM.clone().sub(STEP1);                       // island A at the frame origin, bridge step 1 on its rim
  const s2 = bridgePos.clone().add(STEP2);
  const islandB = new THREE.Vector3(s2.x + RIM.x, 0, s2.z + RIM.z); // island B turned half round: its rim on step 2
  const midW = bridgePos.clone().add(mid);
  city.position.set(CAMP.x - midW.x, terrain.heightAt(CAMP.x, CAMP.z) + ALT - midW.y, CAMP.z - midW.z);
  const walkables: THREE.Object3D[] = [];
  const lod0 = (m: Model) => { const out: THREE.Mesh[] = []; m.root.traverse((o) => { const mm = o as THREE.Mesh; if (mm.isMesh && !/_LOD[12]/.test(o.name + (o.parent?.name ?? ''))) out.push(mm); }); return out; };
  const addWalk = (m: Model) => { for (const mm of lod0(m)) { (mm.geometry as any).computeBoundsTree(); walkables.push(mm); } };

  const isl = await loadModel('hw_district_island');
  const A = isl.root; city.add(A); addWalk(isl);
  const islB = await loadModel('hw_district_island'); islB.root.position.copy(islandB); islB.root.rotation.y = Math.PI; city.add(islB.root); addWalk(islB);
  const br = await loadModel('hw_glass_bridge'); br.root.position.copy(bridgePos); city.add(br.root); addWalk(br);

  // lift hulls riding round the district, and the tram line from island B's far rim out to the nearest hull
  const extras: THREE.Object3D[] = [];
  try { const hull = await loadModel('hw_lift_hull');
    for (const [x, y, z, yaw] of [[-260, 330, 120, 0.4], [700, 300, -420, 1.9], [420, 410, 260, 2.6], [-120, 250, -460, 1.1], [980, 360, 40, 0.2]]) {
      const h = hull.root.clone(true); h.position.set(x, y, z); h.rotation.y = yaw; city.add(h); extras.push(h); } } catch { /* sky without hulls */ }
  try { const mast = await loadModel('hw_mooring_mast'); mast.root.position.set(97.3 + 30, 367.1, -97.3 - 30); city.add(mast.root); } catch { /* optional */ }
  let tram: THREE.Object3D | null = null; const ropeA = new THREE.Vector3(islandB.x + 97.3 + 110, 372 + 22, islandB.z + 97.3), ropeB = new THREE.Vector3(980, 360 + 40, 40);
  try { const t = await loadModel('hw_skytram_cabin'); tram = t.root; city.add(tram);
    const hang = t.box.max.y;   // hanger top rides the rope (cabin 9.6 x 3.0 m, hanger and carriage top at 7.6 m)
    tram.userData.hang = hang;
    const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 6), new THREE.MeshStandardMaterial({ color: 0x2a2a2a, metalness: 0.8, roughness: 0.4 }));
    const d = ropeB.clone().sub(ropeA); rope.scale.y = d.length(); rope.position.copy(ropeA).addScaledVector(d, 0.5); rope.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()); city.add(rope);
  } catch { tram = null; }

  // walking: a downward ray against the decks and bridge (BVH); no ground under the next step = the rail holds you
  const ctl = new Controls(renderer.domElement); const fly = q.has('fly'); const eye = Number(q.get('h') ?? 1.65);
  const at = (q.get('at') ?? `${midW.x - 30},${midW.z + 0.3}`).split(',').map(Number);
  const lk = (q.get('look') ?? '-90,-4').split(',').map(Number); ctl.yaw = THREE.MathUtils.degToRad(lk[0]); ctl.pitch = THREE.MathUtils.degToRad(lk[1]);
  const rc = new THREE.Raycaster(); rc.firstHitOnly = true;
  city.updateMatrixWorld(true);
  const groundAt = (x: number, z: number, fromY: number) => { rc.set(new THREE.Vector3(x, fromY + 1.2, z), new THREE.Vector3(0, -1, 0)); rc.far = 6; const h = rc.intersectObjects(walkables, false)[0]; return h ? h.point.y : null; };
  const pos = new THREE.Vector3(at[0], 0, at[1]).add(city.position);
  { rc.set(new THREE.Vector3(pos.x, city.position.y + 500, pos.z), new THREE.Vector3(0, -1, 0)); rc.far = 1000; const h = rc.intersectObjects(walkables, false)[0]; pos.y = (h ? h.point.y : city.position.y + midW.y) + eye; }
  const shadows = new SunShadows(scene, camera, sky, { far: 420, cascades: 4, size: 2048 }); shadows.register(scene);
  const meter = new Meter(); let first = true, t = 0;
  terrain.update(pos);
  (window as any).__viewReady = 'highward'; (window as any).__city = city;
  function update(dt: number) {
    t += dt; camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix();
    const mv = ctl.move(dt, fly ? 40 : 1.4 * (ctl.run ? 2.6 : 1));
    const f = new THREE.Vector3(-Math.sin(ctl.yaw), 0, -Math.cos(ctl.yaw)), r = new THREE.Vector3(-f.z, 0, f.x);
    const nx = pos.x + f.x * mv.y + r.x * mv.x, nz = pos.z + f.z * mv.y + r.z * mv.x;
    if (fly) { pos.x = nx; pos.z = nz; pos.y += mv.z; }
    else if (mv.x || mv.y) { const g = groundAt(nx, nz, pos.y - eye); if (g !== null && g < pos.y - eye + 0.45) { pos.x = nx; pos.z = nz; pos.y = g + eye; } }
    camera.position.copy(pos); camera.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ');
    // the tram runs the rope out and back (4 min a round), hanger on the rope
    if (tram) { const u = 0.5 - 0.5 * Math.cos(t * Math.PI / 120); const p = ropeA.clone().lerp(ropeB, u); p.y -= tram.userData.hang; tram.position.copy(p); tram.rotation.y = -Math.atan2(ropeB.z - ropeA.z, ropeB.x - ropeA.x); }
    terrain.update(new THREE.Vector3(pos.x, terrain.heightAt(pos.x, pos.z), pos.z));
    camera.updateMatrixWorld(); shadows.update();
    meter.update(renderer, look, scene, camera, sky.ev, dt, first); first = false;
  }
  return { scene, camera, update };
}
