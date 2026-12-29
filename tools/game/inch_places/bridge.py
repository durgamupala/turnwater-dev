"""python3 bridge.py: the bridge gate (An Inch, S7), early mist. The road x -43 to -37 up to the gate at z = 108, the empty bridge behind it. No sun; past twenty-five metres everything is only a shape"""
from parts import *
g = Part(); r = random.Random(12); I = Matrix()
def put(x, z, a, d, L, h, m, holes=(), rf=None, depth=6, rise=2.2, dorm=0, pipes=(), cop=0, **k):
    g.X = local(x, z, a, d); wall(g, L, h, m, holes, **k); top(g, L, h, depth, rise, rf, dorm) if rf else None; [pipe(g, u, h - .2) for u in pipes]; coping(g, L, h, cop) if cop else None; g.X = I
# the toll house on the left, a road house on the right, one more house behind each
put(-43, 100, (0, 1), (1, 0), 7.6, 4.5, 'wall3', [('door', 2., .1, 1., 2.1, 'gate2'), ('win', 4., 1.1, .9, 1.3), ('win', 5.9, 1.1, .9, 1.3), ('win', 2., 2.9, .8, 1.), ('win', 5.2, 2.9, .8, 1.)], 'roof3', 6, 2., pipes=(.2,))
put(-49, 100, (1, 0), (0, -1), 6, 4.5, 'wall3', [('win', 3., 1.1, .9, 1.3)])
put(-37, 98, (0, 1), (-1, 0), 9.6, 5, 'wall5', [('big', 2.4, 0, 2.2, 2.6, 'gate0'), ('win', 5.4, 1.2, .9, 1.2), ('door', 7.6, .1, .95, 2.05, 'gate1'), ('win', 2.4, 3.2, .9, 1.1), ('win', 5.4, 3.2, .9, 1.1), ('win', 7.6, 3.2, .9, 1.1)], 'roof0', 6, 2.2, pipes=(9.4,))
put(-31, 98, (-1, 0), (0, -1), 6, 5, 'wall5', [('blind', 3., 1.2, .9, 1.2)])
put(-43, 84, (0, 1), (1, 0), 12, 6, 'wall1', [('win', 1.6, 1.2, .9, 1.2), ('door', 4., .1, 1., 2.1, 'gate0'), ('win', 6.6, 1.2, .9, 1.2), ('win', 9.6, 1.2, .9, 1.2), *(('win', u, 3.9, .9, 1.2) for u in (1.6, 4., 6.6, 9.6))], 'roof1', 7, 2.5, dorm=2)
put(-49, 96, (1, 0), (0, 1), 6, 6, 'wall1', [('win', 3., 3.9, .9, 1.2)])
put(-37, 84, (0, 1), (-1, 0), 10, 6, 'wall0', [('win', 1.6, 1.2, .9, 1.2), ('door', 4., .1, 1., 2.1, 'gate1'), ('win', 7., 1.2, .9, 1.2), *(('win', u, 3.9, .9, 1.2) for u in (1.6, 4., 7.))], 'roof2', 7, 2.5)
put(-31, 94, (-1, 0), (0, 1), 6, 6, 'wall0', [('win', 3., 3.9, .9, 1.2)])
for x, a in ((-49, (0, 1)), (-31, (0, 1))): put(x, 94 if x > -40 else 96, a, (1, 0) if x < -40 else (-1, 0), 4, 2.6, 'wall5', cop=.3)  # yards between them
put(-43, 84, (-1, 0), (0, -1), 6, 6, 'wall1'); put(-37, 84, (1, 0), (0, -1), 6, 6, 'wall0')
put(-43, 78, (0, 1), (1, 0), 6, 3., 'wall5', cop=.3); put(-37, 78, (0, 1), (-1, 0), 6, 3., 'wall5', cop=.3)
# where the road comes from: a gatehouse across it, its two doors shut behind you
put(-43, 78, (1, 0), (0, 1), 6, 6.4, 'wall3', [('big', 3., 0, 2.7, 2.9, 'gate2'), ('win', 1.2, 4.1, .9, 1.2), ('win', 3., 4.1, .9, 1.2), ('win', 4.8, 4.1, .9, 1.2)], 'roof2', 6, 2.3)
# the wall over the gorge, posts of cut stone, the gate of iron bars: twelve centimetres between them, a hand goes through, nobody else
put(-43, 107.6, (-1, 0), (0, -1), 20, 5, 'stone'); put(-37, 107.6, (1, 0), (0, -1), 20, 5, 'stone')
put(-43, 108.4, (-1, 0), (0, 1), 20, 5, 'stone', base=False); put(-37, 108.4, (1, 0), (0, 1), 20, 5, 'stone', base=False)
for x0, x1 in ((-43, -42), (-38, -37)):
    y = 0
    while y < 3.3: h = min(r.uniform(.38, .5), 3.3 - y); h = 3.3 - y if 3.3 - y - h < .2 else h; g.b(x0 + r.uniform(0, .012), x1 - r.uniform(0, .012), y, y + h - .008, 107.5 + r.uniform(0, .012), 108.5 - r.uniform(0, .012), 'stone'); y += h
    g.b(x0 - .04, x1 + .04, 3.3, 3.42, 107.46, 108.54, 'trim'); g.b(x0 + .12, x1 - .12, 3.42, 3.6, 107.62, 108.38, 'trim')
for x0 in (-42, -40):
    for y in (.12, 1.05, 2.62): g.b(x0 + .012, x0 + 1.988, y, y + .05, 107.985, 108.015, 'iron')
    for x in (x0 + .012, x0 + 1.95): g.b(x, x + .038, .06, 2.8, 107.98, 108.02, 'iron')
    for i in range(1, 16): x = x0 + .03 + i * 1.94 / 16; g.rod((x, .12, 108), (x, 2.8, 108), .009, 'iron', 8); g.rod((x, 2.8, 108), (x, 2.9, 108), .016, 'iron', 6, .002)
g.b(-40.1, -39.9, 1.08, 1.3, 107.965, 108.035, 'rust')
# bridge: flat stones between two walls as high as a hip, fading away
for i in range(28):
    n = 6
    for j in range(n): g.b(-42.6 + j * 5.2 / n + .006, -42.6 + (j + 1) * 5.2 / n - .006, -.1, r.uniform(-.006, 0), 108.5 + i * 1.5 + .006, 108.5 + (i + 1) * 1.5 - .006, 'slab1')
g.b(-42, -38, -.1, -.002, 107.4, 108.5, 'slab1')
for x0 in (-43, -37.4):
    for i in range(28): g.b(x0 + .03, x0 + .37, 0, 1., 108.5 + i * 1.5 + .004, 108.5 + (i + 1) * 1.5 - .004, 'stone'); g.b(x0, x0 + .4, 1., 1.1, 108.5 + i * 1.5 + .004, 108.5 + (i + 1) * 1.5 - .004, 'trim')
# road
g.flat(-43.1, -36.9, 77.9, 107.5, 0, 'ground', 1.5); g.flat(-49, -43.1, 96, 100, 0, 'ground', 1.5); g.flat(-36.9, -31, 94, 98, 0, 'ground', 1.5)
for e in (-1, 1):
    z = 78
    while z < 107.4: w = r.uniform(.6, 1.); x = -40 + e * 1.9; g.b(x - .16, x + .16, -.05, .006 + r.uniform(0, .004), z, min(107.45, z + w - .012), 'kerb'); z += w
# a stool and a fire basket for the two on guard; wood beside it; the bar that used to close the road
bx, bz = -38.6, 106.2
for y, R_ in ((.42, .22), (.62, .25), (.83, .272)):
    for i in range(16): a, b = 2 * PI * i / 16, 2 * PI * (i + 1) / 16; g.rod((bx + R_ * math.cos(a), y, bz + R_ * math.sin(a)), (bx + R_ * math.cos(b), y, bz + R_ * math.sin(b)), .009, 'rust', 6)
for i in range(16): a = 2 * PI * i / 16; g.rod((bx + .21 * math.cos(a), .4, bz + .21 * math.sin(a)), (bx + .272 * math.cos(a), .85, bz + .272 * math.sin(a)), .008, 'rust', 6)
g.rod((bx, .40, bz), (bx, .42, bz), .215, 'rust', 16)
for i in range(3): a = 2 * PI * i / 3 + .4; g.rod((bx + .24 * math.cos(a), 0, bz + .24 * math.sin(a)), (bx + .2 * math.cos(a), .42, bz + .2 * math.sin(a)), .014, 'rust', 8)
for i in range(46): a, q = r.uniform(0, 6.3), r.uniform(0, .17); s = r.uniform(.02, .045); x, z, y = bx + q * math.cos(a), bz + q * math.sin(a), r.uniform(.43, .60); g.b(x - s, x + s, y, y + s * 1.4, z - s, z + s, 'ember', r.uniform(0, 3))
for i in range(3): a = i * 2.1; g.rod((bx - .19 * math.cos(a), .56, bz - .19 * math.sin(a)), (bx + .2 * math.cos(a), .72, bz + .2 * math.sin(a)), .028, 'wood', 8)
for i in range(5):
    for j in range(4 - (i > 2)): g.rod((-37.95 + .0 * j, .06 + i * .108, 103.9 + j * .125 + (i % 2) * .05), (-37.1, .06 + i * .108, 103.9 + j * .125 + (i % 2) * .05), .054, 'wood', 8)
for x, z in ((-39.4, 105.6),): g.rod((x, .41, z), (x, .45, z), .17, 'wood', 14); [g.rod((x + a * .12, 0, z + b * .12), (x + a * .08, .41, z + b * .08), .016, 'wood', 6) for a in (-1, 1) for b in (-1, 1)]
finish('inch_bridge', [g], ring(-42.3, -37.7, 79, 107, 2.) + ring(-42, -38, 109.5, 120, 3.), lambda c, n: (1.5 if c.z < 3 else .8) if -c.x > 97 and -c.x < 114 else .5, 1024, grey=True, env=1.0)
