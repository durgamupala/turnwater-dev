// Pack a glb with moving parts: node IN OUT. Positions stay float, because the stock meshopt command shifts wheel pivots by up to 15 mm.
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS, EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { reorder, quantize } from '@gltf-transform/functions'; import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder});
const d = await io.read(process.argv[2]);
await d.transform(reorder({encoder: MeshoptEncoder, target: 'size'}), quantize({pattern: /^(NORMAL|TEXCOORD|COLOR)/, quantizeTexcoord: 14}));  // positions stay float: node origins are pivots
d.createExtension(KHRMeshQuantization).setRequired(true);
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method: EXTMeshoptCompression.EncoderMethod.QUANTIZE});
await io.write(process.argv[3], d);
