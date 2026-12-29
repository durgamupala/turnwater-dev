# export.py U.blend OUTDIR : the shapes (glb, no pictures) and the table of materials for the game
import bpy,sys,os,json;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));out=os.path.abspath(sys.argv[2]);os.makedirs(out,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(sys.argv[1]))
for o in bpy.data.objects:
    if o.type=='MESH':
        o.data.uv_layers[0].name='UVMap'
        while len(o.data.uv_layers)>(2 if o.get('lit')==1 else 1): o.data.uv_layers.remove(o.data.uv_layers[-1])
        o.data.uv_layers.active=o.data.uv_layers[0]
for m in bpy.data.materials:
    if m.node_tree:
        for n in list(m.node_tree.nodes):
            if n.type not in('OUTPUT_MATERIAL','BSDF_PRINCIPLED'): m.node_tree.nodes.remove(n)
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
    if o.type=='MESH' and o.name!='ground_out': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=out+'/raw.glb',use_selection=True,export_yup=True,export_apply=False,export_extras=True,export_materials='EXPORT',export_image_format='NONE',export_attributes=False,export_vertex_color='NONE' if False else 'MATERIAL')
