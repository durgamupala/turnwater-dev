# Buildings pipeline, era I: a rock-shelter camp. A band lives under a natural overhang: a layered cliff whose softer
# beds have weathered back under a hard cap bed (how real shelters form), so the cap juts out as a roof. The open
# mouth is closed by a woven wattle windbreak set inside the drip line, fitted rod by rod against the rock, with one
# hide-covered hurdle door. Inside: a stone-ringed hearth on its ash bed (its smoke has blackened the roof above it and
# along the way out over the windbreak), a bracken bed under hides against the back wall, a store corner in the low
# niche (water skins, a stone-lidded cache), spears leaning on the rock, roof-fall stones along the wall foot. Outside,
# under the brow: split firewood stacked dry against the windbreak, and marked places for the band's camp things
# (household/camp.py on duet/era1-camp-items: fire pit, smoking rack, fish catch, knapping kit, forage tray, tallies).
# Built from parts like the other era I buildings so it is USABLE: the door is its own node on its hinge line, the
# floor is real floor with headroom, use points mark hearth/bed/store/sit and every camp-item place.
# The cliff is a shell like a cliff scan: its flanks fall away into the ground at both ends, its top runs back into the
# hill and its back is left open below 2 m where the hillside takes over, so it is set into a slope like a real shelter
# (and the walk-through gates never take the inside of the rock mass for roofed floor).
#   python rock_shelter.py -- OUT.glb TEX_DIR [SEED] [MOUTH_WIDTH_M] [cave]
# CAVE mode (5th arg 'cave'; ch1 home, game build 19 Dec): the same cliff, but the recess is a deep chamber behind a
# narrow arched mouth through a thick rock lip (MOUTH_WIDTH_M is then the chamber width). The wattle and its door close
# the mouth below the arch, leaving a smoke gap at the top; generations of hearth smoke have blackened the whole roof
# and the upper walls (heaviest over the hearth and along the way out under the arch) and the cliff face above the mouth.
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; WM = float(A[3]) if len(A) > 3 else 8.6
CAVE = len(A) > 4 and A[4] == 'cave'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
K = kit.Kit(TEX, SEED); rnd = K.rnd
NS = Vector((SEED * 3.1, SEED * 1.7, SEED * 0.9))      # noise offset per seed
def nz(p, f=1.0): return noise.noise(p * f + NS)
def smooth(e0, e1, x): t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)
# ---- proportions (metres). Era I shelters used: mouth 6-12 m, 3-6 m deep, brow 2.5-4 m over the floor.
HW = WM / 2; ASYM = rnd.uniform(0.06, 0.12) * rnd.choice((-1, 1))      # one side of the recess runs deeper
HWL, HWR = HW * (1 - ASYM), HW * (1 + ASYM)
D = WM * rnd.uniform(0.5, 0.56)                        # depth of the recess at its deepest
ZB = rnd.uniform(3.0, 3.35)                            # brow (drip edge) height over the floor at the middle
ZW = rnd.uniform(1.95, 2.15)                           # where the back wall turns into the roof, at the middle
ZT = ZB + rnd.uniform(2.4, 3.0)                        # cliff top
if CAVE:   # a living cave: chamber 7-10 m wide, deeper than wide, vault 3.3-3.8 m; mouth 5.1-5.7 m wide at the floor, 2.6-2.9 m high
  D = WM * rnd.uniform(1.05, 1.2); ZB = rnd.uniform(3.3, 3.8); ZW = rnd.uniform(1.5, 1.8); ZT = ZB + rnd.uniform(2.2, 2.7)
  LIP = rnd.uniform(1.1, 1.35); HM = rnd.uniform(2.55, 2.85); MZ = rnd.uniform(2.6, 2.9)   # rock lip thickness, mouth half width, mouth crown
def mouth_z(x):
  """underside of the arch over the mouth at x (-0.05 = closed: the lip comes down into the floor)"""
  t = abs(x) / HM
  # a low pointed-round arch whose sides meet the floor at a slant (about 70 deg): a vertical jamb would have to be made
  # by quads between columns 3 cm apart whose wall points sit at very different heights, and the noise folds those
  return -0.05 + (MZ + 0.05) * (1 - t ** 2.5) * (1 + 0.05 * nz(Vector((x * 0.9, 11, 0))) + 0.035 * nz(Vector((x * 3.1, 12, 0)))) if t < 1 else -0.05
Y0 = -0.53 * D - 0.45                                  # brow line; the camp floor centre comes out near the origin
XW = HW + 3.6                                          # the cliff runs on past the recess on both sides, then dips into the ground
XWL, XWR = XW - rnd.uniform(0.0, 0.9), XW - rnd.uniform(0.0, 0.9)
BACK_OPEN = 2.0                                        # height the back slope stops at (see profile)
JOINTS = sorted(rnd.uniform(-XW, XW) for _ in range(int(WM * 0.8)))   # vertical joints: the cliff splits into blocks along them
CROWN = [rnd.uniform(-0.7, 0.5) for _ in range(len(JOINTS) + 1)]   # each block's crown stands at its own height
def crown(x):
  """blocky skyline: block tops step at the joints (eased over 0.35 m, frost rounds the corners)"""
  h = CROWN[0]
  for xj, a_, b_ in zip(JOINTS, CROWN, CROWN[1:]): h += (b_ - a_) * smooth(xj - 0.35, xj + 0.35, x)
  return h
NICHE = -1 if ASYM < 0 else 1                          # the low niche (store corner) is on the shallow side
NICHE_X = -NICHE * HW * 0.62
SS, BS = -NICHE, NICHE                                # store side (low niche) and bed side (deep side), as signs of x
DOOR_AZ = -math.pi / 2; DW, DH = 0.95, 1.8; WB_TOP = 2.1
M = {'rock': K.mat('rock', 'rock_face_03', breakup=True), 'rock_top': K.tint(K.mat('rock_top', 'mossy_rock', breakup=True), (0.92, 0.95, 0.85)),
     'floor': K.tint(K.mat('floor', 'brown_mud_02', breakup=True), (0.86, 0.8, 0.74)), 'apron': K.mat('apron', 'forest_ground_04', breakup=True),
     'ash': K.tint(K.mat('ash', 'burned_ground_01'), (0.95, 0.93, 0.9)), 'stone': K.mat('stone', 'rock_face_03'),
     'fire_stone': K.tint(K.mat('fire_stone', 'rock_face_03'), (0.72, 0.6, 0.52)), 'char': K.tint(K.mat('char', 'bark_brown_01'), (0.18, 0.16, 0.15)),
     'bark': K.mat('bark', 'bark_brown_01'), 'wattle': K.tint(K.mat('wattle', 'bark_brown_01'), (0.8, 0.7, 0.6)), 'wood': K.mat('wood', 'rough_wood'),
     'fur': K.tint(K.mat('fur', 'brown_leather'), (0.8, 0.7, 0.6)), 'fur_dark': K.tint(K.mat('fur_dark', 'brown_leather'), (0.55, 0.47, 0.4)),
     'hide': K.tint(K.mat('hide', 'leather_white', breakup=True), (0.66, 0.52, 0.37)), 'skin_bag': K.tint(K.mat('skin_bag', 'brown_leather'), (0.7, 0.58, 0.48)),
     'bracken': K.tint(K.mat('bracken', 'thatch_roof_angled', breakup=True), (1.1, 0.88, 0.62))}
if CAVE:   # caves form in limestone: a pale grey-buff rock, not the red-brown sandstone of the shelter's overhang
  CROCK = os.environ.get('CAVE_ROCK', 'rock_boulder_dry')
  M['rock'] = K.tint(K.mat('rock', CROCK, breakup=True), (0.76, 0.74, 0.7)); M['stone'] = K.tint(K.mat('stone', CROCK), (0.6, 0.57, 0.53))   # fallen stone carries the cave's dust and soot
root = bpy.data.objects.new('cave_dwelling' if CAVE else 'rock_shelter_camp', None); sc.collection.objects.link(root); K.root = root

# ---------------------------------------------------------------- the cliff
def g_of(x):
  """how far the recess reaches at x (1 = deepest, 0 = plain cliff face)"""
  t = x / HWR if x > 0 else -x / HWL
  return max(0.0, 1 - t * t) ** 0.6 if t < 1 else 0.0
def y_face(x):
  """cliff face line: the cliff juts a little forward either side of the recess, never back (see header)"""
  if CAVE:   # the cliff face stays near one line across the mouth so the wattle sits in the arch, not in front of it
    return Y0 - 0.35 * smooth(HW + 0.2, HW + 2.2, abs(x)) + (0.35 + 0.65 * smooth(HM, HM + 1.6, abs(x))) * (0.3 * nz(Vector((x * 0.22, 0, 0))) + 0.1 * nz(Vector((x * 0.7, 1, 0))))
  return Y0 - 0.35 * smooth(HW + 0.2, HW + 2.2, abs(x)) + 0.3 * nz(Vector((x * 0.22, 0, 0))) + 0.1 * nz(Vector((x * 0.7, 1, 0)))
BOUNDS = []   # cave: where the chamber / inner wall / arch underside / face runs end in the last profile()
SEG_N = (118, 40, 26)   # cave: points per run (the rest go to the face and top), so a face point always meets a face point
def profile(x):
  """section of the cliff at x, as (y, z) points: wall foot -> back wall -> roof -> brow -> face -> top -> back slope"""
  g = g_of(x); yf = y_face(x); d = D * g; hm = ZB * g ** 0.35 * (1 + 0.05 * nz(Vector((x * 0.5, 3, 0))))
  zw = min(ZW * g ** 0.5 * (1 - 0.22 * math.exp(-((x - NICHE_X) / 1.3) ** 2)), hm * 0.8)   # the niche: roof comes down low
  P = []
  if CAVE:
    # chamber behind the lip (shrinks to nothing towards its ends: then the column is plain face), inner front wall down
    # to the arch, the arch underside out through the lip, then the face. Collapsed chambers are zero-length runs that
    # resample() skips, so neighbouring columns stay matched point for point.
    yl = yf + LIP; dch = max(0.0, D * g - LIP); k_ = min(1.0, dch / 1.2)
    hm = (ZB * g ** 0.35 * (1 + 0.05 * nz(Vector((x * 0.5, 3, 0))))) * k_ - 0.05 * (1 - k_)
    zw = min(ZW * g ** 0.5 * (1 - 0.22 * math.exp(-((x - NICHE_X) / 1.3) ** 2)), hm * 0.7) * k_ - 0.05 * (1 - k_)
    zm = mouth_z(x); zm = min(zm, hm - 0.3) if dch > 0 else -0.05
    yb = yl + dch
    for k in range(9):
      z = -0.05 + (zw + 0.05) * k / 8; P.append((yb + 0.18 * g * k_ * (1 - k / 8) ** 2, z))
    rr = min(0.5, max(0.0, (hm - zm) * 0.45), dch * 0.3)   # rounded corner where the vault meets the front wall
    n = 30
    for k in range(1, n + 1):                           # vault: springs from the back wall, levels out towards the front
      t = k / n; y = yb + (yl + rr - yb) * t; P.append((y, zw + (hm - zw) * math.sin(math.pi / 2 * min(1.0, t * 1.3))))
    for k in range(1, 7):
      a = math.pi / 2 * k / 6; P.append((yl + rr - rr * math.sin(a), hm - rr * (1 - math.cos(a))))
    BOUNDS[:] = [len(P)]
    for k in range(1, 9):                               # inner front wall down to the arch (or the floor, beside the mouth)
      P.append((yl, hm - rr + (zm - hm + rr) * k / 8))
    BOUNDS.append(len(P)); rl = min(0.25, LIP * 0.3)
    for k in range(1, 13):                              # under the arch: out through the lip, edges rounded
      t = k / 12; P.append((yl + (yf - yl) * t, zm + rl * 0.3 * math.sin(math.pi * t) * smooth(0.0, 0.3, zm)))   # closed columns stay at -0.05 (bedded_m)
    zs = zm; BOUNDS.append(len(P))
  elif g > 1e-3:
    yb = yf + d
    for k in range(9):                                  # back wall: its foot recessed a little (undercut by frost and wear)
      z = -0.05 + (zw + 0.05) * k / 8; P.append((yb + 0.18 * g * (1 - k / 8) ** 2, z))
    rb = 0.32 * min(1.0, g / 0.35)                      # rounded brow edge
    n = 30
    for k in range(1, n + 1):                           # roof: curves out of the wall, rises gently to the brow
      t = k / n; y = yb + (yf + rb - yb) * t; tt = (y - yb) / min(-1e-6, (yf - yb))
      P.append((y, zw + (hm - zw) * (1 - (1 - min(1.0, tt)) ** 2)))
    zc = P[-1][1]
    for k in range(1, 7):                               # brow: a quarter round from the roof into the face
      a = math.pi / 2 * k / 6; P.append((yf + rb - rb * math.sin(a), zc + rb * (1 - math.cos(a))))
    zs = zc + rb
  else:
    P.append((yf, -0.05)); zs = 0.0
  zt = ZT + crown(x) + 0.35 * nz(Vector((x * 0.2, 7, 0)))
  for k in range(1, 13):                                # face above the brow: leans back a little
    t = k / 12; P.append((yf + 0.3 * t ** 1.5, zs + (zt - 0.6 - zs) * t))
  yt = yf + 0.3; ztop = zt + 0.12 * nz(Vector((x * 0.9, 8, 0)))
  for k in range(1, 7):                                 # rounded top edge
    a = math.pi / 2 * k / 6; P.append((yt + 0.6 * (1 - math.cos(a)), zt - 0.6 + (ztop - zt + 0.6) * math.sin(a)))
  ybk = Y0 + D + 1.6
  for k in range(1, 9):                                 # top: weathered back towards the hill
    t = k / 8; P.append((P[-1][0] + (ybk - yt - 0.6) / 8, ztop - 0.15 * t))
  zb_ = P[-1][1]; run = zb_ / math.tan(math.radians(48))
  for k in range(1, 13):                                # back slope down into the hillside
    t = k / 12; P.append((ybk + run * t + 0.4 * math.sin(math.pi * t), zb_ * (1 - t) - 0.05 * t))
  e = end_fall(x)                                      # the outcrop's flanks fall away into the ground
  P = [(y, -0.05 + (z + 0.05) * e ** 0.75) for y, z in P]
  # the back slope stops where the hill would take over (BACK_OPEN): the rock is a shell like a cliff scan, open at the
  # back below that height, so the inside of the rock mass is never mistaken for roofed, walled-in floor
  kb = len(P) - 13; out = P[:kb + 1]
  for k in range(kb + 1, len(P)):
    (y0_, z0_), (y1_, z1_) = P[k - 1], P[k]
    if z1_ < BACK_OPEN:
      if z0_ > BACK_OPEN: t = (z0_ - BACK_OPEN) / (z0_ - z1_); out.append((y0_ + (y1_ - y0_) * t, BACK_OPEN))
      break
    out.append((y1_, z1_))
  return out
def end_fall(x):
  return smooth(XWR if x > 0 else XWL, HW + 0.7, abs(x))
def joint(x):
  return sum(math.exp(-((x - xj) / 0.11) ** 2) for xj in JOINTS)
def resample(P, n):
  L = [0.0]
  for i in range(1, len(P)): L.append(L[-1] + math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
  out = []; j = 0
  for k in range(n):
    s = L[-1] * k / (n - 1)
    while j < len(L) - 2 and L[j + 1] < s: j += 1
    t = (s - L[j]) / max(1e-9, L[j + 1] - L[j]); out.append((P[j][0] + (P[j + 1][0] - P[j][0]) * t, P[j][1] + (P[j + 1][1] - P[j][1]) * t))
  return out
# beds of rock: thicknesses picked once; soft beds weathered back, hard beds proud, a notch at every bedding plane
BEDS = []; z_ = -0.4
while z_ < ZT + 1:
  th = rnd.uniform(0.22, 0.65); BEDS.append((z_, z_ + th, rnd.uniform(-1, 1))); z_ += th
def strata(z):
  for z0, z1, hard in BEDS:
    if z0 <= z < z1:
      t = (z - z0) / (z1 - z0); return 0.045 * hard * math.sin(math.pi * t) ** 0.6 - 0.035 * math.exp(-((min(t, 1 - t)) / 0.08) ** 2)
  return 0.0
XS = sorted(set([round(-XWL + (XWL - HW - 0.3) * i / 16, 4) for i in range(17)] + [round(x, 4) for x in [-HW - 0.3 + i * 0.09 for i in range(int((2 * HW + 0.6) / 0.09) + 1)]] +
                [round(XWR - (XWR - HW - 0.3) * i / 16, 4) for i in range(17)] +
                ([round(s_ * (HM - 0.6 + 0.03 * i), 4) for s_ in (-1, 1) for i in range(34)] if CAVE else [])))   # the arch's jambs: dense columns
if CAVE:   # merged grids can put two columns millimetres apart: their quads are slivers with random normals (sd() reads them as rock)
  XS_ = [XS[0]]
  for x_ in XS[1:]:
    if x_ - XS_[-1] >= 0.02: XS_.append(x_)
  XS = XS_
NR = 300
cols = []
for x in XS:
  if CAVE:   # run by run: the arch jambs are made by the arch-underside quads between columns, not by sheared face quads
    P_ = profile(x); b0, b1, b2 = BOUNDS; pts = []
    for (i0, i1), n_ in zip(((0, b0), (b0 - 1, b1), (b1 - 1, b2), (b2 - 1, len(P_))), SEG_N + (NR - sum(SEG_N) + 3,)):
      pts += resample(P_[i0:i1], n_)[(1 if i0 else 0):]
    assert len(pts) == NR, len(pts)
  else: pts = resample(profile(x), NR)
  col = []
  for k, (y, z) in enumerate(pts):
    yp, zp = pts[max(0, k - 1)]; yn, zn = pts[min(NR - 1, k + 1)]; ty, tz = yn - yp, zn - zp; l = math.hypot(ty, tz) or 1.0
    ny, nzz = -tz / l, ty / l                           # outward normal in the section plane (rock lies behind it)
    p = Vector((x, y, z))
    outer = 0.0 if CAVE and k < sum(SEG_N) else smooth(ZB * 0.8, ZB + 0.6, z) if ny < 0 else 1.0   # (cave: the inner front wall faces +y but is inside)                   # the face and top: weathered harder, joints open wider
    dsp = 0.13 * nz(p, 0.55) + 0.05 * nz(p, 1.7) + 0.016 * nz(p, 5.5) + strata(z) * abs(ny) * (0.3 if z > ZT - 0.8 else 1.0) * (1 + outer)
    dsp += outer * (0.22 * nz(p, 0.28) - 0.16 * min(1.0, joint(x)) * abs(ny))
    if CAVE and k < SEG_N[0] - 4:                       # cave chamber: broken rock, not a smooth dome. Large bulges, sharp
      cr = 1 - abs(nz(p, 0.75))                         # creases where joints opened, and on the vault flat scars where
      dsp += 0.3 * nz(p, 0.3) + 0.16 * (cr ** 3 - 0.3) + 0.06 * nz(p, 2.6)   # blocks have dropped out (stepped back into the rock)
      # limestone breaks along bedding planes and joints: terrace the relief into ledges (each bed stands proud or is cut
      # back by its own amount, sharp at the plane), so the walls read as stacked broken beds, not as clay
      sh_ = int(os.environ.get('CAVE_LEDGES', '1'))
      if sh_:
        for z0_, z1_, hard_ in BEDS:
          if z0_ <= z < z1_:
            t_ = (z - z0_) / (z1_ - z0_); dsp += abs(ny) * (0.11 * hard_ + 0.05 * nz(Vector((x * 0.6, z0_ * 3, 0)))) * (1 - 0.6 * t_ ** 3) - 0.05 * math.exp(-(min(t_, 1 - t_) / 0.06) ** 2)
            break
      if nzz < -0.4:
        sc_ = smooth(0.15, 0.3, nz(p, 0.45) + 0.12 * nz(p, 1.9)); dsp -= 0.22 * sc_ * smooth(1.2, 2.2, z)
      dsp *= 0.55 + 0.45 * smooth(0.3, 1.6, z)          # the lower walls are worn smoother by people and dust
    if CAVE and k >= sum(SEG_N) and ny < -0.3:          # cave: the cliff face round the mouth is broken rock too, not a
      cr2 = 1 - abs(nz(p, 0.6))                         # rendered wall: big bulges and bays, open joints, proud beds
      dsp += (0.38 * nz(p, 0.25) + 0.2 * (cr2 ** 3 - 0.3) + 0.07 * nz(p, 2.2)) * smooth(0.0, 0.6, z) * (1 - 0.6 * math.exp(-(max(0.0, z - mouth_z(x)) / 0.35) ** 2) * (1 if abs(x) < HM + 0.3 else 0))
    dsp *= smooth(-0.05, 0.25, z)                       # the foot meets the floor clean (no lip to trip over)
    if CAVE and SEG_N[0] - 4 <= k < sum(SEG_N):         # inner front wall + arch underside near the jambs: neighbouring columns
      dsp *= 1 - 0.7 * math.exp(-((abs(x) - HM) / 0.4) ** 2)   # sample them at different heights, so relief there folds the quads
    q = Vector((x + (0.006 if CAVE else 0.03) * nz(p, 2.3), y + ny * dsp, z + nzz * dsp))   # cave: columns 2-3 cm apart at the jambs, a 3 cm jitter folds them
    if k == 0: q.z = -0.05
    col.append(q)
  cols.append(col)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); colL = bm.loops.layers.color.new('Col')
V = [[bm.verts.new(p) for p in col] for col in cols]
S = [[0.0] * NR for _ in cols]                          # arc length down each column, for UVs in metres
for i, col in enumerate(cols):
  for k in range(1, NR): S[i][k] = S[i][k - 1] + (col[k] - col[k - 1]).length
HEARTH = Vector((0.4 * SS, 0.2, 0)); BREAK_Y0 = Y0 + 0.95; IN_Y = BREAK_Y0 + 0.3   # IN_Y: a line surely inside, for rays to the walls
if CAVE: BREAK_Y0 = Y0 + 0.25;   # the wattle closes the arch near its outer edge: nothing roofed is left outside it
if CAVE: IN_Y = Y0 + LIP + 0.6; HEARTH = Vector((0.35 * SS, Y0 + LIP + 2.6, 0))
def soot(p, n):
  if CAVE: return soot_cave(p, n)
  """smoke blackening: over the hearth and along the way the smoke runs out under the roof, over the windbreak"""
  if n.z > -0.2 or p.z < 1.2: return 0.0
  a = HEARTH.to_2d(); b = Vector((HEARTH.x * 0.6, Y0 + 0.1)); ab = b - a; t = max(0.0, min(1.0, (p.to_2d() - a).dot(ab) / ab.length_squared))
  d = (p.to_2d() - (a + ab * t)).length
  return min(0.62, 0.7 * math.exp(-(d / (0.9 + 0.8 * t)) ** 2) * (0.75 + 0.25 * nz(p, 1.5)))
def soot_cave(p, n):
  """years of hearth smoke in a cave: it pools under the vault and leaves by the top of the arch. Black over the hearth
  and along that path, a grey-brown film over the whole roof and the upper walls, a plume up the face above the mouth."""
  mod = 0.8 + 0.2 * nz(p, 1.3) + 0.08 * nz(p, 5.0)
  if p.y < Y0 + LIP * 0.2:                              # outside: the plume where the smoke rolls out over the lip
    if n.y > -0.2 or p.z < MZ - 0.4: return 0.0
    w = HM * 0.55 + 0.3 * max(0.0, p.z - MZ)
    return min(0.5, 0.5 * math.exp(-(p.x / w) ** 2) * smooth(MZ + 2.0, MZ + 0.1, p.z) * mod)
  if p.y < Y0 + LIP + 0.1:                              # the arch underside and the lip: the smoke's way out
    return min(0.7, 0.75 * smooth(MZ * 0.55, MZ * 0.9, p.z) * math.exp(-(p.x / (HM * 0.8)) ** 2) * mod) if n.z < 0.3 else 0.0
  a = HEARTH.to_2d(); b = Vector((HEARTH.x * 0.3, Y0 + LIP * 0.5)); ab = b - a; t = max(0.0, min(1.0, (p.to_2d() - a).dot(ab) / ab.length_squared))
  d = (p.to_2d() - (a + ab * t)).length
  core = 0.95 * math.exp(-(d / (1.3 + 0.6 * t)) ** 2) * smooth(1.2, 2.4, p.z)
  film = (0.93 if n.z < -0.3 else 0.85) * smooth(0.5, 1.8, p.z) * (0.7 + 0.3 * smooth(Y0 + D, Y0 + LIP, p.y))
  film *= 0.85 + 0.15 * nz(p, 0.35)                     # the film is patchy: thicker in hollows the smoke eddies in
  return min(0.97, (1 - (1 - core) * (1 - film)) * mod)
def tone(p, n):
  c = 1.0 + 0.08 * nz(p, 0.4)
  if n.y < -0.5 and p.z > ZB * 0.7 and (not CAVE or p.y < Y0 + 0.4):   # rain runs down the face and drips off the brow: dark streaks
    st = nz(Vector((p.x * 3.5, 0, p.z * 0.25)), 1.0)
    if CAVE:   # cave face: streaks broken up along their length and fainter (even comb-like stripes read as a texture)
      st = st * (0.6 + 0.4 * nz(Vector((p.x * 0.8, 4, p.z * 1.1)))) - 0.05
    if st > 0.15: c *= 1 - (0.22 if CAVE else 0.35) * min(1.0, (st - 0.15) * 3)
  if n.z > 0.5: c *= 0.9                                # weathered tops
  g_ = 1.0
  if CAVE and p.y < Y0 + 0.4 and n.y < 0.3:            # outside: weathered limestone greys down, with lichen and algae
    lich = nz(p, 0.9) + 0.5 * nz(p, 3.3)               # patches (dark grey-green) and a damp darker band along the foot
    c *= 0.72 - 0.22 * smooth(0.1, 0.7, lich) - 0.12 * smooth(1.2, 0.0, p.z)
    g_ = 1.0 + 0.06 * smooth(0.2, 0.8, lich)
  c *= 1 - soot(p, n)
  dust = 0.12 * smooth(0.6, 0.0, p.z) * (1 if p.y > (Y0 + LIP if CAVE else Y0 + 0.2) else 0)   # pale dust on the wall foot inside (dry, scuffed)
  return (min(1.0, c + dust), min(1.0, c * 0.97 * g_ + dust), min(1.0, c * 0.93 + dust), 1.0)
for i in range(len(cols) - 1):
  for k in range(NR - 1):
    f = bm.faces.new((V[i][k], V[i + 1][k], V[i + 1][k + 1], V[i][k + 1]))
    f.normal_update(); c = f.calc_center_median()
    if f.normal.z > 0.55 and c.z > ZB + 0.6 and not CAVE: f.material_index = 1   # (cave: one rock; per-face moss read as blocky pixels)
    for l, (di, dk) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
      co = l.vert.co; n_ = f.normal                     # flanks and top take the scan from the side and from above, not stretched
      if CAVE:
        ax_ = max(range(3), key=lambda a_: abs(n_[a_])); l[uv].uv = ((co.y, co.z), (co.x, co.z), (co.x, co.y))[ax_]; l[uv].uv = (l[uv].uv[0] / 2.0, l[uv].uv[1] / 2.0); l[colL] = tone(co, n_); continue
      l[uv].uv = (co.y / 2.0, co.z / 2.0) if abs(n_.x) > 0.62 else ((co.x / 2.0, co.y / 2.0) if n_.z > 0.75 else (XS[i + di] / 2.0, S[i + di][k + dk] / 2.0))
      l[colL] = tone(co, n_)
if CAVE: bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')   # collapsed chamber runs
rock = K.obj('rock_wall', bm, M['rock'], root); rock.data.materials.append(M['rock_top'])
for m_ in (M['rock'], M['rock_top']):                   # vertex colour (soot, streaks) multiplies the scan, survives glTF
  nt = m_.node_tree; bs = nt.nodes['Principled BSDF']; src = bs.inputs['Base Color'].links[0].from_socket
  ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
  mx.inputs['Factor'].default_value = 1.0; nt.links.new(src, mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
bpy.context.view_layer.update()
RV = [rock.matrix_world @ v.co for v in rock.data.vertices]; RB = BVHTree.FromPolygons(RV, [list(p.vertices) for p in rock.data.polygons])
def sd(p):
  """signed distance to the rock: + in the open air, - inside the rock"""
  loc, nrm, _, dist = RB.find_nearest(p)
  if loc is None: return 99.0
  if CAVE:   # nearest point on an edge or corner (the jamb foot): one face's side is a coin toss, so all faces that touch it vote
    near = RB.find_nearest_range(p, dist + 0.01)
    return dist if sum((p - l_).dot(n_) for l_, n_, _, _ in near) >= 0 else -dist
  return dist if (p - loc).dot(nrm) >= 0 else -dist
def ceiling(x, y):
  h = RB.ray_cast(Vector((x, y, 0.05)), Vector((0, 0, 1)), 20.0); return h[0].z if h[0] is not None else 99.0
def wall_hit(origin, d):
  h = RB.ray_cast(origin, d, 30.0); return (h[0], h[1]) if h[0] is not None else (None, None)

# ---------------------------------------------------------------- floor: dry trodden earth under the roof, litter out front
STEP = 0.1; fx0, fx1 = -HWL - 0.4, HWR + 0.4; fy0, fy1 = Y0 - 3.0, Y0 + D + 0.4
nx_, ny_ = int((fx1 - fx0) / STEP) + 1, int((fy1 - fy0) / STEP) + 1
fb = bmesh.new(); fuv = fb.loops.layers.uv.new('UVMap'); FV = {}; inside = {}
def apron_keep(x, y):
  if y >= Y0: return True
  r = ((x / ((HM + 1.8) if CAVE else (HW + 0.6))) ** 2 + ((y - Y0) / (3.0 * (1 + 0.18 * nz(Vector((x * 0.6, 5, 0)))))) ** 2)
  return r < 1.0
for j in range(ny_):
  for i in range(nx_):
    p = Vector((fx0 + i * STEP, fy0 + j * STEP, 0.005)); s = sd(p + Vector((0, 0, 0.1)))
    inside[i, j] = s < 0.012; FV[i, j] = p
for j in range(ny_ - 1):
  for i in range(nx_ - 1):
    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
    if all(inside[c] for c in q): continue
    cx = fx0 + (i + 0.5) * STEP; cy = fy0 + (j + 0.5) * STEP
    if not apron_keep(cx, cy) or sd(Vector((cx, cy, 0.1))) < -0.02: continue
    for c in q:
      if not isinstance(FV[c], bmesh.types.BMVert):
        p = FV[c]
        if inside[c]:                                  # pull an edge vertex out to the wall foot, 12 mm clear of the rock
          for _ in range(6):
            loc, nrm, _, _ = RB.find_nearest(p + Vector((0, 0, 0.1)))
            nh = Vector((nrm.x, nrm.y, 0)); nh = nh.normalized() if nh.length > 1e-3 else Vector((0, -1, 0))
            p = Vector((loc.x, loc.y, 0.005)) + nh * 0.014
            if sd(p + Vector((0, 0, 0.1))) >= 0.012: break
        FV[c] = fb.verts.new(p)
    f = fb.faces.new([FV[c] for c in q]); f.material_index = 0 if cy > Y0 + 0.15 * nz(Vector((cx, 0, 0)), 1.3) else 1
    for l in f.loops: l[fuv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
def _fold(f):   # a pulled wall-foot vertex can cross its neighbour: the quad bows or folds and overlaps the next one (renders black)
  v = [l.vert.co for l in f.loops]; n = len(v)
  if any((v[(k + 1) % n] - v[k]).length > 2.5 * STEP for k in range(n)): return True   # find_nearest jumped to far rock (a 3 m sliver over the floor, rock_3)
  return any(((v[(k + 1) % n] - v[k]).cross(v[(k + 2) % n] - v[(k + 1) % n])).z <= 1e-7 for k in range(n))
bmesh.ops.delete(fb, geom=[f for f in fb.faces if _fold(f)], context='FACES')
bmesh.ops.delete(fb, geom=[v for v in fb.verts if not v.link_faces], context='VERTS')
if os.environ.get('APRON_SMOOTH', '1') == '1':   # the apron's outer edge followed the 10 cm grid: a stair-stepped outline on the
  for v in [v for v in fb.verts if v.is_boundary and v.co.y < Y0 - 0.1]:   # ground (cave sheet 20 Dec). Slide each outer edge vertex onto the smooth ellipse
    if sd(v.co + Vector((0, 0, 0.1))) < 0.3: continue   # (wall-foot edges stay where they were pulled)
    x, y = v.co.x, v.co.y; ax_ = (HM + 1.8) if CAVE else (HW + 0.6); ay_ = 3.0 * (1 + 0.18 * nz(Vector((x * 0.6, 5, 0))))
    r = math.sqrt((x / ax_) ** 2 + ((y - Y0) / ay_) ** 2)
    if r > 1e-3: v.co.x, v.co.y = x / r, Y0 + (y - Y0) / r
  for f in fb.faces:
    for l in f.loops: l[fuv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
floor = K.obj('floor', fb, M['floor'], root); floor.data.materials.append(M['apron'])
if CAVE:   # the floor stops 14 mm off the undercut wall foot: from inside, that slit looked through to the sky under the
  sb = bmesh.new(); suv_ = sb.loops.layers.uv.new('UVMap')   # model. A sub-floor 3 cm down closes it (under the floor everywhere else)
  q_ = [sb.verts.new(Vector(c_)) for c_ in ((fx0, Y0 + 0.3, -0.03), (fx1, Y0 + 0.3, -0.03), (fx1, Y0 + D + 0.4, -0.03), (fx0, Y0 + D + 0.4, -0.03))]
  f_ = sb.faces.new(q_)
  for l in f_.loops: l[suv_].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
  K.obj('subfloor', sb, M['floor'], root)

# ---------------------------------------------------------------- helpers for loose things
def lump(bm_, c, r, sq=(1.0, 1.0, 0.62), rot=0.0, seed=0.0, sub=2):
  g_ = bmesh.ops.create_icosphere(bm_, subdivisions=sub, radius=r); vs = g_['verts']
  R_ = Matrix.Rotation(rot, 3, 'Z')
  for v in vs:
    q = v.co.copy(); q = Vector((q.x * sq[0], q.y * sq[1], q.z * sq[2])); q += q.normalized() * r * 0.22 * noise.noise(q * (3.0 / r) + Vector((seed, SEED, 0)))
    v.co = c + R_ @ q
  return vs
def rest_on_floor(vs, floor_z=0.0):
  dz = floor_z - min(v.co.z for v in vs)
  for v in vs: v.co.z += dz
def clear_of_rock(vs, gap=0.012):
  for _ in range(4):
    worst = None
    for v in vs:
      s = sd(v.co)
      if s < gap and (worst is None or s < worst[0]): worst = (s, v.co.copy())
    if worst is None: return True
    loc, nrm, _, _ = RB.find_nearest(worst[1]); push = Vector((nrm.x, nrm.y, 0)); push = push.normalized() if push.length > 1e-3 else Vector((0, -1, 0))
    for v in vs: v.co += push * (gap - worst[0] + 0.004)
  return all(sd(v.co) >= gap for v in vs)
def uv_box(bm_, s=3.0):
  l_ = bm_.loops.layers.uv.get('UVMap') or bm_.loops.layers.uv.new('UVMap')
  for f in bm_.faces:
    n = f.normal
    for l in f.loops:
      co = l.vert.co
      l[l_].uv = (co.x * s, co.y * s) if abs(n.z) > 0.6 else ((co.x + co.y) * s, co.z * s)
def wall_point(xt, z=0.4):
  """where the back wall stands behind floor point (xt, 0), and its outward normal (level)"""
  o = Vector((xt * 0.5, IN_Y, z)); d = (Vector((xt, Y0 + D * g_of(xt) + 0.2, z)) - o).normalized(); p, n = wall_hit(o, d)
  if p is None or n.dot(d) > 0: return None, None      # missed, or hit the rock from inside: no wall there to use
  n = Vector((n.x, n.y, 0)).normalized(); return p, n
AVOID = []                                              # (centre xy, radius): things placed so far, kept apart
def free_spot(c, r):
  return all((c.to_2d() - a).length > r + ra for a, ra in AVOID)

# ---------------------------------------------------------------- windbreak: wattle across the mouth, fitted to the rock
BOW = 0.1 * (HW / HM) ** 2 if CAVE else 0.55          # the windbreak bows in towards its ends (cave: only a little, it stays under the arch)
def wcurve(x): return Vector((x, BREAK_Y0 + BOW * (x / HW) ** 2, 0))
def wnorm(x):
  t = Vector((1, 2 * BOW * x / HW ** 2, 0)).normalized(); return Vector((-t.y, t.x, 0))   # points inward (+y)
XP = DW / 2 + 0.06; POST_R = 0.06; ROD_R = 0.016; STAKE_R = 0.028; AMP = STAKE_R + ROD_R + 0.002; LINTEL_Z = DH + 0.08
CLEAR = AMP + ROD_R + 0.018
def reach(z, sgn):
  """how far a rod at height z runs from the middle towards side sgn before it meets the rock"""
  x = 0.0; last = None
  while abs(x) < HW + 0.5:
    p = wcurve(x); p.z = z
    if sd(p) < CLEAR: break
    last = x; x += sgn * 0.02
  return last
wb = bmesh.new(); wuv = wb.loops.layers.uv.new('UVMap')
def tube(bm_, pts, r, uvl, seg=6, cap=True):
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
  if cap: bm_.faces.new(rows_[0][::-1]); bm_.faces.new(rows_[-1])
# stakes every ~0.3 m of curve where a full-height stake fits, plus the two door posts
def arcx(x0, x1, n):
  return [x0 + (x1 - x0) * i / n for i in range(n + 1)]
rods_top = {}
# rods laid down hard on each other as they are woven (a hurdle you can't see through): each rod rests on the one below
z = 0.06; lv = 0; RODS = []; RR = {}
while z < WB_TOP:
  r_ = rnd.uniform(0.012, 0.016); zr = z + r_; RODS.append((zr, lv)); RR[lv] = r_; z = zr + r_ - 0.002; lv += 1
xl_end = {}; xr_end = {}
for zr, lv in RODS: xl_end[lv] = reach(zr, -1); xr_end[lv] = reach(zr, 1)
STAKES = []
for sgn in (-1, 1):
  x = sgn * (XP + 0.3)
  while True:
    p = wcurve(x); top = max((zr for zr, lv in RODS if (xl_end[lv] if sgn < 0 else xr_end[lv]) is not None and abs(x) <= abs(xl_end[lv] if sgn < 0 else xr_end[lv])), default=None)
    if top is None: break
    top = top + rnd.uniform(0.04, 0.12); ok = all(sd(Vector((p.x, p.y, zz))) > STAKE_R + 0.02 for zz in [0.05 + (top - 0.05) * k / 12 for k in range(13)])
    while not ok and top > 0.6:
      top -= 0.05; ok = all(sd(Vector((p.x, p.y, zz))) > STAKE_R + 0.02 for zz in [0.05 + (top - 0.05) * k / 12 for k in range(13)])
    if ok: STAKES.append((x, top))
    x += sgn * rnd.uniform(0.27, 0.33)
for x, top in STAKES:
  p = wcurve(x); tube(wb, [p + Vector((0, 0, -0.04)), p + Vector((0, 0, top - 0.03)), p + Vector((0, 0, top))], STAKE_R * rnd.uniform(0.85, 1.15), wuv, 7)
SX = sorted([x for x, _ in STAKES] + [-XP, XP])
def weave_off(x, lv):
  """in-out weave about the stakes; fades to the line at the door posts and the rod ends"""
  j = max(0, min(len(SX) - 2, sum(1 for s in SX if s <= x) - 1)); s0, s1 = SX[j], SX[j + 1]
  ph = (x - s0) / max(0.05, s1 - s0); w = math.cos(math.pi * ph + (lv + j) * math.pi)
  return AMP * w * smooth(0.0, 0.12, min(abs(abs(x) - XP), 9))
for zr, lv in RODS:
  for sgn, xend in ((-1, xl_end[lv]), (1, xr_end[lv])):
    if xend is None: continue
    x0 = sgn * (XP + POST_R + ROD_R + 0.004) if zr < LINTEL_Z + 0.09 else 0.0   # below the lintel the doorway stays open
    if (xend - x0) * sgn <= 0.05: continue
    n = max(2, int(abs(xend - x0) / 0.07)); pts = []
    for x in arcx(x0, xend, n):
      p = wcurve(x) + wnorm(x) * weave_off(x, lv); p.z = zr + 0.002 * nz(Vector((x * 4, lv, 0))); pts.append(p)
    if zr >= LINTEL_Z + 0.09 and sgn > 0: pts = pts[1:]                           # above the door the two halves meet as one rod
    tube(wb, pts, RR[lv], wuv, 5)
wind = K.obj('windbreak_wattle', wb, M['wattle'], root)
for sgn in (-1, 1):
  p = wcurve(sgn * XP); K.pole(p + Vector((0, 0, -0.05)), p + Vector((0, 0, LINTEL_Z + 0.12)), POST_R, 'door_post_%s' % ('l' if sgn < 0 else 'r'), M['bark'])
K.pole(wcurve(-XP) + Vector((-0.05, 0, LINTEL_Z)), wcurve(XP) + Vector((0.05, 0, LINTEL_Z)), 0.05, 'lintel', M['bark'])
AVOID.append((Vector((BS * 0.45, BREAK_Y0 + 0.5)), 0.95))   # the door's swing and the way in
AVOID.append((Vector((0, BREAK_Y0 - 0.9)), 0.6))       # the way up to the door
# door: hide lashed over a hazel hurdle, hung on the bed-side post, opens inward and lies back out of the way of the hearth
hinge = wcurve(BS * XP) + Vector((-BS * (POST_R + 0.035), 0.03, 0))
door = K.door(hinge, Vector((-BS, 0, 0)), DW, DH, M['hide'], {'material': 'rawhide lashed over a hazel hurdle', 'mass_kg': 7.0, 'open_deg': -100 * BS})

# ---------------------------------------------------------------- hearth: stone ring on an ash bed, a star fire burnt down
hb = bmesh.new(); RING = 0.42; NST = 11; RING_OUT = RING + 0.13
for k in range(NST):
  a = 2 * math.pi * k / NST + rnd.uniform(-0.05, 0.05); r_ = 0.1 * rnd.uniform(0.8, 1.25)
  vs = lump(hb, HEARTH + Vector((math.cos(a) * RING, math.sin(a) * RING, 0)), r_, (1.25, 1.0, 0.7), a, k); rest_on_floor(vs, 0.0)
uv_box(hb); K.obj('hearth_stones', hb, M['fire_stone'], root)
ab = bmesh.new(); auv = ab.loops.layers.uv.new('UVMap'); NA = 40; NRG = 6; rings = []
for j in range(NRG + 1):
  rr = 0.62 * j / NRG; row = []
  for k in range(NA if j else 1):
    a = 2 * math.pi * k / NA; rj = rr * (1 + 0.12 * nz(Vector((math.cos(a), math.sin(a), 0)) * 2))
    row.append(ab.verts.new(HEARTH + Vector((math.cos(a) * rj, math.sin(a) * rj, 0.008 + 0.022 * (1 - (rr / 0.62) ** 2)))))
  rings.append(row)
for k in range(NA): ab.faces.new((rings[0][0], rings[1][k], rings[1][(k + 1) % NA]))
for j in range(1, NRG):
  for k in range(NA): ab.faces.new((rings[j][k], rings[j + 1][k], rings[j + 1][(k + 1) % NA], rings[j][(k + 1) % NA]))
for f in ab.faces:
  for l in f.loops: l[auv].uv = (l.vert.co.x, l.vert.co.y)
K.obj('hearth_ash', ab, M['ash'], root)
lb = bmesh.new(); luv = lb.loops.layers.uv.new('UVMap')
for k in range(3):                                      # three charred logs pushed in as they burn
  a = 2 * math.pi * k / 3 + rnd.uniform(-0.2, 0.2); d = Vector((math.cos(a), math.sin(a), 0)); r_ = rnd.uniform(0.035, 0.045)
  tube(lb, [HEARTH + d * (0.07 + 0.03 * k) + Vector((0, 0, 0.026 + r_)), HEARTH + d * 0.27 + Vector((0, 0, 0.018 + r_))], r_, luv, 8)
K.obj('hearth_logs', lb, M['char'], root)
K.marker('use_hearth', HEARTH + Vector((0, 0, 0.05)), 'hearth', {'radius': RING + 0.12})
AVOID.append((HEARTH.to_2d(), 0.75))

# ---------------------------------------------------------------- bed: bracken heaped against the back wall under hides
BL0, BWD = min(2.6, 0.3 * WM), 1.55                    # sleeping platform for a family under the deepest part of the roof
def bed_fits(bc, tang, wn, BL_):
  for u in (-1, -0.5, 0, 0.5, 1):
    for v in (-1, 0, 1):
      if u * u + v * v > 1.3: continue
      q = bc + tang * u * BL_ / 2 + wn * v * BWD / 2
      if sd(q + Vector((0, 0, 0.15))) < 0.08: WHY['rock'] += 1; return False
      if in_swing(q, 0.2): WHY['door'] += 1; return False
      if (q - HEARTH).to_2d().length < RING_OUT + 0.55: WHY['hearth'] += 1; return False
  return True
def in_swing(q, gap):
  """is q within gap of the sector the door leaf sweeps (shut to open, about the hinge)?"""
  d = (q - hinge).to_2d()
  if d.length > DW - 0.05 + gap: return False
  a0 = math.atan2(0, -BS); a = math.atan2(d.y, d.x); mid = a0 - BS * math.radians(50)
  off = abs(math.atan2(math.sin(a - mid), math.cos(a - mid)))
  return off < math.radians(50) + math.asin(min(1.0, gap / max(d.length, gap)))
BED = None; WHY = {'rock': 0, 'door': 0, 'hearth': 0}
for shrink in (1.0, 0.9, 0.8, 0.7):
  for f in (0.42, 0.48, 0.54, 0.6, 0.66, 0.72, 0.36, 0.3):
    wp, wn = wall_point(BS * HW * f)
    if wp is None: continue
    tang = Vector((-wn.y, wn.x, 0))
    for back in (0.22, 0.3, 0.4, 0.5):
      bc = wp + wn * (back + BWD / 2); bc.z = 0
      if bed_fits(bc, tang, wn, BL0 * shrink): BED = (bc, tang, wn, BL0 * shrink); break
    if BED: break
  if BED: break
if BED is None: raise SystemExit('rock_shelter: no room for the bed at this size (seed %d, %.1f m) %s' % (SEED, WM, WHY))
bc, tang, wn, BL_ = BED
def mound(p):
  q = p - bc; u = q.dot(tang) / (BL_ / 2); v = q.dot(wn) / (BWD / 2); e = u * u + v * v
  return 0.17 * max(0.0, 1 - e) ** 0.7 * (1 + 0.12 * nz(p, 3.0)) if e < 1 else 0.0
mb = bmesh.new(); muv = mb.loops.layers.uv.new('UVMap'); NU, NV = 30, 18; top = {}; bot = {}
for i in range(NU + 1):
  for j in range(NV + 1):
    u = -1 + 2 * i / NU; v = -1 + 2 * j / NV; e = max(abs(u), abs(v))
    k_ = math.hypot(u, v); s_ = (e / k_) if k_ > 1e-6 else 0.0
    p = bc + tang * (u * s_ * BL_ / 2) + wn * (v * s_ * BWD / 2)      # square grid mapped onto the ellipse
    top[i, j] = mb.verts.new(Vector((p.x, p.y, 0.006 + mound(p)))); bot[i, j] = mb.verts.new(Vector((p.x, p.y, 0.006)))
for i in range(NU):
  for j in range(NV):
    mb.faces.new((top[i, j], top[i + 1, j], top[i + 1, j + 1], top[i, j + 1])); mb.faces.new((bot[i, j + 1], bot[i + 1, j + 1], bot[i + 1, j], bot[i, j]))
edge = [(i, 0) for i in range(NU)] + [(NU, j) for j in range(NV)] + [(i, NV) for i in range(NU, 0, -1)] + [(0, j) for j in range(NV, 0, -1)]
for a_, b_ in zip(edge, edge[1:] + edge[:1]):
  try: mb.faces.new((top[a_], bot[a_], bot[b_], top[b_]))
  except ValueError: pass
bmesh.ops.remove_doubles(mb, verts=mb.verts, dist=1e-5); bmesh.ops.recalc_face_normals(mb, faces=mb.faces)
for f in mb.faces:
  for l in f.loops: l[muv].uv = (l.vert.co.x * 1.5, l.vert.co.y * 1.5 + l.vert.co.z)
K.obj('bed_bracken', mb, M['bracken'], root)
def hide(c, ang, L, W, lift, material, name):
  """a whole pelt: body with leg flaps, neck and tail, draped over the bracken and the floor"""
  hb_ = bmesh.new(); huv = hb_.loops.layers.uv.new('UVMap'); NT, NRR = 56, 7; R_ = Matrix.Rotation(ang, 3, 'Z')
  def rim(t):
    b = 1.0 + 0.05 * nz(Vector((math.cos(t), math.sin(t), name.__len__())) * 2)
    for tc, w, h in ((0.62, 0.13, 0.34), (-0.62, 0.13, 0.34), (math.pi - 0.62, 0.13, 0.3), (-(math.pi - 0.62), 0.13, 0.3), (0.0, 0.18, 0.12), (math.pi, 0.1, 0.16)):
      dt = math.atan2(math.sin(t - tc), math.cos(t - tc)); b += h * math.exp(-(dt / w) ** 2)
    return b
  def h_at(p): return 0.006 + mound(p) + lift
  T = {}; B = {}
  cT = hb_.verts.new(Vector((c.x, c.y, h_at(c) + 0.012))); cB = hb_.verts.new(Vector((c.x, c.y, h_at(c))))
  for j in range(1, NRR + 1):
    for k in range(NT):
      t = 2 * math.pi * k / NT; rr = rim(t) * j / NRR
      p = c + R_ @ Vector((math.cos(t) * rr * L / 2, math.sin(t) * rr * W / 2, 0))
      th = 0.012 * (1 - 0.6 * (j / NRR) ** 3)            # thinner to the edges
      T[j, k] = hb_.verts.new(Vector((p.x, p.y, h_at(p) + th))); B[j, k] = hb_.verts.new(Vector((p.x, p.y, h_at(p))))
  for k in range(NT):
    hb_.faces.new((cT, T[1, k], T[1, (k + 1) % NT])); hb_.faces.new((cB, B[1, (k + 1) % NT], B[1, k]))
  for j in range(1, NRR):
    for k in range(NT):
      hb_.faces.new((T[j, k], T[j + 1, k], T[j + 1, (k + 1) % NT], T[j, (k + 1) % NT])); hb_.faces.new((B[j, (k + 1) % NT], B[j + 1, (k + 1) % NT], B[j + 1, k], B[j, k]))
  for k in range(NT): hb_.faces.new((T[NRR, k], B[NRR, k], B[NRR, (k + 1) % NT], T[NRR, (k + 1) % NT]))
  for f in hb_.faces:
    for l in f.loops: l[huv].uv = ((R_.inverted() @ (l.vert.co - c)).x / 1.2, (R_.inverted() @ (l.vert.co - c)).y / 1.2)
  return K.obj(name, hb_, material, root)
ta = math.atan2(tang.y, tang.x)
hide(bc + tang * (-0.45) + wn * 0.05, ta + 0.12, 1.75, 1.05, 0.004, M['fur'], 'bed_hide_1')
hide(bc + tang * 0.55 - wn * 0.08, ta - 0.2, 1.6, 0.95, 0.02, M['fur_dark'], 'bed_hide_2')
K.marker('use_bed', bc + Vector((0, 0, 0.2)), 'bed', {'length': round(BL_, 2), 'width': BWD, 'sleeps': 4})
AVOID.append((bc.to_2d(), max(BL_, BWD) / 2 + 0.1))

# ---------------------------------------------------------------- store corner in the low niche: water skins, a cache
for f in (0.92, 0.85, 0.78, 0.7, 0.6):
  sp, sn = wall_point(NICHE_X * f, 0.3)
  if sp is not None: break
sc_ = sp + sn * 0.7; sc_.z = 0
cb = bmesh.new(); ncs = 9
for k in range(ncs):                                    # stone-lined cache: a ring of cobbles round a pit, a flat lid on top
  a = 2 * math.pi * k / ncs; vs = lump(cb, sc_ + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, 0)), 0.085 * rnd.uniform(0.85, 1.15), (1.1, 1.0, 0.75), a, 30 + k); rest_on_floor(vs, 0.0)
lid_top = max(v.co.z for v in cb.verts)
vs = lump(cb, sc_ + Vector((0, 0, 0)), 0.3, (1.15, 1.0, 0.16), rnd.uniform(0, 3), 77, 3); rest_on_floor(vs, lid_top - 0.012)
uv_box(cb); clear_of_rock(list(cb.verts)); K.obj('store_cache', cb, M['stone'], root)
sk = bmesh.new()
for k, off in enumerate((-0.55, -0.95)):               # two water skins resting on their sides by the cache
  c = sc_ + Vector((off * 0.9, 0.35 * k - 0.1, 0)) + Vector((0, 0, 0))
  vs = lump(sk, c, 0.2, (1.25, 0.9, 0.75), 0.6 + k, 90 + k, 3)
  nk = bmesh.ops.create_cone(sk, cap_ends=True, segments=10, radius1=0.05, radius2=0.035, depth=0.16)['verts']
  for v in nk: v.co = Matrix.Rotation(math.radians(80), 3, 'Y') @ v.co + c + Matrix.Rotation(0.6 + k, 3, 'Z') @ Vector((0.27, 0, 0.0))
  rest_on_floor(vs + nk, 0.0)
uv_box(sk, 2.0); clear_of_rock(list(sk.verts)); K.obj('water_skins', sk, M['skin_bag'], root)
K.marker('use_store', sc_ + Vector((0, 0, 0.1)), 'store', {'capacity_l': 80, 'holds': ['water', 'dried meat', 'nuts']})
AVOID.append((sc_.to_2d() + Vector((-0.35, 0)), 0.85))
# spears leaning on the rock beside the store
spb = bmesh.new(); suv = spb.loops.layers.uv.new('UVMap')
for k in range(2):
  base = sc_ + sn * (0.15 + 0.12 * k) + Vector((-sn.y, sn.x, 0)) * (0.75 + 0.18 * k); base.z = 0.02
  best = None
  for back in [0.3 + 0.05 * i for i in range(14)]:
    b0 = base + sn * (back - 0.3); dirv = (-sn * back + Vector((0, 0, 2.0))).normalized()
    s = 0.0
    while s < 2.6 and sd(b0 + dirv * s) > 0.026: s += 0.01
    if 1.7 < s < 2.4: best = (b0, dirv, s); break
  if best:
    b0, dirv, s = best; tube(spb, [b0 + Vector((0, 0, 0.018)), b0 + dirv * (s - 0.008)], 0.017, suv, 7)
spears = K.obj('spears', spb, M['wood'], root) if spb.verts else None

# ---------------------------------------------------------------- firewood: stacked dry under the brow, outside by the door
fx = SS * (1.05 + 0.25 * rnd.random()); fl = 1.15; fc = wcurve(fx + SS * fl / 2); fn = wnorm(fx + SS * fl / 2); ft = Vector((fn.y, -fn.x, 0))
wd = bmesh.new(); wduv = wd.loops.layers.uv.new('UVMap'); R0 = 0.055; out = -fn       # away from the wattle, outward
FW_OFF = AMP + ROD_R + 0.03 + R0 * 5
if CAVE:   # in a cave the wood is kept dry inside, stacked against the front wall beside the mouth (store side)
  fl = 0.9; fx_ = SS * (HM + 0.15 + fl / 2); hp_, hn_ = wall_hit(Vector((fx_, IN_Y + 0.8, 0.3)), Vector((0, -1, 0)))
  fc = Vector((fx_, (hp_.y if hp_ is not None else Y0 + LIP) + 0.05, 0)); out = Vector((0, 1, 0)); ft = Vector((1, 0, 0)); FW_OFF = R0 * 5 + 0.08
rows = [(5, 0), (4, 1), (3, 2)]
for n_, lvl in rows:
  for i in range(n_):
    r_ = R0 * rnd.uniform(0.94, 1.0); yo = (i - (n_ - 1) / 2) * 2 * R0
    c = fc + out * FW_OFF + out * yo; c.z = R0 + lvl * R0 * math.sqrt(3) + 0.002
    L_ = fl * rnd.uniform(0.9, 1.0); sh = rnd.uniform(-0.06, 0.06)
    tube(wd, [c - ft * (L_ / 2 + sh), c + ft * (L_ / 2 - sh)], r_, wduv, 9)
if CAVE: clear_of_rock(list(wd.verts), 0.02)
K.obj('firewood_stack', wd, M['bark'], root)
AVOID.append(((fc + out * FW_OFF).to_2d(), 0.75))

# ---------------------------------------------------------------- roof-fall stones along the wall foot
tb = bmesh.new()
for i, x in enumerate(XS):
  if abs(x) > HW * 0.93 or rnd.random() < 0.55 or abs(x) < 0.5: continue
  p, n = wall_point(x, 0.25)
  if p is None: continue
  r_ = rnd.uniform(0.06, 0.2) if rnd.random() < 0.75 else rnd.uniform(0.2, 0.3); c = Vector((p.x, p.y, 0)) + n * (r_ * 1.3 + 0.02)
  if not free_spot(c, r_ * 1.3): continue
  vs = lump(tb, c, r_, (1.3, 1.0, 0.6), rnd.uniform(0, 6), 200 + i); rest_on_floor(vs, -0.004)
  if not clear_of_rock(vs): bmesh.ops.delete(tb, geom=vs, context='VERTS')
uv_box(tb, 1.5); K.obj('fallen_stones', tb, M['stone'], root)
if CAVE:   # breakdown: angular blocks that fell from the vault (the scars above), lying where they landed by the walls,
  def block(bm_, c, r, sq, seed):   # and rubble. A block is the hull of points on a squashed ellipsoid: flat fracture faces
    import random as _r; g_ = _r.Random(seed); pts = []
    for _ in range(16):
      v = Vector((g_.gauss(0, 1), g_.gauss(0, 1), g_.gauss(0, 1))).normalized() * r * g_.uniform(0.75, 1.0)
      pts.append(bm_.verts.new(c + Vector((v.x * sq[0], v.y * sq[1], v.z * sq[2]))))
    h_ = bmesh.ops.convex_hull(bm_, input=pts); hv_ = {v for f in h_['geom'] if isinstance(f, bmesh.types.BMFace) for v in f.verts}
    bmesh.ops.delete(bm_, geom=[v for v in pts if v not in hv_], context='VERTS')
    vs = list({v for f in h_['geom'] if isinstance(f, bmesh.types.BMFace) for v in f.verts}); bmesh.ops.recalc_face_normals(bm_, faces=[f for f in h_['geom'] if isinstance(f, bmesh.types.BMFace)])
    return vs
  bb = bmesh.new(); placed = 0; tries = 0
  while placed < 9 and tries < 120:
    tries += 1; xt = rnd.uniform(-HW * 0.85, HW * 0.85); p, n = wall_point(xt, 0.3)
    if p is None: continue
    r_ = rnd.uniform(0.28, 0.6) if placed < 6 else rnd.uniform(0.15, 0.28)
    c = Vector((p.x, p.y, 0)) + n * (r_ * 1.25 + 0.03)
    if not free_spot(c, r_ * 1.3) or (c - HEARTH).to_2d().length < 1.4: continue
    vs = block(bb, c + Vector((0, 0, r_)), r_, (rnd.uniform(1.0, 1.5), rnd.uniform(0.8, 1.2), rnd.uniform(0.45, 0.7)), SEED * 100 + tries)
    rest_on_floor(vs, -0.03)
    if not clear_of_rock(vs): bmesh.ops.delete(bb, geom=vs, context='VERTS'); continue
    AVOID.append((c.to_2d(), r_ * 1.3)); placed += 1
  for i in range(70):   # rubble and spalls along the wall feet and in the corners
    xt = rnd.uniform(-HW * 0.92, HW * 0.92); p, n = wall_point(xt, 0.2)
    if p is None: continue
    r_ = rnd.uniform(0.03, 0.11); c = Vector((p.x, p.y, 0)) + n * (r_ + 0.02 + abs(rnd.gauss(0, 0.25)))
    if not free_spot(c, r_) or (c - HEARTH).to_2d().length < 1.0: continue
    vs = block(bb, c + Vector((0, 0, r_)), r_, (1.2, 1.0, 0.6), SEED * 1000 + i); rest_on_floor(vs, -0.006)
    if not clear_of_rock(vs): bmesh.ops.delete(bb, geom=vs, context='VERTS')
  for v in [v for v in bb.verts if not v.link_faces]: bb.verts.remove(v)
  uv_box(bb, 1.2); K.obj('breakdown_blocks', bb, M['stone'], root)

if CAVE:   # the cave floor is not a plane: trodden hollows and humps, and a talus of grit banked against the wall feet.
  # Kept level (0) under everything that stands on it, so nothing floats or sinks.
  fl_me = floor.data; T_ = floor.matrix_world.inverted()
  STAND = [(a.to_2d() if hasattr(a, 'to_2d') else a, r_) for a, r_ in AVOID] + [(HEARTH.to_2d(), RING_OUT + 0.25), (bc.to_2d(), max(BL_, BWD) / 2 + 0.2), (sc_.to_2d(), 0.9)]
  for v in fl_me.vertices:
    w_ = floor.matrix_world @ v.co
    if w_.y < Y0 + 0.2: continue                       # outside: the apron keeps its own litter
    keep = min([smooth(r_, r_ + 0.35, (w_.to_2d() - a).length) for a, r_ in STAND] + [1.0])
    s_ = sd(Vector((w_.x, w_.y, 0.1)))
    talus = 0.07 * smooth(0.6, 0.05, s_) * (0.6 + 0.4 * nz(w_, 1.3))
    hump = 0.03 * nz(w_, 0.8) + 0.012 * nz(w_, 3.0)
    w_.z = 0.005 + keep * max(-0.025, hump + talus); v.co = T_ @ w_
  fl_me.update()
# ---------------------------------------------------------------- where people sit, and places for the band's camp things
K.marker('use_sit', HEARTH + Vector((0.9 * BS, -0.15, 0)), 'sit', {'height': 0.0})
K.marker('use_sit_2', HEARTH + Vector((-0.15 * SS, -0.9, 0)), 'sit', {'height': 0.0})
SLOTS = [('fire_pit', Vector((1.7 * BS, Y0 - 1.9, 0)), 1.25, 'cooking fire with its bench, out under the sky'),
         ('smoking_rack', Vector((2.7 * SS, Y0 - 1.0, 0)), 0.75, 'fish hung over a smoulder, beside the brow, downwind of the door'),
         ('fish_catch', Vector((0.3 * BS, Y0 - 2.4, 0)), 0.45, "the morning's catch by the outside fire"),
         ('knapping_kit', HEARTH + Vector((0.75 * BS, -0.75, 0)), 0.45, 'worked sitting by the hearth'),
         ('forage_tray', sc_ - sn * 0.15 + Vector((-SS * 0.75, 0, 0)), 0.3, 'set down by the store'),
         ('tally_sticks', bc + wn * (BWD / 2 + 0.25) + tang * 0.6, 0.2, 'kept by the bed')]
for item, p, r_, why in SLOTS:
  K.marker('place_' + item, p, 'place', {'item': item, 'from': 'household/camp.py (duet/era1-camp-items)', 'radius': r_, 'why': why})
# ---- b3 building-form (FORM_DOOR, FORM_GROUND; FORM=0 = the old build): the doorway was two round sticks and a pole
# with a flat light slab hung in it, and the windbreak stood on the floor like a fence on a table. Now: adzed jambs and
# a squared lintel, the door a woven hurdle with a rawhide lashed over its outside, a worn stone at the threshold, dry
# soil and leaf litter banked against the wattle's foot (under the brow nothing grows), and a line of grass along the
# drip line out front where the rain off the brow falls. Built after everything else, from its own random stream.
import form as FM
if FM.on('FORM_DOOR') or FM.on('FORM_GROUND'):
  F = FM.Form(K.obj, {'soil': FM.vc_mat(K.tint(K.mat('litter_soil', 'brown_mud_02'), (0.9, 0.82, 0.72))), 'grass': FM.vc_mat(FM.flat_mat('grass_blades', (0.31, 0.36, 0.15), 0.75)),
                      'stone': K.mat('step_stone', 'rock_face_03'), 'wood': M['wood'], 'bark': M['bark'], 'clay': M['bark']}, root, SEED)
  def HEWN_(w, d, ch):   # squared timber, each face a run of points so smooth shading keeps it flat, corners waney
    q_ = FM.sec_hewn(w, d, ch); out_ = []
    for k_ in range(len(q_)):
      a_, b_ = Vector(q_[k_]), Vector(q_[(k_ + 1) % len(q_)]); out_.append(tuple(a_))
      if (b_ - a_).length > 0.05: out_ += [tuple(a_ + (b_ - a_) * t_) for t_ in (0.08, 0.92)]
    return out_
  dmid = wcurve(0.0); dn = wnorm(0.0); dside = Vector((dn.y, -dn.x, 0))
  if FM.on('FORM_DOOR'):
    for nm in ('door_post_l', 'door_post_r', 'lintel'):
      o_ = bpy.data.objects.get(nm); me_ = o_.data; bpy.data.objects.remove(o_); bpy.data.meshes.remove(me_)
    for nm, sgn in (('door_post_l', -1), ('door_post_r', 1)):
      A_ = FM.Acc(); p_ = wcurve(sgn * XP); tg_ = Vector((1, 2 * BOW * p_.x / HW ** 2, 0)).normalized()
      FM.tube(A_, FM.line(p_ + Vector((0, 0, -0.035)), p_ + Vector((0, 0, LINTEL_Z - 0.066)), 8), HEWN_(0.12, 0.15, 0.016), tg_, seed=SEED + (3 if sgn < 0 else 6), wob=0.03)
      A_.done(K.obj, nm, M['wood'], root)
    A_ = FM.Acc(); pl_, pr_ = wcurve(-XP - 0.05), wcurve(XP + 0.05); pl_.z = pr_.z = LINTEL_Z
    FM.tube(A_, FM.line(pl_, pr_, 8), HEWN_(0.13, 0.15, 0.016), Vector((0, 0, 1)), seed=SEED + 7, wob=0.03)
    A_.done(K.obj, 'lintel', M['wood'], root)
    panel = next(c_ for c_ in door.children if c_.name.startswith('door_panel')); W_, H_, t_ = DW - 0.05, DH - 0.05, 0.05
    F.hurdle(panel, W_, H_, t_, z0=0.02, mat=M['wattle'])
    # rawhide over the hurdle's outside: hangs from the top rod in soft vertical folds, edges ragged, a little short of the foot
    hb_ = bmesh.new(); huv = hb_.loops.layers.uv.new('UVMap'); ob_ = BS; NX, NZ = 14, 12; rows_ = []
    for j in range(NZ + 1):
      zt_ = j / NZ; row = []
      for i in range(NX + 1):
        u_ = i / NX
        sw_ = 0.035 * noise.noise(Vector((zt_ * 3, SEED, 2.0 + (u_ > 0.5)))) * (1 - zt_ ** 3) if i in (0, NX) else 0.0   # the hide's own outline at its sides
        x_ = 0.05 + (W_ - 0.1) * u_ + sw_ * (1 if i == 0 else -1)
        bot_ = 0.02 + H_ * (0.17 + 0.1 * (0.5 + 0.5 * noise.noise(Vector((u_ * 3.2, SEED, 1.0)))) + 0.06 * math.sin(u_ * math.pi) ** 2)   # ragged lobes where the legs were
        z_ = bot_ + (0.02 + H_ - 0.04 - bot_) * zt_
        fold = 0.03 * (0.5 + 0.5 * math.sin(u_ * math.pi * 3.4 + SEED)) ** 1.5 * (0.3 + 0.7 * (1 - zt_)) + 0.012 * math.sin(u_ * math.pi) * (1 - zt_) * zt_ * 4 + 0.004 * noise.noise(Vector((u_ * 9, zt_ * 4, SEED)))
        row.append(hb_.verts.new(Vector((x_, ob_ * (0.038 + max(0.0, fold)), z_))))
      rows_.append(row)
    for j in range(NZ):
      for i in range(NX):
        q_ = (rows_[j][i], rows_[j][i + 1], rows_[j + 1][i + 1], rows_[j + 1][i]); f_ = hb_.faces.new(q_ if ob_ > 0 else q_[::-1])
        for l in f_.loops: l[huv].uv = (l.vert.co.x * 1.5, l.vert.co.z * 1.5)
    back_ = [[hb_.verts.new(v.co - Vector((0, ob_ * 0.004, 0))) for v in row] for row in rows_]   # the hide's own thickness: a back face 4 mm in
    for j in range(NZ):
      for i in range(NX):
        q_ = (back_[j][i], back_[j + 1][i], back_[j + 1][i + 1], back_[j][i + 1]); f_ = hb_.faces.new(q_ if ob_ > 0 else q_[::-1])
        for l in f_.loops: l[huv].uv = (l.vert.co.x * 1.5, l.vert.co.z * 1.5)
    K.obj('door_hide', hb_, M['fur'], door)   # hair side out, a mottled brown: the bare flat slab read as a painted board
    A_ = FM.Acc()   # rawhide thongs over the top rod, every hand's width
    for k_ in range(6):
      xk = 0.09 + (W_ - 0.18) * k_ / 5; zk = 0.02 + H_ - 0.03
      FM.tube(A_, [Vector((xk, ob_ * 0.044, zk - 0.03)), Vector((xk, ob_ * 0.046, zk + 0.004)), Vector((xk + 0.01, ob_ * 0.03, zk + 0.024)), Vector((xk + 0.015, -ob_ * 0.036, zk + 0.02)), Vector((xk + 0.02, -ob_ * 0.04, zk - 0.02))], FM.sec_round(0.0055, 6), Vector((1, 0, 0)), seed=SEED + k_)
    A_.done(K.obj, 'door_hide_ties', M['skin_bag'], door)
    A_ = FM.Acc(); F.slab(A_, dmid - dn * 0.4, -dn, 0.6, DW + 0.1, 0.07, dish=0.02, top=0.04, seed=SEED + 11); A_.done(K.obj, 'door_step', F.M['stone'], root)
  if FM.on('FORM_GROUND'):
    FWC = (fc + out * FW_OFF).to_2d()
    xa_, xb_ = min(v for v in xl_end.values() if v is not None), max(v for v in xr_end.values() if v is not None)
    nS = max(8, int((xb_ - xa_) / 0.1)); smp_ = []
    for i in range(nS + 1):
      x_ = xa_ + 0.15 + (xb_ - xa_ - 0.3) * i / nS; n_ = -wnorm(x_); smp_.append((wcurve(x_) + n_ * 0.1, n_))
    def fl_(p):
      v = math.exp(-(max(0.0, abs(p.x) - XP - 0.1) / 0.25) ** 2)
      return max(v, 1.0 if (p.to_2d() - FWC).length < 0.85 else 0.0)
    F.skirt(smp_, width=(0.35, 0.6), bank=0.05, drip=None, flatten=fl_, name='soil_bank_wattle_foot', inner=-0.008, tread=0.006, closed=False)
    keep_ = [(s_[1].to_2d(), s_[2] + 0.25) for s_ in SLOTS] + [(FWC, 0.9), (Vector((0, BREAK_Y0 - 0.9)), 0.9), (dmid.to_2d() - dn.to_2d() * 0.5, 0.8)]
    spots_ = []; rq_ = F.rnd; XG_ = (HM + 1.2) if CAVE else HW; x_ = -XG_ + 0.3
    while x_ < XG_ - 0.3:   # the drip line: rain off the brow falls here, the only grass in front of the shelter
      yb_ = Y0 - 0.15 + rq_.uniform(-0.25, 0.15); q_ = Vector((x_, yb_, 0.0))
      if apron_keep(x_, yb_) and all((q_.to_2d() - c_).length > r_ for c_, r_ in keep_): spots_.append((q_, rq_.uniform(0.1, 0.22), rq_.uniform(0.18, 0.4), Vector((0, -1, 0))))
      x_ += rq_.uniform(0.18, 0.4)
    F.tufts(spots_, name='drip_line_grass')
CAVE_TW = {'mouth_width_m': round(2 * HM, 2), 'mouth_h': round(MZ, 2), 'chamber_width_m': WM, 'lip_m': round(LIP, 2), 'vault_h': round(ZB, 2),
           'smoke': 'roof, upper walls, arch and the face above the mouth blackened by hearth smoke (vertex colour over the rock scan)',
           'solid_rock': ['rock_wall']} if CAVE else {'mouth_width_m': WM}
root['tw'] = json.dumps({'kind': 'building', 'era': 'I', 'type': 'cave_dwelling' if CAVE else 'rock_shelter_camp', 'enterable': True, **CAVE_TW, 'depth_m': round(D, 2),
                         'brow_h': round(ZB, 2), 'back_wall_h': round(ZW, 2), 'cliff_h': round(ZT, 2), 'front_az': DOOR_AZ, 'door_width': DW, 'door_height': DH,
                         'windbreak_h': WB_TOP, 'interior_floor_z': 0.0, 'bedded_m': 0.05,
                         'set_into': 'a hillside: the cliff is a shell like a cliff scan, its flanks sink into the ground, its back is open below 2 m where the slope takes over',
                         'camp_items': [{'item': s[0], 'at': [round(s[1].x, 2), round(s[1].y, 2)], 'radius': s[2]} for s in SLOTS],
                         'materials': ['rock_face_03', 'mossy_rock', 'brown_mud_02', 'forest_ground_04', 'burned_ground_01', 'bark_brown_01', 'rough_wood', 'brown_leather', 'leather_white', 'thatch_roof_angled'],
                         'sources': 'Poly Haven CC0 scans; form from how real shelters weather (soft beds cut back under a hard cap bed)'})
for o in sc.objects: o.select_set(True)
# bmesh colour layers come out with NO active colour attribute; export_vertex_color='ACTIVE' then writes a white COLOR_0
# and our weathering as COLOR_1, which every importer ignores (13 Dec: all building weathering was invisible since 12 Dec)
for _o in bpy.data.objects:
  if _o.type == 'MESH' and len(_o.data.color_attributes) and not _o.data.color_attributes.active_color:
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
print('CAVE_DONE' if CAVE else 'ROCK_SHELTER_DONE', OUT, json.dumps({'W': WM, 'D': round(D, 2), 'brow': round(ZB, 2), 'back': round(ZW, 2), 'stakes': len(STAKES), 'rods': len(RODS)}))
