# Elder neck/jaw fix: new elder_neck_skin (dress_body neck faces re-skinned in scan jaw tone, tucked under the scan jaw)
# + elder_back throat-front faces removed (they hung forward under the jaw as grey shards).
#   blender -b -P elder_neck.py -- IN.glb OUT.glb SKIN_PNG     env EN_BACK_TRIM 1
import bpy, bmesh, sys, os, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0]); sc = bpy.context.scene
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o, do_unlink=True)
arm = bpy.data.objects['Walker']; mw = arm.matrix_world
P0 = mw @ arm.data.bones['neck_01'].head_local; P1 = mw @ arm.data.bones['Head'].head_local
def axis(z):
  t = max(0.0, min(1.0, (z - P0.z) / (P1.z - P0.z))); return P0.lerp(P1, t)
ZLO, ZHI, RMAX = float(E('EN_ZLO', P0.z - .10)), float(E('EN_ZHI', P1.z + .013)), float(E('EN_R', '.09'))
scan = bpy.data.objects[E('EN_SCAN', 'elder_scan')]
bm = bmesh.new(); bm.from_mesh(scan.data); bm.transform(scan.matrix_world); bvh = BVHTree.FromBMesh(bm); bm.free()
db = bpy.data.objects['dress_body']; nk = db.copy(); nk.data = db.data.copy(); nk.name = nk.data.name = 'elder_neck_skin'
sc.collection.objects.link(nk)
bm = bmesh.new(); bm.from_mesh(nk.data); M = nk.matrix_world
def inside(v):
  w = M @ v.co; a = axis(w.z); return ZLO <= w.z <= ZHI and math.hypot(w.x - a.x, w.y - a.y) < RMAX
bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(inside(v) for v in f.verts)], context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
bm.normal_update()
off = {}
for v in bm.verts:
  w = M @ v.co; n = (M.to_3x3() @ v.normal).normalized()
  hit = bvh.ray_cast(w + n * 0.03, -n, 0.045)
  off[v] = -0.002 if hit[0] is not None else float(E('EN_OFS', '.0015'))
for _ in range(4):  # smooth the step between tucked and covering parts
  off = {v: (off[v] + sum(off[e.other_vert(v)] for e in v.link_edges)) / (1 + len(v.link_edges)) for v in bm.verts}
for v in bm.verts: v.co += v.normal * off[v]
# close the gap under the jaw: extrude the top boundary ring up/out onto the scan underside (stop 1.5 mm inside it)
top = [e for e in bm.edges if e.is_boundary and all((M @ v.co).z > float(E('EN_TOPZ', P0.z - .014)) for v in e.verts)]
ring = list({v for e in top for v in e.verts})
ext = bmesh.ops.extrude_edge_only(bm, edges=top)['geom']; nv = [g for g in ext if isinstance(g, bmesh.types.BMVert)]
Mi = M.inverted(); moved = 0
from mathutils.kdtree import KDTree
sb = bmesh.new(); sb.from_mesh(scan.data); sb.transform(scan.matrix_world)
bv = [v.co.copy() for v in sb.verts if v.is_boundary and v.co.z < float(E('EN_EDGE_Z', P1.z - .022))]; sb.free()
kd = KDTree(len(bv)); [kd.insert(c, i) for i, c in enumerate(bv)]; kd.balance()
EDGE = E('EN_EDGE', '0') == '1'
for v in nv:
  w = M @ v.co; a = axis(w.z); rd = Vector((w.x - a.x, w.y - a.y, 0)).normalized()
  best = None
  if EDGE:  # meet the scan's own lower edge (no crevice between neck and jaw flap)
    c, i, dist = kd.find(w)
    if dist < float(E('EN_REACH', '.06')):
      a2 = axis(c.z); r2 = Vector((c.x - a2.x, c.y - a2.y, 0)).normalized(); best = c - r2 * 0.001
  for up in ([] if best is not None else (1.0, 0.6, 1.6, 0.3)):
    d = (rd + Vector((0, 0, up))).normalized(); h = bvh.ray_cast(w, d, float(E('EN_REACH', '.06')))
    if h[0] is not None: best = h[0] + d * float(E('EN_SINK', '-.0015')); break  # past the scan surface: overlap, no gap
  if best is None:  # no hit up/out: snap to the nearest scan point (closes the gap to the scan's jaw edge)
    hn = bvh.find_nearest(w, float(E('EN_REACH', '.06')))
    if hn[0] is not None: best = hn[0] - hn[1] * -float(E('EN_SINK', '-.0015'))
  v.co = Mi @ (best if best else w + Vector((0, 0, .004)))
  moved += best is not None
for _ in range(int(E('EN_RING_SMOOTH', '3'))):  # even the new ring along itself (sawtooth folds shade as black triangles)
  nco = {}
  for v in nv:
    nb = [e.other_vert(v) for e in v.link_edges if e.other_vert(v) in set(nv)]
    if nb: nco[v] = (v.co * 2 + sum((x.co for x in nb), Vector())) / (2 + len(nb))
  for v, c in nco.items(): v.co = c
side = [e for e in bm.edges if (e.verts[0] in set(nv)) != (e.verts[1] in set(nv))]
if int(E('EN_SUB', '0')): bmesh.ops.subdivide_edges(bm, edges=side, cuts=int(E('EN_SUB', '0')), use_grid_fill=True, smooth=0.0)
print('EXTRUDE ring', len(nv), 'reached scan', moved)
nt = sum(1 for v in off if off[v] < 0); print('NECK faces', len(bm.faces), 'tucked verts', nt, '/', len(bm.verts))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
bm.to_mesh(nk.data); bm.free()
bpy.context.view_layer.objects.active = nk
try: bpy.ops.mesh.customdata_custom_splitnormals_clear()  # copied glTF split normals shade the extruded ring black
except Exception as e: print('CLEAR_FAIL', e)
for p in nk.data.polygons: p.use_smooth = True
# weights: near the jaw the neck must follow the HEAD like the scan does (else the posed jaw opens black gaps)
from mathutils.kdtree import KDTree
SM = scan.matrix_world; sv = scan.data.vertices; kd2 = KDTree(len(sv)); [kd2.insert(SM @ v.co, v.index) for v in sv]; kd2.balance()
sg = {g.index: g.name for g in scan.vertex_groups}; FR = float(E('EN_WFADE', '0')) or 1e-9
ng = {g.name: g for g in nk.vertex_groups}; ngi = {g.index: g.name for g in nk.vertex_groups}; nblend = 0
for v in nk.data.vertices:
  c, si, d = kd2.find(M @ v.co); f = max(0.0, min(1.0, 1 - d / FR))
  if f <= 0: continue
  w = {}
  for ge in v.groups: w[ngi[ge.group]] = w.get(ngi[ge.group], 0) + ge.weight * (1 - f)
  for ge in sv[si].groups: w[sg[ge.group]] = w.get(sg[ge.group], 0) + ge.weight * f
  for ge in list(v.groups): nk.vertex_groups[ngi[ge.group]].remove([v.index])
  for n, x in w.items():
    if n not in ng: ng[n] = nk.vertex_groups.new(name=n); ngi[ng[n].index] = n
    ng[n].add([v.index], x, 'REPLACE')
  nblend += 1
print('WEIGHT blend verts', nblend)
img = bpy.data.images.load(A[2]); img.pack()
mat = bpy.data.materials.new('elder_neck_skin'); mat.use_nodes = True; t = mat.node_tree; pr = t.nodes['Principled BSDF']
tx = t.nodes.new('ShaderNodeTexImage'); tx.image = img; t.links.new(tx.outputs[0], pr.inputs['Base Color'])
pr.inputs['Roughness'].default_value = float(E('EN_ROUGH', '.58'))
nk.data.materials.clear(); nk.data.materials.append(mat)
for o in bpy.context.selected_objects: o.select_set(False)
bpy.context.view_layer.objects.active = nk; nk.select_set(True)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(island_margin=.02)
bpy.ops.object.mode_set(mode='OBJECT')
if E('EN_BACK_TRIM', '1') == '1':
  for bn in E('EN_TRIM_OBJS', 'elder_back,elder_nape_cap').split(','):
   bk = bpy.data.objects[bn]; bm = bmesh.new(); bm.from_mesh(bk.data); Mb = bk.matrix_world
   fr = float(E('EN_FRONT', '.02')); zt = float(E('EN_BACK_Z', P1.z - .022))
   dead = [f for f in bm.faces if (lambda c: c.z < zt and c.y < axis(c.z).y + fr)(Mb @ f.calc_center_median())]
   print('TRIM', bn, len(dead), '/', len(bm.faces)); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(bk.data); bm.free()
if E('EN_DMATTE'):  # holes in the scan hair at the back show the D body: give those faces a dark hair matte
  hz = P1.z + float(E('EN_DMATTE')); hm = bpy.data.materials.new('hair_matte_under'); hm.use_nodes = True
  pr2 = hm.node_tree.nodes['Principled BSDF']; pr2.inputs['Base Color'].default_value = (.008, .006, .005, 1); pr2.inputs['Roughness'].default_value = .9
  for on in ('dress_body', nk.name):
    o = bpy.data.objects[on]; o.data.materials.append(hm); k = len(o.data.materials) - 1; Mo = o.matrix_world; n = 0
    for p in o.data.polygons:
      c = Mo @ p.center; a = axis(c.z)
      if c.z > hz and c.y > a.y - .01: p.material_index = k; n += 1
    print('DMATTE', on, n)
if E('EN_NAPE_CUT'):  # back of the neck: drop scan hairline shards below Head.z+NAPE_CUT behind the neck axis (neck skin shows)
  nz = P1.z + float(E('EN_NAPE_CUT')); bm = bmesh.new(); bm.from_mesh(scan.data); Ms = scan.matrix_world
  dead = []
  for f in bm.faces:
    c = Ms @ f.calc_center_median(); a = axis(c.z)
    if c.z < nz and c.y > a.y + float(E('EN_NAPE_Y', '.01')) and math.hypot(c.x - a.x, c.y - a.y) < float(E('EN_NAPE_R', '.11')): dead.append(f)
  print('NAPE_CUT', len(dead)); bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.to_mesh(scan.data); bm.free()
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', use_selection=False, export_apply=False, export_animations=False)
print('EN wrote', A[1])
