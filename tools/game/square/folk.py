# the game's own townspeople and soldiers, posed: body(kind, clip, t) -> verts (blender axes, front = -y), faces, uvs, slots
import json, os, struct, numpy as np
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../game/public/next/')
def _rd(f):
    d = open(D + f, 'rb').read(); n = struct.unpack('<I', d[:4])[0]; return json.loads(d[4:4 + n]), d, 4 + n
H, _d, _o = _rd('army.bin'); W = H['bones'] * 3; POSE = np.frombuffer(_d, np.float16, W * H['rows'] * 4, _o + H['pose']).reshape(H['rows'], H['bones'], 3, 4).astype(np.float32); CLIPS = H['clips']
KIT = {'m_heavy': 2 + 32, 'm_young': 2 + 16, 'w_young': 4, 'w_old': 4 + 64, 'sol_a': 2, 'sol_b': 2, 'sol_c': 2}; TEX = {k: D + (k + '.webp' if k[0] != 's' else 'sol05.webp') for k in KIT}
def load(kind):
    L, d, o = _rd(kind + '.bin'); L = L[0]; n = L['verts']; g = lambda t, off, c, k: np.frombuffer(d, t, c * k, o + off).reshape(c, k)
    return dict(P=g(np.float32, L['P'], n, 3), F=g(np.uint16, L['F'], L['index'] // 3, 3), B=g(np.uint8, L['B'], n, 4), S=g(np.uint8, L['S'], n, 4), U=g(np.uint16, L['U'], n, 2) / 65535.)
_c = {}
def body(kind, clip, t, kit=None):
    m = _c.setdefault(kind, None) or load(kind); _c[kind] = m; c = CLIPS[clip]; u = (t % c['dur'] if c['loop'] else min(t, c['dur'])) / c['dur'] * (c['n'] if c['loop'] else c['n'] - 1); a = int(u) % c['n']; b = (a + 1) % c['n'] if c['loop'] else min(a + 1, c['n'] - 1); k = u - int(u)
    M = POSE[c['at'] + a] * (1 - k) + POSE[c['at'] + b] * k; B = m['B']; w = B[:, 2:3] / 255.; q = np.c_[m['P'], np.ones(len(B))]; T = M[B[:, 0]] * w[..., None] + M[B[:, 1]] * (1 - w[..., None]); v = np.einsum('nij,nj->ni', T, q)
    kit = KIT[kind] if kit is None else kit; keep = np.array([x < .5 or (kit >> int(x)) & 1 for x in B[:, 3]]); f = m['F'][keep[m['F']].all(1)]
    return np.c_[v[:, 0], -v[:, 2], v[:, 1]], f, m['U'], m['S'][:, 0]
if __name__ == '__main__':
    print({k: (c['n'], round(c['dur'], 2), c['loop'], round(c['stride'], 2)) for k, c in CLIPS.items()})
    for k in KIT: v, f, u, s = body(k, 'Stand' if k[0] != 's' else 'Ready', 0); print(k, len(f), v.min(0).round(2), v.max(0).round(2), np.unique(s), u.max(0).round(2))
