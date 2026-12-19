// Decode a game glb (meshopt) into a plain glb Blender can import, same meshes/materials/textures:
//   node tools/game/unpack_glb.mjs in.glb out.glb   (needs @gltf-transform/core, /extensions, meshoptimizer; see /tmp/gt)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
const [inp, out] = process.argv.slice(2);
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const doc = await io.read(inp);
for (const e of doc.getRoot().listExtensionsUsed()) if (e instanceof EXTMeshoptCompression) e.dispose();
await io.write(out, doc); console.log('UNPACKED', out);
