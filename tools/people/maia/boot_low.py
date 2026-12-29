# boot_low.py : lid out of the opening, 50,000 triangles to 8,000, picture places kept
import bpy,numpy as np
s=np.load('sc/boot.npz'); V,F,uv=s['V'],s['F'],s['uv']; n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-15; c=V[F].mean(1); hi=c[:,1]>V[:,1].max()*.80; from scipy.spatial import cKDTree
ring=lambda p:None
q=V[(V[:,1]>V[:,1].max()*.70)&(V[:,1]<V[:,1].max()*.8)]; mid=np.median(q,0); out=c-mid; out[:,1]=0; rad=np.linalg.norm(out,axis=1); lid=hi&(n[:,1]>.55); 
import scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as cc
print('lid faces',lid.sum()); F=F[~lid]
_,i,inv=np.unique(np.c_[V.round(6)],axis=0,return_index=True,return_inverse=True); G=inv.ravel()[F]; l=cc(sp.coo_matrix((np.ones(3*len(G)),(np.r_[G[:,0],G[:,1],G[:,2]],np.r_[G[:,1],G[:,2],G[:,0]])),(len(i),)*2),False)[1]; sz=np.bincount(l[G[:,0]]); F=F[sz[l[G[:,0]]]>60]; print('pieces',(sz>60).sum())
me=bpy.data.meshes.new('b'); G=inv.ravel()[F]; ok=(G[:,0]!=G[:,1])&(G[:,1]!=G[:,2])&(G[:,0]!=G[:,2]); G=G[ok]; F=F[ok]; me.from_pydata(V[i].tolist(),[],G.tolist()); u=me.uv_layers.new(); u.data.foreach_set('uv',uv[F].ravel().astype('f4')); o=bpy.data.objects.new('b',me); bpy.context.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=8000/len(G); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
VV=np.array([v.co[:] for v in e.vertices]); T=np.array([t.vertices[:] for t in e.loop_triangles]); L=np.array([t.loops[:] for t in e.loop_triangles]); UU=np.array([x.uv[:] for x in e.uv_layers[0].data]); k=np.c_[T.ravel(),UU[L.ravel()].round(5)]; _,a,b=np.unique(k,axis=0,return_index=True,return_inverse=True); np.savez('sc/boot_low.npz',V=VV[T.ravel()[a]],F=b.reshape(-1,3),uv=UU[L.ravel()[a]],col=s['col']); print(len(T),len(a))
