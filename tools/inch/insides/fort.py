# The inside of the iron fort (S11), fort metres: x -3.3..3.3, z -5.8..7, floor 1.2, ceiling 4.8. Lever stays the scene's own. Linings lie 4 mm before the scene's own walls
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
begin('fort',px=1024)
plate=M('rivet',(.115,.12,.118),size=1.2); rib=M('iron',(.07,.072,.072)); floor=M('iron',(.10,.095,.088)); pale=M('paint',(.30,.31,.27)); rust=M('rust',(.105,.075,.055)); boil=M('iron',(.075,.062,.052)); brass=M('brass',(.48,.33,.12)); steel=M('steel',(.33,.33,.33)); coal=M('coal',(.022,.022,.024)); wood=M('planks',(.16,.11,.07)); belt=M('leather',(.075,.048,.03)); dial=M('flat',(.62,.60,.52)); black=M('flat',(.015,.014,.013)); red=M('paint',(.30,.24,.10)); shell=M('brass',(.40,.29,.12)); canvas=M('linen',(.24,.22,.16))
F0,C=1.2,4.8; X0,X1,Z0,Z1=-3.3,3.3,-5.8,7.; e=.004
def rivets(p,pts,n,m=rib,r=.013):
    """small flat domes; n = the way they look"""
    n=np.array(n,float); u=np.cross(n,(0,1,0) if abs(n[1])<.9 else (1,0,0)); w=np.cross(n,u)
    for c in pts:
        c=np.array(c,float); V=[c+r*(math.cos(a)*u+math.sin(a)*w) for a in np.arange(5)*2*math.pi/5]+[c+n*r*.6]; Fs=[[i,(i+1)%5,5] for i in range(5)]; q=np.cross(V[1]-V[0],V[5]-V[0]); Fs=Fs if q@n>0 else [f[::-1] for f in Fs]; p.add(V,Fs,[[(0,0),(.02,0),(.01,.02)]]*5,m,True)
import numpy as np
def sheet(p,a,e1,e2,n1,n2,m,sz=1.2):
    """riveted plates, each its own piece, with a fine dark joint"""
    a,e1,e2=[np.array(v,float) for v in(a,e1,e2)]; L1,L2=np.linalg.norm(e1),np.linalg.norm(e2); g=.0025; nn=np.cross(e1,e2); nn=nn/np.linalg.norm(nn); p.add([a+e1*s+e2*t-nn*.002 for s,t in((0,0),(1,0),(1,1),(0,1))],[[0,1,2,3]],[[(0,0),(1,0),(1,1),(0,1)]],black)
    for i in range(n1):
        for j in range(n2):
            s0,s1,t0,t1=i/n1+g/L1,(i+1)/n1-g/L1,j/n2+g/L2,(j+1)/n2-g/L2; o=(R.random(),R.random()); q=[(s0,t0),(s1,t0),(s1,t1),(s0,t1)]
            p.add([a+e1*s+e2*t for s,t in q],[[0,1,2,3]],[[(s*L1/sz+o[0],t*L2/sz+o[1]) for s,t in q]],m)
H=C-F0; L=Z1-Z0; W=X1-X0
# linings, all looking inward
p=Part(); sheet(p,(X0+e,F0,Z1),(0,0,-L),(0,H,0),8,2,plate); still(p,'fort_in_right',hard=False)
p=Part(); sheet(p,(X1-e,F0,Z0),(0,0,L),(0,H,0),8,2,plate); still(p,'fort_in_left',hard=False)
p=Part(); sheet(p,(X0,F0,Z0+e),(W,0,0),(0,H,0),4,2,plate); still(p,'fort_in_back',hard=False)
p=Part(); sheet(p,(X1,F0,Z1-e),(-W,0,0),(0,H,0),4,2,plate); still(p,'fort_in_front',hard=False)
p=Part(); sheet(p,(X0,C-e,Z0),(W,0,0),(0,0,L),4,8,plate); still(p,'fort_in_top',hard=False)
p=Part(); sheet(p,(X0,F0+e,Z1),(W,0,0),(0,0,-L),4,9,floor)
for i in range(1,4): p.box(X0+W*i/4-.03,X0+W*i/4+.03,F0+e,F0+e+.006,Z0,Z1,rib,b=0)
still(p,'fort_in_floor',hard=False)
# ribs that carry the roof: flat iron 8 cm deep up both sides and across
for i,z in enumerate((-4.2,-1.4,1.3,3.75,6.3)):
    p=Part(); d=.09
    for s in(-1,1):
        a,b=sorted((s*X1,s*(X1-d))); p.box(a,b,F0,C,z-.012,z+.012,rib,b=0); a,b=sorted((s*(X1-d),s*(X1-d-.014))); p.box(a,b,F0,C-d,z-.055,z+.055,rib,b=.002)
        rivets(p,[(s*(X1-d-.014),y,z+q*.036) for y in np.arange(F0+.1,C-.2,.22) for q in(-1,1)],(-s,0,0))
    p.box(X0+d,X1-d,C-d-.06,C,z-.012,z+.012,rib,b=0); p.box(X0+d,X1-d,C-d-.074,C-d-.06,z-.055,z+.055,rib,b=.002); rivets(p,[(x,C-d-.074,z+q*.036) for x in np.arange(-3,3.1,.3) for q in(-1,1)],(0,-1,0))
    still(p,f'fort_rib{i}',hard=[(X0,X0+d+.016,F0,C,z-.056,z+.056),(X1-d-.016,X1,F0,C,z-.056,z+.056),(X0,X1,C-d-.075,C,z-.056,z+.056)])
# the boiler: standing drum with hoops, a dome, its chimney, the fire door towards you
bx,bz=.4,5.4; p=Part(); r=1.19
p.lathe([(0,0),(r+.0,0),(r,.12),(r-.03,.13),(r-.03,.62),(r,.63),(r,.70),(r-.03,.71),(r-.03,1.28),(r,1.29),(r,1.36),(r-.03,1.37),(r-.03,1.86),(r-.02,1.87),(r-.02,1.94),(r-.10,2.02),(r-.42,2.18),(r-.80,2.27),(0,2.3)],boil,44,at=(bx,F0,bz))
for y in(.665,1.325): rivets(p,[(bx+r*math.sin(a),F0+y,bz-r*math.cos(a)) for a in np.arange(-1.9,1.95,.105) if y>1 or abs(a)>.4],(0,0,-1),boil,.016)
p.lathe([(.34,2.2),(.30,2.32),(.27,2.4),(.27,3.6)],boil,24,at=(bx,F0,bz+.2)); p.lathe([(.27,3.0),(.30,3.0),(.30,3.06),(.27,3.06)],boil,24,at=(bx,F0,bz+.2))
# mouth of the fire, reaching out to z 4.2
z0=4.2
for a,b,c,d in((bx-.47,bx+.47,1.02,1.12),(bx-.47,bx+.47,.38,.48),(bx-.47,bx-.36,.48,1.02),(bx+.36,bx+.47,.48,1.02)): p.box(a,b,F0+c,F0+d,z0,z0+.5,rib,b=.006)
p.box(bx-.36,bx+.36,F0+.48,F0+.5,z0+.05,z0+.6,black,b=0)
for i in range(6): x=bx-.3+i*.12; p.box(x-.012,x+.012,F0+.5,F0+.53,z0+.04,z0+.5,rib,b=.002)
rivets(p,[(bx+x,F0+y,z0) for x in(-.42,-.21,0,.21,.42) for y in(.43,1.07)],(0,0,-1),rib,.014)
# its door, swung open flat to the side of the mouth
p.box(bx-.98,bx-.50,F0+.42,F0+1.08,z0+.02,z0+.05,rib,b=.006); p.tube([(bx-.9,F0+.68,z0+.02),(bx-.9,F0+.68,z0+.005),(bx-.9,F0+.84,z0+.005),(bx-.9,F0+.84,z0+.02)],.01,steel,7)
# gauges, water glass, pipes on it
for x,y,q in((bx-.22,1.55,.10),(bx+.12,1.62,.13),(bx+.42,1.5,.085)):
    zz=bz-math.sqrt(max(0,(r-.03)**2-(x-bx)**2)); p.lathe([(0,0),(q,0),(q,.045),(q*.88,.05),(q*.86,.04)],brass,24,at=(x,F0+y,zz+.012),rot=((1,0,0),(0,0,1),(0,-1,0))); p.lathe([(q*.87,.041),(0,.041)][::-1],dial,20,at=(x,F0+y,zz+.012),rot=((1,0,0),(0,0,1),(0,-1,0)))
    a=R.uniform(-1.2,1.2); p.box(-.0025,.0025,0,q*.7,0,.002,black,b=0,at=(x,F0+y,zz-.032),rot=((math.cos(a),-math.sin(a),0),(math.sin(a),math.cos(a),0),(0,0,1)))
still(p,'fort_boiler',hard=[(bx-1.2,bx+1.2,F0,F0+2.3,bz-1.2,bz+1.2),(bx-.31,bx+.31,F0+2.3,C,bz-.11,bz+.51)])
q=Part(); n=9
V=[(bx-.36+.72*i/n,F0+.53+.10*math.sin(i*1.9+j*2.3)*.5+.05*j/3+.05,z0+.06+.42*j/4) for j in range(5) for i in range(n+1)]; Fc=[[j*(n+1)+i,(j+1)*(n+1)+i,(j+1)*(n+1)+i+1,j*(n+1)+i+1] for j in range(4) for i in range(n)]; q.add(V,Fc,[[(V[k][0],V[k][2]) for k in f] for f in Fc],M('flat',(1,.5,.15)),True)
q.add([(bx-.36,F0+.5,z0+.48),(bx+.36,F0+.5,z0+.48),(bx+.36,F0+1.02,z0+.48),(bx-.36,F0+1.02,z0+.48)],[[0,3,2,1]],[[(0,0),(0,.5),(.7,.5),(.7,0)]],M('flat',(1,.4,.1))); glow(q,'fort_fire',(1,.40,.09),9)
# pipes along the roof and down the left wall
p=Part()
for x,q,m in((1.55,.07,rust),(1.78,.045,pale),(1.92,.03,brass)):
    p.tube([(x,C-.30,Z0+.1),(x,C-.30,4.3),(x-.12*(x>1.6),C-.36,4.6),(bx+.62*(x-1.0),F0+2.05,5.1)],q,m,12)
    for z in(-4.6,-2.6,-.3,2.3): p.lathe([(q,0),(q+.022,0),(q+.022,.03),(q,.03)],m,12,at=(x,C-.30,z),rot=((1,0,0),(0,0,1),(0,-1,0)))
still(p,'fort_pipes',hard=[(1.45,1.98,C-.40,C,Z0,4.5)])
p=Part(); x=X1-.13
p.tube([(x,F0+.02,.1),(x,F0+3.2,.1),(1.8,C-.29,.1)],.04,pale,12); p.tube([(x,F0+.02,.28),(x,F0+3.05,.28),(x,F0+3.05,1.0)],.028,brass,10)
for y in(.7,1.9): p.box(x-.05,X1,F0+y,F0+y+.03,.04,.34,rib,b=.002)
w=[(x-.06+0*k,F0+1.32+.12*math.sin(k*math.pi/8),.1+.12*math.cos(k*math.pi/8)) for k in range(17)]; p.tube(w,.011,red,7,caps=False); p.tube([(x,F0+1.32,.1),(x-.07,F0+1.32,.1)],.012,steel,8)
for k in range(4): a=k*math.pi/2; p.tube([(x-.06,F0+1.32,.1),(x-.06,F0+1.32+.12*math.sin(a),.1+.12*math.cos(a))],.007,red,6)
still(p,'fort_valve',hard=[(X1-.22,X1,F0,C-.3,-.03,.33)])
# drums and belts on the west wall. The drums turn: each its own
for z in(0.,4.4):
    p=Part(); y=F0+2.5; rot=((0,1,0),(1,0,0),(0,0,-1)); p.lathe([(.46,-.075),(.545,-.08),(.55,0),(.545,.08),(.46,.075),(.46,-.075)],rib,32,at=(-3.05,y,z),rot=rot); p.lathe([(0,-.09),(.08,-.09),(.08,.09),(0,.09)],steel,16,at=(-3.05,y,z),rot=rot)
    for k in range(5): a=k*2*math.pi/5; p.tube([(-3.05,y+.07*math.sin(a),z+.07*math.cos(a)),(-3.05,y+.47*math.sin(a),z+.47*math.cos(a))],[.03,.022],rib,8)
    own(p,f'fort_drum{z:g}',pivot=(-3.05,y,z))
p=Part()
for y,s in((1.95,-1),(3.05,1)): p.box(-3.11,-2.99,F0+y-(.004 if s<0 else 0),F0+y+(0 if s<0 else .004),0,4.4,belt,b=0,grain='z')
for k in range(6): z=.4+k*.72; p.box(-3.112,-2.988,F0+3.054,F0+3.058,z,z+.03,rib,b=0)
still(p,'fort_belt',hard=[(-3.12,-2.98,F0+1.93,F0+3.07,0,4.4)])
p=Part()
for z in(0.,4.4): p.box(X0,-3.16,F0+2.42,F0+2.58,z-.11,z+.11,rib,b=.005); p.tube([(X0,F0+2.5,z),(-3.14,F0+2.5,z)],.035,steel,12)
still(p,'fort_bearing',hard=[(X0,-3.14,F0+2.42,F0+2.58,z-.11,z+.11) for z in(0.,4.4)])
# foot of the big lever, with a toothed arc
p=Part(); lx,lz=-2.2,2.6; p.box(lx-.15,lx+.15,F0,F0+.03,lz-.3,lz+.3,rib,b=.004)
for s in(-1,1): p.box(lx+s*.10-.012,lx+s*.10+.012,F0+.03,F0+.16,lz-.24,lz+.24,rib,b=.003)
rivets(p,[(lx+a*.12,F0+.03,lz+b*.26) for a in(-1,1) for b in(-1,1)],(0,1,0),steel,.016); still(p,'fort_lever_foot')
# ladder up to the roof, and the hatches from below
p=Part(); x=3.02; z=2.6
for s in(-1,1): p.box(x-.025,x+.025,F0,C,z+s*.24-.008,z+s*.24+.008,steel,b=.002)
for i in range(11): p.tube([(x,F0+.28+i*.3,z-.24),(x,F0+.28+i*.3,z+.24)],.013,steel,8)
for y in(.6,2.9): [p.box(x+.02,X1,F0+y,F0+y+.03,z+s*.24-.006,z+s*.24+.006,rib,b=0) for s in(-1,1)]
still(p,'fort_ladder3',hard=[(x-.03,X1,F0,C,z-.25,z+.25)])
p=Part()
for x,z in((0,-3),(2.55,2.6)):
    for a in(-1,1): p.box(x+a*.47-.03,x+a*.47+.03,C-.05,C-e,z-.5,z+.5,rib,b=.004); p.box(x-.5,x+.5,C-.05,C-e,z+a*.47-.03,z+a*.47+.03,rib,b=.004)
    p.box(x-.44,x+.44,C-.012,C-e,z-.44,z+.44,rust,b=0); p.box(x-.4,x+.4,C-.03,C-.012,z-.03,z+.03,rib,b=.003)
still(p,'fort_hatch_under',hard=False)
# coal: an iron bin, heaped, and the shovel
p=Part(); x0,x1,z0,z1=1.65,2.75,4.9,6.3
for a in((x0,x0+.02,z0,z1),(x1-.02,x1,z0,z1),(x0,x1,z0,z0+.02),(x0,x1,z1-.02,z1)): p.box(a[0],a[1],F0,F0+.5,a[2],a[3],rust,b=.002)
n=10; V=[(x0+.02+(x1-x0-.04)*i/n,F0+.44+.2*math.sin(math.pi*i/n)*math.sin(math.pi*j/n)+R.uniform(-.02,.02)*(0<i<n and 0<j<n),z0+.02+(z1-z0-.04)*j/n) for j in range(n+1) for i in range(n+1)]; Fc=[[j*(n+1)+i,(j+1)*(n+1)+i,(j+1)*(n+1)+i+1,j*(n+1)+i+1] for j in range(n) for i in range(n)]; p.add(V,Fc,[[(V[k][0]/.7,V[k][2]/.7) for k in f] for f in Fc],coal)
def lump(c,s):
    g=(1+5**.5)/2; A=np.array([(-1,g,0),(1,g,0),(-1,-g,0),(1,-g,0),(0,-1,g),(0,1,g),(0,-1,-g),(0,1,-g),(g,0,-1),(g,0,1),(-g,0,-1),(-g,0,1)])/1.9; A=A*[[R.uniform(.7,1.2)] for _ in A]*[1,.75,1]*s; f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]; p.add(A,[list(t) for t in f],[[(A[k][0]/.4,(A[k][1]+A[k][2])/.4) for k in t] for t in f],coal,False,at=c)
for i in range(70):
    x,z=R.uniform(x0+.1,x1-.1),R.uniform(z0+.1,z1-.1); h=F0+.44+.2*math.sin(math.pi*(x-x0)/(x1-x0))*math.sin(math.pi*(z-z0)/(z1-z0)); lump((x,h,z),R.uniform(.03,.06))
still(p,'fort_coal',hard=[(x0,x1,F0,F0+.7,z0,z1)])
p=Part()
for i in range(16): lump((R.uniform(1.0,1.6),F0+e+.012,R.uniform(3.7,4.15)),R.uniform(.012,.026))
still(p,'fort_coal_bits',hard=False)
# racks with shells along the left wall behind, straps over them
p=Part(); x0,x1,z0,z1=2.78,X1-.02,-5.3,-1.7
for y in(.1,.75,1.4): p.box(x0,x1,F0+y,F0+y+.05,z0,z1,wood,b=.004,grain='z'); p.box(x0,x0+.02,F0+y+.05,F0+y+.13,z0,z1,rib,b=.002)
for z in(z0,-3.52,z1-.06): p.box(x0,x0+.06,F0,F0+2.0,z,z+.06,rib,b=.003); p.box(x1-.06,x1,F0,F0+2.0,z,z+.06,rib,b=.003)
for y in(.15,.8,1.45):
    for z in np.arange(z0+.2,z1-.1,.21):
        if abs(z+3.49)<.1 or R.random()<.1: continue
        p.lathe([(0,0),(.078,0),(.078,.02),(.072,.03),(.072,.27),(.066,.30),(.05,.30)],shell,14,at=(x0+.24,F0+y,z)); p.lathe([(.062,.30),(.064,.33),(.05,.42),(.028,.485),(0,.50)],steel,14,at=(x0+.24,F0+y,z))
still(p,'fort_shells')
# where the crew rests: a bench of planks, a rolled blanket, a bucket, oil cans, a table of plates on the wall
p=Part(); p.box(-3.2,-2.78,F0+.42,F0+.46,-5.0,-3.1,wood,b=.004,grain='z')
for z in(-4.9,-3.25): p.box(-3.18,-2.82,F0,F0+.42,z,z+.05,rib,b=.003)
p.tube([(-3.0,F0+.56,-4.92),(-3.0,F0+.56,-4.40)],.10,canvas,18); [p.tube([(-3.0+.103*math.cos(a),F0+.56+.103*math.sin(a),z) for a in np.arange(0,6.4,.4)],.007,belt,5,caps=False) for z in(-4.8,-4.52)]
still(p,'fort_bench',hard=[(-3.2,-2.78,F0,F0+.46,-5.0,-3.1),(-3.12,-2.88,F0+.46,F0+.67,-4.93,-4.39)])
model('small_oil_can_01','fort_oil',(-3.0,F0+.46,-3.45),size=(.2,.26,.2),turn=.6,tris=700,hard='each')
model('wooden_bucket_01','fort_bucket',(-2.95,F0+e,-2.6),size=(.34,.5,.34),turn=.4,tris=1000)
model('wooden_crate_02','fort_crate',(-2.3,F0+e,-5.35),size=(.8,.5,.6),turn=0,tris=900)
p=Part(); p.box(X0,X0+.03,F0+1.2,F0+1.85,-2.0,-.9,pale,b=.004)
for i in range(4): zz=-1.85+i*.27; p.lathe([(0,0),(.095,0),(.095,.03),(.085,.032)],brass,20,at=(X0+.03,F0+1.62,zz),rot=((0,1,0),(1,0,0),(0,0,-1))); p.lathe([(0,.027),(.086,.027)],dial,18,at=(X0+.03,F0+1.62,zz),rot=((0,1,0),(-1,0,0),(0,0,1))) if False else p.box(X0+.03,X0+.058,F0+1.56,F0+1.68,zz-.06,zz+.06,dial,b=.02); p.tube([(X0+.03,F0+1.34,zz),(X0+.10,F0+1.30,zz)],.009,red,7)
still(p,'fort_board',hard=[(X0,X0+.10,F0+1.2,F0+1.85,-2.0,-.9)])
# a lamp in a cage at the back
p=Part(); x,y,z=-1.,F0+2.8,-3.; p.tube([(x,C,z),(x,y+.14,z)],.01,rib,7); p.lathe([(.02,.16),(.07,.13),(.075,.09),(.06,.09)],rib,18,at=(x,y,z))
for k in range(6): a=k*math.pi/3; p.tube([(x+.07*math.cos(a),y+.09,z+.07*math.sin(a)),(x+.072*math.cos(a),y-.03,z+.072*math.sin(a)),(x+.02*math.cos(a),y-.10,z+.02*math.sin(a))],.004,rib,5)
still(p,'fort_lamp'); q=Part(); q.ball((x,y+.01,z),.045,M('flat',(1,.8,.5)),14); glow(q,'fort_lamp_bulb',(1,.74,.42),20)
lamp(x,y,z,170,(1,.74,.46)); lamp(bx,F0+.85,4.05,70,(1,.45,.17)); lamp(-1.2,F0+3.0,4.4,45,(1,.74,.46)); sky(.0,(1,1,1))
finish()
