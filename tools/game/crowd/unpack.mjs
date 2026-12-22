// Step 1 of a crowd body: undo meshopt, quantization and WebP so build_body.py can read the glb with numpy alone.
//   node unpack.mjs IN.glb OUT.glb [node name filter, e.g. _LOD1$]
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer'; import { dequantize, textureCompress, prune } from '@gltf-transform/functions'; import sharp from 'sharp';
const [src, out, keep] = process.argv.slice(2); await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const d = await io.read(src); const root = d.getRoot();
if (keep) for (const n of root.listNodes()) if (n.getMesh() && !new RegExp(keep).test(n.getName())) n.dispose();
await d.transform(dequantize(), prune({ keepLeaves: true }), textureCompress({ encoder: sharp, targetFormat: 'png' }));
for (const e of root.listExtensionsUsed()) if (/meshopt|quantization|webp/i.test(e.extensionName)) e.dispose();
await io.write(out, d);
for (const n of root.listNodes()) if (n.getMesh()) console.log(n.getName(), n.getMesh().listPrimitives().map((p) => p.getMaterial()?.getName()).join('|'));
