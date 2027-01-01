"""how wide a gown has to be: rosa's legs and hips over every movement she makes at the ball, in the space of her pelvis, by height; and how far her hands stay off the skirt in src/first/m42/plan.ts SKIRT. python3 skirt.py"""
import sys; import numpy as np, view
PUB = view.PUB; F, P, BN, _ = view.man(PUB + 'folk_rosa.bin'); Q = np.c_[P, np.ones(len(P))]; w = BN[:, 2:3] / 255.
hip = BN[(np.abs(P[:, 1] - 1.0) < .03) & (np.abs(P[:, 0]) < .1)][:, 0]; PE = np.bincount(hip).argmax(); print('pelvis', PE)
arm = np.isin(BN[:, 0], [5, 6, 7, 8, 9, 10, 11, 12]); hand = np.isin(BN[:, 0], [8, 12])
SK = [(1.06, .24, .225), (.95, .232, .222), (.85, .25, .25), (.6, .32, .32), (.3, .40, .40), (.04, .455, .455)]   # height, half width, half depth
def rad(y): return [np.interp(-y, [-s[0] for s in SK], [s[k] for s in SK]) for k in (1, 2)]
tot = {}
for f, names in (('first/m42/dance.bin', ['Waltz', 'Clap', 'Wait', 'Glide', 'Bow']), ('next/army.bin', ['Walk', 'Stand', 'Run', 'Cower'])):
    c, rows = view.load(view.PUB.replace('next/', '') + f)
    for n in names:
        d = c[n]; env = {}; clear = 9; out = 9; who = None
        for M in rows[d['at']:d['at'] + d['n']]:
            M = np.asarray(M, float); q = np.einsum('vij,vj->vi', M[BN[:, 0]], Q) * w + np.einsum('vij,vj->vi', M[BN[:, 1]], Q) * (1 - w); A = M[PE]; q = (q - A[:, 3]) @ A[:, :3]
            for y in np.arange(.05, 1.15, .1):
                s = ~arm & (np.abs(q[:, 1] - y) < .05); rx, rz = rad(y); k = np.hypot(q[s, 0] / rx, q[s, 2] / rz).max() if s.any() else 0; env[round(y, 2)] = max(env.get(round(y, 2), 0), k)
            h = q[arm & (q[:, 1] < 1.07) & (q[:, 1] > .04)]
            if len(h): rx, rz = np.array([rad(y) for y in h[:, 1]]).T; k = (np.hypot(h[:, 0] / rx, h[:, 2] / rz) - 1) * np.minimum(rx, rz); clear = min(clear, k.min())
        print(n, 'legs fill', {float(k): round(float(v), 2) for k, v in env.items()}, 'hands off the skirt', round(clear, 3))
