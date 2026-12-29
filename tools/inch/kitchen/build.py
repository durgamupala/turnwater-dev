# the kitchen, from the shared list (list.json) and the free scans. build.py WORK OUT.blend
import sys,os,json,math,numpy as np
sys.path.insert(0,os.path.dirname(__file__)); import bpy; from shapes import *; import mathutils
W,OUT=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2]); L=json.load(open(W+'/list.json')); T={t['id']:t for t in L['kitchen']}; f=.3; X0,X1,Z0,Z1=L['K']['room']; TOP=f+2.75; t=.25
bpy.ops.wm.read_factory_settings(use_empty=True)
ph=lambda n,nr='nor':dict(col=f'{W}/ph/tex/{n}_col.jpg',nor=f'{W}/ph/tex/{n}_nor.jpg',arm=f'{W}/ph/tex/{n}_arm.jpg')
md=lambda n,**k:dict(col=f'{W}/made/{n}_col.png',nor=f'{W}/made/{n}_nor.png',arm=f'{W}/made/{n}_arm.png',**k)
MAT.update({
 'floor':dict(dict(ph('wood_floor_worn'),col=f'{W}/made/floorscrub_col.png'),size=2.2,grain='u',tint=(.92,.92,.95)),'plaster':dict(ph('plastered_wall'),size=1.7,grain='u',tint=(1.22,1.17,1.05)),
 'ceiling':dict(ph('wood_planks'),size=1.6,grain='u',tint=(1.45,1.45,1.45)),'beam':dict(ph('rough_wood'),size=1.1,grain='v',tint=(.52,.42,.33)),'oak':dict(dict(ph('coated_pine'),col=f'{W}/made/pine_col.png'),size=1.1,grain='u',tint=(1,1,1)),'dark':dict(dict(ph('coated_pine'),col=f'{W}/made/pine_col.png'),size=.7,grain='u',tint=(.30,.21,.155)),'pinepeg':dict(tint=(.52,.40,.26),rough=.8),'plank':dict(ph('rough_wood'),size=.9,grain='v',tint=(1.1,1,.88)),
 'stone':dict(ph('plastered_wall'),size=.9,grain='u',tint=(.55,.53,.50)),'sage':md('sage',size=.7,grain='v'),'cream':md('cream',size=.7,grain='v'),'blue':md('blue',size=.7,grain='v'),
 'iron':md('iron',size=.4),'steel':md('steel',size=.3,metalmap=1),'brass':md('brass',size=.3,metalmap=1),'copper':md('brass',size=.3,metalmap=1),'grey_steel':md('grey_steel',size=.3,metalmap=1),
 'stoneware':md('stoneware',size=.3),'china':md('china',size=.3),'bowlblue':md('bowlblue',size=.3),'sinkglaze':md('sinkglaze',size=.6),'enamel':md('enamel',size=.35),'soot':md('soot',size=.4),'crumb':md('crumb',size=.17),'shell':md('shell',size=1,metalmap=1),
 'linen':dict(ph('rough_linen'),size=.35,grain='v',tint=(1.1,.98,.78)),'wool':dict(ph('poly_wool_herringbone'),size=.3,grain='v',tint=(1.5,1.6,1.62)),'ticking':dict(ph('rough_linen'),size=.35,grain='v',tint=(1.25,1.12,.92)),
 'glass':dict(tint=(.9,.95,.93),rough=.05),'dial':dict(tint=(.75,.62,.38),rough=.4),'grille':dict(ph('hessian_230'),size=.12,grain='v',tint=(.55,.48,.38)),'ember':dict(tint=(.05,.02,.01),emit=(1,.22,.03),power=6),'flame':dict(tint=(0,0,0),emit=(1,.62,.25),power=40),'bark':dict(ph('rough_wood'),size=.5,grain='v',tint=(.45,.36,.28)),'jet':dict(tint=(.01,.01,.01),rough=.9),
 'gingham':dict(ph('gingham_check'),size=.42,grain='v',tint=(.95,.93,.86)),
 'wax':dict(tint=(.8,.74,.58),rough=.5),
})
STILL={} 
def part(): return Part()
def still(p,id,**k): return p.make(id,lit=1,**k)
def loose(p,id,pivot,**k): return p.make(id,pivot,lit=0,**k)
# ---------- floor: boards along z, each its own
p=part(); x=X0; i=0
while x<X1-.01:
    w=min(.17+R.uniform(-.012,.012),X1-x); w=X1-x if X1-x-w<.08 else w; z=Z0
    while z<Z1-.01:
        l=R.uniform(1.6,3.2); z2=Z1 if Z1-z-l<.6 else z+l; p.box(x+.0012,x+w-.0012,f-.03,f,z+.0008,z2-.0008,'floor',b=.0022,grain='z'); z=z2
    x+=w
p.box(X0-t,X1+t,0,f-.03,Z0-t,Z1+t,'jet',b=0)
still(p,'kitchen_floor')
# ---------- walls. Boards up to .95, plaster above, both on the line of the list
def boards(p,a,b,y0,y1,plane,axis,sign,mat='sage',w=.115,th=.02):
    n=max(1,round((b-a)/w)); s=(b-a)/n
    for k in range(n):
        q0,q1=a+k*s+.0008,a+(k+1)*s-.0008
        if axis=='x': p.box(min(plane,plane+sign*th),max(plane,plane+sign*th),y0,y1,q0,q1,mat,b=.004,grain='y')
        else: p.box(q0,q1,y0,y1,min(plane,plane+sign*th),max(plane,plane+sign*th),mat,b=.004,grain='y')
def slab(p,x0,x1,y0,y1,z0,z1,mat='plaster'): p.box(x0,x1,y0,y1,z0,z1,mat,b=0,grain='x' if x1-x0>z1-z0 else 'z')
D=.95; d=L['K']['door']; w=L['K']['window']; dx0,dx1=d['x']-d['w']/2,d['x']+d['w']/2; wx0,wx1=w['x']-w['w']/2,w['x']+w['w']/2; wy0,wy1=f+w['y0'],f+w['y1']
def rail(p,x0,x1,z0,z1): 
    p.box(x0,x1,f+D-.02,f+D+.018,z0,z1,'sage',b=.005); p.box(x0,x1,f,f+.11,z0,z1,'sage',b=.004)
p=part(); slab(p,X0-t,X0,f+D,TOP,Z0,Z1); slab(p,X0-t,X0-.02,f,f+D,Z0,Z1); boards(p,Z0,Z1,f,f+D,X0,'x',-1); rail(p,X0,X0+.014,Z0,Z1); still(p,'wall_west')
p=part(); slab(p,X1,X1+t,f+D,TOP,Z0,Z1); slab(p,X1+.02,X1+t,f,f+D,Z0,Z1); boards(p,Z0,Z1,f,f+D,X1,'x',1); rail(p,X1-.014,X1,Z0,Z1); still(p,'wall_east')
for id,a,b in(('wall_door_left',X0,dx0),('wall_door_right',dx1,X1)):
    p=part(); slab(p,a,b,f+D,TOP,Z0-t,Z0); slab(p,a,b,f,f+D,Z0-t,Z0-.02); boards(p,a,b,f,f+D,Z0,'z',-1); rail(p,a,b if a==X0 else b,Z0,Z0+.014); still(p,id)
p=part(); slab(p,dx0,dx1,f+d['h'],TOP,Z0-t,Z0); still(p,'wall_over_door')
for id,a,b in(('wall_window_left',X0,wx0),('wall_window_right',wx1,X1)):
    p=part(); slab(p,a,b,f+D,TOP,Z1,Z1+t); slab(p,a,b,f,f+D,Z1+.02,Z1+t); boards(p,a,b,f,f+D,Z1,'z',1); rail(p,a,b,Z1-.014,Z1); still(p,id)
p=part(); slab(p,wx0,wx1,f,wy0-.03,Z1+.02,Z1+t); boards(p,wx0,wx1,f,f+D,Z1,'z',1); p.box(wx0,wx1,f,f+.11,Z1-.014,Z1,'sage',b=.004); p.box(wx0,wx1,wy0-.03,wy0,Z1-.0,Z1+t+.03,'oak',b=.004); still(p,'wall_under_window')
p=part(); slab(p,wx0,wx1,wy1,TOP,Z1,Z1+t); still(p,'wall_over_window')
# ceiling: boards along x over beams along x
p=part(); z=Z0-0
while z<Z1-.01: s=min(.19,Z1-z); p.box(X0,X1,TOP,TOP+.025,z+.001,z+s-.001,'ceiling',b=.003,grain='x'); z+=s
p.box(X0-t,X1+t,TOP+.025,TOP+.2,Z0-t,Z1+t,'jet',b=0); still(p,'kitchen_ceiling')
for k in range(4): b=T[f'beam{k+1}']; p=part(); p.box(X0,X1,b['y'],TOP,b['z']-.075,b['z']+.075,'beam',b=.012,grain='x'); still(p,b['id'])
# ---------- window frame: three panes wide, two high
zg=w['z']; BX=[wx0+.05,wx0+.05+(1.4-.05)/3-.0,0,0]; pw=(w['w']-.05*2-.028*2)/3; YB=f+1.42
p=part(); a=.0225
for x0,x1 in((wx0,wx0+.05),(wx1-.05,wx1)): p.box(x0,x1,wy0,wy1,zg-a,zg+a,'cream',b=.006)
for y0,y1 in((wy0,wy0+.05),(wy1-.05,wy1)): p.box(wx0+.05,wx1-.05,y0,y1,zg-a,zg+a,'cream',b=.006)
PX=[]
for k in range(3):
    x0=wx0+.05+k*(pw+.028); PX.append((x0,x0+pw))
    if k<2: p.box(x0+pw,x0+pw+.028,wy0+.05,wy1-.05,zg-.017,zg+.017,'cream',b=.006)
for x0,x1 in PX: p.box(x0,x1,YB-.014,YB+.014,zg-.015,zg+.015,'cream',b=.005)
still(p,'window_bars'); json.dump(dict(px=PX,rows=[(wy0+.05,YB-.014),(YB+.014,wy1-.05)],z=zg),open(W+'/panes.json','w'))
# plank over it in S4: four boards, nailed
b=T['window_plank']; p=part(); y=b['y']; hs=[.33,.31,.34,b['size'][1]-.98-.018]
for k,h in enumerate(hs): e=R.uniform(0,.05); p.box(b['x']-b['size'][0]/2+e,b['x']+b['size'][0]/2-R.uniform(0,.05),y,y+h,Z1-.03,Z1-.004,'plank',b=.003,grain='x'); [p.lathe([(0,0),(.006,0),(.005,-.003),(0,-.004)],'iron',10,at=(xx,yy,Z1-.03),rot=[[1,0,0],[0,0,1],[0,1,0]]) for xx in(wx0-.04,wx1+.04) for yy in(y+.06,y+h-.06)]; y+=h+.006
loose(p,'window_plank',(b['x'],b['y'],Z1-.015))
# curtain rod
b=T['curtain_rod']; p=part(); p.tube([(b['x']-.96,b['y']+.015,b['z']),(b['x']+.96,b['y']+.015,b['z'])],.011,'brass',12); [p.ball((b['x']+s*.965,b['y']+.015,b['z']),.015,'brass',12) for s in(-1,1)]; [p.tube([(b['x']+s*.9,b['y']+.015,b['z']),(b['x']+s*.9,b['y']+.015,Z1)],.006,'brass',8) for s in(-1,1)]; still(p,'curtain_rod')
# ---------- front door: frame, five boards, ledges, latch. Hinge at the west side
p=part(); [p.box(x0,x1,f,f+d['h'],7.40,7.5,'blue',b=.005) for x0,x1 in((dx0-.0,dx0+.035),(dx1-.035,dx1))]; p.box(dx0,dx1,f+d['h']-.035,f+d['h'],7.40,7.5,'blue',b=.005); p.box(dx0,dx1,f-.0,f+.012,7.40,7.65,'stone',b=.004); still(p,'door_frame')
p=part(); n=6; s=(d['w']-.004)/n; zc=d['z']; [p.box(dx0+.002+k*s+.0008,dx0+.002+(k+1)*s-.0008,f+.014,f+d['h']-.003,zc-.025,zc+.003,'blue',b=.004,grain='y') for k in range(n)]
p.box(dx0+.004,dx1-.004,f+.016,f+d['h']-.005,zc-.014,zc-.008,'blue',b=0,grain='y')
[p.box(dx0+.03,dx1-.03,f+y,f+y+.13,zc+.003,zc+.022,'blue',b=.004,grain='x') for y in(.2,.98,1.74)]
for y in(.265,1.805):
    p.box(dx0+.004,dx0+.62,f+y-.02,f+y+.02,zc+.022,zc+.0255,'iron',b=.001,grain='x'); p.tube([(dx0+.006,f+y-.05,zc+.026),(dx0+.006,f+y+.05,zc+.026)],.008,'iron',10); [p.ball((dx0+q,f+y,zc+.0255),.007,'iron',8) for q in(.08,.25,.42,.58)]
p.box(dx1-.13,dx1-.07,f+.93,f+1.17,zc+.022,zc+.026,'iron',b=.001); p.tube([(dx1-.1,f+1.09,zc+.02),(dx1-.1,f+1.09,zc+.055)],.007,'brass',10); p.lathe([(0,-.018),(.017,-.015),(.026,-.004),(.027,.003),(.019,.013),(0,.017)],'brass',18,at=(dx1-.1,f+1.09,zc+.068),rot=[[1,0,0],[0,0,1],[0,1,0]]); p.tube([(dx1-.1,f+1.09,zc-.02),(dx1-.1,f+1.09,zc-.05)],.007,'brass',10); p.ball((dx1-.1,f+1.09,zc-.06),.024,'brass',16)
loose(p,'front_door',(dx0,f,zc))
b=T['doorstep']; p=part(); p.box(b['x']-.7,b['x']+.7,0,.17,b['z']-.35,b['z']+.35,'stone',b=.015); still(p,'doorstep')
# ---------- table
b=T['table']; x,z=b['x'],b['z']; a,c=.4,.75; p=part(); y1=f+.75; n=5; s=.8/n
[p.box(x-a+k*s+.0006,x-a+(k+1)*s-.0006,y1-.032,y1,z-c,z+c,'oak',b=.0035,grain='z') for k in range(n)]
[p.box(x-a+.07,x+a-.07,y1-.115,y1-.032,z+q-.011,z+q+.011,'oak',b=.003) for q in(-c+.075,c-.075)]; [p.box(x+q-.011,x+q+.011,y1-.115,y1-.032,z-c+.1,z+c-.1,'oak',b=.003,grain='z') for q in(-a+.055,a-.055)]
[p.box(x+sx*(a-.065)-.034,x+sx*(a-.065)+.034,f,y1-.032,z+sz*(c-.075)-.034,z+sz*(c-.075)+.034,'oak',b=.006,grain='y',taper=.32) for sx in(-1,1) for sz in(-1,1)]; still(p,'table')
for id in('bench_west','bench_east'):
    b=T[id]; x,z=b['x'],b['z']; p=part(); p.box(x-.15,x+.15,f+.415,f+.45,z-.65,z+.65,'oak',b=.006,grain='z')
    for q in(-.48,.48): p.box(x-.12,x+.12,f+.0,f+.415,z+q-.016,z+q+.016,'oak',b=.004,grain='y')
    p.box(x-.016,x+.016,f+.2,f+.29,z-.464,z+.464,'oak',b=.004,grain='z'); still(p,id)
# ---------- stove: a small iron range
b=T['stove']; z0,z1=8.6,9.4; p=part(); I='iron'; F=11.44
p.box(10.8,11.5,f+.812,f+.85,z0,z1,I,b=.006); p.box(10.83,F-.0,f+.785,f+.812,z0+.02,z1-.02,I,b=.004)
p.box(10.84,10.86,f+.12,f+.785,z0+.03,z1-.03,I,b=.002); [p.box(10.86,F,f+.12,f+.785,q,q+.02,I,b=.002) for q in(z0+.03,z1-.05)]; p.box(10.86,F,f+.12,f+.14,z0+.05,z1-.05,I,b=.002)
zf0,zf1,yf0,yf1=z0+.075,z0+.315,f+.50,f+.715; zo0,zo1,yo0,yo1=z0+.365,z1-.075,f+.26,f+.715   # fire door, oven door
def front(y0,y1,a,b): p.box(F-.016,F,y0,y1,a,b,I,b=.002)
front(f+.12,yo0,z0+.05,z1-.05); front(yf1,f+.785,z0+.05,z1-.05); front(yo0,yf1,z0+.05,zf0); front(yo0,yf1,zf1,zo0); front(yo0,yf1,zo1,z1-.05); front(yo0,yf0,zf0,zf1)
p.box(10.86,F-.016,yf0-.03,yf0-.012,z0+.05,zf1+.02,'soot',b=.001); p.box(10.86,F-.016,f+.14,f+.775,zf1+.02,zf1+.035,'soot',b=.001); p.box(10.861,10.866,yf0,f+.78,z0+.05,zf1+.02,'soot',b=0); p.box(10.86,F-.016,yf1+.02,yf1+.03,z0+.05,zf1+.02,'soot',b=0)
[p.box(10.88,F-.018,f+yy,f+yy+.006,zf1+.036,z1-.052,I,b=.001) for yy in(.27,.48)]
for sx in(10.86,11.42):
    for sz in(z0+.07,z1-.07): p.tube([(sx,f+.13,sz),(sx+(.012 if sx>11 else -.012),f+.06,sz),(sx+(.02 if sx>11 else -.02),f+.012,sz)],[.024,.015,.02],I,10); p.lathe([(0,0),(.026,0),(.024,.012),(0,.014)],I,14,at=(sx+(.02 if sx>11 else -.02),f,sz))
for zz in(8.86,9.15):   # plates on top, level with it, a groove round them
    p.lathe([(.108,.8502),(.106,.8478),(.100,.8478),(.098,.8504),(0,.8506)],I,36,at=(11.26,f,zz)); p.lathe([(.055,.8508),(.053,.8494),(.049,.8494),(.047,.8508)],I,30,at=(11.26,f,zz))
p.tube([(11.478,f+.755,z0+.03),(11.478,f+.755,z1-.03)],.0085,'brass',12); [p.tube([(F,f+.755,q),(11.478,f+.755,q)],.006,'brass',8) for q in(z0+.06,z1-.06)]
p.box(F,F+.006,f+.16,f+.225,z0+.12,z1-.12,I,b=.002); [p.ball((F+.012,f+.192,q),.012,'brass',12) for q in(z0+.25,z1-.25)]
for k in range(7): q=R.uniform(zf0+.02,zf1-.02); p.lathe([(0,-.02),(.018,-.012),(.024,0),(.016,.013),(0,.019)],'ember' if k%2 else 'soot',9,at=(R.uniform(11.05,11.36),yf0+.002,q),wob=.2)
[p.box(10.90,11.40,f+y_,f+y_+.018,q,q+.006,I,b=.002) for q in(z0+.0245,z1-.0305) for y_ in(.17,.72)]; [p.box(x_,x_+.018,f+.188,f+.72,q,q+.006,I,b=.002) for q in(z0+.0245,z1-.0305) for x_ in(10.90,11.382)]
still(p,'stove')
def lids(id,z0,z1,y0,y1,h):   # hinge on one side, knob on the other
    q=part(); q.box(F+.0005,F+.0125,y0-.012,y1+.012,z0-.012,z1+.012,I,b=.003); q.box(F+.0125,F+.0155,y0+.03,y1-.03,z0+.03,z1-.03,I,b=.0015); q.box(F-.012,F,y0+.006,y1-.006,z0+.006,z1-.006,'soot',b=.002)
    k=z1-.028 if h==z0 else z0+.028; q.tube([(F+.012,(y0+y1)/2+.03,k),(F+.032,(y0+y1)/2+.03,k)],.005,'steel',8); q.ball((F+.04,(y0+y1)/2+.03,k),.0135,'brass',14)
    [q.tube([(F+.008,yy-.018,h),(F+.008,yy+.018,h)],.0075,I,8) for yy in(y0+.04,y1-.04)]; loose(q,id,(F+.008,(y0+y1)/2,h),semi=1)
lids('stove_door',zf0,zf1,yf0,yf1,zf0); lids('oven_door',zo0,zo1,yo0,yo1,zo1)
p=part(); 
for k in range(4): zz=zf0+.045+k*.05; p.tube([(11.02,yf0+.035+.03*(k%2),zz+R.uniform(-.02,.02)),(11.36,yf0+.035+.02*(k%2),zz+R.uniform(-.02,.02))],[.021,.019],'bark',9)
still(p,'stove_logs')
b=T['stove_pipe']; p=part(); p.lathe([(.10,.85),(.098,.862),(.075,.868),(.072,.90),(.07,.90)],I,24,at=(10.9,f,9.0)); p.tube([(10.9,f+.86,9.0),(10.9,f+1.6,9.0)],.062,I,24); p.tube([(10.9,f+1.6,9.0),(10.9,TOP,9.0)],.0595,I,24); p.lathe([(.0625,-.02),(.066,-.018),(.066,.018),(.0625,.02)],I,24,at=(10.9,f+1.6,9.0)); p.lathe([(.07,0),(.07,-.006),(.063,-.012)],I,24,at=(10.9,TOP,9.0)); still(p,'stove_pipe')
# ---------- sink, its stand, the tap
p=part(); x0,x1,z0,z1=10.8,11.4,12.0,12.6; G='sinkglaze'; y0,y1=f+.64,f+.9; h=.04
p.box(x0,x1,y0,y0+.04,z0,z1,G,b=.01); [p.box(*q,G,b=.012) for q in((x0,x0+h,y0+.03,y1,z0,z1),(x1-h,x1,y0+.03,y1,z0,z1),(x0+.02,x1-.02,y0+.03,y1,z0,z0+h),(x0+.02,x1-.02,y0+.03,y1,z1-h,z1))]
p.lathe([(.032,.0412),(.03,.0425),(.022,.0408),(0,.0402)],'brass',20,at=(11.1,y0,12.3))
[p.box(a-.03,a+.03,f,y0,c-.03,c+.03,'cream',b=.005) for a in(x0+.045,x1-.045) for c in(z0+.045,z1-.045)]; [p.box(x0+.03,x1-.03,f+.565,y0,c-.012,c+.012,'cream',b=.003) for c in(z0+.045,z1-.045)]; [p.box(x0+.075,x1-.075,f+.18,f+.2,z0+.05+k*.1,z0+.14+k*.1,'cream',b=.003,grain='x') for k in range(5)]
still(p,'sink')
p=part(); p.tube([(10.8,f+1.13,12.3),(10.89,f+1.13,12.3)],.011,'brass',14); p.lathe([(0,0),(.026,0),(.024,.006),(.012,.01)],'brass',20,at=(10.8,f+1.13,12.3),rot=[[0,1,0],[-1,0,0],[0,0,1]]); p.lathe([(.0,-.02),(.015,-.018),(.017,0),(.015,.018),(.009,.024),(.009,.04),(0,.04)],'brass',18,at=(10.895,f+1.13,12.3)); 
a=np.linspace(0,1,14); p.tube([(10.895+.13*min(1,q*1.25),f+1.13+.012*math.sin(q*3.1)-(.055*max(0,(q-.72)/.28)**1.6),12.3) for q in a],[.0095]*13+[.0105],'brass',12); still(p,'tap')
p=part(); p.tube([(0,0,-.032),(0,0,.032)],.0055,'brass',10); p.tube([(-.032,0,0),(.032,0,0)],.0055,'brass',10); [p.ball(q,.0085,'brass',10) for q in((0,0,.033),(0,0,-.033),(.033,0,0),(-.033,0,0))]; p.lathe([(0,-.012),(.009,-.012),(.01,.006),(0,.01)],'brass',12); o=loose(p,'tap_cross',(0,0,0),semi=1); o.location=(10.895,-12.3,f+1.182)
# ---------- dresser: three drawers, two doors, shelf inside
b=T['dresser']; x0,x1,z0,z1=14.36,14.8,9.75,11.05; p=part(); S='cream'
p.box(x0,x1,f+.87,f+.9,z0,z1,'oak',b=.006,grain='z'); XF=x0+.03
[p.box(XF,x1,f+.06,f+.87,c,c+.022,S,b=.003,grain='y') for c in(z0+.02,z1-.042)]; p.box(x1-.012,x1,f+.06,f+.87,z0+.04,z1-.04,S,b=.002,grain='y'); [p.box(XF+.012,x1-.012,f+y,f+y+.018,z0+.042,z1-.042,S,b=.002,grain='z') for y in(.08,.35,.635)]; p.box(XF+.03,x1,f,f+.08,z0+.04,z1-.04,S,b=.003,grain='z')
fz=[z0+.02,z0+.02+.42,z0+.02+.84,z1-.02]; p.box(XF,XF+.02,f+.845,f+.87,z0+.04,z1-.04,S,b=.002,grain='z'); p.box(XF,XF+.02,f+.63,f+.66,z0+.04,z1-.04,S,b=.002,grain='z'); p.box(XF,XF+.02,f+.06,f+.1,z0+.04,z1-.04,S,b=.002,grain='z'); [p.box(XF,x1-.012,f+.645,f+.87,c-.012,c+.012,S,b=.002,grain='y') for c in fz[1:3]]; p.box(XF,XF+.02,f+.1,f+.63,(z0+z1)/2-.02,(z0+z1)/2+.02,S,b=.002,grain='y')
# crockery inside
for c,m,rr in((10.05,'stoneware',.1),(10.78,'china',.115)):
    for k in range(5): p.lathe([(0,.004),(rr*.55,.002),(rr*.6,.006),(rr*.96,.018),(rr,.0205),(rr*.97,.0215),(rr*.62,.011),(0,.009)],m,28,at=(14.6,f+.368+k*.0125,c))
p.lathe([(0,0),(.09,0),(.115,.05),(.12,.17),(.112,.2),(.105,.2),(.112,.17),(.107,.05),(0,.012)],'stoneware',28,at=(14.62,f+.098,10.1)); p.lathe([(0,0),(.12,0),(.15,.06),(.157,.12),(.15,.121),(.142,.06),(0,.015)],'copper',28,at=(14.6,f+.098,10.72))
still(p,'dresser')
def pull(q,x,y,z): q.lathe([(0,.026),(.012,.024),(.0155,.016),(.012,.008),(.0065,.004),(.0065,0)],'brass',14,at=(x,y,z),rot=[[0,-1,0],[1,0,0],[0,0,1]])
for k in range(3):
    a,c=fz[k]+(.024 if k==0 else .015),fz[k+1]-(.024 if k==2 else .015); q=part(); y0,y1=f+.663,f+.842; q.box(XF-.002,XF+.018,y0,y1,a,c,S,b=.004,grain='z'); [q.box(XF+.018,XF+.34,y0+.01,y1-.05,e,e+.01,'oak',b=.001,grain='x') for e in(a+.006,c-.016)]; q.box(XF+.33,XF+.34,y0+.01,y1-.05,a+.016,c-.016,'oak',b=.001); q.box(XF+.018,XF+.33,y0+.01,y0+.017,a+.016,c-.016,'oak',b=0,grain='z'); pull(q,XF-.002,(y0+y1)/2,(a+c)/2)
    yb=y0+.0175
    if k==0:   # forks, spoons, knives
        for j in range(9): zz=a+.05+j*.032; q.box(XF+.07,XF+.17,yb+.001,yb+.004,zz-.004,zz+.004,'steel',b=.001); q.box(XF+.17,XF+.25,yb+.001,yb+.003,zz-(.009 if j%3 else .006),zz+(.009 if j%3 else .006),'steel',b=.0012)
    if k==1: [q.box(XF+.05,XF+.27,yb+.001+j*.012,yb+.012+j*.012,a+.06+.004*j,c-.06-.003*j,'linen',b=.005) for j in range(4)]
    if k==2:   # string, candles, matches
        [q.tube([(XF+.06+j*.028,yb+.0125,a+.05),(XF+.06+j*.028,yb+.0125,a+.22)],.011,'wax',12) for j in range(4)]; q.lathe([(0,0),(.03,.0),(.038,.02),(.038,.045),(.03,.06),(0,.06)],'linen',18,at=(XF+.26,yb,a+.12)); q.box(XF+.22,XF+.28,yb,yb+.018,a+.24,a+.28,'grille',b=.001)
    loose(q,f'drawer{k+1}',(XF,(y0+y1)/2,(a+c)/2),semi=1)
zm=(z0+z1)/2
for id,a,c,h in(('cupboard1',z0+.044,zm-.022,z0+.044),('cupboard2',zm+.022,z1-.044,z1-.044)):
    q=part(); y0,y1=f+.102,f+.628; q.box(XF-.002,XF+.016,y0,y1,a,a+.06,S,b=.003,grain='y'); q.box(XF-.002,XF+.016,y0,y1,c-.06,c,S,b=.003,grain='y'); [q.box(XF-.002,XF+.016,e,e+.06,a+.06,c-.06,S,b=.003,grain='z') for e in(y0,y1-.06)]; q.box(XF+.004,XF+.011,y0+.055,y1-.055,a+.055,c-.055,S,b=.001,grain='y'); pull(q,XF-.002,y1-.13,(c-.03) if h==a else (a+.03)); loose(q,id,(XF+.007,(y0+y1)/2,h),semi=1)
# plates on the wall
b=T['plate_shelf']; p=part(); y=b['y']; xw=14.8
[p.box(xw-.2,xw,y,y+.45,c,c+.018,S,b=.003,grain='y') for c in(9.75,11.032)]; [p.box(xw-.2,xw,y+q,y+q+.018,9.768,11.032,S,b=.003,grain='z') for q in(.0,.24,.432)]; [p.box(xw-.12,xw-.112,y+q+.018,y+q+.026,9.768,11.032,S,b=.001,grain='z') for q in(0,.24)]
[p.tube([(xw-.185,y+q,9.76),(xw-.185,y+q,11.04)],.005,S,8) for q in(.08,.32)]; p.box(xw-.008,xw,y+.018,y+.432,9.768,11.032,S,b=0,grain='y')
def plate(rr): return [(0,.004),(rr*.55,.002),(rr*.6,.006),(rr*.96,.018),(rr,.0205),(rr*.97,.0215),(rr*.62,.011),(0,.009)]
for q,ms,rr in((.018,('china','bowlblue','china','china','stoneware'),.103),(.258,('stoneware','china','bowlblue','china','china','china'),.082)):
    n=len(ms)
    for k,m in enumerate(ms):
        an=math.radians(76); ca,sa=math.cos(an),math.sin(an); zz=9.9+(1.0/(n-1))*k; p.lathe(plate(rr),m,32,at=(xw-.105,y+q+rr*sa+.004,zz),rot=[[ca,-sa,0],[sa,ca,0],[0,0,1]])
still(p,'plate_shelf')
# ---------- west shelf with jars
b=T['shelf_west']; p=part(); y=b['y']; p.box(10.8,10.98,y+.0,y+.022,9.95,11.25,'oak',b=.004,grain='z'); [p.box(10.8,10.95,y-.0,y+.001,c,c+.02,'oak') for c in()]
for zz,m,pr in((10.08,'stoneware',[(0,0),(.05,0),(.058,.01),(.06,.15),(.048,.172),(.044,.18),(.05,.186),(.05,.196),(0,.2)]),(10.24,'stoneware',[(0,0),(.042,0),(.048,.01),(.05,.11),(.04,.128),(.044,.136),(.042,.146),(0,.15)]),(10.62,'enamel',[(0,0),(.05,0),(.052,.005),(.052,.12),(.054,.125),(.054,.142),(.01,.152),(.008,.162),(.012,.17),(0,.174)]),(10.75,'enamel',[(0,0),(.044,0),(.046,.005),(.046,.1),(.048,.104),(.048,.12),(.01,.13),(.008,.138),(.011,.146),(0,.15)])): p.lathe(pr,m,28,at=(10.89,y+.022,zz))
still(p,'shelf_west')
# ---------- bed: posts, boards, mattress; pillow and blanket fall on it below
p=part(); x0,x1,z0,z1=13.2,14.8,7.7,8.6; O='dark'
[p.box(a,a+.05,f,f+h,c,c+.05,O,b=.008,grain='y') for a,h in((x0,.5),(x1-.05,.55)) for c in(z0,z1-.05)]; [p.box(x0+.05,x1-.05,f+.2,f+.31,c,c+.025,O,b=.004,grain='x') for c in(z0+.012,z1-.037)]; [p.box(a,a+.022,f+.22,f+h,z0+.05,z1-.05,O,b=.004,grain='z') for a,h in((x0+.014,.46),(x1-.036,.52))]; p.box(x0+.03,x1-.03,f+.26,f+.28,z0+.03,z1-.03,O,b=0)
still(p,'bed_frame')
# ---------- radio: a small wooden case, round at the top
p=part(); b=T['radio']; x,z,y=b['x'],b['z'],b['y']; n=24; hw,H_=.19,.25; prof=[(-hw,.012),(hw,.012),(hw,.10)]+[(hw*math.cos(a),.10+(H_-.10)*math.sin(a)) for a in np.linspace(0,np.pi,n)[1:-1]]+[(-hw,.10)]
def slabp(p,pr,xa,xb,mat,k=1.):
    m=len(pr); V=[(q,y+b_,z+a_*k) for q in(xa,xb) for a_,b_ in pr]; F=[list(range(m)),[m+i for i in range(m)][::-1]]+[[i,m+i,m+(i+1)%m,(i+1)%m] for i in range(m)]
    c=np.mean(V,0); G_=[]
    for q in F: P=np.array([V[i] for i in q]); N=np.cross(P[1]-P[0],P[2]-P[0]); G_.append(q if N@(P.mean(0)-c)>0 else q[::-1])
    sz=MAT[mat]['size'] if 'size' in MAT[mat] else 1; UV=[[((V[i][1]+(V[i][0] if len(q)==4 else 0))/sz,V[i][2]/sz) for i in q] for q in G_]; p.add(V,G_,UV,mat)
slabp(p,prof,x-.10,x+.115,'dark'); slabp(p,[(a*.93,(c-.13)*.93+.13) for a,c in prof],x-.108,x-.10,'dark'); slabp(p,[(.115*math.cos(a),.165+.062*math.sin(a)) for a in np.linspace(0,2*np.pi,25)[:-1]],x-.1095,x-.108,'grille'); p.box(x-.105,x+.11,y,y+.012,z-.2,z+.2,'dark',b=.004,grain='z'); p.box(x-.1095,x-.108,y+.066,y+.094,z-.055,z+.055,'dial',b=0); [p.box(x-.112,x-.108,y+q,y+q+.004,z-.06,z+.06,'brass',b=.001) for q in(.062,.094)]; [p.box(x-.112,x-.1085,y+.035+.0,y+.23,z+q-.004,z+q+.004,'dark',b=.0015) for q in()]
still(p,'radio')
for k,s in enumerate((-.105,.105)): q=part(); q.lathe([(0,.02),(.013,.02),(.0165,.016),(.0175,0)],'jet',20,at=(0,0,0),rot=[[0,-1,0],[1,0,0],[0,0,1]]); q.box(-.0215,-.0195,-.001,.014,-.001,.001,'brass',b=0); o=loose(q,f'radio_knob{k+1}',(0,0,0),semi=1); o.location=(x-.108,-(z+s),y+.055)
# ---------- lamp over the table, hangs from the beam. Its own zero is the hook
b=T['lamp']; y=b['y']; p=part(); at=(b['x'],0,b['z'])
p.lathe([(.030,y+.27),(.032,y+.262),(.06,y+.235),(.10,y+.19),(.128,y+.15),(.13,y+.146),(.1285,y+.1455),(.099,y+.186),(.058,y+.231),(.028,y+.258)],'enamel',40,at=at); p.lathe([(0,y),(.03,y),(.040,y+.008),(.042,y+.022),(.034,y+.036),(.018,y+.042),(.018,y+.050),(.027,y+.053),(.027,y+.062),(0,y+.064)],'brass',30,at=at)
for a in(0,math.pi): p.tube([(b['x']+.040*math.cos(a),y+.02,b['z']),(b['x']+.115*math.cos(a),y+.06,b['z']),(b['x']+.1225*math.cos(a),y+.10,b['z']),(b['x']+.1225*math.cos(a),y+.15,b['z']),(b['x']+.09*math.cos(a),y+.235,b['z']),(b['x']+.03*math.cos(a),y+.285,b['z']),(b['x'],y+.292,b['z'])],.0035,'brass',8)
hook=TOP-.0; p.tube([(b['x'],y+.29,b['z']),(b['x'],hook-.03,b['z'])],.0028,'iron',6); p.lathe([(0,-.03),(.012,-.03),(.02,-.008),(.022,0),(0,0)],'iron',14,at=(b['x'],hook,b['z'])); loose(p,'lamp',(b['x'],hook,b['z']))
p=part(); p.lathe([(.022,.062),(.031,.085),(.0345,.108),(.029,.135),(.0215,.165),(.02,.245)],'glass',24); o=loose(p,'lamp_glass',(0,0,0)); o.location=(b['x'],-b['z'],y)
p=part(); p.lathe([(0,.064),(.0095,.069),(.0125,.084),(.009,.106),(.003,.128),(0,.133)],'flame',12); o=loose(p,'lamp_flame',(0,0,0)); o.location=(b['x'],-b['z'],y)
# ---------- things in the hand. Their zero: the middle of the foot
def at0(p,id): b=T[id]; o=loose(p,id,(0,0,0)); o.location=(b['x'],-b['z'],b['y']); return o
p=part(); E='enamel'; p.lathe([(0,0),(.066,0),(.0735,.006),(.0745,.03),(.070,.075),(.055,.105),(.040,.118),(.0395,.122)],E,36); p.lathe([(.042,.119),(.041,.125),(.028,.135),(.010,.141),(.007,.143),(.007,.148),(.012,.153),(.010,.161),(0,.163)],E,30); a=np.linspace(0,1,12); p.tube([(.062+.046*q+.0,.045+.075*q**1.5,0) for q in a],np.linspace(.0165,.0085,12),E,14,caps=False)
p.tube([(-.052*math.cos(q)*1.02+0,.102+.108*math.sin(q),0) if True else 0 for q in np.linspace(0,np.pi,18)],.0042,'iron',8); p.tube([(-.03+.06*q,.2085-.0*abs(q-.5),0) for q in np.linspace(0,1,6)],.0088,'oak',10); [p.ball((s*.053,.102,0),.0075,'iron',10) for s in(-1,1)]; at0(p,'kettle')
p=part(); p.lathe([(0,.003),(.030,.0),(.033,.003),(.0365,.03),(.0385,.075),(.0395,.088),(.0385,.0895),(.0370,.088),(.0350,.05),(.030,.010),(0,.008)],'bowlblue',36,wob=.004); at0(p,'cup')
for id,m in(('bowl1','stoneware'),('bowl2','bowlblue'),('bowl3','stoneware'),('bowl4','china')):
    p=part(); p.lathe([(0,.006),(.034,.006),(.035,0),(.040,0),(.041,.007),(.060,.022),(.075,.046),(.0795,.066),(.0795,.069),(.078,.07),(.0755,.067),(.071,.047),(.056,.025),(.034,.013),(0,.011)],m,40,wob=.005); at0(p,id)
p=part(); p.lathe([(0,.004),(.052,.003),(.054,0),(.058,0),(.06,.005),(.096,.0175),(.0995,.019),(.099,.02),(.095,.0195),(.06,.009),(0,.0075)],'china',44); at0(p,'plate')
p=part(); p.box(-.002+.0,.002,.0,.0225,-.14,.045,'steel',b=.0006,grain='z'); V=np.array(p.V); k=np.clip((-V[:,2]-.09)/.05,0,1); V[:,1]=V[:,1]*(1-.0)+k**2*.012*(V[:,1]<.011); p.V=V.tolist(); p.box(-.0075,.0075,.001,.023,.042,.14,'oak',b=.004,grain='z'); [p.ball((s*.0076,.012,q),.0028,'brass',8) for s in(-1,1) for q in(.065,.112)]
V=np.array(p.V); V=np.stack([V[:,1]-.0115,V[:,0]+.0075,V[:,2]],1); V[:,0]*=-1; p.V=V.tolist(); p.F=[q[::1] for q in p.F]; at0(p,'knife')
# shell: nose to -z (to you)
p=part(); q=[(0,0),(.046,0),(.050,.004),(.0505,.045),(.0545,.047),(.055,.05),(.055,.062),(.0545,.065),(.0505,.067),(.0505,.235)]+[(.0505*math.sqrt(max(0,1-(s)**2.0))*(1-.0*s),.235+.185*s) for s in np.linspace(.06,.93,14)]; q=[(r_,y_) for r_,y_ in q if y_<.39]; q+=[(.021,.392),(.021,.396),(.017,.398),(.012,.416),(.006,.42),(0,.42)]
p.lathe(q,'shell',48,uvk=(1,1),rot=[[1,0,0],[0,0,1],[0,-1,0]]); V=np.array(p.V); V[:,2]+=.21; p.V=V.tolist(); b=T['shell']; o=loose(p,'shell',(0,0,0)); o.location=(b['x'],-b['z'],b['y']+.055)
for i,q in enumerate(p.V): pass
b=T['kitchen_soup']; p=part(); p.lathe([(0,0),(.112,0),(.12,.008),(.122,.02),(.122,.175),(.126,.18),(.126,.186),(.121,.186),(.117,.18),(.117,.02),(0,.012)],'copper',40); p.lathe([(0,.142),(.1168,.142)],'crumb',30); [p.tube([(s*.121,.15,-.03),(s*.129,.152,-.02),(s*.13,.153,0),(s*.129,.152,.02),(s*.121,.15,.03)],.0045,'iron',8) for s in(-1,1)]; at0(p,'kitchen_soup')
exec(open(os.path.dirname(os.path.abspath(__file__))+'/scans.py').read())
exec(open(os.path.dirname(os.path.abspath(__file__))+'/clutter.py').read())
bpy.ops.wm.save_as_mainfile(filepath=OUT); print('objects',len(bpy.data.objects),'tris',sum(len(q.vertices)-2 for o in bpy.data.objects if o.type=='MESH' for q in o.data.polygons))
# which pictures each material wants, for pack.py
material('gingham')
tab={}
for m in bpy.data.materials:
    d=MAT.get(m.name)
    if d is not None: tab[m.name]={k:v for k,v in d.items() if k not in('size','grain')}
    elif m.name.startswith('scan'):
        q={}
        for n in (m.node_tree.nodes if m.node_tree else []):
            if n.type=='TEX_IMAGE' and n.image: p=bpy.path.abspath(n.image.filepath); q['nor' if '_nor' in p else 'arm' if('_arm' in p or '_rough' in p or '_metal' in p) else 'col']=os.path.abspath(p)
        if m.name=='scan_breads': q=dict(col=W+'/breads_col.png',nor=W+'/breads_nor.png',rough=.8)
        if m.name=='scan_cloths': q=dict(col=W+'/cloths_col.png',nor=W+'/cloths_nor.png',rough=.95)
        tab[m.name]=q
json.dump(tab,open(W+'/materials.json','w'),indent=1)
