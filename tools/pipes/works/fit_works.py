# Infrastructure and machines pipeline, works gate (Blender): measures the built model and asks the Veyra engines
# whether it works the way the real thing works (works/function.py), then cuts the moving parts out as their own
# glTF nodes (pivot + axis in tw extras) and sweeps each through its motion to check it moves clear of the rest.
#   blender -b -P fit_works.py -- MODEL_BL.glb ITEM.json OUT_DIR      (USE_JSON env: craft's RAW.use.json; the
#   .features.json and .works.json sidecars beside it carry features, movers and part masses)
# Writes OUT/<id>_bl.glb (root empty with tw/physics/function extras, LOD meshes, mover nodes) and OUT/fit.json.
import bpy, bmesh, sys, os, json, math, mathutils
from mathutils import Vector as V3, Matrix
from mathutils.bvhtree import BVHTree
a = sys.argv[sys.argv.index('--') + 1:]; SRC, ITEM, OUT = a[0], a[1], a[2]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import function as FN
it = json.load(open(ITEM)); F = it['fit']; os.makedirs(OUT, exist_ok=True); bb = F['bbox_m']
UJ = os.environ.get('USE_JSON') or ''; base = UJ[:-len('.use.json')] if UJ.endswith('.use.json') else None
side = json.load(open(base + '.works.json')) if base and os.path.exists(base + '.works.json') else {'movers': [], 'masses': [], 'extent_m': bb}
feats = json.load(open(base + '.features.json')) if base and os.path.exists(base + '.features.json') else []
uses = json.load(open(UJ)) if UJ and os.path.exists(UJ) else []
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
lods = sorted([o for o in bpy.context.scene.objects if o.type == 'MESH'], key=lambda o: o.name)
for o in lods:
  mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.select_all(action='DESELECT')
for o in lods: o.select_set(True)
bpy.context.view_layer.objects.active = lods[0]; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o.type != 'MESH': bpy.data.objects.remove(o)
L0 = next((o for o in lods if o.name.endswith('LOD0')), lods[0])
def ext_now():
  V = [v.co.copy() for v in L0.data.vertices]
  lo = V3([min(v[k] for v in V) for k in range(3)]); hi = V3([max(v[k] for v in V) for k in range(3)]); return V, lo, hi, hi - lo
V, lo, hi, ext = ext_now()
s = sum(bb[k] / ext[k] for k in range(3)) / 3   # built at real size: s ~ 1 unless lod.py's longest-side scale drifted
M_ = Matrix.Scale(s, 4) @ Matrix.Translation(-lo)
for o in lods: o.data.transform(M_); o.data.update()
V, lo, hi, ext = ext_now(); size = list(ext)
ks = sum(size[k] / side['extent_m'][k] for k in range(3)) / 3   # sidecar metres -> model metres
def P_(fr): return V3([fr[k] * size[k] for k in range(3)])
issues = []; notes = []
for k, n_ in enumerate('xyz'):
  if abs(size[k] / bb[k] - 1) > F['tol']['size']: issues.append('size %s %.3f vs spec %.3f m' % (n_, size[k], bb[k]))

# ---------------------------------------------------------------- mass: every built part's volume x its density
mass = sum(x['rho'] * x['v_m3'] for x in side['masses']) * ks ** 3
by_mat = {}
for x in side['masses']: by_mat[x['mat']] = by_mat.get(x['mat'], 0.0) + x['rho'] * x['v_m3'] * ks ** 3
if abs(mass / F['mass_kg'] - 1) > F['tol']['mass']: issues.append('mass %.0f kg vs spec %.0f kg' % (mass, F['mass_kg']))

# ---------------------------------------------------------------- movers: regions -> their own nodes
def in_region(p, mv, pad=0.0):
  for r in mv['regions']:
    if 'cyl' in r:
      a0, a1 = P_(r['cyl'][0]), P_(r['cyl'][1]); ax = a1 - a0; L = ax.length; u = ax / max(L, 1e-9); t = (p - a0).dot(u)
      if -1e-4 - pad <= t <= L + 1e-4 + pad and (p - a0 - u * t).length <= r['r'] * ks + pad: return True
    else:
      b0, b1 = P_(r['box'][0]), P_(r['box'][1])
      if all(min(b0[k], b1[k]) - pad <= p[k] <= max(b0[k], b1[k]) + pad for k in range(3)): return True
  return False
def islands(bm):
  """loose parts: lists of faces joined by shared corners (by position: the glTF import splits vertices along hard
  edges, so a faceted rope arrives as loose strips)"""
  key = {}; par = list(range(len(bm.faces)))
  def root(i):
    while par[i] != i: par[i] = par[par[i]]; i = par[i]
    return i
  for f in bm.faces:
    for v in f.verts:
      k = (round(v.co.x * 2e4), round(v.co.y * 2e4), round(v.co.z * 2e4))
      if k in key: par[root(f.index)] = root(key[k])
      else: key[k] = f.index
  groups = {}
  for f in bm.faces: groups.setdefault(root(f.index), []).append(f)
  return list(groups.values())
def pick(bm, mv, mode):
  """faces to cut: 'faces' every face whose centre is in a region; 'whole' loose parts with most faces in the regions
  (a sheave whose rim the rope lies on); 'contain' loose parts lying wholly inside (rig links: ropes, rods, leather)"""
  if mode == 'faces': return [f for f in bm.faces if in_region(f.calc_center_median(), mv)]
  sel = []
  for comp in islands(bm):
    if mode == 'whole': ok = sum(in_region(f.calc_center_median(), mv) for f in comp) * 2 > len(comp)
    else: ok = all(in_region(v.co, mv, pad=0.01) for f in comp for v in f.verts)   # 1 cm: a tube's end cap
    if ok: sel += comp
  return sel
def split(o, mv, mode=None, frame=None, tag=None):
  """move the faces inside the mover's regions into a new object whose origin is the pivot (frame: a full matrix for
  the new node's rest pose, links' +Z along a -> b)"""
  bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
  sel = pick(bm, mv, mode or ('whole' if mv.get('whole') else 'faces'))
  if not sel: bm.free(); return None
  bm2 = bm.copy(); keep = {f.index for f in sel}
  bmesh.ops.delete(bm2, geom=[f for f in bm2.faces if f.index not in keep], context='FACES')
  bmesh.ops.delete(bm, geom=sel, context='FACES')
  for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
  bm.to_mesh(o.data); bm.free()
  M0 = frame if frame is not None else Matrix.Translation(P_(mv['pivot'])); bm2.transform(M0.inverted())
  nm = tag or mv['name']; me = bpy.data.meshes.new(o.name + '_' + nm); bm2.to_mesh(me); bm2.free()
  for m in o.data.materials: me.materials.append(m)
  ob = bpy.data.objects.new(o.name.replace('_LOD', '_%s_LOD' % nm) if '_LOD' in o.name else o.name + '_' + nm, me)
  bpy.context.scene.collection.objects.link(ob); ob.matrix_world = M0; ob.parent = o; return ob
def link_frame(lk):
  """a link's rest node frame: origin at a, +Z toward b (ropes stretch and rods turn along their own Z)"""
  a = P_(lk['a'][1]['frac']); d = (P_(lk['b'][1]['frac']) - a) if lk['b'][1] else V3((0, 0, 1))
  return Matrix.Translation(a) @ d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
links = {}   # rig links first (works/rig.py): whole ropes, rods and leather, before a mover's region takes part of one
for lk in side.get('links', []):
  links[lk['name']] = [split(o, lk, mode='contain', frame=link_frame(lk)) for o in lods]
  if links[lk['name']][0] is None: issues.append('link %s: no loose part lies wholly in its regions' % lk['name'])
movers = {}
for mv in side['movers']:
  movers[mv['name']] = [split(o, mv) for o in lods]
  if movers[mv['name']][0] is None: issues.append('mover %s: nothing built in its regions' % mv['name'])
bpy.context.view_layer.update()
for mv in side['movers']:   # a mover riding on another (post mill sails and stones on the body) hangs under its node
  if mv.get('parent') in movers:
    for o, p_ in zip(movers[mv['name']], movers[mv['parent']]):
      if o is not None and p_ is not None: mw = o.matrix_world.copy(); o.parent = p_; o.matrix_world = mw
bpy.context.view_layer.update()   # mover nodes' matrix_world (pivot location) before any BVH is built from them

def bvh_of(obj, M=None):
  me = obj.data; mw = (M or Matrix()) @ obj.matrix_world
  return BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
def mesh_kg_I(obj, axis, mv):
  """mass and moment of inertia (kg m2) of a mover mesh about its axis through the pivot: divergence-theorem tetra
  integration per closed part, each part's density from the nearest weighed part in the sidecar"""
  bm = bmesh.new(); bm.from_mesh(obj.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.faces.ensure_lookup_table()
  z = V3(axis).normalized(); xh = z.orthogonal().normalized(); yh = z.cross(xh)
  seen = set(); kg = I = 0.0; piv = P_(mv['pivot'])
  cents = [(P_(x['frac']), x['rho']) for x in side['masses']]
  for f0 in bm.faces:
    if f0.index in seen: continue
    st = [f0]; comp = []
    while st:
      f = st.pop()
      if f.index in seen: continue
      seen.add(f.index); comp.append(f)
      for e in f.edges:
        for g in e.link_faces:
          if g.index not in seen: st.append(g)
    vol = Ixx = 0.0; cen = V3()
    for f in comp:
      vs = [V3((v.co.dot(xh), v.co.dot(yh), v.co.dot(z))) for v in f.verts]
      for t in range(1, len(vs) - 1):
        a_, b_, c_ = vs[0], vs[t], vs[t + 1]; v6 = a_.dot(b_.cross(c_)); vol += v6 / 6; cen += (a_ + b_ + c_) * v6 / 24
        for k in (0, 1):   # integral of x^2 + y^2 over the tetra (origin, a, b, c)
          Ixx += v6 / 60 * (a_[k] ** 2 + b_[k] ** 2 + c_[k] ** 2 + a_[k] * b_[k] + a_[k] * c_[k] + b_[k] * c_[k])
    if abs(vol) < 1e-9: continue
    c_w = piv + obj.matrix_world.to_3x3() @ V3((0, 0, 0)) + (xh * (cen.x / vol) + yh * (cen.y / vol) + z * (cen.z / vol))
    rho = min(cents, key=lambda c: (c[0] - c_w).length)[1] if cents else 700
    kg += abs(vol) * rho; I += abs(Ixx) * rho
    MOM[obj.name] = MOM.get(obj.name, V3()) + (xh * (cen.x / vol) + yh * (cen.y / vol) + z * (cen.z / vol)) * abs(vol) * rho   # first moment about the pivot (centre of mass)
  bm.free(); return kg, I
MOM = {}

# sweep: rotate (10 degree steps through a full turn) or slide along a path; new contacts with the fixed parts = jams
static_bvh = bvh_of(L0)
def contacts(obj, M):
  return {j for _, j in bvh_of(obj, M).overlap(static_bvh)}   # fixed-part faces the moved part touches
sweep = {}
for mv in side['movers']:
  o = movers[mv['name']][0]
  if o is None: continue
  piv = P_(mv['pivot']); base_ = contacts(o, Matrix()) or set(); jams = []
  if mv['motion'] == 'rotate':
    r0_, r1_ = mv.get('range_deg', [0, 360])   # gates and doors swing through their range only
    # every in-between position, not only keyframes (coordinator 11 Dec 22:10): the outermost point moves <= SWEEP_STEP_M
    # (2 cm, thinner than any cog, stave or rail) per step, capped at 2000 steps a turn
    ax0 = V3(mv['axis']).normalized(); Rm = max(((o.matrix_world @ v.co - piv) - ax0 * (o.matrix_world @ v.co - piv).dot(ax0)).length for v in o.data.vertices)
    dd = max(360 / 2000, min(10.0, math.degrees(float(os.environ.get('SWEEP_STEP_M', 0.02)) / max(Rm, 1e-3))))
    if 'range_deg' in mv: n_ = max(1, int(math.ceil((r1_ - r0_) / dd))); degs = [r0_ + (r1_ - r0_) * k / n_ for k in range(n_ + 1)]
    else: n_ = int(math.ceil(360 / dd)); degs = [360 * k / n_ for k in range(1, n_)]
    degs = [d for d in degs if abs(d) > 1e-6]
    steps = [Matrix.Translation(piv) @ Matrix.Rotation(math.radians(d), 4, V3(mv['axis'])) @ Matrix.Translation(-piv) for d in degs]
    labels = ['%.1f deg' % d for d in degs]
  else:   # slide: a path of offsets (lift off the wall, swing over the shaft, lower)
    path = [V3(p) * ks for p in mv.get('path', [])] or [V3(mv['axis']) * min(mv.get('travel_m', 0.5), 0.6)]
    pts = [V3()]; steps = []; labels = []
    for q in path:
      ns_ = max(5, int(math.ceil(q.length / float(os.environ.get('SWEEP_STEP_M', 0.02)))))   # every 2 cm of travel
      for k in range(1, ns_ + 1): pts.append(pts[-1] + q / ns_); steps.append(Matrix.Translation(pts[-1])); labels.append('at %s' % [round(x, 3) for x in pts[-1]])
  bear = mv.get('journal_r', 0.0) * ks * 1.6
  flex = {j for j, pl in enumerate(L0.data.polygons) if mv.get('flex') and in_region(pl.center, {'regions': mv['flex']})}   # ropes and cords give way
  for M, lab in zip(steps, labels):
    c = contacts(o, M) or set()
    new = c - base_ - flex
    if bear and new:   # contacts where the journals sit in their posts are the bearings, not jams: the fixed face
      # lies near the axis, or every moving face touching it does (a tall post's long faces have centres far from
      # the axle that runs through them, 11 Dec crane)
      ax = V3(mv['axis']).normalized(); dax = lambda p: ((p - piv) - ax * (p - piv).dot(ax)).length
      mb_ = bvh_of(o, M); mw_ = M @ o.matrix_world; near = {}
      for i, j in mb_.overlap(static_bvh):
        if j in new: near.setdefault(j, []).append(dax(mw_ @ o.data.polygons[i].center) <= bear)
      new = {j for j in new if dax(L0.data.polygons[j].center) > bear and not all(near.get(j, [False]))}
    if len(new) > 2:
      cj = sum((L0.data.polygons[j].center for j in new), V3()) / len(new)
      if os.environ.get('FIT_DEBUG'):
        mb = bvh_of(o, M); prs = [(i, j) for i, j in mb.overlap(static_bvh) if j in new][:6]; mw_ = M @ o.matrix_world
        print('JAM', mv['name'], lab, [([round(x, 2) for x in L0.data.polygons[j].center], [round(x, 2) for x in mw_ @ o.data.polygons[i].center]) for i, j in prs])
      jams.append('%s: %d faces hit near %s' % (lab, len(new), [round(x, 2) for x in cj]))
  sweep[mv['name']] = {'motion': mv['motion'], 'checked_steps': len(steps), 'jams': jams[:6]}
  if jams: issues.append('mover %s jams: %s' % (mv['name'], '; '.join(jams[:3])))

# ---------------------------------------------------------------- features (same rules as vehicles/fit_vehicle.py)
bvh = BVHTree.FromPolygons([v.co for v in L0.data.vertices], [p.vertices[:] for p in L0.data.polygons])
allb = [bvh] + [bvh_of(m_[0]) for m_ in movers.values() if m_ and m_[0] is not None]
def nearest_any(p, d): return min((b.find_nearest(p, d)[2] for b in allb if b.find_nearest(p, d)[0] is not None), default=None)
def ray_any(o_, dv, d):
  hs = [b.ray_cast(o_, dv, d) for b in allb]; hs = [h for h in hs if h[0] is not None]; return min(hs, key=lambda h: h[3]) if hs else (None, None, None, None)
feat_rep = []
for f in feats:
  p = P_(f['frac']); bad = []
  if f['kind'] == 'holder':
    r, d = f.get('r', 0.05) * ks, f.get('depth', 0.1) * ks
    h = ray_any(p + V3((0, 0, 0.002)), V3((0, 0, -1)), d * 1.4)
    if h[0] is None or (p.z - h[0].z) < d * 0.5: bad.append('no floor %.2f-%.2f m down' % (d * 0.5, d * 1.4))
    walls = sum(1 for k in range(8) if ray_any(p - V3((0, 0, d * 0.5)), V3((math.cos(k * math.pi / 4), math.sin(k * math.pi / 4), 0)), r * 1.6)[0] is not None)
    if walls < 7: bad.append('open sides (%d of 8 walls)' % walls)
    if nearest_any(p - V3((0, 0, d * 0.5)), r * 0.5) is not None: bad.append('cavity filled')
  elif nearest_any(p, 0.12) is None: bad.append('nothing built at its point')
  if f.get('reach_from'):
    u = next((u for u in uses if u['kind'] == f['reach_from']), None)
    if u is None: bad.append('no %s point to reach from' % f['reach_from'])
    else:
      dd = (V3((P_(u['frac']).x, P_(u['frac']).y, 0)) - V3((p.x, p.y, 0))).length   # standing/sitting reach, measured in plan
      if dd > 0.85: bad.append('%.2f m from the %s point (reach 0.85)' % (dd, f['reach_from']))
  feat_rep.append({'name': f['name'], 'kind': f['kind'], 'pos_m': [round(x, 3) for x in p], 'ok': not bad, 'issues': bad, **{k: f[k] for k in ('does', 'r', 'depth', 'reach_from') if k in f}})
  issues += ['feature %s: %s' % (f['name'], b) for b in bad]

# ---------------------------------------------------------------- does it work? (Veyra engines via function.py)
Vs = [v.co for v in L0.data.vertices]
def upoint(kind):
  u = next((u for u in uses if u['kind'] == kind), None); return P_(u['frac']) if u else None
form = F['form']; m = {}
try:
  if form == 'log_bridge':
    g = sorted(v.x for v in Vs if v.z < 0.03); cl = [[g[0], g[0]]]
    for x in g[1:]:
      if x - cl[-1][1] > 0.3: cl.append([x, x])
      else: cl[-1][1] = x
    cx = size[0] / 2
    left = max([c for c in cl if c[1] < cx], key=lambda c: c[1], default=None); right = min([c for c in cl if c[0] > cx], key=lambda c: c[0], default=None)
    clear = (right[0] - left[1]) if left and right else 0.0
    sup_l = sum(v.x for v in Vs if v.z < 0.03 and left and left[1] - 0.6 <= v.x <= left[1]) / max(1, sum(1 for v in Vs if v.z < 0.03 and left and left[1] - 0.6 <= v.x <= left[1]))
    sup_r = sum(v.x for v in Vs if v.z < 0.03 and right and right[0] <= v.x <= right[0] + 0.6) / max(1, sum(1 for v in Vs if v.z < 0.03 and right and right[0] <= v.x <= right[0] + 0.6))
    mid = [v for v in Vs if abs(v.x - cx) < 0.12]; top = max(v.z for v in mid)
    # the beams: the solid section at mid-span below the deck, sampled on a 1 cm y-z grid (inside = nearest surface
    # faces away), split into connected pieces; each piece's width and depth (a tube's rings are 0.4 m apart, so
    # vertices in a thin slice miss the logs)
    # (b2 15 Dec) the ceiling sits under the deck poles' undersides (poles up to 84 mm thick + hand jitter): at 0.075 a
    # pole lying across mid-span joined both logs into one 0.8 m 'beam' whenever one happened to cross cx
    st_ = 0.01; ny, nz = int(size[1] / st_) + 1, int((top - 0.10) / st_) + 1; sol = set()
    for j in range(ny):
      for k in range(nz):
        p = V3((cx, (j + .5) * st_, (k + .5) * st_)); h = bvh.find_nearest(p)
        if h[0] is not None and (h[0] - p).dot(h[1]) > 0: sol.add((j, k))
    beams = []; seen_ = set()
    for c0 in sol:
      if c0 in seen_: continue
      st2 = [c0]; comp = []
      while st2:
        c = st2.pop()
        if c in seen_ or c not in sol: continue
        seen_.add(c); comp.append(c); st2 += [(c[0] + 1, c[1]), (c[0] - 1, c[1]), (c[0], c[1] + 1), (c[0], c[1] - 1)]
      ys = [c[0] for c in comp]; zs = [c[1] for c in comp]
      bw, bh = (max(ys) - min(ys) + 1) * st_, (max(zs) - min(zs) + 1) * st_
      if bw > 0.12 and bh > 0.12 and min(zs) * st_ > 0.05: beams.append({'b': round(bw, 3), 'h': round(bh, 3), 'z_bottom': round(min(zs) * st_, 3)})   # off the ground: a beam, not a crib stone
    # deck: rays down along the walking strip between the supports
    hitz = []; gaps = []
    for yj in (-0.15, 0.0, 0.15):
      y = size[1] / 2 + yj; run = 0.0; mg = 0.0; x = left[1] if left else 0.0
      while x < (right[0] if right else size[0]):
        h = bvh.ray_cast(V3((x, y, size[2] + 1)), V3((0, 0, -1)), size[2] + 2); ok = h[0] is not None and h[0].z > top - 0.06
        hitz.append(ok); run = 0.0 if ok else run + 0.01; mg = max(mg, run); x += 0.01
      gaps.append(mg)
    wdeck = [v.y for v in mid if v.z > top - 0.06]
    steps = []
    for end in (lambda v: v.x < 0.4, lambda v: v.x > size[0] - 0.4):
      st_top = max((v.z for v in Vs if end(v)), default=0.0); steps += [round(st_top, 3), round(top - st_top, 3)]
    m = {'span_m': sup_r - sup_l, 'clear_span_m': clear, 'beams': beams, 'beam_len_m': F['log_l'] * ks,
         'mass_beams_kg': sum(by_mat.get(k, 0.0) for k in ('pine_log', 'oak_log', 'log_bark')), 'mass_deck_kg': sum(by_mat.get(k, 0.0) for k in ('pine', 'deck_pole', 'hide')),   # log_bark: roundwood logs (bark, peeled wood and end grain all weigh under the first material)
         'deck': {'width_m': round(max(wdeck) - min(wdeck), 3) if wdeck else 0.0, 'cover': round(sum(hitz) / max(1, len(hitz)), 3), 'max_gap_m': round(max(gaps), 3), 'top_m': round(top, 3)},
         'steps': steps}
  elif form == 'well_windlass':
    dm = next(x for x in side['movers'] if x['name'] == 'drum'); bk = next(x for x in side['movers'] if x['name'] == 'bucket')
    c0 = P_(dm['pivot']); cxy = V3((c0.x, size[1] / 2, 0))
    rr = lambda v: math.hypot(v.x - cxy.x, v.y - cxy.y)
    wall_top = max(v.z for v in Vs if F['wall_ri'] * ks * 0.9 < rr(v) < F['wall_ro'] * ks * 1.1 and v.z < F['wall_h'] * ks + 0.2)
    zo = wall_top * 0.5; hits = [bvh.ray_cast(V3((cxy.x, cxy.y, zo)), V3((math.cos(k * math.pi / 8), math.sin(k * math.pi / 8), 0)), 3.0) for k in range(16)]
    opening = min((h[3] for h in hits if h[0] is not None), default=0.0)
    rk, _ = mesh_kg_I(movers['drum'][0], dm['axis'], dm) if movers.get('drum') and movers['drum'][0] else (0.0, 0.0)
    bkg, _ = mesh_kg_I(movers['bucket'][0], bk['axis'], bk) if movers.get('bucket') and movers['bucket'][0] else (0.0, 0.0)
    m = {'drum_r': dm['drum_r'] * ks, 'crank_r': dm['crank_r'] * ks, 'journal_r': dm['journal_r'] * ks, 'rotor_kg': rk, 'bucket_l': bk['water_l'] * ks ** 3,
         'bucket_kg': bkg, 'rope_turns': F.get('rope_turns', 12), 'wall_top_m': wall_top, 'opening_r_m': opening, 'bucket_r': F['bucket_r'] * ks,
         'drum_span_m': 2 * (F['wall_ro'] + 0.12) * ks, 'drum_d_m': 2 * F['drum_r'] * ks}
  elif form == 'kick_wheel':
    wm = next(x for x in side['movers'] if x['name'] == 'wheel'); kg, I = mesh_kg_I(movers['wheel'][0], wm['axis'], wm)
    hd = next((f for f in feat_rep if f['name'] == 'wheelhead'), None); seat = upoint('sit'); piv = P_(wm['pivot'])
    m = {'I_kgm2': I, 'rotor_kg': kg, 'pivot_r': F['shaft_r'] * ks * 0.67, 'shaft_r': F['shaft_r'] * ks, 'head_top_m': hd['pos_m'][2] if hd else 0.0,
         'seat_m': seat.z if seat else 0.0, 'foot_reach_m': (piv.x - F['fly_r'] * ks) - (seat.x + 0.16) if seat else 9.0}
  if form == 'wattle_fence':
    gm = next(x for x in side['movers'] if x['name'] == 'gate'); piv = P_(gm['pivot'])
    panel = [v for v in Vs if v.x < piv.x - 0.15]; Hm = max(v.z for v in panel)
    hits = tot = 0   # solidity: horizontal rays through the woven panel
    for i in range(40):
      for k in range(30):
        x = 0.05 + (piv.x - 0.3) * i / 39; z = 0.1 + (Hm - 0.2) * k / 29; tot += 1
        if bvh.ray_cast(V3((x, -1.0, z)), V3((0, 1, 0)), 2.0)[0] is not None: hits += 1
    gb = [v for v in movers['gate'][0].data.vertices]; gx = [ (movers['gate'][0].matrix_world @ v.co).x for v in gb]
    m = {'height_m': Hm, 'panel_l_m': piv.x, 'stakes': len(range(int(F['panel_l'] / F['stake_sp']) + 1)), 'stake_r': F['stake_r'] * ks, 'stake_sp': F['stake_sp'] * ks,
         'solidity': hits / tot, 'gate_clear_m': (max(gx) - min(gx)) - 0.06, 'gate_kg': mesh_kg_I(movers['gate'][0], gm['axis'], gm)[0]}
  if form == 'updraught_kiln':
    # chamber volume and wall area from the model: horizontal rays from the axis find the inner and outer faces at each height
    c0 = V3((size[0] / 2 - F['r_out'] * ks * 0.0, size[1] / 2, 0)); ax_x = c0.x
    zs = [F['base_h'] * ks + 0.4 + (F['crown_z'] - F['base_h'] - 0.5) * ks * i / 9 for i in range(10)]; vol = 0.0; area = 0.0; prev = None
    for z in zs:
      hs = [bvh.ray_cast(V3((ax_x - 0.0, c0.y, z)), V3((math.cos(a_), math.sin(a_), 0)), 3.0) for a_ in [math.pi / 2 + k * math.pi / 6 for k in range(7)]]
      ri = sorted(h[3] for h in hs if h[0] is not None); ri = ri[len(ri) // 2] if ri else 0.0
      if prev: vol += math.pi * ((ri + prev[1]) / 2) ** 2 * (z - prev[0])
      prev = (z, ri)
    ro_ = F['r_out'] * ks; hw = (F['wall_top'] - F['base_h']) * ks; dome = 2 * math.pi * ro_ * (F['crown_z'] - F['wall_top']) * ks
    m = {'wall_area_m2': 2 * math.pi * ro_ * hw + dome, 'wall_t_m': F['wall_t'] * ks, 'chamber_m3': vol + math.pi * prev[1] ** 2 * 0.3 if prev else 0.0,
         'stoke_w_m': F['stoke_w'] * ks, 'flue_r_m': F['flue_r'] * ks}
  if form == 'forge_bellows':
    bm_ = next(x for x in side['movers'] if x['name'] == 'bellows')
    top_ = max((v.z for v in Vs if abs(v.x - size[0] * 0.0 - P_(bm_['pivot']).x) < F['hearth_l'] * ks / 2 and P_(bm_['pivot']).y + 0.25 < v.y < P_(bm_['pivot']).y + 0.2 + F['hearth_w'] * ks), default=0.0)
    m = {'board_l': bm_['board_l'] * ks, 'board_w': bm_['board_w'] * ks, 'open_deg': bm_['open_deg'], 'hearth_top_m': F['hearth_h'] * ks + 0.06}
  if form == 'treadwheel_crane':
    wm = next(x for x in side['movers'] if x['name'] == 'wheel'); lm = next(x for x in side['movers'] if x['name'] == 'load')
    rk, _ = mesh_kg_I(movers['wheel'][0], wm['axis'], wm); lkg, _ = mesh_kg_I(movers['load'][0], lm['axis'], lm)
    lp = P_(lm['pivot']); lhalf = F['load_l'] * ks / 2 + 0.15
    front = max((v.x for v in Vs if v.z < 0.15 and v.x < lp.x - lhalf), default=0.0)
    own = [x for x in side['masses'] if abs(P_(x['frac']).x - lp.x) > lhalf or P_(x['frac']).z > F['load_h'] * ks + 0.7]
    ck = sum(x['rho'] * x['v_m3'] for x in own) * ks ** 3; cx = sum(x['rho'] * x['v_m3'] * P_(x['frac']).x for x in own) * ks ** 3 / max(ck, 1e-6)
    hk = next((f for f in feat_rep if f['name'] == 'hook'), None)
    m = {'wheel_r': wm['wheel_r'] * ks, 'drum_r': wm['drum_r'] * ks, 'journal_r': wm['journal_r'] * ks, 'axle_r': F['axle_r'] * ks, 'rotor_kg': rk,
         'load_kg': lkg, 'crane_kg': ck, 'com_x': cx, 'front_x': front, 'hook_x': hk['pos_m'][0] if hk else lp.x, 'mast_b': F['mast_b'] * ks,
         'mast_h': F['mast_h'] * ks, 'jib_b': F['jib_b'] * ks, 'jib_arm': (F['jib_reach'] - 1.5 + 0.14) * ks, 'drum_len': 0.44 * ks, 'rope_d': F['rope_d'] * ks}
  if form == 'water_mill':
    wm = next(x for x in side['movers'] if x['name'] == 'wheel'); sm = next(x for x in side['movers'] if x['name'] == 'stones')
    rk, _ = mesh_kg_I(movers['wheel'][0], wm['axis'], wm)
    yl_ = P_(sm['pivot']).y; yg_ = yl_ - (0.1 + sm['lantern_r']) * ks
    m = {'wheel_r': wm['wheel_r'] * ks, 'wheel_w': wm['wheel_w'] * ks, 'bucket_depth': wm['bucket_depth'] * ks, 'buckets': wm['buckets'], 'axle_r': F['axle_r'] * ks,
         'gear_r': wm['gear_r'] * ks, 'cogs': wm['cogs'], 'lantern_r': sm['lantern_r'] * ks, 'staves': sm['staves'], 'stone_r': sm['stone_r'] * ks,
         'head_m': (2 * F['wheel_r'] + 0.1 + 0.07) * ks, 'engage_m': (yg_ + 0.13 * ks) - (yl_ - sm['lantern_r'] * ks - 0.018 * ks), 'rotor_kg': rk}
  if form == 'timber_jetty':
    zd_ = (F['water_depth'] + F['deck_above_water']) * ks; yq = size[1] / 2;   # midway between the middle stringers
    hits = []; tops = []
    for i in range(1200):   # deck cover along a line off the centre: 5 mm steps over the middle of the deck
      x = size[0] * 0.2 + size[0] * 0.5 * i / 1199; h = ray_any(V3((x, yq, zd_ + 0.5)), V3((0, 0, -1)), 0.7)
      ok_ = h[0] is not None and h[0].z > zd_ - 0.03; hits.append(ok_)
      if ok_: tops.append(h[0].z)
    run = best = 0
    for ok_ in hits: run = 0 if ok_ else run + 1; best = max(best, run)
    m = {'deck_l': F['deck_l'] * ks, 'deck_w': F['deck_w'] * ks, 'bent_sp': F['bent_sp'] * ks, 'pile_r': F['pile_r'] * ks,
         'pile_free_m': (F['water_depth'] + F['deck_above_water'] - 0.5) * ks, 'stringers': F['stringers'], 'stringer_b': 0.12 * ks, 'stringer_h': 0.2 * ks,
         'plank_w': F['plank_w'] * ks, 'plank_t': 0.05 * ks, 'headstock_span': (F['deck_w'] - 0.24) * ks, 'bollard_r': F['bollard_r'] * ks,
         'bollard_h': F['bollard_h'] * ks, 'deck_above_water': (max(tops) if tops else 0.0) - F['water_depth'] * ks,
         'cover': round(sum(hits) / len(hits), 3), 'max_gap': round(best * size[0] * 0.5 / 1199, 3), 'waterline_m': F['water_depth'] * ks + 0.02}
  if form == 'power_pole':
    za_ = (F['pole_h'] - 0.35) * ks
    m = {'pole_h': max(v.z for v in Vs), 'r_base': F['pole_r_base'] * ks, 'attach_z': za_ + 0.27 * ks, 'phase_gap_m': (F['arm_l'] / 2 - 0.12 - 0.35) * ks,
         'wire_d': F['wire_d'], 'conductors': 3}
  if form == 'rail_track':
    # rail section I from a 1 mm grid across the built rail at mid-length; gauge from rays at head height
    xm_ = size[0] / 2 + F['sleeper_sp'] * ks * 0.5 - 0.02; rails_ = [v for v in Vs if v.z > (F['ballast_h'] + 0.1) * ks]   # the rail prism has vertices only at its ends
    zh0 = max(v.z for v in rails_ if abs(abs(v.y - size[1] / 2) - (F['gauge'] / 2 + 0.034) * ks) < 0.04) - 0.0035 * ks; zr0 = zh0 - 0.143 * ks   # from the head's top down
    cells = []; yc_ = size[1] / 2 + (F['gauge'] / 2 + 0.034) * ks
    for iy in range(-70, 71):
      for iz in range(0, 150):
        y_, z_ = yc_ + iy * 0.001, zr0 + iz * 0.001 + 0.0005
        h1 = bvh.ray_cast(V3((xm_, y_, z_)), V3((1, 0, 0)), 10.0); h2 = bvh.ray_cast(V3((xm_, y_, z_)), V3((-1, 0, 0)), 10.0)
        if h1[0] is not None and h2[0] is not None and h1[1].dot(V3((1, 0, 0))) > 0 and h2[1].dot(V3((-1, 0, 0))) > 0: cells.append(z_)
    A_ = len(cells) * 1e-6; zc_ = sum(cells) / max(1, len(cells)); I_ = sum((z - zc_) ** 2 for z in cells) * 1e-6 + A_ * 1e-6 / 12
    hl = bvh.ray_cast(V3((xm_, size[1] / 2, zh0 - 0.014 * ks)), V3((0, -1, 0)), 3.0); hr = bvh.ray_cast(V3((xm_, size[1] / 2, zh0 - 0.014 * ks)), V3((0, 1, 0)), 3.0)   # gauge is taken 14 mm below the head's top
    m = {'I_rail': max(I_, 1e-9), 'A_rail_cm2': A_ * 1e4, 'c_head': zh0 - zc_, 'gauge_m': (hl[3] + hr[3]) if hl[0] is not None and hr[0] is not None else 0.0,
         'sleeper_sp': F['sleeper_sp'] * ks, 'sleeper_l': F['sleeper_l'] * ks, 'sleeper_w': 0.24 * ks}
  if form == 'warp_loom':
    nw_ = F['threads'] // F['threads_per_weight']; wk = by_mat.get('loom_clay', 0.0) / max(1, nw_)
    allm = side['masses']; tot = sum(x['rho'] * x['v_m3'] for x in allm); cy = sum(x['rho'] * x['v_m3'] * P_(x['frac']).y for x in allm) / max(tot, 1e-9)
    feet = [v.y for v in Vs if v.z < 0.03]
    wb = (F['weight_z'] - F['weight_R'] - F['weight_r']) * ks
    m = {'weight_kg': wk, 'weights': nw_, 'threads_per_weight': F['threads_per_weight'], 'weight_bottom_m': wb, 'beam_r': F['beam_r'] * ks, 'frame_w': F['frame_w'] * ks,
         'com_y': cy, 'foot_y0': min(feet) if feet else 0.0, 'foot_y1': max(feet) if feet else 0.0}
  if form == 'steam_engine':
    fm = next(x for x in side['movers'] if x['name'] == 'flywheel'); _, If = mesh_kg_I(movers['flywheel'][0], fm['axis'], fm)
    m = {'cyl_r': F['cyl_r'] * ks, 'stroke': F['stroke'] * ks, 'rpm': F['rpm'], 'I_fly': If, 'boiler_r': F['boiler_r'] * ks, 'shell_t': F['shell_t']}
  if form == 'dry_stone_wall':
    yc = size[1] / 2; Hm = max(v.z for v in Vs); st_ = [f for f in feat_rep if f['name'].startswith('stile_step')]
    xs_ = st_[0]['pos_m'][0] if st_ else size[0] / 2
    def width(z):
      ws = []
      for i in range(12):
        x = 0.25 + (size[0] - 0.5) * i / 11
        if abs(x - xs_) < 0.5: continue
        h1 = bvh.ray_cast(V3((x, -1.0, z)), V3((0, 1, 0)), size[1] + 2); h2 = bvh.ray_cast(V3((x, size[1] + 1.0, z)), V3((0, -1, 0)), size[1] + 2)
        if h1[0] is not None and h2[0] is not None: ws.append(h2[0].y - h1[0].y)
      ws.sort(); return ws[len(ws) // 2] if ws else 0.0
    Hb_ = (F['height_m'] - F['coping_h']) * ks; nc_ = int(round(Hb_ / ks / F['course_h'])); gr_ = [1.0 - F.get('grade', 0.25) * k / max(1, nc_ - 1) for k in range(nc_)]   # graded courses as forms builds them
    treads = []
    for f in st_:
      x, y, zt = f['pos_m']; h = bvh.ray_cast(V3((x, y, zt + 0.12)), V3((0, 0, -1)), 0.4)
      if h[0] is None: continue
      zr = h[0].z; sy = 1 if y > yc else -1; zq = zr - 0.04
      ht = bvh.ray_cast(V3((x, yc + sy * (size[1] / 2 + 1.0), zq)), V3((0, -sy, 0)), size[1] + 2)
      hf = [bvh.ray_cast(V3((x + dx, yc + sy * (size[1] / 2 + 1.0), zq)), V3((0, -sy, 0)), size[1] + 2) for dx in (-0.6, 0.6)]
      fy = [abs(q[0].y - yc) for q in hf if q[0] is not None]
      if ht[0] is not None and fy: treads.append({'z': zr, 'proj': abs(ht[0].y - yc) - max(fy), 'side': sy})
    grp = []   # one tread per course (a canted stone reads a few cm apart on its two sides): its shorter side
    for t in sorted(treads, key=lambda t: t['z']):
      if grp and t['z'] - grp[-1][0]['z'] < 0.12: grp[-1].append(t)
      else: grp.append([t])
    tr_one = [min(g_, key=lambda t: t['proj']) for g_ in grp]
    cop = max((v.z for v in Vs if abs(v.x - xs_) < 0.3), default=Hm)
    m = {'height_m': Hm, 'base_w': width(0.12), 'top_w': width(Hb_ - 0.08), 'mass_per_m_kg': mass / max(size[0], 1e-6), 'treads': tr_one,
         'tread_b': 0.4 * ks, 'tread_h': min(Hb_ * gr_[k] / sum(gr_) for k in F['stile_courses']) - 0.012, 'coping_top_m': cop}
  if form == 'sett_road':
    yc = size[1] / 2; Wh = F['carriage_w'] / 2 * ks; kw = F['kerb_w'] * ks; wf = F['footway_w'] * ks
    def top(x, y):
      h = bvh.ray_cast(V3((x, y, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0); return h[0].z if h[0] is not None else None
    def top_max(y):   # highest of a few points along the road (a ray may fall in a joint)
      zs = [top(size[0] * (0.3 + 0.4 * i / 9), y) for i in range(10)]; zs = [z for z in zs if z is not None]; return max(zs) if zs else 0.0
    crown = max(top_max(yc + dy) for dy in (-0.15, -0.05, 0.05, 0.15)); chan = (top_max(yc - (Wh - 0.08)) + top_max(yc + (Wh - 0.08))) / 2
    kt = (top_max(yc - Wh - kw / 2) + top_max(yc + Wh + kw / 2)) / 2
    fn_ = top_max(yc - Wh - kw - 0.08); ff_ = top_max(yc - Wh - kw - wf + 0.08)
    gaps = []; steps_ = []
    for yl in (yc - 0.6, yc + 0.35, yc - 1.4):   # 1 mm steps along wheel tracks
      def foot(x):   # a heel/hoof/tyre is ~3 cm wide: the surface under it is the highest of three rays across it
        zz = [top(x, yl + dy) for dy in (0.0, 0.015, 0.03)]; zz = [z for z in zz if z is not None]; return max(zz) if zz else None
      zs = [foot(size[0] * 0.1 + i * 0.001) for i in range(int(size[0] * 0.8 / 0.001))]
      ref = max(z for z in zs if z is not None); run = best = 0; prev = None
      for z in zs:
        low = z is None or z < ref - 0.02 - 0.01; run = run + 1 if low else 0; best = max(best, run)
        if not low:
          if prev is not None and run == 0: steps_.append(abs(z - prev))
          prev = z
      gaps.append(best * 0.001)
    # a lip is a step between neighbouring sett tops: count jumps over 3 mm only where the ray stayed on top faces
    m = {'crown_z': crown, 'channel_z': chan, 'half_w': Wh - 0.08, 'kerb_top': kt, 'footway_near': fn_, 'footway_far': ff_, 'footway_w': wf - 0.16,
         'max_gap_m': max(gaps), 'max_step_m': sorted(steps_)[int(len(steps_) * 0.995)] if steps_ else 0.0, 'sett_d': F['sett_d'] * ks, 'base_t': F['base_t'] * ks}
  if form == 'post_mill':
    sm_ = next(x for x in side['movers'] if x['name'] == 'sails'); st_ = next(x for x in side['movers'] if x['name'] == 'stones'); bm_ = next(x for x in side['movers'] if x['name'] == 'body')
    ax_ = V3(sm_['axis']).normalized(); pv = P_(sm_['pivot']); so = movers['sails'][0]
    R_ = max((((so.matrix_world @ v.co) - pv) - ax_ * ((so.matrix_world @ v.co) - pv).dot(ax_)).length for v in so.data.vertices)
    def low_(p):   # lowest z this point reaches turning round the shaft: its circle's centre minus r x the axis' horizontal share
      d_ = p - pv; c_ = pv + ax_ * d_.dot(ax_); return c_.z - (p - c_).length * math.sqrt(max(0.0, 1 - ax_.z ** 2))
    zlow = min(low_(so.matrix_world @ v.co) for v in so.data.vertices)
    kg_s = mesh_kg_I(so, sm_['axis'], sm_)[0]; kg_st = mesh_kg_I(movers['stones'][0], st_['axis'], st_)[0]; kg_b = mesh_kg_I(movers['body'][0], bm_['axis'], bm_)[0]
    tl = next((f for f in feat_rep if f['name'] == 'tail_pole'), None); ctr = P_(bm_['pivot'])
    Bl, zs_, zr_ = F['body_l'] * ks, (F['floor_z'] - 0.2) * ks, F['ridge_z'] * ks
    m = {'sail_r': R_, 'hub_z': pv.z, 'clear_m': zlow, 'cogs': sm_['cogs'], 'staves': st_['staves'], 'brake_r': sm_['brake_r'] * ks, 'lantern_r': st_['lantern_r'] * ks,
         'mass_total_kg': mass, 'mass_turning_kg': kg_s + kg_st + kg_b, 'pier_r': F['pier_r'] * ks, 'body_area_m2': Bl * (zr_ - zs_) * 0.9, 'body_z': (zs_ + zr_) / 2,
         'sail_frames_m2': 4 * (R_ - 1.1 * ks) * (0.42 + 0.95) * ks, 'post_r': F['post_r'] * ks, 'quarter_top_z': F['quarter_top_z'] * ks, 'post_top_z': F['post_top_z'] * ks,
         'tail_arm_m': (V3((tl['pos_m'][0], tl['pos_m'][1], 0)) - V3((ctr.x, ctr.y, 0))).length if tl else 0.0}
  if form == 'lift_pump':
    hm = next(x for x in side['movers'] if x['name'] == 'handle'); rm = next(x for x in side['movers'] if x['name'] == 'rod')
    pv = P_(hm['pivot']); gr = next((f for f in feat_rep if f['name'] == 'handle'), None); tr_ = next((f for f in feat_rep if f['name'] == 'trough'), None)
    rod_x = P_(rm['pivot']).x
    m = {'bore_r': F['bore_r'] * ks, 'stroke_m': rm['travel_m'] * ks, 'lever_long': abs(gr['pos_m'][0] - pv.x) if gr else 0.0, 'lever_short': abs(rod_x - pv.x),
         'spout_z': F['spout_h'] * ks, 'water_depth_m': F['water_depth_m'], 'trough_l': (F['trough_w'] - 0.17) * (F['trough_l'] - 0.17) * (F['trough_h'] - 0.09) * 1000 * ks ** 3}
  if form == 'bow_drill':
    sm = next(x for x in side['movers'] if x['name'] == 'spindle'); bw_ = next(x for x in side['movers'] if x['name'] == 'bow')
    kg_s, I_s = mesh_kg_I(movers['spindle'][0], sm['axis'], sm)
    m = {'spindle_r': sm['journal_r'] * ks, 'wrap_r': sm['couple']['r'] * ks, 'stroke_m': bw_['travel_m'] * ks, 'spindle_kg': kg_s, 'spindle_I_kgm2': I_s,
         'spindle_l': F['spindle_l'] * ks, 'socket_edge_m': F['socket_edge_m'] * ks, 'bow_kg': mesh_kg_I(movers['bow'][0], bw_['axis'], bw_)[0]}
  if form == 'pump_drill':
    MVn = {x['name']: x for x in side['movers']}; I_ = {}; kg_ = {}
    for n_ in ('spindle', 'flywheel', 'wound', 'bar'): kg_[n_], I_[n_] = mesh_kg_I(movers[n_][0], MVn[n_]['axis'], MVn[n_])
    cp_ = MVn['bar']['couple']
    m = {'I_turning_kgm2': I_['spindle'] + I_['flywheel'] + I_['wound'], 'I_flywheel_kgm2': I_['flywheel'], 'flywheel_kg': kg_['flywheel'], 'bar_kg': kg_['bar'],
         'turning_kg': kg_['spindle'] + kg_['flywheel'] + kg_['wound'], 'stroke_m': MVn['bar']['travel_m'] * ks, 'wound_rad': cp_['wound_rad'], 'wrap_r': cp_['r'] * ks,
         'spindle_r': MVn['spindle']['journal_r'] * ks}
  if form == 'fire_plough':
    sh_ = next(x for x in side['movers'] if x['name'] == 'shaft')
    m = {'groove_w': F['groove_w'] * ks, 'groove_d': F['groove_d'] * ks, 'groove_l': (F['groove_x'][1] - F['groove_x'][0]) * ks, 'tip_r': sh_['tip_r'] * ks,
         'stroke_m': sh_['travel_m'] * ks, 'shaft_deg': F['shaft_deg'], 'shaft_kg': mesh_kg_I(movers['shaft'][0], sh_['axis'], sh_)[0]}
  if form == 'canal_lock':
    MVn = {x['name']: x for x in side['movers']}; kgs = {n_: mesh_kg_I(movers[n_][0], MVn[n_]['axis'], MVn[n_])[0] for n_ in MVn}
    m_ = math.radians(F['mitre_deg']); yh_ = F['chamber_w'] / 2 + F['recess_m'] - 0.22; Lg_ = (yh_ - 0.037) / math.cos(m_)
    Zs_ = F['floor_t'] + F['rise_m']; zt_ = F['floor_t'] + F['depth_m'] + F['rise_m'] + F['freeboard_m'] + F['gate_above_m']
    nr_ = lambda zb: max(3, int((zt_ - zb) / 0.55))
    pk = lambda nm: sum(kgs[k] for k in kgs if k.startswith(nm + '_paddle'))
    m = {'chamber_w': F['chamber_w'] * ks, 'chamber_l': F['chamber_l'] * ks, 'rise': F['rise_m'] * ks, 'depth': F['depth_m'] * ks, 'leaf_l': Lg_ * ks,
         'top_l': (2 * yh_ - 0.03) * ks, 'mitre_deg': F['mitre_deg'], 'rail_t': F['rail_t'] * ks, 'rail_h': 0.18 * ks, 'rails': nr_(F['floor_t'] + 0.012),
         'rails_top': nr_(Zs_ + 0.012), 'leaf_kg': kgs['leaf_low_l'] + pk('leaf_low_l'), 'top_kg': kgs['leaf_top'] + pk('leaf_top'), 'heel_r': F['heel_r'] * ks,
         'beam_arm': (F['beam_l'] - 0.15) * ks, 'beam_z_above_path': (F['gate_above_m'] + 0.18) * ks, 'paddle_a': F['culvert_a'] * ks * ks,
         'n_top': sum(1 for k in MVn if k.startswith('leaf_top_paddle')), 'n_low': sum(1 for k in MVn if k.startswith('leaf_low_') and '_paddle' in k),
         'paddle_kg': kgs.get('leaf_top_paddle1', 10.0), 'paddle_head_top': (F['depth_m'] - 0.45 - 0.012) * ks, 'paddle_head_low': F['rise_m'] * ks,
         'pinion_r': F['pinion_r'], 'gear_ratio': F['gear_ratio'], 'key_r': F['key_r'], 'freeboard': F['freeboard_m'] * ks}
  if form == 'brick_kiln':
    # the chamber from the model: level rays from its centre above the setting find the wall faces; a ray down finds the platting
    c0 = V3((size[0] / 2, size[1] / 2, (F['wall_h'] - 0.25) * ks)); dist = {}
    for nm_, d_ in (('px', (1, 0, 0)), ('nx', (-1, 0, 0)), ('py', (0, 1, 0)), ('ny', (0, -1, 0))):
      h_ = bvh.ray_cast(c0, V3(d_), 6.0); dist[nm_] = h_[3] if h_[0] is not None else 0.0
    hd = bvh.ray_cast(V3((size[0] / 2 + 0.3 * ks, size[1] / 2 + 0.2 * ks, size[2] + 1.0)), V3((0, 0, -1)), size[2] + 2.0)
    Li_, Wi_ = dist['px'] + dist['nx'], dist['py'] + dist['ny']; t_ = ((F['inner_w'] + 2 * F['wall_t']) * ks - Wi_) / 2   # outer from the spec's wall line (the hack and wood stick out past it)
    Lo_, Wo_ = Li_ + 2 * t_, Wi_ + 2 * t_; Hw_ = F['wall_h'] * ks
    m = {'inner_l': Li_, 'inner_w': Wi_, 'wall_h': Hw_, 'wall_t': t_, 'set_h': (size[2] + 1.0 - hd[3]) - F['brick'][2] if hd[0] is not None else 0.0,
         'set_share': F['set_share'], 'n_fire': sum(1 for x in side['movers'] if x['name'].startswith('fire_door_')), 'fire_w': F['fire_w'] * ks, 'wicket_w': F['wicket_w'] * ks,
         'brick': [b_ * ks for b_ in F['brick']], 'outer_area_m2': 2 * (Lo_ + Wo_) * Hw_, 'wall_kg': by_mat.get('kiln_brick', 0.0) + by_mat.get('kiln_brick_sooty', 0.0)}
  if form == 'stone_bridge':
    # the arch from the model: level rays under it find the abutment faces (span), a ray up finds the crown of the soffit
    cx_, cy_ = size[0] / 2, size[1] / 2; zq = (F['spring_z'] - 0.3) * ks; R_b = ((F['span_m'] / 2) ** 2 + F['rise_m'] ** 2) / (2 * F['rise_m']) * ks
    hl = bvh.ray_cast(V3((cx_, cy_, zq)), V3((-1, 0, 0)), size[0]); hr = bvh.ray_cast(V3((cx_, cy_, zq)), V3((1, 0, 0)), size[0])
    hu = bvh.ray_cast(V3((cx_ + 0.11 * ks, cy_ + 0.9 * ks, (F['water_z'] + 0.2) * ks)), V3((0, 0, 1)), size[2])   # off the crown joint of the middle row
    span_ = (hl[3] if hl[0] is not None else 0.0) + (hr[3] if hr[0] is not None else 0.0)
    m = {'span': span_, 'rise': (hu[0].z - F['spring_z'] * ks + (R_b - math.sqrt(R_b * R_b - (0.11 * ks) ** 2))) if hu[0] is not None else 0.0, 'ring_d': F['ring_d'] * ks, 'spring_z': F['spring_z'] * ks,
         'abut_t': F['abut_t'] * ks, 'bank_z': F['bank_z'] * ks, 'hump': F['hump_m'] * ks, 'barrel_w': F['barrel_w'] * ks, 'parapet_t': F['parapet_t'] * ks,
         'parapet_h': F['parapet_h'] * ks, 'road_w': (F['barrel_w'] - 2 * F['parapet_t']) * ks}
  if form == 'street_lamp':
    lw_ = (F['lant_bot'] + F['lant_top']) * math.sqrt(2) / 2   # a side's mean width (corners on the diagonals)
    m = {'post_h': F['post_h'] * ks, 'shaft_r': F['shaft_r'] * ks, 'wall_t': F['wall_t'] * ks, 'crit_z': (0.083 + 0.72) * ks, 'lant_w': lw_ * ks, 'lant_h': F['lant_h'] * ks,
         'arm_z': (F['post_h'] - 0.3) * ks, 'cock_z': (F['post_h'] - 0.15) * ks, 'lumens': F['lumens'], 'spacing': F['spacing_m']}
  if form == 'hand_press':
    MVn = {x['name']: x for x in side['movers']}; bk_ = mesh_kg_I(movers['bed'][0], MVn['bed']['axis'], MVn['bed'])[0] + mesh_kg_I(movers['tympan'][0], MVn['tympan']['axis'], MVn['tympan'])[0]
    m = {'crank_r': F['crank_r'] * ks, 'toggle_a': F['toggle_a'] * ks, 'toggle_l': F['toggle_l'] * ks, 'pull_deg': F['pull_deg'], 'bar_l': F['bar_l'] * ks, 'forme_m2': 0.46 * 0.36 * ks * ks,
         'head_span': 2 * F['cheek_y'] * ks, 'head_b': 0.24 * ks, 'head_h': 0.2 * ks, 'bed_kg': bk_, 'drum_r': F['drum_r'] * ks}
  if form == 'bloomery':
    bm_ = next(x for x in side['movers'] if x['name'] == 'bellows_l'); wt_ = (F['base_r'] + F['top_r']) / 2 - F['inner_r']
    m = {'inner_r': F['inner_r'] * ks, 'shaft_h': (F['shaft_h'] - F['floor_z']) * ks, 'wall_t': wt_ * ks, 'tuyere_z': F['tuyere_z'] * ks, 'tuyere_deg': F['tuyere_deg'],
         'tap_top': F['tap_h'] * ks, 'board_l': bm_['board_l'] * ks, 'board_w': bm_['board_w'] * ks, 'open_deg': bm_['open_deg'], 'n_bellows': sum(1 for x in side['movers'] if x['name'].startswith('bellows'))}
  if form == 'palisade':
    MVn = {x['name']: x for x in side['movers']}; lk_ = mesh_kg_I(movers['gate_l'][0], MVn['gate_l']['axis'], MVn['gate_l'])[0]
    D_ = MVn['drawbar']['travel_m'] * ks
    m = {'height_m': F['height_m'] * ks, 'log_r': F['log_r'] * ks, 'gap_m': F['gap_m'] * ks, 'embed_m': F['planted_m'], 'gate_w': F['gate_w'] * ks, 'leaf_kg': lk_,
         'bar_b': F['bar_b'] * ks, 'bar_h': F['bar_h'] * ks, 'bar_span': D_ + 0.8 * ks, 'walk_z': (F['walk_z'] + 0.038) * ks}
  if form == 'dynamo':
    am_ = next(x for x in side['movers'] if x['name'] == 'armature')
    m = {'arm_r': F['arm_r'] * ks, 'arm_l': F['arm_l'] * ks, 'gap': F['gap_m'] * ks, 'pulley_r': F['pulley_r'] * ks, 'shaft_r': F['shaft_r'] * ks, 'rotor_kg': mesh_kg_I(movers['armature'][0], am_['axis'], am_)[0]}
  if form == 'stepping_stones':
    cx_, cy_ = size[0] / 2, size[1] / 2; tops = []
    for x_ in F['stone_x']:
      h_ = bvh.ray_cast(V3((cx_ + x_ * ks, cy_, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0); tops.append(h_[0].z if h_[0] is not None else 0.0)
    sm_ = (F['stone_w'] * 0.95) * (F['stone_l'] * 0.95) * (F['water_z'] + F['top_above'] - 0.015 - F['bed_z']) * 0.8 * 2650   # lightest stone: smallest jitter, rounded edges ~0.8 of the box
    m = {'tops': tops, 'xs': [x_ * ks for x_ in F['stone_x']], 'bank_edges': [-F['stream_w'] / 2 * ks, F['stream_w'] / 2 * ks], 'water_z': F['water_z'] * ks, 'bed_z': F['bed_z'] * ks,
         'stone_w': F['stone_w'] * 0.95 * ks, 'stone_kg': sm_ * ks ** 3}
  if form == 'aqueduct':
    # the middle arch from the model: level rays from its centre find the pier faces (span); a ray down the channel finds the water
    cx_, cy_ = size[0] / 2, size[1] / 2; zq = (F['spring_z'] - 0.5) * ks
    hl = bvh.ray_cast(V3((cx_, cy_ + 0.3 * ks, zq)), V3((-1, 0, 0)), size[0]); hr = bvh.ray_cast(V3((cx_, cy_ + 0.3 * ks, zq)), V3((1, 0, 0)), size[0])
    hw = bvh.ray_cast(V3((cx_ + 0.37 * ks, cy_, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0)
    wd_ = (hw[0].z - F['top_z'] * ks) if hw[0] is not None else 0.0
    m = {'span': (hl[3] if hl[0] is not None else 0.0) + (hr[3] if hr[0] is not None else 0.0), 'ring_d': F['ring_d'] * ks, 'pier_t': F['pier_t'] * ks, 'spring_z': F['spring_z'] * ks,
         'top_z': F['top_z'] * ks, 'barrel_w': F['barrel_w'] * ks, 'channel_w': F['channel_w'] * ks, 'wall_h': F['wall_h'] * ks, 'water_d': wd_}
  if form == 'animal_mill':
    rv_ = next(x for x in side['movers'] if x['name'] == 'runner'); rc_ = lambda z: F['meta_r'] - (z - F['meta_base']) * (F['meta_r'] - 0.06) / (F['meta_top'] - F['meta_base'])
    r0_, r1_ = rc_(F['meta_top']) + F['grind_gap'], F['hopper_r'] - 0.05; h_ = F['hopper_z'] - F['meta_top']
    m = {'sweep_r': F['sweep_r'] * ks, 'push_r': F['push_r'] * ks, 'bar_z': F['bar_z'] * ks, 'bar_r': F['bar_r'] * ks, 'socket_out': F['socket_out'] * ks,
         'runner_kg': mesh_kg_I(movers['runner'][0], rv_['axis'], rv_)[0], 'cone_deg': math.degrees(math.atan((F['meta_r'] - 0.06) / (F['meta_top'] - F['meta_base']))),
         'grind_r': (rc_(F['runner_z']) + 0.06) / 2 * ks, 'hopper_m3': math.pi * h_ / 3 * (r0_ ** 2 + r0_ * r1_ + r1_ ** 2) * ks ** 3}
  if form == 'oil_derrick':
    gz_ = F['girt_z']; tk_ = sum(x['rho'] * x['v_m3'] for x in side['masses']) * ks ** 3
    m = {'head_arm': F['head_arm'] * ks, 'tail_arm': F['tail_arm'] * ks, 'crank_r': F['crank_r'] * ks, 'beam_b': F['beam_b'] * ks, 'beam_h': F['beam_h'] * ks, 'leg_b': F['leg_b'] * ks,
         'girt_gap': max(b_ - a_ for a_, b_ in zip(gz_, gz_[1:])) * ks, 'derrick_h': F['derrick_h'] * ks, 'base_half': F['base_half'] * ks, 'top_half': F['top_half'] * ks, 'total_kg': tk_,
         'guy_z': F['guy_z'] * ks, 'guy_d': F['guy_d'] * ks, 'n_guys': 4}
  if form == 'anvil':
    hf_ = bvh.ray_cast(V3((0.1 * ks, (F['stump_r'] + 0.035) * ks, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0)   # over the heel (model min corner at 0; the stump foot sets min y)
    ir_ = sum(x['rho'] * x['v_m3'] for x in side['masses'] if x['rho'] >= 7000) * ks ** 3; wd_ = sum(x['rho'] * x['v_m3'] for x in side['masses'] if x['rho'] < 7000) * ks ** 3
    m = {'anvil_kg': ir_ - F['hammer_kg'] * 0.95, 'stump_kg': wd_, 'face_z': hf_[0].z if hf_[0] is not None else 0.0, 'stump_r': F['stump_r'] * ks}
  if form == 'town_gate':
    # the passage from the model: level rays from its middle find the jambs; a ray up (off the key joint) finds the soffit
    cx_, cy_ = size[0] / 2, size[1] / 2 - 0.3 * ks
    hl = bvh.ray_cast(V3((cx_, cy_, 2.0 * ks)), V3((-1, 0, 0)), size[0]); hr = bvh.ray_cast(V3((cx_, cy_, 2.0 * ks)), V3((1, 0, 0)), size[0])
    hu = bvh.ray_cast(V3((cx_ + 0.11 * ks, cy_, 0.3)), V3((0, 0, 1)), size[2])
    MVn = {x['name']: x for x in side['movers']}
    m = {'gate_w': (hl[3] if hl[0] is not None else 0.0) + (hr[3] if hr[0] is not None else 0.0), 'head_m': hu[0].z if hu[0] is not None else 0.0, 'wall_h': F['wall_h'] * ks,
         'wall_t': F['wall_t'] * ks, 'ring_d': F['ring_d'] * ks, 'leaf_kg': mesh_kg_I(movers['gate_l'][0], MVn['gate_l']['axis'], MVn['gate_l'])[0], 'bar_b': F['bar_b'] * ks, 'bar_h': F['bar_h'] * ks}
  if form == 'tower_crane':
    # moments about the mast axis from every weighed part (the footing's centroid marks the axis)
    MS_ = [(P_(x['frac']), x['rho'] * x['v_m3'] * ks ** 3) for x in side['masses']]; ft_ = [p_ for p_, kg_ in MS_ if p_.z < F['footing_t'] * ks * 0.9 and kg_ > 1000]
    ax_ = sum(p_.x for p_ in ft_) / max(len(ft_), 1); top_ = (F['mast_h'] + 0.2) * ks
    m = {'total_kg': sum(kg_ for _, kg_ in MS_), 'dead_moment_kgm': sum(kg_ * (p_.x - ax_) for p_, kg_ in MS_), 'slew_kg': sum(kg_ for p_, kg_ in MS_ if p_.z > top_),
         'jib_kg': sum(kg_ for p_, kg_ in MS_ if p_.z > top_ and p_.x - ax_ > 1.0 * ks), 'tip_r': size[0] - ax_ - 0.6 * ks, 'footing_half': F['footing_b'] / 2 * ks,
         'footing_area': (F['footing_b'] * ks) ** 2, 'mast_b': F['mast_b'] * ks, 'panel': F['panel'] * ks, 'jib_h': F['jib_h'] * ks, 'jib_panel': F['jib_panel'] * ks}
  if form == 'quay_wall':
    # the wall's own section (spec outline x scale), its weight per metre and centroid from the toe; height from a ray onto the coping
    H_, bt_, B_, T_ = F['wall_h'], F['batter'], F['base_w'], F['top_w']; bo_ = bt_ * H_
    pts_ = [(0.0, 0.0), (B_, 0.0), (bo_ + T_, H_), (bo_ - 0.08, H_), (bo_ - 0.08, H_ - 0.3), (bt_ * (H_ - 0.3), H_ - 0.3)]
    A_ = 0.5 * sum(pts_[i][0] * pts_[(i + 1) % 6][1] - pts_[(i + 1) % 6][0] * pts_[i][1] for i in range(6))
    xg_ = sum((pts_[i][0] + pts_[(i + 1) % 6][0]) * (pts_[i][0] * pts_[(i + 1) % 6][1] - pts_[(i + 1) % 6][0] * pts_[i][1]) for i in range(6)) / (6 * A_)
    zw_ = F['water_z']; sub_ = min(1.0, zw_ / H_) * 0.8   # share of the section under water (buoyant), the batter keeps it rough
    hq_ = bvh.ray_cast(V3(((F['sea_x'] + bo_ + 0.15) * ks, size[1] / 2 + 0.7 * ks, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0)
    m = {'wall_h': hq_[0].z if hq_[0] is not None else 0.0, 'base_w': B_ * ks, 'top_w': T_ * ks, 'batter': bt_, 'wall_kn_m': A_ * ks * ks * (F['density'] * (1 - sub_) + (F['density'] - 1000) * sub_) * 9.80665 / 1000,
         'wall_xg': xg_ * ks, 'water_z': zw_ * ks, 'bollard_d': 0.2 * ks,
         'wedge_kn_m': 0.5 * (B_ - bo_ - T_) * H_ * ks * ks * F['fill_kn_m3'], 'wedge_xg': (bo_ + T_ + (B_ - bo_ - T_) * 2 / 3) * ks}
  if form == 'oil_pipeline':
    # the line's outside diameter from two rays at mid span (down onto its crown, up onto its belly); spans between
    # everything that carries it (supports + the valve pier); the H column as built (spec section x scale)
    xm_ = (F['support_x'][1] + F['support_x'][2]) / 2 * ks; hits_ = [(h_[0].z, y_) for y_ in [k_ * 0.01 for k_ in range(int(size[1] * 100))]
                                                                   for h_ in [bvh.ray_cast(V3((xm_, y_, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0)] if h_[0] is not None]
    yc_ = max(hits_)[1] if hits_ else size[1] / 2   # the crown: the line's highest point across the right of way
    up_ = bvh.ray_cast(V3((xm_, yc_, size[2] + 0.5)), V3((0, 0, -1)), size[2] + 1.0); dn_ = bvh.ray_cast(V3((xm_, yc_, -0.5)), V3((0, 0, 1)), size[2] + 1.0)
    D_ = (up_[0].z - dn_[0].z) if up_[0] is not None and dn_[0] is not None else 0.0
    xs_ = sorted(F['support_x'] + [F['valve_x']]); b_, h_, tf_, tw_ = 0.3 * ks, 0.3 * ks, 0.019 * ks, 0.011 * ks
    zb_ = (dn_[0].z if dn_[0] is not None else 0.0) - F['shoe_h'] * ks
    m = {'pipe_d': D_, 'pipe_t': F['pipe_t'] * ks, 'span_m': max(b - a for a, b in zip(xs_, xs_[1:])) * ks,
         'pipe_kg_m': by_mat.get('pipe_paint', 0.0) / max(1e-6, (F['length'] - 1.206) * ks), 'col_A': 2 * b_ * tf_ + (h_ - 2 * tf_) * tw_,
         'col_I': 2 * tf_ * b_ ** 3 / 12 + (h_ - 2 * tf_) * tw_ ** 3 / 12, 'col_h': zb_ - F['beam_h'] * ks - 0.431 * ks,
         'beam_kg': (2 * F['beam_b'] * 0.019 + (F['beam_h'] - 0.038) * 0.011) * ks * ks * (2 * F['col_y'] + 0.34) * ks * 7850,
         'footing_m2': (0.75 * ks) ** 2, 'footing_kg': 0.75 * 0.75 * 0.4 * ks ** 3 * 2400, 'shoe_l': F['shoe_l'] * ks, 'beam_b': F['beam_b'] * ks, 'wheel_r': 0.285 * ks}
  if form == 'dish_antenna':
    # the dish's mass and where its centre of mass sits from the elevation axis (the drive holds the difference); the
    # whole antenna's mass for the storm check; the reflector's width from the build
    em_ = next(x for x in side['movers'] if x['name'] == 'elevation'); eo_ = movers['elevation'][0]
    ekg_, _ = mesh_kg_I(eo_, em_['axis'], em_); cg_ = MOM.get(eo_.name, V3()) / max(ekg_, 1e-6)
    m = {'dish_d': size[1], 'el_kg': ekg_, 'el_cg_m': math.hypot(cg_.x, cg_.z), 'total_kg': mass, 'el_axis_z': P_(em_['pivot']).z,
         'footing_half': 3.0 * ks, 'footing_m2': (6.0 * ks) ** 2, 'pedestal_r': 1.2 * ks, 'depth_m': (F['dish_d'] / 2) ** 2 / (4 * F['focal_m']) * ks}
  if form == 'line_shaft':
    # belt centre distances from where the built shafts' axes are (mover pivots); radii and widths as built (spec x scale)
    pv_ = {x['name']: P_(x['pivot']) for x in side['movers']}; PL_ = F['pulleys']; ls_ = pv_['line_shaft']
    cd_ = lambda a: math.hypot(pv_[a].y - ls_.y, pv_[a].z - ls_.z)
    hx_ = sorted(F['hanger_x'])
    m = {'r_motor': F['motor_r'] * ks, 'r_drive': PL_['drive'][1] * ks, 'r_lathe_p': PL_['lathe'][1] * ks, 'r_cone': F['cone_r'][-1] * ks, 'r_grind_p': PL_['grinder'][1] * ks,
         'r_grinder': F['grinder_pulley_r'] * ks, 'wheel_r': F['wheel_r'] * ks, 'C_motor': cd_('motor'), 'C_lathe': cd_('lathe_spindle'), 'C_grinder': cd_('grinder'),
         'w_drive': (PL_['drive'][2] - 0.02) * ks, 'w_lathe': (PL_['lathe'][2] - 0.02) * ks, 'w_grinder': (PL_['grinder'][2] - 0.02) * ks, 'shaft_d': F['shaft_d'] * ks,
         'span_m': max(b - a for a, b in zip(hx_, hx_[1:])) * ks, 'heavy_kg': max(by_mat.get('pulley_iron', 0.0) * 0.6, 1.0)}
  if form == 'robot_cell':
    # link lengths from the built joint pivots; each link's mass and centre of mass from its own joint (MOM); the
    # turret's own inertia about the base axis; pick/place points and guarding from the build (spec x scale)
    pv_ = {x['name']: P_(x['pivot']) for x in side['movers']}; mvn_ = {x['name']: x for x in side['movers']}
    def kc_(n_):
      kg_, I_ = mesh_kg_I(movers[n_][0], mvn_[n_]['axis'], mvn_[n_]); c_ = MOM.get(movers[n_][0].name, V3()) / max(kg_, 1e-6); return kg_, I_, math.hypot(c_.x, c_.z)
    ua_, fa_, wr_, tl_, tu_ = kc_('upper_arm'), kc_('forearm'), kc_('wrist'), kc_('tool'), kc_('turret'); j1_ = pv_['turret']
    sh_, el_, wp_ = pv_['upper_arm'], pv_['forearm'], pv_['wrist']; xz_ = lambda a, b: math.hypot(a.x - b.x, a.z - b.z)
    m = {'shoulder_x': math.hypot(sh_.x - j1_.x, 0.0), 'shoulder_z': sh_.z, 'upper_l': xz_(el_, sh_), 'fore_l': xz_(wp_, el_), 'tool_l': F['tool_l'] * ks,
         'ua_kg': ua_[0], 'ua_cg': ua_[2], 'fa_kg': fa_[0], 'fa_cg': fa_[2], 'wrist_kg': wr_[0] + tl_[0], 'turret_I': tu_[1],
         'robot_kg': ua_[0] + fa_[0] + wr_[0] + tl_[0] + tu_[0], 'base_kg': by_mat.get('ped_hollow', 0.0) + by_mat.get('valve_paint', 0.0),
         'pick_r': math.hypot(F['tote_x'][0], F['conv_y']) * ks,   # build frame: the base axis is its origin
         'pick_z': (0.8 + 0.06 + 0.011 + 0.003 + 0.25) * ks,
         'place_r': math.hypot(F['pallet_xy'][0], F['pallet_xy'][1]) * ks, 'place_z': (0.156 + 0.25) * ks, 'tote_gap': abs(F['tote_x'][0] - F['tote_x'][1]) * ks,
         'fence_r': (F['fence_half'] - 0.03) * ks, 'mesh_open': (F['mesh_pitch'] - F['mesh_wire']) * ks, 'fence_h': F['fence_h'] * ks, 'bottom_gap': 0.18 * ks,
         'gate_clear': (F['fence_half'] - 0.03) * ks - (F['shoulder_x'] + F['upper_l'] + F['fore_l'] + F['tool_l']) * ks,
         'pedestal_r': F['pedestal_r'] * ks, 'pedestal_t': F['pedestal_t'] * ks, 'bolt_half': F['bolt_half'] * ks, 'plate_half': 0.4 * ks}
  if form == 'launch_tower':
    # the rocket's axis on the table (build origin: the pad's corner sets the frame); every built point above the
    # clamps keeps off the rocket envelope at rest; each arm swung to its far end reaches the skin; the tower face's
    # solidity from rays that stop before its back face; hole and deflector from rays off the axis
    ax_ = V3((-F['pad_x'][0] * ks, F['pad_half_y'] * ks, 0)); ztop_ = (F['table_z'] + 0.9) * ks
    def rad_(p_): return math.hypot(p_.x - ax_.x, p_.y - ax_.y)
    rest_ = min([rad_(v.co) for v in L0.data.vertices if v.co.z > ztop_] + [rad_(m_[0].matrix_world @ v.co) for m_ in movers.values() for v in m_[0].data.vertices if (m_[0].matrix_world @ v.co).z > ztop_])
    mvn_ = {x['name']: x for x in side['movers']}
    def swung_(n_):
      o_ = movers[n_][0]; pv = P_(mvn_[n_]['pivot']); a_ = math.radians(mvn_[n_]['range_deg'][1] if mvn_[n_]['range_deg'][1] != 0 else mvn_[n_]['range_deg'][0])
      R_ = Matrix.Translation(pv) @ Matrix.Rotation(a_, 4, 'Z') @ Matrix.Translation(-pv)
      # face centres too: a flat tip face has its corners off the centreline
      ws_ = [o_.matrix_world @ v.co for v in o_.data.vertices] + [o_.matrix_world @ f_.center for f_ in o_.data.polygons]; kg_, I_ = mesh_kg_I(o_, mvn_[n_]['axis'], mvn_[n_])
      return min(rad_(R_ @ w_) for w_ in ws_), max(math.hypot(w_.x - pv.x, w_.y - pv.y) for w_ in ws_), kg_, I_
    cr_, um_ = swung_('crew_arm'), swung_('umbilical_arm')
    xt_ = ax_.x + F['tower_x'] * ks; Bh_ = F['tower_b'] / 2 * ks; lh_ = F['leg_b'] / 2 * ks; hits_ = tot_ = 0; st_ = 0.25 * ks
    for i_ in range(int((2 * (Bh_ + lh_)) / st_)):
      for j_ in range(int((F['tower_h'] - F['pad_t']) * ks / st_)):
        o_ = V3((xt_ - Bh_ - lh_ + (i_ + 0.5) * st_, ax_.y - Bh_ - 2.0 * ks, F['pad_t'] * ks + (j_ + 0.5) * st_)); tot_ += 1
        if bvh.ray_cast(o_, V3((0, 1, 0)), 2.0 * ks + lh_ - 0.01)[0] is not None: hits_ += 1
    zt_ = (F['table_z'] - F['table_t'] / 2) * ks; hr_ = bvh.ray_cast(V3((ax_.x, ax_.y, zt_)), V3((1, 0, 0)), 10 * ks)
    hd_ = bvh.ray_cast(V3((ax_.x, ax_.y, (F['table_z'] - F['table_t']) * ks - 0.01)), V3((0, 0, -1)), 20 * ks)
    m = {'rest_r': rest_, 'crew_swung_r': cr_[0], 'umb_swung_r': um_[0], 'crew_l': cr_[1], 'umb_l': um_[1], 'crew_kg': cr_[2], 'umb_kg': um_[2], 'umb_I': um_[3],
         'crew_h': 2.4 * ks, 'umb_h': 1.2 * ks, 'solidity': hits_ / max(tot_, 1), 'tower_b': F['tower_b'] * ks, 'tower_h': (F['tower_h'] - F['pad_t']) * ks,
         'tower_kg': by_mat.get('tower_paint', 0.0) + by_mat.get('grating', 0.0) + by_mat.get('galv_steel', 0.0) + by_mat.get('arm_paint', 0.0),
         'leg_b': F['leg_b'] * ks, 'leg_t': F['leg_t'] * ks, 'panel_m': F['level_dz'] * ks, 'hole_r': (hr_[0] - V3((ax_.x, ax_.y, zt_))).length if hr_[0] is not None else 0.0,
         'deflector_top': hd_[0].z if hd_[0] is not None else 0.0, 'table_under': (F['table_z'] - F['table_t']) * ks, 'col_a': (1.0 * ks) ** 2}
  if form == 'runway':
    # a ray down every 5 cm across the section between joints and lights: the runway is where it hits the slab tops
    # (paint included), the overall width wherever it hits paving; shoulder drop from rays either side of the edge;
    # the edge light from a ray down onto its lens
    xr_ = 12.5 * ks; ys_ = [k_ * 0.05 for k_ in range(int(size[1] / 0.05) + 1)]; hz_ = []
    for y_ in ys_:
      h_ = bvh.ray_cast(V3((xr_, y_, size[2] + 1.0)), V3((0, 0, -1)), size[2] + 2.0); hz_.append(h_[0].z if h_[0] is not None else None)
    ht_ = F['slab_t'] * ks; yc_ = size[1] / 2
    wd_ = [y_ for y_, z_ in zip(ys_, hz_) if z_ is not None and z_ > ht_ - 0.01]; ov_ = [y_ for y_, z_ in zip(ys_, hz_) if z_ is not None and z_ > 0.05]
    ze_ = lambda y_: (bvh.ray_cast(V3((xr_, y_, size[2] + 1.0)), V3((0, 0, -1)), size[2] + 2.0)[0] or V3((0, 0, 0))).z
    eg_ = yc_ + F['width'] / 2 * ks; yl_ = yc_ + (F['width'] / 2 + F['light_off']) * ks
    hl_ = bvh.ray_cast(V3((F['light_x'][0] * ks, yl_, size[2] + 1.0)), V3((0, 0, -1)), size[2] + 2.0)
    m = {'width': (max(wd_) - min(wd_) + 0.05) if wd_ else 0.0, 'overall': (max(ov_) - min(ov_) + 0.05) if ov_ else 0.0, 'slab_t': ht_, 'joint_m': F['slab_l'] * ks,
         'drop': ze_(eg_ - 0.15) - ze_(eg_ + 0.5), 'light_h': (hl_[0].z - ze_(yl_ + 0.5)) if hl_[0] is not None else 0.0, 'light_off': (yl_ - eg_)}
  if form == 'motorway':
    # rays down through the + carriageway at a lane centre (every surface: the layer tops and bottoms), across it for
    # the crossfall, onto the barrier top and the median, onto the guardrail top and the verge beside it, down the batter
    yc0_ = size[1] / 2; xr_ = 7.0 * ks; Ye_ = F['carriage_out'] * ks; Ym_ = F['median_half'] * ks
    def zs_(y_):
      zz_, o_ = [], V3((xr_, yc0_ + y_, size[2] + 1.0))
      for _ in range(12):
        h_ = bvh.ray_cast(o_, V3((0, 0, -1)), size[2] + 2.0)
        if h_[0] is None: break
        zz_.append(h_[0].z); o_ = h_[0] - V3((0, 0, 0.0005))
      return zz_
    yl_ = Ym_ + (F['inner_strip'] + 0.5 * F['lane_w']) * ks; zl_ = zs_(yl_)   # top, asphalt bottom, base top, base bottom, sub-base top, sub-base bottom, wedge...
    lay_ = [zl_[0] - zl_[1], zl_[2] - zl_[3], zl_[4] - zl_[5]] if len(zl_) >= 6 else [0.0, 0.0, 0.0]
    ya_, yb_ = Ym_ + 2.0 * ks, Ye_ - 3.5 * ks; cf_ = (zs_(ya_)[0] - zs_(yb_)[0]) / (yb_ - ya_)
    yr_ = Ye_ + (F['rail_off'] - 0.075 - 0.006 - 0.15 - 0.003) * ks; zv_ = zs_(Ye_ + 0.3 * ks)[0]
    yv_ = Ye_ + F['verge_w'] * ks; b1_, b2_ = zs_(yv_ + 0.3 * ks)[0], zs_(yv_ + 1.0 * ks)[0]
    m = {'t_asphalt': lay_[0], 't_base': lay_[1], 't_subbase': lay_[2], 'lane_w': F['lane_w'] * ks, 'shoulder': (F['carriage_out'] - F['median_half'] - F['inner_strip'] - F['lanes'] * F['lane_w'] - 0.2) * ks, 'crossfall': cf_,
         'barrier_h': zs_(0.0)[0] - zs_(Ym_ - 0.1 * ks)[0], 'rail_h': zs_(yr_)[0] - zv_, 'post_gap': F['post_gap'] * ks, 'batter': (0.7 * ks) / max(b1_ - b2_, 1e-6)}
  if form == 'sts_crane':
    # weighed crane parts (not quay, water, containers) about the waterside rail; trolley + spreader taken out of the
    # rest pose (they run to the tip loaded); boom tip reach from the boom mover's own vertices; broadside area from rays
    # along the quay through the crane above the containers
    CR_ = ('sts_paint', 'sts_house', 'sts_dark', 'spreader_yellow', 'hoist_rope', 'trolley_paint', 'sts_ballast'); x0_ = (F['backreach'] + 2.0) * ks; xw_ = x0_ + F['gauge'] * ks
    MS_ = [(P_(x['frac']), x['rho'] * x['v_m3'] * ks ** 3) for x in side['masses'] if x['mat'] in CR_]
    mvn_ = {x['name']: x for x in side['movers']}; tk_ = mesh_kg_I(movers['trolley'][0], mvn_['trolley']['axis'], mvn_['trolley'])[0]
    sk_ = mesh_kg_I(movers['spreader'][0], mvn_['spreader']['axis'], mvn_['spreader'])[0]; xt_ = P_(mvn_['trolley']['pivot']).x
    ck_ = sum(kg_ for _, kg_ in MS_) - tk_ - sk_; cm_ = sum(kg_ * (xw_ - p_.x) for p_, kg_ in MS_) - (tk_ + sk_) * (xw_ - xt_)
    bo_ = movers['boom'][0]; xmax_ = max((bo_.matrix_world @ v.co).x for v in bo_.data.vertices)
    hits_ = []; st_ = 0.5 * ks; zlo_ = (F['quay_z'] + 6.0) * ks
    for i_ in range(int(size[0] / st_)):
      for j_ in range(int((size[2] - zlo_) / st_)):
        o_ = V3(((i_ + 0.5) * st_, -1.0, zlo_ + (j_ + 0.5) * st_))
        if ray_any(o_, V3((0, 1, 0)), size[1] + 2.0)[0] is not None: hits_.append(o_.z)
    m = {'crane_kg': ck_, 'ts_kg': tk_ + sk_, 'crane_moment_kgm': cm_, 'gauge': F['gauge'] * ks, 'tip_x': xmax_ - 1.5 * ks - xw_, 'cg_from_w': cm_ / max(ck_, 1e-6),
         'side_area': len(hits_) * st_ * st_, 'side_h': (sum(hits_) / len(hits_)) if hits_ else 0.0, 'track_b': (F['leg_y'] + 1.2) * ks,
         'out_past_edge': xmax_ - x0_ - F['quay_edge'] * ks, 'lift': (F['girder_z'] - F['quay_z'] - 3.0) * ks, 'clear_w': (2 * F['leg_y'] - 1.2) * ks}
  if form == 'station_platform':
    # rays: down onto a rail head and the flags (platform height), across from the running edge to the coping (edge
    # offset), through the face wall (thickness), in from the back (width), along the platform to a column (column
    # setback), up from the flags to the valance (headroom), down the ramp (gradient), down onto the bench slats;
    # and the structure gauge: rays out from the track centre at every height of a car body to the first thing they hit
    X_ = lambda xf: (xf + F['track_l'] / 2) * ks; Y_ = lambda yf: (yf + 2.4) * ks; G_ = F['gauge']
    ye_ = G_ / 2 + F['edge_off']; xb_ = F['track_l'] / 2 - 0.003; xa_ = xb_ - F['plat_l']
    def hits_(o_, d_, n_=6):
      hh_, o_ = [], V3(o_)
      for _ in range(n_):
        h_ = bvh.ray_cast(o_, V3(d_), 60.0)
        if h_[0] is None: break
        hh_.append(h_[0]); o_ = h_[0] + V3(d_) * 0.0005
      return hh_
    zdown_ = lambda xf, yf, z0=None: hits_((X_(xf), Y_(yf), size[2] + 1.0 if z0 is None else z0), (0, 0, -1), 1)[0].z
    zrail_ = zdown_(0.37, G_ / 2 + 0.034); ztop_ = zdown_(xb_ - 0.05, ye_ + 2.0)   # past the canopy's end
    yedge_ = hits_((X_(xb_ - 1.0), Y_(0.0), ztop_ - 0.05), (0, 1, 0), 1)[0].y
    wl_ = hits_((X_(xb_ - 1.0), Y_(G_ / 2 + 0.2), 0.5 * ks), (0, 1, 0), 2)   # from past the rail
    yback_ = hits_((X_(xb_ - 1.03), size[1] + 1.0, ztop_ - 0.03), (0, -1, 0), 1)[0].y
    ycol_ = hits_((X_(F['col_x'][1]), Y_(ye_ + 0.1), ztop_ + 1.5 * ks), (0, 1, 0), 1)[0].y
    zval_ = hits_((X_(F['col_x'][1] + 3.0), Y_(ye_ + F['canopy_front'] - 0.0155), ztop_ + 0.1), (0, 0, 1), 1)[0].z
    xr1_, xr2_ = xa_ - 2.0, xa_ - 8.0; zr1_, zr2_ = zdown_(xr1_, ye_ + 2.0), zdown_(xr2_, ye_ + 2.0)
    zbench_ = zdown_(F['bench_x'], ye_ + F['plat_w'] - 0.9, ztop_ + 1.0)
    gap_ = 99.0; zz_ = zrail_ + (F['car_floor'] + 0.05) * ks   # the car body from its floor up (the platform sits under the step)
    while zz_ < zrail_ + F['car_h'] * ks:
      for xf_ in [F['col_x'][1], F['bench_x'], xb_ - 1.0, xa_ - 1.0]:
        h_ = hits_((X_(xf_), Y_(0.0), zz_), (0, 1, 0), 1)
        if h_: gap_ = min(gap_, h_[0].y - Y_(0.0))
      zz_ += 0.1 * ks
    m = {'plat_h': ztop_ - zrail_, 'edge_off': yedge_ - Y_(G_ / 2), 'wall_t': (wl_[1].y - wl_[0].y) if len(wl_) > 1 else 0.0, 'wall_h': ztop_,
         'plat_w': yback_ - yedge_, 'col_edge': ycol_ - yedge_, 'headroom': zval_ - ztop_, 'ramp_grad': (zr1_ - zr2_) / ((xr1_ - xr2_) * ks), 'seat_h': zbench_ - ztop_,
         'gauge_half': gap_, 'zrail': zrail_, 'bay': F['bay_m'] * ks, 'front_l': (F['col_off'] - F['canopy_front']) * ks, 'back_l': (F['plat_w'] - 0.2 - F['col_off']) * ks,
         'bracket_d': 0.2 * ks, 'bracket_t': 0.08 * ks, 'col_r': 0.08 * ks, 'col_h': F['col_h'] * ks}
  if form == 'transmission_tower':
    # rays: in from the side onto each crossarm's tip (reach) and onto the body face between arms; down through each
    # string to its conductor (from just outside the top tie); down onto the earth wires; along x onto a base leg
    # (base width); and a grid of rays across the line through the tower (its wind area and that area's height)
    X_ = lambda x: x * ks + size[0] / 2; Y_ = lambda y: y * ks + size[1] / 2; bw_ = F['waist_b']
    def hits_(o_, d_, n_=40):
      hh_, o_ = [], V3(o_)
      for _ in range(n_):
        h_ = bvh.ray_cast(o_, V3(d_), 80.0)
        if h_[0] is None: break
        hh_.append(h_[0]); o_ = h_[0] + V3(d_) * 0.0005
      return hh_
    arms_ = []
    for za_, La_ in zip(F['arm_z'], F['arm_l']):
      xt_ = hits_((size[0] + 1.0, Y_(0.12), za_ * ks), (-1, 0, 0), 1)[0].x - size[0] / 2
      xs_ = xt_ - 0.06 * ks; dn_ = [h_.z for h_ in hits_((X_(0) + xs_, Y_(0.0), (za_ - 0.2) * ks), (0, 0, -1)) if h_.z > (za_ - 3.0) * ks]
      xb_ = hits_((X_(0) + xs_ - 0.25 * ks, Y_(bw_ / 2), (za_ - 1.2) * ks), (-1, 0, 0), 1)[0].x - size[0] / 2   # onto a leg (the body is open between members)
      arms_.append((za_ * ks, xt_, min(dn_), xb_))
    ze_ = hits_((X_(F['peak_x']), Y_(0.0), size[2] + 1.0), (0, 0, -1), 1)[0].z - F['earth_d'] / 2 * ks
    h1_ = (F['base_b'] + (bw_ - F['base_b']) * (1.0 - F['footing_h']) / (F['waist_z'] - F['footing_h'])) / 2   # a leg's centre at 1 m
    xl_ = hits_((-1.0, Y_(-h1_), 1.0 * ks), (1, 0, 0), 1)[0].x - size[0] / 2
    st_ = 0.25 * ks; zs_ = []
    for i_ in range(int(6.4 * ks / st_)):
      for j_ in range(int(size[2] / st_)):
        o_ = V3((-1.0, Y_(-3.2) + (i_ + 0.5) * st_, (j_ + 0.5) * st_))
        if bvh.ray_cast(o_, V3((1, 0, 0)), size[0] + 2.0)[0] is not None: zs_.append(o_.z)
    rc_ = F['cond_d'] / 2 * ks
    m = {'tip_x_low': arms_[0][1], 'tip_x_mid': arms_[1][1], 'tip_x_top': arms_[2][1], 'z_arm_low': arms_[0][0], 'z_arm_mid': arms_[1][0], 'z_arm_top': arms_[2][0],
         'z_cond_low': arms_[0][2] + rc_, 'z_cond_mid': arms_[1][2] + rc_, 'z_cond_top': arms_[2][2] + rc_, 'body_x': min(a_[3] for a_ in arms_),
         'string_l': min(a_[0] - (a_[2] + rc_) for a_ in arms_), 'earth_x': F['peak_x'] * ks, 'earth_z': ze_, 'base_b1': 2 * abs(xl_) - F['leg_c'] * ks,
         'wind_area': len(zs_) * st_ * st_, 'wind_z': (sum(zs_) / len(zs_)) if zs_ else 0.0, 'tower_kg': sum(v for k, v in by_mat.items() if k.startswith('tower_')),
         'panel_low': (F['waist_z'] - F['footing_h'] - 0.4) / F['panels_low'] * ks, 'height': size[2]}
  if form == 'smoking_rack':
    # rays: down onto the fire bed's top (the charred wood), down onto a rack pole, up from above the ash to the lowest
    # hanging strip, along y onto a frame's legs at the foot (splay)
    X_ = lambda x: x * ks + size[0] / 2; Y_ = lambda y: y * ks + size[1] / 2
    yr_ = (F['leg_spread'] - (F['leg_spread'] + 0.15) * F['rack_z'] / F['leg_h']) + F['leg_r'] + F['rack_r'] + 0.004
    zb_ = bvh.ray_cast(V3((X_(0.0), Y_(0.0), size[2] + 1.0)), V3((0, 0, -1)), size[2] + 2.0)[0].z
    zp_ = bvh.ray_cast(V3((X_(0.3), Y_(yr_), size[2] + 1.0)), V3((0, 0, -1)), size[2] + 2.0)[0].z
    zs_ = bvh.ray_cast(V3((X_(0.0), Y_(yr_), 0.5 * ks)), V3((0, 0, 1)), size[2])[0].z
    xl_ = F['frame_x'] + F['leg_r'] + 0.003
    y0_ = bvh.ray_cast(V3((X_(xl_), -1.0, 0.05 * ks)), V3((0, 1, 0)), size[1] + 2.0)[0].y
    m = {'bed_z': zb_, 'rack_z': zp_ - F['rack_r'] * ks, 'strip_bottom': zs_, 'base_spread': 2 * abs(y0_ - size[1] / 2), 'height': size[2], 'rack_y': yr_ * ks,
         'span': 2 * F['frame_x'] * ks, 'strips': 2 * F['strips_per_pole'], 'rack_r': F['rack_r'] * ks}
  if form == 'hand_drill':
    sm = next(x for x in side['movers'] if x['name'] == 'spindle'); pa = sm['palms']
    m = {'spindle_r': pa['r'] * ks, 'tip_r': sm['tip_r'] * ks, 'spindle_l': F['spindle_l'] * ks, 'socket_r': sm['socket']['r'] * ks, 'socket_edge_m': F['socket_edge_m'] * ks,
         'run_m': (P_(pa['top']['frac']) - P_(pa['low']['frac'])).length, 'hand_w': pa['hand_w'] * ks, 'spindle_kg': mesh_kg_I(movers['spindle'][0], sm['axis'], sm)[0],
         'notch_deg': F['notch_deg'], 'board_t': F['board_t'] * ks}
  func, fiss = FN.FORMS[form](m, F); issues += fiss
except Exception as e:
  import traceback; traceback.print_exc(); func = {'error': repr(e)}; issues.append('works check failed: %r' % e)
func['measured'] = {k: (float('%.5g' % v) if isinstance(v, float) else v) for k, v in m.items()}; func['sweep'] = sweep   # significant figures: an I in m^4 rounded to 4 places was 0
fitrep = {'form': form, 'scale': round(s, 3), 'size_m': [round(x, 3) for x in size], 'bbox_spec': bb, 'mass_kg': round(mass, 1), 'mass_by_material_kg': {k: round(v, 1) for k, v in by_mat.items()},
          'mass_spec': F['mass_kg'], 'function': func, 'issues': issues, 'notes': notes, 'verdict': 'PASS' if not issues else 'FIX'}
print('FIT', json.dumps(fitrep)[:3000])

# ---------------------------------------------------------------- the one item record (ITEM_CHECKLIST.md / qa/use_gate.py)
VERB = {'push_top': ['push', 'open', 'close'], 'push_low_l': ['push', 'open', 'close'], 'push_low_r': ['push', 'open', 'close'], 'wind_top1': ['wind', 'fill'], 'wind_top2': ['wind', 'fill'], 'wind_low_l': ['wind', 'empty'], 'wind_low_r': ['wind', 'empty'], **{'stoke_%s%d' % (sd, i): ['stoke', 'fire'] for sd in 'ns' for i in range(1, 9)}, 'set': ['set', 'load', 'draw'], 'fuel': ['carry', 'burn'], 'walk_far': ['walk', 'cross'], 'lean': ['lean', 'look'], 'pole': ['light', 'turn'], 'pull': ['pull', 'print'], 'gate_in': ['open', 'close'], 'bar_in': ['bar', 'unbar'], 'tend': ['oil', 'inspect', 'drive'], 'step_far': ['step', 'walk'], 'harness': ['harness', 'turn', 'grind'], 'push': ['push', 'turn'], 'sling': ['sling', 'hook', 'unhook'], 'moor': ['moor', 'tie', 'cast off'], 'moor_2': ['moor', 'tie', 'cast off'], 'valve': ['open', 'close', 'turn'], 'operate': ['point', 'track', 'stow'], 'start': ['start', 'stop'], 'turn': ['turn', 'cut'], 'grind': ['grind', 'sharpen'], 'cell': ['start', 'stop', 'teach'], 'board': ['board', 'swing'], 'service': ['inspect', 'service'], 'inspect': ['inspect', 'walk'], 'sweep_meal': ['sweep', 'gather'], 'tap': ['tap', 'open'], 'charge': ['charge', 'load'], 'run': ['turn', 'load'], 'ink': ['ink', 'roll'], 'pump': ['pump', 'draw'], 'fill': ['fill', 'drink', 'wash'], 'tail': ['turn', 'push'], 'ladder': ['climb', 'enter'], 'cart': ['drive', 'ride', 'roll'], 'stile': ['climb', 'cross'], 'stile_far': ['climb', 'cross'], 'drive': ['start', 'stop', 'drive'], 'oil': ['oil'], 'turn_beam': ['roll', 'turn'], 'weave': ['weave', 'shed', 'roll'], 'beat': ['beat'], 'roll': ['roll', 'ride'], 'climb_top': ['inspect', 'mend'], 'moor': ['moor', 'tie'], 'grind': ['grind', 'pour', 'fill'], 'climb': ['climb', 'board'], 'race': ['open', 'close'], 'tread': ['walk', 'turn', 'lift'], 'rig': ['rig', 'lift', 'lower'], 'blow': ['pump', 'blow'], 'smith': ['forge', 'hammer', 'quench'], 'stoke': ['stoke', 'fire'], 'load': ['load'], 'gate': ['open', 'walk'], 'gate_far': ['open'], 'walk': ['walk', 'cross'], 'step': ['step'], 'crank': ['turn'], 'draw': ['draw', 'pour'], 'potter': ['throw', 'kick'], 'sit': ['sit'], 'drill': ['drill', 'light'], 'kneel': ['kneel'], 'bore': ['drill', 'bore'], 'plough': ['rub', 'light'], 'board_train': ['board', 'alight', 'wait'], 'hang': ['hang', 'turn', 'take down']}
FVERB = {'holder': ['store', 'place'], 'control': [], 'light': ['light', 'switch'], 'openable': ['open']}
use_pts = [{'kind': u['kind'], 'pos_m': [round(x, 3) for x in P_(u['frac'])]} for u in uses]
tw_uses = [{'use': v_, 'pos_m': u['pos_m'], 'from': u['kind']} for u in use_pts for v_ in VERB.get(u['kind'], [u['kind']])] + \
          [{'use': v_, 'pos_m': f['pos_m'], 'from': f['name']} for f in feat_rep for v_ in FVERB.get(f['kind'], [])]
gl = lambda v: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]   # Blender z-up -> glTF y-up
def gpts(x):   # sidecar points ({'frac': [...]}) in couple/rope dicts -> glTF metres
  if isinstance(x, dict): return gl(P_(x['frac'])) if set(x) == {'frac'} else {k: gpts(v) for k, v in x.items()}
  if isinstance(x, list): return [gpts(v) for v in x]
  return x
def greg(r):   # a region in glTF metres (box corners re-sorted: y-up swaps and flips axes)
  if 'cyl' in r: return {'cyl': [gl(P_(r['cyl'][0])), gl(P_(r['cyl'][1]))], 'r': round(r['r'] * ks, 4)}
  a_, b_ = gl(P_(r['box'][0])), gl(P_(r['box'][1])); return {'box': [[min(x, y) for x, y in zip(a_, b_)], [max(x, y) for x, y in zip(a_, b_)]]}
LENK = ('travel_m', 'journal_r', 'lantern_r', 'gear_r', 'brake_r', 'drum_r', 'wheel_r', 'fly_r', 'stroke', 'crank_r')
def rlen(k, v):   # rig values in model metres (the build is scaled to the spec's box by ks, positions already are)
  if k == 'path': return [[round(x * ks, 4) for x in p] for p in v]
  if k in LENK: return round(v * ks, 4)
  if k in ('rope', 'couple'): v = gpts(v); return {**v, **({'r': round(v['r'] * ks, 4)} if 'r' in v else {})}
  return gpts(v)
RIGK = ('travel_m', 'rpm_work', 'path', 'range_deg', 'journal_r', 'couple', 'rope', 'parent', 'cogs', 'staves', 'lantern_r', 'gear_r', 'brake_r',
        'drum_r', 'wheel_r', 'fly_r', 'stroke', 'crank_r', 'open_deg', 'tip', 'tip_r', 'groove', 'momentum', 'flywheel', 'wind', 'socket', 'palms')
def gkey(k, v):   # era I hand machines: groove width and tip/sink radii are lengths too
  if k == 'groove': v = gpts(v); return {**v, 'w': round(v['w'] * ks, 4)}
  if k == 'tip_r': return round(v * ks, 4)
  if k == 'wind': return {**v, 'sink_r': round(v['sink_r'] * ks, 5)}
  if k == 'socket': v = gpts(v); return {**v, 'r': round(v['r'] * ks, 5)}   # hand drill: the socket the spindle's foot turns in
  if k == 'palms': v = gpts(v); return {**v, 'r': round(v['r'] * ks, 5), 'hand_w': round(v['hand_w'] * ks, 4)}   # where the palms run
  return rlen(k, v)
# every mover's mass and its moment of inertia about its own axis (the rig's momentum gate: a pump drill's flywheel)
KGI = {mv['name']: mesh_kg_I(movers[mv['name']][0], mv['axis'], mv) for mv in side['movers'] if movers.get(mv['name']) and movers[mv['name']][0] is not None}
tw = {'kind': F.get('kind', 'works'), 'type': F.get('item_type', form), 'uses': tw_uses, 'features': sorted({f['name'] for f in feat_rep} | {t for f in feats for t in f.get('tags', [])}),
      'contents': F.get('contents', []), 'feature_detail': feat_rep,
      **({'planted_m': F['planted_m']} if F.get('planted_m') else {}),   # set into the ground (pole butt, driven piles): world_rules stable
      'movers': [{'name': mv['name'], 'motion': mv['motion'], 'axis_gltf': gl(mv['axis']), 'pivot_gltf': gl(P_(mv['pivot'])), 'use': mv['use'],
                  **{k: gkey(k, mv[k]) for k in RIGK if k in mv},
                  **({'kg': round(KGI[mv['name']][0], 4), 'I_kgm2': float('%.5g' % KGI[mv['name']][1])} if mv['name'] in KGI else {}),
                  **({'flex_gltf': [greg(r) for r in mv['flex']]} if mv.get('flex') else {})} for mv in side['movers']],
      'links': [{'name': lk['name'], 'kind': lk['kind'], 'a': {'mover': lk['a'][0], 'pos_gltf': gl(P_(lk['a'][1]['frac']))},
                 'b': {'mover': lk['b'][0], **({'pos_gltf': gl(P_(lk['b'][1]['frac']))} if lk['b'][1] else {})},
                 **{k: gpts(v) for k, v in lk.items() if k not in ('name', 'kind', 'a', 'b', 'regions')}} for lk in side.get('links', [])]}
extras = {'works': {'id': it['id'], 'name': it['name'], 'form': form},
          'physics': {'mass_kg': round(mass, 1), 'mass_by_material_kg': fitrep['mass_by_material_kg'],
                      'colliders': [{'shape': 'box', 'centre': [round(x / 2, 4) for x in size], 'size': [round(x, 4) for x in size]}],
                      'frame': 'glTF y-up after export; length along x, corner at origin'},
          'function': func, 'use_points': use_pts, 'features': feat_rep, 'fit': fitrep, 'tw': tw}
# planted (qa/planted.py, 12 Dec): a post set planted_m into the ground must really reach that deep. Forms build the
# part above the turf (z 0 = turf; every measurement above uses that); here the butts of whatever stands on the turf
# are carried down planted_m (vertices within PLANT_EPS of z 0; spec fit.planted_xy = plan boxes in box fractions keeps
# it to the posts). Movers are their own nodes by now and stay as built. tw bedded_m lets the rest rule take the depth.
if F.get('planted_m'):
  PE = float(os.environ.get('PLANT_EPS', 0.05)); n_ = 0
  def in_pl(p):
    bx = F.get('planted_xy')
    return not bx or any(min(b[0][0], b[1][0]) * size[0] - 0.01 <= p.x <= max(b[0][0], b[1][0]) * size[0] + 0.01 and
                         min(b[0][1], b[1][1]) * size[1] - 0.01 <= p.y <= max(b[0][1], b[1][1]) * size[1] + 0.01 for b in bx)
  for o in lods:
    for v in o.data.vertices:
      if v.co.z <= PE and in_pl(v.co): v.co.z -= F['planted_m']; n_ += 1
    o.data.update()
  tw['bedded_m'] = F['planted_m']; extras['tw'] = tw
  print('PLANTED', F['planted_m'], 'm,', n_, 'butt vertices carried down')
root = bpy.data.objects.new(it['id'], None); bpy.context.scene.collection.objects.link(root)
for o in lods: o.parent = root
for mv in side['movers']:   # each mover node says how it moves and what a person does with it
  for o in movers.get(mv['name'], []):
    if o is not None: o['tw'] = json.dumps({'use': mv['use'], 'moving': {'type': mv['motion'], 'axis_gltf': gl(mv['axis'])}, 'mover': mv['name']})
for lk in side.get('links', []):   # rig links: what carries them (works/rig.py drives them from their two ends)
  for o in links.get(lk['name'], []):
    if o is not None: o['tw'] = json.dumps({'link': lk['name'], 'link_kind': lk['kind'], 'a': lk['a'][0], 'b': lk['b'][0]})
for k, v in extras.items(): root[k] = json.dumps(v)
json.dump(extras, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, it['id'] + '_bl.glb'), export_format='GLB', export_extras=True, export_image_format='WEBP')
print('FIT_DONE', fitrep['verdict'], '; '.join(issues)[:800])
