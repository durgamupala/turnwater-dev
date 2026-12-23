"""Photograph a game glb in a fully 3D outdoor scene (no pasted backplate): scanned displaced ground, scanned plants and
stones, a sky photo for light, then a real camera (lens, focus, exposure, film curve, grain, JPEG).

  python photo_scene.py SUBJECT.glb OUT.jpg '{"az":35,"dist":7,"eye":1.6,"lens":35}'

Keys (all optional): hdri, sky_rot, ground, ground_m (tile size), ground_disp (m), az, dist, eye, look [x,y,z] in subject space,
lens, fstop, ev, w, h, spp, threads, seed, sink (m), cover [[asset, plants per m2, scale, 1 for the dry colour], ...], reach (m of 3D ground behind the subject before the sky photo's own land takes over), lush (0 patchy .. .6 full cover), clear (m kept free round
the subject), wear_path (bare strip in front of the subject, m wide), tilt, raw (skip the camera finish), blend (save .blend).

photo_ground (true, or just give "place":"orchard"): the sky photo's own ground is the ground. See photo_ground.py for the
PLACES table and the extra keys (view, shift, company, tracks, dust, natural, ...). `photo_scene.py list` prints the table.
"""
import json, math, os, random, re, sys
import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import polyhaven as ph
from camera_finish import finish

DEF = dict(hdri='dry_orchard_meadow', sky_rot=0, sky_res='8k', ground='forrest_ground_01', ground_m=2.0, ground_disp=.05, az=35,
           dist=None, eye=1.6, look=None, lens=35, fstop=5.6, ev=0, w=1200, h=800, spp=96, threads=2, seed=1, sink=0.,
           cover=[['grass_bermuda_01', 120., 1.3], ['grass_medium_01', 14., .8], ['grass_medium_01', 14., .9, 1], ['grass_medium_02', 6., .8],
                  ['weed_plant_02', 1., 1.], ['dandelion_01', .5, 1.]],
           reach=9.,
           lush=.3, clear=.05, wear_path=0., tilt=0., raw=False, blend=None, photo_ground=False, place=None)


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def drop_lods(objs):
    """Keep LOD0 only: later levels sit on top of it and double every surface."""
    keep = []
    for o in objs:
        n, p = o.name.lower(), o.parent
        while p:
            n += ' ' + p.name.lower()
            p = p.parent
        if any(f'lod{k}' in n for k in range(1, 6)) or re.search(r'_lod(\.\d+)?( |$)', n):
            bpy.data.objects.remove(o)
        else:
            keep.append(o)
    return keep


def leaf_material(asset, objs, dry):
    """Poly Haven's glTF plants ship JPG colour without the cut-out, so blades come in as black slabs: add the separate
    alpha map, and let light through the leaf."""
    a = ph.single(asset, 'Alpha', '1k')
    if not a:
        return
    for m in {sl.material for o in objs for sl in o.material_slots}:
        N, L = m.node_tree.nodes, m.node_tree.links
        b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
        out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
        col = next(n for n in N if n.type == 'TEX_IMAGE' and 'diff' in n.image.name.lower())
        if dry:
            col.image = bpy.data.images.load(ph.single(asset, 'dry_diff', '1k'))
        t = N.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(a)
        t.image.colorspace_settings.name = 'Non-Color'
        if col.inputs[0].links:
            L.new(col.inputs[0].links[0].from_socket, t.inputs[0])
        for k in [k for s in ('Base Color', 'Alpha') for k in b.inputs[s].links]:
            L.remove(k)
        L.new(col.outputs[0], b.inputs['Base Color'])
        tr, mx = N.new('ShaderNodeBsdfTranslucent'), N.new('ShaderNodeMixShader')
        L.new(col.outputs[0], tr.inputs[0])
        mx.inputs[0].default_value = .35
        L.new(b.outputs[0], mx.inputs[1])
        L.new(tr.outputs[0], mx.inputs[2])
        cut, no = N.new('ShaderNodeMixShader'), N.new('ShaderNodeBsdfTransparent')
        L.new(t.outputs[0], cut.inputs[0])
        L.new(no.outputs[0], cut.inputs[1])
        L.new(mx.outputs[0], cut.inputs[2])
        L.new(cut.outputs[0], out.inputs['Surface'])


def world_points(objs):
    pts = []
    for o in objs:
        if o.type == 'MESH' and not o.hide_render:
            v = np.empty(len(o.data.vertices) * 3, 'f')
            o.data.vertices.foreach_get('co', v)
            m = np.array(o.matrix_world)
            pts.append(v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
    return np.concatenate(pts)


def ground(c, cx, cy, half):
    t = ph.texture(c['ground'], '2k')
    near = half
    n = min(700, int(2 * near / .03))
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=n, y_subdivisions=n, size=2 * near, location=(cx, cy, 0))
    g = bpy.context.object
    v = np.empty(len(g.data.vertices) * 3, 'f')
    g.data.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    wx, wy = v[:, 0] + cx, v[:, 1] + cy
    im = bpy.data.images.load(t['disp'])
    W, H = im.size
    px = np.empty(W * H * im.channels, 'f')
    im.pixels.foreach_get(px)
    px = px.reshape(H, W, -1)[..., 0]
    u, w = (wx / c['ground_m']) % 1 * (W - 1), (wy / c['ground_m']) % 1 * (H - 1)
    edge = np.clip((near - np.maximum(abs(v[:, 0]), abs(v[:, 1]))) / 2, 0, 1)
    v[:, 2] = (px[w.astype(int), u.astype(int)] - np.median(px)) * c['ground_disp'] * edge
    v[:, 2] += (.05 * np.sin(wx * .9 + 1) * np.cos(wy * .7) + .02 * np.sin(wx * 2.3) * np.sin(wy * 2.9 + 2)) * edge
    g.data.vertices.foreach_set('co', v.ravel())
    g.data.update()
    g.data.polygons.foreach_set('use_smooth', [True] * len(g.data.polygons))
    m = bpy.data.materials.new('ground')
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N['Principled BSDF']
    co = N.new('ShaderNodeNewGeometry')
    mp = N.new('ShaderNodeVectorMath')
    mp.operation = 'SCALE'
    mp.inputs['Scale'].default_value = 1 / c['ground_m']
    L.new(co.outputs['Position'], mp.inputs[0])

    def tex(k, data):
        x = N.new('ShaderNodeTexImage')
        x.image = bpy.data.images.load(t[k])
        if data:
            x.image.colorspace_settings.name = 'Non-Color'
        L.new(mp.outputs[0], x.inputs[0])
        return x
    # large soft tone drift so the tile never reads as a repeat
    no = N.new('ShaderNodeTexNoise')
    no.inputs['Scale'].default_value = .35
    no.inputs['Detail'].default_value = 5
    L.new(co.outputs['Position'], no.inputs['Vector'])
    ra = N.new('ShaderNodeMapRange')
    ra.inputs['From Min'].default_value, ra.inputs['From Max'].default_value = .3, .7
    ra.inputs['To Min'].default_value, ra.inputs['To Max'].default_value = .62, 1.12
    L.new(no.outputs[0], ra.inputs[0])
    mu = N.new('ShaderNodeVectorMath')
    mu.operation = 'SCALE'
    L.new(tex('diff', False).outputs[0], mu.inputs[0])
    L.new(ra.outputs[0], mu.inputs['Scale'])
    L.new(mu.outputs[0], b.inputs['Base Color'])
    L.new(tex('rough', True).outputs[0], b.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap')
    nm.space = 'WORLD'
    # tangent map on a flat, world-aligned ground: its axes are the world axes
    L.new(tex('nor', True).outputs[0], nm.inputs['Color'])
    nm.inputs['Strength'].default_value = .6
    L.new(nm.outputs[0], b.inputs['Normal'])
    g.data.materials.clear()
    g.data.materials.append(m)
    return g


def scatter(c, g, low, cam, look, half, rng):
    """Plants and stones as linked copies resting on the ground mesh, clumped, clear of the subject's footprint and the lens."""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    from mathutils import noise
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(g, dg)
    kd = KDTree(len(low))
    for i, p in enumerate(low):
        kd.insert((p[0], p[1], 0), i)
    kd.balance()
    ctr = g.location
    aim = math.atan2(look.y - cam.y, look.x - cam.x)
    wedge = math.atan(18 / c['lens']) * 1.2
    far = (look - cam).length + half * 1.35
    area = wedge * far * far
    for asset, per_m2, scale, *dry in c['cover']:
        count = int(per_m2 * area)
        src = [o for o in drop_lods(load(ph.model(asset))) if o.type == 'MESH']
        leaf_material(asset, src, bool(dry and dry[0]))
        for o in src:
            m = o.matrix_world.copy()
            o.parent = None
            o.data.transform(m)
            lo = [min(v.co[k] for v in o.data.vertices) for k in range(3)]
            hi = [max(v.co[k] for v in o.data.vertices) for k in range(3)]
            o.data.transform(Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])))
            o.matrix_world = Matrix()
            o['reach'] = max(hi[0] - lo[0], hi[1] - lo[1]) / 2
        spots = {o.name: [] for o in src}
        placed = tries = 0
        while placed < count and tries < count * 3:
            tries += 1
            r, a = far * math.sqrt(rng.random()), aim + wedge * rng.uniform(-1, 1)
            x, y = cam.x + r * math.cos(a), cam.y + r * math.sin(a)
            if max(abs(x - ctr.x), abs(y - ctr.y)) > half - .1:
                continue
            if noise.noise((x * .45, y * .45, c['seed'])) + .35 * noise.noise((x * 1.7, y * 1.7, 3)) < rng.random() * .5 - c['lush']:
                continue
            o = rng.choice(src)
            s = scale * rng.uniform(.65, 1.25)
            d = kd.find((x, y, 0))[2]
            if d < c['clear'] + (0 if 'grass' in asset else o['reach'] * s):
                continue
            if c['wear_path'] and abs(x - ctr.x) < c['wear_path'] / 2 * (1 + .4 * noise.noise((0, y, 7))) and y < ctr.y and rng.random() < .93:
                continue
            if (Vector((x, y, 0)) - Vector((cam.x, cam.y, 0))).length < 1.1 + o['reach'] * s:
                continue
            hit = tree.ray_cast(Vector((x, y, 3)) - g.location, Vector((0, 0, -1)))
            z = hit[0].z if hit[0] else -.035
            m = (Matrix.Translation((x, y, z - .012)) @ Matrix.Rotation(rng.random() * math.tau, 4, 'Z')
                 @ Matrix.Rotation(rng.gauss(0, .08), 4, 'X') @ Matrix.Scale(s, 4))
            spots[o.name].append([m @ Vector(v) for v in ((-.5, -.5, 0), (.5, -.5, 0), (.5, .5, 0), (-.5, .5, 0))])
            placed += 1
        # one face per plant, the plant instanced on it at the face's size: tens of thousands of copies in one object
        for o in src:
            q = spots[o.name]
            me = bpy.data.meshes.new('spots')
            me.from_pydata([v for f in q for v in f], [], [range(4 * k, 4 * k + 4) for k in range(len(q))])
            h = bpy.data.objects.new('spots_' + o.name, me)
            bpy.context.collection.objects.link(h)
            h.instance_type = 'FACES'
            h.use_instance_faces_scale = True
            h.show_instancer_for_render = False
            o.parent = h


def main(glb, out, over):
    c = {**DEF, **over}
    if c['photo_ground'] or c['place']:
        import photo_ground
        return photo_ground.shoot(glb, out, over, DEF, load, drop_lods, world_points)
    rng = random.Random(c['seed'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    sub = [o for o in drop_lods(load(glb))]
    root = bpy.data.objects.new('subject', None)
    s.collection.objects.link(root)
    for o in sub:
        if not o.parent:
            o.parent = root
    bpy.context.view_layer.update()
    p = world_points(sub)
    root.location = (0, 0, -p[:, 2].min() - c['sink'])
    bpy.context.view_layer.update()
    p = world_points(sub)
    lo, hi = p.min(0), p.max(0)
    size = float(np.linalg.norm(hi - lo))
    look = Vector(c['look'] or ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2] + (hi[2] - lo[2]) * .45))
    dist = c['dist'] or size * 1.35 * c['lens'] / 35
    a = math.radians(c['az'])
    cam = Vector((look.x + dist * math.sin(a), look.y - dist * math.cos(a), c['eye']))
    half = float(max(np.abs(p[:, :2] - np.array(look)[:2]).max() + c['reach'], dist + 1))
    g = ground(c, look.x, look.y, half)
    low = p[p[:, 2] < .25]
    scatter(c, g, low[::max(1, len(low) // 20000)], cam, look, half, rng)

    w = s.world = bpy.data.worlds.new('sky')
    w.use_nodes = True
    N, L = w.node_tree.nodes, w.node_tree.links
    e = N.new('ShaderNodeTexEnvironment')
    e.image = bpy.data.images.load(ph.hdri(c['hdri'], c['sky_res']))
    mp, tc = N.new('ShaderNodeMapping'), N.new('ShaderNodeTexCoord')
    mp.inputs['Rotation'].default_value[2] = math.radians(c['sky_rot'])
    L.new(tc.outputs['Generated'], mp.inputs[0])
    L.new(mp.outputs[0], e.inputs[0])
    L.new(e.outputs[0], N['Background'].inputs[0])

    cd = bpy.data.cameras.new('cam')
    co = bpy.data.objects.new('cam', cd)
    s.collection.objects.link(co)
    co.location = cam
    co.rotation_euler = ((look - cam).to_track_quat('-Z', 'Y').to_matrix() @ Matrix.Rotation(math.radians(c['tilt']), 3, 'Z')).to_euler()
    cd.lens = c['lens']
    cd.dof.use_dof = True
    cd.dof.focus_distance = float(np.partition(np.linalg.norm(p - np.array(cam), axis=1), len(p) // 5)[len(p) // 5])
    cd.dof.aperture_fstop = c['fstop']
    s.camera = co

    s.render.engine = 'CYCLES'
    s.cycles.samples = c['spp']
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 8
    s.cycles.transparent_max_bounces = 24
    s.render.threads_mode, s.render.threads = 'FIXED', c['threads']
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = c['w'], c['h'], 100
    s.render.film_transparent = False
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_depth = '16'
    exr = os.path.splitext(out)[0] + '.exr'
    s.render.filepath = exr
    if c['blend']:
        bpy.ops.wm.save_as_mainfile(filepath=c['blend'])
    bpy.ops.render.render(write_still=True)
    if not c['raw']:
        im = bpy.data.images.load(exr)
        px = np.empty(c['w'] * c['h'] * im.channels, 'f')
        im.pixels.foreach_get(px)
        finish(px.reshape(c['h'], c['w'], -1)[::-1, :, :3], out, ev=c['ev'], seed=c['seed'])
    print('SHOT', out)


if __name__ == '__main__':
    if 'list' in sys.argv[1:2]:
        import photo_ground
        sys.exit(photo_ground.show_places())
    main(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
