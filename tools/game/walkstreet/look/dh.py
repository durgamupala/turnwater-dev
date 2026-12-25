import sys,os; sys.argv=['x']+sys.argv[1:]; ARG=sys.argv[1:]; os.environ.setdefault('WORK','/home/user/walk/'); sys.path.insert(0,'/tmp/st/tools/game/walkstreet')
import kit; from kit import *; import deep, plan
Z=[int(x) for x in ARG[0].split(',')]; hs=[h for h in plan.rows() if h['row']=='far' and round(h['z']+.001) in Z]
if ARG[1]=='count':
    for h in hs:
        o=deep.house(kit,h,None); eyes=[kit.W(x,1.65,z) for x in (-5.5,-3,0,3,5.5) for z in range(-6,74,3)]; T=kit.tidy(kit.gather(o),eyes); c={}
        for q in T: c[q[1].split('|')[0]]=c.get(q[1].split('|')[0],0)+len(q[0])-2
        print('HOUSE',round(h['z']),'shop' if h['shop'] else 'home',sum(c.values()),dict(sorted(c.items(),key=lambda x:-x[1])[:8]))
    sys.exit()
for h in hs:
    deep.house(kit,h,None); g=kit.MB(); g.box(W(h['x']+1.3+3.3,4.6,h['z']+h['L']/2),(6.4,h['L']-.5,9),'dark'); g.done('in')
m=lambda n,m_: None
g=kit.MB(); g.box(W(7.0-.65,0,33),(1.3,90,.24),'slab1'); g.box(W(0,-.05,33),(11.2,90,.1),'ground'); g.done('fl')
for a in ('glass',): pass
so,to=kit.sun(158 if 'sun' not in ARG else 250,33); kit.sky()
c=bpy.data.cameras.new('c'); oc=O.new('c',c); sc.collection.objects.link(oc); sc.camera=oc
cam=[float(x) for x in ARG[2].split(',')]; oc.location=W(cam[0],cam[1],cam[2]); oc.rotation_euler=(W(cam[3],cam[4],cam[5])-oc.location).to_track_quat('-Z','Y').to_euler(); c.angle=math.radians(cam[6])
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=24; sc.cycles.use_denoising=True; W_,H_=(int(x) for x in ARG[3].split('x')); sc.render.resolution_x=W_; sc.render.resolution_y=H_; sc.render.resolution_percentage=100; sc.view_settings.view_transform='AgX'; sc.view_settings.exposure=.8
sc.render.image_settings.file_format='JPEG'; sc.render.filepath=ARG[1]; bpy.ops.render.render(write_still=True)
