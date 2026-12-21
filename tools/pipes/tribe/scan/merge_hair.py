import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]; BASE,SHELL,HAIR,OUT=a[:4]
bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(p):
  b=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
base=imp(BASE); arm=[o for o in base if o.type=='ARMATURE'][0]
olds=[o for o in base if o.name.startswith('elder_')]
def take(objs,name):
  o=[x for x in objs if x.name.split('.')[0]==name][0]
  mw=o.matrix_world.copy(); o.parent=arm; o.matrix_world=mw
  for m in o.modifiers:
    if m.type=='ARMATURE': m.object=arm
  for x in objs:
    if x is not o: bpy.data.objects.remove(x,do_unlink=True)
  return o
for o in olds: bpy.data.objects.remove(o,do_unlink=True)
sh=imp(SHELL)
for o in [x for x in sh if x.type=='MESH' and x.name.split('.')[0].startswith('elder_')]:
  nm=o.name.split('.')[0]; mw=o.matrix_world.copy(); o.parent=arm; o.matrix_world=mw
  for m in o.modifiers:
    if m.type=='ARMATURE': m.object=arm
  o.name=nm
for x in sh:
  if not x.name.startswith('elder_'): bpy.data.objects.remove(x,do_unlink=True)
if HAIR!='-':
  h=take(imp(HAIR),'elder_hair'); h.name='elder_hair'
for o in list(bpy.data.objects):
  if o.name.startswith('Icosphere'): bpy.data.objects.remove(o,do_unlink=True)
print('MERGE', [o.name for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
print('MERGE_DONE',OUT)
