# blast.py ids=0,1,.. pc= spp= : the gun on the hill blows up. Real volume, lit by the same sun as the hill; frame k is k/20 s after the shell arrives; frame -1 is the hill before it
import sys,math,time,random,os;sys.path.insert(0,'/tmp/lab/out/c_models/s')
import bpy,numpy as np;from mathutils import *
A=dict(x.split('=') for x in sys.argv[1:]);bpy.ops.wm.open_mainfile(filepath='/tmp/lab/kitchen/outside.blend');sc=bpy.context.scene;R=random.Random(5);D=bpy.data
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';G=Vector((2.35,51.2,11.2))
# ---- the smoke: puffs that swell and climb, torn by noise
m=D.materials.new('blast');m.use_nodes=True;t=m.node_tree;t.nodes.clear();n=t.nodes.new;L=t.links.new
def M(op,*a,cl=False):
    q=n('ShaderNodeMath');q.operation=op;q.use_clamp=cl
    for i,x in enumerate(a):
        if hasattr(x,'links') or hasattr(x,'is_linked'): L(x,q.inputs[i])
        else: q.inputs[i].default_value=x
    return q.outputs[0]
def V(op,*a):
    q=n('ShaderNodeVectorMath');q.operation=op
    for i,x in enumerate(a):
        if hasattr(x,'is_linked'): L(x,q.inputs[i])
        else: q.inputs[i].default_value=x
    return q.outputs['Value' if op in('DISTANCE','LENGTH') else 0]
def val(x=0): q=n('ShaderNodeValue');q.outputs[0].default_value=x;return q.outputs[0]
def vec(): q=n('ShaderNodeCombineXYZ');return q
T=val();pos=n('ShaderNodeNewGeometry').outputs['Position']
def noise(p,s,d,r=.6,w=0.):
    q=n('ShaderNodeTexNoise');q.noise_dimensions='4D';L(p,q.inputs['Vector']);q.inputs['Scale'].default_value=s;q.inputs['Detail'].default_value=d;q.inputs['Roughness'].default_value=r;L(M('ADD',M('MULTIPLY',T,.55),w),q.inputs['W']);return q
rise=vec();moved=V('SUBTRACT',pos,rise.outputs[0]);w1=noise(moved,.42,2,.5).outputs['Color'];p=V('ADD',pos,V('SCALE',V('SUBTRACT',w1,(.5,.5,.5)),(0,0,0)));
sc_=[q for q in t.nodes if q.type=='VECT_MATH' and q.operation=='SCALE'][0];sc_.inputs['Scale'].default_value=2.6
P=[]
for i in range(15): c=vec();r=val(1);P.append((c,r))
F=None
for c,r in P:
    f=M('SUBTRACT',1,M('DIVIDE',V('DISTANCE',p,c.outputs[0]),r))
    if F is None: F=f
    else: q=n('ShaderNodeMath');q.operation='SMOOTH_MAX';L(F,q.inputs[0]);L(f,q.inputs[1]);q.inputs[2].default_value=.18;F=q.outputs[0]
det=noise(moved,.95,5,.62,3.).outputs[0];F2=M('ADD',F,M('MULTIPLY',M('SUBTRACT',det,.52),1.75));thin=val(1);dens=M('MULTIPLY',M('MULTIPLY',F2,4.5,cl=True),thin)
heat=val(1);h=M('MULTIPLY',M('ADD',M('MULTIPLY',F2,1.7),M('MULTIPLY',M('SUBTRACT',noise(moved,.7,4,.6,9.).outputs[0],.55),2.4)),heat,cl=True)
ramp=n('ShaderNodeValToRGB');L(h,ramp.inputs[0]);e=ramp.color_ramp.elements;e[0].position=.10;e[0].color=(0,0,0,1);e[1].position=1;e[1].color=(1,.80,.42,1)
for x,c in((.30,(.25,.022,.002,1)),(.55,(.9,.17,.02,1)),(.78,(1,.46,.10,1))): q=e.new(x);q.color=c
vol=n('ShaderNodeVolumePrincipled');L(dens,vol.inputs['Density']);dark=n('ShaderNodeMix');dark.data_type='RGBA';L(noise(moved,.5,2,.5,5.).outputs[0],dark.inputs[0]);dark.inputs[6].default_value=(.09,.075,.065,1);dark.inputs[7].default_value=(.42,.36,.30,1);L(dark.outputs[2],vol.inputs['Color']);vol.inputs['Anisotropy'].default_value=.25
L(ramp.outputs[0],vol.inputs['Emission Color']);es=val(0);L(M('MULTIPLY',M('MULTIPLY',dens,es),M('POWER',M('MAXIMUM',h,.0001),1.5)),vol.inputs['Emission Strength']);out=n('ShaderNodeOutputMaterial');L(vol.outputs[0],out.inputs['Volume'])
bpy.ops.mesh.primitive_cube_add(size=1,location=(0,52,18));box=bpy.context.object;box.scale=(30,18,18);box.data.materials.append(m)
S=[(Vector((R.gauss(0,1),R.gauss(0,.8),abs(R.gauss(.3,.8)))).normalized(),R.uniform(.55,1.),R.uniform(.7,1.15),R.uniform(0,.12)) for _ in range(15)];S=[(Vector((d.x*1.5,d.y,.10+.2*R.random())),b,c,l) if i<6 else (d,b,c,l) for i,(d,b,c,l) in enumerate(S)]   # six of them race along the ground as a skirt
fl=D.lights.new('flash','POINT');fl.color=(1,.55,.22);fl.shadow_soft_size=1.5;fo=D.objects.new('flash',fl);sc.collection.objects.link(fo);fo.location=G+Vector((0,-1.5,2.5))
# ---- what flies: earth, splinters, both wheels, the barrel
dm=D.materials.new('dirt');dm.use_nodes=True;dm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.045,.032,.022,1);dm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1
bits=[]
for i in range(70):
    me=D.meshes.new('d');sl=R.random()<.3;s=R.uniform(.05,.19);v=[Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized()*s*(1 if not sl else 1) for _ in range(9)];v=[Vector((q.x*(.35 if sl else 1),q.y*(.35 if sl else 1),q.z*(5 if sl else 1))) for q in v]
    import bmesh;bm=bmesh.new();[bm.verts.new(q) for q in v];bmesh.ops.convex_hull(bm,input=bm.verts);bm.to_mesh(me);bm.free();me.materials.append(dm);o=D.objects.new('bit',me);sc.collection.objects.link(o);a=R.uniform(0,6.28);sp=R.uniform(4,15);bits.append((o,Vector((math.cos(a)*sp,math.sin(a)*sp*.6-2,R.uniform(5,17))),Vector((R.gauss(0,1),R.gauss(0,1),R.gauss(0,1))).normalized(),R.uniform(4,14)))
root=[o for o in D.objects if o.name=='town_field_gun'][0];kid={o.name:o for o in root.children_recursive};fly=[]
for nm,vel,ax,sp in(('wheel_right_geo',(-5.2,-6.,7.5),(.25,1,.1),6.),('wheel_left_geo',(4.4,-2.,9.),(1,.3,.2),7.),('barrel_geo',(-1.6,-1.,6.2),(.2,1,.4),-3.2),('cradle_geo',(2.,1.,4.),(1,.2,0),3.)):
    o=kid[nm];W=o.matrix_world.copy();o.parent=None;o.matrix_world=W;bc=W@(sum((Vector(b) for b in o.bound_box),Vector())/8);fly.append((o,W,bc,Vector(vel),Vector(ax).normalized(),sp))
car=kid['carriage_geo'];CW=car.matrix_world.copy();car.parent=None;car.matrix_world=CW
r=sc.render;r.use_border=r.use_crop_to_border=True;x0,x1,y0,y1=.20,.70,.235,.56;r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y=x0,x1,1-y1,1-y0;r.resolution_x=780;r.resolution_y=1688;r.resolution_percentage=int(A.get('pc',120));r.use_motion_blur=False;r.use_persistent_data=True;r.threads_mode='FIXED';r.threads=4
r.image_settings.media_type='MULTI_LAYER_IMAGE';r.image_settings.file_format='OPEN_EXR_MULTILAYER';r.image_settings.color_depth='16'
cy.samples=int(A.get('spp',24));cy.use_adaptive_sampling=True;cy.adaptive_threshold=.05;cy.use_denoising=True;cy.volume_bounces=2;cy.max_bounces=5;cy.diffuse_bounces=1;cy.transparent_max_bounces=12;cy.sample_clamp_indirect=6
if hasattr(cy,'volume_biased'): cy.volume_biased=True
cy.volume_step_rate=float(A.get('step',1.6));cy.volume_max_steps=128
t0=time.time()
for k in [int(x) for x in A['ids'].split(',')]:
    f=f"/tmp/lab/out/c_models/r/{A['o']}_{k+1:03d}.exr"
    if os.path.exists(f) and not A.get('force'): continue
    s=max(0,k)/20+.02;on=k>=0;box.hide_render=not on;T.node.outputs[0].default_value=s;gr=1-math.exp(-s*4.2)
    rise.inputs[0].default_value=-1.1*s;rise.inputs[2].default_value=2.2*gr+1.0*s
    for (c,rv),(d,b,q,l) in zip(P,S):
        u=max(0,s-l);g_=1-math.exp(-u*4.2);R_=(.5+2.0*g_+.32*u)*q;at=G+Vector((0,0,1.4))+d*(2.7*g_*b+.22*u)+Vector((-1.1*u,0,(1.5*g_+1.15*u) if d.z>.31 else -.7*g_));[setattr(c.inputs[i],'default_value',at[i]) for i in range(3)];rv.node.outputs[0].default_value=max(.05,R_)
    thin.node.outputs[0].default_value=7.5*math.exp(-s*.38)+.3;heat.node.outputs[0].default_value=1.35*math.exp(-s*2.1);es.node.outputs[0].default_value=15*math.exp(-s*1.0);fl.energy=(42000*math.exp(-s*7)+7000*math.exp(-s*2.2)) if on else 0
    for o,v,ax,sp in bits: o.hide_render=not on;at=G+Vector((0,0,.8))+v*s*(1-.12*s)+Vector((0,0,-4.9*s*s));o.location=at;o.rotation_mode='QUATERNION';o.rotation_quaternion=Quaternion(ax,sp*s);o.hide_render=not on or at.z<8.5
    if on:
        for o,W,bc,v,ax,sp in fly:
            u=s;at=bc+v*u+Vector((0,0,-4.9*u*u));o.matrix_world=Matrix.Translation(at)@Quaternion(ax,sp*u).to_matrix().to_4x4()@Matrix.Translation(-bc)@W
        car.hide_render=k>=4;fly[3][0].hide_render=k>=4        # by now they are deep in the smoke; their flat plates only showed through as see-through shapes
        z=min(1,s*2.5);car.matrix_world=Matrix.Translation(Vector((.3*z,0,.5*math.sin(z*math.pi))))@Matrix.Translation(G)@Matrix.Rotation(-.42*z,4,'Y')@Matrix.Rotation(.30*z,4,'X')@Matrix.Translation(-G)@CW
    r.filepath=f;bpy.ops.render.render(write_still=True);print('FRAME',k,round(time.time()-t0,1),flush=True)
