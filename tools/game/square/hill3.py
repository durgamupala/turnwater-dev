# the way up from the town to our trench: the hill, the gun that stood there this morning, the back of our own line. Run by trench3.py mode=hill walk=<frames or all> [wide=1]
NF=104
def pch(xs,ys,x):
    n=len(xs);h=[xs[i+1]-xs[i] for i in range(n-1)];d=[(ys[i+1]-ys[i])/h[i] for i in range(n-1)];m=[0.]*n
    for i in range(1,n-1): m[i]=0 if d[i-1]*d[i]<=0 else 3*(h[i-1]+h[i])/((2*h[i]+h[i-1])/d[i-1]+(h[i]+2*h[i-1])/d[i])
    i=max(0,min(n-2,sum(x>=q for q in xs)-1));t=(x-xs[i])/h[i];return ys[i]*(1+2*t)*(1-t)**2+h[i]*m[i]*t*(1-t)**2+ys[i+1]*t*t*(3-2*t)+h[i]*m[i+1]*t*t*(t-1)
WIDE='wide' in A
from mathutils import noise as NZ
def hz(x,y):  # the hill: up to the back of the trench, a worn path in the middle
    t=min(1,max(0,(y+34)/42));z=-7.2*(1-t)**1.25;px=-6.6+1.2*math.sin(y*.13);d=abs(x-px);z+=.55*(1-math.exp(-(d/2.2)**2))+NZ.noise(Vector((x*.22,y*.22,3)))*.5*min(1,d/2)+NZ.noise(Vector((x*1.1,y*1.1,7)))*.07+NZ.noise(Vector((x*3.4,y*3.4,1)))*.022
    b=min(1,max(0,(y-5.2)/3.2));return z*(1-b)+(hf(x,max(y,2.5))-.02)*b if y>5.2 else z
gm=MB();st=.16;X0,X1=-26,14;xs_=[X0+i*.2 for i in range(int((X1-X0)/.2)+1)];ys_=[];y=-37.
while y<8.7: ys_.append(y);y+=.12 if y>-24 else .3
V_=[(x,y,hz(x,y)) for y in ys_ for x in xs_];nx=len(xs_);F_=[(j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i) for j in range(len(ys_)-1) for i in range(nx-1)]
me=bpy.data.meshes.new('hill');me.from_pydata(V_,[],F_);me.update();ho=bpy.data.objects.new('hill',me);sc.collection.objects.link(ho);[setattr(p,'use_smooth',True) for p in me.polygons]
for m_ in gr.data.materials: me.materials.append(m_)
print('MATS',[m.name for m in gr.data.materials],[u.name for u in gr.data.uv_layers])
if gr.data.uv_layers:
    uv=me.uv_layers.new(name=gr.data.uv_layers[0].name)
    for l in me.loops: v=me.vertices[l.vertex_index].co;uv.data[l.index].uv=(v.x*.25,v.y*.25)
gr_cut=[v for v in gr.data.vertices]
# the town's ground stays from the trench on; behind it the hill takes over
import bmesh
bm=bmesh.new();bm.from_mesh(gr.data);bmesh.ops.delete(bm,geom=[v for v in bm.verts if (gr.matrix_world@v.co).y<7.6],context='VERTS');bm.to_mesh(gr.data);bm.free()
RK=[o for o in bpy.data.objects if o.type=='MESH' and 'namaqualand' in o.name and max(o.dimensions)<3][:40]
for o in bpy.data.objects:
    if o.type=='MESH' and 'namaqualand' in o.name and o.location.y<8.5 and o.location.length>.5: o.hide_render=True
print('ROCK MESHES',len({o.data.name for o in RK}))
for i in range(420):
    x=-24+R()*36;y=-30+R()*37;px=-6.6+1.2*math.sin(y*.13)
    if abs(x-px)<.8 and R()<.9 or y>1 and abs(x+7.2)<2.6: continue
    s_=RK[i%len(RK)];o=bpy.data.objects.new('rk',s_.data);k=(.25+R()**3*1.3)*s_.scale[0]*(1.6 if abs(x-px)>4 else .8);o.scale=(k,k,k);o.location=(x,y,hz(x,y)-.02);o.rotation_euler=(R()*.5,R()*.5,R()*6.28);sc.collection.objects.link(o)
# the gun of this morning, blown up: on its side in its own black hole
BL=N('burnt');BL.set(Base_Color=(.012,.010,.009),Roughness=.75,Metallic=.3);EM=N('ember');EM.set(Base_Color=(.02,.01,.005),Emission_Color=(1,.22,.03),Emission_Strength=9.)
wx,wy=float(A.get('wx',-3.4)),float(A.get('wy',-9.5));wk=WP.gun('wreck',wm,W);wk.scale=(1.9,)*3;wk.location=(wx,wy,hz(wx,wy)+.35);wk.rotation_euler=(math.radians(14),math.radians(-38),math.radians(118))
# the slot of its shield is shut: seen from here the bright sky in it looked like a white card
_pm=bpy.data.meshes.new('slot');_pm.from_pydata([(-.11,.185,.90),(.11,.185,.90),(.11,.07,1.43),(-.11,.07,1.43)],[],[(0,1,2,3)]);_po=bpy.data.objects.new('slot',_pm);bpy.context.scene.collection.objects.link(_po);_pm.materials.append(BL.m);_po.parent=wk
wk.data.materials.clear();wk.data.materials.append(BL.m)
for p_ in wk.data.polygons: p_.material_index=0
w=MB()
for i in range(46):
    a=R()*6.28;q=.6+R()**.6*4.2;x,y=wx+q*math.cos(a),wy+q*math.sin(a);l=.15+R()*.55;w.beam((x,y,hz(x,y)+.03),(x+l*math.cos(a*3),y+l*math.sin(a*3),hz(x,y)+.05+R()*.25),.03+R()*.05)
w.mesh('bits',[BL.m],W);w=MB()
for i in range(150):
    a=R()*6.28;q=R()**.8*1.7;x,y=wx+q*math.cos(a),wy+q*math.sin(a);w.box((x,y,hz(x,y)+.04),(.012+R()*.035,.012+R()*.03,.015),0,Euler((R(),R(),R()*3)).to_matrix())
w.mesh('embers',[EM.m],W)
def pt(p,e,col,s=.3):
    d=bpy.data.lights.new('p','POINT');d.color=col;d.energy=e;d.shadow_soft_size=s;o=bpy.data.objects.new('p',d);o.location=p;sc.collection.objects.link(o)
pt((wx,wy,hz(wx,wy)+.9),float(A.get('fire',90)),(1,.42,.12))
# a red ribbon of a kite, caught on its wheel
RB=N('ribbon');RB.set(Base_Color=(.55,.02,.015),Roughness=.7);rx,ry=wx-1.28,wy-.3;rz=hz(rx,ry)+1.35;L_=[(rx-.16*i-.03*i*i*.3,ry-.02*i,rz-.05*i-.02*i*i+.07*math.sin(i*1.5)) for i in range(12)]
me2=bpy.data.meshes.new('rib');me2.from_pydata([(p[0],p[1]+.02*math.sin(i),p[2]+s*.035) for i,p in enumerate(L_) for s in(-1,1)],[],[(2*i,2*i+1,2*i+3,2*i+2) for i in range(11)]);ro=bpy.data.objects.new('rib',me2);me2.materials.append(RB.m);sc.collection.objects.link(ro)
# what still burns in it: standing sheets of smoke with fire at their foot, turned to the eye and moved on from picture to picture
SM=[]
for i,(dx,wd,ht,sd) in enumerate(((0,3.4,13,0.),(.5,2.2,9,4.),(-.5,1.6,2.2,9.),(.2,1.1,1.6,13.))):
    fire=i>1;m=bpy.data.materials.new(f'smoke{i}');m.use_nodes=True;t=m.node_tree;n=t.nodes;lk=t.links.new;out=n['Material Output'];n.remove(n['Principled BSDF']);tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');lk(tc.outputs['UV'],sp.inputs[0])
    def mth(op,a,b=None,c=None):
        q_=n.new('ShaderNodeMath');q_.operation=op
        for k_,v_ in enumerate((a,b,c)):
            if v_ is None: continue
            if isinstance(v_,(int,float)): q_.inputs[k_].default_value=v_
            else: lk(v_,q_.inputs[k_])
        return q_.outputs[0]
    U,Vv=sp.outputs[0],sp.outputs[1];mp=n.new('ShaderNodeMapping');lk(tc.outputs['UV'],mp.inputs[0]);mp.inputs['Scale'].default_value=(wd*(1.4 if fire else .55),ht*(.8 if fire else .4),1);nz=n.new('ShaderNodeTexNoise');nz.inputs['Detail'].default_value=7;nz.inputs['Roughness'].default_value=.62;nz.inputs['Distortion'].default_value=.8;nz.inputs['Scale'].default_value=1.6;lk(mp.outputs[0],nz.inputs['Vector']);SM.append((mp,sd,.9 if fire else .22))
    lean=mth('ADD',.5,mth('MULTIPLY',Vv,-.0));d_=mth('ABSOLUTE',mth('SUBTRACT',U,lean));half=(mth('ADD',.08,mth('MULTIPLY',Vv,.40)) if not fire else mth('MULTIPLY',mth('SUBTRACT',1.0,Vv),.42));e_=mth('MAXIMUM',mth('SUBTRACT',1.0,mth('DIVIDE',d_,half)),0.0)
    den=mth('MULTIPLY_ADD',nz.outputs[0],3.4,-1.35 if not fire else -1.5);den=mth('MAXIMUM',mth('ADD',den,mth('MULTIPLY',e_,1.1)),0.0);den=mth('MULTIPLY',den,mth('MINIMUM',1.0,mth('MULTIPLY',e_,1.6)))
    den=mth('MULTIPLY',den,mth('SUBTRACT',1.0,mth('POWER',Vv,1.6)));a_=mth('MINIMUM',mth('MAXIMUM',den,0.0),.86 if not fire else 1.0)
    tr_=n.new('ShaderNodeBsdfTransparent');ms=n.new('ShaderNodeMixShader');lk(a_,ms.inputs[0]);lk(tr_.outputs[0],ms.inputs[1])
    if fire: em=n.new('ShaderNodeEmission');cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(1,.06,.005,1);cr.color_ramp.elements[1].color=(1,.45,.09,1);lk(a_,cr.inputs[0]);lk(cr.outputs[0],em.inputs[0]);em.inputs[1].default_value=9;lk(em.outputs[0],ms.inputs[2])
    else: em=n.new('ShaderNodeEmission');cr=n.new('ShaderNodeValToRGB');cr.color_ramp.elements[0].color=(.75,.22,.06,1);cr.color_ramp.elements[1].color=(.085,.062,.05,1);cr.color_ramp.elements[1].position=.22;lk(Vv,cr.inputs[0]);lk(cr.outputs[0],em.inputs[0]);em.inputs[1].default_value=1.;lk(em.outputs[0],ms.inputs[2])
    lk(ms.outputs[0],out.inputs[0]);me_=bpy.data.meshes.new('sm');me_.from_pydata([(-wd/2,0,0),(wd/2,0,0),(wd/2,0,ht),(-wd/2,0,ht)],[],[(0,1,2,3)]);u_=me_.uv_layers.new()
    for l_,c_ in zip(u_.data,((0,0),(1,0),(1,1),(0,1))): l_.uv=c_
    me_.materials.append(m);o=bpy.data.objects.new('sm',me_);o.location=(wx+dx,wy+.2+.15*i,hz(wx,wy)+.1);o.rotation_euler=(0,0,.35);o.visible_shadow=False;sc.collection.objects.link(o)
def burn(f):
    for mp,sd,v in SM: mp.inputs['Location'].default_value=(sd*3.1,sd-f/24*v*(3 if v>.5 else 2.2),sd+f/24*.35)
# the back of our line: two lanterns, a way in between the bags
b_=MB()
for sx,a0,a1 in((-1,-14.5,-8.3),(1,-5.6,-1)):
    for r_ in range(3):
        x=a0+(r_%2)*.3
        while x<a1: b_.lathe(pr,Matrix.Translation((x,7.6+R()*.1,hz(x,7.4)+.08+r_*.19))@Euler(((R()-.5)*.16,(R()-.5)*.1,(R()-.5)*.2)).to_matrix().to_4x4()@Matrix.Rotation(math.pi/2,4,'Y')@Matrix.Diagonal((.64+R()*.1,1.1,1,1)),14,0);x+=.68
bk=b_.mesh('bagsb',[SB.m],W);m=bk.modifiers.new('s','SUBSURF');m.levels=m.render_levels=1;d=bk.modifiers.new('d','DISPLACE');d.texture=bpy.data.textures['b'];d.strength=.05
pt((-8.6,7.2,hz(-8.6,7.2)+1.1),70,(1,.55,.22),.08);pt((-5.3,7.2,hz(-5.3,7.2)+1.1),70,(1,.55,.22),.08)
area((-9,-26,10),(-6,-8,-2),9,(.62,.74,1),float(A.get('fillb',1500)))
for c_ in MC: MC[c_].hide_render=c_ in('of','g2')
e0=(-7.4,3,4.3)
def at(f):
    u=f/(NF-1);y=pch([0,.3,.62,.85,1],[-21.5,-15,-5,1.6,3],u);px=-6.6+1.2*math.sin(y*.13);x=pch([0,.35,.75,1],[px*0-6.9,-6.7,-7.0,e0[0]],u);z=pch([0,.62,.8,1],[hz(-6.9,-21.5)+1.65,hz(-6.9,-5)+1.7,3.0,4.3],u)
    if u<.62: z=hz(x,y)*.5+(-7.2*(1-min(1,(y+34)/42))**1.25)*.5+1.65+.04*math.sin(u*math.pi*2*6)
    return dict(e=[x,y,z],y=pch([0,.22,.42,.7,1],[-3,-14,-9,4,3],u),p=pch([0,.25,.6,.82,1],[5,2,3,.5,-2.6],u),f=pch([0,.55,1],[113,104,60] if WIDE else [70,68,60],u),c=pch([0,.35,.72,1],[.40,.42,.60,.62],u) if WIDE else .62)
# height stays smooth where the two rules meet
ZS=[at(i)['e'][2] for i in range(NF)];ZS=[sum(ZS[max(0,i-5):i+6])/len(ZS[max(0,i-5):i+6]) if i<NF-6 else ZS[i] for i in range(NF)]
WV=(844/390)/(780/1688) # how much of the tall picture's height a wide phone shows
q=float(A.get('q',.5));r.use_border=False;cyc(int(780*q),int(1688*q),int(A.get('spp',24)),B+'x',0,100,.05)
r.resolution_percentage=100;r.resolution_x,r.resolution_y=int(780*q),int(1688*q)
if WIDE: r.resolution_x,r.resolution_y=int(844*q*1.4),int(390*q*1.4)
OUT=f"/tmp/lab/out/men/hill_{A.get('o','t')}/";os.makedirs(OUT,exist_ok=True);json.dump([{**at(f),'e':at(f)['e'][:2]+[ZS[f]]} for f in range(NF)],open(OUT+'path.json','w'))
vl.use_pass_z=True;sc.render.film_transparent=False;r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='16';sc.view_settings.view_transform='Raw';r.use_persistent_data=True;sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=3
cam.data.clip_start=.05
import time
for f in (range(NF) if A['walk']=='all' else [int(v) for v in A['walk'].split(',')]):
    fn=OUT+f'{f:03d}.exr'
    if os.path.exists(fn) and 'again' not in A: continue
    k=at(f);cam.location=(*k['e'][:2],ZS[f]);cam.rotation_euler=(math.pi/2+math.radians(k['p']),0,math.radians(k['y']));T_=math.tan(math.radians(k['f'])/2);cam.data.angle=math.radians(k['f'])
    if WIDE: # the slice a wide phone shows of the tall picture, .62 of the way down
        s_=(780/1688)/(844/390);cam.data.sensor_fit='VERTICAL';cam.data.angle=2*math.atan(T_*s_);cam.data.shift_y=-(k['c']-.5)*(1-s_)/s_
    burn(f);g_=(NF-1-f)//4;g_=g_%10;sc.frame_set(1+(g_ if g_<6 else 10-g_));t0=time.time();r.filepath=fn;bpy.ops.render.render(write_still=True);print('F',f,round(time.time()-t0,1),flush=True)
