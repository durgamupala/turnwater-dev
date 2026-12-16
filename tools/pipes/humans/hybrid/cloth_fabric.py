# CLOTH_FABRIC (16 Dec, owner: Ama's clothes "look like broken pixels or graphics", "nipple throwing out"): the scan_wear
# shell keeps its shape (the scan's real folds) but stops wearing the scan's own colour bake. That bake is patchy
# (push-pull filled texels, glare, hair and hand shadows, dark bands) and reads as broken pixels close up. Here:
#  1. each face is classed top / bottom by the scan colour it carried (smoothed over neighbours: one clean split)
#  2. cloth_threads (loose flake triangles at the hems) is removed; the frayed cut-off is drawn as a deliberate fray band
#  3. open edges (neckline, sleeve ends, hems) are smoothed along the loop: clean curved hems instead of jagged frills
#  4. the top is relaxed like real fabric: concave dips (cleavage, under-bust) bridged, small peaks (nipples, scan
#     noise) capped a few mm in; big folds kept (outward/inward caps)
#  5. a garment-only UV (the MakeHuman layout, islands packed upright, so the grain stays vertical) at ~0.3 mm/texel
#  6. clean fabric baked from real-scale procedural weave: top = plain-woven cotton (fine weave, slub, turned hem with a
#     stitch line); bottom = light-wash denim (2/1 right-hand twill, indigo warp + white weft, warp slubs, wash
#     mottling, white frayed band at the cut-off hem). Colours = the scan's own median garment colours.
#  7. real thickness (solidify inward, rim at every edge): no see-through, hems have an edge.
# FABRIC_NMAP=1 also bakes a tangent normal map (off: on Ama it gave black streaks on the shorts, bad tangents).
#   blender -b -P cloth_fabric.py -- IN.glb OUT.glb   (env: FABRIC_TEX 4096, FABRIC_THICK_MM 1.2, FABRIC_SPP 4,
#   FABRIC_TOP_RGB / FABRIC_BOT_RGB 'r,g,b' sRGB 0-1 to override, FABRIC_KEEP_THREADS=1, FABRIC_NO_SOLID=1)
# Works on the rigged rest figure (<id>_W_bl.glb; weights kept) and on a posed static glb (idle_W.glb) alike.
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = os.environ.get
TEX = int(E('FABRIC_TEX', '4096')); THICK = float(E('FABRIC_THICK_MM', '1.2')) / 1000; SPP = int(E('FABRIC_SPP', '4'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
rep = {}
obs = [o for o in bpy.data.objects if o.type == 'MESH']
W = [o for o in obs if o.name.startswith('scan_wear')]
if not W: print('CLOTH_FABRIC skip: no scan_wear shell'); sys.exit(0)
W = W[0]
if not E('FABRIC_KEEP_THREADS'):
  for o in [o for o in obs if o.name.startswith('cloth_threads')]: bpy.data.objects.remove(o); rep['threads_removed'] = 1
obs = [o for o in bpy.data.objects if o.type == 'MESH']
me = W.data; mw = W.matrix_world
# ---- 1. class per face from the scan colour it carried ----------------------------------------------------------
mat = me.materials[0]
img = next((n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'albedo' in n.image.name), None) or \
      next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image)
iw, ih = img.size; px = np.empty(iw * ih * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(ih, iw, 4)[..., :3]
uvl = me.uv_layers.active.data
nf = len(me.polygons); col = np.zeros((nf, 3))
for p in me.polygons:
  s = []
  for li in p.loop_indices:
    u, v = uvl[li].uv; s.append(px[min(ih - 1, max(0, int(v * ih))), min(iw - 1, max(0, int(u * iw)))])
  col[p.index] = np.median(np.array(s), 0)
blue = col[:, 2] - col[:, 0]   # bottom (denim) blue > red; top (yellow/cream) red > blue
v2f = [[] for _ in me.vertices]
for p in me.polygons:
  for v in p.vertices: v2f[v].append(p.index)
nb = [np.array(list({f for v in p.vertices for f in v2f[v]} - {p.index}), int) for p in me.polygons]
val = (blue > 0.02).astype(float)
for _ in range(int(E('FABRIC_CLASS_SMOOTH', '6'))): val = np.array([0.4 * val[i] + 0.6 * val[nb[i]].mean() if len(nb[i]) else val[i] for i in range(nf)])
isbot = val > 0.5
rep['faces_top'] = int((~isbot).sum()); rep['faces_bottom'] = int(isbot.sum())
def srgb2lin(c): c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def lin2srgb(c): c = np.asarray(c, float); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(np.maximum(c, 0), 1 / 2.4) - 0.055)
def env_rgb(k):
  v = E(k); return srgb2lin([float(x) for x in v.split(',')]) if v else None
# images load as linear float pixels in Blender for sRGB images? pixels are linear for byte images in sRGB space -> they are
# returned in the image's colour space as stored (sRGB values); medians are taken on bright robust percentiles
top_s = np.percentile(col[~isbot], 60, 0) if (~isbot).any() else np.array([.9, .85, .6])
bot_s = np.percentile(col[isbot], 55, 0) if isbot.any() else np.array([.6, .7, .8])
TOP = env_rgb('FABRIC_TOP_RGB'); BOT = env_rgb('FABRIC_BOT_RGB')
TOP = TOP if TOP is not None else srgb2lin(top_s); BOT = BOT if BOT is not None else srgb2lin(bot_s)
rep['top_srgb'] = [round(float(x), 3) for x in lin2srgb(TOP)]; rep['bot_srgb'] = [round(float(x), 3) for x in lin2srgb(BOT)]
# ---- 2-4. geometry: hems smoothed along their loops, top relaxed --------------------------------------------------
bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
# small holes (open loops < FABRIC_HOLE_M, e.g. scan holes at the nipple tips) are closed first; new faces take the
# loop's mean UV and its class
if float(E('FABRIC_HOLE_M', '0.12')) > 0:
  be0 = [e for e in bm.edges if e.is_boundary]; seen0 = set(); small = []
  adj0 = {}
  for e in be0:
    for v in e.verts: adj0.setdefault(v.index, []).append(e)
  for e0 in be0:
    if e0.index in seen0: continue
    st = [e0]; comp = []; seen0.add(e0.index)
    while st:
      e = st.pop(); comp.append(e)
      for v in e.verts:
        for e2 in adj0[v.index]:
          if e2.index not in seen0: seen0.add(e2.index); st.append(e2)
    fcls = [isbot[f.index] for e in comp for f in e.link_faces]
    if sum(e.calc_length() for e in comp) < float(E('FABRIC_HOLE_M', '0.12')) and fcls and np.mean(fcls) < 0.5: small += comp   # top only (the bust marks); bottom holes sit at the waist under the top
  nf0 = len(bm.faces)
  if small:
    res = bmesh.ops.holes_fill(bm, edges=small, sides=0)
    uvb = bm.loops.layers.uv.active
    for f in res['faces']:
      uvs = [l2[uvb].uv.copy() for v in f.verts for l2 in v.link_loops if l2.face is not f]
      mu = uvs[0] if uvs else Vector((0, 0))   # a real neighbour texel (a mean can fall between islands = unbaked fill)
      for l in f.loops: l[uvb].uv = mu
    bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    rep['holes_filled'] = len(res['faces'])
  isbot = np.concatenate([isbot, np.zeros(len(bm.faces) - nf0, bool)])
  for f in bm.faces[nf0:]:
    nbf = [g.index for e in f.edges for g in e.link_faces if g.index < nf0]
    if nbf: isbot[f.index] = np.mean(isbot[nbf]) > 0.5
# FABRIC_PEEL=N (off: on Ama it opened holes in the seat at 4 passes and shredded, not removed, the crotch fin at 1)
# peel crumpled flaps at open edges (crotch inseam ends, neckline frill folds): an edge face whose normal turns away
# from its neighbours' by more than ~70 deg is removed, a few rings deep
npeel = 0
for _ in range(int(E('FABRIC_PEEL', '0'))):
  bm.normal_update(); dele = []
  for f in bm.faces:
    if not any(e.is_boundary for e in f.edges): continue
    nf_ = [g for e in f.edges for g in e.link_faces if g is not f]
    if not nf_: dele.append(f); continue
    an = sum((g.normal for g in nf_), Vector())
    if an.length < 1e-6 or f.normal.dot(an.normalized()) < float(E('FABRIC_PEEL_DOT', '0.0')): dele.append(f)
  if not dele: break
  keep = np.ones(len(bm.faces), bool)
  for f in dele: keep[f.index] = False
  bmesh.ops.delete(bm, geom=dele, context='FACES'); npeel += len(dele)
  isbot = isbot[keep]; bm.faces.ensure_lookup_table(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table()
loose = [v for v in bm.verts if not v.link_faces]
if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
bm.verts.ensure_lookup_table(); bm.verts.index_update(); bm.edges.ensure_lookup_table(); bm.edges.index_update()
rep['peeled_faces'] = npeel
# fins hanging below the leg openings (the inseam wedge at the crotch): bottom faces lying wholly more than
# FABRIC_FIN_MM below the nearest leg-opening edge vertex are cut away
if isbot.any() and float(E('FABRIC_FIN_MM', '0')) > 0:   # off: cut holes in the seat on Ama (seat sits below the front leg edge)
  bzs = [(mw @ f.calc_center_median()).z for f in bm.faces if isbot[f.index]]; zmid = float(np.median(bzs))
  legv = [v for v in bm.verts if any(e.is_boundary for e in v.link_edges) and (mw @ v.co).z < zmid and any(isbot[f.index] for f in v.link_faces)]
  if legv:
    kdl = KDTree(len(legv))
    for j, v in enumerate(legv): kdl.insert(mw @ v.co, j)
    kdl.balance(); fin = float(E('FABRIC_FIN_MM', '8')) / 1000; cut = []
    for f in bm.faces:
      if not isbot[f.index]: continue
      if all((mw @ v.co).z < (mw @ legv[kdl.find(mw @ v.co)[1]].co).z - fin for v in f.verts): cut.append(f)
    if cut:
      keep = np.ones(len(bm.faces), bool)
      for f in cut: keep[f.index] = False
      bmesh.ops.delete(bm, geom=cut, context='FACES'); isbot = isbot[keep]
      loose = [v for v in bm.verts if not v.link_faces]
      if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
      bm.faces.ensure_lookup_table(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.verts.index_update(); bm.edges.ensure_lookup_table(); bm.edges.index_update()
    rep['fin_faces_cut'] = len(cut)
vcls = np.zeros(len(bm.verts))   # share of bottom faces around each vertex
for v in bm.verts: vcls[v.index] = np.mean([isbot[f.index] for f in v.link_faces]) if v.link_faces else 0
bnd = [v for v in bm.verts if any(e.is_boundary for e in v.link_edges)]
nbnd = 0
for _ in range(int(E('FABRIC_HEM_SMOOTH', '12'))):
  new = {}
  for v in bnd:
    ns = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
    if len(ns) == 2: new[v] = 0.5 * v.co + 0.25 * (ns[0].co + ns[1].co)
  for v, c in new.items(): v.co = c
  nbnd = len(new)
rep['hem_verts_smoothed'] = nbnd
bv_ = set(bnd); ring2 = set()
for v in bnd:
  for e in v.link_edges:
    o_ = e.other_vert(v)
    if o_ not in bv_: ring2.add(o_)
ring3 = set(ring2)
for _r in range(int(E('FABRIC_HEMBAND_RINGS', '4')) - 2):
  for v in list(ring3):
    for e in v.link_edges:
      o_ = e.other_vert(v)
      if o_ not in bv_: ring3.add(o_)
for _ in range(int(E('FABRIC_HEMBAND_IT', '14'))):
  new = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), 0.5) for v in ring3 if v.link_edges}
  for v, c in new.items(): v.co = c
rep['hem_band_verts'] = len(ring3)
# interior ring next to the hem follows half way (no step behind the smoothed edge)
bm.normal_update(); bad = set()
for v in bm.verts:
  ns = [e.other_vert(v) for e in v.link_edges]
  if len(ns) < 3: continue
  an = sum((n.normal for n in ns), Vector())
  if an.length > 1e-6 and v.normal.dot(an.normalized()) < float(E('FABRIC_CRUMPLE_DOT', '0.5')): bad.add(v)
grow = set(bad)
for _ in range(2): grow |= {e.other_vert(v) for v in list(grow) for e in v.link_edges}
grow = [v for v in grow if not any(e.is_boundary for e in v.link_edges)]
for _ in range(int(E('FABRIC_CRUMPLE_IT', '12'))):
  new = {v: v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), 0.5) for v in grow}
  for v, c in new.items(): v.co = c
rep['crumple_verts'] = [len(bad), len(grow)]
P = np.array([mw @ v.co for v in bm.verts]); z0, z1 = P[:, 2].min(), P[:, 2].max(); cy = P[:, 1].mean()
body = max((o for o in obs if o.name.startswith('body')), key=lambda o: len(o.data.vertices))
bz = np.array([(body.matrix_world @ v.co).z for v in body.data.vertices]); H = bz.max() - bz.min(); bz0 = bz.min()
topv = [v for v in bm.verts if vcls[v.index] < 0.5 and not any(e.is_boundary for e in v.link_edges)]
orig = {v: v.co.copy() for v in topv}; nrm = {v: v.normal.copy() for v in topv}
def zone(v):   # chest band in front: bigger caps (bridge the cleavage, flatten nipple points)
  w = mw @ v.co; h = (w.z - bz0) / H
  return 1.0 if (0.66 < h < 0.80 and w.y < cy) else 0.0
zn = {v: zone(v) for v in topv}; chestv = [v for v in topv if zn[v]]
cin = float(E('FABRIC_CAP_IN_MM', '1.0')) / 1000; cinC = float(E('FABRIC_CHEST_IN_MM', '6.0')) / 1000
cout = float(E('FABRIC_CAP_OUT_MM', '1.5')) / 1000; coutC = float(E('FABRIC_CHEST_OUT_MM', '8.0')) / 1000
for it in range(int(E('FABRIC_RELAX', '120'))):
  new = {}
  for v in (topv if it < 30 else chestv):
    ns = [e.other_vert(v) for e in v.link_edges]
    if not ns: continue
    c = sum((n.co for n in ns), Vector()) / len(ns)
    k = 0.5 if zn[v] else 0.25
    p = v.co.lerp(c, k); d = (p - orig[v]).dot(nrm[v]); t = (p - orig[v]) - nrm[v] * d   # tangent slide kept small
    lo = -(cinC if zn[v] else cin); hi = coutC if zn[v] else cout
    d = min(hi, max(lo, d)); new[v] = orig[v] + nrm[v] * d + t * 0.3
  for v, c in new.items(): v.co = c
# chest: fabric spans the bust: each chest vertex goes to the mean of the shell within FABRIC_CHEST_R_CM (the nipple
# point and the cleavage dip vanish, the bust's big shape stays), never closer than FABRIC_SKIN_GAP_MM to the body
if chestv:
  from mathutils.bvhtree import BVHTree
  R = float(E('FABRIC_CHEST_R_CM', '3.5')) / 100
  kd = KDTree(len(topv))
  for j, v in enumerate(topv): kd.insert(v.co, j)
  kd.balance(); cur = [v.co.copy() for v in topv]; idx = {v: j for j, v in enumerate(topv)}
  dg = bpy.context.evaluated_depsgraph_get(); bo = body.evaluated_get(dg); bme = bo.to_mesh()
  bbm = bmesh.new(); bbm.from_mesh(bme); bbm.transform(body.matrix_world); bt = BVHTree.FromBMesh(bbm)
  gap = float(E('FABRIC_SKIN_GAP_MM', '2.5')) / 1000; npush = 0; inv = mw.inverted()
  for v in chestv:
    ns = kd.find_range(v.co, R)
    if len(ns) < 4: continue
    wsum = 0; acc = Vector()
    for co, j, d in ns: w_ = 1 - d / R; acc += cur[j] * w_; wsum += w_
    t = acc / wsum; k = min(1.0, max(0.0, ((mw @ v.co).z - bz0) / H)); v.co = t
    wco = mw @ v.co; hit = bt.find_nearest(wco)
    if hit[0] is not None:
      dv = wco - hit[0]
      if hit[3] < 0.02 and dv.dot(hit[1]) < gap: v.co = inv @ (hit[0] + hit[1] * gap); npush += 1
  rep['chest_pushed_out_by_body'] = npush; bbm.free()
mv = np.array([(v.co - orig[v]).dot(nrm[v]) for v in topv]) * 1000
rep['relax_mm'] = {'in_max': round(float(-mv.min()), 2), 'out_max': round(float(mv.max()), 2), 'chest_verts': int(sum(zn.values()))}
# hem loops = open-edge loops >= FABRIC_HEM_LOOP_M long (neckline, sleeves, hems); small holes and cut pieces are not hems.
# On the bottom garment only loops below its middle count (leg openings), not the waist cut under the top.
def find_hems():
  global loops_, bset, zb, LM
  be = [e for e in bm.edges if e.is_boundary]; seen = set(); bset = set(); loops_ = []
  adj = {}
  for e in be:
    for v in e.verts: adj.setdefault(v.index, []).append(e)
  for e0 in be:
    if e0.index in seen: continue
    st = [e0]; comp = []; seen.add(e0.index)
    while st:
      e = st.pop(); comp.append(e)
      for v in e.verts:
        for e2 in adj[v.index]:
          if e2.index not in seen: seen.add(e2.index); st.append(e2)
    vs = {v.index for e in comp for v in e.verts}; ln = sum(e.calc_length() for e in comp)
    cxyz = np.mean([tuple(mw @ bm.verts[i].co) for i in vs], 0); zc = float(cxyz[2]); cb = float(np.mean([vcls[i] for i in vs]))
    loops_.append((ln, zc, cb, vs, cxyz))
    if ln >= 0.2 and E('FABRIC_DEBUG'): print('LOOP', round(ln, 2), round(zc, 3), round(cb, 2), len(vs), flush=True)
  zb = np.median([(mw @ v.co).z for v in bm.verts if vcls[v.index] >= 0.5]) if (vcls >= 0.5).any() else -1e9
  LM = float(E('FABRIC_HEM_LOOP_M', '0.2'))
  for ln, zc, cb, vs, c_ in loops_:
    if ln < LM: continue
    if cb >= 0.5 and zc > zb: continue
    # an inner layer's cut edge (CLOTH_LAYER underlap, inner sleeve) runs beside a longer real hem of the same garment
    if any(l2[0] > ln and l2[0] >= LM and (l2[2] >= 0.5) == (cb >= 0.5) and abs(l2[1] - zc) < 0.05 and np.linalg.norm((l2[4] - c_)[:2]) < 0.12 for l2 in loops_): continue
    bset |= vs
find_hems()
rep['hem_loops'] = sorted([round(l[0], 2) for l in loops_ if l[0] >= 0.2], reverse=True)[:10]; rep['hem_verts'] = len(bset)
# FABRIC_INSEAM=1 (16 Dec): the scan_wear shell leaves a fin of cloth between the legs where the two leg tubes meet
# (the scan never saw the inseam). Shorts vertices within FABRIC_INSEAM_CM of the crotch point (between the two leg
# openings) that sit off the skin are laid onto the inner thigh / crotch skin at FABRIC_SKIN_GAP_MM, blended by distance.
from mathutils.bvhtree import BVHTree
def body_bvh():
  dg = bpy.context.evaluated_depsgraph_get(); bo = body.evaluated_get(dg); bme = bo.to_mesh()
  b_ = bmesh.new(); b_.from_mesh(bme); b_.transform(body.matrix_world); t_ = BVHTree.FromBMesh(b_); b_.free(); return t_
if E('FABRIC_INSEAM'):
  cl_l = bm.verts.layers.float.new('tw_cls')
  for v in bm.verts: v[cl_l] = vcls[v.index]
  legs = sorted([l for l in loops_ if l[2] >= 0.5 and l[1] < zb and l[0] >= LM], key=lambda l: -l[0])[:2]
  if len(legs) == 2:
    mid = (legs[0][4] + legs[1][4]) / 2
    # the fin hangs from the crotch between the legs: bottom faces near the mid line (FABRIC_INSEAM_CM in xy) that lie
    # below the inner hem (75th percentile z of the leg-edge verts near the mid line) are cut, then tiny islands go
    lv = np.array([tuple(mw @ bm.verts[i].co) for l in legs for i in l[3]])
    lvn = lv[np.linalg.norm(lv[:, :2] - mid[:2], axis=1) < 0.06]
    zin = float(np.percentile(lvn[:, 2], 75)) if len(lvn) > 3 else float(mid[2])
    R = float(E('FABRIC_INSEAM_CM', '4.5')) / 100; cut = []
    for f in bm.faces:
      c = mw @ f.calc_center_median()
      if np.linalg.norm(np.array(c[:2]) - mid[:2]) < R and c.z < zin - 0.003 and all(vcls[v.index] >= 0.5 for v in f.verts): cut.append(f)
    if cut: bmesh.ops.delete(bm, geom=cut, context='FACES')
    bm.faces.ensure_lookup_table(); bm.faces.index_update()
    # islands under 30 faces (scraps the scan left floating near the legs)
    seenf = set(); scraps = []
    for f0 in bm.faces:
      if f0.index in seenf: continue
      st = [f0]; comp = []; seenf.add(f0.index)
      while st:
        f = st.pop(); comp.append(f)
        for e in f.edges:
          for g in e.link_faces:
            if g.index not in seenf: seenf.add(g.index); st.append(g)
      if len(comp) < 30: scraps += comp
    if scraps: bmesh.ops.delete(bm, geom=scraps, context='FACES')
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    bm.verts.ensure_lookup_table(); bm.verts.index_update(); bm.faces.ensure_lookup_table(); bm.faces.index_update(); bm.edges.ensure_lookup_table(); bm.edges.index_update()
    rep['inseam'] = {'fin_faces': len(cut), 'scrap_faces': len(scraps), 'inner_hem_z': round(zin, 3)}
  vcls = np.array([v[cl_l] for v in bm.verts]); bm.verts.layers.float.remove(cl_l); find_hems()
# (16 Dec eye-check on Ama: the tuck at 4 and 8 mm made the neckline frill read MORE ragged; leave off)
# FABRIC_NECK_TUCK=1: the neckline edge turned under like a sewn hem: the edge ring goes FABRIC_TUCK_MM toward the body,
# the next rings less, so the frill's inside (grey back faces) no longer shows from outside
if E('FABRIC_NECK_TUCK'):
  tops = [l for l in loops_ if l[2] < 0.5 and l[0] >= LM]
  if tops:
    neck = max(tops, key=lambda l: l[1]); r0 = {bm.verts[i] for i in neck[3]}; rings = [r0]; seen_ = set(r0)
    for _ in range(2):
      nxt = {e.other_vert(v) for v in rings[-1] for e in v.link_edges} - seen_; seen_ |= nxt; rings.append(nxt)
    bm.normal_update(); tk = float(E('FABRIC_TUCK_MM', '4')) / 1000
    for k_, ring in zip((1.0, 0.5, 0.2), rings):
      for v in ring: v.co = v.co - v.normal * tk * k_
    rep['neck_tuck'] = [len(r) for r in rings]
bm.to_mesh(me); bm.free(); me.update()
# ---- body skin at the garment's cut edge: scan_wear hides the body faces under the cloth; the kept skin next to that
# cut had crumpled faces (brown flakes below the shorts hem). Smooth the body verts within FABRIC_SKINEDGE_CM of the
# body's open edge (only near the garment): flakes unfold, the leg shape stays (boundary ring itself kept).
if not E('FABRIC_NO_SKINEDGE'):
  kds = KDTree(len(me.vertices))
  for i, v in enumerate(me.vertices): kds.insert(mw @ v.co, i)
  kds.balance()
  bb = bmesh.new(); bb.from_mesh(body.data); bb.verts.ensure_lookup_table(); bmw = body.matrix_world
  R2 = float(E('FABRIC_SKINEDGE_CM', '6' if E('FABRIC_INSEAM') else '3')) / 100   # the inseam cut leaves skin edge further from the cloth
  near = lambda v: kds.find(bmw @ v.co)[2] < R2
  ob_ = [v for v in bb.verts if any(e.is_boundary for e in v.link_edges) and near(v)]
  if ob_:
    kdb = KDTree(len(ob_))
    for j, v in enumerate(ob_): kdb.insert(v.co, j)
    kdb.balance()
    band = [v for v in bb.verts if kdb.find(v.co)[2] < R2 and near(v)]
    for _ in range(int(E('FABRIC_SKINEDGE_IT', '40' if E('FABRIC_INSEAM') else '30'))):
      new_ = {}
      for v in band:
        bn = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
        ns = bn if len(bn) == 2 else [e.other_vert(v) for e in v.link_edges]
        if ns: new_[v] = v.co.lerp(sum((n.co for n in ns), Vector()) / len(ns), 0.5)
      for v, c in new_.items(): v.co = c
    bb.to_mesh(body.data); body.data.update(); rep['skin_edge_verts_smoothed'] = len(band)
  bb.free()
# ---- hem distance per vertex (mm, to the open edges of its own garment) ---------------------------------------------
Pw = [mw @ v.co for v in me.vertices]
vb = vcls >= 0.5
hem = np.full(len(Pw), 99.0)
for cls in (False, True):
  ids = [i for i in bset if vb[i] == cls]
  if not ids: continue
  kd = KDTree(len(ids))
  for j, i in enumerate(ids): kd.insert(Pw[i], j)
  kd.balance()
  for i in range(len(Pw)):
    if vb[i] == cls: hem[i] = min(99.0, kd.find(Pw[i])[2] * 1000)
rep['hem_mm_pct'] = [round(float(x), 1) for x in np.percentile(hem, [5, 25, 50, 75])]
ca = me.color_attributes.new('tw_fab', 'FLOAT_COLOR', 'POINT')
for i in range(len(Pw)): ca.data[i].color = (float(vb[i]), float(hem[i]) / 100, 0, 1)
# ---- 5. garment-only UV, MakeHuman islands packed upright ------------------------------------------------------------
src = me.uv_layers.active; uvn = me.uv_layers.new(name='fabric_uv')
for i, l in enumerate(src.data): uvn.data[i].uv = l.uv
me.uv_layers.active = uvn
bpy.ops.object.select_all(action='DESELECT'); W.select_set(True); bpy.context.view_layer.objects.active = W
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=False, margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
me = W.data; uvn = me.uv_layers['fabric_uv']
a3 = sum(p.area for p in me.polygons)   # mesh space (scale 1 on these figures)
auv = 0.0
for p in me.polygons:
  uv = [uvn.data[li].uv for li in p.loop_indices]
  for k in range(1, len(uv) - 1):
    auv += abs((uv[k].x - uv[0].x) * (uv[k + 1].y - uv[0].y) - (uv[k + 1].x - uv[0].x) * (uv[k].y - uv[0].y)) / 2
S_MM = math.sqrt(a3 / max(auv, 1e-9)) * 1000   # mm per UV unit
rep['mm_per_texel'] = round(S_MM / TEX, 4); rep['a3'] = a3; rep['auv'] = auv
# ---- 6. fabric shader (bake source) ------------------------------------------------------------------------------
fm = bpy.data.materials.new('fabric_bake'); fm.use_nodes = True; nt = fm.node_tree; N = nt.nodes; L = nt.links
for n in list(N): N.remove(n)
def node(t, **kw):
  n = N.new(t)
  for k, v in kw.items():
    if k.startswith('in_'): n.inputs[k[3:].replace('_', ' ')].default_value = v
    else: setattr(n, k, v)
  return n
def m(op, a, b=None, clamp=False):
  n = node('ShaderNodeMath', operation=op, use_clamp=clamp)
  for i, x in enumerate((a, b)):
    if x is None: continue
    if isinstance(x, (int, float)): n.inputs[i].default_value = x
    else: L.new(x, n.inputs[i])
  return n.outputs[0]
def mix(f, a, b):   # colour mix
  n = node('ShaderNodeMix', data_type='RGBA')
  for sock, x in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
    if isinstance(x, (int, float)): sock.default_value = x
    elif isinstance(x, (tuple, list)): sock.default_value = (*x, 1) if len(x) == 3 else x
    else: L.new(x, sock)
  return n.outputs[2]
tc = node('ShaderNodeUVMap', uv_map='fabric_uv')
mp = node('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (S_MM, S_MM, S_MM); L.new(tc.outputs[0], mp.inputs[0])
sx = node('ShaderNodeSeparateXYZ'); L.new(mp.outputs[0], sx.inputs[0]); X, Y = sx.outputs[0], sx.outputs[1]   # mm, Y = up the body (grain)
at = node('ShaderNodeAttribute', attribute_name='tw_fab'); sa = node('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sa.inputs[0])
ISB = m('GREATER_THAN', sa.outputs[0], 0.5); HEM = m('MULTIPLY', sa.outputs[1], 100.0)   # mm to the hem
def noise(scale_xy, sc, detail=2.0, rough=0.5):
  mm = node('ShaderNodeMapping'); mm.inputs['Scale'].default_value = (*scale_xy, 1); L.new(mp.outputs[0], mm.inputs[0])
  nn = node('ShaderNodeTexNoise', in_Scale=sc, in_Detail=detail, in_Roughness=rough); L.new(mm.outputs[0], nn.inputs['Vector']); return nn.outputs[0]
TAU = 2 * math.pi
# denim: 2/1 right-hand twill, wale pitch ~0.75 mm along (x + y); warp threads vertical ~0.25 mm, weft white
tw_ = m('SINE', m('MULTIPLY', m('ADD', X, Y), TAU / 0.75))
twill = m('POWER', m('MULTIPLY', m('ADD', tw_, 1.0), 0.5), 1.6)   # 0..1, narrow white weft lines
slub = noise((1.0, 0.04), 0.9, 3.0, 0.6)          # warp slubs: long vertical streaks
wash = noise((1, 1), 0.012, 3.0, 0.55)            # wash mottling ~ 8 cm
bot_dark = tuple(float(x) for x in np.clip(BOT * np.array([0.62, 0.74, 0.92]), 0, 1))
bot_lite = tuple(float(x) for x in np.clip(BOT * 1.25 + 0.08, 0, 1))
den = mix(m('MULTIPLY', twill, 0.55), bot_dark, bot_lite)
den = mix(m('MULTIPLY', m('SUBTRACT', slub, 0.5), 0.9, clamp=True), den, bot_lite)
den = mix(m('MULTIPLY', m('SUBTRACT', wash, 0.45), 1.2, clamp=True), den, bot_lite)
# frayed cut-off: last 10 mm = loose white weft threads (vertical strands, uneven length), 10-14 mm thinning blue
fr_n = noise((1.0, 0.02), 2.2, 2.0, 0.5)
fray = m('LESS_THAN', HEM, m('ADD', 2.5, m('MULTIPLY', fr_n, 5.0)))
den = mix(m('MULTIPLY', fray, 0.45), den, tuple(float(x) for x in np.clip(BOT * 1.35 + 0.1, 0, 1)))
# top: plain-woven cotton ~0.3 mm, slub, turned hem band 8 mm darker with a stitch line at 6 mm
pw_ = m('MULTIPLY', m('SINE', m('MULTIPLY', X, TAU / 0.45)), m('SINE', m('MULTIPLY', Y, TAU / 0.45)))
tslub = noise((0.05, 1.0), 1.5, 3.0, 0.6)
top_c = tuple(float(x) for x in TOP)
top_d = tuple(float(x) for x in np.clip(TOP * 0.86, 0, 1)); top_l = tuple(float(x) for x in np.clip(TOP * 1.06, 0, 1))
cot = mix(0.5, top_d, top_l)
cot = mix(m('MULTIPLY', m('SUBTRACT', tslub, 0.5), 0.6, clamp=True), cot, top_l)
band = m('LESS_THAN', HEM, 8.0)
cot = mix(m('MULTIPLY', band, 0.35), cot, top_d)
stitch_on = m('MULTIPLY', m('LESS_THAN', m('ABSOLUTE', m('SUBTRACT', HEM, 6.0)), 0.45), m('GREATER_THAN', m('SINE', m('MULTIPLY', m('ADD', X, Y), TAU / 3.0)), -0.2))
cot = mix(m('MULTIPLY', stitch_on, 0.7), cot, tuple(float(x) for x in np.clip(TOP * 0.7, 0, 1)))
geo = node('ShaderNodeNewGeometry'); PT = m('SUBTRACT', geo.outputs['Pointiness'], 0.5)   # >0 convex
fade = noise((1, 1), 0.006, 2.0, 0.5)                                                  # ~15 cm soft blotches
den = mix(m('MULTIPLY', PT, float(E('FABRIC_DEN_WEAR', '6.0')), clamp=True), den, bot_lite)
den = mix(m('MULTIPLY', m('SUBTRACT', 0.0, PT), float(E('FABRIC_DEN_CREASE', '4.0')), clamp=True), den, bot_dark)
den = mix(m('MULTIPLY', m('SUBTRACT', fade, 0.5), 0.8, clamp=True), den, bot_lite)
cot = mix(m('MULTIPLY', m('SUBTRACT', 0.0, PT), 2.0, clamp=True), cot, top_d)
cot = mix(m('MULTIPLY', m('SUBTRACT', fade, 0.5), 0.35, clamp=True), cot, top_l)
COL = mix(ISB, cot, den)
# height (bump): twill ridges / cotton weave, slubs, hem step
h_den = m('ADD', m('MULTIPLY', twill, 1.0), m('MULTIPLY', slub, 0.6))
h_den = m('ADD', h_den, m('MULTIPLY', fray, 0.8))
h_cot = m('ADD', 0.0, m('ADD', m('MULTIPLY', band, 0.9), m('MULTIPLY', stitch_on, -0.8)))
HGT = node('ShaderNodeMix', data_type='FLOAT'); L.new(ISB, HGT.inputs[0]); L.new(h_cot, HGT.inputs[2]); L.new(h_den, HGT.inputs[3])
bump = node('ShaderNodeBump', in_Strength=0.35, in_Distance=0.0004); L.new(HGT.outputs[0], bump.inputs['Height'])
ROUGH = node('ShaderNodeMix', data_type='FLOAT'); L.new(ISB, ROUGH.inputs[0]); ROUGH.inputs[2].default_value = 0.86; ROUGH.inputs[3].default_value = 0.8
bs = node('ShaderNodeBsdfPrincipled'); L.new(COL, bs.inputs['Base Color']); L.new(bump.outputs[0], bs.inputs['Normal']); L.new(ROUGH.outputs[0], bs.inputs['Roughness'])
out = node('ShaderNodeOutputMaterial'); L.new(bs.outputs[0], out.inputs[0])
timg = node('ShaderNodeTexImage')
keep_mats = list(me.materials); me.materials.clear(); me.materials.append(fm)
for p in me.polygons: p.material_index = 0
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.device = 'CPU'
sc.render.bake.margin = 8; sc.render.bake.use_clear = False
def bake(kind, name, noncolor):
  im = bpy.data.images.new(name, TEX, TEX, alpha=False, float_buffer=False)
  if noncolor: im.colorspace_settings.name = 'Non-Color'
  fill = {'fabric_albedo': (*[float(x) for x in lin2srgb(TOP)], 1), 'fabric_normal': (0.5, 0.5, 1, 1), 'fabric_rough': (0.85, 0.85, 0.85, 1)}[name]
  im.generated_color = fill   # unbaked texels (degenerate-UV faces from the layer refill) read as the top's baked tone
  timg.image = im; N.active = timg
  kw = dict(type=kind, uv_layer='fabric_uv', margin=8, use_clear=False)
  if kind == 'DIFFUSE': kw['pass_filter'] = {'COLOR'}
  if kind == 'NORMAL': kw['normal_space'] = 'TANGENT'
  bpy.ops.object.bake(**kw); return im
# the armature modifier stays on (evaluated mesh = this pose); hide other objects from the bake
for o in bpy.data.objects:
  if o is not W: o.hide_render = True
alb = bake('DIFFUSE', 'fabric_albedo', False); nmap = bake('NORMAL', 'fabric_normal', True) if E('FABRIC_NMAP') else None; rgh = bake('ROUGHNESS', 'fabric_rough', True)
for o in bpy.data.objects: o.hide_render = False
# ---- final material (glTF friendly: base colour, normal map, roughness via G, sheen for cotton) -------------------
for n in list(N): N.remove(n)
tc = node('ShaderNodeUVMap', uv_map='fabric_uv')
ia = node('ShaderNodeTexImage', image=alb); inm = node('ShaderNodeTexImage', image=nmap); ir = node('ShaderNodeTexImage', image=rgh)  # nmap None: node unused
for i_ in (ia, inm, ir): L.new(tc.outputs[0], i_.inputs[0])
nmn = node('ShaderNodeNormalMap', uv_map='fabric_uv'); L.new(inm.outputs[0], nmn.inputs['Color'])
spl = node('ShaderNodeSeparateColor'); L.new(ir.outputs[0], spl.inputs[0])
bs = node('ShaderNodeBsdfPrincipled'); L.new(ia.outputs[0], bs.inputs['Base Color']); (None if not E('FABRIC_NMAP') else L.new(nmn.outputs[0], bs.inputs['Normal'])); L.new(spl.outputs[1], bs.inputs['Roughness'])
bs.inputs['Sheen Weight'].default_value = 0.35; bs.inputs['Sheen Roughness'].default_value = 0.5
out = node('ShaderNodeOutputMaterial'); L.new(bs.outputs[0], out.inputs[0])
fm.name = 'fabric'
for s_ in [l for l in me.uv_layers if l.name != 'fabric_uv']: me.uv_layers.remove(s_)
me.attributes.remove(me.attributes['tw_fab'])
# smooth shading everywhere on the shell: sharp_edge marks copied from the body's UV seams split the normals and drew
# seam-like lines (centre back V, a wavy line across the top's front)
if 'sharp_edge' in me.attributes: me.attributes.remove(me.attributes['sharp_edge'])
if 'sharp_face' in me.attributes: me.attributes.remove(me.attributes['sharp_face'])
for p in me.polygons: p.use_smooth = True
# ---- 7. thickness --------------------------------------------------------------------------------------------------
if not E('FABRIC_NO_SOLID') and THICK > 0:
  mods = list(W.modifiers)
  sm = W.modifiers.new('solid', 'SOLIDIFY'); sm.thickness = THICK; sm.offset = -1.0; sm.use_rim = True; sm.use_even_offset = False; sm.nonmanifold_thickness_mode = 'FIXED'
  # apply above the armature modifier: move it first
  bpy.context.view_layer.objects.active = W
  while W.modifiers[0].name != 'solid': bpy.ops.object.modifier_move_up(modifier='solid')
  bpy.ops.object.modifier_apply(modifier='solid')
  rep['faces_after_solid'] = len(W.data.polygons)
d_ = os.path.dirname(os.path.abspath(OUT))
for im in [x for x in (alb, nmap, rgh) if x]:
  im.filepath_raw = os.path.join(d_, im.name + '.png'); im.file_format = 'PNG'; im.save()
has_arm = any(o.type == 'ARMATURE' for o in bpy.data.objects)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=has_arm, export_animations=has_arm, export_yup=True)
print('CLOTH_FABRIC', json.dumps(rep))
sys.stdout.flush(); os._exit(0)
