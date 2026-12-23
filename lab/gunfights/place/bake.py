# our weapons and their iron cart as light models for the live scene: one colour picture each (paint, wear and the dark in the corners), metal kept apart
import sys,os;sys.path.insert(0,'/home/user/bk/wp')
import weapons as WP
from L import *
A=dict(x.split('=') for x in sys.argv[1:]);OUT=A.get('out','/home/user/turnwater-dev/game/public/next/plate/');SZ=int(A.get('sz',1024))
def cart(name,M_):
    g=MB();R=random.Random(3)
    for i in range(6): x=-1.13+i*.452;g.box((x,.35,1.12+R.uniform(-.03,.03)),(.44,.05,1.75+R.uniform(-.08,.08)),3,(.1,0,R.uniform(-.01,.01)))
    for z in(.45,1.12,1.8): g.box((0,.35+(1.12-z)*.1+.04,z),(2.72,.05,.13),1,(.1,0,0));g.rivets((-1.3,.42+(1.12-z)*.1,z),(1.3,.42+(1.12-z)*.1,z),.15,.022,1,(0,1,0))
    for x in(-.9,.9): g.box((x,.41,1.12),(.12,.04,1.8),1,(.1,0,0));g.beam((x,.30,1.75),(x,-1.1,.62),.07,0,.09)
    g.box((0,.40,1.45),(.62,.04,.11),1,(.1,0,0));g.box((0,.425,1.45),(.5,.02,.05),5,(.1,0,0))
    for i in range(7): g.box((0,.2-i*.21,.60),(2.0+R.uniform(-.06,.06),.195,.06),0)
    for s in(-1,1):
        X=s*1.16;g.lathe([(.47,-.04),(.53,-.04),(.53,.04),(.47,.04),(.47,-.04)],Tx((X,-.3,.55)),36,0);g.lathe([(.53,-.045),(.55,-.045),(.55,.045),(.53,.045)],Tx((X,-.3,.55)),36,1);g.lathe([(0,-.11),(.07,-.1),(.09,0),(.07,.1),(0,.11)],Tx((X,-.3,.55)),16,1)
        for k in range(10): t=PI*k/5;c,q=math.cos(t),math.sin(t);g.cyl((X,-.3+c*.07,.55+q*.07),(X,-.3+c*.49,.55+q*.49),.026,.02,8,0)
        g.beam((s*.7,-1.2,.62),(s*.7,-2.0,.95),.06,0)
    g.cyl((-1.2,-.3,.55),(1.2,-.3,.55),.045,n=10,m=1);return g.mesh(name,M_,None,.006)
WP.cart=cart;Tx=WP.Tx;PI=math.pi
for k in A.get('w','mg,gun,cart').split(','):
    reset();import L;L._img.clear();mm=WP.mats();sc=bpy.context.scene;o=getattr(WP,k)(k,mm)
    if k=='cart':
        for n in mm[3].node_tree.nodes: pass
    for s in mm: s.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=0;[s.node_tree.links.remove(l) for l in list(s.node_tree.nodes['Principled BSDF'].inputs['Metallic'].links)]
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
    me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles)
    if n>9000: d=o.modifiers.new('d','DECIMATE');d.ratio=9000/n;bpy.ops.object.modifier_apply(modifier='d')
    bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.003);bpy.ops.object.mode_set(mode='OBJECT')
    im=bpy.data.images.new('bake',SZ,SZ);ao=bpy.data.images.new('ao',SZ,SZ)
    r=sc.render;r.engine='CYCLES';sc.cycles.samples=24;r.bake.margin=4;r.bake.use_pass_direct=r.bake.use_pass_indirect=False;r.bake.use_pass_color=True
    bpy.ops.mesh.primitive_plane_add(size=20,location=(0,0,-.01));o2=bpy.context.object;bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
    w=bpy.data.worlds.new('w');sc.world=w
    for im_,ty in((im,'DIFFUSE'),(ao,'AO')):
        for s in mm: t=s.node_tree.nodes.new('ShaderNodeTexImage');t.image=im_;s.node_tree.nodes.active=t
        bpy.ops.object.bake(type=ty)
    a=np.array(im.pixels[:]).reshape(SZ,SZ,4);b=np.array(ao.pixels[:]).reshape(SZ,SZ,4);a[...,:3]*=(.25+.75*b[...,:3]);from PIL import Image
    Image.fromarray((np.clip(a[::-1,:,:3],0,1)*255).astype('u1')).save(f'{OUT}w_{k}.webp',quality=86)
    bpy.data.objects.remove(o2);keep=[0 if m.name in('w_steel','w_brass') else 1 for m in mm];ix=np.zeros(len(me.polygons),int);me.polygons.foreach_get('material_index',ix);me.materials.clear()
    for q in('metal','paint'): me.materials.append(bpy.data.materials.new(q))
    me.polygons.foreach_set('material_index',np.array(keep)[ix]);me.calc_loop_triangles();print(k,len(me.loop_triangles))
    bpy.ops.export_scene.gltf(filepath=f'{OUT}w_{k}.glb',use_selection=True,export_yup=True,export_materials='EXPORT')
