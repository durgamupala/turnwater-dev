# Rawhide wrist wraps over the scan wrist (the raw scan is torn at both wrists: ragged shards + navy texels).
# Era-right (thong-wound hide strip), fitted to the scan forearm, skinned to lowerarm/hand.
#   blender -b -P wrist_wrap.py -- IN.glb OUT.glb   env WRAP_LEN .085 (m up from the wrist), WRAP_OFS .004, WRAP_START .006
#   WRAP_CUT 1: delete scan faces fully inside the wrap (no poke-through when the wrist bends)
import bpy, bmesh, sys, os, math, numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); Ma = arm.matrix_world
so = next(o for o in sc.objects if o.type == 'MESH' and o.name.endswith('_scan'))
Ms = so.matrix_world; V = np.array([(Ms @ v.co)[:] for v in so.data.vertices])
hairmat = {i for i, m in enumerate(so.data.materials) if m and 'hair' in m.name}
skinv = np.zeros(len(V), bool)
for p in so.data.polygons:
  if p.material_index not in hairmat: skinv[list(p.vertices)] = True
L = float(E('WRAP_LEN', '.085')); OF = float(E('WRAP_OFS', '.004')); ST = float(E('WRAP_START', '.006'))
NA, NR = 40, 18
src = next((m for o in sc.objects if o.type == 'MESH' and 'belt' in o.name for m in o.data.materials if m), None)
made = []
for s in (tuple(E('WRAP_SIDES', 'lr')) if E('WRAP_TUBE', '1') == '1' else ()):  # WRAP_TUBE=0: garment has its own wrist band; keep cuts/fills only
  bl = arm.data.bones['lowerarm_' + s]; bh = arm.data.bones['hand_' + s]
  w0 = Ma @ bh.head_local; e0 = Ma @ bl.head_local; ax = (e0 - w0).normalized()
  ref = Vector((0, 0, 1)) if abs(ax.z) < .9 else Vector((1, 0, 0))
  b1 = ax.cross(ref).normalized(); b2 = ax.cross(b1)
  d = V - np.array(w0[:]); t = d @ np.array(ax[:])
  pr = d - np.outer(t, ax[:]); r = np.linalg.norm(pr, axis=1)
  ang = np.arctan2(pr @ np.array(b2[:]), pr @ np.array(b1[:]))
  sel = skinv & (t > ST - .01) & (t < ST + L + .01) & (r < .07)
  R = np.zeros((NR, NA))
  for i in range(NR):
    ti = ST + L * i / (NR - 1)
    m = sel & (abs(t - ti) < .008)
    for j in range(NA):
      aj = -math.pi + 2 * math.pi * j / NA
      dd = np.abs((ang[m] - aj + math.pi) % (2 * math.pi) - math.pi)
      mm = dd < 2 * math.pi / NA * 1.5
      R[i, j] = np.percentile(r[m][mm], 97) if mm.sum() > 2 else np.nan
  # fill gaps + smooth around the ring and along
  for i in range(NR):
    row = R[i]; ok = ~np.isnan(row)
    if ok.sum() == 0: row[:] = .03
    else: row[~ok] = np.interp(np.where(~ok)[0], np.where(ok)[0], row[ok], period=NA)
  for i in range(NR):  # radius outliers (a body or sleeve vertex caught in a bin) made spikes: clamp to the ring median
    med = np.median(R[i]); R[i] = np.clip(R[i], med * .8, med * 1.22)
  for _ in range(3):
    R = (np.roll(R, 1, 1) + 2 * R + np.roll(R, -1, 1)) / 4
    R[1:-1] = (R[:-2] + 2 * R[1:-1] + R[2:]) / 4
  R = np.maximum.accumulate(R[::-1], axis=0)[::-1] * 0 + R  # keep as is
  verts, faces, uvs = [], [], []
  for i in range(NR):
    ti = ST + L * i / (NR - 1)
    for j in range(NA + 1):
      aj = -math.pi + 2 * math.pi * (j % NA) / NA
      # wound thong: a spiral ridge (3 turns over the length) + a rolled edge at both ends
      ph = (j / NA + 3 * i / (NR - 1)) * 2 * math.pi
      bump = .0012 * (0.5 + 0.5 * math.cos(ph * 1.0)) + (.0015 if i in (0, NR - 1) else 0)
      rad = R[i, j % NA] + OF + bump - (.003 if i == NR - 1 else 0)  # no tuck at the hand end: skin poked out there
      p = w0 + ax * ti + (b1 * math.cos(aj) + b2 * math.sin(aj)) * rad
      verts.append(p[:]); uvs.append((j / NA, i / (NR - 1)))
  for i in range(NR - 1):
    for j in range(NA):
      a = i * (NA + 1) + j; faces.append((a, a + 1, a + NA + 2, a + NA + 1))
  me = bpy.data.meshes.new('wrist_wrap_' + s); me.from_pydata(verts, [], faces); me.update()
  uvl = me.uv_layers.new(name='UVMap')
  for poly in me.polygons:
    for li in poly.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
  for poly in me.polygons: poly.use_smooth = True
  ob = bpy.data.objects.new('wrist_wrap_' + s, me); sc.collection.objects.link(ob)
  if E('WRAP_SKIN'):  # skin bridge from hand to inside a garment cuff (covers the torn scan wrist), not a leather wrap
    rgb = [int(x) / 255 for x in E('WRAP_SKIN').split(',')]; sm = bpy.data.materials.get('wrist_skin') or bpy.data.materials.new('wrist_skin')
    sm.use_nodes = True; bs = sm.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (rgb[0] ** 2.2, rgb[1] ** 2.2, rgb[2] ** 2.2, 1)
    bs.inputs['Roughness'].default_value = .6; bs.inputs['Specular IOR Level'].default_value = .2; me.materials.append(sm)
  elif E('WRAP_MAT_FROM'):  # real hide grain: a garment's own material, tinted darker (glTF baseColorFactor) + UV scale
    gm = next((m for o in sc.objects if o.type == 'MESH' and o.name == E('WRAP_MAT_FROM') for m in o.data.materials if m), None)
    if gm:
      wm = gm.copy(); wm.name = 'wrist_rawhide'; tint = [float(x) for x in E('WRAP_TINT', '.55,.42,.33').split(',')]
      b = wm.node_tree.nodes.get('Principled BSDF'); bc = b.inputs['Base Color']
      if bc.is_linked:
        mix = wm.node_tree.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
        wm.node_tree.links.new(bc.links[0].from_socket, mix.inputs['A']); mix.inputs['B'].default_value = (*tint, 1); wm.node_tree.links.new(mix.outputs['Result'], bc)
      else: bc.default_value = (*tint, 1)
      me.materials.append(wm); k = float(E('WRAP_UVS', '.18'))
      for d in uvl.data: d.uv = (d.uv[0] * k + .4, d.uv[1] * k * .5 + .4)
    elif src: me.materials.append(src)
  elif src: me.materials.append(src)
  # weights: copied from the nearest scan skin vertex (the wrap bends exactly as the skin under it)
  kd = KDTree(int(sel.sum())); ids = np.where(sel)[0]
  for n, vi in enumerate(ids): kd.insert(V[vi], n)
  kd.balance(); gn = {g.index: g.name for g in so.vertex_groups}; vg = {}
  for k, p in enumerate(verts):
    acc = {}
    for (co, n, dist) in kd.find_n(p, 6):
      for g in so.data.vertices[ids[n]].groups: acc[gn[g.group]] = acc.get(gn[g.group], 0) + g.weight / 6
    tot = sum(acc.values()) or 1
    for nm, w in acc.items():
      if w / tot < .02: continue
      if nm not in vg: vg[nm] = ob.vertex_groups.new(name=nm)
      vg[nm].add([k], w / tot, 'REPLACE')
  ob.parent = arm; mo = ob.modifiers.new('Armature', 'ARMATURE'); mo.object = arm
  # make the normals point out
  bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
  made.append((ob, w0, ax, R))
  if E('WRAP_CUT', '1') == '1':
    inside = set(np.where(skinv & (r < .07) & (t > ST + float(E('WRAP_CUT_IN', '.004'))) & (t < ST + L + float(E('WRAP_CUT_UP', '0'))))[0])  # WRAP_CUT_UP: also the torn scan above the wrap, under the sleeve
    bm = bmesh.new(); bm.from_mesh(so.data)
    dead = [f for f in bm.faces if f.material_index not in hairmat and all(v.index in inside for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(so.data); bm.free()
    V = np.array([(Ms @ v.co)[:] for v in so.data.vertices]); skinv = np.ones(len(V), bool)
    print('WRAP', s, 'scan_cut', len(dead))
# BLUE_CUT: scan faces on the arms whose texels are the old navy tee (blue > red): torn shards peeking from the sleeve
if E('WRAP_TEX'):
  from PIL import Image
  Image.MAX_IMAGE_PIXELS = None; T = np.asarray(Image.open(E('WRAP_TEX')).convert('RGB')); TH, TW = T.shape[:2]
  gi = {g.index for g in so.vertex_groups if g.name.startswith(('lowerarm_', 'upperarm_', 'hand_'))}
  bm = bmesh.new(); bm.from_mesh(so.data); dl = bm.verts.layers.deform.active; uv = bm.loops.layers.uv.active; dead = []
  for f in bm.faces:
    if f.material_index in hairmat: continue
    if np.mean([sum(x for k, x in v[dl].items() if k in gi) for v in f.verts]) < .3: continue
    u = np.mean([l[uv].uv[0] for l in f.loops]); v = np.mean([l[uv].uv[1] for l in f.loops])
    c = T[min(TH - 1, max(0, int((1 - v) * TH))), min(TW - 1, max(0, int(u * TW)))].astype(int)
    if c[2] > c[0] + 4: dead.append(f)
  bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(so.data); bm.free(); print('BLUE_CUT', len(dead))
# HOLE_FILL: pinholes in the scan skin at the hands/wrists (dark triangles): weld by position, fill holes of <= 8 edges,
# new loops take the UV of the nearest existing loop at the same vertex
if E('HOLE_FILL', '1') == '1':
  gi = {g.index for g in so.vertex_groups if g.name.startswith(('lowerarm_', 'hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
  bm = bmesh.new(); bm.from_mesh(so.data); dl = bm.verts.layers.deform.active; uv = bm.loops.layers.uv.active
  zone = [v for v in bm.verts if sum(x for k, x in v[dl].items() if k in gi) > .5]
  bmesh.ops.remove_doubles(bm, verts=zone, dist=.0003)
  bm.verts.ensure_lookup_table(); before = len(bm.faces)
  ed = [e for e in bm.edges if e.is_boundary and all(sum(x for k, x in v[dl].items() if k in gi) > .5 for v in e.verts)]
  res = bmesh.ops.holes_fill(bm, edges=ed, sides=int(E('HOLE_SIDES', '8')))
  for f in res['faces']:
    f.material_index = next((g.material_index for v in f.verts for g in v.link_faces if g is not f), 0)
    nb = next((g for e in f.edges for g in e.link_faces if g is not f), None)
    if nb:  # one neighbouring face's UV centre for every loop: a flat patch of the skin next to it (no stretched texels)
      cu = sum((l2[uv].uv for l2 in nb.loops), nb.loops[0][uv].uv * 0) / len(nb.loops)
      gl = [l2[uv].uv.copy() for l2 in nb.loops]  # borrow the neighbour's texel patch (a flat texel read as a dark triangle decal)
      for k, l in enumerate(f.loops): l[uv].uv = cu + (gl[k % len(gl)] - cu) * .7
  # fingers: low-poly scan tips read faceted -> smooth shading + a light volume-keeping Laplacian on finger verts
  fi = {g.index for g in so.vertex_groups if g.name.startswith(('thumb_', 'index_', 'middle_', 'ring_', 'pinky_'))}
  if int(E('FINGER_SUB', '0')):  # low-poly scan fingers read as claws: one smooth subdivision of the finger faces
    fe = {e for v in bm.verts if v.is_valid and sum(x for k, x in v[dl].items() if k in fi) > .3 for e in v.link_edges}
    bmesh.ops.subdivide_edges(bm, edges=list(fe), cuts=1, smooth=1.0, use_grid_fill=True, use_smooth_even=True)
    bm.verts.ensure_lookup_table()
  fv = [v for v in bm.verts if v.is_valid and sum(x for k, x in v[dl].items() if k in fi) > .5]
  for _ in range(int(E('FINGER_SMOOTH', '3'))):
    bmesh.ops.smooth_laplacian_vert(bm, verts=fv, lambda_factor=.4, lambda_border=0, use_x=True, use_y=True, use_z=True, preserve_volume=True)
  for f in bm.faces:
    if any(v in set(fv) for v in f.verts[:1]): f.smooth = True
  bm.to_mesh(so.data); bm.free(); print('HOLE_FILL', len(res['faces']), 'finger_verts', len(fv))
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_yup=True, export_apply=False)
print('WRAP_DONE', A[1])
