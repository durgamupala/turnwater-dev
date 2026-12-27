import bpy
bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene
for w,low in (('coast_rocks_03',40000),('coast_land_rocks_02',15000),('coast_land_rocks_03',15000),('coast_rocks_05',8000),('sand_rocks_small_01',9000),('coastal_cliff_02',16000),('modular_wooden_pier',11000)):
    a=set(S.objects); bpy.ops.import_scene.gltf(filepath=f'/tmp/ph3/{w}/{w}.gltf'); N=[o for o in S.objects if o not in a]; bpy.context.view_layer.update()
    O=[o for o in N if o.type=='MESH']
    for o in O: m=o.matrix_world.copy(); o.parent=None; o.data.transform(m); o.matrix_world.identity()
    [bpy.data.objects.remove(o) for o in N if o not in O]
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in O]; bpy.context.view_layer.objects.active=O[0]
    if len(O)>1: bpy.ops.object.join()
    h=bpy.context.object; h.name=w+'_hi'; l=h.copy(); l.data=h.data.copy(); l.name=w+'_lo'; S.collection.objects.link(l); n=sum(len(p.vertices)-2 for p in l.data.polygons); d=l.modifiers.new('d','DECIMATE'); d.ratio=min(1,low/n); bpy.context.view_layer.objects.active=l; bpy.ops.object.select_all(action='DESELECT'); l.select_set(True); bpy.ops.object.modifier_apply(modifier='d'); print('LOW',w,n,sum(len(p.vertices)-2 for p in l.data.polygons),flush=True)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/w14/lib.blend')
