# the shore again: fine near him (first 9 m), coarse far away, colour 4096
import bpy,glob,mathutils as M,math
bpy.ops.wm.open_mainfile(filepath='/tmp/w14/lib.blend'); h=bpy.data.objects['coast_rocks_03_hi']; bpy.data.objects.remove(bpy.data.objects['coast_rocks_03_lo'])
for i in bpy.data.images:
    if 'coast_rocks_03' in i.name:
        for k in ('diff','nor'):
            q=[f for f in glob.glob('/tmp/ph3/coast_rocks_03/textures/*4k*') if k in f]
            if k in i.name and q: 
                if i.packed_file: i.unpack(method='REMOVE')
                i.filepath=q[0]; i.source='FILE'; i.reload(); print('IMG',i.name,q[0],i.size[:])
l=h.copy(); l.data=h.data.copy(); l.name='coast_rocks_03_lo'; bpy.context.scene.collection.objects.link(l)
m=M.Matrix.Translation((-.4,13.2,-.25))@M.Matrix.Rotation(math.radians(176),4,'Z'); g=l.vertex_groups.new(name='far'); B={}
for v in l.data.vertices:
    p=m@v.co; d=math.hypot(p.x,p.y+2.7); w=min(1,max(0,(d-5)/9)); B.setdefault(round(w,1),[]).append(v.index)
for w,I in B.items(): g.add(I,w,'REPLACE')
d=l.modifiers.new('d','DECIMATE'); n=sum(len(p.vertices)-2 for p in l.data.polygons); d.ratio=105000/n; d.vertex_group='far'; d.vertex_group_factor=2.5; bpy.context.view_layer.objects.active=l; bpy.ops.object.select_all(action='DESELECT'); l.hide_set(False); l.select_set(True); bpy.ops.object.modifier_apply(modifier='d')
near=sum(1 for p in l.data.polygons if math.hypot((m@p.center).x,(m@p.center).y+2.7)<9); print('LOW',len(l.data.polygons),'near',near); bpy.ops.wm.save_as_mainfile(filepath='/tmp/w14/lib.blend')
