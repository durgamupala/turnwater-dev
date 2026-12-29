# groundpic.py : near.png (4096) and far.png (4096), the colour of the ground from above, mixed from scanned pictures
import numpy as np,os,sys;from PIL import Image;from scipy.ndimage import gaussian_filter,distance_transform_edt
import plan;from ground import *
Image.MAX_IMAGE_PIXELS=None;W='/home/user/w';lin=lambda a:(a/255.)**2.2
def tex(n): return lin(np.asarray(Image.open(f'{W}/ph/tex/{n}_col.jpg').convert('RGB').resize((1024,1024)),'f4')).astype('f4')
def till(t,X,Z,size,turn=0):
    c,s=np.cos(turn),np.sin(turn);u=((X*c-Z*s)/size*1024).astype(int)%1024;v=((X*s+Z*c)/size*1024).astype(int)%1024;return t[v,u]
def two(t,X,Z,s,seed):   # the same picture twice, turned and in another size, so that no pattern shows from the air
    m=sm(.4,.6,fbm(X[::8,::8],Z[::8,::8],23,3,seed)).repeat(8,0).repeat(8,1)[:X.shape[0],:X.shape[1],None].astype('f4');return till(t,X,Z,s)*m+till(t,X+31,Z+7,s*1.37,1.1)*(1-m)
G1,G2,DI,CO,GR,BR=[tex(n) for n in('aerial_grass_rock','sparse_grass','dirt_aerial_02','cobblestone_floor_08','gravel_road','grass_path_2')]
def low(f,X,Z): return np.asarray(Image.fromarray(f(X[::8,::8],Z[::8,::8]).astype('f4')).resize((X.shape[1],X.shape[0]),3))
def make(rect,N,name,near):
    x=np.linspace(rect[0],rect[1],N,endpoint=False);z=np.linspace(rect[2],rect[3],N,endpoint=False);X,Z=np.meshgrid(x,z);X=X.astype('f4');Z=Z.astype('f4');px=N/(rect[1]-rect[0])
    n1=low(lambda a,b:fbm(a,b,60,5,91),X,Z)[...,None];n2=low(lambda a,b:fbm(a,b,17,4,95),X,Z)[...,None]
    A=two(G1,X,Z,11 if near else 34,97)*np.array([.86,1.0,.78]);B=two(G2,X,Z,9 if near else 28,98)*np.array([.8,.95,.7]);m=sm(.35,.62,n1);C=(A*m+B*(1-m));l=C@np.array([.25,.65,.1]);l=l/l.mean();C=(l[...,None]**.8*np.array([.088,.112,.046])*(.8+.4*n1)*np.array([1,1,1])+.12*C)*(.7+.6*n2);C=C*(1+np.array([.22,.02,-.1])*(n2-.5)*2)
    DI2=lambda D:(D*.45+.55*(D@np.array([.3,.6,.1]))[...,None]*np.array([1.12,1,.82]))
    if not near:   # fields with hedges, woods
        from scipy.spatial import cKDTree
        r=np.random.RandomState(4);q=np.arange(-1300,1300,92.);S_=np.array([(a+r.uniform(-38,38)+(j%2)*46,b+r.uniform(-34,34)) for j,b in enumerate(np.arange(-1300,1300,78.)) for a in q]);wx=X[::2,::2]+22*low(lambda a,b:fbm(a,b,120,3,7),X,Z)[::2,::2];dd,ii=cKDTree(S_).query(np.stack([wx,Z[::2,::2]],-1).reshape(-1,2),k=2,workers=4)
        up=lambda a:np.asarray(Image.fromarray(a.reshape(wx.shape).astype('f4')).resize((N,N),1));near2=lambda a:a.reshape(wx.shape).repeat(2,0).repeat(2,1);ed=up((dd[:,1]-dd[:,0])*.6);hv=r.rand(len(S_));h=near2(hv[ii[:,0]]).astype('f4')
        col=np.stack([.75+.7*h,.85+.35*h,.6+.3*np.modf(h*7)[0]],-1);D=0;bare=(h>.78)[...,None];D=DI2(two(DI,X,Z,30,99))*.55;rowl=(.93+.07*np.sin((X*np.cos(h*6)+Z*np.sin(h*6))*1.6))[...,None];F=np.where(bare,D,C*col*1.1)*rowl;hill=np.hypot((X-35)/1.25,Z-622)[...,None];k=sm(150,240,hill);C=C*np.array([1.5,1.3,1.2])*(1-k)+F*k
        hd=(1-sm(1.2,3.0,ed))[...,None]*k;C=C*(1-hd)+np.array([.02,.032,.014])*(.6+.8*n2)*hd
        wd=sm(.56,.6,low(lambda a,b:fbm(a,b,210,4,101),X,Z))[...,None]*k;sp=low(lambda a,b:fbm(a,b,17,3,103),X,Z)[...,None];C=C*(1-wd)+np.array([.018,.03,.013])*(.5+1.3*sp)*wd
        pt=np.exp(-((X-(35+14*np.sin(Z/40)+(Z-600)*.1))/2.2)**2)*((Z>340)&(Z<606));C=C*(1-pt[...,None]*.8)+D*pt[...,None]*.8
    else:
        def mask(rs,soft):
            M=np.zeros((N,N),'f4')
            for r in rs: a,b=sorted(r[:2]);M[int(max(0,(r[2]-rect[2])*px)):int(max(0,(r[3]-rect[2])*px)),int(max(0,(a-rect[0])*px)):int(max(0,(b-rect[0])*px))]=1
            return gaussian_filter(M,soft*px)
        st=mask([s for s in plan.STREETS],.35);hs=np.maximum(mask([h['r'] for h in plan.H],.5),mask([plan.CH['nave'],plan.HCH['nave']],.5));wear=gaussian_filter((hs>.1).astype('f4'),1.6*px);d=np.clip(wear*1.7+gaussian_filter(st,1.3*px)*.9+.5*(n2[...,0]-.45),0,1)[...,None]
        D=DI2(two(DI,X,Z,8,99))*.55;C=C*(1-d*.85)+D*d*.85
        Cb=two(CO,X,Z,3.6,105)*(.34+.3*n2);s=np.clip((st+.35*(n2[...,0]-.5)-.4)/.2,0,1)[...,None];C=C*(1-s)+Cb*s
        dirt=np.clip(s*sm(.55,.75,n1),0,1)*.5;C=C*(1-dirt)+D*dirt
        for (x0,x1,z0,z1) in [h['r'] for h in plan.H if h['f'][1]=='z' and not h.get('home')]:   # beds of vegetables behind some houses
            pass
    im=np.clip(C,0,1)**(1/2.2);Image.fromarray((im*255+.5).astype('u1')).save(f'{W}/town/{name}.png');Image.fromarray((im[::4,::4]*255).astype('u1')).save(f'{W}/town/{name}_s.jpg')
make(NEAR,4096,'near',True);make(FAR_,4096,'far',False)
