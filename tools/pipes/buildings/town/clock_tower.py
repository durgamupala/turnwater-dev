# Town clock tower (Deadstill town round, id town_clock_tower): the landmark the player rides to and climbs, seen from
# the street at 2-10 m, from a car, from the fields ~50 m up, and looked out FROM at its top. Original design, a late
# 19th-century hill-town tower of Veyra:
#   street (z -0.34) - two worn steps to a stone threshold (z 0 = ground-floor level) - boarded oak door in a dressed
#   surround, deep 0.9 m reveal, opening into a limewashed ground room with a timber ladder-stair up to a hatch
#   rubble shaft with ashlar quoins (long-and-short, 0.4 m courses), three string courses, small windows with deep
#   reveals (dressed jambs, sloped sills with a drip, lintels), real glass and a dark room box behind it
#   ashlar clock stage with four painted iron dials (no numerals, no text), copper bezels; hands are separate nodes
#   clock_{hour,minute}_{s,e,n,w} pivoting at the dial centre (tw 'clock' gives the rule)
#   ashlar belfry, two round-headed openings a face with voussoirs, bell-boards (louvres) in their lower part and the
#   bronze bell (node 'bell', pivot on its headstock axle) visible above them
#   corbel table, stone gallery deck with lead spouts, an iron railing all round, a stone drum with its stair door and
#   a slate spire with lead hip rolls, copper ball finial and a turning vane (node 'vane'); 'lookout' empty at standing
#   eye height on the north walkway (tw use 'look')
#   weathering as COLOR_0 (linear multiplier of the shared atlas): rising damp and moss at the base, rain streaks under
#   every sill and course, soot under the projections, verdigris washed down from the copper bezels and the finial
# One shared atlas material (town/atlas.py) + window glass. LOD0 ~13k tris; LOD1 (LOD=1) ~2k for beyond 40 m.
#   python3 clock_tower.py -- CELLS_JSON ATLAS_DIR OUT.glb [LOD]        (bpy 5.x module or blender -b -P)
import bpy, sys, os, math, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mesh as K
from mathutils import Vector, Matrix, noise

A_ = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
CELLS, ATL, OUT = A_[0], A_[1], A_[2]; LOD = int(A_[3]) if len(A_) > 3 else 0
ID = 'town_clock_tower'; SEED = 22; rnd = random.Random(SEED)
AT = K.Atlas(CELLS)
L0 = LOD == 0

# ---------------------------------------------------------------- dimensions (m, Blender Z up, door faces -Y = south)
Z_ST = -0.34            # street at the door steps; z 0 = threshold and ground-floor level
H = 2.8                 # shaft half width (5.6 m square)
T0 = 0.9                # wall thickness at the base (ground room 3.8 m square)
PL_P, PL_TOP, PL_SLOPE = 0.14, 0.70, 0.82   # plinth projection, top of its face, top of its weathering slope
QC = 0.4                # quoin / course height
SC = [PL_SLOPE + 12 * QC, PL_SLOPE + 12 * QC + 0.28 + 13 * QC, PL_SLOPE + 12 * QC + 0.28 + 13 * QC + 0.28 + 10 * QC]   # string course bottoms
SCH, SCP = 0.28, 0.10   # string course height, projection
Z_CLK0 = SC[2] + SCH    # clock stage
Z_CLK1 = Z_CLK0 + 4.0
Z_DIAL = Z_CLK0 + 2.0; DR = 1.0
Z_BEL0 = Z_CLK1 + SCH   # belfry (string course SC4 below it)
Z_DECK0 = Z_BEL0 + 3.68; Z_DECK = Z_DECK0 + 0.22; DH = 3.2   # gallery deck slab, its top, outer half width
TB = 0.6                # belfry wall thickness
DRUM = 1.7; Z_DRUM1 = Z_DECK + 2.16; Z_SP0 = Z_DRUM1 + 0.18; SPH = 1.85; Z_APEX = Z_SP0 + 6.1
ROOM_H = 3.4            # ground room ceiling
SIDES = {'s': Vector((0, -1, 0)), 'e': Vector((1, 0, 0)), 'n': Vector((0, 1, 0)), 'w': Vector((-1, 0, 0))}

def face_plane(side, half, z0=0.0, inward=False):
  N = SIDES[side] * (-1 if inward else 1); U = Vector((0, 0, 1)).cross(N)
  return K.Plane(SIDES[side] * half + Vector((0, 0, z0)) * 0, U, (0, 0, 1))

# ---------------------------------------------------------------- weathering (COLOR_0)
STAINS = []   # dicts: n, a, b (along the face), zt, L, s, kind
COURSES = []  # z of projecting courses: grime gathers under them
WEAR = []     # (x0, y0, x1, y1, z): polished, cleaner tread centres
PASS = [0]   # pass 0 only gathers the stains (colour is computed as faces are made, so every streak must be known first)
def stain(side_n, a, b, zt, L, s, kind='rain'):
  if PASS[0]: return
  STAINS.append({'n': Vector(side_n).normalized(), 'a': min(a, b), 'b': max(a, b), 'zt': zt, 'L': L, 's': s, 'kind': kind})
def along(p, n):
  return p.x if abs(n.y) >= abs(n.x) else p.y
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def W(p, n):
  z = p.z
  t = 0.9 + 0.1 * noise.noise(p * 0.31) + 0.04 * noise.noise(p * 1.37 + Vector((3, 1, 7)))
  hv = 0.06 * noise.noise(p * 0.19 + Vector((5, 8, 2)))   # macro warm/cool drift across the faces: no two tile repeats alike
  r, g, b = t * (1 + hv), t, t * (1 - hv)
  if n.z < 0.6:
    wet = max(0.0, -n.x) * 0.06 + max(0.0, n.y) * 0.05               # weather (west) and shade (north) sides
    r *= 1 - wet; g *= 1 - wet * 0.6; b *= 1 - wet * 1.1
    # rising damp, green algae and moss at the foot (worst on the shaded north and west)
    hb = smooth(1.0 - (z - Z_ST) / 1.25) ** 1.4
    m = hb * (0.55 + 0.45 * noise.noise(p * 2.3 + Vector((9, 2, 1)))) * (0.75 + 0.45 * max(0.0, n.y) + 0.3 * max(0.0, -n.x))
    m = max(0.0, min(1.0, m))
    r *= 1 - 0.5 * m; g *= 1 - 0.36 * m; b *= 1 - 0.5 * m   # dark olive, not yellow
    for zc in COURSES:   # grime held under every projecting course, fading down the wall
      d = zc - z
      if -0.01 < d < 0.9: f = (1 - d / 0.9) ** 1.6 * 0.3; r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.9
    if z > Z_CLK0: f = 0.05 + 0.05 * smooth((z - Z_CLK0) / 6); r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.9   # town smoke higher up
  else:
    up = max(0.0, n.z)   # tops: lichen and dirt on ledges, sills, deck
    if z > 0.2:
      l = up * (0.25 + 0.2 * noise.noise(p * 3.1)); r *= 1 - 0.18 * l; g *= 1 - 0.05 * l; b *= 1 - 0.3 * l
  for st in STAINS:
    if n.dot(st['n']) < 0.72: continue
    a = along(p, st['n']) * (1 if (st['n'].x > 0.5 or st['n'].y < -0.5) else 1)
    if not (st['a'] - 0.06 <= a <= st['b'] + 0.06): continue
    if not (st['zt'] - st['L'] - 0.01 <= z <= st['zt'] + 0.02): continue
    e = min(smooth((a - st['a'] + 0.06) / 0.12), smooth((st['b'] + 0.06 - a) / 0.12))
    h = smooth((z - (st['zt'] - st['L'])) / st['L']) ** 0.8
    f = st['s'] * e * h * (0.8 + 0.25 * noise.noise(Vector((a * 7.0, z * 0.7, 3.0))))
    f = max(0.0, min(1.0, f))
    if st['kind'] == 'rain': r *= 1 - 0.42 * f; g *= 1 - 0.42 * f; b *= 1 - 0.38 * f
    elif st['kind'] == 'clean': r = r + (1 - r) * 0.35 * f; g = g + (1 - g) * 0.35 * f; b = b + (1 - b) * 0.33 * f
    else: r *= 1 - 0.55 * f; g *= 1 - 0.1 * f; b *= 1 - 0.28 * f   # verdigris: copper salts wash blue-green
  for (x0, y0, x1, y1, zz) in WEAR:
    if abs(z - zz) < 0.03 and n.z > 0.7 and x0 <= p.x <= x1 and y0 <= p.y <= y1:
      c = min(smooth((p.x - x0) / 0.3), smooth((x1 - p.x) / 0.3)); r = min(1, r + 0.12 * c); g = min(1, g + 0.11 * c); b = min(1, b + 0.1 * c)
  return (max(0.05, min(1.0, r)), max(0.05, min(1.0, g)), max(0.05, min(1.0, b)))
def W_dark(p, n):   # chambers seen through louvres and glass
  c = W(p, n); return (c[0] * 0.55, c[1] * 0.55, c[2] * 0.55)

TW = K.MB('tower_wall', W)          # all masonry, roof, timber, iron fixed to the tower
GL = K.MB('tower_glass', lambda p, n: (1, 1, 1))
GRID = (2.0, 2.0)   # colour grid = half the rubble repeat (cuts coincide)
def local_for(side, inward=False):
  """stain rectangles on a face, in its plane u (S, E: +x, +y; N, W: -x, -y; inner faces run the other way)"""
  N = SIDES[side]; sg = (1 if side in ('s', 'e') else -1) * (-1 if inward else 1); out = []
  for st in STAINS:
    if st['n'].dot(N) > 0.9: out.append(tuple(sorted((sg * st['a'], sg * st['b']))) + (st['zt'] - st['L'], st['zt']))
  return out
FLIP = {'rubble': 2, 'ashlar': 1}   # mirrored tiles break the repeat (ashlar only in u: its courses must stay level)
def R(*a, **k): k.setdefault('grid', GRID); k.setdefault('flip', FLIP.get(a[5], 0)); return K.region(TW, AT, *a, **k)
def Pl(*a, **k): k.setdefault('grid', (0.45, 0.5) if L0 else (2.0, 2.0)); return K.poly(TW, AT, *a, **k)
def HX(c, cell='dressed', mb=None, skip=()): K.hexa(mb or TW, AT, c, cell, rnd, skip=skip)
JOINT = 0.004   # open joint between dressed stones: its shaded slit is the mortar line
def STONES(pl, u0, u1, v0, v1, w0, w1, nu=1, nv=1, nw=1, skip=(), cell='dressed'):
  """a dressed member (jamb, lintel, sill) laid as nu x nv x nw separate stones with open joints, each small enough for
  a dressed crop at true scale (the quoins' texel density: review batch8 'entrance reads pasted on')"""
  for i in range(nu):
    for j in range(nv):
      for k in range(nw):
        a = u0 + (u1 - u0) * i / nu + (JOINT / 2 if i else 0); b_ = u0 + (u1 - u0) * (i + 1) / nu - (JOINT / 2 if i < nu - 1 else 0)
        c = v0 + (v1 - v0) * j / nv + (JOINT / 2 if j else 0); d = v0 + (v1 - v0) * (j + 1) / nv - (JOINT / 2 if j < nv - 1 else 0)
        e = w0 + (w1 - w0) * k / nw + (JOINT / 2 if k else 0); f = w0 + (w1 - w0) * (k + 1) / nw - (JOINT / 2 if k < nw - 1 else 0)
        sk = tuple(x for x in skip if not (x == 4 and k > 0) and not (x == 2 and k < nw - 1))   # back skipped on the back layer only, front on the front
        HX(K.frame8(pl, a, b_, c, d, e, f), cell, skip=sk)
def BAR(p0, p1, a, b, cell='iron', up=(0, 0, 1), mb=None, skip=()): K.bar(mb or TW, AT, cell, p0, p1, a, b, up=up, rnd=rnd, skip=skip)

# ---------------------------------------------------------------- openings
# each: side, u centre (along the outer face's U), sill/base z, width, height
WINDOWS = [('s', 0.0, 6.45, 0.7, 1.3), ('s', 0.0, 12.3, 0.3, 1.0),
           ('e', -0.55, 4.25, 0.6, 1.1), ('e', 0.45, 8.1, 0.7, 1.35), ('e', 0.0, 12.45, 0.5, 1.15),
           ('n', 0.5, 4.6, 0.55, 1.0), ('n', -0.35, 7.45, 0.7, 1.4), ('n', 0.2, 12.6, 0.3, 1.0),
           ('w', 0.05, 3.95, 0.6, 1.2), ('w', 0.3, 8.9, 0.7, 1.4), ('w', -0.2, 12.1, 0.3, 1.05)]
DOOR = (1.2, 2.4)   # opening width, height (s face, centred)
DJ = 0.3            # door jamb stone width
def window_holes(u, zs, w, h):   # only the opening: the dressed surround stands proud of a continuous wall face
  return [(u - w / 2, u + w / 2, zs, zs + h)]
DOOR_HOLES = [(-DOOR[0] / 2, DOOR[0] / 2, -1.0, DOOR[1])]

def window(side, u, zs, w, h):
  pl = face_plane(side, H); D_G = 0.34   # glass plane depth (deep reveal)
  wd = 0.035 if L0 else 0.0
  # sill: sloped top, drip under the nose, runs into the wall to the glass
  q = lambda uu, vv, ww: tuple(pl.p(uu, vv, ww))
  u0, u1 = u - w / 2 - 0.18, u + w / 2 + 0.18
  ns = 2 if (L0 and u1 - u0 > 0.8) else 1   # two sill stones under a wide window (one crop each at true scale)
  for i in range(ns):
    a_, b_ = u0 + (u1 - u0) * i / ns + (JOINT / 2 if i else 0), u0 + (u1 - u0) * (i + 1) / ns - (JOINT / 2 if i < ns - 1 else 0)
    HX([q(a_, zs - 0.12, 0.07), q(b_, zs - 0.12, 0.07), q(b_, zs - 0.12, -D_G), q(a_, zs - 0.12, -D_G),
        q(a_, zs - 0.035, 0.07), q(b_, zs - 0.035, 0.07), q(b_, zs, -D_G), q(a_, zs, -D_G)], skip=(4,))
  # jambs in two or three stones a side, head lintel
  n = 2 if L0 else 1
  for sgn in (-1, 1):
    ua, ub = (u + sgn * w / 2, u + sgn * (w / 2 + 0.16))
    for k in range(n):
      HX(K.frame8(pl, min(ua, ub), max(ua, ub), zs + h * k / n, zs + h * (k + 1) / n, -D_G, 0.03), skip=(4,))
  STONES(pl, u - w / 2 - 0.22, u + w / 2 + 0.22, zs + h, zs + h + 0.26, -D_G, 0.03, nu=(3 if w > 0.45 else 2) if L0 else 1, skip=(4,))   # flat-arch head
  # the room behind the glass (closed box, dark): no see-through tower shell
  bk = -0.86
  R(pl, u - w / 2, u + w / 2, zs, zs + h, 'soot', w=bk)
  for (a, b_, c, d, ax) in ((u - w / 2, u - w / 2, zs, zs + h, 'L'), (u + w / 2, u + w / 2, zs, zs + h, 'R')):
    p0 = pl.p(a, c, -D_G); TW.face([tuple(pl.p(a, c, -D_G)), tuple(pl.p(a, c, bk)), tuple(pl.p(a, d, bk)), tuple(pl.p(a, d, -D_G))][::(1 if ax == 'L' else -1)],
                                  [AT.uv('soot', 0, 0), AT.uv('soot', 0.25, 0), AT.uv('soot', 0.25, 0.5), AT.uv('soot', 0, 0.5)][::(1 if ax == 'L' else -1)])
  for (zz, sgn) in ((zs, 1), (zs + h, -1)):
    pts = [tuple(pl.p(u - w / 2, zz, -D_G)), tuple(pl.p(u + w / 2, zz, -D_G)), tuple(pl.p(u + w / 2, zz, bk)), tuple(pl.p(u - w / 2, zz, bk))]
    TW.face(pts[::sgn], [AT.uv('soot', 0, 0), AT.uv('soot', 0.3, 0), AT.uv('soot', 0.3, 0.25), AT.uv('soot', 0, 0.25)][::sgn])
  # glass + glazing bars (painted iron casement)
  GL.face([tuple(pl.p(u - w / 2, zs, -D_G + 0.01)), tuple(pl.p(u + w / 2, zs, -D_G + 0.01)), tuple(pl.p(u + w / 2, zs + h, -D_G + 0.01)), tuple(pl.p(u - w / 2, zs + h, -D_G + 0.01))],
          [AT.uv('dial', 0.5, 0.5)] * 4)
  if L0:
    fb = 0.0; wg = -D_G + 0.035
    if w > 0.45: HX(K.frame8(pl, u - 0.016, u + 0.016, zs, zs + h, -D_G + 0.008, wg - 0.008), 'iron', skip=(0, 1, 4))
    nb = 2 if h > 1.2 else 1
    for k in range(nb):
      zz = zs + h * (k + 1) / (nb + 1)
      HX(K.frame8(pl, u - w / 2, u + w / 2, zz - 0.016, zz + 0.016, -D_G + 0.008, wg - 0.008), 'iron', skip=(3, 4, 5))
  N = SIDES[side]
  stain(N, *sorted((along(pl.p(u - w / 2 - 0.12, 0), N), along(pl.p(u + w / 2 + 0.12, 0), N))), zs - 0.12, 1.4 + rnd.random() * 1.2, 0.75)
  for sgn in (-1, 1): stain(N, *sorted((along(pl.p(u + sgn * (w / 2 + 0.12), 0), N), along(pl.p(u + sgn * (w / 2 + 0.2), 0), N))), zs - 0.12, 2.2 + rnd.random(), 0.5)

# ---------------------------------------------------------------- base: plinth, steps, threshold, door surround
def plinth():
  for side in SIDES:
    pl = face_plane(side, H + PL_P)
    holes = [(-DOOR[0] / 2 - DJ + 0.06, DOOR[0] / 2 + DJ - 0.06, -1.0, 2.0)] if side == 's' else []   # to the short jamb stones' edge
    R(pl, -(H + PL_P), H + PL_P, Z_ST, PL_TOP, 'ashlar', holes=holes, off=(0.0, 0.42 - Z_ST))
    # weathering slope: a trapezoid from the plinth face back to the wall
    N = SIDES[side]; U = Vector((0, 0, 1)).cross(N); V = (Vector((0, 0, PL_SLOPE - PL_TOP)) - N * PL_P).normalized(); L = math.hypot(PL_P, PL_SLOPE - PL_TOP)
    sp = K.Plane(N * (H + PL_P) + Vector((0, 0, PL_TOP)), U, V)
    if side != 's':
      Pl(sp, [(-(H + PL_P), 0), (H + PL_P, 0), (H, L), (-H, L)], 'ashlar', grid=(0.5, 1.0))
    else:
      e = DOOR[0] / 2 + DJ - 0.06
      Pl(sp, [(-(H + PL_P), 0), (-e, 0), (-e, L), (-H, L)], 'ashlar', grid=(0.5, 1.0))
      Pl(sp, [(e, 0), (H + PL_P, 0), (H, L), (e, L)], 'ashlar', grid=(0.5, 1.0))
  # plinth ends at the door jambs (they face the doorway)
  e = DOOR[0] / 2 + DJ - 0.06
  for sgn in (-1, 1):
    x = sgn * e; pts = [(x, -(H + PL_P), 0.0), (x, -H, 0.0), (x, -H, PL_SLOPE), (x, -(H + PL_P), PL_TOP)]
    if sgn > 0: pts = pts[::-1]   # each end faces the doorway
    TW.face(pts, [AT.uv('dressed1', 0.1, 0.0), AT.uv('dressed1', 0.3, 0.0), AT.uv('dressed1', 0.3, 0.9), AT.uv('dressed1', 0.1, 0.8)][::(-1 if sgn > 0 else 1)])
  # threshold slab under the doorway (worn hollow in the middle) and two steps down to the street
  thr = [(-e, -(H + PL_P), Z_ST), (e, -(H + PL_P), Z_ST), (e, -H + T0, Z_ST), (-e, -H + T0, Z_ST), (-e, -(H + PL_P), 0.0), (e, -(H + PL_P), 0.0), (e, -H + T0, 0.0), (-e, -H + T0, 0.0)]
  worn_block(thr, 0.0, dip=0.018, nst=2, cell='ashlar')
  st1 = K.box8(-1.0, -(H + PL_P) - 0.37, Z_ST, 1.0, -(H + PL_P), -0.17)
  worn_block(st1, -0.17, dip=0.022, nst=3)
  WEAR.extend([(-0.55, -(H + PL_P) - 0.37, 0.55, -(H + PL_P), -0.17), (-0.5, -(H + PL_P), 0.5, -H + T0, 0.0)])

def worn_block(c, ztop, dip, nst=1, cell='dressed', span=None):
  """a block (or a row of nst stones with 4 mm joints) whose top is hollowed by feet: the hollow runs across the
  whole tread (span = its x range), deepest in the middle of the walking line"""
  x0, y0, x1, y1 = c[0][0], c[0][1], c[6][0], c[6][1]; z0 = c[0][2]
  sx0, sx1 = span or (x0, x1)
  for k in range(nst):
    a = x0 + (x1 - x0) * k / nst + (0.002 if k else 0.0); b_ = x0 + (x1 - x0) * (k + 1) / nst - (0.002 if k < nst - 1 else 0.0)
    HX(K.box8(a, y0, z0, b_, y1, ztop), cell, skip=(1,))
    nx, ny = (3, 3) if L0 else (1, 1)
    if cell == 'dressed':
      dc = 'dressed%d' % rnd.randrange(5); cw, ch = K.CROP_M[dc]; sc_ = max((b_ - a) / cw, (y1 - y0) / ch, 1.0); ou = ov = 0.0
    else:
      dc = cell; cw, ch = AT.size(cell); sc_ = 1.0; ou, ov = rnd.uniform(0, 1 - (b_ - a) / cw), rnd.uniform(0, 1 - (y1 - y0) / ch)
    for i in range(nx):
      for j in range(ny):
        def P(ii, jj):
          x = a + (b_ - a) * ii / nx; y = y0 + (y1 - y0) * jj / ny
          fx = max(0.0, math.sin(math.pi * (x - sx0) / (sx1 - sx0))) ** 2.0; fy = math.sin(math.pi * jj / ny) ** 0.8 if ny > 1 else 1.0
          return (x, y, ztop - dip * fx * fy * (0.8 + 0.4 * noise.noise(Vector((x * 3, y * 3, 1))))), (ou + (x - a) / cw / sc_, ov + (y - y0) / ch / sc_)
        cs = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
        TW.face([q[0] for q in cs], [AT.uv(dc, q[1][0], q[1][1]) for q in cs])

def door():
  pl = face_plane('s', H); w2 = DOOR[0] / 2; dh = DOOR[1]
  nb = 7 if L0 else 1   # 0.34 m courses: each jamb stone is a dressed crop at true scale, two stones through the wall
  for sgn in (-1, 1):
    for k in range(nb):
      wid = DJ if (k % 2 == 0 or not L0) else DJ - 0.06    # long and short jamb stones
      a, b_ = sorted((sgn * w2, sgn * (w2 + wid)))
      STONES(pl, a, b_, dh * k / nb + (JOINT / 2 if k else 0), dh * (k + 1) / nb - JOINT / 2, -T0 + 0.01, 0.04, nw=2 if L0 else 1)
  # lintel: a flat arch of five stones (joggled joints read as radiating), two through the wall, keystone proud
  if L0:
    for i, (a, b_) in enumerate(((-1.05, -0.62), (-0.62, -0.17), (0.17, 0.62), (0.62, 1.05))):
      STONES(pl, a + (JOINT / 2 if i else 0), b_ - JOINT / 2 if i < 3 else b_, dh, dh + 0.36, -T0 + 0.01, 0.05, nw=3)
    for (a, b_) in ((-1.05, -0.17 - JOINT / 2), (0.17 + JOINT / 2, 1.05)):
      STONES(pl, a, b_, dh + 0.36 + JOINT, dh + 0.48, -T0 + 0.01, 0.05, nu=2, nw=1, skip=(0, 1, 3, 4, 5))   # bed course over it: only its face shows
    STONES(pl, -0.17 + JOINT / 2, 0.17 - JOINT / 2, dh, dh + 0.36, -T0 + 0.01, -0.25, nw=2, skip=(1,))      # keystone runs through
  else:
    HX(K.frame8(pl, -1.05, 1.05, dh, dh + 0.48, -T0 + 0.01, 0.05))
  HX(K.frame8(pl, -0.17, 0.17, dh, dh + 0.6, -0.25 + JOINT, 0.1), skip=(4,))   # keystone proud of the face, up into the wall
  stain(SIDES['s'], -1.05, 1.05, dh + 0.48 + 0.6, 0.6, 0.3)
  if not L0:   # far version: a dark recess for the door
    R(pl, -w2, w2, 0.0, dh, 'oak', w=-0.6); return
  if not PASS[0]: return
  # reveal soffit + jamb faces from the leaf to the inner wall face are the jamb stones' own faces (they run to -T0)
  # door leaf: boarded oak, three ledges inside, iron ring pull and lock plate outside, strap hinges inside
  hx, hy = -(w2 - 0.045), -H + T0 - 0.07
  nd = bpy.data.objects.new('door', None); bpy.context.scene.collection.objects.link(nd); nd.location = (hx, hy, 0.0)
  nd['tw'] = json.dumps({'use': 'door', 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 100, 'width': round(2 * (w2 - 0.045), 3), 'height': 2.38,
                         'opens': 'inward', 'mass_kg': 70.0, 'material': 'oak boards on ledges'})
  DL = K.MB('door_leaf', W); lw = 2 * (w2 - 0.045); y0, y1 = hy - 0.03, hy + 0.03
  K.hexa(DL, AT, K.box8(hx, y0, 0.012, hx + lw, y1, 2.39), 'oak', rnd)
  for zz in (0.25, 1.15, 2.05):
    K.hexa(DL, AT, K.box8(hx + 0.13, y1, zz, hx + lw - 0.05, y1 + 0.035, zz + 0.16), 'oak', rnd)   # ledges and straps stop short of the hinge: they swing clear of the reveal
    K.bar(DL, AT, 'iron', (hx + 0.13, y1 + 0.036, zz + 0.08), (hx + 0.66, y1 + 0.036, zz + 0.08), 0.05, 0.008, up=(0, 1, 0), rnd=rnd)
  K.hexa(DL, AT, K.box8(hx + lw - 0.24, y0 - 0.006, 1.0, hx + lw - 0.12, y0, 1.22), 'iron', rnd)     # lock plate
  K.lathe(DL, AT, 'iron', (hx + lw - 0.18, y0 - 0.012, 1.32), [(0.0, -0.004), (0.035, -0.004), (0.035, 0.004), (0.0, 0.004)], n=8, frame=Matrix.Rotation(math.pi / 2, 3, 'X'))
  K.tube(DL, AT, 'iron', (hx + lw - 0.18, y0 - 0.012, 1.32), (hx + lw - 0.18, y0 - 0.03, 1.26), 0.008, n=5)
  ring = []
  for k in range(10):
    a = 2 * math.pi * k / 10; ring.append((hx + lw - 0.18 + 0.07 * math.sin(a), y0 - 0.032, 1.19 + 0.07 * math.cos(a)))
  for k in range(10): K.tube(DL, AT, 'iron', ring[k], ring[(k + 1) % 10], 0.009, n=5, caps=False)
  K.to_blender(DL, MAT, parent=nd, matrix=Matrix.Translation((hx, hy, 0.0)))

def ground_room():
  ih = H - T0
  for side in SIDES:
    pl = K.Plane(SIDES[side] * ih, Vector((0, 0, 1)).cross(-SIDES[side]), (0, 0, 1))
    holes = []
    if side == 's': holes = [(-DOOR[0] / 2, DOOR[0] / 2, -1, DOOR[1])]
    R(pl, -ih, ih, 0.0, ROOM_H, 'plaster', holes=holes, grid=(0.8, 0.85))
  # floor: stone flags; ceiling boards with a hatch over the stair; two beams
  fl = K.Plane((0, 0, 0), (1, 0, 0), (0, 1, 0))
  R(fl, -ih, ih, -ih, ih, 'ashlar', grid=(1.0, 1.0), off=(0.3, 0.7))
  ce = K.Plane((0, 0, ROOM_H), (1, 0, 0), (0, -1, 0))
  hatch = (1.0, ih, 0.75, ih)   # x0, x1, y0, y1
  R(ce, -ih, ih, -ih, ih, 'planks', holes=[(hatch[0], hatch[1], -hatch[3], -hatch[2])], grid=(1.0, 1.0))
  for yb in (-0.7, 0.45):
    HX(K.box8(-ih, yb - 0.11, ROOM_H - 0.24, ih, yb + 0.11, ROOM_H), 'oak')
  # the dark well above the hatch
  hb = K.MB('x', W)
  for (a, b_) in ((Vector((hatch[0], -0, 0)), None),): pass
  x0, x1, y0, y1 = hatch; z0, z1 = ROOM_H, ROOM_H + 0.9
  box_in(x0, y0, z0, x1, y1, z1, 'soot')
  # ladder-stair along the east wall, rising to the back (hatch)
  nr = 13; rise = ROOM_H / nr; go = 0.215; xa, xb = 1.02, ih - 0.02; y_start = hatch[3] - 0.05 - (nr - 1) * go - 0.25
  for k in range(nr - 1):
    y = y_start + k * go; z = rise * (k + 1)
    HX(K.box8(xa + 0.05, y, z - 0.045, xb - 0.05, y + 0.25, z), 'oak')
  for xs in (xa, xb - 0.05):
    BAR((xs + 0.025, y_start - 0.05, -0.0), (xs + 0.025, hatch[3] - 0.05, ROOM_H - 0.02), 0.05, 0.22, cell='oak', up=(-1, 0, 0) if False else (0, 0, 1))
  # bell rope down through a hole in the ceiling, its woollen sally tucked over a hook
  K.tube(TW, AT, 'planks', (-1.2, 1.1, ROOM_H), (-1.2, 1.1, 1.25), 0.014, n=6)
  K.lathe(TW, AT, 'oak', (-1.2, 1.1, 1.25), [(0.0, -0.32), (0.035, -0.3), (0.042, -0.15), (0.035, 0.0), (0.014, 0.02)], n=7, cap_top=False, cap_bot=False)
  K.tube(TW, AT, 'iron', (-ih, 1.1, 1.6), (-1.18, 1.1, 1.6), 0.012, n=5)

def box_in(x0, y0, z0, x1, y1, z1, cell):
  """inward-facing open-bottom box (a dark well seen through an opening)"""
  c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
  for k in range(4):
    (ax, ay), (bx, by) = c[k], c[(k + 1) % 4]
    TW.face([(bx, by, z0), (ax, ay, z0), (ax, ay, z1), (bx, by, z1)], [AT.uv(cell, 0, 0), AT.uv(cell, 0.4, 0), AT.uv(cell, 0.4, 0.45), AT.uv(cell, 0, 0.45)])
  TW.face([(x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)], [AT.uv(cell, 0, 0), AT.uv(cell, 0, 0.4), AT.uv(cell, 0.4, 0.4), AT.uv(cell, 0.4, 0)])

# ---------------------------------------------------------------- shaft: rubble faces, quoins, string courses
LONG, SHORT = 0.62, 0.36
CORNERS = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
def quoin_runs():
  z = PL_SLOPE; runs = []
  for k_band, zb in enumerate(SC):
    k = 0
    while z + QC <= zb + 1e-6: runs.append((z, z + QC, k + 100 * k_band)); z += QC; k += 1
    z = zb + SCH
  return runs
def fp(corner_idx, k, axis):   # footprint along a face of the given axis ('x' faces s/n, 'y' faces e/w)
  long_x = (k + corner_idx) % 2 == 0
  return (LONG if long_x else SHORT) if axis == 'x' else (SHORT if long_x else LONG)
def shaft():
  runs = quoin_runs()
  for (sd, u, zs, w, h) in WINDOWS: window(sd, u, zs, w, h)
  for zb in SC:
    if zb not in COURSES: COURSES.append(zb)
  for side in SIDES:
    pl = face_plane(side, H); holes = []
    for (sd, u, zs, w, h) in WINDOWS:
      if sd == side: holes += window_holes(u, zs, w, h)
    if side == 's': holes += DOOR_HOLES
    # the wall runs on behind the quoins and string courses (they stand proud of it: no coplanar faces, fewer cuts)
    R(pl, -H, H, PL_SLOPE, SC[2], 'rubble', holes=holes, off=(0.37 * (list(SIDES).index(side) + 1), -PL_SLOPE), local_u=local_for(side))
  BUDGET['s_walls'] = TW.tris()
  if L0:
    for (z0, z1, k) in runs:
      for ci, (sx, sy) in enumerate(CORNERS):
        ax, ay = fp(ci, k, 'x'), fp(ci, k, 'y'); P = 0.03
        x0, x1 = sorted((sx * (H - ax), sx * (H + P))); y0, y1 = sorted((sy * (H - ay), sy * (H + P)))
        first = (k % 100 == 0)
        HX(K.box8(x0, y0, z0 + (0 if first else JOINT / 2), x1, y1, z1 - JOINT / 2), skip=(1,) if first else (0, 1))   # top: under the next stone (a 3 cm ledge, never seen)
  BUDGET['s_quoins'] = TW.tris()
  for zb in SC: string_course(zb, H, SCP)

def string_course(zb, half, proj, cell='ashlar', h=SCH):
  if zb not in COURSES: COURSES.append(zb)
  o = half + proj
  for side in SIDES:
    N = SIDES[side]; U = Vector((0, 0, 1)).cross(N)
    pl = K.Plane(N * o, U, (0, 0, 1))
    R(pl, -o, o, zb, zb + h * 0.7, cell, off=(0.0, 0.84 - zb), grid=(2.0, 1.0))
    # weathered top, sloping back to the wall
    V = (Vector((0, 0, h * 0.3)) - N * proj).normalized(); L = math.hypot(proj, h * 0.3)
    sp = K.Plane(N * o + Vector((0, 0, zb + h * 0.7)), U, V)
    Pl(sp, [(-o, 0), (o, 0), (half, L), (-half, L)], cell, grid=(2.0, 1.0), off=(0.0, 0.3))
    # underside (drip)
    bp = K.Plane(N * half + Vector((0, 0, zb)), U, N)   # underside: U x N = -Z
    Pl(bp, [(-half, 0), (half, 0), (o, proj), (-o, proj)], cell, grid=(2.0, 1.0))

# ---------------------------------------------------------------- clock stage
HANDS = {}
def clock_stage():
  for side in SIDES: dial(side)
  for side in SIDES:
    pl = face_plane(side, H)
    R(pl, -H, H, Z_CLK0, Z_CLK1, 'ashlar', off=(0.6 * list(SIDES).index(side), -Z_CLK0), grid=(2.0, 1.0), local_u=local_for(side))
  string_course(Z_CLK1, H, SCP)

def dial(side):
  N = SIDES[side]; U = Vector((0, 0, 1)).cross(N); C = N * H + Vector((0, 0, Z_DIAL))
  M = Matrix((U, Vector((0, 0, 1)), N)).transposed()   # local x = U (right), y = up, z = out
  nseg = 28 if L0 else 24
  # copper bezel ring (verdigris), stepped
  prof = [(DR + 0.07, 0.0), (DR + 0.06, 0.07), (DR + 0.02, 0.1), (DR - 0.012, 0.075)] if L0 else [(DR + 0.07, 0.0), (DR + 0.07, 0.08), (DR - 0.01, 0.08)]
  lathe_on(C, M, prof, 'verdigris', nseg)
  # dial plate
  zf = 0.075
  ctr = C + N * zf; ring = [C + M @ Vector((DR * math.cos(2 * math.pi * k / nseg), DR * math.sin(2 * math.pi * k / nseg), zf)) for k in range(nseg)]
  for k in range(nseg):
    a0, a1 = 2 * math.pi * k / nseg, 2 * math.pi * (k + 1) / nseg
    TW.face([tuple(ctr), tuple(ring[k]), tuple(ring[(k + 1) % nseg])],
            [AT.uv('dial', 0.5, 0.5), AT.uv('dial', 0.5 + 0.5 * math.cos(a0), 0.5 + 0.5 * math.sin(a0)), AT.uv('dial', 0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1))])
  # verdigris washed down the stone from the bezel, rain dirt below the dial
  a = along(C, N)
  stain(N, a - 0.55, a + 0.55, Z_DIAL - DR + 0.15, 1.9, 0.55, 'verdigris')
  stain(N, a - 0.15, a + 0.12, Z_DIAL - DR + 0.1, 3.0, 0.4, 'verdigris')
  stain(N, a - 0.95, a + 0.95, Z_DIAL - 0.3, 0.9, 0.2)
  hands(side, C, M)   # both LODs: the far dials keep their hands (review batch8 LOD1 BLOCK)

def lathe_on(C, M, prof, cell, n):
  K.lathe(TW, AT, cell, C, prof, n=n, cap_top=False, cap_bot=False, frame=M)

HAND_SHAPES = {   # (x, y) outline in the dial's local frame, hand pointing up (+y = 12 o'clock); spade and pointer
  'hour': [(0.0, 0.6), (0.06, 0.44), (0.035, 0.36), (0.022, 0.08), (0.05, 0.0), (0.03, -0.12), (0.045, -0.17), (0.0, -0.2), (-0.045, -0.17), (-0.03, -0.12), (-0.05, 0.0), (-0.022, 0.08), (-0.035, 0.36), (-0.06, 0.44)],
  'minute': [(0.0, 0.9), (0.03, 0.78), (0.018, 0.7), (0.014, 0.08), (0.04, 0.0), (0.02, -0.14), (0.05, -0.2), (0.05, -0.27), (-0.05, -0.27), (-0.05, -0.2), (-0.02, -0.14), (-0.04, 0.0), (-0.014, 0.08), (-0.018, 0.7), (-0.03, 0.78)],
}
TIME0 = (10, 8)   # the time the glb shows at rest
def hands(side, C, M):
  for kind, zoff, th in (('hour', 0.105, 0.012), ('minute', 0.125, 0.012)):
    name = 'clock_%s_%s' % (kind, side)
    turns = ((TIME0[0] % 12) + TIME0[1] / 60) / 12 if kind == 'hour' else TIME0[1] / 60
    base = Matrix.Translation(C + Vector(M.col[2]) * zoff) @ M.to_4x4()     # 12 o'clock pose
    rest = base @ Matrix.Rotation(-2 * math.pi * turns, 4, 'Z')             # clockwise seen from the street
    hb = K.MB(name + '_mesh', lambda p, n: (0.95, 0.95, 0.95))
    sh = HAND_SHAPES[kind]
    # flat iron hand: outline fan-triangulated (spade/pointer outlines are star-shaped about (0, 0.04))
    cpt = Vector((0, 0.04, 0))
    for zz, flip in (((th, False), (0.0, True)) if L0 else ((th, False),)):   # far: the front face only
      for k in range(len(sh)):
        a, b = Vector((sh[k][0], sh[k][1], zz)), Vector((sh[(k + 1) % len(sh)][0], sh[(k + 1) % len(sh)][1], zz))
        tri = [tuple(rest @ Vector((cpt.x, cpt.y, zz))), tuple(rest @ b), tuple(rest @ a)] if not flip else [tuple(rest @ Vector((cpt.x, cpt.y, zz))), tuple(rest @ a), tuple(rest @ b)]
        hb.face(tri, [AT.uv('iron', 0.5, 0.5), AT.uv('iron', 0.5 + b.x, 0.5 + b.y * 0.5), AT.uv('iron', 0.5 + a.x, 0.5 + a.y * 0.5)])
    for k in range(len(sh) if L0 else 0):
      a, b = sh[k], sh[(k + 1) % len(sh)]
      q = [Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)), Vector((b[0], b[1], th)), Vector((a[0], a[1], th))]
      hb.face([tuple(rest @ v) for v in q][::-1], [AT.uv('iron', 0.1, 0.1), AT.uv('iron', 0.3, 0.1), AT.uv('iron', 0.3, 0.13), AT.uv('iron', 0.1, 0.13)])
    # boss
    if L0: K.lathe(hb, AT, 'iron', tuple(rest @ Vector((0, 0, th))), [(0.045, 0.0), (0.04, 0.016), (0.0, 0.024)], n=8, cap_bot=False, frame=M)
    HANDS[name] = (hb, base, rest, kind, side)
  # the arbor from the dial to the hands (fixed)
  K.tube(TW, AT, "iron", tuple(C + Vector(M.col[2]) * 0.07), tuple(C + Vector(M.col[2]) * 0.106), 0.022, n=8 if L0 else 4)   # the arbor carries the hands at both LODs

# ---------------------------------------------------------------- belfry
OPEN_W, OPEN_R, OPEN_J, OPEN_V = 0.8, 0.4, 0.22, 0.22   # opening width, arch radius, jamb width, voussoir depth
Z_OS = Z_BEL0 + 0.5; Z_SPR = Z_OS + 1.55
def belfry():
  ih = H - TB
  for side in SIDES:
    for uc in (-0.85, 0.85): belfry_opening(side, uc)
  for inward in (False, True):
    for side in SIDES:
      N = SIDES[side] * (-1 if inward else 1); U = Vector((0, 0, 1)).cross(N)
      pl = K.Plane(SIDES[side] * (ih if inward else H), U, (0, 0, 1))
      holes = [((-uc if inward else uc) - OPEN_R, (-uc if inward else uc) + OPEN_R, Z_OS, Z_SPR + OPEN_R) for uc in (-0.85, 0.85)]
      R(pl, -(ih if inward else H), ih if inward else H, Z_BEL0, Z_DECK0, 'ashlar', holes=holes, off=(0.9 * list(SIDES).index(side), -Z_BEL0),
        grid=(2.0, 1.0), local_u=() if inward else local_for(side))
  # chamber floor and ceiling (boards)
  fl = K.Plane((0, 0, Z_BEL0), (1, 0, 0), (0, 1, 0)); R(fl, -ih, ih, -ih, ih, 'oak', grid=(1.2, 1.2))
  ce = K.Plane((0, 0, Z_DECK0), (1, 0, 0), (0, -1, 0)); R(ce, -ih, ih, -ih, ih, 'oak', grid=(1.2, 1.2))
  if L0: bell_frame()

def spandrels(pl, uc, cell):
  Ro = OPEN_R + OPEN_V; n = 6 if L0 else 3
  for sgn in (-1, 1):
    corner = (uc + sgn * Ro, Z_SPR + Ro)
    arc = [(uc + sgn * Ro * math.cos(math.pi / 2 * k / n), Z_SPR + Ro * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    for k in range(n):
      tri = [corner, arc[k + 1], arc[k]] if sgn > 0 else [corner, arc[k], arc[k + 1]]
      Pl(pl, tri, cell, off=(0.9, -Z_BEL0))

def belfry_opening(side, uc):
  pl = face_plane(side, H); Ro = OPEN_R + OPEN_V; ih = H - TB
  q = lambda u, v, w: tuple(pl.p(u, v, w))
  # sill
  ns = 2 if L0 else 1
  for i in range(ns):
    a_ = uc - Ro - 0.02 + (2 * Ro + 0.04) * i / ns + (JOINT / 2 if i else 0); b_ = uc - Ro - 0.02 + (2 * Ro + 0.04) * (i + 1) / ns - (JOINT / 2 if i < ns - 1 else 0)
    HX([q(a_, Z_OS - 0.14, 0.06), q(b_, Z_OS - 0.14, 0.06), q(b_, Z_OS - 0.14, -TB + 0.01), q(a_, Z_OS - 0.14, -TB + 0.01),
        q(a_, Z_OS - 0.04, 0.06), q(b_, Z_OS - 0.04, 0.06), q(b_, Z_OS, -TB + 0.01), q(a_, Z_OS, -TB + 0.01)])
  nj = 3 if L0 else 1
  for sgn in (-1, 1):
    a, b_ = sorted((uc + sgn * OPEN_W / 2, uc + sgn * (OPEN_W / 2 + OPEN_J)))
    for k in range(nj):
      HX(K.frame8(pl, a, b_, Z_OS + (Z_SPR - Z_OS) * k / nj + (JOINT / 2 if k else 0), Z_OS + (Z_SPR - Z_OS) * (k + 1) / nj - (JOINT / 2 if k < nj - 1 else 0), -TB + 0.01, 0.03), skip=(4,))
  nv = 5 if L0 else 3
  for k in range(nv):
    a0, a1 = math.pi * k / nv, math.pi * (k + 1) / nv
    def P(r, a, w): return q(uc + r * math.cos(a), Z_SPR + r * math.sin(a), w)
    c = [P(OPEN_R, a0, -TB + 0.01), P(OPEN_R, a1, -TB + 0.01), P(Ro, a1, -TB + 0.01), P(Ro, a0, -TB + 0.01), P(OPEN_R, a0, 0.03), P(OPEN_R, a1, 0.03), P(Ro, a1, 0.03), P(Ro, a0, 0.03)]
    HX(c, skip=(0,))   # its back end sits 1 cm behind the chamber's inner wall face
  # bell-boards: oak louvres in the lower part, sloped down and out to shed rain
  nl = 2 if L0 else 1   # two boards, low: the bell's waist and lip show in the arch above them (review batch8 D8)
  for k in range(nl):
    z = Z_OS + 0.12 + k * 0.27
    if L0:
      HX([q(uc - OPEN_W / 2, z, -0.12), q(uc + OPEN_W / 2, z, -0.12), q(uc + OPEN_W / 2, z + 0.03, -0.42), q(uc - OPEN_W / 2, z + 0.03, -0.42),
          q(uc - OPEN_W / 2, z + 0.022, -0.12), q(uc + OPEN_W / 2, z + 0.022, -0.12), q(uc + OPEN_W / 2, z + 0.29, -0.42), q(uc - OPEN_W / 2, z + 0.29, -0.42)], 'oak')
    else:
      TW.face([q(uc - OPEN_W / 2, Z_OS, -0.3), q(uc + OPEN_W / 2, Z_OS, -0.3), q(uc + OPEN_W / 2, Z_OS + 0.95, -0.3), q(uc - OPEN_W / 2, Z_OS + 0.95, -0.3)],
              [AT.uv('oak', 0, 0), AT.uv('oak', 0.4, 0), AT.uv('oak', 0.4, 0.65), AT.uv('oak', 0, 0.65)])
  N = SIDES[side]
  stain(N, *sorted((along(pl.p(uc - Ro, 0), N), along(pl.p(uc + Ro, 0), N))), Z_OS - 0.14, 1.6 + rnd.random(), 0.55)

BELL_XY = (0.85, 0.85)   # the bell hangs on the line of one opening of EVERY face (openings sit at u = +-0.85): seen
                         # from all four sides; at the centre it hid behind the piers (review batch8 D8 'no bell visible')
def bell_frame():
  ih = H - TB; zb = Z_SPR + 0.1; BX = 0.6; bx, by = BELL_XY   # two oak beams front to back on a trestle, the bell between them high in the arches
  for x in (bx - BX, bx + BX):
    BAR((x, -1.5, zb), (x, 1.5, zb), 0.16, 0.2, cell="oak")   # trestle frame standing on the chamber floor
    for y in (-1.2, 1.2):
      BAR((x, y, Z_BEL0), (x, y, zb - 0.1), 0.14, 0.14, cell='oak')
  # the bell on its headstock: own node, pivot on the axle (it swings when rung)
  az = zb + 0.16
  if not PASS[0]: return
  nb = bpy.data.objects.new('bell', None); bpy.context.scene.collection.objects.link(nb); nb.location = (bx, by, az)
  nb['tw'] = json.dumps({'use': 'ring', 'pivot': 'node origin = headstock axle', 'axis_gltf': [1, 0, 0], 'swing_deg': 70, 'mass_kg': 620, 'note_hz': 233})
  BL = K.MB('bell_body', lambda p, n: (0.95, 0.95, 0.95))
  top = az - 0.12
  # inside surface down from the crown, round the lip, outside surface up: the lathe faces point out of the metal
  prof = [(0.0, -0.1), (0.24, -0.12), (0.29, -0.4), (0.36, -0.7), (0.44, -0.92), (0.5, -0.94), (0.5, -0.9), (0.45, -0.83), (0.37, -0.66), (0.32, -0.42), (0.3, -0.18), (0.27, -0.04), (0.2, 0.0), (0.0, 0.0)]
  K.lathe(BL, AT, 'bronze', (bx, by, top), prof, n=12, cap_top=False, cap_bot=False)
  K.hexa(BL, AT, K.box8(bx - 0.5, by - 0.13, top + 0.0, bx + 0.5, by + 0.13, az + 0.1), 'oak', rnd)            # headstock
  for sx in (-1, 1): K.tube(BL, AT, 'iron', (bx + sx * 0.5, by, az), (bx + sx * (BX + 0.05), by, az), 0.03, n=6)   # gudgeons into the bearings
  for sx in (-1, 1): K.hexa(TW, AT, K.box8(bx + sx * BX - 0.08, by - 0.09, zb + 0.1, bx + sx * BX + 0.08, by + 0.09, az), 'iron', rnd)   # plummer blocks on the beams
  K.tube(BL, AT, 'iron', (bx, by, top - 0.1), (bx, by, top - 0.78), 0.022, n=6)                       # clapper
  K.lathe(BL, AT, 'iron', (bx, by, top - 0.82), [(0.0, -0.06), (0.06, -0.03), (0.06, 0.03), (0.0, 0.06)], n=8, cap_top=False, cap_bot=False)
  K.to_blender(BL, MAT, parent=nb, matrix=Matrix.Translation((bx, by, az)))

# ---------------------------------------------------------------- gallery: corbels, deck, railing, spouts; drum; spire
def gallery():
  # corbel table under the deck overhang
  ncor = 7 if L0 else 4
  for side in SIDES:
    pl = face_plane(side, H)
    for k in range(ncor):
      u = -2.4 + 4.8 * k / (ncor - 1)
      q = lambda uu, vv, ww: tuple(pl.p(uu, vv, ww))
      a, b_ = u - 0.11, u + 0.11; P_ = DH - H - 0.03
      # stepped stone corbel: two dressed courses, the lower with a chamfered nose (reads as cut stone, not a bracket)
      HX([q(a, Z_DECK0 - 0.62, 0.0), q(b_, Z_DECK0 - 0.62, 0.0), q(b_, Z_DECK0 - 0.5, P_ * 0.55), q(a, Z_DECK0 - 0.5, P_ * 0.55),
          q(a, Z_DECK0 - 0.3, 0.0), q(b_, Z_DECK0 - 0.3, 0.0), q(b_, Z_DECK0 - 0.3, P_ * 0.55), q(a, Z_DECK0 - 0.3, P_ * 0.55)], skip=(1, 4))
      HX(K.frame8(pl, a - 0.01, b_ + 0.01, Z_DECK0 - 0.3 + JOINT, Z_DECK0 - 0.002, 0.0, P_), skip=(1, 4))   # top under the deck, back on the wall: hidden
  if Z_DECK0 not in COURSES: COURSES.append(Z_DECK0)
  # deck slab: edge faces, top flags, underside
  for side in SIDES:
    N = SIDES[side]; U = Vector((0, 0, 1)).cross(N)
    R(K.Plane(N * DH, U, (0, 0, 1)), -DH, DH, Z_DECK0, Z_DECK, 'ashlar', off=(0.2, 0.86 - Z_DECK0), grid=(2.0, 1.0))
    Pl(K.Plane(N * H + Vector((0, 0, Z_DECK0)), U, N), [(-H, 0), (H, 0), (DH, DH - H), (-DH, DH - H)], 'ashlar', grid=(2.0, 1.0))
  top = K.Plane((0, 0, Z_DECK), (1, 0, 0), (0, 1, 0))
  R(top, -DH, DH, -DH, DH, 'ashlar', grid=(1.0, 1.0) if L0 else (2.0, 2.0), off=(0.4, 0.9))
  # lead spouts at the corners throw the deck's water clear; green-black streaks below them
  for sx, sy in CORNERS:
    p0 = Vector((sx * (DH - 0.25), sy * (DH - 0.25), Z_DECK0 + 0.06)); p1 = Vector((sx * (DH + 0.38), sy * (DH + 0.38), Z_DECK0 + 0.02))
    # carved stone spout: a tapering channel block out of the deck edge, a short lead lip at its mouth
    d_ = Vector((sx, sy, 0)).normalized(); s_ = Vector((-sy, sx, 0)).normalized(); r0 = DH * math.sqrt(2) - 0.3; r1 = DH * math.sqrt(2) + 0.42
    zt0, zt1 = Z_DECK0 + 0.1, Z_DECK0 + 0.06
    def SP(r, wv, z): return tuple(d_ * r + s_ * wv + Vector((0, 0, z)))
    HX([SP(r0, -0.11, Z_DECK0 - 0.12), SP(r1, -0.07, Z_DECK0 - 0.04), SP(r1, 0.07, Z_DECK0 - 0.04), SP(r0, 0.11, Z_DECK0 - 0.12),
        SP(r0, -0.11, zt0), SP(r1, -0.07, zt1), SP(r1, 0.07, zt1), SP(r0, 0.11, zt0)])
    if L0: K.tube(TW, AT, 'lead', SP(r1 - 0.03, 0, zt1 - 0.035), SP(r1 + 0.08, 0, zt1 - 0.05), 0.03, n=6)
    for side in SIDES:
      N = SIDES[side]
      if (N.x and N.x == sx) or (N.y and N.y == sy):
        a = along(Vector((sx * H, sy * H, 0)), N)
        stain(N, a - 0.5 if a > 0 else a, a if a > 0 else a + 0.5, Z_DECK0 - 0.6, 5.5, 0.5)
  BUDGET['g_deck'] = TW.tris(); railing(); BUDGET['g_rail'] = TW.tris()
  # stone drum with its stair door (north, beside the lookout)
  for side in SIDES:
    pl = face_plane(side, DRUM)
    holes = [(-0.42, 0.42, Z_DECK - 0.1, Z_DECK + 1.7)] if side == 'n' else []
    R(pl, -DRUM, DRUM, Z_DECK, Z_DRUM1, 'ashlar', holes=holes, off=(0.3 * list(SIDES).index(side), -Z_DECK), grid=(1.0, 1.0) if L0 else (2.0, 2.0))
  pl = face_plane('n', DRUM)
  for sgn in (-1, 1):
    a, b_ = sorted((sgn * 0.42, sgn * 0.62))
    STONES(pl, a, b_, Z_DECK, Z_DECK + 1.7, -0.4, 0.03, nv=5 if L0 else 1)
  STONES(pl, -0.62, 0.62, Z_DECK + 1.7, Z_DECK + 1.95, -0.4, 0.03, nu=3 if L0 else 1)
  R(pl, -0.42, 0.42, Z_DECK, Z_DECK + 1.7, 'oak', w=-0.32)
  if L0:
    for zz in (Z_DECK + 0.3, Z_DECK + 1.35): BAR(tuple(pl.p(-0.4, zz, -0.31)), tuple(pl.p(0.15, zz, -0.31)), 0.045, 0.008, up=tuple(pl.N))
    BAR(tuple(pl.p(0.3, Z_DECK + 0.95, -0.315)), tuple(pl.p(0.3, Z_DECK + 1.05, -0.315)), 0.03, 0.02)
  for side in SIDES: pass
  string_course(Z_DRUM1, DRUM, 0.12, h=0.18)
  BUDGET['g_drum'] = TW.tris(); spire(); BUDGET['g_spire'] = TW.tris()

def railing():
  ri = DH - 0.08; zt = Z_DECK + 1.05; zb = Z_DECK + 0.14
  posts = []
  for side in SIDES:
    N = SIDES[side]; U = Vector((0, 0, 1)).cross(N); C = N * ri
    npost = 5
    for k in range(npost + 1):
      u = -ri + 2 * ri * k / npost
      if k < npost: posts.append(C + U * u)
    # rails: flat top rail, bottom rail
    p0, p1 = C + U * (-ri + 0.0225), C + U * (ri - 0.0225)   # rails butt the corner posts (overlapping rail tops z-fight)
    BAR(tuple(p0 + Vector((0, 0, zt))), tuple(p1 + Vector((0, 0, zt))), 0.065, 0.016, up=(0, 0, 1))
    BAR(tuple(p0 + Vector((0, 0, zb))), tuple(p1 + Vector((0, 0, zb))), 0.03, 0.03, up=(0, 0, 1))
    if L0:
      nbal = int(2 * ri / 0.16)
      for k in range(1, nbal):
        u = -ri + 2 * ri * k / nbal
        if any(abs(u - (-ri + 2 * ri * j / 5)) < 0.04 for j in range(6)): continue
        p = C + U * u
        BAR(tuple(p + Vector((0, 0, zb + 0.015))), tuple(p + Vector((0, 0, zt - 0.008))), 0.018, 0.018, skip=(0, 1))
    else:
      p = C + U * 0
      for z in (Z_DECK + 0.6,): BAR(tuple(p0 + Vector((0, 0, z))), tuple(p1 + Vector((0, 0, z))), 0.02, 0.02)
  for p in posts:
    BAR(tuple(p + Vector((0, 0, Z_DECK))), tuple(p + Vector((0, 0, zt + 0.06))), 0.045, 0.045)


def spire():
  ap = Vector((0, 0, Z_APEX))
  for side in SIDES:
    N = SIDES[side]; U = Vector((0, 0, 1)).cross(N)
    e0 = N * SPH + Vector((0, 0, Z_SP0)); V = (ap - e0).normalized(); L = (ap - e0).length
    pl = K.Plane(e0, U, V)
    # verdigris washed down from the finial collar, rain marks from the hip rolls; lichen at the eaves (stains in world z)
    s_n = pl.N.copy()
    stain(s_n, -0.25, 0.22, Z_APEX - 0.25, 4.5, 0.6, 'verdigris')
    stain(s_n, 0.35, 0.55, Z_APEX - 1.4, 2.6, 0.35, 'verdigris')
    tri = [(-SPH, 0.0), (SPH, 0.0), (0.0, L)]
    Pl(pl, tri, 'slate', off=(0.5 * list(SIDES).index(side), 0.0), grid=(0.75, 0.83) if L0 else (3.0, 3.0), ub=(-0.25, 0.22, 0.35, 0.55))
    # eave: slate edge (lead) and the soffit over the cornice
    R(K.Plane(N * SPH, U, (0, 0, 1)), -SPH, SPH, Z_SP0 - 0.05, Z_SP0, 'lead', grid=(1.0, 1.0))
    Pl(K.Plane(N * (DRUM + 0.12) + Vector((0, 0, Z_SP0 - 0.05)), U, N), [(-(DRUM + 0.12), 0), (DRUM + 0.12, 0), (SPH, SPH - DRUM - 0.12), (-SPH, SPH - DRUM - 0.12)], 'lead', grid=(1.0, 1.0))
  # lead hip rolls
  for sx, sy in CORNERS:
    p0 = Vector((sx * SPH, sy * SPH, Z_SP0)); d = (ap - p0)
    K.tube(TW, AT, 'lead', tuple(p0 + Vector((sx, sy, 0)) * 0.012 - Vector((0, 0, 0.01))), tuple(ap - d.normalized() * 0.25), 0.042, n=6 if L0 else 4)
  # finial: copper collar, ball, rod, fixed cardinal arms (plain, no letters), turning vane
  K.lathe(TW, AT, 'verdigris', tuple(ap - Vector((0, 0, 0.45))), [(0.2, 0.0), (0.16, 0.2), (0.09, 0.42), (0.06, 0.5), (0.045, 0.62)], n=10 if L0 else 6, cap_top=False, cap_bot=False)
  K.lathe(TW, AT, 'verdigris', tuple(ap + Vector((0, 0, 0.17))), [(0.0, -0.18), (0.09, -0.155), (0.155, -0.09), (0.18, 0.0), (0.155, 0.09), (0.09, 0.155), (0.0, 0.18)], n=12 if L0 else 6, cap_top=False, cap_bot=False)
  K.tube(TW, AT, 'iron', tuple(ap + Vector((0, 0, 0.34))), tuple(ap + Vector((0, 0, 1.35))), 0.022, n=6)
  za = ap.z + 0.72
  for k in range(4):
    a = math.pi / 2 * k; d = Vector((math.cos(a), math.sin(a), 0))
    BAR((0, 0, za), tuple(Vector((0, 0, za)) + d * 0.38), 0.022, 0.022)
    if L0: K.lathe(TW, AT, 'verdigris', tuple(Vector((0, 0, za)) + d * 0.41), [(0.0, -0.03), (0.03, 0.0), (0.0, 0.03)], n=6, cap_top=False, cap_bot=False)
  vane(ap)

def vane(ap):
  """turning vane on its own node at both LODs (the far tower keeps its silhouette tip; review batch8 LOD1)"""
  if PASS[0]:
    zv = ap.z + 1.08
    nv = bpy.data.objects.new('vane', None); bpy.context.scene.collection.objects.link(nv); nv.location = (0, 0, zv)
    nv['tw'] = json.dumps({'use': 'vane', 'axis_gltf': [0, 1, 0], 'note': 'turns about its rod to point into the wind'})
    VA = K.MB('vane_arrow', lambda p, n: (0.92, 0.92, 0.92))
    K.bar(VA, AT, 'iron', (-0.5, 0, zv), (0.42, 0, zv), 0.018, 0.018, rnd=rnd)
    hd = [(0.42, -0.08), (0.6, 0.0), (0.42, 0.08)]; tl = [(-0.52, -0.02), (-0.32, -0.02), (-0.24, -0.16), (-0.44, -0.16)]
    for outline, cell in ((hd, 'iron'), (tl, 'iron')):
      for zz, fl in ((0.004, False), (-0.004, True)):
        pts = [(x, zz, zv + y) for x, y in outline]
        VA.face(pts[::-1] if not fl else pts, [AT.uv(cell, 0.3 + 0.3 * x, 0.5 + y) for x, y in (outline[::-1] if not fl else outline)])
    for (x, y) in ((-0.38, 0.0),):
      pass
    # tail fin upright above the shaft too
    tl2 = [(-0.52, 0.02), (-0.32, 0.02), (-0.24, 0.16), (-0.44, 0.16)]
    for zz, fl in ((0.004, False), (-0.004, True)):
      pts = [(x, zz, zv + y) for x, y in tl2]
      VA.face(pts[::-1] if not fl else pts, [AT.uv('iron', 0.3 + 0.3 * x, 0.5 + y) for x, y in (tl2[::-1] if not fl else tl2)])
    if L0: K.tube(VA, AT, 'iron', (0, 0, zv - 0.06), (0, 0, zv + 0.06), 0.03, n=6)
    K.to_blender(VA, MAT, parent=nv, matrix=Matrix.Translation((0, 0, zv)))

# ---------------------------------------------------------------- material
def make_mat(size):
  m = bpy.data.materials.new('town_atlas'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  def img(k, non_color):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(ATL, 'town_atlas_%d_%s.png' % (size, k)))
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    return t
  d = img('d', False); nt.links.new(d.outputs['Color'], bs.inputs['Base Color'])
  ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(d.outputs['Color'], mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
  mr = img('mr', True); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(mr.outputs['Color'], sp.inputs['Color'])
  nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
  n = img('n', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
  return m
def make_glass():
  m = bpy.data.materials.new('window_glass'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].default_value = (0.55, 0.62, 0.6, 1.0); bs.inputs['Roughness'].default_value = 0.06; bs.inputs['Metallic'].default_value = 0.0
  bs.inputs['Alpha'].default_value = 0.28
  try: m.surface_render_method = 'BLENDED'
  except Exception: m.blend_method = 'BLEND'
  return m

# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
MAT = make_mat(2048 if L0 else 1024); GMAT = make_glass()
root = bpy.data.objects.new(ID if L0 else ID + '_lod1', None); bpy.context.scene.collection.objects.link(root)
def course_streaks():
  """dirty water off every projecting course runs down the wall in streaks where the course's joints leak"""
  for zc, depth in [(z, 2.6) for z in SC] + [(Z_CLK1, 2.2), (Z_DECK0 - 0.6, 3.5), (Z_DRUM1, 1.6)]:
    for side in SIDES:
      half = DRUM if zc == Z_DRUM1 else H
      for k in range(rnd.randint(3, 5)):
        a = rnd.uniform(-half + 0.25, half - 0.6); wd = rnd.uniform(0.12, 0.42)
        stain(SIDES[side], a, a + wd, zc - 0.01, depth * rnd.uniform(0.5, 1.2), rnd.uniform(0.25, 0.55))

# ---------------------------------------------------------------- LOD1 (beyond 40 m): the same silhouette in ~2k tris
def lod1():
  g = (2.0, 2.0)
  for side in SIDES:   # plinth, shaft, clock stage, belfry, drum: one face each, cut only on the scan repeats
    N = SIDES[side]; pl = face_plane(side, H)
    R(K.Plane(N * (H + PL_P), Vector((0, 0, 1)).cross(N), (0, 0, 1)), -(H + PL_P), H + PL_P, Z_ST, PL_TOP, 'ashlar', grid=(2.0, 2.0), holes=[(-0.84, 0.84, -1, 2)] if side == 's' else [])
    holes = [(-0.6, 0.6, -1.0, DOOR[1])] if side == 's' else []
    R(pl, -H, H, PL_TOP, SC[2], 'rubble', grid=g, holes=holes, off=(0.37 * (list(SIDES).index(side) + 1), -PL_SLOPE))
    R(pl, -H, H, Z_CLK0, Z_CLK1, 'ashlar', grid=(2.0, 2.0))
    bh = [(uc - OPEN_R, uc + OPEN_R, Z_OS, Z_SPR + OPEN_R) for uc in (-0.85, 0.85)]
    R(pl, -H, H, Z_BEL0, Z_DECK0, 'ashlar', grid=(2.0, 2.0), holes=bh)
    for uc in (-0.85, 0.85):   # round heads: spandrel fans, a dark chamber behind, a louvre board
      for sgn in (-1, 1):
        corner = (uc + sgn * OPEN_R, Z_SPR + OPEN_R); arc = [(uc + sgn * OPEN_R * math.cos(math.pi / 2 * k / 3), Z_SPR + OPEN_R * math.sin(math.pi / 2 * k / 3)) for k in range(4)]
        for k in range(3): Pl(pl, [corner, arc[k + 1], arc[k]] if sgn > 0 else [corner, arc[k], arc[k + 1]], 'ashlar', grid=(2.0, 2.0))
      R(pl, uc - OPEN_R, uc + OPEN_R, Z_OS, Z_SPR + OPEN_R, 'soot', w=-0.45, grid=(2.0, 2.0))
      for sgn in (-1, 1):
        x = uc + sgn * OPEN_R; pts = [tuple(pl.p(x, Z_OS, 0)), tuple(pl.p(x, Z_OS, -0.45)), tuple(pl.p(x, Z_SPR + OPEN_R, -0.45)), tuple(pl.p(x, Z_SPR + OPEN_R, 0))]
        TW.face(pts if sgn > 0 else pts[::-1], [AT.uv('ashlar', 0, 0), AT.uv('ashlar', 0.2, 0), AT.uv('ashlar', 0.2, 0.6), AT.uv('ashlar', 0, 0.6)][::(1 if sgn > 0 else -1)])
      TW.face([tuple(pl.p(uc - OPEN_R, Z_OS, 0)), tuple(pl.p(uc + OPEN_R, Z_OS, 0)), tuple(pl.p(uc + OPEN_R, Z_OS, -0.45)), tuple(pl.p(uc - OPEN_R, Z_OS, -0.45))], [AT.uv('ashlar', 0, 0), AT.uv('ashlar', 0.4, 0), AT.uv('ashlar', 0.4, 0.22), AT.uv('ashlar', 0, 0.22)])
      for k in range(3):   # three louvre boards (sloped quads) with the dark chamber between them
        z = Z_OS + 0.12 + k * 0.27
        TW.face([tuple(pl.p(uc - OPEN_R, z, -0.12)), tuple(pl.p(uc + OPEN_R, z, -0.12)), tuple(pl.p(uc + OPEN_R, z + 0.25, -0.4)), tuple(pl.p(uc - OPEN_R, z + 0.25, -0.4))],
                [AT.uv('oak', 0, 0), AT.uv('oak', 0.4, 0), AT.uv('oak', 0.4, 0.19), AT.uv('oak', 0, 0.19)])
    for (sd, u, zs, w, h) in WINDOWS:   # windows: a dark pane and a sill standing proud of the wall
      if sd != side: continue
      R(pl, u - w / 2, u + w / 2, zs, zs + h, 'soot', w=0.025, grid=(2.0, 2.0))
      HX(K.frame8(pl, u - w / 2 - 0.12, u + w / 2 + 0.12, zs - 0.1, zs, -0.02, 0.07), skip=(0, 4))
    dial(side)
    # string courses as plain proud bands
    for zb in SC + [Z_CLK1]:
      o = H + SCP; pc = K.Plane(N * o, Vector((0, 0, 1)).cross(N), (0, 0, 1)); R(pc, -o, o, zb, zb + SCH * 0.7, 'ashlar', grid=(6.0, 1.0))
      V = (Vector((0, 0, SCH * 0.3)) - N * SCP).normalized(); Ls = math.hypot(SCP, SCH * 0.3)
      Pl(K.Plane(N * o + Vector((0, 0, zb + SCH * 0.7)), pc.U, V), [(-o, 0), (o, 0), (H, Ls), (-H, Ls)], 'ashlar', grid=(6.0, 1.0))
      Pl(K.Plane(N * H + Vector((0, 0, zb)), pc.U, N), [(-H, 0), (H, 0), (o, SCP), (-o, SCP)], 'ashlar', grid=(6.0, 1.0))
    # corbels as blocks under a flat soffit (the row reads at range), deck slab edge
    U = Vector((0, 0, 1)).cross(N)
    Pl(K.Plane(N * H + Vector((0, 0, Z_DECK0)), U, N), [(-H, 0), (H, 0), (DH, DH - H), (-DH, DH - H)], 'ashlar', grid=(6.0, 2.0))
    for k in range(5):
      u = -2.4 + 4.8 * k / 4
      HX(K.frame8(pl, u - 0.12, u + 0.12, Z_DECK0 - 0.5, Z_DECK0 - 0.002, 0.0, DH - H - 0.03), skip=(1, 4))
    R(K.Plane(N * DH, U, (0, 0, 1)), -DH, DH, Z_DECK0, Z_DECK, 'ashlar', grid=(6.0, 1.0))
    R(face_plane(side, DRUM), -DRUM, DRUM, Z_DECK, Z_DRUM1, 'ashlar', grid=(4.0, 4.0), holes=[(-0.42, 0.42, Z_DECK - 0.1, Z_DECK + 1.7)] if side == 'n' else [])
    if side == 'n': R(face_plane('n', DRUM), -0.42, 0.42, Z_DECK, Z_DECK + 1.7, 'oak', w=-0.2, grid=(4.0, 4.0))
    oc = DRUM + 0.12; pc = K.Plane(N * oc, U, (0, 0, 1)); R(pc, -oc, oc, Z_DRUM1, Z_DRUM1 + 0.13, 'ashlar', grid=(6.0, 1.0))
    Pl(K.Plane(N * DRUM + Vector((0, 0, Z_DRUM1)), U, N), [(-DRUM, 0), (DRUM, 0), (oc, 0.12), (-oc, 0.12)], 'ashlar', grid=(6.0, 1.0))
    Pl(K.Plane(N * oc + Vector((0, 0, Z_DRUM1 + 0.13)), U, (Vector((0, 0, 0.05)) + N * (SPH - oc)).normalized()), [(-oc, 0), (oc, 0), (SPH, math.hypot(0.05, SPH - oc)), (-SPH, math.hypot(0.05, SPH - oc))], 'lead', grid=(6.0, 1.0))
    # railing: rails and posts only
    ri = DH - 0.08; C = N * ri
    for z, a_, b_ in ((Z_DECK + 1.05, 0.065, 0.02), (Z_DECK + 0.14, 0.03, 0.03), (Z_DECK + 0.6, 0.02, 0.02)):
      BAR(tuple(C + U * (-ri + 0.0225) + Vector((0, 0, z))), tuple(C + U * (ri - 0.0225) + Vector((0, 0, z))), a_, b_, skip=(0, 1))
    for k in range(3):
      p = C + U * (-ri + 2 * ri * k / 3); BAR(tuple(p + Vector((0, 0, Z_DECK))), tuple(p + Vector((0, 0, Z_DECK + 1.1))), 0.045, 0.045, skip=(0,))
    # spire face
    e0 = N * SPH + Vector((0, 0, Z_SP0)); ap = Vector((0, 0, Z_APEX)); Vs = (ap - e0).normalized()
    Pl(K.Plane(e0, U, Vs), [(-SPH, 0.0), (SPH, 0.0), (0.0, (ap - e0).length)], 'slate', grid=(4.0, 7.0))
  top = K.Plane((0, 0, Z_DECK), (1, 0, 0), (0, 1, 0)); R(top, -DH, DH, -DH, DH, 'ashlar', grid=(4.0, 4.0))
  # plinth tops, door, steps
  for side in SIDES:
    N = SIDES[side]; U = Vector((0, 0, 1)).cross(N); V = (Vector((0, 0, PL_SLOPE - PL_TOP)) - N * PL_P).normalized(); L = math.hypot(PL_P, PL_SLOPE - PL_TOP)
    sp = K.Plane(N * (H + PL_P) + Vector((0, 0, PL_TOP)), U, V)
    if side != 's': Pl(sp, [(-(H + PL_P), 0), (H + PL_P, 0), (H, L), (-H, L)], 'ashlar', grid=(6.0, 1.0))
    else:
      for a_, b_ in ((-(H + PL_P), -0.84), (0.84, H + PL_P)): Pl(sp, [(a_, 0), (b_, 0), (min(max(b_, -H), H), L), (min(max(a_, -H), H), L)], 'ashlar', grid=(6.0, 1.0))
  pl = face_plane('s', H)
  for sgn in (-1, 1): HX(K.frame8(pl, *sorted((sgn * 0.6, sgn * 0.84)), 0.0, DOOR[1], -0.3, 0.04), skip=(0, 4))
  HX(K.frame8(pl, -1.05, 1.05, DOOR[1], DOOR[1] + 0.48, -0.3, 0.05), skip=(4,))
  R(pl, -0.6, 0.6, 0.0, DOOR[1], 'oak', w=-0.3, grid=(4.0, 4.0))
  HX(K.box8(-0.84, -(H + PL_P), Z_ST, 0.84, -H + 0.3, 0.0), 'ashlar', skip=(0,))
  HX(K.box8(-1.0, -(H + PL_P) - 0.37, Z_ST, 1.0, -(H + PL_P), -0.17), skip=(0,))
  # hips and finial
  ap = Vector((0, 0, Z_APEX))
  for sx, sy in CORNERS:
    p0 = Vector((sx * SPH, sy * SPH, Z_SP0)); K.tube(TW, AT, 'lead', tuple(p0 + Vector((sx, sy, 0)) * 0.012), tuple(ap - (ap - p0).normalized() * 0.25), 0.045, n=3, caps=False)
  K.lathe(TW, AT, 'verdigris', tuple(ap - Vector((0, 0, 0.45))), [(0.2, 0.0), (0.09, 0.42), (0.045, 0.62)], n=6, cap_top=False, cap_bot=False)
  K.lathe(TW, AT, 'verdigris', tuple(ap + Vector((0, 0, 0.17))), [(0.0, -0.18), (0.155, -0.09), (0.155, 0.09), (0.0, 0.18)], n=6, cap_top=False, cap_bot=False)
  K.tube(TW, AT, 'iron', tuple(ap + Vector((0, 0, 0.34))), tuple(ap + Vector((0, 0, 1.35))), 0.03, n=4)
  vane(ap)
BUDGET = {}
FNS = [course_streaks, plinth, door, shaft, clock_stage, belfry, gallery] + ([ground_room] if L0 else [])
for fn in FNS: fn()                                   # pass 0: streaks
PASS[0] = 1; K.STRETCH.clear(); rnd.seed(SEED); TW = K.MB('tower_wall', W); GL = K.MB('tower_glass', lambda p, n: (1, 1, 1)); HANDS.clear()
for fn in ([plinth, door, shaft, clock_stage, belfry, gallery] + ([ground_room] if L0 else []) if L0 else [lod1]):
  t0 = TW.tris(); fn(); BUDGET[fn.__name__] = TW.tris() - t0
COURSES[:] = sorted(set(COURSES + [PL_SLOPE]))
print('STRETCH', len(K.STRETCH), K.STRETCH[:40])
json.dump(K.STRETCH, open(OUT + '.stretch.json', 'w'))
# texel-density gate: dressed stone within reach of the street (< 3.2 m) at most 1.25x magnified, anything else that can
# be seen at most 1.5x (not an up-facing bed above the street, never in view; a high soffit seen from 15 m+ up to 2x)
BAD = [x for x in K.STRETCH if (x[3][2] < 3.2 and x[0] > 1.25) or (x[0] > 1.5 and not (x[3][2] > 3.2 and x[4] > 0.5)) and not (x[3][2] > 3.2 and x[4] < -0.5 and x[0] <= 2.0)]
if BAD and L0: raise SystemExit('STRETCH_FAIL %d dressed faces magnified: %s' % (len(BAD), BAD[:10]))
bpy.context.view_layer.update()
objs = [K.to_blender(TW, MAT, parent=root)]
if GL.F and L0: objs.append(K.to_blender(GL, GMAT, parent=root, colors=False))
for o in bpy.context.scene.objects:
  if o.type == 'EMPTY' and o.parent is None and o != root: o.parent = root
tris = TW.tris() + (GL.tris() if L0 else 0)
clock = {}
for name, (hb, base, rest, kind, side) in HANDS.items():
  e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.matrix_world = rest
  bpy.context.view_layer.update()
  K.to_blender(hb, MAT, parent=e, matrix=rest); tris += hb.tris()
  q = base.to_quaternion()   # 12 o'clock pose, Blender; glTF (x, y, z, w) = (x, z, -y, w)
  clock[name] = {'hand': kind, 'face': side, 'q12_gltf': [round(q.x, 6), round(q.z, 6), round(-q.y, 6), round(q.w, 6)],
                 'centre_gltf': [round(base.translation.x, 4), round(base.translation.z, 4), round(-base.translation.y, 4)]}
for o in bpy.context.scene.objects:
  if o.type == 'MESH' and o.parent and o.parent.name == 'vane' and not L0: tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
if L0:
  for o in bpy.context.scene.objects:
    if o.type == 'MESH' and o.parent and o.parent.name in ('door', 'bell', 'vane'): tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
  lk = bpy.data.objects.new('lookout', None); bpy.context.scene.collection.objects.link(lk); lk.parent = root
  lk.location = (0.0, DRUM + 0.52, Z_DECK + 1.62)   # on the north walkway, 0.9 m back from the rail
  lk['tw'] = json.dumps({'use': 'look', 'eye_m': 1.62, 'stand_z_m': round(Z_DECK, 3), 'facing': [0, 1, 0], 'facing_gltf': [0, 0, -1], 'railed': True, 'walkway_m': round(DH - 0.08 - DRUM, 2)})
  cl = bpy.data.objects.new('use_climb', None); bpy.context.scene.collection.objects.link(cl); cl.parent = root
  cl.location = (1.45, -1.05, 0.0); cl['tw'] = json.dumps({'use': 'climb', 'to': 'lookout', 'radius': 0.3})
bpy.context.view_layer.update()
tw = {'id': ID, 'kind': 'building', 'type': 'clock_tower', 'name': 'town clock tower', 'era': 'late 19th century, Veyra hill town',
      'size_m': [round(2 * DH, 2), round(2 * DH, 2), round(Z_APEX + 1.5 - Z_ST, 2)], 'street_z_m': Z_ST, 'bedded_m': round(-Z_ST, 2),
      'placement': 'origin = threshold / ground-floor level; the street meets the tower at z %.2f (glTF y %.2f): place that on the terrain' % (Z_ST, Z_ST),
      'front': [0, -1], 'door_side': 'south (-Y Blender, +Z glTF)', 'lookout_side': 'north',
      'lod': {'lod1': ID + '_lod1.glb', 'beyond_m': 40, 'animated_nodes_at_both_lods': ['clock_hour_*', 'clock_minute_*', 'vane'],
              'note': 'LOD1 carries its own hand and vane nodes (same names, pivots and rule): drive whichever LOD is shown'},
      'clock': {'hands': clock, 'rule': 'q = q12_gltf * axisAngle(local [0,1,0], -2*pi*turns); turns = (h%12 + m/60)/12 for hour, m/60 for minute (clockwise seen from the street)', 'rest_time': '%d:%02d' % TIME0},
      'uses': [{'use': 'enter', 'node': 'door'}, {'use': 'climb', 'node': 'use_climb', 'to': 'lookout'}, {'use': 'look', 'node': 'lookout'}, {'use': 'ring', 'node': 'bell'}],
      'tris': tris, 'material': 'one shared town atlas (town/atlas.py, Poly Haven CC0: old_stone_wall, medieval_blocks_03, roof_slates_03, weathered_planks, painted_plaster_wall, rusty_metal_02, green_metal_rust) + window_glass',
      'made_by': 'tools/pipes/buildings/town/clock_tower.py', 'lod_level': LOD}
root['tw'] = json.dumps(tw)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO', export_extras=True, export_vertex_color='ACTIVE', export_yup=True)
print('TOWER_DONE', OUT, 'LOD', LOD, 'tris', tris, json.dumps(BUDGET), 'wall', TW.tris(), 'glass', GL.tris(), json.dumps({k: v.tris() for k, (v, *_r) in HANDS.items()}) if L0 else '')
