// Last step of a crowd body: WebP + meshopt. Positions stay plain floats, because quantizing them would move the bind
// matrices, and the three detail levels share one set (crowd.ts bakes the clips once per body).
//   node pack.mjs IN.glb OUT.glb
// Triangle order is kept: the axe has to stay the last run (extras.axe).
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder } from 'meshoptimizer'; import { quantize, textureCompress } from '@gltf-transform/functions'; import sharp from 'sharp';
const [src, out] = process.argv.slice(2); await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
const d = await io.read(src);
await d.transform(quantize({ pattern: /^(NORMAL|TEXCOORD|JOINTS|WEIGHTS)(_\d+)?$/, quantizeNormal: 8, quantizeTexcoord: 12 }), textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 82 }));
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
await io.write(out, d);
