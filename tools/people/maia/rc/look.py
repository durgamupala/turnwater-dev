# look.py OUT.jpg IN.glb [views deg,comma] [zoom] [lookz 0..1] : clay-lit Cycles pictures of a glb side by side
import bpy,sys,math,mathutils,os
from PIL import Image
o,f=sys.argv[1:3]; V=[float(x) for x in (sys.argv[3] if len(sys.argv)>3 else '0,90,180,270').split(',')]; Z=float(sys.argv[4]) if len(sys.argv)>4 else 1; LZ=float(sys.argv[5]) if len(sys.argv)>5 else .5
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); S=bpy.context.scene
P=[ob.matrix_world@mathutils.Vector(c) for ob in S.objects if ob.type=='MESH' for c in ob.bound_box]; lo=[min(p[i] for p in P) for i in range(3)]; hi=[max(p[i] for p in P) for i in range(3)]
print('size',[round(h-l,3) for l,h in zip(lo,hi)],'tris',sum(len(ob.data.polygons) for ob in S.objects if ob.type=='MESH'))
c=mathutils.Vector([(a+b)/2 for a,b in zip(lo,hi)]); c.z=lo[2]+(hi[2]-lo[2])*LZ; r=max(h-l for l,h in zip(lo,hi))/Z
[bpy.data.objects.remove(ob) for ob in list(S.objects) if ob.name.startswith('Icosphere')]
if 'AT' in os.environ: a_=[float(q) for q in os.environ['AT'].split(',')]; c=mathutils.Vector((a_[0],-a_[2],a_[1])); r=a_[3]
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.9,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
S.render.engine='CYCLES'; S.cycles.samples=24; S.cycles.use_denoising=True; S.cycles.max_bounces=3; S.view_settings.view_transform='AgX'; S.render.resolution_x=560; S.render.resolution_y=700; S.render.image_settings.file_format='JPEG'
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=r*1.1
l=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); S.collection.objects.link(l); l.data.energy=3; l.data.angle=.05
I=[]
for i,a in enumerate(V):
    q=math.radians(a); d=mathutils.Vector((math.sin(q),-math.cos(q),0.0)); cam.location=c+d*r*3; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.clip_end=r*10+1; cam.data.clip_start=.001; cam.location=c+d*max(r*3,.4)
    s=mathutils.Vector((math.sin(q-.8),-math.cos(q-.8),.9)); l.rotation_euler=(-s).to_track_quat('-Z','Y').to_euler()
    S.render.filepath=f'/tmp/lk{os.getpid()}_{i}.jpg'; bpy.ops.render.render(write_still=True); I.append(Image.open(S.render.filepath).copy())
q=Image.new('RGB',(560*len(I),700)); [q.paste(m,(560*i,0)) for i,m in enumerate(I)]; q.save(o,quality=90)
