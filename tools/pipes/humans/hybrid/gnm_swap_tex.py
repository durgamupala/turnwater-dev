# Swap the GNM head skin texture in an attached G body (gnm_attach.py output) for the mixed original skin (gnm_skin_mix.py).
#   blender -b -P gnm_swap_tex.py -- G_bl.glb MIX.png OUT_bl.glb
import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]; IN, IMG, OUT = A
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
im = bpy.data.images.load(IMG); n = 0
for m in bpy.data.materials:
  if not m.node_tree: continue
  for nd in m.node_tree.nodes:
    if nd.type == 'TEX_IMAGE' and nd.image and 'gnm' in nd.image.name.lower() and nd.image.colorspace_settings.name != 'Non-Color': nd.image = im; n += 1
print('SWAP', n, [i.name for i in bpy.data.images])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
