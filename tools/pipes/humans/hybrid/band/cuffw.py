# cuffw.py IN OUT : weights for unskinned garment parts (cuffband) copied from the nearest skinned garment/body vertex
import bpy, sys, os
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o, do_unlink=True)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
src = bpy.data.objects[os.environ.get('CW_SRC', 'dress_body')]; SM = src.matrix_world
kd = KDTree(len(src.data.vertices)); [kd.insert(SM @ v.co, v.index) for v in src.data.vertices]; kd.balance()
sg = {g.index: g.name for g in src.vertex_groups}
for o in [o for o in bpy.data.objects if o.type == 'MESH' and os.environ.get('CW_OBJ', 'cuffband') in o.name]:
  tot = sum(sum(g.weight for g in v.groups) for v in o.data.vertices)
  print('CUFF', o.name, 'verts', len(o.data.vertices), 'weight sum', round(tot, 1), 'groups', len(o.vertex_groups), [m.type for m in o.modifiers], o.parent and o.parent.name)
  M = o.matrix_world
  for g in list(o.vertex_groups): o.vertex_groups.remove(g)
  G = {}
  for v in o.data.vertices:
    c, i, d = kd.find(M @ v.co)
    for ge in src.data.vertices[i].groups:
      n = sg[ge.group]
      if n not in G: G[n] = o.vertex_groups.new(name=n)
      G[n].add([v.index], ge.weight, 'REPLACE')
  if not any(m.type == 'ARMATURE' for m in o.modifiers):
    m = o.modifiers.new('arm', 'ARMATURE'); m.object = arm
  if o.parent != arm:
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
  print('CUFF fixed', o.name, len(G))
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_apply=False, export_animations=False)
print('CW wrote', A[1])
