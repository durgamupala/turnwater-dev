# Belt: hand-cut rawhide strap, not a perfect tube: width varies along it, cross-section flattened against the
# body, slight twist; the tunic/skirt cloth just above and below the belt is pressed in (groove) so it cinches
import bpy, sys, os, numpy as np, mathutils
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); pel = np.array(arm.matrix_world @ arm.data.bones['pelvis'].head_local)
b = next(o for o in bpy.data.objects if o.type == 'MESH' and 'belt_strap' in o.name)
M = b.matrix_world; Mi = M.inverted(); X = np.array([M @ v.co for v in b.data.vertices])
c = np.array([pel[0], pel[1] + 0.01]); rv = X[:, :2] - c; rr = np.linalg.norm(rv, axis=1); ang = np.arctan2(rv[:, 0], -rv[:, 1])
# per-angle centre line of the strap (median z, median radius)
nb = 72; bi = ((ang + np.pi) / (2 * np.pi) * nb).astype(int) % nb
zc = np.array([np.median(X[bi == k, 2]) if (bi == k).any() else np.nan for k in range(nb)])
rc = np.array([np.median(rr[bi == k]) if (bi == k).any() else np.nan for k in range(nb)])
ok = ~np.isnan(zc); zc = np.interp(np.arange(nb), np.arange(nb)[ok], zc[ok], period=nb); rc = np.interp(np.arange(nb), np.arange(nb)[ok], rc[ok], period=nb)
ap = (ang + np.pi) / (2 * np.pi) * nb - 0.5; Zc = np.interp(ap, np.arange(nb), zc, period=nb); Rc = np.interp(ap, np.arange(nb), rc, period=nb)
rng = np.random.default_rng(7); ph = rng.uniform(0, 6.3, 3)
wid = 1 + E('BS_W', '0.12') * (np.sin(ang * 2 + ph[0]) * 0.6 + np.sin(ang * 5 + ph[1]) * 0.4)
tw = E('BS_TWIST', '0.10') * np.sin(ang * 3 + ph[2])
Zn = Zc + (X[:, 2] - Zc) * wid
ri = np.array([np.percentile(rr[bi == k], 5) if (bi == k).any() else np.nan for k in range(nb)]); okr = ~np.isnan(ri)
ri = np.interp(np.arange(nb), np.arange(nb)[okr], ri[okr], period=nb); Ri = np.interp(ap, np.arange(nb), ri, period=nb)
Rn = Ri + (rr - Ri) * E('BS_FLAT', '0.75') + tw * (X[:, 2] - Zc)   # flatten toward the INNER face: stays on the cloth
rd = rv / (rr[:, None] + 1e-9)
X2 = X.copy(); X2[:, :2] = c + rd * Rn[:, None]; X2[:, 2] = Zn
for i, v in enumerate(b.data.vertices): v.co = Mi @ mathutils.Vector(X2[i])
bt, bb = np.percentile(X2[:, 2], 97), np.percentile(X2[:, 2], 3)
print('BELT z %.3f-%.3f' % (bb, bt))
# groove: cloth within 1.5 cm above/below the strap pulled in toward the strap's inner radius
for o in [o for o in bpy.data.objects if o.type == 'MESH' and ('coat' in o.name or 'skirt' in o.name) and 'cuff' not in o.name]:
    Mo = o.matrix_world; Mio = Mo.inverted(); Y = np.array([Mo @ v.co for v in o.data.vertices])
    rv2 = Y[:, :2] - c; r2 = np.linalg.norm(rv2, axis=1) + 1e-9; a2 = np.arctan2(rv2[:, 0], -rv2[:, 1])
    ap2 = (a2 + np.pi) / (2 * np.pi) * nb - 0.5; Rc2 = np.interp(ap2, np.arange(nb), rc, period=nb)
    d = np.minimum(np.abs(Y[:, 2] - bt), np.abs(Y[:, 2] - bb)); inb = (Y[:, 2] > bb) & (Y[:, 2] < bt)
    g = np.where(inb, 1.0, np.exp(-(d / 0.008) ** 2)) * (np.abs(Y[:, 0]) < 0.2)
    pull = E('BS_GROOVE_MM', '1.2') / 1000 * g
    Y[:, :2] -= rv2 / r2[:, None] * pull[:, None]
    for i, v in enumerate(o.data.vertices): v.co = Mio @ mathutils.Vector(Y[i])
    print('GROOVE', o.name, int((g > 0.1).sum()))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
