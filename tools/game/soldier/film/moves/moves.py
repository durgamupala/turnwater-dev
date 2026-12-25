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
def keep(name, P, dur):
    """as it is: weight has already smoothed it"""
    CL[name] = dict(at=sum(map(len, ROWS)), n=len(P), dur=round(float(dur), 4), loop=False, stride=0.0); ROWS.append(np.stack([row(p) for p in P])); print(name, len(P), round(dur, 2))
T = lambda a, b, fps: np.linspace(a, b, max(2, round((b - a) * fps) + 1))
# ---------------------------------------------------------------- aiming
AIMING = dict(L=dict(at=(.010, .000, .27)), R=dict(m=(.55, .25, .8), t=(-.1, .9, -.1), at=(0, -.03, -.08)), pr=(-.6, -1, -.1), pl=(-.15, -1, 0))   # both elbows hang: the left one under the rifle
def shoulder(p, d=(0, -.012, 1), chest=-.62, lean=.0, off=(0, 0, 0), look=1., roll=.2, w=1., how=AIMING):
    """the stock is in the shoulder, the cheek comes down to it, both hands are closed on it. chest: how far he stands side on"""
    f = p.R['spine_03'] @ Z; have = np.arctan2(f[0], f[2]); t = (chest - have)
    for i, q in enumerate(('spine_01', 'spine_02', 'spine_03')): p.turn(rot(Y, t / 3) @ rot(X, lean / 3), below(q))
    p.fk(); c = p.R['clavicle_r']; p.turn(rot(Y, .16) @ rot(Z, .0), ARM('_r')); p.turn(rot(Y, .1), ARM('_l')); p.fk()
    face(p, np.array(d) + [-.12, -.06, 0], roll + .14, look); d = nrm(np.array(d, float)); s = p.at('upperarm_r'); n = p.at('neck_01'); b = s * .74 + n * .26 + np.array([0, .035, .085]) + off; p.rifle = gun(d, Y, b - d * BUTT); eye = np.array([-.03, 1.665, .075]); H = p.R['Head']; want = p.rifle[:, :3] @ [0, .062, -.085] + p.rifle[:, 3]   # the right eye behind the sights: the neck reaches forward and down, the rifle comes up and in the rest of the way
    g0 = p.rifle[:, 3].copy()
    for _ in range(3):
        j = want - H @ (eye - P0['Head']); n = p.at('neck_01'); a = nrm(p.at('Head') - n); t = swing(a, nrm(j - n)); q = np.arccos(np.clip((np.trace(t) - 1) / 2, -1, 1)); t = mix(np.eye(3), t, min(1, .75 / max(q, 1e-6))); p.R['neck_01'] = t @ p.R['neck_01']; p.fk()
        m = p.on('Head', eye) - want; m = np.clip(p.rifle[:, 3] + m - g0, [-.03, -.03, -.05], [.03, .075, .02]) + g0 - p.rifle[:, 3]; p.rifle[:, 3] += m; want = want + m
    return hold(p, **how)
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
        P0_ = P[0].copy(); P0_.fk()
        P = [shoulder(p, (.012 * np.sin(i / (len(P) - 1) * 2 * np.pi), -.012 + .008 * np.sin(i / (len(P) - 1) * 4 * np.pi), 1), a['chest'], a['lean']) for i, p in enumerate(P)]; a['still'] = P[0]; a['was'] = shoulder(P0_, (.012 * np.sin(0), -.012, 1), a['chest'], a['lean'], how=dict(L=dict(at=(.010, .000, .27)))); put('Aim' + n, P, dur, True)   # was: the elbows the falls were searched with
        F = []; b = base(a, [t0])[0]; floor([b])
        for t in T(0, .9, 24):
            p = b.copy(); k, s = kick(p, t); floor([p]); g = shoulder(p, (.03 * k, -.012 + .15 * k, 1), a['chest'] - .15 * k, a['lean'], look=1, roll=.2 - .12 * k, off=(0, .015 * k, -.035 * k)); F.append(g)
        put('Fire' + n, F, .9)
# ---------------------------------------------------------------- the rifle carried
def port(P, d=(.62, .66, .42), at=(-.13, 1.09, .19), drag=.5, late=1.5, left=.31, bob=.35, turn=.5, R=None, swing_=0.):
    """both hands on it, across the chest; it has weight, so it comes a little after him"""
    n = len(P); raw = []; arms = []
    for p in P: p.fk(); c = p.R['spine_03']; l, r = (c.T @ (p.at('hand' + s) - p.at('spine_03')) for s in ('_l', '_r')); arms.append(((l + r) / 2, l - r))
    arms = np.array(arms); arms = (arms - arms.mean(0)) * swing_   # what his arms did in the recording moves the rifle now
    for p in P:
        p.fk(); f = np.cross(p.R['spine_03'] @ X, Y); y = rot(Y, np.arctan2(f[0], f[2])); H = mix(y, p.R['spine_03'], drag); c = p.on('spine_03', P0['spine_03']); raw.append((H, c + H @ (np.array(at) - P0['spine_03'] + arms[len(raw)][0])))
    for i, p in enumerate(P):
        k = i - late; j = int(np.floor(k)); w = k - j; a, b = (raw[max(j, 0)], raw[min(max(j + 1, 0), n - 1)]) if not getattr(P[0], 'round', False) else (raw[j % (n - 1)], raw[(j + 1) % (n - 1)]); H = mix(raw[i][0], mix(a[0], b[0], w), turn); q = raw[i][1] * (1 - bob) + (a[1] * (1 - w) + b[1] * w) * bob; D = H @ nrm(np.array(d, float) + arms[i][1] * [0, .6, 1.]); p.rifle = gun(D, H @ np.array([-.1, 1., .35]) if abs(d[1]) > .5 else Y, q)
    e = free(P, getattr(P[0], 'round', False)); print('off his coat by', e.max().round(3), 'left', max(inside(p, p.rifle) for p in P).__round__(3))
    R, pr = ease(P, left, (-.7, -.5, -.6)) if R is None else (R, (-.7, -.5, -.6))
    L, pl = ease(P, 0, (.6, -.8, -.1), '_l', (.010, .000, left))
    for p in P: hold(p, L=L, R=R, pr=pr, pl=pl)
    P[0].grip = R, pr, L, pl; return P
def close(k, a, lo, hi, mirror=False):
    """the length of one full round of steps"""
    t = np.arange(lo, hi, 1 / 60); P = take(k, [a, *(a + t)], mirror); L = [q for q in ORDER if q.startswith(('thigh', 'calf', 'foot', 'pelvis'))]; return float(t[int(np.argmin([sum(np.sum((P[0].R[q] - p.R[q]) ** 2) for q in L) for p in P[1:]]))])
HEEL = np.array([0, 0, -.062])   # behind the ankle, on the ground, where the boot's heel comes down first
def held(P, v, dt):
    """a boot that carries him stays on its stone, from the first touch of the heel until the ball leaves: while it is down it goes back exactly as fast as the ground does (feet.py measures it). P is a round, the last pose is the first again"""
    n = len(P) - 1; o = [p.copy() for p in P]; [p.fk() for p in o]
    for s in '_l', '_r':
        hl = P0['foot' + s] * [1, 0, 1] + HEEL; bl = P0['ball' + s] * [1, 0, 1]; H = np.array([p.on('foot' + s, hl) for p in o[:n]]); q = np.array([p.on('ball' + s, bl) for p in o[:n]]); long = np.linalg.norm(hl - bl); y = q[:, 1]; k = int(y.argmin()); down = y < y.min() + .035; a = b = k
        while down[(a - 1) % n] and k - a < n // 2: a -= 1
        while down[(b + 1) % n] and b - k < n // 2: b += 1
        w = np.arange(a, b + 1); z0 = np.mean(q[w % n, 2] + v * dt * w); x0 = q[w % n, 0].mean(); a0 = a
        while H[(a - 1) % n, 1] < H[(a) % n, 1] + .06 and H[(a - 1) % n, 1] < y.min() + .05 and a0 - a < 4: a -= 1   # the heel is there before the ball
        for i in range(a - 5, b + 4):
            u = 1. if a <= i <= b else sm(0, 1, 1 - (a - i) / 6) if i < a else sm(0, 1, 1 - (i - b) / 4); e = max(i, a); e = min(e, b); p = P[i % n]; p.fk(); g = z0 - v * dt * e
            if i < a0: d = np.array([x0, .004 if i >= a else H[i % n, 1], g - long]) - H[i % n]   # on his heel, the toes still up
            else: d = np.array([x0, .0, g]) - q[e % n]
            leg(p, s, p.at('foot' + s) + d * u)
    P[-1] = P[0].copy(); return P
START = {}   # where a fall can begin when he does not aim
def starts(): runs(); aims(); lows(); START.update(K=LowA[0], **{n: AIMS[n]['still'] for n in 'ABC'})
def runs():
    """port arms: the butt at the right hip, the muzzle over the left shoulder"""
    up = dict(d=(.66, .74, .02), at=(-.16, 1.14, .2), left=.28, drag=.35)
    for n, k, a, lo, hi, lean, kw in (('RunA', '09_01', .1, .5, .95, .2, {}), ('RunB', '09_04', .08, .5, .95, .24, dict(d=(.7, .68, .05))), ('RunC', '16_35', .12, .6, 1.1, .16, dict(d=(.6, .78, .04))), ('RunD', RUND[0], RUND[1], .55, 1.05, .14, dict(d=(.66, .73, .0), at=(-.17, 1.13, .2)))):
        L = close(k, a, lo, hi); m = int(round(L * 30)); e = 4; tm = a + np.arange(m + e) * L / m; P = take(k, tm); v = np.linalg.norm((P[m - 1].p - P[0].p)[[0, 2]]) / (L * (m - 1) / m); f = P[m - 1].p - P[0].p; w = np.arctan2(f[0], f[2])
        for p in P: p.turn(rot(Y, -w), BODY); p.p = rot(Y, -w) @ p.p
        onspot(P); P = loop(P, e); floor(P, True)
        for p in P: hinge(p, lean); straight(p, .25); face(p, (0, -.06, 1), 0, .6)
        held(P, v, L / m); P[0].round = True; port(P, **{'turn': .35, 'bob': .5, 'swing_': .3, **up, **kw}); P[-1] = P[0].copy(); put(n, P, L, True, v)
        if n == 'RunA': START.update(R1=P[round(.12 / L * (len(P) - 1))], R2=P[round(.48 / L * (len(P) - 1))])
RUND = '02_03', .3
# ---------------------------------------------------------------- down behind cover, and up
def breathe(P, dur, every=3.6, k=1.):
    """his chest fills and sinks, whatever else he does"""
    c = max(1, round(dur / every)); n = len(P) - 1
    for i, p in enumerate(P): a = np.sin(i / n * c * 2 * np.pi); p.turn(rot(X, -.018 * k * a), below('spine_02')); p.turn(rot(X, .012 * k * a), ['neck_01', 'Head']); p.turn(rot(Z, .02 * k * a), ARM('_l')); p.turn(rot(Z, -.02 * k * a), ARM('_r')); p.fk()
def kneel(times, up, turn=0., yaw=0.):
    """on one knee, from the recording of a man who kneels down: the right knee and its toes on the stones, the left foot flat before him"""
    P = take('23_03', times, False, yaw, stay=True); m = P[0]; P = [blend(m, p, .7) for p in P]; floor(P); floor([m]); f, r = m.at('foot_l').copy(), m.at('foot_r').copy(); foot = m.R['foot_r'].copy(), m.R['ball_r'].copy()
    for p in P:
        p.p[1] -= p.at('calf_r')[1] - .030; p.fk(); leg(p, '_l', [f[0], .088, f[2] + .04]); K = p.at('calf_r'); b = np.linalg.norm(P0['foot_r'] - P0['calf_r']); y = .180; to = K + nrm(np.array([r[0] - K[0], 0, r[2] - K[2]])) * np.sqrt(b * b - (y - K[1]) ** 2); to[1] = y; p.R['calf_r'] = swing(p.R['calf_r'] @ (P0['foot_r'] - P0['calf_r']), to - K) @ p.R['calf_r']; p.R['foot_r'], p.R['ball_r'] = foot[0].copy(), foot[1].copy(); p.fk()
        p.turn(rot(X, -up) @ rot(Y, turn), below('spine_01')); p.fk(); straight(p, .5)
    return P
def lows():
    look = lambda i, n, a: a * (sm(.12, .2, i / n) - sm(.36, .46, i / n)) - .8 * a * (sm(.62, .7, i / n) - sm(.86, .95, i / n))   # quick looks to either side with rests between, as people look
    for n, a, b, up, turn, d, at, g, hz in ('LowA', 2.2, 3.7, .34, .12, (.34, .95, .10), (-.15, 1.13, .23), .5, 5.6), ('LowB', 1.9, 2.8, .16, -.12, (.42, .95, .02), (-.17, 1.12, .22), .4, 6.4):
        N = round(hz * 9); P = kneel(swayed(a, b, N), up, turn)
        for i, p in enumerate(P): p.turn(rot(Y, .3 * look(i - 1, N, g)), below('spine_02')); p.fk(); face(p, (np.sin(look(i, N, g)), .0, np.cos(look(i, N, g))), 0, .85)
        breathe(P, hz, 2.8, 1.2); P[0].round = True; port(P, d, at, late=0, bob=0); globals()[n] = P; put(n, P, hz, True)
    for n in 'ABCD': P = LowB if n in 'BD' else LowA; put('Rise' + n, lift(P[0], P[0].grip, AIMS[n]['still'], .55, .16), .55)
def lift(A, grip, E, dur, bow):
    """from the carried rifle to the shoulder; the hands slide from one hold into the other"""
    F = []; q = AIMING['R']; H = lambda m, t: (lambda m, t: np.stack([m, t, np.cross(m, t)], 1))(nrm(np.array(m)), nrm(np.array(t) - nrm(np.array(m)) * (np.array(t) @ nrm(np.array(m)))))
    for t in T(0, dur, 24):
        u = t / dur; p = blend(A, E, sm(0, .8, u)); r = sm(.0, 1, u); p.rifle = np.c_[mix(A.rifle[:, :3], E.rifle[:, :3], r), A.rifle[:, 3] * (1 - r) + E.rifle[:, 3] * r + np.array([0, .02, .03]) * np.sin(u * np.pi)]; p.turn(rot(X, bow * np.sin(u * np.pi)), below('spine_01')); floor([p])
        if A.at('foot_l')[1] < .1 < A.at('foot_r')[1] - .05: s = np.clip((u - .08) / .68, 0, 1); w_ = np.sin(np.pi * s); toe = p.on('ball_r', (-.1, 0, .2))[1]; leg(p, '_r', p.at('foot_r') + np.array([0, max(0, -.02 + .095 * w_ - toe) * min(1, 3 * w_), 0]))   # up from his knee: the boot behind him is lifted over the stones, not dragged
        g, w, gl, wl = grip; K = mix(H(gl['m'], gl['t']), H(LEFT['m'], LEFT['t']), r); G = mix(H(g['m'], g['t']), H(q['m'], q['t']), r)
        F.append(hold(p, L=dict(m=K[:, 0], t=K[:, 1], at=(.010, .000, gl['at'][2] * (1 - r) + .27 * r)), R=dict(m=G[:, 0], t=G[:, 1], at=tuple(np.array((0, -.015, 0)) * (1 - r) + np.array(q['at']) * r)), pr=tuple(np.array(w) * (1 - r) + np.array(AIMING['pr']) * r), pl=tuple(np.array(wl) * (1 - r) + np.array(AIMING['pl']) * r)))
    return F
# the bolt: up, back, forward, down. Where the right hand is on the rifle, and when
# metres: how far each fall is raised so coat and pack lie on the stones, and a little more while the pack lands (moves/sink.py)
LYING = dict(DownFront=(.075, .01), DownFrontB=(.075, .01), DownTurn=(.06, 0), DownBack=(.07, .03), DownBackB=(.07, .03))
BOLT = [(0, (0, -.015, 0)), (.22, (-.045, .02, .04)), (.34, (-.035, .05, .04)), (.5, (-.035, .052, -.06)), (.62, (-.035, .052, -.06)), (.78, (-.035, .05, .04)), (.9, (-.045, .02, .04)), (1.15, (0, -.015, 0))]
def load(name, P, d, off, dur=1.4, own=None, m=(.9, -.2, .2), pr=(-.9, -.35, -.3)):
    """he brings it down before him and works the bolt"""
    F = []; t_ = [b[0] for b in BOLT]; b_ = np.array([b[1] for b in BOLT])
    for i, t in enumerate(T(0, dur, 20)):
        p = P[i % len(P)].copy(); p.fk(); h = np.array([np.interp(t, t_, b_[:, c]) for c in range(3)]); w = sm(.0, .2, t) * (1 - sm(.95, 1.2, t)); jerk = np.exp(-((t - .48) / .06) ** 2) - np.exp(-((t - .78) / .06) ** 2)
        y = rot(Y, np.arctan2(*(p.R['spine_03'] @ Z)[[0, 2]]) if own is None else own); D = y @ nrm(np.array(d, float)); p.rifle = gun(D, y @ np.array([-.25, 1, 0]), p.at('spine_03') + y @ np.array(off) - D * .03 * jerk); p.turn(rot(Y, .05 * jerk), below('spine_03')); p.fk(); face(p, y @ np.array([-.12, -.75, 1]), .1, w * .8); F.append(hold(p, R=dict(at=h, m=(m[0], m[1] - .3 * w, m[2]), t=(0, .6 + .3 * w, .78 - .4 * w)), pr=pr))
    put(name, F, dur)
def loads(): load('LowLoad', LowA, (.35, .7, .6), (-.10, -.10, .27), own=-.25, m=(.6, -.7, .4)); load('StandLoad', [q for q in base(AIMS['C'], T(4.6, 6.4, 20))], (.5, .22, .85), (-.18, -.14, .28), m=(.6, -.7, .4))
# ---------------------------------------------------------------- hit, and falling
from scipy.spatial.transform import Rotation as Q
def supple(p, most=62):
    """no wrist goes further than a wrist can"""
    for s in '_l', '_r': r = Q.from_matrix(p.R['lowerarm' + s].T @ p.R['hand' + s]).as_rotvec(); a = np.degrees(np.linalg.norm(r)); p.R['hand' + s] = p.R['lowerarm' + s] @ Q.from_rotvec(r * min(1, (most + 12 * np.tanh(max(0, a - most) / 40)) / max(a, 1e-6))).as_matrix()
    p.fk()
def hits():
    A, C, B_ = AIMS['A']['still'], AIMS['C']['still'], AIMS['B']['still']
    from falls import FALLS
    for n, f in FALLS({**AIMS, **{k: dict(still=START[k]) for k in ('R1', 'R2')}, 'K': dict(still=LowA[0])}).items(): P = f(); [supple(p) for p in P]; up, hit = LYING.get(n, (.045, .02)); [(p.p.__iadd__([0, up * sm(.35, .8, i / 30) + hit * np.exp(-((i - 26) / 5) ** 2), 0]), p.fk()) for i, p in enumerate(P)]; keep(n, P, (len(P) - 1) / 30)
    a = .4; P = take('127_05', T(.42, 1.55, 24), False, -.3); floor(P); S = C.copy(); S.fk(); n = len(P); o = S.p - P[0].p; F = []
    for i, p in enumerate(P):   # hit: thrown back on his heels, the rifle still in one hand, then he has it again
        t = i / 24; p.p += o * [1, 0, 1]; q = blend(S, p, sm(0, .1, t) * (1 - sm(.62, 1.1, t))); q.p[[0, 2]] = S.p[[0, 2]] + np.array([-.03, -.2]) * np.sin(np.pi * min(1, t / 1.1)) ** 2; q.fk(); H = q.R['spine_03'] @ S.R['spine_03'].T; z = np.exp(-((t - .35) / .22) ** 2); D = H @ S.rifle[:, 2]; D = nrm(D * (1 - .6 * z) + np.array([.45, .35, .5]) * z); q.rifle = gun(D, Y, q.at('spine_03') + H @ (S.rifle[:, 3] - S.at('spine_03')) + np.array([-.10, -.08, .05]) * z); F.append(q)
    [face(q, q.R['spine_03'] @ np.array([.1, .28, 1.]), .1, .85 * np.exp(-((i / 24 - .3) / .3) ** 2)) for i, q in enumerate(F)]
    floor(F); [hold(q, R=dict(m=(.55, .25, .8), t=(-.1, .9, -.1), at=(0, -.03, -.08))) for i, q in enumerate(F)]; put('HitBack', F, (n - 1) / 24, smooth=1)
    P = take('22_12', T(.35, 1.25, 24), True, -.2); onspot(P); floor(P); S = A.copy(); S.fk(); F = []
    for i, p in enumerate(P):   # hit in the arm: he folds over it and comes up again
        t = i / 24; q = blend(S, p, .8 * sm(0, .12, t) * (1 - sm(.5, .88, t))); z = np.exp(-((t - .22) / .17) ** 2); q.turn(rot(X, .5 * z) @ rot(Y, -.35 * z), below('spine_01')); q.p[1] -= .1 * z; floor([q]); H = q.R['spine_03'] @ S.R['spine_03'].T; D = nrm(H @ S.rifle[:, 2] + np.array([.2, -.35, 0]) * z); q.rifle = gun(D, Y, q.at('spine_03') + H @ (S.rifle[:, 3] - S.at('spine_03')) + np.array([.02, -.1, 0]) * z); F.append(hold(q))
    put('HitFold', F, (len(P) - 1) / 24, smooth=1)
    F = []; S = LowA[0].copy(); S.fk()
    for i in range(22):   # hit on his knee: his chest is knocked round and down, and he has it up again
        t = i / 24; q = LowA[i].copy(); q.fk(); z = sm(0, .09, t) * (1 - sm(.3, .85, t)); q.turn(rot(X, .38 * z) @ rot(Y, -.42 * z), below('spine_01')); q.fk(); face(q, q.R['spine_03'] @ np.array([.1, .15, 1.]), .15, .8 * z); H = q.R['spine_03'] @ LowA[i].R['spine_03'].T; q.rifle = np.c_[H @ LowA[i].rifle[:, :3], q.at('spine_03') + H @ (LowA[i].rifle[:, 3] - LowA[i].at('spine_03'))]; g, w, gl, wl = LowA[0].grip; F.append(hold(q, L=gl, R=g, pr=tuple(H @ np.array(w)), pl=tuple(H @ np.array(wl))))
    put('LowHit', F, 21 / 24, smooth=1)
def throws():
    P = take('113_24', T(2.2, 3.4, 24), False, -.25); floor(P)
    for i, p in enumerate(P):
        t = i / 24; back, go = np.exp(-((t - .42) / .16) ** 2), np.exp(-((t - .78) / .16) ** 2); p.turn(rot(Y, -.55 * back + .45 * go) @ rot(X, -.22 * back + .3 * go), below('spine_01')); p.turn(rot(X, -.5 * back), ['upperarm_r', 'lowerarm_r', 'hand_r']); p.fk(); face(p, (0, .05, 1), 0, .8); floor([p])
        y = rot(Y, np.arctan2(*(p.R['spine_03'] @ Z)[[0, 2]])); D = y @ nrm(np.array([.42, .88, .2])); p.rifle = gun(D, y @ np.array([-.3, 0, -1.]), p.at('upperarm_l') + y @ np.array([.12, -.40, .20]) - D * .12); hold(p, right=0, L=dict(at=(0, .0, .12), m=(.1, -1, -.5), t=(0, .1, 1)), pl=(.8, -.6, -.4))
    put('Throw', P, 1.2)
def stab():
    """the rifle drawn back at the hip, then driven forward with the whole body behind it; it lands at half a second"""
    b = base(AIMS['C'], [5.])[0]; F = []
    for t in T(0, .95, 24):
        p = b.copy(); p.fk(); back = sm(0, .32, t) * (1 - sm(.36, .5, t)); go = sm(.34, .5, t) * (1 - .75 * sm(.58, .95, t)); f = p.at('foot_l').copy(), p.at('foot_r').copy()
        p.p += [0, -.05 * back - .13 * go, -.13 * back + .28 * go]; p.fk(); leg(p, '_l', f[0] + [0, .07 * np.sin(np.pi * sm(.3, .52, t)), .3 * sm(.3, .52, t) * (1 - sm(.7, .95, t))]); leg(p, '_r', f[1]); p.turn(rot(Y, -.35 * back + .5 * go) @ rot(X, .3 * go), below('spine_01')); floor([p]); face(p, (0, -.05, 1), 0, .9)
        c = p.at('spine_03'); p.rifle = gun((.05, .12 * back - .02, 1), Y, c + np.array([-.27, -.27 + .1 * go, .1 - .17 * back + .33 * go])); F.append(hold(p, R=dict(m=(.6, -.7, .4), t=(-.1, .9, -.1), at=(0, -.03, -.08)), pr=(-.8, .1, -.8)))
    put('Stab', F, .95)
def idles():
    """three men who wait: one with the rifle across his chest, one with it on his shoulder, one who leans on it. The weight goes from one leg to the other as it did in the recordings"""
    def look(u, *k): return sum(a * (sm(t, t + .07, u) - sm(e, e + .09, u)) for t, e, a in k)
    for n, k, a, b, mir, back, looks in ('IdleA', '40_10', 39.2, 42.4, True, 1, ((.1, .34, .7), (.6, .82, -.5))), ('IdleB', '40_10', 39.2, 42.4, False, 1, ((.2, .42, -.8), (.7, .84, .4))), ('IdleC', '111_28', 4.8, 8., False, 2, ((.15, .3, .5), (.5, .8, -.75))):
        N = 72; P = take(k, swayed(a, b, N), mir); floor(P); F = [P[0].at('foot' + s).copy() for s in ('_l', '_r')]; W = {q: P[0].R[q].copy() for q in ('foot_l', 'foot_r', 'ball_l', 'ball_r')}
        for p in P:   # his boots stay where they are, his knees a little soft
            p.p[1] -= .022 if n != 'IdleC' else .008; p.fk()
            for s, f in zip(('_l', '_r'), F): p.R['foot' + s] = W['foot' + s].copy(); p.R['ball' + s] = W['ball' + s].copy(); p.fk(); leg(p, s, [f[0], max(f[1], .071), f[2]], pole=p.R['foot' + s] @ Z)
        for i, p in enumerate(P): u = i / N; w = look(u, *looks); p.turn(rot(Y, .16 * look(u - .02, *looks)), below('spine_02')); p.fk(); face(p, (np.sin(w), .03 - .1 * look(u, (.42, .55, 1)), np.cos(w)), .05 * w, .9)
        breathe(P, 9, 3.4); P[0].round = True; globals()[n] = P
        if n == 'IdleA': port(P, (.64, .76, .04), (-.16, 1.17, .2), late=0, bob=0, left=.29)
        else:
            for p in P:
                f = np.cross(p.R['spine_03'] @ X, Y); y = rot(Y, np.arctan2(f[0], f[2]))
                if n == 'IdleB': D = y @ nrm(np.array([-.2, .9, -.42])); p.rifle = gun(D, y @ np.array([0, .4, 1.]), p.at('upperarm_r') + y @ np.array([-.01, .085, .0]) - D * .42)
                else: at = p.at('foot_r') * [1, 0, 1] + np.array([.05, .37, .27]); D = nrm(p.at('spine_03') * [1, 0, 1] + y @ np.array([-.03, 0, .27]) + np.array([0, 1.22, 0]) - (at - [0, .36, 0])); p.rifle = gun(D, y @ np.array([0, 0, 1.]), at)
            if n == 'IdleB':
                R, pr = ease(P, 0, (-.7, -.5, -.6), at=(0, -.03, -.12)); print(R)
                for p in P: hold(p, R=R, pr=pr, left=0)
            else:
                R, pr = ease(P, 0, (-.7, -.5, -.6), at=(0, .0, .60)); L, pl = ease(P, 0, (.7, -.5, -.6), '_l', (0, .0, .70))
                for p in P: hold(p, R=R, L=L, pr=pr, pl=pl)
        P[-1] = P[0].copy(); put(n, P, 9, True, smooth=1)
    for n in 'ABCD': put('Raise' + n, lift(IdleA[0], IdleA[0].grip, AIMS[n]['still'], .6, .05), .6)
def hat():
    """the hat alone, its brim at the very middle of things: the game throws it"""
    r = np.zeros((1, 25, 3, 4)); r[..., :3] = np.eye(3); r[..., 3] = -np.array([0, 1.685, -.02]); CL['Hat'] = dict(at=sum(map(len, ROWS)), n=1, dur=1., loop=False, stride=0.); ROWS.append(r)
if __name__ == '__main__':
    aims(); runs(); lows(); loads(); hits(); throws(); stab(); idles(); hat()
    h = json.dumps(dict(rows=sum(map(len, ROWS)), clips=CL)).encode(); h += b' ' * (-len(h) % 4); a = np.concatenate(ROWS); print(a.shape, a.nbytes // 4 >> 10, 'KB'); open(sys.argv[1], 'wb').write(struct.pack('<I', len(h)) + h + a.astype('<f2').tobytes())
