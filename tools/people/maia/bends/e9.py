from shapes import *
from PIL import Image,ImageDraw
IM=Image.new('RGB',(1600,800),'white'); DR=ImageDraw.Draw(IM)
Z=np.load('shapes.npz'); ks=[k for k in Z if k.startswith('knee_l')]; print(ks)
for r,g in enumerate((120,145)):
    p,ex=JOBS[f'knee_l_{g}']; x,lb,M_,Dd,Vp,sk=target(p); d=Z[f'knee_l_{round(g+made["knee"])}']; y,_=skin(Dd,d=d); J=JN['knee','l']; G,X=rig(Dd); K=X[J.lo]; u1,u2=G[J.up]@J.u1,G[J.lo]@J.u2; n=nr(-u1-u2); m=nr(u2-u1); h=G[J.up]@J.h
    q=np.c_[(y-K)@n,(y-K)@m,(y-K)@h]; lm=LIMB['knee','l']>.5
    for c,z in enumerate((.02,.05,.09,.14)):
        f=T[lm[T].all(1)]; s=q[f]; e=[]
        for a,b in((0,1),(1,2),(2,0)):
            A,B=s[:,a],s[:,b]; t=(z-A[:,1])/(B[:,1]-A[:,1]+1e-12); ok=(t>=0)&(t<=1); e.append(np.where(ok[:,None],A+t[:,None]*(B-A),np.nan))
        e=np.concatenate(e); e=e[~np.isnan(e[:,0])]; [DR.ellipse((c*400+200+v[2]*1700-1,r*400+200-v[0]*1700-1,c*400+200+v[2]*1700+1,r*400+200-v[0]*1700+1),fill='black') for v in e]; DR.text((c*400+5,r*400+5),f'{g} at {z}',fill='red')
IM.save('/tmp/vw/e9.png')
