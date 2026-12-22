#!/usr/bin/env python3
"""Gates for tribe_combat.glb on a real body.   python3 kit/qa.py CLIPS.glb BODY_PLAIN.glb AXE_PLAIN.glb GRIP.json SKELETON.glb [OUT.json]
hinge: knee/elbow bend the wrong way (deg); hit: hand+forearm or stone inside trunk, head, legs (cm @ s); floor: skin under the ground (cm); slide: drift of
planted feet with the root still (cm, one-shots; clips with a root path are measured with the root moving along it); root: pelvis distance from the root (m); step: worst joint turn between 60 fps frames; seam: loop ends apart (deg)"""
import sys, json, os
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rig import *; from body import Body
CL, BODY, AXE, GRIP, SKEL = sys.argv[1:6]; sk = Skel(SKEL); mesh = Body(BODY, AXE, GRIP); META = json.load(open(os.path.splitext(CL)[0] + '.json')); jc, bc = read_glb(CL)
ang = lambda a, b: np.degrees(2 * np.arccos(np.clip(np.abs((a * b).sum(-1)), 0, 1)))
def check(an):
    tr = {}
    for c in an['channels']: s = an['samplers'][c['sampler']]; T = accessor(jc, bc, s['input'])[:, 0]; tr[jc['nodes'][c['target']['node']]['name'], c['target']['path']] = accessor(jc, bc, s['output'])
    R = dict(hinge=0., hit={}, floor=0., root=0.); Q = []; feet = {'l': [], 'r': []}
    rt = META.get(an['name'], {}).get('root'); root = np.array([[x, 0, z] for x, z in rt]) if rt else np.zeros((len(T), 3))
    for f in range(len(T)):
        q, t = sk.q.copy(), sk.t.copy()
        for (n, k), v in tr.items():
            if k == 'rotation': q[sk.ix[n]] = v[f]
            else: t[sk.ix[n]] = v[f]
        p = Pose(sk, q, t); Q.append(q)
        for s in 'lr':
            feet[s].append(p.p('ball_' + s) + root[f])
            for b, sg in (('calf_', 1), ('lowerarm_', 1)):   # both hinge about local X at rest
                i = sk.ix[b + s]; r = Rot.from_quat(q[i]) * Rot.from_quat(sk.q[i]).inv(); a = r.apply([0, 1, 0]); R['hinge'] = min(R['hinge'], round(float(np.degrees(np.arctan2(a[2], a[1]))) * sg, 1))
        for k, (d, _, _) in mesh.hits(p).items():
            if d * 100 > R['hit'].get(k, (0, 0))[0]: R['hit'][k] = (round(d * 100, 1), round(float(T[f]), 2))
        R['floor'] = min(R['floor'], round(float(mesh.x[:, 1].min()) * 100, 1)); R['root'] = max(R['root'], round(float(np.hypot(*p.p('pelvis')[[0, 2]])), 2))
    Q = np.array(Q); st = ang(Q[1:], Q[:-1]); w = np.unravel_index(st.argmax(), st.shape); R['step'] = (round(float(st.max()), 1), sk.name[w[1]], round(float(T[w[0]]), 2))
    if META.get(an['name'], {}).get('loop'): R['seam'] = round(float(ang(Q[0], Q[-1]).max()), 2)
    else:
        sl = 0
        for s in 'lr': F = np.array(feet[s]); lo = F[:, 1] < sk.P0[sk.ix['ball_' + s], 1] + .015; v = np.linalg.norm(np.diff(F[:, [0, 2]], axis=0), axis=1); sl = max(sl, float(v[lo[1:] & lo[:-1]].sum()))
        R['slide'] = round(sl * 100, 1)
    R['ends'] = Q[[0, -1]]; return an['name'], R
if __name__ == '__main__':
    with Pool() as pool: out = dict(pool.map(check, [a for a in jc['animations'] if a['name'] != 'Ready'], chunksize=1))
    E = {k: v.pop('ends') for k, v in out.items()}; out['GetUp']['start_vs_fall_end_deg'] = round(float(ang(E['Fall'][1], E['GetUp'][0]).max()), 2)
    for k, v in out.items(): print(k, json.dumps(v))
    if len(sys.argv) > 6: json.dump(out, open(sys.argv[6], 'w'), indent=1)
