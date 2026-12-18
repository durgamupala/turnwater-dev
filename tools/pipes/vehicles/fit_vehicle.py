# Vehicles pipeline, fit gate (Blender): the model must work as the vehicle it is, measured, not judged by eye.
#   blender -b -P fit_vehicle.py -- MODEL_BL.glb ITEM.json OUT_DIR      (USE_JSON env: use points from forms.py)
# Orientation: length along x, up along z (a boat open side up: it must hold water; a travois with its crossing high).
# Measured on a voxel grid (BVH nearest + normal sign): size, solid volume -> mass from the wood's density, centre of mass.
# Boats: the hull envelope (wood + the space inside it below the rim it would spill over, priority flood) gives the
# displaced volume at every waterline -> draft with the spec payload aboard and the freeboard left (>= spec), and the
# empty draft. Travois: the dragged ends must touch the ground and the crossing must sit at a person's hand/hip height.
# Writes physics/function/use extras on the root (like invent/fit_body.py) and fit.json {fit: {verdict, issues, ...}}.
import bpy, sys, os, json, math, heapq, mathutils
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, ITEM, OUT = a[0], a[1], a[2]
it = json.load(open(ITEM)); F = it['fit']; E = it['engine']; os.makedirs(OUT, exist_ok=True); bb = F['bbox_m']
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
lods = sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: o.name)
for o in lods:
  mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.select_all(action='DESELECT')
for o in lods: o.select_set(True)
bpy.context.view_layer.objects.active = lods[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o.type != 'MESH': bpy.data.objects.remove(o)
L0 = next((o for o in lods if o.name.endswith('LOD0') and '_mv_' not in o.name), lods[0])
# opening panels (ID_mv_<panel>_LOD<i>, props/lod.py) are their own nodes; every measure is of the whole vehicle with
# them shut, so LOD0 is measured as one joined copy (not exported) and the panels' hinges follow every turn()
PANELS = [o for o in lods if '_mv_' in o.name]
MVJ = json.load(open(os.path.join(os.path.dirname(SRC), 'movers.json'))) if PANELS and os.path.exists(os.path.join(os.path.dirname(SRC), 'movers.json')) else []
ACC = mathutils.Matrix.Identity(4)
if PANELS:
  _OPEN = set(x for x in os.environ.get('FIT_OPEN', '').split(',') if x)   # measure with these panels left open (gone from the joined copy): a door left open floods the house (stability fault test)
  _j = [L0] + [o for o in PANELS if o.name.endswith('LOD0') and o.name.split('_mv_', 1)[1].rsplit('_LOD', 1)[0] not in _OPEN]; _c = []
  for o in _j: c_ = o.copy(); c_.data = o.data.copy(); bpy.context.scene.collection.objects.link(c_); _c.append(c_)
  bpy.ops.object.select_all(action='DESELECT')
  for c_ in _c: c_.select_set(True)
  bpy.context.view_layer.objects.active = _c[0]; bpy.ops.object.join(); L0 = bpy.context.view_layer.objects.active; L0.name = 'measure_LOD0'

def ext_now():
  V = [v.co.copy() for v in L0.data.vertices]
  lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)])
  return V, lo, hi, hi - lo
def turn(M):
  global ACC
  for o in lods + ([L0] if L0 not in lods else []): o.data.transform(M); o.data.update()
  ACC = M @ ACC

# length to x, up to z: the spec says which extent is which (sorted), so map the model's axes onto them
V, lo, hi, ext = ext_now()
want = sorted(range(3), key=lambda k: -bb[k]); have = sorted(range(3), key=lambda k: -ext[k])
near_ = have[0] == want[0] and abs(math.log(max(1e-6, ext[2] / max(1e-6, ext[1])) / (bb[2] / bb[1]))) < math.log(1.25)   # width ~ height (motorcar 1.68 x 1.70): the build frame is already right; sorting would lay it on its side
if have != want and not near_ and F['form'] != 'assembly':   # an invention build rests as gravity leaves it (assembly.py _rest): never stand it back up to the engine box
  P = mathutils.Matrix(((0,) * 3,) * 3)
  for w_, h_ in zip(want, have): P[w_][h_] = 1.0
  if P.determinant() < 0: P[want[2]][have[2]] = -1.0   # a proper rotation, not a mirror
  turn(P.to_4x4()); V, lo, hi, ext = ext_now(); print('AXES', have, '->', want)
s = sum(bb[k] / ext[k] for k in range(3)) / 3   # uniform scale to the spec's size (hand-made, so a mean)
if F['form'] == 'assembly': s = 1.0   # an invention build is already in metres, part by part: never rescale it to the engine's first-placement box
turn(mathutils.Matrix.Translation((bb[0] / 2, bb[1] / 2, 0)) @ mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-mathutils.Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
V, lo, hi, ext = ext_now(); size = list(ext)
_PL = 0.0
if F['form'] == 'assembly':   # a planted post stands in the ground: its buried foot goes below z = 0
  _aj_ = (os.environ.get('USE_JSON') or '')[:-len('.use.json')] + '.assembly.json'
  _PL = float(json.load(open(_aj_)).get('planted_m', 0) or 0) if os.path.exists(_aj_) else 0.0
  if _PL > 0: turn(mathutils.Matrix.Translation((0, 0, -_PL))); V, lo, hi, ext = ext_now()

def grid():
  dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(L0, dg)
  step = max(0.008, max(size) / 220); n = [max(1, int(math.ceil(x / step))) for x in size]
  sol = [[[False] * n[2] for _ in range(n[1])] for _ in range(n[0])]
  for i in range(n[0]):
    for j in range(n[1]):
      for k in range(n[2]):
        p = mathutils.Vector(((i + .5) * step, (j + .5) * step, (k + .5) * step)); h = tree.find_nearest(p)
        if h[0] is not None and (h[0] - p).dot(h[1]) > 0: sol[i][j][k] = True
  return step, n, sol
def ray_columns(step, n):
  """thin-shell hulls (planks thinner than the voxel step leak in the voxel test): per column cast rays down and take the
  first and last wood hit as top and bottom (same units as columns())"""
  dg = bpy.context.evaluated_depsgraph_get(); tree = BVHTree.FromObject(L0, dg); D = mathutils.Vector((0, 0, -1))
  bot = [[None] * n[1] for _ in range(n[0])]; top = [[0] * n[1] for _ in range(n[0])]
  for i in range(n[0]):
    for j in range(n[1]):
      o = mathutils.Vector(((i + .5) * step, (j + .5) * step, n[2] * step + 1.0)); hits = []
      while True:
        h = tree.ray_cast(o, D)
        if h[0] is None: break
        hits.append(h[0].z); o = h[0] + D * 1e-4
        if len(hits) > 40: break
      if hits: top[i][j] = int(math.ceil(max(hits) / step)); bot[i][j] = max(0, int(math.floor(min(hits) / step)))
  return bot, top
def columns(step, n, sol):
  """per column: lowest wood, highest wood, and the level water would stand to (priority flood over the tops)"""
  bot = [[None] * n[1] for _ in range(n[0])]; top = [[0] * n[1] for _ in range(n[0])]
  for i in range(n[0]):
    for j in range(n[1]):
      ks = [k for k in range(n[2]) if sol[i][j][k]]
      if ks: bot[i][j] = ks[0]; top[i][j] = ks[-1] + 1
  if F['form'] in ('plankboat',): bot, top = ray_columns(step, n)
  INF = 10 ** 9; lev = [[INF] * n[1] for _ in range(n[0])]; pq = []
  for i in range(n[0]):
    for j in range(n[1]):
      if i in (0, n[0] - 1) or j in (0, n[1] - 1) or bot[i][j] is None: lev[i][j] = top[i][j]; heapq.heappush(pq, (top[i][j], i, j))
  while pq:
    l, i, j = heapq.heappop(pq)
    if l > lev[i][j]: continue
    for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
      u, v = i + di, j + dj
      if 0 <= u < n[0] and 0 <= v < n[1]:
        nl = max(l, top[u][v])
        if nl < lev[u][v]: lev[u][v] = nl; heapq.heappush(pq, (nl, u, v))
  return bot, top, lev

step, n, sol = grid(); bot, top, lev = columns(step, n, sol)
kind = E.get('kind', F['form'])
held = sum(max(0, lev[i][j] - top[i][j]) for i in range(n[0]) for j in range(n[1]) if bot[i][j] is not None)
if kind == 'boat' and F['form'] in ('dugout', 'plankboat') and not F.get('steam') and held * step ** 3 < 0.01:   # holds nothing: it is upside down
  turn(mathutils.Matrix.Translation((0, bb[1], bb[2])) @ mathutils.Matrix.Rotation(math.pi, 4, 'X')); V, lo, hi, ext = ext_now()
  step, n, sol = grid(); bot, top, lev = columns(step, n, sol); print('FLIPPED_OPEN_SIDE_UP')
if F['form'] == 'travois':   # the crossing (where the poles come together) is the high end
  def spread(sel): return (max(v.y for v in sel) - min(v.y for v in sel)) if sel else 0
  zs = sorted(V, key=lambda v: v.z); low = zs[:max(1, len(zs) // 20)]; high = zs[-max(1, len(zs) // 20):]
  if spread(high) > spread(low):
    turn(mathutils.Matrix.Translation((0, bb[1], bb[2])) @ mathutils.Matrix.Rotation(math.pi, 4, 'X')); V, lo, hi, ext = ext_now()
    step, n, sol = grid(); bot, top, lev = columns(step, n, sol); print('FLIPPED_CROSSING_UP')
size = list(ext)
rho = F.get('density') or list(E['materials'].values())[0]['density']
solid = sum(sol[i][j][k] for i in range(n[0]) for j in range(n[1]) for k in range(n[2]))
vol = solid * step ** 3
if F['form'] in ('travois', 'raft', 'sledge', 'cart', 'plankboat', 'bicycle', 'motorcar', 'glider', 'biplane', 'hatchback', 'lightjet', 'bus', 'motorcycle', 'cargoship', 'cruiseship', 'steamtug', 'truck', 'mobilecrane', 'coach', 'locomotive', 'packsaddle', 'goodsvan', 'carriage', 'roller', 'lifeboat', 'helicopter', 'balloon', 'speedboat', 'propplane', 'submersible', 'airliner'):
  # built from many separate closed parts (poles, logs, lashings) that overlap at the joints: the voxel inside/outside
  # sign test makes false inside pockets there (travois read 42 kg for ~16 kg of poles). Sum each loose part's own
  # closed volume instead (overlaps at lashings are a few cm3).
  import bmesh
  bm = bmesh.new(); bm.from_mesh(L0.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
  bm.faces.ensure_lookup_table(); seen = set(); pv = 0.0; pcen = mathutils.Vector(); nclosed = nopen = 0; vopen = 0.0
  SHELL = F.get('shell_kg_m2', 0.0); SHELL_MIN = F.get('shell_min_m3', 0.03); shell_kg = 0.0; nshell = 0
  for f0 in bm.faces:
    if f0.index in seen: continue
    st_ = [f0]; comp = []
    while st_:
      f = st_.pop()
      if f.index in seen: continue
      seen.add(f.index); comp.append(f)
      for e in f.edges:
        for g in e.link_faces:
          if g.index not in seen: st_.append(g)
    closed = all(len(e.link_faces) == 2 for f in comp for e in f.edges)
    o = comp[0].verts[0].co; v6 = 0.0; c6 = mathutils.Vector()
    for f in comp:   # signed volume by fan tetrahedra from a point on the part itself (and its centroid, for the centre of mass)
      vs_ = [v.co for v in f.verts]
      for t in range(1, len(vs_) - 1):
        d6 = (vs_[0] - o).dot((vs_[t] - o).cross(vs_[t + 1] - o)); v6 += d6; c6 += d6 * (o + vs_[0] + vs_[t] + vs_[t + 1]) / 4
    if SHELL and (abs(v6) / 6 > SHELL_MIN or (not closed and sum(f.calc_area() for f in comp) > 4.0)):   # skins weigh by area, closed or cut open (a body shell after its door/arch cuts)   # a covered frame (doped-linen wing, tail): mass by skin area, not solid volume
      shell_kg += sum(f.calc_area() for f in comp) * SHELL; nclosed += 1; nshell += 1
    elif closed:
      pv += abs(v6) / 6; nclosed += 1
      if abs(v6) > 1e-12: pcen += (abs(v6) / 6) * (c6 / v6)
    else:
      nopen += 1; vopen += abs(v6) / 6
      if os.environ.get('FIT_DEBUG'): cs_ = [v.co for f in comp for v in f.verts]; print('OPEN_PART faces %d bbox %s..%s' % (len(comp), [round(min(c[k] for c in cs_), 2) for k in range(3)], [round(max(c[k] for c in cs_), 2) for k in range(3)]))
  bm.free(); print('PARTS closed %d open %d (open parts %.4f m3 not counted)' % (nclosed, nopen, vopen))
  if nclosed and vopen < 0.2 * max(pv, 1e-6) + (0.05 if nshell else 0): vol = pv   # else keep the voxel count
  else: shell_kg = 0.0
  if nshell: print('SHELL parts %d %.1f kg by skin area' % (nshell, shell_kg))
else: shell_kg = 0.0
mass = vol * rho + shell_kg + sum(x['kg'] for x in F.get('extra_kg', []))   # parts inside that are not modelled (an engine under a cowling), named in the spec
mom = mathutils.Vector()
for i in range(n[0]):
  for j in range(n[1]):
    for k in range(n[2]):
      if sol[i][j][k]: mom += mathutils.Vector(((i + .5) * step, (j + .5) * step, (k + .5) * step))
com = mom / max(1, solid)
if 'pcen' in dir() and pv > 0 and vol == pv: com = pcen / pv   # parts' own volume centroid (thin walls the voxel grid misses still weigh)
_ex = [x for x in F.get('extra_kg', []) if x.get('at')]   # named heavy items placed in the spec (engines, ballast): they pull the centre of mass
if _ex:
  _mb = mass - sum(x['kg'] for x in F.get('extra_kg', []))
  com = (com * _mb + sum((mathutils.Vector([lo[k] + x['at'][k] * size[k] for k in range(3)]) * x['kg'] for x in _ex), mathutils.Vector())) / (_mb + sum(x['kg'] for x in _ex))
T = F['tol']; issues = []; notes = []; func = {}
_ASMF = F['form'] == 'assembly'
_AJ0 = (os.environ.get('USE_JSON') or '')[:-len('.use.json')] + '.assembly.json'
if _ASMF and os.path.exists(_AJ0):   # mass = the build's own bill of materials (each part's volume x its material density), not one density
  mass = json.load(open(_AJ0))['mass_kg']; notes.append('mass from the build BOM (per-material densities)')
for k, n_ in enumerate('xyz'):
  if _ASMF and abs(size[k] / bb[k] - 1) > T['size']: notes.append('size %s %.3f vs engine first placement %.3f m (re-placed by the build check)' % (n_, size[k], bb[k])); continue
  if abs(size[k] / bb[k] - 1) > T['size']: issues.append('size %s %.3f vs spec %.3f m' % (n_, size[k], bb[k]))
if abs(mass / F['mass_kg'] - 1) > T['mass']: issues.append('mass %.1f kg vs spec %.1f kg' % (mass, F['mass_kg']))
if kind == 'boat':
  occ = [(i, j) for i in range(n[0]) for j in range(n[1]) if bot[i][j] is not None]
  envtop = {c: max(top[c[0]][c[1]], lev[c[0]][c[1]]) for c in occ}
  def disp(h):   # m3 of hull envelope below waterline h (m)
    hk = h / step; return sum(max(0.0, min(hk, envtop[c]) - bot[c[0]][c[1]]) for c in occ) * step ** 3
  def draft(load):
    a_, b_ = 0.0, size[2]
    if disp(b_) * 1000 < load: return None
    for _ in range(40):
      m_ = (a_ + b_) / 2
      if disp(m_) * 1000 < load: a_ = m_
      else: b_ = m_
    return b_
  rim = sorted(envtop[c] for c in occ if envtop[c] > 0)
  gun = rim[len(rim) // 10] * step if F['form'] in ('dugout', 'plankboat') else sorted(top[c[0]][c[1]] for c in occ)[len(occ) // 2] * step   # dugout gunwale (low 10 %) / raft deck (median log top)
  if F['form'] in ('cargoship', 'cruiseship', 'steamtug'):   # a decked ship: the deck at the side over the middle half of the length (low quarter: hatch coamings, cranes and the house stand above it)
    jc = sum(c[1] for c in occ) / len(occ); jw = max(c[1] for c in occ) - min(c[1] for c in occ)
    side = sorted(top[c[0]][c[1]] for c in occ if 0.25 * n[0] <= c[0] <= 0.75 * n[0] and abs(c[1] - jc) > 0.4 * jw)
    if side: gun = side[len(side) // 4] * step
  d0 = draft(mass); d1 = draft(mass + F['payload_kg']); cap = disp(gun) * 1000 - mass
  func = {'how': 'floats', 'draft_empty_m': round(d0, 3) if d0 else None, 'draft_loaded_m': round(d1, 3) if d1 else None,
          'payload_kg': F['payload_kg'], 'gunwale_m': round(gun, 3), 'freeboard_m': round(gun - d1, 3) if d1 else None, 'capacity_kg': round(cap, 1),
          'held_l': round(held * step ** 3 * 1000, 1)}
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from waterline import boot_issues as _bi
  issues += _bi(None if F.get('boot_z') is None else F['boot_z'] - F.get('keel_z', 0.0), d0, d1)   # bottom paint (boot_z is in craft z; keel_z = craft z of the lowest point, e.g. a drive leg) must end in the light-to-load band (vehicles/waterline.py)
  if d1 is None or gun - d1 < F.get('freeboard_m', 0.08): issues.append('freeboard %s m with %d kg aboard (need %.2f)' % (func['freeboard_m'], F['payload_kg'], F.get('freeboard_m', 0.08)))
  if F.get('stability'):   # floats upright / rights itself from any heel (vehicles/stability.py), measured on the built envelope
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stability as _ST, numpy as _np
    _tris = []
    for p_ in L0.data.polygons:
      vs_ = [tuple(L0.data.vertices[i_].co) for i_ in p_.vertices]
      for t_ in range(1, len(vs_) - 1): _tris.append((vs_[0], vs_[t_], vs_[t_ + 1]))
    _SC = F['stability']; _pa = _SC.get('payload_at')
    srep, siss = _ST.check(_tris, tuple(lo), tuple(hi), tuple(com), mass, _SC, payload_kg=F['payload_kg'] if _pa else 0.0,
                           payload_at=[lo[k] + _pa[k] * size[k] for k in range(3)] if _pa else None,
                           weights=[(x['name'], [lo[k] + x['at'][k] * size[k] for k in range(3)]) for x in F.get('extra_kg', []) if x.get('at')])
    func['stability'] = srep; issues += ['stability ' + i_ for i_ in siss]; print('STABILITY', json.dumps(srep)[:600], siss)
elif F['form'] == 'travois':
  zs = sorted(V, key=lambda v: v.z); tail = [v for v in V if v.z < lo.z + 0.03]
  apex = max(V, key=lambda v: v.z)
  func = {'how': 'dragged', 'crossing_height_m': round(apex.z, 3), 'ground_points': len(tail), 'payload_kg': F['payload_kg'],
          'drag_angle_deg': round(math.degrees(math.atan2(apex.z, size[0])), 1)}
  if not (0.85 <= apex.z <= 1.45): issues.append('crossing at %.2f m: a person pulls at 0.85-1.45 m' % apex.z)
  if abs(sum(v.x for v in tail) / max(1, len(tail)) - apex.x) < size[0] * 0.6: issues.append('dragged ends are not at the far end from the crossing')
elif F['form'] == 'sledge':
  # runners must bear on the ground along most of the length, the front must ride up (it climbs over snow, roots and
  # stones instead of digging in), and the deck must sit clear of the ground
  gx = sorted(v.x for v in V if v.z < lo.z + 0.02); run_ = (gx[-1] - gx[0]) / size[0] if gx else 0.0
  front = max([max(V, key=lambda v: v.z if v.x > lo.x + 0.75 * size[0] else -1), max(V, key=lambda v: v.z if v.x < lo.x + 0.25 * size[0] else -1)], key=lambda v: v.z)   # either end: the axis mapping may turn it
  decks = sorted(v.z for v in V if lo.x + 0.3 * size[0] < v.x < lo.x + 0.6 * size[0]); deck = decks[-1] if decks else 0
  func = {'how': 'dragged', 'runner_contact_share': round(run_, 3), 'front_rise_m': round(front.z - lo.z, 3), 'deck_m': round(deck, 3), 'payload_kg': F['payload_kg']}
  if run_ < 0.55: issues.append('runners touch the ground over %.0f%% of the length (need 55%%)' % (run_ * 100))
  if front.z - lo.z < 0.18: issues.append('front rises %.2f m: it digs in (need 0.18 m)' % (front.z - lo.z))
  if not (0.15 <= deck <= 0.5): issues.append('deck at %.2f m (0.15-0.5)' % deck)
elif F['form'] == 'roller':
  # stands on its three rolls only: the front roll across the middle, a driving roll each side behind
  g = [v for v in V if v.z < lo.z + 0.01]; cx_, cy_ = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
  fr = [v for v in g if v.x > cx_]; rl = [v for v in g if v.x < cx_ and v.y > cy_ + 0.3]; rr_ = [v for v in g if v.x < cx_ and v.y < cy_ - 0.3]
  func = {'how': 'driven', 'front_contact_w_m': round(max(v.y for v in fr) - min(v.y for v in fr), 3) if fr else 0, 'rear_contacts': [len(rl) > 0, len(rr_) > 0], 'payload_kg': F['payload_kg']}
  if not fr or not rl or not rr_: issues.append('not on its three rolls (front %d, rear left %d, rear right %d ground points)' % (len(fr), len(rl), len(rr_)))
  if fr and abs((max(v.y for v in fr) + min(v.y for v in fr)) / 2 - cy_) > 0.1: issues.append('front roll off the centre line')
elif F['form'] == 'packsaddle':
  # kept on its rack: rack legs (and nothing else) on the ground, the two panniers hung clear of it at one height and
  # evenly either side of the crest (an uneven pack slips and galls the animal), the crest at a pack animal's back height
  _uj = os.environ.get('USE_JSON'); _ld = [u for u in json.load(open(_uj)) if u['kind'] == 'load'] if _uj and os.path.exists(_uj) else []
  g = [v for v in V if v.z < lo.z + 0.01]; crest = max(V, key=lambda v: v.z if abs(v.y - (lo.y + hi.y) / 2) < 0.02 and abs(v.x - (lo.x + hi.x) / 2) < 0.1 else -1)
  pz = [u['frac'][2] * size[2] for u in _ld]; py = [u['frac'][1] * size[1] - size[1] / 2 for u in _ld]
  func = {'how': 'carried', 'payload_kg': F['payload_kg'], 'panniers': len(_ld), 'pannier_y_m': [round(y_, 3) for y_ in py], 'crest_m': round(crest.z - lo.z, 3), 'ground_points': len(g)}
  if len(_ld) != 2 or py[0] * py[1] >= 0: issues.append('needs one pannier each side of the crest (%d load points)' % len(_ld))
  elif abs(abs(py[0]) - abs(py[1])) > 0.03 or abs(pz[0] - pz[1]) > 0.03: issues.append('panniers hang unevenly (%.2f / %.2f m out, %.2f / %.2f m up)' % (abs(py[0]), abs(py[1]), pz[0], pz[1]))
  if any(v.z < lo.z + 0.05 and abs(v.y - (lo.y + hi.y) / 2) > 0.42 for v in V): issues.append('a pannier rests on the ground: it must hang from the bucks')
elif F['form'] == 'cart':
  # stands on its two wheels only (pole held up at the yoke when hitched), the yoke at an ox's neck, both wheels down
  g = [v for v in V if v.z < lo.z + 0.02]; gxs = [v.x for v in g]; gys = [v.y for v in g]
  ends = [max(V, key=lambda v: v.z if v.x > lo.x + 0.85 * size[0] else -1), max(V, key=lambda v: v.z if v.x < lo.x + 0.15 * size[0] else -1)]
  hitch = max(ends, key=lambda v: v.z)
  func = {'how': 'rolls', 'ground_x_spread_m': round(max(gxs) - min(gxs), 3) if g else None,
          'wheels_down': bool(g) and min(gys) < lo.y + 0.25 * size[1] and max(gys) > hi.y - 0.25 * size[1], 'hitch_m': round(hitch.z - lo.z, 3), 'payload_kg': F['payload_kg']}
  if not g or max(gxs) - min(gxs) > 0.35: issues.append('something besides the wheels touches the ground (ground contact spans %.2f m along the cart)' % (func['ground_x_spread_m'] or -1))
  if not func['wheels_down']: issues.append('not both wheels on the ground')
  if not (0.85 <= hitch.z - lo.z <= 1.35): issues.append('yoke at %.2f m: an ox neck is 0.85-1.35 m' % (hitch.z - lo.z))
elif F['form'] == 'bicycle':
  # parked: two tyres plus at most a side-stand foot touch, saddle at a rider's height
  g = [v for v in V if v.z < lo.z + 0.01]; gxs = sorted(v.x for v in g)
  clusters = 0; prev = None
  for x in gxs:
    if prev is None or x - prev > 0.2: clusters += 1
    prev = x
  sad = max(V, key=lambda v: v.z if lo.x + 0.2 * size[0] < v.x < lo.x + 0.55 * size[0] else -1)
  func = {'how': 'ridden', 'ground_contacts': clusters, 'saddle_m': round(sad.z - lo.z, 3), 'payload_kg': F['payload_kg']}
  if clusters not in (2, 3) or (gxs and gxs[-1] - gxs[0] < 0.6 * size[0]): issues.append('%d ground contacts spanning %.2f m: two tyres (and a stand foot) must touch' % (clusters, (gxs[-1] - gxs[0]) if gxs else 0))
  if not (0.78 <= sad.z - lo.z <= 1.05): issues.append('saddle at %.2f m: an adult rides at 0.78-1.05 m' % (sad.z - lo.z))
elif F['form'] == 'motorcycle':
  # parked on its side stand: two tyres and the stand foot touch, nothing else; the rider's seat (the 'ride' use point)
  # at a height a grown rider can put a foot down from
  g = [v for v in V if v.z < lo.z + 0.01]; gxs = sorted(v.x for v in g)
  clusters = 0; prev = None
  for x in gxs:
    if prev is None or x - prev > 0.15: clusters += 1
    prev = x
  _uj = os.environ.get('USE_JSON'); _ride = [u for u in json.load(open(_uj)) if u['kind'] == 'ride'] if _uj and os.path.exists(_uj) else []
  sad_z = _ride[0]['frac'][2] * size[2] if _ride else None; zlo_, zhi_ = F.get('saddle_z', [0.68, 0.86])
  func = {'how': 'ridden', 'ground_contacts': clusters, 'saddle_m': round(sad_z, 3) if sad_z is not None else None, 'payload_kg': F['payload_kg']}
  if clusters != 3 or (gxs and gxs[-1] - gxs[0] < 0.6 * size[0]): issues.append('%d ground contacts spanning %.2f m: two tyres and the stand foot must touch' % (clusters, (gxs[-1] - gxs[0]) if gxs else 0))
  if sad_z is None: issues.append('no ride use point to measure the seat from')
  elif not (zlo_ <= sad_z <= zhi_): issues.append('seat at %.2f m: a rider sits at %.2f-%.2f m' % (sad_z, zlo_, zhi_))
elif F['form'] in ('motorcar', 'hatchback', 'bus', 'truck', 'mobilecrane', 'coach', 'locomotive', 'goodsvan', 'carriage'):
  # four tyres touch (one per corner) and nothing else; a seated driver's eye sits where a person can see over the bonnet
  g = [v for v in V if v.z < lo.z + 0.01]; cx_, cy_ = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
  quads = {(v.x > cx_, v.y > cy_) for v in g}
  gx = sorted(v.x for v in g); gaps = [b_ - a_ for a_, b_ in zip(gx, gx[1:])]
  func = {'how': 'driven', 'ground_corners': len(quads), 'wheelbase_m': round(max(gaps) + 0.0, 3) if gaps else None, 'payload_kg': F['payload_kg']}
  if len(quads) != 4: issues.append('%d of 4 corners touch the ground' % len(quads))
  if F['form'] in ('goodsvan', 'carriage'): func['how'] = 'hauled'   # a rail wagon: drawn by a locomotive
  low = [v for v in V if v.z < lo.z + F.get('clearance_min', 0.2) and min(abs(v.x - x_) for x_ in gx[::max(1, len(gx) // 40)]) > 0.5 and abs(v.y - cy_) < 0.4] if g else []
  if low and min(v.z for v in low) - lo.z < F.get('clearance_min', 0.2) - 0.0: issues.append('ground clearance under %.2f m mid-chassis' % (min(v.z for v in low) - lo.z))
elif F['form'] == 'balloon':
  # lighter than air: the gas inside the built envelope (rasterised + flooded like a boat's hull, vehicles/stability.py)
  # times the density difference with air must carry the balloon, its crew and ballast
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stability as _ST
  _tris = []
  for p_ in L0.data.polygons:
    vs_ = [tuple(L0.data.vertices[i_].co) for i_ in p_.vertices]
    for t_ in range(1, len(vs_) - 1): _tris.append((vs_[0], vs_[t_], vs_[t_ + 1]))
  _pts, _w, _env = _ST.envelope_points(_tris, tuple(lo), tuple(hi), F.get('lift_step_m', 0.12))
  gas_m3 = float(_w.sum()) * F.get('lift_step_m', 0.12) ** 3; rho_air = F.get('air_density', 1.205); rho_gas = F['gas_density']
  lift = gas_m3 * (rho_air - rho_gas); spare = lift - mass - F['payload_kg']   # the measured mass, not the spec's
  func = {'how': 'floats_in_air', 'gas': F.get('gas', 'coal gas'), 'envelope_m3': round(gas_m3, 1), 'lift_kg': round(lift, 1), 'spare_kg': round(spare, 1),
          'payload_kg': F['payload_kg'], 'altitude_m': 0}
  if spare <= 0: issues.append('the gas lifts %.0f kg: %.0f kg short of the balloon, crew and ballast' % (lift, -spare))
elif F['form'] == 'helicopter':
  # parked on both skids (each bearing along its length), the main rotor's tips high enough to walk under, disc loading
  # (all-up mass over the rotor disc) in the range light helicopters fly at
  g = [v for v in V if v.z < lo.z + 0.01]; cy_ = (lo.y + hi.y) / 2; R_ = F['rotor_r']
  span_ = {s_: (max(v.x for v in g if (v.y > cy_) == s_) - min(v.x for v in g if (v.y > cy_) == s_)) if any((v.y > cy_) == s_ for v in g) else 0.0 for s_ in (False, True)}
  mr_ = [o for o in PANELS if 'main_rotor' in o.name and o.name.endswith('LOD0')]
  tip_ = (min(v.co.z for o in mr_ for v in o.data.vertices) - lo.z) if mr_ else None
  load = (F['mass_kg'] + F['payload_kg']) / (math.pi * R_ * R_)
  func = {'how': 'flies', 'rests_on': 'skids', 'skid_bearing_m': [round(span_[False], 2), round(span_[True], 2)], 'rotor_r_m': R_, 'disc_loading_kg_m2': round(load, 1),
          'rotor_tip_clear_m': round(tip_, 3) if tip_ is not None else None, 'payload_kg': F['payload_kg']}
  if min(span_.values()) < 1.5: issues.append('skids bear on the ground over %.2f / %.2f m: both must bear along their length' % (span_[False], span_[True]))
  if tip_ is None: issues.append('no main rotor node to measure')
  elif tip_ < F.get('rotor_clear_m', 2.0): issues.append('main rotor tips %.2f m off the ground: people walk under the disc (need %.2f)' % (tip_, F.get('rotor_clear_m', 2.0)))
  if not (15.0 <= load <= 35.0): issues.append('disc loading %.1f kg/m2: light helicopters fly at 15-35' % load)
elif F['form'] == 'glider':
  # parked: skid and one wingtip on the ground; wing loading with a pilot like real primary gliders (~8-16 kg/m2)
  g = [v for v in V if v.z < lo.z + 0.02]; ys = sorted(v.y for v in g)
  area = F.get('span_m', 10.0) * F.get('chord_m', 1.6) * 0.92; load = (F['mass_kg'] + F['payload_kg']) / area
  func = {'how': 'flies', 'span_m': round(size[1], 3), 'wing_area_m2': round(area, 2), 'wing_loading_kg_m2': round(load, 1), 'payload_kg': F['payload_kg'],
          'rest_contacts_y_spread_m': round(ys[-1] - ys[0], 3) if ys else None}
  if not ys or ys[-1] - ys[0] < size[1] * 0.3: issues.append('not resting on its skid and a wingtip (ground contacts span %.2f m across)' % ((ys[-1] - ys[0]) if ys else 0))
  if not (6.0 <= load <= 18.0): issues.append('wing loading %.1f kg/m2 with pilot: a primary glider flies at 6-18' % load)
elif F['form'] == 'biplane':
  # parked tail-down: two wheels forward and the tailskid aft touch; wing loading of an early aeroplane
  g = [v for v in V if v.z < lo.z + 0.03]; fwd = [v for v in g if v.x > lo.x + 0.5 * size[0]]; aft = [v for v in g if v.x < lo.x + 0.25 * size[0]]
  sides = {v.y > (lo.y + hi.y) / 2 for v in fwd}
  area = F.get('span_m', 10.0) * F.get('chord_m', 1.6) * 1.75; load = (F['mass_kg'] + F['payload_kg']) / area
  func = {'how': 'flies', 'span_m': round(size[1], 3), 'wing_area_m2': round(area, 2), 'wing_loading_kg_m2': round(load, 1), 'payload_kg': F['payload_kg'],
          'rests_on': '%d wheels + %s' % (len(sides), 'tailskid' if aft else 'no tailskid')}
  if len(sides) != 2 or not aft or len(g) != len(fwd) + len(aft): issues.append('not parked on two wheels and the tailskid (%s)' % func['rests_on'])
  if not (15.0 <= load <= 50.0): issues.append('wing loading %.1f kg/m2: early aeroplanes flew at 15-50' % load)
elif F['form'] == 'propplane':
  # parked on a tricycle gear (nose wheel + both mains touch); wing loading of a light single (50-95 kg/m2 at max
  # take-off); the propeller's swept disc (lowest tip over a whole turn) clear of the ground by prop_clear_m
  g = [v for v in V if v.z < lo.z + 0.03]; cy_ = (lo.y + hi.y) / 2; nose = [v for v in g if v.x > lo.x + 0.6 * size[0]]
  mains = [v for v in g if lo.x + 0.25 * size[0] < v.x < lo.x + 0.6 * size[0] and abs(v.y - cy_) > 0.8]
  sides = {v.y > cy_ for v in mains}
  area = F['wing_area_m2']; load = (F['mass_kg'] + F['payload_kg']) / area
  pp_ = [o for o in PANELS if 'propeller' in o.name and o.name.endswith('LOD0')]
  sweep_ = None
  if pp_:
    PV_ = [o.matrix_world @ v.co for o in pp_ for v in o.data.vertices]
    cyp, czp = (min(p.y for p in PV_) + max(p.y for p in PV_)) / 2, (min(p.z for p in PV_) + max(p.z for p in PV_)) / 2
    rp_ = max(math.hypot(p.y - cyp, p.z - czp) for p in PV_); sweep_ = czp - rp_ - lo.z
  func = {'how': 'flies', 'span_m': round(size[1], 3), 'wing_area_m2': area, 'wing_loading_kg_m2': round(load, 1), 'payload_kg': F['payload_kg'],
          'rests_on': '%s nose wheel + %d main sides' % ('a' if nose else 'no', len(sides)), 'prop_tip_clear_m': round(sweep_, 3) if sweep_ is not None else None}
  if not nose or len(sides) != 2: issues.append('not parked on its nose wheel and both main wheels (%s)' % func['rests_on'])
  if not (50.0 <= load <= 95.0): issues.append('wing loading %.1f kg/m2: light singles fly at 50-95' % load)
  if sweep_ is None: issues.append('no propeller node to measure')
  elif sweep_ < F.get('prop_clear_m', 0.18): issues.append('propeller disc %.2f m off the ground: a tip strikes on a bump (need %.2f)' % (sweep_, F.get('prop_clear_m', 0.18)))
elif F['form'] == 'airliner':
  # parked on its nose gear and both main gears; wing loading of a short-haul airliner at max take-off (500-750 kg/m2)
  g = [v for v in V if v.z < lo.z + 0.03]; cy_ = (lo.y + hi.y) / 2; nose = [v for v in g if v.x > lo.x + 0.75 * size[0]]
  mains = [v for v in g if lo.x + 0.3 * size[0] < v.x < lo.x + 0.6 * size[0] and abs(v.y - cy_) > 2.0]
  sides = {v.y > cy_ for v in mains}
  area = F['wing_area_m2']; load = (F['mass_kg'] + F['payload_kg']) / area
  func = {'how': 'flies', 'span_m': round(size[1], 3), 'wing_area_m2': area, 'wing_loading_kg_m2': round(load, 1), 'payload_kg': F['payload_kg'],
          'rests_on': '%s nose gear + %d main sides' % ('a' if nose else 'no', len(sides))}
  if not nose or len(sides) != 2: issues.append('not parked on its nose gear and both main gears (%s)' % func['rests_on'])
  if not (500.0 <= load <= 750.0): issues.append('wing loading %.1f kg/m2: short-haul airliners fly at 500-750' % load)
elif F['form'] == 'lightjet':
  # parked on a tricycle gear: the nose wheel and both main wheels touch (the airstair foot may too); wing loading of a
  # light jet at max take-off (~150-350 kg/m2); cabin floor reachable from the stair
  g = [v for v in V if v.z < lo.z + 0.03]; nose = [v for v in g if v.x > lo.x + 0.75 * size[0]]
  mains = [v for v in g if lo.x + 0.3 * size[0] < v.x < lo.x + 0.6 * size[0] and abs(v.y - (lo.y + hi.y) / 2) > 1.0]
  sides = {v.y > (lo.y + hi.y) / 2 for v in mains}
  area = F['wing_area_m2']; load = (F['mass_kg'] + F['payload_kg']) / area
  func = {'how': 'flies', 'span_m': round(size[1], 3), 'wing_area_m2': area, 'wing_loading_kg_m2': round(load, 1), 'payload_kg': F['payload_kg'],
          'rests_on': '%s nose wheel + %d main sides' % ('a' if nose else 'no', len(sides))}
  if not nose or len(sides) != 2: issues.append('not parked on its nose wheel and both main wheels (%s)' % func['rests_on'])
  if not (150.0 <= load <= 350.0): issues.append('wing loading %.1f kg/m2: light jets fly at 150-350' % load)
# working features (owner 11 Dec: each thing its own real features, used its own way): each declared feature must be
# really there and really work: a sound/control/openable part at its point, a lamp lens facing out, a holder an open
# cavity that keeps a thing in, a control within reach of whoever works it; every spec-required feature present
if F.get('forms') == 'highward':   # Highward: mass by material (glass, skins, solid parts) and the form's own engineering checks
  exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'highward', 'physics.py')).read())
UJ_ = os.environ.get('USE_JSON'); FJ = UJ_[:-len('.use.json')] + '.features.json' if UJ_ and UJ_.endswith('.use.json') else None
feats = json.load(open(FJ)) if FJ and os.path.exists(FJ) else []
STAND_KINDS_ = set(F.get('stand_kinds', ['aeronaut', 'stand']))
SEAT_KINDS_ = set(F.get('seat_kinds', ['drive', 'sit', 'sit_front', 'sit_aft', 'pilot', 'copilot', 'passenger', 'ride']))
uses_ = json.load(open(UJ_)) if UJ_ and os.path.exists(UJ_) else []
from mathutils.bvhtree import BVHTree
bvh = BVHTree.FromPolygons([v.co for v in L0.data.vertices], [p_.vertices[:] for p_ in L0.data.polygons]) if feats else None
CUES = {'bulb_horn', 'bicycle_bell', 'ship_whistle', 'ship_bell', 'gramophone', 'radio', 'car_horn', 'klaxon', 'siren', 'bell', 'cabin_chime', 'intercom'}
def P_(fr): return mathutils.Vector([lo[k] + fr[k] * size[k] for k in range(3)])
feat_rep = []
for f in feats:
  p = P_(f['frac']); bad = []
  if f['kind'] == 'holder':
    r, d = f.get('r', 0.05), f.get('depth', 0.1)
    h = bvh.ray_cast(p + mathutils.Vector((0, 0, 0.002)), mathutils.Vector((0, 0, -1)), d * 1.4)
    if h[0] is None or (p.z - h[0].z) < d * 0.5: bad.append('no floor %.2f-%.2f m down' % (d * 0.5, d * 1.4))
    walls = 0
    for k in range(8):
      a = 2 * math.pi * k / 8; dv = mathutils.Vector((math.cos(a), math.sin(a), 0))
      if bvh.ray_cast(p - mathutils.Vector((0, 0, d * 0.5)), dv, r * 1.6)[0] is not None: walls += 1
    if walls < 7: bad.append('open sides (%d of 8 walls): things would fall out' % walls)
    occ = bvh.find_nearest(p - mathutils.Vector((0, 0, d * 0.5)), r * 0.5)
    if occ[0] is not None: bad.append('cavity filled (solid within %.2f m of its centre)' % (r * 0.5))
  else:
    nn = bvh.find_nearest(p, 0.12)
    if nn[0] is None: bad.append('nothing built at its point')
  if f['kind'] == 'light':
    dv = mathutils.Vector(f.get('dir', (1, 0, 0))).normalized(); h = bvh.ray_cast(p + dv * 0.4, -dv, 0.5)
    if h[0] is None or h[1].dot(dv) < 0.3: bad.append('no lens facing its beam')
  if f['kind'] == 'sound' and f.get('cue') not in CUES: bad.append('unknown sound cue %s' % f.get('cue'))
  if f.get('reach_from'):
    u = next((u for u in uses_ if u['kind'] == f['reach_from']), None)
    if u is None: bad.append('no %s point to reach from' % f['reach_from'])
    else:
      # a seated person reaches with hands from the shoulder (~0.45 m over the seat point) and with feet from the hip:
      # judging an overhead mirror from the hip failed a real 0.9 m-headroom cabin (12 Dec)
      o_ = P_(u['frac']); dd = (o_ - p).length
      if u['kind'] in SEAT_KINDS_: dd = min(dd, (o_ + mathutils.Vector((0, 0, 0.45)) - p).length)
      if u['kind'] in STAND_KINDS_: dd = min((o_ + mathutils.Vector((0, 0, h_)) - p).length for h_ in (0.95, 1.4))   # a standing person: point at the feet, hands from the hip to the shoulder
      lim = 0.85 if f['kind'] in ('control', 'sound', 'holder') else 1.2
      if dd > lim: bad.append('%.2f m from the %s point (reach %.2f)' % (dd, f['reach_from'], lim))
  feat_rep.append({'name': f['name'], 'kind': f['kind'], 'pos_m': [round(x, 3) for x in p], 'ok': not bad, 'issues': bad,
                   **{k: f[k] for k in ('dir', 'cue', 'colour', 'lumens', 'source', 'does', 'hinge', 'r', 'depth', 'reach_from') if k in f}})
  for b_ in bad: issues.append('feature %s: %s' % (f['name'], b_))
have_ = {f['name'] for f in feats}
for need in F.get('features_required', []):
  if need not in have_: issues.append('missing feature %s' % need)
if F['form'] == 'submersible':
  # the crew sphere's wall, measured: rays from the sphere centre (its feature point) out through the steel, skipping the
  # viewport (+x) and trunk (+z) bores; inner radius and wall = medians. Rated depth needs both: no yield (thin-shell
  # membrane stress p r / 2t <= yield / SF) and no buckling (p <= 0.37 E (t/r)^2 / SF, the knocked-down classical
  # sphere value real deep spheres reach). Then the dive: the sealed envelope (sphere, foam, pods) must float the boat
  # + crew with a small reserve the soft ballast tanks take up when flooded (2-15 %).
  ph_ = [f for f in feats if 'pressure_hull' in f.get('tags', [])]
  if not ph_: issues.append('no pressure sphere declared to measure')
  else:
    c_ = P_(ph_[0]['frac']) + mathutils.Vector(ph_[0].get('to_centre', (0, 0, 0))); ts_, rs_ = [], []
    for i_ in range(400):
      zz_ = 1 - 2 * (i_ + 0.5) / 400; rr_ = math.sqrt(max(0.0, 1 - zz_ * zz_)); ph2_ = i_ * math.pi * (3 - math.sqrt(5))
      d_ = mathutils.Vector((rr_ * math.cos(ph2_), rr_ * math.sin(ph2_), zz_))
      if d_.x > 0.7 or d_.z > 0.7: continue
      h1 = bvh.ray_cast(c_, d_, 3.0)
      if h1[0] is None: continue
      h2 = bvh.ray_cast(h1[0] + d_ * 1e-4, d_, 0.5)
      if h2[0] is None: continue
      rs_.append(h1[3]); ts_.append(h2[3] + 1e-4)
    if rs_:   # rays that met crew gear first (seats, scrubber, floor) stop short of the wall: keep the ones that reached it
      r90_ = sorted(rs_)[int(len(rs_) * 0.9)]; kp_ = [(r__, t__) for r__, t__ in zip(rs_, ts_) if r__ >= 0.93 * r90_]; rs_ = [a__ for a__, _ in kp_]; ts_ = [b__ for _, b__ in kp_]
    if len(ts_) < 50: issues.append('pressure sphere wall: only %d rays found it' % len(ts_))
    else:
      ts_.sort(); rs_.sort(); t_ = ts_[len(ts_) // 2]; r_ = rs_[len(rs_) // 2] + t_ / 2
      D_ = F['depth_m']; SF_ = F.get('sphere_sf', 1.5); p_ = 1025 * 9.81 * D_; E_ = F.get('sphere_E_gpa', 200) * 1e9; Y_ = F.get('sphere_yield_mpa', 690) * 1e6
      t_y = SF_ * p_ * r_ / (2 * Y_); t_b = r_ * math.sqrt(SF_ * p_ / (0.37 * E_)); spread_ = ts_[int(len(ts_) * 0.9)] - ts_[int(len(ts_) * 0.1)]
      func['pressure_sphere'] = {'r_mid_m': round(r_, 3), 'wall_m': round(t_, 4), 'wall_spread_m': round(spread_, 4), 'rated_depth_m': D_, 'wall_needed_yield_m': round(t_y, 4), 'wall_needed_buckling_m': round(t_b, 4), 'rays': len(ts_),
                                  'crush_depth_m': round(min(2 * Y_ * t_ / r_, 0.37 * E_ * (t_ / r_) ** 2) / (1025 * 9.81)), 'note': 'thin-shell yield + knocked-down buckling, SF %.1f' % SF_}
      if t_ < max(t_y, t_b): issues.append('pressure sphere wall %.0f mm: %d m needs %.0f mm (yield) / %.0f mm (buckling)' % (t_ * 1000, D_, t_y * 1000, t_b * 1000))
      if spread_ > 0.25 * t_: issues.append('pressure sphere wall uneven (%.0f mm spread): not one true sphere' % (spread_ * 1000))
  if F.get('stability'):
    env_ = func.get('stability', {}).get('envelope_m3')
    if env_:
      res_ = (env_ * 1025 - mass - F['payload_kg']) / (mass + F['payload_kg'])
      func['dive'] = {'sealed_envelope_m3': env_, 'reserve_buoyancy': round(res_, 3), 'ballast_to_flood_m3': round(max(0.0, res_) * (mass + F['payload_kg']) / 1025, 2)}
      if not (0.02 <= res_ <= 0.15): issues.append('reserve buoyancy %.0f %% with crew aboard: a submersible dives by flooding 2-15 %% of ballast' % (res_ * 100))
func['features'] = feat_rep
AJ = UJ_[:-len('.use.json')] + '.assembly.json' if UJ_ and UJ_.endswith('.use.json') else None
asm = json.load(open(AJ)) if AJ and os.path.exists(AJ) else None
if F['form'] == 'assembly':   # inventions: the build itself is a gate (every part joined, every fastener through its parts, moving parts clear)
  if asm is None: issues.append('assembly record missing (craft did not build parts and joints)')
  else: issues += ['build: ' + i for i in asm['issues']]
fitrep = {'form': F['form'], 'scale': round(s, 3), 'size_m': [round(x, 3) for x in size], 'bbox_spec': bb, 'volume_m3': round(vol, 4),
          'mass_kg': round(mass, 2), 'mass_spec': F['mass_kg'], 'com_m': [round(c, 3) for c in com], 'function': func,
          'issues': issues, 'notes': notes, 'verdict': 'PASS' if not issues else 'FIX'}
print('FIT', json.dumps(fitrep))
UJ = os.environ.get('USE_JSON')
use_pts = [{'kind': u['kind'], 'pos_m': [round(u['frac'][k] * size[k], 3) for k in range(3)]} for u in json.load(open(UJ))] if UJ and os.path.exists(UJ) else []
extras = {'vehicle': {'id': it['id'], 'name': it['name'], 'kind': kind},
          'physics': {'mass_kg': round(mass, 2), 'com_m': fitrep['com_m'], 'density': rho,
                      'colliders': [{'shape': 'box', 'centre': [round(x / 2, 4) for x in size], 'size': [round(x, 4) for x in size]}],
                      'frame': 'glTF y-up after export; length along x, corner at origin'},
          'function': func, 'use_points': use_pts, 'features': feat_rep, 'fit': fitrep}
# one item record every pipeline shares (tools/pipes/ITEM_CHECKLIST.md, qa/use_gate.py): kind, type, uses, features, contents
VERB = {'door': ['open'], 'board': ['board'], 'load': ['carry', 'place'], 'pull': ['pull', 'carry'], 'hitch': ['pull'], 'cargo': ['carry', 'store'], 'steer': ['drive', 'steer'], 'ride': ['ride', 'drive'], 'pilot': ['drive', 'sit'], 'copilot': ['sit'], 'sit_aft': ['sit'], 'passenger': ['sit'], 'helm': ['drive'], 'row': ['drive', 'row'], 'paddle': ['drive'], 'pole': ['drive'], 'driver': ['drive'], 'fireman': ['stoke'], 'lead': ['lead'], 'aeronaut': ['fly', 'stand'], 'drive': ['drive', 'sit']}
FVERB = {'openable': ['open'], 'light': ['light', 'switch'], 'holder': ['store', 'place'], 'sound': ['play'], 'control': []}
tw_uses = [{'use': v_, 'pos_m': u['pos_m'], 'from': u['kind']} for u in use_pts for v_ in VERB.get(u['kind'], [u['kind']])] + \
          [{'use': v_, 'pos_m': f['pos_m'], 'from': f['name']} for f in feat_rep for v_ in FVERB.get(f['kind'], [])]
tw_feats = sorted({f['name'] for f in feat_rep} | {t_ for f in feats for t_ in f.get('tags', [])} | {f['kind'] for f in feat_rep if f['kind'] == 'light'})
tw = {'kind': 'invention' if F['form'] == 'assembly' else 'vehicle', 'type': F.get('item_type', E.get('name', F['form'])), 'uses': tw_uses, 'features': tw_feats, 'contents': F.get('contents', []),
      'feature_detail': feat_rep}
if _PL > 0: tw['planted_m'] = round(_PL, 2); tw['bedded_m'] = round(_PL + 0.01, 2)   # world_rules: held by the ground, not sunk by mistake
if asm: tw['assembly'] = {'parts': asm['parts'], 'fasteners': [{k_: f_[k_] for k_ in ('joint', 'kind', 'a', 'b', 'grip_m', 'd_m', 'material', 'mass_kg')} for f_ in asm['fasteners']], 'motion': asm['motion'], 'mass_kg': asm['mass_kg'], 'build': asm['verdict']}
if func.get('how') == 'floats' and func.get('stability') and not any(i_.startswith('stability') for i_ in issues):   # a boat proved to float upright: held by the water, not by its keel on the ground
  tw['held_by'] = 'water'; tw['draft_m'] = func.get('draft_empty_m'); tw['held_by_checked'] = 'floats at %s m draft, freeboard %s m loaded, rights itself to %d deg' % (func.get('draft_empty_m'), func.get('freeboard_m'), func['stability']['range_deg'])
if func.get('how') == 'floats_in_air' and func.get('spare_kg', -1) > 0:   # qa/world_rules.py: a checked physical cause for floating
  tw['held_by'] = 'buoyancy'; tw['held_by_checked'] = 'lift %s kg, spare %s kg at %s m' % (func.get('lift_kg'), func.get('spare_kg'), func.get('altitude_m'))
extras['tw'] = tw
root = bpy.data.objects.new(it['id'], None); bpy.context.scene.collection.objects.link(root)
if L0 not in lods: bpy.data.objects.remove(L0)
if MVJ:   # each panel's node origin sits on its hinge: the game turns the node about tw_hinge.axis by up to open_deg
  tw['movers'] = []
  for d_ in MVJ:
    pv = ACC @ mathutils.Vector(d_['pivot']); ax = (ACC.to_3x3() @ mathutils.Vector(d_['axis'])).normalized()
    sl = (ACC.to_3x3() @ mathutils.Vector(d_['slide'])) if d_.get('slide') else None   # sliding leaf: the game moves the node by slide (m) instead of turning it
    for o in PANELS:
      if o.name.split('_mv_', 1)[1].rsplit('_LOD', 1)[0] == d_['node'][3:]:
        o.data.transform(mathutils.Matrix.Translation(-pv)); o.location = pv
        _h = {'panel': d_['name'], 'kind': d_.get('kind', 'door'), 'axis_blender': [round(x, 4) for x in ax], 'axis_gltf': [round(ax.x, 4), round(ax.z, 4), round(-ax.y, 4)], 'open_deg': d_['open_deg'], 'rest': d_.get('rest', 'shut'), 'slide_gltf': [round(sl.x, 4), round(sl.z, 4), round(-sl.y, 4)] if sl else None}
        if d_.get('plug'):   # plug door: the game first moves the node straight out by plug_gltf (first quarter of the travel), then turns it about its hinge
          _pl = ACC.to_3x3() @ mathutils.Vector(d_['plug']); _h.update(plug_gltf=[round(_pl.x, 4), round(_pl.z, 4), round(-_pl.y, 4)], plug_share=0.25)
        if d_.get('kind') in ('wheel', 'steer'):   # the game rolls a wheel about axis_gltf (R m) and steers it about steer_axis_gltf through steer_offset_gltf (from the node origin); suspension moves it along bump_gltf
          _g = lambda v: [round(v.x, 4), round(v.z, 4), round(-v.y, 4)]
          _sa = (ACC.to_3x3() @ mathutils.Vector(d_['steer_axis'])).normalized() if d_.get('steer_axis') else None
          _so = (ACC @ mathutils.Vector(d_['steer_pivot']) - pv) if d_.get('steer_pivot') else None
          _bd = (ACC.to_3x3() @ mathutils.Vector(d_.get('bump_dir') or (0, 0, 1))).normalized()
          _h.update(roll=d_['kind'] == 'wheel', R_m=round(d_['R'] * ACC.to_scale()[0], 4) if d_.get('R') else None, steer_axis_gltf=_g(_sa) if _sa else None,
                    steer_offset_gltf=_g(_so) if _so is not None else None, suspended=d_.get('suspended', True), bump_gltf=_g(_bd), phase=d_.get('phase'))
        if d_.get('kind') == 'rotor': _h.update(spin=True, rpm=d_.get('rpm'))   # the game spins the node about axis_gltf
        o['tw_hinge'] = json.dumps(_h)
        if sl is not None and sl.length > 1e-4: o['tw'] = json.dumps({'use': 'door', 'slide_axis': [round(x, 4) for x in sl.normalized()], 'travel_m': round(sl.length, 4)})   # qa/usable.py sliding-door format (buildings 12 Dec)
    tw['movers'].append({'name': d_['name'], 'kind': d_.get('kind', 'door'), 'pivot_m': [round(x, 4) for x in pv], 'axis': [round(x, 4) for x in ax], 'open_deg': d_['open_deg'], 'rest': d_.get('rest', 'shut'), 'slide_m': [round(x, 4) for x in sl] if sl else None})
  extras['tw'] = tw
for o in lods: o.parent = root
for k, v in extras.items(): root[k] = json.dumps(v)
json.dump(extras, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
if F.get('weighted_normals'):   # 13 Dec (asset-thread split): boolean slivers round arch/door cuts shade as smears and dents;
  # smooth + sharp from 69 deg + face-area weighted normals here, after the build (the same modifier inside craft segfaults)
  for o in [o for o in bpy.context.scene.objects if o.type == 'MESH']:
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    try:
      bpy.ops.object.shade_smooth_by_angle(angle=math.radians(69), keep_sharp_edges=True)
      wn = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn.mode = 'FACE_AREA'; wn.weight = 50; wn.keep_sharp = True
      bpy.ops.object.modifier_apply(modifier='wn')
    except Exception as e_: print('FIT_WN failed', o.name, e_)
  print('FIT_WEIGHTED_NORMALS done')
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, it['id'] + '_bl.glb'), export_format='GLB', export_extras=True, export_image_format='WEBP')
print('FIT_DONE', fitrep['verdict'])
