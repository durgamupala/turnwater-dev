# teenscale.py IN OUT S: whole figure x S (armature + meshes, applied), head geometry kept adult size (Head-weighted verts x 1/S about the Head joint)
import bpy,sys
from mathutils import Vector, Matrix
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT,S=a[0],a[1],float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
# head joint before scaling (world)
hj=arm.matrix_world@arm.data.bones['Head'].head_local
for o in bpy.data.objects:
  if o.type!='MESH': continue
  g=o.vertex_groups.get('Head')
  if not g: continue
  M=o.matrix_world; Mi=M.inverted(); k=1/S; n=0
  for v in o.data.vertices:
    w=0
    for x in v.groups:
      if x.group==g.index: w=x.weight
    if w<=0.01: continue
    p=M@v.co; v.co=Mi@(hj+(p-hj)*(1+w*(k-1))); n+=1
  print('HEADKEEP',o.name,n)
# scale the whole rig: scale the root(s) and apply
roots=[o for o in bpy.data.objects if o.parent is None]
for r in roots: r.scale=r.scale*S
bpy.context.view_layer.update()
for o in bpy.data.objects: o.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
print('TEENSCALE_DONE')
