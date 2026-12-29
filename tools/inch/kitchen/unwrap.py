# one place in the light picture for every still thing: unwrap.py IN.blend OUT.blend. Faces nobody can see go first
import bpy,sys,os,numpy as np,bmesh,mathutils
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]))
O=[o for o in bpy.data.objects if o.type=='MESH' and o.get('lit')==1]
X0,X1,Z0,Z1,F,T=10.8,14.8,7.65,12.65,.3,3.05
n0=0;n1=0
for o in O:
    bm=bmesh.new();bm.from_mesh(o.data);n0+=len(bm.faces);kill=[]
    for f in bm.faces:
        c=o.matrix_world@f.calc_center_median();n=f.normal;x,y,z=c.x,c.z,-c.y;nx,ny,nz=n.x,n.z,-n.y;d=o.name=='doorstep'
        k=False
        if not d:
            if x<X0-.03 or x>X1+.03 or y>T+.028: k=True
            if y<F-.028 and not d: k=True
            if (z<Z0-.24 and nz<-.5) : k=o.name!='door_frame'
            if z>Z1+.24 and nz>.5: k=True
            if o.name.startswith('wall') and (z>Z1+.021 or z<Z0-.021) and abs(nz)<.5:
                k=not((12.29<x<13.31 and z<Z0) or(11.64<x<13.16 and z>Z1)) or k
            if o.name.startswith('wall') and abs(nz)>.5 and(Z1+.015<z<Z1+.03 and nz>0): k=True
            if o.name.startswith('wall_w') and o.name in('wall_west',) and nx<-.5: k=True
            if o.name=='wall_east' and nx>.5: k=True
        elif ny<-.5: k=True
        if ny<-.9 and abs(y-F)<.003: k=True   # soles on the floor
        if o.name=='kitchen_ceiling' and ny>.5: k=True
        if k: kill.append(f)
    bmesh.ops.delete(bm,geom=kill,context='FACES');n1+=len(bm.faces);bm.to_mesh(o.data);bm.free()
print('faces',n0,'->',n1)
BIG={'wash1':.8,'wash2':.8,'wash3':.8,'boots':.7,'milk_can':.7,'dustpan':.7,'potato_basket':.6,'clock':.7,'rag_rug':.9,'table':2.3,'stove':1.15,'kitchen_floor':1.25,'bench_west':1.1,'bench_east':1.1,'kitchen_ceiling':.55,'doorstep':.3,'wood_basket':.45,'dresser_basket':.45,'bed':.8,'stove_logs':.6,'dresser':.8,'plate_shelf':1.0,'water_bucket':.7}
bpy.ops.object.select_all(action='DESELECT')
for o in O:
    u=o.data.uv_layers.get('Light') or o.data.uv_layers.new(name='Light');o.data.uv_layers.active=u;o.select_set(True)
bpy.context.view_layer.objects.active=O[0]
# faces thinner than two dots of the light picture take their light from the big face beside them: else they show as bright or dark hairlines
THIN=[];nt=0
for o in O:
    bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table();w=[];A_=[f.calc_area() for f in bm.faces]
    for f in bm.faces: L=max(e.calc_length() for e in f.edges);w.append(A_[f.index]/max(L,1e-9))
    T={}
    for f in bm.faces:
        if w[f.index]>.011: continue
        n=[g for v in f.verts for g in v.link_faces if g is not f and w[g.index]>.011 and A_[g.index]>A_[f.index]*2]
        if not n:
            q={g for v in f.verts for g in v.link_faces if g is not f};n=[h for g in q for v in g.verts for h in v.link_faces if w[h.index]>.011 and A_[h.index]>A_[f.index]*2]
        if n: T[f.index]=max(n,key=lambda g:(f.normal.dot(g.normal)>.2,A_[g.index])).index
    THIN.append(T);nt+=len(T);bm.free()
print('thin faces',nt)
for o,T in zip(O,THIN):
    for p in o.data.polygons: p.select=p.index not in T;p.hide=p.index in T
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0,area_weight=0,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
for o in O:
    k=BIG.get(o.name,.85 if o.name.startswith('wall') or o.name.startswith('beam') else 1);u=o.data.uv_layers['Light'];a=np.empty(len(u.data)*2,'f4');u.data.foreach_get('uv',a);u.data.foreach_set('uv',a*k)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',margin_method='FRACTION',margin=.0012,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT')
for o,T in zip(O,THIN):
    u=o.data.uv_layers['Light'];a=np.empty(len(u.data)*2,'f4');u.data.foreach_get('uv',a);a=a.reshape(-1,2);P=o.data.polygons;V=np.array([v.co for v in o.data.vertices]);lv=np.empty(len(o.data.loops),'i4');o.data.loops.foreach_get('vertex_index',lv)
    for i,g in T.items():
        f=P[i];h=P[g];li=list(h.loop_indices);c=a[li].mean(0);C=V[lv[li]]
        for l in f.loop_indices: k=int(np.argmin(((C-V[lv[l]])**2).sum(1)));q=a[li[k]];d=c-q;n=np.linalg.norm(d)+1e-9;a[l]=q+d/n*min(n,1.6/3072)
    u.data.foreach_set('uv',a.ravel())
    for p in P: p.hide=False
A=0;S=0
for o in O:
    u=o.data.uv_layers['Light'];a=np.empty(len(u.data)*2,'f4');u.data.foreach_get('uv',a);a=a.reshape(-1,2);
    for p in o.data.polygons: q=a[p.loop_start:p.loop_start+p.loop_total];A+=abs(np.sum(q[:,0]*np.roll(q[:,1],-1)-q[:,1]*np.roll(q[:,0],-1)))/2;S+=p.area
    o.data.uv_layers.active=o.data.uv_layers[0]
print('light picture used',round(A,3),'surface m2',round(S,1),'texels/m at 2048',round((A/S)**.5*2048))
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[2]))
