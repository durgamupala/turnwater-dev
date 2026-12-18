# Vehicles pipeline, forms (run inside invent/craft.py, which supplies bar/lash/jitter/grain_uv/finish/parts/USE/M/F/rnd
# and bakes the result): era vehicles built the way people of the era built them, to the real proportions in the spec.
#   travois - two long poles lashed crossed at the shoulder, dragged ends spread on the ground, a lashed stick
#             platform between them (a person or dog pulls at the crossing)
#   dugout  - one log, de-barked, its belly flattened, ends drawn up and pointed, hollowed to an even wall
#   raft    - whole logs side by side, two cross poles lashed over them at every log, a steering pole
#   sledge  - two split-wood runners swept up at the front, short uprights lashed to them carrying crossbars, a deck of
#             split slats along the crossbars, a bow bar joining the runner tips (pull rope ties there)
#   plankboat - era II-III clinker (lapstrake) rowing boat: overlapping strakes on a keel, stem and stern posts rising to
#             points, sawn frames inside, thwarts, wooden tholes and two oars; tarred dark near the waterline
#   bicycle - era V safety bicycle (original): diamond frame of painted steel tube, wire-spoked wheels with rubber tyres,
#             chain drive, leather saddle; built standing on both wheels
#   cart    - two solid wheels of three planks each (held by two battens, a raised nave), a fixed axle, a plank bed on
#             two long beams that run on forward as the A-frame draught pole, a yoke bar at the pole tip, low side boards
#   plankboat + fit.steam - era VI coastal steamer: carvel iron hull (fine/bilge fuller), deck, deckhouse, funnel, masts, boats, screw
#   motorcar - era V-VI two-seat motor car (original): ladder chassis on leaf springs, artillery wheels, bonnet and
#             radiator, wooden dash, lacquered body tub with leather bench, raked steering column, mudguards, lamps
#   glider  - era V primary glider (original): high fabric wing on struts over a wooden keel girder and skid, open seat,
#             girder boom to the tail, wire bracing; parked on its skid and one wingtip
#   biplane - era VI two-seat biplane (original): fabric fuselage, staggered wings, struts and wires, inline engine,
#             wooden propeller, V-strut undercarriage, tailskid; parked tail-down
# Frame while building: x along the length (front at +x), z up, ground at z = 0.
import bpy, bmesh, math, mathutils
from mathutils import Vector as V3
bb = F.get('hull_m') or F['bbox_m']; L_, W_, H_ = bb   # hull_m: hull only, when masts/rig make the overall bbox bigger


def open_vessel(c_top, size, mat, wall=0.008, round_=False):
  """an open-topped container (basket, cup holder, bucket, locker): box or cylinder with its top face removed, walls
  solidified. c_top = centre of the open top; size = (sx, sy, depth) or (r, r, depth)"""
  sx, sy, d = size; bm = bmesh.new()
  if round_: bmesh.ops.create_cone(bm, cap_ends=True, segments=20, radius1=sx, radius2=sx, depth=d)
  else:
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = V3((v.co.x * sx, v.co.y * sy, v.co.z * d))
  top = max(bm.faces, key=lambda f: f.calc_center_median().z); bmesh.ops.delete(bm, geom=[top], context='FACES')
  for v in bm.verts: v.co += c_top - V3((0, 0, d / 2))
  me = bpy.data.meshes.new('vessel'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('vessel', me); bpy.context.collection.objects.link(o)
  bpy.context.view_layer.objects.active = o; md = o.modifiers.new('w', 'SOLIDIFY'); md.thickness = wall; md.offset = 1.0
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='w')
  me.uv_layers.new(); log_uv(o); return finish(o, mat)


def anchor_stone(c, r, rope_to):
  """a holed killick stone with its rope led to a ring/cleat: the anchor of plank boats before iron"""
  st_ = _mat('anchor_stone', None, 'rock_boulder_dry', 2.0, target=(0.16, 0.15, 0.13), contrast=0.8)
  tube([c + V3((-r, 0, r * 0.7)), c + V3((0, 0, r * 0.75)), c + V3((r, 0, r * 0.7))], r * 0.8, st_, taper=0.0, seg=12, wide=1.0, tall=0.85)
  tube([c + V3((0, 0, r * 1.4)), c + (rope_to - c) * 0.5 + V3((0, 0, 0.05)), rope_to], 0.012, 'hide', taper=0.0, seg=5)
  for k in range(3): ring(c + V3((r * 1.9, 0, 0.012 + k * 0.022)), 0.12, 0.011, 'hide', seg=24, rseg=5).matrix_world = Matrix.Translation(c + V3((r * 1.9, 0, 0.012 + k * 0.022))) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-(c + V3((r * 1.9, 0, 0.012 + k * 0.022))))   # rope coil


MOVERS = []   # moving groups for the 60 fps motion check (vehicles/motion_check.py), declared by the forms
def mover(name, n0, kind='wheel', steer=False, suspended=True, objs=None, pivot=None, axis=None, open_deg=None, rest='shut', slide=None, plug=None,
          steer_pivot=None, bump_dir=None, phase=None, carries=None):
  """the parts made since len(parts) == n0 (or objs) move together: a wheel rolls (and steers, rides the suspension);
  a door / hatch / bonnet swings about its hinge (pivot, axis, signed open_deg) and stays its own node in the glb
  (craft.py splits it out after the bake, props/lod.py and fit_vehicle.py keep it, the game swings it).
  steer: True turns a car's wheel about a vertical kingpin through its centre; a vector (with steer_pivot, a point on the
  axis) is a raked steering head (a motorcycle's), and everything on it steers about that one line. kind 'steer': parts
  that steer and ride the suspension with a wheel but do not roll (fork, handlebar, mudguard). bump_dir: the line the
  suspension moves the wheel along (default straight up); phase: shared by a wheel and the parts that ride with it"""
  sa_ = (list(V3(steer).normalized()) if not isinstance(steer, bool) else [0, 0, 1]) if steer is not False and steer is not None else None
  m_ = {'name': name, 'objs': list(objs if objs is not None else parts[n0:]), 'kind': kind, 'steer_axis': sa_, 'suspended': suspended}
  if steer_pivot is not None: m_['steer_pivot'] = list(steer_pivot)
  if bump_dir is not None: m_['bump_dir'] = list(V3(bump_dir).normalized())
  if phase is not None: m_['phase'] = float(phase)
  if carries: m_['carries'] = list(carries)   # parts that steer and ride with a wheel but don't roll (a castering fork); the motion check turns them with it
  if kind == 'door': m_.update(pivot=list(pivot), axis=list(V3(axis).normalized()), open_deg=float(open_deg), suspended=False, rest=rest)   # rest 'open': built deployed (an airstair), open_deg swings it shut
  if kind == 'rotor': m_.update(pivot=list(pivot), axis=list(V3(axis).normalized()), suspended=False)   # a rotor / propeller: spins a full turn about its shaft (pivot, axis) in the motion check, its own node in the glb
  if kind == 'door' and plug is not None: m_['plug'] = [float(x) for x in plug]   # plug door (airliner): pushed straight out of its opening, then swings
  if kind == 'door' and slide is not None: m_['slide'] = [float(x) for x in slide]   # sliding leaf (highward 12 Dec): moves by slide (m, model axes) instead of swinging; open_deg 0
  MOVERS.append(m_); return m_
def feat(name, kind, pos, **kw):
  """declare a working feature at a point of the built thing: kind sound (cue), light (dir, colour), holder (r, depth: an
  open cavity that holds things), control (reach_from: the use point whose occupant works it), openable (hinge), seat"""
  FEAT.append(dict(name=name, kind=kind, pos=V3(pos), **kw))

def feat_xf(M_):
  """move declared features with the parts when a form is posed (lean, roll, pitch, re-grounding)"""
  for f in FEAT:
    f['pos'] = M_ @ V3(f['pos'])
    if 'dir' in f: f['dir'] = (M_.to_3x3() @ V3(f['dir'])).normalized()
  for i, u in enumerate(USE): p_ = M_ @ V3(u[1:4]); USE[i] = (u[0], p_.x, p_.y, p_.z)
  for m_ in MOVERS:   # hinges move with the build too
    if m_.get('pivot'): m_['pivot'] = list(M_ @ V3(m_['pivot'])); m_['axis'] = list((M_.to_3x3() @ V3(m_['axis'])).normalized())
    if m_.get('slide'): m_['slide'] = list(M_.to_3x3() @ V3(m_['slide']))
    if m_.get('steer_pivot'): m_['steer_pivot'] = list(M_ @ V3(m_['steer_pivot']))   # a raked steering head leans with the build
    if m_.get('steer_axis') and m_.get('steer_pivot'): m_['steer_axis'] = list((M_.to_3x3() @ V3(m_['steer_axis'])).normalized())
    if m_.get('bump_dir'): m_['bump_dir'] = list((M_.to_3x3() @ V3(m_['bump_dir'])).normalized())


def log_uv(o):
  """metre box projection (dominant normal axis), grain along x"""
  me = o.data; uvl = me.uv_layers[0] if me.uv_layers else me.uv_layers.new(); uvl.name = 'src'; ou, ov = rnd.random(), rnd.random()
  for p in me.polygons:
    ax = max(range(3), key=lambda k: abs(p.normal[k]))
    for li in p.loop_indices:
      co = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
      uvl.data[li].uv = (ou + (co.y if ax != 1 else co.z), ov + co.x) if ax != 0 else (ou + co.y, ov + co.z)


def travois():
  pr = F.get('pole_r', 0.035); apex = V3((L_ / 2, 0, H_)); spread = W_ / 2 - pr
  tail = [V3((-L_ / 2, s * spread, pr)) for s in (-1, 1)]
  ext = 0.32   # pole tips run on past the crossing, crossed
  for k, t in enumerate(tail):
    d = (apex - t).normalized(); tip = apex + d * ext + V3((0, (-1 if k else 1) * 0.06, 0))
    bar(t, tip, pr * rnd.uniform(0.92, 1.05), 'pine_log', sides=10)
  lash(apex, V3((0, 0, 1)), pr * 1.4)
  USE.append(('pull', apex.x, 0.0, apex.z))
  feat('shoulder_harness', 'control', apex, does='the crossing rests on a shoulder or a dog harness; lift and walk')
  # platform: two cross bars and sticks lashed across them, in the back third where the poles are widest
  def at(f, s):   # point on pole s at fraction f from tail to apex
    return tail[s].lerp(apex, f)
  f0, f1 = 0.12, 0.42
  for f in (f0, f1):
    a_, b_ = at(f, 0), at(f, 1); bar(a_ + V3((0, 0, pr * 1.6)), b_ + V3((0, 0, pr * 1.6)), pr * 0.7, 'oak', sides=8)
    lash(a_ + V3((0, 0, pr)), V3((1, 0, 0)), pr * 1.2); lash(b_ + V3((0, 0, pr)), V3((1, 0, 0)), pr * 1.2)
  n = F.get('sticks', 9)
  for q in range(n):
    f = f0 - 0.02 + (f1 - f0 + 0.04) * (q + 0.5) / n; a_, b_ = at(f, 0), at(f, 1); c = (a_ + b_) / 2
    half = (b_ - a_).length / 2 * rnd.uniform(0.75, 0.92)
    bar(c + V3((rnd.uniform(-.02, .02), -half, pr * 2.8)), c + V3((rnd.uniform(-.02, .02), half, pr * 2.8)), pr * rnd.uniform(0.38, 0.5), 'pine', sides=7)
  c = (at(f0, 0) + at(f1, 1)) / 2; USE.append(('load', c.x, 0.0, c.z + pr * 3.5))


def dugout():
  """a log hull: superellipse sections lofted along x (belly flattened, ends drawn up), then hollowed by a smaller copy"""
  wall = F.get('wall_m', 0.035); nx, ns = 48, 28; sheer = F.get('sheer_m', 0.09)
  def section(t, inset=0.0):
    """points of the cross-section at t in [-1, 1] along the length"""
    taper = max(0.0, 1 - abs(t) ** 2.6)                        # full most of the way, pointed at the ends
    hw = max(0.004, W_ / 2 * taper ** 0.55 - inset); dz = max(0.004, (H_ - sheer) * (0.55 + 0.45 * taper ** 0.4) - inset)
    rise = sheer * abs(t) ** 3 + (1 - taper) * (H_ - sheer) * 0.35   # ends drawn up
    top = H_ - sheer + sheer * abs(t) ** 2
    pts = []
    for j in range(ns + 1):
      a = math.pi * j / ns                                       # from one gunwale under the belly to the other
      y = -math.cos(a) * hw; z = rise + inset + dz * (1 - math.sin(a) ** 0.62)   # flattened belly
      pts.append((y, min(z, top)))
    return pts, top
  bm = bmesh.new(); rows = []
  for i in range(nx + 1):
    t = -1 + 2 * i / nx; x = t * L_ / 2; pts, top = section(t)
    rows.append([bm.verts.new((x, y, z)) for y, z in pts])
  for i in range(nx):
    for j in range(ns):
      bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
  # deck cap across the top so the solid is closed (cut away below by the cavity)
  for i in range(nx):
    bm.faces.new((rows[i][ns], rows[i + 1][ns], rows[i + 1][0], rows[i][0]))
  bmesh.ops.contextual_create(bm, geom=rows[0]); bmesh.ops.contextual_create(bm, geom=rows[-1])
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('hull'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('hull', me); bpy.context.collection.objects.link(o)
  # cavity: the same loft inset by the wall, stopping short of the ends (solid bow and stern blocks), poking out of the top
  bm = bmesh.new(); rows = []; ends = 0.13
  for i in range(nx + 1):
    t = (-1 + 2 * i / nx) * (1 - ends); x = t * L_ / 2; pts, top = section(t, wall)
    rows.append([bm.verts.new((x, y, z if j not in (0, ns) else top + 0.2)) for j, (y, z) in enumerate(pts)])
  for i in range(nx):
    for j in range(ns): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    bm.faces.new((rows[i][ns], rows[i + 1][ns], rows[i + 1][0], rows[i][0]))
  bmesh.ops.contextual_create(bm, geom=rows[0]); bmesh.ops.contextual_create(bm, geom=rows[-1])
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  cm = bpy.data.meshes.new('cav'); bm.to_mesh(cm); bm.free(); cav = bpy.data.objects.new('cav', cm); bpy.context.collection.objects.link(cav)
  bpy.context.view_layer.objects.active = o; o.select_set(True)
  md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cav; md.solver = 'EXACT'
  bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cav, do_unlink=True)
  # adze-worked surface: remesh to even detail, scallops from the adze, a little twist of the log
  md = o.modifiers.new('rm', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = 0.012; bpy.ops.object.modifier_apply(modifier='rm')
  t = bpy.data.textures.new('adze', 'VORONOI'); t.noise_scale = 0.08
  md = o.modifiers.new('adze', 'DISPLACE'); md.texture = t; md.strength = 0.012;   # vehicles7: the inside read smooth and moulded
  md.mid_level = 0.5; bpy.ops.object.modifier_apply(modifier='adze')
  # a hull lives wet: water-darkened, grey-brown, not fresh pale oak (vehicles4: the afloat shot read as pale foam)
  if 'hull' not in M: M['hull'] = wood_mat('hull', F.get('hull_tint', (0.3, 0.25, 0.2)), 0.15)
  jitter(o, 0.01); log_uv(o); finish(o, 'hull')
  for f in (-0.18, 0.2):   # where people sit and paddle
    USE.append(('sit', f * L_, 0.0, wall + 0.05))
  # paddle laid across the gunwales (anything lying inside the cavity spoils fit's water-held test and the boat reads upside down)
  yg = W_ / 2 - wall * 0.6; pd0 = V3((-0.25 * L_, yg, section(-0.5)[1] + 0.02)); pd1 = V3((0.05 * L_, yg, section(0.1)[1] + 0.02)); bar(pd0, pd1, 0.018, 'oak', sides=8)   # resting along one gunwale
  panel(pd1 + V3((0.25, 0, 0.0)), (0.45, 0.018, 0.13), 'oak', bevel=0.3)
  feat('paddle', 'control', (pd0 + pd1) / 2, reach_from='sit', does='a leaf-bladed paddle, resting along the gunwale')
  USE.append(('paddle', 0.2 * L_, 0.0, H_)); USE.append(('board', 0.0, W_ / 2, H_ * 0.8))


def raft():
  n = F.get('logs', 7); d = W_ / n; r = d / 2 * 0.97
  for k in range(n):
    y = -W_ / 2 + d * (k + 0.5) + rnd.uniform(-0.01, 0.01); Lk = L_ * rnd.uniform(0.93, 1.0); x0 = -L_ / 2 + rnd.uniform(0, L_ - Lk)
    rk = r * rnd.uniform(0.9, 1.0)
    bar(V3((x0, y, rk)), V3((x0 + Lk, y, rk)), rk, F.get('wood', 'pine') + '_log', sides=14)
  top = 2 * r
  for fx in (-0.33, 0.33):   # cross poles on top, lashed at every log
    x = fx * L_ + rnd.uniform(-0.05, 0.05); pr = r * 0.45
    bar(V3((x, -W_ / 2 - 0.08, top + pr * 0.6)), V3((x + rnd.uniform(-.06, .06), W_ / 2 + 0.08, top + pr * 0.6)), pr, 'oak_log', sides=10)
    for k in range(n):
      if rnd.random() < 0.8: lash(V3((x, -W_ / 2 + d * (k + 0.5), top)), V3((0, 1, 0)), pr * 0.9)
  USE.append(('stand', 0.0, 0.0, top)); USE.append(('pole', L_ * 0.4, 0.0, top)); USE.append(('board', 0.0, W_ / 2, top))
  feat('cross_lashing', 'control', V3((L_ * 0.33, 0.0, top)), does='every log lashed to the cross poles; retied as it loosens')

def tube(pts, r0, mat, taper=0.15, seg=10, wide=1.15, tall=0.85):
  """a closed hand-worked rod along a polyline (curved runners): rings of seg points, capped both ends"""
  bm = bmesh.new(); rows = []; n = len(pts); ph = rnd.random() * 6
  for i, p in enumerate(pts):
    t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t.cross(V3((0, 0, 1)))
    a_ = a_.normalized() if a_.length > 1e-6 else V3((0, 1, 0)); b_ = t.cross(a_)
    r = r0 * (1 - taper * i / (n - 1)) * (1 + 0.05 * math.sin(i * 1.3 + ph))
    rows.append([bm.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) * wide + b_ * math.sin(2 * math.pi * k / seg) * tall) * r) for k in range(seg)])
  for i in range(n - 1):
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('tube'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('tube', me); bpy.context.scene.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); jitter(o, r0 * 0.12); return finish(o, mat)


def sledge():
  rr = F.get('runner_r', 0.04); up = F.get('upturn_m', 0.3); deck = H_ - up * 0.15   # deck top below the tips
  gy = W_ / 2 - rr * 1.2; xs0 = -L_ / 2
  tips = []
  for sgn in (-1, 1):
    pts = []
    for i in range(48):
      t = i / 47; x = xs0 + L_ * t; ft = max(0.0, (t - 0.8) / 0.2)
      z = rr * 1.5 + up * (1 - math.cos(ft * math.pi / 2)) ** 1.0 * ft ** 0.6   # flat run, then the front sweeps up
      x -= 0.18 * L_ * 0.2 * ft ** 2                                              # ... and curls back a little
      pts.append(V3((x, sgn * gy + 0.008 * math.sin(t * 11 + sgn), z)))
    tube(pts, rr, F.get('wood', 'oak'), taper=0.1, seg=12, wide=0.5, tall=1.5); tips.append(pts[-1])   # a split board on edge, not a pole (a round runner read as a steel tube)
  bar(tips[0] + V3((-0.02, -rr, 0)), tips[1] + V3((-0.02, rr, 0)), rr * 0.6, 'oak', sides=8)   # bow bar
  lash(tips[0], V3((0, 1, 0)), rr * 0.9); lash(tips[1], V3((0, 1, 0)), rr * 0.9)
  USE.append(('pull', tips[0].x, 0.0, tips[0].z))
  bm_ = (tips[0] + tips[1]) / 2; re_ = V3((L_ / 2 - 0.45, 0.0, deck + 0.03)); tube([bm_, bm_ + V3((-0.1, 0, 0.02)), re_ + V3((0.12, 0, 0.0)), re_], 0.012, 'hide', taper=0.0, seg=6)   # rawhide pull rope, coiled on the deck
  for k in range(3): ring(re_ + V3((0, 0, k * 0.022)), 0.11, 0.011, 'hide', seg=24, rseg=5).matrix_world = Matrix.Translation(re_ + V3((0, 0, k * 0.022))) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-(re_ + V3((0, 0, k * 0.022))))
  feat('pull_rope', 'control', re_, does='uncoiled and hauled by hand or a shoulder loop')
  feat('load_lashing', 'control', V3((0.0, 0.0, deck)), does='rawhide thongs tie the load to the deck')
  nb = F.get('bars', 4); cr = rr * 0.6; zc = deck - 0.03 - cr; xb = [xs0 + 0.18 + (L_ * 0.72 - 0.18) * k / (nb - 1) for k in range(nb)]
  for x in xb:
    for sgn in (-1, 1):   # short upright on the runner
      bar(V3((x, sgn * gy, rr * 2.6)), V3((x + rnd.uniform(-.015, .015), sgn * gy, zc)), rr * 0.65, 'oak', sides=7)
      lash(V3((x, sgn * gy, zc)), V3((0, 0, 1)), rr * 0.55)
    bar(V3((x, -gy - 0.05, zc)), V3((x + rnd.uniform(-.02, .02), gy + 0.05, zc)), cr, 'oak', sides=8)
  ns = F.get('slats', 6); sw = (2 * gy + 0.04) / ns
  for q in range(ns):
    y = -gy - 0.02 + sw * (q + 0.5); x0 = xb[0] - 0.12 - rnd.uniform(0, 0.04); x1 = xb[-1] + 0.12 + rnd.uniform(0, 0.04)
    o = bar(V3((x0, y, deck - 0.015)), V3((x1, y + rnd.uniform(-.01, .01), deck - 0.015)), sw * 0.45, F.get('wood', 'oak'), sides=6)
    o.data.transform(o.matrix_world); o.matrix_world = mathutils.Matrix()   # split board: flat, about a third as thick as wide
    for v in o.data.vertices: v.co.z = deck - 0.015 + (v.co.z - deck + 0.015) * 0.3
  for x in (xb[0], xb[-1]):
    lash(V3((x, -gy * 0.5, deck - 0.02)), V3((0, 1, 0)), 0.03); lash(V3((x, gy * 0.5, deck - 0.02)), V3((0, 1, 0)), 0.03)
  USE.append(('load', (xb[0] + xb[-1]) / 2, 0.0, deck))


def plank_wheel(c, R, t, mat):
  """a tripartite plank wheel in the x-z plane at centre c, axis along y: three planks cut to the circle, two battens
  across them on the outer face, a raised nave"""
  edges_ = [-R, -R / 3 - 0.01, R / 3 + 0.01, R]   # the middle plank is the widest (it carries the nave)
  edges_[1] = -R * 0.36; edges_[2] = R * 0.36
  for k in range(3):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=R, radius2=R, depth=t)
    for v in bm.verts: v.co = V3((v.co.x, v.co.z, v.co.y))   # disc axis along y
    for (co, no) in (((edges_[k] + 0.004, 0, 0), (-1, 0, 0)), ((edges_[k + 1] - 0.004, 0, 0), (1, 0, 0))):
      if abs(co[0]) >= R - 1e-3: continue
      r_ = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
      cut = [e for e in r_['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
      if cut: bmesh.ops.holes_fill(bm, edges=cut, sides=0)
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for v in bm.verts: v.co += c
    me = bpy.data.meshes.new('plank'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('plank', me); bpy.context.scene.collection.objects.link(o)
    me.uv_layers.new(); log_uv(o); jitter(o, 0.004); finish(o, mat)
  for sgn in (-1, 1):   # battens on the outer face (y offset set by the caller's side)
    x = sgn * R * 0.5; h = math.sqrt(max(0.0, R * R - x * x)) * 0.92
    bar(c + V3((x, 0, -h)), c + V3((x, 0, h)), 0.028, mat, sides=6)
  b = bar(c + V3((0, -t * 1.6, 0)), c + V3((0, t * 1.6, 0)), R * 0.2, mat, sides=12)   # nave


def cart():
  def board(p0, p1, w, t, mat):   # a hewn board: a box with broken edges, grain running along it (local Z), thickness t upward
    d_ = p1 - p0; bpy.ops.mesh.primitive_cube_add(size=1, location=(p0 + p1) / 2); o = bpy.context.object
    o.scale = (w, t, d_.length); bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    md = o.modifiers.new('bv', 'BEVEL'); md.width = min(w, t) * 0.18; md.segments = 2; bpy.ops.object.modifier_apply(modifier='bv')
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=3); bpy.ops.object.mode_set(mode='OBJECT')
    grain_uv(o, 'bar'); jitter(o, min(w, t) * 0.1)
    o.rotation_euler = d_.to_track_quat('Z', 'Y').to_euler(); return finish(o, mat)
  R = F.get('wheel_r', 0.45); t = F.get('wheel_t', 0.08); track = F.get('track_m', 1.3); bedL = F.get('bed_l', 1.6); bedW = F.get('bed_w', 1.0)
  wood = F.get('wood', 'oak'); x0 = -L_ / 2; xa = x0 + bedL * 0.45            # axle a little behind the bed's middle
  if wood == 'weathered':   # 15 Dec (pod: contrast z -2.5, the brief says weathered grey wood; oak read orange and flat)
    wood = _mat('weathered_oak', None, 'rough_wood', float(F.get('wood_scale', 1.0)), target=tuple(F.get('wood_tone', (0.2, 0.18, 0.15))), contrast=float(F.get('wood_contrast', 0.9)), rough=0.85)
  zb = R + 0.12                                                               # bed underside: axle + bolsters
  # 15 Dec (b3 work vehicles form): each fit key on = the part made as a wright would, off/absent = the old build. The
  # spec's cart is bronze age with "no metal": every joint is wood and rawhide (treenails, wedges, a wooden linchpin)
  cw_, cj_, ct_, cy_ = (bool(F.get(k_, False)) for k_ in ('cart_wheels', 'cart_joinery', 'cart_tailboard', 'cart_yoke'))
  def peg_(p_, n_, r_=0.014):   # a treenail's end standing a little proud of the face it is driven through
    return _lathe(p_ - n_ * 0.003, n_, [(0.0, r_), (0.004, r_), (0.008, r_ * 0.65), (0.01, 0.0)], wood, seg=6)
  def tie_(p_, ax_, r_):   # two turns of rawhide thong (lighter than lash(): these are many and small)
    q_ = ax_.to_track_quat('Z', 'Y')
    for k_ in (-1, 1):
      bpy.ops.mesh.primitive_torus_add(major_radius=r_ * 1.17, minor_radius=r_ * 0.17, major_segments=10, minor_segments=4, location=p_ + q_ @ V3((0, 0, k_ * r_ * 0.21)))
      o_ = bpy.context.object; o_.rotation_euler = q_.to_euler(); grain_uv(o_, 'hoop', r_ * 1.17, r_ * 0.17); finish(o_, 'hide')
  for sgn in (-1, 1):
    n0_ = len(parts); plank_wheel(V3((xa, sgn * track / 2, R)), R, t, wood)
    if cw_:   # two battens across the grain on the outer face (the old ones ran with it, inside the planks), each held to
      # every plank it crosses by a treenail; a rawhide binding on the nave's outer end
      yo_ = sgn * (track / 2 + t / 2); ny_ = V3((0, sgn, 0))
      for dz_ in (-0.45 * R, 0.45 * R):
        hw_ = math.sqrt(R * R - dz_ * dz_) * 0.86
        panel(V3((xa, yo_ + sgn * 0.0165, R + dz_)), (2 * hw_, 0.035, 0.075), wood, bevel=0.2)
        for px_ in (-0.68 * R, 0.0, 0.68 * R):
          if abs(px_) < hw_ - 0.04: peg_(V3((xa + px_, yo_ + sgn * 0.034, R + dz_)), ny_)
      for y0_ in (0.733, 0.754): _hoop(V3((xa, 0, R)), V3((0, sgn, 0)), R * 0.2 - 0.004, R * 0.2 + 0.008, y0_, y0_ + 0.014, 'hide', seg=16, bev=0.003)
    mover('wheel_%s' % ('left' if sgn > 0 else 'right'), n0_, suspended=False)
  bar(V3((xa, -track / 2 - t * 2.2, R)), V3((xa, track / 2 + t * 2.2, R)), 0.05, wood, sides=14)   # axle
  if cw_:   # a wooden linchpin through each axle end outside the nave keeps the wheel on
    for sgn in (-1, 1):
      lp_ = V3((xa, sgn * (track / 2 + 0.152), R)); sbar(lp_ + V3((0, 0, -0.085)), lp_ + V3((0, 0, 0.07)), 0.013, wood, sides=6)
      _lathe(lp_ + V3((0, 0, 0.065)), V3((0, 0, 1)), [(0.0, 0.022), (0.03, 0.026), (0.045, 0.0)], wood, seg=6)
  for sgn in (-1, 1):   # bolster blocks on the axle under each beam
    board(V3((xa - 0.08, sgn * bedW * 0.32, R + 0.05)), V3((xa + 0.08, sgn * bedW * 0.32, R + 0.05)), 0.12, 0.1, wood)
  tip = V3((L_ / 2 - 0.05, 0, H_ - 0.08))
  for sgn in (-1, 1):   # two beams under the bed, converging forward into the pole (A-frame)
    a_ = V3((x0, sgn * bedW * 0.32, zb + 0.04)); m_ = V3((x0 + bedL, sgn * bedW * 0.3, zb + 0.04))
    bar(a_, m_, 0.05, wood, sides=14); bar(m_, tip + V3((-0.25, sgn * 0.03, 0)), 0.045, wood, sides=14)
  bar(tip + V3((-0.5, 0, 0)), tip, 0.05, wood, sides=14); lash(tip + V3((-0.3, 0, 0)), V3((1, 0, 0)), 0.06)
  if cy_:   # a hewn yoke, not a round pole: deepest over the pole, two neck saddles worked into its underside, the ends
    # lifting; under each saddle a bent-wood neck bow passed up through it and pinned above with a peg
    yw2_ = F.get('yoke_w', 1.2) / 2; sec_ = []
    for i_ in range(19):
      y_ = -yw2_ + 2 * yw2_ * i_ / 18; ay_ = abs(y_); e_ = (ay_ / yw2_) ** 3
      top_ = 0.05 + 0.02 * e_; bot_ = -0.045 + 0.04 * math.exp(-((ay_ - 0.35) / 0.1) ** 2) + 0.02 * e_; hx_ = 0.05 - 0.012 * (ay_ / yw2_) ** 2
      rg_ = []
      for k_ in range(10):
        a_ = 2 * math.pi * k_ / 10; c_, s_ = math.cos(a_), math.sin(a_)
        rg_.append((tip.x + hx_ * abs(c_) ** 0.7 * math.copysign(1, c_), y_, tip.z + 0.06 + (top_ + bot_) / 2 + (top_ - bot_) / 2 * abs(s_) ** 0.7 * math.copysign(1, s_)))
      sec_.append(rg_)
    _loft(sec_, wood, 'yoke')
    for sgn in (-1, 1):
      cb_ = sgn * 0.35; zs_ = tip.z + 0.055; ze_ = tip.z + 0.14
      stube([V3((tip.x, cb_ + d_ * 0.12, ze_)) for d_ in (-1,)] + [V3((tip.x, cb_ + dy_, zs_ + dz_)) for dy_, dz_ in ((-0.12, -0.08), (-0.115, -0.25), (-0.07, -0.37), (0.0, -0.4), (0.07, -0.37), (0.115, -0.25), (0.12, -0.08))] + [V3((tip.x, cb_ + 0.12, ze_))], 0.017, wood, seg=8, sub=2)
      for d_ in (-0.12, 0.12): sbar(V3((tip.x - 0.035, cb_ + d_, tip.z + 0.127)), V3((tip.x + 0.035, cb_ + d_, tip.z + 0.127)), 0.007, wood, sides=6)
  else: bar(tip + V3((0, -F.get('yoke_w', 1.2) / 2, 0.06)), tip + V3((0, F.get('yoke_w', 1.2) / 2, 0.06)), 0.045, wood, sides=14)   # yoke
  lash(tip + V3((0, 0, 0.03)), V3((0, 1, 0)), 0.06)
  n = int(bedL / 0.2); pw = bedL / n
  for q in range(n):   # cross planks of the bed
    x = x0 + pw * (q + 0.5); board(V3((x, -bedW / 2, zb + 0.11)), V3((x + rnd.uniform(-.01, .01), bedW / 2, zb + 0.11)), pw * rnd.uniform(0.88, 0.95), 0.04, wood)
  for sgn in (-1, 1):   # low side boards on stakes
    for fx in (0.1, 0.5, 0.9): bar(V3((x0 + bedL * fx, sgn * (bedW / 2 - 0.03), zb + 0.08)), V3((x0 + bedL * fx, sgn * (bedW / 2 - 0.03), zb + 0.42)), 0.025, wood, sides=10)
    board(V3((x0 + 0.03, sgn * (bedW / 2 + 0.002), zb + 0.3)), V3((x0 + bedL - 0.03, sgn * (bedW / 2 + 0.002), zb + 0.3)), 0.045, 0.18, wood)   # side board on edge, outside the stakes
  if cj_:   # joinery: each bed plank pinned to both beams with treenails; two cross members through-tenoned into the
    # beams and wedge-pinned; each stake tenoned down through the bed and wedged under it; rawhide passed through holes in
    # the side boards and round the end stakes; the beams bound to the pole where they meet it
    for q in range(n):
      for sgn in (-1, 1): peg_(V3((x0 + pw * (q + 0.5), sgn * bedW * (0.32 - 0.02 * (q + 0.5) / n), zb + 0.13)), V3((0, 0, 1)))
    for xc_ in (x0 + 0.06, x0 + bedL - 0.06):
      yc_ = bedW * (0.32 - 0.02 * (xc_ - x0) / bedL)
      panel(V3((xc_, 0, zb + 0.035)), (0.07, 2 * (yc_ + 0.07), 0.07), wood, bevel=0.15)
      for sgn in (-1, 1): sbar(V3((xc_, sgn * (yc_ + 0.05), zb - 0.015)), V3((xc_, sgn * (yc_ + 0.05), zb + 0.085)), 0.011, wood, sides=6)
    for sgn in (-1, 1):
      for fx in (0.1, 0.5, 0.9):
        xs_ = x0 + bedL * fx; ys_ = sgn * (bedW / 2 - 0.03)
        sbar(V3((xs_, ys_, zb + 0.0)), V3((xs_, ys_, zb + 0.09)), 0.025, wood, sides=8); panel(V3((xs_, ys_, zb + 0.03)), (0.09, 0.016, 0.025), wood, bevel=0.2)
        if fx != 0.5: tie_(V3((xs_, sgn * (bedW / 2 - 0.012), zb + 0.33)), V3((0, 0, 1)), 0.045)
    tie_(V3((tip.x - 0.42, 0, tip.z)), V3((1, 0, 0)), 0.09)
  if ct_:   # a tailboard on edge across the back, standing on the bed against the rear stakes, tied to them with rawhide
    xt_ = x0 + bedL * 0.1 - 0.0475
    panel(V3((xt_, 0, zb + 0.22)), (0.045, bedW - 0.06, 0.18), wood, bevel=0.15)
    for sgn in (-1, 1): tie_(V3((xt_ + 0.024, sgn * (bedW / 2 - 0.05), zb + 0.25)), V3((0, 0, 1)), 0.045)
  USE.append(('load', x0 + bedL / 2, 0.0, zb + 0.14)); USE.append(('sit', x0 + bedL - 0.15, 0.0, zb + 0.14)); USE.append(('hitch', tip.x, 0.0, tip.z))
  feat('yoke', 'control', tip + V3((0, 0, 0.06)), does='the yoke rests on the oxen necks, tied by rawhide')
  feat('axle', 'control', V3((xa, track / 2 + t * 2.0, R)), does='wheels turn on the fixed axle; greased with fat')
  if _wz_on('CART_WEAR') and wood in M:   # 15 Dec (b3 work vehicles, CART_WEAR=0: the old cart): a cart that works the
    # road. All in the shader, baked into the atlas (no triangles): the grey oak silvered and rubbed pale on every edge
    # hands and loads touch, dirt packed in the joints, thin mud spray thrown up the wheels and stakes; the rims caked with
    # road mud all round (by radius, so it stays on the rim as the wheel turns); axle fat black and shiny round each nave
    # and axle end; the yoke polished dark where the oxen's necks bear
    yw_ = F.get('yoke_w', 1.2) / 2
    paint_wear(wood, streaks_z=(0.06, 0.9), rub=0.3, rub_col=(0.29, 0.27, 0.24), recess=0.45, dust=(0.17, 0.135, 0.095),
               mottle=0.22, rough_var=0.2, streak_scale=22.0)
    def rim_(n, L):
      g, X, Y, Z = _geo(n, L); r_ = _wz_radius(n, L, X, Z, xa, R)
      onw = _smooth(n, L, _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', _mth(n, L, 'ABSOLUTE', Y), track / 2)), t * 0.9, t * 1.6, 1.0, 0.0)
      br = _wz_noise(n, L, _wz_vec(n, L, X, Y, Z, 1.0, 3.0, 1.0), 7.0, 0.32, 0.52)
      return _mth(n, L, 'MULTIPLY', _mth(n, L, 'MULTIPLY', _smooth(n, L, r_, R - 0.17, R - 0.05, 0.0, 1.0), onw), br)
    _wear_zone(wood, rim_, (0.2, 0.16, 0.11), rough=0.95, bump=0.0015)   # dried road mud: paler than the wood, dull
    def grease_(n, L):
      g, X, Y, Z = _geo(n, L); r_ = _wz_radius(n, L, X, Z, xa, R); ay = _mth(n, L, 'ABSOLUTE', Y)
      iny = _mth(n, L, 'MULTIPLY', _smooth(n, L, ay, track / 2 - 0.16, track / 2 - 0.08, 0.0, 1.0), _smooth(n, L, ay, track / 2 + t * 2.3, track / 2 + t * 2.6, 1.0, 0.0))
      br = _wz_noise(n, L, _wz_vec(n, L, X, Y, Z), 22.0, 0.3, 0.5)
      return _mth(n, L, 'MULTIPLY', _mth(n, L, 'MULTIPLY', _smooth(n, L, r_, 0.075, 0.17, 1.0, 0.0), iny), br)
    _wear_zone(wood, grease_, (0.03, 0.025, 0.018), rough=0.32)
    def neck_(n, L):
      g, X, Y, Z = _geo(n, L); ay = _mth(n, L, 'ABSOLUTE', Y)
      on = _mth(n, L, 'MULTIPLY', _smooth(n, L, _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', X, tip.x)), 0.04, 0.09, 1.0, 0.0),
                _mth(n, L, 'MULTIPLY', _smooth(n, L, ay, yw_ * 0.3, yw_ * 0.4, 0.0, 1.0), _smooth(n, L, ay, yw_ * 0.75, yw_ * 0.85, 1.0, 0.0)))
      return _mth(n, L, 'MULTIPLY', on, _smooth(n, L, Z, tip.z + 0.07, tip.z + 0.03, 0.0, 1.0))
    _wear_zone(wood, neck_, (0.12, 0.093, 0.068), rough=0.42)


def _boot(m, zw, col):
  """paint below the waterline a second colour: mix by world height into the material's base colour (bakes into one map)"""
  nt = m.node_tree; b = nt.nodes['Principled BSDF']; lk = b.inputs['Base Color'].links[0]; src = lk.from_socket; nt.links.remove(lk)
  geo = nt.nodes.new('ShaderNodeNewGeometry'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(geo.outputs['Position'], sp.inputs[0])
  lt = nt.nodes.new('ShaderNodeMath'); lt.operation = 'LESS_THAN'; nt.links.new(sp.outputs['Z'], lt.inputs[0]); lt.inputs[1].default_value = zw
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(lt.outputs[0], mx.inputs['Factor']); nt.links.new(src, mx.inputs[6])
  mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0; nt.links.new(src, mu.inputs[6])
  mu.inputs[7].default_value = (col[0] / 0.03, col[1] / 0.03, col[2] / 0.03, 1); nt.links.new(mu.outputs[2], mx.inputs[7])
  nt.links.new(mx.outputs[2], b.inputs['Base Color'])


def _wz_on(flag):
  """15 Dec (b3 work vehicles): per-vehicle wear flags, on by default; FLAG=0 builds the old (pre-wear) vehicle"""
  return os.environ.get(flag, '1') != '0'


def _wz_noise(n, L, vec, scale, lo, hi, detail=3.0):
  """soft 0..1 patches of world-space noise: vec a vector socket (stretch it to make scrapes or runs)"""
  nz = n.new('ShaderNodeTexNoise'); L.new(vec, nz.inputs['Vector']); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
  return _smooth(n, L, nz.outputs['Fac'], lo, hi, 0.0, 1.0)


def _wz_vec(n, L, X, Y, Z, kx=1.0, ky=1.0, kz=1.0):
  cx = n.new('ShaderNodeCombineXYZ')
  for i, (s_, k_) in enumerate(((X, kx), (Y, ky), (Z, kz))): L.new(_mth(n, L, 'MULTIPLY', s_, k_), cx.inputs[i])
  return cx.outputs[0]


def _wz_radius(n, L, X, Z, xa, za):
  """distance from a y-axis line at (xa, za): a wheel's radius, rotation-free (mud on a rim stays on the rim as it turns)"""
  dx = _mth(n, L, 'SUBTRACT', X, xa); dz = _mth(n, L, 'SUBTRACT', Z, za)
  return _mth(n, L, 'SQRT', _mth(n, L, 'ADD', _mth(n, L, 'MULTIPLY', dx, dx), _mth(n, L, 'MULTIPLY', dz, dz)))


def _wear_zone(name, fac, col, rough=None, bump=0.0):
  """15 Dec (b3 work vehicles): one more wear layer in material name's shader, baked into the atlas like
  bakedetail.paint_wear (no triangles): fac(n, L) -> 0..1 socket from world masks (bakedetail._geo), col mixed in by it;
  rough: the roughness there (axle grease shines, caked mud is dull); bump: metres of relief where fac is 1 (caked mud +)"""
  h_ = (lambda n, L, uv: _mth(n, L, 'MULTIPLY', fac(n, L), bump)) if bump else None
  _detail(name, h_, strength=1.0, dist=0.002, colour=lambda n, L, uv, base_: _mixc(n, L, base_, fac(n, L), col, 'MIX'))
  if rough is not None:
    nt = M[name].node_tree; n, L = nt.nodes, nt.links; ri = n['Principled BSDF'].inputs['Roughness']
    src = ri.links[0].from_socket if ri.links else None
    mr = n.new('ShaderNodeMix'); mr.data_type = 'FLOAT'; L.new(fac(n, L), mr.inputs['Factor'])
    if src is not None: L.new(src, mr.inputs[2])
    else: mr.inputs[2].default_value = ri.default_value
    mr.inputs[3].default_value = rough; L.new(mr.outputs[0], ri)
  return name


def _steam_works(sec, nx):
  """era VI coastal steamer above the hull: planked deck, a deckhouse with a wheelhouse, one raked funnel, two pole masts
  with shrouds, cowl vents, two ship's boats in chocks, rudder and screw"""
  S_ = F['steam']; nxs = 40; w = F.get('wood', 'oak')
  paint = _mat('house_paint', None, 'rusty_painted_metal', 1.0, target=tuple(S_.get('house_paint', (0.5, 0.46, 0.38))), contrast=0.3)
  buff = _mat('funnel_buff', None, 'rusty_painted_metal', 1.0, target=tuple(S_.get('funnel_paint', (0.42, 0.3, 0.12))), contrast=0.3)
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5)
  bronze = _mat('bronze', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.28, 0.14), contrast=0.4)
  steel = _mat('steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.42, 0.4, 0.37), contrast=0.3)
  # deck: a slab following the sheer, inside the rails
  bm = bmesh.new(); rows = []
  for i in range(nxs + 1):
    t = -0.985 + 1.97 * i / nxs; pts, top = sec(t); hw = max(0.02, abs(pts[0][0]) * 0.97); x = t * L_ / 2
    rows.append([bm.verts.new(V3((x, y_, top + dz))) for y_, dz in ((-hw, -0.02), (hw, -0.02), (hw, -0.16), (-hw, -0.16))])
  for i in range(nxs):
    for j in range(4): bm.faces.new((rows[i][j], rows[i][(j + 1) % 4], rows[i + 1][(j + 1) % 4], rows[i + 1][j]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('deck'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('deck', me); bpy.context.collection.objects.link(o); log_uv(o); finish(o, 'pine')
  zd = sec(0.0)[1] - 0.02
  # bulwark (solid plating above the deck edge) along the waist, rails above it come from plankboat()
  # deckhouse aft of midships, wheelhouse on its fore end
  hl, hwid, hh = S_.get('house_l', 8.0), S_.get('house_w', 4.2), S_.get('house_h', 2.3); xh = S_.get('house_x', -2.0)
  panel(V3((xh, 0, zd + hh / 2)), (hl, hwid, hh), paint, bevel=0.03)
  panel(V3((xh, 0, zd + hh + 0.05)), (hl + 0.4, hwid + 0.4, 0.1), w, bevel=0.2)                      # boat deck overhang
  for sgn in (-1, 1):
    for k in range(int(hl / 1.1)):   # ports and doors
      x_ = xh - hl / 2 + 0.6 + k * 1.1
      if k % 3 == 1: panel(V3((x_, sgn * (hwid / 2 + 0.01), zd + 0.95)), (0.75, 0.03, 1.8), w, bevel=0.1)
      else: ring(V3((x_, sgn * (hwid / 2 + 0.01), zd + 1.4)), 0.17, 0.035, bronze, seg=20, rseg=6)
  xw = xh + hl / 2 - 1.3; zw_ = zd + hh + 0.1
  panel(V3((xw, 0, zw_ + 1.1)), (2.2, 3.0, 2.2), w, bevel=0.05)                                       # wheelhouse (varnished teak)
  for k in range(5): panel(V3((xw + 1.11, (k - 2) * 0.55, zw_ + 1.45)), (0.03, 0.42, 0.7), black, bevel=0.1)   # windows
  panel(V3((xw, 0, zw_ + 2.25)), (2.6, 3.4, 0.08), paint, bevel=0.2)
  # funnel: raked, buff with a black top band
  fr = S_.get('funnel_r', 0.7); fh = S_.get('funnel_h', 5.5); rk = math.radians(S_.get('rake_deg', 8)); fx = xh - 0.6
  f0 = V3((fx, 0, zd + hh)); f1 = f0 + V3((-math.sin(rk), 0, math.cos(rk))) * fh; fb = f0 + (f1 - f0) * 0.82
  tube([f0, f0 + (fb - f0) * 0.5, fb], fr, buff, taper=0.0, seg=24, wide=1.25, tall=1.0); tube([fb, f1], fr * 1.01, black, taper=0.0, seg=24, wide=1.25, tall=1.0)
  for sgn in (-1, 1): bar(f0 + (f1 - f0) * 0.7, V3((fx + sgn * 0.0 - 1.5, sgn * hwid / 2, zd + hh + 0.1)), 0.008, black, sides=4)   # funnel guys
  for xv, sgn in ((fx + 1.4, 1), (fx + 1.4, -1)):   # cowl vents
    bar(V3((xv, sgn * 1.2, zd + hh)), V3((xv, sgn * 1.2, zd + hh + 1.4)), 0.16, paint, sides=14)
    ring(V3((xv + 0.12, sgn * 1.2, zd + hh + 1.55)), 0.2, 0.09, paint, seg=20, rseg=8)
  # two pole masts with shrouds to the rails
  for xm, hm in ((L_ * 0.3, S_.get('mast_h', 10.0)), (-L_ * 0.33, S_.get('mast_h', 10.0) * 0.85)):
    m0 = V3((xm, 0, zd)); m1 = m0 + V3((-0.25, 0, hm)); tube([m0, m0 + (m1 - m0) * 0.5, m1], 0.16, 'pine', taper=0.5, seg=12, wide=1.0, tall=1.0)
    bar(m0 + (m1 - m0) * 0.45 + V3((0, 0, 0)), m0 + (m1 - m0) * 0.45 + V3((-3.0, 0, -2.0)), 0.07, 'pine', sides=8)   # cargo derrick
    pts, top = sec(xm / (L_ / 2)); hwm = abs(pts[0][0])
    for sgn in (-1, 1):
      for dx in (-0.6, 0.6): bar(m1 + (m0 - m1) * 0.1, V3((xm + dx, sgn * hwm, top + 0.05)), 0.012, 'hide', sides=4)
  bar(V3((L_ * 0.3 - 0.25, 0, zd + S_.get('mast_h', 10.0) * 0.95)), V3((-L_ * 0.33 - 0.2, 0, zd + S_.get('mast_h', 10.0) * 0.8)), 0.01, 'hide', sides=4)   # triatic stay
  # ship's boats in chocks on the boat deck
  for sgn in (-1, 1):
    c_ = V3((xh - 1.0, sgn * (hwid / 2 - 0.45), zd + hh + 0.55)); bl = 4.2
    tube([c_ + V3((-bl / 2, 0, 0.15)), c_ + V3((-bl / 4, 0, 0)), c_ + V3((bl / 4, 0, 0)), c_ + V3((bl / 2, 0, 0.18))], 0.42, paint, taper=0.0, seg=14, wide=1.0, tall=0.6)
    for dx in (-1.2, 1.2): panel(c_ + V3((dx, 0, -0.38)), (0.15, 0.9, 0.25), w, bevel=0.2)
  # hatches fore and aft
  for xq in (L_ * 0.18, -L_ * 0.25): panel(V3((xq, 0, zd + 0.35)), (2.6, 2.4, 0.7), w, bevel=0.06)
  # rudder and screw at the stern
  xs_ = -L_ / 2 + 0.6; zk_ = min(z for y, z in sec(-0.96)[0])
  panel(V3((xs_ - 0.55, 0, zk_ + 0.9)), (1.0, 0.12, 1.8), black, bevel=0.15)
  hub = V3((xs_ + 0.45, 0, 1.0)); bar(hub + V3((-0.25, 0, 0)), hub + V3((0.25, 0, 0)), 0.16, bronze, sides=12)
  for k in range(4):
    a = 2 * math.pi * k / 4 + 0.3
    panel(V3((0, 0, 0.42)), (0.05, 0.32, 0.6), bronze, bevel=0.3).matrix_world = Matrix.Translation(hub) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Rotation(0.5, 4, 'Z')   # pitched blade
  # small fittings a real ship is covered in (vehicles31: photo detail z -2.1, a bare hull and deckhouse read as a model)
  glass_ = _mat('port_glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)
  for sgn in (-1, 1):
    for k in range(int(L_ * 0.6 / 1.5)):   # a row of brass-rimmed side scuttles along the hull under the sheer
      x_ = -L_ * 0.3 + k * 1.5; pts, top = sec(x_ / (L_ / 2)); yh = abs(pts[0][0]) * 0.985
      ring(V3((x_, sgn * yh, top - 0.75)), 0.13, 0.03, bronze, seg=18, rseg=6).matrix_world = Matrix.Translation(V3((x_, sgn * yh, top - 0.75))) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation(-V3((x_, sgn * yh, top - 0.75)))
      bar(V3((x_, sgn * (yh - 0.02), top - 0.75)), V3((x_, sgn * (yh + 0.015), top - 0.75)), 0.11, glass_, sides=16)
    for k in range(int(hl / 0.9) + 1):   # boat-deck rail: stanchions and two rails round the house top
      x_ = xh - hl / 2 - 0.1 + k * 0.9; bar(V3((x_, sgn * (hwid / 2 + 0.15), zd + hh + 0.1)), V3((x_, sgn * (hwid / 2 + 0.15), zd + hh + 1.0)), 0.016, steel, sides=6)
    for zr_ in (0.55, 1.0): bar(V3((xh - hl / 2 - 0.1, sgn * (hwid / 2 + 0.15), zd + hh + zr_)), V3((xh + hl / 2 - 2.5, sgn * (hwid / 2 + 0.15), zd + hh + zr_)), 0.014, steel, sides=6)
    for dx in (-1.6, 1.6):   # radial davits over each boat
      c_ = V3((xh - 1.0 + dx, sgn * (hwid / 2 - 0.1), zd + hh + 0.1))
      tube([c_, c_ + V3((0, 0, 1.3)), c_ + V3((0, -sgn * 0.25, 1.9)), c_ + V3((0, -sgn * 0.6, 1.75))], 0.06, steel, taper=0.3, seg=10, wide=1.0, tall=1.0)
    for xb_ in (L_ * 0.38, L_ * 0.05, -L_ * 0.38):   # bollard pairs on the deck edge
      pts, top = sec(xb_ / (L_ / 2)); yb_ = sgn * (abs(pts[0][0]) - 0.5)
      for dx in (-0.2, 0.2): bar(V3((xb_ + dx, yb_, top - 0.05)), V3((xb_ + dx, yb_, top + 0.35)), 0.09, black, sides=14)
  wl_ = V3((L_ / 2 - 2.6, 0, sec(0.82)[1] - 0.02))   # anchor windlass on the foredeck
  bar(wl_ + V3((0, -0.9, 0.45)), wl_ + V3((0, 0.9, 0.45)), 0.22, black, sides=18)
  for sgn in (-1, 1): panel(wl_ + V3((0, sgn * 0.7, 0.25)), (0.5, 0.08, 0.5), black, bevel=0.2); bar(wl_ + V3((0, sgn * 1.0, 0.45)), wl_ + V3((0, sgn * 1.15, 0.45)), 0.3, black, sides=18)
  for k in range(7): bar(V3((xh + hl / 2 + 0.25, 1.3, zd + 0.05 + k * 0.33)), V3((xh + hl / 2 + 0.25, 1.75, zd + 0.05 + k * 0.33)), 0.02, w, sides=6)   # ladder to the boat deck
  for sgn in (-1, 1): bar(V3((xh + hl / 2 + 0.25, sgn * 0.225 + 1.525, zd)), V3((xh + hl / 2 + 0.25, sgn * 0.225 + 1.525, zd + hh + 0.15)), 0.025, w, sides=6)
  # working features: whistle, bell, navigation lights, wheel + engine telegraph, anchor, hatches, boats, derrick
  wp = f0 + (f1 - f0) * 0.75 + V3((fr * 1.25 + 0.06, 0, 0)); bar(wp, wp + V3((0, 0, 0.45)), 0.05, bronze, sides=12); bar(wp + V3((-0.2, 0, -0.05)), wp, 0.015, bronze, sides=6)
  feat('ship_whistle', 'sound', wp + V3((0, 0, 0.2)), cue='ship_whistle', does='pulled by a lanyard from the wheelhouse')
  bp_ = V3((L_ * 0.36, 0, zd)); bar(bp_, bp_ + V3((0, 0, 1.1)), 0.05, black, sides=8); bar(bp_ + V3((0, 0, 1.1)), bp_ + V3((0, 0, 1.15)), 0.1, black, sides=8)
  tube([bp_ + V3((0, 0, 1.06)), bp_ + V3((0, 0, 0.92)), bp_ + V3((0, 0, 0.8))], 0.1, bronze, taper=-0.9, seg=16, wide=1.0, tall=1.0)
  feat('ship_bell', 'sound', bp_ + V3((0, 0, 0.92)), cue='ship_bell', does='rung for the watch and in fog')
  for sgn, col, nm_ in ((1, [0.15, 1.0, 0.3], 'starboard_light'), (-1, [1.0, 0.1, 0.08], 'port_light')):
    lp_ = V3((xw + 0.4, sgn * 1.75, zw_ + 1.5)); panel(lp_, (0.3, 0.06, 0.3), black, bevel=0.15); panel(lp_ + V3((0.16, 0, 0)), (0.015, 0.12, 0.2), steel, bevel=0.3)
    feat(nm_, 'light', lp_ + V3((0.17, 0, 0)), dir=V3((1, 0, 0)), colour=col, lumens=80, source='oil')
  mh_ = V3((L_ * 0.3 - 0.2, 0, zd + S_.get('mast_h', 10.0) * 0.7)); bar(mh_ + V3((-0.1, 0, 0)), mh_ + V3((0.12, 0, 0)), 0.1, bronze, sides=12); panel(mh_ + V3((0.13, 0, 0)), (0.012, 0.14, 0.14), steel, bevel=0.4)
  feat('masthead_light', 'light', mh_ + V3((0.14, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.92, 0.75], lumens=120, source='oil')
  whl = V3((xw + 0.6, 0, zw_ + 1.0)); ring(whl, 0.45, 0.025, w, seg=40, rseg=6).matrix_world = Matrix.Translation(whl) @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation(-whl)
  bar(whl + V3((-0.12, 0, 0)), whl + V3((0.25, 0, 0)), 0.05, bronze, sides=10)   # hub on its pedestal shaft
  for k in range(8): a_ = math.pi * k / 4; bar(whl, whl + V3((0, math.cos(a_), math.sin(a_))) * 0.55, 0.018, w, sides=6)   # spokes run out past the rim as handles
  feat('ships_wheel', 'control', whl, reach_from='helm', does='steers by chains to the rudder', tags=['helm'])
  tg = V3((xw + 0.5, 0.4, zw_ + 0.4)); bar(tg, tg + V3((0, 0, 0.9)), 0.05, bronze, sides=10); bar(tg + V3((0, -0.08, 0.95)), tg + V3((0, 0.08, 0.95)), 0.16, bronze, sides=18)
  feat('engine_telegraph', 'control', tg + V3((0, 0, 0.95)), reach_from='helm', does='orders ahead / stop / astern to the engine room')
  an = V3((L_ / 2 - 1.6, -1.4, sec(0.9)[1] - 0.3)); bar(an + V3((0, 0, 0.3)), an + V3((0, 0, -0.5)), 0.05, black, sides=8)
  tube([an + V3((-0.3, 0, -0.35)), an + V3((0, 0, -0.55)), an + V3((0.3, 0, -0.35))], 0.04, black, taper=0.0, seg=8)
  feat('anchor', 'control', an, does='let go from the bow; the windlass heaves it up', tags=['anchor'])
  for xq in (L_ * 0.18, -L_ * 0.25): feat('hatch_%s' % ('fore' if xq > 0 else 'aft'), 'openable', V3((xq, 0, zd + 0.7)), hinge=[1, 0, 0], does='hatch boards lift off to the hold')
  feat('lifeboat', 'openable', V3((xh - 1.0, hwid / 2 - 0.45, zd + hh + 0.55 + 0.42 * 0.6)), hinge=[1, 0, 0], does='lowered on falls; oars inside')
  USE.append(('helm', xw + 0.1, 0, zw_ + 0.9)); USE.append(('board', 0.0, W_ / 2, zd)); USE.append(('hold', L_ * 0.18, 0, zd + 0.7))


def plankboat():
  """a lapstrake hull: one lofted shell whose surface steps out at every strake land (each plank overlaps the one
  below), solidified to plank thickness; keel, stem/stern posts, frames, thwarts, tholes, oars as separate parts"""
  t_pl = F.get('plank_m', 0.022); ns_ = F.get('strakes', 7); sheer = F.get('sheer_m', 0.28); nx, na = 64, 7 * ns_ * 2
  keel_h = 0.08
  def sec(t):
    taper = max(0.0, 1 - abs(t) ** F.get('fine', 1.8))
    hw = max(0.01, W_ / 2 * taper ** 0.8)            # fine entry and run: clinker boats come to sharp ends (steamers: fine 3.5, full body)
    depth = (H_ - sheer - keel_h) * (0.75 + 0.25 * taper)
    zk = keel_h + (1 - taper) * (H_ - sheer - keel_h) * 0.55          # the keel line sweeps up into stem and stern
    top = H_ - sheer + sheer * abs(t) ** 2.2
    pts = []
    for j in range(na + 1):
      a = math.pi * j / na; side = -1 if j < na / 2 else 1
      band = (abs(a - math.pi / 2) / (math.pi / 2)) * ns_                 # strake index from keel (0) to sheer (ns_)
      lap = F.get('lap_m', 0.012) * (1 - (band % 1))                     # each strake's lower edge stands proud
      r = 1 + lap / max(hw, 0.05)
      y = -math.cos(a) * hw * r; z = zk + depth * (1 - math.sin(a) ** F.get('bilge', 0.85)) - lap * 0.4   # bilge < 0.85: flatter floor, harder turn
      pts.append((y, min(z, top)))
    return pts, top
  bm = bmesh.new(); rows = []
  for i in range(nx + 1):
    t = -1 + 2 * i / nx; x = t * L_ / 2; pts, top = sec(t)
    rows.append([bm.verts.new((x, y, z)) for y, z in pts])
  for i in range(nx):
    for j in range(na): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # no merging: welded end loops made the solidified shell non-manifold
  me = bpy.data.meshes.new('shell'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('shell', me); bpy.context.collection.objects.link(o)
  bpy.context.view_layer.objects.active = o; o.select_set(True)
  md = o.modifiers.new('th', 'SOLIDIFY'); md.thickness = t_pl; md.offset = -1; md.use_even_offset = True; bpy.ops.object.modifier_apply(modifier='th')
  STEAM = F.get('steam')
  if 'hull' not in M and F.get('hull_mat') == 'iron':   # riveted iron plate, black topsides over a red-brown bottom
    _mat('hull', None, 'rusty_painted_metal', 1.2, target=tuple(F.get('hull_paint', (0.03, 0.03, 0.03))), contrast=0.5); _boot(M['hull'], F.get('boot_z', 1.6), tuple(F.get('boot_paint', (0.16, 0.045, 0.03))))
  if 'hull' not in M: M['hull'] = wood_mat('hull', F.get('hull_tint', (0.36, 0.27, 0.19)), 0.15)
  if not STEAM: jitter(o, 0.004)
  log_uv(o); finish(o, 'hull')
  w = F.get('wood', 'oak')
  # keel along the bottom, stem and stern posts following the rising ends
  kp = []
  for i in range(nx + 1):
    t = -1 + 2 * i / nx; pts, top = sec(t); kp.append(V3((t * L_ / 2, 0, min(z for y, z in pts) - 0.03)))
  ends = [V3((s_ * L_ / 2 * 1.01, 0, H_ + 0.05)) for s_ in (-1, 1)]
  tube([ends[0]] + kp[2:-2] + [ends[1]], 0.045, w, taper=0.0, seg=8, wide=0.6, tall=1.4)
  # frames (ribs) inside, following the section, every ~0.45 m in the middle 80 %
  nf = max(5, int(L_ * 0.8 / 0.45)) if not F.get('steam') else 0   # a decked steamer's frames are hidden under the deck
  for q in range(nf):
    t = -0.8 + 1.6 * (q + 0.5) / nf; pts, top = sec(t); x = t * L_ / 2
    rib = [V3((x, y * 0.97, z + t_pl + 0.02)) for y, z in pts[::max(1, na // 14)]]
    tube(rib, 0.022, w, taper=0.0, seg=6, wide=1.0, tall=1.4)
  RIG = F.get('rig')
  if RIG: _ship_rig(sec, nx)
  if STEAM: _steam_works(sec, nx); RIG = RIG or STEAM
  # thwarts (seats) across, a gunwale rail each side, tholes, oars
  for f in ((-0.28, 0.05, 0.33) if not RIG else () if STEAM else (0.0,)):
    pts, top = sec(f * 2 / 1.0 if abs(f) < 0.5 else f); z = top - 0.22; hw = max(abs(y) for y, z_ in pts) * 0.93
    bar(V3((f * L_, -hw, z)), V3((f * L_, hw, z)), 0.03, 'pine', sides=6)
    USE.append(('sit', f * L_, 0.0, z + 0.03))
  for side in (-1, 1):
    rail = []
    for i in range(2, nx - 1, 2):
      t = -1 + 2 * i / nx; pts, top = sec(t); rail.append(V3((t * L_ / 2, side * abs(pts[0][0]) * 0.99, top)))
    tube(rail, 0.028, w, taper=0.0, seg=6, wide=1.0, tall=0.8)
    if RIG: continue   # a sailing ship carries sweeps, not a rowing pair
    pts, top = sec(0.1)
    for dx in (-0.09, 0.09):
      bar(V3((0.1 * L_ / 2 + dx, side * abs(pts[0][0]), top)), V3((0.1 * L_ / 2 + dx, side * abs(pts[0][0]), top + 0.14)), 0.018, w, sides=6)
    # oars shipped (stowed) inboard on the thwarts, along the boat, as a boat at rest is left (rowing out they span ~6 m)
    ol = F.get('oar_m', 2.9); zt = sec(0.05)[1] - 0.22 + 0.06
    oar0 = V3((-ol * 0.45, side * 0.22, zt)); tip = V3((ol * 0.55, side * 0.26, zt + 0.03))
    bar(oar0, tip, 0.024, 'pine', sides=8)
    blade = bpy.data.objects.new('blade', bpy.data.meshes.new('blade')); bpy.context.collection.objects.link(blade)
    bmb = bmesh.new(); bmesh.ops.create_cube(bmb, size=1.0); bmb.to_mesh(blade.data); bmb.free()
    blade.scale = (0.14, 0.62, 0.016); blade.location = tip - (tip - oar0).normalized() * 0.3
    blade.rotation_euler = (tip - oar0).to_track_quat('Y', 'Z').to_euler(); blade.location.z += 0.01; bpy.context.view_layer.update()
    blade.data.transform(blade.matrix_world); blade.matrix_world = mathutils.Matrix(); log_uv(blade); finish(blade, 'pine')   # UVs must be the 'src' layer or the part bakes black
    USE.append(('row', 0.1 * L_ / 2, side * 0.3, top))
  if not RIG:   # rowing boat: oars, thwarts, anchor stone, bailer, painter
    for side in (-1, 1): feat('oar_%s' % ('left' if side > 0 else 'right'), 'control', V3((0.1 * L_ / 2, side * 0.26, sec(0.05)[1] - 0.12)), reach_from='row', tags=['oar'], does='rowed from the middle thwart against the tholes')
    ap = V3((L_ * 0.33, 0.0, min(z for y, z in sec(0.66)[0]) + 0.06)); anchor_stone(ap, 0.1, V3((L_ * 0.47, 0, sec(0.94)[1])))
    feat('anchor', 'control', ap + V3((0, 0, 0.08)), tags=['anchor'], does='killick stone on a rope from the stem')
    bw_ = V3((-L_ * 0.2, 0.0, min(z for y, z in sec(-0.4)[0]) + 0.16)); open_vessel(bw_, (0.1, 0.08, 0.09), 'oak', wall=0.01)
    feat('bailer', 'holder', bw_, r=0.06, depth=0.08, does='scoops water out of the bilge')
  USE.append(('board', 0.0, W_ / 2, H_ * 0.7))

def _ship_rig(sec, nx):
  """era III sailing ship on the plank hull: half decks fore and aft (open cargo well amidships), a stepped pine mast with
  a yard and a square sail of dyed wool (rough_linen scan, ochre), shrouds and stays to the gunwales, a steering oar on
  the right (steer-board) quarter"""
  R_ = F['rig']; mh = R_.get('mast_m', 9.0); yard = R_.get('yard_m', 7.5); sail_h = R_.get('sail_m', 6.0)
  if 'sail' not in M: M['sail'] = wood_mat('sail', tuple(R_.get('sail_tint', (0.78, 0.5, 0.3))), 0.0, 'rough_linen', 1.2)
  # decks: planks across the hull at the fore and aft thirds, just under the sheer
  for a, b in ((-0.95, -0.45), (0.45, 0.95)):
    k = 0; x = a
    while x < b:
      t = x; pts, top = sec(t); hw = max(abs(y) for y, z in pts) * 0.96; z = top - 0.12
      bar(V3((t * L_ / 2, -hw, z)), V3((t * L_ / 2, hw, z)), 0.11, 'oak', sides=4); x += 0.24 / (L_ / 2); k += 1
  # mast stepped on the keel amidships, slight rake aft
  pts, top = sec(0.0); zk = min(z for y, z in pts)
  base = V3((0.02 * L_, 0, zk + 0.05)); head = V3((-0.01 * L_, 0, zk + mh))
  bar(base, head, R_.get('mast_r', 0.12), 'pine_log', sides=12)
  # yard across near the masthead, sail hanging from it, bellied forward by the wind
  yz = zk + mh - 0.5
  bar(V3((head.x + 0.12, -yard / 2, yz)), V3((head.x + 0.12, yard / 2, yz)), 0.07, 'pine', sides=8)
  nu, nv = 24, 20; bm = bmesh.new(); vs = []
  for j in range(nv + 1):
    row = []
    for i in range(nu + 1):
      u = i / nu - 0.5; v = j / nv; w_ = yard * (0.96 - 0.05 * v)   # the foot a little narrower
      belly = 0.9 * (1 - (2 * u) ** 2) * math.sin(math.pi * min(1.0, v * 1.1)) * R_.get('belly', 1.0)
      row.append(bm.verts.new((head.x + 0.2 + belly, u * w_, yz - v * sail_h)))
    vs.append(row)
  for j in range(nv):
    for i in range(nu): bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
  uvl = bm.loops.layers.uv.new()
  for f_ in bm.faces:
    for l in f_.loops: l[uvl].uv = (l.vert.co.y / 1.2, l.vert.co.z / 1.2)
  me = bpy.data.meshes.new('sail'); bm.to_mesh(me); bm.free(); me.uv_layers[0].name = 'src'; so = bpy.data.objects.new('sail', me); bpy.context.collection.objects.link(so)
  bpy.context.view_layer.objects.active = so; md = so.modifiers.new('th', 'SOLIDIFY'); md.thickness = 0.02; bpy.ops.object.modifier_apply(modifier='th')   # 6 mm baked light through from the back face: white specks (vehicles34)
  finish(so, 'sail')
  # shrouds to each gunwale abreast the mast, forestay to the stem, backstay to the stern
  for side in (-1, 1):
    for dx in (-0.6, 0.0):
      pts, top = sec(dx / (L_ / 2)); hw = max(abs(y) for y, z in pts)
      bar(V3((dx, side * hw, top)), head + V3((0, side * 0.08, -0.3)), 0.012, 'hide', sides=5)
  bar(V3((L_ / 2 * 0.95, 0, sec(0.95)[1])), head + V3((0.05, 0, -0.2)), 0.012, 'hide', sides=5)
  bar(V3((-L_ / 2 * 0.95, 0, sec(-0.95)[1])), head + V3((-0.05, 0, -0.25)), 0.012, 'hide', sides=5)
  # sheets from the sail's lower corners down to the deck
  for side in (-1, 1): bar(V3((head.x + 0.2, side * yard * 0.45, yz - sail_h)), V3((-L_ * 0.3, side * 0.5, sec(-0.6)[1])), 0.01, 'hide', sides=5)
  # steering oar on the right (starboard) quarter, blade down in the water
  pts, top = sec(-0.8); hw = max(abs(y) for y, z in pts)
  so0 = V3((-0.4 * L_, hw + 0.08, top + 0.5)); so1 = V3((-0.5 * L_, hw + 0.25, zk + 0.05))   # blade tip level with the keel: never below the boat
  bar(so0, so1, 0.06, 'oak', sides=10)
  USE.append(('steer', so0.x, so0.y, top)); USE.append(('sail', head.x, 0, yz)); USE.append(('cargo', 0.0, 0.0, zk + 0.2))
  # what makes it read as a real trading ship (vehicles34: typicality rank 0, detail z -2.7): tall curved stem and stern
  # posts, cargo stowed in the well, oars stowed along the sides, braces from the yard ends, a heavier sail with seams
  for sgn in (1, -1):
    pts_, top_ = sec(sgn * 0.98); xe = sgn * L_ / 2 * 0.98
    tube([V3((xe - sgn * 0.3, 0, top_ - 0.4)), V3((xe + sgn * 0.12, 0, top_ + 0.3)), V3((xe + sgn * 0.18, 0, top_ + 1.0)), V3((xe + sgn * 0.02, 0, top_ + 1.6)), V3((xe - sgn * 0.2, 0, top_ + 1.85))],
         0.13, 'oak', taper=0.55, seg=10, wide=0.55, tall=1.4)
  for k, (xc, yc, kind) in enumerate(((-1.6, -0.6, 'barrel'), (-1.6, 0.6, 'barrel'), (0.9, -0.5, 'bale'), (1.0, 0.45, 'bale'), (1.7, 0.0, 'bale'))):
    pts_, top_ = sec(xc / (L_ / 2)); zf_ = zk + 0.35
    if kind == 'barrel': bar(V3((xc, yc, zf_)), V3((xc, yc, zf_ + 0.8)), 0.3, 'oak', sides=16); [bar(V3((xc, yc, zf_ + h_)), V3((xc, yc, zf_ + h_ + 0.04)), 0.315, 'black_iron' if 'black_iron' in M else 'hide', sides=16) for h_ in (0.1, 0.66)]
    else: panel(V3((xc, yc, zf_ + 0.2)), (0.6, 0.45, 0.38), 'hide', bevel=0.35)   # wrapped bales (cargo: kept light, it is payload not hull)
  for sgn in (-1, 1):
    for j in range(3):   # oars stowed along the inside of each side, resting on the half decks
      pts_, top_ = sec(0.0); hw_ = max(abs(y) for y, z in pts_) * 0.8
      bar(V3((-L_ * 0.3, sgn * (hw_ - j * 0.12), top_ - 0.1)), V3((L_ * 0.3, sgn * (hw_ - j * 0.12), top_ - 0.05)), 0.04, 'pine', sides=8)
    bar(V3((head.x + 0.12, sgn * yard / 2, yz)), V3((-L_ / 2 * 0.85, sgn * 0.6, sec(-0.85)[1] + 0.1)), 0.012, 'hide', sides=5)   # braces
  for i in range(1, 6):   # sewn-on reinforcing strips down the sail (cloths) and across (reefing band)
    yy = (i / 6 - 0.5) * yard * 0.93
    bar(V3((head.x + 0.2 + 0.9 * (1 - (2 * i / 6 - 1) ** 2) * 0.35 + 0.02, yy, yz - 0.1)), V3((head.x + 0.2 + 0.02, yy * 0.96, yz - sail_h + 0.1)), 0.018, 'hide', sides=4)
  # working features: steering oar, halyard, sheets, anchor stone, cargo well, bailer
  feat('steering_oar', 'control', so0, reach_from='steer', tags=['helm'], does='tiller turns the blade; one hand steers the ship')
  bar(base + V3((0.15, 0.0, 0.9)), base + V3((0.15, 0.0, 1.15)), 0.03, 'oak', sides=6)   # cleat on the mast
  feat('halyard', 'control', base + V3((0.15, 0, 1.0)), does='hauls the yard and sail up the mast, made fast on the cleat')
  ap = V3((L_ * 0.36, 0.0, sec(0.72)[1] + 0.02)); anchor_stone(ap, 0.16, V3((L_ * 0.46, 0, sec(0.9)[1] + 0.05)))
  feat('anchor', 'control', ap + V3((0, 0, 0.12)), tags=['anchor'], does='a holed stone on a rope, let go over the bow')
  bw_ = V3((-L_ * 0.12, 0.5, zk + 0.35)); open_vessel(bw_, (0.12, 0.09, 0.1), 'oak', wall=0.012)
  feat('bailer', 'holder', bw_, r=0.07, depth=0.09, does='scoops bilge water over the side')


from mathutils import Matrix

def _mat(name, tint, tex, scale, metal=0.0, target=None, contrast=1.0, rough=None, smooth=False, spec=None):
  """scanned-material helper for non-wood parts (metal, rubber, leather). Metalness is carried as a material property
  (tw_metal) and baked separately: a metallic node would bake a black diffuse colour. target = the part's real mean linear
  albedo: the tint is solved from the scan's own mean (green_metal_rust averages 0.05, so a plain tint painted the frame black)"""
  if target is not None:
    import numpy as _np
    im = img(tex + '_d.webp', False); px = _np.empty(im.size[0] * im.size[1] * 4, _np.float32); im.pixels.foreach_get(px)
    mean = (_np.clip(px.reshape(-1, 4)[:, :3], 0, 1) ** 2.2).mean(0)
    lum = float(mean @ _np.array([0.2126, 0.7152, 0.0722]))
    tint = tuple(t / max(1e-3, lum) for t in target)   # scan made grey first: per-channel gains (x40 blue on metal_plate) turned its noise purple
  if name not in M:
    M[name] = wood_mat(name, tint, 0.0, tex, scale); M[name]['tw_metal'] = metal
    if spec is not None: M[name]['tw_spec'] = spec   # glTF specularFactor; clear coat / varnish = 1.0 (craft bakes a per-part map)
    if rough is not None:   # finished surfaces (clear coat, glass, chrome): their own roughness, not the scan's
      nt = M[name].node_tree; b_ = nt.nodes['Principled BSDF']
      for l_ in list(b_.inputs['Roughness'].links): nt.links.remove(l_)
      b_.inputs['Roughness'].default_value = rough
    if smooth:   # pressed and painted, cast, moulded or glass: no scan relief (the corrugated scan normal read as ribbed paint)
      nt = M[name].node_tree; b_ = nt.nodes['Principled BSDF']
      for l_ in list(b_.inputs['Normal'].links): nt.links.remove(l_)
    if target is not None:
      nt = M[name].node_tree; td = [n_ for n_ in nt.nodes if n_.type == 'TEX_IMAGE' and n_.image and n_.image.name.endswith('_d.webp')][0]
      bw = nt.nodes.new('ShaderNodeRGBToBW')
      for l_ in [l_ for l_ in nt.links if l_.from_node == td and l_.from_socket == td.outputs[0]]:
        to_ = l_.to_socket; nt.links.remove(l_); nt.links.new(bw.outputs[0], to_)
      nt.links.new(td.outputs[0], bw.inputs[0])
      if contrast < 1.0:   # steel: metal_plate's tread/scratch pattern read as a printed speckle on thin tubes
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.inputs['Factor'].default_value = 1.0 - contrast; mx.inputs[3].default_value = lum
        for l_ in [l_ for l_ in nt.links if l_.from_node == bw]:
          to_ = l_.to_socket; nt.links.remove(l_); nt.links.new(mx.outputs[0], to_)
        nt.links.new(bw.outputs[0], mx.inputs[2])
  return name

def ring(c, R, r, mat, seg=72, rseg=10, axis='y'):
  """a torus (rim, tyre, intake lip) centred at c, its axis along y (or x)"""
  bm = bmesh.new(); rows = []
  for i in range(seg):
    a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a); row = []
    for j in range(rseg):
      b = 2 * math.pi * j / rseg; rr = R + r * math.cos(b)
      row.append(bm.verts.new(c + (V3((r * math.sin(b), ca * rr, sa * rr)) if axis == 'x' else V3((ca * rr, r * math.sin(b), sa * rr)))))
    rows.append(row)
  for i in range(seg):
    for j in range(rseg): bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % rseg], rows[i][(j + 1) % rseg]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('ring'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('ring', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)

def spoked_wheel(c, R, mat_rim, mat_tyre, mat_spoke, n=32):
  tyre_r = F.get('tyre_r', 0.019)
  ring(c, R - tyre_r, tyre_r, mat_tyre)                     # tyre: the wheel's outer radius is R
  ring(c, R - 2 * tyre_r - 0.006, 0.009, mat_rim, rseg=8)   # rim
  hub = bar(c + V3((0, -0.062, 0)), c + V3((0, 0.062, 0)), 0.022, mat_rim, sides=12)   # axle to the dropouts
  rr = R - 2 * tyre_r - 0.012
  for k in range(n):   # tangent-laced spokes from alternating hub flanges
    a = 2 * math.pi * k / n; side = 1 if k % 2 else -1; off = (0.35 if k % 4 < 2 else -0.35)
    p0 = c + V3((math.cos(a + off) * 0.02, side * 0.04, math.sin(a + off) * 0.02)); p1 = c + V3((math.cos(a) * rr, 0, math.sin(a) * rr))
    bar(p0, p1, 0.0011, mat_spoke, sides=4)

def bicycle():
  R = F.get('wheel_r', 0.35); wb = F.get('wheelbase_m', 1.05); frame = _mat('frame_paint', None, 'green_metal_rust', 2.0, target=tuple(F.get('paint', (0.07, 0.1, 0.06))))
  steel = _mat('steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.42, 0.4, 0.37), contrast=0.3); rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  leather = _mat('saddle_leather', (0.85, 0.6, 0.42), 'brown_leather', 4.0)
  ra = V3((-wb * 0.42, 0, R)); fa = V3((wb * 0.6, 0, R))                     # rear / front axle
  # head tube 14 cm long, its foot well above the tyre, the front axle out ahead: the down tube clears the front tyre by 2 cm
  # (wheel fit tests 12 Dec: the old down tube ran 2 cm into the tyre's crown, a frame no wheel could turn in)
  bb_ = V3((0.0, 0, R - 0.07)); st = V3((-0.11, 0, R + 0.46)); ht = V3((wb * 0.46, 0, R + 0.58)); hb = V3((wb * 0.5, 0, R + 0.44))
  tr = 0.0145
  for a, b in ((bb_, st), (st, ht), (bb_, hb), (hb, ht)): bar(a, b, tr, frame, sides=12)          # seat, top, down, head tubes
  for sgn in (-1, 1):
    bar(bb_ + V3((0, sgn * 0.03, 0)), ra + V3((0, sgn * 0.06, 0)), 0.009, frame, sides=10)        # chainstays
    bar(st + V3((0, sgn * 0.02, -0.03)), ra + V3((0, sgn * 0.06, 0)), 0.008, frame, sides=10)     # seatstays
    bar(hb + V3((0, sgn * 0.066, 0)), fa + V3((0.03, sgn * 0.062, 0)), 0.01, frame, sides=10)      # fork blades, clear of the spoke cone (motion check: the old blades cut the spokes as the wheel turned)
  n0_ = len(parts); spoked_wheel(ra, R, steel, rubber, steel); mover('wheel_rear', n0_, suspended=False); n0_ = len(parts); spoked_wheel(fa, R, steel, rubber, steel); mover('wheel_front', n0_, suspended=False)
  # seat post and saddle, stem and handlebar with grips
  sp = st + (st - bb_).normalized() * F.get('seatpost_m', 0.16); bar(st, sp, 0.012, steel, sides=10)
  sad = [sp + V3((0.13, 0, 0.03)), sp + V3((0.0, 0, 0.05)), sp + V3((-0.1, 0, 0.05))]
  tube(sad, 0.05, leather, taper=-0.9, seg=12, wide=1.0, tall=0.35)
  stem = ht + V3((0.02, 0, 0.12)); bar(ht, stem, 0.012, steel, sides=10)
  hw_ = F.get('bar_w', 0.56) / 2
  barp = [stem + V3((-0.12, -hw_, 0.02)), stem + V3((-0.02, -hw_ * 0.6, 0)), stem, stem + V3((-0.02, hw_ * 0.6, 0)), stem + V3((-0.12, hw_, 0.02))]
  tube(barp, 0.011, steel, taper=0.0, seg=10, wide=1.0, tall=1.0)
  for sgn in (-1, 1): bar(barp[0 if sgn < 0 else -1], barp[0 if sgn < 0 else -1] + V3((-0.11, 0, 0)), 0.016, leather, sides=10)
  # drive: chainring, cranks, pedals, rear sprocket, chain
  ring(bb_ + V3((0, 0.06, 0)), 0.09, 0.006, steel, seg=40, rseg=6); ring(ra + V3((0, 0.06, 0)), 0.035, 0.005, steel, seg=24, rseg=6)
  for sgn, ang in ((1, 0.6), (-1, 0.6 + math.pi)):
    cp = bb_ + V3((math.cos(ang) * 0.17, sgn * 0.08, math.sin(ang) * 0.17)); bar(bb_ + V3((0, sgn * 0.08, 0)), cp, 0.011, steel, sides=8)
    bar(cp + V3((0, sgn * 0.02, 0)), cp + V3((0, sgn * 0.11, 0)), 0.018, rubber, sides=6)
  ch = []
  for k in range(41):   # chain loop: top run, around the sprocket, bottom run, around the ring
    u = k / 40
    if u < 0.5: q = bb_ + (ra - bb_) * (u * 2); rad = 0.09 + (0.035 - 0.09) * (u * 2); ch.append(q + V3((0, 0.06, rad)))
    else: q = ra + (bb_ - ra) * ((u - 0.5) * 2); rad = 0.035 + (0.09 - 0.035) * ((u - 0.5) * 2); ch.append(q + V3((0, 0.06, -rad)))
  tube(ch, 0.004, steel, taper=0.0, seg=6, wide=1.2, tall=0.8)
  # working features: bell, lamp, basket, brake (era V safety bicycle)
  bl_ = barp[-1] + V3((0.0, -0.05, 0.03)); ring(bl_ + V3((0, 0, 0.02)), 0.02, 0.012, steel, seg=16, rseg=6); bar(barp[-1] + V3((0, -0.05, 0)), bl_ + V3((0, 0, 0.02)), 0.005, steel, sides=6)
  feat('bell', 'sound', bl_ + V3((0, 0, 0.02)), cue='bicycle_bell', reach_from='ride', tags=['bell'])
  lp = ht + V3((0.07, 0, -0.06)); bar(lp + V3((-0.07, 0, 0)), lp + V3((0.04, 0, 0)), 0.045, steel, sides=14); panel(lp + V3((0.045, 0, 0)), (0.01, 0.07, 0.07), steel, bevel=0.45)
  feat('lamp', 'light', lp + V3((0.05, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.8, 0.5], lumens=30, source='oil')
  bk = stem + V3((0.2, 0, -0.08)); open_vessel(bk, (0.15, 0.17, 0.2), 'pine', wall=0.01); bar(stem, bk + V3((-0.1, 0, 0)), 0.006, steel, sides=4)
  feat('basket', 'holder', bk, r=0.12, depth=0.18, reach_from='ride', does='carries bread, a bag, tools')
  for sgn in (-1, 1): bar(barp[0 if sgn < 0 else -1] + V3((-0.04, 0, -0.01)), barp[0 if sgn < 0 else -1] + V3((-0.1, -sgn * 0.0, -0.05)), 0.005, steel, sides=4)
  feat('brake_lever', 'control', barp[-1] + V3((-0.08, 0, -0.04)), reach_from='ride', does='spoon brake on the front tyre', tags=['brake'])
  feat('pedals', 'control', bb_ + V3((math.cos(0.6) * 0.17, 0.15, math.sin(0.6) * 0.17)), reach_from='ride', does='chain drive to the rear wheel')
  # parked as photographed: leaning a few degrees onto a side stand on the non-drive side. Bolt upright on two tyres it
  # would fall over, and reads as placed (owner 11 Dec: things look pasted)
  lean = math.radians(F.get('lean_deg', 10)); Rx = Matrix.Rotation(lean, 4, 'X')   # top leans to -y, onto the stand (vehicles48: it leaned away from it, world_rules: would topple)
  for o in parts: o.matrix_world = Rx @ o.matrix_world
  feat_xf(Rx)
  piv = Rx @ (bb_ + V3((-0.1, -0.045, 0.0))); foot = V3((piv.x + 0.02, piv.y - 0.15, 0.012))   # out to the side and under the crank, so the centre of mass sits well inside wheels + foot
  bar(piv, foot, 0.009, steel, sides=8); bar(foot + V3((0.03, 0, 0)), foot + V3((-0.03, -0.01, 0)), 0.012, steel, sides=8)
  sp = Rx @ sp; stem = Rx @ stem
  USE.append(('ride', sp.x, sp.y, sp.z + 0.06)); USE.append(('push', stem.x, stem.y, stem.z)); USE.append(('stand_up', piv.x, piv.y, piv.z))

def panel(c, size, mat, yaw=0.0, pitch=0.0, bevel=0.25):
  """a straight-cut board or sheet: a box with softly broken edges (no jitter: joinery and pressed steel are true)"""
  bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(0, pitch, yaw)); o = bpy.context.object
  o.scale = size; bpy.ops.object.transform_apply(scale=True, rotation=True)
  md = o.modifiers.new('bv', 'BEVEL'); md.width = min(size) * bevel; md.segments = 2; bpy.ops.object.modifier_apply(modifier='bv')
  log_uv(o); return finish(o, mat)


def wire_wheel(c, R, mat_rim, mat_tyre, mat_hub, mat_spoke, n=32, tyre_r=0.045, out=1, drum=None):
  """veteran-car wire wheel in the x-z plane, axis along y (13 Dec, asset-thread split: chunky artillery spokes read as a
  toy). 15 Dec (b3 motorcar detail): a real build. n spokes (a real count: 40 front, 48 rear, which carries the drive and
  the brake), cross-3 laced: alternate spokes to the inboard and outboard hub flanges, and on each flange alternately
  leading and trailing, so they cross as on a real wheel; the hub dished inboard (outboard flange near the rim plane),
  a brass nipple at every rim hole, a rolled clincher rim, a beaded pneumatic tyre with a non-skid tread in the shader
  (tread_rubber), a turned hub shell and a brass knock-off cap with two ears. out: +1 / -1, the wheel's outboard side
  along y. drum: a ribbed brake drum inboard (rear wheels), its material"""
  a_ = V3((0, out, 0)); Rm = R - tyre_r; N_ = 14   # 14 x 48 tyre: the tread is in the baked normal, not in triangles
  sec = []   # tyre section, squarish shoulders, from the bead round the crown and back
  for k in range(N_):
    b = -math.pi + 2 * math.pi * k / N_; cb, sb = math.cos(b), math.sin(b)
    sec.append((Rm + tyre_r * math.copysign(abs(cb) ** 0.8, cb), tyre_r * 0.98 * math.copysign(abs(sb) ** 0.75, sb)))
  arc = [0.0]
  for k in range(1, N_): arc.append(arc[-1] + math.hypot(sec[k][0] - sec[k - 1][0], sec[k][1] - sec[k - 1][1]))
  turned(c, a_, sec, mat_tyre, seg=48, closed=True, v0=-arc[N_ // 2])   # crown at v = 0 for the tread
  rb = R - 2 * tyre_r + 0.008   # rim: rolled clincher channel the tyre's beads sit in
  turned(c, a_, [(rb - 0.006, -0.029), (rb + 0.011, -0.033), (rb + 0.013, -0.028), (rb + 0.002, -0.02), (rb - 0.004, 0.0), (rb + 0.002, 0.02),
                 (rb + 0.013, 0.028), (rb + 0.011, 0.033), (rb - 0.006, 0.029), (rb - 0.013, 0.0)], mat_rim, seg=48, closed=True)
  # hub shell: inboard flange, barrel, outboard flange
  turned(c, a_, [(0.0, -0.082), (0.03, -0.082), (0.064, -0.077), (0.068, -0.071), (0.066, -0.062), (0.034, -0.058), (0.032, 0.006),
                 (0.056, 0.01), (0.06, 0.016), (0.058, 0.022), (0.04, 0.026), (0.04, 0.046)], mat_rim, seg=16, cap0=False, cap1=False)
  # brass knock-off cap with two ears
  turned(c, a_, [(0.043, 0.04), (0.049, 0.046), (0.049, 0.058), (0.043, 0.064), (0.037, 0.068), (0.037, 0.082), (0.031, 0.092), (0.02, 0.098), (0.0, 0.1)], mat_hub, seg=16, cap0=True, cap1=False)
  for s_ in (-1, 1): _box(c + a_ * 0.062 + V3((0, 0, s_ * 0.058)), (0.02, 0.008, 0.042), mat_hub)   # knock-off ears
  if drum:   # brake drum inboard of the hub, its cooling ribs turned in
    pr_ = [(0.035, -0.08), (0.118, -0.084)]
    for k in range(3): z0_ = -0.09 - k * 0.014; pr_ += [(0.124, z0_), (0.128, z0_ - 0.005), (0.124, z0_ - 0.01)]
    pr_ += [(0.12, -0.136), (0.06, -0.138), (0.04, -0.13)]
    turned(c, a_, pr_, drum, seg=20, cap0=False, cap1=True)
  re_ = rb - 0.011; m_ = n // 2; off = 3 * 4 * math.pi / n   # cross-3: hub hole three crossings round from the rim hole
  for k in range(n):
    a = 2 * math.pi * k / n; inb = k % 2 == 0; dir_ = 1 if (k // 2) % 2 else -1
    sf = -0.066 if inb else 0.016; rf = 0.062 if inb else 0.054
    ah = a + dir_ * off; h_ = c + V3((math.cos(ah) * rf, 0, math.sin(ah) * rf)) + a_ * sf
    r_ = c + V3((math.cos(a) * re_, 0, math.sin(a) * re_)) + a_ * (-0.004 if inb else 0.004)
    sbar(h_, r_, 0.0023, mat_spoke, sides=4)
    d_ = (r_ - h_).normalized(); sbar(r_ - d_ * 0.016, r_ + d_ * 0.004, 0.0034, mat_hub, sides=4)   # nipple


def wood_wheel(c, R, mat_wood, mat_tyre, mat_hub, n=12, tyre_r=0.045):
  """artillery wheel in the x-z plane, axis along y: turned wooden spokes into a felloe, solid rubber tyre, steel hub"""
  ring(c, R - tyre_r, tyre_r, mat_tyre, seg=72, rseg=12)
  fr = R - 2 * tyre_r - 0.02; ring(c, fr, 0.03, mat_wood, seg=72, rseg=8)
  for k in range(n):
    a = 2 * math.pi * k / n; d_ = V3((math.cos(a), 0, math.sin(a)))
    tube([c + d_ * 0.08, c + d_ * (fr * 0.55), c + d_ * (fr - 0.01)], 0.026, mat_wood, taper=0.35, seg=8, wide=0.75, tall=1.2)
  bar(c + V3((0, -0.09, 0)), c + V3((0, 0.09, 0)), 0.085, mat_hub, sides=16)


# ---- motor car detail (b3, 15 Dec): deep-buttoned upholstery, turned lamps (shared helpers in bakedetail.py), and
# materials whose fine detail (pleat creases, button wrinkles, tread, honeycomb, ribbed mats) is built in the shader
# from the part's own metre UVs, so the atlas bake carries it into the normal and colour maps (it costs no triangles,
# and survives the LOD decimation that would flatten the same detail in geometry). Motor car only.
def _diamond(n, L, uv, dx, dy):
  """deep-buttoning lattice from metre UVs (buttons at u = i dx, v = j dy, i + j even): signed offsets (sa, sb) from
  the nearest button in diamond units, and de = distance to the nearest diamond edge (the pleat crease)"""
  U, V = _uvxy(n, L, uv); p = _mth(n, L, 'DIVIDE', U, dx); q = _mth(n, L, 'DIVIDE', V, dy)
  a = _mth(n, L, 'MULTIPLY', _mth(n, L, 'ADD', p, q), 0.5); b = _mth(n, L, 'MULTIPLY', _mth(n, L, 'SUBTRACT', p, q), 0.5)
  sa = _mth(n, L, 'SUBTRACT', a, _mth(n, L, 'ROUND', a)); sb = _mth(n, L, 'SUBTRACT', b, _mth(n, L, 'ROUND', b))
  ea = _mth(n, L, 'SUBTRACT', 0.5, _mth(n, L, 'ABSOLUTE', sa)); eb = _mth(n, L, 'SUBTRACT', 0.5, _mth(n, L, 'ABSOLUTE', sb))
  return sa, sb, _mth(n, L, 'MINIMUM', ea, eb)


TUFT_DX, TUFT_DY = 0.078, 0.066   # button lattice (half a diamond each way): diamonds 15.6 cm wide x 13.2 cm tall
def tufted_leather(name, base):
  """the buttoned panels' leather: base's scan and colour, plus the crease along every diamond edge (where the hide is
  folded into a pleat), the dimple and radiating wrinkles round each button, rubbed paler crowns and dirt in the folds"""
  if name in M: return name
  _mat(name, None, 'brown_leather', 3.0, target=base, contrast=0.5, rough=0.45)
  def h_(n, L, uv):
    sa, sb, de = _diamond(n, L, uv, TUFT_DX, TUFT_DY)
    crease = _smooth(n, L, de, 0.0, 0.07, -1.0, 0.0)                                  # folded pleat line
    r = _mth(n, L, 'SQRT', _mth(n, L, 'ADD', _mth(n, L, 'MULTIPLY', sa, sa), _mth(n, L, 'MULTIPLY', sb, sb)))
    dimple = _smooth(n, L, r, 0.03, 0.2, -1.4, 0.0)                                    # pulled in round the button
    ang = _mth(n, L, 'ARCTAN2', sb, sa); wr = _mth(n, L, 'SINE', _mth(n, L, 'MULTIPLY', ang, 6.0))
    wr = _mth(n, L, 'MULTIPLY', wr, _smooth(n, L, r, 0.06, 0.3, 0.35, 0.0))            # gathered wrinkles fanning out
    return _mth(n, L, 'MULTIPLY', _mth(n, L, 'ADD', _mth(n, L, 'ADD', crease, dimple), wr), 0.0025)
  def c_(n, L, uv, base_):
    sa, sb, de = _diamond(n, L, uv, TUFT_DX, TUFT_DY)
    crown = _smooth(n, L, de, 0.16, 0.42, 0.0, 1.0)
    worn = _mixc(n, L, base_, _mth(n, L, 'MULTIPLY', crown, 0.55), (1.55, 1.35, 1.15))   # crowns rubbed paler and browner
    return _mixc(n, L, worn, _smooth(n, L, de, 0.0, 0.05, 0.6, 0.0), (0.45, 0.42, 0.4))   # dust in the folds
  return _detail(name, h_, strength=1.0, dist=0.004, colour=c_)


def tufted(O, eu, ev, en, W, H, T, mat, puff=0.02, edge=0.035, deep=0.018, btn_mat=None, pipe_mat=None):
  """a deep-buttoned upholstered panel (seat cushion, backrest) on the plane O + u eu + v ev (u 0..W, v 0..H), stuffed
  T thick along en: pillows between buttons on a diamond lattice, a pleat crease along every diamond edge, each button
  pulled deep, the edges rolled over to a piped welt. Closed shell; its flat back in btn_mat (plain hide). The grid
  lines run through the lattice at quarter steps, so every button, crown and crease midpoint is a vertex (an even
  grid missed the button pulls: the panel read as a quilt). Metre UVs with a button at the origin, matching
  tufted_leather's lattice. Returns (shell, button points)"""
  eu, ev, en = V3(eu).normalized(), V3(ev).normalized(), V3(en).normalized()
  ni = int((W - 2 * 0.07) / TUFT_DX); ni -= ni % 2; nj = int((H - 2 * 0.06) / TUFT_DY)
  u0 = (W - ni * TUFT_DX) / 2; v0 = (H - nj * TUFT_DY) / 2
  def lines(L_, o_, st):
    xs_ = sorted({0.0, L_, 0.012, L_ - 0.012} | {o_ + k * st for k in range(-int(o_ / st) - 1, int((L_ - o_) / st) + 2) if 0.0 < o_ + k * st < L_})
    out_ = [xs_[0]]
    for x_ in xs_[1:]:
      if x_ - out_[-1] > 0.005 or x_ == L_: out_.append(x_)
    if len(out_) > 2 and out_[-1] - out_[-2] < 0.005: del out_[-2]
    return out_
  US, VS = lines(W, u0, TUFT_DX / 4), lines(H, v0, TUFT_DY / 4); nu, nv = len(US) - 1, len(VS) - 1
  def hgt(u, v):
    d_ = min(u, W - u, v, H - v); e = math.sqrt(max(0.0, 1 - (1 - min(d_ / edge, 1.0)) ** 2))   # rolled edge
    p_, q_ = (u - u0) / TUFT_DX, (v - v0) / TUFT_DY; a_, b_ = (p_ + q_) / 2, (p_ - q_) / 2
    fa, fb = a_ - math.floor(a_), b_ - math.floor(b_)
    pil = (math.sin(math.pi * fa) * math.sin(math.pi * fb)) ** 0.55                       # pillow, 0 on the creases
    sa, sb = fa - round(fa), fb - round(fb); r = math.hypot(sa, sb)
    tuft = puff * (pil - 1.0) - deep * math.exp(-(r / 0.13) ** 2)
    g = min(1.0, d_ / (edge * 1.4)); g = g * g * (3 - 2 * g)
    return T * e + tuft * g * e
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('src'); G = []
  for i in range(nu + 1):
    u = US[i]; G.append([bm.verts.new(O + eu * u + ev * VS[j] + en * hgt(u, VS[j])) for j in range(nv + 1)])
  for i in range(nu):
    for j in range(nv):
      f = bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
      for l_, (a_, b_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l_[uvl].uv = (US[a_] - u0, VS[b_] - v0)
  ring_ = [G[i][0] for i in range(nu + 1)] + [G[nu][j] for j in range(1, nv + 1)] + [G[i][nv] for i in range(nu - 1, -1, -1)] + [G[0][j] for j in range(nv - 1, 0, -1)]
  f = bm.faces.new(ring_[::-1]); f.material_index = 1 if btn_mat else 0
  for l_ in f.loops: co_ = l_.vert.co - O; l_[uvl].uv = (co_.dot(eu) - u0, co_.dot(ev) - v0)
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('tufted'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('tufted', me); bpy.context.collection.objects.link(o)
  for p_ in me.polygons: p_.use_smooth = True
  finish(o, mat); btns = []
  if btn_mat: me.materials.append(M[btn_mat] if btn_mat in M else M['oak'])
  for i in range(ni + 1):
    for j in range(nj + 1):
      if (i + j) % 2: continue
      u, v = u0 + i * TUFT_DX, v0 + j * TUFT_DY; p_ = O + eu * u + ev * v + en * hgt(u, v); btns.append(p_)
      if btn_mat: turned(p_ - en * 0.004, en, [(0.0105, 0.0), (0.008, 0.0065), (0.0, 0.0088)], btn_mat, seg=8, cap0=False, cap1=False)
  if pipe_mat:   # piped welt round the panel's edge: a closed cord just proud of the rolled seam
    pts = [O + eu * u + ev * v + en * 0.004 for u, v in ([(W * i / 24, 0.004) for i in range(25)] + [(W - 0.004, H * j / 12) for j in range(1, 13)]
                                                       + [(W - W * i / 24, H - 0.004) for i in range(1, 25)] + [(0.004, H - H * j / 12) for j in range(1, 12)])]
    loop_tube(pts, 0.0065, pipe_mat, seg=6)
  return o, btns


def tread_rubber(name):
  """pneumatic tyre rubber with a period non-skid tread: a plain centre band between two grooves, staggered blocks on
  the shoulders, fine moulding lines on the walls (UVs from turned(): u round the tyre, v across, 0 at the crown)"""
  if name in M: return name
  _mat(name, None, 'brown_leather', 6.0, target=(0.032, 0.03, 0.028), contrast=0.25, rough=0.7)
  def h_(n, L, uv):
    U, V = _uvxy(n, L, uv); av = _mth(n, L, 'ABSOLUTE', V)
    groove = _mth(n, L, 'MULTIPLY', _smooth(n, L, _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', av, 0.017)), 0.0, 0.0035, -1.0, 0.0),
                  _smooth(n, L, av, 0.0, 0.001, 1.0, 1.0))
    ph = _mth(n, L, 'ADD', _mth(n, L, 'DIVIDE', U, 0.034), _mth(n, L, 'MULTIPLY', _mth(n, L, 'GREATER_THAN', V, 0.0), 0.5))   # blocks staggered side to side
    sipe = _smooth(n, L, _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', _mth(n, L, 'FRACT', ph), 0.5)), 0.32, 0.4, 0.0, -1.0)
    shoulder = _mth(n, L, 'MULTIPLY', _smooth(n, L, av, 0.022, 0.026, 0.0, 1.0), _smooth(n, L, av, 0.046, 0.054, 1.0, 0.0))
    walls = _mth(n, L, 'MULTIPLY', _mth(n, L, 'SINE', _mth(n, L, 'MULTIPLY', V, 900.0)), _smooth(n, L, av, 0.06, 0.07, 0.0, 0.12))
    return _mth(n, L, 'MULTIPLY', _mth(n, L, 'ADD', _mth(n, L, 'ADD', groove, _mth(n, L, 'MULTIPLY', sipe, shoulder)), walls), 0.003)
  def c_(n, L, uv, base_):   # road dust settles in the grooves and on the lower walls
    U, V = _uvxy(n, L, uv); av = _mth(n, L, 'ABSOLUTE', V)
    return _mixc(n, L, base_, _smooth(n, L, av, 0.05, 0.09, 0.0, 0.6), (2.4, 2.1, 1.7))
  return _detail(name, h_, strength=1.0, dist=0.004, colour=c_)


def honeycomb_core(name):
  """radiator core: blackened brass cells in staggered rows (box-projected metre UVs on the core's face)"""
  if name in M: return name
  _mat(name, None, 'metal_plate', 3.0, metal=0.6, target=(0.06, 0.05, 0.035), contrast=0.08, rough=0.55)
  def cells(n, L, uv):   # Fac 1 on the cell walls (the 'mortar'), 0 in the cell mouths
    br = n.new('ShaderNodeTexBrick'); L.new(uv, br.inputs['Vector']); br.inputs['Scale'].default_value = 1.0
    br.inputs['Mortar Size'].default_value = 0.0018; br.inputs['Brick Width'].default_value = 0.012; br.inputs['Row Height'].default_value = 0.009
    br.inputs['Mortar Smooth'].default_value = 0.3; br.offset = 0.5; return br.outputs['Fac']
  h_ = lambda n, L, uv: _mth(n, L, 'MULTIPLY', cells(n, L, uv), 0.0014)
  c_ = lambda n, L, uv, base_: _mixc(n, L, base_, _mth(n, L, 'MULTIPLY', _mth(n, L, 'SUBTRACT', 1.0, cells(n, L, uv)), 0.7), (0.3, 0.28, 0.26))   # dark cell mouths, brass-bronze walls
  return _detail(name, h_, strength=1.0, dist=0.002, colour=c_)


def ribbed_mat(name):
  """running-board covering: ribbed black linoleum, ribs 12 mm apart along the board, scuffed paler where feet land"""
  if name in M: return name
  _mat(name, None, 'brown_leather', 4.0, target=(0.03, 0.028, 0.026), contrast=0.3, rough=0.6)
  def h_(n, L, uv):
    U, V = _uvxy(n, L, uv); s_ = _mth(n, L, 'SINE', _mth(n, L, 'MULTIPLY', U, 2 * math.pi / 0.012))
    return _mth(n, L, 'MULTIPLY', _smooth(n, L, s_, -0.2, 0.4, 0.0, 1.0), 0.0012)
  def c_(n, L, uv, base_):
    nz = n.new('ShaderNodeTexNoise'); L.new(uv, nz.inputs['Vector']); nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 4
    return _mixc(n, L, base_, _smooth(n, L, nz.outputs['Fac'], 0.5, 0.7, 0.0, 0.7), (2.2, 2.0, 1.8))
  return _detail(name, h_, strength=1.0, dist=0.002, colour=c_)


def fine_wood(name, target):
  """close-grained varnished mahogany for dash, floor and wheel rim: the rough_wood scan at a fine scale and low
  contrast (at 1 m scale its log grain read as a split log), with long figured grain lines built in the shader along
  the part's metre UVs and a faint varnish ripple in the bump"""
  if name in M: return name
  _mat(name, None, 'rough_wood', 4.0, target=target, contrast=0.22, rough=0.26, smooth=True)
  def grain(n, L, uv):
    w = n.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'X'; L.new(uv, w.inputs['Vector'])
    w.inputs['Scale'].default_value = 22.0; w.inputs['Distortion'].default_value = 7.0; w.inputs['Detail'].default_value = 3.0
    w.inputs['Detail Scale'].default_value = 1.4; return w.outputs['Fac']
  h_ = lambda n, L, uv: _mth(n, L, 'MULTIPLY', grain(n, L, uv), 0.00025)
  c_ = lambda n, L, uv, base_: _mixc(n, L, base_, _smooth(n, L, grain(n, L, uv), 0.35, 0.8, 0.0, 0.55), (0.55, 0.5, 0.45))
  return _detail(name, h_, strength=1.0, dist=0.002, colour=c_)


def coachline(c, n, w, h, mat, inset=0.03, lw=0.0045, proud=0.0016):
  """a hand-painted coachline: a thin raised line (a bead under the paint) round a panel face (centre c, outward normal
  n, w along the face's horizontal, h up), inset from its edges. Its face stands 1.6 mm proud and the uprights stop
  1 mm short of the rails: world_rules surfaces bins faces by the millimetre, so a 0.5 mm line and its corner
  overlaps read as coplanar z-fight (15 Dec, 12 pairs)"""
  n = V3(n).normalized(); t = V3((0, 0, 1)).cross(n).normalized(); up = n.cross(t).normalized(); out = []; th = proud + 0.0002
  for s_ in (-1, 1):
    p_ = c + up * s_ * (h / 2 - inset) + n * (proud - th / 2)
    out.append(_box(p_, (abs(t.x) * (w - 2 * inset) + abs(n.x) * th + 1e-5, abs(t.y) * (w - 2 * inset) + abs(n.y) * th + 1e-5, lw), mat))
    p_ = c + t * s_ * (w / 2 - inset) + n * (proud - th / 2)
    out.append(_box(p_, (abs(t.x) * lw + abs(n.x) * th + 1e-5, abs(t.y) * lw + abs(n.y) * th + 1e-5, h - 2 * inset - lw - 0.002), mat))
  return out


def head_lamp(c, mat_brass, mat_lens, mat_black):
  """an acetylene head lamp, lathe-turned brass (original): domed back, a drum with a rolled bead, a deep front bezel
  with a cable-twist band, a bevelled lens, a ventilated chimney on top, carried on trunnion pins in a U-fork. The lamp
  looks along +x from centre c. Returns the lens centre"""
  R_ = 0.085
  turned(c, (1, 0, 0), [(0.0, -0.125), (0.032, -0.122), (0.058, -0.108), (0.074, -0.09), (0.082, -0.07), (R_, -0.05), (R_, 0.012),
                        (0.091, 0.016), (0.093, 0.022), (0.091, 0.028), (R_ + 0.001, 0.032), (0.088, 0.036)], mat_brass, seg=28, cap0=False, cap1=False)   # back dome, drum, bead
  turned(c, (1, 0, 0), [(0.087, 0.034), (0.097, 0.038), (0.1, 0.046), (0.1, 0.058), (0.097, 0.066), (0.09, 0.07), (0.079, 0.07), (0.077, 0.064)], mat_brass, seg=28, cap0=False, cap1=False)   # front bezel
  for k in range(2): turned(c + V3((0.045 + k * 0.009, 0, 0)), (1, 0, 0), [(0.1005, -0.0028), (0.1032, 0.0), (0.1005, 0.0028)], mat_brass, seg=28, closed=True)   # rolled bands
  turned(c, (1, 0, 0), [(0.0, 0.074), (0.035, 0.072), (0.064, 0.066), (0.078, 0.06), (0.078, 0.058)], mat_lens, seg=28, cap0=False, cap1=True)   # lens
  turned(c, (1, 0, 0), [(0.0, 0.045), (0.078, 0.045)], mat_black, seg=24, cap0=False, cap1=False)   # silvered reflector disc behind the lens
  ch = c + V3((-0.03, 0, R_ - 0.004))   # chimney
  turned(ch, (0, 0, 1), [(0.03, 0.0), (0.028, 0.006), (0.016, 0.01), (0.015, 0.05), (0.024, 0.054), (0.026, 0.06), (0.02, 0.068), (0.012, 0.076), (0.006, 0.084), (0.0, 0.086)], mat_brass, seg=20, cap0=True, cap1=False)
  for k in range(6):   # vent slots under the chimney cap
    a = 2 * math.pi * k / 6; _box(ch + V3((math.cos(a) * 0.0152, math.sin(a) * 0.0152, 0.038)), (0.004, 0.004, 0.016), mat_black)
  for s_ in (-1, 1): turned(c + V3((0, s_ * (R_ - 0.004), 0)), (0, s_, 0), [(0.014, 0.0), (0.016, 0.006), (0.012, 0.012), (0.012, 0.03), (0.016, 0.034), (0.0, 0.036)], mat_brass, seg=14, cap0=True, cap1=False)   # trunnion knobs
  return c + V3((0.074, 0, 0))


def side_lamp(c, sgn, mat_brass, mat_lens, mat_red, mat_black):
  """an oil side lamp (original): a turned upright body on a bracket, chimney with a crown cap, a front lens in a
  short turned barrel, a red ruby jewel at the back and a plain one facing out. Returns the front lens centre"""
  turned(c, (0, 0, 1), [(0.0, -0.1), (0.03, -0.1), (0.05, -0.094), (0.056, -0.08), (0.056, 0.05), (0.06, 0.055), (0.06, 0.062), (0.048, 0.068),
                         (0.026, 0.074), (0.022, 0.12), (0.032, 0.126), (0.034, 0.132), (0.024, 0.14), (0.012, 0.152), (0.0, 0.156)], mat_brass, seg=20, cap0=True, cap1=False)
  turned(c + V3((0.04, 0, 0.0)), (1, 0, 0), [(0.04, 0.0), (0.042, 0.012), (0.046, 0.016), (0.046, 0.034), (0.041, 0.038), (0.034, 0.038)], mat_brass, seg=24, cap0=False, cap1=False)
  turned(c + V3((0.04, 0, 0.0)), (1, 0, 0), [(0.0, 0.036), (0.034, 0.033)], mat_lens, seg=24, cap0=False, cap1=False)
  turned(c + V3((-0.05, 0, 0.0)), (-1, 0, 0), [(0.016, 0.0), (0.018, 0.006), (0.0, 0.01)], mat_red, seg=12, cap0=True, cap1=False)
  turned(c + V3((0, sgn * 0.052, 0.0)), (0, sgn, 0), [(0.015, 0.0), (0.016, 0.006), (0.0, 0.009)], mat_lens, seg=12, cap0=True, cap1=False)
  return c + V3((0.076, 0, 0))


def motorcar():
  """era V-VI two-seat motor car (original design): steel ladder chassis on leaf springs, artillery wheels, front engine
  under a hinged bonnet behind an upright radiator, wooden dash, a lacquered wooden body tub with a buttoned leather bench,
  raked steering column, mudguards on running boards, two lamps"""
  R = F.get('wheel_r', 0.42); wb = F.get('wheelbase_m', 2.0); tr = F.get('track_m', 1.32)
  MC = mc_flags() if (F.get('wire_wheels') and F.get('artillery')) else dict.fromkeys(MC_KEYS, False)   # b3 form pass (motorcar_form.py): MC_<NAME>=0 builds that part as before
  if MC['PAINT'] and 'grime' not in F: F['grime'] = 0.2   # 15 Dec b3 form: craft's road-grime blotches at 0.7 read as dirty plastic on the lacquer
  if MC['COAT'] and 'clearcoat' not in F: F['clearcoat'] = True   # 16 Dec b3 pass 2: glTF clearcoat over the black lacquer (flat even black, no reflections)
  paint = _mat('body_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('paint', (0.16, 0.035, 0.03))), contrast=0.0, rough=0.14 if MC['PAINT'] else 0.3, smooth=True, spec=1.0)   # coach-painted and varnished (vehicles32: scan normal read as corrugated planks)
  steel = _mat('steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.42, 0.4, 0.37), contrast=0.3)
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5)
  brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.36, 0.13), contrast=0.2 if F.get('wire_wheels') else 0.35, rough=0.28, smooth=True)   # polished brass (13 Dec: the real cars and the photo repaint shine; aged 0.26 read brown. 15 Dec b3: contrast 0.35 read as hammered foil on the turned lamps)
  if MC['BRASS']: mc_brass_tarnish('brass')   # b3 form: tarnish in the recesses, verdigris specks (flat yellow read as plastic)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  leather = _mat('seat_leather', None, 'brown_leather', 3.0, target=(0.15, 0.035, 0.028), contrast=0.5, rough=0.45)   # oxblood buttoned leather (real veteran cars, photo repaint)
  wood = _mat('varnished_wood', None, 'rough_wood', 1.0, target=tuple(F.get('varnish', (0.1, 0.055, 0.028))), contrast=0.6, rough=0.4)   # dark varnished ash/mahogany, not raw pale oak (v32 dash read as a crate)
  lens_ = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.48), contrast=0.05, rough=0.06, smooth=True)   # bevelled clear lens over a silvered reflector
  wheelp = _mat('wheel_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('wheel_paint', (0.03, 0.03, 0.03))), contrast=0.0, rough=0.3, smooth=True, spec=1.0)
  ww = F.get('wire_wheels')   # 15 Dec (b3 motorcar detail): the wire-wheeled car gets the fine build below; the artillery one stays as it was
  if ww:
    tuftl = tufted_leather('tufted_leather', (0.15, 0.035, 0.028)); tread = tread_rubber('tyre_tread'); core_ = honeycomb_core('radiator_core')
    boardm = ribbed_mat('board_mat'); spoke = _mat('spoke_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.3, 0.29, 0.27), contrast=0.25, rough=0.35)
    ruby = _mat('ruby_glass', None, 'metal_plate', 3.0, target=(0.3, 0.02, 0.015), contrast=0.05, rough=0.08, smooth=True)
    paint_wear('body_paint', chips_z=(0.5, 0.85), chip_col=(0.2, 0.19, 0.17), rub=0.12 if MC['PAINT'] else F.get('paint_rub', 0.45), rub_col=(0.16, 0.13, 0.1), recess=0.25 if MC['PAINT'] else 0.5)   # chipped low, rubbed thin on the edges, dust in the corners
    wood = fine_wood('dash_mahogany', tuple(F.get('varnish', (0.1, 0.055, 0.028))))   # 15 Dec: the dash read as a split log
    wing = _mat('wing_paint', None, 'rusty_painted_metal', 1.5, target=(0.022, 0.022, 0.022), contrast=0.0, rough=0.16 if MC['PAINT'] else 0.28, smooth=True, spec=1.0)   # black enamelled wings
    lining = _mat('coach_lining', None, 'rusty_painted_metal', 1.5, target=(0.5, 0.38, 0.15), contrast=0.0, rough=0.3, smooth=True, spec=1.0)   # gold coachlines on the green
    if MC['COAT']: mc_paint_coat('body_paint'); mc_paint_coat('wing_paint')   # orange peel and panel waviness in the lacquer
  art_ = ww and F.get('artillery')   # 16 Dec: eye-checked brass-era refs (19 kept) nearly all run varnished wooden artillery wheels
  if art_: spk_ = fine_wood('spoke_ash', tuple(F.get('spoke_wood', (0.3, 0.17, 0.07))))
  xr = -wb / 2 + 0.15; xf = wb / 2 + 0.15                       # rear / front axle (engine forward)
  for xa in (xr, xf):
    for sgn in (-1, 1): n0_ = len(parts); (mc_art_wheel(V3((xa, sgn * tr / 2, R - (0.004 if MC['TYRE'] else 0.0))), R, spk_, tread, brass, wheelp, black, n=10 if xa == xf else 12, tyre_r=0.05, out=sgn, drum=black if xa == xr else None, sq=0.004 if MC['TYRE'] else 0.0) if MC['WHEELS'] else wood_wheel(V3((xa, sgn * tr / 2, R)), R, spk_, tread, brass, n=10 if xa == xf else 12, tyre_r=0.05) if ww and art_ else wire_wheel(V3((xa, sgn * tr / 2, R)), R, wheelp, tread, brass, spoke, n=40 if xa == xf else 48, out=sgn, drum=black if xa == xr else None) if ww else wood_wheel(V3((xa, sgn * tr / 2, R)), R, paint, rubber, black)); mover('wheel_%s_%s' % ('front' if xa == xf else 'rear', 'left' if sgn > 0 else 'right'), n0_, steer=(xa == xf))   # spokes painted with the body (vehicles27: bare pale wood read as a toy)
    bar(V3((xa, -tr / 2, R)), V3((xa, tr / 2, R)), 0.03, black, sides=10)                       # axle beam
  zc = R + 0.16; cw = F.get('chassis_w', 0.8)
  for sgn in (-1, 1):
    panel(V3(((xr + xf) / 2 - 0.05, sgn * cw / 2, zc)), (wb + 0.75, 0.05, 0.12), black, bevel=0.1)   # side rails
    for xa in (xr, xf):   # leaf springs: three leaves, shortest at the bottom
      for q in range(3):
        Lq = 0.9 - q * 0.22; zq = zc - 0.102 - q * 0.0125
        o = panel(V3((xa, sgn * cw / 2, zq)), (Lq, 0.05, 0.012), black, bevel=0.2)
        # leaves curve up to the shackles: cut along the length first (a bare box only rose flat, its face landing
        # coplanar on the rail bottom: world_rules surfaces, motor car 11 Dec)
        bm_ = bmesh.new(); bm_.from_mesh(o.data); mw_ = o.matrix_world
        bmesh.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if abs((mw_.to_3x3() @ (e.verts[0].co - e.verts[1].co)).normalized().x) > 0.9], cuts=10, use_grid_fill=True)
        bm_.to_mesh(o.data); bm_.free()
        for v in o.data.vertices: w_ = mw_ @ v.co; v.co = mw_.inverted() @ (w_ + V3((0, 0, 0.18 * (w_.x - xa) ** 2 - 0.0004)))
      bar(V3((xa, sgn * cw / 2, R + 0.02)), V3((xa, sgn * cw / 2, zq - 0.01)), 0.022, black, sides=8)   # spring seat
  for xq in (xr - 0.25, (xr + xf) / 2, xf - 0.35, xf + 0.3):
    panel(V3((xq, 0, zc)), (0.06, cw, 0.08), black, bevel=0.1)   # cross members
    if ww:   # hot-riveted to the rails through the gusset: four heads each side
      for sgn in (-1, 1):
        for dx_ in (-0.018, 0.018):
          for dz_ in (-0.028, 0.028): rivet(V3((xq + dx_, sgn * (cw / 2 + 0.025), zc + dz_)), V3((0, sgn, 0)), 0.0075, black)
  # radiator and bonnet
  xrad = xf + 0.32; zt = zc + 0.66
  if MC['BODY']: mc_radiator_shell(xrad, zc, zt, brass)   # b3 form: swept shell, rolled lip, arched top (a brass box read as a crate)
  else: panel(V3((xrad, 0, (zc + zt) / 2 + 0.02)), (0.09, 0.62, zt - zc + 0.04), brass, bevel=0.12)
  if MC['CORE']: mc_radiator_core(xrad, zc, zt)   # b3 pass 2: tubes and fins with depth (cells in a texture read flat)
  else: panel(V3((xrad + 0.03, 0, (zc + zt) / 2 + 0.02)), (0.05, 0.5, zt - zc - 0.1), core_ if ww else black, bevel=0.1)    # radiator core (honeycomb cells in the shader)
  if ww: turned(V3((xrad, 0, zt + (0.05 if MC['BODY'] else 0.02))), (0, 0, 1), [(0.03, 0.0), (0.034, 0.008), (0.034, 0.03), (0.026, 0.038), (0.026, 0.046), (0.033, 0.052), (0.035, 0.06), (0.028, 0.068), (0.014, 0.074), (0.0, 0.076)], brass, seg=20, cap0=True, cap1=False)   # turned filler cap
  else: bar(V3((xrad, 0, zt + 0.02)), V3((xrad, 0, zt + 0.09)), 0.035, brass, sides=12)                  # filler cap
  xd = xf - 0.55; Lb = xrad - xd - 0.06
  # the top sheets sit 4 mm clear of the dash board behind, the radiator shell ahead and the side sheets under them
  # (door frame tests 12 Dec: shut, each half was sunk into all three, a rest contact the drive check let pass)
  xb0_, xb1_ = xd + 0.024, xrad - 0.049; zst_ = zt - (0.11 if MC['BODY'] else 0.044)   # b3 form: side sheets stop under the top halves' turned-down shoulders
  for sgn in (-1, 1):   # bonnet: fixed louvred side sheets; the two top sheets meet at the centre hinge and each lifts on it
    panel(V3((xd + Lb / 2 + 0.02, sgn * 0.29, (zc + 0.06 + zst_) / 2)), (Lb, 0.02, zst_ - zc - 0.06), paint, bevel=0.2)
    if MC['BODY']: mc_louvres(xd + 0.1, sgn, zc + 0.33, 6, paint, black)   # pressed louvres
    else:
      for k in range(4): panel(V3((xd + 0.12 + k * 0.08, sgn * 0.302, zc + 0.36)), (0.035, 0.01, 0.22), black, bevel=0.2)   # louvres
    if ww: coachline(V3((xd + Lb / 2 + 0.02, sgn * 0.3, (zc + 0.06 + zst_) / 2)), (0, sgn, 0), Lb, zst_ - zc - 0.06, lining, inset=0.035)
    n0_ = len(parts); (mc_bonnet_half(sgn, xb0_, xb1_, zt, paint) if MC['BODY'] else panel(V3(((xb0_ + xb1_) / 2, sgn * 0.16, zt - 0.03)), (xb1_ - xb0_, 0.31, 0.02), paint, yaw=0.0, pitch=0.0, bevel=0.2))
    # (motion check 11 Dec: a whole half, side sheet included, swept 0.67 m and struck the lamps and front wings)
    mover('bonnet_%s' % ('left' if sgn > 0 else 'right'), n0_, kind='door', pivot=(xd + Lb / 2 + 0.02, 0, zt - 0.02), axis=(1, 0, 0), open_deg=sgn * 85)   # 85 deg: both halves up together stay clear of each other
  bar(V3((xd + 0.02, 0, zt - 0.02)), V3((xrad - 0.04, 0, zt - 0.02)), 0.012, brass, sides=8)          # bonnet hinge
  # dash and body tub
  bw = F.get('body_w', 1.12); zf = zc + 0.07; xb0 = xr - 0.2; xs = xb0 + 0.78   # seat box ends at xs; footwell to the dash
  panel(V3((xd, 0, zf + 0.3)), (0.04, bw - 0.1, 0.6), wood, bevel=0.15)                                # dash board
  hs, hf = 0.56, 0.3
  if MC['BODY']: mc_tub(xb0, xs, xd, zf, bw, hs, hf, paint, leather, lining, wood)   # b3 form: one lofted, barrelled tub (flat boxes read as graphics)
  else: panel(V3(((xb0 + xd) / 2, 0, zf)), (xd - xb0, bw, 0.03), wood, bevel=0.2)                           # floor
  for sgn in ((-1, 1) if not MC['BODY'] else ()):
    panel(V3(((xb0 + xs) / 2, sgn * bw / 2, zf + hs / 2)), (xs - xb0, 0.035, hs), paint, bevel=0.2)     # seat-box side
    panel(V3(((xs + xd) / 2, sgn * bw / 2, zf + hf / 2)), (xd - xs, 0.035, hf), paint, bevel=0.2)       # footwell side (step-in)
    tube([V3((xb0 + 0.02, sgn * bw / 2, zf + hs)), V3((xs - 0.02, sgn * bw / 2, zf + hs)), V3((xs + 0.06, sgn * bw / 2, zf + hf + 0.02)), V3((xd - 0.02, sgn * bw / 2, zf + hf))], 0.022, leather, taper=0.0, seg=8)   # rolled top edge
  if not MC['BODY']:
    panel(V3((xb0, 0, zf + hs / 2)), (0.05, bw, hs), paint, bevel=0.45)                                   # rounded tub back
    tube([V3((xb0, -bw / 2, zf + hs)), V3((xb0, bw / 2, zf + hs))], 0.022, leather, taper=0.0, seg=8)
  if ww:   # 15 Dec (b3): deep-buttoned bench. Stuffed pillows between buttons on a diamond lattice, each button pulled deep,
    # a pleat crease along every diamond edge (geometry for the pillows, the creases and wrinkles in the baked normal),
    # rolled edges to a piped welt; a painted riser under the cushion front. Cushion crown stays under the seat points.
    W_s = bw - 0.1
    tufted(V3((xb0 + 0.1, W_s / 2, zf + 0.25)), (0, -1, 0), (1, 0, 0), (0, 0, 1), W_s, 0.6, 0.09, tuftl, btn_mat=leather, pipe_mat=leather)
    Rb_ = Matrix.Rotation(-0.22, 3, 'Y'); ob_ = V3((xb0 + 0.1, 0, zf + 0.6)) + Rb_ @ V3((-0.04, W_s / 2, -0.24))
    tufted(ob_, (0, -1, 0), Rb_ @ V3((0, 0, 1)), Rb_ @ V3((1, 0, 0)), W_s, 0.48, 0.1, tuftl, btn_mat=leather, pipe_mat=leather)
    panel(V3((xb0 + 0.715, 0, zf + 0.13)), (0.03, W_s, 0.23), paint, bevel=0.2)                         # seat riser
    for sgn in ((-1, 1) if not MC['BODY'] else ()): coachline(V3(((xb0 + xs) / 2, sgn * (bw / 2 + 0.0175), zf + hs / 2)), (0, sgn, 0), xs - xb0, hs, lining, inset=0.05)
    if not MC['BODY']: coachline(V3((xb0 - 0.025, 0, zf + hs / 2)), (-1, 0, 0), bw, hs, lining, inset=0.06)
  else:
    panel(V3((xb0 + 0.4, 0, zf + 0.3)), (0.6, bw - 0.1, 0.1), leather, bevel=0.45)                        # seat cushion
    panel(V3((xb0 + 0.1, 0, zf + 0.6)), (0.1, bw - 0.1, 0.48), leather, pitch=-0.22, bevel=0.45)          # backrest
    for r_ in range(3):   # deep buttoning: staggered rows of buttons pulled into the backrest
      for k in range(6 - r_ % 2): panel(V3((xb0 + 0.155 - 0.04 * r_, (k - (5 - r_ % 2) / 2) * (bw - 0.3) / 5, zf + 0.46 + 0.13 * r_)), (0.03, 0.025, 0.025), leather, bevel=0.45)
  bar(V3((xrad + 0.06, 0, zc + 0.1)), V3((xrad + 0.16, 0, zc + 0.1)), 0.012, black, sides=6); bar(V3((xrad + 0.16, 0, zc + 0.1)), V3((xrad + 0.16, 0, zc - 0.08)), 0.012, black, sides=6)   # starting crank
  # steering: column raked back from the dash to a wooden rim
  sc0 = V3((xd - 0.05, -0.25, zf + 0.15)); sc1 = V3((xs - 0.12, -0.25, zf + 0.72)); (sbar if ww else bar)(sc0, sc1, 0.022, black, sides=10)   # a true steel column on the wire-wheeled car (bar's jitter read as a knotted stick)
  rim = ring(V3((0, 0, 0)), 0.2, 0.016, wood, seg=48, rseg=8)
  ax_ = (sc1 - sc0).normalized(); rim.matrix_world = Matrix.Translation(sc1) @ V3((0, 1, 0)).rotation_difference(ax_).to_matrix().to_4x4()
  for k in range(3):
    a = 2 * math.pi * k / 3; d_ = rim.matrix_world.to_3x3() @ V3((math.cos(a), 0, math.sin(a))); (sbar if ww else bar)(sc1, sc1 + d_ * 0.19, 0.01, black, sides=6)
  # mudguards and running boards
  for sgn in (-1, 1):
    for xa in (xr, xf):
      arc = [V3((xa + math.cos(a) * (R + 0.07), sgn * tr / 2, R + math.sin(a) * (R + 0.07))) for a in [math.radians(d) for d in range(10, 175, 12)]]
      if MC['BODY']:   # b3 form: the wing sweeps down onto the running board (wings stopping in the air read as a toy)
        zb_top = zc - 0.0675 + 0.003; Rg_ = R + (0.078 if xa == xf else 0.07)
        mc_wing(V3((xa, sgn * tr / 2, R)), Rg_, 8 if xa == xf else 172, 150 if xa == xf else 30, ((xf - R - 0.145) if xa == xf else (xr + R + 0.145), zb_top), 0.185, wing, wing, 0.012 if xa == xf else 0.03, sgn)
      elif ww:   # pressed enamelled wing with turned-down edges and a rolled bead (the flattened tube read lumpy)
        guard(V3((xa, sgn * tr / 2, R)), R + (0.078 if xa == xf else 0.07), 10, 172, 0.185, wing, drop=0.012 if xa == xf else 0.03, n=30, t=0.003)   # front: shallower valance so the steered tyre clears it
      else: tube(arc, 0.02, black, taper=0.0, seg=10, wide=4.6, tall=0.12)
    Lrb_ = xf - xr - 2 * R - 0.05
    zbd_ = zc - (0.085 if MC['BODY'] else 0.08)
    panel(V3(((xr + xf) / 2, sgn * (tr / 2 + 0.02), zbd_)), (Lrb_, 0.22, 0.035 if MC['BODY'] else 0.025), boardm if ww else wood, bevel=0.2)   # running board (ribbed mat on the wire-wheeled car)
    if ww: sbar(V3(((xr + xf) / 2 - Lrb_ / 2 + 0.004, sgn * (tr / 2 + 0.128), zbd_)), V3(((xr + xf) / 2 + Lrb_ / 2 - 0.004, sgn * (tr / 2 + 0.128), zbd_)), 0.014, steel, sides=8)   # bright edge strip
    if MC['BODY']:   # splash apron from the board's inner edge up to the frame, and the board's iron brackets
      xa0_, xa1_ = xr + R + 0.1, xf - R - 0.1
      _mc_mesh([[V3((xa0_ + (xa1_ - xa0_) * i / 6, sgn * 0.565, zc - 0.064)), V3((xa0_ + (xa1_ - xa0_) * i / 6, sgn * 0.45, zc - 0.045))] for i in range(7)], wing, 'apron', thick=0.003, offset=0.0)
      for xq_ in ((xr + xf) / 2 - 0.36, (xr + xf) / 2 + 0.36): sbar(V3((xq_, sgn * 0.43, zc - 0.04)), V3((xq_, sgn * 0.62, zc - 0.1)), 0.009, black, sides=6)
    lamp = V3((xd - 0.02, sgn * (bw / 2 + 0.08), zf + 0.5))                                            # side lamps on the dash
    hl = V3((xrad + 0.02, sgn * 0.42, zc + 0.5))                                                       # head lamps by the radiator
    if ww:   # 15 Dec (b3): lathe-turned brass lamps (a jittered bar read as a wooden log), each on its own bracket
      if MC['LAMPS']: mir_, gl_ = mc_lamp_mats()
      side_lamp(lamp, sgn, brass, gl_ if MC['LAMPS'] else lens_, ruby, black); sbar(V3((xd - 0.02, sgn * (bw / 2 - 0.07), zf + 0.45)), V3((xd - 0.02, sgn * (bw / 2 + 0.035), zf + 0.45)), 0.008, black, sides=6)
      (mc_head_lamp(hl, brass, gl_, mir_, black) if MC['LAMPS'] else head_lamp(hl, brass, lens_, black))
      for s_ in (-1, 1): sbar(hl + V3((0, s_ * 0.1, 0.012)), hl + V3((0, s_ * 0.1, -0.128)), 0.007, black, sides=6)   # U-fork round the trunnions
      sbar(hl + V3((0, -0.107, -0.12)), hl + V3((0, 0.107, -0.12)), 0.008, black, sides=6); sbar(hl + V3((0, 0, -0.12)), V3((xrad - 0.03, sgn * 0.3, zc + 0.3)), 0.012, black, sides=6)
    else:
      bar(lamp + V3((0, 0, -0.12)), lamp + V3((0, 0, 0.12)), 0.06, black, sides=14); bar(lamp + V3((0.05, 0, 0)), lamp + V3((0.08, 0, 0)), 0.045, brass, sides=14)
      bar(hl + V3((-0.12, 0, 0)), hl + V3((0.06, 0, 0)), 0.08, brass, sides=18); bar(hl + V3((-0.05, 0, -0.08)), V3((xrad - 0.03, sgn * 0.3, zc + 0.3)), 0.012, black, sides=6)
  # working features (owner 11 Dec: every thing comes with what belongs to it, each used its own way)
  hp = V3((xs + 0.05, -(bw / 2 + 0.07), zf + 0.5))                                                   # bulb horn on the body side by the driver's hand
  tube([hp, hp + V3((0.2, 0, 0.02)), hp + V3((0.34, -0.03, 0.08)), hp + V3((0.4, -0.05, 0.13))], 0.012 if F.get('wire_wheels') else 0.03, brass, taper=-1.6, seg=12, wide=1.0, tall=1.0)
  tube([hp + V3((-0.05, 0, 0)), hp + V3((-0.12, 0, 0)), hp + V3((-0.17, 0, 0.0))], 0.045, rubber, taper=-0.3, seg=12, wide=1.0, tall=1.0)
  feat('horn', 'sound', hp + V3((-0.12, 0, 0)), cue='bulb_horn', reach_from='drive')
  for sgn in (-1, 1):
    hl = V3((xrad + 0.02, sgn * 0.42, zc + 0.5))
    if not ww: panel(hl + V3((0.062, 0, 0)), (0.012, 0.13, 0.13), steel, bevel=0.45)   # lens (the turned lamps carry their own)
    feat('head_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', hl + V3((0.078 if ww else 0.07, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.86, 0.62], lumens=500, source='acetylene')
    feat('side_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', V3((xd - 0.02 + 0.08, sgn * (bw / 2 + 0.08), zf + 0.5)) if ww else V3((xd + 0.065, sgn * (bw / 2 + 0.08), zf + 0.5)), dir=V3((1, 0, 0)), colour=[1.0, 0.8, 0.55], lumens=60, source='oil')
  feat('starting_crank', 'control', V3((xrad + 0.16, 0, zc - 0.08)), does='turns the engine over to start it')
  feat('steering_wheel', 'control', sc1, reach_from='drive', does='steers the front wheels')
  for xo, nm_, ds in ((0.05, 'hand_brake', 'locks the rear wheels'), (-0.18, 'gear_lever', 'two speeds and reverse')):
    a_ = V3((xs + xo, -(bw / 2 + 0.06), zf + 0.02)); b_ = a_ + V3((0.08, 0, 0.62)); bar(a_, b_, 0.016, black, sides=8); bar(b_, b_ + V3((0, 0, 0.06)), 0.024, wood, sides=10)
    feat(nm_, 'control', b_ + V3((0, 0, 0.04)), reach_from='drive', does=ds, tags=['brake'] if 'brake' in nm_ else [])
  xm_ = (xr + xf) / 2; zrb = zc - 0.08 + 0.013
  bt = V3((xm_ + 0.15, tr / 2 + 0.02, zrb + 0.297)); open_vessel(bt, (0.22, 0.15, 0.3), wood, wall=0.012)     # luggage basket on the running board
  feat('luggage_basket', 'holder', bt, r=0.14, depth=0.28, does='carries bags, a hamper, tools')
  cp = V3((xs - 0.12, bw / 2 - 0.08, zf + 0.5)); open_vessel(cp, (0.045, 0.045, 0.12), brass, wall=0.004, round_=True)   # cup / flask holder inside the body side by the passenger
  feat('cup_holder', 'holder', cp, r=0.04, depth=0.11, reach_from='sit', does='holds a flask or cup')
  gp = V3((xs + 0.15, 0.3, zf + 0.1)); panel(gp, (0.32, 0.3, 0.16), _mat('gram_case', (0.5, 0.33, 0.2), 'brown_leather', 3.0), bevel=0.15)   # portable wind-up gramophone at the passenger's feet
  bar(gp + V3((0.0, 0.15, 0.02)), gp + V3((0.0, 0.24, 0.02)), 0.008, steel, sides=6); bar(gp + V3((0.0, 0.24, 0.02)), gp + V3((0.0, 0.24, 0.1)), 0.012, wood, sides=8)   # winding crank
  feat('gramophone', 'sound', gp + V3((0, 0, 0.08)), cue='gramophone', reach_from='sit', tags=['music'], does='lid opens, wind the crank, a record plays (the era before car radios)')
  tb = V3((xm_ + 0.1, -(tr / 2 + 0.02), zrb + 0.13)); panel(tb, (0.5, 0.2, 0.24), black, bevel=0.1); panel(tb + V3((0, 0, 0.13)), (0.52, 0.22, 0.02), black, bevel=0.2)
  feat('toolbox', 'openable', tb + V3((0, 0, 0.14)), hinge=[1, 0, 0], does='tools and a tyre pump inside')
  feat('bonnet', 'openable', V3((xd + Lb / 2, 0, zt)), hinge=[1, 0, 0], node='bonnet_left', does='each top half lifts 85 deg on the centre hinge to the engine')
  feat('fuel_cap', 'openable', V3((xrad, 0, zt + 0.09)), hinge=[0, 1, 0], does='radiator water filler')
  if F.get('hood'):   # 16 Dec: folding hood up + windscreen (the eye-checked refs' tourers/runabouts nearly all stand hood up)
    canv = _mat('hood_canvas', None, 'rough_linen', 1.0, target=tuple(F.get('hood_col', (0.03, 0.03, 0.03))), contrast=0.5, rough=0.8)
    zh = F.get('hood_top', 2.0); Wh = bw + 0.06; xh0 = xb0 - 0.14; xh1 = xd - 0.02
    prof = [(xh0, zf + hs + 0.04), (xb0 + 0.02, zh - 0.12), (xb0 + 0.25, zh - 0.02), (xb0 + 0.6, zh), (xh1, zh - 0.015)]
    bows = [xb0 + 0.25, xb0 + 0.75, xh1 - 0.02]
    def hz(x):
      for (xa_, za_), (xb_, zb_) in zip(prof, prof[1:]):
        if xa_ <= x <= xb_: t_ = (x - xa_) / (xb_ - xa_); t_ = t_ * t_ * (3 - 2 * t_); return za_ + (zb_ - za_) * t_
      return prof[-1][1]
    bm = bmesh.new(); rows = []; NX, NY = (52, 24) if MC['HOOD'] else (40, 24)
    for i in range(NX + 1):
      x = xh0 + (xh1 - xh0) * i / NX; z0 = hz(x)
      sag = 0.0 if x < bows[0] else (0.022 if MC['HOOD'] else 0.014) * min(abs(x - b_) for b_ in bows) / 0.25   # cloth sags between the bows
      row = []
      for j in range(NY + 1):
        v = -1 + 2 * j / NY; dz = 0.09 * abs(v) ** 7 + sag * (1 - abs(v) ** 4)
        if MC['HOOD']: dz += 0.004 * math.sin(x * 2 * math.pi / 0.13 + 1.7 * v) * max(0.0, abs(v) - 0.5) / 0.5   # b3 form: slack gathered where the cloth turns down over the sides
        row.append(bm.verts.new(V3((x, v * Wh / 2, z0 - dz))))
      rows.append(row)
    for i in range(NX):
      for j in range(NY): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    hedge_ = [[r_[0].co.copy() for r_ in rows], [r_[NY].co.copy() for r_ in rows], [v_.co.copy() for v_ in rows[0]]]
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f_ in bm.faces:
      if f_.normal.z < -0.3 and f_.calc_center_median().x > xb0 + 0.1: f_.normal_flip()
    me = bpy.data.meshes.new('hood'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('hood', me); bpy.context.scene.collection.objects.link(o)
    sm_ = o.modifiers.new('s', 'SOLIDIFY'); sm_.thickness = 0.006; sm_.offset = 1.0
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s'); log_uv(o); finish(o, canv)
    if MC['HOOD']:   # b3 form: stitched seams, bound edges, a celluloid rear window (one plain black sheet read as a render)
      mc_canvas_seams('hood_canvas', (-0.44, -0.2, 0.2, 0.44), xh0, xh1, dist=1.0 if MC['PULL'] else 0.003)
      if MC['PULL']: mc_hood_pull('hood_canvas', bows, Wh / 2)   # b3 pass 2: tension wrinkles at the bows and the tacked edges
      bind_ = _mat('hood_binding', None, 'brown_leather', 4.0, target=(0.025, 0.024, 0.022), contrast=0.4, rough=0.5)
      for e_ in hedge_[:2]: stube([p_ + V3((0, 0, 0.002)) for p_ in e_], 0.006, bind_, seg=5, sub=1)
      stube([p_ + V3((-0.003, 0, 0)) for p_ in hedge_[2]], 0.006, bind_, seg=5, sub=1)
      xa_, xb_ = xh0, xb0 + 0.02; xw_ = xa_ + 0.55 * (xb_ - xa_); dx_ = 0.004; dzh = (hz(xw_ + dx_) - hz(xw_ - dx_)) / (2 * dx_)
      tw_ = V3((1, 0, dzh)).normalized(); nw_ = V3((-tw_.z, 0, tw_.x)); cw_ = V3((xw_, 0, hz(xw_))) + nw_ * 0.009
      gw_ = clear_glass('celluloid', (0.32, 0.3, 0.24), 0.12); bmw = bmesh.new(); vw_ = [bmw.verts.new(cw_ + V3((0, math.cos(2 * math.pi * k / 32) * 0.17, 0)) + tw_ * (math.sin(2 * math.pi * k / 32) * 0.06)) for k in range(32)]
      bmw.faces.new(vw_); mew = bpy.data.meshes.new('rear_window'); bmw.to_mesh(mew); bmw.free(); ow = bpy.data.objects.new('rear_window', mew); bpy.context.collection.objects.link(ow)
      md_ = ow.modifiers.new('s', 'SOLIDIFY'); md_.thickness = 0.003; bpy.context.view_layer.objects.active = ow; bpy.ops.object.modifier_apply(modifier='s'); log_uv(ow); finish(ow, gw_)
      loop_tube([cw_ + V3((0, math.cos(2 * math.pi * k / 32) * 0.176, 0)) + tw_ * (math.sin(2 * math.pi * k / 32) * 0.066) for k in range(32)], 0.007, bind_, seg=6)
    for sgn in (-1, 1):   # hood irons: each bow down to a pivot on the body side, rear curtain bow, brass pivot boss
      pv = V3((xb0 + 0.3, sgn * (bw / 2 + 0.03), zf + hs - 0.06))
      for b_ in bows[:2]: sbar(V3((b_, sgn * (Wh / 2 - 0.01), hz(b_) - 0.1)), pv, 0.011, black, sides=8)
      sbar(V3((xh0 + 0.03, sgn * (Wh / 2 - 0.02), zf + hs + 0.06)), pv, 0.011, black, sides=8)
      sbar(pv + V3((0, -sgn * 0.02, 0)), pv + V3((0, sgn * 0.02, 0)), 0.022, brass, sides=14)
      sbar(V3((xh1 - 0.02, sgn * (Wh / 2 - 0.03), zh - 0.03)), V3((xd + 0.01, sgn * (bw / 2 - 0.08), zh - 0.05)), 0.008, black, sides=6)   # front bow clamp to the screen
    for b_ in bows:   # bows under the cloth across the car
      tube([V3((b_, v_ * (Wh / 2 - 0.012), hz(b_) - 0.012 - 0.09 * abs(v_) ** 7)) for v_ in [k_ / 6 - 1 for k_ in range(13)]], 0.009, wood, taper=0.0, seg=6)
    # windscreen: brass frame on the dash top, two panes (the top pane folds), clear glass
    wg = clear_glass('wind_glass', tuple(F.get('glass_tint', (0.2, 0.23, 0.22)))); yw = bw / 2 - 0.08; z0w = zf + 0.6; z1w = zh - 0.05; zm = (z0w + z1w) / 2   # dark tint: a pale one rendered as green board in the field shot
    rU_, rR_ = (0.02, 0.016) if MC['BRASS'] else (0.014, 0.011)   # b3 form: a cast frame with weight (thin rods read as wire)
    for sgn in (-1, 1): sbar(V3((xd + 0.01, sgn * yw, z0w - 0.02)), V3((xd + 0.01, sgn * yw, z1w + 0.015)), rU_, brass, sides=14 if MC['BRASS'] else 10)
    for zz in (z0w, zm, z1w): sbar(V3((xd + 0.01, -yw, zz)), V3((xd + 0.01, yw, zz)), rR_ if zz != z0w else 0.011, brass, sides=12 if MC['BRASS'] else 8)   # the bottom rail stays slim: the bonnet halves lift 3 mm behind it
    if MC['BRASS']:
      for sgn in (-1, 1):
        for zz in (z0w, zm, z1w): turned(V3((xd + 0.01, sgn * (yw - 0.022), zz)), (0, sgn, 0), [(0.0, 0.0), (0.021, 0.0), (0.024, 0.006), (0.024, 0.03), (0.021, 0.036), (0.0, 0.036)], brass, seg=14, cap0=False, cap1=False)   # cast corner and hinge knuckles
        turned(V3((xd + 0.01, sgn * yw, z1w + 0.015)), (0, 0, 1), [(0.02, 0.0), (0.024, 0.006), (0.02, 0.014), (0.012, 0.022), (0.0, 0.026)], brass, seg=12, cap0=True, cap1=False)   # finials
    for za_, zb_ in ((z0w, zm), (zm, z1w)): panel(V3((xd + 0.01, 0, (za_ + zb_) / 2)), (0.006, 2 * yw - 0.02, zb_ - za_ - 0.018), wg, bevel=0.3)
    feat('hood', 'openable', V3((xb0 + 0.5, 0, zh)), hinge=[0, 1, 0], does='folds back on its irons onto the rear of the tub')
  if MC['TYRE']: mc_tyre_dust('tyre_tread')   # b3 pass 2: road dust on the lower tyres
  if MC['INTERIOR']: mc_dash(xd, zf, brass, wood, black, clear_glass('gauge_glass', (0.9, 0.9, 0.88), 0.02)); mc_pedals(xd, xs, zf, black, rubber, boardm)   # b3 form: a working dash, pedals, mat
  if MC['UNDER']: mc_under(xr, xf, xd, xrad, R, zc, zt, cw, black, steel, brass)   # b3 form: engine under the bonnet, drive line, exhaust, shackles
  USE.append(('drive', xb0 + 0.4, -0.25, zf + 0.36)); USE.append(('sit', xb0 + 0.4, 0.25, zf + 0.36))
  USE.append(('door', (xs + xd) / 2, -bw / 2, zf + 0.2)); USE.append(('crank', xrad + 0.1, 0, zc + 0.12)); USE.append(('bonnet', xd + Lb / 2, 0.3, zt))


def airfoil(chord, t, n=14):
  """closed cambered section (x back from the leading edge, z up), upper surface then lower, Clark-Y-like flat bottom"""
  up, lo_ = [], []
  for i in range(n + 1):
    u = (1 - math.cos(math.pi * i / n)) / 2; th = 5 * t * (0.2969 * math.sqrt(u) - 0.126 * u - 0.3516 * u * u + 0.2843 * u ** 3 - 0.1036 * u ** 4)
    cam = 0.035 * (1 - (2 * u - 0.8) ** 2) if u < 0.9 else 0.0
    up.append((u * chord, (cam + th) * chord)); lo_.append((u * chord, max(cam - th, -0.004) * chord))
  return up + lo_[::-1][1:-1]


def wing_panel(y0, y1, chord, t, x_le, z, mat, dihedral=0.0, twist=0.0, tipround=0.25):
  """a fabric wing lofted along y between stations, ends capped; tips rounded in plan"""
  st = 16; bm = bmesh.new(); rows = []
  for k in range(st + 1):
    f = k / st; y = y0 + (y1 - y0) * f; ff = max(0.0, (f - (1 - tipround)) / tipround) if tipround > 0 else 0.0
    c = chord * math.sqrt(max(0.05, 1 - ff * ff)) if tipround > 0 else chord
    dz = abs(y) * math.tan(dihedral)
    rows.append([bm.verts.new(V3((x_le - (chord - c) * 0.3 - px, y, z + dz + pz * c / chord))) for px, pz in airfoil(c, t)])
  m = len(rows[0])
  for k in range(st):
    for i in range(m): bm.faces.new((rows[k][i], rows[k][(i + 1) % m], rows[k + 1][(i + 1) % m], rows[k + 1][i]))
  bm.faces.new(rows[0]); bm.faces.new(rows[-1][::-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('wing'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('wing', me); bpy.context.scene.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def glider():
  """era V primary glider (original design): a high fabric wing on struts over an open wooden keel girder, the pilot's
  bare seat on the keel with a stick, a long skid, an open girder boom to the tail (stabiliser, rudder), wire bracing.
  Parked as found on a field: resting on its skid with one wingtip down"""
  span = F.get('span_m', 10.0); ch = F.get('chord_m', 1.6); Lg = L_; zw = F.get('wing_z', 1.75)
  fab = _mat('doped_fabric', None, 'rough_linen', 1.0, target=tuple(F.get('fabric', (0.52, 0.44, 0.32))), contrast=0.6)
  pine = 'pine' if 'pine' in M else F.get('wood', 'oak'); steel = _mat('steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.38, 0.35), contrast=0.3)
  leather = _mat('seat_leather', (0.85, 0.6, 0.42), 'brown_leather', 3.0)
  xle = Lg * 0.28                                     # wing leading edge (x forward)
  for sgn in (-1, 1): wing_panel(sgn * 0.015, sgn * span / 2, ch, 0.12, xle, zw, fab, dihedral=math.radians(1.5))   # roots apart: shared root caps make the wing an open shell (no volume)
  for k in range(-6, 7):   # rib tapes over the fabric: the rib stations show through the dope
    y = k * span / 14; zr = zw + abs(y) * math.tan(math.radians(1.5))
    if abs(y) > span / 2 - 0.5: continue
    tube([V3((xle - px, y, zr + pz + 0.006)) for px, pz in airfoil(ch, 0.12, 10)[:11]], 0.007, 'oak', taper=0.0, seg=5, wide=2.6, tall=0.5)   # varnished rib cap strips (vehicles29: plain fabric wing read as grey board)
  for sgn in (-1, 1):   # varnished leading and trailing edge spars along the span
    for fx, rr in ((0.01, 0.035), (0.97, 0.012)):
      tube([V3((xle - ch * fx, sgn * (0.02 + q_ * (span / 2 - 0.6) / 6), zw + (0.02 + q_ * (span / 2 - 0.6) / 6) * math.tan(math.radians(1.5)) + (0.02 if fx < 0.5 else 0.0))) for q_ in range(7)], rr, 'oak', taper=0.0, seg=8)
  # keel girder: skid along the ground, a post up to the wing, boom back to the tail
  xs0, xs1 = Lg * 0.42, -Lg * 0.18
  tube([V3((xs0 + 0.25, 0, 0.32)), V3((xs0, 0, 0.1)), V3((xs0 - 0.5, 0, 0.045)), V3(((xs0 + xs1) / 2, 0, 0.04)), V3((xs1, 0, 0.06))], 0.045, 'oak' if 'oak' in M else pine, taper=0.0, seg=8, wide=1.4, tall=0.9)   # ash skid
  pst = V3((xle - ch * 0.3, 0, zw - 0.02))
  for a_, b_ in ((V3((xs0 - 0.1, 0, 0.12)), pst), (V3((xs1 + 0.2, 0, 0.12)), pst + V3((-0.5, 0, 0))), (V3((xs0 - 0.1, 0, 0.12)), V3((xs1 + 0.2, 0, 0.12)))):
    bar(a_, b_, 0.03, pine, sides=8)
  xt = -Lg / 2 + 0.25                                 # tail post
  for zb, za in ((zw - 0.02, 0.45), (0.12, 0.45)):    # two-member boom (girder) to the tail
    bar(V3((pst.x - 0.5 if zb > 1 else xs1 + 0.2, 0, zb)), V3((xt, 0, za + (0.15 if zb > 1 else 0))), 0.026, pine, sides=8)
  for f in (0.25, 0.5, 0.75):   # girder verticals
    p0 = V3((xs1 + 0.2 + (xt - xs1 - 0.2) * f, 0, 0.12 + (0.45 - 0.12) * f)); p1 = V3(((pst.x - 0.5) + (xt - pst.x + 0.5) * f, 0, (zw - 0.02) + (0.6 - zw + 0.02) * f))
    bar(p0, p1, 0.018, pine, sides=6)
  # tail: flat stabiliser and rudder, fabric on a wooden frame
  for sgn in (-1, 1): wing_panel(sgn * 0.03, sgn * 1.4, 0.75, 0.05, xt + 0.6, 0.55, fab, tipround=0.4)
  o = wing_panel(0.04, 1.0, 0.7, 0.05, xt + 0.55, 0.0, fab, tipround=0.5)
  o.data.transform(Matrix.Translation(V3((0, 0, 0.6))) @ Matrix.Rotation(math.pi / 2, 4, 'X')); o.data.update()   # fin + rudder stand up
  # seat, stick, struts and wires
  seat = V3((xle - ch * 0.15, 0, 0.42)); panel(seat, (0.36, 0.32, 0.03), pine, bevel=0.2); panel(seat + V3((-0.17, 0, 0.18)), (0.03, 0.3, 0.34), leather, bevel=0.3)
  bar(seat + V3((0.32, 0, -0.25)), seat + V3((0.3, 0, 0.45)), 0.013, steel, sides=6)          # control stick
  bar(seat + V3((0.7, -0.2, -0.3)), seat + V3((0.7, 0.2, -0.3)), 0.02, pine, sides=6)         # rudder bar
  for sgn in (-1, 1):
    for xo in (0.15, 0.75):   # V struts from the keel to mid-span spars
      bar(V3((xle - xo * ch * 0.6 - 0.1, 0, 0.3)), V3((xle - xo * ch, sgn * span * 0.22, zw + span * 0.22 * math.tan(math.radians(1.5)) - 0.05)), 0.022, pine, sides=8)
    for yf in (0.12, 0.3, 0.4):   # bracing wires to the wing, above and below
      bar(V3((xle - ch * 0.4, 0, 0.15)), V3((xle - ch * 0.4, sgn * span * yf, zw)), 0.0025, steel, sides=4)
      bar(pst + V3((0, 0, 0.35)), V3((xle - ch * 0.4, sgn * span * yf, zw + 0.06)), 0.0025, steel, sides=4)
  bar(pst, pst + V3((0, 0, 0.38)), 0.02, pine, sides=6)                                         # king post
  for xx in (xt + 0.3, xt + 0.6): bar(V3((xx, 0, 0.6 + 0.35)), V3((xx, -1.2, 0.56)), 0.0025, steel, sides=4); bar(V3((xx, 0, 0.95)), V3((xx, 1.2, 0.56)), 0.0025, steel, sides=4)
  bar(seat + V3((-0.05, -0.14, 0.2)), seat + V3((0.15, 0.14, 0.03)), 0.012, leather, sides=6)   # lap strap
  feat('lap_strap', 'control', seat + V3((0.05, 0, 0.12)), reach_from='sit', tags=['seat_belt'], does='buckles the pilot to the seat')
  feat('control_stick', 'control', seat + V3((0.3, 0, 0.45)), reach_from='sit', tags=['stick'], does='elevator and ailerons by cable')
  feat('rudder_bar', 'control', seat + V3((0.7, 0.0, -0.3)), reach_from='sit', does='rudder by cable, feet on the bar')
  feat('launch_hook', 'control', V3((xs0 + 0.25, 0, 0.32)), does='bungee rope hooks on for the launch')
  USE.append(('sit', seat.x, 0, seat.z + 0.05)); USE.append(('lift_tip', xle - ch / 2, -span / 2, zw)); USE.append(('launch_hook', xs0 + 0.25, 0, 0.32))
  # parked: rolled onto one wingtip (a glider on the ground rests on its skid and a tip)
  zt_ = zw + span / 2 * math.tan(math.radians(1.5)); roll = math.atan2(zt_ - 0.01, span / 2) * F.get('roll_frac', 1.0)
  Rr = Matrix.Rotation(roll, 4, 'X')
  for o in parts: o.matrix_world = Rr @ o.matrix_world
  feat_xf(Rr)
  bpy.context.view_layer.update()
  zmin = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
  for o in parts: o.matrix_world = Matrix.Translation(V3((0, 0, -zmin))) @ o.matrix_world
  feat_xf(Matrix.Translation(V3((0, 0, -zmin))))


def biplane():
  """era VI two-seat biplane (original design): fabric-covered box fuselage tapering to the tail, staggered upper and
  lower wings with interplane struts and flying wires, an inline engine under a sheet-metal cowling, a two-blade
  laminated wooden propeller, V-strut undercarriage with spoked wheels, a tailskid, two open cockpits.
  Parked tail-down on its wheels and skid."""
  span = F.get('span_m', 10.0); ch = F.get('chord_m', 1.6); gap = F.get('gap_m', 1.6); Lf = L_
  fab = _mat('doped_fabric', None, 'rough_linen', 1.0, target=tuple(F.get('fabric', (0.4, 0.36, 0.26))), contrast=0.6)
  body = _mat('fuselage_fabric', None, 'rough_linen', 1.0, target=tuple(F.get('body', (0.14, 0.16, 0.1))), contrast=0.6)
  steel = _mat('steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.38, 0.35), contrast=0.3)
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03)); leather = _mat('seat_leather', (0.85, 0.6, 0.42), 'brown_leather', 3.0)
  R = F.get('wheel_r', 0.36); xg = Lf * 0.32; zf = R + 0.55         # undercarriage axle x, fuselage bottom at the wings
  xn = Lf / 2; xt = -Lf / 2                                          # nose / tail
  # fuselage: rounded box lofted from the cowling to the tail post
  st = 18; bm = bmesh.new(); rows = []
  for i in range(st + 1):
    u = i / st; x = xn - 0.6 - u * (Lf - 0.6)
    w2 = 0.45 * (1 - 0.88 * max(0.0, (u - 0.25) / 0.75) ** 1.1); hb = 1.0 * (1 - 0.7 * max(0.0, (u - 0.25) / 0.75)); zb = zf + 0.15 * max(0.0, (u - 0.3) / 0.7) ** 1.3   # near-straight lower longerons: the tail sits low and the parked pitch comes from the wheels + short skid (12 Dec: a 1.2 m pole skid held it level)
    ring_ = []
    for k in range(16):
      a = 2 * math.pi * k / 16; cy, cz = math.cos(a), math.sin(a)
      sq = lambda c_: math.copysign(abs(c_) ** 0.45, c_)   # super-ellipse: flat sides, rounded corners (stringers under fabric)
      ring_.append(bm.verts.new(V3((x, w2 * sq(cy), zb + hb / 2 + hb / 2 * sq(cz)))))
    rows.append(ring_)
  for i in range(st):
    for k in range(16): bm.faces.new((rows[i][k], rows[i][(k + 1) % 16], rows[i + 1][(k + 1) % 16], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('fuselage'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('fuselage', me); bpy.context.collection.objects.link(o); log_uv(o); finish(o, body); fus_ = o
  # engine cowling and propeller
  tube([V3((xn - 0.62, 0, zf + 0.5)), V3((xn - 0.2, 0, zf + 0.52)), V3((xn, 0, zf + 0.52))], 0.48, steel, taper=0.25, seg=20, wide=1.0, tall=1.05)
  for k in range(3): bar(V3((xn - 0.5 + k * 0.12, -0.3, zf + 1.02)), V3((xn - 0.5 + k * 0.12, 0.3, zf + 1.02)), 0.012, black, sides=6)   # cowl louvres
  bar(V3((xn - 0.5, 0.3, zf + 0.85)), V3((xn - 1.6, 0.42, zf + 0.85)), 0.05, black, sides=10)        # exhaust stack
  hub = V3((xn + 0.08, 0, zf + 0.52)); bar(hub, hub + V3((0.12, 0, 0)), 0.09, w_ := F.get('wood', 'oak'), sides=12)
  for sgn in (-1, 1):   # two-blade prop: tapered, twisted
    tube([hub + V3((0.06, 0, 0)), hub + V3((0.06, 0, sgn * 0.6)), hub + V3((0.06, 0, sgn * 1.25))], 0.07, w_, taper=0.55, seg=8, wide=1.6, tall=0.35)
  # wings: staggered upper over the fuselage on cabane struts, lower through the fuselage bottom
  xl = xn - 1.25; stag = F.get('stagger_m', 0.35); zl = zf + 0.08; zu = zl + gap
  for sgn in (-1, 1):
    wing_panel(sgn * 0.47, sgn * span / 2 * 0.92, ch, 0.1, xl, zl, fab, dihedral=math.radians(2.5), tipround=0.12)
    wing_panel(sgn * 0.02, sgn * span / 2, ch, 0.1, xl + stag, zu, fab, dihedral=math.radians(1.5), tipround=0.12)
    for yy in (span * 0.17, span * 0.38):   # interplane struts (two bays) and cabanes
      for xo in (0.25, 1.2):
        zlo = zl + yy * math.tan(math.radians(2.5)) + 0.08; zhi = zu + yy * math.tan(math.radians(1.5)) - 0.0
        bar(V3((xl - xo, sgn * yy, zlo)), V3((xl + stag - xo, sgn * yy, zhi)), 0.022, 'pine', sides=8)
      bar(V3((xl - 0.25, sgn * yy, zl + 0.1)), V3((xl + stag - 1.2, sgn * yy, zu)), 0.003, steel, sides=4)   # flying / landing wires
      bar(V3((xl - 1.2, sgn * yy, zl + 0.1)), V3((xl + stag - 0.25, sgn * yy, zu)), 0.003, steel, sides=4)
    for xo in (0.3, 1.1): bar(V3((xl - xo, sgn * 0.4, zf + 1.0)), V3((xl + stag - xo, sgn * 0.3, zu - 0.02)), 0.02, steel, sides=6)   # cabane
  # tail: stabiliser, fin and rudder
  zt = zf + 0.15 + 0.3
  for sgn in (-1, 1): wing_panel(sgn * 0.05, sgn * 1.6, 0.9, 0.06, xt + 1.0, zt + 0.05, fab, tipround=0.35)
  o = wing_panel(0.05, 1.15, 0.95, 0.06, xt + 1.05, 0.0, fab, tipround=0.45); o.data.transform(Matrix.Translation(V3((0, 0, zt + 0.25))) @ Matrix.Rotation(math.pi / 2, 4, 'X')); o.data.update()
  zsk_ = zf + 0.15 - 0.28; bar(V3((xt + 0.45, 0, zt - 0.12)), V3((xt + 0.2, 0, zsk_)), 0.025, 'oak' if 'oak' in M else 'pine', sides=8)   # tailskid (ground set by the parked pitch)
  # undercarriage: V struts, axle, spoked wheels
  for sgn in (-1, 1):
    wc = V3((xg, sgn * 0.85, R)); n0_ = len(parts); spoked_wheel(wc, R, steel, rubber, steel, n=24); mover('wheel_%s' % ('left' if sgn > 0 else 'right'), n0_, suspended=False)
    for dx in (0.45, -0.25): bar(wc + V3((0, -sgn * 0.08, 0)), V3((xg + dx, sgn * 0.35, zf + 0.05)), 0.024, 'pine', sides=8)
  bar(V3((xg, -0.95, R)), V3((xg, 0.95, R)), 0.025, steel, sides=8)
  # cockpits: dark openings with leather coamings, two seats in tandem
  # (seat fit tests 12 Dec: the openings were black lids on a closed fuselage, the two crew sat sealed inside it, no seats)
  for xc in (xl - 0.9, xl - 2.1):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(xc, 0, zf + 1.1)); cw_ = bpy.context.object; cw_.scale = (0.66, 0.56, 1.1); bpy.ops.object.transform_apply(scale=True); _cut(fus_, cw_)   # the well, its floor 55 cm up
    panel(V3((xc, 0, zf + 0.56)), (0.64, 0.54, 0.02), black, bevel=0.3)                                            # dark floorboards
    panel(V3((xc - 0.08, 0, zf + 0.62)), (0.36, 0.44, 0.1), leather, bevel=0.4); panel(V3((xc - 0.28, 0, zf + 0.85)), (0.06, 0.44, 0.4), leather, pitch=-0.15, bevel=0.4)   # seat and back
    tube([V3((xc + 0.38, -0.32, zf + 1.02)), V3((xc + 0.38, 0.32, zf + 1.02))], 0.035, leather, taper=0.0, seg=6)
    panel(V3((xc + 0.45, 0, zf + 1.12)), (0.04, 0.4, 0.2), black, bevel=0.1)    # small windscreen frame
  feat('control_stick', 'control', V3((xl - 1.75, 0, zf + 0.9)), reach_from='pilot', tags=['stick'], does='elevator and wing warping by cable')
  panel(V3((xl - 2.0, -0.3, zf + 0.92)), (0.16, 0.04, 0.08), black, bevel=0.2)                      # throttle quadrant on the cockpit wall
  bar(V3((xl - 2.0, -0.28, zf + 0.92)), V3((xl - 1.96, -0.27, zf + 1.04)), 0.008, steel, sides=6)       # its lever
  feat('throttle', 'control', V3((xl - 1.97, -0.275, zf + 1.0)), reach_from='pilot', does='engine speed')
  for nm_, xc in (('pilot_belt', xl - 2.1), ('passenger_belt', xl - 0.9)):
    bar(V3((xc - 0.25, -0.2, zf + 0.65)), V3((xc - 0.05, 0.2, zf + 0.5)), 0.012, leather, sides=6)
    feat(nm_, 'control', V3((xc - 0.15, 0, zf + 0.58)), reach_from='pilot' if 'pilot' in nm_ else 'passenger', tags=['seat_belt'], does='lap belt')
  feat('fuel_filler', 'openable', V3((xn - 0.9, 0, zf + 1.04)), hinge=[0, 1, 0], does='petrol tank behind the engine')
  feat('propeller', 'control', V3((xn + 0.14, 0, zf + 1.1)), does='swung by hand to start the engine')
  USE.append(('pilot', xl - 2.1, 0, zf + 0.7)); USE.append(('passenger', xl - 0.9, 0, zf + 0.7)); USE.append(('swing_prop', xn + 0.2, 0, zf + 0.5))
  # parked: pitched tail-down about the wheels until the skid touches
  bpy.context.view_layer.update()
  def zmin_(sel): return min((o.matrix_world @ v.co).z for o in sel for v in o.data.vertices)
  # pitch about the wheel contact line until the skid's lowest point meets the ground (12 Dec: the old closed-form angle
  # left the skid 3.5 cm up, so it sat on its wheels alone and world_rules stable failed: tail would drop)
  piv = V3((xg, 0, 0)); xs_ = xt + 0.2
  skid = [o for o in parts if o.type == 'MESH' and len(o.data.vertices) and max((o.matrix_world @ v.co).x for v in o.data.vertices) < xs_ + 0.6 and min((o.matrix_world @ v.co).z for v in o.data.vertices) < zsk_ + 0.08]
  SV = [o.matrix_world @ v.co for o in skid for v in o.data.vertices]; th = 0.0
  for k_ in range(1, 400):
    t_ = math.radians(0.02 * k_); Rk = Matrix.Translation(piv) @ Matrix.Rotation(-t_, 4, 'Y') @ Matrix.Translation(-piv)
    if min((Rk @ v).z for v in SV) <= 0.0: th = t_; break
  print('BIPLANE_PARK pitch deg', round(math.degrees(th), 2), 'skid parts', len(skid))
  Rp = Matrix.Translation(piv) @ Matrix.Rotation(-th, 4, 'Y') @ Matrix.Translation(-piv)
  for o in parts: o.matrix_world = Rp @ o.matrix_world
  feat_xf(Rp)
  bpy.context.view_layer.update(); zm = zmin_(parts)
  for o in parts: o.matrix_world = Matrix.Translation(V3((0, 0, -zm))) @ o.matrix_world
  feat_xf(Matrix.Translation(V3((0, 0, -zm))))


def _loft(sections, mat, name='loft'):
  """closed loft through rings of points (each ring the same count), capped at both ends"""
  bm = bmesh.new(); rows = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in sections]; m_ = len(rows[0])
  for i in range(len(rows) - 1):
    for k in range(m_): bm.faces.new((rows[i][k], rows[i][(k + 1) % m_], rows[i + 1][(k + 1) % m_], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def _cut(o, cutter, op='DIFFERENCE', self_=False, wall_mat=None):
  """boolean difference (exact): wheel arches, the cabin opening; self_: the hollowed body's inner skin folds on
  itself at tight corners, so opening panels are cut with self-intersection handling"""
  # 13 Dec (works/asset threads, common/cut_uv.py): the cut walls take the CUTTER's UVs by layer name; a primitive
  # cutter's own layer collapsed every arch/door wall to a texel (glb_audit uvcollapse: speedboat 21 %, hatchback 6 %).
  # Box-project metre UVs onto the cutter under every layer name the part has before the boolean.
  if 'box_uv' not in globals(): exec(open(os.path.join(os.path.dirname(VEH), '..', 'common', 'cut_uv.py')).read(), globals())
  _nm = [u.name for u in o.data.uv_layers]
  if _nm:
    for u in list(cutter.data.uv_layers):
      if u.name not in _nm: cutter.data.uv_layers.remove(u)
    box_uv(cutter, _nm, float(F.get('cut_uv_m', 0.5)))
  md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = op; md.object = cutter; md.solver = 'EXACT'
  if wall_mat is not None:   # the cut's own walls take this material (a dark shut gap, round 3): the cutter's faces carry it over
    cutter.data.materials.clear(); cutter.data.materials.append(M[wall_mat] if isinstance(wall_mat, str) else wall_mat); md.material_mode = 'TRANSFER'
  if self_: md.use_self = True; md.use_hole_tolerant = True
  bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cutter, do_unlink=True)


def hatchback():
  """era VII five-door compact car (original design): rounded steel body with wheel arches, glass greenhouse on pillars,
  alloy wheels, an interior with seats, belts, steering wheel, dash with radio, centre console with cup holders,
  mirrors, wipers, lamps. Glossy clear-coated paint (spec_level/rough_min in the spec)."""
  R = F.get('wheel_r', 0.31); wb = F.get('wheelbase_m', 2.55); tr = F.get('track_m', 1.5); W2 = W_ / 2
  if int(F.get('stance_wide', 1)): tr = float(F.get('track_wide_m', tr + 0.03))   # round 3 (16 Dec): tyres 1.5 cm further out each side, nearer flush with the arches
  PC_, CV_, TS_ = (int(F.get(k_, 1)) for k_ in ('paint_coat', 'cabin_view', 'tyre_squash')); CL_ = int(F.get('cabin_light', 1))   # Duet b3 car realism round 2, 16 Dec (0 = old)
  # paint_coat: a real paint is a base (low dielectric sheen) under ONE sharp clear coat (glTF clearcoat, rough coat_rough):
  # the coat mirrors studio softboxes and the sky as clean highlight lines; the old full-spec base with no coat read matte
  paint = _mat('car_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.08, 0.12, 0.16))), metal=float(F.get('paint_metal', 0.0)), contrast=0.0, rough=float(F.get('paint_base_rough', 0.3) if PC_ else F.get('paint_rough', 0.08)), smooth=True, spec=float(F.get('paint_base_spec', 0.12)) if PC_ else 1.0)   # clear coat: sharp sky and scene reflections (vehicles48 rough 0.25 read as a matte toy)
  if PC_: M[paint]['tw_coat'] = 1.0
  # 14 Dec (CPU pre-check -5.9): opaque baked 'glass' mirrored the even sky into pale grey slabs, a toy cue. Real car glass
  # shows the dark cabin through a grey-green tint: KHR transmission glass kept out of the bake (as the bus does).
  # cabin_view: windows at a real glass tint (a light green-grey, ~70% through) so the seats, headrests, wheel and dash
  # read through them; the old 0.2 tint, crossed twice, left solid black windows in every shot
  glass = clear_glass('car_glass', tuple(F.get('glass_tint_view', (0.62, 0.68, 0.65)) if CV_ else F.get('glass_tint', (0.42, 0.47, 0.45)))) if F.get('clear_glass', True) else _mat('glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)
  screen_ = _mat('screen_glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)
  trim = _mat('black_trim', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.03), contrast=0.3, rough=0.6)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  alloy = _mat('alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.55, 0.55, 0.56), contrast=0.05, rough=0.3, smooth=True)
  cloth = _mat('seat_cloth', None, 'rough_linen', 2.0, target=tuple(F.get('seat_tone', (0.12, 0.12, 0.13))) if CV_ else (0.05, 0.05, 0.055), contrast=0.6)   # cabin_view: mid-grey cloth reads through the glass
  plastic = _mat('dash_plastic', None, 'brown_leather', 4.0, target=(0.04, 0.04, 0.042), contrast=0.3, rough=0.55)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.1, smooth=True)
  red = _mat('tail_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  xr = -wb / 2 - 0.05; xf = wb / 2 - 0.05; xb, xn = -L_ / 2, L_ / 2; zs = 0.2; zbelt = 0.98
  # body: ONE loft from bumper to bumper including the cabin (bonnet, raked screen, roof, steep hatch), tumblehome above
  # the beltline, hollowed; glass laid on the skin (vehicles37: separate roof slab on bar pillars read as a toy)
  zr = F.get('roof_z', H_ - 0.02); xa_, xc_ = 0.75, -1.55; PY, PZ = 0.3, 0.42
  def ztop(x):
    # 13 Dec: the photo-real repaint of this car (vehicles89 hybrid concept) read real where ours read boxy: longer, flatter
    # windscreen (base further forward, top further back), a lower nose and a raked hatch. Spec keys keep the old car reachable.
    s0, s1, hx = F.get('screen_base_x', 0.95), F.get('screen_top_x', 0.2), F.get('hatch_x', -1.45); nd_ = F.get('nose_drop', 0.25)
    if x > s0:   # bonnet falls to the nose
      u = (x - s0) / (xn - s0); z_ = 0.97 - nd_ * u ** F.get('nose_pow', 1.6)   # 18 Dec: nose_pow > 1.6 keeps the bonnet high and blunt (real hatches: ~0.85 m at the front)
      rr_ = F.get('nose_roll_m', 0.0)   # 15 Dec (b2): the bonnet's leading edge rolls over a radius onto the front face
      if rr_ and x > xn - rr_: d_ = x - (xn - rr_); z_ -= rr_ - math.sqrt(max(0.0, rr_ * rr_ - d_ * d_))
      return z_
    if x > s1: u = (s0 - x) / (s0 - s1); return 0.97 + (zr - 0.97) * (1 - (1 - u) ** 1.4)          # raked windscreen
    if x > hx: return zr - 0.04 * ((s1 - x) / (s1 - hx)) ** 2                                        # roof, slight fall aft
    u = (hx - x) / (hx - xb); return (zr - 0.04) - (zr - 0.04 - 0.95) * u ** F.get('hatch_pow', 0.8)   # hatch
  def zbot(x): e = min(1.0, min(x - xb, xn - x) / 0.35); return zs + 0.14 * (1 - e) ** 1.5
  def hwid(x):   # plan: 13 Dec split (asset thread) - a square slab nose read toy-like; spec nose_taper_m/nose_w round the front in plan
    if F.get('nose_taper_m') and x > 0:
      e = min(1.0, (xn - x) / F['nose_taper_m']); w_ = W2 * (F.get('nose_w', 0.8) + (1 - F.get('nose_w', 0.8)) * (1 - (1 - e) ** 2))
      # 15 Dec (b2): the loft still ended in a full-width flat cap, so the nose read square. Round the front corners in
      # plan: over the last nose_corner_m the half width follows a superellipse quadrant (power nose_corner_p) down to
      # nose_cap_w of the width, which bows the front face and turns it into the sides. The quadrant meets the end cap
      # tangentially: a clamp there left a crease tighter than the 14 mm skin, which crossed itself and broke the cuts.
      D_ = F.get('nose_corner_m', 0.0)
      if D_ and x > xn - D_:
        t_ = min(1.0, (x - (xn - D_)) / (D_ - 0.01)); p_ = F.get('nose_corner_p', 2.6); c_ = F.get('nose_cap_w', 0.42)
        w_ *= c_ + (1 - c_) * (1 - t_ ** p_) ** (1 / p_)
      return w_
    e = min(1.0, min(x - xb, xn - x) / F.get('tail_taper_m', 0.4)); return W2 * (0.84 + 0.16 * e ** 0.5)
  def zb_(x): return zbelt + 0.05 * max(0.0, -x) / 2.0
  # section (gap sheet 12 Dec, owner: "blobby body"): one superellipse per station made a pillow. Real pressed bodies:
  # near-flat sides with a slight bulge, a crisp shoulder crease at the beltline, a straight tumbled-home greenhouse, a
  # small-radius roof edge, a gently crowned roof / bonnet. Built as a half profile (bottom centre -> top centre).
  _PC = {}
  def half_prof(x):
    k_ = round(x, 4)
    if k_ in _PC: return _PC[k_]
    t_, b_, hw = ztop(x), zbot(x), hwid(x); zsh = max(b_ + 0.16, min(zb_(x), t_ - 0.045))
    g = max(0.0, min(1.0, (t_ - zsh - 0.04) / 0.25))            # how much greenhouse rises above the shoulder here
    ye = hw * (F.get('roof_w0', 0.9) - F.get('roof_wg', 0.18) * g); ze = t_ - 0.012 - 0.05 * g          # roof / bonnet edge
    P = [(hw * 0.9 * j / 3, b_) for j in range(4)]                  # flat floor pan
    for j in (1, 2, 3):                                             # sill corner
      a = math.pi / 2 * j / 3; P.append((hw * 0.9 + hw * 0.07 * math.sin(a), b_ + 0.07 * (1 - math.cos(a))))
    for j in range(1, 6):                                           # body side: slight outward bulge up to the crease
      u = j / 5; P.append((hw * (0.97 + 0.03 * u) + 0.012 * math.sin(math.pi * u * 0.8), b_ + 0.07 + (zsh - 0.012 - b_ - 0.07) * u))
    P.append((hw * 0.996, zsh)); P.append((hw * 0.975, zsh + 0.012))  # shoulder crease
    for j in range(1, 6):                                           # greenhouse / bonnet side, straight lean-in
      u = j / 5; P.append((hw * 0.975 + (ye + 0.03 - hw * 0.975) * u + 0.006 * math.sin(math.pi * u), zsh + 0.012 + (ze - 0.02 - zsh - 0.012) * u))
    for j in (1, 2, 3):                                             # roof edge radius
      a = math.pi / 2 * j / 3; P.append((ye + 0.03 * math.cos(a), ze - 0.02 + (0.02 + 0.006) * math.sin(a) - 0.0))
    for j in (1, 2, 3, 4):                                          # crowned roof to the centre line
      u = j / 4; P.append((ye * (1 - u), ze + 0.006 + (t_ - ze - 0.006) * (1 - (1 - u) ** 2)))
    _PC[k_] = P; return P
  def side_y(x, z, lift=0.006):
    P = half_prof(x)[:-4]   # the side, sill to the roof edge (not across the roof: above the edge the side IS the edge)
    for (y0, z0), (y1, z1) in zip(P[3:], P[4:]):
      if z0 <= z <= z1 and z1 > z0: return y0 + (y1 - y0) * (z - z0) / (z1 - z0) + lift
    return (P[-1][0] if z > P[-1][1] else P[4][0]) + lift
  def top_z(x, y, lift=0.008):
    P = half_prof(x); y = abs(y); jm = max(range(len(P)), key=lambda j: P[j][0])
    for j in range(len(P) - 1, jm, -1):
      (y0, z0), (y1, z1) = P[j], P[j - 1]
      if y0 <= y <= y1: return z0 + (z1 - z0) * (y - y0) / max(1e-6, y1 - y0) + lift
    return P[jm][1] + lift
  def tumble(x, z): return side_y(x, z, 0) / max(1e-6, hwid(x))
  sq = lambda c_, p_: math.copysign(abs(c_) ** p_, c_)
  if F.get('body') == 'panelled':   # 13 Dec: shared panelled body (vehicles/carbody.py): feature lines, arch flares, shut gaps
    exec(open(os.path.join(os.path.dirname(VEH), 'carbody.py')).read(), globals())
    body, side_y, top_z, half_prof = carbody(F, paint, ztop, zbot, hwid, zb_, xb, xn, R, wb)
  else:
    secs = []
    for i in range(48):
      u = i / 47; x = xb + 0.01 + (L_ - 0.02) * (1 - math.cos(math.pi * u)) / 2; P = half_prof(x)
      secs.append([(x, y_, z_) for y_, z_ in P] + [(x, -y_, z_) for y_, z_ in reversed(P[1:-1])])
    body = _loft(secs, paint, 'body')
    md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = float(F.get('skin_m', 0.014)); md.offset = -1; md.use_even_offset = True   # thinner than the tight edges' radii (a 3 cm skin folded inside the 3 cm roof edge: doors cut as solid slabs, 12 Dec)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')   # hollow: the cabin is inside
  for xa in (xr, xf):   # wheel arches: room for the tyre on full bump and full lock (motion check, 60 fps)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=R + (float(F.get('arch_gap_tight', 0.065)) if int(F.get('arch_tight', 1)) else float(F.get('arch_gap', 0.09))), depth=W_ + 0.4, location=(xa, 0, R + 0.01), rotation=(math.pi / 2, 0, 0)); _cut(body, bpy.context.object)
  if CL_:   # cabin_light (round 3, 16 Dec): the skin's inner face was body paint, so through the glass the cabin was a navy
    # box: roof lining, pillars and upper door frames read black and nothing showed. Real cabins: a light grey lining
    # above the belt, darker trim below. Inner faces (normal pointing into the car) inside the cabin's length.
    hl_m = M[_mat('roof_lining', None, 'rough_linen', 2.0, target=tuple(F.get('lining_tone', (0.4, 0.39, 0.37))), contrast=0.0, smooth=True)]
    lo_m = M[_mat('cabin_trim', None, 'brown_leather', 6.0, target=(0.07, 0.07, 0.072), contrast=0.3, rough=0.6)]
    mats_ = body.data.materials; mats_.append(hl_m); mats_.append(lo_m); i_hl, i_lo = len(mats_) - 2, len(mats_) - 1; n_hl = n_lo = 0
    x_c0, x_c1 = F.get('hatch_x', -1.45) - 0.45, F.get('screen_base_x', 0.95) - 0.05
    for pl_ in body.data.polygons:
      c_, n_ = pl_.center, pl_.normal
      if not (x_c0 < c_.x < x_c1) or c_.z < zs + 0.1: continue
      inward = (n_.z < -0.35 and c_.z > zbelt) or (abs(n_.y) > 0.5 and n_.y * c_.y < 0 and abs(c_.y) > 0.3)
      if not inward: continue
      if c_.z > zb_(c_.x) - 0.02: pl_.material_index = i_hl; n_hl += 1
      else: pl_.material_index = i_lo; n_lo += 1
    print('CABIN_LIGHT lining faces', n_hl, 'trim faces', n_lo)
  def sheet(pts_grid, mat):
    bm = bmesh.new(); rows = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in pts_grid]
    for i in range(len(rows) - 1):
      for j in range(len(rows[0]) - 1): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    me = bpy.data.meshes.new('glass'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('glass', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.008; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh'); log_uv(o); return finish(o, mat)
  def frame_(go, gi_, mat, sgn):   # a band between two grids' border loops (outer, inner), solidified like a sheet
    def ring_(G_): return [G_[i][0] for i in range(len(G_))] + [G_[-1][j] for j in range(1, len(G_[0]))] + [G_[i][-1] for i in range(len(G_) - 2, -1, -1)] + [G_[0][j] for j in range(len(G_[0]) - 2, 0, -1)]
    ro, ri = ring_(go), ring_(gi_); bm = bmesh.new(); vo = [bm.verts.new(V3(p_)) for p_ in ro]; vi = [bm.verts.new(V3(p_)) for p_ in ri]; n_ = len(vo)
    for k in range(n_): bm.faces.new((vo[k], vo[(k + 1) % n_], vi[(k + 1) % n_], vi[k]))
    bm.normal_update()
    for f_ in bm.faces:
      if f_.normal.y * sgn < 0: f_.normal_flip()
    me = bpy.data.meshes.new('trim'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('trim', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.008; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh'); log_uv(o); return finish(o, mat)
  def dtop(x): return min(ztop(x) - 0.095, zr - 0.1)   # door frames' top line, on the straight greenhouse below the roof edge's radius (cut through the radius it tore: 12 Dec)
  def door_yin(x_f, x_r):   # how far inboard a door's frame reaches (inboard of the frame, outboard of the roof lining)
    return min(side_y(x_f + (x_r - x_f) * i / 8, dtop(x_f + (x_r - x_f) * i / 8), 0) for i in range(9)) - 0.06
  yf_in = door_yin(0.8, -0.4)   # front doors: the dash, the screen and the belts stay inboard of their frames
  side_gl = {}; side_tr = {}
  for sgn in (-1, 1):   # side glass, front and rear, B pillar between; the front pane's top follows the screen rake
    for x0, x1 in ((-0.38, 0.76), (-1.38, -0.53)):
      g = []
      for i in range(13):
        x = x0 + (x1 - x0) * i / 12; za = zb_(x) + 0.04; zt_ = max(za + 0.01, min(ztop(x) - 0.115, zr - 0.13))
        g.append([(x, sgn * side_y(x, za + (zt_ - za) * j / 6), za + (zt_ - za) * j / 6) for j in range(7)])
      side_gl[(sgn, x0 > -1)] = sheet(g if sgn > 0 else [r_[::-1] for r_ in g], glass)
      if F.get('window_trim', False):   # 15 Dec (checked refs): real side glass sits in a black surround; ours sat in body colour
        gt = []
        for i in range(13):
          x = x0 - 0.012 + (x1 - x0 + 0.024) * i / 12; za = zb_(x) + 0.02; zt_ = max(za + 0.01, min(ztop(x) - 0.115, zr - 0.13) + 0.012)
          gt.append([(x, sgn * side_y(x, za + (zt_ - za) * j / 6, 0.0035), za + (zt_ - za) * j / 6) for j in range(7)])
        if int(F.get('trim_frame', 1)):   # round 3 (16 Dec): the surround was a whole black pane 3 mm inside the glass, so every
          # side window read as a black slab with nothing behind it. Now a frame only: from 1.2 cm outside the glass's edge to
          # 3.5 cm inside it (1 cm over the opening's edge), and the cabin shows through the clear middle. 0 = the full pane
          gi = []
          for i in range(13):
            x = x0 + 0.035 + (x1 - x0 - 0.07) * i / 12; za = zb_(x) + 0.075; zt_ = max(za + 0.01, min(ztop(x) - 0.115, zr - 0.13) - 0.035)
            gi.append([(x, sgn * side_y(x, za + (zt_ - za) * j / 6, 0.0035), za + (zt_ - za) * j / 6) for j in range(7)])
          side_tr[(sgn, x0 > -1)] = frame_(gt, gi, trim, sgn)
        else: side_tr[(sgn, x0 > -1)] = sheet(gt if sgn > 0 else [r_[::-1] for r_ in gt], trim)
  for x0, x1 in ((0.28, 0.9), (-1.93, -1.52)):   # windscreen and hatch glass on the skin
    g = []
    for i in range(9):
      x = x0 + (x1 - x0) * i / 8; hw = hwid(x) * tumble(x, ztop(x)) * 0.86
      if x0 < 0: hw = min(hw, W2 - 0.34)   # hatch glass stays inside the tailgate (it straddled the shut line)
      elif x < 0.81 and top_z(x, hw) < dtop(x) + 0.02: hw = min(hw, yf_in - 0.012)   # screen edge on the A pillar, not in the door frame (door frame tests 12 Dec: the shut door's frame cut through the screen's top corners)
      g.append([(x, -hw + 2 * hw * j / 10, top_z(x, -hw + 2 * hw * j / 10)) for j in range(11)])
    hatch_gl = sheet(g, glass)
  # 14 Dec (CPU pre-check: windows read as pale grey slabs even with clear glass): the glass lay ON the painted skin, so
  # no cabin showed through. Cut each window's opening out of the skin, 2.5 cm inside the glass's edge (the glass laps the
  # frame like a bonded pane), before the doors are cut so the door panels carry their holes.
  def slab(lo_g, hi_g):
    bm = bmesh.new(); A_ = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in lo_g]; B_ = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in hi_g]
    ni, nj = len(A_), len(A_[0])
    for i in range(ni - 1):
      for j in range(nj - 1):
        bm.faces.new((A_[i][j], A_[i][j + 1], A_[i + 1][j + 1], A_[i + 1][j])); bm.faces.new((B_[i][j], B_[i + 1][j], B_[i + 1][j + 1], B_[i][j + 1]))
    ring = [(i, 0) for i in range(ni)] + [(ni - 1, j) for j in range(1, nj)] + [(i, nj - 1) for i in range(ni - 2, -1, -1)] + [(0, j) for j in range(nj - 2, 0, -1)]
    for k in range(len(ring)):
      (i0, j0), (i1, j1) = ring[k], ring[(k + 1) % len(ring)]; bm.faces.new((A_[i0][j0], A_[i1][j1], B_[i1][j1], B_[i0][j0]))
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('wcut'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('wcut', me); bpy.context.collection.objects.link(o); return o
  if F.get('window_holes', True):
    WI = float(F.get('window_inset_m', 0.025))
    for sgn in (-1, 1):
      for x0, x1 in ((-0.38, 0.76), (-1.38, -0.53)):
        lo_, hi_ = [], []
        for i in range(13):
          x = x0 + WI + (x1 - x0 - 2 * WI) * i / 12; za = zb_(x) + 0.04 + WI; zt_ = max(za + 0.01, min(ztop(x) - 0.115, zr - 0.13) - WI)
          zz = [za + (zt_ - za) * j / 6 for j in range(7)]
          lo_.append([(x, sgn * (side_y(x, z_, 0) - 0.06), z_) for z_ in zz]); hi_.append([(x, sgn * (side_y(x, z_, 0) + 0.06), z_) for z_ in zz])
        _cut(body, slab(lo_, hi_))
    for x0, x1 in ((0.28, 0.9), (-1.93, -1.52)):
      lo_, hi_ = [], []
      for i in range(9):
        x = x0 + WI + (x1 - x0 - 2 * WI) * i / 8; hw = hwid(x) * tumble(x, ztop(x)) * 0.86
        if x0 < 0: hw = min(hw, W2 - 0.34)
        elif x < 0.81 and top_z(x, hw) < dtop(x) + 0.02: hw = min(hw, yf_in - 0.012)
        hw -= WI; ys = [-hw + 2 * hw * j / 10 for j in range(11)]
        lo_.append([(x, y_, top_z(x, y_, 0) - 0.07) for y_ in ys]); hi_.append([(x, y_, top_z(x, y_, 0) + 0.06) for y_ in ys])
      _cut(body, slab(lo_, hi_))
  door_parts = {}   # outside handle, inside card + pull (and the front doors' mirrors, below) swing with their door
  for sgn in (-1, 1):
    for xh_, fr_ in ((0.25, True), (-0.85, False)):
      zh_ = zb_(xh_) - 0.1; door_parts[(sgn, fr_)] = [side_gl[(sgn, fr_)]] + ([side_tr[(sgn, fr_)]] if (sgn, fr_) in side_tr else []) + [panel(V3((xh_, sgn * side_y(xh_, zh_, 0.012), zh_)), (0.16, 0.02, 0.035), trim, bevel=0.4)]
  hatch_seal = []
  if F.get('baked_detail'):   # 15 Dec (Duet b3): seams, trim, wear, grime. Black rubber seals round every pane (the glass met the
    # paint with no edge: a pasted-on read), the side seals riding with their doors; wear and dust in the paint (bakedetail.paint_wear)
    def border(G_): return [V3(p_) for p_ in [G_[i][0] for i in range(len(G_))] + [G_[-1][j] for j in range(1, len(G_[0]))] + [G_[i][-1] for i in range(len(G_) - 2, -1, -1)] + [G_[0][j] for j in range(len(G_[0]) - 2, 0, -1)]]
    seal_ = _mat('window_seal', None, 'brown_leather', 6.0, target=(0.018, 0.018, 0.018), contrast=0.2, rough=0.55)
    for sgn in (-1, 1):
      for x0, x1 in ((-0.38, 0.76), (-1.38, -0.53)):
        g = []
        for i in range(13):
          x = x0 + (x1 - x0) * i / 12; za = zb_(x) + 0.04; zt_ = max(za + 0.01, min(ztop(x) - 0.115, zr - 0.13))
          g.append([(x, sgn * side_y(x, za + (zt_ - za) * j / 6, 0.011 if F.get('window_trim', False) else 0.01), za + (zt_ - za) * j / 6) for j in range(7)])
        door_parts[(sgn, x0 > -1)].append(loop_tube(border(g), 0.0065, seal_, seg=6))
    for x0, x1 in ((0.28, 0.9), (-1.93, -1.52)):
      g = []
      for i in range(9):
        x = x0 + (x1 - x0) * i / 8; hw = hwid(x) * tumble(x, ztop(x)) * 0.86
        if x0 < 0: hw = min(hw, W2 - 0.34)
        elif x < 0.81 and top_z(x, hw) < dtop(x) + 0.02: hw = min(hw, yf_in - 0.012)
        g.append([(x, -hw + 2 * hw * j / 10, top_z(x, -hw + 2 * hw * j / 10, 0.012)) for j in range(11)])
      o_ = loop_tube(border(g), 0.0065, seal_, seg=6)
      if x0 < 0: hatch_seal.append(o_)
    paint_wear('car_paint', chips_z=(0.22, 0.5), chip_col=(0.32, 0.32, 0.31), streaks_z=(0.15, 0.62), recess=0.45, dust=(0.16, 0.13, 0.095))
  # floor, seats, dash, console
  zfl = zs + 0.07; panel(V3((-0.125, 0, zfl)), (1.65, W_ - 0.38, 0.03), trim, bevel=0.2)   # floor stops short of the door skins; 5 cm lower than first built (headroom 0.9 m, 12 Dec)
  # rear floor between the wheel tubs (wheel fit tests 12 Dec: one full-width floor ran 6 cm into both rear tyres at the axle)
  panel(V3((-1.175, 0, zfl)), (0.45, min(W_ - 0.32, tr - 0.32), 0.03), trim, bevel=0.2)
  xd = 0.72; panel(V3((xd, 0, zbelt - 0.05)), (0.35, 2 * (yf_in - 0.012), 0.3), plastic, bevel=0.3)       # dash, its top inboard of the front door frames
  zl_, zh_ = zbelt - 0.215, zbelt - 0.07   # (door frame tests 12 Dec: a full-width dash top ran 19 cm into each shut front door; bottom 1.5 cm below the upper dash's: coplanar bottoms z-fought)
  ydl_ = min(side_y(x_, z_, 0) for x_ in (xd - 0.175, xd, xd + 0.175) for z_ in (zl_, zh_)) - 0.07
  panel(V3((xd, 0, (zl_ + zh_) / 2)), (0.35, 2 * ydl_, zh_ - zl_), plastic, bevel=0.3)                   # dash ends under the beltline, out to the door cards
  seats = {}
  for nm_, y_ in (('drive', -0.38), ('sit_front', 0.38)):
    # cushion top 25 cm over a floor 5 cm lower (headroom 0.9 m like real compacts, 12 Dec); was 28 cm (seat fit tests 12 Dec: at 36 cm a seated adult had 0.74 m to the roof lining, not the 0.78 a small adult needs)
    sx = xd - 0.95; panel(V3((sx, y_, zfl + 0.19)), (0.5, 0.5, 0.12), cloth, bevel=0.4)
    if CV_:   # cabin_view: the back stops short and the head rest stands on two chrome posts: the gap is how a seat reads through glass
      panel(V3((sx - 0.27, y_, zfl + 0.535)), (0.12, 0.48, 0.55), cloth, pitch=-0.2, bevel=0.45)
      for dy_ in (-0.07, 0.07): sbar(V3((sx - 0.315, y_ + dy_, zfl + 0.78)), V3((sx - 0.325, y_ + dy_, zfl + 0.9)), 0.0055, alloy, sides=8)
      panel(V3((sx - 0.33, y_, zfl + 0.945)), (0.09, 0.26, 0.17), cloth, bevel=0.5)                        # head rest
    else:
      panel(V3((sx - 0.28, y_, zfl + 0.57)), (0.12, 0.48, 0.62), cloth, pitch=-0.2, bevel=0.4)
      panel(V3((sx - 0.32, y_, zfl + 0.94)), (0.1, 0.25, 0.18), cloth, bevel=0.45)                          # head rest
    seats[nm_] = V3((sx, y_, zfl + 0.31))
  bw_ = min(W_ - 0.3, tr - 0.46); panel(V3((-1.15, 0, zfl + 0.16)), (0.5, bw_, 0.12), cloth, bevel=0.4); panel(V3((-1.42, 0, zfl + 0.54)), (0.12, bw_, 0.55), cloth, pitch=-0.15, bevel=0.4)   # rear bench, between the wheel tubs (motion check: the rear tyres rose into it on bump)
  if CV_:   # two outer rear head rests on posts over the bench (the rear side windows showed an empty slab)
    for y_ in (-0.36, 0.36):
      for dy_ in (-0.065, 0.065): sbar(V3((-1.41, y_ + dy_, zfl + 0.78)), V3((-1.415, y_ + dy_, zfl + 0.86)), 0.0055, alloy, sides=8)
      panel(V3((-1.42, y_, zfl + 0.895)), (0.085, 0.24, 0.13), cloth, bevel=0.5)
  con = panel(V3((xd - 0.75, 0, zfl + 0.2)), (0.7, 0.2, 0.22), plastic, bevel=0.3)                           # centre console
  for k_, dx in enumerate((-0.12, 0.08)):   # cup holders recessed into the console top (a holder sitting inside solid plastic holds nothing)
    cp = V3((xd - 0.6 + dx, 0, zfl + 0.31))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.046, depth=0.2, location=cp); _cut(con, bpy.context.object)
    open_vessel(cp, (0.04, 0.04, 0.09), plastic, wall=0.004, round_=True)
    feat('cup_holder_%d' % (k_ + 1), 'holder', cp, r=0.035, depth=0.08, reach_from='drive', tags=['cup_holder'], does='holds a cup or bottle')
  rd = V3((xd - 0.17, -0.06, zbelt - 0.04)); panel(rd, (0.03, 0.24, 0.12), screen_, bevel=0.2)                    # radio / screen in the dash
  feat('radio', 'sound', rd + V3((-0.02, 0, 0)), cue='radio', reach_from='drive', tags=['music'], does='radio and music; volume and station on the dash')
  feat('radio_switch', 'control', rd + V3((-0.04, -0.08, -0.05)), reach_from='drive', tags=['switch'], does='turns the radio on')
  # steering
  swc = V3((xd - 0.35, -0.38, zbelt + 0.02)); rim = ring(V3((0, 0, 0)), 0.18, 0.016, trim, seg=40, rseg=8)
  ax_ = V3((-1, 0, 0.45)).normalized(); rim.matrix_world = Matrix.Translation(swc) @ V3((0, 1, 0)).rotation_difference(ax_).to_matrix().to_4x4()
  bar(swc, swc + V3((0.3, 0, -0.14)), 0.03, plastic, sides=10); bar(swc - ax_ * 0.01, swc + ax_ * 0.03, 0.06, plastic, sides=14)
  feat('steering_wheel', 'control', swc, reach_from='drive', does='steers; horn in the hub')
  feat('horn', 'sound', swc + ax_ * 0.03, cue='car_horn', reach_from='drive')
  for nm_, p_ in seats.items():   # three-point belts: B-pillar anchor over the shoulder to the buckle
    sy_ = -1 if p_.y < 0 else 1; za_ = p_.z + 0.6; ya_ = yf_in - 0.015   # anchor on the B pillar (x -0.4 to -0.5), inboard of both door frames
    a_ = V3((-0.45, sy_ * ya_, za_)); b_ = p_ + V3((0.05, 0.22 if p_.y < 0 else -0.22, -0.05))
    panel(V3((-0.45, sy_ * (ya_ + side_y(-0.45, za_, 0) - 0.03) / 2, za_)), (0.04, side_y(-0.45, za_, 0) - 0.03 - ya_ + 0.01, 0.07), trim, bevel=0.3)   # anchor bracket off the pillar's inner face (door frame tests 12 Dec: the anchor sat inside the rear door)
    bar(a_, b_, 0.01, trim, sides=4); feat('seat_belt_%s' % nm_, 'control', (a_ + b_) / 2, reach_from=nm_, tags=['seat_belt'], does='three-point belt, clicks into the buckle')
  for sgn in (-1, 1):   # wipers parked at the screen base
    p0 = V3((xa_ + 0.17, sgn * 0.3 - 0.1, ztop(xa_ + 0.17) + 0.012)); bar(p0, p0 + V3((-0.08, 0.45, 0.12)), 0.008, trim, sides=4)   # resting on the scuttle (was 4 cm above it)
  bar(swc + V3((0.12, -0.05, -0.08)), swc + V3((0.1, 0.17, -0.06)), 0.008, plastic, sides=6)   # wiper stalk on the column
  feat('wipers', 'control', swc + V3((0.1, 0.17, -0.06)), reach_from='drive', tags=['wipers'], does='two-speed wipers and washer, stalk on the column')
  for sgn in (-1, 1):   # door mirrors and the interior mirror
    mp_ = V3((xa_ - 0.07, sgn * (W2 + 0.07), zbelt + 0.05))   # on the front door's sail, so it swings with the door
    if int(F.get('mirror_shape', 1)):   # Duet b3 car realism (carparts.py): sculpted cap with its glass, not a bevelled box; 0 = the old box
      if 'cp_mirror' not in globals(): exec(open(os.path.join(os.path.dirname(VEH), 'carparts.py')).read(), globals())
      mglass_ = _mat('mirror_glass', None, 'metal_plate', 3.0, metal=1.0, target=(0.75, 0.76, 0.78), contrast=0.0, rough=0.03, smooth=True)
      door_parts[(sgn, True)] += [bar(mp_ + V3((0, -sgn * 0.13, 0)), mp_, 0.015, trim, sides=6)] + cp_mirror(mp_, sgn, paint, mglass_, trim)
    else:
      door_parts[(sgn, True)] += [bar(mp_ + V3((0, -sgn * 0.13, 0)), mp_, 0.015, trim, sides=6), panel(mp_ + V3((0, sgn * 0.04, 0)), (0.06, 0.17, 0.11), paint, bevel=0.4)]
    feat('mirror_%s' % ('left' if sgn > 0 else 'right'), 'control', mp_, tags=['mirrors'], does='door mirror, adjusted from inside')
  im_ = V3((xa_ - 0.6, -0.05, zr - 0.08)); panel(im_, (0.03, 0.24, 0.07), trim, bevel=0.3); feat('interior_mirror', 'control', im_, reach_from='drive', tags=['mirrors'])
  # lamps and bumpers laid ON the skin (owner gap sheet 12 Dec: box lamps and box bumpers read as a toy): each a sheet
  # cast onto the body by rays (skin_sheet, forms_late): smoked housing, then a clear lens over it; bumpers in body
  # colour wrapping the corners with a black intake / diffuser proud of them
  from mathutils.bvhtree import BVHTree as _HB
  housing = _mat('lamp_housing', None, 'metal_plate', 3.0, metal=1.0, target=(0.35, 0.35, 0.36), contrast=0.05, rough=0.12, smooth=True)
  lensc = clear_glass('lamp_glass', (0.92, 0.93, 0.95)); redc = clear_glass('tail_glass', (0.55, 0.03, 0.03))
  smoke_ = _mat('lamp_smoke', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.032), contrast=0.05, rough=0.15, smooth=True)
  led_ = _mat('led_strip', None, 'metal_plate', 3.0, target=(0.8, 0.8, 0.78), contrast=0.0, rough=0.2, smooth=True)
  _bv = _HB.FromObject(body, bpy.context.evaluated_depsgraph_get())
  def on_skin(y, z, front):
    d_ = V3((-1, 0, 0)) if front else V3((1, 0, 0)); h = _bv.ray_cast(V3(((xn + 1.0) if front else (xb - 1.0), y, z)), d_, 3.0)
    return h[0] if h[0] is not None else V3((xn if front else xb, y, z))
  def cols(y0, y1, n, front): return [(((xn + 1.0) if front else (xb - 1.0), y0 + (y1 - y0) * i / (n - 1)), ((-1, 0) if front else (1, 0))) for i in range(n)]
  LU_, IO_, FB_, PL_, EX_ = (int(F.get(k_, 1)) for k_ in ('lamp_units', 'intake_open', 'flush_bumper', 'plates', 'exhaust'))   # Duet b3 car realism, carparts.py (0 = the old part)
  if LU_ or IO_ or FB_ or PL_ or EX_:
    if 'cp_head_lamp' not in globals(): exec(open(os.path.join(os.path.dirname(VEH), 'carparts.py')).read(), globals())
    sk_ = CpSkin(body)   # rays on the body before any pocket is cut
    chrome_ = _mat('lamp_chrome', None, 'metal_plate', 3.0, metal=1.0, target=(0.8, 0.8, 0.8), contrast=0.0, rough=0.06, smooth=True)
    amber_ = _mat('amber_lens', None, 'metal_plate', 3.0, target=(0.62, 0.26, 0.02), contrast=0.0, rough=0.12, smooth=True)
    guide_ = _mat('tail_guide', None, 'metal_plate', 3.0, target=(0.42, 0.02, 0.02), contrast=0.0, rough=0.25, smooth=True)
    black_ = _mat('gloss_black', None, 'metal_plate', 3.0, target=(0.012, 0.012, 0.013), contrast=0.0, rough=0.1, smooth=True)
  lp_f_, lp_r_ = [], []
  for sgn in (-1, 1):
    y0_, y1_ = sgn * (W2 - 0.44), sgn * (W2 - 0.17)   # on the front face (a sheet wrapped round the corner crumpled)
    if F.get('nose_corner_m'):   # 15 Dec (b2): rounded nose corners: keep the lamp on the front corner (outer rays past it land back on the side)
      y1_ = sgn * min(W2 - 0.17, hwid(xn - 0.6 * F['nose_corner_m']) - 0.03); y0_ = sgn * min(W2 - 0.44, abs(y1_) - 0.24)
    hp = on_skin(sgn * (W2 - 0.22), 0.63, True); tp = on_skin(sgn * (W2 - 0.16), 0.88, False)
    if LU_:   # lamp units set into the skin (carparts.cp_head_lamp / cp_tail_lamp)
      lp_f_.append(cp_head_lamp(body, sk_, sgn, sgn * (abs(y0_) - 0.02), y1_, (smoke_, chrome_, lensc, led_, amber_, black_)))
      lp_r_.append(cp_tail_lamp(body, sk_, sgn, sgn * (W2 - 0.3 + 0.026), sgn * (W2 - 0.075), (smoke_, chrome_, redc, guide_, led_, amber_)))
    else:
      # 13 Dec (hybrid repaint read real): slim smoked lamps with a white LED strip, not a tall silver slab
      skin_sheet(body, cols(min(y0_, y1_), max(y0_, y1_), 9, True), 0.605, 0.655, 4, 0.003, smoke_, 0.004, name='lamp')
      skin_sheet(body, cols(min(y0_, y1_) + 0.03 * (sgn < 0), max(y0_, y1_) - 0.03 * (sgn > 0), 9, True), 0.633, 0.643, 2, 0.006, led_, 0.003, name='led')
      skin_sheet(body, cols(min(y0_, y1_), max(y0_, y1_), 9, True), 0.6, 0.66, 4, 0.01, lensc, 0.004, name='lens')
      t0_, t1_ = sgn * (W2 - 0.3 + 0.022), sgn * (W2 - 0.05)
      skin_sheet(body, cols(min(t0_, t1_), max(t0_, t1_), 7, False), 0.8, 0.96, 5, 0.003, housing, 0.004, name='lamp')
      skin_sheet(body, cols(min(t0_, t1_), max(t0_, t1_), 7, False), 0.795, 0.965, 5, 0.008, redc, 0.004, name='lens')
    feat('head_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', hp + V3((0.012, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=1500, source='led', tags=['light'])
    feat('tail_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', tp + V3((-0.012, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.05, 0.03], lumens=60, source='led')
  feat('light_switch', 'control', V3((xd - 0.2, -0.62, zbelt - 0.02)), reach_from='drive', tags=['switch'], does='lamps on / dipped / main beam')
  if PL_:   # blank plates (no characters): front on a bracket over the intake, rear on the tailgate (rides with it)
    plate_m = _mat('plate_white', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.58), contrast=0.0, rough=0.35, smooth=True)
    pf_, nf_ = sk_.hit(0.0, 0.41, True); pr_, nr_ = sk_.hit(0.0, 0.66, False)
    if pf_ is not None: cp_plate(pf_, V3((1, 0, 0)), plate_m, black_)
    if pr_ is not None: hatch_seal += cp_plate(pr_, V3((-1, 0, max(-0.3, min(0.3, nr_.z)))).normalized(), plate_m, black_, standoff=0.01)
    hatch_seal.append(skin_sheet(body, cols(-(W2 - 0.312), W2 - 0.312, 13, False), 0.845, 0.885, 3, 0.002, black_, 0.004, name='garnish'))   # gloss-black band joining the tail lamps, on the tailgate
  if IO_:   # open intakes with a mesh behind (carparts.cp_intake): the lower intake and the slot under the bonnet
    mesh_m = _mat('grille_mesh', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.021), contrast=0.0, rough=0.35, smooth=True)
    rad_m = _mat('radiator', None, 'metal_plate', 3.0, target=(0.012, 0.012, 0.012), contrast=0.3, rough=0.7)
    cp_intake(body, sk_, [(-0.5, 0.345), (0.5, 0.345), (0.45, 0.462), (-0.45, 0.462)], mesh_m, rad_m)
    cp_intake(body, sk_, [(-0.3, 0.528), (0.3, 0.528), (0.33, 0.578), (-0.33, 0.578)], mesh_m, rad_m)
  if FB_:   # the bumper is the skin: a shut line across the nose, a black lip under it, a diffuser and reflectors at the back
    gap_m = _mat('shut_line', None, 'metal_plate', 3.0, target=(0.006, 0.006, 0.006), contrast=0.0, rough=0.8)
    refl_m = _mat('reflector', None, 'metal_plate', 3.0, target=(0.3, 0.012, 0.01), contrast=0.0, rough=0.2, smooth=True)
    skin_sheet(body, cols(-(W2 - 0.06), W2 - 0.06, 21, True), 0.502, 0.507, 2, 0.0025, gap_m, 0.0015, name='shut_line')
    skin_sheet(body, cols(-(W2 - 0.12), W2 - 0.12, 15, True), 0.295, 0.33, 3, 0.004, trim, 0.016, name='lip')
    skin_sheet(body, cols(-(W2 - 0.2), W2 - 0.2, 13, False), 0.27, 0.35, 3, 0.003, trim, 0.012, name='diffuser')
    for sgn in (-1, 1):
      r0_, r1_ = sgn * (W2 - 0.3), sgn * (W2 - 0.12)
      skin_sheet(body, cols(min(r0_, r1_), max(r0_, r1_), 5, False), 0.44, 0.462, 2, 0.0025, refl_m, 0.003, name='reflector')
  else:
    for front in (True, False):
      skin_sheet(body, cols(-(W2 - 0.06), W2 - 0.06, 15, front), 0.34, 0.56, 6, 0.006, paint, 0.03, name='bumper')
      if not IO_: skin_sheet(body, cols(-(W2 - 0.38), W2 - 0.38, 9, front), 0.37, 0.46, 3, 0.04, trim, 0.012, name='intake')
  if not IO_: skin_sheet(body, cols(-0.32, 0.32, 7, True), 0.52, 0.585, 3, 0.006, trim, 0.012, name='grille')
  if EX_:   # tailpipe with a sooty bore under the rear bumper (left side, kerb side clear), silencer under the floor
    soot_ = _mat('soot', None, 'metal_plate', 3.0, target=(0.01, 0.009, 0.008), contrast=0.4, rough=0.9)
    xe_ = sk_.x(-0.45, 0.3, False, xb + 0.06) + 0.01; ze_ = 0.168   # tip 1 cm inside the bumper line, under it (the floor pan is at z 0.2)
    turned(V3((xe_, -0.45, ze_)), V3((1, 0, 0)), [(0.025, 0.0), (0.031, 0.0), (0.031, 0.42), (0.025, 0.42)], chrome_, seg=24, closed=True)   # a tube: you see into the bore
    sbar(V3((xe_ + 0.035, -0.45, ze_)), V3((xe_ + 0.05, -0.45, ze_)), 0.0255, soot_, sides=20)   # soot 3.5 cm up the bore
    panel(V3((xb + 0.33, -0.38, 0.172)), (0.3, 0.26, 0.05), soot_, bevel=0.3)   # silencer behind the axle, tucked under the pan
  # slim upper grille under the bonnet's leading edge
  # wheels (owner gap sheet 12 Dec: "toy wheels"): a 195/55 R16-size tyre with square shoulders and real sidewall height
  # (tyre(), forms_late), three tread grooves, a machined alloy: barrel, flange lip, ten straight dished spokes in
  # five pairs, centre cap, five wheel nuts, a brake disc behind (round torus tyres and bent hand-made bars read as toys)
  tyre_m = _mat('tyre_rubber', None, 'brown_leather', 8.0, target=(0.022, 0.022, 0.022), contrast=0.15, rough=0.82, spec=0.35)
  disc_m = _mat('brake_disc', None, 'metal_plate', 3.0, metal=1.0, target=(0.3, 0.29, 0.28), contrast=0.4, rough=0.45)
  Rr_ = F.get('rim_r', 0.203); tw_ = F.get('tyre_w', 0.195)
  for xa in (xr, xf):
    for sgn in (-1, 1):
      n0_ = len(parts); c_ = V3((xa, sgn * (tr / 2), R)); tyre(c_, R, R - Rr_ + 0.012, tw_, tyre_m)
      for gy_ in (-0.045, 0.0, 0.045): ring(c_ + V3((0, gy_, 0)), R - 0.006, 0.0045, trim, seg=96, rseg=6)   # tread grooves (dark, just under the crown)
      sbar(c_ + V3((0, -sgn * 0.075, 0)), c_ + V3((0, sgn * 0.035, 0)), Rr_ - 0.008, trim, sides=48)       # barrel / dark well behind the spokes
      sbar(c_ + V3((0, -sgn * 0.02, 0)), c_ + V3((0, sgn * 0.0, 0)), 0.15, disc_m, sides=40)               # brake disc
      ring(c_ + V3((0, sgn * 0.072, 0)), Rr_ - 0.004, 0.011, alloy, seg=64, rseg=8)                       # rim flange lip
      sbar(c_ + V3((0, sgn * 0.055, 0)), c_ + V3((0, sgn * 0.083, 0)), 0.062, alloy, sides=28)              # hub
      sbar(c_ + V3((0, sgn * 0.083, 0)), c_ + V3((0, sgn * 0.088, 0)), 0.03, trim, sides=20)               # centre cap
      for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3; nut = c_ + V3((math.cos(a) * 0.045, sgn * 0.084, math.sin(a) * 0.045)); sbar(nut, nut + V3((0, sgn * 0.01, 0)), 0.008, alloy, sides=6)
        for da in (-0.13, 0.13):
          d0 = V3((math.cos(a + da * 0.5), 0, math.sin(a + da * 0.5))); d1 = V3((math.cos(a + da), 0, math.sin(a + da)))
          sbar(c_ + V3((0, sgn * 0.075, 0)) + d0 * 0.055, c_ + V3((0, sgn * 0.066, 0)) + d1 * (Rr_ - 0.012), 0.012, alloy, sides=8)
      n1_ = len(parts)
      if TS_: tyre_seat(c_, R, R - Rr_ + 0.012, tw_, tyre_m)
      mover('wheel_%s_%s' % ('front' if xa == xf else 'rear', 'left' if sgn > 0 else 'right'), n0_, steer=(xa == xf), objs=parts[n0_:n1_], carries=parts[n1_:] or None)
  # inner wheel tubs: the engine bay and the boot are open to view now (bonnet, tailgate), and a bare tyre showed
  # through both. A steel arch shell over each wheel, wide enough for full lock and full bump (motion check), above the floor
  # (the rear shells stop 2 cm further in: door frame tests 12 Dec, each touched its shut rear door's skin at the arch)
  liner = _mat('arch_liner', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.03), contrast=0.4, rough=0.8)
  for xa in (xr, xf):
    for sgn in (-1, 1):
      r0 = R + (0.16 if xa == xf else 0.12); yo_ = hwid(xa) - (0.036 if xa == xf else 0.056); yi_ = tr / 2 - 0.1 - (0.2 if xa == xf else 0.06)
      bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r0 + 0.012, depth=yo_ - yi_, location=(xa, sgn * (yi_ + yo_) / 2, R + 0.01), rotation=(math.pi / 2, 0, 0)); tb = bpy.context.object
      bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r0, depth=yo_ - yi_, location=(xa, sgn * ((yi_ + yo_) / 2 + 0.012), R + 0.01), rotation=(math.pi / 2, 0, 0)); _cut(tb, bpy.context.object)
      bpy.ops.mesh.primitive_cube_add(size=1, location=(xa, sgn * (yi_ + yo_) / 2, (zfl + 0.02 + R + 0.01 + r0 + 0.1) / 2)); bx = bpy.context.object
      bx.scale = (0.8, yo_ - yi_ + 0.1, R + 0.01 + r0 + 0.1 - zfl - 0.02); bpy.ops.object.transform_apply(scale=True); _cut(tb, bx, 'INTERSECT')
      log_uv(tb); finish(tb, liner)
  # engine bay under the bonnet: block on two mounts to the floor pan, battery
  eb_ = panel(V3((xn - 0.62, 0, 0.56)), (0.42, 0.62, 0.3), plastic, bevel=0.2)
  for yy_ in (-0.2, 0.2): bar(V3((xn - 0.62, yy_, 0.415)), V3((xn - 0.62, yy_, zbot(xn - 0.62) + 0.032)), 0.03, trim, sides=8)
  panel(V3((xn - 0.62, 0, 0.73)), (0.3, 0.42, 0.04), alloy, bevel=0.3)   # cam cover
  panel(V3((xn - 0.95, 0.22, 0.5)), (0.18, 0.22, 0.17), trim, bevel=0.3)   # battery, inboard of the steered wheel's sweep
  bar(V3((xn - 0.95, 0.22, 0.415)), V3((xn - 0.95, 0.22, zbot(xn - 0.95) + 0.032)), 0.04, trim, sides=8)
  # doors, tailgate, bonnet: real panels cut out of the body with a 4 mm shut gap, each its own node swinging on its
  # hinge (owner via coordinator 11 Dec 22:19: people get into and use every vehicle). The motion check swings each one
  # open and shut at 60 fps against the body, the wheels and every other part.
  GAP = 0.002
  # shut_dark (round 3, 16 Dec): the cut walls of every shut gap were 14 mm of lit body colour, so the gaps read as drawn
  # lines; in a real car you look into a dark slot. The walls take a near-black matte (0 = body colour)
  shut_m_ = _mat('shut_gap', None, 'metal_plate', 3.0, target=(0.008, 0.008, 0.009), contrast=0.0, rough=0.7, smooth=True) if int(F.get('shut_dark', 1)) else None
  def outline(poly, d):   # offset a simple outline (x, z) by d (+ out, - in) along its corner bisectors
    ar_ = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    if ar_ < 0: poly = poly[::-1]
    out = []
    for i in range(len(poly)):
      a_, b_, c_ = V3((*poly[i - 1], 0)), V3((*poly[i], 0)), V3((*poly[(i + 1) % len(poly)], 0))
      e1, e2 = (b_ - a_).normalized(), (c_ - b_).normalized(); n1, n2 = V3((e1.y, -e1.x, 0)), V3((e2.y, -e2.x, 0))
      k_ = (n1 + n2) * (d / max(0.2, 1 + n1.dot(n2))); out.append((b_.x + k_.x, b_.y + k_.y))
    return out
  def prism(poly, y0, y1, slant=None):
    """outline (x, z) swept from y0 to y1. slant = (indices, k(i, x, z)): those vertices (a door's trailing edge) lean
    forward inboard of the skin by k per metre, so the shut face opens away from the pillar behind it (a tumblehome
    frame's top corner moves back as it swings out: vehicles 11 Dec, rear doors grazed the C pillar)"""
    bm = bmesh.new(); rings = []
    if slant:
      idx, kf = slant; ym = [min(abs(y1) - 0.01, max(abs(y0) + 0.01, side_y(x, z, 0) + 0.003)) for x, z in poly]
      rings.append([bm.verts.new(V3((x + (kf(i, x, z) * (ym[i] - abs(y0)) if i in idx else 0.0), y0, z))) for i, (x, z) in enumerate(poly)])
      rings.append([bm.verts.new(V3((x, math.copysign(ym[i], y1), z))) for i, (x, z) in enumerate(poly)])
    else: rings.append([bm.verts.new(V3((x, y0, z))) for x, z in poly])
    rings.append([bm.verts.new(V3((x, y1, z))) for x, z in poly])
    bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
    for a_, b_ in zip(rings[:-1], rings[1:]):
      for i in range(len(poly)): bm.faces.new((a_[i], b_[i], b_[(i + 1) % len(poly)], a_[(i + 1) % len(poly)]))
    bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('cutter'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cutter', me); bpy.context.collection.objects.link(o); return o
  def opening(name, poly, y0, y1, extra, hinge, open_deg, slant=None, both=False):
    """y1 = the outboard end (its face lies off the body); the inboard face at y0 gets the shut gap like the outline
    (both: a panel across the car, both side faces cut the skin and get the gap)"""
    d = body.copy(); d.data = body.data.copy(); d.name = name; bpy.context.collection.objects.link(d); parts.append(d)
    g_ = GAP if y1 > y0 else -GAP
    _cut(d, prism(outline(poly, -GAP), y0 + g_, y1 - (g_ if both else 0), slant), 'INTERSECT', both, wall_mat=shut_m_)   # self-intersection handling only where needed (it lost a door outright)
    _cut(body, prism(outline(poly, GAP), y0 - g_, y1 + (g_ if both else 0), slant), 'DIFFERENCE', both, wall_mat=shut_m_)
    X = [d.matrix_world @ v.co for v in d.data.vertices]; print("OPENING", name, len(X), round(y0, 3), round(y1, 3))
    piv, ax = hinge(X)
    return mover(name, 0, kind='door', objs=[d] + extra, pivot=piv, axis=ax, open_deg=open_deg)
  zdb = zs + 0.07   # door bottoms: the sill (rocker) below stays body
  for sgn in (-1, 1):
    sd_ = 'left' if sgn > 0 else 'right'
    for fr_, x_f, x_r in ((True, 0.8, -0.4), (False, -0.5, -1.4)):   # B pillar of body between -0.4 and -0.5 carries the rear door's hinges
      poly = [(x_r, zdb), (x_f, zdb)] + [(x_f + (x_r - x_f) * i / 15, dtop(x_f + (x_r - x_f) * i / 15)) for i in range(16)]
      xm_ = (x_f + x_r) / 2; zc_ = zb_(xm_) - 0.27
      yc_ = sgn * (side_y(xm_, zc_, 0) - 0.038); lc_ = abs(x_f - x_r) - 0.3
      if fr_: card = panel(V3((xm_ - 0.03, yc_, zc_)), (lc_, 0.02, 0.4), trim, bevel=0.3)   # inside door card
      else:   # the rear door's card steps up over the wheel tub (door frame tests 12 Dec: its corner sat in the tub and the tyre)
        ra_ = R + 0.12 + 0.012 + 0.025; zA_ = R + 0.01; zar_ = zA_ + ra_; c0_, c1_ = xm_ - 0.03 - lc_ / 2, xm_ - 0.03 + lc_ / 2
        xcl_ = xr + math.sqrt(max(0.0, ra_ ** 2 - (zc_ - 0.2 - zA_) ** 2))
        card = panel(V3(((c0_ + c1_) / 2, yc_, (zar_ + zc_ + 0.2) / 2)), (lc_, 0.02, zc_ + 0.2 - zar_), trim, bevel=0.3)
        door_parts[(sgn, fr_)].append(panel(V3(((xcl_ + c1_) / 2, yc_, (zc_ - 0.2 + zar_) / 2)), (c1_ - xcl_, 0.02, zar_ - zc_ + 0.2), trim, bevel=0.3))
      pull = panel(V3((xm_ + 0.12, sgn * (side_y(xm_, zc_ + 0.12, 0) - 0.06), zc_ + 0.12)), (0.14, 0.03, 0.03), plastic, bevel=0.4)
      # hinge line just outboard of the skin at the door's leading edge, so the door swings out and back clear of the wing
      hinge = lambda X, x_f=x_f, sgn=sgn: ([max(p_.x for p_ in X), sgn * (max(abs(p_.y) for p_ in X if p_.x > max(q_.x for q_ in X) - 0.15) + 0.005), (zdb + zbelt) / 2], [0, 0, 1])
      y_in = door_yin(x_f, x_r)   # inboard of the frame, outboard of the roof lining
      opening('door_%s_%s' % ('front' if fr_ else 'rear', sd_), poly, sgn * y_in, sgn * (W2 + 0.05), door_parts[(sgn, fr_)] + [card, pull], hinge, -sgn * 68,
              slant=((0, len(poly) - 1), lambda i, x, z, x_f=x_f: 1.6 * abs(W2 + 0.005 - side_y(x, z, 0)) / max(0.1, x_f - x) + 0.05))
      # draft the whole shut face, not just its two corners: a vertical hinge swings the frame's tumbled-home top back
      # into the pillar for its first degrees (door frame tests 12 Dec, between 60 fps frames). Trim the door's own shut
      # face so it leans forward inboard of the skin as far as each height needs; the 4 mm gap at the skin stays as is
      nm_ = 'door_%s_%s' % ('front' if fr_ else 'rear', sd_); dr_ = bpy.data.objects[nm_]; L_d = x_f - x_r
      bm = bmesh.new(); rings = []; yl_ = y_in - 0.05; yh_ = W2 + 0.1; xb_ = x_r - 0.5; xs_ = x_r + GAP - 0.001
      for j in range(13):
        z_ = zdb - 0.06 + (dtop(x_r) + 0.06 - zdb + 0.06) * j / 12; zq_ = min(max(z_, zdb), dtop(x_r))
        Y_ = min(W2 + 0.05, max(y_in + 0.01, side_y(x_r, zq_, 0) + 0.003)); s_ = 1.6 * abs(W2 + 0.005 - Y_) / L_d + 0.05
        rings.append([bm.verts.new(V3((x_, sgn * y_, z_))) for x_, y_ in ((xb_, yl_), (xs_ + s_ * (Y_ - yl_), yl_), (xs_, Y_), (xs_, yh_), (xb_, yh_))])
      bm.faces.new(rings[0]); bm.faces.new(rings[-1][::-1])
      for a_, b_ in zip(rings[:-1], rings[1:]):
        for i in range(5): bm.faces.new((a_[i], b_[i], b_[(i + 1) % 5], a_[(i + 1) % 5]))
      bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
      me = bpy.data.meshes.new('draft'); bm.to_mesh(me); bm.free(); wd_ = bpy.data.objects.new('draft', me); bpy.context.collection.objects.link(wd_)
      _cut(dr_, wd_); print('DRAFT', nm_, len(dr_.data.vertices))
      # rubber seal on the pillar behind the door's trailing edge, 3 mm inside its inner skin: what it shuts against
      # (12 Dec: with the frame tops off the roof radius, the drafted shut face slid past the pillar; door_frames stop rule)
      zs0_ = max(zdb + 0.05, (R + 0.01 + R + 0.12 + 0.03) if not fr_ else 0.0); zs1_ = zb_(x_r) - 0.03
      ys_ = min(side_y(x_r + 0.02, zs0_ + (zs1_ - zs0_) * k / 6, 0) for k in range(7)) - float(F.get('skin_m', 0.014)) - 0.003 - 0.006
      panel(V3((x_r - 0.004, sgn * ys_, (zs0_ + zs1_) / 2)), (0.03, 0.012, zs1_ - zs0_), rubber, bevel=0.3)   # laps the door by ~7 mm only: a door cut too small must still miss it (planted fault door_too_small)
  hw_t = W2 - 0.3   # tailgate between the tail-lamp corners, hinged at the roof's rear edge, lifts 80 deg
  opening('tailgate', [(xb - 0.1, 0.58), (-1.48, 0.58), (-1.48, zr + 0.1), (xb - 0.1, zr + 0.1)], -hw_t, hw_t, [hatch_gl] + hatch_seal,
          lambda X: ([max(p_.x for p_ in X), 0, max(p_.z for p_ in X) + 0.005], [0, 1, 0]), 80, both=True)
  opening('bonnet', [(0.99, 0.8), (xn + 0.1, 0.8), (xn + 0.1, 1.3), (0.99, 1.3)], -(W2 - 0.12), W2 - 0.12, [],
          lambda X: ([min(p_.x for p_ in X), 0, max(p_.z for p_ in X) + 0.005], [0, 1, 0]), -60, both=True)
  if LU_: cp_pockets(body, lp_f_, lp_r_, lensc, clear_glass('tail_lens', (0.85, 0.06, 0.05)))   # Duet b3: all four lamp pockets in one cut, after the openings (cut before them, the tailgate lost its skin)
  for sgn in (-1, 1):
    for x_h, nm_ in ((0.35, 'front'), (-0.95, 'rear')):
      feat('door_%s_%s' % (nm_, 'left' if sgn > 0 else 'right'), 'openable', V3((x_h, sgn * (W2 - 0.02), zbelt - 0.3)), hinge=[0, 0, 1], node='door_%s_%s' % (nm_, 'left' if sgn > 0 else 'right'), does='opens on its front hinges, 68 deg')
  feat('tailgate', 'openable', V3((xb + 0.15, 0, zbelt + 0.05)), hinge=[0, 1, 0], node='tailgate', does='lifts 80 deg on its roof hinges to the boot')
  feat('bonnet', 'openable', V3((xn - 0.5, 0, 0.95)), hinge=[0, 1, 0], node='bonnet', does='opens 60 deg to the engine bay')
  feat('fuel_flap', 'openable', V3((xr - 0.1, -(W2 - 0.02), 0.85)), hinge=[0, 0, 1])
  USE.append(('drive', seats['drive'].x, seats['drive'].y, seats['drive'].z)); USE.append(('sit_front', seats['sit_front'].x, seats['sit_front'].y, seats['sit_front'].z))
  USE.append(('sit', -1.15, 0.0, zfl + 0.28))   # rear bench 3 cm lower than the fronts: the roof falls toward the tailgate
  USE.append(('door', xa_ - 0.4, -W2, zbelt - 0.3)); USE.append(('load', xb + 0.4, 0, zfl + 0.3))


def swept_wing(y0, y1, c0, c1, t, x_le0, sweep, z, mat, dihedral=0.0, st=12, name='wing'):
  """a tapered, swept wing lofted along y (airfoil per station, capped): jets, fins, tailplanes"""
  secs = []
  for k in range(st + 1):
    f = k / st; y = y0 + (y1 - y0) * f; c = c0 + (c1 - c0) * f
    xle = x_le0 - abs(y - y0) * math.tan(sweep); dz = abs(y - y0) * math.tan(dihedral)
    secs.append([(xle - px, y, z + dz + pz) for px, pz in airfoil(c, t, 12)])
  if y1 < y0: secs = secs[::-1]
  return _loft(secs, mat, name)


def lightjet():
  """era VII light business jet (original design): round pressurised fuselage with a long nose and an up-swept tail
  cone, low swept wing with winglets, two turbofans on pylons at the rear, a T-tail, tricycle gear. Interior: two
  pilot seats with yokes and throttles, four club seats with belts, cup holders in the side ledges, reading lights,
  cabin audio, a refreshment cabinet. Parked with the cabin door's airstair folded down."""
  Rf = F.get('fuse_r', 0.8); xn, xt = L_ / 2, -L_ / 2; zc = F.get('fuse_zc', 1.35)
  paint = _mat('jet_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.62, 0.62, 0.61))), contrast=0.0, rough=0.3, smooth=True, spec=1.0)
  stripe = _mat('stripe_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('stripe', (0.05, 0.08, 0.14))), contrast=0.0, rough=0.3, smooth=True, spec=1.0)
  glass = _mat('glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)
  alloy = _mat('alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.05, rough=0.3, smooth=True)
  dark = _mat('intake_dark', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.02), contrast=0.2, rough=0.6)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  leather = _mat('seat_leather', None, 'brown_leather', 3.0, target=(0.42, 0.33, 0.22), contrast=0.6)
  trim = _mat('cabin_trim', None, 'brown_leather', 6.0, target=(0.3, 0.28, 0.25), contrast=0.3, rough=0.6)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.1, smooth=True)
  red = _mat('red_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  green = _mat('green_lens', None, 'metal_plate', 3.0, target=(0.01, 0.25, 0.04), contrast=0.05, rough=0.1, smooth=True)
  x_nb, x_tb = xn - 2.3, -2.6                     # nose ends / tail cone starts
  def sect(x):
    """fuselage radius (half width, half height) and centre height at station x"""
    if x > x_nb: u = (x - x_nb) / (xn - x_nb); r = Rf * max(0.06, (1 - u ** 2.2)) ** 0.55; return r * 0.98, r, zc - 0.22 * u ** 1.5
    if x < x_tb: u = (x_tb - x) / (x_tb - xt); r = Rf * (1 - 0.78 * u ** 1.15); return r * 0.98, r, zc + (Rf - r) * 0.75
    return Rf * 0.97, Rf, zc
  secs = []
  for i in range(48):
    u = i / 47; x = xt + 0.02 + (xn - xt - 0.04) * (1 - math.cos(math.pi * u)) / 2; hw, hh, z0 = sect(x)
    secs.append([(x, hw * math.cos(2 * math.pi * k / 28), z0 + hh * math.sin(2 * math.pi * k / 28)) for k in range(28)])
  fus = _loft(secs, paint, 'fuselage')
  md = fus.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.04; md.offset = -1; bpy.context.view_layer.objects.active = fus; bpy.ops.object.modifier_apply(modifier='sh')   # a hollow cabin
  xd0, xd1, zds = 3.0, 3.65, zc - 0.42                    # cabin door (port side, +y), sill
  def _box(x0_, x1_, y0_, y1_, z0_, z1_):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0_ + x1_) / 2, (y0_ + y1_) / 2, (z0_ + z1_) / 2)); b_ = bpy.context.object
    b_.scale = (x1_ - x0_, y1_ - y0_, z1_ - z0_); bpy.ops.object.transform_apply(scale=True); return b_
  # the cabin door is a real panel of the skin (4 mm shut gap), built shut here and deployed below as the airstair
  GJ = 0.002; yb0 = Rf - 0.3
  dskin = fus.copy(); dskin.data = fus.data.copy(); dskin.name = 'cabin_door'; bpy.context.collection.objects.link(dskin); parts.append(dskin)
  _cut(dskin, _box(xd0 + GJ, xd1 - GJ, yb0 + GJ, Rf + 0.2, zds + GJ, zds + 1.2 - GJ), 'INTERSECT')
  _cut(fus, _box(xd0 - GJ, xd1 + GJ, yb0 - GJ, Rf + 0.2, zds - GJ, zds + 1.2 + GJ))
  zfl = zc - 0.56; panel(V3((0.9, 0, zfl)), (7.4, 1.0, 0.03), trim, bevel=0.2)       # cabin floor (6 cm lower, narrower: 0.9 m headroom over the seats, 12 Dec)
  door_shut = []   # parts riding on the cabin door, made shut and deployed with it
  for sgn in (-1, 1):   # cheatline stripe along the cabin; on the door side it is cut at the shut lines and the door carries its own piece
    ys_ = sgn * (Rf * 0.97 * math.cos(math.asin(0.3 / Rf)) + 0.004); xa0, xa1 = x_tb + 0.3, x_nb - 0.3
    spans = [(xa0, xa1)] if sgn < 0 else [(xa0, xd0 - 0.004), (xd0 + 0.004, xd1 - 0.004), (xd1 + 0.004, xa1)]
    for u0, u1 in spans:
      o_ = panel(V3(((u0 + u1) / 2, ys_, zc - 0.3)), (u1 - u0, 0.012, 0.09), stripe, bevel=0.3)
      if sgn > 0 and xd0 < u0 < xd1: door_shut.append(o_)
  # windows: four oval cabin windows a side, cockpit side windows, a two-pane windscreen
  def side_y(z_, x_=0.0): hw, hh, z0 = sect(x_); return hw * math.sqrt(max(0.0, 1 - ((z_ - z0) / hh) ** 2)) + 0.006
  for sgn in (-1, 1):
    for xw in (2.25, 1.3, 0.35, -0.6):
      if sgn > 0 and xd0 - 0.3 < xw < xd1 + 0.3: continue
      bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=0.014, location=(xw, sgn * side_y(zc + 0.1, xw), zc + 0.1), rotation=(math.pi / 2, 0, 0))
      w_ = bpy.context.object; w_.scale = (0.34, 0.44, 1.0); bpy.ops.object.transform_apply(scale=True, rotation=True); log_uv(w_); finish(w_, glass)   # oval cabin window
  def skin_patch(x0, x1, a0, a1, mat, lift=0.008):
    """a curved sheet lying on the fuselage skin (windscreen, cockpit side glass): follows the nose taper"""
    bm = bmesh.new(); nx_, na_ = 8, 10; rows = []
    for i in range(nx_ + 1):
      x = x0 + (x1 - x0) * i / nx_; hw, hh, z0 = sect(x); row = []
      for j in range(na_ + 1):
        a = math.radians(a0 + (a1 - a0) * j / na_); row.append(bm.verts.new(V3((x, (hw + lift) * math.cos(a), z0 + (hh + lift) * math.sin(a)))))
      rows.append(row)
    for i in range(nx_):
      for j in range(na_): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    me = bpy.data.meshes.new('glass'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('glass', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.01; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    log_uv(o); return finish(o, mat)
  for a0, a1 in ((40, 86), (94, 140)): skin_patch(x_nb + 0.4, x_nb + 1.05, a0, a1, glass)          # two-pane windscreen, centre post between
  for a0, a1 in ((14, 36), (144, 166)): skin_patch(x_nb - 0.15, x_nb + 0.32, a0, a1, glass)       # cockpit side windows
  # wing: low, swept, tapered, dihedral, with winglets
  span = F.get('span_m', 13.2); c0, c1 = F.get('root_chord_m', 2.4), F.get('tip_chord_m', 0.95); xw0 = F.get('wing_x_m', 1.3); zw = zc - Rf * 0.62; sw = math.radians(F.get('sweep_deg', 10)); dh = math.radians(4.0)
  tips = {}
  for sgn in (-1, 1):
    swept_wing(sgn * 0.5, sgn * span / 2, c0, c1, 0.13, xw0, sw, zw, paint, dihedral=dh)
    ytp = span / 2; xtp = xw0 - (ytp - 0.5) * math.tan(sw); ztp = zw + (ytp - 0.5) * math.tan(dh); tips[sgn] = (xtp, ztp)
    o = swept_wing(0.0, 0.9, c1 * 0.95, 0.4, 0.09, 0.0, math.radians(35), 0.0, paint, st=4, name='winglet')
    o.data.transform(Matrix.Translation(V3((xtp - 0.05, sgn * (ytp - 0.03), ztp + 0.04))) @ Matrix.Diagonal((1, sgn, 1, 1)) @ Matrix.Rotation(math.pi / 2 * 0.88, 4, 'X'))   # canted up and out on both tips
    if sgn < 0: o.data.flip_normals()
    o.data.update()
    # nav lights: red on the port tip (+y), green on the starboard tip, lens facing outboard; landing light in the root
    lp = V3((xtp - c1 * 0.3, sgn * (ytp + 0.02), ztp + 0.02)); panel(lp, (0.16, 0.02, 0.07), red if sgn > 0 else green, bevel=0.4)
    feat('nav_light_%s' % ('port' if sgn > 0 else 'starboard'), 'light', lp + V3((0, sgn * 0.01, 0)), dir=V3((0, sgn, 0)), colour=[1.0, 0.05, 0.03] if sgn > 0 else [0.05, 1.0, 0.2], lumens=40, source='led', tags=['light'])
    lr = V3((xw0 - 1.2 * math.tan(sw) + 0.03, sgn * 1.7, zw + 1.2 * math.tan(dh) + 0.02)); panel(lr, (0.02, 0.22, 0.07), lens, bevel=0.4)
    feat('landing_light_%s' % ('port' if sgn > 0 else 'starboard'), 'light', lr + V3((0.01, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=20000, source='led')
    fp = V3((xw0 - c0 * 0.45 - 3.0 * math.tan(sw), sgn * 3.5, zw + 3.0 * math.tan(dh) + 0.1)); bar(fp, fp + V3((0, 0, 0.012)), 0.05, alloy, sides=16)
    feat('fuel_filler_%s' % ('port' if sgn > 0 else 'starboard'), 'openable', fp + V3((0, 0, 0.01)), hinge=[0, 1, 0], does='over-wing fuel cap')
  # engines: two turbofans on pylons beside the tail cone (intake lip, dark fan face, exhaust)
  xe0, xe1 = F.get('engine_x_m', -3.1), F.get('engine_x_m', -3.1) - 2.2; ze = zc + 0.42; Re = F.get('engine_r', 0.37)
  for sgn in (-1, 1):
    ye = sgn * (sect(xe0 - 1.1)[0] + Re + 0.18)
    tube([V3((xe0, ye, ze)), V3((xe0 - 0.7, ye, ze)), V3((xe0 - 1.6, ye, ze)), V3((xe1, ye, ze))], Re, paint, taper=0.28, seg=28, wide=1.0, tall=1.0)
    ring(V3((xe0 + 0.01, ye, ze)), Re * 0.86, Re * 0.12, alloy, seg=48, rseg=10, axis='x')
    panel(V3((xe0 - 0.08, ye, ze)), (0.02, Re * 1.75, Re * 1.75), dark, bevel=0.48)        # fan face
    panel(V3((xe1 + 0.035, ye, ze)), (0.04, Re * 1.2, Re * 1.2), dark, bevel=0.48)           # exhaust, set 5 mm into the nozzle (its face sat coplanar with the tube's end cap: world_rules surfaces)
    panel(V3((xe0 - 1.1, (ye + sgn * sect(xe0 - 1.1)[0]) / 2, ze)), (1.3, abs(ye) - sect(xe0 - 1.1)[0], 0.1), paint, bevel=0.3)   # pylon
  # T-tail: swept fin from the tail cone, tailplane on top
  hf = F.get('fin_h_m', 2.1); xf0 = xt + 2.6; _, hh_, z0_ = sect(xf0 - 0.6); zf0 = z0_ + hh_ * 0.6
  o = swept_wing(0.0, hf, 2.3, 1.15, 0.1, 0.0, math.radians(38), 0.0, paint, st=6, name='fin'); o.data.transform(Matrix.Translation(V3((xf0, 0, zf0))) @ Matrix.Rotation(math.pi / 2, 4, 'X')); o.data.update()
  xs_ = xf0 - hf * math.tan(math.radians(38)) + 0.05
  for sgn in (-1, 1): swept_wing(sgn * 0.02, sgn * F.get('tail_span_m', 5.0) / 2, 1.2, 0.6, 0.1, xs_, math.radians(25), zf0 + hf - 0.1, paint, dihedral=math.radians(2), st=6, name='tailplane')
  tp = V3((xt + 0.02, 0, sect(xt + 0.05)[2])); panel(tp, (0.03, 0.08, 0.08), lens, bevel=0.4)
  feat('tail_light', 'light', tp + V3((-0.015, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 1.0, 1.0], lumens=40, source='led')
  # landing gear: nose leg and twin main legs from the wing, wheels with tyres
  Rn, Rm = 0.2, 0.28; xng = xn - 1.4; xmg = xw0 - c0 * 0.62 - 1.9 * math.tan(sw); ymg = 1.9
  def wheel(c_, R_, w_):
    ring(c_, R_ - w_ / 2, w_ / 2, rubber, seg=48, rseg=12); bar(c_ + V3((0, -w_ * 0.45, 0)), c_ + V3((0, w_ * 0.45, 0)), R_ * 0.55, alloy, sides=24)
  # nose leg ends in a fork over the tyre: crown 5 cm over the tread, a blade down each side to the axle (wheel fit tests
  # 12 Dec: the leg came straight down through the tyre's crown into the hub). The fork turns with the wheel in life.
  n0_ = len(parts); wheel(V3((xng, 0, Rn)), Rn, 0.14); nw_ = parts[n0_:]
  cr_ = V3((xng, 0, 2 * Rn + 0.05)); n1_ = len(parts); bar(cr_ + V3((0, -0.12, 0)), cr_ + V3((0, 0.12, 0)), 0.03, alloy, sides=10)
  for sy_ in (-1, 1): bar(V3((xng, sy_ * 0.1, Rn)), cr_ + V3((0, sy_ * 0.1, 0)), 0.02, alloy, sides=10)
  bar(V3((xng, -0.1, Rn)), V3((xng, 0.1, Rn)), 0.025, alloy, sides=10)   # axle through the hub
  mover('nose_wheel', n0_, steer=True, suspended=False, objs=nw_, carries=parts[n1_:])
  bar(cr_, V3((xng + 0.1, 0, sect(xng)[2] - Rf * 0.8)), 0.045, alloy, sides=12)
  for sgn in (-1, 1):
    c_ = V3((xmg, sgn * ymg, Rm)); n0_ = len(parts); wheel(c_, Rm, 0.18); mover('main_wheel_%s' % ('left' if sgn > 0 else 'right'), n0_, suspended=False)
    # leg stands 18 cm inboard on a stub axle, clear of the tyre's shoulder (wheel fit tests 12 Dec: at 12 cm it ran 2.5 cm into the tyre)
    bar(c_, c_ + V3((0, -sgn * 0.18, 0)), 0.03, alloy, sides=10)
    bar(c_ + V3((0, -sgn * 0.18, 0)), V3((xmg + 0.15, sgn * (ymg - 0.17), zw + (ymg - 0.5) * math.tan(dh) + 0.02)), 0.055, alloy, sides=12)
  # cockpit: two seats, yokes, panel, throttle quadrant on the pedestal
  xps = x_nb - 0.35; panel(V3((x_nb + 0.25, 0, zc + 0.05)), (0.25, 1.1, 0.4), dark, bevel=0.3)   # instrument panel
  seats = {}
  for nm_, y_ in (('pilot', -0.3), ('copilot', 0.3)):
    # cushions 32 cm over a floor dropped 6 cm (0.9 m headroom, 12 Dec); first 36 cm (seat fit tests 12 Dec: at 43 cm the round cabin left 0.72-0.76 m over a seated adult)
    panel(V3((xps, y_, zfl + 0.27)), (0.45, 0.45, 0.1), leather, bevel=0.4); panel(V3((xps - 0.25, y_, zfl + 0.68)), (0.1, 0.45, 0.65), leather, pitch=-0.2, bevel=0.4)
    yk = V3((xps + 0.45, y_, zfl + 0.85)); bar(yk + V3((0.25, 0, -0.05)), yk, 0.02, dark, sides=8); panel(yk, (0.03, 0.28, 0.08), dark, bevel=0.4)
    feat('yoke_%s' % nm_, 'control', yk, reach_from=nm_, tags=['yoke'], does='pitch and roll; trim and radio buttons on the horns')
    a_ = V3((xps - 0.28, y_ + 0.2, zfl + 0.98)); b_ = V3((xps + 0.05, y_ - 0.15, zfl + 0.38)); bar(a_, b_, 0.012, dark, sides=4)
    feat('seat_belt_%s' % nm_, 'control', (a_ + b_) / 2, reach_from=nm_, tags=['seat_belt'], does='four-point harness')
    seats[nm_] = V3((xps, y_, zfl + 0.37))
  pd = V3((xps + 0.25, 0, zfl + 0.55)); panel(pd, (0.35, 0.16, 0.25), dark, bevel=0.3)
  for k in range(2): bar(pd + V3((0, -0.03 + 0.06 * k, 0.12)), pd + V3((0.05, -0.03 + 0.06 * k, 0.24)), 0.012, alloy, sides=6)
  feat('throttle_quadrant', 'control', pd + V3((0.03, 0, 0.2)), reach_from='pilot', tags=['throttle'], does='two engine thrust levers, start and cut-off')
  feat('cockpit_audio', 'sound', V3((x_nb + 0.13, 0, zc + 0.2)), cue='radio', reach_from='pilot', tags=['music'], does='radio, intercom; cabin music from the panel')
  # cabin: four club seats facing in pairs, side ledges with cup holders, a fold-out table, reading lights, cabin audio
  for x_, face, nm_ in ((2.05, -1, 'sit'), (0.75, 1, 'sit_aft')):
    for y_ in (-0.36, 0.36):
      panel(V3((x_, y_, zfl + 0.255)), (0.5, 0.5, 0.12), leather, bevel=0.4); panel(V3((x_ - face * 0.27, y_, zfl + 0.68)), (0.12, 0.5, 0.65), leather, pitch=face * 0.15, bevel=0.4)
      a_ = V3((x_ - face * 0.2, y_ + 0.22, zfl + 0.39)); b_ = V3((x_ - face * 0.2, y_ - 0.22, zfl + 0.39)); bar(a_, b_, 0.01, dark, sides=4)
      feat('seat_belt_%s_%s' % (nm_, 'port' if y_ > 0 else 'starboard'), 'control', (a_ + b_) / 2, reach_from=nm_, tags=['seat_belt'], does='lap belt')
    USE.append((nm_, x_, -0.36 if face < 0 else 0.36, zfl + 0.375))   # club seats sit lower than the pilots': the cabin wall curves in over them   # forward seat starboard, aft seat port: each ledge holder within reach of one
  for sgn in (-1, 1):   # ledges under the windows, each with a recessed cup holder
    led = panel(V3((1.4, sgn * 0.66, zfl + 0.6)), (2.0, 0.16, 0.1), trim, bevel=0.3)
    cp = V3((1.4 + 0.35 * (-sgn), sgn * 0.66, zfl + 0.65))
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.046, depth=0.2, location=cp); _cut(led, bpy.context.object)
    open_vessel(cp, (0.04, 0.04, 0.08), trim, wall=0.004, round_=True)
    feat('cup_holder_%s' % ('port' if sgn > 0 else 'starboard'), 'holder', cp, r=0.035, depth=0.07, reach_from='sit' if sgn < 0 else 'sit_aft', tags=['cup_holder'], does='holds a cup in the side ledge')
  tb = V3((1.4, -0.36, zfl + 0.72)); panel(tb, (0.5, 0.36, 0.025), trim, bevel=0.3)
  feat('table', 'openable', tb, hinge=[1, 0, 0], reach_from='sit', does='folds out of the side ledge between the club seats')
  for x_ in (2.05, 0.75):
    rl = V3((x_, -0.32, zc + Rf - 0.12)); panel(rl, (0.08, 0.08, 0.02), lens, bevel=0.4)
    feat('reading_light_%s' % ('fwd' if x_ > 1 else 'aft'), 'light', rl + V3((0, 0, -0.01)), dir=V3((0, 0, -1)), colour=[1.0, 0.95, 0.85], lumens=120, source='led', reach_from='sit' if x_ > 1 else 'sit_aft', tags=['light', 'reading_light'])
  sp = V3((1.4, 0.0, zc + Rf - 0.08)); panel(sp, (0.12, 0.12, 0.02), dark, bevel=0.4)
  feat('cabin_audio', 'sound', sp + V3((0, 0, -0.01)), cue='radio', tags=['music'], does='cabin music and announcements, chosen at each seat')
  cab = V3((-0.25, 0.4, zfl + 0.5)); panel(cab, (0.45, 0.35, 0.95), trim, bevel=0.2)
  feat('refreshment_cabinet', 'openable', cab + V3((0.23, 0, 0)), hinge=[0, 0, 1], reach_from='sit_aft', does='cold drinks and snacks')
  # cabin door = airstair (owner via coordinator 11 Dec 22:19: people board and use every vehicle): the skin panel hinged at
  # the sill, folded down until its tip rests on the ground, with stringers, treads and a handrail on its inner face.
  # Parked deployed (rest 'open'); the motion check folds it up shut and down again at 60 fps.
  X = [dskin.matrix_world @ v.co for v in dskin.data.vertices]; zlo = min(p_.z for p_ in X)
  piv = V3(((xd0 + xd1) / 2, max(p_.y for p_ in X if p_.z < zlo + 0.01) + 0.005, zlo))
  far = max(X, key=lambda p_: (p_ - piv).length); c_ = V3((0, far.y - piv.y, far.z - piv.z)); Ls = c_.length
  def _deploy(th_): return Matrix.Translation(piv) @ Matrix.Rotation(th_, 4, 'X') @ Matrix.Translation(-piv)
  a_ = math.asin(min(0.99, (piv.z - 0.006) / Ls)); tg = V3((0, math.cos(a_), -math.sin(a_)))
  th = math.atan2(c_.y * tg.z - c_.z * tg.y, c_.y * tg.y + c_.z * tg.z)
  while min((_deploy(th) @ p_).z for p_ in X) < 0.004: th += 0.005 * (1 if th < 0 else -1)   # tip rests on, not in, the ground
  for o_ in [dskin] + door_shut: o_.matrix_world = _deploy(th) @ o_.matrix_world
  XD = [_deploy(th) @ p_ for p_ in X]; tip = max(XD, key=lambda p_: (p_ - piv).length)
  d_ = V3((0, tip.y - piv.y, tip.z - piv.z)).normalized(); n_ = V3((0, -d_.z, d_.y)) if d_.y > 0 else V3((0, d_.z, -d_.y))   # n: up off the inner face
  Ld = (tip - piv).dot(d_)
  def hs(s0, w=0.06): return max([(p_ - piv).dot(n_) for p_ in XD if abs((p_ - piv).dot(d_) - s0) < w] or [0.0])   # inner face height at s0
  sw = []   # stringers: boards whose lower edge follows the curved panel; top edge straight, falling over the last part
  # toward the tip, which is the top of the door when shut, where the cabin ceiling curves in (motion check 11 Dec)
  def stop(s0): return 0.22 if s0 < 0.55 * Ld else max(hs(s0) + 0.05, 0.22 - (0.22 - 0.04) * (s0 - 0.55 * Ld) / (0.33 * Ld))   # ends 12% short of the tip
  for xs_ in (xd0 + 0.045, xd1 - 0.045):
    bm = bmesh.new(); prof = [(Ld * (0.03 + 0.85 * i / 10), hs(Ld * (0.03 + 0.85 * i / 10)) - 0.004) for i in range(11)] + [(Ld * (0.88 - 0.33 * i / 6), stop(Ld * (0.88 - 0.33 * i / 6))) for i in range(7)] + [(Ld * 0.03, 0.22)]
    ra = [bm.verts.new(piv + d_ * sv + n_ * hv + V3((xs_ - 0.0125 - piv.x, 0, 0))) for sv, hv in prof]; rb = [bm.verts.new(piv + d_ * sv + n_ * hv + V3((xs_ + 0.0125 - piv.x, 0, 0))) for sv, hv in prof]
    bm.faces.new(ra); bm.faces.new(rb[::-1])
    for i in range(len(prof)): bm.faces.new((ra[i], ra[(i + 1) % len(prof)], rb[(i + 1) % len(prof)], rb[i]))
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('stringer'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('stringer', me); bpy.context.collection.objects.link(o); log_uv(o); sw.append(finish(o, alloy))
  nst = max(3, int(Ld * 0.85 / 0.25)); treads = []
  for k in range(nst):   # level treads between the stringers, clear of the curved panel under them
    sk = Ld * 0.85 * (k + 0.6) / (nst + 0.1); lv = max(0.06, max(hs(sk + dd) for dd in (-0.12, 0.0, 0.12)) + 0.1); lv = min(lv, 0.19, stop(sk + 0.1) - 0.02)
    treads.append(panel(piv + d_ * sk + n_ * lv, (xd1 - xd0 - 0.115, 0.2, 0.025), dark, bevel=0.3))
  rails = []
  for xs_ in (xd0 + 0.045, xd1 - 0.045):   # short handrail on posts off the stringer tops (stays inside the cabin when shut)
    p0_ = piv + d_ * (Ld * 0.2) + n_ * 0.22 + V3((xs_ - piv.x, 0, 0)); p1_ = piv + d_ * (Ld * 0.52) + n_ * 0.22 + V3((xs_ - piv.x, 0, 0))
    rails += [bar(p0_ - n_ * 0.01, p0_ + n_ * 0.32, 0.012, dark, sides=6), bar(p1_ - n_ * 0.01, p1_ + n_ * 0.32, 0.012, dark, sides=6), bar(p0_ + n_ * 0.32, p1_ + n_ * 0.32, 0.014, dark, sides=6)]
  mover('cabin_door', 0, kind='door', objs=[dskin] + door_shut + sw + treads + rails, pivot=piv, axis=(1, 0, 0), open_deg=-math.degrees(th), rest='open')
  feat('cabin_door', 'openable', piv + d_ * (Ld * 0.5), hinge=[1, 0, 0], node='cabin_door', does='the door is the airstair: folds down onto the ground, folds up shut on its sill hinge')
  feat('baggage_door', 'openable', V3((xn - 1.0, sect(xn - 1.0)[0], sect(xn - 1.0)[2] + 0.1)), hinge=[0, 0, 1], does='nose baggage locker')
  USE.append(('pilot', seats['pilot'].x, seats['pilot'].y, seats['pilot'].z)); USE.append(('copilot', seats['copilot'].x, seats['copilot'].y, seats['copilot'].z))
  USE.append(('board', tip.x, tip.y + 0.25, 0.05)); USE.append(('door', piv.x, piv.y - 0.1, zds + 0.5)); USE.append(('cargo', xn - 1.0, 0.6, zc))


exec(open(os.path.join(os.path.dirname(VEH), 'bakedetail.py')).read())   # shared baked-detail helpers (turned parts, shader detail): motor car, hatchback, coach
exec(open(os.path.join(os.path.dirname(VEH), 'forms_late.py')).read())   # later-era forms: bus, motorcycle, cargo ship
exec(open(os.path.join(os.path.dirname(VEH), 'motorcar_form.py')).read())   # b3 motor car form pass (MC_* flags): motor car only
exec(open(os.path.join(os.path.dirname(VEH), 'crane_form.py')).read())   # era VII mobile crane (17 Dec)

{'travois': travois, 'dugout': dugout, 'raft': raft, 'sledge': sledge, 'cart': cart, 'plankboat': plankboat, 'bicycle': bicycle, 'motorcar': motorcar, 'glider': glider, 'biplane': biplane, 'hatchback': hatchback, 'lightjet': lightjet, 'bus': lambda: bus(), 'motorcycle': lambda: motorcycle(), 'cargoship': lambda: cargoship(), 'truck': lambda: truck(), 'mobilecrane': lambda: mobilecrane(), 'coach': lambda: coach(), 'locomotive': lambda: locomotive(), 'packsaddle': lambda: packsaddle(), 'goodsvan': lambda: goodsvan(), 'carriage': lambda: carriage(), 'roller': lambda: roller(), 'lifeboat': lambda: lifeboat(), 'helicopter': lambda: helicopter(), 'balloon': lambda: balloon(), 'speedboat': lambda: speedboat(), 'propplane': lambda: propplane(), 'submersible': lambda: submersible(), 'airliner': lambda: airliner(), 'cruiseship': lambda: cruiseship(), 'steamtug': lambda: steamtug(),
 'assembly': lambda: exec(open(os.path.join(os.path.dirname(VEH), '..', 'invent', 'assembly.py')).read(), globals())}[F['form']]()
