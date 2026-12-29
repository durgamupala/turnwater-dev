import * as THREE from 'three';
/* A person comes as thirty pieces, and every piece costs the phone one more order in each picture and in each shadow. Pieces of one stuff on the same bones are drawn here as one.
   The pieces themselves stay where they are, unseen (layer 31), because the hands, the cloth and the checks ask them for their shape. */
const SMALL = /button|lash|teeth|tongue|_eyes|string|pencil|glass|parting|placket|ruler|rivet|pocket|arm_hair/i;
type Skin = THREE.SkinnedMesh; const HID = 31;
const live = (m: Skin) => m.onBeforeRender !== THREE.Object3D.prototype.onBeforeRender;
export function join(root: THREE.Object3D) {
  if (new URLSearchParams(location.search).has('apart')) return; /* ?apart: every piece by itself, to compare */
  const by = new Map<string, Skin[]>(); root.updateMatrixWorld(true);
  root.traverse((o) => { const m = o as Skin; if (!m.isMesh) return; if (SMALL.test(m.name)) m.castShadow = false; if (!m.isSkinnedMesh || Array.isArray(m.material) || !m.visible || live(m) || m.userData.joined || !m.geometry.index) return;
    const k = [m.material.uuid, m.castShadow, m.parent!.uuid, Object.keys(m.geometry.attributes).sort().join()].join('|'); by.set(k, [...(by.get(k) ?? []), m]); });
  for (const l of by.values()) if (l.length > 1) one(l);
}
function one(l: Skin[]) {
  const a = l[0], bones: THREE.Bone[] = [], inv: THREE.Matrix4[] = [], no = new Map<THREE.Bone, number>(), M = new THREE.Matrix4(), v = new THREE.Vector3(), n = l.reduce((s, m) => s + m.geometry.attributes.position.count, 0);
  /* each piece is packed in its own box: the matrix that brings its numbers into metres of the made pose, found at a bone that all of them know */
  const base = a.skeleton.bones[0], out = (m: Skin) => { const i = m.skeleton.bones.indexOf(base); return i < 0 ? null : new THREE.Matrix4().multiplyMatrices(m.skeleton.boneInverses[i], m.bindMatrix); }; const home = l.map(out); if (home.some((h) => !h)) return;
  const zero = home[0]!.clone().invert(), way = home.map((h) => new THREE.Matrix4().multiplyMatrices(zero, h!));
  l.forEach((m, k) => m.skeleton.bones.forEach((b, i) => { if (no.has(b)) return; no.set(b, bones.length); bones.push(b); /* so that bone x point is the same as before */ inv.push(new THREE.Matrix4().multiplyMatrices(m.skeleton.boneInverses[i], m.bindMatrix).multiply(M.copy(way[k]).invert())); }));
  const g = new THREE.BufferGeometry(), names = Object.keys(a.geometry.attributes);
  for (const nm of names) { const A = a.geometry.attributes[nm], w = A.itemSize, skin = nm === 'skinIndex', arr = skin ? new Uint16Array(n * w) : new Float32Array(n * w); let at = 0;
    l.forEach((m, k) => { const B = m.geometry.attributes[nm], N = new THREE.Matrix3().getNormalMatrix(way[k]), to = skin ? m.skeleton.bones.map((b) => no.get(b)!) : [];
      for (let i = 0; i < B.count; i++) { if (nm === 'position') v.fromBufferAttribute(B, i).applyMatrix4(way[k]).toArray(arr, at); else if (nm === 'normal') v.fromBufferAttribute(B, i).applyMatrix3(N).normalize().toArray(arr, at); else for (let c = 0; c < w; c++) arr[at + c] = skin ? to[B.getComponent(i, c)] : B.getComponent(i, c); at += w; } });
    g.setAttribute(nm, new THREE.BufferAttribute(arr, w)); }
  const idx: number[] = []; let off = 0; const from = l.map((m) => { const I = m.geometry.index!, o = off; for (let i = 0; i < I.count; i++) idx.push(I.getX(i) + o); off += m.geometry.attributes.position.count; return o; }); g.setIndex(idx);
  /* the shapes that follow a bent joint or a smile: the same name in two pieces is one shape */
  const shapes = new Map<string, { m: number; i: number }[]>(); l.forEach((m, k) => { for (const [s, i] of Object.entries(m.morphTargetDictionary ?? {})) shapes.set(s, [...(shapes.get(s) ?? []), { m: k, i }]); });
  const keys = [...shapes.keys()], kinds = (['position', 'normal'] as const).filter((q) => l.some((m) => m.geometry.morphAttributes[q]?.length));
  for (const q of kinds) g.morphAttributes[q] = keys.map((s) => { const arr = new Float32Array(n * 3); for (const { m: k, i } of shapes.get(s)!) { const B = l[k].geometry.morphAttributes[q]?.[i]; if (!B) continue; const L = new THREE.Matrix3().setFromMatrix4(way[k]); for (let p = 0; p < B.count; p++) v.fromBufferAttribute(B, p).applyMatrix3(L).toArray(arr, (from[k] + p) * 3); } return new THREE.BufferAttribute(arr, 3); });
  g.morphTargetsRelative = true; if (kinds.length && l.some((m) => m.geometry.morphAttributes.position && !m.geometry.morphTargetsRelative)) return;
  const J = new THREE.SkinnedMesh(g, a.material); J.name = a.name + '_joined'; J.userData.joined = l; J.userData.copy = true; J.position.copy(a.position); J.quaternion.copy(a.quaternion); J.scale.copy(a.scale); J.bindMode = a.bindMode;
  J.bind(new THREE.Skeleton(bones, inv), new THREE.Matrix4()); J.bindMatrixInverse.copy(a.bindMatrixInverse); J.castShadow = a.castShadow; J.receiveShadow = a.receiveShadow; J.layers.mask = a.layers.mask; J.renderOrder = a.renderOrder; J.customDepthMaterial = a.customDepthMaterial; J.frustumCulled = false; a.parent!.add(J);
  if (keys.length) { J.morphTargetInfluences = keys.map(() => 0); J.morphTargetDictionary = Object.fromEntries(keys.map((s, i) => [s, i])); const src = keys.map((s) => { const { m, i } = shapes.get(s)![0]; return [l[m], i] as const; }), pull = () => { for (let i = 0; i < src.length; i++) J.morphTargetInfluences![i] = src[i][0].morphTargetInfluences![src[i][1]]; }; J.onBeforeRender = J.onBeforeShadow = pull; }
  for (const m of l) { m.layers.set(HID); m.castShadow = false; }
}
