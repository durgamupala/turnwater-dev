// Auto-repair for the glb_audit.py material rules that have one right answer, on the shipped file itself
// (meshopt/webp game files included, nothing else changes). Run after any export, then glb_audit.py again.
//   cp qa/glb_fix.mjs /tmp/gt/ && node /tmp/gt/glb_fix.mjs IN.glb OUT.glb   (ESM finds packages beside the script: /tmp/gt has @gltf-transform/{core,extensions} + meshoptimizer)
// Fixes:  spec   dry non-metal with no KHR_materials_specular -> specular 0.3 (qa/low_spec.py value)
//         spec   any non-metal specular > 0.5 (above IOR 1.5) -> 0.5, glassy/glazed names excepted
//         metal  metallicFactor >= 0.5 on a material not named as metal -> 0 (image-to-3D stones)
//         sheen  white sheen colour -> base colour factor
// Not auto-fixed (needs a human look or a regrade): albedo too pale/dark, roughness < 0.3 maps, BLEND, helpers.
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS, KHRMaterialsSpecular } from '@gltf-transform/extensions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const METAL = /metal|iron|steel|bronze|copper|brass|tin\b|alu|chrome|gold|silver|zinc|lead\b|rail|alloy|wire|coin|blade|knife|nail|bolt|rivet|spring/i;
const GLOSS = /display|glass|water|lacquer|paint|gloss|varnish|enamel|porcelain|glaze|china|oiled|wax|screen|lens|mirror|plastic|polish|wet|ice|eye|cornea|tooth|teeth|tear|lip|skin|leaf|metal|chrome/i;
const GLASSY = /glass|water|lacquer|gloss|glaze|china|enamel|lens|screen|mirror|eye/i;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const doc = await io.read(process.argv[2]);
const specExt = doc.createExtension(KHRMaterialsSpecular);
const log = [];
for (const m of doc.getRoot().listMaterials()) {
  const n = m.getName() || '?';
  const metalName = METAL.test(n);
  if (m.getMetallicFactor() >= 0.5 && !metalName) {
    // a metallic texture can still say metal; the factor scales it to 0 either way
    m.setMetallicFactor(0); log.push(`metal ${n} -> 0`);
  }
  const nonmetal = m.getMetallicFactor() < 0.5;
  if (!nonmetal || m.getExtension('KHR_materials_transmission')) continue;
  let sp = m.getExtension('KHR_materials_specular');
  if (!sp && !GLOSS.test(n)) { sp = specExt.createSpecular().setSpecularFactor(0.3); m.setExtension('KHR_materials_specular', sp); log.push(`spec ${n} default -> 0.3`); }
  else if (sp && !GLOSS.test(n) && sp.getSpecularFactor() > 0.4) { log.push(`spec ${n} ${sp.getSpecularFactor().toFixed(2)} -> 0.3 (dry)`); sp.setSpecularFactor(0.3); }
  else if (sp && sp.getSpecularFactor() > 0.5 && !GLASSY.test(n)) { log.push(`spec ${n} ${sp.getSpecularFactor().toFixed(2)} -> 0.5`); sp.setSpecularFactor(0.5); }
  const sh = m.getExtension('KHR_materials_sheen');
  if (sh && Math.min(...sh.getSheenColorFactor()) > 0.9 && !sh.getSheenColorTexture()) {
    const b = m.getBaseColorFactor(); sh.setSheenColorFactor([b[0], b[1], b[2]]); log.push(`sheen ${n} white -> base`);
  }
}
await io.write(process.argv[3], doc);
console.log('GLB_FIX', process.argv[3], log.length ? log.join('; ') : 'nothing to fix');
