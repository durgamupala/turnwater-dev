import bpy,sys,math,cv2,numpy as np; exec(open('wsee.py').read().split("ob(d['V']")[0].replace("d=np.load(sys.argv[1]); out=sys.argv[2]","out=sys.argv[1]"))
SW,JE='toigo_fisherman_sweater','punkduck_female_tight_jeans'; sf=sys.argv[2]
for n,c in((SW,(.2,.35,.2)),(JE,(.2,.2,.3))): z=np.load(sf%n); ob(z['V'],z['Q'],0,c); ob(z['V'],z['Q'],10,c)
z=np.load('/tmp/cf_s.npz'); ob(z['V'],z['F'],10 if len(sys.argv)>3 else 5,(.5,.5,.5)); ob(z['V'],z['F'],5,(.5,.5,.5))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=10; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=480,900; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=.35; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sc.collection.objects.link(s); s.data.energy=3; s.rotation_euler=(math.radians(50),0,math.radians(-40)); c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; c.data.lens=70; r=[]
for az in(0,70,180):
    for x in(0,5):
        t=math.radians(az); c.location=(x+math.sin(t)*3.2,-math.cos(t)*3.2,.85); c.rotation_euler=(Vector((x,0,.82))-c.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath='/tmp/_c.png'; bpy.ops.render.render(write_still=True); r.append(cv2.imread('/tmp/_c.png'))
cv2.imwrite(out,np.hstack(r))
