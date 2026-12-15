# Garment edges and straps for hybrid/scan_wear.py (Duet, 15 Dec, CPU). The dressed Ama (W) still read as a render
# next to her real scan: her top's sleeves and her shorts end in ragged, zero-thickness edges with white fringe spikes
# (face-by-face cut of a noisy colour mask), and the top stops short of the shoulders (the scan's curls lie on them,
# so the bake calls that cloth skin), leaving two loose puff sleeves and an off-shoulder top. Real clothes end in a
# smooth hem with thickness, and a top runs over the shoulder. Three steps, each behind its own env flag so the pod
# can A/B them on the photo bar:
#   WEAR_SHOULDER=1  bridge the top over each shoulder when both a sleeve and the body of the top are there
#   WEAR_HEM=1       edge clean-up of the cloth selection (spikes out, notches in), then on the finished shell:
#                    fringe faces out, boundary loops smoothed (tangential Taubin, ~2 cm), a turned-under hem
#                    (edge thickness + 8 mm inner fold) with the edge vertex's weights and UVs
# Measured on CPU (no photo bar here): fringe faces, boundary wiggle (loop length / its 3 cm-smoothed length),
# garment islands, shoulder-top coverage. Lessons in tools/pipes/LESSONS.md (wear, 15 Dec).
import bmesh, math
import numpy as np
from mathutils import Vector


def edge_nbrs(me):
  ef = {}
  for p in me.polygons:
    for k in p.edge_keys: ef.setdefault(k, []).append(p.index)
  nb = [[] for _ in me.polygons]
  for fs in ef.values():
    for a in fs:
      nb[a].extend(b for b in fs if b != a)
  return nb


def clean_sel(me, sel, ok, nbe, passes=3, min_island=10):
  """Edge-adjacency clean-up of a face selection: a selected face held by <= 1 selected edge-neighbour is a spike
  (fringe after the shell is cut); an unselected cloth-able face with all but one edge-neighbours selected is a notch.
  Spikes go first, then notches are counted on what is left; islands below min_island faces are dropped."""
  sel = sel.copy(); rem = add = 0
  deg = np.array([len(x) for x in nbe])
  cnt_ = lambda: np.array([sum(sel[j] for j in nbe[i]) for i in range(len(sel))])
  for _ in range(passes):
    spike = sel & (cnt_() <= 1) & (deg >= 3); sel[spike] = False
    notch = ok & ~sel & (cnt_() >= np.maximum(2, deg - 1)) & (deg >= 3); sel[notch] = True
    rem += int(spike.sum()); add += int(notch.sum())
    if not spike.any() and not notch.any(): break
  # small enclosed gaps (a missed face or two inside the strap or panel): unselected cloth-able components under
  # 30 faces whose every outside edge-neighbour is selected
  seen = np.zeros(len(sel), bool); holes = 0
  for s0 in np.nonzero(~sel & ok)[0]:
    if seen[s0]: continue
    comp = []; st = [s0]; seen[s0] = True; closed = True
    while st:
      f = st.pop(); comp.append(f)
      for g in nbe[f]:
        if sel[g]: continue
        if not ok[g]: closed = False
        elif not seen[g]: seen[g] = True; st.append(g)
    if closed and len(comp) <= 30: sel[comp] = True; holes += 1
  lab = -np.ones(len(sel), int); k = 0; drop = 0
  for s0 in np.nonzero(sel)[0]:
    if lab[s0] >= 0: continue
    st = [s0]; lab[s0] = k; comp = []
    while st:
      f = st.pop(); comp.append(f)
      for g in nbe[f]:
        if sel[g] and lab[g] < 0: lab[g] = k; st.append(g)
    if len(comp) < min_island: sel[comp] = False; drop += len(comp)
    k += 1
  return sel, {'spikes_removed': rem, 'notches_filled': add, 'holes_filled': holes, 'specks_dropped': drop}


def shoulder_strap(body, me, sel, ok, vdom, drop=0.08, ymax=0.12, tmin=0.45, tmax=1.20, need=15):
  """Run the top over the shoulders: per side, if the top has a sleeve on that upper arm and a body part on the
  torso, select the cloth-able faces over the top of the shoulder: from tmin of the way between the neck and the
  shoulder joint (the neck side of the strap, a square neckline) to past the joint, from `drop` below the joint to
  9 cm above it, within `ymax` front-to-back. Wide enough to meet the front and back panels."""
  arm = body.find_armature()
  if arm is None: return sel, {'shoulder': 'no armature'}
  B = arm.data.bones; Mw = arm.matrix_world; Bw = body.matrix_world
  if 'neck_01' not in B: return sel, {'shoulder': 'no neck_01'}
  Nk = Mw @ B['neck_01'].head_local
  cen = [Bw @ p.center for p in me.polygons]
  fdom = []
  for p in me.polygons:
    ds = [vdom[v] for v in p.vertices]; fdom.append(max(set(ds), key=ds.count))
  torso = sum(1 for i in np.nonzero(sel)[0] if fdom[i].startswith(('spine', 'clavicle')))
  sel = sel.copy(); rep = {}
  for sd in ('l', 'r'):
    bn = 'upperarm_' + sd
    if bn not in B: continue
    P = Mw @ B[bn].head_local
    sleeve = sum(1 for i in np.nonzero(sel)[0] if fdom[i].startswith(bn))
    top = [i for i in range(len(cen)) if ok[i] and (abs(cen[i].x) - abs(Nk.x)) / max(1e-4, abs(P.x) - abs(Nk.x)) >= tmin
           and (abs(cen[i].x) - abs(Nk.x)) / max(1e-4, abs(P.x) - abs(Nk.x)) <= tmax and P.z - drop <= cen[i].z <= P.z + 0.09
           and abs(cen[i].y - P.y) <= ymax and (cen[i].x > 0) == (P.x > 0)]
    cov = float(np.mean([sel[i] for i in top])) if top else 0.0
    if sleeve >= need and torso >= need:
      for i in top: sel[i] = True
      rep[sd] = {'sleeve_faces': sleeve, 'top_faces': len(top), 'covered_before': round(cov, 2), 'covered_after': 1.0}
    else:
      rep[sd] = {'sleeve_faces': sleeve, 'torso_faces': torso, 'skipped': 'no sleeve+torso', 'covered': round(cov, 2)}
  return sel, rep


def islands(me, sel, nbe, sizes=False):
  lab = -np.ones(len(sel), int); k = 0; sz = []
  for s0 in np.nonzero(sel)[0]:
    if lab[s0] >= 0: continue
    st = [s0]; lab[s0] = k; n = 0
    while st:
      f = st.pop(); n += 1
      for g in nbe[f]:
        if sel[g] and lab[g] < 0: lab[g] = k; st.append(g)
    k += 1; sz.append(n)
  return sorted(sz, reverse=True)[:8] if sizes else k


def _loops(bm):
  bnd = [e for e in bm.edges if e.is_boundary]; used = set(); loops = []
  adj = {}
  for e in bnd:
    for v in e.verts: adj.setdefault(v, []).append(e)
  for e0 in bnd:
    if e0 in used: continue
    lp = [e0.verts[0]]; e = e0; v = e0.verts[1]; used.add(e0)
    while v is not lp[0]:
      lp.append(v); nxt = [x for x in adj.get(v, []) if x not in used]
      if not nxt: break
      e = nxt[0]; used.add(e); v = e.other_vert(v)
    if len(lp) >= 3: loops.append(lp)
  return loops


def wiggle(bm, step=0.005):
  """Boundary roughness: mean turning angle (deg) between successive 5 mm steps along every open loop. A clean hem
  around a limb turns a few degrees per step; a face-by-face staircase or fringe turns 25-45."""
  T = []; 
  for lp in _loops(bm):
    P = np.array([v.co[:] for v in lp] + [lp[0].co[:]]); seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
    s_ = np.concatenate([[0], np.cumsum(seg)]); L = s_[-1]
    if L < 6 * step: continue
    t = np.arange(0, L, step); Q = np.stack([np.interp(t, s_, P[:, k]) for k in range(3)], 1)
    d = np.diff(np.vstack([Q, Q[:1]]), axis=0); d /= np.maximum(1e-12, np.linalg.norm(d, axis=1, keepdims=True))
    c = np.clip((d * np.roll(d, -1, 0)).sum(1), -1, 1); T.extend(np.degrees(np.arccos(c)).tolist())
  return round(float(np.mean(T)), 1) if T else 0.0


def fringe(bm):
  return sum(1 for f in bm.faces if sum(e.is_boundary for e in f.edges) >= 2)


def hem(obj, thick_mm=2.0, width_mm=8.0, smooth_m=0.02, min_island=30):
  """Finished-shell clean-up: fringe out, boundary loops smoothed, turned-under hem with thickness."""
  bm = bmesh.new(); bm.from_mesh(obj.data); bm.normal_update()
  rep = {'fringe_before': fringe(bm), 'wiggle_before': wiggle(bm)}
  # 1. fringe: faces with >= 2 open edges (spikes and one-face bridges), then islands below min_island faces
  gone = 0
  for _ in range(4):
    fr = [f for f in bm.faces if sum(e.is_boundary for e in f.edges) >= 2]
    if not fr: break
    gone += len(fr); bmesh.ops.delete(bm, geom=fr, context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  # bow-tie vertices (two fans touching at one vertex): drop the smaller fan's faces at that vertex
  for v in list(bm.verts):
    if not v.is_valid or v.is_manifold or not v.link_faces: continue
    if sum(e.is_boundary for e in v.link_edges) > 2:
      fs = sorted(v.link_faces, key=lambda f: f.calc_area()); gone += 1
      bmesh.ops.delete(bm, geom=[fs[0]], context='FACES')
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  bm.faces.ensure_lookup_table(); seen = set(); small = []
  for f0 in bm.faces:
    if f0 in seen: continue
    comp = []; st = [f0]; seen.add(f0)
    while st:
      f = st.pop(); comp.append(f)
      for e in f.edges:
        for g in e.link_faces:
          if g not in seen: seen.add(g); st.append(g)
    if len(comp) < min_island: small += comp
  if small: bmesh.ops.delete(bm, geom=small, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  rep['fringe_faces_removed'] = gone; rep['small_island_faces_removed'] = len(small)
  # small holes (a missed face or two inside a panel; perimeter < 10 cm) are closed, not hemmed as eyelets
  nh = 0
  for lp in _loops(bm):
    per = sum((lp[i].co - lp[(i + 1) % len(lp)].co).length for i in range(len(lp)))
    if per < 0.10:
      es = [bm.edges.get((lp[i], lp[(i + 1) % len(lp)])) for i in range(len(lp))]
      r = bmesh.ops.holes_fill(bm, edges=[e for e in es if e is not None], sides=0)
      if r['faces']: bmesh.ops.triangulate(bm, faces=r['faces']); nh += 1
  rep['holes_closed'] = nh
  bm.normal_update()
  # 2. smooth each boundary loop along itself (Taubin, tangential only: the hem stays on the cloth surface)
  loops = _loops(bm)
  for lp in loops:
    P = np.array([v.co[:] for v in lp]); Nn = np.array([v.normal[:] for v in lp])
    seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).mean()
    k = int(min(80, max(6, (smooth_m / max(1e-5, seg)) ** 2 * 2)))
    Q = P.copy()
    for _ in range(k):
      for lam in (0.5, -0.53):
        Q = Q + lam * (0.5 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) - Q)
    D = Q - P; D -= Nn * (D * Nn).sum(1, keepdims=True)
    for v, d in zip(lp, D): v.co += Vector(d)
  # first interior ring follows half way (no slivers along the new edge)
  onb = {v for lp in loops for v in lp}
  ring = {w for v in onb for e in v.link_edges for w in [e.other_vert(v)] if w not in onb}
  for w in ring:
    nb_ = [e.other_vert(w).co for e in w.link_edges]
    c = sum(nb_, Vector()) / len(nb_); d = (c - w.co) * 0.5; d -= w.normal * d.dot(w.normal); w.co += d
  bm.normal_update()
  rep['wiggle_after_smooth'] = wiggle(bm)
  # 3. turned-under hem: edge thickness (thick_mm toward the body) and an inner fold width_mm up into the garment
  dl = bm.verts.layers.deform.active; uv = bm.loops.layers.uv.active; T = thick_mm / 1000; Wd = width_mm / 1000
  r1 = {}; r2 = {}; vuv = {}; din = {}
  for v in onb:
    nb_ = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
    d = sum((w.co - v.co for w in nb_), Vector()) if nb_ else Vector()
    if d.length < 1e-9:   # a corner with no interior edge: across the boundary neighbours' midpoint toward the faces
      d = sum((f.calc_center_median() - v.co for f in v.link_faces), Vector())
    d -= v.normal * d.dot(v.normal); din[v] = d.normalized() if d.length > 1e-9 else Vector((0, 0, 1))
    lo = v.link_loops[0] if v.link_loops else None; vuv[v] = lo[uv].uv.copy() if (lo and uv) else None
  for v in onb:
    a = bm.verts.new(v.co - v.normal * T); b = bm.verts.new(v.co - v.normal * T + din[v] * Wd)
    if dl is not None:
      for x in (a, b):
        for gi, w in v[dl].items(): x[dl][gi] = w
    r1[v] = a; r2[v] = b
  nf = 0
  for lp in loops:
    n = len(lp)
    for i in range(n):
      a, b = lp[i], lp[(i + 1) % n]
      if bm.edges.get((a, b)) is None or not bm.edges.get((a, b)).is_boundary: continue
      for quad, want in (((a, b, r1[b], r1[a]), -(din[a] + din[b])), ((r1[a], r1[b], r2[b], r2[a]), -(a.normal + b.normal))):
        try: f = bm.faces.new(quad)
        except ValueError: continue
        f.normal_update()
        if f.normal.dot(want) < 0: f.normal_flip()
        f.smooth = True; nf += 1
        if uv:
          src = {r1[a]: a, r1[b]: b, r2[a]: a, r2[b]: b, a: a, b: b}
          for lo in f.loops:
            u = vuv.get(src[lo.vert])
            if u is not None: lo[uv].uv = u
  bm.normal_update(); rep['hem_faces'] = nf; rep['hem_loops'] = len(loops)
  rep['open_edges_after'] = sum(1 for e in bm.edges if e.is_boundary)
  bm.to_mesh(obj.data); bm.free(); obj.data.update()
  return rep
