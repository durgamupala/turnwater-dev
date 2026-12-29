import bpy,sys,math,cv2,numpy as np; exec(open('wsee.py').read().split("ob(d['V']")[0].replace("d=np.load(sys.argv[1]); out=sys.argv[2]","out=sys.argv[1]"))
z=np.load(sys.argv[2]); cy=float(sys.argv[3]); ob(z['P'],z['F'],0,(.5,.5,.5)); ob(z['G'],z['Q'],0,(.1,.5,.15)); ob(z['P'],z['F'],5,(.5,.5,.5))
sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.cycles.use_denoising=True; sc.render.resolution_x,sc.render.resolution_y=480,560; w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[1].default_value=.5; w.node_tree.nodes['Background'].inputs[0].default_value=(1,1,1,1)
s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); sc.collection.objects.link(s); s.data.energy=3; s.rotation_euler=(math.radians(50),0,math.radians(-40)); c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(c); sc.camera=c; c.data.lens=70; r=[]
for az in(0,80,180):
    t=math.radians(az); c.location=(math.sin(t)*2.2,-math.cos(t)*2.2,cy); c.rotation_euler=(Vector((0,0,cy))-c.location).to_track_quat('-Z','Y').to_euler(); sc.render.filepath='/tmp/_gg.png'; bpy.ops.render.render(write_still=True); r.append(cv2.imread('/tmp/_gg.png'))
cv2.imwrite(out,np.hstack(r))
