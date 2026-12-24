"""Better 1905 pieces for the player's own house: the same node names as the pieces they replace, one picture and few draws each.

  python homeset.py join  FULL.glb OUT.blend            every moving part becomes one mesh (glass stays its own)
  METAL=1 python lighten.py OUT.blend DIR 1 PX          light copies + shared picture
  python homeset.py write DIR/low.blend DIR OUT.glb     a plain glb: node names, `tw` words and hinges as before
"""
import json, os, re, subprocess, sys
import bpy
import numpy as np
from mathutils import Vector

# triangles for each moving part, first match wins
TRIS = (('_c_plate', 1100), ('_c_mug', 560), ('_c_bowls', 900), ('_c_bread', 1300), ('_c_flour_lid', 160), ('_c_flour', 620), ('_c_milk', 1700), ('_c_cutlery', 420), ('_c_glass', 60), ('_c_soap', 80), ('_c_brush', 160), ('_c_pan', 1900),
        ('dresser_door', 1300), ('sink_unit_door', 560), ('drawer', 340), ('lever', 168), ('sink_unit', 9000), ('dining_table', 4200), ('kitchen_dresser', 3400))
SAME = re.compile(r'(_c_(?:plate|mug|cutlery|glass)|_drawer)\d$')      # these are copies of one shape
what = sys.argv[1]


def mend(n, P):
    """small faults of the first bodies, put right on the way"""
    if 'dresser_rail' in n: w = max(abs(p.x) for p in P); P = [Vector((p.x * .714 / w, p.y, p.z)) for p in P]      # plate rails reach the sides
    if 'sink_unit_drainer_LOD' in n or 'sink_unit_flutes' in n: e = next(o for o in bpy.data.objects if o.name.startswith('sink_unit_bowl_LOD0')); x = max((e.matrix_world @ v.co).x for v in e.data.vertices) + .0015; P = [Vector((max(x, p.x), p.y, p.z)) for p in P]   # the board stops at the sink
    return P



def dull(m):
    """bare, unwaxed wood inside a drawer"""
    q = bpy.data.materials.get(m.name + ' bare')
    if q: return q
    q = m.copy(); q.name = m.name + ' bare'; nt = q.node_tree; b = nt.nodes['Principled BSDF']; [nt.links.remove(l) for k in ('Normal', 'Roughness') for l in list(b.inputs[k].links)]; b.inputs['Roughness'].default_value = .85; return q


if what == 'join':
    src, out = sys.argv[2:4]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src); sc = bpy.context.scene; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); seen = {}; made = []
    for e in [o for o in sc.objects if o.type == 'EMPTY']:
        kids = [k for k in e.children if k.type == 'MESH' and ('LOD' not in k.name or 'LOD0' in k.name)]
        if not kids: continue
        for clear in (False, True):
            V = []; F = []; M = []; UV = []; mats = []; N = []
            for k in kids:
                me = k.data; L = e.matrix_world.inverted() @ k.matrix_world; see = [bool(m and ('glass' in m.name or 'water' in m.name)) for m in me.materials]; b = len(V); V += mend(k.name, [L @ v.co for v in me.vertices]); uv = me.uv_layers[0].data if me.uv_layers else None
                for p in me.polygons:
                    if see[p.material_index] != clear: continue
                    m = me.materials[p.material_index]
                    if 'drawer' in k.name and '_box_' in k.name: m = dull(m)
                    if m not in mats: mats.append(m)
                    F.append([b + i for i in p.vertices]); M.append(mats.index(m)); UV += [tuple(uv[i].uv) if uv else (0, 0) for i in p.loop_indices]; N += [(L.to_3x3() @ me.corner_normals[i].vector).normalized() for i in p.loop_indices]
            if e.name == 'kitchen_dresser' and not clear:      # the rail between drawers and doors, missing in the first body: you saw the bowls through the gap
                b = len(V); V += [Vector((x, y, z)) for z in (.640, .679) for x, y in ((-.728, -.236), (.728, -.236), (.728, -.215), (-.728, -.215))]
                for f in ((0, 1, 5, 4), (4, 5, 6, 7), (3, 2, 1, 0), (2, 3, 7, 6)):
                    F.append([b + i for i in f]); M.append(next(i for i, m in enumerate(mats) if 'green' in m.name)); q = [V[b + i] for i in f]; n = (q[1] - q[0]).cross(q[2] - q[0]).normalized(); N += [n] * 4; UV += [(p.x, p.z + p.y) for p in q]
            if not F: continue
            n = 'sink_unit_water_stream' if e.name == 'sink_unit_water' else e.name + ('__glass' if clear else '__m'); key = SAME.sub(r'\1', e.name) + str(clear); me = seen.get(key)
            if not me:
                me = bpy.data.meshes.new(n); me.from_pydata(V, [], F); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', [True] * len(F)); me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(UV).ravel()); me.normals_split_custom_set(N); me.validate(); seen[key] = me
            o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); o.parent = e; made.append(o)
            if not clear: o['tw_group'] = 'thing'; o['tw_tris'] = next(t for k, t in TRIS if k in e.name)
    for o in [o for o in sc.objects if o.type == 'MESH' and o not in made]: bpy.data.objects.remove(o)
    for m in bpy.data.materials:                      # waxed, not wet
        if 'oak' in m.name and m.node_tree and (b := m.node_tree.nodes.get('Principled BSDF')) and b.inputs['Roughness'].is_linked: x = m.node_tree.nodes.new('ShaderNodeMath'); x.operation = 'MAXIMUM'; x.inputs[1].default_value = .46; m.node_tree.links.new(b.inputs['Roughness'].links[0].from_socket, x.inputs[0]); m.node_tree.links.new(x.outputs[0], b.inputs['Roughness'])
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out); print('JOIN', len(made), 'parts from', len(seen), 'shapes')
else:
    from PIL import Image
    src, d, out = sys.argv[2:5]; bpy.ops.wm.open_mainfile(filepath=src); sc = bpy.context.scene; g = lambda k: Image.open(f'{d}/thing_{k}.png'); r, m = g('rough').convert('L'), g('metal').convert('L')
    g('col').convert('RGB').save(f'{d}/t_col.png'); g('nor').convert('RGB').save(f'{d}/t_nor.png'); Image.merge('RGB', (Image.new('L', r.size, 255), r, m)).save(f'{d}/t_orm.png')
    mt = bpy.data.materials['thing']; mt.name = os.path.basename(out)[:-4] + ' 1905'; mt.use_backface_culling = False; nt = mt.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); p = nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(p.outputs[0], o.inputs[0])
    def tex(k, space): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{d}/t_{k}.png'); t.image.colorspace_settings.name = space; return t.outputs[0]
    nt.links.new(tex('col', 'sRGB'), p.inputs['Base Color']); s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex('orm', 'Non-Color'), s.inputs[0]); nt.links.new(s.outputs[1], p.inputs['Roughness']); nt.links.new(s.outputs[2], p.inputs['Metallic']); n = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tex('nor', 'Non-Color'), n.inputs[1]); nt.links.new(n.outputs[0], p.inputs['Normal'])
    for m in bpy.data.materials:                      # tumblers you can see
        if 'pressed glass' in m.name: b = m.node_tree.nodes['Principled BSDF']; [m.node_tree.links.remove(l) for k in ('Alpha', 'Base Color') for l in b.inputs[k].links]; b.inputs['Alpha'].default_value = .10; b.inputs['Base Color'].default_value = (.5, .6, .58, 1)
    for o in sc.objects:
        if o.type == 'MESH' and o.name.endswith(('__glass', '_stream')) and len(o.data.polygons) > 700 and not o.modifiers: x = o.modifiers.new('d', 'DECIMATE'); x.ratio = 640 / sum(len(p.vertices) - 2 for p in o.data.polygons)
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_apply=True, export_image_format='WEBP', export_image_quality=86, export_yup=True, export_animations=False)
    t = {}; [t.__setitem__(o.name, len(o.data.polygons)) for o in sc.objects if o.type == 'MESH']; print('WRITE', out, os.path.getsize(out), 'parts', len(t), 'triangles', sum(t.values()))
