"""The way up the clock tower at night. Two scenes, painted by shoot.py like every other place:
   python tower_way.py top   -> r/climb.blend: the valley, the tower's door open, and what stands behind the rail at the top (a roof gun, a lamp, sandbags)
   python tower_way.py stair -> r/stair.blend: inside: one long wooden stair up to the back of the great clock face. y goes north, metres from the door."""
import sys; sys.path.insert(0, '/tmp/lab/out/c_models')
from L import *
import math, random
R = random.Random(5); X, Y, Z = -144.164, 439.829, 10.72; FLOOR = 34.59
def P(rgb, rough, metal, name): m = N(name); w = m.coord(1); n = m.noise(w, 9, 6); m.set(Base_Color=m.mix(n, rgb, tuple(c * .45 for c in rgb)), Metallic=metal, Roughness=m.ramp(n, .3, .7, rough - .1, rough + .15), Normal=m.bump(m.noise(w, 40, 4), .003, .5)); return m.m
def spot(name, at, e, col, size=.12): l = D.lights.new(name, 'POINT'); l.energy = e; l.color = col; l.shadow_soft_size = size; o = D.objects.new(name, l); o.location = at; bpy.context.scene.collection.objects.link(o); return o
if sys.argv[1] == 'top':
    bpy.ops.wm.open_mainfile(filepath=B + 'r/valley.blend'); D = bpy.data; W = coll('CLIMB'); gm, br, wd = P((.10, .11, .12), .42, .9, 'gunmetal'), P((.55, .36, .12), .3, 1, 'brass'), ph('rwood', 'brown_planks_09', 1.2, (.55, .42, .32)); bag = D.materials['bag']; iron = D.materials['iron']
    # the door stands open: a dark way in with a lamp behind it
    dk = N('doorway'); dk.set(Base_Color=(.006, .005, .004), Roughness=1); warm = emit('inlamp', (1, .40, .10), .035); q = MB(); y0 = Y - 3.26
    ok, p, *_ = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (X, Y - 8, Z + 1), (0, 1, 0)); y0 = p[1]; print('door at', y0)
    q.box((X, y0 - .012, Z + 1.13), (1.12, .02, 2.26), 0); q.box((X, y0 - .024, Z + .95), (1.0, .004, 1.9), 1); q.mesh('way in', [dk.m, warm], W); leaf = MB()
    for i in range(6): leaf.box((X - .60 - .03, y0 - .1 - i * .18, Z + 1.13), (.06, .172, 2.2), 0)
    leaf.box((X - .67, y0 - .55, Z + .5), (.02, 1.0, .09), 1); leaf.box((X - .67, y0 - .55, Z + 1.8), (.02, 1.0, .09), 1); leaf.mesh('door leaf', [wd, gm], W, .006); spot('door light', (X, y0 - .45, Z + 1.7), 60, (1, .55, .22))
    # the top. a = metres ahead of the eye, r = to the right, both along the look (yaw 165)
    yaw = math.radians(165); F = Vector((-math.sin(yaw), math.cos(yaw), 0)); S = Vector((F.y, -F.x, 0)); E = Vector((X - .15, Y - 2.15, 0)); at = lambda a, r, z: E + F * a + S * r + Vector((0, 0, FLOOR + z))
    g = MB(); a0, a1 = at(1.05, -.34, .86), at(2.75, -.13, 1.27); d = (a1 - a0).normalized(); g.cyl(a0, a0 + d * .8, .092, .092, 24, 0); g.cyl(a0 + d * .8, a1, .042, .036, 20, 0); g.cyl(a1 - d * .13, a1, .058, .058, 20, 0); g.cyl(a0 - d * .02, a0 + d * .06, .102, .102, 24, 1); g.cyl(a0 + d * .74, a0 + d * .81, .104, .104, 24, 1); g.box(a0 - d * .16, (.17, .3, .19), 0, d.to_track_quat('Y', 'Z').to_matrix()); g.cyl(a0 + d * .42, a0 + d * .42 - Vector((0, 0, .9)), .055, .075, 16, 0)
    for k in range(5): g.cyl(a0 + d * (.14 + k * .13), a0 + d * (.155 + k * .13), .097, .097, 24, 0)
    g.mesh('roof gun', [gm, br], W, .004)
    b = MB()
    for row in range(3):
        for i in range(9): c = at(1.32 + R.uniform(-.03, .03), -1.6 + (i + .5 * (row % 2)) * .42, .12 + row * .2); b.lathe([(.01, -.25), (.10, -.22), (.14, -.12), (.15, 0), (.14, .12), (.10, .22), (.01, .25)], Matrix.Translation(c) @ Matrix.Rotation(math.radians(165 - 180) + R.uniform(-.15, .15), 4, 'Z') @ Matrix.Rotation(math.pi / 2, 4, 'Y') @ Matrix.Diagonal((.72, 1.1, 1, 1)), 14)
    bo = b.mesh('roof bags', [bag], W); sm = bo.modifiers.new('s', 'SUBSURF'); sm.levels = sm.render_levels = 1
    # the lamp at the right
    l = MB(); c = at(1.75, .40, .62); l.cyl(c - F * .14, c + F * .14, .15, .17, 28, 1); l.cyl(c + F * .14, c + F * .165, .182, .182, 28, 0); l.cyl(c - Vector((0, 0, .16)), c - Vector((0, 0, .7)), .03, .05, 12, 0); l.cyl(c - F * .16, c - F * .14, .11, .15, 24, 0); l.mesh('roof lamp', [gm, br], W, .003); spot('lamp glow', tuple(at(.75, .1, 1.25)), 5, (1, .62, .32), .2)
    # people are at home: windows of the near houses are lit by what falls on their walls
    for x, y in ((-150, 398), (-128, 392), (-168, 396), (-158, 372), (-184, 380), (-140, 366), (-122, 372), (-200, 402)): z = 14.5; spot('home', (x, y, z), 260, (1, .56, .22), .3)
    bpy.ops.wm.save_as_mainfile(filepath=B + 'r/climb.blend', compress=False); print('SAVED')
else:
    reset(); D = bpy.data; W = coll('STAIR'); stone, wd, fl = ph('wall', 'rock_face_03', 3.2, (.62, .56, .48), .7, 1, .6), ph('step', 'brown_planks_09', 1.5, (.62, .46, .33), 1, .9, .5), ph('floor', 'cobblestone_floor_04', 2.5, (.6, .55, .5)); gm, br = P((.09, .095, .10), .45, .85, 'iron2'), P((.60, .38, .12), .28, 1, 'brass2')
    HW, L, HI = 2.3, 8.6, 13.; UP = lambda y: max(0, min(1, (y - 1.4) / 5.4)) * 6.0
    # walls laid course by course, so the lamp light catches the edges of the stones
    w = MB()
    def wall(o, u, wide, n):
        z = 0
        while z < HI:
            h = R.uniform(.24, .4); t = -R.uniform(0, .4)
            while t < wide:
                s = R.uniform(.35, .85); c = Vector(o) + Vector(u) * (t + s / 2) + Vector((0, 0, z + h / 2)); k = R.uniform(-.035, .03); c += Vector(n) * (k - .15); a, b_ = min(s, 2) - .025, h - .025; sz = (a, .3, b_) if abs(u[0]) else (.3, a, b_)
                if not (n[1] < 0 and math.hypot(c.x, c.z - 8.6) < 1.82) and not (n[1] > 0 and abs(c.x) < .7 and c.z < 2.3): w.box(c, sz, 0)
                t += s
            z += h
    wall((-HW, -.3, 0), (0, 1, 0), L + .6, (1, 0, 0)); wall((HW, -.3, 0), (0, 1, 0), L + .6, (-1, 0, 0)); wall((-HW, L, 0), (1, 0, 0), 2 * HW, (0, -1, 0))
    w.box((0, L + .1, 6.5), (2 * HW, .34, .86), 0)
    for x in (-HW - .28, HW + .28): w.box((x, L / 2, HI / 2), (.2, L + 1, HI), 1)
    for a, b_ in (((0, L + .3, 3.35), (2 * HW, .2, 6.7)), ((0, L + .3, 11.9), (2 * HW, .2, 2.9)), ((-2.1, L + .3, 8.6), (.62, .2, 4)), ((2.1, L + .3, 8.6), (.62, .2, 4))): w.box(a, b_, 1)
    mo = N('mortar'); mo.set(Base_Color=(.10, .085, .07), Roughness=1); w.mesh('walls', [stone, mo.m], W, .018); f = MB(); f.box((0, L / 2, -.1), (2 * HW, L + 1, .2), 0); f.mesh('ground', [fl], W)
    # the stair: treads, strings, rails; the landing before the clock
    s = MB(); n = 26
    for i in range(n): y = 1.4 + 5.4 * i / n; z = 6.0 * (i + 1) / n; s.box((R.uniform(-.01, .01), y + .15, z - .03), (1.7, .31, .055), 0); s.box((0, y + .012, z - .15), (1.62, .022, .19), 0)
    for x in (-.9, .9):
        s.beam((x, 1.15, -.1), (x, 6.9, 6.05), .08, 0, .34)
        for i in range(0, n + 1, 4): y = 1.4 + 5.4 * i / n; s.box((x, y + .1, UP(y) + .55), (.07, .07, 1.05), 0)
        s.beam((x, 1.4, 1.1), (x, 6.9, 7.12), .075, 0, .06)
    s.box((0, 7.7, 5.94), (2 * HW, 1.8, .12), 0); [s.box((x, 7.7, 5.75), (.16, 1.8, .26), 0) for x in (-2, -.95, .95, 2)]
    for x0, x1 in ((-2.25, -.9), (.9, 2.25)): [s.box((x, 6.85, 6.5), (.06, .06, 1), 0) for x in (x0 + .1, (x0 + x1) / 2, x1)]; s.beam((x0, 6.85, 7.05), (x1, 6.85, 7.05), .07, 0)
    for z in (9.9, 12.4): [s.beam((-2.3, y, z), (2.3, y, z), .24, 0, .28) for y in (1.6, 4.4, 6.6)]
    s.mesh('stair', [wd], W, .006)
    # the back of the clock: moon through milk glass, bars, the hands outside as shadows
    CZ = 8.6; gl = N('milk glass'); co = gl.coord(1); gl.set(Base_Color=(.1, .1, .1), Emission_Color=gl.mix(gl.ramp(gl.noise(co, 1.1, 5), .3, .75), (.16, .34, .80), (.42, .64, 1.0)), Emission_Strength=1.25); c = MB(); ring = lambda r0, r1, y, m, n=72: [c.add([(r0 * math.cos(a), y, CZ + r0 * math.sin(a)), (r1 * math.cos(a), y, CZ + r1 * math.sin(a)), (r1 * math.cos(b_), y, CZ + r1 * math.sin(b_)), (r0 * math.cos(b_), y, CZ + r0 * math.sin(b_))], [(0, 1, 2, 3)], m) for a, b_ in ((i / n * math.tau, (i + 1) / n * math.tau) for i in range(n))]
    ring(0, 1.66, L + .12, 0)
    for r0, y in ((1.68, L - .02), (1.16, L + .05), (.42, L + .04)): c.tube([(r0 * math.cos(i / 48 * math.tau), y, CZ + r0 * math.sin(i / 48 * math.tau)) for i in range(49)], .05 if r0 > 1.5 else .022, 1, 8)
    for i in range(12): a = i / 12 * math.tau; v = lambda r: (r * math.cos(a), L + .05, CZ + r * math.sin(a)); c.beam(v(.42), v(1.66), .03, 1); a += .0; c.beam((1.24 * math.cos(a) , L + .085, CZ + 1.24 * math.sin(a)), (1.52 * math.cos(a), L + .085, CZ + 1.52 * math.sin(a)), .11 if i % 3 == 0 else .07, 1, .01)
    for ang, r1, wd_ in ((math.radians(142), .92, .11), (math.radians(38), 1.42, .07)): c.beam((-.2 * math.cos(ang), L + .09, CZ - .2 * math.sin(ang)), (r1 * math.cos(ang), L + .09, CZ + r1 * math.sin(ang)), wd_, 1, .01)
    c.cyl((0, L - .5, CZ), (0, L + .1, CZ), .05, .05, 16, 2)
    def gear(cx, y, cz, r, teeth, m, th=.07):
        c.cyl((cx, y - th / 2, cz), (cx, y + th / 2, cz), r * .16, None, 20, m)
        for i in range(teeth): a = i / teeth * math.tau; c.box((cx + r * math.cos(a), y, cz + r * math.sin(a)), (.07, th, math.tau * r / teeth * .5), m, (0, -a, 0))
        pts = [(cx + r * .9 * math.cos(i / 40 * math.tau), y, cz + r * .9 * math.sin(i / 40 * math.tau)) for i in range(41)]; [c.beam(a, b_, th, m, r * .14) for a, b_ in zip(pts[:-1], pts[1:])]
        for i in range(5): a = i / 5 * math.tau + .3; c.beam((cx, y, cz), (cx + r * .86 * math.cos(a), y, cz + r * .86 * math.sin(a)), th * .8, m, r * .1)
    gear(0, L - .5, CZ, .34, 24, 2); gear(-.66, L - .5, CZ - .52, .52, 36, 2); gear(-1.36, L - .56, CZ - 1.05, .42, 28, 1); gear(.72, L - .56, CZ - .9, .3, 20, 2); [c.beam((x, L - .72, 6), (x, L - .72, 8.4), .07, 1) for x in (-1.75, 1.2)]; c.beam((-1.75, L - .72, 8.0), (1.2, L - .72, 8.0), .06, 1)
    # ropes and the two weights that drive it
    for x, y, z in ((-1.55, 3.3, 3.4), (1.6, 4.6, 5.2)): c.cyl((x, y, z), (x, y, HI), .018, None, 6, 1); c.cyl((x, y, z - .95), (x, y, z), .15, None, 20, 1); c.cyl((x, y, z), (x, y, z + .12), .06, .03, 12, 2)
    c.mesh('clock', [gl.m, gm, br], W, .004)
    # oil lamps on the walls
    lg = MB(); fire = emit('flame', (1, .52, .17), 26)
    for x, y, z, e in ((-2.02, 1.2, 2.3, 120), (2.02, 3.5, 4.7, 110), (-2.02, 5.7, 7.7, 70)): lg.ico((x, y, z), .055, 0, 10, 8, 1.6); lg.cyl((x, y, z - .2), (x, y, z - .08), .07, .05, 14, 2); lg.cyl((x, y, z + .13), (x, y, z + .2), .08, .03, 14, 1); lg.beam((x, y, z - .16), (x * 1.14, y, z - .16), .03, 1); [lg.cyl((x + .065 * math.cos(a), y + .065 * math.sin(a), z - .1), (x + .065 * math.cos(a), y + .065 * math.sin(a), z + .15), .005, None, 5, 1) for a in (0, 1.57, 3.14, 4.71)]; spot('oil', (x * .86, y, z + .1), e, (1, .53, .20), .42)
    lg.mesh('lamps', [fire, gm, br], W); a = D.lights.new('moon', 'AREA'); a.energy = 95; a.color = (.45, .66, 1); a.shape = 'DISK'; a.size = 3.1; o = D.objects.new('moon', a); o.location = (0, L - .02 + .1, CZ); o.rotation_euler = (math.radians(-90), 0, 0); W.objects.link(o)
    bpy.context.scene.view_settings.view_transform = 'AgX'; bpy.ops.wm.save_as_mainfile(filepath=B + 'r/stair.blend', compress=False); print('SAVED')
