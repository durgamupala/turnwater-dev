# Props pipeline, Blender half: raw image-to-3D glb -> real-world size, 3 LODs sharing one PBR material,
# textures resized, and quality renders (Cycles, daylight sky) for the automatic check.
#   blender -b -P lod.py -- RAW.glb OUT_DIR ID SIZE_M TRIS [TEX]
import bpy, sys, os, math, mathutils, json
a = sys.argv[sys.argv.index('--') + 1:]
RAW, OUT, ID, SIZE, TRIS = a[0], a[1], a[2], float(a[3]), int(a[4]); TEX = int(a[5]) if len(a) > 5 else 1024
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=RAW)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# opening panels (craft.py nodes mv_*: doors, tailgate, bonnet) stay their own meshes: same steps, own LOD nodes,
# hinge moved with them (RAW.movers.json -> OUT/movers.json)
MV = [o for o in ms if o.name.startswith('mv_')]; ms = [o for o in ms if o not in MV]
MVJ = json.load(open(RAW[:-4] + '.movers.json')) if MV and os.path.exists(RAW[:-4] + '.movers.json') else []
for o in MV:
  o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = mathutils.Matrix.Identity(4)
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.parent = None
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o != ob and o not in MV: bpy.data.objects.remove(o)
XF = mathutils.Matrix.Identity(4)   # everything done to the body's mesh, done to the panels and hinges too
# normal maps from image-to-3D lean green-flipped (job 43 audit 12 Dec: gen clay_pot/basket/fire_stones read 1.26-1.35,
# 0.74-0.79 once G is inverted; real OpenGL maps 0.35-1.13): bumps lit from the wrong side. Measure each one (qa/glb_audit
# normal_flip, top-down rows) and invert G when the flipped reading is clearly the integrable one.
try:
  import numpy as _npn
  def _nflip(n):   # same measure as qa/glb_audit.normal_flip (that module needs PIL, which Blender's python lacks)
    x = n[..., 0] * 2 - 1; y = n[..., 1] * 2 - 1; z = _npn.clip(n[..., 2] * 2 - 1, 0.2, 1); p = -x / z; q = y / z
    dp = (p[2:, 1:-1] - p[:-2, 1:-1]) / 2; dq = (q[1:-1, 2:] - q[1:-1, :-2]) / 2
    a_ = float(_npn.abs(dp - dq).mean()); b_ = float(_npn.abs(dp + dq).mean()); return a_ / max(b_, 1e-9), max(a_, b_)
  for _m in {m for o in [ob] + MV for m in o.data.materials if m and m.node_tree}:
    for _nd in _m.node_tree.nodes:
      if _nd.type == 'NORMAL_MAP' and _nd.inputs['Color'].links and _nd.inputs['Color'].links[0].from_node.type == 'TEX_IMAGE':
        _im = _nd.inputs['Color'].links[0].from_node.image
        if not _im or _im.get('tw_g_fixed'): continue
        _w, _h = _im.size; _px = _npn.array(_im.pixels[:], _npn.float32).reshape(_h, _w, 4)
        _r1, _sig = _nflip(_px[::-1, :, :3]); _f = _px[::-1, :, :3].copy(); _f[..., 1] = 1 - _f[..., 1]; _r2, _ = _nflip(_f)
        if _sig >= 0.004 and _r1 > float(os.environ.get('NORMAL_FIX_AT', '1.15')) and _r2 < 1.0:
          _px[..., 1] = 1 - _px[..., 1]; _im.pixels[:] = _px.ravel(); _im.pack(); _im['tw_g_fixed'] = 1
        print('NORMAL_FLIP', _im.name, round(_r1, 2), '->', round(_r2, 2), 'fixed' if _im.get('tw_g_fixed') else 'kept')
except Exception as _e: print('NORMAL_FLIP_SKIP', repr(_e)[:80])
# stand it on the ground the way it would really rest. Pixal3D keeps the photo's camera tilt, so every convex-hull
# support plane is a candidate rest pose. Default: the biggest flat base within 55 degrees of the photo's "down".
# But if another rest pose is far more stable (support area / centre-of-mass height), the object would topple onto it
# in reality (a hand axe on its edge, a log on its end), so use that one instead.
import bmesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common')); import outward as _outward
bm = bmesh.new(); bm.from_mesh(ob.data)
cm = sum((v.co for v in bm.verts), mathutils.Vector()) / max(1, len(bm.verts))
hull = bmesh.ops.convex_hull(bm, input=bm.verts, use_existing_faces=False)
planes = {}
for f in [g for g in hull['geom'] if isinstance(g, bmesh.types.BMFace)]:
  n = f.normal.normalized()
  key = (round(n.x * 12), round(n.y * 12), round(n.z * 12))
  a0, v0, d0 = planes.get(key, (0.0, mathutils.Vector(), 0.0))
  ar = f.calc_area(); planes[key] = (a0 + ar, v0 + n * ar, d0 + ar * (f.verts[0].co - cm).dot(n))
bm.free()
REST = {}
if planes:
  cands = []
  for a_, v_, d_ in planes.values():
    n = v_.normalized(); h = max(1e-4, d_ / max(a_, 1e-9))      # centre-of-mass height above that plane
    cands.append((a_ / h, a_, n, h, math.sqrt(a_) / h))     # last: footprint size / CoM height, scale-free
  near = [c for c in cands if c[2].z <= -math.cos(math.radians(55))]
  default = max(near, key=lambda c: c[1]) if near else max(cands, key=lambda c: c[0])
  stablest = max(cands, key=lambda c: c[0])
  # (10 Dec: a stricter rule was tried and reverted. Stability can't tell a pot's mouth from its base: the clay pot
  # came out mouth-down with its base reading as a lid. Containers are fixed afterwards by props/hollow.py, which
  # looks for the open end with rays and flips or cuts; qa/use_props.py then checks the water it holds.)
  pick = stablest if stablest[0] > default[0] * 2.5 else default
  # ANCHORED=1: things built into the ground (towers, posts, racks, buildings) keep their generated base; lying down is
  # "more stable" only for loose objects (10 Dec, invention thread: two 14 m towers were laid on their sides)
  if os.environ.get('ANCHORED') == '1': pick = default
  # KEEP_POSE=1: the generator already built it standing as used (vehicles: a travois rests on its tails and is held
  # at the crossing; lying it on its poles reads as more stable but is wrong). No rest rotation at all.
  q = pick[2].rotation_difference(mathutils.Vector((0, 0, -1))); ang = math.degrees(q.angle)
  if os.environ.get('KEEP_POSE') == '1': ang = 0.0
  if ang > 1.5: ob.data.transform(q.to_matrix().to_4x4()); XF = q.to_matrix().to_4x4() @ XF
  REST = {'rotated_deg': round(ang, 1), 'default_stand_ratio': round(default[4], 3), 'stability': round(pick[0], 4), 'best_stability': round(stablest[0], 4),
          'toppled_to_stable': pick is stablest and pick is not default}
  print('LEVELLED', REST)
# real size: longest side = SIZE metres, base on the ground, centred
vs = [v.co for v in ob.data.vertices]
mn = mathutils.Vector([min(v[i] for v in vs) for i in range(3)]); mx = mathutils.Vector([max(v[i] for v in vs) for i in range(3)])
s = SIZE / max(mx - mn)
_S = mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))); ob.data.transform(_S); XF = _S @ XF
for o in MV: o.data.transform(XF)
for d_ in MVJ:   # points move with the model, directions turn with it (wheels: steer_pivot, steer_axis, bump_dir too)
  for k_ in ('pivot', 'steer_pivot'):
    if d_.get(k_): d_[k_] = list(XF @ mathutils.Vector(d_[k_]))
  for k_ in ('axis', 'steer_axis', 'bump_dir'):
    if d_.get(k_): d_[k_] = list((XF.to_3x3() @ mathutils.Vector(d_[k_])).normalized())
  if d_.get('slide'): d_['slide'] = list(XF.to_3x3() @ mathutils.Vector(d_['slide']))   # sliding leaves: the track vector turns and scales with the model
  if d_.get('R'): d_['R'] = d_['R'] * XF.to_scale()[0]
dims = (mx - mn) * s
# drop floating crumbs: remove loose parts smaller than 0.5% of the vertex count
for o_ in [ob] + MV:
  bpy.ops.object.select_all(action='DESELECT'); o_.select_set(True); bpy.context.view_layer.objects.active = o_
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
  try: bpy.ops.mesh.remove_doubles(threshold=SIZE * 1e-4 if (a[6] if len(a) > 6 else '-') != '-' else min(SIZE * 1e-4, 0.004), use_sharp_edge_from_normals=True)   # crafted (no concept): parts are exact; a 1 km island welded every 10 cm and lost its 28 mm handrail (highward 12 Dec)
  except TypeError: bpy.ops.mesh.remove_doubles(threshold=SIZE * 1e-4 if (a[6] if len(a) > 6 else '-') != '-' else min(SIZE * 1e-4, 0.004))
  bpy.ops.object.mode_set(mode='OBJECT')
  # 14 Dec (highward island): merging by distance scrambled the imported custom split normals (glTF import keeps the
  # source's split normals as custom normals): wide flat plates shaded as dark/white sawtooth bands. The split edges
  # are kept as sharp edges above, the custom normals cleared, so shading = the source's smoothing again
  if o_.type == 'MESH' and o_.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
bpy.context.view_layer.objects.active = ob
raw_tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
# colour match: the baked albedo comes out paler than the photo it came from; match its colour statistics
# (mean, contrast per channel, used texels only) to the object pixels of the concept photo
CONCEPT = a[6] if len(a) > 6 else None
COLOR = {}
if CONCEPT and os.path.exists(CONCEPT):
  import numpy as np
  ci = bpy.data.images.load(CONCEPT); cw, ch = ci.size
  cp = np.array(ci.pixels[:], np.float32).reshape(ch, cw, 4)[..., :3]
  bg = np.median(np.concatenate([cp[:8, :8].reshape(-1, 3), cp[:8, -8:].reshape(-1, 3), cp[-8:, :8].reshape(-1, 3), cp[-8:, -8:].reshape(-1, 3)]), 0)
  fg = cp[np.abs(cp - bg).sum(-1) > 0.12]
  bases = set()
  for m in ob.data.materials:
    if not m or not m.node_tree: continue
    for nd in m.node_tree.nodes:
      if nd.type == 'BSDF_PRINCIPLED' and nd.inputs['Base Color'].links:
        src = nd.inputs['Base Color'].links[0].from_node
        if src.type == 'TEX_IMAGE' and src.image: bases.add(src.image)
  if len(fg) > 500:
    for im in bases:
      w, h = im.size; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
      used = px[:, :3].sum(-1) > 0.02
      if used.sum() < 100: continue
      lum = lambda c: float((c * np.array([0.2126, 0.7152, 0.0722])).sum(-1).mean())
      COLOR['photo_luma'] = round(lum(fg), 3); COLOR['albedo_luma_before'] = round(lum(px[used, :3]), 3)
      if np.abs(px[used, :3].mean(0) - fg.mean(0)).mean() < 0.12:
        COLOR['albedo_vs_photo'] = round(COLOR['albedo_luma_before'] / max(COLOR['photo_luma'], 1e-4), 3); print('COLOUR_OK', im.name); continue
      ma, sa = px[used, :3].mean(0), px[used, :3].std(0) + 1e-4; mc, sc_ = fg.mean(0), fg.std(0)
      px[used, :3] = np.clip((px[used, :3] - ma) / sa * (sc_ * 0.9) + mc, 0, 1)
      im.pixels.foreach_set(px.ravel()); im.update(); im.pack()
      COLOR['albedo_vs_photo'] = round(lum(px[used, :3]) / max(COLOR['photo_luma'], 1e-4), 3); COLOR['matched'] = True
      print('COLOUR_MATCH', im.name, 'mean', [round(float(x), 3) for x in ma], '->', [round(float(x), 3) for x in mc])
# textures: resize every image to TEX (keeps aspect)
for im in bpy.data.images:
  if im.size[0] > TEX: im.scale(TEX, max(1, int(im.size[1] * TEX / im.size[0])))
lods = []; MVL = {}
for i, frac in enumerate((1.0, 0.35, 0.1)):
  o = ob.copy(); o.data = ob.data.copy(); bpy.context.collection.objects.link(o)
  o.name = '%s_LOD%d' % (ID, i)
  n = sum(len(p.vertices) - 2 for p in o.data.polygons); want = max(80, int(TRIS * frac))
  if n > want:
    d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = want / n; d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
    fl_ = _outward.mesh(o.data)   # 18 Dec: decimation turned closed shells inside-out (Highward lobed keel, qa/inverted.py)
    if fl_: print('LOD_OUTWARD', o.name, fl_)
  lods.append((o, sum(len(p.vertices) - 2 for p in o.data.polygons)))
  for m_ in MV:   # panel LODs at the same share: ID_mv_<panel>_LOD<i> (every LOD0 reader sees the whole vehicle)
    p_ = m_.copy(); p_.data = m_.data.copy(); bpy.context.collection.objects.link(p_); p_.name = '%s_%s_LOD%d' % (ID, m_.name, i)
    n_ = len(p_.data.polygons) * 2; w_ = max(40, int(n_ * min(1.0, want / max(n, 1))))
    if n_ > w_:
      d = p_.modifiers.new('dec', 'DECIMATE'); d.ratio = w_ / n_; d.use_collapse_triangulate = True
      bpy.context.view_layer.objects.active = p_; bpy.ops.object.modifier_apply(modifier='dec'); _outward.mesh(p_.data)
    MVL.setdefault(i, []).append(p_)
bpy.data.objects.remove(ob)
for m_ in MV: bpy.data.objects.remove(m_)
if MVJ: json.dump(MVJ, open(os.path.join(OUT, 'movers.json'), 'w'), indent=1); print('LOD_PANELS', [d_['name'] for d_ in MVJ])
for i, (o, n) in enumerate(lods): o.location.x = 0
bpy.ops.object.select_all(action='DESELECT')
for o, _ in lods: o.select_set(True)
for ps_ in MVL.values():
  for p_ in ps_: p_.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '.glb'), use_selection=True, export_format='GLB', export_image_format='AUTO')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(os.path.join(OUT, ID + '.glb')))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)

# ---------- quality renders ----------
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:   # real GPU or an honest CPU (12 Dec: the old loop enabled only the CPU when no OPTIX device listed): qa/cycles_gpu.py
  import os as _o, sys as _s; _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'qa')); _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
  from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 96; sc.cycles.use_denoising = True
sc.render.resolution_x = sc.render.resolution_y = 768
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
nt = w.node_tree; sky = nt.nodes.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
sky.sun_elevation = math.radians(38); sky.sun_rotation = math.radians(140)
try: sky.sun_disc = False
except Exception: pass
sc.view_settings.exposure = -0.6
nt.links.new(sky.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = 0.22
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.2; sun.data.angle = math.radians(1.5); sun.rotation_euler = (math.radians(52), 0, math.radians(140))
bpy.ops.mesh.primitive_plane_add(size=SIZE * 30); g = bpy.context.object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.16, 0.145, 0.125, 1)
gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.95; g.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
c = mathutils.Vector((0, 0, dims.z / 2)); R = max(dims) * 1.75
def shot(name, az, el, dist=1.0, show=0):
  for i, (o, _) in enumerate(lods):
    o.hide_render = (i != show)
    for p_ in MVL.get(i, []): p_.hide_render = (i != show)
  d = mathutils.Vector((math.cos(math.radians(el)) * math.sin(math.radians(az)), -math.cos(math.radians(el)) * math.cos(math.radians(az)), math.sin(math.radians(el))))
  cam.location = c + d * R * dist
  cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
shot('view_front', 25, 18); shot('view_side', 110, 22); shot('view_back', 215, 30)
shot('view_lod2_far', 25, 18, 3.2, 2)
import json
vz = [(lods[0][0].matrix_world @ v.co) for v in lods[0][0].data.vertices]
zmin = min(p.z for p in vz); low = [p for p in vz if p.z < zmin + 0.02 * dims.z]
fw = max((max(p.x for p in low) - min(p.x for p in low)), (max(p.y for p in low) - min(p.y for p in low))) if low else 0
REST['footprint_ratio'] = round(fw / max(dims.x, dims.y, 1e-6), 3)
# render exposure stats for the gate (front view): clipped highlights and mean brightness
try:
  import numpy as np
  ri = bpy.data.images.load(os.path.join(OUT, 'view_front.png')); rp = np.array(ri.pixels[:], np.float32).reshape(-1, 4)[:, :3]
  COLOR['render_clipped'] = round(float((rp.max(-1) > 0.985).mean()), 4); COLOR['render_luma'] = round(float((rp @ np.array([0.2126, 0.7152, 0.0722])).mean()), 3)
except Exception as e: print('render stats failed', e)
json.dump({'id': ID, 'rest': REST, 'color': COLOR, 'raw_tris': raw_tris, 'lod_tris': [n for _, n in lods], 'size_m': [round(x, 3) for x in dims],
           'textures': sorted({'%dx%d' % tuple(im.size) for im in bpy.data.images if im.size[0]})}, open(os.path.join(OUT, 'lod.json'), 'w'))
print('LOD_DONE', ID, [n for _, n in lods])
