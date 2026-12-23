# the war itself: walls, armies, camp, bridge and train, toll house, airships (part of valley.py)
WAR=coll('WAR');sd=[]
with bpy.data.libraries.load(B+'sold.blend') as (f_,t_): t_.objects=[n for n in f_.objects if n.startswith('S')]
S={o.name[4:]+o.name[:3]:o.data for o in t_.objects}
for o in list(t_.objects): bpy.data.objects.remove(o)
for d in S.values():   # the poses were saved away from their own feet
    q=np.empty(len(d.vertices)*3,'f4');d.vertices.foreach_get('co',q);q=q.reshape(-1,3);d.transform(Matrix.Translation((-float(np.median(q[:,0])),-float(np.median(q[:,1])),-float(q[:,2].min())-.03)))
def recol(me,rgb):
    d=me.copy();d.materials.clear();mm=me.materials[0].copy() if me.materials else None
    for n in mm.node_tree.nodes:
        if n.type=='MIX' and any(l.from_node.type=='OBJECT_INFO' for l in n.inputs['Factor'].links): n.inputs[6].default_value=(*[c*.7 for c in rgb],1);n.inputs[7].default_value=(*[min(1,c*1.4) for c in rgb],1)
    d.materials.append(mm);return d
_b=None
BL={k:recol(v,(.045,.10,.30)) for k,v in S.items()};pick=lambda D,*w:[v for k,v in D.items() if any(a in k for a in w)]
adv=pick(S,'Advance','Fire','Aim');dead=pick(S,'Dead','Fall_Back');wave=pick(S,'Shout');bf=pick(BL,'Fire','Aim','Reload','Peek');bw=pick(BL,'Shout','Cover')
def flag(x,y,rgb,h=5,s=1,col=None,z=None):
    k='flag%d'%int(rgb[0]*100+rgb[2]*10)
    if k not in LIB:
        g_=MB();g_.cyl((0,0,0),(0,0,1),.012,n=6);n=12;V_=[(i/n*.5,.05*math.sin(i*.9)*(i/n),.98-j*.36-.04*(i/n)) for i in range(n+1) for j in(0,1)];g_.add(V_,[(i*2,i*2+1,i*2+3,i*2+2) for i in range(n)],1,True);c_=N(k);c_.set(Base_Color=rgb,Roughness=.9);p_=N('pole');p_.set(Base_Color=(.12,.07,.04),Roughness=.8);o=g_.mesh(k,[p_.m,c_.m]);LIB[k]=o.data;bpy.data.objects.remove(o)
    put(LIB[k],x,y,-.5+R()*.8,h*s,col=col or WAR,z=z)
RED=(.62,.03,.02);BLUE=(.03,.09,.42);gun=lib('town_field_gun',lambda n:'LOD1' not in n)[0];limb=lib('town_gun_limber')[0];kit=lib('town_camp_kit')[0]
# THE WALL: a stone and sandbag line at the edge of town, our men behind it, their army in the torn field
bagm=N('bag');bagm.set(Base_Color=bagm.mix(bagm.noise(bagm.coord(1),2,3),(.40,.30,.18),(.25,.19,.12)),Roughness=.95);bg=MB();WY=lambda x:222+7*math.sin(x/38)
x=-262
while x<56:
    if abs(x+150)>5:
        if int(x/16)%3: put(SW if R()<.8 else SB_,x+2,WY(x+2),math.atan(7/38*math.cos(x/38)),1,z=H(x+2,WY(x+2))-.1,col=WAR);x+=4
        else:
            for r_ in range(5):
                for i in range(6): bg.ico(Vector((x+i*.68+(r_%2)*.3,WY(x)+(R()-.5)*.1,H(x,WY(x))+.12+r_*.22)),.37,0,8,4,.42)
            x+=4
    else: x+=2
bg.mesh('bags',[bagm.m],WAR)
for i in range(150): x=rnd.uniform(-258,54);put(rnd.choice(bf if R()<.8 else bw),x,WY(x)+1.0+R()*(1.2 if R()<.7 else 7),(R()-.5)*.35,1,col=WAR)
for x in(-235,-190,-110,-60,-15,30): put(gun,x,WY(x)+4,(R()-.5)*.2,1,col=WAR);put(limb,x+3,WY(x)+12,R(),1,col=WAR);flag(x+7,WY(x)+2,BLUE,6)
for b_ in range(38):   # companies, loose lines, one always thicker than the next
    cx=rnd.uniform(-240,50);cy=rnd.uniform(92,190);n=rnd.randint(18,45);a=(R()-.5)*.3
    for i in range(n): x=cx+(i%9-4)*1.5+rnd.gauss(0,.5);y=cy+(i//9)*1.9+rnd.gauss(0,.5);put(rnd.choice(adv if R()<.93 else wave),x,y,math.pi+a+(R()-.5)*.4,1,col=WAR)
    if R()<.6: flag(cx,cy,RED,5.5)
for i in range(90): put(rnd.choice(dead),rnd.uniform(-240,50),rnd.uniform(120,210),R()*6.3,1,z=None,col=WAR)
for x in(-215,-120,-40,20): put(gun,x,84+R()*8,math.pi+(R()-.5)*.3,1,col=WAR);put(limb,x+3,74,math.pi,1,col=WAR)
flag(-126,84,RED,9)   # the Marshal's gun, with the red kite tied to it
# THE MARSHAL'S CAMP, over the river in the woods
ta=lib('town_camp_tent_a')[0];tb=lib('town_camp_tent_b')[0];fire=emit('fire',(1,.32,.05),60);CX,CY=208,505
for i in range(-3,4):
    for j in range(-3,4):
        x=CX+i*13+(j%2)*3;y=CY+j*11.5
        if abs(i)<1 or math.hypot(x-CX,y-CY)>48: continue
        put(ta,x,y,(R()-.5)*.2+(math.pi/2 if i<0 else -math.pi/2),1,col=WAR)
put(tb,CX,CY+26,0,1.35,col=WAR);flag(CX-6,CY+20,RED,8);flag(CX+6,CY+20,RED,8);fg=MB()
for i in range(9): x=CX+(-1)**i*(3.5+R()*9);y=CY-30+i*6.2;put(kit,x+3,y,R()*6,1,col=WAR);[fg.cyl((x+math.cos(q_)*.55,y+math.sin(q_)*.55,H(x,y)+.05),(x-math.cos(q_)*.1,y-math.sin(q_)*.1,H(x,y)+.42),.07,.05,6) for q_ in np.arange(0,6.2,.8)];[put(rnd.choice(wave+pick(S,'Aim_Kneel','Cover')),x+math.cos(k)*2.2,y+math.sin(k)*2.2,k-1.57,1,col=WAR) for k in np.arange(0,6.2,1.25)+R() if R()<.72];LI=bpy.data.lights.new('cf','POINT');LI.energy=1500;LI.color=(1,.45,.14);LI.shadow_soft_size=.4;lo=bpy.data.objects.new('cf',LI);lo.location=(x,y,H(x,y)+1.6);WAR.objects.link(lo)
fg.mesh('fires',[ph('log','brown_planks_09',1,(.30,.22,.17))],WAR);[put(gun,CX-40+i*5,CY-46,.2,1,col=WAR) for i in range(6)]
# THE RAIL BRIDGE: stone legs, iron truss; the armoured train is on it
st=ph('bstone','rock_face_03',7,(.95,.85,.72),val=1.0);iron=paint('iron',(.075,.060,.052),.55,.5);wd=ph('tie','brown_planks_09',3,(.5,.42,.36));bx=float(rx(BRY));DZ=66;g_=MB();HL=92
MIDC=coll('MID');SP=34;legs={}
def leg(g_,x,zb): g_.box((x,BRY,(zb+DZ-7)/2),(9,13,DZ-7-zb),0,None,(.62,.66));g_.box((x,BRY,DZ-6.6),(7.4,10.6,1.6),0)
def deck(g_,x0,x1):
    n=max(1,round((x1-x0)/(HL*2/54)))
    for s in(-1,1):
        y=BRY+s*4
        for h_,w_ in((-5.6,.55),(0,.55),(1.7,.14)): g_.beam((x0,y,DZ+h_),(x1,y,DZ+h_),w_,1)
        for i in range(n): a_=x0+(x1-x0)*i/n;b_=x0+(x1-x0)*(i+1)/n;g_.beam((a_,y,DZ-5.6 if i%2 else DZ),(b_,y,DZ if i%2 else DZ-5.6),.32,1);g_.beam((a_,y,DZ-5.6),(a_,y,DZ),.26,1);g_.beam((a_,y,DZ),(a_,y,DZ+1.7),.12,1)
        g_.beam((x0,BRY+s*.95,DZ+.62),(x1,BRY+s*.95,DZ+.62),.16,1)
    for i in range(int((x1-x0)/.9)): g_.box((x0+i*.9,BRY,DZ+.4),(.34,3.2,.24),2)
    g_.box(((x0+x1)/2,BRY,DZ+.15),(x1-x0,8.2,.3),2)
for i in(-2,-1,1,2): x=bx+i*SP;leg(g_,x,-7 if abs(i)<2 else min(H(x,BRY)-3,DZ-12))
deck(g_,bx-HL,bx-SP);deck(g_,bx+SP,bx+HL)
for s in(-1,1): [g_.beam((a,BRY+s*.95,DZ+.62),(b,BRY+s*.95,DZ+.62),.16,1) for a,b in((bx-HL-130,bx-HL),(bx+HL,bx+HL+130))]
for a in(bx-HL-130,bx+HL): [g_.box((a+i*.9,BRY,DZ+.4),(.34,3.2,.24),2) for i in range(144)]
g_.mesh('bridge',[st,iron,wd],WAR)
for k,(a,b) in enumerate(((bx-SP,bx),(bx,bx+SP))): q_=MB();deck(q_,a,b);q_.mesh('span%d'%k,[st,iron,wd],MIDC)
q_=MB();leg(q_,bx,-7);q_.mesh('leg',[st,iron,wd],MIDC)
eng=lib('ds_engine',near)[0];wag=lib('ds_wagon',near)[0];gwa=lib('ds_gunwagon',near)[0];xx=bx+30;TR=coll('TRAIN')
for i,(me_,L_) in enumerate([(eng,15.8)]+[((gwa if i%3==1 else wag),9.4) for i in range(9)]): put(me_,xx,BRY,math.pi/2,1,z=DZ+.75,col=TR);xx-=(L_/2+4.75) if i==0 else 9.45
# THE TOLL HOUSE on its rock in the middle of the gorge, a road bridge either side
tx,ty=float(rx(TOLY)),TOLY;tz=H(tx,ty);q_=MB()
for s in(-1,1):
    n=30;a0=tx+s*16;a1=tx+s*78;P_=[(a0+(a1-a0)*i/n,ty,63.6-8*4*.0) for i in range(n+1)]
    q_.box(((a0+a1)/2,ty,63.2),(abs(a1-a0),6,.7),0)
    for i in range(n+1):
        t=i/n;zz=62.6-20*(1-(2*t-1)**2)*0-0;ar=62.4-22*abs(2*t-1)**2.2
        for yy_ in(-2.4,2.4): q_.beam((a0+(a1-a0)*t,ty+yy_,ar),(a0+(a1-a0)*t,ty+yy_,63),.5,0);i<n and q_.beam((a0+(a1-a0)*t,ty+yy_,ar),(a0+(a1-a0)*(i+1)/n,ty+yy_,62.4-22*abs(2*(i+1)/n-1)**2.2),.9,0)
    for yy_ in(-3,3): q_.beam((a0,ty+yy_,64.7),(a1,ty+yy_,64.7),.3,0)
q_.mesh('tollbridge',[st],WAR);put(hs['d'],tx-1,ty+8,0,1.25,col=WAR);put(hs['e'],tx+9,ty+7,.3,1.0,col=WAR);[put(rnd.choice(adv),tx+rnd.uniform(-60,60),ty+rnd.uniform(-2,2),R()*6,1,z=63.6,col=WAR) for i in range(22)];flag(tx-8,ty+2,RED,9)
# their airships over the clock tower, one down in the woods
with bpy.data.libraries.load(B+'ship.blend') as (f_,t_): t_.objects=list(f_.objects)
SH=[o for o in t_.objects if o and o.type=='MESH'];SHC=coll('SHIPS')
def ship(x,y,z,rz,s=1,rx_=0,ry_=0):
    e=bpy.data.objects.new('ship',None);e.location=(x,y,z);e.rotation_euler=(rx_,ry_,rz);e.scale=(s,)*3;SHC.objects.link(e)
    for o in SH: c_=o.copy();c_.parent=e;c_.matrix_parent_inverse=Matrix.Identity(4);SHC.objects.link(c_)
print('ship',[(o.name,tuple(round(d) for d in o.dimensions),tuple(round(v) for v in o.location)) for o in SH])
ship(-118,478,104,.55,.62);ship(-232,540,128,.3,.5);ship(-20,600,150,.8,.5);ship(190,130,H(190,130)+4,1.1,.40,.1,.16)
# more to find: a wagon road, men on the road, hay
hay=N('hay');hay.set(Base_Color=hay.mix(hay.noise(hay.coord(1),5,4),(.42,.30,.10),(.26,.17,.05)),Roughness=1);h_=MB()
for k in range(1400):
    x=rnd.uniform(-430,430);y=rnd.uniform(-60,600)
    if g(farm,x,y)>.9 and kind[cid[int((y-Y0)/RES),int((x-X0)/RES)]]==0 and R()<.5: h_.lathe([(1.1,0),(1.3,.8),(.9,1.9),(.05,2.6)],Matrix.Translation((x,y,H(x,y)-.1)),9,0)
h_.v and h_.mesh('hay',[hay.m],WAR)
for i in range(60): t=i/60;put(rnd.choice(pick(BL,'Advance')),-150+(i%3-1)*1.4,235+t*34+R(),math.pi*(0),1,col=WAR)
for i in range(70): y=-60+i*1.9;put(rnd.choice(pick(S,'Advance')),-151+(i%4-1.5)*1.3,y,math.pi,1,col=WAR)

# our gun post over the gorge, the barricade in the square, what makes a place feel used
CR=ph('crate','brown_planks_09',1.6,(.62,.52,.42));k_=MB()
def crate(x,y,n=1,z=None):
    for i in range(n): a=R()*.5;z_=H(x,y) if z is None else z;k_.box((x+(R()-.5)*.1,y+(R()-.5)*.1,z_+.24+i*.46),(.95,.6,.45),0,(0,0,a))
bg=MB()
def bags(x0,y0,x1,y1,rows=4):
    L_=math.dist((x0,y0),(x1,y1));n=int(L_/.62);q=math.atan2(y1-y0,x1-x0)
    for r_ in range(rows):
        for i in range(n-(r_%2)): t=(i+.5*(r_%2))/n;x=x0+(x1-x0)*t;y=y0+(y1-y0)*t;bg.lathe([(.01,-.36),(.13,-.33),(.18,-.2),(.20,0),(.18,.2),(.13,.33),(.01,.36)],Matrix.Translation((x,y+(R()-.5)*.08,H(x,y)+.12+r_*.23))@Matrix.Rotation(q+(R()-.5)*.25,4,'Z')@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Diagonal((.62,1.15,1,1)),12)
PX,PY=80,684.4;OUR=coll('OURMEN')
bags(PX-1,PY+3.5,PX+11,PY+3.7,4)
put(gun,PX+2.3,PY+2.6,math.pi-.38,1,col=WAR);[crate(PX+a,PY+b,n) for a,b,n in((7.3,1.6,1),(8.2,2.0,2),(4.6,.4,1))];flag(PX+8.6,PY+3,BLUE,5)
for a,b in((4.0,2.6),(5.6,2.5),(7.4,2.6),(.1,2.7)): put(rnd.choice(pick(BL,'Aim_Stand','Fire')),PX+a,PY+b,math.pi-.45+(R()-.5)*.2,1,col=OUR)
QX,QY=BX(-150,413);bags(QX-6,QY+1,QX-1.6,QY+1.4,4);bags(QX+.6,QY+1.6,QX+5,QY+1.2,4);put(gun,QX-3.6,QY-1.6,math.pi+.15,1,col=WAR);[crate(QX+a,QY+b,n) for a,b,n in((2,-.6,2),(3.1,-.4,1),(-1,-2,1))]
for a,b in((-5,-.2),(-2.2,-.1),(1.2,.4),(4,.2),(2.6,-2.6)): put(rnd.choice(pick(BL,'Aim_Stand','Shout','Aim_Kneel')),QX+a,QY+b,math.pi+(R()-.5)*.5,1,col=OUR)
k_.mesh('crates',[CR],WAR,.012);bo=bg.mesh('sandbags',[bagm.m],WAR);sm=bo.modifiers.new('s','SUBSURF');sm.levels=sm.render_levels=1
# lamps for the night pictures only
LA=coll('LAMPS');lm=emit('lamp',(1,.55,.2),40);lg=MB()
for sx in(-205,-150,-95):
    for y in range(296,505,19):
        for s_ in(-1,1):
            x_,y_=BX(sx+s_*4.6,y+s_*4)
            if math.dist((x_,y_),(-140,408))<9: continue
            z_=H(x_,y_);lg.cyl((x_,y_,z_),(x_,y_,z_+3.6),.06,.05,6,1);lg.ico(Vector((x_,y_,z_+3.8)),.17,0,8,5)
            l=bpy.data.lights.new('l','POINT');l.energy=700;l.color=(1,.58,.24);l.shadow_soft_size=.18;o=bpy.data.objects.new('l',l);o.location=(x_,y_,z_+3.75);LA.objects.link(o)
lg.mesh('lamps',[lm,iron],LA)
