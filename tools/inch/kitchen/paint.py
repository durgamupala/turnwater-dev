# pictures made here, not found: paint, glaze, iron, enamel, crumb, shell. paint.py OUT
import numpy as np,sys,os
from PIL import Image
from scipy.ndimage import gaussian_filter as G
O=sys.argv[1];os.makedirs(O,exist_ok=True);r=np.random.default_rng(3);N=512
def n(s,a=1,w=N,h=N):
    v=G(r.standard_normal((h,w)),(s,s*a),mode='wrap');v-=v.min();return v/v.max()
def nz(s,a=1,**k): v=n(s,a,**k);return (v-v.mean())/v.std()
S=lambda v:np.clip(v,0,1)
def save(name,c): Image.fromarray((S(c)*255).astype('u1')).save(f'{O}/{name}.png')
def nor(name,h,k):
    dy=(np.roll(h,1,0)-np.roll(h,-1,0))*k;dx=(np.roll(h,1,1)-np.roll(h,-1,1))*k;v=np.stack([dx,-dy,np.ones_like(h)],-1);v/=np.linalg.norm(v,axis=-1,keepdims=True);save(name+'_nor',v*.5+.5)
def arm(name,rough,metal=0.,ao=1.): save(name+'_arm',np.stack([np.broadcast_to(ao,(N,N)),rough,np.broadcast_to(metal,(N,N))],-1))
C=lambda *c:np.array(c,float)[None,None]
srgb=lambda v:np.where(v<=.0031308,v*12.92,1.055*np.clip(v,1e-9,1)**(1/2.4)-.055)
# old oil paint on wood, brush strokes along v, worn to the wood in places
def painted(name,col,wear):
    strokes=nz(1.2,.0,)*0 ; st=G(r.standard_normal((N,N)),(40,.9),mode='wrap');st/=st.std();low=nz(50);mid=nz(12);grain=G(r.standard_normal((N,N)),(60,1.6),mode='wrap');grain/=grain.std()
    w=S((nz(6,.35)*.6+mid*.5+grain*.45-wear)*3);c=C(*col)*(1+.05*low+.035*st+.02*mid)[...,None];wood=C(.34,.23,.14)*(1+.25*grain)[...,None]
    c=c*(1-w[...,None])+wood*w[...,None];c*=(1-.25*S(nz(3)-2.2))[...,None];save(name+'_col',srgb(c));nor(name,st*.35+grain*.15-w*1.2,.35);arm(name,.48+.05*mid+.03*st+.3*w)
painted('sage',(.235,.285,.225),2.0);painted('cream',(.60,.54,.42),2.3);painted('blue',(.105,.165,.205),1.75)
# cast iron, blacked with polish
a=nz(.9)*.35+nz(3.5)*.5;b=nz(30);f=.35*S((nz(9)-1.9)*1.2)*S(.5+nz(2.5));save('iron_col',srgb(C(.028,.027,.026)*(1+.18*b+.1*a)[...,None]*(1-f[...,None])+C(.09,.05,.03)*f[...,None]));nor('iron',a,.07);arm('iron',.46+.06*b+.03*a+.25*f,1-.5*f)
# steel, brass, copper: rubbed
def metal(name,col,ro):
    s=nz(1,1)*.4+G(r.standard_normal((N,N)),(.7,22),mode='wrap')*6;s/=s.std();b=nz(35);t=S((nz(14)-1)*.7)
    save(name+'_col',srgb(C(*col)*(1+.08*b)[...,None]*(1-.45*t[...,None])));nor(name,s,.04);arm(name,ro+.05*b+.03*s+.18*t,1.)
metal('steel',(.52,.51,.49),.30);metal('brass',(.62,.42,.17),.28);metal('grey_steel',(.24,.235,.225),.42)
# glazes: a little uneven, fine cracks, brown specks
def glaze(name,col,speck,ro=.16):
    low=nz(45);mid=nz(9);sp=S((nz(1.3)-3.1+ (0 if speck else 9))*2);c=C(*col)*(1+.05*low+.025*mid)[...,None];c=c*(1-.7*sp[...,None])+C(.16,.09,.045)*.7*sp[...,None];save(name+'_col',srgb(c));nor(name,G(r.standard_normal((N,N)),8,mode='wrap')*8,.25);arm(name,ro+.03*mid+.05*S(low))
glaze('stoneware',(.60,.53,.41),True,.22);glaze('china',(.72,.70,.65),False,.13);glaze('bowlblue',(.20,.27,.33),True,.18);glaze('sinkglaze',(.66,.62,.53),False,.2)
# enamel, blue, with chips down to dark iron
low=nz(40);sp=S((nz(1.0)-2.3)*3);ch=S((nz(7)-2.75)*8);c=C(.055,.11,.20)*(1+.08*low)[...,None];c=c*(1-sp[...,None])+C(.5,.53,.55)*sp[...,None];c=c*(1-ch[...,None])+C(.03,.024,.02)*ch[...,None];save('enamel_col',srgb(c));nor('enamel',-ch*3+nz(12)*.1,.4);arm('enamel',.15+.5*ch,.0)
# soot and ash
save('soot_col',srgb(C(.018,.016,.015)*(1+.3*nz(8))[...,None]));nor('soot',nz(2),.4);arm('soot',np.full((N,N),.95))
# crumb of the bread
h=np.ones((N,N));yy,xx=np.mgrid[:N,:N]
for _ in range(1500):
    x,y=r.random(2)*N;q=r.pareto(2.4)*1.6+1.2;q=min(q,15);e=r.uniform(.55,1);t=r.random()*3.14;dx=(xx-x+N/2)%N-N/2;dy=(yy-y+N/2)%N-N/2;u=dx*np.cos(t)+dy*np.sin(t);v=(-dx*np.sin(t)+dy*np.cos(t))/e;h=np.minimum(h,S((np.hypot(u,v)-q)/2.5+.0+.25*(q<4)))
c=C(.70,.55,.36)*(.92+.05*nz(2)+.04*nz(20))[...,None]*(.42+.58*h)[...,None];save('crumb_col',srgb(c));nor('crumb',h*4,.6);arm('crumb',np.full((N,N),.9))
# the shell: turned steel, scratches along and round, a number in chalk. u once round, v from the foot to the nose
W=1024;H=1024;low=nz(60,w=W,h=H);t=nz(1,30,w=W,h=H);c=np.broadcast_to(C(.115,.118,.112),(H,W,3))*(1+.12*low+.05*t)[...,None];hh=t*.1;ro=.50+.05*low
for _ in range(240):
    x,y=r.random(2)*W;L=r.pareto(1.5)*18+8;a=r.normal(0,.35) if r.random()<.65 else r.normal(1.57,.3);k=np.arange(0,min(L,260),.5);px=((x+np.sin(a)*k)%W).astype(int);py=np.clip(y+np.cos(a)*k,0,H-1).astype(int);s=r.uniform(.15,.5);c[py,px]=c[py,px]*(1-s)+np.array([.42,.41,.38])*s;hh[py,px]-=.45*s
from PIL import ImageDraw
I=Image.new('L',(W,H),0);d=ImageDraw.Draw(I)
def stroke(p,w=13):
    for q,e in zip(p[:-1],p[1:]):
        for k in np.linspace(0,1,60): X=q[0]+(e[0]-q[0])*k+r.normal(0,1);Y=q[1]+(e[1]-q[1])*k+r.normal(0,1);d.ellipse((X-w/2,Y-w/2,X+w/2,Y+w/2),fill=255)
D={'4':[[(70,0),(0,95),(100,92)],[(66,45),(62,160)]],'1':[[(10,30),(45,0),(48,160)]],'7':[[(0,4),(92,0),(38,160)]]}
for i,ch in enumerate('417'):
    for s in D[ch]: stroke([(560+(p[0]+i*128)*.9,430+p[1]*1.1) for p in s])
k=np.asarray(I,float)/255;k=G(k,1.2);k=k*S(.55+.45*nz(1.6,w=W,h=H))*S(1.0+.3*nz(14,w=W,h=H));c=c*(1-.85*k[...,None])+C(.68,.68,.64)*.85*k[...,None];ro=ro+.5*k
save('shell_col',srgb(c));nor('shell',hh,.35);save('shell_arm',np.stack([np.ones((H,W)),ro,1-k],-1))
