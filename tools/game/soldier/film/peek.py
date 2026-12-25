# peek.py x.blend out.png  "az,el,dist,z;..." [size] : quick looks in soft window light
import bpy,sys,math;from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);sc=bpy.context.scene;S=int(sys.argv[4]) if len(sys.argv)>4 else 480;hide=(sys.argv[5] if len(sys.argv)>5 else '').split(',')
for o in bpy.data.objects:
    if o.name in hide: o.hide_render=True
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.55,.62,.7,1);w.node_tree.nodes['Background'].inputs[1].default_value=.7
for r,e,c in(((50,0,40),3.2,(1,.93,.82)),((60,0,200),1.6,(1,.85,.65))): l=bpy.data.lights.new('s','SUN');l.energy=e;l.color=c;l.angle=.3;o=bpy.data.objects.new('s',l);o.rotation_euler=[math.radians(x) for x in r];sc.collection.objects.link(o)
sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.render.resolution_x=sc.render.resolution_y=S;sc.view_settings.view_transform='Standard'
c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(c);sc.camera=c;c.data.lens=70;P=[]
for i,q in enumerate(sys.argv[3].split(';')):
    a,e,d,z=map(float,q.split(','));a=math.radians(a);t=Vector((0,-.02,z));c.location=t+Vector((math.sin(a)*d*math.cos(e),-math.cos(a)*d*math.cos(e),d*math.sin(e)));c.rotation_euler=(t-c.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=f'/tmp/pk{i}.png';bpy.ops.render.render(write_still=True);P.append(sc.render.filepath)
from PIL import Image
I=Image.new('RGB',(S*len(P),S));[I.paste(Image.open(p).convert('RGB'),(i*S,0)) for i,p in enumerate(P)];I.save(sys.argv[2])
