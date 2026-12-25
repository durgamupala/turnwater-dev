"""The outside of the player's own house: python3 home.py puts it into WORK/town.blend (every other piece stays as it is), then bake.py home, pack.py home, lamps.py. town.py builds it too.
Holes for door and windows are where game/src/next/house.ts has them, and stay open: the rooms behind are the game's own. The upper floor is closed, nobody goes there.
u = s - 8 along the street, v = height over the paving's zero, front plane at w = -7.37."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *
import kit
X, Z0, LEN, DEEP, FLOOR, UP, TOP = 7.37, 8.02, 11.96, 9.1, .30, 3.36, 6.55
# middle, width, from, to (over the rooms' floor): see WIN and DOOR in house.ts, which counts from the middle of the house
FRONT = [(2.23, 1.6, .8, 2.3), (6.43, 1.66, .9, 2.42), (9.68, 1.7, .8, 2.3)]; DOOR = (4.78, .985, 0., 2.095); BACK = [(3.78, 1.9, 1.12, 2.32), (9.68, 1.3, 1.25, 2.3)]
OVER = [(2.23, .95), (5.6, .95), (9.68, .95)]; OVER_BACK = [(3.78, .95), (9.68, .95)]; WALL, ROOF, SHUT = 'homewall', 'roof2', 'paint0'
SIZE['homewall'] = SIZE['wall3']; MA['homewall'] = surf('homewall', 'worn_plaster_wall', SIZE['wall3'][1], (1.62, 1.46, 1.20), .3)  # looked after: lighter, less dirt than next door

def skin(g, holes, top=TOP):
    """a wall with holes from u = 0 to LEN: strips beside, under and over each hole, and the sides of the hole"""
    def quad(a, b, c, d):
        if c - a > .001 and d - b > .001: g.face([(a, 0, b), (c, 0, b), (c, 0, d), (a, 0, d)], WALL)
    for low, high, row in ((0, UP, [h for h in holes if h[2] < UP]), (UP, top, [h for h in holes if h[2] >= UP])):
        at = 0
        for u, w, a, b in sorted(row): deep = .26 if w == DOOR[1] else .17; l, r = u - w / 2, u + w / 2; quad(at, low, l, high); quad(l, low, r, a); quad(l, b, r, high); at = r; [g.face(q, WALL) for q in ([(l, 0, a), (l, -deep, a), (l, -deep, b), (l, 0, b)], [(r, 0, b), (r, -deep, b), (r, -deep, a), (r, 0, a)], [(l, 0, b), (l, -deep, b), (r, -deep, b), (r, 0, b)], [(r, 0, a), (r, -deep, a), (l, -deep, a), (l, 0, a)])]
        quad(at, low, LEN, high)

def stones(g, top, front=True):
    dc = DOOR[0]
    for a, b in ((0, dc - .78), (dc + .78, LEN)) if front else ((0, LEN),): g.box(((a + b) / 2, .04, .22), (b - a, .14, .50), 'stone')
    n = 9
    for i in range(n): g.box(((i + .5) * LEN / n, .04, UP), (LEN / n - .008, .13, .17), 'trim')  # the band between the floors, stone by stone
    g.box((LEN / 2, .10, top - .10), (LEN + .1, .30, .20), 'trim'); g.box((LEN / 2, .20, top + .06), (LEN + .2, .50, .11), 'trim')
    for e in (0, 1):
        for k in range(int(top / .42)): w = .44 if k % 2 else .28; g.box((e * LEN + (.5 - e) * w, .02, .42 * k + .2), (w, .1, .37), 'trim')

def shutters(g, u, w, a, b, turn):
    for e in (-1, 1):
        c = Matrix.Rotation(turn[0 if e < 0 else 1] * e, 3, 'Z'); sw = w / 2 + .02 if w < 1.2 else .52; cc = Vector((u + e * (w / 2 + .05), .06, (a + b) / 2)) + c @ Vector((e * sw / 2, 0, 0)); g.box(cc, (sw, .045, b - a), SHUT.replace('paint', 'slat'), c)
        for y in (a + .22, b - .22): g.box((u + e * (w / 2 + .08), .035, y), (.16, .03, .035), 'iron')

def frame_of(g, u, w, a, b, wide=.13):
    """dressed stones round a hole: sill, two sides, and a lintel in three pieces with a key stone"""
    g.box((u, .06, a - .06), (w + .42, .28, .12), 'step')
    for e in (-1, 1): h = (b - a) / 3; [g.box((u + e * (w / 2 + wide / 2 + (.03 if k % 2 else 0)), .015, a + h * (k + .5)), (wide + (.06 if k % 2 else 0), .07, h - .008), 'trim') for k in range(3)]
    s = (w + 2 * wide - .26) / 2; [g.box((u + e * (.13 + s / 2), .02, b + .11), (s, .08, .22), 'trim') for e in (-1, 1)]; g.box((u, .035, b + .13), (.25, .12, .30), 'step')

def front():
    g = MB(); g.X = frame(-1, X, Z0); g.front = True; low = [(u, w, a + FLOOR, b + FLOOR) for u, w, a, b in FRONT]; d = (DOOR[0], DOOR[1], FLOOR - .03, DOOR[3] + FLOOR); high = [(u, w, 4.12, 5.62) for u, w in OVER]
    skin(g, low + [d] + high); stones(g, TOP)
    for (u, w, a, b), t in zip(low, ((.0, .10), (.06, .0), (.0, .16))): frame_of(g, u, w, a, b)
    for (u, w, a, b), t in zip(low, ((.02, None), (None, None), (None, .1))):  # where there is room beside a window it has its shutter
        for e, q in ((-1, t[0]), (1, t[1])):
            if q is not None: c = Matrix.Rotation(q * e, 3, 'Z'); g.box(Vector((u + e * (w / 2 + .2), .09, (a + b) / 2)) + c @ Vector((e * .39, 0, 0)), (.78, .045, b - a), SHUT.replace('paint', 'slat'), c)
    for (u, w, a, b), t in zip(high, ((0, .3), (0, 0), (.12, 0))): window(g, u, a, w, b - a, False, False, SHUT); shutters(g, u, w, a, b, t)
    # boxes for flowers, on iron brackets
    for u, a in ((low[0][0], low[0][2]), (low[2][0], low[2][2])): g.box((u, .30, a - .10), (1.36, .24, .22), 'wood'); [g.box((u + e * .5, .17, a - .24), (.03, .30, .03), 'iron') for e in (-1, 1)]
    # the door: worn stones round it, two steps, a small roof on wooden arms, a lamp
    u, w, a, b = d
    for e in (-1, 1): [g.box((u + e * (w / 2 + .11 + (.04 if k % 2 else 0)), .03, a + .03 + (k + .5) * .42), (.22 + (.08 if k % 2 else 0), .12, .41), 'trim') for k in range(5)]
    g.box((u, .04, b + .13), (w + .60, .15, .26), 'step'); g.box((u, .36, FLOOR - .20), (1.7, .76, .34), 'step'); g.box((u, .93, FLOOR - .32), (2.2, .40, .30), 'step')
    y0, y1, z1, z0, W_ = .02, .86, 3.22, 2.86, 1.02; tilt = math.hypot(y1 - y0, z1 - z0)
    n = 5
    for i in range(n): p, q = u - W_ + 2 * W_ * i / n, u - W_ + 2 * W_ * (i + 1) / n; g.face([(p, y1, z0), (q, y1, z0), (q, y0, z1), (p, y0, z1)][::-1], ROOF, [(p, 0), (q, 0), (q, tilt), (p, tilt)][::-1])
    g.face([(u - W_, y1, z0 - .05), (u + W_, y1, z0 - .05), (u + W_, y0, z1 - .05), (u - W_, y0, z1 - .05)], 'pale')
    g.box((u, y1 - .01, z0 - .035), (2 * W_ + .02, .05, .10), 'wood'); r = Matrix.Rotation(-math.atan2(z1 - z0, y1 - y0), 3, 'X')
    for e in (-1, 1):
        g.box((u + e * (W_ - .02), (y0 + y1) / 2, (z0 + z1) / 2 - .045), (.05, tilt, .11), 'wood', r); g.box((u + e * .86, .05, 2.72), (.09, .09, .84), 'wood'); g.box((u + e * .86, .42, 2.80), (.08, .80, .08), 'wood')
        g.box((u + e * .86, .34, 2.56), (.07, .72, .07), 'wood', Matrix.Rotation(math.radians(40), 3, 'X'))
    g.box((u - 1.30, .05, 2.42), (.09, .03, .20), 'iron'); g.box((u - 1.30, .15, 2.50), (.03, .20, .03), 'iron'); g.box((u - 1.30, .24, 2.30), (.13, .13, .22), 'leaded'); g.box((u - 1.30, .24, 2.43), (.19, .19, .04), 'iron'); g.box((u - 1.30, .24, 2.18), (.15, .15, .03), 'iron')
    g.front = False; return g

def rest(g):
    """roof, gables and the wall to the yard"""
    GW_[0] = 'wall2'; R.seed(808); b = len(g.f); cyl = g.cyl; g.cyl = lambda a, c, r0, r1, m, n=14: cyl(*((q[0], q[1], q[2] - .08) for q in (a, c)), r0, r1, m, n) if m == ROOF else cyl(a, c, r0, r1, m, n)  # the ridge lies in its bed
    roof(g, LEN, TOP, DEEP, 3.3, ROOF, 1); del g.cyl
    for i in range(b, len(g.f)):  # the gables look away from the middle of the house
        if i in g.__dict__.get('sure', ()): continue
        q = [Vector(g.v[j]) for j in g.f[i]]; n = newell(q).normalized()
        if abs(n.y) > .95:
            c = -sum(p.y for p in q) / len(q); g.__dict__.setdefault('sure', set()).add(i); now = -n.y * (-1 if g.X.determinant() < 0 else 1)
            if now * (1 if c > Z0 + LEN / 2 else -1) < 0: g.f[i] = g.f[i][::-1]
    k = MB(); k.X = Matrix(((0, -1, 0, -(X + DEEP - .02)), (-1, 0, 0, -Z0), (0, 0, 1, 0), (0, 0, 0, 1))); k.front = True
    low = [(u, w, a + FLOOR, e + FLOOR) for u, w, a, e in BACK]; high = [(u, w, 4.12, 5.62) for u, w in OVER_BACK]; skin(k, low + high); stones(k, TOP, False)
    for u, w, a, e in low: frame_of(k, u, w, a, e)
    for u, w, a, e in high: window(k, u, a, w, e - a, False, False, SHUT); shutters(k, u, w, a, e, (.0, .1))
    return k

def build(): g = front(); k = rest(g); return [g.done('hf'), k.done('hb')]
def solid():
    """something that keeps sun and sky out while baking: the closed upper floor, and the rooms below, set back from the holes"""
    m = MB(); x = -(X + DEEP / 2); m.box(W(x, (UP + TOP) / 2 - .02, Z0 + LEN / 2), (DEEP - .7, LEN - .1, TOP - UP + .3), 'dark'); m.box(W(x, 1.5, Z0 + LEN / 2), (DEEP - 1.6, LEN - .3, 3.0), 'dark'); m.box(W(-X - .30, FLOOR + 1.05, Z0 + DOOR[0]), (.05, 1.0, 2.1), 'paint0'); m.box(W(x, .13, Z0 + LEN / 2), (DEEP - .5, LEN - .1, .3), 'dark'); return m.done('inside_home')
def eyes(): return [W(x, y, z) for z in range(-8, 50, 3) for x in (-6.2, -5.8, -2.5, 2.5, 6.2) for y in (.7, 1.7, 3.2)] + [W(x, y, z) for x in (-9, -14, -18, -22, -28) for z in (9, 14, 19, 21.4) for y in (.9, 1.7, 2.8)] + [W(-8.2, 1.9, Z0 + u) for u in (2.2, 4.8, 6.4, 9.7)] + [W(-15.6, 1.9, Z0 + u) for u in (3.8, 9.7)]
def dens(c, n): return (1.5 if c.z < 3.4 else .95) * (.5 if n.z < -.5 else 1) if c.x > -8.5 else .55 if c.z < 6.6 else .45

if __name__ == '__main__':
    import bpy
    bpy.ops.wm.open_mainfile(filepath=WORK + 'town.blend')
    kit.sc = bpy.context.scene; kit.O = bpy.data.objects;
    for k in list(MA):
        if bpy.data.materials.get(k): MA[k] = bpy.data.materials[k]
        else: del MA[k]
    if 'wood' not in MA: MA['wood'] = surf('wood', 'weathered_planks', 1.4, (.9, .72, .55), .4, .01)  # nobody used it before
    if 'homewall' not in MA: MA['homewall'] = surf('homewall', 'worn_plaster_wall', SIZE['wall3'][1], (1.62, 1.46, 1.20), .3)
    plain_photos()
    for n in ('home', 'inside_home', 'hf', 'hb'):
        if n in kit.O: bpy.data.objects.remove(kit.O[n])
    parts = build(); solid(); bpy.context.view_layer.update(); F = gather(parts); [bpy.data.objects.remove(o) for o in parts]
    other = []
    for o in kit.O:
        if o.type == 'MESH' and o.name not in ('home', 'inside_home', 'yard', 'fallen', 'gate', 'shut', 'inside_shut'): other += [([o.matrix_world @ o.data.vertices[i].co for i in p.vertices], '', None, 0) for p in o.data.polygons]
    f = tidy(F, eyes(), other); o = mesh('home', f); o['fine'] = pack(o, 1024, dens); o['pic'] = 1024; bpy.ops.wm.save_as_mainfile(filepath=WORK + 'town.blend', compress=False)
