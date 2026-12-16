# SEWN CONSTRUCTION DETAILS (13 Dec, pod wph2: every garment photo read as a render, realness -5.9..-8.2; the cloth
# was one smooth featureless skin, while real clothes show waistbands, belt loops, pockets, a fly, hem and cuff bands,
# knit ribbing and top-stitching). Each detail is a separate thin strip copied from the garment's own faces (same
# fabric, same UVs, same weights), lifted a millimetre or two and given a thickness, so its edge casts a real line of
# shadow; top-stitching is a thin thread tube along the strip edges. Called by make.build_shell on the single-sided
# shell in the rest pose, before the garment's own solidify. Strips ride as trims (FURS, tw_detail): shown and
# weathered with the garment, not fit-gated (they sit on the cloth and follow its nearest weights).
#   item key "sewn": [ {k: band|loops|patch|fly|scoop, ...}, ... ]   (see wear/README.md "Sewn details")
import bpy, bmesh, math, heapq
import numpy as np
from mathutils import Vector
G = {}

def _loops(bm):
  """boundary loops of the shell: lists of vert indices, with centroid and plane normal"""
  seen = set(); out = []
  for e in bm.edges:
    if not e.is_boundary or e.index in seen: continue
    loop = []; stack = [e]
    while stack:
      x = stack.pop()
      if x.index in seen: continue
      seen.add(x.index); loop.extend(v.index for v in x.verts)
      for v in x.verts:
        for y in v.link_edges:
          if y.is_boundary and y.index not in seen: stack.append(y)
    vs = sorted(set(loop)); P = np.array([tuple(bm.verts[i].co) for i in vs])
    c = P.mean(0); _, _, vt = np.linalg.svd(P - c); n = vt[2]
    circ = sum((x.verts[0].co - x.verts[1].co).length for x in bm.edges if x.is_boundary and x.verts[0].index in set(vs))
    out.append({'verts': vs, 'c': c, 'n': n, 'circ': circ})
  return out

def _pick(loops, edge, H):
  """which boundary loops an edge name means (rest pose: T arms along x, body faces -y)"""
  if not loops: return []
  arm = [l for l in loops if abs(l['c'][0]) > 0.22 * H / 1.75]
  rest = [l for l in loops if l not in arm]
  if edge == 'arm': return arm
  if edge == 'top':   # every open top within 3 cm of the highest (a pair of socks: both cuffs)
    if not rest: return []
    zt = max(l['c'][2] for l in rest); return [l for l in rest if l['c'][2] > zt - 0.03 * H / 1.75]
  if edge in ('neck', 'waist'): return [max(rest, key=lambda l: l['c'][2])] if rest else []
  if edge == 'hem':   # tops: the lowest loop; trousers: each leg end (every loop but the waist)
    if not rest: return []
    top = max(rest, key=lambda l: l['c'][2])
    legs = [l for l in rest if l is not top and l['c'][2] < top['c'][2] - 0.2 * H / 1.75]
    return legs if len(legs) >= 2 else [min(rest, key=lambda l: l['c'][2])]
  return []

def _dist(bm, seeds, lim):
  D = {i: 0.0 for i in seeds}; pq = [(0.0, i) for i in seeds]; heapq.heapify(pq)
  while pq:
    d, i = heapq.heappop(pq)
    if d > D.get(i, 9) or d > lim: continue
    v = bm.verts[i]
    for e in v.link_edges:
      o = e.other_vert(v); nd = d + e.calc_length()
      if nd < D.get(o.index, 9): D[o.index] = nd; heapq.heappush(pq, (nd, o.index))
  return D

def _iso_cut(bm, fl):
  """keep the part of the mesh where the float layer fl >= 0, cut exactly along fl = 0 (smooth edge, not face steps)"""
  cross = [e for e in bm.edges if (e.verts[0][fl] >= 0) != (e.verts[1][fl] >= 0)]
  for e in cross:
    a, b = e.verts; fa, fb = a[fl], b[fl]; t = fa / (fa - fb)
    ne, nv = bmesh.utils.edge_split(e, a, t); nv[fl] = 0.0
  for f in list(bm.faces):
    zs = [v for v in f.verts if v[fl] == 0.0]
    if len(zs) == 2 and not any(e for e in zs[0].link_edges if e.other_vert(zs[0]) is zs[1]):
      try: bmesh.utils.face_split(f, zs[0], zs[1])
      except Exception: pass
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if any(v[fl] < -1e-9 for v in f.verts)], context='FACES')
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

def _strip(g, field, name, out, th, subdiv=0, rib=None):
  """the part of the shell where field(p, n) >= 0 (world point, normal), cut along its zero line, lifted out along
  the normals and given a thickness; keeps UVs, Col and weights"""
  W = g.matrix_world; R3 = W.to_3x3()
  bm = bmesh.new(); bm.from_mesh(g.data); bm.normal_update(); fl = bm.verts.layers.float.new('sewn_f')
  def ev():
    for v in bm.verts: v[fl] = field(W @ v.co, (R3 @ v.normal).normalized())
  ev(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v[fl] < 0 for v in f.verts) and not any(v[fl] > -0.02 for v in f.verts)], context='FACES')
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  if subdiv and bm.faces:
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=subdiv, use_grid_fill=True); bm.normal_update(); ev()
  _iso_cut(bm, fl)
  if not bm.faces: bm.free(); return None
  bm.normal_update()
  for v in bm.verts:
    d = out + (rib(W @ v.co) if rib else 0.0); v.co += v.normal * d
  bm.verts.layers.float.remove(fl)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  o = bpy.data.objects.new(name, me); G['sc'].collection.objects.link(o); o.matrix_world = g.matrix_world.copy()
  for vg in g.vertex_groups: o.vertex_groups.new(name=vg.name)   # deform layer indices match the shell's groups
  for m in g.data.materials: me.materials.append(m)
  G.setdefault('loops', {})[o.name] = (_edge_loops(o), th)   # stitch lines from the single-sided strip (solidified it has no edge)
  sd = o.modifiers.new('sd', 'SOLIDIFY'); sd.thickness = th; sd.offset = 1.0; sd.use_rim = True
  G['sel']([o]); bpy.ops.object.modifier_apply(modifier='sd'); bpy.ops.object.shade_smooth()
  _rim_uv(o)
  return o

def _rim_uv(o, tex_m=0.5):
  """solidify rim walls copy their edge's UVs: every rim face collapses to a line in UV (glb_audit 'uvcollapse', a
  flat smear on belt loops: 18% of their surface). Give such faces a planar map at real scale (tex_m metres a tile),
  anchored on their first corner's UV so the weave stays continuous enough at a 1-3 mm wall"""
  me = o.data
  if not me.uv_layers: return
  uv = me.uv_layers.active.data; n = 0
  for f in me.polygons:
    L = list(f.loop_indices); U = [uv[i].uv.copy() for i in L]
    a = 0.0
    for i in range(1, len(U) - 1): a += abs((U[i] - U[0]).cross(U[i + 1] - U[0]))
    if a > 1e-10 or f.area < 1e-9: continue
    nrm = f.normal; t1 = nrm.orthogonal().normalized(); t2 = nrm.cross(t1); c0 = me.vertices[f.vertices[0]].co
    for li, vi in zip(L, f.vertices):
      d = me.vertices[vi].co - c0; uv[li].uv = (U[0].x + d.dot(t1) / tex_m, U[0].y + d.dot(t2) / tex_m)
    n += 1
  return n

def _edge_loops(o):
  """ordered outer boundary polylines of a strip (object space), each with an inward step direction per point"""
  bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table(); bm.normal_update(); res = []; used = set()
  bverts = [v for v in bm.verts if v.is_boundary]
  for v0 in bverts:
    if v0.index in used: continue
    poly = [v0]; used.add(v0.index); cur = v0
    while True:
      nx = [e.other_vert(cur) for e in cur.link_edges if e.is_boundary and e.other_vert(cur).index not in used]
      if not nx: break
      cur = nx[0]; poly.append(cur); used.add(cur.index)
    if len(poly) < 6: continue
    pts = []
    for v in poly:
      inn = [e.other_vert(v).co for e in v.link_edges if not e.is_boundary]
      d = (sum(inn, Vector()) / len(inn) - v.co) if inn else Vector()
      d -= v.normal * d.dot(v.normal)
      pts.append((v.co.copy(), d.normalized() if d.length > 1e-6 else Vector(), v.normal.copy()))
    res.append(pts)
  bm.free(); return res

def _smooth_line(q, iters, step):
  """resample a polyline at even arc length, then Laplacian-smooth it (closed lines wrap, open ends stay put)"""
  if len(q) < 4 or not iters: return q
  closed = (q[0] - q[-1]).length < 0.02
  P = np.array([tuple(x) for x in (q + q[:1] if closed else q)]); seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
  L = np.concatenate([[0], np.cumsum(seg)]); n = max(4, int(L[-1] / step))
  t = np.linspace(0, L[-1], n + 1); P = np.stack([np.interp(t, L, P[:, j]) for j in range(3)], 1)
  if closed: P = P[:-1]
  for _ in range(iters * 3):
    if closed: P = 0.5 * P + 0.25 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
    else: P[1:-1] = 0.5 * P[1:-1] + 0.25 * (P[:-2] + P[2:])
  return [Vector(tuple(x)) for x in P]

def _stitch(o, S, name):
  """top-stitch thread tubes along a strip's edges, step in from the edge, on the strip's outer face"""
  outs = []
  if not S: return outs
  col = tuple(S.get('col', (0.55, 0.42, 0.2))); r = S.get('r', 0.00035); rows = S.get('rows', [0.003])
  W = o.matrix_world; lp, th = G.get('loops', {}).get(o.name, ([], 0.0))
  for li, pts in enumerate(lp):
    for ri, step in enumerate(rows):
      q = [W @ (p + d * step + n * (th + r * 0.6)) for p, d, n in pts]
      q = _smooth_line(q, S.get('smooth', 8), S.get('step', 0.002))   # iso-cut edges zig-zag at face size: real
      # top-stitching runs straight or in smooth curves (16 Dec close-up: jagged gold threads read as CG at once)
      if (q[0] - q[-1]).length < 0.02: q = q + q[:1]
      cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 1
      sp = cu.splines.new('POLY'); sp.points.add(len(q) - 1)
      for i, x in enumerate(q): sp.points[i].co = (x.x, x.y, x.z, 1)
      t = bpy.data.objects.new('%s_%d_%d' % (name, li, ri), cu); G['sc'].collection.objects.link(t)
      G['sel']([t]); bpy.ops.object.convert(target='MESH'); t = bpy.context.view_layer.objects.active
      tm = G.get('_thread_mats', {}).get(tuple(col)) or G['plain_mat']('stitch_thread', col, 0.75, 0.15)
      G.setdefault('_thread_mats', {})[tuple(col)] = tm; t.data.materials.append(tm); outs.append(t)
  return outs

def details(g, R):
  """all sewn details of one shell -> list of detail objects (strips + threads), weighted from the shell"""
  spec = R.get('sewn') or []
  if not spec: return []
  H = G['H']; bh = G['bh']; W = g.matrix_world; Wi = W.inverted()
  bm = bmesh.new(); bm.from_mesh(g.data); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
  loops = _loops(bm); P = np.array([tuple(W @ v.co) for v in bm.verts]); N = np.array([tuple((W.to_3x3() @ v.normal).normalized()) for v in bm.verts])
  F = [[v.index for v in f.verts] for f in bm.faces]
  px = float(bh('pelvis').x); outs = []; strips = []
  wl = _pick(loops, 'waist', H); ztop = float(np.mean(P[wl[0]['verts'], 2])) if wl else float(P[:, 2].max())
  gc = Vector(tuple(P.mean(0)))
  hb = np.abs(P[:, 2] - (ztop - 0.12)) < 0.03; yc = float(P[hb, 1].mean()) if hb.any() else float(gc.y)   # hip mid-depth
  for k_, S in enumerate(spec):
    k = S['k']; nm = '%s_sewn_%s%d' % (R['id'], k, k_)
    if k == 'band':   # a band along an open edge: cut by a plane parallel to the edge's own plane, h in from it
      for li, L in enumerate(_pick(loops, S.get('edge', 'hem'), H)):
        h = S.get('h', 0.03); c = Vector(tuple(L['c'])); n = Vector(tuple(L['n'])).normalized()
        c = W @ c; n = (W.to_3x3() @ n).normalized()
        if (gc - c).dot(n) < 0: n = -n   # toward the garment
        def field(p, nn, c=c, n=n, h=h):
          d = (p - c).dot(n)
          return h - d if d > -0.01 else -1.0
        # only this edge's neighbourhood (a plane would also catch the other sleeve or the far side)
        def field2(p, nn, f=field, c=c, h=h, r=max(0.3, L['circ'] / math.pi)):
          return f(p, nn) if (p - c).length < r else -1.0
        rib = None
        if S.get('rib'):
          a = n.orthogonal().normalized(); b = n.cross(a)
          cnt = max(8, round(L['circ'] / S['rib'])); dep = S.get('rib_depth', 0.0008)
          def rib(co, c=c, a=a, b=b, cnt=cnt, dep=dep):
            q = co - c; return dep * 0.5 * (1 + math.cos(math.atan2(q.dot(b), q.dot(a)) * cnt))
        o = _strip(g, field2, '%s_%d' % (nm, li), S.get('out', 0.0012), S.get('th', 0.0015), S.get('subdiv', 0), rib)
        if o: strips.append((o, S))
    elif k == 'loops':   # belt loops: short raised tabs over the waistband, none at the front centre
      if not wl: continue
      L = wl[0]; c = W @ Vector(tuple(L['c'])); n = (W.to_3x3() @ Vector(tuple(L['n']))).normalized()
      if (gc - c).dot(n) < 0: n = -n
      h = S.get('h', 0.045); w = S.get('w', 0.011)
      for ai, ang in enumerate(S.get('angles', [35, 80, 150, 180, 210, 280, 325])):
        dirv = Vector((math.sin(math.radians(ang)), -math.cos(math.radians(ang)), 0.0))   # 0 deg = front (-y), clockwise seen from above
        def field(p, nn, c=c, n=n, h=h, w=w, dirv=dirv):
          m = p - c; d = m.dot(n); m.z = 0
          if m.length < 1e-4 or m.dot(dirv) <= 0: return -1.0
          return min(h - d, d + 0.004, w / 2 - abs(m.cross(dirv).z))
        o = _strip(g, field, '%s_%d' % (nm, ai), S.get('out', 0.0035), S.get('th', 0.0015))
        if o: strips.append((o, S))
    elif k == 'legseam':   # felled seams down each leg (outseam / inseam): a narrow raised strip, stitched both edges
      w2 = S.get('w', 0.012) / 2; zmin = float(P[:, 2].min()); seams = []
      mid = np.abs(P[:, 0] - px) < 0.012; zc = float(P[mid, 2].min()) if mid.any() else ztop - 0.25   # crotch point
      for sgn in (1, -1):
        L = (P[:, 0] - px) * sgn > 0.005
        for which in S.get('which', ['out', 'in']):
          z1 = (ztop - S.get('top', 0.05)) if which == 'out' else zc - 0.01
          zs = np.arange(zmin + 0.005, z1, 0.01); pts = []
          for z in zs:
            m = L & (np.abs(P[:, 2] - z) < 0.006)
            if m.sum() < 3: pts.append(None); continue
            Q = P[m]; xx = (Q[:, 0] - px) * sgn
            pts.append(Q[np.argmax(xx)] if which == 'out' else Q[np.argmin(xx)])
          ok = [i for i, q in enumerate(pts) if q is not None]
          if len(ok) < 8: continue
          zz = zs[ok]; xy = np.array([pts[i][:2] for i in ok])
          k5 = np.ones(5) / 5; xy = np.stack([np.convolve(np.pad(xy[:, j], 2, mode='edge'), k5, 'valid') for j in (0, 1)], 1)
          seams.append((sgn, zz, xy))
      def field(p, nn, seams=seams, w2=w2):
        best = -1.0
        for sgn, zz, xy in seams:
          if (p.x - px) * sgn < 0 or p.z < zz[0] - 0.01 or p.z > zz[-1]: continue
          sx = np.interp(p.z, zz, xy[:, 0]); sy = np.interp(p.z, zz, xy[:, 1])
          best = max(best, w2 - math.hypot(p.x - sx, p.y - sy))
        return best
      o = _strip(g, field, nm, S.get('out', 0.0009), S.get('th', 0.0012))
      if o: strips.append((o, S))
    elif k == 'stud':   # metal hardware on the cloth: rivets at pocket corners, the shank button at the waistband
      # pts [x from the centre line, depth below the top edge, 'f'|'b'], mirrored when sym; a domed disc sitting on the
      # outermost layer (strips sit up to ~3 mm out), facing along the shell normal at the nearest shell point
      r = S.get('r', 0.0045); hh = S.get('h', 0.0022); lift = S.get('lift', 0.0035); sn = S.get('name', 'rivet')
      Wi3 = Wi.to_3x3(); mat = G['plain_mat']('%s_metal' % sn, tuple(S.get('col', (0.55, 0.36, 0.2))), S.get('rough', 0.35), 0.25)
      for pi_, (x, dz, side) in enumerate(S.get('pts', [])):
        for sg in ((1, -1) if S.get('sym', True) and abs(x) > 1e-4 else (1,)):
          want = Vector((px + sg * x, 0.0, ztop - dz)); ok = (N[:, 1] < -0.2) if side == 'f' else (N[:, 1] > 0.2)
          if not ok.any(): continue
          d2 = (P[:, 0] - want.x) ** 2 + (P[:, 2] - want.z) ** 2; d2[~ok] = 9.0; vi = int(np.argmin(d2))
          c = Vector(tuple(P[vi])); n = Vector(tuple(N[vi])).normalized()
          bs = bmesh.new(); bmesh.ops.create_cone(bs, cap_ends=True, segments=16, radius1=r, radius2=r * 0.72, depth=hh)
          for v in bs.verts:   # dome the top cap a little
            if v.co.z > 0: v.co.z += hh * 0.35 * (1 - (v.co.x ** 2 + v.co.y ** 2) / (r * r))
          q = Vector((0, 0, 1)).rotation_difference(n).to_matrix()
          for v in bs.verts: v.co = Wi @ (c + n * (lift + hh / 2) + q @ v.co)
          me = bpy.data.meshes.new('%s_%s_%d_%d' % (nm, sn, pi_, sg)); bs.to_mesh(me); bs.free(); me.materials.append(mat)
          o = bpy.data.objects.new(me.name, me); G['sc'].collection.objects.link(o); o.matrix_world = W.copy(); outs.append(o)
    elif k in ('lacing', 'seamline'):
      # era I hide construction (16 Dec detail gate: hide coat/leggings listed side_lacing and sinew_seams but were one
      # plain skin): a seam line found on the shell (side = outermost point per height on each side; shoulder = the
      # crest per x from the neck out), then either a thong laced zig-zag across it, or sinew whip-stitches over it
      # (short separate stitches, the way hand-sewn hide reads)
      lines = []; zr = (float(P[:, 2].min()), float(P[:, 2].max()))
      for sg in (1, -1):
        if S.get('line', 'side') == 'side':
          z0 = zr[0] + (zr[1] - zr[0]) * S.get('from', 0.05); z1 = zr[0] + (zr[1] - zr[0]) * S.get('to', 0.6); pts = []
          for z in np.arange(z0, z1, 0.006):
            m = (np.abs(P[:, 2] - z) < 0.005) & ((P[:, 0] - px) * sg > 0.03)
            if m.sum() < 2: continue
            i_ = np.where(m)[0][np.argmax((P[m, 0] - px) * sg)]; pts.append(i_)
        else:   # shoulder crest, from the neck (x0 off centre) out to x1
          pts = []
          for xx in np.arange(S.get('x0', 0.07), S.get('x1', 0.3), 0.006):
            m = (np.abs(P[:, 0] - px - sg * xx) < 0.005)
            if m.sum() < 2: continue
            i_ = np.where(m)[0][np.argmax(P[m, 2])]; pts.append(i_)
        if len(pts) < 6: continue
        Q = P[pts].copy(); NQ = N[pts].copy()
        k5 = np.ones(5) / 5
        for j in range(3): Q[:, j] = np.convolve(np.pad(Q[:, j], 2, mode='edge'), k5, 'valid'); NQ[:, j] = np.convolve(np.pad(NQ[:, j], 2, mode='edge'), k5, 'valid')
        NQ /= np.linalg.norm(NQ, axis=1, keepdims=True); lines.append((Q, NQ))
      col = tuple(S.get('col', (0.2, 0.13, 0.08))); out = S.get('out', 0.0035)
      mat = G['plain_mat']('lace_thong' if k == 'lacing' else 'sinew_stitch', col, S.get('rough', 0.7), 0.15)
      def tube(nm_, pts_, r_):
        cu = bpy.data.curves.new(nm_, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r_; cu.bevel_resolution = 1; cu.use_fill_caps = True
        sp = cu.splines.new('POLY'); sp.points.add(len(pts_) - 1)
        for i, x in enumerate(pts_): sp.points[i].co = (*Wi @ Vector(tuple(x)), 1)
        t = bpy.data.objects.new(nm_, cu); G['sc'].collection.objects.link(t); t.matrix_world = W.copy(); G['sel']([t]); bpy.ops.object.convert(target='MESH')
        t = bpy.context.view_layer.objects.active; t.data.materials.append(mat); outs.append(t)
      for li, (Q, NQ) in enumerate(lines):
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))])
        tang = np.gradient(Q, axis=0); tang /= np.maximum(1e-9, np.linalg.norm(tang, axis=1, keepdims=True))
        side = np.cross(NQ, tang); side /= np.maximum(1e-9, np.linalg.norm(side, axis=1, keepdims=True))
        def at(s_, off):
          i = int(np.clip(np.searchsorted(L, s_), 1, len(L) - 1)); t_ = (s_ - L[i - 1]) / max(1e-9, L[i] - L[i - 1])
          q = Q[i - 1] * (1 - t_) + Q[i] * t_; n_ = NQ[i]; return q + n_ * out + side[i] * off
        if k == 'lacing':   # criss-cross thong, w either side of the seam, crossing every pitch; tie tails at the top
          pitch = S.get('pitch', 0.035); w = S.get('w', 0.012); ss = np.arange(0.01, L[-1] - 0.005, pitch / 2)
          zig = [at(s_, w * (1 if j % 2 else -1)) for j, s_ in enumerate(ss)]
          zag = [at(s_, -w * (1 if j % 2 else -1)) for j, s_ in enumerate(ss)]
          if len(zig) >= 2:
            tube('%s_lacing_%d_a' % (nm, li), zig, S.get('r', 0.0016)); tube('%s_lacing_%d_b' % (nm, li), zag, S.get('r', 0.0016))
            top = at(ss[-1], 0.0); dn = Vector((0, 0, -1))
            for ti, off in enumerate((-0.006, 0.006)):   # two tails hanging from the top tie
              tl = [Vector(tuple(top)) + Vector((0, 0, 0)), Vector(tuple(at(ss[-1] - 0.02, off * 2))), Vector(tuple(at(ss[-1] - S.get('tail', 0.07), off * 3)))]
              tube('%s_lacing_%d_tail%d' % (nm, li, ti), [np.array(tuple(x)) for x in tl], S.get('r', 0.0016))
        else:   # whip-stitches: short stitches slanting across the seam, a gap between each
          pitch = S.get('pitch', 0.008); w = S.get('w', 0.003)
          for j, s_ in enumerate(np.arange(0.005, L[-1] - 0.005, pitch)):
            tube('%s_sinew_%d_%d' % (nm, li, j), [at(s_, -w), at(s_ + pitch * 0.45, w)], S.get('r', 0.0007))
    elif k == 'tie':   # a thong tie: knot on the garment with two tails hanging (cape front, legging tops)
      col = tuple(S.get('col', (0.2, 0.13, 0.08))); mat = G['plain_mat']('tie_thong', col, 0.7, 0.15)
      for pi_, (x, dz, sd_) in enumerate(S.get('pts', [])):
        for sg in ((1, -1) if S.get('sym', False) else (1,)):
          ok = (N[:, 1] < -0.2) if sd_ == 'f' else (N[:, 1] > 0.2)
          d2 = (P[:, 0] - px - sg * x) ** 2 + (P[:, 2] - (ztop - dz)) ** 2; d2[~ok] = 9.0; vi = int(np.argmin(d2))
          c = Vector(tuple(P[vi])); n = Vector(tuple(N[vi])).normalized(); o_ = S.get('out', 0.004)
          bs = bmesh.new(); bmesh.ops.create_uvsphere(bs, u_segments=10, v_segments=8, radius=S.get('knot', 0.006))
          for v in bs.verts: v.co = Wi @ (c + n * (o_ + 0.003) + Vector((v.co.x, v.co.y, v.co.z * 0.8)))
          me = bpy.data.meshes.new('%s_tieknot_%d_%d' % (nm, pi_, sg)); bs.to_mesh(me); bs.free(); me.materials.append(mat)
          ob = bpy.data.objects.new(me.name, me); G['sc'].collection.objects.link(ob); ob.matrix_world = W.copy(); outs.append(ob)
          for ti, sx in enumerate((-1, 1)):   # tails: follow the surface down from the knot (nearest shell point + out)
            tl = []
            for t_ in np.linspace(0, S.get('tail', 0.09), 10):
              want = c + Vector((sx * 0.012 * t_ / S.get('tail', 0.09), 0, -t_))
              m2 = ok.copy(); dd = np.sum((P - np.array(tuple(want))) ** 2, 1); dd[~m2] = 9; j_ = int(np.argmin(dd))
              tl.append(Wi @ (Vector(tuple(P[j_])) + Vector(tuple(N[j_])) * (o_ + 0.001)))
            cu = bpy.data.curves.new('tail', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = S.get('r', 0.002); cu.bevel_resolution = 1; cu.use_fill_caps = True
            sp = cu.splines.new('POLY'); sp.points.add(len(tl) - 1)
            for i, x_ in enumerate(tl): sp.points[i].co = (*x_, 1)
            t = bpy.data.objects.new('%s_tietail_%d_%d_%d' % (nm, pi_, sg, ti), cu); G['sc'].collection.objects.link(t); t.matrix_world = W.copy()
            G['sel']([t]); bpy.ops.object.convert(target='MESH'); t = bpy.context.view_layer.objects.active; t.data.materials.append(mat); outs.append(t)
    elif k in ('patch', 'fly', 'scoop'):
      def field(p, nn, k=k, S=S):
        x = p.x - px; dz = ztop - p.z
        if k == 'patch':   # back pockets: a pentagon on each seat, point down
          x0, x1 = S.get('x', [0.035, 0.145]); z0, z1 = S.get('z', [0.075, 0.215]); xm = (x0 + x1) / 2; hw = (x1 - x0) / 2
          zz1 = z1 - S.get('point', 0.02) * (abs(abs(x) - xm) / hw)
          return min(abs(x) - x0, x1 - abs(x), dz - z0, zz1 - dz) if nn.y > 0.2 else -1.0
        if k == 'fly':   # front fly placket, J-curved at the bottom, on the wearer's left
          w = S.get('w', 0.035); ln = S.get('len', 0.17); r_ = S.get('curve', 0.03); xin = x * S.get('side', 1) + 0.004
          if nn.y > -0.2: return -1.0
          v = min(xin, w - xin, dz - S.get('z0', 0.04), ln - dz)
          if dz > ln - r_ and xin > w - r_:   # rounded corner: inside the quarter circle
            v = min(v, r_ - math.hypot(xin - (w - r_), dz - (ln - r_)))
          return v
        zt, zb = S.get('z', [0.04, 0.115]); xt, xb = S.get('x', [0.085, 0.15])   # scoop: front pocket facing, curved mouth
        t = max(0.0, min(1.0, (dz - zt) / (zb - zt))); xr = xt + (xb - xt) * t ** 0.7
        # outer edge = the side seam (the vertical plane through the hips' mid-depth), not a normal threshold: a
        # normal cut made a stepped, notched facing at the hip (16 Dec close-up)
        return min(abs(x) - xr, dz - zt + 0.0, zb - dz, yc - p.y - 0.004) if nn.y < 0.3 else -1.0
      o = _strip(g, field, nm, S.get('out', 0.0010), S.get('th', 0.0012))
      if o: strips.append((o, S))
  bm.free()
  KIND = {'waist': 'waistband', 'hem': 'hem', 'arm': 'cuff', 'neck': 'collar', 'top': 'band'}
  for o, S in strips:   # each detail kind gets its own copy of the garment material (same look), named for what it is,
    # so the shared small-detail gate (qa/detail_gate.py) can see waistband, belt loops, pockets, fly, cuffs, stitching
    lab = {'band': KIND.get(S.get('edge', 'hem'), 'band'), 'loops': 'beltloop', 'patch': 'backpocket', 'scoop': 'pocket',
           'fly': 'fly', 'legseam': 'seam'}.get(S['k'], S['k'])
    if S.get('rib'): lab += '_rib'
    for i, m in enumerate(o.data.materials):
      if m is None: continue
      key = '%s_%s' % (m.name, lab); mm = bpy.data.materials.get(key) or m.copy()
      mm.name = key; o.data.materials[i] = mm
    outs.append(o); outs.extend(_stitch(o, S.get('stitch', R.get('stitch')), o.name + '_thread'))
  res = []
  if outs:   # one mesh per garment: weights from the shell (nearest), so the details follow it in motion
    for o in outs:
      if not o.vertex_groups:
        for vg in g.vertex_groups: o.vertex_groups.new(name=vg.name)
    G['sel'](outs); bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = R['id'] + '_sewn'
    dt = o.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
    dt.vert_mapping = 'NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
    G['sel']([o]); bpy.ops.object.modifier_apply(modifier='dt'); bpy.ops.object.shade_smooth(); G['adopt'](o); o['tw_detail'] = True; res.append(o)
  print('SEWN', R['id'], len(strips), 'strips', len(outs) - len(strips), 'threads', flush=True)
  return res
