# their line, man by man: every pose of game/public/battle/foe.json (vat3.py made them) path-traced from the front, plus the three runs from the side and from behind. Run like runners.py. args: out folder, man (a | b), cell width, samples, degrees from above, [indices]
import sys,os,json,time;sys.path.insert(0,'/tmp/lab/out/men')
import look
_w=look.wool;look.wool=lambda rgb,name='wool':_w((.095,.016,.014) if name=='trousers' else rgb,name)
from look import *
from mocap import take
OUT,WHO,CW,spp,EL=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),float(sys.argv[5]);os.makedirs(OUT,exist_ok=True)
C=json.load(open('/tmp/lab/c_art/game/public/battle/foe.json'))['clips'];order=sorted(C,key=lambda c:C[c][0]);cells=[(c,i,0) for c in order for i in range(C[c][1])]+[(c,i,v) for v in (90,180) for c in ('Run','Dash','Jog') for i in range(C[c][1])]
FR=eval(sys.argv[6]) if len(sys.argv)>6 else range(len(cells));need={cells[f][0] for f in FR}
arm,acts=load();O=bpy.data.objects;sc=bpy.context.scene;src=[o for o in O if o!=arm]
# the same frames as in vat3.py
CL=[('Advance_Ready',.8,24.8),('Aim_Stand',.8,24.8),('Fire',.8,12),('Aim_Kneel',.8,24.8),('Reload_Stand',.8,41),('Hit_Stagger',.8,29),('Fall_Back',.8,31.5),('Fall_Fwd',.8,29),('Fall_Side',.8,29),('Shout_Wave',.8,41)]
MO=[('Run','cmu_motion','Sprint_Loop_cmu09_01',.12,1,1),('Dash','cmu_motion','Sprint_Loop_cmu09_02',.12,1,1),('Jog','cmu_motion','Jog_Loop_cmu16_35',.12,1,1),('Sneak','cmu_motion','Crouch_Walk_Loop_cmu77_29',2.2,1,1),('Blown','combat','Fall',.04,0,0),('Get_Up','combat','GetUp',.04,0,0),('Roll','game_motion_fit','Roll',.04,0,0),('Reel','combat','Stagger',.04,0,0)]
arm.animation_data_create();FX={}
for c,a,b in CL:
    if c in need or c in('Advance_Ready','Aim_Stand'): n=C[c][1];fs=np.linspace(a,b,n+1)[:-1] if c in('Advance_Ready','Aim_Stand','Aim_Kneel') else np.linspace(a,b,n);FX[c]=fixed(arm,acts,c,list(fs))
if 'Fire' in FX: FX['Fire'][0]=FX['Fire'][1]
port=fixed(arm,acts,'Advance_Ready',[6])[0]
for c,f,nm,t0,up,lp in MO:
    if c not in need: continue
    n,L=C[c][1:];ts=[t0+L*i/n for i in range(n)] if lp else list(np.linspace(t0,t0+L,n));P=take(arm,f,nm,ts,port if up else None)
    if lp:
        E=take(arm,f,nm,[t0+L],port if up else None)[0];R=[]
        for i in range(n):
            k=i/n;o=[]
            for (l,q,s_),a,b in zip(P[i],P[0],E): d=(a[1]@b[1].inverted()).normalized();d=d if d.w>=0 else -d;o.append((l+(a[0]-b[0])*k,Quaternion().slerp(d,k)@q,s_))
            R.append(o)
        P=R
    FX[c]=P
arm.animation_data_clear();body=O['A_lod1'];body.hide_viewport=False;body.hide_set(False)
def pts():
    e=body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.data;a=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',a);M=np.array(e.matrix_world,'f4');return a.reshape(-1,3)@M[:3,:3].T+M[:3,3]
def facing(): v=arm.matrix_world.to_3x3()@(arm.pose.bones['thigh_l'].head-arm.pose.bones['thigh_r'].head);return np.array((v.x,v.y))
apply(arm,FX['Aim_Stand'][0]);q=pts();ft=q[q[:,2]<q[:,2].min()+.25];base=Vector((ft[:,0].mean(),ft[:,1].mean(),q[:,2].min()));g=0
for p in FX['Advance_Ready']: apply(arm,p);g=g+facing()
AT={}
for c in need:
    ps=[];h=0
    for p in FX[c]: apply(arm,p);ps.append(pts()-np.array(base));h=h+facing()
    mo=c in [m[0] for m in MO];lo=[p[:,2].min() for p in ps];run=c in('Run','Dash','Jog','Sneak');an=math.atan2(h[1],h[0])-math.atan2(g[1],g[0]) if run else 0;l20=np.percentile(lo,20);AT[c]=[]
    for p,l in zip(ps,lo):
        M=Matrix.Rotation(-an,4,'Z');dz=(l20 if c in('Run','Dash','Jog') else l) if mo else 0;dx=dy=0
        if run: b=(p@np.array(M.to_3x3()).T);b=b[(b[:,2]-dz>.85)&(b[:,2]-dz<1.15)];dx,dy=b[:,0].mean(),b[:,1].mean()
        AT[c].append(Matrix.Translation((-dx,-dy,-dz))@M@Matrix.Translation(-base))
apply(arm,[(Vector(),Quaternion(),Vector((1,1,1))) for _ in arm.pose.bones]);a=arm.copy();a.data=arm.data.copy();sc.collection.objects.link(a);W0=arm.matrix_world.copy()
kind,seed,coat=dict(a=('roll',41,(.25,.012,.013)),b=('bag',44,(.20,.012,.014)))[WHO];L=soldier(a,kind,seed,coat);L.append(new_rifle(a,0))
for o in L: o.parent=a
for o in src+[arm]: o.hide_render=True
aim=Vector((0,0,.92));e=math.radians(EL);D=26.;cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));sc.collection.objects.link(cam);sc.camera=cam;cam.location=aim+Vector((0,-math.cos(e)*D,math.sin(e)*D));cam.rotation_euler=(aim-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens_unit='FOV';cam.data.sensor_fit='VERTICAL';cam.data.angle=2*math.atan(1.22/D)
def area(p,size,col,en):
    d=bpy.data.lights.new('a','AREA');d.size=size;d.color=col;d.energy=en;o=bpy.data.objects.new('a',d);o.location=p;o.rotation_euler=(aim-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
for l in [o for o in O if o.type=='LIGHT']: l.hide_render=True
area((-5,-9,7),6,(.80,.86,1),900);area((7,6,4),3,(1,.60,.28),1700);area((-7,7,3),3,(1,.66,.36),900)
w=sc.world or bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;bg=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground');bg.inputs[0].default_value=(.36,.33,.32,1);bg.inputs[1].default_value=.5
gm=bpy.data.meshes.new('fl');gm.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]);go=O.new('fl',gm);sc.collection.objects.link(go);go.visible_camera=False;m_,nt,b=nodes('fl');b.inputs['Base Color'].default_value=(.30,.21,.12,1);b.inputs['Roughness'].default_value=.95;gm.materials.append(m_)
r=sc.render;r.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=spp;sc.cycles.use_denoising=True;sc.cycles.max_bounces=4;r.film_transparent=True;r.resolution_x=CW;r.resolution_y=CW*6//5;r.resolution_percentage=100;r.use_persistent_data=True;sc.view_settings.view_transform='Raw';r.image_settings.file_format='OPEN_EXR';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='16'
t=time.time()
for f in FR:
    r.filepath=f'{OUT}/{WHO}{f:03d}.exr'
    if os.path.exists(r.filepath): continue
    c,i,v=cells[f];a.matrix_world=Matrix.Rotation(math.radians(v),4,'Z')@AT[c][i]@W0;apply(a,FX[c][i]);bpy.ops.render.render(write_still=True)
    if f%20==0: print(WHO,f,c,round(time.time()-t,1),flush=True)
