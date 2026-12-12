# Fixtures for plant_faults_test.sh (Blender, CPU, no network): stand-ins for the GPU/online inputs, planted faults
# on a REAL grown tree or sown crop (grow.py / crop.py output), and a wind reader for built plant glbs.
#   blender -b -P plant_fault_fixture.py -- atlas OUT.png            2x2 leaf atlas (stand-in for leafgen.py's photos)
#   blender -b -P plant_fault_fixture.py -- fruit OUT.gltf           6.2 cm sphere (stand-in for the Poly Haven apple)
#   blender -b -P plant_fault_fixture.py -- fault NAME IN.glb OUT.glb   one planted fault on a base glb
#   blender -b -P plant_fault_fixture.py -- sway KIND IN.glb         wind values of a built plant -> SWAY_CHECK json
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; MODE = A[0]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import plant_checks as pc
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

if MODE == 'atlas':
  N = 256; yy, xx = np.mgrid[0:N, 0:N]; px = np.zeros((N, N, 4), np.float32)
  for c in range(4):   # one leaf per cell: green ellipse, the rest cut out
    cx, cy = (c % 2) * N // 2 + N // 4, (c // 2) * N // 2 + N // 4
    px[((xx - cx) / (N * 0.12)) ** 2 + ((yy - cy) / (N * 0.22)) ** 2 < 1] = (0.05, 0.16, 0.02, 1.0)
  im = bpy.data.images.new('atlas', N, N, alpha=True); im.pixels = px.ravel(); im.filepath_raw = A[1]; im.file_format = 'PNG'; im.save()
  sys.exit(0)

if MODE == 'fruit':
  os.makedirs(os.path.dirname(A[1]), exist_ok=True)
  bpy.ops.mesh.primitive_uv_sphere_add(radius=0.031, segments=16, ring_count=10)
  bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLTF_SEPARATE'); sys.exit(0)

bpy.ops.import_scene.gltf(filepath=A[-2] if MODE == 'fault' else A[-1])
meshes = [o for o in sc.objects if o.type == 'MESH' and o.name.endswith(('LOD0', 'LOD1'))]
def is_leaf(m):
  b = m and m.use_nodes and m.node_tree.nodes.get('Principled BSDF'); return bool(b and b.inputs['Alpha'].is_linked)

if MODE == 'sway':
  out = {}
  for o in meshes:
    if '_fruit_' in o.name: continue
    V = np.array([o.matrix_world @ v.co for v in o.data.vertices], np.float64); H = float(V[:, 2].max())
    at = o.data.attributes.get('_SWAY'); S = None
    if at is not None: S = np.zeros(len(V) * 3, np.float32); at.data.foreach_get('vector', S); S = S.reshape(-1, 3)
    out[o.name] = pc.sway(V, H, S, A[1], pc.parts(V, [tuple(p.vertices) for p in o.data.polygons]), o.name)
  print('SWAY_CHECK', json.dumps(out)); sys.exit(0)

NAME, OUT = A[1], A[3]
for o in meshes:
  me = o.data; mw = o.matrix_world.copy()
  V = np.array([mw @ v.co for v in me.vertices], np.float64)
  leaf = np.zeros(len(V), bool)
  for p in me.polygons:
    if is_leaf(me.materials[p.material_index] if me.materials else None): leaf[list(p.vertices)] = True
  if NAME == 'lean':          # the whole tree sheared 40 cm per metre of height (a leaning, unrooted tree)
    V[:, 0] += 0.4 * V[:, 2]
  elif NAME == 'scale3':      # built three times the species' size
    V *= 3.0
  elif NAME == 'float_trunk': # the wood lifted 40 cm off the ground; one leaf card left lying on the ground
    V[~leaf, 2] += 0.4
    li = np.where(leaf)[0][:4]; V[li, 2] -= V[li, 2].min()
  elif NAME == 'leaves_off':  # the whole leaf crown drifted 1.5 m above the branches
    V[leaf, 2] += 1.5
  elif NAME in ('crop_float', 'crop_sparse', 'crop_scatter'):
    part = pc.parts(V, [tuple(p.vertices) for p in me.polygons]); rng = np.random.default_rng(4)
    if NAME == 'crop_float':  # a third of the stalks stand 8 cm above the soil
      V[part % 3 == 0, 2] += 0.08
    elif NAME == 'crop_scatter':   # broadcast at random instead of sown in drills
      V[:, 1] += rng.uniform(0, 0.18, part.max() + 1)[part]
    else:                     # two thirds of the tillers gone (sown at a third of the density)
      kill = (part // 2) % 3 != 0
      import bmesh
      bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
      bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.where(kill)[0]], context='VERTS'); bm.to_mesh(me); bm.free()
      me.update(); continue
  inv = mw.inverted(); co = np.array([inv @ __import__('mathutils').Vector(p) for p in V], np.float32)
  me.vertices.foreach_set('co', co.ravel()); me.update()
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB')
print('FAULT', NAME, OUT)
