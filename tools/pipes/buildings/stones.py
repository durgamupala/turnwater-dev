# Buildings pipeline, era I: standing stones. Two builds from one stone maker:
#   stone   - the Watcher: one tall standing stone with its packed socket and a worn patch where people come to it
#   circle  - the Turning Ring: eleven stones on an egg-shaped ring ~15 m across (an original Turnwater layout, not a copy
#             of any real monument). Heights climb sunwise in one turn, from the shortest portal stone at the entrance
#             all the way round to the tallest, which stands as the other portal: the ring reads as one wave breaking at
#             the way in. The two portals stand radially (broad faces flanking a 2.2 m passage); every other stone turns
#             its flattest face to the centre. The Watcher stands outside on the entrance axis, so at the year-turn
#             sunrise its long shadow runs in through the passage to the gathering place (root tw 'watcher').
# How era I people really raised them (what the build and qa/planted.py hold it to):
#   - stones are chosen slabs/pillars of sandstone (2600 kg/m3), hauled on a timber sledge over a greased track
#     (about ten people per tonne), tipped butt-first into a ramped pit and hauled upright with ropes and levers;
#     era I cap 12 t a stone (a clan gathering of ~150 people at most)
#   - every stone goes at least a third of its visible height into the ground, wedged by packing stones round the
#     socket (a ring at the turf and a ring half way down), then rammed earth
#   - nothing so thin it would snap when tipped over the pit edge (bending stress < 1.5 MPa, weathered sandstone ~3)
#   - faces weathered: rounded arrises, rain flutes at the crown, chipped edges, lichen on the upper and weather sides,
#     a soil-stained foot, and a hand-worn patch at chest height on the face people come to
# Ground wear (bare trodden earth: the walk inside the ring, the way in, the gathering place, the foot of each stone) is
# a thin decal 4 mm above the ground with holes round every stone, and the same wear is in root tw for the terrain.
#   python stones.py -- OUT.glb TEX_DIR [SEED] [MODE=circle|stone]
# glTF extras: root tw {kind 'monument', era 'I', type 'stone_circle'|'standing_stone', planted_m, bedded_m, stones[...]}
# each stone node tw {part 'standing_stone', socketed true, planted_m, height_m, mass_kg, density_kg_m3, means{...}}
# packing nodes tw {part 'packing', 'for': stone name}; use points tw {use: gather|watch|touch|lean|enter|walk|sit}
import bpy, bmesh, sys, os, math, json, random
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'qa'))
import kit
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; MODE = A[3] if len(A) > 3 else 'circle'
rnd = random.Random(SEED * 7919 + (0 if MODE == 'circle' else 31))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
K = kit.Kit(TEX, SEED); K.rnd = rnd
RHO = 2600.0                     # sandstone, kg/m3
PLANT = 0.36                     # socket depth / visible height (rule: >= 1/3)
ENT_AZ = -math.pi / 2            # entrance faces -Y (towards the camera / camp by convention, like the buildings' doors)
SUN_AZ = float(os.environ.get('YEAR_TURN_SUNRISE_AZ', ENT_AZ))   # the game's sky sets the real azimuth; the ring is built on it
S = Vector((SEED * 1.7, SEED * 0.3, 11.0))

# ---- materials (Poly Haven CC0 scans; grey-buff weathered sandstone with pale lichen crusts)
def graded(m, rgb):
  return K.tint(m, rgb)
STONE = graded(K.mat('sandstone', 'rock_04', breakup=True), (0.78, 0.74, 0.68))          # speckled grey, warmed to sandstone
LICHEN = graded(K.mat('lichen', 'mossy_rock', breakup=True), (0.92, 0.95, 0.86))         # pale grey-green crusts, not paint-green
FOOT = graded(K.mat('stone_foot', 'rock_04', breakup=True), (0.46, 0.42, 0.36))          # soil-stained, damp foot and buried part
WORN = graded(K.mat('stone_worn', 'rock_04', breakup=False), (0.7, 0.66, 0.6))          # hand-worn patch: a little darker, no lichen
PACK = graded(K.mat('packing', 'rock_boulder_dry'), (0.55, 0.52, 0.47))                  # field stones for the socket
EARTH = graded(K.mat('worn_earth', 'brown_mud_dry', breakup=True), (0.62, 0.55, 0.47))   # bare trodden earth
for m_, r_ in ((STONE, 0.86), (LICHEN, 0.93), (FOOT, 0.9), (WORN, 0.62), (PACK, 0.88), (EARTH, 0.95)):
  bs = m_.node_tree.nodes['Principled BSDF']
  for l_ in list(bs.inputs['Roughness'].links): m_.node_tree.links.remove(l_)
  bs.inputs['Roughness'].default_value = r_                                                # dry stone is matte (scan roughness read wet)
MI = {'stone': 0, 'lichen': 1, 'foot': 2, 'worn': 3}

root = bpy.data.objects.new('stone_circle' if MODE == 'circle' else 'standing_stone', None); sc.collection.objects.link(root); K.root = root
def mesh_obj(name, bm, mats, parent):
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  for m_ in mats: me.materials.append(m_)
  o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.parent = parent
  for p in me.polygons: p.use_smooth = True
  return o

def section(t, a, b, p, lob, ph):
  """rounded-rectangle (superellipse) section point at angle t: half-width a (x), half-thickness b (y); the -y face
  (the one turned to the centre) is flatter, as era I builders picked the flattest face to show"""
  c, s = math.cos(t), math.sin(t); pe = p * (1.6 if s < 0 else 1.0)
  x = a * math.copysign(abs(c) ** (2 / pe), c); y = b * math.copysign(abs(s) ** (2 / pe), s) * (0.9 if s < 0 else 1.0)
  k = 1 + lob * (math.sin(2 * t + ph) * 0.6 + math.sin(3 * t + 2 * ph) * 0.4)
  return x * k, y * k

def stone(name, H, W, T, rs, lean=(0.0, 0.0), touch_face=True):
  """one standing stone in its local frame: ground at z=0, broad faces +-y (-y faces the people), x across.
  H visible height, W width, T thickness. Returns (object, info).
  A chosen slab, not a carved pillar: flat-ish faces with softened arrises, a broader butt, natural fracture facets down
  the narrow sides, an oblique break across the crown, then weather (lumps, pits, rain flutes, old spalls)."""
  D = round(H * PLANT * rs.uniform(1.04, 1.16), 2)                          # socket: a third of the height and more
  M_ = 20; p = rs.uniform(4.0, 6.5); lob = rs.uniform(0.02, 0.045); ph = rs.uniform(0, 6.28)
  tw_ = rs.uniform(-0.1, 0.1); drift = rs.uniform(-0.06, 0.06) * W; taper = rs.uniform(0.14, 0.32); flare = rs.uniform(0.04, 0.1)
  wob = [rs.uniform(0, 6.28) for _ in range(4)]
  zs = [-D, -D * 0.55, -0.12, 0.0]
  n_up = max(6, int(H / 0.2)); zs += [H * 0.97 * k / n_up for k in range(1, n_up + 1)]
  bm = bmesh.new(); rows = []
  for j, z in enumerate(zs):
    u = max(z, 0) / H
    if z < 0: sa = sb = 1.0 + flare - 0.08 * (-z / D)                       # the butt: broad at the turf, narrowing down the pit
    else:
      sa = (1.0 + flare * max(0.0, 1 - u / 0.15)) * (1.0 - taper * u ** 1.5); sb = (1.0 + flare * max(0.0, 1 - u / 0.15)) * (1.0 - taper * 0.7 * u ** 1.3)
    sa *= 1 + 0.05 * math.sin(u * 5.1 + wob[0]) + 0.03 * math.sin(u * 11 + wob[1]); sb *= 1 + 0.06 * math.sin(u * 4.3 + wob[2])
    rot = tw_ * u; cx = drift * math.sin(math.pi * u * 0.9) + 0.03 * W * math.sin(u * 7 + wob[3])
    row = []
    for k in range(M_):
      t = 2 * math.pi * k / M_; x, y = section(t, W / 2 * sa, T / 2 * sb, p, lob, ph)
      row.append(bm.verts.new((x * math.cos(rot) - y * math.sin(rot) + cx, x * math.sin(rot) + y * math.cos(rot), z)))
    rows.append(row)
  for j in range(len(rows) - 1):
    for k in range(M_): bm.faces.new((rows[j][k], rows[j][(k + 1) % M_], rows[j + 1][(k + 1) % M_], rows[j + 1][k]))
  # crown: a low dome over the last ring (cut obliquely below)
  top = rows[-1]; c_ = sum((v.co for v in top), Vector()) / M_; zt = zs[-1]
  mid = [bm.verts.new(c_ + (v.co - c_) * 0.6 + Vector((0, 0, H * 0.04))) for v in top]
  for k in range(M_): bm.faces.new((top[k], top[(k + 1) % M_], mid[(k + 1) % M_], mid[k]))
  bm.faces.new(mid); bm.faces.new(rows[0][::-1])
  o = mesh_obj(name, bm, [STONE, LICHEN, FOOT, WORN], root)
  sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = 2
  dg = bpy.context.evaluated_depsgraph_get(); me2 = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); o.modifiers.clear(); old = o.data; o.data = me2; bpy.data.meshes.remove(old); me2.name = name
  bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
  sd = Vector((rs.uniform(0, 99), rs.uniform(0, 99), rs.uniform(0, 99)))
  def cut(nrm, depth, zmin=0.25):
    """shave a flat fracture facet: everything past the plane (above zmin) goes onto it"""
    ext = max(v.co.dot(nrm) for v in bm.verts if v.co.z > zmin); c0 = ext - depth
    for v in bm.verts:
      e = v.co.dot(nrm) - c0
      if e > 0 and v.co.z > zmin: v.co -= nrm * e * rs.uniform(0.9, 0.97)
  # the crown breaks across obliquely, toward one shoulder and a little to one face
  crown = rs.choice(('oblique', 'oblique', 'peak', 'blunt'))
  s_ = rs.choice((-1, 1))
  if crown == 'oblique':
    cn = Vector((s_ * rs.uniform(0.35, 0.75), rs.uniform(-0.25, 0.25), 1.0)).normalized(); cut(cn, H * rs.uniform(0.06, 0.12), H * 0.6)
  elif crown == 'peak':                                                      # two breaks meeting in a ridge, off centre
    for sx_ in (-1, 1): cut(Vector((sx_ * rs.uniform(0.7, 1.1), rs.uniform(-0.15, 0.15), 1.0)).normalized(), H * rs.uniform(0.07, 0.13), H * 0.55)
  else: cut(Vector((rs.uniform(-0.2, 0.2), rs.uniform(-0.2, 0.2), 1.0)).normalized(), H * rs.uniform(0.02, 0.05), H * 0.7)   # a blunt, weathered top
  # natural fracture facets down the narrow sides and across the face corners
  for _ in range(rs.randint(3, 5)):
    a_ = rs.choice((0.0, math.pi)) + rs.uniform(-0.7, 0.7); nrm = Vector((math.cos(a_), math.sin(a_), rs.uniform(-0.15, 0.25))).normalized()
    cut(nrm, rs.uniform(0.05, 0.12) * W, rs.uniform(0.1, 0.5) * H)
  for sy_ in (-1, 1):                                                         # one shallow facet on each broad face
    nrm = Vector((rs.uniform(-0.4, 0.4), sy_, rs.uniform(-0.1, 0.3))).normalized(); cut(nrm, rs.uniform(0.04, 0.09) * T, rs.uniform(0.3, 0.8) * H)
  for _ in range(rs.randint(2, 3)):                                          # old spalls off the crown edges
    a_ = rs.uniform(0, 2 * math.pi); nrm = Vector((math.cos(a_), math.sin(a_) * 0.7, rs.uniform(0.5, 1.0))).normalized(); cut(nrm, rs.uniform(0.03, 0.07), H * 0.7)
  bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)   # soften the new arrises
  bm.normal_update()
  # weather: broad lumps and hollows, pitting, rain flutes down from the crown; none of it under the turf
  for v in bm.verts:
    q = v.co; n_ = v.normal; u = max(q.z, 0) / H
    d = noise.noise(q * 0.9 + sd) * 0.03 * W + noise.noise(q * 3.2 + sd) * 0.011 + noise.noise(q * 9 + sd) * 0.005 + max(0.0, noise.noise(q * 16 + sd)) * -0.006
    if q.z > 0.6 * H and n_.z < 0.8:
      fade = min(1.0, (u - 0.6) / 0.3); ang = math.atan2(q.y, q.x) * (W + T) / 2
      fl = max(0.0, math.sin(2 * math.pi * ang / 0.15 + 2.5 * noise.noise(q * 2 + sd))) ** 3
      d -= 0.02 * fade * fl * (1 - max(0.0, n_.z))
    if q.z < 0: d *= 0.5
    v.co = q + n_ * d
  bmesh.ops.smooth_vert(bm, verts=bm.verts[:], factor=0.15, use_axis_x=True, use_axis_y=True, use_axis_z=True)
  bm.normal_update()
  # UVs at real scale (scan tile = 2 m): girth x height on the sides, plan on the crown and the butt
  uvl = bm.loops.layers.uv.new('UVMap'); per = (W + T) * 1.1
  for f in bm.faces:
    c_ = f.calc_center_median(); ac = math.atan2(c_.y, c_.x)
    for l in f.loops:
      co = l.vert.co
      if abs(f.normal.z) > 0.75: l[uvl].uv = (co.x / 2.0, co.y / 2.0)
      else:
        a_ = math.atan2(co.y, co.x); a_ = ac + ((a_ - ac + math.pi) % (2 * math.pi) - math.pi)
        l[uvl].uv = (a_ / (2 * math.pi) * per / 2.0, co.z / 2.0)
  # materials by place: soil-stained foot and butt; lichen crusts, most on the crown, the upper parts and the weather
  # (+x) side; a hand-worn patch (darker, no lichen) on the people's face (-y) at chest height
  for f in bm.faces:
    c_ = f.calc_center_median(); n_ = f.normal; u = c_.z / H
    foot_edge = 0.14 + 0.07 * noise.noise(c_ * 3 + sd) + 0.03 * noise.noise(c_ * 11 + sd)
    if c_.z < foot_edge: f.material_index = MI['foot']; continue
    if touch_face and n_.y < -0.5:
      e_ = ((c_.x / (0.3 * W)) ** 2 + ((c_.z - 1.28) / 0.3) ** 2) ** 0.5 + 0.25 * noise.noise(c_ * 5 + sd)
      if e_ < 1.0: f.material_index = MI['worn']; continue
    lv = noise.noise(c_ * 3.0 + sd + Vector((5, 1, 3))) + 0.25 * noise.noise(c_ * 9 + sd) + 0.7 * u + 0.4 * max(0.0, n_.z) + 0.25 * n_.x - 0.75
    if lv > 0.22 and c_.z > 0.5: f.material_index = MI['lichen']
  bm.to_mesh(o.data); bm.free()
  for pg in o.data.polygons: pg.use_smooth = True
  # lean: the stone pivots about its ground point (the butt swings the other way in the pit)
  o.rotation_euler = (lean[0], lean[1], 0.0)
  vol = abs(sum((o.data.vertices[t.vertices[0]].co.dot(o.data.vertices[t.vertices[1]].co.cross(o.data.vertices[t.vertices[2]].co))) for t in tri(o))) / 6.0
  mass = vol * RHO
  # planted depth and height as built (after cuts, smoothing and lean), not as planned
  Rm = o.rotation_euler.to_matrix(); zs = [(Rm @ v.co).z for v in o.data.vertices]; D = round(-min(zs), 2); H = max(zs)
  info = {'part': 'standing_stone', 'socketed': True, 'planted_m': D, 'height_m': round(H, 2), 'width_m': round(W, 2), 'thickness_m': round(T, 2),
          'stone': 'sandstone', 'density_kg_m3': RHO, 'mass_kg': round(mass), 'volume_m3': round(vol, 3),
          'means': {'haul': 'timber sledge on a greased track', 'haul_crew': int(math.ceil(mass / 100.0)),
                    'raise': 'tipped butt-first into a ramped pit, hauled upright with ropes and levers', 'raise_crew': int(math.ceil(mass / 150.0)),
                    'socket': 'packing stones at the turf and half way down, rammed earth'}}
  return o, info

def tri(o):
  o.data.calc_loop_triangles(); return o.data.loop_triangles

def outline(o, z, band=0.06):
  """2D convex outline of a stone's world section at height z (verts within band)"""
  M = o.matrix_world; P = [(M @ v.co) for v in o.data.vertices]; P = [(p.x, p.y) for p in P if abs(p.z - z) < band]
  return hull2(P)
def hull2(P):
  P = sorted(set((round(x, 4), round(y, 4)) for x, y in P))
  if len(P) < 3: return P
  def cr(o_, a, b): return (a[0] - o_[0]) * (b[1] - o_[1]) - (a[1] - o_[1]) * (b[0] - o_[0])
  lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]
def in_poly(H_, x, y, grow):
  """inside a convex polygon (ccw) grown by grow metres"""
  for i in range(len(H_)):
    (px, py), (qx, qy) = H_[i], H_[(i + 1) % len(H_)]; ex_, ey_ = qx - px, qy - py; L = math.hypot(ex_, ey_) or 1e-9
    if (ex_ * (y - py) - ey_ * (x - px)) / L < -grow: return False
  return True
def ray_hull(H_, c, d):
  """distance from c along unit d to the hull boundary (c inside)"""
  best = 0.0
  for i in range(len(H_)):
    p, q = Vector(H_[i]), Vector(H_[(i + 1) % len(H_)]); e = q - p
    den = d.x * (-e.y) - d.y * (-e.x)
    if abs(den) < 1e-9: continue
    w = p - c; t = (w.x * (-e.y) - w.y * (-e.x)) / den; s = (d.x * w.y - d.y * w.x) / den
    if t > 0 and -1e-6 <= s <= 1 + 1e-6: best = max(best, t)
  return best

def bvh_of(o):
  M = o.matrix_world; return BVHTree.FromPolygons([M @ v.co for v in o.data.vertices], [p.vertices[:] for p in o.data.polygons])
def inside(bvh, p):
  odd = 0
  for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 1, 0)), Vector((0, -1, 0)), Vector((0, 0, 1)), Vector((0, 0, -1))):
    n = 0; q = p.copy()
    for _ in range(30):
      h = bvh.ray_cast(q + d * 1e-5, d)
      if h[0] is None: break
      n += 1; q = h[0] + d * 1e-4
    odd += n % 2
  return odd >= 4

def blob(bm, size, rs, sd):
  """one field stone (packing): a flattened, lumpy icosphere; returns its verts"""
  r_ = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
  sx, sy, sz = size, size * rs.uniform(0.62, 0.85), size * rs.uniform(0.45, 0.62); rot = Matrix.Rotation(rs.uniform(0, 6.28), 3, 'Z') @ Matrix.Rotation(rs.uniform(-0.3, 0.3), 3, 'X')
  for v in r_['verts']:
    q = v.co.copy(); k = 1 + 0.16 * noise.noise(q * 3.1 + sd) + 0.06 * noise.noise(q * 8 + sd)
    v.co = rot @ Vector((q.x * sx * k, q.y * sy * k, q.z * sz * k))
  return r_['verts']

def pack_socket(o, info, rs):
  """packing stones wedged round the socket: a ring at the turf (tops show 2-8 cm) and a ring half way down"""
  st = bvh_of(o); D = info['planted_m']; bm = bmesh.new(); placed = []; sd = Vector((rs.uniform(0, 50), rs.uniform(0, 50), 3))
  Mw = o.matrix_world; cen = Mw @ Vector((0, 0, 0))
  def try_place(zc, H_, c2, a, size, tag):
    d2 = Vector((math.cos(a), math.sin(a))); r_out = ray_hull(H_, c2, d2)
    z = (zc - size * rs.uniform(0.18, 0.3)) if zc == 0 else zc + rs.uniform(-0.1, 0.1)
    vs = blob(bm, size, rs, sd + Vector((tag, zc, 0)))
    # wedge it: start clear of the stone, move in until it is 3-10 mm off the face
    ext = max((v.co.x * d2.x + v.co.y * d2.y) * -1 for v in vs)   # how far the blob reaches back toward the stone
    off = c2 + d2 * (r_out + ext + 0.04); base = [v.co.copy() for v in vs]
    def put(off_):
      for v, b0 in zip(vs, base): v.co = Vector((b0.x + off_.x, b0.y + off_.y, b0.z + z))
    def gap():
      g = 9.0
      for v in vs:
        if inside(st, v.co): return -1.0
        h = st.find_nearest(v.co)
        if h[0] is not None: g = min(g, h[3])
      return g
    ok = False
    for _ in range(40):
      put(off); g = gap()
      if g < 0: off = off + d2 * 0.01; continue
      if g <= 0.01: ok = True; break
      off = off - d2 * min(0.03, max(0.003, g - 0.006))
    put(off); g = gap()
    clash = any((Vector((off.x, off.y, z)) - Vector(p_)).length < (size + s_) * 0.5 for p_, s_ in placed)
    if not ok or g < 0.003 or clash:
      bmesh.ops.delete(bm, geom=list(vs), context='VERTS'); return False
    placed.append(((off.x, off.y, z), size)); return True
  tag = 0
  for zc, n, smin, smax in ((0.0, rs.randint(8, 11), 0.16, 0.3), (-D * 0.55, rs.randint(5, 6), 0.18, 0.3)):
    H_ = outline(o, zc if zc < 0 else -0.04)
    c2 = Vector((sum(p[0] for p in H_) / len(H_), sum(p[1] for p in H_) / len(H_)))
    a0 = rs.uniform(0, 6.28); got = []
    for k in range(n):
      a = a0 + 2 * math.pi * (k + rs.uniform(-0.2, 0.2)) / n; size = rs.uniform(smin, smax)
      for t_ in range(4):   # a stone that will not sit: try a smaller one, a little to the side
        tag += 1
        if try_place(zc, H_, c2, a + rs.uniform(-0.15, 0.15) * t_, size * 0.85 ** t_, tag): got.append(a); break
    if zc == 0:   # every side of the socket wedged at the turf, or the stone rocks
      have = {int(((a_ + math.pi / 4) % (2 * math.pi)) // (math.pi / 2)) for a_ in got}
      for q in range(4):
        if q in have: continue
        for t_ in range(8):
          tag += 1; a = q * math.pi / 2 + rs.uniform(-0.6, 0.6)
          if try_place(zc, H_, c2, a, rs.uniform(smin, smax) * 0.8, tag): break
  uvl = bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x * 2.5 + l.vert.co.z, l.vert.co.y * 2.5 - l.vert.co.z)
  po = mesh_obj('packing_' + o.name, bm, [PACK], root)
  po['tw'] = json.dumps({'part': 'packing', 'for': o.name, 'stones': len(placed)})
  return po, len(placed)

def place(o, xy, yaw):
  o.location = (xy[0], xy[1], 0.0); o.rotation_euler = (o.rotation_euler[0], o.rotation_euler[1], yaw)
  bpy.context.view_layer.update()

# ---- worn ground: bare trodden earth as a decal 4 mm above the turf, holes round stones and packing
def worn_decal(wear, extent, holes, name='worn_ground'):
  step = 0.1; n = int(2 * extent / step); bm = bmesh.new(); vid = {}
  def V(i, j):
    if (i, j) not in vid:
      x, y = -extent + i * step, -extent + j * step
      vid[(i, j)] = bm.verts.new((x + 0.02 * noise.noise(Vector((x * 3, y * 3, 2)) + S), y + 0.02 * noise.noise(Vector((x * 3, y * 3, 5)) + S), 0.004 + 0.002 * noise.noise(Vector((x * 2, y * 2, 9)) + S)))
    return vid[(i, j)]
  def hole(x, y):
    for h in holes:
      if h[0] == 'poly':
        if in_poly(h[1], x, y, h[2]): return True
      elif (x - h[0]) ** 2 + (y - h[1]) ** 2 < h[2] * h[2]: return True
    return False
  for i in range(n):
    for j in range(n):
      x, y = -extent + (i + 0.5) * step, -extent + (j + 0.5) * step
      w = wear(x, y) + 0.22 * noise.noise(Vector((x * 0.9, y * 0.9, 1)) + S) + 0.12 * noise.noise(Vector((x * 3.3, y * 3.3, 4)) + S)
      if w > 0.42 and not any(hole(x + dx, y + dy) for dx in (-step / 2, step / 2) for dy in (-step / 2, step / 2)):
        bm.faces.new((V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1)))
  # soften the stair-stepped grid edge: boundary verts slide toward their boundary neighbours (plan only)
  for _ in range(8):
    nb = {}
    for e in bm.edges:
      if e.is_boundary:
        a_, b_ = e.verts; nb.setdefault(a_, []).append(b_); nb.setdefault(b_, []).append(a_)
    mv = {v: sum((w.co for w in ws), Vector()) / len(ws) for v, ws in nb.items() if len(ws) == 2}
    for v, c_ in mv.items(): v.co.x = 0.5 * v.co.x + 0.5 * c_.x; v.co.y = 0.5 * v.co.y + 0.5 * c_.y
  uvl = bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 2.0, l.vert.co.y / 2.0)
  return mesh_obj(name, bm, [EARTH], root)

def hole_list(objs, extra=0.05):
  """the stone's own outline at the turf (convex hull of its section from just under the turf to knee height), grown by
  extra: the decal stops at the stone, it doesn't ring it with grass"""
  out = []
  for o in objs:
    M = o.matrix_world; P = [(p.x, p.y) for p in (M @ v.co for v in o.data.vertices) if -0.05 < p.z < 0.45]
    if len(P) >= 3: out.append(('poly', hull2(P), extra))
  return out
def pack_holes(po, extra=0.07):
  """one hole per packing stone that shows above the turf (islands by connectivity)"""
  bm = bmesh.new(); bm.from_mesh(po.data); out = []; seen = set(); M = po.matrix_world
  for v0 in bm.verts:
    if v0.index in seen: continue
    isl = []; stack = [v0]
    while stack:
      v = stack.pop()
      if v.index in seen: continue
      seen.add(v.index); isl.append(M @ v.co); stack += [e.other_vert(v) for e in v.link_edges]
    if max(p.z for p in isl) < 0: continue
    cx = sum(p.x for p in isl) / len(isl); cy = sum(p.y for p in isl) / len(isl)
    out.append((cx, cy, max(math.hypot(p.x - cx, p.y - cy) for p in isl) + extra))
  bm.free(); return out

def gauss(d, w): return math.exp(-(d / w) ** 2)
stones_tw = []; uses = []

if MODE == 'stone':
  # ---- the Watcher: one tall stone, broad face to the way people come (-y), a slight lean back from them
  H = round(rnd.uniform(3.0, 3.4), 2); W = round(rnd.uniform(1.15, 1.4), 2); T = round(rnd.uniform(0.62, 0.78), 2)
  o, info = stone('watcher', H, W, T, rnd, lean=(math.radians(rnd.uniform(1.0, 2.5)), math.radians(rnd.uniform(-1.5, 1.5))))
  place(o, (0.0, 0.0), rnd.uniform(-0.08, 0.08)); po, npk = pack_socket(o, info, rnd); info['packing'] = npk
  o['tw'] = json.dumps(info); stones_tw.append(dict(info, name=o.name, xy=[0.0, 0.0]))
  def wear(x, y):
    d = math.hypot(x, y); w = 0.9 * gauss(max(0, d - 0.9), 0.55) * (0.55 + 0.45 * max(0.0, -y / max(d, 1e-3)))
    if y < 0: w = max(w, 0.7 * gauss(x + 0.25 * math.sin(y * 0.6), 0.45) * gauss(max(0, -y - 4.5), 1.5))   # the path people walk up
    return w
  dec = worn_decal(wear, 6.0, hole_list([o], 0.1) + pack_holes(po))
  K.marker('use_touch', Vector((0, -T / 2 - 0.35, 1.3)), 'touch', {'face_normal': [0, -1, 0], 'note': 'hand-worn patch on the broad face'})
  K.marker('use_lean', Vector((0.0, -T / 2 - 0.25, 0.0)), 'lean', {'back_to': [0, 1, 0]})
  K.marker('use_watch', Vector((0, -2.5, 1.6)), 'watch', {'look_az': math.pi / 2, 'what': 'the crown of the stone against the sky; at the year-turn sunrise its shadow falls the other way'})
  root_tw = {'kind': 'monument', 'era': 'I', 'type': 'standing_stone', 'name': 'the Watcher', 'front_az': ENT_AZ,
             'planted_m': info['planted_m'], 'bedded_m': round(info['planted_m'] + 0.25, 2), 'stones': stones_tw,
             'worn': {'patch_r_m': 1.5, 'path_az': ENT_AZ, 'path_len_m': 5.0},
             'uses': [{'use': 'touch'}, {'use': 'lean'}, {'use': 'watch'}]}
else:
  # ---- the Turning Ring
  N = 11; R0 = rnd.uniform(7.2, 7.8); GAP = 2.2                             # clear passage between the portals
  tall = ENT_AZ + 0.0                                                     # ring bulges a little toward the far side
  def ring_r(a): return R0 * (1 + 0.055 * math.cos(a - (ENT_AZ + math.pi)))
  # angles: the passage centred on the entrance; the rest spaced evenly sunwise (counter-clockwise from above here =
  # sunwise for Veyra's southern-hemisphere camp is not assumed: the turn simply runs +angle) with a little jitter
  half = (GAP / 2 + 0.45) / R0                                            # portal centre half-angle (portal thickness ~0.6 m)
  a_first = ENT_AZ + half; a_last = ENT_AZ + 2 * math.pi - half
  angs = [a_first + (a_last - a_first) * k / (N - 1) for k in range(N)]
  angs = [a + (rnd.uniform(-0.035, 0.035) if 0 < k < N - 1 else 0) for k, a in enumerate(angs)]
  Hmin, Hmax = rnd.uniform(1.15, 1.3), rnd.uniform(2.65, 2.85)
  objs = []; pos = []
  for k, a in enumerate(angs):
    t = k / (N - 1); H = round(Hmin + (Hmax - Hmin) * t ** 1.15, 2)
    # low stones are broad and squat, the tall ones slimmer slabs; every one its own shape (as chosen field slabs are)
    W = round(H * (0.78 - 0.34 * t) * rnd.uniform(0.85, 1.15) * (1.1 if k in (0, N - 1) else 1.0), 2); T = round(W * rnd.uniform(0.42, 0.6), 2)
    portal = k in (0, N - 1)
    o, info = stone('stone_%02d' % (k + 1), H, W, T, rnd, lean=(math.radians(rnd.uniform(-2.5, 2.5)), math.radians(rnd.uniform(-2.0, 2.0))), touch_face=not portal or k == N - 1)
    r = ring_r(a); xy = (math.cos(a) * r, math.sin(a) * r)
    # broad face (-y local) to the centre; portals stand radially, broad faces flanking the passage
    yaw = (a + math.pi / 2) if not portal else (a + (0 if k == 0 else math.pi))
    yaw += rnd.uniform(-0.07, 0.07)
    place(o, xy, yaw); objs.append(o); pos.append(xy)
    info.update({'ring_index': k + 1, 'role': 'portal' if portal else 'ring', 'az': round(a, 3)}); stones_tw.append((o, info))
  packs = []
  for o, info in stones_tw:
    po, npk = pack_socket(o, info, rnd); info['packing'] = npk; o['tw'] = json.dumps(info); packs.append(po)
  stones_tw = [dict(i, name=o.name, xy=[round(o.location.x, 3), round(o.location.y, 3)]) for o, i in stones_tw]
  ex = Vector((math.cos(ENT_AZ), math.sin(ENT_AZ)))
  def wear(x, y):
    # trodden, not drawn: the walk round inside the stones comes and goes, the gathering place is a loose patch, the
    # way in fades out toward the camp, and people stand at the inner foot of each stone
    p = Vector((x, y)); d = p.length; a = math.atan2(y, x)
    w = 0.88 * gauss(d - (ring_r(a) - 1.2), 0.42) * (0.6 + 0.4 * noise.noise(Vector((math.cos(a) * 2.2, math.sin(a) * 2.2, 7)) + S))
    w = max(w, 0.68 * gauss(d, 1.6))
    along = p.dot(ex); across = abs(p.x * ex.y - p.y * ex.x)
    if along > 0: w = max(w, 0.85 * gauss(across + 0.25 * math.sin(along * 0.5), 0.5) * gauss(max(0, along - R0 - 2), 3.0))
    for (sx, sy) in pos:
      q = Vector((sx, sy)); w = max(w, 0.8 * gauss((p - q * (1 - 0.65 / q.length)).length, 0.5))
    return w + 0.12 * noise.noise(Vector((x * 2.6, y * 2.6, 3)) + S) + 0.06 * noise.noise(Vector((x * 7, y * 7, 8)) + S) - 0.1
  holes = hole_list(objs, 0.1)
  for po in packs: holes += pack_holes(po)
  worn_decal(wear, R0 + 6.5, holes)
  K.marker('use_gather', Vector((0, 0, 0)), 'gather', {'radius': 2.0, 'people': 60})
  K.marker('use_enter', Vector((ex.x * R0, ex.y * R0, 0)), 'enter', {'width': GAP, 'from_az': ENT_AZ})
  K.marker('use_walk', Vector((0, 0, 0)), 'walk', {'ring_r': round(R0 - 1.25, 2), 'sunwise': True})
  K.marker('use_watch', Vector((0, 0, 1.6)), 'watch', {'look_az': SUN_AZ, 'what': 'the year-turn sunrise over the Watcher, through the passage'})
  for o, i in zip(objs, stones_tw):
    if i['role'] == 'ring':
      c = o.location; n_ = -Vector((c.x, c.y, 0)).normalized()
      K.marker('use_touch_%02d' % i['ring_index'], c + n_ * (i['thickness_m'] / 2 + 0.35) + Vector((0, 0, 1.3)), 'touch', {'face_normal': [round(-n_.x, 3), round(-n_.y, 3), 0]})
  low = min((i for i in stones_tw if i['role'] == 'ring'), key=lambda i: i['height_m']); lo_o = bpy.data.objects[low['name']]
  n_ = -Vector((lo_o.location.x, lo_o.location.y, 0)).normalized()
  K.marker('use_lean', lo_o.location + n_ * (low['thickness_m'] / 2 + 0.25), 'lean', {'back_to': [round(-n_.x, 3), round(-n_.y, 3), 0]})
  K.marker('use_sit', lo_o.location + n_ * (low['thickness_m'] / 2 + 0.3), 'sit', {'height': 0.0, 'note': 'on the turf, back to the lowest stone'})
  root_tw = {'kind': 'monument', 'era': 'I', 'type': 'stone_circle', 'name': 'the Turning Ring', 'front_az': ENT_AZ,
             'ring': {'n': N, 'r0_m': round(R0, 2), 'bulge_az': round(ENT_AZ + math.pi, 3), 'passage_m': GAP, 'heights': 'climb sunwise from the left portal to the right portal'},
             'watcher': {'xy': [round(ex.x * (R0 + 12), 2), round(ex.y * (R0 + 12), 2)], 'model': 'standing_stone', 'why': 'its year-turn sunrise shadow runs in through the passage to the gathering place'},
             'year_turn_sunrise_az': round(SUN_AZ, 3),
             'planted_m': min(i['planted_m'] for i in stones_tw), 'bedded_m': round(max(i['planted_m'] for i in stones_tw) + 0.25, 2), 'stones': stones_tw,
             'worn': {'walk_r_m': round(R0 - 1.25, 2), 'walk_w_m': 1.0, 'gather_r_m': 1.9, 'path_az': ENT_AZ, 'path_w_m': 1.2},
             'uses': [{'use': u} for u in ('enter', 'walk', 'gather', 'watch', 'touch', 'lean', 'sit')]}
root_tw.update({'materials': ['rock_04', 'mossy_rock', 'rock_boulder_dry', 'brown_mud_dry'],
                'sources': 'Poly Haven CC0 scans; sizes, sockets and raising from excavated and experimentally raised standing stones; layout original to Turnwater',
                'mass_kg': sum(i['mass_kg'] for i in stones_tw)})
root['tw'] = json.dumps(root_tw)
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
print('STONES_DONE', MODE, OUT, json.dumps({'stones': len(stones_tw), 'planted_m': root_tw['planted_m'], 'mass_t': round(root_tw['mass_kg'] / 1000, 1),
      'heights': [i['height_m'] for i in stones_tw], 'packing': [i['packing'] for i in stones_tw]}))
