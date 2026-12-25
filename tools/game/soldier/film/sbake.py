# The film-look soldier, step 3: one light body, one picture. sbake.py in.blend outdir [size]
import bpy,sys,os,math,json,numpy as np
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);OUT=sys.argv[2];SZ=int(sys.argv[3]);O=bpy.data.objects;sc=bpy.context.scene;vl=bpy.context.view_layer
G={'Human':1.9,'tash':.8,'beard':.7,'Human.eyebrow':1.2,'Human.high-poly':1.0,'Human.short02':.8,'Human.male_casualsuit02':1,'Human.shoes03':.6,'kit':.8,'slouch':1.1,'cap':.9,'rifle':.8};TR={'tash':70,'beard':240,'Human':2100,'Human.eyebrow':90,'Human.high-poly':240,'Human.short02':420,'Human.male_casualsuit02':2900,'Human.shoes03':420,'kit':1150,'slouch':480,'cap':420,'rifle':396}
SC='kit' not in O # a sculpted coat, belt, trousers and boots in one piece (graft.py)
if SC: [d.pop(k) for d in(G,TR) for k in('kit','Human.shoes03')];TR['Human.male_casualsuit02']=4700;TR['Human']=1700;G['Human']=2.6;G['Human.male_casualsuit02']=1.05
if 'Human.eyebrow' in O:
    V=[v.co for v in O['Human.eyebrow'].data.vertices];M=[(abs(c.x),c.z) for c in V] # finer brows: at this size the painted hairs would close into a bar
    for c in V: q=[z for x,z in M if abs(x-abs(c.x))<.006];m=(min(q)+max(q))/2;c.z=m+(c.z-m)*.5;c.y-=.0009
def sel(l): bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in l];vl.objects.active=l[0]
def dec(o,n):
    t=sum(len(p.vertices)-2 for p in o.data.polygons)
    if t>n: m=o.modifiers.new('d','DECIMATE');m.ratio=n/t;m.use_collapse_triangulate=True;sel([o]);bpy.ops.object.modifier_apply(modifier='d')
    else: m=o.modifiers.new('t','TRIANGULATE');sel([o]);bpy.ops.object.modifier_apply(modifier='t')
    print(o.name,t,'->',len(o.data.polygons))
P=[O[n] for n in G]
HI={}
for o in P: # the fine shapes, kept: their folds go into the picture and into the normal map
    h=o.copy();h.data=o.data.copy();h.name='hi_'+o.name;sc.collection.objects.link(h);h.hide_render=True;HI[o.name]=h
for o in P: # drop the inside of eyes: the clear shell in front of the iris
    if o.name=='Human.high-poly':
        import bmesh;b=bmesh.new();b.from_mesh(o.data);seen=set();I=[]
        for f in b.faces:
            if f in seen: continue
            st=[f];c={f}
            while st:
                for e in st.pop().edges:
                    for h in e.link_faces:
                        if h not in c: c.add(h);st.append(h)
            seen|=c;I.append(c)
        print('eye parts',[(len(c),round(min(v.co.y for f in c for v in f.verts),4)) for c in I]);
        if len(I)>2: # per side the foremost part is the shell
            D=[]
            for s in(1,-1):
                q=[c for c in I if s*sum(v.co.x for f in c for v in f.verts)>0];q.sort(key=lambda c:min(v.co.y for f in c for v in f.verts));D+=list(q[0])
            bmesh.ops.delete(b,geom=D,context='FACES')
        b.to_mesh(o.data);b.free()
    dec(o,TR[o.name])
    if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    src=o.data.uv_layers[0].name;q=o.data.uv_layers.new(name='B',do_init=True)
    o.data.uv_layers.active=q
    if o.name in('kit','slouch','cap','rifle','Human.male_casualsuit02'): sel([o]);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(70),island_margin=.0,area_weight=.4);bpy.ops.object.mode_set(mode='OBJECT')
def charts(o): # few big pieces, cut where a tailor would: by limb, front from back; a sculpt's small bumps would tear it into slivers
    import collections;me=o.data;g={x.index:x.name for x in o.vertex_groups};dom=[g[max(v.groups,key=lambda e:e.weight).group] if v.groups else '' for v in me.vertices];n=np.array([p.normal[:] for p in me.polygons]);ar=np.array([p.area for p in me.polygons]);E={}
    for p in me.polygons:
        for k in p.edge_keys: E.setdefault(k,[]).append(p.index)
    NB=[[] for _ in me.polygons]
    for q in E.values():
        if len(q)==2: NB[q[0]].append(q[1]);NB[q[1]].append(q[0])
    m=n*ar[:,None]
    for _ in range(6): m=np.array([m[i]+m[NB[i]].sum(0) if NB[i] else m[i] for i in range(len(m))]);m/=np.linalg.norm(m,axis=1,keepdims=True)+1e-12;m*=ar[:,None]**.5
    R_=lambda b:b if b.startswith(('upperarm','lowerarm','thigh','calf','foot')) else 'foot'+b[4:] if b.startswith('ball') else 'lowerarm'+b[4:] if b.startswith('hand') else 'trunk'
    L=[]
    for p in me.polygons:
        t=collections.Counter(R_(dom[v]) for v in p.vertices).most_common(1)[0][0];a=m[p.index];x=abs(a[2])>1.1*max(abs(a[0]),abs(a[1]));up=t.startswith(('upperarm','lowerarm'))
        L.append((t,('u' if a[2]>0 else 'd') if up else ('U' if a[2]>0 else 'D') if x else ('f' if a[1]<0 else 'b')))
    for need in(8,25,60): # small islands join the neighbour they touch most
        seen=[-1]*len(L);C_=[]
        for i in range(len(L)):
            if seen[i]>=0: continue
            st=[i];seen[i]=len(C_);c=[i]
            while st:
                for j in NB[st.pop()]:
                    if seen[j]<0 and L[j]==L[i]: seen[j]=seen[i];st.append(j);c.append(j)
            C_.append(c)
        for c in C_:
            if len(c)<need:
                k=collections.Counter(L[j] for i in c for j in NB[i] if L[j]!=L[c[0]])
                if k:
                    w_=k.most_common(1)[0][0]
                    for i in c: L[i]=w_
    for e in me.edges: q=E.get(tuple(sorted(e.vertices)),[]);e.use_seam=len(q)!=2 or L[q[0]]!=L[q[1]]
    sel([o]);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.unwrap(method='MINIMUM_STRETCH',iterations=30,margin=0);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT');print('charts',len(C_),'seams',sum(e.use_seam for e in me.edges))
if SC: charts(O['Human.male_casualsuit02'])
# same density for all, times a wish
for o in P:
    me=o.data;u=np.empty(len(me.loops)*2,'f4');me.uv_layers['B'].data.foreach_get('uv',u);u=u.reshape(-1,2);a=0;A=0
    for p in me.polygons: i=p.loop_start;q=u[i:i+3];a+=abs((q[1]-q[0])[0]*(q[2]-q[0])[1]-(q[1]-q[0])[1]*(q[2]-q[0])[0])/2;A+=p.area
    u*=math.sqrt(A/a)*G[o.name];me.uv_layers['B'].data.foreach_set('uv',u.ravel())
sel(P);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,scale=True,margin_method='FRACTION',margin=.0025);bpy.ops.object.mode_set(mode='OBJECT')
I=bpy.data.images.new('bake',SZ,SZ,float_buffer=True);I.colorspace_settings.name='Non-Color'
for o in P:
    for m in o.data.materials:
        n=m.node_tree;t=n.nodes.get('BK') or n.nodes.new('ShaderNodeTexImage');t.name='BK';t.image=I
        for x in n.nodes: x.select=False
        t.select=True;n.nodes.active=t
        for x in list(n.nodes): # the old layer is what the old pictures use
            if x.type=='TEX_IMAGE' and x is not t and not x.inputs[0].links: uvn=n.nodes.new('ShaderNodeUVMap');uvn.uv_map='UVMap';n.links.new(uvn.outputs[0],x.inputs[0])
            if x.type=='BSDF_PRINCIPLED': [n.links.remove(l) for l in list(x.inputs['Metallic'].links)];x.inputs['Metallic'].default_value=0
for nm,lo in(('Human.short02',(.05,.028,.016)),('Human.eyebrow',(.075,.043,.026))): # where a hair card is see-through its picture is black: at least brown
    for m in O[nm].data.materials:
        n=m.node_tree;b_=next(x for x in n.nodes if x.type=='BSDF_PRINCIPLED')
        i=b_.inputs['Base Color'];q=n.nodes.new('ShaderNodeVectorMath');q.operation='MAXIMUM';q.inputs[1].default_value=lo
        if i.links: n.links.new(i.links[0].from_socket,q.inputs[0])
        n.links.new(q.outputs[0],i)
for m in O['Human'].data.materials: # a matt, quieter skin
    n=m.node_tree;b_=next((x for x in n.nodes if x.type=='BSDF_PRINCIPLED'),None);i=b_.inputs['Base Color']
    if i.links: q=n.nodes.new('ShaderNodeHueSaturation');q.inputs['Saturation'].default_value=.9;q.inputs['Value'].default_value=.80;n.links.new(i.links[0].from_socket,q.inputs['Color']);n.links.new(q.outputs[0],i)
sc.render.engine='CYCLES';b=sc.render.bake;b.margin=5;w=sc.world or bpy.data.worlds.new('w');sc.world=w;w.light_settings.distance=.25
def bake(kind,spp,grp,**k):
    sc.cycles.samples=spp;R=None
    for i,g in enumerate(grp):
        for o in P: o.hide_render=o not in g[1]
        sel(g[0]);bpy.ops.object.bake(type=kind,use_clear=i==0,**k)
    a=np.empty(SZ*SZ*4,'f4');I.pixels.foreach_get(a);return a.reshape(SZ,SZ,4)[...,:3].copy()
man=[o for o in P if o.name not in('slouch','cap','rifle','tash','beard')];M_=[O['tash'],O['beard']];S,C_,R=O['slouch'],O['cap'],O['rifle'];b.cage_extrusion=.02;b.max_ray_distance=.05
def two(kind,spp,**k): # each part from its own fine shape; what stands round it throws its shade
    sc.cycles.samples=spp
    for i,o in enumerate(P):
        n=o.name;near=man+[S] if o in man or o is S else man+[C_] if o is C_ else [R] if o is R else man+M_
        for q in P: q.hide_render=True
        for m,h in HI.items(): h.hide_render=not(O[m] in near)
        o.hide_render=False;h=HI[n];h.hide_render=False;soft=n in('Human.short02','Human.eyebrow')
        if soft: h.hide_render=True;sel([o]);bpy.ops.object.bake(type=kind,use_clear=i==0,**k) # cards: from themselves
        else:
            bpy.ops.object.select_all(action='DESELECT');h.select_set(True);o.select_set(True);vl.objects.active=o;b.cage_extrusion=(.007 if SC else .018) if n=='Human.male_casualsuit02' else .006;b.max_ray_distance=(.016 if SC else .04) if n=='Human.male_casualsuit02' else .014
            bpy.ops.object.bake(type=kind,use_clear=i==0,use_selected_to_active=True,cage_extrusion=b.cage_extrusion,max_ray_distance=b.max_ray_distance,**k)
    a=np.empty(SZ*SZ*4,'f4');I.pixels.foreach_get(a);return a.reshape(SZ,SZ,4)[...,:3].copy()
C=bake('DIFFUSE',8,[([*P],P)],pass_filter={'COLOR'});print('colour',C.mean((0,1)))
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import face
MAN=sys.argv[4] if len(sys.argv)>4 else '';W_=os.environ.get('PORTRAITS','/mnt/project-files/turnwater/people/factory/inbox/soldiers_film/portraits/')
if MAN: C=face.eyes(face.portrait(C,O['Human'],MAN,W_),O['Human.high-poly'],MAN)
def where(*nn,w=6):
    from PIL import ImageDraw,Image as Im
    h=Im.new('L',(SZ,SZ));d=ImageDraw.Draw(h)
    for n in nn:
        U=O[n].data.uv_layers['B'].data
        for p in O[n].data.polygons: q=[(U[i].uv.x*SZ,U[i].uv.y*SZ) for i in p.loop_indices];d.polygon(q,fill=255);d.line(q+q[:1],fill=255,width=w)
    return np.asarray(h)>0
if SC: # leather brown, not red; the trousers a worn drab, not mustard (linear colours)
    k=where('Human.male_casualsuit02',w=14)&~where('Human','rifle','slouch','cap',w=2);q=C[k];l=q@np.array([.3,.6,.1]);sm=lambda a,b,x:np.clip((x-a)/(b-a),0,1);R_,G_,B_=q.T
    le=sm(1.35,1.9,R_/(G_+1e-4))[:,None];mu=(sm(1.35,1.8,G_/(B_+1e-4))*sm(1.7,1.35,R_/(G_+1e-4)))[:,None]
    q=q*(1-le)+l[:,None]*np.array([1.42,.93,.56])*.95*le;q=q*(1-mu)+l[:,None]*(np.array([.95,1.02,.86])*.40 if MAN=='b' else np.array([1.05,1.0,.70])*.62)*mu;wh=(sm(.38,.55,l)*sm(1.5,1.25,R_/(B_+1e-4)))[:,None];q=q*(1-wh)+l[:,None]*np.array([.42,.35,.22])*wh;C[k]=q # buttons and buckle: dull metal, not white
if MAN=='a': # his hair has gone grey
    k=where('Human.short02','Human.eyebrow','tash','beard',w=3);q=C[k];l=q.mean(1,keepdims=True);C[k]=(l*1.9+.05)*np.array([1.0,.97,.93])
AL=np.ones((SZ,SZ),'f4')
for n in('Human.short02','Human.eyebrow','tash','beard'): # where hair is see-through
    for m in O[n].data.materials:
        t=m.node_tree;p_=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');o_=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output);e=t.nodes.new('ShaderNodeEmission');q=p_.inputs['Alpha']
        if q.links: t.links.new(q.links[0].from_socket,e.inputs[0])
        t.links.new(e.outputs[0],o_.inputs[0]);m['back']=1
Q=bake('EMIT',4,[([O[n] for n in('Human.short02','Human.eyebrow','tash','beard')],[O[n] for n in('Human.short02','Human.eyebrow','tash','beard')])]).mean(2)
for n in('Human.short02','Human.eyebrow','tash','beard'):
    for m in O[n].data.materials: t=m.node_tree;p_=next(x for x in t.nodes if x.type=='BSDF_PRINCIPLED');o_=next(x for x in t.nodes if x.type=='OUTPUT_MATERIAL' and x.is_active_output);t.links.new(p_.outputs[0],o_.inputs[0])
from PIL import ImageDraw,Image as Im
hm=Im.new('L',(SZ,SZ));dr=ImageDraw.Draw(hm)
for n in('Human.short02','Human.eyebrow','tash','beard'):
    me=O[n].data;U=me.uv_layers['B'].data
    for p in me.polygons: q=[(U[i].uv.x*SZ,U[i].uv.y*SZ) for i in p.loop_indices];dr.polygon(q,fill=255);dr.line(q+q[:1],fill=255,width=4)
hm=np.asarray(hm)>0;AL[hm]=Q[hm];print('hair seen',AL[hm].mean())
w.light_settings.distance=.25;A=two('AO',24);w.light_settings.distance=.035;A2=two('AO',12)
N=two('NORMAL',4,normal_space='TANGENT')
c=C*np.maximum((.40+.60*np.clip(A,0,1))*(.55+.45*np.clip(A2,0,1)),.5);c=np.clip(c,0,1);s=np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-6)**(1/2.4)-.055)
from PIL import Image
def fill(a,k): # what no face covers takes the colour of its neighbours, so that no seam draws a dark line far off
    if a.shape[0]<4: return np.where(k[...,None]>0,a,(a*k[...,None]).sum((0,1))/max(k.sum(),1e-6))
    h=a.shape[0]//2;w=k.reshape(h,2,h,2).sum((1,3));d=(a*k[...,None]).reshape(h,2,h,2,3).sum((1,3))/np.maximum(w,1e-6)[...,None];d=fill(d,np.minimum(w,1));u=np.repeat(np.repeat(d,2,0),2,1);return a*k[...,None]+u*(1-k[...,None])
K=(C.sum(2)>1e-4).astype('f4');s=fill(s,K*(AL>.3));N=np.where((N.sum(2)>.5)[...,None],N,np.array([.5,.5,1],'f4'))
u8=lambda a:(np.clip(a,0,1)[::-1]*255+.5).astype('u1')
Image.fromarray(np.dstack([u8(s),u8(AL)])).save(OUT+'/film.png');Image.fromarray(u8(N)).save(OUT+'/film_n.png')
REST=eval(sc['REST']);res={}
def dump(k):
    out={}
    for o in P:
        me=o.data;me.calc_loop_triangles();g={x.index:x.name for x in o.vertex_groups};L=len(me.loops);co=np.array([v.co[:] for v in me.vertices]);n=np.array([x.vector[:] for x in me.corner_normals]);u=np.empty(L*2,'f4');me.uv_layers['B'].data.foreach_get('uv',u);u=u.reshape(-1,2);vi=np.array([l.vertex_index for l in me.loops]);W=[{g[e.group]:e.weight for e in v.groups} for v in me.vertices]
        slot=np.full(L,15);mn=[m.name for m in me.materials]
        for p in me.polygons:
            if mn[p.material_index] in('coat','felt'): slot[p.loop_start:p.loop_start+p.loop_total]=8 if mn[p.material_index]=='coat' else 9
        key=np.c_[vi,np.round(u*4096),np.round(n*20),slot];_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel();F=np.array([inv[list(t.loops)] for t in me.loop_triangles])
        q=co[vi[first]];m=n[first];w=o.name=='rifle'
        out[o.name]=dict(P=(q if w else np.c_[q[:,0],q[:,2],-q[:,1]]).round(5).tolist(),N=(m if w else np.c_[m[:,0],m[:,2],-m[:,1]]).round(4).tolist(),UV=np.c_[u[first][:,0],1-u[first][:,1]].round(6).tolist(),W=[W[i] for i in vi[first]],S=slot[first].tolist(),F=F.tolist())
    json.dump(dict(parts=out,rest={a:(b[0],b[2],-b[1]) for a,b in REST.items()}),open(f'{OUT}/film{k}.json','w'));print(k,{a:len(x['F']) for a,x in out.items()})
dump(0)
for k,r in((1,.30),(2,.35)):
    for o in P: m=o.modifiers.new('d','DECIMATE');m.ratio=r if o.name!='rifle' else .6;sel([o]);bpy.ops.object.modifier_apply(modifier='d')
    dump(k)
