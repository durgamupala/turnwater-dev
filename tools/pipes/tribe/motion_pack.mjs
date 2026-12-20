// tribe_motion.glb: the clips the band plays, from posture-fixed mocap, skeleton only (no meshes), meshopt.
//   node motion_pack.mjs OUT.glb IN1.glb[:re] IN2.glb[:re] ...    (re = regex of clip names to keep from that file)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune, dedup, resample } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
await MeshoptDecoder.ready; await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
const [out, ...ins] = process.argv.slice(2);
let base = null; const seen = new Set();
for (const spec of ins) {
  const [f, re] = spec.split(':'); const R = new RegExp(re || '.');
  const d = await io.read(f);
  for (const a of d.getRoot().listAnimations()) if (!R.test(a.getName()) || seen.has(a.getName())) a.dispose(); else seen.add(a.getName());
  if (!base) { base = d; continue; }
  // move this file's kept animations onto base's same-named nodes
  const byName = Object.fromEntries(base.getRoot().listNodes().map((n) => [n.getName(), n]));
  for (const a of d.getRoot().listAnimations()) {
    const na = base.createAnimation(a.getName());
    for (const ch of a.listChannels()) {
      const s = ch.getSampler(), tn = byName[ch.getTargetNode()?.getName()]; if (!tn) continue;
      const inp = base.createAccessor().setArray(s.getInput().getArray().slice()).setType('SCALAR');
      const op = base.createAccessor().setArray(s.getOutput().getArray().slice()).setType(s.getOutput().getType());
      const ns = base.createAnimationSampler().setInput(inp).setOutput(op).setInterpolation(s.getInterpolation());
      na.addSampler(ns).addChannel(base.createAnimationChannel().setSampler(ns).setTargetNode(tn).setTargetPath(ch.getTargetPath()));
    }
  }
}
// TRIM='{"clip":[t0,t1]}': keep only that window (CMU takes start from a rest/stand frame before the sit or the talk)
const TRIM = JSON.parse(process.env.TRIM || '{}');
for (const a of base.getRoot().listAnimations()) { const w = TRIM[a.getName()]; if (!w) continue;
  for (const s of a.listSamplers()) {
    const t = s.getInput().getArray(), v = s.getOutput().getArray(), k = v.length / t.length; const ti = [], vi = [];
    for (let i = 0; i < t.length; i++) if (t[i] >= w[0] && t[i] <= w[1]) { ti.push(t[i] - w[0]); for (let j = 0; j < k; j++) vi.push(v[i * k + j]); }
    if (!ti.length) { ti.push(0); for (let j = 0; j < k; j++) vi.push(v[(t.length - 1) * k + j]); }
    s.setInput(base.createAccessor().setArray(new Float32Array(ti)).setType('SCALAR'));
    s.setOutput(base.createAccessor().setArray(new Float32Array(vi)).setType(s.getOutput().getType()));
  }
}
for (const m of base.getRoot().listMeshes()) m.dispose();
for (const n of base.getRoot().listNodes()) if (n.getSkin()) n.setSkin(null);
for (const s of base.getRoot().listSkins()) s.dispose();
await base.transform(resample(), dedup(), prune({ keepLeaves: true }));
base.createExtension(ALL_EXTENSIONS.find((e) => e.EXTENSION_NAME === 'EXT_meshopt_compression')).setRequired(true).setEncoderOptions({ method: 'quantize' });
await io.write(out, base);
console.log('MOTION_PACK', out, [...seen].join(' '));
