import bpy,sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]);O=bpy.data.objects
for n in sys.argv[3].split(','):
    if n in O: bpy.data.objects.remove(O[n],do_unlink=True)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
