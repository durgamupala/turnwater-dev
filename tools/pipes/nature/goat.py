# Goat (and any horned image-to-3D quad) clean-up for the game: real eyeballs + a clean head, rig and clips kept.
#   blender -b -P goat.py -- RIGGED_bl.glb OUT_bl.glb SPEC.json
# 1) head_remesh: the crown between the horns is a crumpled lump of image-to-3D noise -> the head below the horns is
#    cut out, thickened (open scan skin), voxel-remeshed, smoothed, and gets UVs + bone weights back from the original
#    (same method as shaggy.py v4). Horns (thin tubes found by an inward ray) are kept as generated.
# 2) eyes: image-to-3D paints an eye onto a flat head (owner: "no eyes"). The painted iris texels (amber, saturated) are
#    found on the skin, paired left/right, and a real eyeball goes in each socket: a UV sphere with a drawn iris
#    (horizontal bar pupil, as goats have), dark limbal ring, wet clear coat (KHR_materials_clearcoat), set into the head
#    so ~40% stands proud, and the skin over it pushed back into a socket with a dark lid rim. Skinned 100% to 'head'.
# SPEC keys: fwd [0,-1,0], head_remesh {al, voxel_m, shell_m, smooth, smooth_iters, overlap_al, horn_keep_dz},
#            horn_z, horn_thin, eye {r_m, proud, iris_srgb, pupil_w, pupil_h, iris_frac, socket, lid_srgb}
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; SPEC = json.load(open(a[2])) if len(a) > 2 else {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.render.fps = int(SPEC.get('fps', 60))   # quad_rig bakes at 60 fps: importing at 24 put clip ends between frames (gallop loop pop)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):
  if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)   # importer's bone shape
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm)
for ar_ in [arm]:
  if ar_.animation_data: ar_.animation_data.action = None
for pb in arm.pose.bones: pb.matrix_basis = Matrix()
bpy.context.view_layer.update()
REP = {'src': os.path.basename(SRC)}
def lin(c): c = np.array(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)

def geo():
  bm = bmesh.new(); bm.from_mesh(body.data); bm.transform(body.matrix_world); bm.normal_update(); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
  V = np.array([v.co[:] for v in bm.verts]); return bm, BVHTree.FromBMesh(bm), V
F = np.array(SPEC.get('fwd', [0, -1, 0]), float)
bm, bvh, V = geo(); lo, hi = V.min(0), V.max(0); H = hi[2] - lo[2]; amin = (V @ F).min(); aptp = np.ptp(V @ F)
def albedo():
  for n in body.data.materials[0].node_tree.nodes:
    if n.type == 'TEX_IMAGE' and any(l.to_socket.name == 'Base Color' for l in n.outputs[0].links): return n.image
IMG = albedo()

# ---- 1) find the painted eyes BEFORE any remesh (texels are sharp on the original UVs)
def find_eyes():
  me = body.data; W, Hh = IMG.size; px = np.array(IMG.pixels[:], np.float32).reshape(Hh, W, IMG.channels)[..., :3]
  uv = np.zeros(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
  lv = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', lv)
  c = px[(np.mod(uv[:, 1], 1) * (Hh - 1)).astype(int), (np.mod(uv[:, 0], 1) * (W - 1)).astype(int)]
  co = V[lv]; al = (co @ F - amin) / aptp; zf = (co[:, 2] - lo[2]) / H
  mx, mn = c.max(1), c.min(1); sat = (mx - mn) / (mx + 1e-4)
  am = (al > 0.78) & (zf > 0.45) & (zf < SPEC.get('eye_zmax', 0.88)) & (c[:, 0] > c[:, 2] * 1.8) & (sat > 0.55) & (mx > 0.10)
  P = co[am]
  if len(P) < 10: return None
  from scipy.cluster.hierarchy import fcluster, linkage
  lab = fcluster(linkage(P, 'single'), 0.02, 'distance'); cl = []
  for k in np.unique(lab):
    m = lab == k
    if m.sum() >= 8: cl.append((int(m.sum()), P[m].mean(0)))
  best = None   # a pair: same height (+-3 cm), 8-30 cm apart, both high on the head; prefer the biggest painted irises
  for i in range(len(cl)):
    for j in range(i + 1, len(cl)):
      p, q = cl[i][1], cl[j][1]; d = np.linalg.norm(p - q)
      if abs(p[2] - q[2]) < SPEC.get('eye_dz', 0.06) and 0.08 < d < 0.3:   # heads come tilted (n2 20 Dec: 5 cm)
        s = cl[i][0] + cl[j][0] + 200 * (p[2] + q[2])
        if best is None or s > best[0]: best = (s, p, q)
  REP['eye_clusters'] = [[n, [round(float(x), 3) for x in p]] for n, p in cl]
  if best is not None and SPEC.get('eye', {}).get('paint_out', True):   # the painted iris round the new eyeball would show as an orange halo: paint it lid-dark
    near = am.copy(); near[am] = (np.minimum(np.linalg.norm(P - best[1], axis=1), np.linalg.norm(P - best[2], axis=1)) < 0.035)
    X = (np.mod(uv[near, 0], 1) * (W - 1)).astype(int); Y = (np.mod(uv[near, 1], 1) * (Hh - 1)).astype(int)
    full = np.array(IMG.pixels[:], np.float32).reshape(Hh, W, IMG.channels); rr = 3
    hc = c[(al > 0.78) & (zf > 0.45) & ~am]; dark = np.median(hc, 0) * 0.7 if len(hc) else np.array([0.06, 0.045, 0.03])   # surrounding coat, a little darker (black squares read as holes)
    for dy in range(-rr, rr + 1):
      for dx in range(-rr, rr + 1):
        yy, xx = np.clip(Y + dy, 0, Hh - 1), np.clip(X + dx, 0, W - 1); px_ = full[yy, xx, :3]
        hot = (px_[:, 0] > px_[:, 2] * 1.5) & (px_.max(1) > 0.08); g_ = px_[hot].mean(1, keepdims=True); full[yy[hot], xx[hot], :3] = dark * (0.7 + 0.6 * g_ / max(float(px_.mean()), 1e-3))
    IMG.pixels.foreach_set(full.ravel()); IMG.update(); REP['painted_out_loops'] = int(near.sum())
  return None if best is None else (best[1], best[2])
EYES = (np.array(SPEC['eyes_xyz'], float) if SPEC.get('eyes_xyz') else find_eyes()) if SPEC.get('eye', {}) is not None else None   # eyes_xyz: hand-placed pair for bodies whose painted eyes are dark/closed (ox)
REP['eyes'] = None if EYES is None else [[round(float(x), 3) for x in e] for e in EYES]
print('GOAT eyes', REP['eyes'])

# ---- 2) head remesh (crown lumps), horns kept
if SPEC.get('head_remesh'):
  hr = SPEC['head_remesh']; a0 = hr.get('al', 0.8); hz_ = SPEC.get('horn_z', 0.75)
  head_f, horn_f, flap_f = [], set(), set()
  EYE_Z = (min(e[2] for e in EYES) - lo[2]) / H if EYES is not None else hz_ - 0.1; EYE_ZM = lo[2] + EYE_Z * H   # below horn_base_m over the eyes everything (horn roots, crown tuft) is remeshed into one skull
  for f in bm.faces:
    c = f.calc_center_median(); zf_ = (c.z - lo[2]) / H; al_ = (np.array(c[:]) @ F - amin) / aptp
    if al_ <= a0 or zf_ < 0.3: continue
    if c.z > EYE_ZM + hr.get('horn_base_m', 0.14) and zf_ > hz_:   # horn = thick keratin tube (2.5-11.5 cm through); crown flaps are thin sheets (<2 cm) and go to the remesh
      hit = bvh.ray_cast(c - f.normal * 1e-3, -f.normal, SPEC.get('horn_thin', 0.115))
      if hit[0] is not None and hit[3] > SPEC.get('horn_min', 0.025): horn_f.add(f.index); continue
    if zf_ > EYE_Z + hr.get('flap_dz', 0.02) and hr.get('flap_m', 0.02) > 0:   # crown flaps: thin loose sheets above the eyes -> dropped (remeshing them made a blob)
      th = hr.get('flap_m', 0.02); hi_ = bvh.ray_cast(c - f.normal * 1e-3, -f.normal, 0.2)
      if hi_[0] is not None and hi_[3] < th: flap_f.add(f.index); continue
    head_f.append((f.index, al_))
  ha = body.data.attributes.new('tw_horn', 'INT', 'FACE'); hv = np.zeros(len(body.data.polygons), np.int32); hv[list(horn_f)] = 1; ha.data.foreach_set('value', hv)
  src = body.copy(); src.data = body.data.copy(); bpy.context.scene.collection.objects.link(src); src.modifiers.clear()
  hd = body.copy(); hd.data = body.data.copy(); bpy.context.scene.collection.objects.link(hd); hd.modifiers.clear(); hd.name = 'head_remesh'
  keep = {i for i, _ in head_f}
  bmx = bmesh.new(); bmx.from_mesh(hd.data); bmx.faces.ensure_lookup_table()
  bmesh.ops.delete(bmx, geom=[f for f in bmx.faces if f.index not in keep], context='FACES'); bmx.to_mesh(hd.data); bmx.free()
  ls_ = max(hd.matrix_world.to_scale()); vox = hr.get('voxel_m', 0.009) / ls_
  def app(o, md):
    with bpy.context.temp_override(object=o, active_object=o): bpy.ops.object.modifier_apply(modifier=md.name)
  md = hd.modifiers.new('th', 'SOLIDIFY'); md.thickness = hr.get('shell_m', 0.03) / ls_; md.offset = -1; md.use_even_offset = False; app(hd, md)
  md = hd.modifiers.new('rm', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = vox; md.use_smooth_shade = True; app(hd, md)
  if EYES is not None and hr.get('crown_m'):   # crown tuft = solid lump between the horn roots: squash it down to a skull line over the eyes
    mwh = hd.matrix_world; mwhi = mwh.inverted(); e0, e1 = Vector(EYES[0]), Vector(EYES[1]); ax = (e1 - e0); ax.z = 0; ax.normalize(); mid = (e0 + e1) / 2
    top = EYE_ZM + hr['crown_m']; half = hr.get('crown_half_m', 0.07); nsq = 0
    for v in hd.data.vertices:
      w = mwh @ v.co; lat = abs((w - mid).dot(ax))
      if w.z > top and lat < half + 0.03:
        k = min(1.0, max(0.0, (half + 0.03 - lat) / 0.03)); w.z = w.z - k * (w.z - top) * (1 - hr.get('crown_keep', 0.12)); v.co = mwhi @ w; nsq += 1
    REP['crown_squashed'] = nsq
  md = hd.modifiers.new('sm', 'SMOOTH'); md.factor = hr.get('smooth', 0.6); md.iterations = hr.get('smooth_iters', 8); app(hd, md)
  hd.vertex_groups.clear()
  for g in src.vertex_groups: hd.vertex_groups.new(name=g.name)
  uvn = src.data.uv_layers.active.name
  while hd.data.uv_layers: hd.data.uv_layers.remove(hd.data.uv_layers[0])
  hd.data.uv_layers.new(name=uvn)   # remesh drops UVs: without a named target layer the transfer wrote nothing (grey head, 20 Dec)
  md = hd.modifiers.new('dt', 'DATA_TRANSFER'); md.object = src
  md.use_vert_data = True; md.data_types_verts = {'VGROUP_WEIGHTS'}; md.vert_mapping = 'POLYINTERP_NEAREST'; md.layers_vgroup_select_src = 'ALL'; md.layers_vgroup_select_dst = 'NAME'
  md.use_loop_data = True; md.data_types_loops = {'UV'}; md.loop_mapping = 'POLYINTERP_NEAREST'; md.layers_uv_select_src = 'ALL'; md.layers_uv_select_dst = 'NAME'; app(hd, md)
  hd.data.materials.clear(); hd.data.materials.append(body.data.materials[0])
  cut = {i for i, a_ in head_f if a_ > a0 + hr.get('overlap_al', 0.02)} | flap_f
  bmx = bmesh.new(); bmx.from_mesh(body.data); bmx.faces.ensure_lookup_table()
  bmesh.ops.delete(bmx, geom=[bmx.faces[i] for i in cut], context='FACES'); bmesh.ops.delete(bmx, geom=[v for v in bmx.verts if not v.link_faces], context='VERTS'); bmx.to_mesh(body.data); bmx.free()
  for o_ in bpy.context.selected_objects: o_.select_set(False)
  with bpy.context.temp_override(active_object=body, selected_editable_objects=[body, hd]): bpy.ops.object.join()
  bpy.data.objects.remove(src); body.data.update()
  bmx = bmesh.new(); bmx.from_mesh(body.data); fl_ = bmx.faces.layers.int.new('oi')   # loose shreds left by the cut (floating flakes); glTF splits verts at UV seams, so weld a copy first
  for f_ in bmx.faces: f_[fl_] = f_.index
  bmesh.ops.remove_doubles(bmx, verts=bmx.verts, dist=1e-5); bmx.faces.ensure_lookup_table(); seen = set(); drop = []
  for f0 in bmx.faces:
    if f0.index in seen: continue
    comp = [f0]; seen.add(f0.index); k = 0
    while k < len(comp):
      for e in comp[k].edges:
        for g in e.link_faces:
          if g.index not in seen: seen.add(g.index); comp.append(g)
      k += 1
    if len(comp) < hr.get('min_part', 400): drop += comp
  dropi = {f_[fl_] for f_ in drop}; bmx.free(); bmx = bmesh.new(); bmx.from_mesh(body.data); bmx.faces.ensure_lookup_table()
  drop = [bmx.faces[i] for i in dropi]
  bmesh.ops.delete(bmx, geom=drop, context='FACES'); bmesh.ops.delete(bmx, geom=[v for v in bmx.verts if not v.link_faces], context='VERTS'); bmx.to_mesh(body.data); bmx.free()
  REP['loose_faces_dropped'] = len(drop); body.data.update(); bm.free(); bm, bvh, V = geo()
  REP['head_remesh'] = dict(flap_faces=len(flap_f), head_faces=len(head_f), horn_faces=len(horn_f), cut=len(cut), faces_after=len(body.data.polygons))
  print('GOAT head remesh', REP['head_remesh'])

# ---- 3) eyeballs
def iris_image(spec, n=256):
  y, x = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1; r = np.hypot(x, y); th = np.arctan2(y, x)
  rng = np.random.default_rng(3)
  base = lin(spec.get('iris_srgb', [150, 104, 42])); dark = lin(spec.get('iris_dark_srgb', [120, 72, 22]))
  streak = 0.5 + 0.5 * np.sin(th * 37 + rng.random() * 6) * np.sin(th * 11 + 1.3)
  t = np.clip(r / 0.82, 0, 1)
  col = base[None, None] * (1 - 0.55 * t[..., None] ** 1.5) * (0.8 + 0.4 * streak[..., None]) * (0.85 + 0.3 * rng.random((n, n, 1))) + dark[None, None] * 0.35 * t[..., None]
  ring = np.clip((r - 0.74) / 0.12, 0, 1)[..., None]; col = col * (1 - ring) + lin([28, 20, 14])[None, None] * ring   # dark limbal ring
  pw, ph = spec.get('pupil_w', 0.58), spec.get('pupil_h', 0.15)   # horizontal bar pupil with rounded ends
  pd = (np.clip(np.abs(x) - pw + ph, 0, None) ** 2 + y ** 2) ** 0.5 - ph
  pm = np.clip(0.5 - pd / 0.03, 0, 1)[..., None]; col = col * (1 - pm) + np.array([0.006, 0.005, 0.005])[None, None] * pm
  outer = np.clip((r - 0.86) / 0.06, 0, 1)[..., None]; col = col * (1 - outer) + lin(spec.get('sclera_srgb', [52, 40, 30]))[None, None] * outer   # goats show little white
  col = np.where(col <= 0.0031308, col * 12.92, 1.055 * np.clip(col, 0, None) ** (1 / 2.4) - 0.055)   # byte image pixels are sRGB-encoded (linear values here made the iris ~3x too dark: sky reflection hid it)
  im = bpy.data.images.new('goat_iris', n, n, alpha=False); rgba = np.concatenate([col, np.ones((n, n, 1))], 2)[::-1].astype(np.float32)
  im.pixels.foreach_set(rgba.ravel()); im.update()   # NOTE: setting colorspace_settings AFTER filling a generated image wipes it to black (20 Dec: chrome-ball eyes)
  # Blender stores float pixels linear for a generated image; pack as PNG so the glb carries it
  im.file_format = 'PNG'; im.pack(); return im

def eye_material(spec):
  m = bpy.data.materials.new('goat_eye'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = iris_image(spec); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
  b.inputs['Roughness'].default_value = 0.25; b.inputs['Coat Weight'].default_value = 1.0; b.inputs['Coat Roughness'].default_value = 0.03
  b.inputs['Specular IOR Level'].default_value = 0.0   # the wet coat gives the only reflection; a second spec layer greyed the iris
  if os.environ.get('GOAT_IRIS_PNG'): t.image.filepath_raw = os.environ['GOAT_IRIS_PNG']; t.image.save()
  return m

def lid_material(spec):
  m = bpy.data.materials.new('goat_lid'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*lin(spec.get('lid_srgb', [24, 18, 14])), 1); b.inputs['Roughness'].default_value = 0.45; return m

if EYES is not None and SPEC.get('eye', {}) is not None:
  es = SPEC.get('eye', {}); r = es.get('r_m', 0.017); proud = es.get('proud', 0.4)
  mid = (EYES[0] + EYES[1]) / 2; emat = eye_material(es); lmat = lid_material(es)
  eye_objs = []
  for k, e in enumerate(EYES):
    p = Vector(e); loc, n, fi, d = bvh.find_nearest(p)
    side = Vector(e - mid); side.z = 0; side.normalize()
    look = (Vector(n) * es.get('n_look', 1.0) + side * es.get('side_look', 0.0) + Vector(F) * es.get('fwd_look', 0.1)).normalized()   # iris faces out of the socket (a side/forward mix aimed the iris away from the opening)   # goats' eyes sit on the sides, a little forward
    ctr = loc - look * r * (1 - 2 * proud)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=r, location=ctr)
    eo = bpy.context.object; eo.name = 'eye_%d' % k
    eo.rotation_euler = look.to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update()
    me = eo.data; uvl = me.uv_layers.active
    for poly in me.polygons:   # planar UV from the front: iris in the middle of the image
      for li in poly.loop_indices:
        v = me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (0.5 + 0.5 * v.x / r, 0.5 + 0.5 * v.y / r * (1 if v.z > 0 else -1))
    eo.scale.y = es.get('almond', 0.82); eo.data.materials.append(emat)
    # lid rim: a flat torus round the visible part (dark skin), hides the seam between eyeball and the remeshed skin
    rr = r * math.sqrt(max(0.05, 1 - (1 - 2 * proud) ** 2)) * es.get('lid_r', 1.05)
    bpy.ops.mesh.primitive_torus_add(major_radius=rr, minor_radius=r * es.get('lid_t', 0.22), major_segments=40, minor_segments=8, location=ctr + look * r * (1 - 2 * proud))
    lo_ = bpy.context.object; lo_.rotation_euler = eo.rotation_euler; lo_.scale = (1, es.get('almond', 0.82), 0.6); lo_.data.materials.append(lmat); lo_.name = 'lid_%d' % k
    bpy.context.view_layer.update()
    # socket: skin inside the eyeball pushed back so it doesn't cover the cornea
    me_b = body.data; mw = body.matrix_world; mwi = mw.inverted(); pushed = 0
    for v in me_b.vertices:
      w = mw @ v.co; dv = w - ctr
      if dv.length < r * es.get('socket', 1.08) and dv.dot(look) > -0.2 * r:
        v.co = mwi @ (ctr + dv.normalized() * r * es.get('socket', 1.08) - look * r * 0.15); pushed += 1
    REP.setdefault('eye_pushed', []).append(pushed)
    eye_objs += [eo, lo_]
  for o in eye_objs:   # skin to head, join into the body (one skinned mesh for the game)
    bpy.context.view_layer.objects.active = o
    with bpy.context.temp_override(object=o, active_object=o, selected_editable_objects=[o]): bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    o.matrix_world = body.matrix_world.inverted() @ o.matrix_world
    o.data.transform(body.matrix_world.inverted()); o.matrix_world = Matrix()
    vg = o.vertex_groups.new(name=SPEC.get('eye_bone', 'head')); vg.add(range(len(o.data.vertices)), 1.0, 'REPLACE')
  for o in eye_objs: o.matrix_world = body.matrix_world.copy()
  with bpy.context.temp_override(active_object=body, selected_editable_objects=[body] + eye_objs): bpy.ops.object.join()
  REP['eye_r_m'] = r
body.data.update()
CO = SPEC.get('coat')
if CO:   # wild-goat coat: soften the carved image-to-3D strokes, flatter normal map, and the bezoar markings as COLOR_0 (multiplies base colour in glTF/three.js)
  m0 = body.data.materials[0]; nt0 = m0.node_tree
  for n in nt0.nodes:
    if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = CO.get('normal_strength', 0.45)
  if CO.get('rough') is not None:   # fur is matte: the scan's roughness map left wet-looking streaks over the face ('plastic')
    bs = next(n for n in nt0.nodes if n.type == 'BSDF_PRINCIPLED')
    for l_ in list(bs.inputs['Roughness'].links): nt0.links.remove(l_)
    bs.inputs['Roughness'].default_value = CO['rough']; bs.inputs['Specular IOR Level'].default_value = CO.get('spec', 0.25)
  PAL = None
  if CO.get('decarve', 0) > 0:
    from scipy.ndimage import gaussian_filter
    W, Hh = IMG.size; px = np.array(IMG.pixels[:], np.float32).reshape(Hh, W, IMG.channels)
    rgb = px[..., :3]; L = rgb.mean(2, keepdims=True) + 1e-4; ch = rgb / L
    Lb = gaussian_filter(L[..., 0], CO.get('decarve_px', 5))[..., None]; k = CO['decarve']
    L2 = Lb + (1 - k) * (L - Lb); px[..., :3] = np.clip(ch * L2 * CO.get('gain', 1.0), 0, 1); IMG.pixels.foreach_set(px.ravel()); IMG.update()
  PAL = CO.get('palette')
  if PAL:   # two-tone coat: flatten the scan's large-scale tone + most of its tint to a bright neutral (fine hair detail kept); colour comes from COLOR_0 regions
    from scipy.ndimage import gaussian_filter
    W, Hh = IMG.size; px = np.array(IMG.pixels[:], np.float32).reshape(Hh, W, IMG.channels)
    rgb = px[..., :3].copy(); L = rgb.mean(2) + 1e-4; msk = (L > PAL.get('min_l', 0.03)).astype(np.float32); sg = PAL.get('flatten_px', 40)
    KEEP = np.clip((gaussian_filter(L, PAL.get('keep_px', 6)) - PAL['keep_l']) / PAL.get('keep_soft', 0.12) + 0.5, 0, 1) if PAL.get('keep_l') else None   # bright texels (muzzle ring, horns) keep the scan's own colour
    if KEEP is not None: msk = msk * (1 - KEEP)
    Lw = gaussian_filter(L * msk, sg) / (gaussian_filter(msk, sg) + 1e-4)
    if PAL.get('mode') == 'tint':   # texture-only: dark coat texels take the target hue at their own luminance (kills a blue/green cast); bright parts untouched, COLOR_0 stays white
      tg = np.array(PAL['tint_srgb'], np.float32) / 255.0; tch = tg / tg.mean(); w_ = msk[..., None]
      chn = rgb / L[..., None]; nc = np.clip(L[..., None] * (tch * PAL.get('tint_k', 1.0) + chn * (1 - PAL.get('tint_k', 1.0))) * PAL.get('tint_gain', 1.0), 0, 1)
      px[..., :3] = nc * w_ + rgb * (1 - w_); IMG.pixels.foreach_set(px.ravel()); IMG.update(); PAL['_tint'] = True
  if PAL and not PAL.get('_tint'):
    W, Hh = IMG.size; px = np.array(IMG.pixels[:], np.float32).reshape(Hh, W, IMG.channels); rgb = px[..., :3]; L = rgb.mean(2) + 1e-4
    g = PAL.get('neutral', 0.8); det = np.clip(L / (Lw + 1e-4), 0, 3) ** PAL.get('detail', 1.0)
    ch = rgb / L[..., None]; ck = PAL.get('chroma_keep', 0.35); ch = 1 + ck * (ch - 1)
    px[..., :3] = np.clip(ch * (g * det)[..., None], 0, 1) * msk[..., None] + rgb * (1 - msk[..., None]); IMG.pixels.foreach_set(px.ravel()); IMG.update()
    PAL['_g_lin'] = float(lin([g * 255])[0])
    if KEEP is not None:
      uv_ = np.zeros(len(body.data.loops) * 2); body.data.uv_layers.active.data.foreach_get('uv', uv_); uv_ = uv_.reshape(-1, 2)
      PAL['_keep_loops'] = KEEP[(np.mod(uv_[:, 1], 1) * (Hh - 1)).astype(int), (np.mod(uv_[:, 0], 1) * (W - 1)).astype(int)]
  me = body.data; nl = len(me.loops); lv = np.zeros(nl, int); me.loops.foreach_get('vertex_index', lv)
  mw = np.array(body.matrix_world); Vw = np.array([v.co[:] for v in me.vertices]) @ mw[:3, :3].T + mw[:3, 3]
  Nw = np.array([v.normal[:] for v in me.vertices]) @ mw[:3, :3].T; Nw /= np.linalg.norm(Nw, axis=1)[:, None] + 1e-9
  al = (Vw @ F - amin) / aptp; zf = (Vw[:, 2] - lo[2]) / H; side = np.cross(F, [0, 0, 1.0]); lat = Vw @ side; latc = np.median(lat)
  f = np.full(len(Vw), CO.get('base', 0.85))
  def band(x, a, b, soft): return np.clip(np.minimum((x - a) / soft + 0.5, (b - x) / soft + 0.5), 0, 1)
  # top of the back at each along-position (dorsal stripe follows the spine)
  bins = np.clip((al * 60).astype(int), 0, 59); top = np.full(60, -1e9)
  np.maximum.at(top, bins, Vw[:, 2]); dtop = top[bins] - Vw[:, 2]
  torso = band(al, CO.get('torso_al', [0.12, 0.78])[0], CO.get('torso_al', [0.12, 0.78])[1], 0.04) * (zf > 0.38)
  dark = np.zeros(len(Vw))
  dark = np.maximum(dark, torso * np.clip(1 - dtop / CO.get('dorsal_m', 0.06), 0, 1) ** 1.5 * CO.get('dorsal_k', 0.7))                           # dorsal stripe
  fwd = Nw @ F; dark = np.maximum(dark, band(al, 0.74, 0.9, 0.03) * band(zf, 0.33, 0.66, 0.05) * np.clip((fwd - 0.2) / 0.4, 0, 1))   # throat + chest
  if CO.get('shoulder', False): dark = np.maximum(dark, band(al, *CO.get('shoulder_al', [0.66, 0.71]), 0.02) * band(zf, 0.4, 0.62, 0.04) * (np.abs(Nw[:, 2]) < 0.8))   # shoulder stripe
  dark = np.maximum(dark, (zf < 0.36) * np.clip((fwd - 0.1) / 0.4, 0, 1) * band(al, 0.0, 1.0, 0.01))                # front of legs
  if CO.get('flank', False): dark = np.maximum(dark, torso * band(zf, CO.get('flank_z', [0.38, 0.42])[0], CO.get('flank_z', [0.38, 0.42])[1], 0.015) * (np.abs(Nw[:, 2]) < 0.7))   # flank line
  if CO.get('face'):   # wild-goat face: darker nose bridge/forehead front, lighter muzzle sides
    fz = CO['face']; dark = np.maximum(dark, (al > fz.get('al', 0.9)) * np.clip((fwd + Nw[:, 2] - fz.get('front', 0.6)) / 0.4, 0, 1) * fz.get('k', 0.7) * (zf < SPEC.get('horn_z', 0.74)))
  pale = np.maximum(np.clip((-Nw[:, 2] - 0.4) / 0.3, 0, 1) * (zf > 0.33) * (zf < 0.5), (zf < 0.36) * np.clip((-fwd - 0.1) / 0.4, 0, 1))   # belly, back of legs
  f = f * (1 - dark * (1 - CO.get('dark', 0.4))) ; f = f + pale * (1 - f) * CO.get('pale', 0.6)
  rng = np.random.default_rng(5); f *= 1 + CO.get('mottle', 0.04) * rng.standard_normal(len(f))
  # eye / lid / horn faces stay white (no tint)
  pm = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', pm)
  white = np.zeros(nl, bool)
  for i, poly in enumerate(me.polygons):
    if pm[i] != 0: white[poly.loop_start:poly.loop_start + poly.loop_total] = True
  if PAL and PAL.get('_tint'):   # tint mode: colour lives in the texture
    col = np.ones((nl, 4), np.float32)
    if PAL.get('hoof_srgb'):   # chalk-white image-to-3D hooves -> dark horn (multiplier over the scan's own hoof colour)
      hz_ = np.clip((PAL.get('hoof_z_m', 0.09) - (Vw[:, 2] - lo[2])) / 0.02, 0, 1)[lv]
      hm = np.clip(lin(PAL['hoof_srgb']) / lin(PAL.get('hoof_ref_srgb', [215, 208, 196])), 0, 1)
      col[:, :3] = col[:, :3] * (1 - hz_[:, None]) + hm[None, :] * hz_[:, None]
  elif PAL:   # RGB: base -> dark (dark weight) -> pale (pale weight), as multipliers over the neutral texture
    gl = PAL['_g_lin']; cb, cd, cp = (lin(PAL[k_]) / gl for k_ in ('base', 'dark', 'pale'))
    if PAL.get('back'):   # back/upper flank a touch darker+greyer than the pale side (wild-goat saddle)
      up = torso * np.clip((zf - PAL.get('back_z', 0.62)) / 0.08, 0, 1); cbv = cb[None, :] * (1 - up[:, None]) + (lin(PAL['back']) / gl)[None, :] * up[:, None]
    else: cbv = np.repeat(cb[None, :], len(f), 0)
    c = cbv * (1 - dark[:, None]) + cd[None, :] * dark[:, None]; c = c + pale[:, None] * (cp[None, :] - c) * CO.get('pale', 0.6)
    if PAL.get('stripe'):   # pale eel stripe along the spine (aurochs)
      st = PAL['stripe']; sw = torso * np.clip(1 - dtop / st.get('m', 0.03), 0, 1) ** 1.5 * st.get('k', 1.0)
      c = c * (1 - sw[:, None]) + (lin(st['srgb']) / gl)[None, :] * sw[:, None]
    c *= (1 + CO.get('mottle', 0.04) * rng.standard_normal(len(f)))[:, None]
    hz = (zf > SPEC.get('horn_z', 0.74) + 0.04) * (al > 0.8)   # horns keep their own colour (texture was neutralised)
    if PAL.get('horn_tint', True): c[hz > 0] = lin(PAL.get('horn', [128, 112, 92])) / gl
    cl = np.clip(c[lv], 0, 1)
    if '_keep_loops' in PAL: kl = PAL['_keep_loops'][:, None]; cl = cl * (1 - kl) + kl
    cl[white] = 1.0
    col = np.ones((nl, 4), np.float32); col[:, :3] = cl
  else:
    fl = np.clip(f[lv], 0, 1); fl[white] = 1.0
    col = np.repeat(fl[:, None], 4, 1).astype(np.float32); col[:, 3] = 1
  ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca.data.foreach_set('color', col.ravel())
  for mat in me.materials:
    tn = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None); bc = tn.inputs['Base Color']
    vc = mat.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; mm = mat.node_tree.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0
    if bc.links: mat.node_tree.links.new(bc.links[0].from_socket, mm.inputs['A'])
    else: mm.inputs['A'].default_value = bc.default_value
    mat.node_tree.links.new(vc.outputs['Color'], mm.inputs['B']); mat.node_tree.links.new(mm.outputs['Result'], bc)
  REP['coat'] = dict(dark_share=round(float((dark > 0.5).mean()), 3), pale_share=round(float((pale > 0.5).mean()), 3))
LK = SPEC.get('locks')
if LK:   # beard + neck-crest guard hair as skinned alpha-tested hair cards (game-safe; the fibre look lives in fibres/fur.py)
  from mathutils.kdtree import KDTree
  rng = np.random.default_rng(LK.get('seed', 11))
  bm.free(); bm, bvh, V = geo()
  # lock atlas: NL locks side by side, each drawn from many strands (narrow root, ragged tips)
  AW, AH, NL = 512, 1024, 4; acol = np.zeros((AH, AW, 3), np.float32); aal = np.zeros((AH, AW), np.float32); base = lin(LK.get('srgb', [44, 34, 27]))
  for k in range(NL):
    cx = (k + 0.5) * AW / NL; hw = AW / NL * 0.5; lk = [0.85, 1.0, 1.15, 0.92][k]; wph, wamp = rng.uniform(0, 6.3), rng.uniform(2, 6)
    for s_ in range(LK.get('strands', 45)):
      x0 = cx + rng.uniform(-0.9, 0.9) * hw; x1 = cx + (x0 - cx) * 0.35 + rng.uniform(-0.08, 0.08) * hw; L = rng.uniform(0.55, 1.0)
      c_ = base * lk * rng.uniform(0.6, 1.4); t = np.linspace(0, L, int(AH * L * 1.5)); x = x0 + (x1 - x0) * t ** 1.2 + wamp * t * np.sin(t * 6 + wph); y = t * (AH - 2)
      wpx = rng.uniform(0.6, 1.2) * (1 - 0.5 * t / L)
      for dx in (-1, 0, 1):
        xi = np.clip((x + dx).astype(int), 0, AW - 1); yi = np.clip(y.astype(int), 0, AH - 1); a_ = np.clip(wpx - abs(dx), 0, 1) * np.clip((L - t) / 0.15, 0, 1)
        m = a_ > aal[yi, xi]; aal[yi[m], xi[m]] = a_[m]; acol[yi[m], xi[m]] = c_[None, :] * (1 + LK.get('tip_light', 0.6) * (t[m] / L) ** 1.5)[:, None]
  acol[aal < 0.05] = acol[aal > 0.5].mean(0)
  apx = np.ones((AH, AW, 4), np.float32); apx[..., :3] = np.where(acol <= 0.0031308, acol * 12.92, 1.055 * np.clip(acol, 0, None) ** (1 / 2.4) - 0.055)[::-1]; apx[..., 3] = aal[::-1]
  ima = bpy.data.images.new('goat_locks', AW, AH, alpha=True); ima.pixels.foreach_set(apx.ravel()); ima.update(); ima.file_format = 'PNG'; ima.pack()
  mc = bpy.data.materials.new('goat_locks'); mc.use_nodes = True; nb = mc.node_tree.nodes['Principled BSDF']; tn = mc.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = ima
  vc = mc.node_tree.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'; mm = mc.node_tree.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0
  mc.node_tree.links.new(tn.outputs['Color'], mm.inputs['A']); mc.node_tree.links.new(vc.outputs['Color'], mm.inputs['B']); mc.node_tree.links.new(mm.outputs['Result'], nb.inputs['Base Color'])
  mc.node_tree.links.new(tn.outputs['Alpha'], nb.inputs['Alpha']); nb.inputs['Roughness'].default_value = 0.7; mc.use_backface_culling = False
  try: mc.blend_method = 'CLIP'; mc.alpha_threshold = 0.4
  except Exception: pass
  fa = np.array([f.calc_area() for f in bm.faces]); fc = np.array([f.calc_center_median()[:] for f in bm.faces]); fn = np.array([f.normal[:] for f in bm.faces])
  pmi = np.array([f.material_index for f in bm.faces]); al_f = (fc @ F - amin) / aptp; zf_f = (fc[:, 2] - lo[2]) / H
  bins = np.clip((al_f * 60).astype(int), 0, 59); top = np.full(60, -1e9); np.maximum.at(top, bins, fc[:, 2]); dtop_f = top[bins] - fc[:, 2]
  head = (al_f > LK.get('chin_al', 0.88)) & (pmi == 0); zh = fc[head, 2].min() if head.any() else lo[2]
  zones = []
  bd = LK.get('beard')
  sax = np.cross(F, [0, 0, 1.0]); latf = fc @ sax; mid_ = float(np.mean([np.dot(e, sax) for e in EYES])) if EYES is not None else float(np.median(latf[head]))
  if bd:
    chin = head & (fc[:, 2] < zh + bd.get('band_m', 0.07)) & (fn[:, 2] < bd.get('nz', -0.1))
    if chin.any(): mid_ = float(np.average(latf[chin], weights=fa[chin]))   # the chin's own midline (heads come turned: eye midline missed it)
    zones.append(('beard', chin & (np.abs(latf - mid_) < bd.get('half_m', 0.03)), bd))
  mn = LK.get('mane')
  if mn: zones.append(('mane', (al_f > mn['al'][0]) & (al_f < mn['al'][1]) & (dtop_f < mn.get('top_m', 0.03)) & (pmi == 0), mn))
  down = Vector((0, 0, -1)); bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new('UVMap'); cl2 = bm2.loops.layers.float_color.new('Col'); roots = []; REP['locks'] = {}
  for zn, msk, z in zones:
    w = fa * msk
    if w.sum() <= 0: REP['locks'][zn] = 0; continue
    idx = rng.choice(len(fa), z.get('cards', 60), p=w / w.sum()); segs = z.get('segs', 4)
    g_ = (down * z.get('down', 1.0) + Vector(F) * z.get('fwd', 0.0)).normalized()
    for i in idx:
      f = bm.faces[int(i)]; a_, b_ = rng.uniform(0, 1, 2)
      if a_ + b_ > 1: a_, b_ = 1 - a_, 1 - b_
      vs = [v.co for v in f.verts]; p = vs[0] + (vs[1] - vs[0]) * a_ + (vs[-1] - vs[0]) * b_; n = f.normal.copy()
      L = z['len_m'] * rng.uniform(0.7, 1.15)
      if zn == 'beard': L *= max(0.25, 1 - abs(float(np.dot(np.array(p[:]), sax)) - mid_) / z.get('half_m', 0.03)) ** 0.7   # pointed goat beard: longest on the midline
      d = g_ - n * g_.dot(n); d = d.normalized() if d.length > 1e-4 else g_
      d = (d + n * z.get('lift', 0.25)).normalized(); side = d.cross(n).normalized() if z.get('flat', True) else d.cross(Vector((0, 0, 1))).normalized()
      if side.length < 1e-4: side = Vector(F).cross(Vector((0, 0, 1))).normalized()
      wid = rng.uniform(*z.get('width_m', [0.012, 0.022])); tint = rng.uniform(0.8, 1.2) * np.array([1, rng.uniform(0.96, 1.03), rng.uniform(0.92, 1.05)])
      pts = [p - n * 0.004]; dd = d.copy(); seg = L / segs
      for s_ in range(segs):
        dd = (dd + g_ * z.get('gravity', 0.5)).normalized(); q = pts[-1] + dd * seg
        loc, nrm, _, _ = bvh.find_nearest(q)
        if loc is not None and (q - loc).dot(nrm) < 0.006: q = loc + nrm * 0.006
        pts.append(q)
      col_ = int(rng.integers(0, NL)); u0, u1 = col_ / NL, (col_ + 1) / NL; row = []
      for s_, q in enumerate(pts):
        t = s_ / segs; ww = wid * (1 - 0.5 * t); row.append((bm2.verts.new(q - side * ww / 2), bm2.verts.new(q + side * ww / 2), 1 - t))
      for s_ in range(segs):
        fq = bm2.faces.new((row[s_][0], row[s_][1], row[s_ + 1][1], row[s_ + 1][0]))
        for lp, uv in zip(fq.loops, ((u0, row[s_][2]), (u1, row[s_][2]), (u1, row[s_ + 1][2]), (u0, row[s_ + 1][2]))): lp[uv2].uv = uv; lp[cl2] = (*tint, 1.0)
      roots.append((p, 2 * (segs + 1)))
    REP['locks'][zn] = int(len(idx))
  me2 = bpy.data.meshes.new('locks'); bm2.to_mesh(me2); bm2.free(); me2.transform(body.matrix_world.inverted())
  co = bpy.data.objects.new('locks', me2); bpy.context.scene.collection.objects.link(co); co.matrix_world = body.matrix_world.copy()
  gnames = {g.index: g.name for g in body.vertex_groups}; bw = [[(gnames[g.group], g.weight) for g in v.groups if g.weight > 0.01] for v in body.data.vertices]
  kd = KDTree(len(V)); [kd.insert(V[i], i) for i in range(len(V))]; kd.balance()
  for g in body.vertex_groups: co.vertex_groups.new(name=g.name)
  vi = 0
  for p, nv in roots:
    _, j, _ = kd.find(p)
    for gname, w_ in bw[j]: co.vertex_groups[gname].add(list(range(vi, vi + nv)), w_, 'REPLACE')
    vi += nv
  me2.materials.append(mc)
  if 'Col' not in body.data.color_attributes:
    ca_ = body.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca_.data.foreach_set('color', np.ones(len(body.data.loops) * 4, np.float32))
  with bpy.context.temp_override(active_object=body, selected_editable_objects=[body, co]): bpy.ops.object.join()
if 'tw_horn' in body.data.attributes and SPEC.get('horn_material', True):   # horns get their own material slot: bare under fibre fur, own keratin finish
  hv = np.zeros(len(body.data.polygons), np.int32); body.data.attributes['tw_horn'].data.foreach_get('value', hv)
  hm = body.data.materials[0].copy(); hm.name = 'goat_horn'
  for n in hm.node_tree.nodes:
    if n.type == 'BSDF_PRINCIPLED': n.inputs['Roughness'].default_value = 0.55
  body.data.materials.append(hm); hi_ = len(body.data.materials) - 1; mi = np.zeros(len(body.data.polygons), np.int32); body.data.polygons.foreach_get('material_index', mi)
  mi[hv == 1] = hi_; body.data.polygons.foreach_set('material_index', mi); body.data.attributes.remove(body.data.attributes['tw_horn']); REP['horn_faces_final'] = int(hv.sum())
GF = SPEC.get('ground_fix')
def _fcs(act):   # Blender 5 layered actions have no act.fcurves: gather from every channelbag
  if hasattr(act, 'fcurves'): return list(act.fcurves)
  out = []
  for ly in act.layers:
    for st in ly.strips:
      for cb in getattr(st, 'channelbags', []): out += list(cb.fcurves)
  return out
if GF:   # legs through the ground (ox c0: lying thighs -0.18 m, gallop/trot loop seam hind hoof -0.19 m): per frame, turn that leg's upper bone the least angle that brings it to the ground
  arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); msh = body; sc_ = bpy.context.scene; tol = GF.get('tol_m', 0.01)
  gi = {g.index: g.name for g in msh.vertex_groups}; dom = np.array([gi.get(max(v.groups, key=lambda g: g.weight).group, '') if v.groups else '' for v in msh.data.vertices])
  legs = {k: np.isin(dom, ['leg_%s_upper' % k, 'leg_%s_lower' % k, 'foot_%s' % k]) for k in ('FL', 'FR', 'HL', 'HR')}
  def zs():
    dg = bpy.context.evaluated_depsgraph_get(); oe = msh.evaluated_get(dg); me_ = oe.to_mesh(); n_ = len(me_.vertices); co_ = np.zeros(n_ * 3); me_.vertices.foreach_get('co', co_); oe.to_mesh_clear()
    co_ = co_.reshape(-1, 3) @ np.array(msh.matrix_world)[:3, :3].T + np.array(msh.matrix_world)[:3, 3]; return co_[:, 2]
  angs = [d * s_ for d in GF.get('deg', [2, 4, 6, 9, 12, 16, 20, 25, 30, 36, 42]) for s_ in (1, -1)]
  fixed = {}; bridged = {}
  for pre, bones in GF.get('pose_offset', {}).items():   # constant bone offsets per clip (ox gallop: front leg reached into the dewlap -> carry the neck higher)
    for act in [a for a in bpy.data.actions if a.name.startswith(pre)]:
      arm.animation_data.action = act; f0, f1 = (int(round(x)) for x in act.frame_range)
      for bn, (ax, deg) in bones.items():
        pb = arm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'; dq = Matrix.Rotation(math.radians(deg), 4, ax).to_quaternion(); qs = []
        for f in range(f0, f1 + 1): sc_.frame_set(f); qs.append(pb.rotation_quaternion.copy())
        for f, q in zip(range(f0, f1 + 1), qs): pb.rotation_quaternion = q @ dq; pb.keyframe_insert('rotation_quaternion', frame=f, group=bn)
  for act in bpy.data.actions:   # 1) short sinking runs in a looping clip (gallop/trot seam): re-draw those frames as a blend of the good frames either side (cyclic)
    arm.animation_data.action = act; f0, f1 = (int(round(x)) for x in act.frame_range); n_ = f1 - f0
    bad = []
    if any(act.name.startswith(x) for x in GF.get('skip', [])): continue
    for f in range(f0, f1 + 1): sc_.frame_set(f); bad.append(zs().min() < -tol)
    if not any(bad) or sum(bad) > GF.get('bridge_max', 0.25) * n_: continue
    ring = bad[:-1]; runs = []; i = 0   # last frame == first frame of the loop
    while i < n_:
      if ring[i] and not ring[i - 1]:
        j = i
        while ring[j % n_]: j += 1
        runs.append((i - 1, j))   # good frame before, good frame after (j may wrap)
      i += 1
    if ring[0] and all(ring): continue
    for a0, a1 in runs:
      for fc in _fcs(act):
        val = lambda fr: fc.evaluate(f0 + (fr % n_))
        v0, v1 = val(a0), val(a1); L_ = a1 - a0
        for k in range(1, L_):
          fr = f0 + ((a0 + k) % n_); t = k / L_; v = v0 + (v1 - v0) * (3 * t * t - 2 * t ** 3)
          fc.keyframe_points.insert(fr, v, options={'REPLACE', 'FAST'})
          if fr == f0: fc.keyframe_points.insert(f1, v, options={'REPLACE', 'FAST'})
      bridged.setdefault(act.name, []).append((a0, a1))
    for fc in _fcs(act): fc.update()
  REP['ground_bridge'] = bridged
  for act in bpy.data.actions:
    if any(act.name.startswith(x) for x in GF.get('skip', [])): continue
    arm.animation_data.action = act; f0, f1 = (int(round(x)) for x in act.frame_range); nfix = 0
    for f in range(f0, f1 + 1):
      sc_.frame_set(f); z = zs()
      for k, m in legs.items():
        if not m.any() or z[m].min() >= -tol: continue
        pb = arm.pose.bones.get('leg_%s_upper' % k)
        if pb is None: continue
        pb.rotation_mode = 'QUATERNION'; q0 = pb.rotation_quaternion.copy(); best = None
        for ax in GF.get('axes', ['X', 'Z']):
          for a_ in angs:
            pb.rotation_quaternion = q0 @ Matrix.Rotation(math.radians(a_), 4, ax).to_quaternion(); bpy.context.view_layer.update(); z2 = zs()
            if z2[m].min() >= -tol and z2.min() >= min(-tol, z.min()):
              if best is None or abs(a_) < abs(best[1]): best = (ax, a_)
              break
        pb.rotation_quaternion = q0 @ Matrix.Rotation(math.radians(best[1]), 4, best[0]).to_quaternion() if best else q0
        pb.keyframe_insert('rotation_quaternion', frame=f, group=pb.name); nfix += 1; bpy.context.view_layer.update(); z = zs()
    fixed[act.name] = nfix
  REP['ground_fix'] = fixed
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
for o_ in bpy.context.selected_objects: o_.select_set(False)
for ac in bpy.data.actions: ac.use_frame_range = True; ac.frame_start, ac.frame_end = ac.frame_range   # each clip keeps its own loop length (scene range cut gallop: 'ends 0.097 m from start')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True, export_animation_mode='ACTIONS', export_skins=True,
                          export_def_bones=True, export_force_sampling=True, export_frame_range=False)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; REP['low_spec'] = str(low_spec.fix(OUT))[:200]
except Exception as ex: REP['low_spec'] = 'failed: %s' % ex
if LK:   # alpha-tested cards: glTF MASK, double sided (exporter may write BLEND)
  import struct
  d_ = open(OUT, 'rb').read(); nj = struct.unpack('<I', d_[12:16])[0]; J = json.loads(d_[20:20 + nj]); rest = d_[20 + nj:]
  for m_ in J['materials']:
    if m_['name'].startswith('goat_locks'): m_['alphaMode'] = 'MASK'; m_['alphaCutoff'] = 0.4; m_['doubleSided'] = True
  js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
  open(OUT, 'wb').write(d_[:8] + struct.pack('<I', 12 + 8 + len(js) + len(rest)) + struct.pack('<I', len(js)) + b'JSON' + js + rest)
json.dump(REP, open(OUT + '.goat.json', 'w'), indent=1); print('GOAT done', json.dumps(REP)[:600])
