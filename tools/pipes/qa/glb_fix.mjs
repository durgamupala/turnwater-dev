// Auto-repair for the glb_audit.py material rules that have one right answer, on the shipped file itself
// (meshopt/webp game files included, nothing else changes). Run after any export, then glb_audit.py again.
//   cp qa/glb_fix.mjs qa/material_words.json /tmp/gt/ && node /tmp/gt/glb_fix.mjs IN.glb OUT.glb   (ESM finds packages beside the script: /tmp/gt has @gltf-transform/{core,extensions} + meshoptimizer)
// No node? qa/glb_fix.py does the same edits on the JSON chunk with plain python.
// Word list: qa/material_words.json (shared with glb_audit.py and low_spec.py; looked up beside this script, then in qa/).
// Fixes:  spec   dry non-metal with no KHR_materials_specular, or above 0.4 -> 0.3 (qa/low_spec.py value)
//         spec   natural-sheen names (wax, oil, skin, paint) above 0.5 -> 0.5
//                dielectric finishes (glass, glaze, enamel, lacquer, plastic, screens) are never lowered: 1.0 is the
//                glTF default and a real dielectric (IOR 1.5); glb_audit warns 'dulled' below 0.8 for a human look
//         metal  metallicFactor >= 0.5 on a material not named as metal -> 0 (image-to-3D stones)
//         sheen  white sheen colour -> base colour factor
// Not auto-fixed (needs a human look or a regrade): albedo too pale/dark, roughness < 0.3 maps, BLEND, helpers, dulled.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMaterialsSpecular } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import { readFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const here = dirname(fileURLToPath(import.meta.url));
const wp = [join(here, 'material_words.json'), join(here, '..', 'qa', 'material_words.json')].find(existsSync);
const W = JSON.parse(readFileSync(wp, 'utf8'));
const [METAL, SOFT, DIELECTRIC, DRY, SEMI] = ['metal', 'soft', 'dielectric', 'dry', 'semi'].map((k) => new RegExp(W[k], 'i'));
const classify = (n) => (SOFT.test(n) ? 'semi' : DIELECTRIC.test(n) ? 'dielectric' : DRY.test(n) ? 'dry' : SEMI.test(n) ? 'semi' : 'dry');
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(process.argv[2]);
const specExt = doc.createExtension(KHRMaterialsSpecular);
const log = [];
for (const m of doc.getRoot().listMaterials()) {
  const n = m.getName() || '?';
  if (m.getMetallicFactor() >= 0.5 && !METAL.test(n)) {
    // a metallic texture can still say metal; the factor scales it to 0 either way
    m.setMetallicFactor(0); log.push(`metal ${n} -> 0`);
  }
  const nonmetal = m.getMetallicFactor() < 0.5;
  if (!nonmetal || m.getExtension('KHR_materials_transmission')) continue;
  const c = classify(n);
  let sp = m.getExtension('KHR_materials_specular');
  if (c === 'dry' && !sp) { sp = specExt.createSpecular().setSpecularFactor(0.3); m.setExtension('KHR_materials_specular', sp); log.push(`spec ${n} default -> 0.3`); }
  else if (c === 'dry' && sp.getSpecularFactor() > 0.4) { log.push(`spec ${n} ${sp.getSpecularFactor().toFixed(2)} -> 0.3 (dry)`); sp.setSpecularFactor(0.3); }
  else if (c === 'semi' && sp && sp.getSpecularFactor() > 0.5) { log.push(`spec ${n} ${sp.getSpecularFactor().toFixed(2)} -> 0.5`); sp.setSpecularFactor(0.5); }
  const sh = m.getExtension('KHR_materials_sheen');
  if (sh && Math.min(...sh.getSheenColorFactor()) > 0.9 && !sh.getSheenColorTexture()) {
    const b = m.getBaseColorFactor(); sh.setSheenColorFactor([b[0], b[1], b[2]]); log.push(`sheen ${n} white -> base`);
  }
}
await io.write(process.argv[3], doc);
console.log('GLB_FIX', process.argv[3], log.length ? log.join('; ') : 'nothing to fix');
