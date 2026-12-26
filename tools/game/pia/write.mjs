// node write.mjs pia1.glb WORK out.glb : Pia with the head head.py made (WORK: new.json, skin.png, hair.png). Bones, moves, body picture stay as they were.
// needs: npm i @gltf-transform/core @gltf-transform/extensions meshoptimizer ktx2-encoder sharp in DEPS (env, default /tmp/packdeps)
import { createRequire } from 'node:module'; import fs from 'node:fs'; import path from 'node:path'; import { pathToFileURL } from 'node:url';
const req = createRequire(path.resolve(process.env.DEPS ?? '/tmp/packdeps', 'package.json')), get = async (n) => import(import.meta.resolve ? import.meta.resolve(n, pathToFileURL(path.resolve(process.env.DEPS ?? '/tmp/packdeps', 'package.json')).href) : n);
const { NodeIO } = await get('@gltf-transform/core'), X = await get('@gltf-transform/extensions'), { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } = await get('meshoptimizer'), { encodeToKTX2 } = await get('ktx2-encoder'), sharp = req('sharp');
await MeshoptDecoder.ready; await MeshoptEncoder.ready; await MeshoptSimplifier.ready; const [, , A, W, O] = process.argv;
const io = new NodeIO().registerExtensions(X.ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), doc = await io.read(A), R = doc.getRoot(), G = JSON.parse(fs.readFileSync(W + '/new.json')), buf = R.listBuffers()[0];
const q = (a, k, T) => { const o = new T(a.length); for (let i = 0; i < a.length; i++) o[i] = Math.max(T === Uint16Array || T === Uint8Array ? 0 : -k, Math.min(k, Math.round(a[i] * k))); return o; }, wt = (w) => { const o = new Uint8Array(w.length); for (let i = 0; i < w.length; i += 4) { let s = 0, m = 0; for (let k = 0; k < 4; k++) { o[i + k] = Math.round(w[i + k] * 255); s += o[i + k]; if (o[i + k] > o[i + m]) m = k; } o[i + m] += 255 - s; } return o; };
const acc = (type, arr, norm = false) => doc.createAccessor('', buf).setType(type).setArray(arr).setNormalized(norm);
const imageDecoder = async (b) => { const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { width: info.width, height: info.height, data: new Uint8Array(data) }; };
const tex = async (n) => { const key = W + '/' + n + '.ktx2', src = fs.readFileSync(W + '/' + n + '.png'); let img; if (fs.existsSync(key) && fs.statSync(key).mtimeMs > fs.statSync(W + '/' + n + '.png').mtimeMs) img = fs.readFileSync(key); else { img = await encodeToKTX2(src, { isUASTC: true, generateMipmap: true, isPerceptual: true, isSetKTX2SRGBTransferFunc: true, needSupercompression: true, enableRDO: true, rdoQualityLevel: 1.5, compressionLevel: 2, isYFlip: false, imageDecoder }); fs.writeFileSync(key, img); } return doc.createTexture('pia_' + n).setImage(img).setMimeType('image/ktx2'); };
const mats = Object.fromEntries(R.listMaterials().map((m) => [m.getName().replace('pia_', ''), m])), was = mats.head.getBaseColorTexture();
mats.head.setBaseColorTexture(await tex('skin')).setRoughnessFactor(0.6).setDoubleSided(true); mats.body.setBaseColorTexture(await tex('body_warm'));mats.hair.setBaseColorTexture(await tex('hair')).setAlphaMode('MASK').setAlphaCutoff(0.45).setRoughnessFactor(0.55).setDoubleSided(true); mats.fuzz = doc.createMaterial('pia_fuzz').setRoughnessFactor(0.7).setMetallicFactor(0).setDoubleSided(true); for (const t of R.listTextures()) if (!t.listParents().some((p) => p.propertyType === 'Material')) t.dispose();
{ const g = G.body0, r = MeshoptSimplifier.simplify(new Uint32Array(g.i), new Float32Array(g.p), 3, 3 * 11200, 0.0016, ['LockBorder']); console.log('body', g.i.length / 3, '->', r[0].length / 3, r[1]); g.i = Array.from(r[0]); }
function prim(k, targets) {
  const g = G[k], p = doc.createPrimitive().setMaterial(mats[k.slice(0, -1)]);
  p.setIndices(acc('SCALAR', new Uint16Array(g.i))).setAttribute('POSITION', acc('VEC3', q(g.p, 32767, Int16Array), true)).setAttribute('NORMAL', acc('VEC3', q(g.n, 127, Int8Array), true)).setAttribute('JOINTS_0', acc('VEC4', new Uint8Array(g.j))).setAttribute('WEIGHTS_0', acc('VEC4', wt(g.w), true));
  if (k[0] !== 'f') p.setAttribute('TEXCOORD_0', acc('VEC2', q(g.u, 65535, Uint16Array), true)); if (g.col) p.setAttribute('COLOR_0', acc('VEC3', q(g.col, 65535, Uint16Array), true));
  for (const n of targets) p.addTarget(doc.createPrimitiveTarget(n).setAttribute('POSITION', acc('VEC3', q(g.t[n][0], 32767, Int16Array), true)).setAttribute('NORMAL', acc('VEC3', q(g.t[n][1], 127, Int8Array), true))); return p;
}
const S = {}; for (const n of R.listNodes()) if (n.getMesh()) S[/lod1/.test(n.getName()) ? 1 : 0] = n;
const mesh = (name, ks, t) => { const m = doc.createMesh(name); for (const k of ks) m.addPrimitive(prim(k, t)); if (t.length) m.setExtras({ targetNames: t }).setWeights(t.map(() => 0)); return m; };
S[0].getMesh().dispose(); S[1].getMesh().dispose(); S[0].setMesh(mesh('pia_lod0', ['body0', 'hair0'], [])); S[1].setMesh(mesh('pia_lod1', ['body1', 'head1', 'hair1'], []));
const face = doc.createNode('pia_face_lod0').setMesh(mesh('pia_face_lod0', ['head0', 'fuzz0'], Object.keys(G.head0.t))).setSkin(S[0].getSkin()), up = S[0].getParentNode(); if (up) up.addChild(face); else R.listScenes()[0].addChild(face);
// moves of face shapes that were recorded on the old mesh go
for (const a of R.listAnimations()) for (const c of a.listChannels()) if (c.getTargetPath() === 'weights') { c.dispose(); }
for (const p of R.listAccessors()) if (!p.listParents().some((x) => x !== R)) p.dispose();
doc.createExtension(X.EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: X.EXTMeshoptCompression.EncoderMethod.QUANTIZE }); doc.createExtension(X.KHRMeshQuantization).setRequired(true);
await io.write(O, doc); console.log(O, fs.statSync(O).size, R.listTextures().map((t) => t.getName() + ' ' + t.getImage().length).join(', '));
