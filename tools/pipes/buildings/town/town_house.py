# Town houses of Deadstill (town round 22 Dec night; ids town_house_a..f): the living town's street fronts, seen walking
# and driving past at 2-10 m, from the clock tower top and from the fields 50 m up. Original designs, a believable
# late-19th / early-20th century Veyra hill town (~1905):
#   walls     stone rubble with dressed ashlar quoins (long-and-short), soft red brick, or lime render in muted colours
#             (COLOR_0 tint of one neutral render scan), each on a projecting ashlar plinth; string courses on some
#   windows   real openings with deep reveals (wall material to the sash, painted lining behind it): a box frame, two
#             sliding sashes (6/6, 2/2 or 1/1 glazing bars), real glass (window_glass), curtains / blinds on some, a dark
#             room behind (the ground-floor room itself, or a closed room box upstairs); stone sills with rain streaks,
#             stone lintels (keystones on some), render architraves on rendered houses, louvred shutters on one
#   door      panelled leaf on its own hinge node 'door' (tw use 'door'), a glazed fanlight over it, stone steps from the
#             street (tw street_z_m), a boot scraper; a ground-floor room behind it you can walk into (tw use 'enter')
#   roof      slate or plain clay tile, gable (eaves along the street or gable to the street) or hipped; fascia, soffit,
#             bargeboards or flush verges, ridge roll / ridge tiles, hip rolls; gabled dormers on some
#   chimneys  brick, rubble or rendered stacks with a corbelled cap, terracotta pots sooted at the rim, lead flashing
#   rainwater cast-iron half-round gutters on the fascia, downpipes with brackets and a shoe at the street
#   shop      (town_house_c) painted timber shop front: pilasters, blank fascia and cornice (no lettering), a display
#             window over a stall riser, a recessed glazed door, a striped canvas awning on iron arms
#   weather   COLOR_0 (linear multiplier of the shared house atlas, town/house_atlas.py): rising damp and moss at the
#             foot, rain streaks under every sill, grime under the eaves, soot on the stacks
# One shared atlas material + window_glass. LOD0 6-10k tris; LOD1 (LOD=1, beyond 40 m) <= 1.5k with the same outline.
#   python3 town_house.py -- CELLS_JSON ATLAS_DIR OUT.glb ID [LOD]       (bpy 5.x module or blender -b -P)
import bpy, sys, os, math, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import mesh as K
from mathutils import Vector, Matrix, noise

A_ = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
CELLS, ATL, OUT, ID = A_[0], A_[1], A_[2], A_[3]; LOD = int(A_[4]) if len(A_) > 4 else 0
L0 = LOD == 0
AT = K.Atlas(CELLS)

# ---------------------------------------------------------------- the six houses
# colours are linear COLOR_0 multipliers of the neutral atlas cells (render ~0.42 lin, paint ~0.52 lin)
WHITE, CREAM = (0.929, 0.906, 0.854), (0.892, 0.817, 0.684)
SPECS = {
  'town_house_a': dict(   # two-storey rubble house, three bays, central door, slate gable roof, end stacks
    name='stone house, three bays', seed=11, W=8.6, D=7.2, floors=[3.05, 2.85], zst=-0.32, T=0.5, rv=0.2,
    bands=[(None, None, 'rubble', (0.86, 0.84, 0.8))], quoins='dressed', plinth=0.5, string=None,
    roof=dict(kind='gable', pitch=40, cover='slate', ov=0.3, vo=0.08, verge='stone', tint=(0.5, 0.52, 0.57)),
    chimneys=[dict(x=-3.82, y=0.0, w=0.98, d=0.62, up=1.05, cell='rubble', pots=2), dict(x=3.82, y=0.0, w=0.98, d=0.62, up=1.05, cell='rubble', pots=3)],
    frame=WHITE, door_col=(0.126, 0.223, 0.156), sill='stone', head='lintel', bars='6/6',
    front=[('win', -2.75, 0.82, 1.05, 1.62), ('door', 0.0, 0.0, 1.02, 2.2), ('win', 2.75, 0.82, 1.05, 1.62),
           ('win', -2.75, 3.85, 1.0, 1.5), ('win', 0.0, 3.85, 1.0, 1.5), ('win', 2.75, 3.85, 1.0, 1.5)],
    back=[('win', -1.6, 0.95, 0.9, 1.3), ('win', 1.9, 3.9, 0.9, 1.3)], left=[('win', 0.9, 3.95, 0.7, 1.1)], right=[],
    curtains={1: (0.55, 0.18, 0.14), 3: (0.75, 0.68, 0.5), 5: (0.55, 0.18, 0.14)}, fan='rect'),
  'town_house_b': dict(   # tall narrow brick town house, three storeys + dormer, side door, tall party stacks
    name='brick town house, two bays', seed=12, W=5.8, D=8.6, floors=[3.2, 3.0, 2.8], zst=-0.48, T=0.42, rv=0.13,
    bands=[(None, None, 'brick', (1.0, 1.0, 1.0))], quoins=None, plinth=0.62, string=[3.2],
    roof=dict(kind='gable', pitch=36, cover='slate', ov=0.32, vo=0.06, verge='stone', tint=(0.62, 0.64, 0.7)),
    chimneys=[dict(x=-2.5, y=0.6, w=0.72, d=1.3, up=1.3, cell='brick', pots=4), dict(x=2.5, y=0.6, w=0.72, d=1.3, up=1.3, cell='brick', pots=4)],
    dormers=[dict(u=0.95, w=1.25, h=1.15)],
    frame=CREAM, door_col=(0.312, 0.074, 0.059), sill='stone', head='keystone', bars='2/2',
    front=[('door', -1.45, 0.0, 1.0, 2.3), ('win', 1.2, 0.78, 1.1, 1.85),
           ('win', -1.35, 4.0, 1.05, 1.85), ('win', 1.2, 4.0, 1.05, 1.85),
           ('win', -1.35, 7.0, 1.0, 1.55), ('win', 1.2, 7.0, 1.0, 1.55)],
    back=[('win', 1.0, 0.95, 0.9, 1.4), ('win', -1.0, 4.1, 0.9, 1.5), ('win', -1.0, 7.1, 0.9, 1.3)], left=[], right=[],
    curtains={1: (0.62, 0.56, 0.4), 2: (0.3, 0.36, 0.22), 4: (0.62, 0.56, 0.4)}, fan='rect'),
  'town_house_c': dict(   # rendered shop house, timber shop front with awning, clay tile roof, two dormers
    name='rendered shop house', seed=13, W=7.4, D=7.6, floors=[3.5, 2.9], zst=-0.14, T=0.45, rv=0.12,
    bands=[(None, None, 'render', (0.894, 0.732, 0.488))], quoins=None, plinth=0.42, string=[3.5],
    roof=dict(kind='gable', pitch=46, cover='tiles', ov=0.34, vo=0.22, verge='barge', tint=(0.78, 0.66, 0.62)),
    chimneys=[dict(x=-3.25, y=0.0, w=0.62, d=0.95, up=0.95, cell='brick', pots=2), dict(x=2.0, y=0.35, w=0.62, d=0.7, up=0.9, cell='brick', pots=1)],
    dormers=[dict(u=-1.7, w=1.15, h=1.1), dict(u=1.7, w=1.15, h=1.1)],
    frame=(0.854, 0.840, 0.780), door_col=(0.149, 0.223, 0.238), sill='stone', head='architrave', bars='2/2',
    pipe_x=3.6, shop=dict(u0=-3.25, u1=3.25, door_u=2.15, door_w=1.0, col=(0.149, 0.223, 0.238), awning=(0.52, 0.2, 0.17)),
    front=[('win', -2.4, 4.3, 1.0, 1.55), ('win', 0.0, 4.3, 1.0, 1.55), ('win', 2.4, 4.3, 1.0, 1.55)],
    back=[('door2', -1.9, 0.0, 0.95, 2.1), ('win', 0.2, 0.95, 0.9, 1.3), ('win', -1.5, 4.4, 0.9, 1.3)], left=[], right=[],
    curtains={0: (0.75, 0.7, 0.55), 2: (0.75, 0.7, 0.55)}, fan=None),
  'town_house_d': dict(   # detached rendered villa, five bays, hipped slate roof, central stacks, quoins, door hood
    name='detached rendered house, five bays', seed=14, W=10.8, D=8.4, floors=[3.15, 2.9], zst=-0.32, T=0.48, rv=0.13,
    bands=[(None, None, 'render', (0.583, 0.644, 0.596))], quoins='dressed', plinth=0.55, string=None,
    roof=dict(kind='hip', pitch=31, cover='slate', ov=0.42, tint=(0.74, 0.76, 0.8)),
    chimneys=[dict(x=-2.2, y=0.0, w=0.66, d=1.1, up=1.15, cell='brick', pots=3), dict(x=2.2, y=0.0, w=0.66, d=1.1, up=1.15, cell='brick', pots=3)],
    frame=WHITE, door_col=(0.089, 0.104, 0.126), sill='stone', head='architrave', bars='6/6', hood=True,
    front=[('win', -4.0, 0.8, 1.0, 1.65), ('win', -2.0, 0.8, 1.0, 1.65), ('door', 0.0, 0.0, 1.05, 2.25), ('win', 2.0, 0.8, 1.0, 1.65), ('win', 4.0, 0.8, 1.0, 1.65),
           ('win', -4.0, 3.95, 1.0, 1.5), ('win', -2.0, 3.95, 1.0, 1.5), ('win', 0.0, 3.95, 1.0, 1.5), ('win', 2.0, 3.95, 1.0, 1.5), ('win', 4.0, 3.95, 1.0, 1.5)],
    back=[('win', -2.6, 0.9, 1.0, 1.5), ('win', 2.6, 0.9, 1.0, 1.5), ('win', 0.0, 3.95, 1.0, 1.4)],
    left=[('win', 0.0, 3.95, 1.0, 1.45)], right=[('win', 0.0, 0.85, 1.0, 1.6)],
    curtains={0: (0.36, 0.42, 0.3), 4: (0.36, 0.42, 0.3), 6: (0.8, 0.74, 0.58), 8: (0.8, 0.74, 0.58)}, fan='rect'),
  'town_house_e': dict(   # gable-to-street brick house, steep clay tiles, bargeboards, attic window
    name='gable-fronted brick house', seed=15, W=6.4, D=9.2, floors=[3.0, 2.8], zst=-0.16, T=0.4, rv=0.12,
    bands=[(None, None, 'brick', (0.8, 0.76, 0.72))], quoins='dressed', plinth=0.45, string=[3.0],
    roof=dict(kind='gable_front', pitch=50, cover='tiles', ov=0.3, vo=0.32, verge='barge', tint=(0.72, 0.6, 0.56)),
    chimneys=[dict(x=0.0, y=2.6, w=0.95, d=0.62, up=1.0, cell='brick', pots=2)],
    frame=(0.892, 0.877, 0.817), door_col=(0.186, 0.238, 0.312), sill='stone', head='lintel', bars='2/2',
    front=[('door', -1.5, 0.0, 0.98, 2.2), ('win', 1.3, 0.8, 1.2, 1.65), ('win', -1.4, 3.75, 0.95, 1.5), ('win', 1.3, 3.75, 0.95, 1.5), ('win', 0.0, 6.35, 0.7, 1.05)],
    back=[('win', 0.0, 0.95, 0.9, 1.3), ('win', 0.0, 3.85, 0.9, 1.3)], left=[('win', 1.6, 0.9, 0.9, 1.4), ('win', -2.0, 3.85, 0.85, 1.3)], right=[('win', -1.2, 3.85, 0.85, 1.3)],
    curtains={1: (0.7, 0.62, 0.44), 2: (0.5, 0.2, 0.2), 3: (0.5, 0.2, 0.2)}, fan='rect'),
  'town_house_f': dict(   # three storeys: rubble ground floor, pink render above, hipped clay roof, shutters
    name='three-storey house with shutters', seed=16, W=8.0, D=8.2, floors=[3.15, 2.95, 2.75], zst=-0.32, T=0.5, rv=0.14,
    bands=[(None, 3.15, 'rubble', (0.98, 0.96, 0.92)), (3.15, None, 'render', (0.881, 0.664, 0.583))], quoins=None, plinth=0.5, string=[3.15],
    roof=dict(kind='hip', pitch=30, cover='tiles', ov=0.5, tint=(0.74, 0.62, 0.58)),
    chimneys=[dict(x=-2.6, y=1.2, w=0.6, d=0.9, up=1.0, cell='render', pots=2), dict(x=2.6, y=1.2, w=0.6, d=0.9, up=1.0, cell='render', pots=2)],
    frame=(0.854, 0.832, 0.773), door_col=(0.253, 0.178, 0.119), sill='stone', head='lintel', bars='2/2', shutters=(0.312, 0.409, 0.371),
    front=[('win', -2.5, 0.8, 1.0, 1.6), ('door', 0.0, 0.0, 1.1, 2.3), ('win', 2.5, 0.8, 1.0, 1.6),
           ('win', -2.5, 4.0, 0.95, 1.55), ('win', 0.0, 4.0, 0.95, 1.55), ('win', 2.5, 4.0, 0.95, 1.55),
           ('win', -2.5, 6.95, 0.9, 1.35), ('win', 0.0, 6.95, 0.9, 1.35), ('win', 2.5, 6.95, 0.9, 1.35)],
    back=[('win', -1.5, 0.95, 0.9, 1.35), ('win', 1.5, 4.05, 0.9, 1.4)], left=[('win', 0.0, 4.05, 0.85, 1.35)], right=[],
    curtains={4: (0.8, 0.76, 0.62), 6: (0.6, 0.3, 0.22), 7: (0.8, 0.76, 0.62)}, fan='rect'),
}
S = SPECS[ID]; SEED = S['seed']; rnd = random.Random(SEED)
HX, HD = S['W'] / 2, S['D'] / 2; T = S['T']; ZST = S['zst']; FL = S['floors']
ZF = [sum(FL[:k]) for k in range(len(FL))]; ZE = sum(FL)          # floor levels, eaves (wall top)
RF = S['roof']; PITCH = math.tan(math.radians(RF['pitch'])); TH = 0.16
GABLE_FRONT = RF['kind'] == 'gable_front'
RHX, RHD = (HD, HX) if GABLE_FRONT else (HX, HD)                 # roof frame: ridge along local x
ZR = ZE + TH + RHD * PITCH                                       # ridge (top surface)
FACES = {'front': Vector((0, -1, 0)), 'right': Vector((1, 0, 0)), 'back': Vector((0, 1, 0)), 'left': Vector((-1, 0, 0))}
HALF = {'front': HD, 'back': HD, 'right': HX, 'left': HX}
OTHER = {'front': HX, 'back': HX, 'right': HD, 'left': HD}
def FP(face, w=0.0):
  N = FACES[face]; return K.Plane(N * (HALF[face] + w), Vector((0, 0, 1)).cross(N), (0, 0, 1))
def band_at(z):
  for (a, b, c, t) in S['bands']:
    if (a is None or z >= a - 1e-6) and (b is None or z < b - 1e-6): return c, t
  return S['bands'][-1][2], S['bands'][-1][3]
def along(p, face):
  N = FACES[face]; U = Vector((0, 0, 1)).cross(N); return (p - N * HALF[face]).dot(U)

# ---------------------------------------------------------------- weathering (COLOR_0) x tint
TINT = [(1.0, 1.0, 1.0)]
STAINS = []     # (face, a, b, ztop, L, strength)
def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def face_of(n):
  for f, N in FACES.items():
    if n.dot(N) > 0.9: return f
  return None
def W(p, n):
  z = p.z
  t = 0.9 + 0.08 * noise.noise(p * 0.37 + Vector((SEED, 0, 0))) + 0.04 * noise.noise(p * 1.6 + Vector((3, 1, 7)))
  r = g = b = t
  if n.z < 0.6:
    hb = smooth(1.0 - (z - ZST) / 1.0) ** 1.5                    # rising damp, algae and moss at the foot
    m = hb * (0.55 + 0.45 * noise.noise(p * 2.3 + Vector((9, 2, SEED)))) * (0.8 + 0.4 * max(0.0, n.y))
    m = max(0.0, min(1.0, m)); r *= 1 - 0.5 * m; g *= 1 - 0.36 * m; b *= 1 - 0.52 * m
    if ZE - 1.2 < z < ZE + 0.1 and n.z > -0.5: f = smooth((z - (ZE - 1.2)) / 1.2) * 0.16; r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.9   # grime under the eaves
    for zc in S.get('string') or []:
      d = zc - z
      if -0.01 < d < 0.7: f = (1 - d / 0.7) ** 1.6 * 0.22; r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.9
    fc = face_of(n)
    if fc:
      a = along(p, fc)
      for (sf, sa, sb, zt, L, s) in STAINS:
        if sf != fc or not (sa - 0.05 <= a <= sb + 0.05) or not (zt - L - 0.01 <= z <= zt + 0.02): continue
        e = min(smooth((a - sa + 0.05) / 0.1), smooth((sb + 0.05 - a) / 0.1)); h = smooth((z - (zt - L)) / L) ** 0.8
        f = max(0.0, min(1.0, s * e * h * (0.8 + 0.25 * noise.noise(Vector((a * 7.0, z * 0.7, 3.0))))))
        r *= 1 - 0.4 * f; g *= 1 - 0.4 * f; b *= 1 - 0.36 * f
  else:
    up = max(0.0, n.z)
    if z > 0.1: l = up * (0.25 + 0.2 * noise.noise(p * 3.1)); r *= 1 - 0.16 * l; g *= 1 - 0.05 * l; b *= 1 - 0.28 * l
  c = TINT[0]
  return (max(0.03, min(1.0, r * c[0])), max(0.03, min(1.0, g * c[1])), max(0.03, min(1.0, b * c[2])))
class tinted:
  def __init__(s, c): s.c = c
  def __enter__(s): s.prev = TINT[0]; TINT[0] = s.c
  def __exit__(s, *a): TINT[0] = s.prev
def W_flat(p, n):   # joinery, glass-side parts: tint and a little dirt, no streak/damp maps
  t = 0.94 + 0.06 * noise.noise(p * 2.1); c = TINT[0]; return tuple(min(1.0, t * x) for x in c)

TW = K.MB('house_wall', W)       # everything fixed to the house, one material
GL = K.MB('house_glass', lambda p, n: (1, 1, 1))
GRID = (1.0, 0.8) if L0 else (3.0, 3.0)
def R(*a, **k): k.setdefault('grid', GRID); return K.region(k.pop('mb', TW), AT, *a, **k)
def Pl(*a, **k): k.setdefault('grid', (0.75, 0.75) if L0 else (4.0, 4.0)); return K.poly(k.pop('mb', TW), AT, *a, **k)
def DR(): return 'dressed%d' % rnd.randrange(4)
def HXb(c, cell='dressed', mb=None, skip=()): K.hexa(mb or TW, AT, c, DR() if cell == 'dressed' else cell, rnd, skip=skip)
def BOX(pl, u0, u1, v0, v1, w0, w1, cell, skip=(), mb=None): HXb(K.frame8(pl, min(u0, u1), max(u0, u1), v0, v1, min(w0, w1), max(w0, w1)), cell, mb=mb, skip=skip)
def quad(mb, pts, cell, uvq=((0, 0), (1, 0), (1, 1), (0, 1)), scale=(1.0, 1.0)):
  mb.face([tuple(p) for p in pts], [AT.uv(cell, min(1, max(0, a * scale[0])), min(1, max(0, b * scale[1]))) for a, b in uvq])

# ---------------------------------------------------------------- openings
OPEN = []   # dicts: face, kind, u, zs, w, h, idx, storey
def collect():
  idx = 0
  for face in ('front', 'back', 'left', 'right'):
    for o in S.get(face, []):
      kind, u, zs, w, h = o
      st = max(k for k in range(len(ZF)) if ZF[k] <= zs + 0.01) if kind not in ('door', 'door2') else 0
      d = dict(face=face, kind=kind, u=u, zs=zs, w=w, h=h, storey=st, idx=idx if face == 'front' else None)
      if kind == 'door' or kind == 'door2':
        d['fan'] = (0.42 if S.get('fan') and kind == 'door' else 0.0); d['hh'] = h + d['fan'] + 0.06   # frame head above the leaf / fanlight
      OPEN.append(d)
      if face == 'front': idx += 1
  for o in OPEN:
    if o['kind'] == 'win':
      s = rnd.uniform(0.45, 0.8); hw = o['w'] / 2 + 0.12
      STAINS.append((o['face'], o['u'] - hw, o['u'] + hw, o['zs'] - 0.08, rnd.uniform(1.0, 2.2), s))
      for sg in (-1, 1): STAINS.append((o['face'], o['u'] + sg * hw - 0.06, o['u'] + sg * hw + 0.04, o['zs'] - 0.08, rnd.uniform(1.6, 2.6), 0.5))
def holes_for(face):
  out = []
  for o in OPEN:
    if o['face'] != face: continue
    if o['kind'] == 'win': out.append((o['u'] - o['w'] / 2, o['u'] + o['w'] / 2, o['zs'], o['zs'] + o['h']))
    else: out.append((o['u'] - o['w'] / 2 - 0.07, o['u'] + o['w'] / 2 + 0.07, 0.0, o['hh']))
  if face == 'front' and S.get('shop'): sp = S['shop']; out.append((sp['u0'], sp['u1'], 0.0, SHOP_H))
  return out
def local_streaks(face):
  return [(a, b, zt - L, zt) for (f, a, b, zt, L, s) in STAINS if f == face]
SHOP_H = 2.95

def reveal(pl, u0, u1, z0, z1, wa, wb, cell, tint, sides=(1, 1, 1, 0), off=(0.0, 0.0)):
  """the four faces of a wall opening between depth wa (nearer the face) and wb (deeper, < wa): jambs, head, foot"""
  with tinted(tint):
    N = pl.N; U = pl.U; Z = Vector((0, 0, 1)); d0, d1 = -wa, -wb
    if sides[0]: R(K.Plane(pl.p(u0, 0, 0), -N, Z), d0, d1, z0, z1, cell, off=off, grid=(1.0, 1.0))                      # left jamb, faces +U
    if sides[1]: R(K.Plane(pl.p(u1, 0, 0), N, Z), -d1, -d0, z0, z1, cell, off=off, grid=(1.0, 1.0))                       # right jamb, faces -U
    if sides[2]: R(K.Plane(pl.p(0, z1, 0), U, N), u0, u1, wb, wa, cell, off=off, grid=(1.0, 1.0))                        # head soffit, faces down
    if sides[3]: R(K.Plane(pl.p(0, z0, 0), U, -N), u0, u1, -wa, -wb, cell, off=off, grid=(1.0, 1.0))                     # foot, faces up

def room_box(face, u0, u1, z0, z1, depth, hole, wall_tint=(0.75, 0.62, 0.5)):
  """closed room seen through an upstairs window: inward faces behind the wall's inner face"""
  pl = FP(face); N = pl.N; U = pl.U; Z = Vector((0, 0, 1)); wi, wo = -T, -T - depth
  with tinted(wall_tint):
    R(K.Plane(pl.p(0, 0, wi), -U, Z), -u1, -u0, z0, z1, 'room', holes=[(-hole[1], -hole[0], hole[2], hole[3])], grid=(2.0, 2.0))   # front-inner (faces the room)
    R(K.Plane(pl.p(0, 0, wo), U, Z), u0, u1, z0, z1, 'room', grid=(2.0, 2.0))                                                      # back, faces outward (toward the window)
    R(K.Plane(pl.p(u0, 0, 0), -N, Z), -wi, -wo, z0, z1, 'room', grid=(2.0, 2.0))
    R(K.Plane(pl.p(u1, 0, 0), N, Z), wo, wi, z0, z1, 'room', grid=(2.0, 2.0))
  with tinted((0.9, 0.86, 0.8)): R(K.Plane(pl.p(0, z1, 0), U, N), u0, u1, wo, wi, 'room', grid=(2.0, 2.0))          # ceiling, faces down
  with tinted((1.0, 1.0, 1.0)): R(K.Plane(pl.p(0, z0, 0), U, -N), u0, u1, -wi, -wo, 'floor', grid=(2.0, 2.0))       # floor, faces up

def sash_window(pl, u, zs, w, h, rv, bars, frame, wd=None):
  """box frame + two sashes + glazing bars at depth rv behind the face; glass per sash"""
  fw, sw = 0.06, 0.045; wf0, wf1 = -rv - 0.08, -rv + 0.03
  with tinted(frame):
    e_ = 0.002
    BOX(pl, u - w / 2 + e_, u - w / 2 + fw, zs + e_, zs + h - e_, wf0, wf1, 'paint', skip=(0, 1))
    BOX(pl, u + w / 2 - fw, u + w / 2 - e_, zs + e_, zs + h - e_, wf0, wf1, 'paint', skip=(0, 1))
    BOX(pl, u - w / 2 + fw, u + w / 2 - fw, zs + h - fw, zs + h - e_, wf0, wf1, 'paint', skip=(3, 5, 0))
    BOX(pl, u - w / 2 + fw, u + w / 2 - fw, zs + e_, zs + 0.05, wf0 - 0.02, wf1 + 0.01, 'paint', skip=(3, 5))
    ia, ib, za, zb = u - w / 2 + fw, u + w / 2 - fw, zs + 0.05, zs + h - fw
    zm = (za + zb) / 2; lift = 0.0
    for k, (s0, s1, d0, d1) in enumerate(((zm - 0.02, zb, -rv - 0.02, -rv + 0.02), (za + lift, zm + 0.02 + lift, -rv - 0.065, -rv - 0.025))):
      BOX(pl, ia, ia + sw, s0, s1, d0, d1, 'paint', skip=(0, 1)); BOX(pl, ib - sw, ib, s0, s1, d0, d1, 'paint', skip=(0, 1))
      tr = 0.05 if k == 0 else 0.035; br = 0.035 if k == 0 else 0.07
      BOX(pl, ia + sw, ib - sw, s1 - tr, s1, d0, d1, 'paint', skip=(3, 5)); BOX(pl, ia + sw, ib - sw, s0, s0 + br, d0, d1, 'paint', skip=(3, 5))
      ga, gb, gz0, gz1 = ia + sw, ib - sw, s0 + br, s1 - tr; gm = (d0 + d1) / 2
      GL.face([tuple(pl.p(ga, gz0, gm)), tuple(pl.p(gb, gz0, gm)), tuple(pl.p(gb, gz1, gm)), tuple(pl.p(ga, gz1, gm))], [AT.uv('winfar', 0.5, 0.5)] * 4)
      nv = {'6/6': 2, '2/2': 1, '1/1': 0}[bars]; nh = 1 if bars == '6/6' else 0
      for j in range(nv):
        x = ga + (gb - ga) * (j + 1) / (nv + 1); BOX(pl, x - 0.011, x + 0.011, gz0, gz1, d0 + 0.006, d1 - 0.006, 'paint', skip=(0, 1))
      for j in range(nh):
        zz = gz0 + (gz1 - gz0) * (j + 1) / (nh + 1); BOX(pl, ga, gb, zz - 0.011, zz + 0.011, d0 + 0.004, d1 - 0.004, 'paint', skip=(3, 5))

def curtains(pl, u, zs, w, h, rv, col):
  wc = -rv - 0.16; a = u - w / 2 + 0.06; b = u + w / 2 - 0.06; cw = (b - a) * 0.3
  with tinted(col):
    for (x0, x1) in ((a - 0.08, a + cw), (b - cw, b + 0.08)):
      for flip in (False, True):
        pts = [pl.p(x0, zs + 0.04, wc), pl.p(x1, zs + 0.04, wc), pl.p(x1, zs + h + 0.1, wc), pl.p(x0, zs + h + 0.1, wc)]
        if flip: pts = [p - pl.N * 0.004 for p in pts][::-1]
        quad(TW, pts, 'curtain', ((0, 0), (0.6, 0), (0.6, 1), (0, 1)) if not flip else ((0, 1), (0.6, 1), (0.6, 0), (0, 0))[::-1][::-1])

def window(o):
  face, u, zs, w, h = o['face'], o['u'], o['zs'], o['w'], o['h']
  pl = FP(face); rv = S['rv']; cell, wt = band_at(zs + h / 2)
  stone = S.get('quoins') == 'dressed' or cell == 'rubble'
  # reveal: wall material out to the sash, painted lining from the sash to the inner face
  rc = 'ashlar' if cell == 'rubble' else cell   # dressed reveals in rubble walls
  reveal(pl, u - w / 2, u + w / 2, zs, zs + h, 0.0, -rv - 0.08, rc, wt, sides=(1, 1, 1, 0))
  reveal(pl, u - w / 2, u + w / 2, zs, zs + h, -rv - 0.08, -T, 'paint', (0.743, 0.721, 0.669), sides=(1, 1, 1, 1))
  # sill: stone, weathered slope, projecting nose, runs to the frame
  with tinted((1.0, 0.98, 0.95)):
    u0, u1 = u - w / 2 - 0.1, u + w / 2 + 0.1; q = lambda a, b, c: tuple(pl.p(a, b, c))
    HXb([q(u0, zs - 0.13, 0.065), q(u1, zs - 0.13, 0.065), q(u1, zs - 0.13, -rv - 0.06), q(u0, zs - 0.13, -rv - 0.06),
         q(u0, zs - 0.03, 0.065), q(u1, zs - 0.03, 0.065), q(u1, zs + 0.01, -rv - 0.06), q(u0, zs + 0.01, -rv - 0.06)], skip=(4,))
    head = S.get('head')
    if head in ('lintel', 'keystone'):
      lw = w / 2 + 0.16; BOX(pl, u - lw, u + lw, zs + h, zs + h + 0.26, -0.12, 0.025, 'dressed', skip=(0, 4))
      if head == 'keystone': BOX(pl, u - 0.1, u + 0.1, zs + h - 0.03, zs + h + 0.3, -0.05, 0.055, 'dressed', skip=(4,))
    elif head == 'architrave':
      with tinted(tuple(c * 1.06 for c in wt)):
        aw = 0.12; e = 0.035
        BOX(pl, u - w / 2 - aw, u - w / 2 - 0.002, zs, zs + h + aw, 0.0, e, cell, skip=(0, 4))
        BOX(pl, u + w / 2 + 0.002, u + w / 2 + aw, zs, zs + h + aw, 0.0, e, cell, skip=(0, 4))
        BOX(pl, u - w / 2 - 0.002, u + w / 2 + 0.002, zs + h + 0.002, zs + h + aw, 0.0, e, cell, skip=(3, 5, 4))
        BOX(pl, u - w / 2 - aw - 0.04, u + w / 2 + aw + 0.04, zs + h + aw, zs + h + aw + 0.07, 0.0, e + 0.04, cell, skip=(4,))   # cornice
    if stone and L0 and head != 'architrave':   # dressed jambs either side
      for sg in (-1, 1):
        for k in range(2):
          a_, b_ = sorted((u + sg * w / 2, u + sg * (w / 2 + (0.2 if k == 0 else 0.15))))
          BOX(pl, a_, b_, zs + h * k / 2, zs + h * (k + 1) / 2 - 0.006, 0.0, 0.022, 'dressed', skip=(4,) + ((0,) if k else ()))
  sash_window(pl, u, zs, w, h, rv, S['bars'] if face == 'front' else '1/1', S['frame'])   # glazing bars on the street front; plain sashes behind
  cur = (S.get('curtains') or {}).get(o['idx']) if face == 'front' else ((0.6, 0.55, 0.42) if rnd.random() < 0.4 else None)
  if cur: curtains(pl, u, zs, w, h, rv, cur)
  elif o['storey'] > 0:   # a half-drawn blind
    with tinted((0.95, 0.9, 0.78)):
      bz = zs + h - 0.06 - h * rnd.uniform(0.15, 0.35); wc = -rv - 0.1
      for fl_ in (0, 1):
        pts = [pl.p(u - w / 2 + 0.003, bz, wc), pl.p(u + w / 2 - 0.003, bz, wc), pl.p(u + w / 2 - 0.003, zs + h - 0.003, wc), pl.p(u - w / 2 + 0.003, zs + h - 0.003, wc)]
        if fl_: pts = [p - pl.N * 0.004 for p in pts][::-1]
        quad(TW, pts, 'curtain', ((0, 0), (1, 0), (1, 0.4), (0, 0.4)))
  if S.get('shutters') and o['storey'] > 0:
    with tinted(S['shutters']):
      for sg in (-1, 1):
        a_, b_ = sorted((u + sg * (w / 2 + 0.03), u + sg * (w / 2 + 0.03 + w / 2)))
        BOX(pl, a_, b_, zs + 0.02, zs + h, 0.003, 0.035, 'paint', skip=())
        for k in range(1, 3):   # ledges
          zz = zs + h * k / 3; BOX(pl, a_ + 0.03, b_ - 0.03, zz - 0.03, zz + 0.03, 0.035, 0.05, 'paint', skip=(4,))
        hx_ = u + sg * (w / 2 + 0.02); BOX(pl, hx_ - 0.03, hx_ + 0.03, zs + h * 0.8 - 0.015, zs + h * 0.8 + 0.015, 0.0, 0.05, 'iron')
  # room behind
  if o['storey'] > 0 or face != 'front' or True:
    if o['storey'] > 0:
      z0 = ZF[o['storey']] + 0.02; z1 = (ZF[o['storey'] + 1] if o['storey'] + 1 < len(ZF) else ZE) - 0.2
      lim = OTHER[face] - T - 0.03; bw = w / 2 + 0.7
      if face in ('left', 'right') and any(q2['face'] in ('front', 'back') and q2['kind'] == 'win' and q2['storey'] == o['storey'] for q2 in OPEN):
        lim -= 1.33   # side rooms stop short of the front/back room boxes (no overlapping floors / ceilings)
      for q2 in OPEN:
        if q2 is not o and q2['face'] == face and q2['kind'] == 'win' and q2['storey'] == o['storey']:
          bw = min(bw, abs(q2['u'] - u) / 2 - 0.03)
      u0b, u1b = max(-lim, u - bw), min(lim, u + bw)
      room_box(face, u0b, u1b, z0, max(z1, zs + h + 0.15), min(1.3, 2 * HALF[face] - 2 * T - 1.4), (u - w / 2, u + w / 2, zs, zs + h))

# ---------------------------------------------------------------- doors
DOOR_NODES = []
def door(o):
  face, u, w, h = o['face'], o['u'], o['w'], o['h']; pl = FP(face); fh = o['fan']; hh = o['hh']
  cell, wt = band_at(1.0); main = o['kind'] == 'door'
  e = 0.07   # frame width each side of the leaf
  # outer reveal in wall material to the frame, frame + panelled lining behind
  reveal(pl, u - w / 2 - e, u + w / 2 + e, 0.0, hh, 0.0, -T + 0.12, 'ashlar' if cell == 'rubble' else cell, wt, sides=(1, 1, 1, 0))
  with tinted((1.0, 0.98, 0.95)):
    BOX(pl, u - w / 2 - e, u + w / 2 + e, -0.12, 0.0, -T - 0.0, 0.0, 'dressed', skip=(0,))   # threshold stone
  with tinted(S['frame']):
    wf0, wf1 = -T, -T + 0.12
    BOX(pl, u - w / 2 - e + 0.002, u - w / 2, 0.0, hh - 0.002, wf0 + 0.002, wf1, 'paint', skip=(0, 1)); BOX(pl, u + w / 2, u + w / 2 + e - 0.002, 0.0, hh - 0.002, wf0 + 0.002, wf1, 'paint', skip=(0, 1))
    BOX(pl, u - w / 2, u + w / 2, hh - 0.06, hh - 0.002, wf0 + 0.002, wf1, 'paint', skip=(3, 5, 1))
    sb0, sb1 = -T + 0.107, -T + 0.125   # stop beads on the street side of the leaf: they hide the hinge and latch gaps, the leaf swings away from them
    BOX(pl, u - w / 2, u - w / 2 + 0.06, 0.0, h, sb0, sb1, 'paint', skip=(0, 1)); BOX(pl, u + w / 2 - 0.04, u + w / 2, 0.0, h, sb0, sb1, 'paint', skip=(0, 1))
    BOX(pl, u - w / 2 + 0.06, u + w / 2 - 0.04, h - 0.04, h, sb0, sb1, 'paint', skip=(3, 5))
    if fh:
      BOX(pl, u - w / 2, u + w / 2, h, h + 0.07, wf0, wf1 + 0.02, 'paint', skip=(3, 5))   # transom
      gz0, gz1, gw = h + 0.07, hh - 0.06, -T + 0.06
      GL.face([tuple(pl.p(u - w / 2, gz0, gw)), tuple(pl.p(u + w / 2, gz0, gw)), tuple(pl.p(u + w / 2, gz1, gw)), tuple(pl.p(u - w / 2, gz1, gw))], [AT.uv('winfar', 0.5, 0.5)] * 4)
      for k in range(1, 5):   # fan bars radiating from the transom centre
        x = u - w / 2 + w * k / 5; p0 = pl.p(u, gz0, gw + 0.012); p1 = pl.p(x, gz1, gw + 0.012)
        K.bar(TW, AT, 'paint', tuple(p0), tuple(p1), 0.018, 0.02, up=tuple(pl.N), rnd=rnd)
  # steps up from the street
  if main:
    ns = max(1, round(-ZST / 0.16)); rise = -ZST / ns; sw = w / 2 + e + 0.28
    with tinted((0.97, 0.96, 0.94)):
      for k in range(ns):
        ztop = -k * rise
        steps_block(pl, u - sw - 0.05 * k, u + sw + 0.05 * k, ZST, ztop, 0.36 * k, 0.36 * (k + 1))   # each step only as deep as its tread
    # boot scraper: an iron blade between two short posts beside the top step
    sx = u + sw + 0.05 * (ns - 1) + 0.18; zb = ZST
    with tinted((1, 1, 1)):
      for dx in (-0.14, 0.14):
        BOX(pl, sx + dx - 0.015, sx + dx + 0.015, zb + 0.03, zb + 0.24, 0.08, 0.11, 'iron', skip=(0,))
        K.lathe(TW, AT, 'iron', tuple(pl.p(sx + dx, zb + 0.24, 0.095)), [(0.0, 0.0), (0.022, 0.0), (0.0, 0.035)], n=6, cap_bot=False)
      BOX(pl, sx - 0.125, sx + 0.125, zb + 0.08, zb + 0.15, 0.09, 0.098, 'iron')
      BOX(pl, sx - 0.17, sx + 0.17, zb, zb + 0.03, 0.0, 0.2, 'dressed')
  else:
    with tinted((0.97, 0.96, 0.94)): steps_block(pl, u - w / 2 - 0.3, u + w / 2 + 0.3, ZST, 0.0, 0.0, 0.34)
  if main and S.get('hood'):   # door hood: a stone cornice on two scrolled brackets
    with tinted((1.0, 0.98, 0.95)):
      for sg in (-1, 1):
        x = u + sg * (w / 2 + e + 0.12); BOX(pl, x - 0.08, x + 0.08, hh - 0.25, hh + 0.12, 0.0, 0.3, 'dressed', skip=(4,))
      BOX(pl, u - w / 2 - e - 0.32, u + w / 2 + e + 0.32, hh + 0.12, hh + 0.3, -0.02, 0.42, 'dressed', skip=(4,))
      with tinted((0.8, 0.82, 0.85)):
        q = lambda a, b, c: tuple(pl.p(a, b, c)); a_, b_ = u - w / 2 - e - 0.32, u + w / 2 + e + 0.32
        HXb([q(a_, hh + 0.3, 0.42), q(b_, hh + 0.3, 0.42), q(b_, hh + 0.3, -0.02), q(a_, hh + 0.3, -0.02),
             q(a_, hh + 0.33, 0.44), q(b_, hh + 0.33, 0.44), q(b_, hh + 0.48, -0.02), q(a_, hh + 0.48, -0.02)], 'lead', skip=(0, 4))
  if not L0: return
  # leaf on its hinge node, inside the frame, opening inward
  leaf('door' if main else 'door_back', pl, u - w / 2 + 0.045, -T + 0.07, w - 0.05, h, tuple(c * 0.7 for c in S['door_col']) if main else S['frame'], glazed=False,
       enter=('use_enter' if main else 'use_enter_back', pl.p(u, 0.0, 0.25)))

def leaf(name, pl, hu, wl, lw, h, col, glazed=False, enter=None):
  """a four-panel (or half-glazed) door leaf on its own hinge node at (hu, wl) in the face frame pl, opening inward"""
  H0 = pl.p(hu, 0.0, wl)
  nd = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(nd); nd.location = tuple(H0)
  nd['tw'] = json.dumps({'use': 'door', 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 95, 'width': round(lw, 3), 'height': round(h - 0.012, 3),
                         'opens': 'inward', 'mass_kg': 45.0, 'material': 'painted pine, half glazed' if glazed else 'painted pine, four panels'})
  DL = K.MB(name + '_leaf', W_flat); DG = K.MB(name + '_glass', lambda p, n: (1, 1, 1))
  lp = K.Plane(H0, pl.U, (0, 0, 1))   # leaf frame: u from the hinge, v up, w out along the face normal
  th = 0.025
  with tinted(col):
    def LB(a, b, c, d, w0, w1, skip=()): K.hexa(DL, AT, K.frame8(lp, a, b, c, d, w0, w1), 'paint', rnd, skip=skip)
    st, rt, rb, rm = 0.12, 0.12, 0.2, 0.16
    zt = h - 0.012
    LB(0.0, st, 0.012, zt, -th, th); LB(lw - st, lw, 0.012, zt, -th, th)                      # stiles
    for (z0, z1) in ((zt - rt, zt), (0.012, 0.012 + rb), (1.0, 1.0 + rm)): LB(st, lw - st, z0, z1, -th, th, skip=(3, 5))   # rails
    LB(lw / 2 - 0.05, lw / 2 + 0.05, 0.012 + rb, 1.0, -th, th, skip=(0, 1))
    if not glazed: LB(lw / 2 - 0.05, lw / 2 + 0.05, 1.0 + rm, zt - rt, -th, th, skip=(0, 1))
    for (a, b) in ((st, lw / 2 - 0.05), (lw / 2 + 0.05, lw - st)):                             # sunk panels with a bolection edge
      for (z0, z1) in ((0.012 + rb, 1.0),) + (() if glazed else ((1.0 + rm, zt - rt),)):
        LB(a, b, z0, z1, -0.011, 0.011, skip=(0, 1, 3, 5))
        for (aa, bb, cc, dd) in ((a, b, z0, z0 + 0.02), (a, b, z1 - 0.02, z1), (a, a + 0.02, z0 + 0.02, z1 - 0.02), (b - 0.02, b, z0 + 0.02, z1 - 0.02)):
          LB(aa, bb, cc, dd, -th - 0.008, th + 0.008, skip=(0, 1, 3, 5))
    if glazed:   # one big pane in the upper half, two glazing bars
      DG.face([tuple(lp.p(st, 1.0 + rm, 0)), tuple(lp.p(lw - st, 1.0 + rm, 0)), tuple(lp.p(lw - st, zt - rt, 0)), tuple(lp.p(st, zt - rt, 0))], [AT.uv('winfar', 0.5, 0.5)] * 4)
      for k in (1, 2):
        x = st + (lw - 2 * st) * k / 3; LB(x - 0.012, x + 0.012, 1.0 + rm, zt - rt, -0.012, 0.012, skip=(0, 1))
  with tinted((1, 1, 1)):   # brass knob, letter plate
    KM = Vector((0, 0, 1)).rotation_difference(pl.N).to_matrix()
    K.lathe(DL, AT, 'pot', tuple(lp.p(lw - 0.075, 1.02, th)), [(0.012, 0.0), (0.012, 0.03), (0.028, 0.045), (0.028, 0.065), (0.0, 0.075)], n=8, cap_bot=False, cap_top=False, frame=KM)
    if not glazed: K.hexa(DL, AT, K.frame8(lp, lw / 2 - 0.16, lw / 2 + 0.16, 1.03, 1.11, th, th + 0.012), 'pot', rnd, skip=(4,))
  K.to_blender(DL, MAT, parent=nd, matrix=Matrix.Translation(H0))
  if DG.F: K.to_blender(DG, GMAT, parent=nd, matrix=Matrix.Translation(H0), colors=False)
  DOOR_NODES.append(nd)
  if enter:
    ue = bpy.data.objects.new(enter[0], None); bpy.context.scene.collection.objects.link(ue)
    ue.location = tuple(enter[1]); ue['tw'] = json.dumps({'use': 'enter', 'door': name, 'radius': 0.5, 'note': 'stand at the door; it opens inward into the ground-floor room'})

def steps_block(pl, u0, u1, z0, ztop, w0, w1):
  """a stone step from z0 to its tread at ztop, projecting w0..w1 from the face; worn hollow in the tread centre"""
  BOX(pl, u0, u1, z0, ztop - 0.002, w0, w1, 'dressed', skip=(0, 1))
  nx = 4; dc = DR(); cw, ch = K.CROP_M[dc]; sc = max((u1 - u0) / cw, (w1 - w0) / ch, 1.0)
  for i in range(nx):
    for j in range(2):
      def P(ii, jj):
        a = u0 + (u1 - u0) * ii / nx; b = w0 + (w1 - w0) * jj / 2
        dip = 0.012 * math.sin(math.pi * ii / nx) ** 2 * (math.sin(math.pi * jj / 2) if 0 < jj < 2 else 0.0)
        return pl.p(a, ztop - 0.002 - dip, b), ((a - u0) / cw / sc, (b - w0) / ch / sc)
      cs = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
      if pl.N.dot(Vector((0, 0, 1)).cross(pl.U)) < 0: cs = cs[::-1]
      TW.face([c[0] for c in cs][::-1] if (pl.U.cross(pl.N)).z < 0 else [c[0] for c in cs], [AT.uv(dc, c[1][0], c[1][1]) for c in cs][::-1] if (pl.U.cross(pl.N)).z < 0 else [AT.uv(dc, c[1][0], c[1][1]) for c in cs])

# ---------------------------------------------------------------- shop front (town_house_c)
def shop_front():
  sp = S['shop']; pl = FP('front'); col = sp['col']; a, b = sp['u0'], sp['u1']; H_ = SHOP_H
  du, dw = sp['door_u'], sp['door_w']; d0, d1 = du - dw / 2 - 0.12, du + dw / 2 + 0.12   # recessed lobby
  rec = 0.75; wv = -0.12    # lobby depth, glazing line behind the face
  with tinted(col):
    for x in (a, b):   # pilasters with plain capitals (consoles) carrying the fascia
      BOX(pl, x - 0.16 if x == a else x - 0.16, x + 0.16, ZST, H_ - 0.55, -0.02, 0.1, 'paint', skip=(0,))
      BOX(pl, x - 0.2, x + 0.2, H_ - 0.55, H_ - 0.4, -0.02, 0.16, 'paint')
    BOX(pl, a - 0.24, b + 0.24, H_ - 0.4, H_, -0.02, 0.18, 'paint')              # fascia (blank: no lettering)
    with tinted(tuple(c * 0.9 for c in col)): BOX(pl, a - 0.3, b + 0.3, H_, H_ + 0.08, -0.02, 0.28, 'paint')   # cornice
    with tinted((1, 1, 1)):
      q = lambda u_, v_, w_: tuple(pl.p(u_, v_, w_))
      HXb([q(a - 0.3, H_ + 0.08, 0.28), q(b + 0.3, H_ + 0.08, 0.28), q(b + 0.3, H_ + 0.08, -0.02), q(a - 0.3, H_ + 0.08, -0.02),
           q(a - 0.3, H_ + 0.1, 0.3), q(b + 0.3, H_ + 0.1, 0.3), q(b + 0.3, H_ + 0.2, -0.02), q(a - 0.3, H_ + 0.2, -0.02)], 'lead', skip=(0, 4))
    # display window: stall riser, sill, mullions, transom; glass in one plane
    xa, xb = a + 0.16, d0 - 0.03
    BOX(pl, xa, xb, ZST, 0.62, wv - 0.05, wv + 0.02, 'paint', skip=(0,))                        # stall riser
    for k in range(3):   # riser panels
      x0 = xa + 0.08 + (xb - xa - 0.16) * k / 3; x1 = xa + 0.08 + (xb - xa - 0.16) * (k + 1) / 3 - 0.08
      BOX(pl, x0, x1, 0.1, 0.52, wv + 0.02, wv + 0.035, 'paint', skip=(0, 1, 3, 5))
    BOX(pl, xa, xb, 0.62, 0.7, wv - 0.08, wv + 0.08, 'paint')                                    # sill
    BOX(pl, xa, xb, H_ - 0.46, H_ - 0.4, wv - 0.05, wv + 0.03, 'paint', skip=(3, 5))             # head
    BOX(pl, xa, xb, 2.08, 2.13, wv - 0.045, wv + 0.036, 'paint', skip=(3, 5))                    # transom (proud of the mullions)
    for k in range(1, 4):
      x = xa + (xb - xa) * k / 4; BOX(pl, x - 0.025, x + 0.025, 0.7, H_ - 0.46, wv - 0.04, wv + 0.03, 'paint', skip=(0, 1))
    GL.face([tuple(pl.p(xa, 0.7, wv)), tuple(pl.p(xb, 0.7, wv)), tuple(pl.p(xb, H_ - 0.46, wv)), tuple(pl.p(xa, H_ - 0.46, wv))], [AT.uv('winfar', 0.5, 0.5)] * 4)
    # right of the lobby: a narrow pane over a riser
    xc, xd = d1 + 0.03, b - 0.16
    if xd - xc > 0.1:
      BOX(pl, xc, xd, ZST, 0.62, wv - 0.05, wv + 0.02, 'paint', skip=(0,)); BOX(pl, xc, xd, 0.62, 0.7, wv - 0.08, wv + 0.08, 'paint')
      BOX(pl, xc, xd, H_ - 0.46, H_ - 0.4, wv - 0.05, wv + 0.03, 'paint', skip=(3, 5))
      GL.face([tuple(pl.p(xc, 0.7, wv)), tuple(pl.p(xd, 0.7, wv)), tuple(pl.p(xd, H_ - 0.46, wv)), tuple(pl.p(xc, H_ - 0.46, wv))], [AT.uv('winfar', 0.5, 0.5)] * 4)
    # lobby: panelled sides, a fanlight over the door
    for x, sg in ((d0, 1), (d1, -1)):
      BOX(pl, x - 0.03 if sg > 0 else x, x + 0.03 if sg < 0 else x + 0.0001 + 0.03, 0.0, H_ - 0.462, -rec, wv + 0.025, 'paint', skip=(0,))
    BOX(pl, d0, d1, H_ - 0.46, H_ - 0.4, -rec, wv + 0.03, 'paint', skip=(3, 5))
    # the shop door at the back of the lobby: frame, stop beads, a glazed transom light over it
    dh = 2.15; fa, fb = d0 + 0.03, d1 - 0.03
    BOX(pl, fa, fa + 0.06, 0.0, H_ - 0.462, -rec - 0.06, -rec + 0.06, 'paint', skip=(0, 1)); BOX(pl, fb - 0.06, fb, 0.0, H_ - 0.462, -rec - 0.06, -rec + 0.06, 'paint', skip=(0, 1))
    BOX(pl, fa + 0.06, fb - 0.06, dh, dh + 0.07, -rec - 0.06, -rec + 0.06, 'paint', skip=(3, 5))
    BOX(pl, fa + 0.06, fa + 0.1, 0.0, dh, -rec + 0.035, -rec + 0.055, 'paint', skip=(0, 1)); BOX(pl, fb - 0.1, fb - 0.06, 0.0, dh, -rec + 0.035, -rec + 0.055, 'paint', skip=(0, 1))
    GL.face([tuple(pl.p(fa + 0.06, dh + 0.07, -rec)), tuple(pl.p(fb - 0.06, dh + 0.07, -rec)), tuple(pl.p(fb - 0.06, H_ - 0.462, -rec)), tuple(pl.p(fa + 0.06, H_ - 0.462, -rec))], [AT.uv('winfar', 0.5, 0.5)] * 4)
  if L0:
    lwd = fb - fa - 0.12
    leaf('door', pl, fa + 0.06 + 0.045, -rec, lwd - 0.05, dh, col, glazed=True, enter=('use_enter', pl.p(du, 0.0, -0.2)))
  # lobby floor and soffit, the shop's inner frame at the door
  with tinted((0.95, 0.95, 0.95)):
    R(K.Plane(pl.p(0, 0.0, 0), pl.U, -pl.N), d0 + 0.03, d1 - 0.03, 0.0, T, 'ashlar', grid=(2.0, 2.0))   # the room's boards carry on behind
  # (the lobby head block's underside is the soffit)
  # steps: one low stone step across the shop front
  with tinted((0.97, 0.96, 0.94)): steps_block(pl, a - 0.2, b + 0.2, ZST, 0.0, 0.0, 0.32)
  # awning: canvas on two iron arms, valance at the front; both faces (seen from under it on the pavement)
  aw0 = H_ - 0.42; out = 1.55; drop = 0.55
  if True:
    with tinted(sp['awning']):
      p0a, p0b = pl.p(a - 0.1, aw0, 0.2), pl.p(b + 0.1, aw0, 0.2); p1a, p1b = pl.p(a - 0.1, aw0 - drop, out), pl.p(b + 0.1, aw0 - drop, out)
      n_ = 6
      for k in range(n_):
        f0, f1 = k / n_, (k + 1) / n_
        A0 = p0a.lerp(p0b, f0); A1 = p0a.lerp(p0b, f1); B0 = p1a.lerp(p1b, f0); B1 = p1a.lerp(p1b, f1)
        sag = Vector((0, 0, -0.04))
        uv = ((0, 0), (1, 0), (1, 1), (0, 1))
        quad(TW, [B0 + sag * 0, B1, A1, A0], 'canvas', uv)
        quad(TW, [A0 - pl.N * 0 + Vector((0, 0, -0.006)), A1 + Vector((0, 0, -0.006)), B1 + Vector((0, 0, -0.006)), B0 + Vector((0, 0, -0.006))], 'canvas', ((0, 1), (1, 1), (1, 0), (0, 0)))
        V0, V1 = B0 + Vector((0, 0, -0.22)), B1 + Vector((0, 0, -0.22))
        quad(TW, [V0, V1, B1, B0], 'canvas', ((0, 0), (1, 0), (1, 0.15), (0, 0.15)))
        quad(TW, [B0 + pl.N * -0.005, B1 + pl.N * -0.005, V1 + pl.N * -0.005, V0 + pl.N * -0.005], 'canvas', ((0, 0.15), (1, 0.15), (1, 0), (0, 0)))
    with tinted((1, 1, 1)):
      for x in (a - 0.05, b + 0.05):
        K.tube(TW, AT, 'iron', tuple(pl.p(x, aw0 - 1.05, 0.0)), tuple(pl.p(x, aw0 - drop - 0.01, out - 0.02)), 0.016, n=5)
        K.tube(TW, AT, 'iron', tuple(pl.p(x, aw0 + 0.02, 0.0)), tuple(pl.p(x, aw0 - drop - 0.01, out - 0.02)), 0.014, n=5)
      K.tube(TW, AT, 'iron', tuple(pl.p(a - 0.12, aw0 - drop - 0.01, out - 0.02)), tuple(pl.p(b + 0.12, aw0 - drop - 0.01, out - 0.02)), 0.02, n=6)
  # inside the shop: a counter and shelves on the back wall (seen through the glass)
  with tinted((0.8, 0.7, 0.6)):
    y_back = HD - T
    HXb(K.box8(-2.6, y_back - 2.4, 0.0, 0.6, y_back - 1.85, 0.95), 'oak', skip=(0,))
    for k in range(4):
      HXb(K.box8(-3.0, y_back - 0.32, 0.6 + k * 0.45, -0.75, y_back, 0.63 + k * 0.45), 'oak', skip=())
    for k in range(6):   # goods on the shelves (tins, jars, boxes): small blocks
      x = -2.9 + k * 0.33 + rnd.uniform(-0.03, 0.03); kk = rnd.randrange(4); z = 0.63 + kk * 0.45
      with tinted(rnd.choice([(0.9, 0.3, 0.2), (0.3, 0.45, 0.6), (0.9, 0.8, 0.5), (0.4, 0.6, 0.35)])):
        HXb(K.box8(x, y_back - 0.26, z, x + 0.2, y_back - 0.08, z + rnd.uniform(0.15, 0.3)), 'paint', skip=(0,))

# ---------------------------------------------------------------- walls, plinth, quoins, ground room
def walls():
  zp = S['plinth']
  for face in FACES:
    pl = FP(face); holes = holes_for(face); ls = local_streaks(face); h_ = OTHER[face]
    for (z0b, z1b, cell, tint) in S['bands']:
      za = ZST if z0b is None else z0b; zb = ZE if z1b is None else z1b
      with tinted(tint):
        R(pl, -h_, h_, za, zb, cell, holes=holes, off=(0.37 * list(FACES).index(face), -za), local_u=ls, vb=[zp, ZE - 1.2, ZE - 0.6] + list(S.get('string') or []))
    if GABLE_FRONT and face in ('front', 'back') or (RF['kind'] == 'gable' and face in ('left', 'right')):
      cell, tint = band_at(ZE + 0.1)
      with tinted(tint):   # the gable triangle up to the roof's underside, cut round any attic window
        gable(pl, h_, cell, [hh for hh in holes if hh[3] > ZE + 0.01])
  # plinth: ashlar band proud of the wall with a weathered top, stopped at doors / shop front
  with tinted((0.95, 0.94, 0.92)):
    for face in FACES:
      N = FACES[face]; h_ = OTHER[face]; P = 0.06
      pl = FP(face, P); stops = [(hh[0], hh[1]) for hh in holes_for(face) if hh[2] < zp]
      R(pl, -h_ - P, h_ + P, ZST, zp - 0.06, 'ashlar', holes=[(a - 0.0, b + 0.0, ZST - 1, zp) for a, b in stops], off=(0.0, -ZST), grid=(1.5, 1.0) if L0 else (4.0, 2.0))
      U = Vector((0, 0, 1)).cross(N); V = (Vector((0, 0, 0.06)) - N * P).normalized(); L = math.hypot(P, 0.06)
      spl = K.Plane(N * (HALF[face] + P) + Vector((0, 0, zp - 0.06)), U, V)
      cuts = sorted([-h_ - P] + [x for ab in stops for x in ab] + [h_ + P])
      for k in range(0, len(cuts) - 1, 2):
        a_, b_ = cuts[k], cuts[k + 1]
        Pl(spl, [(a_, 0), (b_, 0), (min(b_, h_), L) if b_ >= h_ else (b_, L), (max(a_, -h_), L) if a_ <= -h_ else (a_, L)], 'ashlar', grid=(1.5, 1.0) if L0 else (4.0, 2.0))
      for a_, b_ in stops:   # plinth ends at the door
        for x, sg in ((a_, 1), (b_, -1)):
          pts = [pl.p(x, ZST, -P), pl.p(x, ZST, 0), pl.p(x, zp - 0.06, 0), pl.p(x, zp - 0.06 + 0.0, -P)]
          if sg < 0: pts = pts[::-1]
          quad(TW, pts, 'ashlar', ((0, 0), (0.05, 0), (0.05, 0.3), (0, 0.3)))
  # string courses
  for zc in S.get('string') or []:
    with tinted((0.95, 0.94, 0.92)):
      for face in FACES:
        N = FACES[face]; h_ = OTHER[face]; P = 0.07; pl = FP(face, P); U = Vector((0, 0, 1)).cross(N)
        R(pl, -h_ - P, h_ + P, zc - 0.2, zc - 0.04, 'ashlar', off=(0.0, 0.1), grid=(2.0, 1.0) if L0 else (6.0, 2.0))
        V = (Vector((0, 0, 0.04)) - N * P).normalized(); L = math.hypot(P, 0.04)
        Pl(K.Plane(N * (HALF[face] + P) + Vector((0, 0, zc - 0.04)), U, V), [(-h_ - P, 0), (h_ + P, 0), (h_, L), (-h_, L)], 'ashlar', grid=(2.0, 1.0) if L0 else (6.0, 2.0))
        Pl(K.Plane(N * HALF[face] + Vector((0, 0, zc - 0.2)), U, N), [(-h_, 0), (h_, 0), (h_ + P, P), (-h_ - P, P)], 'ashlar', grid=(2.0, 1.0) if L0 else (6.0, 2.0))
  # quoins: long-and-short dressed blocks at every corner, proud of the wall
  if S.get('quoins') == 'dressed':
    with tinted((0.97, 0.96, 0.93)):
      QC = 0.3; z = zp; k = 0; P = 0.025
      tops = [ZE - 0.02]
      while z + QC <= ZE + 1e-6:
        for ci, (sx, sy) in enumerate(((1, -1), (1, 1), (-1, 1), (-1, -1))):
          lx, ly = (0.48, 0.26) if (k + ci) % 2 == 0 else (0.26, 0.48)
          if not L0: lx = ly = 0.36
          x0, x1 = sorted((sx * (HX - lx), sx * (HX + P))); y0, y1 = sorted((sy * (HD - ly), sy * (HD + P)))
          skip = [1] if z + 2 * QC <= ZE + 1e-6 else []
          if k: skip.append(0)
          # inner faces (into the wall): x-face on the inner side and y-face on the inner side
          skip += [4 if sy < 0 else 2, 5 if sx > 0 else 3]
          HXb(K.box8(x0, y0, z, x1, y1, z + QC - 0.006), skip=tuple(skip))
        z += QC; k += 1
        if not L0 and k > 100: break

def gable(pl, h_, cell, holes):
  tri = [(-h_, ZE), (h_, ZE), (0.0, ZE + h_ * PITCH)]; off = (0.37, 0.0)
  if not holes: Pl(pl, tri, cell, off=off); return
  ua, ub, va, vb = holes[0]
  parts = [K._clip(tri, 1, va, True), K._clip(tri, 1, vb, False)]
  band = K._clip(K._clip(tri, 1, va, False), 1, vb, True)
  parts += [K._clip(band, 0, ua, True), K._clip(band, 0, ub, False)]
  for pc in parts:
    pc = K._dedup_pts(pc)
    if len(pc) >= 3 and K._area(pc) > 1e-6: Pl(pl, pc, cell, off=off)

def ground_room():
  """the ground-floor room behind the front door: walls papered, boards, a ceiling; it is what the glass shows"""
  z1 = FL[0] - 0.22; ix, iy = HX - T, HD - T
  wt = (0.72, 0.6, 0.48) if not S.get('shop') else (0.85, 0.82, 0.72)
  with tinted(wt):
    for face in FACES:
      N = FACES[face]; U_in = Vector((0, 0, 1)).cross(-N)   # inner face, normal toward the room
      pl = K.Plane(N * (HALF[face] - T), U_in, (0, 0, 1)); h_ = OTHER[face] - T
      holes = []
      for (a, b, c, d) in holes_for(face):
        if c < z1: holes.append((-b, -a, max(0.0, c), min(z1, d)))
      R(pl, -h_, h_, 0.0, z1, 'room', holes=holes, grid=(2.0, 2.0))
  with tinted((1.0, 1.0, 1.0)):
    R(K.Plane((0, 0, 0), (1, 0, 0), (0, 1, 0)), -ix, ix, -iy, iy, 'floor', grid=(2.0, 2.0))
  with tinted((0.95, 0.92, 0.85)):
    R(K.Plane((0, 0, z1), (1, 0, 0), (0, -1, 0)), -ix, ix, -iy, iy, 'room', grid=(3.0, 3.0))
  # a dado rail and skirting on the back wall, a fireplace on the left wall (so the room reads lived-in through the glass)
  with tinted((0.6, 0.45, 0.32)):
    cuts = sorted((-(hh[1]), -(hh[0])) for hh in holes_for('back') if hh[2] < 0.2)   # back face u runs along -x
    xs = [-ix] + [x for c in cuts for x in c] + [ix]
    for k in range(0, len(xs) - 1, 2):
      if xs[k + 1] - xs[k] > 0.05: HXb(K.box8(xs[k], iy - 0.02, 0.0, xs[k + 1], iy, 0.18), 'oak', skip=(0, 4))
  if not S.get('shop'):
    with tinted((0.9, 0.86, 0.8)):
      fx = -ix; HXb(K.box8(fx, -0.75, 0.0, fx + 0.32, 0.75, 1.15), 'dressed', skip=(0, 5))
    with tinted((0.15, 0.13, 0.12)): HXb(K.box8(fx + 0.318, -0.38, 0.0, fx + 0.322, 0.38, 0.75), 'iron', skip=(0, 1, 2, 4, 5))
    with tinted((0.6, 0.45, 0.32)):
      HXb(K.box8(-0.7, 0.2, 0.0, 0.5, 1.0, 0.74), 'oak', skip=(0,))   # a table

# ---------------------------------------------------------------- roof
def RX(v):
  v = Vector(v)
  return Vector((-v.y, v.x, v.z)) if GABLE_FRONT else v
def zroof(x, y):
  """top surface height of the main roof at world (x, y) (inside the overhangs)"""
  if GABLE_FRONT: lx, ly = y, -x
  else: lx, ly = x, y
  if RF['kind'] == 'hip': return ZE + TH + PITCH * min(RHD - abs(ly), RHX - abs(lx))
  return ZE + TH + PITCH * (RHD - abs(ly))
DORM = []
def roof():
  ov = RF['ov']; vo = RF.get('vo', ov); t = PITCH; c, s = math.cos(math.atan(t)), math.sin(math.atan(t))
  ze = ZE + TH - ov * t; zs = ze - 0.22; cover = RF['cover']; hip = RF['kind'] == 'hip'
  hx, hd = RHX, RHD; L = (hd + ov) / c
  gr = (1.5, 1.2) if L0 else (6.0, 6.0)
  with tinted(RF['tint']):
    if not hip:
      for sg in (-1, 1):   # front (sg -1) and back slopes
        O = RX((0, sg * (hd + ov), ze)); U = RX((-sg, 0, 0)); V = RX((0, -sg * c, s))
        pl = K.Plane(O, U, V); holes = []
        if sg < 0:
          for d in DORM: holes.append((d['u'] - d['w'] / 2, d['u'] + d['w'] / 2, d['v0'], d['v1']))
        R(pl, -hx - vo, hx + vo, 0.0, L, cover, holes=holes, grid=gr, off=(0.3 * sg, 0.0))
    else:
      ex, ey = hx + ov, hd + ov; rx = hx - hd
      for sg in (-1, 1):
        O = Vector((0, sg * ey, ze)); U = Vector((-sg, 0, 0)); V = Vector((0, -sg * c, s)); pl = K.Plane(O, U, V)
        Pl(pl, [(-ex, 0), (ex, 0), (rx, L), (-rx, L)], cover, grid=gr)
        O = Vector((sg * ex, 0, ze)); U = Vector((0, sg, 0)); V = Vector((-sg * c, 0, s)); pl = K.Plane(O, U, V)
        Pl(pl, [(-ey, 0), (ey, 0), (0, L)], cover, grid=gr)
  # eaves: fascia board, soffit; gutters below
  with tinted(S['frame'] if RF.get('verge') == 'barge' else (0.409, 0.371, 0.334)):
    sides = (-1, 1)
    for sg in sides:
      ex = hx + vo if not hip else hx + ov
      fp = K.Plane(RX((0, sg * (hd + ov), 0)), RX((-sg, 0, 0)), (0, 0, 1))
      R(fp, -ex, ex, zs, ze, 'paint', grid=(3.0, 1.0))
      sp = K.Plane(RX((0, sg * (hd + ov), zs)), RX((sg, 0, 0)), RX((0, -sg, 0)))   # faces down
      R(sp, -ex, ex, 0.0, ov, 'paint', grid=(3.0, 1.0))
      if hip:
        fp = K.Plane(RX((sg * (hx + ov), 0, 0)), RX((0, sg, 0)), (0, 0, 1)); R(fp, -(hd + ov), hd + ov, zs, ze, 'paint', grid=(3.0, 1.0))
        sp = K.Plane(RX((sg * (hx + ov), 0, zs)), RX((0, -sg, 0)), RX((-sg, 0, 0)))
        R(sp, -hd, hd, 0.0, ov, 'paint', grid=(3.0, 1.0))
  if not hip:   # verges: bargeboards (overhanging) or a stone-edged flush verge, the underside closed to the wall
    vcell = 'paint' if RF.get('verge') == 'barge' else 'ashlar'
    with tinted(S['frame'] if vcell == 'paint' else (0.9, 0.9, 0.9)):
      for sx in (-1, 1):
        x = sx * (hx + vo); bd = 0.26 if vcell == 'paint' else 0.2
        for sg in (-1, 1):
          pts = [(sg * (hd + ov), zs), (sg * (hd + ov), ze), (0.0, ZR), (0.0, ZR - bd), (sg * hd, ZE + TH - bd)]
          if L0 or True: pts = [(sg * (hd + ov), zs), (sg * (hd + ov), ze), (0.0, ZR), (0.0, ZR - bd), (sg * hd, ZE + TH - bd), (sg * hd, zs)]
          P3 = [RX((x, y, z)) for (y, z) in pts]
          if (sx * sg) > 0: P3 = P3[::-1]
          nrm = RX((sx, 0, 0))
          # split the hexagon into two convex quads (eaves end + rake)
          A_q = [P3[0], P3[1], P3[4], P3[5]] if True else None
          for poly_ in ((P3[0], P3[1], P3[4], P3[5]), (P3[1], P3[2], P3[3], P3[4])):
            n_ = (poly_[1] - poly_[0]).cross(poly_[2] - poly_[0])
            pp = list(poly_) if n_.dot(nrm) > 0 else list(poly_)[::-1]
            quad(TW, pp, vcell, ((0, 0), (0.3, 0), (0.3, 0.12), (0, 0.12)))
          # underside of the verge overhang (sloped) from the wall out to the board
          if vo > 0.01:
            a = RX((sx * hx, sg * hd, ZE + TH - bd)); b_ = RX((sx * (hx + vo), sg * hd, ZE + TH - bd)); cpt = RX((sx * (hx + vo), 0.0, ZR - bd)); d = RX((sx * hx, 0.0, ZR - bd))
            pp = [a, b_, cpt, d]; n_ = (pp[1] - pp[0]).cross(pp[2] - pp[0])
            if n_.z > 0: pp = pp[::-1]
            quad(TW, pp, vcell, ((0, 0), (0.2, 0), (0.2, 1), (0, 1)))
            # the little end wall between the eaves soffit and the verge underside
            pp = [RX((sx * hx, sg * hd, zs)), RX((sx * (hx + vo), sg * hd, zs)), RX((sx * (hx + vo), sg * hd, ZE + TH - bd)), RX((sx * hx, sg * hd, ZE + TH - bd))]
            n_ = (pp[1] - pp[0]).cross(pp[2] - pp[0])
            if n_.dot(RX((0, -sg, 0))) < 0: pp = pp[::-1]
            quad(TW, pp, vcell, ((0, 0), (0.2, 0), (0.2, 0.2), (0, 0.2)))
  # ridge and hips
  rcell = 'lead' if RF['cover'] == 'slate' else 'pot'
  with tinted((1, 1, 1) if rcell == 'lead' else (0.75, 0.6, 0.55)):
    if not hip:
      a, b = RX((-hx - vo - 0.02, 0, ZR - 0.02)), RX((hx + vo + 0.02, 0, ZR - 0.02))
      ridge_roll(a, b, 0.085 if rcell == 'pot' else 0.05)
    else:
      rx = hx - hd; ridge_roll(Vector((-rx, 0, ZR - 0.02)), Vector((rx, 0, ZR - 0.02)), 0.085 if rcell == 'pot' else 0.05)
      for sx in (-1, 1):
        for sy in (-1, 1):
          p0 = Vector((sx * (hx + ov), sy * (hd + ov), ze)); p1 = Vector((sx * rx, 0, ZR))
          ridge_roll(p0 + (p1 - p0).normalized() * 0.05, p1, 0.07 if rcell == 'pot' else 0.045)
  gutters(ze, zs)

def ridge_roll(a, b, r):
  n = 6 if L0 else 4; segs = max(1, int((b - a).length / (0.6 if rcell_is_tile() and L0 else 50)))
  for k in range(segs):
    p0 = a.lerp(b, k / segs); p1 = a.lerp(b, (k + 1) / segs)
    K.tube(TW, AT, 'lead' if not rcell_is_tile() else 'pot', tuple(p0), tuple(p1), r, n=n, caps=(k in (0, segs - 1)))
def rcell_is_tile(): return RF['cover'] == 'tiles'

def gutters(ze, zs):
  if not L0: return
  ov = RF['ov']; hip = RF['kind'] == 'hip'
  ex = (RHX + RF.get('vo', ov)) if not hip else RHX + ov
  with tinted((1, 1, 1)):
    for sg in (-1, 1):
      y = sg * (RHD + ov + 0.055); z = ze - 0.1
      K.tube(TW, AT, 'iron', tuple(RX((-ex + 0.02, y, z))), tuple(RX((ex - 0.02, y, z))), 0.065, n=6)
      if sg < 0 or hip or True:
        # downpipe at one end of each run (front: the end away from the door)
        xe = S.get('pipe_x', RHX - 0.3) * (1 if (sg < 0) else -1)   # on the wall, not out at the eaves corner (hip overhangs are wide)
        wall_y = sg * RHD; yy = wall_y + sg * 0.055
        top = RX((xe, y, z - 0.06)); mid = RX((xe, yy, z - 0.5)); bot = RX((xe, yy, ZST + 0.2)); shoe = RX((xe, yy + sg * 0.14, ZST + 0.035))
        K.tube(TW, AT, 'iron', tuple(top), tuple(mid), 0.042, n=6)
        K.tube(TW, AT, 'iron', tuple(mid), tuple(bot), 0.042, n=6)
        K.tube(TW, AT, 'iron', tuple(bot), tuple(shoe), 0.042, n=6)
        zb = ZST + 0.6
        while zb < z - 0.6:   # pipe ears nailed to the wall
          c0 = RX((xe - 0.07, wall_y, zb)); c1 = RX((xe + 0.07, wall_y + sg * 0.1, zb + 0.06))
          HXb(K.box8(min(c0.x, c1.x), min(c0.y, c1.y), zb, max(c0.x, c1.x), max(c0.y, c1.y), zb + 0.05), 'iron')
          zb += 1.8

def chimneys():
  for ch in S.get('chimneys', []):
    x, y, w, d = ch['x'], ch['y'], ch['w'], ch['d']
    corners = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    zlo = min(zroof(a, b) for a, b in corners); zhi = max(zroof(a, b) for a, b in corners)
    ztop = max(zhi, ZR) + ch['up']; cell = ch['cell']
    tint = (0.9, 0.88, 0.85) if cell == 'brick' else band_at(ZE)[1]
    with tinted(tint):
      HXb(K.box8(x - w / 2, y - d / 2, zlo - 0.3, x + w / 2, y + d / 2, ztop - 0.3), cell, skip=(0, 1))
    with tinted(tuple(c * 0.75 for c in tint)):   # corbelled cap: two oversailing courses, sooty
      HXb(K.box8(x - w / 2 - 0.05, y - d / 2 - 0.05, ztop - 0.3, x + w / 2 + 0.05, y + d / 2 + 0.05, ztop - 0.16), cell if cell != 'render' else 'ashlar', skip=())
      HXb(K.box8(x - w / 2 - 0.09, y - d / 2 - 0.09, ztop - 0.16, x + w / 2 + 0.09, y + d / 2 + 0.09, ztop - 0.06), cell if cell != 'render' else 'ashlar', skip=())
      HXb(K.box8(x - w / 2 - 0.02, y - d / 2 - 0.02, ztop - 0.06, x + w / 2 + 0.02, y + d / 2 + 0.02, ztop), 'lead', skip=(0,))
    with tinted((1, 1, 1)):   # lead flashing collar where the stack comes through the roof
      HXb(K.box8(x - w / 2 - 0.012, y - d / 2 - 0.012, zlo - 0.25, x + w / 2 + 0.012, y + d / 2 + 0.012, zhi + 0.1), 'lead', skip=(0, 1))
    n = ch['pots']; along_x = w >= d
    for k in range(n):
      f = (k + 0.5) / n
      px = x - w / 2 + w * f if along_x else x; py = y if along_x else y - d / 2 + d * f
      hgt = rnd.choice([0.45, 0.55, 0.62]); r0 = 0.12
      with tinted((1, 1, 1)):
        prof = [(r0, 0.0), (r0 * 0.92, hgt * 0.75), (r0 * 0.82, hgt * 0.86), (r0 * 0.98, hgt * 0.9), (r0 * 0.98, hgt), (r0 * 0.7, hgt)]
        K.lathe(TW, AT, 'pot', (px, py, ztop), prof, n=8 if L0 else 5, cap_bot=False, cap_top=False)
        K.lathe(TW, AT, 'soot', (px, py, ztop + hgt), [(r0 * 0.7, 0.0), (0.0, -0.05)], n=8 if L0 else 5, cap_bot=False, cap_top=False) if L0 else None
      with tinted(tuple(c * 0.8 for c in tint)):   # mortar flaunching round the pot
        K.lathe(TW, AT, 'ashlar', (px, py, ztop), [(r0 + 0.08, 0.0), (r0 + 0.01, 0.07)], n=8 if L0 else 5, cap_bot=False, cap_top=False)

def dormers():
  """gabled dormers on the front slope: front wall with a sash, cheeks, a small gable roof; a room box behind"""
  ov = RF['ov']; t = PITCH; c, s = math.cos(math.atan(t)), math.sin(math.atan(t)); ze = ZE + TH - ov * t
  for dm in S.get('dormers', []):
    u, w = dm['u'], dm['w']; yf = -HD + 0.55; zb = zroof(u, yf); hgt = dm['h'] + 0.35; zw = zb + hgt
    ye = yf + (zw - zb) / t; zr = zw + (w / 2 + 0.1) * math.tan(math.radians(45)); yr = yf + (zr - zb) / t
    v0 = (yf + HD + ov) / c; v1 = (ye + HD + ov) / c
    DORM.append(dict(u=u, w=w, v0=v0, v1=v1))
    pl = K.Plane((0, yf, 0), (1, 0, 0), (0, 0, 1)); pl.N = Vector((0, -1, 0))
    pl = K.Plane((0, yf, 0), (1, 0, 0), (0, 0, 1))
    cover = RF['cover']
    with tinted(S['frame']):   # front: painted boarding round the window
      R(pl, u - w / 2, u + w / 2, zb - 0.05, zw, 'paint', holes=[(u - dm['w'] / 2 + 0.14, u + dm['w'] / 2 - 0.14, zb + 0.2, zb + 0.2 + dm['h'] - 0.05)], grid=(2.0, 2.0))
      ws, wh = dm['w'] - 0.28, dm['h'] - 0.05
      reveal(pl, u - ws / 2, u + ws / 2, zb + 0.2, zb + 0.2 + wh, 0.0, -0.12, 'paint', S['frame'], sides=(1, 1, 1, 1))
      # front gable triangle over the eaves line
      Pl(pl, [(u - w / 2, zw), (u + w / 2, zw), (u, zr - 0.12)], 'paint', grid=(2.0, 2.0))
    with tinted((1.0, 0.98, 0.95)): BOX(pl, u - w / 2 - 0.04, u + w / 2 + 0.04, zb - 0.06, zb + 0.05, -0.08, 0.06, 'lead')
    sash_window(pl, u, zb + 0.2, ws, wh, 0.05, '2/2' if S['bars'] != '6/6' else '6/6', S['frame'])
    # cheeks: lead (slate roofs) or tile-hung (clay roofs)
    with tinted((1, 1, 1) if cover == 'slate' else RF['tint']):
      for sg in (-1, 1):
        x = u + sg * w / 2; pts = [Vector((x, yf, zb - 0.05)), Vector((x, ye + 0.05, zw)), Vector((x, yf, zw))]
        if sg < 0: pts = pts[::-1]
        n_ = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n_.x * sg < 0: pts = pts[::-1]
        cp = K.Plane((x, 0, 0), (0, -sg, 0) if sg > 0 else (0, 1, 0), (0, 0, 1))
        Pl(cp, [(cp.U.dot(Vector(p) - cp.O), Vector(p).z) for p in (pts if (cp.N.x * sg) > 0 else pts)], 'lead' if cover == 'slate' else cover, grid=(2.0, 2.0))
    # dormer roof: two planes from the front eaves back into the main roof (valleys), fascia
    with tinted(RF['tint']):
      for sg in (-1, 1):
        xe = u + sg * (w / 2 + 0.1)
        P = [Vector((xe, yf - 0.12, zw - 0.0)), Vector((u, yf - 0.12, zr)), Vector((u, yr, zr)), Vector((xe, ye + 0.1 * t / t, zw))]
        n_ = (P[1] - P[0]).cross(P[2] - P[0])
        if n_.z < 0: P = P[::-1]
        quad(TW, P, cover, ((0, 0), (0.4, 0), (0.4, 0.5), (0, 0.5)) if True else None, scale=(1.0, 1.0))
        # underside
        Q = [p + Vector((0, 0, -0.05)) for p in P[::-1]]
        quad(TW, Q, 'paint', ((0, 0), (0.3, 0), (0.3, 0.3), (0, 0.3)))
    with tinted(S['frame']):
      for sg in (-1, 1):   # bargeboards on the dormer gable
        a = Vector((u + sg * (w / 2 + 0.1), yf - 0.12, zw)); b = Vector((u, yf - 0.12, zr))
        K.bar(TW, AT, 'paint', tuple(a + Vector((0, -0.003 * (sg > 0), -0.06))), tuple(b + Vector((0, -0.003 * (sg > 0), -0.06))), 0.04, 0.14, up=(0, 0, 1), rnd=rnd)
    rr = 'lead' if cover == 'slate' else 'pot'
    with tinted((1, 1, 1) if rr == 'lead' else (0.75, 0.6, 0.55)):
      K.tube(TW, AT, rr, (u, yf - 0.14, zr + 0.01), (u, yr, zr + 0.01), 0.05, n=6 if L0 else 4)
    # room behind the dormer window (a closed box inside the roof)
    with tinted((0.72, 0.6, 0.48)):
      bx0, bx1 = u - w / 2 + 0.06, u + w / 2 - 0.06; by0, by1 = yf - 0.0, min(ye - 0.06, yf + 1.4); bz0, bz1 = zb - 0.04, zw - 0.04
      for (pp, cell) in (([(bx0, by1, bz0), (bx1, by1, bz0), (bx1, by1, bz1), (bx0, by1, bz1)], 'room'),
                         ([(bx0, by0, bz0), (bx0, by1, bz0), (bx0, by1, bz1), (bx0, by0, bz1)], 'room'),
                         ([(bx1, by1, bz0), (bx1, by0, bz0), (bx1, by0, bz1), (bx1, by1, bz1)], 'room'),
                         ([(bx0, by0, bz1), (bx0, by1, bz1), (bx1, by1, bz1), (bx1, by0, bz1)], 'room'),
                         ([(bx0, by0, bz0), (bx1, by0, bz0), (bx1, by1, bz0), (bx0, by1, bz0)], 'floor')):
        quad(TW, [Vector(p) for p in pp], cell, ((0, 0), (0.6, 0), (0.6, 0.6), (0, 0.6)))
      # front-inner face round the window (faces the room)
      R(K.Plane((0, yf + 0.001 + 0.12, 0), (-1, 0, 0), (0, 0, 1)), -bx1, -bx0, bz0, bz1, 'room', holes=[(-(u + ws / 2), -(u - ws / 2), zb + 0.2, zb + 0.2 + wh)], grid=(2.0, 2.0))

# ---------------------------------------------------------------- LOD1 (beyond 40 m)
def lod1():
  for face in FACES:
    pl = FP(face); h_ = OTHER[face]
    for (z0b, z1b, cell, tint) in S['bands']:
      za = ZST if z0b is None else z0b; zb = ZE if z1b is None else z1b
      with tinted(tint): R(pl, -h_, h_, za, zb, cell, off=(0.37 * list(FACES).index(face), -za), vb=[ZE - 1.2])
    if GABLE_FRONT and face in ('front', 'back') or (RF['kind'] == 'gable' and face in ('left', 'right')):
      cell, tint = band_at(ZE + 0.1)
      with tinted(tint): Pl(pl, [(-h_, ZE), (h_, ZE), (0.0, ZE + h_ * PITCH)], cell)
    for o in OPEN:
      if o['face'] != face: continue
      if o['kind'] == 'win':
        with tinted(S['frame']): quad(TW, [pl.p(o['u'] - o['w'] / 2, o['zs'], 0.012), pl.p(o['u'] + o['w'] / 2, o['zs'], 0.012), pl.p(o['u'] + o['w'] / 2, o['zs'] + o['h'], 0.012), pl.p(o['u'] - o['w'] / 2, o['zs'] + o['h'], 0.012)], 'winfar')
        with tinted((1, 1, 1)): BOX(pl, o['u'] - o['w'] / 2 - 0.1, o['u'] + o['w'] / 2 + 0.1, o['zs'] - 0.1, o['zs'], 0.0, 0.07, 'dressed', skip=(0, 4))
        if S.get('shutters') and o['storey'] > 0:
          with tinted(S['shutters']):
            for sg in (-1, 1):
              a_, b_ = sorted((o['u'] + sg * (o['w'] / 2 + 0.03), o['u'] + sg * (o['w'] + 0.03))); BOX(pl, a_, b_, o['zs'], o['zs'] + o['h'], 0.0, 0.035, 'paint', skip=(0, 4))
      else:
        with tinted(S['door_col'] if o['kind'] == 'door' else S['frame']):
          quad(TW, [pl.p(o['u'] - o['w'] / 2, 0.0, 0.012), pl.p(o['u'] + o['w'] / 2, 0.0, 0.012), pl.p(o['u'] + o['w'] / 2, o['hh'], 0.012), pl.p(o['u'] - o['w'] / 2, o['hh'], 0.012)], 'doorfar')
        ns = max(1, round(-ZST / 0.16)); sw = o['w'] / 2 + 0.35
        with tinted((0.97, 0.96, 0.94)):
          for k in range(ns if o['kind'] == 'door' else 1): steps_block(pl, o['u'] - sw - 0.05 * k, o['u'] + sw + 0.05 * k, ZST, -k * (-ZST / ns), 0.36 * k, 0.36 * (k + 1) if o['kind'] == 'door' else 0.34)
    if face == 'front' and S.get('shop'):
      sp = S['shop']
      with tinted(sp['col']): quad(TW, [pl.p(sp['u0'], ZST, 0.014), pl.p(sp['u1'], ZST, 0.014), pl.p(sp['u1'], SHOP_H, 0.014), pl.p(sp['u0'], SHOP_H, 0.014)], 'shopfar')
      with tinted(sp['awning']):
        a, b = sp['u0'] - 0.1, sp['u1'] + 0.1; aw0 = SHOP_H - 0.42
        quad(TW, [pl.p(a, aw0 - 0.55, 1.55), pl.p(b, aw0 - 0.55, 1.55), pl.p(b, aw0 + 0.05, 0.15), pl.p(a, aw0 + 0.05, 0.15)], 'canvas')
        quad(TW, [pl.p(a, aw0 - 0.56, 1.55), pl.p(a, aw0 + 0.04, 0.15), pl.p(b, aw0 + 0.04, 0.15), pl.p(b, aw0 - 0.56, 1.55)], 'canvas', ((0, 0), (0, 1), (1, 1), (1, 0)))
        quad(TW, [pl.p(a, aw0 - 0.77, 1.55), pl.p(b, aw0 - 0.77, 1.55), pl.p(b, aw0 - 0.55, 1.55), pl.p(a, aw0 - 0.55, 1.55)], 'canvas', ((0, 0), (1, 0), (1, 0.15), (0, 0.15)))
      with tinted(sp['col']): BOX(pl, sp['u0'] - 0.24, sp['u1'] + 0.24, SHOP_H - 0.4, SHOP_H + 0.08, 0.0, 0.2, 'paint', skip=(4,))
  with tinted((0.95, 0.94, 0.92)):   # plinth band
    for face in FACES:
      N = FACES[face]; h_ = OTHER[face]; pl = FP(face, 0.06)
      stops = [(hh[0], hh[1]) for hh in holes_for(face) if hh[2] < S['plinth']]
      R(pl, -h_ - 0.06, h_ + 0.06, ZST, S['plinth'], 'ashlar', holes=[(a, b, ZST - 1, 9) for a, b in stops], grid=(1.0, 2.0))
      R(K.Plane(N * (HALF[face] + 0.03) + Vector((0, 0, S['plinth'])), Vector((0, 0, 1)).cross(N), -N), -h_ - 0.06, h_ + 0.06, -0.03, 0.03, 'ashlar', grid=(6.0, 2.0), holes=[(a, b, -1, 1) for a, b in stops])
    if S.get('quoins') == 'dressed':
      for (sx, sy) in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
        x0, x1 = sorted((sx * (HX - 0.36), sx * (HX + 0.02))); y0, y1 = sorted((sy * (HD - 0.36), sy * (HD + 0.02)))
        sk = [0, 1, 4 if sy < 0 else 2, 5 if sx > 0 else 3]
        HXb(K.box8(x0, y0, S['plinth'], x1, y1, ZE - 0.02), 'ashlar', skip=tuple(sk))

# ---------------------------------------------------------------- material
def make_mat(size):
  m = bpy.data.materials.new('house_atlas'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  def img(k, non_color):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(ATL, 'house_atlas_%d_%s.png' % (size, k)))
    if non_color: t.image.colorspace_settings.name = 'Non-Color'
    return t
  d = img('d', False)
  ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(d.outputs['Color'], mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
  mr = img('mr', True); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(mr.outputs['Color'], sp.inputs['Color'])
  nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
  n = img('n', True); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(n.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
  return m
def make_glass():
  m = bpy.data.materials.new('window_glass'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].default_value = (0.05, 0.06, 0.065, 1.0); bs.inputs['Roughness'].default_value = 0.05; bs.inputs['Metallic'].default_value = 0.0
  bs.inputs['Alpha'].default_value = 0.14
  try: m.surface_render_method = 'BLENDED'
  except Exception: m.blend_method = 'BLEND'
  return m

# ---------------------------------------------------------------- build
bpy.ops.wm.read_factory_settings(use_empty=True)
MAT = make_mat(int(os.environ.get('HOUSE_TEX', '2048')) if L0 else 1024); GMAT = make_glass()
root = bpy.data.objects.new(ID if L0 else ID + '_lod1', None); bpy.context.scene.collection.objects.link(root)
collect()
BUDGET = {}
def step(fn):
  t0 = TW.tris(); fn(); BUDGET[fn.__name__] = TW.tris() - t0
if L0:
  step(dormers) if S.get('dormers') else None
  step(walls)
  def openings():
    for o in OPEN:
      if o['kind'] == 'win': window(o)
      else: door(o)
  step(openings)
  if S.get('shop'): step(shop_front)
  step(ground_room); step(roof); step(chimneys)
else:
  if S.get('dormers'):
    # far dormers: the same outline, the window as a picture
    ov = RF['ov']; t = PITCH; c = math.cos(math.atan(t))
    for dm in S['dormers']:
      u, w = dm['u'], dm['w']; yf = -HD + 0.55; zb = zroof(u, yf); zw = zb + dm['h'] + 0.35; ye = yf + (zw - zb) / t; zr = zw + (w / 2 + 0.1)
      DORM.append(dict(u=u, w=w, v0=(yf + HD + ov) / c, v1=(ye + HD + ov) / c)); yr = yf + (zr - zb) / t
      with tinted(S['frame']):
        pl = K.Plane((0, yf, 0), (1, 0, 0), (0, 0, 1)); R(pl, u - w / 2, u + w / 2, zb - 0.05, zw, 'paint', grid=(4.0, 4.0)); Pl(pl, [(u - w / 2, zw), (u + w / 2, zw), (u, zr)], 'paint')
        quad(TW, [pl.p(u - w / 2 + 0.14, zb + 0.2, 0.01), pl.p(u + w / 2 - 0.14, zb + 0.2, 0.01), pl.p(u + w / 2 - 0.14, zb + 0.15 + dm['h'], 0.01), pl.p(u - w / 2 + 0.14, zb + 0.15 + dm['h'], 0.01)], 'winfar')
      with tinted(RF['tint']):
        for sg in (-1, 1):
          x = u + sg * w / 2; P = [Vector((x, yf, zb - 0.05)), Vector((x, ye + 0.05, zw)), Vector((x, yf, zw))]
          n_ = (P[1] - P[0]).cross(P[2] - P[0])
          if n_.x * sg < 0: P = P[::-1]
          TW.face([tuple(p) for p in P], [AT.uv(RF['cover'], 0, 0), AT.uv(RF['cover'], 0.3, 0), AT.uv(RF['cover'], 0, 0.3)])
          xe = u + sg * (w / 2 + 0.1); P = [Vector((xe, yf - 0.12, zw)), Vector((u, yf - 0.12, zr)), Vector((u, yr, zr)), Vector((xe, ye, zw))]
          n_ = (P[1] - P[0]).cross(P[2] - P[0])
          if n_.z < 0: P = P[::-1]
          quad(TW, P, RF['cover'], ((0, 0), (0.4, 0), (0.4, 0.5), (0, 0.5)))
  step(lod1); step(roof); step(chimneys)
bpy.context.view_layer.update()
objs = [K.to_blender(TW, MAT, parent=root)]
if GL.F: objs.append(K.to_blender(GL, GMAT, parent=root, colors=False))
for o in list(bpy.context.scene.objects):
  if o.type == 'EMPTY' and o.parent is None and o != root: o.parent = root
tris = TW.tris() + GL.tris()
for o in bpy.context.scene.objects:
  if o.type == 'MESH' and o.parent and o.parent.name.startswith('door'): tris += sum(len(p.vertices) - 2 for p in o.data.polygons)
bpy.context.view_layer.update()
tw = {'id': ID, 'kind': 'building', 'type': 'town_house', 'name': S['name'], 'era': 'c. 1905, Veyra hill town (original design)',
      'size_m': [round(S['W'] + 2 * RF['ov'], 2), round(S['D'] + 2 * RF['ov'], 2), round(max(ZR, max([zroof(c['x'], c['y']) + c['up'] + 0.7 for c in S.get('chimneys', [])] + [ZR])) - ZST, 2)],
      'openings_glazed': sum(1 for o in OPEN if o['kind'] == 'win' or o.get('fan')) + len(S.get('dormers', [])) + (2 if S.get('shop') else 0),
      'footprint_m': [S['W'], S['D']], 'floors': len(FL), 'eaves_z_m': round(ZE, 2), 'ridge_z_m': round(ZR, 2),
      'street_z_m': ZST, 'bedded_m': round(-ZST, 2),
      'placement': 'origin = footprint centre at ground-floor level; the street meets the front at z %.2f (glTF y %.2f): place that on the terrain; front faces -Y Blender (+Z glTF)' % (ZST, ZST),
      'front': [0, -1], 'terrace_ok': True,
      'lod': {'lod1': ID + '_lod1.glb', 'beyond_m': 40},
      'uses': [{'use': 'enter', 'node': 'use_enter', 'door': 'door'}] + ([{'use': 'enter', 'node': 'use_enter_back', 'door': 'door_back'}] if any(o['kind'] == 'door2' for o in OPEN) else []),
      'tris': tris, 'atlas': 'house_atlas (town/house_atlas.py), shared by town_house_a..f; %d px' % (MAT.node_tree.nodes['Image Texture'].image.size[0]),
      'material': 'one shared house atlas (Poly Haven CC0: rustic_stone_wall, medieval_red_brick, plaster_grey_04, roof_slates_03, clay_roof_tiles_02, medieval_blocks_03, weathered_planks, painted_plaster_wall, rusty_metal_02) + window_glass',
      'made_by': 'tools/pipes/buildings/town/town_house.py', 'lod_level': LOD}
root['tw'] = json.dumps(tw)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO', export_extras=True, export_vertex_color='ACTIVE', export_yup=True)
print('HOUSE_DONE', ID, OUT, 'LOD', LOD, 'tris', tris, json.dumps(BUDGET), 'wall', TW.tris(), 'glass', GL.tris())
