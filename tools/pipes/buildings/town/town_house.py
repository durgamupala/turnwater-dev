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
AT = K.Atlas(CELLS); CROP_M = {k: tuple(v) for k, v in (json.load(open(CELLS)).get("crop_m") or {}).items()}

# ---------------------------------------------------------------- the six houses
# colours are linear COLOR_0 multipliers of the neutral atlas cells (render ~0.42 lin, paint ~0.52 lin)
WHITE, CREAM = (0.929, 0.906, 0.854), (0.892, 0.817, 0.684)
STEP = {'town_house_a': (0.3, 0.3, 0.29), 'town_house_b': (0.37, 0.31, 0.24), 'town_house_c': (0.33, 0.32, 0.3),
        'town_house_d': (0.34, 0.33, 0.31), 'town_house_e': (0.25, 0.26, 0.28), 'town_house_f': (0.35, 0.3, 0.25)}   # granite, sandstone, slate...
POTS = {'town_house_a': ('roll', (0.8, 0.8, 0.8)), 'town_house_b': ('tall', (0.95, 0.92, 0.88)), 'town_house_c': ('crown', (0.88, 0.84, 0.8)),
        'town_house_d': ('tall', (0.75, 0.74, 0.74)), 'town_house_e': ('roll', (0.9, 0.85, 0.8)), 'town_house_f': ('crown', (0.82, 0.8, 0.78))}
SPECS = {
  'town_house_a': dict(   # two-storey rubble house, three bays, central door, slate gable roof, end stacks
    name='stone house, three bays', seed=11, W=8.6, D=7.2, floors=[3.05, 2.85], zst=-0.22, T=0.5, rv=0.2,
    bands=[(None, None, 'rubble', (0.86, 0.84, 0.8))], quoins='dressed', plinth=0.5, string=None,
    roof=dict(kind='gable', pitch=40, cover='slate', ov=0.3, vo=0.08, verge='stone', tint=(0.5, 0.52, 0.57), sag=0.065, moss=0.8, ridge='stone'),
    door=dict(style='ledged', fan='rect', step='single', iron=('iron_latch', None, 'ring')),
    chimneys=[dict(x=-3.82, y=0.0, w=0.98, d=0.62, up=1.05, cell='rubble', pots=2), dict(x=3.82, y=0.0, w=0.98, d=0.62, up=1.05, cell='rubble', pots=3)],
    frame=WHITE, door_col=(0.126, 0.223, 0.156), sill='stone', head='lintel', bars='6/6',
    front=[('win', -2.75, 0.82, 1.05, 1.62), ('door', 0.0, 0.0, 1.02, 2.2), ('win', 2.75, 0.82, 1.05, 1.62),
           ('win', -2.75, 3.85, 1.0, 1.5), ('win', 0.0, 3.85, 1.0, 1.5), ('win', 2.75, 3.85, 1.0, 1.5)],
    back=[('win', -1.6, 0.95, 0.9, 1.3), ('win', 1.9, 3.9, 0.9, 1.3)], left=[('win', 0.9, 3.95, 0.7, 1.1)], right=[('win', -0.9, 3.95, 0.7, 1.1)],
    curtains={1: (0.5, 0.17, 0.13), 3: (0.6, 0.55, 0.42), 5: (0.5, 0.17, 0.13)}, fan='rect', macro=0.1),
  'town_house_b': dict(   # tall narrow brick town house, three storeys + dormer, side door, tall party stacks
    name='brick town house, two bays', seed=12, W=5.8, D=8.6, floors=[3.2, 3.0, 2.8], zst=-0.48, T=0.42, rv=0.13,
    bands=[(None, None, 'brick', (1.0, 1.0, 1.0))], quoins=None, plinth=0.62, string=[3.2],
    roof=dict(kind='gable', pitch=36, cover='slate', ov=0.32, vo=0.06, verge='stone', tint=(0.62, 0.64, 0.7), sag=0.045, moss=0.4),
    door=dict(style='6panel', fan='sunburst', step='flight', iron=('centre_knob', 'brass_letter', 'brass')),
    ghost=dict(face='left', u0=-2.6, u1=1.6, z0=6.2, z1=8.6, col=(0.95, 0.8, 0.46), edge=(0.78, 0.72, 0.6), grid=(0.22, 0.2), grid1=(0.6, 0.5), k=0.8, border=0.95),   # faded ochre-cream pigment (round 7: brown read as soot) soot_faces=('right',), macro=0.2, placement_rules=['terrace only: the right (+X, hall s090) side wall is a blank party wall and must always abut a neighbour; never place it exposed'],
    chimneys=[dict(x=-2.5, y=0.6, w=0.72, d=1.3, up=1.3, cell='brick', pots=4), dict(x=2.5, y=0.6, w=0.72, d=1.3, up=1.3, cell='brick', pots=4)],
    dormers=[dict(u=0.95, w=1.25, h=1.15)],
    frame=CREAM, door_col=(0.312, 0.074, 0.059), sill='stone', head='keystone', bars='2/2',
    front=[('door', -1.45, 0.0, 1.0, 2.3), ('win', 1.2, 0.78, 1.1, 1.85),
           ('win', -1.35, 4.0, 1.05, 1.85), ('win', 1.2, 4.0, 1.05, 1.85),
           ('win', -1.35, 7.0, 1.0, 1.55), ('win', 1.2, 7.0, 1.0, 1.55)],
    back=[('win', 1.0, 0.95, 0.9, 1.4), ('win', -1.0, 4.1, 0.9, 1.5), ('win', -1.0, 7.1, 0.9, 1.3)], left=[], right=[],
    curtains={1: (0.58, 0.52, 0.38), 2: (0.3, 0.36, 0.22), 4: (0.55, 0.42, 0.3)}, fan='rect'),
  'town_house_c': dict(   # rendered shop house, timber shop front with awning, clay tile roof, two dormers
    name='rendered shop house', seed=13, W=7.4, D=7.6, floors=[3.5, 2.9], zst=-0.14, T=0.45, rv=0.12,
    bands=[(None, None, 'render', (0.894, 0.732, 0.488))], quoins=None, plinth=0.42, string=[3.5],
    roof=dict(kind='gable', pitch=46, cover='tiles', ov=0.34, vo=0.22, verge='barge', tint=(0.78, 0.66, 0.62), sag=0.055, moss=0.7),
    back_col=(0.44, 0.5, 0.42), macro=0.08,   # (round 6: the gable ghost sign read as a smeared low-res smudge: removed; tie plates instead)
    door=dict(style='glazed', fan=None, step='single', iron=('brass_knob', None, None)),   # the shop door (built by shop_front) and its long step
    chimneys=[dict(x=-3.25, y=0.0, w=0.62, d=0.95, up=0.95, cell='brick', pots=2), dict(x=2.0, y=0.35, w=0.62, d=0.7, up=0.9, cell='brick', pots=1)],
    dormers=[dict(u=-1.7, w=1.15, h=1.1), dict(u=1.7, w=1.15, h=1.1)],
    frame=(0.16, 0.27, 0.21), door_col=(0.149, 0.223, 0.238), sill='stone', head='architrave', bars='2/2',   # dark green sashes
    pipe_x=3.6, shop=dict(u0=-3.25, u1=3.25, door_u=2.15, door_w=1.0, col=(0.075, 0.12, 0.105), awning=(0.52, 0.2, 0.17)),
    front=[('win', -2.4, 4.3, 1.0, 1.55), ('win', 0.0, 4.3, 1.0, 1.55), ('win', 2.4, 4.3, 1.0, 1.55)],
    back=[('door2', -1.9, 0.0, 0.95, 2.1), ('win', -1.5, 4.4, 0.9, 1.3), ('win', 1.6, 4.4, 0.9, 1.3)], left=[('win', 1.6, 1.0, 0.8, 1.25), ('win', -1.0, 4.3, 0.9, 1.3)], right=[],
    curtains={0: (0.58, 0.5, 0.36), 2: (0.36, 0.4, 0.5)}, fan=None, ties=[('right', -2.6, 3.62), ('right', 2.6, 3.62), ('right', -2.6, 6.3), ('right', 2.6, 6.3)]),
  'town_house_d': dict(   # detached rendered villa, five bays, hipped slate roof, central stacks, quoins, door hood
    name='detached rendered house, five bays', seed=14, W=10.8, D=8.4, floors=[3.15, 2.9], zst=-0.32, T=0.48, rv=0.13,
    bands=[(None, None, 'render', (0.6, 0.66, 0.5))], quoins='dressed', plinth=0.55, string=None,
    roof=dict(kind='hip', pitch=31, cover='slate', ov=0.42, tint=(0.74, 0.76, 0.8), sag=0.045, moss=0.4, grid=(1.5, 1.2)), grid=(1.5, 1.0),
    door=dict(style='double', fan='grid', step='flight', case='pilasters', iron=('brass_knob', 'brass_letter', None)), macro=0.06,
    chimneys=[dict(x=-2.2, y=0.0, w=0.66, d=1.1, up=1.15, cell='brick', pots=3), dict(x=2.2, y=0.0, w=0.66, d=1.1, up=1.15, cell='brick', pots=3)],
    frame=WHITE, door_col=(0.089, 0.104, 0.126), sill='stone', head='architrave', bars='6/6', hood=True,
    front=[('win', -4.0, 0.8, 1.0, 1.65), ('win', -2.0, 0.8, 1.0, 1.65), ('door', 0.0, 0.0, 1.5, 2.3), ('win', 2.0, 0.8, 1.0, 1.65), ('win', 4.0, 0.8, 1.0, 1.65),
           ('win', -4.0, 3.95, 1.0, 1.5), ('win', -2.0, 3.95, 1.0, 1.5), ('win', 0.0, 3.95, 1.0, 1.5), ('win', 2.0, 3.95, 1.0, 1.5), ('win', 4.0, 3.95, 1.0, 1.5)],
    back=[('win', -2.6, 0.9, 1.0, 1.5), ('win', 2.6, 3.95, 1.0, 1.4)],
    left=[('win', 0.0, 3.95, 1.0, 1.45)], right=[('win', 0.0, 0.85, 1.0, 1.6)],
    curtains={0: (0.36, 0.42, 0.3), 4: (0.36, 0.42, 0.3), 6: (0.6, 0.55, 0.42), 8: (0.5, 0.3, 0.26)}, fan='grid'),
  'town_house_e': dict(   # gable-to-street brick house, steep clay tiles, bargeboards, attic window
    name='gable-fronted brick house', seed=15, W=6.4, D=9.2, floors=[3.0, 2.8], zst=-0.16, T=0.4, rv=0.12,
    bands=[(None, None, 'brick', (0.8, 0.76, 0.72))], quoins='dressed', plinth=0.45, string=[3.0],
    roof=dict(kind='gable_front', pitch=50, cover='tiles', ov=0.3, vo=0.32, verge='barge', tint=(0.72, 0.6, 0.56), sag=0.1, moss=1.0, barge=(0.52, 0.47, 0.42)),
    door=dict(style='glazed', fan=None, step='flag', iron=('brass_knob', 'iron_letter', None)), macro=0.22, back_col=(0.3, 0.24, 0.2),
    chimneys=[dict(x=0.0, y=2.6, w=0.95, d=0.62, up=1.0, cell='brick', pots=2)],
    frame=(0.32, 0.22, 0.15), door_col=(0.186, 0.238, 0.312), sill='brick', head='soldier', bars='casement',   # brown-grained casements
    front=[('door', -1.5, 0.0, 0.98, 2.2), ('win', 1.3, 0.8, 1.2, 1.65), ('win', -1.4, 3.75, 0.95, 1.5), ('win', 1.3, 3.75, 0.95, 1.5), ('win', 0.0, 6.35, 0.7, 1.05)],
    back=[('win', 0.0, 0.95, 0.9, 1.3), ('win', 0.0, 3.85, 0.9, 1.3)], left=[('win', 1.6, 0.9, 0.9, 1.4), ('win', -2.0, 3.85, 0.85, 1.3)], right=[('win', -1.2, 3.85, 0.85, 1.3), ('win', 1.9, 0.9, 0.9, 1.4), ('win', 2.2, 3.85, 0.85, 1.3)],
    curtains={1: (0.6, 0.53, 0.38), 2: (0.5, 0.2, 0.2), 3: (0.3, 0.34, 0.4)}, fan=None),
  'town_house_f': dict(   # three storeys: rubble ground floor, pink render above, hipped clay roof, shutters
    name='three-storey house with shutters', seed=16, W=8.0, D=8.2, floors=[3.15, 2.95, 2.75], zst=-0.32, T=0.5, rv=0.14,
    bands=[(None, 3.15, 'rubble2', (0.76, 0.74, 0.7)), (3.15, None, 'render', (0.881, 0.664, 0.583))], quoins=None, plinth=0.5, string=[3.15],
    roof=dict(kind='hip', pitch=30, cover='tiles', ov=0.5, tint=(0.74, 0.62, 0.58), sag=0.08, moss=0.9, grid=(1.6, 1.3)), grid=(1.2, 0.9),
    door=dict(style='4panel', fan='rect', step='flight', iron=('brass_knob', 'brass_letter', 'ring')), macro=0.08,
    chimneys=[dict(x=-2.6, y=1.2, w=0.6, d=0.9, up=1.0, cell='brick', pots=2), dict(x=2.6, y=1.2, w=0.6, d=0.9, up=1.0, cell='brick', pots=2)],
    frame=(0.86, 0.79, 0.63), door_col=(0.253, 0.178, 0.119), sill='stone', head='lintel', bars='1/1', shutters=(0.312, 0.409, 0.371),
    front=[('win', -2.5, 0.8, 1.0, 1.6), ('door', 0.0, 0.0, 1.1, 2.3), ('win', 2.5, 0.8, 1.0, 1.6),
           ('win', -2.5, 4.0, 0.95, 1.55), ('win', 0.0, 4.0, 0.95, 1.55), ('win', 2.5, 4.0, 0.95, 1.55),
           ('win', -2.5, 6.95, 0.9, 1.35), ('win', 0.0, 6.95, 0.9, 1.35), ('win', 2.5, 6.95, 0.9, 1.35)],
    back=[('win', -1.5, 0.95, 0.9, 1.35), ('door2', 1.6, 0.0, 0.95, 2.1), ('win', 1.5, 4.05, 0.9, 1.4), ('win', -1.5, 7.0, 0.85, 1.25)], left=[('win', 0.0, 4.05, 0.85, 1.35)], right=[('win', 0.6, 4.05, 0.85, 1.35)],
    curtains={0: (0.6, 0.55, 0.42), 2: (0.45, 0.3, 0.26), 4: (0.58, 0.55, 0.45), 6: (0.6, 0.3, 0.22), 7: (0.4, 0.44, 0.34)}, fan='rect', back_col=(0.3, 0.36, 0.33)),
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
STEPWEAR = [False]
MACRO = [0.0]   # large-scale colour patching of the current wall band (brick: kiln batches, repairs, weathering)
CHIM = []       # (x0, y0, x1, y1, ztop): stacks get a soot gradient to the cap
def W(p, n):
  z = p.z
  t = 0.9 + 0.08 * noise.noise(p * 0.37 + Vector((SEED, 0, 0))) + 0.04 * noise.noise(p * 1.6 + Vector((3, 1, 7)))
  r = g = b = t
  if MACRO[0] and (n.z < 0.6 or STEPWEAR[0]):   # patchy brick / stone: warmer and cooler batches, a few darker repairs
    m1 = noise.noise(p * 0.55 + Vector((7, SEED, 2))); m2 = noise.noise(p * 1.3 + Vector((1, 9, SEED)))
    r *= 1 + MACRO[0] * (0.9 * m1 + 0.4 * m2); g *= 1 + MACRO[0] * (0.5 * m1 + 0.3 * m2); b *= 1 + MACRO[0] * (0.2 * m1 + 0.4 * m2)
  if STEPWEAR[0]:   # step treads too (round 4: a flat tan tread read as cardboard): grime blotches at tread scale, dirt in the corners
    m3 = noise.noise(p * 3.1 + Vector((SEED, 4, 1))); k3 = 1.0 + 0.22 * m3 - (0.1 if n.z > 0.6 else 0.0) * max(0.0, noise.noise(p * 6.0 + Vector((2, SEED, 5))))
    r *= k3; g *= k3; b *= k3 * 0.97
  if n.z < 0.6:
    hb = smooth(1.0 - (z - ZST) / 1.1) ** 1.3                    # rising damp, algae and moss at the foot
    m = hb * (0.6 + 0.5 * noise.noise(p * 2.3 + Vector((9, 2, SEED)))) * (0.85 + 0.45 * max(0.0, n.y))
    m = max(0.0, min(1.0, m)); r *= 1 - 0.55 * m; g *= 1 - 0.38 * m; b *= 1 - 0.58 * m
    sp = smooth(1.0 - (z - ZST) / 0.38) * 0.3                    # splash-back: a dark band where rain bounces off the street
    r *= 1 - sp; g *= 1 - sp * 0.9; b *= 1 - sp
    if n.y > 0.5 and z < ZE + 4:                                 # north (back) faces: green algae, patchy, worst low and under the eaves
      al = smooth((noise.noise(p * 0.33 + Vector((SEED, 4, 4))) + 0.25) / 0.7) * (0.5 + 0.5 * smooth(1.0 - (z - ZST) / 3.0))
      al = max(0.0, min(1.0, al)); r *= 1 - 0.24 * al; g *= 1 - 0.06 * al; b *= 1 - 0.3 * al
    if ZE - 1.2 < z < ZE + 0.1 and n.z > -0.5: f = smooth((z - (ZE - 1.2)) / 1.2) * 0.22; r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.9   # grime under the eaves
    fs_ = face_of(n)
    if fs_ and ZST < z < ZE:   # round 5: gravity grime - long soft rain runs down from the eaves and cornices (a continuous
      # world-space field stretched vertically, strongest just under the eaves, fading down; no tile-sized patches)
      a2 = along(p, fs_); ks = 0.2 if band_at(z)[0] == 'render' else 0.08
      runs = smooth((noise.noise(Vector((a2 * 1.3, z * 0.1, SEED + 7.0))) + 0.05) / 0.5) * (0.35 + 0.65 * smooth((z - (ZE - 4.0)) / 4.0))
      f = ks * runs; r *= 1 - f; g *= 1 - f * 0.96; b *= 1 - f * 0.9
    for zc in S.get('string') or []:
      d = zc - z
      if -0.01 < d < 0.7: f = (1 - d / 0.7) ** 1.6 * 0.26; r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.9
    fc = face_of(n)
    if fc and fc in (S.get('soot_faces') or ()):                  # a party wall that once stood against a neighbour's stack: a soot band
      f = 0.32 * smooth(1 - abs(z - (ZE - 0.8)) / 1.6) * (0.75 + 0.35 * noise.noise(p * 1.1)); r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.95
    if fc:
      a = along(p, fc)
      for (sf, sa, sb, zt, L, s) in STAINS:
        if sf != fc or not (sa - 0.05 <= a <= sb + 0.05) or not (zt - L - 0.01 <= z <= zt + 0.02): continue
        e = min(smooth((a - sa + 0.04) / 0.08), smooth((sb + 0.04 - a) / 0.08)); h = smooth((z - (zt - L)) / L) ** 0.7
        f = max(0.0, min(1.0, s * e * h * (0.85 + 0.3 * noise.noise(Vector((a * 7.0, z * 0.7, 3.0))))))
        r *= 1 - 0.72 * f; g *= 1 - 0.68 * f; b *= 1 - 0.64 * f
    for (x0, y0, x1, y1, zt) in CHIM:                             # chimney stacks: soot darkening up to the cap
      if x0 - 0.12 <= p.x <= x1 + 0.12 and y0 - 0.12 <= p.y <= y1 + 0.12 and z > zt + 0.01:   # the pots: soot from the mouth down
        f = 0.25 + 0.6 * smooth((z - zt - 0.15) / 0.45); r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.95
      elif x0 - 0.12 <= p.x <= x1 + 0.12 and y0 - 0.12 <= p.y <= y1 + 0.12 and ZE < z <= zt + 0.01:
        f = 0.78 * smooth((z - (zt - 1.0)) / 1.0) ** 0.8 * (0.85 + 0.25 * noise.noise(p * 3.0)); r *= 1 - f; g *= 1 - f; b *= 1 - f * 0.95
  else:
    up = max(0.0, n.z)
    if z > ZE - 0.3 and up < 0.95 and RF.get('moss'):          # roof slopes: moss / lichen patches, heaviest low on the slope and facing north
      north = 0.6 + 0.6 * max(0.0, n.y)
      lo = 0.55 + 0.45 * smooth(1.0 - (z - ZE) / max(0.5, ZR - ZE))
      mz = noise.noise(p * 0.75 + Vector((SEED, 3, 1))) + 0.5 * noise.noise(p * 2.2 + Vector((2, SEED, 5)))
      mo = RF['moss'] * north * lo * smooth((mz + 0.2) / 0.45)
      mo = max(0.0, min(1.0, mo))
      if RF['cover'] == 'tiles': r *= 1 - 0.55 * mo; g *= 1 - 0.25 * mo; b *= 1 - 0.68 * mo     # green-brown moss cushions on tiles
      else: r *= 1 + 0.55 * mo; g *= 1 + 0.45 * mo; b *= 1 - 0.05 * mo                         # pale yellow-grey lichen on slate
    elif z > 0.1 or z < -0.02:
      l = up * (0.3 + 0.3 * noise.noise(p * 3.1)); l = max(0.0, l); r *= 1 - 0.08 * l; g *= 1 - 0.05 * l; b *= 1 - 0.3 * l   # lichen and grime on sills, steps, copings
  c = TINT[0]
  if GHOST[0]:   # faded paint: per-vertex blend from the wall's colour to the paint by an eroded, noisy mask (soft edges, no steps)
    G = GHOST[0]; fc = face_of(n)
    if fc == G['face']:
      a_ = along(p, fc); d = min(a_ - G['u0'], G['u1'] - a_, z - G['z0'], G['z1'] - z)
      er = smooth((noise.noise(Vector((a_ * 1.7, z * 1.7, SEED))) + 0.35) / 0.6)
      k = smooth((d - 0.05) / 0.45) * er * G['k']
      if G.get('border'):   # a painted panel border just inside the edge, eroded but readable (round 5: formless smudges)
        bd = smooth((d - 0.02) / 0.08) * (1 - smooth((d - 0.24) / 0.08)); k = max(k, bd * G['border'] * (0.45 + 0.55 * er))
      for (sa, sb, sz0, sz1) in G.get('shapes', ()):
        ds = min(a_ - sa, sb - a_, z - sz0, sz1 - z)
        if ds > 0: k = k * (1 - 0.6 * smooth(ds / 0.25))   # paler abstract shapes inside (no lettering)
      c = tuple(G['wall'][i] * (1 - k) + G['paint'][i] * k for i in range(3))
  return (max(0.03, min(1.0, r * c[0])), max(0.03, min(1.0, g * c[1])), max(0.03, min(1.0, b * c[2])))
GHOST = [None]
class tinted:
  def __init__(s, c): s.c = c
  def __enter__(s): s.prev = TINT[0]; TINT[0] = s.c
  def __exit__(s, *a): TINT[0] = s.prev
def W_flat(p, n):   # joinery, glass-side parts: tint and a little dirt, no streak/damp maps
  t = 0.94 + 0.06 * noise.noise(p * 2.1); c = TINT[0]; return tuple(min(1.0, t * x) for x in c)

def W_door(p, n):
  """front-door paint (round 6: flat new paint): a century of hands and boots - grime on the bottom rail and kick zone,
  a worn, darker band round the lock rail at hand height, faint patchy fading over the leaf"""
  t = 0.92 + 0.08 * noise.noise(p * 2.1) + 0.05 * noise.noise(p * 7.0 + Vector((3, SEED, 1)))
  z = p.z
  t *= 1 - 0.3 * smooth(1 - (z - 0.0) / 0.32)                                       # kick zone / bottom rail
  t *= 1 - 0.16 * smooth(1 - abs(z - 1.02) / 0.22) * (0.6 + 0.4 * noise.noise(p * 5.0))   # hand height
  c = TINT[0]; return tuple(max(0.03, min(1.0, t * x)) for x in c)

TW = K.MB('house_wall', W)       # everything fixed to the house, one material
GL = K.MB('house_glass', lambda p, n: (1, 1, 1))
GRID = S.get('grid', (1.0, 0.8)) if L0 else (3.0, 3.0)
def R(*a, **k): k.setdefault('grid', GRID); return K.region(k.pop('mb', TW), AT, *a, **k)
def Pl(*a, **k): k.setdefault('grid', (0.75, 0.75) if L0 else (4.0, 4.0)); return K.poly(k.pop('mb', TW), AT, *a, **k)
def DR(): return 'dressed%d' % rnd.randrange(4)
def HXb(c, cell='dressed', mb=None, skip=()):
  if cell == 'dressed':
    ext = max((Vector(c[i]) - Vector(c[j])).length for i, j in ((0, 1), (1, 2), (0, 4)))
    cell = 'ashlar' if ext > 0.62 else DR()   # a block longer than the crop would magnify it (lumpy, melted); tooled ashlar at true scale
  K.hexa(mb or TW, AT, c, cell, rnd, skip=skip)
def BOX(pl, u0, u1, v0, v1, w0, w1, cell, skip=(), mb=None): HXb(K.frame8(pl, min(u0, u1), max(u0, u1), v0, v1, min(w0, w1), max(w0, w1)), cell, mb=mb, skip=skip)
def quad(mb, pts, cell, uvq=((0, 0), (1, 0), (1, 1), (0, 1)), scale=(1.0, 1.0)):
  mb.face([tuple(p) for p in pts], [AT.uv(cell, min(1, max(0, a * scale[0])), min(1, max(0, b * scale[1]))) for a, b in uvq])

WIN_COLS = {'6/6': 0, '2/2': 1, '1/1': 2, 'casement': 3}
def WINQ(bars=None):
  """uv quad of this house's LOD1 window card (house_atlas winfar: one column per glazing pattern, lv 0-.84)"""
  c = WIN_COLS.get(bars or S.get('bars', '2/2'), 1); a, b = c / 4 + 0.004, (c + 1) / 4 - 0.004
  return ((a, 0.0), (b, 0.0), (b, 0.84), (a, 0.84))
def FANQ(fan):
  """uv quad of the overlight: rectangular / grid transom (lu 0-.5) or radial fanlight (lu .5-1), lv .86-1"""
  a, b = (0.5, 1.0) if fan == 'sunburst' else (0.0, 0.5)
  return ((a, 0.86), (b, 0.86), (b, 1.0), (a, 1.0))
def DOORQ(style):
  a, b = (0.0, 0.5) if style == 'ledged' else (0.5, 1.0)
  return ((a, 0.0), (b, 0.0), (b, 1.0), (a, 1.0))
def LOD1_BAKE_RECORD():
  """LOD0 vs LOD1 albedo of the sash frame and the front door leaf (linear, green channel), and the card used: the gate
  wants them within 15 % so the facade does not change colour at the LOD switch"""
  dsty = dict(DOOR_DEF, **(S.get('door') or {}))['style']; lcell = 'oak' if dsty == 'ledged' else 'paint'
  f0 = S['frame'][1] * CELL_MEAN('paint')[1]; f1 = LOD1_WIN_TINT()[1] * 0.83
  d0 = S['door_col'][1] * 0.7 * CELL_MEAN(lcell)[1]
  d1 = min(1.0, S['door_col'][1] * 0.7 * CELL_MEAN(lcell)[1] / max(1e-3, CELL_MEAN('doorfar')[1])) * CELL_MEAN('doorfar')[1]
  return {'window_card': S.get('bars', '2/2'), 'window_col': WIN_COLS.get(S.get('bars', '2/2'), 1), 'door_card': 'ledged' if dsty == 'ledged' else 'panel',
          'overlight': (S.get('fan') or None), 'frame_lin': [round(f0, 3), round(f1, 3)], 'door_lin': [round(d0, 3), round(d1, 3)]}
def RENDER_LOWFREQ():
  """std of the render cell after a 40 px blur (2048 atlas): broad tone in the tile shows as a hard step at every tile edge"""
  if not any(b[2] == 'render' for b in S['bands']): return None
  from PIL import Image, ImageFilter
  import numpy as np
  im = Image.open(os.path.join(ATL, 'house_atlas_2048_d.png')).convert('L'); u0, v0, u1, v1 = json.load(open(CELLS))['cells']['render']['uv']
  W_, H_ = im.size; c = im.crop((int(u0 * W_), int(v0 * H_), int(u1 * W_), int(v1 * H_))).filter(ImageFilter.GaussianBlur(40))
  a = np.asarray(c).astype(np.float32) / 255.0; m = 48; return round(float(a[m:-m, m:-m].std()), 4)
STEP_CELLS = set()
def LOD1_WIN_TINT():
  """LOD0 sash = frame colour on the paint cell; the card's frame pixels are ~0.83 linear, the paint cell ~0.70 x COLOR_0"""
  k = CELL_MEAN('paint')[1] / 0.83 if True else 1.0
  return tuple(min(1.0, c * k * 1.05) for c in S['frame'])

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
    if o['kind'] == 'win':   # rain off every sill: a broad wash plus a few narrow runs of different length, darker at the sill ends
      zt = o['zs'] + 0.01; hw = o['w'] / 2 + 0.1; room = zt - ZST - 0.05   # from the opening's foot row (the sill covers the top 13 cm)
      STAINS.append((o['face'], o['u'] - hw, o['u'] + hw, zt, min(room, rnd.uniform(0.9, 1.5)), rnd.uniform(0.6, 0.8)))
      if o['face'] == 'front' and S.get('grid') is None:   # darker runs off the sill ends (street fronts; not where the budget is tight)
        for sg in (-1, 1): STAINS.append((o['face'], o['u'] + sg * hw - 0.07, o['u'] + sg * hw + 0.05, zt, min(room, rnd.uniform(1.8, 2.8)), 0.85))
      if o['face'] == 'front':   # two narrow runs of different length off the street-front sills
        for x in (o['u'] - hw * rnd.uniform(0.2, 0.6), o['u'] + hw * rnd.uniform(0.2, 0.6)):
          ww = rnd.uniform(0.08, 0.14); STAINS.append((o['face'], x - ww / 2, x + ww / 2, zt, min(room, rnd.uniform(1.4, 2.6)), rnd.uniform(0.45, 0.75)))
  # gutter ends and downpipes: long dark runs down the eaves walls
  eaves_faces = ('left', 'right') if GABLE_FRONT else ('front', 'back')
  if RF['kind'] == 'hip': eaves_faces = tuple(FACES)
  for fc in eaves_faces:
    px = S.get('pipe_x', RHX - 0.3) if fc in (('left', 'right') if GABLE_FRONT else ('front', 'back')) else None
    if px is not None: STAINS.append((fc, px - 0.3, px + 0.28, ZE, ZE - ZST - 0.3, 0.75))
    for e_ in (-1, 1):
      ue = e_ * (OTHER[fc] - 0.32)
      if px is not None and abs(ue - px) < 0.8: continue
      STAINS.append((fc, ue - 0.22, ue + 0.2, ZE, rnd.uniform(2.0, 3.4), 0.65))
def holes_for(face):
  out = []
  for o in OPEN:
    if o['face'] != face: continue
    if o['kind'] == 'win': out.append((o['u'] - o['w'] / 2, o['u'] + o['w'] / 2, o['zs'], o['zs'] + o['h']))
    else: out.append((o['u'] - o['w'] / 2 - 0.07, o['u'] + o['w'] / 2 + 0.07, 0.0, o['hh']))
  if face == 'front' and S.get('shop'): sp = S['shop']; out.append((sp['u0'], sp['u1'], 0.0, SHOP_H))
  return out
def local_streaks(face):
  out = []
  for (f, a, b, zt, L, s) in STAINS:   # each streak's edges and a row just inside them: the streak reaches full strength between
    if f == face: out += [(a, b, zt - L, zt)] + ([(a + 0.06, b - 0.06, zt - L, zt)] if b - a > 0.2 else [])
  return out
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

def casement(pl, u, zs, w, h, rv, bars, frame, wd=None):
  """timber casement: frame, a mullion, a transom with a fixed top light, two side-hung leaves below"""
  fw = 0.052; wf0, wf1 = -rv - 0.08, -rv + 0.03; e_ = 0.002
  with tinted(tuple(min(1.0, c * 1.6) for c in frame)):   # timber casements: the plank scan's grain under a brown stain (not flat paint)
    BOX(pl, u - w / 2 + e_, u - w / 2 + fw, zs + e_, zs + h - e_, wf0, wf1, 'oak', skip=(0, 1))
    BOX(pl, u + w / 2 - fw, u + w / 2 - e_, zs + e_, zs + h - e_, wf0, wf1, 'oak', skip=(0, 1))
    BOX(pl, u - w / 2 + fw, u + w / 2 - fw, zs + h - fw, zs + h - e_, wf0, wf1, 'oak', skip=(3, 5, 0))
    BOX(pl, u - w / 2 + fw, u + w / 2 - fw, zs + e_, zs + 0.07, wf0 - 0.02, wf1 + 0.01, 'oak', skip=(3, 5))
    ia, ib, za, zb = u - w / 2 + fw, u + w / 2 - fw, zs + 0.07, zs + h - fw
    zt = za + (zb - za) * 0.7
    BOX(pl, ia, ib, zt - 0.035, zt + 0.035, wf0, wf1 + 0.015, 'oak', skip=(3, 5))                 # transom
    BOX(pl, u - 0.03, u + 0.03, za, zt - 0.035, wf0, wf1, 'oak', skip=(0, 1))                    # mullion
    gm = -rv - 0.03
    GL.face([tuple(pl.p(ia, zt + 0.035, gm)), tuple(pl.p(ib, zt + 0.035, gm)), tuple(pl.p(ib, zb, gm)), tuple(pl.p(ia, zb, gm))], [AT.uv('winfar', 0.5, 0.5)] * 4)
    for (a, b) in ((ia + 0.003, u - 0.033), (u + 0.033, ib - 0.003)):   # the two opening leaves: a frame each, slightly proud
      lb = 0.036; d0, d1 = -rv - 0.05, -rv + 0.005; z0_, z1_ = za + 0.003, zt - 0.038
      BOX(pl, a, a + lb, z0_, z1_, d0, d1, 'oak'); BOX(pl, b - lb, b, z0_, z1_, d0, d1, 'oak')
      BOX(pl, a + lb, b - lb, z0_, z0_ + 0.06, d0, d1, 'oak', skip=(3, 5)); BOX(pl, a + lb, b - lb, z1_ - lb, z1_, d0, d1, 'oak', skip=(3, 5))
      GL.face([tuple(pl.p(a + lb, z0_ + 0.06, gm)), tuple(pl.p(b - lb, z0_ + 0.06, gm)), tuple(pl.p(b - lb, z1_ - lb, gm)), tuple(pl.p(a + lb, z1_ - lb, gm))], [AT.uv('winfar', 0.5, 0.5)] * 4)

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
  sl = S.get('sill', 'stone'); q = lambda a, b, c: tuple(pl.p(a, b, c))
  with tinted({'stone': (1.0, 0.98, 0.95), 'brick': (0.78, 0.68, 0.62), 'slate': (0.55, 0.58, 0.62)}[sl]):
    u0, u1 = u - w / 2 - 0.1, u + w / 2 + 0.1
    if sl == 'slate':   # a thin slate sill on a tile creasing
      HXb([q(u0, zs - 0.06, 0.05), q(u1, zs - 0.06, 0.05), q(u1, zs - 0.06, -rv - 0.06), q(u0, zs - 0.06, -rv - 0.06),
           q(u0, zs - 0.02, 0.05), q(u1, zs - 0.02, 0.05), q(u1, zs + 0.01, -rv - 0.06), q(u0, zs + 0.01, -rv - 0.06)], 'lead', skip=(4,))
    else:               # stone: a weathered slope with a projecting nose; brick: bricks-on-edge laid to a fall
      cl = 'ashlar' if sl == 'stone' else 'brick'; dn = 0.13 if sl == 'stone' else 0.11
      HXb([q(u0, zs - dn, 0.065), q(u1, zs - dn, 0.065), q(u1, zs - dn, -rv - 0.06), q(u0, zs - dn, -rv - 0.06),
           q(u0, zs - 0.03 - (0.03 if sl == 'brick' else 0), 0.065), q(u1, zs - 0.03 - (0.03 if sl == 'brick' else 0), 0.065), q(u1, zs + 0.01, -rv - 0.06), q(u0, zs + 0.01, -rv - 0.06)], cl, skip=(4,))
  with tinted((1.0, 0.98, 0.95)):
    head = S.get('head')
    if head == 'soldier':   # gauged brick flat arch, a shade darker than the wall
      with tinted((0.62, 0.5, 0.45)):
        lw = w / 2 + 0.11; BOX(pl, u - lw, u + lw, zs + h, zs + h + 0.23, -0.1, 0.012, 'brick', skip=(0, 4))
    elif head in ('lintel', 'keystone'):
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
  bars = S['bars'] if (face == 'front' or S['bars'] == 'casement') else '1/1'   # glazing bars on the street front; plain sashes behind
  (casement if bars == 'casement' else sash_window)(pl, u, zs, w, h, rv, bars, S['frame'])
  cur = (S.get('curtains') or {}).get(o['idx']) if face == 'front' else (rnd.choice([(0.5, 0.45, 0.34), (0.34, 0.38, 0.44), (0.45, 0.25, 0.2)]) if rnd.random() < 0.4 else None)
  if face != 'front' and o['storey'] == 0:   # back / side ground windows: a closed net across the whole pane, so the street
    with tinted((0.46, 0.44, 0.39)):          # windows never look through the room to the sky beyond (the 'white slab' inside)
      wc = -rv - 0.1
      for fl_ in (0, 1):
        pts = [pl.p(u - w / 2 + 0.003, zs + 0.04, wc), pl.p(u + w / 2 - 0.003, zs + 0.04, wc), pl.p(u + w / 2 - 0.003, zs + h - 0.003, wc), pl.p(u - w / 2 + 0.003, zs + h - 0.003, wc)]
        if fl_: pts = [p - pl.N * 0.004 for p in pts][::-1]
        quad(TW, pts, 'curtain', ((0, 0), (1.0, 0), (1.0, 1.0), (0, 1.0)))
  elif cur: curtains(pl, u, zs, w, h, rv, cur)
  elif o['storey'] == 0:   # a cafe curtain on a rod across the lower sash (net, off-white, not bright)
    with tinted(rnd.choice([(0.58, 0.56, 0.5), (0.5, 0.52, 0.48)])):
      wc = -rv - 0.1; zc = zs + h * 0.45
      for fl_ in (0, 1):
        pts = [pl.p(u - w / 2 + 0.003, zs + 0.06, wc), pl.p(u + w / 2 - 0.003, zs + 0.06, wc), pl.p(u + w / 2 - 0.003, zc, wc), pl.p(u - w / 2 + 0.003, zc, wc)]
        if fl_: pts = [p - pl.N * 0.004 for p in pts][::-1]
        quad(TW, pts, 'curtain', ((0, 0), (1.0, 0), (1.0, 0.5), (0, 0.5)))
  elif rnd.random() < 0.75:   # a half-drawn blind
    with tinted(rnd.choice([(0.62, 0.58, 0.48), (0.55, 0.5, 0.36), (0.42, 0.46, 0.4)])):
      bz = zs + h - 0.06 - h * rnd.uniform(0.15, 0.35); wc = -rv - 0.1
      for fl_ in (0, 1):
        pts = [pl.p(u - w / 2 + 0.003, bz, wc), pl.p(u + w / 2 - 0.003, bz, wc), pl.p(u + w / 2 - 0.003, zs + h - 0.003, wc), pl.p(u - w / 2 + 0.003, zs + h - 0.003, wc)]
        if fl_: pts = [p - pl.N * 0.004 for p in pts][::-1]
        quad(TW, pts, 'curtain', ((0, 0), (1, 0), (1, 0.4), (0, 0.4)))
  if S.get('shutters') and o['storey'] > 0 and face in ('front', 'right'):   # the street front and the blank side
    with tinted(S['shutters']):
      for sg in (-1, 1):
        a_, b_ = sorted((u + sg * (w / 2 + 0.03), u + sg * (w / 2 + 0.03 + w / 2)))
        BOX(pl, a_, b_, zs + 0.02, zs + h, 0.003, 0.035, 'oak', skip=(4,))   # boarded: the plank scan's grain and joints under the paint tint
        ho = u + sg * (w + 0.045)   # an iron hold-back on the wall, catching the open leaf's outer edge
        with tinted((0.6, 0.55, 0.5)): BOX(pl, ho - 0.02, ho + 0.02, zs + h * 0.3 - 0.05, zs + h * 0.3 + 0.05, 0.0, 0.06, 'iron', skip=(4,))
        for k in ():   # (ledges dropped: the grain carries the boards; the hold-backs carry the budget)
          pass
        for zz in (zs + h * 0.18, zs + h * 0.82):   # strap hinges across the boards from the pintle at the reveal
          a2, b2 = sorted((u + sg * (w / 2 + 0.005), u + sg * (w / 2 + 0.03 + w * 0.32)))
          with tinted((0.7, 0.66, 0.62)): BOX(pl, a2, b2, zz - 0.018, zz + 0.018, 0.034, 0.041, 'iron', skip=(4,))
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
DOOR_DEF = dict(style='4panel', fan='sunburst', step='flight', iron=('brass_knob', 'brass_letter', None), scraper=True, case=None)
def door(o):
  face, u, w, h = o['face'], o['u'], o['w'], o['h']; pl = FP(face); fh = o['fan']; hh = o['hh']
  cell, wt = band_at(1.0); main = o['kind'] == 'door'
  DS = dict(DOOR_DEF, **(S.get('door') or {})) if main else dict(DOOR_DEF, style='ledged', fan=None, step='flag', iron=('iron_latch', None, None), scraper=False)
  e = 0.07   # frame width each side of the leaf
  rcell = 'ashlar' if cell in ('rubble', 'rubble2') else cell
  if DS['case'] == 'pilasters': rcell = 'paint'
  reveal(pl, u - w / 2 - e, u + w / 2 + e, 0.0, hh, 0.0, -T + 0.12, rcell, S['frame'] if rcell == 'paint' else wt, sides=(1, 1, 1, 0))
  with tinted((0.9, 0.88, 0.85)):
    BOX(pl, u - w / 2 - e, u + w / 2 + e, -0.12, 0.0, -T - 0.0, 0.0, 'ashlar', skip=(0, 2))   # threshold stone (its street face would lie on the wall below the door)
  with tinted(S['frame']):
    TB = T if main else min(T, 0.23)   # yard doors: frame, beads and leaf set near the face (round 7: deep in the reveal the jamb's shadow read as an open slot)
    wf0, wf1 = -TB, -TB + 0.12
    BOX(pl, u - w / 2 - e + 0.002, u - w / 2, 0.0, hh - 0.002, wf0 + 0.002, wf1, 'paint', skip=(0, 1)); BOX(pl, u + w / 2, u + w / 2 + e - 0.002, 0.0, hh - 0.002, wf0 + 0.002, wf1, 'paint', skip=(0, 1))
    BOX(pl, u - w / 2, u + w / 2, hh - 0.06, hh - 0.002, wf0 + 0.002, wf1, 'paint', skip=(3, 5, 1))
    sb0, sb1 = -TB + 0.107, -TB + 0.125   # stop beads on the street side of the leaf
    BOX(pl, u - w / 2, u - w / 2 + 0.06, 0.0, h, sb0, sb1, 'paint', skip=(0, 1)); BOX(pl, u + w / 2 - (0.06 if DS['style'] == 'double' else 0.04), u + w / 2, 0.0, h, sb0, sb1, 'paint', skip=(0, 1))
    BOX(pl, u - w / 2 + 0.06, u + w / 2 - (0.06 if DS['style'] == 'double' else 0.04), h - 0.04, h, sb0, sb1, 'paint', skip=(3, 5))
    if fh:
      BOX(pl, u - w / 2, u + w / 2, h, h + 0.07, wf0, wf1 + 0.02, 'paint', skip=(3, 5))   # transom
      gz0, gz1, gw = h + 0.07, hh - 0.06, -TB + 0.06
      GL.face([tuple(pl.p(u - w / 2, gz0, gw)), tuple(pl.p(u + w / 2, gz0, gw)), tuple(pl.p(u + w / 2, gz1, gw)), tuple(pl.p(u - w / 2, gz1, gw))], [AT.uv('winfar', 0.5, 0.5)] * 4)
      if DS['fan'] == 'sunburst':
        for k in range(1, 5):
          x = u - w / 2 + w * k / 5; K.bar(TW, AT, 'paint', tuple(pl.p(u, gz0, gw + 0.012)), tuple(pl.p(x, gz1, gw + 0.012)), 0.018, 0.02, up=tuple(pl.N), rnd=rnd)
      elif DS['fan'] == 'rect':     # three lights
        for k in (1, 2):
          x = u - w / 2 + w * k / 3; BOX(pl, x - 0.018, x + 0.018, gz0, gz1, gw + 0.002, gw + 0.03, 'paint', skip=(0, 1))
      elif DS['fan'] == 'grid':     # small-paned overlight
        for k in (1, 2, 3):
          x = u - w / 2 + w * k / 4; BOX(pl, x - 0.014, x + 0.014, gz0, gz1, gw + 0.002, gw + 0.028, 'paint', skip=(0, 1))
        zm = (gz0 + gz1) / 2; BOX(pl, u - w / 2, u + w / 2, zm - 0.014, zm + 0.014, gw + 0.03, gw + 0.045, 'paint', skip=(3, 5))
  # steps from the street
  ns = max(1, round(-ZST / 0.16)); rise = -ZST / ns; sw = w / 2 + e + (0.28 if main else 0.15)
  MACRO[0] = 0.35   # patchy wear and dirt on the stone (a flat tint reads as cardboard)
  with tinted(STEP[ID]):   # worn stone, a different stone per house, never new-white
    if DS['step'] == 'flight' and ns > 1:
      for k in range(ns):
        steps_block(pl, u - sw - 0.06 * k, u + sw + 0.06 * k, ZST, -k * rise, 0.34 * k, 0.34 * (k + 1), dip=0.004)
    elif DS['step'] == 'single':   # one deep dressed block, landing-deep
      steps_block(pl, u - sw, u + sw, ZST, 0.0, 0.0, 0.52, dip=0.005)
    else:                          # 'flag': a worn flag laid at the threshold, hollowed by a century of feet
      steps_block(pl, u - sw + 0.1, u + sw - 0.1, ZST, 0.0, 0.0, 0.38, dip=0.016)
  MACRO[0] = 0.0
  if main and DS['scraper']:
    sx = u + sw + (0.06 * (ns - 1) if DS['step'] == 'flight' else 0.0) + 0.2; zb = ZST
    with tinted((1, 1, 1)):
      for dx in (-0.14, 0.14):
        BOX(pl, sx + dx - 0.015, sx + dx + 0.015, zb + 0.03, zb + 0.24, 0.08, 0.11, 'iron', skip=(0,))
        K.lathe(TW, AT, 'iron', tuple(pl.p(sx + dx, zb + 0.24, 0.095)), [(0.0, 0.0), (0.022, 0.0), (0.0, 0.035)], n=6, cap_bot=False)
      BOX(pl, sx - 0.125, sx + 0.125, zb + 0.08, zb + 0.15, 0.09, 0.098, 'iron')
    with tinted((0.85, 0.84, 0.8)): BOX(pl, sx - 0.17, sx + 0.17, zb, zb + 0.03, 0.0, 0.2, 'ashlar')
  if main and DS['case'] == 'pilasters':   # villa door case: two stone pilasters with plinth blocks carrying the hood
    with tinted((0.92, 0.9, 0.86)):
      for sg in (-1, 1):
        x0 = u + sg * (w / 2 + e + 0.002); x1 = u + sg * (w / 2 + e + 0.26)
        BOX(pl, x0, x1, 0.32, hh - 0.25, 0.0, 0.07, 'ashlar', skip=(4, 0))     # shaft on its plinth block
        BOX(pl, x0, x1 + sg * 0.03, 0.0, 0.32, 0.0, 0.1, 'ashlar', skip=(4, 0))   # plinth block standing on the top step
  if main and S.get('hood'):
    with tinted((0.95, 0.93, 0.9)):
      for sg in (-1, 1):
        x = u + sg * (w / 2 + e + 0.13); BOX(pl, x - 0.09, x + 0.09, hh - 0.25, hh + 0.12, 0.07 if DS['case'] else 0.0, 0.3, 'ashlar', skip=(4,))
      BOX(pl, u - w / 2 - e - 0.34, u + w / 2 + e + 0.34, hh + 0.12, hh + 0.3, -0.02, 0.42, 'ashlar', skip=(4,))
      with tinted((0.8, 0.82, 0.85)):
        q = lambda a, b, c: tuple(pl.p(a, b, c)); a_, b_ = u - w / 2 - e - 0.34, u + w / 2 + e + 0.34
        HXb([q(a_, hh + 0.3, 0.42), q(b_, hh + 0.3, 0.42), q(b_, hh + 0.3, -0.02), q(a_, hh + 0.3, -0.02),
             q(a_, hh + 0.33, 0.44), q(b_, hh + 0.33, 0.44), q(b_, hh + 0.48, -0.02), q(a_, hh + 0.48, -0.02)], 'lead', skip=(0, 4))
  if not L0: return
  col = tuple(c * 0.7 for c in S['door_col']) if main else back_door_col()
  ent = ('use_enter' if main else 'use_enter_back', pl.p(u, 0.0, 0.25))
  if DS['style'] == 'double':
    lw2 = w / 2 - 0.045 - 0.004
    leaf('door', pl, u - w / 2 + 0.045, -T + 0.07, lw2, h, col, style='6panel', iron=DS['iron'], enter=ent)
    leaf('door_b', pl, u + w / 2 - 0.045, -T + 0.07, lw2, h, col, style='6panel', iron=(DS['iron'][0], None, None), flip=True)
  else:
    leaf('door' if main else 'door_back', pl, u - w / 2 + 0.045, -T + 0.07 if main else -min(T, 0.23) + 0.07, w - 0.05, h, col, style=DS['style'] if main else 'ledged', iron=DS['iron'], enter=ent)   # yard doors near the face: deep in the reveal the jamb's shadow made the leaf read as an open slot   # back / yard doors: solid boarded (a glazed back door read as a black void)

def rot8(c, deg):
  """a box8 turned about its own vertical axis (shop goods set down by hand, not on a grid)"""
  cx = sum(p[0] for p in c) / 8; cy = sum(p[1] for p in c) / 8; a = math.radians(deg); ca, sa = math.cos(a), math.sin(a)
  return [(cx + (p[0] - cx) * ca - (p[1] - cy) * sa, cy + (p[0] - cx) * sa + (p[1] - cy) * ca, p[2]) for p in c]
def back_door_col():
  """yard door: boarded, a mid paint so the boards and grain read at 12 m (a dark back_col read as a slab)"""
  return tuple(min(1.0, c * 1.7) for c in S.get('back_col', (0.3, 0.3, 0.27)))

BRASS = [None]
def leaf(name, pl, hu, wl, lw, h, col, style='4panel', iron=('brass_knob', 'brass_letter', None), enter=None, flip=False, glazed=None):
  """a door leaf on its own hinge node at (hu, wl) in the face frame pl, opening inward. style: 4panel | 6panel |
  glazed (upper half glass) | ledged (vertical boards on ledges, strap hinges, thumb latch); flip: hinged on the right"""
  if glazed: style = 'glazed'
  H0 = pl.p(hu, 0.0, wl); sU = -1.0 if flip else 1.0
  nd = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(nd); nd.location = tuple(H0)
  nd['tw'] = json.dumps({'use': 'door', 'hinge_axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': (-95 if flip else 95) if style != 'ledged' else 88, 'width': round(lw, 3), 'height': round(h - 0.012, 3),
                         'opens': 'inward', 'mass_kg': 45.0, 'style': style, 'pair': 'door_b' if name == 'door' and False else None})
  DL = K.MB(name + '_leaf', W_door); DG = K.MB(name + '_glass', lambda p, n: (1, 1, 1))
  lp = K.Plane(H0, pl.U * sU, (0, 0, 1))   # leaf frame: u away from the hinge, v up; lp.N = sU * face normal
  wsg = sU   # +w in lp frame = outward when not flipped; flipped: lp.N points inward, so outward = -w
  th = 0.025
  def LB(a, b, c, d, w0, w1, skip=(), cell='paintworn'):   # round 7: worn, chipped door paint
    w0, w1 = sorted((w0 * wsg, w1 * wsg)); K.hexa(DL, AT, K.frame8(lp, a, b, c, d, w0, w1), cell, rnd, skip=skip)
  zt = h - 0.012
  with tinted(col):
    if style == 'ledged':
      nb = max(4, int(round(lw / 0.15))); bw = lw / nb
      for k in range(nb):   # boards with a V-joint (3 mm gap) between them
        LB(k * bw + (0.0015 if k else 0.0), (k + 1) * bw - (0.0015 if k < nb - 1 else 0.0), 0.012, zt, -0.018, 0.018, skip=(0, 1) if 0 < k < nb - 1 else (), cell='oak')
      for zz in (0.18, 1.0, zt - 0.3):   # ledges on the room side
        LB(0.08, lw - 0.03, zz, zz + 0.15, -0.038, -0.0185, skip=(3, 5), cell='oak')
    else:
      st, rt, rb, rm = 0.12, 0.12, 0.2, 0.16
      LB(0.0, st, 0.012, zt, -th, th); LB(lw - st, lw, 0.012, zt, -th, th)
      rails = [(0.012, 0.012 + rb), (zt - rt, zt)]
      if style == '6panel': rails += [(0.8, 0.8 + rm), (1.5, 1.5 + 0.1)]
      else: rails += [(1.0, 1.0 + rm)]
      for (z0, z1) in rails: LB(st, lw - st, z0, z1, -th, th, skip=(3, 5))
      rs = sorted(rails); bays = [(rs[i][1], rs[i + 1][0]) for i in range(len(rs) - 1)]
      mu = lw > 0.6
      for bi, (z0, z1) in enumerate(bays):
        top_glass = style == 'glazed' and bi == len(bays) - 1
        if mu and not top_glass: LB(lw / 2 - 0.05, lw / 2 + 0.05, z0, z1, -th, th, skip=(0, 1))
        cols_ = ((st, lw / 2 - 0.05), (lw / 2 + 0.05, lw - st)) if mu else ((st, lw - st),)
        if top_glass:
          DG.face([tuple(lp.p(st, z0, 0)), tuple(lp.p(lw - st, z0, 0)), tuple(lp.p(lw - st, z1, 0)), tuple(lp.p(st, z1, 0))][::(1 if wsg > 0 else -1)], [AT.uv('winfar', 0.5, 0.5)] * 4)
          for k in (1, 2):
            x = st + (lw - 2 * st) * k / 3; LB(x - 0.012, x + 0.012, z0, z1, -0.012, 0.012, skip=(0, 1))
          continue
        for (a, b) in cols_:
          LB(a, b, z0, z1, -0.011, 0.011, skip=(0, 1, 3, 5))
          for (aa, bb, cc, dd) in ((a, b, z0, z0 + 0.02), (a, b, z1 - 0.02, z1), (a, a + 0.02, z0 + 0.02, z1 - 0.02), (b - 0.02, b, z0 + 0.02, z1 - 0.02)):
            LB(aa, bb, cc, dd, -th - 0.008, th + 0.008, skip=(0, 1, 3, 5))
  KM = Vector((0, 0, 1)).rotation_difference(pl.N).to_matrix()
  fo = th + (0.0 if style != 'ledged' else -0.007)   # outer face offset
  knob, letter, knock = (iron + (None, None, None))[:3]
  BRASS[0] = (0.95, 0.92, 0.85)   # the brass cell carries the colour; metallic in the atlas (round 6: flat mustard paint)
  with tinted(BRASS[0]):
    if knob == 'brass_knob':
      K.lathe(DL, AT, 'brass', tuple(lp.p(lw - 0.075, 1.02, fo * wsg)), [(0.012, 0.0), (0.012, 0.03), (0.028, 0.045), (0.028, 0.065), (0.0, 0.075)], n=8, cap_bot=False, cap_top=False, frame=KM)
    elif knob == 'centre_knob':   # big brass knob in the middle of the lock rail
      K.lathe(DL, AT, 'brass', tuple(lp.p(lw / 2, 1.0 if style != '6panel' else 0.88, fo * wsg)), [(0.016, 0.0), (0.016, 0.03), (0.04, 0.05), (0.04, 0.075), (0.0, 0.085)], n=8, cap_bot=False, cap_top=False, frame=KM)
    elif knob == 'iron_latch':     # Suffolk-type thumb latch: a grip on a back plate, and a pair of strap hinges
      LB(lw - 0.11, lw - 0.07, 0.92, 1.22, fo, fo + 0.01, skip=(4,), cell='iron')   # (iron cell: black paint with rust)
      LB(lw - 0.105, lw - 0.075, 0.99, 1.15, fo + 0.01, fo + 0.045, skip=(4,), cell='iron')
      for zz in (0.25, zt - 0.25): LB(0.0, lw * 0.62, zz - 0.022, zz + 0.022, fo, fo + 0.006, skip=(4,), cell='iron')
    if letter == 'brass_letter':
      LB(lw / 2 - 0.16, lw / 2 + 0.16, 1.03 if style != '6panel' else 0.81, 1.11 if style != '6panel' else 0.89, fo, fo + 0.012, skip=(4,), cell='brass')
    elif letter == 'iron_letter':
      LB(lw / 2 - 0.12, lw / 2 + 0.12, 1.04 if style != '6panel' else 0.82, 1.1 if style != '6panel' else 0.88, fo, fo + 0.01, skip=(4,), cell='iron')
    if knock == 'ring':
      kz = 1.48 if style != '6panel' else 1.62; c0 = lp.p(lw / 2, kz, (fo + 0.03) * wsg)
      LB(lw / 2 - 0.035, lw / 2 + 0.035, kz - 0.015, kz + 0.05, fo, fo + 0.02, skip=(4,), cell='iron')
      ring = [c0 + pl.U * sU * (0.065 * math.sin(2 * math.pi * k / 10)) + Vector((0, 0, -0.07 + 0.065 * math.cos(2 * math.pi * k / 10))) for k in range(10)]
      for k in range(10): K.tube(DL, AT, 'iron', tuple(ring[k]), tuple(ring[(k + 1) % 10]), 0.008, n=5, caps=False)
    elif knock == 'brass':
      kz = 1.5; LB(lw / 2 - 0.04, lw / 2 + 0.04, kz - 0.12, kz + 0.06, fo, fo + 0.014, skip=(4,), cell='brass')
      LB(lw / 2 - 0.03, lw / 2 + 0.03, kz - 0.1, kz - 0.06, fo + 0.014, fo + 0.035, skip=(4,), cell='brass')
  K.to_blender(DL, MAT, parent=nd, matrix=Matrix.Translation(H0))
  if DG.F: K.to_blender(DG, GMAT, parent=nd, matrix=Matrix.Translation(H0), colors=False)
  DOOR_NODES.append(nd)
  if enter:
    ue = bpy.data.objects.new(enter[0], None); bpy.context.scene.collection.objects.link(ue)
    ue.location = tuple(enter[1]); ue['tw'] = json.dumps({'use': 'enter', 'door': name, 'radius': 0.5, 'note': 'stand at the door; it opens inward into the ground-floor room'})

def steps_block(pl, u0, u1, z0, ztop, w0, w1, dip=0.006):
  """a dressed stone step from z0 to its tread at ztop, projecting w0..w1 from the face: tooled ashlar mapped at true
  scale (not a magnified crop), a pencil-rounded nosing and a shallow hollow worn in the walking line"""
  dc = 'render'; su, sv = AT.size(dc); ou, ov = rnd.uniform(0, 0.4), rnd.uniform(0, 0.4)   # treads: smooth worn stone (the ashlar scan's tooling reads lumpy flat)
  nose = 0.012; STEPWEAR[0] = True; mac0 = MACRO[0]; MACRO[0] = max(MACRO[0], 0.3)
  with tinted(tuple(c * 0.62 for c in TINT[0])): BOX(pl, u0, u1, z0, ztop - nose, w0, w1, dc, skip=(0, 1, 4))   # no back face: it would lie on the wall / the riser above
  # the riser face in dressed stone, 1 mm proud (round 6: a smooth flat band read as a steel plate)
  rc_ = 'dressed%d' % rnd.randrange(4); cw_, ch_ = CROP_M.get(rc_, (1.0, 1.0)); kk_ = [CELL_MEAN('render')[i] / max(1e-3, CELL_MEAN(rc_)[i]) for i in range(3)]
  with tinted(tuple(min(1.0, TINT[0][i] * 0.8 * kk_[i]) for i in range(3))):
    for (ra, rb) in ([(u0 + (u1 - u0) * k / max(1, round((u1 - u0) / 0.7)), u0 + (u1 - u0) * (k + 1) / max(1, round((u1 - u0) / 0.7))) for k in range(max(1, round((u1 - u0) / 0.7)))] if L0 else [(u0, u1)]):
      quad(TW, [pl.p(ra, z0, w1 + 0.003), pl.p(rb, z0, w1 + 0.003), pl.p(rb, ztop - nose, w1 + 0.003), pl.p(ra, ztop - nose, w1 + 0.003)], rc_,
           ((0, 0), (min(1, (rb - ra) / cw_), 0), (min(1, (rb - ra) / cw_), min(1, (ztop - nose - z0) / ch_)), (0, min(1, (ztop - nose - z0) / ch_))))
  # treads (round 5): laid stones of dressed, tooled stone (the dressed crops mapped at true scale), one stone per
  # 0.35-0.6 m with a dark dirt-filled joint between them, the walking line dished; the tint is rescaled so the stone keeps
  # this house's step albedo (smooth 'render' treads read as cardboard)
  ny = 2 if L0 and u1 - u0 < 3.0 else 1   # a long shop step: no dish (budget)
  def tread(a0, a1, cell, tint_, jt=False):
    cw, ch = CROP_M.get(cell, (1.0, 1.0)); ou_ = rnd.uniform(0, max(0.0, 1 - (a1 - a0) / cw)); ov_ = rnd.uniform(0, max(0.0, 1 - (w1 - w0) / ch))
    with tinted(tint_):
      for j in range(ny):
        def P(aa, jj):
          b = w0 + (w1 - w0 - nose) * jj / ny; mid = (aa - u0) / max(1e-3, u1 - u0)
          d_ = 0.0 if jt else dip * math.sin(math.pi * min(1.0, max(0.0, mid))) ** 2 * (math.sin(math.pi * jj / ny) if 0 < jj < ny else 0.0)
          return pl.p(aa, ztop - d_ - (0.004 if jt else 0.0), b), (min(1, ou_ + (aa - a0) / cw), min(1, ov_ + (b - w0) / ch))
        cs = [P(a0, j), P(a1, j), P(a1, j + 1), P(a0, j + 1)]
        flip = (pl.U.cross(pl.N)).z < 0
        uvs = [AT.uv(cell, c[1][0], c[1][1]) for c in cs]
        TW.face([c[0] for c in cs][::-1] if flip else [c[0] for c in cs], uvs[::-1] if flip else uvs)
  base = TINT[0]; ns_ = max(1, int(round((u1 - u0) / ((0.5 if u1 - u0 < 3.0 else 0.95) if L0 else 9.0)))); jw = 0.014
  cuts = [u0] + sorted(u0 + (u1 - u0) * (k + rnd.uniform(-0.18, 0.18)) / ns_ for k in range(1, ns_)) + [u1]
  for k in range(ns_):
    cell = 'dressed%d' % rnd.randrange(4)
    STEP_CELLS.add(cell)
    kk = [CELL_MEAN('render')[i] / max(1e-3, CELL_MEAN(cell)[i]) for i in range(3)]
    sh = rnd.uniform(0.9, 1.08)   # stone to stone
    a0 = cuts[k] + (jw / 2 if k else 0.0); a1 = cuts[k + 1] - (jw / 2 if k < ns_ - 1 else 0.0)
    tread(a0, a1, cell, tuple(min(1.0, base[i] * kk[i] * sh) for i in range(3)))
    if k < ns_ - 1: tread(a1, cuts[k + 1] + jw / 2, 'render', tuple(c * 0.4 for c in base), jt=True)   # dirt in the joint
  # rounded nosing: a chamfer from the tread edge down to the riser
  pts = [pl.p(u0, ztop - nose, w1), pl.p(u1, ztop - nose, w1), pl.p(u1, ztop, w1 - nose), pl.p(u0, ztop, w1 - nose)]
  n_ = (pts[1] - pts[0]).cross(pts[2] - pts[0])
  if n_.dot(pl.N + Vector((0, 0, 1))) < 0: pts = pts[::-1]
  quad(TW, pts, dc, ((0.1, 0.1), (0.1 + (u1 - u0) / su * 0.5, 0.1), (0.1 + (u1 - u0) / su * 0.5, 0.11), (0.1, 0.11)))
  # side triangles of the nosing
  for x, sg in ((u0, -1), (u1, 1)):
    tri = [pl.p(x, ztop - nose, w1), pl.p(x, ztop, w1 - nose), pl.p(x, ztop - nose, w1 - nose)]
    n_ = (tri[1] - tri[0]).cross(tri[2] - tri[0])
    if n_.dot(pl.U * sg) < 0: tri = tri[::-1]
    TW.face([tuple(p) for p in tri], [AT.uv(dc, 0.2, 0.2), AT.uv(dc, 0.21, 0.2), AT.uv(dc, 0.2, 0.21)])
  STEPWEAR[0] = False; MACRO[0] = mac0

# ---------------------------------------------------------------- shop front (town_house_c)
def shop_front():
  sp = S['shop']; pl = FP('front'); col = sp['col']; a, b = sp['u0'], sp['u1']; H_ = SHOP_H
  du, dw = sp['door_u'], sp['door_w']; d0, d1 = du - dw / 2 - 0.12, du + dw / 2 + 0.12   # recessed lobby
  rec = 0.75; wv = -0.12    # lobby depth, glazing line behind the face
  # painted timber (round 5: flat paint read as plastic): the weathered-plank scan under the paint colour, rescaled to it
  col_o = tuple(min(1.0, col[i] * CELL_MEAN('oak')[i] / max(1e-3, CELL_MEAN('oak')[i])) for i in range(3))
  with tinted(col_o):
    for x in (a, b):   # pilasters with plain capitals (consoles) carrying the fascia
      BOX(pl, x - 0.16 if x == a else x - 0.16, x + 0.16, ZST, H_ - 0.55, -0.02, 0.1, 'oak', skip=(0,))
      BOX(pl, x - 0.2, x + 0.2, H_ - 0.55, H_ - 0.4, -0.02, 0.16, 'oak')
    BOX(pl, a - 0.24, b + 0.24, H_ - 0.4, H_, -0.02, 0.18, 'oak')              # fascia (blank: no lettering)
    with tinted(tuple(c * 0.9 for c in col_o)): BOX(pl, a - 0.3, b + 0.3, H_, H_ + 0.08, -0.02, 0.28, 'oak')   # cornice
    with tinted((1, 1, 1)):
      q = lambda u_, v_, w_: tuple(pl.p(u_, v_, w_))
      HXb([q(a - 0.3, H_ + 0.08, 0.28), q(b + 0.3, H_ + 0.08, 0.28), q(b + 0.3, H_ + 0.08, -0.02), q(a - 0.3, H_ + 0.08, -0.02),
           q(a - 0.3, H_ + 0.1, 0.3), q(b + 0.3, H_ + 0.1, 0.3), q(b + 0.3, H_ + 0.2, -0.02), q(a - 0.3, H_ + 0.2, -0.02)], 'lead', skip=(0, 4))
    # display window: stall riser, sill, mullions, transom; glass in one plane
    xa, xb = a + 0.16, d0 - 0.03
    BOX(pl, xa, xb, ZST, 0.62, wv - 0.05, wv + 0.02, 'oak', skip=(0,))                        # stall riser
    for k in range(3):   # riser panels
      x0 = xa + 0.08 + (xb - xa - 0.16) * k / 3; x1 = xa + 0.08 + (xb - xa - 0.16) * (k + 1) / 3 - 0.08
      BOX(pl, x0, x1, 0.1, 0.52, wv + 0.02, wv + 0.035, 'oak', skip=(0, 1, 3, 5))
    BOX(pl, xa, xb, 0.62, 0.7, wv - 0.08, wv + 0.08, 'oak')                                    # sill
    BOX(pl, xa, xb, H_ - 0.46, H_ - 0.4, wv - 0.05, wv + 0.03, 'oak', skip=(3, 5))             # head
    BOX(pl, xa, xb, 2.08, 2.13, wv - 0.045, wv + 0.036, 'oak', skip=(3, 5))                    # transom (proud of the mullions)
    for k in range(1, 4):
      x = xa + (xb - xa) * k / 4; BOX(pl, x - 0.025, x + 0.025, 0.7, H_ - 0.46, wv - 0.04, wv + 0.03, 'oak', skip=(0, 1))
    GL.face([tuple(pl.p(xa, 0.7, wv)), tuple(pl.p(xb, 0.7, wv)), tuple(pl.p(xb, H_ - 0.46, wv)), tuple(pl.p(xa, H_ - 0.46, wv))], [AT.uv('winfar', 0.5, 0.5)] * 4)
    # right of the lobby: a narrow pane over a riser
    xc, xd = d1 + 0.03, b - 0.16
    if xd - xc > 0.1:
      BOX(pl, xc, xd, ZST, 0.62, wv - 0.05, wv + 0.02, 'oak', skip=(0,)); BOX(pl, xc, xd, 0.62, 0.7, wv - 0.08, wv + 0.08, 'oak')
      BOX(pl, xc, xd, H_ - 0.46, H_ - 0.4, wv - 0.05, wv + 0.03, 'oak', skip=(3, 5))
      GL.face([tuple(pl.p(xc, 0.7, wv)), tuple(pl.p(xd, 0.7, wv)), tuple(pl.p(xd, H_ - 0.46, wv)), tuple(pl.p(xc, H_ - 0.46, wv))], [AT.uv('winfar', 0.5, 0.5)] * 4)
    # lobby: panelled sides, a fanlight over the door
    for x, sg in ((d0, 1), (d1, -1)):
      BOX(pl, x - 0.03 if sg > 0 else x, x + 0.03 if sg < 0 else x + 0.0001 + 0.03, 0.0, H_ - 0.462, -rec, wv + 0.025, 'oak', skip=(0,))
    BOX(pl, d0, d1, H_ - 0.46, H_ - 0.4, -rec, wv + 0.03, 'oak', skip=(3, 5))
    # the shop door at the back of the lobby: frame, stop beads, a glazed transom light over it
    dh = 2.15; fa, fb = d0 + 0.03, d1 - 0.03
    BOX(pl, fa, fa + 0.06, 0.0, H_ - 0.462, -rec - 0.06, -rec + 0.06, 'oak', skip=(0, 1)); BOX(pl, fb - 0.06, fb, 0.0, H_ - 0.462, -rec - 0.06, -rec + 0.06, 'oak', skip=(0, 1))
    BOX(pl, fa + 0.06, fb - 0.06, dh, dh + 0.07, -rec - 0.06, -rec + 0.06, 'oak', skip=(3, 5))
    BOX(pl, fa + 0.06, fa + 0.1, 0.0, dh, -rec + 0.035, -rec + 0.055, 'oak', skip=(0, 1)); BOX(pl, fb - 0.1, fb - 0.06, 0.0, dh, -rec + 0.035, -rec + 0.055, 'oak', skip=(0, 1))
    GL.face([tuple(pl.p(fa + 0.06, dh + 0.07, -rec)), tuple(pl.p(fb - 0.06, dh + 0.07, -rec)), tuple(pl.p(fb - 0.06, H_ - 0.462, -rec)), tuple(pl.p(fa + 0.06, H_ - 0.462, -rec))], [AT.uv('winfar', 0.5, 0.5)] * 4)
  if L0:
    lwd = fb - fa - 0.12
    leaf('door', pl, fa + 0.06 + 0.045, -rec, lwd - 0.05, dh, col, style='glazed', iron=('brass_knob', None, None), enter=('use_enter', pl.p(du, 0.0, -0.2)))
  # lobby floor and soffit, the shop's inner frame at the door
  with tinted(tuple(min(1.0, c * 0.9 * CELL_MEAN('render')[i] / max(1e-3, CELL_MEAN('dressed2')[i])) for i, c in enumerate(STEP[ID]))):   # lobby floor: worn stone
    R(K.Plane(pl.p(0, 0.0, 0), pl.U, -pl.N), d0 + 0.03, d1 - 0.03, 0.0, T, 'dressed2', grid=(2.0, 2.0))   # worn dressed-stone threshold (round 6: it read as concrete)
  # (the lobby head block's underside is the soffit)
  # steps: one low stone step across the shop front
  with tinted(STEP[ID]): steps_block(pl, a - 0.2, b + 0.2, ZST, 0.0, 0.0, 0.32)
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
    with tinted(tuple(c * 0.85 for c in col)):   # roller box the blind winds into, under the fascia
      BOX(pl, a - 0.14, b + 0.14, aw0 - 0.07, aw0 + 0.12, 0.0, 0.25, 'paint', skip=(4,))
    with tinted((1, 1, 1)):
      for x in (a - 0.05, b + 0.05):   # folding arms: a strut from the pilaster and the scissor arm, an elbow knuckle
        K.tube(TW, AT, 'iron', tuple(pl.p(x, aw0 - 1.05, 0.0)), tuple(pl.p(x, aw0 - drop - 0.01, out - 0.02)), 0.028, n=6)
        el = pl.p(x, aw0 - 0.32, out * 0.5)
        K.tube(TW, AT, 'iron', tuple(pl.p(x, aw0 - 0.08, 0.25)), tuple(el), 0.026, n=6)
        K.tube(TW, AT, 'iron', tuple(el), tuple(pl.p(x, aw0 - drop - 0.01, out - 0.02)), 0.026, n=6)
        BOX(pl, x - 0.045, x + 0.045, aw0 - 1.12, aw0 - 0.98, 0.0, 0.05, 'iron', skip=(4,))
      K.tube(TW, AT, 'iron', tuple(pl.p(a - 0.12, aw0 - drop - 0.01, out - 0.02)), tuple(pl.p(b + 0.12, aw0 - drop - 0.01, out - 0.02)), 0.03, n=6)
  # the window display: a two-tier stand behind the glass, set out with goods (tins, jars, bolts of cloth, boxes)
  xa, xb = a + 0.26, d0 - 0.13
  with tinted((0.55, 0.42, 0.32)):
    BOX(pl, xa, xb, 0.0, 0.74, -1.05, -0.24, 'oak', skip=(0,))
    BOX(pl, xa, xb, 0.74, 1.06, -1.05, -0.62, 'oak', skip=(0,))
  if L0:
    # 1905 stock, muted and unbranded (no text): paper parcels tied with string, tins with plain paper bands, glass jars
    # with their contents, burlap sacks, bolts of cloth, a small crate; varied sizes, set out irregularly in two rows
    TINS = [(0.2, 0.27, 0.21), (0.36, 0.15, 0.11), (0.2, 0.23, 0.3), (0.12, 0.11, 0.1), (0.42, 0.34, 0.2)]
    FILL = [(0.55, 0.3, 0.1), (0.32, 0.2, 0.12), (0.62, 0.56, 0.4), (0.4, 0.12, 0.1), (0.45, 0.42, 0.3)]
    CLOTH = [(0.42, 0.3, 0.24), (0.3, 0.33, 0.38), (0.55, 0.5, 0.4), (0.34, 0.36, 0.28)]
    def tin(x, z, wc, r, hh):
      with tinted(rnd.choice(TINS)):
        K.lathe(TW, AT, 'lead', tuple(pl.p(x, z, wc)), [(r, 0.0), (r, hh), (r * 0.94, hh + 0.008), (0.0, hh + 0.008)], n=6, cap_bot=False)
      with tinted((0.62, 0.57, 0.45)):   # plain paper band, no print
        K.lathe(TW, AT, 'curtain', tuple(pl.p(x, z + hh * 0.3, wc)), [(r + 0.003, 0.0), (r + 0.003, hh * 0.4)], n=6, cap_bot=False, cap_top=False)
    def jar(x, z, wc, r, hh):
      with tinted(rnd.choice(FILL)):     # the contents (sweets, tea, rice, pickles) up to two thirds
        K.lathe(TW, AT, 'paint', tuple(pl.p(x, z, wc)), [(r - 0.006, 0.0), (r - 0.006, hh * 0.68), (0.0, hh * 0.68)], n=6, cap_bot=False)
      K.lathe(GL, AT, 'winfar', tuple(pl.p(x, z, wc)), [(r, 0.0), (r, hh * 0.85), (r * 0.7, hh), (0.0, hh)], n=6, cap_bot=False)
      with tinted((0.3, 0.27, 0.22)):
        K.lathe(TW, AT, 'iron', tuple(pl.p(x, z + hh, wc)), [(r * 0.72, 0.0), (r * 0.72, 0.02), (0.0, 0.02)], n=6, cap_bot=False)
    def parcel(x, z, wc, a_, d_, hh):
      with tinted(rnd.choice([(0.55, 0.44, 0.3), (0.5, 0.42, 0.33), (0.6, 0.52, 0.38)])):
        BOX(pl, x - a_ / 2, x + a_ / 2, z, z + hh, wc - d_ / 2, wc + d_ / 2, 'curtain', skip=(0,))
      with tinted((0.7, 0.64, 0.5)):     # string tied round it
        BOX(pl, x - 0.006, x + 0.006, z, z + hh + 0.003, wc - d_ / 2 - 0.003, wc + d_ / 2 + 0.003, 'paint', skip=(0,))
    def sack(x, z, wc, r, hh):
      with tinted((0.52, 0.43, 0.3)):
        K.lathe(TW, AT, 'curtain', tuple(pl.p(x, z, wc)), [(r * 0.9, 0.0), (r, hh * 0.35), (r * 0.92, hh * 0.8), (r * 0.7, hh * 0.92), (r * 0.76, hh), (0.0, hh * 0.97)], n=7, cap_bot=False)
    # front row (low tier): tins, jars and parcels, irregular
    x = xa + 0.1
    while x < xb - 0.25:
      k = rnd.random(); wc = rnd.uniform(-0.5, -0.4)
      if k < 0.35:
        r = rnd.uniform(0.04, 0.065); tin(x + r, 0.74, wc, r, rnd.uniform(0.09, 0.2))
        x += 2 * r
      elif k < 0.7: r = rnd.uniform(0.05, 0.075); jar(x + r, 0.74, wc, r, rnd.uniform(0.16, 0.26)); x += 2 * r
      else:
        a_ = rnd.uniform(0.16, 0.3); hh = rnd.uniform(0.08, 0.16); parcel(x + a_ / 2, 0.74, wc, a_, rnd.uniform(0.12, 0.2), hh)
        if rnd.random() < 0.5: parcel(x + a_ / 2 + 0.01, 0.74 + hh, wc, a_ * 0.7, 0.1, hh * 0.8)
        x += a_
      x += rnd.uniform(0.04, 0.18)
    # back row (high tier): sacks, bolts of cloth standing, a crate
    x = xa + 0.15
    while x < xb - 0.35:
      k = rnd.random(); wc = rnd.uniform(-0.86, -0.8)
      if k < 0.35: r = rnd.uniform(0.11, 0.15); sack(x + r, 1.06, wc, r, rnd.uniform(0.3, 0.42)); x += 2 * r
      elif k < 0.7:
        with tinted(rnd.choice(CLOTH)): K.tube(TW, AT, 'curtain', tuple(pl.p(x + 0.06, 1.06, wc)), tuple(pl.p(x + 0.06 + rnd.uniform(-0.04, 0.04), 1.06 + rnd.uniform(0.42, 0.6), wc + 0.05)), 0.055, n=6)
        x += 0.12
      else:
        a_ = rnd.uniform(0.3, 0.4)
        with tinted((0.55, 0.45, 0.34)): BOX(pl, x, x + a_, 1.06, 1.06 + rnd.uniform(0.2, 0.28), wc - 0.14, wc + 0.14, 'oak', skip=(0,))
        x += a_
      x += rnd.uniform(0.05, 0.15)
  # inside the shop: a counter and shelves on the back wall (seen through the glass)
  with tinted((0.8, 0.7, 0.6)):
    y_back = HD - T
    HXb(K.box8(-2.6, y_back - 2.4, 0.0, 0.6, y_back - 1.85, 0.95), 'oak', skip=(0,))
    for k in range(4):
      HXb(K.box8(-3.0, y_back - 0.32, 0.6 + k * 0.45, -0.75, y_back, 0.63 + k * 0.45), 'oak', skip=())
    # goods on the shelves, shelf by shelf: runs of like stock of different sizes, a few stacked, gaps where stock sold
    # (round 5: 14 even blocks read as a grid)
    if L0:
      ng = [0]
      for k in range(4):
        z = 0.63 + k * 0.45; x = -2.95 + rnd.uniform(0.0, 0.12)
        while x < -0.95 and ng[0] < 17:
          ng[0] += 1
          if rnd.random() < 0.22: x += rnd.uniform(0.15, 0.35); continue   # a gap
          wq = rnd.uniform(0.16, 0.34); hq = rnd.uniform(0.1, 0.3); dq = rnd.uniform(0.12, 0.22)
          with tinted(rnd.choice([(0.62, 0.5, 0.34), (0.24, 0.32, 0.25), (0.45, 0.2, 0.15), (0.6, 0.57, 0.46), (0.3, 0.33, 0.42)])):
            HXb(rot8(K.box8(x, y_back - 0.04 - dq, z, x + wq, y_back - 0.04, z + hq), rnd.uniform(-14, 14)), rnd.choice(['curtain', 'oak', 'lead']), skip=(0,))
            if hq < 0.18 and rnd.random() < 0.4: HXb(rot8(K.box8(x + 0.02, y_back - 0.04 - dq * 0.8, z + hq, x + wq * 0.8, y_back - 0.06, z + hq + rnd.uniform(0.06, 0.14)), rnd.uniform(-20, 20)), 'curtain', skip=(0,))
          x += wq + rnd.uniform(0.01, 0.08)

# ---------------------------------------------------------------- walls, plinth, quoins, ground room
def walls():
  zp = S['plinth']
  for face in FACES:
    pl = FP(face); holes = holes_for(face); ls = local_streaks(face); h_ = OTHER[face]
    for (z0b, z1b, cell, tint) in S['bands']:
      za = ZST if z0b is None else z0b; zb = ZE if z1b is None else z1b
      MACRO[0] = S.get('macro', 0.08) * (1.0 if cell in ('brick', 'rubble', 'rubble2') else 0.5)
      with tinted(tint):
        R(pl, -h_, h_, za, zb, cell, holes=holes, off=(0.37 * list(FACES).index(face), -za), local_u=ls, vb=[zp, ZST + 0.38, ZE - 1.2, ZE - 0.6] + list(S.get('string') or []),
          flip=0)   # round 6: NO mirrored tiles - a mirrored normal-map tile is lit from the opposite side in the game (the hard-edged checker)
      MACRO[0] = 0.0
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

def ghost_sign():
  """a faded painted advertisement on a blank side wall, weathered past reading: a thin skin 4 mm proud whose colour runs
  per vertex from the wall's own (at its edge, so no outline shows) to faded paint, eroded by noise; paler abstract
  shapes inside (no lettering). Fine grid so the fade is soft, not pixel-stepped."""
  g = S.get('ghost')
  if not g: return
  pl = FP(g['face']); cell, wt = band_at((g['z0'] + g['z1']) / 2)
  u0, u1, z0, z1 = g['u0'], g['u1'], g['z0'], g['z1']; hz = z1 - z0; wu = u1 - u0
  GHOST[0] = dict(face=g['face'], u0=u0, u1=u1, z0=z0, z1=z1, wall=wt, paint=g['col'], k=g.get('k', 0.6), border=g.get('border', 0.0),
                  shapes=[(u0 + 0.35, u0 + wu * 0.45, z0 + hz * 0.52, z1 - 0.35), (u0 + wu * 0.32, u1 - 0.4, z0 + 0.35, z0 + hz * 0.4)])
  MACRO[0] = 0.25
  za = next((ZST if a_ is None else a_) for (a_, b_, c_, t_) in S['bands'] if (a_ is None or z0 >= a_) and (b_ is None or z0 < b_))
  with tinted((1, 1, 1)): R(pl, u0, u1, z0, z1, cell, w=0.004, grid=g.get('grid', (0.45, 0.36)) if L0 else g.get('grid1', (6.0, 6.0)), off=(0.37 * list(FACES).index(g['face']), -za), flip=0)   # same tiling as the wall under it
  MACRO[0] = 0.0; GHOST[0] = None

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
  wt = (0.72, 0.6, 0.48) if not S.get('shop') else (1.0, 0.95, 0.8)
  rc = 'room' if not S.get('shop') else 'paint'   # the shop is a bright distempered room, lit from its big window
  with tinted(wt):
    for face in FACES:
      N = FACES[face]; U_in = Vector((0, 0, 1)).cross(-N)   # inner face, normal toward the room
      pl = K.Plane(N * (HALF[face] - T), U_in, (0, 0, 1)); h_ = OTHER[face] - T
      holes = []
      for (a, b, c, d) in holes_for(face):
        if c < z1: holes.append((-b, -a, max(0.0, c), min(z1, d)))
      R(pl, -h_, h_, 0.0, z1, rc, holes=holes, grid=(2.0, 2.0))
  with tinted((1.0, 1.0, 1.0) if not S.get('shop') else (0.95, 0.9, 0.82)):   # the shop: scrubbed pale boards (they light the room)
    R(K.Plane((0, 0, 0), (1, 0, 0), (0, 1, 0)), -ix, ix, -iy, iy, 'floor' if not S.get('shop') else 'oak', grid=(2.0, 2.0))
  with tinted((0.95, 0.92, 0.85)):
    R(K.Plane((0, 0, z1), (1, 0, 0), (0, -1, 0)), -ix, ix, -iy, iy, rc, grid=(3.0, 3.0))
  # a dado rail and skirting on the back wall, a fireplace on the left wall (so the room reads lived-in through the glass)
  with tinted((0.6, 0.45, 0.32)):
    cuts = sorted((-(hh[1]), -(hh[0])) for hh in holes_for('back') if hh[2] < 0.2)   # back face u runs along -x
    xs = [-ix] + [x for c in cuts for x in c] + [ix]
    for k in range(0, len(xs) - 1, 2):
      if xs[k + 1] - xs[k] > 0.05: HXb(K.box8(xs[k], iy - 0.02, 0.0, xs[k + 1], iy, 0.18), 'oak', skip=(0, 4))
  if not S.get('shop'):
    with tinted((0.42, 0.37, 0.33)):   # (it was 0.9: through the glass it read as a white slab)
      fx = -ix; HXb(K.box8(fx, -0.75, 0.0, fx + 0.32, 0.75, 1.1), 'ashlar', skip=(0, 5))
    with tinted((0.45, 0.33, 0.22)): HXb(K.box8(fx, -0.85, 1.1, fx + 0.4, 0.85, 1.16), 'oak', skip=(5,))   # mantel shelf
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
  gr = RF.get('grid', (1.0, 0.85)) if L0 else (6.0, 6.0)
  RANGES['slope'] = [len(TW.V), None]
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
  RANGES['slope'][1] = len(TW.V)
  # eaves: fascia board, soffit; gutters below
  with tinted(RF.get('barge', S['frame']) if RF.get('verge') == 'barge' else (0.409, 0.371, 0.334)):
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
    vcell = ('oak' if RF.get('barge') else 'paint') if RF.get('verge') == 'barge' else 'ashlar'
    with tinted(RF.get('barge', S['frame']) if vcell != 'ashlar' else (0.9, 0.9, 0.9)):
      for sx in (-1, 1):
        x = sx * (hx + vo); bd = (0.2 if RF.get('barge') else 0.26) if vcell != 'ashlar' else 0.2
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
  rt = (0.55, 0.56, 0.6) if RF.get('ridge') == 'stone' else ((1, 1, 1) if rcell == 'lead' else (0.75, 0.6, 0.55))
  with tinted(rt):
    if not hip:
      a, b = RX((-hx - vo - 0.02, 0, ZR - 0.02)), RX((hx + vo + 0.02, 0, ZR - 0.02))
      RANGES['ridge'] = [len(TW.V), None]; ridge_roll(a, b, RIDGE_R()); RANGES['ridge'][1] = len(TW.V)
    else:
      rx = hx - hd; RANGES['ridge'] = [len(TW.V), None]; ridge_roll(Vector((-rx, 0, ZR - 0.02)), Vector((rx, 0, ZR - 0.02)), 0.085 if rcell == 'pot' else 0.05); RANGES['ridge'][1] = len(TW.V)
      for sx in (-1, 1):
        for sy in (-1, 1):
          p0 = Vector((sx * (hx + ov), sy * (hd + ov), ze)); p1 = Vector((sx * rx, 0, ZR))
          ridge_roll(p0 + (p1 - p0).normalized() * 0.05, p1, 0.07 if rcell == 'pot' else 0.045, seg=1.2 if L0 else 4.0)
  gutters(ze, zs)

RANGES = {}
def RIDGE_R():
  """ridge capping radius: 'stone' = a raised dressed-stone ridge roll ~7 cm proud of the slates (round 5: a 3 cm lead
  roll read as a bare knife edge), clay = half-round ridge tiles, else a lead roll"""
  return 0.09 if RF.get('ridge') == 'stone' else (0.085 if RF['cover'] == 'tiles' else 0.05)
def ridge_roll(a, b, r, seg=None):
  # segmented on every roof (the sag field bends it with the slopes: one straight tube over a sagging slope shows sky)
  n = 6 if L0 else 4; segs = max(1, int(round((b - a).length / (seg or (0.6 if L0 else 1.5)))))
  for k in range(segs):
    p0 = a.lerp(b, k / segs); p1 = a.lerp(b, (k + 1) / segs)
    K.tube(TW, AT, 'ashlar' if RF.get('ridge') == 'stone' else ('lead' if not rcell_is_tile() else 'pot'), tuple(p0), tuple(p1), r, n=n, caps=(k in (0, segs - 1)))
def rcell_is_tile(): return RF['cover'] == 'tiles'

def gutters(ze, zs):
  if not L0 and not FACADE: return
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
        K.tube(TW, AT, 'iron', tuple(top), tuple(mid), 0.042, n=6 if L0 else 4)
        K.tube(TW, AT, 'iron', tuple(mid), tuple(bot), 0.042, n=6 if L0 else 4)
        K.tube(TW, AT, 'iron', tuple(bot), tuple(shoe), 0.042, n=6 if L0 else 4)
        zb = ZST + 0.6
        while L0 and zb < z - 0.6:   # pipe ears nailed to the wall
          c0 = RX((xe - 0.07, wall_y, zb)); c1 = RX((xe + 0.07, wall_y + sg * 0.1, zb + 0.06))
          HXb(K.box8(min(c0.x, c1.x), min(c0.y, c1.y), zb, max(c0.x, c1.x), max(c0.y, c1.y), zb + 0.05), 'iron')
          zb += 1.8

def ties():
  """wrought-iron tie plates (X-shaped pattress plates) where floor beams are tied through an exposed gable"""
  with tinted((0.55, 0.5, 0.46)):
    for (face, u, z) in S.get('ties', ()):
      pl = FP(face)
      BOX(pl, u - 0.2, u + 0.2, z - 0.025, z + 0.025, 0.0, 0.016, 'iron', skip=(4,))
      BOX(pl, u - 0.025, u + 0.025, z - 0.2, z + 0.2, 0.0, 0.014, 'iron', skip=(4,))

def chimneys():
  for ch in S.get('chimneys', []):
    x, y, w, d = ch['x'], ch['y'], ch['w'], ch['d']
    corners = [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]
    zlo = min(zroof(a, b) for a, b in corners); zhi = max(zroof(a, b) for a, b in corners)
    ztop = max(zhi, ZR) + ch['up']; cell = ch['cell']
    tint = (0.9, 0.88, 0.85) if cell == 'brick' else tuple(c * 0.78 for c in band_at(ZE)[1])   # stacks weather darker than the walls
    CHIM.append((x - w / 2, y - d / 2, x + w / 2, y + d / 2, ztop))
    with tinted(tint):
      zs_ = ztop - 0.85   # two lifts: the upper carries the soot gradient
      HXb(K.box8(x - w / 2, y - d / 2, zlo - 0.3, x + w / 2, y + d / 2, zs_), cell, skip=(0, 1))
      HXb(K.box8(x - w / 2, y - d / 2, zs_, x + w / 2, y + d / 2, ztop - 0.3), cell, skip=(0, 1))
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
      prnd = random.Random(SEED * 97 + len(CHIM) * 13 + k)   # its own stream: LOD0 and LOD1 get the same pots (no height pop)
      hgt = random.Random(SEED * 97 + len(CHIM) * 13).choice([0.45, 0.55, 0.62]) + prnd.uniform(-0.03, 0.03); r0 = 0.12; ps, pt = POTS[ID]   # one pot height per stack (round 5: an odd single tall pot)
      with tinted(tuple(c * prnd.uniform(0.9, 1.0) for c in pt)):
        if ps == 'tall':    # tall tapered pot with a plain rim
          hgt *= 1.35; prof = [(r0, 0.0), (r0 * 0.78, hgt * 0.9), (r0 * 0.88, hgt * 0.93), (r0 * 0.88, hgt), (r0 * 0.64, hgt)]
        elif ps == 'crown':  # waisted pot flaring to a crown top
          prof = [(r0 * 0.95, 0.0), (r0 * 0.74, hgt * 0.55), (r0 * 1.12, hgt * 0.93), (r0 * 1.12, hgt), (r0 * 0.72, hgt)]
        else:                # roll-top
          prof = [(r0, 0.0), (r0 * 0.92, hgt * 0.75), (r0 * 0.82, hgt * 0.86), (r0 * 0.98, hgt * 0.9), (r0 * 0.98, hgt), (r0 * 0.7, hgt)]
        if not L0: prof = [prof[0], (prof[-2][0], hgt), (prof[-1][0], hgt)]   # far: same height and top, one taper (budget)
        K.lathe(TW, AT, 'pot', (px, py, ztop), prof, n=7 if L0 else 4, cap_bot=False, cap_top=False)
        K.lathe(TW, AT, 'soot', (px, py, ztop + hgt), [(prof[-1][0], 0.0), (0.0, -0.05)], n=7 if L0 else 5, cap_bot=False, cap_top=False) if L0 else None
      with tinted(tuple(c * 0.8 for c in tint)):   # mortar flaunching round the pot
        if L0: K.lathe(TW, AT, 'ashlar', (px, py, ztop), [(r0 + 0.08, 0.0), (r0 + 0.01, 0.07)], n=7, cap_bot=False, cap_top=False)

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
    with tinted(tuple(c * 0.72 for c in S['frame'])):   # front: weathered painted boarding round the window
      R(pl, u - w / 2, u + w / 2, zb - 0.05, zw, 'oak', holes=[(u - dm['w'] / 2 + 0.14, u + dm['w'] / 2 - 0.14, zb + 0.2, zb + 0.2 + dm['h'] - 0.05)], grid=(2.0, 2.0))
      ws, wh = dm['w'] - 0.28, dm['h'] - 0.05
      reveal(pl, u - ws / 2, u + ws / 2, zb + 0.2, zb + 0.2 + wh, 0.0, -0.12, 'paint', S['frame'], sides=(1, 1, 1, 1))
      # front gable triangle over the eaves line
      Pl(pl, [(u - w / 2, zw), (u + w / 2, zw), (u, zr - 0.12)], 'oak', grid=(2.0, 2.0))
    with tinted((1.0, 0.98, 0.95)): BOX(pl, u - w / 2 - 0.04, u + w / 2 + 0.04, zb - 0.06, zb + 0.05, -0.08, 0.06, 'lead')
    sash_window(pl, u, zb + 0.2, ws, wh, 0.05, '2/2' if S['bars'] != '6/6' else '6/6', S['frame'])
    # cheeks: lead (slate roofs) or tile-hung (clay roofs)
    with tinted(RF['tint']):   # cheeks hung with the roof's own slates / tiles (round 5: a flat lead-grey panel)
      for sg in (-1, 1):
        x = u + sg * w / 2; pts = [Vector((x, yf, zb - 0.05)), Vector((x, ye + 0.05, zw)), Vector((x, yf, zw))]
        if sg < 0: pts = pts[::-1]
        n_ = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n_.x * sg < 0: pts = pts[::-1]
        cp = K.Plane((x, 0, 0), (0, -sg, 0) if sg > 0 else (0, 1, 0), (0, 0, 1))
        Pl(cp, [(cp.U.dot(Vector(p) - cp.O), Vector(p).z) for p in (pts if (cp.N.x * sg) > 0 else pts)], cover, grid=(0.5, 0.5) if cover == 'slate' else (2.0, 2.0))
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
    with tinted(tuple(min(1.0, c * 0.85) for c in S['frame'])):
      for sg in (-1, 1):   # bargeboards on the dormer gable: weathered painted timber, grain showing (not clean white)
        a = Vector((u + sg * (w / 2 + 0.1), yf - 0.12, zw)); b = Vector((u, yf - 0.12, zr))
        K.bar(TW, AT, 'oak', tuple(a + Vector((0, -0.003 * (sg > 0), -0.06))), tuple(b + Vector((0, -0.003 * (sg > 0), -0.06))), 0.04, 0.14, up=(0, 0, 1), rnd=rnd)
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
        with tinted(LOD1_WIN_TINT()): quad(TW, [pl.p(o['u'] - o['w'] / 2, o['zs'], 0.012), pl.p(o['u'] + o['w'] / 2, o['zs'], 0.012), pl.p(o['u'] + o['w'] / 2, o['zs'] + o['h'], 0.012), pl.p(o['u'] - o['w'] / 2, o['zs'] + o['h'], 0.012)], 'winfar', WINQ())
        with tinted((1, 1, 1)): BOX(pl, o['u'] - o['w'] / 2 - 0.1, o['u'] + o['w'] / 2 + 0.1, o['zs'] - 0.1, o['zs'], 0.0, 0.07, 'dressed', skip=(0, 4))
        if S.get('head') in ('lintel', 'keystone', 'architrave') and o['zs'] + o['h'] < ZE - 0.1:   # the stone head, as at LOD0
          with tinted((1, 1, 1)): BOX(pl, o['u'] - o['w'] / 2 - 0.12, o['u'] + o['w'] / 2 + 0.12, o['zs'] + o['h'], o['zs'] + o['h'] + 0.22, 0.0, 0.05, 'dressed', skip=(0, 4))
        if S.get('shutters') and o['storey'] > 0 and face in ('front', 'right'):
          with tinted(S['shutters']):
            for sg in (-1, 1):
              a_, b_ = sorted((o['u'] + sg * (o['w'] / 2 + 0.03), o['u'] + sg * (o['w'] + 0.03))); BOX(pl, a_, b_, o['zs'], o['zs'] + o['h'], 0.0, 0.035, 'paint', skip=(0, 4))
      else:
        # LOD0 door read off the LOD0 recipe: the leaf (style, colour on its cell), the frame and overlight in sash paint
        main_ = o['kind'] == 'door'; sty = dict(DOOR_DEF, **(S.get('door') or {}))['style'] if main_ else 'ledged'
        lcol = tuple(c * 0.7 for c in S['door_col']) if main_ else back_door_col()
        lcell = 'oak' if sty == 'ledged' else 'paint'; k_ = [CELL_MEAN(lcell)[i] / max(1e-3, CELL_MEAN('doorfar')[i]) for i in range(3)]
        ua, ub, hl = o['u'] - o['w'] / 2, o['u'] + o['w'] / 2, o['hh'] - o['fan'] - 0.06
        with tinted(LOD1_WIN_TINT() if max(S['frame']) > 0.7 else (0.86, 0.84, 0.8)):   # door case
          quad(TW, [pl.p(ua - 0.07, 0.0, 0.008), pl.p(ub + 0.07, 0.0, 0.008), pl.p(ub + 0.07, o['hh'], 0.008), pl.p(ua - 0.07, o['hh'], 0.008)], 'paint', ((0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)))
          if o['fan'] > 0: quad(TW, [pl.p(ua, hl + 0.05, 0.012), pl.p(ub, hl + 0.05, 0.012), pl.p(ub, o['hh'] - 0.03, 0.012), pl.p(ua, o['hh'] - 0.03, 0.012)], 'winfar', FANQ(dict(DOOR_DEF, **(S.get('door') or {}))['fan']))
        with tinted(tuple(min(1.0, lcol[i] * k_[i]) for i in range(3))):
          for (qa, qb) in (((ua, (ua + ub) / 2 - 0.01), ((ua + ub) / 2 + 0.01, ub)) if sty == 'double' else ((ua, ub),)):   # a pair of leaves
            quad(TW, [pl.p(qa, 0.0, 0.012), pl.p(qb, 0.0, 0.012), pl.p(qb, hl, 0.012), pl.p(qa, hl, 0.012)], 'doorfar', DOORQ(sty))
        ns = max(1, round(-ZST / 0.16)); sw = o['w'] / 2 + 0.35
        with tinted(STEP[ID]):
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
  for zc in S.get('string') or []:   # string courses (LOD0 has them; the LOD1 must too)
    with tinted((0.95, 0.94, 0.92)):
      for face in FACES:
        h_ = OTHER[face]; BOX(FP(face), -h_ - 0.07, h_ + 0.07, zc - 0.2, zc - 0.04, 0.0, 0.07, 'ashlar', skip=(4,))
  with tinted((0.3, 0.3, 0.3)):   # downpipes (a 4-sided strip), where LOD0 has them
    for sg in (-1, 1):
      xe = S.get('pipe_x', RHX - 0.3) * (1 if sg < 0 else -1); wy = sg * RHD
      a_, b_ = RX((xe - 0.045, wy, 0)), RX((xe + 0.045, wy + sg * 0.1, 0))
      HXb(K.box8(min(a_.x, b_.x), min(a_.y, b_.y), ZST + 0.05, max(a_.x, b_.x), max(a_.y, b_.y), ZE - 0.1), 'iron', skip=(0, 5))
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
        zq = [S['plinth'] + (ZE - 0.02 - S['plinth']) * k / 4 for k in range(5)]   # stacked: the vertex colours stay stone-coloured
        for k in range(4): HXb(K.box8(x0, y0, zq[k], x1, y1, zq[k + 1]), 'ashlar', skip=tuple(sk + ([1] if k < 3 else [])))
    if S.get('hood'):
      for o in OPEN:
        if o['kind'] != 'door': continue
        pl = FP(o['face']); hh = o['hh']; e = 0.07
        with tinted((0.95, 0.93, 0.9)):
          BOX(pl, o['u'] - o['w'] / 2 - e - 0.34, o['u'] + o['w'] / 2 + e + 0.34, hh + 0.12, hh + 0.36, 0.0, 0.42, 'ashlar', skip=(4,))
          for sg in (-1, 1):
            x = o['u'] + sg * (o['w'] / 2 + e + 0.13); BOX(pl, x - 0.1, x + 0.1, hh - 0.3, hh + 0.12, 0.0, 0.3, 'ashlar', skip=(4, 1))

FACADE = os.environ.get('FACADE')   # LOD1: <bake>.json from bake_facades.py (its png beside it)
def facade_mat(png):
  # the bake of painted render + painted joinery (unlit albedo, no light baked): glb_audit's white_ok class by name
  m = bpy.data.materials.new('house_facade_painted_plaster'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(png); nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
  bs.inputs['Roughness'].default_value = 0.85; bs.inputs['Metallic'].default_value = 0.0
  try: bs.inputs['Specular IOR Level'].default_value = 0.3
  except Exception: pass
  return m
FC = K.MB('house_facade', lambda p, n: (1, 1, 1))
def lod1_baked():
  """LOD1 from the LOD0 bake: each wall (and gable) is a few quads carrying the orthographic albedo render of the LOD0
  facade, so every colour and feature within 0.3 m of the wall matches LOD0 by construction. What stands further out
  stays 3D: steps, the shop awning, the door hood, gutters and downpipes (built from the atlas)."""
  B = json.load(open(FACADE)); SZ = B['size']
  for face in FACES:
    f = B['faces'][face]; x, y, w, h = f['rect']; pl = FP(face, 0.0); h_ = OTHER[face]
    def uv(u, z): return ((x + (u - f['u0']) / (f['u1'] - f['u0']) * w) / SZ, 1.0 - (y + (f['z1'] - z) / (f['z1'] - f['z0']) * h) / SZ)
    nc = max(1, int(round(2 * h_ / 1.5))); us = [-h_ + 2 * h_ * k / nc for k in range(nc + 1)]; zs = [ZST, ZST + 0.03, ZE - 0.5, ZE]   # a 3 cm foot row: grounded samples big quads at random, the foot keeps the outline on the ground
    for i in range(nc):
      for j in range(3):
        q = [(us[i], zs[j]), (us[i + 1], zs[j]), (us[i + 1], zs[j + 1]), (us[i], zs[j + 1])]
        FC.face([tuple(pl.p(a, b, 0.0)) for a, b in q], [uv(a, b) for a, b in q])
    if f['gable']:
      top = ZE + h_ * PITCH; q = [(-h_, ZE), (h_, ZE), (0.0, top)]
      FC.face([tuple(pl.p(a, b, 0.0)) for a, b in q], [uv(a, b) for a, b in q])
    for o in OPEN:   # the steps stand out from the wall: 3D, dressed stone
      if o['face'] != face or o['kind'] == 'win': continue
      ns = max(1, round(-ZST / 0.16)); sw = o['w'] / 2 + 0.35
      with tinted(STEP[ID]):
        for k in range(ns if o['kind'] == 'door' else 1): steps_block(pl, o['u'] - sw - 0.05 * k, o['u'] + sw + 0.05 * k, ZST, -k * (-ZST / ns), 0.36 * k, 0.36 * (k + 1) if o['kind'] == 'door' else 0.34)
  if S.get('shop'):   # the awning: segmented like LOD0 so the stripes match; its step
    sp = S['shop']; pl = FP('front'); a, b = sp['u0'] - 0.1, sp['u1'] + 0.1; aw0 = SHOP_H - 0.42
    with tinted(STEP[ID]): steps_block(pl, sp['u0'] - 0.2, sp['u1'] + 0.2, ZST, 0.0, 0.0, 0.32)
    with tinted(sp['awning']):
      # from the wall (the fascia is in the bake): a canvas starting 0.2 m out hung in the air
      p0a, p0b = pl.p(a, aw0 + 0.08, 0.0), pl.p(b, aw0 + 0.08, 0.0); p1a, p1b = pl.p(a, aw0 - 0.55, 1.55), pl.p(b, aw0 - 0.55, 1.55)
      for k in range(6):
        f0, f1 = k / 6, (k + 1) / 6; A0 = p0a.lerp(p0b, f0); A1 = p0a.lerp(p0b, f1); B0 = p1a.lerp(p1b, f0); B1 = p1a.lerp(p1b, f1)
        quad(TW, [B0, B1, A1, A0], 'canvas'); quad(TW, [A0 + Vector((0, 0, -0.006)), A1 + Vector((0, 0, -0.006)), B1 + Vector((0, 0, -0.006)), B0 + Vector((0, 0, -0.006))], 'canvas', ((0, 1), (1, 1), (1, 0), (0, 0)))
        V0, V1 = B0 + Vector((0, 0, -0.22)), B1 + Vector((0, 0, -0.22)); quad(TW, [V0, V1, B1, B0], 'canvas', ((0, 0), (1, 0), (1, 0.15), (0, 0.15)))
  if S.get('hood'):
    for o in OPEN:
      if o['kind'] != 'door': continue
      pl = FP(o['face']); hh = o['hh']; e = 0.07
      with tinted((0.95, 0.93, 0.9)):
        BOX(pl, o['u'] - o['w'] / 2 - e - 0.34, o['u'] + o['w'] / 2 + e + 0.34, hh + 0.12, hh + 0.36, 0.0, 0.42, 'ashlar', skip=(4,))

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
  bs.inputs['Base Color'].default_value = (0.05, 0.06, 0.065, 1.0); bs.inputs['Roughness'].default_value = 0.5; bs.inputs['Metallic'].default_value = 0.0
  bs.inputs['Alpha'].default_value = 0.16
  try: bs.inputs['Specular IOR Level'].default_value = 0.06; bs.inputs['IOR'].default_value = 1.45   # old crown glass, dull: no blown sky panes
  except Exception: pass
  try: m.surface_render_method = 'BLENDED'
  except Exception: m.blend_method = 'BLEND'
  return m

# ---------------------------------------------------------------- build
_CM = {}
def CELL_MEAN(cell):
  if cell in _CM: return _CM[cell]
  _CM[cell] = _cell_mean(cell); return _CM[cell]
def _cell_mean(cell):
  """linear mean base colour of an atlas cell (from the 1024 atlas png), for the albedo record the gate checks"""
  from PIL import Image
  import numpy as np
  im = np.asarray(Image.open(os.path.join(ATL, 'house_atlas_1024_d.png')).convert('RGB')).astype(np.float32) / 255.0
  u0, v0, u1, v1 = AT.c[cell]['uv'] if hasattr(AT, 'c') else json.load(open(CELLS))['cells'][cell]['uv']
  H_, W_ = im.shape[:2]; px = im[int(v0 * H_):int(v1 * H_), int(u0 * W_):int(u1 * W_)].reshape(-1, 3)
  lin = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
  return [float(x) for x in lin.mean(0)]
bpy.ops.wm.read_factory_settings(use_empty=True)
MAT = make_mat(int(os.environ.get('HOUSE_TEX', '2048')) if L0 else 1024); GMAT = make_glass()
root = bpy.data.objects.new(ID if L0 else ID + '_lod1', None); bpy.context.scene.collection.objects.link(root)
collect()
BUDGET = {}
def step(fn):
  t0 = TW.tris(); fn(); BUDGET[fn.__name__] = TW.tris() - t0
if L0:
  step(dormers) if S.get('dormers') else None
  step(walls); step(ghost_sign); step(ties) if S.get('ties') else None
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
      with tinted(tuple(c * 0.72 for c in S['frame'])):   # weathered boarding, as LOD0 (round 6: it was a white box at LOD1)
        pl = K.Plane((0, yf, 0), (1, 0, 0), (0, 0, 1)); R(pl, u - w / 2, u + w / 2, zb - 0.05, zw, 'oak', grid=(4.0, 4.0)); Pl(pl, [(u - w / 2, zw), (u + w / 2, zw), (u, zr)], 'oak')
      with tinted(S['frame']):   # the painted sash round the lights and its cross bars, as LOD0 (round 7: lod_match, b's dormer read dark)
        xa, xb, za, zb_ = u - w / 2 + 0.1, u + w / 2 - 0.1, zb + 0.15, zb + 0.22 + dm['h']
        quad(TW, [pl.p(xa, za, 0.008), pl.p(xb, za, 0.008), pl.p(xb, zb_, 0.008), pl.p(xa, zb_, 0.008)], 'paint', ((0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)))
      with tinted(LOD1_WIN_TINT()):
        quad(TW, [pl.p(u - w / 2 + 0.17, zb + 0.22, 0.012), pl.p(u + w / 2 - 0.17, zb + 0.22, 0.012), pl.p(u + w / 2 - 0.17, zb + 0.15 + dm['h'], 0.012), pl.p(u - w / 2 + 0.17, zb + 0.15 + dm['h'], 0.012)], 'winfar', WINQ())
      with tinted(S['frame']):
        zm = zb + 0.185 + dm['h'] / 2; quad(TW, [pl.p(xa, zm - 0.025, 0.016), pl.p(xb, zm - 0.025, 0.016), pl.p(xb, zm + 0.025, 0.016), pl.p(xa, zm + 0.025, 0.016)], 'paint', ((0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)))
        quad(TW, [pl.p(u - 0.025, za, 0.016), pl.p(u + 0.025, za, 0.016), pl.p(u + 0.025, zb_, 0.016), pl.p(u - 0.025, zb_, 0.016)], 'paint', ((0.1, 0.1), (0.2, 0.1), (0.2, 0.3), (0.1, 0.3)))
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
  if FACADE: step(lod1_baked); step(roof); step(chimneys)
  else: step(lod1); step(ghost_sign); step(roof); step(chimneys)
bpy.context.view_layer.update()
def sag_roof(mb):
  """old roofs settle: the ridge dips between the gables (zero at the gable / hip ends and at the wall tops), with a faint
  unevenness; a smooth field of position, so every part above the eaves (stacks, dormers, ridge) moves together"""
  sg_ = RF.get('sag', 0.0)
  if not sg_: return
  out = []
  for v in mb.V:
    x, y, z = v
    if z <= ZE - 0.5 + 1e-4: out.append(v); continue
    lx = y if GABLE_FRONT else x
    a = max(0.0, math.cos(0.5 * math.pi * min(1.0, abs(lx) / RHX)))
    # the wall heads settle a little too (the eaves line dips ~35 % of the ridge), the ridge most, with a wobble along it
    hgt = 0.35 * smooth((z - (ZE - 0.5)) / 0.5) if z < ZE else 0.35 + 0.65 * min(1.0, (z - ZE) / max(0.3, ZR - ZE))
    wob = 0.18 * noise.noise(Vector((lx * 0.9, 0.0, SEED))) + (0.12 * noise.noise(Vector((lx * 4.0, 1.0, SEED))) if z > ZR - 0.3 else 0.0)
    dz = -sg_ * a * hgt * (1.0 + wob)
    out.append((x, y, z + dz))
  mb.V[:] = out
def ridge_sag_measured():
  """how far the ridge top at mid-span sits below its as-designed line (ZR plus the ridge roll), from the final vertices
  (stacks excluded); the gate reads it"""
  rr = RIDGE_R()
  pts = [v[2] for v in TW.V if abs(v[0] if GABLE_FRONT else v[1]) < 0.15 and abs(v[1] if GABLE_FRONT else v[0]) < 0.2 * RHX and ZR - 0.5 < v[2] < ZR + 0.2
         and all(not (c_[0] - 0.3 < v[0] < c_[2] + 0.3 and c_[1] - 0.3 < v[1] < c_[3] + 0.3) for c_ in CHIM)]
  return round(ZR - 0.02 + rr - max(pts), 3) if pts else 0.0
if L0 or True: sag_roof(TW); sag_roof(GL); sag_roof(FC)
RIDGE_SAG = ridge_sag_measured()
def ridge_gap_measured():
  """largest open gap between the ridge cap's underside and the slope tops below it: both read from the final vertices
  as piecewise-linear lines along the ridge (cap: lowest point of each ring; slopes: the ridge-line vertices), sampled
  every 5 cm (a straight cap over a sagging slope opens a gap mid-span)"""
  if 'ridge' not in RANGES or 'slope' not in RANGES: return None
  rv = TW.V[RANGES['ridge'][0]:RANGES['ridge'][1]]; sv = TW.V[RANGES['slope'][0]:RANGES['slope'][1]]
  al = (lambda v: v[1]) if GABLE_FRONT else (lambda v: v[0]); cr = (lambda v: v[0]) if GABLE_FRONT else (lambda v: v[1])
  def line(vs):
    g = {}
    for v in vs: k = round(al(v), 2); g[k] = min(g.get(k, 9e9), v[2]) if vs is rv else max(g.get(k, -9e9), v[2])
    return sorted(g.items())
  def at(L, x):
    for (x0, z0), (x1, z1) in zip(L, L[1:]):
      if x0 <= x <= x1: return z0 + (z1 - z0) * (x - x0) / max(1e-6, x1 - x0)
    return None
  T_ = line(rv); S_ = line([v for v in sv if abs(cr(v)) < 0.01])
  if len(T_) < 2 or len(S_) < 2: return None
  d = []; x = max(T_[0][0], S_[0][0])
  while x <= min(T_[-1][0], S_[-1][0]):
    zt, zs_ = at(T_, x), at(S_, x)
    if zt is not None and zs_ is not None: d.append(zt - zs_)
    x += 0.05
  if not d: return None
  # gap: the cap's underside above the slope apex anywhere (open sky); drift: how much that seating changes along the span
  # (a straight cap over a sagging slope drifts by the whole sag even while its thick tube still hides the apex)
  return round(max(0.0, max(d)), 4), round(max(d) - min(d), 4)
RIDGE_GAP, RIDGE_DRIFT = ridge_gap_measured() or (None, None)
objs = [K.to_blender(TW, MAT, parent=root)]
if GL.F: objs.append(K.to_blender(GL, GMAT, parent=root, colors=False))
if FC.F: objs.append(K.to_blender(FC, facade_mat(os.path.splitext(FACADE)[0] + '.png'), parent=root))   # white COLOR_0 (renderers that multiply it)
for o in list(bpy.context.scene.objects):
  if o.type == 'EMPTY' and o.parent is None and o != root: o.parent = root
tris = TW.tris() + GL.tris() + FC.tris()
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
      'door': {k: (v if not isinstance(v, tuple) else list(v)) for k, v in dict(DOOR_DEF, **(S.get('door') or {})).items()}, 'windows': S['bars'], 'sill': S.get('sill', 'stone'), 'head': S.get('head'),
      'roof_sag_m': RF.get('sag', 0.0), 'ridge_sag_measured_m': RIDGE_SAG, 'ridge_cap_gap_m': RIDGE_GAP, 'ridge_cap_drift_m': RIDGE_DRIFT,
      'placement_rules': S.get('placement_rules', []),
      'albedo': {'step_tint': list(STEP[ID]), 'pot_tint': list(POTS[ID][1]), 'pot_shape': POTS[ID][0], 'sash': list(S['frame']),
                 'step_lin': [round(STEP[ID][i] * CELL_MEAN('render')[i], 3) for i in range(3)], 'pot_lin': [round(POTS[ID][1][i] * CELL_MEAN('pot')[i], 3) for i in range(3)]},
      'glass_specular': 0.12, 'glass_roughness': 0.5,
      'lod1_bake': LOD1_BAKE_RECORD(), 'step_cells': sorted(STEP_CELLS), 'render_tile_lowfreq_std': RENDER_LOWFREQ(),
      'weathering': {'windows': sum(1 for o in OPEN if o['kind'] == 'win'), 'sill_streaks': sum(1 for o in OPEN if o['kind'] == 'win' and any(st[0] == o['face'] and st[1] <= o['u'] - o['w'] / 2 and st[2] >= o['u'] + o['w'] / 2 for st in STAINS)),
                     'stains': len(STAINS), 'sooted_stacks': len(CHIM), 'stacks': len(S.get('chimneys', [])), 'roof_moss': RF.get('moss', 0.0), 'algae_north': True},
      'shop': ({'see_through_back_windows': sum(1 for o in OPEN if o['face'] == 'back' and o['kind'] == 'win' and o['storey'] == 0)} if S.get('shop') else None),
      'tris': tris, 'atlas': 'house_atlas (town/house_atlas.py), shared by town_house_a..f; %d px' % (MAT.node_tree.nodes['Image Texture'].image.size[0]),
      'material': 'one shared house atlas (Poly Haven CC0: rustic_stone_wall, medieval_red_brick, plaster_grey_04, roof_slates_03, clay_roof_tiles_02, medieval_blocks_03, weathered_planks, painted_plaster_wall, rusty_metal_02) + window_glass',
      'made_by': 'tools/pipes/buildings/town/town_house.py', 'lod_level': LOD}
root['tw'] = json.dumps(tw)
if L0:   # facade frames for the LOD1 bake (bake_facades.py)
  fr = {}
  for face in FACES:
    N = FACES[face]; h_ = OTHER[face]; gab = (GABLE_FRONT and face in ('front', 'back')) or (RF['kind'] == 'gable' and face in ('left', 'right'))
    fr[face] = {'N': list(N), 'U': list(Vector((0, 0, 1)).cross(N)), 'half': HALF[face], 'u0': -h_ - 0.12, 'u1': h_ + 0.12,
                'z0': ZST - 0.02, 'z1': (ZE + h_ * PITCH + 0.12) if gab else ZE + 0.25, 'gable': gab, 'depth': 2 * HALF[face]}
  json.dump({'id': ID, 'faces': fr}, open(os.path.splitext(OUT)[0] + '_frames.json', 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO', export_extras=True, export_vertex_color='ACTIVE', export_yup=True)
print('HOUSE_DONE', ID, OUT, 'LOD', LOD, 'tris', tris, json.dumps(BUDGET), 'wall', TW.tris(), 'glass', GL.tris())
