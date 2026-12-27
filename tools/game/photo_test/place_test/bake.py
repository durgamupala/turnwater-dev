# bake.py NAME...: light of each shape (scan at full detail, the others light) times its photographed colour -> b_NAME.png (sqrt of light/2 , 2048) + shape NAME.npz
import bpy,sys,numpy as np,time
sys.argv,A=sys.argv[:1],sys.argv[1:]
import scene; S=scene.build(hi=True)
P=lambda n:bpy.data.objects.get(n)
S.render.engine='CYCLES'; S.cycles.max_bounces=4; S.cycles.diffuse_bounces=3; S.render.threads_mode='FIXED'; S.render.threads=2
sea=bpy.data.meshes.new('sea'); sea.from_pydata([(-300,-20,.12),(300,-20,.12),(300,600,.12),(-300,600,.12)],[],[(0,1,2,3)])
for n in A:
    t0=time.time(); tgt=P(n+'_hi') if n not in('pier','sand') else P('pier_lo' if n=='pier' else 'sand'); lo=P(n+'_lo') if n!='sand' else tgt; size=1024 if n in('sand',) else 2048
    for o in S.objects:
        if o.type=='MESH': o.hide_render=o.name.endswith('_hi') or o is lo; 
    tgt.hide_render=False; bpy.ops.object.select_all(action='DESELECT'); tgt.hide_set(False); tgt.select_set(True); bpy.context.view_layer.objects.active=tgt
    if n=='pier':
        uv=tgt.data.uv_layers.new(name='one'); tgt.data.uv_layers.active=uv; uv.active_render=True; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.remove_doubles(threshold=.0004); bpy.ops.uv.smart_project(angle_limit=1.3,island_margin=.0006); bpy.ops.object.mode_set(mode='OBJECT')
        old=tgt.data.uv_layers[0].name
        for m in tgt.data.materials:
            T=m.node_tree
            for q in [q for q in T.nodes if q.type=='TEX_IMAGE' and not q.inputs[0].is_linked]: u=T.nodes.new('ShaderNodeUVMap'); u.uv_map=old; T.links.new(u.outputs[0],q.inputs[0])
            for q in list(T.nodes):
                if q.type=='MIX':
                    a=[l.from_socket for i in q.inputs for l in i.links if l.from_node.type=='TEX_IMAGE'][0]; b=[n for n in T.nodes if n.type=='BSDF_PRINCIPLED'][0]; T.links.new(a,b.inputs['Base Color'])
            for q in T.nodes:
                if q.type=='NORMAL_MAP': q.uv_map=old
    out={}
    for m in tgt.data.materials:
        for q in m.node_tree.nodes:
            if q.type=='BSDF_PRINCIPLED':
                for l in list(q.inputs['Metallic'].links): m.node_tree.links.remove(l)
                q.inputs['Metallic'].default_value=0
    for kind,spp in (('light',10 if n=='shore' else 24),('col',1)):
        size=(4096 if n=='shore' and kind=='col' else 2048 if n=='shore' or (kind=='col' and n!='sand') else 1024)
        im=bpy.data.images.new(n+kind,size,size,float_buffer=True); im.colorspace_settings.name='Non-Color'
        for m in tgt.data.materials: q=m.node_tree.nodes.new('ShaderNodeTexImage'); q.image=im; m.node_tree.nodes.active=q
        S.cycles.samples=spp; bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'} if kind=='light' else {'COLOR'},margin=6,use_clear=True); a=np.empty(size*size*4,np.float32); im.pixels.foreach_get(a); out[kind]=a.reshape(size,size,4)[...,:3].astype(np.float16)
    me=lo.data; me.calc_loop_triangles(); L=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',L); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi); co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); u=np.empty(len(me.loops)*2,np.float32); (me.uv_layers['one'] if n=='pier' else me.uv_layers[0]).data.foreach_get('uv',u)
    np.savez(f'/tmp/w14/b_{n}.npz',p=co.reshape(-1,3)[vi[L]],uv=u.reshape(-1,2)[L],light=out['light'],col=out['col']); print('DONE',n,len(L)//3,round(time.time()-t0),'s light',np.percentile(out['light'],(5,50,95)).round(2),flush=True)
