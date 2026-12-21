# Drop whole coil curls (connected islands of the hair thread's ama_coils glb) that enter the throat box in front of and
# under the jaw (they read as glossy shards on the throat in close-ups).
#   blender -b -P coil_cut.py -- COILS.glb LM3D.json OUT.glb   env CC_KEEP 1 (fraction of curls kept, even spread), CC_X .10, CC_BACK .07 (m behind the chin), CC_UP .015
import bpy, bmesh, sys, os, json, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
chin = np.array(json.load(open(A[1]))[152], float)  # MediaPipe landmark 152 = chin, raycast to 3D (same as compose_dressed)
cloth = None
if E('CC_CLOTH'):  # CC_CLOTH=<composed figure glb>: also drop curls that pass inside the tunic (dark dashes on its back)
  from mathutils.bvhtree import BVHTree
  from mathutils import Vector
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=E('CC_CLOTH'))
  co = next(o for o in bpy.data.objects if o not in before and o.type == 'MESH' and o.name.startswith(E('CC_CLOTH_OBJ', 'hide_coat_ama_long')))
  cloth = BVHTree.FromObject(co, bpy.context.evaluated_depsgraph_get())
  for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
nclo = 0
X = float(E('CC_X', '.10')); BK = float(E('CC_BACK', '.07')); UP = float(E('CC_UP', '.015')); tot = 0
for o in [o for o in bpy.data.objects if o.type == 'MESH' and 'coil' in o.name]:
  dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg).to_mesh()  # as rendered (skinned to the glb's pose)
  EV = np.array([o.matrix_world @ v.co for v in ev.vertices]); o.evaluated_get(dg).to_mesh_clear()
  bm = bmesh.new(); bm.from_mesh(o.data); M = np.array(o.matrix_world)
  isl = {}; seen = set()
  for v in bm.verts:
    if v.index in seen: continue
    st = [v]; comp = []
    seen.add(v.index)
    while st:
      a = st.pop(); comp.append(a)
      for e in a.link_edges:
        b = e.other_vert(a)
        if b.index not in seen: seen.add(b.index); st.append(b)
    P = EV[[x.index for x in comp]]
    hit = (P[:, 2] < chin[2] + UP) & (np.abs(P[:, 0] - chin[0]) < X) & (P[:, 1] < chin[1] + BK)
    if not hit.any() and cloth is not None:
      for q in P[(P[:, 2] < chin[2] + float(E('CC_CLOTH_DZ', '0'))) & (P[:, 1] > chin[1] + float(E('CC_CLOTH_DY', '.2')))][::2]:  # behind the neck, below chin height
        loc, nrm, i_, d = cloth.find_nearest(Vector(q), .03)
        if loc is not None and ((Vector(q) - loc).dot(nrm) < -.001 or d < float(E('CC_CLOTH_MM', '3')) / 1000): hit = np.array([True]); nclo += 1; break
    nk_ = globals().setdefault('nk_', [0]); nk_[0] += 1
    if not hit.any() and (nk_[0] * 0.6180339887) % 1 > float(E('CC_KEEP', '1')): hit = np.array([True])  # CC_KEEP: thin a LOD's curls evenly to a tri budget
    if hit.any(): isl[len(isl)] = comp
  dv = [v for c in isl.values() for v in c]
  bmesh.ops.delete(bm, geom=dv, context='VERTS'); bm.to_mesh(o.data); bm.free(); tot += len(isl)
  print('COIL_CUT', o.name, 'curls_dropped', len(isl), 'inside_cloth', nclo)
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_yup=True)
