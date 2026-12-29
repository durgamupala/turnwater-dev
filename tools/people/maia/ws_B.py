# picture of the wrapped head beside the sculpt, plain clay
import bpy,sys,math,numpy as np; from mathutils import Vector
d=np.load(sys.argv[1]); out=sys.argv[2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
def ob(V,F,x,c):
    me=bpy.data.meshes.new('m'); me.from_pydata(np.c_[V[:,0]+x,-V[:,2],V[:,1]].tolist(),[],F.tolist()); me.polygons.foreach_set('use_smooth',[True]*len(F)); o=bpy.data.objects.new('m',me); bpy.context.collection.objects.link(o); m=bpy.data.materials.new('c'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=.6; me.materials.append(m)
ob(d['V'][d['vi']],d['Q'],0,(.6,.42,.33)); ob(d['SV'],d['SF'],5,(.5,.5,.5)); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=10; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=500,620; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=.35; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sc.collection.objects.link(s); s.data.energy=3; s.rotation_euler=(math.radians(50),0,math.radians(-40)); c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; c.data.lens=85*(2.2 if len(sys.argv)>5 else 1); import cv2; r=[]
for x in((0,5) if len(sys.argv)<5 else (0,)):
    q=[]
    for az in (eval(sys.argv[3]) if len(sys.argv)>3 else (0,40,90,130,180)):
        t=math.radians(az); c.location=(x+math.sin(t)*1.1,-.06-math.cos(t)*1.1,1.57); c.rotation_euler=(Vector((x,-.06,1.55))-c.location).to_track_quat('-Z','Y').to_euler(); 
        for o in bpy.data.objects:
            if o.type=='MESH': o.hide_render=abs(o.data.vertices[0].co.x-x)>1
        sc.render.filepath='/tmp/_wB.png'; bpy.ops.render.render(write_still=True); q.append(cv2.imread('/tmp/_wB.png'))
    r.append(np.hstack(q))
cv2.imwrite(out,np.vstack(r))
