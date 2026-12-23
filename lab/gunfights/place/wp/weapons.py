"""Our three weapons as real models: rifle, machine gun, field gun. Used for the button pictures and standing in the trench. Built along +Y (muzzle), Z up, metres."""
import sys
from L import *
PI=math.pi
def mats():
    wd=N('w_wood');k=wd.tex('brown_planks_09/diff.jpg',wd.coord(3));wd.set(Base_Color=wd.mix(1,k,(.62,.36,.20),'MULTIPLY'),Roughness=.38,Normal=wd.bump(wd.noise(wd.coord((40,4,40)),1,3),.002,.5))
    st=paint('w_steel',(.055,.06,.068),.34,1,(.55,.54,.52),(.10,.05,.025),.006,8);br=N('w_brass');br.set(Base_Color=(.78,.50,.16),Metallic=1,Roughness=.26)
    gr=paint('w_paint',(.10,.135,.13),.45,.25,(.42,.40,.36),(.13,.06,.03),.012,2.5);lt=N('w_leather');lt.set(Base_Color=(.16,.075,.03),Roughness=.55);cn=N('w_canvas');cn.set(Base_Color=(.34,.29,.18),Roughness=.95)
    for m in (st,gr):
        for n in m.node_tree.nodes:
            if n.type=='BUMP': n.inputs['Strength'].default_value=.10
    return [wd.m,st,br.m,gr,lt.m,cn.m]
def Ty(p=(0,0,0)): return Matrix.Translation(p)@Matrix.Rotation(-PI/2,4,'X')  # lathe axis -> +Y
def Tx(p=(0,0,0)): return Matrix.Translation(p)@Matrix.Rotation(PI/2,4,'Y')
def rifle(name,M_,col=None):
    g=MB()
    # stock: a chain of rounded sections (y, z centre, half width, half height)
    S=[(-.42,-.075,.020,.062),(-.40,-.075,.022,.066),(-.22,-.045,.019,.045),(-.13,-.018,.016,.024),(-.07,-.012,.017,.026),(0,-.012,.021,.030),(.18,-.012,.021,.028),(.42,-.004,.018,.022),(.62,.002,.015,.018),(.70,.004,.013,.014)]
    n=16;v=[]
    for y,z,a,b in S:
        for i in range(n): t=2*PI*i/n;c,s=math.cos(t),math.sin(t);v.append((a*math.copysign(abs(c)**.7,c),y,z+b*math.copysign(abs(s)**.7,s)))
    g.add(v,[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(len(S)-1) for i in range(n)],0,True);g.add(v[:n],[tuple(range(n))],1)
    g.box((0,-.425,-.075),(.042,.012,.13),1)
    g.lathe([(.0145,0),(.0145,.12),(.011,.16),(.0092,.80),(.0092,.81),(.0055,.81),(.0055,.78)],Ty((0,.02,.022)),16,1)     # barrel
    g.box((0,-.03,.014),(.030,.15,.030),1);g.cyl((0,-.10,.026),(0,.03,.026),.0105,n=14,m=1);g.cyl((0,-.075,.026),(.052,-.085,.004),.0045,n=8,m=1);g.ico((.056,-.086,.001),.0095,1)
    g.box((0,.10,.048),(.012,.09,.006),1);g.box((0,.80,.045),(.003,.012,.022),1);g.box((0,-.015,-.052),(.024,.075,.034),1)
    for y in(.36,.60): g.lathe([(.0215,-.008),(.023,-.006),(.023,.006),(.0215,.008)],Ty((0,y,.004)),16,1)
    P=[(0,-.105+.052*math.cos(t),-.045+.026*math.sin(t)) for t in [PI+PI*i/8 for i in range(9)]];g.tube(P,.0032,1,6);g.box((0,-.105,-.043),(.004,.006,.026),1,(.25,0,0))
    # bayonet: ring, grip and a long flat blade
    g.lathe([(.013,-.02),(.014,0),(.013,.02)],Ty((0,.79,.022)),12,1);g.box((0,.76,-.006),(.014,.11,.020),0);g.box((0,.822,.0),(.009,.010,.052),2);g.box((0,1.0,-.004),(.0045,.35,.024),1);g.add([(-.002,1.175,-.016),(.002,1.175,-.016),(.002,1.175,.008),(-.002,1.175,.008),(0,1.25,-.008)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],1)
    g.cable((.012,-.32,-.12),(.010,.36,-.022),.09,.005,4,14,6);g.box((.013,-.32,-.112),(.01,.02,.02),2)
    for z in(0,): g.box((0,-.33,-.075),(.047,.05,.05),2 if False else 0)
    o=g.mesh(name,M_,col,.0012);return o
def mg(name,M_,col=None):
    g=MB();z=.62
    g.lathe([(.0,.0),(.062,.0),(.066,.01),(.066,.03),(.058,.04),(.058,.60),(.066,.61),(.066,.635),(.05,.645),(.03,.66),(.026,.74),(.034,.75),(.034,.79),(.016,.79),(.016,.70)],Ty((0,.10,z)),28,1)
    for k in range(9): g.lathe([(.058,-.006),(.063,0),(.058,.006)],Ty((0,.19+k*.055,z)),28,1)                      # cooling rings on the jacket
    g.cyl((0,.32,z+.055),(0,.32,z+.085),.017,n=12,m=2);g.cyl((0,.64,z-.055),(0,.64,z-.10),.012,n=10,m=2);g.tube([(0,.64,z-.10),(.05,.60,z-.22),(.16,.52,z-.40),(.24,.46,z-.55)],.011,4,8)
    g.box((0,-.08,z-.005),(.10,.36,.15),1);g.box((0,-.08,z+.075),(.085,.34,.02),1);g.cyl((.05,-.10,z-.02),(.075,-.10,z-.02),.035,n=18,m=2);g.box((.085,-.13,z-.02),(.012,.11,.016),1)
    for s in(-1,1): g.cyl((s*.045,-.30,z+.045),(s*.045,-.30,z-.075),.014,n=12,m=0);g.cyl((s*.045,-.27,z+.05),(s*.045,-.315,z+.05),.008,n=8,m=2)
    g.box((0,-.27,z+.0),(.03,.03,.05),1);g.box((0,-.12,z+.115),(.012,.02,.06),1);g.box((0,-.12,z+.15),(.03,.012,.03),1);g.box((0,.74,z+.05),(.006,.012,.03),1)
    g.add([(-.29,.02,z-.22),(.29,.02,z-.22),(.31,.045,z+.05),(.21,.0,z+.27),(-.21,.0,z+.27),(-.31,.045,z+.05),(-.075,.035,z-.07),(.075,.035,z-.07),(.075,.035,z+.10),(-.075,.035,z+.10)],[(0,1,7,6),(1,2,8,7),(2,3,8),(3,4,9,8),(4,5,9),(5,0,6,9)],3)
    for a,b in(((-.27,.012,z-.19),(.27,.012,z-.19)),((-.19,-.006,z+.25),(.19,-.006,z+.25)),((-.29,.03,z+.03),(-.21,-.002,z+.23)),((.29,.03,z+.03),(.21,-.002,z+.23))): g.rivets(a,b,.055,.008,1,(0,-1,0))
    g.lathe([(.05,-.05),(.055,-.04),(.055,.04),(.05,.05)],Matrix.Translation((0,0,z-.14)),18,1);g.cyl((0,0,z-.09),(0,0,z-.30),.032,n=14,m=1);g.lathe([(.0,-.02),(.07,-.02),(.07,.02),(.0,.02)],Matrix.Translation((0,0,z-.28)),18,3)
    for p in((-.38,.50,.02),(.38,.50,.02),(0,-.70,.02)): g.cyl((p[0]*.12,p[1]*.12,z-.28),p,.026,.02,12,3);g.ico(p,.035,1,10,6,.6)
    g.box((.24,-.16,z-.08),(.13,.22,.17),5);g.box((.24,-.16,z+.01),(.135,.225,.015),3)                                    # belt box
    for i in range(9): x=.055+.017*i;zz=z+.028-.006*abs(i-2);g.cyl((x,-.10,zz),(x,-.02,zz),.0062,n=8,m=2);g.cyl((x,-.02,zz),(x,.012,zz),.0045,.0015,8,2);g.box((x,-.065,zz),(.016,.03,.006),5)
    return g.mesh(name,M_,col,.0018)
def gun(name,M_,col=None):
    g=MB();r=.62;z=.86
    for s in(-1,1):
        X=s*.72;g.lathe([(r-.055,-.032),(r,-.032),(r,.032),(r-.055,.032),(r-.055,-.032)],Tx((X,0,r+.02)),48,0);g.lathe([(r,-.034),(r+.016,-.034),(r+.016,.034),(r,.034)],Tx((X,0,r+.02)),48,1)
        g.lathe([(0,-.10),(.055,-.10),(.075,-.05),(.085,0),(.075,.05),(.055,.10),(0,.10)],Tx((X,0,r+.02)),20,1);g.cyl((X+s*.10,0,r+.02),(X+s*.13,0,r+.02),.045,n=14,m=2)
        for k in range(12): t=PI*k/6;c,q=math.cos(t),math.sin(t);g.cyl((X,c*.075,r+.02+q*.075),(X,c*(r-.04),r+.02+q*(r-.04)),.022,.017,8,0)
    g.cyl((-.74,0,r+.02),(.74,0,r+.02),.04,n=14,m=1)
    g.lathe([(0,-.62),(.05,-.62),(.06,-.60),(.10,-.56),(.115,-.50),(.115,-.16),(.10,-.14),(.10,.05),(.082,.10),(.066,1.05),(.066,1.10),(.082,1.13),(.086,1.20),(.078,1.24),(.046,1.24),(.044,.9)],Matrix.Translation((0,.05,z))@Matrix.Rotation(-PI/2+.07,4,'X'),28,1)
    g.box((0,.18,z-.13),(.15,1.15,.10),3,(.07,0,0));g.cyl((0,.18,z-.10),(0,.86,z-.055),.04,n=14,m=2)                             # recoil cradle
    for s in(-1,1): g.box((s*.12,-.02,z-.14),(.035,.30,.26),3);g.beam((s*.13,-.05,r-.02),(s*.05,-1.95,.10),.08,3,.12)
    g.box((0,-1.98,.10),(.26,.16,.08),1);g.box((0,-2.02,.02),(.36,.05,.22),1);g.cyl((-.0,-1.9,.14),(0,-2.1,.42),.018,n=8,m=0);g.box((0,-.95,.40),(.20,.10,.05),3)
    # shield, two leaves with a slot for the barrel
    y=.20;top=1.42
    for s in(-1,1): g.add([(s*.09,y,.50),(s*.62,y-.02,.50),(s*.62,y-.05,1.18),(s*.50,y-.12,top),(s*.09,y-.12,top),(s*.09,y+.012,.50),(s*.62,y-.008,.50),(s*.62,y-.038,1.18),(s*.50,y-.108,top),(s*.09,y-.108,top)],[f[::s] for f in((0,1,2,3,4),(9,8,7,6,5),(0,5,6,1),(1,6,7,2),(2,7,8,3),(3,8,9,4))],3);g.rivets((s*.58,y-.01,.56),(s*.58,y-.045,1.14),.09,.012,1,(0,1,0));g.rivets((s*.14,y-.105,top-.04),(s*.48,y-.105,top-.04),.085,.012,1,(0,1,0));g.rivets((s*.14,y+.012,.54),(s*.56,y-.005,.54),.09,.012,1,(0,1,0))
    g.box((0,y-.115,1.36),(.20,.014,.12),3);g.cyl((-.20,-.28,z-.02),(-.29,-.28,z-.02),.012,n=8,m=1);g.lathe([(.085,-.008),(.10,-.008),(.10,.008),(.085,.008),(.085,-.008)],Tx((-.29,-.28,z-.02)),24,1);g.box((.13,-.30,z+.04),(.04,.09,.05),2)
    return g.mesh(name,M_,col,.004)
if __name__=='__main__':
    A=dict(x.split('=') for x in sys.argv[1:]);reset();M_=mats();sc=bpy.context.scene;w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.30,.36,.45,1);w.node_tree.nodes['Background'].inputs[1].default_value=.55
    def area(p,at,size,col,e):
        d=bpy.data.lights.new('a','AREA');d.size=size;d.color=col;d.energy=e;o=bpy.data.objects.new('a',d);o.location=p;o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o);return o
    cam=camera(80);sc.render.film_transparent=True;sc.view_settings.view_transform='AgX'
    try: sc.view_settings.look='AgX - Medium High Contrast'
    except Exception as e: print(e)
    for k in A.get('w','rifle,mg,gun').split(','):
        o=globals()[k](k,M_);
        if k=='rifle': o.rotation_euler=Euler((math.radians(0),0,0));c=(0,.36,-.03);s=.62;loc=(3.2,-.55,.9);roll=-38
        if k=='mg': c=(0,.20,.55);s=.50;loc=(2.5,2.0,1.25);roll=0
        if k=='gun': c=(0,.12,.80);s=1.12;loc=(5.2,4.6,2.5);roll=0
        look(cam,loc,c,80,roll);d=(Vector(loc)-Vector(c)).length;cam.data.type='ORTHO';cam.data.ortho_scale=s*2
        f=(Vector(loc)-Vector(c)).normalized();side=f.cross(Vector((0,0,1))).normalized();C=Vector(c);e=s*s*62
        L_=[area(C+f*2*s+side*-1.4*s+Vector((0,0,2.6*s)),c,1.2*s,(1,.86,.66),e*3.2),area(C-f*1.8*s+side*2.0*s+Vector((0,0,1.4*s)),c,.8*s,(.55,.75,1),e*4),area(C-f*1.6*s-side*2.0*s+Vector((0,0,1.7*s)),c,.7*s,(1,.62,.28),e*4.5)]
        cyc(512,512,int(A.get('spp',48)),f'/tmp/lab/out/battle/w/ic_{k}.png');sc.render.image_settings.color_mode='RGBA';bpy.ops.render.render(write_still=True);o.hide_render=True
        for l in L_: bpy.data.objects.remove(l)
