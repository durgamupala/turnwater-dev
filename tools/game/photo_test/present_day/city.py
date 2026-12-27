import bpy,math,random,sys,os
from mathutils import Matrix as Mx, Vector as V
A='/tmp/w16/a/'; R=random.Random(5)
def imp(n):
    was=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{A}{n}/{n}.gltf'); o=[x for x in bpy.data.objects if x not in was]
    for x in o:
        if x.type=='MESH': x.data.transform(x.matrix_world); x.matrix_world=Mx(); 
    for x in o: x.parent=None
    for x in o:
        if x.type!='MESH': bpy.data.objects.remove(x)
    d={x.name.split('.')[0]:x.data for x in bpy.data.objects if x not in was}
    for x in [x for x in bpy.data.objects if x not in was]: bpy.data.objects.remove(x)
    return d
G={}
def put(me,g,M,mats=None):
    o=bpy.data.objects.new(g,me.copy() if mats else me); bpy.context.scene.collection.objects.link(o)
    o.matrix_world=M
    if mats:
        for i,m in enumerate(o.data.materials): o.data.materials[i]=mats.get(m.name,m)
    G.setdefault(g,[]).append(o); return o
def mat(n,col=(.5,.5,.5),rough=.7,tex=None,scale=1,nor=None,emit=None,tint=None,metal=0,uv=False,flat=False):
    m=bpy.data.materials.new(n); m.use_nodes=True; N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if tex:
        tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/scale,)*3; mp.inputs['Rotation'].default_value=(math.radians(-90) if flat else 0,0,0); L.new(tc.outputs['UV' if uv else 'Object'],mp.inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(tex,check_existing=True); L.new(mp.outputs[0],t.inputs[0]); s=t.outputs[0]
        if tint: x=N.new('ShaderNodeMixRGB'); x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[2].default_value=(*tint,1); L.new(s,x.inputs[1]); s=x.outputs[0]
        if emit: L.new(s,b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value=emit; b.inputs['Base Color'].default_value=(.01,.01,.01,1)
        else: L.new(s,b.inputs['Base Color'])
        if nor: q=N.new('ShaderNodeTexImage'); q.image=bpy.data.images.load(nor,check_existing=True); q.image.colorspace_settings.name='Non-Color'; L.new(mp.outputs[0],q.inputs[0]); k=N.new('ShaderNodeNormalMap'); L.new(q.outputs[0],k.inputs['Color']); L.new(k.outputs[0],b.inputs['Normal'])
    elif emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    return m
def crack(m):
    N,L=m.node_tree.nodes,m.node_tree.links; b=N['Principled BSDF']; f=b.inputs['Base Color'].links[0].from_socket; tc=N.new('ShaderNodeTexCoord'); mp=N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(1/3,)*3; mp.inputs['Rotation'].default_value=(0,0,math.radians(8)); L.new(tc.outputs['Object'],mp.inputs[0]); t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(A+'asphalt_02/Diffuse.jpg'); L.new(mp.outputs[0],t.inputs[0])
    n=N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=.33; n.inputs['Detail'].default_value=3; L.new(tc.outputs['Object'],n.inputs['Vector']); r=N.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=.50; r.color_ramp.elements[1].position=.56; L.new(n.outputs[0],r.inputs[0]); g=N.new('ShaderNodeMixRGB'); g.blend_type='MULTIPLY'; g.inputs[0].default_value=1; g.inputs[2].default_value=(.75,.75,.76,1); L.new(t.outputs[0],g.inputs[1]); x=N.new('ShaderNodeMixRGB'); L.new(r.outputs[0],x.inputs[0]); L.new(f,x.inputs[1]); L.new(g.outputs[0],x.inputs[2]); L.new(x.outputs[0],b.inputs['Base Color'])
def box(g,lo,hi,m,M=Mx()):
    x,y,z=lo; X,Y,Z=hi; me=bpy.data.meshes.new(g); me.from_pydata([(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],[],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]); me.materials.append(m); return put(me,g,M)
def quad(g,p,m,M=Mx()):
    me=bpy.data.meshes.new(g); me.from_pydata(p,[],[(0,1,2,3)]); u=me.uv_layers.new(name='UVMap'); 
    for i,c in enumerate(((0,0),(1,0),(1,1),(0,1))): u.data[i].uv=c
    me.materials.append(m); return put(me,g,M)
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True); S=bpy.context.scene; K=imp('modular_urban_apartments_facade'); T={n:imp(n) for n in ('covered_car','modular_fire_escape','street_lamp_01','fire_hydrant','trashbag','metal_trash_can','rollershutter_door','exterior_aircon_unit','utility_box_01','utility_box_02','water_manhole_cover','planter_box_01','cardboard_box_01')}
    kit={m for d in K.values() for m in d.materials}; print('KIT',[ (m.name) for m in kit])
    steel=mat('steel',(.035,.037,.04),.4); warm=[mat(f'in{i}',tex=f'/tmp/w16/in{i}.png',emit=3.2,uv=True) for i in range(4)]; lit=[mat('lit0',tex='/tmp/w16/in0.png',emit=1.5,scale=2.9,flat=True),mat('lit1',(1,.66,.36),emit=.7),mat('lit2',(.55,.70,1),emit=.35),mat('lit3',tex='/tmp/w16/in2.png',emit=1.2,scale=2.9,flat=True),mat('pane',(.012,.014,.017),.06)]; GL=[m.name for m in kit if 'glass' in m.name][0]; sign=[mat('sign0',(.030,.075,.070),.5),mat('sign1',(.14,.055,.03),.5),mat('sign2',(.05,.055,.075),.5)]
    asphalt=mat('asphalt',tex=A+'asphalt_04/Diffuse.jpg',scale=4.04,nor=A+'asphalt_04/nor_gl.jpg',tint=(.36,.36,.37)); crack(asphalt); pav=mat('pav',tex=A+'concrete_pavers_02/Diffuse.jpg',scale=2,nor=A+'concrete_pavers_02/nor_gl.jpg',tint=(.62,.61,.60)); kerb=mat('kerb',(.23,.225,.215),.8); paint=mat('paint',(.42,.42,.40),.7)
    # ground
    quad('road',[(-4.2,-8,0),(4.2,-8,0),(4.2,52,0),(-4.2,52,0)],asphalt)
    for s in (-1,1):
        a,b=sorted((s*4.35,s*7.6)); quad('walk',[(a,-8,.14),(b,-8,.14),(b,52,.14),(a,52,.14)],pav); y=-8
        while y<52: a,b=sorted((s*4.2,s*4.36)); box('walk',(a,y+.005,-.1),(b,y+.995,.145),kerb); y+=1
    for y in range(-6,50,6): box('road',(-.06,y,-.02),(.06,y+2.6,.004),paint)
    for x in (-3.4,-2.6,-1.8,-1,-.2,.6,1.4,2.2,3.0): box('road',(x,13.4,-.02),(x+.42,16.2,.004),paint)
    # houses: bays of 3 m, from `y0` on; turn: the kit looks to -y
    tints=[(.95,.86,.80,.85),(1.9,1.8,1.6,.35),(.62,.63,.66,.12),(2.0,1.95,1.85,.10),(.8,.62,.55,1)]
    def house(g,s,y0,bays,floors,tint,ground,esc=None):
        mats={}
        for m in kit:
            if any(w in m.name.lower() for w in ('wall','brick','plaster','facade')) and 'window' not in m.name.lower() or True:
                q=m.copy(); 
                if 'glass' not in m.name.lower() and m.node_tree:
                    N,L=q.node_tree.nodes,q.node_tree.links; b=[n for n in N if n.type=='BSDF_PRINCIPLED'][0]; i=b.inputs['Base Color']
                    if i.links: f=i.links[0].from_socket; x=N.new('ShaderNodeMixRGB'); x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[2].default_value=(*tint[:3],1); hs=N.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value=tint[3] if 'plaster' in m.name else .5; L.new(f,hs.inputs['Color']); L.new(hs.outputs[0],x.inputs[1]); L.new(x.outputs[0],i)
                mats[m.name]=q
        # frame: local x along the front, -y out of the wall
        F=Mx.Translation((s*7.6,y0 if s>0 else y0+3*bays,.14))@Mx.Rotation(math.radians(-90 if s>0 else 90),4,'Z')
        if s>0: F=Mx.Translation((s*7.6,y0+3*bays,.14))@Mx.Rotation(math.radians(-90),4,'Z')
        else: F=Mx.Translation((s*7.6,y0,.14))@Mx.Rotation(math.radians(90),4,'Z')
        def bay(n,i,z,native,xn): put(K[n],g,F@Mx.Translation((3*i-xn,0,z-native)),mats)
        for i in range(bays):
            k=ground[i%len(ground)]; 
            if k=='d': bay('wall_door_centered_large_01',i,0,0,8); bay('door_centered_large_01',i,0,0,8)
            elif k=='e': bay('wall_door_centered_small_01',i,0,0,12); bay('door_centered_small_01',i,0,0,12)
            elif k=='w': bay('wall_window_centered_large_01',i,0,4,8); bay('window_centered_large_01',i,0,4,8)
            else: # a shop: frame, pane with its room, board above
                B=F@Mx.Translation((3*i,0,0)); w=warm[int(k)%4] if k in '0123' else None
                if w:
                    quad(g,[(.12,.55,.5),(2.88,.55,.5),(2.88,.55,2.45),(.12,.55,2.45)],w,B)
                    for p in ((0,-.03,0,.12,.54,3),(2.88,-.03,0,3,.54,3),(.12,-.02,0,2.88,.12,.5),(.12,-.02,2.42,2.88,.12,2.5),(1.46,-.01,.5,1.54,.06,2.42),(.12,.0,2.5,2.88,.5,3)): box(g,p[:3],p[3:],steel,B)
                    box(g,(.12,.1,.45),(2.88,.54,.5),steel,B)
                else:
                    for q in range(2): put(T['rollershutter_door']['rollershutter_door'],g,B@Mx.Translation((.8+1.4*q,.12,0))@Mx.Diagonal((1.25,1,1.06,1)))
                    for p in ((0,-.02,0,.14,.3,3),(2.86,-.02,0,3,.3,3),(1.42,-.02,0,1.58,.3,3),(0,0,2.5,3,.3,3),(0,.13,0,3,.3,2.6)): box(g,p[:3],p[3:],steel,B)
                box(g,(.0,-.10,2.52),(3,.02,2.96),sign[(i+int(y0))%3],B)
            bay('cornice_standard_standard_01',i,3.0,3.4,-3)
            for fl in range(1,floors):
                z=3.2+3*(fl-1); t=R.choice(['window_centered_double','window_centered_large','window_centered_small','window_centered_double']); xn={'d':16,'l':8,'s':12}[t.split('_')[2][0]]; v=3 if fl==floors-1 else 1+(fl%2); zn=4*v
                bay(f'wall_{t}_0{v}',i,z,zn,xn); r=R.random(); put(K[f'{t}_0{v}'],g,F@Mx.Translation((3*i-xn,0,z-zn)),{**mats,GL:lit[0 if r<.2 else 1 if r<.33 else 2 if r<.38 else 3 if r<.45 else -1]})
                if R.random()<.16: put(next(iter(T['exterior_aircon_unit'].values())),g,F@Mx.Translation((3*i+.02,-.30,z+.6))@Mx.Rotation(0,4,'Z'))
            bay('crown_standard_standard_01',i,3.2+3*(floors-1),4.0,-3)
        h=3.2+3*(floors-1)+.5; box(g,(0,.5,0),(3*bays,.6,h),steel,F); box(g,(0,0,0),(.02,9,h),mats and steel,F); box(g,(3*bays-.02,0,0),(3*bays,9,h),steel,F)
        if esc is not None:
            E=T['modular_fire_escape']
            for fl in range(1,floors-0):
                z=3.2+3*(fl-1); X=F@Mx.Translation((esc,-.78,z)); 
                put(E['modular_fire_escape_platform_middle'],'iron',X@Mx.Translation((0,0,-4.05))); put(E['modular_fire_escape_railing_middle'],'iron',X@Mx.Translation((0,0,-5.05)))
                if fl<floors-1: put(E['modular_fire_escape_stairs'],'iron',X@Mx.Translation((0,0,.9))@Mx.Diagonal((1,1,.75,1)))
    house('R1',1,-7,4,4,tints[0],'1e0s',5.2); house('R2',1,5,3,5,tints[3],'s2d'); house('R3',1,14,5,4,tints[2],'3ds1w',7.5); house('R4',1,29,7,5,tints[1],'0ds2sew')
    house('L1',-1,-7,4,5,tints[2],'wds1'); house('L2',-1,5,4,4,tints[1],'0d2s',6.2); house('L3',-1,17,4,5,tints[0],'s3ew'); house('L4',-1,29,7,4,tints[3],'d1s0ses')
    # the far end
    g='End'; F=Mx.Translation((-9,52,.14))
    mats={}
    for i in range(6):
        for fl in range(5):
            t='wall_window_centered_double_0'+('3' if fl==4 else '1' if fl%2 else '2'); zn=4*int(t[-1]); put(K[t],g,F@Mx.Translation((3*i-16,0,3*fl-zn))); put(K[t[5:]],g,F@Mx.Translation((3*i-16,0,3*fl-zn)),{GL:lit[R.randrange(4)] if R.random()<.4 else lit[-1]}); 0
        put(K['crown_standard_standard_01'],g,F@Mx.Translation((3*i+3,0,15-4)))
    # things
    P=lambda n:list(T[n].values())
    def thing(n,g,x,y,z=0,r=0,k=1,only=None):
        for a,me in T[n].items():
            if only is None or a in only: put(me,g,Mx.Translation((x,y,z))@Mx.Rotation(math.radians(r),4,'Z')@Mx.Scale(k,4))
    for x,y,r in ((3.15,8.2,2),(3.2,21,181),(-3.2,3.6,1),(-3.15,24.5,-2)): thing('covered_car','cars',x,y,0,r)
    lamp=T['street_lamp_01']; print('LAMP',[(a,[round(min(v.co[i] for v in m.vertices),2) for i in range(3)],[round(max(v.co[i] for v in m.vertices),2) for i in range(3)]) for a,m in lamp.items()])
    for y in (3.2,17.5,32,46):
        for s in (1,-1):
            yy=y+(0 if s>0 else 6.5); thing('street_lamp_01','props',s*4.75,yy,.14,90 if s>0 else -90)
            l=bpy.data.objects.new('l',bpy.data.lights.new('l','POINT')); l.data.energy=560; l.data.color=(1,.70,.42); l.data.shadow_soft_size=.18; l.location=(s*4.75-s*.0,yy,LAMPZ); l.visible_camera=False; box('props',(s*4.75-.07,yy-.07,3.36),(s*4.75+.07,yy+.07,3.62),mat('bulb',(1,.72,.42),emit=14) if not bpy.data.materials.get('bulb') else bpy.data.materials['bulb']); S.collection.objects.link(l)
    thing('fire_hydrant','props',4.9,5.9,.14,200); thing('utility_box_01','props',7.25,13.2,.14,-90); thing('metal_trash_can','props',6.95,3.6,.14,30); thing('planter_box_01','props',-6.9,10.5,.14,90)
    for i,(x,y,r) in enumerate(((6.9,4.5,0),(6.6,4.95,70),(7.0,5.3,140),(-6.9,18.3,30),(-6.7,18.9,100))): thing('trashbag','props',x,y,.14,r)
    thing('cardboard_box_01','props',6.5,4.1,.14,25); thing('water_manhole_cover','road',.9,5.2,.003,20)
    W=bpy.data.worlds.new('w'); S.world=W; W.use_nodes=True; t=W.node_tree; e=t.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(A+'festival_island_dusk.hdr'); mp=t.nodes.new('ShaderNodeMapping'); tc=t.nodes.new('ShaderNodeTexCoord'); t.links.new(tc.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],e.inputs[0]); mp.inputs['Rotation'].default_value=(0,0,math.radians(SKYTURN)); t.links.new(e.outputs[0],t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value=.17
    return S
LAMPZ=3.14; SKYTURN=100
if __name__=='__main__':
    S=build(); c=bpy.data.objects.new('cam',bpy.data.cameras.new('c')); S.collection.objects.link(c); S.camera=c; c.data.sensor_fit='VERTICAL'; c.data.angle=math.radians(62); S.render.engine='CYCLES'; S.cycles.samples=24; S.cycles.use_denoising=True; S.render.threads_mode='FIXED'; S.render.threads=3; S.view_settings.view_transform='AgX'; S.view_settings.exposure=1.0
    m=bpy.data.materials.get('asphalt').node_tree.nodes['Principled BSDF']; m.inputs['Roughness'].default_value=.22
    print('TRIS',sum(len(o.data.loop_triangles) or (o.data.calc_loop_triangles() or len(o.data.loop_triangles)) for v in G.values() for o in v),{k:len(v) for k,v in G.items()})
    for i,(p,q,w) in enumerate((((1.9,-2.7,1.62),(1.2,8,1.5),393),((0,-14,14),(0,14,0),620))):
        c.location=p; c.rotation_euler=(V(q)-V(p)).to_track_quat('-Z','Y').to_euler(); S.render.resolution_x=w; S.render.resolution_y=739; S.render.filepath=f'/tmp/w16/c{i}.png'; bpy.ops.render.render(write_still=True)
