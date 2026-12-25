"""The train on the bridge, day 2: two closed goods wagons with sliding doors, a flat wagon with the great cannon, a wagon of shells.

  python train.py OUT.blend|OUT.glb
Street frame of the bridge: x = metres along the bridge (a), y = -b (your walking side is +y of the train), z = 0 top of the deck.
Every wagon is one node, origin in its middle on the track; doors are nodes of their own that name their wagon in `parent`.
"""
import json, math, os, random, sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furnish import Furnish
from shell import Kit, scan_materials
from workshop import _bar

Y = -1.35                        # middle of the track
FL = 1.05                        # wagon floor
W = 1.10                         # half width of a body
TR = .72                         # half the gauge
OPEN = 1.92                      # how far a door slides
OFF = 6.                         # doors are built and lit six metres out, so that the wagon's inside has daylight and no shadow stays on its wall; pack.py puts them back shut
AT = dict(wagon_a=18, gun_wagon=32, wagon_c=46, wagon_d=60)
OUT_TINT = (1.06, .945, 1.01)
FOOT = 0
TABLE = {
    'boards': dict(film='wood', ph='weathered_brown_planks', rgb=(.25, .18, .13), mute=.45, tint=(.86, .84, .78)), 'inner': dict(film='wood', ph='weathered_brown_planks', rgb=(.3, .22, .15), mute=.35, tint=(2.1, 1.95, 1.65)),
    'frame': dict(film='wood', ph='old_planks_02', turn=1, rgb=(.15, .12, .09), mute=.3, tint=(.75, .72, .66)), 'floor': dict(film='wood', ph='old_planks_02', turn=1, rgb=(.25, .2, .15), tint=(.95, .85, .72)),
    'black': dict(film='metal', ph='metal_plate_02', rgb=(.05, .05, .05), mute=.7, tint=(.42, .43, .45)), 'worn': dict(film='metal', ph='metal_plate_02', rgb=(.12, .11, .1), mute=.85, tint=(.62, .64, .66)),
    'bright': dict(rgb=(.40, .39, .37), rough=.32, metal=1.), 'coal': dict(film='stone', ph='gravel_stones', rgb=(.02, .02, .022), tint=(.28, .28, .30)), 'steel': dict(rgb=(.30, .29, .275), rough=.4, metal=1.), 'roofing': dict(film='slab', ph='bitumen', tile=6., rgb=(.12, .12, .12), tint=(1.5, 1.48, 1.42)), 'gun': dict(film='metal', ph='green_metal_rust', rgb=(.08, .11, .07), mute=.4, tint=(.50, .52, .50)),
    'kite': dict(film='wood', ph='weathered_brown_planks', rgb=(.4, .08, .06), mute=.75, tint=(1.25, .34, .27)), 'white': dict(film='wood', ph='weathered_brown_planks', rgb=(.6, .58, .5), mute=.9, tint=(2.6, 2.5, 2.25)),
    'straw': dict(ph='thatch_roof_angled', tile=.8, rgb=(.42, .31, .15), mute=.55, tint=(3.0, 2.35, 1.3)), 'rope': dict(rgb=(.36, .27, .15), rough=.95), 'brass': dict(rgb=(.50, .33, .12), rough=.32, metal=1.), 'iron': dict(rgb=(.04, .04, .042), rough=.5), 'dial': dict(rgb=(.55, .53, .47), rough=.4), 'hole': dict(rgb=(.01, .01, .01)), 'col': dict(rgb=(.8, .1, .6)),
}


def spoked(k, n, c, r, mat='black', rim='steel', spokes=0, w=.13, seg=18):
    """a railway wheel, axle along y: disc (or spokes), tyre with its flange on the inner side"""
    x, y, z = c; s = 1 if y > Y else -1; i0, i1 = y - s * w / 2, y + s * w / 2
    k.cyl(n, (x, i0, z), (x, i1, z), r, rim, seg, caps=False); k.cyl(n, (x, i0 - s * .032, z), (x, i0, z), r + .028, rim, seg, caps=False) if not spokes else turn(k, n, (x, i0 - s * .032, z), (0, s, 0), [(0, r - .06), (0, r + .028), (.032, r + .028)], rim, seg)
    R = lambda q, yy: [(x + q * math.cos(math.tau * i / seg), yy, z + q * math.sin(math.tau * i / seg)) for i in range(seg)]
    if not spokes: q = R(r + .028, i0 - s * .032); k.face(n, q[::-1] if s < 0 else q, mat); q = R(r + .028, i0); k.face(n, q if s < 0 else q[::-1], rim)
    f = i1; rings = [(r, f), (r - .055, f), (r - .06, f - s * .035), (.13, f - s * .035), (.07, f + s * .035)]
    if spokes: rings = rings[:3]
    for (a, ya), (b, yb) in zip(rings, rings[1:]):
        A, B = R(a, ya), R(b, yb)
        for i in range(seg): j = (i + 1) % seg; q = [A[i], A[j], B[j], B[i]]; k.face(n, q if s < 0 else q[::-1], 'worn' if a == r else mat)
    if not spokes: q = R(.07, f + s * .035); k.face(n, q if s < 0 else q[::-1], mat); return
    ym = (i0 + i1) / 2
    A, B = R(r - .06, f - s * .035), R(r - .06, i0)
    for i in range(seg): j = (i + 1) % seg; q = [A[i], A[j], B[j], B[i]]; k.face(n, q if s < 0 else q[::-1], mat)
    for i in range(spokes): t = math.tau * i / spokes; _bar(k, n, (x + .1 * math.cos(t), ym, z + .1 * math.sin(t)), (x + (r - .055) * math.cos(t), ym, z + (r - .055) * math.sin(t)), .05, .075, mat)
    k.cyl(n, (x, ym - .1, z), (x, ym + .1, z), .15, mat, 14)


def bogie(k, n, cx):
    """two axles in an iron frame, leaf springs over grease boxes, brake blocks"""
    r = .42; z = .14 + r       # the rail top is .14 above the deck
    for x in (cx - .85, cx + .85):
        k.cyl(n, (x, Y - .9, z), (x, Y + .9, z), .06, 'black', 10)
        for s in (-1, 1): spoked(k, n, (x, Y + s * TR, z), r)
    for s in (-1, 1):
        y = Y + s * .93; a, b = sorted((y - .02, y + .02))
        k.box(n, cx - 1.25, cx + 1.25, a, b, z + .10, z + .24, 'black', grain='x'); k.box(n, cx - 1.25, cx + 1.25, *sorted((y, y + s * .06)), z + .225, z + .24, 'black', grain='x'); k.box(n, cx - 1.25, cx + 1.25, *sorted((y, y + s * .06)), z + .10, z + .115, 'black', grain='x')
        for x in (cx - .85, cx + .85):
            o = y + s * .06; k.box(n, x - .10, x + .10, *sorted((y + s * .0, o + s * .06)), z - .11, z + .10, 'worn'); k.box(n, x - .075, x + .075, *sorted((o + s * .06, o + s * .075)), z - .05, z + .06, 'black')
            for u in (-.15, .15): k.box(n, x + u - .02, x + u + .02, a, b, z - .16, z + .10, 'black', grain='z')
            k.box(n, x - .17, x + .17, a, b, z - .175, z - .15, 'black')
            for i in range(4): l = .36 - i * .08; k.box(n, x - l, x + l, *sorted((o - s * .03, o + s * .055)), z + .24 + .0225 * i, z + .2605 + .0225 * i, 'worn', skip='-z' if i else '')
            k.box(n, x - .035, x + .035, *sorted((o - s * .04, o + s * .065)), z + .235, z + .345, 'black')
            for u in (-1, 1): q = x + u * (r + .045); k.box(n, q - .03, q + .03, Y + s * TR - .06, Y + s * TR + .06, z - .14, z + .14, 'worn'); _bar(k, n, (q, Y + s * TR, z + .12), (q - u * .02, Y + s * TR, z + .36), .03, .03, 'black')
        k.box(n, cx - .12, cx + .12, *sorted((y - s * .02, y + s * .05)), z + .02, z + .34, 'black')
    k.box(n, cx - .16, cx + .16, Y - .92, Y + .92, z + .16, z + .33, 'black', grain='y')


def underframe(k, n, a0, a1, platform=True):
    """channel irons, buffers, screw coupling, truss rods, a hand brake on its platform at the near end"""
    x0 = a0 - (1.65 if platform else 0); x1 = a1; z0, z1 = FL - .30, FL - .05
    for s in (-1, 1):
        y = Y + s * (W - .06); k.box(n, x0, x1, *sorted((y, y - s * .012)), z0, z1, 'black', grain='x'); k.box(n, x0, x1, *sorted((y, y + s * .06)), z1 - .015, z1, 'black', grain='x'); k.box(n, x0, x1, *sorted((y, y + s * .06)), z0, z0 + .015, 'black', grain='x')
        for x in (a0 + 3.4, a1 - 3.4): k.box(n, x - .04, x + .04, *sorted((y - s * .15, y - s * .07)), z0 - .28, z0, 'black', grain='z')
        pts = [(a0 + 2.0, z0 + .02), (a0 + 3.4, z0 - .27), (a1 - 3.4, z0 - .27), (a1 - 2.0, z0 + .02)]
        for p, q in zip(pts, pts[1:]): k.cyl(n, (p[0], y - s * .11, p[1]), (q[0], y - s * .11, q[1]), .016, 'black', 6)
        k.box(n, a0, a1, *sorted((Y + s * W, Y + s * (W - .1))), z1, FL, 'frame', grain='x')
        for x in (a0 + 2.2, a1 - 2.2, a0 + 5.5): k.box(n, x - .03, x + .03, *sorted((y + s * .0, y + s * .055)), z0, z1, 'worn')
    k.box(n, x0, x1, Y - W + .12, Y + W - .12, z0 + .12, z0 + .14, 'frame', grain='x')
    for x, d in ((x0, -1), (x1, 1)):
        k.box(n, *sorted((x, x + d * .09)), Y - 1.15, Y + 1.15, z0 - .02, FL - .02, 'frame', grain='y'); k.box(n, *sorted((x + d * .09, x + d * .1)), Y - .32, Y + .32, z0, z1, 'worn')
        for s in (-1, 1):
            y = Y + s * .86; z = z0 + .13; L = .66 if d > 0 else .60
            for p, q, r, r1 in ((.09, .12, .15, .15), (.12, .36, .105, .075), (.36, L - .03, .05, .05)): k.cyl(n, (x + d * p, y, z), (x + d * q, y, z), r, 'black' if r > .06 else 'steel', 14, r1)
            k.cyl(n, (x + d * (L - .03), y, z), (x + d * L, y, z), .19, 'worn', 18, .175)
        k.box(n, *sorted((x + d * .1, x + d * .3)), Y - .03, Y + .03, z0 + .10, z0 + .16, 'worn'); _hook(k, n, (x + d * .3, Y, z0 + .13), d)
        if d > 0:                          # the screw coupling: two bars from this hook, the screw with its handle, a bow over the other wagon's hook
            u0, u1, zc = x + .40, x + 1.35 - .40, z0 + .10; um = (u0 + u1) / 2
            for s in (-1, 1): _bar(k, n, (u0, Y + s * .05, zc), (um - .07, Y + s * .05, zc - .07), .022, .03, 'worn'); _bar(k, n, (um + .07, Y + s * .05, zc - .07), (u1, Y + s * .05, zc), .022, .03, 'worn')
            for q, z in ((u0, zc), (um - .07, zc - .07), (um + .07, zc - .07), (u1, zc)): k.cyl(n, (q, Y - .075, z), (q, Y + .075, z), .022, 'worn', 6)
            k.cyl(n, (um - .09, Y, zc - .07), (um + .09, Y, zc - .07), .02, 'steel', 6, caps=False); k.cyl(n, (um, Y, zc - .07), (um, Y, zc - .27), .012, 'worn', 5); k.cyl(n, (um, Y, zc - .31), (um, Y, zc - .24), .028, 'worn', 6)
    for x in (a0 + 1.9, a1 - 1.9): bogie(k, n, x)
    if not platform: return
    # brake platform: boards, rail, steps both sides, the standard with its wheel
    k.box(n, x0, a0, Y - W, Y + W, FL - .05, FL, 'floor', grain='y')
    for s in (-1, 1):
        y = Y + s * (W - .05)
        for z in (.33, .68): k.box(n, x0 + .5, x0 + 1.05, *sorted((y, y + s * .24)), z, z + .035, 'floor', grain='x'); [k.box(n, x0 + u - .012, x0 + u + .012, *sorted((y, y + s * .03)), z, FL - .1, 'black', grain='z') for u in (.52, 1.03)]
        for u in (.03, .45, 1.10): k.cyl(n, (x0 + u, y, FL), (x0 + u, y, FL + 1.05), .018, 'black', 7)
        for h in (.55, 1.05): k.cyl(n, (x0 + .03, y, FL + h), (x0 + .45, y, FL + h), .018, 'black', 7)
        k.cyl(n, (x0 + 1.10, y, FL + 1.05), (a0, y, FL + 1.05), .018, 'black', 7); k.cyl(n, (a0 - .02, y, FL), (a0 - .02, y, FL + 1.05), .018, 'black', 7)
    for h in (.55, 1.05): k.cyl(n, (x0 + .03, Y - W + .05, FL + h), (x0 + .03, Y + W - .05, FL + h), .018, 'black', 7)
    bx = a0 - .35; k.cyl(n, (bx, Y - .45, FL), (bx, Y - .45, FL + 1.05), .028, 'black', 8); k.box(n, bx - .06, bx + .06, Y - .51, Y - .39, FL, FL + .1, 'worn')
    for i in range(14): t0, t1 = math.tau * i / 14, math.tau * (i + 1) / 14; q = lambda t: (bx + .19 * math.cos(t), Y - .45 + .19 * math.sin(t), FL + 1.08); k.cyl(n, q(t0), q(t1), .014, 'worn', 5, caps=False)
    for i in range(4): t = math.tau * i / 4; k.cyl(n, (bx, Y - .45, FL + 1.05), (bx + .19 * math.cos(t), Y - .45 + .19 * math.sin(t), FL + 1.08), .009, 'worn', 5)


def _hook(k, n, p, d):
    P = [(0, 0), (.09, .0), (.13, -.04), (.11, -.10), (.05, -.10)]
    for a, b in zip(P, P[1:]): k.cyl(n, (p[0] + d * a[0], p[1], p[2] + a[1]), (p[0] + d * b[0], p[1], p[2] + b[1]), .024, 'worn', 7)


def van(k, n, a0, door=True, no=''):
    """a closed goods wagon: boards between oak posts and iron straps, arched roof, a sliding door on the walking side"""
    a1 = a0 + 11; mid = a0 + 5.5; k.node(n, (mid, Y, 0), dict(use='ride', what='goods wagon')); underframe(k, n, a0, a1); H = FL + 2.15; dw = .95 if door else 0; T = .035
    k.slab(n, a0, a1, Y - W, Y + W, FL, 'floor', grain='y'); k.slab(n, a0, a1, Y - W, Y + W, FL - .05, 'floor', up=False, grain='y')
    arch = lambda y: H + .34 * (1 - (abs(y - Y) / (W + .09)) ** 2)
    hole = [(mid - dw, mid + dw, FL, FL + 1.98)] if door else []
    for s in (-1, 1):
        o, i = Y + s * (W - .06), Y + s * (W - .06 - T); c = sorted((o, i)); hs = hole if s > 0 else []
        k.wall(n, 'x', *c, a0, a1, FL, H, *(('inner', 'boards') if s > 0 else ('boards', 'inner')), hs, 'frame')
        xs = [a0 + .05, a0 + 1.4, a0 + 2.75, a0 + 4.1, mid - dw - .06, mid + dw + .06, a1 - 4.1, a1 - 2.75, a1 - 1.4, a1 - .05] if s > 0 and door else [a0 + .05 + i_ * 10.9 / 8 for i_ in range(9)]
        for x in xs: k.box(n, x - .05, x + .05, *sorted((o, o + s * .06)), FL - .05, H, 'frame', skip='-z', grain='z'); k.box(n, x - .055, x + .055, *sorted((o + s * .06, o + s * .066)), FL - .28, FL + .22, 'black', grain='z')
        for x in xs:                       # bolts through every post
            for z in (FL + .05, FL + .16, FL + 1.05, H - .12): k.box(n, x - .012, x + .012, *sorted((o + s * .058, o + s * .076)), z - .012, z + .012, 'worn', skip='-y' if s > 0 else '+y')
        prs = list(zip(xs, xs[1:]))
        for j, (p, q) in enumerate(prs):                 # iron braces, leaning toward the door
            if q - p > 1.6 or (s > 0 and door and p < mid < q) or (s > 0 and p < mid - dw - .75 < q): continue
            lo, hi = (p, q) if (p + q) / 2 < mid else (q, p); _strap(k, n, lo, hi, o + s * .006, FL + .06, H - .1, s)
        k.box(n, a0, a1, *sorted((o, o + s * .055)), H - .1, H, 'frame', grain='x'); k.box(n, a0, a1, *sorted((i, i - s * .03)), FL + 1.0, FL + 1.1, 'frame', grain='x') if s < 0 else None
        for x in xs[1:-1]:
            if not (s > 0 and door and mid - dw - .2 < x < mid + dw + .2): k.box(n, x - .04, x + .04, *sorted((i, i - s * .05)), FL, H, 'frame', skip='-z', grain='z')
    for x, d in ((a0, -1), (a1, 1)):       # ends, up into the arch
        ys = [Y - W + .06 + j * (2 * W - .12) / 8 for j in range(9)]
        for u, v in zip(ys, ys[1:]):
            q = [(x, u, FL), (x, v, FL), (x, v, arch(v)), (x, u, arch(u))]; k.face(n, q if d > 0 else q[::-1], 'boards', [(p[1], p[2]) for p in (q if d > 0 else q[::-1])]); xi = x - d * T; q = [(xi, p[1], p[2]) for p in q]; k.face(n, q[::-1] if d > 0 else q, 'inner', [(p[1], p[2]) for p in (q[::-1] if d > 0 else q)])
        for y in (Y - W + .1, Y - .42, Y + .42, Y + W - .1): k.box(n, *sorted((x, x + d * .07)), y - .05, y + .05, FL - .05, arch(y) - .04, 'frame', skip='-z', grain='z')
        k.box(n, *sorted((x, x + d * .05)), Y - W + .05, Y + W - .05, FL + 1.0, FL + 1.1, 'frame', grain='y')
    # roof: canvas on boards, seams across, two bucket vents
    ys = [Y + (W + .09) * (j / 5 - 1) for j in range(11)]; r0, r1 = a0 - .75, a1 + .08
    for u, v in zip(ys, ys[1:]):
        q = [(r0, u, arch(u) + .05), (r1, u, arch(u) + .05), (r1, v, arch(v) + .05), (r0, v, arch(v) + .05)]; k.face(n, q, 'roofing', [(p[1] + a0, p[0]) for p in q]); q = [(p[0], p[1], p[2] - .05) for p in q][::-1]; k.face(n, q, 'inner', [(p[0], p[1]) for p in q])
        for x, d in ((r0, -1), (r1, 1)): q = [(x, u, arch(u) - .03), (x, v, arch(v) - .03), (x, v, arch(v) + .055), (x, u, arch(u) + .055)]; k.face(n, q if d > 0 else q[::-1], 'frame', [(p[1], p[2]) for p in (q if d > 0 else q[::-1])])
    for s in (-1, 1): y = Y + s * (W + .09); k.box(n, r0, r1, *sorted((y - s * .02, y + s * .012)), H - .035, H + .058, 'frame', grain='x')
    for x in (a0 + 2.2, a0 + 4.4, a0 + 6.6, a0 + 8.8):
        k.box(n, x - .03, x + .03, Y - W, Y + W, H - .12, H - .04, 'frame', grain='y')
        for u, v in zip(ys, ys[1:]): q = [(x - .02, u, arch(u) + .058), (x + .02, u, arch(u) + .058), (x + .02, v, arch(v) + .058), (x - .02, v, arch(v) + .058)]; k.face(n, q, 'roofing')
    for x in (a0 + 3.3, a0 + 7.7): z = arch(Y) + .04; k.cyl(n, (x, Y, z), (x, Y, z + .14), .08, 'black', 12); k.cyl(n, (x, Y, z + .12), (x, Y, z + .20), .15, 'black', 12, .05)
    for s in (-1, 1): k.cyl(n, (r0 + .08, Y + s * (W - .04), FL), (r0 + .08, Y + s * (W - .04), arch(Y + s * W) + .02), .02, 'black', 7)
    y = Y + W - .06
    if door:
        # rail over the door, stop, step under it
        L = 2 * dw + .1; k.box(n, mid - dw - .15, mid + dw + 2.05, y + .075, y + .09, FL + 2.03, FL + 2.09, 'worn', grain='x'); [k.box(n, x - .03, x + .03, y, y + .075, FL + 2.0, FL + 2.1, 'worn') for x in (mid - dw - .1, mid, mid + dw, mid + dw + 1.0, mid + dw + 2.0)]
        k.box(n, mid - dw - .1, mid + dw + 2.0, y + .02, y + .14, FL - .045, FL - .015, 'worn', grain='x')
        k.box(n, mid - .45, mid + .45, y + .02, y + .30, .50, .535, 'floor', grain='x'); [k.box(n, mid + u - .015, mid + u + .015, y + .02, y + .05, .5, FL - .1, 'black', grain='z') for u in (-.42, .42)]
        k.cyl(n, (mid - dw - .02, y + .13, FL + .5), (mid - dw - .02, y + .13, FL + 1.1), .012, 'worn', 6); [k.cyl(n, (mid - dw - .02, y, z), (mid - dw - .02, y + .13, z), .012, 'worn', 6) for z in (FL + .5, FL + 1.1)]
        m = f'door_{n[-1]}'; k.node(m, (mid, y + .1 + OFF, FL), dict(use='open', joint='slide', axis=[1, 0, 0], closed=0, open=OPEN, parent=n, shift=[0, -OFF, 0], what='wagon door')); y += OFF; y0, y1 = y + .095, y + .125
        k.box(m, mid - dw - .04, mid + dw + .04, y0, y1, FL + .0, FL + 1.99, 'boards', grain='x')
        for x in (mid - dw - .0, mid + dw + .0): k.box(m, x - .06, x + .06, y1, y1 + .025, FL, FL + 1.99, 'frame', grain='z')
        for z in (FL, FL + .92, FL + 1.87): k.box(m, mid - dw + .06, mid + dw - .06, y1, y1 + .025, z, z + .12, 'frame', grain='x')
        for (xa, za), (xb, zb) in (((mid - dw + .08, FL + .14), (mid + dw - .08, FL + .90)), ((mid - dw + .08, FL + 1.06), (mid + dw - .08, FL + 1.85))): _strap(k, m, xa, xb, y1 + .004, za, zb, 1)
        for x in (mid - .7, mid + .7): k.box(m, x - .035, x + .035, y1 + .025, y1 + .033, FL + 1.75, FL + 2.12, 'black', grain='z'); k.cyl(m, (x, y - .0 + .07, FL + 2.13), (x, y1 + .034, FL + 2.13), .055, 'worn', 12)
        k.box(m, mid - dw - .1, mid - dw + .16, y1 + .025, y1 + .04, FL + .96, FL + 1.01, 'worn'); k.cyl(m, (mid - dw + .12, y1 + .04, FL + .985), (mid - dw + .12, y1 + .07, FL + .985), .02, 'worn', 8)
        k.cyl(m, (mid - dw + .22, y1 + .075, FL + .85), (mid - dw + .22, y1 + .075, FL + 1.15), .011, 'worn', 6); [k.cyl(m, (mid - dw + .22, y1, z), (mid - dw + .22, y1 + .075, z), .011, 'worn', 6) for z in (FL + .85, FL + 1.15)]
        y -= OFF
    kite(k, n, mid - dw - .75, y + .0015, FL + 1.35)


def _strap(k, n, xa, xb, y, za, zb, s):
    """a flat iron band laid slantwise on a side wall"""
    d = Vector((xb - xa, 0, zb - za)).normalized(); p = Vector((-d.z, 0, d.x)) * .032; A, B = Vector((xa, y, za)), Vector((xb, y, zb)); o = Vector((0, s * .008, 0)); q = [A - p, B - p, B + p, A + p]; q = [v + o for v in q]
    if (q[1] - q[0]).cross(q[2] - q[0]).y * s < 0: q = q[::-1]
    k.face(n, q, 'black', [((v - A).dot(d), (v - A).dot(p) * 30) for v in q])
    for i in range(4): a, b = q[i], q[(i + 1) % 4]; k.face(n, [a - o, b - o, b, a], 'black')


def kite(k, n, x, y, z, h=.34):
    """the small red kite, painted long ago: a diamond in four fields, a cross of bare wood, a tail with three bows"""
    P = lambda a, b: (x + a, y + .004, z + b); g = .008; f = lambda q: k.face(n, [P(*p) for p in q][::-1], 'kite', [(p[0] + .3, p[1] + .2) for p in q][::-1]); w = h * .62; t = h * .42
    f([(g, g), (w - g, g * .4), (g, t - g)]); f([(-g, t - g), (-w + g, g * .4), (-g, g)]); f([(-g, -g), (-w + g, -g * .4), (-g, -h * .8)]); f([(g, -h * .8), (w - g, -g * .4), (g, -g)])
    T = [(.0, -h * .82), (.03, -h * 1.0), (-.01, -h * 1.2), (.035, -h * 1.42), (.02, -h * 1.6)]
    for a, b in zip(T, T[1:]): f([(a[0] - .005, a[1]), (b[0] - .005, b[1]), (b[0] + .005, b[1]), (a[0] + .005, a[1])])
    for a in T[1:4]: f([(a[0], a[1]), (a[0] - .045, a[1] - .02), (a[0] - .04, a[1] + .022)]); f([(a[0], a[1]), (a[0] + .04, a[1] + .024), (a[0] + .045, a[1] - .018)])


def flat_gun(k, n, a0):
    """an open flat wagon with a great cannon: cradle on a ring, long built-up barrel, recoil cylinders, hand wheels, breech"""
    a1 = a0 + 11; mid = a0 + 5.5; k.node(n, (mid, Y, 0), dict(use='ride', what='the great cannon')); underframe(k, n, a0, a1)
    k.slab(n, a0, a1, Y - W, Y + W, FL, 'floor', grain='y'); k.slab(n, a0, a1, Y - W, Y + W, FL - .05, 'floor', up=False, grain='y')
    for s in (-1, 1): k.box(n, a0, a1, *sorted((Y + s * W, Y + s * (W - .04))), FL, FL + .06, 'black', grain='x'); [k.box(n, x - .04, x + .04, *sorted((Y + s * W, Y + s * (W + .05))), FL - .2, FL + .05, 'worn') for x in (a0 + 1.0, a0 + 3.5, a0 + 7.5, a0 + 10)]
    g = 'gun'; c = mid - .8; k.cyl(n, (c, Y, FL), (c, Y, FL + .10), .98, 'worn', 32); k.cyl(n, (c, Y, FL + .10), (c, Y, FL + .22), .86, 'gun', 32, .82)
    for i in range(16): t = math.tau * i / 16; k.cyl(n, (c + .92 * math.cos(t), Y + .92 * math.sin(t), FL + .09), (c + .92 * math.cos(t), Y + .92 * math.sin(t), FL + .13), .028, 'black', 6)
    zt = FL + 1.30; E = math.radians(4); D = Vector((math.cos(E), 0, math.sin(E))); O = Vector((c, Y, zt)); at = lambda u, y=0, z=0: O + D * u + Vector((-D.z * z, y, D.x * z))
    for s in (-1, 1):                      # the two cheeks of the mount
        y0, y1 = sorted((Y + s * .36, Y + s * .42)); prof = [(-.95, FL + .22), (.80, FL + .22), (.62, FL + .62), (.22, zt + .16), (-.22, zt + .16), (-.75, FL + .75)]
        for y, d in ((y0, -1), (y1, 1)): q = [(c + a, y, z) for a, z in prof]; k.face(n, q if d < 0 else q[::-1], 'gun')
        for (a, z), (b, w) in zip(prof, prof[1:] + prof[:1]): k.face(n, [(c + a, y0, z), (c + a, y1, z), (c + b, y1, w), (c + b, y0, w)][::-1], 'gun')
        k.cyl(n, (c, Y + s * .30, zt), (c, Y + s * .50, zt), .13, 'worn', 18); k.cyl(n, (c, Y + s * .5, zt), (c, Y + s * .52, zt), .07, 'black', 12)
        for a, z in prof[:2] + [(-.55, FL + .5), (.4, FL + .55)]: k.cyl(n, (c + a * .9, Y + s * .42, z + .07), (c + a * .9, Y + s * .435, z + .07), .02, 'worn', 6)
        # hand wheel
        hx, hy, hz = c - .55, Y + s * .62, FL + .82; k.cyl(n, (hx, Y + s * .42, hz), (hx, hy, hz), .018, 'worn', 8); q = lambda t: (hx + .2 * math.cos(t), hy, hz + .2 * math.sin(t))
        for i in range(18): k.cyl(n, q(math.tau * i / 18), q(math.tau * (i + 1) / 18), .013, 'worn', 6, caps=False)
        for i in range(5): k.cyl(n, (hx, hy, hz), q(math.tau * i / 5), .009, 'worn', 5)
    k.box(n, c - .7, c + .5, Y - .36, Y + .36, FL + .22, FL + .34, 'gun', grain='x')
    B = [(-1.75, .20), (-1.70, .235), (-1.25, .235), (-1.24, .27), (-.55, .27), (-.53, .25), (.55, .235), (.58, .205), (1.9, .185), (1.93, .165), (4.55, .115), (4.60, .135), (4.80, .135), (4.84, .12)]; N = 28
    for (u, r), (v, q) in zip(B, B[1:]): k.cyl(n, at(u), at(v), r, 'gun', N, q, caps=False)
    ring = lambda u, r: [at(u, r * math.cos(math.tau * i / N), r * math.sin(math.tau * i / N)) for i in range(N)]
    A, C, F = ring(4.84, .12), ring(4.84, .078), ring(4.2, .078)
    for i in range(N): j = (i + 1) % N; k.face(n, [A[i], A[j], C[j], C[i]], 'steel'); k.face(n, [C[i], C[j], F[j], F[i]], 'hole')
    k.face(n, F, 'hole'); k.face(n, ring(-1.75, .20)[::-1], 'worn')
    k.cyl(n, at(-1.84), at(-1.75), .14, 'steel', 20); k.box(n, *sorted((at(-1.9).x, at(-1.82).x)), Y - .05, Y + .26, at(-1.86).z - .03, at(-1.86).z + .03, 'steel'); k.cyl(n, at(-1.9, .26, -.05), at(-1.9, .26, .12), .02, 'steel', 8)
    for y in (-.13, .13): k.cyl(n, at(-1.0, y, .33), at(1.35, y, .33), .07, 'worn', 14); k.cyl(n, at(1.35, y, .33), at(1.75, y, .33), .035, 'steel', 10)
    for u in (-.95, .3, 1.3): k.box(n, at(u).x - .05, at(u).x + .05, Y - .22, Y + .22, at(u).z + .18, at(u, 0, .40).z, 'gun')
    k.cyl(n, at(-.1, 0, -.27), at(.0, 0, -.27), .05, 'worn', 10)
    k.cyl(n, (c + .55, Y, FL + .3), at(1.5, 0, -.2), .055, 'worn', 12)   # the elevating strut
    # chocks, chains, a box of tools
    for s in (-1, 1):
        for x0, x1 in ((c - .62, a0 + 1.2), (c + .62, a0 + 8.4)):          # from an eye bolt on the ring to an eye bolt in the floor
            p, q = Vector((x0, Y + s * .54, FL + .27)), Vector((x1, Y + s * (W - .10), FL + .07)); m = 14; [k.box(n, v.x - .035, v.x + .035, v.y - .035, v.y + .035, z0, v.z + .03, 'black', skip='-z') for v, z0 in ((p, FL + .2), (q, FL))]
            for i in range(m): u = p.lerp(q, i / m); v = p.lerp(q, (i + 1.06) / m); dr = lambda t: -.10 * 4 * t * (1 - t); u.z += dr(i / m); v.z += dr((i + 1.06) / m); _bar(k, n, u, v, .035 if i % 2 else .012, .012 if i % 2 else .035, 'worn')
    k.box(n, a0 + 8.9, a0 + 9.9, Y - .9, Y - .35, FL, FL + .42, 'frame', grain='x'); k.box(n, a0 + 8.87, a0 + 9.93, Y - .93, Y - .32, FL + .42, FL + .46, 'frame', grain='x'); [k.box(n, x, x + .05, Y - .94, Y - .31, FL + .05, FL + .465, 'black') for x in (a0 + 9.05, a0 + 9.7)]
    kite(k, n, a0 + 9.4, Y - .31, FL + .27, .16)


def cargo(k):
    """straw and a bench of planks for the men, shells for the last one"""
    r = random.Random(4)
    for n in ('wagon_a', 'wagon_c'):
        a = AT[n]; k.box(n, a + .3, a + 2.6, Y - W + .13, Y - W + .5, FL + .40, FL + .44, 'floor', grain='x'); [k.box(n, a + u, a + u + .05, Y - W + .16, Y - W + .47, FL, FL + .4, 'frame', grain='z') for u in (.4, 1.4, 2.45)]
        k.box(n, a + 10.0, a + 10.55, Y - .95, Y - .5, FL, FL + .5, 'inner', grain='x'); k.cyl(n, (a + 6.6, Y - .3, FL + 1.875), (a + 6.6, Y - .3, FL + 2.45), .005, 'iron', 6)
        def wisp(x, y, t, l, w, z, up):          # a flat handful of straw, the stalks run along it; two pieces so that it bends
            c_, s_ = math.cos(t), math.sin(t); P = lambda u, v, h: (min(a + 10.85, max(a + .15, x + u * c_ - v * s_)), min(Y + W - .11, max(Y - W + .11, y + u * s_ + v * c_)), FL + h); o = r.random()
            k.face(n, [P(-l / 2, -w * .28, z), P(0, -w / 2, z + up), P(0, w / 2, z + up), P(-l / 2, w * .28, z)], 'straw', [(o, 0), (o, l / 2), (o + w, l / 2), (o + w, 0)]); k.face(n, [P(0, -w / 2, z + up), P(l / 2, -w * .22, z), P(l / 2, w * .22, z), P(0, w / 2, z + up)], 'straw', [(o, l / 2), (o, l), (o + w, l), (o + w, l / 2)])
        for i in range(300): wisp(a + r.uniform(.3, 10.7), Y + r.uniform(-.95, .95), r.uniform(0, 3.14), r.uniform(.25, .6), r.uniform(.012, .055), .004 + i * .00007, r.uniform(.002, .02))
        for i in range(90): q, e = r.uniform(0, 6.28), r.random() ** .6; h = .24 * (1 - e * e); wisp(a + 8.7 + .75 * e * math.cos(q), Y + .35 + .5 * e * math.sin(q), r.uniform(0, 3.14), r.uniform(.4, .75), r.uniform(.05, .13), max(.01, h - .05), r.uniform(.02, .07))      # the heap they slept on


def turn(k, n, o, axis, prof, mat, seg=24):
    """a turned shape: prof = [(along, radius)] from point o along axis"""
    d = Vector(axis).normalized(); o = Vector(o); s = d.orthogonal().normalized(); t = d.cross(s); ring = lambda u, r: [o + d * u + (s * math.cos(math.tau * i / seg) + t * math.sin(math.tau * i / seg)) * r for i in range(seg)]
    v = 0
    for (u, r), (w, q) in zip(prof, prof[1:]):
        if min(r, q) < 1e-3 and abs(w - u) < .06 * max(r, q): k.face(n, ring(u, r) if q < r else ring(w, q)[::-1], mat); continue          # a flat end is one piece
        A, B = ring(u, max(r, 1e-4)), ring(w, max(q, 1e-4)); L = math.hypot(w - u, q - r); a = math.tau * max(r, q) / seg
        for i in range(seg): j = (i + 1) % seg; k.face(n, [A[i], A[j], B[j], B[i]] if min(r, q) > 1e-3 else [A[i], B[j], B[i]] if r < 1e-3 else [A[i], A[j], B[i]], mat, ([(v, i * a), (v, i * a + a), (v + L, i * a + a), (v + L, i * a)] if min(r, q) > 1e-3 else [(v, i * a), (v + L, i * a + a), (v + L, i * a)] if r < 1e-3 else [(v, i * a), (v, i * a + a), (v + L, i * a)]))
        v += L


def plate(k, n, prof, y0, y1, mat, edge=None):
    """a flat plate cut to a convex outline [(x, z)] counter-clockwise, between y0 < y1"""
    k.face(n, [(x, y0, z) for x, z in prof], mat); k.face(n, [(x, y1, z) for x, z in prof][::-1], mat)
    for (a, z), (b, w) in zip(prof, prof[1:] + prof[:1]): k.face(n, [(a, y0, z), (a, y1, z), (b, y1, w), (b, y0, w)], edge or mat)


def engine(k):
    """a six-coupled goods engine and its tender, about 1900: outside cylinders, round boiler with bands, open-backed cab; nose toward +x"""
    n = 'engine'; k.node(n, (84.2, Y, 0), dict(use='ride', what='engine')); r = .70; za = .14 + r; X = (82.45, 84.15, 85.85); zb = 2.28; rb = .64; RBZ = 1.50
    # frames, running board, buffer beam
    for s in (-1, 1):
        y = Y + s * .60; k.box(n, 80.75, 87.3, *sorted((y - .015, y + .015)), .62, 1.42, 'black', grain='x')
        a, b = sorted((Y + s * .62, Y + s * 1.14)); k.box(n, 81.0, 87.3, a, b, RBZ - .02, RBZ, 'black', grain='x'); k.box(n, 81.0, 87.3, *sorted((Y + s * 1.12, Y + s * 1.14)), RBZ - .12, RBZ - .02, 'gun', grain='x'); k.box(n, 81.0, 87.3, *sorted((Y + s * 1.139, Y + s * 1.145)), RBZ - .085, RBZ - .07, 'brass', grain='x')
        for x in (81.6, 83.3, 85.0, 86.6): k.box(n, x - .02, x + .02, *sorted((Y + s * .615, Y + s * 1.05)), RBZ - .16, RBZ - .02, 'black')
    k.box(n, 87.3, 87.38, Y - 1.2, Y + 1.2, .86, 1.36, 'black', grain='y'); k.box(n, 87.38, 87.386, Y - 1.14, Y + 1.14, .92, 1.30, 'worn', grain='y')
    for s in (-1, 1):
        y = Y + s * .86; z = 1.10; turn(k, n, (87.38, y, z), (1, 0, 0), [(0, .16), (.04, .16), (.05, .11), (.30, .085), (.30, .05), (.52, .05), (.52, .19), (.55, .185), (.565, .0)], 'worn', 16)
        k.box(n, 87.1, 87.16, *sorted((Y + s * .74, Y + s * .80)), .22, .9, 'black', grain='z')          # guard irons
        for i in range(5): k.cyl(n, (87.38, Y + s * (.1 + i * .24), .945), (87.40, Y + s * (.1 + i * .24), .945), .016, 'black', 6); k.cyl(n, (87.38, Y + s * (.1 + i * .24), 1.275), (87.40, Y + s * (.1 + i * .24), 1.275), .016, 'black', 6)
    k.box(n, 87.38, 87.56, Y - .03, Y + .03, 1.07, 1.13, 'worn'); _hook(k, n, (87.56, Y, 1.10), 1); k.cyl(n, (87.6, Y, 1.05), (87.72, Y, .72), .022, 'worn', 6)
    k.box(n, 80.75, 80.83, Y - 1.05, Y + 1.05, .9, 1.42, 'black', grain='y')
    # wheels, rods; a quarter turn between the two sides
    for s in (-1, 1):
        th = -.5 + (math.pi / 2 if s < 0 else 0); cr = .30; P = lambda x, out: (x + cr * math.cos(th), Y + s * out, za + cr * math.sin(th))
        for i, x in enumerate(X):
            spoked(k, n, (x, Y + s * TR, za), r, mat='gun', spokes=14, w=.13, seg=32); p = P(x, TR + .06); q = P(x, 1.035 if i == 1 else .97); k.cyl(n, p, q, .05, 'bright', 12)
            c = Vector((x, Y + s * (TR + .075), za)); _bar(k, n, c, P(x, TR + .075), .15, .05, 'gun')
            t0 = th + math.pi; R = lambda q_, t, o: (x + q_ * math.cos(t), Y + s * o, za + q_ * math.sin(t))         # the counterweight
            for j in range(6): a, b = t0 - .55 + j * 1.1 / 6, t0 - .55 + (j + 1) * 1.1 / 6; f = [R(r - .2, a, TR + .055), R(r - .2, b, TR + .055), R(r - .055, b, TR + .055), R(r - .055, a, TR + .055)]; k.face(n, f if s < 0 else f[::-1], 'gun')
            if i < 2:
                a, b = P(x, .925), P(X[i + 1], .925); _bar(k, n, a, b, .045, .085, 'bright')
            k.cyl(n, P(x, .895), P(x, .955), .095, 'bright', 16)
        k.box(n, 81.9, 86.4, *sorted((Y + s * .615, Y + s * .655)), za - .16, za + .12, 'black', grain='x')
        # cylinder with its valve chest, slide bars, crosshead, connecting rod
        cy = Y + s * .98; cz = za + .06; turn(k, n, (86.42, cy, cz), (1, 0, 0), [(0, .0), (.0, .25), (.05, .25), (.06, .22), (.60, .22), (.61, .25), (.66, .25), (.67, .12), (.72, .10), (.72, .0)], 'black', 20); k.box(n, 86.5, 87.0, *sorted((Y + s * .62, Y + s * 1.12)), cz + .2, RBZ - .02, 'black', grain='x')
        for i in range(8): t = math.tau * i / 8; k.cyl(n, (87.08, cy + .21 * math.cos(t), cz + .21 * math.sin(t)), (87.10, cy + .21 * math.cos(t), cz + .21 * math.sin(t)), .017, 'worn', 6)
        w = P(X[1], .98); dx = math.sqrt(1.75 ** 2 - (w[2] - cz) ** 2); hx = w[0] + dx + 0.0; hx = min(hx, 86.1)
        for z in (-.13, .13): k.box(n, 85.05, 86.44, *sorted((cy - .035, cy + .035)), cz + z - .02, cz + z + .02, 'bright', grain='x')
        k.box(n, 85.0, 85.06, *sorted((Y + s * .62, cy + s * .05)), cz - .18, RBZ - .02, 'black'); k.box(n, hx - .10, hx + .10, *sorted((cy - .06, cy + .06)), cz - .11, cz + .11, 'worn'); k.cyl(n, (hx + .10, cy, cz), (86.42, cy, cz), .035, 'bright', 10, caps=False); _bar(k, n, w, (hx, cy, cz), .05, .10, 'bright'); k.cyl(n, (w[0], Y + s * .945, w[2]), (w[0], Y + s * 1.02, w[2]), .11, 'bright', 16)
        # splashers over the wheels
        for x in X:
            m = 9; t_ = math.acos((RBZ - za) / (r + .06)); a0 = math.pi / 2 - t_; ts = [a0 + 2 * t_ * j / m for j in range(m + 1)]; q = [(x + (r + .06) * math.cos(t), za + (r + .06) * math.sin(t)) for t in ts]; plate(k, n, q, *sorted((Y + s * .64, Y + s * .84)), 'gun')
    for x in X: k.cyl(n, (x, Y - TR, za), (x, Y + TR, za), .08, 'black', 10)
    # boiler, bands, smokebox, firebox
    x0, x1, x2 = 81.62, 83.0, 86.1; turn(k, n, (x1, Y, zb), (1, 0, 0), [(0, rb), (x2 - x1, rb)], 'gun', 32)
    for x in (83.02, 83.9, 84.75, 85.6): turn(k, n, (x, Y, zb), (1, 0, 0), [(0, rb), (0, rb + .008), (.055, rb + .008), (.055, rb)], 'brass', 32)
    turn(k, n, (x2, Y, zb), (1, 0, 0), [(0, rb), (0, rb + .035), (.98, rb + .035), (.98, rb - .02), (1.0, rb - .06), (1.0, .50), (1.03, .49), (1.09, .28), (1.105, .0)], 'black', 32)
    for i in range(24): t = math.tau * i / 24; k.cyl(n, (x2 + 1.0, Y + (rb - .0) * math.cos(t) * .95, zb + (rb) * math.sin(t) * .95), (x2 + 1.012, Y + rb * math.cos(t) * .95, zb + rb * math.sin(t) * .95), .014, 'worn', 5)
    dz = x2 + 1.09; k.cyl(n, (dz, Y, zb), (dz + .08, Y, zb), .03, 'bright', 8)
    for t in (.6, 2.5): k.cyl(n, (dz + .06, Y, zb), (dz + .07, Y + .24 * math.cos(t), zb + .24 * math.sin(t)), .014, 'bright', 6)
    for z in (-.25, .25): k.box(n, x2 + 1.0, x2 + 1.075, Y - .62, Y + .1, zb + z - .025, zb + z + .025, 'worn', grain='y')
    k.box(n, x2 + .1, x2 + .9, Y - .52, Y + .52, 1.30, zb - .45, 'black')
    H = [(-.70, 1.36), (.70, 1.36), (.70, zb + .05)] + [(.70 * math.cos(t), zb + .05 + .70 * math.sin(t)) for t in [math.pi * i / 14 for i in range(1, 14)]] + [(-.70, zb + .05)]
    for i, (a, b) in enumerate(zip(H, H[1:] + H[:1])): k.face(n, [(x0, Y + a[0], a[1]), (x0, Y + b[0], b[1]), (x1, Y + b[0], b[1]), (x1, Y + a[0], a[1])], 'gun', [(0, i * .15), (0, i * .15 + math.dist(a, b)), (1.1, i * .15 + math.dist(a, b)), (1.1, i * .15)])
    k.face(n, [(x1, Y + a, z) for a, z in H], 'gun'); k.face(n, [(x0, Y + a, z) for a, z in H][::-1], 'black')
    # chimney with its lip, dome, valves, whistle, handrails, lamp
    turn(k, n, (x2 + .48, Y, zb + rb - .02), (0, 0, 1), [(0, .30), (.05, .24), (.12, .185), (.62, .165), (.66, .20), (.72, .215), (.76, .20), (.76, .145), (.3, .14)], 'black', 24); k.cyl(n, (x2 + .48, Y, zb + rb + .3), (x2 + .48, Y, zb + rb + .31), .14, 'hole', 16)
    turn(k, n, (84.45, Y, zb + rb - .03), (0, 0, 1), [(0, .36), (.05, .29), (.12, .26), (.36, .255), (.46, .21), (.52, .12), (.54, .0)], 'brass', 26)
    k.box(n, 82.25, 82.65, Y - .14, Y + .14, zb + .72, zb + .80, 'worn')
    for y in (-.07, .07): turn(k, n, (82.45, Y + y, zb + .8), (0, 0, 1), [(0, .055), (.16, .05), (.17, .06), (.22, .055), (.22, .0)], 'brass', 12)
    turn(k, n, (82.08, Y + .25, zb + .68), (0, 0, 1), [(0, .02), (.14, .02), (.15, .04), (.17, .04), (.18, .032), (.30, .032), (.33, .0)], 'brass', 12); k.cyl(n, (82.08, Y + .25, zb + .88), (81.85, Y + .3, zb + .84), .006, 'worn', 5)
    k.cyl(n, (82.08, Y + .25, zb + .9), (81.5, Y + .42, zb + .72), .009, 'rope', 6)       # the whistle's lever is tied down
    for s in (-1, 1):
        y, z = Y + s * (rb + .07) * math.cos(.5), zb + (rb + .07) * math.sin(.5); k.cyl(n, (81.95, y, z), (87.0, y, z), .014, 'bright', 8)
        for x in (82.4, 83.6, 84.8, 86.0, 86.9): k.cyl(n, (x, y, z), (x, Y + s * rb * math.cos(.5) * .98, zb + rb * math.sin(.5) * .98), .011, 'bright', 6)
        k.cyl(n, (83.1, Y + s * .70, zb - .28), (85.9, Y + s * .70, zb - .28), .022, 'worn', 8); k.cyl(n, (85.9, Y + s * .70, zb - .28), (86.3, Y + s * .62, zb - .34), .022, 'worn', 8)
        k.box(n, 83.05, 83.65, *sorted((Y + s * .82, Y + s * 1.10)), RBZ, RBZ + .34, 'black', grain='x') if s < 0 else turn(k, n, (83.2, Y + .98, RBZ), (0, 0, 1), [(0, .12), (.35, .12), (.36, .14), (.40, .14), (.41, .11), (.74, .11), (.77, .0)], 'worn', 14)
    lx = 87.12; k.box(n, lx - .02, lx + .2, Y - .02, Y + .02, zb + rb - .02, zb + rb + .02, 'worn'); k.box(n, lx + .0, lx + .2, Y - .09, Y + .09, zb + rb + .02, zb + rb + .24, 'black'); turn(k, n, (lx + .2, Y, zb + rb + .13), (1, 0, 0), [(0, .08), (.04, .08), (.04, .068), (.045, .0)], 'brass', 16); turn(k, n, (lx + .1, Y, zb + rb + .24), (0, 0, 1), [(0, .07), (.05, .045), (.07, .045), (.08, .0)], 'black', 10)
    # cab: spectacle plate, sides with a cut-out, roof; regulator, brake, gauges, fire door
    cx0, cx1 = 80.85, 81.9; zc = 3.35; rf = lambda y: zc + .20 * (1 - ((y - Y) / 1.18) ** 2); ys = [Y - 1.10 + 2.20 * j / 10 for j in range(11)]
    for u, v in zip(ys, ys[1:]):
        for x, d in ((cx1 + .012, 1), (cx1 - .012, -1)): lo = RBZ; q = [(x, u, lo), (x, v, lo), (x, v, rf(v)), (x, u, rf(u))]; k.face(n, q if d > 0 else q[::-1], 'gun')
    for s in (-1, 1):
        turn(k, n, (cx1 + .014, Y + s * .82, 2.82), (1, 0, 0), [(0, .17), (.03, .17), (.03, .135), (.0, .135)], 'brass', 20); turn(k, n, (cx1 + .015, Y + s * .82, 2.82), (1, 0, 0), [(0, .135), (.001, .0)], 'hole', 20)
        turn(k, n, (cx1 - .014, Y + s * .82, 2.82), (-1, 0, 0), [(0, .17), (.02, .17), (.02, .135), (.0, .135)], 'brass', 20); turn(k, n, (cx1 - .015, Y + s * .82, 2.82), (-1, 0, 0), [(0, .135), (.001, .0)], 'hole', 20)
        a, b = sorted((Y + s * 1.10, Y + s * 1.085))
        k.box(n, cx0 + .35, cx1, a, b, RBZ - .02, 2.45, 'gun', grain='x'); k.box(n, cx0 + .95, cx1, a, b, 2.45, 3.40, 'gun', grain='z'); k.box(n, cx0 + .33, cx0 + .95, *sorted((Y + s * 1.12, Y + s * 1.07)), 2.45, 2.48, 'brass', grain='x')
        k.cyl(n, (cx0 + .33, Y + s * 1.09, 1.5), (cx0 + .33, Y + s * 1.09, zc + .05), .018, 'bright', 8); k.cyl(n, (cx0 + .05, Y + s * 1.05, 1.45), (cx0 + .05, Y + s * 1.05, zc + .05), .02, 'black', 8)
        for z in (.45, .82, 1.18): k.box(n, cx0 + .02, cx0 + .34, *sorted((Y + s * .95, Y + s * 1.16)), z, z + .025, 'worn', grain='x')
        for x in (cx0 + .02, cx0 + .33): k.box(n, x - .01, x + .01, *sorted((Y + s * .95, Y + s * .97)), .45, 1.45, 'black', grain='z')
    r0, r1 = cx0 - .25, cx1 + .15; yy = [Y - 1.2 + 2.4 * j / 12 for j in range(13)]
    for s in (-1, 1): y = Y + s * 1.2; k.box(n, r0, r1, *sorted((y - s * .004, y + s * .02)), rf(y) - .032, rf(y) + .027, 'black', grain='x')
    for u, v in zip(yy, yy[1:]):
        q = [(r0, u, rf(u) + .02), (r1, u, rf(u) + .02), (r1, v, rf(v) + .02), (r0, v, rf(v) + .02)]; k.face(n, q, 'black', [(p[1], p[0]) for p in q]); q = [(p[0], p[1], p[2] - .03) for p in q][::-1]; k.face(n, q, 'inner', [(p[1], p[0]) for p in q])
        for x, d in ((r0, -1), (r1, 1)): q = [(x, u, rf(u) - .03), (x, v, rf(v) - .03), (x, v, rf(v) + .025), (x, u, rf(u) + .025)]; k.face(n, q if d > 0 else q[::-1], 'black')
    k.slab(n, 80.72, cx1, Y - 1.08, Y + 1.08, RBZ, 'floor', grain='y'); k.slab(n, 80.72, cx1, Y - 1.08, Y + 1.08, RBZ - .05, 'black', up=False)
    bx = x0 - .001; turn(k, n, (bx, Y, 1.95), (-1, 0, 0), [(0, .24), (.04, .24), (.04, .20), (.045, .0)], 'worn', 20); k.box(n, bx - .07, bx - .03, Y - .26, Y + .12, 1.93, 1.97, 'bright')
    k.cyl(n, (bx, Y, 2.62), (bx - .10, Y, 2.62), .05, 'brass', 12); _bar(k, n, (bx - .09, Y - .05, 2.58), (bx - .09, Y + .42, 2.78), .03, .05, 'bright')
    for y, z, q in ((-.35, 2.72, .10), (.0, 2.90, .11), (.38, 2.55, .07)): turn(k, n, (bx, Y + y, z), (-1, 0, 0), [(0, q), (.05, q), (.05, q - .015), (.04, q - .015)], 'brass', 18); turn(k, n, (bx - .04, Y + y, z), (-1, 0, 0), [(0, q - .01), (.001, 0)], 'dial', 18); _bar(k, n, (bx - .045, Y + y, z), (bx - .045, Y + y + q * .5, z + q * .4), .004, .01, 'black')
    for y in (-.22, .22): k.cyl(n, (bx - .05, Y + y, 2.25), (bx - .05, Y + y, 2.52), .014, 'brass', 8); [k.cyl(n, (bx, Y + y, z), (bx - .09, Y + y, z), .016, 'brass', 8) for z in (2.25, 2.52)]
    for y, z0, z1 in ((-.5, 1.6, 2.6), (.52, 1.7, 2.75)): k.cyl(n, (bx - .03, Y + y, z0), (bx - .03, Y + y, z1), .018, 'brass', 8)
    k.box(n, bx - .6, bx - .1, Y + .62, Y + 1.05, RBZ, RBZ + .55, 'floor', grain='x')
    # ---- tender: six wheels, a water tank with a coal space
    n = 'tender'; t0, t1 = 74.7, 80.45; k.node(n, ((t0 + t1) / 2, Y, 0), dict(use='ride', what='tender')); rw = .52; zw = .14 + rw
    for x in (75.75, 77.55, 79.35):
        k.cyl(n, (x, Y - 1.0, zw), (x, Y + 1.0, zw), .065, 'black', 10)
        for s in (-1, 1):
            spoked(k, n, (x, Y + s * TR, zw), rw, mat='gun', spokes=10, seg=26); o = Y + s * 1.0; k.box(n, x - .11, x + .11, *sorted((o - s * .05, o + s * .07)), zw - .12, zw + .12, 'worn'); k.box(n, x - .08, x + .08, *sorted((o + s * .07, o + s * .085)), zw - .05, zw + .07, 'black')
            for i in range(6): l = .42 - i * .065; k.box(n, x - l, x + l, *sorted((o - s * .03, o + s * .055)), zw + .44 - .018 * i, zw + .456 - .018 * i, 'worn')
            k.cyl(n, (x, o + s * .01, zw + .12), (x, o + s * .01, zw + .35), .025, 'black', 8); [k.cyl(n, (x + u, o + s * .01, zw + .45), (x + u * 1.02, o + s * .01, zw + .62), .014, 'black', 6) for u in (-.41, .41)]
    for s in (-1, 1):
        a, b = sorted((Y + s * .94, Y + s * .97)); k.box(n, t0, t1, a, b, zw + .16, 1.28, 'black', grain='x')
        for x in (75.75, 77.55, 79.35): k.box(n, x - .19, x + .19, a, b, zw - .2, zw + .17, 'black')
        k.box(n, t0, t1, *sorted((Y + s * .6, Y + s * 1.13)), 1.28, 1.31, 'black', grain='x')
        for z in (.45, .85): k.box(n, t1 - .42, t1 - .06, *sorted((Y + s * .95, Y + s * 1.16)), z, z + .025, 'worn'); [k.box(n, t1 - u, t1 - u + .02, *sorted((Y + s * .95, Y + s * .97)), z, 1.28, 'black') for u in (.42, .08)]
        k.cyl(n, (t1 - .05, Y + s * 1.08, 1.31), (t1 - .05, Y + s * 1.08, 2.55), .018, 'bright', 8); k.cyl(n, (t1 - .05, Y + s * 1.08, 2.53), (t1 - .05, Y + s * 1.08, 2.58), .032, 'bright', 8)
    k.slab(n, t0, t1, Y - 1.13, Y + 1.13, 1.31, 'black'); k.slab(n, t0, t1, Y - .94, Y + .94, 1.24, 'black', up=False); k.slab(n, t1 - .75, t1 + .24, Y - 1.05, Y + 1.05, 1.485, 'floor', grain='y'); k.box(n, t1 - .75, t1, Y - 1.05, Y + 1.05, 1.31, 1.48, 'floor', grain='y')
    k.box(n, t0 - .08, t0, Y - 1.18, Y + 1.18, .86, 1.36, 'black', grain='y')
    for s in (-1, 1): turn(k, n, (t0 - .08, Y + s * .86, 1.10 - .22 + .0), (-1, 0, 0), [(0, .16), (.04, .16), (.05, .11), (.30, .085), (.30, .05), (.55, .05), (.55, .19), (.58, .185), (.595, .0)], 'worn', 16)
    k.box(n, t0 - .26, t0 - .08, Y - .03, Y + .03, .85, .91, 'worn'); _hook(k, n, (t0 - .26, Y, .88), -1)
    h = 2.42; q0, q1 = t0 + .12, t1 - .75
    for s in (-1, 1): a, b = Y + s * 1.05, Y + s * 1.03; k.box(n, q0, q1, *sorted((a, b)), 1.31, h, 'gun', grain='x'); _flare(k, n, q0, q1, a, s, h); [k.box(n, q0 + .05, q1 - .05, *sorted((a, a + s * .005)), z, z + .012, 'brass', grain='x') for z in (1.42, h - .1)]; [k.box(n, x, x + .012, *sorted((a, a + s * .005)), 1.42, h - .09, 'brass', grain='z') for x in (q0 + .05, q1 - .062)]
    k.box(n, q0, q0 + .02, Y - 1.03, Y + 1.03, 1.31, h, 'gun', grain='y'); k.box(n, q1 - .02, q1, Y - 1.03, Y + 1.03, 1.31, h - .35, 'inner', grain='y'); k.slab(n, q0, q0 + 1.4, Y - 1.03, Y + 1.03, h - .12, 'black')
    turn(k, n, (q0 + .6, Y, h - .12), (0, 0, 1), [(0, .28), (.14, .28), (.15, .30), (.18, .30), (.19, .0)], 'black', 20); k.cyl(n, (q0 + .28, Y, h + .04), (q0 + .92, Y, h + .04), .014, 'worn', 6)
    for x in (q0 + .02,):
        for y in (-.3, .3): k.cyl(n, (x - .06, Y + y, 1.31), (x - .06, Y + y, h + .1), .014, 'worn', 6)
        for i in range(5): z = 1.45 + i * .22; k.cyl(n, (x - .06, Y - .3, z), (x - .06, Y + .3, z), .011, 'worn', 6)
    r = random.Random(3); nx, ny = 18, 10; A0, A1 = q0 + 1.4, q1 - .02; G = [[(A0 + (A1 - A0) * i / nx, Y - 1.03 + 2.06 * j / ny, h - .30 + .42 * math.sin(math.pi * min(1, .15 + j / ny * .85)) * (1 - (i / nx) ** 3 * .8) + r.uniform(-.05, .05)) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny): a, b, c, d = G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]; k.face(n, [a, b, c], 'coal'); k.face(n, [a, c, d], 'coal')
    k.box(n, A0 - .02, A0, Y - 1.03, Y + 1.03, h - .12, h + .16, 'floor', grain='y')


def _flare(k, n, x0, x1, y, s, z):
    """the tank's sides lean outward at the top, round the coal"""
    P = [(0, 0), (.03, .08), (.09, .17), (.12, .22)]
    for (a, b), (c, d) in zip(P, P[1:]):
        q = [(x0, y + s * a, z + b), (x1, y + s * a, z + b), (x1, y + s * c, z + d), (x0, y + s * c, z + d)]; k.face(n, q if s < 0 else q[::-1], 'gun'); q = [(p[0], p[1] - s * .015, p[2]) for p in q]; k.face(n, q[::-1] if s < 0 else q, 'gun')
    k.box(n, x0, x1, *sorted((y + s * .10, y + s * .135)), z + .21, z + .235, 'worn', grain='x')


def solid(k):
    """plain boxes that stop feet and camera; each moves with its wagon. The closed doors are boxes of their own, so an open one lets you in"""
    w = W; t = .08; H = FL + 2.15
    for n in ('wagon_a', 'wagon_c', 'wagon_d'):
        a, b = AT[n], AT[n] + 11; mid = a + 5.5; k.col(n, a, b, Y - w, Y + w, .3, FL); k.col(n, a, b, Y - w, Y + w, H, H + .5); k.col(n, a, b, Y - w, Y - w + t, FL, H); k.col(n, a, a + t, Y - w, Y + w, FL, H); k.col(n, b - t, b, Y - w, Y + w, FL, H)
        if n == 'wagon_d': k.col(n, a, b, Y + w - t, Y + w, FL, H)
        else: k.col(n, a, mid - .95, Y + w - t, Y + w, FL, H); k.col(n, mid + .95, b, Y + w - t, Y + w, FL, H); k.col(f'door_{n[-1]}', mid - 1, mid + 1, Y + w, Y + w + .09, FL, FL + 2)
    a = AT['gun_wagon']; c = a + 5.5; k.col('gun_wagon', a, a + 11, Y - w, Y + w, .3, FL); k.col('gun_wagon', c - .8, c + .8, Y - .7, Y + .7, FL, FL + 2.1)
    k.col('tender', 74, 80.2, Y - 1.1, Y + 1.1, .3, 1.48); k.col('tender', 74, 78.4, Y - 1.1, Y + 1.1, 1.48, 2.9)
    k.col('engine', 80.8, 87.9, Y - 1.15, Y + 1.15, .3, 1.48); k.col('engine', 81.6, 87.4, Y - .8, Y + .8, 1.48, 3.0)
    for s in (-1, 1): k.col('engine', 81.2, 81.95, *sorted((Y + s * 1.05, Y + s * 1.12)), 1.48, 2.45)


def build():
    k = Kit(); cyl = k.cyl
    def slim(n, p, q, r, mat, seg=12, *v, **w):          # bolts and rods need few sides: the whole train must stay light for a phone
        return cyl(n, p, q, r, mat, min(seg, 4 if r <= .0145 else 5 if r <= .03 else 8 if r <= .062 else 12 if r <= .12 else seg), *v, **w)
    k.cyl = slim; k.round = dict(frame=.007, floor=.006); van(k, 'wagon_a', AT['wagon_a']); flat_gun(k, 'gun_wagon', AT['gun_wagon']); van(k, 'wagon_c', AT['wagon_c']); van(k, 'wagon_d', AT['wagon_d'], door=False); cargo(k); engine(k); solid(k); return k


if __name__ == '__main__':
    out = sys.argv[1]; bpy.ops.wm.read_factory_settings(use_empty=True); k = build(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE); root, made = k.build(mat); root.name = 'train'
    f = Furnish(os.environ.get('PH', '/tmp/w5/ph'), os.environ.get('SACKS', ''), root, k)
    for a, at, turn_, tris, sc_, own in (('Lantern_01', (AT['wagon_a'] + 6.6, Y - .3, FL + 1.55), 20, 1400, 1.1, 'wagon_a'), ('wooden_crate_01', (AT['wagon_a'] + 10.2, Y + .55, FL), 12, 800, 1, 'wagon_a'), ('wooden_bucket_01', (AT['wagon_a'] + 2.9, Y - .7, FL), 0, 900, .85, 'wagon_a'),
                                         ('Lantern_01', (AT['wagon_c'] + 6.6, Y - .3, FL + 1.55), 80, 1400, 1.1, 'wagon_c'), ('wooden_bucket_01', (AT['wagon_c'] + 10.2, Y + .6, FL), 40, 900, .85, 'wagon_c'), ('wooden_bucket_02', (80.15, Y - .72, 1.485), 0, 900, .8, 'tender')):
        o = f.put(a, at, turn_, 'outside', tris, sc_, name=f'thing_{own}'); o['tw_part'] = 1; o['tw'] = json.dumps(dict(parent=own))
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; print('TRIS', sum(tri.values()), tri); sc = bpy.context.scene
    sc['tw_lamps'] = json.dumps([q for n in ('wagon_a', 'wagon_c') for q in ([AT[n] + 6.6, Y - .1, FL + 1.62, 45, .05], [AT[n] + 5.5, Y + .3, FL + 1.3, 26, .35], [AT[n] + 1.8, Y, FL + 1.5, 12, .3])]); sc['tw_black'] = .015; sc['tw_movers'] = json.dumps({n: 'outside' for n in tri}); sc['tw_blocks'] = json.dumps([[-20, 110, -3.7, 3.7, -1, 0, .34, .31, .27], [-20, 110, -3.9, -3.7, -1, .95, .4, .36, .3], [-20, 110, 3.7, 3.9, -1, .95, .4, .36, .3]])
    if out.endswith('.glb'): bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_yup=True)
    else: bpy.ops.wm.save_as_mainfile(filepath=out)
