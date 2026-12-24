"""Bram's bakery, whole building in and out: street door > shop > bakehouse > lane, stairs to Bram's room, flour loft and roof.

  python bakery.py OUT.glb [grey]
Blender metres: x -3.5..3.5 along the street, y 0 (street front) .. 10 (lane), z up, 0 = pavement.
"""
import json, math, os, random, sys
import bpy
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from furnish import Furnish
from shell import Kit, scan_materials

F0, F1, F2 = .15, 3.25, 6.15          # finished floors: shop, first floor, roof terrace (one 0.15 step up from the pavement)
X, E = 3.5, .3                        # half width, outside wall
XI = X - E                            # inside face
CW0, CW1 = 3.9, 4.04                  # cross wall
YB = 9.7                              # inside face of the lane wall
GO = .24                              # stair going
SX0, SX1 = -XI, -2.2                  # stairs stand against the west wall
SY = 8.3                              # foot of both flights: 1.4 m to turn round at the foot and at the head
RX, RY = -1.9, 3.06                   # upstairs the landing reaches into Bram's room as far as this corner
PX, PY, EV = -.75, 6.7, F2 + .3       # the tiled part of the roof: from x = PX, y = PY back to the lane, eaves at EV
TOP = F2 + 1.0                        # parapet round the flat part
DX = 2.4                              # the shortcut's line: street door, arch and lane door

OUT_TINT = (1.06, .945, 1.01)          # the light on the outside walls, brought to the warmer grey of the houses beside it
REPAINT = [('ground', (.86, 2.2, 1.09), .085, .185, (.15, .098, .030), .26)]          # after the pictures are baked: group, foot, radius, height, colour, roughness (the counter lamp: dark brass)
TABLE = {
    'render': dict(film='plaster', relief=.011, cap=(1.42, .77), ph='rough_plaster_broken', tile=3., mute=.78, rgb=(.5, .42, .32), tint=(1.84, 1.55, 1.45)), 'stone': dict(film='stone', ph='sandstone_blocks_08', rgb=(.5, .43, .33), mute=.45, tint=(.78, .78, .77)), 'base': dict(film='stone', relief=.008, ph='sandstone_blocks_05', tile=1.5, rgb=(.45, .4, .33), tint=(.86, .82, .76)),
    'plaster': dict(film='paint', ph='white_plaster_02', even=.95, mute=.6, rgb=(.62, .56, .46), tint=(1.75, 1.62, 1.38)), 'limewash': dict(film='paint', ph='white_plaster_02', rgb=(.66, .63, .57), even=.95, mute=.6, tint=(1.76, 1.68, 1.50)),
    'ceiling': dict(film='paint', ph='white_plaster_02', even=.95, mute=.8, rgb=(.62, .6, .56), tint=(1.7, 1.64, 1.5)), 'boards': dict(film='wood', ph='wood_planks', rgb=(.3, .2, .13), mute=.35, tint=(1.15, 1.1, 1.0)),
    'flags': dict(film='slab', ph='red_sandstone_pavement', rgb=(.3, .3, .29), tint=(1.6, 1.62, 1.62)), 'paint': dict(film='paint', ph='white_planks_clean', turn=1, rgb=(.2, .27, .24), tint=(.26, .36, .32)),
    'cream': dict(film='paint', ph='white_planks_clean', turn=1, rgb=(.6, .56, .47), tint=(.8, .75, .62)), 'oak': dict(film='wood', ph='dark_wood', rgb=(.2, .12, .07), mute=.85, soft=.55, tint=(1.62, 1.36, 1.0)),
    'pine': dict(film='wood', ph='brown_planks_08', rgb=(.36, .25, .15), mute=.15, tint=(1.0, .96, .88)), 'tiles': dict(film='tiles', ph='clay_roof_tiles_02', tile=2.4, rgb=(.34, .17, .1), mute=.45, tint=(.82, .82, .80)),
    'lead': dict(film='metal', ph='concrete_floor_worn_001', rgb=(.25, .26, .27), tint=(.6, .62, .64)), 'ovenbrick': dict(film='brick', ph='brick_wall_08', rgb=(.38, .22, .16), tint=(1.5, 1.08, .86)),
    'hessian': dict(ph='hessian_230', rgb=(.45, .36, .24), tint=(.95, .86, .72)), 'linen': dict(ph='rough_linen', mute=1., rgb=(.6, .57, .5), tint=(1.30, 1.20, 1.02)), 'wool': dict(ph='poly_wool_herringbone', rgb=(.2, .25, .28), tint=(.42, .52, .56)),
    'dough': dict(rgb=(.64, .55, .40), rough=.62), 'bark': dict(ph='bark_brown_02', rgb=(.25, .18, .12)), 'gilt': dict(rgb=(.62, .47, .2), rough=.45, metal=.6), 'rope': dict(rgb=(.36, .27, .15), rough=.95), 'col': dict(rgb=(.8, .1, .6)),
    'iron': dict(rgb=(.035, .035, .038), rough=.5, metal=.7), 'brass': dict(rgb=(.46, .28, .085), rough=.36, metal=1.), 'lampbrass': dict(rgb=(.34, .19, .05), rough=.3), 'glass': dict(rgb=(.8, .88, .88), rough=.05, alpha=.14),
    'straw': dict(ph='hessian_230', rgb=(.42, .31, .15), tint=(.95, .72, .42)), 'enamel': dict(rgb=(.62, .60, .54), rough=.25), 'enamelrim': dict(rgb=(.05, .07, .12), rough=.3), 'clay': dict(rgb=(.36, .19, .11), rough=.9),
    'lining': dict(rgb=(.42, .38, .30), rough=.6), 'mirror': dict(rgb=(.62, .64, .64), rough=.12, metal=1.), 'steel': dict(rgb=(.20, .195, .185), rough=.4, metal=1.), 'ember': dict(rgb=(.85, .062, .004), rough=.9), 'slate': dict(rgb=(.035, .038, .042), rough=.8), 'chalk': dict(rgb=(.72, .70, .66), rough=.95), 'card': dict(rgb=(.62, .56, .44), rough=.9), 'ink': dict(rgb=(.03, .028, .03), rough=.8), 'twine': dict(rgb=(.42, .32, .18), rough=.95), 'book': dict(rgb=(.12, .16, .14), rough=.7), 'marble': dict(rgb=(.50, .49, .47), rough=.35),
    'flour': dict(rgb=(.70, .67, .60), rough=.95), 'rug': dict(ph='poly_wool_herringbone', rgb=(.3, .27, .2), mute=.5, tint=(1.0, .82, .58)), 'ember2': dict(rgb=(.10, .14, .15), rough=.95),
    'flame': dict(rgb=(1., .165, .012), rough=.9), 'wire': dict(rgb=(.23, .22, .19), rough=.7),
    'soot': dict(rgb=(.012, .011, .01), rough=.95),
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
        B(s, w - s, mid + .08, h - .12, -.003, .003, 'glass'); B(w / 2 - .012, w / 2 + .012, mid + .08, h - .12, -.017, .017); B(s, w - s, (mid + h) / 2 - .01, (mid + h) / 2 + .014, -.015, .015, g=frame)
    else:
        B(s, w - s, mid + .08, h - .12, -.012, .012)
        for a in (.33, .5, .67): B(w * a - .004, w * a + .004, mid + .08, h - .12, -.016, .016)
    for z in (.25, h - .085 if glazed else h - .3): B(-.012, .3, z, z + .035, -t / 2 - .006, t / 2 + .006, 'iron')
    B(w - .1, w - .04, .97, 1.13, -t / 2 - .004, t / 2 + .004, 'iron')
    for d in (-1, 1):
        q = lambda a, o: (hx + side * a, hy + d * o, hz + 1.04) if frame == 'x' else (hx + d * o, hy + side * a, hz + 1.04)
        k.cyl(name, q(w - .07, t / 2), q(w - .07, t / 2 + .045), .009, 'brass', 6); k.cyl(name, q(w - .07, t / 2 + .034), q(w - .07, t / 2 + .05), .017, 'brass', 14, .027, caps=False); k.cyl(name, q(w - .07, t / 2 + .05), q(w - .07, t / 2 + .064), .027, 'brass', 14, .014)


def sash(k, node, axis, c, a0, a1, z0, z1, mat='cream', panes=(2, 2), depth=.05, inner=None):
    """window joinery in the opening's plane, one draw with its wall"""
    def B(a, b, lo, hi, d0=-depth / 2, d1=depth / 2, m=mat, g=None):
        if inner is None: return half(node, a, b, lo, hi, d0, d1, m, g)
        n2, s = inner; ax = 'y' if axis == 'x' else 'x'                     # s: which way the room lies
        for n_, u, v, sk in ((node, d0, 0, f'+{ax}') if s > 0 else (node, 0, d1, f'-{ax}'), (n2, 0, d1, f'-{ax}') if s > 0 else (n2, d0, 0, f'+{ax}')): half(n_, a, b, lo, hi, u, v, m, g, sk)
    half = lambda node, a, b, lo, hi, d0, d1, m, g, skip='': k.box(node, *((a, b, c + d0, c + d1) if axis == 'x' else (c + d0, c + d1, a, b)), lo, hi, m, grain=g or 'z', skip=skip)
    f = .055; B(a0, a0 + f, z0, z1); B(a1 - f, a1, z0, z1); B(a0 + f, a1 - f, z0, z0 + f, g=axis); B(a0 + f, a1 - f, z1 - f, z1, g=axis); zm = (z0 + z1) / 2; B(a0 + f, a1 - f, zm - .022, zm + .022, g=axis)
    for i in range(1, panes[0]): x = a0 + (a1 - a0) * i / panes[0]; B(x - .011, x + .011, z0 + f, z1 - f, -.018, .018)
    for lo, hi in ((z0 + f, zm - .022), (zm + .022, z1 - f)):
        for j in range(1, panes[1]): z = lo + (hi - lo) * j / panes[1]; B(a0 + f, a1 - f, z - .01, z + .01, -.016, .016, g=axis)
    g = 'glass_' + node; vs = [(a0 + f, c, z0 + f), (a1 - f, c, z0 + f), (a1 - f, c, z1 - f), (a0 + f, c, z1 - f)] if axis == 'x' else [(c, a0 + f, z0 + f), (c, a1 - f, z0 + f), (c, a1 - f, z1 - f), (c, a0 + f, z1 - f)]
    k.face(g, vs, 'glass')


def shell(k):
    G, U, O = 'in_ground', 'in_upper', 'outside'
    # ---- openings (a, b, lo, hi)
    street = (DX - .5, DX + .5, F0, F0 + 2.1); back = (DX - .5, DX + .5, F0, F0 + 2.1); show = (-2.75, 1.25, .75, 2.65); bake_w = (-1.75, .35, 1.2, 2.6)
    up_f = [(-2.25, -1.15, F1 + .75, F1 + 2.35), (1.15, 2.25, F1 + .75, F1 + 2.35)]; loft = (-.6, .6, F1 + .02, F1 + 2.0); loft_w = (1.35, 2.65, F1 + .85, F1 + 2.2)
    # ---- street and lane walls: outside skin to roof height, inside skins floor to ceiling
    k.wall(O, 'x', 0, .15, -X, X, .45, TOP, 'render', None, [street, show, *up_f], 'stone'); k.wall(O, 'x', -.03, 0, -X, X, -.25, .45, 'base', None, [street], 'stone', top='stone')
    for z0, z1, hs, n in ((F0, F1 - .22, [street, show], G), (F1, F2 - .22, up_f, U)): k.wall(n, 'x', .15, E, -XI, XI, z0, z1, None, 'plaster', hs, 'lining')
    k.wall(O, 'x', 9.85, 10, -X, X, .45, EV, None, 'render', [back, bake_w, loft, loft_w], 'stone'); k.wall(O, 'x', 9.85, 10, -X, PX, EV, TOP, None, 'render'); k.wall(O, 'x', 10, 10.03, -X, X, -.25, .45, None, 'base', [back], 'stone', top='stone')
    for z0, z1, hs, n in ((F0, F1 - .22, [back, bake_w], G), (F1, F2 - .22, [loft, loft_w], U)): k.wall(n, 'x', YB, 9.85, -XI, XI, z0, z1 + .16, 'limewash', None, hs, 'limewash')
    for s in (-1, 1):
        c0, c1 = sorted((s * XI, s * X))
        out = ('render', None) if s < 0 else (None, 'render'); k.wall(O, 'y', c0, c1, 0, 10, -.25, F2, *out)
        k.wall(O, 'y', c0, c1, 0, 10 if s < 0 else PY, F2, TOP, *out)
        if s > 0: k.wall(O, 'y', c0, c1, PY, 10, F2, EV, *out)
        for z0, z1, n in ((F0, F1 - .22, G), (F1, F2 - .22, U)):
            for a, b, m in ((E, CW0 if n == G or s > 0 else RY - .14, 'plaster'), (CW1 if n == G or s > 0 else RY, YB, 'limewash')): k.wall(n, 'y', c0, c1, a, b, z0, z1 + (.16 if m == 'limewash' else 0), *((None, m) if s < 0 else (m, None)))
    # cross walls: an open arch below, a door above
    arch = (DX - .62, DX + .62, F0, F0 + 2.25); room = (1.5, 2.5, F1, F1 + 2.1)
    for n, z0, z1, h, xa, xb in ((G, F0, F1, arch, -XI, -XI), (U, F1, F2, room, RX + .14, RX)): k.wall(n, 'x', CW0, CW1, xa, XI, z0, z1 - .22, 'plaster', None, [h], 'lining'); k.wall(n, 'x', CW0, CW1, xb, XI, z0, z1 - .06, None, 'limewash', [h], skip_reveal=True)
    z0, z1 = F1, F2 - .22; k.wall(U, 'x', RY - .14, RY, -XI, RX + .14, z0, z1, 'plaster', None); k.wall(U, 'x', RY - .14, RY, -XI, RX, z0, z1, None, 'limewash'); k.wall(U, 'y', RX, RX + .14, RY - .14, CW0, z0, z1, None, 'plaster'); k.wall(U, 'y', RX, RX + .14, RY, CW1, z0, z1, 'limewash', None)
    for n, z in ((G, F1), (U, F2)): k.face(n, [(-XI, CW1, z - .06), (-XI, YB, z - .06), (-XI, YB, z), (-XI, CW1, z)], 'limewash')
    # ---- floors, ceilings with joists
    hole1 = (SX0, SX1, SY - 16 * GO + .0, SY - 3 * GO); hole2 = (SX0, SX1, SY - 15 * GO, SY - 3 * GO)
    k.slab(G, -XI, XI, E, CW0, F0, 'boards'); k.slab(G, -XI, XI, CW1, YB, F0, 'flags', grain='y'); k.slab(G, *arch[:2], CW0, CW1, F0, 'stone')
    rec = (-XI, RX, RY, CW1); k.slab(U, -XI, XI, E, CW0, F1, 'boards', [(-XI, RX, RY, CW0)]); k.slab(U, *rec, F1, 'pine'); k.slab(U, -XI, XI, CW1, YB, F1, 'boards', [hole1], grain='y'); k.slab(U, *room[:2], CW0, CW1, F1, 'oak')
    k.slab(G, -XI, XI, E, CW0, F1 - .22, 'ceiling', up=False); k.slab(G, -XI, XI, CW1, YB, F1 - .06, 'pine', [hole1], up=False)
    k.slab(U, -XI, XI, E, CW0, F2 - .22, 'ceiling', up=False); k.slab(U, -XI, RX, CW0, CW1, F2 - .22, 'ceiling', up=False); k.slab(U, -XI, XI, CW1, YB, F2 - .06, 'pine', [hole2], up=False)
    for n, z in ((G, F1), (U, F2)):
        for x in [-1.75, -1.2, -.65, -.1, .45, 1.0, 1.55, 2.1, 2.65]: k.box(n, x - .04, x + .04, CW1, YB, z - .24, z - .06, 'oak', skip='+z -y +y', grain='y')
        h = hole1 if n == G else hole2   # trimmers round the stair hole, and the cut edge of the floor
        k.box(n, SX1 - .005, SX1 + .075, CW1, YB, z - .24, z - .004, 'oak', skip='-y +y', grain='y'); k.box(n, SX0, SX1, h[3] - .004, h[3] + .08, z - .24, z - .004, 'oak', skip='-x +x', grain='x'); k.box(n, SX0, SX1, h[2] - .1, h[2] - .021, z - .24, z - .002, 'oak', skip='-x +x', grain='x')
    for x in (-1.6, 1.6): k.box(G, x - .09, x + .09, E, CW0, F1 - .40, F1 - .22, 'oak', skip='+z -y +y', grain='y')
    # ---- doors, thresholds, windows
    leaf(k, 'door_street', (DX - .5, .2, F0), 1., 2.09, dict(rooms=['street', 'shop'], what='street door', out=[0, -1]), 'paint', 1, -1, glazed=True)
    leaf(k, 'door_lane', (DX + .5, 9.8, F0), 1., 2.09, dict(rooms=['bakehouse', 'lane'], what='lane door', out=[0, 1]), 'paint', -1, -1)
    leaf(k, 'door_room', (1.5, (CW0 + CW1) / 2, F1), 1., 2.09, dict(rooms=['loft', 'bram_room'], what="Bram's door"), 'cream', 1, -1)
    k.box(O, DX - .72, DX + .72, 9.98, 10.75, -.25, F0 - .005, 'stone', skip='-z -y'); k.box(O, DX - .72, DX + .72, 10.75, 11.1, -.25, .015, 'stone', skip='-z -y')
    for h, y0, y1 in ((street, -.012, .174), (back, 9.826, 10.012)):
        for a, b in ((h[0] - .002, h[0] + .034), (h[1] - .034, h[1] + .002)): k.box(O, a, b, y0, y1, F0, h[3], 'paint', grain='z')
        k.box(O, h[0] + .034, h[1] - .034, y0, y1, h[3] - .034, h[3] + .002, 'paint', grain='x')
    k.box(O, back[0] - .14, back[1] + .14, 9.98, 10.016, back[3] + .002, back[3] + .2, 'stone', skip='-y')
    k.box(O, DX - .5, DX + .5, -.05, .0, -.25, F0 + .004, 'stone', skip='+y -z', grain='x'); k.box(G, DX - .5, DX + .5, .235, E + .02, F0, F0 + .014, 'oak', skip='-z', grain='x'); k.box(G, DX - .5, DX + .5, YB - .02, 9.77, F0, F0 + .014, 'oak', skip='-z', grain='x')
    k.slab(O, DX - .5, DX + .5, 0, .3, F0, 'stone'); k.slab(O, DX - .5, DX + .5, YB, 10, F0, 'stone')
    sash(k, O, 'x', .13, *show, 'paint', (4, 1), inner=(G, 1)); sash(k, O, 'x', 9.86, *bake_w, 'paint', (4, 2), inner=(G, -1)); [sash(k, O, 'x', .15, *w, 'cream', (2, 2), inner=(U, 1)) for w in up_f]; sash(k, O, 'x', 9.85, *loft_w, 'paint', (2, 2), inner=(U, -1))
    # shop front: pilasters, stall board and a signboard with a cornice
    for x in (-2.95, 1.42, 3.14): k.box(O, x - .11, x + .11, -.07, 0, .45, 2.82, 'paint', skip='+y', grain='z'); k.box(O, x - .14, x + .14, -.09, 0, 2.82, 2.9, 'paint', skip='+y')
    k.box(O, -3.12, 3.3, -.1, 0, 2.9, 3.32, 'paint', skip='+y', grain='x'); k.box(O, -3.2, 3.38, -.2, 0, 3.32, 3.4, 'paint', skip='+y', grain='x'); k.box(O, show[0], show[1], -.05, .06, show[2] - .06, show[2] + .004, 'stone')
    for w in [*up_f]: k.box(O, w[0] - .1, w[1] + .1, -.06, .1, w[2] - .09, w[2] + .005, 'stone'); k.box(O, w[0] - .12, w[1] + .12, -.015, .02, w[3], w[3] + .2, 'stone', skip='+y')
    for w in (bake_w, loft_w): k.box(O, w[0] - .1, w[1] + .1, 9.9, 10.06, w[2] - .09, w[2] + .005, 'stone'); k.box(O, w[0] - .12, w[1] + .12, 9.98, 10.015, w[3], w[3] + .2, 'stone', skip='-y')
    k.box(O, loft[0] - .12, loft[1] + .12, 9.98, 10.015, loft[3], loft[3] + .2, 'stone', skip='-y')
    # loft doors, shut, with the hoist beam over the lane
    for s, a, b in ((1, -.6, -.004), (-1, .004, .6)):
        k.box(U, a, b, 9.79, 9.82, *loft[2:], 'pine', skip='+y', grain='z'); k.box(O, a, b, 9.82, 9.85, *loft[2:], 'paint', skip='-y', grain='z')
        for z in (.12, .95, 1.78): k.box(O, *sorted((a + .03, b - .03)), 9.85, 9.874, F1 + z, F1 + z + .13, 'paint', skip='-y', grain='x')
        for z in (.3, 1.6): k.box(U, *((a, a + .42) if s > 0 else (b - .42, b)), 9.765, 9.79, F1 + z, F1 + z + .05, 'iron')
        for z in (.165, 1.825): k.box(O, *((a, a + .44) if s > 0 else (b - .44, b)), 9.874, 9.882, F1 + z, F1 + z + .045, 'iron', skip='-y')
        k.box(O, *((-.6, -.555) if s > 0 else (.555, .6)), 9.85, 9.93, *loft[2:], 'cream', skip='-y', grain='z')
    k.box(O, -.555, .555, 9.85, 9.93, loft[3] - .05, loft[3], 'cream', skip='-y', grain='x'); k.box(O, loft[0] - .1, loft[1] + .1, 9.86, 10.08, loft[2] - .1, loft[2] + .004, 'stone'); k.box(O, -.03, .1, 9.882, 9.90, F1 + 1.13, F1 + 1.16, 'iron', skip='-y')
    k.box(U, -.6, .6, 9.72, 9.765, F1 + .95, F1 + 1.05, 'oak', grain='x'); k.box(O, -.07, .07, 9.83, 11.0, F2 - .45, F2 - .27, 'oak', grain='y'); k.box(U, -.07, .07, 9.0, YB + .06, F2 - .45, F2 - .27, 'oak', grain='y'); k.cyl(O, (-.05, 10.82, F2 - .56), (.05, 10.82, F2 - .56), .11, 'iron', 12); k.box(O, -.075, .075, 10.8, 10.84, F2 - .62, F2 - .42, 'iron')
    # skirtings, dado rail in the shop, door casings
    for a, b in ((-XI, DX - .62), (DX + .62, XI)): k.box(G, a, b, CW0 - .02, CW0, F0, F0 + .16, 'cream', skip='+y -x +x', grain='x')
    for s in (-1, 1): x = s * XI; k.box(G, *sorted((x, x - s * .02)), E, CW0, F0, F0 + .16, 'cream', skip='-y +y', grain='y'); k.box(U, *sorted((x, x - s * .02)), E, CW0 if s > 0 else RY - .14, F1, F1 + .16, 'cream', skip='-y +y', grain='y')
    k.box(U, RX + .14, room[0], CW0 - .02, CW0, F1, F1 + .16, 'cream', skip='+y -x +x', grain='x'); k.box(U, -XI, XI, E, E + .02, F1, F1 + .16, 'cream', skip='-y -x +x', grain='x')
    for n, h, ys in ((G, arch, ((CW0 - .025, CW0), (CW1, CW1 + .025))), (U, room, ((CW0 - .025, CW0), (CW1, CW1 + .025))), (G, street, ((E, E + .025),)), (G, back, ((YB - .025, YB),))):
        for y0, y1 in ys:
            k.box(n, h[0] - .1, h[0], y0, y1, h[2], h[3] + .1, 'cream', grain='z'); k.box(n, h[1], h[1] + .1, y0, y1, h[2], h[3] + .1, 'cream', grain='z'); k.box(n, h[0], h[1], y0, y1, h[3], h[3] + .1, 'cream', grain='x')
    return dict(street=street, back=back, show=show, bake_w=bake_w, up_f=up_f, loft=loft, loft_w=loft_w, arch=arch, room=room, hole1=hole1, hole2=hole2)


def stairs(k):
    for node, z0, z1, n, wall in (('in_ground', F0, F1, 17, 1), ('in_upper', F1, F2, 16, 0)):
        r = (z1 - z0) / n
        for i in range(n):
            y1 = SY - i * GO; y0 = y1 - GO; z = z0 + (i + 1) * r
            if i < n - 1: k.box(node, SX0, SX1 - .052, y0 - .03, y1 + .025, z - .035, z, 'oak', skip='-x', grain='x')
            k.box(node, SX0, SX1 - .052, y1 - .02, y1, z - r - .012, z - .030 if i < n - 1 else z, 'pine', skip='-x +x', grain='x')
        L = (n - 1) * GO; sl = (n - 1) * r
        for x0, x1 in ((SX1 - .05, SX1),):   # the open side's string, a leaning board
            a = [(SY + .03, z0), (SY + .03, z0 + r + .06), (SY - L, z1 + .06 - .0), (SY - L, z1 - .24)]
            fr = [(x1, y, z) for y, z in a]; bk = [(x0, y, z) for y, z in a]; ca, sa = L / math.hypot(L, sl), sl / math.hypot(L, sl); uv = [((SY - y) * ca + (z - z0) * sa, (z - z0) * ca - (SY - y) * sa) for y, z in a]
            k.face(node, fr, 'oak', uv); k.face(node, bk[::-1], 'oak', uv[::-1]); k.face(node, [fr[1], bk[1], bk[2], fr[2]], 'oak', [(0, 0), (0, .05), (L, .05), (L, 0)]); k.face(node, [fr[0], fr[3], bk[3], bk[0]], 'oak', [(0, 0), (L, 0), (L, .05), (0, .05)])
        # handrail on posts; the lower flight's space beneath is boarded in, with sacks in front
        hx = SX1 - .025
        k.box(node, hx - .045, hx + .045, SY - .05, SY + .04, z0, z0 + 1.12, 'oak', grain='z'); k.cyl(node, (hx, SY, z0 + 1.02), (hx, SY - L, z1 + .92), .026, 'oak', 8)
        for i in range(0, n - 1, 1 if n < 0 else 2): y = SY - (i + .5) * GO; z = z0 + (i + 1) * r; k.box(node, hx - .014, hx + .014, y - .014, y + .014, z, z + .95, 'oak', skip='-z +z', grain='z')
        if wall:
            low = lambda y: z0 + (SY + .03 - y) / (L + .03) * (z1 - .24 - z0) + .03      # boards up to the string, cut to its slope
            for i in range(0, 12):
                yb = SY - .30 - i * .295; ya = yb - .295; bx = SX1 - .035
                for x_, d in ((bx, 1), (bx - .02, -1)): q = [(x_, ya, z0), (x_, yb, z0), (x_, yb, low(yb)), (x_, ya, low(ya))]; k.face(node, q[::d], 'pine', [(p[2] + i * .37, p[1]) for p in q][::d])
                k.face(node, [(bx - .02, yb, z0), (bx - .02, yb, low(yb)), (bx, yb, low(yb)), (bx, yb, z0)], 'pine', [(0, 0), (.5, 0), (.5, .02), (0, .02)])
    # rails round the first-floor hole and at the head of the first flight
    n = 'in_upper'; x = SX1 + .03; ya, yb = SY - 16 * GO, SY - 3 * GO
    for y in (ya + .02, (ya + yb) / 2, yb): k.box(n, x - .04, x + .04, y - .04, y + .04, F1, F1 + 1.05, 'oak', grain='z')
    for z in (.5, .98): k.box(n, x - .022, x + .022, ya, yb, F1 + z, F1 + z + .06, 'oak', skip='-y +y', grain='y')


def _trim(k):
    """where the stair comes out on the roof the whitewash ends: a board covers the line"""
    z = F2; h = (SX0, SX1, SY - 15 * GO, SY - 3 * GO); k.box('outside', -XI, -XI + .025, h[2] - .1, YB, z - .25, z + .12, 'cream', skip='-x', grain='y')


def oven(k):
    """brick oven against the cross wall, mouth toward the table; its flue warms Bram's room above"""
    n = 'in_ground'; x0, x1, y0, y1 = -1.75, .75, CW1, 5.65; zt = F0 + 1.75; m = (-.98, -.02, F0 + .88, F0 + 1.38)
    k.wall(n, 'x', y0, y1, x0, x1, F0, zt, None, 'ovenbrick', [m, fh := (-.86, -.14, F0 + .12, F0 + .50)], 'ovenbrick', skip_reveal=True)
    for (a, b, lo, hi), deep, w in ((m, .12, 'soot'), (fh, .46, 'soot')):          # sides, top and floor of the two openings
        y = y1 - deep; k.face(n, [(a, y1, lo), (a, y, lo), (a, y, hi), (a, y1, hi)][::-1], w); k.face(n, [(b, y, lo), (b, y1, lo), (b, y1, hi), (b, y, hi)][::-1], w); k.slab(n, a, b, y, y1, lo, 'ovenbrick'); k.slab(n, a, b, y, y1, hi, 'soot', up=False)
    k.wall(n, 'y', x0, x1, y0, y1, F0, zt, 'ovenbrick', 'ovenbrick'); k.slab(n, x0, x1, y0, y1, zt, 'ovenbrick')
    k.box(n, x0 - .05, x1 + .05, y0, y1 + .05, zt, zt + .07, 'stone'); k.box(n, m[0] - .12, m[1] + .12, y1, y1 + .16, m[2] - .09, m[2], 'stone')
    def arch(xc, z, half, rise, t, N):          # a flat arch of bricks standing on end; what lies under its curve is walled up
        R = (half * half + rise * rise) / (2 * rise); zc = z + rise - R; A = math.asin(half / R); g = 2 * A / N
        for i in range(N): q = -A + g * (i + .5); w = R * g / 2 - .004; k.box(n, -w, w, y1 - .02, y1 + .014 + .004 * (i % 2), R, R + t, 'ovenbrick', skip='-y', grain='z', xf=Matrix.Translation((xc, 0, zc)) @ Matrix.Rotation(q, 4, 'Y'))
        P = [(xc + R * math.sin(-A + 2 * A * i / 10), zc + R * math.cos(-A + 2 * A * i / 10)) for i in range(11)]
        return P
    P = arch((m[0] + m[1]) / 2, m[3], (m[1] - m[0]) / 2 + .05, .085, .15, 13)
    for a_, b_ in ((m[0] - .045, m[0]), (m[1], m[1] + .045)): k.box(n, a_, b_, y1 - .02, y1 + .012, m[2], m[3] + .03, 'iron', skip='-y', grain='z')          # an iron frame round the mouth
    k.box(n, m[0] - .045, m[1] + .045, y1 - .02, y1 + .012, m[3] + .001, m[3] + .045, 'iron', skip='-y', grain='x')
    arch(-.5, fh[3], .41, .07, .13, 11); k.box(n, fh[0], fh[1], y1 - .03, y1 + .008, fh[3] - .024, fh[3], 'iron', grain='x')
    k.box(n, -1.3, .3, CW1, 5.0, zt + .07, F1 - .06, 'ovenbrick', skip='-z +z -y')   # flue
    # inside: soot-black vault with an ember bed at the back
    V = 7; xs = [m[0] - .5 + (m[1] - m[0] + 1.0) * i / V for i in range(V + 1)]; h = lambda x: m[2] + .02 + .5 * math.sqrt(max(0, 1 - ((x + .5) / 1.02) ** 2))
    for a, b in zip(xs, xs[1:]): k.face(n, [(a, y0 + .1, h(a)), (b, y0 + .1, h(b)), (b, y1 - .12, h(b)), (a, y1 - .12, h(a))], 'soot'); k.face(n, [(a, y0 + .1, m[2]), (b, y0 + .1, m[2]), (b, y0 + .1, h(b)), (a, y0 + .1, h(a))][::-1], 'soot')
    k.face(n, [(xs[0], y0 + .1, m[2]), (xs[-1], y0 + .1, m[2]), (xs[-1], y1 - .1, m[2]), (xs[0], y1 - .1, m[2])], 'ovenbrick')
    fx0, fx1, fz0, fz1, fy = *fh, y1 - .46; k.face(n, [(fx0, fy, fz0), (fx1, fy, fz0), (fx1, fy, fz1), (fx0, fy, fz1)][::-1], 'soot'); q_ = random.Random(8)
    def lump(x, y, z, s_, mat):          # a coal: a squashed ball with corners
        T = [(math.sin(p) * math.cos(t + p), math.sin(p) * math.sin(t + p), math.cos(p)) for p in (1.1, 2.0) for t in [math.tau * i / 5 for i in range(5)]]; T = [Vector((x, y, z)) + Vector(v) * s_ * q_.uniform(.8, 1.15) for v in T]; up, dn = Vector((x, y, z + s_ * .8)), Vector((x, y, z - s_ * .7))
        for i in range(5): j = (i + 1) % 5; k.face(n, [T[i], T[j], up], mat); k.face(n, [T[5 + i], T[5 + j], T[j], T[i]], mat); k.face(n, [T[5 + j], T[5 + i], dn], mat)
    for i in range(34): lump(q_.uniform(fx0 + .07, fx1 - .07), q_.uniform(fy + .07, y1 - .14), fz0 + q_.uniform(.012, .05), q_.uniform(.020, .038), 'soot')
    for a, b, e in (((-.76, fy + .1, fz0 + .09), (-.24, fy + .17, fz0 + .10), 1), ((-.72, fy + .28, fz0 + .09), (-.22, fy + .21, fz0 + .095), 0), ((-.62, fy + .13, fz0 + .165), (-.34, fy + .27, fz0 + .175), 1)): k.cyl(n, a, b, .042, 'soot', 10, .036)
    for x0_, x1_, y_, h_ in ((-.84, -.30, .30, .34), (-.70, -.16, .19, .30)): k.face('flame_ground', [(x0_, fy + y_, fz0 + .02), (x1_, fy + y_, fz0 + .02), (x1_, fy + y_, fz0 + .02 + h_), (x0_, fy + y_, fz0 + .02 + h_)], 'flame', [(0, 0), (1, 0), (1, 1), (0, 1)])
    k.face('flame_ground', [(fx0 + .03, fy + .02, fz0 + .03), (fx1 - .03, fy + .02, fz0 + .03), (fx1 - .03, y1 - .1, fz0 + .022), (fx0 + .03, y1 - .1, fz0 + .022)], 'flame', [(2, 0), (3, 0), (3, .55), (2, .55)])          # uv.x over 2: the glowing bed
    for s, name, a in ((1, 'oven_door_l', m[0]), (-1, 'oven_door_r', m[1])):
        w = (m[1] - m[0]) / 2; k.node(name, (a, y1 + .012, m[2]), dict(use='open', joint='hinge', axis=[0, 1, 0], closed_deg=0, open_deg=115 * s, what='oven door'))
        k.box(name, *sorted((a, a + s * (w - .004))), y1 + .001, y1 + .024, m[2] + .004, m[3], 'iron'); k.box(name, *sorted((a - s * .02, a + s * .3)), y1 + .024, y1 + .032, m[2] + .1, m[2] + .135, 'iron'); k.box(name, *sorted((a - s * .02, a + s * .3)), y1 + .024, y1 + .032, m[3] - .13, m[3] - .095, 'iron')
        hx = a + s * (w - .075); hz = m[2] + .25; k.cyl(name, (hx, y1 + .024, hz), (hx, y1 + .034, hz), .028, 'steel', 14); c = [(hx + .042 * math.sin(math.tau * i / 12), y1 + .046, hz - .04 - .042 * math.cos(math.tau * i / 12)) for i in range(12)]; [k.cyl(name, p, q, .0055, 'steel', 6, caps=False) for p, q in zip(c, c[1:] + c[:1])]
        for x_ in (.04, .15, .26): [k.cyl(name, (a + s * x_, y1 + .032, z), (a + s * x_, y1 + .038, z), .009, 'iron', 7) for z in (m[2] + .1175, m[3] - .1125)]
        k.box(name, *sorted((a + s * .02, a + s * (w - .03))), y1 + .024, y1 + .029, m[3] - .045, m[3] - .02, 'iron'); k.box(name, *sorted((a + s * .02, a + s * (w - .03))), y1 + .024, y1 + .029, m[2] + .03, m[2] + .055, 'iron')
        if s < 0: k.box(name, m[0] + w - .05, m[0] + w + .05, y1 + .026, y1 + .036, m[2] + .37, m[2] + .395, 'steel')          # the latch bar
    # chimney breast upstairs and stack over the roof
    k.box('in_upper', -1.3, .3, CW0 - .3, CW0, F1, F2 - .22, 'plaster', skip='-z +z +y'); k.box('outside', -1.05, .05, 3.25, 3.95, F2, 8.3, 'ovenbrick', skip='-z', grain=None); k.box('outside', -1.12, .12, 3.18, 4.02, 8.3, 8.44, 'stone')
    for x in (-.78, -.22): k.cyl('outside', (x, 3.6, 8.44), (x, 3.6, 8.82), .13, 'clay', 16, .11); k.cyl('outside', (x, 3.6, 8.82), (x, 3.6, 8.88), .135, 'clay', 16, .13)


def rail(k, n, x0, x1, y0, y1, z, posts):
    """open rail, thin enough for the camera to look through"""
    for x, y in posts: k.box(n, x - .025, x + .025, y - .025, y + .025, z, z + 1.05, 'oak', skip='-z', grain='z')
    for h in (.5, .98): k.box(n, x0 - .02, x1 + .02, y0 - .02, y1 + .02, z + h, z + h + .05, 'oak', grain='y' if y1 - y0 > x1 - x0 else 'x')


def roof(k, H):
    """a flat roof to stand on along the whole street side, a strip of it back to the lane, tiles over the rest"""
    n = 'outside'; h2 = H['hole2']; k.slab(n, -XI, XI, E, PY, F2, 'lead', [h2]); k.slab(n, -XI, PX, PY, YB, F2, 'lead', [h2])
    # parapet: inside faces, coping, a string course on the street
    k.wall(n, 'x', .15, E, -XI, XI, F2, TOP, None, 'render'); k.wall(n, 'x', YB, 9.85, -XI, PX, F2, TOP, 'render', None)
    for s_ in (-1, 1): c0, c1 = sorted((s_ * XI, s_ * X)); k.wall(n, 'y', c0, c1, E, YB if s_ < 0 else PY, F2, TOP, *((None, 'render') if s_ < 0 else ('render', None)))
    for b in ((-X - .04, X + .04, -.04, E + .03), (-X - .04, -XI + .03, E + .03, 10.04), (XI - .03, X + .04, E + .03, PY), (-XI + .03, PX, YB - .03, 10.04)): k.box(n, *b, TOP, TOP + .07, 'stone')
    k.box(n, -X, X, -.07, 0, F2 - .12, F2 + .02, 'stone', skip='+y', grain='x'); k.cyl(n, (-3.3, -.08, F2 - .12), (-3.3, -.08, -.1), .045, 'iron', 8); [k.box(n, -3.36, -3.24, -.135, 0, z, z + .035, 'iron', skip='+y') for z in (1.2, 2.6, 4.6)]; k.box(n, -3.4, -3.2, -.16, 0, F2 - .3, F2 - .12, 'iron', skip='+y')
    # tiled part, ridge along the street
    ym, o = (PY + 10) / 2, .16; hr = EV + (10 - PY) / 2; k.wall(n, 'x', PY, PY + .15, PX, XI, F2, EV, 'render', None); k.wall(n, 'y', PX, PX + .15, PY, 10, F2, EV, 'render', None); k.face(n, [(PX, YB, EV), (PX, 10, EV), (PX, 10, TOP), (PX, YB, TOP)], 'render')
    for x, s_ in ((PX, -1), (X, 1)):
        g = [(x, PY, EV), (x, 10, EV), (x, ym, hr)]; k.face(n, g if s_ > 0 else g[::-1], 'render')
    x0, x1 = PX - .08, X + .08; L = math.hypot(ym - PY + o, hr - EV + o)
    for y, s_ in ((PY - o, 1), (10 + o, -1)):
        q = [(x0, y, EV - o), (x1, y, EV - o), (x1, ym, hr), (x0, ym, hr)]; up = [(a, b, c + .09) for a, b, c in q]; uv = [(x0, 0), (x1, 0), (x1, L), (x0, L)]
        k.face(n, up[::s_], 'tiles', uv[::s_]); k.face(n, q[::-s_], 'pine', uv[::-s_]); k.face(n, [q[0], q[1], up[1], up[0]][::s_], 'tiles', [(x0, 0), (x1, 0), (x1, .09), (x0, .09)][::s_])
        k.face(n, [q[1], q[2], up[2], up[1]][::s_], 'cream', [(0, 0), (L, 0), (L, .09), (0, .09)][::s_]); k.face(n, [q[3], q[0], up[0], up[3]][::s_], 'cream', [(L, 0), (0, 0), (0, .09), (L, .09)][::s_])
    k.box(n, x0, x1, ym - .09, ym + .09, hr + .05, hr + .13, 'tiles', grain='x'); k.cyl(n, (x0, 10 + o + .05, EV - o + .0), (x1, 10 + o + .05, EV - o + .0), .058, 'iron', 10); [k.box(n, x_ - .012, x_ + .012, 10 + o - .06, 10 + o + .115, EV - o - .068, EV - o - .05, 'iron') for x_ in (-.4, .8, 2.0, 3.2)]
    # the stairs come up in the open under a little tiled roof on posts: nothing solid beside or behind you
    x, ya, yb = SX1 + .045, h2[2] + .15, h2[3] + .06; rail(k, n, x, x, ya, yb, F2, [(x, y) for y in (ya, (2 * ya + yb) / 3, (ya + 2 * yb) / 3, yb)]); rail(k, n, SX0, x, yb, yb, F2, [((SX0 + x) / 2, yb)])
    a, b = 4.3, 8.0; xa, xb = -X - .1, SX1 + .28; za, zb = F2 + 2.12, F2 + 2.55; lift = lambda q: [(p[0], p[1], p[2] + .08) for p in q]
    q = [(xa, a, za), (xb, a, zb), (xb, b, zb), (xa, b, za)]; W = math.hypot(xb - xa, zb - za); uv = [(a, 0), (a, W), (b, W), (b, 0)]
    k.face(n, lift(q), 'tiles', uv); k.face(n, q[::-1], 'pine', [(p[1], p[0]) for p in q[::-1]])
    for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)): k.face(n, [q[i], q[j], lift([q[j]])[0], lift([q[i]])[0]], 'paint', [(0, 0), (math.dist(q[i], q[j]), 0), (math.dist(q[i], q[j]), .08), (0, .08)])
    zt = lambda x: za + (zb - za) * (x - xa) / (xb - xa)
    for y in (a + .12, b - .12):
        k.box(n, SX1 + .12, SX1 + .19, y - .035, y + .035, F2, zt(SX1 + .12), 'paint', skip='-z +z', grain='z'); k.box(n, -3.38, -3.31, y - .035, y + .035, TOP + .07, zt(-3.38), 'paint', skip='-z +z', grain='z')
        w = [(xa + .04, za - .07), (xb - .04, zb - .07), (xb - .04, zb), (xa + .04, za)]; P = lambda d: [(p[0], y + d, p[1]) for p in w]; k.face(n, P(-.03), 'paint', [(p[0], p[1]) for p in w]); k.face(n, P(.03)[::-1], 'paint', [(p[0], p[1]) for p in w][::-1]); k.face(n, [P(.03)[0], P(.03)[1], P(-.03)[1], P(-.03)[0]], 'paint'); k.face(n, [P(.03)[0], P(-.03)[0], P(-.03)[3], P(.03)[3]], 'paint'); k.face(n, [P(-.03)[1], P(.03)[1], P(.03)[2], P(-.03)[2]], 'paint')
    for x in (-2.9, SX1 + .1): k.box(n, x - .03, x + .03, a + .04, b - .04, zt(x) - .1, zt(x) - .02, 'paint', grain='y')
    # a bench against the warm chimney, facing the street; the washing line at the back
    k.box(n, -1.25, .25, 2.72, 3.08, F2 + .42, F2 + .46, 'pine', grain='x'); [k.box(n, x, x + .06, 2.76, 3.04, F2, F2 + .42, 'pine', grain='z') for x in (-1.12, .06)]
    for x in (.45, 3.0): k.box(n, x - .035, x + .035, 6.03, 6.1, F2, F2 + 2.1, 'pine', grain='z')
    k.cyl(n, (.45, 6.06, F2 + 2.0), (3.0, 6.06, F2 + 1.97), .005, 'rope', 4, caps=False)


def things(k):
    """the bakery's own furniture that no shop sells ready made"""
    n = 'in_ground'
    # counter: panelled front, a flap at the passage end
    x0, x1, y0, y1, h = -2.45, .95, 1.75, 2.35, F0 + .94
    k.box(n, x0 - .06, x1 + .03, y0 - .06, y1 + .03, h - .045, h, 'oak', grain='x'); k.box(n, x0, x1, y0, y0 + .03, F0 + .08, h - .045, 'paint', grain='z'); [k.box(n, a_, a_ + .062, y0 - .022, y0 + .05, F0, h - .045, 'paint', grain='z') for a_ in (x0 - .006, x1 - .056)]; k.box(n, x0, x0 + .03, y0 + .031, y1, F0, h - .045, 'paint', grain='z'); k.box(n, x1 - .03, x1, y0 + .031, y1, F0, h - .045, 'paint', grain='z'); k.box(n, x0 + .031, x1 - .031, y0 + .02, y0 + .04, F0, F0 + .08, 'oak', grain='x')
    m = 5; w = (x1 - x0) / m
    for i in range(m + 1): x = x0 + i * w; k.box(n, max(x0, x - .05), min(x1, x + .05), y0 - .018, y0, F0 + .08, h - .045, 'paint', skip='+y', grain='z')
    for z0, z1 in ((F0 + .08, F0 + .2), (h - .15, h - .045)): k.box(n, x0 + .002, x1 - .002, y0 - .016, y0, z0, z1, 'paint', skip='+y', grain='x')
    k.box(n, x0 + .03, x1 - .03, y0 + .04, y1 - .02, F0 + .45, F0 + .475, 'pine', grain='x')
    # bread shelves behind it, and the window display
    for z in (.5, .92, 1.34, 1.76, 2.18): k.box(n, -2.69, 1.19, CW0 - .36, CW0 - .02, F0 + z, F0 + z + .028, 'oak', grain='x')
    for x in (-2.7, -1.4, -.1, 1.17): k.box(n, x, x + .03, CW0 - .375, CW0 - .018, F0, F0 + 2.3, 'oak', grain='z')
    k.box(n, -2.75, 1.25, E, .78, .72, .75, 'oak', grain='x'); k.box(n, -2.75, 1.25, .74, .76, F0, .72, 'paint', grain='z'); k.box(n, 1.222, 1.25, E, .739, F0, .72, 'paint', grain='z'); k.box(n, 1.20, 1.256, .715, .768, F0, .72, 'paint', grain='z'); k.box(n, -2.75, 1.20, .76, .772, F0, F0 + .12, 'paint', skip='-y', grain='x'); k.box(n, -2.75, 1.20, .76, .772, .62, .72, 'paint', skip='-y', grain='x')
    # the till box and the chimneys of the two lamps
    k.box(n, .38, .72, 2.0, 2.28, h, h + .10, 'oak', grain='x', skip='-z'); k.box(n, .37, .73, 1.99, 2.29, h + .10, h + .118, 'oak', grain='x'); k.cyl(n, (.55, 2.27, h + .055), (.55, 2.31, h + .055), .012, 'iron', 8)
    for g, x, y, z in ((n, .86, 2.2, h), ('in_upper', -.36, .62, F1 + .8)):
        for a, b, p, q in ((.200, .225, .024, .034), (.225, .255, .034, .036), (.255, .30, .036, .024), (.30, .43, .024, .021)): k.cyl(g, (x, y, z + a), (x, y, z + b), p, 'glass', 14, q, caps=False)
    # dough trough on legs, and the long table
    tx0, tx1, ty0, ty1 = -1.55, .15, 9.05, 9.62; z0, z1 = F0 + .5, F0 + .86
    V = lambda x, y, z: (x, y, z); a = .09
    k.face(n, [V(tx0 + a, ty0 + a, z0), V(tx1 - a, ty0 + a, z0), V(tx1, ty0, z1), V(tx0, ty0, z1)], 'pine'); k.face(n, [V(tx1 - a, ty1 - a, z0), V(tx0 + a, ty1 - a, z0), V(tx0, ty1, z1), V(tx1, ty1, z1)], 'pine')
    k.face(n, [V(tx0 + a, ty1 - a, z0), V(tx0 + a, ty0 + a, z0), V(tx0, ty0, z1), V(tx0, ty1, z1)], 'pine'); k.face(n, [V(tx1 - a, ty0 + a, z0), V(tx1 - a, ty1 - a, z0), V(tx1, ty1, z1), V(tx1, ty0, z1)], 'pine')
    for q in (((tx0 + a, ty0 + a, z0), (tx1 - a, ty0 + a, z0), (tx1, ty0, z1), (tx0, ty0, z1)), ((tx1 - a, ty1 - a, z0), (tx0 + a, ty1 - a, z0), (tx0, ty1, z1), (tx1, ty1, z1)), ((tx0 + a, ty1 - a, z0), (tx0 + a, ty0 + a, z0), (tx0, ty0, z1), (tx0, ty1, z1)), ((tx1 - a, ty0 + a, z0), (tx1 - a, ty1 - a, z0), (tx1, ty1, z1), (tx1, ty0, z1))): k.face(n, q[::-1], 'pine')
    for b_ in ((tx0 - .02, tx1 + .02, ty0 - .02, ty0 + .02), (tx0 - .02, tx1 + .02, ty1 - .02, ty1 + .02), (tx0 - .02, tx0 + .02, ty0 + .02, ty1 - .02), (tx1 - .02, tx1 + .02, ty0 + .02, ty1 - .02)): k.box(n, *b_, z1 - .01, z1 + .028, 'pine', grain='x' if b_[1] - b_[0] > .1 else 'y')
    k.box(n, tx1 - .62, tx1 + .02, ty0 - .02, ty1 + .02, z1 + .029, z1 + .052, 'pine', grain='y')          # the lid, pushed to one side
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


def EWER(f, mat):
    """white enamel jug with a dark rim"""
    return f.lathe('ewer', [(.001, .012), (.05, 0), (.055, .012), (.092, .07), (.098, .12), (.075, .20), (.052, .25), (.058, .30), (.066, .315), (.060, .315), (.050, .27), (.001, .20)], [mat('enamel'), mat('enamelrim')], 24, [0, 0, 0, 0, 0, 0, 0, 1, 1, 0, 0], [([(.056, 0, .285), (.10, 0, .29), (.128, 0, .24), (.125, 0, .17), (.092, 0, .12)], .0075, 1)])


def life(k):
    """signs that someone works and lives here: scales and prices, a tool rail, the hoist, a flour bin, curtains, a washstand, a shelf"""
    n = 'in_ground'; h = F0 + .94; r = random.Random(12)
    # balance on the counter, paper and twine beside it
    x, y = -.42, 2.1; k.box(n, x - .17, x + .17, y - .08, y + .08, h, h + .035, 'oak', grain='x', skip='-z'); k.cyl(n, (x, y, h + .035), (x, y, h + .36), .012, 'brass', 10, .008); k.cyl(n, (x, y, h + .36), (x, y, h + .39), .016, 'brass', 10); k.cyl(n, (x - .23, y, h + .345), (x + .23, y, h + .355), .007, 'brass', 8)
    for s_ in (-1, 1):
        px, pz = x + s_ * .22, h + .10 + s_ * .006; k.cyl(n, (px, y, pz - .006), (px, y, pz + .004), .03, 'brass', 24, .062); k.cyl(n, (px, y, pz + .004), (px, y, pz + .014), .062, 'brass', 24, .078, caps=False); k.cyl(n, (px, y, pz + .006), (px, y, pz + .007), .07, 'brass', 24)
        for i in range(3): t = math.tau * i / 3 + .4; k.cyl(n, (px + .07 * math.cos(t), y + .07 * math.sin(t), pz + .012), (px, y, h + .345 + s_ * .005), .0018, 'brass', 4, caps=False)
    for i, q in enumerate((.018, .015, .012, .010)): (k.cyl(n, (x - .11 + i * .045, y - .115, h), (x - .11 + i * .045, y - .115, h + q * 1.7), q, 'brass', 14), k.cyl(n, (x - .11 + i * .045, y - .115, h + q * 1.7), (x - .11 + i * .045, y - .115, h + q * 2.5), q * .35, 'brass', 10, q * .5))
    for i in range(5): k.box(n, -1.70 + r.uniform(-.004, .004), -1.45 + r.uniform(-.004, .004), 1.92, 2.20, h + i * .007, h + i * .007 + .006, 'card', skip='-z')
    k.cyl(n, (-1.575, 2.06, h + .036), (-1.575, 2.06, h + .125), .040, 'twine', 18, .026); k.cyl(n, (-1.575, 2.06, h + .125), (-1.575, 2.06, h + .15), .008, 'oak', 8)
    # price cards along the shelves
    for x, z in ((-2.05, 1.76), (-.72, 1.76), (.55, 1.76), (-2.05, 1.34), (-.72, 1.34), (.55, 1.34)): k.box(n, x - .055, x + .055, CW0 - .372, CW0 - .361, F0 + z - .034, F0 + z + .036, 'card')
    k.box(n, 1.235, 1.725, CW0 - .03, CW0 - .012, F0 + 1.12, F0 + 1.82, 'slate', skip='+y'); [k.box(n, *b_, CW0 - .04, CW0, *z_, 'oak', skip='+y', grain=g_) for b_, z_, g_ in (((1.21, 1.75), (F0 + 1.80, F0 + 1.845), 'x'), ((1.21, 1.75), (F0 + 1.095, F0 + 1.14), 'x'), ((1.21, 1.25), (F0 + 1.14, F0 + 1.80), 'z'), ((1.71, 1.75), (F0 + 1.14, F0 + 1.80), 'z'))]
    x = -XI; k.box(n, x, x + .22, 1.0, 2.55, F0 + 1.52, F0 + 1.548, 'oak', skip='-x', grain='y'); [k.box(n, x, x + .18, y, y + .025, F0 + 1.36, F0 + 1.52, 'oak', skip='-x', grain='x') for y in (1.18, 2.34)]
    for y, q, H_, m_ in ((1.16, .062, .19, 'enamel'), (1.33, .062, .19, 'enamel'), (1.49, .055, .15, 'enamel'), (1.86, .075, .10, 'clay'), (2.06, .07, .13, 'clay'), (2.32, .05, .17, 'brass')): k.cyl(n, (x + .11, y, F0 + 1.548), (x + .11, y, F0 + 1.548 + H_), q, m_, 16, q * .97); k.cyl(n, (x + .11, y, F0 + 1.548 + H_), (x + .11, y, F0 + 1.564 + H_), q * 1.05, 'enamelrim' if m_ == 'enamel' else m_, 16, q * .98); k.cyl(n, (x + .11, y, F0 + 1.564 + H_), (x + .11, y, F0 + 1.582 + H_), .012, 'enamelrim' if m_ != 'brass' else m_, 8)
    for i in range(6): k.box(n, x + .012 + i * .006, x + .017 + i * .006, 2.72 + i * .004, 2.92 + i * .003, F0 + 1.12 - i * .006, F0 + 1.42 - i * .004, 'card', skip='-x')
    k.cyl(n, (x, 2.82, F0 + 1.40), (x + .07, 2.82, F0 + 1.415), .004, 'iron', 6)
    # rail with rolling pins, a sieve and scoops on the bakehouse wall
    x = XI; k.box(n, x - .03, x, 6.9, 8.7, F0 + 1.62, F0 + 1.72, 'oak', skip='+x', grain='y')
    for y in (7.0, 7.25, 7.5, 7.75, 8.1, 8.5): k.cyl(n, (x - .03, y, F0 + 1.665), (x - .125, y, F0 + 1.69), .009, 'pine', 8)
    for y, L in ((7.0, .42), (7.25, .36)): k.cyl(n, (x - .075, y, F0 + 1.60), (x - .075, y, F0 + 1.60 - L), .031, 'pine', 12); [k.cyl(n, (x - .075, y, z), (x - .075, y, z + d), .012, 'pine', 8, .009) for z, d in ((F0 + 1.60, .085), (F0 + 1.60 - L, -.085))]
    sy, sz, m_ = 7.5, F0 + 1.506, 28; C = lambda q, d: [(x - d, sy + q * math.cos(math.tau * i / m_), sz + q * math.sin(math.tau * i / m_)) for i in range(m_)]; O_, I_, K_ = [C(.186, d) for d in (.02, .105)], [C(.176, d) for d in (.02, .105)], C(.176, .07)
    for i in range(m_):
        j = (i + 1) % m_; w = .186 * math.tau / m_; uv = [(i * w, 0), (j * w if j else m_ * w, 0), (j * w if j else m_ * w, .085), (i * w, .085)]
        for q, u_ in (([O_[0][i], O_[0][j], O_[1][j], O_[1][i]], uv), ([I_[1][i], I_[1][j], I_[0][j], I_[0][i]], uv[::-1]), ([O_[1][i], O_[1][j], I_[1][j], I_[1][i]], [(i * w, 0), (uv[1][0], 0), (uv[1][0], .01), (i * w, .01)])):
            v = [Vector(p) for p in q]; c = sum(v, Vector()) / 4; f_ = (v[1] - v[0]).cross(v[2] - v[0]); want = Vector((0, c.y - sy, c.z - sz)) * (1 if q[0] in O_[0] else -1) if q[2] not in I_[1] or q[0] in I_[1] else Vector((-1, 0, 0)); k.face(n, q if f_.dot(want) > 0 else q[::-1], 'pine', u_ if f_.dot(want) > 0 else u_[::-1])
    k.face(n, K_[::-1] if (Vector(K_[1]) - Vector(K_[0])).cross(Vector(K_[2]) - Vector(K_[0])).x > 0 else K_, 'wire')
    # ---- loft: hoist wheel under the beam, rope and hook, the flour bin with its chute down to the trough
    n = 'in_upper'; z = F2 - .36; k.cyl(n, (-.045, 9.28, z), (.045, 9.28, z), .13, 'oak', 18); k.cyl(n, (-.02, 9.28, z), (.02, 9.28, z), .137, 'iron', 18); [k.box(n, x_ - .012, x_ + .012, 9.26, 9.30, z - .02, F2 - .06, 'iron') for x_ in (-.06, .06)]
    k.cyl(n, (0, 9.145, z), (.03, 9.14, F1 + 1.25), .011, 'rope', 6); k.cyl(n, (.03, 9.14, F1 + 1.25), (.03, 9.14, F1 + 1.17), .02, 'iron', 8); k.cyl(n, (.03, 9.14, F1 + 1.17), (.06, 9.14, F1 + 1.10), .008, 'iron', 6); k.cyl(n, (.06, 9.14, F1 + 1.10), (.02, 9.14, F1 + 1.07), .008, 'iron', 6)
    for i in range(3):
        c = [(-.75 + (.15 - i * .012) * math.cos(math.tau * j / 14), 9.35 + (.15 - i * .012) * math.sin(math.tau * j / 14), F1 + .012 + i * .02) for j in range(14)]
        for a, b in zip(c, c[1:] + c[:1]): k.cyl(n, a, b, .011, 'rope', 5, caps=False)
    x0, x1, y0, y1, zt = .95, 1.95, 4.12, 4.72, F1 + .82
    x0, x1, y0, y1 = 2.72, XI, 4.30, 5.25       # flour bin in the corner by the wall, lid up
    k.box(n, x0, x0 + .025, y0, y1, F1, zt - .16, 'pine', grain='y'); k.box(n, x0 + .026, x1, y0, y0 + .025, F1, zt - .16, 'pine', grain='x'); k.box(n, x0 + .026, x1, y1 - .025, y1, F1, zt - .16, 'pine', grain='x')
    for y in (y0 + .001, y1 - .04): k.box(n, x0 - .02, x0 + .02, y, y + .04, F1, zt - .16, 'oak', grain='z')
    k.box(n, x0 - .022, x0 + .03, y0 - .01, y1 + .01, zt - .16, zt - .13, 'oak', grain='y'); g = 7; f = lambda i, j: F1 + .50 + .10 * math.sin(math.pi * i / g) * math.sin(math.pi * j / g) + .012 * math.sin(i * 2.3 + j * 1.7)
    X_ = lambda i: x0 + .026 + (x1 - x0 - .026) * i / g; Y_ = lambda j: y0 + .026 + (y1 - y0 - .052) * j / g
    for i in range(g):
        for j in range(g): k.face(n, [(X_(i), Y_(j), f(i, j)), (X_(i + 1), Y_(j), f(i + 1, j)), (X_(i + 1), Y_(j + 1), f(i + 1, j + 1)), (X_(i), Y_(j + 1), f(i, j + 1))], 'flour')
    k.box(n, x1 - .03, x1 - .004, y0 + .026, y1 - .026, F1, zt - .135, 'pine', grain='y'); [k.box(n, x1 - .05, x1 - .028, y, y + .05, zt - .19, zt - .06, 'iron') for y in (y0 + .30, y1 - .35)]
    k.box(n, x1 - .03, x1 - .005, y0, y1, zt - .135, zt + .62, 'pine', skip='+x', grain='y'); k.box(n, x1 - .045, x1 - .03, y0 + .15, y0 + .22, zt - .14, zt + .60, 'oak', grain='z'); k.box(n, x1 - .045, x1 - .03, y1 - .22, y1 - .15, zt - .14, zt + .60, 'oak', grain='z')
    # ---- Bram's room: washstand, a shelf with books, pegs, a picture, curtain rods, a rug
    x0, x1, y0, y1, h = 2.72, XI, 1.55, 2.45, F1 + .80; k.box(n, x0, x1, y0, y1, F1 + .10, h, 'oak', skip='-z +x', grain='y'); k.box(n, x0 - .03, x1, y0 - .03, y1 + .03, h, h + .025, 'marble', skip='+x'); k.box(n, x1 - .025, x1, y0 - .03, y1 + .03, h + .025, h + .22, 'marble', skip='+x -z')
    for y in (y0 + .02, y1 - .08): k.box(n, x0 + .01, x0 + .07, y, y + .06, F1, F1 + .10, 'oak', grain='z')
    for i, (za, zb) in enumerate(((.13, .33), (.35, .55), (.57, .77))): k.box(n, x0 - .014, x0, y0 + .03, y1 - .03, F1 + za, F1 + zb, 'oak', skip='+x', grain='y'); [k.cyl(n, (x0 - .014, y, F1 + (za + zb) / 2), (x0 - .038, y, F1 + (za + zb) / 2), .013, 'brass', 8, .017) for y in (y0 + .22, y1 - .22)]
    k.box(n, x1 - .02, x1, 1.78, 2.22, F1 + 1.32, F1 + 1.86, 'oak', skip='+x', grain='z'); k.box(n, x1 - .024, x1 - .02, 1.82, 2.18, F1 + 1.36, F1 + 1.82, 'mirror', skip='+x')
    y = E; k.box(n, -.62, .62, y, y + .19, F1 + 1.42, F1 + 1.445, 'oak', grain='x', skip='-y'); [k.box(n, x, x + .02, y, y + .15, F1 + 1.26, F1 + 1.42, 'oak', skip='-y', grain='z') for x in (-.52, .5)]
    x = -.5
    for i in range(9): w, q = r.uniform(.022, .045), r.uniform(.17, .23); k.box(n, x, x + w, y + .03, y + .16, F1 + 1.445, F1 + 1.445 + q, ('book', 'oak', 'twine')[i % 3], skip='-z -y'); x += w + .002
    k.box(n, .42, 1.32, CW0 - .02, CW0, F1 + 1.62, F1 + 1.70, 'oak', skip='+y', grain='x'); [k.cyl(n, (x, CW0 - .02, F1 + 1.655), (x, CW0 - .09, F1 + 1.68), .009, 'brass', 6) for x in (.55, .87, 1.19)]
    for a, b in ((-2.25, -1.15), (1.15, 2.25)): k.cyl(n, (a - .16, E + .06, F1 + 2.42), (b + .16, E + .06, F1 + 2.42), .009, 'brass', 8); [k.cyl(n, (x, E, F1 + 2.42), (x, E + .06, F1 + 2.42), .006, 'brass', 6, caps=False) for x in (a - .12, b + .12)]
    k.box(n, -1.45, -.55, 1.35, 2.75, F1 + .002, F1 + .012, 'rug', skip='-z', grain='y'); [k.box(n, -1.45, -.55, a, a + .05, F1 + .003, F1 + .0135, 'ember2', skip='-z') for a in (1.45, 2.6)]


def colliders(k, H):
    B = k.col; T = .1
    for r, f, c in (('shop', F0, F1 - .22), ('bakehouse', F0, F1 - .22)): pass
    # walls (outside ring split at the doors)
    for (y0, y1, h, r) in ((0, E, H['street'], 'shop'), (YB, 10, H['back'], 'bakehouse')): B(r, -X, h[0], y0, y1, 0, F1); B(r, h[1], X, y0, y1, 0, F1); B(r, h[0], h[1], y0, y1, h[3], F1)
    for s in (-1, 1): x0, x1 = sorted((s * XI, s * X)); B('shop', x0, x1, E, CW1, 0, F1); B('bakehouse', x0, x1, CW1, YB, 0, F1); B('bram_room', x0, x1, 0, CW1, F1, F2); B('loft', x0, x1, CW1, YB, F1, F2); B('terrace', x0, x1, 0, 10, F2, TOP + .07)
    a = H['arch']; B('shop', -XI, a[0], CW0, CW1, F0, F1); B('shop', a[1], XI, CW0, CW1, F0, F1); B('shop', a[0], a[1], CW0, CW1, a[3], F1)
    d = H['room']; B('bram_room', RX, d[0], CW0, CW1, F1, F2); B('bram_room', d[1], XI, CW0, CW1, F1, F2); B('bram_room', d[0], d[1], CW0, CW1, d[3], F2); B('bram_room', -XI, RX + .14, RY - .14, RY, F1, F2); B('bram_room', RX, RX + .14, RY, CW0, F1, F2)
    B('bram_room', -X, X, 0, E, F1, F2); B('loft', -X, X, YB, 10, F1, F2); B('terrace', -XI, XI, 0, E, F2, TOP + .07); B('terrace', -XI, PX, YB, 10, F2, TOP + .07); B('terrace', PX, X, PY, 10, F2, F2 + 1.9); B('terrace', -1.05, .05, 3.25, 3.95, F2, F2 + 2.7)
    # floors, with the stair hole left open
    B('shop', -XI, XI, 0, CW1, F0 - .2, F0); B('bakehouse', -XI, XI, CW1, 10, F0 - .2, F0); B('bakehouse', DX - .72, DX + .72, 10, 10.75, -.3, F0); B('bakehouse', DX - .72, DX + .72, 10.75, 11.1, -.3, .015); B('shop', DX - .5, DX + .5, 0, E, 0, F0); B('bram_room', -XI, XI, E, CW1, F1 - .2, F1); B('terrace', -XI, XI, E, CW1, F2 - .2, F2)
    for r, z, h in (('loft', F1, H['hole1']), ('terrace', F2, H['hole2'])): B(r, h[1], XI, CW1, YB, z - .2, z); B(r, SX0, h[1], CW1, h[2], z - .2, z); B(r, SX0, h[1], h[3], YB, z - .2, z)
    k.ramp('bakehouse', SX0, SX1, SY + .0, F0 + .0, SY - 16 * GO, F1); k.ramp('loft', SX0, SX1, SY, F1, SY - 15 * GO, F2)
    # boarding under the lower flight is solid; banisters and rails are `thin`: they stop feet, not the camera
    B('bakehouse', SX1 - .06, SX1, SY - 16 * GO, SY - 1.2, F0, F0 + .8)
    for z0, n in ((F0, 16), (F1, 15)):
        for i in range(0, n, 2): y1 = SY - i * GO; zz = z0 + i * .1825; B('thin', SX1 - .05, SX1, y1 - 2 * GO, y1, zz, zz + 1.2)
    for z, h in ((F1, H['hole1']), (F2, H['hole2'])): B('thin', SX1, SX1 + .07, h[2] + .12, h[3], z, z + 1.05)
    B('thin', SX0, SX1 + .07, H['hole2'][3], H['hole2'][3] + .1, F2, F2 + 1.05)
    # things that stand in the way
    B('shop', -2.51, .98, 1.69, 2.38, F0, F0 + .94); B('shop', -2.7, 1.2, 3.54, CW0, F0, F0 + 2.3); B('shop', -2.75, 1.25, E, .78, F0, .75)
    B('bakehouse', -1.8, .8, CW1, 5.7, F0, F0 + 1.82); B('bakehouse', -1.05, .95, 6.95, 7.8, F0, F0 + .84); B('bakehouse', -1.57, .17, 9.03, YB, F0, F0 + .9); B('bram_room', -1.3, .3, CW0 - .3, CW0, F1, F2)
    B('terrace', -1.25, .25, 2.72, 3.25, F2, F2 + .46)
    B('shop', -2.12, -1.68, 2.66, 3.1, F0, F0 + .46); B('bakehouse', -2.2, -1.68, 5.65, 7.85, F0, F0 + .6); B('bakehouse', .88, 1.56, 4.15, 5.3, F0, F0 + .8); B('bakehouse', 2.72, XI, 9.05, YB, F0, F0 + .3); B('bakehouse', -1.72, -1.0, 5.65, 6.2, F0, F0 + .3)
    B('bram_room', -XI, -2.2, .5, 2.6, F1, F1 + .6); B('bram_room', -2.2, -1.62, E, .9, F1, F1 + .62); B('bram_room', 2.52, XI, 1.4, 2.6, F1, F1 + 1.2); B('bram_room', -.6, .6, .4, 1.16, F1, F1 + .8); B('bram_room', .55, 1.32, 2.7, 3.5, F1, F1 + 1.); B('bram_room', 2.6, XI, 3.0, 3.8, F1, F1 + .4)
    B('loft', 2.62, XI, 5.5, 8.4, F1, F1 + .75); B('loft', -.6, .9, 4.18, 4.66, F1, F1 + .5); B('loft', -1.9, -.95, 8.75, 9.35, F1, F1 + 1.3); B('loft', .9, 1.5, 8.8, 9.4, F1, F1 + .32); B('loft', 2.2, 3.0, 8.95, 9.45, F1, F1 + .35)


def uses(k, H):
    U = k.use; m = -.5
    U('use_street_door', (DX + .4, .2, F0 + 1.04), (DX, -.6, 0), (DX, .2, 1), ['open'], node='door_street'); U('use_lane_door', (DX - .4, 9.8, F0 + 1.04), (DX, 9.0, F0), (DX, 9.8, 1), ['open'], node='door_lane')
    U('use_bram_door', (2.4, 3.97, F1 + 1.04), (2.0, 4.7, F1), (2.0, 3.97, F1 + 1), ['open'], node='door_room')
    U('use_counter', (.2, 2.05, F0 + .94), (.2, 1.2, F0), (.2, 2.05, F0 + .9), ['place', 'take', 'buy']); U('use_oven', (m, 5.68, F0 + 1.1), (m, 6.35, F0), (m, 5.6, F0 + 1.1), ['open', 'bake', 'warm'], node=['oven_door_l', 'oven_door_r'])
    U('use_table', (0, 7.4, F0 + .84), (0, 8.25, F0), (0, 7.4, F0 + .8), ['knead', 'place', 'take']); U('use_trough', (-.7, 9.3, F0 + .86), (-.7, 8.55, F0), (-.7, 9.4, F0 + .8), ['look', 'take'])
    U('use_hatch', (1.6, 6.35, F0 + .04), (1.35, 7.05, F0), (1.35, 6.35, F0), ['open'], node='cellar_hatch'); U('use_view', (1.2, .15, TOP), (1.2, .75, F2), (1.2, -20, F2 + 3), ['look']); U('use_bench', (-.5, 2.9, F2 + .46), (-.5, 2.3, F2), (-.5, -4, F2 + 1), ['sit'])


def dress(f, mat):
    """everything loose: bread, flour, tools, Bram's room, the loft and the roof"""
    r = random.Random(5); L = f.loaf; P = f.put; J = lambda a: r.uniform(-a, a)
    # shop: bread on the shelves, each bay its own kind
    bays = [(-2.67, -1.4), (-1.37, -.1), (-.07, 1.17)]
    plan = {2.18: ('boule', None, 'boule'), 1.76: ('batard', 'boule', 'batard'), 1.34: ('boule', 'tin', 'batard'), .92: ('tin', 'batard', 'tin'), .5: (None, 'tin', None)}
    size = dict(boule=(.262, .0, 90), batard=(.19, 90, 90), tin=(.15, 90, 90))
    for z, row in plan.items():
        for (a, b), kind in zip(bays, row):
            if not kind: continue
            w, turn, _ = size[kind]; n = int((b - a - .06) / w); sold = r.randrange(n) if z != 1.34 else -1
            for i in range(n):
                if i == sold: continue
                P(L(kind, r.randrange(3)), (a + .04 + w * (i + .5) + J(.006), CW0 - .19 + J(.012), F0 + z + .026), turn + J(9), 'ground', 170, (1 + J(.05), 1 + J(.07), 1 + J(.09)))
    P('wicker_basket_02', (-2.05, 3.66, F0 + .528), 20, 'ground', 1300); P('ceramic_pot', (.35, 3.7, F0 + .528), 15, 'ground', 900, .62); P('brass_pot_01', (.85, 3.7, F0 + .528), 40, 'ground', 900, .85)
    P(EWER(f, mat), (-.95, 3.7, F0 + 2.206), 200, 'ground', 900)
    # counter: today's basket, the board, the till box, a lamp
    h = F0 + .94
    P('wicker_basket_01', (-1.95, 2.02, h), 8, 'ground', 2200, 1.25)
    for i in range(7): P(L('roll', i % 3), (-2.1 + (i % 4) * .098 + J(.008), 1.96 + (i // 4) * .10 + J(.008), h + .03 + (.0 if i < 8 else .04)), r.uniform(0, 180), 'ground', 130)
    for i in range(4): P('croissant', (-2.04 + i * .062, 2.0 + J(.03), h + .075), 60 + J(30), 'ground', 160, .85, (J(12), J(12)))
    P('wooden_cutting_board', (-1.2, 2.05, h), 4, 'ground', 260); P(L('batard', 1), (-1.22, 2.05, h + .04), 6, 'ground', 260)
    lamp = f.oil_lamp(mat('lampbrass'), mat('iron')); P(lamp, (.86, 2.2, h), 30, 'ground', 3000)
    # window: baskets and the best loaves toward the street
    z = .75
    P('wicker_basket_01', (-2.3, .53, z), 95, 'ground', 1700, 1.2); [P(L('baguette', i % 3), (-2.36 + i * .058, .52 + J(.02), z + .10 + (i % 2) * .02), 84 + J(6), 'ground', 240, 1, (0, -14)) for i in range(4)]
    for i, (k, x) in enumerate((('boule', -1.7), ('boule', -1.40), ('batard', -1.05), ('tin', -.72), ('tin', -.55), ('boule', .28), ('batard', .62), ('boule', .95))): P(L(k, i % 3), (x, .52 + J(.02), z), (90 if k == 'tin' else 12) + J(10), 'ground', 300)
    P(L('boule', 2), (-1.55, .54, z + .118), 40, 'ground', 260); P('wooden_bowl_01', (-.15, .53, z), 0, 'ground', 700); [P(L('roll', i), (-.2 + .08 * (i % 2), .49 + .08 * (i // 2), z + .035), 40 * i, 'ground', 130) for i in range(3)]
    P('wooden_stool_01', (-1.9, 2.88, F0), 20, 'ground', 1500, 1.1); board = P('standing_chalkboard_01', (-3.0, -.62, 0), 12, 'outside', 700, .72)
    bpy.context.view_layer.update(); W = board.matrix_world; W1 = W.inverted(); ok, p, q, _ = board.ray_cast(W1 @ Vector((-3.0, -2, .45)), (W1.to_3x3() @ Vector((0, 1, 0))).normalized())
    if ok:          # chalk on the pavement board
        q = (W1.transposed().to_3x3() @ q).normalized(); p = W @ p; X_ = Vector((0, 0, 1)).cross(q).normalized(); Y_ = q.cross(X_); R_ = Matrix((X_, Y_, q)).transposed().to_4x4()
        for t_, dy, z_ in (('FRESH', .14, .085), ('BREAD', .045, .085), ('from 6', -.06, .06)): o = f.letters(t_, (0, 0, 0), z_, mat('chalk'), 'outside'); o.matrix_world = Matrix.Translation(p + q * .004 + Y_ * dy) @ R_
    # bakehouse: flour against the stairs, the table in use, wood for the oven
    f.stack((-1.93, 6.75, F0), 90, 4, 3, mat('hessian'), 'ground', 360, 3)
    t = F0 + .84; P('wooden_cutting_board', (.62, 7.32, t), 96, 'ground', 260); P(f.lathe('bowl', [(.001, .004), (.05, 0), (.075, .012), (.112, .05), (.125, .088), (.127, .094), (.119, .094), (.104, .055), (.068, .022), (.001, .014)], [mat('pine')], 26), (.35, 7.12, t), 0, 'ground', 420); can = f.churn(mat('enamel'), mat('enamelrim'), mat('iron')); P(can, (-.86, 7.12, t), 30, 'ground', 900, .7)
    for i in range(6): P(f.dough(i % 3, mat('dough')), (-.55 + (i % 3) * .24 + J(.012), 7.3 + (i // 3) * .22 + J(.012), t), r.uniform(0, 180), 'ground', 150, (1 + J(.13), 1 + J(.13), 1 + J(.16)))
    P(f.dust(mat('linen')), (-.25, 7.42, t + .0015), 0, 'ground', 2)
    d_ = f.dough(1, mat('dough')); P(d_, (-1.0, 9.335, F0 + .56), 4, 'ground', 260, (3.4, 1.75, 3.2)); P(L('batard', 0), (.62, 7.3, t + .04), 95, 'ground', 260); P('wooden_spoon', (.3, 7.6, t), 60, 'ground', 260)
    P('wine_barrel_01', (1.22, 4.5, F0), 0, 'ground', 1200, .82); P('wooden_bucket_01', (1.32, 5.12, F0), 35, 'ground', 900, .82); broom = f.broom(mat('pine'), mat('straw'), mat('iron')); P(broom, (2.97, 5.0, F0), 90, 'ground', 700, 1, (-7, 0))
    P('Lantern_01', (.55, 5.5, F0 + 1.82), 20, 'ground', 1300); P('brass_pot_02', (-1.45, 5.4, F0 + 1.82), 10, 'ground', 800); P('brass_pan_01', (.02, 5.35, F0 + 1.82), 70, 'ground', 600)
    for i in range(9): P(f.log(i % 3, mat('bark'), mat('pine')), (-1.62 + (i % 5) * .115 + (i // 5) * .057, 5.92, F0 + .055 + (i // 5) * .098), 90 + J(4), 'ground', 70)
    f.peel((.86, 5.86, F0), mat('pine')); P('wooden_crate_01', (2.92, 9.35, F0), 92, 'ground', 700, .72)
    # Bram's room
    U = F1
    f.bedstead((-2.68, 1.55, U), mat('iron'), mat('brass')); f.bed((-2.68, 1.55, U), mat('linen'), mat('wool')); P('painted_wooden_nightstand', (-1.9, .62, U), 180, 'upper', 470); P('wooden_lantern_01', (-1.95, .62, U + .62), 25, 'upper', 1300, .6)
    P(EWER(f, mat), (2.98, 1.80, U + .825), 0, 'upper', 1400); P(f.lathe('basin', [(.001, .012), (.07, 0), (.08, .01), (.15, .06), (.185, .105), (.192, .108), (.180, .100), (.145, .062), (.07, .022), (.001, .02)], [mat('enamel'), mat('enamelrim')], 30, [0, 0, 0, 0, 1, 1, 0, 0, 0]), (2.92, 2.16, U + .825), 0, 'upper', 900)
    for i, (x, w) in enumerate(((-2.30, .30), (-1.10, .30), (1.10, .30), (2.30, .30))): f.cloth(f'curtain_{i}', w, 1.78, mat('linen'), 'upper', (x, E + .06, U + 2.41), 180, 260, .10, i * 5.1 + 2)
    P(f.jacket('jacket', mat('wool'), mat('iron')), (1.12, CW0 - .02, U + 1.67), 180, 'upper', 1700); P(f.jacket('smock', mat('linen'), mat('linen'), .92), (.62, CW0 - .02, U + 1.67), 180, 'upper', 1700); f.cloth('towel', .34, .6, mat('linen'), 'ground', (XI - .09, 8.1, F0 + 1.68), -90, 240, .05, 9, peg=.35)
    P('wooden_table_02', (.0, .78, U), 0, 'upper', 196); P('painted_wooden_chair_02', (.05, 1.42, U), 184, 'upper', 1000, .8); P(lamp, (-.36, .62, U + .8), 200, 'upper', 900); P('Rockingchair_01', (.95, 3.1, U), 205, 'upper', 2300)
    P('wooden_crate_02', (2.92, 3.38, U), 0, 'upper', 900, .8)
    # flour loft
    f.stack((2.86, 6.95, U), 90, 5, 4, mat('hessian'), 'upper', 330, 9); f.stack((.15, 4.42, U), 0, 3, 2, mat('hessian'), 'upper', 330, 4)
    P('wooden_ladder', (-1.4, 9.05, U), 20, 'upper', 2600); P('wooden_bucket_02', (1.2, 9.1, U), 0, 'upper', 1200, .9); P('wooden_crate_01', (2.6, 9.2, U), 15, 'upper', 800); P('wooden_lantern_01', (2.55, 9.2, U + .35), 40, 'upper', 1300, .7); P(broom, (-1.62, 4.26, U), 0, 'upper', 600, 1, (7, 0)); [P(f.sack((2 + i) % 8, mat('hessian')), (1.05 + .07 * i, 5.35 + .05 * i, U + .001 + i * .03), 40 + i * 9, 'upper', 160, (.9, 1, .22)) for i in range(3)]; P('wooden_spoon', (2.98, 4.6, U + .60), 100, 'upper', 260, 1.5)
    for x, z, t_ in ((-2.05, 1.76, '3'), (-.72, 1.76, '2'), (.55, 1.76, '3'), (-2.05, 1.34, '2'), (-.72, 1.34, '4'), (.55, 1.34, '3')): f.letters(t_, (x, CW0 - .3735, F0 + z + .001), .06, mat('ink'), 'ground')
    for t_, z, q_ in (('TODAY', 1.70, .075), ('LOAF  3', 1.55, .062), ('RYE  4', 1.43, .062), ('ROLLS  2', 1.31, .062), ('BUNS  1', 1.19, .062)): f.letters(t_, (1.48, CW0 - .0315, F0 + z), q_, mat('chalk'), 'ground')
    # roof: washing, a stool, herbs in tubs
    for i, (x, w, hh) in enumerate(((.85, .5, .9), (1.6, .85, .8), (2.5, .6, 1.0))): f.cloth(f'wash_{i}', w, hh, mat('linen'), 'outside', (x, 6.06, F2 + 1.985), 0, 260, .07, i * 3.7)
    P('wooden_stool_02', (1.0, 2.7, F2), 30, 'outside', 700, 1.5); P('wooden_bucket_02', (2.85, 5.2, F2), 0, 'outside', 900, .9)
    f.letters('BRAM  BAKER', (.1, -.101, 3.11), .30, mat('gilt'), 'outside')


def building():
    k = Kit(); k.round = dict(stone=.02, base=.025, oak=.007, pine=.007, boards=.007, cream=.006, paint=.006, marble=.006, ovenbrick=.012); H = shell(k); stairs(k); _trim(k); oven(k); roof(k, H); things(k); life(k); colliders(k, H); uses(k, H); return k, H


if __name__ == '__main__':
    out = sys.argv[1]; grey = 'grey' in sys.argv
    bpy.ops.wm.read_factory_settings(use_empty=True)
    k, H = building(); mat = scan_materials(os.environ.get('TEX', '/tmp/w5/phtex'), TABLE, grey=grey); root, made = k.build(mat); root.name = 'bakery'
    if 'bare' not in sys.argv:
        f = Furnish(os.environ.get('PH', '/tmp/w5/ph'), os.environ.get('SACKS', '/mnt/project-files/turnwater/gun_fights/street_scene/24dec/sacks.npz'), root, k); dress(f, mat); print('THINGS', f.n, 'phone triangles', sum(o.get('tw_tris', 0) for o in bpy.data.objects))
    tri = {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in made.items()}; print('TRIS', sum(v for n, v in tri.items() if not n.startswith('col_')), tri)
    # what lights the rooms besides the day: a lamp on the counter, one on the oven, one by the bed, embers; x, y, z, watts, size
    bpy.context.scene['tw_lamps'] = json.dumps([[.86, 2.2, F0 + 1.36, 7, .05], [.55, 5.75, F0 + 2.0, 12, .06], [-.5, 5.46, F0 + .34, 20, .06], [-.5, 5.80, F0 + .30, 7, .10], [-1.95, .7, F1 + .95, 5, .05], [-.5, 4.9, F0 + 1.1, 10, .12], [2.55, 9.0, F1 + .75, 14, .06], [-1.2, 7.2, F1 + 2.1, 5, .2]]); bpy.context.scene['tw_movers'] = json.dumps(dict(door_street='ground', door_lane='ground', cellar_hatch='ground', oven_door_l='ground', oven_door_r='ground', door_room='upper'))
    if out.endswith('.glb'): bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_extras=True, export_yup=True)
    else: bpy.ops.wm.save_as_mainfile(filepath=out)
