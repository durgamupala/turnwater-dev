# where everything stands in both towns: map metres, x along Oven Street, z to the gorge. One list for the houses, the ground picture, the lamps and the check
import random,math
R=random.Random(11)
H=[]   # houses: x0,x1,z0,z1, front ('+z','-z','+x','-x'), eave, name, row (walls shared left/right)
def row(axis,a,b,front,d,face,lo,hi,town,gap=.0,skip=(),wmin=8,wmax=13):
    x=a
    while x<b-6:
        w=min(R.uniform(wmin,wmax),b-x)
        if b-x-w<6: w=b-x
        if not any(s0<x+w and x<s1 for s0,s1 in skip):
            z0,z1=(front-d,front) if face>0 else (front,front+d);e=R.uniform(lo,hi)
            H.append(dict(r=(x,x+w,z0,z1) if axis=='x' else (z0,z1,x,x+w),f=('+' if face>0 else '-')+('z' if axis=='x' else 'x'),e=e,town=town,free=gap>0))
        x+=w+(R.uniform(gap*.5,gap*1.5) if gap else 0)
def one(x0,x1,z0,z1,f,e,**k): H.append(dict(r=(x0,x1,z0,z1),f=f,e=e,town='b',free=False,**k))
F=6.7
for a,b,e in((-7,7.6,7.2),(22.6,32,8),(32,42,8.8),(42,51,7.6),(51,61,8.8),(61,73,7.6)): one(a,b,F,F+9.5,'-z',e)
for a,b,e in((-7,9.3,8),(16.3,27,7.6),(31.2,41,7.6),(41,51,8.8),(51,60.4,7.6),(64.4,73,8.8)): one(a,b,-F-9.5,-F,'+z',e)
one(9.3,16.3,-16.5,-6.7,'+z',6.2);one(15.3,20,7.4,16.4,'-z',4.2,home=1);one(8,10.35,7.4,16.4,'-z',4.2,home=1)
one(50,55,-25,-17,'+x',4.6);one(55,65,-55,-51,'+z',4)
# the other four streets of Belmar
row('x',-34,2,98,9.5,1,5.4,7.4,'b');row('x',31,118,98,9.5,1,5.6,8,'b')            # along the gorge
row('x',32,150,62,9,-1,5.4,7.6,'b',1.2)        # gardens behind them
row('x',34,140,48,9,1,5.2,7.4,'b',1.5);row('x',-34,-2,46,9,1,5,7,'b',3)
row('z',-15,42,-22,9.5,1,5,7,'b',1.8,skip=((-9,9),));row('z',-60,60,-62,9.5,1,5,7,'b',2.5,skip=((-9,9),));row('z',30,80,-49,9.5,-1,5.2,7.2,'b',2)
row('x',-34,48,-62,9.5,1,5.2,7.6,'b',1.6);
row('z',-50,-16,104,9.5,-1,5.6,8,'b',1.2);row('z',12,60,108,9.5,-1,5.6,8,'b',1.2,skip=((40,70),))
# Halden: the same builders, across the water
row('x',-30,210,162,9.5,-1,5.4,7.8,'h');row('x',-150,-52,162,9.5,-1,5.2,7.4,'h',5);row('x',-30,190,197,9.5,1,5.4,7.6,'h',5,skip=((70,96),))
row('x',-30,180,212,9.5,-1,5.4,7.8,'h',4,skip=((70,96),));row('x',-60,200,262,9.5,1,5,7.2,'h',6,skip=((70,96),))
CH=dict(nave=(78,104,-6,6),tower=(77,84,0,7.2),h=33.6);HCH=dict(nave=(74,94,246,258),tower=(80,86.5,232,238.5),h=29)
def hit(a,b,m=.02): return a[0]<b[1]-m and b[0]<a[1]-m and a[2]<b[3]-m and b[2]<a[3]-m
KEEP=[CH['nave'],CH['tower'],HCH['nave'],HCH['tower'],(10.55,15.05,7.4,12.9),(-10,-9,-20,20),(-44.5,-35.5,-140,330),(55,65,-43,-17),(10,50,-22,-19),(27,31.2,-19,-6.7),(60.4,64.4,-17,-6.7),(72,78,-6,6)]
out=[]
for h in H:   # the first one stays, a later one that would stand in it is left away
    if any(hit(h['r'],o['r']) for o in out) or any(hit(h['r'],k) for k in KEEP): continue
    out.append(h)
H=out
# streets: rects of stone, with a soft edge in the ground picture
STREETS=[(-9,73,-6.7,6.7),(-9,-60,-4,4),(72,104,-14,14),(-43,-37,-120,112),(-43,-37,148,330),(-60,150,99,111),(-34,150,51,59),(-34,104,-59,-53) ,(-34,100,-109,-103),(94,107,-60,98),(-190,230,150,161),(-190,230,199,210),(-60,200,272-8,272+8),(70,96,150,300),(27,31.2,-22,-6.7),(60.4,64.4,-17,-6.7),(10,50,-22,-19),(6,10,-55,-19),(55,65,-31,-17),(20,22.6,6.7,60),(22,30,59,99),(-9,-5,-60,60)]
L=[]   # lamps
for x in range(-150,240,9):
    if abs(x+40)>5:
        if x<160: L.append((x,110.2))
        L.append((x+4,150.2))
for x in range(4,72,14): L+= [(x,5.6),(x+7,-5.6)]
for x in range(-30,140,16): L.append((x,52));L.append((x,200.5)) if x>-30 else 0
for x in range(-180,-50,16): L+= [(x,200.5)]
for z in range(-110,100,17): L.append((-36.2,z))
for z in range(160,320,17): L.append((-36.2,z));L.append((71.5,z)) if z<300 else 0
for x in range(-28,46,15): L.append((x,-58.4))
for x in range(-50,200,17): L.append((x,271))
for z in range(-48,96,18): L.append((94.8,z))
L=[l for l in L if not any(h['r'][0]-.3<l[0]<h['r'][1]+.3 and h['r'][2]-.3<l[1]<h['r'][3]+.3 for h in H) and not any(k[0]-.3<l[0]<k[1]+.3 and k[2]-.3<l[1]<k[3]+.3 for k in KEEP[:4]+KEEP[4:6])]
T=[]   # trees: x,z,height
def free(x,z,m): return not any(h['r'][0]-m<x<h['r'][1]+m and h['r'][2]-m<z<h['r'][3]+m for h in H) and not any(k[0]-m<x<k[1]+m and k[2]-m<z<k[3]+m for k in KEEP) and not any(min(s[0],s[1])-1.2<x<max(s[0],s[1])+1.2 and s[2]-1.2<z<s[3]+1.2 for s in STREETS) and not 106<z<153 and all(math.hypot(x-l[0],z-l[1])>1.5 for l in L)
def sight(x,z):   # nothing grows between the kitchen window and the hill with the gun
    return z>12.9 and z<600 and abs(x-(12.4+(z-12.8)*.0378))<3.2+z*.022
n=0
while len(T)<230 and n<9000:
    n+=1;x,z=(R.uniform(-150,190),R.uniform(-145,108)) if R.random()<.55 else (R.uniform(-215,255),R.uniform(155,335))
    if free(x,z,2.6) and not sight(x,z) and all(math.hypot(x-t[0],z-t[1])>4.2 for t in T): T.append((x,z,R.uniform(4.5,8.5)))
if __name__=='__main__':
    print(len([h for h in H if h['town']=='b']),'houses Belmar',len([h for h in H if h['town']=='h']),'Halden',len(L),'lamps',len(T),'trees')
    from PIL import Image,ImageDraw
    k=2;I=Image.new('RGB',(500*k,500*k),'white');d=ImageDraw.Draw(I);q=lambda r:[(min(r[0],r[1])+230)*k,(r[2]+150)*k,(max(r[0],r[1])+230)*k,(r[3]+150)*k]
    for s in STREETS: d.rectangle(q(s),fill='#ccc')
    for h in H: d.rectangle(q(h['r']),fill='#a65',outline='black')
    for r in KEEP: d.rectangle(q(r),outline='blue')
    for x,z in L: d.ellipse(q((x-1,x+1,z-1,z+1)),fill='orange')
    for x,z,_ in T: d.ellipse(q((x-2,x+2,z-2,z+2)),fill='green')
    I.save('/home/user/w/town/plan.png')
