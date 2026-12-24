"""The way along the gorge (day 2, the train): the same scene as the bridge picture, with a second gun beside the bridge and what a war leaves on a path. shoot.py paints it from any eye.
   python gorge_way.py -> r/way.blend (from r/valley.blend); then shoot.py blend=way eye=.. agl=2.6"""
import sys; sys.path.insert(0, '/tmp/lab/out/c_models')
from L import *
import numpy as np, random, math
A = dict(x.split('=') for x in sys.argv[1:]); bpy.ops.wm.open_mainfile(filepath=B + 'r/valley.blend'); sc = bpy.context.scene; D = bpy.data; WAR = D.collections['WAR']; R = random.Random(3)
from mathutils import Matrix
g_ = D.objects['ground']; dg = bpy.context.evaluated_depsgraph_get(); G = g_.evaluated_get(dg)
def H(x, y): ok, p, *_ = G.ray_cast(Vector((x, y, 400)), Vector((0, 0, -1))); return p[2] if ok else 0
# the first post: everything of it within some metres is taken as one thing and set down again beside the bridge
E0, Y0 = (80, 678.6), -23.; E1, Y1 = tuple(float(v) for v in A.get('eye', '91,751').split(',')), float(A.get('yaw', -50))
near = lambda x, y: 75 < x < 91 and 678 < y < 692
import bmesh
def part(o, ok):   # the pieces of a joined mesh whose corners lie inside
    me = o.data; b = bmesh.new(); b.from_mesh(me); bmesh.ops.delete(b, geom=[v for v in b.verts if not ok(v.co)], context='VERTS'); m = me.copy(); b.to_mesh(m); b.free(); return m
def islands(m):   # which loose piece each corner belongs to
    p = list(range(len(m.vertices)))
    def f(i):
        while p[i] != i: p[i] = p[p[i]]; i = p[i]
        return i
    for e in m.edges: a, b = f(e.vertices[0]), f(e.vertices[1]); p[a] = b
    return [f(i) for i in range(len(p))]
SRC = [(o, part(o, lambda c: near(c.x, c.y))) for o in WAR.objects if o.type == 'MESH' and o.name.split('.')[0] in ('sandbags', 'crates')]; ONE = [o for o in WAR.objects if o.type == 'MESH' and o.name.split('.')[0] not in ('sandbags', 'crates') and near(*o.matrix_world.translation[:2])]
def post(eye, yaw, all_):
    rot = Matrix.Rotation(math.radians(yaw - Y0), 4, 'Z')
    def there(x, y): q = rot @ Vector((x - E0[0], y - E0[1], 0)); x, y = eye[0] + q.x, eye[1] + q.y; return x, y, H(x, y)
    base = there(82, 686)[2]
    for o, src in SRC:
        m = src.copy(); isl = islands(m); mid = {}
        for i, k in enumerate(isl): mid.setdefault(k, []).append(m.vertices[i].co.copy())
        at = {k: sum(v, Vector()) / len(v) for k, v in mid.items()}; to = {k: there(c.x, c.y) for k, c in at.items()}; bad = set()
        for i, k in enumerate(isl):
            v = m.vertices[i]; d = rot @ (v.co - at[k]); x, y, z = to[k]
            if z < base - 1.4: bad.add(i)
            v.co = Vector((x + d.x, y + d.y, z + v.co.z - 62.))
        if bad:
            b = bmesh.new(); b.from_mesh(m); b.verts.ensure_lookup_table(); bmesh.ops.delete(b, geom=[b.verts[i] for i in bad], context='VERTS'); b.to_mesh(m); b.free()
        c = o.copy(); c.data = m; WAR.objects.link(c); print(o.name, len(m.vertices))
    for o in ONE:
        if not all_ and not o.name.startswith('crate'): continue
        x, y, z = o.matrix_world.translation; x1, y1, z1 = there(x, y)
        if z1 > base - 1.4: c = o.copy(); c.matrix_world = Matrix.Translation((x1, y1, z1 + z - 62.)) @ rot @ Matrix.Translation((-x, -y, -z)) @ o.matrix_world; WAR.objects.link(c); print('moved', o.name)
print([o.name for o in ONE]); post(E1, Y1, True); post((66, 722), 5, False); post((80, 736), -80, False)
# the ground beside the way, for whoever runs on it: heights every 3 metres
import json; xs, ys = range(48, 112, 3), range(700, 775, 3); json.dump(dict(x0=48, y0=700, d=3, nx=len(xs), z=[round(H(x, y), 2) for y in ys for x in xs]), open(B + 'r/way_ground.json', 'w'))
bpy.ops.wm.save_as_mainfile(filepath=B + 'r/way.blend', compress=False); print('SAVED')
