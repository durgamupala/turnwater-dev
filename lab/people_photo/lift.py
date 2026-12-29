# lift.py IN.glb OUT.npz face|hand [yaw] : finds the face (or hand) marks in a straight-on picture of a sculpt and puts them back on its surface
import bpy,sys,math,numpy as np,mathutils; from mathutils.bvhtree import BVHTree; from glb import read; import lm
f,o,kind=sys.argv[1:4]; yaw=math.radians(float(sys.argv[4]) if len(sys.argv)>4 else 0); V,N,uv,F,g=read(f)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f); S=bpy.context.scene; c=(V.max(0)+V.min(0))/2; r=np.ptp(V,0).max()*1.05
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1); w.node_tree.nodes['Background'].inputs[1].default_value=1.0
S.render.engine='CYCLES'; S.cycles.samples=16; S.cycles.use_denoising=True; S.view_settings.view_transform='Standard'; S.render.resolution_x=S.render.resolution_y=1024; S.render.image_settings.file_format='PNG'
d=np.array([math.sin(yaw),0,math.cos(yaw)]); cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); S.collection.objects.link(cam); S.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=r; b=lambda p:mathutils.Vector((p[0],-p[2],p[1])); D=b(d); cam.location=b(c+d*r*2); cam.rotation_euler=(-D).to_track_quat('-Z','Y').to_euler(); cam.data.clip_end=r*9
S.render.filepath=o[:-4]+'.png'; bpy.ops.render.render(write_still=True); L=getattr(lm,kind)(o[:-4]+'.png'); assert L is not None,'no marks'
t=BVHTree.FromPolygons(V.tolist(),F.tolist()); rt=np.array([math.cos(yaw),0,-math.sin(yaw)]); P=[]
for q in L: p=c+d*r*2+rt*(q[0]/1024-.5)*r+np.array([0,1,0])*(.5-q[1]/1024)*r; h=t.ray_cast(p.tolist(),(-d).tolist())[0]; P.append(h if h is not None else [np.nan]*3)
P=np.array(P,float); np.savez(o,P=P,L=L[:,:2]); print(np.isnan(P).any(1).sum(),'missed of',len(P))
if kind=='face': print('pupils',P[468].round(3),P[473].round(3),'chin',P[152].round(3),'brow',P[10].round(3))
