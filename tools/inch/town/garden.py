# the garden behind the kitchen, only for the picture in the window (S1): grass that stands, beds, a path, a hen house, washing, two apple trees at the sides
import bpy,math,random,os,mathutils,numpy as np
import sys;sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','kitchen'));import shapes;from shapes import Part,MAT
W=os.environ.get('W','/home/user/w')
def bring(n):
    a=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{W}/ph/{n}/{n}.gltf');o=[q for q in bpy.data.objects if q not in a and q.type=='MESH']
    for q in o:
        q.parent=None
        for c in list(q.users_collection): c.objects.unlink(q)
    return o
def thin(objs):   # leaves let the light through
    for m in {x.material for q in objs for x in q.material_slots}:
        t=m.node_tree;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');c=b.inputs['Base Color'];a=b.inputs['Alpha'];o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL');T=t.nodes.new('ShaderNodeBsdfTranslucent');M=t.nodes.new('ShaderNodeMixShader');M.inputs[0].default_value=.5;H=t.nodes.new('ShaderNodeHueSaturation');H.inputs['Value'].default_value=1.7;H.inputs['Saturation'].default_value=.8
        if c.links: t.links.new(c.links[0].from_socket,H.inputs['Color']);t.links.new(H.outputs[0],T.inputs[0]);t.links.new(H.outputs[0],c)
        P=t.nodes.new('ShaderNodeBsdfTransparent');N=t.nodes.new('ShaderNodeMixShader')
        if a.links: t.links.new(a.links[0].from_socket,N.inputs[0]);[t.links.remove(l) for l in list(a.links)]
        else: N.inputs[0].default_value=1
        a.default_value=1;t.links.new(b.outputs[0],M.inputs[1]);t.links.new(T.outputs[0],M.inputs[2]);t.links.new(P.outputs[0],N.inputs[1]);t.links.new(M.outputs[0],N.inputs[2]);t.links.new(N.outputs[0],o.inputs[0])
def scatter(objs,pts,R,lo,hi):
    for x,z in pts:
        q=R.choice(objs);e=bpy.data.objects.new('g',q.data);s=R.uniform(lo,hi);e.scale=(s,s,s);e.rotation_euler=(0,0,R.uniform(0,6.28));e.location=(x,-z,0);bpy.context.scene.collection.objects.link(e)
def build():
    R=random.Random(8);X=W+'/ph/tex/';ph=lambda n,size,**k:dict(col=X+n+'_col.jpg',nor=X+n+'_nor.jpg',arm=X+n+'_arm.jpg',size=size,**k)
    MAT.update({'soil':ph('dirt_aerial_02',2,tint=(.5,.47,.42)),'gplank':ph('weathered_planks',1.2,tint=(.75,.7,.62)),'slab':ph('gravel_road',1.6,tint=(.42,.5,.5)),'linen':dict(tint=(.72,.71,.68),rough=.9),'linen2':dict(tint=(.36,.42,.5),rough=.9),'cab':dict(tint=(.12,.2,.08),rough=.6)})
    p=Part();p.box(12.0,12.75,-.05,.035,13.4,41,'slab',b=.01)
    beds=[(14.0,18.9,18,21.2),(14.0,18.9,22.4,25.6),(7.6,10.9,20,23),(7.6,10.9,24.2,27)]
    for a,b,c,d in beds:
        p.box(a,b,-.05,.09,c,d,'soil',b=.05)
        for i in range(int((d-c)/.75)): z=c+.4+i*.75;p.tube([(x,.09+.03*math.sin(x*9+i),z) for x in np.arange(a+.2,b-.1,.2)],.12,'soil',8)
        n=int((b-a)/.45)
        for i in range(int((d-c)/.75)):
            for j in range(n):
                if R.random()<.12: continue
                x,z=a+.3+j*.45+R.uniform(-.05,.05),c+.4+i*.75+R.uniform(-.04,.04);q=R.uniform(.09,.16)
                for k in range(9):   # leaves round a heart
                    t=k*.698+R.random();r=q*(1.1 if k%2 else .8);h=[math.cos(t),0,math.sin(t)];side=[-math.sin(t),0,math.cos(t)];V=[]
                    for u in(0,.5,1):
                        for w in(-.5,0,.5): f=q*1.0*math.sin(math.pi*(.2+.65*u))*w*1.6;V.append([x+h[0]*r*(.2+u)+side[0]*f,.17+q*(.9*u-.75*u*u)+(.03 if w else 0),z+h[2]*r*(.2+u)+side[2]*f])
                    p.add(V,[[0,1,4,3],[1,2,5,4],[3,4,7,6],[4,5,8,7]],[[(0,0)]*4]*4,'cab',True)
                p.ball((x,.2,z),q*.62,'cab',10)
    # hen house on legs
    a,b,c,d=16.6,18.8,34.5,36.2;[p.box(x,x+.08,-.1,.6,z,z+.08,'gplank') for x in(a,b-.08) for z in(c,d-.08)];p.box(a,b,.55,1.5,c,d,'gplank',b=.01);p.box(a+.3,a+.75,.6,1.05,c-.03,c,'soil')
    for s in(1,-1): p.add([(a-.15,1.45,(c+d)/2-s*1.1),(b+.15,1.45,(c+d)/2-s*1.1),(b+.15,2.05,(c+d)/2),(a-.15,2.05,(c+d)/2)],[[0,1,2,3] if s>0 else [3,2,1,0]],[[(0,0),(2,0),(2,1),(0,1)]],'gplank')
    p.add([(a+.3,.6,c),(a+.75,.6,c),(a+.75,0,c-1.1),(a+.3,0,c-1.1)],[[0,1,2,3]],[[(0,0),(.4,0),(.4,1),(0,1)]],'gplank')
    # washing on a line, to the left, out of the way of the hill
    for x in(7.4,7.4): p.tube([(x,-.2,30),(x,2.2,30)],.05,'gplank',8);p.tube([(x,-.2,37),(x,2.2,37)],.05,'gplank',8)
    p.tube([(7.4,2.1-.18*math.sin(math.pi*t),30+7*t) for t in np.linspace(0,1,15)],.008,'linen',5)
    for i,(z,w,h,m) in enumerate(((30.7,1.3,1.35,'linen'),(32.4,.9,.8,'linen2'),(33.6,1.5,1.3,'linen'),(35.4,.7,.95,'linen'))):
        n=14;V=[];top=lambda z:2.1-.18*math.sin(math.pi*(z-30)/7)
        for j in range(9):
            for k in range(n+1): zz=z+w*k/n;V.append((7.4+.10*(j/8)*math.sin(k*.9+i)+.16*(j/8)**2,top(zz)-h*j/8,zz))
        p.add(V,[[j*(n+1)+k,(j+1)*(n+1)+k,(j+1)*(n+1)+k+1,j*(n+1)+k+1] for j in range(8) for k in range(n)],[[(0,0)]*4]*(8*n),m,True)
    p.make('garden')
    ok=lambda x,z:not(11.9<x<12.85) and not any(a-.1<x<b+.1 and c-.1<z<d+.1 for a,b,c,d in beds)
    g=[q for q in bring('grass_medium_01')+bring('grass_medium_02')];thin(g);P_=[]
    while len(P_)<26000:
        z=13.3+28.2*R.random()**1.5;x=R.uniform(6.9,19.9)
        if ok(x,z): P_.append((x,z))
    scatter(g,P_,R,.45,.95);f=bring('dandelion_01');P_=[(x,z) for x,z in [(R.uniform(7,19.8),13.5+26*R.random()**1.4) for _ in range(160)] if ok(x,z)];scatter(f,P_,R,.6,1)
    s=bring('shrub_02')+bring('shrub_04');thin(s);scatter(s,[(R.choice([7.2,19.4])+R.uniform(-.2,.2),R.uniform(16,41)) for _ in range(16)]+[(R.uniform(7,19.5),41.2) for _ in range(9)],R,.7,1.3)
