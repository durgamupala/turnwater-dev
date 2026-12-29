# Adam's workshop in the evening (S9): x -3..3, z -3..3.4, 3 m high, one lamp. The north wall over the bench stays free for the drawing and its three papers
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from kit import *
begin('workshop9',px=1024)
wall=M('whitebrick',(.36,.33,.28)); low=M('plaster',(.27,.235,.18)); fl=M('floor',(.17,.125,.082)); beam=M('darkwood',(.085,.056,.036)); ceil=M('planks',(.145,.105,.07)); pine=M('pine',(.31,.215,.125)); old=M('pine',(.19,.125,.075)); dark=M('darkwood',(.07,.045,.03)); door=M('paint',(.10,.135,.115)); iron=M('iron',(.045,.045,.048)); steel=M('steel',(.32,.32,.32)); brass=M('brass',(.45,.31,.11)); shav=M('pine',(.56,.39,.20)); tin=M('paint',(.12,.17,.20)); linen=M('linen',(.33,.28,.19)); coat=M('wool',(.07,.085,.11)); paper=M('paper',(.55,.49,.37)); glue=M('flat',(.10,.05,.02)); night=M('flat',(.012,.017,.03))
X0,X1,Z0,Z1,H=-3,3,-3,3.4,3
# floor: boards along z, broken at different places
p=Part(); x=X0
while x<X1-.01:
    w=min(R.uniform(.17,.21),X1-x); w=X1-x if X1-x-w<.09 else w; z=Z0
    while z<Z1-.01:
        z2=z+R.uniform(1.7,3.1); z2=Z1 if Z1-z2<.6 else z2; p.box(x+.0015,x+w-.0015,-.03,R.uniform(-.0015,0),z+.001,z2-.001,fl,b=.002,grain='z'); z=z2
    x+=w
p.box(X0-.2,X1+.2,-.08,-.031,Z0-.2,Z1+.2,dark,b=0); still(p,'ws_floor')
# walls: old whitewashed brick, a plank dado stained by hands on three sides
def w_(id,a,ax):
    q=Part(); [q.box(*b,wall,b=0,grain='x' if ax=='z' else 'z') for b in a]; return q
still(w_('ws_n',[(X0-.2,X1+.2,0,H,Z1,Z1+.2)],'z'),'ws_n')
still(w_('ws_w',[(X0-.2,X0,0,H,Z0,Z1)],'x'),'ws_w')
# east wall with a window in it (night outside)
wy0,wy1,wz0,wz1=1.0,2.15,-.75,.65
q=w_('ws_e',[(X1,X1+.2,0,wy0,Z0,Z1),(X1,X1+.2,wy1,H,Z0,Z1),(X1,X1+.2,wy0,wy1,Z0,wz0),(X1,X1+.2,wy0,wy1,wz1,Z1)],'x')
q.box(X1+.13,X1+.14,wy0,wy1,wz0,wz1,night,b=0)
for a,b in((wz0,wz0+.06),(wz1-.06,wz1),((wz0+wz1)/2-.025,(wz0+wz1)/2+.025)): q.box(X1+.07,X1+.13,wy0,wy1,a,b,door,b=.004)
for a,b in((wy0,wy0+.06),(wy1-.06,wy1),((wy0+wy1)/2+.12,(wy0+wy1)/2+.155)): q.box(X1+.075,X1+.128,a,b,wz0,wz1,door,b=.004)
still(q,'ws_e',hard=[(X1,X1+.2,0,H,Z0,Z1)])
p=Part(); p.box(X1-.10,X1+.07,wy0-.035,wy0,wz0-.08,wz1+.08,old,b=.005,grain='z'); still(p,'ws_sill')
# south wall and its door, shut
still(w_('ws_s',[(X0-.2,X1+.2,0,H,Z0-.2,Z0)],'z'),'ws_s')
p=Part(); dx=-1.55
for i in range(6): p.box(dx-.48+i*.16+.0015,dx-.48+(i+1)*.16-.0015,.012,2.06,Z0,Z0+.028,door,b=.004,grain='y')
for y in(.28,1.02,1.76): p.box(dx-.46,dx+.46,y,y+.11,Z0+.028,Z0+.05,door,b=.004)
for y in(.31,1.79): p.box(dx-.47,dx-.02,y+.01,y+.05,Z0+.05,Z0+.056,iron,b=.002); p.tube([(dx-.475,y,Z0+.055),(dx-.475,y+.06,Z0+.055)],.011,iron,8)
for a,b in((dx-.58,dx-.485),(dx+.485,dx+.58)): p.box(a,b,0,2.16,Z0,Z0+.045,old,b=.004,grain='y')
p.box(dx-.58,dx+.58,2.065,2.16,Z0,Z0+.047,old,b=.004)
p.box(dx+.33,dx+.40,.98,1.14,Z0+.05,Z0+.055,iron,b=.001); p.tube([(dx+.365,1.08,Z0+.05),(dx+.365,1.08,Z0+.085),(dx+.27,1.075,Z0+.09)],.008,iron,8); still(p,'ws_door')
# dado round the south, west and east sides
p=Part()
def dado(a,b,at,ax,sg):
    n=round((b-a)/.14); s=(b-a)/n
    for i in range(n):
        u0,u1=a+i*s+.001,a+(i+1)*s-.001; h=.98
        if ax=='x': p.box(min(at,at+sg*.016),max(at,at+sg*.016),0,h,u0,u1,low_w,b=.003,grain='y')
        else: p.box(u0,u1,0,h,min(at,at+sg*.016),max(at,at+sg*.016),low_w,b=.003,grain='y')
    if ax=='x': p.box(min(at,at+sg*.03),max(at,at+sg*.03),h,h+.04,a,b,low_w,b=.004)
    else: p.box(a,b,h,h+.04,min(at,at+sg*.03),max(at,at+sg*.03),low_w,b=.004)
low_w=M('paint',(.155,.175,.14)); dado(Z0,Z1,X0,'x',1); dado(Z0,wz0-.1,X1,'x',-1); dado(wz1+.1,Z1,X1,'x',-1); dado(X0+.016,dx-.59,Z0,'z',1); dado(dx+.59,X1-.016,Z0,'z',1); still(p,'ws_dado',hard=False)
# ceiling: boards on beams
p=Part(); n=30
for i in range(n): a=Z0+(Z1-Z0)*i/n; p.box(X0,X1,H,H+.03,a+.0015,a+(Z1-Z0)/n-.0015,ceil,b=0,grain='x')
p.box(X0-.2,X1+.2,H+.03,H+.1,Z0-.2,Z1+.2,dark,b=0); still(p,'ws_top')
for i,z in enumerate((-2.2,-.75,.72,2.2)): p=Part(); p.box(X0,X1,H-.19,H,z-.075,z+.075,beam,b=.012,grain='x'); still(p,f'ws_beam{i}')
# the bench: thick top, legs, a shelf below with boards and boxes, the front vice
p=Part(); zf,zb=2.65,3.35
for i in range(3): a=zf+(zb-zf)*i/3; p.box(-1.8,1.8,.785,.86,a+.001,a+(zb-zf)/3-.001,pine,b=.005,grain='x')
for x in(-1.72,-.03,1.62):
    for z in(zf+.04,zb-.14): p.box(x,x+.1,0,.785,z,z+.1,old,b=.005,grain='y')
    p.box(x+.01,x+.09,.68,.785,zf+.14,zb-.14,old,b=.003)
p.box(-1.68,1.68,.655,.77,zf+.055,zf+.08,old,b=.003); p.box(-1.7,1.7,.17,.2,zf+.07,zb-.07,old,b=.004,grain='x')
for i in range(6): L=R.uniform(1.1,1.55); p.box(-1.55,-1.55+L,.2+i*.027,.2+i*.027+.024,zf+.12+R.uniform(0,.05),zf+.12+R.uniform(.25,.38),pine if i%2 else old,b=.002,grain='x')
p.box(.25,.75,.2,.5,zf+.13,zb-.12,old,b=.004); p.box(.23,.77,.5,.525,zf+.12,zb-.1,old,b=.004); p.box(.95,1.45,.2,.42,zf+.13,zb-.12,tin,b=.004)
still(p,'ws_bench')
# on it, flat and small: what he had in his hands last
p=Part(); T=.86
p.box(-1.62,-1.02,T,T+.032,2.8,2.92,pine,b=.002,grain='x'); p.box(-1.55,-.85,T,T+.022,2.98,3.08,pine,b=.002,grain='x',rot=None)
p.lathe([(0,0),(.05,0),(.052,.1),(.047,.1),(.045,.02),(0,.02)],tin,20,at=(1.45,T,3.2)); p.lathe([(0,.085),(.044,.085)],glue,16,at=(1.45,T,3.2)); p.tube([(1.44,T+.03,3.2),(1.40,T+.21,3.23)],.006,old,8)
for i in range(5): x=.98+i*.055; p.tube([(x,T+.013,2.93),(x+.004,T+.013,3.04)],[.012,.010],old,8); p.box(x-.007,x+.012,T+.009,T+.014,2.80,2.93,steel,b=.001)
p.box(-.35,.05,T,T+.001,2.74,3.02,paper,b=0); p.box(-.28,.10,T+.001,T+.0022,2.78,3.05,paper,b=0); p.tube([(-.16,T+.007,2.84),(.0,T+.007,2.90)],.004,brass,6)
p.box(.2,.21,T,T+.03,2.78,3.0,old,b=.001); p.box(.06,.2,T+.012,T+.016,2.78,2.80,steel,b=.0005) # square
still(p,'ws_bench_things',hard='each')
model('hand_plane_no4','ws_plane',(.62,T,2.95),size=(.3,.2,.12),turn=.25,tris=1400,hard='each')
model('bench_vice_01','ws_vice',(-1.55,T,2.86),size=(.24,.26,.3),turn=math.pi,tris=1600)
model('wooden_hammer_01','ws_mallet',(-.62,T,2.95),size=(.3,.12,.16),turn=.5,tris=700,hard='each')
# the tub of shavings
p=Part(); cx,cz=-2.3,1.2
p.lathe([(0,.012),(.24,.012),(.24,0),(.262,0),(.285,.34),(.27,.34),(.25,.06),(0,.06)],old,22,at=(cx,0,cz))
for y in(.07,.27): r=.2645+.023*y/.34; p.lathe([(r,y),(r+.004,y),(r+.005,y+.026),(r+.001,y+.026)],iron,22,at=(cx,0,cz))
def curl(c,r,w,turns,a,til):
    V=[];F=[];U=[];n=int(turns*9); ca,sa=math.cos(a),math.sin(a)
    for i in range(n+1):
        t=i/9*2*math.pi; q=r*(1-.45*i/n); x,y=q*math.cos(t),q*math.sin(t)
        for s in(-w/2,w/2): zz=s+i*.0012; V.append((c[0]+x*ca-zz*sa,c[1]+y+zz*til,c[2]+x*sa+zz*ca))
    for i in range(n): f=[2*i,2*i+1,2*i+3,2*i+2]; g=[(0,i*.02),(.03,i*.02),(.03,i*.02+.02),(0,i*.02+.02)]; F+= [f,f[::-1]]; U+=[g,g[::-1]]
    return V,F,U
p.lathe([(0,.40),(.12,.385),(.22,.345),(.262,.31)],shav,18,at=(cx,0,cz))
for i in range(58): a,q=R.uniform(0,6.28),.215*R.random()**.5; p.add(*curl((cx+q*math.cos(a),.375+.055*(1-q/.215)+R.uniform(-.02,.03),cz+q*math.sin(a)),R.uniform(.016,.03),R.uniform(.018,.032),R.uniform(1.2,2.2),R.uniform(0,6.28),R.uniform(-.8,.8)),shav,True)
still(p,'ws_shavings',hard=[(cx-.29,cx+.29,0,.46,cz-.29,cz+.29)])
# curls on the floor before the bench
p=Part()
for i in range(46): x=R.uniform(-1.9,1.8); z=2.6-abs(R.gauss(0,.42)); p.add(*curl((x,.017,z),R.uniform(.010,.017),R.uniform(.015,.03),R.uniform(1.1,2),R.uniform(0,6.28),0),shav,True)
still(p,'ws_curls',hard=False)
# tools on the west wall: a dark board with pegs
p=Part(); p.box(X0,X0+.022,1.18,2.12,-1.55,.65,dark,b=.004,grain='z')
for z in(-1.3,-1.02,-.74,-.46,-.18,.1,.38): p.tube([(X0+.02,1.98,z),(X0+.075,1.985,z)],.007,old,7)
def tool(z,k):
    x=X0+.045
    if k==0: p.tube([(x,1.97,z),(x,1.62,z)],[.012,.015],old,9); p.box(x-.016,x+.016,1.93,1.965,z-.06,z+.055,steel,b=.004)     # hammer
    elif k==1: p.box(x-.014,x+.014,1.42,1.97,z-.018,z+.018,old,b=.003); p.box(x-.011,x+.011,1.94,1.968,z-.018,z+.16,old,b=.002)  # try square
    elif k==2: p.tube([(x,1.99,z),(x,1.82,z)],[.012,.014],old,9); p.tube([(x,1.82,z),(x,1.58,z)],[.007,.006],steel,8)
    elif k==3: [p.tube([(x,1.98,z),(x,1.78,z+s*.03),(x,1.6,z+s*.012)],[.006,.007,.005],iron,7) for s in(-1,1)]
for z,k in((-1.02,0),(-.74,2),(-.46,2),(.1,1),(.38,3)): tool(z,k)
still(p,'ws_toolboard')
model('handsaw_wood','ws_saw',(X0+.05,1.42,-1.3),size=(.05,.56,.2),turn=0,tris=700,hard=False)
model('wooden_axe','ws_axe',(X0+.05,1.36,-.18),size=(.06,.6,.26),turn=0,tris=700,hard=False)
# shelf with tins on the west wall further back
p=Part()
for y in(1.12,1.55): p.box(X0,X0+.24,y,y+.025,-2.85,-1.8,old,b=.003,grain='z'); [p.box(X0,X0+.2,y-.12,y,z,z+.025,old,b=.002) for z in(-2.75,-1.93)]
for y in(1.145,1.575):
    z=-2.78
    while z<-1.92:
        r=R.uniform(.035,.06); h=R.uniform(.09,.2); p.lathe([(0,0),(r,0),(r,h),(r*.95,h+.004),(0,h+.004)],R.choice([tin,iron,brass,M('paint',(.30,.27,.19)),glue]),16,at=(X0+.115,y,z+r)); z+=2*r+R.uniform(.012,.06)
still(p,'ws_shelf')
# long boards leaning in the south-east corner, against the south wall
p=Part()
for i in range(9):
    x=1.35+i*.15+R.uniform(-.015,.015); L=R.uniform(2.1,2.62); d=.30+R.uniform(-.03,.03); th=math.atan2(d-.05,L); c,s=math.cos(th),math.sin(th); w=R.uniform(.10,.14)
    p.box(-w/2,w/2,0,L,0,.024,pine if i%3 else old,b=.002,grain='y',at=(x,.002,Z0+.045+d-.02),rot=((1,0,0),(0,c,s),(0,-s,c)))
still(p,'ws_boards',hard=[(1.27,2.62,0,1.3,Z0,Z0+.36),(1.27,2.62,1.3,2.65,Z0,Z0+.22)])
# a stove in the corner beside the window, stools, chest
model('barrel_stove','ws_stove',(2.52,0,1.75),size=(.62,.95,.62),turn=-math.pi/2,tris=2200)
model('wooden_stool_01','ws_stool1',(2.5,0,-.05),size=(.36,.48,.36),turn=.3,tris=900)
model('wooden_stool_02','ws_stool2',(-2.62,0,2.15),size=(.36,.46,.36),turn=1.1,tris=900)
p=Part(); p.box(-2.92,-2.35,0,.4,-2.45,-1.45,old,b=.006,grain='z'); p.box(-2.94,-2.33,.4,.44,-2.47,-1.43,old,b=.006,grain='z')
for z in(-2.3,-1.65): p.box(-2.348,-2.344,0,.4,z,z+.04,iron,b=0); p.box(-2.94,-2.33,.44,.443,z,z+.04,iron,b=0)
p.box(-2.348,-2.338,.27,.36,-1.99,-1.91,iron,b=.002); still(p,'ws_chest')
# coats by the door, broom
p=Part(); p.box(-.72,.15,1.62,1.71,Z0+0,Z0+.022,old,b=.004)
for x in(-.6,-.3,0): p.tube([(x,1.67,Z0+.02),(x,1.66,Z0+.075),(x,1.69,Z0+.085)],.006,iron,7)
V=[];F=[];U=[];nx,ny=22,16
for j in range(ny+1):
    t=j/ny; w=.07+.17*min(1,t*2.4)**.7+.03*t; 
    for i in range(nx+1):
        u=i/nx*2-1; f=.5+.5*math.cos(i/nx*math.pi*7+1.2*t); V.append((-.3+u*w,1.69-1.02*t+.02*u*u*(1-t),Z0+.03+(1-u*u)**.5*(.05+.055*min(1,t*3))+.018*f*t*(1-u*u)))
for j in range(ny):
    for i in range(nx): a=j*(nx+1)+i; F.append([a,a+nx+1,a+nx+2,a+1]); U.append([(V[k][0]/.4,V[k][1]/.4) for k in F[-1]])
p.add(V,F,U,coat,True); still(p,'ws_coat',hard=[(-.72,.15,.66,1.72,Z0,Z0+.14)])
model('wooden_broom','ws_broom',(.62,0,Z0+.14),size=(.34,1.45,.2),turn=0,tris=900)
# a trestle with half a chair on the east side stays small: the way about the room is free
model('wooden_crate_01','ws_crate',(2.62,0,2.85),size=(.6,.42,.7),turn=0,tris=900)
# the lamp: chain from the beam, enamel shade, bulb of glass over the flame
p=Part(); lx,ly,lz=.4,2.2,.4
p.tube([(lx,H,lz),(lx,ly+.24,lz)],.005,iron,6); p.lathe([(.022,.26),(.05,.23),(.055,.19),(.20,.10),(.205,.095),(.195,.095),(.05,.175),(.02,.18)],M('paint',(.06,.09,.075)),28,at=(lx,ly,lz)); p.lathe([(.196,.0935),(.055,.172),(.02,.178)],M('paint',(.6,.57,.5)),28,at=(lx,ly,lz))
p.lathe([(0,-.10),(.04,-.095),(.05,-.07),(.035,-.045),(.02,-.04)],brass,20,at=(lx,ly,lz))
for a in(0,2.09,4.19): p.tube([(lx+.05*math.cos(a),ly-.07,lz+.05*math.sin(a)),(lx+.07*math.cos(a),ly+.05,lz+.07*math.sin(a)),(lx+.05*math.cos(a),ly+.19,lz+.05*math.sin(a))],.003,brass,5)
still(p,'ws_lamp'); p=Part(); p.lathe([(0,-.035),(.02,-.03),(.031,.0),(.022,.05),(.016,.10),(0,.10)],M('flat',(1,.8,.5)),14,at=(lx,ly,lz)); glow(p,'ws_flame',(1,.72,.38),22)
lamp(lx,ly,lz,75,(1,.66,.36)); lamp(2.3,.55,1.75,2.5,(1,.42,.14)); sky(.02,(.3,.42,.7))
finish()
