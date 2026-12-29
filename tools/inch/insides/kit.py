"""Rooms for the later scenes of An Inch. A room is one file (hall.py, ward.py ...): it says what stands where in the map's metres, finish() lights it and packs it.
    begin('hall',px=2048); W=M('brick',(.2,.1,.07)); p=Part(); p.box(...); still(p,'hall_w'); own(p,'door',pivot=(x,y,z)); model('barrel_stove','stove',(x,y,z),size=(w,h,d)); lamp(...); sky(...); sun(...); glow(p,'pane',(1,1,1),3); finish()
Out: game/public/inch/insides/NAME.{json,bin,ktx2} and game/src/inch/things/insides/NAME.ts (its hard edges, measured from the shapes, so the two cannot differ). LIGHT=0 packs again without lighting, SPP=16 is a quick try."""
import sys,os,json,math,time,subprocess,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[HERE,HERE+'/../kitchen']
import bpy,mathutils,shapes,surfaces_names as SN
from shapes import Part,MAT,R
W=os.environ.get('WORK','/home/user/w');ROOT=os.path.abspath(HERE+'/../../..');GAME=ROOT+'/game/public/inch/insides';SRC=ROOT+'/game/src/inch/things/insides'
_box=Part.box
def _up(s,x0,x1,y0,y1,z0,z1,mat,**k):   # courses of bricks and tiles always lie level
    if mat.split('|')[0] in('brick','whitebrick','glaze','plaster') : k['grain']='y'
    return _box(s,x0,x1,y0,y1,z0,z1,mat,**k)
Part.box=_up
ALB={};HARD={};LIGHTS=[];ROOM={};t0=time.time()
TILE=dict(plaster=1.7,brick=1.3,whitebrick=1.5,floor=2.2,planks=1.6,pine=1.1,darkwood=1.1,paint=.9,iron=.9,rivet=1.2,rust=1.,steel=.5,brass=.5,linen=.4,wool=.35,tiles=1.2,concrete=2.,leather=.5,paper=1.,coal=.9,glaze=1.2)
GRAIN=dict(floor='u',pine='u',planks='v',darkwood='v',steel='u')
ROUGH=dict(paint=.45,iron=.5,rivet=.5,steel=.28,brass=.25,tiles=.3,leather=.5,floor=.6,pine=.6,whitebrick=.6,glaze=.25)
def begin(name,px=1024): bpy.ops.wm.read_factory_settings(use_empty=True);ROOM.update(name=name,px=px,sky=(0,(1,1,1)),sun=None)
def M(kind,rgb=(.5,.5,.5),size=None):
    n=f"{kind}|{'_'.join('%.4g'%c for c in rgb)}|{size or ''}";MAT[n]=dict(size=size or TILE.get(kind,1),grain=GRAIN.get(kind,'v'),tint=tuple(rgb),rough=.9);ALB[n]=(255 if kind=='flat' else SN.LAYER[kind],tuple(rgb),ROUGH.get(kind,.95));return n
def _hard(id,o,hard):
    if hard is True: bpy.context.view_layer.update();P=np.array([o.matrix_world@v.co for v in o.data.vertices]);lo,hi=P.min(0),P.max(0);HARD[id]=[(lo[0],hi[0],lo[2],hi[2],-hi[1],-lo[1])]
    elif hard=='each':   # several small things in one: an edge for each
        bpy.context.view_layer.update();V=[o.matrix_world@v.co for v in o.data.vertices];B=[]
        for p in o.data.polygons: q=np.array([V[i] for i in p.vertices]);B.append(np.r_[q.min(0),q.max(0)])
        go=True
        while go:   # what touches is one thing
            go=False;N=[]
            for b in B:
                for i,c in enumerate(N):
                    if (b[:3]<=c[3:]+.004).all() and (c[:3]<=b[3:]+.004).all(): N[i]=np.r_[np.minimum(b[:3],c[:3]),np.maximum(b[3:],c[3:])];go=True;break
                else: N.append(b)
            B=N
        HARD[id]=[(b[0],b[3],b[2],b[5],-b[4],-b[1]) for b in B if (b[3:]-b[:3]).max()>.025]
    elif hard: HARD[id]=list(hard)
def _put(p,id,own,hard,pivot=(0,0,0)):
    if not p.V: return None
    o=p.make(id,pivot);o['own']=own;_hard(id,o,hard);return o
def still(p,id,hard=True): return _put(p,id,0,hard)
def both(p,last,e=.003):
    """the last so many faces, thin cloth, are seen and lit from both sides"""
    V=np.array(p.V);n=len(V);N=np.zeros_like(V)
    for f in p.F[-last:]: N[f]+=np.cross(V[f[1]]-V[f[0]],V[f[2]]-V[f[0]])
    N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12;p.V+=(V-N*e).tolist();p.F+=[[n+i for i in f[::-1]] for f in p.F[-last:]];p.UV+=[u[::-1] for u in p.UV[-last:]];p.M+=p.M[-last:];p.S+=p.S[-last:];return p
def own(p,id,pivot=(0,0,0),hard=True): return _put(p,id,1,hard,pivot)
def glow(p,id,rgb,power,hard=False):
    n=f'glow|{id}';m=bpy.data.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(0,0,0,1);b.inputs['Emission Color'].default_value=(*rgb,1);b.inputs['Emission Strength'].default_value=power;ALB[n]=(254,tuple(rgb),1.)
    p.M=[n]*len(p.M);o=_put(p,id,0,hard);o.visible_shadow=False;return o   # the lamp itself stands inside its flame
SC=GAME+'/scans.json'
def _cell(key,img):
    """a place of 512 for this picture in the shared scans (4 a layer); once given it stays"""
    d=json.load(open(SC)) if os.path.exists(SC) else {}
    if key not in d: d[key]=len(d);os.makedirs(GAME,exist_ok=True);json.dump(d,open(SC,'w'))
    f=f'{W}/ins/scan_{key}.png'
    if not os.path.exists(f): from PIL import Image;Image.open(img).convert('RGB').resize((512,512),Image.LANCZOS).save(f)
    return d[key]
def model(name,id,at,size,turn=0,tris=1500,hard=True,own=0):
    g=f'{W}/ph/{name}/{name}.gltf'
    if not os.path.exists(g): print(subprocess.run([sys.executable,HERE+'/../kitchen/get.py','models','1k',name],cwd=W,capture_output=True,text=True).stdout)
    was=set(bpy.data.objects);wm=set(bpy.data.materials);bpy.ops.import_scene.gltf(filepath=g);bpy.context.view_layer.update();new=[o for o in bpy.data.objects if o not in was];L=[]
    for o in new:
        if o.type=='MESH': m=o.matrix_world.copy();o.parent=None;o.matrix_world=mathutils.Matrix();o.data=o.data.copy();o.data.transform(m);L.append(o)
    for o in new:
        if o not in L: bpy.data.objects.remove(o)
    for m in set(bpy.data.materials)-wm:
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None) if m.node_tree else None;k=b.inputs['Base Color'].links if b else ();im=None
        if k:
            n=k[0].from_node
            while n.type!='TEX_IMAGE' and any(i.links for i in n.inputs): n=next(i for i in n.inputs if i.links).links[0].from_node
            im=n.image if n.type=='TEX_IMAGE' else None
        old=m.name;m.name=f'scan|{name}|{old}'
        if b: b.inputs['Metallic'].default_value=0;[m.node_tree.links.remove(l) for l in list(b.inputs['Metallic'].links)]
        if im: ALB[m.name]=(100+_cell(f'{name}_{os.path.basename(im.filepath).split(".")[0]}',bpy.path.abspath(im.filepath)),(1,1,1),.6)
        else: c=b.inputs['Base Color'].default_value if b else (.5,.5,.5);ALB[m.name]=(255,tuple(c[:3]),.6)
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in L];bpy.context.view_layer.objects.active=L[0]
    if len(L)>1: bpy.ops.object.join()
    o=bpy.context.object;o.name=id;k=sum(len(q.vertices)-2 for q in o.data.polygons)
    if k>tris: d=o.modifiers.new('d','DECIMATE');d.ratio=tris/k;bpy.ops.object.modifier_apply(modifier='d')
    if turn: o.data.transform(mathutils.Matrix.Rotation(turn,4,'Z'))
    a=np.empty(len(o.data.vertices)*3);o.data.vertices.foreach_get('co',a);a=a.reshape(-1,3);lo,hi=a.min(0),a.max(0);s=(np.array([size[0],size[2],size[1]])/np.maximum(hi-lo,1e-6)).min();a=(a-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])*s;o.data.vertices.foreach_set('co',a.ravel());o.data.update();o.location=(at[0],-at[2],at[1]);o['own']=own;_hard(id,o,hard);return o
def lamp(x,y,z,watt,rgb): LIGHTS.append(((x,y,z),watt,rgb));l=bpy.data.lights.new('lamp','POINT');l.energy=watt;l.color=rgb;l.shadow_soft_size=.03;o=bpy.data.objects.new('lamp',l);o.location=(x,-z,y);bpy.context.scene.collection.objects.link(o)
def sky(k,rgb=(1,1,1)): ROOM['sky']=(k,rgb)
def sun(d,k,rgb=(1,1,1)): l=bpy.data.lights.new('sun','SUN');l.energy=k;l.color=rgb;l.angle=.01;o=bpy.data.objects.new('sun',l);o.rotation_euler=mathutils.Vector((d[0],-d[2],d[1])).to_track_quat('-Z','Y').to_euler();bpy.context.scene.collection.objects.link(o)
def _unwrap(O):
    # faces nobody can see from inside or close outside get little room in the light picture
    bpy.context.view_layer.update();V=[];F=[];own_=[]
    for o in O:
        b=len(V);V+=[o.matrix_world@v.co for v in o.data.vertices]
        for p in o.data.polygons: F.append([b+i for i in p.vertices]);own_.append((o,p.index))
    tree=mathutils.bvhtree.BVHTree.FromPolygons(V,F);P=np.array(V);lo,hi=P.min(0),P.max(0);n=lambda a,b:np.linspace(a,b,max(3,int((b-a)/1.8)+1));lo2,hi2=lo+.6,hi-.6
    E=[mathutils.Vector((x,y,z)) for x in n(lo2[0],hi2[0]) for y in n(lo2[1],hi2[1]) for z in (lo[2]+.75,lo[2]+1.65,hi[2]-.75)];R.shuffle(E);E=E[:90];seen={}
    for (o,i),f in zip(own_,F):
        p=o.data.polygons[i];c=o.matrix_world@p.center;nn=p.normal;ok=False;c2=c+nn*.004
        for e in E:
            d=e-c2
            if d@nn<=0: continue
            L=d.length
            if tree.ray_cast(c2,d/L,L)[0] is None: ok=True;break
        seen[(o.name,i)]=ok
    bpy.ops.object.select_all(action='DESELECT')
    for o in O:
        o.data.uv_layers[0].name='UVMap';u=o.data.uv_layers.get('Light') or o.data.uv_layers.new(name='Light');o.data.uv_layers.active=u;o.select_set(True)
        w=[]
        for p in o.data.polygons:
            q=[o.data.vertices[i].co for i in p.vertices];L=max((q[i]-q[i-1]).length for i in range(len(q)));p.select=p.area/max(L,1e-9)>.008;p.hide=not p.select
        if all(p.hide for p in o.data.polygons):
            for p in o.data.polygons: p.hide=False;p.select=True
    bpy.context.view_layer.objects.active=O[0];bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0,area_weight=0,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
    for o in O:   # a whole object nobody sees much of is small, one seen from near is large
        A=sum(p.area for p in o.data.polygons)+1e-9;v=sum(p.area for p in o.data.polygons if seen[(o.name,p.index)])/A;u=o.data.uv_layers['Light'];a=np.empty(len(u.data)*2,'f4');u.data.foreach_get('uv',a);u.data.foreach_set('uv',a*(.35 if v<.02 else 1))
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',margin_method='FRACTION',margin=2.2/ROOM['px'],shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT')
    # thin faces take their light from the nearest seen face of the same thing that looks the same way
    for o in O:
        T=[p for p in o.data.polygons if p.hide];B=[p for p in o.data.polygons if not p.hide]
        for p in o.data.polygons: p.hide=False
        if not T or not B: continue
        me=o.data;C=np.array([p.center for p in B]);Nn=np.array([p.normal for p in B]);u=me.uv_layers['Light'];a=np.empty(len(u.data)*2,'f4');u.data.foreach_get('uv',a);a=a.reshape(-1,2);co=[v.co for v in me.vertices]
        for p in T:
            s=((C-np.array(p.center))**2).sum(1)*(2.2-Nn@np.array(p.normal));q=B[int(np.argmin(s))];li=list(q.loop_indices);m=a[li].mean(0);Q=np.array([co[me.loops[l].vertex_index] for l in li])
            for l in p.loop_indices: k=int(np.argmin(((Q-np.array(co[me.loops[l].vertex_index]))**2).sum(1)));x=a[li[k]];d=m-x;e=np.linalg.norm(d)+1e-9;a[l]=x+d/e*min(e,1.5/ROOM['px'])
        u.data.foreach_set('uv',a.ravel())
def _bake(O):
    S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.max_bounces=7;S.cycles.diffuse_bounces=6;S.cycles.sample_clamp_indirect=8;S.cycles.use_denoising=False;px=ROOM['px'];w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;b=w.node_tree.nodes['Background'];b.inputs[0].default_value=(*ROOM['sky'][1],1);b.inputs[1].default_value=ROOM['sky'][0];w.light_settings.distance=.35
    im=bpy.data.images.new('bake',px,px,float_buffer=True,alpha=True);im.colorspace_settings.name='Non-Color';im.generated_color=(0,0,0,0)
    for m in bpy.data.materials:
        if m.node_tree and m.users: n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;m.node_tree.nodes.active=n;[setattr(q,'select',q==n) for q in m.node_tree.nodes]
        if m.node_tree:   # the scans' own pictures keep to their own places
            for q in list(m.node_tree.nodes):
                if q.type=='TEX_IMAGE' and q.image!=im and not q.inputs[0].links: v=m.node_tree.nodes.new('ShaderNodeUVMap');v.uv_map='UVMap';m.node_tree.links.new(v.outputs[0],q.inputs[0])
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in O];bpy.context.view_layer.objects.active=O[0];spp=int(os.environ.get('SPP','64'))
    for o in O: o.data.uv_layers.active=o.data.uv_layers['Light']
    def go(t,n,**k): S.cycles.samples=n;bpy.ops.object.bake(type=t,margin=0,use_clear=True,**k);a=np.empty(px*px*4,'f4');im.pixels.foreach_get(a);return a.reshape(px,px,4)
    L=go('DIFFUSE',spp,pass_filter={'DIRECT','INDIRECT'});print('light',round(time.time()-t0),flush=True);A=go('AO',24);print('ao',round(time.time()-t0),flush=True);np.savez_compressed(f"{W}/ins/{ROOM['name']}.npz",L=L[...,:3].astype('f2'),A=A[...,0].astype('f2'),m=A[...,3]>0)
def _lightpic():
    from denoise import clean,fill;from PIL import Image
    d=np.load(f"{W}/ins/{ROOM['name']}.npz");a=np.nan_to_num(d['L'].astype('f4'));m=d['m'];a=np.minimum(a,np.percentile(a[m].mean(1),99.9)*2);a=np.maximum(clean(fill(a,m)),0);a=fill(a,m);ao=np.maximum(clean(fill(np.repeat(d['A'].astype('f4')[...,None],3,2),m)),0);ao=fill(ao,m)[...,:1]
    mean=float(a[m].mean());K=float(np.percentile(a[m],99.7));v=np.clip(a/K,0,1)**(1/3)+np.random.default_rng(1).uniform(-.5,.5,a.shape)/255;f=f"{W}/ins/{ROOM['name']}_light.png"
    Image.fromarray((np.clip(np.concatenate([v,ao],-1),0,1)*255+.5).astype('u1'),'RGBA').save(f);out=f"{GAME}/{ROOM['name']}.ktx2"
    q=subprocess.run([W+'/ktx/bin/ktx','create','--format','R8G8B8A8_UNORM','--assign-tf','linear','--encode','uastc','--uastc-quality','1','--zstd','18',f,out],env=dict(os.environ,LD_LIBRARY_PATH=W+'/ktx/lib'),capture_output=True,text=True);print(q.stderr[:300]);return K,mean
def _mesh(o,rel):
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);li=np.empty(n*3,'i4');me.loop_triangles.foreach_get('loops',li);mi=np.empty(n,'i4');me.loop_triangles.foreach_get('material_index',mi);lv=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',lv);co=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    no=np.empty(len(me.loops)*3,'f4');me.corner_normals.foreach_get('vector',no);no=no.reshape(-1,3)[li];uv=np.empty(len(me.loops)*2,'f4');me.uv_layers['UVMap'].data.foreach_get('uv',uv);uv=uv.reshape(-1,2)[li].astype('f8');lu=np.empty(len(me.loops)*2,'f4');me.uv_layers['Light'].data.foreach_get('uv',lu);lu=lu.reshape(-1,2)[li]
    P=co[lv[li]]
    if not rel: P=P+np.array(o.location)
    P=np.stack([P[:,0],P[:,2],-P[:,1]],1);no=np.stack([no[:,0],no[:,2],-no[:,1]],1);lay=np.zeros(n*3,'i4');tint=np.zeros((n*3,4))
    for i,m in enumerate(me.materials):
        k=np.repeat(mi==i,3);l,c,ro=ALB[m.name.rsplit('.',1)[0] if m.name not in ALB else m.name];lay[k]=l;tint[k]=(*c,ro)
        if 100<=l<254: q=l-100;uv[k]=uv[k]%1.0000001;uv[k]=(uv[k]*.988+.006+[q%2,(q//2)%2])/2;lay[k]=100+q//4
    k=lay<100;t=uv.reshape(-1,3,2);f=np.floor(t.min(1,keepdims=True));t=np.where(k.reshape(-1,3)[:,:1,None],t-f,t);uv=t.reshape(-1,2)
    rec=np.zeros(n*3,dtype=[('p','f4',3),('n','i1',4),('u','u2',2),('l','u2',2),('t','u1',4)]);rec['p']=P;rec['n'][:,:3]=np.round(no*127);rec['n'][:,3]=0;rec['u']=np.round(np.where(k[:,None],uv/32,uv).clip(0,1)*65535);rec['l']=np.round(lu.clip(0,1)*65535);rec['t'][:,:3]=np.round(np.sqrt(tint[:,:3].clip(0,1))*255);rec['t'][:,3]=lay
    return rec
def _pack(O,K,mean):
    b=b'';meta=[];S=[o for o in O if not o['own']];recs=[_mesh(o,False) for o in S];parts=[];at=0
    for o,r in zip(S,recs): parts.append([o.name,at,len(r)]);at+=len(r)
    todo=[('still',np.concatenate(recs),parts,(0,0,0))]+[(o.name,_mesh(o,True),None,(o.location[0],o.location[2],-o.location[1])) for o in O if o['own']]
    for n,r,pt,pv in todo:
        u,ix=np.unique(r,return_inverse=True);d=dict(id=n,n=len(u),i=len(ix),at=len(b),pivot=[round(float(x),4) for x in pv])
        if pt: d['parts']=pt
        for k in('p','n','u','l','t'): b+=np.ascontiguousarray(u[k]).tobytes()
        b+=ix.astype('u4').tobytes();meta.append(d)
    G=[dict(p=[round(x,3) for x in p],c=[round(w*c/90,3) for c in rgb]) for p,w,rgb in sorted(LIGHTS,key=lambda q:-q[1])[:2]]
    json.dump(dict(k=K,mean=mean,lamps=G,meshes=meta),open(f"{GAME}/{ROOM['name']}.json",'w'),separators=(',',':'),default=float);open(f"{GAME}/{ROOM['name']}.bin",'wb').write(b);print('triangles',sum(d['i'] for d in meta)//3,'corners',sum(d['n'] for d in meta),'bin',round(len(b)/1e6,2),'MB')
    L=[];mv={o.name for o in O if o['own']}
    for id,bs in HARD.items():
        for j,(x0,x1,y0,y1,z0,z1) in enumerate(bs):
            s=[x1-x0,y1-y0,z1-z0]
            if min(s)<1e-4: s=[max(.004,q) for q in s]
            kind='move' if id in mv else 'wall' if s[1]>1.8 and min(s[0],s[2])<.45 and max(s[0],s[2])>.6 or max(s[0],s[2])>4 else 'heavy';e=dict(id=id if len(bs)==1 else f'{id}_{j}',x=round(float(x0+x1)/2,4),y=round(float(y0),4),z=round(float(z0+z1)/2,4),size=[round(float(q),4) for q in s],kind=kind)
            if len(bs)>1: e['of']=id
            L.append(json.dumps(e,separators=(',',':'),default=float).replace('"id":','id:').replace('"x":','x:').replace('"y":','y:').replace('"z":','z:').replace('"size":','size:').replace('"kind":','kind:').replace('"of":','of:').replace('"',"'"))
    os.makedirs(SRC,exist_ok=True);N=ROOM['name'];open(f'{SRC}/{N}.ts','w').write(f"import type {{ Thing }} from '../list';\n/* The hard edges of this room, measured from its shapes by tools/inch/insides/{N}.py. Do not change by hand */\nexport const {N}: Thing[] = [\n  "+',\n  '.join(L)+',\n];\n')
def scans():
    from PIL import Image
    d=json.load(open(SC)) if os.path.exists(SC) else {};n=(len(d)+3)//4;F=[]
    if not d: return
    for l in range(max(n,2)):
        A=Image.new('RGB',(1024,1024),(128,128,128))
        for k,i in d.items():
            if i//4==l and os.path.exists(f'{W}/ins/scan_{k}.png'): A.paste(Image.open(f'{W}/ins/scan_{k}.png'),((i%2)*512,(1-(i//2)%2)*512))   # row 0 of the picture is the top, v 1
        f=f'{W}/ins/scans_{l}.png';A.transpose(Image.FLIP_TOP_BOTTOM).save(f);F.append(f)
    q=subprocess.run([W+'/ktx/bin/ktx','create','--assign-tf','srgb','--generate-mipmap','--encode','basis-lz','--clevel','2','--qlevel','255','--format','R8G8B8_SRGB','--layers',str(len(F)),*F,GAME+'/scans.ktx2'],env=dict(os.environ,LD_LIBRARY_PATH=W+'/ktx/lib'),capture_output=True,text=True);print('scans',len(d),q.stderr[:300])
def finish():
    O=[o for o in bpy.data.objects if o.type=='MESH' and 'own' in o];[print('STRAY',o.name) for o in bpy.data.objects if o.type=='MESH' and 'own' not in o];keep=os.environ.get('LIGHT')=='0'
    for o in O:
        if not o.data.uv_layers: o.data.uv_layers.new(name='UVMap')
    _unwrap(O);print('unwrapped',round(time.time()-t0),flush=True)
    if not keep: _bake(O)
    K,mean=_lightpic();_pack(O,K,mean);print(ROOM['name'],'done',round(time.time()-t0),'s K',K,'mean',mean,flush=True)
