"""Madam's skin: python paint.py shape.npz OUT_DIR. Fewer triangles, a flat map of the skin, stripes and fur worked out for every dot of it, then bones (rig.py)."""
import sys,numpy as np,trimesh,xatlas,fast_simplification as fs
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
from PIL import Image
a=np.load(sys.argv[1]);O=sys.argv[2];N=2048;TR=int(sys.argv[3]) if len(sys.argv)>3 else 15000
m=trimesh.Trimesh(a['v'],a['f'],process=False);trimesh.smoothing.filter_taubin(m,iterations=10)
v,f=np.array(m.vertices,np.float32),np.array(m.faces)
# the head keeps more triangles: simplify it as if it were larger
w=v.copy();h=np.clip((w[:,2]-.72)/.1,0,1)
big=1+1.1*h;c=np.array([0,.95,.72]);w=(w-c)*big[:,None]+c
pw=np.clip((.14-v[:,1])/.06,0,1);w2=w.copy()
V,F=fs.simplify(w.astype(np.float32),f.astype(np.int32),target_count=TR,agg=3)
# back to the true size: closest point on the shape is the corner it came from
from scipy.spatial import cKDTree
d,i=cKDTree(w).query(V);V=v[i]
L=trimesh.Trimesh(V,F,process=True);V=np.array(L.vertices);F=np.array(L.faces);nrm=np.array(L.vertex_normals);print('tris',len(F))
vm,ix,uv=xatlas.parametrize(V.astype(np.float32),F.astype(np.uint32),nrm.astype(np.float32))
V2=V[vm];N2=nrm[vm];print('uv corners',len(vm))
# where on the body every dot lies
P=np.zeros((N,N,3),np.float32);M=np.zeros((N,N,3),np.float32);on=np.zeros((N,N),bool)
for t in ix:
    q=uv[t]*N-.5;x0,y0=np.floor(q.min(0)).astype(int)-1;x1,y1=np.ceil(q.max(0)).astype(int)+2;x0=max(x0,0);y0=max(y0,0);x1=min(x1,N);y1=min(y1,N)
    X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1));A,B,C=q;den=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1])
    if abs(den)<1e-9: continue
    u=((B[1]-C[1])*(X-C[0])+(C[0]-B[0])*(Y-C[1]))/den;w_=((C[1]-A[1])*(X-C[0])+(A[0]-C[0])*(Y-C[1]))/den;z=1-u-w_
    k=(u>-.02)&(w_>-.02)&(z>-.02)
    if not k.any(): continue
    b=np.stack([u[k],w_[k],z[k]],1);yy,xx=Y[k],X[k];P[yy,xx]=b@V2[t];M[yy,xx]=b@N2[t];on[yy,xx]=True
print('filled',on.mean().round(3));idx=np.argwhere(on);p=P[on];n=M[on];n/=np.linalg.norm(n,axis=1)[:,None]+1e-9
R=np.random.default_rng(7);G=R.random((64,64,64)).astype(np.float32)
def ns(q,s,o=0): return map_coordinates(G,((q*s+o)%64).T,order=1,mode='wrap')
def fb(q,s,o=0): return ns(q,s,o)*.6+ns(q,s*2.1,o+9)*.4
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
x,y,z=p.T;u=np.abs(x);side=n[:,0]*np.sign(x)
S=1.15;hp=(p-[0,.93,.80])/S+[0,.93,.80];hx,hy,hz=np.abs(hp[:,0]),hp[:,1],hp[:,2]   # the head in the sculptor's numbers
n1=fb(p,5.)-.5;n2=fb(p,14.,20)-.5;n3=fb(p,45.,31)-.5
head=sm(.80,.84,z+ .25*(y-.9));tail=sm(-.70,-.76,z)*(y>.1);leg=sm(.50,.44,y)*(1-tail)*(1-head);hind=(z<-.1)
# --- ochre and white
white=sm(.545,.475,y+.05*n1+.03*n2)*(1-leg)*(1-tail)*(1-head)
white=np.maximum(white,sm(.25,-.45,n[:,1])*(1-head)*(1-leg)*sm(.72,.6,y)*.95)
white=np.maximum(white,leg*sm(.10,-.45,side+.25*n2)*.95)
white=np.maximum(white,leg*sm(.10,.03,y)*.35)
white=np.maximum(white,(1-head)*sm(.45,.62,z)*sm(.80,.66,y+.08*n1)*.9)
white=np.maximum(white,tail*sm(.0,-.5,n[:,1])*.7)
E=np.array([.0520,.9915,.989]);de=np.sqrt((hx-E[0])**2*1.0+(hy-E[1])**2*1.5+(hz-E[2])**2)
muz=sm(.062,.045,np.sqrt((hx-.036)**2+(hy-.922)**2*1.3+(hz-1.05)**2*.8));hw=muz;wn0=.02*n2+.012*n3
hw=np.maximum(hw,sm(.925,.895,hy+.2*(hx-.05)))                                        # chin, throat
hw=np.maximum(hw,sm(.036,.008,np.sqrt(((hx-.054)*.75)**2+((hy-1.022-.35*(hx-.05))*1.35)**2+((hz-.96)*.6)**2)+wn0)*.92)  # over the eye
hw=np.maximum(hw,sm(.052,.030,np.sqrt(((hx-.100)*.5)**2+((hy-.915)*.8)**2+((hz-.865)*1.1)**2))) # cheek
hw=np.maximum(hw,sm(.028,.004,np.sqrt(((hx-.056)*.7)**2+((hy-.962)*1.1)**2+((hz-.985)*.6)**2)+wn0)*.6)  # under the eye
ear=sm(1.055,1.075,hy-.25*(hx-.09))*sm(.055,.070,hx);earin=ear*sm(-.1,.35,n[:,2]);hw=np.where(ear>.5,earin*(.25+.5*sm(.030,.046,np.hypot((hx-.098)*1.2,hy-1.083))),hw)
white=white*(1-head)+hw*head
och=np.array([.52,.225,.058])[None]*(1+.0*y[:,None]);och=och*(1-.30*sm(.74,.90,y)*(1-head))[:,None]+np.array([.10,.05,.01])*n1[:,None]
och=och+(np.array([.62,.34,.13])-och)*(sm(.70,.56,y)*(1-head)*.6)[:,None]
wh=np.array([.86,.82,.74])[None];col=och*(1-white[:,None])+wh*white[:,None]
# --- stripes
cell=lambda c,k: G[(c*7+k).astype(int)%64,(c*3+k*5).astype(int)%64,(k*11)%64]
def bands(s,lam,top,lo,hi,wid,o):
    """dark bands across s; each has its own length, width, and some split in two"""
    c=np.floor(s/lam);x=p[:,0]*0;r=np.abs((s/lam-c)-.5)*2;a=cell(c+30*(x>0),o);b=cell(c+30*(x>0),o+1);e=cell(c+30*(x>0),o+2)
    L=lo+(hi-lo)*a;t=np.clip((1-top)/np.maximum(L,.05),0,1.3);W=wid*(.65+.7*b)*(1-t**2.2)+.10*n3*(t<1)
    k=sm(.06,-.06,r-W);spl=(e>.5)*sm(.25,.5,t)*sm(.97,.85,t);return k*(1-spl*sm(.10,-.02,r-W*.42))
ht=np.clip((y-.48)/.42,0,1);s=z+.10*(ht-.6)**2*np.sign(.1-z)+.085*n1+.030*n2-.10*(1-ht)*sm(.1,-.5,z)
body=bands(s,.112,ht,.50,1.10,.42,1);body=np.maximum(body,bands(s+.056,.112,ht,.05,.60,.15,5)*.95)
low=bands(s+.03,.11,1-ht+.15,.25,.6,.26,9)*.9;body=np.maximum(body,low*sm(.5,.25,ht))
few=sm(.20,.34,z+.10*n1)*sm(.92,.78,y+.06*n1);nk=bands(z*.8-y*.6+.07*n1+.02*n2,.135,sm(.50,.95,y),.35,.9,.20,21)*.9
body=body*(1-few)+nk*few*sm(.60,.70,y+.08*n2)        # few on shoulder and neck
sl=y+.06*n1+.03*n2+.10*z*(hind);rl=np.abs((sl/.072)%1-.5)*2;cl=np.floor(sl/.072)
lk=sm(.06,-.06,rl-(.34+.22*cell(cl+9*hind,14))*np.where(hind,1,.55)*sm(-1.0,.1,np.where(hind,side-.6*n[:,2],-side+.1)))*sm(.10,.17,y)
T=np.array([(.835,-.66),(.770,-.79),(.640,-.875),(.480,-.920),(.335,-.975),(.235,-1.065),(.200,-1.18),(.225,-1.30),(.285,-1.39)]);sg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(T,axis=0),axis=1))]
from scipy.interpolate import CubicSpline
q=CubicSpline(np.arange(9),np.c_[T,sg])(np.linspace(0,8,200));al=np.zeros(len(p));tt=tail>0;al[tt]=q[cKDTree(q[:,:2]).query(p[tt][:,1:])[1],2]
rt=np.abs((al/.098+.10*n2*2)%1-.5)*2;tk=np.maximum(sm(.06,-.06,rt-.40-.10*n2-.25*sm(-.6,.8,n[:,1])),sm(sg[-1]-.10,sg[-1]-.07,al))
dark=body*(1-leg)*(1-tail)+lk*leg;dark=dark*(1-tail)+tk*tail
# --- the face: every mark on both sides alike, only a breath different
wn=.006*n3+.010*n2;hk=np.zeros(len(p));fore=sm(1.005,1.02,hy)*(1-ear)
ra=np.sqrt((hx*.78)**2+((hy-.985)*1.0)**2+((hz-.97)*.9)**2)+wn
hk=np.maximum(hk,fore*sm(.10,-.12,np.abs((ra/.0235)%1-.5)*2-.44-.10*n2*2)*sm(.010,.018,hx+.002)*sm(.072,.084,ra))
for bx_,y0,y1,sl_,w_ in((.0155,1.008,1.044,.30,.0036),(.034,1.014,1.050,.55,.0042),(.060,1.016,1.046,.75,.0040),(.024,1.040,1.075,.10,.0034)):
    hk=np.maximum(hk,sm(w_,w_*.35,np.abs(hx-bx_-sl_*(hy-y0)+wn*.6))*sm(y0-.004,y0+.008,hy)*sm(y1+.004,y1-.012,hy)*(1-ear)*(hz>.86))
hk=np.maximum(hk,sm(.0045,.002,np.abs(hx-.007-.22*(hy-1.03)+wn*.5))*sm(1.030,1.040,hy)*sm(1.085,1.070,hy)*.9)
rc=np.sqrt(((hz-1.035)*1.)**2+((hy-.955)*.75)**2)+wn
for r0,w0,lo,hi in((.112,.0060,.93,1.00),(.142,.0095,.875,1.01),(.170,.0075,.90,.985),(.200,.012,.86,1.02),(.228,.007,.84,.96)):
    hk=np.maximum(hk,sm(.0035,-.002,np.abs(rc-r0)-w0*sm(0,.03,hy-lo)*sm(0,.04,hi-hy))*(hx>.05)*(1-ear))
hk=np.maximum(hk,sm(.0290,.0235,np.sqrt((hx-E[0])**2+((hy-.9905-.28*(hx-E[0]))*1.45)**2+((hz-E[2])*.8)**2))*(1-ear))                                             # black rim of the eye
hk=np.maximum(hk,sm(.0065,.003,np.sqrt((hx-.0300-.25*(hy-.975))**2+(np.clip(.955-hy,0,1)+np.clip(hy-.990,0,1))**2+(hz-1.005)**2*.25))*.95)  # tear line
hk=np.maximum(hk,sm(.045,.085,hx-.030)*sm(.010,.003,np.abs(hy-.996-.28*(hx-.075)))*sm(.115,.095,hx)*.85) # from the eye's corner back
hk=np.maximum(hk,ear*(1-earin)*sm(.15,-.15,n[:,2])*(1-sm(.021,.014,np.sqrt((hx-.100)**2+(hy-1.083)**2))))  # back of the ear, with its white spot
dark=dark*(1-head)+hk*head
spot=(hk*0+1)*head*(1-hk)*(ear>.5)*(earin<.3)*sm(.021,.014,np.sqrt((hx-.100)**2+(hy-1.083)**2));col=col*(1-spot[:,None])+wh*spot[:,None]
ink=np.array([.030,.024,.020])[None];col=col*(1-dark[:,None])+ink*dark[:,None]
# --- fur: thin strokes that lie the way the hair does
fl=np.stack([np.zeros(len(p)),np.full(len(p),-.35),np.full(len(p),-1.)],1);fl[leg>.5]=[0,-1,-.15];hd=head>.5
fc=hp[hd]-np.array([0,.955,1.11]);fc[:,0]=p[hd][:,0]-0;fl[hd]=fc/np.linalg.norm(fc,axis=1)[:,None]
if tt.any():
    tg=np.gradient(q[:,:2],axis=0);tg/=np.linalg.norm(tg,axis=1)[:,None];j=cKDTree(q[:,:2]).query(p[tt][:,1:])[1];fl[tt]=np.c_[np.zeros(tt.sum()),tg[j]]
fl+=.22*np.stack([ns(p,9,1)-.5,ns(p,9,2)-.5,ns(p,9,3)-.5],1);fl-=n*(fl*n).sum(1)[:,None];fl/=np.linalg.norm(fl,axis=1)[:,None]+1e-9;cr=np.cross(n,fl)
def hair(cell_,lng,o,k=14):
    # dots of noise drawn out along the way the hair lies: real strokes, whatever way that turns
    c=np.zeros(len(p),np.float32);w=0
    for t in np.linspace(-.5,.5,k):
        e=1-abs(t)*1.2;c+=e*ns(p+fl*(t*lng),1/cell_,o);w+=e
    c/=w;c-=c.mean();return np.clip(c/(c.std()*2.2),-1,1)
fu=.55*hair(.0017,.026,3)+.45*hair(.0034,.050,17)
hgt=np.clip(.5+.5*fu,0,1);col=col*(1+(.36*fu)[:,None]*(1-.3*white[:,None]))
# dark between the toes and deep folds
toe=sm(.075,.05,y)*0;bare=np.zeros(len(p))
# --- nose, lips, whisker dots
nose=sm(.0235,.0195,np.sqrt(hx**2+((hy-.9585)*1.35)**2+((hz-1.103)*.9)**2))*(hz>1.085);col=col*(1-nose[:,None])+np.array([.30,.115,.090])*(.85+.3*ns(p,160)[:,None])*nose[:,None]
nos=sm(.0075,.0045,np.sqrt((hx-.0130)**2+((hy-.9525)*1.4)**2+((hz-1.108)*.4)**2));
la,lb=np.array([0,.914,1.100]),np.array([.034,.903,1.080]);lc=np.array([.066,.912,.998]);hq=np.c_[hx,hy,hz]
def seg(a,b):
    d=b-a;t=np.clip(((hq-a)@d)/(d@d),0,1);return np.linalg.norm(hq-a-t[:,None]*d,axis=1)
lip=np.maximum(sm(.0060,.0028,np.minimum(seg(la,lb),seg(lb,lc))*.8),sm(.0034,.0016,seg(np.array([0,.944,1.108]),np.array([0,.917,1.104]))));lip=np.maximum(lip,nos)
for r_ in range(4):
    for c_ in range(5):
        q_=np.array([.030+.0085*c_,.941-.0085*r_-.0005*c_,0]);lip=np.maximum(lip,.8*sm(.0022,.0012,np.hypot(hx-q_[0],hy-q_[1]))*(hz>1.02)*head)
col=col*(1-lip[:,None]*.92)+np.array([.035,.020,.020])*lip[:,None]*.92
claw=0;rough=np.clip(.86-.10*fu,.5,1)*(1-nose)+.38*nose
im=np.zeros((N,N,3),np.float32);im[on]=np.clip(col,0,1);hm=np.full((N,N),.5,np.float32);hm[on]=hgt*(1-nose)+.5*nose
# over the edges of each piece
j=distance_transform_edt(~on,return_distances=False,return_indices=True);im=im[tuple(j)];hm=hm[tuple(j)]
gx=np.roll(hm,-1,1)-np.roll(hm,1,1);gy=np.roll(hm,-1,0)-np.roll(hm,1,0);K=.55;nm=np.stack([-gx*K,gy*K,np.ones_like(hm)],2);nm/=np.linalg.norm(nm,axis=2)[:,:,None]
srgb=np.where(im<=.0031308,im*12.92,1.055*np.power(np.maximum(im,1e-6),1/2.4)-.055)
Image.fromarray((np.clip(srgb,0,1)*255).astype(np.uint8)).save(O+'/skin.png');Image.fromarray(((nm*.5+.5)*255).astype(np.uint8)).resize((1024,1024),Image.LANCZOS).save(O+'/hair.png')
np.savez(O+'/low.npz',v=V2,n=N2,f=ix,uv=np.c_[uv[:,0],1-uv[:,1]],weld=vm,V=V,F=F);print('done')
