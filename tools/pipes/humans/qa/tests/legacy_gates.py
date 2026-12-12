# The rig gates as param/mh_rig.py wrote them before 12 Dec (coverage, cross-side leak, edge stretch / squash on its
# six test clips, posed in Blender), run on a finished glb. Only for rig_faults.py's "before" column: it shows which
# planted faults those gates let through. Needs Blender (blender -b -P, or the bpy module).
#   blender -b -P legacy_gates.py -- BODY.glb MOTION.glb
import bpy, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOTION = A[:2]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(p):
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b0]
bo = imp(BODY); arm = [o for o in bo if o.type == 'ARMATURE'][0]
body = max([o for o in bo if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
P = np.array([v.co[:] for v in body.data.vertices]); H = float(P[:, 2].max())
rep = {'unweighted': round(float(np.mean([sum(g.weight for g in v.groups) <= 0 for v in body.data.vertices])), 4)}
gn = {g.index: g.name for g in body.vertex_groups}; SIDE = lambda n: 1 if n.endswith('_l') else (-1 if n.endswith('_r') else 0)
leak = []
for vv in body.data.vertices:
  if abs(vv.co.x) > 0.05 * H:
    sd = 1 if vv.co.x > 0 else -1; leak.append(sum(g.weight for g in vv.groups if SIDE(gn[g.group]) == -sd))
rep['cross_side_leak'] = round(float(np.mean(np.array(leak) > 0.2)), 4)
mo = imp(MOTION); acts = {a.name: a for a in bpy.data.actions}
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
TEST = ['Walk_Loop', 'Sprint_Loop', 'Sitting_Idle_Loop', 'Crouch_Idle_Loop', 'OverhandThrow', 'Idle_Loop']
edges = np.array([e.vertices[:] for e in body.data.edges]); rest = P
L0 = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1) + 1e-6; ok_ = L0 >= 0.001
if not arm.animation_data: arm.animation_data_create()
per = {}; dg = bpy.context.evaluated_depsgraph_get()
for nm in TEST:
  a = next((x for n, x in acts.items() if n == nm or n.startswith(nm)), None)
  if not a: continue
  arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  f0, f1 = map(int, a.frame_range); worst = []
  for f in np.linspace(f0, f1, 5).astype(int):
    sc.frame_set(int(f)); dg.update(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    p = np.array([vv.co[:] for vv in me.vertices]); ev.to_mesh_clear()
    rr = (np.linalg.norm(p[edges[:, 0]] - p[edges[:, 1]], axis=1) / L0)[ok_]
    worst.append((float(np.percentile(rr, 99.5)), float(np.percentile(rr, 0.5))))
  per[nm] = {'stretch_p995': round(max(w[0] for w in worst), 3), 'squash_p005': round(min(w[1] for w in worst), 3)}
st = [p['stretch_p995'] for p in per.values()] or [9]; sq = [p['squash_p005'] for p in per.values()] or [0]
G = {'coverage': rep['unweighted'] <= 0.01, 'leak': rep['cross_side_leak'] <= 0.02, 'stretch': max(st) <= 2.4, 'collapse': min(sq) >= 0.2, 'clips': len(per) >= 6}
print('LEGACY', 'PASS' if all(G.values()) else 'FIX', json.dumps(G), json.dumps({'stretch': max(st), 'squash': min(sq), **rep}))
