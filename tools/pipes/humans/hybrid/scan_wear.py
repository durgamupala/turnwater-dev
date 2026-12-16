# The scanned person's OWN clothes as a garment layer over our body (15 Dec). The bare base layer scores far below the
# dressed real scan on the photo bar (ama 3-view median: scan -2.6, our bare body -8.8): every reference photo shows
# clothed people. fit_scan already moved our body onto the scan surface (the clothes' shape) and baked the scan's
# colour into MakeHuman UVs; skin_fill writes <id>_base_cloth.png (texels that are cloth, not skin). Here the body
# faces under cloth become a separate shell: same UVs (scan albedo = real cloth with its own folds), same skin
# weights, pushed OUT mm along the normals; the body faces fully under it are removed (no poke-through). Feet and
# hands stay bare (sandal straps / rings are too thin for a shell). The face is never involved (head part excluded).
#   blender -b -P scan_wear.py -- BODY_BL.glb ALBEDO.png CLOTH_MASK.png OUT.glb [--out-mm 4] [--hide 1]
# BODY_BL: the figure to dress (D or G; MakeHuman UVs). ALBEDO: fit_scan's <id>_albedo.png (raw scan bake).
import bpy, bmesh, sys, os, json
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
OUTMM = float(opt('--out-mm', '4')); BAREX = tuple(x for x in opt('--bare', 'lowerarm').split(',') if x); HIDE = int(opt('--hide', '1')); SMOOTH = int(opt('--smooth', '3')); HOLE_ = int(opt('--hole', '400')); RELIEF = opt('--relief', ''); ROUT = float(opt('--relief-out-mm', '2')); CLOSE_ = int(opt('--close', '4')); MINF = int(opt('--min-faces', '40'))
BODY, ALB, MASK, OUT = A[:4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=BODY)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
body = max((o for o in ms if any(m and m.name.lower().startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices), default=None) or max(ms, key=lambda o: len(o.data.vertices))
mi = bpy.data.images.load(MASK); W_, H_ = mi.size; M = np.array(mi.pixels[:]).reshape(H_, W_, -1)[..., 0]   # Blender pixels: bottom row first
me = body.data; uvl = me.uv_layers.active.data
names = [g.name for g in body.vertex_groups]
skin_mi = {i for i, m in enumerate(me.materials) if m and m.name.lower().startswith('skin')}
def dom(v):
  gs = sorted(v.groups, key=lambda x: -x.weight); return names[gs[0].group] if gs else ''
vdom = [dom(v) for v in me.vertices]
BARE = ('Head', 'head', 'neck', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb') + (() if os.environ.get('WEAR_FEET') else ('foot', 'ball')) + BAREX
# lowerarm bare by default: scans with hands on hips baked the shorts onto the forearms (ama 15 Dec: denim 'sleeves')
nf = len(me.polygons); val = np.zeros(nf); ok = np.zeros(nf, bool)
v2f_ = [[] for _ in me.vertices]
for p in me.polygons:
  for v in p.vertices: v2f_[v].append(p.index)
nb_ = [list({f for v in p.vertices for f in v2f_[v]} - {p.index}) for p in me.polygons]
for p in me.polygons:
  if p.material_index not in skin_mi or any(any(b in vdom[v] for b in BARE) for v in p.vertices): continue
  ok[p.index] = True; s = []
  uvs = [uvl[li].uv for li in p.loop_indices]; c = sum((Vector(u) for u in uvs), Vector((0, 0))) / len(uvs)
  for u in uvs + [c]:   # corners pulled 30% toward the centre + centre
    q = c + (Vector(u) - c) * 0.7; x = min(W_ - 1, max(0, int(q.x * W_))); y = min(H_ - 1, max(0, int(q.y * H_))); s.append(M[y, x])
  s = [x for x in s if abs(x - 0.5) > 0.2]   # 128 = hair lying on the cloth: unknown, the neighbours decide
  val[p.index] = float(np.mean(s)) if s else np.nan
# unknown faces take their neighbours' value (repeat until the hair-covered patches are closed)
for _ in range(30):
  nanf = np.nonzero(np.isnan(val))[0]
  if not len(nanf): break
  for i in nanf:
    v_ = [val[j] for j in nb_[i] if not np.isnan(val[j])]
    if v_: val[i] = float(np.mean(v_))
val = np.nan_to_num(val)
# smooth over face adjacency (shared vertices), then threshold: a clean garment edge instead of texel noise
v2f = [[] for _ in me.vertices]
for p in me.polygons:
  for v in p.vertices: v2f[v].append(p.index)
nb = [list({f for v in p.vertices for f in v2f[v]} - {p.index}) for p in me.polygons]
for _ in range(SMOOTH): val = np.array([0.5 * val[i] + 0.5 * np.mean(val[nb[i]]) if nb[i] else val[i] for i in range(nf)])
sel = ok & (val > 0.5)
# drop small islands (hair over the shoulders, straps)
lab = -np.ones(nf, int); sizes = []
for s0 in np.nonzero(sel)[0]:
  if lab[s0] >= 0: continue
  k = len(sizes); st = [s0]; lab[s0] = k; n = 0
  while st:
    f = st.pop(); n += 1
    for g in nb[f]:
      if sel[g] and lab[g] < 0: lab[g] = k; st.append(g)
  sizes.append(n)
for k, n in enumerate(sizes):
  if n < MINF: sel[lab == k] = False
# close the garment shape on the mesh (dilate CLOSE rings, then erode): dark curls over the shoulders read as deep skin
# in the scan colour and cut notches out of ama's top between neckline and sleeve (15 Dec)
CL = CLOSE_
cs = sel.copy()
for _ in range(CL): cs = cs | (ok & np.array([any(cs[j] for j in nb[i]) for i in range(nf)]))
for _ in range(CL): cs = cs & np.array([all(cs[j] or not ok[j] for j in nb[i]) for i in range(nf)])
rep_close = int((cs & ~sel).sum()); sel = cs | sel
# holes inside the garment (hair over the shoulders / a hand on the cloth baked skin or hair there: ama 15 Dec showed
# skin windows in her top) -> unselected face groups enclosed by the garment (< HOLE faces, not touching bare parts)
HOLE = HOLE_
neckf = np.array([p.material_index in skin_mi and all(('neck' in vdom[v]) or not any(b in vdom[v] for b in BARE) for v in p.vertices) and any('neck' in vdom[v] for v in p.vertices) for p in me.polygons])
lab2 = -np.ones(nf, int); nh = 0
for s0 in np.nonzero(~sel)[0]:
  if lab2[s0] >= 0: continue
  comp = []; st = [s0]; lab2[s0] = s0; edge_bare = False
  while st:
    f = st.pop(); comp.append(f)
    if not ok[f] and not neckf[f]: edge_bare = True   # a hole may reach the neck line (hair over the shoulders)
    for g in nb[f]:
      if not sel[g] and lab2[g] < 0: lab2[g] = s0; st.append(g)
  if not edge_bare and len(comp) < HOLE: sel[comp] = True; nh += 1
# WEAR_SHOULDER / WEAR_HEM (Duet 15 Dec, hybrid/wear_hem.py): top over the shoulders, then an edge clean-up of the selection
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wear_hem as WH
rep_wh = {}
if os.environ.get('WEAR_SHOULDER') or os.environ.get('WEAR_HEM'): nbe = WH.edge_nbrs(me); rep_wh['islands_before'] = WH.islands(me, sel, nbe, True)
if os.environ.get('WEAR_SHOULDER'): sel, rep_wh['shoulder'] = WH.shoulder_strap(body, me, sel, ok, vdom)
if os.environ.get('WEAR_HEM'): sel, rep_wh['sel_clean'] = WH.clean_sel(me, sel, ok, nbe)
if rep_wh: rep_wh['islands_after'] = WH.islands(me, sel, nbe, True)
rep = {'closed_faces': rep_close, 'holes_filled': nh, 'faces': int(sel.sum()), 'islands': int(sum(n >= MINF for n in sizes)), 'out_mm': OUTMM}
# garment shell: copy of the body with only the cloth faces, pushed out along vertex normals
g = body.copy(); g.data = body.data.copy(); g.name = 'scan_wear'; bpy.context.scene.collection.objects.link(g)
bm = bmesh.new(); bm.from_mesh(g.data); bm.faces.ensure_lookup_table()
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not sel[f.index]], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
for v in bm.verts: v.co += v.normal * (OUTMM / 1000)
bm.to_mesh(g.data); bm.free()
if g.data.shape_keys: g.shape_key_clear()
# RELIEF (15 Dec): take the garment's SHAPE from fit_scan's <id>_relief.glb (subdivided body on the scan's real surface,
# no cap/smoothing): the faces whose UV centre lies under the selected garment faces, weights copied from the smooth shell
def _blur(a, r, n=3):   # separable box blur, n passes (~gaussian), numpy only
  for _ in range(n):
    for ax in (0, 1):
      c = np.cumsum(np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'), axis=ax)
      a = (np.take(c, range(2 * r + 1, c.shape[ax]), axis=ax) - np.take(c, range(0, c.shape[ax] - 2 * r - 1), axis=ax)) / (2 * r + 1)
  return a
def _up2(low, H, W):   # bilinear x2 upsample (nearest repeat left square blocks in filled skin/cloth: 16 Dec face patches)
  import numpy as _np
  h, w = low.shape[:2]
  y = _np.clip((_np.arange(H) + 0.5) / 2 - 0.5, 0, h - 1); x = _np.clip((_np.arange(W) + 0.5) / 2 - 0.5, 0, w - 1)
  y0 = _np.floor(y).astype(int); x0 = _np.floor(x).astype(int); y1 = _np.minimum(y0 + 1, h - 1); x1 = _np.minimum(x0 + 1, w - 1)
  fy = (y - y0).reshape(-1, 1, *([1] * (low.ndim - 2))); fx = (x - x0).reshape(1, -1, *([1] * (low.ndim - 2)))
  a = low[y0][:, x0]; b = low[y0][:, x1]; c = low[y1][:, x0]; d = low[y1][:, x1]
  return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
def _pad_islands(v, cov):   # fill texels outside the UV islands from inside (push-pull), so a blur does not eat seams
  h, w = v.shape; c3 = np.repeat((v * cov)[..., None], 3, -1); out = c3[..., 0].copy()
  def pp(c, wt):
    if min(wt.shape) <= 2 or wt.min() > 0: return c / np.maximum(wt, 1e-6)
    h2, w2 = (wt.shape[0] + 1) // 2, (wt.shape[1] + 1) // 2
    pc = np.zeros((h2 * 2, w2 * 2)); pw = np.zeros((h2 * 2, w2 * 2)); pc[:c.shape[0], :c.shape[1]] = c; pw[:wt.shape[0], :wt.shape[1]] = wt
    low = pp(pc.reshape(h2, 2, w2, 2).sum((1, 3)), pw.reshape(h2, 2, w2, 2).sum((1, 3))); up = _up2(low, wt.shape[0], wt.shape[1])
    return np.where(wt > 0, c / np.maximum(wt, 1e-6), up)
  return pp(v * cov, cov.astype(np.float64))
def wear_v2(rl, ras, shell):
  """Relief garment, v2 (owner 15 Dec marked images: stepped/torn hems, bumpy shoulders from hair, hard bust crease,
  baked fold stain). 1) a SOFT garment field: the selected-face raster padded across UV seams and blurred (~2.5 cm),
  cut along its 0.5 iso-line THROUGH faces, so the edge is a smooth curve, not face steps. 2) where the scan texel under
  the garment is not cloth (hair on the shoulders, a hand), the shape comes from the smooth body shell, not the scan
  surface (hair bumps). 3) the scan relief OFFSET is low-passed over the mesh (RELIEF_SMOOTH passes): broad folds stay,
  creases and dents soften."""
  import bmesh
  from mathutils.bvhtree import BVHTree
  RSn = ras.shape[0]; R2 = int(os.environ.get('WEAR_FIELD_PX', '14')) * RSn // 2048
  from PIL import Image as PI, ImageDraw as PD
  cov = PI.new('L', (RSn, RSn), 0); dr = PD.Draw(cov)
  for p in me.polygons:
    if ok[p.index] or neckf[p.index]: dr.polygon([(uvl[li].uv.x * RSn, (1 - uvl[li].uv.y) * RSn) for li in p.loop_indices], fill=255)
  cov = np.asarray(cov) > 0
  # neck stays bare (a band of 'cloth' across the neck came from holes allowed to reach the neck line), then close small
  # holes in the garment (a sleeve window where the scan's hand lay on the arm) by a UV closing of ~CLOSE_PX
  nk = PI.new('L', (RSn, RSn), 0); dn = PD.Draw(nk)
  for p in me.polygons:
    if p.material_index in skin_mi and any('neck' in vdom[v] for v in p.vertices): dn.polygon   # skin faces only: eye/teeth faces carry atlas-wide UVs([(uvl[li].uv.x * RSn, (1 - uvl[li].uv.y) * RSn) for li in p.loop_indices], fill=255)
  nk = np.asarray(nk) > 0
  rf = _pad_islands(ras.astype(np.float64), cov); rc = int(os.environ.get('WEAR_CLOSE_PX', '40')) * RSn // 2048
  rf = (_blur(rf, rc, 1) > 0.02).astype(np.float64); rf = (_blur(rf, rc, 1) > 0.98).astype(np.float64)
  rf[nk] = 0.0
  F = _blur(_pad_islands(rf * cov, cov), max(1, R2))
  Mb = M if M.shape[0] == RSn else np.asarray(PI.fromarray((M * 255).astype(np.uint8)).resize((RSn, RSn))) / 255.0
  Mb = Mb[::-1]   # Blender pixel rows run bottom-up; the raster runs top-down
  Mc = _blur(_pad_islands((Mb > 0.6).astype(np.float64), cov), max(1, R2 // 2))   # cloth evidence, softened
  if os.environ.get('WEAR_DEBUG'):
    PI.fromarray((np.clip(F, 0, 1) * 255).astype(np.uint8)).resize((512, 512)).save('/tmp/pos/dbgF.png'); PI.fromarray((np.clip(Mc, 0, 1) * 255).astype(np.uint8)).resize((512, 512)).save('/tmp/pos/dbgM.png')
    PI.fromarray((rf * 255).astype(np.uint8)).resize((512, 512)).save('/tmp/pos/dbgR.png'); PI.fromarray((nk * 255).astype(np.uint8)).resize((512, 512)).save('/tmp/pos/dbgN.png'); PI.fromarray((np.clip(_blur(_pad_islands(ras.astype(np.float64), cov), rc, 1), 0, 1) * 255).astype(np.uint8)).resize((512, 512)).save('/tmp/pos/dbgD.png'); PI.fromarray((ras * 255).astype(np.uint8)).resize((512, 512)).save('/tmp/pos/dbgS.png')
  def samp(A_, uv): return A_[min(RSn - 1, max(0, int((1 - uv.y) * RSn))), min(RSn - 1, max(0, int(uv.x * RSn)))]
  bm = bmesh.new(); bm.from_mesh(rl.data)
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)   # glTF splits vertices at UV seams: weld, or smoothing tears
  bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table(); uvk = bm.loops.layers.uv.active
  fv = {}; mv = {}
  for v in bm.verts:
    us = [l[uvk].uv for l in v.link_loops]
    fv[v] = float(np.mean([samp(F, u) for u in us])) if us else 0.0; mv[v] = float(np.mean([samp(Mc, u) for u in us])) if us else 0.0
  # nothing above the base of the neck (a folded flap stood up behind the neck where hair covered the scan's collar)
  arm0 = body.find_armature()
  if arm0 is not None and 'neck_01' in arm0.data.bones:
    zn = (arm0.matrix_world @ arm0.data.bones['neck_01'].head_local).z - float(os.environ.get('WEAR_NECK_DROP_MM', '15')) / 1000
    for v in bm.verts:
      z = (rl.matrix_world @ v.co).z
      if z > zn: fv[v] = min(fv[v], max(0.0, 0.5 - (z - zn) * 50))
  # drop faces fully outside first (keep a one-face margin for the cut)
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if max(fv[v] for v in f.verts) < 0.5], context='FACES')
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  # iso cut: split every edge that crosses 0.5 at the crossing, connect the new points inside each face
  newv = set()
  for e in [e for e in bm.edges if (fv[e.verts[0]] - 0.5) * (fv[e.verts[1]] - 0.5) < 0]:
    a, b = e.verts; t = (0.5 - fv[a]) / (fv[b] - fv[a])
    ne, nv = bmesh.utils.edge_split(e, a, t); fv[nv] = 0.5; mv[nv] = mv[a] + (mv[b] - mv[a]) * t; newv.add(nv)
  for f in list(bm.faces):
    cut = [v for v in f.verts if v in newv]
    if len(cut) == 2 and not any(e.other_vert(cut[0]) is cut[1] for e in cut[0].link_edges):
      bmesh.ops.connect_verts(bm, verts=cut)
  bm.faces.ensure_lookup_table()
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if sum(fv.get(v, 0.5) for v in f.verts) / len(f.verts) < 0.5 - 1e-4], context='FACES')
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  bm.verts.ensure_lookup_table(); bm.normal_update()
  # shape: smooth shell position S (nearest point on the OUTMM shell), scan offset D = relief - S, low-passed
  sbm = bmesh.new(); sbm.from_mesh(shell.data); sbm.transform(shell.matrix_world)
  bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces); sbm.normal_update()   # mixed winding on the shell flipped SN: the outward clamp then sank vertices = black pits
  tree = BVHTree.FromBMesh(sbm)
  Mw = rl.matrix_world; Mi = Mw.inverted()
  S = []; D = []; SN = []
  for v in bm.verts:
    wpos = Mw @ v.co; hit = tree.find_nearest(wpos); sp = Mi @ hit[0] if hit[0] is not None else v.co.copy()
    S.append(sp); D.append(v.co - sp); SN.append((Mi.to_3x3() @ hit[1]).normalized() if hit[1] is not None else v.normal.copy())
  idx = {v: i for i, v in enumerate(bm.verts)}; nbr = [[idx[e.other_vert(v)] for e in v.link_edges] for v in bm.verts]
  w = np.array([min(1.0, max(0.0, (mv[v] - 0.35) / 0.4)) for v in bm.verts])   # 0 = no cloth evidence -> smooth shell
  Dn = np.array([[d.x, d.y, d.z] for d in D]) * w[:, None]
  for _ in range(int(os.environ.get('RELIEF_SMOOTH', '10'))):
    Dn = 0.5 * Dn + 0.5 * np.array([Dn[n].mean(0) if n else Dn[i] for i, n in enumerate(nbr)])
  cap = float(os.environ.get('RELIEF_CAP_MM', '8')) / 1000   # hands/hair lying on the cloth in the scan pose: never a bump
  # a fitted top follows the body (owner 15 Dec: dented bust with a hard crease = scan folds carried over); only
  # loose garments below the waist (shorts, skirts) keep the scan's big folds
  capt = float(os.environ.get('RELIEF_TOP_CAP_MM', '2')) / 1000
  arm0 = body.find_armature(); zs = None
  if arm0 is not None and 'spine_01' in arm0.data.bones: zs = (arm0.matrix_world @ arm0.data.bones['spine_01'].head_local).z
  caps = np.array([capt if zs is not None and (Mw @ v.co).z > zs + 0.03 else cap for v in bm.verts])
  ln = np.linalg.norm(Dn, axis=1); Dn *= np.minimum(1, caps / np.maximum(ln, 1e-9))[:, None]
  for i, v in enumerate(bm.verts): v.co = S[i] + Vector(Dn[i])
  # a fitted top bridges the body's small dips and bumps (the fitted body carries the scan's bra seams and creases):
  # smooth the top's own positions (not the boundary, not below the waist)
  top_i = [i for i, v in enumerate(bm.verts) if caps[i] < cap and not v.is_boundary]
  P_ = np.array([[v.co.x, v.co.y, v.co.z] for v in bm.verts])
  for _ in range(int(os.environ.get('WEAR_TOP_SMOOTH', '20'))):
    Q_ = P_.copy()
    for i in top_i: Q_[i] = 0.5 * P_[i] + 0.5 * P_[nbr[i]].mean(0)
    P_ = Q_
  for i in top_i:
    # smoothing may only lift the fabric off the body (bridging dips), never sink it under the shell: the body poked
    # through the sleeves when a sleeve tube shrank under smoothing
    pv = Vector(P_[i]); dn_ = (pv - S[i]).dot(SN[i])
    # (a few mm under the shell is allowed: the shell sits OUTMM over the skin, so small body bumps smooth away)
    sink = float(os.environ.get('WEAR_SINK_MM', '2.5')) / 1000
    bm.verts[i].co = pv - SN[i] * (dn_ + sink) if dn_ < -sink else pv
  bm.normal_update()
  # spikes: single vertices pulled a few mm off their neighbours (nearest-shell points that landed on the far side
  # of a fold) read as black pits in the fabric (16 Dec); any vertex further than WEAR_SPIKE_MM from its ring's mean
  # goes to the mean
  spk = float(os.environ.get('WEAR_SPIKE_MM', '1.5')) / 1000; nsp = 0
  for _ in range(4):
    for v in bm.verts:
      if v.is_boundary or not v.link_edges: continue
      m = sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)
      if abs((v.co - m).dot(v.normal)) > spk: v.co = m; nsp += 1
    bm.normal_update()
  for v in bm.verts: v.co += v.normal * (ROUT / 1000)
  # never under the skin (16 Dec, Ama on the keypoint fit: body bumps where scan hair lay on the shoulders showed as dark
  # spots through the top): every garment vertex sits at least WEAR_GAP_MM over the nearest body surface
  dg_ = bpy.context.evaluated_depsgraph_get(); bbm = bmesh.new(); bbm.from_object(body, dg_); bbm.transform(body.matrix_world)
  btree = BVHTree.FromBMesh(bbm); gap = float(os.environ.get('WEAR_GAP_MM', '3')) / 1000; npush = 0
  for v in bm.verts:
    wp = Mw @ v.co; loc, nrm, fi, dd = btree.find_nearest(wp, 0.05)
    if loc is None: continue
    sd = (wp - loc).dot(nrm)
    if sd < gap: v.co = Mi @ (wp + nrm * (gap - sd)); npush += 1
  bbm.free(); bm.normal_update()
  # small islands left by the cut (slivers along the neckline) go
  seen = set(); drop = []
  for f0 in bm.faces:
    if f0 in seen: continue
    comp = []; st = [f0]; seen.add(f0); area = 0.0
    while st:
      f = st.pop(); comp.append(f); area += f.calc_area()
      for e in f.edges:
        for h in e.link_faces:
          if h not in seen: seen.add(h); st.append(h)
    if area < float(os.environ.get('WEAR_MIN_ISLAND_CM2', '60')) / 1e4: drop += comp
  if drop: bmesh.ops.delete(bm, geom=drop, context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
  # small holes inside the garment (saddle faces of the cut, gaps in the relief) are closed; neckline, armholes, waist
  # and hems are long loops and stay open
  nb0 = len(bm.faces); seen_e = set(); small_e = []
  for e0 in [e for e in bm.edges if e.is_boundary]:
    if e0 in seen_e: continue
    loop = []; st = [e0]; seen_e.add(e0)
    while st:
      e = st.pop(); loop.append(e)
      for v in e.verts:
        for e2 in v.link_edges:
          if e2.is_boundary and e2 not in seen_e: seen_e.add(e2); st.append(e2)
    if sum(e.calc_length() for e in loop) < float(os.environ.get('WEAR_HOLE_MAX_M', '0.25')): small_e += loop
  if small_e: bmesh.ops.holes_fill(bm, edges=small_e, sides=0)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # the iso-cut's split faces came out with mixed winding: smooth normals cancelled to black pits
  bm.normal_update()
  rep2 = {'spikes': nsp, 'gap_pushed': npush, 'holes_filled_faces': len(bm.faces) - nb0, 'islands_dropped_faces': len(drop), 'cut_points': len(newv), 'verts': len(bm.verts), 'no_cloth_evidence_share': round(float((w < 0.5).mean()), 3), 'offset_p95_mm': round(float(np.percentile(np.linalg.norm(Dn, axis=1), 95) * 1000), 1)}
  bm.to_mesh(rl.data); bm.free(); sbm.free()
  return rep2
if RELIEF:
  from PIL import Image as PI, ImageDraw as PD
  RS = 2048; ras = PI.new('L', (RS, RS), 0); dr = PD.Draw(ras)
  for p in me.polygons:
    if sel[p.index]: dr.polygon([(uvl[li].uv.x * RS, (1 - uvl[li].uv.y) * RS) for li in p.loop_indices], fill=255)
  ras = np.asarray(ras) > 0
  old_objs = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=RELIEF)
  rl = next(o for o in bpy.data.objects if o not in old_objs and o.type == 'MESH'); rl.parent = None
  ruv = rl.data.uv_layers.active.data; keep = []
  if os.environ.get('WEAR_V1'):   # 15 Dec first version: whole relief faces by their UV centre (stepped edges)
    for p in rl.data.polygons:
      c = sum((Vector(ruv[li].uv) for li in p.loop_indices), Vector((0, 0))) / p.loop_total
      keep.append(ras[min(RS - 1, max(0, int((1 - c.y) * RS))), min(RS - 1, max(0, int(c.x * RS)))])
    bm = bmesh.new(); bm.from_mesh(rl.data); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.normal_update()
    for v in bm.verts: v.co += v.normal * (ROUT / 1000)
    bm.to_mesh(rl.data); bm.free()
  else:
    rep['v2'] = wear_v2(rl, ras, g)
  for vg in g.vertex_groups: rl.vertex_groups.new(name=vg.name)
  dt = rl.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = g; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}
  dt.vert_mapping = 'POLYINTERP_NEAREST'; dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
  for o in bpy.data.objects: o.select_set(o is rl)
  bpy.context.view_layer.objects.active = rl; bpy.ops.object.modifier_apply(modifier='dt')
  arm_ = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o not in old_objs | {None} or o.type == 'ARMATURE')
  arm_ = body.find_armature() or arm_
  rl.parent = arm_; rl.matrix_parent_inverse = arm_.matrix_world.inverted(); am_ = rl.modifiers.new('arm', 'ARMATURE'); am_.object = arm_
  for o in list(bpy.data.objects):
    if o not in old_objs and o is not rl: bpy.data.objects.remove(o)
  bpy.data.objects.remove(g); g = rl; g.name = 'scan_wear'; rep['relief_faces'] = len(g.data.polygons)
if os.environ.get('WEAR_HEM'):
  rep_wh['hem'] = WH.hem(g, float(os.environ.get('HEM_THICK_MM', '2')), float(os.environ.get('HEM_WIDTH_MM', '8')), float(os.environ.get('HEM_SMOOTH_M', '0.03')))
else:   # same edge measures without the fix, for the A/B (fringe faces; wiggle = mean turn in deg per 5 mm of edge, lower is smoother)
  _b = bmesh.new(); _b.from_mesh(g.data); _b.normal_update(); rep['edge'] = {'fringe': WH.fringe(_b), 'wiggle': WH.wiggle(_b)}; _b.free()
if rep_wh: rep['wear_hem'] = rep_wh
# dents (16 Dec, Ama keypoint fit): 6-8 mm pits in the top over the shoulders read as black specks. Vertices that sit
# more than WEAR_DENT_MM under a heavily smoothed copy of the garment are lifted to it (only ever outward)
if RELIEF and float(os.environ.get('WEAR_DENT_MM', '2')) > 0:
  _b = bmesh.new(); _b.from_mesh(g.data); _b.normal_update(); _b.verts.ensure_lookup_table()
  _P = np.array([v.co[:] for v in _b.verts]); _N = np.array([v.normal[:] for v in _b.verts])
  _nb = [[e.other_vert(v).index for e in v.link_edges] for v in _b.verts]; _Q = _P.copy()
  for _ in range(30): _Q = np.array([0.5 * _Q[i] + 0.5 * _Q[n].mean(0) if n else _Q[i] for i, n in enumerate(_nb)])
  _d = ((_P - _Q) * _N).sum(1); _lim = float(os.environ.get('WEAR_DENT_MM', '2')) / 1000; _k = 0
  for _ in range(2):
    for i, v in enumerate(_b.verts):
      if _d[i] < -_lim and not v.is_boundary: v.co = Vector(_P[i] - _N[i] * (_d[i] + _lim)); _k += 1
  # a fitted knit top bridges small body bumps (nipples, bra seams) instead of shrink-wrapping them (owner 15 Dec:
  # bust 'not proper'); the hidden body may sit a little above the fabric there
  _arm2 = body.find_armature(); _zt = (_arm2.matrix_world @ _arm2.data.bones['spine_01'].head_local).z + 0.03 if _arm2 is not None and 'spine_01' in _arm2.data.bones else 9
  _bl = float(os.environ.get('WEAR_BUMP_MM', '1.5')) / 1000; _kb = 0
  for i, v in enumerate(_b.verts):
    if _d[i] > _bl and not v.is_boundary and (g.matrix_world @ v.co).z > _zt: v.co = Vector(_P[i] - _N[i] * (_d[i] - _bl)); _kb += 1
  rep['bumps_flattened'] = _kb
  # one consistent winding for the whole garment (hem rolls and the cut came out mixed: smooth shading then cancels
  # the normals to black specks even where the surface is smooth)
  _f0 = sum(1 for f in _b.faces); bmesh.ops.recalc_face_normals(_b, faces=_b.faces)
  _b.to_mesh(g.data); _b.free(); rep['dents_lifted'] = _k
  if g.data.has_custom_normals:
    for o in bpy.data.objects: o.select_set(o is g)
    bpy.context.view_layer.objects.active = g; bpy.ops.mesh.customdata_custom_splitnormals_clear()
# material: the raw scan albedo (cloth colour + its own fold shading), cloth roughness, no specular sheen
mt = bpy.data.materials.new('scan_cloth'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
ai = bpy.data.images.load(ALB); aw_, ah_ = ai.size; C_ = np.array(ai.pixels[:], np.float32).reshape(ah_, aw_, -1)[..., :3]
def erode(b, n):   # numpy only (Blender's python on the pods has no scipy)
  for _ in range(n): b = b & np.roll(b, 1, 0) & np.roll(b, -1, 0) & np.roll(b, 1, 1) & np.roll(b, -1, 1)
  return b
wm = erode(M > 0.5, int(os.environ.get('HEM_ERODE', '14')) if os.environ.get('WEAR_HEM') else 2).astype(np.float32)   # WEAR_HEM: the last few cloth texels at an edge are mixed bake (glare, skin, hair): fill them from inside if M.shape == C_.shape[:2] else (M > 0.5).astype(np.float32)
def pushpull(c, w):
  if min(w.shape) <= 2 or w.min() > 0: return c / np.maximum(w, 1e-6)[..., None]
  h2, w2 = (w.shape[0] + 1) // 2, (w.shape[1] + 1) // 2
  pc = np.zeros((h2 * 2, w2 * 2, 3), np.float32); pw = np.zeros((h2 * 2, w2 * 2), np.float32)
  pc[:c.shape[0], :c.shape[1]] = c; pw[:w.shape[0], :w.shape[1]] = w
  low = pushpull(pc.reshape(h2, 2, w2, 2, 3).sum((1, 3)), pw.reshape(h2, 2, w2, 2).sum((1, 3))); up = _up2(low, w.shape[0], w.shape[1])
  return np.where((w > 0)[..., None], c / np.maximum(w, 1e-6)[..., None], up)
# dark specks inside the cloth = scan hair strands lying on it (curls over the shoulders and back): fill them too
Lm_ = C_.mean(-1); Ll_ = _blur(np.where(wm > 0, Lm_, Lm_.mean()), 10, 2)
dk_ = Lm_ <= float(os.environ.get('WEAR_SPECK', '0.85')) * Ll_
dk_ = ~erode(~dk_, 2)   # grow each speck 2 texels: its soft rim was still a dark smudge
wm = wm * (~dk_)
# garment parts by height at rest: the top (above the waist) and the bottom (shorts/skirt); each has its own cloth colour
from PIL import Image as _PI, ImageDraw as _PD
_arm = body.find_armature(); _zs = (_arm.matrix_world @ _arm.data.bones['spine_01'].head_local).z + 0.03 if _arm is not None and 'spine_01' in _arm.data.bones else None
_tr = _PI.new('L', (aw_, ah_), 0); _dd = _PD.Draw(_tr)
for p in me.polygons:
  if sel[p.index] and _zs is not None and (body.matrix_world @ p.center).z > _zs: _dd.polygon([(uvl[li].uv.x * aw_, (1 - uvl[li].uv.y) * ah_) for li in p.loop_indices], fill=255)
TOPM = (np.asarray(_tr) > 0)[::-1]   # to Blender's bottom-up rows
# off-colour patches inside a part (the scan's hand in a back pocket baked skin onto the denim; hair on the top): a
# texel far from its part's median chroma is filled from the cloth around it
_ch = C_ - C_.mean(-1, keepdims=True)
for _part in (TOPM, ~TOPM):
  _in = (wm > 0) & _part
  if _in.sum() < 100: continue
  _med = np.median(_ch[_in], 0); _d = np.linalg.norm(_ch - _med, axis=-1)
  _bad = _in & (_d > float(os.environ.get('WEAR_OFFCOL', '0.10'))); _bad = ~erode(~_bad, 3)
  wm = wm * (~(_bad & _part))
  # big dark patches (a hank of hair lying on the shoulder/back, 2-4 cm) are wider than the speck blur: anything far
  # darker than the part's median cloth is hair or shadow, not fabric
  _ok2 = (wm > 0) & _part
  if _ok2.sum() > 100:
    _lm = np.median(Lm_[_ok2]); _bad2 = _ok2 & (Lm_ < float(os.environ.get('WEAR_DARK', '0.55')) * _lm); _bad2 = ~erode(~_bad2, 3)
    wm = wm * (~_bad2)
G_ = pushpull(C_ * wm[..., None], wm)
# WEAR_SPLIT (16 Dec, close-up: jagged blue teeth up into Ama's top at the waist): TOPM is a staircase of whole body faces
# by height, so near the waist each part held the other cloth's texels and the fill dragged them across. Near the part
# boundary each texel now takes the class of the nearer part colour, smoothed into a clean curve, and each side is filled
# only from its own cloth. OFF by default: on Ama the clean edge became a dead-straight colour line round the waist that
# reads painted on (3-view -6.05 vs -4.80 with the soft fade); the real fix is a top hem overlapping the shorts in geometry.
_on = (wm > 0)
if os.environ.get('WEAR_SPLIT') and (_on & TOPM).sum() > 100 and (_on & ~TOPM).sum() > 100:
  _mt = np.median(C_[_on & TOPM], 0); _mb = np.median(C_[_on & ~TOPM], 0)
  if np.linalg.norm(_mt - _mb) > 0.08:
    _sc = max(1, aw_ // 2048); _cov = (M > 0.5) if M.shape == C_.shape[:2] else np.ones(C_.shape[:2], bool)
    _dt = np.linalg.norm(C_ - _mt, axis=-1); _db = np.linalg.norm(C_ - _mb, axis=-1)
    _tb = _blur(_pad_islands(TOPM.astype(np.float64), _cov), int(os.environ.get('WEAR_SPLIT_BAND_PX', '48')) * _sc, 1)
    _band = (_tb > 0.01) & (_tb < 0.99)
    _raw = np.where(_on, (_dt < _db).astype(np.float64), TOPM.astype(np.float64))
    _cls = _blur(_pad_islands(_raw, _cov), int(os.environ.get('WEAR_SPLIT_SMOOTH_PX', '10')) * _sc, 2) > 0.5
    _cls = np.where(_band, _cls, TOPM)
    _wt = wm * (_cls & np.where(_band, _dt < _db, True)); _wb = wm * (~_cls & np.where(_band, _db <= _dt, True))
    G_ = np.where(_cls[..., None], pushpull(C_ * _wt[..., None], _wt), pushpull(C_ * _wb[..., None], _wb)).astype(np.float32)
    rep['split'] = {'band_px': int(_band.sum()), 'moved_to_top': int((_band & _cls & ~TOPM).sum()), 'moved_to_bottom': int((_band & ~_cls & TOPM).sum())}
    TOPM = _cls
# de-shade: the scan bakes its own fold shadows into the colour (owner: 'stained' bust); divide out most of the broad
# luminance variation inside the garment, keep the fine weave
if float(os.environ.get('WEAR_DESHADE', '0.7')) > 0:
  k_ = float(os.environ.get('WEAR_DESHADE', '0.7')); Lg = G_.mean(-1); Lb = _blur(Lg, 24, 2); ref_ = np.median(Lg[(wm > 0) & TOPM]) if ((wm > 0) & TOPM).any() else Lg.mean()
  G_ = np.where(TOPM[..., None], np.clip(G_ * ((ref_ / np.maximum(Lb, 1e-3)) ** k_)[..., None], 0, 1), G_)   # top only: the denim's own light/dark wash is real
gi = bpy.data.images.new('scan_cloth_albedo', aw_, ah_)
gi.pixels[:] = np.concatenate([G_, np.ones(G_.shape[:2] + (1,), np.float32)], -1).ravel(); gi.pack()
ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = gi; nt.links.new(ti.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.85
if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.25
g.data.materials.clear(); g.data.materials.append(mt)
# the body's base-layer underwear (pale) showed at the garment openings (owner 15 Dec: strip at the neckline, inside the
# leg openings): on a dressed figure the underwear texels become skin, filled from the surrounding skin
UND = ALB.replace('_albedo.png', '_base_under.png')
if os.path.exists(UND) and os.environ.get('WEAR_UNDER_SKIN', '1') == '1':
  ui = bpy.data.images.load(UND); uw_, uh_ = ui.size; U_ = np.array(ui.pixels[:], np.float32).reshape(uh_, uw_, -1)[..., 0] > 0.5
  done_ = set()
  for m in body.data.materials:
    if not (m and m.use_nodes and m.name.lower().startswith('skin')): continue
    for n in m.node_tree.nodes:
      if n.type == 'TEX_IMAGE' and n.image and n.image.name not in done_ and n.image.colorspace_settings.name != 'Non-Color' and any(l.to_socket.name == 'Base Color' for l in n.outputs['Color'].links):
        im = n.image; bw_, bh_ = im.size; B_ = np.array(im.pixels[:], np.float32).reshape(bh_, bw_, -1)
        Um = U_ if U_.shape == (bh_, bw_) else (np.asarray(__import__('PIL.Image', fromlist=['Image']).fromarray(U_.astype(np.uint8) * 255).resize((bw_, bh_))) > 127)
        Um = ~erode(~Um, 6)   # grow the underwear area a little (its soft edge was pale too)
        lum = B_[..., :3].mean(-1); sk = (~Um) & (lum > 0.02)
        Fi = pushpull(B_[..., :3] * sk[..., None], sk.astype(np.float32))
        # keep the skin's fine detail: add the high-pass of nearby skin texture (rolled copy) at half strength
        B_[..., :3] = np.where(Um[..., None], Fi, B_[..., :3]); im.pixels[:] = B_.ravel(); im.pack(); done_.add(im.name)
  rep['under_to_skin_images'] = len(done_)
# body faces fully under the garment (all their vertices are interior garment vertices) are removed
if HIDE:
  inner = np.zeros(len(me.vertices), bool); cnt = np.zeros(len(me.vertices), int); tot = np.zeros(len(me.vertices), int)
  for p in me.polygons:
    for v in p.vertices: tot[v] += 1; cnt[v] += int(sel[p.index])
  inner = (tot > 0) & (cnt == tot)
  bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
  kill = [f for f in bm.faces if sel[f.index] and all(inner[v.index] for v in f.verts)]
  rep['body_faces_hidden'] = len(kill)
  bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(me); bm.free()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_image_format='JPEG', export_jpeg_quality=92, export_animations=False)
print('SCAN_WEAR', OUT, json.dumps(rep))
