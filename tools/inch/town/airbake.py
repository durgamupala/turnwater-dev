# airbake.py GAME.blend OUTDIR px spp : the light of the evening on both towns, sky and lamps apart (sky.npz, lamps.npz), and the shapes (air.glb)
import bpy,sys,os,time,math,numpy as np,json
bl,OUT,px,spp=sys.argv[1],os.path.abspath(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]);os.makedirs(OUT,exist_ok=True);bpy.ops.wm.open_mainfile(filepath=os.path.abspath(bl));sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));t0=time.time();D=bpy.data.objects;S=bpy.context.scene
A=[D[n] for n in('houses','air_tower_mesh','halden_church','bridge','walls','cliff_belmar','cliff_halden','river_bed')];G=[D['ground_belmar'],D['ground_halden']]
def sel(L):
    bpy.ops.object.select_all(action='DESELECT');[o.select_set(True) for o in L];bpy.context.view_layer.objects.active=L[0]
for o in A: u=o.data.uv_layers.new(name='Light');o.data.uv_layers.active=u
sel(A);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.1,island_margin=0,area_weight=0,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
SM={'sill':.45,'frame':.25,'lead':.3,'iron':.2,'lit':.2,'glass':.35,'pot':.4}
for o in A:   # small far things get less room in the picture
    u=o.data.uv_layers['Light'].data;a=np.empty(len(u)*2,'f4');u.foreach_get('uv',a);a=a.reshape(-1,2);k=.13 if 'cliff' in o.name or o.name=='river_bed' else 1;q=np.empty(len(o.data.polygons),'i4');o.data.polygons.foreach_get('material_index',q);n=np.empty(len(q),'i4');o.data.polygons.foreach_get('loop_total',n);f=np.array([SM.get(m.name,1)*k for m in o.data.materials])[q];a*=np.repeat(f,n)[:,None];u.foreach_set('uv',a.ravel())
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.pack_islands(rotate=True,rotate_method='CARDINAL',margin_method='FRACTION',margin=.0006,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT');print('unwrapped',time.time()-t0,flush=True)
sel([o for o in D if o.type=='MESH' and o.name!='gun']);[setattr(o.data.uv_layers,'active_index',0) for o in A]
bpy.ops.export_scene.gltf(filepath=OUT+'/air_raw.glb',use_selection=True,export_yup=True,export_image_format='NONE',export_materials='EXPORT',export_normals=False,export_vertex_color='ACTIVE',export_all_vertex_colors=False);print('shapes',time.time()-t0,flush=True)
if spp==0: sys.exit()
import townlight;townlight.setup('evening',False);L=[o for o in D if o.type=='LIGHT'];bg=S.world.node_tree.nodes['Background'].inputs[1];bg.default_value=1;em=[bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'] for n in('lit','flame')]
S.cycles.sample_clamp_indirect=2;D['lamps'].hide_render=True
for m in bpy.data.materials:
    if not m.node_tree: continue
    t=m.node_tree;u=t.nodes.new('ShaderNodeUVMap');u.uv_map='UVMap'
    for n in list(t.nodes):
        if n.type=='TEX_IMAGE' and not n.inputs[0].links: t.links.new(u.outputs[0],n.inputs[0])
def bake(L_,uv,name,sz):
    im=bpy.data.images.new(name,sz,sz,float_buffer=True,alpha=True);im.colorspace_settings.name='Non-Color';im.generated_color=(0,0,0,0)
    for o in L_: o.data.uv_layers.active=o.data.uv_layers[uv]
    sel(L_)
    for m in {s.material for o in L_ for s in o.material_slots}:
        t=m.node_tree;n=t.nodes.get('BAKE') or t.nodes.new('ShaderNodeTexImage');n.name='BAKE';n.image=im;t.nodes.active=n
        for l in list(t.links):
            if l.to_node==n: t.links.remove(l)
    S.cycles.samples=spp;S.cycles.use_denoising=False;bpy.ops.object.bake(type='DIFFUSE',margin=0,use_clear=True,pass_filter={'DIRECT','INDIRECT'});a=np.empty(sz*sz*4,'f4');im.pixels.foreach_get(a);print(name,time.time()-t0,flush=True);return a.reshape(sz,sz,4)
for w in('sky','lamps'):
    for o in L: o.hide_render=w=='sky'
    bg.default_value=1 if w=='sky' else 0;em[0].default_value=0 if w=='sky' else 3;em[1].default_value=0;a=bake(A,'Light',w+'_a',px);g=bake(G,'UVMap',w+'_g',px);np.savez_compressed(f'{OUT}/{w}.npz',a=a[...,:3].astype('f2'),am=a[...,3]>0,g=g[...,:3].astype('f2'),gm=g[...,3]>0)
