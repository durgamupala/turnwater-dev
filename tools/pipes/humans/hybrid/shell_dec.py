# Thin the hair thread's shell (hair_shell faces of the scan object) for phone LODs. The shell is flat matte colour (no
# texture), so Blender's collapse decimate is safe here; meshopt cannot reduce it (thousands of tiny loose islands).
# Also drops the importer's Icosphere bone shapes.
#   blender -b -P shell_dec.py -- IN.glb OUT.glb RATIO      env SHELL_MATS hair_shell
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, R = A[0], A[1], float(A[2]); E = os.environ.get
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('Icosphere')]: bpy.data.objects.remove(o, do_unlink=True)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan'))
if E('BAND_TO_HAIR', '0') == '1':  # the scan headband reads as a ragged brown patch on the hair at range: give it the hair matte
  hi = next((i for i, m in enumerate(so.data.materials) if m and m.name.split('.')[0] == 'hair_shell'), None)
  bi = {i for i, m in enumerate(so.data.materials) if m and m.name.split('.')[0] == 'era_band'}
  nb = 0
  for p in so.data.polygons:
    if p.material_index in bi and hi is not None: p.material_index = hi; nb += 1
  print('BAND_TO_HAIR', nb)
mats = {i for i, m in enumerate(so.data.materials) if m and m.name.split('.')[0] in E('SHELL_MATS', 'hair_shell').split(',')}
vs = {v for p in so.data.polygons if p.material_index in mats for v in p.vertices}
g = so.vertex_groups.new(name='_shell_dec'); g.add(list(vs), 1.0, 'REPLACE')
n0 = len(so.data.polygons)
bpy.context.view_layer.objects.active = so; so.select_set(True)
md = so.modifiers.new('dec', 'DECIMATE'); md.ratio = R; md.vertex_group = g.name; md.use_collapse_triangulate = True
while so.modifiers[0] != md: bpy.ops.object.modifier_move_up(modifier=md.name)
bpy.ops.object.modifier_apply(modifier=md.name)
so.vertex_groups.remove(so.vertex_groups['_shell_dec'])
print('SHELL_DEC', len(vs), 'shell verts', n0, '->', len(so.data.polygons), 'faces')
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_image_format='AUTO')
