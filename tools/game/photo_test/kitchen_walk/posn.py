# bake.py morning|evening OUT.npy spp size : light as it falls in the day room, on the atlas of uv.py
import bpy,sys,json,numpy as np,math,mathutils,time
mood,out,spp,W='x',None,1,4096; J=json.load(open('meta.json')); A=json.load(open('uv.json')); Z=np.load('uv.npz'); P=np.fromfile('P.bin','<f4').reshape(-1,3); I=np.fromfile('I.bin','<u4')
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
    else: O.append(p[ix])
T=np.concatenate(T); U=np.concatenate(U); room=obj('room',T,U,colour(T.mean(1))); rest=obj('rest',np.concatenate(O)); 
bpy.ops.mesh.primitive_plane_add(size=300,location=(0,0,-.55)); gr=bpy.context.object
M=bpy.data.materials.new('m'); M.use_nodes=True; n=M.node_tree; n.nodes.clear(); d=n.nodes.new('ShaderNodeBsdfDiffuse'); at=n.nodes.new('ShaderNodeAttribute'); at.attribute_name='c'; n.links.new(at.outputs['Color'],d.inputs[0]); o=n.nodes.new('ShaderNodeOutputMaterial'); n.links.new(d.outputs[0],o.inputs[0]); im=bpy.data.images.new('L',W,W//2,float_buffer=True); im.colorspace_settings.name='Non-Color'; ti=n.nodes.new('ShaderNodeTexImage'); ti.image=im; n.nodes.active=ti
for q in (room,rest): q.data.materials.append(M)
G=bpy.data.materials.new('g'); G.use_nodes=True; G.node_tree.nodes['Principled BSDF'].inputs[0].default_value=(.2,.19,.15,1); gr.data.materials.append(G)

S.render.engine='CYCLES'; S.cycles.samples=1
bpy.ops.object.select_all(action='DESELECT'); room.select_set(True); bpy.context.view_layer.objects.active=room; b=S.render.bake; b.margin=0
for ty,f in (('POSITION','pos.npy'),('NORMAL','nrm.npy')):
    b.normal_space='OBJECT'; bpy.ops.object.bake(type=ty,use_clear=True); q=np.empty(W*W//2*4,'f4'); im.pixels.foreach_get(q); q=q.reshape(W//2,W,4)[...,:3]
    if ty=='NORMAL': q=q*2-1
    np.save(f,np.stack([q[...,0],q[...,2],-q[...,1]],-1).astype('f4')); print(ty,q.min((0,1)),q.max((0,1)))
