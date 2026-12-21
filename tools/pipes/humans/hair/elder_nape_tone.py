import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=bpy.data.objects['elder_back']
for m in o.data.materials:
  b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); i=b.inputs['Base Color']
  for l in list(i.links): m.node_tree.links.remove(l)
  i.default_value=(0.16,0.15,0.14,1); b.inputs['Roughness'].default_value=0.9
  print('toned',m.name)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)
