"""python3 town.py: what Oven Street gets new for An Inch (S2), in its morning sun: the high town wall with its shut gate, the two gates of the passages and what is seen over them, windows and door of your own front, pump, cart with mattresses, poles for the washing"""
from parts import *
g = Part(); o = Part(); r = random.Random(21); I = Matrix()
def put(x, z, a, d, L, h, m, holes=(), rf=None, depth=6, rise=2.2, cop=0, **k):
    g.X = local(x, z, a, d); wall(g, L, h, m, holes, **k); top(g, L, h, depth, rise, rf, 0) if rf else None; coping(g, L, h, cop) if cop else None; g.X = I
# the town wall across the street's lower end. Its gate has two leaves of thick planks with iron, a bar before them
put(-9, -20, (0, 1), (1, 0), 40, 5.5, 'stone', [('big', 20, 0, 3.6, 3.9, 'gate1')], cop=1.)
for z in (-1.8 - .22, 1.8 + .22):  # dressed stones up both sides of the gate
    y = 0
    while y < 3.88: h = min(r.uniform(.36, .5), 3.9 - y); w = r.choice((.17, .24)); g.b(-9.005, -8.95, y + .004, y + h - .004, z - w, z + w, 'trim'); y += h
g.b(-9.1, -8.96, 1.25, 1.42, -1.9, 1.9, 'wood'); [g.b(-9.02, -8.945, 1.2, 1.47, z - .06, z + .06, 'iron') for z in (-1.35, 0, 1.35)]
for i in range(27): z = -19.6 + i * 1.5; g.b(-9.9, -9.0, 5.58, 6.25, z, z + .85, 'stone') if abs(z) < 19 else None  # a man can stand behind these
for s in (-1, 1): put(-9 if s > 0 else -7, 11.5 * s, (1, 0) if s > 0 else (-1, 0), (0, -s), 2, 3, 'wall5', cop=.3)
# passage to the lane: planks, higher than a head, locked. Behind it the lane's other side
g.X = local(27, -9.06, (1, 0), (0, 1))
for i in range(21): g.box((.1 + i * .2, .03, 1.08 + r.uniform(-.012, .012)), (.192, .035, 2.14), 'gate2')
for y in (.4, 1.72): g.box((2.1, .053, y), (4.16, .012, .07), 'iron'); g.box((2.1, .005, y), (4.18, .02, .13), 'wood')
g.box((2.1, .056, 1.12), (.3, .02, .16), 'iron'); g.X = I
put(42, -21.9, (-1, 0), (0, 1), 12, 6, 'wall5', [('win', 4, 3.7, 1.1, 1.2), ('win', 8, 3.7, 1.1, 1.2)], 'roof1', 9, 3.); put(30, -21.9, (-1, 0), (0, 1), 12, 6, 'wall0', [('win', 2, 3.7, .8, 1.1), ('win', 5, 3.7, .8, 1.1), ('win', 8, 3.7, .8, 1.1)], 'roof0', 7, 2.4)
# the way beside your house: a low gate, a garden wall far behind, the hens' shed
g.X = local(20.2, 6.95, (1, 0), (0, -1))
for i in range(12): g.box((.1 + i * .2, .025, .12 + .88 + r.uniform(-.01, .01)), (.185, .035, 1.74 - .02 * abs(i - 5.5)), 'gate0')
for y in (.42, 1.5): g.box((1.2, .046, y), (2.36, .01, .06), 'iron'); g.box((1.2, 0., y), (2.38, .02, .11), 'wood')
g.box((1.95, .045, 1.05), (.16, .016, .05), 'iron'); g.X = I
put(24.4, 23, (-1, 0), (0, -1), 4.4, 2.3, 'wall5', cop=.3); put(20, 16.6, (0, 1), (1, 0), 6.4, 2.3, 'wall5', cop=.3); put(24.4, 23, (0, -1), (-1, 0), 7, 2.3, 'wall5', cop=.3); put(22.6, 15.9, (1, 0), (0, 1), 1.8, 3.2, 'wall3'); put(20.2, 15.2, (0, 1), (1, 0), 1.7, 3.2, 'wall5', base=False)
g.flat(19.8, 24.4, 14.9, 23, .015, 'mud', 1.5); put(23.2, 20.4, (-1, 0), (0, -1), 2.8, 1.7, 'board', [('door', 1.3, 0, .8, 1.4, 'gate1')], base=False)
for a, b, m in ((0, 0, 'roof0'),): q = [P(20.2, 1.62, 20.2), P(23.4, 1.62, 20.2), P(23.4, 2.2, 22.6), P(20.2, 2.2, 22.6)]; g.__dict__.setdefault('sure', set()).add(len(g.f)); g.face(q if newell(q).z > 0 else q[::-1], m, [(0, 0), (3.2, 0), (3.2, 2.4), (0, 2.4)]); g.b(20.2, 23.4, 1.55, 1.62, 20.18, 20.22, 'wood')
g.b(20.42, 20.46, 0, 1.75, 20.4, 22.9, 'board'); g.b(23.14, 23.18, 0, 1.75, 20.4, 22.9, 'board')
# your own front: windows and door in the open holes of the old front. Behind the panes the shader draws a room
for x, w, y0, y1 in ((10.25, 1.6, 1.1, 2.6), (14.45, 1.66, 1.2, 2.72), (17.7, 1.7, 1.1, 2.6)):
    z = 7.62; n = 3; h = y1 - y0; f = lambda a, b, c, d, t=.05: g.b(a, b, c, d, z - .07, z - .07 + t, 'frame')
    for i in range(n): a = x - w / 2 + w * i / n; g.b(a, a + w / n, y0, y1, z, z + .03, 'glass')
    f(x - w / 2, x + w / 2, y0, y0 + .07); f(x - w / 2, x + w / 2, y1 - .07, y1); f(x - w / 2, x - w / 2 + .07, y0 + .07, y1 - .07); f(x + w / 2 - .07, x + w / 2, y0 + .07, y1 - .07); [f(x - w / 2 + w * i / n - .03, x - w / 2 + w * i / n + .03, y0 + .07, y1 - .07, .055) for i in range(1, n)]; f(x - w / 2 + .07, x + w / 2 - .07, y0 + h * .66 - .02, y0 + h * .66 + .02, .045)
g.X = local(12.3, 7.53, (1, 0), (0, -1)); leaf(g, .5, 0, .3, 1.0, 2.1, 'gate0', 6, True); g.X = I; g.b(12.25, 13.35, .2, .3, 7.35, 7.6, 'step')
# pump: a cast iron post on a round stone
px, pz = 38.5, -4.6
g.rod((px, -.12, pz), (px, .10, pz), .25, 'step', 20); g.rod((px, .10, pz), (px, .16, pz), .13, 'iron', 16, .10); g.rod((px, .16, pz), (px, 1.08, pz), .08, 'iron', 16, .072); g.rod((px, .62, pz), (px, .66, pz), .098, 'iron', 16); g.rod((px, 1.06, pz), (px, 1.12, pz), .10, 'iron', 16); g.rod((px, 1.12, pz), (px, 1.26, pz), .085, 'iron', 16, .03); g.rod((px, 1.26, pz), (px, 1.3, pz), .025, 'brass', 10)
g.rod((px, .84, pz), (px, .84, pz + .20), .03, 'iron', 12); g.rod((px, .85, pz + .19), (px, .74, pz + .215), .03, 'iron', 12, .026); g.rod((px, 1.0, pz), (px - .11, 1.0, pz), .02, 'iron', 8); g.rod((px - .11, 1.02, pz), (px - .235, .5, pz - .02), .014, 'iron', 8); g.rod((px - .235, .5, pz - .02), (px - .235, .40, pz - .02), .02, 'wood', 8)
# cart: two high wheels, a bed with ladders at its sides, mattresses rolled and tied
cx, cz = 49., 3.4
for e in (-1, 1): wheel(g, cx + .25, .5, cz + e * .545, .56, 'x', .05, 12); g.b(cx - 1.3, cx + 1.3, .60, .66, cz + e * .33 - .03, cz + e * .33 + .03, 'wood'); g.b(cx + .3, cx + 1.3, .92, .95, cz + e * .5 - .015, cz + e * .5 + .015, 'wood'); g.b(cx - .55, cx + 1.3, .80, .83, cz + e * .5 - .015, cz + e * .5 + .015, 'wood'); [g.b(cx + q - .015, cx + q + .015, .66, .95, cz + e * .5 - .013, cz + e * .5 + .013, 'wood') for q in (-.5, 0, .5, 1.1, 1.28)]
g.rod((cx + .25, .5, cz - .57), (cx + .25, .5, cz + .57), .03, 'iron', 8); g.b(cx + .17, cx + .33, .52, .60, cz - .4, cz + .4, 'wood'); [g.b(cx - .56 + i * .1865, cx - .56 + (i + 1) * .1865 - .006, .662, .69, cz - .52, cz + .52, 'board') for i in range(10)]
[g.b(cx + 1.25, cx + 1.3, .55, .61, cz - .63, cz + .63, 'wood') if e < 0 else g.b(cx - 1.3, cx - 1.25, .55, .61, cz - .63, cz + .63, 'wood') for e in (-1, 1)]; [g.b(cx - .5, cx - .45, -.08, .6, cz + e * .33 - .025, cz + e * .33 + .025, 'wood') for e in (-1, 1)]
def roll(x, y, z, R_, L, m, seed):
    q = random.Random(seed); n = 22; S = [-L / 2, -L / 2 + .04, -L * .27, -L * .23, -L * .19, 0, L * .19, L * .23, L * .27, L / 2 - .04, L / 2]; K = [.80, .96, 1., .93, 1., 1.0, 1., .93, 1., .96, .80]
    for (a, ka), (b, kb) in zip(zip(S, K), zip(S[1:], K[1:])):
        for i in range(n):
            f = lambda s, k, j: P(x + R_ * k * math.cos(2 * PI * j / n) * (1.06 if True else 1), y + R_ * k * math.sin(2 * PI * j / n) * .92 + (0 if math.sin(2 * PI * j / n) > -.6 else .01), z + s); p = [f(a, ka, i), f(b, kb, i), f(b, kb, i + 1), f(a, ka, i + 1)]; c = sum(p, Vector()) / 4 - P(x, y, z); N = newell(p); g.sure.add(len(g.f)); g.face(p if N.dot(Vector((0, c.y, c.z))) > 0 else p[::-1], m)
    for e in (-1, 1):
        for R0, R1, t in ((.80, .5, .0), (.5, .2, .012), (.2, .02, .0)): 
            for i in range(n): f = lambda k, j, t_: P(x + R_ * k * math.cos(2 * PI * j / n) * 1.06, y + R_ * k * math.sin(2 * PI * j / n) * .92, z + e * (L / 2 - t_)); p = [f(R0, i, t), f(R0, i + 1, t), f(R1, i + 1, .012 - t), f(R1, i, .012 - t)]; N = newell(p); g.sure.add(len(g.f)); g.face(p if N.x * -e > 0 else p[::-1], m)
        g.rod((x, y, z + e * L * .23 - .008), (x, y, z + e * L * .23 + .008), R_ * .955, 'wood', 22)
g.__dict__.setdefault('sure', set())
for i, (x, y) in enumerate(((-.3, .86), (.09, .86), (.48, .86), (.87, .86), (-.1, 1.05), (.3, 1.05), (.68, 1.05))): roll(cx + x + .08, y, cz + r.uniform(-.02, .02), .18 if y < 1 else .155, .92, ('bag', 'cloth1', 'cloth2')[i % 3], i)
# the poles
for x in (21.6, 26.6): g.rod((x, .0, 5.9), (x, 2.42, 5.9), .042, 'wood', 10, .036); g.b(x - .02, x + .02, 2.3, 2.36, 5.86, 5.94, 'iron')
# the ends of the way to the yard
put(60.4, -16.75, (0, 1), (1, 0), 1.75, 2.8, 'wall5', cop=.25); put(64.4, -15., (0, -1), (-1, 0), 1.75, 2.8, 'wall5', cop=.25)
# for the light only: both rows of houses, the road
for a, b in ((-7, 27), (31.2, 60.4), (64.4, 73)): o.b(a, b, 0, 9.6, -15.3, -6.75, 'wall1')
for a, b, z in ((-7, 7.8, 6.75), (8, 20.1, 8.2), (22.7, 73, 6.75)): o.b(a, b, 0, 9.6, z, 15.3, 'wall1')
o.flat(-9, 73, -35, 25, -.03, 'ground', 8.)
finish('inch_town', [g], ring(-6, 72, -4.5, 4.5, 3.) + ring(-8.6, -7.4, -10, 10, 2.5) + ring(28, 30.5, -8, -7, 1.) + ring(21, 22, 5.5, 6.4, 1.) + ring(61, 64, -16, -8, 2.) + ring(20.6, 23.6, 17, 19.8, 1.), lambda c, n: (1.9 if 8 < -c.y < 60 and c.x > -8 and c.z < 3 else 1.) if c.z < 6.2 and abs(c.x) < 24 and not (c.x > 17) else .4, 1024, [o], env=1.3)
