// A light copy of one frozen glb for a fight: the middle detail level only, 1024 px WebP, meshopt. Made skytram_lite.glb and bridge_lite.glb.
//   npm i @gltf-transform/core@4 @gltf-transform/extensions@4 @gltf-transform/functions@4 meshoptimizer sharp ; node lite_glb.mjs IN.glb OUT.glb 1024 1
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { dequantize, weld, simplify, prune, dedup, textureCompress, meshopt } from '@gltf-transform/functions'; import sharp from 'sharp';
const [src, out, size, tris] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }); const d = await io.read(src);
for (const n of d.getRoot().listNodes()) if (n.getMesh()) console.log(n.getName(), n.getMesh().listPrimitives().reduce((s, p) => s + p.getIndices().getCount() / 3, 0), n.getMesh().listPrimitives().map((p) => p.getMaterial()?.getName()).join('|'));
if (!out) process.exit();
for (const n of d.getRoot().listNodes()) { if (/_LOD[02]$/.test(n.getName())) n.dispose(); else n.setName(n.getName().replace(/_LOD1$/, '_LOD0')); }   // the middle detail level only
await d.transform(dequantize(), weld(), ...(+tris < 1 ? [simplify({ simplifier: MeshoptSimplifier, ratio: +tris, error: 0.002 })] : []), prune(), dedup(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [+size, +size], quality: 80 }), meshopt({ encoder: MeshoptEncoder, level: 'medium' })); await io.write(out, d);
