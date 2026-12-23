// one file for the train and the crates: node tools/game/train_kit.mjs DIR out.glb [names]   (needs @gltf-transform/functions; DIR holds ds_wagon.glb, ds_gunwagon.glb, ds_crates.glb)
// the tower has its own file: train_kit.mjs DIR public/next/tower.glb tower
// no texture stays over 1024. the two wagons share one set of textures; normal maps go down to 512
import { NodeIO, Document } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { mergeDocuments, dedup, prune, unpartition } from '@gltf-transform/functions'; import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer'; import { execFileSync } from 'child_process'; import { writeFileSync, readFileSync, mkdtempSync } from 'fs';
const [dir, out] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }), all = new Document(), tmp = mkdtempSync('/tmp/kit-');
for (const n of (process.argv[4] ?? 'wagon,gunwagon,crates,engine').split(',')) mergeDocuments(all, await io.read(`${dir}/ds_${n}.glb`));
const scenes = all.getRoot().listScenes(); for (const s of scenes.slice(1)) { for (const c of s.listChildren()) scenes[0].addChild(c); s.dispose(); }
all.getRoot().setDefaultScene(scenes[0]);
await all.transform(dedup(), prune(), unpartition());
for (const [i, t] of all.getRoot().listTextures().entries()) if (!/nor/.test(t.getName()) && Math.max(...t.getSize()) > 1024) { const a = `${tmp}/${i}c.webp`, b = `${tmp}/${i}d.webp`; writeFileSync(a, t.getImage()); execFileSync('python3', ['-I', '-c', 'import sys; from PIL import Image; Image.open(sys.argv[1]).resize((1024, 1024), Image.LANCZOS).save(sys.argv[2], quality=84, method=6)', a, b]); t.setImage(readFileSync(b)); }
for (const [i, t] of all.getRoot().listTextures().entries()) if (/nor/.test(t.getName())) { const a = `${tmp}/${i}.webp`, b = `${tmp}/${i}s.webp`; writeFileSync(a, t.getImage()); execFileSync('python3', ['-I', '-c', 'import sys; from PIL import Image; Image.open(sys.argv[1]).convert("RGB").resize((512, 512), Image.LANCZOS).save(sys.argv[2], quality=86, method=6)', a, b]); t.setImage(readFileSync(b)); }
await io.write(out, all); console.log(all.getRoot().listNodes().map((n) => n.getName()), all.getRoot().listTextures().map((t) => [t.getName(), t.getImage().length]));
