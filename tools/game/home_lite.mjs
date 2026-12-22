// A phone copy of one approved household or vehicle glb for the home (game/src/next/home.ts).
//   node home_lite.mjs IN.glb OUT.glb LOD TEXTURE_PX [RATIO]
// Keeps one detail level, keeps every node the game moves or looks up (doors, contents, lamps, use points), and joins the rest into as few draws as it can.
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions'; import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import { dequantize, weld, simplify, prune, dedup, join, textureCompress, meshopt } from '@gltf-transform/functions'; import sharp from 'sharp';
const [src, out, lod, size, ratio = '1'] = process.argv.slice(2); await MeshoptDecoder.ready; await MeshoptEncoder.ready; await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder }); const d = await io.read(src), R = d.getRoot();
const names = R.listNodes().filter((n) => n.getMesh()).map((n) => n.getName()), base = (n) => n.replace(/_LOD\d$/, ''), has = new Map(); for (const n of names) { const m = /_LOD(\d)$/.exec(n); if (m) has.set(base(n), Math.max(has.get(base(n)) ?? 0, +m[1])); }
for (const n of R.listNodes()) { const m = /_LOD(\d)$/.exec(n.getName()); if (m && n.getMesh() && +m[1] !== Math.min(+lod, has.get(base(n.getName())))) n.dispose(); }
// names some node points at: lamps, glows, streams, wheels
const refs = new Set(); for (const n of R.listNodes()) { const t = n.getExtras().tw; if (typeof t === 'string') for (const m of t.matchAll(/"((?:emitter|target|glow)[^"]*)":\s*(\[[^\]]*\]|"[^"]*")/g)) for (const s of m[2].matchAll(/"([^"]+)"/g)) refs.add(s[1]); }
const skinned = R.listSkins().length > 0;
for (const n of R.listNodes()) { const b = base(n.getName()); if (n.getMesh()) { const e = n.getExtras(), keep = skinned || e.tw_hinge || e.tw_hidden_until_on || refs.has(b) || /stream|fire/.test(b); n.setName(keep ? b : ''); } }
for (const n of R.listNodes()) for (const k of Object.keys(n.getExtras())) if (!/^tw/.test(k)) { const e = { ...n.getExtras() }; delete e[k]; n.setExtras(e); }
for (const m of R.listMeshes()) { m.setName(''); m.setExtras({}); }
await d.transform(dequantize(), prune({ keepLeaves: true, keepExtras: true }), dedup(), ...(skinned ? [] : [join({ keepNamed: true })]), weld(), ...(+ratio < 1 ? [simplify({ simplifier: MeshoptSimplifier, ratio: +ratio, error: 0.004 })] : []), prune({ keepLeaves: true, keepExtras: true }), textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [+size, +size], quality: 80 }), meshopt({ encoder: MeshoptEncoder, level: 'medium' }));
await io.write(out, d); let tri = 0, draws = 0; for (const n of R.listNodes()) if (n.getMesh()) for (const p of n.getMesh().listPrimitives()) { draws++; tri += p.getIndices().getCount() / 3; } const { statSync } = await import('fs'); console.log(out.split('/').pop(), 'tris', tri, 'draws', draws, 'kB', statSync(out).size >> 10);
