# Belt: hand-cut rawhide strap, not a perfect tube. Width and thickness vary along it, the cross-section is flattened
# onto the cloth (toward its inner face), it sags a little at the front, the hanging tie thongs are thickened, a
# knot lump sits where they leave the belt, and the tunic/skirt is pressed in under it (per-angle groove)
import bpy, bmesh, sys, os, numpy as np, mathutils
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); pel = np.array(arm.matrix_world @ arm.data.bones['pelvis'].head_local)
b = next(o for o in bpy.data.objects if o.type == 'MESH' and 'belt_strap' in o.name)
M = b.matrix_world; Mi = M.inverted(); X = np.array([M @ v.co for v in b.data.vertices])
c = np.array([pel[0], pel[1] + 0.01]); rv = X[:, :2] - c; rr = np.linalg.norm(rv, axis=1); ang = np.arctan2(rv[:, 0], -rv[:, 1])
z50 = np.median(X[:, 2]); strap = X[:, 2] > np.percentile(X[:, 2], 2) - 0.0   # tie thongs hang below the strap
zlo_strap = np.percentile(X[rr > np.percentile(rr, 20), 2], 3)
thong = X[:, 2] < zlo_strap - 0.004; strap = ~thong
nb = 72; bi = ((ang + np.pi) / (2 * np.pi) * nb).astype(int) % nb
def per(vals, f):
    a = np.array([f(vals[(bi == k) & strap]) if ((bi == k) & strap).any() else np.nan for k in range(nb)]); ok = ~np.isnan(a)
    return np.interp(np.arange(nb), np.arange(nb)[ok], a[ok], period=nb)
zc, ri = per(X[:, 2], np.median), per(rr, lambda v: np.percentile(v, 5))
ap = (ang + np.pi) / (2 * np.pi) * nb - 0.5; I = lambda a: np.interp(ap, np.arange(nb), a, period=nb)
Zc, Ri = I(zc), I(ri)
rng = np.random.default_rng(7); ph = rng.uniform(0, 6.3, 5)
wid = 1 + E('BS_W', '0.14') * (np.sin(ang * 2 + ph[0]) * 0.6 + np.sin(ang * 5 + ph[1]) * 0.4)
thk = 1 + E('BS_T', '0.30') * (np.sin(ang * 3 + ph[3]) * 0.6 + np.sin(ang * 7 + ph[4]) * 0.4)
tw = E('BS_TWIST', '0.10') * np.sin(ang * 3 + ph[2])
sag = E('BS_SAG_CM', '1.8') / 100 * np.clip(np.cos(ang), 0, 1) ** 2   # ang 0 = front
X2 = X.copy()
Zn = Zc + (X[:, 2] - Zc) * wid - sag
Rn = Ri + (rr - Ri) * E('BS_FLAT', '0.75') * thk + tw * (X[:, 2] - Zc)
rd = rv / (rr[:, None] + 1e-9)
X2[strap, :2] = (c + rd * Rn[:, None])[strap]; X2[strap, 2] = Zn[strap]
# thongs: follow the sag, then thicken around each slice centre
if thong.any():
    X2[thong, 2] -= sag[thong]
    T = X2[thong]; zs = np.round(T[:, 2] / 0.004)
    for zv in np.unique(zs):
        m = zs == zv; cc = T[m].mean(0); T[m, :2] = cc[:2] + (T[m, :2] - cc[:2]) * E('BS_THONG_K', '1.9')
    X2[thong] = T
for i, v in enumerate(b.data.vertices): v.co = Mi @ mathutils.Vector(X2[i])
# knot: a flattened lumpy ball where the thongs leave the strap
if thong.any() and E('BS_KNOT_CM', '1.3') > 0:
    top = X2[thong][np.argmax(X2[thong][:, 2])]; r0 = E('BS_KNOT_CM', '1.3') / 100
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=r0)
    kn = bpy.data.meshes.new('belt_knot'); bm.to_mesh(kn); bm.free()
    out = np.array([top[0] - c[0], top[1] - c[1], 0]); out /= np.linalg.norm(out) + 1e-9
    V = np.array([v.co for v in kn.vertices]); n = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9)
    lump = 1 + 0.18 * np.sin(n[:, 0] * 5 + 1) * np.sin(n[:, 1] * 4 + 2) * np.sin(n[:, 2] * 3)
    V = V * lump[:, None]; V -= np.outer(V @ out, out) * 0.45          # flatten against the belt
    cen = top + out * r0 * 0.4 + np.array([0, 0, r0 * 0.3])
    for i, v in enumerate(kn.vertices): v.co = mathutils.Vector(V[i] + cen)
    ko = bpy.data.objects.new('belt_knot', kn); bpy.context.scene.collection.objects.link(ko)
    kn.materials.append(b.data.materials[0])
    # weights from the nearest strap vertex
    from scipy.spatial import cKDTree
    _, j = cKDTree(X2).query(V + cen); gn = {g.index: g.name for g in b.vertex_groups}
    for i, jj in enumerate(j):
        for g in b.data.vertices[int(jj)].groups:
            nm = gn[g.group]; vg = ko.vertex_groups.get(nm) or ko.vertex_groups.new(name=nm); vg.add([i], g.weight, 'REPLACE')
    ko.parent = b.parent; ko.matrix_world = mathutils.Matrix.Identity(4)
    mo = ko.modifiers.new('Armature', 'ARMATURE'); mo.object = arm
    for p in kn.polygons: p.use_smooth = True
    bpy.ops.object.select_all(action='DESELECT'); ko.select_set(True); b.select_set(True); bpy.context.view_layer.objects.active = b; bpy.ops.object.join()
    print('KNOT at', np.round(cen, 3))
zt_k, zb_k = per(X2[:, 2], lambda v: np.percentile(v, 97)), per(X2[:, 2], lambda v: np.percentile(v, 3))
print('BELT front z %.3f-%.3f back z %.3f-%.3f' % (zb_k[nb // 2], zt_k[nb // 2], zb_k[0], zt_k[0]))
for o in [o for o in bpy.data.objects if o.type == 'MESH' and ('coat' in o.name or 'skirt' in o.name) and 'cuff' not in o.name]:
    Mo = o.matrix_world; Mio = Mo.inverted(); Y = np.array([Mo @ v.co for v in o.data.vertices])
    rv2 = Y[:, :2] - c; r2 = np.linalg.norm(rv2, axis=1) + 1e-9; a2 = np.arctan2(rv2[:, 0], -rv2[:, 1])
    ap2 = (a2 + np.pi) / (2 * np.pi) * nb - 0.5; bt2 = np.interp(ap2, np.arange(nb), zt_k, period=nb); bb2 = np.interp(ap2, np.arange(nb), zb_k, period=nb)
    d = np.minimum(np.abs(Y[:, 2] - bt2), np.abs(Y[:, 2] - bb2)); inb = (Y[:, 2] > bb2) & (Y[:, 2] < bt2)
    g = np.where(inb, 1.0, np.exp(-(d / 0.008) ** 2)) * (np.abs(Y[:, 0]) < 0.2)
    Y[:, :2] -= rv2 / r2[:, None] * (E('BS_GROOVE_MM', '1.2') / 1000 * g)[:, None]
    for i, v in enumerate(o.data.vertices): v.co = Mio @ mathutils.Vector(Y[i])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
