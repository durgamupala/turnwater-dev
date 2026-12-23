import bpy,glob,sys
for f in sorted(glob.glob('/home/user/bk/mo/*/*.blend')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(f) as (a,b): b.objects=a.objects
    print(f.split('/')[-1],[(o.name,[round(x,1) for x in o.dimensions],len(o.data.polygons)) for o in b.objects if o and o.type=='MESH'][:7])
