"""python3 yard.py: the brothers' yard (An Inch, S3), low morning sun over the workshop roof. x 55 to 65, z -31 to -17; Mr Brandt's cucumbers behind"""
from parts import *
g = Part(); o = Part(); r = random.Random(6); I = Matrix()
def put(x, z, a, d, L, h, m, holes=(), rf=None, depth=5, rise=2.2, dorm=0, pipes=(), cop=0, gable=None, **k):
    g.X = local(x, z, a, d); wall(g, L, h, m, holes, gable=gable, **k); top(g, L, h, depth, rise, rf, dorm) if rf else None; [pipe(g, u, h - .2) for u in pipes]; coping(g, L, h, cop) if cop else None; g.X = I
# the workshop, its wooden shed, the walls
put(55, -25, (0, 1), (1, 0), 8, 5.2, 'wall4', [('way', 4., 0, 1., 2.05), ('see', 1.7, .95, 1.6, 1.3), ('win', 6.4, 1.1, .9, 1.2), ('win', 1.7, 3.4, .95, 1.2), ('shut', 4., 3.3, 1., 1.3, 'gate0'), ('win', 6.4, 3.4, .95, 1.2)], 'roof0', 5, 2.2, pipes=(7.8,))
g.X = local(55.045, -21.55, (0, 1), (1, 0)); hung(g, .55, .02, 1.1, 2.08, 'gate0', -1); g.X = I
put(55, -31, (0, 1), (1, 0), 6, 3, 'wall5', [('big', 3.6, 0, 2., 2.3, 'gate1'), ('shut', 1.2, 1.3, .6, .7, 'gate1')], 'roof0', 5, 1.5)
put(55, -31, (1, 0), (0, 1), 10, 2.3, 'wall5', cop=.3); put(65, -31, (0, 1), (-1, 0), 14, 2.6, 'wall3', cop=.25); put(55, -17, (1, 0), (0, -1), 5.4, 2.8, 'wall5', cop=.25); put(64.4, -17, (1, 0), (0, -1), .6, 2.8, 'wall5', cop=.25)
# the end walls of the houses: without them you looked through under the roofs
put(50, -25.02, (1, 0), (0, -1), 5, 5.2, 'wall4', base=False); put(66.6, -27.02, (1, 0), (0, 1), 8, 6.2, 'wall0', base=False); put(66.6, -35.98, (1, 0), (0, -1), 8, 6.2, 'wall0', base=False); put(66.2, -26.38, (1, 0), (0, -1), 8, 5.4, 'wall2', base=False)
put(64.98, -43, (0, -1), (1, 0), 7, 6, 'wall1', base=False); put(55.02, -43, (0, -1), (-1, 0), 7, 6, 'wall1', base=False)
# the same two walls from the way to the street, and their ends in the gateway
put(60.4, -16.75, (-1, 0), (0, 1), .5, 2.8, 'wall5'); put(60.4, -17, (0, 1), (1, 0), .25, 2.8, 'wall5', base=False); put(64.4, -16.75, (0, -1), (-1, 0), .25, 2.8, 'wall5', base=False)
for e, x0 in ((-1, 60.4), (1, 62.4)):  # the gate, two leaves of planks with a slanting brace
    n = 10; [g.b(x0 + .01 + i * .198, x0 + .01 + (i + 1) * .198 - .006, .04, 2.2 - .05 * abs(i - (n - 1 if e < 0 else 0)) * .35, -16.92, -16.888, 'gate1') for i in range(n)]
    for y in (.35, 1.75): g.b(x0 + .02, x0 + 1.98, y, y + .12, -16.94, -16.92, 'wood'); g.b(x0 + .02, x0 + 1.98, y + .03, y + .09, -16.888, -16.876, 'iron')
g.b(62.2, 62.6, 1.02, 1.08, -16.876, -16.864, 'iron')
# the ground: trodden earth, stones along the walls, saw dust where they work
g.flat(54.9, 65.1, -31.1, -16.7, 0, 'dust', 1.25)
for i in range(26):
    e = r.random(); x, z = (r.uniform(55.1, 64.9), r.choice((-30.9, -17.1))) if e < .5 else (64.9, r.uniform(-30.8, -17.2)); s = r.uniform(.04, .08); g.b(x - s, x + s, -.01, s * .5, z - s * .7, z + s * .7, 'stone', r.uniform(0, 3))
# a cart on blocks, a small one, the wheels that wait for them
cart(g, 64.0, -25.4, 1.5, 1.1, 2.6, 'z', True, seed=1); cart(g, 56.0, -29.9, 1.5, 1.0, 1.8, 'x', True, seed=2)
wheel(g, 64.86, .56, -29.0, .56, 'z', .05, 12); wheel(g, 64.86, .52, -27.85, .52, 'z', .05, 12)
boards(g, 64.1, 0, -18.4, 2.2, 1.5, 12, 5, along='z')
# grindstone in its frame, with the crank
gx, gz = 55.7, -24.2; g.rod((gx, .62, gz - .07), (gx, .62, gz + .07), .36, 'step', 24)
for e in (-1, 1):
    g.b(gx - .4, gx + .4, .56, .62, gz + e * .2 - .025, gz + e * .2 + .025, 'wood')
    for f in (-1, 1): g.b(gx + f * .36 - .03, gx + f * .36 + .03, 0, .56, gz + e * .2 - .025, gz + e * .2 + .025, 'wood')
g.rod((gx, .64, gz - .22), (gx, .64, gz + .24), .014, 'iron', 8); g.b(gx - .012, gx + .012, .46, .64, gz + .24, gz + .252, 'iron'); g.rod((gx, .47, gz + .24), (gx, .47, gz + .3), .013, 'wood', 8); g.b(gx - .4, gx + .4, .14, .34, gz - .17, gz + .17, 'wood')
# the bench under the wall, tools on it
x0, x1, z0, z1 = 55.1, 55.7, -19.4, -17.8
[g.b(x0 + .2 * i + .002, x0 + .2 * (i + 1) - .002, .68, .74, z0, z1, 'board') for i in range(3)]; [g.b(x, x + .07, 0, .68, z, z + .07, 'wood') for x in (x0 + .02, x1 - .09) for z in (z0 + .03, z1 - .1)]; g.b(x0 + .03, x1 - .03, .18, .21, z0 + .03, z1 - .03, 'board')
g.rod((55.3, .755, -19.1), (55.42, .755, -18.8), .013, 'wood', 8); g.b(55.38, 55.5, .74, .78, -18.83, -18.77, 'iron'); g.b(55.3, 55.36, .74, .79, -18.55, -18.32, 'wood'); [g.b(55.25 + .06 * i, 55.27 + .06 * i, .74, .755, -18.2, -17.95, 'iron') for i in range(4)]
# the little stove for the soup, its pipe out through the wall
sx, sz = 60.2, -30.4; g.rod((sx, .14, sz), (sx, .66, sz), .24, 'iron', 18); g.rod((sx, .66, sz), (sx, .70, sz), .29, 'iron', 18); [g.rod((sx + a * .16, 0, sz + b * .16), (sx + a * .14, .16, sz + b * .14), .02, 'iron', 6) for a in (-1, 1) for b in (-1, 1)]; g.b(sx - .08, sx + .08, .28, .42, sz + .235, sz + .25, 'rust'); g.rod((sx, .5, sz - .2), (sx, .5, sz - .6), .05, 'iron', 10)
# behind the wall: beds, glass frames, his house; a neighbour's house to the east
g.flat(50, 70, -43.1, -31.2, 0, 'mud', 2.5)
for i in range(3):
    a = 57 + i * 2; g.b(a + .02, a + 1.95, 0, .34, -38, -37.95, 'board'); g.b(a + .02, a + 1.95, 0, .46, -34.05, -34, 'board'); [g.b(q, q + .05, 0, .4, -38, -34, 'board') for q in (a + .02, a + 1.9)]; [g.b(q, q + .04, .42, .47, -37.98, -34.02, 'frame') for q in (a + .3, a + .75, a + 1.2, a + 1.65)]; g.b(a + .05, a + 1.92, .41, .425, -37.95, -34.05, 'glass')
put(55, -43, (1, 0), (0, 1), 10, 6, 'wall1', [('door', 5., .1, 1., 2.1, 'gate2'), ('win', 2., 1.2, .9, 1.2), ('win', 8., 1.2, .9, 1.2), ('win', 2., 3.9, .9, 1.2), ('win', 5., 3.9, .9, 1.2), ('win', 8., 3.9, .9, 1.2)], 'roof0', 7, 2.8, dorm=2)
put(50, -41, (0, 1), (1, 0), 10, 2.3, 'wall5', cop=.3); put(66.6, -36, (0, 1), (-1, 0), 9, 6.2, 'wall0', [('win', 2., 3.8, .9, 1.2), ('win', 4.5, 3.8, .9, 1.2), ('win', 7., 3.8, .9, 1.2)], 'roof1', 8, 2.6); put(66.2, -26.4, (0, 1), (-1, 0), 11, 5.4, 'wall2', [('win', 2.5, 3.4, .9, 1.2), ('blind', 6., 3.4, .9, 1.2), ('win', 9., 3.4, .9, 1.2)], 'roof0', 8, 2.8)
# towards Oven Street: the backs of its houses, the passage between them, the road and the houses across it. Seen over the wall and through the open gate
W_ = lambda n, a, s, y: [('win' if (i + n) % 4 else 'shut', a + i * s, y, .95, 1.3) + (() if (i + n) % 4 else ('gate2',)) for i in range(n)]
put(60.4, -16.6, (-1, 0), (0, -1), 7.4, 7.6, 'wall2', W_(3, 1.4, 2.3, 3.5) + W_(3, 1.4, 2.3, 5.6), 'roof0', 9.6, 3., pipes=(7.2,)); put(53, -16.6, (-1, 0), (0, -1), 9, 6.8, 'wall0', W_(3, 1.7, 2.8, 3.3) + W_(3, 1.7, 2.8, 5.0), 'roof1', 9.6, 3.2)
put(74.4, -16.6, (-1, 0), (0, -1), 10, 7.2, 'wall1', W_(4, 1.5, 2.3, 3.4) + W_(4, 1.5, 2.3, 5.4), 'roof0', 9.6, 3., pipes=(9.8,))
put(60.44, -16.6, (0, 1), (1, 0), 9.7, 7.6, 'wall5', gable=3.); put(64.36, -6.9, (0, -1), (-1, 0), 9.7, 7.2, 'wall3', gable=3., holes=[('win', 3., 3.6, .8, 1.1)])
g.flat(60.4, 64.4, -16.7, -6.9, 0, 'dust', 1.6); g.flat(50, 78, -6.9, 6.9, 0, 'ground', 3.5)
put(62.8, 6.9, (-1, 0), (0, -1), 12, 8.4, 'wall1', [('door', 6., .15, 1., 2.2, 'gate0')] + W_(5, 1.4, 2.3, 4.) + W_(5, 1.4, 2.3, 6.3) + [('win', 2.2, 1., 1.1, 1.5), ('win', 9.6, 1., 1.1, 1.5)], 'roof1', 8, 3.); put(76, 6.9, (-1, 0), (0, -1), 13.2, 7.6, 'wall4', [('door', 9.4, .15, 1., 2.2, 'gate2')] + W_(5, 1.6, 2.4, 3.8) + W_(5, 1.6, 2.4, 5.8) + [('win', 3., 1., 1.1, 1.5), ('win', 12., 1., 1.1, 1.5)], 'roof0', 8, 3.)
# only for the light: the row of Oven Street
o.b(27, 60.2, 0, 7.5, -16.4, -7.1, 'wall1'); o.b(64.6, 80, 0, 7.1, -16.4, -7.1, 'wall1')
finish('inch_yard', [g], ring(56.6, 63.4, -29.2, -18.4, 1.7) + ring(60.9, 63.9, -15, -8, 2.5) + ring(53, 54.6, -22, -20, 1.), lambda c, n: ((1.5 if c.z < 2.6 else .9) if c.y < 31.4 and c.x < 40 else .35) if c.x > 16.65 else .4, 1024, [o], env=1.3)
