# how the room was lived in: wear.py U.blend OUT.npy [px]. One number for each point of the light picture: under .5 = dirt, soot, damp, shade in cracks; over .5 = rubbed pale, scrubbed, chalky. Goes into the fourth channel of light_*.png (lightpic.py)
import bpy,sys,os,time,numpy as np;from scipy.ndimage import map_coordinates as MC,distance_transform_edt as D,gaussian_filter as G
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]));N=int(sys.argv[3]) if len(sys.argv)>3 else 2048;S=bpy.context.scene;t0=time.time()
O=[o for o in bpy.data.objects if o.type=='MESH' and o.get('lit')==1]
# --- shade in corners: tells where dirt gathers and edges get rubbed
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;w=bpy.data.worlds.new('w');S.world=w;w.light_settings.distance=.16
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type=='MESH' and o.get('lit')!=1 and o.name not in('front_door','drawer1','drawer2','drawer3','cupboard1','cupboard2','stove_door','oven_door'): o.hide_render=True
for o in O: o.select_set(True);o.data.uv_layers.active=o.data.uv_layers['Light']
bpy.context.view_layer.objects.active=O[0];im=bpy.data.images.new('ao',N,N,float_buffer=True,alpha=True);im.colorspace_settings.name='Non-Color';im.generated_color=(0,0,0,0)
for m in bpy.data.materials:
    if m.node_tree: n=m.node_tree.nodes.new('ShaderNodeTexImage');n.image=im;m.node_tree.nodes.active=n
CA=sys.argv[2][:-4]+'_ao.npy'  # kept, so that the marks can be changed quickly; thrown away when the room is newer
if os.path.exists(CA) and os.path.getmtime(CA)>os.path.getmtime(sys.argv[1]): AO=np.load(CA).astype('f4')
else:
    bpy.ops.object.bake(type='AO',margin=0,use_clear=True);a=np.empty(N*N*4,'f4');im.pixels.foreach_get(a);a=a.reshape(N,N,4);AO=np.where(a[...,3]>0,a[...,0],1);np.save(CA,AO.astype('f2'))
print('ao',time.time()-t0,flush=True)
# --- where in the room each point lies
P=np.zeros((N,N,3),'f4');Q=np.zeros((N,N,3),'f4');ID=np.full((N,N),-1,'i2');MA=np.full((N,N),-1,'i2');mats=[m.name for m in bpy.data.materials]
for k,o in enumerate(O):
    me=o.data;me.calc_loop_triangles();M=np.array(o.matrix_world);u=np.empty(len(me.loops)*2,'f4');me.uv_layers['Light'].data.foreach_get('uv',u);u=u.reshape(-1,2)*N-.5;v=np.array([x.co for x in me.vertices])@M[:3,:3].T+M[:3,3];v=np.stack([v[:,0],v[:,2],-v[:,1]],1);sl=[mats.index(m.name) for m in me.materials]
    for t in me.loop_triangles:
        q=u[list(t.loops)];lo=np.maximum(np.floor(q.min(0)-.7).astype(int),0);hi=np.minimum(np.ceil(q.max(0)+.7).astype(int)+1,N)
        if (hi<=lo).any(): continue
        e1,e2=q[1]-q[0],q[2]-q[0];d=e1[0]*e2[1]-e1[1]*e2[0]
        if abs(d)<1e-9: continue
        X,Y=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1]));x,y=X-q[0,0],Y-q[0,1];b=(x*e2[1]-y*e2[0])/d;c=(y*e1[0]-x*e1[1])/d;eps=.75/np.sqrt(abs(d));m=(b>-eps)&(c>-eps)&(b+c<1+eps)
        if not m.any(): continue
        p=v[list(t.vertices)];yy,xx=Y[m],X[m];b,c=b[m][:,None],c[m][:,None];P[yy,xx]=p[0]*(1-b-c)+p[1]*b+p[2]*c;n=t.normal;Q[yy,xx]=(n[0],n[2],-n[1]);ID[yy,xx]=k;MA[yy,xx]=sl[t.material_index]
print('places',time.time()-t0,flush=True)
np.savez(sys.argv[2][:-4]+'_pos.npz',P=P,Q=(Q*127).astype('i1'),ID=ID)  # lightpic.py pools dark walls with it
if os.environ.get('ONLYPOS'): os._exit(0)
r=np.random.default_rng(11);g=r.standard_normal((64,64,64)).astype('f4');X,Y,Z=P[...,0],P[...,1],P[...,2]
def ns(f,a=(1,1,1),o=0): v=MC(g,[(X*f*a[0]+o)%64,(Y*f*a[1]+o*1.7)%64,(Z*f*a[2]+o*2.3)%64],order=1,mode='grid-wrap');return v
def fb(f,a=(1,1,1),o=0): return (ns(f,a,o)+.6*ns(f*2.1,a,o+9)+.4*ns(f*4.3,a,o+17)+.25*ns(f*9,a,o+23))/.95/1.3
s=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1));bump=lambda d,w_:np.exp(-(d/w_)**2)
def seg(px,pz,a,b): a,b=np.array(a),np.array(b);d=b-a;t=np.clip(((px-a[0])*d[0]+(pz-a[1])*d[1])/(d@d),0,1);return np.hypot(px-a[0]-t*d[0],pz-a[1]-t*d[1])
is_=lambda *n:np.isin(ID,[i for i,o in enumerate(O) if o.name.startswith(n)]);mat=lambda *n:np.isin(MA,[i for i,m in enumerate(mats) if m.startswith(n)])
T=np.zeros((N,N),'f4');dirt=lambda v:np.negative(v);f=.3
T-=.55*(1-s(.25,.95,AO))*(1.0+.35*fb(6));  # corners and joints hold the dirt everywhere
# floor: walked pale from the door round the table to stove, sink and dresser; dark along the walls, wet by the sink, black by the stove
fl=is_('kitchen_floor');way=np.min([seg(X,Z,a,b) for a,b in(((12.8,7.7),(12.7,9.2)),((12.7,9.2),(11.85,9.05)),((11.85,9.05),(11.75,9.6)),((12.7,9.2),(13.75,9.6)),((13.75,9.6),(13.8,10.7)),((13.8,10.7),(13.6,11.8)),((13.6,11.8),(12.3,12.0)),((12.3,12.0),(11.6,12.1)))],0);edge=np.minimum.reduce([X-10.8,14.8-X,Z-7.65,12.65-Z])
grain=ns(9,(9,1,.35),3);w_=.42*bump(way,.34)*(1+.35*fb(3)+.2*grain)-.30*np.exp(-np.maximum(edge,0)/.10)*(1+.4*fb(5))-.45*bump(np.hypot(X-11.62,Z-9.0),.26)*(1+.5*fb(8))-.28*bump(np.hypot(X-11.55,Z-12.2),.3)*(.7+.6*s(-.2,.5,fb(4,o=5)))-.30*s(.75,1.5,fb(3.2,o=31))-.34*s(1.35,1.6,ns(14,(1,1,1),41))+.10*grain+.06*fb(22,(6,1,1),2)
T=np.where(fl,T+w_,T)
# plaster: smoke over the stove and round the pipe, brown under the ceiling, hands beside the door, damp under the window sill, old mends, cracks from the corners of door and window
pl=mat('plaster');smoke=bump(Z-9.0,.42+.25*s(1.2,2.9,Y))*np.exp(-np.maximum(X-10.8,0)/.45)*(.35+.65*s(1.15,2.7,Y));w_=-.62*smoke*(1+.35*fb(2.2))-.30*s(2.45,3.05,Y)*(1+.4*fb(1.6))-.15*bump(np.hypot(X-13.42,Y-1.42),.17)*(Z<7.8)*(1+.6*fb(7))-.12*s(1.45,1.25,Y)*(1+.5*fb(4))+.13*fb(.9)+.07*fb(3.1,o=3)+.03*fb(16,o=5)
mend=s(.95,1.05,fb(1.15,o=12))*s(1.3,1.5,Y);w_+=.20*mend-.16*bump(fb(1.15,o=12)-1.0,.045)*s(1.3,1.5,Y)
w_-=.18*s(.2,1.2,ns(7,(1,.12,1),7))*s(2.0,1.3,Y)*bump(X-10.8,.05)*(Z>11.6)      # water ran down by the tap
def crack(plane,at,p0,ang,L,seed):
    rr=np.random.default_rng(seed);pts=[np.array(p0,float)];a=ang
    while L>0: l=rr.uniform(.03,.09);a+=rr.normal(0,.38);a=a*.9+ang*.1;pts.append(pts[-1]+l*np.array([np.cos(a),np.sin(a)]));L-=l
    H=X if plane=='z' else Z;m=pl&(abs((Z if plane=='z' else X)-at)<.03);d=np.full(m.sum(),9.);h,y=H[m],Y[m]
    for i,(q,e) in enumerate(zip(pts,pts[1:])): d=np.minimum(d,seg(h,y,q,e)+.0012*i/len(pts))
    o=np.zeros((N,N),'f4');fade=np.clip(.6+.7*ns(5,o=seed)[m],.12,1);o[m]=np.exp(-(d/.0045)**2)*.40*fade+.05*np.exp(-(d/.03)**2);return o
for c in(('z',7.65,(12.3,2.4),2.2,.75,1),('z',12.65,(11.65,2.62),2.3,.5,3),('z',12.65,(13.15,2.62),1.0,.45,4),('z',12.65,(13.15,1.12),-.9,.3,5),('x',14.8,(9.05,3.0),-1.9,.95,6)): w_-=crack(*c)
for q in((14.8,2.02,9.75),(14.8,1.86,8.6),(10.8,1.9,8.1)): w_-=.6*bump(np.sqrt((X-q[0])**2+(Y-q[1])**2+(Z-q[2])**2),.006)   # old nail holes
T=np.where(pl,T+w_,T)
# painted boards: kicked and mopped at the foot, splashed by the sink, greasy where hands go, rubbed on the rail
sg=mat('sage');run=ns(26,(1,.05,1),19);w_=-.34*s(.52,.30,Y)*(1+.4*fb(5))-.22*bump(np.hypot(np.hypot(X-10.8,Z-12.2),Y-1.0),.45)*(1+.6*run)-.40*bump(Z-9.0,.5)*np.exp(-np.maximum(X-10.8,0)/.15)*(1+.3*fb(4))-.22*bump(np.hypot(X-13.45,Y-1.15),.2)*(Z<7.8)+.26*s(1.235,1.262,Y)*s(-.5,.8,fb(5,o=8))+.10*fb(1.3,o=2)+.06*run+.30*s(1.5,1.9,fb(9,(1,.5,1),14))*s(.75,.35,Y)
T=np.where(sg,T+w_,T)
# table, benches, shelf: scrubbed pale where one works and sits, dark at the rims, rings of cups, cuts by the bread
ta=is_('table')&mat('oak');top=ta&(Q[...,1]>.8)&(Y>1.03);grain=ns(16,(9,1,.25),13);rim=np.minimum(.4-abs(X-12.4),.75-abs(Z-10.6))
w_=.34*s(.0,.16,rim)*(1+.25*fb(3,o=4))-.20*s(.05,.0,rim)*(1+.5*fb(9))+.09*grain-.26*s(1.0,1.6,fb(3.4,o=21))
for x,z,q,k in((12.63,10.42,.041,.34),(12.21,10.78,.044,.30),(12.27,10.71,.044,.18),(12.55,9.72,.05,.26),(12.6,11.18,.039,.24)): d=np.hypot(X-x,Z-z);w_-=k*bump(d-q,.0055)*(.4+.6*s(-.7,.4,ns(20,o=q*100)))+.05*k*(d<q)
rr=np.random.default_rng(4)
for _ in range(46): x,z,a_,l=12.42+rr.normal(0,.12),10.0+rr.normal(0,.10),rr.normal(1.57,.35),rr.uniform(.04,.14);d=seg(X,Z,(x,z),(x+l*np.sin(a_),z+l*np.cos(a_)));w_-=np.where(top,.30*np.exp(-(d/.0035)**2),0)
T=np.where(top,T+w_,T);T=np.where(ta&~top,T-.16-.22*s(.55,.3,Y)*(1+.4*fb(7))+.07*fb(5),T)
be=is_('bench');T=np.where(be,T+np.where((Q[...,1]>.8)&(Y>.7),.20*bump(abs(Z-10.6)-.28,.24)*(1+.3*fb(4))-.10+.08*ns(16,(9,1,.25),5),-.20-.25*s(.5,.3,Y)*(1+.4*fb(8))),T)
# stove: ash and rust on the plate, grey where pots are pushed about
st=is_('stove','stove_pipe')&mat('iron');T=np.where(st,T+.16*s(.2,1.3,fb(5,o=6))*(Q[...,1]>.8)+.14*s(.9,1.6,fb(9,(1,.3,1),16))+.10*s(.55,.35,Y)+.05*fb(2.5),T)
cr=mat('cream');T=np.where(cr,T-.10*s(.55,.32,Y)+.08*fb(1.7,o=3)-.10*s(.8,1.5,fb(4.5,o=33)),T)
ce=is_('kitchen_ceiling','beam');T=np.where(ce,T-.45*bump(np.hypot(X-10.95,Z-9.0),.75)-.18*bump(np.hypot(X-12.4,Z-10.6),.35)+.12*fb(1.6),T)
sk=mat('sinkglaze');T=np.where(sk,T-.25*bump(np.hypot(X-11.1,Z-12.3),.09)*(Y<1.0)-.12*s(.4,1.3,fb(6))-.18*bump(X-10.9,.05)*bump(Z-12.3,.03),T)
gl=mat('china','stoneware','bowlblue','enamel','copper');T=np.where(gl,T*.5,T)
v=np.clip(.5+.5*np.clip(T,-.95,.8),0,1);m=ID>=0;_,(iy,ix)=D(~m,return_indices=True);v=v[iy,ix];np.save(sys.argv[2],v.astype('f2'));print('done',time.time()-t0,'mean',v[m].mean(),np.percentile(v[m],[2,25,50,75,98]).round(2))
