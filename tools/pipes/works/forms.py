# Infrastructure and machines pipeline, forms (run inside invent/craft.py, which supplies bar/lash/jitter/grain_uv/
# finish/block/parts/USE/FEAT/M/F/rnd/img and bakes the result). The vehicles' part helpers (tube, ring, panel,
# open_vessel, _mat, feat, log_uv) are loaded from vehicles/forms.py without its form dispatch, so both pipelines use
# the same hand-made parts and scans.
#
# Every form builds the thing the way people of its era built it, to real proportions, AND declares how it works:
#   MOVERS  - parts that move in use (a windlass drum and crank turn, a bucket goes down the shaft, a flywheel spins).
#             Each is a list of regions (cylinders/boxes) in the build frame; works/fit_works.py cuts those faces out as
#             their own glTF nodes with a pivot and axis, and sweeps them to check they move clear of the rest.
#   MASSES  - every part's closed volume and its material's density, so the gate can weigh the whole thing and the
#             rotating parts (flywheel inertia) from what was really built.
#   USE / FEAT - where people use it and its working features (as in vehicles).
# The sidecar RAW.works.json holds movers + masses in box fractions (the same frame trick as features.json).
#
# Forms:
#   log_bridge   - era I: two felled logs laid over a ditch on dry-stone cribs, a deck of poles across them (some
#                  lashed), a step stone at each end
#   well_windlass - era II: a dry-stone well head round a dark shaft, two hewn posts carrying a log drum with a wooden
#                  crank, a fibre rope wound on the drum down to a stave bucket resting on the wall
#   kick_wheel   - era II: a potter's kick wheel: a heavy stone flywheel at the floor on a vertical oak shaft with a
#                  wheelhead on top, held in an oak frame by a bearing block, a plank seat for the potter, clay and tools
# Frame while building: x along the length, z up, ground at z = 0.
import bpy, bmesh, math, mathutils, json, os
from mathutils import Vector as V3, Matrix
_VEHF = VEH   # craft.py's path to vehicles/forms.py
_src = open(_VEHF).read()
exec(compile(_src[:_src.rindex("\n{'travois'")], _VEHF, 'exec'))   # helpers only, not the vehicles' dispatch

MOVERS = []   # dicts: name, motion (rotate|slide), axis, pivot, regions [{'cyl': [p0, p1], 'r': r} | {'box': [lo, hi]}], use, reach_from
# Rig (works/rig.py, duet 12 Dec): how the moving parts drive each other, so the game turns one thing and the rest follows
#   couple={'to': driver, 'kind': ...} on a follower mover:
#     gear   - a lantern/pinion turned by the driver's cogs: |ratio| = cogs / staves; rig.py finds the turning sense where
#              the two meshes meet and sweeps them together (a wrong ratio or phase shows as cogs through staves)
#     rope   - a slide hung on rope from the driver's drum (driver declares rope={'r', 'leave_at', 'toward_at'}): offset
#              along the follower's axis = sign x rope paid out; after_leg: hand-moved path legs come first (windlass)
#     sheave - a pulley the rope runs over: turns by rope speed / r, sense from at/toward_at (where the rope runs on it)
#     slider_crank - a crosshead driven by a crank pin (pin_at) through a rigid rod: exact rod-length law
#     lever  - a rod lifted by a point (at) on a swinging handle: follows that point's travel along the rod's axis
#     rocker - a beam rocked by a crank pin (pin_at) through a rigid coupler to its own pin (at): exact four-bar law
#              (rig_math.rocker); rig.py resolves drivers before followers, so crank -> beam -> lever rod chains work
#   parent='body': the mover rides on another mover (post mill sails and stones turn with the body)
#   whole=True: take whole loose parts (islands) that sit mostly in the regions, not single faces (a sheave under its rope)
# LINKS - parts carried between two points that move apart (a rope paying out, a connecting rod, bellows leather): cut
#   out as their own nodes before the movers (loose parts lying wholly inside the regions), local +Z from a to b at rest. kind rope (stretches), rigid
#   (keeps its length: a length change is a rig failure), fold (leather between a fixed board and a hinged one).
LINKS = []
def link(name, regions, a, b, kind, **kw):
  """a, b: (mover name or None for the fixed frame, point in the build frame)"""
  LINKS.append(dict(name=name, regions=regions, a=[a[0], V3(a[1])], b=[b[0], V3(b[1]) if b[1] is not None else None], kind=kind, **kw))
MASSES = []   # (part object, density) filled by _weigh()
DENS = {k: v.get('density', 700) for k, v in (E.get('materials') or {}).items()}

def mover(name, motion, axis, pivot, regions, use, reach_from=None, **kw):
  MOVERS.append(dict(name=name, motion=motion, axis=list(V3(axis).normalized()), pivot=V3(pivot), regions=regions, use=use, reach_from=reach_from, **kw))

def cyl_r(p0, p1, r): return {'cyl': [V3(p0), V3(p1)], 'r': r}
def box_r(lo, hi): return {'box': [V3(lo), V3(hi)]}

# field stone as real dry-stone walls show it: grey-brown, each stone a little different, the lowest course greened by
# moss; mean linear albedo 0.2-0.27 (pale stone > 0.45 blows out in field shots, LESSONS; craft's granite tint read
# as pale cut blocks on the first well, 11 Dec)
FIELD = [_mat('field_a', None, 'rock_boulder_dry', 0.9, target=(0.25, 0.23, 0.20)), _mat('field_b', None, 'rock_face_03', 1.2, target=(0.21, 0.20, 0.18)),
         _mat('field_c', None, 'rock_boulder_dry', 0.9, target=(0.27, 0.24, 0.19)), _mat('field_d', None, 'rock_face_03', 1.2, target=(0.18, 0.17, 0.15))]
MOSS = _mat('field_moss', None, 'mossy_rock', 1.0, target=(0.16, 0.165, 0.125), contrast=0.8)
# hazel rods for wattle: smooth grey-brown bark (bark scan greyed to the rods' own colour, fine scale)
_mat('hazel', None, 'bark_brown_02', 6.0, target=(0.16, 0.12, 0.085), contrast=0.8); _mat('hazel_b', None, 'bark_brown_02', 6.0, target=(0.12, 0.10, 0.075), contrast=0.8)
_mat('wattle_stake', None, 'bark_brown_02', 4.0, target=(0.12, 0.10, 0.08), contrast=0.8); _mat('wattle_post', None, 'bark_brown_02', 3.0, target=(0.10, 0.085, 0.07), contrast=0.85)   # 13 Dec CPU pre-check: pine_log/oak_log posts read as smooth yellow poles (realness -4.7): barked, darker
_mat('gate_oak_grey', None, 'rough_wood', 3.0, target=(0.17, 0.15, 0.12), contrast=0.8)
_mat('deck_pole', None, 'rough_wood', 3.0, target=(0.19, 0.145, 0.1), contrast=0.8)   # 14 Dec: log bridge deck poles, weathered but still warm on top (gate_oak_grey tops read grey: top check 0.03 sat)   # a field gate's frame, weathered silver-brown, not fresh orange oak
_mat('wattle_rod', None, 'bark_brown_02', 6.0, target=(0.29, 0.235, 0.17), contrast=0.85); _mat('wattle_rod_b', None, 'bark_brown_02', 6.0, target=(0.235, 0.195, 0.145), contrast=0.85)   # 13 Dec CPU pre-check: hazel rods made the fence luma 0.10 vs real 0.18 (dry, sun-faded withies)
def stone(c, size, yaw=0.0, mat=None, round_=0.08):
  """one rough field stone (craft.block, faceted, canted) with its centre at c (x, y) sitting on z = c.z"""
  # built in bmesh with no operators: craft.block's edit-mode ops sometimes hit another active object (11 Dec: bridge
  # crib stones came out unsubdivided and turned about the WORLD origin, 1.8 m off the bridge)
  mat = mat or (MOSS if c[2] < 0.05 and rnd.random() < 0.45 else rnd.choice(FIELD))
  lx, ly, lz = size; m_ = min(size); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  for v in bm.verts: v.co = V3((v.co.x * lx, v.co.y * ly, v.co.z * lz))
  bmesh.ops.bevel(bm, geom=bm.edges[:], offset=m_ * round_, segments=1, affect='EDGES')
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
  ph = V3((rnd.uniform(0, 50), rnd.uniform(0, 50), rnd.uniform(0, 50)))
  for v in bm.verts:   # faceted field stone: cellular dents and ridges, a little uneven bulge, no pillow
    n_ = v.co.normalized(); cell = mathutils.noise.cell(v.co / (m_ * 0.9) + ph) - 0.5
    v.co += n_ * (cell * m_ * 0.12 + mathutils.noise.noise(v.co * 4 / m_ + ph) * m_ * 0.04)
  R_ = Matrix.Rotation(yaw + rnd.uniform(-.04, .04), 4, 'Z') @ Matrix.Rotation(rnd.uniform(-.035, .035), 4, 'X') @ Matrix.Rotation(rnd.uniform(-.035, .035), 4, 'Y')
  bm.transform(Matrix.Translation(V3((c[0], c[1], c[2] + lz / 2))) @ R_)
  for v in bm.verts:   # a settled bed face: real stones bear flat on what they sit on (world_rules: a noisy underside
    if v.co.z < c[2] + lz * 0.06: v.co.z = c[2]   # touched the ground at 6 points and the bridge 'tipped at 2.8 deg')
  me = bpy.data.meshes.new('stone'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('stone', me); bpy.context.collection.objects.link(o)
  uvl = me.uv_layers.new(name='src'); ou, ov = rnd.random(), rnd.random()
  for p in me.polygons:
    ax = max(range(3), key=lambda k: abs(p.normal[k]))
    for li in p.loop_indices:
      co = me.vertices[me.loops[li].vertex_index].co
      uvl.data[li].uv = (ou + (co.y if ax == 0 else co.x), ov + (co.y if ax == 2 else co.z))
  return finish(o, mat)


def bore(o, p0, p1, r):
  """drill a round hole (bearing, eye) through a built part along p0 -> p1 (world_rules: a journal turning in a post
  needs the post's hole, or the shaft is a solid inside a solid)"""
  p0, p1 = V3(p0), V3(p1); d = p1 - p0
  bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=d.length, location=(p0 + p1) / 2)
  cu = bpy.context.object; cu.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.context.view_layer.update()
  _cut_uv(o, cu); return o

def _cut_uv(o, cu, op='DIFFERENCE'):
  """boolean cut whose new walls get UVs: the walls take the cutter's UVs, so the cutter gets the part's metre box
  projection under the part's UV layer name, or the walls come out with collapsed UVs (one texel) and glb_audit
  'uvstretch' fails their neighbours (13 Dec: pump drill bar 20%, bow/hand drill sockets and notches, fire plough)"""
  if o.data.uv_layers:
    if not cu.data.uv_layers: cu.data.uv_layers.new()
    st_ = rnd.getstate(); log_uv(cu); rnd.setstate(st_); cu.data.uv_layers[0].name = o.data.uv_layers[0].name   # log_uv draws random offsets: keep the build's random stream (jitter) unchanged
  _cut(o, cu, op)

def disc(c, R, t, mat, seg=48, axis='z', hole=0.0):
  """a turned or dressed disc (flywheel, wheelhead) centred at c, axis along z (or y), optionally with a shaft hole"""
  bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=R, radius2=R, depth=t)
  if axis == 'y':
    for v in bm.verts: v.co = V3((v.co.x, v.co.z, v.co.y))
  for v in bm.verts: v.co += V3(c)
  me = bpy.data.meshes.new('disc'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('disc', me); bpy.context.collection.objects.link(o)
  md = o.modifiers.new('bv', 'BEVEL'); md.width = min(t, R) * 0.12; md.segments = 2
  bpy.context.view_layer.objects.active = o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='bv')
  me.uv_layers.new(); log_uv(o); jitter(o, min(t, R) * 0.04); return finish(o, mat)


# ------------------------------------------------------------------------------------------------ barked roundwood
# Logs, stakes and posts as real roundwood (b2 15 Dec: the wattle fence and log bridge passed one view but failed the
# 3-view median: smooth even tubes read as turned poles). Bark is modelled, not painted: furrowed plates (pine) or a
# smooth skin (hazel), patches where it has fallen away showing grey sapwood a bark's thickness lower, drying checks
# running along a slightly spiral grain, and ends as the tool left them (stone axe: a faceted blunt cone; billhook: one
# slanting cut), in a paler end-grain material.
_mat('log_bark', None, 'bark_brown_02', 2.4, target=(0.115, 0.095, 0.075), contrast=0.9)   # pine bark on an old felled log
_mat('log_wood', None, 'rough_wood', 2.0, target=(0.20, 0.18, 0.155), contrast=0.8)   # where the bark fell away: sun-greyed sapwood
_mat('log_end', None, 'rough_wood', 3.5, target=(0.25, 0.21, 0.16), contrast=0.65)   # axe-cut end grain, paler and warmer than the sides
_mat('stake_cut', None, 'rough_wood', 5.0, target=(0.27, 0.235, 0.185), contrast=0.6)   # a billhook cut on a stake head, greyed by weather

def roundwood(pts, radius, bark, wood=None, end=None, seg=24, ridge=0.08, ridge_scale=(0.035, 0.12), bark_t=0.0, peel=0.0, peel_up=0.0,
              cracks=(), spiral=0.0, ends=('flat', 'flat'), chop=0.55, slant=0.5, slant_az=0.0, rim=0.06, flat_top=None):
  """a piece of roundwood along a dense polyline pts. radius(s, L) -> r at arc length s of total L (taper, butt flare).
  ridge: depth of the bark furrows as a share of r (ridge_scale: plate width, plate length in m); peel: share of the
  surface where bark has fallen away (inset bark_t, material wood), peel_up biases that to the upper side;
  cracks: [(angle, s0, s1, depth)] drying checks (angle 0 = up); spiral: grain twist rad/m; ends: 'flat' | 'chop'
  (stone-axe faceted cone, length chop x r) | 'slant' (one cut at slant rad, facing slant_az); rim: bark rim share of r
  on a cut end; flat_top: a z above which the piece is adzed level (hewn faces take wood). Returns the part
  (materials bark, wood, end)."""
  import numpy as _np
  wood = wood or bark; end = end or wood
  n = len(pts); S_ = [0.0]
  for i in range(1, n): S_.append(S_[-1] + (pts[i] - pts[i - 1]).length)
  Lt = S_[-1]; ph = V3((rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90))); ph2 = V3((rnd.uniform(0, 90), rnd.uniform(0, 90), rnd.uniform(0, 90)))
  r_mean = sum(radius(s, Lt) for s in S_) / n
  # columns: an even ring plus three close columns at each crack (the crack is a narrow V, not a wide groove)
  base = [2 * math.pi * k / seg for k in range(seg)]; cmark = {}
  for ci, (ca, s0, s1, dd) in enumerate(cracks):
    da = 0.0045 / r_mean; ca = ca % (2 * math.pi)
    base = [b for b in base if min(abs(b - ca), 2 * math.pi - abs(b - ca)) > 1.6 * da]
    for k, o_ in ((-1, -da), (0, 0.0), (1, da)): base.append((ca + o_) % (2 * math.pi)); cmark[round((ca + o_) % (2 * math.pi), 9)] = (ci, k)
  base.sort(); nc = len(base); ckey = [cmark.get(round(b, 9)) for b in base]
  def frame(i):
    t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); up = V3((0, 0, 1)) if abs(t.z) < 0.9 else V3((1, 0, 0))
    a_ = up - t * up.dot(t); a_.normalize(); b_ = t.cross(a_); return t, a_, b_   # a_ = 'up' side of the piece (angle 0)
  def crack_prof(s, s0, s1):
    ramp = max(0.12, 0.18 * (s1 - s0)); u0 = 1.0 if s0 <= 0.0 else (s - s0) / ramp; u1 = 1.0 if s1 >= Lt else (s1 - s) / ramp
    u = max(0.0, min(1.0, u0, u1)); return u * u * (3 - 2 * u)
  bm = bmesh.new(); rows = []; vmask = []
  pk = []
  for i in range(n):   # peel mask first, so the threshold gives the asked share
    for th in base:
      a = th + spiral * S_[i]; q = V3((math.cos(a) * r_mean / 0.22, math.sin(a) * r_mean / 0.22, S_[i] / 0.55)) + ph2
      pk.append(mathutils.noise.noise(q) + 0.5 * mathutils.noise.noise(q * 2.3) + peel_up * math.cos(a))
  qth = float(_np.quantile(_np.array(pk), 1.0 - peel)) if peel > 0 else 9.0
  for i in range(n):
    t, a_, b_ = frame(i); r = radius(S_[i], Lt); row = []; mrow = []
    for j, th in enumerate(base):
      a = th + spiral * S_[i]; d = a_ * math.cos(a) + b_ * math.sin(a)
      off = pk[i * nc + j] > qth; mrow.append(off)
      if off: rr = r - bark_t + bark_t * 0.15 * mathutils.noise.noise(V3((math.cos(a) * r / 0.012, math.sin(a) * r / 0.012, S_[i] / 0.4)) + ph)
      else:
        q = V3((math.cos(a) * r / ridge_scale[0], math.sin(a) * r / ridge_scale[0], S_[i] / ridge_scale[1])) + ph
        f_ = abs(mathutils.noise.noise(q)); rr = r * (1 - ridge * (1 - min(1.0, f_ * 3.2)) - ridge * 0.25 * mathutils.noise.noise(q * 2.7))
      ck = ckey[j]
      if ck is not None:
        ca, s0, s1, dd = cracks[ck[0]]
        if s0 - 0.01 <= S_[i] <= s1 + 0.01: rr -= dd * crack_prof(S_[i], s0, s1) * (1.0 if ck[1] == 0 else 0.12)
      p_ = pts[i] + d * rr
      if flat_top is not None and p_.z > flat_top: p_.z = flat_top - 0.003 * abs(mathutils.noise.noise(p_ * 9.0 + ph)); mrow[-1] = True   # adzed: wood shows
      row.append(bm.verts.new(p_))
    rows.append(row); vmask.append(mrow)
  faces = []
  for i in range(n - 1):
    for j in range(nc):
      j2 = (j + 1) % nc; f = bm.faces.new((rows[i][j], rows[i][j2], rows[i + 1][j2], rows[i + 1][j]))
      offs = vmask[i][j] + vmask[i][j2] + vmask[i + 1][j] + vmask[i + 1][j2]
      incrack = ckey[j] is not None and ckey[j2] is not None and ckey[j][0] == ckey[j2][0]   # the two walls of a check, where it is open
      if incrack: ca_, s0_, s1_, dd_ = cracks[ckey[j][0]]; incrack = max(crack_prof(S_[i], s0_, s1_) if s0_ - 0.01 <= S_[i] <= s1_ + 0.01 else 0.0, crack_prof(S_[i + 1], s0_, s1_) if s0_ - 0.01 <= S_[i + 1] <= s1_ + 0.01 else 0.0) > 0.25
      f.material_index = 1 if offs >= 3 or incrack else 0
  def cap(i, sgn, kind):
    t, a_, b_ = frame(i); t = t * sgn; r = radius(S_[i], Lt); c0 = pts[i]
    if kind == 'flat':
      cv = bm.verts.new(c0); ring = rows[i]
      for j in range(nc):
        j2 = (j + 1) % nc; f = bm.faces.new((ring[j2], ring[j], cv) if sgn > 0 else (ring[j], ring[j2], cv)); f.material_index = 0
      return
    if kind == 'chop':
      cuts = []
      for k in range(rnd.choice((6, 7, 8))):
        ang = 2 * math.pi * (k + rnd.uniform(-0.25, 0.25)) / 7; kk = chop * rnd.uniform(0.75, 1.3); cuts.append((ang, kk, kk * r * rnd.uniform(0.9, 1.0)))
      tip = chop * r * rnd.uniform(0.55, 0.75)
      def off(rho, a): return max(0.0, min(tip, min(h - kk * rho * r * math.cos(a - ang) for ang, kk, h in cuts)))
    else:
      ts = math.tan(slant)
      def off(rho, a): return ts * r * (1.0 + rho * math.cos(a - slant_az))
    fr = [1.0 - rim, 0.78, 0.56, 0.36, 0.18]; prev = rows[i]; first = True
    def ends_crack(j, rho):
      ck = ckey[j]
      if ck is None or ck[1] != 0 or rho < 0.16: return 0.0
      ca, s0, s1, dd = cracks[ck[0]]
      return dd * 0.9 * min(1.0, rho * 1.2) if ((sgn < 0 and s0 <= 0.0) or (sgn > 0 and s1 >= Lt)) else 0.0
    for rho in fr:
      ring = []
      for j, th in enumerate(base):
        a = th + spiral * S_[i]; d = a_ * math.cos(a) + b_ * math.sin(a)
        o_ = off(rho, a) - ends_crack(j, rho) + r * 0.012 * mathutils.noise.noise(V3((math.cos(a) * rho * 9, math.sin(a) * rho * 9, sgn * 3.0)) + ph)
        p_ = c0 + d * (r * rho) + t * o_
        if flat_top is not None and p_.z > flat_top: p_.z = flat_top - 0.002
        ring.append(bm.verts.new(p_))
      for j in range(nc):
        j2 = (j + 1) % nc; vs = (prev[j], prev[j2], ring[j2], ring[j]) if sgn > 0 else (prev[j2], prev[j], ring[j], ring[j2])
        f = bm.faces.new(vs); f.material_index = 0 if first else 2
      prev = ring; first = False
    cv_ = c0 + t * off(0.0, 0.0)
    if flat_top is not None and cv_.z > flat_top: cv_.z = flat_top - 0.002
    cv = bm.verts.new(cv_)
    for j in range(nc):
      j2 = (j + 1) % nc; f = bm.faces.new((prev[j], prev[j2], cv) if sgn > 0 else (prev[j2], prev[j], cv)); f.material_index = 2
  cap(0, -1, ends[0]); cap(n - 1, 1, ends[1])
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('roundwood'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('roundwood', me); bpy.context.scene.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); finish(o, bark); o.data.materials.append(M[wood]); o.data.materials.append(M[end])
  return o


# ------------------------------------------------------------------------------------------------ era I log bridge
def log_bridge():
  L = F['log_l']; d = F['log_d']; gap = F['log_gap']; crib_h = F['crib_h']; span = F['span_m']
  xa = span / 2   # abutment centres at +-xa
  # dry-stone cribs: two courses of field stones under each pair of log ends
  for sx in (-1, 1):
    x0 = sx * xa
    for k, (zc, h) in enumerate(((0.0, crib_h * 0.55), (crib_h * 0.55, crib_h * 0.45))):
      n_ = 3 if k == 0 else 2; w_ = 1.05 if k == 0 else 0.85
      for q in range(n_):
        y = -w_ / 2 + (q + 0.5) * w_ / n_
        stone((x0 + rnd.uniform(-0.04, 0.04), y + rnd.uniform(-0.03, 0.03), zc + (q % 2) * 0.002 * k), (rnd.uniform(0.42, 0.55), w_ / n_ * rnd.uniform(0.92, 1.02), h * rnd.uniform(0.96, 1.04)), yaw=rnd.uniform(-0.15, 0.15))
    for q in range(2):   # chinking stones at the crib's foot
      stone((x0 + sx * rnd.uniform(0.3, 0.38), rnd.uniform(-0.45, 0.45), 0.0), (rnd.uniform(0.16, 0.24), rnd.uniform(0.14, 0.22), rnd.uniform(0.08, 0.13)), yaw=rnd.uniform(0, 3))
    # the step stone up onto the deck beyond the log ends
    stone((sx * (L / 2 + 0.22), rnd.uniform(-0.05, 0.05), 0.0), (0.42, 0.62, F['step_h']), yaw=rnd.uniform(-0.1, 0.1))
    USE.append(('step', sx * (L / 2 + 0.22), 0.0, F['step_h']))
  # the logs (b2 15 Dec): felled pines with real taper (about 1 cm of diameter per metre) and a root flare at the butt,
  # laid butt to top so the pair carries the deck evenly; their undersides bed 1 cm into the crib tops; the tops adzed
  # level where the deck rests (each pole bears on whichever log is the higher there); bark on in furrowed plates,
  # fallen away in grey patches (most on the sunny top), drying checks along a slightly spiral grain, some running out
  # of the axe-cut ends, which are stone-axe cones (felling and bucking cuts), not saw cuts
  R = d / 2 * 1.04; zdeck = crib_h + d - 0.01
  for sy in (-1, 1):
    flip = 1 if sy < 0 else -1   # the butt at -x for the near log, at +x for the far one
    def r_log(s, Lt, flip=flip):
      u = s / Lt if flip > 0 else 1.0 - s / Lt   # 0 at the butt
      return R * (1.09 - 0.18 * u + 0.11 * max(0.0, 1.0 - u / 0.065) ** 2) * (1 + 0.015 * math.sin(s * 2.3 + sy))
    nrow = 72; bow = rnd.uniform(0.015, 0.03) * rnd.choice((-1, 1))
    pts = []
    for i in range(nrow):
      u_ = i / (nrow - 1); x = -L / 2 + 0.065 + (L - 0.13) * u_; s_ = (L - 0.13) * u_   # the axe-cut cones reach out to the log's full length
      pts.append(V3((x, sy * gap / 2 + bow * math.sin(math.pi * u_), crib_h - 0.01 + r_log(s_, L - 0.13) + 0.006 * math.sin(u_ * 7 + sy))))
    cr = []
    for k in range(rnd.choice((4, 5))):
      a_ = rnd.choice((-1, 1)) * rnd.uniform(0.55, 1.7); ln = rnd.uniform(0.7, 2.6)
      s0 = -1.0 if k == 0 else (L - ln if k == 1 else rnd.uniform(0.2, L - ln - 0.2)); s1 = (ln if k == 0 else s0 + ln)
      cr.append((a_, s0, s1 if k != 1 else L + 1.0, rnd.uniform(0.016, 0.032)))
    roundwood(pts, r_log, 'log_bark', 'log_wood', 'log_end', seg=40, ridge=0.07, ridge_scale=(0.04, 0.14), bark_t=0.012, peel=0.3, peel_up=0.6,
              cracks=cr, spiral=0.05, ends=('chop', 'chop'), chop=0.5, rim=0.1, flat_top=zdeck)
  # deck: split poles across the logs (debarked), uneven, every ~0.11 m, about one in three lashed
  x = -L / 2 + 0.12; n_deck = 0
  while x < L / 2 - 0.1:
    r_ = rnd.uniform(0.032, 0.042); w2 = F['deck_w'] / 2 * rnd.uniform(0.92, 1.06); xx = x + rnd.uniform(-0.01, 0.01)
    bar(V3((xx, -w2, zdeck + r_)), V3((xx + rnd.uniform(-0.03, 0.03), w2, zdeck + r_)), r_, 'deck_pole', sides=9)
    if rnd.random() < 0.33: lash(V3((xx, rnd.choice((-1, 1)) * gap / 2, zdeck + r_ * 0.6)), V3((0, 1, 0)), r_ * 0.9)
    x += 2 * r_ + rnd.uniform(0.006, 0.018); n_deck += 1   # poles laid close: a foot or hoof must not find a gap
  for k in range(5):
    USE.append(('walk', -L / 2 + 0.3 + (L - 0.6) * k / 4, 0.0, zdeck + 0.08))
  print('WORKS_BRIDGE deck poles', n_deck, 'deck top %.3f' % (zdeck + 0.08))


# ------------------------------------------------------------------------------------------------ era II well with a windlass
def well_windlass():
  Ro, Ri, Hw = F['wall_ro'], F['wall_ri'], F['wall_h']; zax = F['axle_z']; rd = F['drum_r']; Rc = F['crank_r']
  # dry-stone well head: courses of field stones round the shaft, each course offset by half a stone
  nc = F.get('courses', 4); hc = Hw / nc
  for k in range(nc):
    circ = 2 * math.pi * (Ro + Ri) / 2; n_ = max(8, int(circ / 0.34)); off = (k % 2) * 0.5
    for q in range(n_):
      a = 2 * math.pi * (q + off + rnd.uniform(-0.08, 0.08)) / n_; rr = (Ro + Ri) / 2
      stone((math.cos(a) * rr, math.sin(a) * rr, k * hc), (circ / n_ * rnd.uniform(0.78, 0.97), (Ro - Ri) * rnd.uniform(0.85, 1.02), hc * rnd.uniform(0.86, 1.08)), yaw=a + math.pi / 2 + rnd.uniform(-0.06, 0.06))
  # cap stones (flat slabs) on top
  n_ = max(8, int(2 * math.pi * (Ro + Ri) / 2 / 0.42))
  for q in range(n_):
    a = 2 * math.pi * (q + rnd.uniform(-0.05, 0.05)) / n_; rr = (Ro + Ri) / 2
    stone((math.cos(a) * rr, math.sin(a) * rr, Hw + (q % 2) * 0.002), (2 * math.pi * rr / n_ * rnd.uniform(0.86, 0.97), (Ro - Ri) * rnd.uniform(1.0, 1.12), rnd.uniform(0.065, 0.085)), yaw=a + math.pi / 2 + rnd.uniform(-0.05, 0.05), mat=rnd.choice(FIELD[:3]))   # alternate caps 2 mm apart: neighbours overlapping at the same height made coplanar down faces (qa coincident)
  Htop = Hw + 0.075
  # the dark water far down: only its last glint shows, so a dark disc at the foot of the shaft
  wm = _mat('well_water', None, 'brown_mud_02', 3.0, target=(0.012, 0.014, 0.012), rough=0.15, smooth=True)
  disc((0, 0, 0.02), Ri * 0.98, 0.02, wm)
  # two hewn oak posts outside the wall on the x axis, a cross piece on top (stops the drum lifting, carries a rope guide)
  yp = Ro + 0.12
  for sy in (-1, 1):
    bore(panel(V3((0, sy * yp, (zax + 0.22) / 2)), (0.15, 0.15, zax + 0.22), 'oak', bevel=0.08), (0, sy * (yp - 0.2), zax), (0, sy * (yp + 0.2), zax), 0.038)
    # pegged brace from the post's foot outwards
    bar(V3((0.0, sy * (yp + 0.45), 0.02)), V3((0.0, sy * (yp + 0.05), zax * 0.55)), 0.04, 'oak', sides=8)
  panel(V3((0, 0, zax + 0.28)), (0.12, 2 * yp + 0.15, 0.1), 'oak', bevel=0.12)   # ends flush with the posts: the crank swings past (sweep caught a 0.25 overhang)
  # drum: a log turned on the posts (axle along y), rope wound on it, a crank of two pegged oak pieces outside one post
  yd = yp - 0.075 - 0.03   # 3 cm clear of the posts' inner faces
  tube([V3((0, -yd + k * 2 * yd / 7, zax)) for k in range(8)], rd, 'oak_log', taper=0.0, seg=18, wide=1.0, tall=1.0)   # a drum is worked true: a bar's hand wobble (r x 0.3) rubbed the posts
  for sy in (-1, 1):   # iron-free journals: the drum's ends cut down to axles through the posts (the post's part does not move)
    bar(V3((0, sy * (yd - 0.01), zax)), V3((0, sy * (yp + 0.11), zax)), 0.035, 'oak', sides=10)
  rope = _mat('rope', None, 'hessian_230', 8.0, target=(0.20, 0.15, 0.09), contrast=0.7)
  nt = F.get('rope_turns', 12); rr_ = 0.011
  for q in range(nt):   # the turns wound on, side by side
    y = -0.25 + q * 2.2 * rr_; ring(V3((0, y, zax)), rd + rr_ * 0.8, rr_, rope, seg=36, rseg=6, axis='y')
  # crank: arm out radially, handle parallel to the axle, outside the +y post
  yc = yp + 0.075 + 0.06   # 3 cm air between the crank arm and the post's outer face (wobble rubbed it, 11 Dec)
  tube([V3((0, yc, zax + 0.03)), V3((0, yc, zax - Rc * 0.5)), V3((0, yc, zax - Rc))], 0.03, 'oak', taper=0.0, seg=8)
  tube([V3((0, yc - 0.02, zax - Rc)), V3((0, yc + 0.14, zax - Rc)), V3((0, yc + 0.28, zax - Rc))], 0.022, 'oak', taper=0.0, seg=8)
  # the journals turn with the drum inside the posts' holes (bearing contacts are allowed within 1.6 x journal r)
  mover('drum', 'rotate', (0, 1, 0), (0, 0, zax), [cyl_r((0, -yd - 0.02, zax), (0, yd + 0.02, zax), rd + 0.04), cyl_r((0, -yp - 0.12, zax), (0, yp + 0.12, zax), 0.05),
                                                     cyl_r((0, yc - 0.04, zax), (0, yc + 0.34, zax), Rc + 0.05)],
        'turn', reach_from='crank', drum_r=rd + rr_, crank_r=Rc, journal_r=0.035,
        rope={'r': rd + rr_, 'leave_at': V3((0, 0, zax - rd - rr_)), 'toward_at': V3((1.0, 0, zax - rd - rr_))},   # off the drum's underside, out over the shaft
        flex=[box_r((0.0, -0.1, Hw), (Ri + (Ro - Ri) * 0.5 + 0.02, 0.05, zax - rd + 0.04))])   # the rope leaving the drum winds on
  USE.append(('crank', 0.0, yc + 0.55, 0.0)); USE.append(('draw', Ro + 0.45, 0.0, 0.0))
  feat('crank_handle', 'control', V3((0, yc + 0.15, zax - Rc)), reach_from='crank', does='turn to wind the bucket up or let it down')
  # the rope drops from the drum to a stave bucket resting on the cap stones
  bx = Ri + (Ro - Ri) * 0.5; bz = Htop; br, bh = F['bucket_r'], F['bucket_h']
  rope_pts = [V3((0.03, -0.06, zax - rd + 0.01)), V3((bx * 0.55, -0.03, zax - rd - 0.04)), V3((bx, 0, bz + bh + 0.16))]
  tube(rope_pts, rr_, rope, taper=0.0, seg=6)
  # bucket: staves (open vessel) with two hoops and a bail of bent wood
  open_vessel(V3((bx, 0, bz + bh)), (br, br, bh), 'oak', wall=0.016, round_=True)
  for z_ in (bz + bh * 0.2, bz + bh * 0.8): ring(V3((bx, 0, z_)), br + 0.018, 0.008, 'oak_log', seg=36, rseg=5, axis='x').matrix_world = Matrix.Translation(V3((bx, 0, z_))) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Translation(-V3((bx, 0, z_)))
  tube([V3((bx, -br - 0.01, bz + bh * 0.85)), V3((bx, -br * 0.6, bz + bh + 0.12)), V3((bx, 0, bz + bh + 0.16)), V3((bx, br * 0.6, bz + bh + 0.12)), V3((bx, br + 0.01, bz + bh * 0.85))], 0.009, 'oak', taper=0.0, seg=6)
  feat('bucket', 'holder', V3((bx, 0, bz + bh)), r=br * 0.85, depth=bh * 0.9, reach_from='draw', tags=['bucket'], does='holds about %d L of water' % round(math.pi * br * br * bh * 1000 * 0.85))
  # the bucket and its hanging rope move together: lifted off the cap stones, swung over the shaft, let down (rope pays out)
  # (the hanging rope is 'flex': it pays out and gives way, so the sweep does not count touching it as a jam)
  mover('bucket', 'slide', (0, 0, -1), (bx, 0, bz), [cyl_r((bx, 0, bz - 0.01), (bx, 0, bz + bh + 0.2), br + 0.04)],
        'lower', reach_from='draw', flex=[box_r((0.0, -0.1, bz + bh + 0.05), (bx + 0.02, 0.05, zax - rd + 0.04))], path=[[0, 0, 0.06], [-bx, 0, 0], [0, 0, -(bz - 0.12)]], travel_m=F['well_depth_m'], water_l=round(math.pi * br * br * bh * 1000 * 0.85, 1),
        couple={'to': 'drum', 'kind': 'rope', 'sign': 1, 'after_leg': 2})   # lifted and swung over the shaft by hand, then let down on the crank
  link('hang', [cyl_r(rope_pts[0], rope_pts[1], 0.03), cyl_r(rope_pts[1], rope_pts[2], 0.03)], (None, rope_pts[0]), ('bucket', rope_pts[2]), 'rope')
  print('WORKS_WELL wall top %.2f drum r %.3f crank %.2f bucket %.1f L' % (Htop, rd + rr_, Rc, math.pi * br * br * bh * 1000 * 0.85))


# ------------------------------------------------------------------------------------------------ era II potter's kick wheel
def kick_wheel():
  Rf, tf = F['fly_r'], F['fly_t']; Rh, th = F['head_r'], F['head_t']; zh = F['head_z']; rs = F['shaft_r']
  zf = 0.06   # flywheel underside clears the floor; the shaft stands on a stone pivot block
  stone((0, 0, 0.0), (0.18, 0.18, 0.04))   # the pivot stone: the shaft's foot turns in a greased cup in it
  # gritstone flywheel, warm brown (works4b: a pale granite top read grey-white, top sat 0.17 vs a real scan's 0.61)
  disc((0, 0, zf + tf / 2), Rf, tf, _mat('fly_grit', None, 'rock_boulder_dry', 0.9, target=(0.2, 0.14, 0.085), contrast=0.7), seg=56)
  bar(V3((0, 0, 0.042)), V3((0, 0, zh - th / 2)), rs, 'oak', sides=12)
  disc((0, 0, zh), Rh, th, 'oak', seg=48)
  clay = _mat('clay', None, 'brown_mud_02', 6.0, target=(0.15, 0.095, 0.065), rough=0.5)
  # wet clay centred on the head: a slumped cone, wider at the foot, a thumb hollow opened in the top
  bm_ = bmesh.new(); bmesh.ops.create_cone(bm_, cap_ends=True, segments=32, radius1=0.095, radius2=0.055, depth=0.1)
  for v in bm_.verts:
    v.co.z += 0.05; rr = math.hypot(v.co.x, v.co.y)
    if v.co.z > 0.09 and rr < 0.03: v.co.z -= 0.02
  bmesh.ops.subdivide_edges(bm_, edges=bm_.edges[:], cuts=2, use_grid_fill=True)
  for v in bm_.verts: v.co += V3((0, 0, zh + th / 2 - 0.002))
  me_ = bpy.data.meshes.new('clay'); bm_.to_mesh(me_); bm_.free(); o = bpy.data.objects.new('clay', me_); bpy.context.collection.objects.link(o)
  me_.uv_layers.new(); log_uv(o); jitter(o, 0.006); finish(o, clay)
  mover('wheel', 'rotate', (0, 0, 1), (0, 0, 0), [cyl_r((0, 0, zf - 0.004), (0, 0, zf + tf + 0.01), Rf + 0.03), cyl_r((0, 0, zf), (0, 0, zh), rs + 0.012),
                                                   cyl_r((0, 0, zh - th / 2 - 0.01), (0, 0, zh + th / 2 + 0.13), Rh + 0.02)],
        'kick', reach_from='potter', rpm_work=[60, 150], journal_r=rs)
  feat('wheelhead', 'control', V3((0, 0, zh + th / 2)), reach_from='potter', does='the clay turns on it under the potter\'s hands')
  # frame: four oak legs outside the flywheel, rails, a cross bar carrying the bearing block round the shaft
  ax, ay = Rf + 0.08, Rf * 0.75; zt = zh - th / 2 - 0.09
  # joints: rails are tenoned into the legs, so their ends and tops stop short of the legs' faces (coplanar faces of
  # touching parts bake black under the AO pass: kick1 had black squares on every leg)
  for sx in (-1, 1):
    for sy in (-1, 1): panel(V3((sx * ax, sy * ay, (zt + 0.012) / 2)), (0.07, 0.07, zt + 0.012), 'oak', bevel=0.1)
    panel(V3((sx * ax, 0, zt - 0.035)), (0.055, 2 * ay + 0.04, 0.06), 'oak', bevel=0.1)
    panel(V3((sx * ax, 0, zf + tf + 0.12)), (0.045, 2 * ay + 0.04, 0.05), 'oak', bevel=0.1)
  for sy in (-1, 1): panel(V3((0, sy * ay, zt - 0.045)), (2 * ax + 0.04, 0.055, 0.06), 'oak', bevel=0.1)
  # bearing: two boards with the shaft between them (2 cm clear), across the frame on the x rails
  for sy in (-1, 1): panel(V3((0, sy * (rs + 0.02 + 0.04), zt - 0.01)), (2 * ax - 0.03, 0.08, 0.05), 'oak', bevel=0.1)   # sits on the x rails
  # shelf board beside the head with the potter's things (a water bowl, a sponge, a wooden rib, a cutting cord)
  panel(V3((-0.14, ay + 0.02, zt + 0.01)), (0.36, 0.16, 0.03), 'oak', bevel=0.1)   # out past the wheelhead's sweep, within the potter's reach
  bowl_c = V3((-0.08, ay + 0.03, zt + 0.025 + 0.06 + 0.009))   # open_vessel's wall grows outward: lift it by the wall so the floor rests ON the shelf (was coplanar with its top)
  open_vessel(bowl_c, (0.075, 0.075, 0.06), clay, wall=0.008, round_=True)
  panel(V3((-0.22, ay + 0.06, zt + 0.032)), (0.11, 0.04, 0.008), 'oak', bevel=0.4)   # rib
  bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03, location=(-0.27, ay - 0.01, zt + 0.04)); o = bpy.context.object
  o.scale = (1.2, 0.9, 0.6); bpy.ops.object.transform_apply(scale=True); o.data.uv_layers.new(); log_uv(o); jitter(o, 0.006); finish(o, _mat('sponge', None, 'brown_mud_02', 10.0, target=(0.32, 0.24, 0.13)))
  feat('water_bowl', 'holder', bowl_c, r=0.06, depth=0.05, reach_from='potter', tags=['water_bowl'], does='water to wet the clay')
  # seat: a plank bench behind the flywheel at the potter's sitting height
  xs = -(ax + F['seat_dx']); zs = F['seat_z']
  panel(V3((xs, 0, zs - 0.02)), (0.32, 0.6, 0.045), 'oak', bevel=0.12)
  for sy in (-1, 1): panel(V3((xs, sy * 0.24, (zs - 0.04) / 2)), (0.22, 0.05, zs - 0.04), 'oak', bevel=0.1)
  USE.append(('potter', xs, 0.0, zs)); USE.append(('sit', xs, 0.0, zs))
  print('WORKS_KICK flywheel R %.2f t %.2f head z %.2f seat z %.2f' % (Rf, tf, zh, zs))


# ------------------------------------------------------------------------------------------------ era II wattle fence with a hurdle gate
def wattle_fence():
  Lp = F['panel_l']; H = F['height_m']; sp = F['stake_sp']; rs_ = F['stake_r']; rw = F['withy_r']; gw = F['gate_w']; rp = F['post_r']
  # b2 15 Dec: the even basket weave (one rod per row, every rod the same, stakes smooth dark poles) passed one view
  # and failed the 3-view median. Real wattle: hazel stakes driven by eye, each its own thickness and lean, bark on
  # (smooth, rubbed off in places), heads cut with one slanting billhook stroke, side shoots trimmed to stubs; the
  # rods are separate withies of every thickness, butt to tip, each running 3-5 stakes before the next takes over
  # (ends showing on the face), courses beaten down unevenly so the lines wander, and a twined wale of paired rods
  # locking the top and the foot.
  ns = int(Lp / sp) + 1; xs = [k * sp + (rnd.uniform(-0.035, 0.035) if 0 < k < ns - 1 else 0.0) for k in range(ns)]
  ST = []   # per stake: foot, lean (dx, dy at the top), top z, foot radius
  for k, x in enumerate(xs):
    r0 = rs_ * rnd.uniform(0.82, 1.22); top = H + rnd.uniform(0.01, 0.08); ln = (rnd.uniform(-0.015, 0.015), rnd.uniform(-0.012, 0.012))
    ST.append((V3((x, rnd.uniform(-0.006, 0.006), 0.0)), ln, top, r0))
  def st_at(k, z):   # stake k's axis point and radius at height z
    f, ln, top, r0 = ST[k]; u = max(0.0, min(1.0, z / top)); return V3((f.x + ln[0] * u ** 1.3, f.y + ln[1] * u ** 1.3, z)), r0 * (1 - 0.2 * u)
  for k, (f, ln, top, r0) in enumerate(ST):
    nz = 18; slant = rnd.uniform(0.55, 0.85); cap_h = math.tan(slant) * r0 * 0.8 * 2
    pts = [st_at(k, (top - cap_h) * i / (nz - 1))[0] for i in range(nz)]
    roundwood(pts, lambda s, Lt, r0=r0: r0 * (1 - 0.2 * s / Lt) * (1 + 0.035 * math.sin(s * 9.0 + r0 * 300)), 'wattle_stake', 'stake_cut', 'stake_cut',
              seg=14, ridge=0.035, ridge_scale=(0.02, 0.06), bark_t=0.0015, peel=0.12, ends=('flat', 'slant'), slant=slant, slant_az=rnd.uniform(0, 2 * math.pi), rim=0.06)
    for q in range(rnd.choice((0, 1, 1, 2))):   # side shoots trimmed to stubs, along the fence line (clear of the rods)
      zq = rnd.uniform(0.15, top - 0.15); c_, rr_ = st_at(k, zq); dx = rnd.choice((-1, 1)); dv = V3((dx, 0.0, rnd.uniform(0.35, 0.8))).normalized(); rs2 = rr_ * rnd.uniform(0.28, 0.4)
      roundwood([c_ + dv * (rr_ * 0.4 + (rr_ * 0.6 + rnd.uniform(0.012, 0.03)) * i / 3) for i in range(4)], lambda s, Lt, rs2=rs2: rs2 * (1 - 0.15 * s / Lt), 'wattle_stake', 'stake_cut', 'stake_cut',
                seg=8, ridge=0.02, ends=('flat', 'slant'), slant=0.5, slant_az=rnd.uniform(0, 6.3), rim=0.1)
  def rod(pts_, rb, mat):   # one withy, butt first, tapering to its tip
    tube(pts_, rb, mat, taper=0.42, seg=6)
  def course_y(k, z, side, rr, at):   # where a rod of radius rr passes stake k on side (+-1)
    c_, r_ = at(k, z); return c_.y + side * (r_ + rr * 1.15 + 0.0015), c_.x
  wph = rnd.uniform(0, 50)
  def wave(x, kc): return rw * 1.7 * mathutils.noise.noise(V3((x / 1.1 + wph, kc * 0.045, 3.3))) + rw * 0.5 * mathutils.noise.noise(V3((x / 0.35, kc * 0.3, 7.1 + wph)))   # courses beaten down unevenly: lines wander together
  def span(stk, x_from, x_to, z, kc, par, rb, butt_left, lift=None, at=st_at):
    """a rod from x_from to x_to over stakes stk (indices of at(k, z) -> (axis point, radius)), alternating sides;
    lift: per-point z offset fn"""
    pts_ = []; ks = list(stk)
    for ii, k in enumerate(ks):
      side = 1 if (k + par) % 2 == 0 else -1; frac = ii / max(1, len(ks) - 1); rr = rb * ((1 - 0.42 * frac) if butt_left else (0.58 + 0.42 * frac))
      xk = at(k, z)[0].x; y, x = course_y(k, z + wave(xk, kc), side, rr, at); pts_.append(V3((x, y, z + wave(xk, kc) + (lift(ii, 0) if lift else 0.0))))
      if ii < len(ks) - 1:
        xn = at(ks[ii + 1], z)[0].x
        for q in (0.25, 0.5, 0.75):   # the rod swings from one face to the other between stakes
          xq = x + (xn - x) * q; zq = z + wave(xq, kc) - rb * 0.25 * math.sin(math.pi * q) + (lift(ii, q) if lift else 0.0)
          pts_.append(V3((xq, y * math.cos(math.pi * q), zq)))
    if x_from < pts_[0].x - 0.005: pts_.insert(0, V3((x_from, pts_[0].y * 0.9, pts_[0].z)))
    if x_to > pts_[-1].x + 0.005: pts_.append(V3((x_to, pts_[-1].y * 0.9, pts_[-1].z + rnd.uniform(-0.004, 0.004))))
    rod(pts_ if butt_left else pts_[::-1], rb, rnd.choice(('wattle_rod', 'wattle_rod', 'wattle_rod_b')))
  def rsize(): return rw * max(0.6, min(1.65, rnd.lognormvariate(0.0, 0.25)))
  def wale(stk, x0, x1, z, kc, rb, at=st_at):   # two rods twined round each other between the stakes, locking the course
    for par, up in ((0, 1), (1, -1)):
      span(stk, x0, x1, z, kc, par, rb, rnd.random() < 0.5, lift=lambda ii, q, up=up: up * rb * 1.0 * math.sin(math.pi * q) * (1 if ii % 2 == 0 else -1), at=at)
  x_free = -rnd.uniform(0.04, 0.09); x_gate = Lp + 0.035
  z = 0.07; kc = 0; rb = rw * 1.25
  wale(range(ns), x_free, x_gate, z + rb, kc, rb); z += 2 * rb * 2.0; kc += 1
  while z < H - 0.08:
    rods = []; a = 0; first = True
    while a < ns - 1:   # rods of 3-5 stakes, each new one taking over at the last stake of the one before
      b = min(ns - 1, a + rnd.randint(3, 5))
      if ns - 1 - b < 2: b = ns - 1
      rods.append((a, b, first, b == ns - 1)); a = b; first = False
    rr_c = [rsize() for _ in rods]; zc = z + max(rr_c) * 0.74   # beaten tight: neighbouring courses nest on opposite faces of each stake
    for (a, b, fst, lst), rb_ in zip(rods, rr_c):
      x0 = x_free * rnd.uniform(0.4, 1.0) if fst else xs[a] - rnd.uniform(0.02, 0.06)
      x1 = x_gate - rnd.uniform(0.0, 0.02) if lst else xs[b] + rnd.uniform(0.025, 0.07)
      ov = 0.0 if fst else rb_ * 0.5   # where it takes over it lies over the old rod's tip
      span(range(a, b + 1), x0, x1, zc + ov, kc, kc, rb_, rnd.random() < 0.5)
    z = zc + max(rr_c) * 0.74 * rnd.uniform(0.92, 1.06); kc += 1
  rb = rw * 1.25; wale(range(ns), x_free, x_gate, max(z + rb * 0.4, H - 0.09), kc, rb)
  # gate posts: stout, set deeper, a little taller
  xh, xl = Lp + 0.12, Lp + 0.12 + 2 * rp + gw + 0.04
  for x in (xh, xl):   # oak posts with their bark: furrowed, scuffed off in places, a check opening down from the slanted top
    sl = rnd.uniform(0.3, 0.42); Hp = H + 0.15 - math.tan(sl) * rp * 0.88 * 2
    roundwood([V3((x, 0, Hp * i / 23)) for i in range(24)], lambda s, Lt: rp * (1 - 0.12 * s / Lt) * (1 + 0.02 * math.sin(s * 5.0)), 'wattle_post', 'gate_oak_grey', 'stake_cut',
              seg=22, ridge=0.06, ridge_scale=(0.028, 0.07), bark_t=0.004, peel=0.15, cracks=[(rnd.uniform(0, 6.28), Hp - rnd.uniform(0.25, 0.45), Hp + 1.0, 0.012)],
              ends=('flat', 'slant'), slant=sl, slant_az=rnd.uniform(0, 2 * math.pi), rim=0.08)
  bar(V3((Lp - 0.02, 0, H * 0.35)), V3((xh, 0, H * 0.35)), 0.025, 'hazel_b', sides=7)   # the panel tied back to the hinge post
  lash(V3((xh - rp * 0.6, 0, H * 0.35)), V3((1, 0, 0)), 0.03)
  # hurdle gate: two uprights, top and bottom rails, woven body, a diagonal brace (hinge side low to latch side high)
  g0, g1 = xh + rp + 0.02, xl - rp - 0.02; gz0, gz1 = 0.06, H - 0.02
  for x in (g0 + 0.03, g1 - 0.03): tube([V3((x, 0, gz0)), V3((x, 0, (gz0 + gz1) / 2)), V3((x, 0, gz1))], 0.03, 'gate_oak_grey', taper=0.0, seg=8)
  for zz in (gz0 + 0.05, gz1 - 0.04): tube([V3((g0, 0.035, zz)), V3(((g0 + g1) / 2, 0.035, zz)), V3((g1, 0.035, zz))], 0.025, 'gate_oak_grey', taper=0.0, seg=8)
  tube([V3((g0 + 0.05, -0.035, gz0 + 0.08)), V3(((g0 + g1) / 2, -0.035, (gz0 + gz1) / 2)), V3((g1 - 0.05, -0.035, gz1 - 0.08))], 0.022, 'gate_oak_grey', taper=0.0, seg=8)
  gst = [g0 + 0.03 + q * (g1 - g0 - 0.06) / 4 for q in range(5)]
  for q in gst[1:-1]: tube([V3((q, 0, gz0 + 0.05)), V3((q, 0, gz1 - 0.04))], 0.014, 'wattle_rod', taper=0.0, seg=6)
  g_at = lambda k, z: (V3((gst[k], 0.0, z)), 0.03 if k in (0, 4) else 0.014)   # the hurdle's own sails
  z = gz0 + 0.1; k = 40
  while z < gz1 - 0.12:   # each course one withy across the whole hurdle, thickness by chance
    rb_ = rw * 0.9 * max(0.65, min(1.5, rnd.lognormvariate(0.0, 0.22))); zc = z + rb_ * 0.85
    span(range(5), g0 + rnd.uniform(0.008, 0.02), g1 - rnd.uniform(0.008, 0.02), zc, k, k, rb_, rnd.random() < 0.5, at=g_at)
    z = zc + rb_ * 0.85 * rnd.uniform(0.95, 1.06); k += 1
  wale(range(5), g0 + 0.012, g1 - 0.012, max(z + rw * 0.4, gz1 - 0.11), k, rw * 1.05, at=g_at)
  # rawhide loop hinges round the hinge post and the gate upright; a rope loop latch dropped over the latch post
  for zz in (gz0 + 0.12, gz1 - 0.1): lash(V3((xh + rp * 0.4, 0, zz)), V3((0, 0, 1)), rp * 1.05)
  rope = _mat('rope', None, 'hessian_230', 8.0, target=(0.20, 0.15, 0.09), contrast=0.7)
  ring(V3((xl, 0, H - 0.05)), rp + 0.015, 0.01, rope, seg=28, rseg=5, axis='y').matrix_world = Matrix.Translation(V3((xl, 0, H - 0.05))) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-V3((xl, 0, H - 0.05)))
  feat('latch', 'control', V3((xl, 0, H - 0.05)), reach_from='gate', tags=['latch'], does='a rope loop lifted off the latch post to open the gate')
  feat('gate', 'openable', V3(((g0 + g1) / 2, 0, H / 2)), hinge=[0, 0, 1], reach_from='gate', tags=['gate'], does='swings on rawhide hinges to let people and animals through')
  mover('gate', 'rotate', (0, 0, 1), (xh, 0, 0), [box_r((g0 - 0.015, -0.07, 0.03), (g1 + 0.015, 0.07, gz1 + 0.04))], 'open', reach_from='gate', range_deg=[-100, 100], journal_r=rp * 1.2,
        flex=[box_r((xl - rp - 0.03, -0.05, H - 0.09), (xl + rp + 0.03, 0.05, H - 0.01))])
  USE.append(('gate', (g0 + g1) / 2 + 0.15, -0.55, 0.0)); USE.append(('gate_far', (g0 + g1) / 2, 0.6, 0.0))
  print('WORKS_FENCE panel %.2f m, gate %.2f m clear, height %.2f' % (Lp, g1 - g0, H))


# ------------------------------------------------------------------------------------------------ era II updraught pottery kiln
def updraught_kiln():
  ro, t = F['r_out'], F['wall_t']; zb = F['base_h']; zw = F['wall_top']; zt = F['crown_z']; rf = F['flue_r']
  # stone footing ring the clay chamber stands on
  n_ = max(10, int(2 * math.pi * ro / 0.3))
  for q in range(n_):
    a = 2 * math.pi * (q + rnd.uniform(-0.1, 0.1)) / n_
    stone((math.cos(a) * (ro - 0.06), math.sin(a) * (ro - 0.06), 0.0), (2 * math.pi * ro / n_ * 0.95, 0.26, zb * rnd.uniform(0.95, 1.05)), yaw=a + math.pi / 2)
  # the chamber: a lathe of the wall section (outer face up, crown in to the flue, inner face down), daubed clay
  prof_o = [(ro, zb - 0.02), (ro * 1.01, (zb + zw) / 2), (ro * 0.97, zw)] + [(rf + (ro * 0.97 - rf) * math.cos(u * math.pi / 2), zw + (zt - zw) * math.sin(u * math.pi / 2)) for u in (0.25, 0.5, 0.75, 1.0)]
  prof_i = [(rf + (ro - t - rf) * math.cos(u * math.pi / 2) * 0.98, zw + (zt - t * 0.8 - zw) * math.sin(u * math.pi / 2)) for u in (1.0, 0.75, 0.5, 0.25)] + [(ro - t, zw), (ro - t, zb - 0.02)]
  prof_i[0] = (rf, zt - t * 0.8)
  prof = prof_o + prof_i; seg = 48; bm = bmesh.new(); rings = []
  for k in range(seg):
    a = 2 * math.pi * k / seg; rings.append([bm.verts.new((math.cos(a) * r_, math.sin(a) * r_, z_)) for r_, z_ in prof])
  npf = len(prof)
  for k in range(seg):
    for j in range(npf):
      bm.faces.new((rings[k][j], rings[(k + 1) % seg][j], rings[(k + 1) % seg][(j + 1) % npf], rings[k][(j + 1) % npf]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  ph = rnd.random() * 9
  for v in bm.verts:   # hand-daubed: lumpy, a slight lean
    v.co += v.co.normalized() * (mathutils.noise.noise(v.co * 3.0 + V3((ph, 0, 0))) * 0.018) + V3((v.co.z * 0.015, 0, 0))
  me = bpy.data.meshes.new('kiln'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('kiln', me); bpy.context.collection.objects.link(o)
  daub = _mat('kiln_clay', None, 'brown_mud_02', 5.0, target=(0.22, 0.15, 0.105), contrast=0.6)
  # stoke hole: an arched mouth low on the front (x+), cut through the wall
  bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=F['stoke_w'] / 2, depth=0.6, location=(ro - t / 2, 0, zb + F['stoke_h'] - F['stoke_w'] / 2), rotation=(0, math.pi / 2, 0)); c1 = bpy.context.object
  _cut_uv(o, c1)
  bpy.ops.mesh.primitive_cube_add(size=1, location=(ro - t / 2, 0, zb + (F['stoke_h'] - F['stoke_w'] / 2) / 2 - 0.01)); c2 = bpy.context.object; c2.scale = (0.6, F['stoke_w'], F['stoke_h'] - F['stoke_w'] / 2 + 0.02); bpy.ops.object.transform_apply(scale=True)
  _cut_uv(o, c2)
  o.data.uv_layers.new(); log_uv(o); finish(o, daub)
  # the floor inside (the ware stands on a clay grate over the fire; only its edge shows through the stoke hole)
  disc((0, 0, zb + 0.32), ro - t - 0.005, 0.05, daub, seg=40)
  # soot round the mouth and the flue: dark clay patches built as thin shells would z-fight; the stoke hole lintel is a stone
  stone((ro - 0.04, 0, zb + F['stoke_h'] - 0.01), (0.14, F['stoke_w'] + 0.16, 0.09), yaw=0.0)   # lintel set into the wall face
  # firewood: split oak stacked beside the mouth, and a few sherds on the crown round the flue (they close the top when firing)
  for k in range(8):
    zz = 0.06 + (k // 4) * 0.11; yy = ro * 0.95 + 0.15 + (k % 4) * 0.13
    bar(V3((ro * 0.35, yy, zz)), V3((ro * 0.35 + 0.75, yy + rnd.uniform(-0.04, 0.04), zz + rnd.uniform(-0.02, 0.02))), 0.05, 'oak_log', sides=7)
  for k in range(4):
    a = 2 * math.pi * k / 4 + 0.4; panel(V3((math.cos(a) * (rf + 0.1), math.sin(a) * (rf + 0.1), zt - 0.015 - 0.02)), (0.16, 0.11, 0.015), daub, yaw=a, pitch=0.25)
  feat('stoke_hole', 'control', V3((ro - 0.05, 0, zb + 0.01)), reach_from='stoke', does='fuel goes in here; the draught pulls the flame up through the ware')
  feat('flue', 'control', V3((0, 0, zt)), reach_from='load', does='the hot gas leaves here; sherds over it slow the fire')
  feat('firewood', 'control', V3((ro * 0.35 + 0.4, ro * 0.95 + 0.3, 0.12)), reach_from='stoke', tags=['firewood'], does='split oak for the firing')
  USE.append(('stoke', ro + 0.45, 0.3, 0.0)); USE.append(('load', 0.0, -ro - 0.15, 0.0))
  print('WORKS_KILN r %.2f wall %.2f crown %.2f flue %.2f' % (ro, t, zt, rf))


# ------------------------------------------------------------------------------------------------ era III forge with hinged-board bellows
def forge_bellows():
  hx, hy, hh = F['hearth_l'], F['hearth_w'], F['hearth_h']
  # stone hearth: three courses of field stones over the footprint, a clay pan on top with the charcoal bed
  nc = 3; ch = hh / nc
  for k in range(nc):
    nx_, ny_ = 3, 2
    for i in range(nx_):
      for j in range(ny_):
        stone((-hx / 2 + (i + 0.5) * hx / nx_ + rnd.uniform(-0.02, 0.02) + (0.04 if k % 2 else 0) * (1 if i < 2 else -1), -hy / 2 + (j + 0.5) * hy / ny_ + rnd.uniform(-0.02, 0.02), k * ch),
              (hx / nx_ * rnd.uniform(0.9, 1.0), hy / ny_ * rnd.uniform(0.9, 1.0), ch * rnd.uniform(0.95, 1.05)), yaw=rnd.uniform(-0.05, 0.05))
  daub = _mat('forge_clay', None, 'brown_mud_02', 5.0, target=(0.085, 0.068, 0.058), contrast=0.6)   # 14 Dec: fire-blackened clay pan (0.17 brown read as a wooden lid)
  disc((0, 0, hh + 0.03), min(hx, hy) / 2 * 0.95, 0.06, daub, seg=40)
  coal = _mat('charcoal', None, 'rock_boulder_dry', 3.0, target=(0.035, 0.033, 0.032), contrast=0.7, rough=0.85)
  for k in range(26):   # a heap of charcoal lumps over the tuyere's mouth
    a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(0, 0.2) ** 1.0; z0 = hh + 0.06 + max(0.0, 0.12 - r * 0.5) * rnd.uniform(0.2, 1.0)
    stone((math.cos(a) * r, math.sin(a) * r, z0), (rnd.uniform(0.04, 0.07), rnd.uniform(0.03, 0.06), rnd.uniform(0.03, 0.05)), yaw=rnd.uniform(0, 3), mat=coal)
  # tuyere: a clay pipe through the side wall into the bed
  tz = hh + 0.09; tube([V3((0, -hy / 2 - 0.12, tz - 0.05)), V3((0, -hy / 2 + 0.05, tz - 0.02)), V3((0, -0.12, tz))], 0.035, daub, taper=0.1, seg=10)
  feat('tuyere', 'control', V3((0, -hy / 2 - 0.1, tz - 0.05)), does='the bellows blast enters the charcoal here')
  # bellows on a low log stand: bottom board fixed, top board hinged at the nozzle, leather sides, a handle stick
  L_, W_ = F['bellows_l'], F['bellows_w']; zb = F['bellows_z']; y0 = -hy / 2 - F.get('bellows_gap', 0.2); th = math.radians(F['open_deg'])
  if zb > 0.3:   # raised bellows (nozzle near level with the tuyere): two stacked-stone piers with a log sill across them
    for yy in (y0 - 0.15, y0 - L_ + 0.12):
      stone((0, yy, 0.0), (W_ + 0.12, 0.2, zb - 0.1), yaw=rnd.uniform(-0.04, 0.04))
      bar(V3((-W_ / 2 - 0.08, yy, zb - 0.05)), V3((W_ / 2 + 0.08, yy, zb - 0.05)), 0.05, 'oak_log', sides=9)
  else:
    for yy in (y0 - 0.15, y0 - L_ + 0.1): bar(V3((-W_ / 2 - 0.08, yy, zb / 2)), V3((W_ / 2 + 0.08, yy, zb / 2)), zb / 2, 'oak_log', sides=9)
  panel(V3((0, y0 - L_ / 2, zb + 0.015)), (W_, L_, 0.03), 'gate_oak_grey', bevel=0.2)
  hz = zb + 0.045   # hinge line at the nozzle end
  top = panel(V3((0, 0, 0)), (W_, L_, 0.03), 'gate_oak_grey', bevel=0.2)
  top.data.transform(Matrix.Translation(V3((0, -L_ / 2, 0.015)))); top.data.transform(Matrix.Rotation(-th, 4, 'X')); top.data.transform(Matrix.Translation(V3((0, y0, hz))))
  hy_ = y0 - (L_ - 0.05) * math.cos(th); hz_ = hz + (L_ - 0.05) * math.sin(th) + 0.03
  tube([V3((0, hy_, hz_)), V3((0, hy_ - 0.02, hz_ + 0.18)), V3((0, hy_ - 0.03, hz_ + 0.34))], 0.022, 'gate_oak_grey', taper=0.0, seg=8)
  hide = 'hide'
  bm = bmesh.new()   # the leather: a wedge between the boards, sides drawn in a little (pleated hide)
  for (yy, zt_) in ((y0 - 0.02, hz + 0.005), (y0 - L_ + 0.02, hz + 0.02 + (L_ - 0.04) * math.sin(th) - 0.01)):
    for xx in (-W_ / 2 + 0.02, W_ / 2 - 0.02):
      bm.verts.new((xx, yy, zb + 0.032)); bm.verts.new((xx * 0.97, yy, zt_))
  bmesh.ops.convex_hull(bm, input=bm.verts[:])
  me = bpy.data.meshes.new('leather'); bm.to_mesh(me); bm.free(); lo = bpy.data.objects.new('leather', me); bpy.context.collection.objects.link(lo)
  me.uv_layers.new(); log_uv(lo); finish(lo, hide)
  tube([V3((0, y0 + 0.03, zb + 0.04)), V3((0, -hy / 2 - 0.12, tz - 0.05))], 0.025, 'gate_oak_grey', taper=0.2, seg=8)   # wooden nozzle into the tuyere
  mover('bellows', 'rotate', (1, 0, 0), (0, y0, hz), [box_r((-W_ / 2 - 0.03, y0 - L_ - 0.06, hz - 0.012 + 0.0), (W_ / 2 + 0.03, y0 + 0.005, hz_ + 0.4))], 'pump', reach_from='blow',
        range_deg=[0, int(F['open_deg']) - 1],   # built open; a +x turn presses it shut (duet 12 Dec: [-13, 0] swept it wider open, never down)
        flex=[box_r((-W_ / 2, y0 - L_, zb + 0.03), (W_ / 2, y0, hz_)), box_r((-0.06, y0 - 0.03, zb), (0.06, y0 + 0.1, hz + 0.08))], journal_r=0.02,   # flex: leather sides and the hide-lashed nozzle joint
        board_l=L_, board_w=W_, open_deg=F['open_deg'])
  link('leather', [box_r((-W_ / 2 + 0.005, y0 - L_ + 0.01, zb + 0.025), (W_ / 2 - 0.005, y0 - 0.01, hz_))], (None, (0, y0, hz)), ('bellows', None), 'fold',
       open_deg=F['open_deg'], hinge_axis=[1, 0, 0])   # the hide sides fan from the bottom board (0) to the top board (1)
  feat('bellows_handle', 'control', V3((0, hy_ - 0.03, hz_ + 0.3)), reach_from='blow', does='pump: lift and press the top board')
  # stone anvil, hammerstone, wooden tongs, a hollowed-log quench trough with water
  ax_ = hx / 2 + 0.45
  stone((ax_, 0.05, 0.0), (0.42, 0.34, 0.42), yaw=0.2, mat=FIELD[1])
  stone((ax_ + 0.05, 0.0, 0.42), (0.11, 0.08, 0.07), yaw=0.6, mat=FIELD[0])
  for sgn in (-1, 1): bar(V3((hx / 2 - 0.05, -hy / 2 + 0.12 + sgn * 0.015, hh + 0.015)), V3((hx / 2 - 0.55, -hy / 2 + 0.12 - sgn * 0.02, hh + 0.02)), 0.012, 'gate_oak_grey', sides=6)
  lash(V3((hx / 2 - 0.2, -hy / 2 + 0.12, hh + 0.015)), V3((1, 0, 0)), 0.03)
  tc = V3((ax_ - 0.05, 0.6, 0.34)); open_vessel(tc, (0.46, 0.34, 0.24), 'gate_oak_grey', wall=0.035)   # a hewn tub beside the anvil
  wm = _mat('quench_water', None, 'brown_mud_02', 3.0, target=(0.02, 0.022, 0.018), rough=0.1, smooth=True)
  panel(V3((tc.x, tc.y, tc.z - 0.14)), (0.44, 0.32, 0.01), wm, bevel=0.3)
  feat('quench_trough', 'holder', tc, r=0.16, depth=0.1, reach_from='smith', tags=['quench'], does='water to quench the hot work')
  feat('anvil', 'control', V3((ax_, 0.05, 0.42)), reach_from='smith', tags=['anvil'], does='the stone the work is hammered on')
  USE.append(('blow', 0.0, y0 - L_ - 0.25, 0.0)); USE.append(('smith', ax_ + 0.45, 0.12, 0.0))
  print('WORKS_FORGE hearth %.2f x %.2f x %.2f, bellows %.2f x %.2f open %d deg' % (hx, hy, hh, L_, W_, F['open_deg']))


# ------------------------------------------------------------------------------------------------ era IV treadwheel crane
def treadwheel_crane():
  R, W = F['wheel_r'], F['wheel_w']; zax = R + F.get('wheel_clear', 0.45); ra = F['axle_r']; rd = F['drum_r']
  yA = W / 2 + 0.2   # A-frame plane: clear of the rims (rim tube r 0.06) and spokes
  yr0, yr1 = yA + 0.18, yA + 0.62; yr = (yr0 + yr1) / 2   # the rope drum on the axle outside the +y A-frame; the jib works in its plane
  yo = yr1 + 0.14   # outer bearing post
  xm = R + 0.7; zm = F['mast_h']; xt = xm + F['jib_reach']; xb = -R - 0.4
  # footing: field-stone pads under oak sills (sills along x under each A-frame, cross sills tie them), mast pad
  zs = 0.1; hs = 0.24
  for sy in (-1, 1):
    for x_ in (xb + 0.2, -1.25, 1.25, xm):
      stone((x_, sy * yA, 0.0), (0.42, 0.36, zs + 0.02), yaw=rnd.uniform(-0.1, 0.1))
    panel(V3(((xb + xm + 0.3) / 2, sy * yA, zs + hs / 2)), (xm + 0.3 - xb, 0.22, hs), 'oak', bevel=0.08)
  for x_ in (xb + 0.2, xm):
    panel(V3((x_, (yo + 0.2 - yA - 0.11) / 2, zs + hs + hs / 2)), (0.22, yo + 0.2 + yA + 0.11, hs), 'oak', bevel=0.08)
  ztop = zs + 2 * hs
  stone((0, yo, 0.0), (0.4, 0.34, ztop), yaw=0.05)
  # A-frames: two raking legs meeting at a bearing block that carries the axle's journals; a collar tie halfway up
  for sy in (-1, 1):
    y = sy * yA
    for sx in (-1, 1):
      bar(V3((sx * 1.25, y, zs + hs)), V3((sx * 0.16, y, zax + 0.12)), 0.085, 'oak', sides=8)
    zt_ = zs + hs + (zax - zs - hs) * 0.45; xt_ = 1.25 - (1.25 - 0.16) * 0.45
    bar(V3((-xt_ - 0.05, y, zt_)), V3((xt_ + 0.05, y, zt_)), 0.06, 'oak', sides=8)
    bore(panel(V3((0, y, zax)), (0.46, 0.2, 0.34), 'oak', bevel=0.1), (0, y - 0.2, zax), (0, y + 0.2, zax), ra + 0.004)
  bore(panel(V3((0, yo, (ztop + zax + 0.17) / 2)), (0.22, 0.2, zax + 0.17 - ztop), 'oak', bevel=0.08), (0, yo - 0.2, zax), (0, yo + 0.2, zax), ra + 0.004)   # outer post (holds the axle's far end)
  # the axle: a turned oak shaft through both A-frames and the outer post; many rings so each face lies in one region
  ys = [-yA - 0.22 + k * 0.05 for k in range(int((yo + 0.16 + yA + 0.22) / 0.05) + 1)]
  tube([V3((0, y, zax)) for y in ys], ra, 'oak', taper=0.0, seg=16, wide=1.0, tall=1.0)
  tube([V3((0, yr0 + k * (yr1 - yr0) / 8, zax)) for k in range(9)], rd, 'oak_log', taper=0.0, seg=20, wide=1.0, tall=1.0)
  rope = _mat('rope', None, 'hessian_230', 8.0, target=(0.20, 0.15, 0.09), contrast=0.7); rr_ = F['rope_d'] / 2
  for q in range(int(F.get('rope_turns', 10))): ring(V3((0, yr0 + 0.06 + q * 2.2 * rr_, zax)), rd + rr_ * 0.8, rr_, rope, seg=40, rseg=6, axis='y')
  # the wheel: two rims, radial spokes from hubs on the axle, tread boards round the inside
  for sy in (-1, 1):
    y = sy * W / 2
    ring(V3((0, y, zax)), R, 0.06, 'oak', seg=120, rseg=8, axis='y')
    disc(V3((0, y, zax)), 0.24, 0.12, 'oak', seg=24, axis='y')
    for k in range(8):
      a = k * math.pi / 4 + (0.0 if sy > 0 else math.pi / 8)
      bar(V3((math.cos(a) * 0.2, y, zax + math.sin(a) * 0.2)), V3((math.cos(a) * (R - 0.04), y, zax + math.sin(a) * (R - 0.04))), 0.045, 'oak', sides=8)
  nb = F.get('treads', 72)
  for k in range(nb):
    a = 2 * math.pi * k / nb; rb = R - 0.06 - 0.02
    panel(V3((math.cos(a) * rb, 0, zax + math.sin(a) * rb)), (0.11, W + 0.1, 0.035), 'oak', pitch=math.pi / 2 - a, bevel=0.15)
  mover('wheel', 'rotate', (0, 1, 0), (0, 0, zax),
        [cyl_r((0, -W / 2 - 0.1, zax), (0, W / 2 + 0.1, zax), R + 0.09), cyl_r((0, -yA - 0.24, zax), (0, -yA - 0.105, zax), ra + 0.03),
         cyl_r((0, -yA + 0.105, zax), (0, yA - 0.105, zax), ra + 0.03), cyl_r((0, yA + 0.105, zax), (0, yo - 0.105, zax), rd + 0.06),
         cyl_r((0, yo + 0.105, zax), (0, yo + 0.2, zax), ra + 0.03)],
        'tread', reach_from='tread', journal_r=ra, wheel_r=R, drum_r=rd + rr_, rpm_work=[1, 6],
        rope={'r': rd + rr_, 'leave_at': V3((0.0, yr, zax + rd + rr_)), 'toward_at': V3((xm * 0.5, yr, (zax + zm) / 2 + 0.8))},
        flex=[box_r((0.0, yr0 - 0.02, zax), (xm - 0.1, yr1 + 0.02, zm + 0.3))])   # the rope paying off the drum
  # mast, jib and strut in the drum's plane; back stay to the pad by the wheel
  bm_, bj = F['mast_b'], F['jib_b']
  panel(V3((xm, yr, (zs + 2 * hs + zm) / 2)), (bm_, bm_, zm - zs - 2 * hs), 'oak', bevel=0.06)
  panel(V3(((xm - 0.45 + xt + 0.25) / 2, yr, zm + bj / 2)), (xt + 0.25 - xm + 0.45, bj, bj), 'oak', bevel=0.06)
  bar(V3((xm + bm_ / 2, yr, zm - 1.7)), V3((xm + 1.5, yr, zm - 0.02)), 0.08, 'oak', sides=8)   # strut under the jib
  bar(V3((xm - bm_ / 2, yr, zm - 0.5)), V3((0.55, yr, ztop - 0.05)), 0.075, 'oak', sides=8)   # back stay
  stone((0.45, yr, 0.0), (0.42, 0.36, ztop - 0.04), yaw=0.1)
  # sheaves: one at the mast head, one at the jib tip (discs on pins), the rope over them and down to the hook
  rs_ = 0.14 + F['rope_d'] / 2 + 0.003; zsh = zm + bj + 0.14   # rope over the sheaves: 3 mm air to their rims
  for k_, x_ in enumerate((xm - 0.05, xt)):
    disc(V3((x_, yr, zm + bj + 0.14)), 0.14, 0.07, 'oak', seg=24, axis='y')
    # each sheave turns on a fixed hardwood pin between two oak cheeks pegged to the jib top (it sat loose on the jib: rig.py's pivot gate)
    bar(V3((x_, yr - 0.1, zm + bj + 0.14)), V3((x_, yr + 0.1, zm + bj + 0.14)), 0.026, 'oak', sides=10)
    for sy_ in (-1, 1): panel(V3((x_, yr + sy_ * 0.075, zm + bj + 0.11)), (0.34, 0.025, 0.22), 'oak', bevel=0.12)
    # the sheaves turn under the running rope (whole: the rope lies on the rim, a region alone can't part them)
    mover('sheave_%s' % ('mast', 'jib')[k_], 'rotate', (0, 1, 0), (x_, yr, zm + bj + 0.14), [cyl_r((x_, yr - 0.06, zm + bj + 0.14), (x_, yr + 0.06, zm + bj + 0.14), 0.16)],
          'lift', whole=True, journal_r=0.03, flex=[box_r((xm - 0.3, yr - 0.05, zsh + 0.1), (xt + 0.3, yr + 0.05, zsh + rs_ + 0.03)),
                                                                    box_r((xm * 0.5 - 0.1, yr - 0.05, (zax + zm) / 2 + 0.7), (xm - 0.05, yr + 0.05, zsh + 0.05))],   # the rope running onto and over them
          couple={'to': 'wheel', 'kind': 'sheave', 'r': 0.14, 'at': V3((x_, yr, zm + bj + 0.14 + 0.14)), 'toward_at': V3((x_ + 1.0, yr, zm + bj + 0.28))})
  zh = F['load_h'] + 0.55
  # the rope lies ON the sheaves (3 mm air to their rims: a rope end resting against a turning rim reads as a jam)
  rs_ = 0.14 + rr_ + 0.003; zsh = zm + bj + 0.14
  tube([V3((0.0, yr, zax + rd + rr_)), V3((xm * 0.5, yr, (zax + zm) / 2 + 0.8)), V3((xm - 0.05 - rs_, yr, zsh))], rr_, rope, taper=0.0, seg=6)
  tube([V3((xm - 0.05, yr, zsh + rs_)), V3((xt, yr, zsh + rs_))], rr_, rope, taper=0.0, seg=6)
  tube([V3((xt + rs_, yr, zsh)), V3((xt + rs_, yr, (zm + zh) / 2)), V3((xt + rs_, yr, zh + 0.12))], rr_, rope, taper=0.0, seg=6)
  # the load: a dressed stone block in a rope sling, the hook a forked oak crook
  lx, ly, lh = F['load_l'], F['load_w'], F['load_h']; xl = xt + rs_
  stone((xl, yr, 0.0), (lx, ly, lh), yaw=0.03, mat=FIELD[1])
  for sx in (-1, 1):
    tube([V3((xl + sx * lx * 0.3, yr - ly / 2 - 0.02, 0.06)), V3((xl + sx * lx * 0.3, yr - ly / 2 - 0.03, lh)), V3((xl + sx * 0.05, yr, zh - 0.02))], rr_, rope, taper=0.0, seg=6)
    tube([V3((xl + sx * lx * 0.3, yr + ly / 2 + 0.02, 0.06)), V3((xl + sx * lx * 0.3, yr + ly / 2 + 0.03, lh)), V3((xl + sx * 0.05, yr, zh - 0.02))], rr_, rope, taper=0.0, seg=6)
  tube([V3((xl, yr, zh + 0.14)), V3((xl, yr, zh - 0.04)), V3((xl + 0.07, yr, zh - 0.1)), V3((xl + 0.12, yr, zh - 0.02))], 0.025, 'oak', taper=0.1, seg=8)
  mover('load', 'slide', (0, 0, 1), (xl, yr, 0.0), [box_r((xl - lx / 2 - 0.1, yr - ly / 2 - 0.1, -0.01), (xl + lx / 2 + 0.1, yr + ly / 2 + 0.1, zh + 0.16))],
        'lift', reach_from='rig', path=[[0, 0, F['lift_m']]], travel_m=F['lift_m'], load_kg=round(lx * ly * lh * 2700 * 0.9),
        flex=[box_r((xl - 0.05, yr - 0.05, zh + 0.16), (xl + 0.05, yr + 0.05, zm + bj + 0.3))],
        couple={'to': 'wheel', 'kind': 'rope', 'sign': -1})   # rope paid out lets the load down; wound in lifts it
  link('fall', [cyl_r((xl, yr, zh + 0.09), (xl, yr, zsh + 0.02), 0.03)], (None, (xl, yr, zsh)), ('load', (xl, yr, zh + 0.12)), 'rope')
  feat('treads', 'control', V3((0, 0, zax - R + 0.05)), reach_from='tread', does='walk the treads and the wheel turns, winding the rope on the axle')
  feat('hook', 'control', V3((xl, yr, zh)), reach_from='rig', tags=['hook'], does='the sling goes on the crook; the load rises when the wheel is walked')
  feat('jib', 'control', V3((xt, yr, zm)), tags=['jib'], does='carries the rope out over the load')
  USE.append(('tread', 0.0, 0.0, zax - R + 0.05)); USE.append(('rig', xl - lx / 2 - 0.25, yr - 0.35, 0.0))
  print('WORKS_CRANE wheel R %.2f W %.2f axle z %.2f drum r %.3f mast %.2f jib tip x %.2f' % (R, W, zax, rd + rr_, zm, xt))


# ------------------------------------------------------------------------------------------------ era IV overshot water mill (the mill works)
def annulus(c, R0, R1, t, mat, seg=64, axis='y'):
  """a closed flat ring (wheel shroud, millstone with its eye) centred at c, axis along y (or z): built as a lathe of
  its rectangular section so it weighs right (bmesh solidify on a ring gave near-zero volume, 11 Dec)"""
  bm = bmesh.new(); sec = ((R0, -t / 2), (R1, -t / 2), (R1, t / 2), (R0, t / 2)); rows = []
  for i in range(seg):
    a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a)
    rows.append([bm.verts.new(V3((ca * r, h, sa * r)) if axis == 'y' else (V3((h, ca * r, sa * r)) if axis == 'x' else V3((ca * r, sa * r, h)))) for (r, h) in sec])
  for i in range(seg):
    for j in range(4): bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % 4], rows[i][(j + 1) % 4]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  for v in bm.verts: v.co += V3(c)
  me = bpy.data.meshes.new('ring_solid'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('ring_solid', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def water_mill():
  R, W = F['wheel_r'], F['wheel_w']; zax = R + F.get('wheel_clear', 0.3); ra = F['axle_r']; dp = F['bucket_depth']; nbk = F['buckets']
  yg = F['gear_y']; Rg = F['gear_r']; ncog = F['cogs']; rl = F['lantern_r']; nst = F['staves']
  yl = yg + 0.1 + rl   # lantern axis: its near staves sit ~5 cm into the face wheel's cogs (cog tips at yg + 0.13)
  zl0, zl1 = zax + Rg - 0.2, zax + Rg + 0.12   # lantern span (the cogs at the face wheel's top pass through it)
  zf = F['floor_z']; Rs, ts = F['stone_r'], F['stone_t']; rsft = 0.06
  zfl = zf + 0.04; ztop = zfl + 2 * ts + 0.008; zbt = zl0 - 0.09
  # piers: dry-stone blocks under the axle's journals either side of the wheel, oak bearing blocks on top
  for y_ in (-W / 2 - 0.3, W / 2 + 0.28):
    stone((0, y_, 0.0), (0.5, 0.34, zax - ra - 0.12), yaw=rnd.uniform(-0.05, 0.05))
    bore(panel(V3((0, y_, zax - ra - 0.06 + 0.17)), (0.4, 0.22, 0.34), 'oak', bevel=0.1), (0, y_ - 0.2, zax), (0, y_ + 0.2, zax), ra + 0.004)
  # the axle: a big oak shaft from the outer pier through the inner one to the face wheel (many rings: one region each)
  y0a, y1a = -W / 2 - 0.45, yg + 0.12
  tube([V3((0, y0a + k * 0.05, zax)) for k in range(int((y1a - y0a) / 0.05) + 1)], ra, 'oak', taper=0.0, seg=16, wide=1.0, tall=1.0)
  # the wheel: two shrouds, a sole of boards round the inside, angled bucket boards between the shrouds, arms to hubs
  for sy in (-1, 1): annulus((0, sy * (W / 2 + 0.02), zax), R - dp, R, 0.04, 'oak', seg=96)
  ns = 48
  for k in range(ns):   # sole boards (the buckets' floor)
    a = 2 * math.pi * k / ns; rb = R - dp - 0.012
    panel(V3((math.cos(a) * rb, 0, zax + math.sin(a) * rb)), (2 * math.pi * rb / ns + 0.004, W - 0.004 - (k % 2) * 0.004, 0.024), 'oak', pitch=math.pi / 2 - a, bevel=0.1)   # neighbours overlap 4 mm: alternate their ends 2 mm (flush ends z-fought)
  for k in range(nbk):   # bucket boards: start at the sole and lean forward (the turning direction is -y about +y, top moving +x)
    a = 2 * math.pi * k / nbk; c0 = V3((math.cos(a) * (R - dp * 0.5), 0, zax + math.sin(a) * (R - dp * 0.5)))
    panel(c0, (dp * 1.05, W - 0.016, 0.022), 'oak', pitch=-a + math.radians(F.get('bucket_lean', 25)), bevel=0.1)   # ends 4 mm inside the sole's (flush ends z-fought)
  for sy in (-1, 1):
    y = sy * (W / 2 - 0.03)
    disc(V3((0, y, zax)), ra + 0.12, 0.14, 'oak', seg=20, axis='y')
    for k in range(6):
      a = k * math.pi / 3 + (0.0 if sy > 0 else math.pi / 6)
      bar(V3((math.cos(a) * (ra + 0.08), y, zax + math.sin(a) * (ra + 0.08))), V3((math.cos(a) * (R - dp - 0.03), y, zax + math.sin(a) * (R - dp - 0.03))), 0.05, 'oak', sides=8)
  # face wheel (pit wheel) on the axle's inner end: a disc with cogs standing out of its +y face near the rim
  disc(V3((0, yg - 0.0, zax)), Rg, 0.08, 'oak', seg=48, axis='y')
  for k in range(ncog):
    a = 2 * math.pi * (k + 0.5) / ncog   # half a pitch round: at rest a stave sits between two cogs at the top
    panel(V3((math.cos(a) * (Rg - 0.06), yg + 0.082, zax + math.sin(a) * (Rg - 0.06))), (0.045, 0.096, 0.07), 'oak', pitch=math.pi / 2 - a, bevel=0.2)   # foot 6 mm into the disc (flush on its face it z-fought), tips unchanged
  # the stones' mover is declared first: its stave-thin regions take the staves before the wheel's cog region
  # (the cogs and staves interleave, so the two can't be told apart by a solid region alone)
  # a stave stands at the lantern's near point (toward the face wheel, -y), centred between the two top cogs: 2 cm air
  # each side at rest (staves at 2 pi k / n left the near pair 1 cm into the cogs; works/rig.py's coupled turn caught it)
  sa = [2 * math.pi * k / nst - math.pi / 2 for k in range(nst)]
  st_regs = [cyl_r((math.cos(a) * rl, yl + math.sin(a) * rl, zl0 - 0.01), (math.cos(a) * rl, yl + math.sin(a) * rl, zl1 + 0.01), 0.03) for a in sa]
  st_regs += [cyl_r((0, yl, z_ - 0.03), (0, yl, z_ + 0.03), rl + 0.04) for z_ in (zl0, zl1)]
  mover('stones', 'rotate', (0, 0, 1), (0, yl, 0), st_regs + [cyl_r((0, yl, zl0 - 0.03), (0, yl, zf - 0.01), rsft + 0.02),
        cyl_r((0, yl, zfl + ts + 0.004), (0, yl, ztop + 0.04), Rs + 0.02), cyl_r((0, yl, zbt + 0.07), (0, yl, zl0 - 0.03), rsft + 0.02),
        cyl_r((0, yl, zfl - 0.04), (0, yl, zfl + ts + 0.004), 0.09)],
        'grind', reach_from='grind', journal_r=rsft, lantern_r=rl, staves=nst, stone_r=Rs, stone_t=ts,
        couple={'to': 'wheel', 'kind': 'gear', 'ratio': ncog / nst})
  rimR = R + 0.04
  mover('wheel', 'rotate', (0, 1, 0), (0, 0, zax),
        [cyl_r((0, -W / 2 - 0.06, zax), (0, W / 2 + 0.06, zax), rimR + 0.03), cyl_r((0, y0a - 0.02, zax), (0, -W / 2 - 0.3 - 0.115, zax), ra + 0.03),
         cyl_r((0, -W / 2 - 0.3 + 0.115, zax), (0, -W / 2 - 0.06, zax), ra + 0.03), cyl_r((0, W / 2 + 0.06, zax), (0, W / 2 + 0.28 - 0.115, zax), ra + 0.03),
         cyl_r((0, W / 2 + 0.28 + 0.115, zax), (0, yg - 0.045, zax), ra + 0.03), cyl_r((0, yg - 0.045, zax), (0, yg + 0.14, zax), Rg + 0.02)],
        'turn', reach_from='race', journal_r=ra, wheel_r=R, bucket_depth=dp, buckets=nbk, wheel_w=W, cogs=ncog, gear_r=Rg - 0.06)
  # the hurst: six oak posts carrying the stone floor; a bridge tree under the lantern carries the upright shaft's foot
  posts = [(sx * 0.78, y_) for sx in (-1, 1) for y_ in (yl - 0.6, yl, yl + 0.8)]
  for (x_, y_) in posts:
    stone((x_, y_, 0.0), (0.26, 0.26, 0.12), yaw=rnd.uniform(0, 1))
    panel(V3((x_, y_, (0.12 + zf - 0.17) / 2)), (0.16, 0.16, zf - 0.17 - 0.12), 'oak', bevel=0.08)   # stops under the floor beam it carries (a post through the beam left coplanar faces: qa coincident)
  panel(V3((0, yl, zbt)), (1.70, 0.15, 0.14), 'oak', bevel=0.08)   # bridge tree, tenoned into the posts (ends and sides inside their faces)
  for sx in (-1, 1): panel(V3((sx * 0.78, yl + 0.1, zf - 0.09)), (0.18, 1.58, 0.16), 'oak', bevel=0.08)   # floor beams along y
  nb_ = 8; bw = 1.72 / nb_
  for k in range(nb_):   # floor boards across, the two by the shaft cut short round it
    x_ = -0.86 + (k + 0.5) * bw
    if abs(x_) < bw:
      for sgn in (-1, 1):
        y_a, y_b = (yl + 0.11, yl + 0.86) if sgn > 0 else (yl - 0.66, yl - 0.11)
        panel(V3((x_, (y_a + y_b) / 2, zf + 0.02)), (bw - 0.006, y_b - y_a, 0.04), 'oak', bevel=0.1)
    else: panel(V3((x_, yl + 0.1, zf + 0.02)), (bw - 0.006, 1.52, 0.04), 'oak', bevel=0.1)
  # the stones: bed stone fixed on the floor (eye clear of the shaft), runner turning on it, both dressed granite
  for (z0, mt) in ((zfl, 'granite_b'), (zfl + ts + 0.008, 'granite_c')):
    jitter(annulus((0, yl, z0 + ts / 2), 0.12, Rs, ts, mt, seg=48, axis='z'), 0.004)
  # upright shaft from the bridge tree up through the floor and the bed stone's eye into a rynd under the runner
  tube([V3((0, yl, zbt + 0.07)), V3((0, yl, (zbt + ztop) / 2)), V3((0, yl, ztop - 0.02))], rsft, 'oak', taper=0.0, seg=12, wide=1.0, tall=1.0)
  panel(V3((0, yl, zfl + ts + 0.008 + ts / 2)), (0.24, 0.06, 0.05), 'oak', bevel=0.2)   # the rynd across the runner's eye
  # lantern pinion: two discs and staves round the shaft
  for z_ in (zl0, zl1): disc(V3((0, yl, z_)), rl + 0.02, 0.05, 'oak', seg=24)
  for a in sa: bar(V3((math.cos(a) * rl, yl + math.sin(a) * rl, zl0)), V3((math.cos(a) * rl, yl + math.sin(a) * rl, zl1)), 0.018, 'oak', sides=8)

  # hopper on a light frame over the runner's eye, grain in it; a meal sack by the stones
  zh = ztop + 0.35; hr = F['hopper_r']
  for (dx, dy) in ((-0.4, -0.4), (0.4, -0.4), (-0.4, 0.4), (0.4, 0.4)):   # upright legs stand clear of the runner's edge
    bar(V3((dx, yl + dy, zfl)), V3((dx, yl + dy, zh + 0.02)), 0.025, 'oak', sides=6)
  for d_ in (-0.4, 0.4):
    bar(V3((-0.43, yl + d_, zh - 0.02)), V3((0.43, yl + d_, zh - 0.02)), 0.022, 'oak', sides=6)
    bar(V3((d_, yl - 0.43, zh + 0.02)), V3((d_, yl + 0.43, zh + 0.02)), 0.022, 'oak', sides=6)
  for dy in (-0.17, 0.17): bar(V3((-0.42, yl + dy, zh + 0.06)), V3((0.42, yl + dy, zh + 0.06)), 0.022, 'oak', sides=6)   # cradle bars under the hopper
  open_vessel(V3((0, yl, zh + 0.5)), (hr, hr, 0.40), 'oak', wall=0.02, round_=True)
  grain = _mat('grain', None, 'brown_mud_02', 10.0, target=(0.33, 0.25, 0.13), contrast=0.5)
  disc(V3((0, yl, zh + 0.5 - 0.19)), hr - 0.005, 0.02, grain, seg=24)
  bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.2)
  for v in bm.verts: v.co = V3((v.co.x * 0.9, v.co.y * 0.8, max(v.co.z, -0.15) * 1.3)) + V3((0.62, yl - 0.58, zfl + 0.2))
  me = bpy.data.meshes.new('sack'); bm.to_mesh(me); bm.free(); so = bpy.data.objects.new('sack', me); bpy.context.collection.objects.link(so)
  me.uv_layers.new(); log_uv(so); jitter(so, 0.01); finish(so, _mat('sacking', None, 'hessian_230', 5.0, target=(0.17, 0.13, 0.08), contrast=0.7))
  # ladder up to the stone floor on the +x side
  xl0, xl1 = 1.55, 0.9
  for dy in (-0.22, 0.22): bar(V3((xl0, yl + dy, 0.0)), V3((xl1, yl + dy, zf + 0.6)), 0.035, 'oak', sides=8)
  for k in range(1, int(zf / 0.3) + 1):
    t_ = k * 0.3 / (zf + 0.6); bar(V3((xl0 + (xl1 - xl0) * t_, yl - 0.24, (zf + 0.6) * t_)), V3((xl0 + (xl1 - xl0) * t_, yl + 0.24, (zf + 0.6) * t_)), 0.02, 'oak', sides=6)
  # head race: a plank flume on trestles bringing the stream over the wheel's top, dark water in it
  zfb = zax + R + 0.1; fw = W - 0.1; xe = 0.25; x0 = -F['flume_l']
  panel(V3(((x0 + xe) / 2, 0, zfb)), (xe - x0, fw + 0.07, 0.04), 'oak', bevel=0.1)   # 5 mm inside the sides' outer faces (flush read as z-fight)
  for sy in (-1, 1): panel(V3(((x0 + xe) / 2, sy * (fw / 2 + 0.02), zfb + 0.13)), (xe - x0, 0.04, 0.26), 'oak', bevel=0.1)
  wm = _mat('mill_water', None, 'brown_mud_02', 3.0, target=(0.02, 0.025, 0.022), rough=0.08, smooth=True)
  panel(V3(((x0 + xe) / 2 - 0.02, 0, zfb + 0.07)), (xe - x0 - 0.06, fw - 0.01, 0.01), wm, bevel=0.3)
  for xt_ in (x0 + 0.3, -R - 0.2):
    for sy in (-1, 1): bar(V3((xt_, sy * (fw / 2 + 0.2), 0.0)), V3((xt_, sy * (fw / 2 - 0.05), zfb - 0.03)), 0.06, 'oak', sides=8)
    panel(V3((xt_, 0, zfb - 0.06)), (0.14, fw + 0.4, 0.1), 'oak', bevel=0.1)
  # sluice: a board in two guide posts across the flume's head, drawn up (open); dropped, it stops the wheel
  for sy in (-1, 1): bar(V3((x0 + 0.3, sy * (fw / 2 + 0.07), zfb - 0.02)), V3((x0 + 0.3, sy * (fw / 2 + 0.07), zfb + 0.62)), 0.035, 'oak', sides=8)
  panel(V3((x0 + 0.3, 0, zfb + 0.36)), (0.035, fw + 0.1, 0.32), 'oak', bevel=0.1)
  bar(V3((x0 + 0.3, 0, zfb + 0.52)), V3((x0 + 0.3, 0, zfb + 0.72)), 0.025, 'oak', sides=6)   # lifting handle
  # tail race: a shallow stone-edged channel under the wheel
  for sy in (-1, 1):
    for k in range(10):
      xk, yk = -R - 0.2 + k * (2 * R + 1.2) / 9, sy * (W / 2 + 0.12)
      if any(abs(xk - px) < 0.2 + hx and abs(yk - py) < 0.1 + hy for (px, py, hx, hy) in [(0, y_, 0.26, 0.18) for y_ in (-W / 2 - 0.3, W / 2 + 0.28)] + [(x_, y_, 0.19, 0.19) for (x_, y_) in posts]): continue   # a pier or post footing stands there
      stone((xk, yk, 0.0), (0.36, 0.17, 0.13), yaw=rnd.uniform(-0.1, 0.1))
  disc(V3((R * 0.1, 0, 0.012)), R * 0.55, 0.012, wm, seg=32)
  feat('runner', 'control', V3((0, yl, ztop)), reach_from='grind', does='the runner turns on the bed stone; grain from the hopper is ground between them')
  feat('hopper', 'holder', V3((0, yl, zh + 0.5)), r=hr * 0.65, depth=0.15, reach_from='grind', tags=['hopper'], does='holds grain that trickles into the runner\'s eye')
  feat('meal_sack', 'control', V3((0.62, yl - 0.58, zfl + 0.44)), reach_from='grind', tags=['sack'], does='the meal is bagged here')
  feat('sluice', 'control', V3((x0 + 0.3, 0, zfb + 0.36)), reach_from='race', tags=['sluice'], does='a board dropped across the flume stops the wheel')
  feat('wheel', 'control', V3((0, 0, zax - R)), tags=['wheel'], does='water falls into the buckets on the near side of the top and its weight turns the wheel')
  USE.append(('grind', 0.62, yl + 0.25, zfl)); USE.append(('climb', 1.85, yl, 0.0)); USE.append(('race', x0 + 0.3, -0.75, 0.0))
  print('WORKS_MILL wheel R %.2f W %.2f axle z %.2f face wheel R %.2f cogs %d lantern r %.3f staves %d floor %.2f' % (R, W, zax, Rg, ncog, rl, nst, zf))


# ------------------------------------------------------------------------------------------------ era IV timber jetty on piles
def timber_jetty():
  L, Wd = F['deck_l'], F['deck_w']; zw = F['water_depth']; zd = zw + F['deck_above_water']; sp = F['bent_sp']; rp = F['pile_r']
  nb = int(round(L / sp)) + 1; xs = [-L / 2 + k * sp for k in range(nb)]; yp = Wd / 2 - 0.12
  pile = 'oak_log'; hs = 0.24; zc = zd - 0.06 - 0.2 - hs / 2   # headstock under the stringers under the planks
  for k, x in enumerate(xs):
    for sy in (-1, 1):   # piles driven into the bed (model ground = bed), slightly raked, weathered dark below the tide line
      tube([V3((x + rnd.uniform(-0.02, 0.02), sy * yp, -0.02)), V3((x, sy * (yp - 0.01), zw)), V3((x, sy * (yp - 0.02), zc + hs / 2 - 0.015))], rp, pile, taper=0.06, seg=12)
    panel(V3((x, 0, zc)), (0.24, Wd + 0.2, hs), 'oak', bevel=0.08)   # headstock
    if k % 2 == 0:   # cross bracing on every other bent, above the low water
      zb0, zb1 = zw - 0.2, zc - hs / 2 - 0.05
      bar(V3((x + 0.16, -yp, zb0)), V3((x + 0.16, yp, zb1)), 0.05, 'oak', sides=8)
      bar(V3((x - 0.16, yp, zb0)), V3((x - 0.16, -yp, zb1)), 0.05, 'oak', sides=8)
  ns = F['stringers']; ys = [-(Wd / 2 - 0.2) + j * (Wd - 0.4) / (ns - 1) for j in range(ns)]
  for y in ys: panel(V3((0, y, zd - 0.06 - 0.1)), (L + 0.3, 0.12, 0.2), 'oak', bevel=0.08)
  pw, gap = F['plank_w'], F['plank_gap']; npk = int((L + 0.3) / (pw + gap))
  for k in range(npk):
    x = -(L + 0.3) / 2 + (k + 0.5) * (pw + gap)
    panel(V3((x, rnd.uniform(-0.03, 0.03), zd - 0.03)), (pw, Wd + rnd.uniform(-0.04, 0.04), 0.05), 'oak', yaw=rnd.uniform(-0.006, 0.006), bevel=0.12)
  # kerb logs along both edges, bollards at the head, a ladder down to the water, a coil of rope
  for sy in (-1, 1): panel(V3((0, sy * (Wd / 2 - 0.08), zd + 0.07)), (L + 0.2, 0.14, 0.14), 'oak', bevel=0.15)
  xb = L / 2 - 0.5
  for sy in (-1, 1):
    tube([V3((xb, sy * (Wd / 2 - 0.35), zd - 0.25)), V3((xb, sy * (Wd / 2 - 0.35), zd + 0.35)), V3((xb, sy * (Wd / 2 - 0.35), zd + F['bollard_h']))], F['bollard_r'], 'oak_log', taper=0.0, seg=14, wide=1.0, tall=1.0)
  xl = L / 2 + 0.1
  for dy in (-0.22, 0.22): bar(V3((xl, dy, zw - 0.9)), V3((xl, dy, zd + 0.6)), 0.04, 'oak', sides=8)
  for k in range(int((zd - zw + 0.8) / 0.3)): bar(V3((xl, -0.24, zw - 0.6 + k * 0.3)), V3((xl, 0.24, zw - 0.6 + k * 0.3)), 0.022, 'oak', sides=6)
  rope = _mat('rope', None, 'hessian_230', 8.0, target=(0.20, 0.15, 0.09), contrast=0.7)
  for q in range(5):
    r_ = ring(V3((0, 0, 0)), 0.2 - q * 0.015, 0.012, rope, seg=36, rseg=6, axis='y')
    r_.matrix_world = Matrix.Translation(V3((xb - 0.6, Wd / 2 - 0.55, zd + 0.012 + q * 0.022))) @ Matrix.Rotation(math.pi / 2, 4, 'X')
  # no water sheet here: the photo shot puts open water at the function's waterline_m (prop_shot WATERLINE)
  feat('bollard', 'control', V3((xb, Wd / 2 - 0.35, zd + F['bollard_h'])), reach_from='moor', tags=['bollard'], does='mooring lines are made fast round it')
  feat('ladder', 'control', V3((xl, 0.22, zd + 0.5)), reach_from='climb', tags=['ladder'], does='climb down to a boat or the water')
  feat('rope_coil', 'control', V3((xb - 0.6, Wd / 2 - 0.55 + 0.19, zd + 0.06)), reach_from='moor', tags=['rope'], does='a mooring line')
  for k in range(4): USE.append(('walk', -L / 2 + 0.5 + (L - 1.0) * k / 3, 0.0, zd))
  USE.append(('moor', xb - 0.3, 0.25, zd)); USE.append(('climb', xl - 0.4, 0.0, zd))
  print('WORKS_JETTY %.1f x %.1f m deck %.2f m over the water, %d bents, %d planks' % (L, Wd, zd - zw, nb, npk))


# ------------------------------------------------------------------------------------------------ era VI wooden power line pole
def power_pole():
  H = F['pole_h']; r0, r1 = F['pole_r_base'], F['pole_r_top']; za = H - 0.35; La = F['arm_l']
  pole = _mat('pole_wood', None, 'bark_brown_02', 6.0, target=(0.075, 0.055, 0.04), contrast=0.5, rough=0.8)   # creosoted, weathered
  tube([V3((0, 0, -0.05 + k * (H + 0.05) / 10)) for k in range(11)], r0, pole, taper=1 - r1 / r0, seg=16, wide=1.0, tall=1.0)
  disc(V3((0, 0, H + 0.01)), r1 * 1.05, 0.02, pole, seg=16)   # roof cut, capped
  panel(V3((0, 0, za)), (La, 0.09, 0.11), 'pine', bevel=0.1)   # crossarm
  for sx in (-1, 1): bar(V3((sx * 0.05, -0.07, za - 0.62)), V3((sx * 0.55, -0.07, za - 0.06)), 0.018, 'oak', sides=6)   # flat braces
  glaze = _mat('porcelain', None, 'rock_boulder_dry', 8.0, target=(0.16, 0.07, 0.035), contrast=0.15, rough=0.18, smooth=True)
  xs = [-La / 2 + 0.12, -0.35, La / 2 - 0.12]; zi = za + 0.055
  for x in xs:   # wooden pin, a skirted porcelain insulator on it, the conductor tied in its top groove
    bar(V3((x, 0, zi)), V3((x, 0, zi + 0.1)), 0.016, 'oak', sides=8)
    bm = bmesh.new(); prof = [(0.016, 0.0), (0.06, 0.005), (0.055, 0.05), (0.042, 0.06), (0.042, 0.1), (0.034, 0.11), (0.034, 0.125), (0.04, 0.13), (0.0, 0.14)]
    rows = []
    for i in range(20):
      a = 2 * math.pi * i / 20; rows.append([bm.verts.new((x + math.cos(a) * rr, math.sin(a) * rr, zi + 0.05 + h)) for rr, h in prof])
    for i in range(20):
      for j in range(len(prof) - 1): bm.faces.new((rows[i][j], rows[(i + 1) % 20][j], rows[(i + 1) % 20][j + 1], rows[i][j + 1]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('insulator'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('insulator', me); bpy.context.collection.objects.link(o)
    me.uv_layers.new(); log_uv(o); finish(o, glaze)
  cu = _mat('copper_wire', None, 'rock_boulder_dry', 12.0, metal=1.0, target=(0.11, 0.08, 0.06), contrast=0.2, rough=0.45, smooth=True)   # dark weathered copper
  dw = F['wire_d']; Ls = F['stub_l']; sagk = F['stub_sag']
  for x in xs:   # the conductors run on along the line (y) both ways, sagging towards the next poles
    zt = zi + 0.05 + 0.12
    pts = [V3((x, -Ls + 2 * Ls * k / 16, zt - sagk * (((-Ls + 2 * Ls * k / 16) / Ls) ** 2 * 0 + abs((-Ls + 2 * Ls * k / 16) / Ls) ** 1.6))) for k in range(17)]
    tube(pts, dw / 2 * 1.6, cu, taper=0.0, seg=6, wide=1.0, tall=1.0)
  # pole steps (wooden pegs) from 2.4 m up, a ground wire down the pole, a stone at the foot
  for k in range(int((za - 2.4) / 0.4)):
    z_ = 2.4 + k * 0.4; a = math.pi / 2 if k % 2 else -math.pi / 2; rr = r0 + (r1 - r0) * z_ / H
    bar(V3((math.cos(a) * rr * 0.7, math.sin(a) * rr * 0.7, z_)), V3((math.cos(a) * (rr + 0.17), math.sin(a) * (rr + 0.17), z_ + 0.03)), 0.014, 'oak', sides=6)
  tube([V3((r0 * 0.98 * math.cos(2.4), r0 * 0.98 * math.sin(2.4), 0.02 + za * k / 8)) for k in range(9)], 0.003, cu, taper=0.0, seg=5, wide=1.0, tall=1.0)
  for k in range(5): stone((math.cos(k * 1.3) * (r0 + 0.12), math.sin(k * 1.3) * (r0 + 0.12), 0.0), (0.18, 0.14, 0.09), yaw=k * 0.7)
  feat('crossarm', 'control', V3((0, 0, za + 0.06)), tags=['crossarm'], does='carries the three conductors on insulators')
  feat('insulator', 'control', V3((xs[0], 0, zi + 0.18)), reach_from='climb_top', tags=['insulator'], does='porcelain keeps the line\'s current out of the wet pole')
  feat('step', 'control', V3((0, -(r0 + 0.1), 2.4)), reach_from='climb', tags=['step'], does='pegs a lineman climbs by')
  USE.append(('climb', 0.0, -0.6, 0.0)); USE.append(('climb_top', -0.3, -0.3, za - 1.2))
  print('WORKS_POLE %.1f m pole, arm %.1f m, %d conductors d %.1f mm' % (H, La, len(xs), dw * 1000))


# ------------------------------------------------------------------------------------------------ era VI railway track (flat-bottom rail on sleepers)
RAIL_PROFILE = [(-0.065, 0.0), (0.065, 0.0), (0.065, 0.008), (0.012, 0.02), (0.008, 0.03), (0.008, 0.095), (0.016, 0.103), (0.034, 0.108),
                (0.034, 0.135), (0.028, 0.143), (-0.028, 0.143), (-0.034, 0.135), (-0.034, 0.108), (-0.016, 0.103), (-0.008, 0.095),
                (-0.008, 0.03), (-0.012, 0.02), (-0.065, 0.008)]   # an original flat-bottom section ~ 46 kg/m: foot 130 mm, height 143 mm, head 68 mm

def rail_track():
  L = F['track_l']; G = F['gauge']; sp = F['sleeper_sp']; zb = F['ballast_h']
  bal = _mat('ballast', None, 'river_small_rocks', 1.2, target=(0.16, 0.15, 0.14), contrast=0.9)
  # ballast bed: a trapezoid prism (crest 3.0 m, 1:1.5 shoulders), stones scattered along its crest and shoulders
  wtop, wbot = F['ballast_top_w'], F['ballast_top_w'] + 3 * zb
  bm = bmesh.new(); sec = [(-wbot / 2, 0.0), (wbot / 2, 0.0), (wtop / 2, zb), (-wtop / 2, zb)]
  ends = [[bm.verts.new((x0, y, z)) for (y, z) in sec] for x0 in (-L / 2, L / 2)]
  for j in range(4): bm.faces.new((ends[0][j], ends[1][j], ends[1][(j + 1) % 4], ends[0][(j + 1) % 4]))
  bm.faces.new(ends[0][::-1]); bm.faces.new(ends[1])
  bmesh.ops.subdivide_edges(bm, edges=[e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > 1], cuts=24)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('ballast'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('ballast', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); jitter(o, 0.01); finish(o, bal)
  for k in range(60):
    x = rnd.uniform(-L / 2 + 0.1, L / 2 - 0.1); y = rnd.choice((-1, 1)) * rnd.uniform(G / 2 + 0.25, wtop / 2 + 0.2)
    stone((x, y, zb - 0.03 - max(0.0, abs(y) - wtop / 2) * 0.66), (rnd.uniform(0.05, 0.09), rnd.uniform(0.04, 0.07), rnd.uniform(0.035, 0.06)), yaw=rnd.uniform(0, 3), mat=rnd.choice(FIELD[:4]))
  # sleepers: hewn oak, bedded 2/3 into the ballast's crest
  ns = int(L / sp); hs = 0.15; zs = zb - 0.01   # on the crest: sleepers sunk into the ballast mesh baked black AO patches onto its shoulders
  for k in range(ns):
    x = -L / 2 + (k + 0.5) * sp + rnd.uniform(-0.015, 0.015)
    panel(V3((x, rnd.uniform(-0.02, 0.02), zs + hs / 2)), (0.24, F['sleeper_l'], hs), 'oak', yaw=rnd.uniform(-0.012, 0.012), bevel=0.08)
  steel = _mat('rail_steel', None, 'rock_boulder_dry', 10.0, metal=1.0, target=(0.11, 0.065, 0.04), contrast=0.4, rough=0.65, smooth=True)   # rusted web and foot
  head = _mat('rail_head', None, 'rock_boulder_dry', 14.0, metal=1.0, target=(0.42, 0.42, 0.42), contrast=0.15, rough=0.3, smooth=True)    # wheel-polished running band
  zr = zs + hs + 0.012
  for sy in (-1, 1):
    yc = sy * (G / 2 + 0.034)   # gauge is measured between the heads' inner faces
    bm = bmesh.new(); rows = [[bm.verts.new((x0, yc + y, zr + z)) for (y, z) in RAIL_PROFILE] for x0 in (-L / 2, L / 2)]
    n_ = len(RAIL_PROFILE)
    for j in range(n_): bm.faces.new((rows[0][j], rows[1][j], rows[1][(j + 1) % n_], rows[0][(j + 1) % n_]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('rail'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('rail', me); bpy.context.collection.objects.link(o)
    me.uv_layers.new(); log_uv(o); finish(o, steel)
    panel(V3((0, yc, zr + 0.1415)), (L, 0.05, 0.007), head, bevel=0.3)   # the bright running band on the head
    for k in range(ns):   # tie plates and two spikes per rail seat
      x = -L / 2 + (k + 0.5) * sp
      panel(V3((x, yc, zr - 0.006)), (0.18, 0.3, 0.012), steel, bevel=0.2)
      for dy in (-0.075, 0.075): panel(V3((x + 0.03 * (1 if dy > 0 else -1), yc + dy, zr + 0.018)), (0.018, 0.03, 0.035), steel, bevel=0.2)
  feat('rails', 'control', V3((0, G / 2 + 0.034, zr + 0.143)), tags=['rails'], does='wheels with flanges run on the heads, held to gauge by the sleepers')
  feat('sleepers', 'control', V3((-L / 2 + 0.5 * sp, 0.3, zs + hs)), reach_from='walk', tags=['sleepers'], does='spread the wheel loads into the ballast')
  for k in range(3): USE.append(('walk', -L / 2 + 1.0 + (L - 2.0) * k / 2, 0.0, zs + hs))
  USE.append(('roll', 0.0, 0.0, zr + 0.143))
  print('WORKS_TRACK %.1f m, gauge %.3f, %d sleepers at %.2f m' % (L, G, ns, sp))


# ------------------------------------------------------------------------------------------------ era II warp-weighted loom
def warp_loom():
  Wl, Hl = F['frame_w'], F['frame_h']; lean = F['lean_y']; nth = F['threads']; per = F['threads_per_weight']; nw = nth // per
  rb = F['beam_r']; zb = Hl - 0.04; yb = 0.0
  def ywarp(z): return -lean * (1 - z / Hl) - 0.06   # the warp hangs just in front of the uprights' plane
  # uprights leaning back to the top, props behind them (an A-frame instead of a house wall), forks for the beam
  for sx in (-1, 1):
    x = sx * Wl / 2
    tube([V3((x, -lean, 0.0)), V3((x, -lean * 0.5, Hl * 0.5)), V3((x, 0.0, Hl))], 0.055, 'oak', taper=0.12, seg=10)
    bar(V3((x, 0.02, Hl - 0.12)), V3((x, F['prop_y'], 0.0)), 0.04, 'oak', sides=8)
    for sy in (-1, 1): bar(V3((x + sx * 0.0, sy * (rb + 0.025), Hl - 0.02)), V3((x, sy * (rb + 0.03), zb + rb + 0.06)), 0.016, 'oak', sides=6)   # fork pegs
    stone((x, -lean, 0.0), (0.16, 0.16, 0.05), yaw=0.3); stone((x, F['prop_y'], 0.0), (0.14, 0.14, 0.04), yaw=1.1)
  # cloth beam: a turned pole resting in the forks, with peg holes and a lever peg at one end
  tube([V3((-Wl / 2 - 0.16 + k * (Wl + 0.32) / 12, yb, zb)) for k in range(13)], rb, 'oak', taper=0.0, seg=14, wide=1.0, tall=1.0)
  bar(V3((Wl / 2 + 0.12, yb, zb)), V3((Wl / 2 + 0.12, yb - 0.3, zb + 0.02)), 0.014, 'oak', sides=6)   # lever peg through the beam's end
  wool = _mat('wool', None, 'hessian_230', 14.0, target=(0.22, 0.18, 0.12), contrast=0.55, rough=0.95)
  # woven cloth wound on the beam and hanging down a little: a band in the warp plane
  zc0 = zb - F['cloth_h']; bm = bmesh.new(); rows = []
  for i in range(2):
    z = zb - rb if i == 0 else zc0; rows.append([bm.verts.new((-Wl / 2 + 0.12 + (Wl - 0.24) * k / 8, ywarp(z) if i else yb - rb - 0.004, z)) for k in range(9)])
  for k in range(8): bm.faces.new((rows[0][k], rows[0][k + 1], rows[1][k + 1], rows[1][k]))
  bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.006)
  me = bpy.data.meshes.new('cloth'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cloth', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); finish(o, wool)
  tube([V3((-Wl / 2 + 0.12 + k * (Wl - 0.24) / 8, yb, zb)) for k in range(9)], rb + 0.014, wool, taper=0.0, seg=14, wide=1.0, tall=1.0)   # cloth rolled on
  # warp threads: from the cloth's lower edge down to the loom weights, gathered a hand's breadth above each weight
  zw = F['weight_z']; clay = _mat('loom_clay', None, 'brown_mud_02', 6.0, target=(0.2, 0.13, 0.08), contrast=0.6)
  span = Wl - 0.3; gx = [-span / 2 + span * (g + 0.5) / nw for g in range(nw)]
  for t in range(nth):
    x = -span / 2 + span * (t + 0.5) / nth; g = t // per; zg = zw + 0.2
    tube([V3((x, ywarp(zc0), zc0 + 0.004)), V3((x, ywarp(0.9), 0.9)), V3((x + (gx[g] - x) * 0.3, ywarp(zg + 0.25), zg + 0.25)), V3((gx[g], ywarp(zg), zg))], 0.0011, wool, taper=0.0, seg=4, wide=1.0, tall=1.0)
  for g in range(nw):   # a cord loop to each doughnut weight
    yg = ywarp(zw + 0.05); tube([V3((gx[g], ywarp(zw + 0.2), zw + 0.2)), V3((gx[g], yg, zw + 0.06))], 0.0025, wool, taper=0.0, seg=5, wide=1.0, tall=1.0)
    w_ = ring(V3((gx[g], yg, zw)), F['weight_R'], F['weight_r'], clay, seg=24, rseg=10, axis='y'); jitter(w_, 0.002)
  # shed rod (fixed) and heddle rod (pulled forward to open the second shed) on pegs, the weaving sword and yarn
  zs_ = F['shed_z']; zh_ = F['heddle_z']
  bar(V3((-Wl / 2 - 0.05, ywarp(zs_) + 0.035, zs_)), V3((Wl / 2 + 0.05, ywarp(zs_) + 0.035, zs_)), 0.02, 'oak', sides=8)
  for sx in (-1, 1): bar(V3((sx * Wl / 2, ywarp(zh_) + 0.05, zh_ - 0.05)), V3((sx * Wl / 2, ywarp(zh_) - 0.16, zh_ - 0.05)), 0.014, 'oak', sides=6)   # heddle brackets (the rod rides 4 mm clear of them in the sweep)
  bar(V3((-Wl / 2 - 0.08, ywarp(zh_) - 0.04, zh_)), V3((Wl / 2 + 0.08, ywarp(zh_) - 0.04, zh_)), 0.02, 'oak', sides=8)
  mover('heddle', 'slide', (0, -1, 0), (0, ywarp(zh_) - 0.04, zh_), [cyl_r((-Wl / 2 - 0.16, ywarp(zh_) - 0.04, zh_), (Wl / 2 + 0.16, ywarp(zh_) - 0.04, zh_), 0.03)],
        'shed', reach_from='weave', path=[[0, -0.1, 0]], travel_m=0.1, flex=[box_r((-Wl / 2, ywarp(zh_) - 0.06, zh_ - 0.35), (Wl / 2, ywarp(zh_) + 0.08, zh_ + 0.35))])
  # lever region along the peg as built (it rises 2 cm; a level region left its tip fixed and the fine sweep caught it)
  mover('cloth_beam', 'rotate', (1, 0, 0), (0, yb, zb), [cyl_r((-Wl / 2 - 0.17, yb, zb), (Wl / 2 + 0.17, yb, zb), rb + 0.03), cyl_r((Wl / 2 + 0.12, yb + 0.02, zb), (Wl / 2 + 0.12, yb - 0.33, zb + 0.022), 0.035)],
        'roll', reach_from='weave', range_deg=[-30, 30], journal_r=rb, flex=[box_r((-Wl / 2, yb - rb - 0.05, zc0 - 0.05), (Wl / 2, yb + 0.02, zb - rb + 0.02))])
  # the weaving sword (flat beater) leaning on the frame, a basket with balls of yarn
  panel(V3((-Wl / 2 - 0.18, -lean * 0.6, 0.45)), (0.05, 0.012, 0.85), 'oak', pitch=0.25, bevel=0.3)
  bx_ = 0.75; open_vessel(V3((bx_, -1.2, 0.22)), (0.18, 0.18, 0.22), 'hazel', wall=0.012, round_=True)
  for k in range(3):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.045)
    for v in bm.verts: v.co += V3((bx_ + (k - 1) * 0.09, -1.2 + (0.0 if k == 1 else 0.05), 0.05))
    me = bpy.data.meshes.new('yarn'); bm.to_mesh(me); bm.free(); yo = bpy.data.objects.new('yarn', me); bpy.context.collection.objects.link(yo); me.uv_layers.new(); log_uv(yo); finish(yo, wool)
  feat('cloth_beam', 'control', V3((Wl / 2 + 0.1, yb - 0.3, zb)), reach_from='turn_beam', tags=['cloth_beam'], does='turned to roll up the woven cloth')
  feat('heddle', 'control', V3((0, ywarp(zh_) - 0.04, zh_)), reach_from='weave', tags=['heddle'], does='pulled forward on its pegs to open the second shed')
  feat('weights', 'control', V3((gx[nw // 2], ywarp(zw + 0.05), zw + F['weight_R'] + F['weight_r'])), reach_from='weave', tags=['weights'], does='clay weights keep the warp taut')
  feat('yarn_basket', 'holder', V3((bx_, -1.2, 0.22)), r=0.13, depth=0.1, reach_from='weave', tags=['yarn'], does='weft yarn to pass through the shed')
  USE.append(('weave', 0.0, -0.95, 0.0)); USE.append(('beat', 0.35, -0.95, 0.0)); USE.append(('turn_beam', Wl / 2 + 0.3, -0.55, 0.0))
  print('WORKS_LOOM %.1f x %.1f m, %d warp threads on %d weights' % (Wl, Hl, nth, nw))


# ------------------------------------------------------------------------------------------------ era VI horizontal mill steam engine with vertical boiler
def steam_engine():
  zax = F['axle_z']; Rf = F['fly_r']; rc = F['cyl_r']; Ls = F['stroke']; crank = Ls / 2; xs = F['shaft_x']
  iron = _mat('cast_iron', None, 'rock_boulder_dry', 12.0, metal=1.0, target=(0.045, 0.045, 0.045), contrast=0.35, rough=0.55, smooth=True)
  steelb = _mat('bright_steel', None, 'rock_boulder_dry', 16.0, metal=1.0, target=(0.38, 0.38, 0.38), contrast=0.12, rough=0.28, smooth=True)
  # hollow parts weigh as their shells: the boiler (10 mm shell, half full of water), the cylinder (bore and ports), the
  # chimney (5 mm plate) take their own names so the sidecar can give each an effective density (forms RHO)
  iron_b = _mat('boiler_iron', None, 'rock_boulder_dry', 12.0, metal=1.0, target=(0.045, 0.045, 0.045), contrast=0.35, rough=0.55, smooth=True)
  iron_c = _mat('cyl_iron', None, 'rock_boulder_dry', 12.0, metal=1.0, target=(0.045, 0.045, 0.045), contrast=0.35, rough=0.55, smooth=True)
  iron_k = _mat('chimney_iron', None, 'rock_boulder_dry', 12.0, metal=1.0, target=(0.045, 0.045, 0.045), contrast=0.35, rough=0.55, smooth=True)
  brass = _mat('brass', None, 'rock_boulder_dry', 16.0, metal=1.0, target=(0.42, 0.3, 0.12), contrast=0.12, rough=0.3, smooth=True)
  # bed: a dressed-stone plinth under the cylinder and guides, two pedestals for the crankshaft bearings
  xc0, xc1 = xs - crank - F['rod_l'] - 0.45 - 0.62, xs - crank - F['rod_l'] - 0.45   # cylinder from xc0 to xc1
  zp = zax - rc - 0.12
  xe = xs - crank - 0.16   # the bed stops short of the crank's circle (the web swept through it, 11 Dec)
  for k in range(4): stone((xc0 + 0.1 + k * (xe - xc0) / 3.6, 0.0, 0.0), ((xe - xc0) / 3.6 - 0.012, 0.62, zp), yaw=rnd.uniform(-0.02, 0.02))
  panel(V3(((xc0 - 0.1 + xe) / 2, 0, zp + 0.03)), (xe - xc0 + 0.1, 0.5, 0.06), iron, bevel=0.2)   # cast bed plate
  # cylinder with covers and a steam chest on top; piston rod through a gland
  # cylinder and front cover as rings with a bore for the piston rod (the rod slides back into them; capped solids put
  # faces on its path), back cover solid
  annulus(((xc0 + xc1) / 2, 0, zax), 0.04, rc + 0.025, xc1 - xc0, iron_c, seg=24, axis='x')
  annulus((xc1 + 0.02, 0, zax), 0.04, rc + 0.05, 0.04, iron, seg=24, axis='x')
  bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=rc + 0.05, radius2=rc + 0.05, depth=0.04)
  for v in bm.verts: v.co = V3((v.co.z + xc0 - 0.015, v.co.y, v.co.x + zax))   # 5 mm into the barrel: flush with its end it z-fought (qa coincident)
  me = bpy.data.meshes.new('cover'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cover', me); bpy.context.collection.objects.link(o); me.uv_layers.new(); log_uv(o); finish(o, iron)
  panel(V3(((xc0 + xc1) / 2, 0, zax + rc + 0.09)), (xc1 - xc0 - 0.1, 0.2, 0.14), iron, bevel=0.15)   # steam chest
  for sx in (-1, 1): bar(V3(((xc0 + xc1) / 2 + sx * 0.2, 0, zp + 0.06)), V3(((xc0 + xc1) / 2 + sx * 0.2, 0, zax - rc)), 0.06, iron, sides=10)   # feet
  # guides: two flat bars above and below the crosshead path, on a cast frame from the cylinder to the pedestals
  xh0 = xc1 + 0.12; xh = xs - crank - F['rod_l']   # crosshead at mid... at the crank's 0 deg (outer dead centre at max x)
  xg0, xg1 = xh - Ls / 2 - 0.12, xh + Ls / 2 + 0.12
  for dz in (-0.1, 0.1): panel(V3(((xg0 + xg1) / 2, 0, zax + dz)), (xg1 - xg0, 0.12, 0.03), steelb, bevel=0.2)   # 2.5 cm clear of the crosshead
  for x_ in (xg0, xg1):   # cheeks either side of the rod's path carry the bar ends (a plate across blocked the rod, 11 Dec)
    for sy in (-1, 1): panel(V3((x_, sy * 0.09, (zp + 0.06 + zax + 0.12) / 2)), (0.06, 0.04, zax + 0.06 - zp), iron, bevel=0.15)
  # crosshead (block between the guides), piston rod back into the cylinder gland, connecting rod to the crank pin
  xh_now = xh + Ls / 2   # crank at 0 deg: crosshead at its outer end
  panel(V3((xh_now, 0, zax)), (0.16, 0.1, 0.12), steelb, bevel=0.15)
  tube([V3((xc1 + 0.045 + k * (xh_now - 0.08 - xc1 - 0.045) / 7, 0, zax)) for k in range(8)], 0.028, steelb, taper=0.0, seg=12, wide=1.0, tall=1.0)
  annulus((xc1 + 0.09, 0, zax), 0.04, 0.06, 0.1, brass, seg=20, axis='x')   # gland: a ring round the rod (a capped tube's end faces sat on the rod's axis and moved with it)
  xp = xs + crank   # crank pin at 0 deg
  tube([V3((xh_now, 0, zax)), V3(((xh_now + xp) / 2, 0, zax)), V3((xp, 0, zax))], 0.04, steelb, taper=0.0, seg=12, wide=1.0, tall=0.75)
  # crankshaft on two pedestal bearings, crank web and pin, flywheel with six spokes outboard
  yb_ = (-0.26, 0.26); yf = F['fly_y']
  for y_ in yb_:
    stone((xs, y_, 0.0), (0.42, 0.2, zax - 0.12), yaw=0.0)   # narrow: the movers' regions must not reach its faces
    bore(panel(V3((xs, y_, zax - 0.06)), (0.3, 0.16, 0.12), iron, bevel=0.15), (xs, y_ - 0.15, zax), (xs, y_ + 0.15, zax), F['shaft_r'] + 0.003)
    bore(panel(V3((xs, y_, zax + 0.05)), (0.2, 0.14, 0.1), brass, bevel=0.2), (xs, y_ - 0.15, zax), (xs, y_ + 0.15, zax), F['shaft_r'] + 0.003)
  tube([V3((xs, -0.38 + k * (yf + 0.26) / 10, zax)) for k in range(11)], F['shaft_r'], steelb, taper=0.0, seg=16, wide=1.0, tall=1.0)
  panel(V3((xs + crank / 2, -0.08, zax)), (crank + 0.16, 0.05, 0.14), iron, bevel=0.2)   # crank web
  tube([V3((xp, -0.1 + k * 0.025, zax)) for k in range(7)], 0.035, steelb, taper=0.0, seg=12, wide=1.0, tall=1.0)
  ring(V3((xs, yf, zax)), Rf - 0.06, 0.07, iron, seg=96, rseg=10, axis='y')
  disc(V3((xs, yf, zax)), 0.14, 0.16, iron, seg=24, axis='y')
  for k in range(6):
    a = k * math.pi / 3; bar(V3((xs + math.cos(a) * 0.12, yf, zax + math.sin(a) * 0.12)), V3((xs + math.cos(a) * (Rf - 0.12), yf, zax + math.sin(a) * (Rf - 0.12))), 0.035, iron, sides=10)
  # vertical boiler behind the cylinder: shell, firebox door, chimney, steam pipe to the chest, gauge, glass, safety valve
  xb_ = xc0 - 0.9; Rb = F['boiler_r']; Hb = F['boiler_h']
  ob_ = disc(V3((xb_, 0, Hb / 2)), Rb, Hb, iron_b, seg=32); bpy.context.view_layer.update()
  ob_.location.z -= min((ob_.matrix_world @ v.co).z for v in ob_.data.vertices)   # finish()'s hand jitter dropped it 1.5 cm below the stones' beds: the stones never touched   # flat-bottomed shell on the floor (a tube's rounded end cap stood it on a point, world_rules 11 Dec)
  disc(V3((xb_, 0, Hb + 0.02)), Rb * 0.98, 0.05, iron, seg=32)
  tube([V3((xb_, 0, Hb)), V3((xb_, 0, Hb + F['chimney_h']))], 0.12, iron_k, taper=0.1, seg=16, wide=1.0, tall=1.0)
  panel(V3((xb_ + Rb * 0.97, 0, 0.35)), (0.05, 0.34, 0.3), iron, bevel=0.2)   # firebox door
  tube([V3((xb_ + Rb * 0.7, 0, Hb - 0.05)), V3((xb_ + Rb * 0.7, 0, Hb + 0.25)), V3(((xb_ + xc0) / 2, 0, zax + rc + 0.45)), V3(((xc0 + xc1) / 2, 0, zax + rc + 0.17))], 0.035, iron, taper=0.0, seg=10)
  bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=0.08, radius2=0.08, depth=0.03)
  for v in bm.verts: v.co = V3((v.co.z + xb_ + Rb + 0.03, v.co.y - 0.2, v.co.x + Hb * 0.78))
  me = bpy.data.meshes.new('gauge'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('gauge', me); bpy.context.collection.objects.link(o); me.uv_layers.new(); log_uv(o); finish(o, brass)
  tube([V3((xb_ + Rb + 0.04, 0.2, Hb * 0.45)), V3((xb_ + Rb + 0.04, 0.2, Hb * 0.7))], 0.016, brass, taper=0.0, seg=8, wide=1.0, tall=1.0)   # water gauge glass
  tube([V3((xb_ - 0.15, 0, Hb + 0.04)), V3((xb_ - 0.15, 0, Hb + 0.22))], 0.03, brass, taper=0.0, seg=10, wide=1.0, tall=1.0)   # safety valve
  coal = _mat('coal', None, 'rock_boulder_dry', 3.0, target=(0.03, 0.03, 0.03), contrast=0.6, rough=0.6)
  for k in range(22):
    a = rnd.uniform(-0.9, 0.9); r_ = rnd.uniform(0.0, 0.3)
    stone((xb_ + Rb + 0.55 + math.cos(a) * r_, math.sin(a) * r_ + 0.45, max(0.0, 0.12 - r_ * 0.4)), (rnd.uniform(0.05, 0.09), rnd.uniform(0.04, 0.08), rnd.uniform(0.04, 0.06)), yaw=rnd.uniform(0, 3), mat=coal)
  # movers: the flywheel turns with shaft, web and pin; the crosshead slides with the piston rod; the connecting rod
  # is the linkage between them (flex in both sweeps; the game drives it from the two)
  rodflex = box_r((xh_now - 0.02, -0.05, zax - 0.05), (xp + 0.05, 0.05, zax + 0.05))   # the connecting rod and the pin in its eye
  mover('flywheel', 'rotate', (0, 1, 0), (xs, 0, zax), [cyl_r((xs, -0.13, zax), (xs, -0.05, zax), crank + 0.1), cyl_r((xs, -0.4, zax), (xs, -0.26 - 0.085, zax), F['shaft_r'] + 0.02),
        cyl_r((xs, -0.26 + 0.085, zax), (xs, -0.13, zax), F['shaft_r'] + 0.02), cyl_r((xs, -0.05, zax), (xs, 0.26 - 0.085, zax), F['shaft_r'] + 0.02), cyl_r((xs, 0.4, zax), (xs, yf + 0.12, zax), Rf + 0.03),
        cyl_r((xp, -0.05, zax), (xp, 0.06, zax), 0.045)],   # the crank pin's outer half, where the rod's big end runs: it turns with the web (it stayed with the frame; works/rig.py caught the rod on it, 12 Dec)
        'run', reach_from='drive', journal_r=F['shaft_r'], fly_r=Rf, stroke=Ls, flex=[rodflex], rpm_work=[50, 120])
  # rod region r 0.036: the rod's built faces reach r 0.031 (12-sided tube jitter); 0.029 left strips fixed that 'jammed'
  mover('crosshead', 'slide', (-1, 0, 0), (xh_now, 0, zax), [box_r((xh_now - 0.09, -0.06, zax - 0.07), (xh_now + 0.09, 0.06, zax + 0.07)),
        cyl_r((xc1 - 0.01, 0, zax), (xh_now - 0.07, 0, zax), 0.036)], 'run', reach_from='drive', path=[[-Ls, 0, 0]], travel_m=Ls, flex=[rodflex],
        couple={'to': 'flywheel', 'kind': 'slider_crank', 'pin_at': V3((xp, 0, zax))})
  link('conrod', [cyl_r((xh_now, 0, zax), (xp, 0, zax), 0.06)], ('crosshead', (xh_now, 0, zax)), ('flywheel', (xp, 0, zax)), 'rigid')   # the rod region starts inside the bore so the rod's end cap is surely in it
  feat('firebox_door', 'control', V3((xb_ + Rb * 0.97 + 0.03, 0, 0.35)), reach_from='stoke', tags=['firebox'], does='coal goes on the grate through here')
  feat('pressure_gauge', 'control', V3((xb_ + Rb + 0.05, -0.2, Hb * 0.78)), reach_from='stoke', tags=['gauge'], does='shows the boiler\'s steam pressure')
  feat('flywheel', 'control', V3((xs, yf, zax - Rf + 0.03)), reach_from='oil', tags=['flywheel'], does='stores the strokes\' energy and evens the turning')
  feat('steam_valve', 'control', V3(((xb_ + xc0) / 2, 0, zax + rc + 0.45)), reach_from='drive', tags=['valve'], does='the stop valve lets steam to the cylinder')
  USE.append(('stoke', xb_ + Rb + 0.45, -0.35, 0.0)); USE.append(('drive', (xb_ + xc0) / 2 + 0.2, -0.65, 0.0)); USE.append(('oil', xs + 0.35, 0.05, 0.0))
  print('WORKS_STEAM cyl r %.2f stroke %.2f flywheel R %.2f boiler %.2f x %.2f' % (rc, Ls, Rf, Rb, Hb))


# ------------------------------------------------------------------------------------------------ era II dry-stone field wall
def dry_stone_wall():
  """a field wall laid without mortar (original layout): two battered faces of field stones laid in courses, long sides
  into the wall, joints broken over the course below, the biggest stones at the foot and smaller up the wall; small
  pinning stones wedged in the face joints; hearting packed between the faces; through-stones tying both faces; a
  coping of stones set on edge. A step stile: long through-stones projecting both sides at every other course."""
  L, H, b0, bt = F['wall_l'], F['height_m'], F['base_w'], F['top_w']; Hcap = F['coping_h']
  Hb = H - Hcap; nc = int(round(Hb / F['course_h'])); xs_ = F['stile_x']; ps = F['stile_proj']
  gr = [1.0 - F.get('grade', 0.25) * k / max(1, nc - 1) for k in range(nc)]; hcs = [Hb * g_ / sum(gr) for g_ in gr]   # graded courses
  beds = [sum(hcs[:k]) for k in range(nc)]
  wz = lambda z: b0 - (b0 - bt) * z / H   # battered: each face leans in ~1:8
  steps = F['stile_courses']; gap = 0.03
  heart = _mat('hearting', None, 'rock_boulder_dry', 0.6, target=(0.2, 0.19, 0.17))
  for k in range(nc):
    hc = hcs[k]; zb = beds[k]; zm = zb + hc / 2; w = wz(zm); hk = hc - 0.012; lmin, lmax = 0.22 + 0.12 * hc / 0.2, 0.36 + 0.24 * hc / 0.2
    if k in steps:   # the stile's through-stone: one long stone across both faces, sticking out ps each side as a tread
      stone((xs_, 0.0, zb), (0.42, w + 2 * ps, hk + 0.008), yaw=rnd.uniform(-0.02, 0.02))   # 8 mm proud of the course: flush tops z-fought where face stones meet it
    for sy in (-1, 1):
      x = -rnd.uniform(0.0, 0.2) if k % 2 else -0.05   # break the joints: odd courses start offset
      while x < L - 0.08:
        ln = min(rnd.uniform(lmin, lmax), L - x); x0, x1 = max(x, 0.0), min(x + ln, L)
        if k in steps and x1 > xs_ - 0.21 - gap and x0 < xs_ + 0.21 + gap:   # leave the through-stone its slot
          if x0 < xs_ - 0.21 - gap - 0.12: x1 = xs_ - 0.21 - gap
          else: x = xs_ + 0.21 + gap; continue
        if x1 - x0 > 0.1:
          d = min(0.42, w / 2 - 0.02) * rnd.uniform(0.8, 1.0); hs = hk * rnd.uniform(0.78, 1.0)   # stones vary: not every one fills its course
          stone(((x0 + x1) / 2, sy * (w / 2 - d / 2), zb), (x1 - x0 - gap, d - 0.01, hs), yaw=rnd.uniform(-0.04, 0.04), round_=rnd.uniform(0.06, 0.11))
          if hs < hk - 0.03 and x1 - x0 > 0.22:   # a flat pinning stone on a short stone, under the next course
            stone(((x0 + x1) / 2 + rnd.uniform(-0.05, 0.05), sy * (w / 2 - 0.09), zb + hs + 0.004), (min(0.2, x1 - x0 - 0.08), 0.15, hk - hs - 0.01), round_=0.08)
        x = x1 + gap
    if k in F['through_courses'] and k not in steps:   # through-stones tie the faces (every ~0.9 m), flush with both faces
      for xt in [0.45 + q * 0.9 for q in range(int((L - 0.6) / 0.9) + 1)]:
        if abs(xt - xs_) > 0.6: stone((xt, 0.0, zb + hk + 0.004), (0.22, w - 0.02, 0.06), yaw=0.0)
    wi = w - 2 * min(0.42, w / 2 - 0.02) * 0.8 - 0.06   # hearting behind the shallowest face stones
    if wi > 0.06: panel(V3((L / 2, 0, zb + hc / 2)), (L - 0.12, wi, hc - 0.03), heart, bevel=0.1)
  # coping: stones on edge across the top, leaning a little, tight together, uneven heights
  x = 0.04
  while x < L - 0.06:
    t = rnd.uniform(0.1, 0.17)
    stone((x + t / 2, 0.0, Hb + 0.004), (t - 0.012, bt + rnd.uniform(0.02, 0.08), Hcap * rnd.uniform(0.8, 1.0)), yaw=rnd.uniform(-0.08, 0.08), round_=0.08)
    x += t + 0.006
  for k in steps:   # each tread is a stile step; the climb points stand off either side
    zt = beds[k] + hcs[k] - 0.012
    for sy in (-1, 1): feat('stile_step_%d_%s' % (k, 'a' if sy < 0 else 'b'), 'control', V3((xs_, sy * (wz(beds[k] + hcs[k] / 2) / 2 + ps * 0.6), zt)), reach_from='stile' if sy < 0 else 'stile_far', tags=['stile'], does='a stone tread to step up and over the wall')
  USE.append(('stile', xs_, -(b0 / 2 + ps + 0.25), 0.0)); USE.append(('stile_far', xs_, b0 / 2 + ps + 0.25, 0.0))
  print('WORKS_WALL %d courses %s m, base %.2f top %.2f, stile treads at courses %s' % (nc, [round(h_, 2) for h_ in hcs], b0, bt, steps))


# ------------------------------------------------------------------------------------------------ era V sett-paved street
def sett_road():
  """a street section paved in granite setts (original layout): a crowned carriageway of setts in courses across the
  road, joints broken course to course, on a bedded sub-base; sett channels each side falling to the kerb; granite
  kerbs with an upstand; flagstone footways falling gently to the road."""
  L, Wc, wf = F['road_l'], F['carriage_w'], F['footway_w']; cf = F['crossfall']; ff = F['footway_fall']
  sl, sw, sd = F['sett_l'], F['sett_w'], F['sett_d']; jt = F['joint']; zb = F['base_t']; up = F['kerb_up']; kw = F['kerb_w']
  base = _mat('ballast', None, 'rock_boulder_dry', 1.5, target=(0.16, 0.15, 0.13), contrast=0.6)
  sett_m = [_mat('sett_a', None, 'rock_boulder_dry', 0.5, target=(0.22, 0.21, 0.2), contrast=0.5, rough=0.7),
            _mat('sett_b', None, 'rock_face_03', 0.6, target=(0.19, 0.185, 0.18), contrast=0.5, rough=0.7),
            _mat('sett_c', None, 'rock_boulder_dry', 0.5, target=(0.25, 0.235, 0.21), contrast=0.5, rough=0.7)]
  kerb_m = _mat('kerb', None, 'rock_face_03', 0.8, target=(0.24, 0.23, 0.22), contrast=0.4, rough=0.65)
  flag_m = _mat('flag', None, 'rock_boulder_dry', 0.7, target=(0.26, 0.245, 0.22), contrast=0.4, rough=0.75)
  Wh = Wc / 2; zc = zb + sd   # crown top
  ztop = lambda y: zc - cf * abs(y) * (0.6 + 0.4 * abs(y) / Wh)   # crowned: flatter at the middle, steepest at the channel
  # sub-base under everything (one bedded layer of broken stone; sand bedding in its density)
  Wt = Wc + 2 * (kw + wf)
  panel(V3((L / 2, 0, zb / 2)), (L, Wt, zb), base, bevel=0.02)
  # setts: courses across the road (each course sw along x), stretcher bond, each sett set to the crown curve
  nx = int(L / (sw + jt)); x = jt / 2
  for i in range(nx):
    y = -Wh + jt / 2 + (sl / 2 if i % 2 else 0.0)
    pieces = []
    if i % 2: pieces.append((-Wh + jt / 2, -Wh + sl / 2))
    while y < Wh - jt / 2 - 0.05:
      y1 = min(y + sl * rnd.uniform(0.85, 1.1), Wh - jt / 2); pieces.append((y, y1)); y = y1 + jt
    for (y0, y1) in pieces:
      if y1 - y0 < 0.05: continue
      yc = (y0 + y1) / 2; zt = ztop(yc) - rnd.uniform(0.0, 0.004); h = zt - zb
      o = panel(V3((x + sw / 2, yc, zb + h / 2)), (sw - jt * rnd.uniform(0.7, 1.0), y1 - y0 - 0.002, h), rnd.choice(sett_m), bevel=0.12)
      jitter(o, 0.0015)
    x += sw + jt
  # kerbs: long dressed granite with an upstand above the channel; flags behind them
  zg = ztop(Wh - 0.05)   # channel level at the kerb face
  for sy in (-1, 1):
    xk = 0.0
    while xk < L - 0.05:
      lk = min(rnd.uniform(0.9, 1.2), L - xk)
      panel(V3((xk + lk / 2, sy * (Wh + kw / 2), zb + (zg + up - zb) / 2)), (lk - 0.006, kw - 0.004, zg + up - zb), kerb_m, bevel=0.06)
      xk += lk
    zf0 = zg + up   # footway flags meet the kerb top and rise away from the road
    fx = 0.0
    while fx < L - 0.05:
      lf = min(F['flag_l'], L - fx); n_ = max(1, int(round(wf / F['flag_w'])))
      for j in range(n_):
        yy0 = Wh + kw + 0.004 + j * wf / n_; yy1 = yy0 + wf / n_ - 0.006; zt_ = zf0 + ff * ((yy0 + yy1) / 2 - Wh - kw)
        panel(V3((fx + lf / 2, sy * (yy0 + yy1) / 2, zb + (zt_ - zb) / 2)), (lf - 0.006, yy1 - yy0, zt_ - zb), flag_m, bevel=0.05)
      fx += lf
  feat('channel', 'control', V3((L / 2, -(Wh - 0.08), zg)), reach_from='walk', tags=['drain', 'gutter'], does='rain runs off the crown into the sett channel by the kerb')
  feat('kerb', 'control', V3((L / 2, -(Wh + kw / 2), zg + up)), reach_from='walk', tags=['kerb'], does='keeps wheels off the footway; a step up for walkers')
  USE.append(('walk', L / 2, -(Wh + kw + 0.3), zf0)); USE.append(('cart', L / 2, 0.0, zc))
  print('WORKS_ROAD carriageway %.1f m, crossfall 1:%.0f, kerb up %.2f, %d sett courses' % (Wc, 1 / cf, up, nx))


# ------------------------------------------------------------------------------------------------ era IV post windmill
def post_mill():
  """a post windmill (original layout): a weatherboarded body (buck) balanced on one oak main post, the post held up by
  two crossed crosstrees on four stone piers and four quarter bars. The body turns on the post top (crowntree) to face
  the wind, pushed round by a tail pole; a ladder at the back. Four common sails (lattice frames with cloth) on a
  windshaft tilted up 8 deg; inside, a brake wheel with face cogs drives a lantern stone nut on the stones' spindle."""
  Rs_ = F['sail_r']; zh = F['hub_z']; tilt = math.radians(F['shaft_tilt_deg']); xh = F['hub_x']; xw = F['brake_x']; Rg = F['brake_r']
  ncog, nst, rl = F['cogs'], F['staves'], F['lantern_r']; Bx, By = F['body_l'] / 2, F['body_w'] / 2; zf = F['floor_z']; ze = F['eaves_z']; zr = F['ridge_z']
  rp = F['post_r']; zpt = F['post_top_z']; rpier = F['pier_r']; rsh = F['shaft_r']
  cloth = _mat('sailcloth', None, 'hessian_230', 3.0, target=(0.3, 0.25, 0.18), contrast=0.5, rough=0.9)   # weathered tan canvas (pale cloth blew out as white patches)
  M_sh = Matrix.Translation(V3((xh, 0, zh))) @ Matrix.Rotation(-tilt, 4, 'Y')   # windshaft frame: +x along the shaft, hub at 0
  def built(fn):
    """build parts in the windshaft frame and move them onto the tilted shaft"""
    before = set(bpy.data.objects); fn(); bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in before]
    for o in new: o.matrix_world = M_sh @ o.matrix_world
    return new
  xl_tail = (-0.9 - xh) / math.cos(tilt); xl_w = (xw - xh) / math.cos(tilt); xl_front = (Bx - xh) / math.cos(tilt)
  def shaft_parts():
    tube([V3((xl_tail, 0, 0)), V3(((xl_tail + 0.3) / 2, 0, 0)), V3((0.3, 0, 0))], rsh, 'oak', taper=0.0, seg=14, wide=1.0, tall=1.0)
    disc(V3((0, 0, 0)), 0.34, 0.5, 'oak', seg=24, axis='y').matrix_world = Matrix.Translation(V3((0.12, 0, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')   # the poll end (canister) that holds the stocks
    disc(V3((0, 0, 0)), Rg, 0.08, 'oak', seg=64, axis='y').matrix_world = Matrix.Translation(V3((xl_w, 0, 0))) @ Matrix.Rotation(math.pi / 2, 4, 'Z')   # brake wheel
    for k in range(ncog):   # face cogs out of the wheel's back face near the rim, one at the very bottom (the lantern's two
      a = 2 * math.pi * k / ncog   # near staves straddle it, 14 mm and 21 mm air; half a pitch off left a stave 4 mm from a cog: rig.py)
      panel(V3((0, 0, 0)), (0.09, 0.045, 0.07), 'oak', bevel=0.2).matrix_world = Matrix.Translation(V3((xl_w - 0.085, math.cos(a) * (Rg - 0.06), math.sin(a) * (Rg - 0.06)))) @ Matrix.Rotation(a - math.pi / 2, 4, 'X')
    for k in range(4):   # four sails: a stock through the poll end, a lattice of sail bars and hemlaths, the cloth spread on it
      a = math.pi / 4 + k * math.pi / 2; u = V3((0, math.cos(a), math.sin(a))); v = V3((0, -math.sin(a), math.cos(a)))
      bar(V3((0.12, 0, 0)) + u * 0.25, V3((0.12, 0, 0)) + u * Rs_, 0.07, 'oak', sides=8)   # the whip
      r0 = 1.1; wl, wt = 0.42, 0.95   # leading and trailing widths
      for s_ in (-wl, wt):   # hemlath (trailing edge) and leading board along the sail
        bar(V3((0.2, 0, 0)) + u * r0 + v * s_, V3((0.2, 0, 0)) + u * (Rs_ - 0.05) + v * s_, 0.025, 'pine', sides=6)
      nb_ = int((Rs_ - r0) / 0.45)
      for j in range(nb_ + 1):   # sail bars across through the whip
        r_ = r0 + j * (Rs_ - 0.05 - r0) / nb_; bar(V3((0.2, 0, 0)) + u * r_ - v * wl, V3((0.2, 0, 0)) + u * r_ + v * wt, 0.02, 'pine', sides=6)
      # cloth over the trailing lattice (spread for work), a thin sheet just in front of the bars
      ccen = V3((0.245, 0, 0)) + u * ((r0 + Rs_ - 0.05) / 2) + v * (wt / 2 + 0.03)
      panel(V3((0, 0, 0)), (0.008, wt - 0.08, Rs_ - 0.05 - r0 - 0.06), cloth, bevel=0.1).matrix_world = Matrix.Translation(ccen) @ Matrix.Rotation(a - math.pi / 2, 4, 'X')
  built(shaft_parts)
  # trestle: piers, crosstrees (lower along x, upper along y), quarter bars, main post
  for (px, py, h_) in ((rpier, 0, 0.6), (-rpier, 0, 0.6), (0, rpier, 0.9), (0, -rpier, 0.9)):
    stone((px, py, 0.0), (0.6, 0.6, h_), yaw=rnd.uniform(-0.1, 0.1))
  Lct = 2 * rpier + 0.25
  panel(V3((0, 0, 0.6 + 0.15)), (Lct, 0.3, 0.3), 'oak', bevel=0.1)
  panel(V3((0, 0, 0.9 + 0.15)), (0.3, Lct, 0.3), 'oak', bevel=0.1)
  tube([V3((0, 0, 1.2)), V3((0, 0, (1.2 + zpt) / 2)), V3((0, 0, zpt))], rp, 'oak_log', taper=0.08, seg=16, wide=1.0, tall=1.0)
  for (dx, dy, zc_) in ((1, 0, 0.9), (-1, 0, 0.9), (0, 1, 1.2), (0, -1, 1.2)):
    bar(V3((dx * (rpier - 0.35), dy * (rpier - 0.35), zc_ - 0.02)), V3((dx * (rp - 0.02), dy * (rp - 0.02), F['quarter_top_z'])), 0.1, 'oak', sides=8)
  # the body: sills, floor round the post, crowntree on the post top, corner posts, weatherboards, roof, breast beam
  zs = zf - 0.2
  for sy in (-1, 1): panel(V3((0, sy * (By - 0.1), zs + 0.095)), (2 * Bx, 0.2, 0.19), 'oak', bevel=0.08)   # top 1 cm under the floor's (flush tops z-fought)
  c_ = rp + 0.06; h_ = c_ + 0.02   # spout floor in four boards round a square hole the post rises through
  for (x0_, x1_, y0_, y1_) in ((-Bx, -h_, -By, By), (h_, Bx, -By, By), (-h_, h_, -By, -h_), (-h_, h_, h_, By)):
    panel(V3(((x0_ + x1_) / 2, (y0_ + y1_) / 2, zf - 0.03)), (x1_ - x0_ - 0.004, y1_ - y0_ - 0.004, 0.06), 'pine', bevel=0.05)
  panel(V3((0, 0, zpt + 0.175)), (0.4, 2 * By - 0.04, 0.35), 'oak', bevel=0.08)   # crowntree resting on the post top
  for sx in (-1, 1):
    for sy in (-1, 1): bar(V3((sx * (Bx - 0.06), sy * (By - 0.06), zs)), V3((sx * (Bx - 0.06), sy * (By - 0.06), ze)), 0.07, 'oak', sides=8)
  zsf = F['stone_floor_z']
  sf = panel(V3((0, 0, zsf - 0.03)), (2 * Bx - 0.1, 2 * By - 0.1, 0.06), 'pine', bevel=0.05)
  nb = int((ze - zs) / 0.22)
  for i in range(nb):   # weatherboards, each lapping the one below
    z0 = zs + i * (ze - zs) / nb; zc = z0 + (ze - zs) / nb / 2 + 0.01; hb = (ze - zs) / nb + 0.03
    for sy in (-1, 1): panel(V3((0, sy * (By + 0.012 + (i % 2) * 0.004), zc)), (2 * Bx + 0.03, 0.022, hb), 'pine', bevel=0.1)
    xo_ = Bx + 0.012 + (i % 2) * 0.004   # lapped boards alternate 4 mm out, like the sides (one plane z-fought where they lap)
    if zc + hb / 2 < F['breast_z'] - 0.16: panel(V3((xo_, 0, zc)), (0.022, 2 * By + 0.03, hb), 'pine', bevel=0.1)
    yd0, yd1 = F['door_y'] - 0.35, F['door_y'] + 0.35   # the back door at the ladder's head
    if zc - hb / 2 > zf + 1.85:
      panel(V3((-xo_, 0, zc)), (0.022, 2 * By + 0.03, hb), 'pine', bevel=0.1)
    else:
      for (ya, yb) in ((-By - 0.015, yd0), (yd1, By + 0.015)):
        panel(V3((-xo_, (ya + yb) / 2, zc)), (0.022, yb - ya, hb), 'pine', bevel=0.1)
  panel(V3((-Bx - 0.005, F['door_y'], zf + 0.93)), (0.035, 0.66, 1.84), 'oak', bevel=0.1)   # the back door, shut
  bb_ = panel(V3((Bx - 0.05, 0, F['breast_z'])), (0.3, 2 * By + 0.03, 0.32), 'oak', bevel=0.08)   # breast beam carries the neck bearing
  pn = M_sh @ V3((xl_front - 0.05, 0, 0)); pb = M_sh @ V3((xl_front + 0.35, 0, 0)); p0_ = M_sh @ V3((xl_front - 0.45, 0, 0))
  bore(bb_, p0_, pb, rsh + 0.025)   # wider than the sails' shaft region (a bore inside it gets carried round)
  for z_ in (F['breast_z'] + 0.16, ):   # boards above the breast beam up to the eaves
    hb = ze - z_; panel(V3((Bx + 0.012, 0, z_ + hb / 2)), (0.022, 2 * By + 0.03, hb), 'pine', bevel=0.1) if hb > 0.04 else None
  panel(V3((-0.9, 0, zh - (xh + 0.9) * math.tan(tilt) - rsh - 0.09)), (0.26, 0.7, 0.14), 'oak', bevel=0.1)   # tail bearing block under the shaft's tail
  rise = zr - ze; slope = math.atan2(rise, By)
  for sy in (-1, 1):   # the roof: boarded, curved look from two pitches, overhanging the gables
    panel(V3((0, 0, 0)), (2 * Bx + 0.3 - (sy > 0) * 0.004, math.hypot(By, rise) + 0.12, 0.04), 'pine', bevel=0.1).matrix_world = Matrix.Translation(V3((0, sy * By / 2, ze + rise / 2 + 0.03))) @ Matrix.Rotation(-sy * slope, 4, 'X')   # the two pitches end 2 mm apart where they meet at the ridge (one plane z-fought)
  for sx in (-1, 1):   # gable triangles
    bm = bmesh.new(); vs = [bm.verts.new(V3((sx * Bx + dx, y_, z_))) for dx in (-0.011, 0.011) for (y_, z_) in ((-By, ze), (By, ze), (0, zr))]
    bm.faces.new(vs[0:3][::-1]); bm.faces.new(vs[3:6])
    for i in range(3): bm.faces.new((vs[i], vs[(i + 1) % 3], vs[3 + (i + 1) % 3], vs[3 + i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('gable'); bm.to_mesh(me); bm.free()
    go = bpy.data.objects.new('gable', me); bpy.context.collection.objects.link(go); me.uv_layers.new(); log_uv(go); finish(go, 'pine')
  # stones: bed stone on the stone floor, the runner on it, a vat round them; lantern stone nut on the spindle up to the cogs
  Cb = M_sh @ V3((xl_w - 0.085, 0, -(Rg - 0.06)))   # the bottom cog's centre (bottom of the brake wheel)
  xn = Cb.x - 0.015 - rl; zl0, zl1 = Cb.z - 0.18, Cb.z + 0.14; Rst = F['stone_r']; ts = 0.16; zb0 = zsf
  for (z0, mt) in ((zb0, 'granite_b'), (zb0 + ts + 0.008, 'granite_c')):
    jitter(annulus((xn, 0, z0 + ts / 2), 0.07, Rst, ts, mt, seg=48, axis='z'), 0.003)
  annulus((xn, 0, zb0 + 0.25), Rst + 0.06, Rst + 0.09, 0.5, 'pine', seg=48, axis='z')   # the vat (tun)
  ztop_r = zb0 + 2 * ts + 0.008
  tube([V3((xn, 0, zb0 + 0.005)), V3((xn, 0, (zb0 + zl1) / 2)), V3((xn, 0, zl1 + 0.06))], 0.035, 'oak', taper=0.0, seg=10, wide=1.0, tall=1.0)
  for z_ in (zl0, zl1): disc(V3((xn, 0, z_)), rl + 0.02, 0.05, 'oak', seg=24)
  sa = [2 * math.pi * (k + 0.5) / nst for k in range(nst)]   # two staves either side of the near point (+x, toward the cogs)
  for a in sa: bar(V3((xn + math.cos(a) * rl, math.sin(a) * rl, zl0)), V3((xn + math.cos(a) * rl, math.sin(a) * rl, zl1)), 0.018, 'oak', sides=8)
  # hopper beside the brake wheel feeding the runner's eye; a meal bin on the spout floor; a brake lever
  hx, hy = xn - 0.25, -0.55
  open_vessel(V3((hx, hy, ztop_r + 0.75)), (0.22, 0.22, 0.35), 'pine', wall=0.02)
  # the frame: its two outer legs stand on the floor; the two inner ones stand on a horse, a bar laid across the tun's rim
  # (standing on the floor they went down through the turning runner stone: rig.py)
  z_tun = zb0 + 0.5
  panel(V3((xn, hy + 0.2, z_tun + 0.02)), (0.96, 0.06, 0.04), 'pine', bevel=0.1)
  for (dx, dy) in ((-0.2, -0.2), (0.2, -0.2), (-0.2, 0.2), (0.2, 0.2)):
    bar(V3((hx + dx, hy + dy, z_tun + 0.04 if dy > 0 else zsf)), V3((hx + dx, hy + dy, ztop_r + 0.4)), 0.02, 'pine', sides=6)
  grain = _mat('grain', None, 'brown_mud_02', 10.0, target=(0.33, 0.25, 0.13), contrast=0.5)
  disc(V3((hx, hy, ztop_r + 0.75 - 0.12)), 0.2, 0.02, grain, seg=24)
  open_vessel(V3((xn - 0.2, 0.6, zf + 0.55)), (0.25, 0.25, 0.5), 'pine', wall=0.02)   # meal bin under the spout
  bar(V3((Bx - 0.4, -By + 0.15, zsf + 1.0)), V3((-0.3, -By + 0.15, zsf + 1.2)), 0.03, 'oak', sides=8)   # brake lever along the side wall
  # ladder from the back door down past the trestle to the ground (its foot hoisted a little to turn the mill)
  yd = F['door_y']; xa, za = -Bx - 0.05, zf; xb, zb = -Bx - 0.05 - F['ladder_run'], F['ladder_foot_z']
  for sy in (-1, 1): bar(V3((xa, yd + sy * 0.33, za)), V3((xb, yd + sy * 0.33, zb)), 0.045, 'oak', sides=8)
  nst_ = int(math.hypot(xa - xb, za - zb) / 0.3)
  for j in range(1, nst_):
    t_ = j / nst_; panel(V3((xa + (xb - xa) * t_, yd, za + (zb - za) * t_)), (0.22, 0.6, 0.04), 'oak', bevel=0.1)
  # tail pole: from the body's back sill down and out, a bar across its end to push on
  xt1, zt1 = -Bx - F['tail_run'], F['tail_end_z']
  bar(V3((-Bx + 0.05, 0, zs - 0.05)), V3((xt1, 0, zt1)), 0.11, 'oak', sides=10)
  bar(V3((xt1 + 0.1, -0.45, zt1 + 0.05)), V3((xt1 + 0.1, 0.45, zt1 + 0.05)), 0.04, 'oak', sides=8)
  # movers. Stones first (thin stave regions take the staves before the sails' cog region), then the sails, then the body
  st_regs = [cyl_r((xn + math.cos(a) * rl, math.sin(a) * rl, zl0 - 0.01), (xn + math.cos(a) * rl, math.sin(a) * rl, zl1 + 0.01), 0.03) for a in sa]
  st_regs += [cyl_r((xn, 0, z_ - 0.03), (xn, 0, z_ + 0.03), rl + 0.04) for z_ in (zl0, zl1)]
  mover('stones', 'rotate', (0, 0, 1), (xn, 0, 0), st_regs + [cyl_r((xn, 0, zb0 + ts + 0.004), (xn, 0, ztop_r + 0.02), Rst + 0.02), cyl_r((xn, 0, zb0 - 0.04), (xn, 0, zl1 + 0.1), 0.045)],
        'grind', reach_from='grind', journal_r=0.035, lantern_r=rl, staves=nst, stone_r=Rst, stone_t=ts,
        couple={'to': 'sails', 'kind': 'gear', 'ratio': ncog / nst}, parent='body')
  ax = V3((math.cos(tilt), 0, math.sin(tilt))); P0 = M_sh @ V3((xl_tail - 0.05, 0, 0)); Pw0 = M_sh @ V3((xl_w - 0.15, 0, 0)); Pw1 = M_sh @ V3((xl_w + 0.06, 0, 0))
  # the sails' wide region starts at the hub plane and the poll end gets its own narrow one: the region's back face is square
  # to the tilted shaft, so one starting at the breast beam leaned back over the roof's front overhang (rig.py: the sails
  # carried off the beam's and the roof's front edges)
  Pf0 = M_sh @ V3((0.0, 0, 0)); Pf1 = M_sh @ V3((0.5, 0, 0)); Pp0 = M_sh @ V3((-0.14, 0, 0))
  mover('sails', 'rotate', tuple(ax), (xh, 0, zh), [cyl_r(P0, Pf1, rsh + 0.015), cyl_r(Pw0, Pw1, Rg + 0.03), cyl_r(Pp0, Pf1, 0.36), cyl_r(Pf0, Pf1, Rs_ + 0.1)],
        'work', reach_from='tail', journal_r=rsh, sail_r=Rs_, cogs=ncog, brake_r=Rg, parent='body')
  zt_ = zpt - 0.01
  body = [box_r((-Bx - 0.35, -By - 0.35, zt_), (Bx + 0.35, By + 0.35, zr + 0.3))]   # roof eaves overhang 0.15
  for (lo_, hi_) in (((-Bx - 0.1, -By - 0.1), (-c_, By + 0.1)), ((c_, -By - 0.1), (Bx + 0.1, By + 0.1)), ((-c_, -By - 0.1), (c_, -c_)), ((-c_, c_), (c_, By + 0.1))):
    body.append(box_r((lo_[0], lo_[1], zs - 0.1), (hi_[0], hi_[1], zt_)))
  rr = F['tail_run'] + 0.5
  body += [box_r((-Bx - rr, -0.7, 0.0), (-rpier - 0.45, yd + 0.5, zs + 0.1)), box_r((-rpier - 0.45, -0.7, 1.6), (-Bx + 0.1, yd + 0.5, zs + 0.1))]   # above the -x quarter bar (z <= 1.55 here)
  mover('body', 'rotate', (0, 0, 1), (0, 0, 0), body, 'turn', reach_from='tail', journal_r=rp)
  feat('tail_pole', 'control', V3((xt1 + 0.1, 0.3, zt1 + 0.05)), reach_from='tail', tags=['tail_pole'], does='push the tail pole round to turn the body and sails into the wind')
  u_ = V3((0, math.cos(math.radians(225)), math.sin(math.radians(225))))
  feat('sails', 'control', M_sh @ (V3((0.2, 0, 0)) + u_ * 3.0), tags=['sails'], does='four common sails: cloth spread for a light wind, reefed or stripped in a gale')
  feat('stones', 'control', V3((xn, 0, ztop_r)), reach_from='grind', tags=['millstones'], does='the runner grinds grain fed from the hopper into meal')
  feat('hopper', 'control', V3((hx, hy, ztop_r + 0.6)), reach_from='grind', tags=['hopper'], does='holds grain that trickles into the runner\'s eye')
  feat('brake', 'control', V3((xn - 0.4, -By + 0.18, zsf + 1.1)), reach_from='grind', tags=['brake'], does='the brake lever closes the band on the brake wheel to stop the sails')
  feat('door', 'openable', V3((-Bx, yd, zf + 0.9)), hinge=[0, 0, 1], reach_from='ladder', tags=['door'], does='the back door at the ladder\'s head')
  USE.append(('tail', xt1 - 0.4, 0.0, 0.0)); USE.append(('grind', xn - 0.65, -0.35, zsf)); USE.append(('ladder', -Bx - 0.45, yd, zf - 0.35))   # on the ladder's head, at the door
  print('WORKS_POSTMILL sails R %.1f hub z %.1f, body %.1f x %.1f, brake %d cogs, nut %d staves' % (Rs_, zh, 2 * Bx, 2 * By, ncog, nst))


# ------------------------------------------------------------------------------------------------ era V village lift pump
def lift_pump():
  """a village lift pump (original design): a cast-iron barrel column on a dressed stone slab over the well, a piston
  (bucket) on a rod worked by a long iron handle pivoted on cheeks at the column's cap, a spout over a stone trough.
  Pressing the handle down lifts the rod; the bucket valve brings water up and it runs out of the spout."""
  rc = F['col_r']; Hc = F['col_h']; zs_ = F['slab_t']; La, Ls = F['handle_long'], F['handle_short']; zp = zs_ + Hc + 0.23   # the short arm swings 5 cm down: pivot 12 cm over the cap
  iron = _mat('cast_iron', None, 'rock_boulder_dry', 12.0, metal=1.0, target=(0.05, 0.055, 0.05), contrast=0.35, rough=0.6, smooth=True)
  water = _mat('well_water', None, 'rock_boulder_dry', 1.0, target=(0.03, 0.04, 0.04), contrast=0.0, rough=0.05, smooth=True)
  stone((0.0, 0.0, 0.0), (0.8, 0.8, zs_), yaw=0.0)   # the well's cover slab (flat bed)
  disc(V3((0, 0, zs_ + 0.03)), rc + 0.06, 0.06, iron, seg=32)   # base flange
  annulus((0, 0, zs_ + 0.06 + Hc / 2), F['bore_r'] + 0.006, rc, Hc, iron, seg=32, axis='z')   # the barrel, bored for the bucket and rod
  annulus((0, 0, zs_ + Hc + 0.06 + 0.025), 0.02, rc + 0.03, 0.05, iron, seg=32, axis='z')   # cap with the rod's hole
  px = 0.02 - Ls   # pivot behind the axis so the rod's eye comes over the barrel's bore
  for sy in (-1, 1): panel(V3((px, sy * 0.035, zp - 0.045)), (0.12, 0.012, 0.16), iron, bevel=0.15)   # cheeks carrying the pin
  bar(V3((px, -0.05, zp)), V3((px, 0.05, zp)), 0.012, iron, sides=10)   # pivot pin
  # spout on the trough side, a stone trough with water in it
  zsp = zs_ + F['spout_h']
  tube([V3((rc - 0.01, 0, zsp + 0.06)), V3((rc + 0.18, 0, zsp + 0.02)), V3((rc + 0.5, 0, zsp - 0.05))], 0.032, iron, taper=0.15, seg=12, wide=1.0, tall=1.0)
  tx = 0.45 - 0.25; tw, tl, th = F['trough_w'], F['trough_l'], F['trough_h']
  # trough: a hollowed block (base + four walls), sitting on the ground in front of the slab
  stone((tx + tw / 2 + 0.25, 0.0, 0.0), (tw - 0.004, tl, 0.08), yaw=0.0)
  for (cx, cy, sx_, sy_) in ((tx + 0.25 + 0.04, 0, 0.08, tl), (tx + 0.25 + tw - 0.04, 0, 0.08, tl), (tx + 0.25 + tw / 2, -tl / 2 + 0.04, tw - 0.17, 0.08), (tx + 0.25 + tw / 2, tl / 2 - 0.04, tw - 0.17, 0.08)):
    panel(V3((cx, cy, 0.08 + (th - 0.08) / 2 + 0.002)), (sx_ - 0.004, sy_ - 0.004, th - 0.08), 'granite_b', bevel=0.06)
  zw = 0.08 + (th - 0.08) * 0.25; panel(V3((tx + 0.25 + tw / 2, 0, (0.084 + zw) / 2)), (tw - 0.17, tl - 0.17, zw - 0.084), water, bevel=0.05)
  # the handle: long arm to the grip, short arm over the rod; the rod down through the cap into the barrel
  hz = zp
  ho = panel(V3((px + (Ls - La) / 2, 0, hz)), (La + Ls, 0.028, 0.045), iron, bevel=0.2); bore(ho, (px, -0.05, hz), (px, 0.05, hz), 0.016)
  bar(V3((px - La + 0.03, 0, hz)), V3((px - La - 0.14, 0, hz - 0.05)), 0.02, iron, sides=10)   # the grip, turned down
  xr = px + Ls - 0.02   # the rod's eye at the short arm's end
  bar(V3((xr, 0, hz - 0.03)), V3((xr, 0, zs_ + Hc - 0.25)), 0.012, iron, sides=8)   # pump rod (its bucket hangs out of sight in the barrel)
  # movers: the handle swings on its pin; the rod slides with it (the linkage at the eye is flex in both sweeps)
  eye = box_r((xr - 0.04, -0.03, hz - 0.06), (xr + 0.04, 0.03, hz + 0.03))
  mover('rod', 'slide', (0, 0, 1), (xr, 0, hz), [cyl_r((xr, 0, zs_ + Hc - 0.27), (xr, 0, hz - 0.02), 0.017)], 'pump', reach_from='pump', path=[[0, 0, Ls * math.sin(math.radians(F['swing_deg']))], [0, 0, -2 * Ls * math.sin(math.radians(F['swing_deg']))]],
        travel_m=2 * Ls * math.sin(math.radians(F['swing_deg'])), flex=[eye], couple={'to': 'handle', 'kind': 'lever', 'at': V3((xr, 0, hz))})
  # region y +-0.026: the grip bar (r 0.02 plus hand jitter) left side faces at y -0.0207 with the frame (rig.py), cheeks start at 0.029
  mover('handle', 'rotate', (0, 1, 0), (px, 0, hz), [box_r((px - La - 0.2, -0.026, hz - 0.1), (xr + 0.035, 0.026, hz + 0.03))], 'pump', reach_from='pump',
        range_deg=[-F['swing_deg'], F['swing_deg']], journal_r=0.012, flex=[eye])
  feat('handle', 'control', V3((px - La - 0.08, 0, hz - 0.03)), reach_from='pump', tags=['handle'], does='press down to lift the rod and the water')
  feat('spout', 'control', V3((rc + 0.5, 0, zsp - 0.05)), reach_from='fill', tags=['spout'], does='water runs out over the trough or into a bucket')
  feat('trough', 'holder', V3((tx + 0.25 + tw / 2, 0, th)), r=min(tw, tl) / 2 - 0.1, depth=th - 0.09, reach_from='fill', tags=['trough'], does='holds water for drinking animals and washing')
  USE.append(('pump', px - La - 0.45, -0.25, 0.0)); USE.append(('fill', tx + 0.1, -tl / 2 - 0.35, 0.0))
  print('WORKS_PUMP column %.2f m, handle %.2f:%.2f, bore r %.3f' % (Hc, La, Ls, F['bore_r']))


# ------------------------------------------------------------------------------------------------ era I hand machines (duet 12 Dec)
# ------------------------------------------------------------------------------------------------ era IV canal lock
def canal_lock():
  """a narrow-boat canal lock (original layout): an ashlar chamber between two pounds, a single top gate on the upper
  sill and a mitred pair at the bottom (the mitre points upstream, so the higher water presses the leaves shut), each
  leaf hung on a round heel post turning in a pintle and an iron collar strapped back to the coping, and swung by a long
  oak balance beam the lock-keeper leans on. Every leaf carries a paddle (a sliding board over a culvert) wound up by a
  rack and pinion with a crank key. Open leaves lie in recesses in the walls, so a boat has the chamber's full width.
  Towpaths both sides. Built with the chamber full: top gate shut, bottom gates shut."""
  Wc, Lc, rise, dl = F['chamber_w'], F['chamber_l'], F['rise_m'], F['depth_m']; wt, pw = F['wall_t'], F['path_w']
  Zf = F['floor_t']; Zl = Zf + dl; Zu = Zl + rise; Zs = Zu - dl; Zc = Zu + F['freeboard_m']; ga = F['gate_above_m']
  m = math.radians(F['mitre_deg']); dr = F['recess_m']; t_r = F['rail_t']; rh = F['heel_r']; bl = F['beam_l']
  yh = Wc / 2 + dr - 0.22   # heel axes: in the recess, the open leaf (paddles outward) clear of the chamber line
  Lg = (yh - 0.037) / math.cos(m); Lt = 2 * yh - 0.03   # the mitre posts' downstream corners meet 3-4 mm off the centre line   # bottom leaves meet at the mitre; the top leaf spans into a quoin notch
  x0, x1 = -F['upper_l'], Lc + F['lower_l']   # model ends: upper approach, lower tail
  ash = [_mat('ashlar_a', None, 'rock_face', 1.6, target=(0.42, 0.39, 0.34), contrast=0.7), _mat('ashlar_b', None, 'rock_face_03', 1.6, target=(0.39, 0.37, 0.33), contrast=0.7),
         _mat('ashlar_c', None, 'rock_face', 1.6, target=(0.44, 0.40, 0.34), contrast=0.7)]
  ashw = _mat('ashlar_wet', None, 'mossy_rock', 1.4, target=(0.13, 0.13, 0.10), contrast=0.7)   # below the upper water line: wet, slimed
  grass = _mat('towpath', None, 'sparse_grass', 2.5, target=(0.17, 0.17, 0.12))   # 13 Dec works5o: luma 0.23 vs 0.28; works5k: lock object luma 0.17 vs real 0.28   # 13 Dec works4e: object saturation 0.45 vs real 0.41
  iron = _mat('lock_iron', None, 'green_metal_rust', 2.0, metal=1.0, target=(0.07, 0.06, 0.05), contrast=0.6, rough=0.6)
  wm = _mat('canal_water', None, 'brown_mud_02', 3.0, target=(0.02, 0.025, 0.02), rough=0.06, smooth=True)
  xr_b = (Lc - Lg - 0.2, Lc + 0.18); xr_t = (-Lt - 0.2, 0.18); xq = (-1.4, 0.2)   # the top leaf's head swings upstream along its arc: the +y wall is set back until the head is inside the chamber line
  def inner(x, z, sy):   # the wall's chamber face (y, for side sy) at x, z: set back in the gate recesses
    if xr_b[0] <= x <= xr_b[1] and z >= Zf - 1e-6: return Wc / 2 + dr
    if sy < 0 and xr_t[0] <= x <= xr_t[1] and z >= Zs - 1e-6: return Wc / 2 + dr
    if sy > 0 and xq[0] <= x <= xq[1] and z >= Zs - 1e-6: return Wc / 2 + dr
    return Wc / 2
  # floor slab under everything (chamber bed, wall footings, towpaths), the upper bed raised to the sill
  W_all = Wc + 2 * (wt + pw)
  panel(V3(((x0 + x1) / 2, 0, Zf / 2)), (x1 - x0, W_all, Zf), ash[1], bevel=0.02)
  panel(V3(((x0 + 0.3) / 2, 0, (Zf + Zs) / 2)), (0.3 - x0, Wc - 0.006, Zs - Zf), ash[0], bevel=0.01)   # upper bed: the sill's drop is at x 0.3
  # walls: coursed ashlar from the floor to the coping, blocks broken at the recesses
  nc = max(2, round((Zc - 0.3 - Zf) / 0.3)); hc = (Zc - 0.3 - Zf) / nc
  cuts = sorted({xr_b[0], xr_b[1], xr_t[0], xr_t[1], xq[0], xq[1]})
  for sy in (-1, 1):
    for k in range(nc + 1):
      zb = Zf + k * hc; h_ = hc if k < nc else 0.3; cop = k == nc
      x = x0 + (rnd.uniform(0.0, 0.4) if k % 2 else 0.0)
      xs_ = [x0] if x == x0 else [x0, x]
      while xs_[-1] < x1 - 1e-6:
        L_ = rnd.uniform(0.9, 1.25) if cop else rnd.uniform(0.55, 0.9); nx = min(x1, xs_[-1] + L_)
        for c_ in cuts:   # a block never straddles a recess edge
          if xs_[-1] + 0.05 < c_ < nx: nx = c_; break
        if x1 - nx < 0.2: nx = x1
        xs_.append(nx)
      for a_, b_ in zip(xs_[:-1], xs_[1:]):
        if b_ - a_ < 0.04: continue
        xm_ = (a_ + b_) / 2; segs = [(zb, h_)]
        if zb < Zs < zb + h_ and inner(xm_, Zs + 0.01, sy) != inner(xm_, zb + 0.01, sy): segs = [(zb, Zs - zb), (Zs, zb + h_ - Zs)]   # the top gate's recesses start at the sill: split the course there
        for zb_, hh_ in segs:
          yi = inner(xm_, zb_ + 0.01, sy) - (0.05 if cop else 0.0); yo = Wc / 2 + wt
          jx = 0.003; jz = 0.003 if not cop else 0.0
          mat = ash[rnd.randrange(3)] if (zb_ > Zu + 0.05 or cop) else ashw
          inset = rnd.uniform(-0.004, 0.004)
          panel(V3((xm_, sy * ((yi + yo) / 2 + inset / 2), zb_ + hh_ / 2)), (b_ - a_ - 2 * jx, yo - yi - abs(inset), hh_ - 2 * jz), mat, bevel=0.05 if not cop else 0.12)
  # towpaths: earth banks behind the walls, grassed, a little below the coping
  # (13 Dec works4e: boxed banks read as a green block standing on the field; the banks now fall to the ground in a grassed batter)
  yi, yo, Zt = Wc / 2 + wt + 0.002, Wc / 2 + wt + pw - 0.002, Zc - 0.04; ys = yo + 0.004 + F.get('bank_batter', 1.2) * (Zt - 0.003)
  for sy in (-1, 1):
    pts = [(yi, Zf + 0.003), (yo + 0.004, Zf + 0.003), (yo + 0.004, 0.003), (ys, 0.003), (yo, Zt), (yi, Zt)]
    prism_yz([(sy * y_, z_) for y_, z_ in pts], x0 + 0.004, x1 - 0.004, grass)
  # ---------------------------------------------------------------- gate leaves (built along +x from the heel axis, then placed)
  def leaf(name, heel, yaw, s, zb, Lleaf, paddles, beam_len, fx):
    """s: which local side (+1/-1 y) is upstream (the planked face). Returns the leaf's matrix."""
    zt = Zc + ga; M_ = Matrix.Translation(V3((heel[0], heel[1], 0))) @ Matrix.Rotation(yaw, 4, 'Z')
    before = set(bpy.data.objects)
    bar(V3((0, 0, zb)), V3((0, 0, zt)), rh, 'oak', sides=14)   # heel post: the beam sits on it and on the mitre post
    panel(V3((Lleaf - 0.11, 0, (zb + zt) / 2)), (0.22, t_r + 0.03, zt - zb), 'oak', bevel=0.06)   # mitre / head post
    nr = max(3, int((zt - zb) / 0.55)); zr_ = [zb + 0.12 + k * (zt - zb - 0.24) / (nr - 1) for k in range(nr)]
    for k, z_ in enumerate(zr_):   # rails between the posts (the top one stops short of the collar)
      a_ = rh + (0.06 if k == nr - 1 else -0.02); panel(V3(((a_ + Lleaf - 0.22) / 2, 0, z_)), (Lleaf - 0.22 - a_, t_r, 0.18), 'oak', bevel=0.06)
    npk = max(3, int((Lleaf - 0.22 - (rh + 0.01)) / 0.2)); wp = (Lleaf - 0.22 - (rh + 0.01)) / npk
    for k in range(npk):   # upstream planking, vertical boards
      xk = rh + 0.01 + (k + 0.5) * wp
      panel(V3((xk, s * (t_r / 2 + 0.026), (zb + zt - 0.12) / 2)), (wp - 0.006, 0.05, zt - 0.12 - zb), 'oak' if k % 2 else 'oak_log', bevel=0.08)
    bar(V3((rh + 0.12, -s * (t_r / 2 + 0.035), zb + 0.2)), V3((Lleaf - 0.3, -s * (t_r / 2 + 0.035), zt - 0.35)), 0.055, 'oak', sides=8)   # downstream brace
    # balance beam on the leaf top, out behind the heel over the towpath
    panel(V3(((Lleaf - 0.2 - beam_len) / 2, 0, zt + 0.14)), (Lleaf - 0.2 + beam_len, 0.22, 0.28), 'oak', bevel=0.1)   # stops short of the mitre (the pair's beams would cross there)
    pads = []
    for j, xp in enumerate(paddles):   # paddles: a board sliding in guides over the culvert, rack rod up to the gear on the leaf top
      yp = -s * 0.17; zp = zb + 0.25   # out past the beam's side (0.11), so the rack rod rises clear of it
      panel(V3((xp, yp, zp + 0.2)), (0.42, 0.07, 0.4), 'oak', bevel=0.1)
      for gx in (-1, 1): panel(V3((xp + gx * 0.235, -s * 0.1475, zp + 0.5)), (0.04, 0.105, 1.0), iron, bevel=0.1)   # guides fixed on the rails
      bar(V3((xp, yp, zp + 0.4)), V3((xp, yp, zt + 0.42)), 0.018, iron, sides=8)   # rack rod
      for gx in (-1, 1): panel(V3((xp + gx * 0.036, yp, zt + 0.14)), (0.012, 0.09, 0.34), iron, bevel=0.1)   # gear cheeks either side of the rod, on the top rail
      bar(V3((xp, yp - s * 0.03, zt + 0.22)), V3((xp, yp - s * 0.13, zt + 0.22)), 0.016, iron, sides=4)   # square spindle for the crank key, in front of the rod
      pads.append((xp, yp, zp))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new: o.matrix_world = M_ @ o.matrix_world
    # collar: an iron ring round the heel post under the beam, strapped back to the coping (fixed)
    zc_ = zt - 0.06; ring(V3((heel[0], heel[1], zc_)), rh + 0.015, 0.012, iron, seg=36, rseg=6, axis='x').matrix_world = Matrix.Translation(V3((heel[0], heel[1], zc_))) @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Translation(-V3((heel[0], heel[1], zc_)))
    wy = 1 if heel[1] > 0 else -1; anc = V3((heel[0], wy * (Wc / 2 + dr + 0.25), Zc + 0.012))
    bar(V3((heel[0], heel[1] + wy * (rh + 0.027), zc_)), anc + V3((0, 0, 0.02)), 0.016, iron, sides=6)
    panel(V3((anc.x, anc.y, Zc + 0.006)), (0.16, 0.12, 0.012), iron, bevel=0.2)   # anchor plate leaded into the coping
    # movers: paddles first (they ride on the leaf), then the leaf with its heel post, planks, beam and gear
    Rz = M_.to_3x3(); dW = Rz @ V3((1, 0, 0)); zt_ = zt
    for j, (xp, yp, zp) in enumerate(pads):
      c_ = M_ @ V3((xp, yp, zp + 0.2))
      mover('%s_paddle%d' % (name, j + 1), 'slide', (0, 0, 1), c_, [cyl_r(c_ - dW * 0.215, c_ + dW * 0.215, 0.215), cyl_r(M_ @ V3((xp, yp, zp + 0.4)), M_ @ V3((xp, yp, zt_ + 0.45)), 0.022)],
            'wind', whole=True, parent=name, flex=fx, path=[[0, 0, F['paddle_lift']]], travel_m=F['paddle_lift'], paddle_w=0.42, paddle_h=0.4)
    regs = [cyl_r(V3((heel[0], heel[1], zb - 0.01)), V3((heel[0], heel[1], zt + 0.03)), rh + 0.01),
            cyl_r(M_ @ V3((0.22, 0, zb - 0.01)), M_ @ V3((0.22, 0, zt + 0.03)), 0.2)]   # the heel-end planks and paddle guides (the horizontal cylinders start at 0.32; the collar ring stays mostly outside)
    zz = zb
    while zz < zt + 0.35:
      regs.append(cyl_r(M_ @ V3((0.32, 0, zz)), M_ @ V3((Lleaf + 0.02, 0, zz)), 0.24)); zz += 0.3
    regs.append(cyl_r(M_ @ V3((-0.2, 0, zt + 0.14)), M_ @ V3((-beam_len - 0.02, 0, zt + 0.14)), 0.2))
    return M_, regs
  zbl = Zf + 0.012; zbt = Zs + 0.012
  FX = {'low': [box_r((0.215, -(Wc / 2 + dr) + 0.003, Zu - 0.27), (Lc + 0.18, Wc / 2 + dr - 0.003, Zu + 0.005))],   # the water a leaf and its paddles
        'top': [box_r((x0 + 0.003, -(Wc / 2 + dr) + 0.003, Zu - 0.27), (-0.13, Wc / 2 + dr - 0.003, Zu + 0.005))]}  # swing through (levels made equal first)
  _push = lambda nm: 'push_top' if nm == 'leaf_top' else 'push_' + nm[-5:]   # push_low_l / push_low_r
  _wind = lambda nm, j: 'wind_top%d' % (j + 1) if nm == 'leaf_top' else 'wind_' + nm[-5:]
  legs = {}
  for sy, nm in ((1, 'leaf_low_l'), (-1, 'leaf_low_r')):   # bottom pair: from each heel toward the centre, pointing upstream
    d_ = V3((-math.sin(m), -sy * math.cos(m), 0)); yaw = math.atan2(d_.y, d_.x)
    s = 1 if -math.sin(yaw) < 0 else -1   # local +y maps to (-sin yaw, cos yaw): the planked face looks upstream (-x)
    legs[nm] = leaf(nm, (Lc, sy * yh), yaw, s, zbl, Lg, [0.5], bl, FX['low']) + (sy, yaw, s)
  # top gate: one leaf from the -y heel across to the +y quoin
  yaw_t = math.pi / 2; s_t = 1 if -math.sin(yaw_t) < 0 else -1
  legs['leaf_top'] = leaf('leaf_top', (0.0, -yh), yaw_t, s_t, zbt, Lt, [0.5, Lt - 0.5], bl, FX['top']) + (-1, yaw_t, s_t)
  # leaves turn about their heel posts: bottom pair into the chamber (into their recesses), the top leaf into the upper pound
  def open_sense(yaw, target):
    for sg in (1, -1):
      a_ = yaw + sg * 0.3
      if math.cos(a_ - target) > math.cos(yaw - target): return sg
  for nm, (M_, regs, sy, yaw, s) in legs.items():
    tgt = math.pi   # open = the leaf lying along -x from its heel
    ang = math.degrees(abs(math.atan2(math.sin(tgt - yaw), math.cos(tgt - yaw)))); sg = open_sense(yaw, tgt)
    heel = M_.translation
    fx = FX['top' if nm == 'leaf_top' else 'low']
    mover(nm, 'rotate', (0, 0, 1), V3((heel.x, heel.y, 0)), regs, 'push', reach_from=_push(nm), whole=True,
          journal_r=rh, range_deg=sorted([0, sg * round(ang, 1)]), leaf_l=Lg if nm != 'leaf_top' else Lt, beam_l=bl, flex=fx)
  # bollards on the towpaths at each end, a lock key resting on the coping
  for x_, sy in ((-2.6, 1), (Lc + 1.4, -1)):
    bar(V3((x_, sy * (Wc / 2 + wt + 0.45), Zc - 0.06)), V3((x_, sy * (Wc / 2 + wt + 0.45), Zc + 0.55)), 0.11, 'oak_log', sides=12)
  # water: chamber full to the upper level, the upper pound above the top gate, the lower pound below the bottom pair
  yw, yw2 = Wc / 2 - 0.004, Wc / 2 + dr - 0.004
  def wpoly(pts, z):
    bm_ = bmesh.new(); vs = [bm_.verts.new((p[0], p[1], z)) for p in pts]; f_ = bm_.faces.new(vs)
    if f_.normal.z < 0: f_.normal_flip()
    ex = bmesh.ops.extrude_face_region(bm_, geom=[f_]); vv = [e for e in ex['geom'] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm_, vec=(0, 0, -0.25), verts=vv); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces)
    me_ = bpy.data.meshes.new('water'); bm_.to_mesh(me_); bm_.free(); o = bpy.data.objects.new('water', me_); bpy.context.collection.objects.link(o)
    me_.uv_layers.new(); log_uv(o); return finish(o, wm)
  def face_pt(sy, off, ytarget=None, xtarget=None):   # a point on a closed bottom leaf's face line, offset off (+ upstream)
    h = V3((Lc, sy * yh, 0)); d_ = V3((-math.sin(m), -sy * math.cos(m), 0)); u = V3((-math.cos(m), sy * math.sin(m), 0))
    b_ = h + u * off
    if ytarget is not None: t_ = (ytarget - b_.y) / d_.y
    else: t_ = (xtarget - b_.x) / d_.x
    return b_ + d_ * t_
  up_ = [(0.215, -yw), (0.215, yw), (xr_b[0] + 0.003, yw), (xr_b[0] + 0.003, yw2)]
  up_ += [tuple(face_pt(1, 0.15, ytarget=yw2))[:2], tuple(face_pt(1, 0.15, ytarget=0.0))[:2], tuple(face_pt(-1, 0.15, ytarget=-yw2))[:2]]
  up_ += [(xr_b[0] + 0.003, -yw2), (xr_b[0] + 0.003, -yw)]
  wpoly(up_, Zu)
  wpoly([(x0 + 0.003, -yw), (x0 + 0.003, yw), (xq[0] + 0.003, yw), (xq[0] + 0.003, yw2), (-0.15, yw2), (-0.15, -yw2), (xr_t[0] + 0.003, -yw2), (xr_t[0] + 0.003, -yw)], Zu)
  pl = face_pt(1, -0.215, xtarget=xr_b[1] - 0.003); pr = face_pt(-1, -0.215, xtarget=xr_b[1] - 0.003)
  lo_ = [(x1 - 0.003, yw), (xr_b[1] - 0.003, yw), (pl.x, min(pl.y, yw2)), tuple(face_pt(1, -0.215, ytarget=0.0))[:2], (pr.x, max(pr.y, -yw2)), (xr_b[1] - 0.003, -yw), (x1 - 0.003, -yw)]
  wpoly(lo_, Zl)
  # features and use points
  for nm, (M_, regs, sy, yaw, s) in legs.items():
    be = M_ @ V3((-bl + 0.15, 0, Zc + ga + 0.14))
    feat('beam_' + nm, 'control', be, reach_from=_push(nm), tags=['balance_beam', 'gate'], does='lean back on the beam and walk it round: the leaf swings open once the water is level both sides')
  for nm in [n_ for n_ in legs]:
    for j, mv in enumerate([x for x in MOVERS if x['name'].startswith(nm + '_paddle')]):
      gp = V3(mv['pivot']) + V3((0, 0, Zc + ga + 0.22 - mv['pivot'].z)); un = _wind(nm, j)   # the keeper stands on the coping beside each gear
      USE.append((un, gp.x, (1 if gp.y > 0 else -1) * (Wc / 2 + dr + 0.05), Zc))   # on the coping (the recesses set the wall back)
      feat('gear_%s_%d' % (nm, j + 1), 'control', gp, reach_from=un, tags=['paddle_gear'],
           does='fit the crank key on the spindle and wind: the paddle lifts and water runs through the culvert')
  feat('chamber', 'control', V3((Lc / 2, 0, Zu)), tags=['lock_chamber'], does='a boat rises or falls %.1f m between the pounds' % rise)
  for nm, (M_, regs, sy, yaw, s) in legs.items():   # behind each beam's end, on the towpath
    pe = M_ @ V3((-bl - 0.3, 0, 0)); USE.append((_push(nm), pe.x, pe.y, Zc - 0.04))
  print('WORKS_LOCK chamber %.2f x %.1f m rise %.1f m; bottom leaves %.2f m at %.0f deg mitre, top leaf %.2f m; beams %.1f m' % (Wc, Lc, rise, Lg, F['mitre_deg'], Lt, bl))



# ------------------------------------------------------------------------------------------------ era IV Scotch-type brick kiln
_BT = 1 / 2.25   # brick scans: medieval_red_brick tiles 30 courses of 75 mm (2.25 m)
_mat('kiln_brick', None, 'medieval_red_brick', _BT, target=(0.38, 0.26, 0.21), contrast=0.85)   # 13 Dec works5o: luma 0.11 vs 0.17, sat 0.63 vs 0.61; works5k: object luma 0.08 vs real 0.17, sat 0.67 vs 0.61; weathered red brick walls, mortar joints in the scan
_mat('kiln_brick_sooty', None, 'medieval_red_brick', _BT, target=(0.06, 0.04, 0.03), contrast=0.7)   # round the fire holes and the clammed wicket
_mat('green_brick', None, 'factory_brick', 1 / 1.2, target=(0.30, 0.20, 0.14), contrast=0.6)   # the setting: dried, unfired bricks (paler, browner than fired)
_mat('setting_core', None, 'factory_brick', 1 / 1.2, target=(0.30, 0.20, 0.14), contrast=0.6)   # the stacked setting inside: half voids (set_share 0.5)
_mat('fired_brick', None, 'large_red_bricks', 1 / 0.9, target=(0.24, 0.09, 0.05), contrast=0.6)
_mat('clam_daub', None, 'brown_mud_02', 3.0, target=(0.20, 0.15, 0.11), contrast=0.6)
_mat('kiln_iron', None, 'green_metal_rust', 2.0, metal=1.0, target=(0.07, 0.055, 0.045), contrast=0.6, rough=0.65)

def brick_uv(o, course=None):
  """brick-scan UVs in metres, courses level: u runs along the face, v up it (log_uv turns the courses on the y faces
  upright). course: metres per tile (the scan's tile is 30 courses of 75 mm), the phase random per part"""
  me = o.data; uvl = me.uv_layers[0]; ou, ov = rnd.random(), rnd.random()
  for p in me.polygons:
    n_ = o.matrix_world.to_3x3() @ p.normal; ax = max(range(3), key=lambda k: abs(n_[k]))
    for li in p.loop_indices:
      co = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
      u_, v_ = (co.x, co.y) if ax == 2 else ((co.y, co.z) if ax == 0 else (co.x, co.z))
      uvl.data[li].uv = (ou + u_, ov + v_)
  return o

def brick_kiln():
  """an open-topped intermittent brick kiln of the Scotch type (original layout): a rectangular brick box with thick
  walls, fire holes along both long sides at ground level feeding tunnels that run across under the setting, a wicket
  (doorway) at each end. Shown set and ready to fire: the green bricks stacked in a lattice over the fire tunnels and
  closed on top by a course of platting laid flat, one wicket clammed up with brick and clay, the other still open
  with a stack of last firing's bricks beside it. Iron buckstays and tie rods hold the walls against the heat's
  swelling; each fire hole has a hinged iron door; split wood stacked along the sides"""
  Li, Wi, H, t = F['inner_l'], F['inner_w'], F['wall_h'], F['wall_t']; Lo, Wo = Li + 2 * t, Wi + 2 * t
  nf, fw, fh = F['fires_per_side'], F['fire_w'], F['fire_h']; ww, wh = F['wicket_w'], F['wicket_h']; hs = F['set_h']; bl, bw, bt = F['brick']
  xf = [-Li / 2 + (i + 0.5) * Li / nf for i in range(nf)]
  def arch_cutter(c, w, h, depth, axis):   # a round-headed opening (door or fire hole): box below the springing + half cylinder
    zs_ = h - w / 2; parts_ = []
    bpy.ops.mesh.primitive_cube_add(size=1, location=(c[0], c[1], zs_ / 2 - 0.05)); b_ = bpy.context.object
    b_.scale = (depth, w, zs_ + 0.1) if axis == 'x' else (w, depth, zs_ + 0.1); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=w / 2, depth=depth, location=(c[0], c[1], zs_), rotation=(0, math.pi / 2, 0) if axis == 'x' else (math.pi / 2, 0, 0))
    cy = bpy.context.object; md = b_.modifiers.new('u', 'BOOLEAN'); md.operation = 'UNION'; md.object = cy; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = b_; bpy.ops.object.modifier_apply(modifier='u'); bpy.data.objects.remove(cy, do_unlink=True); return b_
  # the shell: one solid (outer box less the chamber), fire holes and wickets cut through it, so no flush faces inside
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, H / 2)); sh = bpy.context.object; sh.scale = (Lo, Wo, H); bpy.ops.object.transform_apply(scale=True)
  md = sh.modifiers.new('bv', 'BEVEL'); md.width = 0.02; md.segments = 1; bpy.ops.object.modifier_apply(modifier='bv')
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, H / 2 + 0.3)); inn = bpy.context.object; inn.scale = (Li, Wi, H + 0.2); bpy.ops.object.transform_apply(scale=True)
  _cut_uv(sh, inn)
  for x_ in xf: _cut_uv(sh, arch_cutter((x_, 0), fw, fh, Wo + 0.4, 'y'))
  for sx in (-1, 1): _cut_uv(sh, arch_cutter((sx * (Li / 2 + t / 2), 0), ww, wh, t + 0.4, 'x'))
  sh.data.uv_layers.new(); log_uv(sh); brick_uv(sh); finish(sh, 'kiln_brick')
  # soot: a blackened brick lining round each fire hole's mouth (thin, set 4 mm proud of the face, the hole left clear)
  for x_ in xf:
    for sy in (-1, 1):
      bpy.ops.mesh.primitive_cube_add(size=1, location=(x_, sy * (Wo / 2 + 0.006), (fh + 0.2) / 2)); so = bpy.context.object
      so.scale = (fw + 0.1, 0.008, fh + 0.2); bpy.ops.object.transform_apply(scale=True)
      _cut_uv(so, arch_cutter((x_, sy * (Wo / 2 + 0.006)), fw + 0.02, fh + 0.01, 0.2, 'y'))
      so.data.uv_layers.new(); log_uv(so); brick_uv(so); finish(so, 'kiln_brick_sooty')
  # the setting: green bricks stacked over the tunnels (a solid core the tunnels are cut through; its faces are the lattice in
  # the brick scan), set back 3 cm from the walls (the setting never touches the walls: it shrinks in the fire)
  g_ = 0.03; zs0 = 0.005; bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, zs0 + hs / 2)); st = bpy.context.object;   # on a skim of sand, 5 mm
  st.scale = (Li - 2 * g_, Wi - 2 * g_, hs); bpy.ops.object.transform_apply(scale=True)
  for x_ in xf: _cut_uv(st, arch_cutter((x_, 0), fw + 0.012, fh + 0.006, Wi + 0.4, 'y'))   # the tunnels a little wider than the holes (no shared planes)
  bpy.ops.mesh.primitive_cube_add(size=1, location=(Li / 2 - g_, 0, wh / 2)); cv = bpy.context.object; cv.scale = (0.26, ww + 0.1, wh + 0.02); bpy.ops.object.transform_apply(scale=True)
  _cut_uv(st, cv)   # a bay at the open wicket, filled below with a true lattice of bricks on edge
  st.data.uv_layers.new(); log_uv(st); brick_uv(st); finish(st, 'setting_core')
  x_l = Li / 2 - g_ - 0.13 + 0.004 + bt / 2; pit = bl + 0.04; yb_ = (ww + 0.1) / 2 - 0.01
  for k in range(int((wh + 0.01) / (bw + 0.004))):   # bricks on edge, a hand's gap between them for the fire, alternate courses half a brick over
    z_ = 0.002 + k * (bw + 0.004) + bw / 2; y_ = -yb_ + bl / 2 + (pit / 2 if k % 2 else 0.0)
    while y_ + bl / 2 <= yb_:
      panel(V3((x_l + rnd.uniform(-0.003, 0.003), y_, z_)), (bt, bl, bw), 'green_brick', yaw=rnd.uniform(-0.02, 0.02), bevel=0.08); y_ += pit
  # platting: the top course laid flat edge to edge over the whole setting, ash-dusted
  nx_, ny_ = int((Li - 2 * g_) / (bl + 0.006)), int((Wi - 2 * g_) / (bw + 0.006))
  for i in range(nx_):
    for j in range(ny_):
      x_ = -(Li - 2 * g_) / 2 + (i + 0.5) * (Li - 2 * g_) / nx_; y_ = -(Wi - 2 * g_) / 2 + (j + 0.5) * (Wi - 2 * g_) / ny_
      panel(V3((x_, y_, zs0 + hs + 0.004 + bt / 2 + rnd.uniform(-0.001, 0.001))), (bl - 0.004, bw - 0.004, bt), 'green_brick', yaw=rnd.uniform(-0.02, 0.02), bevel=0.08)
  # the clammed wicket (-x): bricked up flush with the inside, daubed with clay on the outside
  xc = -(Li / 2 + t / 2); bpy.ops.mesh.primitive_cube_add(size=1, location=(xc + 0.02, 0, wh / 2)); cl = bpy.context.object; cl.scale = (t - 0.08, ww - 0.008, wh - 0.006)
  bpy.ops.object.transform_apply(scale=True); co_ = arch_cutter((xc, 0), ww - 0.006, wh - 0.003, t + 0.2, 'x'); md = cl.modifiers.new('i', 'BOOLEAN'); md.operation = 'INTERSECT'; md.object = co_; md.solver = 'EXACT'
  bpy.context.view_layer.objects.active = cl; bpy.ops.object.modifier_apply(modifier='i'); bpy.data.objects.remove(co_, do_unlink=True)
  cl.data.uv_layers.new(); log_uv(cl); brick_uv(cl); finish(cl, 'kiln_brick_sooty')
  for k in range(7):   # daub smeared over the joints in uneven patches
    panel(V3((xc + 0.02 - (t - 0.08) / 2 - 0.009 - 0.003 * k, rnd.uniform(-ww / 2 + 0.15, ww / 2 - 0.15), rnd.uniform(0.2, wh - 0.6))), (0.012, rnd.uniform(0.18, 0.3), rnd.uniform(0.15, 0.3)), 'clam_daub', bevel=0.3)
  # buckstays: iron bars up the long walls between the fire holes, tied across the open top by rods with nuts
  xb = [-Li / 2 - t / 2 + 0.15] + [(a + b) / 2 for a, b in zip(xf[:-1], xf[1:])] + [Li / 2 + t / 2 - 0.15]
  for x_ in xb:
    for sy in (-1, 1):
      panel(V3((x_, sy * (Wo / 2 + 0.031), (H + 0.12) / 2)), (0.1, 0.05, H + 0.12), 'kiln_iron', bevel=0.1)
    bar(V3((x_, -(Wo / 2 + 0.1), H + 0.03)), V3((x_, Wo / 2 + 0.1, H + 0.03)), 0.016, 'kiln_iron', sides=8)
    for sy in (-1, 1): panel(V3((x_, sy * (Wo / 2 + 0.072), H + 0.03)), (0.045, 0.03, 0.045), 'kiln_iron', bevel=0.15)   # nuts outside the stays
  # fire doors: an iron plate hung on two strap hinges beside each hole, a ring handle; pintles fixed to the wall
  for sy in (-1, 1):
    for i, x_ in enumerate(xf):
      yd = sy * (Wo / 2 + 0.032); xh = x_ - fw / 2 - 0.09; dw = fw + 0.14; z0, z1 = 0.03, fh + 0.06
      dor = panel(V3((xh + 0.02 + dw / 2, yd, (z0 + z1) / 2)), (dw, 0.016, z1 - z0), 'kiln_iron', bevel=0.12)
      for zk in (z0 + 0.1, z1 - 0.1):
        panel(V3((xh + 0.02 + dw * 0.4, yd + sy * 0.012, zk)), (dw * 0.8, 0.008, 0.05), 'kiln_iron', bevel=0.2)   # strap
        bar(V3((xh, yd, zk - 0.035)), V3((xh, yd, zk + 0.035)), 0.017, 'kiln_iron', sides=10)   # knuckle on the strap
        bar(V3((xh, yd, zk + 0.04)), V3((xh, yd, zk + 0.1)), 0.011, 'kiln_iron', sides=8)   # pintle above it, leaded into the wall
        panel(V3((xh, (Wo / 2 + 0.008) * sy, zk + 0.07)), (0.05, 0.016, 0.06), 'kiln_iron', bevel=0.2)
      bar(V3((xh + dw - 0.05, yd + sy * 0.03, (z0 + z1) / 2 - 0.05)), V3((xh + dw - 0.05, yd + sy * 0.03, (z0 + z1) / 2 + 0.05)), 0.008, 'kiln_iron', sides=6)   # handle
      nm = 'fire_door_%s%d' % ('n' if sy > 0 else 's', i + 1)
      ylo, yhi = (yd - 0.012, yd + 0.045) if sy > 0 else (yd - 0.045, yd + 0.012)   # plate, straps, handle: not the wall plates of the pintles
      regs = [box_r((xh + 0.012, ylo, z0 - 0.01), (xh + dw + 0.03, yhi, z1 + 0.01))] + [cyl_r(V3((xh, yd, zk - 0.037)), V3((xh, yd, zk + 0.037)), 0.019) for zk in (z0 + 0.1, z1 - 0.1)]
      mover(nm, 'rotate', (0, 0, 1), V3((xh, yd, 0)), regs, 'stoke', reach_from='stoke_%s%d' % ('n' if sy > 0 else 's', i + 1),
            whole=True, journal_r=0.017, range_deg=[0, 100] if sy > 0 else [-100, 0])
      USE.append(('stoke_%s%d' % ('n' if sy > 0 else 's', i + 1), x_, sy * (Wo / 2 + 0.75), 0.0))
      feat('fire_hole_%s%d' % ('n' if sy > 0 else 's', i + 1), 'control', V3((x_, sy * (Wo / 2), 0.25)), reach_from='stoke_%s%d' % ('n' if sy > 0 else 's', i + 1),
           tags=['fire_door'], does='swing the door open, feed split wood into the tunnel, shut it to hold the heat')
  # wood: split logs stacked along each long side, clear of the doors' swing
  for sy in (-1, 1):
    for k in range(10):
      zz = 0.085 + (k // 5) * 0.14; xx = -Lo / 2 - 0.2 - 0.9 + rnd.uniform(-0.02, 0.02); yy = sy * (Wo / 2 - 0.4 - (k % 5) * 0.15)
      bar(V3((xx, yy, zz)), V3((xx + 0.85, yy + rnd.uniform(-0.03, 0.03), zz + rnd.uniform(-0.02, 0.02))), 0.06, 'oak_log', sides=7)
  # fired bricks from the last burn, stacked in a hack beside the open wicket: courses crossed, 3 mm apart
  hx, hy = Lo / 2 + 0.45, Wi / 2 - 0.3
  for k in range(6):
    z_ = 0.002 + k * (bt + 0.003) + bt / 2
    if k % 2 == 0:
      for i in range(4): panel(V3((hx + i * (bw + 0.005), hy, z_)), (bw, bl, bt), 'fired_brick', yaw=rnd.uniform(-0.02, 0.02), bevel=0.08)
    else:
      for i in range(2):
        for j in range(2): panel(V3((hx - bw / 2 + bl / 2 + i * (bl + 0.005), hy - bl / 2 + bw / 2 + j * (bl - bw), z_)), (bl, bw, bt), 'fired_brick', yaw=rnd.uniform(-0.02, 0.02), bevel=0.08)
  feat('wicket', 'control', V3((Lo / 2 - 0.1, ww / 2 + 0.01, 0.9)), reach_from='set', tags=['wicket'], does='the setters carry green bricks in through here, and draw the fired ones out; clammed with brick and clay for the burn')
  feat('setting', 'control', V3((0, 0, hs)), tags=['setting'], does='%d green bricks set in a lattice over the fire tunnels' % int((Li - 2 * g_) * (Wi - 2 * g_) * hs * F['set_share'] / (bl * bw * bt)))
  feat('firewood', 'control', V3((-Lo / 2 - 0.7, Wo / 2 - 0.45, 0.2)), reach_from='fuel', tags=['firewood'], does='split wood for the fires')
  USE.append(('set', Lo / 2 + 0.5, 0.1, 0.0)); USE.append(('fuel', -Lo / 2 - 0.7, Wo / 2 + 0.2, 0.0))
  print('WORKS_BRICK_KILN inner %.1f x %.1f m, walls %.2f m high %.2f thick, %d fire holes a side, setting %.2f m' % (Li, Wi, H, t, nf, hs))



# ------------------------------------------------------------------------------------------------ era III stone arch bridge
_AT = 1 / 1.7   # large_sandstone_blocks_01 tiles ~3.7 courses of ~0.45 m ashlar
_mat('bridge_ashlar', None, 'large_sandstone_blocks_01', _AT, target=(0.22, 0.19, 0.14), contrast=0.85)
_mat('bridge_ashlar_wet', None, 'large_sandstone_blocks_01', _AT, target=(0.10, 0.10, 0.08), contrast=0.7)   # the abutments below the flood line
_mat('voussoir', None, 'rock_face_03', 1.4, target=(0.23, 0.20, 0.15), contrast=0.7)
_mat('bridge_road', None, 'rocky_terrain_02', 1.2, target=(0.14, 0.12, 0.10), contrast=0.7)
_mat('bank_grass', None, 'sparse_grass', 2.5, target=(0.11, 0.12, 0.07))
_mat('river_bed', None, 'river_small_rocks', 1.5, target=(0.12, 0.11, 0.09))
_mat('river_water', None, 'brown_mud_02', 3.0, target=(0.025, 0.03, 0.025), rough=0.06, smooth=True)

def prism_xz(pts, y0, y1, mat, uv=None):
  """a solid from an outline in the x-z plane (counter-clockwise seen from -y) run straight across y0..y1"""
  bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in pts]; b = [bm.verts.new((x, y1, z)) for x, z in pts]
  bm.faces.new(a[::-1]); bm.faces.new(b)
  for k in range(len(pts)): bm.faces.new((a[k], a[(k + 1) % len(pts)], b[(k + 1) % len(pts)], b[k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('prism'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('prism', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o)
  if uv: uv(o)
  return finish(o, mat)

def stone_bridge():
  """a single segmental stone arch over a walled river channel (original layout): voussoirs in three staggered rings
  across the barrel, the spandrels and abutments of coursed sandstone ashlar filled solid behind, a gentle hump in the
  road, parapets with coping stones, the banks faced with the same masonry and grassed on top"""
  S, f, d = F['span_m'], F['rise_m'], F['ring_d']; zs = F['spring_z']; T = F['abut_t']; Zb = F['bank_z']; hp_ = F['hump_m']
  bw, pt, ph = F['barrel_w'], F['parapet_t'], F['parapet_h']; rt = F['road_t']; Wb = F['bank_w']; Lh = F['approach_m']; zw = F['water_z']
  R = (S * S / 4 + f * f) / (2 * f); zc = zs - (R - f); th0 = math.asin(S / 2 / R); X = S / 2 + T; L2 = X + Lh
  deck = lambda x: Zb + hp_ * max(0.0, 1 - (x / X) ** 2)
  # abutments + spandrels + fill: one solid across the barrel, the ring's place left open (the joints 3 mm off the voussoirs)
  arc = [((R + d) * math.sin(-th0 + 2 * th0 * k / 47), zc + (R + d) * math.cos(-th0 + 2 * th0 * k / 47)) for k in range(48)]
  xs_ = [X - 2 * X * k / 40 for k in range(41)]
  poly = [(-X, 0.0), (-S / 2, 0.0), (-S / 2, zs)] + arc + [(S / 2, zs), (S / 2, 0.0), (X, 0.0)] + [(x_, deck(x_)) for x_ in xs_]
  prism_xz(poly, -bw / 2, bw / 2, 'bridge_ashlar', uv=brick_uv)
  # the ring: voussoirs wedge-cut, in three rows across the barrel, joints staggered row to row
  wr = (bw - 0.006) / 3
  for r_, n_ in enumerate((29, 28, 29)):
    y0 = -bw / 2 + r_ * (wr + 0.003); dl = 0.003 / R
    for k in range(n_):
      a0 = -th0 + 2 * th0 * k / n_ + dl; a1 = -th0 + 2 * th0 * (k + 1) / n_ - dl; rr0, rr1 = R, R + d - 0.003
      pts = [(rr0 * math.sin(a0), zc + rr0 * math.cos(a0)), (rr0 * math.sin(a1), zc + rr0 * math.cos(a1)), (rr1 * math.sin(a1), zc + rr1 * math.cos(a1)), (rr1 * math.sin(a0), zc + rr1 * math.cos(a0))]
      prism_xz(pts, y0, y0 + wr, 'voussoir')
  # road: rammed gravel over the hump and out along the banks; parapets with coping
  xr = [L2 - 2 * L2 * k / 120 for k in range(121)]; road = lambda x: deck(x) if abs(x) <= X else Zb
  yr = bw / 2 - pt - 0.003
  prism_xz([(x_, road(x_) + 0.003) for x_ in xr[::-1]] + [(x_, road(x_) + 0.003 + rt) for x_ in xr], -yr, yr, 'bridge_road')
  xp = [X - 2 * X * k / 60 for k in range(61)]
  for sy in (-1, 1):
    y0, y1 = (bw / 2 - pt, bw / 2) if sy > 0 else (-bw / 2, -bw / 2 + pt)
    prism_xz([(x_, deck(x_) + 0.003) for x_ in xp[::-1]] + [(x_, deck(x_) + 0.003 + ph) for x_ in xp], y0, y1, 'bridge_ashlar', uv=brick_uv)
    nseg = 16; ex = [-X + 2 * X * k / nseg for k in range(nseg + 1)]
    for a_, b_ in zip(ex[:-1], ex[1:]):   # coping stones, each laid to the slope under it
      m_ = (a_ + b_) / 2; s_ = (deck(b_) - deck(a_)) / (b_ - a_)
      panel(V3((m_, sy * (bw / 2 - pt / 2), deck(m_) + 0.003 + ph + 0.008 + 0.06)), ((b_ - a_) * math.sqrt(1 + s_ * s_) - 0.006, pt + 0.06, 0.12), 'voussoir', pitch=-math.atan(s_), bevel=0.15)
  # the channel walls either side of the barrel, the banks behind them, the river bed and the water
  for sx in (-1, 1):
    for sy in (-1, 1):
      y0, y1 = (bw / 2 + 0.003, Wb / 2) if sy > 0 else (-Wb / 2, -bw / 2 - 0.003)
      x0_, x1_ = (S / 2, X) if sx > 0 else (-X, -S / 2)
      prism_xz([(x0_, 0.0), (x1_, 0.0), (x1_, Zb), (x0_, Zb)], y0, y1, 'bridge_ashlar', uv=brick_uv)
    x0_, x1_ = (X + 0.003, L2) if sx > 0 else (-L2, -X - 0.003)
    prism_xz([(x0_, 0.0), (x1_, 0.0), (x1_, Zb), (x0_, Zb)], -Wb / 2, Wb / 2, 'bank_grass')
  prism_xz([(-S / 2 + 0.006, 0.005), (S / 2 - 0.006, 0.005), (S / 2 - 0.006, 0.15), (-S / 2 + 0.006, 0.15)], -Wb / 2, Wb / 2, 'river_bed')
  prism_xz([(-S / 2 + 0.003, 0.153), (S / 2 - 0.003, 0.153), (S / 2 - 0.003, zw), (-S / 2 + 0.003, zw)], -Wb / 2, Wb / 2, 'river_water')
  # use: walk on from either bank, lean on the parapet at the crown and look down
  zr = lambda x: road(x) + 0.003 + rt
  USE.append(('walk', -L2 + 0.8, 0.0, zr(-L2 + 0.8))); USE.append(('walk_far', L2 - 0.8, 0.0, zr(L2 - 0.8))); USE.append(('lean', 0.0, yr - 0.35, zr(0.0)))
  feat('parapet', 'control', V3((0.0, bw / 2 - pt, deck(0) + ph)), reach_from='lean', tags=['parapet'], does='lean on the coping and watch the river')
  feat('deck', 'control', V3((0.0, 0.0, zr(0.0))), tags=['walk_surface'], does='the road over the hump: carts and people cross')
  print('WORKS_BRIDGE span %.1f m rise %.1f m (R %.2f, springing %.0f deg) ring %.2f m, barrel %.1f m, crown fill %.2f m' % (S, f, R, math.degrees(th0), d, bw, deck(0) - (zc + R + d)))



# ------------------------------------------------------------------------------------------------ era V gas street lamp
_mat('lamp_iron', None, 'green_metal_rust', 2.5, metal=0.0, target=(0.035, 0.05, 0.04), contrast=0.5, rough=0.45)   # cast iron, painted dark green (paint: not metal); built solid, so RHO is a hollow casting's (~1/3 of 7200)
_mat('lamp_brass', None, 'green_metal_rust', 3.0, metal=1.0, target=(0.35, 0.26, 0.12), contrast=0.4, rough=0.35)
_mat('mantle', None, 'hessian_230', 12.0, target=(0.75, 0.73, 0.66), contrast=0.3)   # the ceramic gas mantle: a fine white net
_mat('lamp_flag', None, 'large_sandstone_blocks_01', 1 / 1.7, target=(0.2, 0.19, 0.17), contrast=0.7)

def lamp_glass(name='lamp_glass'):
  """crown glass panes: clear, a faint green, IOR 1.52 (kept out of the bake, exported with transmission)"""
  if name in M: return name
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (0.9, 0.95, 0.92, 1); b.inputs['Roughness'].default_value = 0.03; b.inputs['IOR'].default_value = 1.52
  b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Metallic'].default_value = 0.0; m['tw_clear'] = 1; M[name] = m; return name

def lathe(prof, mat, seg=32, c=(0.0, 0.0), flutes=0, depth=0.0, a0=0.0):
  """a turned or cast solid of revolution from (r, z) pairs bottom to top (closed at both ends); flutes: that many
  shallow grooves down the shaft (depth m) where the profile is plain"""
  bm = bmesh.new(); rows = []
  for k in range(seg):
    a = a0 + 2 * math.pi * k / seg; fl = (1 - depth * (0.5 + 0.5 * math.cos(flutes * a))) if flutes else 1.0
    rows.append([bm.verts.new((c[0] + math.cos(a) * r_ * (fl if fz else 1.0), c[1] + math.sin(a) * r_ * (fl if fz else 1.0), z_)) for r_, z_, fz in [(p[0], p[1], len(p) > 2 and p[2]) for p in prof]])
  n = len(prof)
  for k in range(seg):
    for j in range(n - 1): bm.faces.new((rows[k][j], rows[(k + 1) % seg][j], rows[(k + 1) % seg][j + 1], rows[k][j + 1]))
  bm.faces.new([rows[k][0] for k in range(seg)][::-1]); bm.faces.new([rows[k][n - 1] for k in range(seg)])
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('lathe'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('lathe', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def street_lamp():
  """a cast-iron gas street lamp (original design): a moulded bell base set into the pavement flags, a fluted shaft, a
  ladder bar the lamplighter leans his ladder on, and a four-sided glazed lantern under a pyramid roof and vent cap; one
  pane is a hinged door, a brass gas cock with a lever under the lantern, one upright mantle burner inside"""
  hp, rb, rs = F['post_h'], F['base_r'], F['shaft_r']; zl = hp + 0.03; lb, lt, lh = F['lant_bot'], F['lant_top'], F['lant_h']; dp = F['planted_m']
  # flagstones round the foot (the post goes down through them into its footing)
  for i in range(2):
    for j in range(2):
      panel(V3(((i - 0.5) * 0.6, (j - 0.5) * 0.6, 0.04)), (0.594, 0.594, 0.08), 'lamp_flag', bevel=0.06)
  ft = 0.08 + 0.003
  prof = [(rs * 0.95, -dp), (rs * 0.95, ft), (rb, ft), (rb, ft + 0.05), (rb * 0.92, ft + 0.08), (rb * 0.8, ft + 0.12), (rb * 0.86, ft + 0.16), (rb * 0.62, ft + 0.3),
          (rb * 0.48, ft + 0.5), (rb * 0.52, ft + 0.56), (rs * 1.25, ft + 0.62), (rs * 1.1, ft + 0.68), (rs, ft + 0.72, 1), (rs * 0.82, hp - 0.36, 1), (rs * 1.15, hp - 0.33),
          (rs * 1.15, hp - 0.27), (rs * 0.8, hp - 0.24), (rs * 0.8, hp - 0.06), (rs * 1.3, hp - 0.03), (rs * 1.3, hp)]
  lathe(prof, 'lamp_iron', seg=40, flutes=12, depth=0.06)
  # the post passes down through a hole in the flags (cut the four slabs round it)
  for o in [p_ for p_ in parts if p_.data.materials and p_.data.materials[0].name == 'lamp_flag']:
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rs * 0.95 + 0.004, depth=0.4, location=(0, 0, 0.04)); _cut_uv(o, bpy.context.object)
  # ladder bar through the shaft, ball ends
  za = hp - 0.3
  for sx in (-1, 1):
    bar(V3((sx * rs * 0.95, 0, za)), V3((sx * F['arm_l'], 0, za)), 0.016, 'lamp_iron', sides=10)
    lathe([(0.0, za - 0.03), (0.022, za - 0.022), (0.03, za), (0.022, za + 0.022), (0.0, za + 0.03)], 'lamp_iron', seg=16, c=(sx * (F['arm_l'] + 0.025), 0))
  # gas cock under the lantern: a brass body on the spigot, its lever (the lamplighter's pole hooks it)
  zk = hp - 0.15
  panel(V3((0, rs * 0.8 + 0.022, zk)), (0.05, 0.04, 0.05), 'lamp_brass', bevel=0.2)
  bar(V3((0, rs * 0.8 + 0.045, zk)), V3((0, rs * 0.8 + 0.06, zk)), 0.009, 'lamp_brass', sides=8)   # the plug's spindle (2 mm off the body and the lever)
  lv = panel(V3((0.06, rs * 0.8 + 0.066, zk)), (0.13, 0.008, 0.016), 'lamp_brass', bevel=0.2)
  bar(V3((0.122, rs * 0.8 + 0.066, zk - 0.04)), V3((0.122, rs * 0.8 + 0.066, zk + 0.002)), 0.006, 'lamp_brass', sides=6)   # the hook eye hangs from the lever end
  mover('gas_cock', 'rotate', (0, 1, 0), V3((0, rs * 0.8 + 0.066, zk)), [box_r((0.008, rs * 0.8 + 0.058, zk - 0.05), (0.135, rs * 0.8 + 0.074, zk + 0.012))], 'light',
        reach_from='pole', range_deg=[0, 90], journal_r=0.009)
  # lantern: a sheet-iron floor, four corner bars splaying out, glazing bars, panes, a pyramid roof, vent cap and finial
  lathe([(0.0, zl), (lb * 1.05, zl), (lb * 1.05, zl + 0.025), (0.0, zl + 0.025)], 'lamp_iron', seg=4, a0=math.pi / 4)   # square floor (4 sides, corners on the axes)
  zb_, zt_ = zl + 0.025, zl + 0.025 + lh
  cb = [V3((math.cos(a) * lb, math.sin(a) * lb, zb_)) for a in [math.pi / 4 + k * math.pi / 2 for k in range(4)]]
  ct = [V3((math.cos(a) * lt, math.sin(a) * lt, zt_)) for a in [math.pi / 4 + k * math.pi / 2 for k in range(4)]]
  for p0, p1 in zip(cb, ct): bar(p0, p1, 0.012, 'lamp_iron', sides=8)
  g_ = lamp_glass(); panes = []
  for k in range(4):
    a0, a1 = cb[k], cb[(k + 1) % 4]; b0, b1 = ct[k], ct[(k + 1) % 4]
    inset = lambda p, q: p + (q - p) * 0.06
    q = [inset(a0, a1), inset(a1, a0), inset(b1, b0), inset(b0, b1)]; q = [p + V3((0, 0, 0.02 if i < 2 else -0.02)) for i, p in enumerate(q)]
    nrm = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
    if nrm.dot(V3((q[0].x, q[0].y, 0))) < 0: nrm = -nrm
    bm = bmesh.new(); vs = [bm.verts.new(p - nrm * 0.0015) for p in q] + [bm.verts.new(p + nrm * 0.0015) for p in q]
    bm.faces.new(vs[:4][::-1]); bm.faces.new(vs[4:])
    for i in range(4): bm.faces.new((vs[i], vs[(i + 1) % 4], vs[4 + (i + 1) % 4], vs[4 + i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('pane'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('pane', me); bpy.context.collection.objects.link(o); me.uv_layers.new(); log_uv(o); finish(o, g_); panes.append((q, nrm))
    if k == 0:   # the door pane: an iron frame round it, a knob; hinged on its corner bar side
      for p0, p1 in zip(q, q[1:] + q[:1]): bar(p0 + nrm * 0.006, p1 + nrm * 0.006, 0.006, 'lamp_iron', sides=6)
      bar((q[1] + q[2]) / 2 + nrm * 0.012, (q[1] + q[2]) / 2 + nrm * 0.03, 0.006, 'lamp_brass', sides=8)
      hx = (q[0] + q[3]) / 2; dq = (q[3] - q[0]).normalized(); door_q, door_n = q, nrm
  zr_ = zt_ + 0.012
  lathe([(0.0, zt_ + 0.004), (lt * 1.2, zt_ + 0.004), (lt * 1.2, zr_), (lt * 0.25, zr_ + F['roof_h']), (0.05, zr_ + F['roof_h']), (0.05, zr_ + F['roof_h'] + 0.06),
         (0.08, zr_ + F['roof_h'] + 0.08), (0.08, zr_ + F['roof_h'] + 0.1), (0.02, zr_ + F['roof_h'] + 0.12), (0.012, zr_ + F['roof_h'] + 0.2), (0.0, zr_ + F['roof_h'] + 0.21)],
        'lamp_iron', seg=4, a0=math.pi / 4)
  # burner: a pipe up the middle, the mantle on it (the light's source)
  bar(V3((0, 0, zb_ + 0.003)), V3((0, 0, zb_ + 0.12)), 0.008, 'lamp_brass', sides=8)
  lathe([(0.0, zb_ + 0.125), (0.022, zb_ + 0.125), (0.024, zb_ + 0.16), (0.02, zb_ + 0.2), (0.0, zb_ + 0.205)], 'mantle', seg=16)
  # door: the pane and its frame swing out about the corner bar
  mg = (0.004, 0.035, 0.035)   # tight across the face (the corner bars stay fixed), loose out from it (frame, knob)
  mover('door', 'rotate', tuple(dq), V3(hx), [box_r(tuple(min(p[i] for p in door_q) - mg[i] for i in range(3)), tuple(max(p[i] for p in door_q) + mg[i] for i in range(3)))],
        'light', reach_from='climb', range_deg=[-35, 0], whole=True, journal_r=0.02)   # the hinge knuckles lie on the corner bar; past ~40 deg the flared door's top meets the next pane (enough to reach in and light or clean)
  feat('lamp', 'light', V3((0, 0, zb_ + 0.165)), dir=V3((0, 0, -1)), colour=[1.0, 0.88, 0.66], lumens=F['lumens'], source='coal gas mantle')
  feat('gas_cock', 'control', V3((0.12, rs * 0.8 + 0.066, zk)), reach_from='pole', tags=['gas_cock'], does='the lamplighter hooks the lever with his pole: gas on, the pilot lights the mantle; off at dawn')
  feat('ladder_bar', 'control', V3((F['arm_l'], 0, za)), reach_from='climb', tags=['ladder_bar'], does='the lamplighter leans his ladder here')
  USE.append(('climb', 0.55, 0.0, 0.08)); USE.append(('pole', 0.3, 0.75, 0.08)); USE.append(('walk', 1.0, -0.9, 0.08))   # the ladder foot; the pole from the pavement
  print('WORKS_LAMP post %.2f m, lantern %.2f-%.2f m wide, %d lm' % (hp, lb * 2 * 0.707, lt * 2 * 0.707, F['lumens']))



# ------------------------------------------------------------------------------------------------ era IV iron hand press
_mat('press_iron', None, 'green_metal_rust', 2.5, metal=0.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.5)   # cast iron, blacked
_mat('press_steel', None, 'green_metal_rust', 3.0, metal=1.0, target=(0.10, 0.10, 0.098), contrast=0.4, rough=0.74)   # wrought, oiled and dulled by use: platen face, bed, toggle, spindle (13 Dec works5o: bright bed/platen tops still read as sky mirrors, top luma 0.55 vs sides 0.19)
_mat('type_metal', None, 'green_metal_rust', 6.0, metal=0.0, target=(0.012, 0.012, 0.012), contrast=0.8, rough=0.62)   # inked type (lead-tin-antimony); 13 Dec works5k: bare metal tops mirrored the sky (top luma 0.55 vs 0.19), the type wears a dull ink film
_mat('parchment', None, 'hessian_230', 8.0, target=(0.46, 0.42, 0.33), contrast=0.25)   # the tympan's parchment and paper
_mat('ink_slab', None, 'rock_face_03', 3.0, target=(0.015, 0.015, 0.016), contrast=0.5, rough=0.6)   # 13 Dec CPU pre-check: type + ink slab at 0.05 baked pale and set the top check (0.55 vs 0.19); at 0.005 it passes

def hand_press():
  """an iron hand press (original design): two cast cheeks on long feet, a heavy head across their tops; under it the
  spindle the bar turns, a crank arm on it and a steel toggle down to the platen's piston, so a pull of the bar
  straightens the toggle and drives the platen down onto the forme; the bed carrying the forme runs in and out on ribs,
  wound by the rounce; a tympan (parchment on a frame, the frisket on it) hinged on the bed's outer end. Shown ready
  to load: bed run out, tympan raised"""
  cy, cz = F['cheek_y'], F['head_z']; zb = F['bed_z']; bl, bw_ = F['bed_l'], F['bed_w']; xo = F['bed_out']
  r_c, a_c, L_t = F['crank_r'], F['toggle_a'], F['toggle_l']; phi0 = math.radians(F['pull_deg'])
  vz = lambda ph: math.sqrt(L_t ** 2 - ((r_c * math.cos(ph) - a_c) ** 2 + (r_c * math.sin(ph)) ** 2)); trv = vz(0.0) - vz(phi0)   # the toggle straightening
  # feet and cheeks: one cast piece each side (cheek on a foot running fore and aft), the winter across under the bed
  for sy in (-1, 1):
    panel(V3((0.25, sy * cy, 0.05)), (1.5, 0.1, 0.1), 'press_iron', bevel=0.12)
    # 13 Dec CPU pre-check vs real Albion photos (realness z -7.5): square cheeks and a box head read as a timber frame;
    # real iron presses stand on round cast columns with a flared base and a capital, under an arched crown
    lathe([(0.105, 0.103), (0.085, 0.16), (0.062, 0.24), (0.058, cz - 0.09), (0.075, cz - 0.05), (0.09, cz - 0.003)], 'press_iron', 20, (0.0, sy * cy))
  panel(V3((0, 0, zb - 0.2)), (0.3, 2 * cy - 0.1 - 0.006, 0.16), 'press_iron', bevel=0.1)   # the winter (the bed's ribs bear on it)
  yh = cy + 0.11; prism_yz([(-yh, cz), (yh, cz), (yh, cz + 0.12)] + [(yh * math.cos(math.pi * k / 10), cz + 0.12 + 0.16 * math.sin(math.pi * k / 10)) for k in range(1, 10)] + [(-yh, cz + 0.12)], -0.11, 0.11, 'press_iron')   # the arched crown
  lathe([(0.05, cz + 0.275), (0.035, cz + 0.33), (0.05, cz + 0.37), (0.012, cz + 0.42)], 'press_iron', 16, (0.0, 0.0))   # finial on the crown
  # ribs: two iron rails from behind the press out to the front stay; the stay's leg
  xr0, xr1 = -0.45, xo + bl / 2 + 0.25
  for sy in (-1, 1): panel(V3(((xr0 + xr1) / 2, sy * 0.16, zb - 0.083)), (xr1 - xr0, 0.04, 0.06), 'press_steel', bevel=0.1)
  for xs_ in (xr1 - 0.06, xr0 + 0.04):   # front and back stays under the ribs: a cross rail on two legs
    panel(V3((xs_, 0, zb - 0.116 - 0.025)), (0.08, 0.5, 0.05), 'press_iron', bevel=0.1)
    for sy in (-1, 1): panel(V3((xs_, sy * 0.21, (zb - 0.166 - 0.003) / 2)), (0.06, 0.06, zb - 0.166 - 0.003), 'press_iron', bevel=0.1)
  # spindle under the head, crank arm, toggle, piston and platen (platen hangs at rest trv + 2 mm above the closed tympan)
  z_type = zb + 0.002 + F['type_h']; zt0 = z_type + 0.012; z_tym = zt0 + 0.01; zpl = z_tym + trv + 0.002   # tympan frame mid, top; platen face at rest
  zpin = zpl + 0.04 + F['piston_h']; zcr = zpin + vz(phi0)
  bar(V3((0, 0, zcr - 0.03)), V3((0, 0, cz - 0.003)), 0.035, 'press_steel', sides=16)   # spindle
  pc = V3((r_c * math.cos(phi0), r_c * math.sin(phi0), zcr)); bar(V3((0, 0, zcr)), pc, 0.02, 'press_steel', sides=10)   # crank arm
  bar(pc + V3((0, 0, -0.02)), pc + V3((0, 0, 0.02)), 0.022, 'press_steel', sides=12)   # its pin boss
  pp = V3((a_c, 0, zpin)); bar(pc + (pp - pc).normalized() * 0.025, pp - (pp - pc).normalized() * 0.022, 0.018, 'press_steel', sides=10)   # the toggle
  bar(pp + V3((0, -0.03, 0)), pp + V3((0, 0.03, 0)), 0.02, 'press_steel', sides=12)   # platen pin
  panel(V3((a_c * 0.5, 0, zpl + 0.041 + (F['piston_h'] - 0.046) / 2)), (0.16, 0.12, F['piston_h'] - 0.046), 'press_iron', bevel=0.12)   # piston (2 mm under the pin)
  panel(V3((0, 0, zpl + 0.02)), (F['platen_l'], F['platen_w'], 0.04 - 0.002), 'press_steel', bevel=0.1)
  # the bar: from the spindle out between the cheeks, a turned wooden grip on its end
  ab = math.radians(F['bar_rest_deg']); zbar = zcr + 0.06; Lb = F['bar_l']; ub = V3((math.cos(ab), math.sin(ab), 0))
  bar(V3((0, 0, zbar)), ub * (Lb - 0.16) + V3((0, 0, zbar)), 0.022, 'press_iron', sides=10)
  bar(ub * (Lb - 0.16) + V3((0, 0, zbar)), ub * Lb + V3((0, 0, zbar)), 0.028, 'oak', sides=12)
  # bed carriage, run out: plate, the forme (chase and type) on it, tympan hinged at its outer end, raised
  xb = xo; zbt = zb; panel(V3((xb, 0, zbt - 0.025)), (bl, bw_, 0.05 - 0.003), 'press_iron', bevel=0.1)
  panel(V3((xb - 0.02, 0, zbt + 0.002 + F['type_h'] / 2)), (0.46, 0.36, F['type_h']), 'type_metal', bevel=0.02)
  xh = xb + bl / 2 + 0.03; zh = zbt + 0.03; tym = math.radians(F['tympan_open_deg'])
  Mt = Matrix.Translation(V3((xh, 0, zh))) @ Matrix.Rotation(tym, 4, 'Y') @ Matrix.Translation(V3((-xh, 0, -zh)))
  before = set(bpy.data.objects)
  for sy in (-1, 1): panel(V3((xh - 0.29, sy * 0.21, zt0)), (0.56, 0.03, 0.02), 'press_iron', bevel=0.15)   # frame sides
  for xx in (xh - 0.57, xh - 0.015): panel(V3((xx, 0, zt0)), (0.03, 0.39, 0.02), 'press_iron', bevel=0.15)
  panel(V3((xh - 0.29, 0, zt0 - 0.0025)), (0.51, 0.39, 0.002), 'parchment', bevel=0.3)   # parchment + a sheet
  for sy in (-1, 1): bar(V3((xh - 0.015, sy * 0.12, zt0)), V3((xh + 0.012, sy * 0.12, zh)), 0.01, 'press_iron', sides=8)   # hinge straps
  for o in [o for o in bpy.data.objects if o not in before]: o.matrix_world = Mt @ o.matrix_world
  # rounce: a crank on the front stay winding the girths on its drum under the ribs
  zr_ = zb - 0.2; xrn = xr1 - 0.2
  bar(V3((xrn, -0.24, zr_)), V3((xrn, 0.3, zr_)), 0.02, 'press_steel', sides=10)
  for sy in (-1, 1):   # its bearings: two iron hangers bolted under the ribs, bored for the shaft
    zh0, zh1 = zr_ - 0.06, zb - 0.113 - 0.003
    bore(panel(V3((xrn, sy * 0.16, (zh0 + zh1) / 2)), (0.08, 0.025, zh1 - zh0), 'press_iron', bevel=0.1), (xrn, sy * 0.16 - 0.05, zr_), (xrn, sy * 0.16 + 0.05, zr_), 0.024)
  disc(V3((xrn, 0.0, zr_)), F['drum_r'], 0.14, 'oak', axis='y')
  bar(V3((xrn, 0.3, zr_)), V3((xrn + 0.18, 0.3, zr_)), 0.016, 'press_iron', sides=8)
  bar(V3((xrn + 0.18, 0.3, zr_)), V3((xrn + 0.18, 0.42, zr_)), 0.02, 'oak', sides=10)
  # an ink table beside: slab, a brayer resting on it; a stack of damp paper on a board
  for sx in (-1, 1):
    for sy in (-1, 1): panel(V3((0.95 + sx * 0.22, -1.0 + sy * 0.18, 0.4)), (0.05, 0.05, 0.8 - 0.003), 'oak', bevel=0.1)
  panel(V3((0.95, -1.0, 0.82)), (0.56, 0.48, 0.04), 'oak', bevel=0.1)
  panel(V3((0.95, -1.0, 0.843 + 0.015)), (0.4, 0.3, 0.03), 'ink_slab', bevel=0.05)
  bar(V3((0.95, -1.12, 0.873 + 0.035 + 0.003)), V3((0.95, -0.92, 0.873 + 0.035 + 0.003)), 0.035, 'type_metal', sides=16)
  bar(V3((0.95, -0.885, 0.911)), V3((0.95, -0.7, 0.93)), 0.012, 'oak', sides=8)
  # movers: bar drives the spindle (crank arm, pin boss) round; the platen and piston slide, toggle between them;
  # the rounce winds the bed (bed carries forme and tympan; the tympan turns on its hinges)
  mover('bar', 'rotate', (0, 0, 1), V3((0, 0, zcr)), [cyl_r(V3((0, 0, zcr - 0.035)), V3((0, 0, cz - 0.005)), 0.04), cyl_r(V3((0, 0, zcr - 0.03)), pc + V3((0, 0, -0.03)), 0.03),
        cyl_r(pc + V3((0, 0, -0.025)), pc + V3((0, 0, 0.025)), 0.026), cyl_r(V3((0, 0, zbar)), ub * (Lb + 0.01) + V3((0, 0, zbar)), 0.035)], 'pull', reach_from='pull',
        journal_r=0.035, range_deg=[-F['pull_deg'] - 2, 0])
  mover('platen', 'slide', (0, 0, -1), V3((a_c, 0, zpin)), [box_r((-F['platen_l'] / 2 - 0.01, -F['platen_w'] / 2 - 0.01, zpl - 0.002), (F['platen_l'] / 2 + 0.01, F['platen_w'] / 2 + 0.01, zpl + 0.039)),
        box_r((a_c * 0.5 - 0.085, -0.065, zpl + 0.039), (a_c * 0.5 + 0.085, 0.065, zpin + 0.024))], 'pull', reach_from='pull', path=[[0, 0, -trv]], travel_m=trv,
        flex=[cyl_r(pc, pp, 0.03)], couple={'to': 'bar', 'kind': 'slider_crank', 'pin_at': pc})
  link('toggle', [cyl_r(pc + (pp - pc).normalized() * 0.02, pp - (pp - pc).normalized() * 0.018, 0.021)], ('bar', pc), ('platen', pp), 'rigid')
  mover('rounce', 'rotate', (0, 1, 0), V3((xrn, 0, zr_)), [cyl_r(V3((xrn, -0.25, zr_)), V3((xrn, 0.31, zr_)), 0.022), cyl_r(V3((xrn, -0.075, zr_)), V3((xrn, 0.075, zr_)), F['drum_r'] + 0.005), cyl_r(V3((xrn - 0.01, 0.3, zr_)), V3((xrn + 0.19, 0.3, zr_)), 0.026),
        cyl_r(V3((xrn + 0.18, 0.29, zr_)), V3((xrn + 0.18, 0.43, zr_)), 0.025)], 'run', reach_from='run', journal_r=0.02,
        rope={'r': F['drum_r'], 'leave_at': V3((xrn, 0, zr_ + F['drum_r'])), 'toward_at': V3((xrn - 1.0, 0, zr_ + F['drum_r']))})
  mover('tympan', 'rotate', (0, 1, 0), V3((xh, 0, zh)), [box_r((xh - 0.05, -0.24, zh - 0.05), (xh + 0.25, 0.24, zh + 0.62))], 'load', reach_from='run',
        whole=True, journal_r=0.012, range_deg=[-F['tympan_open_deg'], 0], parent='bed')
  mover('bed', 'slide', (-1, 0, 0), V3((xb, 0, zbt)), [box_r((xb - bl / 2 - 0.005, -bw_ / 2 - 0.005, zbt - 0.051), (xb + bl / 2 + 0.005, bw_ / 2 + 0.005, zbt + 0.03))], 'run', reach_from='run',
        path=[[-xo, 0, 0]], travel_m=xo, whole=True, couple={'to': 'rounce', 'kind': 'rope', 'sign': 1})
  feat('bar', 'control', ub * Lb + V3((0, 0, zbar)), reach_from='pull', tags=['bar'], does='pull the bar: the toggle straightens and the platen presses the sheet onto the inked type')
  feat('rounce', 'control', V3((xrn + 0.18, 0.43, zr_)), reach_from='run', tags=['rounce'], does='wind the bed in under the platen, and out again')
  feat('tympan', 'control', Mt @ V3((xh - 0.45, 0.21, zt0)), reach_from='run', tags=['tympan'], does='lay a damp sheet on the tympan, close the frisket and fold it down over the forme')
  feat('ink_slab', 'control', V3((0.95, -1.0, 0.89)), reach_from='ink', tags=['ink'], does='roll the brayer in the ink and ink the type')
  USE.append(('pull', ub.x * (Lb - 0.1) + 0.35, ub.y * (Lb - 0.1) + 0.4, 0.0)); USE.append(('run', xr1 + 0.35, 0.3, 0.0)); USE.append(('ink', 0.95, -0.45, 0.0))
  print('WORKS_PRESS platen %.2f x %.2f m, travel %.0f mm, toggle %.2f m, bar %.2f m' % (F['platen_l'], F['platen_w'], trv * 1000, L_t, Lb))


# ------------------------------------------------------------------------------------------------ era III bloomery
def _board_bellows(name, xo, y0, zb, L_, W_, th_deg, to_pt):
  """one hinged board bellows lying along -y from its nozzle end y0 (bottom board on the stand at zb), built open by
  th_deg, its wooden nozzle running to to_pt; declares its mover and the folding hide link"""
  th = math.radians(th_deg); hz = zb + 0.045
  panel(V3((xo, y0 - L_ / 2, zb + 0.015)), (W_, L_, 0.03), 'oak', bevel=0.2)
  top = panel(V3((0, 0, 0)), (W_, L_, 0.03), 'oak', bevel=0.2)
  top.data.transform(Matrix.Translation(V3((0, -L_ / 2, 0.015)))); top.data.transform(Matrix.Rotation(-th, 4, 'X')); top.data.transform(Matrix.Translation(V3((xo, y0, hz))))
  hy_ = y0 - (L_ - 0.05) * math.cos(th); hz_ = hz + (L_ - 0.05) * math.sin(th) + 0.03
  tube([V3((xo, hy_, hz_)), V3((xo, hy_ - 0.02, hz_ + 0.18)), V3((xo, hy_ - 0.03, hz_ + 0.34))], 0.022, 'oak', taper=0.0, seg=8)
  bm = bmesh.new()
  for (yy, zt_) in ((y0 - 0.02, hz + 0.005), (y0 - L_ + 0.02, hz + 0.02 + (L_ - 0.04) * math.sin(th) - 0.01)):
    for xx in (-W_ / 2 + 0.02, W_ / 2 - 0.02):
      bm.verts.new((xo + xx, yy, zb + 0.032)); bm.verts.new((xo + xx * 0.97, yy, zt_))
  bmesh.ops.convex_hull(bm, input=bm.verts[:])
  me = bpy.data.meshes.new('leather'); bm.to_mesh(me); bm.free(); lo = bpy.data.objects.new('leather', me); bpy.context.collection.objects.link(lo)
  me.uv_layers.new(); log_uv(lo); finish(lo, 'hide')
  tube([V3((xo, y0 + 0.03, zb + 0.04)), V3(to_pt)], 0.022, 'oak', taper=0.2, seg=8, wide=1.0, tall=1.0)
  mover(name, 'rotate', (1, 0, 0), (xo, y0, hz), [box_r((xo - W_ / 2 - 0.03, y0 - L_ - 0.06, hz - 0.012), (xo + W_ / 2 + 0.03, y0 + 0.005, hz_ + 0.4))], 'pump', reach_from='blow',
        range_deg=[0, int(th_deg) - 1], flex=[box_r((xo - W_ / 2, y0 - L_, zb + 0.03), (xo + W_ / 2, y0, hz_)), box_r((xo - 0.06, y0 - 0.03, zb), (xo + 0.06, y0 + 0.1, hz + 0.08))],
        journal_r=0.02, board_l=L_, board_w=W_, open_deg=th_deg)
  link('leather_' + name, [box_r((xo - W_ / 2 + 0.005, y0 - L_ + 0.01, zb + 0.025), (xo + W_ / 2 - 0.005, y0 - 0.01, hz_))], (None, (xo, y0, hz)), (name, None), 'fold',
       open_deg=th_deg, hinge_axis=[1, 0, 0])
  feat(name + '_handle', 'control', V3((xo, hy_ - 0.03, hz_ + 0.3)), reach_from='blow', does='pump: lift and press the top board, in turn with the other bellows')

_mat('furnace_clay', None, 'brown_mud_02', 1.4, target=(0.25, 0.15, 0.09), contrast=0.5)
_mat('furnace_clay_burnt', None, 'brown_mud_02', 4.0, target=(0.09, 0.065, 0.05), contrast=0.8)
_mat('smelt_charcoal', None, 'rock_boulder_dry', 3.0, target=(0.035, 0.033, 0.032), contrast=0.7, rough=0.85)
_mat('tap_slag', None, 'rock_boulder_dry', 5.0, target=(0.03, 0.028, 0.03), contrast=0.6, rough=0.35)
_mat('roasted_ore', None, 'rock_boulder_dry', 6.0, target=(0.19, 0.075, 0.045), contrast=0.7)
_mat('iron_bloom', None, 'rock_face_03', 7.0, target=(0.06, 0.052, 0.048), contrast=0.8, rough=0.6)

def _ground(o, z0=0.0):
  """flatten whatever a jittered part pushed below z0 onto z0 (a log bedded where it lies; craft.bar jitters by 0.3 r)"""
  bpy.context.view_layer.update(); Mw = o.matrix_world; Mi = Mw.inverted()
  for v in o.data.vertices:
    w = Mw @ v.co
    if w.z < z0: v.co = Mi @ V3((w.x, w.y, z0))
  return o

def bloomery():
  """a clay shaft furnace for smelting iron (original layout): a tapering clay shaft on the ground, its hearth floor a
  little above the ground; a clay tuyere through the wall low on the -y side carries the blast from two hinged board
  bellows worked in turn; a tapping arch on the +x side lets the slag run out into a cake; ore and charcoal heaps
  beside, and the last bloom cooling on a stump. Shown mid-smelt: the shaft full of charge"""
  H, Rb, Rt, ri, zf = F['shaft_h'], F['base_r'], F['top_r'], F['inner_r'], F['floor_z']
  ph = V3((rnd.uniform(0, 9), rnd.uniform(0, 9), 0)); nz = 14
  prof = [(Rb + (Rt - Rb) * (k / nz) ** 0.9, H * k / nz) for k in range(nz + 1)]
  fu = lathe(prof, 'furnace_clay', seg=40)
  for v in fu.data.vertices:   # hand-built: the wall wanders a little
    if 0.01 < v.co.z < H - 0.01:
      rr = math.hypot(v.co.x, v.co.y); k = 1 + 0.035 * mathutils.noise.noise(v.co * 4.0 + ph); v.co.x *= k; v.co.y *= k
  bore(fu, (0, 0, zf), (0, 0, H + 0.2), ri)
  wa, ta = F['tap_w'], F['tap_h']   # tapping arch: square-sided, round head
  cu = prism([(ri - 0.03, -wa / 2), (Rb + 0.08, -wa / 2), (Rb + 0.08, wa / 2), (ri - 0.03, wa / 2)], zf + 0.003, zf + ta - wa / 2); _cut_uv(fu, cu)
  bore(fu, (ri - 0.03, 0, zf + ta - wa / 2), (Rb + 0.08, 0, zf + ta - wa / 2), wa / 2)
  ad = math.radians(F['tuyere_deg']); tz = zf + F['tuyere_z']; du = V3((0, -math.cos(ad), math.sin(ad)))
  tip = V3((0, -ri - 0.002, tz)); out = tip + du * F['tuyere_l']
  bore(fu, tip - du * 0.05, tip + du * 0.4, F['tuyere_r'] + 0.004)
  tube([out, (out + tip) / 2, tip], F['tuyere_r'], 'furnace_clay_burnt', taper=0.0, seg=12, wide=1.0, tall=1.0)
  lathe([(ri - 0.012, zf + 0.004), (ri - 0.012, H - 0.16)], 'smelt_charcoal', seg=24)   # the charge
  # bellows pair on a log stand, nozzles meeting in the tuyere's mouth
  L_, W_, zb, th_ = F['bellows_l'], F['bellows_w'], F['bellows_z'], F['open_deg']; y0 = out.y - 0.32
  for yy in (y0 - 0.15, y0 - L_ + 0.1): _ground(bar(V3((-W_ - 0.12, yy, zb / 2)), V3((W_ + 0.12, yy, zb / 2)), zb / 2, 'oak_log', sides=9))
  for nm, sx in (('bellows_l', -1), ('bellows_r', 1)):
    _board_bellows(nm, sx * (W_ / 2 + 0.04), y0, zb, L_, W_, th_, out + V3((sx * 0.019, 0, 0)) - du * 0.006)
  # slag run out of the arch into a cake; heaps of roasted ore and charcoal; the bloom on a stump
  heap(V3((Rb + 0.3, 0.0, 0.0)), 0.27, 0.05, 'tap_slag')
  heap(V3((0.25, 0.95, 0.0)), 0.3, 0.2, 'roasted_ore')
  heap(V3((-0.75, 0.85, 0.0)), 0.36, 0.28, 'smelt_charcoal')
  sx_, sy_ = 0.85, -0.6; _ground(bar(V3((sx_, sy_, 0.0)), V3((sx_, sy_, 0.42)), 0.19, 'oak_log', sides=12))
  stone((sx_, sy_, 0.423), (0.17, 0.15, 0.1), yaw=0.4, mat='iron_bloom', round_=0.3)
  feat('tuyere', 'control', out - du * 0.02, does='the blast enters the hearth here')
  feat('tap_arch', 'openable', V3((Rb + 0.02, 0, zf + 0.1)), reach_from='tap', tags=['tap'], does='break the clay plug and let the slag run')
  feat('charge', 'holder', V3((0, 0, H - 0.02)), r=ri * 0.7, depth=0.14, reach_from='charge', tags=['charge'], does='tip in charcoal and ore, layer by layer')
  USE.append(('blow', 0.0, y0 - L_ - 0.3, 0.0)); USE.append(('tap', Rb + 0.65, 0.35, 0.0)); USE.append(('charge', -0.55, -0.1, 0.0))
  print('WORKS_BLOOMERY shaft %.2f m, bore %.2f m, tuyere %.2f m up at %d deg, bellows %.2f x %.2f' % (H, 2 * ri, F['tuyere_z'], F['tuyere_deg'], L_, W_))


# ------------------------------------------------------------------------------------------------ era II palisade + gate
def palisade():
  """a defended settlement's palisade (original layout): pointed pine logs set side by side in a trench (planted, shown
  from the ground up), two ribband rails pegged along the inside; a gateway between two stout oak posts under a lintel,
  closed by two leaves of poles on ledges, each leaf turning on a heel stile whose top pin runs in a hole in the lintel;
  a drawbar slid out of the wall along cradles across the leaves; a plank fighting walkway on trestles inside each run,
  reached by a lashed ladder. Shown with the leaves shut and the bar drawn back (ready to bar)"""
  H, r, gp, n = F['height_m'], F['log_r'], F['gap_m'], F['logs_per_run']; Rp, Wg = F['post_r'], F['gate_w']; p = 2 * r + gp
  Lr = n * p - gp; xpl = Lr + gp + Rp; xpr = xpl + 2 * Rp + Wg; xr0 = xpr + Rp + gp; Hp = H + 0.1
  for x0 in (0.0, xr0):   # the two runs of logs, each pointed
    for i in range(n):
      rr = r * rnd.uniform(0.92, 1.0); hh = H - rnd.uniform(0.0, 0.12); cx = x0 + r + i * p
      lathe([(rr, 0.0), (rr * 0.97, hh - 0.26), (0.025, hh)], 'pine_log', seg=12, c=(cx, rnd.uniform(-0.006, 0.006)))
    for zr in (0.55, 1.6):   # ribbands
      tube([V3((x0 + 0.05, r + 0.075, zr)), V3((x0 + Lr / 2, r + 0.075, zr)), V3((x0 + Lr - 0.05, r + 0.075, zr))], 0.07, 'pine_log', taper=0.0, seg=10, wide=1.0, tall=1.0)
  for xp in (xpl, xpr): lathe([(Rp, 0.0), (Rp * 0.96, Hp)], 'oak_log', seg=16, c=(xp, 0.0))
  li = panel(V3(((xpl + xpr) / 2, 0, Hp + 0.003 + 0.1)), (xpr - xpl + 2 * Rp, 0.26, 0.2), 'oak', bevel=0.08)
  # leaves: heel stile (its pin up into the lintel), poles, three ledges inside
  wl = (Wg - 2 * 0.012 - 0.02) / 2; rs = 0.08; leaves = []
  for side in (-1, 1):
    xh = xpl + Rp + 0.012 + rs if side < 0 else xpr - Rp - 0.012 - rs; sx = -side   # sx: the way the leaf runs from its heel
    lathe([(rs, 0.03), (rs, H - 0.05), (0.035, H - 0.05), (0.035, Hp + 0.15)], 'oak_log', seg=14, c=(xh, 0.0))
    bore(li, (xh, 0, Hp - 0.1), (xh, 0, Hp + 0.4), 0.041)
    panel(V3((xh, 0, 0.0125)), (0.16, 0.16, 0.025), 'field_a', bevel=0.2)   # pivot stone under the heel
    x_end = xh - sx * rs + sx * wl; k = 0; xq = xh + sx * (rs + 0.003 + 0.06)
    while sx * (x_end - xq) >= 0.06:
      lathe([(0.06, 0.05), (0.058, H - 0.2 - rnd.uniform(0, 0.05))], 'pine_log', seg=10, c=(xq, 0.0)); xq += sx * 0.123; k += 1
    for zl in (0.45, 1.3, H - 0.65):
      xs0 = xh + sx * 0.115; panel(V3(((xs0 + x_end) / 2 - sx * 0.003, 0.103, zl)), (abs(x_end - xs0) - 0.006, 0.04, 0.15), 'pine', bevel=0.1)   # ledges start clear of the post's arc
    leaves.append((side, xh, x_end))
  # drawbar: drawn back along the left run on two cradles; a third cradle on the right post takes its end when barred
  zbar, ybar, bh, bb = F['bar_z'], 0.26, F['bar_h'], F['bar_b']; D = xpr - xpl; bl_ = D + 1.07
  xb1 = xpl + 0.12; xb0 = xb1 - bl_   # drawn: right end just short of the left post's leaf side
  panel(V3(((xb0 + xb1) / 2, ybar, zbar)), (bl_, bb, bh), 'oak', bevel=0.1)
  yo_ = ybar + bb / 2   # cradles (shelf + a keeper on the inside edge that takes the bar's inward push)
  for xc, y_in in ((xpl - 0.3 - D, r + 0.004), (xpl - 0.8, r + 0.004), (xpr, Rp + 0.004)):
    panel(V3((xc, (y_in + yo_ + 0.003) / 2, zbar - bh / 2 - 0.003 - 0.045)), (0.12, yo_ + 0.003 - y_in, 0.09), 'oak', bevel=0.1)
    zk0, zk1 = zbar - bh / 2 - 0.093, zbar + bh / 2 - 0.02
    panel(V3((xc, yo_ + 0.006 + 0.022, (zk0 + zk1) / 2)), (0.12, 0.044, zk1 - zk0), 'oak', bevel=0.1)
  # fighting walkway inside each run: trestles, cap beams, three planks; a lashed ladder up to the left one
  wz = F['walk_z']; y0w, y1w = 0.4, 1.06
  for x0 in (0.0, xr0):
    for xt in (x0 + 0.35, x0 + Lr / 2, x0 + Lr - 0.35):
      for yt in (y0w + 0.05, y1w - 0.05): lathe([(0.055, 0.0), (0.05, wz - 0.083)], 'pine_log', seg=10, c=(xt, yt))
      panel(V3((xt, (y0w + y1w) / 2, wz - 0.0425)), (0.12, y1w - y0w + 0.04, 0.075), 'oak', bevel=0.1)
    for q in range(3):
      pw = (y1w - y0w - 0.006) / 3; panel(V3((x0 + Lr / 2, y0w + pw / 2 + q * (pw + 0.003), wz + 0.018)), (Lr - 0.1, pw, 0.04), 'pine', bevel=0.1)
  xl0, xl1, yb_ = 0.85, 1.25, y1w + 0.4
  zt_ = wz + 0.01; ytop = y1w + 0.05
  for xl in (xl0, xl1): _ground(bar(V3((xl, yb_, 0.0)), V3((xl, ytop, zt_)), 0.035, 'pine_log', sides=8))
  for k in range(1, 5):
    t = k / 5.0; bar(V3((xl0 + 0.04, yb_ + (ytop - yb_) * t, zt_ * t)), V3((xl1 - 0.04, yb_ + (ytop - yb_) * t, zt_ * t)), 0.018, 'oak', sides=7)
  # movers
  for side, xh, x_end in leaves:
    lo_, hi_ = min(xh - rs - 0.005, x_end), max(xh + rs + 0.005, x_end)
    mover('gate_' + ('l' if side < 0 else 'r'), 'rotate', (0, 0, 1), (xh, 0, 0), [box_r((lo_ - 0.004, -0.09, 0.028), (hi_ + 0.004, 0.128, H - 0.04)), cyl_r(V3((xh, 0, H - 0.06)), V3((xh, 0, Hp + 0.16)), 0.039)],
          'open', reach_from='gate_in', range_deg=[0, 92] if side < 0 else [-92, 0], journal_r=0.035, whole=True)
    feat('gate_' + ('l' if side < 0 else 'r'), 'openable', V3(((xh + x_end) / 2, 0.11, 1.2)), hinge=[0, 0, 1], reach_from='gate_in', tags=['gate'], does='swings in on its heel stile to let carts through')
  mover('drawbar', 'slide', (1, 0, 0), V3((xb1, ybar, zbar)), [box_r((xb0 - 0.01, ybar - bb / 2 - 0.006, zbar - bh / 2 - 0.002), (xb1 + 0.01, ybar + bb / 2 + 0.004, zbar + bh / 2 + 0.01))], 'bar',
        reach_from='bar_in', path=[[D, 0, 0]], travel_m=D, whole=True)
  feat('drawbar', 'control', V3((xb1 - 0.05, ybar, zbar + bh / 2)), reach_from='bar_in', tags=['bar'], does='slide the bar out of the wall across both leaves (and back to open)')
  feat('walkway', 'control', V3(((xl0 + xl1) / 2, y1w - 0.06, wz + 0.01)), reach_from='climb', tags=['walkway'], does='stand on the walkway to look and shoot over the points')
  xm = (xpl + xpr) / 2
  USE.append(('gate_in', xm, 0.6, 0.0)); USE.append(('bar_in', xpl + 0.07, 0.75, 0.0)); USE.append(('gate', xm, -1.2, 0.0)); USE.append(('walk', xm, 0.0, 0.0)); USE.append(('climb', (xl0 + xl1) / 2, yb_ + 0.3, 0.0))
  print('WORKS_PALISADE runs %d logs x2, wall %.2f m, gate %.2f m, bar %.2f m, walkway %.2f m' % (n, H, Wg, bl_, wz))


# ------------------------------------------------------------------------------------------------ era V dynamo
_mat('dyn_iron', None, 'green_metal_rust', 2.5, metal=0.0, target=(0.03, 0.045, 0.035), contrast=0.5, rough=0.4)   # cast frame, painted dark green
_mat('dyn_bed', None, 'green_metal_rust', 2.5, metal=0.0, target=(0.03, 0.045, 0.035), contrast=0.5, rough=0.4)
_mat('dyn_steel', None, 'green_metal_rust', 3.0, metal=1.0, target=(0.3, 0.3, 0.29), contrast=0.4, rough=0.35)
_mat('dyn_lam', None, 'green_metal_rust', 6.0, metal=1.0, target=(0.12, 0.12, 0.12), contrast=0.5, rough=0.5)   # laminated armature core
_mat('dyn_copper', None, 'green_metal_rust', 6.0, metal=1.0, target=(0.45, 0.22, 0.12), contrast=0.35, rough=0.35)
_mat('dyn_coil', None, 'hessian_230', 10.0, target=(0.16, 0.1, 0.05), contrast=0.5, rough=0.6)   # field coils: cotton tape over the copper, varnished
_mat('dyn_brass', None, 'green_metal_rust', 3.0, metal=1.0, target=(0.35, 0.26, 0.12), contrast=0.4, rough=0.35)
_mat('dyn_carbon', None, 'rock_boulder_dry', 8.0, target=(0.03, 0.03, 0.03), contrast=0.4, rough=0.6)
_mat('slate', None, 'rock_face_03', 4.0, target=(0.05, 0.055, 0.06), contrast=0.4, rough=0.5)

def dynamo():
  """a belt-driven direct-current dynamo (original design) on a cast bedplate: a round iron yoke with two field poles
  cast into it, a wound field coil on each, a drum armature on a steel shaft between them in two pedestal bearings,
  the copper commutator with a carbon brush either side on insulated spindles, a flat-belt pulley on the other end,
  and a slate terminal board. The armature, commutator and pulley turn together"""
  zc, ra, la = F['axis_z'], F['arm_r'], F['arm_l']; Ro, Ri, Ly = F['yoke_ro'], F['yoke_ri'], F['yoke_l']; g = F['gap_m']; rs = F['shaft_r']
  panel(V3((0, 0.02, 0.04)), (0.8, 1.34, 0.08), 'dyn_bed', bevel=0.06)   # bedplate (a cored box casting: RHO is a hollow casting's)
  yk = annulus(V3((0, 0, zc)), Ri, Ro, Ly, 'dyn_iron', seg=64)
  rp = ra + g   # pole face
  for sz in (-1, 1):
    z0, z1 = (zc + rp, zc + Ri + 0.025) if sz > 0 else (zc - Ri - 0.025, zc - rp)
    _cut_uv(yk, prism([(-0.08, -Ly / 2 + 0.02), (0.08, -Ly / 2 + 0.02), (0.08, Ly / 2 - 0.02), (-0.08, Ly / 2 - 0.02)], z0, z1), op='UNION')
    cz0, cz1 = (zc + rp + 0.025, zc + rp + 0.11) if sz > 0 else (zc - rp - 0.11, zc - rp - 0.025)
    co = panel(V3((0, 0, (cz0 + cz1) / 2)), (0.25, Ly - 0.04 + 0.09, cz1 - cz0), 'dyn_coil', bevel=0.15)
    _cut_uv(co, prism([(-0.083, -Ly / 2 + 0.017), (0.083, -Ly / 2 + 0.017), (0.083, Ly / 2 - 0.017), (-0.083, Ly / 2 - 0.017)], cz0 - 0.01, cz1 + 0.01))
  for yf in (-0.11, 0.11): panel(V3((0, yf, (0.083 + zc - Ro - 0.003) / 2)), (0.4, 0.09, zc - Ro - 0.003 - 0.083), 'dyn_iron', bevel=0.1)   # feet
  # pedestals (bored for the shaft), wide at the top for the brush spindles on the commutator side
  yb0, yb1 = F['ped_y']
  for yb, w_ in ((yb0, 0.3), (yb1, 0.18)):
    bore(panel(V3((0, yb, (0.083 + zc + 0.075) / 2)), (w_, 0.1, zc + 0.075 - 0.083), 'dyn_iron', bevel=0.08), (0, yb - 0.1, zc), (0, yb + 0.1, zc), rs + 0.003)
  # the turning parts: shaft, armature core with end windings, commutator, pulley
  y_s0, y_s1 = yb0 - 0.09, F['pulley_y'] + F['pulley_t'] / 2 + 0.015
  bar(V3((0, y_s0, zc)), V3((0, y_s1, zc)), rs, 'dyn_steel', sides=16)
  disc(V3((0, 0, zc)), ra, la, 'dyn_lam', seg=48, axis='y', hole=rs + 0.0015)
  for sy in (-1, 1): annulus(V3((0, sy * (la / 2 + 0.025), zc)), rs + 0.025, ra - 0.012, 0.04, 'dyn_copper', seg=40)
  yc = F['comm_y']; rc_ = F['comm_r']; disc(V3((0, yc, zc)), rc_, 0.08, 'dyn_copper', seg=40, axis='y', hole=rs + 0.0015)
  disc(V3((0, F['pulley_y'], zc)), F['pulley_r'], F['pulley_t'], 'dyn_iron', seg=48, axis='y', hole=rs + 0.0015)
  # brushes: a carbon block either side of the commutator, each on an insulated spindle from the pedestal
  for sx in (-1, 1):
    panel(V3((sx * (rc_ + 0.003 + 0.015), yc, zc)), (0.03, 0.04, 0.03), 'dyn_carbon', bevel=0.1)
    xsp = sx * (rc_ + 0.033 + 0.003 + 0.012)
    bar(V3((xsp, yc - 0.03, zc)), V3((xsp, yb0 + 0.05 + 0.003, zc)), 0.012, 'dyn_brass', sides=10)
  # terminal board on an iron standard
  panel(V3((0.33, -0.2, (0.083 + 0.4) / 2)), (0.06, 0.06, 0.4 - 0.083), 'dyn_iron', bevel=0.1)
  panel(V3((0.33, -0.2, 0.403 + 0.08)), (0.03, 0.24, 0.16), 'slate', bevel=0.1)
  for yt in (-0.27, -0.13): bar(V3((0.348, yt, 0.49)), V3((0.39, yt, 0.49)), 0.012, 'dyn_brass', sides=10)
  mover('armature', 'rotate', (0, 1, 0), V3((0, 0, zc)), [cyl_r(V3((0, -la / 2 - 0.05, zc)), V3((0, la / 2 + 0.05, zc)), ra + 0.003), cyl_r(V3((0, y_s0 - 0.01, zc)), V3((0, y_s1 + 0.01, zc)), rs + 0.002),
        cyl_r(V3((0, yc - 0.045, zc)), V3((0, yc + 0.045, zc)), rc_ + 0.002), cyl_r(V3((0, F['pulley_y'] - F['pulley_t'] / 2 - 0.005, zc)), V3((0, F['pulley_y'] + F['pulley_t'] / 2 + 0.005, zc)), F['pulley_r'] + 0.004)],
        'drive', reach_from='tend', journal_r=rs, range_deg=[0, 360], whole=True)
  feat('terminals', 'control', V3((0.39, -0.2, 0.49)), reach_from='tend', tags=['terminals'], does='the mains leave here: positive and negative')
  feat('brushes', 'control', V3((rc_ + 0.02, yc, zc)), reach_from='tend', tags=['brushes'], does='set the brushes on the commutator; trim and change worn carbons')
  feat('pulley', 'control', V3((0, F['pulley_y'], zc + F['pulley_r'])), reach_from='tend', tags=['pulley'], does='the belt from the engine drives it here')
  feat('oil_cup', 'control', V3((0, yb1, zc + 0.075)), reach_from='tend', tags=['oil'], does='oil the shaft bearings')
  USE.append(('tend', 0.6, 0.2, 0.0))
  print('WORKS_DYNAMO armature %.2f x %.2f m, gap %.0f mm, pulley %.2f m, axis %.2f m' % (2 * ra, la, g * 1000, 2 * F['pulley_r'], zc))


# ------------------------------------------------------------------------------------------------ era I stepping stones
def stepping_stones():
  """a ford of stepping stones across a shallow stream (original layout): grassed banks sloping into the water, a
  cobbled bed, and a line of big flat-topped field stones set on the bed a stride apart, their tops dry above the water"""
  L = F['stream_w'] / 2; Lb = F['bank_l']; zb = F['bank_z']; zw = F['water_z']; zbed = F['bed_z']; Wy = F['length_m'] / 2
  slope = lambda z: L - zb + z   # the bank face's x at height z (45 deg)
  for sx in (-1, 1):
    pts = [(L + Lb, 0.0), (L - zb, 0.0), (L, zb), (L + Lb, zb)]
    prism_xz([(sx * x, z) for x, z in (pts if sx > 0 else pts[::-1])], -Wy, Wy, 'bank_grass')
  prism_xz([(-slope(0.003) + 0.004, 0.003), (slope(0.003) - 0.004, 0.003), (slope(zbed) - 0.004, zbed), (-slope(zbed) + 0.004, zbed)], -Wy + 0.003, Wy - 0.003, 'river_bed')
  wt = prism_xz([(-slope(zw - 0.012) + 0.004, zw - 0.012), (slope(zw - 0.012) - 0.004, zw - 0.012), (slope(zw) - 0.004, zw), (-slope(zw) + 0.004, zw)], -Wy + 0.006, Wy - 0.006, 'river_water')
  xs = F['stone_x']; sw, sl = F['stone_w'], F['stone_l']
  for k, x in enumerate(xs):
    h = zw + F['top_above'] + rnd.uniform(-0.015, 0.015) - zbed - 0.003
    st = stone((x, rnd.uniform(-0.03, 0.03), zbed + 0.003), (sw * rnd.uniform(0.95, 1.05), sl * rnd.uniform(0.95, 1.05), h), yaw=rnd.uniform(-0.25, 0.25), mat=rnd.choice(FIELD[:2] + FIELD[3:]), round_=0.1)
    cu = st.copy(); cu.data = st.data.copy(); bpy.context.collection.objects.link(cu)   # its hole in the water sheet, a little wider than the stone
    bpy.context.view_layer.update(); c_ = sum((cu.matrix_world @ v.co for v in cu.data.vertices), V3()) / len(cu.data.vertices)
    cu.matrix_world = Matrix.Translation(c_) @ Matrix.Scale(1.04, 4) @ Matrix.Translation(-c_) @ cu.matrix_world; _cut_uv(wt, cu)
  feat('ford', 'control', V3((xs[0], 0, zw + F['top_above'])), reach_from='step', tags=['crossing'], does='step from stone to stone across the stream')
  USE.append(('step', -L - 0.15, 0.0, zb)); USE.append(('step_far', L + 0.15, 0.0, zb))
  print('WORKS_STONES %d stones, stream %.1f m, water %.2f m deep' % (len(xs), 2 * L, zw - zbed))


# ------------------------------------------------------------------------------------------------ era III aqueduct
_mat('aq_water', None, 'brown_mud_02', 3.0, target=(0.03, 0.04, 0.035), rough=0.05, smooth=True)

def aqueduct():
  """one section of a masonry aqueduct bridge (original layout): a row of round arches on square piers, ashlar
  spandrels and abutment ends in one solid with each ring left open, the rings of wedge voussoirs, and on top an
  open channel between two parapet walls carrying a stream of water"""
  S, n_a, t_p = F['span_m'], F['arches'], F['pier_t']; R = S / 2; d = F['ring_d']; zs = F['spring_z']; bw = F['barrel_w']; zt = F['top_z']
  X = n_a * S + (n_a + 1) * t_p; x0 = -X / 2; cs = [x0 + t_p + R + k * (S + t_p) for k in range(n_a)]
  poly = [(x0, 0.0)]
  for c in cs:
    poly += [(c - R, 0.0), (c - R, zs - 0.003), (c - R - d - 0.003, zs - 0.003)]
    poly += [(c + (R + d + 0.003) * math.cos(math.pi - math.pi * k / 40), zs + (R + d + 0.003) * math.sin(math.pi - math.pi * k / 40)) for k in range(41)]
    poly += [(c + R, zs - 0.003), (c + R, 0.0)]
  poly += [(-x0, 0.0), (-x0, zt), (x0, zt)]
  prism_xz(poly, -bw / 2, bw / 2, 'bridge_ashlar', uv=brick_uv)
  nv = F['voussoirs']; dl = 0.003 / R
  for c in cs:
    for k in range(nv):
      a0 = math.pi * k / nv + (dl if k else 0.0); a1 = math.pi * (k + 1) / nv - (dl if k < nv - 1 else 0.0)
      ins = [(c + R * math.cos(a), zs + R * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]
      out = [(c + (R + d) * math.cos(a), zs + (R + d) * math.sin(a)) for a in (a1, (a0 + a1) / 2, a0)]
      prism_xz(ins + out, -bw / 2 + 0.004, bw / 2 - 0.004, 'voussoir')
  cw, wh, wd = F['channel_w'], F['wall_h'], F['water_d']
  for sy in (-1, 1):
    y0_, y1_ = sorted((sy * cw / 2, sy * (bw / 2 - 0.004)))
    prism_xz([(x0 + 0.004, zt + 0.003), (-x0 - 0.004, zt + 0.003), (-x0 - 0.004, zt + wh), (x0 + 0.004, zt + wh)], y0_, y1_, 'bridge_ashlar', uv=brick_uv)
  prism_xz([(x0 + 0.008, zt + 0.006), (-x0 - 0.008, zt + 0.006), (-x0 - 0.008, zt + wd), (x0 + 0.008, zt + wd)], -cw / 2 + 0.003, cw / 2 - 0.003, 'aq_water')
  feat('channel', 'control', V3((0, 0, zt + wd)), reach_from='climb_top', tags=['water'], does='the water runs here, a little downhill all the way to the town')
  USE.append(('climb_top', 0.0, cw / 2 + 0.2, zt + wh)); USE.append(('walk', cs[n_a // 2], 0.0, 0.0))
  print('WORKS_AQUEDUCT %d arches of %.1f m on %.1f m piers, channel %.2f x %.2f m, top %.1f m' % (n_a, S, t_p, cw, wh, zt + wh))


# ------------------------------------------------------------------------------------------------ era II animal mill (hourglass type)
_mat('lava_stone', None, 'rock_face_03', 1.6, target=(0.075, 0.072, 0.075), contrast=0.75, rough=0.8)   # vesicular grey lava, the stone such mills were cut from
_mat('grain', None, 'brown_mud_02', 10.0, target=(0.33, 0.25, 0.13), contrast=0.5)
_mat('meal', None, 'brown_mud_02', 14.0, target=(0.34, 0.30, 0.23), contrast=0.35, rough=0.9)   # coarse wholemeal, not white flour

def ring_lathe(loop, mat, seg=48):
  """a solid of revolution from a CLOSED (r, z) loop that keeps off the axis (a hollow runner stone): no end caps"""
  bm = bmesh.new(); rows = [[bm.verts.new((math.cos(2 * math.pi * k / seg) * r_, math.sin(2 * math.pi * k / seg) * r_, z_)) for r_, z_ in loop] for k in range(seg)]
  n = len(loop)
  for k in range(seg):
    for j in range(n): bm.faces.new((rows[k][j], rows[(k + 1) % seg][j], rows[(k + 1) % seg][(j + 1) % n], rows[k][(j + 1) % n]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('ring_lathe'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('ring_lathe', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def animal_mill():
  """an animal mill of the hourglass kind (original layout): a masonry plinth with a trough round it and the fixed cone
  (meta) rising from it in one stone; the runner (catillus) is an hourglass: its lower bell grinds on the cone a few
  mm off, its upper bell is the hopper; two sweep bars socketed into the waist: a donkey harnessed at one end walks a
  circle, a person can push the other; meal falls out under the bell into the trough"""
  zp, rp, rt, zm, rm, zc = F['plinth_h'], F['plinth_r'], F['trough_r'], F['meta_top'], F['meta_r'], F['meta_base']
  gap = F['grind_gap']; ri0 = F['runner_r']; zr0 = F['runner_z']; zw, rw = F['waist_z'], F['waist_r']; zh, rh = F['hopper_z'], F['hopper_r']
  rc = lambda z: rm - (z - zc) * (rm - 0.06) / (zm - zc)   # the cone's radius at z
  lathe([(0.001, 0.0), (rp, 0.0), (rp, zp + 0.07), (rt, zp + 0.07), (rt, zp), (rm, zp), (rm, zc), (0.06, zm), (0.001, zm + 0.01)], 'lava_stone', seg=56)
  # runner: inner lower bell = cone + gap, throat over the tip, hopper up to the rim, outer down through the waist
  inner = [(rc(z) + gap, z) for z in [zr0 + (zm - zr0) * k / 6 for k in range(7)]]
  loop = inner + [(rh - 0.05, zh), (rh, zh), (rw, zw), (ri0, zr0)]
  run = ring_lathe(loop, 'lava_stone', seg=56)
  rx0, rx1 = F['socket_r'], F['socket_out']; rb = F['bar_r']; zb = F['bar_z']
  for sx in (-1, 1): bore(run, (sx * rx1, 0, zb), (sx * rx0, 0, zb), rb + 0.016)
  ends = []
  for sx in (-1, 1):
    L_ = F['sweep_r'] if sx > 0 else F['push_r']
    bar(V3((sx * (rx0 + 0.008), 0, zb)), V3((sx * L_, 0, zb)), rb, 'oak', sides=10); ends.append(sx * L_)
  # grain in the hopper (a low heap) and meal lying in the trough round the plinth
  hz0 = zw + 0.08; rH = lambda z: (rc(zm) + gap) + (z - zm) * (rh - 0.05 - rc(zm) - gap) / (zh - zm)
  lathe([(0.001, hz0), (rH(hz0) - 0.006, hz0), (rH(hz0 + 0.2) - 0.006, hz0 + 0.2), (0.001, hz0 + 0.24)], 'grain', seg=40)
  for k in range(11):   # meal drifts, uneven, more on the side the runner throws it
    a = 2 * math.pi * k / 11 + rnd.uniform(-0.15, 0.15); rr = (rm + rt) / 2 + rnd.uniform(0.0, 0.04)
    heap((math.cos(a) * rr, math.sin(a) * rr, zp + 0.003), rnd.uniform(0.09, 0.12), rnd.uniform(0.02, 0.04), 'meal', seg=14)
  rr_ = max(ri0, rh) + 0.03
  mover('runner', 'rotate', (0, 0, 1), (0, 0, 0), [cyl_r((0, 0, zr0 - 0.02), (0, 0, zh + 0.3), rr_), cyl_r((0, 0, zb - rb - 0.03), (0, 0, zb + rb + 0.03), max(F['sweep_r'], F['push_r']) + 0.05)],
        'harness', reach_from='harness', rpm_work=[2, 8], whole=True)
  feat('hopper', 'control', V3((0, 0, hz0 + 0.2)), reach_from='fill', tags=['grain'], does='grain poured into the top bell runs down onto the cone and is ground as the runner turns')
  feat('trough', 'control', V3((0, (rm + rt) / 2, zp)), reach_from='sweep_meal', tags=['meal'], does='the meal falls out under the runner into the trough round the plinth')
  USE.append(('harness', F['sweep_r'], 0.0, 0.0)); USE.append(('push', -F['push_r'] + 0.15, 0.35, 0.0))
  USE.append(('fill', 0.0, 0.8, 0.0)); USE.append(('sweep_meal', 0.0, rp + 0.35, 0.0))
  print('WORKS_ANIMAL_MILL plinth r %.2f cone to %.2f m, runner %.2f-%.2f m, sweep %.2f m at z %.2f' % (rp, zm, zr0, zh, F['sweep_r'], zb))


# ------------------------------------------------------------------------------------------------ era V cable-tool oil derrick
_mat('derrick_pine', None, 'rough_wood', 2.5, target=(0.17, 0.13, 0.09), contrast=0.8)   # sawn pine, weathered and oil-stained
_mat('rig_iron', None, 'green_metal_rust', 3.0, metal=1.0, target=(0.06, 0.05, 0.045), contrast=0.6, rough=0.6)
_mat('drill_cable', None, 'hessian_230', 12.0, target=(0.05, 0.045, 0.04), contrast=0.4, rough=0.5)   # oily wire rope

def slab(p0, p1, w, t, nrm, mat, bevel=0.0):
  """a sawn timber from p0 to p1, w wide, t thick along nrm (made square to the timber): any direction, no jitter"""
  p0, p1 = V3(p0), V3(p1); u = (p1 - p0).normalized(); n = V3(nrm); n = (n - u * n.dot(u)).normalized(); v = u.cross(n)
  bm = bmesh.new(); vs = []
  for a in (p0, p1):
    for (i, j) in ((-1, -1), (1, -1), (1, 1), (-1, 1)): vs.append(bm.verts.new(a + v * (i * w / 2) + n * (j * t / 2)))
  for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[k] for k in f])
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('slab'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('slab', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def leg_prism(c0, c1, h, mat):
  """a battered leg: square h x h, its faces kept square to x and y all the way up (girts sit flat on them)"""
  bm = bmesh.new(); vs = []
  for c in (V3(c0), V3(c1)):
    for (i, j) in ((-1, -1), (1, -1), (1, 1), (-1, 1)): vs.append(bm.verts.new((c.x + i * h / 2, c.y + j * h / 2, c.z)))
  for f in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[k] for k in f])
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('leg'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('leg', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def oil_derrick():
  """a cable-tool drilling rig (original layout): a tall battered timber derrick over the well with a crown sheave;
  beside it a walking beam rocking on a samson post, its tail worked by a pitman from the crank of a belt-driven band
  wheel (the engine stands off in its own house), its head lifting and dropping the drilling tools: the temper screw
  hangs from the head and clamps the line, which runs up over the crown and down into the casing"""
  H, a0, a1, hl = F['derrick_h'], F['base_half'], F['top_half'], F['leg_b']; aZ = lambda z: a0 - (a0 - a1) * z / H
  for sx in (-1, 1):
    for sy in (-1, 1): leg_prism((sx * a0, sy * a0, 0.0), (sx * a1, sy * a1, H), hl, 'derrick_pine')
  gt, gh = F['girt_t'], F['girt_h']; zs = F['girt_z']
  for k, z in enumerate(zs):
    a = aZ(z - gh / 2); off = a + hl / 2 + 0.004 + gt / 2   # on the outside of the legs, clear of the battered face
    for s in (-1, 1):
      zx = z if k % 2 == 0 else z + 0.2
      if not (s < 0 and abs(zx - F['beam_z']) < 0.75): slab((s * off, -(a + hl / 2), zx), (s * off, a + hl / 2, zx), gh, gt, (1, 0, 0), 'derrick_pine')
      slab((-(a + hl / 2), s * off, z + 0.1), (a + hl / 2, s * off, z + 0.1), gh, gt, (0, 1, 0), 'derrick_pine')
  # single diagonals on the two y faces, one layer out from the girts, battered with the face
  for k in range(len(zs) - 1):
    z0_, z1_ = zs[k] + 0.1, zs[k + 1] + 0.1; sx = 1 if k % 2 == 0 else -1
    for s in (-1, 1):
      y0_ = s * (aZ(z0_) + hl / 2 + 0.008 + gt * 1.5); y1_ = s * (aZ(z1_) + hl / 2 + 0.008 + gt * 1.5)
      slab((-sx * (aZ(z0_) - 0.05), y0_, z0_), (sx * (aZ(z1_) - 0.05), y1_, z1_), 0.14, gt, (0, s, (a0 - a1) / H * s * 0 + 0.0), 'derrick_pine')
  # guy lines from each corner leg out to a staked deadman on the ground (rigs this tall were guyed against gales)
  zg = F['guy_z']; ag = aZ(zg); dg = F['guy_d'] / math.sqrt(2)
  for sx in (-1, 1):
    for sy in (-1, 1):
      A_ = V3((sx * (ag + hl / 2 + 0.006), sy * (ag + hl / 2 + 0.006), zg)); G_ = V3((sx * dg, sy * dg, 0.42))
      bar(A_, G_, 0.011, 'drill_cable', sides=6)
      panel(V3((sx * (dg + 0.07), sy * (dg + 0.07), 0.25)), (0.12, 0.12, 0.5), 'derrick_pine', bevel=0.1)   # the stake the guy is made off to
  # crown: two timbers across the leg tops, a sheave between them on a bored axle
  for sy in (-1, 1): ct = panel(V3((0, sy * a1, H + 0.125 + 0.003)), (2 * a1 + 0.5, 0.3, 0.25), 'derrick_pine', bevel=0.08); bore(ct, (-0.3, sy * a1 - 0.2, H + 0.16), (-0.3, sy * a1 + 0.2, H + 0.16), 0.05)
  yl = F['line_y']; annulus((-0.3, yl, H + 0.16), 0.045, 0.3, 0.1, 'rig_iron', seg=40, axis='y'); bar(V3((-0.3, -a1 - 0.14, H + 0.16)), V3((-0.3, a1 + 0.14, H + 0.16)), 0.03, 'rig_iron', sides=12)
  # floor inside the legs: planks on sills, open round the casing
  for xs_ in (-1.2, -0.45, 0.45, 1.2): panel(V3((xs_, 0, 0.05)), (0.18, 2 * (a0 - hl) - 0.1, 0.1), 'derrick_pine', bevel=0.08)
  W_ = 2 * (a0 - hl) - 0.1; n_ = int(W_ / 0.25)
  for k in range(n_):
    y_ = -W_ / 2 + 0.125 + k * 0.25
    if abs(y_ - yl) < 0.25:
      for (xa, xb) in ((-W_ / 2, -0.16), (0.16, W_ / 2)): panel(V3(((xa + xb) / 2, y_, 0.13)), (xb - xa, 0.24, 0.05), 'derrick_pine', bevel=0.1)
    else: panel(V3((0, y_, 0.13)), (W_, 0.24, 0.05), 'derrick_pine', bevel=0.1)
  annulus((0, yl, 0.35), 0.07, 0.1, 0.7, 'rig_iron', seg=28, axis='z')   # the casing head
  # samson post (two timbers astride the beam), the beam on its pin
  xp, zb = F['samson_x'], F['beam_z']; bb, bh = F['beam_b'], F['beam_h']; xh = xp + F['head_arm']; xt = xp - F['tail_arm']
  for sy in (-1, 1):
    po = panel(V3((xp, sy * (bb / 2 + 0.012 + 0.1), (zb + 0.3) / 2)), (0.3, 0.2, zb + 0.3), 'derrick_pine', bevel=0.06); bore(po, (xp, sy * 0.1, zb), (xp, sy * 0.4, zb), 0.07)
    slab((xp - 0.9, sy * (bb / 2 + 0.012 + 0.1), 0.06), (xp - 0.25, sy * (bb / 2 + 0.012 + 0.1), zb - 0.9), 0.14, 0.14, (0, 1, 0), 'derrick_pine')   # raking brace
  bar(V3((xp, -0.42, zb)), V3((xp, 0.42, zb)), 0.05, 'rig_iron', sides=12)
  bm_ = panel(V3(((xt - 0.15 + xh - 0.2) / 2, 0, zb)), (xh - 0.2 - (xt - 0.15), bb, bh), 'derrick_pine', bevel=0.05)
  bore(bm_, (xp, -0.2, zb), (xp, 0.2, zb), 0.07); yp = -(bb / 2 + 0.1); bore(bm_, (xt, -0.2, zb), (xt, 0.2, zb), 0.05)
  bar(V3((xt, yp - 0.07, zb)), V3((xt, 0.12, zb)), 0.035, 'rig_iron', sides=12)   # the pitman pin through the tail
  bar(V3((xh - 0.196, 0, zb - 0.05)), V3((xh + 0.05, 0, zb - 0.05)), 0.035, 'rig_iron', sides=10)   # head iron
  bar(V3((xh, 0, zb - 0.09)), V3((xh, 0, zb - 0.2)), 0.03, 'rig_iron', sides=10)   # its hook
  # band wheel on its shaft in two jack posts, crank arm and pin outboard; the belt runs off to the engine house
  rc_ = F['crank_r']; xc, zc = xt - rc_, F['wheel_z']; Rw = F['wheel_r']
  for yj in (0.15, 0.85):
    jp = panel(V3((xc, yj, (zc + 0.25) / 2)), (0.24, 0.12, zc + 0.25), 'derrick_pine', bevel=0.06); bore(jp, (xc, yj - 0.1, zc), (xc, yj + 0.1, zc), 0.085)
  bar(V3((xc, -0.086, zc)), V3((xc, 0.97, zc)), 0.06, 'rig_iron', sides=14)
  annulus((xc, 0.5, zc), Rw - 0.15, Rw, 0.3, 'derrick_pine', seg=56, axis='y'); annulus((xc, 0.5, zc), 0.063, 0.2, 0.3, 'derrick_pine', seg=24, axis='y')
  for k in range(8):
    a = 2 * math.pi * k / 8 + 0.2; d_ = V3((math.cos(a), 0, math.sin(a)))
    slab(V3((xc, 0.5, zc)) + d_ * 0.204, V3((xc, 0.5, zc)) + d_ * (Rw - 0.154), 0.09, 0.07, (0, 1, 0), 'derrick_pine')
  panel(V3((xc + rc_ / 2, -0.12, zc)), (rc_ + 0.2, 0.06, 0.14), 'rig_iron', bevel=0.2)
  bar(V3((xc + rc_, -0.154, zc)), V3((xc + rc_, yp - 0.07, zc)), 0.04, 'rig_iron', sides=12)   # crank pin
  P0 = V3((xt, yp, zc)); B0 = V3((xt, yp, zb)); Lp = (B0 - P0).length
  bar(P0 + V3((0, 0, 0.085)), B0 - V3((0, 0, 0.075)), 0.05, 'derrick_pine', sides=8)   # the pitman
  # drilling tools: temper screw from the hook, the clamp gripping the line, the line down into the casing
  zcl = F['clamp_z']
  bar(V3((xh, 0, zb - 0.24)), V3((xh, 0, zcl + 0.06)), 0.03, 'rig_iron', sides=10)
  panel(V3((xh, yl / 2, zcl)), (0.12, yl + 0.14, 0.1), 'rig_iron', bevel=0.15)
  bar(V3((xh, yl, zcl - 0.055)), V3((xh, yl, 0.42)), 0.014, 'drill_cable', sides=8)
  bar(V3((xh, yl, zcl + 0.055)), V3((xh, yl, H - 0.02)), 0.014, 'drill_cable', sides=8)   # the line up to the crown sheave
  link('pitman', [cyl_r(P0 + V3((0, 0, 0.08)), B0 - V3((0, 0, 0.07)), 0.075)], ('band_wheel', P0), ('walking_beam', B0), 'rigid')
  link('drill_line', [cyl_r((xh, yl, zcl + 0.052), (xh, yl, H - 0.01), 0.03)], (None, V3((xh, yl, H))), ('drill_string', V3((xh, yl, zcl + 0.055))), 'rope')
  sw = math.asin(rc_ / F['tail_arm']); s_ = F['head_arm'] * math.sin(sw) * 1.1 + 0.01   # a crank-rocker swings a little further one way
  eye = box_r((xh - 0.07, -0.06, zb - 0.3), (xh + 0.07, 0.06, zb - 0.07))
  mover('drill_string', 'slide', (0, 0, 1), (xh, 0, zb), [cyl_r((xh, 0, zcl - 0.05), (xh, 0, zb - 0.22), 0.05), box_r((xh - 0.08, -0.1, zcl - 0.07), (xh + 0.08, yl + 0.1, zcl + 0.07)),
        cyl_r((xh, yl, 0.38), (xh, yl, zcl - 0.04), 0.035)], 'drill', reach_from='drill', path=[[0, 0, s_], [0, 0, -2 * s_]], travel_m=2 * s_, flex=[eye],
        couple={'to': 'walking_beam', 'kind': 'lever', 'at': V3((xh, 0, zb))})
  mover('walking_beam', 'rotate', (0, 1, 0), (xp, 0, zb), [box_r((xt - 0.2, -bb / 2 - 0.005, zb - 0.6), (xh + 0.1, bb / 2 + 0.005, zb + 0.6)), box_r((xt - 0.08, yp - 0.1, zb - 0.08), (xt + 0.08, -bb / 2 - 0.005, zb + 0.08))],
        'drill', reach_from='drill', range_deg=[-math.degrees(sw) - 1.0, math.degrees(sw) + 1.0], journal_r=0.07, flex=[eye], couple={'to': 'band_wheel', 'kind': 'rocker', 'pin_at': P0, 'at': B0})
  mover('band_wheel', 'rotate', (0, 1, 0), (xc, 0, zc), [cyl_r((xc, 0.33, zc), (xc, 0.67, zc), Rw + 0.05), cyl_r((xc, -0.09, zc), (xc, 0.98, zc), 0.066), cyl_r((xc, yp - 0.09, zc), (xc, -0.085, zc), rc_ + 0.12)],
        'tend', reach_from='tend', rpm_work=[30, 60], journal_r=0.085)
  feat('temper_screw', 'control', V3((xh, 0, zcl + 0.3)), reach_from='drill', tags=['tools'], does='let out the screw a little at a time as the bit cuts down')
  feat('crank', 'control', V3((xc + rc_, yp, zc)), reach_from='tend', tags=['crank'], does='the crank drives the pitman that rocks the beam')
  USE.append(('drill', xh + 0.45, -0.5, 0.16)); USE.append(('tend', xc + 0.5, -0.85, 0.0)); USE.append(('climb', a0 + 0.4, 0.0, 0.0))
  print('WORKS_DERRICK %.1f m derrick, beam %.2f:%.2f m on a %.2f m crank, stroke %.2f m, pitman %.2f m' % (H, F['head_arm'], F['tail_arm'], rc_, 2 * F['head_arm'] * math.sin(sw), Lp))


# ------------------------------------------------------------------------------------------------ era IV smith's anvil on its stump
_mat('anvil_iron', None, 'green_metal_rust', 4.0, metal=1.0, target=(0.07, 0.065, 0.06), contrast=0.5, rough=0.5)   # forged iron, black with scale, the face worn brighter by use

def anvil():
  """a smith's anvil on an oak stump (original pattern): feet, a waist, a long body with a flat face, a stepped heel
  with its square hardy hole, a round horn; a hammer left lying on the face"""
  zs = F['stump_h']; Rs = F['stump_r']; z0 = zs + 0.003; w = F['body_w']; L0, L1 = F['heel_x'], F['body_x']; zf = F['face_h']
  lathe([(0.001, 0.0), (Rs + 0.035, 0.0), (Rs + 0.02, 0.06), (Rs, 0.15), (Rs, zs), (0.001, zs)], 'oak', seg=28)
  pr = [(-0.17, 0.0), (0.17, 0.0), (0.17, 0.035), (0.08, 0.065), (0.07, 0.17), (0.14, zf - 0.1), (L1, zf - 0.085), (L1, zf), (L0, zf), (L0, zf - 0.055),
        (-0.12, zf - 0.1), (-0.07, 0.17), (-0.08, 0.065), (-0.17, 0.035)]
  body = prism_xz([(x, z0 + z) for x, z in pr], -w / 2, w / 2, 'anvil_iron')
  ft = prism([(-0.17, -0.1), (0.17, -0.1), (0.17, 0.1), (-0.17, 0.1)], z0, z0 + 0.035); _cut_uv(body, ft, op='UNION')
  hr = F['horn_r']; bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=hr, radius2=0.006, depth=F['horn_l'], location=(L1 - 0.02 + F['horn_l'] / 2, 0, z0 + zf - hr - 0.002), rotation=(0, math.pi / 2, 0))
  _cut_uv(body, bpy.context.object, op='UNION')
  hx = L0 + 0.06; _cut_uv(body, prism([(hx - 0.0125, -0.0125), (hx + 0.0125, -0.0125), (hx + 0.0125, 0.0125), (hx - 0.0125, 0.0125)], z0 + zf - 0.07, z0 + zf + 0.01))   # hardy hole
  # the hammer: head on the face, handle bored through it
  zh = z0 + zf + 0.003 + 0.0175; hc = V3((0.02, -0.01, zh))
  hd = panel(hc, (0.11, 0.035, 0.035), 'anvil_iron', bevel=0.12); bore(hd, hc - V3((0, 0.03, 0)), hc + V3((0, 0.03, 0)), 0.0165)
  bar(hc - V3((0, 0.024, 0)), hc + V3((0, 0.34, 0)), 0.013, 'oak', sides=10)
  feat('face', 'control', V3((-0.05, 0, z0 + zf)), reach_from='smith', tags=['anvil'], does='the hot iron is hammered on the face, bent over the horn, cut on the hardy')
  feat('hammer', 'control', hc, reach_from='smith', tags=['hammer'], does='pick it up to strike')
  USE.append(('smith', 0.0, -0.55, 0.0))
  print('WORKS_ANVIL face at %.2f m, body %.2f m long, stump r %.2f' % (z0 + zf, L1 - L0 + F['horn_l'], Rs))


# ------------------------------------------------------------------------------------------------ era IV town gate
_mat('gate_oak', None, 'rough_wood', 2.2, target=(0.13, 0.095, 0.065), contrast=0.85)   # old oak planks, dark and weathered

def town_gate():
  """a town wall section with its gateway (original layout): coursed ashlar, a round-arched passage with a voussoir
  ring, a crenellated parapet on the field side of the wall-walk; two oak leaves of upright planks on ledges with iron
  straps hang set back in the passage and swing in toward the town; a drawbar lies in a pocket in the left jamb and
  slides out across both leaves into a socket in the right jamb. Shown shut, bar drawn back"""
  W, H, t, Wg, zs, d = F['wall_l'], F['wall_h'], F['wall_t'], F['gate_w'], F['spring_z'], F['ring_d']; R = Wg / 2
  poly = [(-W / 2, 0.0), (-R, 0.0), (-R, zs - 0.003), (-R - d - 0.003, zs - 0.003)]
  poly += [((R + d + 0.003) * math.cos(math.pi - math.pi * k / 40), zs + (R + d + 0.003) * math.sin(math.pi - math.pi * k / 40)) for k in range(41)]
  poly += [(R, zs - 0.003), (R, 0.0), (W / 2, 0.0), (W / 2, H), (-W / 2, H)]
  wall = prism_xz(poly, -t / 2, t / 2, 'bridge_ashlar', uv=brick_uv)
  nv = F['voussoirs']; dl = 0.003 / R
  for k in range(nv):
    a0 = math.pi * k / nv + (dl if k else 0.0); a1 = math.pi * (k + 1) / nv - (dl if k < nv - 1 else 0.0)
    ins = [(R * math.cos(a), zs + R * math.sin(a)) for a in (a0, (a0 + a1) / 2, a1)]; out = [((R + d) * math.cos(a), zs + (R + d) * math.sin(a)) for a in (a1, (a0 + a1) / 2, a0)]
    prism_xz(ins + out, -t / 2 + 0.004, t / 2 - 0.004, 'voussoir')
  # parapet on the field side (-y): a low breastwork with merlons standing on it
  pt, ph, mh, mw = 0.5, 0.95, 0.75, 0.9
  prism_xz([(-W / 2 + 0.004, H + 0.003), (W / 2 - 0.004, H + 0.003), (W / 2 - 0.004, H + ph), (-W / 2 + 0.004, H + ph)], -t / 2 + 0.004, -t / 2 + pt, 'bridge_ashlar', uv=brick_uv)
  nm = int(W / (2 * mw)); x_ = -W / 2 + 0.2
  for k in range(nm):
    prism_xz([(x_, H + ph + 0.003), (x_ + mw, H + ph + 0.003), (x_ + mw, H + ph + mh), (x_, H + ph + mh)], -t / 2 + 0.008, -t / 2 + pt - 0.004, 'bridge_ashlar', uv=brick_uv); x_ += 2 * mw
  # leaves
  lt, zl = F['leaf_t'], zs - 0.03; ya = t / 2 - F['leaf_set']; lw = R - 0.015 - 0.008; leaves = []
  for side in (-1, 1):
    xa = side * (R - 0.015); sx = -side; npk = max(3, int(round(lw / 0.21))); pw = (lw - (npk - 1) * 0.003) / npk
    for k in range(npk):
      xc = xa + sx * (pw / 2 + k * (pw + 0.003)); panel(V3((xc, ya - 0.003 - lt / 2, 0.03 + zl / 2)), (pw, lt, zl), 'gate_oak', bevel=0.04)
    for zq in (0.45, zl / 2, zl - 0.45):
      xm_ = xa + sx * (lw / 2 + 0.02); panel(V3((xm_, ya + 0.0225, zq)), (lw - 0.08, 0.045, 0.2), 'gate_oak', bevel=0.08)   # ledge
      panel(V3((xa + sx * (lw / 2 + 0.02), ya - 0.003 - lt - 0.009, zq)), (lw - 0.08, 0.012, 0.07), 'rig_iron', bevel=0.2)   # strap on the field face
    leaves.append((side, xa))
  # drawbar in its pocket (left jamb), socket in the right jamb
  bb, bh, zb = F['bar_b'], F['bar_h'], F['bar_z']; yb = ya + 0.045 + 0.012 + bb / 2; bl = Wg + 0.3; D = Wg + 0.1
  xb1 = -R + 0.01; xb0 = xb1 - bl
  _cut_uv(wall, prism([(xb0 - 0.05, yb - bb / 2 - 0.012), (-R + 0.02, yb - bb / 2 - 0.012), (-R + 0.02, yb + bb / 2 + 0.012), (xb0 - 0.05, yb + bb / 2 + 0.012)], zb - bh / 2 - 0.012, zb + bh / 2 + 0.012))
  _cut_uv(wall, prism([(R - 0.02, yb - bb / 2 - 0.012), (R + 0.17, yb - bb / 2 - 0.012), (R + 0.17, yb + bb / 2 + 0.012), (R - 0.02, yb + bb / 2 + 0.012)], zb - bh / 2 - 0.012, zb + bh / 2 + 0.012))
  panel(V3(((xb0 + xb1) / 2, yb, zb - 0.006)), (bl, bb, bh), 'oak', bevel=0.08)
  for side, xa in leaves:
    lo_, hi_ = sorted((xa, xa - side * (lw + 0.01)))
    # pintles on the town face of the ledges: every part of the leaf lies on the field side of the hinge line, so it swings clear of the jamb
    mover('gate_' + ('l' if side < 0 else 'r'), 'rotate', (0, 0, 1), (xa, ya + 0.05, 0), [box_r((lo_ - 0.005, ya - lt - 0.03, 0.02), (hi_ + 0.005, ya + 0.05, zl + 0.04))],
          'open', reach_from='gate_in', range_deg=[0, 90] if side < 0 else [-90, 0], whole=True)
    feat('gate_' + ('l' if side < 0 else 'r'), 'openable', V3((xa - side * lw * 0.75, ya + 0.05, 1.2)), hinge=[0, 0, 1], reach_from='gate_in', tags=['gate'], does='pull its ring: it swings in toward the town on its pintles')
  mover('drawbar', 'slide', (1, 0, 0), V3((xb1, yb, zb)), [box_r((xb0 - 0.01, yb - bb / 2 - 0.006, zb - bh / 2 - 0.008), (xb1 + 0.01, yb + bb / 2 + 0.006, zb + bh / 2 + 0.004))], 'bar',
        reach_from='bar_in', path=[[D, 0, 0]], travel_m=D, whole=True)
  feat('drawbar', 'control', V3((xb1 - 0.05, yb, zb + bh / 2)), reach_from='bar_in', tags=['bar'], does='slide the bar out of the jamb across both leaves into the far socket')
  feat('walkway', 'control', V3((-W / 2 + 0.6, t / 2 - 0.3, H)), reach_from='climb', tags=['walkway'], does='the wall-walk behind the parapet')
  USE.append(('gate_in', 0.0, ya + 0.55, 0.0)); USE.append(('bar_in', -R + 0.25, yb + 0.5, 0.0)); USE.append(('walk', 0.0, 0.0, 0.0)); USE.append(('gate', 0.0, -t / 2 - 1.0, 0.0))
  USE.append(('climb', -W / 2 + 0.6, t / 2 + 0.4, 0.0))
  print('WORKS_TOWN_GATE wall %.1f x %.1f x %.1f m, gateway %.2f m to %.2f m, leaves %.2f m, bar %.2f m' % (W, t, H, Wg, zs + R, zl, bl))


# ------------------------------------------------------------------------------------------------ era VI tower crane
_mat('crane_steel', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.42, 0.30, 0.03), contrast=0.35, rough=0.45)   # painted steel tube, crane yellow (paint: not metal); built solid, RHO = the tube's share
_mat('crane_concrete', None, 'rock_boulder_dry', 1.5, target=(0.27, 0.26, 0.24), contrast=0.4)
_mat('crane_black', None, 'green_metal_rust', 4.0, metal=1.0, target=(0.05, 0.05, 0.05), contrast=0.4, rough=0.45)

def _lace(p0, p1, nrm, w, mat='crane_steel'):
  slab(p0, p1, w, w, nrm, mat)

def tower_crane():
  """a hammerhead-less (flat-top with a tower head) tower crane of the late industrial era (original layout): a square
  lattice mast on a concrete footing; on the slewing ring a tower head with pendants holding a triangular lattice jib
  and a counter-jib with stacked concrete counterweights; a trolley runs on the jib's bottom chords and lowers the
  hook block on the hoist rope. Shown at rest: trolley in, hook low"""
  Hm, b, c, lw = F['mast_h'], F['mast_b'], F['chord'], F['lace']; zf = F['footing_t']; Bf = F['footing_b']
  fo = panel(V3((0, 0, zf / 2)), (Bf, Bf, zf), 'crane_concrete', bevel=0.02)
  bm_ = bmesh.new(); bm_.from_mesh(fo.data); bmesh.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if e.calc_length() > 1.0], cuts=8, use_grid_fill=True); bm_.to_mesh(fo.data); bm_.free()   # the pad's underside carries vertices all over (settle reads the underside from vertices)
  panel(V3((Bf / 2 + 0.45, -0.6, 0.55)), (0.45, 0.35, 1.1), 'crane_steel', bevel=0.08)   # ground control station
  for sx in (-1, 1):
    for sy in (-1, 1): leg_prism((sx * b / 2, sy * b / 2, zf + 0.003), (sx * b / 2, sy * b / 2, Hm), c, 'crane_steel')
  off1 = b / 2 + c / 2 + 0.004 + lw / 2; off2 = off1 + lw + 0.004; pz = F['panel']; nz = int((Hm - zf) / pz)
  for k in range(nz + 1):
    z = min(zf + 0.25 + k * pz, Hm - 0.1)
    for s in (-1, 1):
      _lace((s * off1, -(b / 2 + c / 2), z), (s * off1, b / 2 + c / 2, z), (1, 0, 0), lw); _lace((-(b / 2 + c / 2), s * off1, z + lw + 0.01), (b / 2 + c / 2, s * off1, z + lw + 0.01), (0, 1, 0), lw)
  for k in range(nz):
    z0_, z1_ = zf + 0.25 + k * pz + 0.1, min(zf + 0.25 + (k + 1) * pz, Hm - 0.1) - 0.05; sg = 1 if k % 2 == 0 else -1
    for s in (-1, 1):
      _lace((s * off2, -sg * (b / 2 - 0.05), z0_), (s * off2, sg * (b / 2 - 0.05), z1_), (1, 0, 0), lw * 0.8); _lace((-sg * (b / 2 - 0.05), s * off2, z0_), (sg * (b / 2 - 0.05), s * off2, z1_), (0, 1, 0), lw * 0.8)
  panel(V3((0, 0, Hm + 0.003 + 0.1)), (b + c + 0.3, b + c + 0.3, 0.2), 'crane_steel', bevel=0.05)   # bearing seat on the chord tops
  # ---- slewing part
  zt = Hm + 0.206; annulus((0, 0, zt + 0.15), 0.35, 1.05, 0.3, 'crane_black', seg=48, axis='z'); z0 = zt + 0.3 + 0.003
  hj, Lj, Lc, yc = F['jib_h'], F['jib_l'], F['cjib_l'], F['jib_w'] / 2; Ht = F['head_h']; ap = V3((0, 0, z0 + Ht))
  panel(V3((0, 0, z0 + 0.1)), (2.2, 1.6, 0.2), 'crane_steel', bevel=0.05); zb = z0 + 0.203 + c / 2   # deck on the turntable; chords sit on it
  panel(ap, (0.45, 0.45, 0.45), 'crane_steel', bevel=0.05)
  for sx in (-1, 1):
    for sy in (-1, 1):
      p0 = V3((sx * 0.8, sy * 0.6, z0 + 0.203)); p1 = ap + V3((sx * 0.12, sy * 0.12, -0.24)); slab(p0, p1, c, c, (sy, -sx, 0), 'crane_steel')
  xj0 = 1.15
  for sy in (-1, 1): slab((xj0, sy * yc, zb), (xj0 + Lj, sy * yc, zb), c, c, (0, 0, 1), 'crane_steel')   # bottom chords (trolley rails)
  slab((xj0 + 0.2, 0, zb + hj), (xj0 + Lj - 0.4, 0, zb + hj), c, c, (0, 0, 1), 'crane_steel')
  np_ = int(Lj / F['jib_panel'])
  for sy in (-1, 1):
    n_ = V3((0, sy * hj, yc)).normalized(); o_ = n_ * 0.27   # the lacing stands off the chords on gusset lugs, clear of the trolley's wheels where it crosses over them
    for k in range(np_):
      xa_, xb_ = xj0 + 0.3 + k * F['jib_panel'], xj0 + 0.3 + (k + 1) * F['jib_panel'] - 0.1
      if xb_ > xj0 + Lj - 0.5: break
      a_, b_ = (V3((xa_, sy * yc, zb)), V3((xb_ - F['jib_panel'] / 2, 0, zb + hj))) if k % 2 == 0 else (V3((xa_ - 0.05, 0, zb + hj)), V3((xb_ - F['jib_panel'] / 2, sy * yc, zb)))
      _lace(a_ + o_, b_ + o_, n_, lw * 0.8)
  # counter-jib: two chords, cross members under them, the counterweights stacked on the chords at the tail
  for sy in (-1, 1): slab((-0.95, sy * yc, zb), (-0.95 - Lc, sy * yc, zb), c, c, (0, 0, 1), 'crane_steel')
  for k in range(int(Lc / 2) + 1): panel(V3((-1.2 - 2 * k * Lc / (2 * int(Lc / 2) + 1e-9) * 0.98, 0, zb - c / 2 - 0.004 - 0.05)), (0.12, 2 * yc + c, 0.1), 'crane_steel', bevel=0.05)
  ncw = F['cw_blocks']; cwt = F['cw_t']; xcw = -Lc - 0.95 + 0.2
  for k in range(ncw): panel(V3((xcw + cwt / 2 + k * (cwt + 0.006), 0, zb + c / 2 + 0.003 + 0.9)), (cwt, 2 * yc + c + 0.2, 1.8), 'crane_concrete', bevel=0.02)
  # pendants from the head to the jib's top chord and to the counter-jib tail
  pj = V3((xj0 + F['pend_at'] * Lj, 0, zb + hj + c / 2 + 0.01)); slab(ap + V3((0.24, 0, 0)), pj + V3((0, 0, 0.03)), 0.05, 0.05, (0, 1, 0), 'crane_black')
  for sy in (-1, 1): slab(ap + V3((-0.24, sy * 0.15, 0)), V3((-0.95 - Lc + 0.4, sy * yc, zb + c / 2 + 0.03)), 0.05, 0.05, (0, 1, 0), 'crane_black')
  # trolley on the bottom chords and the hook block
  xt0 = xj0 + F['trolley_in']; Rw = 0.1; za = zb + c / 2 + Rw + 0.003
  for sy in (-1, 1):
    for dx in (-0.35, 0.35): annulus((xt0 + dx, sy * yc, za), 0.03, Rw, 0.06, 'crane_black', seg=20, axis='y')
    # side plates hang INSIDE the chords (outside, they ran into the jib's lacing as the trolley racked out)
    yp_ = sy * (yc - c / 2 - 0.03); pl = panel(V3((xt0, yp_, za - 0.25)), (0.95, 0.02, 0.65), 'crane_steel', bevel=0.1)
    for dx in (-0.35, 0.35): bore(pl, (xt0 + dx, yp_ - 0.05, za), (xt0 + dx, yp_ + 0.05, za), 0.03)
  for dx in (-0.35, 0.35): bar(V3((xt0 + dx, -yc - 0.05, za)), V3((xt0 + dx, yc + 0.05, za)), 0.026, 'crane_black', sides=12)
  ztb = za - 0.55; panel(V3((xt0, 0, ztb)), (0.5, 2 * (yc - c / 2 - 0.04) - 0.006, 0.12), 'crane_steel', bevel=0.1)
  zh = F['hook_z']; panel(V3((xt0, 0, zh + 0.25)), (0.32, 0.22, 0.5), 'crane_yellow' if False else 'crane_steel', bevel=0.15)
  tube([V3((xt0, 0, zh - 0.01)), V3((xt0, 0, zh - 0.2)), V3((xt0 + 0.12, 0, zh - 0.32)), V3((xt0 + 0.2, 0, zh - 0.18))], 0.03, 'crane_black', taper=0.3, seg=10, wide=1.0, tall=1.0)
  bar(V3((xt0, 0, ztb - 0.065)), V3((xt0, 0, zh + 0.505)), 0.012, 'crane_black', sides=6)   # the hoist rope
  link('hoist_rope', [cyl_r((xt0, 0, zh + 0.5), (xt0, 0, ztb - 0.062), 0.03)], ('trolley', V3((xt0, 0, ztb - 0.065))), ('hook', V3((xt0, 0, zh + 0.505))), 'rope')
  lift = ztb - 0.7 - (zh + 0.5); trav = Lj - F['trolley_in'] - 1.2
  mover('hook', 'slide', (0, 0, 1), (xt0, 0, zh), [box_r((xt0 - 0.25, -0.15, zh - 0.4), (xt0 + 0.3, 0.15, zh + 0.52))], 'hoist', reach_from='sling', path=[[0, 0, lift]], travel_m=lift, parent='trolley', whole=True)
  mover('trolley', 'slide', (1, 0, 0), (xt0, 0, za), [box_r((xt0 - 0.52, -yc - 0.06, ztb - 0.07), (xt0 + 0.52, yc + 0.06, za + Rw + 0.002))], 'hoist', reach_from='sling',
        path=[[trav, 0, 0]], travel_m=trav, parent='slew', whole=True)
  rr = [cyl_r((0, 0, zt - 0.002), (0, 0, z0 + Ht + 0.3), 1.12), box_r((xj0 - 0.1, -yc - 0.4, zb - 0.1), (xj0 + Lj + 0.1, yc + 0.4, zb + hj + 0.2)),
        box_r((-Lc - 1.0, -yc - 0.3, zb - 0.2), (-0.9, yc + 0.3, zb + 2.0)), cyl_r(ap, pj, 0.12)] + [cyl_r(ap, V3((-0.95 - Lc + 0.4, sy * yc, zb + 0.1)), 0.2) for sy in (-1, 1)]
  mover('slew', 'rotate', (0, 0, 1), (0, 0, zt), rr, 'slew', reach_from='drive', rpm_work=[0.3, 0.9], whole=True)
  feat('hook', 'control', V3((xt0, 0, zh)), reach_from='sling', tags=['hook'], does='sling a load on the hook')
  feat('controls', 'control', V3((Bf / 2 + 0.45, -0.6, 1.1)), reach_from='drive', tags=['controls'], does='the driver slews, racks the trolley out and hoists from the ground station')
  USE.append(('sling', xt0 + 0.6, 0.0, 0.0)); USE.append(('drive', Bf / 2 + 0.95, -0.6, 0.0)); USE.append(('climb', 0.0, -b / 2 - 0.4, zf))
  print('WORKS_TOWER_CRANE mast %.1f m, jib %.1f m, counter-jib %.1f m with %d blocks, trolley %.1f m of travel, lift %.1f m' % (Hm, Lj, Lc, ncw, trav, lift))


# ------------------------------------------------------------------------------------------------ era III harbour quay wall
_mat('quay_fill', None, 'brown_mud_02', 1.4, target=(0.16, 0.13, 0.10), contrast=0.6)
_mat('quay_flag', None, 'large_sandstone_blocks_01', 1 / 1.2, target=(0.2, 0.18, 0.15), contrast=0.7)
_mat('harbour_sea', None, 'brown_mud_02', 3.0, target=(0.02, 0.035, 0.04), rough=0.05, smooth=True)

def quay_wall():
  """a section of harbour quay (original layout): a battered ashlar wall with a projecting coping holds back the earth
  fill of the quay, paved with flags; cast-iron bollards on the coping take the ships' lines; an iron ladder runs down
  the face into the water, which stands at mid tide in front"""
  H, Bw, Tw, bt, L = F['wall_h'], F['base_w'], F['top_w'], F['batter'], F['length']; fx = lambda z: bt * z; bo = fx(H)
  xb = lambda z: Bw - (Bw - (bo + Tw)) * z / H
  prism_xz([(0.0, 0.0), (Bw, 0.0), (bo + Tw, H), (bo - 0.08, H), (bo - 0.08, H - 0.3), (fx(H - 0.3), H - 0.3)], -L / 2, L / 2, 'bridge_ashlar', uv=brick_uv)
  Xf = F['fill_x']; zt = H - 0.15
  prism_xz([(xb(0.0) + 0.003, 0.0), (Xf, 0.0), (Xf, zt), (xb(zt) + 0.003, zt)], -L / 2, L / 2, 'quay_fill')
  x_ = xb(H) + 0.008; fw = 0.9
  while x_ + 0.3 < Xf:
    w_ = min(fw, Xf - x_ - 0.004); y_ = -L / 2 + 0.004; k = 0
    while y_ < L / 2 - 0.2:
      l_ = min(rnd.uniform(0.6, 1.1), L / 2 - 0.004 - y_); panel(V3((x_ + w_ / 2, y_ + l_ / 2, zt + 0.003 + 0.06)), (w_ - 0.006, l_ - 0.006, 0.12), 'quay_flag', bevel=0.05); y_ += l_; k += 1
    x_ += fw
  zw = F['water_z']; prism_xz([(-F['sea_x'], 0.003), (-0.004, 0.003), (fx(zw) - 0.004, zw), (-F['sea_x'], zw)], -L / 2, L / 2, 'harbour_sea')
  zb = H + 0.003; xbo = bo + 0.38
  for yb in F['bollard_y']:
    lathe([(0.001, 0.0), (0.17, 0.0), (0.17, 0.035), (0.115, 0.06), (0.1, 0.36), (0.14, 0.45), (0.15, 0.5), (0.12, 0.55), (0.001, 0.56)], 'lamp_iron', seg=28, c=(xbo, yb)).location.z = zb
    feat('bollard_%d' % (F['bollard_y'].index(yb) + 1), 'control', V3((xbo, yb, zb + 0.56)), reach_from='moor' if F['bollard_y'].index(yb) == 0 else 'moor_%d' % (F['bollard_y'].index(yb) + 1), tags=['bollard'], does='make a ship\'s line fast round it')
  # ladder: two rails stood off the battered face on brackets, rungs between
  yl = F['ladder_y']; z0, z1 = 0.5, H - 0.32; so = 0.16; u = V3((bt, 0, 1)).normalized()
  for sy in (-1, 1):
    a_ = V3((fx(z0) - so, yl + sy * 0.22, z0)); b_ = V3((fx(z1) - so, yl + sy * 0.22, z1)); slab(a_, b_, 0.06, 0.02, (0, 1, 0), 'lamp_iron')
    for zq in (z0 + 0.4, (z0 + z1) / 2, z1 - 0.3): slab(V3((fx(zq) - so + 0.035, yl + sy * 0.22, zq)), V3((fx(zq) - 0.006, yl + sy * 0.22, zq)), 0.05, 0.015, (0, 0, 1), 'lamp_iron')
  n_ = int((z1 - z0) / 0.3)
  for k in range(1, n_):
    zq = z0 + k * (z1 - z0) / n_; bar(V3((fx(zq) - so, yl - 0.2, zq)), V3((fx(zq) - so, yl + 0.2, zq)), 0.014, 'lamp_iron', sides=8)
  feat('ladder', 'control', V3((fx(z1) - so, yl, z1)), reach_from='climb', tags=['ladder'], does='climb down to a boat at any tide')
  feat('quay', 'control', V3((xb(H) + 1.5, 0.0, zt + 0.12)), reach_from='walk', tags=['quay'], does='land and load goods along the quay')
  for i_, yb in enumerate(F['bollard_y']): USE.append(('moor' if i_ == 0 else 'moor_%d' % (i_ + 1), xbo + 0.5, yb + 0.4, 0.0))
  USE.append(('climb', bo + 0.3, yl, 0.0)); USE.append(('walk', xb(H) + 1.5, 0.6, 0.0))
  print('WORKS_QUAY wall %.1f m high, base %.2f top %.2f, water at %.1f m, %d bollards' % (H, Bw, Tw, zw, len(F['bollard_y'])))


# era VI crude oil pipeline (original layout): a run of bare welded line pipe on H-frame supports with sliding shoes
# (the line grows and shrinks with the seasons between its anchors), and a mainline block valve on its own concrete
# pier: a trunnion ball valve turned through a gear operator by a handwheel from a grated platform, with a small
# equalising bypass over it (opened first so the big valve turns at a near-equal pressure), a ladder up, a line marker
_mat('pipe_paint', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.22, 0.22, 0.2), contrast=0.35, rough=0.5)   # painted line pipe, light grey
_mat('valve_paint', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.06, 0.07, 0.065), contrast=0.4, rough=0.45)
_mat('galv_steel', None, 'metal_plate', 2.0, metal=1.0, target=(0.36, 0.36, 0.35), contrast=0.3, rough=0.55)
_mat('grating', None, 'metal_plate', 6.0, metal=1.0, target=(0.3, 0.3, 0.29), contrast=0.5, rough=0.6)   # open bar grating: RHO = its steel share
_mat('wheel_paint', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.42, 0.30, 0.03), contrast=0.35, rough=0.45)
_mat('marker_paint', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.55, 0.16, 0.03), contrast=0.3, rough=0.45)

def prism_yz(pts, x0, x1, mat):
  """a solid from an outline in the y-z plane run straight along x0..x1 (saddles under a pipe)"""
  bm = bmesh.new(); a = [bm.verts.new((x0, y, z)) for y, z in pts]; b = [bm.verts.new((x1, y, z)) for y, z in pts]
  bm.faces.new(a[::-1]); bm.faces.new(b)
  for k in range(len(pts)): bm.faces.new((a[k], a[(k + 1) % len(pts)], b[(k + 1) % len(pts)], b[k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('prism'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('prism', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def _hsec(b, h, tf, tw):
  """an H (wide-flange) outline, flanges b wide across the first axis, h deep along the second, centred on 0"""
  return [(-b / 2, -h / 2), (b / 2, -h / 2), (b / 2, -h / 2 + tf), (tw / 2, -h / 2 + tf), (tw / 2, h / 2 - tf), (b / 2, h / 2 - tf), (b / 2, h / 2),
          (-b / 2, h / 2), (-b / 2, h / 2 - tf), (-tw / 2, h / 2 - tf), (-tw / 2, -h / 2 + tf), (-b / 2, -h / 2 + tf)]

def _saddle(x, zc, R, half_w, z0, length, mat):
  """a shoe or saddle: flat foot at z0, its top hollowed to the pipe's circle (radius R about zc), half_w each side"""
  n = 14; arc = [(half_w - 2 * half_w * k / n, zc - math.sqrt(max(0.0, R * R - (half_w - 2 * half_w * k / n) ** 2))) for k in range(n + 1)]
  return prism_yz([(-half_w, z0), (half_w, z0)] + arc, x - length / 2, x + length / 2, mat)

def oil_pipeline():
  D, t, L, zc = F['pipe_d'], F['pipe_t'], F['length'], F['pipe_z']; R1 = D / 2; R0 = R1 - t; xv = F['valve_x']
  Rb, Rf = F['body_r'], F['flange_r']
  # line pipe either side of the valve (hollow: it weighs as built), flanged to the valve body
  for (a_, b_) in ((0.0, xv - 0.603), (xv + 0.603, L)): annulus(((a_ + b_) / 2, 0, zc), R0, R1, b_ - a_, 'pipe_paint', seg=48, axis='x')
  for sx in (-1, 1): annulus((xv + sx * 0.54, 0, zc), R0, Rf, 0.12, 'valve_paint', seg=48, axis='x')
  body = annulus((xv, 0, zc), R0, Rb, 0.954, 'valve_paint', seg=48, axis='x')
  _cut_uv(body, prism([(xv - 0.22, -0.22), (xv + 0.22, -0.22), (xv + 0.22, 0.22), (xv - 0.22, 0.22)], zc + 0.45, zc + 0.85), 'UNION')   # stem housing, one casting with the body
  panel(V3((xv, 0, zc + 1.023)), (0.5, 0.45, 0.34), 'valve_paint', bevel=0.05)   # gear operator
  # handwheel on the operator's side (it turns the ball a quarter turn through the gearing)
  zw = zc + 1.02; yw = -0.35
  annulus((xv, yw, zw), 0.27, 0.30, 0.03, 'wheel_paint', seg=40, axis='y')
  annulus((xv, -0.2965, zw), 0.015, 0.045, 0.135, 'wheel_paint', seg=20, axis='y')
  for k in range(4):
    a = math.pi / 4 + k * math.pi / 2; u = V3((math.cos(a), 0, math.sin(a)))
    slab(V3((xv, yw, zw)) + u * 0.047, V3((xv, yw, zw)) + u * 0.268, 0.03, 0.02, (0, 1, 0), 'wheel_paint')
  mover('handwheel', 'rotate', (0, 1, 0), V3((xv, yw, zw)), [cyl_r((xv, -0.2262, zw), (xv, -0.375, zw), 0.31)], 'valve', reach_from='valve', range_deg=[-360, 360], journal_r=0.045)
  feat('handwheel', 'control', V3((xv, yw - 0.02, zw)), reach_from='valve', tags=['handwheel', 'valve'], does='turn the line valve open or shut (a quarter turn of the ball through the gearing)')
  # equalising bypass: two branches off the line's shoulder, a run over the flanges, a small globe valve with its own wheel
  yb, zr = -0.3, zc + 0.64; zs = zc + math.sqrt(R1 * R1 - yb * yb) + 0.003
  zs = zc + R1 + 0.003   # branches rise off the line's crown, turn toward the operator's side, run over the valve
  for sx in (-1, 1):
    lathe([(0.001, 0.0), (0.057, 0.0), (0.057, zr - 0.06 - zs), (0.001, zr - 0.06 - zs)], 'pipe_paint', seg=16, c=(xv + sx * 1.0, 0.0)).location.z = zs
    annulus((xv + sx * 1.0, (0.057 + yb - 0.06) / 2, zr), 0.045, 0.057, 0.057 - (yb - 0.06), 'pipe_paint', seg=16, axis='y')
  xbv = xv - 0.8
  annulus(((xv - 1.0 + 0.06 + xbv - 0.083) / 2, yb, zr), 0.045, 0.057, (xbv - 0.083) - (xv - 1.0 + 0.06), 'pipe_paint', seg=16, axis='x')
  annulus(((xbv + 0.083 + xv + 1.0 - 0.06) / 2, yb, zr), 0.045, 0.057, (xv + 1.0 - 0.06) - (xbv + 0.083), 'pipe_paint', seg=16, axis='x')
  panel(V3((xbv, yb, zr)), (0.16, 0.16, 0.16), 'valve_paint', bevel=0.1)
  lathe([(0.001, 0.0), (0.012, 0.0), (0.012, 0.045), (0.001, 0.045)], 'valve_paint', seg=10, c=(xbv, yb)).location.z = zr + 0.083
  annulus((xbv, yb, zr + 0.083 + 0.045 + 0.0105), 0.07, 0.085, 0.015, 'wheel_paint', seg=24, axis='z')
  feat('bypass', 'control', V3((xbv, yb, zr + 0.14)), reach_from='valve', tags=['bypass', 'valve'], does='open the small bypass first so the big valve turns with the pressure nearly equal both sides')
  # the valve's concrete pad and pier, a steel saddle under the body
  panel(V3((xv, 0, 0.125)), (2.0, 1.6, 0.25), 'crane_concrete', bevel=0.02)
  panel(V3((xv, 0, 0.253 + 0.5235)), (0.6, 0.6, 1.047), 'crane_concrete', bevel=0.02)
  _saddle(xv, zc, Rb + 0.003, 0.3, 1.303, 0.4, 'galv_steel')
  # operator's platform: grating deck on four legs, handrail, a ladder up its outer side
  yp0, yp1, zp = -0.82, -1.7, F['deck_z']; xp0, xp1 = xv - 0.8, xv + 0.8
  panel(V3(((xp0 + xp1) / 2, (yp0 + yp1) / 2, zp - 0.02)), (xp1 - xp0, yp0 - yp1, 0.04), 'grating', bevel=0.02)
  for (x_, y_) in ((xp0 + 0.05, yp0 - 0.05), (xp1 - 0.05, yp0 - 0.05), (xp0 + 0.05, yp1 + 0.05), (xp1 - 0.05, yp1 + 0.05)):
    slab(V3((x_, y_, 0.0)), V3((x_, y_, zp - 0.043)), 0.08, 0.08, (1, 0, 0), 'galv_steel')
  xl = xv + 0.3; rail_x = [(xp0 + 0.03, xl - 0.3), (xl + 0.3, xp1 - 0.03)]
  for (a_, b_) in rail_x:
    for x_ in (a_, b_): slab(V3((x_, yp1 + 0.03, zp + 0.003)), V3((x_, yp1 + 0.03, zp + 1.07)), 0.045, 0.045, (1, 0, 0), 'galv_steel')
    for hz in (0.55, 1.03): slab(V3((a_ - 0.018, yp1 + 0.03, zp + hz)), V3((b_ + 0.018, yp1 + 0.03, zp + hz)), 0.04, 0.04, (0, 1, 0), 'galv_steel')
  for x_ in (xp0 + 0.03, xp1 - 0.03):
    slab(V3((x_, yp0 - 0.03, zp + 0.003)), V3((x_, yp0 - 0.03, zp + 1.07)), 0.045, 0.045, (1, 0, 0), 'galv_steel')
    for hz in (0.55, 1.03): slab(V3((x_, yp0 - 0.03 + 0.018, zp + hz)), V3((x_, yp1 + 0.03 + 0.0225 + 0.003, zp + hz)), 0.04, 0.04, (0, 0, 1), 'galv_steel')
  for sx in (-1, 1): slab(V3((xl + sx * 0.22, yp1 - 0.05, 0.0)), V3((xl + sx * 0.22, yp1 - 0.05, zp + 1.0)), 0.06, 0.016, (0, 1, 0), 'galv_steel')
  n_ = int(zp / 0.3)
  for k in range(1, n_ + 1): bar(V3((xl - 0.187, yp1 - 0.05, k * zp / (n_ + 0.0) - 0.15)), V3((xl + 0.187, yp1 - 0.05, k * zp / (n_ + 0.0) - 0.15)), 0.013, 'galv_steel', sides=8)
  feat('ladder', 'control', V3((xl, yp1 - 0.05, (n_ // 2) * zp / n_ - 0.15)), reach_from='climb', tags=['ladder'], does='climb to the valve platform')
  # H-frame supports: concrete piers, base plates, two wide-flange columns, a wide-flange cross beam, a sliding shoe
  sh, hb = F['shoe_h'], F['beam_h']; zb = zc - R1 - sh; cy = F['col_y']
  for xs in F['support_x']:
    prism_xz([(xs + p_[0], zb - hb / 2 + p_[1]) for p_ in _hsec(F['beam_b'], hb, 0.019, 0.011)], -cy - 0.17, cy + 0.17, 'galv_steel')
    for sy in (-1, 1):
      panel(V3((xs, sy * cy, 0.2)), (0.75, 0.75, 0.4), 'crane_concrete', bevel=0.02)
      panel(V3((xs, sy * cy, 0.4 + 0.003 + 0.0125)), (0.45, 0.45, 0.025), 'galv_steel', bevel=0.02)
      c_ = prism([(xs + p_[0], sy * cy + p_[1]) for p_ in _hsec(0.3, 0.3, 0.019, 0.011)], 0.431, zb - hb - 0.003); c_.data.uv_layers.new(); log_uv(c_); finish(c_, 'galv_steel')
    _saddle(xs, zc, R1 + 0.003, 0.2, zb + 0.003, F['shoe_l'], 'galv_steel')
  # line marker post by the right of way
  slab(V3((F['marker_x'], 1.6, 0.0)), V3((F['marker_x'], 1.6, 1.2)), 0.08, 0.08, (1, 0, 0), 'galv_steel')
  panel(V3((F['marker_x'], 1.6 - 0.043, 1.0)), (0.3, 0.004, 0.36), 'marker_paint', bevel=0.02)
  USE.append(('valve', xv - 0.4, -1.0, zp)); USE.append(('climb', xl, yp1 - 0.45, 0.0)); USE.append(('inspect', F['support_x'][1], -1.6, 0.0))
  print('WORKS_PIPELINE %.3f m x %.1f mm line at %.2f m, %d supports, valve at %.1f m' % (D, t * 1000, zc, len(F['support_x']), xv))


# era VII deep-space dish (original layout): a 12 m prime-focus paraboloid on an azimuth-elevation mount. A concrete
# pedestal carries the azimuth head; two box arms on the head hold the elevation trunnions; behind the reflector a hub
# with radial backing ribs and a counterweight that balances the dish about its elevation axis; a quadripod holds the
# feed horn at the focus; a control cabinet at the pedestal's foot. Built pointing 40 deg above the horizon.
_mat('dish_panel', None, 'metal_plate', 3.0, metal=0.0, target=(0.42, 0.42, 0.41), contrast=0.25, rough=0.55)   # painted aluminium panels (honeycomb: RHO = its share)
_mat('dish_steel', None, 'metal_plate', 3.0, metal=0.0, target=(0.34, 0.34, 0.33), contrast=0.3, rough=0.5)
_mat('dish_dark', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.05, 0.05, 0.05), contrast=0.3, rough=0.45)

def dish_antenna():
  Dd, fl, zo, ze, el0 = F['dish_d'], F['focal_m'], F['vertex_off'], F['el_axis_z'], math.radians(F['el_rest_deg']); R = Dd / 2
  zp = lambda r: zo + r * r / (4 * fl)   # reflector surface, in the dish frame (Z along the beam, origin on the elevation axis)
  ME = Matrix.Translation(V3((0, 0, ze))) @ Matrix.Rotation(math.pi / 2 - el0, 4, 'Y')
  def built(fn):
    before = set(bpy.data.objects); fn(); bpy.context.view_layer.update(); new = [o for o in bpy.data.objects if o not in before]
    for o in new: o.matrix_world = ME @ o.matrix_world
    return new
  # static: footing pad (underside subdivided: settle reads vertices), pedestal, cabinet
  fo = panel(V3((0, 0, 0.3)), (6.0, 6.0, 0.6), 'crane_concrete', bevel=0.01)
  bm_ = bmesh.new(); bm_.from_mesh(fo.data); bmesh.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if e.calc_length() > 1.0], cuts=6, use_grid_fill=True); bm_.to_mesh(fo.data); bm_.free()
  zt = F['pedestal_top']
  lathe([(0.001, 0.603), (1.5, 0.603), (1.5, 0.9), (1.2, 1.1), (1.2, zt - 0.3), (1.32, zt - 0.1), (1.32, zt), (0.001, zt)], 'crane_concrete', seg=48)
  panel(V3((1.5, -1.9, 0.6 + 0.003 + 0.8)), (0.6, 0.4, 1.6), 'dish_steel', bevel=0.05)   # control cabinet
  feat('controls', 'control', V3((1.5, -2.1, 1.4)), reach_from='operate', tags=['controls'], does='point and track: the drives turn the dish to a craft and follow it across the sky')
  # azimuth head: bearing ring, deck, two box arms up to the elevation bearings
  zh = zt + 0.003; lathe([(0.001, zh), (1.45, zh), (1.45, zh + 0.45), (0.001, zh + 0.45)], 'dish_steel', seg=48)
  ya = F['arm_y']; za = zh + 0.453
  for sy in (-1, 1):
    slab(V3((0, sy * (ya + 0.1), za)), V3((0, sy * (ya + 0.1), ze + 0.3)), 0.8, 0.2, (0, 1, 0), 'dish_steel')
    annulus((0, sy * (ya + 0.253), ze), 0.001, 0.32, 0.1, 'dish_dark', seg=24, axis='y')   # bearing cap
  # the dish (all in its own frame, then turned up to the rest elevation)
  def dish_parts():
    r0 = 0.06   # the panels close over the hub (an open centre showed the hub box through the dish)
    ring_lathe([(r0 + (R - r0) * k / 24, zp(r0 + (R - r0) * k / 24)) for k in range(25)] + [(r0 + (R - r0) * k / 24, zp(r0 + (R - r0) * k / 24) - 0.05) for k in range(24, -1, -1)], 'dish_panel', seg=72)
    h = F['hub_half']; panel(V3((0, 0, (-1.2 + zo - 0.06) / 2)), (2 * h, 2 * h, zo - 0.06 + 1.2), 'dish_steel', bevel=0.03)   # hub box
    for k in range(16):   # backing ribs: top edge follows the reflector 3 mm behind it
      a = (k + 0.5) * math.pi / 8; n = 16; rr = [h + 0.003 + (R - 0.02 - h - 0.003) * i / n for i in range(n + 1)]
      dep = lambda r_: 0.373 - (r_ - rr[0]) / (rr[-1] - rr[0]) * 0.293   # deep at the hub, 8 cm at the rim (no teeth past the rim)
      pts = [(r_, zp(r_) - 0.053 - dep(r_)) for r_ in rr] + [(r_, zp(r_) - 0.053) for r_ in rr][::-1]
      o = prism_xz(pts, -0.04, 0.04, 'dish_steel'); o.matrix_world = Matrix.Rotation(a, 4, 'Z') @ o.matrix_world
    for sy in (-1, 1): annulus((0, sy * (h + 0.003 + (F['arm_y'] - 0.003 - h - 0.003) / 2), 0), 0.02, 0.18, F['arm_y'] - 0.003 - h - 0.003, 'dish_dark', seg=24, axis='y')   # trunnions
    panel(V3((0, 0, -1.5)), (1.2, 1.2, 0.594), 'crane_concrete', bevel=0.03)   # counterweight
    zf = zo + fl   # focus: feed horn (mouth toward the reflector) on a quadripod from the rim
    lathe([(0.001, zf - 0.5), (0.32, zf - 0.5), (0.18, zf + 0.1), (0.18, zf + 0.4), (0.001, zf + 0.4)], 'dish_steel', seg=24)
    for k in range(4):
      a = math.pi / 4 + k * math.pi / 2; u = V3((math.cos(a), math.sin(a), 0))
      slab(u * (R - 0.25) + V3((0, 0, zp(R - 0.25) + 0.003 + 0.04)), u * 0.3 + V3((0, 0, zf - 0.2)), 0.08, 0.08, (0, 0, 1), 'dish_steel')
  built(dish_parts)
  # movers: the elevation (dish) first so it takes its faces; the azimuth head and arms carry it round
  big = 9.0; zr = ze + 0.333; zl = 2.5; zhd = zh + 0.46   # nothing of the dish comes below zl at rest; the head stays out
  regs = [box_r((-big, -ya + 0.003, zhd), (big, ya - 0.003, ze + big)), box_r((-big, -ya + 0.003, zl), (-1.6, ya - 0.003, zhd)), box_r((1.6, -ya + 0.003, zl), (big, ya - 0.003, zhd))]
  for sy in (-1, 1):
    y0, y1 = sorted((sy * (ya - 0.003), sy * (R + 0.6)))
    regs += [box_r((-big, y0, zl), (-0.403, y1, ze + big)), box_r((0.403, y0, zl), (big, y1, ze + big)), box_r((-0.403, y0, zr), (0.403, y1, ze + big))]
  mover('elevation', 'rotate', (0, 1, 0), V3((0, 0, ze)), regs, 'operate', reach_from='operate', range_deg=[-50, 25], journal_r=0.18, parent='azimuth')
  mover('azimuth', 'rotate', (0, 0, 1), V3((0, 0, zt)), [cyl_r((0, 0, zt + 0.0015), (0, 0, ze + big), big)], 'operate', reach_from='operate', range_deg=[-180, 180], journal_r=1.25)
  USE.append(('operate', 1.5, -2.6, 0.6)); USE.append(('service', -1.8, -1.8, 0.6))
  print('WORKS_DISH %.0f m f/D %.2f, elevation axis %.1f m, rest elevation %.0f deg' % (Dd, fl / Dd, ze, F['el_rest_deg']))


# era V workshop line shaft (original layout): an electric motor on the floor drives, by a flat leather belt, a line
# shaft hung from a steel beam on two cast-iron columns; pulleys on the shaft belt down to a lathe (stepped cone
# pulley between its headstock standards, chuck, work, tailstock) and a double-ended grinding stand. Each belt is two
# straight strands tangent to its pulleys; each pulley turns as fast as the belt allows (rig couple 'belt').
_mat('shop_iron', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.05, 0.06, 0.055), contrast=0.4, rough=0.5)   # machinery paint, dark green-black
_mat('shop_steel', None, 'metal_plate', 6.0, metal=1.0, target=(0.4, 0.4, 0.4), contrast=0.2, rough=0.35)
_mat('belt_leather', None, 'brown_mud_02', 3.0, target=(0.12, 0.065, 0.035), contrast=0.4, rough=0.6)
_mat('grind_stone', None, 'rock_boulder_dry', 4.0, target=(0.3, 0.28, 0.25), contrast=0.5)
_mat('pulley_iron', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.05, 0.06, 0.055), contrast=0.4, rough=0.5)   # rim + arms + hub of a cast pulley built as a solid drum: RHO = its metal share (~1/7)
_mat('shop_hollow', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.05, 0.06, 0.055), contrast=0.4, rough=0.5)   # cored castings built solid: RHO = their metal share

def _ring_x(c, loop, mat, seg=40):
  """a solid of revolution about the x axis through c from a closed (r, x-offset) loop (stepped cone pulleys)"""
  o = ring_lathe([(r_, z_) for r_, z_ in loop], mat, seg=seg); o.matrix_world = Matrix.Translation(V3(c)) @ Matrix.Rotation(math.pi / 2, 4, 'Y'); return o

def _belt(xp, c1, r1, c2, r2, w, t=0.008):
  """an open flat belt in the plane x = xp between pulley circles c1 (y, z) r1 and c2 r2: its two straight strands"""
  c1, c2 = mathutils.Vector(c1), mathutils.Vector(c2); d = c2 - c1; L = d.length; u = d / L; n = mathutils.Vector((-u.y, u.x)); k = (r1 - r2) / L
  for sg in (-1, 1):
    nv = u * k + n * sg * math.sqrt(max(0.0, 1 - k * k)); off = nv * (t / 2 + 0.002)
    a, b = c1 + nv * r1 + off, c2 + nv * r2 + off
    slab(V3((xp, a.x, a.y)), V3((xp, b.x, b.y)), w, t, (0, nv.x, nv.y), 'belt_leather')
  return math.pi - 2 * math.asin(min(1.0, abs(r2 - r1) / L)), L   # wrap on the smaller pulley, centre distance

def line_shaft():
  zs, rs = F['shaft_z'], F['shaft_d'] / 2; hx = F['hanger_x']; x0s, x1s = F['shaft_x']
  # columns and beam
  for xc in (0.2, 5.8):
    lathe([(0.001, 0.0), (0.2, 0.0), (0.2, 0.05), (0.11, 0.09), (0.09, 0.3), (0.09, 3.45), (0.15, 3.55), (0.15, 3.6), (0.001, 3.6)], 'shop_hollow', seg=24, c=(xc, 0.0))   # hollow cast column
  prism_yz([(p_[0], 3.753 + p_[1]) for p_ in _hsec(0.15, 0.3, 0.014, 0.009)], 0.05, 5.95, 'shop_iron')
  # hangers: plate down from the beam to a bored bearing box
  for xh in hx:
    slab(V3((xh, 0, zs + 0.103)), V3((xh, 0, 3.6)), 0.12, 0.03, (1, 0, 0), 'shop_iron')
    bore(panel(V3((xh, 0, zs)), (0.16, 0.22, 0.2), 'shop_iron', bevel=0.05), (xh - 0.1, 0, zs), (xh + 0.1, 0, zs), rs + 0.005)
  # line shaft and its pulleys
  annulus(((x0s + x1s) / 2, 0, zs), 0.004, rs, x1s - x0s, 'shop_steel', seg=20, axis='x')
  PL = F['pulleys']   # name: [x, r, w]
  for nm, (xp, rp, wp) in PL.items(): annulus((xp, 0, zs), rs + 0.002, rp, wp, 'pulley_iron', seg=48, axis='x')
  regs = [cyl_r((x0s - 0.01, 0, zs), (x1s + 0.01, 0, zs), rs + 0.002)] + [cyl_r((xp - wp / 2 - 0.001, 0, zs), (xp + wp / 2 + 0.001, 0, zs), rp + 0.003) for (xp, rp, wp) in PL.values()]
  # motor on the floor, its pulley in line with the drive pulley
  ym, zm, rm = F['motor_y'], 0.4, F['motor_r']; xd = PL['drive'][0]
  annulus((xd - 0.36, ym, zm), 0.004, 0.26, 0.5, 'shop_hollow', seg=32, axis='x')   # frame (stator, windings inside: RHO ~1/5 of iron)
  for sy in (-1, 1): panel(V3((xd - 0.36, ym + sy * 0.15, 0.065)), (0.5, 0.08, 0.13), 'shop_iron', bevel=0.05)   # feet
  annulus((xd - 0.0635, ym, zm), 0.004, 0.025, 0.087, 'shop_steel', seg=16, axis='x')   # rotor shaft end
  annulus((xd, ym, zm), 0.027, rm, 0.12, 'pulley_iron', seg=32, axis='x')
  mover('motor', 'rotate', (1, 0, 0), V3((xd, ym, zm)), [cyl_r((xd - 0.108, ym, zm), (xd + 0.061, ym, zm), rm + 0.003)], 'start', reach_from='start', journal_r=0.025)
  th_m, C_m = _belt(xd, (ym, zm), rm, (0.0, zs), PL['drive'][1], PL['drive'][2] - 0.02)
  mover('line_shaft', 'rotate', (1, 0, 0), V3((x0s, 0, zs)), regs, 'start', reach_from='start', journal_r=rs + 0.005,
        couple={'to': 'motor', 'kind': 'belt', 'ratio': rm / PL['drive'][1], 'r_from': rm, 'r_to': PL['drive'][1]})
  # lathe: legs, bed, two bored headstock standards with the stepped cone pulley between, chuck and work, tailstock
  yl, zc = F['lathe_y'], F['lathe_z']; xl = PL['lathe'][0]; steps = F['cone_r']; cw = F['cone_w']; xc0 = xl - cw / 2 - cw * (len(steps) - 1)
  for xg in (xc0 - 0.35, xc0 + 1.55): panel(V3((xg, yl, 0.4485)), (0.12, 0.42, 0.897), 'shop_hollow', bevel=0.05)
  for sy in (-1, 1): slab(V3((xc0 - 0.45, yl + sy * 0.11, 0.93)), V3((xc0 + 1.65, yl + sy * 0.11, 0.93)), 0.07, 0.06, (0, 0, 1), 'shop_iron')
  for xs_ in (xc0 - 0.08, xc0 + cw * len(steps) + 0.08):
    bore(panel(V3((xs_, yl, (0.963 + zc + 0.12) / 2)), (0.04, 0.3, zc + 0.12 - 0.963), 'shop_iron', bevel=0.05), (xs_ - 0.03, yl, zc), (xs_ + 0.03, yl, zc), 0.033)
  loop = [(0.033, 0.0)] + sum(([(r_, cw * i), (r_, cw * (i + 1))] for i, r_ in enumerate(steps)), []) + [(0.033, cw * len(steps))]
  _ring_x((xc0, yl, zc), loop[::-1], 'shop_iron')
  xsp1 = xc0 + cw * len(steps) + 0.3; annulus(((xc0 - 0.13 + xsp1) / 2, yl, zc), 0.004, 0.03, xsp1 - (xc0 - 0.13), 'shop_steel', seg=16, axis='x')   # spindle
  annulus((xsp1 + 0.035, yl, zc), 0.032, 0.1, 0.07, 'shop_steel', seg=32, axis='x')   # chuck
  xw1 = xsp1 + 0.72; annulus(((xsp1 + 0.07 + xw1) / 2, yl, zc), 0.004, F['work_d'] / 2, xw1 - xsp1 - 0.07, 'shop_steel', seg=24, axis='x')   # the work
  panel(V3((xw1 + 0.003 + 0.16, yl, (0.963 + zc + 0.07) / 2)), (0.32, 0.22, zc + 0.07 - 0.963), 'shop_hollow', bevel=0.05)   # tailstock
  panel(V3((xsp1 + 0.35, yl - 0.02, 0.963 + 0.06)), (0.24, 0.36, 0.12), 'shop_iron', bevel=0.05)   # carriage
  annulus((xsp1 + 0.35, yl - 0.2 - 0.003 - 0.01, 1.02), 0.005, 0.07, 0.02, 'shop_steel', seg=20, axis='y')   # carriage handwheel
  feat('lathe', 'control', V3((xsp1 + 0.35, yl - 0.22, 1.02)), reach_from='turn', tags=['lathe'], does='turn metal: wind the carriage along the work')
  rc = steps[-1]; xcb = xc0 + cw * (len(steps) - 0.5)
  _belt(xl, (0.0, zs), PL['lathe'][1], (yl, zc), rc, PL['lathe'][2] - 0.02)
  mover('lathe_spindle', 'rotate', (1, 0, 0), V3((xc0, yl, zc)), [cyl_r((xc0 - 0.131, yl, zc), (xc0 - 0.111, yl, zc), 0.031), cyl_r((xc0 - 0.049, yl, zc), (xc0 + cw * len(steps) + 0.049, yl, zc), rc + 0.003),
        cyl_r((xc0 + cw * len(steps) + 0.111, yl, zc), (xsp1 - 0.0005, yl, zc), 0.031), cyl_r((xsp1 - 0.0005, yl, zc), (xsp1 + 0.071, yl, zc), 0.103),
        cyl_r((xsp1 + 0.071, yl, zc), (xw1 + 0.001, yl, zc), F['work_d'] / 2 + 0.003)], 'turn', reach_from='turn', journal_r=0.033,
        couple={'to': 'line_shaft', 'kind': 'belt', 'ratio': PL['lathe'][1] / rc, 'r_from': PL['lathe'][1], 'r_to': rc})
  # grinding stand: pedestal, two bored bearing blocks, the pulley between, a wheel at each end
  xg, yg, zg, rg, rw = PL['grinder'][0], F['grinder_y'], F['grinder_z'], F['grinder_pulley_r'], F['wheel_r']
  lathe([(0.001, 0.0), (0.22, 0.0), (0.22, 0.05), (0.08, 0.12), (0.07, zg - 0.22), (0.001, zg - 0.22)], 'shop_hollow', seg=24, c=(xg, yg))
  panel(V3((xg, yg, zg - 0.202)), (0.44, 0.16, 0.03), 'shop_iron', bevel=0.05)
  for xb in (xg - 0.12, xg + 0.12): bore(panel(V3((xb, yg, (zg - 0.184 + zg + 0.06) / 2)), (0.06, 0.12, zg + 0.06 - (zg - 0.184)), 'shop_iron', bevel=0.05), (xb - 0.04, yg, zg), (xb + 0.04, yg, zg), 0.022)
  annulus((xg, yg, zg), 0.004, 0.019, 0.62, 'shop_steel', seg=16, axis='x')
  annulus((xg, yg, zg), 0.021, rg, 0.06, 'pulley_iron', seg=24, axis='x')
  for sx in (-1, 1): annulus((xg + sx * 0.26, yg, zg), 0.021, rw, 0.04, 'grind_stone', seg=40, axis='x')
  for sx in (-1, 1): slab(V3((xg + sx * 0.26, yg - rw - 0.06, zg - 0.12)), V3((xg + sx * 0.26, yg - rw - 0.06, zg - 0.01)), 0.06, 0.012, (0, 1, 0), 'shop_iron')   # tool rests
  feat('grinder', 'control', V3((xg + 0.26, yg - rw - 0.06, zg - 0.01)), reach_from='grind', tags=['grinder'], does='grind and sharpen tools on the wheels')
  _belt(xg, (0.0, zs), PL['grinder'][1], (yg, zg), rg, PL['grinder'][2] - 0.02)
  mover('grinder', 'rotate', (1, 0, 0), V3((xg, yg, zg)), [cyl_r((xg - 0.311, yg, zg), (xg - 0.161, yg, zg), rw + 0.003), cyl_r((xg - 0.079, yg, zg), (xg + 0.079, yg, zg), rg + 0.003),
        cyl_r((xg + 0.161, yg, zg), (xg + 0.311, yg, zg), rw + 0.003)], 'grind', reach_from='grind', journal_r=0.022,
        couple={'to': 'line_shaft', 'kind': 'belt', 'ratio': PL['grinder'][1] / rg, 'r_from': PL['grinder'][1], 'r_to': rg})
  # switch on the near column
  panel(V3((0.2, -0.09 - 0.003 - 0.06, 1.4)), (0.18, 0.12, 0.26), 'shop_iron', bevel=0.05)
  feat('switch', 'control', V3((0.2, -0.22, 1.4)), reach_from='start', tags=['switch'], does='start and stop the motor, and with it the whole line')
  USE.append(('start', 0.5, -0.8, 0.0)); USE.append(('turn', xsp1 + 0.35, yl - 0.6, 0.0)); USE.append(('grind', xg + 0.26, yg - 0.5, 0.0))
  print('WORKS_LINESHAFT shaft %.0f mm at %.2f m, motor belt wrap %.0f deg over %.2f m' % (F['shaft_d'] * 1000, zs, math.degrees(th_m), C_m))


# era VI robot cell (original design): a six-axis-style industrial arm (base turn, shoulder, elbow, wrist bend, tool
# turn: five driven joints) on a steel pedestal bolted to the floor picks totes off a belt conveyor and stacks them on a
# pallet, inside a welded-mesh guard fence whose gate is locked shut while the arm can move. The arm's housings are
# side-by-side discs on each joint axis (like real cast arms: each link beside the one it turns on, never through it).
_mat('robot_paint', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.05, 0.085, 0.15), contrast=0.2, rough=0.35)   # cast housings, slate blue paint: built solid, RHO = cored casting share
_mat('robot_dark', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.4)    # servo motors, gripper
_mat('fence_yellow', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.45, 0.32, 0.02), contrast=0.3, rough=0.45)  # hollow posts and frames
_mat('fence_mesh', None, 'metal_plate', 8.0, metal=0.0, target=(0.025, 0.025, 0.025), contrast=0.3, rough=0.5)       # black powder-coated welded wire
_mat('conv_belt', None, 'brown_mud_02', 6.0, target=(0.025, 0.025, 0.025), contrast=0.4, rough=0.7)                   # rubber belt
_mat('tote_plastic', None, 'metal_plate', 4.0, metal=0.0, target=(0.08, 0.13, 0.1), contrast=0.2, rough=0.55)        # moulded plastic tote, built solid: RHO = wall share
_mat('ped_hollow', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.06, 0.07, 0.065), contrast=0.4, rough=0.45)   # steel tube pedestal built solid: RHO = wall share
_mat('conv_frame', None, 'metal_plate', 2.0, metal=1.0, target=(0.36, 0.36, 0.35), contrast=0.3, rough=0.55)   # galvanised channel, built solid
_mat('drum_steel', None, 'metal_plate', 6.0, metal=1.0, target=(0.4, 0.4, 0.4), contrast=0.2, rough=0.35)   # tube drums
_mat('cab_paint', None, 'metal_plate', 3.0, metal=0.0, target=(0.45, 0.45, 0.43), contrast=0.2, rough=0.45)          # controller cabinet, hollow

def _mesh_grid(a, b, z0, z1, pitch, wire, mat):
  """welded wire mesh in the vertical plane from a to b (x, y) between z0 and z1: verticals on one side of the plane,
  horizontals on the other (4 mm apart, never through each other), all one object"""
  a, b = V3((a[0], a[1], 0)), V3((b[0], b[1], 0)); u = (b - a); L = u.length; u /= L; n = V3((-u.y, u.x, 0)); bm = bmesh.new()
  def box(c, du, dn, dz):
    vs = [bm.verts.new(c + u * (i * du / 2) + n * (j * dn / 2) + V3((0, 0, k * dz / 2))) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)): bm.faces.new([vs[q] for q in f])
  nv = max(1, int(L / pitch)); off = (L - (nv - 1) * pitch) / 2
  for i in range(nv): box(a + u * (off + i * pitch) + n * (-wire) + V3((0, 0, (z0 + z1) / 2)), wire, wire, z1 - z0)
  nh = max(1, int((z1 - z0) / pitch)); offz = (z1 - z0 - (nh - 1) * pitch) / 2
  for k in range(nh): box(a + u * (L / 2) + n * wire + V3((0, 0, z0 + offz + k * pitch)), L, wire, wire)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('mesh_grid'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('mesh_grid', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def _guard_panel(a, b, z0, z1):
  """one fence panel between two post faces: a yellow frame (4 bars, 3 mm apart) and the mesh inside it"""
  a, b = V3((a[0], a[1], 0)), V3((b[0], b[1], 0)); u = (b - a).normalized(); n = (-u.y, u.x, 0); fw = 0.03
  slab(a + V3((0, 0, z0 + fw / 2)), b + V3((0, 0, z0 + fw / 2)), 0.02, fw, (0, 0, 1), 'fence_yellow')
  slab(a + V3((0, 0, z1 - fw / 2)), b + V3((0, 0, z1 - fw / 2)), 0.02, fw, (0, 0, 1), 'fence_yellow')
  for p_ in (a + u * (fw / 2), b - u * (fw / 2)): slab(p_ + V3((0, 0, z0 + fw + 0.003)), p_ + V3((0, 0, z1 - fw - 0.003)), fw, 0.02, n, 'fence_yellow')
  _mesh_grid(a + u * (fw + 0.003 + 0.002), b - u * (fw + 0.003 + 0.002), z0 + fw + 0.003 + 0.002, z1 - fw - 0.003 - 0.002, F['mesh_pitch'], F['mesh_wire'], 'fence_mesh')

def robot_cell():
  sx, zs, L1, L2 = F['shoulder_x'], F['shoulder_z'], F['upper_l'], F['fore_l']; ze = zs + L1; xw = sx + L2; yw = F['wrist_y']
  # floor plate with its anchor bolts, steel pedestal, the arm's fixed base
  panel(V3((0, 0, 0.015)), (0.8, 0.8, 0.03), 'valve_paint', bevel=0.05)
  for sx_ in (-1, 1):
    for sy_ in (-1, 1): annulus((sx_ * F['bolt_half'], sy_ * F['bolt_half'], 0.043), 0.004, 0.022, 0.02, 'shop_steel', seg=12, axis='z')
  rp = F['pedestal_r']; lathe([(0.001, 0.033), (0.3, 0.033), (0.3, 0.06), (rp, 0.09), (rp, 0.41), (0.3, 0.44), (0.3, 0.45), (0.001, 0.45)], 'ped_hollow', seg=40)
  lathe([(0.001, 0.453), (0.28, 0.453), (0.28, 0.6), (0.25, 0.75), (0.001, 0.75)], 'robot_paint', seg=40)
  # turret (joint 1) with the shoulder housing and its motor on one side
  lathe([(0.001, 0.753), (0.26, 0.753), (0.26, 0.95), (0.001, 0.95)], 'robot_paint', seg=40)
  annulus((sx, -0.203, zs), 0.004, 0.16, 0.16, 'robot_paint', seg=40, axis='y')
  annulus((sx, -0.37, zs), 0.004, 0.09, 0.168, 'robot_dark', seg=32, axis='y')
  # upper arm (joint 2): shoulder disc, box body, elbow disc
  annulus((sx, -0.01, zs), 0.004, 0.15, 0.22, 'robot_paint', seg=40, axis='y')
  panel(V3((sx, -0.01, (zs + 0.153 + ze - 0.123) / 2)), (0.2, 0.18, ze - 0.123 - zs - 0.153), 'robot_paint', bevel=0.08)
  annulus((sx, -0.01, ze), 0.004, 0.12, 0.22, 'robot_paint', seg=40, axis='y')
  # forearm (joint 3): elbow disc beside the upper arm's, tube out to the wrist housing, motor box behind
  yf = 0.193; annulus((sx, yf, ze), 0.004, 0.12, 0.18, 'robot_paint', seg=40, axis='y')
  annulus(((sx + 0.123 + xw - 0.068) / 2, yf, ze), 0.004, 0.07, xw - 0.068 - sx - 0.123, 'robot_paint', seg=32, axis='x')
  annulus((xw, yf, ze), 0.004, 0.065, 0.14, 'robot_paint', seg=32, axis='y')
  panel(V3((sx - 0.273, yf, ze)), (0.3, 0.16, 0.16), 'robot_dark', bevel=0.08)
  # wrist (joint 5): disc beside the forearm's, housing down to the tool flange
  annulus((xw, yw, ze), 0.004, 0.055, 0.1, 'robot_paint', seg=32, axis='y')
  lathe([(0.001, ze - 0.25), (0.045, ze - 0.25), (0.045, ze - 0.058), (0.001, ze - 0.058)], 'robot_paint', seg=24, c=(xw, yw))
  # tool flange (joint 6) and a two-finger gripper
  lathe([(0.001, ze - 0.283), (0.05, ze - 0.283), (0.05, ze - 0.253), (0.001, ze - 0.253)], 'shop_steel', seg=24, c=(xw, yw))
  panel(V3((xw, yw, ze - 0.316)), (0.16, 0.08, 0.06), 'robot_dark', bevel=0.08)
  for sg in (-1, 1): panel(V3((xw + sg * 0.05, yw, ze - 0.349 - 0.045)), (0.02, 0.05, 0.09), 'shop_steel', bevel=0.1)
  # joints: innermost first (each takes the faces in its regions before its parents)
  mover('tool', 'rotate', (0, 0, 1), V3((xw, yw, ze)), [cyl_r((xw, yw, ze - 0.45), (xw, yw, ze - 0.2515), 0.1)], 'cell', reach_from='cell', range_deg=[-180, 180], journal_r=0.02, parent='wrist')
  mover('wrist', 'rotate', (0, 1, 0), V3((xw, yw, ze)), [cyl_r((xw, yw - 0.051, ze), (xw, yw + 0.051, ze), 0.057), cyl_r((xw, yw, ze - 0.2515), (xw, yw, ze - 0.056), 0.048)], 'cell', reach_from='cell',
        range_deg=[-110, 110], journal_r=0.02, parent='forearm')
  mover('forearm', 'rotate', (0, 1, 0), V3((sx, yf, ze)), [box_r((sx - 0.43, yf - 0.091, ze - 0.125), (xw + 0.07, yf + 0.091, ze + 0.125))], 'cell', reach_from='cell', range_deg=F['j3_range'], journal_r=0.04, parent='upper_arm')
  mover('upper_arm', 'rotate', (0, 1, 0), V3((sx, -0.01, zs)), [box_r((sx - 0.16, -0.121, zs - 0.16), (sx + 0.16, 0.101, ze + 0.125))], 'cell', reach_from='cell', range_deg=F['j2_range'], journal_r=0.05, parent='turret')
  mover('turret', 'rotate', (0, 0, 1), V3((0, 0, 0.753)), [cyl_r((0, 0, 0.7515), (0, 0, 0.951), 0.262), box_r((sx - 0.17, -0.46, zs - 0.17), (sx + 0.17, -0.12, zs + 0.17))], 'cell', reach_from='cell',
        range_deg=[-170, 170], journal_r=0.1)
  # belt conveyor bringing totes in (static frame, driven head drum, tail drum turned by the belt)
  yc, zt, xa, xb = F['conv_y'], 0.8, F['conv_x'][0], F['conv_x'][1]; rd = 0.06
  for sg in (-1, 1):
    slab(V3((xa - 0.1, yc + sg * 0.29, zt + 0.02)), V3((xb + 0.1, yc + sg * 0.29, zt + 0.02)), 0.08, 0.04, (0, 1, 0), 'conv_frame')
    for xl_ in (xa + 0.15, (xa + xb) / 2, xb - 0.15): panel(V3((xl_, yc + sg * 0.29, (zt - 0.023) / 2)), (0.05, 0.05, zt - 0.023), 'conv_frame', bevel=0.05)
    for xd_ in (xa, xb): panel(V3((xd_, yc + sg * 0.333, zt)), (0.08, 0.04, 0.08), 'shop_iron', bevel=0.05)
  for xl_ in (xa + 0.15, xb - 0.15): slab(V3((xl_, yc - 0.262, 0.3)), V3((xl_, yc + 0.262, 0.3)), 0.04, 0.04, (0, 0, 1), 'conv_frame')
  for xd_ in (xa, xb): annulus((xd_, yc, zt), 0.004, rd, 0.5, 'drum_steel', seg=32, axis='y')
  annulus((xb, yc - 0.456, zt), 0.004, 0.07, 0.2, 'robot_dark', seg=24, axis='y')   # gear motor on the head drum
  for zb_, sg in ((zt + rd + 0.007, 1), (zt - rd - 0.007, -1)): slab(V3((xa, yc, zb_)), V3((xb, yc, zb_)), 0.48, 0.008, (0, 0, 1), 'conv_belt')
  zbelt = zt + rd + 0.011
  for xt_ in F['tote_x']: panel(V3((xt_, yc, zbelt + 0.003 + 0.125)), (0.4, 0.3, 0.25), 'tote_plastic', bevel=0.04)
  mover('conveyor', 'rotate', (0, 1, 0), V3((xb, yc, zt)), [cyl_r((xb, yc - 0.251, zt), (xb, yc + 0.251, zt), rd + 0.002)], 'cell', reach_from='cell', journal_r=0.02)
  mover('tail_drum', 'rotate', (0, 1, 0), V3((xa, yc, zt)), [cyl_r((xa, yc - 0.251, zt), (xa, yc + 0.251, zt), rd + 0.002)], 'cell', reach_from='cell', journal_r=0.02,
        couple={'to': 'conveyor', 'kind': 'belt', 'ratio': 1.0, 'r_from': rd, 'r_to': rd})
  # pallet (bottom boards, blocks, stringer boards, top deck) with totes already stacked on it
  pxc, pyc = F['pallet_xy']
  for dy in (-0.35, 0.0, 0.35): slab(V3((pxc - 0.6, pyc + dy, 0.011)), V3((pxc + 0.6, pyc + dy, 0.011)), 0.1, 0.022, (0, 0, 1), 'pine')
  for dy in (-0.35, 0.0, 0.35):
    for dx in (-0.55, 0.0, 0.55): panel(V3((pxc + dx, pyc + dy, 0.025 + 0.039)), (0.1, 0.1, 0.078), 'pine', bevel=0.05)
    slab(V3((pxc - 0.6, pyc + dy, 0.106 + 0.011)), V3((pxc + 0.6, pyc + dy, 0.106 + 0.011)), 0.1, 0.022, (0, 0, 1), 'pine')
  for dy in (-0.35, -0.175, 0.0, 0.175, 0.35): slab(V3((pxc - 0.6, pyc + dy, 0.131 + 0.011)), V3((pxc + 0.6, pyc + dy, 0.131 + 0.011)), 0.1, 0.022, (0, 0, 1), 'pine')
  for dx in (-0.4, 0.4): panel(V3((pxc + dx, pyc, 0.156 + 0.125)), (0.3, 0.4, 0.25), 'tote_plastic', bevel=0.04)
  # guard fence: posts on foot plates, mesh panels between, a hinged gate on the operator's side
  H, fh = F['fence_half'], F['fence_h']; gy = F['gate_half']
  posts = []
  for k in (-1, 1):
    posts += [(k * H, y_) for y_ in (-H, -H / 3, H / 3, H)] if k < 0 else [(H, y_) for y_ in (-H, -H / 2, -gy - 0.03, gy + 0.03, H / 2, H)]
    posts += [(x_, k * H) for x_ in (-H / 3, H / 3)]
  for (px, py) in posts:
    panel(V3((px, py, 0.005)), (0.16, 0.16, 0.01), 'fence_yellow', bevel=0.05); panel(V3((px, py, 0.013 + (fh - 0.013) / 2)), (0.06, 0.06, fh - 0.013), 'fence_yellow', bevel=0.05)
  gap = 0.033
  for k in (-1, 1):
    ys = sorted(set(p[1] for p in posts if abs(p[0] - k * H) < 1e-6))
    for y0, y1 in zip(ys, ys[1:]):
      if k > 0 and abs(y0 + gy + 0.03) < 1e-6: continue   # the gate opening
      _guard_panel((k * H, y0 + gap), (k * H, y1 - gap), 0.18, fh - 0.05)
    xs = sorted(set(p[0] for p in posts if abs(p[1] - k * H) < 1e-6))
    for x0, x1 in zip(xs, xs[1:]): _guard_panel((x0 + gap, k * H), (x1 - gap, k * H), 0.18, fh - 0.05)
  _guard_panel((H, -gy + 0.003), (H, gy - 0.003), 0.18, fh - 0.05)   # gate leaf: hinged on the outer face of its post line
  panel(V3((H + 0.03 + 0.003 + 0.03, gy + 0.03, 1.1)), (0.06, 0.04, 0.12), 'robot_dark', bevel=0.08)   # interlock with guard locking on the latch post
  feat('gate_lock', 'control', V3((H + 0.093, gy + 0.03, 1.1)), reach_from='gate', tags=['gate', 'lock'], does='request entry: the gate stays locked until the arm has stopped, then opens')
  mover('gate', 'rotate', (0, 0, 1), V3((H + 0.015, -gy, 0.0)), [box_r((H - 0.02, -gy + 0.001, 0.17), (H + 0.02, gy - 0.001, fh - 0.04))], 'gate', reach_from='gate', range_deg=[-100, 0], journal_r=0.01)
  # controller cabinet outside the fence, teach pendant hung on it
  cx, cy = F['cab_xy']; panel(V3((cx, cy, 0.6)), (0.5, 0.6, 1.2), 'cab_paint', bevel=0.02)
  panel(V3((cx + 0.25 + 0.003 + 0.02, cy, 1.0)), (0.04, 0.3, 0.2), 'robot_dark', bevel=0.1)
  feat('controls', 'control', V3((cx + 0.293, cy, 1.0)), reach_from='cell', tags=['pendant', 'controls'], does='teach and run the arm: jog each joint, record the pick and place points, start the cycle')
  feat('estop', 'control', V3((cx + 0.25, cy + 0.2, 1.15)), reach_from='cell', tags=['estop'], does='emergency stop: brakes every joint')
  USE.append(('cell', cx + 0.75, cy, 0.0)); USE.append(('gate', H + 0.5, 0.0, 0.0)); USE.append(('service', 1.3, 0.0, 0.0))
  print('WORKS_ROBOT reach to wrist %.2f m, tool tip %.2f m, fence at %.2f m' % (sx + L1 + L2, sx + L1 + L2 + F['tool_l'], H))


# era VII launch pad (original design): a concrete pad with a launch table on four columns over a split flame deflector,
# and beside it a square lattice service tower (legs, girts, zigzag diagonals in planes just outside the legs, a
# grating platform at every level, lightning mast) with two swing arms on vertical hinge pins: the crew access arm with
# its white room at the tip, and the umbilical arm lower down. Both rest swung back along the tower face and swing 90
# degrees out to the rocket's skin. No rocket here (the space pipeline builds those): the rocket is an envelope in the
# spec that the tower and the retracted arms keep clear of, and the swung-out arms reach.
_mat('pad_concrete', None, 'rock_boulder_dry', 1.2, target=(0.3, 0.29, 0.27), contrast=0.4)
_mat('flame_concrete', None, 'rock_boulder_dry', 1.5, target=(0.12, 0.11, 0.1), contrast=0.6)   # scorched refractory concrete
_mat('tower_paint', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.26, 0.055, 0.03), contrast=0.35, rough=0.5)   # red-painted box members, built solid
_mat('arm_paint', None, 'metal_plate', 3.0, metal=0.0, target=(0.5, 0.5, 0.48), contrast=0.25, rough=0.45)   # enclosed arm corridors: clad, hollow
_mat('table_steel', None, 'metal_plate', 2.0, metal=0.0, target=(0.1, 0.1, 0.1), contrast=0.35, rough=0.5)   # box-girder launch table, scorched dark

def launch_tower():
  zp = F['pad_t']; xt, B, Ht, dz = F['tower_x'], F['tower_b'], F['tower_h'], F['level_dz']; Bh = B / 2; lh = F['leg_b'] / 2
  # pad (underside subdivided: settle reads its vertices)
  px0, px1, py = F['pad_x'][0], F['pad_x'][1], F['pad_half_y']
  fo = panel(V3(((px0 + px1) / 2, 0, zp / 2)), (px1 - px0, 2 * py, zp), 'pad_concrete', bevel=0.01)
  bm_ = bmesh.new(); bm_.from_mesh(fo.data); bmesh.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if e.calc_length() > 1.0], cuts=8, use_grid_fill=True); bm_.to_mesh(fo.data); bm_.free()
  z0 = zp + 0.003
  # launch table: box-girder ring on four columns, hold-down clamps, split deflector under the hole
  zr0, zr1 = F['table_z'] - F['table_t'], F['table_z']; R0, R1 = F['hole_r'], F['table_r']
  annulus((0, 0, (zr0 + zr1) / 2), R0, R1, zr1 - zr0, 'table_steel', seg=64, axis='z')
  cc = F['col_xy']
  for sx_ in (-1, 1):
    for sy_ in (-1, 1): panel(V3((sx_ * cc, sy_ * cc, (z0 + zr0 - 0.003) / 2)), (1.0, 1.0, zr0 - 0.003 - z0), 'pad_concrete', bevel=0.02)
  for k in range(4):
    a = k * math.pi / 2 + math.pi / 4; rc = (R0 + R1) / 2; panel(V3((rc * math.cos(a), rc * math.sin(a), zr1 + 0.003 + 0.4)), (0.5, 0.5, 0.8), 'table_steel', yaw=a, bevel=0.05)
  dw = F['deflector_w']; prism_yz([(-2.8, z0), (2.8, z0), (0.0, F['deflector_h'])], -dw / 2, dw / 2, 'flame_concrete')
  # tower: legs, girts at every level, zigzag diagonals in planes just outside the legs, grating platforms
  C = [V3((xt + sx_ * Bh, sy_ * Bh, 0)) for sx_, sy_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
  for c in C: panel(V3((c.x, c.y, (z0 + Ht) / 2)), (2 * lh, 2 * lh, Ht - z0), 'tower_paint', bevel=0.02)
  levels = [zp + dz * (k + 1) for k in range(int((Ht - zp) / dz + 1e-6))]
  for i in range(4):
    a, b = C[i], C[(i + 1) % 4]; u = (b - a).normalized(); n = V3((u.y, -u.x, 0))   # outward normal (corners run anticlockwise)
    for zl in levels: slab(V3((a.x, a.y, zl)) + u * (lh + 0.003), V3((b.x, b.y, zl)) - u * (lh + 0.003), 0.3, 2 * lh, n, 'tower_paint')
    off = n * (lh + 0.003 + 0.075)
    for k, zl in enumerate([zp] + levels[:-1]):
      p, q = (a, b) if (k + i) % 2 == 0 else (b, a)
      slab(V3((p.x, p.y, zl + 0.25)) + off + (q - p).normalized() * 0.1, V3((q.x, q.y, zl + dz - 0.25)) + off - (q - p).normalized() * 0.1, 0.15, 0.15, n, 'tower_paint')
  for zl in levels: panel(V3((xt, 0, zl + 0.15 + 0.003 + 0.05)), (B - 2 * lh - 0.006, B - 2 * lh - 0.006, 0.1), 'grating', bevel=0.05)
  lathe([(0.001, Ht + 0.003), (0.3, Ht + 0.003), (0.06, Ht + F['mast_h']), (0.001, Ht + F['mast_h'])], 'galv_steel', seg=16, c=(xt, 0.0))
  # swing arms: hinge pin (turns with the arm) between brackets off the rocket-side girts, collar, corridor, tip
  xf = xt - Bh   # rocket-side face (leg centre plane)
  def arm(name, yh, zlo, sense, w, h, L, tip, tipw):
    xh = xf - F['hinge_off']; za, zb = zlo, zlo + h   # arm from za to zb
    lv = [z_ for z_ in levels if z_ <= za - 0.2][-1], [z_ for z_ in levels if z_ >= zb + 0.2][0]
    lathe([(0.001, lv[0] - 0.15), (0.12, lv[0] - 0.15), (0.12, lv[1] + 0.15), (0.001, lv[1] + 0.15)], 'tower_paint', seg=24, c=(xh, yh))
    for zl in lv: slab(V3((xh + 0.123, yh, zl)), V3((xf - lh - 0.003, yh, zl)), 0.25, 0.25, (0, 1, 0), 'tower_paint')
    annulus((xh, yh, (za + zb) / 2), 0.123, 0.2, h, 'arm_paint', seg=24, axis='z')
    s = sense   # +1: rests along +y and swings +90; -1: rests along -y and swings -90
    y0, y1 = yh + s * 0.203, yh + s * (0.203 + L)
    panel(V3((xh - 0.05 - w / 2, (y0 + y1) / 2, (za + zb) / 2)), (w, abs(y1 - y0), h), 'arm_paint', bevel=0.03)
    if tip:
      t0, t1 = y1 + s * 0.003, y1 + s * (0.003 + tip); panel(V3((xh - 0.05 - tipw / 2, (t0 + t1) / 2, (za + zb) / 2 + 0.1)), (tipw, tip, h + 0.2), 'arm_paint', bevel=0.03); yend = t1
    else:
      yend = y1
    ylo, yhi = sorted((yh + s * 0.19, yend + s * 0.01))
    mover(name, 'rotate', (0, 0, 1), V3((xh, yh, za)), [cyl_r((xh, yh, lv[0] - 0.16), (xh, yh, lv[1] + 0.16), 0.1205), cyl_r((xh, yh, za - 0.01), (xh, yh, zb + 0.01), 0.205),
          box_r((xh - 0.04 - max(w, tipw or 0) - 0.02, ylo, za - 0.12), (xh - 0.04, yhi, zb + 0.22))], 'board' if tip else 'service', reach_from='board' if tip else 'service',
          range_deg=[0, 90] if s > 0 else [-90, 0], journal_r=0.12)
    return xh
  arm('crew_arm', F['crew_y'], F['crew_z'], 1, 1.6, 2.4, F['crew_l'], F['room_l'], 2.2)
  arm('umbilical_arm', F['umb_y'], F['umb_z'], -1, 1.2, 1.2, F['umb_l'], 0, 0)
  # platform consoles: arm controls on the crew level, pad controls at the tower foot
  lc = [z_ for z_ in levels if z_ <= F['crew_z'] - 0.2][-1] + 0.15 + 0.003 + 0.1
  panel(V3((xt - Bh + lh + 0.4, Bh - lh - 0.3, lc + 0.003 + 0.6)), (0.4, 0.3, 1.2), 'robot_dark', bevel=0.05)
  feat('arm_controls', 'control', V3((xt - Bh + lh + 0.4, Bh - lh - 0.453, lc + 1.0)), reach_from='board', tags=['arms', 'controls'], does='swing the crew arm out to the hatch and back')
  panel(V3((xt + Bh + 1.2, -Bh, z0 + 0.6)), (0.6, 0.5, 1.2), 'cab_paint', bevel=0.02)
  feat('pad_controls', 'control', V3((xt + Bh + 1.503, -Bh, z0 + 1.0)), reach_from='service', tags=['pad', 'controls', 'deluge'], does='pad systems: umbilical arm swing, deluge water, hold-down release')
  USE.append(('board', xt - Bh + lh + 0.6, Bh - lh - 1.0, lc)); USE.append(('service', xt + Bh + 2.0, -Bh, z0)); USE.append(('inspect', -6.0, -6.0, z0))
  print('WORKS_LAUNCH tower %.0f m, %d levels, table %.1f m' % (Ht, len(levels), F['table_z']))


# era VI runway section (original layout, ICAO code E): 60 m of a 45 m wide concrete runway in 5 m slabs (sawn,
# doweled joints 6 mm apart), asphalt shoulders flush with its edges, white centreline and side stripe markings, and
# elevated edge lights on frangible stems on the shoulders. The section repeats along the runway.
_mat('runway_concrete', None, 'concrete_floor_worn_001', 0.35, target=(0.33, 0.32, 0.3), contrast=0.5, rough=0.8)
_mat('runway_rubber', None, 'concrete_floor_worn_001', 0.35, target=(0.2, 0.195, 0.19), contrast=0.6, rough=0.8)   # rubber-stained centre lanes
_mat('shoulder_asphalt', None, 'asphalt_track', 0.5, target=(0.07, 0.07, 0.068), contrast=0.5, rough=0.85)
_mat('runway_paint', None, 'concrete_floor_worn_001', 0.5, target=(0.62, 0.62, 0.6), contrast=0.25, rough=0.7)   # retro-reflective white paint
_mat('light_yellow', None, 'metal_plate', 4.0, metal=0.0, target=(0.45, 0.33, 0.02), contrast=0.2, rough=0.4)

def runway():
  L, W, S, h, sl, jt = F['length'], F['width'], F['shoulder_w'], F['slab_t'], F['slab_l'], F['joint']; hw = W / 2
  nx, ny = int(round(L / sl)), int(round(W / sl))
  for i in range(nx):
    for j in range(ny):
      yc = -hw + (j + 0.5) * sl; mat = 'runway_rubber' if abs(yc) < sl * 1.01 else 'runway_concrete'
      slab(V3((i * sl + jt / 2, yc, h / 2)), V3(((i + 1) * sl - jt / 2, yc, h / 2)), sl - jt, h, (0, 0, 1), mat)   # sharp sawn edges: a bevel on a 5 m face smooths its shading into a gradient
  zs = h - F['shoulder_drop']
  for sg in (-1, 1):
    for k in range(int(round(L / 15.0))):
      slab(V3((k * 15.0 + jt / 2, sg * (hw + jt / 2 + S / 2), zs / 2)), V3(((k + 1) * 15.0 - jt / 2, sg * (hw + jt / 2 + S / 2), zs / 2)), S - jt, zs, (0, 0, 1), 'shoulder_asphalt')
  zp = h + 0.003 + 0.002   # paint film (4 mm, 3 mm off the slab: never flush)
  c0, c1 = F['centre_x']; panel(V3(((c0 + c1) / 2, 0, zp)), (c1 - c0, F['centre_w'], 0.004), 'runway_paint', bevel=0.1)
  for sg in (-1, 1): panel(V3((L / 2, sg * (hw - F['edge_in'] - F['side_w'] / 2), zp)), (L - 0.2, F['side_w'], 0.004), 'runway_paint', bevel=0.1)
  # elevated edge lights: base can on the shoulder, frangible stem, lens head
  lg = lamp_glass('edge_lens')
  for xl in F['light_x']:
    for sg in (-1, 1):
      yl = sg * (hw + F['light_off']); z0 = zs + 0.003
      lathe([(0.001, z0), (0.1, z0), (0.1, z0 + 0.06), (0.001, z0 + 0.06)], 'light_yellow', seg=16, c=(xl, yl))
      lathe([(0.001, z0 + 0.063), (0.022, z0 + 0.063), (0.022, z0 + 0.2), (0.001, z0 + 0.2)], 'light_yellow', seg=12, c=(xl, yl))
      lathe([(0.001, z0 + 0.203), (0.06, z0 + 0.203), (0.06, z0 + 0.24), (0.045, z0 + F['light_h'] - 0.003 - 0.02), (0.001, z0 + F['light_h'] - 0.023)], lg, seg=20, c=(xl, yl))
      feat('edge_light_%s' % ('n' if sg > 0 else 's'), 'light', V3((xl, yl, z0 + 0.27)), dir=(1, 0, 0), colour=(1.0, 0.95, 0.85), reach_from='inspect' if sg > 0 else 'walk', tags=['edge light'], does='marks the runway edge at night and in low cloud')
  USE.append(('roll', L / 2, 0.0, h)); USE.append(('inspect', F['light_x'][0] + 0.5, hw + F['light_off'], zs)); USE.append(('walk', F['light_x'][0] + 0.5, -hw - F['light_off'], zs))
  print('WORKS_RUNWAY %d x %d slabs %.1f m, %.0f m wide + %.1f m shoulders' % (nx, ny, sl, W, S))


# era VI motorway section (original layout, dual three-lane): each carriageway is built in its real layers (asphalt
# surface, crushed-stone base, sub-base) falling to the outside at its crossfall, on an earth embankment with grass
# verges and batters; a concrete safety-shape barrier in the paved median; steel W-beam guardrail on posts and
# blockouts along both verges; white lane and edge markings following the crossfall; an emergency phone on a verge.
_mat('road_asphalt', None, 'asphalt_track', 0.5, target=(0.075, 0.075, 0.072), contrast=1.0, rough=0.85)   # 15 Dec: 0.5 read as a smooth grey sheet from a driver's eye
_mat('road_base', None, 'rock_boulder_dry', 3.0, target=(0.2, 0.19, 0.17), contrast=0.6)
_mat('road_subbase', None, 'rock_boulder_dry', 2.0, target=(0.24, 0.22, 0.19), contrast=0.5)
_mat('embank_soil', None, 'brown_mud_02', 1.4, target=(0.13, 0.1, 0.07), contrast=0.5)
_mat('verge_grass', None, 'sparse_grass', 0.8, target=(0.1, 0.12, 0.05), contrast=0.6)
_mat('barrier_concrete', None, 'concrete_floor_worn_001', 0.8, target=(0.26, 0.255, 0.24), contrast=0.7, rough=0.8)
_mat('phone_orange', None, 'metal_plate', 3.0, metal=0.0, target=(0.5, 0.15, 0.02), contrast=0.2, rough=0.45)

def motorway():
  L, s, Ym, Ye = F['length'], F['crossfall'], F['median_half'], F['carriage_out']; th = F['layers']   # asphalt, base, sub-base thickness
  zf = lambda y: s * (Ye - abs(y))   # formation under the sub-base: falls to the outer edge
  T = sum(th) + 0.006; zt = lambda y: zf(y) + T
  zm = zt(Ym)   # median top meets the carriageway's inner top
  # median: soil core, concrete strip, safety-shape barrier
  # embankment core: one solid under the median and both carriageways (two touching blocks merged at export and their
  # undersides overlapped), its top 3 mm under the formation, the median's soil standing up in the middle
  yw = Ye - (zf(Ym + 0.003) - 0.003) / s - 0.15; zc = zf(Ym + 0.003) - 0.003
  prism_yz([(-yw, 0.0), (yw, 0.0), (Ym, zc), (Ym, zm - 0.203), (-Ym, zm - 0.203), (-Ym, zc)], 0.0, L, 'embank_soil')
  prism_yz([(-Ym, zm - 0.2), (Ym, zm - 0.2), (Ym, zm), (-Ym, zm)], 0.0, L, 'barrier_concrete')
  bh = F['barrier_h']; zb = zm + 0.003
  prism_yz([(-0.349, zb), (0.349, zb), (0.349, zb + 0.075), (0.17, zb + 0.33), (0.12, zb + bh), (-0.12, zb + bh), (-0.17, zb + 0.33), (-0.349, zb + 0.075)], 0.004, L - 0.004, 'barrier_concrete')
  for sg in (-1, 1):
    ys = lambda y: sg * y
    def band(y0, y1, a, b, mat, e):   # a strip of the carriageway between depths a..b above the formation, y0..y1 from the median
      pts = [(ys(y0), zf(y0) + a), (ys(y1), zf(y1) + a), (ys(y1), zf(y1) + b), (ys(y0), zf(y0) + b)]
      prism_yz(pts if sg > 0 else pts[::-1], e, L - e, mat)   # end faces staggered 4 mm part to part: section ends never share a plane
    y0 = Ym + 0.003; band(y0, Ye, 0.0, th[2], 'road_subbase', 0.004); band(y0, Ye, th[2] + 0.003, th[2] + th[1] + 0.003, 'road_base', 0.008); band(y0, Ye, th[2] + th[1] + 0.006, T, 'road_asphalt', 0.004)
    vo, zt0 = Ye + F['verge_w'], zt(Ye); bat = [(ys(Ye + 0.003), 0.0), (ys(vo + zt0 * F['batter']), 0.0), (ys(vo), zt0), (ys(Ye + 0.003), zt0)]
    prism_yz(bat if sg > 0 else bat[::-1], 0.012, L - 0.012, 'verge_grass')
    # markings on the asphalt, following its crossfall
    def mark(yc, w_, x0, x1):
      a_, b_ = yc - w_ / 2, yc + w_ / 2; pts = [(ys(a_), zt(a_) + 0.003), (ys(b_), zt(b_) + 0.003), (ys(b_), zt(b_) + 0.007), (ys(a_), zt(a_) + 0.007)]
      prism_yz(pts if sg > 0 else pts[::-1], x0, x1, 'runway_paint')
    yl0 = Ym + F['inner_strip']; lw = F['lane_w']; n = F['lanes']
    mark(yl0 - 0.1, 0.2, 0.1, L - 0.1); mark(yl0 + n * lw + 0.1, 0.2, 0.1, L - 0.1)
    for k in range(1, n):
      for xd in F['dash_x']: mark(yl0 + k * lw, 0.15, xd, xd + F['dash_l'])
    # guardrail: posts on the verge, blockouts, W-beam facing the road
    yp = Ye + F['rail_off']
    for i in range(int(L / F['post_gap']) + 1):
      xp = min(L - 0.06, max(0.06, 0.95 + i * F['post_gap']))
      if xp > L - 0.06: break
      panel(V3((xp, ys(yp), zt0 + 0.003 + 0.375)), (0.1, 0.15, 0.75), 'galv_steel', bevel=0.05)
      panel(V3((xp, ys(yp - 0.075 - 0.003 - 0.075), zt0 + 0.003 + 0.55)), (0.1, 0.15, 0.3), 'galv_steel', bevel=0.05)
    yr = yp - 0.075 - 0.003 - 0.15 - 0.003   # rail back face
    W_ = [(0.0, 0.48), (0.083, 0.56), (0.0, 0.63), (0.083, 0.71), (0.0, 0.787)]
    pts = [(ys(yr - d_), zt0 + 0.003 + z_) for d_, z_ in W_] + [(ys(yr - d_ - 0.006), zt0 + 0.003 + z_) for d_, z_ in W_[::-1]]
    prism_yz(pts if sg < 0 else pts[::-1], 0.05, L - 0.05, 'galv_steel')
  # emergency phone on the + verge
  xph, yph = F['phone_x'], Ye + F['verge_w'] - 0.4; zt0 = zt(Ye)
  panel(V3((xph, yph, zt0 + 0.003 + 0.6)), (0.1, 0.1, 1.2), 'galv_steel', bevel=0.05)
  panel(V3((xph, yph - 0.05 - 0.003 - 0.1, zt0 + 1.1)), (0.3, 0.2, 0.4), 'phone_orange', bevel=0.05)
  feat('emergency_phone', 'control', V3((xph, yph - 0.256, zt0 + 1.1)), reach_from='inspect', tags=['phone'], does='call for help from the verge')
  USE.append(('cart', L / 2, Ym + F['inner_strip'] + 1.5 * F['lane_w'], zt(Ym + F['inner_strip'] + 1.5 * F['lane_w']))); USE.append(('inspect', xph, yph - 0.8, zt0))
  print('WORKS_MOTORWAY %d+%d lanes %.2f m, crossfall %.1f%%, pavement %.2f m' % (F['lanes'], F['lanes'], F['lane_w'], 100 * s, T))


# era VI ship-to-shore container crane (original design, feeder size): four box legs on rail bogies along the quay,
# two box girders on the leg tops running back over the land (backreach, machinery house) and on out over the water as
# a boom hinged at its top chord so it lifts clear for ships to berth; an A-frame apex on the girders holds the boom by
# forestays (ropes: they shorten as the boom lifts); the trolley runs between the girders and lowers the headblock and
# spreader on four hoist ropes. Containers wait on the quay under the backreach.
_mat('sts_paint', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.2, 0.27, 0.34), contrast=0.3, rough=0.45)   # box members, built solid: RHO = plate share
_mat('sts_dark', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.05, 0.05, 0.05), contrast=0.3, rough=0.45)
_mat('spreader_yellow', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.45, 0.33, 0.02), contrast=0.3, rough=0.45)
_mat('container_red', None, 'rusty_painted_metal', 2.0, metal=0.0, target=(0.2, 0.045, 0.03), contrast=0.4, rough=0.5)
_mat('container_blue', None, 'rusty_painted_metal', 2.0, metal=0.0, target=(0.03, 0.07, 0.15), contrast=0.4, rough=0.5)
_mat('sts_house', None, 'metal_plate', 3.0, metal=0.0, target=(0.45, 0.46, 0.45), contrast=0.25, rough=0.45)
_mat('trolley_paint', None, 'green_metal_rust', 4.0, metal=0.0, target=(0.2, 0.27, 0.34), contrast=0.3, rough=0.45)   # trolley frame + machinery: hollow
_mat('sts_ballast', None, 'rock_boulder_dry', 1.5, target=(0.25, 0.24, 0.22), contrast=0.4)   # concrete ballast in the landside sill
_mat('hoist_rope', None, 'metal_plate', 8.0, metal=1.0, target=(0.15, 0.15, 0.15), contrast=0.3, rough=0.45)

def sts_crane():
  zq, G, xb, xo, yl = F['quay_z'], F['gauge'], F['backreach'], F['outreach'], F['leg_y']; zg0, gh = F['girder_z'], F['girder_h']; zg1 = zg0 + gh; xe = F['quay_edge']
  # quay deck (underside subdivided for settle), harbour water off its edge, crane rails, bollards
  fo = panel(V3(((-xb - 2.0 + xe) / 2, 0, zq / 2)), (xe + xb + 2.0, 2 * F['quay_half'], zq), 'pad_concrete', bevel=0.005)
  bm_ = bmesh.new(); bm_.from_mesh(fo.data); bmesh.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if e.calc_length() > 1.0], cuts=8, use_grid_fill=True); bm_.to_mesh(fo.data); bm_.free()
  panel(V3(((xe + 0.003 + G + xo + 1.0) / 2, 0, F['water_z'] - 0.01)), (G + xo + 1.0 - xe - 0.003, 2 * F['quay_half'], 0.02), 'harbour_sea', bevel=0.1)
  for xr in (0.0, G): slab(V3((xr, -F['quay_half'] + 0.1, zq + 0.003 + 0.075)), V3((xr, F['quay_half'] - 0.1, zq + 0.003 + 0.075)), 0.15, 0.15, (0, 0, 1), 'crane_black')
  for yb in (-F['quay_half'] + 2.0, F['quay_half'] - 2.0): lathe([(0.001, zq + 0.003), (0.25, zq + 0.003), (0.2, zq + 0.5), (0.3, zq + 0.6), (0.3, zq + 0.68), (0.001, zq + 0.68)], 'crane_black', seg=20, c=(xe - 0.6, yb))
  # bogies with wheels on the rails, legs, portal ties along the rails
  zr = zq + 0.003 + 0.15; rw = 0.4; zw = zr + 0.003 + rw; zbt = zw + rw + 0.003 + 0.8
  for xr in (0.0, G):
    for sy in (-1, 1):
      for dy in (-2.5, -1.5, -0.5, 0.5, 1.5, 2.5): annulus((xr, sy * yl + dy, zw), 0.004, rw, 0.2, 'sts_dark', seg=24, axis='x')
      panel(V3((xr, sy * yl, zw + rw + 0.003 + 0.4)), (1.0, 6.0, 0.8), 'sts_dark', bevel=0.03)
      panel(V3((xr, sy * yl, (zbt + 0.003 + zg0 - 0.003) / 2)), (1.2, 1.2, zg0 - 0.003 - zbt - 0.003), 'sts_paint', bevel=0.02)
  # landside sill with ballast blocks between the landside bogies (keeps the crane from tipping seaward)
  slab(V3((0.0, -yl + 3.003, zbt - 0.775)), V3((0.0, yl - 3.003, zbt - 0.775)), 1.55, 3.0, (1, 0, 0), 'sts_ballast')
  for sy in (-1, 1): slab(V3((0.6 + 0.003, sy * yl, F['tie_z'])), V3((G - 0.6 - 0.003, sy * yl, F['tie_z'])), 1.0, 0.8, (0, 1, 0), 'sts_paint')
  # girders over the legs (backreach to the hinge), boom beyond the hinge, A-frame apex, machinery house
  xh = G + 1.0
  for sy in (-1, 1):
    slab(V3((-xb, sy * yl, (zg0 + zg1) / 2)), V3((xh, sy * yl, (zg0 + zg1) / 2)), gh, 1.2, (0, 1, 0), 'sts_paint')
    slab(V3((xh + 0.003, sy * yl, (zg0 + zg1) / 2)), V3((G + xo, sy * yl, (zg0 + zg1) / 2)), gh, 1.2, (0, 1, 0), 'sts_paint')
    za = F['apex_z']; xa = F['apex_x']
    slab(V3((2.0, sy * yl, zg1 + 0.003 + 0.3)), V3((xa - 0.4, sy * yl, za - 0.3)), 0.6, 0.6, (0, 1, 0), 'sts_paint')
    slab(V3((G - 0.2, sy * yl, zg1 + 0.003 + 0.3)), V3((xa + 0.4, sy * yl, za - 0.3)), 0.6, 0.6, (0, 1, 0), 'sts_paint')
  slab(V3((F['apex_x'], -yl - 0.6, F['apex_z'])), V3((F['apex_x'], yl + 0.6, F['apex_z'])), 1.0, 1.0, (0, 0, 1), 'sts_paint')   # apex cross beam
  slab(V3((G + xo - 0.3, -yl + 0.603, (zg0 + zg1) / 2)), V3((G + xo - 0.3, yl - 0.603, (zg0 + zg1) / 2)), gh * 0.6, 0.6, (1, 0, 0), 'sts_paint')   # boom tip tie
  panel(V3((-xb + 2.0, 0, zg1 + 0.003 + 1.75)), (4.0, 2 * yl + 1.2, 3.5), 'sts_house', bevel=0.02)   # machinery house (clad: hollow)
  # forestays: apex to boom (ropes: they shorten as the boom lifts)
  for sy in (-1, 1):
    a_, b_ = V3((F['apex_x'] + 1.2, sy * yl, F['apex_z'] - 0.4)), V3((F['stay_x'], sy * yl, zg1 + 0.06)); slab(a_, b_, 0.07, 0.07, (0, 1, 0), 'hoist_rope')
    link('stay_%s' % ('n' if sy > 0 else 's'), [cyl_r(a_ - (b_ - a_) * 0.02, b_ + (b_ - a_) * 0.02, 0.08)], (None, a_), ('boom', b_), 'rope')
  # trolley between the girders, headblock and spreader on four hoist ropes
  xt0, tw_ = F['trolley_x'], yl - 0.6 - 0.1; ztt = zg1 - 0.1
  panel(V3((xt0, 0, (zg0 + ztt) / 2)), (5.0, 2 * tw_, ztt - zg0), 'trolley_paint', bevel=0.02)
  zs0 = F['spreader_z']; panel(V3((xt0, 0, zs0 + 0.4)), (2.44, 12.2, 0.8), 'spreader_yellow', bevel=0.03)
  panel(V3((xt0, 0, zs0 + 0.8 + 0.003 + 0.5)), (2.4, 3.0, 1.0), 'spreader_yellow', bevel=0.03)
  ropes = []
  for dx in (-0.8, 0.8):
    for dy in (-1.0, 1.0):
      a_, b_ = V3((xt0 + dx, dy, zg0 - 0.003)), V3((xt0 + dx, dy, zs0 + 1.803 + 0.003)); lathe([(0.001, b_.z), (0.016, b_.z), (0.016, a_.z), (0.001, a_.z)], 'hoist_rope', seg=8, c=(a_.x, a_.y)); ropes.append((a_, b_))
  for k, (a_, b_) in enumerate(ropes): link('hoist_%d' % k, [cyl_r(a_ + V3((0, 0, 0.05)), b_ - V3((0, 0, 0.05)), 0.04)], ('trolley', a_), ('spreader', b_), 'rope')
  # containers on the quay under the backreach
  for k, (yc, mat) in enumerate(((0.0, 'container_red'), (0.0, 'container_blue'))):
    panel(V3((F['stack_x'], yc, zq + 0.003 + 1.295 + k * (2.59 + 0.003))), (2.44, 12.19, 2.59), mat, bevel=0.01)
  # movers: spreader (on its ropes, under the trolley), trolley, boom (lifts about its top-chord hinge)
  mover('spreader', 'slide', (0, 0, -1), V3((xt0, 0, zs0)), [box_r((xt0 - 1.3, -6.2, zs0 - 0.01), (xt0 + 1.3, 6.2, zs0 + 1.81))], 'rig', reach_from='rig', path=[[0, 0, -F['lower_m']]], travel_m=F['lower_m'], parent='trolley')
  mover('trolley', 'slide', (1, 0, 0), V3((xt0, 0, zg0)), [box_r((xt0 - 2.6, -tw_ - 0.05, zg0 - 0.01), (xt0 + 2.6, tw_ + 0.05, ztt + 0.01))], 'rig', reach_from='rig', path=[[F['trolley_travel'], 0, 0]], travel_m=F['trolley_travel'])
  mover('boom', 'rotate', (0, 1, 0), V3((xh + 0.003, 0, zg1)), [box_r((xh + 0.002, -yl - 0.7, zg0 - 0.05), (G + xo + 0.5, yl + 0.7, zg1 + 0.05))], 'rig', reach_from='rig', range_deg=[-80, 0], journal_r=0.3)
  # operator controls in the machinery house door, gantry drive at a leg
  feat('controls', 'control', V3((-xb + 2.0 + 2.003, -yl, zg1 + 1.5)), reach_from='climb', tags=['controls'], does='drive the trolley, hoist and boom; the operator rides the trolley cab in service')
  feat('gantry_drive', 'control', V3((0.6 + 0.003, -yl - 0.4, zq + 1.2)), reach_from='rig', tags=['gantry'], does='travel the whole crane along the quay rails to the next bay')
  USE.append(('rig', 1.4, -yl - 0.6, zq + 0.003)); USE.append(('climb', -xb + 4.6, -yl, zg1 + 0.003)); USE.append(('moor', xe - 1.2, F['quay_half'] - 2.0, zq + 0.003))
  print('WORKS_STS gauge %.0f m, outreach %.0f m, backreach %.0f m, girder underside %.1f m' % (G, xo, xb, zg0))


# era V railway station platform (original layout): a side platform beside a ballasted track: a brick face wall
# thick enough to hold its earth fill, stone coping overhanging the edge at the height and offset a carriage's floor
# and body need, flagged surface, a ramp down at the end, iron railings at the back, a canopy of cast-iron columns
# and cantilever brackets with a pitched iron roof and a timber valance, a bench and a gas lamp.
_mat('platform_flag', None, 'rock_boulder_dry', 0.7, target=(0.26, 0.25, 0.23), contrast=0.4, rough=0.75)
_mat('coping_stone', None, 'rock_face_03', 0.8, target=(0.3, 0.29, 0.27), contrast=0.35, rough=0.7)
_mat('station_brick', None, 'medieval_red_brick', 1 / 2.25, target=(0.18, 0.08, 0.05), contrast=0.85)
_mat('cast_green', None, 'green_metal_rust', 3.0, metal=0.0, target=(0.04, 0.09, 0.05), contrast=0.35, rough=0.45)   # cast iron, painted dark green
_mat('canopy_roof', None, 'rusty_painted_metal', 1.5, metal=0.0, target=(0.08, 0.085, 0.08), contrast=0.4, rough=0.6)
_mat('valance_cream', None, 'rough_wood', 2.0, target=(0.45, 0.4, 0.3), contrast=0.4)
_mat('bench_wood', None, 'rough_wood', 2.0, target=(0.16, 0.09, 0.05), contrast=0.6)

def station_platform():
  L, G = F['track_l'], F['gauge']; zb = 0.3; zs, hs = zb - 0.01, 0.15; zr = zs + hs + 0.012; zh = zr + 0.143   # rail head top
  # track: ballast bed, oak sleepers, two rails
  bal = _mat('ballast', None, 'river_small_rocks', 1.2, target=(0.16, 0.15, 0.14), contrast=0.9)
  prism_yz([(-2.4, 0.0), (1.2, 0.0), (1.2, zb), (-1.5, zb)], -L / 2, L / 2, bal)
  for k in range(int(L / F['sleeper_sp'])):
    x = -L / 2 + (k + 0.5) * F['sleeper_sp']; panel(V3((x, 0.0, zs + 0.003 + hs / 2)), (0.24, 2.6, hs), 'oak', bevel=0.08)
  steel = _mat('rail_steel', None, 'rock_boulder_dry', 10.0, metal=1.0, target=(0.11, 0.065, 0.04), contrast=0.4, rough=0.65, smooth=True)
  for sy in (-1, 1):
    yc = sy * (G / 2 + 0.034); prism_yz([(yc + y_, zs + hs + 0.003 + z_) for (y_, z_) in RAIL_PROFILE], -L / 2, L / 2, steel)
  # platform: face wall (brick) thick enough to hold the fill, earth fill, coping on the wall, flags; a ramp at the -x end
  ye = G / 2 + F['edge_off']; zt = zh + F['plat_h']; W = F['plat_w']; Lr = F['ramp_l']; xb = L / 2 - 0.003; xa = xb - F['plat_l']   # flat xa..xb, ramp below xa
  ct, cw = 0.15, 0.6; yw0, yw1 = ye + 0.05, ye + 0.05 + F['wall_t']; zw = zt - ct - 0.003; zf = zt - 0.083
  xg = xa - Lr + Lr * 0.083 / zt   # where the line 83 mm under the ramp surface meets the ground
  o = prism_xz([(xg, 0.0), (xb, 0.0), (xb, zw), (xa, zw), (xa, zf)], yw0, yw1, 'station_brick'); brick_uv(o)
  prism_xz([(xg, 0.0), (xb, 0.0), (xb, zf), (xa, zf)], yw1 + 0.003, ye + W, 'embank_soil')
  slab(V3((xa + 0.003, ye + cw / 2, zt - ct / 2)), V3((xb, ye + cw / 2, zt - ct / 2)), cw, ct, (0, 0, 1), 'coping_stone')
  slab(V3((xa + 0.003, (ye + cw + 0.003 + ye + W) / 2, zt - 0.04)), V3((xb, (ye + cw + 0.003 + ye + W) / 2, zt - 0.04)), W - cw - 0.003, 0.08, (0, 0, 1), 'platform_flag')
  x0r, x1r = xa - Lr + Lr * 0.003 / zt, xa - Lr + Lr * 0.083 / zt   # ramp flags: top on the ramp line, 80 mm thick, 3 mm off the ground
  prism_xz([(x0r, 0.003), (x1r, 0.003), (xa, zt - 0.08), (xa, zt)], ye + 0.05, ye + W, 'platform_flag')
  # railings at the back
  yr = ye + W - 0.06
  for k in range(int((xb - xa) / 2.0) + 1):
    xp = xa + 0.1 + k * 2.0
    if xp > xb - 0.05: break
    panel(V3((xp, yr, zt + 0.003 + 0.55)), (0.04, 0.04, 1.1), 'cast_green', bevel=0.1)
  slab(V3((xa + 0.05, yr, zt + 1.103 + 0.02)), V3((xb - 0.05, yr, zt + 1.103 + 0.02)), 0.04, 0.05, (0, 1, 0), 'cast_green')
  slab(V3((xa + 0.05, yr, zt + 0.15)), V3((xb - 0.05, yr, zt + 0.15)), 0.03, 0.05, (0, 1, 0), 'cast_green')   # bottom rail clear of the flags
  # canopy: columns, brackets both ways, pitched roof, valance on the track side
  yc_ = ye + F['col_off']; hc = F['col_h']; zc1 = zt + hc
  for xc in F['col_x']:
    lathe([(0.001, zt + 0.003), (0.16, zt + 0.003), (0.16, zt + 0.1), (0.09, zt + 0.25), (0.08, zc1 - 0.25), (0.13, zc1 - 0.1), (0.13, zc1), (0.001, zc1)], 'cast_green', seg=16, c=(xc, yc_))
    slab(V3((xc, yc_ - 0.133, zc1 + 0.103)), V3((xc, ye + F['canopy_front'], zc1 + 0.103)), 0.2, 0.08, (1, 0, 0), 'cast_green')
    slab(V3((xc, yc_ + 0.133, zc1 + 0.103)), V3((xc, ye + W - 0.2, zc1 + 0.103)), 0.2, 0.08, (1, 0, 0), 'cast_green')
  # roof: two pitched sheets meeting over the columns, resting 3 mm above the brackets
  zr0 = zc1 + 0.2 + 0.003; rise = F['roof_rise']
  prism_yz([(ye + F['canopy_front'], zr0), (yc_, zr0 + rise), (yc_, zr0 + rise + 0.03), (ye + F['canopy_front'], zr0 + 0.03)], xa + 0.3, xb - 0.1, 'canopy_roof')
  prism_yz([(yc_ + 0.003, zr0 + rise), (ye + W - 0.2, zr0), (ye + W - 0.2, zr0 + 0.03), (yc_ + 0.003, zr0 + rise + 0.03)], xa + 0.3, xb - 0.1, 'canopy_roof')
  slab(V3((xa + 0.3, ye + F['canopy_front'] - 0.0155, zr0 - 0.253)), V3((xb - 0.1, ye + F['canopy_front'] - 0.0155, zr0 - 0.253)), 0.5, 0.025, (0, 1, 0), 'valance_cream')
  # bench (cast ends, slatted seat and back) and a gas lamp
  xbch = F['bench_x']; yb0 = ye + W - 0.9
  for dx in (-0.8, 0.8): panel(V3((xbch + dx, yb0, zt + 0.003 + 0.4)), (0.05, 0.5, 0.8), 'cast_green', bevel=0.1)
  for k in range(3): panel(V3((xbch, yb0 - 0.16 + k * 0.16, zt + 0.45)), (1.544, 0.12, 0.035), 'bench_wood', bevel=0.1)
  for k in range(2): panel(V3((xbch, yb0 + 0.26, zt + 0.62 + k * 0.15)), (1.544, 0.03, 0.11), 'bench_wood', bevel=0.1)
  feat('bench', 'seat', V3((xbch, yb0, zt + 0.47)), reach_from='sit', tags=['bench'], does='sit and wait for the train')
  xl = F['lamp_x']; yl_ = ye + W - 0.6
  lathe([(0.001, zt + 0.003), (0.12, zt + 0.003), (0.12, zt + 0.15), (0.05, zt + 0.3), (0.045, zt + 2.6), (0.08, zt + 2.7), (0.001, zt + 2.7)], 'cast_green', seg=12, c=(xl, yl_))
  lathe([(0.001, zt + 2.703), (0.12, zt + 2.703), (0.16, zt + 3.05), (0.001, zt + 3.05)], lamp_glass('lamp_glass'), seg=8, c=(xl, yl_))
  lathe([(0.001, zt + 3.053), (0.2, zt + 3.053), (0.03, zt + 3.25), (0.001, zt + 3.25)], 'cast_green', seg=8, c=(xl, yl_))
  feat('lamp', 'light', V3((xl, yl_ - 0.13, zt + 2.9)), dir=(0, 0, -1), colour=(1.0, 0.85, 0.6), reach_from='walk', tags=['gas lamp'], does='lights the platform at dusk')
  USE.append(('board_train', (xa + xb) / 2, ye + 0.8, zt)); USE.append(('sit', xbch, yb0 - 0.6, zt)); USE.append(('walk', xl + 0.4, yl_ - 0.5, zt))
  print('WORKS_STATION platform %.3f m above rail, edge %.3f m from the running edge, %.1f m wide' % (zt - zh, ye - G / 2, W))


# ------------------------------------------------------------------------------------------------ era VI transmission tower (lattice, double circuit)
_mat('tower_leg', None, 'metal_plate', 4.0, metal=1.0, target=(0.33, 0.34, 0.33), contrast=0.35, rough=0.55)   # galvanised angle legs built as solid squares: RHO = the angle's share
_mat('tower_steel', None, 'metal_plate', 5.0, metal=1.0, target=(0.33, 0.34, 0.33), contrast=0.35, rough=0.55)   # galvanised bracing flats (the angle's own area)
_mat('tower_arm', None, 'metal_plate', 4.0, metal=1.0, target=(0.33, 0.34, 0.33), contrast=0.35, rough=0.55)   # crossarm chords built solid: RHO = their angle's share
_mat('insulator_glass', None, 'rock_boulder_dry', 8.0, target=(0.09, 0.14, 0.11), contrast=0.1, rough=0.08, smooth=True)   # toughened glass discs, sea-green
_mat('acsr', None, 'metal_plate', 14.0, metal=1.0, target=(0.42, 0.42, 0.41), contrast=0.25, rough=0.5, smooth=True)   # aluminium conductor, steel core
_mat('footing_concrete', None, 'concrete_floor_worn_001', 1.0, target=(0.32, 0.31, 0.29), contrast=0.5)
_mat('danger_plate', None, 'metal_plate', 6.0, target=(0.62, 0.5, 0.03), contrast=0.2, rough=0.4)

def transmission_tower():
  """an original double-circuit lattice suspension tower of the late industrial era: four battered galvanised angle
  legs on concrete chimney footings, rising to a straight waist and body; zigzag bracing on every face; three crossarms
  each side (the middle longest), a string of glass cap-and-pin discs hanging from each tip with a trough clamp holding
  the conductor; two short earth-wire peaks on top; an anti-climbing guard of spikes and a danger plate low on the
  legs, step bolts up one leg above it. The conductors run on along the line (y) both ways, sagging towards mid-span"""
  b0, bw, zw, zt = F['base_b'], F['waist_b'], F['waist_z'], F['body_top']; c = F['leg_c']; z0 = F['footing_h']; lw, lt = 0.08, 0.008
  def half(z): return (b0 + (bw - b0) * (z - z0) / (zw - z0)) / 2 if z < zw else bw / 2
  for sx in (-1, 1):
    for sy in (-1, 1):
      panel(V3((sx * b0 / 2, sy * b0 / 2, z0 / 2)), (0.9, 0.9, z0), 'footing_concrete', bevel=0.03)   # chimney top above ground
      leg_prism((sx * b0 / 2, sy * b0 / 2, z0 + 0.003), (sx * bw / 2, sy * bw / 2, zw), c, 'tower_leg')
      leg_prism((sx * bw / 2, sy * bw / 2, zw + 0.003), (sx * bw / 2, sy * bw / 2, zt), c, 'tower_leg')
  # bracing: horizontals in a first layer just off each face, zigzag diagonals in a second layer outside it
  lv = [z0 + 0.4] + [z0 + 0.4 + (zw - z0 - 0.4) * k / F['panels_low'] for k in range(1, F['panels_low'] + 1)] + [zw + (zt - zw) * k / F['panels_high'] for k in range(1, F['panels_high'] + 1)]
  lv[-1] = zt - 0.12
  def face_pt(s, ax, z, t, layer):   # a point on face (ax 'x' or 'y', side s), across-face coordinate t in -1..1, offset out by layer
    h = half(z); off = h + c / 2 + 0.004 + lt / 2 + layer * (lt + 0.004)
    return V3((s * off, t * (h + c / 2), z)) if ax == 'x' else V3((t * (h + c / 2), s * off, z))
  def nrm(s, ax, z):
    tilt = (b0 - bw) / 2 / (zw - z0) if z < zw else 0.0
    return (s, 0, tilt) if ax == 'x' else (0, s, tilt)
  for i, z in enumerate(lv):
    for s in (-1, 1):
      for ax in ('x', 'y'):
        dz = 0.0 if ax == 'x' else lw + 0.01
        slab(face_pt(s, ax, z + dz, -1.0, 0), face_pt(s, ax, z + dz, 1.0, 0), lw, lt, nrm(s, ax, z), 'tower_steel')
  for i in range(len(lv) - 1):
    za_, zb_ = lv[i] + 0.1, lv[i + 1] - 0.1; sg = 1 if i % 2 == 0 else -1
    for s in (-1, 1):
      for ax in ('x', 'y'):
        slab(face_pt(s, ax, za_, -0.92 * sg, 1), face_pt(s, ax, zb_, 0.92 * sg, 1), lw * 0.8, lt, nrm(s, ax, (za_ + zb_) / 2), 'tower_steel')
  panel(V3((0, 0, zt + 0.003 + 0.05)), (bw + c + 0.1, bw + c + 0.1, 0.1), 'tower_steel', bevel=0.05)   # cap plate on the leg tops
  # crossarms (both sides) with insulator strings and conductors
  xf = bw / 2 + c / 2 + 2 * (lt + 0.004) + 0.006; Li = F['string_l']; rc = F['cond_d'] / 2; Ls = F['stub_l']
  w_ = F['cond_kg_m'] * 9.80665; D = w_ * F['span_m'] ** 2 / (8 * F['tension_n'])   # the sag in this span (parabola)
  def sag(y): u = abs(y) / F['span_m']; return 4 * D * u * (1 - u)
  pitch = 0.146; nd = max(2, int(round((Li - 0.18) / pitch)))
  for za, La in zip(F['arm_z'], F['arm_l']):
    for sx in (-1, 1):
      xt = sx * (bw / 2 + La)
      for sy in (-1, 1): slab(V3((sx * xf, sy * 0.55, za)), V3((xt, sy * 0.12, za)), 0.1, 0.1, (0, 0, 1), 'tower_arm')   # bottom chords
      rise = min(1.5, zt - 0.15 - za)
      for sy in (-1, 1): slab(V3((sx * xf, sy * 0.08, za + rise)), V3((xt - sx * 0.05, sy * 0.08, za + 0.16)), 0.07, 0.07, (0, 1, 0), 'tower_arm')   # top ties, a pair
      for k in range(1, 4):   # struts in each side plane, from a bottom chord up to the tie above it (ends 12 mm off both)
        f_ = k / 4.0; xk = sx * xf + (xt - sx * xf) * f_; zk = za + rise + (0.16 - rise) * f_
        for sy in (-1, 1):
          yk = sy * (0.55 + (0.12 - 0.55) * f_)
          slab(V3((xk + sx * 0.25, yk, za + 0.05 + 0.012)), V3((xk, sy * 0.08, zk - 0.035 - 0.012)), 0.05, lt, (1, 0, 0), 'tower_steel')
      slab(V3((xt - sx * 0.06, -0.17, za - 0.05 - 0.003 - 0.03)), V3((xt - sx * 0.06, 0.17, za - 0.05 - 0.003 - 0.03)), 0.08, 0.06, (0, 0, 1), 'tower_arm')   # hanger under the tip
      xs_ = xt - sx * 0.06; ztop_ = za - 0.05 - 0.003 - 0.06 - 0.004
      lathe([(0.001, ztop_), (0.03, ztop_), (0.03, ztop_ - 0.08), (0.001, ztop_ - 0.08)], 'tower_steel', seg=10, c=(xs_, 0.0))   # ball-eye link
      zz = ztop_ - 0.084
      for k in range(nd):   # cap and pin discs: cap on top, glass shed below, 4 mm between units
        lathe([(0.001, zz), (0.035, zz), (0.045, zz - 0.04), (0.127, zz - 0.08), (0.12, zz - 0.095), (0.04, zz - 0.085), (0.02, zz - pitch + 0.004), (0.001, zz - pitch + 0.004)], 'insulator_glass', seg=16, c=(xs_, 0.0))
        zz -= pitch
      zfl = zz - 0.004 - 0.06; zc = zfl + 0.003 + rc   # the clamp hangs under the last disc; the conductor lies 3 mm above its trough floor
      prism_xz([(xs_ - 0.03, zfl - 0.017), (xs_ + 0.03, zfl - 0.017), (xs_ + 0.03, zz - 0.004), (xs_ + rc + 0.004, zz - 0.004), (xs_ + rc + 0.004, zfl), (xs_ - rc - 0.004, zfl), (xs_ - rc - 0.004, zz - 0.004), (xs_ - 0.03, zz - 0.004)], -0.07, 0.07, 'tower_steel')
      tube([V3((xs_, -Ls + 2 * Ls * k / 24, zc - sag(-Ls + 2 * Ls * k / 24))) for k in range(25)], rc, 'acsr', taper=0.0, seg=10, wide=1.0, tall=1.0)
  # earth-wire peaks: short arms rising from the cap to the earth-wire clamps
  zp, xp = F['peak_z'], F['peak_x']; re_ = F['earth_d'] / 2; zcap = zt + 0.106
  for sx in (-1, 1):
    for sy in (-1, 1): slab(V3((sx * 0.25, sy * 0.35, zcap + 0.05)), V3((sx * xp, sy * 0.08, zp - 0.103)), 0.08, 0.08, (0, 0, 1), 'tower_arm')
    panel(V3((sx * xp, 0.0, zp - 0.003 - 0.03 + 0.003)), (0.14, 0.34, 0.06), 'tower_steel', bevel=0.05)   # clamp seat on the chord ends
    ze = zp + 0.003 + 0.017 + re_ + 0.003
    prism_xz([(sx * xp - 0.025, zp + 0.003), (sx * xp + 0.025, zp + 0.003), (sx * xp + 0.025, ze + re_ + 0.01), (sx * xp + re_ + 0.004, ze + re_ + 0.01), (sx * xp + re_ + 0.004, ze - re_ - 0.003), (sx * xp - re_ - 0.004, ze - re_ - 0.003), (sx * xp - re_ - 0.004, ze + re_ + 0.01), (sx * xp - 0.025, ze + re_ + 0.01)], -0.06, 0.06, 'tower_steel')
    tube([V3((sx * xp, -Ls + 2 * Ls * k / 24, ze - sag(-Ls + 2 * Ls * k / 24) * 0.85)) for k in range(25)], re_, 'acsr', taper=0.0, seg=8, wide=1.0, tall=1.0)
  # anti-climbing guard: a band of outward spikes on every face at about 3 m, a danger plate, step bolts above on one leg
  zg = F['guard_z']
  for s in (-1, 1):
    for ax in ('x', 'y'):
      for k in range(9):
        t_ = -0.85 + 1.7 * k / 8; p = face_pt(s, ax, zg, t_, 2); out = V3((s, 0, 0)) if ax == 'x' else V3((0, s, 0))
        slab(p, p + out * 0.45 + V3((0, 0, -0.12)), 0.012, 0.012, (0, 0, 1) if ax == 'x' else (0, 0, 1), 'tower_steel')
  pd = face_pt(-1, 'y', 2.2, 0.0, 1) + V3((0, -0.01, 0)); panel(pd, (0.3, 0.004, 0.22), 'danger_plate', bevel=0.05)
  bolts = []
  for k in range(int((zw - zg - 0.6) / 0.38)):
    z_ = zg + 0.6 + k * 0.38; h = half(z_)
    if min(abs(z_ - l_) for l_ in lv) < 0.35: continue   # clear of the horizontals and the diagonals' ends
    a = V3((h + c / 2 + 0.003, -h, z_)); slab(a, a + V3((0.16, 0, 0)), 0.02, 0.02, (0, 0, 1), 'tower_steel'); bolts.append(a + V3((0.08, 0, 0)))
  feat('anti_climb', 'control', face_pt(-1, 'y', zg, 0.0, 2) + V3((0, -0.2, 0)), reach_from='inspect', tags=['anti-climbing guard', 'danger plate'], does='keeps people off the tower')
  feat('step_bolts', 'control', bolts[0], reach_from='climb', tags=['step bolts'], does='a lineman climbs the leg on these, above the guard')
  fa = face_pt(-1, 'y', zg, 0.0, 2); USE.append(('climb', bolts[0].x + 0.45, bolts[0].y - 0.3, 0.0)); USE.append(('inspect', fa.x, fa.y - 0.75, 0.0))
  print('WORKS_TOWER %.1f m to the earth peaks, base %.1f m, arms %s at %s, strings %.2f m (%d discs), span sag %.2f m' % (zp, b0, F['arm_l'], F['arm_z'], Li, nd, D))

# ------------------------------------------------------------------------------------------------ era I smoking rack over a smouldering fire
_mat('fish_smoked', None, 'brown_mud_02', 10.0, target=(0.2, 0.055, 0.035), contrast=0.5, rough=0.55)   # split salmon sides, red flesh darkened by smoke (14 Dec refs: Alaska drying racks)
_mat('ash', None, 'brown_mud_02', 6.0, target=(0.2, 0.19, 0.18), contrast=0.6)
_mat('rack_pole', None, 'bark_brown_02', 3.0, target=(0.15, 0.11, 0.075), contrast=0.85)   # 14 Dec CPU pre-check: peeled pine_log poles read as yellow varnished dowels; real racks are grey bark, smoke-darkened
_mat('fire_stone', None, 'rock_face_03', 1.2, target=(0.1, 0.095, 0.088), contrast=0.6)   # hearth stones, sooty grey

def smoking_rack():
  """era I smoking rack (original layout): two A-frames of peeled poles, each pair of legs passing side by side where
  they cross; two rack poles tied along the outside of the legs high over a ring of field stones holding a smouldering
  bed of ash and charred green wood; split fish hung in rows from the rack poles, well clear of the embers"""
  zr, xa, rl, rr, sp = F['rack_z'], F['frame_x'], F['leg_r'], F['rack_r'], F['leg_spread']; Hl = F['leg_h']
  def leg_y(z): return sp - (sp + 0.15) * z / Hl   # a leg's centre runs from y=sp at the foot to y=-0.15 at its top
  for sx in (-1, 1):
    for k, sy in enumerate((1, -1)):   # the two legs of a frame pass side by side in x
      x_ = sx * xa + (k - 0.5) * (2 * rl + 0.006)
      tube([V3((x_, sy * leg_y(Hl * j / 6), Hl * j / 6)) for j in range(7)], rl, 'rack_pole', taper=0.25, seg=10, wide=1.0, tall=1.0)
  yr = leg_y(zr) + rl + rr + 0.004   # rack poles tied on the outside of the legs at rack height
  L = 2 * xa + 0.5
  for sy in (-1, 1): tube([V3((-L / 2 + L * j / 6, sy * yr, zr)) for j in range(7)], rr, 'rack_pole', taper=0.12, seg=10, wide=1.0, tall=1.0)
  n = F['strips_per_pole']; xs_ = [-(2 * xa - 0.4) / 2 + (2 * xa - 0.4) * j / (n - 1) for j in range(n)]
  for sy in (-1, 1):
    for x_ in xs_:
      hs = F['strip_l'] * rnd.uniform(0.9, 1.05); w_ = F['strip_w'] * rnd.uniform(0.85, 1.1); zt_ = zr - rr - 0.004   # a split fish hung by its tail
      out = [(-0.02, 0.0), (0.02, 0.0), (0.01, -0.05), (0.45 * w_, -0.14), (0.5 * w_, -0.45 * hs), (0.4 * w_, -0.8 * hs), (0.15 * w_, -hs), (-0.15 * w_, -hs), (-0.4 * w_, -0.8 * hs), (-0.5 * w_, -0.45 * hs), (-0.45 * w_, -0.14), (-0.01, -0.05)]
      prism_xz([(x_ + u, zt_ + v) for u, v in out], sy * yr - 0.006, sy * yr + 0.006, 'fish_smoked')
  # the fire: a ring of field stones, an ash bed inside it, a few charred lumps of green wood on the ash
  R = F['ring_r']
  for k in range(11):
    a = 2 * math.pi * k / 11; stone((math.cos(a) * R, math.sin(a) * R, 0.0), (0.2 * rnd.uniform(0.85, 1.15), 0.15 * rnd.uniform(0.85, 1.15), 0.12 * rnd.uniform(0.8, 1.1)), yaw=a + math.pi / 2, mat='fire_stone', round_=0.11)   # dark, rounded: pale grey cubes read as concrete blocks
  heap((0, 0, 0.0), R - 0.12, F['ash_h'], 'ash', seg=18)
  for k in range(5):   # charred green sticks laid in a star, their ends meeting over the middle of the ash
    a = 2 * math.pi * k / 5 + 0.3
    tube([V3((math.cos(a) * r_, math.sin(a) * r_, 0.09 - (r_ - 0.06) * 0.06 / 0.26)) for r_ in (0.06, 0.15, 0.24, 0.32)], 0.025, 'char', taper=0.3, seg=8, wide=1.0, tall=1.0)
  feat('fire', 'control', V3((0, 0, F['ash_h'] + 0.03)), reach_from='stoke', tags=['smouldering fire'], does='green wood smoulders: smoke, little flame')
  feat('rack', 'control', V3((0, yr, zr)), reach_from='hang', tags=['rack', 'fish'], does='split fish hang in the smoke to dry')
  USE.append(('stoke', 0.0, -(R + 0.35), 0.0)); USE.append(('hang', 0.35, yr + 0.55, 0.0))
  print('WORKS_SMOKE rack %.2f m over the ash, rack poles %.2f m apart, %d strips' % (zr - F['ash_h'], 2 * yr, 2 * n))

# Fire and holes by hand, built assembled and in use (the rest pose is the working pose: the device recipe on 0pmsp1 has
# the bow drill as a kit lying on the ground; this is the same kit set up and running, with its moving parts rigged).
# Each declares the law its moving parts follow, for works/rig.py:
#   bow drill   - the bow slides; the thong wrapped once round the spindle turns it by bow travel / wrap radius
#                 (couple kind 'cord': no slip, both ways)
#   pump drill  - the spindle turns; the crossbar rides down as the two cords unwind and is lifted again as the
#                 flywheel's momentum winds them the other way (couple kind 'twist': each cord's free length = its rest
#                 length + wrap radius x turns unwound); the wound turns sink into the spindle as they pay out (morph)
#   fire plough - the shaft's blunt tip runs up and down the groove it has worn in the board (groove declared, so the
#                 rig checks the tip stays in it)
_mat('char', None, 'brown_mud_02', 8.0, target=(0.018, 0.016, 0.015), contrast=0.6)
_mat('char_dust', None, 'brown_mud_02', 10.0, target=(0.05, 0.035, 0.026), contrast=0.7)
_mat('tinder', None, 'hessian_230', 10.0, target=(0.27, 0.2, 0.12), contrast=0.8)
_mat('shell', None, 'rock_boulder_dry', 5.0, target=(0.45, 0.42, 0.36), contrast=0.5)
_mat('flint', None, 'rock_face_03', 6.0, target=(0.055, 0.055, 0.06), contrast=0.7, rough=0.35)

def prism(pts, z0, z1):
  """a straight prism over a plan outline (cutters: notches, grooves)"""
  bm = bmesh.new(); bot = [bm.verts.new((x, y, z0)) for x, y in pts]; top = [bm.verts.new((x, y, z1)) for x, y in pts]
  bm.faces.new(bot[::-1]); bm.faces.new(top)
  for k in range(len(pts)): bm.faces.new((bot[k], bot[(k + 1) % len(pts)], top[(k + 1) % len(pts)], top[k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cutter', me); bpy.context.collection.objects.link(o); return o

def heap(c, r, h, mat, seg=20):
  """a little slumped heap (dust, ash, shavings) standing on c"""
  bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r * 0.15, depth=h)
  bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=2, use_grid_fill=True)
  ph = V3((rnd.uniform(0, 9), rnd.uniform(0, 9), 0))
  for v in bm.verts:
    v.co.z += h / 2; k = max(0.0, v.co.z) / h; rr = math.hypot(v.co.x, v.co.y)
    if v.co.z > 1e-5: v.co.z = h * (1 - min(1.0, rr / r)) ** 1.6 * (1 + 0.25 * mathutils.noise.noise(v.co * 60 + ph))   # dome, not a cone
  for v in bm.verts: v.co += V3(c)
  me = bpy.data.meshes.new('heap'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('heap', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)

def nest(c, R, h, mat, n=34):
  """a tinder nest: shredded inner bark and dry grass, strands curled round into a bowl (a ball read as a pebble)"""
  for k in range(n):
    a0 = rnd.uniform(0, 2 * math.pi); sw = rnd.uniform(1.4, 2.8) * rnd.choice((-1, 1)); rr = R * rnd.uniform(0.35, 1.0); ph = rnd.uniform(0, 6)
    pts = []
    for q in range(8):
      a = a0 + sw * q / 7; r_ = rr * (1 + 0.12 * math.sin(q * 1.7 + ph))
      pts.append(V3((c[0] + math.cos(a) * r_, c[1] + math.sin(a) * r_ * 0.85, c[2] + 0.002 + h * (r_ / R) ** 1.6 * rnd.uniform(0.6, 1.0))))
    tube(pts, rnd.uniform(0.0012, 0.0024), mat, taper=0.4, seg=4, wide=1.8, tall=0.45)
  heap((c[0], c[1], c[2]), R * 0.75, h * 0.25, mat, seg=14)   # matted fibre in the bottom of the bowl

def socket(board, c, r, depth, top, notch_to=None, charred=True, notch_deg=50, burn=0.0035):
  """a burned drill socket in a hearth board (round, dished), with its V notch out to the board's edge (notch_to: the
  edge's y) where the hot dust collects; charred: a black ring of burn round the rim (burn: its thickness, and its
  gap from the rim; a thin hand drill socket takes a finer ring that keeps clear of the spindle)"""
  bore(board, (c[0], c[1], top - depth), (c[0], c[1], top + 0.01), r)
  if notch_to is not None:
    h = math.tan(math.radians(notch_deg / 2)); d_ = notch_to - c[1]; L_ = abs(d_) + 0.004; s_ = 1 if d_ > 0 else -1
    _cut_uv(board, prism([(c[0], c[1]), (c[0] - L_ * h, c[1] + s_ * L_), (c[0] + L_ * h, c[1] + s_ * L_)], -0.002, top + 0.01))
  if charred:   # the burn: a thin black ring lying on the board round the socket, broken where the notch is
    n_ = 28; pts = []
    for k in range(n_ + 1):
      a = 2 * math.pi * k / n_
      if notch_to is not None and abs(((a - (math.pi / 2 if notch_to > c[1] else -math.pi / 2)) + math.pi) % (2 * math.pi) - math.pi) < math.radians(notch_deg / 2 + 8): pts.append(None); continue
      pts.append(V3((c[0] + math.cos(a) * (r + burn + 0.0005), c[1] + math.sin(a) * (r + burn + 0.0005), top + 0.0006)))
    run = []
    for p in pts + [None]:
      if p is None:
        if len(run) > 2: tube(run, burn, 'char', taper=0.0, seg=5, wide=1.4, tall=0.2)
        run = []
      else: run.append(p)

def bow_drill():
  """era I bow drill, set up and running (original design): a cedar-soft hearth board on the ground with a fresh
  socket and two burned-out ones, each notched to the edge; a straight spindle upright in the socket, its top in the
  greased hollow of a bearing stone held down by the left hand; a curved hazel bow with a rawhide thong wrapped once
  round the spindle (spindle outside the thong, so the bow clears it); the ember dust gathering on bark under the notch,
  a tinder nest ready beside"""
  rs, Ls = F['spindle_r'], F['spindle_l']; cr = F['cord_r']; rc = rs + cr; S = F['stroke_m']
  bl, bt, bw = F['board_l'], F['board_t'], F['board_w']; xs = F['socket_x']; edge = F['socket_edge_m']
  yb = -edge + bw / 2   # board centre y: the socket (y 0) sits edge m from the board's -y edge
  board = panel(V3((0, yb, bt / 2)), (bl, bw, bt), F.get('hearth_wood', 'pine'), bevel=0.08)
  sd = F['socket_depth']; z0 = bt - sd
  socket(board, (xs, 0), rs + 0.0008, sd, bt, notch_to=-edge)
  for k, dx in enumerate((0.075, 0.15)):   # worn-through sockets from earlier fires, further along the board
    socket(board, (xs + dx, 0), rs + 0.001, 0.007 + 0.002 * k, bt, notch_to=-edge)
  # ember catch: a curl of bark on the ground right under the notch's mouth, the black dust heaped on it and in the notch
  panel(V3((xs, -edge - 0.032, 0.002)), (0.075, 0.06, 0.004), 'oak_log', yaw=rnd.uniform(-0.1, 0.1), bevel=0.3)
  heap((xs, -edge - 0.012, 0.004), 0.012, 0.008, 'char_dust'); heap((xs, -edge + 0.004, 0.0), 0.0065, 0.009, 'char_dust', seg=12)
  # tinder nest of shredded inner bark, beside the board's far end
  nest((bl / 2 - 0.05, -edge - 0.085, 0.0), 0.045, 0.035, 'tinder')
  # spindle: straight, worked true (a wobbling spindle throws the bow), rounded into the socket, pointed into the stone
  zt = z0 + Ls
  tube([V3((xs, 0, z0 + k * Ls / 11)) for k in range(12)], rs, F.get('spindle_wood', 'pine'), taper=0.0, seg=12, wide=1.0, tall=1.0)
  # bearing stone: a fist-sized cobble with a pecked, greased hollow the spindle top turns in
  zbs = zt - F['bearing_socket']
  bs = stone((xs + 0.008, 0.004, zbs), (0.105, 0.082, 0.036), yaw=0.3, mat=_mat('bearing_cobble', None, 'rock_face_03', 3.0, target=(0.09, 0.085, 0.08), contrast=0.6), round_=0.22)   # 13 Dec CPU pre-check: the field_a cobble shot near white beside the board (bow drill untypical 0.15)
  bore(bs, (xs, 0, zbs - 0.005), (xs, 0, zt + 0.002), rs + 0.0008)
  # its own node (a fixed 'rigid' link: still while drilling), so the rest pose can set it down beside the board
  link('bearing', [box_r((xs - 0.08, -0.075, zbs - 0.012), (xs + 0.095, 0.08, zbs + 0.06))], (None, V3((xs, 0, zbs))), (None, V3((xs, 0, zbs + 0.03))), 'rigid')
  # bow: a seasoned hazel branch, thick at the grip, its tips notched for the thong; the thong runs straight to the
  # spindle, wraps once round it (spindle outside the thong) and back to the far tip
  zb = F['cord_z']; zA, zB = zb + 0.004, zb - 0.004; xA, xB = xs - F['near_tip_m'] - S, xs + F['near_tip_m']   # rest: the bow pushed to its far end
  dep = F['bow_depth']; L_ = xB - xA; rA, rB = F['bow_r'], F['bow_r'] * 0.6   # the grip end is the branch's butt
  def bow_at(u):   # stave centre between the tie points (u 0..1; the ends run 3.5 cm past them and curl in a little)
    y_ = rc + 0.0005 + rA + (rB - rA) * min(1.0, max(0.0, u)) + max(-0.004, 4 * dep * u * (1 - u))
    return V3((xA + L_ * u, y_, zA + (zB - zA) * u + 0.005 * math.sin(u * 7)))
  e_ = 0.035 / L_; pts = [bow_at(-e_ + (1 + 2 * e_) * k / 18) for k in range(19)]
  tube(pts, rA * (1 + 0.035 / L_ * 0.4), 'hazel', taper=0.4, seg=10, wide=1.0, tall=1.0)
  lash(bow_at(0.0), V3((1, 0, 0)), rA * 1.02); lash(bow_at(1.0), V3((1, 0, 0)), rB * 1.05)
  zA, zB = bow_at(0.0).z, bow_at(1.0).z; ys = rc + rA
  TA, TB = V3((xs - 0.0015, rc, zA)), V3((xs + 0.0015, rc, zB))
  # the wrap (turns with the spindle: it is round, so it looks the same however far it has gone)
  tube([V3((xs + rc * math.cos(math.pi / 2 - 2 * math.pi * t), rc * math.sin(math.pi / 2 - 2 * math.pi * t), zA + (zB - zA) * t)) for t in [k / 24 for k in range(25)]], cr, 'hide', taper=0.0, seg=6, wide=1.0, tall=1.0)
  pa, pb = V3((xA, rc, zA)), V3((xB, rc, zB))
  tube([pa, pa + (TA - pa) * 0.5, TA], cr, 'hide', taper=0.0, seg=6, wide=1.0, tall=1.0); tube([TB, TB + (pb - TB) * 0.5, pb], cr, 'hide', taper=0.0, seg=6, wide=1.0, tall=1.0)
  link('thong_near', [cyl_r(pa - V3((0.012, 0, 0)), TA + V3((0.004, 0, 0)), 0.006)], ('bow', pa), (None, TA), 'rope')
  link('thong_far', [cyl_r(TB - V3((0.004, 0, 0)), pb + V3((0.012, 0, 0)), 0.006)], ('bow', pb), (None, TB), 'rope')
  # movers: the bow (driven by the right arm) and the spindle it turns
  hb = 0.03; lo_y = rc - 0.006
  mover('bow', 'slide', (1, 0, 0), (xA, ys, zb), [box_r((xA - 0.06, lo_y, zb - hb), (xs - 0.03, ys + dep + 0.04, zb + hb)), box_r((xs + 0.03, lo_y, zb - hb), (xB + 0.06, ys + dep + 0.04, zb + hb)),
                                                  box_r((xs - 0.04, rc + 0.012, zb - hb), (xs + 0.04, ys + dep + 0.04, zb + hb))],
        'bow', reach_from='drill', whole=True, path=[[S, 0, 0]], travel_m=S)
  mover('spindle', 'rotate', (0, 0, 1), (xs, 0, 0), [cyl_r((xs, 0, z0 - 0.0005), (xs, 0, z0 + 0.02), rs + 0.0006), cyl_r((xs, 0, z0 + 0.02), (xs, 0, zt + 0.0005), rc + 0.004)],
        'drill', reach_from='drill', whole=True, journal_r=rs, rpm_work=[300, 1800],
        couple={'to': 'bow', 'kind': 'cord', 'r': rc, 'at': TA})
  feat('bow_grip', 'control', V3((xA + 0.07, ys + 0.02, zb)), reach_from='drill', tags=['bow'], does='saw the bow back and forth, level, the full length of the thong')
  feat('bearing_stone', 'control', V3((xs, 0, zt + 0.02)), reach_from='drill', tags=['bearing_block'], does='press down on the spindle; the left wrist braced on the shin')
  feat('ember', 'control', V3((xs, -edge - 0.012, 0.01)), reach_from='drill', tags=['ember', 'notch'], does='black dust packs the notch and smokes on its own when it is an ember: tip it into the tinder')
  feat('tinder_nest', 'control', V3((bl / 2 - 0.05, -edge - 0.085, 0.03)), reach_from='drill', tags=['tinder'], does='fold the ember into it and blow')
  USE.append(('drill', xs - 0.17, 0.33, 0.0)); USE.append(('kneel', xs - 0.17, 0.33, 0.0))
  print('WORKS_BOWDRILL spindle r %.4f wrap r %.4f stroke %.2f turns/stroke %.1f' % (rs, rc, S, S / (2 * math.pi * rc)))


def _pump_drop(a0, b0, th, L, u, axis=(0, 0, 1)):
  """crossbar drop q (m along u) that keeps a cord of free length L from the bar end a0 to the leave point b0 turned th
  about the spindle axis (through the origin's x, y)"""
  c, s_ = math.cos(th), math.sin(th); b = V3((b0.x * c - b0.y * s_, b0.x * s_ + b0.y * c, b0.z)); d = a0 - b; du = d.dot(u)
  return -du + math.sqrt(max(0.0, du * du - d.length_squared + L * L))

def pump_drill():
  """era I pump drill boring a shell bead (original design): an oak spindle with a flint point lashed into its split
  foot, a ground stone flywheel low on it, an oak crossbar riding loose on the spindle, a rawhide cord from each end of
  the bar up to the spindle's head, wound round it. Pressing the bar down unwinds the cords and spins the drill; the
  flywheel carries on and winds them the other way, lifting the bar for the next stroke. On a hewn oak block, with a
  string of finished beads and blanks beside it"""
  rs = F['spindle_r']; cr = F['cord_r']; rc = rs + cr; a_ = F['bar_half'] - 0.015; Th = F['wound_turns'] * 2 * math.pi
  hb = F['block_h']; zt0 = hb + F['bead_t'] - F['bored_m']   # point tip
  oak = F.get('wood', 'oak')
  panel(V3((0, 0, hb / 2)), (F['block_l'], F['block_w'], hb), oak, bevel=0.1)
  bead = disc(V3((0, 0, hb + F['bead_t'] / 2)), F['bead_r'], F['bead_t'], 'shell', seg=32); bore(bead, (0, 0, zt0 - 0.002), (0, 0, hb + F['bead_t'] + 0.002), 0.0022)
  for k in range(5):   # blanks waiting, chipped roundish
    a = 0.6 + k * 0.5; disc(V3((0.075 + 0.03 * math.cos(a), -0.05 + 0.028 * math.sin(a) + 0.01 * k, hb + F['bead_t'] / 2)), F['bead_r'] * rnd.uniform(0.85, 1.05), F['bead_t'], 'shell', seg=10)
  # finished beads strung on a thong, lying on the block
  sp = [V3((-0.12 + 0.022 * k, 0.055 + 0.012 * math.sin(k * 0.8), hb + 0.0112)) for k in range(9)]
  tube(sp, 0.0012, 'hide', taper=0.0, seg=5, wide=1.0, tall=1.0)
  for k in range(1, 8): ring(sp[k], 0.0075, 0.0035, 'shell', seg=14, rseg=6, axis='x')   # threaded: holes along the thong
  # the drill: flint point lashed into the split foot, the shaft, the flywheel, the head with the cord tie
  zf = F['fly_z']; zl = F['leave_z']; zh = zl + F['wound_turns'] * F['wrap_pitch']; ztop = zh + 0.02
  zb0 = F['shaft_foot_z']
  tube([V3((0, 0, zt0 + 0.0015)), V3((0, 0, zt0 + 0.012)), V3((0, 0, zb0 + 0.008))], 0.0045, 'flint', taper=0.0, seg=8, wide=0.75, tall=1.0)   # the point, knapped flat
  tube([V3((0, 0, zb0 + k * (ztop - zb0) / 15)) for k in range(16)], rs, oak, taper=0.0, seg=12, wide=1.0, tall=1.0)
  lash(V3((0, 0, zb0 + 0.012)), V3((0, 0, 1)), rs * 1.05)
  fly = disc(V3((0, 0, zf)), F['fly_r'], F['fly_t'], F.get('fly_mat', 'granite_b'), seg=48); bore(fly, (0, 0, zf - 0.03), (0, 0, zf + 0.03), rs + 0.0004)
  lash(V3((0, 0, zf + F['fly_t'] / 2 + 0.006)), V3((0, 0, 1)), rs * 1.05)   # a wrap of sinew holding the stone up
  lash(V3((0, 0, zh + 0.013)), V3((0, 0, 1)), rs * 1.05)   # the cords' tie at the head (clear of the wound turns' region)
  # crossbar: oak, thicker at the middle where it is bored for the spindle, ends drilled for the cords
  zb = F['bar_z']; bar_ = panel(V3((0, 0, zb)), (2 * F['bar_half'], F.get('bar_w', 0.03), F.get('bar_t', 0.022)), oak, bevel=0.2)
  boss = panel(V3((0, 0, zb)), (0.055, F.get('bar_w', 0.03) + 0.012, F.get('bar_t', 0.022) + 0.008), oak, bevel=0.25)
  for o_ in (bar_, boss): bore(o_, (0, 0, zb - 0.03), (0, 0, zb + 0.03), rs + 0.0035)
  for sx in (-1, 1): bore(bar_, (sx * a_, 0, zb - 0.03), (sx * a_, 0, zb + 0.03), cr + 0.0008)
  # cords: wound F['wound_turns'] round the head (two interleaved helices, opposite sides), leaving at zl on +x and -x
  for k, sx in enumerate((1, -1)):
    a0 = 0.0 if sx > 0 else math.pi
    tube([V3((rc * math.cos(a0 - Th * (1 - t)), rc * math.sin(a0 - Th * (1 - t)), zh - (zh - zl) * t)) for t in [q / 36 for q in range(37)]], cr, 'hide', taper=0.0, seg=6, wide=1.0, tall=1.0)
  ends, leaves = [], []
  for sx, nm in ((1, 'cord_a'), (-1, 'cord_b')):
    pa = V3((sx * a_, 0, zb + 0.011)); pb = V3((sx * rc, 0, zl)); ends.append(pa); leaves.append(pb)
    tube([pa + V3((0, 0, -0.004)), pa, pa + (pb - pa) * 0.5, pb], cr, 'hide', taper=0.0, seg=6, wide=1.0, tall=1.0)   # out of the bar's hole, up to the spindle
    ring(pa + V3((0, 0, -0.024)), 0.004, 0.0022, 'hide', seg=10, rseg=5)   # the stop knot under the bar (rides with the bar)
    link(nm, [cyl_r(pa, pb + (pb - pa).normalized() * 0.004, 0.0055)], ('bar', pa), ('spindle', pb), 'rope')
  # the bar's travel: the twist law at the unwound bottom (cords fully paid out, the spindle Th round)
  L0 = (ends[0] - leaves[0]).length; u = V3((0, 0, -1)); travel = _pump_drop(ends[0], leaves[0], Th, L0 + rc * Th, u)
  # movers (the wound turns before the spindle: the spindle's region would take them)
  mover('wound', 'rotate', (0, 0, 1), (0, 0, 0), [cyl_r((0, 0, zl - 0.005), (0, 0, zh + 0.003), rc + 0.004)], 'drill', whole=True, parent='spindle',
        wind={'of': 'bar', 'sink_r': rs * 0.4})
  mover('flywheel', 'rotate', (0, 0, 1), (0, 0, 0), [cyl_r((0, 0, zf - F['fly_t'] / 2 - 0.004), (0, 0, zf + F['fly_t'] / 2 + 0.004), F['fly_r'] + 0.01)], 'drill', whole=True, parent='spindle', flywheel=True)
  mover('bar', 'slide', (0, 0, -1), (0, 0, zb), [box_r((-F['bar_half'] - 0.01, -0.03, zb - 0.02), (F['bar_half'] + 0.01, 0.03, zb + 0.02))], 'drill', reach_from='bore', whole=True,
        path=[[0, 0, -travel]], travel_m=travel, couple={'to': 'spindle', 'kind': 'twist', 'r': rc, 'wound_rad': Th, 'links': ['cord_a', 'cord_b']})
  mover('spindle', 'rotate', (0, 0, 1), (0, 0, 0), [cyl_r((0, 0, zt0 + 0.0012), (0, 0, ztop + 0.004), rs + 0.005)], 'drill', reach_from='bore', whole=True,
        journal_r=rs, rpm_work=[150, 900], momentum={'lift': 'bar', 'drag_nm': F['coast_drag_nm']})
  feat('crossbar', 'control', V3((a_ * 0.6, 0, zb)), reach_from='bore', tags=['crossbar'], does='press down smoothly, ease off and let the flywheel wind it back up')
  feat('point', 'control', V3((0, 0, zt0)), reach_from='bore', tags=['flint_point', 'bead'], does='the flint point bores through the shell blank')
  USE.append(('bore', 0.0, 0.42, 0.0)); USE.append(('kneel', 0.0, 0.42, 0.0))
  print('WORKS_PUMPDRILL wound %.1f turns, cord %.3f m, stroke %.3f m, flywheel R %.3f' % (F['wound_turns'], L0, travel, F['fly_r']))


def fire_plough():
  """era I fire plough (original design): a split softwood board lying on the ground, a straight groove worn the
  length of it, polished and charred, the dust shoved into a heap at its far end; a hardwood shaft held at a low angle
  with both hands, its tip rubbed blunt to fit the groove, driven hard up and down it until the heap smokes"""
  bl, bw, bt = F['board_l'], F['board_w'], F['board_t']; gw, gd = F['groove_w'], F['groove_d']; g0, g1 = F['groove_x']
  tr = F['tip_r']; S = F['stroke_m']; Ls = F['shaft_l']; ang = math.radians(F['shaft_deg'])
  board = panel(V3((0, 0, bt / 2)), (bl, bw, bt), F.get('board_wood', 'pine'), bevel=0.1)
  zg = bt - gd
  # the groove: straight, round-ended, U-bottomed (a cut box and a round cutter along it)
  _cut_uv(board, prism([(g0 + gw / 2, -gw / 2), (g1 - gw / 2, -gw / 2), (g1 - gw / 2, gw / 2), (g0 + gw / 2, gw / 2)], zg, bt + 0.01))
  for x_ in (g0 + gw / 2, g1 - gw / 2): bore(board, (x_, 0, zg), (x_, 0, bt + 0.01), gw / 2)
  # polished black floor of the groove, and the burn spreading onto the board round its far end
  panel(V3(((g0 + g1) / 2, 0, zg + 0.0004)), (g1 - g0 - 0.01, gw - 0.0025, 0.0008), 'char', bevel=0.3)
  for sy in (-1, 1): tube([V3((g1 - 0.06 + 0.012 * k, sy * (gw / 2 + 0.003), bt + 0.0005)) for k in range(5)], 0.003, 'char', taper=0.0, seg=5, wide=1.4, tall=0.2)
  heap((g1 + 0.006, 0, zg), 0.017, bt - zg + 0.011, 'char_dust')
  nest((g1 + 0.1, -bw / 2 - 0.07, 0.0), 0.048, 0.038, 'tinder')
  # the shaft: from the rubbed tip (resting at the groove's near end) back and up to the hands
  tip = V3((g0 + F['tip_back_m'], 0, zg + tr)); d_ = V3((-math.cos(ang), 0, math.sin(ang))); butt = tip + d_ * Ls
  tube([butt + (tip - butt) * (k / 12) for k in range(13)], F['shaft_r'], F.get('shaft_wood', 'oak'), taper=1 - tr / F['shaft_r'], seg=12, wide=1.0, tall=1.0)
  bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=8, radius=tr, location=tip); o = bpy.context.object
  o.data.uv_layers.new(); log_uv(o); finish(o, F.get('shaft_wood', 'oak'))
  mover('shaft', 'slide', (1, 0, 0), tip, [cyl_r(tip - d_ * 0.012, butt + d_ * 0.012, F['shaft_r'] + 0.008)], 'plough', reach_from='plough', whole=True,
        path=[[S, 0, 0]], travel_m=S, tip=tip, tip_r=tr,
        groove={'a': V3((g0, 0, zg)), 'b': V3((g1, 0, zg)), 'w': gw},
        flex=[box_r((g0 - 0.004, -gw / 2 - 0.0015, zg - 0.001), (g1 + 0.004, gw / 2 + 0.0015, bt + 0.0015))])   # the tip rubs the groove: that is the work
  feat('shaft_grip', 'control', butt + d_ * -0.04, reach_from='plough', tags=['shaft'], does='both hands, arms straight: drive the tip up and down the groove, harder and faster as it smokes')
  feat('ember', 'control', V3((g1 + 0.006, 0, bt + 0.006)), reach_from='plough', tags=['ember', 'groove'], does='the dust heap at the end of the groove smoulders into an ember')
  USE.append(('plough', butt.x - 0.08, 0.16, 0.0)); USE.append(('kneel', butt.x - 0.08, 0.16, 0.0))
  print('WORKS_PLOUGH groove %.3f x %.3f x %.3f, tip r %.4f, stroke %.2f' % (g1 - g0, gw, gd, tr, S))


_mat('stalk', None, 'bark_brown_02', 9.0, target=(0.30, 0.27, 0.19), contrast=0.45)   # a dry, peeled flower stalk: pale straw-grey
_mat('cedar', None, 'rough_wood', 3.0, target=(0.21, 0.16, 0.12), contrast=0.8)       # a split of soft cedar-like wood, weathered (13 Dec CPU pre-check: 0.22/0.14/0.095 read sat 0.58 vs real 0.43)
_mat('sinew', None, 'brown_leather', 10.0, target=(0.33, 0.25, 0.15), contrast=0.5)  # dried sinew: amber, a little translucent-looking

def hand_drill():
  """era I hand drill, set up and running (original design): a thin split of soft cedar-like wood lying on the ground,
  one fresh socket and two older ones burned along it, each with its V notch to the edge; a long compound spindle
  standing in the fresh socket: a straight, peeled flower stalk (light, so it spins up at once) with a short
  foreshaft of the hearth's own soft wood seated in its pith and bound with sinew, its foot rubbed round into the
  socket. Both palms roll the stalk back and forth between them, pressing down, and slide down it as they go; at the
  bottom they jump back to the top and carry on. The black dust gathers on a curl of bark under the notch, a tinder
  nest of shredded bark waits beside.
  Rig (works/rig.py): the spindle is turned by the palms ('palms': no slip, so the rim moves with each palm, both
  ways; the palms' height runs from 'top' down to 'low' through the clip); 'socket' declared, so the rig checks the
  foot stays in it"""
  rs, Ls = F['spindle_r'], F['spindle_l']; bl, bw, bt = F['board_l'], F['board_w'], F['board_t']; xs = F['socket_x']; edge = F['socket_edge_m']
  sd = F['socket_depth']; z0 = bt - sd; rf = F['fore_r']; Lf = F['fore_l']; hw = F['hand_w']
  yb = -edge + bw / 2
  board = panel(V3((0, yb, bt / 2)), (bl, bw, bt), F.get('hearth_mat', 'cedar'), bevel=0.15)
  rsock = rf + 0.0008
  socket(board, (xs, 0), rsock, sd, bt, notch_to=-edge, notch_deg=F['notch_deg'], burn=0.0016)
  for k, dx in enumerate((0.055, 0.11)):   # older sockets further along: one shallow, one burned right through to the ground
    socket(board, (xs + dx, 0), rsock + 0.0006 * (k + 1), (0.006, bt + 0.002)[k], bt, notch_to=-edge, notch_deg=F['notch_deg'] + 6 * k, burn=0.0016)
  # ember catch: a curl of dry bark under the notch's mouth, the black dust heaped on it and packed in the notch
  panel(V3((xs, -edge - 0.026, 0.002)), (0.06, 0.045, 0.004), 'oak_log', yaw=rnd.uniform(-0.12, 0.12), bevel=0.3)
  heap((xs, -edge - 0.01, 0.004), 0.009, 0.006, 'char_dust'); heap((xs, -edge + 0.0015, 0.0), 0.0035, min(bt - 0.001, 0.007), 'char_dust', seg=12)
  nest((bl / 2 - 0.045, -edge - 0.07, 0.0), 0.04, 0.032, 'tinder')
  # the spindle: foreshaft (a little thinner than the stalk, so it is the foot that wears, not the stalk) seated in the
  # stalk's pith, the joint bound with sinew; the stalk's top end rounded off so it does not cut the palms
  zt = z0 + Ls; zj = z0 + Lf
  tube([V3((xs, 0, z0 + 0.0003 + k * (zj + 0.012 - z0) / 6)) for k in range(7)], rf, F.get('fore_mat', 'cedar'), taper=0.0, seg=12, wide=1.0, tall=1.0)
  tube([V3((xs, 0, zj + k * (zt - zj) / 20)) for k in range(21)], rs, 'stalk', taper=0.06, seg=14, wide=1.0, tall=1.0)
  for k, zz in enumerate((zj + 0.004, zj - 0.004)):   # two bands of sinew over the joint
    tube([V3((xs + (rs + 0.0007) * math.cos(a_), (rs + 0.0007) * math.sin(a_), zz + 0.0035 * a_ / (2 * math.pi) * 0.9)) for a_ in [2 * math.pi * q / 16 * 3 for q in range(17)]],
         0.0007, 'sinew', taper=0.0, seg=5, wide=1.0, tall=1.0)
  # movers: the spindle (both palms roll it); the palms' run, from the top of the stalk down to a hand's width above
  # the board (knuckles clear of it), is declared for the rig and for the people who hold it
  ztop_p = zt - hw / 2 - 0.012; zlow_p = bt + F['bottom_clear_m'] + hw / 2
  face = V3((xs, F['kneel_y'], 0.0))
  mover('spindle', 'rotate', (0, 0, 1), (xs, 0, 0), [cyl_r((xs, 0, z0 - 0.0005), (xs, 0, bt + 0.0015), rsock - 0.0002), cyl_r((xs, 0, bt + 0.0015), (xs, 0, zt + 0.002), rs + 0.004)],
        'drill', reach_from='drill', whole=True, journal_r=rf, rpm_work=F['rpm_work'],
        tip=V3((xs, 0, z0 + 0.0003)), tip_r=rf, socket={'c': V3((xs, 0, z0)), 'r': rsock, 'notch': V3((xs, -edge, z0))},
        palms={'top': V3((xs, 0, ztop_p)), 'low': V3((xs, 0, zlow_p)), 'face': face, 'r': rs, 'hand_w': hw})
  feat('palms', 'control', V3((xs, 0, ztop_p)), reach_from='drill', tags=['spindle', 'palms'], does='flat palms either side of the stalk, rub them back and forth pressing down; when they reach the bottom, jump back to the top')
  feat('foot_hold', 'control', V3((bl / 2 - 0.03, yb, bt)), reach_from='drill', tags=['hearth_board'], does='the left foot pins the far end of the board')
  feat('ember', 'control', V3((xs, -edge - 0.01, 0.008)), reach_from='drill', tags=['ember', 'notch'], does='the dust packs the notch and smokes on its own when it is an ember: tip it into the tinder')
  feat('tinder_nest', 'control', V3((bl / 2 - 0.045, -edge - 0.07, 0.03)), reach_from='drill', tags=['tinder'], does='fold the ember into it and blow')
  USE.append(('drill', xs, F['kneel_y'], 0.0)); USE.append(('kneel', xs, F['kneel_y'], 0.0))
  print('WORKS_HANDDRILL stalk r %.4f, foreshaft r %.4f, spindle %.3f m, palm run %.3f m, socket %.1f mm from the edge' % (rs, rf, Ls, ztop_p - zlow_p, edge * 1000))


{'log_bridge': log_bridge, 'well_windlass': well_windlass, 'kick_wheel': kick_wheel, 'wattle_fence': wattle_fence, 'updraught_kiln': updraught_kiln, 'forge_bellows': forge_bellows, 'treadwheel_crane': treadwheel_crane, 'water_mill': water_mill, 'timber_jetty': timber_jetty, 'power_pole': power_pole, 'rail_track': rail_track, 'warp_loom': warp_loom, 'steam_engine': steam_engine, 'dry_stone_wall': dry_stone_wall, 'sett_road': sett_road, 'post_mill': post_mill, 'lift_pump': lift_pump, 'bow_drill': bow_drill, 'pump_drill': pump_drill, 'fire_plough': fire_plough, 'hand_drill': hand_drill, 'canal_lock': canal_lock, 'brick_kiln': brick_kiln, 'stone_bridge': stone_bridge, 'street_lamp': street_lamp, 'hand_press': hand_press, 'bloomery': bloomery, 'palisade': palisade, 'dynamo': dynamo, 'stepping_stones': stepping_stones, 'aqueduct': aqueduct, 'animal_mill': animal_mill, 'oil_derrick': oil_derrick, 'anvil': anvil, 'town_gate': town_gate, 'tower_crane': tower_crane, 'quay_wall': quay_wall, 'oil_pipeline': oil_pipeline, 'dish_antenna': dish_antenna, 'line_shaft': line_shaft, 'robot_cell': robot_cell, 'launch_tower': launch_tower, 'runway': runway, 'motorway': motorway, 'sts_crane': sts_crane, 'station_platform': station_platform, 'transmission_tower': transmission_tower, 'smoking_rack': smoking_rack}[F['form']]()

# weigh every part (closed volume x its material's density) and write the sidecar the gate reads
def _vol(o):
  bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); v = abs(bm.calc_volume(signed=True)); c = sum((v_.co for v_ in bm.verts), V3()) / max(1, len(bm.verts)); bm.free(); return v, c
RHO = {'bearing_cobble': 2600, 'deck_pole': 750, 'log_bark': DENS.get('pine', 500), 'log_wood': DENS.get('pine', 500), 'log_end': DENS.get('pine', 500), 'stake_cut': 650, 'fire_stone': 2600, 'rack_pole': DENS.get('pine', 500), 'wattle_rod': 650, 'wattle_rod_b': 650, 'wattle_stake': 650, 'wattle_post': 750, 'gate_oak_grey': 750, 'pine': DENS.get('pine', 500), 'pine_log': DENS.get('pine', 500), 'oak': DENS.get('oak', 750), 'oak_log': DENS.get('oak', 750),
       'granite': DENS.get('granite', 2700), 'granite_b': DENS.get('granite', 2700), 'granite_c': DENS.get('granite', 2700), 'fly_grit': 2650, **{k_: 7850 for k_ in ('pipe_paint', 'valve_paint', 'galv_steel', 'wheel_paint', 'marker_paint')}, 'grating': 950, 'dish_panel': 200, 'dish_steel': 1500, 'dish_dark': 7850, 'shop_iron': 7200, 'shop_hollow': 1400, 'pulley_iron': 1000, 'shop_steel': 7850, 'belt_leather': 950, 'grind_stone': 2300, 'robot_paint': 1500, 'robot_dark': 3500, 'fence_yellow': 1500, 'fence_mesh': 7850, 'conv_belt': 1200, 'tote_plastic': 120, 'cab_paint': 350, 'platform_flag': 2400, 'coping_stone': 2500, 'station_brick': 1900, 'cast_green': 7200, 'canopy_roof': 7850, 'valance_cream': 500, 'bench_wood': 650, 'tower_leg': 1270, 'tower_steel': 7850, 'tower_arm': 2400, 'insulator_glass': 2500, 'acsr': 2600, 'footing_concrete': 2400, 'danger_plate': 7850, 'fish_smoked': 900, 'ash': 600, 'sts_paint': 700, 'sts_house': 150, 'trolley_paint': 250, 'sts_ballast': 4000, 'sts_dark': 2500, 'spreader_yellow': 400, 'container_red': 260, 'container_blue': 260, 'hoist_rope': 5000, 'road_asphalt': 2350, 'road_base': 2200, 'road_subbase': 2000, 'embank_soil': 1800, 'verge_grass': 1800, 'barrier_concrete': 2400, 'phone_orange': 800, 'runway_concrete': 2400, 'runway_rubber': 2400, 'shoulder_asphalt': 2300, 'runway_paint': 1500, 'light_yellow': 2700, 'edge_lens': 2500, 'pad_concrete': 2400, 'flame_concrete': 2400, 'tower_paint': 1300, 'arm_paint': 150, 'table_steel': 1500, 'ped_hollow': 1300, 'conv_frame': 2000, 'drum_steel': 2000, 'hide': 860,
       **{k_: DENS.get('granite', 2700) for k_ in ('field_a', 'field_b', 'field_c', 'field_d', 'field_moss')},
       'rope': DENS.get('rope', 1000), **{k_: 2300 for k_ in ('ashlar_a', 'ashlar_b', 'ashlar_c', 'ashlar_wet')}, 'towpath': 1800, 'lock_iron': 7200, 'canal_water': 0, 'kiln_brick': 1800, 'kiln_brick_sooty': 1800, 'green_brick': 1700, 'setting_core': 850, 'fired_brick': 1800, 'clam_daub': 1700, 'kiln_iron': 7200, 'bridge_ashlar': 2300, 'bridge_ashlar_wet': 2300, 'voussoir': 2300, 'bridge_road': 1900, 'bank_grass': 1800, 'river_bed': 2000, 'river_water': 0, 'aq_water': 0, 'lava_stone': 2600, 'meal': 550, 'derrick_pine': 500, 'anvil_iron': 7800, 'gate_oak': 750, 'crane_steel': 1700, 'crane_concrete': 2400, 'crane_black': 7850, 'quay_fill': 1800, 'quay_flag': 2300, 'harbour_sea': 0, 'rig_iron': 7800, 'drill_cable': 4500, 'lamp_iron': 2400, 'lamp_brass': 8500, 'mantle': 300, 'lamp_flag': 2400, 'lamp_glass': 2500, 'press_iron': 7200, 'dyn_iron': 7200, 'dyn_bed': 2600, 'dyn_steel': 7850, 'dyn_lam': 7650, 'dyn_copper': 8900, 'dyn_coil': 7000, 'dyn_brass': 8500, 'dyn_carbon': 1700, 'slate': 2800, 'furnace_clay': 1800, 'furnace_clay_burnt': 1800, 'smelt_charcoal': 250, 'tap_slag': 3300, 'roasted_ore': 2400, 'iron_bloom': 5500, 'press_steel': 7800, 'type_metal': 10000, 'parchment': 800, 'ink_slab': 2700, 'hazel': 650, 'hazel_b': 650, 'clay': DENS.get('clay', 1800), 'kiln_clay': DENS.get('clay', 1800), 'forge_clay': DENS.get('clay', 1800), 'charcoal': 250, 'grain': 750, 'sacking': 400, 'mill_water': 0, 'harbour_water': 0, 'pole_wood': DENS.get('pine', 500), 'porcelain': 2400, 'copper_wire': 8960, 'ballast': 1700, 'wool': 300, 'cast_iron': 7200, 'boiler_iron': 950, 'cyl_iron': 3200, 'chimney_iron': 600, 'bright_steel': 7850, 'brass': 8500, 'coal': 800, 'loom_clay': 1800, 'rail_steel': 7850, 'rail_head': 7850, 'quench_water': 0, 'sponge': 100, 'well_water': 0, 'hearting': 1700, 'sett_a': 2650, 'sett_b': 2650, 'sett_c': 2650, 'kerb': 2650, 'flag': 2400, 'sailcloth': 600, 'char': 250, 'char_dust': 300, 'tinder': 150, 'shell': 2700, 'flint': 2600, 'stalk': 300, 'cedar': 380, 'sinew': 1300}
vs_ = [o.matrix_world @ v.co for o in parts for v in o.data.vertices]; lo_ = V3([min(v[k] for v in vs_) for k in range(3)]); hi_ = V3([max(v[k] for v in vs_) for k in range(3)]); ext_ = hi_ - lo_
def _fr(p): return [round((p[k] - lo_[k]) / max(1e-6, ext_[k]), 5) for k in range(3)]
masses = []
for o in parts:
  mn = o.data.materials[0].name if o.data.materials else 'oak'; v, c = _vol(o); masses.append({'mat': mn, 'rho': RHO.get(mn, 700), 'v_m3': round(v, 6), 'frac': _fr(c)})
def _frv(x):   # V3 points inside couple/rope dicts and links -> box fractions (same frame as pivots)
  if isinstance(x, V3): return {'frac': _fr(x)}
  if isinstance(x, dict): return {k: _frv(v) for k, v in x.items()}
  if isinstance(x, (list, tuple)): return [_frv(v) for v in x]
  return x
def _regs(rs): return [{'cyl': [_fr(r_['cyl'][0]), _fr(r_['cyl'][1])], 'r': r_['r']} if 'cyl' in r_ else {'box': [_fr(r_['box'][0]), _fr(r_['box'][1])]} for r_ in rs]
mv = []
for m in MOVERS:
  regs = []
  for r_ in m['regions']:
    if 'cyl' in r_: regs.append({'cyl': [_fr(r_['cyl'][0]), _fr(r_['cyl'][1])], 'r': r_['r']})
    else: regs.append({'box': [_fr(r_['box'][0]), _fr(r_['box'][1])]})
  d_ = {k: _frv(v) for k, v in m.items() if k not in ('regions', 'pivot', 'flex')}; d_['pivot'] = _fr(m['pivot']); d_['regions'] = regs
  d_['flex'] = [{'box': [_fr(r_['box'][0]), _fr(r_['box'][1])]} if 'box' in r_ else {'cyl': [_fr(r_['cyl'][0]), _fr(r_['cyl'][1])], 'r': r_['r']} for r_ in m.get('flex', [])]; mv.append(d_)
lk = [{**{k: _frv(v) for k, v in l_.items() if k != 'regions'}, 'regions': _regs(l_['regions'])} for l_ in LINKS]
json.dump({'extent_m': [round(x, 5) for x in ext_], 'movers': mv, 'links': lk, 'masses': masses}, open(OUT[:-4] + '.works.json', 'w'), indent=1)
print('WORKS_SIDECAR movers', len(mv), 'links', len(lk), 'parts', len(masses), 'mass %.1f kg' % sum(x['rho'] * x['v_m3'] for x in masses))
