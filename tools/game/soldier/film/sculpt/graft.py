# The sculpted coat, belt, trousers and boots on a grown man's proportions, under our own head and with our closed hands.
# graft.py dressed.blend sculpt.glb older|young|round out.blend     dressed.blend = sdress.py's man in a T; figure faces -y, metres
import bpy,sys,math,numpy as np
from mathutils import Vector,Matrix
SRC,GLB,WHO,OUT=sys.argv[1:5];bpy.ops.wm.open_mainfile(filepath=SRC);O=bpy.data.objects;sc=bpy.context.scene;REST={k:np.array(v) for k,v in eval(sc['REST']).items()}
old=set(O);bpy.ops.import_scene.gltf(filepath=GLB);o=next(x for x in O if x not in old and x.type=='MESH');M=np.array(o.matrix_world)
import bmesh
me=o.data;V=np.array([v.co[:] for v in me.vertices]);V=V@M[:3,:3].T+M[:3,3];lo,hi=V.min(0),V.max(0);H=hi[2]-lo[2];V=(V-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])/H*100   # hundredths of his height, from the sole
# where his joints are, read off three views (side, height, depth); left side
LM=dict(older=dict(upperarm=(11,70.8,4),lowerarm=(18.2,57,3.5),hand=(22.1,44.5,-.5),thigh=(6,46,3),calf=(9,24,1),foot=(9.5,6,3),ball=(11.5,2.5,-6),neck=77),
 young=dict(upperarm=(10.2,71,4),lowerarm=(17,58.6,3),hand=(21.8,47,-.5),thigh=(5.5,48,3),calf=(8.5,24,1),foot=(9,6,.5),ball=(10.6,2.5,-8.5),neck=76),
 round=dict(upperarm=(11,70.8,2),lowerarm=(18.2,57.5,0),hand=(22.3,46,-4),thigh=(6,46,0),calf=(9,24,-.5),foot=(9,6,2),ball=(11,2.5,-7),neck=76))[WHO]
P={}
for k,v in LM.items():
    if k!='neck':
        for s,m in('_l',1),('_r',-1): P[k+s]=np.array([m*v[0],v[2],v[1]],float)
S=1.0;tr=lambda a:(a['upperarm_l'][2]-a['thigh_l'][2]);K=tr(REST)/tr(P);print('scale of the trunk',K,'a man of',K*100)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def seg(p,a,b): t=np.clip(((p-a)@(b-a))/((b-a)@(b-a)),0,1);return np.linalg.norm(p-a-t[:,None]*(b-a),axis=1),((p-a)@(b-a))/((b-a)@(b-a))
n=len(V);W={}
add=lambda k,w:W.__setitem__(k,W.get(k,0)+w)
# arm or not: near the sleeve's line, or near the trunk
arm={};EDGE=dict(older=[(40,17),(44,16),(50,14.6),(54,13.9),(57,11.7),(60,11.2),(63,10.7),(69,10.7),(76,10)],young=[(40,17),(44,16),(50,14),(54,13),(57,12),(60,10.2),(63,9.6),(69,9.7),(76,9.2)],round=[(40,17),(44,16),(50,14.5),(54,14.1),(57,13.3),(60,11),(63,10.4),(69,10.4),(76,10)])[WHO] # the line between sleeve and side, seen from the front: height, distance from the middle
for s in '_l','_r':
    side=1 if s=='_l' else -1;x=V[:,0]*side;arm[s]=((x>np.interp(V[:,2],*zip(*EDGE)))&(V[:,2]<78.5)&(V[:,2]>30)).astype(float)
# the mesh's own neighbours, seams joined, to let weights flow over it
key=np.round(V*50).astype(int);_,rep=np.unique(key,axis=0,return_inverse=True);rep=rep.ravel();m_=rep.max()+1
E=np.array([e.vertices[:] for e in me.edges]);PIT=dict(older=61.3,young=62.4,round=61.3)[WHO];side_=arm['_l']+2*arm['_r'];E=E[(side_[E[:,0]]==side_[E[:,1]])|(V[E].max(1)[:,2]>PIT)] # a sleeve that only touches a pouch is cut free of it
A,B=rep[E[:,0]],rep[E[:,1]];deg=np.bincount(np.r_[A,B],minlength=m_).clip(1)
def flow(w,it,k=.5):
    q=np.bincount(rep,w,m_)/np.bincount(rep,minlength=m_)
    for _ in range(it): q=q*(1-k)+k*np.bincount(np.r_[A,B],np.r_[q[B],q[A]],m_)/deg
    return q[rep]
for s in arm: h=(arm[s]>.5).astype(float);arm[s]=np.clip(flow(h,14),0,1)
rest_=1-arm['_l']-arm['_r']
for s in '_l','_r':
    a,b,c=P['upperarm'+s],P['lowerarm'+s],P['hand'+s];t1=seg(V,a,b)[1];t2=seg(V,b,c)[1];e=sm(-.16,.16,t2) ;h=sm(.9,1.06,t2);u=sm(-.22,.42,t1)
    add('hand'+s,arm[s]*e*h);add('lowerarm'+s,arm[s]*e*(1-h));add('upperarm'+s,arm[s]*(1-e)*u);add('clavicle'+s,arm[s]*(1-e)*(1-u))
hz=P['thigh_l'][2];cz=37.6 if WHO!='young' else 39.8;leg=sm(hz+1.5,cz-2.5,V[:,2]);left=sm(-1.6,1.6,V[:,0])
for s,l in('_l',left),('_r',1-left):
    k_=sm(3.2,-3.2,V[:,2]-P['calf'+s][2]);f_=sm(3.4,-1.6,V[:,2]-P['foot'+s][2]);b_=sm(1.6,-1.6,V[:,1]-P['ball'+s][1])*f_
    L=rest_*leg*l;b_=b_*.55;add('thigh'+s,L*(1-k_));add('calf'+s,L*k_*(1-f_));add('foot'+s,L*k_*f_*(1-b_));add('ball'+s,L*k_*f_*b_)
z0,z1=REST['thigh_l'][2],REST['upperarm_l'][2];zz=z0+(V[:,2]-hz)*K;tk=rest_*(1-leg);ch=['pelvis','spine_01','spine_02','spine_03','neck_01'];cut=[(REST[ch[i+1]][2]) for i in range(4)];q=np.ones(n);
for i in range(4): u=sm(cut[i]-.05,cut[i]+.05,zz);add(ch[i],tk*q*(1-u));q=q*u
add('neck_01',tk*q);print('sum',sum(W.values()).min(),sum(W.values()).max())
# where every part goes
def swing(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;X=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+X+X@X/(1+c)
WIDE=dict(upperarm=.94,lowerarm=.94,hand=.9,thigh=.95,calf=.93,foot=.84,ball=.84);TH={}
mid=lambda a:(a['upperarm_l']+a['upperarm_r']+a['thigh_l']+a['thigh_r'])/4
def T(k):
    s=k[-2:];b=k[:-2]
    if b in('upperarm','lowerarm','thigh','calf'):
        c={'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot'}[b]+s;d0,d1=P[c]-P[k],REST[c]-REST[k];R=swing(d0,d1);u=d0/np.linalg.norm(d0);q=np.linalg.norm(d1)/np.linalg.norm(d0);w=K*WIDE[b];R=R@(w*np.eye(3)+(q-w)*np.outer(u,u));return lambda p:(p-P[k])@R.T+REST[k]
    if b=='hand': f=swing(P[k]-P['lowerarm'+s],REST[k]-REST['lowerarm'+s])*K*.9;return lambda p:(p-P[k])@f.T+REST[k]
    if b in('foot','ball'):
        d0,d1=(P['ball'+s]-P['foot'+s])*[1,1,0],(REST['ball'+s]-REST['foot'+s])*[1,1,0];R=swing(d0,d1)@np.diag([K*.84,K*.76,K*.84]);g=REST['foot'+s].copy()
        def f(p,R=R,g=g): q=(p-P['foot'+s])@R.T+g;q[:,2]=p[:,2]*K*.84+SOLE;return q
        return f
    # the trunk: hips and shoulders to ours, depth centred on ours
    c0=np.array([0,(P['thigh_l'][1]+P['upperarm_l'][1])/2,0]);dy=(REST['spine_02'][1]+REST['spine_01'][1])/2-.035;wx=K*.96;wy=K*.93
    if b.startswith('clav'): pass
    return lambda p:np.c_[p[:,0]*wx,(p[:,1]-c0[1])*wy+dy,z0+(p[:,2]-hz)*K]
SOLE=min(v.co.z for v in O['Human.shoes03'].data.vertices);print('sole',SOLE)
# toes that curl up like a clown's come down
for s,m in('_l',1),('_r',-1):
    f=(V[:,2]<12)&(V[:,0]*m>0);y=V[f,1];z=V[f,2];ed=np.linspace(y.min(),y.max(),16);lo_=np.array([z[(y>=a)&(y<=b)].min() if ((y>=a)&(y<=b)).any() else 0 for a,b in zip(ed[:-1],ed[1:])]);lo_=np.where((ed[:-1]+ed[1:])/2<P['ball'+s][1]+2.5,lo_,0);z=z-np.interp(y,(ed[:-1]+ed[1:])/2,lo_)*sm(9,3,z);V[f,2]=z*(1-.27*sm(P['ball'+s][1]+3.5,P['ball'+s][1]-1,y)*sm(11,7,z))
Q=np.zeros_like(V)
for k,w in W.items(): Q+=w[:,None]*T(k)(V)
# the crumpled paint on the older man's back: plain cloth over it; greyer coats take the first one's green
def rows(im): a=np.empty(im.size[0]*im.size[1]*4,'f4');im.pixels.foreach_get(a);return a.reshape(im.size[1],im.size[0],4)
# ---- away with his head, neck and hands: ours are there. By the paint: skin is warm and bright
im=next(i for i in bpy.data.images if any(True for m in me.materials for x in m.node_tree.nodes if x.type=='TEX_IMAGE' and x.image==i and any(l.to_socket.name in('Base Color','Color','A') for l in x.outputs[0].links)));w_,h_=im.size;px=np.empty(w_*h_*4,'f4');im.pixels.foreach_get(px);px=px.reshape(h_,w_,4)
nl=len(me.loops);uv=np.empty(nl*2,'f4');me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);vi=np.empty(nl,'i4');me.loops.foreach_get('vertex_index',vi);c=px[(uv[:,1]*h_).astype(int)%h_,(uv[:,0]*w_).astype(int)%w_,:3];col=np.stack([np.bincount(vi,c[:,i],n) for i in range(3)],1)/np.bincount(vi,minlength=n).clip(1)[:,None]
from PIL import Image as Im,ImageDraw
if WHO=='older':
    bad=(V[:,1]>2)&(V[:,2]>43)&(V[:,2]<51)&(np.abs(V[:,0]+1)<9.5);good=(V[:,1]>2)&(V[:,2]>58)&(V[:,2]<66)&(np.abs(V[:,0]-5)<3);bad&=(np.abs(col-np.median(col[good],0)).max(1)>.035);bad=flow(bad.astype(float),6)>.08
    mk=Im.new('L',(w_,h_));dr=ImageDraw.Draw(mk)
    for p in me.polygons:
        if bad[list(p.vertices)].any(): q=[(uv[i][0]*w_,uv[i][1]*h_) for i in p.loop_indices];dr.polygon(q,fill=255);dr.line(q+q[:1],fill=255,width=3)
    mk=np.asarray(mk)>0;rg=np.random.default_rng(1);g0=np.median(col[good],0);px[mk,:3]=(g0*(1+rg.normal(0,.09,(mk.sum(),1))));print('patched',mk.sum(),g0)
    for i_ in bpy.data.images:
        if i_ is not im and i_.size[0]==w_ and i_.name.startswith('Image_'):
            a=rows(i_)
            if a[...,2].mean()>.8 and a[...,0].mean()<.65: a[mk,:3]=(.5,.5,1);i_.pixels.foreach_set(a.ravel());i_.update();print('smoothed',i_.name)
else:
    a=px[...,:3];sat=(a.max(2)-a.min(2))/np.maximum(a.max(2),1e-3);k=np.clip((.24-sat)/.1,0,1)[...,None]*(a.max(2)<.36)[...,None];px[...,:3]=a*(1-k)+a*np.array([.97,1.04,.94])*k
im.pixels.foreach_set(px.ravel());im.update();im.pack()
skin=((col[:,0]>.42)&(col[:,0]>col[:,2]*1.35)&(col[:,0]>col[:,1]*1.12)).astype(float);skin=flow(skin,3)>.4;N_=LM['neck']
r=np.hypot(V[:,0],V[:,1]-P['upperarm_l'][1]+1)
dead=(V[:,2]>N_+4.6)|(skin&(V[:,2]>N_-7))|(skin&(V[:,2]<52)&(np.abs(V[:,0])>17))
for s in '_l','_r': dead|=(W['hand'+s]>.62)&skin
brown=(col[:,0]>col[:,1]*1.22)&(col[:,0]<.5);dead|=(side_>0)&brown&(V[:,2]<60)&(V[:,2]>48)&(np.abs(V[:,0])<17.5) # what of the pouch stuck to the sleeve
dead|=(V[:,2]>N_+1.2)&(V[:,1]<P['upperarm_l'][1]-3.5)
Fk=np.array([p.vertices[:] for p in me.polygons]);keep=~dead[Fk].any(1)&~((side_[Fk].max(1)!=side_[Fk].min(1))&(V[Fk][:,:,2].max(1)<=PIT))
# only the big pieces stay
lab=np.arange(m_);F2=rep[Fk[keep]]
for _ in range(400):
    l2=lab.copy();mn=lab[F2].min(1)
    for i in range(3): np.minimum.at(l2,F2[:,i],mn)
    l2=l2[l2]
    if (l2==lab).all(): break
    lab=l2
cnt=np.bincount(lab[F2[:,0]],minlength=m_);ok=cnt[lab[F2[:,0]]]>60;print('pieces',np.sort(cnt)[-12:],'faces kept',ok.sum(),'of',len(Fk));kf=np.where(keep)[0][ok]
o.parent=None;o.matrix_world=Matrix();me.vertices.foreach_set('co',Q.astype('f4').ravel());me.normals_split_custom_set_from_vertices([(0,0,0)]*n) if me.has_custom_normals else None
o.vertex_groups.clear()
for k,w in W.items():
    g=o.vertex_groups.new(name=k)
    for i in np.where(w>.004)[0]: g.add([int(i)],float(w[i]),'REPLACE')
bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();ks=set(kf.tolist());bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.index not in ks],context='FACES');bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
dl=bm.verts.layers.deform.verify();ul=bm.loops.layers.uv[0];before=set(bm.faces);es=[e for e in bm.edges if e.is_boundary and max(abs(v.co.x) for v in e.verts)>.13 and e.verts[0].co.z<1.42];seen=set();nh=0
for e0 in es: # close what the cut opened: each hole gets a lid in the colour of its rim
    if e0 in seen or not e0.is_boundary: continue
    st=[e0];loop=[];seen.add(e0)
    while st:
        e=st.pop();loop.append(e)
        for v in e.verts:
            for x in v.link_edges:
                if x.is_boundary and x not in seen: seen.add(x);st.append(x)
    vs=list({v for e in loop for v in e.verts});size=max((a.co-vs[0].co).length for a in vs)
    if size>.25 or any(abs(v.co.x)>REST['hand_l'][0]-.09 for v in vs): continue
    uv0=next(l for l in loop[0].link_faces[0].loops)[ul].uv.copy();ct=sum((v.co for v in vs),Vector())/len(vs);c_=bm.verts.new(ct)
    d={}
    for v in vs:
        for a,b in v[dl].items(): d[a]=d.get(a,0)+b/len(vs)
    for a,b in d.items(): c_[dl][a]=b
    for e in loop:
        l=e.link_loops[0];f=bm.faces.new((l.link_loop_next.vert,l.vert,c_));f.material_index=0
        for q in f.loops: q[ul].uv=uv0
    nh+=1
print('lids',nh)
for m in(1,-1): # the sleeve ends before the wrist, so that a bent hand stays out of it
    xh=REST['hand_l'][0];q=[v for v in bm.verts if v.co.x*m>xh-.12 and v.co.z>1.2]
    if not q: continue
    far=float(np.percentile([v.co.x*m for v in q],99.5));end=xh-.022;yc,zc=REST['hand_l'][1],REST['hand_l'][2];print('cuff',round(far-xh,3))
    sd='_l' if m==1 else '_r';gi={k:(o.vertex_groups.get(k+sd) or o.vertex_groups.new(name=k+sd)).index for k in('lowerarm','hand')}
    e_=[v.co for v in q if v.co.x*m>far-.035];off=[(min(c[i] for c in e_)+max(c[i] for c in e_))/2-REST['hand_l'][i] for i in(1,2)];print('cuff off its wrist by',[round(a,3) for a in off]);xe=REST['lowerarm_l'][0]
    for v in bm.verts: # its middle lies on his wrist
        if v.co.x*m>xe and v.co.z>1.15: t=min(1,(v.co.x*m-xe)/(xh-.05-xe));v.co.y-=off[0]*t;v.co.z-=off[1]*t
    for v in q: # the cuff goes with the forearm alone
        if v[dl].get(gi['hand'],0)>0: v[dl][gi['lowerarm']]=v[dl].get(gi['lowerarm'],0)+v[dl][gi['hand']];del v[dl][gi['hand']]
        t=(v.co.x*m-xh+.12)/(far-xh+.12);v.co.x=m*(xh-.12+min(t,1.05)*(end-xh+.12)) if far>end else v.co.x;w_c=1-.13*min(1,max(0,t))**2;v.co.y=yc+(v.co.y-yc)*w_c;v.co.z=zc+(v.co.z-zc)*w_c
# ---- the breeches: the sculpt blew them up like balloons. Slimmer at the knee, creased where cloth creases, and hanging over the boot tops
dg_={x.index:x.name for x in o.vertex_groups};lw=lambda v:sum(w for i,w in v[dl].items() if dg_[i][:-2] in('thigh','calf','foot'));KZ=REST['calf_l'][2];BT=dict(older=.292,young=.285,round=.292)[WHO]
bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if all(BT-.03<v.co.z<KZ+.36 and lw(v)>.5 for v in e.verts)],cuts=2,use_grid_fill=True);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);bm.normal_update()
rg=np.random.default_rng(dict(older=3,young=5,round=8)[WHO]);ph=rg.uniform(0,6.28,(2,8));ridge=lambda x:1-abs(math.sin(x/2))**.7 # a crease: a round back and a sharp valley
for v in bm.verts:
    if not BT-.03<v.co.z<KZ+.40: continue
    w=lw(v)
    if w<.02: continue
    i=0 if v.co.x>0 else 1;sd=('_l','_r')[i];z=v.co.z;A0,A1=(REST['foot'+sd],REST['calf'+sd]) if z<KZ else (REST['calf'+sd],REST['thigh'+sd]);t=(z-A0[2])/(A1[2]-A0[2]);ax=A0[0]+(A1[0]-A0[0])*t;ay=A0[1]+(A1[1]-A0[1])*t+.004;dx,dy=v.co.x-ax,v.co.y-ay;r=math.hypot(dx,dy);th=math.atan2(dx*(1 if i==0 else -1),-dy) # 0 = in front, outwards positive
    f=float(np.interp(z,[BT-.03,BT,BT+.012,BT+.04,KZ-.08,KZ,KZ+.1,KZ+.2,KZ+.32],[1,.95,.86,.80,.75,.75,.84,.94,1]));p=ph[i];back=.5-.5*math.cos(th);u=z-KZ
    d=.011*math.exp(-(u/.07)**2)*(.25+.75*back)*ridge(u*150+1.6*math.cos(th)+p[0]+.8*math.sin(2*th+p[1]))                     # pressed together behind the knee
    d+=.009*math.exp(-((u-.17)/.12)**2)*ridge(3*th+u*26+p[2]+.7*math.sin(u*31+p[3]))+.008*math.exp(-((u-.02)/.10)**2)*(1-back)*ridge(2*th-u*48+p[4])   # long folds that run slanting from the hip to the inside of the knee
    d+=.010*math.exp(-((z-BT-.075)/.045)**2)*ridge(2*th+u*95+p[5]+.9*math.sin(3*th+p[6]))                                       # slack cloth above the boot
    d+=.013*math.exp(-((z-BT-.022)/.012)**2)*(.75+.25*math.sin(2*th+p[7]))                                                    # and it hangs a little over the top of it
    q=(r*f+d-.004)/max(r,1e-6) if z>BT else f;q=1+(q-1)*min(1,w*1.4);v.co.x=ax+dx*q;v.co.y=ay+dy*q;v.co.z-=.010*math.exp(-((z-BT-.018)/.010)**2)*w
for f in bm.faces: f.smooth=True
bm.to_mesh(me);bm.free()
for m in me.materials: # matt cloth; its own fine normals go through the bake
    m.name='sculpt'
for x in ('Human.male_casualsuit02','kit','Human.shoes03'): bpy.data.objects.remove(O[x],do_unlink=True)
h=O['Human'];b=bmesh.new();b.from_mesh(h.data);wx=REST['hand_l'][0]-.10;nz=REST['neck_01'][2]-.02
bmesh.ops.bisect_plane(b,geom=[*[f for f in b.faces if abs(f.calc_center_median().x)<.13 and f.calc_center_median().z>nz-.05],*[e for e in b.edges if all(abs(v.co.x)<.13 and v.co.z>nz-.08 for v in e.verts)],*[v for v in b.verts if abs(v.co.x)<.13 and v.co.z>nz-.08]],plane_co=(0,0,nz+.004),plane_no=(0,0,1)) # one even ring round his neck
bmesh.ops.delete(b,geom=[f for f in b.faces if not(abs(f.calc_center_median().x)>wx or (f.calc_center_median().z>nz+.004 and abs(f.calc_center_median().x)<.12))],context='FACES')
ed=[e for e in b.edges if e.is_boundary and max(v.co.z for v in e.verts)<nz+.07 and abs(e.verts[0].co.x)<.13];print('neck z',nz,[round(v.co.z,3) for e in ed[:9] for v in e.verts][:9]);g=bmesh.ops.extrude_edge_only(b,edges=ed);vs=[v for v in g['geom'] if isinstance(v,bmesh.types.BMVert)];cx=sum((v.co for v in vs),Vector())/max(1,len(vs))
NC=Vector(REST['neck_01'])
for v in vs: d=Vector((v.co.x-NC.x,v.co.y-NC.y-.012,0));d.normalize();v.co=Vector((NC.x+d.x*.064,NC.y+.012+d.y*.062,nz-.055))
dl=b.verts.layers.deform.verify();ng=h.vertex_groups.find('neck_01');ng=h.vertex_groups.new(name='neck_01').index if ng<0 else ng
for v in vs: v[dl].clear();v[dl][ng]=1
for v in b.verts: # the wrist: forearm behind it, hand before it
    x=abs(v.co.x)-REST['hand_l'][0]
    if -.2<x<.02 and v.co.z>1.2:
        sd='_l' if v.co.x>0 else '_r';t=min(1,max(0,(x+.03)/.045));t=t*t*(3-2*t);a_,b_=[(h.vertex_groups.get(k+sd) or h.vertex_groups.new(name=k+sd)).index for k in('lowerarm','hand')]
        v[dl].clear();v[dl][a_]=1-t;v[dl][b_]=t
UL=b.loops.layers.uv[0]
q_=min((f for f in b.faces if not any(v in vs for v in f.verts) and f.calc_center_median().z>nz+.02),key=lambda f:(Vector((.05,f.calc_center_median().y,nz+.045))-f.calc_center_median()).length+max(0,f.calc_center_median().y-cx.y)) # one plain spot at the side of his neck
SKIN_=sum((l[UL].uv for l in q_.loops),Vector((0,0)))/len(q_.loops);print('neck skin',SKIN_[:])
for f in {f for v in vs for f in v.link_faces}:
    f.material_index=0;f.smooth=True;up=[l for l in f.loops if l.vert not in vs]
    if up:
        for l in f.loops: l[UL].uv=SKIN_
b.normal_update();b.to_mesh(h.data);b.free();print('neck edge',len(ed))
o.name='Human.male_casualsuit02';me.uv_layers[0].name='UVMap'
for x in list(O):
    if x.type=='EMPTY': bpy.data.objects.remove(x)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
