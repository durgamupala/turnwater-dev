# Dress a scan-first figure in garments from the wear pipeline (era clothes over a modern scan): the scan's own cloth
# faces (class map top/bottom/shoe) are removed, the clean D body (same skeleton, fitted to the scan) goes underneath
# as skin, and each garment (wear make.py <id>_bl.glb, built on that D body) is bound to the scan rig's armature.
#   blender -b -P scan_dress.py -- RIG_bl.glb D_base_bl.glb CLSMAP OUT.glb GARMENT_bl.glb [...]
#   env DRESS_DROP "4,5,6" (classes removed), DRESS_SINK_MM 2 (D body pulled in under the scan skin)
import bpy, sys, os
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; RIG, DB, CLS, OUT = A[:4]; GS = A[4:]
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=RIG); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
keep = set(bpy.data.objects)
# 1. drop the scan's cloth faces
im = bpy.data.images.load(CLS); im.colorspace_settings.name = 'Non-Color'; W, H = im.size
cl = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(cl); cl = np.round(cl.reshape(H, W, 4)[..., 0] * 255).astype(int)
me = so.data; n = len(me.loops); uv = np.empty(n * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(n, 2)
ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
fid = np.repeat(np.arange(len(ls)), lt); c = np.zeros((len(ls), 2)); np.add.at(c, fid, uv); c /= lt[:, None]
k = cl[np.clip((c[:, 1] % 1 * H).astype(int), 0, H - 1), np.clip((c[:, 0] % 1 * W).astype(int), 0, W - 1)]
drop = np.isin(k, [int(x) for x in E('DRESS_DROP', '4,5,6').split(',')])
# also: scan upper-arm faces (sleeve-edge shards; the D arm + garment sleeve take over there) and hair that rides the
# shoulders/chest instead of the head (it read as a beard / dark flap under the chin)
def vw(names):
  gi = {g.index for g in so.vertex_groups if g.name in names}; w = np.zeros(len(me.vertices))
  for v in me.vertices: w[v.index] = sum(g.weight for g in v.groups if g.group in gi)
  return w
vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi)
def fw(w): a = np.zeros(len(ls)); np.add.at(a, fid, w[vi]); return a / lt
ua = fw(vw({'upperarm_l', 'upperarm_r', 'upperarm_twist_01_l', 'upperarm_twist_01_r'})); hd = fw(vw({'Head'}))
LONG = E('DRESS_LONG', '0') == '1'   # long sleeves: forearm scan skin under the sleeve goes too (hands stay)
if LONG:
  la = fw(vw({'lowerarm_l', 'lowerarm_r', 'lowerarm_twist_01_l', 'lowerarm_twist_01_r'})); ha = fw(vw({n_ for n_ in (g.name for g in so.vertex_groups) if 'hand' in n_ or any(f in n_ for f in ('thumb', 'index', 'middle', 'ring', 'pinky'))}))
  UA = ((ua + la) > 0.5) & (ha < float(E('DRESS_HAND_KEEP_W', '0.3')))
else:
  UA = (ua > float(E('DRESS_UPPERARM_W', '0.5'))) & ~np.isin(k, [8])
drop |= (k == 3) & (hd < float(E('DRESS_HAIR_HEAD_W', '0.5')))
# her modern patterned head scarf: bright/saturated head faces near the top of the head -> plain leather band material
BAND = np.zeros(len(ls), bool); BM = E('DRESS_BANDMASK', '')
if BM:
  bi = bpy.data.images.load(BM); bi.colorspace_settings.name = 'Non-Color'; bw_, bh_ = bi.size
  bp = np.empty(bw_ * bh_ * 4, np.float32); bi.pixels.foreach_get(bp); bp = bp.reshape(bh_, bw_, 4)[..., 0] > 0.5
  # vote over each face's loop UVs (pattern is finer than a face)
  lb = bp[np.clip((uv[:, 1] % 1 * bh_).astype(int), 0, bh_ - 1), np.clip((uv[:, 0] % 1 * bw_).astype(int), 0, bw_ - 1)]
  bv_ = np.zeros(len(ls)); np.add.at(bv_, fid, lb); bv_ /= lt
  co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
  cz = np.zeros(len(ls)); np.add.at(cz, fid, co[vi, 2]); cz /= lt
  top = cz.max(); SKN = (k != 2) | (cz > top - float(E('DRESS_BAND_SKIN_CM', '9')) / 100)   # an orange scarf patch can class as skin; no forehead up there
  BAND = (hd > 0.5) & (cz > top - float(E('DRESS_BAND_CM', '20')) / 100) & (bv_ > 0.5) & SKN
  # close small gaps over face adjacency (dark navy stripes of the pattern fail the bright test)
  import bmesh as _b0; b0 = _b0.new(); b0.from_mesh(me); b0.faces.ensure_lookup_table()
  # the scan is split along UV seams (unwelded): neighbours by shared POSITION, not by mesh edges
  key = np.round(co / 2e-4).astype(np.int64); _, vid = np.unique(key, axis=0, return_inverse=True); vid = vid.ravel()
  from collections import defaultdict
  e2f = defaultdict(list)
  for f in b0.faces:
    q = [int(vid[v.index]) for v in f.verts]
    for a_, b_ in zip(q, q[1:] + q[:1]): e2f[(min(a_, b_), max(a_, b_))].append(f.index)
  nb = [[] for _ in b0.faces]
  for fs in e2f.values():
    for a_ in fs:
      nb[a_].extend(b_ for b_ in fs if b_ != a_)
  b0.free()
  cand = (hd > 0.5) & (cz > top - float(E('DRESS_BAND_CM', '20')) / 100) & SKN
  for _ in range(int(E('DRESS_BAND_CLOSE', '6'))):
    BAND = BAND | (cand & np.array([sum(BAND[j] for j in nb[i]) >= 2 for i in range(len(nb))]))
  # keep big pieces only: eye whites, teeth and hair glints passed the bright test as small islands
  lab = -np.ones(len(nb), int); sizes = []
  for s0 in np.nonzero(BAND)[0]:
    if lab[s0] >= 0: continue
    st = [s0]; lab[s0] = len(sizes); cnt = 0
    while st:
      i = st.pop(); cnt += 1
      for j in nb[i]:
        if BAND[j] and lab[j] < 0: lab[j] = len(sizes); st.append(j)
    sizes.append(cnt)
  sizes = np.array(sizes); big = sizes >= int(E('DRESS_BAND_MIN', '150'))
  BAND = BAND & (lab >= 0) & big[np.maximum(lab, 0)]
  for _ in range(int(E('DRESS_BAND_GROW', '3'))):   # swallow the knot centre's pattern + ragged rims
    BAND = BAND | (cand & np.array([any(BAND[j] for j in nb[i]) for i in range(len(nb))]))
  print('DRESS band faces', int(BAND.sum()), 'pieces kept', int(big.sum()), 'of', len(sizes))
# the scan's sneakers (soles were classed 'other' and showed as grey shards under the moccasins): every foot-led face goes
ft = fw(vw({g.name for g in so.vertex_groups if g.name.startswith(('foot_', 'ball_'))}))
drop |= ft > float(E('DRESS_FOOT_W', '0.5'))
if BAND.any():
  bmat = bpy.data.materials.new('band_leather'); bmat.use_nodes = True; pb = bmat.node_tree.nodes['Principled BSDF']
  pb.inputs['Base Color'].default_value = (*[(float(x) / 255) ** 2.2 for x in E('DRESS_BAND_RGB', '92,62,40').split(',')], 1); pb.inputs['Roughness'].default_value = 0.6
  me.materials.append(bmat); mi = len(me.materials) - 1; mis = np.empty(len(ls), np.int32); me.polygons.foreach_get('material_index', mis)
  mis[BAND & ~drop] = mi; me.polygons.foreach_set('material_index', mis); me.update()
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(drop)[0]], context='FACES'); bm.to_mesh(me); bm.free()
UA_left = UA[~drop]
print('DRESS scan cloth faces dropped', int(drop.sum()), 'of', len(drop))
# the scan rig's backing patches stood in for unseen cloth: the full D body replaces them
for o in list(bpy.data.objects):
  if o.type == 'MESH' and 'back' in o.name and E('DRESS_KEEP_BACK', '0') != '1': bpy.data.objects.remove(o)
  elif o.type == 'MESH' and 'back' in o.name:   # keep only the neck/jaw backing; elsewhere the D body is under (lavender armpit patch)
    gk = {g.index for g in o.vertex_groups if g.name in ('neck_01', 'Head')}
    dv = [v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in gk) < float(E('DRESS_BACK_NECK_W', '0.3'))]
    import bmesh as _bb; bk = _bb.new(); bk.from_mesh(o.data); bk.verts.ensure_lookup_table()
    _bb.ops.delete(bk, geom=[bk.verts[i] for i in dv], context='VERTS'); bk.to_mesh(o.data); bk.free(); print('DRESS backing kept', len(o.data.vertices))


def bind(objs):
  for o in objs:
    if o.type == 'ARMATURE': continue
    if o.type != 'MESH': continue
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    mods = [m for m in o.modifiers if m.type == 'ARMATURE']
    if not mods: mods = [o.modifiers.new('arm', 'ARMATURE')]
    for m in mods: m.object = arm
  for o in objs:
    if o.type == 'ARMATURE': bpy.data.objects.remove(o)


# 2. D body underneath (sunk a little so the scan skin wins where both exist)
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=DB); new = [o for o in bpy.data.objects if o not in before]
for o in new:
  if o.type == 'MESH':
    o.name = 'dress_body'; sk = float(E('DRESS_SINK_MM', '2')) / 1000
    for v in o.data.vertices: v.co -= v.normal * sk
    # the scan keeps its own head and neck: drop the D head (it showed as a second head behind the scan's)
    HT = ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')   # DRESS_DROP_HANDS: the scan's real hands stay; the D hand showed beside them once fingers were re-posed
    gi = {g.index for g in o.vertex_groups if g.name in E('DRESS_DROP_BONES', 'Head,neck_01').split(',') or (E('DRESS_DROP_HANDS', '1') == '1' and any(t in g.name for t in HT))}
    hv = [v.index for v in o.data.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.3]
    bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in hv], context='VERTS'); bm.to_mesh(o.data); bm.free(); print('DRESS D head verts dropped', len(hv))
bind(new)
# 3. garments
for g in GS:
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in bpy.data.objects if o not in before]
  body = [o for o in new if o.type == 'MESH' and not o.get('tw') and ('body' in o.name.lower() or o.name.lower().endswith('_base'))]
  for o in body: new.remove(o); bpy.data.objects.remove(o)
  # stray scene helpers in make.py outputs (Cube, Icosphere, Camera, Light) and parts left out via DRESS_SKIP_PARTS
  SKIP = [x for x in E('DRESS_SKIP_PARTS', '').split(',') if x]
  for o in list(new):
    if o.type in ('CAMERA', 'LIGHT') or (o.type == 'MESH' and (o.name.split('.')[0] in ('Cube', 'Icosphere') or any(o.name.startswith(k) for k in SKIP))):
      new.remove(o); bpy.data.objects.remove(o)
  names = [o.name for o in new if o.type == 'MESH']; bind(new)
  # suede reads as knitted felt on a whole garment: smooth brown leather scan instead (same Poly Haven set layout)
  LD = E('DRESS_LEATHER_DIR', '')
  if LD:
    import glob
    for nm_ in names:
      o = bpy.data.objects.get(nm_)
      if o is None: continue
      for m in o.data.materials:
        for nd in (m.node_tree.nodes if m and m.node_tree else []):
          if nd.type == 'TEX_IMAGE' and nd.image and 'suede' in nd.image.name:
            bn = nd.image.name.split('.0')[0] if '.0' in nd.image.name[-4:] else nd.image.name; suf = '_g' if bn.endswith('_g') else bn.rsplit('_', 1)[-1]
            cand = sorted(glob.glob(os.path.join(LD, 'brown_leather*_g.png'))) if suf == '_g' else glob.glob(os.path.join(LD, 'brown_leather_%s.jpg' % suf))
            if cand: cs = nd.image.colorspace_settings.name; nd.image = bpy.data.images.load(cand[0]); nd.image.colorspace_settings.name = cs; print('DRESS garment', os.path.basename(g), names)
# layer order: an under-garment that pokes through the outer one (leggings seat through the tunic back = speckle)
# loses every face the outer one covers (within DRESS_UNDER_CM along its normal, either side). DRESS_UNDER="under_prefix:outer_prefix,..."
from mathutils.bvhtree import BVHTree as _BT
for pr in [x for x in E('DRESS_UNDER', 'hide_leggings:hide_coat').split(',') if x]:
  ua_, ob_ = pr.split(':'); U = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(ua_)]   # incl. its _sewn trims
  Os = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(ob_) and not o.name.endswith('_sewn')]
  if not U or not Os: continue
  import bmesh as _b1; ob = _b1.new()
  for o in Os:
    t = o.data.copy(); t.transform(o.matrix_world); ob.from_mesh(t); bpy.data.meshes.remove(t)
  ob.normal_update(); bt = _BT.FromBMesh(ob); R_ = float(E('DRESS_UNDER_CM', '6')) / 100; moved = 0
  # the part of the under-garment the outer one covers is never seen: delete it (no layer can poke through then)
  for o in U:
    mw = o.matrix_world; nm3 = mw.to_3x3().inverted().transposed()
    bm1 = _b1.new(); bm1.from_mesh(o.data); bm1.faces.ensure_lookup_table(); bm1.normal_update(); dead = []
    for f in bm1.faces:
      c_ = mw @ f.calc_center_median(); n_ = (nm3 @ f.normal).normalized()
      if bt.ray_cast(c_, n_, R_)[0] is not None or bt.ray_cast(c_, -n_, R_)[0] is not None: dead.append(f)
    ds = set(f.index for f in dead)   # optional erosion: 3 rings put leggings back where they poked through the skirt when posed (off)
    for _ in range(int(E('DRESS_UNDER_ERODE', '0'))):
      ds -= {f.index for f in dead if f.index in ds and any(f2.index not in ds for e_ in f.edges for f2 in e_.link_faces)}
    dead = [f for f in dead if f.index in ds]
    _b1.ops.delete(bm1, geom=dead, context='FACES'); bm1.to_mesh(o.data); bm1.free(); o.data.update(); moved += len(dead)
  ob.free(); print('DRESS under', pr, 'hidden faces cut', moved)
# upper-arm scan faces: drop only those within DRESS_SLEEVE_CM of a garment (sleeve-edge shards); the rest of her
# real upper arm stays (the D arm under it is lighter and showed as a seam)
from mathutils.bvhtree import BVHTree
import bmesh as _bm
gb = _bm.new()
for o in bpy.data.objects:
  if o.type == 'MESH' and o.name.startswith('hide_'):
    t = o.data.copy(); t.transform(o.matrix_world); gb.from_mesh(t); bpy.data.meshes.remove(t)
if len(gb.verts):
  bv = BVHTree.FromBMesh(gb); mw = so.matrix_world; lim = float(E('DRESS_SLEEVE_CM', '2.5')) / 100
  me = so.data; ls2 = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_start', ls2)
  def _cov(c):
    r = bv.find_nearest(c)
    if r[0] is None or r[3] > lim: return False
    return (not LONG) or (c - r[0]).dot(r[1]) < 0.004   # long mode: only faces under the sleeve (garment normals face out)
  near = np.ones(len(me.polygons), bool) if E('DRESS_LONG_ALL', '0') == '1' else np.array([_cov(mw @ p.center) for p in me.polygons])   # LONG_ALL: sleeve reaches the hand, every scan arm face under it goes (shreds at the cuff)
  print('DRESS near-garment scan faces', int(near.sum()))
  bm = _bm.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
  ua_keep = UA_left
  _bm.ops.delete(bm, geom=[bm.faces[i] for i in np.nonzero(near & ua_keep)[0]], context='FACES'); bm.to_mesh(me); bm.free()
gb.free()
# garment look: wear materials carry a full sheen (felt/knit read on a whole garment) and grey weathering; leather
# wants little sheen and a warm tint over the weathered colour
SH = float(E('DRESS_SHEEN', '0.12')); TI = [float(x) for x in E('DRESS_TINT', '1.25,1.0,0.78').split(',')]
for m in bpy.data.materials:
  if not m.name.startswith('wear_') or not m.node_tree: continue
  nt = m.node_tree; bs = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
  if bs is None: continue
  bs.inputs['Sheen Weight'].default_value = min(bs.inputs['Sheen Weight'].default_value, SH)
  bc = bs.inputs['Base Color']
  PL = E('DRESS_PLAIN', '')   # "r,g,b" sRGB 0-255: plain leather colour x weathering vertex colour, soft grain only
  if PL and not ('buckskin' in m.name or 'hide' in m.name):   # thongs, sinew stitches, ties: dark leather, not white
    for l in list(bc.links): nt.links.remove(l)
    cc = E('DRESS_SINEW_RGB', '150,122,88') if ('sinew' in m.name or 'stitch' in m.name) else E('DRESS_THONG_RGB', '70,48,32')   # sinew seams read lighter
    bc.default_value = (*[(float(x) / 255) ** 2.2 for x in cc.split(',')], 1)
    rl = bs.inputs['Roughness']   # its scan roughness/AO maps showed as pale chips on a flat-colour belt
    for l in list(rl.links): nt.links.remove(l)
    rl.default_value = 0.6; continue
  if PL and ('buckskin' in m.name or 'hide' in m.name):
    rgb = [(float(x) / 255) ** 2.2 for x in PL.split(',')]
    if 'hide' in m.name: rgb = [x * float(E('DRESS_HIDE_DARK', '0.62')) for x in rgb]
    if 'hide' in m.name and E('DRESS_HIDE_RGB', ''): rgb = [(float(x) / 255) ** 2.2 for x in E('DRESS_HIDE_RGB', '').split(',')]   # own colour for leggings/belt   # leggings a smoked shade darker than the coat
    # glTF keeps only Principled factor + one image: tint the garment's own colour image (grain kept), link it straight
    # to Base Color. A Mix/VertexColor graph does not survive export (rendered white).
    def _img(sock, d=0):
      for l in sock.links:
        n = l.from_node
        if n.type == 'TEX_IMAGE' and n.image: return n
        if d < 6:
          for i in n.inputs:
            r = _img(i, d + 1)
            if r: return r
      return None
    tn = _img(bc)
    for l in list(bc.links): nt.links.remove(l)
    if tn is not None:
      im = tn.image; w, h = im.size; px = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(-1, 4)
      g = px[:, :3].mean(1); g = g / max(float(np.median(g)), 1e-4)
      g = 1 + (g - 1) * float(E('DRESS_GRAIN', '0.6'))   # soft grain around the plain colour
      MO = float(E('DRESS_MOTTLE', '0.18'))   # low-frequency smoke/wear mottle in texture space (vertex weathering does not export)
      if MO > 0:
        from scipy.ndimage import gaussian_filter
        rs = np.random.default_rng(7); nz = sum(gaussian_filter(rs.standard_normal((h, w)), s_, mode='wrap') * a_ for s_, a_ in ((w / 40, 1.0), (w / 120, 0.5)))
        nz = nz / (nz.std() + 1e-9); g = g * (1 + MO * np.tanh(nz.ravel()))
      ni = bpy.data.images.new(m.name + '_plain', w, h); ni.colorspace_settings.name = 'sRGB'
      out = np.ones_like(px); out[:, :3] = np.clip(np.array(rgb)[None] * g[:, None], 0, 1) ** (1 / 2.2)
      ni.pixels.foreach_set(out.ravel()); ni.pack(); tn.image = ni; nt.links.new(tn.outputs['Color'], bc)
    else:
      bc.default_value = (*rgb, 1)
    rl = bs.inputs['Roughness']
    for l in list(rl.links): nt.links.remove(l)
    rl.default_value = 0.62
    for nd in nt.nodes:
      if nd.type == 'NORMAL_MAP': nd.inputs['Strength'].default_value = float(E('DRESS_NMAP', '0.3'))
    continue
  if bc.is_linked:
    src = bc.links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (TI[0], TI[1], TI[2], 1); nt.links.new(mx.outputs[2], bc)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('DRESS_DONE', OUT); os._exit(0)
