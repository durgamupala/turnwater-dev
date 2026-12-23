SX,SY=tosun.x/tosun.z,tosun.y/tosun.z
from bpy_extras.object_utils import world_to_camera_view as wv
show=[q for q in A.get('show','').split('+') if q]
for n,os_ in SETS.items():
    for o in os_: o.hide_render=n not in show
n0=A.get('o','town');r.filepath=B+f'out_{n0}.exr';bpy.ops.render.render(write_still=True)
if 'sky' in A:
    e0=L.energy;s0=c.samples;L.energy=0;c.samples=max(16,s0//2);r.resolution_percentage=50;r.filepath=B+f'out_{n0}_sky.exr';bpy.ops.render.render(write_still=True);L.energy=e0;c.samples=s0;r.resolution_percentage=100;r.use_border=True;r.use_crop_to_border=False
    for n,os_ in SETS.items():
        for q in SETS: 
            for o in SETS[q]: o.hide_render=q!=n
        bpy.context.view_layer.update();P_=[wv(sc,cam,o.matrix_world@Vector(b)+Vector((dx,dy,dz))) for o in os_ for b in o.bound_box for dx,dy,dz in((0,0,0),(-SX*min(9,(o.matrix_world@Vector(b)).z),-SY*min(9,(o.matrix_world@Vector(b)).z),-(o.matrix_world@Vector(b)).z))]
        r.border_min_x=max(0,min(p.x for p in P_)-.03);r.border_max_x=min(1,max(p.x for p in P_)+.03);r.border_min_y=max(0,min(p.y for p in P_)-.02);r.border_max_y=min(1,max(p.y for p in P_)+.02);r.filepath=B+f'out_{n0}_{n}.exr';bpy.ops.render.render(write_still=True);print('set',n,r.border_min_x,r.border_max_x,r.border_min_y,r.border_max_y,flush=True)
