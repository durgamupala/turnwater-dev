// node addclip.mjs AMA.glb CLIP.glb NAMEPART OUT.glb : copy one clip's channels onto AMA's same-named nodes
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { MeshoptDecoder } from 'meshoptimizer';
const [ama, clip, part, out] = process.argv.slice(2);
const ROT_ONLY = process.env.ROT_ONLY === '1';  // keep only rotations (+ pelvis/root translation): the clip's bone offsets come from another body
await MeshoptDecoder.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.decoder': MeshoptDecoder });
const A = await io.read(ama), C = await io.read(clip);
const byName = new Map(A.getRoot().listNodes().map(n => [n.getName(), n]));
const src = C.getRoot().listAnimations().find(a => a.getName().includes(part));
const buf = A.getRoot().listBuffers()[0];
const anim = A.createAnimation(src.getName()); let n = 0;
for (const ch of src.listChannels()) {
  const t = byName.get(ch.getTargetNode().getName()); if (!t) continue;
  if (ROT_ONLY && ch.getTargetPath() !== 'rotation' && !(ch.getTargetPath() === 'translation' && ['pelvis', 'root'].includes(t.getName()))) continue;
  const s = ch.getSampler();
  const inp = A.createAccessor().setType(s.getInput().getType()).setArray(s.getInput().getArray().slice()).setBuffer(buf);
  const o = s.getOutput(); const outA = A.createAccessor().setType(o.getType()).setArray(new Float32Array(o.getArray())).setBuffer(buf);
  const smp = A.createAnimationSampler().setInput(inp).setOutput(outA).setInterpolation(s.getInterpolation());
  anim.addSampler(smp).addChannel(A.createAnimationChannel().setTargetNode(t).setTargetPath(ch.getTargetPath()).setSampler(smp)); n++;
}
await io.write(out, A); console.log('ADDCLIP', src.getName(), n);
