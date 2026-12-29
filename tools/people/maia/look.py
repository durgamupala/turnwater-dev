# look.py IN.blend OUT.jpg "az,dist,camz,aimz,lens;..." : quick neutral pictures in one sheet (az 0 = front)
import bpy,sys,math,os,numpy as np
from mathutils import Vector
a=sys.argv[1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.samples=int(os.environ.get('SPP','12')); sc.cycles.use_denoising=True; sc.cycles.max_bounces=3
W,H=[int(x) for x in os.environ.get('RES','400,760').split(',')]; sc.render.resolution_x,sc.render.resolution_y=W,H; sc.view_settings.view_transform='AgX'
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.75,.82,.95,1); w.node_tree.nodes['Background'].inputs[1].default_value=.7
s=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sc.collection.objects.link(s); s.data.energy=3.5; s.data.angle=.03; s.rotation_euler=(math.radians(50),0,math.radians(-40))
bpy.ops.mesh.primitive_plane_add(size=40)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera=cam; ims=[]
for v in a[2].split(';'):
    az,d,cz,aim,lens=[float(x) for x in v.split(',')]; th=math.radians(az); cam.location=(math.sin(th)*d,-math.cos(th)*d,cz); cam.data.lens=lens
    cam.rotation_euler=(Vector((0,0,aim))-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath='/tmp/_l.png'; bpy.ops.render.render(write_still=True)
    import cv2; ims.append(cv2.imread('/tmp/_l.png'))
cv2.imwrite(a[1],np.hstack(ims))
