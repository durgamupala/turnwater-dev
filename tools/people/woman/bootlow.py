import bpy,numpy as np,cv2
z=np.load('boots.npz'); V,F,uv=z['V'],z['F'],z['uv']
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
_,k,u=np.unique((V*1e5).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); P=V[k]; Q=u[F]; ok=(Q[:,0]!=Q[:,1])&(Q[:,1]!=Q[:,2])&(Q[:,0]!=Q[:,2]); Q=Q[ok]; FF=F[ok]
me=bpy.data.meshes.new('b'); me.from_pydata(P.tolist(),[],Q.tolist()); l=me.uv_layers.new(); l.data.foreach_set('uv',uv[FF.ravel()].astype('f4').ravel()); me.polygons.foreach_set('use_smooth',[True]*len(Q)); o=bpy.data.objects.new('b',me); bpy.context.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=9000/len(Q); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
T=np.array([t.vertices[:] for t in e.loop_triangles]); L=np.array([t.loops[:] for t in e.loop_triangles]); VV=np.array([v.co[:] for v in e.vertices]); UU=np.array([x.uv[:] for x in e.uv_layers[0].data]); NN=np.array([v.normal[:] for v in e.vertices])
key=np.c_[T.ravel(),(UU[L.ravel()]*8192).round().astype(int)]; _,a,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=T.ravel()[a]
im=cv2.imdecode(z['col'],1).astype('f4'); im=im*[1.0,1.12,1.3]; im=im.clip(0,255); g=np.log(np.maximum(im.mean(2),8)).astype('f4'); hp=(cv2.GaussianBlur(g,(0,0),.8)-cv2.GaussianBlur(g,(0,0),4)).clip(-.3,.3)*1.2; gx=cv2.Sobel(hp,cv2.CV_32F,1,0)/4; gy=cv2.Sobel(hp,cv2.CV_32F,0,1)/4; n=np.dstack([-gx*1.5,gy*1.5,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
en=lambda i,s:np.frombuffer(cv2.imencode('.jpg',cv2.resize(i,(s,s),interpolation=cv2.INTER_AREA),[1,92])[1].tobytes(),'u1')
np.savez('boots_low.npz',V=VV[vi],N=NN[vi],uv=UU[L.ravel()][a],F=inv.reshape(-1,3),col=en(im,1024),nrm=en((n[...,::-1]*.5+.5)*255,1024)); print(len(T))
