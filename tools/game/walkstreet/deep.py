"""A house of the street modelled in real depth (trial, 25 Dec): plaster that has a thickness and has fallen off the bricks, stones that stand out one by one, deep openings, a shop front of wood, a moulded cornice, tiles laid in courses, and the whole house leaning and sagging a little.
house(h) takes the same list entry as town.py's dwelling(); road(x, z) is how high the worn road lies at that place. Local frame: u along the street, y out over it, v up."""
import math, random, os, json, deep_more as more
from deep_home import Tools
from mathutils import Vector, Matrix, noise
PI = math.pi
def smooth(a, b, x): t = max(0., min(1., (x - a) / (b - a))); return t * t * (3 - 2 * t)
def road(x, z):
    """metres above the old flat road: highest in the middle, falling to a gutter before each kerb, worn hollow where wheels run, sunk here and there"""
    a = abs(x); h = .085 * (1 - (a / 5.0) ** 2) - .03 if a < 5. else -.03; h -= .085 * math.exp(-((a - 4.95) / .27) ** 2)
    for c in (1.03 + .2 * math.sin(z * .09), 2.45 + .2 * math.sin(z * .09)): h -= .032 * math.exp(-((a - c) / .22) ** 2)
    return h + .028 * noise.noise((x * .42, z * .42, 3.)) + .012 * noise.noise((x * 1.3, z * 1.3, 9.))
MARKS, BOARDS = [], []  # for pack.py: where rain runs down; for the page: where a shop's name is written
SHOPS = {'provisions': 1, 'boots': 2, 'candles': 3, 'saddler': 4, 'tavern': 5, 'locks': 6, 'tailor': 7, 'clocks': 8}  # what stands in the window: material ware<n>, drawn by the page
def house(K, h, sign):
    """K = the kit module. h = the entry of plan.py's rows(), with what makes this house itself in h['look'] (see plan.LOOKS):
    wear 0 = whole plaster, .6 = half of it gone; coat = its plaster (None: bare brick); bays, w, tall; jamb stone|brick|plain; top hood|lintel|arch; shut; corner stone|brick|None; eaves cornice|rafters; rise; dorm [(where along, how far up)]; gable; chim = where along;
    shop = kind of goods, door = where along (metres), paint, trim (colours of the shop front or door, and of the shutters), words = [(what is written, where on the board from the reader's left 0..1, how large)] or name, left, right; tone = the plaster's own colour; hang = [(where, what)];
    and what only some have (deep_more.py): top timber; shut boards; blind = [(floor, bay)] walled up; eaves gable|brick; parapet = height; great = (where along, width, height) of one wide roof window; ties = [where along]; sign = its trade (0 key, 1 boot, 2 mug, 3 clock, None)"""
    look = h.get('look', {}); at_ = look.get
    s, X, z0, L = h['s'], abs(h['x']), h['z'], h['L']; g = K.MB(); g.X = K.frame(s, X, z0); g.sure = set(); r = random.Random(int(z0 * 10) + 5); fh = h['fh']; G = 3.55; N = h['floors']; top = G + (N - 1) * fh + .35; depth = h['deep']; paint, paint2 = 'paint2', 'paint0'; wear = at_('wear', .35); coat_ = at_('coat', 'wall2'); shop = at_('shop') if h['shop'] else None; G = 3.55; top = G + (N - 1) * fh + .35  # 0 = whole plaster, .6 = half of it gone
    def q(ps, mat, n, uv=None):  # a loose face that looks toward n
        ps = [Vector(p) for p in ps]
        if K.newell(ps).dot(Vector(n)) < 0: ps = ps[::-1]; uv = uv[::-1] if uv else None
        g.sure.add(len(g.f)); K._face(g, ps, mat, uv)
    def rect(u0, u1, v0, v1, y, mat, n=(0, 1, 0), step=.8):
        nu, nv = max(1, round((u1 - u0) / step)), max(1, round((v1 - v0) / step))
        for i in range(nu):
            for j in range(nv): a, b, c, d = u0 + (u1 - u0) * i / nu, u0 + (u1 - u0) * (i + 1) / nu, v0 + (v1 - v0) * j / nv, v0 + (v1 - v0) * (j + 1) / nv; q([(a, y, c), (b, y, c), (b, y, d), (a, y, d)], mat, n)
    def moulding(prof, u0, u1, mat, step=1.05, ends=True, miss=()):
        """a profile (y, v) drawn along the house in stones of about a metre; a missing or broken stone now and then"""
        n = max(1, round((u1 - u0) / step))
        for i in range(n):
            if i in miss: continue
            a, b = u0 + (u1 - u0) * i / n + .004, u0 + (u1 - u0) * (i + 1) / n - .004; dy, dv = r.uniform(-.008, .008), r.uniform(-.006, .006); P = [(y + dy, v + dv) for y, v in prof]
            for (y0, v0), (y1, v1) in zip(P, P[1:]): q([(a, y0, v0), (b, y0, v0), (b, y1, v1), (a, y1, v1)], mat, (0, v0 - v1 if False else (v1 - v0) or 1e-6, -(y1 - y0)))
            for u, e in ((a, -1), (b, 1)): q([(u, y, v) for y, v in P] + [(u, -.02, P[-1][1]), (u, -.02, P[0][1])], mat, (e, 0, 0))
    def joiner(c, d, mat, rot=None, bare=.4):
        """a piece of painted wood with its edges planed off; where hands and boots pass, the paint is gone from them"""
        b = len(g.f); K._worn(g, c, d, mat, rot); m = g.mi('wood')
        for i in range(b, len(g.f)):
            g.sure.add(i)
            if i in g.__dict__.get('slope', ()) and len(g.f[i]) == 4 and r.random() < bare: g.m[i] = m
    tl = Tools(K, g, r)
    # ---- openings of the upper floors
    bays = at_('bays', 3); H = []  # u0, u1, v0, v1
    for f in range(1, N):
        for b in range(bays): cu = L * (b + .5) / bays + r.uniform(-.05, .05); w = at_('w', 1.02); hh = (1.78 if f == 1 else 1.42) * at_('tall', 1.); v = G + (f - 1) * fh + (.72 if f == 1 else .82); up_ = v + hh; v = G + .27 if (f, b) in at_('tallwin', ()) else v; w = 1.56 if (f, b) == at_('oriel') else w; H.append((cu - w / 2, cu + w / 2, v, up_, f, b))
    # ---- bricks, then plaster on them
    us = sorted({0., L, *[round(x, 4) for o in H for x in o[:2]]}); vs = sorted({G, top, *[round(x, 4) for o in H for x in o[2:4]]})
    for a, b in zip(us, us[1:]):
        for c, d in zip(vs, vs[1:]):
            if not any(o[0] < (a + b) / 2 < o[1] and o[2] < (c + d) / 2 < o[3] for o in H): rect(a, b, c, d, 0, 'wall5')
    C = at_('grain', .115); U0, V0 = .35 if at_('corner', 'stone') else .03, G + .12; nu, nv = round((L - 2 * U0) / C), round((top - G - (.10 if at_('eaves') == 'gable' else .35)) / C); T = .038
    def field(u, v):
        f = noise.noise((u * .55 + 7, v * .55, z0)) * .9 + noise.noise((u * 1.7, v * 1.7, z0 + 4)) * .45 + noise.noise((u * 5.2, v * 5.2, 1.)) * .20 + 1.02 - .95 * wear  # > 0: plaster still there
        f -= (.35 + .5 * wear) * math.exp(-((v - V0) / .45) ** 2) + .4 * math.exp(-min(u, L - u) / .30)  # it goes first at the foot and at the corners
        for o in H:
            m = max(o[0] - .23 - u, u - o[1] - .23, o[2] - .20 - v, v - o[3] - .32); f = min(f, m * 5)
            under = math.exp(-((u - (o[0] + o[1]) / 2) / .5) ** 2) * math.exp(-max(0, o[2] - v) / .5) * (v < o[2]); f -= .30 * under
        return f
    def coat(p):  # where the under-coat ends: a hand's breadth further out, never at the same distance
        u, v = p; e = .03; gu, gv = field(u + e, v) - field(u - e, v), field(u, v + e) - field(u, v - e); l = math.hypot(gu, gv) or 1.; w = .035 + .05 * (.5 + .5 * noise.noise((u * 3.1, v * 3.1, 8.))) + .03 * noise.noise((u * 11., v * 11., 2.)); return u - gu / l * w, v - gv / l * w
    def lip(p): return p[0] + .016 * noise.noise((p[0] * 14., p[1] * 14., 5.)), p[1] + .016 * noise.noise((p[0] * 14., p[1] * 14., 6.))
    F = [[field(U0 + i * C, V0 + j * C) for i in range(nu + 1)] for j in range(nv + 1)]; pt = lambda i, j: (U0 + i * C, V0 + j * C); used = set()
    full = lambda i, j: 0 <= i < nu and 0 <= j < nv and (i, j) not in used and min(F[j][i], F[j][i + 1], F[j + 1][i], F[j + 1][i + 1]) > 0
    for j in range(nv):
        for i in range(nu if coat_ else 0):
            if not full(i, j): continue
            w = 1
            while w < 7 and full(i + w, j): w += 1
            k = 1
            while k < 7 and all(full(i + x, j + k) for x in range(w)): k += 1
            used |= {(i + x, j + y) for x in range(w) for y in range(k)}; a, b = pt(i, j), pt(i + w, j + k); q([(a[0], T, a[1]), (b[0], T, a[1]), (b[0], T, b[1]), (a[0], T, b[1])], coat_, (0, 1, 0))
    for j in range(nv):
        for i in range(nu):
            if not coat_: break
            c = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]; f = [F[y][x] for x, y in c]
            if min(f) > 0 or max(f) <= 0: continue
            P, cut = [], []
            for a, b, fa, fb in zip(c, c[1:] + c[:1], f, f[1:] + f[:1]):
                pa, pb = pt(*a), pt(*b)
                if fa > 0: P.append(pa)
                if (fa > 0) != (fb > 0): t = fa / (fa - fb); m = (pa[0] + (pb[0] - pa[0]) * t, pa[1] + (pb[1] - pa[1]) * t); P.append(m); cut.append(m)
            if len(P) > 2: Q = [lip(x) if x in cut else x for x in P]; q([(u, T - (.010 if x in cut else 0), v) for x, (u, v) in zip(P, Q)], coat_, (0, 1, 0))
            if len(cut) == 2:  # the broken edge, a finger thick
                (a, b), (c_, d) = cut; mid = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); n = Vector(((a + c_) / 2 - mid[0], 0, (b + d) / 2 - mid[1])); n = n if n.length > 1e-5 else Vector((0, 0, 1)); (a1, b1), (c1, d1) = coat((a, b)), coat((c_, d)); (a, b), (c_, d) = lip((a, b)), lip((c_, d)); q([(a, .017, b), (c_, .017, d), (c_, T - .010, d), (a, T - .010, b)], coat_, n); q([(a1, .0015, b1), (c1, .0015, d1), (c_, .017, d), (a, .017, b)], 'wall4', n * .3 + Vector((0, 1, 0)))
    # ---- windows: jambs of single stones, a sill that throws the rain off, a hood on brackets
    if at_('timbered'): more.timbered(tl, L, G + .20, top - .50, [o for o in H if o[4] == 1])
    if at_('balcony'): bh = [o for o in H if (o[4], o[5]) in at_('tallwin')]; more.balcony(tl, min(o[0] for o in bh) - .42, max(o[1] for o in bh) + .42, bh[0][2] - .03)
    for a, b, v0, v1, f, bay in H:
        D = .40; cu, w, hh = (a + b) / 2, b - a, v1 - v0
        if (f, bay) == at_('oriel'): more.oriel(tl, cu, v0, v1, paint2); q([(a, .02, v0), (b, .02, v0), (b, -D, v0), (a, -D, v0)], 'ashlar', (0, .1, 1)); g.box((cu, -D - .02, v0 + hh / 2), (w, .03, hh), 'dark'); continue
        for u, n in ((a, 1), (b, -1)): q([(u, .0, v0), (u, -D, v0), (u, -D, v1), (u, .0, v1)], 'ashlar', (n, 0, 0))
        q([(a, 0, v1), (b, 0, v1), (b, -D, v1), (a, -D, v1)], 'ashlar', (0, 0, -1)); q([(a, .02, v0), (b, .02, v0), (b, -D, v0 + .05), (a, -D, v0 + .05)], 'ashlar', (0, .1, 1))
        n = 5 if hh > 1.5 else 4; w_ = w + .62; jamb, crown = at_('jamb', 'stone'), at_('top', 'hood')  # stones that carry: long and short in turn, all in one face, closed behind, under one lintel with its keystone
        for e, u in ((-1, a), (1, b)):
            if jamb == 'post': continue
            if jamb == 'plain': g.box((u + e * .09, .012, v0 + hh / 2), (.18, .11, hh), 'ashlar'); g.box((u + e * .155, .03, v0 + hh / 2), (.05, .11, hh), 'ashlar'); continue
            g.box((u + e * .085, -.02, v0 + hh / 2), (.17, .10, hh), 'ashlar' if jamb == 'stone' else 'wall5')
            if jamb == 'brick': [g.box((u + e * (.28 if i % 2 else .19) / 2, .010, v0 + hh * (i + .5) / 7), (.28 if i % 2 else .19, .10, hh / 7 - .003), 'wall5') for i in range(7)]
            for i in range(n if jamb == 'stone' else 0): L_ = .30 if (i + 1) % 2 else .19; g.box((u + e * L_ / 2, .012, v0 + hh * (i + .5) / n), (L_, .10 + r.uniform(-.004, .006), hh / n - .007), 'ashlar')
        if crown == 'timber': None if at_('timbered') else more.timber(tl, a, b, v1)
        elif crown == 'arch':
            g.box((cu, -.03, v1 + .16), (w_ - .1, .10, .30), 'wall5')
            for i in range(9): t = (i - 4) / 4; g.box((cu + t * (w / 2 + .13), .014 + (.016 if i == 4 else 0), v1 + .175 - .03 * t * t), ((w + .40) / 9 - .006, .11, .34 + (.05 if i == 4 else 0)), 'ashlar' if i == 4 else 'wall5', Matrix.Rotation(t * .20, 3, 'Y'))
        else: g.box((cu, .012, v1 + .15), (w_ if jamb != 'plain' else w + .36, .11, .30), 'ashlar'); g.box((cu, .03, v1 + .165), (.22, .13, .345), 'ashlar') if jamb != 'plain' else None
        moulding([(.02, v0 - .17), (.10, v0 - .15), (.17, v0 - .09), (.19, v0 - .085), (.19, v0 - .02), (-.05, v0 + .015)], a - .22, b + .22, 'ashlar', 3) if (f, bay) not in at_('tallwin', ()) and jamb != 'post' else None
        if jamb == 'post': g.box((cu, .07, v0 - .02), (w + .10, .16, .05), 'wood')
        if f == 1 and crown == 'hood':
            moulding([(.06, v1 + .36), (.12, v1 + .38), (.16, v1 + .44), (.26, v1 + .47), (.27, v1 + .52), (.0, v1 + .60)], a - .32, b + .32, 'ashlar', 3); [(g.box((u, .10, v1 + .26), (.11, .15, .20), 'ashlar'), g.box((u, .075, v1 + .12), (.09, .09, .12), 'ashlar')) for u in (a - .20, b + .20)]
        if (f, bay) in at_('blind', ()): more.walled(tl, a, b, v0, v1); continue
        g.box((cu, -D - .01, v0 + hh / 2), (w, .03, hh), 'glass')
        sash = at_('sash', 'many')
        for e in (-1, 1):
            g.box((cu + e * (w / 2 - .03), -D + .05, v0 + hh / 2), (.075, .09, hh), 'frame'); g.box((cu + e * w * .25, -D + .035, v0 + hh * .5), (.026, .04, hh), 'frame') if sash != 'two' else None
        for y in (.07, hh - .04): g.box((cu, -D + .05, v0 + y), (w, .09, .085), 'frame')
        g.box((cu, -D + .055, v0 + hh / 2), (.085, .10, hh), 'frame')
        for y in {'many': (.30, .53, .76), 'two': (.36, .68), 'sash': (.25, .52, .76)}[sash]: g.box((cu, -D + .035, v0 + hh * y), (w, .04, .028), 'frame')
        if at_('box') and (f, bay) in at_('box'): g.box((cu, .24, v0 + .04), (w * .92, .2, .17), 'wood'); K.BOXES.append([*(g.X @ Vector((cu, .24, v0 + .12))), w * .8])
        if at_('shut') == 'panels' and (f, bay) not in at_('bare', ()): more.panels(tl, a, b, v0, v1, paint2, [e for e in (-1, 1) if (f, bay, e) == at_('lost', (1, 2, 1))]); continue
        if at_('shut') == 'panels': continue
        if at_('shut') == 'boards': more.boards(tl, a, b, v0, v1, paint2, [e for e in (-1, 1) if (f, bay, e) == at_('lost', (1, 2, 1))]); continue
        if at_('shut', True) and not (f == 2 and bay == 1):
            for e, u in ((-1, a), (1, b)):  # shutters hung on pins, none open quite as far as the next
                if (f, bay, e) == at_('lost', (1, 2, 1)): continue
                t = r.choice((.05, .10, .16, .5)) * e; c = Matrix.Rotation(t, 3, 'Z') @ Matrix.Rotation(r.uniform(-.015, .015) + (.07 if f == 2 and bay == 0 and e < 0 else 0), 3, 'Y'); sw = w / 2 + .02; g.box(Vector((u + e * .02, .125, v0 + hh / 2)) + c @ Vector((e * sw / 2, 0, 0)), (sw, .045, hh), paint2.replace('paint', 'slat'), c)
                for y in (.2, .8): g.box((u + e * .10, .155, v0 + hh * y), (.22, .02, .035), 'iron')
    # ---- corners: big stones, long and short, no two standing out alike
    for e in (0, 1) if at_('corner', 'stone') else ():
        v = .62 if shop else G + .3; i = 0; cm = 'ashlar' if at_('corner', 'stone') == 'stone' else 'wall5'
        while v < top - .55:
            hh = r.uniform(.33, .47); long = .56 if i % 2 else .34; long += r.uniform(-.05, .05); out = .075 + r.uniform(-.02, .03)
            if not (e == 1 and v < G): g.box((e * L + (.5 - e) * long, out / 2 - .06, v + hh / 2), (long, out + .12, hh - .014), cm)
            v += hh; i += 1
    q([(.02, -.47, G + .1), (L - .02, -.47, G + .1), (L - .02, -.47, top + .05), (.02, -.47, top + .05)], 'dark', (0, 1, 0)); q([(.02, -1.2, .1), (L - .02, -1.2, .1), (L - .02, -1.2, G + .1), (.02, -1.2, G + .1)], 'dark', (0, 1, 0)) if not h.get('ground') else None  # darkness behind the whole front: a hair's gap between two stones never shows the sky
    # ---- the band over the shop, the band between the floors, the great cornice
    moulding([(.03, G - .02), (.07, G), (.11, G + .07), (.18, G + .09), (.19, G + .15), (.0, G + .22)], 0, L, 'ashlar')
    b2 = G + fh; moulding([(.03, b2 + .0), (.09, b2 + .03), (.10, b2 + .15), (.14, b2 + .17), (.0, b2 + .22)], 0, L, 'ashlar', .95, miss=(6,)) if N > 2 else None
    moulding([(.03, top - .52), (.07, top - .50), (.07, top - .40), (.11, top - .38), (.13, top - .30)], 0, L, 'ashlar', 1.2)
    gt = at_('great'); but = (gt[0] * L - gt[1] / 2, gt[0] * L + gt[1] / 2) if gt else (0, 0)  # where a great window breaks the eaves
    if at_('eaves', 'cornice') == 'rafters': m = round(L / .62); [g.box((L * (i + .5) / m, .30, top + .02 + r.uniform(-.006, .006)), (.085, .66, .13), 'wood', Matrix.Rotation(-.10, 3, 'X')) for i in range(m) if not but[0] - .06 < L * (i + .5) / m < but[1] + .06]; rect(0, L, top - .32, top + .10, .03, 'ashlar', step=1.2); [g.box(((a + b) / 2, .60, top + .05), (b - a, .03, .17), 'wood') for a, b in ((-.15, but[0]), (but[1], L + .15)) if b - a > .3]
    if at_('eaves') == 'brick': more.brick_eaves(tl, L, top + .10); rect(0, L, top - .32, top + .10, .004, 'wall5', step=1.2)
    if at_('ties'): more.ties(tl, at_('ties'), G + .52)
    n = round(L / .46) if at_('eaves', 'cornice') == 'cornice' else 0; [g.box((L * (i + .5) / n, .20, top - .20 + r.uniform(-.005, .005)), (.15, .30, .19), 'ashlar') for i in range(n) if i != 5]
    if n: rect(0, L, top - .32, top - .08, .06, 'ashlar', step=1.2); moulding([(.06, top - .11), (.40, top - .10), (.42, top - .04), (.50, top + .03), (.52, top + .08), (.52, top + .11), (.05, top + .14)], -.06, L + .06, 'ashlar', 1.1)
    # ---- the shop: a wooden front, the door set back between two windows
    if h.get('ground'): h['ground'](tl, q, H); roofed(K, h, g, dict(locals())); return finish(K, h, g, sign, dict(locals()))  # the player's own house: its openings are where the rooms have them
    if not shop: import deep_home; deep_home.ground(K, g, {**h, 'home': {'G': G, 'fine': 1, 'lit': .3, 'grate': 1, 'grain': at_('grain', .12), 'wall': coat_ or 'wall5', 'keep': 1 - wear * .8, **look['home']}, 'corners': 'stones' if at_('corner', 'stone') else 'plain'}, paint, paint2); roofed(K, h, g, dict(locals())); return finish(K, h, g, sign, dict(locals()))
    dc = at_('door', 4.16); p1, p2 = dc - .86, dc + .86; PL_ = ([.42] if p1 > 1.4 else []) + [p1, p2] + ([L - .42] if L - p2 > 1.4 else []); W = ([(.55, p1 - .13)] if p1 > 1.4 else []) + ([(p2 + .13, L - .55)] if L - p2 > 1.4 else []); HB = .72; HT = 2.66; ware = f'ware{SHOPS[shop]}'
    g.box((L / 2, -.27, 3.20), (L - .6, .5, .66), 'dark'); g.box((L / 2, -.02, 2.75), (L - .5, .20, .13), paint)  # the beam over windows and door: nothing shows between them and the board
    for u in (.0, L): e = 1 if u == 0 else -1; g.box((u + e * .13, .0, 1.78), (.26, .22, 3.5), 'ashlar')  # stone piers at the ends
    for u in PL_:  # posts with a foot, a sunk panel and a bracket under the board
        g.box((u, -.045, .245), (.36, .41, .49), paint); g.box((u, -.055, .505), (.33, .37, .03), paint); joiner((u, .015, 1.62), (.30, .17, 2.2), paint, bare=.5)
        for e in (-1, 1): g.box((u + e * .115, .115, 1.62), (.05, .035, 1.95), paint)
        for y in (.67, 2.57): g.box((u, .115, y), (.28, .035, .06), paint)
        g.box((u, .07, 2.755), (.25, .24, .15), paint); g.box((u, .08, 2.70), (.29, .28, .03), paint); g.box((u, .06, 2.655), (.34, .28, .05), paint)  # they end under the board, so that its letters run free
    joiner((L / 2, .08, 3.02), (L - .5, .13, .46), paint); [g.box((L / 2, .16, y), (L - .6, .035, .035), paint) for y in (2.83, 3.21)]
    moulding([(.12, 3.24), (.18, 3.26), (.21, 3.31), (.34, 3.33), (.35, 3.38), (.30, 3.42), (.0, 3.50)], .1, L - .1, paint, 2.8)
    for a, b in W:
        w = b - a; g.box(((a + b) / 2, -.10, .37), (w, .12, HB), paint); m = max(1, round(w / .87)); nb = max(2, round(w / .66)); nt = nb * 2 if sum(b_ - a_ for a_, b_ in W) < 6 else nb
        for i in range(m):  # panels under the window
            c = a + w * (i + .5) / m; joiner((c, -.02, .38), (w / m - .20, .05, .34), paint, bare=.3)
            for e in (-1, 1): g.box((c, -.03, .38 + e * .22), (w / m - .10, .05, .04), paint); g.box((c + e * (w / m / 2 - .06), -.03, .38), (.04, .05, .44), paint)
        joiner(((a + b) / 2, .0, HB + .035), (w, .34, .07), paint, bare=.8); pn = math.ceil(w / 2.9); [g.box((a + w * (i + .5) / pn, -.17, (HB + HT) / 2 + .03), (w / pn, .02, HT - HB), ware) for i in range(pn)]
        for i in range(nb + 1): u = a + w * i / nb; g.box((u, -.13, (HB + HT) / 2 + .03), (.055 if i in (0, nb) else .035, .07, HT - HB), paint)
        for y in (HB + .10, HB + 1.35, HT - .02): g.box(((a + b) / 2, -.13, y), (w, .07, .045), paint)
        for i in range(nt): g.box((a + w * (i + .5) / nt, -.13, HB + 1.63), (.02, .04, .56), paint)
    for a, b in ([(.26, p1 - .17)] if p1 <= 1.4 else []) + ([(p2 + .17, L - .26)] if L - p2 <= 1.4 else []):  # where no window fits beside the door: a boarded wall with two sunk panels
        if b - a < .03: continue
        g.box(((a + b) / 2, -.06, 1.40), (b - a, .10, 2.8), paint); joiner(((a + b) / 2, .0, .40), (b - a - .10, .05, .50), paint, bare=.3) if b - a > .25 else None; joiner(((a + b) / 2, .0, 1.66), (b - a - .10, .05, 1.78), paint, bare=.3) if b - a > .25 else None
    a, b = p1 + .15, p2 - .15; D = 1.05; cu = (a + b) / 2; w = b - a; ia, ib = a + .18, b - .18
    for u0, u1, n in ((a, ia, 1), (b, ib, -1)):  # the way in narrows
        o0 = u0 - n * .03; q([(o0, .0, .08), (u1, -D, .08), (u1, -D, .76), (o0, .0, .76)], paint, (n, .2, 0)); q([(o0, .0, .76), (u1, -D, .76), (u1, -D, 2.75), (o0, .0, 2.75)], ware, (n, .2, 0))  # they begin behind the posts, so no slit stays beside them
        for t in (.0, .5, 1.): u, y = u0 + (u1 - u0) * t, -.05 - (D - .05) * t; g.box((u + n * .015, y, 1.74), (.05, .05, 1.96), paint)
        g.box(((u0 + u1) / 2, -D / 2 - .02, .79), (.07, D - .02, .06), paint, Matrix.Rotation(n * .177, 3, 'Z'))
    q([(a - .03, .0, 2.72), (b + .03, .0, 2.72), (ib + .03, -D, 2.72), (ia - .03, -D, 2.72)], 'pale', (0, 0, -1)); q([(a, .05, .125), (b, .05, .125), (ib, -D, .13), (ia, -D, .13)], 'slab1', (0, 0, 1))
    g.box((cu, -D - .02, 1.42), (ib - ia, .06, 2.62), paint); g.box((cu, -D + .02, 1.72), (.66, .03, 1.15), ware)
    for e in (-1, 1): joiner((cu + e * .40, -D + .04, 1.25), (.13, .06, 2.22), paint2); joiner((cu + e * .16, -D + .045, .62), (.22, .05, .50), paint2)
    for y, t in ((.24, .24), (.98, .18), (2.32, .14)): g.box((cu, -D + .04, y), (.93, .06, t), paint2)
    g.box((cu, -D + .03, 2.55), (.9, .03, .30), ware); g.cyl((cu + .39, -D + .05, 1.14), (cu + .39, -D + .13, 1.14), .022, .034, 'brass', 8); g.box((cu, -D + .075, .22), (.72, .012, .16), 'brass')
    g.box((cu, .12, .06), (1.9, .55, .16), 'step')
    for a_, b_ in ((.05, p1 - .2), (p2 + .2, L - .05)): b_ - a_ < .5 or moulding([(.10, -.05), (.14, .0), (.15, .10), (.05, .13)], a_, b_, 'step', .9)
    rect(0, L, 3.40, G + .02, .0, 'ashlar', step=2.)
    def turned(c, prof, mat, n=10, lean=0.):  # a round thing: (radius, height) from its foot up
        M = Matrix.Rotation(lean, 3, 'Y')
        for (r0, h0), (r1, h1) in zip(prof, prof[1:]):
            for i in range(n):
                a0, a1 = 2 * PI * i / n, 2 * PI * (i + 1) / n; pt_ = lambda a, R_, h_: Vector(c) + M @ Vector((math.cos(a) * R_, math.sin(a) * R_, h_)); am = (a0 + a1) / 2; q([pt_(a0, r0, h0), pt_(a1, r0, h0), pt_(a1, r1, h1), pt_(a0, r1, h1)], mat, M @ Vector((math.cos(am) * (h1 - h0), math.sin(am) * (h1 - h0), r0 - r1 + 1e-5)))
    for i, (a, b, col) in enumerate(at_('awn', ())): more.awning(tl, a, b, 2.74, col, seed=int(z0 * 10) + i)
    for u, kind in at_('hang', ()):
        z = 2.66 - r.uniform(.16, .26); g.cyl((u, .20, z), (u, .20, 2.70), .006, .006, 'iron', 4)
        if kind == 2:  # a carriage lantern
            for y, w_, h_ in ((-.34, .13, .03), (-.08, .15, .03)): g.box((u, .20, z + y), (w_, w_, h_), 'iron')
            turned((u, .20, z - .07), [(.075, .0), (.02, .07), (.0, .07)], 'brass', 8); g.box((u, .20, z - .21), (.05, .05, .20), 'pale'); [g.box((u + a_ * .055, .20 + b_ * .055, z - .21), (.012, .012, .24), 'iron') for a_ in (-1, 1) for b_ in (-1, 1)]; continue
        if kind == 3:  # a horse collar of dark leather
            for i in range(10): a0, a1 = 2 * PI * i / 10, 2 * PI * (i + 1) / 10; g.cyl((u + .13 * math.sin(a0), .20, z - .24 + .20 * math.cos(a0)), (u + .13 * math.sin(a1), .20, z - .24 + .20 * math.cos(a1)), .036 - .008 * math.cos(a0), .036 - .008 * math.cos(a1), 'wood', 6)
            continue
        if kind: turned((u, .20, z - .30), [(.0, .0), (.10, .0), (.135, .24), (.125, .24), (.09, .03)], 'iron', 10, r.uniform(-.05, .05)); [g.cyl((u + e * .13, .20, z - .06), (u, .20, z + .02), .006, .006, 'iron', 4) for e in (-1, 1)]
        else: turned((u, .20, z - .26), [(.0, .0), (.11, .0), (.17, .09), (.18, .17), (.165, .17), (.10, .03)], 'pale', 10, r.uniform(-.08, .08)); [g.cyl((u + e * .17, .20, z - .10), (u + e * .06, .20, z), .011, .011, 'pale', 5) for e in (-1, 1)]; g.cyl((u - .065, .20, z), (u + .065, .20, z), .011, .011, 'pale', 5)
    # ---- the roof: tiles in courses, a sagging ridge, dormers that belong to it
    roofed(K, h, g, dict(locals())); return finish(K, h, g, sign, dict(locals()))

def roofed(K, h, g, o):
    q, rect, moulding, r, look, L, N, top, depth, s, X, z0, fh = (o[k] for k in 'q rect moulding r look L N top depth s X z0 fh'.split()); at_ = look.get; tl = o['tl']; ov = -.25 if at_('parapet') else .62; gt = at_('great'); but = o['but']
    if at_('eaves') == 'gable': more.gable(tl, L, top, depth, at_('rise', 4.3), h['roof'], o['coat_'] or 'wall5', 'paint0', 1 - o['wear'] * .8, seed=z0); return extras(K, h, g, o, -3.4, top + at_('rise', 4.3) - .6, False)
    rise = at_('rise', 3.7); k, m_ = 14, round((L + .5) / .33); slope = math.hypot(depth / 2 + ov, rise + .3); sag = lambda u, t: .24 * math.sin(PI * max(0, min(1, u / L))) * t + .06 * noise.noise((u * .7, t * 5, z0)) * t
    def on(u, t, up=0): y = ov - (depth / 2 + ov) * t; return (u, y + up * .55, top + .10 + (rise + .1) * t - sag(u, t) + up * .8)
    DO = [(L * a, b) for a, b in at_('dorm', [(.30, .27), (.72, .27)])]; mat = h['roof']; n = (0, .6, .8)
    if gt: more.tiles(tl, on, -.25, L + .25, k, mat, n, more.great_hole(gt[0] * L, gt[1], top, gt[2], on), cut=but); more.great(tl, gt[0] * L, gt[1], top, gt[2], mat, o['coat_'] or 'wall5', 'paint0', seed=z0)
    for j in range(k if not gt else 0):
        t0, t1 = j / k, (j + 1) / k + .012
        for i in range(-1, m_):
            a = -.25 + (i + (.5 if j % 2 else 0)) * .33; b = min(a + .324, L + .25); a = max(a, -.25)
            if b - a < .03 or any(abs((a + b) / 2 - du) < .56 and t0 > dt - .03 and t1 < dt + .33 for du, dt in DO): continue
            d = r.uniform(-.004, .010); slip = (.02 if r.random() < .06 else 0) + r.uniform(-.003, .003)
            if r.random() < at_('gaps', .003): continue
            A, B, C_, E_ = on(a, t0 - slip, .035 + d), on(b, t0 - slip, .035 + d + r.uniform(-.004, .004)), on(b, t1, .004), on(a, t1, .004); uv = [(a, t0 * slope), (b, t0 * slope), (b, t1 * slope), (a, t1 * slope)]; q([A, B, C_, E_], mat, n, uv); q([on(a, t0 - slip, -.004), on(b, t0 - slip, -.004), B, A], mat, (0, .8, -.6), [(a, 0), (b, 0), (b, .04), (a, .04)])
    for j in range(8 if not gt else 0):  # the boards beneath follow the sag, or they would come up through the tiles
        for i in range(6): a, b = [-.25 + (L + .5) * x / 6 for x in (i, i + 1)]; q([on(a, j / 8, -.03), on(b, j / 8, -.03), on(b, (j + 1) / 8, -.03), on(a, (j + 1) / 8, -.03)], 'dark', n)
    if not at_('parapet'):  # boards under the eaves, and the wall runs up to them
        q([on(-.25, 0, -.045), on(L + .25, 0, -.045), on(L + .25, .15, -.045), on(-.25, .15, -.045)], 'wood', (0, -.3, -1)); nw = max(3, round(L / .8))
        for i in range(nw): a, b = L * i / nw, L * (i + 1) / nw; q([(a, .0, top - .12), (b, .0, top - .12), (b, .0, on(b, .125)[2]), (a, .0, on(a, .125)[2])], 'ashlar', (0, 1, 0))
    ry = -depth / 2
    nr = max(4, round((L + .5) / .36)); us = [-.25 + (L + .5) * i / nr for i in range(nr + 1)]; zr = lambda u: on(u, 1.)[2]
    arc = lambda u, R1: [(u, ry + R1 * 1.15 * math.cos(PI * a / 4), zr(u) - .05 + R1 * 1.1 * math.sin(PI * a / 4)) for a in range(5)]
    arc_ = arc; arc = lambda u, R1: [(u, ry + R1 * 1.15, zr(u) - .24), *arc_(u, R1), (u, ry - R1 * 1.15, zr(u) - .24)]  # its sides go down into the tiles
    for i, (u, w) in enumerate(zip(us, us[1:])):  # ridge tiles as one closed roll that swells at every joint, so that a plainer version keeps its line
        A, B = arc(u, .150), arc(w, .125)
        for a in range(6): f0 = PI * max(0, min(4, a - .5)) / 4; q([A[a], B[a], B[a + 1], A[a + 1]], mat, (0, math.cos(f0), math.sin(f0)), [(u, a * .1), (w, a * .1), (w, a * .1 + .1), (u, a * .1 + .1)])
        if i: C_ = arc(u, .125); [q([C_[a], A[a], A[a + 1], C_[a + 1]], mat, (-1, 0, 0)) for a in range(6)]
        c, d = max(u, .02), min(w, L - .02); q([(c, ry - .02, zr(c) - 1.1), (d, ry - .02, zr(d) - 1.1), (d, ry - .02, zr(d)), (c, ry - .02, zr(c))], 'dark', (0, 1, 0))  # no sky between the last rows, however low one stands
        q([(u, ry, zr(u)), (w, ry, zr(w)), (w, -depth - .5, top - .2), (u, -depth - .5, top - .2)], mat, (0, -.6, .8), [(u, 0), (w, 0), (w, 6), (u, 6)])
    for u, e in ((-.25, -1), (L + .25, 1)): E_ = arc(u, .150 if e < 0 else .125); q(E_, mat, (e, 0, 0))
    for u, w, e in ((-.25, .0, -1), (L + .25, L, 1)):  # a board under the ends of the tiles, down both slopes: no light between them and the wall
        ln = [on(u, t / 6, -.01) for t in range(7)]; bk = [(u, ry + (-depth - .5 - ry) * t / 3, zr(u) + (top - .2 - zr(u)) * t / 3) for t in range(4)]
        p = on(u, 0, -.01); q([p, (w, p[1], p[2]), (w, p[1], p[2] - .20), (p[0], p[1], p[2] - .20)], 'wood', (0, 1, 0))  # closed in front, or its underside sticks out like a blade
        for P in (ln, bk):
            for a, b in zip(P, P[1:]): lo = lambda p: (p[0], p[1], p[2] - .20); in_ = lambda p: (w, p[1], p[2] - .20); q([a, b, lo(b), lo(a)], 'wood', (e, 0, 0)); q([lo(a), lo(b), in_(b), in_(a)], 'wood', (0, 0, -1))
    for u, e in ((0, -1), (L, 1)):  # side walls with a coping of stones up the slope
        for i in range(6): y0, y1 = -depth * i / 6, -depth * (i + 1) / 6; tp = lambda y: on(u, min(1, (ov - y) / (depth / 2 + ov)))[2] - .02 if y > ry - .01 else zr(u) - (zr(u) - top + .2) * (ry - y) / (depth / 2 + .5) - .02; [q([(u, y0, v), (u, y1, v), (u, y1, v + top / 5), (u, y0, v + top / 5)], 'wall5', (e, 0, 0)) for v in [top * x / 5 for x in range(5)]]; q([(u, y0, top), (u, y1, top), (u, y1, tp(y1)), (u, y0, tp(y0))], 'wall5', (e, 0, 0))
    for du, dt in DO:
        c = on(du, dt); y, b = c[1], c[2] - .12; w = 1.02
        for e in (-1, 1): q([(du + e * w / 2, y, b), (du + e * w / 2, y - 1.9, b + .3), (du + e * w / 2, y - 1.9, b + 1.45), (du + e * w / 2, y, b + 1.45)], mat, (e, 0, 0), [(0, 0), (1.9, 0), (1.9, 1.4), (0, 1.4)]); g.box((du + e * .42, y + .02, b + .72), (.20, .16, 1.46), 'ashlar'); g.box((du + e * .52, y + .04, b + .22), (.16, .20, .34), 'ashlar')
        g.box((du, y - .09, b + .78), (.66, .03, 1.25), 'glass'); g.box((du, y + .06, b + .10), (1.24, .28, .10), 'ashlar'); g.box((du, y - .05, b + .78), (.05, .05, 1.2), 'frame'); [g.box((du, y - .05, b + x), (.66, .05, .035), 'frame') for x in (.18, .62, 1.0, 1.38)]
        for e in (-1, 1): q([(du + e * .50, y + .16, b + 1.42), (du + e * .74, y + .16, b + 1.42), (du + e * .74, y - 2.2, b + 1.42), (du + e * .50, y - 2.2, b + 1.42)], 'ashlar', (0, 0, -1)); q([(du + e * .74, y + .16, b + 1.36), (du + e * .74, y - 2.2, b + 1.36), (du + e * .74, y - 2.2, b + 1.43), (du + e * .74, y + .16, b + 1.43)], 'ashlar', (e, 0, 0))
        round_ = at_('hood', 'round') == 'round'; HD = [(math.cos(PI * i / 8), math.sin(PI * i / 8) * .62) for i in range(9)] if round_ else [(1., .0), (1., .16), (-1., .16), (-1., .0)] if at_('hood') == 'flat' else [(1., .0), (.0, .82), (-1., .0)]
        for i, (p0, p1) in enumerate(zip(HD, HD[1:])):  # a round hood, or a little gable
            a0, a1 = i * .4, (i + 1) * .4; R1, R0 = .74, .50; z = b + 1.42
            q([(du + p0[0] * R1, y + .16, z + p0[1] * R1), (du + p1[0] * R1, y + .16, z + p1[1] * R1), (du + p1[0] * R0, y + .16, z + p1[1] * R0), (du + p0[0] * R0, y + .16, z + p0[1] * R0)], 'ashlar', (0, 1, 0)); q([(du + p0[0] * R1, y + .16, z + p0[1] * R1), (du + p1[0] * R1, y + .16, z + p1[1] * R1), (du + p1[0] * R1, y - 2.4, z + p1[1] * R1), (du + p0[0] * R1, y - 2.4, z + p0[1] * R1)], 'roof3' if round_ else mat, (p0[0] + p1[0], 0, p0[1] + p1[1]), [(a0, 0), (a1, 0), (a1, 2.4), (a0, 2.4)]); q([(du + p0[0] * R0, y + .16, z + p0[1] * R0), (du + p1[0] * R0, y + .16, z + p1[1] * R0), (du + p1[0] * R0, y - .08, z + p1[1] * R0), (du + p0[0] * R0, y - .08, z + p0[1] * R0)], 'ashlar', (-p0[0] - p1[0], 0, -p0[1] - p1[1]))
            q([(du, y - .05, z), (du + p0[0] * R0, y - .05, z + p0[1] * R0), (du + p1[0] * R0, y - .05, z + p1[1] * R0)], 'ashlar', (0, 1, 0))
    if at_('parapet'): more.parapet(tl, L, top + .13, o['bays'], at_('parapet'))
    extras(K, h, g, o, ry + .35, top + rise + .75, not at_('parapet'))

def pipe_at(o): return o['L'] - (.05 if o['h']['shop'] and o['look'].get('shop') else .16)  # beside the shop's cornice, not through it
def extras(K, h, g, o, cy, cz, gutter):
    # ---- gutter on brackets, a rain pipe with a box, a chimney built of courses
    q, r, look, L, top, but = (o[k] for k in 'q r look L top but'.split()); at_ = look.get
    for i in range(10 if gutter else 0):
        if but[0] < -.2 + (L + .4) * (i + .5) / 10 < but[1]: continue
        u0, u1 = -.2 + (L + .4) * i / 10, -.2 + (L + .4) * (i + 1) / 10; za, zb = (top + .06 - .012 * abs(k - 5) for k in (i, i + 1))  # one unbroken line, no step at the joints
        for a0 in range(5): f0, f1 = PI + PI * a0 / 5, PI + PI * (a0 + 1) / 5; q([(u, .66 + .085 * math.cos(f), z + .085 * math.sin(f)) for u, z, f in ((u0, za, f0), (u1, zb, f0), (u1, zb, f1), (u0, za, f1))], 'iron', (0, math.cos((f0 + f1) / 2), math.sin((f0 + f1) / 2)))
    px = pipe_at(o); py = .25; g.cyl((px, .66, top + .0), (px, py, top - .62), .045, .045, 'iron', 8) if gutter else None; g.box((px, py - .04, top - .68), (.24, .26, .22), 'iron'); m = round((top - 1.13) / .7); vs = [.35 + (top - 1.13) * i / m for i in range(m + 1)]; [g.cyl((px, py, b), (px, py, a), .047, .047, 'iron', 8) for a, b in zip(vs, vs[1:])]  # in short lengths, so that it follows the bulge of the wall and stays before the corner stones
    g.cyl((px, py, .36), (px, py + .17, .16), .047, .05, 'iron', 8); [(g.cyl((px, py, v), (px, py, v + .07), .062, .062, 'iron', 8), g.box((px, py / 2, v + .035), (.03, py, .03), 'iron')) for v in (1.2, 3.0, 4.9, 6.8) if v < top - 1]
    cu = L * at_('chim', .10) + .5; g.box((cu, cy, cz - 1.0), (1.05, .66, 2.5), 'wall5'); [g.box((cu, cy, cz + .25 + i * .075), (1.05 + .07 * (i + 1), .66 + .07 * (i + 1), .072), 'wall5') for i in range(3)]; g.box((cu, cy, cz + .52), (1.18, .80, .10), 'ashlar')
    for x in (-.32, .0, .32): hh = r.uniform(.40, .62); g.cyl((cu + x, cy, cz + .55), (cu + x + r.uniform(-.02, .02), cy, cz + .55 + hh), .125, .095, 'roof0', 10); g.cyl((cu + x, cy, cz + .52 + hh), (cu + x, cy, cz + .59 + hh), .125, .125, 'roof0', 10)

def finish(K, h, g, sign, o):
    q, r, look, L, N, G, top, s, X, z0, fh, H, paint = (o[k] for k in 'q r look L N G top s X z0 fh H paint'.split()); at_ = look.get; shop = at_('shop') if h['shop'] else None
    # ---- three hundred years: it leans, it bulges between the floors, the side by the open yard has sunk
    I = g.X.inverted(); out = []
    def bend(u, y, v):
        t = max(0., v) / top; low = (1 - smooth(0, L, u)) * at_('sink', 1.); v -= .13 * low * smooth(.6, 4., v); front = smooth(-3., 0., y)
        y += front * (.10 * math.sin(PI * min(1, t)) * (.55 + .45 * math.sin(u * .8 + 1 + z0 * .37)) + .05 * noise.noise((u * .35, v * .45, z0)) * min(1, t * 4)) - .05 * t; u += .045 * t * low + .012 * noise.noise((v * .6, u * .3, 5.)); v += .028 * noise.noise((u * .5, 2., z0)) * min(1, t * 3)
        return g.X @ Vector((u, y, v))
    if h.get('ground'): straight = bend; bend = lambda u, y, v: straight(u, y, v).lerp(g.X @ Vector((u, y, v)), 1 - .6 * smooth(2.9, top, v))  # it stands straight, or door and windows would leave the rooms behind them
    out = [bend(*(I @ p)) for p in g.v]
    if shop: ends = lambda v: (bend(.25, .176, v), bend(L - .25, .176, v)); board = lambda i, v: ends(v)[0].lerp(ends(v)[1], (.3 + (L - 1.1) * i / 24) / (L - .5)); page = lambda p: [round(-p.y, 4), round(p.z, 4), round(-p.x, 4)]; n = 24; w_ = range(n + 1)[::-s]; BOARDS.append({'top': [page(board(i, 3.165)) for i in w_], 'low': [page(board(i, 2.875)) for i in w_], 'words': at_('words') or [w for w in ((at_('left', ''), .15, 46), (at_('name', ''), .5, 72), (at_('right', ''), .85, 46)) if w[0]]})
    MARKS.append({'to': [list(x) for x in I], 'L': L, 'G': G, 'top': top, 'fh': fh, 'z': [z0, z0 + L], 'shop': bool(shop), 'sills': [[a, b, v0] for a, b, v0, *_ in H], 'pipe': pipe_at(o), 'paint': at_('paint', (.62, 1.12, .74)), 'frame': at_('frame', (.42, .38, .31)), 'trim': at_('trim', (1, 1, 1)), 'coat': [at_('coat', 'wall2') or 'wall5', at_('tone', (1, 1, 1))]})
    g.v = out; print('deep house at', round(z0, 1), 'faces', len(g.f), 'triangles', sum(len(f) - 2 for f in g.f)); 
    out = [g.done('deep')]
    if sign and shop and at_('sign', 0) is not None:  # the board hangs where the game paints its picture: not bent with the house
        random.seed(0); rr = K.R.__class__(int(z0 * 100) + 7 * s) if hasattr(K.R, '__class__') and K.R.__class__ is random.Random else random.Random(int(z0 * 100) + 7 * s); u = (rr.randrange(max(2, round(L / 2.5))) + .5) * L / max(2, round(L / 2.5)) + .9; u = at_('sign_at', u); b = K.MB(); b.X = K.frame(s, X, z0); b.box((u, .55, 3.3), (.04, 1.1, .04), 'iron'); sign(b, u, at_('sign', h['k'] + int(z0))); print('sign at', u); out.append(b.done('sign'))
    return out
