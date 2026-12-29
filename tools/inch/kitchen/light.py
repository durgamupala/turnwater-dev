# the two hours. One place for all numbers of the light, also read by the game (light.json)
import bpy,math,mathutils,os,json
W=os.environ.get('WORK','/home/user/w')
HOURS={'morning':dict(sky='kloofendal_43d_clear_puresky',turn=0,sky_k=10.0,sun=(0.2,-.55,-1.0),sun_e=15.0,sun_c=(1,.86,.68),hide=['window_plank','bowl3','bowl4','plate','kitchen_soup','lamp_flame'],lamp=0),
 'evening':dict(sky='qwantani_dusk_2_puresky',turn=0,sky_k=1.2,sun=None,lamp=42,lamp_c=(1,.62,.30),hide=['shell','board','bread','knife','slice1','slice2','cup','front_door'])}
def setup(h):
    d=HOURS[h];S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.max_bounces=8;S.cycles.diffuse_bounces=6;S.cycles.sample_clamp_indirect=6;S.cycles.caustics_reflective=False
    S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast';S.view_settings.exposure=0
    w=bpy.data.worlds.new(h);S.world=w;w.use_nodes=True;t=w.node_tree;b=t.nodes['Background'];e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(f"{W}/ph/hdri/{d['sky']}.hdr");m=t.nodes.new('ShaderNodeMapping');m.inputs['Rotation'].default_value[2]=d['turn'];c=t.nodes.new('ShaderNodeTexCoord');t.links.new(c.outputs['Generated'],m.inputs[0]);t.links.new(m.outputs[0],e.inputs[0])
    # the disc of the sun in the picture is cut off: the sun is a lamp of its own
    k=t.nodes.new('ShaderNodeVectorMath');k.operation='MINIMUM';k.inputs[1].default_value=(3,3,3);t.links.new(e.outputs[0],k.inputs[0]);t.links.new(k.outputs[0],b.inputs[0]);b.inputs[1].default_value=d['sky_k']
    # ground outside, so that light comes up through the window as well
    me=bpy.data.meshes.new('g');me.from_pydata([(-60,60,-.05),(90,60,-.05),(90,-90,-.05),(-60,-90,-.05)],[],[(0,1,2,3)]);g=bpy.data.objects.new('ground_out',me);S.collection.objects.link(g);mt=bpy.data.materials.new('g');mt.use_nodes=True;mt.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.16,.17,.10,1);me.materials.append(mt)
    # the four outer corners of the walls: no light comes in through a slit
    for a,c in((10.55,7.4),(14.8,7.4),(10.55,12.65),(14.8,12.65)):
        me=bpy.data.meshes.new('corner');x0,x1,z0,z1=a,a+.25,c,c+.25;me.from_pydata([(x,-z,y) for y in(.0,3.2) for x,z in((x0,z0),(x1,z0),(x1,z1),(x0,z1))],[],[(0,1,2,3),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]);S.collection.objects.link(bpy.data.objects.new('corner',me))
    if d['sun']:
        l=bpy.data.lights.new('sun','SUN');l.energy=d['sun_e'];l.color=d['sun_c'];l.angle=.009;o=bpy.data.objects.new('sun',l);x,y,z=d['sun'];o.rotation_euler=mathutils.Vector((x,-z,y)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
    if d['lamp']:
        l=bpy.data.lights.new('lamp','POINT');l.energy=d['lamp'];l.color=d['lamp_c'];l.shadow_soft_size=.012;o=bpy.data.objects.new('lamp_light',l);p=bpy.data.objects['lamp_flame'].location;o.location=(p.x,p.y,p.z+.095);S.collection.objects.link(o)
        # the white inside of the shade throws the rest down
        l=bpy.data.lights.new('shade','AREA');l.shape='DISK';l.size=.2;l.energy=d['lamp']*.45;l.color=d['lamp_c'];o=bpy.data.objects.new('lamp_shade_light',l);o.location=(p.x,p.y,p.z+.165);S.collection.objects.link(o);o.visible_camera=False
    # tells the tracer where the sky comes in: far less grain
    for n,(x,y,z,w_,h_,turn) in (('window',(12.4,1.9,12.99,1.5,1.2,math.pi)),('door',(12.8,1.35,7.42,1.0,2.1,0))):
        if n=='door' and 'front_door' not in d['hide']: continue
        l=bpy.data.lights.new('portal_'+n,'AREA');l.shape='RECTANGLE';l.size=w_;l.size_y=h_;l.cycles.is_portal=True;o=bpy.data.objects.new('portal_'+n,l);o.location=(x,-z,y);o.rotation_euler=(math.pi/2,0,0) if n=='window' else (-math.pi/2,0,0);S.collection.objects.link(o)
    for n in d['hide']:
        if n in bpy.data.objects: bpy.data.objects[n].hide_render=True
    if 'lamp_glass' in bpy.data.objects:
        bpy.data.objects['lamp_glass'].visible_shadow=False;bpy.data.objects['lamp_flame'].visible_shadow=False
        gm=bpy.data.materials.get('glass')
        if gm: p=gm.node_tree.nodes['Principled BSDF'];p.inputs['Transmission Weight'].default_value=1;p.inputs['Roughness'].default_value=.02;p.inputs['IOR'].default_value=1.1
    return d
