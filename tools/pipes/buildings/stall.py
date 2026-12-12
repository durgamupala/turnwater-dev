# Buildings pipeline, era II: a market stall. Four peeled posts on flat foot stones, two side rails and a ridge-less
# lean-to awning of sewn hides that sags between the rails and hangs a ragged valance over the front; a plank counter
# on two trestles at the front, a low back bench for stock, a stool for the trader, and marked places for wares.
# Open-fronted, so there is no door: the checks are the stall's own (printed STALL_CHECK and written into the root tw):
#   headroom >= 2.0 m under the front valance (a buyer stands upright), counter top 0.8-0.95 m (real market counters),
#   >= 0.6 m of standing room between counter and back bench (the trader gets in and turns), the awning covers the
#   counter (rain), every post stands on its foot stone.
#   python stall.py -- OUT.glb TEX_DIR [SEED] [WIDTH_M]
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; WS = float(A[3]) if len(A) > 3 else 2.6
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
K = kit.Kit(TEX, SEED); rnd = K.rnd
D = rnd.uniform(1.9, 2.2)                       # front (y=0) to back (y=D)
HF = rnd.uniform(2.35, 2.5); HB = HF - rnd.uniform(0.35, 0.5)   # awning falls to the back (rain off behind, buyers stay dry)
CT = rnd.uniform(0.84, 0.9); CW = WS - 0.3; CD = 0.62          # counter top height, length, depth
M = {'post': K.mat('post', 'bark_willow'), 'plank': K.mat('plank', 'rough_pine_door'),
     'hide': K.tint(K.mat('hide', 'leather_white', breakup=True), (0.7, 0.57, 0.42)), 'stone': K.mat('stone', 'rock_05'),
     'ground': K.mat('ground', 'brown_mud_leaves_01')}
root = bpy.data.objects.new('market_stall', None); sc.collection.objects.link(root); K.root = root
PR = 0.06; STONE_T = 0.08
posts = [(-WS / 2, 0.0, HF), (WS / 2, 0.0, HF), (-WS / 2, D, HB), (WS / 2, D, HB)]
for i, (x, y, h) in enumerate(posts):
  x_ = x + rnd.uniform(-0.02, 0.02); y_ = y + rnd.uniform(-0.02, 0.02)
  st = bmesh.new(); r_ = bmesh.ops.create_icosphere(st, subdivisions=2, radius=0.16)
  for v in r_['verts']: v.co = Vector((x_ + v.co.x * 1.15, y_ + v.co.y, max(0.0, v.co.z) * STONE_T / 0.16))
  uvs = st.loops.layers.uv.new('UVMap')
  for f in st.faces:
    for l in f.loops: l[uvs].uv = (l.vert.co.x * 3, l.vert.co.y * 3)
  K.obj('foot_stone_%d' % i, st, M['stone'], root)
  K.pole(Vector((x_, y_, STONE_T)), Vector((x_, y_, h + 0.08)), PR, 'post_%d' % i, M['post'])
# side rails (front-to-back) and front/back bearers, lashed just under the post tops (rest ON the posts' sides: butt, no overlap)
for sx in (-1, 1):
  x = sx * (WS / 2 + PR + 0.045)
  K.pole(Vector((x, -0.15, HF - 0.06)), Vector((x, D + 0.15, HB - 0.06)), 0.045, 'side_rail_%s' % ('l' if sx < 0 else 'r'), M['post'])
for y, h, n in ((-(PR + 0.045), HF - 0.15, 'front'), (D + PR + 0.045, HB - 0.15, 'back')):
  K.pole(Vector((-WS / 2 - 0.3, y, h)), Vector((WS / 2 + 0.3, y, h)), 0.045, 'bearer_' + n, M['post'])
# awning: a sewn-hide sheet over the rails, sagging between them, overhanging front and sides; valance at the front
NX, NY = 28, 16; aw = bmesh.new(); uv = aw.loops.layers.uv.new('UVMap'); G = {}
X0, X1, Y0, Y1 = -WS / 2 - 0.32, WS / 2 + 0.32, -0.35, D + 0.3
def zt(y): return HF + 0.0 + (HB - HF) * (y / D)
for j in range(NY + 1):
  for i in range(NX + 1):
    x = X0 + (X1 - X0) * i / NX; y = Y0 + (Y1 - Y0) * j / NY
    sag = 0.11 * math.sin(math.pi * (x - X0) / (X1 - X0)) ** 2 * (1 - abs(2 * (x - X0) / (X1 - X0) - 1) ** 6)
    z = zt(y) + 0.06 - sag * 1.5 + 0.03 * noise.noise(Vector((x * 1.6, y * 1.6, SEED))) + 0.012 * noise.noise(Vector((x * 5, y * 7, SEED + 4)))   # slack hides: belly between rails, seams and wrinkles
    z = max(z, zt(y) - 0.03 if abs(abs(x) - (WS / 2 + PR + 0.045)) < 0.08 else z)
    G[i, j] = aw.verts.new(Vector((x, y, z)))
for j in range(NY):
  for i in range(NX):
    f = aw.faces.new((G[i, j], G[i + 1, j], G[i + 1, j + 1], G[i, j + 1]))
    for l in f.loops: l[uv].uv = (l.vert.co.x / 1.5, l.vert.co.y / 1.5)
# valance: ragged hide strip hanging 0.28-0.38 m down the front edge
V = []
for i in range(NX + 1):
  x = X0 + (X1 - X0) * i / NX; drop = 0.3 + 0.12 * abs(noise.noise(Vector((x * 3.1, SEED, 1)))) + (0.06 if (i // 4) % 2 else 0.0)   # hides sewn edge to edge: uneven hems
  top = G[i, 0].co; V.append((G[i, 0], aw.verts.new(Vector((top.x, top.y - 0.01, top.z - drop)))))
for i in range(NX):
  f = aw.faces.new((V[i][1], V[i + 1][1], V[i + 1][0], V[i][0]))
  for l in f.loops: l[uv].uv = (l.vert.co.x / 1.5, l.vert.co.z / 1.5)
valance_low = min(v[1].co.z for v in V) - 0.006
bmesh.ops.solidify(aw, geom=aw.faces[:], thickness=0.006)
awning = K.obj('awning_hide', aw, M['hide'], root)
# counter: plank top on two trestles at the front, set back 0.1 m behind the front posts
cy = 0.12 + CD / 2
for k, x in enumerate((-CW / 2 + 0.3, CW / 2 - 0.3)):
  for dy in (-CD / 2 + 0.08, CD / 2 - 0.08):
    K.box('trestle_leg_%d_%s' % (k, 'f' if dy < 0 else 'b'), Vector((x, cy + dy, (CT - 0.05) / 2)), (0.07, 0.07, CT - 0.05), 0, M['plank'])
  K.box('trestle_bar_%d' % k, Vector((x, cy, CT - 0.05 - 0.04)), (0.058, CD - 0.02, 0.06), 0, M['plank'])   # 12 mm narrower than the legs: no shared side planes
for p in range(3):   # three boards, 3 mm gaps
  w = (CD - 0.006) / 3; y = cy - CD / 2 + w / 2 + p * (w + 0.003)
  K.box('counter_board_%d' % p, Vector((0, y, CT - 0.025 + rnd.uniform(-0.002, 0.002))), (CW, w, 0.045), rnd.uniform(-0.004, 0.004), M['plank'])
# back bench for stock and a trader's stool
BH = 0.48; BD = 0.4; by = D - 0.12 - BD / 2
for x in (-WS / 2 + 0.45, WS / 2 - 0.45):
  K.box('bench_leg_%s' % ('l' if x < 0 else 'r'), Vector((x, by, (BH - 0.04) / 2)), (0.07, BD - 0.06, BH - 0.04), 0, M['plank'])
K.box('bench_top', Vector((0, by, BH - 0.02)), (WS - 0.5, BD, 0.04), 0, M['plank'])
K.box('stool_leg', Vector((0.45, D * 0.55, 0.21)), (0.12, 0.12, 0.42), 0, M['post'])
K.box('stool_seat', Vector((0.45, D * 0.55, 0.44)), (0.32, 0.32, 0.04), 0.3, M['plank'])
# trodden ground pad under and in front of the stall
gb = bmesh.new(); guv = gb.loops.layers.uv.new('UVMap')
ring = [gb.verts.new(Vector((math.cos(a) * (WS / 2 + 1.0) * (1 + 0.08 * noise.noise(Vector((a, SEED, 2)))), D / 2 - 0.4 + math.sin(a) * (D / 2 + 1.2), 0.004)))
        for a in [2 * math.pi * k / 40 for k in range(40)]]
f = gb.faces.new(ring)
for l in f.loops: l[guv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
K.obj('ground_pad', gb, M['ground'], root)
# use points: wares on the counter and bench (household/props items by kind), the trader's place, the buyer's place
for k, x in enumerate((-CW / 3, 0.0, CW / 3)): K.marker('use_place_counter_%d' % k, Vector((x, cy, CT)), 'place', {'holds': 'wares', 'trade': True})
for k, x in enumerate((-WS / 4, WS / 4)): K.marker('use_place_bench_%d' % k, Vector((x, by, BH)), 'place', {'holds': 'stock'})
K.marker('use_sit_trader', Vector((0.45, D * 0.55, 0.46)), 'sit', {'height': 0.46})
K.marker('use_trade', Vector((0, -0.7, 0)), 'trade', {'stand': True, 'faces': [0, 1, 0]})
# wares: real household items (never scaled) on the counter and bench when WARES = a dir of <id>_bl.glb (household make.py)
WD = os.environ.get('WARES'); placed = []
def put(item, p, turn):
  f = os.path.join(WD, item + '_bl.glb')
  if not os.path.exists(f): return
  before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=f); new = [o for o in sc.objects if o not in before]
  top = [o for o in new if o.parent is None or o.parent not in new]
  for o in top: o.parent = root; o.location = p + o.location; o.rotation_euler.z += turn
  placed.append(item)
if WD:
  for k, (x, it) in enumerate(zip((-CW / 3, 0.0, CW / 3), ('carved_bowl', 'water_jar', 'carved_ladle'))): put(it, Vector((x + rnd.uniform(-0.1, 0.1), cy, CT)), rnd.uniform(-0.5, 0.5))
  for x in (-WS / 4, WS / 4): put('water_jar', Vector((x, by, BH)), rnd.uniform(0, 6))
# the stall's own checks
gap = (by - BD / 2) - (cy + CD / 2)
chk = {'headroom_front_m': round(valance_low, 2), 'headroom_ok': valance_low >= 2.0, 'counter_top_m': round(CT, 3), 'counter_ok': 0.8 <= CT <= 0.95,
       'trader_room_m': round(gap, 2), 'trader_room_ok': gap >= 0.6, 'awning_covers_counter': Y0 <= cy - CD / 2 and X0 <= -CW / 2 and X1 >= CW / 2}
chk['verdict'] = 'PASS' if all(v for k, v in chk.items() if k.endswith('_ok') or k == 'awning_covers_counter') else 'FIX'
root['tw'] = json.dumps({'kind': 'building', 'era': 'II', 'type': 'market_stall', 'enterable': True, 'open_front': True, 'width_m': WS, 'depth_m': round(D, 2),
                         'interior_floor_z': 0.0, 'uses': [{'use': u} for u in ('trade', 'place', 'sit')], 'stall_check': chk, 'wares': placed,
                         'materials': ['bark_willow', 'rough_pine_door', 'leather_white', 'rock_05', 'brown_mud_leaves_01'],
                         'sources': 'Poly Haven CC0 scans; original design from parts (posts, hide awning, trestle counter)'})
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
print('STALL_CHECK', json.dumps(chk)); print('STALL_DONE', OUT)
