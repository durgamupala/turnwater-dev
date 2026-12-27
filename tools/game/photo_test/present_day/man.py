# the scanned man, thinner, standing on 0, as plain numbers
import bpy,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='/tmp/objv/glb/a15523b7.glb'); S=bpy.context.scene
O=[o for o in S.objects if o.type=='MESH']; V=lambda o:o
bpy.ops.object.select_all(action='DESELECT')
for o in O: o.select_set(True)
bpy.context.view_layer.objects.active=O[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.join(); bpy.ops.object.transform_apply(location=True,rotation=True,scale=True); o=bpy.context.view_layer.objects.active
m=o.modifiers.new('w','WELD'); m.merge_threshold=1e-5; m=o.modifiers.new('d','DECIMATE'); m.ratio=.3
bpy.ops.object.modifier_apply(modifier='w'); bpy.ops.object.modifier_apply(modifier='d'); bpy.ops.object.shade_smooth()
me=o.data; me.calc_loop_triangles(); L=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('loops',L); vi=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',vi)
co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); uv=np.empty(len(me.loops)*2,np.float32); me.uv_layers[0].data.foreach_get('uv',uv); n=np.empty(len(me.loops)*3,np.float32); me.corner_normals.foreach_get('vector',n); n=n.reshape(-1,3)
f=co[co[:,2]<co[:,2].min()+.12]; co-=np.array([(f[:,0].min()+f[:,0].max())/2,(f[:,1].min()+f[:,1].max())/2,co[:,2].min()]); r=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],1).astype('f4')
P,N,U=r(co[vi[L]]),r(n[L]),uv.reshape(-1,2)[L]; open('/tmp/w16/city/man.bin','wb').write(P.tobytes()+N.tobytes()+U.tobytes()); print('MAN',len(L)//3,P.min(0),P.max(0))
