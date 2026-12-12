# Ground cover pipeline, tree step: scanned trees (Poly Haven, 0.5-7 M triangles) -> game trees as a "billboard
# cloud": the crown's real leaves are clustered, each cluster is rendered flat onto its best-fitting plane into an
# atlas tile, and that tile becomes one textured quad. Bark is decimated. Industry method for game trees; keeps the
# scanned crown's look at a few thousand triangles, where thinning leaf cards turned a fir into a shaggy bush (10 Dec).
#   python cards.py -- IN.gltf OUT.glb TRIS NAME [K0] [K1]
# LOD0 = bark at ~70% of TRIS + K0 cards, LOD1 = bark at ~15% + K1 cards (same atlas). Node names NAME_v0_LOD0/1.
import bpy, bmesh, sys, os, math, json
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]
IN, OUT, TRIS, NAME = A[0], A[1], int(A[2]), A[3]
K0 = int(A[4]) if len(A) > 4 else 90; K1 = int(A[5]) if len(A) > 5 else 30
TILE = 256
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene
ms = [o for o in sc.objects if o.type == 'MESH']
for o in sc.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(ms) > 1: bpy.ops.object.join()
tree = bpy.context.view_layer.objects.active
for o in list(sc.objects):
  if o != tree: bpy.data.objects.remove(o, do_unlink=True)
vs = np.zeros(len(tree.data.vertices) * 3, np.float32); tree.data.vertices.foreach_get('co', vs); vs = vs.reshape(-1, 3); mn, mx = vs.min(0), vs.max(0); del vs   # foreach_get: the 480 MB fir ran out of memory with per-vertex tuples
tree.data.transform(Matrix.Translation((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2])))
def is_leaf(m):
  b = m and m.use_nodes and m.node_tree.nodes.get('Principled BSDF'); return bool(b and b.inputs['Alpha'].is_linked)
import re as _re
leaf_idx = [i for i, m in enumerate(tree.data.materials) if is_leaf(m)]
# modelled needles (Poly Haven pine_tree_01 / fir_tree_01 'twig' material: real geometry, no alpha) are foliage too;
# without this the split selected nothing and the build died (nature, 12 Dec)
if not leaf_idx: leaf_idx = [i for i, m in enumerate(tree.data.materials) if m and _re.search(r'twig|needle|leaf|leaves|foliage', m.name, _re.I)]
NEEDLES = not any(is_leaf(m) for m in tree.data.materials)   # foliage is modelled geometry (needles), not alpha cards
LEAF_MATS = {tree.data.materials[i].name for i in leaf_idx}   # the albedo pass must swap these too, or needles bake black

# ---- split leaves from bark
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
mi_ = np.zeros(len(tree.data.polygons), np.int32); tree.data.polygons.foreach_get('material_index', mi_); tree.data.polygons.foreach_set('select', np.isin(mi_, leaf_idx)); del mi_
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
leaves = [o for o in sc.objects if o != tree][0]; bark = tree
lt_ = np.zeros(len(bark.data.polygons), np.int32); bark.data.polygons.foreach_get('loop_total', lt_); nb = int((lt_ - 2).sum()); del lt_; nl = len(leaves.data.polygons)
print('SPLIT bark', nb, 'leaf faces', nl, flush=True)

# ---- cluster leaf faces (k-means on face centres, area-weighted seeds)
fc = np.zeros(len(leaves.data.polygons) * 3, np.float32); leaves.data.polygons.foreach_get('center', fc); fc = fc.reshape(-1, 3)
rng = np.random.default_rng(7)
def kmeans(X, k, it=12):
  Xf = X; X = X if len(X) < 200000 else X[rng.choice(len(X), 200000, replace=False)]
  C = X[rng.choice(len(X), k, replace=False)].copy()
  for _ in range(it):
    lab = np.zeros(len(X), int); best = np.full(len(X), np.inf)
    for j in range(k):
      d = ((X - C[j]) ** 2).sum(1); m = d < best; best[m] = d[m]; lab[m] = j
    for j in range(k):
      if (lab == j).any(): C[j] = X[lab == j].mean(0)
  lab = np.zeros(len(Xf), int); best = np.full(len(Xf), np.inf)
  for j in range(k):
    d = ((Xf - C[j]) ** 2).sum(1); m = d < best; best[m] = d[m]; lab[m] = j
  return lab, C
sub = fc if len(fc) < 400000 else fc[rng.choice(len(fc), 400000, replace=False)]

def build(k, tag):
  lab, C = kmeans(fc, k)
  centre_axis = np.array([0.0, 0.0])
  # one object per cluster so each render only holds its own leaves. Split with Blender's own separate (keeps vertex
  # colours and every attribute the scanned leaf shader reads; a hand-copied mesh rendered black)
  # one Blender separate-by-material: material slot = cluster (fast on multi-million-face crowns), then each part
  # gets its original leaf material back (stored per face)
  src = leaves.copy(); src.data = leaves.data.copy(); sc.collection.objects.link(src); src.hide_render = True
  orig = np.zeros(len(src.data.polygons), np.int32); src.data.polygons.foreach_get('material_index', orig)
  at = src.data.attributes.new('om', 'INT', 'FACE'); at.data.foreach_set('value', orig)
  mats = list(src.data.materials); src.data.materials.clear()
  dummies = [bpy.data.materials.new('cl_dummy_%d' % j) for j in range(k)]     # distinct slots, or Blender keeps one part
  for m in dummies: src.data.materials.append(m)
  src.data.polygons.foreach_set('material_index', lab.astype(np.int32)); src.data.update()
  for o in sc.objects: o.select_set(o == src)
  bpy.context.view_layer.objects.active = src; before = set(sc.objects)
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='MATERIAL'); bpy.ops.object.mode_set(mode='OBJECT')
  parts = []
  for o in [src] + [o for o in sc.objects if o not in before]:
    if len(o.data.polygons) < 4: bpy.data.objects.remove(o, do_unlink=True); continue
    om = np.zeros(len(o.data.polygons), np.int32); o.data.attributes['om'].data.foreach_get('value', om)
    o.data.materials.clear()
    for m in mats: o.data.materials.append(m)
    o.data.polygons.foreach_set('material_index', om); o.data.update()
    o.name = 'cl_%s_%d' % (tag, len(parts)); parts.append(o)
  for m in dummies: bpy.data.materials.remove(m)
  return parts

# ---- render setup: orthographic, flat white light (albedo x ambient occlusion), transparent film
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 0.0
try: sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)   # real GPU on pods (12 Dec: Cycles had silently run on CPU)
except Exception as e: print('CYCLES_DEVICE CPU (%r)' % e)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.max_bounces = 0; sc.cycles.use_denoising = False; sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = TILE; sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
bark.hide_render = True; leaves.hide_render = True
# render pure albedo + alpha: each leaf material's Base Color source drives an emission shader (lit renders of
# scanned leaf shaders came out near-black; the game lights the cards itself)
for m in leaves.data.materials:
  if not m or m.name not in LEAF_MATS: continue
  nt = m.node_tree; bs = nt.nodes['Principled BSDF']; out = [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'][0]
  em = nt.nodes.new('ShaderNodeEmission'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); mx_ = nt.nodes.new('ShaderNodeMixShader')
  bc = bs.inputs['Base Color']
  if bc.is_linked: nt.links.new(bc.links[0].from_socket, em.inputs['Color'])
  else: em.inputs['Color'].default_value = bc.default_value
  al = bs.inputs['Alpha']
  if al.is_linked: nt.links.new(al.links[0].from_socket, mx_.inputs['Fac'])
  nt.links.new(tr.outputs[0], mx_.inputs[1]); nt.links.new(em.outputs[0], mx_.inputs[2]); nt.links.new(mx_.outputs[0], out.inputs['Surface'])
tmp = '/tmp/cards_%s' % NAME; os.makedirs(tmp, exist_ok=True)

def cards(parts, tag):
  quads = []
  for o in parts: o.hide_render = True
  for n, o in enumerate(parts):
    P = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', P); P = P.reshape(-1, 3); c = P.mean(0)
    U, S, Vt = np.linalg.svd(P - c, full_matrices=False)
    ax_u, ax_v, nrm = Vt[0], Vt[1], Vt[2]
    out = np.array([c[0], c[1], 0.0]); out = out / (np.linalg.norm(out) + 1e-6)
    # a crown card faces outward from the trunk; flat-ish clusters keep their own plane
    if S[2] / (S[1] + 1e-6) > 0.5: nrm = 0.6 * out + 0.4 * np.sign(nrm @ out + 1e-6) * nrm; nrm[2] *= 0.5
    if nrm @ out < 0: nrm = -nrm
    nrm = nrm / np.linalg.norm(nrm)
    up = np.array([0, 0, 1.0]); ax_u = np.cross(up, nrm); ax_u = ax_u / (np.linalg.norm(ax_u) + 1e-9) if np.linalg.norm(ax_u) > 1e-3 else np.array([1.0, 0, 0])
    ax_v = np.cross(nrm, ax_u)
    pu, pv = (P - c) @ ax_u, (P - c) @ ax_v
    cu, cv = (pu.max() + pu.min()) / 2, (pv.max() + pv.min()) / 2
    half = max(pu.max() - pu.min(), pv.max() - pv.min()) / 2 * 1.04
    ctr = c + cu * ax_u + cv * ax_v
    o.hide_render = False
    cam.data.ortho_scale = 2 * half
    R = Matrix(((ax_u[0], ax_v[0], nrm[0]), (ax_u[1], ax_v[1], nrm[1]), (ax_u[2], ax_v[2], nrm[2])))
    cam.matrix_world = Matrix.Translation(Vector(ctr) + Vector(nrm) * (half * 4 + 1)) @ R.to_4x4()
    cam.data.clip_end = half * 10 + 10
    sc.render.filepath = '%s/%s_%03d.png' % (tmp, tag, n); bpy.ops.render.render(write_still=True)
    o.hide_render = True
    quads.append((ctr, ax_u, ax_v, nrm, half, sc.render.filepath))
  return quads

def decimated_bark(ratio, nm):
  o = bark.copy(); o.data = bark.data.copy(); sc.collection.objects.link(o); o.name = nm
  if ratio < 1:
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = max(0.0005, ratio); d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
  o.hide_render = False; return o

q0 = cards(build(K0, 'a'), 'a'); q1 = cards(build(K1, 'b'), 'b')
for o in [o for o in sc.objects if o.name.startswith('cl_')]: bpy.data.objects.remove(o, do_unlink=True)

# ---- atlas
from PIL import Image
allq = q0 + q1; g = int(math.ceil(math.sqrt(len(allq)))); T = min(TILE, 4096 // g); S_ = g * T
atlas = Image.new('RGBA', (S_, S_), (0, 0, 0, 0))
for i, q in enumerate(allq):
  im = Image.open(q[5]).convert('RGBA')
  if NEEDLES:   # one flat card stands in for a deep needle cluster: thin needles leave ~1% opaque, so the crown reads
    from PIL import ImageFilter   # see-through and sparse. Thicken the needle silhouette (max filter) to the cluster's depth
    r_, g_, b_, a_ = im.split(); im = Image.merge('RGBA', (r_, g_, b_, a_.filter(ImageFilter.MaxFilter(int(os.environ.get('NEEDLE_GROW', 5))))))
  im = im.resize((T, T), Image.LANCZOS)
  # bleed colour into transparent texels so mip-mapping doesn't fringe the cards dark
  a = np.asarray(im).astype(np.float32); al = a[..., 3:4] / 255
  rgb = a[..., :3]; m = al[..., 0] > 0.1
  if m.any(): rgb[~m] = rgb[m].mean(0)
  im = Image.fromarray(np.concatenate([rgb, a[..., 3:4]], -1).astype(np.uint8))
  atlas.paste(im, ((i % g) * T, (i // g) * T))
atlas_p = tmp + '/atlas.png'; atlas.save(atlas_p)
cover = float((np.asarray(atlas)[..., 3] > 128).mean())

mat = bpy.data.materials.new(NAME + '_cards'); mat.use_nodes = True; nt = mat.node_tree
bs = nt.nodes['Principled BSDF']; tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(atlas_p)
nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); nt.links.new(tx.outputs['Alpha'], bs.inputs['Alpha'])
bs.inputs['Roughness'].default_value = 0.8
try: mat.blend_method = 'CLIP'
except Exception: pass

def card_obj(qs, base, nm):
  me = bpy.data.meshes.new(nm); b = bmesh.new(); uv = b.loops.layers.uv.new('UVMap')
  for i, (ctr, au, av, nrm, half, _) in enumerate(qs):
    k = base + i; x0, y0 = (k % g) / g, 1 - (k // g + 1) / g
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    vv = [b.verts.new(Vector(ctr + half * (cx * au + cy * av))) for cx, cy in corners]
    f = b.faces.new(vv)
    for l, (cx, cy) in zip(f.loops, corners): l[uv].uv = (x0 + (cx + 1) / 2 / g, y0 + (cy + 1) / 2 / g)
  b.to_mesh(me); b.free(); me.materials.append(mat)
  o = bpy.data.objects.new(nm, me); sc.collection.objects.link(o)
  # card normals bent outward from the crown centre: crowns shade as a volume, not as flat planes
  cc = Vector((0, 0, float(np.mean([q[0][2] for q in qs]))))
  me.normals_split_custom_set_from_vertices([((v.co - cc).normalized() * 0.7 + Vector((0, 0, 0.3))).normalized() for v in me.vertices]) if hasattr(me, 'normals_split_custom_set_from_vertices') else None
  return o

b0 = decimated_bark(TRIS * 0.7 / max(1, nb), NAME + '_bark0'); b1 = decimated_bark(TRIS * 0.15 / max(1, nb), NAME + '_bark1')
c0 = card_obj(q0, 0, NAME + '_cards0'); c1 = card_obj(q1, len(q0), NAME + '_cards1')
def join(objs, nm):
  for o in sc.objects: o.select_set(o in objs)
  bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = nm; return o
l0 = join([b0, c0], '%s_v0_LOD0' % NAME); l1 = join([b1, c1], '%s_v0_LOD1' % NAME)
bpy.data.objects.remove(bark, do_unlink=True); bpy.data.objects.remove(leaves, do_unlink=True)
for o in list(sc.objects):
  if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
for o in sc.objects: o.select_set(True)
n0 = sum(len(p.vertices) - 2 for p in l0.data.polygons); n1 = sum(len(p.vertices) - 2 for p in l1.data.polygons)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
dims = [round(float(x), 2) for x in (mx - mn)]
if n0 > TRIS * 2: print('BUDGET_FAIL', NAME, n0, 'want', TRIS)
print('CARDS', json.dumps({'id': NAME, 'leaf_faces': nl, 'bark_tris': nb, 'lod_tris': [n0, n1], 'cards': [len(q0), len(q1)], 'atlas_cover': round(cover, 3)}))
print('PREP', NAME, 'variants', 1, 'sizes', [dims])
