# Shaggy beast for the GAME: a rigged quad_rig animal (all clips kept) wearing skinned long-lock hair cards, so the
# fibre-fur look (fibres/fur.py, judged by eye in Cycles) ships as a plain glb any loader plays. Hair curves can't go in
# a glb; cards drawn as strand locks, rooted on the body and draped by gravity around it, skinned to the root's bones.
#   blender -b -P shaggy.py -- RIGGED.glb OUT.glb SPEC.json
# SPEC: scale, coat_srgb, hoof_srgb, fwd, lod: [[body_tris, cards, segs], ...], zones (len by height/along), seed
# Output nodes: ID_LOD0/1/2 skinned meshes on one armature, every clip of the source, tw extras copied + fur info.
import bpy, bmesh, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, SPEC = A[0], A[1], json.load(open(A[2]))
ID = SPEC.get('id', 'shaggy_beast'); rng = np.random.default_rng(SPEC.get('seed', 7))
def lin(c): c = np.array(c, float) / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
for o in list(bpy.data.objects):   # importer's bone-shape icosphere
  if o.type == 'MESH' and o.name.startswith('Icosphere'): bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); body = next(o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm)
tw = body.get('tw') or arm.get('tw')
root = arm
while root.parent: root = root.parent
root.scale = (SPEC.get('scale', 1.0),) * 3; bpy.context.view_layer.update()
if arm.animation_data: arm.animation_data.action = None
for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0); pb.scale = (1, 1, 1)
bpy.context.view_layer.update()

# ---- rest-pose world geometry of the body (what the cards are rooted on)
def rest_geo():
  global bm, bvh, V, lo, hi, H, F, amin, aptp
  dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me_ev = ev.to_mesh()
  mw = body.matrix_world; bm = bmesh.new(); bm.from_mesh(me_ev); bm.transform(mw); bm.normal_update()
  bvh = BVHTree.FromBMesh(bm); bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
  V = np.array([v.co[:] for v in bm.verts]); lo, hi = V.min(0), V.max(0); H = hi[2] - lo[2]
  if SPEC.get('fwd') == 'auto':   # head end = the end whose top is higher (raised head), like fibres/fur.py
    ext = hi - lo; ax = 0 if ext[0] > ext[1] else 1; t_ = (V[:, ax] - lo[ax]) / ext[ax]
    F = np.zeros(3); F[ax] = 1.0 if np.percentile(V[t_ > 0.85, 2], 95) > np.percentile(V[t_ < 0.15, 2], 95) else -1.0
  else: F = np.array(SPEC.get('fwd', [0, -1, 0]), float)
  al_all = V @ F; amin, aptp = al_all.min(), np.ptp(al_all)
  ev.to_mesh_clear()
rest_geo()
if SPEC.get('slim'):   # review 20 Dec (horse): image-to-3D barrel too round -> squeeze the barrel sides toward the midline, tuck the belly
  sl = SPEC['slim']; mw = body.matrix_world; inv_ = mw.inverted(); S_ = np.cross(F, [0, 0, 1.0]); mid = float(np.median(V @ S_))
  def ramp(x, a, b, w): return np.clip((x - a) / w, 0, 1) * np.clip((b - x) / w, 0, 1)
  co = np.array([mw @ v.co for v in body.data.vertices]); al_ = (co @ F - amin) / aptp; zf_ = (co[:, 2] - lo[2]) / H
  wgt = np.minimum(ramp(al_, *sl.get('al', [0.25, 0.65]), sl.get('al_ramp', 0.1)), 1.0) * np.clip((zf_ - sl.get('z0', 0.33)) / sl.get('z_ramp', 0.08), 0, 1)
  lat = co @ S_ - mid; zc = sl.get('zc', 0.5) * H + lo[2]
  side = wgt * (1 - sl.get('side', 0.9)) * np.clip(1 - np.abs(co[:, 2] - zc) / (sl.get('side_band', 0.25) * H), 0.3, 1)   # widest part squeezes most
  co = co - (lat * side)[:, None] * S_[None, :]
  tuck = wgt * sl.get('tuck_m', 0.0) * SPEC.get('scale', 1) * np.clip((zc - co[:, 2]) / (zc - (sl.get('z0', 0.33) * H + lo[2])), 0, 1)
  co[:, 2] += tuck
  for v, c in zip(body.data.vertices, co): v.co = inv_ @ Vector(c)
  body.data.update(); bm.free(); rest_geo(); print('SHAGGY barrel slimmed: verts', int((wgt > 0).sum()), 'max side cut', round(float((np.abs(lat) * side).max()), 3))
if SPEC.get('head_remesh'):   # review 19 Dec: crown = loose thin flaps -> voxel-remesh the head (horns kept) into one closed skin,
  hr = SPEC['head_remesh']    # carry UVs + bone weights over from the original, overlap a band at the neck
  sc_ = SPEC.get('scale', 1); hz_ = SPEC.get('horn_z', 0.62); a0 = hr.get('al', 0.8)
  head_f, horn_f = [], set()
  for f in bm.faces:
    c = f.calc_center_median(); zf_ = (c.z - lo[2]) / H; al_ = (np.array(c[:]) @ F - amin) / aptp
    if al_ <= a0 or zf_ < hr.get('z_min', 0.25): continue   # al -1 + z_min -1 = whole-body remesh (wolf: carved TRELLIS fur ridges)
    if zf_ > hz_ + hr.get('horn_keep_dz', 0.06) and bvh.ray_cast(c - f.normal * 1e-3, -f.normal, SPEC.get('horn_thin', 0.15) * sc_)[0] is not None: horn_f.add(f.index); continue
    head_f.append((f.index, al_))
  src = body.copy(); src.data = body.data.copy(); bpy.context.scene.collection.objects.link(src); src.modifiers.clear()
  hd = body.copy(); hd.data = body.data.copy(); bpy.context.scene.collection.objects.link(hd); hd.modifiers.clear(); hd.name = 'head_remesh'
  keep = {i for i, _ in head_f}
  bmx = bmesh.new(); bmx.from_mesh(hd.data); bmx.faces.ensure_lookup_table()
  bmesh.ops.delete(bmx, geom=[f for f in bmx.faces if f.index not in keep], context='FACES'); bmx.to_mesh(hd.data); bmx.free()
  for o_ in bpy.context.selected_objects: o_.select_set(False)
  bpy.context.view_layer.objects.active = hd; hd.select_set(True)
  ls_ = max(hd.matrix_world.to_scale()); vox = hr.get('voxel_m', 0.012) / ls_
  md = hd.modifiers.new('th', 'SOLIDIFY'); md.thickness = hr.get('shell_m', 0.03) / ls_; md.offset = -1; md.use_even_offset = False   # scan skin is open: thicken so the voxel pass sees a volume
  with bpy.context.temp_override(object=hd): bpy.ops.object.modifier_apply(modifier='th')
  md = hd.modifiers.new('rm', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = vox; md.use_smooth_shade = True
  print('SHAGGY head piece faces', len(hd.data.polygons))
  with bpy.context.temp_override(object=hd): bpy.ops.object.modifier_apply(modifier='rm')
  print('SHAGGY remeshed faces', len(hd.data.polygons))
  md = hd.modifiers.new('sm', 'SMOOTH'); md.factor = hr.get('smooth', 0.6); md.iterations = hr.get('smooth_iters', 6)
  with bpy.context.temp_override(object=hd): bpy.ops.object.modifier_apply(modifier='sm')
  if hr.get('laplacian'):   # volume-keeping smooth: melts the remeshed lumps (wolf) without thinning ears and legs
    md = hd.modifiers.new('ls', 'LAPLACIANSMOOTH'); md.iterations = hr['laplacian'].get('iters', 20); md.lambda_factor = hr['laplacian'].get('lambda', 1.0); md.lambda_border = 0.0; md.use_volume_preserve = True; md.use_normalized = True
    with bpy.context.temp_override(object=hd): bpy.ops.object.modifier_apply(modifier='ls')
  hd.vertex_groups.clear()
  for g in src.vertex_groups: hd.vertex_groups.new(name=g.name)
  if not hd.data.uv_layers: hd.data.uv_layers.new(name=src.data.uv_layers[0].name)
  md = hd.modifiers.new('dt', 'DATA_TRANSFER'); md.object = src
  md.use_vert_data = True; md.data_types_verts = {'VGROUP_WEIGHTS'}; md.vert_mapping = 'POLYINTERP_NEAREST'; md.layers_vgroup_select_src = 'ALL'; md.layers_vgroup_select_dst = 'NAME'
  md.use_loop_data = True; md.data_types_loops = {'UV'}; md.loop_mapping = 'POLYINTERP_NEAREST'
  with bpy.context.temp_override(object=hd): bpy.ops.object.modifier_apply(modifier='dt')
  hd.data.materials.clear(); hd.data.materials.append(body.data.materials[0])
  cut = {i for i, a_ in head_f if a_ > a0 + hr.get('overlap_al', 0.03)}   # original head faces go; a thin band at the neck stays under the remeshed skin
  bmx = bmesh.new(); bmx.from_mesh(body.data); bmx.faces.ensure_lookup_table()
  bmesh.ops.delete(bmx, geom=[bmx.faces[i] for i in cut], context='FACES'); bmesh.ops.delete(bmx, geom=[v for v in bmx.verts if not v.link_faces], context='VERTS'); bmx.to_mesh(body.data); bmx.free()
  for o_ in bpy.context.selected_objects: o_.select_set(False)
  hd.select_set(True); body.select_set(True); bpy.context.view_layer.objects.active = body
  REMESH_START = len(body.data.polygons)   # faces from here on are the remeshed head skin
  with bpy.context.temp_override(active_object=body, selected_editable_objects=[body, hd]): bpy.ops.object.join()
  print('SHAGGY after join body faces', len(body.data.polygons), 'hd alive', 'head_remesh' in bpy.data.objects)
  bpy.data.objects.remove(src); body.data.update(); bm.free(); rest_geo()
  print('SHAGGY head remeshed: head faces', len(head_f), 'horn kept', len(horn_f), 'cut', len(cut), 'voxel', round(vox, 4))
if SPEC.get('head_smooth'):   # review 19 Dec: image-to-3D head = crumpled flaky lumps -> smooth the head below the horns (weights untouched)
  hs = SPEC['head_smooth']; al_v = (V @ F - amin) / aptp; zf_v = (V[:, 2] - lo[2]) / H
  hornf = set(); hornv = set()   # crown flaps are thin too: only horn ABOVE the crown (horn_keep_dz) is kept. horn verts (thin tubes, found by inward ray like the horn texel mask) + a 2-ring margin stay put
  for f in bm.faces:
    c = f.calc_center_median(); zf_ = (c.z - lo[2]) / H; al_ = (np.array(c[:]) @ F - amin) / aptp
    if zf_ > SPEC.get('horn_z', 0.62) + hs.get('horn_keep_dz', 0.06) and al_ > 0.75 and bvh.ray_cast(c - f.normal * 1e-3, -f.normal, SPEC.get('horn_thin', 0.15) * SPEC.get('scale', 1))[0] is not None:
      hornv.update(v.index for v in f.verts); hornf.add(f.index)
  for _ in range(2): hornv |= {e.other_vert(bm.verts[i]).index for i in list(hornv) for e in bm.verts[i].link_edges}
  sel = np.array([i for i in np.where((al_v > hs.get('al', 0.8)) & (al_v < hs.get('al_max', 0.93)) & (zf_v < hs.get('z_max', 0.62)) & (zf_v > 0.3))[0] if i not in hornv], int)   # muzzle/lips and horns excluded (thin parts collapse)
  flap = []   # crown flaps: thin loose sheets (image-to-3D noise) round the horn roots -> cut away, the skull is under them
  if hs.get('flap_m'):
    for f in bm.faces:
      c = f.calc_center_median(); zf_ = (c.z - lo[2]) / H; al_ = (np.array(c[:]) @ F - amin) / aptp
      if al_ > 0.78 and SPEC.get('horn_z', 0.62) - hs.get('flap_dz', 0.14) < zf_ < SPEC.get('horn_z', 0.62) + 0.06 and f.index not in hornf:
        th = hs['flap_m'] * SPEC.get('scale', 1)
        if bvh.ray_cast(c - f.normal * 1e-3, -f.normal, th)[0] is not None and bvh.ray_cast(c + f.normal * 1e-3, f.normal, th)[0] is None: flap.append(f.index)
  bmh = bmesh.new(); bmh.from_mesh(body.data); bmh.verts.ensure_lookup_table(); vs_ = [bmh.verts[int(i)] for i in sel]
  for _ in range(hs.get('iters', 12)): bmesh.ops.smooth_vert(bmh, verts=vs_, factor=hs.get('factor', 0.5), use_axis_x=True, use_axis_y=True, use_axis_z=True)
  if flap:
    bmh.faces.ensure_lookup_table(); bmesh.ops.delete(bmh, geom=[bmh.faces[i] for i in flap], context='FACES')
    bmesh.ops.delete(bmh, geom=[v for v in bmh.verts if not v.link_faces], context='VERTS')
  print('SHAGGY crown flap faces cut', len(flap))
  bmh.to_mesh(body.data); bmh.free(); body.data.update(); bm.free(); rest_geo()
  print('SHAGGY head smoothed verts', len(sel))

if SPEC.get('flap_cut'):   # review 20 Dec (horse): image-to-3D mane/forelock = dark ragged mesh ribbons. Thin sheets (inward ray hits own
  fc_ = SPEC['flap_cut']   # back side within th, outward ray free) inside the hair boxes are cut: the strand cards replace them
  im_ = body.data.materials[0].node_tree.nodes; im_ = next(n for n in im_ if n.type == 'TEX_IMAGE').image; Wi, Hi = im_.size
  pxi = np.array(im_.pixels[:], np.float32).reshape(Hi, Wi, 4); uvl_ = bm.loops.layers.uv.active
  th = fc_.get('thin_m', 0.05) * SPEC.get('scale', 1); dark = fc_.get('dark', 0.12); cut_ = []
  for f in bm.faces:
    c = f.calc_center_median(); zf_ = (c.z - lo[2]) / H; al_ = (np.array(c[:]) @ F - amin) / aptp
    b = next((b for b in SPEC.get('boxes', []) if b['name'] in fc_.get('boxes', ['mane', 'forelock']) and b['al'][0] - fc_.get('pad_al', 0.03) <= al_ <= b['al'][1] and b['z'][0] - fc_.get('pad_z', 0.1) <= zf_ <= b['z'][1]), None)
    if b is None or zf_ > fc_.get('ear_z', {}).get(b['name'], 2.0) or zf_ < fc_.get('z_min', {}).get(b['name'], -1.0): continue   # z_min: keep the eye socket (thin dark lids) out of the forelock cut
    dark = fc_.get('dark_by_box', {}).get(b['name'], fc_.get('dark', 0.12))   # mane flaps come pale too; the forelock box holds the ears (thin, pale): colour-gated there
    u = np.mean([l[uvl_].uv.x for l in f.loops]); v = np.mean([l[uvl_].uv.y for l in f.loops])
    lum = float(pxi[min(int(v * Hi), Hi - 1), min(int(u * Wi), Wi - 1), :3].mean())
    if lum > dark: continue
    if bvh.ray_cast(c - f.normal * 1e-3, -f.normal, th)[0] is not None: cut_.append(f.index)   # a flap's back side is within th; skin under a flap has the whole neck behind it
  if os.environ.get('SHAGGY_FLAP_DEBUG'):
    mr = bpy.data.materials.new('flapdbg'); mr.use_nodes = True; mr.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 0, 0, 1)
    body.data.materials.append(mr); ki = len(body.data.materials) - 1
    for i in cut_: body.data.polygons[i].material_index = ki
  else:
    bmx = bmesh.new(); bmx.from_mesh(body.data); bmx.faces.ensure_lookup_table()
    bmesh.ops.delete(bmx, geom=[bmx.faces[i] for i in cut_], context='FACES'); bmesh.ops.delete(bmx, geom=[v for v in bmx.verts if not v.link_faces], context='VERTS'); bmx.to_mesh(body.data); bmx.free()
    body.data.update(); bm.free(); rest_geo()
  print('SHAGGY mane flap faces cut', len(cut_))

# ---- body texture: coat colour (keeps the scan's light/dark pattern), dark hooves, horns untouched
mat = body.data.materials[0]; bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
img = bsdf.inputs['Base Color'].links[0].from_node.image; W_, H_ = img.size
px = np.array(img.pixels[:], np.float32).reshape(H_, W_, 4)
uvl = bm.loops.layers.uv.active
from PIL import Image, ImageDraw
mk_h = Image.new('L', (W_, H_), 0); mk_f = Image.new('L', (W_, H_), 0); mk_r = Image.new('L', (W_, H_), 0); dh, df, dr = ImageDraw.Draw(mk_h), ImageDraw.Draw(mk_f), ImageDraw.Draw(mk_r)
hz = SPEC.get('horn_z', 0.62); hoof_band = SPEC.get('hoof_band', 0.07)
rm_polys, mz_polys = [], []
for f in bm.faces:
  c = f.calc_center_median(); zf = (c.z - lo[2]) / H; al = (np.array(c[:]) @ F - amin) / aptp
  poly = [(l[uvl].uv.x * W_, (1 - l[uvl].uv.y) * H_) for l in f.loops]
  if zf < hoof_band: df.polygon(poly, fill=255)
  elif f.index >= globals().get('REMESH_START', 10 ** 9):
    rm_polys.append(poly)
    if al > SPEC.get('muzzle_al', 2): mz_polys.append(poly)   # dark moist muzzle so the face reads   # remeshed head skin: always coat (its UVs come from flaps that were horn-coloured)
  elif zf > hz + SPEC.get('horn_tex_dz', 0.0) and al > 0.75:   # crown flaps are thin too: horn colour only above the crown
    h1 = bvh.ray_cast(c - f.normal * 1e-3, -f.normal, SPEC.get('horn_thin', 0.15) * SPEC.get('scale', 1))
    if h1[0] is not None: dh.polygon(poly, fill=255)
    if h1[0] is not None and zf < hz + SPEC.get('horn_ring', 0.07): dr.polygon(poly, fill=255)   # dark keratin ring at the horn base
for poly in rm_polys: dh.polygon(poly, fill=0); dr.polygon(poly, fill=0)
horn = np.array(mk_h)[::-1] > 0; hoof = np.array(mk_f)[::-1] > 0   # Blender pixels are bottom-up
col = px[..., :3]; lum = col.mean(2, keepdims=True); rel = lum / max(float(np.median(lum)), 1e-4)
tgt = lin(SPEC['coat_srgb']); mix = SPEC.get('coat_mix', 0.85)
coat = col * (1 - mix) + np.clip(tgt[None, None, :] * SPEC.get('body_gain', 0.8) * np.clip(rel, SPEC.get('rel_floor', 0.45), SPEC.get('rel_cap', 1.3)) ** 0.6, 0, 1) * mix   # same base as the locks: under-coat and locks must match
coat = np.where(hoof[..., None], lin(SPEC.get('hoof_srgb', [70, 62, 55]))[None, None, :] * np.clip(rel, 0.6, 1.4), coat)
BC = SPEC.get('body_coat')
if BC:   # review 20 Dec (horse): even dun coat (scan's pale blotches clipped), dark points below the knee, mealy belly, dorsal stripe
  S_ = np.cross(F, [0, 0, 1.0]); lat_v = V @ S_; mid = float(np.median(lat_v)); lw = np.ptp(lat_v)
  mk_t = Image.new('RGB', (W_, H_), tuple(BC['srgb'])); mk_w = Image.new('L', (W_, H_), 0); mk_k = Image.new('L', (W_, H_), 0); dt_, dw_, dk_ = ImageDraw.Draw(mk_t), ImageDraw.Draw(mk_w), ImageDraw.Draw(mk_k)
  bt, lt, pt, st = [np.array(BC.get(k, BC['srgb']), float) for k in ('srgb', 'leg_srgb', 'belly_srgb', 'stripe_srgb')]
  for f in bm.faces:
    c = f.calc_center_median(); zf = (c.z - lo[2]) / H; al = (np.array(c[:]) @ F - amin) / aptp; nz = f.normal.z
    t_ = bt.copy(); w = BC.get('mix', 0.9) if al < BC.get('head_al', 0.88) else BC.get('head_mix', 0.5)
    k = np.clip((BC.get('leg_z', 0.3) - zf) / BC.get('leg_fade', 0.08), 0, 1); t_ = t_ * (1 - k) + lt * k
    if nz < -0.4 and zf > BC.get('leg_z', 0.3): t_ = t_ * 0.4 + pt * 0.6
    if al > BC.get('muzzle_al', 2): t_ = np.array(BC.get('muzzle_srgb', BC.get('belly_srgb', BC['srgb'])), float)   # mealy muzzle
    if 'stripe_srgb' in BC and abs(float(np.array(c[:]) @ S_) - mid) < BC.get('stripe_w', 0.025) * SPEC.get('scale', 1) and nz > 0.5 and BC.get('stripe_al', [0.06, 0.62])[0] < al < BC.get('stripe_al', [0.06, 0.62])[1]: t_ = st
    if 'crest_srgb' in BC and nz > BC.get('crest_nz', 0.2) and abs(float(np.array(c[:]) @ S_) - mid) < BC.get('crest_w', 0.07) * SPEC.get('scale', 1) and any(b['name'] in ('mane', 'forelock') and b['al'][0] <= al <= b['al'][1] and b['z'][0] <= zf <= min(b['z'][1], BC.get('crest_zmax', {}).get(b['name'], 2.0)) for b in SPEC.get('boxes', [])):
      k_ = np.clip((zf - min(b_['z'][0] for b_ in SPEC['boxes'] if b_['name'] == 'mane')) / BC.get('crest_fade', 0.08), 0, 1) if al < next(b_ for b_ in SPEC['boxes'] if b_['name'] == 'mane')['al'][1] else 1.0
      t_ = t_ * (1 - k_) + np.array(BC['crest_srgb'], float) * k_; w = w * (1 - k_) + k_   # fades in above the mane box floor (hard dark edge on the neck side)   # skin under the mane is mane-dark (pale crest showed through the card gaps)
    poly = [(l[uvl].uv.x * W_, (1 - l[uvl].uv.y) * H_) for l in f.loops]
    dt_.polygon(poly, fill=tuple(int(x) for x in t_)); dw_.polygon(poly, fill=int(w * 255)); dk_.polygon(poly, fill=255 if zf > BC.get('leg_z', 0.3) else 0)   # legs: no keep-dark (scan's dark legs are red-brown)
  from PIL import ImageFilter
  bl_ = BC.get('blur_px', 4); mk_t = mk_t.filter(ImageFilter.GaussianBlur(bl_)); mk_w = mk_w.filter(ImageFilter.MaxFilter(2 * bl_ + 1)).filter(ImageFilter.GaussianBlur(bl_))   # grow weights past chart edges first: blur alone left the scan's colour as seam lines
  tg = np.array(mk_t)[::-1].astype(np.float32) / 255.0   # Blender byte-image pixels are sRGB-encoded: targets go in as sRGB
  wg = (np.array(mk_w)[::-1].astype(np.float32) / 255.0)[..., None]
  kd = (np.array(mk_k.filter(ImageFilter.GaussianBlur(bl_)))[::-1].astype(np.float32) / 255.0)[..., None]
  wg = wg * (1 - kd + kd * np.clip((rel - BC.get('keep_dark', [0.35, 0.6])[0]) / np.ptp(BC.get('keep_dark', [0.35, 0.6])), 0, 1))   # very dark scan texels (mane base, eye, nostril) stay
  r_ = np.clip(rel, *BC.get('rel', [0.8, 1.1])) ** 0.6
  if BC.get('grain', 0) > 0:   # short hair strokes (nature/coat.py): an evened coat with no grain reads as plastic
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from coat import grain as _grain
    r_ = r_ * (1 + _grain(H_, W_, np.random.default_rng(11), contrast=BC['grain'])[..., None])
  coat = np.where(hoof[..., None], coat, col * (1 - wg) + np.clip(tg * r_, 0, 1) * wg)
  print('SHAGGY body coat: mean weight', round(float(wg.mean()), 3))
hc_ = lin(SPEC['horn_srgb']) * np.clip(rel, 0.5, 1.6) ** 0.5 if SPEC.get('horn_srgb') else col   # one keratin colour: no pale blotches
px[..., :3] = np.where(horn[..., None], hc_, coat)
mk_m = Image.new('L', (W_, H_), 0); dm = ImageDraw.Draw(mk_m)
for poly in mz_polys: dm.polygon(poly, fill=255)
mz = np.array(mk_m)[::-1] > 0; px[..., :3] = np.where(mz[..., None], lin(SPEC.get('muzzle_srgb', [44, 38, 34]))[None, None, :] * np.clip(rel, 0.7, 1.3), px[..., :3])
ring = np.array(mk_r)[::-1] > 0; print('SHAGGY horn ring texels', int(ring.sum())); px[..., :3] = np.where(ring[..., None], lin(SPEC.get('horn_ring_srgb', [58, 50, 42]))[None, None, :] * np.clip(rel, 0.7, 1.3), px[..., :3])
if BC:   # texels outside every UV chart take the nearest chart colour: bilinear taps and LOD bakes at chart edges read them (pale seam lines on the dark crest)
  mk_c = Image.new('L', (W_, H_), 0); dc_ = ImageDraw.Draw(mk_c)
  for f in bm.faces: dc_.polygon([(l[uvl].uv.x * W_, (1 - l[uvl].uv.y) * H_) for l in f.loops], fill=255)
  cov = np.array(mk_c)[::-1] > 0; acc = px[..., :3] * cov[..., None]; cv = cov.astype(np.float32)
  for _ in range(BC.get('dilate_px', 12)):
    sa = sum(np.roll(np.roll(acc, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)); sc = sum(np.roll(np.roll(cv, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    new_ = (cv == 0) & (sc > 0); acc[new_] = sa[new_] / sc[new_][:, None]; cv[new_] = 1.0
  px[..., :3] = np.where(cov[..., None], px[..., :3], acc)
im2 = bpy.data.images.new(ID + '_coat', W_, H_); im2.pixels.foreach_set(px.ravel()); im2.file_format = 'PNG'; im2.pack()
bsdf.inputs['Base Color'].links[0].from_node.image = im2
print('SHAGGY body texels horn', int(horn.sum()), 'hoof', int(hoof.sum()))

# ---- eyes (review 20 Dec, horse: the scan's eye is a closed dark smear): a glossy eyeball set into each eye socket,
# found the way qa/gloss_regions finds wet eyes (darkest compact round blob in the eye box), skinned to the head bone
eye_obs = []
if SPEC.get('eye'):
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import gloss_regions as _gr
  ES = SPEC['eye']; import copy as _cp; cfgq = _cp.deepcopy(_gr.CFG['kinds']['quad'])
  if 'f' in ES: cfgq['eye']['f'] = ES['f']   # eye box along the head (snout tip = 0): keeps dark poll/forelock patches out
  if 'u' in ES: cfgq['eye']['u'] = ES['u']
  fcs = np.array([f.calc_center_median()[:] for f in bm.faces])
  uvl_ = bm.loops.layers.uv.active; uvc = np.array([[np.mean([l[uvl_].uv.x for l in f.loops]), np.mean([l[uvl_].uv.y for l in f.loops])] for f in bm.faces])
  ii = np.clip(((1 - uvc[:, 1]) * H_).astype(int), 0, H_ - 1)[:, None]; jj = np.clip((uvc[:, 0] * W_).astype(int), 0, W_ - 1)[:, None]
  srcpx = np.array(img.pixels[:], np.float32).reshape(H_, W_, 4)[::-1]   # scan colours (before recolour), top-down
  lumf = _gr.srgb2lin(srcpx[ii[:, 0], jj[:, 0], :3]) @ _gr.LUM
  if F[1] > -0.5: raise SystemExit('eye finder assumes the head at -Y')
  frame = {'tip_y': float(V[:, 1].min()), 'length': ES.get('head_len_al', 0.27) * aptp}
  hm = V[:, 1] < frame['tip_y'] + frame['length']; frame['xc'] = float(np.median(V[hm, 0]))
  f_, u_, s_, head_ = _gr.head_local(fcs, frame)
  eyes = _gr.find_eyes(fcs, lumf, f_, u_, s_, head_, frame, cfgq, float(np.median(lumf[head_])))
  if ES.get('at'):   # fixed head-local spot (finder unreliable on a smeared scan face): nearest side-facing face on each side
    eyes = []
    for sg in (1, -1):
      ok = head_ & (np.sign(s_) == sg) & (np.abs(s_) > ES.get('s_min', 0.5))
      j = np.where(ok)[0][np.argmin((f_[ok] - ES['at'][0]) ** 2 + (u_[ok] - ES['at'][1]) ** 2)]
      eyes.append({'side': 'L' if sg > 0 else 'R', 'centre': fcs[j], 'f': float(f_[j]), 'u': float(u_[j]), 'r': 0.0, 'mirrored': False})
  if len(eyes) == 2 and (abs(eyes[0]['u'] - eyes[1]['u']) > ES.get('max_du', 0.08) or abs(eyes[0]['f'] - eyes[1]['f']) > ES.get('max_df', 0.06)):   # disagreeing pair: the higher blob is forelock/mane shadow
    good = min(eyes, key=lambda e: e['u']) if ES.get('prefer', 'low') == 'low' else max(eyes, key=lambda e: e['u'])
    ok = head_ & (np.sign(s_) != np.sign(s_[np.argmin(((fcs - good['centre']) ** 2).sum(1))])) & (np.abs(s_) > 0.5)
    j = np.where(ok)[0][np.argmin((f_[ok] - good['f']) ** 2 + (u_[ok] - good['u']) ** 2)]   # mirror in head-local f/u (the rest-pose head is turned: no x mirror)
    eyes = [good, dict(good, side='L' if good['side'] == 'R' else 'R', centre=fcs[j], f=float(f_[j]), u=float(u_[j]), mirrored=True)]
  print('SHAGGY eyes', [(e['side'], round(e['f'], 3), round(e['u'], 3), round(e['r'], 3), e['mirrored']) for e in eyes])
  me_ = bpy.data.materials.new(ID + '_eye'); me_.use_nodes = True; nb_ = me_.node_tree.nodes['Principled BSDF']
  nb_.inputs['Base Color'].default_value = tuple(list(lin(ES.get('srgb', [34, 24, 18]))) + [1])
  nb_.inputs['Roughness'].default_value = ES.get('rough', 0.04)
  hb = ES.get('bone', 'head'); inv_w = body.matrix_world.inverted()
  for e in eyes:
    loc, nrm, _, _ = bvh.find_nearest(Vector(e['centre']))
    r = ES.get('r_m', 0.03) * SPEC.get('scale', 1); n = nrm.normalized(); up = Vector((0, 0, 1)); fw = n.cross(up).normalized(); up = fw.cross(n).normalized()
    c = loc - n * r * ES.get('inset', 0.5) + up * ES.get('up_m', 0.0) * SPEC.get('scale', 1) + Vector(F) * ES.get('fwd_m', 0.0) * SPEC.get('scale', 1)   # blob centre sits behind the scan's eye slit
    bme = bmesh.new(); bmesh.ops.create_uvsphere(bme, u_segments=24, v_segments=14, radius=1.0)
    R3 = Matrix((fw * r * ES.get('len', 1.0), up * r * ES.get('ht', 0.75), n * r * ES.get('depth', 0.7))).transposed()
    for v in bme.verts: v.co = c + R3 @ v.co
    if R3.determinant() < 0: bmesh.ops.reverse_faces(bme, faces=bme.faces)   # left-handed frame mirrors the sphere: eyeballs came out inside-out (glb_audit 'inverted')
    me_e = bpy.data.meshes.new('eye_' + e['side']); bme.to_mesh(me_e); bme.free(); me_e.transform(inv_w)
    for pl in me_e.polygons: pl.use_smooth = True
    ce_ = me_e.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ce_.data.foreach_set('color', np.ones(len(me_e.loops) * 4, np.float32))   # joined COLOR_0 must be white
    me_e.materials.append(me_); eo = bpy.data.objects.new('eye_' + e['side'], me_e); bpy.context.scene.collection.objects.link(eo); eo.matrix_world = body.matrix_world
    vg = eo.vertex_groups.new(name=hb); vg.add(list(range(len(me_e.vertices))), 1.0, 'REPLACE'); eye_obs.append(eo)

if eye_obs and SPEC['eye'].get('lid_srgb'):   # dark lid + lashes round the eyeball (a bare ball in dun skin read half-shut)
  mk_l = Image.new('L', (W_, H_), 0); dl_ = ImageDraw.Draw(mk_l); rl = SPEC['eye'].get('lid_r', 1.6) * SPEC['eye'].get('r_m', 0.03) * SPEC.get('scale', 1)
  ecs = [np.array(eo.matrix_world @ (sum((v.co for v in eo.data.vertices), Vector()) / len(eo.data.vertices))) for eo in eye_obs]
  for f in bm.faces:
    c = np.array(f.calc_center_median()[:])
    if min(np.linalg.norm(c - e_) for e_ in ecs) < rl: dl_.polygon([(l[uvl].uv.x * W_, (1 - l[uvl].uv.y) * H_) for l in f.loops], fill=255)
  from PIL import ImageFilter as _IF
  lm = (np.array(mk_l.filter(_IF.GaussianBlur(3)))[::-1].astype(np.float32) / 255.0)[..., None]
  p2 = np.array(im2.pixels[:], np.float32).reshape(H_, W_, 4); p2[..., :3] = p2[..., :3] * (1 - lm) + (np.array(SPEC['eye']['lid_srgb']) / 255.0) * lm
  im2.pixels.foreach_set(p2.ravel()); im2.pack(); print('SHAGGY eyelid texels', int((lm > 0.5).sum()))
COATN = None
if SPEC.get('coat_normal'):   # hair-flow normal (tiling strokes) + sheen: the evened coat read as smooth plastic
  cn = SPEC['coat_normal']; NN = cn.get('res', 512); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coat as _ct
  hgt = _ct.grain(NN, NN, np.random.default_rng(3), width=cn.get('width', 2.5), length=cn.get('length', 12), contrast=1.0)
  nm = _ct.add_normal(np.dstack([np.full((NN, NN), 0.5), np.full((NN, NN), 0.5), np.ones((NN, NN))]).astype(np.float32), hgt, cn.get('strength', 1.5))
  COATN = bpy.data.images.new(ID + '_coat_n', NN, NN); COATN.colorspace_settings.name = 'Non-Color'; COATN.pixels.foreach_set(np.dstack([nm, np.ones((NN, NN, 1), np.float32)]).ravel()); COATN.file_format = 'PNG'; COATN.pack()   # colour space first: setting it after regenerates the buffer (all-zero normal map = black body)
def coat_look(m):   # adds the tiling hair normal + sheen to a body material
  if COATN is None: return
  cn = SPEC['coat_normal']; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
  tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (cn.get('tile', 12),) * 3
  tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = COATN; nm_ = nt.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = cn.get('map_strength', 0.7)
  nt.links.new(tc.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], tx.inputs['Vector']); nt.links.new(tx.outputs['Color'], nm_.inputs['Color']); nt.links.new(nm_.outputs['Normal'], b.inputs['Normal'])
  b.inputs['Sheen Weight'].default_value = cn.get('sheen', 0.35); b.inputs['Sheen Roughness'].default_value = cn.get('sheen_rough', 0.45); b.inputs['Sheen Tint'].default_value = tuple(list(np.array(cn.get('sheen_srgb', [230, 200, 160])) / 255.0) + [1])
if COATN is not None and not SPEC.get('lod_bake'): coat_look(body.data.materials[0])

# ---- lock atlas: 4 locks side by side, each drawn from ~110 strands (root narrow, tips spread and ragged)
AW, AH, NL = 1024, 1024, 4
acol = np.zeros((AH, AW, 3), np.float32); aal = np.zeros((AH, AW), np.float32)
base = np.array(SPEC['card_srgb'], float) / 255.0 if 'card_srgb' in SPEC else tgt * SPEC.get('card_gain', 0.85)   # atlas pixels are sRGB-encoded: lin() targets drew near-black locks (horse mane read as a helmet)
for k in range(NL):
  cx = (k + 0.5) * AW / NL; hw = AW / NL * 0.5; lk = [0.8, 1.0, 1.15, 0.9][k]   # each lock its own shade
  wph, wamp, wfr = rng.uniform(0, 6.3), rng.uniform(6, 14), rng.uniform(5, 9)   # the whole lock waves together
  subs = cx + rng.uniform(-0.7, 0.7, 4) * hw   # strands gather into sub-clumps
  for s in range(SPEC.get('strands', 120)):   # near-parallel strands filling the whole card width: a lock, not a feather
    x0 = cx + rng.uniform(-0.95, 0.95) * hw; sc = subs[int(rng.integers(0, 4))]; x1 = sc + (x0 - sc) * SPEC.get('tip_gather', 0.45) + rng.uniform(-0.06, 0.06) * hw; L = rng.uniform(0.45, 1.0)   # bundle tapers to its tip
    ph, amp = rng.uniform(0, 6.3), rng.uniform(1, 5); c_ = base * lk * rng.uniform(0.6, 1.3) * np.array([1, rng.uniform(0.95, 1.05), rng.uniform(0.9, 1.08)])
    t = np.linspace(0, L, int(AH * L * 1.5)); x = x0 + (x1 - x0) * t ** 1.3 + wamp * t * np.sin(t * wfr + wph) + amp * 0.4 * np.sin(t * rng.uniform(6, 14) + ph); y = t * (AH - 2)
    wpx = rng.uniform(0.9, 1.9) * (1 - 0.4 * t / L)
    for dx in (-1, 0, 1):
      xi = np.clip((x + dx).astype(int), 0, AW - 1); yi = np.clip(y.astype(int), 0, AH - 1)
      a_ = np.clip(wpx - abs(dx) * 1.0, 0, 1) * np.clip((L - t) / 0.18, 0.0, 1)
      m = a_ > aal[yi, xi]; aal[yi[m], xi[m]] = a_[m]; acol[yi[m], xi[m]] = c_[None, :] * (1 + SPEC.get('tip_bleach', 0.5) * (t[m] / L) ** 1.5)[:, None] * (1 + SPEC.get('edge_light', 0.0) * (abs(x0 - cx) / hw) ** 2)   # sun-bleached tips; lone outer strands catch light
fillc = acol[aal > 0.5].mean(0); acol[aal < 0.05] = fillc   # transparent texels keep lock colour (no dark mip fringe)
apx = np.ones((AH, AW, 4), np.float32); apx[..., :3] = acol[::-1]; apx[..., 3] = aal[::-1]   # v=1 is the root (top row)
ima = bpy.data.images.new(ID + '_locks', AW, AH, alpha=True); ima.pixels.foreach_set(apx.ravel()); ima.file_format = 'PNG'; ima.pack()
mc = bpy.data.materials.new(ID + '_locks'); mc.use_nodes = True; nb = mc.node_tree.nodes['Principled BSDF']; tn = mc.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = ima
mc.node_tree.links.new(tn.outputs['Color'], nb.inputs['Base Color']); mc.node_tree.links.new(tn.outputs['Alpha'], nb.inputs['Alpha'])
ca = mc.node_tree.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; mm = mc.node_tree.nodes.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.blend_type = 'MULTIPLY'; mm.inputs['Factor'].default_value = 1.0
mc.node_tree.links.new(tn.outputs['Color'], mm.inputs['A']); mc.node_tree.links.new(ca.outputs['Color'], mm.inputs['B']); mc.node_tree.links.new(mm.outputs['Result'], nb.inputs['Base Color'])   # per-lock tint (COLOR_0)
nb.inputs['Roughness'].default_value = 0.72; mc.use_backface_culling = False
try: mc.blend_method = 'CLIP'; mc.alpha_threshold = 0.4
except Exception: pass

# ---- roots: area-weighted over faces, length by zone
fa = np.array([f.calc_area() for f in bm.faces]); fc = np.array([f.calc_center_median()[:] for f in bm.faces]); fn = np.array([f.normal[:] for f in bm.faces])
zf_f = (fc[:, 2] - lo[2]) / H; al_f = (fc @ F - amin) / aptp
Z = SPEC['zones']
def zone_box(zf, al, nz):   # SPEC 'boxes': hair only where a box says (horse mane/forelock/tail); first match wins
  for b in SPEC.get('boxes', []):
    if b['al'][0] <= al <= b['al'][1] and b['z'][0] <= zf <= b['z'][1] and nz >= b.get('nz_min', -2): return b
  return None
def zone_len(zf, al, nz):
  if 'boxes' in SPEC:
    b = zone_box(zf, al, nz); return b['len'] if b else 0.0
  if zf < Z['leg_z']: return Z['leg_len'] if zf > Z['leg_z'] * 0.55 else 0.0
  if al > Z['head_al']:
    if Z.get('forelock_len') and hz - Z.get('forelock_dz', 0.16) < zf < hz + 0.03: return Z['forelock_len']   # shaggy forelock over the poll: real yaks have one, and it covers the scan's crumpled crown
    if zf > hz - 0.06: return 0.0   # crown/horn base
    return Z['beard_len'] if nz < -0.2 else Z['head_len']
  if al < Z['tail_al']: return Z['rump_len']
  if zf > Z['back_z']: return Z['back_len']
  return Z['skirt_len'] + Z.get('drape', 0.0) * (zf - Z['leg_z']) * H / SPEC.get('scale', 1)   # locks rooted high on the flank fall past the belly line
w_f = np.array([fa[i] * (zone_len(zf_f[i], al_f[i], fn[i][2]) > 0) for i in range(len(fa))])
down = Vector((0, 0, -1))
SZ = SPEC.get('short', {})
def short_zone(zf, al):   # head, neck top, upper back and whole legs get a short lying coat (review: bare thin legs, crumpled head)
  if zf < hoof_band + 0.02: return False
  if al > Z['head_al']: return SZ.get('head', False) and zf < hz - 0.03 and al < SZ.get('muzzle_al', 0.97)   # off: head cards read as flakes
  return zf < Z['leg_z'] or zf > SZ.get('top_z', 0.8)
ws_f = np.array([fa[i] * short_zone(zf_f[i], al_f[i]) for i in range(len(fa))], float) if 'head_al' in Z else np.zeros(len(fa))
def make_cards(n_cards, segs, width_mul, short=False):
  wts = ws_f if short else w_f
  idx = rng.choice(len(fa), n_cards, p=wts / wts.sum())
  bm2 = bmesh.new(); uv2 = bm2.loops.layers.uv.new('UVMap'); cl2 = bm2.loops.layers.float_color.new('Col'); roots = []
  NC = 1 if short else SPEC.get('clump', 3)
  for i in idx[:max(1, len(idx) // NC)]:
    f = bm.faces[int(i)]; a_, b_ = rng.uniform(0, 1, 2)
    if a_ + b_ > 1: a_, b_ = 1 - a_, 1 - b_
    vs = [v.co for v in f.verts]; p0 = vs[0] + (vs[1] - vs[0]) * a_ + (vs[-1] - vs[0]) * b_; n = f.normal.copy()
    L0 = (SPEC['short']['len'] * rng.uniform(0.7, 1.3) if short else zone_len(zf_f[i], al_f[i], n.z) * rng.uniform(0.7, 1.15)) * SPEC.get('scale', 1)
    if L0 <= 0: continue
    g_ = down if not short else (down * 0.6 - Vector(F) * 0.8).normalized()   # short coat lies back toward the tail and down the legs
    d = (g_ - n * g_.dot(n)); d = d.normalized() if d.length > 1e-4 else n.cross(Vector(F)).normalized()
    bx = {} if short else (zone_box(zf_f[i], al_f[i], n.z) or {})
    d = (d + n * (SPEC['short']['lift'] if short else bx.get('lift', SPEC.get('lift', 0.35)))).normalized()
    ww = SPEC['short']['width'] if short else bx.get('width', SPEC.get('lock_width', [0.02, 0.038]))
    side = d.cross(n).normalized(); wid0 = rng.uniform(*ww) * SPEC.get('scale', 1) * width_mul
    tint0 = rng.uniform(0.72, 1.22) * np.array([1, rng.uniform(0.96, 1.03), rng.uniform(0.9, 1.06)])
    if bx.get('srgb'): tint0 = tint0 * lin(bx['srgb']) / np.maximum(base, 1e-4)   # this box's hair colour (dark mane on a dun horse)
    wav, wph = (0.0 if short else rng.uniform(0.01, 0.025) * SPEC.get('scale', 1)), rng.uniform(0, 6.3)
    if not short and rng.uniform() < bx.get('wisp_share', 0.0):   # review 20 Dec (horse mane = dark mass): sparse narrow sun-lit wisps over the mass so single strands read
      wid0 *= bx.get('wisp_w', 0.35); L0 *= bx.get('wisp_len', 1.1); tint0 = tint0 * bx.get('wisp_light', 1.8); d = (d + n * 0.12).normalized(); wav *= 1.6
    for c in range(NC):   # a clump: neighbouring locks rooted side by side whose tips gather together
      off_c = (c - (NC - 1) / 2) * wid0 * 0.7; p = p0 + side * off_c; L = L0 * rng.uniform(0.85, 1.1); wid = wid0 * rng.uniform(0.8, 1.1)
      tint = tint0 * rng.uniform(0.92, 1.08)
      pts = [p - n * 0.006]; dd = d.copy(); seg = L / segs
      for s in range(segs):
        dd = (dd + g_ * (0.15 if short else bx.get('gravity', SPEC.get('gravity', 0.55)))).normalized(); q = pts[-1] + dd * seg
        tt = (s + 1) / segs; q = q - side * off_c * 0.6 * tt / segs + side * wav * math.sin(wph + 2.4 * tt)   # gather + wave
        loc, nrm, _, dist = bvh.find_nearest(q)
        off = 0.004 if short else 0.012 + 0.01 * s
        if loc is not None and (q - loc).dot(nrm) < off: q = loc + nrm * off   # drape over the body, never through it
        pts.append(q)
      col_ = int(rng.integers(0, NL)); u0, u1 = col_ / NL, (col_ + 1) / NL; row = []
      for s, q in enumerate(pts):
        t = s / segs; w = wid * (1.0 - 0.55 * t)   # locks taper to their tips
        row.append((bm2.verts.new(q - side * w / 2), bm2.verts.new(q + side * w / 2), 1 - t))
      for s in range(segs):
        fq = bm2.faces.new((row[s][0], row[s][1], row[s + 1][1], row[s + 1][0]))
        for lp, uv in zip(fq.loops, ((u0, row[s][2]), (u1, row[s][2]), (u1, row[s + 1][2]), (u0, row[s + 1][2]))): lp[uv2].uv = uv; lp[cl2] = (*tint, 1.0)
      roots.append((p, 2 * (segs + 1)))
  me2 = bpy.data.meshes.new('locks'); bm2.to_mesh(me2); bm2.free()
  return me2, roots

# ---- skin weights: every card vertex takes the weights of the body vertex nearest its root (rigid follow)
bw = []   # per body vertex: [(group name, w)]
gnames = {g.index: g.name for g in body.vertex_groups}
for v in body.data.vertices: bw.append([(gnames[g.group], g.weight) for g in v.groups if g.weight > 0.01])
kd = KDTree(len(V)); [kd.insert(V[i], i) for i in range(len(V))]; kd.balance()
inv = body.matrix_world.inverted()

def bake_lod(ob, res):
  sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.cycles.device = 'CPU'
  src = body.copy(); src.data = body.data.copy(); bpy.context.scene.collection.objects.link(src); src.modifiers.clear(); src.matrix_world = ob.matrix_world
  for o_ in bpy.context.view_layer.objects: o_.select_set(False)
  uvn = ob.data.uv_layers.new(name='bake'); ob.data.uv_layers.active = uvn
  bpy.context.view_layer.objects.active = ob; ob.select_set(True)
  with bpy.context.temp_override(active_object=ob, object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
  img = bpy.data.images.new(ob.name + '_d', res, res); m_ = bpy.data.materials.new(ob.name + '_coat'); m_.use_nodes = True
  nt_ = m_.node_tree; tx = nt_.nodes.new('ShaderNodeTexImage'); tx.image = img; nt_.nodes.active = tx
  bs_ = nt_.nodes['Principled BSDF']; ob_m = body.data.materials[0]; ob_b = next(n for n in ob_m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
  for k in ('Roughness', 'Metallic'): bs_.inputs[k].default_value = ob_b.inputs[k].default_value
  ob.data.materials.clear(); ob.data.materials.append(m_)
  src.select_set(True); ob.select_set(True); bpy.context.view_layer.objects.active = ob
  sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = SPEC.get('bake_cage', 0.12) * SPEC.get('scale', 1); sc.render.bake.max_ray_distance = 0.0; sc.render.bake.margin = 16   # far LODs sit up to ~10 cm off the scan: short rays missed = black seams
  sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True
  with bpy.context.temp_override(active_object=ob, selected_objects=[src, ob], selected_editable_objects=[src, ob]): bpy.ops.object.bake(type='DIFFUSE')
  img.pack(); nt_.links.new(tx.outputs['Color'], bs_.inputs['Base Color']); coat_look(m_)
  for p_ in ob.data.polygons: p_.use_smooth = True
  for u in list(ob.data.uv_layers):
    if u.name != 'bake': ob.data.uv_layers.remove(u)
  ob.data.uv_layers['bake'].name = 'UVMap'   # same name as the cards' UV layer: joined under another name, the cards read the bake UVs (zeros) = no strands
  bpy.data.objects.remove(src); print('SHAGGY baked', ob.name, res)

FAR_CUT = []
if SPEC.get('flap_cut', {}).get('far_from_lod') is not None:   # far LODs: decimation blows the leftover thin mane flakes up into big pale chips -> cut every thin face in the hair boxes (eyes, ears kept)
  fc_ = SPEC['flap_cut']; th = fc_.get('far_thin_m', 0.06) * SPEC.get('scale', 1)
  ecs_ = [np.array(eo.matrix_world @ (sum((v.co for v in eo.data.vertices), Vector()) / len(eo.data.vertices))) for eo in eye_obs]
  for f in bm.faces:
    c = f.calc_center_median(); zf_ = (c.z - lo[2]) / H; al_ = (np.array(c[:]) @ F - amin) / aptp
    b = next((b for b in SPEC.get('boxes', []) if b['name'] in fc_.get('boxes', ['mane', 'forelock']) and b['al'][0] - fc_.get('pad_al', 0.03) <= al_ <= b['al'][1] and b['z'][0] - fc_.get('pad_z', 0.1) <= zf_ <= b['z'][1]), None)
    if b is None or zf_ > fc_.get('ear_z', {}).get(b['name'], 2.0): continue
    if ecs_ and min(np.linalg.norm(np.array(c[:]) - e_) for e_ in ecs_) < fc_.get('eye_keep_m', 0.09) * SPEC.get('scale', 1): continue
    if bvh.ray_cast(c - f.normal * 1e-3, -f.normal, th)[0] is not None: FAR_CUT.append(f.index)
  print('SHAGGY far-LOD flake faces', len(FAR_CUT))
lods = []
for li, (btris, ncards, segs, nshort) in enumerate(SPEC['lod']):
  ob = body.copy(); ob.data = body.data.copy(); bpy.context.scene.collection.objects.link(ob); ob.name = '%s_LOD%d' % (ID, li); ob.parent = body.parent; ob.matrix_world = body.matrix_world
  tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
  if btris < tris:
    bmw = bmesh.new(); bmw.from_mesh(ob.data)
    if FAR_CUT and li >= SPEC['flap_cut']['far_from_lod']:
      bmw.faces.ensure_lookup_table(); bmesh.ops.delete(bmw, geom=[bmw.faces[i] for i in FAR_CUT], context='FACES'); bmesh.ops.delete(bmw, geom=[v for v in bmw.verts if not v.link_faces], context='VERTS')
    bmesh.ops.remove_doubles(bmw, verts=bmw.verts, dist=1e-5)
    if li >= SPEC.get('drop_loose_from_lod', 99):   # far LODs: the scan's loose mesh-hair ribbons can't collapse and eat the whole budget (body folds to a box); hair cards replace them
      bmw.faces.ensure_lookup_table(); seen = set(); parts = []
      for f0 in bmw.faces:
        if f0.index in seen: continue
        st = [f0]; seen.add(f0.index); comp = []
        while st:
          f_ = st.pop(); comp.append(f_)
          for e in f_.edges:
            for g in e.link_faces:
              if g.index not in seen: seen.add(g.index); st.append(g)
        parts.append(comp)
      big = max(len(c) for c in parts); drop = [f_ for c in parts if len(c) < big * SPEC.get('loose_keep', 0.05) for f_ in c]
      bmesh.ops.delete(bmw, geom=drop, context='FACES'); print('SHAGGY LOD%d dropped loose faces' % li, len(drop), 'of parts', len(parts))
    bmw.to_mesh(ob.data); bmw.free()   # glTF splits verts at every UV chart: unwelded, decimation opens cracks between charts (dark slivers)
    bpy.context.view_layer.objects.active = ob
    for _ in range(8):   # halve at most per pass: one deep collapse on the welded scan folded the far LOD into big sheets
      cur = sum(len(p.vertices) - 2 for p in ob.data.polygons)
      if cur <= btris * 1.05: break
      md = ob.modifiers.new('dec', 'DECIMATE'); md.ratio = max(btris / cur, 0.5); ob.modifiers.move(len(ob.modifiers) - 1, 0)
      with bpy.context.temp_override(object=ob): bpy.ops.object.modifier_apply(modifier='dec')
    if SPEC.get('lod_bake'): bake_lod(ob, SPEC['lod_bake'][li])   # decimation drags triangles across the scan's UV charts (dark slivers): fresh UVs + baked colour
  ca_ = ob.data.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER'); ca_.data.foreach_set('color', np.ones(len(ob.data.loops) * 4, np.float32))   # body: white tint, else joined COLOR_0 = black body in three.js
  me2, roots = make_cards(ncards, segs, SPEC['lod_width'][li])
  if nshort:
    me3, roots3 = make_cards(nshort, 1, SPEC['lod_width'][li], short=True)
    bmj = bmesh.new(); bmj.from_mesh(me2); bmj.from_mesh(me3); bmj.to_mesh(me2); bmj.free(); roots += roots3
  me2.transform(inv); co = bpy.data.objects.new('locks', me2); bpy.context.scene.collection.objects.link(co); co.matrix_world = body.matrix_world
  for g in body.vertex_groups: co.vertex_groups.new(name=g.name)
  vi = 0
  for p, nv in roots:
    _, j, _ = kd.find(p)
    for gname, w in bw[j]: co.vertex_groups[gname].add(list(range(vi, vi + nv)), w, 'REPLACE')
    vi += nv
  me2.materials.append(mc)
  for o_ in bpy.context.selected_objects: o_.select_set(False)
  ob.select_set(True); co.select_set(True); bpy.context.view_layer.objects.active = ob
  for eo in eye_obs:   # every LOD gets the eyeballs (copies: join consumes them)
    ec = eo.copy(); ec.data = eo.data.copy(); bpy.context.scene.collection.objects.link(ec); ec.select_set(True)
    for g in body.vertex_groups:
      if g.name not in ec.vertex_groups: ec.vertex_groups.new(name=g.name)
  bpy.ops.object.join()
  ob.data.name = ob.name + '_mesh'
  print('SHAGGY LOD%d tris %d (cards %d, short %d)' % (li, sum(len(p.vertices) - 2 for p in ob.data.polygons), ncards, nshort))
  lods.append(ob)
bpy.data.objects.remove(body)
for eo in eye_obs: bpy.data.objects.remove(eo)
info = json.loads(tw) if isinstance(tw, str) else {}
info.update({'species': ID, 'name': SPEC.get('name', 'shaggy beast'), 'fur': 'long-lock hair cards (skinned) from fibres/fur.py look', 'scale_from': SPEC.get('from', SRC.split('/')[-1]), 'lods': [o.name for o in lods]})
for o in lods: o['tw'] = json.dumps(info)
arm['tw'] = json.dumps(info)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True, export_animation_mode='ACTIONS', export_skins=True)
import struct   # alpha-tested locks: glTF MASK (exporter may write BLEND from a plain alpha link)
d = open(OUT, 'rb').read(); nj = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + nj]); rest = d[20 + nj:]
for m_ in J['materials']:
  if m_['name'].endswith('_locks'): m_['alphaMode'] = 'MASK'; m_['alphaCutoff'] = 0.4; m_['doubleSided'] = True
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(OUT, 'wb').write(d[:8] + struct.pack('<I', 12 + 8 + len(js) + len(rest)) + struct.pack('<I', len(js)) + b'JSON' + js + rest)
print('SHAGGY clips', [a.get('name') for a in J.get('animations', [])])
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; low_spec.fix(OUT); print('SHAGGY low_spec applied')   # glTF default specular mirrors the sky on dry fur (glb_audit 'spec')
except Exception as e: print('SHAGGY low_spec failed', e)
print('SHAGGY_DONE', OUT)
