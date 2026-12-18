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
# tiny holes holes_fill leaves open (3-vert slivers, coincident verts at the scan's nipple tips) stay boundary: the
# relax/span below skips boundary verts, so they stayed pinned at the old nipple point = a nub through the top.
# Collapse each remaining small top loop to its centroid (FABRIC_PINCH_M; 0 = off).
pm = float(E('FABRIC_PINCH_M', '0.06')); npin = 0
if pm > 0:
  bm.faces.ensure_lookup_table(); bm.faces.index_update(); cl0 = bm.faces.layers.int.new('tw_isbot0')
  for f in bm.faces: f[cl0] = int(isbot[f.index])
  bm.edges.ensure_lookup_table(); be1 = [e for e in bm.edges if e.is_boundary]; seen1 = set(); groups = []
  adj1 = {}
  for e in be1:
    for v in e.verts: adj1.setdefault(v, []).append(e)
  for e0 in be1:
    if e0 in seen1: continue
    st = [e0]; comp = []; seen1.add(e0)
    while st:
      e = st.pop(); comp.append(e)
      for v in e.verts:
        for e2 in adj1[v]:
          if e2 not in seen1: seen1.add(e2); st.append(e2)
    fc = [isbot[f.index] for e in comp for f in e.link_faces if f.index < len(isbot)]
    if sum(e.calc_length() for e in comp) < pm and fc and np.mean(fc) < 0.5:
      groups.append(list({v for e in comp for v in e.verts}))
  for g in groups:
    if any(not v.is_valid for v in g): continue
    ctr = sum((v.co for v in g), Vector()) / len(g)
    bmesh.ops.pointmerge(bm, verts=g, merge_co=ctr); npin += 1
  bm.faces.index_update(); bm.verts.index_update(); bm.edges.index_update()
  bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
  isbot = np.array([bool(f[cl0]) for f in bm.faces]); bm.faces.layers.int.remove(cl0)
rep['tiny_holes_pinched'] = npin
# dense knots: the scan's nipple relief is a 2 cm ball of sub-mm triangles (1300 edges, valence 12) that relax and
# span squeeze further; it shades as a nub through the top whatever its height. Top verts (not on an open edge) closer
# than FABRIC_WELD_MM are welded so the patch becomes ordinary cloth mesh before the relax (0 = off).
wmm = float(E('FABRIC_WELD_MM', '2.0')) / 1000; nweld = 0
if wmm > 0:
  bm.faces.ensure_lookup_table(); bm.faces.index_update(); cl1 = bm.faces.layers.int.new('tw_isbot1')
  for f in bm.faces: f[cl1] = int(isbot[f.index])
  nv0 = len(bm.verts)
  wv = [v for v in bm.verts if not v.is_boundary and v.link_faces and all(not isbot[f.index] for f in v.link_faces)]
  bmesh.ops.remove_doubles(bm, verts=wv, dist=wmm)
  dg_ = bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:] if False else list(bm.edges), dist=wmm * 0.25)
  bm.faces.index_update(); bm.verts.index_update(); bm.edges.index_update()
  bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
  isbot = np.array([bool(f[cl1]) for f in bm.faces]); bm.faces.layers.int.remove(cl1); nweld = nv0 - len(bm.verts)
rep['knot_verts_welded'] = nweld
# knots rebuilt: the scan's nipple relief is a dense, folded ball of sub-mm triangles (~1300 edges in 2 cm) that no
# smoothing can untangle (Laplacian collapses it to a dot, a disk spread crumples it into a rosette). Faces of a front
# top knot (mean edge < FABRIC_KNOT_FRAC x median, >= 3 cm from any hem loop) within FABRIC_KNOT_R_CM are cut out and
# the hole refilled with plain grid cloth that the relax + chest span below shape like the rest (0 = off).
KR = float(E('FABRIC_KNOT_R_CM', '3.2')) / 100; nkc = 0; nkf = 0
if KR > 0:
  bdy = max((o for o in obs if o.name.startswith('body')), key=lambda o: len(o.data.vertices))
  BZ = np.array([(bdy.matrix_world @ v.co).z for v in bdy.data.vertices]); BH = BZ.max() - BZ.min(); BZ0 = BZ.min()
  CY = float(np.mean([(mw @ v.co).y for v in bm.verts]))
  bm.edges.ensure_lookup_table(); Lmed = float(np.median([e.calc_length() for e in bm.edges]))
  hv = []; seenh = set()
  for v0 in [v for v in bm.verts if v.is_boundary]:
    if v0 in seenh: continue
    st = [v0]; cp = {v0}; ln = 0.0
    while st:
      x = st.pop()
      for e in x.link_edges:
        if e.is_boundary:
          y = e.other_vert(x)
          if y not in cp: cp.add(y); st.append(y); ln += e.calc_length()
    seenh |= cp
    if ln >= 0.2: hv += list(cp)
  kh = KDTree(max(1, len(hv)))
  for j, v in enumerate(hv): kh.insert(v.co, j)
  kh.balance(); kc = []
  for v in bm.verts:
    if len(v.link_edges) < 3 or not v.link_faces or any(isbot[f.index] for f in v.link_faces): continue
    w = mw @ v.co; h = (w.z - BZ0) / BH
    if not (0.5 < h < 0.85 and w.y < CY) or (hv and kh.find(v.co)[2] < 0.03): continue
    if np.mean([e.calc_length() for e in v.link_edges]) < float(E('FABRIC_KNOT_FRAC', '0.3')) * Lmed: kc.append(v.co.copy())
  cl_ = []   # dense verts clustered within 2 KR; centre = their mean (the relief's middle, not its first vertex)
  for p_ in kc:
    for g in cl_:
      if (g[0] / g[1] - p_).length < 2 * KR: g[0] += p_; g[1] += 1; break
    else: cl_.append([p_.copy(), 1])
  kc = [g[0] / g[1] for g in cl_]
  if kc:
    bm.faces.ensure_lookup_table(); bm.faces.index_update(); cl2 = bm.faces.layers.int.new('tw_isbot2')
    for f in bm.faces: f[cl2] = int(isbot[f.index])
    uvb = bm.loops.layers.uv.active
    for c in kc:
      cut = [f for f in bm.faces if not f[cl2] and any((v.co - c).length < KR for v in f.verts) and not (hv and min(kh.find(v.co)[2] for v in f.verts) < float(E('FABRIC_KNOT_HEM_CM', '3.0')) / 100)]
      if len(cut) < 8: continue
      cutset = set(cut)
      rimuv = [l[uvb].uv.copy() for f in cut for v in f.verts for l in v.link_loops if l.face not in cutset]
      bmesh.ops.delete(bm, geom=cut, context='FACES_ONLY')
      lone = [v for v in bm.verts if v.is_valid and not v.link_edges]
      if lone: bmesh.ops.delete(bm, geom=lone, context='VERTS')
      le = [e for e in bm.edges if e.is_valid and not e.link_faces]
      if le: bmesh.ops.delete(bm, geom=le, context='EDGES')
      bm.edges.ensure_lookup_table()
      for _try in range(4):   # a bow-tie vertex on the loop stops holes_fill: cut one more ring and retry
        hole = []; seenb = set()   # whole open-edge loops touching the cut (a loop cut by a distance test never closes)
        for e0 in [e for e in bm.edges if e.is_boundary and any((v.co - c).length < KR * 1.2 for v in e.verts)]:
          if e0 in seenb: continue
          st = [e0]; cp = [e0]; seenb.add(e0)
          while st:
            e = st.pop()
            for v in e.verts:
              for e2 in v.link_edges:
                if e2.is_boundary and e2 not in seenb: seenb.add(e2); st.append(e2); cp.append(e2)
          if sum(e.calc_length() for e in cp) < 2 * math.pi * KR * 2.5: hole += cp
        oldf = set(bm.faces)
        res = bmesh.ops.holes_fill(bm, edges=hole, sides=0); nf = list(res['faces'])
        if E('FABRIC_DEBUG'): print('KNOTFILL', tuple(round(x, 3) for x in c), 'cut', len(cut), 'hole_edges', len(hole), 'filled', len(nf))
        if nf: break
        hv_ = {v for e in hole for v in e.verts}; ring_ = list({f for v in hv_ for f in v.link_faces})
        if not ring_: break
        bmesh.ops.delete(bm, geom=ring_, context='FACES_ONLY')
        for gg in ([v for v in bm.verts if v.is_valid and not v.link_edges], ):
          if gg: bmesh.ops.delete(bm, geom=gg, context='VERTS')
        le = [e for e in bm.edges if e.is_valid and not e.link_faces]
        if le: bmesh.ops.delete(bm, geom=le, context='EDGES')
        bm.edges.ensure_lookup_table()
      if not nf: continue
      # radial patch: poke the lid (centre vertex), split every spoke into FABRIC_KNOT_CUTS+1 rings, triangulate:
      # a fold-free star around the centre with even rings (beauty + subdivide gave a lumpy, uneven fan)
      pk = bmesh.ops.poke(bm, faces=nf); ctrv = list(pk['verts'])
      nf = list(pk['faces']); spokes = list({e for f in nf for e in f.edges if any(v in ctrv for v in e.verts)})
      sub = bmesh.ops.subdivide_edges(bm, edges=spokes, cuts=int(E('FABRIC_KNOT_CUTS', '3')), use_grid_fill=False)
      nf = [f for f in bm.faces if f not in oldf]
      bmesh.ops.triangulate(bm, faces=[f for f in nf if len(f.verts) > 3], quad_method='BEAUTY', ngon_method='BEAUTY')
      nf = [f for f in bm.faces if f not in oldf]
      for f in nf:
        f[cl2] = 0
        for l in f.loops: l[uvb].uv = rimuv[0] if rimuv else l[uvb].uv
      # winding follows the cloth around it (scan shells have mixed winding: a flipped patch shades as a dark ring)
      nfs = set(nf); rimf = {g for f in nf for e in f.edges for g in e.link_faces if g not in nfs}
      bm.normal_update(); rn = sum((g.normal for g in rimf), Vector())
      flip = [f for f in nf if f.normal.dot(rn) < 0]
      if flip: bmesh.ops.reverse_faces(bm, faces=flip)
      # interior lifted onto a quadratic fit of the cloth ring around the hole (the bust's dome, not a flat lid)
      ring = [v.co.copy() for g in rimf for v in g.verts if KR * 0.8 < (v.co - c).length < KR * 2.0]
      inn = [v for f in nf for v in f.verts if all(g in nfs for g in v.link_faces)]
      if len(ring) >= 12 and inn:
        A_ = np.array([tuple(x) for x in ring]); m0 = A_.mean(0); _, _, Vt = np.linalg.svd(A_ - m0); n_ = Vt[2]
        uA = (A_ - m0) @ Vt[0]; wA = (A_ - m0) @ Vt[1]; hA = (A_ - m0) @ n_
        cf = np.linalg.lstsq(np.stack([np.ones_like(uA), uA, wA, uA * uA, uA * wA, wA * wA], 1), hA, rcond=None)[0]
        for v in set(inn):
          q = np.array(tuple(v.co)) - m0; u, w = q @ Vt[0], q @ Vt[1]
          v.co = Vector(tuple(m0 + Vt[0] * u + Vt[1] * w + n_ * (cf @ np.array([1, u, w, u * u, u * w, w * w]))))
      nkc += 1; nkf += len(nf)
    bm.faces.index_update(); bm.verts.index_update(); bm.edges.index_update()
    bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
    isbot = np.array([bool(f[cl2]) for f in bm.faces]); bm.faces.layers.int.remove(cl2)
  if E('FABRIC_DEBUG'): print('KNOTS', [tuple(round(x, 3) for x in (mw @ c)) for c in kc])
rep['knots_rebuilt'] = {'centres': nkc, 'faces': nkf}
# FABRIC_NECK_HEM=1 (16 Dec): the neckline frill is the scan's gathered ruffle, crumpled shards with the shell's grey
# inside turned out (and wear_hem's 8 mm fold folded through it). It is cut back FABRIC_NECK_CUT_CM from the edge, the new
# edge smoothed along itself, and the cloth carried back up FABRIC_NECK_BAND_CM as a clean band in the surface's own
# direction (2 rows), kept FABRIC_SKIN_GAP_MM off the body: a plain sewn neckline the relax below finishes like the rest.
if E('FABRIC_NECK_HEM'):
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wear_hem as WH
  from mathutils.bvhtree import BVHTree
  NC = float(E('FABRIC_NECK_CUT_CM', '2.5')) / 100; NB = float(E('FABRIC_NECK_BAND_CM', '4')) / 100
  gapN = float(E('FABRIC_NECK_GAP_MM', '3')) / 1000
  bm.faces.ensure_lookup_table(); bm.faces.index_update(); cl3 = bm.faces.layers.int.new('tw_isbot3')
  for f in bm.faces: f[cl3] = int(isbot[f.index])
  def neck_loop():
    # the neckline as an open-edge COMPONENT (edges joined through shared verts): bow-tie verts where the frill
    # touches itself split the walk into 0.3-0.8 m pieces (Ama full13), so the walk alone picked a scrap
    bnde = [e for e in bm.edges if e.is_boundary]; adj = {}
    for e in bnde:
      for v in e.verts: adj.setdefault(v, []).append(e)
    seen = set(); best = None
    for e0 in bnde:
      if e0 in seen: continue
      st = [e0]; cp = [e0]; seen.add(e0)
      while st:
        e = st.pop()
        for v in e.verts:
          for e2 in adj[v]:
            if e2 not in seen: seen.add(e2); st.append(e2); cp.append(e2)
      vs = {v for e in cp for v in e.verts}; ln = sum(e.calc_length() for e in cp)
      fb = np.mean([f[cl3] for v in vs for f in v.link_faces] or [0])
      W_ = np.array([tuple(mw @ v.co) for v in vs])
      if E('FABRIC_DEBUG') and ln >= 0.3: print('NECKCAND', round(ln, 2), np.round(W_.mean(0), 3), 'bot', round(float(fb), 2))
      if ln < 0.3 or fb > 0.3 or abs(W_[:, 0].mean()) > 0.06: continue
      if best is None or W_[:, 2].mean() > best[0]: best = (W_[:, 2].mean(), vs, ln)
    if best is None: return None
    lps = [lp for lp in WH._loops(bm) if set(lp) <= best[1]]
    if not lps: return None
    lp = max(lps, key=lambda l: sum((l[i].co - l[(i + 1) % len(l)].co).length for i in range(len(l))))
    return (best[0], lp, best[2], best[1])
  nk = neck_loop(); rn = {}
  if nk:
    rn['loop_m_before'] = round(nk[2], 3)
    nv_ = list(nk[3]); kn = KDTree(len(nv_))
    for j, v in enumerate(nv_): kn.insert(v.co, j)
    kn.balance()
    cut = [f for f in bm.faces if not f[cl3] and any(kn.find(v.co)[2] < NC for v in f.verts)]
    bmesh.ops.delete(bm, geom=cut, context='FACES'); rn['cut_faces'] = len(cut)
    for _ in range(4):   # fringe: faces hanging on by <= 1 edge
      fr = [f for f in bm.faces if not f[cl3] and sum(e.is_boundary for e in f.edges) >= 2]
      if not fr: break
      bmesh.ops.delete(bm, geom=fr, context='FACES')
    for v in list(bm.verts):   # bow-ties: drop the smaller fan's face at the vertex
      if v.is_valid and v.link_faces and sum(e.is_boundary for e in v.link_edges) > 2:
        bmesh.ops.delete(bm, geom=[min(v.link_faces, key=lambda f: f.calc_area())], context='FACES')
    bm.faces.ensure_lookup_table(); seenf = set(); scr = []
    for f0 in bm.faces:
      if f0 in seenf: continue
      st = [f0]; comp = [f0]; seenf.add(f0)
      while st:
        f = st.pop()
        for e in f.edges:
          for g in e.link_faces:
            if g not in seenf: seenf.add(g); st.append(g); comp.append(g)
      if len(comp) < 60 and not any(f[cl3] for f in comp): scr += comp
    if scr: bmesh.ops.delete(bm, geom=scr, context='FACES')
    lone = [v for v in bm.verts if not v.link_faces]
    if lone: bmesh.ops.delete(bm, geom=lone, context='VERTS')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    nk = neck_loop()
  # slits: the cut loop runs down and back up the frill's corner splits (1.1 m -> 1.8 m); a band built along a slit
  # folds into a crease. Loop verts facing each other across a slit (< FABRIC_NECK_ZIP_CM apart, > 6 cm apart along
  # the loop) are zipped together, then the loop is found again
  ZP = float(E('FABRIC_NECK_ZIP_CM', '1.5')) / 100; nzip = 0
  for _z in range(6 if (nk and ZP > 0) else 0):
    lp = nk[1]; n_ = len(lp); arc = np.concatenate([[0], np.cumsum([(lp[i].co - lp[(i + 1) % n_].co).length for i in range(n_)])]); L_ = arc[-1]
    kz = KDTree(n_)
    for j, v in enumerate(lp): kz.insert(v.co, j)
    kz.balance(); used = set(); pairs = []
    for i, v in enumerate(lp):
      if i in used: continue
      for co, j, d in kz.find_range(v.co, ZP):
        if j == i or j in used: continue
        da = abs(arc[i] - arc[j]); da = min(da, L_ - da)
        if da > 0.06 and d < ZP: pairs.append((i, j)); used |= {i, j}; break
    if not pairs: break
    for i, j in pairs:
      a_, b_ = lp[i], lp[j]
      if a_.is_valid and b_.is_valid and a_ is not b_:
        bmesh.ops.pointmerge(bm, verts=[a_, b_], merge_co=(a_.co + b_.co) / 2); nzip += 1
    for v in list(bm.verts):
      if v.is_valid and v.link_faces and sum(e.is_boundary for e in v.link_edges) > 2:
        bmesh.ops.delete(bm, geom=[min(v.link_faces, key=lambda f: f.calc_area())], context='FACES')
    lone = [v for v in bm.verts if not v.link_faces]
    if lone: bmesh.ops.delete(bm, geom=lone, context='VERTS')
    bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
    nk = neck_loop()
    if not nk: break
  rn['zipped'] = nzip
  if nk:
    lp = nk[1]; rn['loop_m_cut'] = round(nk[2], 3)
    # smooth the new edge along itself (tangential Taubin, ~FABRIC_NECK_SMOOTH_CM) and the ring behind it half way
    P = np.array([v.co[:] for v in lp]); Nn = np.array([v.normal[:] for v in lp])
    seg = np.linalg.norm(np.roll(P, -1, 0) - P, axis=1).mean(); sm = float(E('FABRIC_NECK_SMOOTH_CM', '8')) / 100
    Q = P.copy()
    for _ in range(int(min(200, max(10, (sm / max(1e-5, seg)) ** 2 * 2)))):
      for lam in (0.5, -0.53): Q = Q + lam * (0.5 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) - Q)
    D = Q - P; D -= Nn * (D * Nn).sum(1, keepdims=True)
    for v, d in zip(lp, D): v.co += Vector(d)
    onb = set(lp)
    for _ in range(3):
      ring = {w for v in onb for e in v.link_edges for w in [e.other_vert(v)] if w not in onb}
      for w in ring:
        c_ = sum((e.other_vert(w).co for e in w.link_edges), Vector()) / len(w.link_edges); d = (c_ - w.co) * 0.5
        d -= w.normal * d.dot(w.normal); w.co += d
    bm.normal_update()
    # band: two rows carried on in the surface's direction away from the garment, off the body
    dg = bpy.context.evaluated_depsgraph_get(); bo = max((o for o in obs if o.name.startswith('body')), key=lambda o: len(o.data.vertices))
    bme = bo.evaluated_get(dg).to_mesh(); b_ = bmesh.new(); b_.from_mesh(bme); b_.transform(bo.matrix_world); btN = BVHTree.FromBMesh(b_); b_.free()
    inv = mw.inverted(); dl = bm.verts.layers.deform.active; uvb = bm.loops.layers.uv.active
    n_ = len(lp); dout = []
    for v in lp:
      nb_ = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
      d = sum((v.co - w.co for w in nb_), Vector()) if nb_ else Vector()
      d -= v.normal * d.dot(v.normal); dout.append(d.normalized() if d.length > 1e-9 else Vector((0, 0, 1)))
    Do = np.array([tuple(d) for d in dout])
    for _ in range(6): Do = 0.5 * Do + 0.25 * (np.roll(Do, 1, 0) + np.roll(Do, -1, 0))   # no crossing rows
    Do /= np.linalg.norm(Do, axis=1, keepdims=True) + 1e-9
    rows = [lp]
    for k in (1, 2):
      row = []
      for i, v in enumerate(lp):
        q = v.co + Vector(tuple(Do[i])) * NB * k / 2; wq = mw @ q; hit = btN.find_nearest(wq)
        if hit[0] is not None and hit[3] < 0.05 and (wq - hit[0]).dot(hit[1]) < gapN: q = inv @ (hit[0] + hit[1] * gapN)
        x = bm.verts.new(q)
        if dl is not None:
          for gi, w in v[dl].items(): x[dl][gi] = w
        row.append(x)
      rows.append(row)
    vuv = {}
    for v in lp:
      lo = v.link_loops[0] if v.link_loops else None; vuv[v] = lo[uvb].uv.copy() if (lo and uvb) else None
    for k in (1, 2):
      for i in range(n_): vuv[rows[k][i]] = vuv[lp[i]]
    nfn = 0; newf = []
    for k in range(2):
      A, B = rows[k], rows[k + 1]
      for i in range(n_):
        j = (i + 1) % n_
        if k == 0 and (bm.edges.get((A[i], A[j])) is None or not bm.edges.get((A[i], A[j])).is_boundary): continue
        try: f = bm.faces.new((A[i], A[j], B[j], B[i]))
        except ValueError: continue
        newf.append(f); nfn += 1
        for lo in f.loops:
          u = vuv.get(lo.vert)
          if u is not None: lo[uvb].uv = u
        f[cl3] = 0; f.smooth = True
    # winding as the cloth it continues
    bm.normal_update()
    # winding by the shell's own convention (scan shells mostly face IN or OUT; neighbours are mixed, so vote):
    # share of top faces near the neck whose normal points away from the body
    def away(f):
      c = mw @ f.calc_center_median(); hit = btN.find_nearest(c)
      return None if hit[0] is None else (mw.to_3x3() @ f.normal).dot(c - hit[0])
    nfs_ = set(newf); vote = [away(f) for f in bm.faces if not f[cl3] and f not in nfs_ and kn.find(f.calc_center_median())[2] < 0.12]
    vote = [x for x in vote if x is not None]; out_ = np.mean([x > 0 for x in vote]) >= 0.5 if vote else True
    if E('FABRIC_NECK_FLIP'): out_ = not out_
    for f in newf:
      a_ = away(f)
      if a_ is not None and (a_ > 0) != out_: f.normal_flip()
    rn['shell_faces_out'] = bool(out_)
    # pleats the frill left just below the new band (box-fold lumps) softened: cloth within FABRIC_NECK_SOFT_CM of the
    # band, plain Laplacian, kept FABRIC_NECK_GAP_MM off the body; the open edge only moves along itself
    # the cloth just below the band is coarse (long triangles from the frill): its folds shade as dark V's whatever
    # their depth. Edges within FABRIC_NECK_SUB_CM of the band are split once (smooth midpoints) so the relief can bend
    SUB = float(E('FABRIC_NECK_SUB_CM', '8')) / 100; edge_co = [v.co.copy() for v in rows[-1]]   # subdivide re-makes verts
    if SUB > 0:
      te_ = rows[-1]; ks = KDTree(len(te_))
      for j, v in enumerate(te_): ks.insert(v.co, j)
      ks.balance()
      for _s in range(int(E('FABRIC_NECK_SUB_N', '1'))):
        se = [e for e in bm.edges if all(not f[cl3] for f in e.link_faces) and e.link_faces and ks.find((e.verts[0].co + e.verts[1].co) / 2)[2] < SUB]
        if not se: break
        bmesh.ops.subdivide_edges(bm, edges=se, cuts=1, smooth=float(E('FABRIC_NECK_SUB_SMOOTH', '0.5')), use_grid_fill=True)
        tri_ = [f for f in bm.faces if len(f.verts) > 4]
        if tri_: bmesh.ops.triangulate(bm, faces=tri_)
      bm.verts.ensure_lookup_table(); bm.edges.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.normal_update()
      rn['sub_edges'] = len(se) if se else 0
    SR = float(E('FABRIC_NECK_SOFT_CM', '6')) / 100
    if SR > 0:
      ke = KDTree(len(edge_co))
      for j, c_ in enumerate(edge_co): ke.insert(c_, j)
      ke.balance()
      soft = [v for v in bm.verts if v.link_faces and not any(f[cl3] for f in v.link_faces) and ke.find(v.co)[2] < SR]
      wsoft = {v: 1 - (ke.find(v.co)[2] / SR) ** 2 for v in soft}
      for _ in range(int(E('FABRIC_NECK_SOFT_IT', '30'))):
        nw = {}
        for v in soft:
          if v.is_boundary:
            bn = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(bn) == 2: nw[v] = v.co.lerp((bn[0].co + bn[1].co) / 2, 0.3 * wsoft[v])
          else:
            nw[v] = v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), 0.5 * wsoft[v])
        for v, q in nw.items(): v.co = q
      for v in soft:
        wq = mw @ v.co; hit = btN.find_nearest(wq)
        if hit[0] is not None and hit[3] < 0.05 and (wq - hit[0]).dot(hit[1]) < gapN: v.co = inv @ (hit[0] + hit[1] * gapN)
      rn['soft_verts'] = len(soft)
    # gathers: real knit gathers under an elastic band are 2-4 mm deep with round crests, not paper zigzags. Within
    # FABRIC_GATHER_CM of the band: base = the cloth smoothed hard; relief = offset from it along the normal, clamped
    # softly to FABRIC_GATHER_MM, then smoothed (round crests); folds outside +-1 ring of shallow relief vanish
    GR = float(E('FABRIC_GATHER_CM', '9')) / 100; GD = float(E('FABRIC_GATHER_MM', '3')) / 1000; cw = None
    if GR > 0:
      gs = [v for v in bm.verts if v.link_faces and not any(f[cl3] for f in v.link_faces) and ke.find(v.co)[2] < GR]
      gw = {v: min(1.0, 1.6 * (1 - ke.find(v.co)[2] / GR)) for v in gs}; gset = set(gs)
      base = {v: v.co.copy() for v in gs}
      def nbco(v, D): return [D[w] if w in D else w.co for w in (e.other_vert(v) for e in v.link_edges)]
      for _ in range(int(E('FABRIC_GATHER_BASE_IT', '60'))):
        nb2 = {}
        for v in gs:
          if v.is_boundary:
            bn = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
            if len(bn) == 2: nb2[v] = base[v].lerp(((base.get(bn[0], bn[0].co)) + (base.get(bn[1], bn[1].co))) / 2, 0.3)
            else: nb2[v] = base[v]
          else: nb2[v] = base[v].lerp(sum(nbco(v, base), Vector()) / len(v.link_edges), 0.5)
        base = nb2
      bm.normal_update()
      h = {v: (v.co - base[v]).dot(v.normal) for v in gs}
      h = {v: GD * math.tanh(x / GD) for v, x in h.items()}
      # FABRIC_CORNER_CM (17 Dec, opt-in: 6 tried; 0 = off): the square neckline's two lower corners fan out into sharp pleat lines
      # (shiny crinkles at the shoulder corners). Corners = the two sharpest turns of the band edge loop (turn over a
      # +-4 cm window, >= 12 cm apart); round them: no gather relief there and the cloth lies on its smooth base.
      CR = float(E('FABRIC_CORNER_CM', '0')) / 100; cw = {}
      if CR > 0 and len(edge_co) > 12:
        EC = np.array([c_[:] for c_ in edge_co]); n_ = len(EC); seg = np.linalg.norm(np.roll(EC, -1, 0) - EC, axis=1)
        k_ = max(2, int(round(0.04 / max(np.median(seg), 1e-4))))
        a_ = EC - np.roll(EC, k_, 0); b_ = np.roll(EC, -k_, 0) - EC
        cs_ = (a_ * b_).sum(1) / np.maximum(np.linalg.norm(a_, axis=1) * np.linalg.norm(b_, axis=1), 1e-9)
        # front half of the loop only (the figure faces -Y), one corner each side of the loop's centre line
        fr_ = EC[:, 1] < np.median(EC[:, 1]); xc_ = np.median(EC[:, 0]); cor = []
        for sd_ in (EC[:, 0] < xc_, EC[:, 0] >= xc_):
          m_ = np.where(fr_ & sd_)[0]
          if len(m_): cor.append(int(m_[np.argmin(cs_[m_])]))
        rn['corners'] = [[round(float(x), 3) for x in EC[i_]] for i_ in cor]
        for v in gs:
          dmin = min(np.linalg.norm(np.array(v.co[:]) - EC[i_]) for i_ in cor)
          if dmin < CR: cw[v] = (dmin / CR) ** 2
        h = {v: x * cw.get(v, 1.0) for v, x in h.items()}
      for _ in range(int(E('FABRIC_GATHER_ROUND_IT', '6'))):
        h = {v: 0.5 * h[v] + 0.5 * np.mean([h.get(w, 0.0) for w in (e.other_vert(v) for e in v.link_edges)]) for v in gs}
      for v in gs:
        q = base[v] + v.normal * h[v]; v.co = v.co.lerp(q, max(gw[v], 1 - cw.get(v, 1.0)))
        wq = mw @ v.co; hit = btN.find_nearest(wq)
        if hit[0] is not None and hit[3] < 0.05 and (wq - hit[0]).dot(hit[1]) < gapN: v.co = inv @ (hit[0] + hit[1] * gapN)
      # one winding over the neck region (mixed winding left sharp dark creases at the shoulder corners)
      gf = list({f for v in gs for f in v.link_faces if not f[cl3]})
      if gf and not E('FABRIC_NO_REWIND'):
        bmesh.ops.recalc_face_normals(bm, faces=gf); bm.normal_update()
        vv = [away(f) for f in gf[::7]]; vv = [x for x in vv if x is not None]
        if vv and (np.mean([x > 0 for x in vv]) >= 0.5) != out_: bmesh.ops.reverse_faces(bm, faces=gf)
        bm.normal_update()
      rn['gather_verts'] = len(gs); rn['gather_mm_p90'] = round(float(np.percentile(np.abs(list(h.values())), 90)) * 1000, 2)
    # corner relax: the pleat fans at the corners live in the band and the soft ring too, not only in the gathers;
    # Taubin-smooth every top vertex (band included, open edge along its own line) within FABRIC_CORNER_CM of each
    # corner, FABRIC_CORNER_IT passes, then keep it off the skin
    if GR > 0 and cw is not None and rn.get('corners') and int(E('FABRIC_CORNER_IT', '40')):
      CC = np.array(rn['corners']); CR2 = float(E('FABRIC_CORNER_CM', '6')) / 100 * 1.4
      cv = [v for v in bm.verts if v.link_faces and not any(f[cl3] for f in v.link_faces)]
      cwt = {}
      for v in cv:
        dd = float(np.min(np.linalg.norm(CC - np.array(v.co[:]), axis=1)))
        if dd < CR2: cwt[v] = 1 - (dd / CR2) ** 2
      for _ in range(int(E('FABRIC_CORNER_IT', '40'))):
        for lam in (0.55, -0.58):
          nw = {}
          for v, wv in cwt.items():
            if v.is_boundary:
              bn = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
              if len(bn) != 2: continue
              tgt = (bn[0].co + bn[1].co) / 2
            else: tgt = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
            nw[v] = v.co + (tgt - v.co) * (lam * wv)
          for v, q in nw.items(): v.co = q
      for v in cwt:
        wq = mw @ v.co; hit = btN.find_nearest(wq)
        if hit[0] is not None and hit[3] < 0.05 and (wq - hit[0]).dot(hit[1]) < gapN: v.co = inv @ (hit[0] + hit[1] * gapN)
      bm.normal_update(); rn['corner_relax_verts'] = len(cwt)
    rn['band_faces'] = nfn
  bm.faces.index_update(); bm.verts.index_update(); bm.edges.index_update()
  bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); bm.edges.ensure_lookup_table()
  isbot = np.array([bool(f[cl3]) for f in bm.faces]); bm.faces.layers.int.remove(cl3); rep['neck_hem'] = rn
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
if E('FABRIC_DENIM'):
  # FABRIC_DENIM (A): faces classed top that lie below the top's own lower hem are shorts that carried the top's colour
  # (the top hung over the waistband in the scan): the yellow patch on the back waistband
  vc0 = {v.index: np.mean([isbot[f.index] for f in v.link_faces]) for v in bm.verts if v.link_faces}
  be1 = [e for e in bm.edges if e.is_boundary]; adj1 = {}
  for e in be1:
    for v in e.verts: adj1.setdefault(v.index, []).append(e)
  seen1 = set(); tl = []
  for e0 in be1:
    if e0.index in seen1: continue
    st = [e0]; comp = []; seen1.add(e0.index)
    while st:
      e = st.pop(); comp.append(e)
      for v in e.verts:
        for e2 in adj1[v.index]:
          if e2.index not in seen1: seen1.add(e2.index); st.append(e2)
    vs = {v for e in comp for v in e.verts}
    if np.mean([vc0.get(v.index, 0) for v in vs]) < 0.5: tl.append((sum(e.calc_length() for e in comp), vs))
  zall = np.array([(mw @ v.co).z for v in bm.verts]); zmidb = np.median([(mw @ f.calc_center_median()).z for f in bm.faces if isbot[f.index]]) if isbot.any() else zall.min()
  # top faces lying within FABRIC_RECLASS_MM of the denim surface are the top's underlap tucked into the shorts (they
  # poke through it once posed): they are what the reclass/cut acts on. (A hem-loop rule picked the centre-back slit.)
  from mathutils.bvhtree import BVHTree
  bfs = [f for f in bm.faces if isbot[f.index]]
  if bfs:
    vs_ = {v for f in bfs for v in f.verts}; vi = {v: k for k, v in enumerate(vs_)}
    bt_ = BVHTree.FromPolygons([tuple(mw @ v.co) for v in vs_], [[vi[v] for v in f.verts] for f in bfs])
    nre = 0; recl = []; lim = float(E('FABRIC_RECLASS_MM', '6')) / 1000
    zden = np.percentile([(mw @ f.calc_center_median()).z for f in bfs], 97)
    for f in bm.faces:
      if isbot[f.index]: continue
      c = mw @ f.calc_center_median()
      if c.z > zden: continue
      hit = bt_.find_nearest(c)
      if hit[0] is not None and hit[3] < lim: isbot[f.index] = True; nre += 1; recl.append(f)
    rep['reclassed_to_shorts'] = nre
    # those faces are mostly the top's underlap (CLOTH_LAYER) tucked into the shorts: posed, it pokes out through the
    # denim as a layered smear. The shorts run up under the top anyway, so the underlap is cut (FABRIC_KEEP_UNDERLAP=1 keeps)
    if recl and not E('FABRIC_KEEP_UNDERLAP'):
      keep = np.ones(len(bm.faces), bool)
      for f in recl: keep[f.index] = False
      bmesh.ops.delete(bm, geom=recl, context='FACES'); isbot = isbot[keep]
      loose = [v for v in bm.verts if not v.link_faces]
      if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
      bm.faces.ensure_lookup_table(); bm.faces.index_update(); bm.verts.ensure_lookup_table(); bm.verts.index_update(); bm.edges.ensure_lookup_table(); bm.edges.index_update()
      rep['underlap_cut'] = len(recl)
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
# points through the top (owner: "nipple throwing out"): the scan relief / filled scan holes leave small cones on the
# bust, often below the chest band above. Any front top vertex standing > FABRIC_POINT_MM over its 2-ring (and
# >= 3 cm from a hem) seeds a patch: verts within FABRIC_POINT_RIN_CM go onto a quadratic fit of the shell's annulus
# out to FABRIC_POINT_ROUT_CM (the bust's large shape), then stay >= FABRIC_SKIN_GAP_MM off the body.
if float(E('FABRIC_POINT_MM', '2.0')) > 0:
  from mathutils.bvhtree import BVHTree
  thr = float(E('FABRIC_POINT_MM', '2.0')) / 1000; RIN = float(E('FABRIC_POINT_RIN_CM', '2.5')) / 100
  ROUT = float(E('FABRIC_POINT_ROUT_CM', '5.5')) / 100; gap = float(E('FABRIC_SKIN_GAP_MM', '2.5')) / 1000
  bm.normal_update()
  bnd = [v for v in bm.verts if v.is_boundary]; kb = KDTree(max(1, len(bnd)))
  for j, v in enumerate(bnd): kb.insert(v.co, j)
  kb.balance()
  allt = [v for v in bm.verts if vcls[v.index] < 0.5]; kt = KDTree(len(allt))
  for j, v in enumerate(allt): kt.insert(v.co, j)
  kt.balance()
  def spike(v):
    ring = set()
    for e in v.link_edges:
      n = e.other_vert(v); ring.add(n)
      for e2 in n.link_edges: ring.add(e2.other_vert(n))
    ring.discard(v)
    if len(ring) < 5: return 0.0
    c = sum((r.co for r in ring), Vector()) / len(ring); return (v.co - c).dot(v.normal)
  def front(v):
    w = mw @ v.co; h = (w.z - bz0) / H; return 0.5 < h < 0.82 and w.y < cy
  dg = bpy.context.evaluated_depsgraph_get(); bo = body.evaluated_get(dg); bme = bo.to_mesh()
  bbm = bmesh.new(); bbm.from_mesh(bme); bbm.transform(body.matrix_world); bt = BVHTree.FromBMesh(bbm); inv = mw.inverted()
  seeds = []
  for v in topv:
    if not front(v): continue
    if bnd and kb.find(v.co)[2] < 0.03: continue
    d = spike(v)
    if d > thr: seeds.append((d, v))
  seeds.sort(key=lambda t: -t[0]); done = set(); npatch = 0; nmoved = 0; worst = []
  for d0, sv in seeds:
    if sv in done: continue
    ctr = sv.co.copy(); ring = kt.find_range(ctr, ROUT)
    inner = [allt[j] for co, j, d in ring if d < RIN and not allt[j].is_boundary]
    ann = [allt[j].co.copy() for co, j, d in ring if d >= RIN]
    if len(ann) < 12 or not inner: continue
    A = np.array([tuple(c) for c in ann]); m0 = A.mean(0)
    nn = sum((allt[j].normal for co, j, d in ring if d >= RIN), Vector()).normalized(); n = np.array(tuple(nn))
    a = np.cross(n, [0, 0, 1.0]); a = a / (np.linalg.norm(a) + 1e-9); b = np.cross(n, a)
    def lf(X): Q = X - m0; return Q @ a, Q @ b, Q @ n
    u, w_, hh = lf(A); M = np.stack([np.ones_like(u), u, w_, u * u, u * w_, w_ * w_], 1)
    cf = np.linalg.lstsq(M, hh, rcond=None)[0]
    for v in inner:
      dd = (v.co - ctr).length; t = min(1.0, dd / RIN); wgt = 1 - t * t * (3 - 2 * t)   # smoothstep: 1 at centre
      uu, ww, h0 = lf(np.array(tuple(v.co))); hf = cf @ np.array([1, uu, ww, uu * uu, uu * ww, ww * ww])
      nh = h0 + (hf - h0) * wgt; v.co = Vector(tuple(m0 + a * uu + b * ww + n * nh)); done.add(v); nmoved += 1
      wco = mw @ v.co; hit = bt.find_nearest(wco)
      if hit[0] is not None and hit[3] < 0.02 and (wco - hit[0]).dot(hit[1]) < gap: v.co = inv @ (hit[0] + hit[1] * gap)
    npatch += 1; worst.append(round(d0 * 1000, 1))
  bbm.free(); rep['points_flattened'] = {'patches': npatch, 'verts': nmoved, 'seed_mm': worst[:8]}
  bm.normal_update()
  rep['points_left_mm'] = round(max([spike(v) for v in topv if front(v) and not (bnd and kb.find(v.co)[2] < 0.03)] + [0]) * 1000, 2)
mv = np.array([(v.co - orig[v]).dot(nrm[v]) for v in topv]) * 1000
if E('FABRIC_DENIM'):
  # FABRIC_DENIM (B): sharp creases on the shorts (dark slashes below the front waistband) relaxed; denim is stiff, its
  # folds are broad: caps keep the big folds. (C): leg-opening bands smoothed harder (crumpled shards at the hems)
  botv = [v for v in bm.verts if vcls[v.index] >= 0.5 and not any(e.is_boundary for e in v.link_edges)]
  o2 = {v: v.co.copy() for v in botv}; n2 = {v: v.normal.copy() for v in botv}; cp_ = float(E('FABRIC_DEN_CAP_MM', '3')) / 1000
  for _ in range(int(E('FABRIC_DEN_RELAX', '25'))):
    new = {}
    for v in botv:
      ns = [e.other_vert(v) for e in v.link_edges]
      p_ = v.co.lerp(sum((n.co for n in ns), Vector()) / len(ns), 0.4); d = (p_ - o2[v]).dot(n2[v]); t = (p_ - o2[v]) - n2[v] * d
      new[v] = o2[v] + n2[v] * min(cp_, max(-cp_, d)) + t * 0.3
    for v, c in new.items(): v.co = c
  zmb_ = np.median([(mw @ u.co).z for u in botv]) if botv else 0
  legb = [v for v in bm.verts if vcls[v.index] >= 0.5 and (mw @ v.co).z < zmb_]
  legb = set(legb); lb = {v for v in legb if any(e.is_boundary for e in v.link_edges)}; band_ = set(lb)
  for _ in range(5): band_ |= {e.other_vert(v) for v in list(band_) for e in v.link_edges if e.other_vert(v) in legb}
  for _ in range(int(E('FABRIC_LEGHEM_IT', '25'))):
    new = {}
    for v in band_:
      if v in lb:
        bn = [e.other_vert(v) for e in v.link_edges if e.is_boundary]
        if len(bn) == 2: new[v] = 0.5 * v.co + 0.25 * (bn[0].co + bn[1].co)
      else: new[v] = v.co.lerp(sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges), 0.5)
    for v, c in new.items(): v.co = c
  rep['denim_relax'] = {'verts': len(botv), 'leg_band': len(band_)}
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
if E('FABRIC_DENIM'):
  # FABRIC_DENIM (D): garment frame for the jeans construction (mm): X across (+ = the figure's left), Y front(-)/back(+),
  # Z down from the top of the waistband; the shader draws waistband, belt loops, back yoke, back pockets, fly, front
  # pocket openings, seams with tan topstitching and wash fading from these
  bi = np.array([i for i in range(len(Pw)) if vb[i]])
  if len(bi):
    PB = np.array([tuple(Pw[i]) for i in bi]); cxw, cyw = PB[:, 0].mean(), PB[:, 1].mean(); ztop = np.percentile(PB[:, 2], 99.5)
    # which way she faces: the eyes (rest W can face +Y; the posed preview faces -Y). PY < 0 = front after this.
    eyem = {i for i, m_ in enumerate(body.data.materials) if m_ and m_.name.startswith('eye')}
    ey = [(body.matrix_world @ body.data.vertices[v].co).y for p_ in body.data.polygons if p_.material_index in eyem for v in p_.vertices]
    fs = 1.0
    if ey:
      by_ = np.mean([(body.matrix_world @ body.data.vertices[k].co).y for k in range(0, len(body.data.vertices), 50)])
      fs = -1.0 if np.mean(ey) > by_ else 1.0
    rep['front_sign'] = fs
    pa = me.attributes.new('tw_pos', 'FLOAT_VECTOR', 'POINT'); buf = np.zeros(len(Pw) * 3)
    # Z follows the shorts' own top edge (sector max, 48 sectors, smoothed), not one level: the waist is not level
    ang = np.arctan2(PB[:, 1] - cyw, PB[:, 0] - cxw); NS = 48; sec = ((ang + np.pi) / (2 * np.pi) * NS).astype(int) % NS
    zt = np.array([np.percentile(PB[sec == k, 2], 98) if (sec == k).sum() > 5 else np.nan for k in range(NS)])
    if np.isnan(zt).all(): zt[:] = ztop
    zt = np.where(np.isnan(zt), np.nanmedian(zt), zt)
    for _ in range(3): zt = 0.5 * zt + 0.25 * (np.roll(zt, 1) + np.roll(zt, -1))
    for i, w in enumerate(Pw):
      a_ = math.atan2(w.y - cyw, w.x - cxw); f_ = (a_ + math.pi) / (2 * math.pi) * NS - 0.5; k0 = int(math.floor(f_)) % NS; t_ = f_ - math.floor(f_)
      zl = zt[k0] * (1 - t_) + zt[(k0 + 1) % NS] * t_
      buf[3 * i:3 * i + 3] = ((w.x - cxw) * 1000 * fs, (w.y - cyw) * 1000 * fs, (zl - w.z) * 1000)
    pa.data.foreach_set('vector', buf)
fa_ = me.attributes.new('tw_cls', 'FLOAT', 'FACE'); fcls_ = np.array([1.0 if np.mean([vb[v] for v in p.vertices]) >= 0.5 else 0.0 for p in me.polygons]); fa_.data.foreach_set('value', fcls_)
ca = me.color_attributes.new('tw_fab', 'FLOAT_COLOR', 'POINT')
for i in range(len(Pw)): ca.data[i].color = (float(vb[i]), float(hem[i]) / 100, 0, 1)
# ---- 5. garment-only UV, MakeHuman islands packed upright ------------------------------------------------------------
src = me.uv_layers.active; uvn = me.uv_layers.new(name='fabric_uv')
for i, l in enumerate(src.data): uvn.data[i].uv = l.uv
me.uv_layers.active = uvn
bpy.ops.object.select_all(action='DESELECT'); W.select_set(True); bpy.context.view_layer.objects.active = W
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.object.mode_set(mode='OBJECT')
# faces whose UVs lie on top of other faces' UVs (the scan_wear layer/hem folds copy the body's UVs: two surfaces, one
# texture spot = back-pocket stitches printed on the front) get their own unwrap before packing
def uv_overlap_faces(me_, R_=1024):
  cnt = np.zeros((R_, R_), np.int32); own = []
  uvd = me_.uv_layers['fabric_uv'].data
  for p in me_.polygons:
    uv = np.array([tuple(uvd[li].uv) for li in p.loop_indices]) * R_
    x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
    xs, ys = np.meshgrid(np.arange(max(0, x0), min(R_, x1 + 1)) + 0.5, np.arange(max(0, y0), min(R_, y1 + 1)) + 0.5)
    inside = np.zeros(xs.shape, bool)
    for k in range(1, len(uv) - 1):
      a, b, c = uv[0], uv[k], uv[k + 1]
      d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
      if abs(d) < 1e-12: continue
      l1 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / d; l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
      inside |= (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1)
    iy, ix = np.nonzero(inside); iy = iy + max(0, y0); ix = ix + max(0, x0); own.append((iy, ix)); cnt[iy, ix] += 1
  bad = [i for i, (iy, ix) in enumerate(own) if len(iy) and (cnt[iy, ix] > 1).mean() > 0.5]
  return bad
if not E('FABRIC_KEEP_OVERLAP'):
  bad_uv = uv_overlap_faces(me); rep['uv_overlap_faces'] = len(bad_uv)
  if bad_uv:
    for p in me.polygons: p.select = False
    for i in bad_uv: me.polygons[i].select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.002, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=False, margin=0.004); bpy.ops.object.mode_set(mode='OBJECT')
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
atc = node('ShaderNodeAttribute', attribute_name='tw_cls'); ISB = m('GREATER_THAN', atc.outputs['Fac'], 0.5); HEM = m('MULTIPLY', sa.outputs[1], 100.0)   # mm to the hem
def noise(scale_xy, sc, detail=2.0, rough=0.5):
  mm = node('ShaderNodeMapping'); mm.inputs['Scale'].default_value = (*scale_xy, 1); L.new(mp.outputs[0], mm.inputs[0])
  nn = node('ShaderNodeTexNoise', in_Scale=sc, in_Detail=detail, in_Roughness=rough); L.new(mm.outputs[0], nn.inputs['Vector']); return nn.outputs[0]
TAU = 2 * math.pi
# denim: 2/1 right-hand twill, wale pitch ~0.75 mm along (x + y); warp threads vertical ~0.25 mm, weft white
tw_ = m('SINE', m('MULTIPLY', m('ADD', X, Y), TAU / float(E('FABRIC_TWILL_MM', '1.0' if E('FABRIC_DENIM') else '0.75'))))
twill = m('POWER', m('MULTIPLY', m('ADD', tw_, 1.0), 0.5), 1.6)   # 0..1, narrow white weft lines
slub = noise((1.0, 0.04), 0.9, 3.0, 0.6)          # warp slubs: long vertical streaks
wash = noise((1, 1), 0.012, 3.0, 0.55)            # wash mottling ~ 8 cm
bot_dark = tuple(float(x) for x in np.clip(BOT * np.array([0.62, 0.74, 0.92]), 0, 1))
bot_lite = tuple(float(x) for x in np.clip(BOT * 1.25 + 0.08, 0, 1))
den = mix(m('MULTIPLY', twill, float(E('FABRIC_TWILL', '0.75' if E('FABRIC_DENIM') else '0.55'))), bot_dark, bot_lite)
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
if E('FABRIC_DENIM'):
  def ramp(v, a, b): return m('MINIMUM', m('MAXIMUM', m('DIVIDE', m('SUBTRACT', v, a), b - a), 0.0), 1.0)   # smooth 0..1
  ap = node('ShaderNodeAttribute', attribute_name='tw_pos'); sp = node('ShaderNodeSeparateXYZ'); L.new(ap.outputs['Vector'], sp.inputs[0])
  PX, PY, PZ = sp.outputs[0], sp.outputs[1], sp.outputs[2]; AX = m('ABSOLUTE', PX)
  BACK = m('GREATER_THAN', PY, 0.0); FRONT = m('LESS_THAN', PY, 0.0)
  thread = (0.62, 0.38, 0.12)   # tan topstitch (linear)
  def bnd_(v, c, w): return m('LESS_THAN', m('ABSOLUTE', m('SUBTRACT', v, c)), w)
  def dash(a, b): return m('GREATER_THAN', m('SINE', m('MULTIPLY', m('ADD', a, b), TAU / 3.2)), -0.3)
  def stitch(line_val, offs, dash_a, dash_b):   # double topstitch at offs mm from a seam line value
    acc = None
    for o_ in offs:
      t_ = bnd_(line_val, o_, 0.35); acc = t_ if acc is None else m('MAXIMUM', acc, t_)
    return m('MULTIPLY', acc, dash(dash_a, dash_b))
  def seamshade(line_val, w=1.2): return bnd_(line_val, 0.0, w)
  WB = m('LESS_THAN', PZ, 38.0)                                     # waistband
  gnz_ = node('ShaderNodeNewGeometry'); snz_ = node('ShaderNodeSeparateXYZ'); L.new(gnz_.outputs['Normal'], snz_.inputs[0])
  UP_ = m('SUBTRACT', 1.0, ramp(m('ABSOLUTE', snz_.outputs[2]), 0.45, 0.65))
  # back yoke: deeper at the centre back (85 mm) rising to 45 mm at the sides
  YK = m('SUBTRACT', PZ, m('SUBTRACT', 85.0, m('MULTIPLY', m('MINIMUM', m('DIVIDE', AX, 140.0), 1.0), 40.0)))
  # back pockets: centred X = +-78 mm, top Z = 110, 128 wide, sides 135 deep, point 150
  QX = m('SUBTRACT', AX, 78.0); QZ = m('SUBTRACT', PZ, 110.0)
  QB = m('SUBTRACT', 150.0, m('MULTIPLY', m('ABSOLUTE', QX), 15.0 / 64.0))   # pocket bottom line (pointed)
  inP = m('MULTIPLY', m('MULTIPLY', m('LESS_THAN', m('ABSOLUTE', QX), 64.0), m('GREATER_THAN', QZ, 0.0)), m('LESS_THAN', QZ, QB))
  inP = m('MULTIPLY', inP, BACK)
  pedge = m('MINIMUM', m('MINIMUM', m('SUBTRACT', 64.0, m('ABSOLUTE', QX)), QZ), m('SUBTRACT', QB, QZ))   # mm inside the pocket edge
  # front: J fly (X 0..35, Z 38..170), front pocket opening arcs from (X 95, Z 38) to the side at Z 95
  FLY = m('MAXIMUM', m('MULTIPLY', bnd_(PX, -34.0, 0.4), m('LESS_THAN', PZ, 150.0)), m('MULTIPLY', bnd_(m('ADD', m('MULTIPLY', m('SUBTRACT', PZ, 150.0), m('SUBTRACT', PZ, 150.0)), m('MULTIPLY', m('ADD', PX, 17.0), m('ADD', PX, 17.0))), 289.0, 22.0), m('GREATER_THAN', PZ, 150.0)))
  FLY = m('MULTIPLY', m('MULTIPLY', FLY, FRONT), m('GREATER_THAN', PZ, 38.0))
  # front pocket opening: a scoop from the waistband seam at X 95 down to the side at Z 98 (quarter ellipse centred on
  # the side seam at the waistband)
  EX = m('DIVIDE', m('SUBTRACT', AX, 175.0), 80.0); EZ = m('DIVIDE', m('SUBTRACT', PZ, 38.0), 60.0)
  PKF = m('SUBTRACT', m('ADD', m('MULTIPLY', EX, EX), m('MULTIPLY', EZ, EZ)), 1.0)
  PKF = m('MULTIPLY', m('MULTIPLY', m('MULTIPLY', bnd_(PKF, 0.0, 0.02), FRONT), m('LESS_THAN', AX, 175.0)), m('GREATER_THAN', PZ, 38.0))
  # belt loops: centre back, +-55 mm back, sides of the front at X +-105
  LOOP = m('MULTIPLY', m('LESS_THAN', PZ, 48.0), m('MAXIMUM', m('MULTIPLY', BACK, m('MAXIMUM', bnd_(PX, 0.0, 5.0), bnd_(AX, 120.0, 5.0))), m('MULTIPLY', FRONT, bnd_(AX, 105.0, 5.0))))
  # colour: seams darker (shadow of the felled ridge), lighter ridge beside it, wear on edges
  den = mix(m('MULTIPLY', WB, 0.12), den, bot_dark)
  den = mix(m('MULTIPLY', m('MULTIPLY', m('MULTIPLY', seamshade(YK, 1.0), BACK), UP_), 0.55), den, bot_dark)
  den = mix(m('MULTIPLY', m('MULTIPLY', seamshade(PZ, 1.0), 1.0), 0.0), den, bot_dark)
  den = mix(m('MULTIPLY', m('MULTIPLY', bnd_(PZ, 38.0, 0.9), UP_), 0.55), den, bot_dark)
  den = mix(m('MULTIPLY', m('MULTIPLY', bnd_(PX, 0.0, 1.0), m('GREATER_THAN', PZ, 38.0)), 0.5), den, bot_dark)   # centre seams
  den = mix(m('MULTIPLY', m('MULTIPLY', inP, m('LESS_THAN', pedge, 2.5)), 0.6), den, bot_lite)                      # pocket edge worn
  den = mix(m('MULTIPLY', m('MULTIPLY', inP, bnd_(pedge, 3.2, 0.8)), 0.6), den, bot_dark)                          # its shadow
  den = mix(m('MULTIPLY', m('MULTIPLY', inP, m('LESS_THAN', QZ, 12.0)), 0.35), den, bot_dark)                     # pocket hem band
  den = mix(m('MULTIPLY', LOOP, 0.35), den, bot_lite)
  den = mix(m('MULTIPLY', m('MAXIMUM', FLY, PKF), 0.5), den, bot_dark)
  # wash fading: front thighs, seat, whiskers at the hip crease
  FR_ = ramp(m('SUBTRACT', 0.0, PY), -20.0, 40.0); BK_ = ramp(PY, -20.0, 40.0)
  thigh = m('MULTIPLY', m('MULTIPLY', FR_, ramp(PZ, 120.0, 220.0)), m('SUBTRACT', 1.0, ramp(m('ABSOLUTE', m('SUBTRACT', AX, 85.0)), 25.0, 75.0)))
  seat = m('MULTIPLY', m('MULTIPLY', BK_, ramp(PZ, 90.0, 160.0)), m('SUBTRACT', 1.0, ramp(PZ, 200.0, 260.0)))
  fadeN = noise((1, 1), 0.02, 2.0, 0.5)
  den = mix(m('MULTIPLY', m('MULTIPLY', m('MAXIMUM', thigh, seat), m('ADD', 0.5, fadeN)), 0.45), den, bot_lite)
  # whiskers: a few short soft streaks fanning from the crotch at the hip crease, broken by noise
  wk = m('MULTIPLY', m('MULTIPLY', FR_, m('MULTIPLY', ramp(PZ, 140.0, 165.0), m('SUBTRACT', 1.0, ramp(PZ, 185.0, 215.0)))), m('MULTIPLY', ramp(AX, 20.0, 40.0), m('SUBTRACT', 1.0, ramp(AX, 90.0, 120.0))))
  wks = ramp(m('SINE', m('MULTIPLY', m('ADD', PZ, m('MULTIPLY', AX, 0.45)), TAU / 14.0)), 0.55, 0.95)
  den = mix(m('MULTIPLY', m('MULTIPLY', m('MULTIPLY', wk, wks), noise((1, 1), 0.08, 2.0, 0.5)), 0.6), den, bot_lite)
  # tan topstitching (double rows)
  # lines drawn at a height (waistband, yoke) smear into wide bands where the cloth lies flat (a fold shelf): only where
  # the surface stands up (|normal z| < ~0.55)
  gnz = node('ShaderNodeNewGeometry'); snz = node('ShaderNodeSeparateXYZ'); L.new(gnz.outputs['Normal'], snz.inputs[0])
  UP = m('SUBTRACT', 1.0, ramp(m('ABSOLUTE', snz.outputs[2]), 0.45, 0.65))
  ST = m('MULTIPLY', m('MAXIMUM', stitch(PZ, (2.5, 35.5, 41.0), PX, 0.0), m('MULTIPLY', stitch(YK, (2.5, 8.0), PX, 0.0), BACK)), UP)
  if not E('FABRIC_DBG_NOPOCK'): ST = m('MAXIMUM', ST, m('MULTIPLY', m('MULTIPLY', inP, m('MAXIMUM', bnd_(pedge, 2.0, 0.35), bnd_(pedge, 7.0, 0.35))), dash(PX, PZ)))
  ST = m('MAXIMUM', ST, m('MULTIPLY', m('MULTIPLY', m('MAXIMUM', bnd_(PX, -3.0, 0.35), bnd_(PX, 3.0, 0.35)), m('GREATER_THAN', PZ, 41.0)), m('MULTIPLY', dash(PZ, 0.0), BACK)))
  ST = m('MAXIMUM', ST, m('MULTIPLY', m('MAXIMUM', FLY, PKF), dash(PX, PZ)))
  ST = m('MAXIMUM', ST, m('MULTIPLY', LOOP, m('MAXIMUM', bnd_(PZ, 4.0, 1.2), bnd_(PZ, 44.0, 1.2))))
  den = mix(m('MULTIPLY', ST, 0.95), den, thread)
COL = mix(ISB, cot, den)
# height (bump): twill ridges / cotton weave, slubs, hem step
h_den = m('ADD', m('MULTIPLY', twill, 1.0), m('MULTIPLY', slub, 0.6))
h_den = m('ADD', h_den, m('MULTIPLY', fray, 0.8))
h_cot = m('ADD', 0.0, m('ADD', m('MULTIPLY', band, 0.9), m('MULTIPLY', stitch_on, -0.8)))
HGT = node('ShaderNodeMix', data_type='FLOAT'); L.new(ISB, HGT.inputs[0]); L.new(h_cot, HGT.inputs[2]); L.new(h_den, HGT.inputs[3])
bump = node('ShaderNodeBump', in_Strength=0.35, in_Distance=0.0004); L.new(HGT.outputs[0], bump.inputs['Height'])
ROUGH = node('ShaderNodeMix', data_type='FLOAT'); L.new(ISB, ROUGH.inputs[0]); ROUGH.inputs[2].default_value = 0.86; ROUGH.inputs[3].default_value = 0.92 if E('FABRIC_DENIM') else 0.8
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
if E('FABRIC_DENIM'):   # (E) denim as its own material: matte, no sheen (the cotton keeps its sheen): not plastic
  dm = fm.copy(); dm.name = 'fabric_denim'; db = next(n for n in dm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
  db.inputs['Sheen Weight'].default_value = 0.0; db.inputs['Specular IOR Level'].default_value = 0.25
  me.materials.append(dm); fcl = np.zeros(len(me.polygons), int)
  for p in me.polygons: fcl[p.index] = 1 if np.mean([vb[v] for v in p.vertices]) >= 0.5 else 0
  me.polygons.foreach_set('material_index', fcl.astype(np.int32))
for s_ in [l for l in me.uv_layers if l.name != 'fabric_uv']: me.uv_layers.remove(s_)
me.attributes.remove(me.attributes['tw_fab'])
if 'tw_pos' in me.attributes: me.attributes.remove(me.attributes['tw_pos'])
if 'tw_cls' in me.attributes: me.attributes.remove(me.attributes['tw_cls'])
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
