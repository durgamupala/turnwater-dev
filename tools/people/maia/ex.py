# ex.py H.blend OUT.npz : every visible piece of her as it stands (A-pose), in game axes (x left, y up, z ahead), finer where cloth and skin bend, with the rig's weights and face shapes
import bpy,sys,os,numpy as np
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); out={}; LV={'body':1,'toigo_fisherman_sweater':1,'punkduck_female_tight_jeans':1}
rig=bpy.data.objects['Human.rig']; G=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1)
bones={b.name:(np.array(b.head_local),np.array(b.tail_local)) for b in rig.data.bones}; nb=list(bones)
out['bn']=np.array(nb); out['bh']=G(np.array([b[0] for b in bones.values()])); out['bt']=G(np.array([b[1] for b in bones.values()]))
def ev(o):
    bpy.context.view_layer.update(); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); return e,e.to_mesh()
def co(me): V=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',V); return V.reshape(-1,3)
for o in [o for o in bpy.data.objects if o.type=='MESH']:
    k=o.name.split('.',1)[1] if '.' in o.name else 'body'
    for m in list(o.modifiers): o.modifiers.remove(m)
    if LV.get(k): m=o.modifiers.new('s','SUBSURF'); m.levels=m.render_levels=LV[k]; m.boundary_smooth='PRESERVE_CORNERS'
    e,me=ev(o); V=co(me); n=len(V); Q=np.array([(list(p.vertices)+[p.vertices[-1]])[:4] for p in me.polygons]); li=np.array([(list(p.loop_indices)+[p.loop_indices[-1]])[:4] for p in me.polygons]); mi=np.array([p.material_index for p in me.polygons])
    uv=np.empty(len(me.loops)*2,'f4'); me.uv_layers[0].data.foreach_get('uv',uv); W=np.zeros((n,len(nb)),'f4'); gn={g.index:g.name for g in o.vertex_groups}; oth={}
    for i,v in enumerate(me.vertices):
        for g in v.groups:
            a=gn[g.group]
            if a in bones: W[i,nb.index(a)]=g.weight
            elif a in('HelperGeometry','scalp','lips','ears','fingernails','body','joints'): oth.setdefault(a,np.zeros(n,'f4'))[i]=g.weight
    M=np.array(o.matrix_world); V0=V.copy(); V=V@M[:3,:3].T+M[:3,3]
    out[k+'|V']=G(V); out[k+'|Q']=Q; out[k+'|uv']=uv.reshape(-1,2)[li]; out[k+'|W']=W/np.maximum(W.sum(1,keepdims=True),1e-6); out[k+'|mi']=mi
    for a,b in oth.items(): out[k+'|grp|'+a]=b
    ks=[] ; e.to_mesh_clear()
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks:
            if kb.value==0 and kb.name.startswith(('eye-','eyebrows-','mouth-','nose-compression')): kb.value=1; e,me=ev(o); out[k+'|key|'+kb.name]=G(co(me)-V0); ks.append(kb.name); e.to_mesh_clear(); kb.value=0
    print(k,n,len(Q),V.min(0).round(3),V.max(0).round(3),'w',out[k+'|W'].sum(1).min().round(2),list(oth),ks,[m.name for m in o.data.materials])
np.savez(sys.argv[2],**out)
