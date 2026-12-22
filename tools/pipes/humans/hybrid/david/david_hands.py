# Split David's D-body hands into their own mesh (david_hands), weld the glTF seams, smooth-subdivide, round the tips,
# raise knuckles (MCP dorsal bumps + PIP/DIP pads) and the back-of-hand tendons. Material stays skin.001 (maps from s1).
#   blender -b -P david_hands.py -- IN.glb OUT.glb   env DH_KEEP_W .3 DH_WELD_MM 1.5 DH_TIP_WELD_MM 2.5 DH_SUB 1 DH_TIP_SHORT .85
#   DH_MCP_MM 2.2 DH_PIP_MM 1.1 DH_TENDON_MM .6
import bpy, bmesh, sys, os, numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
for o in [o for o in sc.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); db = bpy.data.objects['dress_body']
FAM = ('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
Mw = arm.matrix_world; B = {b.name: (Mw @ b.head_local, Mw @ b.tail_local) for b in arm.data.bones}
def famw(o, bm):
  gi = {g.index for g in o.vertex_groups if g.name.startswith(FAM)}; dl = bm.verts.layers.deform.active
  return {v.index: sum(x for k, x in v[dl].items() if k in gi) for v in bm.verts}
KW = E('DH_KEEP_W', '.3')
def handface(f, w): return f.material_index == 0 and np.mean([w[v.index] for v in f.verts]) > KW
hb = db.copy(); hb.data = db.data.copy(); sc.collection.objects.link(hb); hb.name = 'david_hands'
# body: drop the hand faces
bm = bmesh.new(); bm.from_mesh(db.data); w = famw(db, bm)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if handface(f, w)], context='FACES'); bm.to_mesh(db.data); bm.free()
bm = bmesh.new(); bm.from_mesh(hb.data); w = famw(hb, bm)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not handface(f, w)], context='FACES')
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=E('DH_WELD_MM', '1.5') / 1000)
dl = bm.verts.layers.deform.active
gd0 = {g.index for g in hb.vertex_groups if g.name.startswith(FAM[1:]) and ('_03' in g.name or '_04' in g.name)}
tv = [v for v in bm.verts if sum(x for k, x in v[dl].items() if k in gd0) > .3]
bmesh.ops.remove_doubles(bm, verts=tv, dist=E('DH_TIP_WELD_MM', '2.5') / 1000)
seen = set(); small = []
for f0 in bm.faces:
  if f0 in seen: continue
  st = [f0]; comp = []; seen.add(f0)
  while st:
    f = st.pop(); comp.append(f)
    for e in f.edges:
      for g in e.link_faces:
        if g not in seen: seen.add(g); st.append(g)
  if len(comp) < 300: small += comp
bmesh.ops.delete(bm, geom=small, context='FACES'); print('DH small faces dropped', len(small))
for _ in range(int(E('DH_SUB', '1'))):
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, smooth=1.0, use_grid_fill=True, smooth_falloff='LINEAR')
dl = bm.verts.layers.deform.active
gid = {g.name: g.index for g in hb.vertex_groups}
def wn(v, names): return sum(v[dl].get(gid[n], 0) for n in names if n in gid)
gd = {g.index for g in hb.vertex_groups if g.name.startswith(FAM[1:]) and '_03' in g.name}
tip = [v for v in bm.verts if sum(x for k, x in v[dl].items() if k in gd) > .5]
for _ in range(int(E('DH_TIP_SMOOTH', '6'))): bmesh.ops.smooth_vert(bm, verts=tip, factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
Mh = hb.matrix_world; Mi = Mh.inverted()
K = E('DH_TIP_SHORT', '.85')
for b in arm.data.bones:
  if not (b.name.startswith(FAM[1:]) and '_03_' in b.name): continue
  leaf = b.name.replace('_03_', '_04_leaf_'); h, t_ = B[b.name]; ax = (t_ - h).normalized()
  for v in bm.verts:
    ww = wn(v, [b.name, leaf])
    if ww < .2: continue
    p = Mh @ v.co; t = (p - h).dot(ax)
    if t > 0: v.co = Mi @ (p - ax * t * (1 - K) * min(1, ww))
# knuckles: per finger, bumps on the dorsal side at the joint heads (MCP = *_01 tail/_02 head, PIP = _02->_03, DIP = _03 head)
up = Vector((0, 0, 1)); bm.normal_update()
P = [Mh @ v.co for v in bm.verts]; N = [(Mh.to_3x3() @ v.normal).normalized() for v in bm.verts]
disp = [Vector() for _ in bm.verts]
for s in 'lr':
  for f in ('index', 'middle', 'ring', 'pinky', 'thumb'):
    for k, amp, rad in ((2, E('DH_MCP_MM', '2.2'), .0085), (3, E('DH_PIP_MM', '1.1'), .006)):
      nm = f'{f}_0{k}_{s}'
      if nm not in B: continue
      J = B[nm][0]; ax = (B[nm][1] - J).normalized(); dors = (up - ax * up.dot(ax)).normalized()
      if f == 'thumb': amp *= .6
      for i, v in enumerate(bm.verts):
        d = P[i] - J
        if d.length > rad * 2.2: continue
        a = d.dot(ax); r2 = (d - ax * a).length; side = N[i].dot(dors)
        if side <= .2: continue
        g = np.exp(-(a / (rad * .55)) ** 2) * np.exp(-((d - ax * a).dot(ax.cross(dors)) / (rad * .7)) ** 2) * (side - .2) / .8
        disp[i] += N[i] * (amp / 1000) * g
  # tendons on the back of the hand: ridges from the wrist toward each MCP
  h0 = B['hand_' + s][0]
  for f in ('index', 'middle', 'ring', 'pinky'):
    J = B[f'{f}_02_{s}'][0] if f'{f}_02_{s}' in B else None
    if J is None: continue
    seg = J - h0; L = seg.length; ax = seg / L
    for i, v in enumerate(bm.verts):
      d = P[i] - h0; a = d.dot(ax)
      if a < .25 * L or a > .95 * L: continue
      side = N[i].dot(up)
      if side < .5: continue
      lat = (d - ax * a).length
      g = np.exp(-(lat / .0022) ** 2) * min(1, (a / L - .25) / .25) * min(1, (.95 - a / L) / .15)
      disp[i] += N[i] * (E('DH_TENDON_MM', '.6') / 1000) * g * (side - .5) / .5
nd = 0
for v, dv in zip(bm.verts, disp):
  if dv.length > 1e-6: v.co = Mi @ ((Mh @ v.co) + dv); nd += 1
print('DH displaced', nd)
for f in bm.faces: f.smooth = True
bm.to_mesh(hb.data); bm.free()
if 'DH_NOEXPORT' not in os.environ:
  bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_yup=True, export_apply=False, export_image_format='AUTO', export_jpeg_quality=92)
  print('DH wrote', A[1])
