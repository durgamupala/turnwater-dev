"""A fist holds the stone steeper to the palm than the clips were keyed for: bend the wrist back by the grip's "wrist" turn in every clip, so the stone points where it did. Bend is held under LIMIT degrees from straight.
python3 wrist.py SKELETON.glb GRIP.json COMBAT.glb OUT.glb"""
import sys, json
from rig import *
SK, GRIP, CLIPS, OUT = sys.argv[1:5]; LIMIT = 58
sk = Skel(SK); i = sk.ix['hand_r']; C = Rot.from_quat(json.load(open(GRIP))['wrist']).as_rotvec(); raw = bytearray(open(CLIPS, 'rb').read()); g, B = read_glb(CLIPS); base = len(raw) - len(B); ax = sk.t[sk.ix['middle_01_r']]; ax = ax / np.linalg.norm(ax); q0 = Rot.from_quat(sk.q[i])
bend = lambda q: np.degrees(np.arccos(np.clip((q0.inv() * Rot.from_quat(q)).apply(ax) @ ax, -1, 1)))
for a in g['animations']:
    for c in a['channels']:
        if g['nodes'][c['target']['node']].get('name') != 'hand_r' or c['target']['path'] != 'rotation': continue
        n = a['samplers'][c['sampler']]['output']; ac = g['accessors'][n]; v = accessor(g, B, n); w = np.ones(len(v))
        for f, q in enumerate(v):
            while w[f] > 0 and bend((Rot.from_quat(q) * Rot.from_rotvec(C * w[f])).as_quat()) > LIMIT: w[f] -= .02
        from scipy.ndimage import minimum_filter1d, gaussian_filter1d
        w = gaussian_filter1d(minimum_filter1d(w, 5, mode='nearest'), 1.2, mode='nearest'); q = np.array([(Rot.from_quat(x) * Rot.from_rotvec(C * y)).as_quat() for x, y in zip(v, w)]); q[1:] *= np.sign(np.cumprod(np.sign((q[1:] * q[:-1]).sum(1))))[:, None]
        o = base + g['bufferViews'][ac['bufferView']].get('byteOffset', 0) + ac.get('byteOffset', 0); raw[o:o + 16 * len(q)] = q.astype('<f4').tobytes(); print(f"{a['name']:9} wrist bend was {bend(v).min() if 0 else max(map(bend, v)):.0f}, now up to {max(map(bend, q)):.0f} deg; share kept {w.min():.2f}..{w.max():.2f}")
open(OUT, 'wb').write(raw)
