// glb -> plain glb Blender can import: decodes meshopt/quantisation (EXT_meshopt_compression, KHR_mesh_quantization),
// webp textures stay. Game files are meshopt-packed; gates that open them in Blender call this first.
//   node unpack.mjs IN.glb OUT.glb   (needs @gltf-transform/{core,extensions,functions} + meshoptimizer, e.g. /tmp/gt)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { dequantize } from '@gltf-transform/functions';
import { MeshoptDecoder } from 'meshoptimizer';
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(process.argv[2]);
await doc.transform(dequantize());
for (const e of doc.getRoot().listExtensionsUsed()) if (e instanceof EXTMeshoptCompression || e instanceof KHRMeshQuantization) e.dispose();
await io.write(process.argv[3], doc);
console.log('UNPACKED', process.argv[3]);
