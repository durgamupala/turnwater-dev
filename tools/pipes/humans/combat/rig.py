"""Skeleton + CMU BVH maths for the combat clips (pure numpy/scipy, no Blender)."""
import json, struct
import numpy as np
from scipy.spatial.transform import Rotation as Rot, Slerp

MAP = {'Hips': 'pelvis', 'LowerBack': 'spine_01', 'Spine': 'spine_02', 'Spine1': 'spine_03', 'Neck1': 'neck_01', 'Head': 'Head',
       'LeftShoulder': 'clavicle_l', 'LeftArm': 'upperarm_l', 'LeftForeArm': 'lowerarm_l',
       'RightShoulder': 'clavicle_r', 'RightArm': 'upperarm_r', 'RightForeArm': 'lowerarm_r',
       'LeftUpLeg': 'thigh_l', 'LeftLeg': 'calf_l', 'LeftFoot': 'foot_l', 'LeftToeBase': 'ball_l',
       'RightUpLeg': 'thigh_r', 'RightLeg': 'calf_r', 'RightFoot': 'foot_r', 'RightToeBase': 'ball_r'}


def read_glb(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n]), b[20 + n + 8:]


def accessor(j, bin_, i):
    a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]
    dt = {5120: 'i1', 5121: 'u1', 5122: 'i2', 5123: 'u2', 5125: 'u4', 5126: 'f4'}[a['componentType']]
    k = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]; dt = np.dtype('<' + dt)
    off = v.get('byteOffset', 0) + a.get('byteOffset', 0); st = v.get('byteStride') or dt.itemsize * k
    raw = np.frombuffer(bin_, 'u1', st * (a['count'] - 1) + dt.itemsize * k, off)
    ix = np.arange(a['count'])[:, None] * st + np.arange(dt.itemsize * k)[None]
    x = raw[ix].copy().view(dt).reshape(a['count'], k)
    if a.get('normalized'): x = x / {'i1': 127., 'u1': 255., 'i2': 32767., 'u2': 65535.}[dt.str[1:]]
    return x.astype(float) if dt.kind == 'f' or a.get('normalized') else x


class Skel:
    """Rest pose of a glb skeleton; poses are {bone: local quaternion xyzw} + pelvis local translation."""
    def __init__(s, path):
        j, _ = read_glb(path); N = j['nodes']; s.name = [n.get('name', str(i)) for i, n in enumerate(N)]; s.ix = {n: i for i, n in enumerate(s.name)}
        s.par = [-1] * len(N)
        for i, n in enumerate(N):
            for c in n.get('children', []): s.par[c] = i
        s.t = np.array([n.get('translation', [0, 0, 0]) for n in N], float); s.q = np.array([n.get('rotation', [0, 0, 0, 1]) for n in N], float)
        s.order = []; todo = [i for i, p in enumerate(s.par) if p < 0]
        while todo: i = todo.pop(0); s.order.append(i); todo += N[i].get('children', [])
        s.kids = {i: N[i].get('children', []) for i in range(len(N))}
        s.G0, s.P0 = s.fk(s.q, s.t)

    def fk(s, q, t):
        """q (n,4) local, t (n,3) local -> global rotation matrices, positions"""
        R = Rot.from_quat(q).as_matrix(); G = np.zeros((len(q), 3, 3)); P = np.zeros((len(q), 3))
        for i in s.order:
            p = s.par[i]
            if p < 0: G[i], P[i] = R[i], t[i]
            else: G[i] = G[p] @ R[i]; P[i] = P[p] + G[p] @ t[i]
        return G, P


class Pose:
    """One frame, edited in world space. Every edit keeps the children riding along."""
    def __init__(s, sk, q=None, t=None): s.sk = sk; s.q = (sk.q if q is None else q).copy(); s.t = (sk.t if t is None else t).copy(); s.up()
    def up(s): s.G, s.P = s.sk.fk(s.q, s.t); return s
    def p(s, b): return s.P[s.sk.ix[b]]
    def g(s, b): return s.G[s.sk.ix[b]]
    def set_g(s, b, G):
        i = s.sk.ix[b]; s.q[i] = Rot.from_matrix(s.G[s.sk.par[i]].T @ G).as_quat(); return s.up()
    def turn(s, b, axis, deg):
        """turn bone b (and all below) about a world axis through its joint"""
        a = np.asarray(axis, float); return s.set_g(b, Rot.from_rotvec(a / np.linalg.norm(a) * np.radians(deg)).as_matrix() @ s.g(b))
    def aim(s, b, child, d, w=1.):
        """shortest turn of b that points it (b -> child) along world direction d, by weight w"""
        v = s.p(child) - s.p(b); return s.rot(b, between(v, d), w)
    def rot(s, b, r, w=1.): return s.set_g(b, Rot.from_rotvec(r.as_rotvec() * w).as_matrix() @ s.g(b))
    def pelvis(s, world): 
        i = s.sk.ix['pelvis']; p = s.sk.par[i]; s.t[i] = s.G[p].T @ (np.asarray(world, float) - s.P[p]); return s.up()
    def ik(s, up, lo, end, target, pole=None, keep=True):
        """two-bone IK; pole = world direction the middle joint should bend to (default: where it already bends)"""
        Ge = s.g(end).copy(); H, K, E = s.p(up), s.p(lo), s.p(end); l1, l2 = np.linalg.norm(K - H), np.linalg.norm(E - K)
        v = np.asarray(target, float) - H; d = np.clip(np.linalg.norm(v), abs(l1 - l2) + 1e-3, (l1 + l2) * .9985); u = v / np.linalg.norm(v)
        k = (K - H) if pole is None else np.asarray(pole, float); k = k - k @ u * u; k /= np.linalg.norm(k) + 1e-9
        a = (l1 * l1 + d * d - l2 * l2) / (2 * d); h = np.sqrt(max(0, l1 * l1 - a * a))
        s.aim(up, lo, u * a + k * h); s.aim(lo, end, H + u * d - s.p(lo))
        return s.set_g(end, Ge) if keep else s
    def square(s, up, lo, end):
        """roll a bent limb so its hinge axis (local X) is square to the plane it bends in; for freshly placed arms"""
        Ge = s.g(end).copy(); a, b = s.p(lo) - s.p(up), s.p(end) - s.p(lo); n = np.cross(a, b); L = np.linalg.norm(n)
        if L < .15 * np.linalg.norm(a) * np.linalg.norm(b): return s
        n /= L
        for bone, d in ((up, a), (lo, b)):
            if bone == lo: s.aim(lo, end, b)          # rolling the upper bone swung the lower one round with it
            d = d / np.linalg.norm(d); x = s.g(bone)[:, 0]; x = x - x @ d * d; s.turn(bone, d, np.degrees(np.arctan2(np.cross(x, n) @ d, x @ n)))
        return s.set_g(end, Ge)


def between(a, b):
    a = a / np.linalg.norm(a); b = np.asarray(b, float) / np.linalg.norm(b); c = np.cross(a, b); n = np.linalg.norm(c)
    return Rot.identity() if n < 1e-9 else Rot.from_rotvec(c / n * np.arctan2(n, a @ b))


def load_bvh(p):
    L = open(p).read().split('\n'); names, par, off, ch, st, i = [], [], [], [], [], 0
    while 'MOTION' not in L[i]:
        t = L[i].split()
        if t and t[0] in ('ROOT', 'JOINT'): names.append(t[1]); par.append(st[-1] if st else -1); st.append(len(names) - 1); off.append(None); ch.append([])
        elif t and t[0] == 'End': st.append(-2)
        elif t and t[0] == 'OFFSET' and st[-1] != -2: off[st[-1]] = [float(x) for x in t[1:4]]
        elif t and t[0] == 'CHANNELS': ch[st[-1]] = t[2:]
        elif t and t[0] == '}': st.pop()
        i += 1
    return names, par, np.array(off), ch, np.array([[float(x) for x in l.split()] for l in L[i + 3:] if l.strip()])


class Take:
    """A CMU take, retargeted on demand: take.pose(frame, yaw) at any fractional frame."""
    def __init__(s, path, sk):
        s.sk = sk; n, par, off, ch, D = load_bvh(path); F = len(D); R, P, c = [], [], 0
        for j in range(len(n)):
            seq = ''.join(q[0] for q in ch[j] if 'rotation' in q); k = c + sum('position' in q for q in ch[j])
            r = Rot.from_euler(seq, D[:, k:k + 3], degrees=True).as_matrix(); t = np.tile(off[j], (F, 1)) + (D[:, c:c + 3] if j == 0 else 0); c = k + 3
            if par[j] < 0: R.append(r); P.append(t)
            else: R.append(R[par[j]] @ r); P.append(P[par[j]] + np.einsum('fij,j->fi', R[par[j]], off[j]))
        s.n = {x: i for i, x in enumerate(n)}; s.R = np.stack(R, 1); s.P = np.stack(P, 1); s.F = F
        # rest direction of each source bone = towards its child joint in the offsets (BVH rest rotations are identity)
        rest = np.zeros((len(n), 3))
        for j in range(len(n)): rest[j] = off[j] + (rest[par[j]] if par[j] >= 0 else 0)
        leg = np.linalg.norm(rest[s.n['LeftUpLeg']] - rest[s.n['LeftLeg']]) + np.linalg.norm(rest[s.n['LeftLeg']] - rest[s.n['LeftFoot']])
        p0 = lambda b: sk.P0[sk.ix[b]]
        s.k = (np.linalg.norm(p0('thigh_l') - p0('calf_l')) + np.linalg.norm(p0('calf_l') - p0('foot_l'))) / leg
        s.A = {}; pairs = {'Hips': ('Hips', 'LowerBack'), 'LowerBack': ('LowerBack', 'Spine'), 'Spine': ('Spine', 'Spine1'), 'Spine1': ('Spine1', 'Neck1'), 'Neck1': ('Neck1', 'Head'), 'Head': None,
             **{a + b: (a + b, a + c_) for a in ('Left', 'Right') for b, c_ in (('Shoulder', 'Arm'), ('Arm', 'ForeArm'), ('ForeArm', 'Hand'), ('UpLeg', 'Leg'), ('Leg', 'Foot'), ('Foot', 'ToeBase'))}, 'LeftToeBase': None, 'RightToeBase': None}
        tch = {'spine_01': 'spine_02', 'spine_02': 'spine_03', 'spine_03': 'neck_01', 'neck_01': 'Head', **{a + x: b + x for x in ('_l', '_r') for a, b in
             (('clavicle', 'upperarm'), ('upperarm', 'lowerarm'), ('lowerarm', 'hand'), ('thigh', 'calf'), ('calf', 'foot'), ('foot', 'ball'))}}
        for a, t in MAP.items():
            s.A[t] = np.eye(3)
            # limbs: turn the target's rest direction onto the source's. Trunk and feet keep their own rest shape (both rigs stand upright and flat-footed at rest)
            if t.split('_')[0] in ('upperarm', 'lowerarm', 'thigh', 'calf'):
                ds = rest[s.n[pairs[a][1]]] - rest[s.n[a]]; s.A[t] = between(p0(tch[t]) - p0(t), ds).as_matrix()
        s.rest = rest; s.floor = np.percentile(np.minimum(s.P[:, s.n['LeftToeBase'], 1], s.P[:, s.n['RightToeBase'], 1]), 8)

    def yaw_at(s, f, mirror=False):
        """yaw that turns the hips to face +Z at frame f"""
        v = s.P[int(f), s.n['LeftUpLeg']] - s.P[int(f), s.n['RightUpLeg']]; return np.degrees(np.arctan2(v[2], v[0]))

    def pose(s, f, yaw=0.):
        f = np.clip(f, 0, s.F - 1.001); i = int(f); u = f - i; sk = s.sk; Y = Rot.from_euler('y', yaw, degrees=True).as_matrix(); ps = Pose(sk)
        def R(j): return s.R[i, j] if u < 1e-6 else Slerp([0, 1], Rot.from_matrix(s.R[i:i + 2, j]))(u).as_matrix()
        G = {}
        for a, t in MAP.items(): G[t] = Y @ R(s.n[a]) @ s.A[t] @ sk.G0[sk.ix[t]]
        for b in sk.order:
            t = sk.name[b]
            if t in G: p = sk.par[b]; ps.q[b] = Rot.from_matrix(ps.G[p].T @ G[t]).as_quat(); ps.up()
        H = (1 - u) * s.P[i, 0] + u * s.P[i + 1, 0]; h = H * s.k; h[1] = (H[1] - s.floor) * s.k + s.off_y()
        ps.pelvis(Y @ np.array([h[0], h[1], h[2]])); return ps
    def off_y(s):  # source toe joint height above floor vs target's
        return s.sk.P0[s.sk.ix['ball_l'], 1] - 0.0 + (s.sk.P0[s.sk.ix['pelvis'], 1] - s.sk.P0[s.sk.ix['thigh_l'], 1]) - (s.rest[0, 1] - s.rest[s.n['LeftUpLeg'], 1]) * s.k


def mirror(ps):
    """left-right mirrored pose"""
    sk = ps.sk; out = Pose(sk); M = np.diag([-1., 1, 1]); sw = lambda n: n[:-2] + ('_r' if n.endswith('_l') else '_l') if n[-2:] in ('_l', '_r') else n
    for b in sk.order:
        n = sk.name[b]; p = sk.par[b]
        if p < 0 or n == 'root': continue
        s_ = sk.ix[sw(n)]; D = ps.G[s_] @ sk.G0[s_].T; out.q[b] = Rot.from_matrix(out.G[p].T @ (M @ D @ M) @ sk.G0[b]).as_quat(); out.up()
    return out.pelvis(M @ ps.p('pelvis'))


def lerp(a, b, w, bones=None):
    """blend two poses in local space (bones = only these)"""
    o = Pose(a.sk, a.q, a.t); w = float(np.clip(w, 0, 1))
    for i, n in enumerate(a.sk.name):
        if bones is not None and n not in bones: continue
        o.q[i] = Slerp([0, 1], Rot.from_quat([a.q[i], b.q[i]]))(w).as_quat(); o.t[i] = (1 - w) * a.t[i] + w * b.t[i]
    return o.up()


def write_glb(path, sk_path, clips, fps_note=None, extra_nodes=()):
    """clips: {name: (times, [Pose])}; rotations for every bone that moves off rest or differs from it, translation for the pelvis"""
    j, bin_ = read_glb(sk_path); j.pop('animations', None); j.pop('meshes', None); j.pop('skins', None); sk = Skel(sk_path); buf = bytearray(); j['bufferViews'] = []; j['accessors'] = []; j['animations'] = []
    for n in j['nodes']: n.pop('mesh', None); n.pop('skin', None)
    for par_, node in extra_nodes:
        j['nodes'].append(node); p = j['nodes'][sk.ix[par_]]; p.setdefault('children', []).append(len(j['nodes']) - 1)
    def acc(x, ty):
        x = np.asarray(x, '<f4'); j['bufferViews'].append({'buffer': 0, 'byteOffset': len(buf), 'byteLength': x.nbytes}); buf.extend(x.tobytes())
        a = {'bufferView': len(j['bufferViews']) - 1, 'componentType': 5126, 'count': len(x), 'type': ty}
        if ty == 'SCALAR': a['min'] = [float(x.min())]; a['max'] = [float(x.max())]
        j['accessors'].append(a); return len(j['accessors']) - 1
    for name, (T, PS, bones) in clips.items():
        an = {'name': name, 'samplers': [], 'channels': []}; ti = acc(T, 'SCALAR')
        for i, b in enumerate(sk.name):
            if (bones is not None and b not in bones) or b.endswith(('leaf_l', 'leaf_r')) or b in ('root', 'Walker'): continue
            q = np.array([p.q[i] for p in PS])
            for f in range(1, len(q)):
                if q[f] @ q[f - 1] < 0: q[f] = -q[f]
            chans = [('rotation', q, 'VEC4')] + ([('translation', np.array([p.t[i] for p in PS]), 'VEC3')] if b == 'pelvis' else [])
            for path_, v, ty in chans:
                an['samplers'].append({'input': ti, 'output': acc(v, ty), 'interpolation': 'LINEAR'}); an['channels'].append({'sampler': len(an['samplers']) - 1, 'target': {'node': i, 'path': path_}})
        j['animations'].append(an)
    j['buffers'] = [{'byteLength': len(buf)}]; js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); buf += b'\0' * (-len(buf) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(js) + len(buf)) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(buf), b'BIN\0') + buf)
