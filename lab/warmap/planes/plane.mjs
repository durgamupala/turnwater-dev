// the biplane for the sky over the market: node plane.mjs in.glb out.glb   (plain, quantised, 512 px webp, a third of the triangles)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { dedup, prune, quantize, simplify, textureCompress, weld, join, flatten } from '@gltf-transform/functions'; import { MeshoptDecoder, MeshoptSimplifier } from 'meshoptimizer'; import sharp from 'sharp';
const [i, o] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptSimplifier.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), d = await io.read(i);
for (const n of d.getRoot().listNodes()) if (/_lod|_chocks|tiedown/.test(n.getName())) n.dispose();
for (const e of d.getRoot().listExtensionsUsed()) if (/meshopt/.test(e.extensionName)) e.dispose();
for (const m of d.getRoot().listMaterials()) { m.setNormalTexture(null); m.setOcclusionTexture(null); }
await d.transform(weld(), simplify({ simplifier: MeshoptSimplifier, ratio: .3, error: .004 }), dedup(), prune(), quantize(), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [512, 512], quality: 82 })); await io.write(o, d);
for (const m of d.getRoot().listMeshes()) console.log(m.getName(), m.listPrimitives().map((p) => p.getIndices().getCount() / 3)); for (const t of d.getRoot().listTextures()) console.log(t.getName(), t.getSize(), t.getImage().length);
