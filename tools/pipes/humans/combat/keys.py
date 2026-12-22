"""Hand-keyed fight moves: a few body channels, keyed over time and solved with two-bone IK, feet pinned in the world.
Body frame: +Z forward, +X the fighter's left. The root's own path is kept apart, so the clip plays in place and the game (or a curve) moves him."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from rig import *; from hand import aim_hand
FPS = 60; X, Y, Z = np.eye(3)
READY = dict(pel=(0, .845, -.02), pyaw=-12, ppitch=5, proll=0, pitch=12, yaw=-8, roll=0, look=(0, -.05, 1),
             bl=(.165, 0, .24), br=(-.19, 0, -.10), yl=6, yr=-30, hl_l=0, hl_r=6,           # balls of the feet, toe yaw, heel lift
             hr=(-.12, -.34, .19), er=(-.7, -.5, -1.), nr=(.85, -.5, -.1), sw=0, cock=12,         # weapon hand from the shoulder, elbow pole, palm, swing palm weight, wrist
             hl=(-.08, -.22, .29), el=(1., -.6, -.5), nl=(-.75, -.45, -.3), shr=0, shl=0)
def tracks(keys):
    """{channel: {time: value}} -> channel functions; a channel without keys holds its Ready value"""
    F = {}
    for c, v0 in READY.items():
        k = keys.get(c)
        if not k: F[c] = lambda t, v=np.asarray(v0, float): v
        else:
            ts = sorted(k); V = np.array([np.asarray(READY[c] if k[t] is None else k[t], float) for t in ts]); F[c] = PchipInterpolator(ts, V) if len(ts) > 1 else (lambda t, v=V[0]: v)
            if len(ts) > 1: F[c] = (lambda f, a, b: lambda t: f(np.clip(t, a, b)))(F[c], ts[0], ts[-1])
    return F
def build(sk, F, t, root=(0, 0)):
    v = {c: f(t) for c, f in F.items()}; p = Pose(sk); r = np.array([root[0], 0, root[1]]); p.pelvis(v['pel'] - r)
    p.turn('pelvis', X, v['ppitch']); p.turn('pelvis', Z, v['proll']); p.turn('pelvis', Y, v['pyaw'])
    for b, w in (('spine_01', .28), ('spine_02', .36), ('spine_03', .36)):
        f = p.g(b) @ sk.G0[sk.ix[b]].T; p.turn(b, f @ X, v['pitch'] * w); p.turn(b, f @ Z, v['roll'] * w); p.turn(b, Y, v['yaw'] * w)
    for s, sg in (('l', 1), ('r', -1)):
        y, a = np.radians(v['y' + s]), np.radians(v['hl_' + s]); R = (Rot.from_euler('y', y) * Rot.from_euler('x', a)).as_matrix(); i, j = sk.ix['foot_' + s], sk.ix['ball_' + s]
        ball = v['b' + s] - r + [0, sk.P0[j, 1], 0]; ank = ball + R @ (sk.P0[i] - sk.P0[j]); h = p.p('thigh_' + s); d = ank - h; L = .868
        if np.linalg.norm(d) > L: ank = h + d / np.linalg.norm(d) * L
        tf = Rot.from_euler('y', y * .8 + np.radians(v['pyaw']) * .2).as_matrix(); p.ik('thigh_' + s, 'calf_' + s, 'foot_' + s, ank, tf @ np.array([sg * .10, 0, 1.]), keep=False).square('thigh_' + s, 'calf_' + s, 'foot_' + s)
        p.set_g('foot_' + s, R @ sk.G0[i]); p.set_g('ball_' + s, Rot.from_euler('y', y).as_matrix() @ Rot.from_euler('x', a * .25).as_matrix() @ sk.G0[j])
    C = p.g('spine_03') @ sk.G0[sk.ix['spine_03']].T
    for s, sg in (('r', -1), ('l', 1)):
        p.turn('clavicle_' + s, C @ Z, sg * (-7 + v['sh' + s])); p.ik('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s, p.p('upperarm_' + s) + C @ v['h' + s], C @ v['e' + s], keep=False).square('upperarm_' + s, 'lowerarm_' + s, 'hand_' + s)
        e = p.p('hand_' + s) - p.p('lowerarm_' + s); e /= np.linalg.norm(e); n = C @ v['n' + s]
        if s == 'r':
            n = n / np.linalg.norm(n) * (1 - v['sw']) + np.cross(X, e) * v['sw']; n = n - n @ e * e; ax = np.cross(e, n); e = Rot.from_rotvec(ax / np.linalg.norm(ax) * np.radians(v['cock'])).apply(e)
        aim_hand(p, s, e, n)
    d = v['look'] / np.linalg.norm(v['look'])
    for b, w in (('neck_01', .5), ('Head', 1.)): f = p.g(b) @ sk.G0[sk.ix[b]].T @ Z; p.rot(b, between(f, d), w)
    return p
def swing_foot(a, b, t0, t1, h, n=5):
    """keys for a foot that leaves a at t0 and lands on b at t1"""
    a, b = np.asarray(a, float), np.asarray(b, float); o = {}
    for i in range(n + 1): u = i / n; o[round(t0 + (t1 - t0) * u, 4)] = a + (b - a) * (u * u * (3 - 2 * u)) + [0, h * np.sin(np.pi * u) ** 1.2, 0]
    return o
def kneel_up():
    """from sitting: right shin sweeps under, up onto one knee, left hand pushes off the front knee, stands into Ready. Thighs never rise past level once the hips are up"""
    return dict(pel={0: (0, .20, .04), .42: (0, .20, .04), .54: (.03, .29, .01), .68: (.03, .44, -.02), .78: (.02, .485, -.02), .92: (.02, .495, -.01), 1.10: (.02, .64, .04), 1.28: (.01, .80, .01), 1.46: None},
        pitch={0: 20, .42: 20, .60: 26, .78: 16, .92: 20, 1.10: 30, 1.28: 20, 1.46: 12}, ppitch={0: -22, .42: -20, .60: 4, .78: 4, .92: 8, 1.10: 16, 1.28: 9, 1.46: 5}, yaw={0: 4, .60: 0, .9: -4, 1.46: -8}, pyaw={0: 0, .60: -14, .9: -14, 1.46: -12}, roll={0: 0, .50: -6, .78: 0},
        look={0: (0, .1, 1), .5: (.05, -.1, 1), .92: (0, 0, 1), 1.46: None},
        bl={0: (.15, 0, .42), .40: (.15, 0, .42), **swing_foot((.15, 0, .42), READY['bl'], .42, .60, .03)}, br={0: (-.24, 0, .34), .42: (-.24, 0, .34), .50: (-.36, .04, .16), .58: (-.34, .05, -.10), .68: (-.22, .02, -.36), .74: (-.20, 0, -.40), 1.08: (-.20, 0, -.40), **swing_foot((-.20, 0, -.40), READY['br'], 1.10, 1.34, .05)},
        hl_r={0: 0, .42: 0, .56: 50, .74: 66, 1.08: 66, 1.22: 50, 1.36: 6}, hl_l={0: -10, .42: -10, .60: 0}, yr={0: -20, .56: -24, .74: -6, 1.08: -6, 1.36: -30}, yl={0: 6},
        hr={0: (-.20, -.22, .28), .60: (-.22, -.28, .26), .92: (-.19, -.30, .24), 1.46: None}, hl={0: (.22, -.34, .0), .80: (.16, -.30, .22), 1.10: (.04, -.24, .32), 1.46: None})
def play(sk, keys, dur, root=None):
    T = np.arange(int(round(dur * FPS)) + 1) / FPS; F = tracks(keys); P = np.array([root(t) for t in T]) if root else np.zeros((len(T), 2)); return T, [build(sk, F, t, r) for t, r in zip(T, P)], P
BL, BR = np.array(READY['bl']), np.array(READY['br'])

def chop():
    """fist up beside the head, forearm upright, palm ahead like a hammer, then straight down the same side: waist height half a metre in front by 0.125 s, held through 0.15, and back up the same way"""
    st = BL + [0, 0, .12]
    return dict(
        hr={0: None, .028: (-.23, .00, .20), .055: (-.24, .25, .06), .075: (-.17, .33, .20), .097: (-.12, .17, .41), .12: (-.15, -.15, .385), .14: (-.17, -.225, .355), .19: (-.18, -.29, .31), .27: (-.175, -.245, .325), .42: (-.17, -.30, .25), .60: None},
        er={0: None, .028: (-1., -.3, -.2), .055: (-1., -.1, .0), .09: (-.8, .1, .2), .13: (-1., -.35, -.35), .25: (-1., -.4, -.6), .60: None}, sw={0: 0, .055: 1, .22: 1, .50: 0}, cock={0: 12, .055: 18, .08: 14, .13: -8, .30: -2, .60: 12}, shr={0: 0, .065: -18, .14: 0},
        hl={0: None, .05: (.20, -.40, -.08), .08: (.22, -.40, -.05), .125: (.24, -.36, .02), .27: (.23, -.36, .05), .60: None}, el={0: None, .05: (.8, -.1, -1.), .27: (.8, -.1, -1.), .60: None},
        pitch={0: 12, .055: -6, .09: 2, .125: 14, .19: 20, .29: 14, .60: 12}, yaw={0: -8, .055: -14, .125: 2, .60: -8}, pyaw={0: -12, .055: -14, .125: -2, .20: -2, .60: -12}, ppitch={0: 5, .055: 1, .125: 7, .30: 7, .60: 5},
        pel={0: None, .055: (0, .86, .0), .125: (.0, .81, .06), .19: (.0, .785, .07), .29: (.0, .815, .05), .60: None}, look={0: None, .14: (-.04, -.16, 1), .24: (-.04, -.12, 1), .60: None},
        bl={**swing_foot(BL, st, .02, .11, .06), .30: st, **swing_foot(st, BL, .32, .52, .04)}, hl_r={0: 6, .125: 18, .24: 18, .50: 6}, hl_l={0: 0, .055: -8, .11: 0, .32: 0, .42: 12, .52: 0})

DASH, DASH_T = 13., .28
def dash(t): t = min(t, DASH_T); return DASH * (t - t * t / (2 * DASH_T))       # fight.ts dodge(): how far the game has moved him at time t
D = dash(1)
def dodge(d):
    """one push, one landing, one gather. d = direction on the ground (x left, z forward); the root follows the game's own dash"""
    d = np.array([d[0], 0, d[1]], float); side, fw = d[0], d[2]; lead = 'l' if side > .5 or fw > .5 else 'r'; tr = 'r' if lead == 'l' else 'l'; B = dict(l=BL, r=BR); end = d * D
    k = {'b' + lead: swing_foot(B[lead], B[lead] + end, .0, .165, .10), 'b' + tr: {0: B[tr], .06: B[tr], **swing_foot(B[tr], B[tr] + end, .062, .33, .05 if side else .16)}}
    pel = {}; h = {0: .845, .05: .74, .11: .765, .18: .69, .26: .72, .36: .80, .46: .845}; hh = PchipInterpolator(list(h), list(h.values())); lag = PchipInterpolator([0, .06, .15, .24, .33, .46], [0, .20, .10, -.02, -.03, 0])
    for t in np.arange(0, .4601, 1 / 60): pel[round(t, 4)] = np.array([0, 0, -.02]) + d * (dash(t) - lag(t)) + [0, hh(t), 0]
    lean = {0: 0, .05: 1, .13: .85, .20: .35, .28: -.15, .46: 0}
    k.update(pel=pel, proll={t: -side * 15 * v for t, v in lean.items()}, roll={t: -side * 26 * v for t, v in lean.items()}, ppitch={t: 5 + (12 * fw if fw > 0 else 2 * fw) * v + 5 * abs(side) * abs(v) for t, v in lean.items()},
             pitch={0: 12, .05: 22 + 14 * fw, .14: 28 + 12 * fw, .22: 34, .32: 22, .46: 12}, look={0: None, .08: (side * .25, -.05, 1), .46: None},
             hr={0: None, .017: (-.14, -.27, .26), .07: (-.15, -.12, .30), .16: (-.19, -.08, .32), .24: (-.19, -.12, .32), .34: (-.15, -.25, .27), .46: None} if side < 0 else {0: None, .07: (-.06, -.32, .20), .16: (-.13, -.27, .22), .24: (-.12, -.24, .25), .46: None}, hl={0: None, .07: (.05, -.10, .36), .16: (.14, -.15, .33), .24: (.10, -.20, .29), .46: None} if side > .5 else {0: None, .07: (-.10, -.22, .25), .16: (.12, -.26, .23), .24: (.10, -.23, .26), .46: None},
             pyaw={0: -12, .08: -12 + 10 * side, .46: -12}, yaw={0: -8, .08: -8 - 12 * side, .20: 0, .46: -8})
    k['hl_' + tr] = {0: 6 if tr == 'r' else 0, .06: 48, .14: 40, .27: 10, .33: 14, .46: 6 if tr == 'r' else 0}; k['hl_' + lead] = {0: 6 if lead == 'r' else 0, .06: 14, .14: -6, .175: 0, .46: 6 if lead == 'r' else 0}
    if side:
        k['b' + tr] = {0: B[tr], .02: B[tr], **{round(t, 4): B[tr] + d * dash(t - .03) for t in np.arange(.05, .315, 1 / 60)}, .33: B[tr] + end}      # a boot's length behind the body all the way, toe on the ground
        k['hl_' + tr] = {0: 6 if tr == 'r' else 0, .05: 40, .12: 52, .22: 44, .31: 14, .46: 6 if tr == 'r' else 0}
    return k
def dodge_root(d): return lambda t: np.array(d, float) * dash(t)

def hitreact():
    """struck on the right side of the chest: that shoulder is driven back, the weapon arm trails out behind it, the trunk tips back and to the side, one catching step, gathered in 0.4 s"""
    st = BR + [-.03, 0, -.20]
    return dict(pitch={0: 12, .03: -6, .07: -22, .15: 6, .22: 20, .40: 12}, ppitch={0: 5, .07: -9, .17: 4, .40: 5}, yaw={0: -8, .06: -24, .15: -16, .24: -6, .40: -8}, roll={0: 0, .07: 20, .17: 9, .40: 0}, proll={0: 0, .08: -8, .20: -3, .40: 0}, pyaw={0: -12, .08: -20, .22: -14, .40: -12},
        look={0: None, .035: (-.12, .45, 1), .07: (-.18, .58, 1), .15: (-.05, -.20, 1), .24: (0, -.2, 1), .40: None},
        pel={0: None, .05: (-.04, .815, -.11), .11: (-.07, .765, -.19), .17: (-.06, .75, -.17), .27: (-.02, .79, -.09), .40: None},
        hr={0: None, .03: (-.25, -.36, .05), .07: (-.31, -.29, -.17), .11: (-.31, -.30, -.12), .18: (-.22, -.34, .14), .26: (-.12, -.30, .24), .40: None}, er={0: None, .07: (-.5, .4, -1.), .11: (-.5, .3, -1.), .26: (-1., -.4, -.6), .40: None},
        hl={0: None, .025: (.18, -.37, .04), .07: (.25, -.37, -.20), .11: (.23, -.37, -.13), .19: (.05, -.27, .25), .26: (-.04, -.23, .30), .40: None}, el={0: None, .03: (.8, 0, -1.), .11: (.8, 0, -1.), .26: None, .40: None}, shr={0: 0, .07: -10, .2: 0}, shl={0: 0, .07: -8, .2: 0},
        br={**swing_foot(BR, st, .02, .12, .05), .23: st, **swing_foot(st, BR, .24, .37, .04)}, hl_r={0: 6, .07: 22, .14: 4, .23: 10, .30: 20, .37: 6}, hl_l={0: 0, .08: -7, .17: 0})

SHOVE = 1.8 / 7
def stagger():
    """rocked on his heels: two catching steps back, folds over his knees, shakes it off"""
    k = -SHOVE; e = np.array([0, 0, k]); a, b = BR + e, BL + e
    return dict(pitch={0: 12, .05: -8, .12: -18, .30: 0, .48: 34, .66: 38, 1.0: 12}, ppitch={0: 5, .12: -10, .32: -2, .55: 14, 1.0: 5}, roll={0: 0, .12: 8, .34: -11, .56: 7, .76: -3, 1.0: 0}, proll={0: 0, .2: 5, .42: -5, .65: 2, 1.0: 0}, yaw={0: -8, .10: 16, .36: -16, .60: 2, 1.0: -8},
        look={0: None, .05: (.2, .35, 1), .12: (.3, .4, 1), .34: (-.2, -.15, 1), .56: (.1, -.55, 1), .74: (-.08, -.3, 1), 1.0: None},
        pel={0: None, .10: (0, .82, -.15), .24: (-.03, .77, -.31), .42: (.03, .77, -.38), .58: (.01, .74, -.33), .74: (0, .78, -.30), 1.0: np.array(READY['pel']) + e},
        br={0: BR, **swing_foot(BR, a, .04, .23, .07)}, bl={0: BL, .24: BL, **swing_foot(BL, b, .25, .46, .07)}, hl_r={0: 6, .12: 26, .23: 6}, hl_l={0: 0, .12: -10, .24: -6, .32: 18, .46: 0},
        hr={0: None, .09: (-.23, -.37, -.03), .17: (-.25, -.34, -.03), .32: (-.21, -.31, .15), .56: (-.15, -.27, .34), .76: (-.10, -.27, .31), 1.0: None}, hl={0: None, .035: (.10, -.34, .22), .09: (.16, -.41, .02), .17: (.15, -.41, .02), .32: (.18, -.31, .16), .56: (.12, -.28, .33), .76: (.06, -.25, .31), 1.0: None}, er={0: (-.8, -.5, -1.)}, el={0: (.8, -.5, -1.), .06: (1., .1, -.35), .24: (1., .1, -.35), .40: (.8, -.5, -1.)})
def idle():
    """on guard and breathing: the Ready stance alive, 3.2 s, loops"""
    return dict(pitch={0: 12, 1.4: 9, 3.2: 12}, ppitch={0: 5, 1.5: 4, 3.2: 5}, roll={0: 0, 1.7: 1.2, 3.2: 0}, yaw={0: -8, 1.8: -5.5, 3.2: -8}, look={0: None, .9: (-.07, -.05, 1), 2.1: (.08, -.04, 1), 3.2: None}, pel={0: None, 1.6: (.012, .836, -.012), 3.2: None},
        hr={0: None, 1.5: (-.13, -.33, .20), 3.2: None}, hl={0: None, 1.3: (-.075, -.205, .30), 3.2: None}, shr={0: 0, 1.4: -3, 3.2: 0}, shl={0: 0, 1.4: 3, 3.2: 0})
def stagger_root(t): return np.array([0, SHOVE * (np.exp(-7 * t) - 1)])       # fight.ts: a 1.8 m/s shove that dies away at 7/s

def throw():
    """standing overarm stone throw: weight back, elbow up behind the ear, hips lead, lets go at 0.90 s (the thrower's wind-up in the fight)"""
    slow = lambda t: round(t * .78 / .43 if t < .43 else t + .35, 4)
    return {c: {slow(t): v for t, v in k.items()} for c, k in dict(pyaw={0: -12, .30: -30, .42: -27, .52: 0, .62: 12, .95: -12}, yaw={0: -8, .32: -24, .46: -18, .55: 14, .64: 26, .95: -8}, pitch={0: 12, .32: -8, .46: -8, .55: 16, .66: 34, .95: 12}, ppitch={0: 5, .32: -2, .55: 9, .66: 12, .95: 5}, roll={0: 0, .34: 8, .55: -9, .66: -6, .95: 0},
        pel={0: None, .32: (-.02, .82, -.09), .44: (-.01, .81, -.03), .55: (0, .82, .09), .66: (0, .79, .11), .95: None}, look={0: None, .95: None},
        hr={0: None, .16: (-.24, -.08, .18), .32: (-.25, .22, .04), .43: (-.26, .25, .00), .50: (-.13, .32, .16), .55: (.02, .24, .38), .60: (.05, -.05, .45), .68: (.03, -.19, .43), .95: None},
        er={0: None, .16: (-1, -.4, -.3), .32: (-1., -.15, .05), .43: (-1., -.1, .05), .50: (-1, .2, .4), .60: (-1, -.2, .0), .72: (-.7, -.5, -.9), .95: None}, sw={0: 0, .30: 1, .68: 1, .90: 0}, cock={0: 12, .34: 18, .47: 14, .56: 18, .95: 12}, shr={0: 0, .40: -16, .60: 0},
        hl={0: None, .30: (.33, -.10, .25), .43: (.33, -.10, .26), .55: (.13, -.26, .22), .66: (.17, -.32, .14), .95: None}, el={0: None, .30: (.4, -1., -.2), .43: (.4, -1., -.2), .55: (.6, -.4, -1.), .66: (.6, -.4, -1.), .95: None},
        hl_r={0: 6, .32: 0, .44: 14, .55: 40, .66: 42, .92: 6}, yr={0: -32, .30: -48, .44: -44, .56: -14, .70: -14, .92: -32}, hl_l={0: 0, .26: 14, .40: 8, .48: 0}).items()}
