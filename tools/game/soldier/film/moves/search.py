"""drops many men and keeps the falls that look like a man who was hit: python3 search.py seconds [best.json to go on from]"""
import sys, io, contextlib, json, pickle, time, os, numpy as np
ARGS = sys.argv[1:]; sys.argv = ['x']
import moves as m
with contextlib.redirect_stdout(io.StringIO()): m.aims()
from limp import *
from falls import best
from multiprocessing import Pool
NAMES_ = 'DownFront', 'DownTurn', 'DownSit', 'DownBack'
FROM = json.load(open(ARGS[1])) if len(ARGS) > 1 else None
def first(n, r):
    u = r.uniform; side = r.choice([-1, 1]); c = dict(a='ABC'[r.integers(3)], leg_r=(u(.03, .16), u(.12, .4)), leg_l=(u(.03, .2), u(.12, .4)), back=(u(.14, .35), u(.15, .5)), head=(u(.12, .3), u(.15, .4)), arm=(u(.01, .06), u(.1, .3)), calf=u(10, 60), thigh=u(-35, 8), sz=u(-10, 10), spin=u(-90, 90), rl=u(.03, .09), rr=u(.12, .3), blow=-u(35, 85), fx=-u(8, 26), fy=u(8, 26) * side, fh=-u(10, 25))
    c |= dict(DownFront=dict(sp=u(4, 22), push=(u(-.2, .2), 0, u(.2, .8))), DownTurn=dict(sp=u(-4, 12), push=(u(.2, .8) * side, 0, u(-.2, .3)), spin=u(60, 200) * side), DownSit=dict(sp=u(2, 20), push=(u(-.4, .4), 0, u(-.3, .1)), calf=u(35, 80), thigh=u(-60, -20)), DownBack=dict(sp=u(-14, 0), push=(u(-.3, .3), 0, -u(.5, 1.1))))[n]; return c
def near(c, r, f=.5):
    c = dict(c)
    for k in ('leg_r', 'leg_l', 'back', 'head', 'arm'): a, b = c[k]; c[k] = (float(np.clip(a + r.normal(0, .05 * f), .01, .4)), float(np.clip(b * np.exp(r.normal(0, .35 * f)), .1, .8)))
    for k, q in dict(calf=14, thigh=14, sp=8, sz=8, spin=45, blow=14, fx=5, fy=5, fh=5).items(): c[k] += float(r.normal(0, q * f))
    c['push'] = [float(x + r.normal(0, .22 * f)) * (i != 1) for i, x in enumerate(c['push'])]
    c['rl'] = float(np.clip(c['rl'] + r.normal(0, .02), .03, .09)); c['rr'] = float(np.clip(c['rr'] + r.normal(0, .04), .12, .34)); c['kick'] = [float(np.clip(x + r.normal(0, 2.5 * f), -7, 7)) for x in c.get('kick', (3, 2, 0))]; c['hot'] = float(np.clip(c.get('hot', .12) + r.normal(0, .03), .08, .2))
    return c
def spec(n, sd):
    r = np.random.default_rng(sd); return first(n, r) if FROM is None or sd % 5 < 2 else near(FROM[n][sd % len(FROM[n])], r, 1.)
def seg(a, b, c, d):
    """how close two sticks come"""
    t = np.linspace(0, 1, 9)[:, None]; return np.linalg.norm((a + (b - a) * t)[:, None] - (c + (d - c) * t)[None], axis=2).min()
STICK = [('thigh', 'calf', .085), ('calf', 'foot', .062), ('upperarm', 'lowerarm', .055), ('lowerarm', 'hand', .045)]
def score(n, P):
    e = P[-1]; at = e.at; w = {}; add = lambda k, v: w.__setitem__(k, w.get(k, 0) + float(v)); H = at('Head'); p = at('pelvis'); ch = at('spine_03')
    L = [np.linalg.norm(at('foot' + q) - at('thigh' + q)) for q in ('_l', '_r')]; add('legs', 2.5 * max(0, .5 - min(L)) + 3 * max(0, .72 - max(L)))   # one knee may stay bent on the ground, not both drawn up
    add('trunk', 5 * max(0, .62 - np.linalg.norm(H - p))); add('low', 4 * max(0, .09 - H[1]))
    for q in ('hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'foot_l', 'foot_r', 'Head', 'pelvis', 'spine_03'): add('high', 4 * max(0, at(q)[1] - (.17 if 'foot' in q else .26)))
    for q in 'calf_l', 'calf_r': add('knee', 3 * max(0, at(q)[1] - .3))
    fw = e.R['spine_03'][:, 2][1]; add('face', 2.5 * max(0, dict(DownFront=.6 + fw, DownBack=.7 - fw, DownTurn=abs(fw) - .75, DownSit=abs(fw) - .95)[n]))
    ax = nrm(ch - p); far = [np.linalg.norm(np.cross(at('hand' + q) - ch, ax)) for q in ('_l', '_r')]; add('arms', 2 * sum(max(0, .24 - x) for x in far))
    t0 = P[0].R['spine_03']; q = max(np.degrees(np.arccos(np.clip((np.trace(t0.T @ P[i].R['spine_03']) - 1) / 2, -1, 1))) for i in (4, 5, 6)); add('flinch', .04 * max(0, 28 - q))
    g0 = P[0].rifle[:, 2]
    for i, lim in (4, .93), (6, .8), (9, .7): add('aims', 3 * max(0, P[i].rifle[:, 2] @ g0 - lim))   # struck, the muzzle leaves its aim at once
    add('cheek', 4 * max(0, .16 - np.linalg.norm((P[6].rifle[:, 3] - P[6].at('Head')) - (P[0].rifle[:, 3] - P[0].at('Head')))))
    add('stands', 4 * max(0, P[0].p[1] - P[5].p[1] - .06))   # first the blow, then he goes down
    add('hid', 5 * max(0, .2 - np.linalg.norm((H - ch) * [1, 0, 1])))   # his head does not end under his own chest
    for i in 7, 10, 13:   # he does not go on aiming
        g = P[i].rifle[:, 2]; add('aims', .5 * max(0, g[2] - .8) + 1.2 * max(0, .3 - np.linalg.norm(P[i].at('hand_l') - P[i].at('hand_r'))))
    dn = next((i / 30 for i, q in enumerate(P) if q.at('Head')[1] < .4 and q.at('pelvis')[1] < .35), 3); add('time', 1.5 * max(0, .8 - dn) + 1.5 * max(0, dn - 1.45)); add('still', 20 * np.linalg.norm(at('Head') - P[-8].at('Head')))
    for i, q in enumerate(P):
        t = i / 30
        if t > .55: add('up', .4 * sum(max(0, q.at('hand' + k)[1] - max(q.at('spine_03')[1], .2) - .12) for k in ('_l', '_r'))); add('ft', .5 * sum(max(0, q.at('foot' + k)[1] - .3) for k in ('_l', '_r')))
        if .45 < t: add('stand', .2 * max(0, abs(q.rifle[1, 2]) - .6))
        if t < 1.1: add('curl', .5 * max(0, .5 - np.linalg.norm(q.at('Head') - q.at('pelvis'))))
        if i % 3 == 0 and t > .3:
            a, b = q.rifle[:, 3] - q.rifle[:, 2] * .34, q.rifle[:, 3] + q.rifle[:, 2] * .82; last = 3 if i == len(P) - 1 else .45
            for u, v, r_ in STICK:
                for s in '_l', '_r': add('through', last * 8 * max(0, r_ + .02 - seg(a, b, q.at(u + s), q.at(v + s))))
            add('through', last * 8 * max(0, .13 - seg(a, b, q.at('pelvis'), q.at('spine_03')))); add('through', last * 8 * max(0, .11 - seg(a, b, q.at('neck_01'), q.at('Head') + q.R['Head'][:, 1] * .1)))
    add('tuck', 1.6 * max(0, .75 - e.R['Head'][:, 1] @ e.R['spine_03'][:, 1]) + 1.0 * max(0, .6 - P[24].R['Head'][:, 1] @ P[24].R['spine_03'][:, 1])); add('back', 1.5 * max(0, .55 - P[6].R['Head'][:, 1] @ P[6].R['spine_03'][:, 1]))   # his neck is not broken
    r0, r1 = e.rifle[:, 3] - e.rifle[:, 2] * .34, e.rifle[:, 3] + e.rifle[:, 2] * .82; add('legs2', sum(4 * max(0, .16 - seg(r0 * [1, 0, 1], r1 * [1, 0, 1], at(a) * [1, 0, 1], at(b) * [1, 0, 1])) for s in ('_l', '_r') for a, b in (('thigh' + s, 'calf' + s), ('calf' + s, 'foot' + s)))); add('beside', 2.5 * max(0, .3 - seg(r0 * [1, 0, 1], r1 * [1, 0, 1], p * [1, 0, 1], ch * [1, 0, 1])))   # it lies beside him, not on him
    fy = e.R['Head'][:, 2][1]; add('nose', 2.5 * max(0, -.45 - fy))   # his face shows from the side, it is not in the stones
    for q in '_l', '_r':
        h = e.on('hand' + q, P0['hand' + q] + np.array([.08 if q == '_l' else -.08, 0, 0])); c_ = e.on('Head', P0['Head'] + np.array([0, .11, .02])); add('hands', 6 * max(0, .27 - np.linalg.norm(h - c_)) + 6 * max(0, .22 - np.linalg.norm(at('lowerarm' + q) - c_)))
    add('gun', 2 * max(0, abs(e.rifle[1, 2]) - .12) + 3 * max(0, e.rifle[1, 3] - .25)); return sum(w.values()), w
def shape(e):
    """how he lies, whichever way he points"""
    o = e.at('pelvis'); d = (e.at('spine_03') - o) * [1, 0, 1]; w = np.arctan2(d[0], d[2]); R = rot(Y, -w); return np.concatenate([(R @ (e.at(q) - o)) for q in ('Head', 'lowerarm_l', 'hand_l', 'lowerarm_r', 'hand_r', 'calf_l', 'foot_l', 'calf_r', 'foot_r')] + [e.R['spine_03'][:, 2] * [0, .4, 0]])
def one(a):
    n, sd = a; c = spec(n, sd)
    try:
        with contextlib.redirect_stdout(io.StringIO()): P = best({k: m.AIMS[k]['still'] for k in 'ABC'}, c)
        s, w = score(n, P); return (s if np.isfinite(s) else 99), n, sd, c, {k: round(v, 2) for k, v in w.items() if v > .03}, shape(P[-1])
    except Exception as e: return 99, n, sd, c, str(e)[:80], None
if __name__ == '__main__':
    t = time.time(); R = []; s0 = int(t) % 100000 * 1000; top = {}
    with Pool(os.cpu_count()) as p:
        for r in p.imap_unordered(one, ((n, s) for s in range(s0, s0 + 100000) for n in NAMES_), 4):
            R.append(r)
            if time.time() - t > float(ARGS[0]): p.terminate(); break
    print(len(R))
    pickle.dump(sorted([r for r in R if r[0] < 6], key=lambda r: r[0]), open('out/all7_%d.pkl' % s0, 'wb'))
    for n in NAMES_:
        q = sorted([r for r in R if r[1] == n], key=lambda r: r[0]); top[n] = [r[3] for r in q[:6]]
        for r in q[:3]: print(n, round(r[0], 2), r[4])
    json.dump(top, open('out/top7.json', 'w'))
