# garm.py NAME(jumper|trousers) SCULPT.npz OUT.npz TRIS : a sculpted garment put on her skeleton: she takes the garment's pose, it takes her bone weights, both go back to the bind pose
import sys,json,numpy as np,cv2,bpy,scipy.sparse as sp; NAME,SRC,OUT,TRIS=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]); exec(open('bind.py').read().split('# ---- pieces')[0].replace("sys.argv[1]","'ex.npz'")); from scipy.optimize import least_squares
KEY={'jumper':'toigo_fisherman_sweater','trousers':'punkduck_female_tight_jeans'}[NAME]; up=NAME=='jumper'
s=np.load(SRC); SV=s['V'].astype(float); SF=s['F']; C=SV[SF].mean(1); SN=nr(np.cross(SV[SF[:,1]]-SV[SF[:,0]],SV[SF[:,2]]-SV[SF[:,0]])+1e-12)
G=sc(d[KEY+'|V']); GW=d[KEY+'|W']/d[KEY+'|W'].sum(1,keepdims=True); GQ=d[KEY+'|Q']; keep=np.ones(len(G),bool)
if not up: kq=np.load('trouser_keep.npy'); keep[:]=False; keep[np.unique(GQ[kq])]=True; GQ=GQ[kq]
def vn(V,Q): o=np.zeros_like(V); f=np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]]); [np.add.at(o,Q[:,j],f) for j in range(4)]; return nr(o+1e-12)
GN=vn(G,GQ); free=['clavicle_l','upperarm_l','lowerarm_l','clavicle_r','upperarm_r','lowerarm_r','spine_02','neck_01'] if up else ['thigh_l','calf_l','thigh_r','calf_r','spine_01']; B0={'Root':'root','head':'Head'}
def pose(x):
    T={}; 
    for a in nm:
        p=nm[par[ix[a]]] if par[ix[a]]>=0 else None; M=T[p] if p else np.eye(4)
        if a in free: L=np.eye(4); L[:3,:3]=R.from_rotvec(x[7+free.index(a)*3:][:3]).as_matrix(); L[:3,3]=J[ix[a]]-L[:3,:3]@J[ix[a]]; M=M@L
        T[a]=M
    return T
def skinM(T,W): return np.einsum('vb,bij->vij',W,np.stack([T[B0.get(b,b)] for b in bn]))
# sculpt -> her size: x[0:3] move, x[3] log size, x[4:7] turn
lo,hi=G[keep].min(0),G[keep].max(0); k0=(hi[1]-lo[1])/np.ptp(SV[:,1]) if not up else .62/np.ptp(SV[:,1])*1.0; c0=(SV.min(0)+SV.max(0))/2; top=SV[:,1].max()
def place(x,V): k=k0*np.exp(x[3]); r=R.from_rotvec(x[4:7]).as_matrix(); return ((V-[c0[0],top,c0[2]])*k)@r.T+[0,hi[1],(lo[2]+hi[2])/2]+x[:3]
rg=np.random.default_rng(0); gi=rg.choice(np.where(keep)[0],1500,False); si=rg.choice(len(C),1500,False); nk=.04
def res(x):
    M=skinM(pose(x),GW[gi]); q=np.einsum('vij,vj->vi',M[:,:3,:3],G[gi])+M[:,:3,3]; n=np.einsum('vij,vj->vi',M[:,:3,:3],GN[gi]); r=R.from_rotvec(x[4:7]).as_matrix(); c=place(x,C[SUB]); t=cKDTree(np.c_[c,SN[SUB]@r.T*nk]); d1,_=t.query(np.c_[q,n*nk]); t2=cKDTree(np.c_[q,n*nk]); d2,_=t2.query(np.c_[place(x,C[si]),SN[si]@r.T*nk]); return np.r_[np.minimum(d1,.08)*25,np.minimum(d2,.08)*12,x[7:]*.06,x[4:7]*.3]
SUB=rg.choice(len(C),24000,False); x=np.zeros(7+3*len(free))
if up:
    for s_,sg in(('l',1),('r',-1)):
        v=nr(J[ix['lowerarm_'+s_]]-J[ix['upperarm_'+s_]]); t=nr(np.array([sg*.28,-1,0])); w=nr(np.cross(v,t))*np.arccos(v@t); x[7+free.index('upperarm_'+s_)*3:][:3]=w; Rm=R.from_rotvec(w).as_matrix(); v2=nr(Rm@(J[ix['hand_'+s_]]-J[ix['lowerarm_'+s_]])); t2=nr(np.array([sg*.12,-1,.35])); r2=nr(np.cross(v2,t2))*np.arccos(v2@t2); x[7+free.index('lowerarm_'+s_)*3:][:3]=Rm.T@r2
import os
n1=len(gi); CF='/tmp/gx_%s.npy'%NAME; print('start mm',(res(x)[:n1]/25).mean()*1000); x=np.load(CF) if os.path.exists(CF) else least_squares(res,x,loss='soft_l1',f_scale=.4,max_nfev=22,diff_step=3e-3).x; np.save(CF,x); print('laid mm',(res(x)[:n1]/25).mean()*1000,'size',k0*np.exp(x[3]),'move',x[:3].round(3),'turn',np.degrees(x[4:7]).round(1)); print({a:np.degrees(x[7+i*3:][:3]).round(0).tolist() for i,a in enumerate(free)})
T=pose(x); M=skinM(T,GW); Gp=np.einsum('vij,vj->vi',M[:,:3,:3],G)+M[:,:3,3]; Np=np.einsum('vij,vj->vi',M[:,:3,:3],GN); P=place(x,SV)
np.savez('/tmp/g_%s.npz'%NAME,P=P,F=SF,G=Gp,Q=GQ,Np=Np,x=x); 
# thin the sculpt, keep its picture
for o_ in list(bpy.data.objects): bpy.data.objects.remove(o_)
_,k_,u=np.unique((P*2e4).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); Pv=P[k_]; Qv=u[SF]; ok=(Qv[:,0]!=Qv[:,1])&(Qv[:,1]!=Qv[:,2])&(Qv[:,0]!=Qv[:,2]); Qv=Qv[ok]; FF=SF[ok]
import bmesh
# the sculptor makes cloth as two skins, inside and outside: only the outer one stays
fcn=nr(np.cross(Pv[Qv[:,1]]-Pv[Qv[:,0]],Pv[Qv[:,2]]-Pv[Qv[:,0]])+1e-15); cc_=Pv[Qv].mean(1); _,ng=cKDTree(Gp[keep]).query(cc_,k=5); dt=(Np[keep][ng].mean(1)*fcn).sum(1); inner=dt<-.15
from mathutils.bvhtree import BVHTree
bv=BVHTree.FromPolygons(Pv.tolist(),Qv.tolist()); am=np.where((dt<.35)&~inner)[0]   # doubtful ones: does another layer lie just outside, turned the other way?
for i_ in np.where(np.abs(dt)<.35)[0]:
    r_=bv.ray_cast((cc_[i_]-fcn[i_]*.0002).tolist(),(-fcn[i_]).tolist(),.008)
    if r_[2] is not None and (np.array(r_[1])@fcn[i_])<-.3: inner[i_]=(Np[keep][ng[i_]].mean(0)@fcn[i_])<0
print('inner faces',inner.mean().round(3)); Qv=Qv[~inner]; FF=FF[~inner]
me=bpy.data.meshes.new('b'); me.from_pydata(Pv.tolist(),[],Qv.tolist()); l=me.uv_layers.new(); l.data.foreach_set('uv',s['uv'][FF.ravel()].astype('f4').ravel()); me.polygons.foreach_set('use_smooth',[True]*len(Qv)); 
bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0003); bm.verts.ensure_lookup_table(); bm.normal_update()
arm=np.array([('arm' in b_ or b_[:4] in('hand','inde','midd','ring','pink','thum'))*(1 if b_.endswith('_l') else 2) if up else (('thigh' in b_ or 'calf' in b_ or 'foot' in b_ or 'ball' in b_)*(1 if b_.endswith('_l') else 2)) for b_ in bn]); LW=np.stack([GW[:,arm==c].sum(1) for c in(1,2)],1)
def limbs(P_,N_): _,q=cKDTree(np.c_[Gp[keep],Np[keep]*.05]).query(np.c_[P_,N_*.05],k=5); return LW[keep][q].mean(1)
BV=np.array([v.co[:] for v in bm.verts]); BN=np.array([v.normal[:] for v in bm.verts]); lw=limbs(BV,BN); lab=np.where(lw.max(1)>.5,lw.argmax(1)+1,0); jj=[(T[('upperarm_' if up else 'thigh_')+s_]@np.r_[J[ix[('upperarm_' if up else 'thigh_')+s_]],1])[:3] for s_ in 'lr']; dj=np.minimum(*[np.linalg.norm(BV-q,axis=1) for q in jj]); near=.105 if up else .16
web=[f for f in bm.faces if len({lab[v.index] for v in f.verts})>1 and min(dj[v.index] for v in f.verts)>near]
# web next to the armpit: grow the cut a little where faces are squeezed between the two
print('faces between two limbs',len(web)); bmesh.ops.delete(bm,geom=web,context='FACES'); bm.verts.ensure_lookup_table()
def comps(items,links):
    seen=set(); out=[]
    for it in items:
        if it in seen: continue
        st=[it]; seen.add(it); c=[]
        while st:
            x_=st.pop(); c.append(x_)
            for y_ in links(x_):
                if y_ not in seen: seen.add(y_); st.append(y_)
        out.append(c)
    return out
cs=comps(list(bm.faces),lambda f:[g_ for e_ in f.edges for g_ in e_.link_faces]); big=max(map(len,cs)); small=[f for c in cs if len(c)<big*.02 for f in c]; print('loose scraps',sum(len(c)<big*.02 for c in cs),len(small),'faces'); bmesh.ops.delete(bm,geom=small,context='FACES'); bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
for turn_ in range(2):
    be=[e_ for e_ in bm.edges if e_.is_boundary]; bs=set(be); lp=comps(be,lambda e_:[h_ for v in e_.verts for h_ in v.link_edges if h_ in bs]); ends=[(T[a_]@np.r_[J[ix[a_]],1])[:3] for a_ in(('hand_l','hand_r') if up else ('foot_l','foot_r'))]; fil=0; big_=[]
    for c in lp:
        per=sum(e_.calc_length() for e_ in c); ce=np.mean([v.co[:] for e_ in c for v in e_.verts],0)
        if (abs(ce[0])<.05 and per>.3) or (min(np.linalg.norm(ce-q) for q in ends)<.10 and per>.12): big_.append((round(per,2),ce.round(2).tolist())); continue
        try: r_=bmesh.ops.holes_fill(bm,edges=c,sides=0); fil+=1
        except Exception as ex: pass
    bmesh.ops.triangulate(bm,faces=bm.faces)
print('holes closed',fil,'left open',big_,'still',sum(e_.is_boundary for e_ in bm.edges)); bmesh.ops.recalc_face_normals(bm,faces=bm.faces); bm.to_mesh(me); bm.free(); ob=bpy.data.objects.new('b',me); bpy.context.collection.objects.link(ob); m=ob.modifiers.new('d','DECIMATE'); m.ratio=TRIS/len(me.polygons); e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
Tr=np.array([t.vertices[:] for t in e.loop_triangles]); L=np.array([t.loops[:] for t in e.loop_triangles]); VV=np.array([v.co[:] for v in e.vertices]); UU=np.array([q.uv[:] for q in e.uv_layers[0].data]); NN=np.array([v.normal[:] for v in e.vertices])
# weights: from her own posed garment, nearest with the same outward side, then calmed over the cloth
t=cKDTree(np.c_[Gp[keep],Np[keep]*.05]); dd,nn=t.query(np.c_[VV,NN*.05],k=8); w=1/(dd+.002)**2; w/=w.sum(1,keepdims=True); W=(GW[keep][nn]*w[...,None]).sum(1); E=np.unique(np.sort(np.concatenate([Tr[:,[0,1]],Tr[:,[1,2]],Tr[:,[2,0]]]),1),axis=0); A=sp.coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(len(VV),)*2).tocsr(); Dg=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
for _ in range(14): W=.5*W+.5*(Dg@W)
# four bones at most, as in the game
top4=np.argsort(-W,1)[:,4:]; np.put_along_axis(W,top4,0,1); W/=W.sum(1,keepdims=True)
Mi=np.linalg.inv(skinM(T,W)); Vb=np.einsum('vij,vj->vi',Mi[:,:3,:3],VV)+Mi[:,:3,3]; Nb=nr(np.einsum('vij,vj->vi',Mi[:,:3,:3],NN)); key=np.c_[Tr.ravel(),(UU[L.ravel()]*8192).round().astype(int)]; _,a_,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=Tr.ravel()[a_]
np.savez(OUT,V=Vb[vi],N=Nb[vi],uv=UU[L.ravel()][a_],F=inv.reshape(-1,3),W=W[vi],col=s['col'],weld=vi); print('garment',len(Tr),Vb.min(0).round(3),Vb.max(0).round(3))
