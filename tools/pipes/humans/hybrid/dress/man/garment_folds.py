# Real geometry folds on the hide garments (rest pose, so they ride the skin weights):
#  belt cinch = tunic blouses over the belt + vertical gathers above and below it; elbow crook + wrist bunching rings;
#  diagonal drape under the arms; legging bunching at the back of the knee and above the ankle.
# Every layer gets the SAME displacement vector at the same point (radial from the body / limb axis), so the
# solidified double shells and overlapping garments keep their spacing (no new poke-through).
import bpy, sys, os, math, numpy as np, mathutils
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: float(os.environ.get(k, d)); K = E('GF_K', '1.0')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bh = lambda n: np.array(arm.matrix_world @ arm.data.bones[n].head_local)
def vn(P, sc, seed):   # cheap smooth 3D noise in [-1,1] (sum of random sinusoids)
    r = np.random.default_rng(seed); out = np.zeros(len(P))
    for _ in range(6):
        d = r.normal(size=3); d /= np.linalg.norm(d); out += np.sin(P @ d * (2 * np.pi / sc) * r.uniform(0.7, 1.4) + r.uniform(0, 6.3))
    return out / 2.5
belt = next(o for o in bpy.data.objects if o.type == 'MESH' and 'belt' in o.name)
BZ = np.array([belt.matrix_world @ v.co for v in belt.data.vertices])[:, 2]; bt, bb = np.percentile(BZ, 97), np.percentile(BZ, 3)
pel = bh('pelvis'); ua = {s: bh('upperarm_' + s) for s in 'lr'}; la = {s: bh('lowerarm_' + s) for s in 'lr'}; ha = {s: bh('hand_' + s) for s in 'lr'}
kn = {s: bh('calf_' + s) for s in 'lr'}; ft = {s: bh('foot_' + s) for s in 'lr'}
print('GF belt z %.3f-%.3f' % (bb, bt))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and re.search(r'coat|skirt|legg', o.name)] if (re := __import__('re')) else []:
    M = o.matrix_world; Mi = M.inverted(); X = np.array([M @ v.co for v in o.data.vertices]); D = np.zeros_like(X)
    x, y, z = X.T
    if 'legg' not in o.name:
        # torso radial frame
        c = np.array([pel[0], pel[1] + 0.01]); rv = X[:, :2] - c; rr = np.linalg.norm(rv, axis=1) + 1e-6; rd = rv / rr[:, None]
        ang = np.arctan2(rv[:, 0], -rv[:, 1]); torso = np.abs(x) < ua['l'][0] - 0.01
        # blouse over the belt: bulge just above it, tucked at the belt line
        bl = np.clip((z - bt) / 0.012, 0, 1) * np.exp(-((z - bt - 0.03) / 0.035) ** 2) * torso
        g1 = np.sin(ang * 8 + 4.5 * vn(X, 0.22, 1)) * (0.4 + 0.6 * np.clip(vn(X, 0.18, 11) + 0.5, 0, 1)) * np.exp(-((z - bt) / 0.07) ** 2) * torso * (z > bt)
        g2 = np.sin(ang * 13 + 2.0 * vn(X, 0.30, 2)) * np.exp(-(np.clip(bb - z, 0, None) / 0.09)) * (z < bb) * torso
        dr = K * (0.006 * bl * (0.5 + 0.7 * np.clip(vn(X, 0.16, 3) + 0.4, 0, 1.2)) + 0.003 * g1 + 0.0035 * np.clip(g2, -0.6, 1))
        D[:, :2] += rd * dr[:, None]
        # drape under the arms: diagonal soft folds on the torso sides below the armpit
        for s in 'lr':
            a = ua[s]; side = (np.sign(x) == np.sign(a[0])) & torso
            env = side * np.exp(-((z - (a[2] - 0.12)) / 0.07) ** 2) * np.exp(-((np.abs(x) - (abs(a[0]) - 0.04)) / 0.05) ** 2)
            f = np.sin(2 * np.pi * (z + 0.6 * np.abs(y - a[1])) / 0.05 + 2 * vn(X, 0.15, 4))
            D[:, :2] += rd * (K * 0.003 * f * env)[:, None]
        # shoulder blades + shoulder caps: diagonal stress folds from the shoulder blade toward the armpit (back),
        # and soft creases where the sleeve meets the shoulder
        for s in 'lr':
            a = ua[s]; sd = np.sign(a[0]); side = np.sign(x) == sd
            back = np.clip(rd[:, 1], 0, 1)
            env = side * back * np.exp(-((z - (a[2] - 0.08)) / 0.08) ** 2) * np.exp(-((np.abs(x) - (abs(a[0]) - 0.07)) / 0.07) ** 2)
            f = np.sin(2 * np.pi * (z * 0.8 + 0.6 * (abs(a[0]) - np.abs(x))) / 0.06 + 2.2 * vn(X, 0.15, 9))
            D[:, :2] += rd * (K * 0.0035 * f * env)[:, None]
            cap = side * np.exp(-((np.abs(x) - abs(a[0]) - 0.02) / 0.035) ** 2) * np.exp(-((z - a[2] - 0.03) / 0.06) ** 2)
            fc = np.sin(2 * np.pi * (np.abs(x) + 0.5 * z) / 0.035 + 2.0 * vn(X, 0.1, 10))
            D[:, 2] += K * 0.0025 * fc * cap
        # BIG folds readable at the 3.6 m game camera (GF_BIG mm): diagonal pulls from each shoulder blade down to
        # the belt centre (a soft V on the back), slack drape below the armpits, a buckle where the back meets the belt
        BIG = E('GF_BIG', '0') / 1000
        if BIG > 0:
            bk = np.clip(rd[:, 1], 0, 1) ** 0.7 * torso
            for s in 'lr':
                a = ua[s]; p0 = np.array([a[0] * 0.55, a[2] - 0.10]); p1 = np.array([0.0, bt + 0.02])
                dvec = p1 - p0; L = np.linalg.norm(dvec); dvec /= L; nvec = np.array([-dvec[1], dvec[0]])
                q = np.stack([x, z], 1) - p0; t = q @ dvec / L; u = q @ nvec
                env = bk * (np.sign(x) == np.sign(a[0])) * np.exp(-((t - 0.5) / 0.38) ** 2) * np.clip((t + 0.1) / 0.2, 0, 1) * np.clip((1.0 - t) / 0.25, 0, 1) * np.clip((np.abs(x) - 0.015) / 0.05, 0, 1)
                f = np.sin(2 * np.pi * u / 0.10 + 1.6 * vn(X, 0.3, 21)) * np.exp(-(u / 0.11) ** 2)
                D[:, :2] += rd * (BIG * f * env)[:, None]
                # armpit slack: one hanging bulge + a fold below it on the torso side
                sd = (np.sign(x) == np.sign(a[0])) & torso
                env2 = sd * np.exp(-((z - (a[2] - 0.16)) / 0.09) ** 2) * np.exp(-((np.abs(x) - (abs(a[0]) - 0.05)) / 0.06) ** 2)
                f2 = 0.6 + 0.4 * np.sin(2 * np.pi * (z - y * 0.5) / 0.11 + 1.2 * vn(X, 0.2, 22))
                D[:, :2] += rd * (0.8 * BIG * f2 * env2)[:, None]
            # back buckle just above the belt: two or three broad horizontal waves fading up the back
            envb = bk * np.exp(-((z - bt - 0.05) / 0.06) ** 2) * (z > bt)
            fb = np.sin(2 * np.pi * (z - bt) / 0.07 + 2.0 * vn(X, 0.25, 23) + 0.8 * np.sin(ang * 2))
            D[:, :2] += rd * (E('GF_BUCKLE', '0.7') * BIG * np.clip(fb, -0.5, 1) * envb)[:, None]
        # sleeves: elbow crook rings (stronger on the inner/front side) and bunching above the cuff
        for s in 'lr':
            sx = np.sign(la[s][0]); sl = (np.sign(x) == sx) & (np.abs(x) > abs(ua[s][0]) + 0.02)
            if not sl.any(): continue
            ax = la[s]; rv2 = X[:, 1:] - ax[1:]; r2 = np.linalg.norm(rv2, axis=1) + 1e-6; rd2 = rv2 / r2[:, None]
            inner = 0.45 + 0.55 * np.clip(-rd2[:, 0], 0, 1)
            e1 = sl * np.exp(-((np.abs(x) - abs(ax[0])) / 0.05) ** 2) * inner
            f1 = np.sin(2 * np.pi * np.abs(x) / 0.032 + 2.5 * vn(X, 0.08, 5) + 1.2 * np.arctan2(rv2[:, 1], rv2[:, 0]))
            e2 = sl * np.exp(-((np.abs(x) - (abs(ha[s][0]) - 0.07)) / 0.045) ** 2)
            f2 = np.sin(2 * np.pi * np.abs(x) / 0.026 + 2.0 * vn(X, 0.07, 6) + 0.9 * np.arctan2(rv2[:, 1], rv2[:, 0]))
            dr2 = K * (0.0032 * f1 * e1 + 0.0025 * f2 * e2)
            D[:, 1:] += rd2 * dr2[:, None]
    else:
        for s in 'lr':
            on = np.sign(x) == np.sign(kn[s][0]); k = kn[s]; f_ = ft[s]
            cx, cy = k[0], k[1]; rv = X[:, :2] - [cx, cy]; rr = np.linalg.norm(rv, axis=1) + 1e-6; rd = rv / rr[:, None]
            back = np.clip(rd[:, 1], 0, 1)   # +y = back of the leg
            e1 = on * np.exp(-((z - k[2]) / 0.05) ** 2) * (0.25 + 0.75 * back)
            f1 = np.sin(2 * np.pi * z / 0.03 + 2.5 * vn(X, 0.07, 7) + 1.5 * np.arctan2(rv[:, 0], rv[:, 1]))
            e2 = on * np.exp(-((z - (f_[2] + 0.11)) / 0.05) ** 2)
            f2 = np.sin(2 * np.pi * z / 0.028 + 2.2 * vn(X, 0.06, 8) + 1.0 * np.arctan2(rv[:, 0], rv[:, 1]))
            dr = K * (0.003 * f1 * e1 + 0.0028 * np.clip(f2, -0.4, 1) * e2)
            D[:, :2] += rd * dr[:, None]
    for i, v in enumerate(o.data.vertices): v.co = Mi @ mathutils.Vector(X[i] + D[i])
    print('GF', o.name, 'max mm %.1f' % (np.abs(D).max() * 1000))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
