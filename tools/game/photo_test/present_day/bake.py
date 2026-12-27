# bake.py GROUP... : joins a group, thins flat faces, new layout, light (denoised later) x colour + glow
import bpy,sys,numpy as np,time,math
A=[a for a in sys.argv[1:]]; sys.path.insert(0,'/tmp/w16'); import city; S=city.build(); G=city.G
S.render.engine='CYCLES'; S.cycles.max_bounces=4; S.cycles.diffuse_bounces=3; S.render.threads_mode='FIXED'; S.render.threads=int(__import__('os').environ.get('T','2'))
for o in list(S.objects):   # flat walls came in 4600 pieces each
    if o.type=='MESH' and len(o.data.polygons)>30 and not o.data.get('thin'):
        pass
def join(g):
    bpy.ops.object.select_all(action='DESELECT')
    for o in G[g]:
        if o.data.users>1: o.data=o.data.copy()
        o.select_set(True)
    bpy.context.view_layer.objects.active=G[g][0]; bpy.ops.object.join(); o=bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); return o
SIZE=dict(road=2048,walk=2048,R1=2048,L1=1024,R2=2048,L2=2048,cars=1024,props=1024,iron=1024)
for g in A:
    t0=time.time(); o=join(g); n0=len(o.data.polygons)
    if g not in('road','walk','cars'): m=o.modifiers.new('d','DECIMATE'); m.decimate_type='DISSOLVE'; m.angle_limit=math.radians(dict(props=4,R3=6,L3=6,R4=14,L4=14,End=14).get(g,2.0)); m.delimit={'MATERIAL','UV','SHARP'} if g in('props',) else {'MATERIAL'}; bpy.ops.object.modifier_apply(modifier='d')
    if g in('props','R4','L4','End','iron'): m=o.modifiers.new('c','DECIMATE'); m.ratio=dict(props=.17,iron=.6).get(g,.45); bpy.ops.object.modifier_apply(modifier='c')
    old=o.data.uv_layers[0].name; uv=o.data.uv_layers.new(name='one'); o.data.uv_layers.active=uv
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    if g=='road':
        bpy.ops.object.mode_set(mode='OBJECT')
        me=o.data; vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)[vi]; me.uv_layers['one'].data.foreach_set('uv',np.stack([(co[:,0]+4.2)/8.4,(co[:,1]+8)/60],1).astype(np.float32).ravel())
    else: bpy.ops.uv.smart_project(angle_limit=1.2,island_margin=.0012,scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
    for m in o.data.materials:
        T=m.node_tree
        for q in list(T.nodes):
            if q.type=='TEX_IMAGE' and not q.inputs[0].is_linked: u=T.nodes.new('ShaderNodeUVMap'); u.uv_map=old; T.links.new(u.outputs[0],q.inputs[0])
            if q.type=='NORMAL_MAP': q.uv_map=old
            if q.type=='TEX_COORD' and q.outputs['UV'].is_linked: 
                u=T.nodes.new('ShaderNodeUVMap'); u.uv_map=old
                for l in list(q.outputs['UV'].links): T.links.new(u.outputs[0],l.to_socket)
            if q.type=='BSDF_PRINCIPLED':
                for l in list(q.inputs['Metallic'].links): T.links.remove(l)
                q.inputs['Metallic'].default_value=0
    out={}; Z=SIZE.get(g,1024)
    for kind,spp in (('light',28),('col',1),('glow',1)):
        w,h=(Z//2,Z//2) if kind=='light' and Z>1024 else (Z,Z)
        if g=='road': w,h=(512,2048) if kind=='light' else (1024,4096)
        im=bpy.data.images.new(g+kind,w,h,float_buffer=True); im.colorspace_settings.name='Non-Color'
        for m in o.data.materials: q=m.node_tree.nodes.get('BK') or m.node_tree.nodes.new('ShaderNodeTexImage'); q.name='BK'; q.image=im; m.node_tree.nodes.active=q
        S.cycles.samples=spp; k=dict(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'} if kind=='light' else {'COLOR'}) if kind!='glow' else dict(type='EMIT'); bpy.ops.object.bake(margin=4,use_clear=True,**k); a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); out[kind]=a.reshape(h,w,4)[...,:3].astype(np.float16); bpy.data.images.remove(im)
    me=o.data; me.calc_loop_triangles(); L=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',L); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); u=np.empty(len(me.loops)*2,np.float32); me.uv_layers['one'].data.foreach_get('uv',u); nn=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',nn)
    np.savez(f'/tmp/w16/b_{g}.npz',p=co.reshape(-1,3)[vi[L]],uv=u.reshape(-1,2)[L],n=nn.reshape(-1,3)[L].astype('f2'),**out); print('DONE',g,n0,'>',len(L)//3,round(time.time()-t0),'s',np.percentile(out['light'],(5,50,95)).round(2),flush=True); G[g]=[o]
