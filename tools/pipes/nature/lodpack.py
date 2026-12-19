# Pack generated runtime LODs into one game glb: ID_LOD0/1/2 mesh nodes (props/lod.py naming), each carrying the
# builder's tw extras. Strand assets (nest, moss, shavings) are rebuilt per LOD with fewer/plainer strands instead of
# decimated: collapse decimation turns 1 mm tubes into shards.   blender -b -P lodpack.py -- OUT.glb ID L0.glb L1.glb L2.glb
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; OUT, ID, LODS = a[0], a[1], a[2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
for i, g in enumerate(LODS):
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in set(bpy.data.objects) - before]
  ms = [o for o in new if o.type == 'MESH']; tw = next((o.get('tw') for o in ms if o.get('tw')), None)
  for o in ms: o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world.identity()
  for o in new:
    if o.type != 'MESH': bpy.data.objects.remove(o)
  if len(ms) > 1:
    with bpy.context.temp_override(active_object=ms[0], selected_objects=ms, selected_editable_objects=ms): bpy.ops.object.join()
  o = ms[0]; o.name = '%s_LOD%d' % (ID, i); o.data.name = o.name
  if tw: o['tw'] = tw
  print('LODPACK', o.name, len(o.data.polygons), 'faces')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_animations=True)
print('LODPACK_DONE', OUT)
