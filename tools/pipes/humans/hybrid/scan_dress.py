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
  WT = E('DRESS_WRIST_T', '')   # geometric wrist ring: scan arm faces below t on the forearm bone go (weights gave a saw-tooth border that showed as shreds at the cuff)
  if WT:
    fc = np.zeros((len(ls), 3)); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(so.matrix_world); co = co @ M[:3, :3].T + M[:3, 3]; np.add.at(fc, fid, co[vi]); fc /= lt[:, None]
    AM = np.array(arm.matrix_world); best = np.full(len(ls), 9.0); tt = np.full(len(ls), 9.0)
    for b_ in ('lowerarm_l', 'lowerarm_r'):
      bb = arm.data.bones[b_]; h_ = AM[:3, :3] @ np.array(bb.head_local) + AM[:3, 3]; t_ = AM[:3, :3] @ np.array(bb.tail_local) + AM[:3, 3]
      d_ = t_ - h_; t = ((fc - h_) @ d_) / (d_ @ d_); q = h_ + np.clip(t, 0, 1.3)[:, None] * d_; dist = np.linalg.norm(fc - q, axis=1)
      sel = dist < best; best[sel] = dist[sel]; tt[sel] = t[sel]
    UA = ((ua + la + ha) > 0.5) & np.where(best < 0.08, tt < float(WT), ha < float(E('DRESS_HAND_KEEP_W', '0.3')))
    print('DRESS wrist ring t <', WT, 'faces', int(UA.sum()))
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
# SNUG CUFF (20 Dec v7 review: shreds at the wrist were the loose cuff's pinched fold + the dark open gap inside the
# sleeve, not skin): near the sleeve end the tunic is moved radially (about the forearm bone) so its inner face sits
# DRESS_CUFF_MM over the scan wrist, blended in from t DRESS_CUFF_T0 on the bone; both solidify shells move together
# (one shift per (t, angle) bin, from the bin's innermost point), then a light smooth irons the fold out.
CS = E('DRESS_CUFF_MM', '')
if CS:
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  _t = so.data.copy(); _t.transform(so.matrix_world); _sb = bmesh.new(); _sb.from_mesh(_t); bpy.data.meshes.remove(_t); sbv = _BV.FromBMesh(_sb)
  gap = float(CS) / 1000; t0 = float(E('DRESS_CUFF_T0', '0.75')); AM = arm.matrix_world
  for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith('hide_coat_ama_long') or 'sewn' in o.name: continue
    M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    newP = P.copy(); moved = np.zeros(len(P), bool)
    for b_ in ('lowerarm_l', 'lowerarm_r'):
      bb = arm.data.bones[b_]; h = np.array(AM @ bb.head_local); tl = np.array(AM @ bb.tail_local); d = tl - h; L = np.linalg.norm(d); ax = d / L
      t = (P - h) @ ax / L; ax_pt = h + np.outer(t * L, ax); rv = P - ax_pt; r = np.linalg.norm(rv, axis=1)
      sel = (t > t0) & (t < 1.15) & (r < 0.08)
      if not sel.any(): continue
      u = np.cross(ax, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(ax, u)
      ang = np.arctan2(rv @ w, rv @ u); bt = np.floor((t - t0) / 0.025).astype(int); ba = np.floor((ang + np.pi) / (2 * np.pi) * 32).astype(int) % 32
      idx = np.nonzero(sel)[0]; key = bt[idx] * 64 + ba[idx]
      for k_ in np.unique(key):
        ii = idx[key == k_]; rin = r[ii].min(); a_ = float(np.mean(ang[ii])); tm = float(np.mean(t[ii]))
        dirv = np.cos(a_) * u + np.sin(a_) * w; org = h + ax * (tm * L)
        hit = sbv.ray_cast(_V(org.tolist()), _V(dirv.tolist()), 0.1)
        if hit[0] is None: continue
        Rs = (hit[0] - _V(org.tolist())).length; s_ = min(1.0, (tm - t0) / max(1e-3, 1.0 - t0)); s_ = s_ * s_ * (3 - 2 * s_)
        shift = s_ * (Rs + gap - rin)
        newP[ii] = P[ii] + (rv[ii] / np.maximum(r[ii], 1e-6)[:, None]) * shift; moved[ii] = True
    if moved.any():
      bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.verts.ensure_lookup_table(); Mi = np.linalg.inv(M)
      loc = newP @ Mi[:3, :3].T + Mi[:3, 3]
      for i in np.nonzero(moved)[0]: bm_.verts[i].co = loc[i].tolist()
      for _ in range(int(E('DRESS_CUFF_SMOOTH', '3'))):
        bmesh.ops.smooth_vert(bm_, verts=[bm_.verts[i] for i in np.nonzero(moved)[0]], factor=0.4, use_axis_x=True, use_axis_y=True, use_axis_z=True)
      bm_.to_mesh(o.data); bm_.free(); o.data.update(); print('DRESS cuff snug', o.name, int(moved.sum()), 'verts', flush=True)
  _sb.free()
# CUFF BAND (20 Dec v7 review, after the radial snug tore the solidified sleeve): the sleeve is cut back at forearm
# t DRESS_BAND_T0 (its pinched gathered rim goes) and a clean hide band is built in its place: a tube from just inside
# the sleeve end (radius = sleeve inner radius - 1 mm, measured by ray) narrowing to DRESS_BAND_GAP_MM over the scan
# wrist at t DRESS_BAND_T1. Weights from the nearest scan vertices, so it rides the wrist like the skin.
BT0 = E('DRESS_BAND_T0', '')
if BT0:
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  from scipy.spatial import cKDTree as _KD
  BT0 = float(BT0); BT1 = float(E('DRESS_BAND_T1', '1.0')); BG = float(E('DRESS_BAND_GAP_MM', '3')) / 1000; BOV = float(E('DRESS_BAND_OVER', '0.07'))
  _t = so.data.copy(); _t.transform(so.matrix_world); _sb = bmesh.new(); _sb.from_mesh(_t); bpy.data.meshes.remove(_t); sbv = _BV.FromBMesh(_sb); _sb.free()
  SV = np.array([so.matrix_world @ v.co for v in so.data.vertices]); skd = _KD(SV); AM = arm.matrix_world
  _do = next((o for o in bpy.data.objects if o.name == 'dress_body'), None); dbv = None
  if _do is not None:
    _t = _do.data.copy(); _t.transform(_do.matrix_world); _db = bmesh.new(); _db.from_mesh(_t); bpy.data.meshes.remove(_t); dbv = _BV.FromBMesh(_db); _db.free()
  coat = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_coat_ama_long') and 'sewn' not in o.name)
  M = np.array(coat.matrix_world); co = np.empty(len(coat.data.vertices) * 3); coat.data.vertices.foreach_get('co', co); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
  dv = np.zeros(len(P), bool); segs = []
  for b_ in ('lowerarm_l', 'lowerarm_r'):
    bb = arm.data.bones[b_]; h = np.array(AM @ bb.head_local); tl = np.array(AM @ bb.tail_local); d = tl - h; L = np.linalg.norm(d); ax = d / L
    t = (P - h) @ ax / L; r = np.linalg.norm(P - (h + np.outer(t * L, ax)), axis=1)
    dv |= (t > BT0) & (r < 0.09); segs.append((b_, h, ax, L))
  # clamp, not delete: sleeve points past t0 slide back along the bone onto the t0 plane (a deleted face border was a
  # saw-tooth line over the band); the squashed faces lie flat in the plane, the edge is one clean ring
  NP = P.copy()
  for b_, h, ax, L in segs:
    t = (P - h) @ ax / L; r = np.linalg.norm(P - (h + np.outer(t * L, ax)), axis=1); m_ = (t > BT0) & (r < 0.09)
    NP[m_] = P[m_] - np.outer((t[m_] - BT0) * L, ax)
    # v8r: a clamped fold stood out past the band top as a dark chip; the squashed verts lie in the t0 plane, so
    # cap their radius at the sleeve's own radius just above the plane
    ring = (t > BT0 - 0.04) & (t <= BT0) & (r < 0.09)
    if ring.any():
      rc = float(np.percentile(r[ring], 60)); ov = m_ & (r > rc)
      c_ = h + np.outer(BT0 * L * np.ones(ov.sum()), ax); NP[ov] = c_ + (NP[ov] - c_) * (rc / r[ov])[:, None]
  Mi = np.linalg.inv(M); loc = NP @ Mi[:3, :3].T + Mi[:3, 3]; coat.data.vertices.foreach_set('co', loc.ravel()); coat.data.update()
  # sleeve BVH (after the cut) to measure its inner radius
  _t = coat.data.copy(); _t.transform(coat.matrix_world); _cb = bmesh.new(); _cb.from_mesh(_t); bpy.data.meshes.remove(_t); cbv = _BV.FromBMesh(_cb); _cb.free()
  NA = int(E('DRESS_BAND_NA', '96')); RW = int(E('DRESS_BAND_RW', '16')); Vs = []; Fs = []; WT = []; SHR = []; BGR = []
  for b_, h, ax, L in segs:
    u = np.cross(ax, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(ax, u); base = len(Vs)
    ts = np.linspace(BT0 - BOV, BT1, RW)
    RS = np.zeros((RW, NA)); RC = np.zeros((RW, NA)); DV = []
    for k in range(NA):
      a = 2 * np.pi * k / NA; DV.append(np.cos(a) * u + np.sin(a) * w)
    for j, tt in enumerate(ts):
      org = h + ax * tt * L
      for k in range(NA):
        dirv = DV[k]; hs = sbv.ray_cast(_V(org.tolist()), _V(dirv.tolist()), 0.12)
        if hs[0] is None and dbv is not None: hs = dbv.ray_cast(_V(org.tolist()), _V(dirv.tolist()), 0.12)   # scan wrist cut away (clasped hands): the D wrist
        RS[j, k] = (hs[0] - _V(org.tolist())).length if hs[0] is not None else np.nan
        hc = cbv.ray_cast(_V((org + dirv * ((RS[j, k] if RS[j, k] == RS[j, k] else 0.03) + 0.0005)).tolist()), _V(dirv.tolist()), 0.06)
        RC[j, k] = (hc[0] - _V(org.tolist())).length - 0.001 if hc[0] is not None else np.nan
    # rays that missed or caught a stray scan flap made spikes (v7v): fill misses from the ring, median + smooth
    from scipy.ndimage import median_filter as _mf, uniform_filter1d as _u1
    for A_ in (RS, RC):
      for j in range(RW):
        r_ = A_[j]; ok = r_ == r_
        if not ok.any(): r_[:] = np.nanmedian(A_) if np.isfinite(A_).any() else 0.03; continue
        r_[~ok] = np.median(r_[ok])
      A_[:] = _u1(_mf(A_, size=(1, 9), mode='wrap'), 5, axis=1, mode='wrap'); A_[:] = _u1(A_, 3, axis=0, mode='nearest')
    RC = np.minimum(RC, RS + BG + 0.015)
    SHR.append((h, ax, L, ts, np.median(RS, axis=1)))
    RB = np.zeros((RW, NA))
    for j, tt in enumerate(ts):
      org = h + ax * tt * L; s_ = (tt - (BT0 - BOV)) / max(1e-6, BT1 - (BT0 - BOV)); ss = s_ * s_ * (3 - 2 * s_)
      for k in range(NA):
        R_ = max(RS[j, k] + BG, (1 - ss) * (RC[j, k] + float(E('DRESS_BAND_OVER_MM', '5')) / 1000) + ss * (RS[j, k] + BG)); Vs.append(org + DV[k] * R_)   # top ring OVER the sleeve end (inside it, the clamped edge showed as torn flaps)
        RB[j, k] = R_
    BGR.append((h, ax, L, u, w, ts, RB.copy()))
    for j in range(RW - 1):
      for k in range(NA):
        k2 = (k + 1) % NA; Fs.append((base + j * NA + k, base + j * NA + k2, base + (j + 1) * NA + k2, base + (j + 1) * NA + k))
  # WRIST SHARDS (v8p review: dark blades + pale chips stuck out under/below the band): scan faces in the band zone
  # (and DRESS_SHARD_T past its end) standing more than DRESS_SHARD_MM off the wrist skin ring go; under the band
  # they are hidden anyway, below it they read as torn cloth on the skin. Hand-led faces past the band end are kept.
  SHM = float(E('DRESS_SHARD_MM', '0')) / 1000
  if SHM > 0:
    SM = np.array(so.matrix_world); sco = np.empty(len(so.data.vertices) * 3); so.data.vertices.foreach_get('co', sco); sco = sco.reshape(-1, 3) @ SM[:3, :3].T + SM[:3, 3]
    hgi = [g.index for g in so.vertex_groups if any(x in g.name for x in ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))]
    hw_ = np.zeros(len(sco))
    for v in so.data.vertices:
      for g in v.groups:
        if g.group in hgi: hw_[v.index] += g.weight
    out = np.zeros(len(sco), bool); ST = float(E('DRESS_SHARD_T', '0.04'))
    for h, ax, L, ts_, rm in SHR:
      t = (sco - h) @ ax / L; r = np.linalg.norm(sco - (h + np.outer(t * L, ax)), axis=1)
      z = (t > ts_[0]) & (t < BT1 + ST) & (r < 0.09)
      out |= z & (r > np.interp(t, ts_, rm) + SHM) & ((t < BT1) | (hw_ < 0.5))
      # v8q: the few coarse scan wrist faces under the band stretched into dark blades when the wrist bent: every
      # scan vertex under the band (t < BT1 - DRESS_SHARD_UNDER) goes; the band hides the gap
      out |= (t > ts_[0]) & (t < BT1 - float(E('DRESS_SHARD_UNDER', '9'))) & (r < 0.09)
    _b = bmesh.new(); _b.from_mesh(so.data); _b.verts.ensure_lookup_table()
    _b.faces.ensure_lookup_table(); dfs = [f for f in _b.faces if any(out[v.index] for v in f.verts)]
    _gone = np.zeros(len(_b.faces), bool); _gone[[f.index for f in dfs]] = True
    if 'UA_left' in globals() and len(UA_left) == len(_gone): UA_left = UA_left[~_gone]   # per-face mask used later
    bmesh.ops.delete(_b, geom=dfs, context='FACES'); _b.to_mesh(so.data); _b.free(); so.data.update()
    SV = np.array([so.matrix_world @ v.co for v in so.data.vertices]); skd = _KD(SV)   # indices shifted
    print('DRESS wrist shards: scan faces cut', len(dfs), flush=True)
  # v8s: a sleeve fold under the band top stood out through it as a dark chip: coat verts in the band zone are held
  # 1.5 mm inside the band
  co = np.empty(len(coat.data.vertices) * 3); coat.data.vertices.foreach_get('co', co); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; NP = P.copy(); nin = 0
  for h, ax, L, u, w, ts_, RB in BGR:
    t = (P - h) @ ax / L; c_ = h + np.outer(t * L, ax); rv = P - c_; r = np.linalg.norm(rv, axis=1)
    z = (t >= ts_[0]) & (t <= ts_[-1]) & (r < 0.09) & (r > 1e-5)
    ang = (np.arctan2(rv @ w, rv @ u) % (2 * np.pi)) / (2 * np.pi) * NA; k0 = np.floor(ang).astype(int) % NA; fk = ang - np.floor(ang)
    jf = np.clip((t - ts_[0]) / (ts_[-1] - ts_[0]) * (len(ts_) - 1), 0, len(ts_) - 1.001); j0 = np.floor(jf).astype(int); fj = jf - j0
    rb = (RB[j0, k0] * (1 - fk) + RB[j0, (k0 + 1) % NA] * fk) * (1 - fj) + (RB[j0 + 1, k0] * (1 - fk) + RB[j0 + 1, (k0 + 1) % NA] * fk) * fj
    o_ = z & (r > rb - 0.0015); nin += int(o_.sum())
    NP[o_] = c_[o_] + rv[o_] * ((rb[o_] - 0.0015) / r[o_])[:, None]
  loc = NP @ Mi[:3, :3].T + Mi[:3, 3]; coat.data.vertices.foreach_set('co', loc.ravel()); coat.data.update(); print('DRESS sleeve held inside band', nin, flush=True)
  bme = bpy.data.meshes.new('hide_coat_ama_long_cuffband'); bme.from_pydata([tuple(v) for v in Vs], [], Fs); bme.update()
  uvl = bme.uv_layers.new(name='UVMap')
  for p_ in bme.polygons:
    for li, vi in zip(p_.loop_indices, p_.vertices): uvl.data[li].uv = ((vi % NA) / NA * 0.9 + 0.05, ((vi // NA) % RW) / RW * 0.3 + 0.3)
  for p_ in bme.polygons: p_.use_smooth = True   # flat faces read as faceted paper cards (v7s review)
  cb = bpy.data.objects.new('hide_coat_ama_long_cuffband', bme); bpy.context.scene.collection.objects.link(cb); bme.materials.append(coat.data.materials[0])
  # weights: average of the 6 nearest scan vertices
  # DRESS_BAND_WSRC=dress_body: take weights from the D body (a scan whose arms were classed as cloth has no wrist
  # verts left; nearest scan verts were then torso verts and the band floated off the posed wrist - Jade j1)
  wso, wkd = so, skd
  if E('DRESS_BAND_WSRC', '') == 'dress_body' and _do is not None:
    wso = _do; wkd = _KD(np.array([_do.matrix_world @ v.co for v in _do.data.vertices]))
  gn = {g.index: g.name for g in wso.vertex_groups}; _, nn = wkd.query(np.array(Vs), k=6); acc = {}
  for vi, row in enumerate(nn):
    wd = {}
    for si in row:
      for g in wso.data.vertices[int(si)].groups: wd[gn[g.group]] = wd.get(gn[g.group], 0) + g.weight / 6
    HT_ = ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky')   # band ends at the hand head: hand weights twisted/folded it
    hw = sum(v_ for n_, v_ in wd.items() if any(t in n_ for t in HT_)); tot = sum(wd.values())
    if 0 < hw < tot: wd = {n_: v_ * tot / (tot - hw) for n_, v_ in wd.items() if not any(t in n_ for t in HT_)}
    for name, wv in wd.items():
      if wv > 0.01: acc.setdefault(name, []).append((vi, wv))
  for name, lst in acc.items():
    vg = cb.vertex_groups.new(name=name)
    for vi, wv in lst: vg.add([vi], wv, 'REPLACE')
  sd = cb.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = 0.002; sd.offset = 1.0; sd.use_rim = True
  bpy.context.view_layer.objects.active = cb; bpy.ops.object.modifier_apply(modifier='sd')
  for m_ in coat.modifiers:
    if m_.type == 'ARMATURE': cb.modifiers.new('arm', 'ARMATURE').object = m_.object
  _mw = cb.matrix_world.copy(); cb.parent = arm; cb.matrix_world = _mw; print('DRESS cuff band', len(Vs), 'verts; sleeve verts cut', int(dv.sum()), flush=True)
# HANG FRONT (20 Dec v7 review: the tunic read as a bodysuit - bust contour and an under-bust crease): below the bust
# the hide falls from the apex instead of tucking back in. Per 1 cm x column, the front envelope (most forward point
# per 1 cm z row) is held from the top down, receding at most DRESS_HANG_TAPER_MM per cm; every point in that cell
# shifts by the same amount, so both solidify shells move together.
HT = E('DRESS_HANG_TAPER_MM', '')
if HT:
  HT = float(HT) / 1000; zw = float((arm.matrix_world @ arm.data.bones['spine_01'].head_local).z); zn = float((arm.matrix_world @ arm.data.bones['neck_01'].head_local).z)
  cx = float((arm.matrix_world @ arm.data.bones['spine_01'].head_local).x)
  for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith('hide_coat_ama_long') or 'sewn' in o.name or 'cuffband' in o.name: continue
    M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    reg = (P[:, 2] > zw - 0.02) & (P[:, 2] < zn - 0.06) & (np.abs(P[:, 0] - cx) < 0.17) & (P[:, 1] < float(np.median(P[:, 1])))
    xb = np.floor((P[:, 0] - cx) / 0.01).astype(int); zb_ = np.floor((zn - P[:, 2]) / 0.01).astype(int); dy = np.zeros(len(P))
    for xv in np.unique(xb[reg]):
      cm = reg & (xb == xv); rows_ = np.unique(zb_[cm]); env = {r_: float(P[cm & (zb_ == r_), 1].min()) for r_ in rows_}
      run = None
      for r_ in sorted(rows_):
        e = env[r_]; run = e if run is None else min(e, run + HT)
        if run < e: dy[cm & (zb_ == r_)] = run - e
    # blend the shift out over the side edges (|x| 0.13 -> 0.17) and keep it smooth row to row
    fx = np.clip((0.17 - np.abs(P[:, 0] - cx)) / 0.04, 0, 1); NP = P.copy(); NP[:, 1] += dy * fx
    Mi = np.linalg.inv(M); loc = NP @ Mi[:3, :3].T + Mi[:3, 3]; o.data.vertices.foreach_set('co', loc.ravel()); o.data.update()
    print('DRESS hang front', o.name, int((dy < -1e-4).sum()), 'pts, max mm', round(float(-dy.min()) * 1000, 1), flush=True)
# TORSO WEIGHTS (20 Dec: the under-bust crease appeared only once posed - arm/clavicle weights on the chest panel
# pulled it in as the arms came down): the front/back torso panel keeps spine weights only, fading in from the sides
TR = E('DRESS_TORSO_RIGID', '')
if TR:
  x0, x1 = [float(v) for v in TR.split(',')]; cx = float((arm.matrix_world @ arm.data.bones['spine_01'].head_local).x)
  zw = float((arm.matrix_world @ arm.data.bones['spine_01'].head_local).z); zn = float((arm.matrix_world @ arm.data.bones['neck_01'].head_local).z)
  for o in bpy.data.objects:
    if o.type != 'MESH' or not o.name.startswith('hide_coat_ama_long') or 'cuff' in o.name: continue
    armg = {g.index for g in o.vertex_groups if 'upperarm' in g.name or 'clavicle' in g.name}; n_ = 0
    for v in o.data.vertices:
      p = o.matrix_world @ v.co; dx = abs(p.x - cx)
      if dx > x1 or p.z > zn - 0.03 or p.z < zw - 0.1: continue
      f = 1.0 if dx < x0 else (x1 - dx) / (x1 - x0); ws = [(g.group, g.weight) for g in v.groups]
      tot = sum(w for _, w in ws); keep = sum(w for gi, w in ws if gi not in armg)
      if tot <= 0 or keep <= 0 or keep >= tot - 1e-6: continue
      for gi, w in ws:
        nw = w * (1 - f) if gi in armg else w * ((1 - f) + f * tot / keep)
        o.vertex_groups[gi].add([v.index], nw, 'REPLACE')
      n_ += 1
    print('DRESS torso rigid', o.name, n_, flush=True)
for o in bpy.data.objects:   # shoes/garment shells: smooth shading (flat triangles showed as facets on the moccasin heels)
  if o.type == 'MESH' and any(o.name.startswith(k) for k in E('DRESS_SMOOTH_PREFIX', '').split(',') if k):
    for p_ in o.data.polygons: p_.use_smooth = True
# SHOE OVER (20 Dec v8l: every ankle strap either floated or sank): the moccasin shaft's top DRESS_SHOE_OVER_CM is
# pushed out radially (about the calf bone) to sit DRESS_SHOE_OVER_MM outside the legging, so the legging always
# goes into the shoe; the legging is not cut (its own end is deep inside).
SO = E('DRESS_SHOE_OVER_MM', '')
if SO:
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  gap = float(SO) / 1000; hcm = float(E('DRESS_SHOE_OVER_CM', '3')) / 100
  sh = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_shoes') and 'tie' not in o.name and 'wrap' not in o.name]
  lg = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_leggings') and 'sewn' not in o.name]
  _cx = float((arm.matrix_world @ arm.data.bones['pelvis'].head_local).x); AM = arm.matrix_world
  for o in sh:
    M = np.array(o.matrix_world); co = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', co); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; NP = P.copy(); n_ = 0
    for b_ in ('calf_l', 'calf_r'):
      bb = arm.data.bones[b_]; h = np.array(AM @ bb.head_local); tl = np.array(AM @ bb.tail_local); ax = (tl - h) / np.linalg.norm(tl - h)
      sg = 1 if tl[0] > _cx else -1; side = (P[:, 0] - _cx) * sg > 0
      if not side.any(): continue
      top = float(P[side, 2].max()); sel = side & (P[:, 2] > top - hcm)
      _b = bmesh.new()
      for g in lg:
        t_ = g.data.copy(); t_.transform(g.matrix_world); _b.from_mesh(t_); bpy.data.meshes.remove(t_)
      bmesh.ops.delete(_b, geom=[v for v in _b.verts if (v.co.x - _cx) * sg < 0], context='VERTS'); bv = _BV.FromBMesh(_b); _b.free()
      # v8p review: a per-vertex push flattened the inner and outer shells onto one radius (saw-tooth rim, dark
      # notches, V pinch lines). Now the push is per angle x height cell (max need in the cell, smoothed) and every
      # vertex in a cell moves by the same amount, so the solidified wall keeps its thickness.
      u_ = np.cross(ax, [0, 1.0, 0]); u_ /= np.linalg.norm(u_); w_ = np.cross(ax, u_); NAB = 48; NZB = max(2, int(hcm * 200) + 1)
      idx = np.nonzero(sel)[0]; need = np.zeros(len(idx)); ab = np.zeros(len(idx), int); zb = np.zeros(len(idx), int); dirs = np.zeros((len(idx), 3)); ff = np.zeros(len(idx))
      for q, i in enumerate(idx):
        p = P[i]; tt = (p - h) @ ax; c = h + ax * tt; rv = p - c; r = np.linalg.norm(rv)
        if r < 1e-4: continue
        d = rv / r; dirs[q] = d; ab[q] = int((np.arctan2(d @ w_, d @ u_) + np.pi) / (2 * np.pi) * NAB) % NAB
        zb[q] = min(NZB - 1, max(0, int((top - p[2]) * 200))); ff[q] = min(1.0, (p[2] - (top - hcm)) / (hcm * 0.25))
        hit = bv.ray_cast(_V((c + d * 0.12).tolist()), _V((-d).tolist()), 0.12)
        if hit[0] is None: continue
        RL = (hit[0] - _V(c.tolist())).length
        if RL > 0.09: continue
        need[q] = max(0.0, RL + gap - r)
      G = np.zeros((NZB, NAB)); np.maximum.at(G, (zb, ab), need)
      from scipy.ndimage import uniform_filter1d as _u1, maximum_filter1d as _x1
      G = _x1(_x1(G, 5, axis=1, mode='wrap'), 3, axis=0, mode='nearest')
      for _ in range(3): G = _u1(_u1(G, 9, axis=1, mode='wrap'), 7, axis=0, mode='nearest')   # wide + soft: a steep push edge folded into V creases (v8t)
      dl = G[zb, ab] * ff
      NP[idx] = P[idx] + dirs * dl[:, None]; n_ += int((dl > 1e-4).sum())
    Mi = np.linalg.inv(M); loc = NP @ Mi[:3, :3].T + Mi[:3, 3]; o.data.vertices.foreach_set('co', loc.ravel()); o.data.update()
    print('DRESS shoe over', o.name, n_, flush=True)
    SSM = int(E('DRESS_SHOE_SMOOTH', '0'))
    if SSM:   # v8z review: X-shaped pinch creases on the heels read as folded paper; relax the upper (not the sole)
      zf = float(P[:, 2].min()) + float(E('DRESS_SHOE_SMOOTH_Z', '0.012'))
      _b = bmesh.new(); _b.from_mesh(o.data); _b.verts.ensure_lookup_table(); Mw = o.matrix_world
      vs_ = [v for v in _b.verts if (Mw @ v.co).z > zf and not v.is_boundary]
      for _ in range(SSM): bmesh.ops.smooth_vert(_b, verts=vs_, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
      _b.to_mesh(o.data); _b.free(); o.data.update(); print('DRESS shoe smooth', len(vs_), flush=True)
# NECK WRAP (21 Dec, band man: the scan throat is torn where the black sweater collar met the jaw and the D neck under it
# shows a jagged seam). A soft hide wrap round the neck, from inside the tunic collar to just under the jaw, over the
# outermost body surface (scan or D) + DRESS_NECKWRAP_GAP_MM, rolled top edge, weights from the D body (it rides the neck).
if E('DRESS_NECKWRAP', '0') == '1':
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  from scipy.spatial import cKDTree as _KD
  from scipy.ndimage import median_filter as _mf, uniform_filter1d as _u1
  AM = arm.matrix_world; bb = arm.data.bones['neck_01']; h = np.array(AM @ bb.head_local); tl = np.array(AM @ arm.data.bones['Head'].head_local)
  d = tl - h; L = np.linalg.norm(d); ax = d / L; u = np.cross(ax, [0, 1.0, 0]); u /= np.linalg.norm(u); w = np.cross(ax, u)
  bms = bmesh.new()
  for o in bpy.data.objects:
    if o.type == 'MESH' and (o.name == 'dress_body' or o.name.endswith('_scan')):   # dress_body has no neck (Head/neck_01 dropped): the scan throat, before its cut, is the neck surface
      t_ = o.data.copy(); t_.transform(o.matrix_world); bms.from_mesh(t_); bpy.data.meshes.remove(t_)
  bv = _BV.FromBMesh(bms); bms.free()
  T0 = float(E('DRESS_NECKWRAP_T0', '-0.25')); T1 = float(E('DRESS_NECKWRAP_T1', '0.8')); NA = 72; RW = 14; G = float(E('DRESS_NECKWRAP_GAP_MM', '3')) / 1000
  # scan throat faces in the wrap zone that are not face/jaw (Head weight under DRESS_NECKWRAP_HEADW) go
  so_ = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); Ms_ = np.array(so_.matrix_world)
  sc_ = np.empty(len(so_.data.vertices) * 3); so_.data.vertices.foreach_get('co', sc_); sc_ = sc_.reshape(-1, 3) @ Ms_[:3, :3].T + Ms_[:3, 3]
  hgi = {g.index for g in so_.vertex_groups if g.name == 'Head'}; hw = np.zeros(len(sc_))
  for v in so_.data.vertices: hw[v.index] = sum(g.weight for g in v.groups if g.group in hgi)
  t_s = (sc_ - h) @ ax / L; r_s = np.linalg.norm(sc_ - (h + np.outer(t_s * L, ax)), axis=1)
  gone = (t_s > T0) & (t_s < float(E('DRESS_NECKWRAP_T1F', '1.05')) + 0.02) & (r_s < float(E('DRESS_NECKWRAP_RMAX', '0.12'))) & (hw < float(E('DRESS_NECKWRAP_HEADW', '0.6')))
  _b = bmesh.new(); _b.from_mesh(so_.data); _b.verts.ensure_lookup_table()
  _b.faces.ensure_lookup_table(); dfs = [f for f in _b.faces if all(gone[v.index] for v in f.verts)]
  _gone = np.zeros(len(_b.faces), bool); _gone[[f.index for f in dfs]] = True
  if 'UA_left' in globals() and len(UA_left) == len(_gone): UA_left = UA_left[~_gone]
  bmesh.ops.delete(_b, geom=dfs, context='FACES'); _b.to_mesh(so_.data); _b.free(); so_.data.update()
  print('DRESS neck wrap: scan throat faces cut', len(dfs), flush=True)
  for bo_ in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_back')]:   # the rig's ragged neck backing flaps stood out through the wrap
    Mb = np.array(bo_.matrix_world); bc_ = np.empty(len(bo_.data.vertices) * 3); bo_.data.vertices.foreach_get('co', bc_); bc_ = bc_.reshape(-1, 3) @ Mb[:3, :3].T + Mb[:3, 3]
    tb = (bc_ - h) @ ax / L; rb = np.linalg.norm(bc_ - (h + np.outer(tb * L, ax)), axis=1); gb_ = (tb > T0) & (tb < float(E('DRESS_NECKWRAP_T1F', '1.05')) + 0.02) & (rb < float(E('DRESS_NECKWRAP_RMAX', '0.12')))
    _b = bmesh.new(); _b.from_mesh(bo_.data); _b.verts.ensure_lookup_table(); dfb = [f for f in _b.faces if all(gb_[v.index] for v in f.verts)]
    bmesh.ops.delete(_b, geom=dfb, context='FACES'); _b.to_mesh(bo_.data); _b.free(); bo_.data.update(); print('DRESS neck wrap: backing faces cut', bo_.name, len(dfb), flush=True)
  # JAW BRIDGE (DRESS_JAW_BRIDGE_MM, band man 21 Dec): the scan face ends in a cut rim along the jaw that floats over the D
  # neck (a dark slot + bright rim line). D neck verts near that rim are pushed out along their normal up to the rim
  # (max BRIDGE mm, faded over DRESS_JAW_BRIDGE_CM), so the neck skin rises to meet the jaw like a real under-jaw.
  JB = float(E('DRESS_JAW_BRIDGE_MM', '0')) / 1000
  if JB > 0:
    _b = bmesh.new(); _b.from_mesh(so_.data); _b.verts.ensure_lookup_table()
    bi = np.array([v.index for v in _b.verts if v.is_boundary], int); _b.free()
    sc2 = np.empty(len(so_.data.vertices) * 3); so_.data.vertices.foreach_get('co', sc2); sc2 = sc2.reshape(-1, 3) @ Ms_[:3, :3].T + Ms_[:3, 3]
    hw2 = np.zeros(len(sc2))
    for v in so_.data.vertices: hw2[v.index] = sum(g.weight for g in v.groups if g.group in hgi)
    tb_ = (sc2[bi] - h) @ ax / L; rb_ = np.linalg.norm(sc2[bi] - (h + np.outer(tb_ * L, ax)), axis=1)
    bi = bi[(tb_ > T0) & (tb_ < 1.3) & (rb_ < 0.13) & (hw2[bi] > 0.3)]
    if len(bi):   # the scan is unwelded: UV-seam copies are 'boundary' too; a true rim vertex has no coincident twin
      _kt = _KD(sc2); _cnt = np.array([len(x) for x in _kt.query_ball_point(sc2[bi], 1e-4)]); bi = bi[_cnt <= 1]
    db_ = next(o for o in bpy.data.objects if o.name == 'dress_body'); Md = np.array(db_.matrix_world)
    dc = np.empty(len(db_.data.vertices) * 3); db_.data.vertices.foreach_get('co', dc); dc = dc.reshape(-1, 3); dw = dc @ Md[:3, :3].T + Md[:3, 3]
    dn = np.empty(len(db_.data.vertices) * 3); db_.data.vertices.foreach_get('normal', dn); dn = dn.reshape(-1, 3) @ Md[:3, :3].T; dn /= np.maximum(np.linalg.norm(dn, axis=1, keepdims=True), 1e-9)
    FC = float(E('DRESS_JAW_BRIDGE_CM', '2.5')) / 100; nmv = 0
    if len(bi):
      kb = _KD(sc2[bi]); dd_, ii_ = kb.query(dw, k=1)
      sel = dd_ < FC
      need = ((sc2[bi][ii_] - dw) * dn).sum(1)
      push = np.clip(need, 0, JB) * np.clip(1 - dd_ / FC, 0, 1) ** 1.5 * sel
      dw2 = dw + dn * push[:, None]; nmv = int((push > 0.0005).sum())
      dl = (dw2 - Md[:3, 3]) @ np.linalg.inv(Md[:3, :3]).T; db_.data.vertices.foreach_set('co', dl.ravel()); db_.data.update()
    print('DRESS jaw bridge rim verts', len(bi), 'D verts pushed', nmv, flush=True)
  if E('DRESS_NECKWRAP_CUTONLY', '0') != '1':   # CUTONLY: the wear pipeline's hide_necktube (cut from the D neck envelope) covers the throat instead
    # rings in world z planes (the neck tilts forward, axis-normal rings ran under the throat): per angle the top follows
    # the underside of the face/skull (lowest Head-led scan point in that sector) + DRESS_NECKWRAP_TUCK_MM
    hsel = hw >= 0.6; HP = sc_[hsel]; zb0 = float(h[2]) + T0 * L
    def axc(z):   # neck axis point at height z
      z = np.asarray(z, float); f_ = (z - h[2]) / max(1e-6, ax[2]); return h + np.multiply.outer(f_, ax)
    # the neck_01 axis runs down the spine, far behind the throat: centre the rings on the neck cross-section instead
    # (mid of the +-x and +-y surface hits per height), else a sector spike cap pulled the throat front back inside the neck
    _zs = np.linspace(zb0, zb0 + 0.13, 14); _cs = []
    for z_ in _zs:
      o_ = axc(z_); c_ = o_.copy()
      for ci, dv_ in ((0, np.array([1.0, 0, 0])), (1, np.array([0, 1.0, 0]))):
        hp = bv.ray_cast(_V((o_ + dv_ * 0.15).tolist()), _V((-dv_).tolist()), 0.3); hm = bv.ray_cast(_V((o_ - dv_ * 0.15).tolist()), _V(dv_.tolist()), 0.3)
        if hp[0] is not None and hm[0] is not None: c_[ci] = 0.5 * (hp[0][ci] + hm[0][ci])
      _cs.append(c_)
    _cs = np.array(_cs); _cs[:, 0] = _u1(_cs[:, 0], 5, mode='nearest'); _cs[:, 1] = _u1(_cs[:, 1], 5, mode='nearest')
    print('DRESS neck wrap centre shift mm', np.round((_cs - np.array([axc(z_) for z_ in _zs]))[:, :2] * 1000).astype(int)[::3].tolist(), flush=True)
    def axc(z):
      z = np.asarray(z, float); out = np.stack([np.interp(z, _zs, _cs[:, 0]), np.interp(z, _zs, _cs[:, 1]), z], -1); return out
    ang_h = np.arctan2(HP[:, 1] - axc(HP[:, 2])[:, 1] if HP.ndim == 2 else 0, HP[:, 0] - axc(HP[:, 2])[:, 0]) if len(HP) else np.zeros(0)
    rad_h = np.hypot(HP[:, 1] - axc(HP[:, 2])[:, 1], HP[:, 0] - axc(HP[:, 2])[:, 0]) if len(HP) else np.zeros(0)
    ZT = np.zeros(NA)
    for k in range(NA):
      a = 2 * np.pi * k / NA - np.pi; dd = np.abs((ang_h - a + np.pi) % (2 * np.pi) - np.pi)
      m_ = (dd < np.pi / 18) & (rad_h < 0.12) & (HP[:, 2] > zb0) if len(HP) else np.zeros(0, bool)
      ZT[k] = float(np.percentile(HP[m_, 2], 2)) if m_.sum() > 3 else np.nan
    okz = ZT == ZT; ZT[~okz] = np.median(ZT[okz]); ZT = np.minimum(ZT, np.median(ZT) + float(E('DRESS_NECKWRAP_ZCAP_MM', '30')) / 1000)   # the cut under-jaw left the front sectors reading the face (spike)
    ZT = _u1(_mf(ZT, size=7, mode='wrap'), 5, mode='wrap') + float(E('DRESS_NECKWRAP_TUCK_MM', '4')) / 1000
    print('DRESS neck wrap zb0', round(zb0,3), 'ZT-zb0 mm by 45deg', [int((ZT[k]-zb0)*1000) for k in range(0, NA, 9)], 'h', np.round(h,3), 'ax', np.round(ax,2), flush=True)
    R = np.zeros((RW, NA)); ZZ = np.zeros((RW, NA))
    for j in range(RW):
      for k in range(NA):
        a = 2 * np.pi * k / NA - np.pi; dv = np.array([np.cos(a), np.sin(a), 0.0]); z = zb0 + (j / (RW - 1)) * (ZT[k] - zb0); ZZ[j, k] = z; org = axc(z)
        hit = bv.ray_cast(_V((org + dv * 0.15).tolist()), _V((-dv).tolist()), 0.15); R[j, k] = (hit[0] - _V(org.tolist())).length if hit[0] is not None else np.nan
    for j in range(RW):
      ok = R[j] == R[j]; R[j][~ok] = np.median(R[j][ok]) if ok.any() else 0.07
    R = np.minimum(R, _mf(R, size=(1, 11), mode='wrap') * 1.12)   # spike cap per angle window (a row-median cap pulled the throat front inside the neck: the neck_01 axis runs down the spine, the throat is far from it)
    R = _u1(_mf(R, size=(3, 9), mode='nearest'), 7, axis=1, mode='wrap'); R = np.maximum.accumulate(R[::-1], axis=0)[::-1] * 0 + _u1(R, 3, axis=0, mode='nearest')
    V = []; F = []
    for j in range(RW):
      s_ = j / (RW - 1); roll = 0.003 * np.exp(-((1 - s_) / 0.12) ** 2)
      for k in range(NA):
        a = 2 * np.pi * k / NA - np.pi; dv = np.array([np.cos(a), np.sin(a), 0.0])
        V.append(axc(ZZ[j, k]) + dv * (R[j, k] + G + roll + 0.0015 * np.sin(a * 5 + j * 0.9)))
    for j in range(RW - 1):
      for k in range(NA): F.append((j * NA + k, j * NA + (k + 1) % NA, (j + 1) * NA + (k + 1) % NA, (j + 1) * NA + k))
    me = bpy.data.meshes.new('hide_neckwrap'); me.from_pydata([tuple(v) for v in V], [], F); me.update()
    uvl = me.uv_layers.new(name='UVMap')
    for p_ in me.polygons:
      p_.use_smooth = True
      for li, vi in zip(p_.loop_indices, p_.vertices): uvl.data[li].uv = ((vi % NA) / NA, ((vi // NA) / RW) * 0.25)
    coat = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_coat_ama_long') and 'cuff' not in o.name)
    me.materials.append(coat.data.materials[0])
    ob = bpy.data.objects.new('hide_neckwrap', me); bpy.context.scene.collection.objects.link(ob)
    db = next(o for o in bpy.data.objects if o.name == 'dress_body'); DV_ = np.array([db.matrix_world @ v.co for v in db.data.vertices]); kd = _KD(DV_)
    gn = {g.index: g.name for g in db.vertex_groups}; _, nn = kd.query(np.array(V), k=6); acc = {}
    for vi, row in enumerate(nn):
      wd = {}
      for si in row:
        for g in db.data.vertices[int(si)].groups: wd[gn[g.group]] = wd.get(gn[g.group], 0) + g.weight / 6
      for nm_, wv in wd.items():
        if wv > 0.01: acc.setdefault(nm_, []).append((vi, wv))
    for nm_, lst in acc.items():
      vg = ob.vertex_groups.new(name=nm_)
      for vi, wv in lst: vg.add([vi], wv, 'REPLACE')
    sdm = ob.modifiers.new('sd', 'SOLIDIFY'); sdm.thickness = 0.0025; sdm.offset = 1.0; sdm.use_rim = True
    bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='sd')
    ob.modifiers.new('arm', 'ARMATURE').object = arm; _mw = ob.matrix_world.copy(); ob.parent = arm; ob.matrix_world = _mw
    print('DRESS neck wrap front R mm', [int(R[j, NA // 4] * 1000) for j in range(RW)], flush=True); print('DRESS neck wrap', len(V), 'R mm', np.round(np.median(R, axis=1) * 1000).astype(int).tolist(), flush=True)
# MOCCASIN (21 Dec, face thread rounds 8-9 + my reviewer: the shoe-last moccasin read as a felt bootie - straight tube
# shaft, featureless vamp). Real one-piece moccasin cues built on the shoe: a raised U vamp seam over the toe with
# thong stitches across it, a fold-down ankle flap with an uneven cut edge, and a thong tie round the ankle over the
# flap (knot + two short tails on the outer side). All joined into the shoe; weights from the nearest shoe vertices.
if E('DRESS_MOC', '0') == '1':
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  from scipy.spatial import cKDTree as _KD
  sh = next((o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_shoes') and 'wrap' not in o.name), None)
  thong = next((m_ for m_ in bpy.data.materials if 'boot_leather' in m_.name or 'thong' in m_.name), None)
  if sh is not None:
    AM = arm.matrix_world; M = np.array(sh.matrix_world)
    co = np.empty(len(sh.data.vertices) * 3); sh.data.vertices.foreach_get('co', co); SP = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    # flat tread (reviewer v9k: 'lumpy rounded sole, rocks on one point'): per foot, squash the bottom DRESS_MOC_FLAT_MM band
    # toward the lowest point, smoothly (continuous value and slope at FB)
    FB = float(E('DRESS_MOC_FLAT_MM', '0')) / 1000
    if FB > 0:
      _cx0 = float((AM @ arm.data.bones['pelvis'].head_local).x)
      for sgn in (1, -1):
        sm_ = (SP[:, 0] - _cx0) * sgn > 0
        if sm_.sum() < 50: continue
        z0 = float(SP[sm_, 2].min()); dz_ = SP[:, 2] - z0; low = sm_ & (dz_ < FB)
        x_ = dz_[low] / FB; SP[low, 2] = z0 + dz_[low] * (0.15 + 0.85 * x_ * x_ * (3 - 2 * x_))   # z' = z*(.15+.85 smoothstep): flat near 0, meets z with slope 1 at FB
    # snug shaft (reviewer v9k: 'wide straight tube, much wider than the ankle' = bootie): pull the shaft in radially toward
    # the calf axis by DRESS_MOC_SHAFT_K, fading in from DRESS_MOC_SHAFT_Z0 to Z1 cm above the sole
    SK = float(E('DRESS_MOC_SHAFT_K', '1'))
    if SK < 1:
      _cx1 = float((AM @ arm.data.bones['pelvis'].head_local).x); z0s = float(E('DRESS_MOC_SHAFT_Z0', '3')) / 100; z1s = float(E('DRESS_MOC_SHAFT_Z1', '5.5')) / 100
      for sd_ in ('l', 'r'):
        ca_ = np.array(AM @ arm.data.bones['calf_' + sd_].tail_local); fx_ = float((AM @ arm.data.bones['foot_' + sd_].head_local).x)
        sm_ = np.abs(SP[:, 0] - fx_) < 0.09
        if sm_.sum() < 50: continue
        zb_ = float(SP[sm_, 2].min()); h_ = SP[:, 2] - zb_; t_ = np.clip((h_ - z0s) / max(1e-4, z1s - z0s), 0, 1); t_ = t_ * t_ * (3 - 2 * t_)
        k_ = 1 - (1 - SK) * t_
        SP[sm_, 0] = ca_[0] + (SP[sm_, 0] - ca_[0]) * k_[sm_]; SP[sm_, 1] = ca_[1] + (SP[sm_, 1] - ca_[1]) * k_[sm_]
        # the leggings' bottom (under the shaft) follows the same pull, else it stood out as a dark lip under the flap
        for lo_ in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_leggings')]:
          Ml = np.array(lo_.matrix_world); lc = np.empty(len(lo_.data.vertices) * 3); lo_.data.vertices.foreach_get('co', lc); LP = lc.reshape(-1, 3) @ Ml[:3, :3].T + Ml[:3, 3]
          lm_ = np.abs(LP[:, 0] - fx_) < 0.09; hl_ = LP[:, 2] - zb_
          tl_ = np.clip((hl_ - z0s) / max(1e-4, z1s - z0s), 0, 1); tl_ = tl_ * tl_ * (3 - 2 * tl_)
          # back to full size above the shoe top, measured at the leg vert's own angle round the calf axis (the top is not level:
          # one max-z top left the pulled step bare above the lower back of the shaft = dark notch); a long fade pulled the legging inside the leg skin
          an_s = np.arctan2(SP[sm_, 1] - ca_[1], SP[sm_, 0] - ca_[0]); bs_ = ((an_s + np.pi) / (2 * np.pi) * 36).astype(int) % 36
          tb_ = np.full(36, float(SP[sm_, 2].max()) - zb_); hz_s = SP[sm_, 2] - zb_
          for b_ in range(36):
            q_ = bs_ == b_
            if q_.any(): tb_[b_] = hz_s[q_].max()
          tb_ = np.minimum(tb_, np.maximum(np.roll(tb_, 1), np.roll(tb_, -1)))   # one stray high vert (tie end) never sets a bin
          an_l = np.arctan2(LP[:, 1] - ca_[1], LP[:, 0] - ca_[0]); top_ = tb_[((an_l + np.pi) / (2 * np.pi) * 36).astype(int) % 36] - float(E('DRESS_MOC_LEG_DROP_CM', '0')) / 100
          fo_ = np.clip(1 - (hl_ - top_) / float(E('DRESS_MOC_LEG_FADE_CM', '3')) * 100, 0, 1); fo_ = fo_ * fo_ * (3 - 2 * fo_)
          kl_ = 1 - (1 - SK) * tl_ * fo_
          # never pull the legging into the leg (a long fade put D skin through it = dark patches; a short one left a
          # kink = dark wedges above the shoe). One scale per (angle, height) cell keeps both solidify shells in order.
          LGAP = float(E('DRESS_MOC_LEG_GAP_MM', '0')) / 1000
          if LGAP > 0:
            if globals().get('_dbv') is None:
              _dbo = next(o for o in bpy.data.objects if o.name == 'dress_body'); _t = _dbo.data.copy(); _t.transform(_dbo.matrix_world)
              _db = bmesh.new(); _db.from_mesh(_t); bpy.data.meshes.remove(_t); _dbv = _BT.FromBMesh(_db)
            q_ = np.nonzero(lm_ & (kl_ < 0.9999))[0]
            if len(q_):
              from mathutils import Vector as _Vq
              d2 = LP[q_, :2] - ca_[:2]; rr_ = np.linalg.norm(d2, axis=1) + 1e-9; d2 = d2 / rr_[:, None]
              need_ = np.zeros(len(q_))
              for j_, i_ in enumerate(q_):
                h_ = _dbv.ray_cast(_Vq((ca_[0], ca_[1], LP[i_, 2])), _Vq((d2[j_, 0], d2[j_, 1], 0.0)), 0.2)
                if h_[0] is not None: need_[j_] = (h_[3] + LGAP) / rr_[j_]
              ab_ = ((np.arctan2(d2[:, 1], d2[:, 0]) + np.pi) / (2 * np.pi) * 48).astype(int) % 48; zb2 = np.clip(((LP[q_, 2] - zb_) / 0.005).astype(int), 0, 59)
              Gk = np.zeros((60, 48)); np.maximum.at(Gk, (zb2, ab_), need_)
              from scipy.ndimage import maximum_filter as _mf, uniform_filter as _uf
              Gk = _uf(_mf(Gk, size=(3, 5), mode=('nearest', 'wrap')), size=(3, 5), mode=('nearest', 'wrap'))
              kl_[q_] = np.minimum(1.0, np.maximum(kl_[q_], Gk[zb2, ab_]))
              print('DRESS moc legging held outside leg', int((Gk[zb2, ab_] > (1 - (1 - SK) * tl_[q_] * fo_[q_])).sum()), 'verts', flush=True)
          LP[lm_, 0] = ca_[0] + (LP[lm_, 0] - ca_[0]) * kl_[lm_]; LP[lm_, 1] = ca_[1] + (LP[lm_, 1] - ca_[1]) * kl_[lm_]
          Mli = np.linalg.inv(Ml); lo_.data.vertices.foreach_set('co', (LP @ Mli[:3, :3].T + Mli[:3, 3]).ravel()); lo_.data.update()
      print('DRESS moc shaft k', SK, flush=True)
    if FB > 0 or SK < 1:
        Mi_ = np.linalg.inv(M); sh.data.vertices.foreach_set('co', (SP @ Mi_[:3, :3].T + Mi_[:3, 3]).ravel()); sh.data.update()
        print('DRESS moc flat sole', FB, flush=True)
    _cx = float((AM @ arm.data.bones['pelvis'].head_local).x)
    gn = {g.index: g.name for g in sh.vertex_groups}; skd = _KD(SP)
    def wts(pts):
      _, nn = skd.query(np.asarray(pts), k=4); out = []
      for row in nn:
        wd = {}
        for si in row:
          for g in sh.data.vertices[int(si)].groups: wd[gn[g.group]] = wd.get(gn[g.group], 0) + g.weight / 4
        out.append(wd)
      return out
    def tube(path, rad, flat=None, nseg=8, closed=False):
      """tube verts/faces along a polyline; flat: per-point normal to squash the section along (strap)"""
      V = []; F = []; n = len(path)
      for i in range(n):
        t = path[(i + 1) % n] - path[i - 1] if closed else path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t = t / (np.linalg.norm(t) + 1e-9); a = flat[i] if flat is not None else np.cross(t, [0, 0, 1.0])
        a = a - t * (a @ t); a /= np.linalg.norm(a) + 1e-9; b = np.cross(t, a)
        r_ = rad[i] if np.ndim(rad) else rad
        for k in range(nseg):
          th = 2 * np.pi * k / nseg; V.append(path[i] + (a * np.cos(th) * (0.45 if flat is not None else 1.0) + b * np.sin(th)) * r_)
      for i in range(n if closed else n - 1):
        for k in range(nseg): F.append((i * nseg + k, i * nseg + (k + 1) % nseg, ((i + 1) % n) * nseg + (k + 1) % nseg, ((i + 1) % n) * nseg + k))
      if not closed:
        F.append(tuple(range(nseg))[::-1]); F.append(tuple((n - 1) * nseg + k for k in range(nseg)))
      return V, F
    parts = []   # (verts, faces, material)
    for sd in ('l', 'r'):
      sg = 1 if sd == 'l' else -1
      side = (SP[:, 0] - _cx) * sg > 0
      if (AM @ arm.data.bones['foot_' + sd].head_local).x < _cx: side = ~side if sd == 'l' else side
      S_ = SP[side]
      if len(S_) < 50: continue
      _b = bmesh.new(); _t = sh.data.copy(); _t.transform(sh.matrix_world); _b.from_mesh(_t); bpy.data.meshes.remove(_t)
      fx = float((AM @ arm.data.bones['foot_' + sd].head_local).x)
      bmesh.ops.delete(_b, geom=[v for v in _b.verts if abs(v.co.x - fx) > 0.09], context='VERTS'); bv = _BV.FromBMesh(_b); _b.free()
      H = np.array(AM @ arm.data.bones['foot_' + sd].head_local); B = np.array(AM @ arm.data.bones['ball_' + sd].head_local)
      f = B - H; f[2] = 0; f /= np.linalg.norm(f); s = np.cross([0, 0, 1.0], f)
      T = S_[np.argmax((S_ - H) @ f)]; Lt = float((T - B) @ f)
      nearB = np.abs((S_ - B) @ f) < 0.01; hw = float(np.abs((S_[nearB] - B) @ s).max()) if nearB.any() else 0.045
      zt = float(S_[:, 2].max())
      # 1) U vamp seam: oval over the toe box, legs running back past the ball
      a_ = max(0.02, Lt - float(E('DRESS_MOC_TIP_CM', '1.4')) / 100); w_ = hw * float(E('DRESS_MOC_W', '0.55'))
      plan = []
      for u in np.linspace(-0.035, 0, 6)[:-1]: plan.append(B + f * u - s * w_)
      for th in np.linspace(-np.pi / 2, np.pi / 2, 25): plan.append(B + f * (a_ * np.cos(th)) + s * (w_ * np.sin(th)))
      for u in np.linspace(0, -0.035, 6)[1:]: plan.append(B + f * u + s * w_)
      path = []; nrm = []
      for p in plan:
        hit = bv.ray_cast(_V((p[0], p[1], zt + 0.05)), _V((0, 0, -1)), 0.2)
        if hit[0] is None or hit[1][2] < float(E('DRESS_MOC_NZ', '0')): continue   # side-wall hits bent the U into a J
        path.append(np.array(hit[0]) + np.array(hit[1]) * 0.0009); nrm.append(np.array(hit[1]))
      if len(path) > 8:
        path = np.array(path); nrm = np.array(nrm)
        from scipy.ndimage import uniform_filter1d as _u1
        path = _u1(path, 3, axis=0, mode='nearest'); nrm = _u1(nrm, 3, axis=0, mode='nearest')
        if E('DRESS_MOC_RESAMPLE', '0') == '1':   # even spacing along the seam (stitches bunched where plan points crowded)
          cu_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); us_ = np.linspace(0, cu_[-1], max(24, int(cu_[-1] / 0.003)))
          path = np.stack([np.interp(us_, cu_, path[:, i]) for i in range(3)], 1); nrm = np.stack([np.interp(us_, cu_, nrm[:, i]) for i in range(3)], 1)
        V, F = tube(path, 0.0019, flat=nrm, nseg=10); parts.append((V, F, 'shoe'))
        # thong stitches across the seam every DRESS_MOC_PITCH mm
        cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); pitch = float(E('DRESS_MOC_PITCH', '6')) / 1000
        for d_ in np.arange(pitch / 2, cum[-1], pitch):
          i = int(np.searchsorted(cum, d_)) - 1; i = max(0, min(i, len(path) - 2)); q = path[i]; t = path[i + 1] - path[i]; t /= np.linalg.norm(t) + 1e-9
          n_ = nrm[i] / (np.linalg.norm(nrm[i]) + 1e-9); x = np.cross(n_, t); x /= np.linalg.norm(x) + 1e-9
          seg = [q + n_ * 0.0012 + x * u for u in np.linspace(-0.0032, 0.0032, 4)]
          V, F = tube(np.array(seg), 0.0008, nseg=6); parts.append((V, F, 'thong'))
      # 2) fold-down ankle flap round the collar + 3) thong tie over it
      ca = np.array(AM @ arm.data.bones['calf_' + sd].tail_local)   # ankle point on the calf axis
      top = S_[S_[:, 2] > zt - 0.006]; cen = np.array([top[:, 0].mean(), top[:, 1].mean()])
      NA = 72; FL = float(E('DRESS_MOC_FLAP_CM', '2.4')) / 100; rows = 7; rng_ = np.random.default_rng(3 if sd == 'l' else 5)
      cut = 1 + 0.18 * np.sin(np.arange(NA) * 2 * np.pi / NA * 3 + rng_.uniform(0, 6)) + 0.08 * rng_.standard_normal(NA); cut = _u1(cut, 5, mode='wrap')
      RR = np.zeros(NA)
      for k in range(NA):
        th = 2 * np.pi * k / NA; d = np.array([np.cos(th), np.sin(th), 0.0]); o_ = np.array([cen[0], cen[1], zt - 0.004])
        hit = bv.ray_cast(_V((o_ + d * 0.12).tolist()), _V((-d).tolist()), 0.12); RR[k] = (hit[0] - _V(o_.tolist())).length if hit[0] is not None else np.nan
      ok = RR == RR; RR[~ok] = np.median(RR[ok]) if ok.any() else 0.05; RR = _u1(RR, 5, mode='wrap')
      FV = []; FF = []
      for j in range(rows):
        tj = j / (rows - 1)
        for k in range(NA):
          th = 2 * np.pi * k / NA; d = np.array([np.cos(th), np.sin(th), 0.0])
          z = zt + 0.0015 - FL * cut[k] * tj; o_ = np.array([cen[0], cen[1], min(z, zt - 0.003)])
          hit = bv.ray_cast(_V((o_ + d * 0.12).tolist()), _V((-d).tolist()), 0.12)   # the wall flares lower down: measure per row
          rw = (hit[0] - _V(o_.tolist())).length if hit[0] is not None else RR[k]
          r = max(RR[k], rw) + 0.0022 + 0.0035 * tj ** 1.3
          FV.append(np.array([cen[0], cen[1], z]) + d * r)
      for j in range(rows - 1):
        for k in range(NA): FF.append((j * NA + k, j * NA + (k + 1) % NA, (j + 1) * NA + (k + 1) % NA, (j + 1) * NA + k))
      parts.append((FV, FF, 'flap'))
      zr = zt - FL * 0.45; ring = []
      for k in range(NA):
        th = 2 * np.pi * k / NA; d = np.array([np.cos(th), np.sin(th), 0.0])
        ring.append(np.array([cen[0], cen[1], zr]) + d * (np.linalg.norm((FV[3 * NA + k] - np.array([cen[0], cen[1], FV[3 * NA + k][2]]))[:2]) + 0.0035))
      V, F = tube(np.array(ring), 0.0014, nseg=6, closed=True); parts.append((V, F, 'thong'))
      # knot + tails on the outer side
      ko = np.array([cen[0], cen[1], zr]) + np.array([sg, 0, 0]) * (float(np.interp(0 if sg > 0 else np.pi, np.arange(NA) * 2 * np.pi / NA, RR)) + 0.006)
      kb = bmesh.new(); bmesh.ops.create_uvsphere(kb, u_segments=10, v_segments=7, radius=0.0042)
      KV = [ko + np.array(v.co) * np.array([0.8, 1.2, 1.0]) for v in kb.verts]; KF = [tuple(v.index for v in fc.verts) for fc in kb.faces]; kb.free(); parts.append((KV, KF, 'thong'))
      for dy, ln in ((-0.004, 0.035), (0.005, 0.028)):
        tl = [ko + np.array([sg * 0.002 * (1 - u), dy + 0.003 * np.sin(u * 2.5), -ln * u]) for u in np.linspace(0, 1, 8)]
        V, F = tube(np.array(tl), np.linspace(0.0014, 0.0009, 8), nseg=6); parts.append((V, F, 'thong'))
    # one mesh per material class, weights from the shoe, joined into the shoe
    made = []
    for cls in ('shoe', 'flap', 'thong'):
      AV = []; AF = []
      for V, F, c in parts:
        if c != cls: continue
        b0 = len(AV); AV += [tuple(v) for v in V]; AF += [tuple(b0 + i for i in fc) for fc in F]
      if not AV: continue
      me = bpy.data.meshes.new('moc_' + cls); me.from_pydata(AV, [], AF); me.update()
      uvl = me.uv_layers.new(name='UVMap')
      for li, lp in enumerate(me.loops): v_ = AV[lp.vertex_index]; uvl.data[li].uv = ((v_[0] + v_[1]) * 3 % 1, v_[2] * 3 % 1)
      for p_ in me.polygons: p_.use_smooth = True
      me.materials.append(thong if (cls == 'thong' and thong is not None) else sh.data.materials[0])
      ob = bpy.data.objects.new('moc_' + cls, me); bpy.context.scene.collection.objects.link(ob)
      if cls == 'flap':
        sdm = ob.modifiers.new('sd', 'SOLIDIFY'); sdm.thickness = 0.0018; sdm.offset = 1.0; sdm.use_rim = True
        bpy.context.view_layer.objects.active = ob; bpy.ops.object.modifier_apply(modifier='sd')
      PW = np.array([tuple(v.co) for v in ob.data.vertices]); WW = wts(PW); acc = {}
      for vi, wd in enumerate(WW):
        for nm_, wv in wd.items():
          if wv > 0.01: acc.setdefault(nm_, []).append((vi, wv))
      for nm_, lst in acc.items():
        vg = ob.vertex_groups.get(nm_) or ob.vertex_groups.new(name=nm_)
        for vi, wv in lst: vg.add([vi], wv, 'REPLACE')
      made.append(ob)
    if made:
      Mi = sh.matrix_world.inverted()
      for ob in made: ob.data.transform(Mi); ob.matrix_world = sh.matrix_world   # into the shoe's space before join
      bpy.ops.object.select_all(action='DESELECT')
      for ob in made + [sh]: ob.select_set(True)
      bpy.context.view_layer.objects.active = sh; bpy.ops.object.join()
    print('DRESS moccasin parts', len(parts), 'meshes', len(made), flush=True)
# ANKLE WRAP (20 Dec v8d review: saw-tooth boot tops with a dark gap where the legging goes in): a hide thong wrap
# round each moccasin collar, from DRESS_ANKLE_LO cm below the collar top to DRESS_ANKLE_HI above, over the outer of
# shoe/legging + 2 mm (rays from the calf axis), weights from the shoe.
if E('DRESS_ANKLE_WRAP', '0') == '1':
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  from scipy.spatial import cKDTree as _KD
  from scipy.ndimage import median_filter as _mf, uniform_filter1d as _u1
  sh = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_shoes') and 'tie' not in o.name]
  lg = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_leggings') and 'sewn' not in o.name]
  if sh:
    _b = bmesh.new()
    for o in sh + lg:
      t_ = o.data.copy(); t_.transform(o.matrix_world); _b.from_mesh(t_); bpy.data.meshes.remove(t_)
    _cx = float((arm.matrix_world @ arm.data.bones['pelvis'].head_local).x); BVS = {}
    for sg in (1, -1):   # one BVH per leg: rays must never reach the other leg (handle loops at the inner ankle)
      _s = _b.copy(); bmesh.ops.delete(_s, geom=[v for v in _s.verts if (v.co.x - _cx) * sg < 0], context='VERTS'); BVS[sg] = _BV.FromBMesh(_s); _s.free()
    _b.free(); mat = None
    for m_ in bpy.data.materials:
      if 'thong' in m_.name or 'boot_leather' in m_.name: mat = m_; break
    SP = np.array([sh[0].matrix_world @ v.co for v in sh[0].data.vertices]); lo = float(E('DRESS_ANKLE_LO', '1.0')) / 100; hi = float(E('DRESS_ANKLE_HI', '1.2')) / 100
    NA = 64; RW = 7; Vs = []; Fs = []
    for side, b_ in ((1, 'calf_l'), (-1, 'calf_r')):
      bb = arm.data.bones[b_]; AM = arm.matrix_world; h = np.array(AM @ bb.head_local); tl = np.array(AM @ bb.tail_local)
      ax = (tl - h) / np.linalg.norm(tl - h); m_ = np.abs(SP[:, 0] - tl[0]) < 0.08
      if not m_.any(): continue
      bv = BVS[1 if tl[0] > _cx else -1]
      top = float(SP[m_, 2].max()); base = len(Vs)
      u = np.cross(ax, [0, 1.0, 0]); u /= np.linalg.norm(u); w = np.cross(ax, u); R = np.zeros((RW, NA))
      zs = np.linspace(top - lo, top + hi, RW)
      for j, z in enumerate(zs):
        tt = (z - h[2]) / ax[2]; org = h + ax * tt
        for k in range(NA):
          a = 2 * np.pi * k / NA; d = np.cos(a) * u + np.sin(a) * w
          hit = bv.ray_cast(_V((org + d * 0.12).tolist()), _V((-d).tolist()), 0.12)
          R[j, k] = (hit[0] - _V(org.tolist())).length if hit[0] is not None else np.nan
          if R[j, k] > 0.1: R[j, k] = np.nan
      for j in range(RW):
        ok = R[j] == R[j]; R[j][~ok] = np.median(R[j][ok]) if ok.any() else 0.05
      R = np.minimum(R, np.median(R, axis=1, keepdims=True) + 0.008)   # per row: a flap on the collar made the strap bulge into a handle
      R = _u1(_mf(R, size=(1, 11), mode='wrap'), 7, axis=1, mode='wrap'); R = np.maximum.accumulate(R[::-1], 0)[::-1]   # a cone: legging at the top row, over the shoe collar below
      for j, z in enumerate(zs):
        tt = (z - h[2]) / ax[2]; org = h + ax * tt; bul = 0.0015 * np.sin(np.pi * j / (RW - 1))
        for k in range(NA):
          a = 2 * np.pi * k / NA; d = np.cos(a) * u + np.sin(a) * w; Vs.append(tuple(org + d * (R[j, k] + 0.002 + bul)))
      Fs += [(base + j * NA + k, base + j * NA + (k + 1) % NA, base + (j + 1) * NA + (k + 1) % NA, base + (j + 1) * NA + k) for j in range(RW - 1) for k in range(NA)]
    me = bpy.data.meshes.new('hide_shoes_ankle_wrap'); me.from_pydata(Vs, [], Fs); me.update()
    if mat: me.materials.append(mat)
    uvl = me.uv_layers.new(name='UVMap')
    for p_ in me.polygons:
      p_.use_smooth = True
      for li, vi in zip(p_.loop_indices, p_.vertices): uvl.data[li].uv = ((vi % NA) / NA, (vi // NA % RW) / RW * 0.2)
    ao = bpy.data.objects.new('hide_shoes_ankle_wrap', me); bpy.context.scene.collection.objects.link(ao)
    sd = ao.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = 0.002; sd.offset = -1.0; sd.use_rim = True
    bpy.context.view_layer.objects.active = ao; bpy.ops.object.modifier_apply(modifier='sd')
    src = sh[0]; gn = {g.index: g.name for g in src.vertex_groups}; kd = _KD(SP)
    _, nn = kd.query(np.array([v.co[:] for v in ao.data.vertices]), k=6); acc = {}
    for vi, row in enumerate(nn):
      wd = {}
      for ci in row:
        for g in src.data.vertices[int(ci)].groups: wd[gn[g.group]] = wd.get(gn[g.group], 0) + g.weight / 6
      for nm_, wv in wd.items():
        if wv > 0.01: acc.setdefault(nm_, []).append((vi, wv))
    for nm_, lst in acc.items():
      vg = ao.vertex_groups.new(name=nm_)
      for vi, wv in lst: vg.add([vi], wv, 'REPLACE')
    ao.modifiers.new('arm', 'ARMATURE').object = arm; _mw = ao.matrix_world.copy(); ao.parent = arm; ao.matrix_world = _mw
    print('DRESS ankle wrap', len(Vs), 'mat', mat.name if mat else None, flush=True)
# BELT BUILD (20 Dec v8b review: the wear belt was a decimated roll, faceted shards in every close-up): replaced by a
# clean strap built round the tunic at the old belt's height: per angle the tunic radius (ray from the spine axis) +
# DRESS_BELT_GAP_MM, a gentle rounded profile, solidified, weights copied from the nearest tunic points.
if E('DRESS_BELT_BUILD', '0') == '1':
  from mathutils.bvhtree import BVHTree as _BV
  from mathutils import Vector as _V
  from scipy.spatial import cKDTree as _KD
  ob = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('belt_pouch_belt')]
  coat = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_coat_ama_long') and 'sewn' not in o.name and 'cuff' not in o.name)
  if ob:
    BZ = np.array([o.matrix_world @ v.co for o in ob for v in o.data.vertices]); z0, z1 = np.percentile(BZ[:, 2], 5), np.percentile(BZ[:, 2], 95)
    zc = 0.5 * (z0 + z1); hh = max(0.025, min(0.045, z1 - z0)); mat = ob[0].data.materials[0]
    for o in ob: bpy.data.objects.remove(o)
    tgt = [coat] + [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_coat_skirt')]
    _cb = bmesh.new()
    for o in tgt:
      t_ = o.data.copy(); t_.transform(o.matrix_world); _cb.from_mesh(t_); bpy.data.meshes.remove(t_)
    cbv = _BV.FromBMesh(_cb); _cb.free()
    sp = arm.matrix_world @ arm.data.bones['spine_01'].head_local; NA = 128; RW = 9; gap = float(E('DRESS_BELT_GAP_MM', '3')) / 1000
    R = np.zeros((RW, NA)); zs = np.linspace(zc - hh / 2, zc + hh / 2, RW)
    for j, z in enumerate(zs):
      org = _V((sp.x, sp.y, z))
      for k in range(NA):
        a = 2 * np.pi * k / NA; d = _V((np.cos(a), np.sin(a), 0)); hit = cbv.ray_cast(org + d * 0.4, -d, 0.4)
        R[j, k] = (hit[0] - org).length if hit[0] is not None else np.nan
    for j in range(RW):
      ok = R[j] == R[j]; R[j][~ok] = np.median(R[j][ok]) if ok.any() else 0.15
    from scipy.ndimage import median_filter as _mf, uniform_filter1d as _u1
    R = _u1(_mf(R, size=(1, 7), mode='wrap'), 7, axis=1, mode='wrap'); Rm = R.max(0)   # one straight strap: the widest row
    Vs = []
    for j, z in enumerate(zs):
      s_ = j / (RW - 1); bul = 0.0025 * np.sin(np.pi * s_)
      for k in range(NA):
        a = 2 * np.pi * k / NA; r = Rm[k] + gap + bul; Vs.append((sp.x + r * np.cos(a), sp.y + r * np.sin(a), z))
    Fs = [(j * NA + k, j * NA + (k + 1) % NA, (j + 1) * NA + (k + 1) % NA, (j + 1) * NA + k) for j in range(RW - 1) for k in range(NA)]
    me = bpy.data.meshes.new('belt_strap'); me.from_pydata(Vs, [], Fs); me.update(); me.materials.append(mat)
    uvl = me.uv_layers.new(name='UVMap')
    for p_ in me.polygons:
      p_.use_smooth = True
      for li, vi in zip(p_.loop_indices, p_.vertices): uvl.data[li].uv = ((vi % NA) / NA * 4.0, (vi // NA) / RW * 0.25)
    bo = bpy.data.objects.new('belt_pouch_belt_strap', me); bpy.context.scene.collection.objects.link(bo)
    sd = bo.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = 0.003; sd.offset = -1.0; sd.use_rim = True
    bpy.context.view_layer.objects.active = bo; bpy.ops.object.modifier_apply(modifier='sd')
    CP = np.array([coat.matrix_world @ v.co for v in coat.data.vertices]); kd = _KD(CP); gn = {g.index: g.name for g in coat.vertex_groups}
    _, nn = kd.query(np.array([bo.matrix_world @ v.co for v in bo.data.vertices]), k=8); acc = {}
    for vi, row in enumerate(nn):
      wd = {}
      for ci in row:
        for g in coat.data.vertices[int(ci)].groups: wd[gn[g.group]] = wd.get(gn[g.group], 0) + g.weight / 8
      for nm_, wv in wd.items():
        if wv > 0.01: acc.setdefault(nm_, []).append((vi, wv))
    for nm_, lst in acc.items():
      vg = bo.vertex_groups.new(name=nm_)
      for vi, wv in lst: vg.add([vi], wv, 'REPLACE')
    bo.modifiers.new('arm', 'ARMATURE').object = arm; _mw = bo.matrix_world.copy(); bo.parent = arm; bo.matrix_world = _mw
    # tie: a flattened knot at the front, a little to her left, and two tapering thong tails hanging from it
    kang = -np.pi / 2 + float(E('DRESS_BELT_KNOT_DEG', '25')) * np.pi / 180; kk = int(round(kang / (2 * np.pi) * NA)) % NA
    kr = Rm[kk] + gap + 0.004; kp = _V((sp.x + kr * np.cos(kang), sp.y + kr * np.sin(kang), zc)); out_ = _V((np.cos(kang), np.sin(kang), 0))
    parts = []
    # v8p review: a smooth ball knot + round rods read as plastic. Now a small lump (overhand knot) with a thong
    # wrap round the belt band beside it, and flat thong tails (8 x 2.5 mm) that sway and twist as they hang.
    side_ = _V((-np.sin(kang), np.cos(kang), 0)); zz_ = _V((0, 0, 1))
    kb = bmesh.new(); bmesh.ops.create_uvsphere(kb, u_segments=16, v_segments=10, radius=0.0075)
    rng_ = np.random.default_rng(7)
    for v in kb.verts:
      n_ = v.co.normalized(); lump = 1 + 0.18 * np.sin(3 * np.arctan2(n_.y, n_.x) + 2 * n_.z) + 0.05 * rng_.standard_normal()
      v.co = kp + (side_ * v.co.dot(side_) * 1.3 + zz_ * v.co.dot(zz_) * 1.0 + out_ * v.co.dot(out_) * 0.6) * lump
    km = bpy.data.meshes.new('belt_knot'); kb.to_mesh(km); kb.free(); parts.append(km)
    TV = []; TF = []; NU, NV = 20, 8
    for iu in range(NU):
      a_ = 2 * np.pi * iu / NU; cc = kp + side_ * 0.011 - out_ * 0.004 + (zz_ * np.cos(a_) * 0.0165 + out_ * np.sin(a_) * 0.0085)
      rad = (zz_ * np.cos(a_) * 0.0165 + out_ * np.sin(a_) * 0.0085).normalized()
      for iv in range(NV):
        b_ = 2 * np.pi * iv / NV; TV.append(cc + (rad * np.cos(b_) * 0.0016 + side_ * np.sin(b_) * 0.0035))
    for iu in range(NU):
      for iv in range(NV): TF.append((iu * NV + iv, iu * NV + (iv + 1) % NV, ((iu + 1) % NU) * NV + (iv + 1) % NV, ((iu + 1) % NU) * NV + iv))
    wm_ = bpy.data.meshes.new('belt_wrap'); wm_.from_pydata([tuple(v) for v in TV], [], TF); wm_.update(); parts.append(wm_)
    for ti, (dx, ln, sw) in enumerate(((-0.010, 0.12, 1.0), (0.012, 0.09, -1.0))):
      F_ = np.linspace(0, 1, 12)
      pts = [kp + side_ * (dx * f + sw * 0.007 * np.sin(f * np.pi * 1.4)) + out_ * (0.005 - 0.004 * f) + _V((0, 0, -ln * f)) for f in F_]
      cu = bpy.data.curves.new('tail', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004; cu.bevel_resolution = 2; cu.use_fill_caps = True
      spl = cu.splines.new('POLY'); spl.points.add(len(pts) - 1)
      for i_, q in enumerate(pts): spl.points[i_].co = (q.x, q.y, q.z, 1); spl.points[i_].radius = 1.0 - 0.45 * i_ / (len(pts) - 1); spl.points[i_].tilt = sw * 0.6 * i_ / (len(pts) - 1)
      to = bpy.data.objects.new('tail', cu); bpy.context.scene.collection.objects.link(to); dg = bpy.context.evaluated_depsgraph_get()
      tm_ = bpy.data.meshes.new_from_object(to.evaluated_get(dg)); bpy.data.objects.remove(to)
      PA = np.array([[q.x, q.y, q.z] for q in pts]); ov_ = np.array(out_)
      for v in tm_.vertices:   # flatten to a strap: squash the offset from the centreline along the body normal
        c3 = np.array(v.co); j_ = int(np.argmin(np.linalg.norm(PA - c3, axis=1))); off = c3 - PA[j_]
        v.co = tuple(PA[j_] + off - ov_ * (off @ ov_) * 0.68)
      parts.append(tm_)
    for pi_, pm in enumerate(parts):
      pm.materials.append(mat)
      for p_ in pm.polygons: p_.use_smooth = True
      ul_ = pm.uv_layers[0] if len(pm.uv_layers) else pm.uv_layers.new(name='UVMap')
      for li_, lp_ in enumerate(pm.loops): ul_.data[li_].uv = (0.37 + (pm.vertices[lp_.vertex_index].co.z % 0.05) * 4, 0.125)   # mid-strap grain, not the worn rim
      po = bpy.data.objects.new('belt_pouch_belt_tie%d' % pi_, pm); bpy.context.scene.collection.objects.link(po)
      vg = po.vertex_groups.new(name='pelvis'); vg.add(list(range(len(pm.vertices))), 1.0, 'REPLACE')
      po.modifiers.new('arm', 'ARMATURE').object = arm; _mw = po.matrix_world.copy(); po.parent = arm; po.matrix_world = _mw
    tie_objs = [o for o in bpy.data.objects if o.name.startswith('belt_pouch_belt_tie')]   # one object with the strap (pose_idle drops meshes under 200 verts)
    if tie_objs:
      bpy.ops.object.select_all(action='DESELECT')
      for o in tie_objs + [bo]: o.select_set(True)
      bpy.context.view_layer.objects.active = bo; bpy.ops.object.join()
    print('DRESS belt built z', round(zc, 3), 'h', round(hh, 3), flush=True)
# BELT OUT (20 Dec: skirt/tunic slivers showed through the belt): belt parts pushed out along their normals
BP = float(E('DRESS_BELT_PUSH_MM', '0')) / 1000
if BP > 0:
  for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.startswith('belt_pouch_belt'):
      for v in o.data.vertices: v.co += v.normal * BP
      for p_ in o.data.polygons: p_.use_smooth = True   # faceted roll read as crumpled foil
      _bs = bmesh.new(); _bs.from_mesh(o.data)
      for _ in range(int(E('DRESS_BELT_SMOOTH', '6'))): bmesh.ops.smooth_vert(_bs, verts=list(_bs.verts), factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
      _bs.to_mesh(o.data); _bs.free()
      if hasattr(o.data, 'free_normals_split'): o.data.free_normals_split()
      try: bpy.context.view_layer.objects.active = o; bpy.ops.mesh.customdata_custom_splitnormals_clear()
      except Exception: pass
      o.data.update(); print('DRESS belt pushed', o.name, flush=True)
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
_TG = {}
def _thong_grain(rgb):
  key = tuple(round(x, 3) for x in rgb)
  if key in _TG: return _TG[key]
  from scipy.ndimage import gaussian_filter as _gf
  N = 1024; rng = np.random.default_rng(11)
  def fld(sig, ax=(1.0, 1.0)):   # tileable gaussian field (wrap)
    a = _gf(rng.standard_normal((N, N)), (sig * ax[0], sig * ax[1]), mode='wrap'); return (a - a.mean()) / (a.std() + 1e-9)
  low = fld(60); mid = fld(14); pore = fld(1.2); crease = np.abs(fld(10, (0.25, 1.6)))
  hgt = 0.55 * pore + 0.35 * mid - 0.9 * np.exp(-crease * 3.0)
  v = np.arange(N)[:, None] / N   # strap uses v 0..0.25 of the tile: worn edges near v 0 and 0.25
  ed = np.exp(-np.minimum(np.abs(v - 0.0), np.minimum(np.abs(v - 0.25), np.abs(v - 1.0))) / 0.012)
  shade = 1 + 0.13 * low + 0.06 * mid + 0.05 * pore - 0.10 * np.exp(-crease * 3.0) + 0.22 * ed
  col = np.clip(np.array(rgb)[None, None, :] * shade[..., None], 0, 1)
  gy, gx = np.gradient(hgt); st = 0.35; nz = np.ones_like(hgt); nn = np.stack([-gx * st, -gy * st, nz], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
  out = []
  for nm, arr in (('thong_grain_col', col), ('thong_grain_nrm', nn * 0.5 + 0.5)):
    im = bpy.data.images.new(nm, N, N, alpha=False); px = np.ones((N, N, 4), np.float32); px[..., :3] = arr
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = '/tmp/' + nm + '.png'; im.file_format = 'PNG'; im.save(); im.pack(); out.append(im)
  _TG[key] = tuple(out); return _TG[key]
SHOE_MATS = {m_.name for o_ in bpy.data.objects if o_.type == 'MESH' and o_.name.startswith('hide_shoes') for m_ in o_.data.materials if m_}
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
    rl.default_value = float(E('DRESS_THONG_ROUGH', '0.6'))
    nl = bs.inputs['Normal']   # its normal map lit up pale chips on the flat belt too
    for l in list(nl.links): nt.links.remove(l)
    if E('DRESS_THONG_GRAIN', '0') == '1' and not ('sinew' in m.name or 'stitch' in m.name):
      # v8w review: the belt read as untextured rubber. A tileable leather grain made here (colour mottle + pore
      # grain + soft creases, worn lighter edges along the strap's v rim) as colour + normal images: glTF keeps both.
      ci, ni = _thong_grain([(float(x) / 255) ** (1 / 1) for x in cc.split(',')])
      tc = nt.nodes.new('ShaderNodeTexImage'); tc.image = ci; nt.links.new(tc.outputs['Color'], bc)
      tn_ = nt.nodes.new('ShaderNodeTexImage'); tn_.image = ni; ni.colorspace_settings.name = 'Non-Color'
      nm_ = nt.nodes.new('ShaderNodeNormalMap'); nm_.inputs['Strength'].default_value = float(E('DRESS_THONG_NSTR', '0.8'))
      nt.links.new(tn_.outputs['Color'], nm_.inputs['Color']); nt.links.new(nm_.outputs['Normal'], nl)
    continue
  if PL and ('buckskin' in m.name or 'hide' in m.name):
    rgb = [(float(x) / 255) ** 2.2 for x in PL.split(',')]
    SHOE_M = m.name in SHOE_MATS and E('DRESS_SHOE_RGB', '')   # 21 Dec round 9: tunic-coloured felt-like moccasins -> own smoked shade, stronger grain
    if SHOE_M: rgb = [(float(x) / 255) ** 2.2 for x in E('DRESS_SHOE_RGB', '').split(',')]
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
      g = 1 + (g - 1) * float(E('DRESS_SHOE_GRAIN' if SHOE_M else 'DRESS_GRAIN', E('DRESS_GRAIN', '0.6')))   # soft grain around the plain colour
      gc = float(E('DRESS_GRAIN_CLIP', '0'))   # clip dark/bright blotches of the source image (a dark oval showed on the skirt hem)
      if gc > 0: g = np.clip(g, 1 - gc, 1 + gc)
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
    rl.default_value = float(E('DRESS_HIDE_ROUGH', E('DRESS_ROUGH', '0.62')) if 'hide' in m.name else E('DRESS_ROUGH', '0.62'))   # factory 21 Dec: leggings sheen read as tights
    if 'Sheen Weight' in bs.inputs and E('DRESS_HIDE_ROUGH', '') and 'hide' in m.name: bs.inputs['Sheen Weight'].default_value = 0.0
    for nd in nt.nodes:
      if nd.type == 'NORMAL_MAP': nd.inputs['Strength'].default_value = float(E('DRESS_SHOE_NMAP' if SHOE_M else 'DRESS_NMAP', E('DRESS_NMAP', '0.3')))
    if SHOE_M: rl.default_value = float(E('DRESS_SHOE_ROUGH', '0.62'))
    continue
  if bc.is_linked:
    src = bc.links[0].from_socket; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
    nt.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (TI[0], TI[1], TI[2], 1); nt.links.new(mx.outputs[2], bc)
for o in list(bpy.data.objects):   # helper meshes from any import (an Icosphere came in with the D body)
  if o.type == 'MESH' and o.name.split('.')[0] in ('Cube', 'Icosphere'): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('DRESS_DONE', OUT); os._exit(0)
