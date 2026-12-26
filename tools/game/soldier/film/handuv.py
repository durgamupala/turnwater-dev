"""handflat.py plus the skin picture's own places: handuv.py s1a.blend OUT.npz SKIN.png"""
import sys
import os; K=os.path.dirname(os.path.abspath(__file__))+'/handflat.py'; SK=sys.argv[3]; sys.argv=sys.argv[:3]
exec(compile(open(K).read(),K,'exec'))
U=np.array([[me.uv_layers[0].data[l].uv[:] for l in t.loops] for t in me.loop_triangles]); V=np.array([t.vertices[:] for t in me.loop_triangles]); ok=far[V].all(1)
np.savez(OUT,shut=R['shut'][far],flat=R['flat'][far],W=W[far],F=new[V[ok]],UV=U[ok],J=J,tail=tail,names=B)
for m in me.materials:
    if not m or not m.node_tree: continue
    for n in m.node_tree.nodes:
        if n.type=='TEX_IMAGE' and n.image: print(m.name,n.image.name,n.image.size[:],n.outputs[0].links[0].to_socket.name if n.outputs[0].links else ''); 
i=[n.image for m in me.materials if m and m.node_tree for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image and 'kin' in m.name+n.image.name] or [n.image for m in me.materials if m and m.node_tree for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
i[0].filepath_raw=SK;i[0].file_format='PNG';i[0].save()
