#!/usr/bin/env python3
"""tribe_combat.glb: the fight clips, CMU motion capture retargeted onto the shared UE-named skeleton, in place.
   python3 kit/build.py CMU_DIR SKELETON.glb BODY_PLAIN.glb AXE_PLAIN.glb GRIP.json OUT.glb     (BODY_PLAIN = an uncompressed player body, for floor contact)
Timing follows src/fight/fight.ts: Chop lands at 0.14 s of 0.38 s, dodges cover 0.28 s, Throw lets go at 0.90 s."""
import sys, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *; from hand import *; from body import Body; import keys as K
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
LEGS = [n + s for n in ('thigh_', 'calf_', 'foot_', 'ball_') for s in 'lr']; ARMS = [n + s for n in ('clavicle_', 'upperarm_', 'lowerarm_', 'hand_') for s in 'lr']
R0 = K.build(sk, K.tracks({}), 0)
CL, META = {}, {}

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
    KU = K.play(sk, K.kneel_up(), 1.5)[1]; PS = [lerp(p, q, ss(.30, .52, t)) for t, p, q in zip(T, PS, KU)]; GR = [Pose(sk, p.q, p.t) for p in PS]; ground(GR)
    for t, p, q in zip(T, PS, GR):      # sitting: rests on the ground; on his feet: as keyed
        h = p.p('pelvis'); p.pelvis(h + [0, (q.p('pelvis')[1] - h[1]) * (1 - ss(.42, .60, t)), 0])
    fl = np.array([.50, .11, -.20])      # left hand: pushes up off the ground, then off his front knee, then back on guard
    for t, p in zip(T, PS):
        w = ss(.12, .34, t) * (1 - ss(.92, 1.10, t))
        if w < .001: continue
        kn = p.p('calf_l') + [.02, .13, -.16]; tg = fl * (1 - ss(.58, .80, t)) + kn * ss(.58, .80, t) + [0, .10 * np.sin(np.pi * ss(.58, .80, t)), 0]; H = Pose(sk, p.q, p.t)
        H.ik('upperarm_l', 'lowerarm_l', 'hand_l', tg, [.8, .1, -.7], keep=False).square('upperarm_l', 'lowerarm_l', 'hand_l'); aim_hand(H, 'l', [.3, -.35, .9], [0, -1, -.2]); q = lerp(p, H, w, [n for n in ARMS if n.endswith('_l')]); p.q[:] = q.q; p.t[:] = q.t; p.up()
    return T, PS
def lying_yaw(tk, f):
    v = tk.P[f, tk.n['LeftFoot']] + tk.P[f, tk.n['RightFoot']] - 2 * tk.P[f, tk.n['Hips']]; return np.degrees(-np.arctan2(v[0], v[2]))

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

HAND = ('none', 'keyed by hand on the skeleton, no motion capture')
SRC = {**{k: HAND for k in ('Chop', 'Dodge_L', 'Dodge_R', 'Dodge_F', 'Dodge_B', 'HitReact', 'Throw', 'Stagger', 'Ready', 'Idle')}, 'Fall': ('90_18', 'rug-pull fall, frames 82-215'),
       'GetUp': ('111_07', 'get up from floor, frames 905-1760, the long sit in the middle cut'), 'Run': ('09_02', 'run, one stride cycle; arms keyed'), 'Sprint': ('127_08', 'run, one stride cycle; arms keyed')}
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
    """arms swing from the shoulder against the legs, elbows near a right angle, shoulders down (the takes' own arms ride high in front of the chest)"""
    u = np.tanh((p.p('foot_l') - p.p('foot_r'))[2] / .40); F = p.g('spine_03') @ sk.G0[sk.ix['spine_03']].T; F = Rot.from_rotvec(Rot.from_matrix(F).as_rotvec() * [.5, 1, .5]).as_matrix()
    for s, sg, v in (('r', -1, u), ('l', 1, -u)):          # v = +1: this arm is forward
        a = np.radians(-14 + 34 * amp * v); e = a + np.radians(78 + 6 * v); out = np.radians(13 - 5 * v)
        p.set_g('clavicle_' + s, F @ Rot.from_rotvec([0, 0, sg * np.radians(-8)]).as_matrix() @ sk.G0[sk.ix['clavicle_' + s]])
        ua = np.array([sg * np.sin(out), -np.cos(out) * np.cos(a), np.cos(out) * np.sin(a)]); fa = np.array([-sg * (.10 + .14 * v), -np.cos(e), np.sin(e)]); fa /= np.linalg.norm(fa)
        p.ik('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, p.p('upperarm_' + s) + F @ (ua * .24 + fa * .249), F @ ua, keep=False).square('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s)
    return hands(p, nr=[.95, -.25, -.1])
def tidy(item):
    k, (T, PS) = item
    if k in KEYED: return clear([hinge(p) for p in PS], passes=4, tol=.014)
    if k == 'Fall': return PS          # already done: GetUp starts from its last frame
    lp = META.get(k, {}).get('loop')
    if lp: n = len(PS) - 1; Q = finish([Pose(sk, p.q, p.t) for p in PS[:n] * 3], passes=2, sideways=True); PS = Q[n:2 * n]; PS.append(Pose(sk, PS[0].q, PS[0].t)); return PS
    return finish(PS, passes=16)
RUN = ('09_02', 6, 131, 0, 3); SPRINT = ('127_08', 2, 140, 0, -4)
KEYED = {'Chop': (K.chop, .60, None), 'HitReact': (K.hitreact, .40, None), 'Stagger': (K.stagger, 1.0, K.stagger_root), 'Throw': (K.throw, 1.30, None), 'Idle': (K.idle, 3.2, None),
         **{'Dodge_' + n: ((lambda d=d: K.dodge(d)), .46, K.dodge_root(d)) for n, d in dict(L=(1, 0), R=(-1, 0), F=(0, 1), B=(0, -1)).items()}}
def main():
    for k, (f, d, r) in KEYED.items():
        T, PS, P = K.play(sk, f(), d, r); CL[k] = T, PS
        if r: META[k] = dict(root=[[round(float(x), 3), round(float(z), 3)] for x, z in P])
    META.setdefault('Chop', {}).update(hit=.14, active=.38); META['HitReact'] = dict(peak=.08); META['Idle'] = dict(loop=True); META['Throw'] = dict(release=.90)
    for k in ('Dodge_L', 'Dodge_R', 'Dodge_F', 'Dodge_B'): META[k]['active'] = .28
    CL['Fall'] = fall(); CL['Fall'] = CL['Fall'][0], finish(CL['Fall'][1]); CL['GetUp'] = getup()
    for nm, a in (('Run', RUN), ('Sprint', SPRINT)): t, p, v = loop(*a); CL[nm] = t, p; META[nm] = dict(loop=True, speed=round(v, 2))
    for nm in ('Run', 'Sprint'):
        for p in CL[nm][1]: run_arms(p, 1.25 if nm == 'Sprint' else 1.)
    from multiprocessing import Pool
    with Pool() as pool: done = dict(zip(CL, pool.map(tidy, list(CL.items()), chunksize=1)))
    for k in CL: CL[k] = CL[k][0], done[k]
    lie = CL['Fall'][1][-1]; CL['Fall'] = CL['Fall'][0], [lerp(R0, p, ss(-.03, .08, t)) for t, p in zip(*CL['Fall'])]; CL['Fall'][1][0] = R0          # clips chain without a pop
    from scipy.ndimage import gaussian_filter1d
    for n in ARMS + ['thigh_r', 'foot_r']:      # get-up: the hand changes from ground to knee to guard without a snap
        i = sk.ix[n]; q = np.array([p.q[i] for p in CL['GetUp'][1]]); q[1:] *= np.sign(np.cumprod(np.sign((q[1:] * q[:-1]).sum(1))))[:, None]; m = gaussian_filter1d(q, 2.6 if n in ARMS else 1.5, axis=0, mode='nearest'); m /= np.linalg.norm(m, axis=1, keepdims=True)
        for f, (p, v) in enumerate(zip(CL['GetUp'][1], m)):
            w = 1 if n in ARMS else ss(.38, .44, f / FPS) * (1 - ss(.56, .62, f / FPS)); v = p.q[i] * (1 - w) + v * w * np.sign(p.q[i] @ v); p.q[i] = v / np.linalg.norm(v)
    for p in CL['GetUp'][1]: p.up()
    CL['GetUp'] = CL['GetUp'][0], [lerp(lerp(lie, p, ss(0, .16, t)), R0, ss(1.3, 1.5, t)) for t, p in zip(*CL['GetUp'])]
    for k in KEYED: T, PS = CL[k]; CL[k] = T, [lerp(lerp(p, R0, 1 - ss(0, .05, t), ARMS), R0, ss(T[-1] - .08, T[-1], t), ARMS) for t, p in zip(T, PS)]      # every move starts and ends in the same stance
    CL['Ready'] = (times(.1), [R0] * 7)
    nof = [b for b in sk.name if not b.startswith(FING + ('thumb',))]
    write_glb(OUT, SKEL, {k: (t, p, nof) for k, (t, p) in CL.items()})
    json.dump({k: dict(duration=round(float(t[-1]), 3), frames=len(t), fps=FPS, source=SRC[k][0], take=SRC[k][1], licence='our own work' if SRC[k][0] == 'none' else CMU_LICENCE, **META.get(k, {})) for k, (t, _) in CL.items() if k in SRC}, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1); return CL
if __name__ == '__main__':
    main(); print('clips', {k: round(float(t[-1]), 3) for k, (t, _) in CL.items()})
