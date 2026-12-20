// tribe_motion.glb: the clips the band plays, from posture-fixed mocap, skeleton only (no meshes), meshopt.
//   node motion_pack.mjs OUT.glb IN1.glb[:re] IN2.glb[:re] ...    (re = regex of clip names to keep from that file)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { prune, dedup, resample } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import * as THREE from 'three';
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
// FACE FORWARD: CMU takes turn the whole body (Idle_Talk ~175 deg off, ground sit ~95): take each clip's mean pelvis
// heading (pelvis local +z on the ground plane of its parent; rest = -y = 0) out of the pelvis rotation and position
for (const a of base.getRoot().listAnimations()) {
  const ch = a.listChannels().filter((c) => c.getTargetNode()?.getName() === 'pelvis');
  const rc = ch.find((c) => c.getTargetPath() === 'rotation'), tc = ch.find((c) => c.getTargetPath() === 'translation'); if (!rc) continue;
  const v = rc.getSampler().getOutput().getArray(); const q = new THREE.Quaternion(), f = new THREE.Vector3(); let sx = 0, sy = 0;
  for (let i = 0; i < v.length; i += 4) { q.set(v[i], v[i + 1], v[i + 2], v[i + 3]); f.set(0, 0, 1).applyQuaternion(q); const h = Math.atan2(f.x, -f.y); sx += Math.sin(h); sy += Math.cos(h); }
  const yaw = Math.atan2(sx, sy); if (Math.abs(yaw) < 0.02) continue;
  const qc = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), -yaw);
  const nv = new Float32Array(v.length); for (let i = 0; i < v.length; i += 4) { q.set(v[i], v[i + 1], v[i + 2], v[i + 3]).premultiply(qc); nv.set([q.x, q.y, q.z, q.w], i); }
  rc.getSampler().setOutput(base.createAccessor().setArray(nv).setType('VEC4'));
  if (tc) { const t = tc.getSampler().getOutput().getArray(), nt = new Float32Array(t.length), c = Math.cos(-yaw), s_ = Math.sin(-yaw);
    for (let i = 0; i < t.length; i += 3) { nt[i] = c * t[i] - s_ * t[i + 1]; nt[i + 1] = s_ * t[i] + c * t[i + 1]; nt[i + 2] = t[i + 2]; }
    tc.getSampler().setOutput(base.createAccessor().setArray(nt).setType('VEC3')); }
  console.log('FACE_FORWARD', a.getName(), (yaw * 180 / Math.PI).toFixed(0), 'deg');
}
for (const m of base.getRoot().listMeshes()) m.dispose();
for (const n of base.getRoot().listNodes()) if (n.getSkin()) n.setSkin(null);
for (const s of base.getRoot().listSkins()) s.dispose();
await base.transform(resample(), dedup(), prune({ keepLeaves: true }));
base.createExtension(ALL_EXTENSIONS.find((e) => e.EXTENSION_NAME === 'EXT_meshopt_compression')).setRequired(true).setEncoderOptions({ method: 'quantize' });
await io.write(out, base);
console.log('MOTION_PACK', out, [...seen].join(' '));
