import { shake, kick } from '../juice';
import * as THREE from 'three';
import { computeBoundsTree, acceleratedRaycast } from 'three-mesh-bvh';
import { loadModel, url, type Model } from '../assets';
import { loadSky, applySky, Meter, Look , fitFieldCamera } from '../look';
import { Terrain } from '../world/terrain';
import { Water } from '../world/water';
import { Controls } from '../controls';
import { SunShadows } from '../world/shadows';
import { CAMP } from '../world/camp';
import { farLand } from '../world/farland';
import { Unmaking, CHAINS, TimePowers, unmakeGlow, dissolvable } from '../opening/uninvent';
import { highwardSound } from '../audio/scene';
import { ultra, aniso } from '../tier';
import { part, MEADOW_GLSL } from '../realframe';
import { FightChapter } from '../fight/fight';
import { recorded } from '../fight/learn';
import { DeckArena } from '../fight/highwardArena';
import { audio } from '../audio/audio';

(THREE.BufferGeometry.prototype as any).computeBoundsTree = computeBoundsTree;
THREE.Mesh.prototype.raycast = acceleratedRaycast;

// Highward, the opening's stage: the sky-city 2 km above the same valley era I is played in. Everything is a frozen
// pipeline model at real size (Highward thread): two district islands (hw_district_island, 96 m decks on vacuum-cell
// keels) joined by the 120 m glass footbridge (hw_glass_bridge), the sky-tram (hw_skytram_cabin) on its track rope,
// lift hulls (hw_lift_hull) and a mooring mast. You walk the decks and the bridge (stick / WASD); the edges hold you.
// The prologue is a fight on this deck (Season 0, fight/highwardArena.ts). &walk = the quiet walk with Hold it replaced (captures, gates).
//   ?view=highward[&walk][&time=late_afternoon][&at=x,z (city metres)][&look=yaw,pitch][&fly]
// Placement comes from the models' own use points (fit.json, Blender z-up -> three: (x, z, -y)):
//   island rim landing  (194.08, 97.30, 361.01)   bridge deck steps (20.5, 5.9, 1.601) and (143.5, 5.9, 1.601)
const RIM = new THREE.Vector3(194.08, 361.01, -97.3), STEP1 = new THREE.Vector3(20.5, 1.601, -5.9), STEP2 = new THREE.Vector3(143.5, 1.601, -5.9);
const ALT = 2000;   // deck height above the valley floor under the city

export async function makeHighward(renderer: THREE.WebGLRenderer, look: Look) {
  const q = new URLSearchParams(location.search);
  const fightOn = q.has('fight') || !['walk', 'hold', 'shot', 'fly', 'cuts', 'at'].some((k) => q.has(k));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(54.4, innerWidth / innerHeight, 0.1, 40000);
  const sky = await loadSky(renderer, url(''), q.get('time') ?? (fightOn ? 'late_afternoon' : 'partly_cloudy'), part('d') ? new THREE.Color(0.21, 0.2, 0.185) : new THREE.Color(0.11, 0.108, 0.057));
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

  // use points are in the build's own frame (Blender x >= 0, y >= 0 -> three x >= 0, z <= 0). The 20 Dec webp re-exports
  // centre the meshes on their bounds instead, so a centred model is moved back into its use-point frame.
  const toUseFrame = (m: Model) => { m.root.updateMatrixWorld(true); const b = new THREE.Box3().setFromObject(m.root);
    if (b.min.x < -1) { const d = new THREE.Vector3(-b.min.x, 0, -b.max.z); for (const c of m.root.children) c.position.add(d); } return m; };
  // deck surface detail (game-side, launch lead 20 Dec: the baked deck read as blank white concrete): on the island's
  // baked atlas, upward faces at deck height get a world-planar real paving scan (Poly Haven concrete_pavement_02, 1.8 m
  // tile; slab joints, stains) where the bake is pale, and an asphalt scan (asphalt_02) where it is the dark track band.
  // Pale deck goes to linear albedo ~0.30 (was near-white); the band keeps its own brightness, gains texture. ?pave=0 off
  const texL = new THREE.TextureLoader(); const tex = (f: string) => { const t = texL.load(url('tex/pbr/' + f)); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso(8); return t; };
  const pave = q.get('pave') === '0' ? null : { tPave: { value: tex('hw_pave_d.webp') }, tAsph: { value: tex('hw_asph_d.webp') } };
  let nDeck = 0; const deckDetail = (m: Model) => { if (!pave) return; m.root.traverse((o) => { const mm = o as THREE.Mesh; if (!mm.isMesh) return;
    const mats = Array.isArray(mm.material) ? mm.material : [mm.material];
    for (const mt of mats) { if (!/^baked_lacquer/.test(mt.name) || mt.userData.deck) continue; mt.userData.deck = true;
      mt.onBeforeCompile = (sh) => { Object.assign(sh.uniforms, pave, part('m') ? { uCityP: { value: city.position } } : {});
        sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vDk; varying float vDkUp;' + (part('m') ? 'uniform vec3 uCityP;' : '')).replace('#include <begin_vertex>', part('m') ? '#include <begin_vertex>\nvDk = (modelMatrix * vec4(position, 1.0)).xyz - uCityP; vDkUp = normalize(mat3(modelMatrix) * normal).y;' : '#include <begin_vertex>\nvDk = position; vDkUp = normal.y;')   /* ?real: city metres. The shipped mesh is quantised, so `position` is not in metres and the paving never matched its deck height */;
        sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vDk; varying float vDkUp; uniform sampler2D tPave, tAsph;' + (part('m') ? MEADOW_GLSL : ''))
          .replace('#include <map_fragment>', `#include <map_fragment>
          { float dk = (1.0 - smoothstep(0.08, 0.14, abs(vDk.y - 370.0))) * smoothstep(0.86, 0.97, vDkUp);
            if (dk > 0.0) { float lum = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
              vec3 pv = texture2D(tPave, vDk.xz / 1.8).rgb; float pl = dot(pv, vec3(0.2126, 0.7152, 0.0722)); pv = mix(vec3(pl), pv, 0.45) * (0.21 / 0.208);
              vec3 as = texture2D(tAsph, vDk.xz / 3.0).rgb * (lum / 0.11);
              diffuseColor.rgb = mix(diffuseColor.rgb, pv, smoothstep(0.16, 0.23, lum) * dk);
              diffuseColor.rgb = mix(diffuseColor.rgb, as, (1.0 - smoothstep(0.1, 0.15, lum)) * dk);
              ${part('m') ? `{ // ?real: a deck people walk on: cast slabs of slightly different batches, dark joints, worn and stained patches, grit
                vec2 dp = vDk.xz; float fp = fwidth(dp.x) + fwidth(dp.y), slab = smoothstep(0.16, 0.23, lum); vec2 sl = vec2(2.4, 1.6), id = floor(dp / sl), fr = (fract(dp / sl) - 0.5) * sl;
                vec2 e = sl * 0.5 - abs(fr); float jw = 0.012 + fp * 0.7; float j = (1.0 - smoothstep(0.0, jw, min(e.x, e.y))) * min(1.0, 0.03 / jw);
                float st = rmN(dp * 0.35) * 0.5 + rmN(dp * 1.3 + 5.0) * 0.3 + rmN(dp * 5.1) * 0.2, gr = (rmN(dp * 45.0) - 0.5) * (1.0 - smoothstep(0.004, 0.03, fp)) + (rmN(dp * 13.0) - 0.5) * (1.0 - smoothstep(0.02, 0.1, fp));
                float tone = mix(1.0, 0.95 + 0.1 * rmH(id + 3.0), slab) * (0.9 + 0.44 * st) * (1.0 + 0.4 * gr) * (1.0 - 0.25 * j * slab); diffuseColor.rgb *= mix(vec3(1.0), vec3(1.0, 0.98, 0.94) * tone, dk); }` : ''} }
             }`); };
      mt.customProgramCacheKey = () => part('m') ? 'hwdeckReal' : 'hwdeck'; mt.needsUpdate = true; nDeck++; } }); if (q.has('dbg')) console.log('deck mats', nDeck); };
  const isl = toUseFrame(await loadModel('hw_district_island')); deckDetail(isl);
  const A = isl.root; city.add(A); addWalk(isl);
  const islB = toUseFrame(await loadModel('hw_district_island')); deckDetail(islB); islB.root.position.copy(islandB); islB.root.rotation.y = Math.PI; city.add(islB.root); addWalk(islB);
  // the glass bridge streams in right after the first frame (it is the walk's end, not the spawn view; keeps the phone first load under 60 MB)
  const brG = new THREE.Group(); brG.position.copy(bridgePos); city.add(brG); const brBox = new THREE.Box3();

  const extras: THREE.Object3D[] = []; let tram: THREE.Object3D | null = null; const ropeA = new THREE.Vector3(islandB.x + 97.3 + 110, 372 + 22, islandB.z + 97.3), ropeB = new THREE.Vector3(980, 360 + 40, 40);
  // towers (frozen e8_highward_tower, PRELAUNCH shell): origin = footprint centre at ground-floor level, stood on the
  // island's tower_pad_0/1 mount points (Blender (97.3, 112.303, 370.24) and (97.3, 82.297, 370.24)), yaw 0, both islands
  const islandTowers: THREE.Object3D[] = [];
  try { const tw = await loadModel('e8_highward_tower');
    for (const island of [A, islB.root]) for (const pz of [-112.303, -82.297]) { const g = tw.root.clone(true); g.position.set(97.3, 370.24, pz); island.add(g); if (island !== A) islandTowers.push(g); } } catch { /* not frozen yet: pads stay bare */ }
  const rc = new THREE.Raycaster(); rc.firstHitOnly = true;
  // THE UNMAKING (opening beat): the Unturner cuts Highward's threads newest-first. Four chains stand on island A's
  // plaza (frozen models): a cafe counter (coffee machine), a bench phone, a parked light jet, a locomotive on the deck
  // line. Every few seconds the next thing unmakes into its ancestor; Hold (time power 1) stops the cut mid-dissolve.
  city.updateMatrixWorld(true);
  const deckAt = (lx: number, lz: number) => { const w = new THREE.Vector3(lx, 600, lz).applyMatrix4(city.matrixWorld); rc.set(w, new THREE.Vector3(0, -1, 0)); rc.far = 400; const h = rc.intersectObjects(walkables, false)[0]; return h ? city.worldToLocal(h.point.clone()).y : 370.4; };
  const C = new THREE.Vector3(97.3, 0, -97.3);   // island A deck centre (fit.json sit ring)
  const stations: { un: Unmaking; at: [number, number]; yaw: number }[] = [];
  // first load = islands, bridge, towers (the player's ground). The plaza chains, hulls, mast and tram stream in after
  // the scene is on screen (phone first load ~250 MB -> ~60 MB); captures and ?cuts wait for them.
  const now = q.has('shot') || q.has('cuts');
  type St = [string, number, number, number]; const FIRST: St[] = [['rail', -6, -36, 0.1]], LATER: St[] = fightOn ? [['jet', 42, 0, 1.2]] : [['kitchen', 16, 9, -1.2], ['phone', 18.7, 13, -0.6], ['flight', -26, 26, 2.4]];
  const addStation = async ([name, dx, dz, yaw]: St) => { try { const un = await Unmaking.load(name === 'jet' ? ['era7_lightjet', 'era5_glider'] : CHAINS[name]); const x = C.x + dx, z = C.z + dz; un.group.position.set(x, deckAt(x, z), z); un.group.rotation.y = yaw; city.add(un.group); stations.push({ un, at: [x, z], yaw }); } catch { /* a missing chain is skipped */ } };
  for (const st of FIRST) await addStation(st);   // the deck-line locomotive loads with the scene: the first cut (loco -> cart) happens in front of you
  // the fight's tram hangs over the plaza: rope from the near tower's roof, through the cabin's hanger, out to a moored lift hull
  const a0 = 17;   // = TRAM_H
  let arena: DeckArena | null = null, fight: FightChapter | null = null; const ropes: THREE.Object3D[] = []; let tramG: THREE.Group | null = null;
  // the fight never waits for a download: a light copy of each set piece starts loading with the scene, and if it is late or
  // missing when its wave begins, a plain stand-in takes its place until it lands
  const rigTram = (t: Pick<Model, 'root' | 'box' | 'size'>) => { const c = t.box.getCenter(new THREE.Vector3()); t.root.position.set(-c.x, -t.box.min.y, -c.z); if (tramG) { tramG.clear(); tramG.add(t.root); return; }
    const g = new THREE.Group(); g.add(t.root); city.add(g); tramG = g; tram = g;
    const top = new THREE.Vector3(C.x + 31, 370 + a0 + t.size.y - 0.1, C.z - 22), a = new THREE.Vector3(C.x + 10, 370 + 28.4, C.z - 17), b = top.clone().add(new THREE.Vector3(420, 46, -120));
    for (const [p, r] of [[a, top], [top, b]]) { const d = r.clone().sub(p), m = new THREE.Mesh(new THREE.CylinderGeometry(0.035, 0.035, d.length(), 6), new THREE.MeshStandardMaterial({ color: 0x2a2a2a, metalness: 0.8, roughness: 0.4 })); m.position.copy(p).addScaledVector(d, 0.5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); city.add(m); ropes.push(m); } };
  const plain = (color: number, metalness = 0.3, opacity = 1) => new THREE.MeshStandardMaterial({ color, metalness, roughness: 0.45, transparent: opacity < 1, opacity });
  const block = (g: THREE.Object3D, m: THREE.Material, w: number, h: number, d: number, x: number, y: number, z: number) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; g.add(b); };
  const standInTram = () => { const root = new THREE.Group(), red = plain(0x9a1c16), blue = plain(0x1d3f86), glass = plain(0x10181f, 0.6), steel = plain(0x3a3d40, 0.8);
    block(root, blue, 9.0, 1.0, 2.9, 0, 0.6, 0); block(root, red, 9.3, 0.35, 3.05, 0, 1.25, 0); block(root, glass, 8.9, 1.05, 2.8, 0, 1.95, 0); for (let i = -4; i <= 4; i++) block(root, blue, 0.14, 1.05, 2.9, i * 1.08, 1.95, 0);
    block(root, red, 9.2, 0.4, 3.0, 0, 2.65, 0); block(root, steel, 0.3, 4.2, 0.3, 0, 4.9, 0); block(root, steel, 3.2, 0.45, 0.5, 0, 7.2, 0);
    const box = new THREE.Box3().setFromObject(root); return { root, box, size: box.getSize(new THREE.Vector3()) }; };
  const standInBridge = () => { const root = new THREE.Group(), steel = plain(0xb9bcbd, 0.6), glass = plain(0x51707c, 0.2, 0.55);
    block(root, plain(0x2b3a42, 0.5), 164, 0.2, 3.2, 82, 1.5, -5.8); for (const z of [-1.62, 1.62]) { block(root, glass, 164, 1.0, 0.03, 82, 2.15, -5.8 + z); block(root, steel, 164, 0.08, 0.1, 82, 2.7, -5.8 + z); for (let x = 0; x <= 164; x += 4) block(root, steel, 0.08, 1.15, 0.08, x, 2.15, -5.8 + z); }
    return root; };
  let bridgeIn = false, tramIn = false; (window as any).__streamed = () => tramIn && bridgeIn; const spare = new THREE.Group();   // `spare` = the stand-in bridge
  /** a wave is starting: whatever it needs must be on screen now */
  const need = (what: 'tram' | 'bridge') => { if (what === 'tram' ? tramG : bridgeIn || spare.children.length) return; console.warn('highward: stand-in', what); if (what === 'tram') rigTram(standInTram()); else { spare.add(standInBridge()); brG.add(spare); } };
  if (fightOn) void loadModel('hw_skytram_cabin', 'fight/skytram_lite.glb').then((m) => { rigTram(m); tramIn = true; }).catch(() => { /* the stand-in plays the scene */ });
  const streamIn = (async () => { if (!now) await new Promise<void>((r) => { const f = () => ((window as any).__ready ? r() : setTimeout(f, 200)); f(); });
    try { const br = toUseFrame(await loadModel('hw_glass_bridge', fightOn ? 'fight/bridge_lite.glb' : undefined)); brG.remove(spare); brG.add(br.root); bridgeIn = true; addWalk(br); brG.updateMatrixWorld(true); brBox.setFromObject(br.root).expandByScalar(0.5); } catch { /* bridge missing: no crossing */ }
    for (const st of LATER) await addStation(st);
    // plaza life by the spawn (frozen items only): a pavement cafe between you and the deck line, bikes in a rack
    if (q.get('dress') !== '0' && !fightOn) {
      const put = async (id: string, spots: [number, number, number][]) => { try { const m = await loadModel(id);
        for (const [dx, dz, yaw] of spots) { const g = m.root.clone(true); const x = C.x + dx, z = C.z + dz; g.position.set(x, deckAt(x, z) - m.box.min.y, z); g.rotation.y = yaw; city.add(g); } } catch (e) { console.warn('plaza: skip', id, (e as Error).message); } };
      // placed along the spawn's line of sight to the locomotive (forward m, left m), so a portrait phone frames them
      const S0 = new THREE.Vector2(C.x + 15, C.z - 31), F0 = new THREE.Vector2(C.x - 6, C.z - 36).sub(S0).normalize(), L0 = new THREE.Vector2(F0.y, -F0.x);
      const sight = (f: number, l: number): [number, number] => [S0.x + F0.x * f + L0.x * l - C.x, S0.y + F0.y * f + L0.y * l - C.z];
      const cafe: [number, number][] = [sight(12.5, 4.2), sight(15.5, 6.2), sight(18, 3.8)];
      await put('dining_table', cafe.map(([x, z], i) => [x, z, 0.3 + i * 0.7]));
      await put('dining_chair', cafe.flatMap(([x, z], i) => [0, Math.PI].map((a) => { const r = 0.85, t = 0.3 + i * 0.7 + a; return [x + Math.sin(t) * r, z + Math.cos(t) * r, t + Math.PI] as [number, number, number]; })));
      const yawF = Math.atan2(F0.x, F0.y); await put('era5_bicycle', [[...sight(8.5, 5.2), yawF + 1.45], [...sight(9.6, 5.3), yawF + 1.45], [...sight(10.7, 5.4), yawF + 1.5]] as [number, number, number][]);
    }
    // lift hulls riding round the district, and the tram line from island B's far rim out to the nearest hull
    try { const hull = await loadModel('hw_lift_hull');
      for (const [x, y, z, yaw] of [[-260, 330, 120, 0.4], [700, 300, -420, 1.9], [420, 410, 260, 2.6], [-120, 250, -460, 1.1], [980, 360, 40, 0.2], ...(fightOn ? [[C.x + 455, 370 + 60, C.z - 142, 0.4]] : [])]) {
        const h = hull.root.clone(true); h.position.set(x, y, z); h.rotation.y = yaw; city.add(h); extras.push(h); } } catch { /* sky without hulls */ }
    try { const mast = await loadModel('hw_mooring_mast'); const m = fightOn ? 54 : 30; mast.root.position.set(97.3 + m, 367.1, -97.3 - m);   // off the fighting ground
       city.add(mast.root); } catch { /* optional */ }
    if (!fightOn) try { const t = await loadModel('hw_skytram_cabin'); const tr = t.root; city.add(tr);
      const hang = t.box.max.y;   // hanger top rides the rope (cabin 9.6 x 3.0 m, hanger and carriage top at 7.6 m)
      tr.userData.hang = hang;
      const rope = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 1, 6), new THREE.MeshStandardMaterial({ color: 0x2a2a2a, metalness: 0.8, roughness: 0.4 }));
      const d = ropeB.clone().sub(ropeA); rope.scale.y = d.length(); rope.position.copy(ropeA).addScaledVector(d, 0.5); rope.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()); city.add(rope);
      tram = tr; } catch { tram = null; }

  })();
  if (now) await streamIn;
  const powers = new TimePowers(); let cutT = 0, cutI = 0; const every = Number(q.get('every') ?? 5); cutT = every - 1;   // first cut ~1 s after the fly-in
  const holdBtn = document.createElement('button'); holdBtn.textContent = 'Hold';
  Object.assign(holdBtn.style, { position: 'fixed', right: '28px', bottom: '28px', width: '76px', height: '76px', borderRadius: '50%', border: '2px solid rgba(255,255,255,0.7)', background: 'rgba(20,30,40,0.35)', color: '#fff', font: '600 15px system-ui', zIndex: '5', touchAction: 'none' });
  if (!q.has('shot') && !fightOn) document.body.append(holdBtn);
  holdBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); powers.holding = true; try { navigator.vibrate?.(12); } catch { /* */ } }); addEventListener('pointerup', () => { powers.holding = false; });
  addEventListener('keydown', (e) => { if (e.code === 'Space' || e.code === 'KeyH') powers.holding = true; }); addEventListener('keyup', (e) => { if (e.code === 'Space' || e.code === 'KeyH') powers.holding = false; });
  if (q.has('hold')) powers.holding = true;
  city.updateMatrixWorld(true); const cuts = q.get('cuts'); if (cuts) for (let k = 0; k < Number(cuts); k++) { const st = stations[k % stations.length]; st.un.unmake(); st.un.update(2.01); }
  // objective (same place and style as the valley chapters): watch the cut, Hold it, then cross the glass bridge
  const hud = document.createElement('div'); let hudKey = '', heldOnce = q.has('hold'), crossed = false, onBr = 0, fallT = -1, fallV = 0, faded = false;
  Object.assign(hud.style, { position: 'fixed', left: '16px', top: 'calc(env(safe-area-inset-top) + 14px)', color: '#f4ecd8', font: '600 14px system-ui', textShadow: '0 1px 4px #000', pointerEvents: 'none', zIndex: '5', lineHeight: '1.6' });
  if (!fightOn) document.body.appendChild(hud);
  const drawHud = () => { const step = crossed ? 3 : heldOnce ? 2 : cutI > 0 || stations.some((st) => st.un.busy) ? 1 : 0, key = `${step}${lost}`; if (key === hudKey) return; hudKey = key;
    const mk = (i: number, t: string) => `${step > i ? '◆' : '◇'} ${t}`;
    hud.innerHTML = `HIGHWARD IS BEING UNMADE${lost ? ` \u00b7 ${lost} lost` : ''}<br>` + [mk(0, 'watch the locomotive ahead'), mk(1, 'press and hold HOLD to stop the cut'), mk(2, 'cross the glass bridge')].join('<br>'); };
  (window as any).__unmake = { stations, powers };
  // engagement review (20 Dec): the cut speeds up with every thing lost, a line of story lands on each beat, the camera
  // kicks when a thing unmakes, and once Hold is learned the bridge wears a pin with its distance
  let lost = 0, heldSaid = false, bridgeSaid = false; const line = document.createElement('div'); let lineT = 0;
  Object.assign(line.style, { position: 'fixed', left: '8%', right: '8%', top: 'max(24%, calc(env(safe-area-inset-top) + 128px))', textAlign: 'center', color: '#ffe9c0', font: '600 18px system-ui', lineHeight: '1.35', textShadow: '0 0 14px #000, 0 1px 4px #000', pointerEvents: 'none', opacity: '0', transition: 'opacity .5s', zIndex: '5' });
  const pin = document.createElement('div'); Object.assign(pin.style, { position: 'fixed', left: '0', top: '0', transform: 'translate(-50%,-100%)', color: '#ffe9c0', font: '600 12px system-ui', letterSpacing: '.12em', textShadow: '0 0 8px #000', pointerEvents: 'none', zIndex: '5', whiteSpace: 'nowrap', textAlign: 'center', display: 'none' });
  if (!q.has('shot') && !fightOn) document.body.append(line, pin);
  const beat = (t: string) => { if (!t) return; line.textContent = t; line.style.opacity = '1'; lineT = 4; };
  // the Unturner, glimpsed (no asset): at the first cut a cold figure-tall shimmer stands past the far end of the station; 1.5 s, never blocks Hold
  const calm = () => document.documentElement.classList.contains('calm');
  const gl = (() => { const c = document.createElement('canvas'); c.width = 32; c.height = 128; const g = c.getContext('2d')!;
    const h = g.createLinearGradient(0, 0, 32, 0); h.addColorStop(0, 'rgba(190,220,255,0)'); h.addColorStop(0.5, 'rgba(235,245,255,1)'); h.addColorStop(1, 'rgba(190,220,255,0)'); g.fillStyle = h; g.fillRect(0, 0, 32, 128);
    g.globalCompositeOperation = 'destination-in'; const v = g.createLinearGradient(0, 0, 0, 128); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(0.18, '#000'); v.addColorStop(0.9, '#000'); v.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = v; g.fillRect(0, 0, 32, 128);
    const m = new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(c), color: 0xbfdcff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false });
    const sp = new THREE.Sprite(m); sp.scale.set(0.9, 2.4, 1); sp.visible = false; sp.renderOrder = 5; return sp; })(); city.add(gl);
  let glT = -1, glSaid = false; (window as any).__glimpse = () => glT;
  const glimpse = (un: Unmaking) => { if (calm()) return; const b = new THREE.Box3().setFromObject(un.group), c = b.getCenter(new THREE.Vector3()), sz = b.getSize(new THREE.Vector3());
    const away = c.clone().sub(camera.position).setY(0).normalize(); const p = c.addScaledVector(away, Math.max(sz.x, sz.z) / 2 + 2.5);
    const l = city.worldToLocal(p.clone()); l.y = deckAt(l.x, l.z) + 1.2; gl.position.copy(l); gl.visible = true; glT = 0; kick(0.3, 'rgba(200,225,255,.35)'); };
  // walking: a downward ray against the decks and bridge (BVH); no ground under the next step = the rail holds you
  const ctl = new Controls(renderer.domElement); const fly = q.has('fly'); const eye = Number(q.get('h') ?? 1.65);
  const at = (q.get('at') ?? `${C.x + 15},${C.z - 31}`).split(',').map(Number);   // island A deck south of the towers, the locomotive ahead
  const face = THREE.MathUtils.radToDeg(Math.atan2(-(C.x - 6 - at[0]), -(C.z - 36 - at[1])));
  const lk = (q.get('look') ?? `${face},-6`).split(',').map(Number); ctl.yaw = THREE.MathUtils.degToRad(lk[0]); ctl.pitch = THREE.MathUtils.degToRad(lk[1]);
  const groundAt = (x: number, z: number, fromY: number) => { rc.set(new THREE.Vector3(x, fromY + 1.2, z), new THREE.Vector3(0, -1, 0)); rc.far = 6; const h = rc.intersectObjects(walkables, false)[0]; return h ? h.point.y : null; };
  const pos = new THREE.Vector3(at[0], 0, at[1]).add(city.position);
  { rc.set(new THREE.Vector3(pos.x, city.position.y + 500, pos.z), new THREE.Vector3(0, -1, 0)); rc.far = 1000; const h = rc.intersectObjects(walkables, false)[0]; pos.y = (h ? h.point.y : city.position.y + midW.y) + eye; }
  // ---- the fight ----
  const dying: { u: { uCut: { value: number } }; o: THREE.Object3D; t: number }[] = [];
  if (fightOn) {
    // planters, benches and lamps on the plaza: half-metre grid of what stands 0.4-2 m above the deck, each blocked cell knowing its nearest free one
    const N = 132, S = 0.5, x0 = C.x - 12, z0 = C.z - 50, solid = new Uint8Array(N * N), out = new Int32Array(N * N).fill(-1); const isl0 = walkables.filter((m) => { let p: THREE.Object3D | null = m; while (p) { if (p === A) return true; p = p.parent; } return false; });
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { rc.set(new THREE.Vector3(x0 + i * S, 372.2, z0 + j * S).add(city.position), new THREE.Vector3(0, -1, 0)); rc.far = 1.8; if (rc.intersectObjects(isl0, false)[0]) for (let b = -1; b <= 1; b++) for (let a = -1; a <= 1; a++) { const k = (j + b) * N + i + a; if (k >= 0 && k < N * N) solid[k] = 1; } }
    for (let j = 0; j < N; j++) for (let i = 0; i < N; i++) { if (!solid[j * N + i]) continue; let bd = 1e9; for (let b = -9; b <= 9; b++) for (let a = -9; a <= 9; a++) { const y = j + b, x = i + a; if (y < 0 || x < 0 || y >= N || x >= N || solid[y * N + x]) continue; const d = a * a + b * b; if (d < bd) { bd = d; out[j * N + i] = y * N + x; } } }
    const free = (x: number, z: number) => { const i = Math.round((x - x0) / S), j = Math.round((z - z0) / S); if (i < 0 || j < 0 || i >= N || j >= N || !solid[j * N + i]) return null; const k = out[j * N + i]; return k < 0 ? null : { x: x0 + (k % N) * S, z: z0 + Math.floor(k / N) * S }; };
    arena = new DeckArena({ origin: city.position, plaza: { x: C.x, z: C.z }, bridge: bridgePos, ev: () => look.exposureEv, free, need,
      cut: (w) => { if (w === 'rail' || w === 'flight') { const st = stations[w === 'rail' ? 0 : 1]; if (st?.un.unmake()) { kick(0.4); if (w === 'rail') glimpse(st.un); } return; }
        const o = islandTowers[w === 'tower1' ? 0 : 1]; if (!o) return; o.updateMatrixWorld(true); const bx = new THREE.Box3().setFromObject(o); dying.push({ u: dissolvable(o, bx, 1), o, t: 0 }); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: bx.min.x, y: bx.min.y, z: bx.min.z } })); } });
    fight = await FightChapter.load(recorded(arena), () => look.exposureEv); scene.add(fight.group); fight.bind(pos, ctl, camera, scene); pos.y = arena.ground() + eye; fight.showHud(false); (window as any).__deck = arena;
  }
  const shadows = new SunShadows(scene, camera, sky, { far: ultra() ? 640 : 420, cascades: 4, size: ultra() ? 4096 : 2048 }); shadows.register(scene);
  const meter = new Meter(); meter.cap = Number(q.get('mcap') ?? 0.5); meter.target = Number(q.get('mt') ?? (part('l') ? 0.43 : 0.36)); let first = true, t = 0;   // mt: pale concrete under a high sun, 0.44 burnt the deck white
  terrain.update(pos);
  (window as any).__viewReady = 'highward'; (window as any).__city = city;
  const sound = highwardSound({ tram: () => tram, onBridge: (p) => brBox.containsPoint(new THREE.Vector3(p.x, p.y - eye + 0.3, p.z)) });
  // opening shot: 6 s from wide over the district down onto the plaza (tap skips); not for captures or set views
  (window as any).__intro = () => intro;
  let intro = q.has('shot') || q.has('at') || q.has('look') || q.has('nointro') ? 1 : 0;
  addEventListener('pointerdown', () => { intro = 1; }, { once: true });
  // a hero shot on the deck and the locomotive, not the island's hull: the fight's own opening starts inside the rim, so no phone shape shows the side of the island
  const wideFrom = (fightOn ? new THREE.Vector3(C.x + 44, 0, C.z - 42) : new THREE.Vector3(C.x - 120, 0, C.z + 95)).add(city.position); wideFrom.y = pos.y + (fightOn ? 15 : 45);
  const lookAtC = new THREE.Vector3(C.x - 6, 0, C.z - 36).add(city.position); lookAtC.y = pos.y - eye;   // aim first at the locomotive's station
  let introT0 = 0, lastU = 0, reg = 0, endT = 0, endV = 0, cutDone = false, begun = false; const endCam = new THREE.Vector3();
  /** the fight's frame: rules, camera, and the end: he cuts the bridge under you, and you watch yourself fall */
  function fightFrame(dtReal: number) {
    const f = fight!, a = arena!, waiting = intro < 1 || !!document.getElementById('hints');
    if (!waiting && !begun) { begun = true; f.showHud(true); void audio.music('spark', 0.55, 1.5); }
    if (!waiting) { const live = !a.over && f.dying < 0 && f.rewinding < 0, mv = live ? ctl.move(dtReal, 1.4 * (ctl.run ? 2.6 : 1)) : { x: 0, y: 0 }, s = Math.sin(ctl.yaw), c = Math.cos(ctl.yaw);
      pos.x += -s * mv.y + c * mv.x; pos.z += -c * mv.y - s * mv.x; f.update(dtReal); pos.y = a.ground() + eye; }
    a.tramNode = tramG;
    if (a.tram !== 'ride') for (const m of ropes) m.visible = false; else for (const m of ropes) m.visible = true;
    for (const d of dying) { d.t += dtReal / 5; d.u.uCut.value = Math.min(1, d.t); if (d.t >= 1) d.o.visible = false; }
    if (endT < 1.9) f.place(camera);
    if (a.over) { endT += dtReal; if (endT - dtReal <= 0.5 && endT > 0.5) f.say('YOU HURT HIM. NOBODY EVER HAS', 2.2);
      if (endT >= 1.9) { if (!cutDone) { cutDone = true; endCam.copy(camera.position); brG.visible = false; kick(1, 'rgba(255,217,160,.9)'); f.showHud(false); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: pos.x, y: pos.y, z: pos.z } })); }
        endV += 9.8 * dtReal; a.fallen += endV * dtReal; f.me.root.rotation.x = Math.min(1.35, (endT - 1.9) * 0.9); camera.position.copy(endCam); const b = f.me.root.position; camera.lookAt(b.x, b.y + 0.9, b.z);
        if (endT > 4.6 && !faded) { faded = true; dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['The Unturner cut the bridge.', 'You fell.', 'Nine thousand years.'], ms: 1400 } }));
          addEventListener('tw:faded', () => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'highward', outcome: f.outcome } })), { once: true }); } } }
    shake(camera, dtReal); if ((reg += dtReal) > 0.25) { reg = 0; shadows.register(f.group); }
  }
  const tickGlimpse = (dtReal: number) => { glT += dtReal; const a = glT < 0.25 ? glT / 0.25 : Math.max(0, 1 - (glT - 0.25) / 1.25); (gl.material as THREE.SpriteMaterial).opacity = a * (0.75 + 0.25 * Math.sin(glT * 47)) * 2.4 * unmakeGlow.value;
      gl.scale.set(0.9 * (1 + 0.15 * Math.sin(glT * 31)), 2.4, 1); if (glT > 1.5) { glT = -1; gl.visible = false; if (!fight && !glSaid && !powers.holding && fallT < 0) { glSaid = true; beat('Someone is standing outside time.'); } } };
  const flyIn = () => {
    if (intro < 1) {   // wall-clock timed (a slow phone still lands in 3.5 s); the aim point slides from the plaza onto the view ahead
      { const nowT = performance.now(); if (!introT0) introT0 = nowT; else if (nowT - lastU > 400) introT0 += nowT - lastU; lastU = nowT; } intro = Math.min(1, (performance.now() - introT0) / 3500); const u = intro * intro * (3 - 2 * intro);
      const ahead = pos.clone().add(new THREE.Vector3(0, 0, -30).applyQuaternion(camera.quaternion));
      camera.position.lerpVectors(wideFrom, pos, u); camera.lookAt(lookAtC.clone().lerp(ahead, u)); }
  };
  const finishFrame = (dtReal: number) => {
    terrain.update(new THREE.Vector3(pos.x, terrain.heightAt(pos.x, pos.z), pos.z));
    camera.updateMatrixWorld(); shadows.update();
    meter.update(renderer, look, scene, camera, sky.ev, dtReal, first); first = false; unmakeGlow.value = Math.pow(2, -look.exposureEv);
    if (fight) sound.update(dtReal, camera, pos, false);
  };
  function update(dtReal: number) {
    if (fight) { t += dtReal; for (const st of stations) st.un.update(dtReal); fitFieldCamera(camera); if (glT >= 0) tickGlimpse(dtReal); fightFrame(dtReal); flyIn(); finishFrame(dtReal); return; }
    powers.update(dtReal); look.hold = 1 - powers.scale; const dt = dtReal * powers.scale; t += dt;
    for (const st of stations) st.un.update(dt);
    if (every > 0 && stations.length && (cutT += dt) > Math.max(2.4, every - 0.7 * lost)) { cutT = 0; for (let k = 0; k < stations.length; k++) { const st = stations[(cutI + k) % stations.length]; if (st.un.unmake()) { cutI = (cutI + k + 1) % stations.length; lost++; if (lost === 1) glimpse(st.un); kick(0.35); beat(lost === 1 ? 'The locomotive is turning back into what came before it.' : lost === 2 ? 'Faster now. Something is cutting the city\u2019s threads.' : !heldOnce ? 'HOLD. Stop the cut before it takes everything.' : ''); break; } } } fitFieldCamera(camera);
    if (glT >= 0) tickGlimpse(dtReal);
    const mv = ctl.move(dtReal, fly ? 40 : 1.4 * (ctl.run ? 2.6 : 1));
    const f = new THREE.Vector3(-Math.sin(ctl.yaw), 0, -Math.cos(ctl.yaw)), r = new THREE.Vector3(-f.z, 0, f.x);
    const nx = pos.x + f.x * mv.y + r.x * mv.x, nz = pos.z + f.z * mv.y + r.z * mv.x;
    if (fly) { pos.x = nx; pos.z = nz; pos.y += mv.z; }
    else if (fallT < 0 && (mv.x || mv.y)) { const g = groundAt(nx, nz, pos.y - eye); if (g !== null && g < pos.y - eye + 0.45) { pos.x = nx; pos.z = nz; pos.y = g + eye; } }
    camera.position.copy(pos); camera.rotation.set(ctl.pitch, ctl.yaw, 0, 'YXZ'); shake(camera, dtReal);
    flyIn(); if (intro < 1 || document.getElementById('hints')) cutT = Math.min(cutT, every - 1);   // no cut while the intro or the first-visit hints are up (they block Hold)
    if ((lineT -= dtReal) < 0 || fallT >= 0) line.style.opacity = '0';   // the fall clears the story line (it showed through the end card)
    if (powers.holding && !heldSaid && fallT < 0) { heldSaid = true; beat(stations.some((st) => st.un.busy) ? 'Held. While you hold, nothing more is lost.' : 'Time stops for everyone but you.'); }
    if (heldSaid && !powers.holding && !bridgeSaid && lineT < 1) { bridgeSaid = true; beat('Cross the glass bridge to the other district before the city comes apart.'); }
    if (heldOnce && !crossed && !brBox.isEmpty() && intro >= 1) { const c = brBox.getCenter(new THREE.Vector3()); const d = Math.hypot(c.x - pos.x, c.z - pos.z) - (brBox.max.x - brBox.min.x) / 2;
      const p = new THREE.Vector3(brBox.min.x + 2, brBox.max.y + 3, (brBox.min.z + brBox.max.z) / 2).project(camera); const behind = p.z > 1, sx = behind ? -Math.sign(p.x || 1) : p.x, edge = behind || Math.abs(sx) > 0.6, cx = THREE.MathUtils.clamp(sx, -0.6, 0.6);
      pin.style.display = 'block'; pin.style.left = `${(cx * 0.5 + 0.5) * innerWidth}px`; pin.style.top = `${(-THREE.MathUtils.clamp(behind ? 0.2 : p.y, -0.5, 0.6) * 0.5 + 0.5) * innerHeight}px`;
      pin.innerHTML = `${edge && sx < 0 ? '\u2039 ' : ''}GLASS BRIDGE${edge && sx > 0 ? ' \u203a' : ''}<br><span style="font-size:11px;opacity:.8">${Math.max(0, Math.round(d / 5) * 5)} m</span>`; } else pin.style.display = 'none';
    if (powers.holding) heldOnce = true; if (brBox.containsPoint(new THREE.Vector3(pos.x, pos.y - eye + 0.3, pos.z)) && heldOnce) crossed = true; drawHud();
    // the prologue's end (engagement review): a few steps onto the bridge the Unturner cuts it. The deck shudders, drops
    // away, you fall, white-out, and the story flow carries you nine thousand years down into chapter 1 (src/ui/flow.ts).
    if (crossed && fallT < 0 && (onBr += dtReal) > 2.2) { fallT = 0; holdBtn.remove(); kick(1, '#ffd9a0'); dispatchEvent(new CustomEvent('tw:fx', { detail: { id: 'unmake', x: pos.x, y: pos.y, z: pos.z } })); }
    if (fallT >= 0) { fallT += dtReal;
      if (fallT < 0.9) { camera.position.x += (Math.random() - 0.5) * 0.12 * (1 - fallT); camera.position.y += (Math.random() - 0.5) * 0.12 * (1 - fallT); }
      else { fallV += 9.8 * dtReal; pos.y -= fallV * dtReal; ctl.pitch += (-1.0 - ctl.pitch) * Math.min(1, dtReal * 1.5); brG.visible = false;
        if (!faded) { faded = true; dispatchEvent(new CustomEvent('tw:fade', { detail: { lines: ['The Unturner cut the bridge.', 'You fell.', 'Nine thousand years.'], ms: 1400 } }));
          addEventListener('tw:faded', () => dispatchEvent(new CustomEvent('tw:complete', { detail: { id: 'highward' } })), { once: true }); } } }
    if (!fly) sound.update(dtReal, camera, pos, powers.holding);
    // the tram runs the rope out and back (4 min a round), hanger on the rope
    if (tram) { const u = 0.5 - 0.5 * Math.cos(t * Math.PI / 120); const p = ropeA.clone().lerp(ropeB, u); p.y -= tram.userData.hang; tram.position.copy(p); tram.rotation.y = -Math.atan2(ropeB.z - ropeA.z, ropeB.x - ropeA.x); }
    finishFrame(dtReal);
  }
  return { scene, camera, update };
}
