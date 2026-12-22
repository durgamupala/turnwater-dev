#!/usr/bin/env python3
"""tribe_combat.glb: the fight clips, CMU motion capture retargeted onto the shared UE-named skeleton, in place.
   python3 kit/build.py CMU_DIR SKELETON.glb BODY_PLAIN.glb AXE_PLAIN.glb GRIP.json OUT.glb     (BODY_PLAIN = an uncompressed player body, for floor contact)
Timing follows src/fight/fight.ts: Chop lands at 0.14 s of 0.38 s, dodges cover 0.28 s, Throw lets go at 0.90 s."""
import sys, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *; from hand import *; from body import Body
CMU, SKEL, BODY, AXE, GRIP, OUT = sys.argv[1:7]; FPS = 60; sk = Skel(SKEL); X, Y_, Z = np.eye(3)
_t = {}
def take(c):
    if c not in _t: _t[c] = Take(f'{CMU}/{c}.bvh', sk)
    return _t[c]
ss = lambda a, b, t: (lambda u: u * u * (3 - 2 * u))(np.clip((t - a) / (b - a), 0, 1))
def bump(t, up, down): return ss(0, up, t) * (1 - ss(up, down, t))
class Warp:
    """output time -> source frame through (time, frame) knots, smooth and never running backwards"""
    def __init__(s, *kn):
        from scipy.interpolate import PchipInterpolator
        s.f = PchipInterpolator(*zip(*kn))
    def __call__(s, t): return float(s.f(t))
def times(d): return np.arange(int(round(d * FPS)) + 1) / FPS

# ---- body mesh, for ground contact and arms kept out of the body
mesh = Body(BODY, AXE, GRIP)

def ground(PS, pin=True, win=5):
    """shift the pelvis up or down so the body touches the ground: never below it; pin=True also pulls hovering frames down"""
    d = np.array([-mesh.low(p) for p in PS]); need = d.copy()
    if not pin: d = np.maximum(d, 0)
    k = np.hanning(win + 2)[1:-1]; k /= k.sum(); s = np.convolve(np.pad(d, win // 2, mode='edge'), k, 'valid'); s = np.maximum(s, need) if pin else np.maximum(s, np.maximum(need, 0))
    for p, h in zip(PS, s): p.pelvis(p.p('pelvis') + [0, h, 0])
    return PS

def clear(PS, passes=8, tol=.004, margin=.008, sideways=False):
    """swing an arm out at the shoulder wherever its hand, forearm or the stone goes into the body; the nudge is spread over neighbouring frames"""
    n = len(PS); K = np.array([.25, .6, .9, 1, .9, .6, .25])
    for _ in range(passes):
        V = {'l': np.zeros((n, 3)), 'r': np.zeros((n, 3))}
        for f, p in enumerate(PS):
            for part, (d, o, c) in mesh.hits(p).items():
                if d <= tol: continue
                sd = 'l' if part == 'l' else 'r'; arm = c / np.array([mesh.kp, mesh.kp, mesh.kp]) - p.p('upperarm_' + sd); o = o - o @ arm / (arm @ arm) * arm; nn = np.linalg.norm(o)
                o = o / nn if nn > .2 and not sideways else np.array([1. if sd == 'l' else -1., 0, 0]); v = np.cross(arm, o); v = v / np.linalg.norm(v) * min(.30, (d + margin) / max(.2, np.linalg.norm(arm)))
                if np.linalg.norm(v) > np.linalg.norm(V[sd][f]): V[sd][f] = v
        if not any(np.abs(v).any() for v in V.values()): break
        for sd, v in V.items():
            if not v.any(): continue
            m = np.linalg.norm(v, axis=1); spread = np.zeros_like(v)
            for f in range(n):
                w = [(K[k + 3] * m[f + k], f + k) for k in range(-3, 4) if 0 <= f + k < n]; b = max(w); tot = sum(x for x, _ in w)
                if b[0] > 0: d = sum(x * v[i] / max(m[i], 1e-9) for x, i in w) / tot; spread[f] = d * b[0]
            for p, r in zip(PS, spread):
                if r.any(): p.rot('upperarm_' + sd, Rot.from_rotvec(r))
    return PS
def flat(p, s, w):
    """lay a planted foot flat, keeping where it points"""
    d = p.p('ball_' + s) - p.p('foot_' + s); d0 = sk.P0[sk.ix['ball_' + s]] - sk.P0[sk.ix['foot_' + s]]; y = np.arctan2(d[0], d[2]) - np.arctan2(d0[0], d0[2])
    G = Rot.from_euler('y', y).as_matrix() @ sk.G0[sk.ix['foot_' + s]]; p.rot('foot_' + s, Rot.from_matrix(G @ p.g('foot_' + s).T), w); i = sk.ix['ball_' + s]
    p.q[i] = Slerp([0, 1], Rot.from_quat([p.q[i], sk.q[i]]))(w).as_quat(); return p.up()
FOOT_H = sk.P0[sk.ix['foot_l'], 1]
def plant(p, s, xz, w):
    """foot s flat on the ground at xz, by weight w"""
    flat(p, s, w); t = p.p('foot_' + s) * (1 - w) + np.array([xz[0], FOOT_H, xz[1]]) * w; return p.ik('thigh_' + s, 'calf_' + s, 'foot_' + s, t)

def facing_yaw(tk, f0, f1, b='RightHand'):
    """yaw that makes the hand's travel between two frames point along +Z (the way the player faces)"""
    v = tk.P[f1, tk.n[b]] - tk.P[f0, tk.n[b]]; return np.degrees(-np.arctan2(v[0], v[2]))
READY = take('77_18'); RY = READY.yaw_at(640)
def hands(p, fr=None, nr=None, w=1.):
    """default hands: right palm in and down so the stone's tip leads forward, left hand follows its forearm"""
    e = p.p('hand_r') - p.p('lowerarm_r'); aim_hand(p, 'r', e if fr is None else fr, np.array([.55, -.8, -.1]) if nr is None else nr, w)
    e = p.p('hand_l') - p.p('lowerarm_l'); aim_hand(p, 'l', e, np.array([-.75, -.5, -.35]), w * .8); return p
def look(p, d=(0, -.04, 1), w=.8):
    """turn the head (shared with the neck) so the face points along d"""
    d = np.asarray(d, float); d /= np.linalg.norm(d); chest = p.g('spine_03') @ sk.G0[sk.ix['spine_03']].T @ Z; r = between(chest, d).as_rotvec(); a = np.linalg.norm(r)
    if a > np.radians(48): d = Rot.from_rotvec(r * np.radians(48) / a).apply(chest)       # a neck only turns so far
    fwd = p.g('Head') @ sk.G0[sk.ix['Head']].T @ Z; r = between(fwd, d); p.rot('neck_01', r, w * .4)
    fwd = p.g('Head') @ sk.G0[sk.ix['Head']].T @ Z; return p.rot('Head', between(fwd, d), w)
def ready(t=0.):
    p = READY.pose(640 + t * 40, RY); h = p.p('pelvis'); p.pelvis([0, h[1], 0])
    F = {s: p.p('foot_' + s).copy() for s in 'lr'}; p.pelvis([0, h[1], .0])
    # weapon hand up in front of the hip, off hand guarding
    p.ik('upperarm_r', 'lowerarm_r', 'hand_r', p.p('spine_02') + [-.30, -.06, .30], [-.6, -.8, -.5]); p.ik('upperarm_l', 'lowerarm_l', 'hand_l', p.p('spine_03') + [.26, -.10, .34], [.7, -.8, -.3])
    look(p, w=.9); return hands(p)
LEGS = [n + s for n in ('thigh_', 'calf_', 'foot_', 'ball_') for s in 'lr']; ARMS = [n + s for n in ('clavicle_', 'upperarm_', 'lowerarm_', 'hand_') for s in 'lr']
R0 = clear(ground([ready()]))[0]
CL, META = {}, {}

def swing_hand(p, t, hit, cock=0., w=1.):
    """the palm leads the swing: overhead it faces forward, level it faces down, across the body it stays down; cock = wrist bend, back < 0 < through"""
    e = p.p('hand_r') - p.p('lowerarm_r'); e /= np.linalg.norm(e); k = ss(hit, hit + .12, t) * np.pi / 2; side = X * np.cos(k) - Z * np.sin(k)
    n = np.cross(side, e); n /= np.linalg.norm(n); ax = np.cross(e, n); return aim_hand(p, 'r', Rot.from_rotvec(ax / np.linalg.norm(ax) * np.radians(cock)).apply(e), n, w) if w > 0 else p
def chop():
    tk = take('124_01'); yaw = tk.yaw_at(120) - 90; w = Warp((0, 415), (.05, 427), (.14, 449), (.20, 461), (.38, 474), (.60, 486)); T = times(.60); PS = []
    ref = tk.pose(449, yaw).p('pelvis').copy(); foot = None
    for t in T:
        f = w(t); p = tk.pose(f, yaw); h = p.p('pelvis') - ref; p.pelvis([0, p.p('pelvis')[1], np.clip(h[2] * .45, -.22, .10)])
        PS.append(p)
    PS = [lerp(p, R0, .55 * ss(.15, .30, t), LEGS) for t, p in zip(T, PS)]     # the pitcher's back leg flies up; a fighter keeps it low
    ground(PS); hit = PS[int(round(.14 * FPS))]; L = hit.p('foot_l').copy()
    for t, p in zip(T, PS):
        # the lead foot lands at 0.08 s and then stays put; it is drawn back into the stance after the blow
        plant(p, 'l', L[[0, 2]], ss(.02, .09, t))
        # wrist: cocked back overhead, snapped through at the hit; the palm leads, so the stone's tip bites forward and down
        swing_hand(p, t, .14, np.interp(t, [0, .08, .14, .2, .38], [-18, -20, 14, 16, 5]))
        look(p, (0, -.12, 1), .75)
    return T, PS
def back_to_ready(T, PS, a, b, bones=None): return [lerp(p, R0, ss(a, b, t), bones) for t, p in zip(T, PS)]

def dodge(side):
    tk = take('83_13'); yaw = tk.yaw_at(60); w = Warp((0, 150), (.07, 178), (.17, 212), (.28, 246), (.46, 285)); T = times(.46); PS = []
    for t in T:
        p = tk.pose(w(t), yaw); k = ss(0, .10, t) * (1 - ss(.30, .46, t)); p.pelvis([0, p.p('pelvis')[1] - .10 * k, 0])
        # slip: the trunk whips over the push and tucks, so the head leaves the line of the blow first
        p.turn('spine_01', Z, 13 * k); p.turn('spine_02', X, 9 * k); p.turn('spine_03', Z, 9 * k)
        p.ik('upperarm_r', 'lowerarm_r', 'hand_r', p.p('spine_03') + [-.34, -.20 + .06 * k, .24 + .06 * k], [-.7, -.7, -.5]); p.ik('upperarm_l', 'lowerarm_l', 'hand_l', p.p('spine_03') + [.22 + .16 * k, -.06, .30 - .05 * k], [.8, -.7, -.3])
        look(p, (0, -.05, 1), .85); PS.append(p)
    if side == 'l': PS = [mirror(p) for p in PS]
    PS = [hands(p) for p in PS]; PS = [lerp(p, R0, ss(.30, .46, t)) for t, p in zip(T, PS)]; return T, ground(PS)

def hitreact():
    T = times(.50); PS = []
    for t in T:
        p = lerp(R0, ready(t), .5); F = {s: p.p('foot_' + s).copy() for s in 'lr'}; h = p.p('pelvis').copy()
        k = bump(t, .07, .50); lag = bump(t - .025, .08, .46); wob = np.exp(-7 * t) * np.sin(t * 26)      # blow lands on the first frame, body peaks 0.07 s in
        p.pelvis(h + [.02 * k, -.07 * k, -.13 * k]); p.turn('pelvis', Y_, -9 * k); p.turn('spine_01', X, -9 * k); p.turn('spine_02', X, -14 * k); p.turn('spine_03', X, -11 * k); p.turn('spine_02', Y_, -16 * k); p.turn('spine_03', Z, -5 * k)
        p.turn('neck_01', X, 16 * k - 12 * lag); p.turn('Head', X, 12 * k - 20 * lag + 4 * wob); p.turn('Head', Y_, 12 * lag)
        c = p.p('spine_03'); hr, hl = p.p('hand_r').copy(), p.p('hand_l').copy()
        p.ik('upperarm_r', 'lowerarm_r', 'hand_r', hr + np.array([-.16, .02, .06]) * lag, [-.8, -.6, -.4]); p.ik('upperarm_l', 'lowerarm_l', 'hand_l', hl + np.array([.24, .05, .02]) * lag, [.8, -.6, -.3])
        # back foot catches the weight: one short step back, then in again
        st = ss(.03, .15, t) * (1 - ss(.30, .48, t)); lift = .05 * (np.sin(np.pi * np.clip((t - .03) / .12, 0, 1)) + np.sin(np.pi * np.clip((t - .30) / .18, 0, 1)))
        back = 'r' if F['r'][2] < F['l'][2] else 'l'
        for s in 'lr': p.ik('thigh_' + s, 'calf_' + s, 'foot_' + s, F[s] + (np.array([0, lift, -.20 * st]) if s == back else 0))
        PS.append(hands(p))
    return T, ground(PS, pin=False)

def fall():
    tk = take('90_18'); yaw = tk.yaw_at(20); w = Warp((0, 82), (.10, 92), (.45, 129), (.60, 147), (.85, 185), (1.2, 215)); T = times(1.2); PS = []
    o = tk.pose(82, yaw).p('pelvis')
    for t in T:
        p = tk.pose(w(t), yaw); h = p.p('pelvis') - o; p.pelvis([0, p.p('pelvis')[1], h[2]]); k = bump(t, .08, .40)
        p.turn('spine_02', X, -12 * k); p.turn('spine_03', Y_, -14 * k); p.turn('neck_01', X, -10 * k)
        fl = ss(.02, .14, t) * (1 - ss(.42, .62, t)); c = p.p('spine_03')            # arms thrown wide, grabbing for balance
        for s, sg in (('r', -1), ('l', 1)):
            tg = c + p.g('spine_03') @ sk.G0[sk.ix['spine_03']].T @ np.array([sg * .52, .02 + .10 * (s == 'l'), .20]); p.ik('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, p.p('hand_' + s) * (1 - fl) + tg * fl, None if fl < .5 else [sg * .3, -.9, -.3])
        PS.append(p)
    PS = [lerp(R0, p, ss(-.02, .14, t)) for t, p in zip(T, PS)]
    ground(PS)
    L = Pose(sk, PS[-1].q, PS[-1].t)            # where he ends: arms on the ground either side, right palm up with the stone in it
    for s, sg, dz in (('r', -1, .10), ('l', 1, -.06)):
        tg = L.p('upperarm_' + s) + [sg * .455, 0, dz]; tg[1] = .10; L.ik('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, tg, [0, .15, -1.], keep=False).square('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s)
        aim_hand(L, s, L.p('hand_' + s) - L.p('lowerarm_' + s), [0, 1 if s == 'r' else .6, .2])
    PS = [lerp(p, L, ss(.45, .86, t), ARMS) for t, p in zip(T, PS)]
    return T, PS

def getup():
    tk = take('111_07'); y1 = tk.yaw_at(1741); lie = CL['Fall'][1][-1]; T = times(1.5); PS = []; hz0 = lie.p('pelvis')[2]
    y0 = lying_yaw(tk, 905)
    w = Warp((0, 905), (.22, 990), (.45, 1090), (.62, 1150)); w2 = Warp((.45, 1560), (.80, 1615), (1.15, 1690), (1.5, 1760))
    for t in T:
        u = ss(.30, .85, t); yaw = y0 + ((y1 - y0 + 180) % 360 - 180) * u
        a = tk.pose(w(min(t, .62)), yaw); b = tk.pose(w2(max(t, .45)), yaw); p = lerp(a, b, ss(.42, .66, t)); h = p.p('pelvis'); p.pelvis([0, h[1], hz0 * (1 - ss(.2, 1.1, t))]); PS.append(p)
    PS = [lerp(lie, p, ss(0, .22, t)) for t, p in zip(T, PS)]; PS = [lerp(p, R0, ss(1.12, 1.5, t)) for t, p in zip(T, PS)]; ground(PS)
    i = int(.42 * FPS); H = Pose(sk, PS[i].q, PS[i].t); h = H.p('pelvis'); tg = np.array([h[0] + .50, .13, h[2] - .26])      # he pushes himself up off his left hand
    H.ik('upperarm_l', 'lowerarm_l', 'hand_l', tg, [.5, .1, -1.], keep=False).square('upperarm_l', 'lowerarm_l', 'hand_l'); aim_hand(H, 'l', [.5, -.2, -.6], [0, -1, 0])
    PS = [lerp(p, H, ss(.10, .30, t) * (1 - ss(.45, .72, t)), [b for b in ARMS if b.endswith('_l')]) for t, p in zip(T, PS)]
    return T, PS
def lying_yaw(tk, f):
    v = tk.P[f, tk.n['LeftFoot']] + tk.P[f, tk.n['RightFoot']] - 2 * tk.P[f, tk.n['Hips']]; return np.degrees(-np.arctan2(v[0], v[2]))

def throw():
    tk = take('124_02'); yaw = take('124_02').yaw_at(800) - 90; w = Warp((0, 912), (.35, 965), (.62, 1012), (.80, 1046), (.90, 1066), (1.0, 1084), (1.4, 1112)); T = times(1.4); PS = []; o = tk.pose(1066, yaw).p('pelvis').copy()
    for t in T:
        p = tk.pose(w(t), yaw); h = p.p('pelvis') - o; p.pelvis([0, p.p('pelvis')[1], np.clip(h[2] * .4, -.3, .12)]); PS.append(p)
    PS = [lerp(p, R0, .55 * ss(.92, 1.1, t), LEGS) for t, p in zip(T, PS)]; ground(PS); L = PS[int(round(.9 * FPS))].p('foot_l').copy(); S = PS[int(round(.55 * FPS))].p('foot_r')[[0, 2]].copy()
    for t, p in zip(T, PS): plant(p, 'l', L[[0, 2]], ss(.74, .84, t)); plant(p, 'r', S, ss(.20, .30, t) * (1 - ss(.72, .84, t))); look(p, (0, -.03, 1), .3 + .45 * ss(.5, .8, t)); swing_hand(p, t, .90, np.interp(t, [0, .8, .9, 1.4], [-10, -18, 12, 0]), ss(.58, .74, t))
    PS = [lerp(R0, p, ss(0, .22, t)) for t, p in zip(T, PS)]; return T, [lerp(p, R0, ss(1.08, 1.4, t)) for t, p in zip(T, PS)]

def stagger():
    tk = take('104_13'); yaw = tk.yaw_at(10); w = Warp((0, 62), (1.3, 232)); T = times(1.3); PS = []
    for t in T:
        p = tk.pose(w(t), yaw); p.pelvis([0, p.p('pelvis')[1], 0]); look(p, (0, -.35, 1), .4); PS.append(lerp(p, R0, .35, ARMS))
    PS = [lerp(R0, p, ss(0, .16, t) * (1 - ss(1.0, 1.3, t))) for t, p in zip(T, PS)]; return T, ground(PS)

def loop(c, a, b, yf, lean=0., arms=None):
    """one stride cycle: the best matching pair of frames, the seam blended over the last quarter; returns its own ground speed"""
    tk = take(c); best = None; yaw = None
    F = lambda f: np.concatenate([(tk.P[f, tk.n[n]] - tk.P[f, 0]) for n in ('LeftFoot', 'RightFoot', 'LeftHand', 'RightHand', 'LeftLeg', 'RightLeg')] + [3 * (tk.P[f + 2, tk.n[n]] - tk.P[f, tk.n[n]] - tk.P[f + 2, 0] + tk.P[f, 0]) for n in ('LeftFoot', 'RightFoot')])
    for f in range(a, b):
        for n in range(60, 110):
            if f + n + 4 < min(b, tk.F): 
                e = np.linalg.norm(F(f) - F(f + n))
                if best is None or e < best[0]: best = (e, f, n)
    e, f0, n = best; v = tk.P[f0 + n, 0] - tk.P[f0, 0]; yaw = np.degrees(-np.arctan2(v[0], v[2])); dur = n / 120; N = int(round(dur * FPS)); T = np.arange(N + 1) * dur / N; PS = []
    m = min(20, f0)                       # blend into the frames just before the start, so the seam is C1
    for i in range(N + 1):
        f = f0 + n * i / N; p = tk.pose(f, yaw); u = ss(1 - m / n, 1, i / N); q = tk.pose(f - n, yaw) if f - n >= 0 else p; p = lerp(p, q, u)
        s_ = 2 * np.pi * i / N; h = p.p('pelvis'); lat = (h - tk.pose(f0, yaw).p('pelvis')); p.pelvis([0, h[1], 0]); p.turn('spine_01', X, lean); PS.append(p)
    PS[-1] = Pose(sk, PS[0].q, PS[0].t); ground(PS, pin=False, win=1)
    print('loop', c, 'frames', f0, f0 + n, 'match', round(e * tk.k, 3), 'speed', round(np.hypot(v[0], v[2]) * tk.k / dur, 2)); return T, PS, float(np.hypot(v[0], v[2]) * tk.k / dur)

SRC = {'Chop': ('124_01', 'baseball pitch, frames 415-486'), 'Dodge_R': ('83_13', 'large sidestep right, frames 150-285'), 'Dodge_L': ('83_13', 'the same take mirrored'),
       'HitReact': ('77_18', 'ready stance from the get-up take; the blow itself is keyed by hand on top')}
SRC.update({'Fall': ('90_18', 'rug-pull fall, frames 82-215'), 'GetUp': ('111_07', 'get up from floor, frames 905-1760, the long sit in the middle cut'), 'Throw': ('124_02', 'baseball pitch, frames 912-1112'),
            'Stagger': ('104_13', 'stumble walk, frames 62-232'), 'Run': ('09_02', 'run, one stride cycle'), 'Sprint': ('127_08', 'run, one stride cycle'), 'Ready': ('77_18', 'careful ready pose, frame 640')})
CMU_LICENCE = 'CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu): free for all uses including commercial products; the raw data may not be resold'
def hinge(p, lo=2.):
    """knees and elbows never go past straight (mocap marker noise does)"""
    for b in ('calf_l', 'calf_r', 'lowerarm_l', 'lowerarm_r'):
        i = sk.ix[b]; r = Rot.from_quat(p.q[i]) * Rot.from_quat(sk.q[i]).inv(); a = r.apply([0, 1, 0]); g = np.degrees(np.arctan2(a[2], a[1]))
        if -60 < g < lo: p.q[i] = (Rot.from_euler('x', lo - g, degrees=True) * Rot.from_quat(p.q[i])).as_quat()
    return p.up()
def feet_up(PS):
    """lift a foot that dips under the ground, by its own depth"""
    D = {s: np.zeros(len(PS)) for s in 'lr'}
    for f, p in enumerate(PS):
        mesh.pose(p)
        for s in 'lr': D[s][f] = max(0, -mesh.x[mesh.foot[s], 1].min())
    for s in 'lr':
        if D[s].max() < .003: continue
        d = np.maximum(np.convolve(np.pad(D[s], 2, mode='edge'), [.1, .2, .4, .2, .1], 'valid'), D[s])
        for p, h in zip(PS, d):
            if h > 0: p.ik('thigh_' + s, 'calf_' + s, 'foot_' + s, p.p('foot_' + s) + [0, h, 0])
    return PS
def finish(PS, **k):
    for p in PS:
        hinge(p)
        for b in ('ball_l', 'ball_r'): i = sk.ix[b]; p.q[i] = Slerp([0, 1], Rot.from_quat([p.q[i], sk.q[i]]))(.5).as_quat()     # marker noise makes the toes flap
        p.up()
    return clear(feet_up(PS), **k)
def run_arms(p, amp):
    """arms pump against the legs, elbows bent and clear of the ribs (the takes' own arms ride high and cross in front of the chest)"""
    u = np.tanh((p.p('foot_l') - p.p('foot_r'))[2] / .45); F = p.g('spine_03') @ sk.G0[sk.ix['spine_03']].T; F = Rot.from_rotvec(Rot.from_matrix(F).as_rotvec() * [.35, 1, 1]).as_matrix()
    for s, sg, v in (('r', -1, u), ('l', 1, -u)):
        a = np.array([sg * (.13 - .07 * v), -.27 + .09 * v, .14 + .17 * v * amp]); p.ik('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, p.p('upperarm_' + s) + F @ a, F @ np.array([sg * .55, -.45, -1.]))
    return hands(p, nr=[.75, -.6, -.1])
def tidy(item):
    k, (T, PS) = item
    if k == 'Fall': return PS          # already done: GetUp starts from its last frame
    lp = META.get(k, {}).get('loop')
    if lp: n = len(PS) - 1; Q = finish([Pose(sk, p.q, p.t) for p in PS[:n] * 3], passes=2, sideways=True); PS = Q[n:2 * n]; PS.append(Pose(sk, PS[0].q, PS[0].t)); return PS
    return finish(PS)
RUN = ('09_02', 6, 131, 0, 3); SPRINT = ('127_08', 2, 140, 0, -4)
def main():
    T, P = chop(); CL['Chop'] = T, back_to_ready(T, P, .38, .60); META['Chop'] = dict(hit=.14, active=.38)
    CL['Dodge_R'] = dodge('r'); CL['Dodge_L'] = dodge('l'); META['Dodge_R'] = META['Dodge_L'] = dict(active=.28); CL['HitReact'] = hitreact(); META['HitReact'] = dict(peak=.07)
    CL['Fall'] = fall(); CL['Fall'] = CL['Fall'][0], finish(CL['Fall'][1]); CL['GetUp'] = getup(); CL['Throw'] = throw(); CL['Stagger'] = stagger(); META['Throw'] = dict(release=.90)
    for nm, a in (('Run', RUN), ('Sprint', SPRINT)): t, p, v = loop(*a); CL[nm] = t, p; META[nm] = dict(loop=True, speed=round(v, 2))
    for nm in ('Run', 'Sprint'):
        for p in CL[nm][1]: run_arms(p, 1.25 if nm == 'Sprint' else 1.)
    from multiprocessing import Pool
    with Pool() as pool: done = dict(zip(CL, pool.map(tidy, list(CL.items()), chunksize=1)))
    for k in CL: CL[k] = CL[k][0], done[k]
    CL['Ready'] = (times(.1), [R0] * 7)
    nof = [b for b in sk.name if not b.startswith(FING + ('thumb',))]
    write_glb(OUT, SKEL, {k: (t, p, nof) for k, (t, p) in CL.items()})
    json.dump({k: dict(duration=round(float(t[-1]), 3), frames=len(t), fps=FPS, source=SRC[k][0], take=SRC[k][1], licence=CMU_LICENCE, **META.get(k, {})) for k, (t, _) in CL.items() if k in SRC}, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1); return CL
if __name__ == '__main__':
    main(); print('clips', {k: round(float(t[-1]), 3) for k, (t, _) in CL.items()})
