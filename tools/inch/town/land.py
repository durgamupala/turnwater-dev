# (run from town.py) ground, gorge, river, small moon
from ground import fbm,sm
def grid(xs,zs,y,mat,name,uvs=1,flip=False,uvf=None):
    X_,Z_=np.meshgrid(xs,zs);Y=y(X_,Z_);n,m=len(xs),len(zs);V=np.stack([X_,-Z_,Y],-1).reshape(-1,3);i=np.arange(n-1);j=np.arange(m-1);I,J=np.meshgrid(i,j);a=(J*n+I).ravel();F=np.stack([a,a+n,a+n+1,a+1],1)
    me=bpy.data.meshes.new(name);me.from_pydata(V.tolist(),[],F.tolist());me.materials.append(mat);uv=me.uv_layers.new(name='UVMap');l=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',l)
    q=V[l];u=(uvf(q[:,0],-q[:,1]) if uvf else np.stack([q[:,0]/uvs,q[:,1]/uvs],1));uv.data.foreach_set('uv',u.astype('f4').ravel());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.update()
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return o
def pic(name,file,size=None,tile=None):   # a big picture from above, with a small one for the close grain
    m=bpy.data.materials.new(name);m.use_nodes=True;t=m.node_tree;b=t.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=.92;b.inputs['Specular IOR Level'].default_value=.25;i=t.nodes.new('ShaderNodeTexImage');i.image=bpy.data.images.load(file);i.extension='EXTEND';t.links.new(i.outputs[0],b.inputs['Base Color'])
    if tile:
        c=t.nodes.new('ShaderNodeTexCoord');k=t.nodes.new('ShaderNodeMapping');k.inputs['Scale'].default_value=(1/tile[1],)*3;t.links.new(c.outputs['Object'],k.inputs[0]);j=t.nodes.new('ShaderNodeTexImage');j.image=bpy.data.images.load(tile[0]);j.image.colorspace_settings.name='Non-Color';t.links.new(k.outputs[0],j.inputs[0]);q=t.nodes.new('ShaderNodeNormalMap');q.space='OBJECT' if False else 'TANGENT';q.inputs[0].default_value=1.0;q.uv_map='UVMap';t.links.new(j.outputs[0],q.inputs[1]);t.links.new(q.outputs[0],b.inputs['Normal'])
    return m
def ax(lo,hi,step,far,grow=1.18):
    a=list(np.arange(lo,hi+1e-6,step));s=step
    while a[-1]<far[1]: s*=grow;a.append(min(a[-1]+s,far[1]))
    s=step
    while a[0]>far[0]: s*=grow;a.insert(0,max(a[0]-s,far[0]))
    return np.array(a)
near=pic('ground_near',W+'/town/near.png',tile=(X+'aerial_grass_rock_nor.jpg',9));far=pic('ground_far',W+'/town/far.png',tile=(X+'aerial_grass_rock_nor.jpg',25))
uvN=lambda x,z:np.stack([(x-NEAR[0])/(NEAR[1]-NEAR[0]),1-(z-NEAR[2])/(NEAR[3]-NEAR[2])],1);uvF=lambda x,z:np.stack([(x-FAR_[0])/(FAR_[1]-FAR_[0]),1-(z-FAR_[2])/(FAR_[3]-FAR_[2])],1)
edge=lambda x,s:(fbm(x,x*0+s,14,4,5)-.45)*2.6*sm(6,16,np.abs(x+40))   # the edge of the rock is not a ruler line
xs=ax(-230,270,6,(-1100,1100));
def strip(z0,z1,n,name,mat,uvf,x=xs,p=1.0):
    k=np.linspace(0,1,n)**p;X_=x;zz=lambda x,t:z0(x)*(1-t)+z1(x)*t
    V=[];
    for t in k: z=zz(X_,t);V+=np.stack([X_,-z,height(X_,z)*1.0],1).tolist()
    m=len(X_);F=[[j*m+i,(j+1)*m+i,(j+1)*m+i+1,j*m+i+1] for j in range(n-1) for i in range(m-1)];me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.materials.append(mat);V=np.array(V);uv=me.uv_layers.new(name='UVMap');l=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',l);q=V[l];uv.data.foreach_set('uv',uvf(q[:,0],-q[:,1]).astype('f4').ravel());me.polygons.foreach_set('use_smooth',[True]*len(F));me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return o
c0=lambda v:(lambda x:x*0+v);xn=np.arange(-230,270.1,10.0 if GAME else 5.0)
E0=lambda x:112.3+edge(x,1.0);E1=lambda x:147.7-edge(x,7.0)
strip(c0(-160),E0,14 if GAME else 42,'ground_belmar',near,uvN,xn);strip(E1,c0(340),12 if GAME else 34,'ground_halden',near,uvN,xn)
xl=xs[xs<=-230];xr=xs[xs>=270]
for n,x in(('w',xl),('e',xr)): strip(c0(-160),E0,20,'far_b'+n,far,uvF,x);strip(E1,c0(340),16,'far_h'+n,far,uvF,x)
xf=ax(-40,110,15 if GAME else 5,(-1100,1100),1.12);strip(c0(340),c0(1100),44 if GAME else 110,'far_hill',far,uvF,xf,1.35);strip(c0(-1100),c0(-160),36,'far_back',far,uvF,xs,.75)
# the rock walls of the gorge: hung from the edge, pushed out and in by noise
MAT['rock']=ph('rock_face_03',13,bump=1.6,tint=(.95,.97,.95));MAT['bed']=ph('rocky_terrain_02',7);rk=shapes.material('rock')
def cliff(E,s,name):
    x=ax(-150,170,5 if GAME else 2.4,(-1100,1100),1.15);n=16 if GAME else 26;V=[];U=[];d0=np.linspace(0,1,n)
    for j,t in enumerate(d0):
        y=-59.5*t;lean=(2+7*t**1.3)*s;b=(fbm(x*1.0+y*.35,y*2.2+s*50,17,5,61)-.45)*9*min(1,t*5)+np.floor(fbm(x,y*0+s*9,30,2,71)*5+t*6)%2*1.1*min(1,t*4);z=E(x)+lean+b*s*.7;q=(y+(height(x,z) if j==0 else 0));V+=np.stack([x,-z,q+0*x],1).tolist();U+=np.stack([x/14,y/14+0*x],1).tolist()
    m=len(x);F=[([j*m+i,(j+1)*m+i,(j+1)*m+i+1,j*m+i+1] if s>0 else [j*m+i,j*m+i+1,(j+1)*m+i+1,(j+1)*m+i]) for j in range(n-1) for i in range(m-1)];me=bpy.data.meshes.new(name);me.from_pydata(V,[],F);me.materials.append(rk);uv=me.uv_layers.new(name='UVMap');l=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',l);uv.data.foreach_set('uv',np.array(U)[l].astype('f4').ravel());me.polygons.foreach_set('use_smooth',[True]*len(F));me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
cliff(E0,1,'cliff_belmar');cliff(E1,-1,'cliff_halden')
xb=ax(-150,170,12 if GAME else 4,(-1100,1100),1.2);grid(xb,np.linspace(116,144,15),lambda x,z:-60.6+3.4*sm(4,12,np.abs(z-130+4*np.sin(x/37)))*1.0+(fbm(x,z,8,3,81)-.5)*1.4,shapes.material('bed'),'river_bed',7)
wt=bpy.data.materials.new('water');wt.use_nodes=True;b=wt.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(.012,.022,.02,1);b.inputs['Roughness'].default_value=.07;nt=wt.node_tree;nn=nt.nodes.new('ShaderNodeTexNoise');nn.inputs['Scale'].default_value=1.3;nn.inputs['Detail'].default_value=5;bp=nt.nodes.new('ShaderNodeBump');bp.inputs[0].default_value=.25;cc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(cc.outputs['Object'],nn.inputs[0]);nt.links.new(nn.outputs[0],bp.inputs['Height']);nt.links.new(bp.outputs[0],b.inputs['Normal'])
grid(xb,np.linspace(114,146,5),lambda x,z:x*0-59.3,wt,'river',10)
