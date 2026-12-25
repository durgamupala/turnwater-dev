"""the film soldier's movements, every one from a recording of a real person: python3 moves.py out.bin"""
import struct
from rig import *
CL, ROWS = {}, []
def calm(P, loop):
    """an arm keeps its line, but may not spin about it: what it turns about itself is spread evenly over the keys around"""
    n = len(P); w = np.exp(-(np.arange(-7, 8) / (2.6 if n > 26 and not loop else 6)) ** 2 / 2); w /= w.sum()
    for s in '_l', '_r':
        for q, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'):
            u = nrm(P0[c + s] - P0[q + s]); old = [p.R[q + s].copy() for p in P]; d = np.zeros(n - 1)
            for i in range(n - 1): D = (swing(old[i] @ u, old[i + 1] @ u) @ old[i]).T @ old[i + 1]; d[i] = np.arctan2(np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]]) @ u, np.trace(D) - 1)
            if loop: d -= np.round(d.sum() / 2 / np.pi) * 2 * np.pi / (n - 1)   # no whole turn in a movement that goes round
            e = np.convolve(np.pad(d, 7, 'wrap' if loop else 'reflect') if n > 8 else np.pad(d, 7, 'edge'), w, 'valid'); R = old[0]
            for i in range(n - 1): R = svd(swing(old[i] @ u, old[i + 1] @ u) @ R @ rot(u, e[i])); P[i + 1].R[q + s] = R
    for p in P: p.fk()
def soft(P, loop, k):
    """a recording has shaking single pictures: each one leans on its neighbours"""
    n = len(P); at = (lambda i: i % (n - 1)) if loop else (lambda i: min(max(i, 0), n - 1))
    for _ in range(k):
        o = [p.copy() for p in P]
        for i, p in enumerate(P):
            a, b, c = o[at(i - 1)], o[at(i)], o[at(i + 1)]; p.R = {q: svd(a.R[q] + 2 * b.R[q] + c.R[q]) for q in b.R}; p.p = (a.p + 2 * b.p + c.p) / 4
            if b.rifle is not None: p.rifle = np.c_[svd(a.rifle[:, :3] + 2 * b.rifle[:, :3] + c.rifle[:, :3]), (a.rifle[:, 3] + 2 * b.rifle[:, 3] + c.rifle[:, 3]) / 4]
    [p.fk() for p in P]
def swayed(a, b, n): return a + (b - a) * (.5 - .5 * np.cos(np.arange(n + 1) / n * 2 * np.pi))   # there and back without a knock at either end
def put(name, P, dur, loop=False, stride=0.0, smooth=0):
    P = [p.copy() for p in P]; [p.fk() for p in P]; soft(P, loop, smooth); calm(P, loop)
    CL[name] = dict(at=sum(map(len, ROWS)), n=len(P), dur=round(float(dur), 4), loop=loop, stride=round(float(stride), 3)); ROWS.append(np.stack([row(p) for p in P])); r = max(getattr(p, 'reach', 0) for p in P); print(name, len(P), round(dur, 2), round(stride, 2), 'short by %.3f' % r)
T = lambda a, b, fps: np.linspace(a, b, max(2, round((b - a) * fps) + 1))
# ---------------------------------------------------------------- aiming
def shoulder(p, d=(0, -.012, 1), chest=-.62, lean=.0, off=(0, 0, 0), look=1., roll=.2, w=1.):
    """the stock is in the shoulder, the cheek comes down to it, both hands are closed on it. chest: how far he stands side on"""
    f = p.R['spine_03'] @ Z; have = np.arctan2(f[0], f[2]); t = (chest - have)
    for i, q in enumerate(('spine_01', 'spine_02', 'spine_03')): p.turn(rot(Y, t / 3) @ rot(X, lean / 3), below(q))
    p.fk(); c = p.R['clavicle_r']; p.turn(rot(Y, .16) @ rot(Z, .0), ARM('_r')); p.turn(rot(Y, .1), ARM('_l')); p.fk()
    face(p, np.array(d) + [-.12, -.06, 0], roll + .14, look); d = nrm(np.array(d, float)); s = p.at('upperarm_r'); n = p.at('neck_01'); b = s * .74 + n * .26 + np.array([0, .035, .085]) + off; p.rifle = gun(d, Y, b - d * BUTT); eye = np.array([-.03, 1.665, .075]); H = p.R['Head']; want = p.rifle[:, :3] @ [0, .062, -.085] + p.rifle[:, 3]   # the right eye behind the sights: the neck reaches forward and down, the rifle comes up and in the rest of the way
    g0 = p.rifle[:, 3].copy()
    for _ in range(3):
        j = want - H @ (eye - P0['Head']); n = p.at('neck_01'); a = nrm(p.at('Head') - n); t = swing(a, nrm(j - n)); q = np.arccos(np.clip((np.trace(t) - 1) / 2, -1, 1)); t = mix(np.eye(3), t, min(1, .75 / max(q, 1e-6))); p.R['neck_01'] = t @ p.R['neck_01']; p.fk()
        m = p.on('Head', eye) - want; m = np.clip(p.rifle[:, 3] + m - g0, [-.03, -.03, -.05], [.03, .075, .02]) + g0 - p.rifle[:, 3]; p.rifle[:, 3] += m; want = want + m
    return hold(p, L=dict(at=(.010, .000, .27)))
def kick(p, t, k=1.):
    """a shot: the stock drives the shoulder back, the muzzle climbs, the head is knocked, and he pushes it down again"""
    a = k * (np.exp(-t / .16) * min(1, t / .07 + .12)); s = k * np.exp(-t / .3) * np.sin(min(t / .5, 1) * np.pi)   # the blow, then the slower sway of the whole man
    b = below('spine_01'); p.turn(rot(X, -.14 * a - .05 * s) @ rot(Y, -.17 * a), b); p.turn(rot(Y, -.12 * a), ['clavicle_r', 'upperarm_r']); p.p += [0, -.012 * s, -.05 * a - .03 * s]; p.fk(); return a, s
def brace(p, front, back, wide, low, tilt, shift=0., out=(.12, -.75)):
    """feet planted: the left one forward, the right one back and turned out, weight over the front knee"""
    c = (p.at('foot_l') + p.at('foot_r')) / 2; p.p[1] -= low; p.p[2] += shift; p.fk(); sway = p.p[[0, 2]] - c[[0, 2]]
    for s, z, x, o in ('_l', front, wide, out[0]), ('_r', -back, -wide, out[1]):
        f = p.R['foot' + s]; v = f @ Z; r = rot(Y, o); p.R['foot' + s] = r.copy(); p.R['ball' + s] = r.copy(); p.fk(); leg(p, s, [c[0] + x, .071, c[2] + z], pole=(.25 if s == '_l' else -.75, 0, 1))
    hinge(p, tilt); return p
AIMS = {'A': dict(k='77_03', t=(8.6, 12.6), mirror=True, yaw=-.35, chest=-.7, lean=-.42, st=(.24,.27,.13,.09,.2,.07)), 'B': dict(k='80_03', t=(4.4, 7.0), mirror=False, yaw=-.5, chest=-.85, lean=.0, st=(.17,.2,.09,.035,.1,.03)), 'C': dict(k='79_96', t=(4.6, 6.4), mirror=False, yaw=-.45, chest=-.75, lean=.05, st=(.3,.24,.1,.1,.16,.1)), 'D': dict(k='77_09', t=(7.25, 8.05), mirror=True, yaw=-.3, chest=-.6, lean=-.45, st=(.2,.25,.18,.2,.12,.05))}
def base(a, times):
    P = take(a['k'], times, a['mirror'], a['yaw'], stay=True); m = P[0]; P = [blend(m, p, .7) for p in P]; floor(P)
    for p in P: brace(p, *a['st']); straight(p)
    return P
def aims():
    for n, a in AIMS.items():
        t0, t1 = a['t']; P = base(a, T(t0, t1, 10) if n != 'D' else swayed(t0, t1, 24))
        if n != 'D': P = loop(P, 8)
        floor(P); dur = (len(P) - 1) / 10
        P = [shoulder(p, (.012 * np.sin(i / (len(P) - 1) * 2 * np.pi), -.012 + .008 * np.sin(i / (len(P) - 1) * 4 * np.pi), 1), a['chest'], a['lean']) for i, p in enumerate(P)]; a['still'] = P[0]; put('Aim' + n, P, dur, True)
        F = []; b = base(a, [t0])[0]; floor([b])
        for t in T(0, .9, 24):
            p = b.copy(); k, s = kick(p, t); floor([p]); g = shoulder(p, (.02 * k, -.012 + .10 * k, 1), a['chest'] - .1 * k, a['lean'], look=1, roll=.2 - .12 * k, off=(0, .012 * k, -.02 * k)); F.append(g)
        put('Fire' + n, F, .9)
# ---------------------------------------------------------------- the rifle carried
def port(P, d=(.62, .66, .42), at=(-.13, 1.09, .19), drag=.5, late=1.5, left=.31, bob=.35, turn=.5, R=None):
    """both hands on it, across the chest; it has weight, so it comes a little after him"""
    n = len(P); raw = []; 
    for p in P:
        p.fk(); f = np.cross(p.R['spine_03'] @ X, Y); y = rot(Y, np.arctan2(f[0], f[2])); H = mix(y, p.R['spine_03'], drag); c = p.on('spine_03', P0['spine_03']); raw.append((H, c + H @ (np.array(at) - P0['spine_03'])))
    for i, p in enumerate(P):
        k = i - late; j = int(np.floor(k)); w = k - j; a, b = (raw[max(j, 0)], raw[min(max(j + 1, 0), n - 1)]) if not getattr(P[0], 'round', False) else (raw[j % (n - 1)], raw[(j + 1) % (n - 1)]); H = mix(raw[i][0], mix(a[0], b[0], w), turn); q = raw[i][1] * (1 - bob) + (a[1] * (1 - w) + b[1] * w) * bob; D = H @ nrm(np.array(d, float)); p.rifle = gun(D, H @ np.array([-.1, 1., .35]) if abs(d[1]) > .5 else Y, q); hold(p, L=dict(at=(.010, .000, left)), R=R, pr=(-.7, -.5, -.6), pl=(.6, -.8, -.1))
    return P
def close(k, a, lo, hi, mirror=False):
    """the length of one full round of steps"""
    t = np.arange(lo, hi, 1 / 60); P = take(k, [a, *(a + t)], mirror); L = [q for q in ORDER if q.startswith(('thigh', 'calf', 'foot', 'pelvis'))]; return float(t[int(np.argmin([sum(np.sum((P[0].R[q] - p.R[q]) ** 2) for q in L) for p in P[1:]]))])
def runs():
    for n, k, a, lo, hi, kw in (('RunA', '09_01', .1, .5, .95, {}), ('RunB', '09_04', .08, .5, .95, dict(d=(.75, .4, .5), at=(-.15, 1.06, .2))), ('RunC', '16_35', .12, .6, 1.1, dict(d=(.5, .8, .3), at=(-.12, 1.04, .19))), ('RunD', '139_10', 1.9, .5, 1.0, dict(d=(.8, .15, .55), at=(-.15, 1.07, .2)))):
        L = close(k, a, lo, hi); m = int(round(L * 26)); e = 4; tm = a + np.arange(m + e) * L / m; P = take(k, [t if t < 99 else t for t in tm]); v = np.linalg.norm((P[m - 1].p - P[0].p)[[0, 2]]) / (L * (m - 1) / m); f = P[m - 1].p - P[0].p; w = np.arctan2(f[0], f[2])
        for p in P: p.turn(rot(Y, -w), BODY); p.p = rot(Y, -w) @ p.p
        onspot(P); P = loop(P, e); floor(P, True)
        for p in P: hinge(p, .02 if n != 'RunD' else -.08); straight(p, .25); face(p, (0, -.06, 1), 0, .6)
        P[0].round = True; port(P, **{'drag': .9, 'turn': .35, 'bob': .5, **kw}); P[-1] = P[0].copy(); put(n, P, L, True, v, 2 if n == 'RunD' else 0)
# ---------------------------------------------------------------- down behind cover, and up
def lows():
    for n, a, b, yaw, d, at in ('LowA', 4.6, 6.1, -.3, (.35, .86, .36), (-.12, 1.08, .2)), ('LowB', 11.2, 13.2, .25, (.75, .3, .6), (-.16, 1.12, .2)):
        P = take('77_09', swayed(a, b, round((b - a) * 27)), True, yaw, stay=True); m = P[0]; P = [blend(m, p, .5) for p in P]; floor(P)
        for i, p in enumerate(P): brace(p, .16, .2, .15, .0, 0., 0.); straight(p, .6); p.turn(rot(X, -.62), below('spine_01')); p.fk(); face(p, (.1 * np.sin(i / (len(P) - 1) * 2 * np.pi), .02, 1), 0, .8)
        port(P, d, at, late=0, bob=0); globals()[n] = P; put(n, P, (len(P) - 1) / 10, True)
    for n in 'ABCD':
        A = LowB[0] if n in 'BD' else LowA[0]; E = AIMS[n]['still']; F = []
        for t in T(0, .55, 24):
            u = t / .55; legs = sm(0, .8, u); p = blend(A, E, legs); r = sm(.0, 1, u); p.rifle = np.c_[mix(A.rifle[:, :3], E.rifle[:, :3], r), A.rifle[:, 3] * (1 - r) + E.rifle[:, 3] * r + np.array([0, .02, .03]) * np.sin(u * np.pi)]; p.turn(rot(X, .16 * np.sin(u * np.pi)), below('spine_01')); floor([p]); F.append(hold(p, L=dict(at=(.010, .000, .31 - .04 * r))))
        put('Rise' + n, F, .55)
# the bolt: up, back, forward, down. Where the right hand is on the rifle, and when
BOLT = [(0, (0, -.015, 0)), (.22, (-.05, .05, .03)), (.34, (-.03, .08, .03)), (.5, (-.03, .085, -.07)), (.62, (-.03, .085, -.07)), (.78, (-.03, .08, .03)), (.9, (-.05, .045, .03)), (1.15, (0, -.015, 0))]
def load(name, P, d, off, dur=1.4, own=None):
    """he brings it down before him and works the bolt"""
    F = []; t_ = [b[0] for b in BOLT]; b_ = np.array([b[1] for b in BOLT])
    for i, t in enumerate(T(0, dur, 20)):
        p = P[i % len(P)].copy(); p.fk(); h = np.array([np.interp(t, t_, b_[:, c]) for c in range(3)]); w = sm(.0, .2, t) * (1 - sm(.95, 1.2, t)); jerk = np.exp(-((t - .48) / .06) ** 2) - np.exp(-((t - .78) / .06) ** 2)
        y = rot(Y, np.arctan2(*(p.R['spine_03'] @ Z)[[0, 2]]) if own is None else own); D = y @ nrm(np.array(d, float)); p.rifle = gun(D, y @ np.array([-.25, 1, 0]), p.at('spine_03') + y @ np.array(off) - D * .03 * jerk); p.turn(rot(Y, .05 * jerk), below('spine_03')); p.fk(); face(p, y @ np.array([-.12, -.75, 1]), .1, w * .8); F.append(hold(p, R=dict(at=h, m=(.9, -.2 - .3 * w, .2), t=(0, .6 + .3 * w, .78 - .4 * w)), pr=(-.9, -.35, -.3)))
    put(name, F, dur)
def loads(): load('LowLoad', LowA, (.5, .42, .8), (-.10, -.10, .27), own=-.25); load('StandLoad', [q for q in base(AIMS['C'], T(4.6, 6.4, 20))], (.5, .22, .85), (-.10, -.16, .22))
# ---------------------------------------------------------------- hit, and falling
def drop(P, i0, at, d, up, fps, spin=2.):
    """the rifle leaves his hands at frame i0, falls and lies at `at`"""
    R0, p0 = P[i0].rifle[:, :3], P[i0].rifle[:, 3]; G = gun(d, up, np.array(at, float)); n = max(3, int(fps * (.04 + .72 * np.sqrt(2 * max(.05, p0[1]) / 9.8))))
    for i in range(i0, len(P)):
        u = min(1, (i - i0) / n); q = p0 * (1 - u) + G[:, 3] * u; q[1] = max(at[1], p0[1] + (G[1, 3] - p0[1]) * u * u); b = max(0, 1 - abs((i - i0 - n) / 3 - 1)) * .05 if i > i0 + n else 0; R = mix(R0, G[:, :3], sm(0, 1, u)); D = R[:, 2]; k = nrm(np.cross(D, Y)); t = .75 * np.sin(np.pi * min(1, (i - i0) / (n + 3))) ** 1.5   # the butt is heavy: it goes down first, then the barrel slaps the stones
        R = rot(k, t) @ R; low = q[1] - .4 * R[1, 2] - .06; q[1] += max(0, .0 - low); P[i].rifle = np.c_[R, q + [0, b * .5, 0]]
def limp(P, fps, at):
    """when he is down his hands lie on the ground, not in the air"""
    for i, p in enumerate(P):
        w = sm(at, at + .4, i / fps)
        if w <= 0: continue
        y = (p.R['pelvis'] @ Z)[1]; v = w * sm(.35, .9, -y)   # on his face: the legs fall apart, one knee drawn up a little
        for q, a in (('thigh_r', -.30), ('calf_r', .25), ('foot_r', .25), ('ball_r', .25), ('thigh_l', .2), ('calf_l', -.35), ('foot_l', -.35), ('ball_l', -.35)): p.turn(rot(Y, a * v), [q])
        p.fk()
        for s in ('_l', '_r') if v > 0 else ():
            k = p.at('foot' + s)
            if k[1] > .11: leg(p, s, [k[0], k[1] + (.11 - k[1]) * v, k[2]], pole=(.3 if s == '_l' else -.3, -1, 0))
        v = w * sm(.35, .9, y)
        for s in ('_l', '_r') if v > 0 else ():   # on his back: the heels touch the stones
            k = p.at('foot' + s)
            if k[1] > .075: leg(p, s, [k[0], k[1] + (.075 - k[1]) * v, k[2]], pole=(.3 if s == '_l' else -.5, 1, 0))
        for s in '_l', '_r':
            k = p.at('hand' + s); S = p.at('upperarm' + s); e = p.at('lowerarm' + s); q = np.array([k[0], min(k[1], .045) * w + k[1] * (1 - w), k[2]]); o = (e - S) * [1, 0, 1]; o = nrm(o) if np.linalg.norm(o) > .03 else X * (1 if s == '_l' else -1); R = swing(k - e, q - e) @ p.R['hand' + s]; arm(p, s, R, q - R @ P0['hand' + s], o + [0, -.35 * w, 0], w)
def fall(name, k, times, dur, start, rel, at, d, up=(1, .1, 0), mirror=False, yaw=0., melt=.2, push=None, fps=24, speed=1.):
    """times: where in the recording he is, at even steps of the fall (a recording may run backwards: getting up is falling down)"""
    n = round(dur * fps) + 1; u = np.linspace(0, 1, n) ** speed; v = np.interp(u, *zip(*times)); w_ = np.array([1, 2, 3, 2, 1]) / 9; v = np.convolve(np.pad(v, 2, 'reflect', reflect_type='odd'), w_, 'valid'); P = take(k, v, mirror, yaw); f = [i for i in range(n)]; P0_ = P[0].p.copy()
    for i, p in enumerate(P):
        if push: p.p[[0, 2]] += np.array(push) * sm(0, 1, u[i])
    floor(P); S = start.copy(); S.fk(); o = (S.p - P[0].p) * [1, 0, 1]
    for i, p in enumerate(P): p.p += o
    r0 = S.rifle; out = []
    for i, p in enumerate(P):
        t = i / fps; w = sm(0, melt, t); q = blend(S, p, w); hit = np.exp(-((t - .09) / .055) ** 2); q.turn(rot(X, -.3 * hit) @ rot(Y, .25 * hit), below('spine_01')); q.fk(); H = q.R['spine_03'] @ S.R['spine_03'].T; c = q.at('spine_03'); c0 = S.at('spine_03'); D = H @ r0[:, 2]; m = c + H @ (r0[:, 3] - c0); D[1] = np.clip(D[1], max(-.45, (.04 - m[1]) / .95), .6); q.rifle = gun(D, H @ r0[:, 1], m); out.append(q)
    i0 = round(rel * fps); floor(out)
    for i, q in enumerate(out):
        w = 1 - sm(rel - .12, rel + .1, i / fps); hold(q, right=w, left=1 - sm(rel - .22, rel - .02, i / fps))
    floor(out); limp(out, fps, dur * .5); floor(out); drop(out, i0, at, d, np.cross(nrm(np.array(d, float)), Y), fps); put(name, out, dur, smooth=2); return out
def hits():
    A, C, B_ = AIMS['A']['still'], AIMS['C']['still'], AIMS['B']['still']
    fall('DownBack', '90_18', [(0, .42), (.55, 1.05), (.8, 1.4), (1, 1.9)], 1.15, A, .3, (-.85, .035, .1), (.3, 0, .95), yaw=-.3)
    fall('DownSit', '77_18', [(0, 5.2), (.3, 4.6), (.6, 3.6), (.85, 2.6), (1, 1.6)], 1.5, C, .5, (-.7, .035, .75), (.9, 0, .4), yaw=-.4, melt=.45)
    fall('DownFront', '139_16', [(0, 3.75), (.28, 3.0), (.5, 2.35), (.7, 1.55), (1, .4)], .95, B_, .2, (-1.0, .035, .9), (.35, 0, .94), yaw=-.2, speed=1.35)
    fall('DownTurn', '139_16', [(0, 3.75), (.3, 2.9), (.55, 2.2), (.75, 1.4), (1, .2)], .95, A, .2, (-.05, .035, .9), (-.5, 0, 1), mirror=True, yaw=.9, speed=1.3)
    a = .4; P = take('127_05', T(.42, 1.55, 24), False, -.3); floor(P); S = C.copy(); S.fk(); n = len(P); o = S.p - P[0].p; F = []
    for i, p in enumerate(P):   # hit: thrown back on his heels, the rifle still in one hand, then he has it again
        t = i / 24; p.p += o * [1, 0, 1]; q = blend(S, p, sm(0, .1, t) * (1 - sm(.62, 1.1, t))); q.p[[0, 2]] = S.p[[0, 2]] + np.array([-.03, -.2]) * np.sin(np.pi * min(1, t / 1.1)) ** 2; q.fk(); H = q.R['spine_03'] @ S.R['spine_03'].T; z = np.exp(-((t - .35) / .22) ** 2); D = H @ S.rifle[:, 2]; D = nrm(D * (1 - .6 * z) + np.array([.45, .35, .5]) * z); q.rifle = gun(D, Y, q.at('spine_03') + H @ (S.rifle[:, 3] - S.at('spine_03')) + np.array([-.05, -.12, .05]) * z); F.append(q)
    [face(q, q.R['spine_03'] @ np.array([.1, .28, 1.]), .1, .85 * np.exp(-((i / 24 - .3) / .3) ** 2)) for i, q in enumerate(F)]
    floor(F); [hold(q) for i, q in enumerate(F)]; put('HitBack', F, (n - 1) / 24, smooth=1)
    P = take('22_12', T(.35, 1.25, 24), True, -.2); onspot(P); floor(P); S = A.copy(); S.fk(); F = []
    for i, p in enumerate(P):   # hit in the arm: he folds over it and comes up again
        t = i / 24; q = blend(S, p, .8 * sm(0, .12, t) * (1 - sm(.5, .88, t))); z = np.exp(-((t - .22) / .17) ** 2); q.turn(rot(X, .5 * z) @ rot(Y, -.35 * z), below('spine_01')); q.p[1] -= .1 * z; floor([q]); H = q.R['spine_03'] @ S.R['spine_03'].T; D = nrm(H @ S.rifle[:, 2] + np.array([.2, -.35, 0]) * z); q.rifle = gun(D, Y, q.at('spine_03') + H @ (S.rifle[:, 3] - S.at('spine_03')) + np.array([.02, -.1, 0]) * z); F.append(hold(q))
    put('HitFold', F, (len(P) - 1) / 24, smooth=1)
def throws():
    P = take('113_24', T(2.2, 3.4, 24), False, -.25); floor(P)
    for i, p in enumerate(P):
        t = i / 24; back, go = np.exp(-((t - .42) / .16) ** 2), np.exp(-((t - .78) / .16) ** 2); p.turn(rot(Y, -.55 * back + .45 * go) @ rot(X, -.22 * back + .3 * go), below('spine_01')); p.turn(rot(X, -.5 * back), ['upperarm_r', 'lowerarm_r', 'hand_r']); p.fk(); face(p, (0, .05, 1), 0, .8); floor([p])
        y = rot(Y, np.arctan2(*(p.R['spine_03'] @ Z)[[0, 2]])); p.rifle = gun(y @ nrm(np.array([.25, -.25, 1])), Y, p.at('upperarm_l') + y @ np.array([.1, -.47, -.12])); hold(p, right=0, L=dict(at=(0, .0, .12), m=(.1, -1, .1), t=(0, .1, 1)), pl=(.8, -.3, -.7))
    put('Throw', P, 1.2)
def stab():
    """the rifle drawn back at the hip, then driven forward with the whole body behind it; it lands at half a second"""
    b = base(AIMS['C'], [5.])[0]; F = []
    for t in T(0, .95, 24):
        p = b.copy(); p.fk(); back = sm(0, .32, t) * (1 - sm(.36, .5, t)); go = sm(.34, .5, t) * (1 - .75 * sm(.58, .95, t)); f = p.at('foot_l').copy(), p.at('foot_r').copy()
        p.p += [0, -.05 * back - .13 * go, -.13 * back + .28 * go]; p.fk(); leg(p, '_l', f[0] + [0, .07 * np.sin(np.pi * sm(.3, .52, t)), .3 * sm(.3, .52, t) * (1 - sm(.7, .95, t))]); leg(p, '_r', f[1]); p.turn(rot(Y, -.35 * back + .5 * go) @ rot(X, .3 * go), below('spine_01')); floor([p]); face(p, (0, -.05, 1), 0, .9)
        c = p.at('spine_03'); p.rifle = gun((.05, .12 * back - .02, 1), Y, c + np.array([-.16, -.27 + .1 * go, .1 - .17 * back + .33 * go])); F.append(hold(p, pr=(-.8, .1, -.8)))
    put('Stab', F, .95)
def idles():
    for n, k, a, b, mir, kw in ('IdleA', '139_02', .4, 7.4, False, dict(d=(.85, .38, .3), at=(-.12, .98, .2))), ('IdleB', '77_02', 2, 9, True, dict(d=(.72, -.42, .5), at=(-.17, 1.06, .17), left=.3)), ('IdleC', '40_10', 8.5, 11.2, False, dict(d=(.66, .62, .34), at=(-.17, 1.0, .19))):
        P = take(k, T(a, b, 8), mir, 0, stay=True) if n != 'IdleC' else take(k, swayed(a, b, 56), mir, 0, stay=True); P = loop(P, 16) if n != 'IdleC' else P; floor(P); N = len(P) - 1
        for i, p in enumerate(P): face(p, (.5 * np.sin(i / N * 2 * np.pi) + .15 * np.sin(i / N * 6 * np.pi), +.07, 1), 0, 1.)
        P[0].round = True; port(P, late=0, bob=0, **kw); put(n, P, N / 8, True, smooth=6 if n == 'IdleC' else 2)
if __name__ == '__main__':
    aims(); runs(); lows(); loads(); hits(); throws(); stab(); idles()
    h = json.dumps(dict(rows=sum(map(len, ROWS)), clips=CL)).encode(); h += b' ' * (-len(h) % 4); a = np.concatenate(ROWS); print(a.shape, a.nbytes // 4 >> 10, 'KB'); open(sys.argv[1], 'wb').write(struct.pack('<I', len(h)) + h + a.astype('<f2').tobytes())
