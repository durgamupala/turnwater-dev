"""falls that begin from a run or from the knee: from.py R1|R2|K seconds. R1, R2 = running, one boot or the other just down; K = on his knee. Drops many men, then tries near the best, and prints the best (for falls.py)"""
import sys, io, contextlib, json, time, numpy as np
from multiprocessing import Pool
WHO, SEC = sys.argv[1], float(sys.argv[2]); sys.argv = ['x', 'out/m.bin']
with contextlib.redirect_stdout(io.StringIO()):
    if WHO == 'G': import blows as m; m.aims(); m.START = dict(G=m.pulled())   # G = pulled off his feet by his own rifle: past the man before him, on that man's left
    import thru, search as s
    if WHO != 'G': import moves as m; m.starts()
from falls import best
def first(r):
    u = r.uniform; run = WHO != 'K'; pull = WHO == 'G'
    c = s.first(('DownFront', 'DownTurn', 'DownFront', 'DownBack')[r.integers(2 if run else 4)], r); c['a'] = WHO; c['of'] = 'DownFront' if run else None
    if run: c |= dict(push=(u(-.5, .5), 0, u(2.0, 3.0)), sp=u(4, 24), blow=u(-40, 10), fx=u(-16, 10), fh=u(-14, 8), thigh=u(-30, 20), calf=u(10, 60))
    if pull: c |= dict(push=(u(-1.6, -.5), 0, u(1.0, 2.2)), blow=u(-10, 50), sp=u(6, 30))
    if not run: c |= dict(push=(u(-.6, .6), 0, u(-.6, .6)), blow=u(-60, 20))
    return c | dict(rl=u(.05, .2), rr=u(.08, .28), kick=tuple(r.uniform(-1, 1, 3) * [4, 4, 3]), toss=tuple(r.uniform(-1, 1, 3) * [1.2, .4, .6] + [0, .2, .3]))
def near(c, r):
    d = s.near(c, r, .4); 
    if WHO == 'G': d['push'][0] = float(np.clip(d['push'][0], -2, -.5))
    elif WHO != 'K': d['push'][2] = float(np.clip(d['push'][2], 1.9, 3.2))
    d['toss'] = tuple(np.array(c['toss']) + r.normal(0, .25, 3)); return d
def one(a):
    sd, c0 = a; r = np.random.default_rng(sd); c = first(r) if c0 is None else near(c0, r)
    try:
        with contextlib.redirect_stdout(io.StringIO()): P = best(m.START, c)
        n = 'DownFront' if WHO != 'K' else max(('DownFront', 'DownTurn', 'DownBack'), key=lambda n: {'DownFront': -P[-1].R['spine_03'][1, 2], 'DownBack': P[-1].R['spine_03'][1, 2], 'DownTurn': .75 - abs(P[-1].R['spine_03'][1, 2])}[n])
        _, w = s.score(n, P)
        for q in ('aims', 'cheek') + (('stands', 'flinch') if WHO == 'K' else ()): w.pop(q, None)
        w['skin'] = .15 * sum(thru.within(m.row(P[i])) for i in range(3, len(P), 5)); e = m.row(P[-1]); lo = P[-1].p[1]
        w['boots'] = 12 * max(0, max(min((e[b] @ [x, 0, z, 1])[1], (e[b] @ [x, .08, z, 1])[1]) for b, x, z in ((18, .1, .13), (17, .1, -.05), (22, -.1, .13), (21, -.1, -.05))) - .1)
        w['turns'] = max(0, sum(np.degrees(np.arccos(np.clip(a.rifle[:, 2] @ b.rifle[:, 2], -1, 1))) for a, b in zip(P, P[1:])) - 130) / 60
        w['spin'] = 2 * max(0, max(np.linalg.norm(b.p - a.p) for a, b in zip(P, P[1:])) * 30 - 4.2)
        if WHO == 'G': w.pop('turns'); w['past'] = 6 * sum(max(0, .42 - np.hypot(p.fk().at(q)[0] - .3, p.at(q)[2] - .95)) for p in P[2::6] for q in ('pelvis', 'spine_03', 'Head', 'calf_r', 'foot_r'))
        t = sum(w.values()); return (t if np.isfinite(t) else 99), sd, c, {k: round(float(v), 2) for k, v in w.items() if v > .03}
    except Exception as x: return 99, sd, c, str(x)[:90]
def go(p, jobs, sec):
    t = time.time(); R = []
    for r in p.imap_unordered(one, jobs, 2):
        R.append(r)
        if time.time() - t > sec: break
    return R
if __name__ == '__main__':
    p = Pool(4); R = go(p, ((i, None) for i in range(400)), SEC * .45); p.terminate(); print(len(R), 'errors', sum(isinstance(r[3], str) for r in R), next((r[3] for r in R if isinstance(r[3], str)), '')); R.sort(key=lambda r: r[0]); print([round(r[0], 2) for r in R[:5]])
    for k in range(2):
        T = R[:5]; p = Pool(4); R += go(p, ((10000 * (k + 1) + i, T[i % 5][2]) for i in range(400)), SEC * .27); p.terminate(); R.sort(key=lambda r: r[0]); print(len(R), [round(r[0], 2) for r in R[:5]])
    f = lambda v: round(float(v), 3) if np.isscalar(v) and not isinstance(v, str) else v if isinstance(v, str) or v is None else [round(float(x), 3) for x in v]
    json.dump([{k: f(v) for k, v in r[2].items() if k != 'of'} for r in R[:6]], open(f'out/from_{WHO}.json', 'w'))
    for r in R[:4]: print(round(r[0], 2), r[3])
