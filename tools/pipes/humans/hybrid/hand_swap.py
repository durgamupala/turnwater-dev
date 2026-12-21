# Replace both scan hands with the dressed rig's D-body hands (the raw scan hands are low-poly, unwelded and baked with
# glossy smears: claw tips, dark wedges between the knuckles, grey decals on the backs). The D-body hand has clean
# rounded fingers + nails and its own skin texture; it is smoothed once and its tone gain-matched to the scan hand.
# Run in place of hand_mirror.py, before wrist_wrap.py (the wrap covers the scan/D join at the wrist).
#   blender -b -P hand_swap.py -- IN.glb HAND_SRC.glb OUT.glb   (HAND_SRC: a dressed rig whose dress_body still has hands, e.g. v1)
#   env HS_DROP_W .05 (scan faces with hand-family weight above this go), HS_KEEP_W .3 (D faces kept as hand),
#       HS_SUB 1 (smooth subdivisions), HS_TONE .8 (extra gain), HS_DETAIL .55 (texture detail kept), HS_ROUGH .55
import bpy, bmesh, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == 'ARMATURE'); so = next(o for o in sc.objects if o.type == 'MESH' and o.name.endswith('_scan'))
have = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=A[1]); new = [o for o in bpy.data.objects if o not in have]
db = next(o for o in new if o.type == 'MESH' and o.name.startswith('dress_body'))
FAM = ('hand_', 'thumb_', 'index_', 'middle_', 'ring_', 'pinky_')
hair = {i for i, m in enumerate(so.data.materials) if m and 'hair' in m.name}
def famw(o, bm):
  gi = {g.index for g in o.vertex_groups if g.name.startswith(FAM)}; dl = bm.verts.layers.deform.active
  return {v.index: sum(x for k, x in v[dl].items() if k in gi) for v in bm.verts}
# scan hand tone (texel median of the scan hand faces) for the gain match
sim = next((n.image for m in so.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'hair' not in m.name), None)
bm = bmesh.new(); bm.from_mesh(so.data); w = famw(so, bm); uvl = bm.loops.layers.uv.active
dl = bm.verts.layers.deform.active
ref = []
if sim is not None:
  W_, H_ = sim.size; px = np.array(sim.pixels[:], dtype=np.float32).reshape(H_, W_, 4)
  for f in bm.faces:
    if f.material_index in hair: continue
    hw = np.mean([w[v.index] for v in f.verts])
    if hw > .5:  # the scan forearm is cut under the sleeve: match the scan hand's own median tone
      u = np.mean([l[uvl].uv[0] for l in f.loops]); vv = np.mean([l[uvl].uv[1] for l in f.loops])
      ref.append(px[min(H_ - 1, int(vv * H_)), min(W_ - 1, int(u * W_)), :3])
dead = [f for f in bm.faces if f.material_index not in hair and np.mean([w[v.index] for v in f.verts]) > float(E('HS_DROP_W', '.05'))]
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(so.data); bm.free()
# the figure's own D body (no hands, but its wrist ring overlaps the new hand: a thin dark line across the wrist)
nd = 0
for o in [o for o in sc.objects if o.type == 'MESH' and o.name.startswith('dress_body') and o not in new]:
  bm = bmesh.new(); bm.from_mesh(o.data); w = famw(o, bm)
  g = [f for f in bm.faces if np.mean([w[v.index] for v in f.verts]) > float(E('HS_KEEP_W', '.02')) * .8]; nd += len(g)
  bmesh.ops.delete(bm, geom=g, context='FACES'); bm.to_mesh(o.data); bm.free()
print('HS_DBODY_WRIST_CUT', nd)
# D hand: keep only hand faces, smooth-subdivide, bind to the figure armature
hb = db.copy(); hb.data = db.data.copy(); sc.collection.objects.link(hb); hb.name = 'ama_hands'
bm = bmesh.new(); bm.from_mesh(hb.data); w = famw(hb, bm)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if np.mean([w[v.index] for v in f.verts]) <= float(E('HS_KEEP_W', '.02'))], context='FACES')
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=float(E('HS_WELD_MM', '1')) / 1000)  # glTF split the D hand at UV seams: a dark crack across the wrist, flaps at the tips
# nail plate edges stay unwelded to the tip (forked/split tips with dark slits): weld harder on the distal finger verts
dl0 = bm.verts.layers.deform.active; gd0 = {g.index for g in hb.vertex_groups if g.name.startswith(FAM[1:]) and ('_03' in g.name or '_04' in g.name)}
tv = [v for v in bm.verts if dl0 and sum(x for k, x in v[dl0].items() if k in gd0) > .3]
bmesh.ops.remove_doubles(bm, verts=tv, dist=float(E('HS_TIP_WELD_MM', '2.5')) / 1000); print('HS_TIP_WELD verts', len(tv))
# small loose islands (nail shells): one stood off the curled pinky as a flat flap
seen = set(); isl = []
for f0 in bm.faces:
  if f0 in seen: continue
  st = [f0]; comp = []; seen.add(f0)
  while st:
    f = st.pop(); comp.append(f)
    for e in f.edges:
      for g in e.link_faces:
        if g not in seen: seen.add(g); st.append(g)
  isl.append(comp)
small = [f for c in isl if len(c) < int(E('HS_ISLAND_MIN', '300')) for f in c]
bmesh.ops.delete(bm, geom=small, context='FACES'); print('HS_ISLANDS', len(isl), 'dropped_faces', len(small))
for _ in range(int(E('HS_SUB', '1'))):
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, smooth=1.0, use_grid_fill=True, smooth_falloff='LINEAR')
# fingertip nail edges stand off as thin flaps: smooth the verts on the distal finger bones (welded mesh, so it holds)
gd = {g.index for g in hb.vertex_groups if g.name.startswith(FAM[1:]) and '_03' in g.name}; dl = bm.verts.layers.deform.active
tip = [v for v in bm.verts if dl and sum(x for k, x in v[dl].items() if k in gd) > .5]
for _ in range(int(E('HS_TIP_SMOOTH', '8'))):
  bmesh.ops.smooth_vert(bm, verts=tip, factor=float(E('HS_TIP_F', '.5')), use_axis_x=True, use_axis_y=True, use_axis_z=True)
print('HS_TIP verts', len(tip))
# the D fingers are long and taper to thorn-like tips (claws in close-ups): shorten the distal segment along its bone
K = float(E('HS_TIP_SHORT', '.65'))
if K < 1:
  Mh = hb.matrix_world; Mi = Mh.inverted(); ns = 0
  for b in arm.data.bones:
    if not (b.name.startswith(FAM[1:]) and '_03_' in b.name): continue
    leaf = b.name.replace('_03_', '_04_leaf_'); gi = {hb.vertex_groups[n].index for n in (b.name, leaf) if n in hb.vertex_groups}
    if not gi: continue
    h = arm.matrix_world @ b.head_local; ax_ = (arm.matrix_world @ b.tail_local - h).normalized()
    for v in bm.verts:
      w = sum(x for k, x in v[dl].items() if k in gi) if dl else 0
      if w < .2: continue
      p = Mh @ v.co; t = (p - h).dot(ax_)
      if t > 0: v.co = Mi @ (p - ax_ * t * (1 - K) * min(1, w)); ns += 1
  print('HS_TIP_SHORT', K, 'verts', ns)
for f in bm.faces: f.smooth = True
bm.to_mesh(hb.data); bm.free()
mw = hb.matrix_world.copy(); hb.parent = arm; hb.matrix_world = mw
for m in hb.modifiers:
  if m.type == 'ARMATURE': m.object = arm
# material: the D skin texture, gain-matched to the scan forearm (sRGB median ratio)
mat = hb.data.materials[0].copy(); hb.data.materials.clear(); hb.data.materials.append(mat); mat.name = 'ama_hand_skin'
nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None)
gain = 1.0
if tex is not None and ref:
  dw, dh = tex.image.size; dp = np.array(tex.image.pixels[:], dtype=np.float32).reshape(dh, dw, 4)
  bm = bmesh.new(); bm.from_mesh(hb.data); uvl = bm.loops.layers.uv.active
  hs = np.array([dp[min(dh - 1, int(l[uvl].uv[1] * dh)), min(dw - 1, int(l[uvl].uv[0] * dw)), :3] for f in bm.faces for l in f.loops]); bm.free()
  r = np.median(np.array(ref), 0); h = np.median(hs, 0); gain = r / np.maximum(h, 1e-3) * float(E('HS_TONE', '.8'))  # .8: the scan hand texels sit lighter than the face/jaw skin (lit side): pale pink hands
  print('HS_TONE ref', np.round(r * 255).astype(int), 'hand', np.round(h * 255).astype(int), 'gain', np.round(gain, 3))
  # glTF exports a factor on baseColor only as one RGBA multiply: bake the gain into a copy of the image instead
  p = dp.copy(); p[..., :3] = np.clip(p[..., :3] * gain, 0, 1)
  # pad the UV islands outward (black gutter bled into a dark line across the wrist seam and dark rims at the fingertips)
  c = p[..., :3]; m = c.sum(-1) > float(E('HS_PAD_T', '.06'))
  for _ in range(int(E('HS_PAD', '12'))):
    acc = np.zeros_like(c); n = np.zeros(m.shape, np.float32)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
      acc += np.roll(c * m[..., None], (dy, dx), (0, 1)); n += np.roll(m, (dy, dx), (0, 1))
    grow = ~m & (n > 0); c[grow] = acc[grow] / n[grow][:, None]; m = m | grow
  # dark rims inside the islands (ragged photo-projection edges): a thin dark line across the wrist, dark fingertip rims.
  # Texels much darker than their neighbourhood take the neighbourhood mean (mild creases stay).
  def box(a, r):
    k = 2 * r + 1; q = np.cumsum(np.cumsum(np.pad(a, ((r + 1, r), (r + 1, r)) + ((0, 0),) * (a.ndim - 2), mode='edge'), 0), 1)
    return (q[k:, k:] - q[:-k, k:] - q[k:, :-k] + q[:-k, :-k]) / (k * k)
  RR = int(E('HS_RIM_R', '8')); bl = box(c, RR); lum = c.mean(-1); bll = bl.mean(-1)
  dark = lum < bll * float(E('HS_RIM_K', '.7')); c[dark] = bl[dark]; print('HS_RIM texels', int(dark.sum()))
  # the D texture's knuckle/tendon marks read as grey bruises and streaks on the back of the hand: soften the detail
  DK = float(E('HS_DETAIL', '.55'))
  if DK < 1: lo = box(c, int(E('HS_DETAIL_R', '6'))); c[:] = np.clip(lo + (c - lo) * DK, 0, 1)
  p[..., :3] = c
  # edited pixels must go through a file: the glTF exporter writes a packed copy's ORIGINAL bytes
  import tempfile; fn = os.path.join(tempfile.mkdtemp(), 'ama_hand_tex.png')
  ni = bpy.data.images.new('ama_hand_tex', dw, dh, alpha=False); ni.pixels[:] = p.ravel(); ni.filepath_raw = fn; ni.file_format = 'PNG'; ni.save()
  img = bpy.data.images.load(fn); img.name = 'ama_hand_tex'; img.pack(); tex.image = img
  for l in list(bsdf.inputs['Base Color'].links): nt.links.remove(l)
  nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = float(E('HS_ROUGH', '.55'))
for nm in ('Subsurface Weight', 'Sheen Weight', 'Coat Weight'):
  if nm in bsdf.inputs: bsdf.inputs[nm].default_value = 0.0
if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = .35
for o in new: bpy.data.objects.remove(o, do_unlink=True)
print('HAND_SWAP scan_dropped', len(dead), 'hand_faces', len(hb.data.polygons), 'ref_n', len(ref))
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_yup=True)
