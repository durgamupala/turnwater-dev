import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; nh=arm.matrix_world@arm.data.bones['neck_01'].head_local
o=[o for o in bpy.data.objects if o.name.startswith('hide_coat_ama_long') and 'cuff' not in o.name][0]
P=[o.matrix_world@v.co for v in o.data.vertices]
near=[p for p in P if abs(p.x-nh.x)<0.03]
f=max((p.z for p in near if p.y<nh.y-0.03),default=0); b=max((p.z for p in near if p.y>nh.y+0.03),default=0)
print('COLLAR',a[0],'neck z',round(nh.z,3),'y',round(nh.y,3),'top -y side',round(f,3),'top +y side',round(b,3))
