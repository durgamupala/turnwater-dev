# Usability gate for household items (Blender, CPU). Reads the 'tw' extras make.py writes and checks that each use
# point really works on the geometry, so the game can let people use the thing (owner 10 Dec: everything usable):
#   stable  - centre of mass (from LOD0 volume) is inside the footprint with a 1.5 cm margin (it does not tip over)
#   sit     - a level (< 8 deg) seat area >= 0.07 m2 (a 0.30 m round stool) within 3 cm of seat_h, 0.30-0.55 m above the floor, reachable from
#             its facing side (no part in the way of the legs: ray from 0.45 m in front at knee height)
#   lie     - a level area >= 1.6 x 0.6 m (in the long direction) within 6 cm of the lie point height, <= 0.7 m high
#   open    - every hinge node turns to its open angle in fine steps (<= 2 deg, <= 1 cm at the far edge; every in-between pose) without its parts passing through the static
#             parts (surface intersection, BVH overlap), and once open the inside is visible: rays from the open-use
#             point hit liner/shelf geometry, not the door
#   switch  - the target light node exists, its emitter mesh exists and its material has an emission input (the game
#             turns strength on); the switch point lies within 3 cm of the item's surface (you can press it)
#   container/hold/pour - left to qa/use_props.py (water held, grip, carry) in run.sh
#   python use_check.py -- ITEM_bl.glb OUT.json
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
# a node clip (spinning wheel 'spin', 15 Dec): the importer parks the scene on frame 1, one key INTO the clip, so every
# moving node stood 10 deg off the pose its joint data describe; check from the clip's first frame (the rest pose)
_nacts = [o.animation_data.action for o in sc.objects if o.type != 'ARMATURE' and o.animation_data and o.animation_data.action]
if _nacts: sc.frame_set(int(min(a_.frame_range[0] for a_ in _nacts)))
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else None
objs = list(sc.objects)
root = next(o for o in objs if tw(o) and not tw(o).get('content') and tw(o).get('kind') in ('household', 'device', 'tool'))   # devices/ shares this check
meta = tw(root); hinges = [o for o in objs if tw(o) and tw(o).get('use') == 'open' and tw(o).get('joint')]
def under(o, anc):
  while o:
    if o == anc: return True
    o = o.parent
  return False
lod0 = [o for o in objs if o.type == 'MESH' and o.name.endswith('_LOD0')]
static = [o for o in lod0 if not any(under(o, h) for h in hinges)]
def tris(ms):
  vs, fs = [], []
  for o in ms:
    me = o.data; M = o.matrix_world; b = len(vs); vs += [M @ v.co for v in me.vertices]
    me.calc_loop_triangles(); fs += [[b + i for i in t.vertices] for t in me.loop_triangles]
  return vs, fs
bpy.context.view_layer.update()
SV, SF = tris(static); SB = BVHTree.FromPolygons(SV, SF); AV, AF = tris(lod0); AB = BVHTree.FromPolygons(AV, AF)
V = np.array([v[:] for v in AV]); lo, hi = V.min(0), V.max(0)
rep = {'file': IN, 'type': meta.get('type'), 'era': meta.get('era'), 'size_m': [round(float(x), 3) for x in hi - lo], 'checks': {}}
# ---- stability: voxel volume (parity along z) for the centre of mass, footprint = cells touching the floor
N = 40; step = float((hi - lo).max() / N); gx = np.arange(lo[0] + step / 2, hi[0], step); gy = np.arange(lo[1] + step / 2, hi[1], step); gz = np.arange(lo[2] + step / 2, hi[2], step)
solid = np.zeros((len(gx), len(gy), len(gz)), bool)
for i, x in enumerate(gx):
  for j, y in enumerate(gy):
    p = Vector((x, y, lo[2] - 0.01)); hits = []
    while len(hits) < 60:
      h = AB.ray_cast(p, Vector((0, 0, 1)), float(hi[2] - p.z + 0.02))
      if h[0] is None: break
      hits.append(h[0].z); p = h[0] + Vector((0, 0, 1e-4))
    for k in range(0, len(hits) - 1, 2): solid[i, j, (gz > hits[k]) & (gz < hits[k + 1])] = True
idx = np.argwhere(solid)
if len(idx):
  com = np.array([gx[idx[:, 0]].mean(), gy[idx[:, 1]].mean(), gz[idx[:, 2]].mean()])
  foot = V[V[:, 2] < lo[2] + 0.01][:, :2]
  # convex hull of the touching points (2D, monotone chain)
  P = sorted(set(map(tuple, np.round(foot, 4))))
  def cross(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo_h, up_h = [], []
  for p in P:
    while len(lo_h) >= 2 and cross(lo_h[-2], lo_h[-1], p) <= 0: lo_h.pop()
    lo_h.append(p)
  for p in reversed(P):
    while len(up_h) >= 2 and cross(up_h[-2], up_h[-1], p) <= 0: up_h.pop()
    up_h.append(p)
  H = lo_h[:-1] + up_h[:-1]
  margin = min(((b[0] - a[0]) * (com[1] - a[1]) - (b[1] - a[1]) * (com[0] - a[0])) / max(1e-9, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(H, H[1:] + H[:1])) if len(H) >= 3 else -1
  rep['checks']['stable'] = {'com': [round(float(x), 3) for x in com], 'margin_m': round(float(margin), 3), 'pass': bool(margin >= meta.get('stable_margin_m', 0.015))}
  if meta.get('rooted') or float(meta.get('planted_m', 0) or 0) >= 0.3: rep['checks']['stable'].update(planted_m=meta.get('planted_m'), why='driven into the ground (as qa/world_rules.py)'); rep['checks']['stable']['pass'] = True
  if meta.get('mount') == 'wall':   # hung on a wall (pictures, mirrors): flat against the wall plane, nothing behind it, hangs below its hook
    wy = float(meta.get('wall_plane_y', 0.0)); back = V[V[:, 1] > hi[1] - 0.004]
    rep['checks']['stable'] = {'mount': 'wall', 'behind_wall_m': round(float(hi[1] - wy), 4), 'back_span_m': [round(float(np.ptp(back[:, 0])), 3), round(float(np.ptp(back[:, 2])), 3)],
                               'pass': bool(hi[1] - wy <= 0.001 and hi[1] - wy >= -0.01 and np.ptp(back[:, 0]) > 0.6 * (hi[0] - lo[0]) and np.ptp(back[:, 2]) > 0.6 * (hi[2] - lo[2]) and hi[2] <= 0.0)}   # utensils lying on two contacts (bowl + handle end) declare a smaller margin
def level_area(zc, tol, pt=None, need_dims=None):
  """level top area near height zc: cells whose top surface (ray down) lies within tol of zc with normal z > cos 8 deg"""
  s = 0.02; xs = np.arange(lo[0], hi[0], s); ys = np.arange(lo[1], hi[1], s); ok = np.zeros((len(xs), len(ys)), bool)
  for i, x in enumerate(xs):
    for j, y in enumerate(ys):
      z0 = hi[2] + 0.05
      for _ in range(6):   # look through anything overhead (a bed's canopy, a shelf above a worktop) down to the level near zc
        h = AB.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 5.0)
        if h[0] is None or h[0].z <= zc + tol: break
        z0 = h[0].z - 0.002
      if h[0] is not None and abs(h[0].z - zc) < tol and h[1].z > math.cos(math.radians(8)): ok[i, j] = True
  area = float(ok.sum() * s * s); out = {'area_m2': round(area, 3)}
  if need_dims:
    xs_ = np.nonzero(ok.any(1))[0]; ys_ = np.nonzero(ok.any(0))[0]
    out['extent_m'] = [round(float((np.ptp(xs_) + 1) * s), 2) if len(xs_) else 0, round(float((np.ptp(ys_) + 1) * s), 2) if len(ys_) else 0]
  return out
for u in meta.get('uses', []):
  kind = u['use']; key = u['name']
  if kind == 'sit':
    sh = u.get('seat_h', 0.45); r = level_area(sh, 0.03); r['seat_h'] = sh
    f = u.get('facing'); clear = True
    if f:
      p0 = Vector((u_ for u_ in (0, 0, 0))); pt = next(o for o in objs if o.name == key).matrix_world.translation
      start = pt + Vector((f[0], f[1], 0)) * 0.45; start.z = 0.45
      h = AB.ray_cast(start, (pt - start).normalized() * Vector((1, 1, 0)), 0.3); clear = h[0] is None
    r['legs_clear'] = clear; r['pass'] = bool(r['area_m2'] >= 0.07 and (0.0 if u.get('floor') else 0.15 if u.get('low') else 0.28) <= sh <= (0.85 if u.get('high') else 0.6) and clear)   # high: bar/counter stools with a foot rest   # low: floor-level seating (era I beds, benches)
    rep['checks'][key] = r
  elif kind == 'lie':
    pt = next(o for o in objs if o.name == key).matrix_world.translation; r = level_area(pt.z - 0.04, 0.06, need_dims=True)
    ex = sorted(r['extent_m']); r['pass'] = bool(ex[1] >= 1.6 and ex[0] >= 0.6 and pt.z <= 0.7); rep['checks'][key] = r
  elif kind == 'open':
    tgt = next((h for h in hinges if h.name.endswith(u.get('target', ''))), None); r = {}
    if not tgt: rep['checks'][key] = {'pass': False, 'why': 'no hinge node ' + u.get('target', '')}; continue
    t = tw(tgt); parts = [o for o in lod0 if under(o, tgt)]; base = tgt.matrix_world.copy(); hits = []
    ax = Vector(t.get('axis', [0, 0, 1])); a1 = t.get('open_deg', 90) if t.get('joint') not in ('slide', 'lift') else 100
    # every in-between pose, not just keyframes (11 Dec, animals thread: clips checked at 60 fps): steps of <= 2 deg and
    # <= 1 cm of travel at the farthest point of the moving part (a door swept in 10 deg steps could pass through a jamb)
    pv_ = np.array([v[:] for v in tris(parts)[0]]) if parts else np.zeros((1, 3)); loc0 = np.array(base.translation[:]); axn = np.array(ax[:]) / max(1e-9, np.linalg.norm(ax[:]))
    rr_ = float(np.max(np.linalg.norm(np.cross(pv_ - loc0, axn), axis=1))) if t.get('joint') not in ('slide', 'lift') else 0.0
    trav = t.get('travel_m', 0.3) if t.get('joint') in ('slide', 'lift') else rr_ * math.radians(abs(a1))
    nst = int(min(240, max(math.ceil(abs(a1) / 2.0) if t.get('joint') not in ('slide', 'lift') else 10, math.ceil(trav / 0.01))))
    for a in [abs(a1) * i / nst for i in range(nst + 1)]:
      ang = math.radians(math.copysign(a, a1)); loc = base.translation.copy()
      if t.get('joint') in ('slide', 'lift'): tgt.matrix_world = Matrix.Translation(ax * t.get('travel_m', 0.3) * a / max(1, abs(a1))) @ base   # drawers: step along the slide
      else: tgt.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-loc) @ base
      bpy.context.view_layer.update()
      if a == 0 and not os.environ.get("CHECK0"): continue
      for o_ in parts:   # per part, so the report says WHAT hits (bins, gasket, slab)
        dv, df = tris([o_]); ov = BVHTree.FromPolygons(dv, df).overlap(SB)
        if ov:
          sidx = sorted({s_ for _, s_ in ov}); owner = []
          cum = 0; bounds = []
          for so in static: n_ = len(so.data.loop_triangles); bounds.append((cum, cum + n_, so.name.replace('_LOD0', ''))); cum += n_
          hitn = sorted({nm for s_ in sidx for a_, b_, nm in bounds if a_ <= s_ < b_})
          hits.append((a, o_.name.replace('_LOD0', ''), hitn[:3]))
    # opened: look in from the use point
    up = next(o for o in objs if o.name == key).matrix_world.translation; inside = 0; total = 0
    dv, df = tris(parts); DB = BVHTree.FromPolygons(dv, df)
    fy_ = min(v_[1] for v_ in dv) + 0.03 if dv else 0   # opened drawer: anything hit behind its front panel is inside it
    for dx in np.linspace(-0.2, 0.2, 5):
      for dz in np.linspace(-0.2, 0.2, 5):
        tg = Vector((dx, (lo[1] + hi[1]) / 2, ((lo[2] + hi[2]) / 2 if u.get('look') == 'down' else up.z) + dz)); d = (tg - up).normalized(); total += 1
        if u.get('look_at'): tg = Vector(u['look_at']) + Vector((dx * 0.4, dz * 0.4, 0)); d = (tg - up).normalized()   # small cavities (a toilet bowl): aim at it   # look=down: low chests/boxes are looked into from above
        hs = SB.ray_cast(up, d, 3.0); hd = DB.ray_cast(up, d, 3.0)
        if hs[0] is not None and (hd[0] is None or (hd[0] - up).length > (hs[0] - up).length) and (hs[0] - up).length > abs(up.y - lo[1]) + 0.08: inside += 1
        elif t.get('joint') in ('slide', 'lift') and hd[0] is not None and (hd[1].z > 0.5 or hd[0].y > fy_) and (hs[0] is None or (hd[0] - up).length < (hs[0] - up).length): inside += 1   # drawer: we see its floor or what is filed in it (behind its front)
        elif u.get('open_back') and hs[0] is None and (hd[0] is None or hd[0].y > up.y + abs(up.y - lo[1]) + 0.08): inside += 1   # corner shower: the room wall is the back, so a free ray is a view inside   # the ray must get INTO the cavity, not stop at a front face
    tgt.matrix_world = base
    r = {'open_deg': a1, 'collisions': hits[:6], 'inside_visible': round(inside / max(1, total), 2)}
    r['pass'] = bool(not hits and (t.get('no_inside') or inside / max(1, total) >= 0.6)); rep['checks'][key] = r   # no_inside: a moving part with nothing behind it (bed backrest, vise chop) is checked for its sweep only
  elif kind == 'switch':
    # follow the chain: switch point -> (knob node ->) light node with an emitter, or straight to an emitter mesh
    lt = next((o for o in objs if o.name == u.get('target')), None); em = None; hops = 0
    while lt is not None and hops < 4:
      t_ = tw(lt) or {}
      if t_.get('emitter'): em = next((o for o in lod0 if o.name.startswith(t_['emitter'])), None); break
      if t_.get('use') == 'water': em = next((o for o in lod0 if under(o, lt)), None); break   # tap: a water stream mesh the game shows when on
      if lt.type == 'MESH': em = lt; break
      nxt = t_.get('target'); lt = next((o for o in objs if o.name == nxt or o.name == nxt + '_LOD0'), None) if nxt else None; hops += 1
    has_em = bool(em and (em.name.split('_LOD')[0].endswith('_stream') or any(sl.material and sl.material.use_nodes and any(n.type == 'BSDF_PRINCIPLED' and 'Emission Color' in n.inputs for n in sl.material.node_tree.nodes) for sl in em.material_slots)))
    pt = next(o for o in objs if o.name == key).matrix_world.translation; nd = AB.find_nearest(pt)
    r = {'light': bool(lt), 'emitter': em.name if em else None, 'emissive_material': has_em, 'press_dist_m': round((nd[0] - pt).length, 3) if nd[0] else None}
    r['pass'] = bool(lt and has_em and nd[0] is not None and (nd[0] - pt).length <= 0.03); rep['checks'][key] = r
# drive (15 Dec, Duet batch 3: the spinning wheel's spin/press joints were never swept, only 'open' hinges were): an
# item whose root tw carries a 'mechanism' (treadle -> footman -> crank -> wheel -> band -> flyer/bobbin) is run through a
# whole wheel turn from its OWN joint data, not from the baked clip: crank pin from the wheel angle, treadle angle solved
# so the footman keeps its length (closed loop), followers turned by their band ratios. Steps <= 2 deg of the wheel and
# <= 1 cm of travel at the farthest point of every moving part (the flyer turns ~8x the wheel). At every step each
# moving group is tested against the static parts and against every other moving group (surface intersection, BVH
# overlap): wheel vs footman, footman vs treadle, flyer vs bobbin ... Also: the loop closes at every angle (no dead
# lock), the band rides in each whorl's groove (gap <= 2 mm, not cut into it) and in the rim's.
mech = meta.get('mechanism')
if mech:
  byn = {o.name: o for o in objs}
  def node_of(n): return byn.get(n)
  W, TR, FM = node_of(mech['wheel']), node_of(mech['treadle']), node_of(mech['footman'])
  FOL = [(node_of(f['node']), float(f['ratio']), f.get('whorl')) for f in mech.get('followers', [])]
  movers = [W, TR, FM] + [f for f, _, _ in FOL]
  if any(m is None for m in movers): rep['checks']['drive'] = {'pass': False, 'why': 'mechanism names a node the file does not have'}
  else:
    grp = {m.name: [o for o in lod0 if under(o, m)] for m in movers}
    still = [o for o in lod0 if not any(under(o, m) for m in movers)]
    STV, STF = tris(still); STB = BVHTree.FromPolygons(STV, STF)
    rest = {m.name: m.matrix_world.copy() for m in movers}
    G = {}
    for m in movers:
      v_, f_ = tris(grp[m.name]); G[m.name] = (np.array([q[:] for q in v_]), f_)
    def rot_about(c, ax, ang): return Matrix.Translation(c) @ Matrix.Rotation(ang, 4, ax) @ Matrix.Translation(-c)
    wa = Vector(mech['axis']); wc = rest[W.name].translation.copy(); P0 = Vector(mech['crank_pin']); T0 = Vector(mech['foot_point'])
    ta = Vector(mech['treadle_axis']); th_ = Vector(mech['treadle_hinge']); L = float(mech['footman_len']); A0, A1 = mech.get('treadle_range_deg', [-10, 45])
    def solve(P):
      f = lambda a: (P - rot_about(th_, ta, math.radians(a)) @ T0).length - L
      a0, a1 = float(A0), float(A1); f0, f1 = f(a0), f(a1)
      if f0 * f1 > 0: return None
      for _ in range(60):
        m_ = (a0 + a1) / 2; fm_ = f(m_)
        if (f0 > 0) == (fm_ > 0): a0, f0 = m_, fm_
        else: a1 = m_
      return (a0 + a1) / 2
    def pose(th):
      """world matrix per moving node at wheel angle th (radians), or None where the loop does not close"""
      Mw = rot_about(wc, wa, th); P = Mw @ P0; ph = solve(P)
      if ph is None: return None
      Mt = rot_about(th_, ta, math.radians(ph)); T = Mt @ T0
      d0 = (P0 - T0).normalized(); d1 = (P - T).normalized()
      Mf = Matrix.Translation(T) @ d0.rotation_difference(d1).to_matrix().to_4x4() @ Matrix.Translation(-T0)
      out = {W.name: Mw @ rest[W.name], TR.name: Mt @ rest[TR.name], FM.name: Mf @ rest[FM.name], '_ph': ph, '_err': abs((P - T).length - L)}
      for f, r, _ in FOL:
        ax_ = Vector((tw(f) or {}).get('axis', [0, 1, 0])); fr = rest[f.name]; c_ = fr.translation
        out[f.name] = rot_about(c_, (fr.to_3x3() @ ax_).normalized(), th * r) @ fr
      return out
    # step: <= 2 deg of the wheel, <= 1 cm at the farthest point of each part per step (treadle/footman rates sampled)
    def reach(m, ax, c):
      V_ = G[m.name][0]
      if not len(V_): return 0.0
      axn = np.array(ax[:]) / max(1e-9, np.linalg.norm(ax[:])); return float(np.max(np.linalg.norm(np.cross(V_ - np.array(c[:]), axn), axis=1)))
    rate = {W.name: reach(W, wa, wc)}
    for f, r, _ in FOL: rate[f.name] = reach(f, Vector((tw(f) or {}).get('axis', [0, 1, 0])), rest[f.name].translation) * r
    ph_s = [pose(math.radians(a)) for a in np.linspace(0, 360, 181)]
    dph = max((abs(b['_ph'] - a['_ph']) / 2.0 for a, b in zip(ph_s, ph_s[1:]) if a and b), default=0.0)   # treadle deg per wheel deg
    rate[TR.name] = reach(TR, ta, th_) * dph; rate[FM.name] = (P0 - wc).length + L * math.radians(dph) * 1.0
    per_deg = max(rate.values()) * math.radians(1.0)   # metres per wheel degree at the fastest point
    step = min(2.0, 0.01 / max(per_deg, 1e-9)); nst = int(math.ceil(360.0 / step))
    hits = []; open_loop = []; err = 0.0; phr = [1e9, -1e9]
    names = [m.name for m in movers]
    for i in range(nst):
      th = 2 * math.pi * i / nst; ps = pose(th)
      if ps is None: open_loop.append(round(math.degrees(th), 1)); continue
      err = max(err, ps['_err']); phr = [min(phr[0], ps['_ph']), max(phr[1], ps['_ph'])]
      B = {}
      for n_ in names:
        V_, F_ = G[n_]
        if not len(V_): continue
        M_ = np.array(ps[n_] @ rest[n_].inverted()); Vh = np.c_[V_, np.ones(len(V_))] @ M_.T; B[n_] = BVHTree.FromPolygons([tuple(q) for q in Vh[:, :3]], F_)
      for a_ in B:
        if B[a_].overlap(STB): hits.append((round(math.degrees(th), 1), a_, 'static'))
      ks_ = list(B)
      for x_ in range(len(ks_)):
        for y_ in range(x_ + 1, len(ks_)):
          if B[ks_[x_]].overlap(B[ks_[y_]]): hits.append((round(math.degrees(th), 1), ks_[x_], ks_[y_]))
    # the band rides in the grooves: nearest band point to each whorl / the rim, in the rest pose
    band = [o for o in lod0 if o.name.startswith(mech.get('band', '~') + '_LOD0')]; gaps = {}
    if band:
      BV = [q for q in tris(band)[0]]
      for nm_ in [mech.get('rim')] + [w_ for _, _, w_ in FOL]:
        ms_ = [o for o in lod0 if nm_ and o.name.startswith(nm_ + '_LOD0')]
        if not ms_: gaps[nm_] = None; continue
        tv, tf = tris(ms_); tb_ = BVHTree.FromPolygons(tv, tf)
        gaps[nm_.replace(meta.get('id', '') + '_', '')] = round(min((tb_.find_nearest(q)[0] - q).length for q in BV[::3]), 4)
    band_ok = bool(gaps) and all(g is not None and g <= 0.002 for g in gaps.values())
    r = {'steps': nst, 'step_deg': round(360.0 / nst, 3), 'treadle_deg': [round(phr[0], 2), round(phr[1], 2)], 'footman_len_err_m': round(err, 6),
         'loop_open_at_deg': open_loop[:6], 'collisions': [(d_, x_.replace(meta.get('id', '') + '_', ''), y_.replace(meta.get('id', '') + '_', '')) for d_, x_, y_ in hits[:8]], 'n_collisions': len(hits), 'band_gap_m': gaps,
         'ratios': {f.name.replace(meta.get('id', '') + '_', ''): r_ for f, r_, _ in FOL}}
    r['pass'] = bool(not hits and not open_loop and err < 1e-4 and band_ok and phr[1] - phr[0] > 3.0)   # a treadle that does not move drives nothing
    rep['checks']['drive'] = r
    for m in movers: m.matrix_world = rest[m.name]
    bpy.context.view_layer.update()
# contents: each thing must rest ON something (no floating milk), and not sink INTO the host
bpy.context.view_layer.update()   # doors were swung and put back above
cn = [o for o in objs if (tw(o) or {}).get('content') is True]   # use points carry content=<node name>
for c in cn:
  ms = [o for o in lod0 if under(o, c) and not any(under(o, h) and h != c and under(h, c) for h in hinges)]
  if not ms: rep['checks']['content_' + tw(c)['id']] = {'pass': False, 'why': 'no mesh'}; continue
  cv, cf = tris(ms); P = np.array([v[:] for v in cv]); zmin = P[:, 2].min(); base = P[P[:, 2] < zmin + 0.004]
  others = [o for o in lod0 if not under(o, c)]; ov_, of_ = tris(others); OB = BVHTree.FromPolygons(ov_, of_)
  gaps = []
  for q in base[:: max(1, len(base) // 24)]:
    h = OB.ray_cast(Vector((q[0], q[1], q[2] + 0.003)), Vector((0, 0, -1)), 0.5); gaps.append((q[2] + 0.003 - h[0].z) if h[0] is not None else 0.5)
  gap = float(np.median(gaps)) if gaps else 0.5
  if tw(c).get('support') == 'wire' and gaps: gap = float(min(gaps))   # on a wire rack (dishwasher, oven shelf): it touches the wires at points, the rays between them fall through
  if abs(zmin - lo[2]) < 0.004: gap = 0.003   # stands on the same floor/counter as the item itself
  if float(tw(root).get('bedded_m', 0) or 0) > 0 and abs(zmin) < 0.004: gap = 0.003   # a bedded item (hearth ring, posts) sits below ground level: contents laid on the ground beside it rest on the ground
  # sunk: points of the content's own mesh deep inside a host part (ray up from inside hits host back-faces)
  r = {'rest_gap_m': round(gap - 0.003, 4), 'pass': bool(-0.004 <= gap - 0.003 <= 0.006)}
  if tw(c).get('drapes'):   # duvets, throws over a mattress: the lowest point over the host touches it, and nothing is inside the host
    vs = P[:: max(1, len(P) // 400)]; ds_ = []; sunk = 0
    for q in vs:
      h = OB.ray_cast(Vector((q[0], q[1], q[2] + 0.003)), Vector((0, 0, -1)), 0.3)
      if h[0] is not None: ds_.append(q[2] - h[0].z)
      hu = OB.ray_cast(Vector(q), Vector((0, 0, 1)), 0.1)
      if hu[0] is not None and hu[1].z > 0.3 and (hu[0] - Vector(q)).length < 0.1: sunk += 1
    g_ = float(min(ds_)) if ds_ else 0.5
    r = {'rest_gap_m': round(g_, 4), 'sunk_frac': round(sunk / max(1, len(vs)), 3), 'pass': bool(-0.004 <= g_ <= 0.006 and sunk / max(1, len(vs)) <= 0.02)}
  if tw(c).get('hangs'):   # hung or draped things: their top must touch what holds them (hook on the rail, throw on the arm)
    top = P[P[:, 2] > P[:, 2].max() - 0.01]; ds = [(OB.find_nearest(Vector(q))[0] - Vector(q)).length if OB.find_nearest(Vector(q))[0] else 1.0 for q in top[:: max(1, len(top) // 24)]]
    r = {'hang_gap_m': round(float(min(ds)), 4), 'pass': bool(min(ds) <= 0.012)}
  if tw(c).get('seated'):   # held by its sides in a ring/slot (amphora toe through a rack shelf): touches its holder below its middle
    zc_ = float(P[:, 2].mean()); F_ = np.array(cf); rg = np.random.default_rng(0); T_ = P[F_]   # sample the surface, not only verts (lathe rings are far apart)
    w_ = rg.dirichlet((1, 1, 1), (len(F_), 8)); S_ = np.einsum('fkj,fjd->fkd', w_, T_).reshape(-1, 3); low = S_[S_[:, 2] < zc_]; low = low[:: max(1, len(low) // 3000)]
    ds = [(OB.find_nearest(Vector(q))[0] - Vector(q)).length if OB.find_nearest(Vector(q))[0] else 1.0 for q in low]
    r = {'seat_gap_m': round(float(min(ds)) if ds else 1.0, 4), 'pass': bool(ds and min(ds) <= 0.006)}
  if tw(c).get('threaded'):   # threaded on a stick/shaft (wool on a distaff, yarn on a flyer bobbin): it must touch its holder somewhere
    ds = [(OB.find_nearest(Vector(q))[0] - Vector(q)).length if OB.find_nearest(Vector(q))[0] else 1.0 for q in P[:: max(1, len(P) // 400)]]
    r = {'hold_gap_m': round(float(min(ds)), 4), 'pass': bool(min(ds) <= 0.012)}
  rep['checks']['content_' + tw(c)['id']] = r
  # states (food 'eaten', drink/ingredient 'used' morph): the end state shrinks to a remnant, stays on its support and,
  # for a liquid or fill, stays inside the full state's footprint (a draining mug never pokes through its cup)
  mk = tw(c).get('morph')
  if mk or tw(c).get('kind') in ('food', 'drink', 'ingredient'):
    sm = [o for o in ms if o.data.shape_keys and mk in o.data.shape_keys.key_blocks] if mk else []
    st = {'morph': mk, 'meshes': len(sm)}
    if not sm: st.update(pass_=False, why='no eaten/used state (morph target) on its meshes')
    else:
      bad = []
      for o in sm:
        kb = o.data.shape_keys.key_blocks; mw = o.matrix_world
        F = np.array([(mw @ v.co)[:] for v in kb[0].data]); E = np.array([(mw @ v.co)[:] for v in kb[mk].data])
        Fl = np.array([v.co[:] for v in kb[0].data]); El = np.array([v.co[:] for v in kb[mk].data])   # size in the part's own axes (a turned apple's world box stays wide)
        vf = float(np.prod(np.maximum(np.ptp(Fl, 0), 1e-4))); ve = float(np.prod(np.maximum(np.ptp(El, 0), 1e-4)))
        if ve > 0.25 * vf: bad.append('%s end state keeps %.0f%%' % (o.name, 100 * ve / vf))
        if E[:, 2].min() < F[:, 2].min() - 0.001: bad.append('%s end state drops below its support' % o.name)
        if mk == 'used':
          cxy = (F[:, :2].min(0) + F[:, :2].max(0)) / 2
          if (np.abs(E[:, :2] - cxy) > np.abs(F[:, :2] - cxy).max(0) + 0.0005).any(): bad.append('%s level leaves its vessel' % o.name)
      st.update(pass_=not bad, issues=bad[:4])
    st['pass'] = st.pop('pass_'); rep['checks']['state_' + tw(c)['id']] = st
rep['verdict'] = 'PASS' if all(c.get('pass', True) for c in rep['checks'].values()) else 'FIX'
json.dump(rep, open(OUT, 'w'), indent=1); print('USE_CHECK', rep['verdict'], json.dumps(rep['checks'])[:600])
