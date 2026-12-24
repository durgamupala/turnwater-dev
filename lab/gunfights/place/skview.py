# preview: a small wall of the sacks in given files, in st.py's sun
import sys;FS=sys.argv[1].split(';');OUT=sys.argv[2]
sys.argv=['st.py','p=none']
src=open('/home/user/bk/st.py').read();i=src.index('# ---------- a house:');exec(src[:i])
import numpy as np
exec(open('/home/user/bk/bagmat.py').read()) if len(FS)>99 else None
sc.collection.objects
x=0
for n,f in enumerate(FS):
    D=np.load(f);K=int(D['n']);S=[]
    for k in range(K):
        me=bpy.data.meshes.new('sack');me.from_pydata(D[f'v{k}'].tolist(),[],D[f'f{k}'].tolist());u=me.uv_layers.new(name='UVMap');uv=D[f'u{k}'];ix=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',ix);u.data.foreach_set('uv',uv[ix].ravel());me.polygons.foreach_set('use_smooth',[True]*len(me.polygons));me.materials.append(MA['bag']);S.append(me)
    h=np.percentile(D['v0'][:,2],98)*.88;w=np.ptp(D['v0'][:,0])*.93;print(f,h,w)
    for r in range(4):
        for i in range(3-r%2): o=O.new('b',S[(r*3+i)%K]);sc.collection.objects.link(o);o.location=(x+(i-(2-r%2)/2)*w,R.uniform(-.015,.015),r*h);o.rotation_euler=(0,0,R.uniform(-.06,.06)+(PI if R.random()<.5 else 0));o['tone']=R.uniform(0,.45)
    x+=w*3+.15
me=bpy.data.meshes.new('g');me.from_pydata([(-5,-5,0),(9,-5,0),(9,9,0),(-5,9,0)],[],[(0,1,2,3)]);me.materials.append(MA['stone']);sc.collection.objects.link(O.new('g',me))
L=bpy.data.lights.new('sun','SUN');L.energy=5;L.angle=.012;L.color=(1,.87,.68);so=O.new('sun',L);sc.collection.objects.link(so);so.rotation_euler=Vector((.55,-.45,.75)).to_track_quat('Z','Y').to_euler();w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.45,.55,.75,1);w.node_tree.nodes['Background'].inputs[1].default_value=.8
cd=bpy.data.cameras.new('c');cam=O.new('c',cd);sc.collection.objects.link(cam);sc.camera=cam;m=(x-1)/2-.55;cam.location=(m,-6,2.2);cam.rotation_euler=(Vector((m,0,.3))-cam.location).to_track_quat('-Z','Y').to_euler();cd.lens=36/(x/6.2)*.95
r=sc.render;r.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;r.resolution_x=1500;r.resolution_y=int(1500*1.0/x*1.1);r.image_settings.file_format='JPEG';sc.view_settings.view_transform='AgX';r.filepath=OUT;bpy.ops.render.render(write_still=True)
