# what makes the room lived in; run inside build.py after scans.py. All of it is one material with one picture (clutter_pic.py): one drawing
AT=json.load(open(W+'/made/clutter.json')); MAT['clutter']=md('clutter')
def into(o,cell,mat='clutter'):   # move the picture places of a scan into its field of the shared picture
    x,y,w_,h_=AT[cell]; e=.004*w_; u=o.data.uv_layers[0]; a=np.empty(len(u.data)*2,'f4'); u.data.foreach_get('uv',a); a=a.reshape(-1,2); a=a-np.floor(a.min(0)+1e-4) if (a.min()<-.01 or a.max()>1.01) else a; a=np.clip(a,0,1); a=a*[w_-2*e,h_-2*e]+[x+e,y+e]; u.data.foreach_set('uv',a.ravel().astype('f4')); u.name='UVMap'
    o.data.materials.clear(); o.data.materials.append(material(mat)); o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons)); return o
def get(n,tris,**k): return into(scan(n,tris,**k),n)
def spin(o,ax,deg): o.data.transform(mathutils.Matrix.Rotation(math.radians(deg),4,ax)); return o
def low(o): a=co(o); a[:,2]-=a[:,2].min(); a[:,:2]-=(a[:,:2].min(0)+a[:,:2].max(0))/2; put(o,a); return o
def halves(o,keep):   # a scan of several things side by side: keep the vertices for which keep(x) is true
    import bmesh as B_; b_=B_.new(); b_.from_mesh(o.data); B_.ops.delete(b_,geom=[v for v in b_.verts if not keep(v.co)],context='VERTS'); b_.to_mesh(o.data); b_.free(); return o
def group(L,name,lit,at):
    bpy.context.view_layer.update()
    for o in L: o.data.transform(o.matrix_world); o.matrix_world=mathutils.Matrix()
    o=join(L,name); o.data.transform(mathutils.Matrix.Translation((-at[0],at[2],-at[1]))); o.location=(at[0],-at[2],at[1]); o['lit']=lit; return o
o=get('metal_jug',1500); fit(o,(.2,.29,.2)); spin(low(o),'Z',35); stand(low(o),'milk_can',11.0,f,11.4,1)
# boots, one of them fallen over a little: feet were pulled out of them
o=fetch(f'{W}/ph/rubber_boots/rubber_boots.gltf'); print('boots',{k:(np.round(co(v).min(0),2).tolist(),np.round(co(v).max(0),2).tolist(),len(v.data.polygons)) for k,v in o.items()})
L_=sorted(o.values(),key=lambda q:co(q)[:,0].mean()); [bpy.data.objects.remove(q) for q in L_[:-2]]; L_=L_[-2:]; bt=join(L_,'bt') if len(L_)>1 else L_[0]; a=co(bt); xm=(a[:,0].min()+a[:,0].max())/2
if np.ptp(a[:,0])>.6: halves(bt,lambda v:v.x>xm); a=co(bt); xm=(a[:,0].min()+a[:,0].max())/2
into(bt,'rubber_boots'); slim(bt,3600); low(bt); fit(bt,(.24,.36,.27),turn=0); spin(bt,'Z',-84); stand(low(bt),'boots',14.60,f,11.72,1)
o=get('wicker_basket_02',2600); print('basket2',np.ptp(co(o),axis=0)); fit(o,(.30,.18,.22)); spin(o,'Z',80); low(o); stand(o,'potato_basket',14.60,f,12.14,1)
o=get('mantel_clock_01',2200); print('clock',np.ptp(co(o),axis=0)); fit(o,(.34,.16,.125)); spin(o,'Z',-90); stand(low(o),'clock',14.70,f+1.9,10.2,1)
# potatoes in a pot on a cloth, half of them still on the table
o=get('brass_pot_02',1100); fit(o,(.25,.1,.21)); spin(o,'Z',25); L_=[stand(low(o),'p',12.135,f+.7565,11.17,1)]; po=get('sweet_potato',240); fit(po,(.05,.085,.05)); 
def potato(x,y,z,k): q=dup(po); s=R.uniform(.8,1.12); q.data.transform(mathutils.Matrix.Scale(s,4)); spin(q,'Y',90+R.uniform(-20,20)); spin(q,'Z',R.uniform(0,360)); low(q); return stand(q,'q',x,y,z,1)
for k,(dx,dz,dy) in enumerate(((-.04,-.03,.012),(.045,-.02,.012),(0,.045,.012),(.02,-.045,.045),(-.035,.03,.045),(.045,.035,.045),(0,0,.072))): L_.append(potato(12.135+dx,f+.7565+dy,11.17+dz,k))
group(L_,'potato_pot',1,(12.135,f+.75,11.17))
L_=[potato(12.44+dx,f+.7502,11.27+dz,k) for k,(dx,dz) in enumerate(((0,0),(.075,.03),(.03,-.0)))][:2]; group(L_,'potatoes',1,(12.47,f+.75,11.28))
L_=[potato(14.60+dx,f+dy,12.14+dz,k) for k,(dx,dz,dy) in enumerate(((-.02,-.03,.085),(.03,.02,.085),(-.03,.04,.09)))]; group(L_,'potatoes2',1,(14.6,f,12.14)); bpy.data.objects.remove(po)
o=get('wooden_candlestick',1200); fit(o,(.095,.21,.095)); stand(low(o),'candlestick',14.62,f+.9,10.38,1)
# dustpan hangs on the wall behind the stove; spoons in a stone jar on the back of the stove
o=get('dustpan',800); a=co(o); print('dustpan',a.min(0),a.max(0)); spin(o,'X',90); spin(o,'Z',90); a=co(o); s=.34/np.ptp(a[:,2]); a*=s; a[:,0]-=a[:,0].min(); a[:,1]-=(a[:,1].min()+a[:,1].max())/2; a[:,2]-=a[:,2].min(); put(o,a); stand(o,'dustpan',X0+.004,f+.42,9.60,1)
p=part(); p.lathe([(0,0),(.05,0),(.054,.008),(.055,.12),(.052,.13),(.047,.13),(.049,.12),(.048,.012),(0,.012)],'stoneware',24); jar=p.make('jar'); jar.location=(10.925,-9.29,f+.851); L_=[jar]; sp=get('wooden_spoon',420); a=co(sp); 
if a[np.argmax(abs(a[:,1])),1]>0: pass
spin(sp,'X',90); a=co(sp); a*=.29/np.ptp(a[:,2]); a[:,2]-=a[:,2].min(); top=a[a[:,2]>.24]; bot=a[a[:,2]<.05]; flip=np.ptp(top[:,0])<np.ptp(bot[:,0]); put(sp,a)
if flip: spin(sp,'Y',180); a=co(sp); a[:,2]-=a[:,2].min(); put(sp,a)
for k,(tilt,tu) in enumerate(((9,40),(11,160),(10,285))): q=dup(sp); a=co(q); a[:,:2]-=np.median(a[a[:,2]<.1][:,:2],0); put(q,a); spin(q,'Z',50*k); spin(q,'X',tilt); spin(q,'Z',tu); L_.append(stand(q,'s',10.925,f+.866,9.29,1))
bpy.data.objects.remove(sp); group(L_,'spoon_jar',1,(10.925,f+.85,9.29))
# a string of onions on the wall
p=part(); p.tube([(10.80,1.98,11.52),(10.835,1.97,11.52),(10.835,1.99,11.52)],.004,'iron',6); p.tube([(10.835,1.97,11.52),(10.85,1.7,11.52),(10.855,1.36,11.52)],.006,'linen',6); L_=[p.make('s')]; on=get('yellow_onion',300); fit(on,(.07,.095,.07)); low(on)
for k in range(13): q=dup(on); s=R.uniform(.8,1.08); q.data.transform(mathutils.Matrix.Scale(s,4)); an=k*2.4; dx,dz=.036*math.cos(an),.040*math.sin(an); spin(q,'Z',R.uniform(0,360)); q.data.transform(mathutils.Matrix.Rotation(R.uniform(.5,.9),4,(-(-dz),dx,0))); low(q); L_.append(stand(q,'o',max(10.842,10.85+abs(dx)),1.34+.036*k,11.52+dz,1))
bpy.data.objects.remove(on); group(L_,'onion_string',1,(10.85,1.34,11.52))
# a picture by the bed
d_=fetch(f'{W}/ph/hanging_picture_frame_03/hanging_picture_frame_03.gltf'); print('frame',{k:([m.name for m in v.data.materials],np.round(np.ptp(co(v),axis=0),3).tolist()) for k,v in d_.items()}); L_=[]
for v in d_.values():
    ms=[m.name for m in v.data.materials]
    for i_,m_ in enumerate(ms):
        if 'glass' in m_.lower(): continue
        q=dup(v); import bmesh as B_; b_=B_.new(); b_.from_mesh(q.data); B_.ops.delete(b_,geom=[g_ for g_ in b_.faces if g_.material_index!=i_],context='FACES'); b_.to_mesh(q.data); b_.free()
        if len(q.data.polygons)==0: bpy.data.objects.remove(q); continue
        into(q,'photo' if 'artwork' in m_.lower() or 'canvas' in m_.lower() else 'frame'); slim(q,1500); L_.append(q)
    bpy.data.objects.remove(v)
o=join(L_,'picture'); fit(o,(.30,.39,.03)); a=co(o); print('picture size',np.ptp(a,axis=0)); spin(o,'Z',-90); a=co(o); a[:,0]-=a[:,0].max(); a[:,1]-=(a[:,1].min()+a[:,1].max())/2; put(o,a); stand(o,'picture',X1-.002,f+1.42,9.22,1)
# ---- cloth that hangs and lies by itself
def sim(name,cell,shape,nx,ny,pin,hard,frames=60,stiff=.6,turn=False):   # shape(u,v) -> map metres; pin(u,v) -> held; hard: list of boxes x0,x1,y0,y1,z0,z1
    p=part(); V=[shape(i/(nx-1),j/(ny-1)) for j in range(ny) for i in range(nx)]; F=[[j*nx+i,j*nx+i+1,(j+1)*nx+i+1,(j+1)*nx+i] for j in range(ny-1) for i in range(nx-1)]; x,y,w_,h_=AT[cell]; uv=lambda q:(x+w_*(.004+.992*(q%nx)/(nx-1)),y+h_*(.004+.992*(q//nx)/(ny-1))); p.add(V,F,[[uv(q) for q in fc] for fc in F],'clutter',True); o=p.make(name,lit=1)
    g=o.vertex_groups.new(name='pin'); g.add([j*nx+i for j in range(ny) for i in range(nx) if pin(i/(nx-1),j/(ny-1))],1,'REPLACE'); S_=bpy.context.scene; H_=[]
    for b_ in hard: q=part(); q.box(*b_,'jet',b=.004); q=q.make('hard'); m_=q.modifiers.new('s','SUBSURF'); m_.subdivision_type='SIMPLE'; m_.levels=2; q.modifiers.new('c','COLLISION'); q.collision.thickness_outer=.004; q.collision.cloth_friction=40; H_.append(q)
    c=o.modifiers.new('cloth','CLOTH'); s=c.settings; s.quality=10; s.mass=.12; s.bending_stiffness=stiff; s.tension_stiffness=25; s.compression_stiffness=25; s.shear_stiffness=8; s.air_damping=2; s.vertex_group_mass='pin'; c.collision_settings.distance_min=.003; c.collision_settings.use_self_collision=True; c.collision_settings.self_distance_min=.004; c.point_cache.frame_end=frames
    for fr in range(1,frames+1): S_.frame_set(fr)
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); o.modifiers.clear(); o.data=me; [bpy.data.objects.remove(q) for q in H_]; S_.frame_set(1); me=o.data; me.update(); k_=sum((q.normal.z if cell=='cloth' and name=='table_cloth' else q.normal.x)*q.area for q in me.polygons if name!='sink_cloth' or q.center.x>11.405); (me.flip_normals() if k_<0 else None); a=co(o); print(name,k_<0,'x',a[:,0].min().round(3),a[:,0].max().round(3),'y',a[:,2].min().round(3),a[:,2].max().round(3),'z',(-a[:,1]).min().round(3),(-a[:,1]).max().round(3)); return o
LX=11.16; Y0=2.86; sag=lambda z:Y0-.10*(1-((z-9.0)/.62)**2)   # the line over the stove, from beam to beam
n_=lambda u,v:.012*math.sin(9*u+3*v)+.008*math.sin(17*u-5*v+1)
sim('wash1','towel',lambda u,v:(LX+n_(u,v)*(1-v),sag(8.46+.34*u*.93)-.004-.52*(1-v),8.46+.34*u*.93),24,30,lambda u,v:v==1 and(u<.06 or u>.94 or abs(u-.5)<.03),[])
sim('wash2','shirt',lambda u,v:(LX+n_(v,u)*(1-v),sag(8.86+.30*u*.93)-.004-.40*(1-v),8.86+.30*u*.93),22,26,lambda u,v:v==1 and(u<.06 or u>.94),[])
sim('wash3','cloth',lambda u,v:(LX+n_(u+1,v)*(1-v),sag(9.22+.34*u*.90)-.004-.44*(1-v),9.22+.34*u*.90),24,28,lambda u,v:v==1 and(u<.06 or u>.94 or abs(u-.62)<.03),[])
p=part(); p.tube([(LX,sag(z)+.001,z) for z in np.linspace(8.38,9.62,22)],.0022,'linen',5)
for z in(8.38,9.62): p.tube([(LX,2.879,z),(LX,Y0-.003,z)],.004,'iron',6)
for z in(8.468,8.62,8.768,8.868,9.13,9.228,9.41,9.518): 
    for s_ in(-1,1): p.box(LX+s_*.0055-.004,LX+s_*.0055+.004,sag(z)-.035,sag(z)+.028,z-.005,z+.005,'pinepeg',b=.0015,grain='y')
still(p,'wash_line')
# cloth over the edge of the sink, and one thrown on the table under the pot
sim('sink_cloth','towel',lambda u,v:(11.38+(.018+.03*math.cos(math.pi*min(1,abs(v-.5)/.06)*.5)*0)*(0 if abs(v-.5)<.05 else (1 if v<.5 else -1))*1.3,1.207-max(0,abs(v-.5)-.03)*.52,12.05+.26*u+.01*math.sin(7*v)),20,36,lambda u,v:abs(v-.5)<.04,[(11.36,11.40,.94,1.2,11.98,12.62)],70)
import random as _r
def rum(u,v): x=(u-.5)*.33; z=(v-.5)*.42; an=.42; return(12.075+x*math.cos(an)-z*math.sin(an),f+.765+.018*abs(math.sin(5*u+2*v))+.02*abs(math.sin(9*v-3*u)),11.17+x*math.sin(an)+z*math.cos(an))
sim('table_cloth','cloth',rum,30,36,lambda u,v:False,[(12.0,12.8,.9,f+.75,9.85,11.35)],60,1.5)
# rag rug before the bed: a little crooked, one corner turned up
p=part(); nx,nz=26,42; x,y,w_,h_=AT['rug']; V=[];an=.07
for j in range(nz):
    for i in range(nx):
        u,v=i/(nx-1)-.5,j/(nz-1)-.5; X_=u*(.62+.012*math.sin(v*31)+.006*math.sin(v*57+1)); Z_=v*1.05+.008*math.sin(u*23); e_=min(.5-abs(u),.5-abs(v)*1.0); h_y=.0065*min(1,e_*30+.15)+.0035*max(0,math.sin(v*14+u*5))**4+.018*max(0,(u+v)-.90)**1*8; V.append((13.86+X_*math.cos(an)-Z_*math.sin(an),f+h_y,9.35+X_*math.sin(an)+Z_*math.cos(an)))
F=[[j*nx+i,(j+1)*nx+i,(j+1)*nx+i+1,j*nx+i+1] for j in range(nz-1) for i in range(nx-1)]; p.add(V,F,[[(x+w_*(.003+.994*(q//nx)/(nz-1)*1),y+h_*(.003+.994*(q%nx)/(nx-1))) for q in fc] for fc in F],'clutter',True); still(p,'rag_rug')
def settle():
    "the picture hangs with its back 2 mm before the plaster; the sink cloth's inner half lies close to the enamel"
    o=bpy.data.objects['picture']
    for v in o.data.vertices: v.co.x-=.012
    o=bpy.data.objects['sink_cloth']
    for v in o.data.vertices:
        if v.co.x<11.358: v.co.x=11.358-(11.358-v.co.x)*.5
settle()
