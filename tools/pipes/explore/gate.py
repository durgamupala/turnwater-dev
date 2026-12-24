"""Faces that lie on each other (they flicker in the game and bake black), and node sums. python gate.py IN.glb"""
import sys, json, bpy
from collections import Counter
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=sys.argv[1]); V = []; F = []; W = []
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or o.name.startswith('col_'): continue
    k = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]
    for p in o.data.polygons: F.append([k + i for i in p.vertices]); W.append((o.name, o.data.materials[p.material_index].name))
T = BVHTree.FromPolygons(V, F); bad = Counter(); at = {}
for i, f in enumerate(F):
    a, b, c = (V[j] for j in f[:3]); n = (b - a).cross(c - a)
    if n.length < 2e-5: continue
    n.normalize()
    for u, v in ((.33, .33), (.6, .2), (.2, .6), (.2, .2)):
        p = a + (b - a) * u + (c - a) * v
        for co, no, j, d in T.find_nearest_range(p, .0008):
            if j == i or set(f) & set(F[j]) == set(f) or abs(no.dot(n)) < .999: continue
            q = [V[t] for t in F[j]]; m = no  # inside the other triangle, not on its rim
            s = [(q[(t + 1) % 3] - q[t]).cross(co - q[t]).dot(m) / max(1e-9, (q[(t + 1) % 3] - q[t]).length) for t in range(3)]
            if min(s) > .004 and i < j: key = tuple(sorted((W[i], W[j]))) + ('same' if no.dot(n) > 0 else 'back to back',); bad[key] += 1; at.setdefault(key, [round(x, 2) for x in p])
for k, n in bad.most_common(40): print(n, k, at[k])
print('COPLANAR', sum(bad.values()), 'same way:', sum(n for k, n in bad.items() if k[2] == 'same'))
