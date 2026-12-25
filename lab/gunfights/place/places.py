# the other places. The covers, the wall and the balconies are the same everywhere: the rules know them
def pick(mod,name,mats=None):
    with bpy.data.libraries.load(f'{B}mo/{mod}/{mod}.blend') as (a,b): b.objects=[n for n in a.objects if n==name]
    o=b.objects[0]
    for i in bpy.data.images:
        if i.library is None and i.filepath.startswith('//'):
            q=os.path.join(f'{B}mo/{mod}',i.filepath[2:].replace('\\','/'))
            if os.path.exists(q): i.filepath=q
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.matrix_world=Matrix();bb=[Vector(c) for c in o.bound_box];return o,min(c.z for c in bb),max(c.z for c in bb)
def plant(t,x,z,h,y=0,yaw=None,sx=1):
    o,lo,hi=t;k=h/(hi-lo);n=O.new('pl',o.data);sc.collection.objects.link(n);n.location=W(x,y-lo*k,z);n.scale=(k*sx,k*sx,k);n.rotation_euler=(0,0,R.uniform(0,6.28) if yaw is None else yaw);return n
def trees(): return [pick('island_tree_01','island_tree_01_LOD1'),pick('tree_small_02','tree_small_02_LOD1'),pick('jacaranda_tree','jacaranda_tree_LOD1')]
def grass(n,x0,x1,z0,z1,h=(.2,.5),lane=4.4,even=False):
    T=[pick('grass_medium_02','grass_medium_02_'+q) for q in 'cde'];S=[pick('shrub_02','shrub_02_'+q+'_LOD1') for q in 'bcd']
    for _ in range(n):
        z=z0+(z1-z0)*R.random()**(1. if even else 1.5);x=R.uniform(x0,x1)
        if abs(x)<lane+R.uniform(-.5,.8): continue
        t=R.random()<.05;plant(R.choice(S if t else T),x,z,R.uniform(.5,1.0) if t else R.uniform(*h)*(1+(0 if even else z*.012)))
def hills(c,tr=None,n=60,zz=130,rise=1.):
    MA['hill']=surf('hill',{'mill':'withered_grass'}.get(P,'leafy_grass'),9,c,.5,.0)
    w,d=80,40;v=[];f=[]
    # along the road up to the mill the foot of the hills wanders, so no straight edge shows behind the mill
    lift=(lambda x,z:(lambda t:t*t*(3-2*t))(min(1,max(0,(z-100-14*mn.noise(Vector((x*.03,3.3,0))))/60)))) if WAY else (lambda x,z:min(1,max(0,(z-max(60,zz*.55))/40)))
    hf=lambda x,z:rise*(max(0,z-zz*.55)*.16+9*mn.noise(Vector((x*.012,z*.016,2.)))+3*mn.noise(Vector((x*.04,z*.04,7.))))*lift(x,z)
    for j in range(d+1):
        for i in range(w+1): x=-230+460*i/w;z=60+j/d*300;v.append(W(x,hf(x,z)-.15,z)[:])
    for j in range(d):
        for i in range(w): a=j*(w+1)+i;f.append((a,a+w+1,a+w+2,a+1))
    me=bpy.data.meshes.new('hill');me.from_pydata(v,[],f);[setattr(p,'use_smooth',True) for p in me.polygons];me.materials.append(MA['hill']);sc.collection.objects.link(O.new('hill',me))
    if tr:
        S=[pick('shrub_02','shrub_02_'+q+'_LOD1') for q in 'bcd']
        for hd in range(9):
            z=zz*R.uniform(.62,1.5);x0=R.uniform(-.34,.1)*(z+30);sl=R.uniform(-.35,.35)
            for i in range(46): x=x0+i*1.15;zq=z+(x-x0)*sl+R.uniform(-.5,.5);plant(R.choice(S),x,zq,R.uniform(1.6,2.8),hf(x,zq)-.4,sx=1.3)
        for _ in range(n): z=R.uniform(zz*.75,zz*1.9);x=R.uniform(-.34,.34)*(z+30);plant(R.choice(tr),x,z,R.uniform(5,9),hf(x,z)-.3)
def cottage(x,z,L,Dp,h,yaw,wall,rmat,rise=3.0,lit=.3,k=0,thick=.35):
    g=MB();c,s_=math.cos(yaw),math.sin(yaw);g.X=Matrix.Translation(W(x,0,z))@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation((-L/2,0,0))
    # local: u along, y out (front is +y), z up
    bays=max(2,round(L/2.3));door=R.randrange(bays);top=facade(g,L,1,h,bays,wall,door,False,k)
    n=16;m=8;ov=.7
    def pt(i,j,sd): u=-.45+(L+.9)*i/n;t=j/m;y=(ov-(Dp/2+ov)*t);y=y if sd>0 else -Dp-y;zz=top-.15-ov*rise/(Dp/2)+(rise+ov*rise/(Dp/2))*t+.10*mn.noise(Vector((u*.7,t*3+sd,x)))-.1*math.sin(PI*i/n)*t+thick*0;return(u,y,zz),(u,t*math.hypot(Dp/2+ov,rise))
    for sd in(1,-1):
        for i in range(n):
            for j in range(m): a=[pt(i,j,sd),pt(i+1,j,sd),pt(i+1,j+1,sd),pt(i,j+1,sd)][::sd];g.face([q[0] for q in a],rmat,[q[1] for q in a])
        for i in range(n): a,b=pt(i,0,sd)[0],pt(i+1,0,sd)[0];g.face([(a[0],a[1],a[2]-thick),(b[0],b[1],b[2]-thick),b,a][::sd],rmat,[(0,0),(.3,0),(.3,.2),(0,.2)])
        for e in(0,n):
            for j in range(m): a,b=pt(e,j,sd)[0],pt(e,j+1,sd)[0];g.face([(a[0],a[1],a[2]-thick),(b[0],b[1],b[2]-thick),b,a],rmat,[(0,0),(.3,0),(.3,.2),(0,.2)])
    for u in(0,L): g.face([(u,0,0),(u,0,top),(u,-Dp/2,top+rise-.3),(u,-Dp,top),(u,-Dp,0)],wall)
    g.face([(0,-Dp,0),(L,-Dp,0),(L,-Dp,top),(0,-Dp,top)],wall);g.cyl((-.4,-Dp/2,top+rise-.05),(L+.4,-Dp/2,top+rise-.05),.2,.2,rmat,8)
    u=L*R.choice([.2,.8]);g.box((u,-Dp/2+.3,top+rise),(.85,.8,2.6),'wall5');g.box((u,-Dp/2+.3,top+rise+1.35),(1.05,1.,.16),'trim')
    SHADE.append([x+math.sin(yaw)*0,z+ (Dp/2 if abs(c)>.7 else 0),L if abs(c)>.7 else Dp,Dp if abs(c)>.7 else L,top,rise]);return g.done('cot',.015)
MA['thatch']=surf('thatch','reed_roof_03',2.2,(.95,.85,.66),.6,.06,uv=True);MA['white']=surf('white','rough_plaster_broken',3.0,(1.75,1.7,1.55),.7);MA['brick']=surf('brick','brick_wall_10',2.2,(1.5,1.2,1.05),.7);MA['corr']=surf('corr','rusty_corrugated_iron',2.6,(.8,.75,.7),.5,.03,uv=True)
g=M('red');g.set(Base_Color=(.45,.012,.008),Emission_Color=(1,.03,.02),Emission_Strength=.35,Roughness=.7);MA['red']=g.m;g=M('bulb');g.set(Emission_Color=(1,.62,.3),Emission_Strength=30.);MA['bulb']=g.m
MA['stonew']=surf('stonew','rustic_stone_wall',2.4,(.95,.9,.8),.5,.05)
def fence(x,z0,z1,step=1.5):
    g=MB();z=z0
    while z<z1:
        dx=R.uniform(-.05,.05);g.cyl(W(x+dx,-.1,z),W(x+dx+R.uniform(-.05,.05),1.05+R.uniform(-.08,.1),z),.06,.05,'pale',8)
        for y in(.45,.85): g.box(W(x+dx,y+R.uniform(-.03,.03),z+step/2),(.05,step+.1,.11),'pale',Matrix.Rotation(R.uniform(-.04,.04),3,'X'))
        z+=step
    g.done('fence',.008)
def drywall(x,z0,z1,h=.95):
    ms=[]
    for q in range(8):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=2,use_grid_fill=True)
        for v in bm.verts: p=v.co.normalized()*.62;v.co=v.co.lerp(p,.45);v.co+=Vector((mn.noise(v.co*2+Vector((q*5,0,0))),mn.noise(v.co*2+Vector((0,q*5,0))),mn.noise(v.co*2+Vector((0,0,q*5)))))*.12
        me=bpy.data.meshes.new('ds');bm.to_mesh(me);bm.free();me.materials.append(MA[['stonew','trim','stone'][q%3]]);ms.append(me)
    z=z0
    while z<z1:
        for r in range(4):
            for d in(-.13,.13): o=O.new('ds',R.choice(ms));sc.collection.objects.link(o);o.location=W(x+d+R.uniform(-.04,.04),.12+r*h/4,z+R.uniform(-.1,.1)+(r%2)*.2);o.scale=(R.uniform(.26,.36),R.uniform(.34,.6),R.uniform(.22,.3));o.rotation_euler=(R.uniform(-.12,.12),R.uniform(-.12,.12),R.uniform(-.3,.3))
        z+=.42
def hay(x,z,r=.75):
    if 'hay' not in MA: MA['hay']=surf('hay','reed_roof_03',1.5,(1.25,1.05,.6),.2,.05)
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=32,v_segments=18,radius=1)
    for v in bm.verts: a=max(0,v.co.z+1)/2;v.co=Vector((v.co.x*(1-.25*a),v.co.y*(1-.25*a),max(-.5,v.co.z)))*(1+.07*mn.noise(v.co*4+Vector((x,z,0))))
    me=bpy.data.meshes.new('hay');bm.to_mesh(me);bm.free();[setattr(f,'use_smooth',True) for f in me.polygons];me.materials.append(MA['hay']);o=O.new('hay',me);sc.collection.objects.link(o);o.location=W(x,r*.55,z);o.scale=(r,r,r*1.35)
def cart(x,z,yaw):
    g=MB();g.X=Matrix.Translation(W(x,0,z))@Matrix.Rotation(yaw,4,'Z');[g.box((i*.22-.77,0,.95),(.2,2.6,.05),'wood') for i in range(8)]
    for e in(-1,1):
        g.box((e*.88,0,1.25),(.05,2.6,.5),'wood');g.cyl((e*.7,-1.2,.9),(e*.45,-3.2,.35),.05,.04,'wood',8)
        for i in range(24): a,b=i*PI/12,(i+1)*PI/12;g.cyl((e*1.05,math.cos(a)*.62,.66+math.sin(a)*.62),(e*1.05,math.cos(b)*.62,.66+math.sin(b)*.62),.045,.045,'wood',6)
        [g.cyl((e*1.05,0,.66),(e*1.05,math.cos(i*PI/5)*.6,.66+math.sin(i*PI/5)*.6),.03,.025,'wood',6) for i in range(10)];g.cyl((e*.9,0,.66),(e*1.18,0,.66),.1,.08,'wood',10)
    g.done('cart',.008)
def dress(cobble=False):
    for x,z,h in((5.4,8.8,.7),(-5.2,12.9,.7),(-5.5,21,.8)): put(R.choice([cr,cr2]),x,0,z,h,R.random())
    for x,z,h in((5.3,10.5,.95),(-5.4,14.2,.95),(-5.3,31,1.)): put(bar,x,0,z,h,R.random()*6)
if P=='village':
    T=trees();hills((.34,.58,.16),T,90,90)
    for s in(-1,1):
        for i in range(4):
            z=[7,40.5,53,66][i]+(3 if s>0 else 0)
            cottage(s*(10.2+R.uniform(-.3,.6)) if i else s*11.2,z,R.uniform(7,8.5),5.6,2.7,-s*(PI/2)+R.uniform(-.12,.12)*(1 if i else 0),['white','wall0','white','wall2'][(i+(s>0))%4],'thatch' if (i+(s>0))%3 else 'roof2',3.2,k=i)
        fence(s*6.3,-6,21);fence(s*6.6,37,70)
        for z in(24.5,34.5,47,60): plant(R.choice(T),s*R.uniform(8.2,9.6),z,R.uniform(4.5,6.5))
    cottage(.4,80,10,7,3.6,0,'white','thatch',4.2,k=2);plant(T[2],7.5,84,12);plant(T[0],-8,79,8);plant(T[1],-13,86,8);plant(T[0],13,88,8)
    grass(3800,-13,13,-12,75);cart(5.0,34,.4);hay(-5.2,33.5);hay(-6.0,32.2,.6);dress();rope(44,4.4,4.6,.6,'wash')
if P=='mill':
    # fought forward (way=<way.json>): the road runs past three barricades to their gun, and the mill stands behind it
    MZ=WAY['mill'] if WAY else 66;T=trees();hills((.46,.52,.17),T,90,190 if WAY else 150,.8)
    for s in(-1,1): drywall(s*6.2,-30 if WAY else -8,21);drywall(s*6.4,*((26.5,57) if WAY else (38,58)),.85);WAY and drywall(s*6.5,62,84,.8)
    if WAY:
        for x,z in((-8.6,69),(8.9,66),(-12,78),(13,80),(9.8,22),(-9.2,11),(14,48),(-15,40)): hay(x,z,R.uniform(.9,1.25))
        for x,z,h in((11.5,36,7),(-12.5,33,7.5),(-14,68,8),(15,60,7.5),(17,96,9),(-17,100,9),(-9.5,-4,6),(10.5,-7,6.5)): plant(R.choice(T),x,z,h)
        TF=[pick('grass_medium_02','grass_medium_02_'+q) for q in 'cde']
        for _ in range(420): z=R.uniform(-14,92);plant(R.choice(TF),R.gauss(0,.22),z,R.uniform(.08,.2))
        for G_ in WAY['stands'][1:]:
            for x,z,h in((5.4,9.3,.7),(-5.3,11.6,.75)): put(R.choice([cr,cr2]),x,0,G_+z,h,R.random())
            for x,z in((5.4,12.2),(-5.4,7.7),(-5.0,8.6)): put(bar,x,0,G_+z,.95,R.random()*6)
    for i,(x,z) in enumerate(((7.6,33),(-7.8,30),(9.5,41),(-9.6,46),(8.4,50),(-7.4,37),(11,60),(-12,58))): hay(x,z,R.uniform(.9,1.25))
    for x,z,h in((-9.5,20,6),(10,17,6.5),(-10.5,54,6.5),(12,72,8),(-13,76,8)): plant(R.choice(T),x,z,h)
    MA['lime']=surf('lime','worn_plaster_wall',3.6,(1.75,1.72,1.62),.5) if WAY else MA['white'];g=MB();cx,cz=.6,MZ;C=W(cx,0,cz);n=20
    for a in range(n):
        for j in range(8):
            f=lambda i,j:C+Vector((math.cos(i*2*PI/n)*(3.9-1.5*j/8),math.sin(i*2*PI/n)*(3.9-1.5*j/8),12.5*j/8));g.face([f(a,j),f(a+1,j),f(a+1,j+1),f(a,j+1)],'lime')
        q=lambda i:C+Vector((math.cos(i*2*PI/n)*2.75,math.sin(i*2*PI/n)*2.75,12.4));g.face([q(a),q(a+1),C+Vector((0,0,15.6))],'wood')
    for y in(1.0,6.0,10.2): g.cyl(C+Vector((0,0,y)),C+Vector((0,0,y+.18)),4.0-1.5*y/12.5,4.0-1.5*y/12.5,'trim',28)
    F=cz-3.9;g.box(W(cx,1.35,F+.1),(1.6,.5,2.7),'paint1');g.box(W(cx,2.8,F+.1),(2.1,.6,.25),'trim')
    for y,xx in((5.0,-.0),(8.3,.0)): g.box(W(cx+xx,y,cz-3.9+1.5*y/12.5-.0),(.9,.4,1.2),'glass');g.box(W(cx+xx,y-.7,cz-3.95+1.5*y/12.5),(1.3,.5,.15),'trim')
    hub=W(cx,12.4,cz-3.6);g.cyl(W(cx,12.4,cz),hub,.28,.28,'wood',12)
    for i in range(4):
        a=.42+i*PI/2;d=Vector((math.sin(a),0,math.cos(a)));p=Vector((d.z,0,-d.x));g.cyl(hub,hub+d*8.6,.16,.09,'wood',8)
        for k in range(15): q=hub+d*(1.6+k*.48);g.box(q+p*.85,(.05,.05,1.7),'pale',Matrix((p,Vector((0,1,0)),d)).transposed()@Matrix.Rotation(PI/2,3,'Y'))
        for e in(.0,.85,1.7): g.cyl(hub+d*1.5+p*e,hub+d*8.4+p*e,.035,.035,'pale',6)
        # canvas on part of the sail, torn
        for k in range(10):
            if (i+k)%7!=3: g.face([hub+d*(1.6+k*.55)+p*.08+Vector((0,.05,0)),hub+d*(1.6+k*.55)+p*1.65+Vector((0,.05,0)),hub+d*(2.15+k*.55)+p*1.65+Vector((0,.05,0)),hub+d*(2.15+k*.55)+p*.08+Vector((0,.05,0))],'cloth1')
    g.done('mill',.01);SHADE.append([cx,cz,6.5,6.5,12.5,4]);cottage(-10,MZ+4,8,5.5,2.8,.35,'white','roof2',2.8,k=1);cart(*((-9.4,50) if WAY else (-4.9,45)),.7);grass(9000 if WAY else 5200,-18 if WAY else -16,18 if WAY else 16,-30 if WAY else -12,122 if WAY else 70,(.25,.6),even=bool(WAY));dress()
if P=='quay':
    QX=-7.15 if WAY else -4.6 # fought forward the quay is as wide at its end as at its start
    k=2;s=1;z=-6.
    while z<74:
        if 26<z<36.5: z=36.5
        L_=R.uniform(6.2,9.4)
        if z<27 and z+L_>25: L_=27-z
        if L_<3: z=36.5;continue
        house(s,FX+R.uniform(0,.35),z,L_,R.choice([2,3,3]),f'wall{(k*2+1)%6}',f'roof{k%4}',True,R.choice([0,1,2]),k);k+=1;z+=L_+.02
    g=M('water');p=g.pos((1.,1.,1.));h=g.math('ADD',g.noise(g.pos((.9,2.2,1)),1.4,5),g.math('MULTIPLY',g.noise(p,.35,3),.8));MA['water']=g.set(Base_Color=(.012,.03,.034),Roughness=.05,Specular_IOR_Level=.6,Normal=g.bump(h,.12,.55));g=MB();g.face([W(QX,-1.35,-30),W(QX,-1.35,260),W(-220,-1.35,260),W(-220,-1.35,-30)][::-1],'water');g.done('water')
    g=MB();z=-17.
    while z<(110 if WAY else 43): L_=R.uniform(1.1,1.7);g.box(W(-7.15,-.02,z+L_/2),(.7,L_-.03,.34),'trim');[g.box(W(-7.3+.0,-.45-j*.42,z+L_/2+(j%2)*.4),(.45,L_-.04,.4),'stone') for j in range(3)];z+=L_
    x=-7.15
    while x<QX-.1: L_=R.uniform(1.1,1.6);g.box(W(x+L_/2,-.02,43.6),(L_-.03,.7,.34),'trim');[g.box(W(x+L_/2+(j%2)*.4,-.45-j*.42,43.75),(L_-.04,.45,.4),'stone') for j in range(3)];x+=L_
    z=43.6
    while z<74 and not WAY: L_=R.uniform(1.1,1.7);g.box(W(QX,-.02,z+L_/2),(.7,L_-.03,.34),'trim');[g.box(W(QX-.15,-.45-j*.42,z+L_/2+(j%2)*.4),(.45,L_-.04,.4),'stone') for j in range(3)];z+=L_
    for z in(() if WAY else (46,53,60,67)): g.cyl(W(QX+.6,0,z),W(QX+.6,.62,z),.17,.13,'iron',14);g.cyl(W(QX+.6,.62,z),W(QX+.6,.76,z),.22,.2,'iron',14)
    for i in range(11 if WAY else 6): z=-1+i*8.2;g.cyl(W(-6.6,.0,z),W(-6.6,.62,z),.17,.13,'iron',14);g.cyl(W(-6.6,.62,z),W(-6.6,.76,z),.22,.2,'iron',14)
    g.done('quay',.03);[put(lamp,-5.9,.1,z,4.4,0) for z in((8,38,64) if WAY else (8,38))]
    # the bridge that closes the view
    g=MB();bz=78
    for i in range(6):
        cx=6.6-i*13.5;g.box(W(cx,2,bz),(3,6.5,9),'stone');g.box(W(cx,2.5,bz-3.6),(1.6,1.6,9.5),'trim')
        n=14
        for j in range(n):
            a,b=j*PI/n,(j+1)*PI/n;mx=cx-6.75;f=lambda t:(mx+math.cos(t)*5.25,1.8+math.sin(t)*4.6)
            pa,pb=f(a),f(b);[g.face([W(pa[0],pa[1],bz-3.25*q),W(pb[0],pb[1],bz-3.25*q),W(pb[0],7.6,bz-3.25*q),W(pa[0],7.6,bz-3.25*q)][::q],'stone') for q in(-1,1)];g.face([W(pa[0],pa[1],bz-3.25),W(pb[0],pb[1],bz-3.25),W(pb[0],pb[1],bz+3.25),W(pa[0],pa[1],bz+3.25)],'stone')
            d=math.degrees(0);g.box(W((pa[0]+pb[0])/2,(pa[1]+pb[1])/2,bz-3.3),(1.2,.25,.55),'trim',Matrix.Rotation(-math.atan2(pb[1]-pa[1],pb[0]-pa[0]),3,'Y'))
    g.box(W(-28,7.9,bz),(90,7.2,.6),'trim');g.box(W(-28,8.7,bz-3.2),(90,.4,1.1),'stone');g.box(W(-28,9.3,bz-3.2),(90,.6,.16),'trim');g.done('bridge',.03);[put(lamp,6.6-i*13.5,9.2,bz-3.2,3.6,0) for i in range(5)]
    church(-16,118);k=0
    g=MB()
    for i in range(16): x=20-i*11;h=R.uniform(8,13);z=100+R.uniform(-3,6);g.box(W(x,h/2,z),(10.6,9,h),f'wall{i%5}');[g.face([W(x-5.6,h+4,z),W(x+5.6,h+4,z),W(x+5.6,h-.2,z+q*5),W(x-5.6,h-.2,z+q*5)][::-q],f'roof{i%4}',[(0,6),(11,6),(11,0),(0,0)][::-q]) for q in(-1,1)];[g.box(W(x-3.6+c*2.4,2+r*2.7,z-4.52),(1,.08,1.5),'lit' if R.random()<.12 else 'glass') for c in range(4) for r in range(int(h/2.9))]
    g.done('far')
    S_=[pick('dutch_ship_medium',f'dutch_ship_medium_{q}') for q in('hull','rigging')]
    for x,z,ya in((-13.0,22,.04),(-13.4 if WAY else -9.2,60,-.06),(-16,68,.12)):
        for o,lo,hi in S_: n_=O.new('ship',o.data);sc.collection.objects.link(n_);n_.location=W(x,-1.9,z);n_.rotation_euler=(0,0,ya+PI);n_.scale=(.82,.82,.82)
    if WAY:
        for G_ in WAY['stands'][1:]:
            for x,z,h in((5.3,9.3,.7),(-6.1,11.6,.75),(-6.3,24,.8)): put(R.choice([cr,cr2,mil]),x,0,G_+z,h,R.random())
            for x,z in((5.3,12.2),(-6.2,7.7),(-5.9,8.7)): put(bar,x,0,G_+z,.95,R.random()*6)
    dress();[put(R.choice([cr,cr2,mil]),x,0,z,h,R.random()) for x,z,h in((-5.6,40,.9),(-5.0,41.2,.8),(-5.7,42.4,.9),(-5.5,41.3,.7),(4.8,43,.8))]
    for x,z in((FX-1.0,14),(FX-1.,41),(FX-1.,57)): put(lamp,x,.1,z,4.4,0)
if P=='yard':
    g=MB()
    for x in(-4.25,-2.75,2.75,4.25): g.box(W(x,.10,35),(.07,104,.12),'iron');g.box(W(x,.17,35),(.075,104,.02),'steel')if 0 else None
    for i in range(76):
        for x in(-3.5,3.5): g.box(W(x+R.uniform(-.05,.05),.015,-14+i*1.3),(2.4,.24,.1),'wood')
    g.done('rails')
    for s in(-1,1):
        for i,(z,L_) in enumerate(((-9,34),(38,20),(60,20))):
            g=MB();g.X=frame(s,8.4,z);h=6.2;bays=int(L_/3.4);us=L_/bays
            for b in range(bays):
                a=b*us;g.box((a+.25,.05,h/2),(.5,.3,h),'brick');g.face([(a,0,0),(a+us,0,0),(a+us,0,2.0),(a,0,2.0)],'brick');g.face([(a,0,4.9),(a+us,0,4.9),(a+us,0,h),(a,0,h)],'brick');g.face([(a+.5,-.2,2),(a+us,-.2,2),(a+us,-.2,4.9),(a+.5,-.2,4.9)],'lit' if R.random()<.22 else 'glass');g.box((a+us/2+.25,.03,1.96),(us-.4,.25,.14),'trim');[g.box((a+.5+(us-.5)*q/4,-.15,3.45),(.05,.06,2.9),'iron') for q in range(1,4)];[g.box((a+us/2+.25,-.15,2+q*.72),(us-.5,.06,.05),'iron') for q in range(1,4)]
            g.box((L_/2,.12,h),(L_,.4,.25),'trim');m=int(L_/5)
            for q in range(m): u0,u1=q*L_/m,(q+1)*L_/m;um=u0+(u1-u0)*.7;g.face([(u0,.3,h+.1),(u0,-9,h+.1),(um,-9,h+2.4),(um,.3,h+2.4)],'corr',[(0,0),(0,9),(4,9),(4,0)]);g.face([(um,.3,h+2.4),(um,-9,h+2.4),(u1,-9,h+.1),(u1,.3,h+.1)],'glass');g.face([(u0,.0,h),(u1,.0,h),(um,.0,h+2.4)],'brick')
            for u in(0,L_): g.face([(u,0,0),(u,0,h),(u,-9,h),(u,-9,0)],'brick')
            g.done('shed',.01);SHADE.append([s*(8.4+4.5),z+L_/2,9,L_,h,2.4])
        # goods wagons on the side road
        g=MB();g.X=frame(s,9.6,27.6);g.box((4,0,2.0),(8,2.7,2.5),'paint1' if s>0 else 'paint0');[g.box((.5+i*.5,1.37,2.0),(.05,.03,2.5),'dark') for i in range(15)];g.box((4,0,3.32),(8.3,3,.12),'dark');g.box((4,1.4,2),(1.9,.06,2.3),'wood');[g.cyl((u,1.05,.48),(u,.9,.48),.46,.46,'iron',20) for u in(1.2,2.6,5.4,6.8)];g.box((4,0,.75),(8,2.3,.2),'iron');g.done('wag',.01)
    g=MB();C=W(-4.4,0,70)
    for a in(-1.7,1.7):
        for b in(-1.7,1.7): g.cyl(C+Vector((a*1.25,b*1.25,0)),C+Vector((a,b,8)),.16,.14,'iron',8)
        for y in(1,4.5): [g.cyl(C+Vector((a*1.2,-2*q,y)),C+Vector((a*1.05,2*q,y+3.2)),.05,.05,'iron',6) for q in(-1,1)];[g.cyl(C+Vector((-2*q,a*1.2,y)),C+Vector((2*q,a*1.05,y+3.2)),.05,.05,'iron',6) for q in(-1,1)]
    g.cyl(C+Vector((0,0,8)),C+Vector((0,0,12)),2.9,2.9,'wood',28);[g.cyl(C+Vector((0,0,y)),C+Vector((0,0,y+.12)),2.95,2.95,'iron',28) for y in(8.3,9.6,10.9,11.8)];g.cyl(C+Vector((0,0,12)),C+Vector((0,0,13.6)),3.2,.1,'corr',28)
    for x,z,h in((7,92,24),(11.5,96,20)): g.cyl(W(x,0,z),W(x,h,z),1.7,1.05,'brick',24);g.cyl(W(x,h-1,z),W(x,h-.4,z),1.3,1.35,'trim',24)
    g.box(W(5,5.5,90),(26,8,11),'brick');[g.box(W(-6+i*3.2,4+r*3.4,85.95),(1.5,.1,2.2),'lit' if R.random()<.5 else 'glass') for i in range(8) for r in range(2)];g.done('works',.01);dress()
    for x,z in((6.4,13),(-6.4,8),(6.2,40),(-6.2,37),(6.2,58),(-6.2,55)):
        put(lamp,x,0,z,4.6,0 if x>0 else PI);l=bpy.data.lights.new('lp','POINT');l.energy=float(A.get('lamp',420));l.color=(1,.60,.26);l.shadow_soft_size=.12;o=O.new('lp',l);sc.collection.objects.link(o);o.location=W(x,4.25,z-.05);bm=MB();bm.cyl(W(x,4.1,z),W(x,4.38,z),.09,.09,'bulb' if 'bulb' in MA else 'lit',10);bm.done('bulb')
if P=='camp':
    F=[pick('fir_tree_01',n) for n in ()] ;T=trees();hills((.22,.30,.12),T,120,115,1.1)
    MA['canvas']=plain('canvas',(.42,.36,.25),.95,var=.25,bump=.004)
    g0=M('canvas2');p=g0.pos(1.);c=g0.mix(g0.rng(g0.noise(p,1.4,6),.35,.7),(.46,.40,.28),(.26,.215,.14));tr=c;MA['canvas']=g0.set(Base_Color=c,Roughness=.95,Transmission_Weight=0.,Normal=g0.bump(g0.noise(g0.pos((1,1,.3)),3,4),.05,.6))
    def tent(x,z,yaw,L=4.6,w=3.8,h=2.7):
        g=MB();g.X=Matrix.Translation(W(x,0,z))@Matrix.Rotation(yaw,4,'Z');n=10;m=8
        def q(i,j,e): t=j/m;s_=.16*math.sin(PI*t)+.05*math.sin(i*2.1+t*4);return Vector((e*(w/2*(1-t)-s_*(1-t*.3)),-L/2+L*i/n,h*t-.10*math.sin(PI*i/n)*t))
        for e in(-1,1):
            for i in range(n):
                for j in range(m): g.face([q(i,j,e),q(i+1,j,e),q(i+1,j+1,e),q(i,j+1,e)][::e],'canvas')
            for r in(-1,1): g.cyl(Vector((e*w*.3,r*L/2,h*.5)),Vector((e*w*.8,r*(L/2+.7),0)),.012,.012,'pale',5)
        g.face([q(n,0,-1),q(n,m//2,-1),q(n,m,1),Vector((-.1,L/2-.02,0))],'canvas');g.face([q(n,0,1),q(n,m//2,1),q(n,m,1),Vector((.5,L/2+.3,0))][::-1],'canvas');g.face([q(0,0,-1),q(0,m,1),q(0,0,1)],'canvas');g.face([Vector((-w*.45,L/2-.4,0)),Vector((w*.45,L/2-.4,0)),Vector((0,L/2-.4,h*.9))],'dark');g.cyl((0,L/2,0),(0,L/2,h+.25),.045,.04,'pale',8);g.done('tent')
        SHADE.append([x,z,w*.6,L*.8,h*.6,h*.4])
    fires=[]
    for s in(-1,1):
        for i,z in enumerate((3,11.5,20,38,47,56,65)):
            tent(s*(7.5+(i%2)*.6),z+(2 if s>0 else 0),s*.35+(PI if 0 else 0)+R.uniform(-.2,.2)+(-s*1.0),R.uniform(4.2,5),R.uniform(3.5,4),R.uniform(2.5,2.9))
            if i in(1,2,3,5): fires.append((s*5.6,z+4.5+(1 if s>0 else 0)))
        for z in(28.5,33.5): plant(R.choice(T),s*R.uniform(9,11),z,R.uniform(6,8))
    fp=load('stone_fire_pit')
    for x,z in fires:
        put(fp,x,0,z,.34);g=MB();[g.cyl(W(x+math.cos(a)*.38,.12,z+math.sin(a)*.38),W(x-math.cos(a)*.1,.55,z-math.sin(a)*.1),.05,.04,'wood',7) for a in(0,1.3,2.5,3.8,5.1)];g.done('logs');l=bpy.data.lights.new('f','POINT');l.energy=float(A.get('lamp',260));l.color=(1,.42,.12);l.shadow_soft_size=.25;o=O.new('f',l);sc.collection.objects.link(o);o.location=W(x,.75,z)
    json.dump(fires,open(B+'fires.json','w'))
    cottage(.2,56,9.5,6,3.0,0,'wood','thatch',3.4,k=1);g=MB();[g.box(W(2.6,1.75,52.75),(.26,.05,1.7),'red',Matrix.Rotation(a,3,'Y')) for a in(-.72,.72)];g.done('cross')
    for x,z,h in((7.5,64,12),(-7.5,66,11),(0,74,13),(-14,70,12),(14,72,13)): plant(R.choice(T),x,z,h)
    grass(3000,-13,13,-12,60,(.15,.4));dress();cart(5.2,34.5,.5)
# a phone held sideways sees further to both sides
if float(A.get('asp',.5))>1 and P in('village','mill','camp'): grass(5000,-42,42,-12,58,(.25,.6),13)
