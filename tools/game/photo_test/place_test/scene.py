import bpy,sys,math,mathutils as M,numpy as np
from mathutils import noise
from mathutils.bvhtree import BVHTree
def build(hi=False):
    bpy.ops.wm.open_mainfile(filepath='/tmp/w14/lib.blend'); S=bpy.context.scene; src={o.name:o for o in S.objects}; out=[]
    def lay(w,name,at,turn,k=1.0):
        for t in ('lo','hi') if hi else ('lo',):
            o=src[f'{w}_{t}'].copy(); o.data=o.data.copy(); o.name=f'{name}_{t}'; S.collection.objects.link(o); o.data.transform(M.Matrix.Translation(at)@M.Matrix.Rotation(math.radians(turn),4,'Z')@M.Matrix.Scale(k,4)); out.append(o)
    lay('coast_rocks_03','shore',SHORE[0],SHORE[1])
    B0=BVHTree.FromObject(bpy.data.objects['shore_lo'],bpy.context.evaluated_depsgraph_get())
    for a in THINGS:
        if a[1] not in('cliff','pier'): h=B0.ray_cast(M.Vector((a[2][0],a[2][1],9)),M.Vector((0,0,-1)))[0]; a=(a[0],a[1],(a[2][0],a[2][1],a[2][2]+(h.z if h else 0)),*a[3:])
        lay(*a)
    for o in src.values(): bpy.data.objects.remove(o)
    B=BVHTree.FromObject(bpy.data.objects['shore_lo'],bpy.context.evaluated_depsgraph_get())
    nx,ny=141,121; X=np.linspace(-20,22,nx); Y=np.linspace(-9,27,ny); Z=np.full((ny,nx),np.nan)
    for j,y in enumerate(Y):
        for i,x in enumerate(X):
            h=B.ray_cast(M.Vector((x,y,9)),M.Vector((0,0,-1)))[0]
            if h: Z[j,i]=h.z
    I=~np.isnan(Z); jj,ii=np.where(I); from scipy.spatial import cKDTree; T=cKDTree(np.c_[X[ii],Y[jj]]); G=np.array([[X[i],Y[j]] for j in range(ny) for i in range(nx)]); d,k=T.query(G,12); w=1/(d+.3)**2; zz=(Z[jj,ii][k]*w).sum(1)/w.sum(1); Zf=np.where(I,Z-.05,zz.reshape(ny,nx)); D=d[:,0].reshape(ny,nx)
    from scipy.ndimage import gaussian_filter as gf, minimum_filter as mf
    Zs=gf(Zf,3); Zf=np.where(I,np.minimum(Z-.05,mf(Zf,3)-.02),Zs-.02+0*D)
    V=[(X[i],Y[j],float(Zf[j,i]+(.02*noise.noise((X[i]*.8,Y[j]*.8,1)) if D[j,i]>.5 else 0))) for j in range(ny) for i in range(nx)]; F=[(j*nx+i,j*nx+i+1,j*nx+nx+i+1,j*nx+nx+i) for j in range(ny-1) for i in range(nx-1)]
    me=bpy.data.meshes.new('sand'); me.from_pydata(V,[],F); g=bpy.data.objects.new('sand',me); S.collection.objects.link(g); uv=me.uv_layers.new(name='UVMap')
    for lo in me.loops: v=V[lo.vertex_index]; uv.data[lo.index].uv=((v[0]+20)/42,(v[1]+9)/36)
    for f in me.polygons: f.use_smooth=True
    m=bpy.data.materials.new('sand'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=N['Principled BSDF']; b.inputs['Roughness'].default_value=.95
    tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/2,)*3; L.new(tc.outputs['Object'],mp.inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load('/tmp/ph3/coast_sand_01/Diffuse.jpg'); L.new(mp.outputs[0],t.inputs[0])
    mx=N.new('ShaderNodeMixRGB'); mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; mx.inputs[2].default_value=(*TINT,1); L.new(t.outputs[0],mx.inputs[1]); L.new(mx.outputs[0],b.inputs['Base Color'])
    nt=N.new('ShaderNodeTexImage'); nt.image=bpy.data.images.load('/tmp/ph3/coast_sand_01/nor_gl.jpg'); nt.image.colorspace_settings.name='Non-Color'; L.new(mp.outputs[0],nt.inputs[0]); nm=N.new('ShaderNodeNormalMap'); L.new(nt.outputs[0],nm.inputs['Color']); me.materials.append(m)
    W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; T=W.node_tree; e=T.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load('/tmp/ph/misty_farm_road/1k.hdr'); T.links.new(e.outputs[0],T.nodes['Background'].inputs[0]); T.nodes['Background'].inputs[1].default_value=1.6
    su=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); S.collection.objects.link(su); su.data.energy=1.6; su.data.angle=math.radians(14); su.data.color=(1,.9,.76); su.rotation_euler=(math.radians(58),0,math.radians(-62))
    return S
TINT=(1.05,.98,.88)
SHORE=((-.4,13.2,-.25),176)
THINGS=[('coast_land_rocks_03','rocksL',(-4.9,4.4,-.3),75),('coast_rocks_05','boulder',(2.5,5.0,-.2),200,1.0),('coast_land_rocks_02','rocksR',(6.6,6.5,-.1),-20),('coastal_cliff_02','cliff',(11.5,14,-.6),-80),('modular_wooden_pier','pier',(-3.6,13.8,-1.5),17)]
if __name__=='__main__':
    S=build(); 
    me=bpy.data.meshes.new('sea'); me.from_pydata([(-300,-20,0),(300,-20,0),(300,600,0),(-300,600,0)],[],[(0,1,2,3)]); o=bpy.data.objects.new('sea',me); S.collection.objects.link(o); o.location.z=float(sys.argv[1]) if len(sys.argv)>1 else .12; m=bpy.data.materials.new('sea'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(.10,.12,.12,1); b.inputs['Roughness'].default_value=.12; me.materials.append(m)
    c=bpy.data.objects.new('cam',bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera=c; c.data.sensor_fit='VERTICAL'
    gz=[v.co.z for v in bpy.data.objects['sand'].data.vertices if abs(v.co.x)<.4 and abs(v.co.y)<.4]; g=sum(gz)/len(gz); print('ground at him',g)
    c.location=(.66,-2.7,g+1.62); c.rotation_euler=(M.Vector((.5,8,g+1.1))-c.location).to_track_quat('-Z','Y').to_euler(); c.data.angle=math.radians(62)
    S.render.engine='CYCLES'; S.cycles.samples=12; S.cycles.use_denoising=True; S.render.resolution_x=393; S.render.resolution_y=739; S.view_settings.view_transform='AgX'; S.render.filepath='/tmp/w14/pvA.png'; bpy.ops.render.render(write_still=True)
    c.location=(0,-16,16); c.rotation_euler=(M.Vector((0,9,0))-c.location).to_track_quat('-Z','Y').to_euler(); S.render.resolution_x=700; S.render.filepath='/tmp/w14/pvB.png'; bpy.ops.render.render(write_still=True)
