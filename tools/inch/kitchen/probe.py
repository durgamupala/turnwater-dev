# what a thing in the middle of the room sees: 360 degree picture for shine and for the light on loose things. probe.py X.blend OUT hour
import bpy,sys,os,math
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]));sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import light;light.setup(sys.argv[3]);S=bpy.context.scene
for o in bpy.data.objects:
    if o.type=='LIGHT' and o.data.type in('SUN','POINT'): o.visible_camera=False
for n in('shell','cup','bowl1','bowl2','bowl3','bowl4','bread','board','knife','slice1','slice2','plate','lamp','lamp_glass','lamp_flame'): bpy.data.objects[n].hide_render=True
c=bpy.data.cameras.new('c');c.type='PANO';c.panorama_type='EQUIRECTANGULAR';o=bpy.data.objects.new('c',c);S.collection.objects.link(o);o.location=(12.4,-10.3,1.45);o.rotation_euler=(math.pi/2,0,0);S.camera=o
S.render.resolution_x=256;S.render.resolution_y=128;S.cycles.samples=128;S.cycles.use_denoising=True;S.view_settings.view_transform='Raw';S.view_settings.look='None';S.render.image_settings.file_format='HDR';S.render.filepath=os.path.abspath(sys.argv[2]);bpy.ops.render.render(write_still=True)
import numpy as np   # three.js has +x in the middle, Cycles what the camera looks at (-z)
i=bpy.data.images.load(S.render.filepath,check_existing=False);w,h=i.size;a=np.empty(w*h*4,'f4');i.pixels.foreach_get(a);a=np.roll(a.reshape(h,w,4),-w//4,1);i.pixels.foreach_set(a.ravel());i.filepath_raw=S.render.filepath;i.file_format='HDR';i.save();print('PROBE',a[...,:3].mean((0,1)))
