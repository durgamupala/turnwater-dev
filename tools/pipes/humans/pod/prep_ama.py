# PREP (CPU) for the Ama face pod render (face/skin thread, 20 Dec). Opens the hair thread's strand blend (r7 figure + ~71k strands),
# adds the lash mesh, optional texture swap, and renders close-ups (+ turntable frames) under the game sky.
#   blender -b -P render_ama.py -- HAIR.blend LASHES.glb SKY.hdr OUTDIR [TEX.jpg|-] [MODE]
# MODE: close (4 portraits) | turn (N frames orbit) | all.  env: SPP, RX, RY, FRAMES, QUICK=1 (CPU test)
import bpy, sys, os, math, json
import numpy as np
from mathutils import Vector
#   blender -b -P prep_ama.py -- IN.blend|IN.glb LASHES.glb OUT.blend [TEX|-]   env LM3D, POSE_CLIP/POSE_FRAC/MOTION (pose a glb)
A = sys.argv[sys.argv.index('--') + 1:]; BL, LG, OUTB = A[:3]; TEX = A[3] if len(A) > 3 and A[3] != '-' else None
E = lambda k, d: os.environ.get(k, d)
if BL.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=BL)
else: bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=BL)
sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
for o in bpy.data.objects:
  if o.type == 'MESH' and o.name.startswith('ama_scan') and o.name != 'ama_scan': o.name = 'ama_scan'
for o in list(bpy.data.objects):
  if o.type == 'MESH' and len(o.data.vertices) < 100: bpy.data.objects.remove(o, do_unlink=True)   # stray icosphere
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=LG)
new = [o for o in bpy.data.objects if o not in before]; lash = next(o for o in new if o.name.endswith('_lashes'))
src_scan = next((o for o in new if o.type == 'MESH' and o.name.startswith('ama_scan')), None)
SRC = None
if src_scan is not None:
  SRC = np.empty(len(src_scan.data.vertices) * 3); src_scan.data.vertices.foreach_get('co', SRC); SRC = SRC.reshape(-1, 3)
for o in new:
  if o is not lash: bpy.data.objects.remove(o, do_unlink=True)
lash.parent = arm; lash.matrix_parent_inverse = arm.matrix_world.inverted()
for m in list(lash.modifiers): lash.modifiers.remove(m)
md = lash.modifiers.new('arm', 'ARMATURE'); md.object = arm
if TEX:
  scan = bpy.data.objects['ama_scan']; m = scan.data.materials[0]
  ti = max((n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), key=lambda n: n.image.size[0]); ti.image = bpy.data.images.load(TEX)
# hair shell pieces that sit on the face or the neck (dark skin flecks the shell classifier took, jaw-side locks) read
# as black shards under real strands: shell faces inside the face oval go back to skin; those under the jaw in front
# of the neck axis are removed (LM3D = MediaPipe landmarks raycast on the rest figure)
LM3 = E('LM3D', '')
if LM3:
  import bmesh
  L3 = np.array([p if p is not None else [np.nan] * 3 for p in json.load(open(LM3))])
  OV = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
  so_ = bpy.data.objects['ama_scan']; mi = [m.name for m in so_.data.materials]
  if 'hair_shell' in mi:
    hs, sk = mi.index('hair_shell'), 0
    from matplotlib.path import Path as MP
    ov = L3[OV][:, [0, 2]]; ov = ov[~np.isnan(ov).any(1)]; path = MP(ov)
    chin = L3[152]; Mw_ = np.array(so_.matrix_world)
    fh = L3[10]; brow_z = float(np.nanmax(L3[[105, 334, 66, 296], 2])); hl_on = E('HAIRLINE', '1') == '1'
    bm = bmesh.new(); bm.from_mesh(so_.data); to_del = []; back = 0
    for f in bm.faces:
      if f.material_index != hs: continue
      p = Mw_[:3, :3] @ np.array(f.calc_center_median()) + Mw_[:3, 3]
      if path.contains_point((p[0], p[2])) and p[1] < chin[1] + 0.06 and p[2] > chin[2] + 0.005: f.material_index = sk; back += 1
      elif p[2] < chin[2] + 0.02 and p[1] < chin[1] + 0.09 and abs(p[0] - chin[0]) < 0.11: to_del.append(f)
      elif hl_on and p[2] > brow_z + 0.01 and p[1] < fh[1] + float(E('HAIRLINE_DEPTH_CM', '4')) / 100 and abs(p[0] - fh[0]) < float(E('HAIRLINE_HALF_CM', '8')) / 100: to_del.append(f)   # front hairline: the scan's own short hair under the headband
    # throat pieces: back to skin AND back to the figure's own surface (the shell step pulled them in 12 mm)
    rv = set()
    for f in to_del:
      f.material_index = sk; rv.update(v.index for v in f.verts)
    if SRC is not None and len(SRC) == len(bm.verts):
      bm.verts.ensure_lookup_table()
      for i in rv: bm.verts[i].co = SRC[i]
    bm.to_mesh(so_.data); bm.free(); print('SHELL_FIX', json.dumps({'to_skin': back, 'throat_restored': len(to_del), 'verts': len(rv)}))
  # the backing body shows through where the locks were: give it her neck tone there (median scan neck texel)
  bo = bpy.data.objects.get('ama_back')
  if bo is not None and 'Color' in bo.data.color_attributes:
    NT = [float(x) for x in E('NECK_RGB_LIN', '0.054,0.031,0.021').split(',')]
    ca = bo.data.color_attributes['Color']; Mb = np.array(bo.matrix_world); chin = L3[152]; n_ = 0
    for i, v in enumerate(bo.data.vertices):
      p = Mb[:3, :3] @ np.array(v.co) + Mb[:3, 3]
      if chin[2] - 0.12 < p[2] < chin[2] + 0.05 and abs(p[0] - chin[0]) < 0.12 and p[1] < chin[1] + 0.14:
        n_ += 1
        if ca.domain == 'POINT': ca.data[i].color = (*NT, 1)
    if ca.domain == 'CORNER':
      for li, l in enumerate(bo.data.loops):
        p = Mb[:3, :3] @ np.array(bo.data.vertices[l.vertex_index].co) + Mb[:3, 3]
        if chin[2] - 0.12 < p[2] < chin[2] + 0.05 and abs(p[0] - chin[0]) < 0.12 and p[1] < chin[1] + 0.14: ca.data[li].color = (*NT, 1)
    print('BACK_NECK', n_)
# optional pose (game clip) for 8-side shots
CL = E('POSE_CLIP', '')
if CL:
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=E('MOTION', '')); 
  for o in [o for o in bpy.data.objects if o not in b0]: bpy.data.objects.remove(o, do_unlink=True)
  act = bpy.data.actions.get(CL) or next(a for a in bpy.data.actions if a.name.startswith(CL))
  arm.animation_data_create(); arm.animation_data.action = act
  try:
    sl = act.slots[0] if hasattr(act, 'slots') and len(act.slots) else None
    if sl: arm.animation_data.action_slot = sl
  except Exception as e: print('slot', e)
  f0, f1 = act.frame_range; sc.frame_set(int(f0 + (f1 - f0) * float(E('POSE_FRAC', '0.25'))))
  print('POSED', act.name, sc.frame_current)
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True)
print('PREP_DONE', OUTB)
