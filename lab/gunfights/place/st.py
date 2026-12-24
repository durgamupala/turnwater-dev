import bpy,bmesh,sys,math,random,json,os
import numpy as np
from mathutils import Matrix,Vector,noise as mn
B='/home/user/bk/';A=dict(a.split('=') for a in sys.argv[1:]);PI=math.pi;P=A.get('p','street')
R=random.Random(int(A.get('seed',5)))
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;O=bpy.data.objects
# game (x, y up, z forward) -> blender (x, -z, y). Screen right is -x
def W(x,y,z): return Vector((x,-z,y))
# ---------- materials
def img(n,m,srgb):
    import glob
    p=glob.glob(f'{B}tx/{n}_{m}_2k.*')
    if not p: return None
    i=bpy.data.images.load(p[0],check_existing=True);i.colorspace_settings.name='sRGB' if srgb else 'Non-Color';return i
class M:
    def __init__(s,name): s.m=bpy.data.materials.new(name);s.m.use_nodes=True;s.t=s.m.node_tree;s.b=s.t.nodes['Principled BSDF']
    def n(s,t,**k):
        x=s.t.nodes.new(t)
        for a,v in k.items(): setattr(x,a,v)
        return x
    def link(s,a,b): s.t.links.new(a,b)
    def pos(s,scale=1.,off=(0,0,0),swap=False):
        g=s.n('ShaderNodeNewGeometry');mp=s.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,)*3 if not hasattr(scale,'__len__') else scale;mp.inputs['Location'].default_value=off
        if swap: mp.inputs['Rotation'].default_value=(0,0,PI/2)
        s.link(g.outputs['Position'],mp.inputs[0]);return mp.outputs[0]
    def uv(s,scale=1.):
        u=s.n('ShaderNodeUVMap');mp=s.n('ShaderNodeMapping');mp.inputs['Scale'].default_value=(scale,)*3;s.link(u.outputs[0],mp.inputs[0]);return mp.outputs[0]
    def tex(s,n,m,co,srgb=False,box=True):
        i=img(n,m,srgb);x=s.n('ShaderNodeTexImage',image=i)
        if box: x.projection='BOX';x.projection_blend=.15
        s.link(co,x.inputs[0]);return x.outputs[0]
    def noise(s,co,sc,det=5,ro=.6):
        x=s.n('ShaderNodeTexNoise');x.inputs['Scale'].default_value=sc;x.inputs['Detail'].default_value=det;x.inputs['Roughness'].default_value=ro;s.link(co,x.inputs['Vector']);return x.outputs[0]
    def rng(s,v,a,b,c=0,d=1):
        x=s.n('ShaderNodeMapRange');s.link(v,x.inputs[0]);[setattr(x.inputs[i+1],'default_value',q) for i,q in enumerate((a,b,c,d))];return x.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        x=s.n('ShaderNodeMix',data_type='RGBA',blend_type=mode)
        for i,v in ((0,f),(6,a),(7,b)):
            if hasattr(v,'is_output'): s.link(v,x.inputs[i])
            else: x.inputs[i].default_value=v if i==0 else (*v,1)
        return x.outputs[2]
    def math(s,op,a,b):
        x=s.n('ShaderNodeMath',operation=op)
        for i,v in enumerate((a,b)):
            if hasattr(v,'is_output'): s.link(v,x.inputs[i])
            else: x.inputs[i].default_value=v
        return x.outputs[0]
    def bump(s,h,dist,st=1.,nrm=None):
        x=s.n('ShaderNodeBump');x.inputs['Distance'].default_value=dist;x.inputs['Strength'].default_value=st;s.link(h,x.inputs['Height'])
        if nrm: s.link(nrm,x.inputs['Normal'])
        return x.outputs[0]
    def set(s,**k):
        for a,v in k.items():
            i=s.b.inputs[a.replace('_',' ')]
            if hasattr(v,'is_output'): s.link(v,i)
            else: i.default_value=(*v,1) if hasattr(v,'__len__') and len(v)==3 else v
        return s.m
    def z(s): g=s.n('ShaderNodeNewGeometry');x=s.n('ShaderNodeSeparateXYZ');s.link(g.outputs['Position'],x.inputs[0]);return x.outputs[2]
def surf(name,t,size,tint=(1,1,1),dirt=.6,bump=.02,swap=False,rough=None,soot=0,uv=False):
    m=M(name);co=m.uv(1/size) if uv else m.pos(1/size,swap=swap);c=m.tex(t,'Diffuse',co,True,not uv);c=m.mix(1.,c,tint,'MULTIPLY');p=m.pos(1.)
    big=m.rng(m.noise(p,.55,5),.35,.7);c=m.mix(m.math('MULTIPLY',big,.45*dirt),c,(.10,.075,.05));z=m.z()
    # rain streaks and splashed mud near the ground
    st=m.noise(m.pos((3.5,3.5,.18)),1.,4);c=m.mix(m.math('MULTIPLY',m.rng(st,.52,.75),.5*dirt),c,(.07,.055,.04))
    low=m.rng(m.math('ADD',z,m.math('MULTIPLY',m.noise(p,1.7,4),1.6)),.7,2.2,.75*dirt,0);c=m.mix(low,c,(.09,.065,.042))
    r=m.tex(t,'Rough',co,False,not uv);h=m.tex(t,'Displacement',co,False,not uv);return m.set(Base_Color=c,Roughness=r if rough is None else rough,Normal=m.bump(h,bump),Specular_IOR_Level=.35)
def plain(name,c,rough=.7,metal=0.,var=.35,bump=0):
    m=M(name);p=m.pos(1.);col=m.mix(m.rng(m.noise(p,2.2,6),.35,.7),tuple(x*(1-var) for x in c),tuple(min(1,x*(1+var)) for x in c));return m.set(Base_Color=col,Roughness=rough,Metallic=metal,**({'Normal':m.bump(m.noise(p,30,3),bump)} if bump else {}))
MA={};SHADE=[]
PL=[('rough_plaster_broken',3.2,(1.05,.98,.88)),('damaged_plaster',3.4,(1.0,.93,.82)),('rough_plaster_broken',2.8,(1.25,1.2,1.12)),('worn_plaster_wall',3.6,(1.25,1.12,.92)),('damaged_plaster',4.2,(1.15,1.12,1.0)),('castle_brick_07',2.2,(.9,.85,.8))]
for i,(t,s,c) in enumerate(PL): MA[f'wall{i}']=surf(f'wall{i}',t,s,c)
MA['stone']=surf('stone','large_sandstone_blocks',2.6,(.95,.9,.82));MA['trim']=surf('trim','large_sandstone_blocks',6.,(1.05,1.0,.92),.8)
RF=[('clay_roof_tiles_02',2.4,(.75,.62,.55)),('roof_tiles_14',2.6,(1.1,.9,.75)),('clay_roof_tiles_03',2.2,(.7,.58,.52)),('roof_slates_02',3.,(.55,.56,.6))]
for i,(t,s,c) in enumerate(RF): MA[f'roof{i}']=surf(f'roof{i}',t,s,c,.7,.05,uv=True)
MA['wood']=surf('wood','weathered_planks',1.4,(.9,.72,.55),.4,.01);MA['pale']=surf('pale','brown_planks_09',1.6,(.8,.72,.6),.5,.008)
for i,c in enumerate([(.075,.14,.115),(.20,.055,.035),(.075,.115,.18),(.23,.18,.11)]): MA[f'paint{i}']=plain(f'paint{i}',c,.55)
g=M('pdoor');p=g.pos((1,1,.16));wd=g.tex('weathered_planks','Diffuse',g.pos(1/1.1),True);c=g.mix(.72,wd,(.17,.040,.028));c=g.mix(g.rng(g.noise(p,16,6,.7),.52,.68,0,.8),c,(.16,.105,.07));c=g.mix(g.rng(g.z(),.0,.9,.75,0),c,(.07,.05,.035));MA['pdoor']=g.set(Base_Color=c,Roughness=.7,Normal=g.bump(g.noise(p,22,5),.012,.8))
MA['frame']=plain('frame',(.42,.38,.31),.6);MA['iron']=plain('iron',(.035,.036,.04),.45,.7);MA['dark']=plain('dark',(.012,.012,.014),.9)
g=M('glass');g.set(Base_Color=(.015,.02,.025),Roughness=.06,Specular_IOR_Level=.8);MA['glass']=g.m
g=M('lit');g.set(Base_Color=(.1,.06,.03),Emission_Color=(1,.52,.18),Emission_Strength=2.2,Roughness=.2);MA['lit']=g.m
def leaded(name,em):
    g=M(name);p=g.n('ShaderNodeNewGeometry').outputs['Position'];sx=g.n('ShaderNodeSeparateXYZ');g.link(p,sx.inputs[0]);k=.17;u=g.math('DIVIDE',g.math('ADD',sx.outputs[0],g.math('MULTIPLY',sx.outputs[2],.62)),k);v=g.math('DIVIDE',g.math('SUBTRACT',sx.outputs[0],g.math('MULTIPLY',sx.outputs[2],.62)),k)
    e=g.math('MINIMUM',g.math('PINGPONG',u,.5),g.math('PINGPONG',v,.5));lead=g.math('LESS_THAN',e,.055);cx=g.n('ShaderNodeCombineXYZ');g.link(g.math('FLOOR',u,0),cx.inputs[0]);g.link(g.math('FLOOR',v,0),cx.inputs[1]);wn=g.n('ShaderNodeTexWhiteNoise',noise_dimensions='3D');g.link(cx.outputs[0],wn.inputs['Vector']);ra=g.n('ShaderNodeValToRGB');g.link(wn.outputs['Value'],ra.inputs[0]);cr=ra.color_ramp;cr.interpolation='CONSTANT'
    cols=[(0,(.03,.045,.05)),(.35,(.045,.06,.055)),(.55,(.02,.05,.09)),(.7,(.10,.075,.03)),(.82,(.09,.02,.02)),(.9,(.03,.07,.045))];cr.elements[0].color=(*cols[0][1],1);cr.elements[1].position=cols[1][0];cr.elements[1].color=(*cols[1][1],1)
    for q,c_ in cols[2:]: x=cr.elements.new(q);x.color=(*c_,1)
    ge=g.n('ShaderNodeNewGeometry');vm=g.n('ShaderNodeVectorMath',operation='SUBTRACT');g.link(wn.outputs['Color'],vm.inputs[0]);vm.inputs[1].default_value=(.5,.5,.5);vs=g.n('ShaderNodeVectorMath',operation='SCALE');g.link(vm.outputs[0],vs.inputs[0]);vs.inputs['Scale'].default_value=.10;va=g.n('ShaderNodeVectorMath',operation='ADD');g.link(ge.outputs['Normal'],va.inputs[0]);g.link(vs.outputs[0],va.inputs[1]);vn=g.n('ShaderNodeVectorMath',operation='NORMALIZE');g.link(va.outputs[0],vn.inputs[0])
    c=g.mix(lead,ra.outputs[0],(.02,.02,.022));ro=g.mix(lead,(.08,)*3,(.6,)*3);g.set(Base_Color=c,Roughness=ro,Specular_IOR_Level=.7,Normal=vn.outputs[0])
    if em: g.b.inputs['Emission Strength'].default_value=em;g.link(g.mix(lead,g.mix(1.,ra.outputs[0],(14,7.5,3.),'MULTIPLY'),(0,0,0)),g.b.inputs['Emission Color'])
    MA[name]=g.m
leaded('leaded',0);leaded('rose',1.6)
g=M('bag');co=g.pos(1/.5);c=g.tex('hessian_230','Diffuse',co,True);c=g.mix(1.,c,tuple(float(q) for q in A.get('bagc','.98,.90,.74').split(',')),'MULTIPLY');oi=g.n('ShaderNodeAttribute',attribute_name='tone');c=g.mix(oi.outputs['Fac'],c,(.16,.115,.07));c=g.mix(g.rng(g.noise(g.pos(1.),2.5,6),.48,.7,0,.75),c,(.12,.085,.055));MA['bag']=g.set(Base_Color=c,Roughness=.95,Normal=g.bump(g.noise(g.pos(1.),14,5),.02,.8,g.bump(g.tex('hessian_230','Displacement',co),.004)))
for i,c in enumerate([(.05,.12,.30),(.55,.48,.36),(.35,.05,.035)]): MA[f'cloth{i}']=plain(f'cloth{i}',c,.9)
# ---------- mesh builder
class MB:
    def __init__(s): s.v=[];s.f=[];s.m=[];s.names=[];s.uv={};s.X=Matrix()
    def mi(s,n):
        if n not in s.names: s.names.append(n)
        return s.names.index(n)
    def face(s,ps,mat,uv=None):
        b=len(s.v);s.v+=[s.X@Vector(p) for p in ps]
        if uv: s.uv[len(s.f)]=uv
        s.f.append(tuple(range(b,b+len(ps))));s.m.append(s.mi(mat))
    def box(s,c,d,mat,rot=None):
        c=Vector(c);h=Vector(d)/2;q=[Vector((x*h.x,y*h.y,z*h.z)) for z in(-1,1) for y in(-1,1) for x in(-1,1)];
        if rot: q=[rot@p for p in q]
        b=len(s.v);s.v+=[s.X@(c+p) for p in q];k=s.mi(mat)
        for f in((0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)): s.f.append(tuple(b+i for i in f));s.m.append(k)
    def cyl(s,a,b_,r0,r1,mat,n=14):
        a=Vector(a);b_=Vector(b_);d=(b_-a).normalized();q=d.to_track_quat('Z','Y');b=len(s.v);k=s.mi(mat)
        for p,r in((a,r0),(b_,r1)): s.v+=[s.X@(p+q@Vector((math.cos(i/n*2*PI)*r,math.sin(i/n*2*PI)*r,0))) for i in range(n)]
        for i in range(n): j=(i+1)%n;s.f.append((b+i,b+j,b+n+j,b+n+i));s.m.append(k)
        s.f.append(tuple(b+n+i for i in range(n)));s.m.append(k);s.f.append(tuple(b+i for i in reversed(range(n))));s.m.append(k)
    def done(s,name,bev=0):
        me=bpy.data.meshes.new(name);me.from_pydata([v[:] for v in s.v],[],s.f);[me.materials.append(MA[n]) for n in s.names];me.polygons.foreach_set('material_index',s.m)
        if s.uv:
            u=me.uv_layers.new(name='UVMap')
            for fi,uv in s.uv.items():
                for li,q in zip(me.polygons[fi].loop_indices,uv): u.data[li].uv=q
        o=O.new(name,me);sc.collection.objects.link(o)
        if bev: m=o.modifiers.new('b','BEVEL');m.width=bev;m.segments=2;m.limit_method='ANGLE'
        return o
# ---------- a house: u along the street, v up, w out over the street
def frame(s,X,z0,flip=False): # local (u, w, v) -> world; s=+1 is the side at game +x (left on the screen)
    return Matrix(((0,-s,0,s*X),(-1,0,0,-z0),(0,0,1,0),(0,0,0,1)))
def window(g,u,v,w,h,shut,lit,col,arch=False,shop=False):
    D=.24;g.box((u,-D-.02,v+h/2),(w,.03,h),'lit' if lit else 'glass')
    for e in(-1,1): g.box((u+e*(w/2-.035),-D+.03,v+h/2),(.07,.07,h),'frame')
    for y in(.035,h-.035,h*.68): g.box((u,-D+.03,v+y),(w,.07,.07),'frame')
    g.box((u,-D+.035,v+h/2),(.07,.08,h),'frame');
    if shop: [g.box((u+k*w/4,-D+.03,v+h/2),(.04,.05,h),'frame') for k in(-1,1)]
    g.box((u,.05,v-.06),(w+.36,.30,.12),'trim');g.box((u,.045,v+h+.11),(w+.34,.13,.22),'trim');g.box((u,.08,v+h+.25),(w+.5,.22,.07),'trim')
    if shut:
        for e in(-1,1):
            a=R.choice([0,0,0,.25,.9])*e;c=Matrix.Rotation(a,3,'Z');sw=w/2+.02;cc=Vector((u+e*w/2,.05,v+h/2))+c@Vector((e*sw/2,.0,0));g.box(cc,(sw,.045,h),col,c)
            for k in range(int(h/.11)): g.box(cc+c@Vector((0,.03,-h/2+.1+k*.11)),(sw-.12,.03,.05),col,c@Matrix.Rotation(.5,3,'X'))
def facade(g,L,floors,fh,bays,wall,door,shop,s=0,balcony=None):
    top=floors*fh+.4;us=[0]
    cells=[]
    for f in range(floors):
        for b in range(bays):
            cu=(b+.5)*L/bays;w=min(1.05,L/bays*.45);h=1.62 if f else 1.7;v=f*fh+(.95 if f else 1.0)
            if f==0 and b==door: w,h,v=1.25,2.5,.12
            elif f==0 and shop and abs(b-door)==1: w,h,v=min(2.1,L/bays*.8),2.05,.62
            cells.append((f,b,cu,w,h,v))
    for f in range(floors):
        row=[c for c in cells if c[0]==f];y0=f*fh;y1=(f+1)*fh if f<floors-1 else top
        for _,b,cu,w,h,v in row:
            a=b*L/bays;z=(b+1)*L/bays;l,r=cu-w/2,cu+w/2
            for p in((a,y0,l,y1),(r,y0,z,y1),(l,y0,r,v),(l,v+h,r,y1)):
                if p[2]-p[0]>.001 and p[3]-p[1]>.001: g.face([(p[0],0,p[1]),(p[2],0,p[1]),(p[2],0,p[3]),(p[0],0,p[3])],wall)
            for q in([(l,0,v),(l,-.25,v),(l,-.25,v+h),(l,0,v+h)],[(r,0,v+h),(r,-.25,v+h),(r,-.25,v),(r,0,v)],[(l,0,v+h),(l,-.25,v+h),(r,-.25,v+h),(r,0,v+h)],[(r,0,v),(r,-.25,v),(l,-.25,v),(l,0,v)]): g.face(q,wall)
            col=f'paint{s%4}'
            if f==0 and b==door:
                g.box((cu,-.2,v+1.05),(w,.08,2.1),f'paint{(s+1)%4}');g.box((cu,-.2,v+2.3),(w,.05,.36),'glass');g.box((cu,.03,v+h+.14),(w+.5,.2,.26),'trim');[g.box((cu+e*(w/2+.12),.03,v+h/2),(.24,.16,h),'trim') for e in(-1,1)];[g.box((cu+e*w*.23,-.15,v+k),(w*.34,.05,.7),f'paint{(s+1)%4}') for e in(-1,1) for k in(.55,1.5)];g.box((cu,.25,.06),(w+.5,.6,.16),'trim')
            else: window(g,cu,v,w,h,not(f==0 and shop),R.random()<.16,col,shop=f==0 and shop)
    g.box((L/2,.05,.28),(L,.16,.56),'stone');g.box((L/2,.05,fh+.02),(L,.16,.2),'trim');g.box((L/2,.12,top-.12),(L+.1,.34,.24),'trim');g.box((L/2,.22,top+.06),(L+.2,.55,.12),'trim')
    for e in(0,1):
        for k in range(int(top/.42)): g.box((e*L+(.5-e)*(.42 if k%2 else .28),.02,.42*k+.2),(.42 if k%2 else .28,.1,.36),'trim')
    return top
def roof(g,L,top,depth,rise,mat,dorm,sag=.12):
    n=14;k=8;P={};ov=.6
    def pt(i,j): u=-.25+(L+.5)*i/n;t=j/k;y=ov-(depth/2+ov)*t;zz=top+.02-ov*rise/(depth/2)+(rise+ov*rise/(depth/2))*t;return(u,y,zz-sag*math.sin(PI*i/n)*t-.05*mn.noise((u*.6,t*4,L))),(u,t*math.hypot(depth/2,rise))
    for i in range(n):
        for j in range(k): a=[pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1)];g.face([q[0] for q in a],mat,[q[1] for q in a])
    for u in(0,L): g.face([(u,0,top),(u,-depth/2,top+rise-.05),(u,-depth,top)][::1 if u else -1],'wall0');g.face([(u,0,0),(u,0,top),(u,-depth,top),(u,-depth,0)],'wall0')
    g.face([(-.25,-depth/2,top+rise),(L+.25,-depth/2,top+rise),(L+.25,-depth-.5,top-.2),(-.25,-depth-.5,top-.2)],mat,[(0,0),(L,0),(L,6),(0,6)])
    for i in range(int(L/.42)): g.cyl((i*.42,-depth/2,top+rise+.0),(i*.42+.44,-depth/2,top+rise+.02),.13,.15,mat,8)
    g.cyl((-.2,.62,top-.32),(L+.2,.62,top-.30),.09,.09,'iron',8);g.cyl((.18,.2,top-.3),(.18,.12,.3),.055,.055,'iron',8)
    for _ in range(R.choice([1,2,2])): u=R.uniform(.8,L-.8);y=-depth/2+R.uniform(-.2,1.4);h=top+rise+R.uniform(.5,1.1);g.box((u,y,h-1.2),(.85,.6,2.9),'wall5');g.box((u,y,h+.25),(1.0,.75,.14),'trim');[g.cyl((u+e*.2,y,h+.3),(u+e*.2,y,h+.75),.11,.09,'roof0',10) for e in(-1,1)]
    for d in range(dorm):
        u=(d+.5)*L/dorm;y=-depth*.16;b=top+rise*.30;g.box((u,y-.6,b+.55),(1.25,1.5,1.25),'pale');g.box((u,y+.16,b+.55),(.85,.05,.95),'glass');g.box((u,y+.19,b+.55),(.06,.05,.95),'frame');g.box((u,y+.19,b+.6),(.85,.05,.06),'frame')
        for e in(-1,1): g.face([(u,y+.4,b+1.85),(u+e*.95,y+.4,b+1.05),(u+e*.95,y-1.6,b+1.05),(u,y-1.6,b+1.85)][::e],mat,[(0,1.2),(0,0),(2,0),(2,1.2)][::e])
        g.face([(u-.7,y+.15,b+1.15),(u+.7,y+.15,b+1.15),(u,y+.15,b+1.8)],'pale')
def house(s,X,z0,L,floors,wall,rf,shop,dorm,k):
    g=MB();g.X=frame(s,X,z0);fh=R.uniform(3.0,3.35);bays=max(2,round(L/2.5));door=R.randrange(bays);top=facade(g,L,floors,fh,bays,wall,door,shop,k);roof(g,L,top,8.5,R.uniform(3.2,4.4),rf,dorm)
    if shop: # awning over the shop, a hanging sign
        for b in(door-1,door+1):
            if 0<=b<bays: u=(b+.5)*L/bays;c='cloth1' if k%2 else 'cloth2';w=2.4;[g.face([(u-w/2+w*i/8,.1,3.0),(u-w/2+w*(i+1)/8,.1,3.0),(u-w/2+w*(i+1)/8,1.35,2.42),(u-w/2+w*i/8,1.35,2.42)],c if i%2 else 'cloth1') for i in range(8)];[g.face([(u-w/2+w*i/8,1.35,2.42),(u-w/2+w*(i+1)/8,1.35,2.42),(u-w/2+w*(i+1)/8,1.36,2.2),(u-w/2+w*i/8,1.36,2.2)],c if i%2 else 'cloth1') for i in range(8)]
        u=(door+.5)*L/bays+.9;g.box((u,.55,3.3),(.04,1.1,.04),'iron');g.box((u,.7,2.92),(.05,.7,.5),'paint1')
    SHADE.append([s*(X+4.25),z0+L/2,8.5,L,top,3.6]);return g.done(f'house{s}_{z0}',.012)
FX=float(A.get('fx',6.7))
# way=<way.json from lab/gunfights/way.ts>: the first street fought forward (game/src/next/advance.ts): three barricades, doors that stand open, an open square before the church, and the path of the eye
WAY=json.load(open(A['way'])) if 'way' in A and P in('street','mill','quay') else None
if P=='street':
    k=0
    for s in(-1,1):
        z=-6.
        while z<72:
            if 26<z<36.5: z=36.5
            L=R.uniform(6.2,9.4)
            if z<27 and z+L>25: L=27-z
            if L<3: z=36.5;continue
            if WAY and z+L>69: L=min(L,69-z)
            if L<3: break
            house(s,FX+R.uniform(0,.35),z,L,R.choice([2,3,3]),f'wall{(k*2+(s>0))%6}',f'roof{(k+(s>0)*2)%4}',R.random()<.55,R.choice([0,1,2,2]),k);k+=1;z+=L+.02
        # the side street: houses looking at us across it are only hinted at
        g=MB();g.X=Matrix(((0,0,0,0),)*4) if 0 else Matrix.Translation((0,0,0));
        for q in range(2):
            gg=MB();gg.X=Matrix(((-1,0,0,s*(FX+9.2)+4+q*0),(0,1,0,-36.6-0),(0,0,1,0),(0,0,0,1)))
# ---------- balconies for their sharpshooters
for wx,wz in(WAY['windows'] if WAY else ((-5.2,26),(5.2,23)) if P!='town' else ()):
    x=-wx;s=1 if x>0 else -1;g=MB()
    e=FX+.35;i=x-s*.9;c=(e+abs(i))/2*s;w=e-abs(i);g.box(W(c,3.4,wz),(w,2.5,.16),'pale')
    for p in(-1.05,0,1.05): g.box(W(c,3.25,wz+p),(w,.14,.2),'wood');a=Vector(W(s*(e),2.0,wz+p));b=Vector(W(i+s*.3,3.2,wz+p));g.cyl(a,b,.07,.07,'wood',8)
    for t in np.linspace(-1.2,1.2,13): g.box(W(i,3.85,wz+t),(.05,.05,.8),'iron')
    g.box(W(i,4.27,wz),(.09,2.5,.07),'iron')
    for f in(-1.22,1.22):
        g.box(W(c,4.27 if f>0 else 3.98,wz+f),(w,.07,.07),'iron');[g.box(W(q,3.85 if f>0 else 3.72,wz+f),(.04,.04,.8 if f>0 else .55),'iron') for q in np.linspace(i,s*e,8)]
    g.done('balcony',.01)
if WAY and WAY['doors']: # the doors they burst out of: open, black inside, the leaf thrown back against the wall
    for q,(s,z) in enumerate(WAY['doors']):
        g=MB();x=s*(FX-.03);F=lambda u,y,w:W(x-s*w,y,z+u)
        g.box(F(0,1.2,.0),(.06,1.5,2.4),'dark');g.box(F(0,2.52,.05),(.24,2.1,.26),'trim')
        for e in(-1,1): g.box(F(e*.87,1.2,.05),(.22,.24,2.4),'trim')
        g.box(F(0,.09,.3),(.6,1.9,.18),'stone');g.box(F(1.42,1.22,.1),(.06,.95,2.3),f'paint{q%4}');[g.box(F(1.42,y,.15),(.05,.66,.75),f'paint{q%4}') for y in(.65,1.75)]
        g.done('door',.012)
# ---------- the church that closes the street
def church(cx,cz):
    g=MB();S='stone';T='trim'
    g.box(W(cx+3.2,6,cz+9),(10,17,12),S);
    for e in(-1,1): g.face([W(cx+3.2,17.5,cz+.2),W(cx+3.2+e*5.6,11.6,cz+.2),W(cx+3.2+e*5.6,11.6,cz+18),W(cx+3.2,17.5,cz+18)][::-e],'roof3',[(0,8),(0,0),(18,0),(18,8)][::-e])
    g.face([W(cx-1.8,12,cz+.5),W(cx+8.2,12,cz+.5),W(cx+3.2,17.2,cz+.5)][::-1],S);g.cyl(W(cx+3.2,13.2,cz+.55),W(cx+3.2,13.2,cz+.3),1.3,1.3,T,28);g.cyl(W(cx+3.2,13.2,cz+.4),W(cx+3.2,13.2,cz+.25),1.05,1.05,'rose',28);[g.box(W(cx+3.2,13.2,cz+.22),(2.1,.07,.075),T,Matrix.Rotation(i*PI/6,3,'Y')) for i in range(6)];g.cyl(W(cx+3.2,13.2,cz+.24),W(cx+3.2,13.2,cz+.14),.30,.26,T,20);[g.cyl(W(cx+3.2+math.cos((i+.5)*PI/6)*.92,13.2+math.sin((i+.5)*PI/6)*.92,cz+.25),W(cx+3.2+math.cos((i+.5)*PI/6)*.92,13.2+math.sin((i+.5)*PI/6)*.92,cz+.17),.13,.10,T,12) for i in range(12)]
    def point(x,y,w,h,z,m,d=.25,fr=.28):
        n=8;pts=[(x-w/2,y),(x+w/2,y)];r=w;
        for i in range(n+1): a=i/n*PI/3;pts.append((x-w/2+r*math.cos(a),y+h-w*.85+r*math.sin(a)))
        for i in range(1,n+1): a=PI/3-i/n*PI/3;pts.append((x+w/2-r*math.cos(a),y+h-w*.85+r*math.sin(a)))
        g.face([W(px,py,z-.03) for px,py in pts],m)
        n_=len(pts);c0=[]
        for i_ in range(n_):
            q0,q1,q2=[Vector(pts[(i_+j_)%n_]) for j_ in(-1,0,1)];e0=(q1-q0).normalized();e1=(q2-q1).normalized();m_=Vector((e0.y+e1.y,-e0.x-e1.x)).normalized();c0.append(q1+m_*fr/max(.45,m_.dot(Vector((e0.y,-e0.x)))))
        for i_ in range(n_):
            a,b=Vector(pts[i_]),Vector(pts[(i_+1)%n_]);A_,B_=c0[i_],c0[(i_+1)%n_];w3=lambda q,zz:W(q.x,q.y,zz);sp=lambda q0,q1,z0,z1:[w3(q0,z0),w3(q1,z0),w3(q1,z1),w3(q0,z1)]
            g.face([w3(a,z-.16),w3(b,z-.16),w3(B_,z-.26),w3(A_,z-.26)],T);g.face(sp(a,b,z+.05,z-.16),T);g.face(sp(A_,B_,z-.26,z+.05),T)
            if i_ and (b-a).length<.6:
                if i_%2==0: M_=(a+b)/2+((A_+B_)/2-(a+b)/2)*.5;an=math.atan2(b.y-a.y,b.x-a.x);g.box(W(M_.x,M_.y,z-.235),((b-a).length*.86,.09,fr*.9),S,Matrix.Rotation(-an,3,'Y'))
    for e in(-2.7,2.7):
        point(cx+3.2+e,4.2,1.5,6,cz,'leaded');X_=cx+3.2+e;g.box(W(X_,7.0,cz-.08),(.11,.12,5.4),T);[g.box(W(X_,y_,cz-.07),(1.5,.05,.05),'iron') for y_ in(5.2,6.2,7.2,8.2)]
    tx=cx-3.9;tw=5.4;g.box(W(tx,11,cz+1.6),(tw,tw,22),S)
    for y in(5.8,12.4,18.6,21.9): g.box(W(tx,y,cz+1.6),(tw+.5,tw+.5,.35),T)
    for e in(-1,1):
        for h,wd in((12,1.0),(7,1.5),(20,.7)): g.box(W(tx+e*tw/2,h/2,cz-1.2),(.9,wd,h),T)
        g.box(W(cx+3.2+e*5,5,cz),(1.0,1.4,10),T);g.box(W(cx+3.2+e*5,10.6,cz+.2),(.9,.9,1.4),T)
    F=cz+1.6-tw/2;point(tx,0,2.6,4.8,F,'leaded',fr=.45);g.box(W(tx,3.22,F-.10),(2.7,.24,.26),T)
    for e in(-1,1): # two leaves of old planks, iron bands across them, a ring to pull
        for j_ in range(5): g.box(W(tx+e*(.13+j_*.255),1.55,F-.07-.012*((j_*7+e)%3)),(.245,.07,3.1),'pdoor')
        for y_ in(.55,1.55,2.6): g.box(W(tx+e*.70,y_,F-.135),(1.12,.03,.10),'iron');g.cyl(W(tx+e*.16,y_,F-.13),W(tx+e*.16,y_,F-.17),.075,.05,'iron',12);[g.cyl(W(tx+e*(.32+q_*.24),y_,F-.14),W(tx+e*(.32+q_*.24),y_,F-.165),.028,.018,'iron',8) for q_ in range(4)]
        for q_ in range(12): a_=q_*PI/6;b_=a_+PI/6;g.cyl(W(tx+e*.17+math.cos(a_)*.10,1.95+math.sin(a_)*.10,F-.16),W(tx+e*.17+math.cos(b_)*.10,1.95+math.sin(b_)*.10,F-.16),.014,.014,'iron',6)
    point(tx,7.2,1.1,4.2,F,'leaded');[point(tx+e*1.15,18.95+.0,1.05,2.7,F,'dark',fr=.2) for e in(-1,1)]
    g.cyl(W(tx,15.5,F+.05),W(tx,15.5,F-.14),1.45,1.45,T,36);g.cyl(W(tx,15.5,F),W(tx,15.5,F-.18),1.22,1.22,'frame',36);[g.box(W(tx+math.sin(i*PI/6)*1.02,15.5+math.cos(i*PI/6)*1.02,F-.2),(.07,.05,.22),'dark',Matrix.Rotation(i*PI/6,3,'Y')) for i in range(12)];('nohands' in A) or (g.box(W(tx+.28,15.72,F-.22),(.1,.05,.75),'dark',Matrix.Rotation(.9,3,'Y')),g.box(W(tx-.02,15.95,F-.22),(.08,.05,1.05),'dark'))
    n=8;b0=22.1;hh=10.5;C=W(tx,0,cz+1.6)
    for i in range(n):
        a=[(math.cos((i+q+.5)*2*PI/n)*3.05,math.sin((i+q+.5)*2*PI/n)*3.05) for q in(0,1)];g.face([C+Vector((*a[0],b0)),C+Vector((*a[1],b0)),C+Vector((0,0,b0+hh))],'roof3',[(0,0),(2.3,0),(1.15,hh)])
    for a in(-1,1):
        for b in(-1,1): p=C+Vector((a*2.4,b*2.4,0));g.cyl(p+Vector((0,0,22)),p+Vector((0,0,23.4)),.35,.35,T,8);g.cyl(p+Vector((0,0,23.4)),p+Vector((0,0,25.2)),.42,.02,'roof3',8)
    g.cyl(C+Vector((0,0,b0+hh-.3)),C+Vector((0,0,b0+hh+1.6)),.06,.04,'iron',8);g.box(C+Vector((0,0,b0+hh+1.1)),(.8,.07,.07),'iron')
    for i in range(3): g.box(W(cx,.1+i*.16,cz-3.2+i*.45),(15-i,1.2,.18),T)
    return g.done('church',.03)
if P=='street':
    church(.2,76);SHADE+=[[3.4,85,10,17,11.6,5.6],[-3.7,77.6,5.4,5.4,22,9]]
    g=MB()
    for x,z,w,h in((-14,84,12,9),(15,86,14,10),(-22,70,14,9),(24,72,14,10)): g.box(W(x,h/2,z),(w,9,h),'wall0');[g.face([W(x-w/2-.3,h+4,z),W(x+w/2+.3,h+4,z),W(x+w/2+.3,h-.2,z+q*5),W(x-w/2-.3,h-.2,z+q*5)][::-q],'roof2',[(0,6),(w,6),(w,0),(0,0)][::-q]) for q in(-1,1)]
    g.done('behind')
# ---------- ground: real stones near, the same picture further on
GT={'village':'stony_dirt_path','mill':'gravel_road','camp':'brown_mud_leaves_01','yard':'cobblestone_floor_03'}.get(P,'cobblestone_floor_01');GG={'village':'leafy_grass','mill':'withered_grass','camp':'withered_grass','town':'leafy_grass'}.get(P)
def gheight(n=1024):
    i=img(GT,'Displacement',False);w,h=i.size;a=np.empty(w*h*4,'f4');i.pixels.foreach_get(a);return a.reshape(h,w,4)[...,0]
H=gheight();TS=float(A.get('ts',2.7));hs,ws=H.shape
def ground(x0,x1,z0,z1,st,name,amp):
    xs=np.arange(x0,x1+st,st);zs=np.arange(z0,z1+st,st);X,Z=np.meshgrid(xs,zs);u=(X/TS)%1;v=(-Z/TS)%1;fx=u*ws-.5;fy=v*hs-.5;ix=np.floor(fx).astype(int);iy=np.floor(fy).astype(int);tx=fx-ix;ty=fy-iy;h=(H[iy%hs,ix%ws]*(1-tx)+H[iy%hs,(ix+1)%ws]*tx)*(1-ty)+(H[(iy+1)%hs,ix%ws]*(1-tx)+H[(iy+1)%hs,(ix+1)%ws]*tx)*ty
    big=np.array([[mn.noise((x*.23,z*.23,3.)) for x in xs[::8]] for z in zs[::8]]);big=np.kron(big,np.ones((8,8)))[:len(zs),:len(xs)];
    from numpy import pad
    if big.shape!=X.shape: big=pad(big,((0,X.shape[0]-big.shape[0]),(0,X.shape[1]-big.shape[1])),'edge')
    k=9
    for ax in(0,1): c=np.cumsum(np.pad(big,[(k,k) if a==ax else (0,0) for a in(0,1)],'edge'),ax);big=(np.take(c,range(2*k-1,2*k-1+big.shape[ax]),ax)-np.concatenate([np.zeros_like(np.take(c,[0],ax)),np.take(c,range(0,big.shape[ax]-1),ax)],ax))/(2*k)
    Y=(h-.62)*amp*(np.clip((10.2-np.minimum(np.hypot(X,Z-15),np.where(Z>15,np.abs(X)+6,99)))/1.2,0,1) if P=='town' else 1)+big*.05-.035*(np.abs(X)/6.5)**2*0;ny,nx=X.shape;co=np.stack([X,-Z,Y],-1).reshape(-1,3).astype('f4');i=np.arange(ny*nx).reshape(ny,nx);q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1)
    me=bpy.data.meshes.new(name);me.vertices.add(len(co));me.vertices.foreach_set('co',co.ravel());me.loops.add(len(q));me.loops.foreach_set('vertex_index',q.astype('i4'));me.polygons.add(len(q)//4);me.polygons.foreach_set('loop_start',np.arange(0,len(q),4,dtype='i4'));me.update();me.validate();me.polygons.foreach_set('use_smooth',np.ones(len(q)//4,bool));me.materials.append(MA['ground']);o=O.new(name,me);sc.collection.objects.link(o);return o
g=M('ground');co=g.pos(1/TS);tn=GT
def flat(m,t,k,srgb=False): x=m.n('ShaderNodeTexImage',image=img(t,k,srgb));m.link(co,x.inputs[0]);return x.outputs[0]
c=g.mix(1.,flat(g,tn,'Diffuse',True),{'village':(.95,.85,.72),'mill':(.80,.80,.72),'camp':(.8,.75,.65),'yard':(.62,.62,.62)}.get(P,(.66,.60,.54)),'MULTIPLY');p=g.pos(1.);hh=flat(g,tn,'Displacement');mudc=(.105,.076,.05)
d1=g.rng(g.noise(p,.33,7,.65),.42,.66);gap=g.rng(hh,.35,.7,1,0);mud=g.math('MULTIPLY',d1,g.rng(gap,0,1,.35,1));c=g.mix(g.math('MULTIPLY',mud,.9),c,mudc);c=g.mix(g.math('MULTIPLY',g.rng(g.noise(p,1.9,6,.7),.5,.72),.5),c,(.05,.04,.03))
if GG:
    sx=g.n('ShaderNodeSeparateXYZ');g.link(p,sx.inputs[0]);ax=g.math('ABSOLUTE',sx.outputs[0],0)
    if P=='town':
        dv=g.n('ShaderNodeVectorMath',operation='DISTANCE');g.link(p,dv.inputs[0]);dv.inputs[1].default_value=(0,-15,0);lane=g.math('ADD',ax,g.math('MULTIPLY',g.math('GREATER_THAN',sx.outputs[1],-15),50));ax=g.math('MINIMUM',g.math('SUBTRACT',dv.outputs['Value'],8.6),g.math('ADD',lane,1.4))
    ax=g.math('ADD',ax,g.math('MULTIPLY',g.math('SUBTRACT',g.noise(p,.5,6,.65),.5),4.));gm=g.rng(ax,3.6,5.0);x=g.n('ShaderNodeTexImage',image=img(GG,'Diffuse',True));g.link(g.pos(1/3.1),x.inputs[0]);gc=g.mix(1.,x.outputs[0],{'village':(.50,.74,.30),'mill':(.90,.90,.50),'camp':(.55,.55,.40),'town':(.24,.42,.12)}[P],'MULTIPLY');gc=g.mix(g.rng(g.noise(p,.16,4),.4,.65,0,.6),gc,{'village':(.10,.13,.035),'mill':(.26,.21,.09),'camp':(.075,.075,.04),'town':(.05,.08,.02)}[P]);c=g.mix(gm,c,gc)
    if WAY: # two ruts of cart wheels up to the mill, and dry grass left standing between them
        rx=g.math('ABSOLUTE',g.math('ADD',sx.outputs[0],g.math('MULTIPLY',g.math('SUBTRACT',g.noise(p,.13,3),.5),1.8)),0);ru=g.rng(g.math('ABSOLUTE',g.math('SUBTRACT',rx,1.05),0),.09,.34,1,0);ru=g.math('MULTIPLY',ru,g.rng(g.noise(p,.9,5),.3,.6,.35,.8));c=g.mix(g.math('MULTIPLY',g.math('MULTIPLY',g.rng(rx,.2,.62,1,0),g.rng(g.noise(p,1.1,6,.7),.44,.62)),.75),c,gc);c=g.mix(ru,c,(.075,.052,.034))
wet=g.math('MULTIPLY',g.rng(g.noise(g.pos(1.,(40,7,0)),.42,4,.5),float(A.get('wet',.55)),float(A.get('wet',.55))+.05),g.rng(hh,.40,.72,1,.12));c=g.mix(g.math('MULTIPLY',wet,.6),c,(.02,.017,.014));rr=g.mix(wet,(.78,)*3,(float(A.get('wr',.05)),)*3)
MA['ground']=g.set(Base_Color=c,Roughness=rr,Specular_IOR_Level=.5,Normal=g.bump(hh,.03,.6))
GW=15 if float(A.get('asp',.5))>1 else 9
if P=='town':
    ground(-20,20,-32,34,.05,'g0',.06);ground(-60,60,33.9,130,.25,'g1',.0)
    if GW>9: ground(-90,-19.9,-32,34,.2,'gs0',.03);ground(19.9,70,-32,34,.2,'gs1',.03);ground(-170,-59.8,-32,130,.6,'gs2',0);ground(59.8,120,-32,130,.6,'gs3',0)
elif P!='quay':
    Gn,Gf=(66,135) if WAY and P=='mill' else (44,100) # how far the fine ground goes, and all of it
    ground(-GW,GW,-17,20.2,.03,'g0',.075);ground(-12,12,20,Gn+1,.05,'g1',.075);ground(-40,40,Gn-.1,Gf,.1,'g2',.03);sa=.075 if Gn>44 else 0;ground(-60,-12,20,Gn,.25,'g3',sa);ground(12,60,20,Gn,.25,'g4',sa)
    if GW>9:
        for k,q in enumerate((-1,1)): [ground(min(q*a,q*b),max(q*a,q*b),z0,z1,st,f'gw{k}{j}',am) for j,(a,b,z0,z1,st,am) in enumerate(((GW-.1,60,-17,20.3,.1,.05),(59.8,160,-17,Gn+.2,.6,0),(39.8,160,Gn-.1,Gf,.6,0)))]
elif WAY: # fought forward: the quay keeps its width all the way under the bridge
    ground(-7.4,9,-17,20.2,.03,'g0',.075);ground(-7.4,12,20,67,.05,'g1',.075);ground(-7.4,40,66.9,130,.1,'g2',.03)
else:
    ground(-7.4,9,-17,20.2,.03,'g0',.075);ground(-7.4,12,20,43.7,.05,'g1',.075);ground(-4.6,40,43.6,100,.1,'g2',.03)
# pavement kerbs along the houses
if P=='street':
    g=MB()
    for s in(-1,1):
        z=-17.
        while z<74:
            L=R.uniform(.9,1.5)
            if not 27<z<36: g.box(W(s*(FX-.95),.06,z+L/2),(.34,L-.03,.24+R.uniform(-.02,.02)),'trim');g.box(W(s*(FX-.35),.07,z+L/2),(.95,L-.02,.2),'stone')
            z+=L
    g.done('kerb',.02)
# ---------- sandbags: filled sacks that sag over each other
def sack(seed,L=.66,Wd=.36,Hh=.2):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=28,v_segments=18,radius=1);r=random.Random(seed);of=Vector((r.random()*50,r.random()*50,r.random()*50))
    for v in bm.verts:
        p=v.co.copy();q=Vector([math.copysign(abs(c)**e,c) for c,e in zip(p,(.55,.6,.72))]);k=abs(q.x);pin=1-.35*max(0,k-.75)/.25;q=Vector((q.x*L/2,q.y*Wd/2*pin,q.z*Hh/2*pin));n=mn.fractal(q*7+of,1.,2.,3);w=mn.noise(Vector((q.x*3,q.y*16,q.z*5))+of);q+=p.normalized()*(n*.018+w*.012*k);v.co=q
    me=bpy.data.meshes.new('sack');bm.to_mesh(me);bm.free();[setattr(f,'use_smooth',True) for f in me.polygons];me.materials.append(MA['bag']);return me
def cloth_sacks(): # real ones: cloth, filled and pressed (sacks.py)
    D=np.load(B+'sk/sacks.npz');L_=[]
    for k in range(int(D['n'])):
        v=D[f'v{k}'].copy();v[:,0]*=.92;v[:,1]*=.86;me=bpy.data.meshes.new('sack');me.from_pydata(v.tolist(),[],D[f'f{k}'].tolist());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(MA['bag']);L_.append(me)
    return L_
SK=cloth_sacks()
def bags(x,z,n,rows,depth=1):
    rows=round(rows*.175/.146)
    for r in range(rows):
        for d in range(depth+(1 if r<rows-1 else 0)):
            c=n+1-(r%2)
            for i in range(c):
                o=O.new('bag',R.choice(SK));sc.collection.objects.link(o);o.location=W(x+(i-(c-1)/2)*.61+R.uniform(-.02,.02),r*.146+R.uniform(-.006,.006)-(.01 if r else 0),z+(d-.21*r)*.37+R.uniform(-.03,.03));o.rotation_euler=(R.uniform(-.05,.05),R.uniform(-.035,.035),R.uniform(-.10,.10)+(PI if R.random()<.5 else 0));q=R.uniform(.97,1.04);o.scale=(q,q,q*1.03);o['tone']=R.uniform(0,.62)
# strings of little flags across the street, and washing
def rope(z,y0,y1,sag,kind):
    g=MB();n=26;p=[W(-FX+2*FX*i/n,y0+(y1-y0)*i/n-sag*4*(i/n)*(1-i/n),z) for i in range(n+1)]
    for a,b in zip(p,p[1:]): g.cyl(a,b,.015,.015,'iron',5)
    for i in range(1,n):
        a=p[i]
        if kind=='flags': c=['cloth0','cloth1','cloth0','cloth1'][i%4];t=R.uniform(-.25,.25);g.face([a+Vector((-.17,0,0)),a+Vector((.17,0,0)),a+Vector((t*.4,t,-.42))],c)
        elif i%3 and 3<i<n-3:
            c=R.choice(['cloth1','cloth1','cloth0']);h=R.uniform(.6,1.);w=.22;t=R.uniform(-.1,.2);m=4
            for j in range(m): f=lambda k:t*(k/m)**1.5;g.face([a+Vector((-w,f(j),-h*j/m)),a+Vector((w,f(j)+.04,-h*j/m)),a+Vector((w,f(j+1)+.04,-h*(j+1)/m)),a+Vector((-w,f(j+1),-h*(j+1)/m))],c)
    g.done('rope')
def load(id_):
    p=f'{B}mo/{id_}/{id_}.blend'
    with bpy.data.libraries.load(p) as (a,b): b.objects=a.objects
    os_=[o for o in b.objects if o and o.type=='MESH' and 'LOD' not in o.name.upper().replace('LOD0','')]
    for i in bpy.data.images:
        if i.library is None and i.filepath.startswith('//') : i.filepath=os.path.join(os.path.dirname(p),i.filepath[2:].replace('\\','/'))
    lo=Vector((1e9,)*3);hi=-lo
    for o in os_:
        for c in o.bound_box: q=o.matrix_world@Vector(c);lo=Vector(map(min,lo,q));hi=Vector(map(max,hi,q))
    print(id_,[o.name for o in os_],[round(x,2) for x in hi-lo]);return os_,lo,hi
def put(mod,x,y,z,h=None,yaw=0,tilt=0,sx=1,pick=None):
    os_,lo,hi=mod
    if pick is not None: os_=[os_[pick%len(os_)]];bb=[os_[0].matrix_world@Vector(c) for c in os_[0].bound_box];lo=Vector(map(min,*bb));hi=Vector(map(max,*bb))
    k=h/(hi.z-lo.z) if h else 1;c=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z));X=Matrix.Translation(W(x,y,z))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(tilt,4,'X')@Matrix.Diagonal((k*sx,k*sx,k,1))@Matrix.Translation(-c)
    for o in os_: n=o.copy();sc.collection.objects.link(n);n.matrix_world=X@o.matrix_world
def grey(mod,sat,val):
    for o in mod[0]:
        for sl in o.material_slots:
            nt=sl.material.node_tree
            for n in list(nt.nodes):
                if n.type=='BSDF_PRINCIPLED' and n.inputs['Base Color'].links and not sl.material.get('g'):
                    l=n.inputs['Base Color'].links[0].from_socket;h=nt.nodes.new('ShaderNodeHueSaturation');h.inputs['Saturation'].default_value=sat;h.inputs['Value'].default_value=val;nt.links.new(l,h.inputs['Color']);nt.links.new(h.outputs[0],n.inputs['Base Color']);sl.material['g']=1
    return mod
bar=load('wine_barrel_01');cr=load('wooden_crate_01');cr2=load('wooden_crate_02');mil=load('old_military_crate');lamp=load('street_lamp_01');buck=load('wooden_bucket_01');lad=load('wooden_ladder');grey(cr,.42,.95);grey(cr2,.42,1.0);grey(bar,.8,.9)
COV=[] if P=='town' else [(-3.4,23),(2.6,24.5),(-.5,19),(4.5,20),(-4.6,16.5),(1.8,14.5),(-2.6,12)]
if WAY: COV=[tuple(q) for q in WAY['cov']]
for i,(cx,z) in enumerate(COV):
    x=-cx
    if i%3==0:
        for k in range(3): put(cr if k%2 else cr2,x-.86+k*.86,0,z,.84,R.uniform(-.14,.14)+(PI/2 if R.random()<.5 else 0))
        put(mil,x+.35,.84,z,.36,.2);put(cr2,x-.75,.84,z+.05,.45,-.3)
    elif i%3==1: bags(x,z,4,5,1)
    else:
        for k in(-.72,0,.72): put(bar,x+k,0,z+R.uniform(-.1,.1),1.05,R.uniform(0,6))
for G_ in(WAY['stands'] if WAY else [0] if P!='town' else []): bags(0,G_+.4,2,5,1);bags(2.95,G_+1.75,3,4,1);bags(-3-1.45,G_+1.5,1,4,1);bags(-3+1.45,G_+1.5,1,4,1)
if WAY and P=='street': [put(bar,-x,0,z,.95,x) for x,z in((4.3,50.9),(3.35,50.7))]
if P=='street':
    for x,z in((FX-1.0,14),(-FX+1.0,9.5),(FX-1.,41),(-FX+1.,39),(FX-1.,57),(-FX+1.,55)): put(lamp,x,.1,z,4.4,0 if x>0 else PI)
    for x,z,h in((5.3,10.5,.95),(5.0,11.6,.95),(-5.4,14.2,.95),(5.2,30.5,1.),(-5.3,31,1.),(-4.6,44,1.),(4.4,47,1.)): put(bar,x,0,z,h,R.random()*6)
    for x,z,h in((5.4,8.8,.7),(-5.2,12.9,.7),(-5.5,21,.8),(5.5,35.5,.8),(4.2,45.6,.8)): put(R.choice([cr,cr2]),x,0,z,h,R.random())
    put(lad,5.9,0,19,3.6,0,0)
    # rubble along the walls: lumps of plaster and broken brick
    for _ in range(int(A.get('rub',420))):
        s=R.choice([-1,1]);x=s*(FX-.9-abs(R.gauss(0,1.1)));z=R.uniform(2,60)
        if abs(x)<2.2: continue
        q=R.uniform(.03,.13)*(1+(R.random()<.06)*1.6);me=bpy.data.meshes.get(f'rk{_%14}')
        if not me:
            bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1)
            for v in bm.verts: v.co*=1+.5*mn.noise(v.co*1.3+Vector((_*3.1,0,0)));v.co.z*=.7
            me=bpy.data.meshes.new(f'rk{_%14}');bm.to_mesh(me);bm.free();me.materials.append(MA[R.choice(['stone','wall5','trim','wall0'])])
        o=O.new('rk',me);sc.collection.objects.link(o);o.location=W(x,q*.35,z);o.scale=(q*R.uniform(.8,1.6),q,q);o.rotation_euler=(R.random(),R.random(),R.random()*6)
    rope(41,7.4,7.9,1.0,'flags');rope(50,7.9,7.2,1.1,'flags');rope(60,8.,8.4,1.1,'flags');None if WAY else rope(45,5.9,5.6,.5,'wash')
if P not in('street',): exec(open(B+'places.py').read())
if P=='town': exec(open(B+'town.py').read())
# ---------- light
az=float(A.get('az',38));el=float(A.get('el',24));a=math.radians(az);e=math.radians(el);tosun=W(math.sin(a)*math.cos(e),math.sin(e),math.cos(a)*math.cos(e))
L=bpy.data.lights.new('sun','SUN');L.energy=float(A.get('sun',9));L.angle=.012;L.color=tuple(float(q) for q in A.get('sc','1,.70,.42').split(','));so=O.new('sun',L);sc.collection.objects.link(so);so.rotation_euler=tosun.to_track_quat('Z','Y').to_euler()
HAZ={'kloppenheim_06_puresky':-131,'sunflowers_puresky':-126,'kloofendal_48d_partly_cloudy_puresky':-124,'evening_road_01_puresky':-125,'industrial_sunset_puresky':-126,'qwantani_late_afternoon_puresky':-126,'wasteland_clouds_puresky':-126};A.setdefault('rot',HAZ.get(A.get('hdr'),0)-az);w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];bg.inputs[1].default_value=float(A.get('env',1.0));ev=nt.nodes.new('ShaderNodeTexEnvironment');ev.image=bpy.data.images.load(f"{B}hd/{A.get('hdr','qwantani_late_afternoon_puresky')}.hdr");mp=nt.nodes.new('ShaderNodeMapping');tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs[0],mp.inputs[0]);nt.links.new(mp.outputs[0],ev.inputs[0]);cl=nt.nodes.new('ShaderNodeMix');cl.data_type='RGBA';cl.blend_type='DARKEN';cl.inputs[0].default_value=1;cl.inputs[7].default_value=(6,5,4,1);nt.links.new(ev.outputs[0],cl.inputs[6]);skyh=nt.nodes.new('ShaderNodeHueSaturation');skyh.inputs['Saturation'].default_value=float(A.get('esat',1));nt.links.new(cl.outputs[2],skyh.inputs['Color']);nt.links.new(skyh.outputs[0],bg.inputs[0]);mp.inputs['Rotation'].default_value=(0,0,math.radians(float(A.get('rot',0))))
# ---------- camera: the game's own eye
ey=float(A.get('ey',9.2));ez=float(A.get('ez',-24));ly=float(A.get('ly',1.7));lz=float(A.get('lz',8));cd=bpy.data.cameras.new('c');cam=O.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam;cam.location=W(0,ey,ez);lx=float(A.get('lx',0));cam.rotation_euler=(W(lx,ly,lz)-cam.location).to_track_quat('-Z','Y').to_euler();cd.sensor_fit='VERTICAL';cd.sensor_height=24;cd.lens=12/math.tan(math.radians(float(A.get('fov',36))/2));cd.clip_end=2000
r=sc.render;r.engine='CYCLES';c=sc.cycles;c.device='CPU';c.samples=int(A.get('spp',32));c.use_adaptive_sampling=True;c.adaptive_threshold=.03;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.max_bounces=5;c.diffuse_bounces=3;c.glossy_bounces=2;c.sample_clamp_indirect=6
r.resolution_y=int(A.get('h',844));r.resolution_x=int(int(A.get('h',844))*float(A.get('asp',.4621)));r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='16';r.film_transparent=False
sc.view_settings.view_transform='Standard'
v=sc.view_layers[0];v.use_pass_z=True
fl=lambda k,d:[float(q) for q in A.get(k,d).split(',')]
json.dump(dict(airD=float(A.get('D',.0035)),airC=fl('ac','.34,.42,.54'),airW=fl('aw','2.0,1.1,.52'),ex=float(A.get('ex',.95)),sunC=list(L.color),place=P,shade=[[round(q,2) for q in b] for b in SHADE],cov=COV,fov=float(A.get('fov',36)),asp=float(A.get('asp',.4621)),sunE=float(A.get('sun',9)),env=float(A.get('env',1)),rot=float(A.get('rot',0)),hdr=A.get('hdr','qwantani_late_afternoon_puresky'),sun=[tosun.x,tosun.z,-tosun.y],ey=ey,ez=ez,ly=ly,lz=lz,lx=lx),open(B+'out_'+A.get('o','a')+'.json','w'))
if 'church' in A:
    # only the church, for the square: the same tower closes both places (tools/game/square/scene.py church=...)
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if not o.name.startswith('church')];bpy.data.orphans_purge(do_recursive=True);bpy.ops.wm.save_as_mainfile(filepath=A['church'],compress=False);sys.exit()
if 'save' in A: bpy.ops.wm.save_as_mainfile(filepath=B+A['save'],compress=False)
if 'near' in A: # the street goes on past the eye, for wide screens and for the way out of the door; these houses do not take the sun from the fight
    st_=R.getstate();R.seed(71);was=set(bpy.data.objects);ns=len(SHADE)
    for s in(-1,1):
        z=-28.25
        for i,L_ in enumerate((7.6,7.1,7.4)): house(s,FX+R.uniform(0,.3),z,L_,[3,2,3][(i+(s>0))%3],f'wall{(i*2+(s>0)+3)%6}',f'roof{(i+(s>0)*2+1)%4}',i==1,[0,1,2][i],40+i+(s>0)*3);z+=L_+.02
    for o in set(bpy.data.objects)-was: o.visible_shadow=False
    del SHADE[ns:];R.setstate(st_)
if 'smoke' in A: # what burns behind the roofs: standing sheets of smoke, lit by the same sun
    for i,(x,z,wd,ht,le,de) in enumerate(((-15,96,26,60,.4,1.),(19,130,34,78,.45,.9))):
        m=bpy.data.materials.new(f'smoke{i}');m.use_nodes=True;t=m.node_tree;n=t.nodes;lk=t.links.new;out=n['Material Output'];n.remove(n['Principled BSDF']);tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');lk(tc.outputs['UV'],sp.inputs[0])
        def M(op,a,b=0.,cl=False):
            q=n.new('ShaderNodeMath');q.operation=op;q.use_clamp=cl
            for j,v_ in enumerate((a,b)):
                if hasattr(v_,'node'): lk(v_,q.inputs[j])
                else: q.inputs[j].default_value=v_
            return q.outputs[0]
        mp_=n.new('ShaderNodeMapping');lk(tc.outputs['UV'],mp_.inputs[0]);mp_.inputs['Scale'].default_value=(wd/9,ht/14,1);mp_.inputs['Location'].default_value=(i*7.3,3.1,i*2.)
        def NO(sc_,det,dis):
            q=n.new('ShaderNodeTexNoise');q.inputs['Scale'].default_value=sc_;q.inputs['Detail'].default_value=det;q.inputs['Roughness'].default_value=.6;q.inputs['Distortion'].default_value=dis;lk(mp_.outputs[0],q.inputs['Vector']);return q.outputs[0]
        u_,v_=sp.outputs[0],sp.outputs[1];big=NO(.9,2,.3);fine=NO(2.4,9,.6);mid=M('ADD',.38,M('MULTIPLY',M('POWER',v_,1.5),le));off=M('ABSOLUTE',M('SUBTRACT',M('ADD',u_,M('MULTIPLY',M('SUBTRACT',big,.5),.35)),mid));wid=M('ADD',.13,M('MULTIPLY',v_,.26));edge=M('SUBTRACT',1.,M('DIVIDE',off,wid));dens=M('MULTIPLY',M('ADD',M('MULTIPLY',edge,1.1),M('MULTIPLY',M('SUBTRACT',fine,.52),3.2)),1.5,True);al=M('MULTIPLY',M('MULTIPLY',dens,M('MULTIPLY',M('SUBTRACT',1.,v_),2.2,True)),de*.97)
        em=n.new('ShaderNodeEmission');mx=n.new('ShaderNodeMix');mx.data_type='RGBA';lk(M('MULTIPLY',M('ADD',M('SUBTRACT',fine,.35),M('MULTIPLY',M('SUBTRACT',mid,u_),1.2)),2.2,True),mx.inputs[0]);mx.inputs[6].default_value=(.035,.034,.038,1);mx.inputs[7].default_value=(.40,.33,.28,1);lk(mx.outputs[2],em.inputs[0]);tr=n.new('ShaderNodeBsdfTransparent');ms=n.new('ShaderNodeMixShader');lk(al,ms.inputs[0]);lk(tr.outputs[0],ms.inputs[1]);lk(em.outputs[0],ms.inputs[2]);lk(ms.outputs[0],out.inputs[0])
        me=bpy.data.meshes.new('sm');me.from_pydata([W(x-wd/2,2,z),W(x+wd/2,2,z),W(x+wd/2,2+ht,z),W(x-wd/2,2+ht,z)],[],[(0,1,2,3)]);uv=me.uv_layers.new()
        for j,q in enumerate(((0,0),(1,0),(1,1),(0,1))): uv.data[j].uv=q
        me.materials.append(m);o=O.new('sm',me);sc.collection.objects.link(o);o.visible_shadow=False;o.visible_diffuse=False
if 'walk' in A: exec(open(B+'walk.py').read());A['noren']=1;A.pop('sky',0)
if 'run' in A: exec(open(B+'way.py').read());A['noren']=1;A.pop('sky',0)
if P=='town' and 'noren' not in A: exec(open(B+'town_r.py').read())
elif 'noren' not in A:
    # colour, then depth, through the compositor-free way: two renders share nothing but the scene
    r.filepath=B+f"out_{A.get('o','a')}.exr";bpy.ops.render.render(write_still=True)
if 'sky' in A and P!='town': # the same picture without the sun: what is left where a live man's shadow falls
    L.energy=0;c.samples=max(16,c.samples//2);r.resolution_percentage=50;r.filepath=B+f"out_{A.get('o','a')}_sky.exr";bpy.ops.render.render(write_still=True)
print('done')
