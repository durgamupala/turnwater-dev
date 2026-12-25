import sys,os; sys.argv=['x']+sys.argv[1:]; ARG=sys.argv[1:]; os.environ.setdefault('WORK','/home/user/walk/'); os.environ['DEEP']='1'; sys.path.insert(0,'/tmp/st/tools/game/walkstreet')
import kit; from kit import *; import deep, plan, bram
Z=[int(x) for x in ARG[0].split(',')] if ARG[0] else []
for h in plan.rows():
    if h['row']=='far' and round(h['z']+.001) in Z: deep.house(kit,h,None); g=kit.MB(); g.box(W(h['x']+1.3+3.3,4.6,h['z']+h['L']/2),(6.4,h['L']-.5,9),'dark'); g.done('in')
b=set(O); bpy.ops.import_scene.gltf(filepath='/home/user/walk/bakery_grey.glb'); new=[q for q in O if q not in b]; keep=[]; M_=Matrix.Translation(W(6.7,.12,12.8))@Matrix.Rotation(-PI/2,4,'Z')
glm=bpy.data.materials.new('gl'); glm.use_nodes=True; p=glm.node_tree.nodes['Principled BSDF']; p.inputs['Alpha'].default_value=.15
for q in new:
    if q.type!='MESH' or q.name.startswith('col'): continue
    me=q.data.copy(); me.transform(M_@q.matrix_world)
    o=O.new('k_'+q.name,me); sc.collection.objects.link(o)
    if 'glass' in q.name: me.materials.clear(); me.materials.append(glm)
    if q.name.startswith('outside'): bram.strip(o)
[bpy.data.objects.remove(q) for q in new]
if 'old' not in ARG: bram.build()
g=kit.MB(); g.box(W(7.0-.65,0,33),(1.3,90,.24),'slab1'); g.box(W(0,-.05,33),(11.2,90,.1),'ground'); g.done('fl')
so,to=kit.sun(158,33); kit.sky()
c=bpy.data.cameras.new('c'); oc=O.new('c',c); sc.collection.objects.link(oc); sc.camera=oc
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=24; sc.cycles.use_denoising=True; W_,H_=(int(x) for x in ARG[3].split('x')); sc.render.resolution_x=W_; sc.render.resolution_y=H_; sc.render.resolution_percentage=100; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.8; sc.render.image_settings.file_format='JPEG'
for i,cs in enumerate(ARG[2].split(';')):
    cam=[float(x) for x in cs.split(',')]; oc.location=W(*cam[:3]); oc.rotation_euler=(W(*cam[3:6])-oc.location).to_track_quat('-Z','Y').to_euler(); c.angle=math.radians(cam[6]); sc.render.filepath=ARG[1]+f'_{i}.jpg'; bpy.ops.render.render(write_still=True)
