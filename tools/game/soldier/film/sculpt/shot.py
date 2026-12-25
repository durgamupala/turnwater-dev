# quick pictures: shot.py in.blend outprefix "az,dist,camz,aimz,lens;..."   (az 0 = front)
import bpy,sys,math,os
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);sc=bpy.context.scene;sc.render.engine='CYCLES';sc.cycles.samples=int(os.environ.get('SPP','24'));sc.cycles.use_denoising=True;sc.render.resolution_x,sc.render.resolution_y=[int(x) for x in os.environ.get('RES','450,640').split(',')];sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.8,.85,1);w.node_tree.nodes['Background'].inputs[1].default_value=.9
s=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN'));sc.collection.objects.link(s);s.data.energy=3.2;s.data.color=(1,.88,.7);s.data.angle=.05;s.rotation_euler=(math.radians(52),0,math.radians(40))
bpy.ops.mesh.primitive_plane_add(size=40);m=bpy.data.materials.new('f');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.22,.2,.18,1);bpy.context.object.data.materials.append(m)
c=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(c);sc.camera=c;f=[]
for i,v in enumerate(sys.argv[3].split(';')):
    az,d,cz,az_,l=[float(x) for x in v.split(',')];t=math.radians(az);c.location=(math.sin(t)*d,-math.cos(t)*d,cz);c.data.lens=l;c.rotation_euler=(Vector((0,0,az_))-c.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=f'{sys.argv[2]}{i}.png';bpy.ops.render.render(write_still=True);f.append(sc.render.filepath)
from PIL import Image
I=[Image.open(x).convert('RGB') for x in f];o=Image.new('RGB',(sum(i.width for i in I),I[0].height));x=0
for i in I:o.paste(i,(x,0));x+=i.width
o.save(sys.argv[2]+'.jpg',quality=90)
