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
if RELIEF:
  from PIL import Image as PI, ImageDraw as PD
  RS = 2048; ras = PI.new('L', (RS, RS), 0); dr = PD.Draw(ras)
  for p in me.polygons:
    if sel[p.index]: dr.polygon([(uvl[li].uv.x * RS, (1 - uvl[li].uv.y) * RS) for li in p.loop_indices], fill=255)
  ras = np.asarray(ras) > 0
  old_objs = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=RELIEF)
  rl = next(o for o in bpy.data.objects if o not in old_objs and o.type == 'MESH'); rl.parent = None
  ruv = rl.data.uv_layers.active.data; keep = []
  for p in rl.data.polygons:
    c = sum((Vector(ruv[li].uv) for li in p.loop_indices), Vector((0, 0))) / p.loop_total
    keep.append(ras[min(RS - 1, max(0, int((1 - c.y) * RS))), min(RS - 1, max(0, int(c.x * RS)))])
  bm = bmesh.new(); bm.from_mesh(rl.data); bm.faces.ensure_lookup_table()
  bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context='FACES')
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.normal_update()
  for v in bm.verts: v.co += v.normal * (ROUT / 1000)
  bm.to_mesh(rl.data); bm.free()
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
# material: the raw scan albedo (cloth colour + its own fold shading), cloth roughness, no specular sheen
mt = bpy.data.materials.new('scan_cloth'); mt.use_nodes = True; nt = mt.node_tree; bs = nt.nodes['Principled BSDF']
ai = bpy.data.images.load(ALB); aw_, ah_ = ai.size; C_ = np.array(ai.pixels[:], np.float32).reshape(ah_, aw_, -1)[..., :3]
def erode(b, n):   # numpy only (Blender's python on the pods has no scipy)
  for _ in range(n): b = b & np.roll(b, 1, 0) & np.roll(b, -1, 0) & np.roll(b, 1, 1) & np.roll(b, -1, 1)
  return b
wm = erode(M > 0.5, int(os.environ.get('HEM_ERODE', '6')) if os.environ.get('WEAR_HEM') else 2).astype(np.float32)   # WEAR_HEM: the last few cloth texels at an edge are mixed bake (glare, skin, hair): fill them from inside if M.shape == C_.shape[:2] else (M > 0.5).astype(np.float32)
def pushpull(c, w):
  if min(w.shape) <= 2 or w.min() > 0: return c / np.maximum(w, 1e-6)[..., None]
  h2, w2 = (w.shape[0] + 1) // 2, (w.shape[1] + 1) // 2
  pc = np.zeros((h2 * 2, w2 * 2, 3), np.float32); pw = np.zeros((h2 * 2, w2 * 2), np.float32)
  pc[:c.shape[0], :c.shape[1]] = c; pw[:w.shape[0], :w.shape[1]] = w
  low = pushpull(pc.reshape(h2, 2, w2, 2, 3).sum((1, 3)), pw.reshape(h2, 2, w2, 2).sum((1, 3))); up = np.repeat(np.repeat(low, 2, 0), 2, 1)[:w.shape[0], :w.shape[1]]
  return np.where((w > 0)[..., None], c / np.maximum(w, 1e-6)[..., None], up)
G_ = pushpull(C_ * wm[..., None], wm); gi = bpy.data.images.new('scan_cloth_albedo', aw_, ah_)
gi.pixels[:] = np.concatenate([G_, np.ones(G_.shape[:2] + (1,), np.float32)], -1).ravel(); gi.pack()
ti = nt.nodes.new('ShaderNodeTexImage'); ti.image = gi; nt.links.new(ti.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.85
if 'Specular IOR Level' in bs.inputs: bs.inputs['Specular IOR Level'].default_value = 0.25
g.data.materials.clear(); g.data.materials.append(mt)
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
