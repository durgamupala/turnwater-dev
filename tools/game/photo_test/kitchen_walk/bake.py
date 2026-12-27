# bake.py morning|evening OUT.npy spp size : light as it falls in the day room, on the atlas of uv.py
import bpy,sys,json,numpy as np,math,mathutils,time
mood,out,spp,W=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); J=json.load(open('meta.json')); A=json.load(open('uv.json')); Z=np.load('uv.npz'); P=np.fromfile('P.bin','<f4').reshape(-1,3); I=np.fromfile('I.bin','<u4')
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; B=lambda p:np.stack([p[...,0],-p[...,2],p[...,1]],-1)
K=json.load(open('/tmp/w9/k/info.json')); cube=[]
for k in range(6):
    i=bpy.data.images.load(f'/tmp/w9/k/c{k}_0.png'); i.colorspace_settings.name='Non-Color'; b=np.empty(256*256*4,'f4'); i.pixels.foreach_get(b); m=np.array(K['cube'][k]).reshape(4,4).T; cube.append((b.reshape(256,256,4)[...,:3]**2,m[:3,0],m[:3,1],-m[:3,2]))
def colour(c):
    d=c-np.array([-2.0,1.5,.2]); o=np.full((len(c),3),.3,'f4')
    for b,X,Y,Zz in cube:
        x,y,z=d@X,d@Y,d@Zz; k=(z>1e-3)&(abs(x)<=z)&(abs(y)<=z); o[k]=b[np.clip((y[k]/z[k]*.5+.5)*256,0,255).astype(int),np.clip((x[k]/z[k]*.5+.5)*256,0,255).astype(int)]
    return np.clip(o,.02,.85)
def obj(n,T,uv=None,col=None):
    me=bpy.data.meshes.new(n); N=len(T); me.vertices.add(N*3); me.vertices.foreach_set('co',B(T).astype('f4').ravel()); me.loops.add(N*3); me.loops.foreach_set('vertex_index',np.arange(N*3)); me.polygons.add(N); me.polygons.foreach_set('loop_start',np.arange(N)*3); me.update(calc_edges=True)
    a=me.attributes.new('c','FLOAT_COLOR','FACE'); a.data.foreach_set('color',np.c_[col if col is not None else np.full((N,3),.35),np.ones(N)].astype('f4').ravel())
    if uv is not None: u=me.uv_layers.new(name='l'); u.data.foreach_set('uv',uv.astype('f4').ravel())
    o=bpy.data.objects.new(n,me); S.collection.objects.link(o); return o
rows={o['i']:o for o in A['m']}; T,U,N_=[],[],[]; O=[]; vo=io=v2=i2=t2=0; off={}
for m in A['m']: off[m['i']]=(v2,i2); v2+=m['nv']; i2+=m['ni']
net=None
for m in J['meta']:
    p=P[vo:vo+m['nv']]; ix=I[io:io+m['ni']].reshape(-1,3); vo+=m['nv']; io+=m['ni']
    if m['i'] in rows:
        a,b=off[m['i']]; r=rows[m['i']]; vm=Z['vm'][a:a+r['nv']]; j=Z['ix'][b:b+r['ni']]; t=p[vm][j].reshape(-1,3,3); u=Z['uv'][a:a+r['nv']][j].reshape(-1,3,2)
        if m['i']==445: net=(t,u)
        else: T.append(t); U.append(u)
        rest=None
    elif m['name'] not in ('shade','home'):
        t=p[ix]
        if m['i']==415: c_=t.mean(1); t=t[~((c_[:,0]>-5.9)&(c_[:,0]<5.8)&(abs(c_[:,2])<4.2)&(c_[:,1]<2.75)&(c_[:,1]>.02))&~((t[:,:,0].min(1)>-5.75)&(t[:,:,0].max(1)<-5.3)&(t[:,:,2].min(1)>-2.9)&(t[:,:,2].max(1)<-1.7))]; print('outer kept',len(t),'of',len(ix))
        O.append(t)
T=np.concatenate(T); U=np.concatenate(U); import os
fl=np.ones(len(T),bool) if 'flip' in sys.argv else np.load('flip.npy') if os.path.exists('flip.npy') else np.zeros(len(T),bool); T[fl]=T[fl][:,::-1]; U[fl]=U[fl][:,::-1]
room=obj('room',T,U,colour(T.mean(1))); rest=obj('rest',np.concatenate(O)); 
def soft():
    fn=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]); un=fn/np.maximum(np.linalg.norm(fn,axis=1),1e-12)[:,None]; _,q=np.unique(np.round(T.reshape(-1,3)*2000).astype('i8'),axis=0,return_inverse=True); q=q.ravel(); f3=np.repeat(fn,3,0); s=np.stack([np.bincount(q,f3[:,c]) for c in range(3)],1)[q]; s/=np.maximum(np.linalg.norm(s,axis=1),1e-12)[:,None]; u3=np.repeat(un,3,0); s=np.where(((s*u3).sum(1)>.72)[:,None],s,u3); room.data.normals_split_custom_set(B(s).tolist())
soft()
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,-.55)); gr=bpy.context.object
M=bpy.data.materials.new('m'); M.use_nodes=True; n=M.node_tree; n.nodes.clear(); d=n.nodes.new('ShaderNodeBsdfDiffuse'); at=n.nodes.new('ShaderNodeAttribute'); at.attribute_name='c'; n.links.new(at.outputs['Color'],d.inputs[0]); o=n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(d.outputs[0],o.inputs[0]); im=bpy.data.images.new('L',W,W//2,float_buffer=True); im.colorspace_settings.name='Non-Color'; ti=n.nodes.new('ShaderNodeTexImage'); ti.image=im; n.nodes.active=ti
for q in (room,rest): q.data.materials.append(M)
G=bpy.data.materials.new('g'); G.use_nodes=True; G.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.2,.19,.15,1); gr.data.materials.append(G)
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; g=w.node_tree; bg=g.nodes['Background']
def sun(d,e,c,ang):
    v=mathutils.Vector((d[0],-d[2],d[1])).normalized(); l=bpy.data.lights.new('s','SUN'); l.energy=e; l.color=c; l.angle=math.radians(ang); s=bpy.data.objects.new('s',l); s.rotation_euler=v.to_track_quat('Z','Y').to_euler(); S.collection.objects.link(s); return v
def lamp(p,e,c,r):
    l=bpy.data.lights.new('p','POINT'); l.energy=e; l.color=c; l.shadow_soft_size=r; s=bpy.data.objects.new('p',l); s.location=B(np.array(p,float)).tolist(); S.collection.objects.link(s)
if mood=='morning':
    v=sun((-.778,.545,-.314),22,(1,.88,.72),.6); sky=g.nodes.new('ShaderNodeTexSky'); sky.sky_type='NISHITA'; sky.sun_disc=False; sky.sun_elevation=math.asin(v.z); sky.sun_rotation=math.atan2(v.x,v.y); sky.air_density=1.2; sky.dust_density=2.5; g.links.new(sky.outputs[0],bg.inputs[0])
else: exec(open('evening.py').read())
c=S.cycles; S.render.engine='CYCLES'; c.samples=spp; c.max_bounces=10; c.diffuse_bounces=8; c.sample_clamp_indirect=10; c.use_adaptive_sampling=False
bpy.ops.object.select_all(action='DESELECT'); room.select_set(True); bpy.context.view_layer.objects.active=room; b=S.render.bake; b.use_pass_direct=b.use_pass_indirect=True; b.use_pass_color=False; b.margin=4; b.margin_type='EXTEND'
t=time.time(); bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'}); q=np.empty(W*W//2*4,'f4'); im.pixels.foreach_get(q); q=q.reshape(W//2,W,4)[...,:3]; np.save(out,q.astype('f4')); print('BAKED',round(time.time()-t),'s mean',q.mean((0,1)),'max',q.max())
