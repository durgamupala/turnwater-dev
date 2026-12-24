# real sandbags: a flat cloth case blown up by its filling, let fall on the ground and pressed by the one above (Blender cloth). v/bin/python sacks.py <out .npz> [n]
import bpy,bmesh,sys,math,random,numpy as np
from mathutils import noise as mn,Vector
PR,PV,PF,TOP=[float(x) for x in sys.argv[3].split(',')];out=sys.argv[1];K=int(sys.argv[2]) if len(sys.argv)>2 else 7;bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.gravity=(0,0,-3);D={}
def coll(o,fr=20): o.modifiers.new('c','COLLISION');o.collision.thickness_outer=.004;o.collision.cloth_friction=fr
for k in range(K):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    r=random.Random(k*7+1);L,Wd=.74*r.uniform(.96,1.03),.45*r.uniform(.95,1.04);nx,ny=66,40;bm=bmesh.new();G=[[[None]*(ny+1) for _ in range(nx+1)] for _ in(0,1)]
    for i in range(nx+1):
        for j in range(ny+1):
            x,y=(i/nx-.5)*L,(j/ny-.5)*Wd;e=min(i,nx-i,j,ny-j);t=0 if e==0 else .012+.05*math.sin(math.pi*i/nx)**.5*math.sin(math.pi*j/ny)**.5
            for s in(0,1):
                if e==0 and s==1: G[1][i][j]=G[0][i][j];continue
                G[s][i][j]=bm.verts.new((x,y,.10+(t if s else -t)+.004*mn.noise(Vector((x*14,y*14,k*9+s)))))
    for s in(0,1):
        for i in range(nx):
            for j in range(ny): q=(G[s][i][j],G[s][i+1][j],G[s][i+1][j+1],G[s][i][j+1]);bm.faces.new(q if s else q[::-1])
    me=bpy.data.meshes.new('s');bm.to_mesh(me);uv=np.array([[(v.co.x),(v.co.y)] for v in bm.verts],'f4');bm.free();o=bpy.data.objects.new('s',me);sc.collection.objects.link(o)
    m=o.modifiers.new('cl','CLOTH');s=m.settings;s.quality=7;s.mass=.004;s.tension_stiffness=s.compression_stiffness=22;s.shear_stiffness=8;s.bending_stiffness=.12;s.tension_damping=s.compression_damping=8;s.use_pressure=True;s.uniform_pressure_force=PR;s.use_pressure_volume=PV>0;s.target_volume=PV;s.pressure_factor=PF;s.shrink_min=0;s.air_damping=2;m.collision_settings.use_self_collision=False;m.collision_settings.distance_min=.008;m.collision_settings.collision_quality=3
    f=bpy.data.meshes.new('f');f.from_pydata([(-2,-2,0),(2,-2,0),(2,2,0),(-2,2,0)],[],[(0,1,2,3)]);fo=bpy.data.objects.new('f',f);sc.collection.objects.link(fo);coll(fo)
    # two sacks lie on it: their undersides are not quite flat
    bm=bmesh.new();bmesh.ops.create_grid(bm,x_segments=40,y_segments=24,size=1);
    for v in bm.verts: v.co.x*=.6;v.co.y*=.4;v.co.z=-.020*math.cos((v.co.x+r.uniform(-.004,.004))*math.pi/.31)*1.0+.010*mn.noise(v.co*6+Vector((k,0,0)))
    bmesh.ops.reverse_faces(bm,faces=bm.faces);p=bpy.data.meshes.new('p');bm.to_mesh(p);bm.free();po=bpy.data.objects.new('p',p);sc.collection.objects.link(po);coll(po);po.location.z=.42;po.keyframe_insert('location',frame=1);po.location.z=TOP+.03;po.keyframe_insert('location',frame=30);po.location.z=TOP;po.keyframe_insert('location',frame=45)
    sc.frame_start=1;sc.frame_end=60;m.point_cache.frame_end=60
    for fr in range(1,56): sc.frame_set(fr)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();c=np.empty(len(e.vertices)*3,'f4');e.vertices.foreach_get('co',c);c=c.reshape(-1,3);c[:,2]-=c[:,2].min();c[:,:2]-=(c[:,:2].max(0)+c[:,:2].min(0))/2;F=np.array([p.vertices[:] for p in e.polygons],'i4');D[f'v{k}']=c;D[f'f{k}']=F;D[f'u{k}']=uv;print(k,np.ptp(c,0).round(3),flush=True)
D['n']=np.array(K);np.savez_compressed(out,**D)
