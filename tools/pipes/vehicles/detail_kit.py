# Car detail kit (13 Dec, asset thread). Real hatchbacks pasted into our exact field shot score -2.4..-3.2, ours -5.5;
# glass, paint colour and clearcoat each moved it < 0.5. What real cars have and ours lacked: number plates, a badge,
# a rear wiper, a grille with depth, crisp small parts. This kit builds those as real geometry (glTF keeps geometry;
# printed-only detail is lost in the atlas bake at car scale).
# Use inside vehicles/forms.py (exec'd by invent/craft.py: uses parts/_mat/feat when present) or standalone in Blender:
#   exec(open(KIT).read())
#   kit_plate(p, n, text=None, rear=False)        plate on the skin at point p, facing normal n (EU 520 x 110 mm)
#   kit_badge(p, n, r=0.035)                       chrome oval with an original raised wave mark (no brand)
#   kit_grille(p, n, w, h, style='mesh'|'slats') recessed frame + honeycomb mesh or horizontal slats, gloss black
#   kit_wiper(pivot, tip, n)                       parked wiper: pivot cap, tapered arm, blade with rubber
#   kit_on_skin(body, p_out, d)                    ray from p_out along d onto object 'body': (point, normal) or None
# Every function returns its objects (already linked, appended to parts when craft is running).
import bpy, bmesh, math, random as _kr
from mathutils import Vector as _KV, Matrix as _KM
_KIT_MATS = {}
def _kmat(name, col, rough, metal=0.0, coat=0.0):
  if '_mat' in globals() and 'M' in globals():   # craft: scanned-material helper, baked with the rest
    tex = 'metal_plate'
    return _mat('kit_' + name, None, tex, 3.0, metal=metal, target=col, contrast=0.0, rough=rough, smooth=True)
  if name not in _KIT_MATS:
    m = bpy.data.materials.new('kit_' + name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat
    _KIT_MATS[name] = m
  return _KIT_MATS[name]
def _klink(o, mat):
  bpy.context.collection.objects.link(o) if o.name not in bpy.context.collection.objects else None
  m = M[mat] if isinstance(mat, str) and 'M' in globals() and mat in M else mat
  if o.type == 'MESH': o.data.materials.clear(); o.data.materials.append(m)
  if 'parts' in globals(): parts.append(o)
  return o
def _kframe(p, n, up=_KV((0, 0, 1))):
  """matrix whose +X = n (outward), Z ~ up: plate/badge/grille are built facing +X in this frame"""
  x = _KV(n).normalized(); y = up.cross(x)
  if y.length < 1e-4: y = _KV((0, 1, 0))
  y.normalize(); z = x.cross(y).normalized()
  return _KM.Translation(_KV(p)) @ _KM((x, y, z)).transposed().to_4x4()
def _kbox(name, size, mat, bevel=0.0, seg=2):
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bmesh.ops.scale(bm, vec=_KV(size), verts=bm.verts)
  if bevel > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=seg, affect='EDGES')
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me)
  for f in me.polygons: f.use_smooth = True
  return _klink(o, mat)
def _ktext(name, s, size, depth, mat):
  cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.extrude = depth / 2; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
  cu.space_character = 1.15
  o = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(o)
  dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o)
  t = bpy.data.objects.new(name, me)
  return _klink(t, mat)
def _kplace(objs, M_):
  for o in objs: o.matrix_world = M_ @ o.matrix_world
  return objs
def kit_on_skin(body, p_out, d):
  from mathutils.bvhtree import BVHTree
  bv = BVHTree.FromObject(body, bpy.context.evaluated_depsgraph_get())
  ml = body.matrix_world; mi = ml.inverted(); h = bv.ray_cast(mi @ _KV(p_out), (mi.to_3x3() @ _KV(d)).normalized(), 5.0)
  if h[0] is None: return None
  return ml @ h[0], (ml.to_3x3() @ h[1]).normalized()
def _kchars(seed):
  r = _kr.Random(seed); L = 'ABCDEFGHJKLMNPRSTUVWXYZ'
  while True:
    s = '%s%s%d%d %s%s%s' % tuple([r.choice(L), r.choice(L), r.randint(0, 9), r.randint(1, 9)] + [r.choice(L) for _ in range(3)])
    if '13' not in s.replace(' ', ''): return s   # house rule: never 13
def kit_plate(p, n, text=None, rear=False, seed=7):
  """EU-size plate on a black holder: retro-reflective white (front) or yellow (rear) face, black embossed characters,
  thin black border, two screw heads. Original random registration (no real format checked)."""
  face = _kmat('plate_yellow' if rear else 'plate_white', (0.78, 0.62, 0.08) if rear else (0.8, 0.8, 0.78), 0.35)
  blk = _kmat('plate_black', (0.015, 0.015, 0.016), 0.4); hold = _kmat('plate_holder', (0.02, 0.02, 0.022), 0.6)
  scr = _kmat('plate_screw', (0.6, 0.6, 0.62), 0.3, metal=1.0)
  W, H = 0.52, 0.11; o = []
  o.append(_kbox('kit_plate_holder', (0.012, W + 0.02, H + 0.02), hold, bevel=0.003)); o[-1].location = (0.006, 0, 0)
  o.append(_kbox('kit_plate', (0.003, W, H), face, bevel=0.0015)); o[-1].location = (0.0135, 0, 0)
  for zz in (H / 2 - 0.004, -H / 2 + 0.004):   # border lines (embossed rim)
    b_ = _kbox('kit_plate_rim', (0.0016, W - 0.01, 0.0035), blk); b_.location = (0.0155, 0, zz); o.append(b_)
  for yy in (W / 2 - 0.004, -W / 2 + 0.004):
    b_ = _kbox('kit_plate_rim', (0.0016, 0.0035, H - 0.01), blk); b_.location = (0.0155, yy, 0); o.append(b_)
  t = _ktext('kit_plate_text', text or _kchars(seed), 0.072, 0.0016, blk)
  # glyphs are built in XY (reading +X, up +Y, depth Z): turn them to read along +Y, up +Z, raised along +X
  G_ = _KM(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
  xs = [v.co.x for v in t.data.vertices]; ys = [v.co.y for v in t.data.vertices]
  k = min(0.079 / max(max(ys) - min(ys), 1e-4), (W * 0.82) / max(max(xs) - min(xs), 1e-4))
  cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
  for v in t.data.vertices: v.co = _KV(((v.co.x - cx) * k, (v.co.y - cy) * k, v.co.z))
  o.append(t)
  for yy in (-0.17, 0.17):
    s_ = bpy.data.objects.new('kit_plate_screw', bpy.data.meshes.new('kit_scr')); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=6, radius=0.006)
    for v in bm.verts: v.co.x *= 0.35
    bm.to_mesh(s_.data); bm.free(); _klink(s_, scr); s_.location = (0.0155, yy, H / 2 - 0.012); o.append(s_)
  F_ = _kframe(p, n)
  for oo in o:
    oo.matrix_world = F_ @ (_KM.Translation((0.0158, 0, 0)) @ G_ if oo is t else _KM.Translation(oo.location))
  if 'feat' in globals(): feat('plate_rear' if rear else 'plate_front', 'part', _KV(p), tags=['number_plate'])
  return o
def kit_badge(p, n, r=0.035):
  """chrome oval with a raised original wave mark (no brand)"""
  ch = _kmat('badge_chrome', (0.75, 0.75, 0.76), 0.08, metal=1.0); dk = _kmat('badge_inlay', (0.02, 0.025, 0.035), 0.2)
  o = []
  bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=1.0)
  for v in bm.verts: v.co = _KV((0, v.co.x * r * 1.5, v.co.y * r))
  ext = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(0.005, 0, 0), verts=[e for e in ext['geom'] if isinstance(e, bmesh.types.BMVert)])
  me = bpy.data.meshes.new('kit_badge'); bm.to_mesh(me); bm.free(); ring_ = _klink(bpy.data.objects.new('kit_badge', me), ch); o.append(ring_)
  ins = _kbox('kit_badge_inlay', (0.002, r * 2.4, r * 1.5), dk, bevel=r * 0.5, seg=6); ins.location = (0.0055, 0, 0); o.append(ins)
  # wave mark: a bent bar across the inlay
  pts = [_KV((0.0075, -r * 1.05 + 2.1 * r * i / 16, 0.35 * r * math.sin(i / 16 * 2 * math.pi))) for i in range(17)]
  bm = bmesh.new()
  for a_, b_ in zip(pts, pts[1:]):
    c_ = bmesh.ops.create_cube(bm, size=1.0)['verts']; d_ = b_ - a_
    bmesh.ops.scale(bm, vec=(0.0025, d_.length * 1.15, 0.006), verts=c_)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=_KM.Rotation(math.atan2(d_.z, d_.y), 3, 'X'), verts=c_); bmesh.ops.translate(bm, vec=(a_ + b_) / 2, verts=c_)
  me = bpy.data.meshes.new('kit_badge_mark'); bm.to_mesh(me); bm.free(); o.append(_klink(bpy.data.objects.new('kit_badge_mark', me), ch))
  F_ = _kframe(p, n)
  for oo in o: oo.matrix_world = F_ @ _KM.Translation(oo.location)
  return o
def kit_grille(p, n, w, h, style='mesh', depth=0.04):
  """recessed grille: gloss-black surround frame, a dark recess, and a honeycomb mesh (hex cells ~22 mm) or slats"""
  gb = _kmat('grille_gloss', (0.012, 0.012, 0.013), 0.12, coat=1.0); rc = _kmat('grille_recess', (0.004, 0.004, 0.004), 0.8)
  o = []
  fr = 0.018
  for (yy, zz, sy, sz) in ((0, h / 2, w + 2 * fr, fr), (0, -h / 2, w + 2 * fr, fr), (w / 2, 0, fr, h), (-w / 2, 0, fr, h)):
    b_ = _kbox('kit_grille_frame', (0.012, sy, sz), gb, bevel=0.004, seg=2); b_.location = (0.0, yy, zz); o.append(b_)
  back = _kbox('kit_grille_back', (0.004, w, h), rc); back.location = (-depth, 0, 0); o.append(back)
  bm = bmesh.new()
  if style == 'slats':
    k = max(3, int(h / 0.028))
    for i in range(k):
      c_ = bmesh.ops.create_cube(bm, size=1.0)['verts']; bmesh.ops.scale(bm, vec=(0.022, w, 0.008), verts=c_)
      bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=_KM.Rotation(math.radians(-25), 3, 'Y'), verts=c_)
      bmesh.ops.translate(bm, vec=(-0.012, 0, -h / 2 + (i + 0.5) * h / k), verts=c_)
  else:   # honeycomb: hexagon rings (inner cut) on a staggered grid
    s = 0.022; dy = s * 1.5; dz = s * math.sqrt(3) / 2
    nz = int(h / dz); ny = int(w / dy)
    for j in range(nz):
      for i in range(ny):
        cy = -w / 2 + (i + 0.5) * dy; cz = -h / 2 + (j + 0.5) * dz + (dz / 2 if i % 2 else 0)
        if abs(cz) > h / 2 - s * 0.45: continue
        ring = []
        for a_ in range(6):
          ang = math.radians(60 * a_)
          for rr in (s * 0.5, s * 0.36):
            ring.append(bm.verts.new((-0.006, cy + rr * math.cos(ang), cz + rr * math.sin(ang))))
        for a_ in range(6):
          o0, i0, o1, i1 = ring[2 * a_], ring[2 * a_ + 1], ring[(2 * a_ + 2) % 12], ring[(2 * a_ + 3) % 12]
          bm.faces.new((o0, o1, i1, i0))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    r_ = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); bmesh.ops.translate(bm, vec=(-0.012, 0, 0), verts=[e for e in r_['geom'] if isinstance(e, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  me = bpy.data.meshes.new('kit_grille_mesh'); bm.to_mesh(me); bm.free(); o.append(_klink(bpy.data.objects.new('kit_grille_mesh', me), gb))
  F_ = _kframe(p, n)
  for oo in o: oo.matrix_world = F_ @ _KM.Translation(oo.location)
  if 'feat' in globals(): feat('grille', 'part', _KV(p), tags=['grille'])
  return o
def kit_wiper(pivot, tip, n):
  """parked wiper lying on the glass: pivot cap, flat tapered arm, blade carrier with a rubber edge"""
  bk = _kmat('wiper_black', (0.012, 0.012, 0.013), 0.45); rb = _kmat('wiper_rubber', (0.008, 0.008, 0.008), 0.7)
  pivot, tip, n = _KV(pivot), _KV(tip), _KV(n).normalized(); d = tip - pivot; L = d.length; x = d.normalized(); z = n; y = z.cross(x).normalized(); z = x.cross(y)
  R_ = _KM((x, y, z)).transposed().to_4x4(); o = []
  cap = bpy.data.objects.new('kit_wiper_cap', bpy.data.meshes.new('kwc')); bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=0.018, radius2=0.012, depth=0.02); bm.to_mesh(cap.data); bm.free()
  _klink(cap, bk); cap.matrix_world = _KM.Translation(pivot + n * 0.01) @ R_; o.append(cap)
  arm = bpy.data.objects.new('kit_wiper_arm', bpy.data.meshes.new('kwa')); bm = bmesh.new()
  for i in range(2):
    t = i; w_ = 0.014 * (1 - 0.45 * t)
    for s_ in (-1, 1):
      for h_ in (0, 0.006): bm.verts.new((L * 0.42 * t, s_ * w_ / 2, h_ + 0.012 * (1 - t)))
  bm.verts.ensure_lookup_table(); v = bm.verts
  for f in ((0, 2, 6, 4), (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6), (0, 1, 3, 2), (4, 6, 7, 5)): bm.faces.new([v[k] for k in f])
  bm.to_mesh(arm.data); bm.free(); _klink(arm, bk); arm.matrix_world = _KM.Translation(pivot + n * 0.004) @ R_; o.append(arm)
  bl = _kbox('kit_wiper_blade', (L * 0.62, 0.012, 0.012), bk, bevel=0.002); bl.matrix_world = _KM.Translation(pivot + x * (L * 0.62) + n * 0.008) @ R_; o.append(bl)
  ru = _kbox('kit_wiper_rubber', (L * 0.62, 0.004, 0.006), rb); ru.matrix_world = _KM.Translation(pivot + x * (L * 0.62) + n * 0.002) @ R_; o.append(ru)
  for oo in o: oo.data.update()
  if 'feat' in globals(): feat('wiper_rear', 'control', pivot, tags=['wipers'])
  return o
