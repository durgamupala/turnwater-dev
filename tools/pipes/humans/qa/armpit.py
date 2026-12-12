# Usage: blender -b -P armpit.py -- BODY.glb MOTION.glb CLIP...   (prints ARMPIT clip depth_mm; wear thread needs room for sleeves/side seams)
# armpit depth: upper-arm verts (away from the shoulder joint) behind the trunk surface, per clip, max over frames
import bpy, sys, json, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOT = A[:2]; CL = A[2:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=BODY); arm = [o for o in sc.objects if o.type == 'ARMATURE'][0]
body = max([o for o in sc.objects if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
for o in [o for o in bpy.data.objects if o not in b0 and o.type != 'ARMATURE']: bpy.data.objects.remove(o)
gn = {g.index: g.name for g in body.vertex_groups}
def dom(v): return gn[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else ''
D = [dom(v) for v in body.data.vertices]
TR = np.array([d.startswith(('spine', 'pelvis')) for d in D])
AR = {s: np.array([d == 'upperarm_' + s for d in D]) for s in 'lr'}
arm.animation_data_create()
def posed():
  dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
  p = np.empty(n * 3); me.vertices.foreach_get('co', p); nr = np.empty(n * 3); me.vertices.foreach_get('normal', nr); ev.to_mesh_clear()
  return p.reshape(-1, 3), nr.reshape(-1, 3)
for c in CL:
  a = [x for x in bpy.data.actions if x.name.startswith(c)][0]; arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  f0, f1 = map(int, a.frame_range); worst = (0, 0, '')
  for f in range(f0, f1 + 1, 2):
    sc.frame_set(f); p, nr = posed()
    for s in 'lr':
      sh = np.array((arm.matrix_world @ arm.pose.bones['upperarm_' + s].head)); A_ = p[AR[s]]; A_ = A_[np.linalg.norm(A_ - sh, axis=1) > 0.07]
      B = p[TR]; NB = nr[TR]
      d2 = (A_ ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None] - 2 * A_ @ B.T; j = d2.argmin(1); dist = np.sqrt(np.maximum(d2[np.arange(len(A_)), j], 0))
      ins = (dist < 0.06) & (((A_ - B[j]) * NB[j]).sum(1) < 0)
      if ins.sum() >= 3:
        d = float(np.sort(dist[ins])[-3])
        if d > worst[0]: worst = (d, f, s)
  print('ARMPIT', c, round(worst[0] * 1000, 1), 'mm frame', worst[1], worst[2], flush=True)
