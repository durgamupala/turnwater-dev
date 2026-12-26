// The hero's Blender file made light for the phone: node hero_pack.mjs IN.glb OUT.glb [OLD_GAME.glb]
// Pictures become KTX2 (those of the same name in OLD_GAME.glb are taken over as they are), meshes and moves are packed with meshopt.
// needs: @gltf-transform/core extensions functions, meshoptimizer, ktx2-encoder, sharp (npm i in a folder above)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, KHRTextureBasisu } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { dedup, meshopt, prune, resample } from '@gltf-transform/functions'; import { encodeToKTX2 } from 'ktx2-encoder'; import sharp from 'sharp'; import { statSync } from 'node:fs';
const [src, out, old] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), d = await io.read(src), was = new Map();
if (old) for (const t of (await io.read(old)).getRoot().listTextures()) was.set(t.getName(), t.getImage());
const imageDecoder = async (b) => { const { data, info } = await sharp(b).ensureAlpha().raw().toBuffer({ resolveWithObject: true }); return { data: new Uint8Array(data), width: info.width, height: info.height }; };
sewn(); d.createExtension(KHRTextureBasisu).setRequired(true); await d.transform(dedup(), prune({ keepLeaves: true, keepExtras: true }), resample({ tolerance: 1e-5 }));
for (const t of d.getRoot().listTextures()) { const n = t.getName(), srgb = !/nrm|rough/.test(n); let img = was.get(n); if (!img) { img = await encodeToKTX2(t.getImage(), { isUASTC: true, generateMipmap: true, isPerceptual: srgb, isSetKTX2SRGBTransferFunc: srgb, needSupercompression: true, enableRDO: true, rdoQualityLevel: 1.5, compressionLevel: 2, isYFlip: false, imageDecoder }); console.log('new', n, img.length); } t.setImage(img).setMimeType('image/ktx2').setURI(''); }
await d.transform(meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 14, quantizeTexcoord: 12 })); await io.write(out, d); console.log(out, statSync(out).size, d.getRoot().listAnimations().length, 'moves');

/** The coat as one cloth: triangles look the way their normals do, and neighbouring points hang on nearly the same bones, more so in the skirt. The hem tore into steps where one point went with the left thigh and the next with the right. */
function sewn() {
  for (const m of d.getRoot().listMeshes()) for (const p of m.listPrimitives()) { if (p.getMaterial()?.getName() !== 'hero_coat2') continue;
    const P = p.getAttribute('POSITION'), N = p.getAttribute('NORMAL'), J = p.getAttribute('JOINTS_0'), W = p.getAttribute('WEIGHTS_0'), I = p.getIndices(), n = P.getCount(), ix = Array.from(I.getArray()), at = (A, i) => A.getElement(i, []);
    let turned = 0; for (let t = 0; t < ix.length; t += 3) { const [a, b, c] = [0, 1, 2].map((k) => at(P, ix[t + k])), u = b.map((x, k) => x - a[k]), v = c.map((x, k) => x - a[k]), g = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], s = [0, 1, 2].reduce((q, k) => { const e = at(N, ix[t + k]); return q + e[0] * g[0] + e[1] * g[1] + e[2] * g[2]; }, 0); if (s < 0) { [ix[t + 1], ix[t + 2]] = [ix[t + 2], ix[t + 1]]; turned++; } } I.setArray(I.getArray().constructor.from(ix));
    const key = new Map(), id = new Int32Array(n), pos = []; for (let i = 0; i < n; i++) { const q = at(P, i), k = q.map((x) => Math.round(x * 5000)).join(); if (!key.has(k)) { key.set(k, pos.length); pos.push(q); } id[i] = key.get(k); }
    const near = pos.map(() => new Set()); for (let t = 0; t < ix.length; t += 3) for (let k = 0; k < 3; k++) { const a = id[ix[t + k]], b = id[ix[t + (k + 1) % 3]]; if (a !== b) { near[a].add(b); near[b].add(a); } }
    let w = pos.map(() => new Map()); for (let i = 0; i < n; i++) { const j = at(J, i), q = at(W, i), o = w[id[i]]; if (o.size) continue; for (let k = 0; k < 4; k++) if (q[k] > 0) o.set(j[k], (o.get(j[k]) ?? 0) + q[k]); }
    const ys = pos.map((q) => q[1]), lo = Math.min(...ys), hi = Math.max(...ys), ROUNDS = 30; console.log('coat', n, 'points', pos.length, 'places', turned, 'triangles turned, from', lo.toFixed(2), 'to', hi.toFixed(2));
    for (let r = 0; r < ROUNDS; r++) w = w.map((o, i) => { const h = (pos[i][1] - lo) / (hi - lo), k = r < 5 ? 0.5 : h < 0.55 ? 0.5 * Math.min(1, (0.55 - h) / 0.2) : 0; if (!k || !near[i].size) return o; const q = new Map(); for (const [b, x] of o) q.set(b, x * (1 - k)); for (const j of near[i]) for (const [b, x] of w[j]) q.set(b, (q.get(b) ?? 0) + x * k / near[i].size); return q; });
    for (let i = 0; i < n; i++) { const o = [...w[id[i]]].sort((a, b) => b[1] - a[1]).slice(0, 4), t = o.reduce((a, b) => a + b[1], 0); while (o.length < 4) o.push([0, 0]); J.setElement(i, o.map((q) => q[0])); W.setElement(i, o.map((q) => q[1] / t)); } }
}
