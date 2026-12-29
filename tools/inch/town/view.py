# view.py TOWN.blend OUT.npz window|door|tele px spp : what is seen from the kitchen in the morning, all round as far as window or door allow, with the haze of the distance.
# The game lays this picture on a few plain walls and the ground (places/kitchen_view.ts), so it moves rightly when you move
import bpy,sys,os,math,mathutils,numpy as np
bl,out,what,px,spp=sys.argv[1],os.path.abspath(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]);POST=os.environ.get('POST')
if not POST: bpy.ops.wm.open_mainfile(filepath=os.path.abspath(bl))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));
if not POST: import townlight;townlight.setup('morning')
if what!='door' and not POST: import garden;garden.build()
V=dict(window=dict(eye=(12.4,1.9,12.7),yaw=0,lon=85,lat=(-50,45),h=.5),door=dict(eye=(12.8,1.9,7.35),yaw=180,lon=85,lat=(-50,45),h=.5),tele=dict(eye=(12.4,1.9,12.7),yaw=2.13,lon=12,lat=(-5,13),h=.75))[what]
S=bpy.context.scene;S.render.resolution_x=px;S.render.resolution_y=int(px*V['h']);S.cycles.samples=spp;S.cycles.use_denoising=True;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.03;c=bpy.data.cameras.new('c');c.type='PANO';c.panorama_type='EQUIRECTANGULAR';c.latitude_min,c.latitude_max=[math.radians(a) for a in V['lat']];c.longitude_min,c.longitude_max=-math.radians(V['lon']),math.radians(V['lon']);c.clip_start=.05;c.clip_end=4000
o=bpy.data.objects.new('c',c);S.collection.objects.link(o);x,y,z=V['eye'];o.location=(x,-z,y);a=math.radians(V['yaw']);o.rotation_euler=mathutils.Vector((math.sin(a),-math.cos(a),0)).to_track_quat('-Z','Y').to_euler();S.camera=o
S.view_layers[0].use_pass_z=True;S.view_layers[0].cycles.denoising_store_passes=False;S.render.image_settings.media_type='MULTI_LAYER_IMAGE';S.render.image_settings.file_format='OPEN_EXR_MULTILAYER';S.render.image_settings.color_depth='16';S.render.filepath=out+'.exr'
if not POST: bpy.ops.render.render(write_still=True)
import OpenEXR
k={n:v.pixels for p in OpenEXR.File(out+".exr").parts for n,v in p.channels.items()};print({n:v.shape for n,v in k.items()});im=next(v for n,v in k.items() if 'Combined' in n and v.ndim==3)[...,:3].astype('f4');d=next(v for n,v in k.items() if 'Depth' in n or n.endswith('.Z')).astype('f4');d=d if d.ndim==2 else d[...,0]
sky=d>3500;h=np.median(im[sky&(np.linspace(1,0,len(im))[:,None]*np.ones(im.shape[1])<.62)],0) if sky.any() else np.array([.5,.6,.7]);t=np.where(sky,1,np.exp(-d/2300))[...,None];im=im*t+h*np.array([.92,.97,1.05])*.85*(1-t)
np.savez_compressed(out,im=im.astype('f2'),**{a:np.array(b) for a,b in V.items()});e=float(os.environ.get('EV',1));q=im*e;q=(q*(2.51*q+.03))/(q*(2.43*q+.59)+.14)
from PIL import Image;Image.fromarray((np.clip(q,0,1)**(1/2.2)*255).astype('u1')).save(out[:-4]+'.jpg' if out.endswith('.npz') else out+'.jpg')
