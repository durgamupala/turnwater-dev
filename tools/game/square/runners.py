# our own men running ahead of you, seen from behind and above: three men, a stride of 12 pictures and a fall of 12 each, path-traced alone on clear film. args: out folder, scale, samples, [men], [frames]
import sys,os;sys.path.insert(0,'/tmp/lab/out/men')
from look import *
from mocap import take
OUT,q,spp=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]);WHO=sys.argv[4].split(',') if len(sys.argv)>4 else ['a','b','c'];FR=[int(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else range(24);os.makedirs(OUT,exist_ok=True)
arm,acts=load();O=bpy.data.objects;sc=bpy.context.scene;src=[o for o in O if o!=arm]
port=fixed(arm,acts,'Advance_Ready',[6])[0]
def far(a,b): return sum(1-abs(x[1].dot(y[1])) for x,y,p in zip(a,b,arm.pose.bones) if p.name.startswith(('thigh','calf','foot','pelvis')))
def stride(nm,t0,n=12):
    T=np.arange(.45,1.0,1/60);Q=take(arm,'cmu_motion',nm,[t0]+[t0+x for x in T]);L=float(T[int(np.argmin([far(Q[0],x) for x in Q[1:]]))]);print(nm,'stride',L);R=[]
    P=take(arm,'cmu_motion',nm,[t0+L*i/n for i in range(n)],port);E=take(arm,'cmu_motion',nm,[t0+L],port)[0]
    for i in range(n):
        k=i/n;o=[]
        for (l,r,s_),a,b in zip(P[i],P[0],E):
            d=(a[1]@b[1].inverted()).normalized();d=d if d.w>=0 else -d;o.append((l+(a[0]-b[0])*k,Quaternion().slerp(d,k)@r,s_))
        R.append(o)
    return R
RUN={'a':stride('Sprint_Loop_cmu09_01',.12),'b':stride('Jog_Loop_cmu16_35',.12),'c':stride('Sprint_Loop_cmu09_01',.12)};FALL=fixed(arm,acts,'Fall_Fwd',list(np.linspace(2,29,12)))
arm.animation_data_clear();apply(arm,[(Vector(),Quaternion(),Vector((1,1,1))) for _ in arm.pose.bones]);C={}
for n,kind,seed in (('a','pack',31),('b','roll',32),('c','bag',34)):
    if n not in WHO: continue
    a=arm.copy();a.data=arm.data.copy();c=bpy.data.collections.new('R_'+n);sc.collection.children.link(c);c.objects.link(a);L=soldier(a,kind,seed);L.append(new_rifle(a,0))
    for o in L:
        for u in list(o.users_collection): u.objects.unlink(o)
        c.objects.link(o);o.parent=a
    bake(a,RUN[n]+FALL);C[n]=(c,a,L)
for o in src+[arm]: o.hide_render=True
def bounds(L):
    dg=bpy.context.evaluated_depsgraph_get();P=[]
    for o in L:
        if o.type=='MESH': e=o.evaluated_get(dg);P+=[(e.matrix_world@v.co)[:] for v in list(e.data.vertices)[::31]]
    P=np.array(P);return P.min(0),P.max(0),P.mean(0)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam
f0,_,_a=list(C.values())[0];sc.frame_set(1);lo,hi,mid=bounds(_a);print('bounds',lo.round(2),hi.round(2));BACK=float(os.environ.get('BACK','1'))
gx,gy,gz=mid[0],mid[1],lo[2];aim=Vector((gx,gy,gz+.92));cam.location=(gx,gy+BACK*10.4,gz+4.3);cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens_unit='FOV';cam.data.sensor_fit='VERTICAL';cam.data.angle=2*math.atan(1.22/(aim-cam.location).length)
def area(p,at,size,col,e):
    d=bpy.data.lights.new('a','AREA');d.size=size;d.color=col;d.energy=e;o=bpy.data.objects.new('a',d);o.location=p;o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
for l in [o for o in O if o.type=='LIGHT']: l.hide_render=True
g=Vector((gx,gy,gz));area(g+Vector((-5,BACK*9,7)),aim,6,(.80,.86,1),700);area(g+Vector((7,-BACK*6,4)),aim,3,(1,.60,.28),1500);area(g+Vector((-7,-BACK*7,3)),aim,3,(1,.66,.36),700)
w=sc.world or bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.30,.30,.34,1);bg.inputs[1].default_value=.35
gm=bpy.data.meshes.new('fl');gm.from_pydata([(gx-9,gy-9,gz),(gx+9,gy-9,gz),(gx+9,gy+9,gz),(gx-9,gy+9,gz)],[],[(0,1,2,3)]);go=bpy.data.objects.new('fl',gm);sc.collection.objects.link(go);go.visible_camera=False;m_,nt,b=nodes('fl');b.inputs['Base Color'].default_value=(.30,.21,.12,1);b.inputs['Roughness'].default_value=.95;gm.materials.append(m_)
r=sc.render;r.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=spp;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;r.film_transparent=True;r.resolution_x=int(320*q);r.resolution_y=int(384*q);r.resolution_percentage=100;r.use_persistent_data=True;sc.view_settings.view_transform='Raw';r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16'
import time
for n,(c,a,L) in C.items():
    for k,(c2,_,_) in C.items(): c2.hide_render=k!=n
    for f in FR:
        t=time.time();sc.frame_set(f+1);sc.cycles.seed=f;r.filepath=f'{OUT}/{n}{f:02d}.exr'
        if os.path.exists(r.filepath): continue
        bpy.ops.render.render(write_still=True);print(n,f,round(time.time()-t,1),flush=True)
