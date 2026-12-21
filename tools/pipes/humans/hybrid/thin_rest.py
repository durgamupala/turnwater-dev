# Thin the dressed garments inside a joined phone blend (meshes not named ama_*), after join_cards and before game_pack.
# Weld first: glTF import splits verts at UV seams and an unwelded collapse tears the garment into shards.
# meshopt simplify stops early on the modelled garments (many UV islands), so LOD1 kept LOD0's garment counts.
# THIN_DROP regex deletes meshes by name (e.g. extra fur shells: 'fur_collar_ama_fur[13579]').
# THIN_MIN 'skirt:.45' floors the ratio per name part (thin skirt tube vanished inside the leggings at .12).
#   blender -b -P thin_rest.py -- IN.blend OUT.blend RATIO   env THIN_DROP_SEWN 1 deletes sewn lacing / ties (LOD1)
import bpy, sys, os, bmesh
def clear_custom(o):  # glTF import keeps per-split custom normals; after welding + collapse they shade as facets/dark shards
  bpy.context.view_layer.objects.active = o
  try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
  except Exception as e: print('CLEAR_FAIL', o.name, e)
  for p in o.data.polygons: p.use_smooth = True
A = sys.argv[sys.argv.index('--') + 1:]; r = float(A[2])
bpy.ops.wm.open_mainfile(filepath=A[0]); rep = {}
for o in [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith('ama_')]:
  if os.environ.get('THIN_DROP') and __import__('re').search(os.environ['THIN_DROP'], o.name):
    rep[o.name] = 0; bpy.data.objects.remove(o); continue
  if os.environ.get('THIN_DROP_SEWN') == '1' and ('sewn' in o.name or o.name.startswith('tie')):
    rep[o.name] = 0; bpy.data.objects.remove(o); continue
  hits = sorted([(len(k), float(v)) for k, v in (x.split(':') for x in os.environ.get('THIN_MIN', 'skirt:.45').split(',') if x) if k in o.name])
  rr = max(r, hits[-1][1]) if hits else r  # longest matching key wins (coat_ama_long_cuffband vs coat_ama_long)
  if len(o.data.polygons) < 1000 or rr >= 1: continue
  bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002); bm.to_mesh(o.data); bm.free()
  clear_custom(o)
  m = o.modifiers.new('thin', 'DECIMATE'); m.decimate_type = 'COLLAPSE'; m.ratio = rr; m.use_collapse_triangulate = True
  am = [x for x in o.modifiers if x.type == 'ARMATURE']
  for x in am: x.show_viewport = False
  bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='thin')
  for x in am: x.show_viewport = True
  rep[o.name] = len(o.data.polygons)
bpy.ops.wm.save_as_mainfile(filepath=A[1]); print('THIN_REST', rep)
