"""python3 lane.py: the lane behind the bakery (An Inch, S5 and S6), grey light, no sun. 40 by 3 metres, from the corner at x = 10 to the workshop door at x = 50"""
from parts import *
g = Part(); r = random.Random(4); I = Matrix()
def row(x, L, h, mat, holes, rf, depth, rise, south, pipes=(), foot='stone', dorm=0):
    g.X = local(x, -18.9, (1, 0), (0, -1)) if south else local(x + L, -21.9, (-1, 0), (0, 1)); wall(g, L, h, mat, holes, foot=foot); top(g, L, h, depth, rise, rf, dorm); [pipe(g, u, h - .2) for u in pipes]; g.X = I
# --- your side of the bakery: backs of Oven Street
row(10, 6.5, 7, 'wall1', [('door', 2.8, .1, .95, 2.05, 'gate0'), ('win', 5.1, 1.15, .8, 1.1), ('shut', .95, 1.3, .6, .8, 'gate0'), ('win', 1.6, 4.1, .85, 1.25), ('win', 4.7, 4.1, .85, 1.25)], 'roof0', 9, 2.6, True, (6.3,))
row(16.5, 5.5, 7, 'wall3', [('door', 4.3, .1, .9, 2., 'gate2'), ('shut', 1.4, 1.2, .9, 1.1, 'gate2'), ('win', 1.4, 3.9, .8, 1.2), ('blind', 4.1, 3.9, .8, 1.2)], 'roof1', 8, 2.3, True, (.2,))
row(22, 5, 7, 'wall5', [('win', 1.2, 1.2, .8, 1.), ('door', 3.3, .1, .9, 2., 'gate1'), ('win', 1.2, 4., .8, 1.2), ('win', 3.6, 4., .8, 1.2)], 'roof2', 8, 2.5, True, (4.8,))
g.X = local(27, -18.9, (1, 0), (0, -1)); wall(g, 2.6, 3, 'wall5'); coping(g, 2.6, 3, .4)
g.X = local(29.6, -18.78, (1, 0), (0, -1))
for u in (.4, 1.2): g.box((u, .06, 1.2), (.785, .012, 2.38), 'dark'); hung_ = g.X; [g.box((u + (i / 4 - .375) * .79, .088 + r.uniform(-.003, .003), 1.19), (.19, .04, 2.36), 'gate1') for i in range(4)]; [g.box((u, .112, y), (.74, .012, .06), 'iron') for y in (.42, 1.95)]
g.X = I
row(31.2, 6.3, 7, 'wall0', [('door', 1.5, .1, .95, 2.05, 'gate2'), ('win', 3.6, 1.2, .8, 1.1), ('shut', 5.3, 1.2, .8, 1.1, 'gate1'), ('win', 1.6, 4., .85, 1.25), ('win', 4.6, 4., .85, 1.25)], 'roof0', 9, 2.5, True, (6.1,))
row(37.5, 6.5, 7, 'wall4', [('blind', 1.3, 1.1, .9, 1.2), ('door', 3.4, .1, .9, 2., 'gate0'), ('win', 5.2, 1.2, .8, 1.1), ('win', 1.7, 4., .8, 1.2), ('shut', 4.9, 4., .8, 1.2, 'gate0')], 'roof3', 9, 2.8, True, (.2,))
row(44, 6, 7, 'wall2', [('win', 1.3, 1.2, .8, 1.1), ('door', 3.9, .1, .9, 2., 'gate1'), ('win', 1.3, 4., .8, 1.2), ('win', 4.2, 4., .8, 1.2)], 'roof1', 9, 2.4, True, (.25,))
# --- the other side: a store, cottages, a barn. u runs from the far end toward the corner
row(10, 11, 6, 'wall5', [('big', 5.6, 0, 2.7, 2.9, 'gate0'), ('blind', 1.6, 1.4, 1., 1.3), ('blind', 9.4, 1.4, 1., 1.3), ('shut', 5.6, 4.2, 1.2, 1.3, 'gate0'), ('win', 1.6, 4.2, .9, .9), ('win', 9.4, 4.2, .9, .9)], 'roof3', 9, 2.6, False, (10.8,))
row(21, 6, 6, 'wall3', [('win', 1.2, 1.1, .8, 1.1), ('door', 3., .1, .9, 2., 'gate2'), ('win', 4.8, 1.1, .8, 1.1), ('win', 1.6, 3.7, .8, 1.1), ('win', 4.4, 3.7, .8, 1.1)], 'roof0', 7, 2.3, False, (.2,))
row(27, 6, 6, 'wall1', [('shut', 1.3, 1.1, .85, 1.1, 'gate1'), ('door', 4.4, .1, .9, 2., 'gate1'), ('win', 2.9, 1.1, .8, 1.1), ('win', 1.5, 3.7, .8, 1.1), ('blind', 4.4, 3.7, .8, 1.1)], 'roof2', 7, 2.4, False, (5.8,))
row(33, 9, 6, 'wall5', [('big', 4.4, 0, 3., 3., 'gate1'), ('shut', 1.2, 1.5, .7, .8, 'gate1'), ('shut', 4.4, 4.1, 1.3, 1.4, 'gate1'), ('shut', 7.8, 1.5, .7, .8, 'gate1')], 'roof1', 9, 3., False, (8.8,))
row(42, 8, 6, 'wall0', [('win', 1.3, 1.1, .8, 1.1), ('win', 3., 1.1, .8, 1.1), ('door', 5., .1, .95, 2.05, 'gate0'), ('shut', 6.8, 1.1, .85, 1.1, 'gate0'), ('win', 2., 3.7, .8, 1.1), ('win', 6., 3.7, .8, 1.1)], 'roof0', 7, 2.4, False, (.2,))
# --- the workshop from behind: its end wall closes the lane, the brothers' door in it
g.X = local(50, -25, (0, 1), (-1, 0)); wall(g, 8, 5.2, 'wall4', [('way', 4.6, 0, 1., 2.05), ('shut', 4.6, 3.3, 1., 1.2, 'gate0')], gable=2.2); g.X = local(49.955, -20.4 - .55, (0, 1), (-1, 0)); hung(g, .55, .02, 1.1, 2.08, 'gate0'); g.X = I
# --- the corner: the way in from the north, which turns off to the west behind it
def side(x, z, a, o, L, h, m, holes, rf, depth, rise, dorm=0): g.X = local(x, z, a, o); wall(g, L, h, m, holes); top(g, L, h, depth, rise, rf, dorm); g.X = I
side(6, -30, (0, 1), (1, 0), 11.5, 6, 'wall3', [('win', 1.6, 1.1, .85, 1.2), ('door', 3.6, .1, .9, 2., 'gate2'), ('win', 5.6, 1.1, .85, 1.2), ('shut', 8.6, 1.1, .85, 1.2, 'gate2'), ('win', 1.6, 3.8, .85, 1.2), ('win', 5.6, 3.8, .85, 1.2), ('win', 8.6, 3.8, .85, 1.2)], 'roof1', 8, 2.4)
side(6, -18.9, (1, 0), (0, -1), 4, 6, 'wall0', [('blind', 2., 1.2, 1., 1.3), ('win', 2., 3.9, .85, 1.2)], 'roof0', 8, 2.4)
side(10, -21.9, (0, -1), (-1, 0), 12.1, 6, 'wall5', [('blind', 2., 1.4, 1., 1.3), ('blind', 5.2, 1.4, 1., 1.3), ('door', 7.8, .1, .95, 2.05, 'gate0'), ('win', 2., 4.1, .9, .9), ('win', 5.2, 4.1, .9, .9), ('win', 9.8, 1.2, .9, 1.2)], 'roof3', 11, 2.6)
side(-5, -34, (1, 0), (0, 1), 15, 6.4, 'wall2', [('win', 1.6, 1.2, .85, 1.2), ('door', 3.6, .1, .95, 2.05, 'gate1'), ('win', 5.6, 1.2, .85, 1.2), ('win', 9.4, 1.2, .85, 1.2), ('win', 11.4, 1.2, .85, 1.2), ('door', 13.4, .1, .95, 2.05, 'gate2'), *(('win', u, 3.9, .85, 1.2) for u in (1.6, 4.6, 7.4, 10.4, 13.2))], 'roof0', 9, 2.7)
side(6, -30, (-1, 0), (0, -1), 11, 6, 'wall1', [('win', 1.6, 1.2, .85, 1.2), ('door', 4.2, .1, .9, 2., 'gate1'), ('win', 7., 1.2, .85, 1.2), ('win', 2.6, 3.8, .85, 1.2), ('win', 7., 3.8, .85, 1.2)], 'roof2', 8, 2.4)
side(-5, -34, (0, 1), (1, 0), 4, 6, 'wall5', [('shut', 2., 1.3, 1., 1.2, 'gate0')], 'roof3', 8, 2.4)
# --- the ground: small round stones, one row of flat ones down the middle where the water runs
g.flat(-5, 10.2, -34, -18.7, 0, 'ground', 1.5); g.flat(10.2, 29.9, -22.2, -18.6, 0, 'ground', 1.5); g.flat(29.9, 50.4, -22.2, -18.6, 0, 'ground', 1.5)
x = 10.4
while x < 49.6: w = r.uniform(.5, .85); g.b(x, x + w - .012, -.05, .006 + r.uniform(0, .004), -20.56, -20.24, 'kerb'); x += w
# --- what stands about
cx, cz = 29.7, -19.65  # the handcart: two wheels, a flat bed, two handles, a leg to rest on
for e in (-1, 1): wheel(g, cx - .28, .40, cz + e * .43, .40, 'x', .045, 10); g.b(cx - .8, cx + .85, .52, .57, cz + e * .27 - .025, cz + e * .27 + .025, 'wood'); g.b(cx + .28, cx + .33, 0, .52, cz + e * .27 - .02, cz + e * .27 + .02, 'wood')
g.rod((cx - .28, .40, cz - .42), (cx - .28, .40, cz + .42), .022, 'iron', 8); g.b(cx - .32, cx - .24, .42, .52, cz - .3, cz + .3, 'wood'); g.b(cx + .79, cx + .83, .575, .605, cz - .3, cz + .3, 'wood')
for i in range(7): g.b(cx - .84 + i * .185, cx - .84 + (i + 1) * .185 - .006, .572, .594, cz - .36, cz + .36, 'board')
boards(g, cx - .03, .6, cz, 1.62, .6, 4, 9); [g.b(cx + e - .02, cx + e + .02, .785, .795, cz - .31, cz + .31, 'cloth1') for e in (-.5, .45)]
boards(g, 36.8, 0, -19.2, 2.4, .35, 8, 3); barrel(g, 21.4, -21.5, .3, .9); barrel(g, 20.7, -21.52, .28, .82); crate(g, 44.2, 45.1, 0, .55, -21.85, -21.2); crate(g, 44.3, 44.9, .56, .95, -21.8, -21.3)
crate(g, 6.05, 6.75, 0, .5, -21.2, -20.4)
E_ = ring(11, 49.4, -21.4, -19.4, 2.2) + ring(6.7, 9.3, -29.5, -19.5, 1.6) + ring(-3.8, 9, -33.2, -30.8, 2.4) + ring(50.4, 52.5, -20.8, -20, 1.)
low = lambda c, n: 1.6 if c.z < 2.6 else .9 if c.z < 4.5 else .45
finish('inch_lane', [g], E_, low, 1024, grey=True, env=1.0)
