# the lie of the land and its picture from above, in map metres
import numpy as np,math
NEAR=(-230,270,-160,340);FAR_=(-1100,1100,-1100,1100)
def _noise(x,z,s,seed):
    r=np.random.RandomState(seed);T=r.rand(64,64);u=np.asarray(x,float)/s+31.7;v=np.asarray(z,float)/s+17.3;i=np.floor(u).astype(int);j=np.floor(v).astype(int);a=u-i;b=v-j;a=a*a*(3-2*a);b=b*b*(3-2*b);g=lambda p,q:T[p%64,q%64]
    return (g(i,j)*(1-a)+g(i+1,j)*a)*(1-b)+(g(i,j+1)*(1-a)+g(i+1,j+1)*a)*b
def fbm(x,z,s,o=5,seed=1): return sum(_noise(x,z,s/2**k,seed+k)*.5**k for k in range(o))/sum(.5**k for k in range(o))
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def height(x,z):
    x=np.asarray(x,float);z=np.asarray(z,float)
    flat=np.minimum(sm(230,330,np.abs(x-20)),1)*(1-sm(-1,0,0))*0;out=np.maximum.reduce([sm(200,420,np.abs(x-20)),sm(335,470,z),sm(155,330,-z)])
    roll=(fbm(x,z,190,4,3)-.42)*34+(fbm(x,z,900,3,9)-.4)*90*sm(600,1100,np.hypot(x,z-100))
    near_g=1-sm(20,70,np.abs(z-130))   # level at the edge of the gorge
    y=out*(1-near_g*.85)*np.maximum(roll,-3)
    d=np.hypot((x-35)/1.25,(z-622)/1.0);hill=61.5*np.exp(-(d/125)**2)*(1+.10*(fbm(x,z,45,3,21)-.5));top=1-sm(9,26,np.hypot(x-35,z-611))
    y=y*(1-sm(0,1,hill/30))+hill
    y=y*(1-top)+61.5*top
    ridge=sm(700,1080,z)*(4+62*fbm(x,z,330,5,33))+sm(420,900,-z)*(30+80*fbm(x,z,300,5,43))+sm(520,1000,np.abs(x))*(16+66*fbm(x,z,300,5,53))
    return y+ridge*(1-near_g*.93)
