# quick looks with the path tracer: see.py X.blend OUT hour view... ; views are x,y,z,tx,ty,tz,fov
import bpy,sys,math,mathutils,os
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1])); out,hour,views=sys.argv[2],sys.argv[3],sys.argv[4:]
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import light; light.setup(hour)
S=bpy.context.scene;S.render.resolution_x=int(os.environ.get('RX',640));S.render.resolution_y=int(os.environ.get('RX',640))*5//8;S.cycles.samples=int(os.environ.get('SPP',32));S.cycles.use_denoising=True
for i,v in enumerate(views):
    x,y,z,a,b,c,fov=map(float,v.split(','));cd=bpy.data.cameras.new('c');cd.angle=math.radians(fov);cd.clip_start=.02;o=bpy.data.objects.new('c',cd);S.collection.objects.link(o);o.location=(x,-z,y);o.rotation_euler=(mathutils.Vector((a,-c,b))-o.location).to_track_quat('-Z','Y').to_euler();S.camera=o
    S.render.filepath=os.path.abspath(f'{out}_{i}.png');bpy.ops.render.render(write_still=True)
