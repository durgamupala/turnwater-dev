import sys
src=open('/tmp/lab/kitchen/scene2.py').read();exec(compile(src.replace("if __name__=='__main__':","if 0:"),'scene2','exec'));pose(-.35)
kp={'sun','cam','ground'};keep=set(gun.children_recursive)|{gun}
for o in list(bpy.data.objects):
    k=o.name.split('.')[0];r=o
    while r.parent: r=r.parent
    far=o.matrix_world.translation.y>3.3 and o.matrix_world.translation.z>-100
    if k in kp or o in keep or far: continue
    bpy.data.objects.remove(o)
c.data.dof.use_dof=False;bpy.ops.wm.save_as_mainfile(filepath='/tmp/lab/kitchen/outside.blend',compress=False);print('SAVED',len(bpy.data.objects))
