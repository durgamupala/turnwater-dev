# carparts.py (Duet b3 car realism, 15 Dec): the parts that made the hatchback read as a graphic, rebuilt as a real car's.
# exec'd into forms' globals by hatchback(); each part has its own fit flag (on by default, 0 = the old build):
#   lamp_units   head and tail lamps set INTO the skin: a pocket cut in the body, a clear (or red) lens that is the cut-out
#                skin itself (so it follows the body's curve and sits flush), a dark bucket behind with chrome reflector
#                bowls, projector lenses, a hooked daytime-running strip, an amber indicator; tail lamps with a red light
#                guide and a reverse cup. The old lamps were thin sheets laid on the paint: a slit with no depth.
#   intake_open  the lower intake and the slot under the bonnet are holes with a diamond mesh 2.5 cm behind the skin and a
#                dark radiator face behind that (the old intake was a flat black board 4 cm proud of the bumper).
#   flush_bumper no body-colour slab bumper sheet (3.6 cm proud, with a hard ledge on top); a shut line across the front, a
#                black lip under the nose, a dark diffuser and red reflectors at the back.
#   plates       blank plates (no characters, no badge): front on a black bracket over the intake, rear on the tailgate,
#                with a gloss-black garnish across the tailgate joining the tail lamps.
#   exhaust      a tailpipe with a sooty bore under the rear bumper and a silencer under the floor.
#   mirror_shape a sculpted mirror cap (rounded, flat underside) with a mirror glass on its back, not a bevelled box.
from mathutils.bvhtree import BVHTree as _CB


def cp_on(k): return int(F.get(k, 1)) != 0


def cp_offset(poly, d):
  """offset a simple outline [(y, z)] by d (+ out, - in) along its corner bisectors"""
  ar_ = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
  if ar_ < 0: poly = poly[::-1]
  out = []
  for i in range(len(poly)):
    a_, b_, c_ = V3((*poly[i - 1], 0)), V3((*poly[i], 0)), V3((*poly[(i + 1) % len(poly)], 0))
    e1, e2 = (b_ - a_).normalized(), (c_ - b_).normalized(); n1, n2 = V3((e1.y, -e1.x, 0)), V3((e2.y, -e2.x, 0))
    k_ = (n1 + n2) * (d / max(0.2, 1 + n1.dot(n2))); out.append((b_.x + k_.x, b_.y + k_.y))
  return out


def cp_dense(poly, step=0.025):
  """the outline with extra points so no edge is longer than step (a bucket rim that follows a curved skin)"""
  out = []
  for i in range(len(poly)):
    a_, b_ = poly[i], poly[(i + 1) % len(poly)]; n_ = max(1, int(math.hypot(b_[0] - a_[0], b_[1] - a_[1]) / step))
    out += [(a_[0] + (b_[0] - a_[0]) * k / n_, a_[1] + (b_[1] - a_[1]) * k / n_) for k in range(n_)]
  return out


def cp_xprism(poly, x0, x1, name='cp_cut'):
  """outline [(y, z)] swept along x from x0 to x1: a closed cutter"""
  bm = bmesh.new(); a = [bm.verts.new(V3((x0, y, z))) for y, z in poly]; b = [bm.verts.new(V3((x1, y, z))) for y, z in poly]; n = len(poly)
  for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
  bm.faces.new(a); bm.faces.new(b[::-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o


class CpSkin:
  """ray hits on the uncut body from the front (front=True) or the back"""
  def __init__(s, body): s.bv = _CB.FromObject(body, bpy.context.evaluated_depsgraph_get())
  def hit(s, y, z, front):
    sx = 1 if front else -1; h = s.bv.ray_cast(V3((sx * 6.0, y, z)), V3((-sx, 0, 0)), 12.0)
    return (h[0], h[1]) if h[0] is not None else (None, None)
  def x(s, y, z, front, dflt):
    p, _ = s.hit(y, z, front); return p.x if p is not None else dflt


def cp_bucket(sk, poly, front, depth, mat, grow=0.004):
  """a lamp bucket behind a pocket: rim just inside the outer skin along the outline (grown by grow, so it hides in the
  skin's wall), walls back to a flat back depth behind the deepest rim point"""
  sx = 1 if front else -1; P = cp_dense(cp_offset(poly, grow)); rim = []
  for y, z in P:
    x_ = sk.x(y, z, front, None)
    if x_ is None: x_ = sk.x(y * 0.97, z, front, 0.0)
    rim.append(V3((x_ - sx * 0.005, y, z)))
  xb_ = (min(p_.x for p_ in rim) - depth) if front else (max(p_.x for p_ in rim) + depth)
  bm = bmesh.new(); a = [bm.verts.new(p_) for p_ in rim]; b = [bm.verts.new(V3((xb_, p_.y, p_.z))) for p_ in rim]; n = len(rim)
  for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
  bm.faces.new(b[::-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  for f_ in bm.faces: f_.normal_flip()   # seen from inside the pocket
  me = bpy.data.meshes.new('lamp_bucket'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('lamp_bucket', me); bpy.context.collection.objects.link(o)
  log_uv(o); finish(o, mat); return xb_


def cp_xprisms(polys, name='cp_cut'):
  """several outlines [(poly, x0, x1)] swept along x, in one cutter (one exact cut: a second cut beside a first lost the body)"""
  os_ = [cp_xprism(p_, x0, x1, name) for p_, x0, x1 in polys]
  if len(os_) > 1:
    bpy.ops.object.select_all(action='DESELECT')
    for o_ in os_: o_.select_set(True)
    bpy.context.view_layer.objects.active = os_[0]; bpy.ops.object.join()
  return os_[0]


def cp_pockets(body, front, rear, lens_f, lens_r):
  """cut every lamp pocket out of the body in ONE exact cut; the cut-out skin, inset 3 mm, becomes the lens (flush, it
  follows the body's curve): one lens object for the front lamps, one for the rear. front / rear = [(poly, x0, x1)]"""
  for lst, m_, nm_ in ((front, lens_f, 'lens_front'), (rear, lens_r, 'lens_rear')):
    if not lst: continue
    ln = body.copy(); ln.data = body.data.copy(); ln.name = nm_; bpy.context.collection.objects.link(ln)
    for md_ in list(ln.modifiers): ln.modifiers.remove(md_)
    _cut(ln, cp_xprisms([(cp_offset(p_, -0.003), x0, x1) for p_, x0, x1 in lst]), 'INTERSECT', True)
    ln.data.materials.clear(); finish(ln, m_); print('CP_LENS', nm_, len(ln.data.polygons))
  n0_ = len(body.data.polygons); _cut(body, cp_xprisms(front + rear), 'DIFFERENCE', True)
  print('CP_POCKETS', n0_, len(body.data.polygons))


def cp_polyline(pts, r, mat, sides=8):
  for a_, b_ in zip(pts[:-1], pts[1:]): sbar(a_, b_, r, mat, sides=sides)
  for p_ in pts[1:-1]: sbar(p_ - V3((0.0, 0.0, r * 0.5)), p_ + V3((0.0, 0.0, r * 0.5)), r, mat, sides=sides)   # round the knees


def cp_head_lamp(body, sk, sgn, yi, yo, mats):
  """original design: a lamp that sweeps up toward the corner, its top edge raked; two projector modules in chrome
  bowls, a daytime strip hooked along the bottom and up the outer edge, an amber indicator at the inner end"""
  smoke_, chrome_, lensc, led_, amber_, black_ = mats
  u = lambda t: yi + (yo - yi) * t   # 0 inner .. 1 outer (signed y)
  # 18 Dec: spec lamp_dz / lamp_h move and stretch the lamp about its bottom (a higher, blunter nose left it small and low)
  dz_, hh_ = float(F.get('lamp_dz', 0.0)), float(F.get('lamp_h', 1.0)); Z = lambda z: 0.605 + dz_ + (z - 0.605) * hh_
  poly = [(u(0.0), Z(0.618)), (u(0.55), Z(0.605)), (u(1.0), Z(0.612)), (u(1.0), Z(0.735)), (u(0.62), Z(0.712)), (u(0.0), Z(0.668))]
  xs = [sk.x(y, z, True, 1.9) for y, z in poly]; lo, hi = min(xs) - 0.07, max(xs) + 0.1   # just through the shell: deeper, it met the nose's folded inner skin and the exact cut failed
  cp_bucket(sk, poly, True, 0.085, smoke_)
  ax = V3((1, 0, 0))
  for t_, rr_ in ((0.34, 0.027), (0.7, 0.031)):   # projector modules: chrome bowl, black bezel, glass condenser lens
    y_ = u(t_); z_ = Z(0.645 + 0.02 * t_); xs_ = sk.x(y_, z_, True, 1.9) - 0.03; c_ = V3((xs_, y_, z_))
    turned(c_, ax, [(0.0, -0.055), (rr_ * 0.55, -0.05), (rr_ * 0.9, -0.03), (rr_ * 1.12, -0.004), (rr_ * 1.18, 0.0)], chrome_, seg=24, cap1=False)
    turned(c_, ax, [(rr_ * 1.2, -0.002), (rr_ * 1.2, 0.006), (rr_ * 0.82, 0.008), (rr_ * 0.82, -0.002)], black_, seg=24, closed=True)
    turned(c_ + ax * 0.002, ax, [(rr_ * 0.8, 0.0), (rr_ * 0.6, 0.009), (rr_ * 0.3, 0.014), (0.0, 0.015)], lensc, seg=24)
  drl = [(u(0.05), Z(0.627)), (u(0.55), Z(0.616)), (u(0.93), Z(0.623)), (u(0.94), Z(0.712))]   # hooked daytime strip
  cp_polyline([V3((sk.x(y, z, True, 1.9) - 0.016, y, z)) for y, z in drl], 0.0045, led_)
  yA, yB = u(0.03), u(0.16); zA, zB = Z(0.64), Z(0.662)   # amber indicator block at the inner end
  xm_ = sk.x((yA + yB) / 2, (zA + zB) / 2, True, 1.9) - 0.022
  panel(V3((xm_, (yA + yB) / 2, (zA + zB) / 2)), (0.012, abs(yB - yA), zB - zA), amber_, bevel=0.3)
  return (poly, lo, hi)


def cp_tail_lamp(body, sk, sgn, yi, yo, mats):
  """original design: a tall corner lamp with a C-shaped red light guide round a chrome reverse cup"""
  smoke_, chrome_, redc, guide_, white_, amber_ = mats
  u = lambda t: yi + (yo - yi) * t
  poly = [(u(0.0), 0.79), (u(1.0), 0.775), (u(1.0), 0.965), (u(0.0), 0.955)]
  xs = [sk.x(y, z, False, -1.95) for y, z in poly]; lo, hi = min(xs) - 0.1, max(xs) + 0.07
  cp_bucket(sk, poly, False, 0.08, chrome_)   # silver inside, as real tail lamps: through dark bucket the red lens read black
  g = [(u(0.92), 0.94), (u(0.1), 0.94), (u(0.06), 0.87), (u(0.1), 0.80), (u(0.92), 0.795)]   # C-shaped light guide
  cp_polyline([V3((sk.x(y, z, False, -1.95) + 0.018, y, z)) for y, z in g], 0.0065, guide_)
  ax = V3((-1, 0, 0))
  for t_, z_, m_ in ((0.55, 0.868, white_), (0.82, 0.868, amber_)):   # reverse and indicator cups
    y_ = u(t_); c_ = V3((sk.x(y_, z_, False, -1.95) + 0.028, y_, z_))
    turned(c_, ax, [(0.0, -0.045), (0.012, -0.04), (0.022, -0.02), (0.027, 0.0)], chrome_, seg=20, cap1=False)
    sbar(c_ - ax * 0.03, c_ - ax * 0.018, 0.007, m_, sides=10)
  return (poly, lo, hi)


def cp_diamond(c, w, h, mat, pitch=0.034, bar=0.0045, depth=0.007):
  """a diamond mesh grille in the y-z plane centred at c: two sets of crossing bars 45 deg, the second 4 mm behind"""
  bm = bmesh.new(); L = math.hypot(w, h) + 0.1; n = int((w + h) / pitch) + 2
  for k, (sg, dx) in enumerate(((1, 0.0), (-1, -0.004))):
    for i in range(-n, n + 1):
      cy = i * pitch / math.sqrt(2) * 2
      v_ = bmesh.ops.create_cube(bm, size=1.0)['verts']; bmesh.ops.scale(bm, vec=(depth, bar, L), verts=v_)
      bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=mathutils.Matrix.Rotation(math.radians(45 * sg), 3, 'X'), verts=v_)
      bmesh.ops.translate(bm, vec=(dx, cy, 0), verts=v_)
  # keep only what lies in the w x h window (the frame and the skin hide the bar ends)
  geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
  for pl_co, pl_no in (((0, w / 2, 0), (0, 1, 0)), ((0, -w / 2, 0), (0, -1, 0)), ((0, 0, h / 2), (0, 0, 1)), ((0, 0, -h / 2), (0, 0, -1))):
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=pl_co, plane_no=pl_no, clear_outer=True)
  bmesh.ops.translate(bm, vec=c, verts=bm.verts)
  me = bpy.data.meshes.new('grille_mesh'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('grille_mesh', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def cp_intake(body, sk, poly, mesh_m, back_m):
  """an open intake: the hole, a diamond mesh 2.5 cm behind the skin, a dark radiator face behind that"""
  ys = [y for y, z in poly]; zs = [z for y, z in poly]; yc, zc = (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2
  w, h = max(ys) - min(ys), max(zs) - min(zs)
  xf = min(sk.x(y, z, True, 2.0) for y, z in poly); xs = max(sk.x(y, z, True, 2.0) for y, z in poly)
  _cut(body, cp_xprism(poly, xf - 0.2, xs + 0.3), 'DIFFERENCE')
  cp_diamond(V3((xf - 0.026, yc, zc)), w + 0.02, h + 0.02, mesh_m)
  panel(V3((xf - 0.11, yc, zc)), (0.02, w + 0.06, h + 0.05), back_m, bevel=0.1)


def cp_plate(p, nrm, plate_m, back_m, w=0.52, h=0.11, standoff=0.03):
  """a blank plate (no characters) on a black bracket; p on the skin, nrm the outward normal (in the x-z plane)"""
  pitch = math.atan2(-nrm.z, abs(nrm.x)) * (1 if nrm.x > 0 else -1); sx = 1 if nrm.x > 0 else -1
  o1 = panel(p + nrm * ((standoff - 0.028) * 0.5), (standoff + 0.028, w + 0.016, h + 0.016), back_m, pitch=pitch, bevel=0.15)   # bracket from inside the skin (or back to the intake mesh)
  o2 = panel(p + nrm * (standoff + 0.003), (0.006, w, h), plate_m, pitch=pitch, bevel=0.2)
  return [o1, o2]


def cp_mirror(mp_, sgn, paint_m, glass_m, base_m):
  """a sculpted door mirror: a rounded cap, wider outboard, flat underneath, the glass on its back; a black sail at the door"""
  c_ = mp_ + V3((0.0, sgn * 0.03, 0.005))
  bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0, location=c_); o = bpy.context.object
  o.scale = (0.075, 0.095, 0.07); bpy.ops.object.transform_apply(scale=True)
  me = o.data
  for v in me.vertices:   # wider and taller outboard, a little swept back at the tip (transform_apply moved the verts to world)
    d_ = v.co - c_; t = max(0.0, (d_.y * sgn) / 0.095); v.co.z = c_.z + d_.z * (1.0 + 0.18 * t); v.co.x -= 0.02 * t * t
  log_uv(o); finish(o, paint_m)
  box_cut(o, (c_.x - 0.2, c_.y - 0.3, c_.z - 0.3), (c_.x - 0.018, c_.y + 0.3, c_.z + 0.3))     # the back, flat, for the glass
  box_cut(o, (c_.x - 0.3, c_.y - 0.3, c_.z - 0.3), (c_.x + 0.3, c_.y + 0.3, c_.z - 0.048))     # flat underside
  gl = []
  bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.0, depth=0.0115, location=c_ + V3((-0.01775, 0.0, -0.002)), rotation=(0, math.pi / 2, 0))   # set 6 mm into the cap, 5.5 mm proud
  g = bpy.context.object; g.scale = (0.052, 0.08, 1.0); bpy.ops.object.transform_apply(scale=True, rotation=True)
  log_uv(g); finish(g, glass_m); gl.append(g)
  s_ = panel(mp_ + V3((0.01, -sgn * 0.06, -0.012)), (0.09, 0.05, 0.075), base_m, bevel=0.35)
  return [o, g, s_]
