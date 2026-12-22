// one draw call per thing: every LOD1 part of a frozen vehicle welded into one mesh, its textures packed in one atlas
import { NodeIO, Document } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { dequantize, weld, simplify, prune, meshopt } from '@gltf-transform/functions'; import sharp from 'sharp';
const [src, out, ratio, skip = '^$'] = process.argv.slice(2); const LOD = process.env.LOD ?? '1', NORMAL = !!process.env.NORMAL;   // LOD=0 NORMAL=1 for a thing the camera flies beside
await MeshoptDecoder.ready; await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }); const d = await io.read(src); await d.transform(dequantize());
const parts = []; for (const n of d.getRoot().listNodes()) if (n.getMesh() && new RegExp(`_LOD${LOD}$`).test(n.getName()) && !new RegExp(skip).test(n.getName())) for (const p of n.getMesh().listPrimitives()) parts.push({ m: n.getWorldMatrix(), p, mat: p.getMaterial() });
const cnt = new Map(); for (const q of parts) cnt.set(q.mat, (cnt.get(q.mat) ?? 0) + q.p.getIndices().getCount()); const mats = [...cnt].sort((a, b) => b[1] - a[1]).map((x) => x[0]);
const one = mats.length === 1, W = one ? 1024 : 1536, H = 1024; const cell = (i) => (i === 0 ? [0, 0, 1024, 1024] : [1024 + ((i - 1) % 2) * 256, Math.floor((i - 1) / 2) * 128, 256, 128]); if (mats.length > 17) throw 'cells';
const atlas = async (get, fac) => { const comp = []; for (let i = 0; i < mats.length; i++) { const c = cell(i), t = get(mats[i]), f = fac(mats[i]); let im = t ? sharp(Buffer.from(t.getImage())).removeAlpha().resize(c[2], c[3], { fit: 'fill' }).linear(f, [0, 0, 0]) : sharp({ create: { width: c[2], height: c[3], channels: 3, background: { r: f[0] * 255, g: f[1] * 255, b: f[2] * 255 } } }); comp.push({ input: await im.png().toBuffer(), left: c[0], top: c[1] }); }
  return sharp({ create: { width: W, height: H, channels: 3, background: '#888' } }).composite(comp).webp({ quality: 84 }).toBuffer(); };
const s = (x) => (x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055);
const col = await atlas((m) => m.getBaseColorTexture(), (m) => m.getBaseColorFactor().slice(0, 3).map(s)), mr = await atlas((m) => m.getMetallicRoughnessTexture(), (m) => [1, m.getRoughnessFactor(), m.getMetallicFactor()]);
const nrm = NORMAL ? await atlas((m) => m.getNormalTexture(), () => [0.502, 0.502, 1]) : null;
const P = [], N = [], U = [], I = []; const v = [0, 0, 0], uv = [0, 0];
for (const q of parts) { const base = P.length / 3, pa = q.p.getAttribute('POSITION'), na = q.p.getAttribute('NORMAL'), ua = q.p.getAttribute('TEXCOORD_0'), m = q.m, c = cell(mats.indexOf(q.mat));
  for (let i = 0; i < pa.getCount(); i++) { pa.getElement(i, v); P.push(m[0] * v[0] + m[4] * v[1] + m[8] * v[2] + m[12], m[1] * v[0] + m[5] * v[1] + m[9] * v[2] + m[13], m[2] * v[0] + m[6] * v[1] + m[10] * v[2] + m[14]);
    na.getElement(i, v); const x = m[0] * v[0] + m[4] * v[1] + m[8] * v[2], y = m[1] * v[0] + m[5] * v[1] + m[9] * v[2], z = m[2] * v[0] + m[6] * v[1] + m[10] * v[2], l = Math.hypot(x, y, z) || 1; N.push(x / l, y / l, z / l);
    if (ua) ua.getElement(i, uv); else uv[0] = uv[1] = 0.5; const f = (t) => (t >= 0 && t <= 1 ? t : t - Math.floor(t)); U.push((c[0] + Math.min(Math.max(f(uv[0]) * c[2], 1), c[2] - 1)) / W, (c[1] + Math.min(Math.max(f(uv[1]) * c[3], 1), c[3] - 1)) / H); }
  const ix = q.p.getIndices(); for (let i = 0; i < ix.getCount(); i++) I.push(base + ix.getScalar(i)); }
const o = new Document(), b = o.createBuffer(), acc = (t, a) => o.createAccessor().setType(t).setArray(a).setBuffer(b);
const mat = o.createMaterial('atlas').setBaseColorTexture(o.createTexture('c').setImage(col).setMimeType('image/webp')).setMetallicRoughnessTexture(o.createTexture('mr').setImage(mr).setMimeType('image/webp')).setRoughnessFactor(1).setMetallicFactor(1);
if (nrm) mat.setNormalTexture(o.createTexture('n').setImage(nrm).setMimeType('image/webp'));
const pr = o.createPrimitive().setMaterial(mat).setAttribute('POSITION', acc('VEC3', new Float32Array(P))).setAttribute('NORMAL', acc('VEC3', new Float32Array(N))).setAttribute('TEXCOORD_0', acc('VEC2', new Float32Array(U))).setIndices(acc('SCALAR', new Uint32Array(I)));
o.createScene().addChild(o.createNode('body').setMesh(o.createMesh('body').addPrimitive(pr)));
await o.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: +ratio, error: 0.01 }), prune(), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
const { EXTTextureWebP } = await import('@gltf-transform/extensions'); o.createExtension(EXTTextureWebP).setRequired(true);
await io.write(out, o); let mn = [9e9, 9e9, 9e9], mx = [-9e9, -9e9, -9e9]; for (let i = 0; i < P.length; i++) { mn[i % 3] = Math.min(mn[i % 3], P[i]); mx[i % 3] = Math.max(mx[i % 3], P[i]); } console.log(out, 'mats', mats.length, 'tris', I.length / 3, '->', pr.getIndices().getCount() / 3, mn.map((x) => x.toFixed(2)), mx.map((x) => x.toFixed(2)));
