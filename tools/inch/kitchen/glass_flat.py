# glass_flat.py DIR : pieces that came to rest on their edge tip over in the last 0.8 s, so that nobody steps into them. Run after glass_fall.mjs
import json,sys,numpy as np
D=sys.argv[1];d=json.load(open(D+'/pane.json'));f=np.fromfile(D+'/pane.bin','<i2').reshape(d['n'],d['count'],7).copy();F=f/32767;S=sorted([s for s in d['shards'] if s['k']>=0],key=lambda s:s['k']);lo,sp=np.array(d['lo']),np.array(d['sp']);FL=.3;X=(10.8,13.3,14.8);N=24
def mul(a,b): x,y,z,w=a;X_,Y,Z,W=b;return np.array([w*X_+x*W+y*Z-z*Y,w*Y-x*Z+y*W+z*X_,w*Z+x*Y-y*X_+z*W,w*W-x*X_-y*Y-z*Z])
def R(q): x,y,z,w=q/np.linalg.norm(q);return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
for k,s in enumerate(S):
    L=np.array([[a-s['c'][0],b-s['c'][1],0] for a,b in s['p']])*.96;q=F[-1,k,3:]/np.linalg.norm(F[-1,k,3:]);p=(F[-1,k,:3]+1)/2*sp+lo;r=R(q);w=L@r.T+p
    if w[:,1].min()>FL+.05 or w[:,1].max()<FL+.004: continue
    n=r[:,2];up=np.array([0,1. if n[1]>=0 else -1,0]);c=np.cross(n,up);t=np.array([*c,1+n@up]);t/=np.linalg.norm(t);q1=mul(t,q);w1=L@R(q1).T+p;p1=p.copy();p1[1]=FL+.0025
    zmin=7.40 if 12.3<p[0]<13.3 and p[2]<7.65 else 7.65;p1[2]+=max(0,zmin+.004-w1[:,2].min())
    if zmin==7.40: p1[0]-=max(0,w1[:,0].max()-(13.3-.004))
    for i in range(N):
        u=(i+1)/N;u=u*u;j=d['n']-N+i;a=F[j,k,3:]/np.linalg.norm(F[j,k,3:]);b=q1*(1 if a@q1>=0 else -1);x=a*(1-u)+b*u;x/=np.linalg.norm(x);y=((F[j,k,:3]+1)/2*sp+lo)*(1-u)+p1*u;h=(L@R(x).T)[:,1].min();y[1]=max(y[1],FL+.0025-h) if u<1 else p1[1]
        f[j,k]=np.round(np.concatenate([(y-lo)/sp*2-1,x])*32767)
    w1=L@R(q1).T+p1;print(k,'lies flat now',w1.min(0).round(3),w1.max(0).round(3))
f.astype('<i2').tofile(D+'/pane.bin')
