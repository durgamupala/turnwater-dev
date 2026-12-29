# the hospital room at the top of the hill (S31, S33, S34, E1, E2, S35.1), at night by one lamp. y = 0 is its floor. Nora's bed, tray and dish belong to the scenes
from kit import *
import numpy as np
begin('ward',px=1024)
X0,X1,Z0,Z1,H=-5,5,101,110,3.0
WALL=M('plaster',(.60,.585,.52)); CEIL=M('plaster',(.64,.63,.58)); DADO=M('glaze',(.47,.53,.485),size=.8); GREEN=M('paint',(.085,.135,.115)); FLOOR=M('tiles',(.34,.325,.29),size=1.1); WHITE=M('paint',(.62,.61,.56)); ENAM=M('paint',(.66,.655,.62)); FR=M('paint',(.50,.49,.44)); LINEN=M('linen',(.66,.64,.585),size=.4); WOOL=M('wool',(.17,.21,.25),size=.35); STEEL=M('steel',(.45,.45,.44)); BRASS=M('brass',(.42,.30,.13)); OAK=M('pine',(.27,.19,.12)); DARK=M('iron',(.05,.05,.055)); LEAF=M('paper',(.62,.58,.48)); SCREEN=M('linen',(.55,.57,.52),size=.5); BLUE=M('flat',(.10,.17,.27)); GLASSB=M('flat',(.13,.075,.035)); NIGHT=M('flat',(.01,.012,.018))
D=1.32   # the dado
def box(p,*a,**k): return p.box(*a,**k)
def wall(id,x0,x1,z0,z1,y0,y1,side):   # side: which way the room lies, 'x+','x-','z+','z-'
    p=Part()
    lo=max(y0,0); d=min(D,y1)
    if lo<D: p.box(x0,x1,lo,d,z0,z1,DADO,b=0,grain='y')
    if y1>D: p.box(x0,x1,max(D,y0),y1,z0,z1,WALL,b=0,grain='y')
    still(p,id)
    t=.016; q=Part()
    def strip(ya,yb,th,m,b=.004):
        if side=='z-': q.box(x0,x1,ya,yb,z0-th,z0,m,b=b)
        if side=='z+': q.box(x0,x1,ya,yb,z1,z1+th,m,b=b)
        if side=='x-': q.box(x0-th,x0,ya,yb,z0,z1,m,b=b)
        if side=='x+': q.box(x1,x1+th,ya,yb,z0,z1,m,b=b)
    if y0<=0: strip(0,.12,t,GREEN)
    if y0<D<y1: strip(D-.02,D+.035,.02,GREEN)
    if q.V: still(q,id+'_line',hard=False)
p=Part(); p.box(X0-.2,X1+.2,-.3,0,Z0-.2,Z1+.2,FLOOR,b=0,grain='x'); still(p,'ward_floor')
wall('ward_back',X0-.2,X1+.2,Z1,Z1+.2,0,H,'z-'); wall('ward_east',X1,X1+.2,Z0,Z1,0,H,'x-'); wall('ward_west',X0-.2,X0,Z0,Z1,0,H,'x+')
wall('ward_under',X0,2.6,Z0-.2,Z0,0,.75,'z+'); wall('ward_side',4.4,X1,Z0-.2,Z0,0,2.92,'z+')
p=Part(); p.box(X0,X1,2.92,H,Z0-.2,Z0,FR,b=.004); still(p,'ward_over')
p=Part(); p.box(X0-.2,X1+.2,H,H+.15,Z0-.2,Z1+.2,CEIL,b=0,grain='x'); still(p,'ward_roof')
for x in (X0,-2.5,2.4,4.2):
    p=Part(); y0=0 if x>4 else .75; p.box(x,x+.2,y0,2.92,Z0-.2,Z0,FR,b=.006,grain='y'); still(p,'ward_post%g'%x)
p=Part(); p.box(X0+.2,2.4,.75,.79,Z0-.24,Z0+.10,FR,b=.008); still(p,'ward_sill',hard=[(X0+.2,2.4,.75,.79,Z0-.2,Z0+.10)])
p=Part(); p.box(2.6,4.2,0,.012,Z0-.2,Z0,OAK,b=.003); still(p,'ward_step',hard=False)
# ceiling beams, painted, and a stove pipe hole nobody uses
for i,z in enumerate((103,105.2,107.4)):
    p=Part(); p.box(X0,X1,H-.13,H,z-.07,z+.07,FR,b=.008); still(p,'ward_beam%d'%i,hard=False)
def cloth(p,cx,cz,w,l,top,hw,drop,mat,n=(26,22),seed=0,puff=.012):
    """lies on a bed hw wide on each side, hangs down at its sides"""
    nx,nz=n; V=[]; UV=[]
    for j in range(nz):
        for i in range(nx):
            u=(i/(nx-1)-.5)*w; v=(j/(nz-1)-.5)*l; o=abs(u)-hw; r=.035
            if o<0: x,y=u,0
            else:
                a=min(o/r,math.pi/2); x=math.copysign(hw+r*math.sin(a),u); y=-r*(1-math.cos(a))-max(0,o-r*math.pi/2)
            e=max(0,o); x+=math.copysign(1,u)*e*.10*(.5+.5*math.sin(v*13+seed+u)); fold=puff*(math.sin(v*7+u*4+seed)+.6*math.sin(u*11-v*5+seed*2))*.5
            y+=fold if o<0 else fold*.4
            V.append((cx+x,top+y+.004,cz+v)); UV.append((u/.35,v/.35))
    F=[[j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1] for j in range(nz-1) for i in range(nx-1)]
    p.add(V,F,[[UV[k] for k in f] for f in F],mat,True)
def pillow(p,cx,y,cz,a,b,h,mat):
    n=14; V=[];F=[];U=[]
    for s in (1,-1):
        o=len(V)
        for j in range(n):
            for i in range(n):
                u,v=i/(n-1)*2-1,j/(n-1)*2-1; k=((1-abs(u)**4)*(1-abs(v)**4))**.5; V.append((cx+u*a*(1-.05*(1-abs(v))),y+s*h*k*(1+.12*math.sin(u*5+v*3)),cz+v*b*(1-.05*(1-abs(u)))))
        for j in range(n-1):
            for i in range(n-1): f=[o+j*n+i,o+(j+1)*n+i,o+(j+1)*n+i+1,o+j*n+i+1]; f=f if s>0 else f[::-1]; F.append(f); U.append([(V[q][0]/.35,V[q][2]/.35) for q in f])
    p.add(V,F,U,mat,True)
def bed(id,x,z,made=True,seed=0):
    W,L=.45,.975; p=Part(); r=.016
    for e,h in ((1,1.02),(-1,.80)):
        zz=z+e*(L-.02); p.tube([(x-W+.02,0,zz),(x-W+.02,h-.09,zz),(x-W+.045,h-.03,zz),(x-W+.10,h,zz),(x+W-.10,h,zz),(x+W-.045,h-.03,zz),(x+W-.02,h-.09,zz),(x+W-.02,0,zz)],r,ENAM,8)
        p.tube([(x-W+.02,.52,zz),(x+W-.02,.52,zz)],.011,ENAM,6)
        for k in range(1,6): q=x-W+.02+(2*W-.04)*k/6; p.tube([(q,.52,zz),(q,h,zz)],.007,ENAM,6,caps=False)
        for s in (-1,1): p.lathe([(0,0),(.024,0),(.024,.05),(0,.05)],DARK,10,at=(x+s*(W-.02),0,zz))
    for s in (-1,1): p.box(x+s*(W-.02)-.012,x+s*(W-.02)+.012,.36,.41,z-L+.03,z+L-.03,ENAM,b=.003)
    p.box(x-W+.03,x+W-.03,.40,.43,z-L+.05,z+L-.05,STEEL,b=.002)
    p.box(x-W+.03,x+W-.03,.43,.575,z-L+.04,z+L-.05,LINEN,b=.03)
    pillow(p,x,.645,z+L-.27,.33,.19,.065,LINEN)
    if made:
        cloth(p,x,z-.22,1.32,1.42,.585,W-.03,.2,WOOL,seed=seed); cloth(p,x,z+.40,1.30,.24,.598,W-.028,.2,LINEN,n=(26,7),seed=seed,puff=.006)
    else:   # stripped: the blanket folded at the foot
        p.box(x-.30,x+.30,.578,.66,z-L+.10,z-L+.48,WOOL,b=.03)
    still(p,id,hard=[(x-W,x+W,0,.62,z-L,z+L),(x-W,x+W,.62,1.02,z+L-.04,z+L),(x-W,x+W,.62,.80,z-L,z-L+.04),(x-.35,x+.35,.62,.73,z+L-.48,z+L-.05)])
bed('ward_bed0',-3.6,108.6,seed=1); bed('ward_bed1',3.4,108.6,False,2); bed('ward_bed2',-1.3,108.6,True,3); bed('ward_bed3',1.05,108.6,True,5)
# little lockers between the beds
def locker(id,x,z):
    p=Part(); p.box(x-.2,x+.2,.08,.70,z-.19,z+.19,WHITE,b=.006); p.box(x-.22,x+.22,.70,.73,z-.21,z+.2,WHITE,b=.008)
    for a in (-.17,.17):
        for b in (-.16,.16): p.box(x+a-.02,x+a+.02,0,.08,z+b-.02,z+b+.02,WHITE,b=.003)
    p.box(x-.17,x+.17,.52,.67,z-.2,z-.188,FR,b=.004); p.box(x-.17,x+.17,.12,.49,z-.2,z-.188,FR,b=.004)
    for y in (.595,.32): p.ball((x if y>.5 else x+.13,y,z-.212),.013,BRASS,8)
    still(p,id)
locker('ward_locker0',-2.45,109.76); locker('ward_locker1',2.22,109.76)
p=Part(); g=lambda c,r,h,m:p.lathe([(0,0),(r*.85,0),(r,h),(r*.92,h),(r*.8,.006),(0,.006)],m,16,at=c)
g((-2.52,.73,109.72),.034,.09,WHITE); p.lathe([(0,0),(.03,0),(.03,.10),(.012,.13),(.012,.16),(0,.16)],GLASSB,14,at=(-2.36,.73,109.80)); g((2.28,.73,109.70),.034,.09,WHITE); p.box(2.08,2.21,.73,.752,109.66,109.84,BLUE,b=.003); p.box(2.082,2.212,.733,.749,109.655,109.838,LEAF,b=.001); still(p,'ward_small',hard='each')
# washstand by the east wall: basin, jug, towel rail
x,z=4.70,104.6; p=Part()
for a in (-.25,.25):
    for b in (-.38,.38): p.box(x+a-.022,x+a+.022,0,.78,z+b-.022,z+b+.022,WHITE,b=.004)
p.box(x-.29,x+.29,.78,.81,z-.42,z+.42,WHITE,b=.006); p.box(x-.27,x+.27,.22,.245,z-.40,z+.40,WHITE,b=.004); p.box(x+.27,x+.29,.81,1.0,z-.42,z+.42,WHITE,b=.005)
p.lathe([(0,.0),(.10,0),(.17,.075),(.21,.125),(.222,.13),(.205,.12),(.155,.065),(.09,.015),(0,.013)],ENAM,28,at=(x-.03,.81,z+.13)); p.lathe([(0,.0),(.07,0),(.10,.07),(.10,.14),(.06,.22),(.075,.28),(.065,.28),(.05,.22),(0,.20)],ENAM,24,at=(x,.81,z-.24)); p.tube([(x-.06,1.07,z-.24),(x-.13,1.03,z-.24),(x-.14,.95,z-.24),(x-.095,.90,z-.24)],.009,ENAM,8)
p.lathe([(0,0),(.12,0),(.15,.26),(.14,.26),(.115,.012),(0,.012)],ENAM,22,at=(x,.245,z+.1)); still(p,'ward_washstand',hard=[(x-.29,x+.29,0,1.0,z-.42,z+.42),(x-.16,x+.12,1.0,1.1,z-.36,z-.13)])
p=Part(); p.tube([(4.98,1.5,105.25),(4.93,1.5,105.25),(4.93,1.5,105.75),(4.98,1.5,105.75)],.009,STEEL,8)
V=[];UV=[]
for j in range(12):
    for i in range(10): V.append((4.918-.01*math.sin(i*1.7)*j/11,1.512-.62*j/11,105.32+.36*i/9)); UV.append((i*.1,j*.16))
p.add(V,[[j*10+i,j*10+i+1,(j+1)*10+i+1,(j+1)*10+i] for j in range(11) for i in range(9)],[[UV[k] for k in (j*10+i,j*10+i+1,(j+1)*10+i+1,(j+1)*10+i)] for j in range(11) for i in range(9)],LINEN,True); both(p,99); still(p,'ward_towelrail',hard='each')
# medicine cupboard, west wall, glass doors above; bottles stand inside
p=Part(); cx,z,w,d,h=-4.78,103.9,1.10,.44,1.95; a,b=cx-d/2,cx+d/2
p.box(a,b,0,.10,z-w/2+.02,z+w/2-.02,GREEN,b=.003); p.box(a,b,.10,.86,z-w/2,z+w/2,WHITE,b=.006); p.box(a,b+.02,.86,.89,z-w/2-.015,z+w/2+.015,WHITE,b=.006)
p.box(a,a+.02,.89,h-.05,z-w/2,z+w/2,WHITE,b=0)
for s in (-1,1): p.box(a,b-.02,.89,h-.05,z+s*(w/2-.012)-.012,z+s*(w/2-.012)+.012,WHITE,b=.003)
p.box(a,b+.02,h-.05,h,z-w/2-.02,z+w/2+.02,WHITE,b=.008)
for y in (1.22,1.56): p.box(a+.02,b-.05,y,y+.018,z-w/2+.02,z+w/2-.02,WHITE,b=.002)
for s in (-1,1):
    zc=z+s*w/4; p.box(b,b+.018,.14,.83,zc-w/4+.02,zc+w/4-.02,FR,b=.005); p.ball((b+.03,.5,zc-s*.2),.014,BRASS,8)
    for (y0,y1,z0,z1) in ((.90,.95,-.27,.27),(h-.11,h-.06,-.27,.27),(.90,h-.06,-.27,-.225),(.90,h-.06,.225,.27)): p.box(b-.02,b,y0,y1,zc+z0,zc+z1,WHITE,b=.003)
for y in (.89,1.238,1.578):
    q=z-w/2+.09
    while q<z+w/2-.08:
        r=R.uniform(.022,.04); hh=R.uniform(.08,.2); m=R.choice((GLASSB,BLUE,ENAM,GLASSB,LEAF)); p.lathe([(0,0),(r,0),(r,hh*.7),(r*.4,hh*.82),(r*.4,hh),(0,hh)],m,10,at=(cx+R.uniform(-.06,.05),y,q)); q+=r*2+R.uniform(.012,.05)
still(p,'ward_cupboard',hard=[(a,b+.02,0,h,z-w/2-.02,z+w/2+.02)])
# folding screen, standing along the west wall
p=Part(); pts=[(-4.86,105.35),(-4.42,105.75),(-4.86,106.15),(-4.42,106.55)]; HS=[]
for (xa,za),(xb,zb) in zip(pts,pts[1:]):
    L=math.hypot(xb-xa,zb-za); an=math.atan2(-(zb-za),xb-xa); c,s=math.cos(an),math.sin(an); rot=[[c,0,s],[0,1,0],[-s,0,c]]; at=(xa,0,za); f=lambda *q,**k:p.box(*q,at=at,rot=rot,**k)
    for u in (.018,L-.018): f(u-.014,u+.014,.0,1.70,-.012,.012,WHITE,b=.004)
    for y in (.14,.9,1.68): f(.03,L-.03,y-.012,y+.012,-.01,.01,WHITE,b=.003)
    n=16; V=[(.03+(L-.06)*i/n,y,.012*math.sin(i*2.1)) for y in (.15,1.67) for i in range(n+1)]; F=[[i,i+1,n+2+i,n+1+i] for i in range(n)]; V=np.array(V)@np.array(rot).T+np.array(at); p.add(V.tolist(),F,[[(i/n*1.2,0),((i+1)/n*1.2,0),((i+1)/n*1.2,3),(i/n*1.2,3)] for i in range(n)],SCREEN,True); both(p,n)
still(p,'ward_screen')
# a chair, and the hanging lamp over the little bed
def chair(id,x,z,yaw):
    p=Part(); c,s=math.cos(yaw),math.sin(yaw); rot=[[c,0,s],[0,1,0],[-s,0,c]]; f=lambda *q,**k:p.box(*q,at=(x,0,z),rot=rot,**k)
    f(-.2,.2,.42,.45,-.19,.2,OAK,b=.008)
    for a in (-.175,.175): f(a-.017,a+.017,0,.42,.15,.184,OAK,b=.004); f(a-.017,a+.017,0,.88,-.195,-.161,OAK,b=.004); f(a-.01,a+.01,.2,.225,-.17,.16,OAK,b=.002)
    for y in (.56,.68,.80): f(-.16,.16,y,y+.05,-.188,-.17,OAK,b=.004)
    f(-.16,.16,.25,.275,.158,.175,OAK,b=.003); still(p,id)
chair('ward_chair0',-4.62,107.5,math.pi/2); chair('ward_chair1',4.62,107.2,-math.pi/2)
lx,ly,lz=.6,2.42,105.2; p=Part(); p.tube([(lx,H,lz),(lx,ly+.17,lz)],.006,DARK,6); p.lathe([(0,.0),(.05,0),(.05,.02),(0,.03)],BRASS,16,at=(lx,H-.03,lz)); p.lathe([(.024,.20),(.03,.12),(.09,.10),(.21,0),(.205,-.004),(.085,.088),(.026,.108)],ENAM,30,at=(lx,ly,lz)); still(p,'ward_lamp',hard=[(lx-.21,lx+.21,ly,ly+.2,lz-.21,lz+.21)])
p=Part(); p.ball((lx,ly+.035,lz),.036,M('flat',(1,.9,.7)),14); glow(p,'ward_bulb',(1,.80,.52),9)
# notes over the beds, coat hooks by the door
p=Part()
for x in (-3.6,-1.3,1.05,3.4): p.box(x-.11,x+.11,1.50,1.80,Z1-.012,Z1,OAK,b=.002); p.box(x-.095,x+.095,1.515,1.775,Z1-.015,Z1-.011,LEAF,b=0)
p.box(4.975,5,1.62,1.70,102.0,103.2,GREEN,b=.004); [p.tube([(4.976,1.66,q),(4.93,1.645,q),(4.915,1.67,q)],.006,BRASS,7) for q in (102.15,102.45,102.75,103.05)]
still(p,'ward_notes',hard='each')
lamp(lx,ly-.012,lz,95,(1,.76,.48)); sky(.10,(.45,.6,1))
finish()
