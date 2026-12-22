# Interior photo CONTROL: the same furnished building with every item that has a real-scan twin (Poly Haven CC0 model,
# the household thread's 'control' per kind) swapped for that scan, so interior_shot renders the same room, same
# camera, same light with real scanned furniture in it. photo_ref then judges our room shot at control - 0.5
# (shortcuts thread 12 Dec: real scans themselves score -4..-9 indoors; a fixed -4 bar fails real rooms too).
#   blender -b -P control_swap.py -- FURNISHED.glb OUT.glb HOUSEHOLD_JSON [CACHE_DIR]
# Prints CONTROL_SWAP n_swapped of n_items. Items keep their slot position, turn and floor height (scans are never
# scaled: a real chair is the size it is). Scans face -Y like our items.
import bpy, sys, os, json, math, urllib.request
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, HJ = A[0], A[1], A[2]; CACHE = A[3] if len(A) > 3 else '/tmp/ph_models'
UA = {'User-Agent': 'tidewright-pipeline'}
CTRL = {p['id']: p['control'] for p in json.load(open(HJ))['items'] if p.get('control')}
# a control that is ANOTHER thing (tv_unit's control is the TV on it) would put two TVs in the room: keep our item there
for k in [k for k in CTRL if any(CTRL[k] == CTRL[j] and j != k and k.startswith(j) for j in CTRL)] + os.environ.get('CTRL_SKIP', 'tv_unit').split(','): CTRL.pop(k, None)
def fetch(m):
  d = os.path.join(CACHE, m); g = os.path.join(d, m + '.gltf')
  if os.path.exists(g): return g
  f = json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/' + m, headers=UA), timeout=60).read())
  gl = f['gltf']['1k']['gltf']; os.makedirs(d, exist_ok=True)
  def get(u, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=300).read())
  get(gl['url'], g)
  for rel, inc in gl.get('include', {}).items(): get(inc['url'], os.path.join(d, rel))
  return g
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
groups = [o.name for o in sc.objects if o.type == 'EMPTY' and o.name.startswith('item_') and not (o.parent and o.parent.name.startswith('item_'))]
done = 0; rep = []
for gn in groups:
  g = bpy.data.objects.get(gn)
  if g is None: continue
  kind = gn[5:gn.index('_slot_')] if '_slot_' in gn else None   # item_<kind>_slot_N_<kind> ('item_tv_' prefix also matched tv_unit)
  if kind not in CTRL: continue
  try: path = fetch(CTRL[kind])
  except Exception as e: rep.append({'item': gn, 'swapped': False, 'why': repr(e)[:120]}); continue
  kids = [o for o in g.children_recursive if o.type == 'MESH']
  pts = [o.matrix_world @ Vector(c) for o in kids for c in o.bound_box]
  if not pts: continue
  lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
  ang = g.matrix_world.to_euler('XYZ').z
  before = set(sc.objects); bpy.ops.import_scene.gltf(filepath=path); new = [o for o in sc.objects if o not in before]
  for o in new:   # Poly Haven COLOR_0 is a bake mask, not a tint: the importer multiplies it into base colour (turquoise table rendered black)
    if o.type == 'MESH':
      while len(o.data.color_attributes): o.data.color_attributes.remove(o.data.color_attributes[0])   # by index: a stale ref after the first removal left COLOR_0 in on 4.5
      for m in o.data.materials:   # newer importers wire it through a Color Attribute node: with the attribute gone that reads BLACK; feed white instead
        if not (m and m.use_nodes): continue
        nt_ = m.node_tree; bs = next((n for n in nt_.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        dif = next((n for n in nt_.nodes if n.type == 'TEX_IMAGE' and n.image and ('diff' in n.image.name.lower() or 'basecolor' in n.image.name.lower() or 'albedo' in n.image.name.lower())), None)
        if bs and dif:   # 13 Dec: on the pods' Blender 4.5 the scan still rendered black through the importer's colour-mix chain: wire the diffuse image straight in
          for l in list(bs.inputs['Base Color'].links): nt_.links.remove(l)
          nt_.links.new(dif.outputs['Color'], bs.inputs['Base Color'])
        for n in [n for n in m.node_tree.nodes if n.type in ('VERTEX_COLOR', 'ATTRIBUTE')]:
          for l in list(n.outputs[0].links) + (list(n.outputs[1].links) if len(n.outputs) > 1 else []):
            s_ = l.to_socket; m.node_tree.links.remove(l)
            try: s_.default_value = (1, 1, 1, 1) if len(s_.default_value) == 4 else (1, 1, 1)
            except TypeError: s_.default_value = 1.0
  for o in [o for o in new if o.type == 'MESH']:
    # blended picture glass renders as a black pane (alpha lost on re-export): drop those faces, a bare frame still reads real
    gi = [i for i, m in enumerate(o.data.materials) if m and '_glass' in m.name.lower()]
    if gi:
      import bmesh; bm = bmesh.new(); bm.from_mesh(o.data)
      bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in gi], context='FACES'); bm.to_mesh(o.data); bm.free()
  bpy.context.view_layer.update()
  q = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
  dq = [max(p[i] for p in q) - min(p[i] for p in q) for i in range(3)] if q else [0, 0, 0]; dm = hi - lo
  ra = [dq[2] / max(dm.z, 1e-3), max(dq[:2]) / max(max(dm.x, dm.y), 1e-3)]
  if not all(0.6 < r < 1.6 for r in ra):   # a control must be the same kind of thing at the same size (WoodenChair_01 is a 1.9 m carved throne, not a dining chair)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    rep.append({'item': gn, 'swapped': False, 'scan': CTRL[kind], 'why': 'size ratio h %.2f w %.2f' % tuple(ra)}); continue
  for o in [g] + list(g.children_recursive): bpy.data.objects.remove(o, do_unlink=True)
  tops = [o for o in new if o.parent is None or o.parent not in new]
  e = bpy.data.objects.new('control_%s' % kind, None); sc.collection.objects.link(e)
  for o in tops: o.parent = e
  bpy.context.view_layer.update()
  q = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
  l2 = Vector([min(p[i] for p in q) for i in range(3)]); h2 = Vector([max(p[i] for p in q) for i in range(3)])
  ctr = Vector(((l2.x + h2.x) / 2, (l2.y + h2.y) / 2, l2.z))
  e.matrix_world = Matrix.Translation(Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation(-ctr)
  done += 1; rep.append({'item': gn, 'swapped': True, 'scan': CTRL[kind]})
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
json.dump(rep, open(OUT + '.control.json', 'w'), indent=1)
print('CONTROL_SWAP', done, 'of', len(groups))
