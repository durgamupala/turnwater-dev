# Thin the people thread's modelled garments + D body for phones before the meshopt pass (their many UV islands and
# stitch strips stop meshopt early). Plain baked hide textures hide collapse smearing, unlike the scan cloth.
#   blender -b -P garment_lod.py -- IN.glb OUT.glb    env GARMENT_RATIO .2, SEWN_RATIO .3, BODY_RATIO .3
import bpy, sys, os, bmesh
def clear_custom(o):  # glTF import keeps per-split custom normals; after welding + collapse they shade as facets/dark shards
  bpy.context.view_layer.objects.active = o
  try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
  except Exception as e: print('CLEAR_FAIL', o.name, e)
  for p in o.data.polygons: p.use_smooth = True
A = sys.argv[sys.argv.index('--') + 1:]; E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
rep = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
  n = o.name
  if n.startswith('hide_') or n.startswith('wear_'): r = E('SEWN_RATIO', '.3') if ('sewn' in n or 'tie' in n) else (E('LEG_RATIO', '.2') if 'leggings' in n else E('GARMENT_RATIO', '.2'))
  elif n.startswith('dress_body'): r = E('BODY_RATIO', '.3')
  else: continue
  bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002); bm.to_mesh(o.data); bm.free()
  clear_custom(o)
  m = o.modifiers.new('dec', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = r; m.use_collapse_triangulate = True
  am = [x for x in o.modifiers if x.type == 'ARMATURE']
  for x in am: x.show_viewport = False
  bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
  for x in am: x.show_viewport = True
  rep[n] = len(o.data.polygons)
bpy.ops.export_scene.gltf(filepath=A[1], export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
print('GARMENT_LOD', rep)
