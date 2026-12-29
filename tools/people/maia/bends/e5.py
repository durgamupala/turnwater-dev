import shapes as S
from shapes import *
if __name__=='__main__':
    SP_=spots(); print({k:np.round(v,3).tolist() for k,v in SP_.items()})
    k_=np.where((np.abs(V[:,2]-Jn[ix['upperarm_l']][2])<.02)&(V[:,0]>.10)&(V[:,0]<.24)&(V[:,1]>1.15)&(V[:,1]<1.40)&(nrm(V,T)[:,1]<-.25))[0]; PIT=V[k_[np.argmax(V[k_,1])]]
    z=np.load('shapes.npz')
    def edges(y): return np.linalg.norm(y[E[:,0]]-y[E[:,1]],axis=1)
    def nflip(y,c,r): # sharp folds near a spot
        n=nr(np.cross(y[T[:,1]]-y[T[:,0]],y[T[:,2]]-y[T[:,0]])); from collections import defaultdict; d=defaultdict(list)
        for t in np.where(np.linalg.norm(V[T].mean(1)-c,axis=1)<r)[0]:
            for a,b in((0,1),(1,2),(2,0)): d[tuple(sorted((T[t,a],T[t,b])))].append(t)
        return sum(1 for v in d.values() if len(v)==2 and n[v[0]]@n[v[1]]<.3)
    for nme,c,job in(('shoulder_l_side_90',PIT,0),('shoulder_l_side_130',PIT,0),('shoulder_l_side_165',PIT,0),('shoulder_l_fwd_90',PIT,0),('knee_l_145',SP_['knee_sides'][0],0),('knee_l_90',SP_['kneepit'],0),('hip_l_fwd_80',Jn[ix['thigh_l']]+[0,.05,.07],0)):
        p,ex=JOBS[nme]; x,lb,M_,Dd,Vp,sk=target(p,shoulder=nme.startswith('sh')); key=nme if nme in z else nme.replace('145','153').replace('_90','_98'); y=skin(Dd,d=z[key].astype(float))[0]; near=np.linalg.norm(V-c,axis=1)<.09
        sv=np.linalg.svd(M_[near],compute_uv=False); print(nme,'folds: skin',nflip(lb,c,.09),'scan',nflip(x,c,.09),'shape',nflip(y,c,.09),'smallest squeeze',sv.min().round(2),'<.35:',(sv.min(1)<.35).sum(),'of',near.sum())
