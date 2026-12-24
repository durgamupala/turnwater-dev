# the worked-out soldier of the Wall (look.py: folds, straps, kit) as a light model for the street: high shape -> three light meshes and one baked picture. Run like square/runners.py: python3 man.py <a | b> [size]
import sys,os;sys.path.insert(0,'/tmp/lab/out/men')
from look import *
import look
WHO=sys.argv[1];SZ=int(sys.argv[2]) if len(sys.argv)>2 else 1024;G=(.127,)*3
_w=look.wool;look.wool=lambda rgb,name='wool':_w(tuple(x*(.8 if name=='trousers' else 1) for x in G),name)
_c=look.canvas;look.canvas=lambda rgb,name='canvas':_c((.17,.125,.075) if name=='blanket' else rgb,name);wool=look.wool;arm,acts=load();O=bpy.data.objects;sc=bpy.context.scene;arm.animation_data_clear();find_rifle(arm,acts) if RIF[0] is None else None
apply(arm,[(Vector(),Quaternion(),Vector((1,1,1))) for _ in arm.pose.bones])
kind,seed=dict(a=('roll',41),b=('bag',44))[WHO];L=soldier(arm,kind,seed,G);cap=L[-1]
s=part(O['hat_slouch'],np.ones(len(O['hat_slouch'].data.vertices),bool),'slouch',2,arm);rest(s);folds(s,lambda w:np.ones(len(w)),.005,.06,None,seed);s.data.materials.clear();s.data.materials.append(wool(G));s.data.polygons.foreach_set('use_smooth',[True]*len(s.data.polygons))
RI=new_rifle(arm,0)
for o in [o for o in O if o.type=='MESH' and o not in L and o is not s and o is not RI]: bpy.data.objects.remove(o)
def flat(o): # everything but the bones becomes shape
    for m in list(o.modifiers):
        if m.type=='ARMATURE': o.modifiers.remove(m);continue
        with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=m.name)
    M=o.matrix_world.copy();o.parent=None;o.data.transform(M);o.matrix_world=Matrix()
def join(l,name):
    for o in l: flat(o)
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in l];bpy.context.view_layer.objects.active=l[0]
    if len(l)>1: bpy.ops.object.join()
    l[0].name=name;return l[0]
H=[join(L[:-1],'body'),join([cap],'cap'),join([s],'slouch'),join([RI],'rifle')];N0=[int(x) for x in os.environ.get('TRIS','7600,420,460,620').split(',')];low=[]
for h,n in zip(H,N0):
    o=h.copy();o.data=h.data.copy();o.name=h.name.split('.')[0]+'_low';sc.collection.objects.link(o);t=sum(len(p.vertices)-2 for p in o.data.polygons);m=o.modifiers.new('d','DECIMATE');m.ratio=n/t;m.use_collapse_triangulate=True
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d');print(h.name,t,'->',len(o.data.polygons))
    while o.data.uv_layers: o.data.uv_layers.remove(o.data.uv_layers[0])
    o.data.uv_layers.new(name='UVMap');low.append(o)
bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in low];bpy.context.view_layer.objects.active=low[0];bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(62),island_margin=.004,area_weight=.3);bpy.ops.object.mode_set(mode='OBJECT')
I=bpy.data.images.new('bake',SZ,SZ,float_buffer=True);I.colorspace_settings.name='Non-Color';bm_=bpy.data.materials.new('low');bm_.use_nodes=True;t=bm_.node_tree.nodes.new('ShaderNodeTexImage');t.image=I;bm_.node_tree.nodes.active=t
for o in low: o.data.materials.clear();o.data.materials.append(bm_);o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons));o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons))
sc.render.engine='CYCLES';sc.cycles.device='CPU';b=sc.render.bake;b.use_selected_to_active=True;b.cage_extrusion=.03;b.max_ray_distance=.07;b.margin=6
w=sc.world or bpy.data.worlds.new('w');sc.world=w;w.light_settings.distance=.35
def bake(kind,spp,**k):
    out=None;sc.cycles.samples=spp
    for i,(h,o) in enumerate(zip(H,low)):
        for q in H+low: q.hide_render=q not in(h,o) and not(i and q is H[0])
        bpy.ops.object.select_all(action='DESELECT');h.select_set(True);o.select_set(True);bpy.context.view_layer.objects.active=o;b.use_clear=i==0;bpy.ops.object.bake(type=kind,use_clear=i==0,**k)
    a=np.empty(SZ*SZ*4,'f4');I.pixels.foreach_get(a);return a.reshape(SZ,SZ,4)[...,:3].copy()
C=bake('DIFFUSE',4,pass_filter={'COLOR'});A=bake('AO',48);NM=bake('NORMAL',1,normal_space='TANGENT')
if WHO=='a': # under the long coat it is dark, but where a leg shows through the cloth it must not look like a hole
    Z=bake('POSITION',1)[...,2:3]+2.345;A=np.where((Z>.36)&(Z<1.02),np.maximum(A,.74),A)
np.savez('/tmp/man/'+WHO+'.npz',C=C,A=A,N=NM);cav=np.clip(.5+(NM[...,1:2]-.5)*.9+(NM[...,2:3]-.93)*1.2,.2,1.0)/.5
c=np.clip(C*np.clip(A,0,1)**1.15*np.clip(cav,.55,1.35),0,1);s_=np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,1e-6)**(1/2.4)-.055)
from PIL import Image
m_=(C.sum(-1,keepdims=True)>1e-4)*1.
for st in (1,1,1,1,2,2,2,4,4,4,8,8,16,16,32,64):
    a_=sum(np.roll(s_*m_,d,x) for x in(0,1) for d in(-st,st));k_=sum(np.roll(m_,d,x) for x in(0,1) for d in(-st,st));s_=np.where(m_>0,s_,a_/np.maximum(k_,1));m_=np.maximum(m_,(k_>0)*1.)
Image.fromarray((s_[::-1]*255+.5).astype('u1')).save(f'/tmp/man/{WHO}.png');print('baked',C.mean((0,1)),A.mean())
def out(name,l):
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in l];arm.select_set(True)
    for o in l:
        o.parent=arm;o.matrix_parent_inverse=arm.matrix_world.inverted()
        if not any(m.type=='ARMATURE' for m in o.modifiers): m=o.modifiers.new('a','ARMATURE');m.object=arm
    bpy.ops.export_scene.gltf(filepath=f'/tmp/man/{name}.glb',use_selection=True,export_animations=False,export_materials='NONE',export_yup=True)
for o in H: bpy.data.objects.remove(o)
for k,r in (('',1),('_lod1',.36),('_far',.36)):
    if r<1:
        for o in low:
            o.modifiers.clear();m=o.modifiers.new('d','DECIMATE');m.ratio=r;bpy.context.view_layer.objects.active=o
            with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier='d')
    out(WHO+k,low);print(k,[len(o.data.polygons) for o in low])
