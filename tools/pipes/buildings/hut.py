# Buildings pipeline, era I: an enterable roundhouse (wattle-and-daub wall, conical reed thatch, one doorway with a
# hinged hurdle door), built from parts so it can be USED: the door is its own node pivoting on its hinge, the interior
# is real floor space with headroom, and the things inside (hearth, bed, store) are marked use points.
# Why parametric, not image-to-3D: image-to-3D returns one sealed shell (no interior, door fused to the wall).
# Proportions follow excavated/reconstructed roundhouses (5-8 m across, ~1.5 m walls, ~45 deg thatch, eave arched over the door).
#   python hut.py -- OUT.glb TEX_DIR [SEED] [DIAMETER_M]
# glTF extras: root {"tw": {"kind": "building", "enterable": true, ...}}, door {"tw": {"use": "door", "hinge": ...}},
# use points {"tw": {"use": "hearth"|"bed"|"store"|"sit"}}. qa/usable.py checks them.
import bpy, bmesh, sys, os, math, json, random, io, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import uvfix
from mathutils import Vector, Matrix, noise
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; DIAM = float(A[3]) if len(A) > 3 else 6.4
rnd = random.Random(SEED); os.makedirs(TEX, exist_ok=True)
R = DIAM / 2; T = 0.2; HW = float(os.environ.get('HUT_WALL', 1.95)) + rnd.uniform(-0.05, 0.1); PITCH = math.radians(rnd.uniform(40, 44)); OVER = float(os.environ.get('HUT_OVER', 0.65))   # owner gap sheet 12 Dec: walls read too low; reconstructions show ~1.8-2 m of daub under a 0.5-0.7 m eave
DW, DH = float(os.environ.get('DOOR_W', 1.0)), 1.8                       # doorway clear width / height (an adult walks in upright)
DOOR_AZ = -math.pi / 2                  # doorway faces -Y (towards the camera / camp centre by convention)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def ph(asset, res='1k'):
  """Poly Haven CC0 texture set -> local files (diffuse, normal GL, roughness)"""
  out = {}
  f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + asset, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  for k, key in (('d', 'Diffuse'), ('n', 'nor_gl'), ('r', 'Rough')):
    if key not in f: continue
    p = os.path.join(TEX, '%s_%s.jpg' % (asset, k)); out[k] = p
    if not os.path.exists(p):
      open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[key][res]['jpg']['url'], headers={'User-Agent': 'tidewright-pipeline'}), timeout=120).read())
  return out
def mat(name, asset, tint=None, breakup=False):
  # breakup: two samples of the scan at different scale/offset blended by low-frequency noise, so a tiled scan
  # (thatch courses, plaster) doesn't show its repeat as bands (same idea as the ground's texture bombing)
  t = ph(asset); m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  if breakup:
    tc = nt.nodes.new('ShaderNodeTexCoord'); m2 = nt.nodes.new('ShaderNodeMapping')
    m2.inputs['Scale'].default_value = (0.83, 0.79, 1); m2.inputs['Location'].default_value = (0.37, 0.61, 0); m2.inputs['Rotation'].default_value = (0, 0, 0.21)
    nt.links.new(tc.outputs['UV'], m2.inputs['Vector'])
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3
    nt.links.new(tc.outputs['UV'], nz.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeMapRange'); ramp.inputs['From Min'].default_value = 0.42; ramp.inputs['From Max'].default_value = 0.58
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Value'])
  for k, sock in (('d', 'Base Color'), ('r', 'Roughness'), ('n', None)):
    if k not in t: continue
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(t[k])
    if k != 'd': tx.image.colorspace_settings.name = 'Non-Color'
    out = tx.outputs['Color']
    if breakup:
      tx2 = nt.nodes.new('ShaderNodeTexImage'); tx2.image = tx.image; nt.links.new(m2.outputs['Vector'], tx2.inputs['Vector'])
      mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; nt.links.new(ramp.outputs['Result'], mx.inputs['Factor'])
      nt.links.new(tx.outputs['Color'], mx.inputs['A']); nt.links.new(tx2.outputs['Color'], mx.inputs['B']); out = mx.outputs['Result']
    if k == 'n':
      nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(out, nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
    else: nt.links.new(out, bs.inputs[sock])
  return m
def tint(m, rgb):
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import tintbake; return tintbake.bake(m, rgb)
def tint_node(m, rgb):
  nt = m.node_tree; bs = nt.nodes['Principled BSDF']; l = bs.inputs['Base Color'].links
  if not l: return m
  mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
  nt.links.new(l[0].from_socket, mix.inputs['A']); mix.inputs['B'].default_value = (*rgb, 1); nt.links.new(mix.outputs['Result'], bs.inputs['Base Color'])
  return m
# thatch = thatch_roof_angled, daub = rough_plaster_03: the longhouse's scans (realness -4.5 vs -11 with riet_01 + clay_plaster, build16-18)
M = {'daub': tint(mat('daub', 'rough_plaster_03', breakup=True), tuple(float(v) for v in os.environ.get('HUT_DAUB', '1.0,0.87,0.7').split(','))), 'thatch': tint(mat('thatch', 'thatch_roof_angled', breakup=True), (1.4, 1.3, 1.12)), 'wood': mat('wood', 'rough_wood'),   # thatch weathered grey-brown, as standing reconstructions are
     'floor': mat('floor', 'brown_mud_dry'), 'bark': mat('bark', 'bark_brown_01'),
     'thatch_old': tint(mat('thatch_old', 'thatch_roof_angled', breakup=True), (1.05, 0.98, 0.86)),
     'splash': tint(mat('splash', 'rough_plaster_03', breakup=True), (0.62, 0.52, 0.42))}

def obj(name, bm, material, parent=None):
  uvfix.fix_collapsed(bm)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.materials.append(material)
  o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
  if parent: o.parent = parent
  for p in me.polygons: p.use_smooth = True
  return o
def jitter(p, amp, f=1.3):
  return p + Vector((noise.noise(p * f + Vector((SEED, 0, 0))), noise.noise(p * f + Vector((0, SEED, 0))), 0)) * amp

root = bpy.data.objects.new('roundhouse', None); sc.collection.objects.link(root)

# ---- wall ring with a doorway gap (uv in metres / 2 so scans keep real scale)
# Daub is hand-smeared clay: the outer face is lumpy (low-frequency bulges + finger-scale ridges), splays out at the
# foot where it was packed and has weathered, and is never a turned cylinder (build11: smooth wall read as CG, z -13).
gap = (DW + 0.16) / R                    # door + posts
N = 320; NZ = 30; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
a0 = DOOR_AZ + gap / 2; span = 2 * math.pi - gap
RW = R + T - 0.005; patches = []   # wattle where the daub has fallen away (recessed into the wall)
for k in range(rnd.randint(1, 2)):   # build25 refs: daub mostly intact, small worn patches (4 big ones read as a ruin)
  for _ in range(30):
    ac = (DOOR_AZ + rnd.choice((-1, 1)) * rnd.uniform(0.55, 0.9)) if k == 0 else a0 + span * rnd.uniform(0.05, 0.95); wa = rnd.uniform(0.5, 1.1) / RW; z0 = rnd.uniform(0.2, 0.6); z1 = min(HW - 0.1, z0 + rnd.uniform(0.35, 0.7))   # first patch in the front quarter, where people look
    if all(abs(((ac - q[0] + math.pi) % (2 * math.pi)) - math.pi) > (wa + q[1]) / 2 + 0.1 for q in patches): break
  patches.append((ac, wa, z0, z1))
DAMP = float(os.environ.get('HUT_DAUB_AMP', '1'))   # hand-smeared daub relief scale
def daub_r(a, z):
  q = Vector((a * R * 0.9, z * 1.1, SEED)); q2 = Vector((a * R * 3.1, z * 3.4, SEED + 5)); q3 = Vector((a * R * 9, z * 7, SEED + 9))
  foot = 0.07 * max(0.0, 1 - z / 0.35) ** 2
  dent = 0.0
  for (ac_, wa_, z0_, z1_) in patches:                 # fallen-away daub: a ragged hollow down to the wattle
    da_ = abs(((a - ac_ + math.pi) % (2 * math.pi)) - math.pi) * R; hw_ = wa_ * RW / 2 + 0.06
    rag = 0.07 * noise.noise(Vector((a * 9, z * 9, SEED + 11)))
    if da_ < hw_ + rag and z0_ - 0.06 + rag < z < z1_ + 0.06 - rag: dent = max(dent, 0.075)
  return R + T - dent + (noise.noise(q) * 0.03 + noise.noise(q2) * 0.012 + noise.noise(q3) * 0.004) * DAMP + foot
prof = [('i', 0.0), ('i', None)] + [('o', None)] + [('o', HW * (1 - k / NZ) ** 1.15) for k in range(1, NZ + 1)]
ring = []
for i in range(N + 1):
  a = a0 + span * i / N; ztop = HW + noise.noise(Vector((a * 3, SEED, 0))) * 0.04
  col = []
  for side_, z in prof:
    z = ztop if z is None else min(z, ztop)
    rr = R + noise.noise(Vector((a * R * 1.3, z, SEED + 2))) * 0.015 if side_ == 'i' else daub_r(a, z)
    col.append(bm.verts.new(Vector((math.cos(a) * rr, math.sin(a) * rr, z))))
  ring.append((a, col))
NP = len(prof)
for i in range(N):
  (a1, c1), (a2, c2) = ring[i], ring[i + 1]
  for k in range(NP - 1):
    f = bm.faces.new((c1[k], c2[k], c2[k + 1], c1[k + 1]))
    for l in f.loops:
      co = l.vert.co; aa = math.atan2(co.y, co.x)
      l[uv].uv = (((aa - a0) % (2 * math.pi)) * R / 2, co.z / 2 + (0.5 if k == 1 else 0))
for (a, c), flip in ((ring[0], True), (ring[-1], False)):   # jambs
  f = bm.faces.new(c[::-1] if flip else c)
  for l in f.loops: l[uv].uv = (l.vert.co.x / 2 + l.vert.co.y / 2, l.vert.co.z / 2)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# rain splash: the foot of a daub wall is darker, muddier clay up to a ragged line ~0.25-0.45 m (every photographed
# roundhouse shows it); a second material on those faces so it survives glTF export
for f in bm.faces:
  c = f.calc_center_median(); aa = math.atan2(c.y, c.x)
  if math.hypot(c.x, c.y) > R + T * 0.5 and c.z < 0.3 + 0.12 * noise.noise(Vector((aa * 7, SEED, 4))) + 0.05 * noise.noise(Vector((aa * 31, SEED, 5))):
    f.material_index = 1
# daub weathering in vertex colour (glTF COLOR_0 multiplies base colour, so the game gets it; shader tricks are lost):
# owner gap sheet 12 Dec: 'no daub/plaster texture'. Real daub is mottled where each batch of clay dried differently,
# darker and damp under the eave drip line, rain-streaked down from the top, and grubby at hand/shoulder height by the door
WC = float(os.environ.get('HUT_WEATHER', '1'))
if WC > 0:
  col = bm.loops.layers.color.new('Col')
  for f in bm.faces:
    for l in f.loops:
      co = l.vert.co; a_ = math.atan2(co.y, co.x); z_ = co.z; ar = a_ * R
      mott = noise.noise(Vector((ar * 0.7, z_ * 0.9, SEED + 31))); batch = noise.noise(Vector((ar * 1.8, z_ * 2.2, SEED + 32)))
      k = 0.9 + 0.1 * mott + 0.06 * batch
      st = noise.noise(Vector((ar * 6.0, z_ * 0.35, SEED + 33))) + 0.5 * noise.noise(Vector((ar * 15.0, z_ * 0.8, SEED + 34)))
      if st > 0.25: k *= 1 - 0.16 * min(1.0, (st - 0.25) / 0.4) * max(0.0, (z_ - 0.3) / max(HW - 0.3, 0.1))   # rain streaks from the top
      k *= 1 - 0.12 * max(0.0, 1 - (HW - z_) / 0.35)                         # damp band under the eave
      dd = abs(((a_ - DOOR_AZ + math.pi) % (2 * math.pi)) - math.pi) * R
      if dd < 1.3 and 0.8 < z_ < 1.7: k *= 1 - 0.1 * (1 - dd / 1.3)       # handled by the door
      w = max(0.0, 1 - z_ / 0.7) ** 2                                       # warmer, earthier toward the foot
      l[col] = (k * (1 - 0.06 * w), k * (1 - 0.1 * w), k * (1 - 0.16 * w), 1.0)
walls = obj('walls', bm, M['daub'], root); walls.data.materials.append(M['splash'])
if WC > 0:
  for m_ in (M['daub'], M['splash']):
    nt = m_.node_tree; bs = nt.nodes['Principled BSDF']; lk = bs.inputs['Base Color'].links
    if not lk or any(n.type == 'VERTEX_COLOR' for n in nt.nodes): continue
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0; nt.links.new(lk[0].from_socket, mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])

# ---- woven wattle where the daub has fallen away (standing reconstructions all show some): hazel stakes with rods
# woven in and out between them, a little proud of the daub face
def tube(bm_, pts, r, uvl, seg=6):
  rows_ = []
  for i, p in enumerate(pts):
    t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = t.orthogonal().normalized(); b_ = t.cross(a_)
    rows_.append([bm_.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
  L_ = 0.0
  for i in range(len(rows_) - 1):
    d_ = (pts[i + 1] - pts[i]).length
    for k in range(seg):
      f = bm_.faces.new((rows_[i][k], rows_[i][(k + 1) % seg], rows_[i + 1][(k + 1) % seg], rows_[i + 1][k]))
      for l, (u_, v_) in zip(f.loops, ((k, L_), (k + 1, L_), (k + 1, L_ + d_), (k, L_ + d_))): l[uvl].uv = (u_ / seg * 2 * math.pi * r / 0.3, v_ / 0.3)
    L_ += d_
bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new('UVMap')
for (ac, wa, z0, z1) in patches:
  ns = max(2, int(wa * RW / 0.24)); stakes = [ac - wa / 2 + wa * i / ns for i in range(ns + 1)]
  for sa in stakes:
    tube(bmw, [Vector((math.cos(sa) * RW, math.sin(sa) * RW, z)) for z in (z0 - 0.05, z1 + 0.05)], 0.018, uvw)
  lv = 0; z = z0
  while z < z1:
    pts = []
    for i in range(ns * 4 + 1):
      a_ = ac - wa / 2 + wa * i / (ns * 4); ph_ = math.pi * (a_ - stakes[0]) / (wa / ns) + lv * math.pi
      rr = RW + 0.018 * math.sin(ph_); pts.append(Vector((math.cos(a_) * rr, math.sin(a_) * rr, z + 0.004 * math.sin(a_ * 40 + lv))))
    tube(bmw, pts, rnd.uniform(0.009, 0.014), uvw, 5); z += rnd.uniform(0.035, 0.05); lv += 1
if patches: obj('wattle', bmw, M['bark'], root)
else: bmw.free()

# ---- roof: thick cone, eaves overhang the wall, inner surface visible from inside
RE = R + T + OVER; zE = HW - float(os.environ.get('HUT_EAVE_DROP', 0.08));   # build25 refs: eave ~1.4 m, daub wall visible under it (at -0.45 the roof hid the walls and read as a cone on the grass)
#   # broad, low eaves like reconstructed roundhouses (photo bar 10 Dec: ours read small-roofed)
# no porch (real reconstructions have none): the eave arches up over the doorway instead
def door_lift(a, t):
  da = abs((a - DOOR_AZ + math.pi) % (2 * math.pi) - math.pi); w = max(0.0, 1 - da * RE / 1.7)
  return (DH + 0.35 - zE) * (w * w * (3 - 2 * w)) * max(0.0, 1 - t * 2.5)
zA = zE + RE * math.tan(PITCH); TH = 0.45
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); S = int(os.environ.get('HUT_S', 96)); rows = int(os.environ.get('HUT_ROWS', 56))
COURSE = float(os.environ.get('HUT_COURSE', 0.06)); STREAK = os.environ.get('HUT_STREAK', '1') == '1'   # lab toggles (hut_lab.sh)
def cone(off, inner):
  vs = []
  for j in range(rows + 1):
    t = j / rows; rr = RE * (1 - t) ** 0.9 + 0.05
    row = []
    for i in range(S):
      a = 2 * math.pi * i / S; z = zE + (zA - zE) * t - off * min(1.0, 0.2 + 4 * t) + door_lift(a, t) + 0.2 * math.sin(math.pi * t) * (1 + 0.3 * noise.noise(Vector((a * 2, SEED, 8))))   # thatch tapers at the eave; layered thatch bellies out (real roofs read convex, a straight or sagging cone reads as a CG cone)
      p = Vector((math.cos(a) * rr, math.sin(a) * rr, z))
      if not inner:
        p = p + Vector((math.cos(a), math.sin(a), 0)) * noise.noise(Vector((a * 4, t * 3, SEED))) * 0.06
        # thatch courses: each ~0.35 m band of bundles laps over the one below (sawtooth along the slope, ragged butts)
        sl = t * RE / math.cos(PITCH); fr = (sl / 0.35 + 0.3 * noise.noise(Vector((a * 11, SEED, 3)))) % 1.0
        nrm = Vector((math.cos(a) * math.sin(PITCH), math.sin(a) * math.sin(PITCH), math.cos(PITCH)))
        p = p + nrm * COURSE * (1 - fr) * (1 - t) ** 0.3
      if j == 0: p.z += noise.noise(Vector((a * 9, SEED, 1))) * 0.09; p = p * (1 + noise.noise(Vector((a * 13, SEED, 2))) * 0.02)   # ragged eave
      row.append(bm.verts.new(p))
    vs.append(row)
  return vs
outer = cone(0, False); inner = cone(TH, True)
slope = RE / math.cos(PITCH)
PORCH_HW = 1.0                           # porch half-width
def porch_cut(i, j):
  a = 2 * math.pi * (i + 0.5) / S; da = abs((a - DOOR_AZ + math.pi) % (2 * math.pi) - math.pi)
  return False                           # porch removed: nothing cut
for vs, flip in ((outer, False), (inner, True)):
  for j in range(rows):
    for i in range(S):
      if porch_cut(i, j): continue
      q = (vs[j][i], vs[j][(i + 1) % S], vs[j + 1][(i + 1) % S], vs[j + 1][i]); f = bm.faces.new(q[::-1] if flip else q)
      if not flip:   # weathering: darker rain streaks down the slope and a darker, greener lower skirt (faces -> 2nd material)
        a_ = 2 * math.pi * (i + 0.5) / S; t_ = (j + 0.5) / rows
        streak = noise.noise(Vector((a_ * 14, t_ * 1.2, SEED + 21))) + 0.5 * noise.noise(Vector((a_ * 37, t_ * 3, SEED + 22)))
        if STREAK and streak > 0.35 - 0.5 * (1 - t_) ** 2: f.material_index = 1
      for l, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        l[uv].uv = ((i + di) / S * 2 * math.pi * RE / 1.6, (j + dj) / rows * slope / 1.6)
for i in range(S):                       # eave edge: the thatch thickness seen from below
  if porch_cut(i, 0): continue
  f = bm.faces.new((outer[0][(i + 1) % S], outer[0][i], inner[0][i], inner[0][(i + 1) % S]))
  for l, uu in zip(f.loops, ((1, 0), (0, 0), (0, 0.15), (1, 0.15))): l[uv].uv = ((i + uu[0]) / S * 2 * math.pi * RE / 2, uu[1])
roof = obj('roof', bm, M['thatch'], root); roof.data.materials.append(M['thatch_old'])
if os.environ.get('STRAW', '1') == '1':   # loose stalks + ragged eave butts (photo bar detail z -2.3, build25)
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import straw; bpy.context.view_layer.update(); straw.add(roof, M['thatch'], SEED, eave_len=1.0)

# ---- door frame: two posts + lintel (barked poles)
def pole(p0, p1, r, name, material):
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); d = (p1 - p0); L = d.length; seg = 10
  q = d.to_track_quat('Z', 'Y')
  rows_ = []
  for zz in (0, L):
    rows_.append([bm.verts.new(p0 + q @ Vector((math.cos(2 * math.pi * k / seg) * r * rnd.uniform(0.92, 1.06), math.sin(2 * math.pi * k / seg) * r, zz))) for k in range(seg)])
  for k in range(seg):
    f = bm.faces.new((rows_[0][k], rows_[0][(k + 1) % seg], rows_[1][(k + 1) % seg], rows_[1][k]))
    for l, (a, b) in zip(f.loops, ((k, 0), (k + 1, 0), (k + 1, L), (k, L))): l[uv].uv = (a / seg * 2 * math.pi * r * 2, b / 2)
  for cap in (bm.faces.new(rows_[1]), bm.faces.new(rows_[0][::-1])):   # end grain: planar UV at the same scale (unset caps sat at uv 0 = glb_audit uvstretch)
    for l in cap.loops: lc = q.inverted() @ (l.vert.co - p0); l[uv].uv = (lc.x * 2, lc.y * 2)
  return obj(name, bm, material, root)
dirv = Vector((math.cos(DOOR_AZ), math.sin(DOOR_AZ), 0)); side = Vector((-dirv.y, dirv.x, 0))
mid = dirv * (R + T / 2)
pL = mid + side * (DW / 2 + 0.08); pR = mid - side * (DW / 2 + 0.08)
pole(pL, pL + Vector((0, 0, DH + 0.15)), 0.08, 'door_post_l', M['bark'])
pole(pR, pR + Vector((0, 0, DH + 0.15)), 0.08, 'door_post_r', M['bark'])
pole(pL + Vector((0, 0, DH + 0.1)) + side * 0.12, pR + Vector((0, 0, DH + 0.1)) - side * 0.12, 0.07, 'lintel', M['bark'])

# ---- door: woven hurdle on its own node, origin ON the hinge line (left post), opens inward
door = bpy.data.objects.new('door', None); sc.collection.objects.link(door); door.parent = root
hinge = pL - side * 0.115 - dirv * 0.02   # 0.09 put the leaf 10 mm into door_post_l from 55 deg open (walk_check, 12 Dec): post r 0.08 + leaf half-thickness 0.025 + 10 mm
door.location = hinge
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); W_ = DW - 0.05; H_ = DH - 0.05; t_ = 0.05   # hinge moved 25 mm across: leaf 30 mm narrower, 15 mm clear of the far post
bmesh.ops.create_cube(bm, size=1.0)
for v in bm.verts: v.co = Vector(((v.co.x + 0.5) * W_, v.co.y * t_, (v.co.z + 0.5) * H_ + 0.02))
for f in bm.faces:
  for l in f.loops: l[uv].uv = (l.vert.co.x / 1.0, l.vert.co.z / 1.0)
panel = obj('door_panel', bm, M['wood'])
panel.parent = door
# panel local +X runs from the hinge across the opening: align with -side
door.rotation_euler = (0, 0, math.atan2(-side.y, -side.x))
door['tw'] = json.dumps({'use': 'door', 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': -100, 'width': DW, 'height': DH,
                         'opens': 'inward', 'mass_kg': 9.0, 'material': 'hazel hurdle'})

# ---- floor (beaten earth), interior things
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
bmesh.ops.create_circle(bm, cap_ends=True, segments=48, radius=R - 0.01)
for f in bm.faces:
  for l in f.loops: l[uv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
for v in bm.verts: v.co.z = 0.005
obj('floor', bm, M['floor'], root)
# trodden earth outside the doorway (every photographed roundhouse has a bare path where people walk in). Owner gap
# sheet 12 Dec: 'no worn path'. The old round decal read as a rug: this is a strip worn down the walking line, widest
# at the door, with a ragged multi-scale edge (grass creeps in), split into a fan so its colour can fade at the rim
# (vertex colour: packed, darker earth in the middle, paler crumbly soil at the edge). tw_ground: rendered, not framed.
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); pc = bm.loops.layers.color.new('Col')
PL = float(os.environ.get('HUT_PATH_LEN', 4.2)) + rnd.uniform(-0.4, 0.6); NA = 160; s0 = R + T - 0.05
bend = rnd.uniform(-0.25, 0.25)
def axis_pt(t):   # t in 0..1 along the path, gently curving away
  return dirv * (s0 + PL * t) + side * (bend * t * t * PL * 0.3)
def half_w(t, sgn, k):
  e = noise.noise(Vector((t * 5, sgn * 3, SEED + 41))) * 0.16 + noise.noise(Vector((t * 17, sgn * 3, SEED + 42))) * 0.07 + noise.noise(Vector((k * 0.9, SEED, 43))) * 0.04
  return (0.95 - 0.35 * t) * (1 + e)
NT = 40; rows_ = []
for i in range(NT + 1):
  t = i / NT; ce = axis_pt(t); row = []
  for jx in range(-3, 4):
    u_ = jx / 3.0; w_ = half_w(t, 1 if u_ >= 0 else -1, i * 7 + jx) * abs(u_)
    end = max(0.0, (t - 0.8) / 0.2)           # the far end frays out into the grass
    w_ *= 1 - 0.7 * end ** 1.5
    p = ce + side * (w_ if u_ >= 0 else -w_); p.z = 0.004 + 0.002 * (1 - abs(u_))
    row.append((bm.verts.new(p), abs(u_), t))
  rows_.append(row)
for i in range(NT):
  for jx in range(6):
    a_, b_, c_, d_ = rows_[i][jx], rows_[i][jx + 1], rows_[i + 1][jx + 1], rows_[i + 1][jx]
    f = bm.faces.new((a_[0], b_[0], c_[0], d_[0]))
    for l, q in zip(f.loops, (a_, b_, c_, d_)):
      l[uv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
      m_ = noise.noise(l.vert.co * 1.7 + Vector((SEED, 0, 0)))
      k = (0.8 + 0.12 * q[1] ** 2 + 0.06 * m_) * (1 + 0.08 * q[2])   # middle packed darker, rim and far end paler/drier
      l[pc] = (k, k * 0.98, k * 0.95, 1.0)
if os.environ.get('HUT_PATH', '1') == '1':
  pm = tint(mat('path', 'brown_mud_dry'), (0.9, 0.84, 0.76)); nt = pm.node_tree; bs = nt.nodes['Principled BSDF']; lk = bs.inputs['Base Color'].links
  if lk:
    ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    mx.inputs['Factor'].default_value = 1.0; nt.links.new(lk[0].from_socket, mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
  po = obj('path', bm, pm, root); po['tw_ground'] = 1
else: bm.free()
def marker(name, p, use, extra=None):
  e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.parent = root; e.location = p
  d = {'use': use}; d.update(extra or {}); e['tw'] = json.dumps(d); return e
# hearth: ring of stones at the centre
stones = bmesh.new()
for k in range(11):
  a = 2 * math.pi * k / 11; c = Vector((math.cos(a) * 0.45, math.sin(a) * 0.45, 0.06))
  r_ = bmesh.ops.create_icosphere(stones, subdivisions=2, radius=0.1 * rnd.uniform(0.8, 1.2))
  for v in r_['verts']: v.co = c + Vector((v.co.x * 1.2, v.co.y, v.co.z * 0.7)) + Vector((noise.noise(v.co * 9) * 0.02, 0, 0))
uvs = stones.loops.layers.uv.new('UVMap')
for f in stones.faces:
  for l in f.loops: l[uvs].uv = (l.vert.co.x * 3, l.vert.co.y * 3 + l.vert.co.z * 3)
obj('hearth_stones', stones, M['bark'] if False else mat('stone', 'rock_05'), root)
marker('use_hearth', Vector((0, 0, 0.05)), 'hearth', {'radius': 0.45})
# bed: low plank platform against the back wall
bdir = -dirv; bp = bdir * (R - 0.75)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); bmesh.ops.create_cube(bm, size=1.0)
ang = math.atan2(bdir.y, bdir.x)
for v in bm.verts: v.co = Matrix.Rotation(ang + math.pi / 2, 3, 'Z') @ Vector((v.co.x * 1.9, v.co.y * 0.9, (v.co.z + 0.5) * 0.35)) + bp
for f in bm.faces:
  for l in f.loops: l[uv].uv = (l.vert.co.x + l.vert.co.z, l.vert.co.y + l.vert.co.z)
obj('bed', bm, M['wood'], root)
marker('use_bed', bp + Vector((0, 0, 0.36)), 'bed', {'length': 1.9, 'width': 0.9})
sdir = Vector((math.cos(DOOR_AZ + 2.2), math.sin(DOOR_AZ + 2.2), 0))
marker('use_store', sdir * (R - 0.5), 'store', {'capacity_l': 60})
marker('use_sit', Vector((0, 0, 0)) + side * 1.2, 'sit', {'height': 0.0})

# ---- construction form (b3 building-form, 15 Dec; form.py, each part its own FORM_* flag, FORM=0 = the old build):
# soil banked at the wall foot with the eave's drip line and grass at the rim, a hewn doorway with a projecting lintel
# and a threshold stone worn hollow, wall plate and rafter tails under the eave, a bench, woodpile, jar and block
import form as FM
if any(FM.on(k) for k in ('FORM_GROUND', 'FORM_DOOR', 'FORM_EAVES', 'FORM_CLUTTER')):
  FMM = {'soil': FM.vc_mat(tint(mat('soil', 'brown_mud_02'), (0.95, 0.88, 0.78))), 'grass': FM.vc_mat(FM.flat_mat('grass_blades', (0.31, 0.36, 0.15), 0.75)),
         'stone': mat('step_stone', 'rock_face_03'), 'wood': M['wood'], 'bark': M['bark'], 'clay': tint(mat('clay_jar', 'brown_mud_02'), (1.3, 0.92, 0.66))}
  F = FM.Form(obj, FMM, root, SEED); RO = R + T; tan_ = lambda a: Vector((-math.sin(a), math.cos(a), 0)); rad_ = lambda a: Vector((math.cos(a), math.sin(a), 0))
  def dang(a): return (a - DOOR_AZ + math.pi) % (2 * math.pi) - math.pi
  KEEP = []   # (centre, radius) clear of grass: clutter
  if FM.on('FORM_CLUTTER'):
    ab = DOOR_AZ + 0.62; F.bench(rad_(ab) * (RO + 0.33), tan_(ab)); KEEP.append((rad_(ab) * (RO + 0.33), 0.9))
    aw = DOOR_AZ - 0.9; F.woodpile(rad_(aw) * (RO + 0.3), tan_(aw), length=1.3, rows=5); KEEP.append((rad_(aw) * (RO + 0.3), 0.85))
    aj = DOOR_AZ - 0.43; F.jar(rad_(aj) * (RO + 0.3)); KEEP.append((rad_(aj) * (RO + 0.3), 0.35))
    ak = DOOR_AZ + 1.3; F.block(rad_(ak) * (RO + 1.55)); KEEP.append((rad_(ak) * (RO + 1.55), 0.4))
  if FM.on('FORM_DOOR'):   # the round-pole posts and lintel above were built (the seed's random stream stays the same) and go now
    for nm in ('door_post_l', 'door_post_r', 'lintel'):
      o_ = bpy.data.objects.get(nm); me_ = o_.data; bpy.data.objects.remove(o_); bpy.data.meshes.remove(me_)
    F.doorway(mid, dirv, side, DW, DH, T); F.hurdle(panel, DW - 0.05, DH - 0.05, 0.05, mat=M['bark'])
  if FM.on('FORM_EAVES'):
    NR = int(2 * math.pi * (R + T / 2) / 0.55); g2 = gap / 2 + 0.06
    runs = [(rad_(DOOR_AZ + g2 + (2 * math.pi - 2 * g2) * (i + 0.5) / NR) * (R + T / 2), rad_(DOOR_AZ + g2 + (2 * math.pi - 2 * g2) * (i + 0.5) / NR)) for i in range(NR)]
    ring_ = [rad_(DOOR_AZ + g2 + (2 * math.pi - 2 * g2) * k / 96) * (R + T / 2) + Vector((0, 0, HW + 0.03)) for k in range(97)]
    print('FORM rafters', F.rafters(roof, runs, plate=[(ring_, 0.065)]))
  if FM.on('FORM_GROUND'):
    NS = 120; smp = [(rad_(2 * math.pi * i / NS) * RO, rad_(2 * math.pi * i / NS)) for i in range(NS)]
    W_ = F.skirt(smp, width=(0.75, 1.05), bank=0.06, drip=OVER + 0.04, flatten=lambda p: math.exp(-(dang(math.atan2(p.y, p.x)) / 0.32) ** 2))
    def avoid(q):
      al = q.dot(dirv) - RO; lat = abs(q.dot(side))
      if -0.3 < al < PL + 0.6 and lat < 1.15: return True
      return any((q - c_).length < r_ for c_, r_ in KEEP)
    F.tufts(F.rim_spots(smp, W_, avoid))
root['tw'] = json.dumps({'kind': 'building', 'bedded_m': 0.03, 'era': 'I', 'type': 'roundhouse', 'enterable': True, 'diameter_m': DIAM, 'front_az': DOOR_AZ,
                         'wall_h': round(HW, 2), 'ridge_h': round(zA, 2), 'door_width': DW, 'door_height': DH,
                         'interior_floor_z': 0.0, 'materials': ['clay_plaster', 'riet_01', 'rough_wood', 'brown_mud_dry', 'bark_brown_01', 'rock_05'],
                         'sources': 'Poly Haven CC0 scans; proportions from excavated/reconstructed roundhouses'})
for o in sc.objects: o.select_set(True)
# bmesh colour layers come out with NO active colour attribute; export_vertex_color='ACTIVE' then writes a white COLOR_0
# and our weathering as COLOR_1, which every importer ignores (13 Dec: all building weathering was invisible since 12 Dec)
for _o in bpy.data.objects:
  if _o.type == 'MESH' and len(_o.data.color_attributes) and not _o.data.color_attributes.active_color:
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
print('HUT_DONE', OUT, json.dumps({'R': R, 'wall_h': HW, 'ridge': zA}))
