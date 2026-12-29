# bakedown.py IN.npz OUT.npz TRIS TEX [deep=1] : phone version of a rigged part. Drops what nobody can see (deep=1), thins the mesh, new uv, bakes colour + bumps from the full one, carries the weights.
import bpy,sys,io,numpy as np,time; from mathutils import Vector; from mathutils.bvhtree import BVHTree; from scipy.spatial import cKDTree; from PIL import Image
i,o,T,X=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); deep=len(sys.argv)<6 or sys.argv[5]!='0'; d=dict(np.load(i)); V,F,uv=d['V'],d['F'],d['uv']; t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
def mesh(n,V,F,uv=None):
    m=bpy.data.meshes.new(n); m.from_pydata(V.tolist(),[],F.tolist()); m.update(); ob=bpy.data.objects.new(n,m); S.collection.objects.link(ob)
    if uv is not None: l=m.uv_layers.new(name='u'); l.data.foreach_set('uv',np.c_[uv[F.ravel(),0],1-uv[F.ravel(),1]].ravel().astype('f4'))
    m.polygons.foreach_set('use_smooth',np.ones(len(m.polygons),bool)); return ob
hi=mesh('hi',V,F,uv); hi.data.normals_split_custom_set_from_vertices(d['N'].tolist())
_,k,u=np.unique((V*20000).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); P=V[k]; Q=u[F]; Q=Q[(Q[:,0]!=Q[:,1])&(Q[:,1]!=Q[:,2])&(Q[:,0]!=Q[:,2])]
if __import__('os').environ.get('VOX'):   # one clean skin first: closes cracks and pinholes of the sculpt (metres, e.g. .0015)
    from skimage.measure import marching_cubes; from scipy.ndimage import label,gaussian_filter as gf; vx=float(__import__('os').environ['VOX']); dd=vx*1.7   # cracks up to 2 x dd are bridged
    T3=P[Q]; ar=np.linalg.norm(np.cross(T3[:,1]-T3[:,0],T3[:,2]-T3[:,0]),axis=1)/2; rg=np.random.default_rng(0); k_=rg.choice(len(Q),int(ar.sum()/(vx*.45)**2),p=ar/ar.sum()); w_=rg.dirichlet((1,1,1),len(k_)); pts=(T3[k_]*w_[...,None]).sum(1); tr=cKDTree(pts)
    o_=P.min(0)-6*vx; n_=np.ceil((P.max(0)+6*vx-o_)/vx).astype(int); occ=np.zeros(n_,bool); c_=((pts-o_)/vx).round().astype(int); occ[c_[:,0],c_[:,1],c_[:,2]]=True
    from scipy.ndimage import binary_dilation as bdl; band=bdl(occ,iterations=4); fld=np.full(n_,5*vx,'f4'); id_=np.argwhere(band); fld[band]=tr.query(id_*vx+o_,workers=-1)[0]; fld-=dd; lab=label(fld>0)[0]
    if __import__('os').environ.get('SOLID'):   # a head or a cap: the hollow inside it is filled, so no crack can lead into it. Hollow = walled in on every side but below, and more than 6 mm deep
        w_=fld<=0; c1=lambda a,ax:np.logical_or.accumulate(a,ax); c2=lambda a,ax:np.flip(np.logical_or.accumulate(np.flip(a,ax),ax),ax); bl=c1(w_,0)&c2(w_,0)&c2(w_,1)&c1(w_,2)&c2(w_,2)&~w_
        from scipy.ndimage import distance_transform_edt as edt; dp=bl&(edt(~w_)*vx>float(__import__('os').environ['SOLID'])); dp=bdl(dp,iterations=int(.02/vx),mask=bl); fld[dp]=-.3*vx; print('hollow filled',dp.sum()); lab=label(fld>0)[0]
    fld[(lab!=lab[0,0,0])]=np.minimum(fld,-.3*vx)[lab!=lab[0,0,0]]
    P,Q,nn_,_v=marching_cubes(fld,0.); P=P*vx+o_; e=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]); from scipy.sparse import coo_matrix as cm; A_=cm((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(len(P),)*2).tocsr(); A_.data[:]=1; dg=np.asarray(A_.sum(1)).ravel()[:,None]; mv=pts[tr.query(P,workers=-1)[1]]-P
    for _ in range(3): mv=(mv+A_@mv)/(dg+1)
    P=P+mv; print('one skin',len(P),len(Q),'volume',(np.einsum('ij,ij->i',P[Q[:,0]],np.cross(P[Q[:,1]],P[Q[:,2]])).sum()/6).round(5))
if deep:
    b=BVHTree.FromPolygons(P.tolist(),Q.tolist()); g=np.arange(48)+.5; ph=np.arccos(1-2*g/48); th=np.pi*(1+5**.5)*g; D=np.c_[np.cos(th)*np.sin(ph),np.cos(ph),np.sin(th)*np.sin(ph)]
    C=P[Q].mean(1); n=np.cross(P[Q[:,1]]-P[Q[:,0]],P[Q[:,2]]-P[Q[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12; see=np.zeros(len(Q),bool); step=max(1,len(Q)//50000); ids=np.arange(0,len(Q),step); s=np.zeros(len(ids))
    for a,q in enumerate(ids):
        c=C[q]+n[q]*.0015
        for r in D[D@n[q]>.1]:
            if b.ray_cast(Vector(c),Vector(r))[0] is None: s[a]+=1
            if s[a]>1: break
    see=s[cKDTree(np.c_[C[ids],n[ids]*.05]).query(np.c_[C,n*.05],k=3)[1]].max(1)>1; print('seen',see.mean().round(2),int(time.time()-t0),'s'); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cco   # small unseen islands in seen cloth are pinholes, small seen islands are crumbs
    e=np.sort(np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]),1); fi=np.tile(np.arange(len(Q)),3); od=np.lexsort((e[:,1],e[:,0])); e,fi=e[od],fi[od]; sm=(e[1:]==e[:-1]).all(1); a_,b_=fi[:-1][sm],fi[1:][sm]
    for want in(False,True):
        k_=(see[a_]==want)&(see[b_]==want); l_=cco(coo_matrix((np.ones(k_.sum()),(a_[k_],b_[k_])),(len(Q),len(Q))))[1]; ct_=np.bincount(l_); f_=(see==want)&(ct_[l_]<(1500 if __import__('os').environ.get('VOX') else 200)); see[f_]=~want; print('islands',want,f_.sum())
    Q=Q[see]
    # what is still open and small (a crack that led inside) is closed with a fan
    def close(P,Q,most=90):
        E=np.vstack([Q[:,[0,1]],Q[:,[1,2]],Q[:,[2,0]]]); key=lambda a:a[:,0].astype(np.int64)*len(P)+a[:,1]; op=E[~np.isin(key(E),key(E[:,::-1]))]; nx={}
        for a,b in op: nx.setdefault(b,[]).append(a)      # round the hole the other way
        nP,nQ=[],[]; done=0
        while nx:
            s0=next(iter(nx)); L=[s0]; c=s0
            while True:
                if c not in nx: break
                n=nx[c].pop(); 
                if not nx[c]: del nx[c]
                if n==s0: 
                    if len(L)>2 and len(L)<=most: ci=len(P)+len(nP); nP.append(P[L].mean(0)); nQ+=[(L[k],L[(k+1)%len(L)],ci) for k in range(len(L))]; done+=1
                    break
                L.append(n); c=n
                if len(L)>5000: break
        print('holes closed',done); return (np.vstack([P,nP]),np.vstack([Q,nQ]).astype(Q.dtype)) if nP else (P,Q)
    if __import__('os').environ.get('FAN'): P,Q=close(P,Q)
lo=mesh('lo',P,Q); bpy.context.view_layer.objects.active=lo; lo.select_set(True); m=lo.modifiers.new('d','DECIMATE'); m.ratio=min(1,T/len(Q)); bpy.ops.object.modifier_apply(modifier='d')
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.delete_loose(); bpy.ops.mesh.fill_holes(sides=int(__import__('os').environ.get('FILL','0') or 0)) if __import__('os').environ.get('FILL') else None; bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
lo.data.polygons.foreach_set('use_smooth',np.ones(len(lo.data.polygons),bool))
def img(k,cs): I=bpy.data.images.new(k,8,8); p='/tmp/bd_%s_%d.png'%(k,__import__('os').getpid()); Image.open(io.BytesIO(d[k].tobytes())).convert('RGB').save(p,compress_level=1); I=bpy.data.images.load(p); I.colorspace_settings.name=cs; return I
def mat(ob,nm): m=bpy.data.materials.new(nm); m.use_nodes=True; ob.data.materials.append(m); return m.node_tree
h=mat(hi,'h'); B=h.nodes['Principled BSDF']; c=h.nodes.new('ShaderNodeTexImage'); c.image=img('col','sRGB'); h.links.new(c.outputs[0],B.inputs['Base Color'])
if 'nrm' in d: e=h.nodes.new('ShaderNodeTexImage'); e.image=img('nrm','Non-Color'); q=h.nodes.new('ShaderNodeNormalMap'); h.links.new(e.outputs[0],q.inputs['Color']); h.links.new(q.outputs[0],B.inputs['Normal'])
l=mat(lo,'l'); S.render.engine='CYCLES'; S.cycles.samples=1; S.render.bake.use_selected_to_active=True; S.render.bake.cage_extrusion=float(__import__('os').environ.get('EX','.006')); S.render.bake.max_ray_distance=S.render.bake.cage_extrusion*2.3; S.render.bake.margin=8; hi.select_set(True); lo.select_set(True)
def bake(ty,cs,**k):
    I=bpy.data.images.new(ty,X,X); I.colorspace_settings.name=cs; n=l.nodes.new('ShaderNodeTexImage'); n.image=I; l.nodes.active=n; bpy.ops.object.bake(type=ty,**k); a=np.empty(X*X*4,'f4'); I.pixels.foreach_get(a); a=a.reshape(X,X,4)[::-1,:,:3]
    from scipy.ndimage import distance_transform_edt as ed; from scipy.ndimage import binary_dilation as bd_; BK=float(__import__('os').environ.get('BLK','.012')); bad=bd_(a.sum(2)<BK,iterations=3 if BK>.1 else 1) if ty=='DIFFUSE' else bd_(a[...,2]<.62,iterations=2); q=ed(bad,return_distances=False,return_indices=True); a=a[q[0],q[1]]
    z=io.BytesIO(); Image.fromarray((a.clip(0,1)*255+.5).astype('u1')).save(z,'PNG',compress_level=1); return np.frombuffer(z.getvalue(),'u1')
S.render.bake.use_pass_direct=S.render.bake.use_pass_indirect=False
col=bake('DIFFUSE','sRGB',pass_filter={'COLOR'}); nrm=bake('NORMAL','Non-Color')
me=lo.data; me.calc_loop_triangles(); L=np.array([t.loops for t in me.loop_triangles]); lv=np.empty(len(me.loops),'i4'); me.loops.foreach_get('vertex_index',lv); co=np.empty(len(me.vertices)*3,'f4'); me.vertices.foreach_get('co',co); co=co.reshape(-1,3); lu=np.empty(len(me.loops)*2,'f4'); me.uv_layers.active.data.foreach_get('uv',lu); lu=lu.reshape(-1,2); ln=np.empty(len(me.loops)*3,'f4'); me.corner_normals.foreach_get('vector',ln); ln=ln.reshape(-1,3)
key=np.c_[lv,(lu*1e5).round(),(ln*200).round()]; _,a,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.ravel(); oV,oN,oU=co[lv[a]],ln[a],np.c_[lu[a,0],1-lu[a,1]]
n=int(d['J'].max())+1; WW=np.zeros((len(V),n),'f4'); np.add.at(WW,(np.arange(len(V))[:,None],d['J']),d['W']); dist,near=cKDTree(V).query(oV,k=4); w=1/(dist+1e-4); w/=w.sum(1,keepdims=True); w=(WW[near]*w[...,None]).sum(1); J=np.argsort(-w,1)[:,:4]; W=np.take_along_axis(w,J,1); W/=W.sum(1,keepdims=True)
np.savez(o,V=oV,N=oN,uv=oU,F=inv[L],J=J,W=W,Bind=d['Bind'],col=col,nrm=nrm); print('low',len(L),'tris',len(oV),'points',int(time.time()-t0),'s')
