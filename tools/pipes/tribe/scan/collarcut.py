# clean collar top: bisect the coat near the neck with a smooth tilted plane, drop what is above (wavy/notched rim -> straight edge)
import bpy,sys,math,bmesh
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=a[:2]; ZB=float(a[2]); ZF=float(a[3]); RAD=float(a[4]) if len(a)>4 else 0.16
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; nh=arm.matrix_world@arm.data.bones['neck_01'].head_local
o=bpy.data.objects['hide_coat_ama_long']; mw=o.matrix_world; mi=mw.inverted()
# back = +y; plane z = ZF + (ZB-ZF)*(y-(nh.y-0.07))/0.14
k=(ZB-ZF)/0.14; p0=Vector((nh.x, nh.y, (ZB+ZF)/2)); n=Vector((0,-k,1)).normalized()
bm=bmesh.new(); bm.from_mesh(o.data)
geom=[f for f in bm.faces if math.hypot((mw@f.calc_center_median()).x-nh.x,(mw@f.calc_center_median()).y-nh.y) < RAD and (mw@f.calc_center_median()).z > min(ZB,ZF)-0.06]
gv=set(v for f in geom for v in f.verts); ge=set(e for f in geom for e in f.edges)
lp=mi@p0; ln=(mi.to_3x3().inverted().transposed()@n).normalized()
r=bmesh.ops.bisect_plane(bm, geom=list(gv)+list(ge)+geom, plane_co=lp, plane_no=ln, clear_outer=True)
print('COLLARCUT', len(geom), 'faces near neck; verts now', len(bm.verts))
bm.to_mesh(o.data); bm.free()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
