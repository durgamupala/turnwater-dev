"""what a man does who is fought hand to hand: MOCAP=e/ python3 blows.py film_moves.bin (adds them to the file, or puts them in anew)
He stands as the recording for AimC stands. His feet never slide: the rules (game/src/foot/melee.ts) send him back by `push` metres, going slower by DRAG a second, and here every boot
stays where it stood on the stones until it takes its step. Change a push there, change it here."""
import os, struct, sys
MINE = sys.argv; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path += [HERE + '/..', HERE + '/../..']; sys.argv = ['x', os.environ.get('ARMY', HERE + '/../../../../../game/public/next/army.bin')]   # fit.py reads the crowd's bones out of this one
from moves import *
DRAG = 4.; FPS = 30
def stand():
    b = base(AIMS['C'], [5.])[0]; floor([b]); w = np.arctan2(*(b.R['spine_03'] @ Z)[[0, 2]]); b.turn(rot(X, -.13) @ rot(Y, -.32 - w), below('spine_01')); b.p += [0, 0, -.14]; b.fk(); return b   # upright, his middle over the point the rules know: whoever strikes him steps to the right distance
CARRY = dict(R=dict(m=(.6, -.7, .4), t=(-.1, .9, -.1), at=(0, -.03, -.08)), pr=(-.8, -.6, -.5), pl=(.7, -.9, .1))
def rifle(p, d, at, w=(0, 0, 0)):
    """the rifle before his chest, turning with it; w: turned further, d: where the muzzle points, both seen from his chest"""
    f = p.R['spine_03'] @ Z; H = rot(Y, np.arctan2(f[0], f[2])); return gun(H @ np.array(d, float), Y, p.at('spine_03') + H @ np.array(at, float))
GUARD = (.80, .62, .10), (-.03, -.19, .25)
def steps(t, feet, plan, push):
    """where each boot is, seen from where he is drawn by now"""
    gone = push * (1 - np.exp(-DRAG * t)); o = {}
    for s in '_l', '_r':
        z, up, x = 0., 0., 0.
        for q, a, b, to, *side in plan:
            if q != s: continue
            u = sm(a, b, t); up += .09 * np.sin(np.pi * np.clip((t - a) / (b - a), 0, 1)) * (0 < t - a < b - a); z += (-to - z) * u; x += ((side[0] if side else 0) - x) * u
        o[s] = feet[s] + [x, up, z + gone], up
    return o
def make(name, dur, push, plan, f):
    b = stand(); feet = {s: b.at('foot' + s).copy() for s in ('_l', '_r')}; F = []
    for t in T(0, dur, FPS):
        p = b.copy(); p.fk(); d, at, look, w = f(t, p); p.fk(); o = steps(t, feet, plan, push)
        for s in '_l', '_r': leg(p, s, o[s][0]); q = rot(X, .5 * o[s][1] / .09); [p.R.__setitem__(k + s, q @ p.R[k + s]) for k in ('foot', 'ball')]
        p.fk(); face(p, look, 0, w); p.rifle = rifle(p, d, at); F.append(p)
    free(F); [hold(p, **CARRY) for p in F]; [supple(p, 70) for p in F]; put(name, F, dur, smooth=1); return F
def way(a, b, k): return tuple(np.array(a) * (1 - k) + np.array(b) * k)
def lean(p, x, y=0., back=0., down=0.): p.p += [0, -down, back]; p.turn(rot(Y, y) @ rot(X, x), below('spine_01')); [p.turn(rot(Y, y * .3) @ rot(X, x * .3), below(q)) for q in ('spine_02', 'spine_03')]; p.fk()
def head(side):
    def f(t, p):
        hit = sm(0, .07, t) * (1 - sm(.28, .85, t)); late = sm(.05, .2, t) * (1 - sm(.4, .92, t)); lean(p, -.27 * hit + .08 * late, (.46 if side > 0 else -.08) * hit, -.11 * hit, .05 * late); n = np.array([side * .95 * hit, .05 + .75 * hit - .5 * late, 1.])
        return way(GUARD[0], (.9, .12, -.1 if side < 0 else .0), .8 * late), way(GUARD[1], (-.02, -.33, .24), .9 * late), n, .95
    return f
def fold(t, p):
    hit = sm(0, .09, t) * (1 - sm(.42, 1.05, t)); lean(p, .52 * hit, .1 * hit, -.16 * hit, .13 * hit); return way(GUARD[0], (.95, -.1, -.12), hit), way(GUARD[1], (0, -.36, .3), hit), (.05, -.55 * hit - .02, 1), .8
def shove(t, p):
    hit = sm(0, .1, t) * (1 - sm(.3, .8, t)); late = sm(.3, .5, t) * (1 - sm(.6, .95, t)); lean(p, -.24 * hit + .12 * late, .12 * np.sin(t * 9) * (1 - sm(.5, .9, t)), -.1 * hit, .06 * sm(0, .2, t) * (1 - sm(.5, .95, t))); return way(GUARD[0], (.75, .75, .2), hit), way(GUARD[1], (.0, -.08, .3), hit), (0, .2 * hit - .15 * late, 1), .9
def aside(t, p):
    hit = sm(0, .1, t) * (1 - sm(.75, 1.3, t)); lean(p, .16 * hit, -.42 * hit, .03 * hit, .05 * hit); return way((.02, .02, 1.), way(GUARD[0], (-.55, -.45, .7), hit), sm(0, .05, t) if hit < .01 else 1), way(GUARD[1], (-.12, -.26, .3), hit), (.3 * hit, -.12 * hit, 1), .9
def pull(t, p):
    a = sm(.1, .26, t); b = sm(.28, .56, t); lean(p, .08 * a + .3 * b, -.15 * a - .5 * b, .04 * a + .12 * b, .04 * a + .06 * b); return way((.0, -.02, 1), (.05, -.28, 1), b), way(way((-.12, -.22, .3), (-.12, -.16, .38), a), (-.14, -.24, .46), b), (0, -.1 - .2 * b, 1), .9
def guard(t, p):
    s = np.sin(t / 2.4 * 2 * np.pi); lean(p, .03 + .015 * s, .04 * s, 0, .03 + .008 * s); return way(GUARD[0], (.8, .66, .12), s * .5 + .5), (GUARD[1][0], GUARD[1][1] + .006 * s, GUARD[1][2]), (.0, -.04, 1), .9
BACK1 = [('_r', .0, .18, .5), ('_l', .1, .34, .5)]
ALL = {'Guard': (2.4, 0, [], guard), 'HeadL': (.95, .5, BACK1, head(-1)), 'HeadR': (.95, .5, BACK1, head(1)),
    'Folded': (1.15, 1.7, [('_r', 0, .13, .72), ('_l', .05, .2, 1.1), ('_r', .18, .36, 1.55), ('_l', .3, .52, 1.7), ('_r', .5, .72, 1.7)], fold),
    'Shoved': (1.0, 1.5, [('_r', 0, .13, .64), ('_l', .05, .2, .97), ('_r', .18, .36, 1.38), ('_l', .3, .52, 1.5), ('_r', .5, .72, 1.5)], shove),
    'Aside': (1.35, .25, [('_l', .02, .25, .25, -.05), ('_r', .85, 1.1, .25), ('_l', 1.08, 1.3, .25)], aside), 'Pulled': (1.0, 0, [('_r', .24, .46, -.34)], pull)}
def pulled():
    """where the pull ends: from there he falls (from.py G looks for how)"""
    d, push, plan, g = ALL['Pulled']; P = make('Pulled', d, push, plan, g); p = P[17]; p.fk(); return p
# how he falls from there: the best of 1,100 dropped men (from.py G)
PULL = {"a": "G", "leg_r": [0.044, 0.36], "leg_l": [0.095, 0.386], "back": [0.221, 0.353], "head": [0.286, 0.152], "arm": [0.059, 0.147], "calf": 11.947, "thigh": -17.655, "sz": -2.415, "spin": 151.73, "rl": 0.149, "rr": 0.085, "blow": 13.854, "fx": -7.081, "fy": 24.138, "fh": -4.4, "sp": 28.424, "push": [-0.567, 0.0, 1.269], "kick": [-2.017, 2.632, -0.05], "toss": [0.61, 0.118, 0.254]}
def thrown():
    from falls import best
    P = best(dict(G=pulled()), PULL); ROWS.pop(); [supple(p) for p in P]; [(p.p.__iadd__([0, .045 * sm(.35, .8, i / 30), 0]), p.fk()) for i, p in enumerate(P)]; return P
if __name__ == '__main__':
    f = MINE[1]; b = open(f, 'rb').read(); n = struct.unpack('<I', b[:4])[0]; h = json.loads(b[4:4 + n]); old = np.frombuffer(b, '<f2', h['rows'] * 300, 4 + n).reshape(-1, 25, 3, 4); keep_ = min([h['clips'][k]['at'] for k in [*ALL, 'DownPull'] if k in h['clips']] + [h['rows']]); old = old[:keep_]; CL.clear(); ROWS.clear(); aims(); CL.clear(); ROWS.clear()
    P = thrown(); CL.clear(); ROWS.clear(); keep('DownPull', P, (len(P) - 1) / 30); e = P[-1].fk(); print('fight.ts FALLS:', [[round(float(e.at(q)[0]), 2), round(float(e.at(q)[2]), 2)] for q in 'pelvis Head hand_l hand_r foot_l foot_r calf_l calf_r'.split()], [[round(float(v), 2) for v in (e.rifle @ [0, 0, z, 1])[[0, 2]]] for z in (-.3, .87)])
    for k, (d, push, plan, g) in ALL.items(): make(k, d, push, plan, g)
    CL['Guard']['loop'] = True; new = np.concatenate(ROWS); clips = {k: c for k, c in h['clips'].items() if k not in ALL and k != 'DownPull'} | {k: {**c, 'at': c['at'] + keep_} for k, c in CL.items()}
    j = json.dumps({**h, 'rows': keep_ + len(new), 'clips': clips}).encode(); j += b' ' * (-len(j) % 4); open(f, 'wb').write(struct.pack('<I', len(j)) + j + old.tobytes() + new.astype('<f2').tobytes()); print(keep_ + len(new), 'rows')
