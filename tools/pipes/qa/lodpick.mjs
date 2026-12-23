// node lodpick.mjs IN.glb OUT.glb near|far : keep only the near root (drop *_lod roots) or only the far *_lod root (renamed to the gun id)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(process.argv[2]); const mode = process.argv[4];
for (const sc of doc.getRoot().listScenes()) for (const n of sc.listChildren()) {
  const far = n.getName().endsWith('_lod');
  if ((mode === 'near' && far) || (mode === 'far' && !far)) n.dispose();
}
await io.write(process.argv[3], doc); console.log('OK', mode);
