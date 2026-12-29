# bake.py U.blend OUTDIR hour px spp : light on the still things, without the direct sun or lamp (the game's own light does those, so people throw shadows)
import bpy,sys,os,math,time,numpy as np,mathutils
bl,OUT,hour,px,spp=sys.argv[1],os.path.abspath(sys.argv[2]),sys.argv[3],int(sys.argv[4]),int(sys.argv[5]);os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(bl));sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import light;d=light.setup(hour);S=bpy.context.scene;t0=time.time()
for n in('shell','kettle','board','bread','knife','slice1','slice2','cup','bowl1','bowl2','bowl3','bowl4','plate','broom','lamp','lamp_glass','lamp_flame','kitchen_soup'):   # what can be taken leaves no shade behind
    if n in bpy.data.objects and not(hour=='evening' and n in('lamp',)): bpy.data.objects[n].hide_render=True
O=[o for o in bpy.data.objects if o.type=='MESH' and o.get('lit')==1]
bpy.ops.object.select_all(action='DESELECT')
for o in O: o.select_set(True);o.data.uv_layers.active=o.data.uv_layers['Light']
bpy.context.view_layer.objects.active=O[0]
for o in O:   # the picture places stay with the pictures
    for m in o.data.materials:
        t=m.node_tree
        if 'UVkeep' not in t.nodes:
            u=t.nodes.new('ShaderNodeUVMap');u.name='UVkeep';u.uv_map='UVMap'
            for n in list(t.nodes):
                if n.type=='TEX_IMAGE': t.links.new(u.outputs[0],n.inputs[0])
def uvname():
    for o in bpy.data.objects:
        if o.type=='MESH' and o.data.uv_layers: o.data.uv_layers[0].name='UVMap'
uvname()
def bake(name,samples,**k):
    im=bpy.data.images.new(name,px,px,float_buffer=True,alpha=True);im.colorspace_settings.name='Non-Color';im.generated_color=(0,0,0,0)
    for m in bpy.data.materials:
        if not m.node_tree: continue
        n=m.node_tree.nodes.get('BAKE') or m.node_tree.nodes.new('ShaderNodeTexImage');n.name='BAKE';n.image=im;m.node_tree.nodes.active=n
        for l in list(m.node_tree.links):
            if l.to_node==n: m.node_tree.links.remove(l)
    S.cycles.samples=samples;S.cycles.use_denoising=False;bpy.ops.object.bake(type='DIFFUSE',margin=0,use_clear=True,**k);a=np.empty(px*px*4,'f4');im.pixels.foreach_get(a);return a.reshape(px,px,4)
bg=S.world.node_tree.nodes['Background'].inputs[1];k=bg.default_value;L_=[o for o in bpy.data.objects if o.type=='LIGHT' and not o.name.startswith('portal')]
for o in L_: o.hide_render=True
sky=bake('sky',spp,pass_filter={'DIRECT','INDIRECT'});print('sky',time.time()-t0,flush=True)
for o in L_: o.hide_render=False
bg.default_value=0
lamp=bake('lamp',spp,pass_filter={'INDIRECT'});print('lamp',time.time()-t0,flush=True)
# two pictures, so that they can be weighed against each other without working them out again
np.savez_compressed(f'{OUT}/{hour}.npz',sky=sky[...,:3].astype('f2'),lamp=lamp[...,:3].astype('f2'),alpha=(sky[...,3]>0))
