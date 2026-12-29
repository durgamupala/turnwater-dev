# see.py TOWN.blend OUT hour x,y,z,tx,ty,tz,fov ... : quick looks with the path tracer. RX, SPP, EV, TREES=0
import bpy,sys,math,mathutils,os
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]));out,hour,views=sys.argv[2],sys.argv[3],sys.argv[4:];sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import townlight;townlight.setup(hour,os.environ.get('TREES')!='0')
if os.environ.get("GARDEN"): import garden;garden.build()
S=bpy.context.scene;S.render.resolution_x=int(os.environ.get('RX',720));S.render.resolution_y=S.render.resolution_x*5//8;S.cycles.samples=int(os.environ.get('SPP',20));S.cycles.use_denoising=True;S.view_settings.exposure=float(os.environ.get('EV',0))
for i,v in enumerate(views):
    x,y,z,a,b,c,fov=map(float,v.split(','));cd=bpy.data.cameras.new('c');cd.angle=math.radians(fov);cd.clip_start=.02;cd.clip_end=3000;o=bpy.data.objects.new('c',cd);S.collection.objects.link(o);o.location=(x,-z,y);o.rotation_euler=(mathutils.Vector((a,-c,b))-o.location).to_track_quat('-Z','Y').to_euler();S.camera=o
    S.render.filepath=os.path.abspath(f'{out}_{i}.png');bpy.ops.render.render(write_still=True)
