# offering_stone, era I rebuild (factory review 22 Dec, BLOCK: a squared quarried box, a wheel-thrown terracotta
# flowerpot with a flat white disc of milk, a blurred mosaic texture, a flat leaf sticker). Same CPU method as
# props/era1_stone.py (whose helpers it imports): high-res procedural mesh with colour/roughness per vertex + scan
# bump -> decimated low mesh -> Cycles CPU bake (colour x AO, roughness, tangent normal) -> glb (webp + meshopt).
#   stone   : a natural field boulder (glacial erratic) ~1.0 x 0.6 m, 0.63 m high: lumpy rounded form from a deformed
#             ellipsoid (no straight edges, no flat faces but a slightly flattened, gently tilted top), bedded 4 cm,
#             rock_boulder_dry + rock_face scan colour/displacement tri-planar (one continuous material, no box
#             projection seams), grey-green lichen rosettes, earth at the foot; a pecked CUPMARK hollow on the top
#             holds the barley offering; faded red-ochre finger strokes and dots on the front face (toward the kneeler)
#   cup     : hand-pinched clay cup (uneven wall and rim, thumb dents, rounded base, smudged dark fire clouds), milk
#             surface 1.6 cm below the rim with a meniscus, matte off-white, not a blown flat disc
#   feather : a small bundle of three barred brown raptor feathers bound with a rawhide thong, lying on the top
# Keeps the shipped node layout: offering_stone root (tw), block LOD0-2, content nodes offering_grain (barley) and
# offering_milk (cup) with their LODs and use_take, markers use_place / use_place_top / use_pray.
#   python3 era1_offering.py OUT_DIR       (system python, bpy 5.x; PH_DIR with the Poly Haven 2k scans, default /tmp/ph1)
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import era1_stone as ES
from era1_stone import fbm, vnoise, triplanar, mk_obj, vattr, verts_np, normals_np, set_verts, activate, remesh, smooth_verts, hi_mat, make_low, uv_unwrap, bake, game_mat, tag_part, split_parts

OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
def vn1(p, s): return float(vnoise(np.asarray(p, np.float64)[None], s)[0])
ES.reset(); seed = 31; rnd = np.random.default_rng(seed)
diff = ES.load_tex('rock_surface', 'Diffuse'); disp = ES.load_tex('rock_surface', 'Displacement', lin=False)[..., 0]
diff2 = ES.load_tex('rock_boulder_dry', 'Diffuse')
TOPZ = 0.63; CUP = np.array([-0.06, 0.03])          # cupmark centre on the top
CUPP = np.array([0.30, -0.06])                      # where the clay cup stands

# ------------------------------------------------------------------ boulder high mesh
bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1.0)
me = bpy.data.meshes.new('stone_hi'); bm.to_mesh(me); bm.free(); st = bpy.data.objects.new('stone_hi', me); bpy.context.scene.collection.objects.link(st)
D = verts_np(st); D /= np.linalg.norm(D, axis=1, keepdims=True)
lump = fbm(D * 1.0 + 3.1, 1.3, 3, seed) * 0.13 + fbm(D + 7.7, 3.2, 2, seed + 1) * 0.035
P = D * (1 + lump)[:, None]
for cn, off in ((np.array([0.3, -0.9, 0.2]), 0.80), (np.array([-0.8, 0.2, 0.3]), 0.78), (np.array([0.7, 0.6, 0.1]), 0.82), (np.array([-0.2, 0.9, -0.1]), 0.84), (np.array([0.95, -0.1, -0.3]), 0.8)):
  cn = cn / np.linalg.norm(cn); dpl = P @ cn - off; P = P - cn[None] * (np.clip(dpl, 0, None) * 0.85)[:, None]   # broken, weathered faces: a split field boulder
P = P * np.array([0.56, 0.34, 0.46])
P[:, 0] += 0.05 * P[:, 2]                              # leans a little (not a squared block)
P[:, 2] += 0.22                                        # bedded low: the ground cuts the body wide, it sits on a broad base
# flatten the top softly into a gently tilted face (the offering ledge), keep it rounded at the shoulders
tilt = TOPZ - 0.025 * (P[:, 0] / 0.5) + 0.015 * (P[:, 1] / 0.3)
over = P[:, 2] - tilt; soft = 0.05
P[:, 2] = np.where(over > -soft, tilt - soft + soft * np.tanh((over + soft) / soft) * 0.6, P[:, 2])
P[:, 2] = np.maximum(P[:, 2], -0.04)                   # bedded: the hidden base is flat 4 cm below ground
set_verts(st, P); remesh(st, 0.0055)
P = verts_np(st); N = normals_np(st)
# scan displacement (tri-planar, one continuous material), pits; less on the worn top
dd = triplanar(disp[..., None], P, N, 0.55)[:, 0]; pit = np.clip(-fbm(P, 60, 2, seed + 4), 0, 1) ** 1.6
up = np.clip(N[:, 2], 0, 1)
amp = (0.009 * (dd - 0.5) - 0.0025 * pit) * (1 - 0.5 * up) * (P[:, 2] > -0.035)
P = P + N * amp[:, None]
# the cupmark: a pecked hollow 15 cm across, 3.6 cm deep, with a slightly raised pecked rim
dc = np.hypot(P[:, 0] - CUP[0], P[:, 1] - CUP[1]); topm = (N[:, 2] > 0.5) & (P[:, 2] > TOPZ - 0.12)
cupd = 0.026 * np.clip(1 - (dc / 0.075) ** 2, 0, 1) ** 1.1
P[:, 2] -= cupd * topm
P[:, 2] += 0.002 * np.exp(-((dc - 0.085) / 0.012) ** 2) * topm
set_verts(st, P); smooth_verts(st, 2, mask=np.clip(1 - dc / 0.1, 0, 1) * topm, fac=0.5)
P = verts_np(st); N = normals_np(st)
# colour: grey-brown boulder (two scans mixed by low noise), lichen rosettes, earth stain at the foot
c1 = triplanar(diff, P, N, 0.6); c2 = triplanar(diff2, P, N, 0.7)
mix = np.clip(fbm(P, 2.2, 3, seed + 6) * 1.6 + 0.5, 0, 1)[:, None]
col = c1 * (1 - mix) + c2 * mix; g = col.mean(1, keepdims=True); col = g * 0.4 + col * 0.6; col = col * 0.78
lich = np.clip(fbm(P, 9, 3, seed + 7) * 2.6 - 0.55, 0, 1) * np.clip(N[:, 2] + 0.3, 0, 1) * (P[:, 2] > 0.15)
col = col * (1 - 0.6 * lich[:, None]) + np.array((0.33, 0.35, 0.28))[None] * 0.6 * lich[:, None]
lich2 = np.clip(fbm(P + 5, 22, 2, seed + 8) * 3 - 1.4, 0, 1) * (N[:, 2] > -0.2)
col = col * (1 - 0.25 * lich2[:, None]) + np.array((0.3, 0.24, 0.13))[None] * 0.25 * lich2[:, None]
foot = np.clip(1 - (P[:, 2] + 0.04) / 0.12, 0, 1)[:, None]
col = col * (1 - 0.5 * foot) + np.array((0.075, 0.06, 0.045))[None] * 0.5 * foot
inc = np.clip(1 - dc / 0.08, 0, 1) * topm                            # pecked cup: fresher, lighter grains, a little sooty-greasy at the bottom
col = col * (1 + 0.35 * inc[:, None] * np.clip(fbm(P, 120, 2, seed + 9) + 0.6, 0, 1)[:, None])
# red ochre on the front face (-y, toward the kneeling place): finger strokes and a row of finger dots, faded
def hand(u, v, cx, cz, s, ang):
  """mask of a hand print (palm + 5 fingers) in the (u = x, v = z) plane"""
  ca, sa = math.cos(ang), math.sin(ang); x = ((u - cx) * ca + (v - cz) * sa) / s; y = (-(u - cx) * sa + (v - cz) * ca) / s
  m = np.clip(1 - ((x / 0.045) ** 2 + ((y + 0.01) / 0.05) ** 2), 0, 1)
  for fx, fy, fl, fa in ((-0.036, 0.055, 0.045, 0.35), (-0.015, 0.075, 0.055, 0.08), (0.006, 0.08, 0.06, 0.0), (0.026, 0.072, 0.052, -0.1), (0.045, 0.045, 0.04, -0.6)):
    if fa == 0.35: fx, fy, fl, fa = (-0.05, 0.0, 0.04, 1.0)          # thumb out to the side
    c, s_ = math.cos(fa), math.sin(fa); px = (x - fx) * c + (y - fy) * s_ * -1 * 0; px = (x - fx) * c - (y - fy) * s_; py = (x - fx) * s_ + (y - fy) * c
    m = np.maximum(m, np.clip(1 - ((px / 0.0095) ** 2 + (py / fl) ** 2), 0, 1))
  return np.clip(m * 4, 0, 1)
front = np.clip(-N[:, 1] - 0.35, 0, 1) / 0.65
# three-finger strokes drawn down the face (two groups) and a row of finger dots under them, as fingers dipped in ochre leave
och = np.zeros(len(P))
for gx, gz, ln, tl in ((-0.2, 0.42, 0.13, 0.12), (0.06, 0.45, 0.15, -0.08)):
  for f in range(3):
    x0 = gx + f * 0.028; t_ = np.clip((gz - P[:, 2]) / ln, 0, 1); xc = x0 + tl * (gz - P[:, 2])
    w_ = 0.0085 * (1 - 0.5 * t_)
    och = np.maximum(och, np.clip(1 - np.abs(P[:, 0] - xc) / w_, 0, 1) * ((P[:, 2] < gz) & (P[:, 2] > gz - ln)) * (1 - 0.6 * t_) * front * 2)
for k, x_ in enumerate(np.linspace(-0.22, 0.14, 6)):
  och = np.maximum(och, np.clip(1 - np.hypot(P[:, 0] - x_, P[:, 2] - (0.25 + 0.012 * math.sin(k * 2))) / 0.012, 0, 1) * 2.5 * front)
och = np.clip(och, 0, 1) * np.clip(0.55 + 0.6 * fbm(P, 40, 3, seed + 12), 0, 1) * (1 - lich)
ochre = np.array((0.2, 0.075, 0.045))
col = col * (1 - 0.7 * och[:, None]) + ochre[None] * 0.7 * och[:, None]
rough = 0.88 - 0.06 * inc + 0.05 * fbm(P, 30, 2, seed + 10) - 0.04 * och
IMG = os.path.join(ES.PH, 'rock_surface_Diffuse.jpg'); DSP = os.path.join(ES.PH, 'rock_surface_Displacement.jpg')
base_c = triplanar(diff, P, N, 0.6)
vattr(st, 'col', np.clip(col / (base_c + 0.004), 0, 4)); vattr(st, 'rgh', rough); st.data.materials.append(hi_mat('stone_hi', IMG, 0.6, DSP, 0.0016))
for p_ in st.data.polygons: p_.use_smooth = True
bvh = BVHTree.FromObject(st, bpy.context.evaluated_depsgraph_get())
def top_z(x, y):
  h = bvh.ray_cast(Vector((x, y, 2.0)), Vector((0, 0, -1)))
  return h[0].z if h[0] is not None else 0.0

# ------------------------------------------------------------------ grain heap in the cupmark
grains = bmesh.new(); gcol = []
zc = top_z(*CUP)
for k in range(330):
  rr_ = 0.058 * math.sqrt(rnd.uniform(0, 1)); aa = rnd.uniform(0, 6.3)
  x, y = CUP[0] + rr_ * math.cos(aa), CUP[1] + rr_ * math.sin(aa)
  zf = top_z(x, y); heap = 0.024 * (1 - (rr_ / 0.064) ** 2) ** 0.7
  z = max(zf, zc + heap * rnd.uniform(0.5, 1.0)) + 0.0016
  g_ = bmesh.ops.create_icosphere(grains, subdivisions=1, radius=1.0); ya = rnd.uniform(0, 6.3); pi_ = rnd.uniform(-0.5, 0.5)
  for v in g_['verts']:
    p = np.array(v.co[:]) * np.array([0.0042, 0.0019, 0.0017])
    c_, s_ = math.cos(ya), math.sin(ya); p = np.array([p[0] * c_ - p[1] * s_, p[0] * s_ + p[1] * c_, p[2] + p[0] * pi_])
    v.co = Vector((x + p[0], y + p[1], z + p[2]))
  gcol.append(rnd.uniform(0.85, 1.15))
me = bpy.data.meshes.new('grain_hi'); grains.to_mesh(me); grains.free(); gr = bpy.data.objects.new('grain_hi', me); bpy.context.scene.collection.objects.link(gr)
P = verts_np(gr); vattr(gr, 'col', np.array((0.42, 0.30, 0.13))[None] * (0.85 + 0.3 * (fbm(P, 300, 2, 5) * 0.5 + 0.5))[:, None]); vattr(gr, 'rgh', np.full(len(P), 0.7))
gr.data.materials.append(hi_mat('grain_hi', None, 0.01, 'noise', 0.0002))
for p_ in gr.data.polygons: p_.use_smooth = True

# ------------------------------------------------------------------ hand-pinched clay cup (+ milk)
def cup_profile(t):   # t 0 base centre .. 1 rim, returns (radius, z) outer
  return t
NA, NZ = 72, 26; Rb, Rt, Hc, Wt = 0.036, 0.046, 0.058, 0.0065
bm = bmesh.new(); rows_o = []; rows_i = []
for j in range(NZ + 1):
  v = j / NZ; ro, ri = [], []
  for i in range(NA):
    a = 2 * math.pi * i / NA
    wob = 0.09 * vn1(np.array([math.cos(a) * 1.5, math.sin(a) * 1.5, v * 2.0]), 51) + 0.04 * vn1(np.array([math.cos(a) * 5, math.sin(a) * 5, v * 4]), 52)
    dent = -0.14 * sum(math.exp(-((((a - c0) + math.pi) % (2 * math.pi) - math.pi) / 0.22) ** 2) for c0 in (0.4, 2.3, 4.4)) * math.sin(math.pi * min(v * 1.2, 1))   # thumb dents
    r = (Rb + (Rt - Rb) * v ** 0.7) * (1 + wob + dent)
    z = 0.006 + v * Hc + (0.008 * vn1(np.array([math.cos(a) * 3, math.sin(a) * 3, 9.0]), 53) if j == NZ else 0)
    ro.append(bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, z))))
    ri.append(bm.verts.new(Vector((math.cos(a) * (r - Wt), math.sin(a) * (r - Wt), max(z, 0.014)))))
  rows_o.append(ro); rows_i.append(ri)
for j in range(NZ):
  for i in range(NA):
    i2 = (i + 1) % NA
    bm.faces.new((rows_o[j][i], rows_o[j][i2], rows_o[j + 1][i2], rows_o[j + 1][i]))
    bm.faces.new((rows_i[j + 1][i], rows_i[j + 1][i2], rows_i[j][i2], rows_i[j][i]))
for i in range(NA):
  i2 = (i + 1) % NA; bm.faces.new((rows_o[NZ][i], rows_o[NZ][i2], rows_i[NZ][i2], rows_i[NZ][i]))
# rounded base: fan from a centre a little below the lowest ring (a pinched pot has no flat foot ring)
cb = bm.verts.new(Vector((0, 0, 0.0))); ci = bm.verts.new(Vector((0, 0, 0.013)))
for i in range(NA):
  i2 = (i + 1) % NA; bm.faces.new((rows_o[0][i2], rows_o[0][i], cb)); bm.faces.new((rows_i[0][i], rows_i[0][i2], ci))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('cup_hi'); bm.to_mesh(me); bm.free(); cup = bpy.data.objects.new('cup_hi', me); bpy.context.scene.collection.objects.link(cup)
sub = cup.modifiers.new('s', 'SUBSURF'); sub.levels = 1; activate(cup); bpy.ops.object.modifier_apply(modifier='s')
# set the cup on the ledge: its base touches the stone (lowest point of the stone under the footprint + a hair)
zs_ = [top_z(CUPP[0] + 0.03 * math.cos(a), CUPP[1] + 0.03 * math.sin(a)) for a in np.linspace(0, 6.28, 12, endpoint=False)] + [top_z(*CUPP)]
cz = max(zs_) - 0.0015
P = verts_np(cup); Pn = P.copy()
P = P + np.array([CUPP[0], CUPP[1], cz]); set_verts(cup, P); N = normals_np(cup)
# dark burnished-but-matte fired clay with fire clouds and finger smears
cl = fbm(P * 1.0, 40, 3, 60); col = np.array((0.085, 0.06, 0.042))[None] * (0.85 + 0.35 * cl[:, None])   # dark open-fired clay (linear)
cloud = np.clip(fbm(P, 25, 3, 61) * 2.2 - 0.1, 0, 1)
col = col * (1 - 0.7 * cloud[:, None]) + np.array((0.028, 0.024, 0.021))[None] * 0.7 * cloud[:, None]
buff = np.clip(fbm(P + 2, 18, 2, 63) * 2.5 - 0.8, 0, 1); col = col * (1 - 0.5 * buff[:, None]) + np.array((0.2, 0.14, 0.09))[None] * 0.5 * buff[:, None]
inside = np.hypot(Pn[:, 0], Pn[:, 1]) < (Rb + (Rt - Rb) * np.clip(Pn[:, 2] / Hc, 0, 1) ** 0.7) * 0.92 - Wt * 0.3
vattr(cup, 'col', col); vattr(cup, 'rgh', 0.8 + 0.08 * cl); cup.data.materials.append(hi_mat('cup_hi', None, 0.004, 'noise', 0.00025))
for p_ in cup.data.polygons: p_.use_smooth = True
# milk: a surface 1.6 cm below the rim, meeting the inner wall with a small meniscus
bm = bmesh.new(); zl = 0.006 + Hc - 0.016
rows = []
for j in range(9):
  t = j / 8; row = []
  for i in range(NA):
    a = 2 * math.pi * i / NA; v = (zl - 0.006) / Hc
    wob = 0.09 * vn1(np.array([math.cos(a) * 1.5, math.sin(a) * 1.5, v * 2.0]), 51) + 0.04 * vn1(np.array([math.cos(a) * 5, math.sin(a) * 5, v * 4]), 52)
    dent = -0.14 * sum(math.exp(-((((a - c0) + math.pi) % (2 * math.pi) - math.pi) / 0.22) ** 2) for c0 in (0.4, 2.3, 4.4)) * math.sin(math.pi * min(v * 1.2, 1))
    r = ((Rb + (Rt - Rb) * v ** 0.7) * (1 + wob + dent) - Wt + 0.0012) * t
    row.append(bm.verts.new(Vector((math.cos(a) * r, math.sin(a) * r, zl + 0.0015 * t ** 6))))
  rows.append(row)
for j in range(8):
  for i in range(NA):
    i2 = (i + 1) % NA; f = bm.faces.new((rows[j][i], rows[j][i2], rows[j + 1][i2], rows[j + 1][i]))
bmesh.ops.remove_doubles(bm, verts=rows[0], dist=1e-6); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-7)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('milk_hi'); bm.to_mesh(me); bm.free(); milk = bpy.data.objects.new('milk_hi', me); bpy.context.scene.collection.objects.link(milk)
P = verts_np(milk) + np.array([CUPP[0], CUPP[1], cz]); set_verts(milk, P)
mc = np.array((0.23, 0.215, 0.19))[None] * (0.96 + 0.06 * fbm(P, 90, 2, 70)[:, None]); edge_ = np.clip((np.hypot(P[:, 0] - CUPP[0], P[:, 1] - CUPP[1]) - 0.025) / 0.012, 0, 1)
mc = mc * (1 - 0.12 * edge_[:, None])
vattr(milk, 'col', mc); vattr(milk, 'rgh', np.full(len(P), 0.55)); milk.data.materials.append(hi_mat('milk_hi', None, 0.01))
for p_ in milk.data.polygons: p_.use_smooth = True

# ------------------------------------------------------------------ feather bundle (3 barred brown feathers, rawhide binding)
bm = bmesh.new(); fcol = []
FB = np.array([0.14, 0.13]); fyaw = 2.6
def feather(L, W, bend, roll):
  """rachis along +x from the quill at 0; vane both sides; returns list of (verts xyz, colour) on a fine grid"""
  NU_, NV_ = 70, 9; Vt = {}
  for i in range(NU_ + 1):
    s = i / NU_
    for j in range(-NV_, NV_ + 1):
      t = j / NV_
      w = W * (np.clip((s - 0.18) / 0.12, 0, 1) ** 0.6) * (1 - s ** 3) * (0.55 if t < 0 else 1.0)    # asymmetric vane, bare quill at the base
      notch = 1 - 0.25 * (vn1(np.array([s * 40, t * 2, roll * 7]), 81) > 0.45)
      x = s * L; y = t * w * notch; z = bend * (s ** 2) * L + 0.004 * abs(t) * (1 - s) + 0.002 * math.sin(s * 30 + roll) * abs(t)
      Vt[i, j] = Vector((x, y, z))
  return Vt, NU_, NV_
for k, (L, W, a_off) in enumerate(((0.15, 0.017, -0.18), (0.165, 0.019, 0.0), (0.14, 0.016, 0.2))):
  Vt, NU_, NV_ = feather(L, W, 0.06, k)
  ca, sa = math.cos(fyaw + a_off), math.sin(fyaw + a_off)
  ids = {}
  for key, p in Vt.items():
    x = FB[0] + p.x * ca - p.y * sa; y = FB[1] + p.x * sa + p.y * ca
    ids[key] = bm.verts.new(Vector((x, y, p.z + 0.004 * k)))
    s = key[0] / NU_; t = key[1] / NV_
    bar = 0.5 + 0.5 * math.sin(s * L / 0.011 * 2 * math.pi + 1.3 * abs(t) + k)
    c = np.array((0.30, 0.21, 0.13)) * (0.55 + 0.45 * bar) if s > 0.3 else np.array((0.3, 0.26, 0.21))   # downy base, grey-brown
    c = c * (0.75 if s > 0.92 else 1.0)
    if abs(t) < 0.08: c = np.array((0.36, 0.31, 0.25))                                                       # pale rachis
    fcol.append(c)
  for i in range(NU_):
    for j in range(-NV_, NV_):
      bm.faces.new((ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]))
me = bpy.data.meshes.new('feather_hi'); bm.to_mesh(me); bm.free(); fe = bpy.data.objects.new('feather_hi', me); bpy.context.scene.collection.objects.link(fe)
sol = fe.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.0012; activate(fe); bpy.ops.object.modifier_apply(modifier='sol')
P = verts_np(fe)
# rest the bundle on the stone: lift so its lowest point clears the surface everywhere
need = max(top_z(x, y) - z for x, y, z in P[::7]); P[:, 2] += need + 0.002 - 0.0; set_verts(fe, P)
# drape: lower each vertex to follow the stone (feathers lie on it, they do not bridge in the air)
P = verts_np(fe); zt = np.array([top_z(x, y) for x, y, _ in P]); base = P[:, 2] - P[:, 2].min()
P[:, 2] = zt + 0.0018 + base * 0.6; set_verts(fe, P)
cc = np.array(fcol); n_ = len(cc); vcol = np.concatenate([cc, cc])[:len(P)] if len(P) == 2 * n_ else np.resize(cc, (len(P), 3))
vattr(fe, 'col', vcol); vattr(fe, 'rgh', np.full(len(P), 0.75)); fe.data.materials.append(hi_mat('feather_hi', None, 0.003, 'noise', 0.0001))
for p_ in fe.data.polygons: p_.use_smooth = True
# binding: rawhide thong wound round the quills
bm = bmesh.new()
qx = FB[0] + 0.03 * math.cos(fyaw); qy = FB[1] + 0.03 * math.sin(fyaw); qz = top_z(qx, qy)
for t_ in range(4):
  ts = np.linspace(0, 2 * math.pi, 17)
  axis = np.array([math.cos(fyaw), math.sin(fyaw), 0]); side = np.array([-math.sin(fyaw), math.cos(fyaw), 0])
  C = np.array([np.array([qx, qy, qz + 0.006]) + axis * (t_ * 0.005 + 0.005 * tt / 6.28) + side * math.cos(tt) * 0.007 + np.array([0, 0, 1]) * math.sin(tt) * 0.0045 for tt in ts])
  ES_r = np.full(len(C), 0.0014)
  rings = []
  for i, c in enumerate(C):
    T = C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]; T /= np.linalg.norm(T); n1 = np.cross(T, axis); n1 /= np.linalg.norm(n1) + 1e-9; n2 = np.cross(T, n1)
    rings.append([bm.verts.new(Vector(c + (n1 * math.cos(th) + n2 * math.sin(th)) * 0.0014)) for th in np.linspace(0, 6.28, 6, endpoint=False)])
  for i in range(len(rings) - 1):
    for q in range(6): bm.faces.new((rings[i][q], rings[i][(q + 1) % 6], rings[i + 1][(q + 1) % 6], rings[i + 1][q]))
me = bpy.data.meshes.new('thong_hi'); bm.to_mesh(me); bm.free(); th_ = bpy.data.objects.new('thong_hi', me); bpy.context.scene.collection.objects.link(th_)
P = verts_np(th_); zt = np.array([top_z(x, y) for x, y, _ in P]); P[:, 2] = np.maximum(P[:, 2], zt + 0.0008); set_verts(th_, P)
vattr(th_, 'col', np.tile(np.array((0.36, 0.27, 0.18)), (len(P), 1))); vattr(th_, 'rgh', np.full(len(P), 0.85)); th_.data.materials.append(hi_mat('thong_hi', None, 0.003, 'noise', 0.0001))

# ------------------------------------------------------------------ lows + bakes (boulder 2048; small things 1024)
lo_st = make_low(st, 11000, 'block_low'); uv_unwrap(lo_st, 0.003)
cs, rs, ns = bake([st], lo_st, 2048, 0.012, 'offering_stone_boulder')
m_st = game_mat('offering boulder stone matte', OUT, cs, rs, ns); lo_st.data.materials.clear(); lo_st.data.materials.append(m_st)
lo_fe = make_low(fe, 2400, 'fe_low'); lo_th = make_low(th_, 600, 'th_low')
lo_cup = make_low(cup, 3000, 'cup_low'); lo_milk = make_low(milk, 500, 'milk_low'); lo_gr = make_low(gr, 2600, 'gr_low')
smalls = [lo_cup, lo_milk, lo_gr, lo_fe, lo_th]; snames = ['cup', 'milk', 'grain', 'feather', 'thong']
for k, o in enumerate(smalls): tag_part(o, k)
activate(smalls[0])
for o in smalls[1:]: o.select_set(True)
bpy.ops.object.join(); lo_s = bpy.context.view_layer.objects.active; uv_unwrap(lo_s, 0.004)
csm, rsm, nsm = bake([cup, milk, gr, fe, th_], lo_s, 1024, 0.002, 'offering_small', ao_mix=0.4)
m_s = game_mat('offering clay cup milk barley feather matte', OUT, csm, rsm, nsm); lo_s.data.materials.clear(); lo_s.data.materials.append(m_s)
for h in (st, cup, milk, gr, fe, th_): bpy.data.objects.remove(h)
parts = dict(zip(snames, split_parts(lo_s, snames)))
# block = boulder + feather bundle (the feathers are not a content of their own)
activate(lo_st); parts['feather'].select_set(True); parts['thong'].select_set(True); bpy.ops.object.join(); block = bpy.context.view_layer.objects.active

# ------------------------------------------------------------------ node layout like the shipped glb (Blender z up; glTF y up)
root = bpy.data.objects.new('offering_stone', None); bpy.context.scene.collection.objects.link(root)
def lods(o, base, parent, ratios=(0.4, 0.14), origin=None):
  if origin is not None:
    P = verts_np(o) - np.array(origin); set_verts(o, P)
  out = [o]; o.name = base + '_LOD0'; o.data.name = o.name
  for k, r in enumerate(ratios, 1):
    c = o.copy(); c.data = o.data.copy(); c.name = base + '_LOD%d' % k; c.data.name = c.name; bpy.context.scene.collection.objects.link(c)
    m = c.modifiers.new('dec', 'DECIMATE'); m.ratio = r; activate(c); bpy.ops.object.modifier_apply(modifier='dec'); out.append(c)
  for c in out:
    c.parent = parent
    if origin is not None: c.location = (0, 0, 0)
  return out
def node(name, loc, tw, parent):
  e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; e.parent = parent
  if tw is not None: e['tw'] = json.dumps(tw)
  return e
lods(block, 'offering_stone_block', root)
zg = top_z(*CUP) if False else None
g_org = (CUP[0], CUP[1], float(verts_np(parts['grain'])[:, 2].min()))
tw_g = {"content": True, "id": "offering_grain", "name": "offering of barley", "kind": "ingredient", "uses": ["take", "add", "eat"], "states": ["full", "empty"], "morph": "used"}
ng = node('offering_stone_c_offering_grain', g_org, tw_g, root); lods(parts['grain'], 'offering_stone_c_offering_grain_barley', ng, origin=g_org)
m_org = (CUPP[0], CUPP[1], cz)
tw_m = {"content": True, "id": "offering_milk", "name": "clay cup of milk", "kind": "drink", "uses": ["take", "open", "pour", "drink"], "litres": 0.06, "states": ["full", "empty"], "morph": "used"}
nm = node('offering_stone_c_offering_milk', m_org, tw_m, root)
lods(parts['cup'], 'offering_stone_c_offering_milk_cup', nm, origin=m_org); lods(parts['milk'], 'offering_stone_c_offering_milk_milk', nm, (0.6, 0.3), origin=m_org)
node('offering_stone_c_offering_milk_use_take', (0, 0, 0.04), {"use": "take", "content": "offering_stone_c_offering_milk", "grip": "one_hand"}, nm)
u_place = {"use": "place", "surface": [0.36, 0.24], "height": round(top_z(0.1, -0.02), 3), "holds": "offering"}
u_top = {"use": "place", "surface": [0.25, 0.3], "height": round(top_z(0.3, 0.05), 3)}
u_pray = {"use": "pray", "facing": [0, 1], "kneel": True, "stand_m": 0.75}
node('use_place', (0.1, -0.02, u_place['height']), u_place, root); node('use_place_top', (0.3, 0.05, u_top['height']), u_top, root); node('use_pray', (0, -0.75, 0), u_pray, root)
bpy.context.view_layer.update()
dims = [round(float(x), 3) for x in block.dimensions]
uses = [dict(name='use_place', **u_place), dict(name='use_place_top', **u_top), dict(name='use_pray', **u_pray)]
tw = {"kind": "household", "id": "offering_stone", "recipe": "offering_stone", "size_m": [dims[0], dims[1], round(float(verts_np(block)[:, 2].max()), 3)],
      "uses": uses, "contents": [dict(tw_g, node='offering_stone_c_offering_grain'), dict(tw_m, node='offering_stone_c_offering_milk')],
      "made_by": "props/era1_offering.py", "sources": ["Poly Haven CC0 rock_boulder_dry + rock_face scans", "procedural boulder, cupmark, ochre, pinched cup, feathers"],
      "era": "I", "type": "altar", "form": "natural field boulder with a pecked cupmark, red-ochre hand prints on its face; hand-pinched clay cup of milk, barley in the cupmark, a bound bundle of three feathers",
      "mass_kg": 520, "front": [0, -1], "bedded_m": 0.04, "planted_m": 0.04, "area_m": [dims[0], dims[1]]}
ES.export([root], 'offering_stone', None, os.path.join(OUT, 'offering_stone.glb'), root_obj=(root, tw))
print('OFFERING', dims, 'cup z', round(cz, 3))
