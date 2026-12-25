"""a man who is shot folds up under his own weight: his body as 17 heavy parts with real joints (MuJoCo), muscles that let go one after another, stones under him, and the rifle as a thing of its own"""
import numpy as np, mujoco
from scipy.spatial.transform import Rotation as Q
from rig import *
KIDS = dict(pelvis=['spine_01', 'thigh_l', 'thigh_r'], spine_01=['spine_02'], spine_02=['spine_03'], spine_03=['neck_01', 'upperarm_l', 'upperarm_r'], neck_01=['Head'], **{p + s: [c + s] for s in ('_l', '_r') for p, c in (('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'))})
KG = dict(pelvis=11, spine_01=8, spine_02=11, spine_03=17, neck_01=1.6, Head=5.6, upperarm=2.3, lowerarm=1.5, hand=.6, thigh=9.5, calf=3.9, foot=1.4)
# the turning of each joint: order of the axes, how far each goes (degrees; for the left side), strength when he stands, how thick the flesh and cloth drag
HINGE = dict(spine_01=('XYZ', [(-12, 34), (-14, 14), (-14, 14)], 900, 9), spine_02=('XYZ', [(-12, 34), (-14, 14), (-14, 14)], 900, 9), spine_03=('XYZ', [(-10, 28), (-16, 16), (-12, 12)], 900, 9), neck_01=('XYZ', [(-25, 28), (-30, 30), (-20, 20)], 90, 1.1), Head=('XYZ', [(-25, 28), (-35, 35), (-22, 22)], 60, .9),
    lowerarm=('YXZ', [(-146, 0), (-80, 80), (-7, 7)], 90, 1.0), hand=('ZXY', [(-60, 60), (-25, 25), (-30, 30)], 25, .35), thigh=('XZY', [(-125, 18), (-22, 45), (-38, 38)], 700, 7), calf=('XYZ', [(0, 146), (-18, 18), (-5, 5)], 650, 5), foot=('XYZ', [(-32, 48), (-14, 14), (-16, 16)], 260, 1.8))
SHO = 100, 2.2
kind = lambda q: q[:-2] if q[-2:] in ('_l', '_r') else q
f3 = lambda v: ' '.join('%.5f' % x for x in v)
def shapes(q):
    k, s = kind(q), 1 if q.endswith('_l') else -1; cap = lambda a, b, r, c, a_: f'<geom type="capsule" fromto="{f3(a)} {f3(b)}" size="{r}" contype="{c}" conaffinity="{a_}" mass="{KG[k]}"/>'
    if k == 'pelvis': return cap((-.07, -.02, -.0), (.07, -.02, -.0), .115, 1, 14)
    if k == 'spine_01': return cap((-.06, .05, 0), (.06, .05, 0), .11, 1, 14)
    if k == 'spine_02': return cap((-.065, .07, 0), (.065, .07, 0), .115, 1, 14)
    if k == 'spine_03': return cap((-.085, .09, 0), (.085, .09, 0), .12, 1, 14)
    if k == 'neck_01': return cap((0, .02, 0), (0, .06, .01), .05, 1, 14)
    if k == 'Head': return cap((0, .05, .02), (0, .1, .01), .095, 1, 14)
    if k == 'hand': return cap((0, 0, 0), (s * .09, 0, .01), .032, 2, 15)
    if k == 'foot': return f'<geom type="box" pos="0 -.045 .055" size=".045 .026 .13" contype="2" conaffinity="15" mass="{KG[k]}"/>'
    e = P0[KIDS[q][0]] - P0[q]; return cap(e * .12, e * .92, dict(upperarm=.052, lowerarm=.044, thigh=.078, calf=.056)[k], 2, 15)
def coat(q):
    """as thick as he is with his clothes on: only the rifle feels it"""
    k = kind(q); cap = lambda a, b, r: f'<geom type="capsule" fromto="{f3(a)} {f3(b)}" size="{r}" contype="0" conaffinity="4" mass="0"/>'
    if k in ('hand', 'foot', 'neck_01', 'Head'): return ''
    if k in ('pelvis', 'spine_01', 'spine_02', 'spine_03'): return cap((-.05, .06, .0), (.05, .06, .0), .165)
    e = P0[KIDS[q][0]] - P0[q]; return cap(e * .1, e * .95, dict(upperarm=.068, lowerarm=.056, thigh=.105, calf=.074)[k])
def lims(q):
    k = kind(q); o, L, kp, kd = HINGE[k]
    if q.endswith('_r'): L = [(a, b) if x == 'X' else (-b, -a) for x, (a, b) in zip(o, L)]
    return o, L, kp, kd
MID = {s: Q.from_euler('ZY', [(-50 if s == '_l' else 50), (-40 if s == '_l' else 40)], degrees=True) for s in ('_l', '_r')}
def model(q0):
    def body(q, up):
        k = kind(q); pos = P0[q] - (P0[up] if up else 0); s = f'<body name="{q}" pos="{f3(pos)}"' + (f' quat="{f3(MID[q[-2:]].as_quat(scalar_first=True))}"' if k == 'upperarm' else '') + '>'
        if not up: s += '<freejoint name="root"/>'
        elif k == 'upperarm': s += f'<joint name="{q}" type="ball" range="0 {max(105, q0[q] + 3):.1f}" limited="true" damping="{SHO[1]}" armature=".01"/>'
        else:
            o, L, kp, kd = lims(q)
            for i, x in enumerate(o): a, b = L[i]; s += f'<joint name="{q}{x}" type="hinge" axis="{f3(np.eye(3)["XYZ".index(x)])}" range="{min(a, q0[q][i] - 2):.1f} {max(b, q0[q][i] + 2):.1f}" limited="true" damping="{kd}" armature=".01"/>'
        return s + shapes(q) + coat(q) + ''.join(body(c, q) for c in KIDS.get(q, [])) + '</body>'
    return f'''<mujoco><compiler angle="degree"/><option timestep=".001" gravity="0 -9.81 0" integrator="implicitfast" cone="elliptic" impratio="5"/>
<default><geom friction=".85 .02 .002" solref=".012 1.1"/><joint solreflimit=".02 1"/></default>
<worldbody><geom type="plane" size="9 9 .1" zaxis="0 1 0" contype="8" conaffinity="15"/>{body('pelvis', None)}
<body name="rifle"><joint name="gun" type="free" damping=".02"/><geom type="box" pos="0 -.045 -.26" size=".02 .055 .14" mass="1.9" contype="4" conaffinity="8" friction=".6 .02 .002"/><geom type="capsule" fromto="0 0 0 0 .012 .84" size=".016" mass="2.1" contype="4" conaffinity="8" friction=".6 .02 .002"/><geom type="box" pos=".03 .01 -.06" size=".035 .008 .008" mass=".05" contype="4" conaffinity="8"/></body></worldbody>
<equality><weld name="gr" body1="hand_r" body2="rifle" solref=".01 1"/><weld name="gl" body1="hand_l" body2="rifle" solref=".01 1"/></equality></mujoco>'''
def rel(p, q, up): return Q.from_matrix(p.R[up].T @ p.R[q])
PAR = {c: p for p, l in KIDS.items() for c in l}
def drop_man(S, dur, tone, bend, push=(0, 0, 0), spin=0., blow=(0, 0, 0), at='spine_03', rl=.12, rr=.25, fps=30, flinch=None, hot=.15, kick=(0, 0, 0), toss=(0, 0, 0)):
    """S = how he stands; tone(group, t) = what is left of his strength; bend = {joint: (X, Y, Z degrees)} where his muscles draw him while they still can; push = m/s his body already has; rl, rr = when each hand lets go; kick = how the rifle is turned (rad/s), toss = how it is thrown (m/s) as it leaves them"""
    S = S.copy(); S.fk(); g = P0['clavicle_l']; CL = {s: S.R['spine_03'].T @ S.R['clavicle' + s] for s in ('_l', '_r')}
    P0k = {s: P0['upperarm' + s].copy() for s in ('_l', '_r')}
    for s in '_l', '_r': P0['upperarm' + s] = P0['spine_03'] + S.R['spine_03'].T @ (S.at('upperarm' + s) - S.at('spine_03'))   # the shoulder where it is now
    d_ = {s: P0['upperarm' + s] - P0k[s] for s in P0k}
    ang = {}
    for q, up in PAR.items(): ang[q] = np.degrees((MID[q[-2:]].inv() * rel(S, q, up)).magnitude()) if kind(q) == 'upperarm' else rel(S, q, up).as_euler(lims(q)[0], degrees=True)
    for s in d_: P0['lowerarm' + s] = P0['lowerarm' + s] + d_[s]; P0['hand' + s] = P0['hand' + s] + d_[s]
    M = mujoco.MjModel.from_xml_string(model(ang)); D = mujoco.MjData(M); J_ = lambda n: M.joint(n)
    for s in d_: P0['upperarm' + s] = P0k[s]; P0['lowerarm' + s] = P0['lowerarm' + s] - d_[s]; P0['hand' + s] = P0['hand' + s] - d_[s]
    D.qpos[:3] = S.at('pelvis'); D.qpos[3:7] = Q.from_matrix(S.R['pelvis']).as_quat(scalar_first=True); ctl = []; FL = {}
    for q, up in PAR.items():
        k = kind(q); grp = 'leg' + q[-2:] if k in ('thigh', 'calf', 'foot') else 'arm' + q[-2:] if k in ('upperarm', 'lowerarm', 'hand') else 'head' if k in ('neck_01', 'Head') else 'back'
        if k == 'upperarm': j = J_(q); w = (MID[q[-2:]].inv() * rel(S, q, up)).as_quat(scalar_first=True); D.qpos[j.qposadr[0]:j.qposadr[0] + 4] = w; ctl.append(('b', j.qposadr[0], j.dofadr[0], w.copy(), SHO[0], grp, np.zeros(3)))
        else:
            o, L, kp, kd = lims(q); b = bend.get(q, bend.get(k, (0, 0, 0)))
            fl = (flinch or {}).get(q, (0, 0, 0))
            for i, x in enumerate(o): j = J_(q + x); a = np.radians(ang[q][i]); D.qpos[j.qposadr[0]] = a; ctl.append(('h', j.qposadr[0], j.dofadr[0], a, kp, grp, np.radians(b['XYZ'.index(x)]))); FL[j.qposadr[0]] = fl['XYZ'.index(x)]
    r = J_('gun').qposadr[0]; D.qpos[r:r + 3] = S.rifle[:, 3]; D.qpos[r + 3:r + 7] = Q.from_matrix(svd(S.rifle[:, :3])).as_quat(scalar_first=True); mujoco.mj_forward(M, D)
    for n, h in (('gr', 'hand_r'), ('gl', 'hand_l')):
        i = M.equality(n).id; A = D.body(h); G = D.body('rifle'); Rh = A.xmat.reshape(3, 3); M.eq_data[i, :3] = 0; M.eq_data[i, 3:6] = Rh.T @ (G.xpos - A.xpos); M.eq_data[i, 6:10] = Q.from_matrix(Rh.T @ G.xmat.reshape(3, 3)).as_quat(scalar_first=True); M.eq_data[i, 10] = .3
    D.qvel[:3] = push; D.qvel[M.joint('gun').dofadr[0]:][:3] = push; root = M.body('pelvis').id; hit = M.body(at).id; out = []; n = round(dur * fps) + 1; T_ = 0; nxt = 0; flinch = FL
    off = [g for g in range(M.ngeom) if M.body(M.geom_bodyid[g]).name in ('hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'upperarm_r', 'spine_03', 'neck_01', 'Head')]; gun_ = [g for g in range(M.ngeom) if M.body(M.geom_bodyid[g]).name == 'rifle']; own = M.geom_conaffinity[off].copy(); M.geom_conaffinity[off] &= ~4   # in his hands and at his cheek it may touch him; once dropped it is a thing like any other
    TOT = M.body_subtreemass[root]
    while len(out) < n:
        if T_ >= nxt - 1e-9:
            p = S.copy()
            for q in ORDER:
                if q in PAR or q == 'pelvis': p.R[q] = svd(D.body(q).xmat.reshape(3, 3))
            for s in '_l', '_r': p.R['clavicle' + s] = p.R['spine_03'] @ CL[s]; p.R['ball' + s] = p.R['foot' + s] @ (S.R['foot' + s].T @ S.R['ball' + s])
            p.p = D.body('pelvis').xpos.copy(); p.rifle = np.c_[svd(D.body('rifle').xmat.reshape(3, 3)), D.body('rifle').xpos]; p.fk(); out.append(p); nxt += 1 / fps
        D.qfrc_applied[:] = 0
        for t_, qa, da, q_, kp, grp, b in ctl:
            w = tone(grp, T_)
            if T_ < hot * 2 and grp in ('back', 'head'): w = max(w, .5)
            if t_ == 'h': D.qfrc_applied[da] = kp * w * (q_ + b * min(1, max(0, T_ - hot) / .18) + np.radians(flinch.get((qa), 0)) * max(0, 1 - T_ / (hot * 2)) * min(1, T_ / .04) - D.qpos[qa])
            else: e = np.zeros(3); mujoco.mju_subQuat(e, q_, D.qpos[qa:qa + 4]); D.qfrc_applied[da:da + 3] = kp * w * e
        D.xfrc_applied[:] = 0
        if T_ < .03: D.xfrc_applied[hit, :3] = np.array(blow) / .03
        if T_ < .15: D.xfrc_applied[root, 4] = spin
        if rl <= T_ < rl + .001: D.qvel[M.joint('gun').dofadr[0] + 3:][:3] += kick   # the struck arm throws the muzzle off its aim
        if max(rl, rr) <= T_ < max(rl, rr) + .001: D.qvel[M.joint('gun').dofadr[0]:][:3] += toss   # and the arms, flung out, throw it clear of him
        D.eq_active[M.equality('gl').id] = T_ < rl; D.eq_active[M.equality('gr').id] = T_ < rr
        if off and T_ > max(rl, rr) + .03:
            for i, g in list(enumerate(off)):
                if g is not None and min(mujoco.mj_geomDistance(M, D, g, r_, .3, None) for r_ in gun_) > .004: M.geom_conaffinity[g] = own[i]; off[i] = None
        mujoco.mj_step(M, D); T_ += .001
    v = np.abs(D.qvel[:6]).max(); print('still moving %.2f' % v, 'pelvis went', (out[-1].p - out[0].p).round(2)); return out
fade = lambda d, a, b=0.: lambda t: b + (1 - b) * (1 - sm(d, d + a, t))
