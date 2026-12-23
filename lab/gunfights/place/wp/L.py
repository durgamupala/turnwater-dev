import bpy,math,random,os
import numpy as np
from mathutils import Vector,Matrix,Euler
B='/home/user/bk/wp/'
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(name,me,col=None):
    o=bpy.data.objects.new(name,me);(col or bpy.context.scene.collection).objects.link(o);return o
def coll(n):
    c=bpy.data.collections.new(n);bpy.context.scene.collection.children.link(c);return c
class MB:
    """mesh builder: numpy chunks with a material index"""
    def __init__(s): s.v=[];s.f=[];s.m=[];s.sm=[];s.n=0
    def add(s,v,f,m=0,smooth=False):
        v=np.asarray(v,float).reshape(-1,3);s.v.append(v)
        for q in f: s.f.append([i+s.n for i in q]);s.m.append(m);s.sm.append(smooth)
        s.n+=len(v)
    def box(s,c,sz,m=0,r=None,top=(1,1)):
        x,y,z=[k/2 for k in sz];tx,ty=top
        v=np.array([[-x,-y,-z],[x,-y,-z],[x,y,-z],[-x,y,-z],[-x*tx,-y*ty,z],[x*tx,-y*ty,z],[x*tx,y*ty,z],[-x*tx,y*ty,z]])
        if r is not None: v=v@np.array((Euler(r).to_matrix() if not isinstance(r,Matrix) else r).transposed())
        s.add(v+np.array(c),[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def cyl(s,a,b,r1,r2=None,n=10,m=0,cap=True,smooth=True):
        r2=r1 if r2 is None else r2;a=Vector(a);b=Vector(b);d=(b-a);
        if d.length<1e-6:return
        q=d.normalized().to_track_quat('Z','Y').to_matrix();v=[]
        for p,r in((a,r1),(b,r2)):
            for i in range(n):
                t=2*math.pi*i/n;v.append(p+q@Vector((math.cos(t)*r,math.sin(t)*r,0)))
        f=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)];s.add(v,f,m,smooth)
        if cap: s.add(v,[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))],m)
    def beam(s,a,b,w,m=0,h=None):
        a=Vector(a);b=Vector(b);d=b-a;s.box((a+b)/2,(w,h or w,d.length),m,d.normalized().to_track_quat('Z','Y').to_matrix())
    def tube(s,pts,r,m=0,n=6):
        for a,b in zip(pts[:-1],pts[1:]): s.cyl(a,b,r,r,n,m,cap=False)
    def cable(s,a,b,sag,r=.04,m=0,k=10,n=5):
        a=Vector(a);b=Vector(b);P=[a.lerp(b,i/k)-Vector((0,0,sag*4*(i/k)*(1-i/k))) for i in range(k+1)];s.tube(P,r,m,n)
    def lathe(s,prof,M=Matrix.Identity(4),n=24,m=0,smooth=True):
        v=[]
        for r,z in prof:
            for i in range(n):
                t=2*math.pi*i/n;v.append(M@Vector((r*math.cos(t),r*math.sin(t),z)))
        k=len(prof);s.add(v,[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(k-1) for i in range(n)],m,smooth)
    def ico(s,c,r,m=0,n=10,k=6,squash=1,half=False):
        pr=[(max(1e-3,r*math.sin(math.pi*(j/k)*(.5 if half else 1))),r*squash*math.cos(math.pi*(j/k)*(.5 if half else 1))) for j in range(k,-1,-1)]
        s.lathe(pr,Matrix.Translation(c),n,m)
    def rivets(s,a,b,step,r=.03,m=0,nrm=(0,0,1)):
        a=Vector(a);b=Vector(b);L=(b-a).length;k=max(1,int(L/step));q=Vector(nrm).to_track_quat('Z','Y').to_matrix()
        base=[q@Vector((math.cos(t)*r,math.sin(t)*r,0)) for t in (0,1.57,3.14,4.71)]+[q@Vector((0,0,r*.8))]
        for i in range(k+1):
            p=a.lerp(b,i/k);s.add([p+x for x in base],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],m)
    def mesh(s,name,mats,col=None,bevel=0):
        me=bpy.data.meshes.new(name);V=np.concatenate(s.v);me.from_pydata(V.tolist(),[],s.f)
        for m in mats: me.materials.append(m)
        me.polygons.foreach_set('material_index',s.m);me.polygons.foreach_set('use_smooth',s.sm);me.update()
        o=obj(name,me,col)
        if bevel:
            b=o.modifiers.new('b','BEVEL');b.width=bevel;b.segments=1;b.limit_method='ANGLE';b.angle_limit=.6
        return o
# ---------- materials
_img={}
def img(p,cs='sRGB'):
    k=(p,cs)
    if k not in _img: i=bpy.data.images.load(B+'ph/'+p,check_existing=False);i.colorspace_settings.name=cs;_img[k]=i
    return _img[k]
class N:
    def __init__(s,name):
        s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=[n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'][0]
    def n(s,t,**k):
        x=s.t.nodes.new(t)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def l(s,a,b): s.t.links.new(a,b)
    def coord(s,scale=1,obj=True):
        c=s.n('ShaderNodeTexCoord');mp=s.n('ShaderNodeMapping');s.l(c.outputs['Object' if obj else 'UV'],mp.inputs[0])
        sc=scale if hasattr(scale,'__len__') else (scale,)*3;mp.inputs['Scale'].default_value=sc;return mp.outputs[0]
    def noise(s,co,scale=1,detail=5,rough=.55,dist=0):
        x=s.n('ShaderNodeTexNoise');s.l(co,x.inputs['Vector']);x.inputs['Scale'].default_value=scale;x.inputs['Detail'].default_value=detail;x.inputs['Roughness'].default_value=rough;x.inputs['Distortion'].default_value=dist;return x.outputs[0]
    def ramp(s,f,a,b,A=0,Bv=1):
        x=s.n('ShaderNodeMapRange');s.l(f,x.inputs[0])
        for i,v in enumerate((a,b,A,Bv)): x.inputs[i+1].default_value=v
        return x.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('ShaderNodeMix');x.data_type='RGBA';x.blend_type=mode;x.clamp_result=True
        for v,i in((f,0),(a,6),(b,7)):
            if isinstance(v,bpy.types.NodeSocket): s.l(v,x.inputs[i])
            elif i==0: x.inputs[0].default_value=v
            else: x.inputs[i].default_value=tuple(v)+(1,) if len(v)==3 else v
        return x.outputs[2]
    def math(s,op,a,b=0):
        x=s.n('ShaderNodeMath');x.operation=op
        for i,v in enumerate((a,b)):
            if isinstance(v,bpy.types.NodeSocket): s.l(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    def tex(s,p,co,cs='sRGB',box=True):
        x=s.n('ShaderNodeTexImage');x.image=img(p,cs)
        if box: x.projection='BOX';x.projection_blend=.25
        s.l(co,x.inputs[0]);return x.outputs[0]
    def edge(s,r=.06,lo=.02,hi=.2):  # worn edges by bevel-normal difference
        g=s.n('ShaderNodeNewGeometry');bv=s.n('ShaderNodeBevel');bv.samples=4;bv.inputs[0].default_value=r
        d=s.n('ShaderNodeVectorMath');d.operation='DOT_PRODUCT';s.l(g.outputs['Normal'],d.inputs[0]);s.l(bv.outputs[0],d.inputs[1])
        return s.ramp(s.math('SUBTRACT',1,d.outputs['Value']),lo,hi)
    def ao(s,dist=1):
        a=s.n('ShaderNodeAmbientOcclusion');a.samples=4;a.inputs['Distance'].default_value=dist;return a.outputs['AO']
    def bump(s,h,dist=.05,st=1,nrm=None):
        x=s.n('ShaderNodeBump');x.inputs['Distance'].default_value=dist;x.inputs['Strength'].default_value=st;s.l(h,x.inputs['Height'])
        if nrm: s.l(nrm,x.inputs['Normal'])
        return x.outputs[0]
    def set(s,**k):
        for a,v in k.items():
            i=s.b.inputs[a.replace('_',' ')]
            if isinstance(v,bpy.types.NodeSocket): s.l(v,i)
            else: i.default_value=tuple(v)+(1,) if hasattr(v,'__len__') and len(v)==3 and i.type=='RGBA' else v
        return s.m
def ph(name,t,size=2,tint=None,sat=1,val=1,dirt=.5,rough=None,bump=.04,metal=0,grime=(.03,.025,.02),wear=None,edge_r=.05,big=.08):
    """Poly Haven surface, box projected in object space, plus large-scale grime, AO dirt and worn edges"""
    m=N(name);co=m.coord(1/size);c=m.tex(t+'/diff.jpg',co)
    h=m.n('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val;m.l(c,h.inputs['Color']);c=h.outputs[0]
    if tint: c=m.mix(1,c,tint,'MULTIPLY')
    w=m.coord(1);nb=m.noise(w,big,6,.6);st=m.noise(m.coord((big*8,big*8,big*.7)),1,6,.65)
    g=m.math('MULTIPLY',m.ramp(m.math('MULTIPLY',nb,st),.2,.42),dirt);c=m.mix(g,c,grime)
    if edge_r and wear: c=m.mix(m.math('MULTIPLY',m.edge(edge_r),m.ramp(m.noise(w,3),.35,.6)),c,wear)
    r=m.tex(t+'/rough.jpg',co,'Non-Color')
    if rough: r=m.math('MULTIPLY',r,rough)
    m.set(Base_Color=c,Roughness=r,Metallic=metal,Normal=m.bump(m.tex(t+'/disp.jpg',co,'Non-Color'),bump*size,1));return m.m
def emit(name,rgb,st):
    m=N(name);m.set(Base_Color=(0,0,0),Emission_Color=rgb,Emission_Strength=st);return m.m
def paint(name,rgb,rough=.5,metal=.7,wear=(.35,.3,.26),rust=(.12,.045,.018),er=.04,scale=1):
    """painted iron with chips, rust runs, soot"""
    m=N(name);w=m.coord(scale);n=m.noise(w,1.3,8,.65);st=m.noise(m.coord((3*scale,3*scale,.25*scale)),1,6,.6)
    c=m.mix(m.ramp(n,.45,.7,0,.6),rgb,tuple(x*.35 for x in rgb));c=m.mix(m.ramp(st,.52,.74,0,.85),c,rust)
    e=m.math('MULTIPLY',m.edge(er),m.ramp(m.noise(w,6),.4,.55));c=m.mix(e,c,wear)
    m.set(Base_Color=c,Metallic=metal,Roughness=m.ramp(n,.3,.7,rough-.12,rough+.22),Normal=m.bump(m.noise(w,14,4),.01,.5));return m.m
def look(o,loc,at,lens,roll=0):
    o.location=loc;q=(Vector(at)-Vector(loc)).to_track_quat('-Z','Y');o.rotation_euler=(q@Euler((0,0,math.radians(roll))).to_quaternion()).to_euler();o.data.lens=lens
def world(h,st=1,rot=0):
    w=bpy.data.worlds.new('w');bpy.context.scene.world=w;w.use_nodes=True;nt=w.node_tree;e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(B+'ph/'+h)
    mp=nt.nodes.new('ShaderNodeMapping');tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Generated'],mp.inputs[0]);mp.inputs['Rotation'].default_value[2]=math.radians(rot)
    nt.links.new(mp.outputs[0],e.inputs[0]);nt.links.new(e.outputs[0],nt.nodes['Background'].inputs[0]);nt.nodes['Background'].inputs[1].default_value=st;return w
def cyc(w,h,spp,out,seed=0,scale=100,thr=.03):
    sc=bpy.context.scene;sc.render.engine='CYCLES';c=sc.cycles;c.samples=spp;c.use_adaptive_sampling=True;c.adaptive_threshold=thr;c.use_denoising=True;c.seed=seed
    c.max_bounces=5;c.diffuse_bounces=2;c.glossy_bounces=2;c.transmission_bounces=2;c.volume_bounces=1;c.transparent_max_bounces=12;c.sample_clamp_indirect=4;c.caustics_reflective=False;c.caustics_refractive=False
    sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.resolution_percentage=scale;sc.render.filepath=out;sc.render.threads_mode='FIXED';sc.render.threads=4;sc.render.use_persistent_data=False
def camera(lens=35):
    c=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));bpy.context.scene.collection.objects.link(c);bpy.context.scene.camera=c;c.data.clip_end=5000;c.data.sensor_fit='VERTICAL';return c
def append(path,name,kind='collections'):
    with bpy.data.libraries.load(path,link=False) as (a,b): setattr(b,kind,[name])
    return getattr(b,kind)[0]
