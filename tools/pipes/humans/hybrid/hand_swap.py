# Replace both scan hands with the dressed rig's D-body hands (the raw scan hands are low-poly, unwelded and baked with
# glossy smears: claw tips, dark wedges between the knuckles, grey decals on the backs). The D-body hand has clean
# rounded fingers + nails and its own skin texture; it is smoothed once and its tone gain-matched to the scan hand.
# Run in place of hand_mirror.py, before wrist_wrap.py (the wrap covers the scan/D join at the wrist).
#   blender -b -P hand_swap.py -- IN.glb HAND_SRC.glb OUT.glb   (HAND_SRC: a dressed rig whose dress_body still has hands, e.g. v1)
#   env HS_DROP_W .05 (scan faces with hand-family weight above this go), HS_KEEP_W .3 (D faces kept as hand),
#       HS_SUB 1 (smooth subdivisions), HS_TONE 1.0 (extra gain), HS_ROUGH .55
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
  g = [f for f in bm.faces if np.mean([w[v.index] for v in f.verts]) > float(E('HS_KEEP_W', '.3')) * .8]; nd += len(g)
  bmesh.ops.delete(bm, geom=g, context='FACES'); bm.to_mesh(o.data); bm.free()
print('HS_DBODY_WRIST_CUT', nd)
# D hand: keep only hand faces, smooth-subdivide, bind to the figure armature
hb = db.copy(); hb.data = db.data.copy(); sc.collection.objects.link(hb); hb.name = 'ama_hands'
bm = bmesh.new(); bm.from_mesh(hb.data); w = famw(hb, bm)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if np.mean([w[v.index] for v in f.verts]) <= float(E('HS_KEEP_W', '.3'))], context='FACES')
for _ in range(int(E('HS_SUB', '1'))):
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, smooth=1.0, use_grid_fill=True, smooth_falloff='LINEAR')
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
  r = np.median(np.array(ref), 0); h = np.median(hs, 0); gain = r / np.maximum(h, 1e-3) * float(E('HS_TONE', '1.0'))
  print('HS_TONE ref', np.round(r * 255).astype(int), 'hand', np.round(h * 255).astype(int), 'gain', np.round(gain, 3))
  # glTF exports a factor on baseColor only as one RGBA multiply: bake the gain into a copy of the image instead
  img = tex.image.copy(); img.name = 'ama_hand_tex'; p = dp.copy(); p[..., :3] = np.clip(p[..., :3] * gain, 0, 1)
  img.pixels[:] = p.ravel(); img.pack(); tex.image = img
  for l in list(bsdf.inputs['Base Color'].links): nt.links.remove(l)
  nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Roughness'].default_value = float(E('HS_ROUGH', '.55'))
for nm in ('Subsurface Weight', 'Sheen Weight', 'Coat Weight'):
  if nm in bsdf.inputs: bsdf.inputs[nm].default_value = 0.0
if 'Specular IOR Level' in bsdf.inputs: bsdf.inputs['Specular IOR Level'].default_value = .35
for o in new: bpy.data.objects.remove(o, do_unlink=True)
print('HAND_SWAP scan_dropped', len(dead), 'hand_faces', len(hb.data.polygons), 'ref_n', len(ref))
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_yup=True)
