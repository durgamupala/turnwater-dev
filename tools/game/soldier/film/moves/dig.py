"""a man who digs with a pick: dig.py /home/.../film_moves.bin DIG.bin [OUT.png]  a small file of its own, laid under the crowd like late_moves.bin.
He stands as in 'Guard', lifts the pick over his right shoulder, brings it down before him (it bites at .55 s) and draws it back. The bone 'rifle' is the pick: z runs along the handle to the head, its point looks along -y; the right hand holds it at 0, the left at .36."""
import sys, json, struct, numpy as np
src = open(__file__.replace('dig.py', 'carry.py')).read().split('OPEN = {}')[0]; DST, PIC = sys.argv[2], (sys.argv + [None])[3]; sys.argv = sys.argv[:2]; exec(src)
def way(t, K):
    T, V = [k[0] for k in K], np.array([k[1] for k in K], float); i = int(np.clip(np.searchsorted(T, t, 'right') - 1, 0, len(T) - 2)); u = sm(T[i], T[i + 1], t); return V[i] * (1 - u) + V[i + 1] * u
def dig(n=31, dur=1., side=1.):
    G, c = poses('Guard'); g = G[0]; f0 = {s: g.at('foot' + s).copy() for s in ('_l', '_r')}; o = []
    for i in range(n):
        t = dur * i / (n - 1); p = g.copy(); p.fk(); back = sm(0, .34, t) * (1 - sm(.38, .55, t)); go = sm(.40, .55, t) * (1 - sm(.68, .97, t))
        p.p += [0, .01 * back - .10 * go, -.06 * back + .10 * go]; p.turn(rot(X, -.14 * back + .34 * go) @ rot(Y, side * (-.26 * back + .10 * go)), below('spine_01')); p.fk(); leg(p, '_l', f0['_l']); leg(p, '_r', f0['_r'])
        d = way(t, [(0, (.10 * side, .52, .84)), (.34, (-.22 * side, .92, -.30)), (.46, (-.08 * side, .70, .70)), (.55, (.02, -.16, 1)), (.68, (.02, -.12, 1)), (1, (.10 * side, .52, .84))])
        at = way(t, [(0, (-.10, -.30, .26)), (.34, (-.11, -.08, .22)), (.46, (-.08, -.06, .28)), (.55, (-.05, -.27, .19)), (.68, (-.05, -.25, .18)), (1, (-.10, -.30, .26))])
        face(p, (0, -.10 - .12 * go, 1), 0, .9); p.rifle = gun(d, Y if abs(nrm(np.array(d, float))[1]) < .9 else np.array([0, .4, -1.]), p.at('spine_03') + at)
        hold(p, R=dict(m=(.75, -.65, 0), t=(0, 0, 1), at=(0, 0, 0)), L=dict(m=(-.75, -.65, 0), t=(0, 0, 1), at=(0, 0, .36 - .13 * back)), pr=(-.8, -.6, -.4), pl=(.8, -.6, .1)); o.append(p)
    o[-1] = o[0]; print('short by', [round(getattr(p, 'reach', 0), 2) for p in o]); return np.array([row(p) for p in o]), dict(at=0, n=n, dur=dur, loop=False, stride=0.)
W, c = dig(); H = dict(bones=25, rows=len(W), clips={'Dig': c}); j = json.dumps(H).encode(); j += b' ' * (-len(j) % 4); open(DST, 'wb').write(struct.pack('<I', len(j)) + j + W.astype('<f2').tobytes()); print(len(W), 'rows')
if PIC:
    S = 420; im = view.Image.new('RGB', (S * 8, S * 2))
    for l, a in enumerate((1.57, .25)):
        for i in range(8): im.paste(view.draw(W[i * 30 // 7], a, S, .05, (0, 1.05, .1), 2.6), (i * S, l * S))
    im.save(PIC)
