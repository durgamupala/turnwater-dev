import bpy,glob,os,math,mathutils
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; i=0; info=[]
for a in 'flower_heliophila flower_ursinia flower_empodium flower_gazania periwinkle_plant food_apple_01 food_pears_asian_01 wooden_cutting_board jug_01 ceramic_vase_02 ceramic_vase_04 metal_jug tea_set_01 wooden_bowl_01 pot_enamel_01'.split():
    b=set(S.objects); bpy.ops.import_scene.gltf(filepath=f'/tmp/w11/ph/{a}/{a}.gltf'); n=[o for o in S.objects if o not in b]; bpy.context.view_layer.update()
    ms=[o for o in n if o.type=='MESH']; P=[o.matrix_world@mathutils.Vector(c) for o in ms for c in o.bound_box]; lo=[min(p[k] for p in P) for k in range(3)]; hi=[max(p[k] for p in P) for k in range(3)]
    print(a,'size',[round(hi[k]-lo[k],3) for k in range(3)],[(o.name,sum(len(p.vertices)-2 for p in o.data.polygons),[round(x,2) for x in o.matrix_world.translation]) for o in ms][:8])
    s=1/max(hi[k]-lo[k] for k in range(3)); e=bpy.data.objects.new('e',None); S.collection.objects.link(e)
    for o in n:
        if not o.parent: o.parent=e
    e.scale=(s,)*3; e.location=((i%5)*1.25-(lo[0]+hi[0])/2*s,-(i//5)*0-(lo[1]+hi[1])/2*s,-(i//5)*1.2-lo[2]*s); i+=1
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=6.4; o=bpy.data.objects.new('c',c); S.collection.objects.link(o); d=mathutils.Vector((0,-1,.55)).normalized(); o.location=mathutils.Vector((2.5,0,-.75))+d*20; o.rotation_euler=d.to_track_quat('Z','Y').to_euler(); S.camera=o
w=bpy.data.worlds.new('w'); S.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
l=bpy.data.lights.new('s','SUN'); l.energy=2; q=bpy.data.objects.new('s',l); q.rotation_euler=(.6,-.6,0); S.collection.objects.link(q)
S.render.engine='CYCLES'; S.cycles.samples=16; S.cycles.use_denoising=True; S.view_settings.view_transform='Standard'; S.view_settings.exposure=-.8; S.render.resolution_x=1800; S.render.resolution_y=1150; S.render.filepath='/tmp/w11/sheet.jpg'; S.render.image_settings.file_format='JPEG'; bpy.ops.render.render(write_still=True)
