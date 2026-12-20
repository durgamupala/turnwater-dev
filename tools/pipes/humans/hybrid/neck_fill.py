# Throat sides of the raw scan are torn where hair hung over the neck at capture: loose shards, faces turned inward
# and holes through which the far side of the neck shows (dark glinting slivers). Rebuild that band of skin:
# weld, drop inward-facing faces and small loose islands, fill the holes, relax the patch, borrow skin texels.
#   blender -b -P neck_fill.py -- IN.glb LM3D OUT.glb
#   env NF_TOP_CM 1.5 (below chin), NF_BOT_CM 16, NF_R_CM 9 (radial reach), NF_SIDES 80, NF_ISLAND 40, NF_SMOOTH 6
import bpy, bmesh, sys, os, json, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
L = json.load(open(A[1])); L = L['lm'] if isinstance(L, dict) else L; chin = Vector(L[152])
hair = {i for i, m in enumerate(so.data.materials) if m and 'hair' in m.name}
mw = so.matrix_world; imw = mw.inverted()
top = chin.z - float(E('NF_TOP_CM', '1.5')) / 100; bot = chin.z - float(E('NF_BOT_CM', '16')) / 100
R = float(E('NF_R_CM', '9')) / 100
bm = bmesh.new(); bm.from_mesh(so.data); uv = bm.loops.layers.uv.active
W = lambda v: mw @ v.co
def inz(p, ax): return bot < p.z < top and (Vector((p.x, p.y)) - ax).length < R
skin = [v for v in bm.verts if not all(f.material_index in hair for f in v.link_faces) and v.link_faces]
mid = [W(v) for v in skin if top - .045 < W(v).z < top - .015 and abs(W(v).x - chin.x) < .09]
print('MID', len(mid), 'skin', len(skin))
ax = Vector(((min(p.x for p in mid) + max(p.x for p in mid)) / 2, (min(p.y for p in mid) + max(p.y for p in mid)) / 2))
print('NECK_AXIS', tuple(round(t, 3) for t in ax), 'band', round(bot, 3), round(top, 3))
zone = [v for v in skin if inz(W(v), ax)]
bmesh.ops.remove_doubles(bm, verts=zone, dist=float(E('NF_WELD', '.0008')))
bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
def zf(f): return f.material_index not in hair and inz(mw @ f.calc_center_median(), ax)
# faces turned toward the neck axis (inside-out shards)
dead = []
for f in bm.faces:
  if not zf(f): continue
  c = mw @ f.calc_center_median(); out = Vector((c.x - ax.x, c.y - ax.y, 0)).normalized()
  n = (mw.to_3x3() @ f.normal).normalized()
  if n.dot(out) < float(E('NF_INWARD', '-.2')): dead.append(f)
bmesh.ops.delete(bm, geom=dead, context='FACES')
# hair hung over the throat at capture: those texels are grey (no skin hue) -> drop them, the skinned under-body shows
if E('NF_TEX'):
  from PIL import Image
  Image.MAX_IMAGE_PIXELS = None; T = np.asarray(Image.open(E('NF_TEX')).convert('RGB')).astype(int); TH, TW = T.shape[:2]
  grey = []
  for f in bm.faces:
    if not f.is_valid or not zf(f): continue
    c = sum((l[uv].uv for l in f.loops), f.loops[0][uv].uv * 0) / len(f.loops)
    r, g_, b = T[min(TH - 1, max(0, int((1 - c[1]) * TH))), min(TW - 1, max(0, int(c[0] * TW)))]
    if r - b < int(E('NF_HUE', '14')): grey.append(f)
  bmesh.ops.delete(bm, geom=grey, context='FACES'); print('NF_GREY', len(grey))
# small loose islands in the zone
seen = set(); isl = []
zfaces = [f for f in bm.faces if zf(f)]
for f0 in zfaces:
  if f0 in seen: continue
  st = [f0]; comp = []; seen.add(f0)
  while st:
    f = st.pop(); comp.append(f)
    for e in f.edges:
      for g in e.link_faces:
        if g not in seen and g.material_index not in hair: seen.add(g); st.append(g)
  if len(comp) < int(E('NF_ISLAND', '40')): isl += comp
bmesh.ops.delete(bm, geom=isl, context='FACES')
lone = [v for v in bm.verts if not v.link_faces]; bmesh.ops.delete(bm, geom=lone, context='VERTS')
bm.verts.ensure_lookup_table()
ed = [e for e in bm.edges if e.is_boundary and all(inz(W(v), ax) for v in e.verts)
      and not any(f.material_index in hair for f in e.link_faces)]
res = bmesh.ops.holes_fill(bm, edges=ed, sides=int(E('NF_SIDES', '80')))
filled = list(res['faces'])
if filled: filled = bmesh.ops.triangulate(bm, faces=filled)['faces']
fs_ = set(filled)
good = [f for f in bm.faces if zf(f) and f not in fs_]
kd = KDTree(len(good))
for i, f in enumerate(good): kd.insert(f.calc_center_median(), i)
kd.balance()
for f in filled:
  g = good[kd.find(f.calc_center_median())[1]]; f.material_index = g.material_index
  c = sum((l[uv].uv for l in g.loops), g.loops[0][uv].uv * 0) / len(g.loops); gl = [l[uv].uv for l in g.loops]
  for k, l in enumerate(f.loops): l[uv].uv = c + (gl[k % len(gl)] - c) * .7
rv = {v for f in filled for v in f.verts}
rv |= {w for v in list(rv) for e in v.link_edges for w in e.verts if inz(W(w), ax)}
for _ in range(int(E('NF_SMOOTH', '6'))):
  bmesh.ops.smooth_laplacian_vert(bm, verts=list(rv), lambda_factor=.5, lambda_border=0, use_x=True, use_y=True, use_z=True, preserve_volume=True)
for f in bm.faces:
  if zf(f): f.smooth = True
bm.normal_update()
bm.to_mesh(so.data); bm.free()
print('NECK_FILL inward', len(dead), 'islands', len(isl), 'boundary', len(ed), 'filled', len(filled))
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_yup=True, export_apply=False)
