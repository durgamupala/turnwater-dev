# trees.py GAMEDIR : four pictures of whole trees with the light of an even sky, for the flight (air_trees.ktx2)
import bpy,sys,os,math,mathutils,random,numpy as np,subprocess
W='/home/user/w';bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=24;S.cycles.use_denoising=True;S.cycles.max_bounces=4;S.cycles.transparent_max_bounces=16;S.render.film_transparent=True;w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
S.view_settings.view_transform='Standard';S.render.resolution_x=S.render.resolution_y=512;c=bpy.data.cameras.new('c');c.type='ORTHO';c.ortho_scale=1.06;q=bpy.data.objects.new('c',c);S.collection.objects.link(q);S.camera=q;q.location=(0,-6,.95);q.rotation_euler=(mathutils.Vector((0,0,.5))-q.location).to_track_quat('-Z','Y').to_euler();R=random.Random(2);P=[]
me=bpy.data.meshes.new('g');me.from_pydata([(-9,-9,0),(9,-9,0),(9,9,0),(-9,9,0)],[],[(0,1,2,3)]);g=bpy.data.objects.new('g',me);S.collection.objects.link(g);g.visible_camera=False;m=bpy.data.materials.new('g');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.08,.1,.05,1);me.materials.append(m)
for n in('tree_small_02','island_tree_01'):
    a=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{W}/ph/{n}/{n}.gltf');o=[q for q in bpy.data.objects if q not in a];co=bpy.data.collections.new(n);H=max((q.matrix_world@mathutils.Vector(v)).z for q in o if q.type=='MESH' for v in q.bound_box);wd=max(abs((q.matrix_world@mathutils.Vector(v)).x) for q in o if q.type=='MESH' for v in q.bound_box)
    for q in o:
        for k in list(q.users_collection): k.objects.unlink(q)
        co.objects.link(q)
    for v in(0,1):
        E=[]
        for j in range(4): e=bpy.data.objects.new('e',None);e.instance_type='COLLECTION';e.instance_collection=co;s=min(1/H,.5/wd)*(1 if j==0 else R.uniform(.8,.98));e.scale=(s,s,s*1.02);e.rotation_euler=(0,0,R.uniform(0,6.28));S.collection.objects.link(e);E.append(e)
        f=f'{W}/town/tree{len(P)}.png';S.render.filepath=f;bpy.ops.render.render(write_still=True);P.append(f);[bpy.data.objects.remove(e) for e in E]
from PIL import Image
A=np.zeros((1024,1024,4),'u1')
for i,f in enumerate(P): b=np.asarray(Image.open(f).convert('RGBA')).copy();k=b[...,3:]/255.;col=b[...,:3].reshape(-1,3)[(b[...,3]>200).ravel()].mean(0);b[...,:3]=np.where(k>.05,b[...,:3],col);A[(i//2)*512:(i//2+1)*512,(i%2)*512:(i%2+1)*512]=b
Image.fromarray(A[::-1]).save('/tmp/trees.png');Image.fromarray(A).save(W+'/town/trees.png');subprocess.run([W+'/ktx/bin/ktx','create','--format','R8G8B8A8_SRGB','--assign-tf','srgb','--generate-mipmap','--encode','uastc','--uastc-quality','2','--zstd','18','/tmp/trees.png',sys.argv[1]+'/air_trees.ktx2'],check=True,env={**os.environ,'LD_LIBRARY_PATH':W+'/ktx/lib'})
