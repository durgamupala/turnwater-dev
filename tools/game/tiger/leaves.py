"""The tropical plants: python leaves.py DIR_OF_GLTF OUT.glb. Every single plant out of the Poly Haven sets, its foot at 0, thinned, all sharing small pictures."""
import bpy,sys,os,numpy as np
from mathutils import Matrix,Vector
IN,OUT=sys.argv[-2:];bpy.ops.wm.read_factory_settings(use_empty=True)
# set: most triangles for each plant, which of its plants (None = all)
W={'anthurium_botany_01':(900,(0,1,2)),'calathea_orbifolia_01':(1100,(0,1)),'pachira_aquatica_01':(1800,(7,)),'potted_plant_02':(1800,(1,)),'fern_02':(800,(1,2)),'flower_gazania':(900,(6,7)),'periwinkle_plant':(1200,(0,1)),'potted_plant_04':(1200,(2,3))}
keep=[]
for a,(n,who) in W.items():
    was=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=f'{IN}/{a}/{a}.gltf');new=[o for o in bpy.data.objects if o not in was];i=0
    for o in sorted([o for o in new if o.type=='MESH'],key=lambda o:o.name):
        if i not in who: i+=1;continue
        t=sum(len(p.vertices)-2 for p in o.data.polygons);M=o.matrix_world.copy();o.parent=None;o.matrix_world=Matrix.Identity(4);o.data=o.data.copy();o.data.transform(M)
        c=np.empty(len(o.data.vertices)*3,np.float32);o.data.vertices.foreach_get('co',c);c=c.reshape(-1,3);lo,hi=c.min(0),c.max(0);f=c[c[:,2]<lo[2]+(hi[2]-lo[2])*.08];m=f.mean(0)
        o.data.transform(Matrix.Translation(Vector((-m[0],-m[1],-max(lo[2],-.02)))))
        if t>n:
            d=o.modifiers.new('d','DECIMATE');d.ratio=n/t;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d')
        o.name=f'{a}_{i}';o.data.name=o.name;print(o.name,t,len(o.data.polygons),(hi-lo).round(2),[m.name for m in o.data.materials]);i+=1;keep.append(o)
for o in list(bpy.data.objects):
    if o not in keep:bpy.data.objects.remove(o)
for m in bpy.data.materials:
    if m.use_nodes:
        b=next((n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if b:
            for k in('Roughness','Metallic'):
                for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
            b.inputs['Roughness'].default_value=.55;b.inputs['Metallic'].default_value=0
for im in bpy.data.images:
    if im.size[0]: 
        s=512 if 'nor' in im.name or 'rough' in im.name.lower() or 'arm' in im.name.lower() else 768
        if im.size[0]>s: im.scale(s,s)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_yup=True,export_image_format='WEBP',export_image_quality=78)
