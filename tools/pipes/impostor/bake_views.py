"""Film bake: path-trace a subject from A azimuths x F frames, once, with 7 light groups, so the game can relight it.
Light groups (view frame): sun from right/left/above/front/behind (irradiance pi each: a white card facing it = 1),
a white sky (upper half) and a white ground (lower half). One render holds all seven + alpha + depth."""
import bpy, math, os, time, numpy as np
from mathutils import Vector
LG = ['xp', 'xn', 'yp', 'zp', 'zn', 'sky', 'gnd']

def setup(S, res, spp, scale):
    S.render.engine = 'CYCLES'; S.cycles.device = 'CPU'; S.cycles.samples = spp; S.cycles.use_denoising = False; S.cycles.use_adaptive_sampling = False
    S.cycles.max_bounces = 10; S.cycles.diffuse_bounces = 4; S.cycles.transparent_max_bounces = 24; S.cycles.sample_clamp_indirect = 3; S.cycles.sample_clamp_direct = 12
    S.render.film_transparent = True; S.render.use_persistent_data = True; S.cycles_curves.shape = 'RIBBONS'; S.cycles.filter_width = 1.2
    S.render.resolution_x = S.render.resolution_y = res; S.render.threads_mode = 'FIXED'; S.render.threads = int(os.environ.get('THREADS', 4))
    S.render.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(S.render.image_settings, 'media_type') else S.render.image_settings.media_type
    S.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; S.render.image_settings.color_depth = '16'; S.render.image_settings.exr_codec = 'ZIP'
    vl = S.view_layers[0]; vl.use_pass_z = True
    for g in LG: vl.lightgroups.add(name=g)
    piv = bpy.data.objects.new('piv', None); S.collection.objects.link(piv)
    cam = bpy.data.objects.new('bcam', bpy.data.cameras.new('bcam')); cam.data.type = 'ORTHO'; cam.data.ortho_scale = scale; cam.data.clip_end = 1000; S.collection.objects.link(cam); S.camera = cam; cam.parent = piv
    for g, d in dict(xp=(1, 0, 0), xn=(-1, 0, 0), yp=(0, 0, 1), zp=(0, -1, 0), zn=(0, 1, 0)).items():   # pivot frame: camera at -y
        l = bpy.data.lights.new(g, 'SUN'); l.energy = math.pi; l.angle = math.radians(8); o = bpy.data.objects.new(g, l); o.parent = piv; o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler(); o.lightgroup = g; S.collection.objects.link(o)
    w = bpy.data.worlds.new('bw'); S.world = w; w.use_nodes = True; w.lightgroup = 'sky'; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs['Color'].default_value = (1, 1, 1, 1)   # Blender's default is 0.05 grey: a sky 20x too dark
    tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0
    nt.links.new(tc.outputs['Generated'], sp.inputs[0]); nt.links.new(sp.outputs['Z'], gt.inputs[0]); nt.links.new(gt.outputs[0], bg.inputs['Strength'])
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=scale * 60); gs = bpy.context.object; me = gs.data
    import bmesh; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 1e-3], context='VERTS'); bm.to_mesh(me); bm.free()
    m = bpy.data.materials.new('gnd'); m.use_nodes = True; m.node_tree.nodes.clear(); em = m.node_tree.nodes.new('ShaderNodeEmission'); o = m.node_tree.nodes.new('ShaderNodeOutputMaterial'); m.node_tree.links.new(em.outputs[0], o.inputs[0]); me.materials.append(m)
    gs.lightgroup = 'gnd'; gs.visible_camera = False; gs.visible_shadow = False
    return piv, cam

def run(S, out, centre, scale, azs, elev, frames, set_frame, res, spp, budget=430, part=(0, 1)):
    os.makedirs(out, exist_ok=True); piv, cam = setup(S, res, spp, scale); piv.location = centre
    e = math.radians(elev); D = scale * 3; cam.location = (0, -math.cos(e) * D, math.sin(e) * D); cam.rotation_euler = (math.pi / 2 - e, 0, 0)
    t0 = time.time(); jobs = [(f, k) for f in range(len(frames)) for k in range(azs)]; jobs = jobs[part[0]::part[1]]; last = None; n = 0
    for f, k in jobs:
        p = f'{out}/f{f:02d}_a{k:02d}.exr'
        if os.path.exists(p): continue
        if time.time() - t0 > budget: print('BUDGET'); return False
        if last != f and set_frame: set_frame(frames[f]); last = f
        piv.rotation_euler[2] = 2 * math.pi * k / azs          # +k: camera azimuth a -> direction (sin a, -cos a)
        S.render.filepath = p + '.tmp.exr'; t = time.time(); bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.exr', p); n += 1; print(f'{f} {k} {time.time() - t:.1f}s', flush=True)
    print('DONE'); return True
