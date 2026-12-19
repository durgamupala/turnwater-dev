# eye-check shot: looking down through river ice onto the gravel bed, frozen_lake light
import bpy, sys, math, os, mathutils
a=sys.argv[sys.argv.index('--')+1:]; G,HDR,TEX,OUT,RES=a[0],a[1],a[2],a[3],int(a[4])
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=G)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; e=nt.nodes.new('ShaderNodeTexEnvironment'); e.image=bpy.data.images.load(HDR); nt.links.new(e.outputs[0], nt.nodes['Background'].inputs[0])
bpy.ops.mesh.primitive_plane_add(size=12, location=(0,0,-0.18)); bed=bpy.context.object
m=bpy.data.materials.new('bed'); m.use_nodes=True; n=m.node_tree.nodes; t=n.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(os.path.join(TEX,'river_small_rocks_d.webp'))
mp=n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(6,6,1); tc=n.new('ShaderNodeTexCoord'); m.node_tree.links.new(tc.outputs['UV'],mp.inputs[0]); m.node_tree.links.new(mp.outputs[0],t.inputs[0])
mx=n.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs['Factor'].default_value=1; mx.inputs['B'].default_value=(0.35,0.42,0.45,1)
m.node_tree.links.new(t.outputs[0],mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'],n['Principled BSDF'].inputs['Base Color']); n['Principled BSDF'].inputs['Roughness'].default_value=0.3; bed.data.materials.append(m)
cam=bpy.data.cameras.new('c'); cam.lens=40; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.location=(0.7,-1.1,1.25); co.rotation_euler=(mathutils.Vector((0.05,0,0.1))-co.location).to_track_quat('-Z','Y').to_euler()
cam.dof.use_dof=True; cam.dof.focus_distance=(co.location-mathutils.Vector((0.05,0,0.1))).length; cam.dof.aperture_fstop=5.6
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.render.resolution_x=RES; sc.render.resolution_y=int(RES*0.75); sc.cycles.max_bounces=16; sc.cycles.transmission_bounces=16; sc.view_settings.view_transform='AgX'
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True); print('SHOT_DONE')
