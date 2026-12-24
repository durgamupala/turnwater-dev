"""python shoot.py out=name [view=top|bridge|...] [w= h=] [crop=x0,x1,y0,y1 in 0..1 of the full picture] [spp=] -> r/name.png + depth"""
import sys; sys.path.insert(0,'/tmp/lab/out/c_models')
from L import *
A=dict(x.split('=') for x in sys.argv[1:]);bpy.ops.wm.open_mainfile(filepath=B+'r/'+A.get('blend','valley')+'.blend');sc=bpy.context.scene
world(A.get('hdr','alps_field/alps_field_2k.hdr'),float(A.get('sky',.55)),float(A.get('srot',0)))
s=bpy.data.lights.new('sun','SUN');s.energy=float(A.get('sun',7.5));s.color=[float(v) for v in A.get('sunc','1,.74,.47').split(',')];s.angle=.012;so=bpy.data.objects.new('sun',s);az,el=[math.radians(float(v)) for v in A.get('sd','-48,19').split(',')];'LAMPS' in bpy.data.collections and setattr(bpy.data.collections['LAMPS'],'hide_render',A.get('night')!='1')
d=Vector((math.sin(az)*math.cos(el),math.cos(az)*math.cos(el),math.sin(el)));so.rotation_euler=d.to_track_quat('Z','Y').to_euler();sc.collection.objects.link(so)
cam=camera();P=math.radians(float(A.get('pitch',36)));D=2600;T=Vector([float(v) for v in A.get('at','0,540,30').split(',')])
if 'eye' in A:
    ex=[float(v) for v in A['eye'].split(',')];cam.location=ex[:3];cam.rotation_euler=(math.pi/2+math.radians(ex[4]),0,math.radians(ex[3]));cam.data.lens_unit='FOV';cam.data.angle=math.radians(ex[5]);cam.data.clip_start=.3
else: cam.location=T+Vector((0,-math.cos(P),math.sin(P)))*D;cam.rotation_euler=(math.pi/2-P,0,0);cam.data.lens_unit='FOV';cam.data.angle=2*math.atan(float(A.get('span',800))/2/D);cam.data.clip_start=100
w,h=int(A.get('w',420)),int(A.get('h',600));cyc(w,h,int(A.get('spp',16)),B+'r/'+A['out'],0,100,float(A.get('thr',.05)));r=sc.render
if 'crop' in A: r.use_border=True;r.use_crop_to_border=True;r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=[float(v) for v in A['crop'].split(',')]
for c in A.get('hide','').split(','):
    if c in bpy.data.collections: bpy.data.collections[c].hide_render=True
if 'ortho' in A:   # x,y,z of the middle, yaw, pitch, width in metres: things that slide over a picture
    ox=[float(v) for v in A['ortho'].split(',')];cam.data.type='ORTHO';cam.data.sensor_fit='HORIZONTAL';cam.data.ortho_scale=ox[5];cam.rotation_euler=(math.pi/2+math.radians(ox[4]),0,math.radians(ox[3]));cam.location=Vector(ox[:3])-(cam.rotation_euler.to_matrix()@Vector((0,0,-1)))*float(A.get('dist',90));cam.data.clip_start=1
if A.get('oneship'):
    es=[o for o in bpy.data.collections['SHIPS'].objects if o.type=='EMPTY']
    for o in list(bpy.data.collections['SHIPS'].objects):
        if o!=es[0] and o.parent!=es[0]: bpy.data.objects.remove(o)
    es[0].location=(0,0,700);es[0].rotation_euler=(0,0,math.radians(float(A['oneship'])));es[0].scale=(1,1,1)
r.use_persistent_data=False;sc.view_layers[0].use_pass_z=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast';sc.view_settings.exposure=float(A.get('ex',0))
if A.get('exr'): r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='16'
else: r.image_settings.file_format='PNG'
import time;ns=lambda n:bpy.data.collections.get(n)
if A.get('agl'):
    ok,p,*_=sc.ray_cast(bpy.context.evaluated_depsgraph_get(),(ex[0],ex[1],400),(0,0,-1));print('GROUND',p[2]);cam.location.z=p[2]+float(A['agl'])
def go(out,crop=None):
    if crop: r.use_border=True;r.use_crop_to_border=True;r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=crop
    r.filepath=B+'r/'+out;t=time.time();bpy.ops.render.render(write_still=True);print('DONE',out,round(time.time()-t),flush=True)
def only(*keep):   # these alone against nothing, but still hidden where the world stands in front of them
    r.film_transparent=True
    for c in bpy.data.collections:
        for o in c.objects: o.is_holdout=c.name not in keep
if 'tiles' in A:   # tiles=cols,rows[,first] or a list of crops
    c_,r_=[int(v) for v in A['tiles'].split(',')]
    for j in range(r_):
        for i in range(c_):
            if not os.path.exists(B+f"r/{A['out']}_{i}_{j}.png"): go(f"{A['out']}_{i}_{j}",(i/c_,(i+1)/c_,1-(j+1)/r_,1-j/r_))
elif 'crops' in A:
    for q in A['crops'].split(';'): n,*v=q.split(',');go(A['out']+'_'+n,[float(a) for a in v])
elif 'layer' in A: only(*A['layer'].split(','));go(A['out'])
else: go(A['out'])
