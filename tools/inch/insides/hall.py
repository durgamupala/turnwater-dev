"""The works hall (S16, S18) and its lodge, in the measures of more/s16_town.ts: x -7..7, z 0..26, lodge z -7.2..-0.3. A brick machine shop of about 1905: lathes driven by belts from a shaft under the roof"""
from kit import *
begin('hall', px=2048)
RED=M('brick',(.20,.105,.075)); WASH=M('whitebrick',(.50,.48,.42)); DADO=M('whitebrick',(.085,.115,.095)); FLOOR=M('planks',(.115,.088,.064)); CEIL=M('planks',(.30,.27,.22)); BEAM=M('darkwood',(.11,.075,.05))
IRON=M('iron',(.045,.047,.048)); GREEN=M('paint',(.055,.085,.072)); STEEL=M('steel',(.36,.36,.35)); BRASS=M('brass',(.50,.34,.13)); PINE=M('pine',(.34,.24,.14)); CRATE=M('planks',(.30,.22,.135)); BELT=M('leather',(.12,.07,.04)); DOOR=M('paint',(.12,.16,.14)); SNOW=M('flat',(.80,.83,.87)); LIME=M('plaster',(.46,.43,.36)); LODF=M('floor',(.20,.145,.095)); PAPER=M('paper',(.62,.55,.42)); FRAME=M('paint',(.30,.31,.29)); COAL=M('coal',(.03,.03,.03)); TIN=M('iron',(.13,.135,.13)); SOOT=M('iron',(.025,.024,.023)); ENAM=M('paint',(.55,.56,.53))
YZ=[[1,0,0],[0,0,-1],[0,1,0]]; YX=[[0,1,0],[-1,0,0],[0,0,1]]
H=5.2; Q=2.7; WZ=[2.8+4.1*i for i in range(6)]
B=lambda p,x0,x1,y0,y1,z0,z1,m,b=0,**k: p.box(x0,x1,y0,y1,z0,z1,m,b=b,**k)
def slab(p,x0,x1,z0,z1,y0,y1,inner,wash=WASH,dado=DADO,out=RED):
    """a wall: red outside; inside lime wash above, dark oil paint up to 1.45. inner = 'x+','x-','z+','z-' : where the room is"""
    a,s=inner; t=.06; r=[x0,x1,z0,z1]; i={'x+':1,'x-':0,'z+':3,'z-':2}[inner]; o=list(r); o[i]+=-t if s=='+' else t; n=list(r); j=i^1; n[j]=o[i]
    B(p,o[0],o[1],y0,y1,o[2],o[3],out)
    if y0<1.45: B(p,n[0],n[1],y0,min(y1,1.45),n[2],n[3],dado)
    if y1>1.45: B(p,n[0],n[1],max(y0,1.45),y1,n[2],n[3],wash)
# floors, ceilings, roofs
p=Part(); B(p,-7.02,7.02,-.1,0,-.16,26.3,FLOOR,grain='x'); still(p,'hall_floor',hard=False)
p=Part(); B(p,-3.02,3.02,-.1,0,-7.2,-.14,LODF,grain='z'); still(p,'lodge_floor',hard=False)
p=Part(); B(p,-7.6,7.6,H,H+.22,-.4,26.7,CEIL,grain='x'); still(p,'hall_roof'); p=Part(); B(p,-7.6,7.6,H+.22,H+.6,-.4,26.7,SNOW,b=.1); still(p,'hall_snow',hard=False)
p=Part(); B(p,-3.4,3.4,Q,Q+.16,-7.4,-.4,CEIL,grain='z'); still(p,'lodge_roof'); p=Part(); B(p,-3.4,3.4,Q+.16,Q+.42,-7.4,-.4,SNOW,b=.08); still(p,'lodge_snow',hard=False)
# long walls with six high windows each
for id,x0,x1,inn,s in(('hall_w',-7.3,-7,'x+',-1),('hall_e',7,7.3,'x-',1)):
    p=Part(); slab(p,x0,x1,0,26,0,2.75,inn); slab(p,x0,x1,0,26,4.05,H,inn); e=[0]+[q for z in WZ for q in(z-1.05,z+1.05)]+[26]
    for a,b in zip(e[::2],e[1::2]): slab(p,x0,x1,a,b,2.75,4.05,inn)
    for z in WZ:
        xm=s*7.13; B(p,min(s*7.0,s*7.12),max(s*7.0,s*7.12),2.75,2.785,z-1.05,z+1.05,FRAME)
        for q in(-1.02,-.51,0,.51,1.02): B(p,xm-.025,xm+.025,2.785,4.05,z+q-.018,z+q+.018,FRAME)
        for y in(2.80,3.2,3.62,4.03): B(p,xm-.024,xm+.024,y-.017,y+.017,z-1.05,z+1.05,FRAME)
    still(p,id,hard=[(x0,x1,0,H,0,26)])
    for i,z in enumerate(WZ): p=Part(); B(p,s*7.17-.006,s*7.17+.006,2.75,4.05,z-1.05,z+1.05,M('flat',(.6,.65,.7))); glow(p,f'pane_{id[-1]}{i}',(.78,.88,1.0),7)
# end walls. One wall stands between hall and lodge: lime wash to both sides
def two(p,x0,x1,y0,y1,z0,z1):
    slab(p,x0,x1,(z0+z1)/2,z1,y0,y1,'z+'); slab(p,x0,x1,z0,(z0+z1)/2,y0,y1,'z-',wash=LIME,out=LIME)
for id,a,b,y0 in(('hall_s1',-7.3,-.55,0),('hall_s2',.55,7.3,0),('hall_s3',-.55,.55,2.15)): p=Part(); two(p,a,b,y0,H,-.3,0); still(p,id)
for id,a,b,y0 in(('hall_n1',-7.3,-1.65,0),('hall_n2',1.65,7.3,0),('hall_n3',-1.65,1.65,3)): p=Part(); slab(p,a,b,26,26.3,y0,H,'z-'); still(p,id)
for id,a,b,y0 in(('lodge_s1',-3.2,-.55,0),('lodge_s2',.55,3.2,0),('lodge_s3',-.55,.55,2.15)): p=Part(); slab(p,a,b,-7.2,-7,y0,Q,'z+',wash=LIME); still(p,id)
p=Part(); slab(p,-3.2,-3,-7,-.3,0,Q,'x+',wash=LIME); still(p,'lodge_w')
p=Part(); [slab(p,3,3.2,*q,'x-',wash=LIME) for q in((-7,-.3,0,1.2),(-7,-.3,2.05,Q),(-7,-2.3,1.2,2.05),(-1.0,-.3,1.2,2.05))]
for z in(-2.27,-1.65,-1.03): B(p,3.05,3.1,1.2,2.05,z-.025,z+.025,FRAME)
for y in(1.22,1.62,2.03): B(p,3.05,3.1,y-.02,y+.02,-2.3,-1.0,FRAME)
still(p,'lodge_e',hard=[(3,3.2,0,Q,-7,-.3)]); p=Part(); B(p,3.12,3.13,1.2,2.05,-2.3,-1.0,M('flat',(.6,.65,.7))); glow(p,'pane_lodge',(.78,.88,1.0),7)
# roof beams between the windows, iron shoes at the walls
for i in range(7):
    z=.75+4.1*i; p=Part(); B(p,-7,7,4.86,5.2,z-.13,z+.13,BEAM,b=.012,grain='x'); [B(p,min(s*7,s*6.72),max(s*7,s*6.72),4.8,4.86,z-.15,z+.15,IRON) for s in(-1,1)]; still(p,f'roofbeam{i}',hard=[(-7,7,4.8,5.2,z-.15,z+.15)])
for x in(-1.7,1.7): p=Part(); B(p,x-.07,x+.07,5.06,5.2,0,26,BEAM,grain='z'); still(p,f'purlin{x}')
# the two line shafts under the roof, with a drum over every lathe
ROWS=[3.4,7,10.6,14.2,17.8]; SY=4.35
for s in(-1,1):
    x=s*3.4; p=Part(); p.tube([(x,SY,.2),(x,SY,20.2)],.032,STEEL,8)
    for i in range(5):
        z=.75+4.1*i; B(p,x-.03,x+.03,SY-.02,4.86,z-.04,z+.04,IRON); p.lathe([(.07,-.07),(.07,.07)],IRON,10,at=(x,SY,z),rot=YZ)
    for z in ROWS: p.lathe([(.035,-.13),(.2,-.13),(.215,0),(.2,.13),(.035,.13)],IRON,18,at=(x,SY,z-.71),rot=YZ)
    p.lathe([(.035,-.1),(.34,-.1),(.35,0),(.34,.1),(.035,.1)],IRON,22,at=(x,SY,19.6),rot=YZ); still(p,'shaft'+('a' if s<0 else 'b'),hard=[(x-.35,x+.35,SY-.35,4.86,.2,20.2)])
# ten lathes. Head at -z, the aisle side carries the levers
for i,z in enumerate(ROWS):
    for s in(-1,1):
        x=s*3.4; id=f"lathe{i}{'a' if s<0 else 'b'}"; a=-s; p=Part(); zh=z-.71; ax=1.08
        for zz in(z-.75,z+.72):   # cast feet, spread at the floor
            B(p,x-.24,x+.24,.0,.05,zz-.19,zz+.19,GREEN); B(p,x-.17,x+.17,.05,.74,zz-.12,zz+.12,GREEN,b=.012); B(p,x-.21,x+.21,.68,.75,zz-.17,zz+.17,GREEN)
        for q in(-1,1): B(p,x+q*.15-.055,x+q*.15+.055,.75,.90,z-.93,z+.93,GREEN,b=.008); B(p,x+q*.15-.02,x+q*.15+.02,.90,.915,z-.42,z+.93,STEEL)
        for q in(-.5,0,.5): B(p,x-.1,x+.1,.77,.87,z+q-.03,z+q+.03,GREEN)
        # head: two bearings and between them the stepped drum the belt runs on
        B(p,x-.2,x+.2,.9,.95,z-.93,z-.47,GREEN,b=.006)
        for zz in(z-.9,z-.515): B(p,x-.12,x+.12,.93,1.17,zz-.045,zz+.045,GREEN,b=.02); p.lathe([(0,.052),(.03,.05),(.03,0)],BRASS,10,at=(x,ax,zz-.0),rot=YZ)
        p.lathe([(.04,-.15),(.155,-.15),(.155,-.05),(.12,-.05),(.12,.05),(.088,.05),(.088,.14),(.03,.14)],IRON,16,at=(x,ax,z-.71),rot=YZ,smooth=False)
        # tail with its hand wheel
        B(p,x-.13,x+.13,.915,1.0,z+.6,z+.86,GREEN,b=.012); p.lathe([(0,-.17),(.055,-.17),(.075,-.05),(.075,.12),(0,.12)],GREEN,14,at=(x,ax,z+.73),rot=YZ); p.lathe([(0,-.12),(.012,-.08),(.022,0)],STEEL,8,at=(x,ax,z+.56),rot=YZ)
        p.lathe([(.08,-.01),(.1,-.01),(.1,.01),(.08,.01)],STEEL,12,at=(x,ax,z+.905),rot=YZ); [p.tube([(x-c*.085,ax-d*.085,z+.905),(x+c*.085,ax+d*.085,z+.905)],.008,STEEL,5,caps=False) for c,d in((1,0),(0,1))]
        # carriage, tool post, its wheel towards the aisle, long screw
        B(p,x-.25,x+.25,.915,.965,z+.02,z+.27,STEEL,b=.006); B(p,x+a*.25-.025,x+a*.25+.025,.70,.965,z+.02,z+.27,GREEN,b=.006); B(p,x+a*.13-.05,x+a*.13+.05,.965,1.05,z+.09,z+.2,STEEL,b=.005); B(p,x+a*.03-.09,x+a*.03+.09,1.05,1.075,z+.13,z+.155,STEEL)
        p.lathe([(0,-.012),(.018,-.012),(.018,.012),(0,.012)],STEEL,10,at=(x+a*.31,.83,z+.14),rot=YX); p.lathe([(.062,-.008),(.076,-.008),(.076,.008),(.062,.008),(.062,-.008)],STEEL,12,at=(x+a*.31,.83,z+.14),rot=YX); [p.tube([(x+a*.31,.83-c*.068,z+.14-d*.068),(x+a*.31,.83+c*.068,z+.14+d*.068)],.006,STEEL,5,caps=False) for c,d in((1,0),(0,1))]
        p.tube([(x+a*.23,.80,z-.8),(x+a*.23,.80,z+.86)],.013,STEEL,7)
        # tray with curls of iron in it
        B(p,x-.44,x+.44,.40,.415,z-.52,z+.52,TIN)
        for q in(-1,1): B(p,x+q*.435-.006,x+q*.435+.006,.415,.45,z-.52,z+.52,TIN); B(p,x-.43,x+.43,.415,.45,z+q*.515-.006,z+q*.515+.006,TIN)
        for k in range(3):
            cx,cz,r0,t0=x+R.uniform(-.28,.28),z+R.uniform(-.35,.4),R.uniform(.018,.035),R.uniform(0,3); p.tube([(cx+r0*math.cos(1.25*j+t0)+.012*j*math.cos(t0),.428+abs(r0*math.sin(1.25*j+t0)),cz+.012*j*math.sin(t0)) for j in range(7)],.004,STEEL,3,caps=False)
        still(p,id)
        # belt from the drum overhead down to the head
        p=Part(); [B(p,x+q*.17-.004,x+q*.17+.004,1.09,SY,zh-.04,zh+.04,BELT) for q in(-1,1)]; still(p,'belt'+id[5:],hard=[(x-.19,x+.19,1.09,SY,zh-.05,zh+.05)])
        # what turns: chuck with three jaws and the brass case it holds
        zc=z-.43; p=Part(); p.lathe([(0,-.05),(.15,-.05),(.15,.03),(.13,.05),(.05,.05)],STEEL,20,at=(x,ax,zc),rot=YZ,smooth=False)
        for k in range(3): c,d=math.cos(k*2.094),math.sin(k*2.094); p.box(-.022,.022,.05,.125,.04,.085,STEEL,b=0,at=(x,ax,zc),rot=[[c,-d,0],[d,c,0],[0,0,1]])
        p.lathe([(.052,.05),(.052,.55),(.044,.62),(.044,.84),(0,.84)],BRASS,16,at=(x,ax,zc),rot=YZ); own(p,'far_chuck_'+id,pivot=(x,ax,zc),hard=False)
        lx,lz=x+a*.24,z-.70; p=Part(); p.tube([(lx,.95,lz),(lx,1.21,lz)],[.016,.011],STEEL,8); p.ball((lx,1.215,lz),.033,M('paint',(.42,.36,.22)),10); own(p,'far_lever_'+id,pivot=(lx,.95,lz),hard=False)
# doors: boards on ledges, iron straps
def door(id,x0,x1,y0,y1,z,d,pivot,n,knob):
    p=Part(); w=(x1-x0)/n; h=d/2
    for i in range(n): B(p,x0+i*w+.0015,x0+(i+1)*w-.0015,y0,y1,z-h*.45,z+h*.45,DOOR,grain='y')
    for y in(y0+.12,(y0+y1)/2-.08,y1-.3):
        for q in(-1,1): B(p,x0+.03,x1-.03,y,y+.15,min(z+q*h*.45,z+q*h*.8),max(z+q*h*.45,z+q*h*.8),DOOR,grain='x')
    for y in(y0+.17,y1-.25):
        for q in(-1,1): B(p,x0 if pivot[0]<(x0+x1)/2 else x1-.7*(x1-x0),x0+.7*(x1-x0) if pivot[0]<(x0+x1)/2 else x1,y,y+.05,min(z+q*h*.8,z+q*h),max(z+q*h*.8,z+q*h),IRON)
    for q in(-1,1): B(p,knob-.02,knob+.02,1.0,1.16,min(z+q*h*.45,z+q*h),max(z+q*h*.45,z+q*h),IRON)
    own(p,id,pivot=pivot)
door('door_in',-.53,.53,.005,2.125,-.15,.07,(-.494,0,-.15),6,.44); door('door_back',-.53,.53,.005,2.125,-7.1,.07,(-.494,0,-7.1),6,.44)
door('gate_l',-1.62,-.02,.005,2.965,26.15,.09,(-1.574,0,26.15),7,-.12); door('gate_r',.02,1.62,.005,2.965,26.15,.09,(1.575,0,26.15),7,.12)
# crates and shells
def crate(p,x0,x1,y0,y1,z0,z1,open=False):
    n=max(2,round((y1-y0)/.17)); h=(y1-y0)/n; t=.02
    for i in range(n):
        a,b=y0+i*h+.004,y0+(i+1)*h-.004
        for q in(0,1): B(p,(x0+t,x1-2*t)[q],(x0+2*t,x1-t)[q],a,b,z0+t,z1-t,CRATE,grain='z'); B(p,x0+2*t,x1-2*t,a,b,(z0+t,z1-2*t)[q],(z0+2*t,z1-t)[q],CRATE,grain='x')
    for z in(z0+.06,z1-.13):
        for q in(0,1): B(p,(x0,x1-t)[q],(x0+t,x1)[q],y0,y1,z,z+.07,CRATE,grain='y')
    for x in(x0+.03,x1-.1):
        for q in(0,1): B(p,x,x+.07,y0,y1,(z0,z1-t)[q],(z0+t,z1)[q],CRATE,grain='y')
    m=max(2,round((x1-x0)/.2)); w=(x1-x0-2*t)/m; y=y0+.1 if open else y1-t
    for i in range(m): B(p,x0+t+i*w+.003,x0+t+(i+1)*w-.003,y,y+t,z0+t,z1-t,CRATE,grain='z')
def case(p,x,y,z,r,h,n=10): p.lathe([(r,0),(r,h*.86),(r*.9,h*.92),(r*.9,h),(r*.82,h),(0,h-.05)],BRASS,n,at=(x,y,z))
for z in(5.2,12.4):
    p=Part(); crate(p,-6.85,-5.95,0,.5,z-.7,z-.02); crate(p,-6.85,-5.98,0,.5,z+.02,z+.7); crate(p,-6.83,-6.0,.5,1.0,z-.55,z+.3); still(p,f'crates{z}',hard=[(-6.85,-5.95,0,1,z-.7,z+.7)])
    p=Part(); B(p,6.0,6.8,0,.07,z-.9,z+.9,CRATE,grain='z'); [B(p,6.0,6.8,.24,.27,z+q-.02,z+q+.02,CRATE) for q in(-.88,0,.88)]
    for i in range(7):
        for j in range(3): case(p,6.15+j*.25,.07,z-.78+i*.26,.055,.5)
    still(p,f'shells{z}',hard=[(6.0,6.8,0,.62,z-.9,z+.9)])
p=Part(); crate(p,5.1,6.3,0,.7,22.8,24.0); still(p,'boy_crate1'); p=Part(); crate(p,5.95,6.85,0,.6,24.45,25.35); crate(p,5.98,6.8,.6,1.2,24.5,25.3); still(p,'boy_crate2',hard=[(5.95,6.85,0,1.2,24.45,25.35)])
# the cook's corner: iron stove, pipe, table
p=Part(); sx,sz=-5,22.4; p.lathe([(0,.1),(.36,.1),(.38,.14),(.35,.2),(.36,.22),(.40,.5),(.40,.8),(.36,1.05),(.385,1.08),(.385,1.13),(.3,1.18),(.2,1.34),(.115,1.42),(.11,1.5)],SOOT,24,at=(sx,0,sz))
for a in(.8,2.36,3.93,5.5): p.tube([(sx+.3*math.cos(a),.16,sz+.3*math.sin(a)),(sx+.38*math.cos(a),.012,sz+.38*math.sin(a))],[.035,.025],SOOT,6)
B(p,sx+.36,sx+.43,.42,.78,sz-.17,sz+.17,SOOT,b=.01); B(p,sx+.43,sx+.45,.58,.61,sz-.1,sz+.1,STEEL); B(p,sx+.36,sx+.42,.2,.32,sz-.14,sz+.14,SOOT,b=.008); still(p,'stove')
p=Part(); [B(p,sx+.431,sx+.434,y,y+.018,sz-.12,sz+.12,M('flat',(.3,.1,.02))) for y in(.46,.5,.54)]; glow(p,'stove_fire',(1,.36,.08),14)
p=Part(); p.tube([(sx,1.5,sz),(sx,5.2,sz)],.09,SOOT,14,caps=False); [p.tube([(sx,y,sz),(sx,y+.05,sz)],.099,SOOT,14) for y in(1.52,2.7,3.9,5.13)]; still(p,'stove_pipe')
def table(p,x0,x1,z0,z1,h,m=PINE,ln=None):
    n=max(3,round((z1-z0)/.17)) if x1-x0>z1-z0 else max(3,round((x1-x0)/.17)); long='x' if x1-x0>z1-z0 else 'z'
    for i in range(n):
        if long=='x': B(p,x0,x1,h-.035,h,z0+(z1-z0)*i/n+.001,z0+(z1-z0)*(i+1)/n-.001,m,b=.003,grain='x')
        else: B(p,x0+(x1-x0)*i/n+.001,x0+(x1-x0)*(i+1)/n-.001,h-.035,h,z0,z1,m,b=.003,grain='z')
    for x in(x0+.05,x1-.115):
        for z in(z0+.05,z1-.115): B(p,x,x+.065,0,h-.035,z,z+.065,m,b=.004,grain='y')
    B(p,x0+.07,x1-.07,h-.14,h-.035,z0+.06,z0+.085,m); B(p,x0+.07,x1-.07,h-.14,h-.035,z1-.085,z1-.06,m); B(p,x0+.06,x0+.085,h-.14,h-.035,z0+.07,z1-.07,m); B(p,x1-.085,x1-.06,h-.14,h-.035,z0+.07,z1-.07,m)
p=Part(); table(p,-4.0,-2.4,24.55,25.25,.76); still(p,'cook_table')
model('pot_enamel_01','cook_pot',(-3.6,.76,24.95),size=(.34,.3,.34),tris=800); model('wooden_cutting_board','cook_board',(-2.95,.76,24.85),size=(.36,.03,.24),tris=300); model('metal_jug','cook_jug',(-2.62,.76,25.05),size=(.18,.24,.18),tris=700); model('wooden_stool_01','stool',(-6.3,0,24.4),size=(.36,.46,.36),tris=600)
# along the walls: bench with a vice, bars of iron, steam pipes, board with papers, clock
p=Part(); table(p,-6.98,-6.36,14.6,18.6,.84,CRATE); B(p,-6.95,-6.42,.2,.23,14.7,18.5,CRATE,grain='z'); still(p,'wall_bench'); model('bench_vice_01','wall_vice',(-6.62,.84,15.4),size=(.34,.3,.42),turn=math.pi/2,tris=900); model('metal_toolbox','wall_toolbox',(-6.7,.84,17.4),size=(.26,.24,.46),turn=math.pi/2,tris=700); model('small_oil_can_01','wall_oil',(-6.7,.84,16.4),size=(.16,.2,.16),tris=400)
p=Part(); [B(p,6.35,6.95,0,.12,z-.06,z+.06,CRATE) for z in(15.4,17.8)]; k=0
for j in range(4):
    for i in range(6-j): p.tube([(6.45+(i+j/2)*.082,.161+j*.071,14.7+R.uniform(0,.3)),(6.45+(i+j/2)*.082,.161+j*.071,18.4+R.uniform(0,.3))],.04,STEEL if (i*7+j)%3 else IRON,8)
still(p,'iron_bars',hard=[(6.35,6.95,0,.42,14.7,18.7)])
for s in(-1,1):
    p=Part(); [p.tube([(s*6.92,y,.1),(s*6.92,y,25.9)],r,IRON,8) for y,r in((2.42,.045),(2.55,.028))]; [B(p,min(s*7,s*6.9),max(s*7,s*6.9),2.36,2.39,z-.02,z+.02,IRON) for z in(1,5,9,13,17,21,25)]; still(p,'steam'+('a' if s<0 else 'b'))
p=Part(); B(p,-2.6,-1.4,1.25,2.05,0,.022,PINE); [B(p,-2.6+a,-2.6+a+w,y,y+h,.022,.0235,PAPER) for a,y,w,h in((.08,1.6,.24,.34),(.38,1.5,.3,.42),(.76,1.65,.2,.28),(.98,1.4,.16,.24),(.12,1.32,.2,.2))]; still(p,'notices')
model('wall_clock','hall_clock',(1.5,2.0,.06),size=(.42,.42,.12),tris=600)
# lamps over the aisle: enamel shades on their wires
def hang(id,x,y,z,top,w):
    p=Part(); p.tube([(x,y+.18,z),(x,top,z)],.006,IRON,5,caps=False); p.lathe([(.03,.2),(.035,.12),(.10,.09),(.21,.0),(.205,-.004),(.095,.075),(.03,.1)],GREEN,20,at=(x,y,z)); still(p,id); q=Part(); q.ball((x,y+.02,z),.036,M('flat',(1,.8,.5)),10); glow(q,id+'_bulb',(1,.72,.40),30); lamp(x,y-.06,z,w,(1,.70,.40))
for i,z in enumerate((4.85,13.05,21.25)): hang(f'lamp{i}',0,3.3,z,4.8,70)
hang('lamp_cook',-3.6,2.35,23.9,5.2,45); hang('lamp_lodge',1.2,1.98,-2.2,2.7,32)
# ---------- the lodge: shelf with cases, table, chair, pegs, keys
p=Part(); x0,x1,z0,z1=-2.95,-2.45,-3.6,-1.2
for z in(z0,z1-.03): B(p,x0,x1,0,1.5,z,z+.03,PINE,grain='y')
for y in(.38,.93,1.46): B(p,x0,x1,y,y+.04,z0+.03,z1-.03,PINE,b=.003,grain='z')
B(p,x0,x0+.015,.05,1.46,z0+.03,z1-.03,CRATE,grain='z')
for y in(.42,.97):
    for i in range(9): case(p,-2.65,y,z0+.24+i*.24,.05,.4,8)
still(p,'shelf'); p=Part(); table(p,2.05,2.85,-2.25,-.95,.74); still(p,'lodge_table')
model('wooden_stool_02','chair_guard',(2.1,0,-3.6),size=(.46,.46,.46),tris=600); model('vintage_oil_lamp','lodge_oil',(2.7,.74,-1.12),size=(.16,.32,.16),tris=800)
p=Part(); B(p,2.25,2.53,.74,.772,-1.95,-1.57,M('leather',(.07,.045,.03)),b=.004); B(p,2.262,2.518,.746,.767,-1.945,-1.562,PAPER); p.lathe([(0,0),(.038,0),(.041,.09),(.037,.09),(.034,.008),(0,.008)],ENAM,14,at=(2.35,.74,-1.25)); still(p,'lodge_book',hard=[(2.25,2.53,.74,.772,-1.95,-1.57),(2.309,2.391,.74,.83,-1.291,-1.209)])
p=Part(); B(p,-3,-2.975,1.62,1.74,-6.5,-4.4,PINE); [p.tube([(-2.975,1.68,z),(-2.9,1.67,z),(-2.875,1.71,z)],.008,IRON,6) for z in(-6.3,-5.8,-5.3,-4.8,-4.55)]; still(p,'pegs')
p=Part(); B(p,1.0,1.9,1.25,1.75,-.325,-.3,BEAM); [p.tube([(1.12+.165*i,y,-.325),(1.12+.165*i,y+.004,-.352)],.004,BRASS,5) for i in range(5) for y in(1.63,1.42)]; [B(p,1.115+.165*i,1.127+.165*i,y-.1,y-.01,-.335,-.329,IRON) for i,y in((0,1.63),(1,1.63),(3,1.63),(0,1.42),(2,1.42),(4,1.42))]; still(p,'keyboard')
sky(1.2,(.62,.72,.86))
finish()
