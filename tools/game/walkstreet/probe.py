"""Sun and shade for whoever walks: python3 probe.py <out folder> -> sun.png, sun_gone.png: one dot is 0.25 m; r g b = does the sun reach 0.3, 1.1 and 1.9 m above the ground here, a = 128 + 127 * how open the sky is. sun.json says where the picture lies."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); OUT = sys.argv[-1]
import bpy, json, math, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image
WORK = os.environ.get('WORK', '/home/user/walk/'); bpy.ops.wm.open_mainfile(filepath=WORK + 'town.blend'); O = bpy.data.objects; to = Vector(O['sun']['to']); X0, X1, Z0, Z1, D = -30., 36., -10., 80., .25; nx, nz = int((X1 - X0) / D), int((Z1 - Z0) / D)
side = to.cross(Vector((0, 0, 1))).normalized(); up = side.cross(to); rays = [(to + side * a + up * b).normalized() for a, b in ((0, 0), (.02, .01), (-.02, .01), (.01, -.02), (-.01, -.02))]; dome = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e in (.25, .75, 1.25) for a in np.arange(0, 6.28, 6.29 / 6)]
for name, gone in (('sun', False), ('sun_gone', True)):
    v, f = [], []
    for o in O:
        if o.type != 'MESH' or o.name == 'beyond' or (gone and o.name in ('bakery', 'shut')): continue
        b = len(v); v += [o.matrix_world @ q.co for q in o.data.vertices]; f += [tuple(b + i for i in p.vertices) for p in o.data.polygons]
    t = BVHTree.FromPolygons(v, f); A = np.zeros((nx, nz, 4), 'f4')
    for i in range(nx):
        x = X0 + (i + .5) * D
        for j in range(nz):
            z = Z0 + (j + .5) * D
            for k, y in enumerate((.3, 1.1, 1.9)): p = Vector((x, -z, y)); c = t.ray_cast(p, rays[0])[0] is None; A[i, j, k] = sum(t.ray_cast(p, r)[0] is None for r in rays) / 5 if k == 1 else c
            if i % 4 == 0 and j % 4 == 0: A[i:i + 4, j:j + 4, 3] = sum(t.ray_cast(Vector((x, -z, 1.1)), r)[0] is None for r in dome) / len(dome)
    A[..., 3] = (128 + 127 * A[..., 3]) / 255; Image.fromarray((A * 255 + .5).astype('u1'), 'RGBA').save(f'{OUT}/{name}.png'); print(name, A.shape, A[..., 1].mean())
json.dump(dict(note='row i: w = w0 + (i + .5) * step; column j: s = s0 + (j + .5) * step', w0=X0, s0=Z0, step=D, rows=nx, columns=nz), open(OUT + '/sun.json', 'w'))
