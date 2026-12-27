import * as THREE from 'three';
import { indoor, INDOOR } from './indoor';

/* The kitchen table, laid: scanned cups, plates, teapot, bread, pears and flowers on a cloth that fell over the table by itself, and the
   bed of embers in the hearth. You stand close to these, so their light is not added up by formula like the rest of the room: it was
   worked out for this table alone, with every shade where one thing touches another, once for the morning and once for the evening.
   That is also the cheap way: a picture is read where the rest of the room adds up seven windows and three lamps for every point.
   Made by tools/game/kitchen_table (README there). House frame, metres. */
type N = Record<string, THREE.Object3D>; type Part = { name: string; nv: number; ni: number; at: number[] };
interface Head { parts: Part[]; cup: [number, number, number]; /** how high the cloth lies */ top: number; /** where eggs lie on the first plate */ well: number }
const DIR = 'next/home/table/';
/** which light: 0 morning, 1 evening; and how strong each is, window light and lamp light apart */
const uEve = { value: 0 }, uK = { value: 13 };
const MORNING = 6.87, EVENING = 1.8;

const strong = () => { const c = INDOOR.uPc.value[0]; uK.value = uEve.value ? EVENING : MORNING * (0.3 * c.r + 0.6 * c.g + 0.1 * c.b) * INDOOR.uDay.value; };
/** the light on `m` comes from the pictures (or, for flowers, from each corner), not from the room's formula */
function own(m: THREE.MeshStandardMaterial, kind: 'cloth' | 'ware' | 'flowers', lit: { value: THREE.Texture | null } | null) {
  indoor(m, 0); m.userData.calm = true; /* its colours are right already */ const was = m.onBeforeCompile.bind(m), key = m.customProgramCacheKey.bind(m), leaf = kind === 'flowers';
  m.onBeforeCompile = (s, r) => { was(s, r); Object.assign(s.uniforms, { tLit: lit ?? { value: null }, uEve, uK });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute float gloss; varying vec2 vLit; varying float vGloss; ${leaf ? 'attribute vec3 lit0, lit1; varying vec3 vLight; uniform float uEve;' : ''}`).replace('#include <project_vertex>', `vLit = uv; vGloss = gloss; ${leaf ? 'vLight = mix(lit0, lit1, uEve);' : ''}\n#include <project_vertex>`);
    let f = s.fragmentShader.replace('#include <common>', `#include <common>\nvarying vec2 vLit; varying float vGloss; uniform sampler2D tLit; uniform float uK; ${leaf ? 'varying vec3 vLight;' : ''}`);
    /* the wear of a lived-in room is in the scans already; the cloth gets its hem */
    f = f.replace(/\{ \/\* nothing in a house[\s\S]*?low \* 0\.75\); \}/, kind !== 'cloth' ? '' : `{ vec2 h = min(vLit, 1.0 - vLit) * vec2(2.06, 1.36); float e = min(h.x, h.y), stitch = smoothstep(0.0011, 0.0004, abs(e - 0.0135)) * step(0.35, fract((h.x < h.y ? vLit.y * 1.36 : vLit.x * 2.06) / 0.0042)), fold = smoothstep(0.0008, 0.0, abs(e - 0.0155)); diffuseColor.rgb *= 1.0 - 0.35 * fold; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.62, 0.60, 0.55), stitch * 0.7) * (e < 0.0155 ? 0.93 : 1.0); diffuseColor.rgb *= 0.93 + 0.10 * inN(vIn * 3.1) + 0.05 * inN(vIn * 11.0 + 5.0); }`);
    if (kind === 'ware') f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = vGloss;');
    f = f.replace(/iblIrradiance = roomLight[\s\S]*?\* occ;\s*#ifdef/, `vec3 el = ${leaf ? 'vLight' : 'texture2D(tLit, vLit).rgb'}; el = el * el * el * 2.0 * uK;
      ${kind === 'cloth' ? '{ vec3 up = normalize((viewMatrix * vec4(-0.5, 0.8, -0.2, 0.0)).xyz); el *= clamp(1.0 + 0.9 * (dot(geometryNormal, up) - dot(normalize(vNormal), up)), 0.3, 1.7); }' : ''}
      iblIrradiance = el; reflectedLight.directDiffuse = vec3(0.0); reflectedLight.directSpecular = vec3(0.0);
${kind === 'ware' ? `{ float e = smoothstep(0.75, 0.35, vGloss), seen = clamp(dot(el, vec3(0.3, 0.6, 0.1)) / 1.2, 0.15, 1.0); vec3 room = (uAmb * uDay * 1.4 + uLc[0] * 0.03) * (0.45 + 0.75 * smoothstep(-0.4, 0.9, wr.y)); radiance = e > 0.0 ? (roomMirror(vIn, wr, material.roughness) + room) * e * seen : vec3(0.0); }` : 'radiance = vec3(0.0);'}
      #ifdef`); s.fragmentShader = f; };
  m.customProgramCacheKey = () => key() + '|laid ' + kind; return m;
}

/** thin glass, or still water: seen at its edges and where a window shines in it */
function clear(a: number) { const m = indoor(new THREE.MeshStandardMaterial({ color: 0xe8f0ee, roughness: 0.05, transparent: true, depthWrite: false }), 0), was = m.onBeforeCompile.bind(m);
  m.onBeforeCompile = (s, r) => { was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <opaque_fragment>', `{ float edge = pow(1.0 - abs(dot(normalize(vNormal), normalize(vViewPosition))), 3.0), shine = dot(totalSpecular, vec3(0.33)); diffuseColor.a = clamp(${a.toFixed(3)} + ${(a * 7).toFixed(3)} * edge + shine * 0.6, 0.0, 0.85); }\n#include <opaque_fragment>`); }; m.customProgramCacheKey = () => 'clear' + a; return m; }

/** lays the table and puts the embers under the filmed flames. `I`, `NN`: the furniture and its parts */
export async function laidTable(tl: THREE.TextureLoader, root: THREE.Object3D, I: N, NN: N, fire: { value: number }) {
  const pic = (f: string, srgb = false, rep = false) => { const t = tl.load(`${DIR}${f}.webp`); if (srgb) t.colorSpace = THREE.SRGBColorSpace; if (rep) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
  /* only the light of this hour is kept: the other one is fetched when the hour turns, and takes its place once it is there */
  const lit = { cloth: { value: null as THREE.Texture | null }, things: { value: null as THREE.Texture | null } }; let now = -1; const turn = (dusk: number) => { if (now === dusk) return; now = dusk; const set = () => { uEve.value = dusk; strong(); };
    return Promise.all((['cloth', 'things'] as const).map((k) => tl.loadAsync(`${DIR}${k}_${dusk ? 'evening' : 'morning'}_n.webp`))).then((T) => { if (now !== dusk) { T.forEach((t) => t.dispose()); return; } T.forEach((t, i) => { const u = lit[(['cloth', 'things'] as const)[i]]; u.value?.dispose(); u.value = t; }); set(); }); };
  const bin = await (await fetch(DIR + 'table.bin')).arrayBuffer(), n = new Uint32Array(bin, 0, 1)[0], head = JSON.parse(new TextDecoder().decode(new Uint8Array(bin, 4, n)).trim()) as Head, o0 = 4 + n;
  const shape = (name: string) => { const p = head.parts.find((q) => q.name === name)!, g = new THREE.BufferGeometry(), at = p.at.map((a) => a + o0), nv = p.nv, wide = new Int8Array(bin, at[1], nv * 4), gl = new Float32Array(nv);
    for (let i = 0; i < nv; i++) gl[i] = wide[i * 4 + 3] / 127; g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(bin.slice(at[0], at[0] + nv * 12)), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(wide), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(bin.slice(at[2], at[2] + nv * 4)), 2, true)); g.setAttribute('gloss', new THREE.BufferAttribute(gl, 1));
    if (at.length > 4) { g.setAttribute('lit0', new THREE.BufferAttribute(new Uint8Array(bin.slice(at[3], at[3] + nv * 4)), 4, true)); g.setAttribute('lit1', new THREE.BufferAttribute(new Uint8Array(bin.slice(at[4], at[4] + nv * 4)), 4, true)); }
    const ix = at[at.length - 1]; g.setIndex(new THREE.BufferAttribute(new Uint16Array(bin.slice(ix, ix + p.ni * 2)), 1)); return g; };
  const add = (name: string, m: THREE.Material, to = root) => { const o = new THREE.Mesh(shape(name), m); o.name = 'laid_' + name; o.receiveShadow = true; to.add(o); return o; }, std = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial(o);
  const check = pic('check_d', true, true), bend = pic('check_n', false, true), M = new THREE.Matrix3().set(2.06 / 0.62, 0, 0, 0, 1.36 / 0.62, 0, 0, 0, 1); for (const t of [check, bend]) { t.matrixAutoUpdate = false; t.matrix.copy(M); }
  const cloth = add('cloth', own(std({ map: check, normalMap: bend, normalScale: new THREE.Vector2(1.2, 1.2), roughness: 1, side: THREE.DoubleSide }), 'cloth', lit.cloth)); cloth.castShadow = true; cloth.name = 'tablecloth';
  const ware = own(std({ map: pic('things_d', true), roughness: 1 }), 'ware', lit.things); add('things', ware);
  add('flowers', own(std({ map: pic('flowers_d', true), roughness: 0.6, alphaTest: 0.5, side: THREE.DoubleSide }), 'flowers', null));
  // the places the hands know, now under the new things: he eats from the first plate and drinks from the first cup
  const T = I.table, place = (n: string, x: number, y: number, z: number, bare: boolean) => { const o = NN[n]; if (!o) return; if (bare) for (const c of [...o.children]) if ((c as THREE.Mesh).isMesh || /__m$/.test(c.name)) c.removeFromParent(); root.updateMatrixWorld(true); o.position.copy(T.worldToLocal(root.localToWorld(new THREE.Vector3(x, y, z)))); };
  place('dining_table_c_plate0', -1.75, head.well - 0.0135, 0.70, true); place('dining_table_c_plate1', -2.65, head.well - 0.0135, 0.70, true); place('dining_table_c_glass0', -1.93, head.top, 0.86, false); for (const n of ['dining_table_c_glass0', 'dining_table_c_glass1']) NN[n]?.traverse((o) => { const m = o as THREE.Mesh; if (!m.isMesh) return; if (!/pressed glass/.test((m.material as THREE.Material).name)) { m.material = clear(0.02); return; } m.material = clear(0.05); });
  place('dining_table_c_glass1', -2.81, head.top, 0.86, false); place('dining_table_c_cutlery1', -2.65, head.top, 0.70, false);
  place('dining_table_c_mug', ...head.cup, true); { const g = NN.dining_table_c_mug, c = add('cup', ware); c.position.set(...head.cup); root.updateMatrixWorld(true); g?.attach(c); }
  // the embers: a picture lying on the shape of the logs and the grate, dark when the fire is out
  { const b = await (await fetch(DIR + 'hearth.bin')).arrayBuffer(), [nv, ni] = new Uint32Array(b, 0, 2), g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(b, 8, nv * 3), 3)); g.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(b, 8 + nv * 12, nv * 2), 2, true)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(b, 8 + nv * 16, ni), 1));
    const m = new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, uniforms: { t: { value: pic('hearth_d', true) }, uEve, k: fire, uK }, vertexShader: 'varying vec2 u; void main(){ u = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform sampler2D t; uniform float uEve, k, uK; varying vec2 u; void main(){ vec3 c = texture2D(t, u).rgb; vec2 e = min(u, 1.0 - u); float a = smoothstep(0.0, 0.09, min(e.x, e.y)) * smoothstep(0.815, 0.775, u.y) * smoothstep(0.90, 0.86, u.x), hot = smoothstep(0.05, 0.35, c.r - c.b); /* bricks and logs by the room's light, embers by their own */ gl_FragColor = vec4(c * mix(mix(1.0, 0.45, uEve), mix(1.0, 0.8, uEve) * k, hot), a); }` });
    m.userData.indoor = true; const o = new THREE.Mesh(g, m); o.name = 'embers'; o.renderOrder = 2; root.add(o); }
  await turn(0);
  /** called when the hour or the weather changes */
  const hour = (dusk: number) => { if (now === dusk) strong(); else void turn(dusk); };
  return { hour, top: head.top };
}
