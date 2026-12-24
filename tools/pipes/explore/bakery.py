"""Bram's bakery, whole building in and out: street door > shop > bakehouse > lane, stairs to Bram's room, flour loft and roof.

  python bakery.py OUT.glb [grey]
Blender metres: x -3.5..3.5 along the street, y 0 (street front) .. 10 (lane), z up, 0 = pavement.
"""
import json, math, os, sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shell import Kit, scan_materials

F0, F1, F2 = .15, 3.25, 6.15          # finished floors: shop, first floor, roof terrace (one 0.15 step up from the pavement)
X, E = 3.5, .3                        # half width, outside wall
XI = X - E                            # inside face
CW0, CW1 = 3.9, 4.04                  # cross wall
YB = 9.7                              # inside face of the lane wall
GO = .24                              # stair going
SX0, SX1 = -XI, -2.2                  # stairs stand against the west wall
SY = 8.8                              # foot of both flights
DX = 2.4                              # the shortcut's line: street door, arch and lane door

TABLE = {
    'render': dict(ph='worn_plaster_wall', tile=3.6, rgb=(.6, .52, .4), tint=(1.1, 1.0, .84)), 'stone': dict(ph='large_sandstone_blocks', rgb=(.5, .43, .33)),
    'plaster': dict(ph='painted_plaster_wall', rgb=(.62, .56, .46), tint=(.86, .78, .64)), 'limewash': dict(ph='white_rough_plaster', rgb=(.66, .63, .57), tint=(.9, .86, .78)),
    'ceiling': dict(ph='white_plaster_02', rgb=(.62, .6, .56), tint=(.86, .84, .79)), 'boards': dict(ph='plank_flooring', rgb=(.3, .2, .13)),
    'flags': dict(ph='slate_floor', rgb=(.3, .3, .29)), 'paint': dict(ph='white_planks_clean', rgb=(.2, .27, .24), tint=(.26, .36, .32)),
    'cream': dict(ph='white_planks_clean', rgb=(.6, .56, .47), tint=(.8, .75, .62)), 'oak': dict(ph='dark_wood', rgb=(.2, .12, .07)),
    'pine': dict(ph='old_planks_02', rgb=(.36, .25, .15)), 'tiles': dict(ph='clay_roof_tiles_02', tile=2.4, rgb=(.34, .17, .1)),
    'lead': dict(ph='concrete_floor_worn_001', rgb=(.25, .26, .27), tint=(.6, .62, .64)), 'ovenbrick': dict(ph='brick_wall_08', rgb=(.38, .22, .16)),
    'iron': dict(rgb=(.035, .035, .038), rough=.5, metal=.7), 'brass': dict(rgb=(.55, .38, .14), rough=.32, metal=1.), 'glass': dict(rgb=(.8, .88, .88), rough=.05, alpha=.14),
    'soot': dict(rgb=(.012, .011, .01), rough=.95), 'rope': dict(rgb=(.36, .27, .15), rough=.95), 'col': dict(rgb=(.8, .1, .6)),
}


def leaf(k, name, hinge, w, h, tw, mat, side=1, swing=1, glazed=False, t=.045, frame='x'):
    """a framed door leaf; hinge = (x, y, z) of its lower hinge corner, `side` +1: leaf runs toward +x"""
    hx, hy, hz = hinge; k.node(name, hinge, dict(use='open', joint='hinge', axis=[0, 1, 0], closed_deg=0, open_deg=95 * swing, width=w, height=h, **tw))
    B = lambda a, b, z0, z1, y0=-t / 2, y1=t / 2, m=mat, g='z': k.box(name, *(sorted((hx + side * a, hx + side * b))), hy + y0, hy + y1, hz + z0, hz + z1, m, grain=g) if frame == 'x' else k.box(name, hx + y0, hx + y1, *(sorted((hy + side * a, hy + side * b))), hz + z0, hz + z1, m, grain=g)
    s = .11; mid = 1.0
    B(0, s, .01, h); B(w - s, w, .01, h); B(s, w - s, .01, .22, g=frame); B(s, w - s, h - .12, h, g=frame); B(s, w - s, mid - .08, mid + .08, g=frame)
    B(s, w - s, .22, mid - .08, -.012, .012)
    for a in (.33, .5, .67): B(w * a - .004, w * a + .004, .22, mid - .08, -.016, .016)
    if glazed:
        B(s, w - s, mid + .08, h - .12, -.003, .003, 'glass'); B(w / 2 - .012, w / 2 + .012, mid + .08, h - .12, -.015, .015); B(s, w - s, (mid + h) / 2 - .01, (mid + h) / 2 + .014, -.015, .015, g=frame)
    else:
        B(s, w - s, mid + .08, h - .12, -.012, .012)
        for a in (.33, .5, .67): B(w * a - .004, w * a + .004, mid + .08, h - .12, -.016, .016)
    for z in (.25, h - .3): B(-.012, .3, z, z + .035, -t / 2 - .006, t / 2 + .006, 'iron')
    B(w - .1, w - .04, .97, 1.13, -t / 2 - .004, t / 2 + .004, 'iron')
    for d in (-1, 1):
        q = lambda a, o: (hx + side * a, hy + d * o, hz + 1.04) if frame == 'x' else (hx + d * o, hy + side * a, hz + 1.04)
        k.cyl(name, q(w - .07, t / 2), q(w - .07, t / 2 + .045), .009, 'brass', 6); k.cyl(name, q(w - .07, t / 2 + .035), q(w - .07, t / 2 + .06), .026, 'brass', 10)


def sash(k, node, axis, c, a0, a1, z0, z1, mat='cream', panes=(2, 2), depth=.05):
    """window joinery in the opening's plane, one draw with its wall"""
    B = lambda a, b, lo, hi, d0=-depth / 2, d1=depth / 2, m=mat, g=None: k.box(node, *((a, b, c + d0, c + d1) if axis == 'x' else (c + d0, c + d1, a, b)), lo, hi, m, grain=g or 'z')
    f = .055; B(a0, a0 + f, z0, z1); B(a1 - f, a1, z0, z1); B(a0 + f, a1 - f, z0, z0 + f, g=axis); B(a0 + f, a1 - f, z1 - f, z1, g=axis); zm = (z0 + z1) / 2; B(a0 + f, a1 - f, zm - .022, zm + .022, g=axis)
    for i in range(1, panes[0]): x = a0 + (a1 - a0) * i / panes[0]; B(x - .011, x + .011, z0 + f, z1 - f, -.016, .016)
    for lo, hi in ((z0 + f, zm - .022), (zm + .022, z1 - f)):
        for j in range(1, panes[1]): z = lo + (hi - lo) * j / panes[1]; B(a0 + f, a1 - f, z - .01, z + .01, -.016, .016, g=axis)
    g = 'glass_' + node; vs = [(a0 + f, c, z0 + f), (a1 - f, c, z0 + f), (a1 - f, c, z1 - f), (a0 + f, c, z1 - f)] if axis == 'x' else [(c, a0 + f, z0 + f), (c, a1 - f, z0 + f), (c, a1 - f, z1 - f), (c, a0 + f, z1 - f)]
    k.face(g, vs, 'glass')


def shell(k):
    G, U, O = 'in_ground', 'in_upper', 'outside'
    # ---- openings (a, b, lo, hi)
    street = (DX - .5, DX + .5, F0, F0 + 2.1); back = (DX - .5, DX + .5, F0, F0 + 2.1); show = (-2.75, 1.25, .75, 2.65); bake_w = (-1.75, .35, 1.2, 2.6)
    up_f = [(-2.25, -1.15, F1 + .75, F1 + 2.35), (1.15, 2.25, F1 + .75, F1 + 2.35)]; loft = (-.6, .6, F1 + .02, F1 + 2.0); loft_w = (1.35, 2.65, F1 + .85, F1 + 2.2)
    TOP = F2 + .95   # parapet round the terrace
    # ---- street and lane walls: outside skin to roof height, inside skins floor to ceiling
    k.wall(O, 'x', 0, .15, -X, X, .45, F2, 'render', None, [street, show, *up_f], 'stone'); k.wall(O, 'x', -.03, 0, -X, X, -.25, .45, 'stone', None, [street], 'stone', top='stone')
    for z0, z1, hs, n in ((F0, F1 - .22, [street, show], G), (F1, F2 - .22, up_f, U)): k.wall(n, 'x', .15, E, -XI, XI, z0, z1, None, 'plaster', hs, 'cream')
    k.wall(O, 'x', 9.85, 10, -X, X, .45, TOP, None, 'render', [back, bake_w, loft, loft_w], 'stone'); k.wall(O, 'x', 10, 10.03, -X, X, -.25, .45, None, 'stone', [back], 'stone', top='stone')
    for z0, z1, hs, n in ((F0, F1 - .22, [back, bake_w], G), (F1, F2 - .22, [loft, loft_w], U)): k.wall(n, 'x', YB, 9.85, -XI, XI, z0, z1 + .16, 'limewash', None, hs, 'limewash')
    for s in (-1, 1):
        c0, c1 = sorted((s * XI, s * X))
        out = ('render', None) if s < 0 else (None, 'render'); k.wall(O, 'y', c0, c1, 0, 10, -.25, F2, *out)
        k.wall(O, 'y', c0, c1, CW0, 10, F2, TOP, *(out if True else ()))
        for z0, z1, n in ((F0, F1 - .22, G), (F1, F2 - .22, U)):
            for a, b, m in ((E, CW0, 'plaster'), (CW1, YB, 'limewash')): k.wall(n, 'y', c0, c1, a, b, z0, z1 + (.16 if m == 'limewash' else 0), *((None, m) if s < 0 else (m, None)))
    # cross walls: an open arch below, a door above
    arch = (DX - .62, DX + .62, F0, F0 + 2.25); room = (1.5, 2.5, F1, F1 + 2.1)
    for n, z0, z1, h in ((G, F0, F1, arch), (U, F1, F2, room)): k.wall(n, 'x', CW0, CW1, -XI, XI, z0, z1 - .22, 'plaster', None, [h], 'cream'); k.wall(n, 'x', CW0, CW1, -XI, XI, z0, z1 - .06, None, 'limewash', [h], skip_reveal=True)
    for n, z in ((G, F1), (U, F2)): k.face(n, [(-XI, CW1, z - .06), (-XI, YB, z - .06), (-XI, YB, z), (-XI, CW1, z)], 'limewash')
    # ---- floors, ceilings with joists
    hole1 = (SX0, SX1, SY - 16 * GO + .0, SY - 3 * GO); hole2 = (SX0, SX1, SY - 15 * GO, SY - 3 * GO)
    k.slab(G, -XI, XI, E, CW0, F0, 'boards'); k.slab(G, -XI, XI, CW1, YB, F0, 'flags', grain='y'); k.slab(G, *arch[:2], CW0, CW1, F0, 'stone')
    k.slab(U, -XI, XI, E, CW0, F1, 'boards'); k.slab(U, -XI, XI, CW1, YB, F1, 'pine', [hole1]); k.slab(U, *room[:2], CW0, CW1, F1, 'oak')
    k.slab(G, -XI, XI, E, CW0, F1 - .22, 'ceiling', up=False); k.slab(G, -XI, XI, CW1, YB, F1 - .06, 'pine', [hole1], up=False)
    k.slab(U, -XI, XI, E, CW0, F2 - .22, 'ceiling', up=False); k.slab(U, -XI, XI, CW1, YB, F2 - .06, 'pine', [hole2], up=False)
    for n, z in ((G, F1), (U, F2)):
        for x in [-1.75, -1.2, -.65, -.1, .45, 1.0, 1.55, 2.1, 2.65]: k.box(n, x - .04, x + .04, CW1, YB, z - .24, z - .06, 'oak', skip='+z -y +y', grain='y')
        h = hole1 if n == G else hole2   # trimmers round the stair hole, and the cut edge of the floor
        k.box(n, SX1 - .005, SX1 + .075, CW1, YB, z - .24, z - .004, 'oak', skip='-y +y', grain='y'); k.box(n, SX0, SX1, h[3] - .004, h[3] + .08, z - .24, z - .004, 'oak', skip='-x +x', grain='x')
    for x in (-1.6, 1.6): k.box(G, x - .09, x + .09, E, CW0, F1 - .40, F1 - .22, 'oak', skip='+z -y +y', grain='y')
    # ---- doors, thresholds, windows
    leaf(k, 'door_street', (DX - .5, .2, F0), 1., 2.09, dict(rooms=['street', 'shop'], what='street door'), 'paint', 1, -1, glazed=True)
    leaf(k, 'door_lane', (DX + .5, 9.8, F0), 1., 2.09, dict(rooms=['bakehouse', 'lane'], what='lane door'), 'paint', -1, -1)
    leaf(k, 'door_room', (1.5, (CW0 + CW1) / 2, F1), 1., 2.09, dict(rooms=['loft', 'bram_room'], what="Bram's door"), 'cream', 1, -1)
    k.box(O, DX - .72, DX + .72, 9.98, 10.75, -.25, F0 - .005, 'stone', skip='-z -y'); k.box(O, DX - .72, DX + .72, 10.75, 11.1, -.25, .015, 'stone', skip='-z -y')
    k.slab(O, DX - .5, DX + .5, 0, .3, F0, 'stone'); k.slab(O, DX - .5, DX + .5, YB, 10, F0, 'stone')
    sash(k, O, 'x', .13, *show, 'paint', (4, 1)); sash(k, O, 'x', 9.86, *bake_w, 'paint', (4, 2)); [sash(k, O, 'x', .15, *w, 'cream', (2, 2)) for w in up_f]; sash(k, O, 'x', 9.85, *loft_w, 'paint', (2, 2))
    # shop front: pilasters, stall board and a signboard with a cornice
    for x in (-2.95, 1.42, 3.14): k.box(O, x - .11, x + .11, -.07, 0, .45, 2.82, 'paint', skip='+y', grain='z'); k.box(O, x - .14, x + .14, -.09, 0, 2.82, 2.9, 'paint', skip='+y')
    k.box(O, -3.12, 3.3, -.1, 0, 2.9, 3.32, 'paint', skip='+y', grain='x'); k.box(O, -3.2, 3.38, -.2, 0, 3.32, 3.4, 'paint', skip='+y', grain='x'); k.box(O, show[0], show[1], -.05, .06, show[2] - .06, show[2] + .004, 'stone')
    for w in [*up_f]: k.box(O, w[0] - .1, w[1] + .1, -.06, .1, w[2] - .09, w[2], 'stone'); k.box(O, w[0] - .12, w[1] + .12, -.015, .02, w[3], w[3] + .2, 'stone', skip='+y')
    for w in (bake_w, loft_w): k.box(O, w[0] - .1, w[1] + .1, 9.9, 10.06, w[2] - .09, w[2], 'stone'); k.box(O, w[0] - .12, w[1] + .12, 9.98, 10.015, w[3], w[3] + .2, 'stone', skip='-y')
    k.box(O, loft[0] - .12, loft[1] + .12, 9.98, 10.015, loft[3], loft[3] + .2, 'stone', skip='-y')
    # loft doors, shut, with the hoist beam over the lane
    for s, a, b in ((1, -.6, -.004), (-1, .004, .6)):
        k.box(U, a, b, 9.78, 9.82, *loft[2:], 'pine', grain='z')
        for z in (.3, 1.6): k.box(U, *((a, a + .42) if s > 0 else (b - .42, b)), 9.765, 9.78, F1 + z, F1 + z + .05, 'iron')
    k.box(U, -.6, .6, 9.72, 9.765, F1 + .95, F1 + 1.05, 'oak', grain='x'); k.box(O, -.07, .07, 9.0, 11.0, F2 - .45, F2 - .27, 'oak', grain='y'); k.cyl(O, (-.05, 10.82, F2 - .56), (.05, 10.82, F2 - .56), .11, 'iron', 12); k.box(O, -.075, .075, 10.8, 10.84, F2 - .62, F2 - .42, 'iron')
    # skirtings, dado rail in the shop, door casings
    for a, b in ((-XI, DX - .62), (DX + .62, XI)): k.box(G, a, b, CW0 - .02, CW0, F0, F0 + .16, 'cream', skip='+y -x +x', grain='x')
    for s in (-1, 1): x = s * XI; k.box(G, *sorted((x, x - s * .02)), E, CW0, F0, F0 + .16, 'cream', skip='-y +y', grain='y'); k.box(U, *sorted((x, x - s * .02)), E, CW0, F1, F1 + .16, 'cream', skip='-y +y', grain='y')
    k.box(U, -XI, room[0], CW0 - .02, CW0, F1, F1 + .16, 'cream', skip='+y -x +x', grain='x'); k.box(U, -XI, XI, E, E + .02, F1, F1 + .16, 'cream', skip='-y -x +x', grain='x')
    for n, h, ys in ((G, arch, ((CW0 - .025, CW0), (CW1, CW1 + .025))), (U, room, ((CW0 - .025, CW0), (CW1, CW1 + .025))), (G, street, ((E, E + .025),)), (G, back, ((YB - .025, YB),))):
        for y0, y1 in ys:
            k.box(n, h[0] - .1, h[0], y0, y1, h[2], h[3] + .1, 'cream', grain='z'); k.box(n, h[1], h[1] + .1, y0, y1, h[2], h[3] + .1, 'cream', grain='z'); k.box(n, h[0], h[1], y0, y1, h[3], h[3] + .1, 'cream', grain='x')
    return dict(street=street, back=back, show=show, bake_w=bake_w, up_f=up_f, loft=loft, loft_w=loft_w, arch=arch, room=room, hole1=hole1, hole2=hole2, TOP=TOP)


def stairs(k):
    for node, z0, z1, n, wall in (('in_ground', F0, F1, 17, 1), ('in_upper', F1, F2, 16, 0)):
        r = (z1 - z0) / n
        for i in range(n):
            y1 = SY - i * GO; y0 = y1 - GO; z = z0 + (i + 1) * r
            if i < n - 1: k.box(node, SX0, SX1 - .03, y0 - .0, y1 + .025, z - .035, z, 'oak', skip='-x', grain='x')
            k.box(node, SX0, SX1 - .05, y1 - .02, y1, z - r, z - .035 if i < n - 1 else z, 'pine', skip='-x +x', grain='x')
        L = (n - 1) * GO; sl = (n - 1) * r
        for x0, x1 in ((SX1 - .05, SX1),):   # the open side's string, a leaning board
            a = [(SY + .03, z0), (SY + .03, z0 + r + .06), (SY - L, z1 + .06 - .0), (SY - L, z1 - .24)]
            fr = [(x1, y, z) for y, z in a]; bk = [(x0, y, z) for y, z in a]; uv = [((y - SY) * .8 + z * .6, z * .8 + y * .6) for y, z in a]
            k.face(node, fr, 'oak', uv); k.face(node, bk[::-1], 'oak', uv[::-1]); k.face(node, [fr[1], bk[1], bk[2], fr[2]], 'oak', [(0, 0), (0, .05), (L, .05), (L, 0)]); k.face(node, [fr[0], fr[3], bk[3], bk[0]], 'oak', [(0, 0), (L, 0), (L, .05), (0, .05)])
        # handrail on posts; the lower flight's space beneath is boarded in, with sacks in front
        hx = SX1 - .025
        k.box(node, hx - .045, hx + .045, SY - .05, SY + .04, z0, z0 + 1.12, 'oak', grain='z'); k.cyl(node, (hx, SY, z0 + 1.02), (hx, SY - L, z1 + .92), .026, 'oak', 8)
        for i in range(0, n - 1, 1 if n < 0 else 2): y = SY - (i + .5) * GO; z = z0 + (i + 1) * r; k.box(node, hx - .014, hx + .014, y - .014, y + .014, z, z + .95, 'oak', skip='-z +z', grain='z')
        if wall:
            for i in range(0, 9): y = SY - 1.2 - i * .31; zt = z0 + (SY - y) / GO * r - .2; zt2 = z0 + (SY - y + .3) / GO * r - .2; k.box(node, SX1 - .06, SX1 - .05, y - .302, y - .008, z0, zt, 'pine', skip='-z', grain='z')
    # rails round the first-floor hole and at the head of the first flight
    n = 'in_upper'; x = SX1 + .03; ya, yb = SY - 16 * GO, SY - 3 * GO
    for y in (ya + .02, (ya + yb) / 2, yb): k.box(n, x - .04, x + .04, y - .04, y + .04, F1, F1 + 1.05, 'oak', grain='z')
    for z in (.5, .98): k.box(n, x - .022, x + .022, ya, yb, F1 + z, F1 + z + .06, 'oak', skip='-y +y', grain='y')


def oven(k):
    """brick oven against the cross wall, mouth toward the table; its flue warms Bram's room above"""
    n = 'in_ground'; x0, x1, y0, y1 = -1.75, .75, CW1, 5.65; zt = F0 + 1.75; m = (-.98, -.02, F0 + .88, F0 + 1.38)
    k.wall(n, 'x', y0, y1, x0, x1, F0, zt, None, 'ovenbrick', [m, (-.86, -.14, F0 + .12, F0 + .52)], 'ovenbrick')
    k.wall(n, 'y', x0, x1, y0, y1, F0, zt, 'ovenbrick', 'ovenbrick'); k.slab(n, x0, x1, y0, y1, zt, 'ovenbrick')
    k.box(n, x0 - .05, x1 + .05, y0, y1 + .05, zt, zt + .07, 'stone'); k.box(n, m[0] - .12, m[1] + .12, y1, y1 + .16, m[2] - .09, m[2], 'stone')
    k.box(n, m[0] - .1, m[1] + .1, y1 - .001, y1 + .03, m[3], m[3] + .16, 'stone', skip='-y')
    k.box(n, -1.3, .3, CW1, 5.0, zt + .07, F1 - .06, 'ovenbrick', skip='-z +z -y')   # flue
    # inside: soot-black vault with an ember bed at the back
    V = 7; xs = [m[0] - .5 + (m[1] - m[0] + 1.0) * i / V for i in range(V + 1)]; h = lambda x: m[2] + .02 + .5 * math.sqrt(max(0, 1 - ((x + .5) / 1.02) ** 2))
    for a, b in zip(xs, xs[1:]): k.face(n, [(a, y0 + .1, h(a)), (b, y0 + .1, h(b)), (b, y1 - .12, h(b)), (a, y1 - .12, h(a))], 'soot'); k.face(n, [(a, y0 + .1, m[2]), (b, y0 + .1, m[2]), (b, y0 + .1, h(b)), (a, y0 + .1, h(a))][::-1], 'soot')
    k.face(n, [(xs[0], y0 + .1, m[2]), (xs[-1], y0 + .1, m[2]), (xs[-1], y1 - .1, m[2]), (xs[0], y1 - .1, m[2])], 'ovenbrick')
    k.box(n, -.86, -.14, y1 - .5, y1 - .48, F0 + .1, F0 + .52, 'soot')
    for s, name, a in ((1, 'oven_door_l', m[0]), (-1, 'oven_door_r', m[1])):
        w = (m[1] - m[0]) / 2; k.node(name, (a, y1 + .012, m[2]), dict(use='open', joint='hinge', axis=[0, 1, 0], closed_deg=0, open_deg=115 * s, what='oven door'))
        k.box(name, *sorted((a, a + s * (w - .004))), y1 + .001, y1 + .024, m[2] + .004, m[3], 'iron'); k.box(name, *sorted((a - s * .02, a + s * .3)), y1 + .024, y1 + .032, m[2] + .1, m[2] + .135, 'iron'); k.box(name, *sorted((a - s * .02, a + s * .3)), y1 + .024, y1 + .032, m[3] - .13, m[3] - .095, 'iron')
        k.cyl(name, (a + s * (w - .07), y1 + .05, m[2] + .17), (a + s * (w - .07), y1 + .05, m[2] + .33), .011, 'brass', 8)
    # chimney breast upstairs and stack over the roof
    k.box('in_upper', -1.3, .3, CW0 - .3, CW0, F1, F2 - .22, 'plaster', skip='-z +z +y'); k.box('outside', -1.05, .05, 3.25, 3.95, F2 + .1, 9.1, 'render', skip='-z'); k.box('outside', -1.12, .12, 3.18, 4.02, 9.1, 9.24, 'stone')
    for x in (-.78, -.22): k.cyl('outside', (x, 3.6, 9.24), (x, 3.6, 9.72), .13, 'ovenbrick', 12, .11)


def roof(k, H):
    n = 'outside'; TOP = H['TOP']; ov = .22
    # front half: slates at 45 degrees, ridge along the street
    rz = F2 + 1.98 + .05; ym = CW1 / 2
    f = [(-X - .04, -ov, F2 - ov + .08), (X + .04, -ov, F2 - ov + .08), (X + .04, ym, rz + .06), (-X - .04, ym, rz + .06)]; s = math.dist(f[1], f[2]); uv = [(-X, 0), (X, 0), (X, s), (-X, s)]
    k.face(n, f, 'tiles', uv); k.face(n, [(X + .04, CW1, F2 + .06), (-X - .04, CW1, F2 + .06), (-X - .04, ym, rz + .06), (X + .04, ym, rz + .06)], 'tiles', uv)
    for s_ in (-1, 1):
        x = s_ * X; g = [(x, 0, F2), (x, CW1, F2), (x, ym, rz)]; k.face(n, g if s_ > 0 else g[::-1], 'render')
        for a, b in (((-ov, F2 - ov), (ym, rz)), ((ym, rz), (CW1 + .02, F2 + .0))): vs = [(x + s_ * .04, *a), (x + s_ * .04, *b), (x + s_ * .04, b[0], b[1] + .1), (x + s_ * .04, a[0], a[1] + .1)]; k.face(n, vs if s_ > 0 else vs[::-1], 'cream'); vs = [(p[0] - s_ * .045, p[1], p[2]) for p in vs]; k.face(n, [vs[0], vs[1], (x + s_ * .04, *b), (x + s_ * .04, *a)][::s_], 'cream')
    k.box(n, -X - .05, X + .05, ym - .09, ym + .09, rz + .0, rz + .12, 'lead'); k.box(n, -X, X, -ov - .1, -ov + .02, F2 - ov - .02, F2 - ov + .09, 'iron'); k.box(n, -X, X, -ov, 0, F2 - ov - .02, F2 - ov, 'cream', grain='x')
    k.cyl(n, (-3.32, -.1, F2 - ov), (-3.32, -.1, -.1), .045, 'iron', 8)
    # terrace: lead flat, parapet inside faces and coping
    k.slab(n, -XI, XI, CW1, YB, F2, 'lead', [H['hole2']])
    hut0, hut1 = CW1, SY - 0 * GO + .1; hx = SX1 + .14
    for s_ in (-1, 1): c0, c1 = sorted((s_ * XI, s_ * X)); k.wall(n, 'y', c0, c1, CW1, YB, F2, TOP, *((None, 'render') if s_ < 0 else ('render', None)))
    k.wall(n, 'x', YB, 10, -XI, XI, F2, TOP, 'render', None)
    for b in ((-X - .03, -XI + .03, CW1, 10.03), (XI - .03, X + .03, CW1, 10.03), (-XI + .03, XI - .03, YB - .03, 10.03)): k.box(n, *b, TOP, TOP + .07, 'stone')
    # stair hut: boarded, a sloping lead roof, its door facing the terrace
    h0, h1 = F2 + 2.35, F2 + 1.25; dr = (CW1 + .1, CW1 + 1.1, F2, F2 + 2.1); sl = lambda y: h0 + (h1 - h0) * max(0, y - hut0 - 1.25) / (hut1 - hut0 - 1.25)
    ys = [CW1, dr[0], dr[1], CW1 + 1.25, SY - 2.4, SY - 1.2, hut1]
    k.wall(n, 'y', SX1 + .04, hx, CW1, CW1 + 1.25, F2, h0, 'pine', 'paint', [dr], 'paint')
    for a, b in zip(ys[3:], ys[4:]): [k.face(n, vs, m, [(p[2], p[1]) for p in vs]) for vs, m in (([(hx, a, F2), (hx, b, F2), (hx, b, sl(b + 1e-4)), (hx, a, sl(a + 1e-4))], 'paint'), ([(SX1 + .04, b, F2), (SX1 + .04, a, F2), (SX1 + .04, a, sl(a + 1e-4)), (SX1 + .04, b, sl(b + 1e-4))], 'pine'))]
    for a, b in zip(ys[3:], ys[4:]):
        P = lambda x, y, d=0: (x, y, sl(y + 1e-4) + d); k.face(n, [P(-X, a, .06), P(hx + .1, a, .06), P(hx + .1, b, .06), P(-X, b, .06)], 'lead'); k.face(n, [P(-X, b), P(hx + .1, b), P(hx + .1, a), P(-X, a)], 'pine'); k.face(n, [P(hx + .1, a), P(hx + .1, b), P(hx + .1, b, .06), P(hx + .1, a, .06)], 'paint')
        k.face(n, [(-X, b, TOP), (-X, a, TOP), P(-X, a), P(-X, b)], 'paint', [(p, q) for p, q in ((TOP, b), (TOP, a), (3 + TOP, a), (3 + TOP, b))]); k.face(n, [(-XI, a, TOP), (-XI, b, TOP), P(-XI, b), P(-XI, a)], 'pine')
    k.box(n, -X, hx + .1, CW1 - .05, CW1 + 1.25, h0, h0 + .06, 'lead'); k.wall(n, 'y', -X, -XI, CW1, CW1 + 1.25, TOP, h0, 'paint', 'pine')
    k.wall(n, 'x', hut1 - .1, hut1, -X, hx, F2, h1 + .0, 'pine', 'paint', top='lead'); k.wall(n, 'x', CW1, CW1 + .06, -XI, SX1 + .04, F2, h0, None, 'pine'); k.wall(n, 'x', CW1 - .02, CW1, -X, hx, F2, h0, 'paint', None)
    leaf(k, 'door_roof', (SX1 + .1, dr[1], F2), 1., 2.09, dict(rooms=['stairs', 'terrace'], what='roof door'), 'paint', -1, 1, frame='y')
    # somewhere to stand and look: a bench, the washing line, two chimney-pot planters
    k.box(n, .4, 1.9, YB - .52, YB - .14, F2 + .42, F2 + .46, 'pine', grain='x'); [k.box(n, x, x + .06, YB - .48, YB - .18, F2, F2 + .42, 'pine', grain='z') for x in (.5, 1.74)]
    for x in (-1.5, 3.05): k.box(n, x - .04, x + .04, 7.6, 7.68, F2, F2 + 2.1, 'pine', grain='z')
    k.cyl(n, (-1.5, 7.64, F2 + 2.0), (3.05, 7.64, F2 + 1.96), .005, 'rope', 4, caps=False)


def things(k):
    """the bakery's own furniture that no shop sells ready made"""
    n = 'in_ground'
    # counter: panelled front, a flap at the passage end
    x0, x1, y0, y1, h = -2.45, .95, 1.75, 2.35, F0 + .94
    k.box(n, x0 - .06, x1 + .03, y0 - .06, y1 + .03, h - .045, h, 'oak', grain='x'); k.box(n, x0, x1, y0, y0 + .03, F0 + .08, h - .045, 'paint', grain='x'); k.box(n, x0, x0 + .03, y0 + .031, y1, F0, h - .045, 'paint', grain='z'); k.box(n, x1 - .03, x1, y0 + .031, y1, F0, h - .045, 'paint', grain='z'); k.box(n, x0 + .031, x1 - .031, y0 + .02, y0 + .04, F0, F0 + .08, 'oak', grain='x')
    m = 5; w = (x1 - x0) / m
    for i in range(m + 1): x = x0 + i * w; k.box(n, max(x0, x - .05), min(x1, x + .05), y0 - .018, y0, F0 + .08, h - .045, 'paint', skip='+y', grain='z')
    for z0, z1 in ((F0 + .08, F0 + .2), (h - .15, h - .045)): k.box(n, x0 + .002, x1 - .002, y0 - .016, y0, z0, z1, 'paint', skip='+y', grain='x')
    k.box(n, x0 + .03, x1 - .03, y0 + .04, y1 - .02, F0 + .45, F0 + .475, 'pine', grain='x')
    # bread shelves behind it, and the window display
    for z in (.5, .92, 1.34, 1.76, 2.18): k.box(n, -2.7, 1.2, CW0 - .36, CW0 - .02, F0 + z, F0 + z + .028, 'oak', grain='x')
    for x in (-2.7, -1.4, -.1, 1.17): k.box(n, x, x + .03, CW0 - .375, CW0 - .018, F0, F0 + 2.3, 'oak', grain='z')
    k.box(n, -2.75, 1.25, E, .78, .72, .75, 'oak', grain='x'); k.box(n, -2.75, 1.25, .74, .76, F0, .72, 'cream', grain='z')
    # dough trough on legs, and the long table
    tx0, tx1, ty0, ty1 = -1.55, .15, 9.05, 9.62; z0, z1 = F0 + .5, F0 + .86
    V = lambda x, y, z: (x, y, z); a = .09
    k.face(n, [V(tx0 + a, ty0 + a, z0), V(tx1 - a, ty0 + a, z0), V(tx1, ty0, z1), V(tx0, ty0, z1)], 'pine'); k.face(n, [V(tx1 - a, ty1 - a, z0), V(tx0 + a, ty1 - a, z0), V(tx0, ty1, z1), V(tx1, ty1, z1)], 'pine')
    k.face(n, [V(tx0 + a, ty1 - a, z0), V(tx0 + a, ty0 + a, z0), V(tx0, ty0, z1), V(tx0, ty1, z1)], 'pine'); k.face(n, [V(tx1 - a, ty0 + a, z0), V(tx1 - a, ty1 - a, z0), V(tx1, ty1, z1), V(tx1, ty0, z1)], 'pine')
    k.box(n, tx0 - .02, tx1 + .02, ty0 - .02, ty1 + .02, z1, z1 + .035, 'pine', grain='x')
    for x in (tx0 + .15, tx1 - .2):
        for y in (ty0 + .12, ty1 - .17): k.box(n, x, x + .06, y, y + .06, F0, z0 + .06, 'pine', grain='z')
    x0, x1, y0, y1, h = -1.05, .95, 6.95, 7.8, F0 + .84
    for i in range(4): k.box(n, x0, x1, y0 + i * .2125 + .002, y0 + (i + 1) * .2125 - .002, h - .05, h, 'pine', grain='x')
    for x in (x0 + .08, x1 - .17):
        for y in (y0 + .06, y1 - .15): k.box(n, x, x + .09, y, y + .09, F0, h - .05, 'oak', grain='z')
    for y in (y0 + .09, y1 - .12): k.box(n, x0 + .17, x1 - .17, y, y + .03, h - .17, h - .05, 'oak', grain='x')
    # cellar hatch in the flags beside the shortcut
    hx0, hx1, hy0, hy1 = .98, 1.72, 5.95, 6.75; k.node('cellar_hatch', (hx0, hy0, F0 + .012), dict(use='open', joint='hinge', axis=[0, 0, -1], closed_deg=0, open_deg=100, what='cellar hatch'))
    for i in range(4): a = (hy1 - hy0) / 4; k.box('cellar_hatch', hx0, hx1, hy0 + i * a + .003, hy0 + (i + 1) * a - .003, F0 + .004, F0 + .03, 'pine', grain='x')
    for y in (hy0 + .14, hy1 - .2): k.box('cellar_hatch', hx0 - .03, hx0 + .5, y, y + .05, F0 + .03, F0 + .037, 'iron', skip='-z')
    k.cyl('cellar_hatch', (hx1 - .12, hy0 + .33, F0 + .045), (hx1 - .12, hy0 + .47, F0 + .045), .009, 'iron', 6)


def colliders(k, H):
    B = k.col; T = .1
    for r, f, c in (('shop', F0, F1 - .22), ('bakehouse', F0, F1 - .22)): pass
    # walls (outside ring split at the doors)
    for (y0, y1, h, r) in ((0, E, H['street'], 'shop'), (YB, 10, H['back'], 'bakehouse')): B(r, -X, h[0], y0, y1, 0, F1); B(r, h[1], X, y0, y1, 0, F1); B(r, h[0], h[1], y0, y1, h[3], F1)
    for s in (-1, 1): x0, x1 = sorted((s * XI, s * X)); B('shop', x0, x1, E, CW1, 0, F1); B('bakehouse', x0, x1, CW1, YB, 0, F1); B('bram_room', x0, x1, 0, CW1, F1, F2); B('loft', x0, x1, CW1, YB, F1, F2); B('terrace', x0, x1, CW1, 10, F2, H['TOP'] + .07)
    a = H['arch']; B('shop', -XI, a[0], CW0, CW1, F0, F1); B('shop', a[1], XI, CW0, CW1, F0, F1); B('shop', a[0], a[1], CW0, CW1, a[3], F1)
    d = H['room']; B('bram_room', -XI, d[0], CW0, CW1, F1, F2); B('bram_room', d[1], XI, CW0, CW1, F1, F2); B('bram_room', d[0], d[1], CW0, CW1, d[3], F2); B('bram_room', -X, X, 0, E, F1, F2); B('loft', -X, X, YB, 10, F1, F2); B('terrace', -XI, XI, YB, 10, F2, H['TOP'] + .07); B('terrace', -X, X, CW1 - .2, CW1, F2, F2 + 2.3)
    # floors, with the stair hole left open
    B('shop', -XI, XI, 0, CW1, F0 - .2, F0); B('bakehouse', -XI, XI, CW1, 10, F0 - .2, F0); B('bakehouse', DX - .72, DX + .72, 10, 10.75, -.3, F0); B('bakehouse', DX - .72, DX + .72, 10.75, 11.1, -.3, .015); B('shop', DX - .5, DX + .5, 0, E, 0, F0); B('bram_room', -XI, XI, E, CW1, F1 - .2, F1)
    for r, z, h in (('loft', F1, H['hole1']), ('terrace', F2, H['hole2'])): B(r, h[1], XI, CW1, YB, z - .2, z); B(r, SX0, h[1], CW1, h[2], z - .2, z); B(r, SX0, h[1], h[3], YB, z - .2, z)
    k.ramp('bakehouse', SX0, SX1, SY + .0, F0 + .0, SY - 16 * GO, F1); k.ramp('loft', SX0, SX1, SY, F1, SY - 15 * GO, F2)
    # you cannot step off the open side of a flight
    for r, z0, z1, n, x in (('bakehouse', F0, F1, 16, SX1), ('loft', F1, F2, 15, SX1)):
        for i in range(0, n, 4): y1 = SY - i * GO; B(r, x - .05, x, y1 - 4 * GO, y1, z0, min(z1 + 1., z0 + (i + 4) * .182 + 1.))
    B('loft', SX1, SX1 + .06, H['hole1'][2], H['hole1'][3], F1, F1 + 1.05)
    B('terrace', SX1 + .04, SX1 + .14, CW1 + 1.1, SY + .1, F2, F2 + 2.3); B('terrace', -XI, SX1 + .14, SY, SY + .1, F2, F2 + 1.3); B('terrace', SX1 + .04, SX1 + .14, CW1, CW1 + .1, F2, F2 + 2.3)
    # things that stand in the way
    B('shop', -2.51, .98, 1.69, 2.38, F0, F0 + .94); B('shop', -2.7, 1.2, 3.54, CW0, F0, F0 + 2.3); B('shop', -2.75, 1.25, E, .78, F0, .75)
    B('bakehouse', -1.8, .8, CW1, 5.7, F0, F0 + 1.82); B('bakehouse', -1.05, .95, 6.95, 7.8, F0, F0 + .84); B('bakehouse', -1.57, .17, 9.03, YB, F0, F0 + .9); B('bram_room', -1.3, .3, CW0 - .3, CW0, F1, F2)
    B('terrace', .4, 1.9, YB - .52, YB, F2, F2 + .46)


def uses(k, H):
    U = k.use; m = -.5
    U('use_street_door', (DX + .4, .2, F0 + 1.04), (DX, -.6, 0), (DX, .2, 1), ['open'], node='door_street'); U('use_lane_door', (DX - .4, 9.8, F0 + 1.04), (DX, 9.0, F0), (DX, 9.8, 1), ['open'], node='door_lane')
    U('use_bram_door', (2.4, 3.97, F1 + 1.04), (2.0, 4.7, F1), (2.0, 3.97, F1 + 1), ['open'], node='door_room'); U('use_roof_door', (SX1 + .1, CW1 + .2, F2 + 1.04), (-2.75, CW1 + .6, F2), (-1.5, CW1 + .6, F2 + 1), ['open'], node='door_roof')
    U('use_counter', (.2, 2.05, F0 + .94), (.2, 1.2, F0), (.2, 2.05, F0 + .9), ['place', 'take', 'buy']); U('use_oven', (m, 5.68, F0 + 1.1), (m, 6.35, F0), (m, 5.6, F0 + 1.1), ['open', 'bake', 'warm'], node=['oven_door_l', 'oven_door_r'])
    U('use_table', (0, 7.4, F0 + .84), (0, 8.25, F0), (0, 7.4, F0 + .8), ['knead', 'place', 'take']); U('use_trough', (-.7, 9.3, F0 + .86), (-.7, 8.55, F0), (-.7, 9.4, F0 + .8), ['look', 'take'])
    U('use_hatch', (1.6, 6.35, F0 + .04), (1.35, 7.05, F0), (1.35, 6.35, F0), ['open'], node='cellar_hatch'); U('use_view', (1.15, 9.85, F2 + 1.0), (-.6, 9.2, F2), (-.6, 20, F2 + 3), ['look']); U('use_bench', (1.15, 9.4, F2 + .46), (1.15, 8.9, F2), (1.15, 4, F2 + 1), ['sit'])


def building():
    k = Kit(); H = shell(k); stairs(k); oven(k); roof(k, H); things(k); colliders(k, H); uses(k, H); return k, H


if __name__ == '__main__':
    out = sys.argv[1]; grey = 'grey' in sys.argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k, H = building(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE, grey=grey); root, made = k.build(mat); root.name = 'bakery'
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; print('TRIS', sum(v for n, v in tri.items() if not n.startswith('col_')), tri)
    if out.endswith('.glb'): bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_yup=True)
    else: bpy.ops.wm.save_as_mainfile(filepath=out)
