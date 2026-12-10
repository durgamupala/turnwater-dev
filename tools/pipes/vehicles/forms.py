# Vehicles pipeline, forms (run inside invent/craft.py, which supplies bar/lash/jitter/grain_uv/finish/parts/USE/M/F/rnd
# and bakes the result): era vehicles built the way people of the era built them, to the real proportions in the spec.
#   travois - two long poles lashed crossed at the shoulder, dragged ends spread on the ground, a lashed stick
#             platform between them (a person or dog pulls at the crossing)
#   dugout  - one log, de-barked, its belly flattened, ends drawn up and pointed, hollowed to an even wall
#   raft    - whole logs side by side, two cross poles lashed over them at every log, a steering pole
# Frame while building: x along the length (front at +x), z up, ground at z = 0.
import bpy, bmesh, math, mathutils
from mathutils import Vector as V3
bb = F['bbox_m']; L_, W_, H_ = bb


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
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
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
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  cm = bpy.data.meshes.new('cav'); bm.to_mesh(cm); bm.free(); cav = bpy.data.objects.new('cav', cm); bpy.context.collection.objects.link(cav)
  bpy.context.view_layer.objects.active = o; o.select_set(True)
  md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cav; md.solver = 'EXACT'
  bpy.ops.object.modifier_apply(modifier='cut'); bpy.data.objects.remove(cav, do_unlink=True)
  # adze-worked surface: remesh to even detail, scallops from the adze, a little twist of the log
  md = o.modifiers.new('rm', 'REMESH'); md.mode = 'VOXEL'; md.voxel_size = 0.012; bpy.ops.object.modifier_apply(modifier='rm')
  t = bpy.data.textures.new('adze', 'VORONOI'); t.noise_scale = 0.06
  md = o.modifiers.new('adze', 'DISPLACE'); md.texture = t; md.strength = 0.006; md.mid_level = 0.5; bpy.ops.object.modifier_apply(modifier='adze')
  jitter(o, 0.01); log_uv(o); finish(o, F.get('wood', 'oak'))
  for f in (-0.18, 0.2):   # where people sit and paddle
    USE.append(('sit', f * L_, 0.0, wall + 0.05))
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


{'travois': travois, 'dugout': dugout, 'raft': raft}[F['form']]()
