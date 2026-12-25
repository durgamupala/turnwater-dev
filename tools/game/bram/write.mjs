// node write.mjs old.glb new.json out.glb : Bram with the points people.py made. Pictures, bones and moves stay as they were.
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path';
const req = createRequire(path.resolve('game/package.json')), { NodeIO } = await import(req.resolve('@gltf-transform/core')), X = await import(req.resolve('@gltf-transform/extensions')), { MeshoptDecoder, MeshoptEncoder } = await import(req.resolve('meshoptimizer'));
await MeshoptDecoder.ready; await MeshoptEncoder.ready; const [, , A, J, O] = process.argv;
const io = new NodeIO().registerExtensions(X.ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), doc = await io.read(A), R = doc.getRoot(), G = JSON.parse(fs.readFileSync(J)), buf = R.listBuffers()[0];
const q = (a, k, T) => { const o = new T(a.length); for (let i = 0; i < a.length; i++) o[i] = Math.max(-k, Math.min(k, Math.round(a[i] * k))); return o; }, wt = (w) => { const o = new Uint8Array(w.length); for (let i = 0; i < w.length; i += 4) { let s = 0, m = 0; for (let k = 0; k < 4; k++) { o[i + k] = Math.round(w[i + k] * 255); s += o[i + k]; if (o[i + k] > o[i + m]) m = k; } o[i + m] += 255 - s; } return o; };
const acc = (n, type, arr, norm = false) => doc.createAccessor(n, buf).setType(type).setArray(arr).setNormalized(norm);
const names = (s) => s.listJoints().map((j) => j.getName()), nodes = R.listNodes().filter((n) => n.getMesh()), S = Object.fromEntries(nodes.map((n) => [/lod1/.test(n.getName()) ? 1 : 0, n]));
if (names(S[0].getSkin()).join() !== names(S[1].getSkin()).join()) throw Error('the two sizes count their bones differently');
const mats = Object.fromEntries(R.listMaterials().map((m) => [m.getName().replace('bram_', ''), m])); mats.tache = doc.createMaterial('bram_tache').setRoughnessFactor(0.62).setMetallicFactor(0);
function prim(k, targets) {
  const g = G[k], p = doc.createPrimitive().setMaterial(mats[k.slice(0, -1)]); // points in the order they are used, so that they pack well
  p.setIndices(acc('', 'SCALAR', new Uint16Array(g.i))).setAttribute('POSITION', acc('', 'VEC3', q(g.p, 32767, Int16Array), true)).setAttribute('NORMAL', acc('', 'VEC3', q(g.n, 127, Int8Array), true)).setAttribute('JOINTS_0', acc('', 'VEC4', new Uint8Array(g.j))).setAttribute('WEIGHTS_0', acc('', 'VEC4', wt(g.w), true));
  if (k[0] !== 't') p.setAttribute('TEXCOORD_0', acc('', 'VEC2', q(g.u, 65535, Uint16Array), true)); if (g.col) p.setAttribute('COLOR_0', acc('', 'VEC3', q(g.col, 65535, Uint16Array), true));
  for (const n of targets) p.addTarget(doc.createPrimitiveTarget(n).setAttribute('POSITION', acc('', 'VEC3', q(g.t[n][0], 32767, Int16Array), true)).setAttribute('NORMAL', acc('', 'VEC3', q(g.t[n][1], 127, Int8Array), true))); return p;
}
const all = Object.keys(G.head0.t), put = (node, mesh) => { node.setMesh(mesh); };
const mesh = (name, ks, t) => { const m = doc.createMesh(name); for (const k of ks) m.addPrimitive(prim(k, t)); if (t.length) m.setExtras({ targetNames: t }).setWeights(t.map(() => 0)); return m; };
for (const n of [S[0], S[1]]) n.getMesh().dispose();
put(S[0], mesh('bram_lod0', ['body0', 'hair0'], ['mouth_open'])); put(S[1], mesh('bram_lod1', ['body1', 'head1', 'hair1', 'tache1'], []));
const face = doc.createNode('bram_face_lod0').setMesh(mesh('bram_face_lod0', ['head0', 'tache0'], all)).setSkin(S[0].getSkin()); const up = S[0].getParentNode(); if (up) up.addChild(face); else R.listScenes()[0].addChild(face);
const F = await import(req.resolve('@gltf-transform/core')); void F;
for (const p of R.listAccessors()) if (!p.listParents().some((x) => x !== R)) p.dispose();
doc.createExtension(X.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: X.EXTMeshoptCompression.EncoderMethod.QUANTIZE }); doc.createExtension(X.KHRMeshQuantization).setRequired(true);
await io.write(O, doc); console.log(O, fs.statSync(O).size);
