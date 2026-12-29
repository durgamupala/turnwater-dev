import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { HDRLoader } from 'three/examples/jsm/loaders/HDRLoader.js';
import { KTX2Loader } from 'three/examples/jsm/loaders/KTX2Loader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import type { Kit, Place, Use } from '../contract';
import { OPEN } from '../edges';
import { H, KITCHEN as K } from '../map';
import { kitchen as LIST } from '../things/kitchen';
import type { Thing } from '../things/list';
import { drape, type Cloth } from './kitchen_cloth';
import { fire, steam, water, type Live } from './kitchen_live';
import { Pane } from './kitchen_pane';
import { View } from './kitchen_view';
/* THE KITCHEN (part D). Shapes, pictures and light are made by tools/inch/kitchen (README there).
   Light: what bounces and what comes from the sky is worked out beforehand (one picture an hour). The sun of the morning and the lamp of the evening are real lights, so people and things throw shadows. */
const DIR = 'inch/kitchen/', f = H.floor, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
interface Mat { col?: string; nor?: string; arm?: string; tint?: [number, number, number]; rough?: number; metal?: number; metalmap?: number; emit?: [number, number, number]; power?: number }
interface Light { k: number; amb: Record<string, [number, number, number]>; mean: [number, number, number] }
/** how the page should light this room: strength of its own sky light on people, its sun, and where the sun stands (to the sun) */
export const ROOM_LIGHT = { S1: { bake: 5, out: 1.6, view: 2.4, sun: 3.4, sunColour: 0xffe2bd, span: 4.2, dir: [-0.2, 0.55, 1] as const, sky: 0.55 }, S4: { bake: 4, out: 4, view: 0, sun: 0, sunColour: 0, span: 4.2, dir: [0, 1, 0] as const, sky: 0.25 } };
export interface Kitchen extends Place {
  /** everything that can be done here now, without what belongs to the story */ uses: () => Use[];
  /** the shell comes through: glass flies, falls and lies still */ shatter: () => void; /** the glass as it lies afterwards */ broken: () => void;
  /** what a thing or a person in this room is lit by */ probe: THREE.Texture;
  /** how the page should light people and moving things in here: its sun, and the sky from `probe` */ light: (typeof ROOM_LIGHT)['S1'] | (typeof ROOM_LIGHT)['S4'];
  /** S1 only: garden, towns, hill and kite in the window, the street in the door. view.kite; view.hit() = the shell strikes the hill */ view: View | null;
  /** a slice less, true while there is any */ eat: () => boolean;
  /** 1 = the lamp burns as usual */ lamp: (k: number) => void;
  /** sounds the room wants: name, where, how loud. The page may read them each step */ sounds: { name: string; at: THREE.Vector3; volume: number }[];
}
const HOURS = { S1: 'morning', S4: 'evening' } as const;
/** things that turn or slide: axis, how far, and where one stands to use them */
const MOVES: Record<string, { turn?: number; slide?: [number, number, number]; at: [number, number, number]; both: string }> = {
  stove_door: { turn: 1.75, at: [11.5, f + 0.6, 8.8], both: 'iron' }, oven_door: { turn: -1.75, at: [11.5, f + 0.5, 9.15], both: 'iron' },
  drawer1: { slide: [-0.24, 0, 0], at: [14.36, f + 0.75, 9.98], both: 'drawer' }, drawer2: { slide: [-0.24, 0, 0], at: [14.36, f + 0.75, 10.4], both: 'drawer' }, drawer3: { slide: [-0.24, 0, 0], at: [14.36, f + 0.75, 10.82], both: 'drawer' },
  cupboard1: { turn: -1.7, at: [14.36, f + 0.4, 10.05], both: 'cupboard' }, cupboard2: { turn: 1.7, at: [14.36, f + 0.4, 10.75], both: 'cupboard' },
};
export async function make(kit: Kit): Promise<Kitchen> {
  const S = kit.scene === 'S4' ? 'S4' : 'S1', hour = HOURS[S], R = ROOM_LIGHT[S], root = new THREE.Group(); root.name = 'kitchen'; const trash: { dispose: () => void }[] = [], keep = <T extends { dispose: () => void }>(x: T) => { trash.push(x); return x; };
  const kt = new KTX2Loader().setTranscoderPath('basis/').detectSupport(kit.renderer), aniso = Math.min(8, kit.renderer.capabilities.getMaxAnisotropy());
  const [glb, tab, light, hdr] = await Promise.all([new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(DIR + 'room.glb'), fetch(DIR + 'materials.json').then((r) => r.json()) as Promise<Record<string, Mat>>, fetch(DIR + `light_${hour}.json`).then((r) => r.json()) as Promise<Light>, new HDRLoader().loadAsync(DIR + `probe_${hour}.hdr`)]);
  const pics = new Map<string, Promise<THREE.Texture>>(), pic = (n: string, wrap = true) => { let p = pics.get(n); if (!p) { p = kt.loadAsync(DIR + n + '.ktx2').then((t) => { t.wrapS = t.wrapT = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping; t.anisotropy = aniso; return keep(t); }); pics.set(n, p); } return p; };
  const lit = await pic(`light_${hour}`, false); lit.channel = 1; lit.colorSpace = THREE.NoColorSpace; lit.anisotropy = 1;
  hdr.mapping = THREE.EquirectangularReflectionMapping; const pm = new THREE.PMREMGenerator(kit.renderer), env = pm.fromEquirectangular(hdr); pm.dispose(); hdr.dispose(); keep(env); const probe = env.texture;
  // ---- materials. Still things read their light from the picture; loose ones from what the room looks like, as bright as it is where they are
  const mats = new Map<string, THREE.MeshStandardMaterial>(), used = new Set(glb.scene.children.flatMap((o) => { const l: string[] = []; o.traverse((q) => { const m = (q as THREE.Mesh).material as THREE.Material | undefined; if (m) l.push(m.name); }); return l; }));
  const hidden = new Set(LIST.filter((t) => t.in && !t.in.includes(S)).map((t) => t.id)), base = new Map<string, THREE.MeshStandardMaterial>();
  await Promise.all([...used, 'linen', 'gingham', 'iron'].map(async (n) => { const d = tab[n] ?? {}, m = keep(new THREE.MeshStandardMaterial({ name: n, roughness: d.arm ? 1 : d.rough ?? 0.7, metalness: d.metalmap ? 1 : d.metal ?? 0 })); base.set(n, m); if (d.tint) m.color.setRGB(...d.tint); if (d.emit) { m.emissive.setRGB(...d.emit); m.emissiveIntensity = (d.power ?? 1) * 0.35; } const [c, no, a] = await Promise.all([d.col ? pic(d.col) : null, d.nor ? pic(d.nor) : null, d.arm ? pic(d.arm) : null]); if (c) m.map = c; if (no) m.normalMap = no; if (a) { m.roughnessMap = a; if (d.metalmap) m.metalnessMap = a; } m.envMap = probe; }));
  const uBake = { value: R.bake * light.k * Math.PI }, uMean = Math.max(1e-4, (light.mean[0] + light.mean[1] + light.mean[2]) / 3);
  const uOut = { value: R.out * light.k * Math.PI }, inRoom = (m: THREE.MeshStandardMaterial, still: boolean, amb?: [number, number, number], out = false, each = false) => { // the page's own sky light belongs to the open air: in here it is left out
    const uAmb = { value: amb ? V(...amb).divideScalar(uMean) : V(1, 1, 1) }; m.envMapIntensity = R.bake;
    m.onBeforeCompile = (s) => { s.uniforms.uBake = out ? uOut : uBake; s.uniforms.uAmb = uAmb;
      const begin = THREE.ShaderChunk.lights_fragment_begin.replace('getAmbientLightIrradiance( ambientLightColor )', 'vec3( 0.0 )').replace(/#if \( NUM_HEMI_LIGHTS > 0 \)[\s\S]*?#pragma unroll_loop_end\s*#endif/, '');
      let maps = THREE.ShaderChunk.lights_fragment_maps;
      if (still) maps = maps.replace('vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapIntensity;', 'vec3 lightMapIrradiance = lightMapTexel.rgb * lightMapTexel.rgb * lightMapTexel.rgb * uBake; float shade = clamp( dot( lightMapIrradiance, vec3( 0.333 ) ) / ' + (uMean * R.bake * Math.PI).toExponential(4) + ', 0.0, 1.6 );').replace(/iblIrradiance \+= getIBLIrradiance\( geometryNormal \);/, '').replace(/(radiance \+= getIBLRadiance\([^;]*;)/, '$1\n radiance *= shade * 0.32;');
      else maps = maps.replace(/iblIrradiance \+= getIBLIrradiance\( geometryNormal \);/, 'vec3 iblA = getIBLIrradiance( geometryNormal ), iblB = getIBLIrradiance( - geometryNormal ); iblIrradiance += mix( 0.5 * ( iblA + iblB ), iblA, 0.45 ) * uAmb;').replace(/(radiance \+= getIBLRadiance\([^;]*;)/, '$1\n radiance *= dot( uAmb, vec3( 0.333 ) ) * 0.8;');
      if (each) { s.vertexShader = 'attribute vec3 amb; varying vec3 uAmb;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\n uAmb = amb;'); } s.fragmentShader = `uniform float uBake; ${each ? 'varying' : 'uniform'} vec3 uAmb;\n` + s.fragmentShader.replace('#include <lights_fragment_begin>', begin).replace('#include <lights_fragment_maps>', maps); };
    m.customProgramCacheKey = () => (each ? 'k2' : still ? 'k1' : 'k0'); };
  const mat = (n: string, id: string, still: boolean) => { const key = still && id !== 'doorstep' ? n : `${n}|${id}`; let m = mats.get(key); if (!m) { m = keep(base.get(n)!.clone()); m.name = n; m.side = THREE.FrontSide; if (n === 'flame') { m = keep(new THREE.MeshBasicMaterial({ color: new THREE.Color(5, 2.9, 1.1) })) as unknown as THREE.MeshStandardMaterial; } else if (n === 'glass') { m = keep(new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.04, transparent: true, opacity: 0.16, envMap: probe, envMapIntensity: R.bake * 2.2, depthWrite: false })); } else { if (still) { m.lightMap = lit; } inRoom(m, still, light.amb[id], id === 'doorstep'); if (n === 'shell') m.envMapIntensity *= 0.3; if (id === 'front_door') m.color.multiplyScalar(0.72); } mats.set(key, m); } return m; };
  // ---- shapes. Still ones are drawn together, one call for each material; every one keeps its own name and shape for the checks
  const parts = new Map<string, { id: string; g: THREE.BufferGeometry }[]>(), things = new Map<string, THREE.Object3D>(), nodes = [...glb.scene.children]; glb.scene.updateMatrixWorld(true);
  const meshes = (o: THREE.Object3D) => { const l: THREE.Mesh[] = []; o.traverse((q) => { if ((q as THREE.Mesh).isMesh) l.push(q as THREE.Mesh); }); return l; };
  const wide = (g: THREE.BufferGeometry) => { for (const [n, a] of Object.entries(g.attributes)) if (!((a as THREE.BufferAttribute).array instanceof Float32Array) || (a as THREE.InterleavedBufferAttribute).isInterleavedBufferAttribute) { const o = new Float32Array(a.count * a.itemSize); for (let i = 0; i < a.count; i++) for (let k = 0; k < a.itemSize; k++) o[i * a.itemSize + k] = a.getComponent(i, k); g.setAttribute(n, new THREE.BufferAttribute(o, a.itemSize)); } return g; };
  for (const o of nodes) {
    const id = o.name; if (hidden.has(id) || S === 'S4' && /^slice/.test(id) || S === 'S4' && id === 'shell') continue;
    if ((o.userData as { lit?: number }).lit === 1) { for (const m of meshes(o)) { const n = (m.material as THREE.Material).name, g = wide(m.geometry.clone()).applyMatrix4(m.matrixWorld); const pk = id === 'doorstep' ? n + '|doorstep' : n; if (!parts.has(pk)) parts.set(pk, []); parts.get(pk)!.push({ id, g }); } continue; }
    const h = new THREE.Group(); h.name = id; h.position.copy(o.position); for (const m of meshes(o)) { const g = keep(wide(m.geometry.clone())), rel = new THREE.Matrix4().copy(o.matrixWorld).invert().multiply(m.matrixWorld); g.applyMatrix4(rel); const q = new THREE.Mesh(g, mat((m.material as THREE.Material).name, id, false)); q.castShadow = !/glass|flame|^lamp$|knob|tap_cross|drawer|cupboard/.test(id); q.receiveShadow = !/glass|flame/.test(id); h.add(q); } root.add(h); things.set(id, h);
  }
  const ids = new Map<string, THREE.Object3D>();
  const solid: THREE.BufferGeometry[] = [];
  for (const [n, l] of parts) { const g = keep(mergeGeometries(l.map((p) => p.g))!), m = new THREE.Mesh(g, mat(n.split('|')[0], n.split('|')[1] ?? '', true)); m.name = 'still_' + n; m.receiveShadow = true; m.frustumCulled = false; if (n.endsWith('|doorstep')) { const o = new THREE.Group(); o.name = 'doorstep'; m.name = 'part_doorstep'; o.add(m); root.add(o); things.set('doorstep', o); continue; } root.add(m); if (!/floor|ceiling|doorstep|china|bowlblue|dial|ember|jet|grille/.test(n)) solid.push(g); let at = 0; for (const p of l) { const c = p.g.index!.count, q = keep(new THREE.BufferGeometry()); for (const [k, a] of Object.entries(g.attributes)) q.setAttribute(k, a); q.setIndex(g.index); q.setDrawRange(at, c); p.g.computeBoundingBox(); p.g.computeBoundingSphere(); q.boundingBox = p.g.boundingBox; q.boundingSphere = p.g.boundingSphere; at += c; const s = new THREE.Mesh(q, m.material); s.name = 'part_' + p.id; s.layers.set(31); s.userData.still = true; let o = ids.get(p.id); if (!o) { o = new THREE.Group(); o.name = p.id; ids.set(p.id, o); root.add(o); things.set(p.id, o); } o.add(s); p.g.dispose(); } }
  for (const o of nodes) for (const m of meshes(o)) { m.geometry.dispose(); (m.material as THREE.Material).dispose(); }
  // every still shadow in one drawing
  { const g = keep(mergeGeometries(solid.map((q) => { const o = new THREE.BufferGeometry(); o.setAttribute('position', q.attributes.position); o.setIndex(q.index); return o; }))!), m = new THREE.Mesh(g, keep(new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }))); m.name = 'still_shadows'; m.castShadow = true; m.frustumCulled = false; root.add(m); }
  // drawers and doors of the furniture: while all are shut they are drawn together, and what is inside is not drawn
  const doors = Object.keys(MOVES).map((id) => things.get(id)!), shut = new THREE.Group(); shut.name = 'shut_together'; root.add(shut); { const by = new Map<string, THREE.BufferGeometry[]>(), inside = /oak|steel|linen|wax|grille/; for (const o of doors) for (const c of o.children as THREE.Mesh[]) { const n = (c.material as THREE.Material).name; if (/^drawer/.test(o.name) && inside.test(n)) continue; const g = c.geometry.clone(); g.translate(o.position.x, o.position.y, o.position.z); const a = V(...(light.amb[o.name] ?? light.mean)).divideScalar(uMean), q = new Float32Array(g.attributes.position.count * 3); for (let i = 0; i < q.length; i += 3) a.toArray(q, i); g.setAttribute('amb', new THREE.BufferAttribute(q, 3)); if (!by.has(n)) by.set(n, []); by.get(n)!.push(g); } for (const [n, l] of by) { const m = keep(base.get(n)!.clone()); m.name = n; inRoom(m, false, undefined, false, true); const q = new THREE.Mesh(keep(mergeGeometries(l)!), m); for (const g of l) g.dispose(); q.name = 'shut_' + n; q.receiveShadow = true; shut.add(q); } }
  const together = (on: boolean) => { shut.visible = on; for (const o of doors) for (const c of o.children) c.visible = !on; };
  // things in the hand have their zero in the middle, as the grey ones have
  const T = new Map<string, Thing>(LIST.map((t) => [t.id, t])); for (const id of ['kettle', 'cup', 'bowl1', 'bowl2', 'bowl3', 'bowl4', 'plate', 'board', 'bread', 'knife', 'kitchen_soup', 'broom']) { const o = things.get(id), t = T.get(id); if (!o || !t) continue; for (const c of o.children) (c as THREE.Mesh).geometry.translate(0, -t.size[1] / 2, 0); o.position.y += t.size[1] / 2; }
  // ---- the lamp and its light
  const lamp = things.get('lamp')!, inLamp = (o: THREE.Object3D | undefined) => { if (o) lamp.attach(o); }; inLamp(things.get('lamp_glass')); let flame = things.get('lamp_flame'); if (S === 'S4') inLamp(flame); else if (flame) { flame.removeFromParent(); flame = undefined; } let burn = 1; const lights: THREE.Light[] = [];
  if (S === 'S4') { const down = new THREE.SpotLight(new THREE.Color(1, 0.68, 0.38), 26, 12, 1.36, 0.75, 2); down.position.set(0, -0.62, 0); down.target.position.set(0, -2.7, 0); down.castShadow = true; down.shadow.mapSize.set(2048, 2048); down.shadow.camera.near = 0.1; down.shadow.bias = -0.0008; down.shadow.normalBias = 0.012; down.shadow.radius = 3; lamp.add(down, down.target); lights.push(down); }
  // ---- cloth
  const cloths: { id: string; c: Cloth; k: number; to: number }[] = []; const hang = async (id: string, m: string, c: Cloth) => { const q = new THREE.Mesh(keep(c.geometry), mat(m, id, false)); q.material.side = THREE.DoubleSide; q.name = 'part_' + id; q.castShadow = q.receiveShadow = true; const o = new THREE.Group(); o.name = id; o.add(q); root.add(o); things.set(id, o); cloths.push({ id, c, k: 0, to: 0 }); };
  await hang('curtain_left', 'gingham', drape({ x: 11.46, z: 12.57, y0: f + 0.83, y1: f + 2.318, shut: 0.95, open: 0.28, long: 1.25, side: 1, folds: 7, depth: 0.045 })); await hang('curtain_right', 'gingham', drape({ x: 13.34, z: 12.57, y0: f + 0.83, y1: f + 2.318, shut: 0.95, open: 0.28, long: 1.25, side: -1, folds: 7, depth: 0.045 })); await hang('curtain', 'linen', drape({ x: 13.25, z: 8.7, y0: f + 0.3, y1: f + 2.09, shut: 1.54, open: 0.3, long: 2.0, side: 1, folds: 11, depth: 0.038 }));
  { const g = keep(new THREE.CylinderGeometry(0.009, 0.009, 1.6, 10)); g.rotateZ(Math.PI / 2); const r = new THREE.Mesh(g, mat('iron', 'curtain', false)); r.position.set(14.0, f + 2.105, 8.7); r.name = 'curtain_pole'; root.add(r); }
  // ---- what lives: fire, steam, water
  const flames = fire(V(11.18, f + 0.515, 8.8)), pour = water(V(11.025, 0, 12.3), f + 1.062, f + 0.683), smoke = steam(), live: Live[] = [flames, pour, smoke]; for (const l of live) { root.add(l.root); trash.push(l); }
  const glow = new THREE.PointLight(0xff9a50, 0, 2.6, 2); glow.position.set(11.5, f + 0.62, 8.8); root.add(glow);
  // ---- the pane
  const pane = await Pane.load(DIR + 'pane.bin', DIR + 'pane.json', probe, R.bake); root.add(pane.root); trash.push(pane); things.set('window_glass', pane.root); if (S !== 'S1') pane.root.visible = false;
  // ---- what is outside, and dark boards behind the walls, so that no light comes through a crack
  const view = S === 'S1' ? await View.load((n) => pic(n, false), DIR, R.view) : null; if (view) { root.add(view.root); trash.push(view); }
  { const [x0, x1, z0, z1] = K.room, e = 0.05, a = x0 - e, b = x1 + e, c = z0 - e, d = z1 + e, lo = f - e, hi = f + H.room + e, w = K.window, o = K.door, l: number[] = [], q = (...p: [number, number, number][]) => l.push(...p[0], ...p[1], ...p[2], ...p[0], ...p[2], ...p[3]), zwall = (z: number, h: [number, number, number, number]) => { q([a, lo, z], [h[0], lo, z], [h[0], hi, z], [a, hi, z]); q([h[1], lo, z], [b, lo, z], [b, hi, z], [h[1], hi, z]); q([h[0], h[3], z], [h[1], h[3], z], [h[1], hi, z], [h[0], hi, z]); q([h[0], lo, z], [h[1], lo, z], [h[1], h[2], z], [h[0], h[2], z]); }; q([a, lo, c], [a, lo, d], [a, hi, d], [a, hi, c]); q([b, lo, c], [b, lo, d], [b, hi, d], [b, hi, c]); q([a, lo, c], [b, lo, c], [b, lo, d], [a, lo, d]); q([a, hi, c], [b, hi, c], [b, hi, d], [a, hi, d]); zwall(d, [w.x - w.w / 2 - 0.03, w.x + w.w / 2 + 0.03, f + w.y0 - 0.05, f + w.y1 + 0.03]); zwall(c, [o.x - o.w / 2 - 0.03, o.x + o.w / 2 + 0.03, lo + 0.001, f + o.h + 0.03]); const g = keep(new THREE.BufferGeometry()); g.setAttribute('position', new THREE.Float32BufferAttribute(l, 3)); const m = new THREE.Mesh(g, keep(new THREE.MeshBasicMaterial({ color: 0x0b0a08, side: THREE.DoubleSide }))); m.name = 'behind_walls'; m.castShadow = true; root.add(m); }
  // ---- a soft shade under what stands on the table or the stove
  const discs = ['cup', 'bowl1', 'bowl2', 'bowl3', 'bowl4', 'plate', 'kettle', 'kitchen_soup', 'board', 'bread'].filter((i) => things.has(i)), shade = keep(new THREE.PlaneGeometry(1, 1)); shade.rotateX(-Math.PI / 2); const dark = keep(new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, vertexShader: 'varying vec2 u; varying float a; attribute float k; void main(){ u = uv * 2.0 - 1.0; a = k; gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( position, 1.0 ); }', fragmentShader: 'varying vec2 u; varying float a; void main(){ float r = length( u ); gl_FragColor = vec4( 0.0, 0.0, 0.0, a * smoothstep( 1.0, 0.35, r ) ); }' })), under = new THREE.InstancedMesh(shade, dark, discs.length), kd = new THREE.InstancedBufferAttribute(new Float32Array(discs.length), 1); shade.setAttribute('k', kd); under.name = 'shade_under'; under.frustumCulled = false; root.add(under); trash.push(under);
  const M = new THREE.Matrix4(), tops = (x: number, z: number) => (Math.abs(x - 12.4) < 0.4 && Math.abs(z - 10.6) < 0.75 ? f + 0.75 : x < 11.5 && z > 8.6 && z < 9.4 ? f + 0.85 : f);
  const under_ = () => { discs.forEach((id, i) => { const o = things.get(id)!, t = T.get(id)!, y = tops(o.position.x, o.position.z), up = o.position.y - t.size[1] / 2 - y, on = id === 'bread' ? 0 : o.visible && o.parent === root ? Math.max(0, 1 - Math.max(0, up) / 0.12) : 0, w = 1.42; M.makeScale(t.size[0] * w, 1, t.size[2] * w); M.setPosition(o.position.x, y + 0.0012, o.position.z); under.setMatrixAt(i, M); kd.setX(i, 0.5 * on); }); under.instanceMatrix.needsUpdate = kd.needsUpdate = true; };
  // ---- how things are used
  const at = new Map<string, number>(), want = new Map<string, number>(), zero = new Map<string, THREE.Vector3>(); for (const id of Object.keys(MOVES)) { at.set(id, 0); want.set(id, 0); zero.set(id, things.get(id)!.position.clone()); } let tap = 0, tapTo = 0, door = S === 'S4' ? 1 : 0, doorTo = door, bites = 0, off = false; const kettle = things.get('kettle')!, home = kettle.position.clone(), putTo = kettle.position.clone(), sounds: Kitchen['sounds'] = [], bread = things.get('bread'), slices = ['slice2', 'slice1'].map((i) => things.get(i));
  const setDoor = (k: number) => { const o = things.get('front_door'); if (o) o.rotation.y = k * OPEN; }; setDoor(door);
  let step1 = true; const step = (dt: number) => {
    const ease = (a: number, b: number, v: number) => a + Math.sign(b - a) * Math.min(Math.abs(b - a), dt * v), soft = (k: number) => k * k * (3 - 2 * k);
    for (const [id, m] of Object.entries(MOVES)) { const k = ease(at.get(id)!, want.get(id)!, 1.9); at.set(id, k); const o = things.get(id)!, e = soft(k); if (m.turn) o.rotation.y = m.turn * e; if (m.slide) o.position.copy(zero.get(id)!).add(V(...m.slide).multiplyScalar(e)); }
    { const on = [...at.values()].every((k) => k === 0); if (on !== shut.visible || step1) { step1 = false; together(on); } }
    if (door !== doorTo) { door = ease(door, doorTo, 1.5); setDoor(soft(door)); }
    for (const c of cloths) if (c.k !== c.to) { c.k = ease(c.k, c.to, 1.1); c.c.set(soft(c.k)); }
    tap = ease(tap, tapTo, 2.5); const cross = things.get('tap_cross'); if (cross) cross.rotation.y = tap * 2.6; pour.set(tap); const fk = at.get('stove_door')!; flames.set(fk > 0.02 ? 1 : 0.0); glow.intensity = fk * (0.5 + 0.14 * Math.sin(kit.now() * 11) * Math.sin(kit.now() * 7.3)); kettle.position.lerp(putTo, Math.min(1, dt * 7)); const hot = kettle.position.distanceTo(home) < 0.05; smoke.root.position.set(kettle.position.x + 0.108, kettle.position.y + 0.012, kettle.position.z); smoke.set(hot ? 1 : 0.15);
    for (const l of lights) l.intensity = 26 * burn * (1 + 0.012 * Math.sin(kit.now() * 9.1) + 0.01 * Math.sin(kit.now() * 23)); for (const l of live) l.step(kit.now()); pane.step(dt); view?.step(dt); under_();
    sounds.length = 0; if (hot) sounds.push({ name: 'kettle', at: kettle.position, volume: 0.4 }); if (tap > 0.02) sounds.push({ name: 'tap', at: V(11.05, f + 0.8, 12.3), volume: tap }); sounds.push({ name: 'fire', at: V(11.3, f + 0.6, 8.8), volume: 0.12 + 0.3 * fk });
  };
  const near = (id: string, deed: Use['deed'], p: [number, number, number], act: () => void, reach = 1.15, on = () => true): Use => ({ id, deed, at: V(...p), reach, root: things.get(id), on, act });
  const uses = (): Use[] => [
    ...Object.entries(MOVES).map(([id, m]) => near(id, want.get(id) ? 'CLOSE' : 'OPEN', m.at, () => want.set(id, want.get(id) ? 0 : 1), 1.0)),
    near('sink', tapTo ? 'CLOSE' : 'OPEN', [11.1, f + 1.05, 12.3], () => { tapTo = tapTo ? 0 : 1; }), ...cloths.map((c) => near(c.id, c.to ? 'OPEN' : 'CLOSE', [c.id === 'curtain' ? 13.4 : c.id === 'curtain_left' ? 11.6 : 13.2, f + 1.3, c.id === 'curtain' ? 8.75 : 12.5], () => { c.to = c.to ? 0 : 1; }, 0.95)),
    near('kettle', off ? 'PUT' : 'TAKE', off ? [putTo.x, f + 0.9, putTo.z] : [11.27, f + 1, 9.15], () => { off = !off; if (off) putTo.set(12.2, f + 0.75 + 0.11, 10.98); else putTo.copy(home); }, 1.3), ...(bread ? [near('bread', 'EAT', [12.4, f + 0.8, 10.02], () => { eat(); }, 1.1, () => bites < 4)] : []),
  ];
  const eat = () => { if (bites >= 4) return false; const s = slices[bites]; if (s) s.visible = false; bites++; return true; };
  root.updateMatrixWorld(true); for (const c of cloths) c.c.set(0); step(0); kt.dispose();
  return { root, probe, light: R, sounds, view, uses, eat, step, shatter: () => pane.go(), broken: () => pane.end(), lamp: (k) => { burn = k; if (flame) flame.visible = k > 0.05; },
    open: (id, k) => { if (id === 'front_door') doorTo = k; else if (id in MOVES) want.set(id, k); else { const c = cloths.find((q) => q.id === id); if (c) c.to = 1 - k; } },
    free: () => { root.removeFromParent(); for (const l of lights) l.dispose(); glow.dispose(); for (const x of trash) x.dispose(); trash.length = 0; } };
}
void K;
