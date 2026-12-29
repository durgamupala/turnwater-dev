# moon.py OUTDIR : the small moon, 60 m across, with the hospital on it: a row of white houses along its shoulder, a landing stage and one ferry. One picture with its evening light in it
import bpy,sys,os,math,mathutils,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from ground import fbm
OUT=os.path.abspath(sys.argv[1]);os.makedirs(OUT,exist_ok=True);W='/home/user/w';bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;R=30.;rg=np.random.RandomState(12)
n,m=288,144;lon=np.linspace(0,2*np.pi,n+1);lat=np.linspace(-np.pi/2,np.pi/2,m+1);LO,LA=np.meshgrid(lon,lat);P=np.stack([np.cos(LA)*np.sin(LO),np.sin(LA),np.cos(LA)*np.cos(LO)],-1)   # x,y up,z to the town
h=np.zeros(LO.shape);cr=[]
for i in range(420):
    c=rg.normal(size=3);c/=np.linalg.norm(c);r=min(.36,.022/(rg.rand()**.62+.02));cr.append((c,r))
def relief(P):
    h=np.zeros(P.shape[:-1])
    for c,r in cr: d=np.arccos(np.clip(P@c,-1,1))/r;h+=r*(np.where(d<1,(d*d-1)*.20,0)+.075*np.exp(-((d-1)/.22)**2))
    x,y,z=[P[...,i]*4+9 for i in range(3)];h+=.03*(fbm(x+z*.7,y+z*.5,1.0,5,5)-.5)+.016*(fbm(x*3+z*2,y*3-z*2,1.0,4,6)-.5);return h
shoulder=lambda a:np.array([math.sin(a)*math.cos(.62),math.sin(.62),math.cos(a)*math.cos(.62)])   # where the row stands
flat=np.max([np.clip(1.6-np.arccos(np.clip(P@shoulder(a),-1,1))/.075,0,1) for a in np.linspace(-.8,.75,24)],0);lev=.012;H=relief(P);h=H*(1-flat)+lev*flat;V=P*(R*.985*(1+h))[...,None]
def mesh(name,V,F,uv,mat,smooth=True):
    me=bpy.data.meshes.new(name);V=np.asarray(V);me.from_pydata(np.stack([V[:,0],-V[:,2],V[:,1]],1).tolist(),[],F);me.materials.append(mat);u=me.uv_layers.new(name='UVMap')
    if uv is not None: u.data.foreach_set('uv',np.asarray(uv,'f4').ravel())
    me.polygons.foreach_set('use_smooth',[smooth]*len(F));me.update();o=bpy.data.objects.new(name,me);S.collection.objects.link(o);return o
def mat(name,col=None,tint=(1,1,1),size=1,emit=None,nor=None):
    q=bpy.data.materials.new(name);q.use_nodes=True;t=q.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.95;b.inputs['Base Color'].default_value=(*tint,1)
    if col:
        c=t.nodes.new('ShaderNodeTexCoord');k=t.nodes.new('ShaderNodeMapping');k.inputs['Scale'].default_value=(1/size,)*3;i=t.nodes.new('ShaderNodeTexImage');i.projection='BOX';i.projection_blend=.3;i.image=bpy.data.images.load(f'{W}/ph/tex/{col}_col.jpg');x=t.nodes.new('ShaderNodeMix');x.data_type='RGBA';x.blend_type='MULTIPLY';x.inputs[0].default_value=1;x.inputs[7].default_value=(*tint,1);t.links.new(c.outputs['Object'],k.inputs[0]);t.links.new(k.outputs[0],i.inputs[0]);H=t.nodes.new('ShaderNodeHueSaturation');H.inputs['Saturation'].default_value=.18;H.inputs['Value'].default_value=1.5;t.links.new(i.outputs[0],H.inputs['Color']);t.links.new(H.outputs[0],x.inputs[6]);t.links.new(x.outputs[2],b.inputs['Base Color'])
        bw=t.nodes.new('ShaderNodeBump');bw.inputs[0].default_value=.6;bw.inputs[1].default_value=.35;t.links.new(i.outputs[0],bw.inputs['Height']);t.links.new(bw.outputs[0],b.inputs['Normal'])
    if emit: b.inputs['Emission Color'].default_value=(*emit,1);b.inputs['Emission Strength'].default_value=2.5
    return q
F=[[j*(n+1)+i,j*(n+1)+i+1,(j+1)*(n+1)+i+1,(j+1)*(n+1)+i] for j in range(m) for i in range(n)];uv=[(i/n,j/m*.8+.2) for f in F for i,j in [(q%(n+1),q//(n+1)) for q in f]]
ball=mesh('moon',V.reshape(-1,3),F,uv,mat('m','moon_01',(.95,.93,.9),7))
wall=mat('w',tint=(.72,.72,.7));roof=mat('r',tint=(.16,.18,.2));lit=mat('l',tint=(.1,.1,.1),emit=(1,.96,.88));dark=mat('d',tint=(.06,.06,.06));lights=[]
Q={wall:([],[]),roof:([],[]),lit:([],[]),dark:([],[])}
def box(fr,x0,x1,y0,y1,z0,z1,mt,gable=0):
    V,F=Q[mt];b=len(V);c=[(x,y,z) for y in(y0,y1) for x,z in((x0,z0),(x1,z0),(x1,z1),(x0,z1))];V+=[fr(*q) for q in c];F+=[[b+i for i in f] for f in((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))]
def frame(a,along=0,up=.62):
    N=np.array([math.sin(a)*math.cos(up),math.sin(up),math.cos(a)*math.cos(up)]);T=np.array([math.cos(a),0,-math.sin(a)]);B=np.cross(T,N);o=N*R*.985*(1+lev);return lambda x,y,z:(o+T*x+N*y+B*z).tolist()   # x along the row, y away from the moon, z down its side to the town
for k,a in enumerate(np.linspace(-.72,.60,9)):
    f=frame(a);big=k==4;w=1.15 if not big else 1.35;hh=1.15 if not big else 1.9;box(f,-w,w,-.4,hh,-.55,.55,wall)
    V_,F_=Q[roof];b=len(V_);V_+=[f(*q) for q in((-w-.1,hh,-.68),(w+.1,hh,-.68),(w+.1,hh,.68),(-w-.1,hh,.68),(-w-.1,hh+.55,0),(w+.1,hh+.55,0))];F_+=[[b+0,b+3,b+2,b+1],[b+0,b+1,b+5,b+4],[b+2,b+3,b+4,b+5],[b+1,b+2,b+5],[b+3,b+0,b+4]]
    for r in range(2 if not big else 3):
        for i in range(5 if not big else 6): x=-w+.25+(2*w-.5)*i/(4 if not big else 5);box(f,x-.08,x+.08,.22+r*.52,.55+r*.52,.55,.565,lit)
    for i in(-1,0,1): lights.append(f(i*w*.62,.45,.62))
    if big: box(f,-.09,.09,hh+.4,hh+1.5,-.09,.09,dark);lights.append(f(0,hh+1.6,0))
    if k<8: g=frame(a+.0825);box(g,-1.3,1.3,-.3,.32,-.18,.18,wall);lights.append(g(0,.5,.3))
f=frame(.78);box(f,-1.2,1.2,-.4,.18,-.8,.8,dark);[box(f,x-.04,x+.04,0,1.3,z-.04,z+.04,dark) for x in(-1.1,1.1) for z in(-.7,.7)];lights+= [f(-1.1,1.4,.7),f(1.1,1.4,.7)]
# a ferry at the stage: a hull like a river boat's under a long gas bag
V_,F_=Q[wall];b=len(V_);N=14;K=10
for i in range(N+1):
    t=i/N;r=.95*math.sqrt(max(0,1-(2*t-1)**2))*(1-.15*t)
    for j in range(K): q=2*math.pi*j/K;V_.append(f(-3.1+6.2*t+.6,4.0+r*math.sin(q),r*math.cos(q)))
F_+=[[b+i*K+j,b+(i+1)*K+j,b+(i+1)*K+(j+1)%K,b+i*K+(j+1)%K] for i in range(N) for j in range(K)]
box(f,-.9,2.1,2.0,2.7,-.42,.42,dark);[box(f,x-.02,x+.02,2.7,3.2,z-.02,z+.02,dark) for x in(-.7,.6,1.9) for z in(-.35,.35)];[box(f,-.6+i*.5,-.35+i*.5,2.25,2.5,.42,.43,lit) for i in range(5)];lights+=[f(-1,2.4,0),f(2.2,2.4,0)]
O=[]
for mt,(V_,F_) in Q.items(): O.append(mesh('h_'+mt.name,V_,F_,None,mt,False))
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in O];bpy.context.view_layer.objects.active=O[0];bpy.ops.object.join();ho=O[0];ho.name='hospital';bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.uv.smart_project(island_margin=.004);bpy.ops.object.mode_set(mode='OBJECT')
u=ho.data.uv_layers[0].data;a=np.empty(len(u)*2,'f4');u.foreach_get('uv',a);a=a.reshape(-1,2);a[:,1]*=.19;u.foreach_set('uv',a.ravel())
S.render.engine='CYCLES';S.cycles.samples=20;S.cycles.device='CPU';w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.15,.28,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.1
l=bpy.data.lights.new('s','SUN');l.energy=2.6;l.color=(1,.72,.5);l.angle=.01;o=bpy.data.objects.new('s',l);o.rotation_euler=mathutils.Vector((.95,-.5,-.52)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
for p in lights[::2]: l=bpy.data.lights.new('p','POINT');l.energy=26;l.color=(1,.95,.85);l.shadow_soft_size=.05;q=bpy.data.objects.new('p',l);q.location=(p[0],-p[2],p[1]);S.collection.objects.link(q)
PX=2048;im=bpy.data.images.new('b',PX,PX,float_buffer=True,alpha=True);im.colorspace_settings.name='Non-Color';im.generated_color=(0,0,0,0)
for q in bpy.data.materials: t=q.node_tree;k=t.nodes.new('ShaderNodeTexImage');k.image=im;t.nodes.active=k
S.render.bake.use_pass_direct=True;bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in(ball,ho)];bpy.context.view_layer.objects.active=ball;bpy.ops.object.bake(type='COMBINED',margin=0,use_clear=True,pass_filter={'EMIT','DIRECT','INDIRECT','COLOR','DIFFUSE'})
a=np.empty(PX*PX*4,'f4');im.pixels.foreach_get(a);a=a.reshape(PX,PX,4);np.savez_compressed(OUT+'/moon.npz',im=a[...,:3].astype('f2'),m=a[...,3]>0)
bpy.ops.export_scene.gltf(filepath=OUT+'/moon_raw.glb',use_selection=True,export_yup=True,export_image_format='NONE',export_normals=False);import json;json.dump([[round(v,2) for v in p] for p in lights],open(OUT+'/moon_lights.json','w'));print('moon tris',sum(len(p.vertices)-2 for o in(ball,ho) for p in o.data.polygons),len(lights))
S.render.resolution_x=S.render.resolution_y=700;S.view_settings.view_transform='AgX';c=bpy.data.cameras.new('c');c.angle=.17;c.clip_end=2000;q=bpy.data.objects.new('c',c);q.location=(6.8,-438,-50);q.rotation_euler=(mathutils.Vector((0,0,0))-q.location).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(q);S.camera=q;S.cycles.samples=12;S.render.filepath=OUT+'/moon.png';S.view_settings.exposure=.8;bpy.ops.render.render(write_still=True)
