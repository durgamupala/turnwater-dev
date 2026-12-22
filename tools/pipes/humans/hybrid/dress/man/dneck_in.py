# push the D body's neck (neck_01/Head weighted) inward so it sits behind the scan neck (brown torn patches under the chin)
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]; MM = float(os.environ.get('DN_MM', '6')) / 1000
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
n = 0
for o in bpy.data.objects:
  if o.type != 'MESH' or not o.name.startswith('dress_body'): continue
  gi = {g.index for g in o.vertex_groups if g.name in ('neck_01', 'Head')}
  if not gi: continue
  me = o.data
  for v in me.vertices:
    w = sum(g.weight for g in v.groups if g.group in gi)
    if w > 0.2: v.co -= v.normal * MM * min(1, (w - 0.2) / 0.4); n += 1
  print('DNECK', o.name, me.name)
print('DNECK_IN', n)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
