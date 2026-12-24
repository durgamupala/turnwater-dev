"""One clock tower everywhere: the church of the square and the first street (project files turnwater/town_square/church.blend) takes the place of the valley's own tower, with a gun post of planks at the bells.
   cp church.blend /tmp/ first (its pictures: /home/user/bk/tx, from gun_fights/street_scene/scene.tar); python church.py -> r/valley.blend again, from r/valley_frozen.blend"""
import sys; sys.path.insert(0, '/tmp/lab/out/c_models')
from L import *
import math, random
bpy.ops.wm.open_mainfile(filepath=B + 'r/valley_frozen.blend'); D = bpy.data; T = D.collections['TOWN']; R = random.Random(8); X, Y, Z = -144.164, 439.829, 10.72
old = max((o for o in T.objects if math.hypot(o.location.x - X, o.location.y - Y) < 3), key=lambda o: o.dimensions.z); print('gone', old.name, old.dimensions[:]); D.objects.remove(old)
with D.libraries.load('/tmp/church.blend') as (a, b): b.objects = ['church']
c = b.objects[0]; T.objects.link(c); c.name = 'church'; ang = math.pi; c.matrix_world = Matrix.Translation((X, Y, Z)) @ Matrix.Rotation(ang, 4, 'Z') @ Matrix.Translation((3.7, 77.6, 0)); bpy.context.view_layer.update()
# the stones round the doors and windows overlap in one plane, which paints black: every second one stands 15 mm proud
import bmesh
bm = bmesh.new(); bm.from_mesh(c.data); seen, k = set(), 0; tr = c.data.materials.find('trim')
for f in bm.faces:
    if f.material_index != tr or f.verts[0] in seen: continue
    part, todo = {f.verts[0]}, [f.verts[0]]
    while todo:
        for e in todo.pop().link_edges:
            for v in e.verts:
                if v not in part: part.add(v); todo.append(v)
    seen |= part; k += 1
    if k % 2 and max(v.co.x for v in part) - min(v.co.x for v in part) < 1.5:
        for v in part: v.co.y += .015
bm.to_mesh(c.data); bm.free(); print('stones', k)
bb = [c.matrix_world @ Vector(v) for v in c.bound_box]; x0, x1, y0, y1 = min(v.x for v in bb), max(v.x for v in bb), min(v.y for v in bb), max(v.y for v in bb); print('church', x0, x1, y0, y1)
for n in ('TOWN', 'TREES'):
    if n not in D.collections: continue
    for o in list(D.collections[n].objects):
        if o is c or o.type != 'MESH': continue
        m = 6.5 if n == 'TOWN' else 3
        if x0 - m < o.location.x < x1 + m and y0 + 2 - (0 if n == 'TOWN' else m) < o.location.y < y1 + m: print('away', o.name, [round(v) for v in o.location]); D.objects.remove(o)
# the clock's hands: ten to two, as over the square
hd = MB(); hy = Y - 2.7 - .24
for deg, r, w in ((-60, .62, .11), (60, .95, .075)): a = math.radians(90 - deg); v = Vector((math.cos(a), 0, math.sin(a))); hc = Vector((X, hy, Z + 15.5)); hd.beam(hc - v * .16, hc + v * r, w, 0, .03)
hm = N('hands'); hm.set(Base_Color=(.012, .012, .014), Roughness=.5); hd.mesh('clock hands', [hm.m], T)
# the gun post at the bells: planks on struts, a rail, sandbags
W = coll('POST'); wd = ph('postwood', 'brown_planks_09', 1.2, (.55, .42, .32)); FL = Z + 18.62; F = Y - 2.7; k = MB()
for i in range(7): k.box((X, F - .12 - i * .25, FL), (3.5, .235, .06), 0)
for x in (-1.6, 0, 1.6): k.beam((X + x, F + .05, FL - .1), (X + x, F - 1.72, FL - .1), .12, 0, .14); k.beam((X + x, F, FL - 1.5), (X + x, F - 1.45, FL - .15), .11, 0)
for x in (-1.68, 1.68): k.box((X + x, F - 1.62, FL + .55), (.09, .09, 1.1), 0); k.beam((X + x, F - .05, FL + 1.02), (X + x, F - 1.62, FL + 1.02), .07, 0)
k.beam((X - 1.7, F - 1.62, FL + .62), (X + 1.7, F - 1.62, FL + .62), .07, 0); k.mesh('gun post', [wd], W, .008); b = MB()
for row in range(3):
    for i in range(8): b.lathe([(.01, -.25), (.10, -.22), (.14, -.12), (.15, 0), (.14, .12), (.10, .22), (.01, .25)], Matrix.Translation((X - 1.45 + (i + .5 * (row % 2)) * .41, F - 1.42 + R.uniform(-.03, .03), FL + .14 + row * .19)) @ Matrix.Rotation(R.uniform(-.15, .15), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((.72, 1.1, 1, 1)), 14)
bo = b.mesh('post bags', [D.materials['bag']], W); s = bo.modifiers.new('s', 'SUBSURF'); s.levels = s.render_levels = 1
bpy.ops.wm.save_as_mainfile(filepath=B + 'r/valley.blend', compress=False); print('SAVED')
