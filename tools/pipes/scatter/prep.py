# Ground cover pipeline, Blender step: join, decimate to a budget (LOD0) + 30% (LOD1), base at z=0, export glb.
#   python prep.py -- IN.gltf OUT.glb TRIS NAME
import bpy, sys, os, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, TRIS, NAME = a[0], a[1], int(a[2]), a[3]; SPLIT = (a[4] != '0') if len(a) > 4 else True
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
# Poly Haven ships several variants side by side (grass clumps, stones): keep each as its own variant node set
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o.type != 'MESH': bpy.data.objects.remove(o)
parts = list(ms)
if not SPLIT and len(parts) > 1:
  bpy.ops.object.select_all(action='DESELECT')
  for o in parts: o.select_set(True)
  bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); parts = [bpy.context.view_layer.objects.active]
if len(parts) == 1 and SPLIT:
  bpy.ops.object.select_all(action='DESELECT'); parts[0].select_set(True); bpy.context.view_layer.objects.active = parts[0]
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
  parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
  if len(parts) > 12 or len(parts) < 2:      # grass blades etc.: loose parts are not variants, keep whole
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); parts = [bpy.context.view_layer.objects.active]
import bmesh, random
def is_leaf(mat):
  if mat is None or not mat.use_nodes: return False
  b = mat.node_tree.nodes.get('Principled BSDF')
  # leaf/twig cards = alpha driven by a texture. Not blend_method alone: Poly Haven bark is HASHED too, and calling
  # bark "leaf" left a 4-million-triangle fir untouched (10 Dec)
  return bool(b and b.inputs['Alpha'].is_linked) and not mat.get('tw_solid')   # tw_solid: bark on the leaf atlas (nature/phfetch.py)
def reduce(o, want, floor=0.004):
  # foliage-aware LOD: edge-collapse destroys alpha leaf cards (trees turn into bare sticks), so leaf cards are
  # thinned as whole cards (random subset, survivors scaled up to keep the crown's coverage); bark is decimated
  leaf_idx = {i for i, m in enumerate(o.data.materials) if is_leaf(m)}
  bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
  lf = [f for f in bm.faces if f.material_index in leaf_idx]; n_all = sum(len(f.verts) - 2 for f in bm.faces)
  n_leaf = sum(len(f.verts) - 2 for f in lf); n_bark = n_all - n_leaf
  if n_all <= want: bm.free(); return
  uvl = bm.loops.layers.uv.active
  def uv_join(f, g, e):
    # cards are separate UV islands even where they share mesh vertices along a twig (fir, saplings): split there
    if uvl is None: return True
    for v in e.verts:
      a = next((l[uvl].uv for l in f.loops if l.vert is v), None); b = next((l[uvl].uv for l in g.loops if l.vert is v), None)
      if a is None or b is None or (a - b).length > 1e-4: return False
    return True
  if lf:
    keep_leaf = max(floor, min(1.0, (want - min(n_bark, want * 0.25)) / max(1, n_leaf)))
    seen = set(); islands = []
    for f in lf:
      if f.index in seen: continue
      stack = [f]; isl = []; seen.add(f.index)
      while stack:
        g = stack.pop(); isl.append(g)
        for e in g.edges:
          for h in e.link_faces:
            if h.index not in seen and h.material_index in leaf_idx and uv_join(g, h, e): seen.add(h.index); stack.append(h)
      islands.append(isl)
    rnd = random.Random(7); drop = []; grow = 1 / max(keep_leaf, 1e-3) ** 0.5
    for isl in islands:
      if rnd.random() > keep_leaf: drop.extend(isl)
      else:
        vs = {v for g in isl for v in g.verts}; c = sum((v.co for v in vs), mathutils.Vector()) / len(vs)
        for v in vs: v.co = c + (v.co - c) * grow
    bmesh.ops.delete(bm, geom=list(set(drop)), context='FACES')
  bm.to_mesh(o.data); bm.free()
  n_now = sum(len(p.vertices) - 2 for p in o.data.polygons)
  if n_now > want * 1.15 and not lf:
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = want / n_now; d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
  elif n_now > want * 1.15 and n_bark > want * 0.25:     # bark part only: collapse via a vertex group
    vg = o.vertex_groups.new(name='bark'); vg.add([v.index for p in o.data.polygons if p.material_index not in leaf_idx for v in [o.data.vertices[i] for i in p.vertices]], 1.0, 'REPLACE')
    d = o.modifiers.new('d', 'DECIMATE'); d.ratio = max(0.002, (want * 0.25) / max(1, n_bark)); d.vertex_group = 'bark'; d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
total = sum(len(p.data.polygons) for p in parts); out = []; sizes = []
for k, ob in enumerate(parts):
  vs = [v.co for v in ob.data.vertices]
  if len(vs) < 8: bpy.data.objects.remove(ob); continue
  mn = mathutils.Vector([min(v[i] for v in vs) for i in range(3)]); mx = mathutils.Vector([max(v[i] for v in vs) for i in range(3)])
  ob.data.transform(mathutils.Matrix.Translation(-mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))); ob.location = (0, 0, 0)
  budget = max(60, int(TRIS / max(1, min(len(parts), 4))))
  for j, frac in enumerate((1.0, 0.3)):
    o = ob.copy(); o.data = ob.data.copy(); bpy.context.collection.objects.link(o); o.name = '%s_v%d_LOD%d' % (NAME, len(sizes), j)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons); want = max(40, int(budget * frac))
    if n > want: reduce(o, want, 0.004 if j == 0 else 0.0012)
    # budget gate (fetch.py drops the asset): LOD0 within 2x budget; LOD1 within 2x its budget or 60% of LOD0
    # (dense scanned foliage can't drop further by card thinning without turning to blobs; far = impostors later)
    n_end = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if j == 0: n0 = n_end
    if n_end > (want * 2 if j == 0 else max(want * 2, 0.6 * n0)): print('BUDGET_FAIL', o.name, n_end, 'want', want)
    o.location.x = len(sizes) * 0.0
  sizes.append([round(x, 2) for x in (mx - mn)]); bpy.data.objects.remove(ob)
lods = sizes
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB', export_extras=True)   # keeps material tw_solid (bark on a leaf atlas)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
print('PREP', NAME, 'variants', len(sizes), 'sizes', sizes[:4])
