#!/usr/bin/env python3
"""The people factory's soldier clips, baked into the crowd's own table of poses (army.bin, read by game/src/next/crowd.ts).

  clips.py army.bin clips.glb review.glb out.bin       (needs numpy; review.glb is the same clips on a body that holds the rifle)

Only turns are taken from the clips, plus where the pelvis is: every joint then sits where the crowd's own body has it, so all
its meshes fit. army.bin must be the one without these clips: running it again on its own output replaces them.
"""
import json, struct, sys
import numpy as np
from fit import B, BACK, J, swing, h, b, n as HEAD   # the crowd's joints, read back out of army.bin (sys.argv[1])

#        name in the game    clip              rows a second
TAKE = {'Kneel': ('Aim_Kneel', 8), 'KneelLoad': ('Reload_Kneel', 15), 'Load': ('Reload_Stand', 15), 'Stagger': ('Hit_Stagger', 15), 'Duck': ('Cover_Crouch', 8), 'Peek': ('Peek_Fire', 15),
        'Wave': ('Shout_Wave', 12), 'Advance': ('Advance_Ready', 20), 'Crawl': ('Wounded_Crawl', 10), 'DieBack': ('Fall_Back', 15), 'DieFront': ('Fall_Fwd', 15), 'DieSide': ('Fall_Side', 15)}
LOOP = {'Kneel', 'Duck', 'Advance', 'Crawl'}
UP = dict(pelvis='root', spine_01='pelvis', spine_02='spine_01', spine_03='spine_02', neck_01='spine_03', Head='neck_01', clavicle_l='spine_03', clavicle_r='spine_03'); UP |= {p + s: (q + s if q != 'pelvis' else q) for s in ('_l', '_r') for p, q in dict(upperarm='clavicle', lowerarm='upperarm', hand='lowerarm', thigh='pelvis', calf='thigh', foot='calf', ball='foot').items()}
ORDER = 'pelvis spine_01 spine_02 spine_03 neck_01 Head clavicle_l upperarm_l lowerarm_l hand_l clavicle_r upperarm_r lowerarm_r hand_r thigh_l calf_l foot_l ball_l thigh_r calf_r foot_r ball_r'.split()

class Glb:
    def __init__(s, f):
        d = open(f, 'rb').read(); k = struct.unpack('<I', d[12:16])[0]; s.j = json.loads(d[20:20 + k]); s.d = d[28 + k:]; s.name = [x.get('name') for x in s.j['nodes']]; s.up = {c: i for i, x in enumerate(s.j['nodes']) for c in x.get('children', [])}
    def acc(s, i):
        a = s.j['accessors'][i]; v = s.j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5121: 'u1', 5125: '<u4'}[a['componentType']]; w = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; size = np.dtype(t).itemsize * w; step = v.get('byteStride', size); at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return np.stack([np.frombuffer(s.d, t, w, at + k * step) for k in range(a['count'])]) if step != size else np.frombuffer(s.d, t, w * a['count'], at).reshape(-1, w)
    def bind(s): k = s.j['skins'][0]; return {s.name[q]: np.linalg.inv(m.reshape(4, 4).T) for q, m in zip(k['joints'], s.acc(k['inverseBindMatrices']).astype(float))}
    def clip(s, name):
        A = next(a for a in s.j['animations'] if a['name'] == name); ch = {}
        for c in A['channels']: q = A['samplers'][c['sampler']]; ch[c['target']['node'], c['target']['path']] = (s.acc(q['input'])[:, 0], s.acc(q['output']).astype(float), q.get('interpolation', 'LINEAR'))
        return ch, min(t[0] for t, _, _ in ch.values()), max(t[-1] for t, _, _ in ch.values())
    def world(s, ch, t):
        L = {}
        for i, x in enumerate(s.j['nodes']):
            v = {'translation': np.array(x.get('translation', [0, 0, 0]), float), 'rotation': np.array(x.get('rotation', [0, 0, 0, 1]), float), 'scale': np.array(x.get('scale', [1, 1, 1]), float)}
            for p in v:
                if (i, p) in ch:
                    T, V, how = ch[i, p]; k = min(max(np.searchsorted(T, t, 'right') - 1, 0), len(T) - 1); u = 0 if k == len(T) - 1 or how == 'STEP' else (t - T[k]) / (T[k + 1] - T[k]); a, c = V[k], V[min(k + 1, len(T) - 1)]
                    if p == 'rotation' and a @ c < 0: c = -c
                    v[p] = a * (1 - u) + c * u
            q = v['rotation'] / np.linalg.norm(v['rotation']); X, Y, Z, W = q; M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (Y * Y + Z * Z), 2 * (X * Y - Z * W), 2 * (X * Z + Y * W)], [2 * (X * Y + Z * W), 1 - 2 * (X * X + Z * Z), 2 * (Y * Z - X * W)], [2 * (X * Z - Y * W), 2 * (Y * Z + X * W), 1 - 2 * (X * X + Y * Y)]]) * v['scale']; M[:3, 3] = v['translation']; L[i] = M
        def up(i): return (up(s.up[i]) if i in s.up else np.eye(4)) @ L[i]
        return {s.name[i]: up(i) for i in L if s.name[i] in B}

G = Glb(sys.argv[2]); R0 = G.bind(); at = {k: m[:3, 3] for k, m in R0.items()}
# the crowd's arms and legs rest at a slightly other angle than his: that turn is taken out again
S = {k: np.eye(3) for k in ORDER}
for s in '_l', '_r':
    for p, c in ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'): S[p + s] = swing(at[c + s] - at[p + s], J[c + s] - J[p + s])
P = {k: J.get(k, at[k] + BACK) for k in ORDER}; tall = J['thigh_l'][1] / at['thigh_l'][1]
# the rifle in his fist: which way it points and where its butt is
V = Glb(sys.argv[3]); hand = V.bind()['hand_r']; X = []
for x in V.j['nodes']:
    if 'mesh' in x and 'skin' in x:
        sk = V.j['skins'][x['skin']]; k = [V.name[q] for q in sk['joints']].index('hand_r')
        for p in V.j['meshes'][x['mesh']]['primitives']:
            a = p['attributes']; q = V.acc(a['POSITION']).astype(float); w = V.acc(a['WEIGHTS_0']).astype(float); w = w / w.sum(1, keepdims=True); own = ((V.acc(a['JOINTS_0']) == k) * w).sum(1) > 0.99
            if own.mean() > 0.9: X.append(q)
X = np.concatenate(X); c = X.mean(0); z = np.linalg.svd(X - c, full_matrices=False)[2][0]; t = (X - c) @ z
if abs(t.min() + (c - hand[:3, 3]) @ z) > abs(t.max() + (c - hand[:3, 3]) @ z): z, t = -z, -t   # the muzzle is the end far from the hand
end = t < t.min() + 0.2; y = c - X[end].mean(0); y -= (y @ z) * z; y /= np.linalg.norm(y); grip = c + z * (t.min() + 0.38); GUN = np.eye(4); GUN[:3, :3] = np.stack([np.cross(y, z), y, z], 1); GUN[:3, 3] = grip
print('rifle', round(np.ptp(t), 2), 'm, butt', round(float((hand[:3, 3] - c) @ z - t.min()), 2), 'm behind the hand, points', z.round(2))

rows, info, start = [], {}, h['rows']
if 'Kneel' in h['clips']: start = h['clips']['Kneel']['at']; h['clips'] = {k: c for k, c in h['clips'].items() if k not in TAKE}
for name, (src, fps) in TAKE.items():
    ch, t0, t1 = G.clip(src); k = max(2, round((t1 - t0) * fps) + 1); out = np.zeros((k, 25, 3, 4)); out[:, B['spark']] = 0
    for f in range(k):
        W = G.world(ch, t0 + (t1 - t0) * f / (k - 1)); D = {q: W[q] @ np.linalg.inv(R0[q]) for q in ORDER}; C = {}
        for q in ORDER:
            R = D[q][:3, :3] @ S[q].T; u, _, v = np.linalg.svd(R); R = u @ v; to = W[q][:3, 3] * [1, tall, 1] + BACK if q == 'pelvis' else C[UP[q]][:, :3] @ P[q] + C[UP[q]][:, 3]; C[q] = np.c_[R, to - R @ P[q]]; out[f, B[q]] = C[q]
        g = C['hand_r'][:, :3] @ (GUN[:3, 3] - at['hand_r']) + C['hand_r'][:, :3] @ P['hand_r'] + C['hand_r'][:, 3]; out[f, B['rifle']] = np.c_[C['hand_r'][:, :3] @ GUN[:3, :3], g]; out[f, 0, :, :3] = np.eye(3)
    if name in LOOP: out[-1] = out[0]
    info[name] = dict(at=start + sum(map(len, rows)), n=k, dur=round(float(t1 - t0), 4), loop=name in LOOP, stride=0); rows.append(out)
    if name == 'Advance': y = np.stack([out[:, B['ball' + s], :, :3] @ P['ball' + s] + out[:, B['ball' + s], :, 3] for s in ('_l', '_r')], 1); dz = -np.diff(y[:, :, 2], axis=0) * (k - 1) / (t1 - t0); low = y[:-1, :, 1].argmin(1); info[name]['stride'] = round(float(np.median(dz[np.arange(k - 1), low])), 3)
w = 25 * 12 * 2; new = np.concatenate(rows).astype('<f2').tobytes(); body = b[4 + HEAD:]; old = h['rows']; blob = body[:h['pose'] + start * w] + new; tail = body[h['pose'] + old * w:]; blob += b'\0' * (-(len(blob) - (h['pose'] + old * w)) % 4); by = len(blob) - (h['pose'] + old * w)
h['rows'] = start + len(new) // w; h['clips'] |= info
for ls in h['folk'].values():
    for L in ls:
        for q in 'PNBSF': L[q] += by
j = json.dumps(h).encode(); j += b' ' * (-len(j) % 4); open(sys.argv[4], 'wb').write(struct.pack('<I', len(j)) + j + blob + tail); print({k: (c['n'], c['stride']) for k, c in info.items()}, 'rows', h['rows'], 'bytes', len(j) + len(blob) + len(tail))
