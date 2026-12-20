# open a game_lod body blend, import a skinned card glb, re-bind its meshes to the body armature, save
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; BL, CG, OUT = A
bpy.ops.wm.open_mainfile(filepath=BL)
if os.environ.get('DROP_LASHES') == '1':
  for o in [o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_lashes')]: bpy.data.objects.remove(o, do_unlink=True)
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
if sk and sh and os.environ.get('SHELL_FIX', '0') == '1':   # off: the hair thread's r10+ shell/lock materials ship as exported
  si = {n.image.colorspace_settings.name == 'sRGB': n.image for n in sk.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.name != 'nrm'}
  for n in list(sh.node_tree.nodes):
    if n.type != 'TEX_IMAGE' or not n.image: continue
    sh.node_tree.nodes.remove(n)   # shell = plain dark hair colour (hair thread 20 Dec: a skin texture on it shows as glossy lumps)   # matte hair: a skin roughness map made the jaw-side locks glossy grey lumps
  bs = next((n for n in sh.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if bs:
    bs.inputs['Roughness'].default_value = float(os.environ.get('SHELL_ROUGH', '0.85'))
    c = [float(x) for x in os.environ.get('SHELL_RGB_LIN', '0.018,0.012,0.009').split(',')]
    for l in list(bs.inputs['Base Color'].links): sh.node_tree.links.remove(l)
    bs.inputs['Base Color'].default_value = (*c, 1)
    for k in ('Specular IOR Level', 'Coat Weight', 'Sheen Weight'):
      if k in bs.inputs and not bs.inputs[k].is_linked: bs.inputs[k].default_value = 0.3 if k == 'Specular IOR Level' else 0.0
  print('SHELL_TEX', [n.image.name for n in sh.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image])
bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True); print('JOINED', len(new))
