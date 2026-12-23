# your town: what was always there, and each prize at its three sizes, kept apart so the game can add them one by one
def bld(x,z,yaw,L_,floors,dep,wall,rf,shop,dorm,k,rise=None):
    g=MB();g.X=Matrix.Translation(W(x,0,z))@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation((-L_/2,dep/2,0));fh=2.9;bays=max(2,round(L_/2.4));door=min(1,bays-1);top=facade(g,L_,floors,fh,bays,wall,door,shop,k);roof(g,L_,top,dep,rise or dep*.42,rf,dorm)
    if shop:
        for b in(door-1,door+1):
            if 0<=b<bays: u=(b+.5)*L_/bays;w=2.3;[g.face([(u-w/2+w*i/8,.1,2.9),(u-w/2+w*(i+1)/8,.1,2.9),(u-w/2+w*(i+1)/8,1.45,2.25),(u-w/2+w*i/8,1.45,2.25)],'red2' if i%2 else 'cloth1') for i in range(8)]
    return g.done('bld',.012)
MA['red2']=plain('red2',(.42,.05,.03),.9)
T=trees();hills((.30,.52,.15),T,150,120,1.0)
RR=random.Random(11)
for i in range(17):
    a=.35+(i/16)*(PI-.7);d=25+(i%2)*9+RR.random()*3;x=math.cos(a)*d*.86;z=17+math.sin(a)*d*1.05
    if abs(x)<4: x=4.6 if x>=0 else -4.6
    cottage(x,z,6+RR.random()*2,5.2,2.7,(PI/2-a)*-1*.75,['white','wall0','white','wall2'][i%4],['roof0','thatch','roof2','thatch','roof1'][i%5],2.8,k=i)
cottage(7.6,7.2,5.2,4.4,2.6,.72,'white','roof2',2.4,k=3)
g=MB();n=24
for i in range(n):
    a=i*2*PI/n
    for r_ in range(3): g.box(W(math.cos(a+r_*.13)*1.0,.14+r_*.27,19.5+math.sin(a+r_*.13)*1.0),(.3,.27,.26),['stone','trim','stonew'][(i+r_)%3],Matrix.Rotation(-a-r_*.13,3,'Z'))
g.cyl(W(0,.45,19.5),W(0,.5,19.5),.9,.9,'dark',24)
for e in(-1,1): g.box(W(e*1.1,1.2,19.5),(.13,.13,2.4),'wood');g.face([W(-1.5,2.2,19.5+e*1.0),W(1.5,2.2,19.5+e*1.0),W(1.5,3.0,19.5),W(-1.5,3.0,19.5)][::e],'roof2',[(0,0),(3,0),(3,1.2),(0,1.2)][::e])
g.cyl(W(-1.2,1.75,19.5),W(1.2,1.75,19.5),.09,.09,'wood',10);g.done('well',.02);put(buck,.8,.85,19.0,.3)
for x,z,h,q in((11,26,7,0),(-11.5,25,7,2),(-11,6,5.5,0),(12.5,14,5,1),(7.5,33,7.5,2),(-7.5,34,7,0),(-13,16,5,1),(14,34,8,2)): plant(T[q],x,z,h)
if float(A.get('asp',.55))>1:
    RW=random.Random(5)
    for x,z,h,q in((-17,3,6.5,0),(-20,9,7.5,1),(-24,1,7,2),(-29,13,8,0),(-22,21,7,1),(-33,24,8.5,2),(-27,-6,6,1),(-38,6,8,0),(-41,17,8,1),(-31,33,8,0),(-39,36,8.5,2),(-47,28,8.5,1),(17,8,7,0),(20,16,7.5,2),(24,3,6.5,1),(28,12,8,2),(24,24,8,0),(33,21,8,1),(31,33,8.5,2),(18,-2,5.5,1),(-54,14,8,2),(-52,40,8.5,0)): plant(T[q],x,z,h)
    for i,(x,z,ya) in enumerate(((-33,42,-.6),(-42,46,-.7),(-26,50,-.4),(33,44,.6),(-50,36,-.8),(-35,14,-1.0))): cottage(x,z,6+RW.random()*2,5.2,2.7,ya,['white','wall0','wall2'][i%3],['thatch','roof0','roof1'][i%3],2.8,k=30+i)
    # a low field wall and two ploughed strips, so the side is country and not a lawn
    g=MB()
    for x0,z0,x1,z1 in((-16,-2,-46,-7),(-46,-7,-60,6),(-17,15,-30,17.5)):
        n=int(math.hypot(x1-x0,z1-z0)/.52)
        for i in range(n):
            t=i/n
            for r_ in range(3): g.box(W(x0+(x1-x0)*(t+r_%2*.5/n),.15+r_*.25,z0+(z1-z0)*t),(.5+RW.random()*.1,.42-r_*.06+RW.random()*.06,.25),['stone','trim','stonew'][(i*7+r_)%3],Matrix.Rotation(-math.atan2(z1-z0,x1-x0)+RW.uniform(-.06,.06),3,'Z'))
    g.done('wall',.03)
S_=[pick('shrub_02','shrub_02_'+q+'_LOD1') for q in 'bcd'];Tg=[pick('grass_medium_02','grass_medium_02_'+q) for q in 'cde']
for _ in range(9000 if float(A.get('asp',.55))<1 else 17000):
    x=R.uniform(-26,26) if float(A.get('asp',.55))<1 else R.uniform(-62,34);z=R.uniform(-24,60);d=math.hypot(x,z-15)
    if d<13.6 or(z>15 and abs(x)<3.4): continue
    t=R.random()<.05;plant(R.choice(S_ if t else Tg),x,z,R.uniform(.5,1.1) if t else R.uniform(.25,.55))
for i in range(14):
    a=PI*(-.02-.075*i) if 0 else i*2*PI/14+.2;x=math.cos(a)*12.9;z=15+math.sin(a)*12.9
    if z>6 and i%2: plant(R.choice(S_),x,z,R.uniform(.7,1.1))
for x,z,h in((9.6,12.6,.95),(-9.9,11.4,.95),(-10.2,12.5,.95)): put(bar,x,0,z,h,R.random()*6)
SETS={};base=set(bpy.data.objects)
def setof(n,f):
    a=set(sc.collection.objects);f();SETS[n]=[o for o in sc.collection.objects if o not in a]
def loaves(x,z,yaw,n):
    g=MB();c,s_=math.cos(yaw),math.sin(yaw);g.X=Matrix.Translation(W(x,0,z))@Matrix.Rotation(yaw,4,'Z');g.box((0,0,.82),(3,.9,.08),'pale');[g.box((a,b,.4),(.09,.09,.8),'wood') for a in(-1.4,1.4) for b in(-.36,.36)];g.done('tab',.01)
    m=bpy.data.materials.get('loaf') or plain('loaf',(.55,.28,.08),.6)
    for i in range(n):
        bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=.2);me=bpy.data.meshes.new('l');bm.to_mesh(me);bm.free();[setattr(f,'use_smooth',True) for f in me.polygons];me.materials.append(m);o=O.new('l',me);sc.collection.objects.link(o);q=Vector(((i%6)*.46-1.15,(i//6)*.4-.2,.95));o.location=g.X@q;o.scale=(1.05,.62,.6);o.rotation_euler=(0,0,yaw+R.uniform(-.4,.4)+1.2)
def bake_(lv):
    bld(5.9,18,.42,5.6+lv*.5,min(2,1+lv//2),5.4,'white','roof2' if lv<3 else 'roof0',True,[0,1,2][lv-1],1);g=MB();h=[6.6,9.2,10][lv-1];g.box(W(7.6,h/2,19.6),(1.1,1.1,h),'brick');g.box(W(7.6,h,19.6),(1.35,1.35,.25),'trim');g.done('ch',.02);loaves(3.9,13.6,.42,4+lv*4)
    if lv>1: put(bar,8.0,0,13.6,.95);put(cr,6.9,0,13.4,.7,.4)
def store(lv):
    bld(-5.9,18,-.42,6+lv*.5,min(2,1+lv//2),5.8,'brick','roof3',False,[0,1,2][lv-1],2)
    for i in range(4+lv*4): q=i%6;put([cr,cr2,bar][i%3],-2.7-q*.95,(i//6)*.72,14.2-q*.5,[.72,.72,.95][i%3] if i<6 else .66,R.uniform(-.2,.2))
    if lv>1: cart(-9.6,12.2,-.5)
def guns(lv):
    for i in range(lv):
        x=[0,3.6,-3.6][i];g=MB();n=22
        for a in range(n): b=a*2*PI/n;g.box(W(x+math.cos(b)*1.72,.16,5.5+math.sin(b)*1.72),(.36,.46,.36),['trim','stone'][a%2],Matrix.Rotation(-b,3,'Z'))
        g.cyl(W(x,0,5.5),W(x,.33,5.5),1.65,1.65,'stone',28);px=x-1.35;g.cyl(W(px,0,6.7),W(px,3.9,6.7),.06,.045,'pale',8);m=8
        for k in range(m): f=lambda t:.13*math.sin(t*5)*t;a,b=k/m,(k+1)/m;g.face([W(px-a*1.5,3.75-a*.1,6.7+f(a)),W(px-b*1.5,3.75-b*.1,6.7+f(b)),W(px-b*1.5,2.85-b*.1,6.7+f(b)),W(px-a*1.5,2.85-a*.1,6.7+f(a))],'cloth0')
        g.done('pad',.02)
def tower(lv):
    g=MB();h=7.+lv*1.3;cx,cz,w=0,28.5,3.7
    g.box(W(cx,h/2,cz),(w,w,h),'white' if lv<2 else 'stone')
    for e in(-1,1):
        for q in(-1,1): 
            for j in range(int(h/.55)): g.box(W(cx+e*w/2*.94,.28+j*.55,cz+q*w/2*.94),(.62 if j%2 else .42,.42 if j%2 else .62,.5),'trim')
    for y in(.25,h*.55,h): g.box(W(cx,y,cz),(w+.4,w+.4,.28),'trim')
    F=cz-w/2;g.box(W(cx,1.25,F),(1.3,.2,2.5),'paint1');g.box(W(cx,2.65,F-.05),(1.8,.3,.24),'trim');y=h-1.75;g.cyl(W(cx,y,F+.05),W(cx,y,F-.12),1.35,1.35,'trim',36);g.cyl(W(cx,y,F),W(cx,y,F-.17),1.14,1.14,'white' if lv<2 else 'cloth1',36)
    for i in range(12): a=i*PI/6;g.box(W(cx+math.sin(a)*.95,y+math.cos(a)*.95,F-.19),(.07,.04,.2 if i%3 else .3),'iron',Matrix.Rotation(a,3,'Y'))
    for a,l_,t in((.0,.85,.09),(-1.62,.6,.12)): g.box(W(cx-math.sin(a)*l_*.42,y+math.cos(a)*l_*.42,F-.21),(t,.04,l_),'iron',Matrix.Rotation(-a,3,'Y'))
    C=W(cx,h+.1,cz);r_=w/2+.35;c4=[C+Vector((a*r_,b*r_,0)) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))];top=C+Vector((0,0,3.9+lv*.3))
    for i in range(4): g.face([c4[i],c4[(i+1)%4],top],'roof3',[(0,0),(4,0),(2,4.6)])
    g.cyl(top-Vector((0,0,.2)),top+Vector((0,0,1.0)),.05,.03,'iron',8);g.done('tower',.02)
    for x in(-7.4,7.4):
        for i in range(min(3,lv+1)): put(lamp,x*(1-.0*i),0,[9.5,22.5,3][i],3.9,0)
for lv in(1,2,3):
    setof(f'save{lv}',lambda:bake_(lv));setof(f'wagons{lv}',lambda:store(lv));setof(f'gun{lv}',lambda:guns(lv));setof(f'night{lv}',lambda:tower(lv))
