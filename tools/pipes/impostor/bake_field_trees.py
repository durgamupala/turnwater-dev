"""bake_field_trees.py out species variant : 12 views at pitch 14 and 34, 192 px. TREES = folder of the scatter pipeline's tree glbs"""
import sys, os, math, json; sys.path[:0] = [os.environ.get('PYX', ''), os.path.dirname(os.path.abspath(__file__))]
import bpy, tree_dense, bake_views
out, sp, v = sys.argv[1:4]; g = dict(oak=(1.75, 1.5, 1.2), alder=(1.7, 1.5, 1.2), birch=(1.1, .95, .8))[sp]; S, h, r = tree_dense.build(f'{os.environ["TREES"]}/{sp}_tree.glb', f'{sp}_{v}_LOD0', 5, size=.55, spread=.33, green=g)
sc = max(h, 2 * r) * 1.12; cz = h / 2; os.makedirs(out, exist_ok=True); json.dump(dict(scale=sc, cy=cz, h=h), open(f'{out}/{sp}_{v}.json', 'w')); S.cycles.transparent_max_bounces = 32; piv, cam = bake_views.setup(S, 192, 40, sc); S.cycles.transparent_max_bounces = 32; piv.location = (0, 0, cz); D = sc * 3
for e in (14, 34):
    for k in range(12):
        p = f'{out}/{sp}_{v}_e{e}_a{k:02d}.exr'
        if os.path.exists(p): continue
        a = math.radians(e); cam.location = (0, -math.cos(a) * D, math.sin(a) * D); cam.rotation_euler = (math.pi / 2 - a, 0, 0); piv.rotation_euler[2] = 2 * math.pi * k / 12; S.render.filepath = p + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.exr', p)
print('DONE')
