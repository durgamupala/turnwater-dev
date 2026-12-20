// Lossless mesh packing for the game build: EXT_meshopt_compression on glbs that ship uncompressed (the 20 Dec webp-only
// re-exports: meshopt's position QUANTIZATION snapped faces mm apart onto one plane = z-fight risk). No quantize step
// runs here, so every vertex attribute decodes bit-exact (only triangle rotation inside the index codec, winding kept).
//   node game/scripts/pack_lossless.mjs file.glb [...]   (in place; skips files already meshopt-packed or under MIN_MB)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer';
import { statSync, readFileSync } from 'fs';
await MeshoptEncoder.ready; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
const MIN = Number(process.env.MIN_MB ?? 4) * 1e6;
for (const f of process.argv.slice(2)) {
  const before = statSync(f).size; if (before < MIN) continue;
  const head = readFileSync(f).subarray(0, 40000).toString('latin1'); if (head.includes('EXT_meshopt_compression')) continue;
  const doc = await io.read(f);
  doc.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.QUANTIZE });
  await io.write(f, doc); console.log('packed', f, (before / 1e6).toFixed(1), '->', (statSync(f).size / 1e6).toFixed(1), 'MB');
}
