# townlight.py : sets the hour and the trees on the open town.blend. morning: sun low from the gorge side. evening: after sunset, every lamp burns
import bpy,math,mathutils,os,json,random
W=os.environ.get('W','/home/user/w')
def sky(pic,k,turn=0):
    S=bpy.context.scene;w=bpy.data.worlds.new('w');S.world=w;w.use_nodes=True;t=w.node_tree;b=t.nodes['Background'];e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(f'{W}/ph/hdri/{pic}.hdr');m=t.nodes.new('ShaderNodeMapping');m.inputs['Rotation'].default_value[2]=turn;c=t.nodes.new('ShaderNodeTexCoord');t.links.new(c.outputs['Generated'],m.inputs[0]);t.links.new(m.outputs[0],e.inputs[0]);q=t.nodes.new('ShaderNodeVectorMath');q.operation='MINIMUM';q.inputs[1].default_value=(6,6,6);t.links.new(e.outputs[0],q.inputs[0]);t.links.new(q.outputs[0],b.inputs[0]);b.inputs[1].default_value=k
KINDS=[('tree_small_02',None),('island_tree_01',None)]
def trees():
    sp=json.load(open(W+'/town/spots.json'));R=random.Random(3);C=[]
    for n,_ in KINDS:
        a=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{W}/ph/{n}/{n}.gltf');o=[q for q in bpy.data.objects if q not in a];co=bpy.data.collections.new('T_'+n);h=0
        for q in o:
            for c in list(q.users_collection): c.objects.unlink(q)
            co.objects.link(q)
            if q.type=='MESH': h=max(h,max((q.matrix_world@mathutils.Vector(v)).z for v in q.bound_box))
        C.append((co,h));print(n,len(o),h,sum(len(q.data.polygons) for q in o if q.type=='MESH'))
        for m in {s.material for q in o if q.type=='MESH' for s in q.material_slots}:
            for x in m.node_tree.nodes:
                if x.type=='BSDF_PRINCIPLED': x.inputs['Specular IOR Level'].default_value=.2
    from ground import height
    extra=[]
    for i in range(420):   # hedgerow trees and the wood's edge on the far side, small in the picture
        x,z=R.uniform(-330,430),R.uniform(345,720)
        if math.hypot((x-35)/1.25,z-622)>165 or R.random()<.0: extra.append((x,z,R.uniform(6,12)))
    for x,z,h in sp['trees']+extra:
        co,H=C[R.random()<.4]
        for j in range(4 if z<345 else 3): e=bpy.data.objects.new('tree',None);e.instance_type='COLLECTION';e.instance_collection=co;s=h/H*(1 if j==0 else R.uniform(.78,.98));e.scale=(s,s,s*R.uniform(.9,1.1));e.rotation_euler=(0,0,R.uniform(0,6.28));e.location=(x,-z,float(height(x,z))-.1);bpy.context.scene.collection.objects.link(e)
def setup(hour,tr=True):
    S=bpy.context.scene;S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.max_bounces=5;S.cycles.diffuse_bounces=3;S.cycles.transparent_max_bounces=12;S.cycles.sample_clamp_indirect=4;S.cycles.caustics_reflective=False;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
    if tr: trees()
    if hour=='morning':
        sky('kloofendal_43d_clear_puresky',1.0,math.radians(0));l=bpy.data.lights.new('sun','SUN');l.energy=3.2;l.color=(1,.88,.72);l.angle=.009;o=bpy.data.objects.new('sun',l);x,y,z=.2,-.55,-1.0;o.rotation_euler=mathutils.Vector((x,-z,y)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o)
    else:
        sky('qwantani_dusk_2_puresky',.05)
        for m,p in(('lit',2.2),('flame',14)): bpy.data.materials[m].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=p
        for x,z in json.load(open(W+'/town/spots.json'))['lamps']: l=bpy.data.lights.new('l','POINT');l.energy=55;l.color=(1,.6,.28);l.shadow_soft_size=.1;o=bpy.data.objects.new('l',l);o.location=(x,-z,3.75);S.collection.objects.link(o)
