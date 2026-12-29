// look7.mjs IN.glb OUT.glb HEAD.jpg : after bind.py: the head's picture with brows of single hairs and a brown, not lilac, shaved lip (head7.py), and the pencil laid down on the ear (2.8 mm lower, 2 mm further out; free of skin by 0.6 mm)
import fs from 'fs'; import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder } from 'meshoptimizer'; await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder }), d = await io.read(process.argv[2]);
for (const m of d.getRoot().listMaterials()) if (m.getName() === 'adam_head') m.getBaseColorTexture().setImage(new Uint8Array(fs.readFileSync(process.argv[4])));
for (const m of d.getRoot().listMeshes()) if (/pencil/.test(m.getName())) for (const p of m.listPrimitives()) { const a = p.getAttribute('POSITION'), v = [0, 0, 0]; for (let i = 0; i < a.getCount(); i++) { a.getElement(i, v); a.setElement(i, [v[0] - .002, v[1] - .0028, v[2]]); } }
await io.write(process.argv[3], d); console.log('look7 done');
