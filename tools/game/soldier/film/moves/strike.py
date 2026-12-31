"""a man who strikes with the butt of his rifle: strike.py MOVES.bin [OUT.png]  adds or replaces 'Butt', after what carry.py put there.
He stands as in 'Guard'; the butt goes back beside his right hip, comes up and round into whoever stands a good step before him (at .55 s), and he goes back on guard."""
import sys, json, struct, numpy as np
src = open(__file__.replace('strike.py', 'carry.py')).read().split('OPEN = {}')[0]; F, OUT = sys.argv[1], (sys.argv + [None])[2]; exec(src)
def way(t, K):
    T, V = [k[0] for k in K], np.array([k[1] for k in K], float); i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); u = sm(T[i], T[i + 1], t); return V[i] * (1 - u) + V[i + 1] * u
def butt(n=30, dur=1.):
    G, c = poses('Guard'); g = G[0]; f0 = {s: g.at('foot' + s).copy() for s in ('_l', '_r')}; Q = g.rifle; c0 = g.at('spine_03'); d0, a0 = Q[:, 2], Q[:, 3] - c0; o = []
    for i in range(n):
        t = dur * i / (n - 1); p = g.copy(); p.fk(); back = sm(0, .34, t) * (1 - sm(.38, .54, t)); go = sm(.38, .55, t) * (1 - sm(.66, .97, t))
        p.p += [0, -.07 * back - .06 * go, -.10 * back + .16 * go]; p.turn(rot(Y, -.42 * back + .62 * go) @ rot(X, .06 * back + .16 * go), below('spine_01')); p.fk()
        st = sm(.36, .52, t) * (1 - sm(.72, .95, t)); leg(p, '_l', f0['_l'] + [0, .07 * np.sin(np.pi * sm(.36, .52, t)) + .06 * np.sin(np.pi * sm(.72, .95, t)), .24 * st]); leg(p, '_r', f0['_r'])
        d = way(t, [(0, d0), (.34, (.42, .50, .76)), (.47, (.62, .66, -.10)), (.56, (.52, .30, -.80)), (.66, (.50, .36, -.76)), (1, d0)]); at = way(t, [(0, a0), (.34, (-.06, -.24, .18)), (.47, (-.04, -.16, .30)), (.56, (.03, .06, .34)), (.66, (.03, .04, .33)), (1, a0)])
        face(p, (0, -.04, 1), 0, .95); p.rifle = gun(d, Y, p.at('spine_03') + at); hold(p, R=dict(m=(.6, -.7, .4), t=(-.1, .9, -.1), at=(0, -.03, -.08)), pr=(-.8, -.5, -.6), pl=(.7, -.9, .1)); o.append(p)
    print('short by', round(max(getattr(p, 'reach', 0) for p in o), 3)); return np.array([row(p) for p in o]), dict(c, dur=dur, loop=False, stride=0.)
W, c = butt()
if OUT:
    S = 420; im = view.Image.new('RGB', (S * 8, S * 2))
    for l, a in enumerate((1.57, .25)):
        for i in range(8): im.paste(view.draw(W[i * 29 // 7 if i else 0], a, S, .05, (0, .95, .1), 2.2), (i * S, l * S))
    im.save(OUT)
C = H['clips']; M = M[:C['Butt']['at']] if 'Butt' in C else M; C.pop('Butt', None); C['Butt'] = dict(at=len(M), n=len(W), dur=c['dur'], loop=False, stride=0.); M = np.concatenate([M, W])
H['rows'] = len(M); j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(F, 'wb').write(struct.pack('<I', len(j)) + j + M.astype('<f2').tobytes())
