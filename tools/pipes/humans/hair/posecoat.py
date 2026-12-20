# Ama dressed rig -> coat points rest + arms-down (game pose) for coil_cards --collide (20 Dec face thread round 5)
#   blender -b -P posecoat.py -- DRESSED_RIG.glb OUT.npz ANGLE_DEG
# pose dressed rig arms down by ANG deg, dump posed + rest coat verts/normals (world) to npz
import bpy,sys,numpy as np
from mathutils import Matrix
a=sys.argv[sys.argv.index('--')+1:]; GLB,OUT,ANG=a[0],a[1],float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB)
arm=next(o for o in bpy.data.objects if o.type=='ARMATURE')
bn=[b.name for b in arm.data.bones]; print([b for b in bn if 'arm' in b or 'clav' in b])
def dump(tag):
  dg=bpy.context.evaluated_depsgraph_get(); P=[];N=[]
  for o in bpy.data.objects:
    if o.type!='MESH' or not o.name.startswith(('hide_coat','belt')): continue
    e=o.evaluated_get(dg); m=e.to_mesh(); mw=o.matrix_world
    v=np.array([mw@x.co for x in m.vertices]); n=np.array([(mw.to_3x3()@x.normal).normalized() for x in m.vertices])
    P.append(v);N.append(n); e.to_mesh_clear()
  return np.concatenate(P),np.concatenate(N)
hand=lambda s:(arm.matrix_world@arm.pose.bones['hand_'+s].head)
P0,N0=dump('rest'); h0={s:hand(s).copy() for s in 'lr'}
for s in 'lr':
  pb=arm.pose.bones['upperarm_'+s]
  for sg in (1,-1):
    pb.rotation_mode='XYZ'
    # rotate about world forward (y) axis, in bone-local terms
    R=Matrix.Rotation(np.radians(ANG)*sg*(1 if s=='l' else -1),4,'Y')
    M=arm.matrix_world@pb.matrix; loc=M.translation.copy()
    Mn=Matrix.Translation(loc)@R@Matrix.Translation(-loc)@M
    old=pb.matrix.copy(); pb.matrix=arm.matrix_world.inverted()@Mn; bpy.context.view_layer.update()
    if hand(s).z<h0[s].z-0.2: break
    pb.matrix=old; bpy.context.view_layer.update()
  print(s,'hand z',h0[s].z,'->',hand(s).z)
P1,N1=dump('posed')
np.savez(OUT,P0=P0,N0=N0,P1=P1,N1=N1); print('pts',len(P0),P0.min(0),P0.max(0))
