// smaller_table.mjs IN.glb OUT.glb : the kitchen table is under its cloth now, only legs and cutlery show: its three pictures at 512 and 256 instead of 1536 and 768
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'; import sharp from 'sharp';
await MeshoptDecoder.ready; await MeshoptEncoder.ready; const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), d = await io.read(process.argv[2]);
for (const t of d.getRoot().listTextures()) { const w = /col/.test(t.getName()) ? 512 : 256; t.setImage(await sharp(t.getImage()).resize(w, w).webp({ quality: 90 }).toBuffer()).setMimeType('image/webp'); console.log(t.getName(), w); }
await io.write(process.argv[3], d);
