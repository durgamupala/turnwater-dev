# cuff(vs,W,body,joints,columns): the last centimetres of a sleeve close round the wrist like a knitted cuff and turn half with the hand
import numpy as np; from scipy.spatial import cKDTree
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def cuff(vs,W,skin,el,wr,hand,arm,air=.0045):
    vs=vs.copy(); W=W.copy(); d=(wr-el)/np.linalg.norm(wr-el); e1=np.cross(d,[0,1.,0]); e1/=np.linalg.norm(e1); e2=np.cross(d,e1); s=np.sign(wr[0])
    def pol(X,c=None): t=(X-wr)@d; q=X-wr-t[:,None]*d; return t,q@e1,q@e2
    t,a,b=pol(skin); k=(t>-.17)&(t<.004)&(np.hypot(a,b)<.07)&(skin[:,0]*s>.2); t,a,b=t[k],a[k],b[k]
    grid=np.arange(-.16,.001,.01); ca=np.array([ [ (a[abs(t-g)<.012].max()+a[abs(t-g)<.012].min())/2,(b[abs(t-g)<.012].max()+b[abs(t-g)<.012].min())/2] for g in grid]); A=np.interp(t,grid,ca[:,0]); B=np.interp(t,grid,ca[:,1]); r=np.hypot(a-A,b-B); f=np.arctan2(b-B,a-A); Kt=.03; tr=cKDTree(np.c_[t,np.cos(f)*Kt,np.sin(f)*Kt])
    T,a,b=pol(vs); k=np.where((T>-.13)&(T<.08)&(np.hypot(a,b)<.09)&(vs[:,0]*s>.2)&(W[:,arm]+W[:,hand]>.5))[0]; T,a,b=T[k],a[k],b[k]
    T2=np.where(T>-.02,-.02+(T+.02)*np.minimum(1,.030/max(T.max()+.02,1e-6)),T); g=np.minimum(T2,0); A=np.interp(g,grid,ca[:,0]); B=np.interp(g,grid,ca[:,1]); ra=np.hypot(a-A,b-B); f=np.arctan2(b-B,a-A); D,i=tr.query(np.c_[g,np.cos(f)*Kt,np.sin(f)*Kt],k=24); w=np.exp(-(D/.008)**2)+1e-9; rs=(r[i]*w).sum(1)/w.sum(1); rs=np.maximum(rs,(r[i]*(D<.008)).max(1))
    bins=np.digitize(T,np.arange(-.13,.08,.01)); m=np.array([np.median(ra[bins==q]) for q in bins]); want=rs+air+.18*(ra-m); h=ss(T,-.125,-.06); rn=ra+(want-ra)*h; an=A+np.cos(f)*rn; bn=B+np.sin(f)*rn; vs[k]=wr+T2[:,None]*d+an[:,None]*e1+bn[:,None]*e2
    x=.5*ss(T2,-.035,.004); W[k]*=(1-x)[:,None]; W[k,hand]+=x; print('cuff',len(k),'points, radius',(m[T>-.02].mean()*1000).round(),'->',(rn[T>-.02].mean()*1000).round(),'skin',(rs[T>-.02].mean()*1000).round(),'mm'); return vs,W
