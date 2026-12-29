# hsee.py FIG.glb OUT.jpg "(az,...)" cy dist lens : the figure as bound, with its pictures, in soft daylight
import bpy,sys,math,cv2,numpy as np; from mathutils import Vector
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.gltf(filepath=sys.argv[1]); sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=24; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; W,H=eval(sys.argv[7]) if len(sys.argv)>7 else (600,760); sc.render.resolution_x,sc.render.resolution_y=W,H
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=.55; w.node_tree.nodes['Background'].inputs[0].default_value=(.8,.9,1,1); s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sc.collection.objects.link(s); s.data.energy=3.2; s.data.angle=.05; s.rotation_euler=(math.radians(52),0,math.radians(-38)); c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; cy,dist,c.data.lens=map(float,sys.argv[4:7]); r=[]
for az in eval(sys.argv[3]):
    t=math.radians(az); c.location=(math.sin(t)*dist,-.03-math.cos(t)*dist,cy+.02); c.rotation_euler=(Vector((0,-.03,cy))-c.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=f'/tmp/_g{id(sys)}.png'; bpy.ops.render.render(write_still=True); r.append(cv2.imread(sc.render.filepath))
cv2.imwrite(sys.argv[2],np.hstack(r))
