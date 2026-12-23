// One invention made small for a phone: welded, quantized, meshopt. Shapes only, so there are no pictures to shrink.
//   node slim.mjs IN.glb OUT.glb      (npm ci in this folder first)
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { meshopt, prune, weld } from '@gltf-transform/functions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
const [src, out] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), d = await io.read(src);
await d.transform(weld(), prune({ keepAttributes: true, keepLeaves: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizeTexcoord: 14 })); await io.write(out, d);
