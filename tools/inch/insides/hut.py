# the hut where the General sits at Nora's bed (S26 to S28, S29.3, S30b), at night by one oil lamp and a stove. North is +z. The scenes own: door, soup bowl, radio, kite, belt, letters, lamp glass
from kit import *
import numpy as np
begin('hut',px=1024)
X,Z0,Z1,H,T=2.3,-2.9,2.8,2.5,.14
WD=[M('planks',(.215*k,.150*k,.098*k),size=1.5) for k in (.85,1,1.15)]; FL=[M('floor',(.18*k,.13*k,.09*k),size=1.8) for k in (.88,1,1.1)]; ROOF=M('planks',(.15,.108,.075),size=1.5); BEAM=M('darkwood',(.14,.095,.062),size=1.1); PINE=M('pine',(.27,.18,.105)); OLD=M('pine',(.16,.10,.062)); IRON=M('iron',(.040,.041,.044)); BRASS=M('brass',(.42,.29,.12)); TIN=M('steel',(.36,.36,.35)); LINEN=M('linen',(.60,.56,.47),size=.4); TICK=M('linen',(.46,.42,.34),size=.4); QUILT=M('wool',(.15,.19,.23),size=.35); PATCH=M('wool',(.24,.21,.16),size=.35); GREYW=M('wool',(.20,.19,.17),size=.35); LEATH=M('leather',(.085,.052,.032)); COAT=M('wool',(.085,.068,.052),size=.3); ENAM=M('paint',(.55,.54,.49)); BLUE=M('paint',(.09,.14,.21)); PAPER=M('paper',(.60,.55,.44)); NIGHT=M('flat',(.006,.008,.014)); BARK=M('planks',(.10,.075,.055),size=.5); CRUMB=M('leather',(.35,.20,.09)); CLAY=M('concrete',(.22,.20,.17)); WAX=M('flat',(.7,.64,.48))
def rot(yaw): c,s=math.cos(yaw),math.sin(yaw); return [[c,0,s],[0,1,0],[-s,0,c]]
# walls: upright boards of uneven width, dark behind them, a rail half way and posts
def boards(p,a,b,y0,y1,plane,sg,ax):
    q=a
    while q<b-.01:
        w=R.uniform(.15,.24); w=b-q if b-q-w<.09 else w; e=R.uniform(0,.006); m=R.choice(WD); u0,u1=q+.0025,q+w-.0025; lo,hi=sorted((plane+sg*e,plane+sg*.03))
        if ax=='x': p.box(lo,hi,y0,y1,u0,u1,m,b=.004,grain='y')
        else: p.box(u0,u1,y0,y1,lo,hi,m,b=.004,grain='y')
        q+=w
def side(id,ax,sg,a,b,y0=0,y1=H,hole=None):
    pl={'x':X*sg,'z':Z1 if sg>0 else Z0}[ax]; p=Part(); back=sorted((pl+sg*.031,pl+sg*T))
    def back_(u0,u1,v0,v1): p.box(*((back[0],back[1],v0,v1,u0,u1) if ax=='x' else (u0,u1,v0,v1,back[0],back[1])),NIGHT,b=0)
    if hole:
        u0,u1,v0,v1=hole; boards(p,a,u0,y0,y1,pl,sg,ax); boards(p,u1,b,y0,y1,pl,sg,ax); boards(p,u0,u1,y0,v0,pl,sg,ax); boards(p,u0,u1,v1,y1,pl,sg,ax); back_(a,u0,y0,y1); back_(u1,b,y0,y1); back_(u0,u1,y0,v0); back_(u0,u1,v1,y1)
    else: boards(p,a,b,y0,y1,pl,sg,ax); back_(a,b,y0,y1)
    lo=(-X-T if ax=='z' and False else a); r=sorted((pl,pl+sg*T)); still(p,id,hard=[(r[0],r[1],y0,y1,a,b) if ax=='x' else (a,b,y0,y1,r[0],r[1])])
WIN=(.35,1.0,1.15,1.80)
side('hut_west','x',-1,Z0-T,Z1+T); side('hut_east','x',1,Z0-T,Z1+T,hole=WIN); side('hut_north','z',1,-X,X); side('hut_south_w','z',-1,-X,-.5); side('hut_south_e','z',-1,.5,X); side('hut_lintel','z',-1,-.5,.5,2.05,H)
p=Part()
for z in (Z0+.05,-1.3,1.05,Z1-.05):
    for s in (-1,1): p.box(s*X-(.075 if s>0 else 0),s*X+(.075 if s<0 else 0),0,H,z-.045,z+.045,BEAM,b=.008,grain='y')
for s in (-1,1): p.box(min(s*X,s*(X-.05)),max(s*X,s*(X-.05)),H-.12,H,Z0,Z1,BEAM,b=.008)
for s in (-1,1): p.box(s*.5-(.0 if s>0 else .07),s*.5+(.07 if s>0 else 0),0,2.10,Z0,Z0+.03,BEAM,b=.005,grain='y')
p.box(-.57,.57,2.05,2.13,Z0,Z0+.032,BEAM,b=.005); still(p,'hut_posts',hard='each')
# floor and roof
p=Part(); x=-X
while x<X-.01:
    w=R.uniform(.16,.23); w=X-x if X-x-w<.09 else w; z=Z0-T
    while z<Z1-.01: l=R.uniform(1.5,3.2); z2=Z1 if Z1-z-l<.6 else z+l; e=R.uniform(0,.003); p.box(x+.002,x+w-.002,-.03,-e,z+.001,z2-.001,R.choice(FL),b=.003,grain='z'); z=z2
    x+=w
p.box(-X-T,X+T,-.06,-.03,Z0-T,Z1+T,NIGHT,b=0); still(p,'hut_floor')
p=Part(); z=Z0
while z<Z1-.01: w=R.uniform(.17,.25); w=Z1-z if Z1-z-w<.1 else w; p.box(-X,X,H,H+.025,z+.002,z+w-.002,ROOF,b=.003,grain='x'); z+=w
p.box(-X-.4,X+.4,H+.026,H+.12,Z0-.4,Z1+.4,NIGHT,b=0); still(p,'hut_roof')
p=Part(); [p.box(-X,X,H-.13,H,z-.05,z+.05,BEAM,b=.01,grain='x') for z in (-1.75,-.35,1.05,2.3)]; still(p,'hut_rafters',hard=False)
# the small window, night behind it
u0,u1,v0,v1=WIN; p=Part(); p.box(X+.05,X+.06,v0,v1,u0,u1,NIGHT,b=0)
for a in ((v0,v0+.05,u0,u1),(v1-.05,v1,u0,u1),(v0,v1,u0,u0+.05),(v0,v1,u1-.05,u1),(v0,v1,(u0+u1)/2-.015,(u0+u1)/2+.015),((v0+v1)/2-.015,(v0+v1)/2+.015,u0,u1)): p.box(X+.005,X+.05,*a,OLD,b=.004)
p.box(X-.05,X+.03,v0-.035,v0,u0-.06,u1+.06,OLD,b=.006); still(p,'hut_window',hard=False)
# her bed: posts and boards, straw mattress; pillow with a dent; thick quilt. Heights belong to the scene
p=Part(); bz0,bz1=.64,2.60
for s in (-1,1):
    p.box(s*.45-.03,s*.45+.03,0,.52,bz0,bz0+.06,OLD,b=.006,grain='y'); p.box(s*.45-.03,s*.45+.03,0,.52,bz1-.06,bz1,OLD,b=.006,grain='y'); p.box(s*.465-.014,s*.465+.014,.30,.51,bz0+.05,bz1-.05,OLD,b=.005)
p.box(-.44,.44,.28,.50,bz0+.012,bz0+.04,OLD,b=.005); p.box(-.45,.45,.42,.45,bz0+.04,bz1-.04,BARK,b=.004); still(p,'bed',hard=[(-.48,.48,0,.52,bz0,bz1)])
p=Part()
for s in (-1,1): p.box(s*.45-.03,s*.45+.03,.30,1.05,2.595,2.645,OLD,b=.008,grain='y')
for y in (.55,.72,.89): p.box(-.43,.43,y,y+.12,2.607,2.633,OLD,b=.005)
still(p,'bed_head',hard=[(-.48,.48,.3,1.05,2.595,2.645)])
def grid(p,f,nx,nz,mat,sz=.35,flip=False):
    V=[f(i/(nx-1)*2-1,j/(nz-1)*2-1) for j in range(nz) for i in range(nx)]; F=[[j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1][::-1 if flip else 1] for j in range(nz-1) for i in range(nx-1)]; p.add(V,F,[[(V[k][0]/sz,(V[k][2]-V[k][1]*.7)/sz) for k in q] for q in F],mat,True)
p=Part(); S=lambda a,k:math.copysign(abs(a)**k,a)
grid(p,lambda u,v:(u*.45,.66-.05*(max(abs(u),abs(v))**10)+.004*math.sin(u*9+v*13),1.62+v*.95),22,30,TICK)
for s in (-1,1): grid(p,lambda u,v,s=s:(s*(.45+.012*(1-u*u)),.565+u*.045,1.62+v*.95),4,14,TICK,flip=s>0)
grid(p,lambda u,v:(u*.45,.565+v*.045,.67),8,3,TICK); still(p,'mattress',hard=False)
p=Part()
def pil(s):
    def f(u,v):
        k=((1-abs(u)**5)*(1-abs(v)**5))**.5; y=(.09-.045*math.exp(-((u*.31)**2+(v*.2+.05)**2)/.011)) if s>0 else .045; return (u*.31*(.96+.04*k),.70+s*y*k+(.004*math.sin(u*8+v*5)*k),2.27+v*.2*(.95+.05*k))
    return f
grid(p,pil(1),22,16,LINEN); grid(p,pil(-1),14,8,LINEN,flip=True); still(p,'pillow',hard=False)
cl=lambda a:max(0,min(1,a))
def quilt(u,v):
    x,z=u*.53,v*.63; ex,ez=cl((.53-abs(x))/.15),cl((.63-abs(z))/.13); r=math.sqrt(ex*(2-ex))*math.sqrt(ez*(2-ez)); top=.06+.11*math.cos(x*2.6)+math.sin(x*9+z*5)*.006+.045*math.exp(-(x*x)/.05-(z+.05)**2/.07)+.007*math.sin(x*23+math.sin(z*11)*2.2)*math.sin(z*7+x*3)
    # sewn in squares
    top-=.007*(math.exp(-((((x/.177)%1)-.5)/.09)**2)+math.exp(-((((z/.18)%1)-.5)/.09)**2)); return (x*(.9+.1*r),.78-.115-(.07 if abs(x)>.5 else 0)+(top+.115)*r,1.21+z)
nx,nz=43,49; V=[quilt(i/(nx-1)*2-1,j/(nz-1)*2-1) for j in range(nz) for i in range(nx)]; p=Part()
for m,k in ((QUILT,0),(PATCH,1),(GREYW,2)):
    F=[]
    for j in range(nz-1):
        for i in range(nx-1):
            c=[V[q] for q in (j*nx+i,(j+1)*nx+i+1)]; cx,cz=(c[0][0]+c[1][0])/2,(c[0][2]+c[1][2])/2-1.21; t=(math.floor(cx/.177+.5)*5+math.floor(cz/.18+.5)*3)%7; t=1 if t==2 else 2 if t in (4,5) else 0
            if t==k: F.append([j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1])
    p.add(V,F,[[(V[q][0]/.35,V[q][2]/.35) for q in f] for f in F],m,True)
still(p,'blanket',hard=False)
# his chair and your stool
def chair(id,cx,cz,yaw,back):
    p=Part(); at,r=(cx,0,cz),rot(yaw); f=lambda *q,**k:p.box(*q,at=at,rot=r,**k); d=.21 if back else .15; w=.21 if back else .2; a,b=(.18,.18) if back else (.16,.11)
    for i in range(3 if back else 2): n=3 if back else 2; f(-w,w,.375,.415,-d+2*d*i/n+.002,-d+2*d*(i+1)/n-.002,OLD,b=.006,grain='x')
    for s in (-1,1):
        for t in (-1,1): f(s*a-.02,s*a+.02,0,.88 if back and t<0 else .375,t*b-.02,t*b+.02,OLD,b=.005,grain='y')
        f(s*a-.011,s*a+.011,.15,.185,-b,b,OLD,b=.004)
    f(-a,a,.24,.27,b-.011,b+.011,OLD,b=.004)
    if back: [f(-.18,.18,y,y+.08,-.193,-.170,OLD,b=.005) for y in (.60,.74)]
    still(p,id,hard=[] if False else False)
chair('his_chair',-1.02,1.12,.86,True); c,n=math.cos(-.72),math.sin(-.72); chair('free_chair',1.02+n*.06,1.3+c*.06,-.72,False)
# stove: round, iron, on three feet, with a door that glows at its slits
sx,sz=1.75,-1.7; p=Part(); p.lathe([(0,.12),(.25,.12),(.285,.17),(.285,.20),(.262,.22),(.262,.62),(.285,.64),(.285,.68),(.27,.70),(.30,.735),(.30,.765),(.12,.775),(.12,.768),(0,.768)],IRON,30,at=(sx,0,sz))
for k in range(3): a=k*2.094+.5; p.box(-.022,.022,0,.15,-.022,.022,IRON,b=.005,at=(sx+.21*math.cos(a),0,sz+.21*math.sin(a)))
fy=rot(math.atan2(0-sx,.6-sz)); F_=lambda *q,**k:p.box(*q,at=(sx,0,sz),rot=fy,**k); F_(-.10,.10,.30,.54,.245,.272,IRON,b=.006); F_(-.115,-.095,.34,.37,.25,.285,IRON,b=.003); F_(-.115,-.095,.47,.50,.25,.285,IRON,b=.003); F_(.075,.09,.40,.44,.27,.30,BRASS,b=.003); F_(-.085,.085,.225,.265,.245,.268,IRON,b=.004); F_(-.17,.17,0,.012,.22,.50,IRON,b=.004); still(p,'stove',hard=[(sx-.3,sx+.3,0,.77,sz-.3,sz+.3)])
p=Part(); [p.box(-.06+i*.032,-.045+i*.032,.35,.47,.2715,.2735,M('flat',(1,.4,.1)),b=0,at=(sx,0,sz),rot=fy) for i in range(4)]; glow(p,'stove_fire',(1,.27,.05),7)
p=Part(); p.lathe([(.062,.76),(.062,1.45),(.069,1.455),(.069,1.49),(.062,1.495),(.062,H)],IRON,18,at=(sx,0,sz)); p.lathe([(.065,H-.012),(.17,H-.012),(.17,H-.004),(.065,H-.004)],IRON,20,at=(sx,0,sz)); still(p,'stove_pipe',hard=[(sx-.065,sx+.065,.77,H,sz-.065,sz+.065)])
p=Part(); k=(sx-.10,.768,sz+.12); p.lathe([(0,0),(.085,0),(.10,.03),(.095,.09),(.055,.125),(.05,.13),(.012,.14),(.012,.155),(0,.16)],BLUE,22,at=k); p.tube([(k[0]-.07,k[1]+.05,k[2]+.02),(k[0]-.125,k[1]+.085,k[2]+.04),(k[0]-.145,k[1]+.12,k[2]+.045)],[.018,.012,.009],BLUE,9); p.tube([(k[0]-.03,k[1]+.12,k[2]-.07),(k[0]-.03,k[1]+.21,k[2]-.05),(k[0]-.03,k[1]+.21,k[2]+.05),(k[0]-.03,k[1]+.12,k[2]+.07)],.006,IRON,7); still(p,'kettle')
# firewood in a box beside it
p=Part(); wx0,wx1,wz0,wz1=1.62,2.2,-1.10,-.55
for a in ((wx0,wx1,0,.26,wz0,wz0+.018),(wx0,wx1,0,.26,wz1-.018,wz1),(wx0,wx0+.018,0,.26,wz0,wz1),(wx1-.018,wx1,0,.26,wz0,wz1),(wx0,wx1,0,.018,wz0,wz1)): p.box(*a,PINE,b=.004)
for j in range(4):
    for i in range(5-j%2): zz=wz0+.075+i*.10+(j%2)*.05; r=R.uniform(.034,.045); yy=.06+j*.073; p.tube([(wx0+.05+R.uniform(0,.03),yy,zz),(wx1-.05-R.uniform(0,.03),yy+R.uniform(-.006,.006),zz+R.uniform(-.01,.01))],[r,r*.94],BARK,8)
still(p,'wood_box')
# table under the lamp: what a man has about him who has been here for weeks. The place of the letters (-1.7, -1.3) stays free
p=Part(); tx0,tx1,tz0,tz1=-2.12,-1.32,-1.95,-.85
for i in range(4): p.box(tx0+.2*i+.0015,tx0+.2*(i+1)-.0015,.71,.74-R.uniform(0,.0015),tz0,tz1,PINE,b=.004,grain='z')
for a in (tx0+.05,tx1-.05):
    for b in (tz0+.07,tz1-.07): p.box(a-.03,a+.03,0,.71,b-.03,b+.03,OLD,b=.006,grain='y')
for a in (tx0+.05,tx1-.05): p.box(a-.012,a+.012,.61,.71,tz0+.09,tz1-.09,OLD,b=.004)
for b in (tz0+.07,tz1-.07): p.box(tx0+.07,tx1-.07,.61,.71,b-.012,b+.012,OLD,b=.004)
still(p,'hut_table')
p=Part(); y=.74
def cup(x,z,m,h=.075,r=.038): p.lathe([(0,0),(r*.92,0),(r,h),(r*.92,h),(r*.86,.006),(0,.006)],m,16,at=(x,y,z)); p.tube([(x+r,y+h*.8,z),(x+r+.022,y+h*.72,z),(x+r+.022,y+h*.35,z),(x+r*.96,y+h*.22,z)],.0045,m,6,caps=False)
cup(-1.50,-1.60,ENAM); cup(-1.95,-1.72,TIN,.085,.042); p.lathe([(0,0),(.07,0),(.105,.012),(.11,.018),(.068,.008),(0,.007)],ENAM,22,at=(-1.52,y,-1.80))
p.lathe([(0,0),(.05,.004),(.075,.03),(.07,.062),(.04,.08),(0,.084)],CRUMB,16,at=(-1.53,y+.008,-1.81)); p.box(-1.40,-1.385,y,y+.004,-1.93,-1.70,TIN,b=.001); p.box(-1.404,-1.381,y,y+.016,-1.70,-1.60,OLD,b=.005)
p.lathe([(0,0),(.012,0),(.014,.06),(.022,.07),(.024,.10),(0,.108)],LINEN,10,at=(-1.94,y+.085,-1.715)); p.box(-2.10,-2.09,y+.10,y+.27,-1.22,-1.04,TIN,b=.002); p.box(-2.105,-2.10,y,y+.285,-1.235,-1.025,OLD,b=.003)
p.box(-2.06,-1.93,y,y+.022,-1.58,-1.40,LEATH,b=.004); p.box(-2.055,-1.927,y+.003,y+.019,-1.576,-1.396,PAPER,b=.001); p.tube([(-1.50,y+.004,-1.12),(-1.50,y+.004,-.98)],.0036,OLD,6)
still(p,'table_things',hard='each')
# bracket and brass font under the lamp's glass (-2.12, .1); the glass itself belongs to the scene
p=Part(); lx,lz=-2.12,.10; p.box(-X,-X+.018,1.36,1.80,lz-.055,lz+.055,OLD,b=.004,grain='y'); p.box(-X+.018,lx+.075,1.400,1.418,lz-.055,lz+.055,OLD,b=.004); p.tube([(-X+.015,1.37,lz),(lx-.04,1.40,lz)],.008,IRON,7)
p.lathe([(0,0),(.055,0),(.058,.01),(.03,.022),(.055,.045),(.066,.07),(.05,.095),(.025,.105),(.025,.118),(0,.118)],BRASS,24,at=(lx,1.418,lz)); p.lathe([(0,0),(.075,.004),(.082,.012),(0,.010)],TIN,22,at=(-X+.018,1.68,lz),rot=[[0,1,0],[-1,0,0],[0,0,1]]); still(p,'lamp_bracket',hard=[(-X,lx+.075,1.36,1.54,lz-.08,lz+.08)])
# hooks: his great coat on the west wall south of the lamp, his cap, a satchel
p=Part(); p.box(-X,-X+.022,1.72,1.80,-.75,-.12,OLD,b=.004); [p.tube([(-X+.02,1.765,q),(-X+.065,1.752,q),(-X+.08,1.775,q)],.0055,IRON,7) for q in (-.65,-.44,-.22)]
def coat(u,v):  # u across, v from collar to hem
    t=(v+1)/2; w=.13+.13*min(1,t*4)**.6+.05*t; d=.055+.055*math.sin(math.pi*min(1,t*1.2+.1))+.03*t; a=u*math.pi/2; return (-X+.012+d*math.cos(a)*(1+.18*math.sin(u*9+t*2)*t),1.77-.98*t-.03*abs(u)*(1-t),-.50+w*math.sin(a)+.012*math.sin(t*6))
grid(p,lambda u,v:coat(u,v),26,22,COAT,sz=.3,flip=True)
for s in (-1,1): p.tube([(-X+.05,1.66,-.50+s*.20),(-X+.075,1.45,-.50+s*.255),(-X+.08,1.22,-.50+s*.262),(-X+.085,1.06,-.50+s*.25)],[.055,.06,.055,.052],COAT,11)
p.tube([(-X+.06,1.76,-.22),(-X+.045,1.5,-.17),(-X+.05,1.30,-.13)],.005,LEATH,6); p.tube([(-X+.06,1.76,-.22),(-X+.045,1.5,-.26),(-X+.05,1.30,-.30)],.005,LEATH,6); p.box(-X+.012,-X+.085,1.08,1.31,-.31,-.12,LEATH,b=.018); p.box(-X+.08,-X+.094,1.17,1.31,-.305,-.125,LEATH,b=.006)
still(p,'coat_hooks',hard='each')
# his boots by the door, a bucket, a washing bowl on a crate, a rolled blanket on the box where he sleeps
model('rubber_boots','boots',(-1.95,0,-2.55),size=(.34,.34,.34),turn=.5,tris=1600); model('wooden_bucket_01','bucket',(.95,0,-2.55),size=(.34,.34,.34),turn=.4,tris=1500)
p=Part(); bx0,bx1,z0,z1=-2.28,-1.62,1.98,2.76
for y in (.02,.14,.26):
    p.box(bx0,bx1,y,y+.10,z0,z0+.018,PINE,b=.004); p.box(bx1-.018,bx1,y,y+.10,z0+.019,z1,PINE,b=.004)
p.box(bx0+.02,bx1-.02,.02,.36,z0+.02,z1,NIGHT,b=0); p.box(bx0,bx1,.365,.39,z0,z1,PINE,b=.004); [p.box(bx1-.06,bx1-.02,0,.365,a,a+.04,OLD,b=.003) for a in (z0+.02,z1-.05)]; still(p,'his_box')
p=Part(); n=60; pr=[]
for s in (0,1): p.tube([(bx0+.10,.39+.105,2.12),(bx1-.10,.39+.105,2.12)] if s==0 else [(bx0+.07,.39+.055,2.36),(bx1-.12,.39+.055,2.38)],.105 if s==0 else .055,GREYW if s==0 else TICK,18)
for q in (bx0+.22,bx1-.22): p.tube([(q,.495+.108*math.cos(a),2.12+.108*math.sin(a)) for a in np.linspace(0,2*math.pi,19)],.005,LEATH,5,caps=False)
p.box(bx0+.10,bx0+.24,.39,.425,2.55,2.72,LEATH,b=.005); p.box(bx0+.103,bx0+.243,.393,.422,2.553,2.717,PAPER,b=.001); still(p,'his_roll',hard='each')
# the stool in the corner: basin and cloth for her forehead. Its box stays .46 x .62 x .40
p=Part(); qx,qz=1.62,1.55; p.box(qx-.23,qx+.23,.47,.50,qz-.2,qz+.2,OLD,b=.006)
for a in (-.19,.19):
    for b in (-.16,.16): p.box(qx+a-.02,qx+a+.02,0,.47,qz+b-.02,qz+b+.02,OLD,b=.005,grain='y')
p.box(qx-.19,qx+.19,.16,.185,qz-.16,qz+.16,OLD,b=.004); p.lathe([(0,0),(.09,0),(.155,.085),(.165,.09),(.15,.08),(.085,.010),(0,.010)],ENAM,26,at=(qx-.02,.50,qz)); p.lathe([(0,.055),(.128,.055)],M('steel',(.12,.13,.13)),24,at=(qx-.02,.50,qz)); grid(p,lambda u,v:(qx+.13+u*.06,.594-.075*max(0,u)**2+.004*math.sin(v*9),qz+v*.09),8,8,LINEN); still(p,'stool',hard=[(qx-.23,qx+.23,0,.6,qz-.2,qz+.2)])
# strokes for the days, cut into the boards over his chair; a picture nobody else would hang up
p=Part()
for i in range(23): g=i//5; o=i%5; za=.62+g*.13+(o*.018 if o<4 else .027); p.box(-X-.001,-X+.0015,1.42 if o<4 else 1.455,1.50 if o<4 else 1.461,za-(.002 if o<4 else .038),za+(.002 if o<4 else .038),PINE,b=0)
p.box(-X+.001,-X+.004,1.56,1.76,.72,.88,PAPER,b=0); p.ball((-X+.006,1.75,.80),.005,IRON,6); still(p,'day_marks',hard=False)
# wool round her feet: a rag rug beside the bed
p=Part(); p.box(-.62,.62,.001,.010,-.42,.42,GREYW,b=.004); [p.box(-.62,.62,.002,.0115,a,a+.09,m,b=.003) for a,m in ((-.36,PATCH),(-.12,QUILT),(.12,PATCH),(.30,QUILT))]; still(p,'rug',hard=False)
lamp(-2.0,1.62,.1,46,(1,.62,.30)); lamp(1.45,.42,-1.28,10,(1,.34,.09)); sky(.02,(.45,.6,1))
finish()
