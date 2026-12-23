import sys,math;sys.path.insert(0,'/tmp/lab/out/c_models/s')
import bpy;from mathutils import *
bpy.ops.wm.open_mainfile(filepath='/tmp/lab/kitchen/outside.blend');sc=bpy.context.scene
for o in list(bpy.data.objects):
    if o.name.split('.')[0] not in('sun','cam'): bpy.data.objects.remove(o)
old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath='/tmp/lab/kitchen/civ_u.glb');N=[o for o in bpy.data.objects if o not in old]
arm=[o for o in N if o.type=='ARMATURE'][0];ms=[o for o in N if o.type=='MESH' and 'Ico' not in o.name]

PB=arm.pose.bones
def aim(n,d):
    b=PB[n];bpy.context.view_layer.update();M=arm.matrix_world@b.matrix;h=M.translation.copy();cur=(arm.matrix_world@PB[n].tail-h).normalized();r=cur.rotation_difference(Vector(d).normalized()).to_matrix().to_4x4();b.matrix=arm.matrix_world.inverted()@(Matrix.Translation(h)@r@Matrix.Translation(-h)@M);bpy.context.view_layer.update()
aim('upperarm_l',(.55,-.25,.80));aim('lowerarm_l',(.10,-.35,.95));aim('hand_l',(-.05,-.3,.95))       # up to the string
aim('upperarm_r',(-.62,-.30,-.55));aim('lowerarm_r',(-.25,-.55,.80));aim('hand_r',(-.35,-.3,.90))     # a small wave
aim('thigh_l',(.10,-.10,-1));aim('calf_l',(.06,.05,-1));aim('thigh_r',(-.06,.05,-1));aim('calf_r',(-.02,.05,-1))
aim('Head',(.02,-.22,1));PB['Head'].scale=(1.52,1.52,1.52);PB['neck_01'].scale=(.95,.80,.95);PB['spine_03'].scale=(.88,.86,.66)
for q_ in 'lr': PB['thigh_'+q_].scale=(.86,.80,.86);PB['upperarm_'+q_].scale=(.9,.86,.9)
root=arm
while root.parent: root=root.parent
root.scale=(.70,.70,.70);bpy.context.view_layer.update()
A=sys.argv[1] if len(sys.argv)>1 else 'near'
cam=sc.camera;cam.location=(0,-6,.7);cam.rotation_euler=(math.radians(90),0,0);cam.data.angle=.27;cam.data.dof.use_dof=False
sc.render.engine='CYCLES';cy=sc.cycles;cy.device='CPU';cy.samples=48;cy.use_denoising=True;r=sc.render;r.use_border=False;r.film_transparent=True;r.resolution_x=360;r.resolution_y=560;r.resolution_percentage=100;r.use_motion_blur=False
f=bpy.data.lights.new('fill','SUN');f.energy=1.2;f.color=(.8,.9,1);fo=bpy.data.objects.new('fill',f);sc.collection.objects.link(fo);fo.rotation_euler=(math.radians(60),0,.3)
for o in N:
    if o.type=='MESH' and o not in ms: o.hide_render=True
r.image_settings.media_type='IMAGE';r.image_settings.file_format='PNG';r.image_settings.color_mode='RGBA';r.image_settings.color_depth='8';sc.view_settings.view_transform='Standard';r.filepath='/tmp/lab/kitchen/girl.png';print(bpy.ops.render.render(write_still=True))
