# Plant a geometry fault in a built Highward glb (Blender / pip bpy), for test_highward_rules.py:
#   blender -b -P plant_fault.py -- IN.glb OUT.glb 'JSON list of ops'
# The fit gate measures the LOD0 mesh, so every op edits LOD0 (the joined measure copy is made from it). Positions are
# metres in the fit frame: x, y measured from the model's centre, z from its lowest point (fit_vehicle's frame; Highward
# builds are already length-x, up-z and at real size, so the frames agree to the lod scale).
#   {"op": "drop_faces", "box": [[x0,y0,z0],[x1,y1,z1]]}       delete faces with every vertex inside the box
#   {"op": "add_box", "c": [x,y,z], "s": [sx,sy,sz]}             a solid box (first material) joined into LOD0
#   {"op": "material", "from": "glass", "to": 0}                faces of materials whose name has 'from' -> slot 'to'
#   {"op": "scale", "box": [...], "k": [kx,ky,kz], "about": [x,y,z]}   scale the vertices inside the box about a point
#   {"op": "drop_islands", "max_m2": a}                          delete every connected piece whose surface is under a m2
import bpy, bmesh, sys, json, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, OPS = a[0], a[1], json.loads(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
L0 = next((o for o in ms if o.name.endswith('LOD0') and '_mv_' not in o.name), ms[0])
mw = L0.matrix_world.copy(); mwi = mw.inverted()
W = [mw @ v.co for o in [L0] for v in o.data.vertices]
lo = mathutils.Vector([min(v[k] for v in W) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in W) for k in range(3)])
C = mathutils.Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
def world(p): return C + mathutils.Vector(p)
def inside(w, b): return all(b[0][k] <= (w - C)[k] <= b[1][k] for k in range(3))
for op in OPS:
  bm = bmesh.new(); bm.from_mesh(L0.data); bm.verts.ensure_lookup_table()
  if op['op'] == 'drop_faces':
    dead = [f for f in bm.faces if all(inside(mw @ v.co, op['box']) for v in f.verts)]
    bmesh.ops.delete(bm, geom=dead, context='FACES'); print('PLANT drop_faces', len(dead))
  elif op['op'] == 'add_box':
    c = mwi @ world(op['c']); s = op['s']
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']: v.co = c + mathutils.Vector((v.co.x * s[0], v.co.y * s[1], v.co.z * s[2]))
    print('PLANT add_box', op['c'], s)
  elif op['op'] == 'material':
    src = {i for i, m in enumerate(L0.data.materials) if m and op['from'] in m.name.lower()}
    n = 0
    for f in bm.faces:
      if f.material_index in src: f.material_index = op['to']; n += 1
    print('PLANT material', n, 'faces of', sorted(src))
  elif op['op'] == 'scale':
    ab = world(op['about']); n = 0
    for v in bm.verts:
      w = mw @ v.co
      if inside(w, op['box']):
        d = w - ab; v.co = mwi @ (ab + mathutils.Vector((d.x * op['k'][0], d.y * op['k'][1], d.z * op['k'][2]))); n += 1
    print('PLANT scale', n, 'verts')
  elif op['op'] == 'drop_islands':
    bm.faces.index_update(); seen = set(); dead = []
    for f0 in bm.faces:
      if f0.index in seen: continue
      isl = []; st = [f0]; seen.add(f0.index)
      while st:
        f = st.pop(); isl.append(f)
        for e in f.edges:
          for g in e.link_faces:
            if g.index not in seen: seen.add(g.index); st.append(g)
      if sum(f.calc_area() for f in isl) * mw.median_scale ** 2 < op['max_m2']: dead += isl
    bmesh.ops.delete(bm, geom=dead, context='FACES'); print('PLANT drop_islands', len(dead), 'faces')
  bm.to_mesh(L0.data); bm.free(); L0.data.update()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=False)
print('PLANT_DONE', OUT)
