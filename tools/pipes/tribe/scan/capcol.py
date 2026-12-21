# nape cap as short clipped grey hair (not skin): flat base colour, rough
import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]; c=[float(x) for x in a[2].split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
for o in bpy.data.objects:
  if 'nape_cap' in o.name:
    for m in o.data.materials:
      b=m.node_tree.nodes['Principled BSDF']
      for l in list(b.inputs['Base Color'].links): m.node_tree.links.remove(l)
      b.inputs['Base Color'].default_value=(c[0],c[1],c[2],1); b.inputs['Roughness'].default_value=0.85
    print('CAPCOL',o.name)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_animations=False, export_skins=True)
