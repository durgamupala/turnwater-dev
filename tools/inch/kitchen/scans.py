# scans and cloth, run inside build.py. Every scan is CC0 (Poly Haven); bread and coat are our own
def fetch(path,names=None):
    was=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); bpy.context.view_layer.update(); new=[o for o in bpy.data.objects if o not in was]; r={}
    for o in new:
        if o.type=='MESH' and(names is None or o.name.split('.')[0] in names): m=o.matrix_world.copy(); o.parent=None; o.matrix_world=mathutils.Matrix(); o.data=o.data.copy(); o.data.transform(m); r[o.name.split('.')[0]]=o
    for o in new:
        if o not in r.values(): bpy.data.objects.remove(o)
    return r
def co(o): a=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',a); return a.reshape(-1,3)
def put(o,a): o.data.vertices.foreach_set('co',a.ravel()); o.data.update()
def join(L,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]; bpy.ops.object.join(); o=bpy.context.object; o.name=name; o.data.name=name; return o
def slim(o,n):
    k=sum(len(q.vertices)-2 for q in o.data.polygons)
    if k>n: m=o.modifiers.new('d','DECIMATE'); m.ratio=n/k; bpy.context.view_layer.objects.active=o; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='d')
def fit(o,size,turn=0,keep=True):   # Blender axes: x, -z, y of the map; stands on zero, in the middle
    if turn: o.data.transform(mathutils.Matrix.Rotation(turn,4,'Z'))
    a=co(o); lo,hi=a.min(0),a.max(0); s=np.array([size[0],size[2],size[1]])/(hi-lo); s=np.full(3,s.min()) if keep else s; a=(a-[(lo[0]+hi[0])/2,(lo[1]+hi[1])/2,lo[2]])*s; put(o,a); return o
def scan(n,tris,**k): d=fetch(f'{W}/ph/{n}/{n}.gltf',**k); o=join(list(d.values()),n) if len(d)>1 else list(d.values())[0]; slim(o,tris); [setattr(q,'name','scan_'+n) for q in o.data.materials]; return o
def stand(o,name,x,y,z,lit): o.name=name; o.data.name=name; o['lit']=lit; o.location=(x,-z,y); return o
def group(L,name,lit,at): 
    bpy.context.view_layer.update()
    for o in L: o.data.transform(o.matrix_world); o.matrix_world=mathutils.Matrix()
    o=join(L,name); o.data.transform(mathutils.Matrix.Translation((-at[0],at[2],-at[1]))); o.location=(at[0],-at[2],at[1]); o['lit']=lit; return o
def dup(o): q=o.copy(); q.data=o.data.copy(); bpy.context.scene.collection.objects.link(q); return q
b=T['broom']; o=scan('wooden_broom',2600); fit(o,(.3,1.45,.16),keep=True); a=co(o); print('broom',np.ptp(a,axis=0)); stand(o,'broom',14.6,f,12.53,0)
b=T['water_bucket']; o=scan('wooden_bucket_01',2200); fit(o,(.36,.6,.36)); a=co(o); print('bucket',np.ptp(a,axis=0)); stand(o,'water_bucket',11.02,f,11.7,1)
o=scan('wicker_basket_01',7000); fit(o,(.27,.3,.36),turn=math.pi/2,keep=True); a=co(o); print('basket',np.ptp(a,axis=0)); stand(o,'b',14.56,f+.9,10.06,1); L_=[o]; on=scan('yellow_onion',700)
fit(on,(.075,.095,.075)); rr=R
for k,(dx,dz,dy) in enumerate(((-.05,-.09,0),(.045,-.085,0),(-.045,.0,0),(.05,.005,0),(-.04,.09,0),(.045,.088,0),(0,-.045,.045),(.005,.045,.045))): q=dup(on); q.data.transform(mathutils.Matrix.Rotation(rr.uniform(.5,1.4),4,(rr.random(),rr.random(),.2))); a=co(q); a[:,2]-=a[:,2].min(); put(q,a); stand(q,'o',14.56+dx,f+.9+.014+dy,10.06+dz,1); L_.append(q)
bpy.data.objects.remove(on); group(L_,'dresser_basket',1,(14.56,f+.9,10.06))
o=scan('wicker_basket_01',7000); fit(o,(.38,.4,.30),keep=False) ; a=co(o); a[:,2]*=.2/np.ptp(a[:,2]); put(o,a); stand(o,'b',11.02,f,8.2,1); L_=[o]; lg=part(); 
for k in range(7): yy=f+.05+.055*(k//3); zz=8.2-.09+.09*(k%3)+(.045 if k//3%2 else 0); lg.tube([(11.02-.16,yy+rr.uniform(-.004,.004),zz),(11.02+.16,yy,zz+rr.uniform(-.008,.008))],[.031,.029],'bark',9)
L_.append(lg.make('l')); group(L_,'wood_basket',1,(11.02,f,8.2))
o=scan('wooden_cutting_board',900); fit(o,(.34,.02,.22),keep=False); stand(o,'board',12.4,f+.75,10.02,0)
o=scan('brass_pan_01',1400); a=co(o); print('pan',np.ptp(a,axis=0)); fit(o,(.19,.05,.45)); o.data.transform(mathutils.Matrix.Rotation(math.pi/2,4,'Y')); a=co(o); a[:,0]-=a[:,0].min(); a[:,2]-=0; put(o,a); o.data.transform(mathutils.Matrix.Rotation(math.pi/2,4,'X')); a=co(o); print('pan hung',a.min(0),a.max(0)); a[:,0]-=a[:,0].min(); a[:,2]-=a[:,2].max(); put(o,a); stand(o,'pan_wall',X0+.002,f+1.36,9.75,1)
o=scan('jug_01',1500); 
o2=scan('brass_pot_01',1300); fit(o2,(.17,.2,.17)); stand(o2,'pot_shelf',10.89,f+1.442,11.08,1); fit(o,(.17,.21,.13)); o.data.transform(mathutils.Matrix.Rotation(math.pi/2,4,'Z')); stand(o,'jug_shelf',10.89,f+1.442,10.43,1)
# bread: our long loaf, the first slices cut
lf=fetch(W+'/breads.glb',['long_near'])['long_near']; m=bpy.data.materials.new('scan_breads'); m.use_nodes=True; i=m.node_tree.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(W+'/breads_col.png'); m.node_tree.links.new(i.outputs[0],m.node_tree.nodes['Principled BSDF'].inputs[0]); lf.data.materials.clear(); lf.data.materials.append(m)
if np.ptp(co(lf)[:,1])>np.ptp(co(lf)[:,0]): lf.data.transform(mathutils.Matrix.Rotation(math.pi/2,4,'Z'))
fit(lf,(.26,.11,.14)); print('loaf',np.ptp(co(lf),axis=0)); import bmesh
def cut(o,x0,x1,name):
    bm=bmesh.new(); bm.from_mesh(o.data); uv=bm.loops.layers.uv.active; bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5)
    for x,n in((x0,-1),(x1,1)):
        if x is None: continue
        r=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(x,0,0),plane_no=(n,0,0),clear_outer=True); vs=list({v for g in r['geom_cut'] if isinstance(g,bmesh.types.BMEdge) for v in g.verts}); cy=sum(v.co.y for v in vs)/len(vs); cz=sum(v.co.z for v in vs)/len(vs); vs.sort(key=lambda v:math.atan2(v.co.z-cz,v.co.y-cy)); vs=[bm.verts.new(v.co) for v in vs]; mv=bm.verts.new((x,cy,cz))
        for j in range(len(vs)):
            g=bm.faces.new((vs[j],vs[(j+1)%len(vs)],mv) if n>0 else(vs[(j+1)%len(vs)],vs[j],mv)); g.material_index=1; g.smooth=False
            for l in g.loops: l[uv].uv=(.5+l.vert.co.y/.17,.12+l.vert.co.z/.17)
    q=bpy.data.meshes.new(name); bm.to_mesh(q); bm.free(); q.materials.append(m); q.materials.append(material('crumb')); p=bpy.data.objects.new(name,q); bpy.context.scene.collection.objects.link(p); return p
B=T['bread']; e=.072
main=cut(lf,None,e,'bread'); stand(main,'bread',B['x'],B['y'],B['z'],0)
for k in range(2):   # two slices already lie there
    q=cut(lf,e+.002+k*.013,e+.013+k*.013,f'slice{k+1}'); a=co(q); xm=a[:,0].min(); a=np.stack([-(a[:,2]-a[:,2].mean()),a[:,1],a[:,0]-xm],1); put(q,a); q.data.transform(mathutils.Matrix.Rotation(.3+k*.8,4,'Z')); stand(q,f'slice{k+1}',12.5+.004*k,B['y']+.0+.0112*k,B['z']+.0+.012*k,0)
bpy.data.objects.remove(lf)
# coat on a hook by the window
ct=fetch(W+'/cloths.glb',['coat_near'])['coat_near']; mm=bpy.data.materials.new('scan_cloths'); mm.use_nodes=True; i=mm.node_tree.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(W+'/cloths_col.png'); mm.node_tree.links.new(i.outputs[0],mm.node_tree.nodes['Principled BSDF'].inputs[0]); ct.data.materials.clear(); ct.data.materials.append(mm); slim(ct,3500); print('coat',np.ptp(co(ct),axis=0),co(ct).min(0))
ct.data.transform(mathutils.Matrix.Rotation(-math.pi/2,4,'Z')); a=co(ct); a=(a-[(a[:,0].max()),(a[:,1].max()+a[:,1].min())/2,a[:,2].max()]); a*=1.02/np.ptp(a[:,2]); print('coat now',a.min(0),a.max(0)); put(ct,a); stand(ct,'coat',X1-.003,f+1.72,11.75,1)
p=part(); p.box(X1-.02,X1,f+1.68,f+1.76,11.45,12.25,'sage',b=.004,grain='z'); [p.tube([(X1-.02,f+1.725,c),(X1-.06,f+1.715,c),(X1-.075,f+1.735,c)],.0055,'iron',8) for c in(11.55,11.75,11.95,12.15)]; still(p,'coat_rail')
# pillow and blanket: real cloth, falls and lies
def cube(x0,x1,y0,y1,z0,z1,n,r):
    q=part(); q.box(x0,x1,y0,y1,z0,z1,'ticking',b=r); o=q.make(n); return o
bx0,bx1,bz0,bz1=13.25,14.75,7.75,8.55
mt=cube(bx0,bx1,f+.28,f+.445,bz0,bz1,'mattress',.03); mt['lit']=1; s=mt.modifiers.new('s','SUBSURF'); s.subdivision_type='SIMPLE'; s.levels=3
bpy.context.view_layer.objects.active=mt; bpy.ops.object.modifier_apply(modifier='s')
g=22; gx,gy=np.meshgrid(np.linspace(-1,1,g*2),np.linspace(-1,1,g)); k=((1-abs(gx)**5)*(1-abs(gy)**5)).clip(0)**.55; hh=.055*k*(1+.12*np.sin(gx*4+1)*np.sin(gy*3)); p=part(); px,pz=14.51,8.15
for sg in(1,-1):
    V=[(px+gy[i,j]*.165*(1+.03*np.sin(gx[i,j]*5)),f+.50+sg*hh[i,j]*(1 if sg>0 else .75),pz+gx[i,j]*.29) for i in range(g) for j in range(g*2)]; F=[[i*2*g+j,i*2*g+j+1,(i+1)*2*g+j+1,(i+1)*2*g+j][::(1 if sg>0 else -1)] for i in range(g-1) for j in range(2*g-1)]; p.add(V,F,[[(V[q][0]/.35,V[q][2]/.35) for q in fc] for fc in F],'linen',True)
pl=p.make('pillow',lit=1)
nx,nz=72,62; p=part(); V=[(13.215+1.13*i/(nx-1),f+.60,7.72+.86*1.0*j/(nz-1)+0) for j in range(nz) for i in range(nx)]; V=[(a_,b_,8.15+(c_-8.15)*1.2) for a_,b_,c_ in V]; F=[[j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1] for j in range(nz-1) for i in range(nx-1)]; p.add(V,F,[[(V[q][0]/.3,V[q][2]/.3) for q in fc] for fc in F],'wool',True); bl=p.make('blanket',lit=1)
if not all(n in bpy.data.objects for n in('bed_frame',)): raise SystemExit('bed')
S_=bpy.context.scene; 
for o,q in((mt,.004),(bpy.data.objects['bed_frame'],.004),(pl,.004),(bpy.data.objects['kitchen_floor'],.004)): o.modifiers.new('c','COLLISION'); o.collision.thickness_outer=q; o.collision.cloth_friction=25
c=bl.modifiers.new('cloth','CLOTH'); c.settings.quality=8; c.settings.mass=.35; c.settings.bending_stiffness=1.2; c.settings.tension_stiffness=20; c.settings.compression_stiffness=20; c.collision_settings.distance_min=.004; c.collision_settings.use_self_collision=True; c.collision_settings.self_distance_min=.004; c.point_cache.frame_end=70
for fr in range(1,71): S_.frame_set(fr)
dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(bl.evaluated_get(dg)); bl.modifiers.clear(); bl.data=me; [o.modifiers.clear() for o in bpy.data.objects if any(m.type=='COLLISION' for m in o.modifiers)]; a=co(bl); print('blanket x',a[:,0].min(),a[:,0].max(),'z',(-a[:,1]).min(),(-a[:,1]).max(),'y',a[:,2].min()-f,a[:,2].max()-f)
bed=join([bpy.data.objects['bed_frame'],mt,pl,bl],'bed'); bed['lit']=1
S_.frame_set(1)
