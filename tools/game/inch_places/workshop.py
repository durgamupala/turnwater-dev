"""python3 workshop.py: the brothers' workshop from inside, seen through its open doors and its window (An Inch, S3 and S6). x 50 to 55, z -25 to -17, ceiling at 3 metres"""
from parts import *
g = Part(); o = Part(); r = random.Random(8); I = Matrix(); T = .3
def put(p, x, z, a, d, L, h, m, holes=(), **k): p.X = local(x, z, a, d); wall(p, L, h, m, holes, **k); p.X = I
# inside: four walls that look in, floor of planks, beams and boards above
put(g, 50 + T, -17 - T, (0, -1), (1, 0), 7.4, 3, 'wall4', [('open', 3.1, 0, 1., 2.05)], base=False); put(g, 55 - T, -25 + T, (0, 1), (-1, 0), 7.4, 3, 'wall4', [('open', 3.7, 0, 1., 2.05), ('open', 1.4, .95, 1.6, 1.3)], base=False)
put(g, 55 - T, -17 - T, (-1, 0), (0, -1), 4.4, 3, 'wall5', base=False); put(g, 50 + T, -25 + T, (1, 0), (0, 1), 4.4, 3, 'wall5', base=False)
for i in range(23): g.b(50.3 + i * 4.4 / 23 + .002, 50.3 + (i + 1) * 4.4 / 23 - .002, -.05, r.uniform(-.002, .002), -24.7, -17.3, 'board')
g.b(50, 50.3, -.05, 0, -20.9, -19.9, 'step'); g.b(54.7, 55, -.05, 0, -21.5, -20.5, 'step')
for i in range(20): g.b(50.3, 54.7, 3.0, 3.03, -24.7 + i * .37 + .003, -24.7 + (i + 1) * .37 - .003, 'board')
for z in (-23.6, -21.9, -20.2, -18.5): g.b(50.3, 54.7, 2.8, 3., z - .08, z + .08, 'wood')
# both doors from inside, shut with a bar. Each place takes away the one that opens there
for x, z in ((50.15, -20.4), (54.85, -21.)):
    e = 1 if x < 52 else -1; [g.b(x - .02, x + .02, .01, 2.04, z - .5 + i / 6 + .003, z - .5 + (i + 1) / 6 - .003, 'gate0') for i in range(6)]; g.b(x + e * .02 - .001, x + e * .05 + .001, .98, 1.1, z - .49, z + .49, 'wood'); [g.b(x + e * .02 - .001, x + e * .03 + .001, y, y + .06, z - .47, z + .47, 'iron') for y in (.3, 1.75)]
# the work bench along the south wall, with a vice and what they had in their hands last
def bench(x0, x1, z0, z1, h):
    n = max(2, round((z1 - z0) / .22)); [g.b(x0, x1, h - .06, h - r.uniform(0, .003), z0 + (z1 - z0) * i / n + .002, z0 + (z1 - z0) * (i + 1) / n - .002, 'board') for i in range(n)]
    for x in (x0 + .02, x1 - .1):
        for z in (z0 + .02, z1 - .1): g.b(x, x + .08, 0, h - .06, z, z + .08, 'wood')
    g.b(x0 + .03, x1 - .03, .2, .24, z0 + .04, z1 - .04, 'board'); g.b(x0 + .1, x1 - .1, h - .16, h - .06, z0 + .03, z0 + .06, 'wood'); g.b(x0 + .1, x1 - .1, h - .16, h - .06, z1 - .06, z1 - .03, 'wood')
bench(51.0, 54.0, -18.0, -17.3, .84)
g.b(51.3, 51.45, .84, .98, -17.96, -17.72, 'iron'); g.b(51.27, 51.48, .98, 1.04, -17.98, -17.9, 'iron'); g.b(51.27, 51.48, .98, 1.04, -17.86, -17.78, 'iron')  # vice
g.rod((52.1, .86, -17.75), (52.42, .86, -17.62), .014, 'wood', 8); g.b(52.40, 52.46, .842, .885, -17.7, -17.54, 'iron')  # hammer
g.b(52.8, 53.04, .842, .9, -17.72, -17.66, 'wood'); g.b(52.9, 52.94, .9, .94, -17.71, -17.67, 'fresh'); [g.b(53.3 + i * .06, 53.32 + i * .06, .842, .856, -17.85, -17.55, 'iron') for i in range(4)]
[g.b(51.2 + i * .55, 51.2 + i * .55 + .42, .24, .24 + .16 + .05 * (i % 2), -17.92, -17.42, 'board') for i in range(5)]
# tools on the wall over it: a board with saws and planes, flat to the wall
g.b(51.1, 53.9, 1.25, 1.95, -17.33, -17.3, 'wood')
for i in range(9): x = 51.3 + i * .3; h = (.34, .22, .42, .28)[i % 4]; g.b(x - .012, x + .012, 1.85 - h, 1.85, -17.36, -17.33, 'wood' if i % 3 else 'iron'); g.b(x - .05, x + .05, 1.85 - h - .05, 1.85 - h, -17.36, -17.33, 'iron')
# the forge in the corner: brick, a bed of cold coal, a hood up to the ceiling
g.b(50.3, 51.5, 0, .78, -24.7, -23.6, 'wall5'); [g.b(a, b, .78, .84, c, d, 'step') for a, b, c, d in ((50.3, 51.5, -23.75, -23.6), (51.35, 51.5, -24.7, -23.75), (50.3, 50.45, -24.7, -23.75))]; g.b(50.45, 51.35, .74, .80, -24.7, -23.75, 'ember')
for i in range(40): x, z = r.uniform(50.5, 51.3), r.uniform(-24.6, -23.85); s = r.uniform(.03, .06); g.b(x - s, x + s, .79, .79 + s * 1.3, z - s, z + s, 'ember', r.uniform(0, 3))
hood = lambda y, a: [(50.3, y, -24.7), (50.3 + a, y, -24.7), (50.3 + a, y, -24.7 + a * .92), (50.3, y, -24.7 + a * .92)]
A, B = hood(2.0, 1.2), hood(3., .5)
for i, j in ((1, 2), (2, 3)): q = [P(*A[i]), P(*A[j]), P(*B[j]), P(*B[i])]; g.__dict__.setdefault('sure', set()).add(len(g.f)); n_ = newell(q); c_ = sum(q, Vector()) / 4 - P(50.3, 2.4, -24.7); g.face(q if n_.dot(Vector((c_.x, c_.y, 0))) > 0 else q[::-1], 'iron')
# anvil on its block
g.rod((52.3, 0, -23.7), (52.3, .5, -23.7), .22, 'wood', 14); g.b(52.2, 52.4, .5, .56, -23.8, -23.6, 'iron'); g.b(52.25, 52.35, .56, .66, -23.77, -23.63, 'iron'); g.b(52.1, 52.42, .66, .76, -23.77, -23.63, 'iron'); g.rod((52.42, .72, -23.7), (52.58, .74, -23.7), .055, 'iron', 10, .012)
# wheels they are building, against the north wall; a shelf with tins beside them; two trestles with a board
for i, (x, R_) in enumerate(((53.1, .52), (54.0, .46))): wheel(g, x, R_, -24.58 + .0 * i, R_, 'x', .05, 12)
g.X = I
for y in (.45, .95, 1.45, 1.9): g.b(50.3, 50.62, y - .03, y, -22.9, -21.7, 'board')
for z in (-22.9, -21.73): g.b(50.3, 50.62, 0, 1.95, z, z + .03, 'wood')
for y in (.45, .95, 1.45):
    z = -22.8
    while z < -21.9: w = r.uniform(.09, .17); h = r.uniform(.1, .3); g.rod((50.47, y, z + w / 2), (50.47, y + h, z + w / 2), w / 2, r.choice(('iron', 'rust', 'wood', 'gate1')), 12); z += w + r.uniform(.02, .06)
# the sill inside the window and their two cups: soup every evening
g.b(54.55, 54.86, .90, .95, -24.1, -22.5, 'step')
for z in (-23.55, -23.2): g.rod((54.76, .95, z), (54.76, 1.045, z), .036, 'pale', 14, .042); g.b(54.755, 54.765, .975, 1.02, z + .042, z + .066, 'pale')
# a stove with two stools, where they eat
g.rod((54.3, .1, -18.9), (54.3, .75, -18.9), .2, 'iron', 16); g.rod((54.3, .75, -18.9), (54.3, .78, -18.9), .23, 'iron', 16); g.rod((54.3, .78, -18.9), (54.3, 3., -18.9), .06, 'iron', 10); [g.rod((54.3 + a * .13, 0, -18.9 + b * .13), (54.3 + a * .13, .12, -18.9 + b * .13), .018, 'iron', 6) for a in (-1, 1) for b in (-1, 1)]
for x, z in ((53.5, -18.95), (54.3, -19.75)): g.rod((x, .41, z), (x, .45, z), .17, 'wood', 14); [g.rod((x + a * .12, 0, z + b * .12), (x + a * .08, .41, z + b * .08), .016, 'wood', 6) for a in (-1, 1) for b in (-1, 1)]
# round it, only for the light: the house itself and the yard's ground
o.b(50, 55, 3.2, 3.4, -25, -17, 'dark'); put(o, 55, -25, (0, 1), (1, 0), 8, 5.2, 'wall4', [('open', 4., 0, 1., 2.05), ('open', 1.7, .95, 1.6, 1.3)]); put(o, 50, -25, (0, 1), (-1, 0), 8, 5.2, 'wall4', [('open', 4.6, 0, 1., 2.05)]); o.flat(55, 66, -31, -16, -.01, 'dust'); o.flat(40, 50, -22, -18.9, -.01, 'ground')
finish('inch_workshop', [g], ring(50.9, 54.3, -23.2, -18.5, 1.1) + ring(55.3, 56.5, -23.4, -20.5, 1.2) + ring(48, 49.8, -20.8, -20, .8), lambda c, n: 1.3 if c.z < 2 else .6, 1024, [o], grey=True, env=2.2)
