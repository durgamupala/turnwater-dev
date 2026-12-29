# meas.py EX.npz HEIGHT : round measures (cm) of the body at its real height, as a tailor takes them
import sys,numpy as np
from scipy.spatial import ConvexHull
d=np.load(sys.argv[1]); H=float(sys.argv[2]); V=d['body|V'].astype(float); g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); y0=V[g][:,1].min(); S=(H-.022)/(V[g][:,1].max()-y0); V=(V-[0,y0,0])*S
bn=[str(b) for b in d['bn']]; J=lambda k:(d['bh'][bn.index(k)]-[0,y0,0])*S; Q=d['body|Q']; Q=Q[g[Q].all(1)]; W=d['body|W']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]
arm=W[:,[i for i,b in enumerate(bn) if b[:4] in('uppe','lowe','hand','inde','midd','ring','pink','thum')]].sum(1)
def cut(c,ax,ok):
    ax=ax/np.linalg.norm(ax); s=(V-c)@ax; t=T[ok[T].all(1)]; p=[]
    for a,b in((0,1),(1,2),(2,0)):
        i,j=t[:,a],t[:,b]; m=(s[i]<0)!=(s[j]<0); i,j=i[m],j[m]; k=(s[i]/(s[i]-s[j]))[:,None]; p.append(V[i]+(V[j]-V[i])*k)
    p=np.concatenate(p); u=np.cross(ax,[.3,.2,.9]); u/=np.linalg.norm(u); w=np.cross(ax,u); q=np.c_[p@u,p@w]; h=ConvexHull(q); return h.area*100
Y=lambda y,ok:cut(np.array([0,y,0]),np.array([0,1.,0]),ok)
body=arm<.5; hip,kn,an=J('thigh_l'),J('calf_l'),J('foot_l'); sh,el,wr=J('upperarm_l'),J('lowerarm_l'),J('hand_l'); side=V[:,0]>0
r=dict(chest=max(Y(y,body) for y in np.arange(sh[1]-.18,sh[1]-.08,.02)),waist=min(Y(y,body) for y in np.arange(hip[1]+.08,hip[1]+.26,.02)),hip=max(Y(y,body) for y in np.arange(hip[1]-.10,hip[1]+.05,.02)))
nk,hd=J('neck_01'),J('head'); r['neck']=min(cut(nk+(hd-nk)*t,hd-nk,body&(np.abs(V[:,0])<.10)) for t in(.4,.6,.8,.95))
al=(arm>.4)&side; r['upperarm']=max(cut(sh+(el-sh)*t,el-sh,al) for t in(.45,.55,.65)); r['forearm']=max(cut(el+(wr-el)*t,wr-el,al) for t in(.15,.25,.35)); r['wrist']=min(cut(el+(wr-el)*t,wr-el,al) for t in(.9,.95,1.))
lg=side&body&(V[:,1]<hip[1]); r['thigh']=cut(hip+(kn-hip)*.25,kn-hip,lg); r['knee']=cut(kn,kn-hip,lg); r['calf']=max(cut(kn+(an-kn)*t,an-kn,lg) for t in(.25,.32,.4)); r['ankle']=min(cut(kn+(an-kn)*t,an-kn,lg) for t in(.8,.88,.94))
r['shoulders wide']=np.ptp(V[g&(V[:,1]>sh[1]-.12)&(V[:,1]<sh[1]+.03)&(arm<.97)][:,0])*100; r['inside leg']=hip[1]*100-7; r['arm']=(np.linalg.norm(sh-el)+np.linalg.norm(el-wr))*100; r['head high']=(V[g][:,1].max()-V[g&(np.abs(V[:,0])<.02)&(V[:,2]>hd[2]+.04)&(V[:,1]>hd[1]-.08)][:,1].min())*100
print(sys.argv[1],{k:round(float(v),1) for k,v in r.items()})
