# open a game_lod body blend, import a skinned card glb, re-bind its meshes to the body armature, save
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; BL, CG, OUT = A
bpy.ops.wm.open_mainfile(filepath=BL)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=CG); new = [o for o in bpy.data.objects if o not in before]
n = 0
for o in new:
  if o.type == 'MESH':
    mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
    for m in o.modifiers:
      if m.type == 'ARMATURE': m.object = arm
    miss = [g.name for g in o.vertex_groups if g.name not in arm.data.bones]; n += 1
    print('CARD', o.name, len(o.data.polygons), 'missing_bones', miss[:5])
for o in new:
  if o.type != 'MESH': bpy.data.objects.remove(o, do_unlink=True)
# the shell material must read the same base colour / roughness as the skin (swap_tex swaps every >=4k image, so the
# shell's roughness slot held the hide colour map and its base colour missed later texture edits)
sk = bpy.data.materials.get('skin_scan'); sh = bpy.data.materials.get('hair_shell')
if sk and sh:
  si = {n.image.colorspace_settings.name == 'sRGB': n.image for n in sk.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name != 'nrm'}
  for n in list(sh.node_tree.nodes):
    if n.type != 'TEX_IMAGE' or not n.image: continue
    if n.image.colorspace_settings.name == 'sRGB': n.image = si.get(True, n.image)
    else: sh.node_tree.nodes.remove(n)   # matte hair: a skin roughness map made the jaw-side locks glossy grey lumps
  bs = next((n for n in sh.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if bs: bs.inputs['Roughness'].default_value = float(os.environ.get('SHELL_ROUGH', '0.85'))
  print('SHELL_TEX', [n.image.name for n in sh.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print('JOINED', len(new))
