import sys
from L import *
A=dict(x.split('=') for x in sys.argv[1:]);bpy.ops.wm.open_mainfile(filepath=B+'r/B.blend');sc=bpy.context.scene
for c in ('ARMY','TRAIN','FX','SHIP'):
    if c in bpy.data.collections: bpy.data.collections[c].hide_render=True
print([ (c.name,len(c.objects)) for c in bpy.data.collections])
rnd=random.Random(8);R=rnd.random
G_=[o for o in bpy.data.collections['GROUND'].objects if o.type=='MESH'];big=sorted({(len(o.data.vertices),o.name,tuple(round(v) for v in o.dimensions)) for o in G_},reverse=True)[:6];print(big)
gr=bpy.data.objects[[n for _,n,d in big if d[0]>40 and d[1]>40][0]];print('ground',gr.name)
dg=bpy.context.evaluated_depsgraph_get()
def hf(x,y):
    p=gr.matrix_world.inverted()@Vector((x,y,60));ok,l,_,_=gr.ray_cast(p,Vector((0,0,-1)));return (gr.matrix_world@l).z if ok else -.3
W=coll('TRENCH')
# clear what stands in the way of our own line (stones and wire keep their place in front of it)
for o in bpy.data.objects:
    if o.type=='MESH' and o!=gr and o.location.length>1 and 9<o.location.y<15.4 and -18<o.location.x<1 and max(o.dimensions)<4: o.hide_render=True
WY=lambda x:13.7+.35*math.sin(x*.55)
SB=N('bag');co=SB.coord(1.6);c=SB.tex('rough_linen/diff.jpg',co);n=SB.noise(SB.coord(1),2.2,3);c=SB.mix(n,SB.mix(1,c,(.70,.52,.32),'MULTIPLY'),SB.mix(1,c,(.44,.32,.20),'MULTIPLY'));bp=SB.n('ShaderNodeBump');bp.inputs['Distance'].default_value=.05;SB.l(SB.noise(SB.coord(1),7,5,.6,.6),bp.inputs['Height']);SB.set(Base_Color=c,Roughness=.95,Normal=bp.outputs[0])
g=MB()
for r_ in range(6):
    x=-17+(r_%2)*.34
    while x<.7:
        if r_==5 and R()<.35: x+=.68;continue
        y=WY(x)+(R()-.5)*.09-(.10 if r_<3 and False else 0);z=hf(x,WY(x))+.08+r_*.195;pr=[(.01,-.36),(.12,-.345),(.175,-.25),(.20,0),(.175,.25),(.12,.345),(.01,.36)]
        for dy in ((0,.42) if r_<5 else (.2,)):
            g.lathe(pr,Matrix.Translation((x,y+dy,z))@Euler(((R()-.5)*.16,(R()-.5)*.1,(R()-.5)*.22+.19*math.cos(x*.55))).to_matrix().to_4x4()@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Diagonal((.62+R()*.12,1.15,1.02,1)),16,0)
        x+=.68
        
bags=g.mesh('bags',[SB.m],W);m=bags.modifiers.new('s','SUBSURF');m.levels=m.render_levels=1;t=bpy.data.textures.new('b','CLOUDS');t.noise_scale=.16;d=bags.modifiers.new('d','DISPLACE');d.texture=t;d.strength=.055
# firing step, duckboards, ammunition boxes, spent cases
WD=N('plank');k=WD.tex('brown_planks_09/diff.jpg',WD.coord(.5));WD.set(Base_Color=WD.mix(1,k,(.55,.47,.40),'MULTIPLY'),Roughness=.8)
IR=N('case');IR.set(Base_Color=(.55,.33,.10),Metallic=1,Roughness=.35);w=MB()
x=-17
while x<.4:
    for yy in (9.2,11.6): 
        if R()<.93: y=yy+(R()-.5)*.1;w.box((x,y,hf(x,y)+.05),(.16,1.15,.045),0,((R()-.5)*.04,(R()-.5)*.05,(R()-.5)*.07))
    x+=.235
for yy in (8.85,9.55,11.25,11.95): 
    for i in range(6): a=-17+i*3;w.beam((a,yy,hf(a,yy)+.0),(a+3,yy,hf(a+3,yy)+.0),.08)
for bx,by,q in ((-12.1,10.5,.3),(-11.5,10.6,-.1),(-11.8,10.55,.1),(-5.2,10.3,.5),(-7.1,12.6,-.2),(-6.15,12.55,.06),(-6.02,12.52,-.05),(-5.45,12.5,.1)):
    h=hf(bx,by)+(.51 if (bx,by) in((-11.8,10.55),(-6.02,12.52)) else .17);rot=Euler((0,0,q)).to_matrix();w.box((bx,by,h),(.62,.36,.32),0,rot)
    for s_ in(-.26,.26): w.box(Vector((bx,by,h))+rot@Vector((s_,0,0)),(.05,.39,.35),0,rot)
o=w.mesh('wood',[WD.m],W,.008);v=MB()
for i in range(500):
    x=-16+R()*17;y=10+R()*3.2;v.cyl((x,y,hf(x,y)+.03),(x+(R()-.5)*.12,y+(R()-.5)*.12,hf(x,y)+.035),.011,.009,6)
v.mesh('cases',[IR.m],W)

sys.path.insert(0,'/tmp/lab/out/men');import json,weapons as WP
W2=coll('GUNS');wm=WP.mats();GX,GY=-9.75,12.15;MX,MY=-6.05,13.55
for m in wm: m.name+='_t'
gz=hf(GX,GY)+.12;fg=WP.gun('fieldgun',wm,W2);fg.location=(GX,GY,gz);fg.rotation_euler=(math.radians(1.5),0,math.radians(-3))
mz=hf(MX,MY)+.08+5*.195-.02;mg=WP.mg('mgun',wm,W2);mg.location=(MX,MY,mz);mg.rotation_euler=(math.radians(-1.5),0,math.radians(3))
PL=dict(r1=(-8.45,WY(-8.45)-.98,.05),r2=(-7.72,WY(-7.7)-.95,-.10),r3=(-6.98,WY(-7)-1.0,.12),r4=(-6.83,10.75,.5),mg=(MX+.02,MY-1.13,0.02),of=(-5.95,10.95,-.45),g1=(GX+.62,GY-1.25,-.2),g2=(GX-.55,GY-1.55,.35))
ZUP=dict(mg=mz+.62-.98-hf(MX,MY)-.03) if A.get('mgup','1')=='1' else {}
mk=json.load(open('/tmp/lab/out/men/marks.json'))
with bpy.data.libraries.load('/tmp/lab/out/men/men.blend') as (f_,t_): t_.collections=[n for n in f_.collections if n.startswith('MAN_')]
MC={}
CX_,CY_,FZ=1.493,.533,-2.345
for c in t_.collections:
    k_=c.name[4:];sc.collection.children.link(c);MC[k_]=c;ar=[o for o in c.objects if o.type=='ARMATURE'][0];x,y,q_=PL[k_];sc_=1.0
    ar.matrix_world=Matrix.Translation((x,y,hf(x,y)+.02+ZUP.get(k_,0)))@Matrix.Rotation(q_+math.pi,4,'Z')@Matrix.Translation((-CX_,-CY_,-FZ))
    for o in c.objects:
        if o.type=='MESH': o.matrix_parent_inverse=Matrix.Identity(4)
ob=[o for o in G_ if 'obstacles' in o.name][0];ob.data.transform(ob.matrix_world);ob.matrix_world=Matrix.Identity(4)
import bmesh
bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if (v.co.xy-Vector((-8,17))).length<2.6],context='VERTS');bm.to_mesh(ob.data)
def area(p,at,size,col,e):
    d=bpy.data.lights.new('a','AREA');d.size=size;d.color=col;d.energy=e;o=bpy.data.objects.new('a',d);o.location=p;o.rotation_euler=(Vector(at)-Vector(p)).to_track_quat('-Z','Y').to_euler();sc.collection.objects.link(o)
area((-13,-2,9),(-8,12.5,.8),7,(.80,.86,1),float(A.get('fill',900)))
area((9,17,7),(-7,11,.9),5,(1,.62,.30),float(A.get("rim",2200)))
d=bpy.data.lights.new('lan','POINT');d.color=(1,.55,.2);d.energy=60;d.shadow_soft_size=.08;o=bpy.data.objects.new('lan',d);o.location=(-12.0,10.2,hf(-12,10.2)+1.0);sc.collection.objects.link(o)
cam=sc.camera;fr=1;ex,ey,ez,yw,pt,fv=[float(v) for v in A.get('eye','-8,1,5.2,5,-4,60').split(',')]
cam.location=(ex,ey,ez);cam.rotation_euler=(math.pi/2+math.radians(pt),0,math.radians(yw));cam.data.sensor_fit='VERTICAL';cam.data.lens_unit='FOV';cam.data.angle=math.radians(fv);cam.data.dof.use_dof=False
q=float(A.get('q',.5));cyc(int(780*q),int(1688*q),int(A.get('spp',24)),B+'../battle/w/'+A.get('o','p'),0,100,.05)
vl=sc.view_layers[0];vl.use_pass_z=True;sc.view_settings.view_transform='Raw' if 'Raw' in [i.identifier for i in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else sc.view_settings.view_transform

mode=A.get('mode','all');fr=int(A.get('f',2));sc.frame_set(fr+1)
r=sc.render;r.use_border=True;r.use_crop_to_border=False;r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=0,1,0,float(A.get('top',.56))
if mode=='all':
    r.image_settings.media_type='IMAGE' if hasattr(r.image_settings,'media_type') else None;r.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.view_settings.exposure=float(A.get('ex',0));bpy.ops.render.render(write_still=True)
else: exec(open('/tmp/lab/out/men/'+mode+'3.py').read())
